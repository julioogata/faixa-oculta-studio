"""Controle de qualidade do vídeo pronto, medido no arquivo final (sem IA e sem rede).

A conferência das cenas olha o primeiro instante de cada uma. Aqui o Studio olha o vídeo renderizado:
- folha de movimento: começo, meio e fim de cada cena lado a lado (para ver o que a animação faz no caminho);
- cena parada (nada se mexe) e quadro preto;
- o loop volta à capa;
- volume, pico, estéreo, tamanho e duração.
Só aponta: nada é refeito nem aprovado aqui.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from ..diagnostico import achar, ambiente
from ..erros import ErroStudio
from ..narracao.audio import _ffmpeg, _rodar, duracao
from .audio_final import medir_som

PARADA_MAX_S = 1.5  # trecho sem nenhum movimento que já se nota
SSIM_LOOP_VIDEO = 0.90


@dataclass
class Ponto:
    situacao: str  # OK | AVISO | PROBLEMA
    item: str
    detalhe: str


def _erro_do_ffmpeg(args: list[str]) -> str:
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", *args], capture_output=True, text=True, env=ambiente())
    if r.returncode != 0:
        raise ErroStudio("O ffmpeg não conseguiu ler o vídeo pronto.", (r.stderr.strip().splitlines() or [""])[-1])
    return r.stderr


def _video_info(video: Path) -> tuple[int, int, float]:
    ffprobe = achar("ffprobe")
    if not ffprobe:
        raise ErroStudio("Não achei o ffprobe neste computador.", "Ele vem junto com o ffmpeg.")
    s = json.loads(_rodar([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height,r_frame_rate", "-of", "json", str(video)], "ler o vídeo"))["streams"][0]
    a, b = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(a) / float(b)


def _cenas_no_trecho(cortes: list[dict[str, Any]], a: float, b: float) -> str:
    dentro = [str(c["indice"]) for c in cortes if c["inicio_s"] < b - .05 and c["fim_s"] > a + .05]
    return "cena " + "/".join(dentro) if dentro else "fim do vídeo"


def trechos_parados(video: Path, cortes: list[dict[str, Any]]) -> list[Ponto]:
    # Compara em tamanho reduzido: some o ruído da compressão e sobra o movimento de verdade.
    err = _erro_do_ffmpeg(["-i", str(video), "-an", "-vf", f"scale=360:-2,freezedetect=n=-62dB:d={PARADA_MAX_S},"
                           "blackdetect=d=0.1:pix_th=0.05", "-f", "null", "-"])
    total = duracao(video)
    ini = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    fim = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)]
    fim += [total] * (len(ini) - len(fim))
    pontos = [Ponto("AVISO", "movimento", f"{_cenas_no_trecho(cortes, a, b)}: nada se mexe de {a:.1f}s a {b:.1f}s")
              for a, b in zip(ini, fim)]
    pontos += [Ponto("PROBLEMA", "quadro preto", f"{_cenas_no_trecho(cortes, float(a), float(b))}: tela preta de {float(a):.1f}s a {float(b):.1f}s")
               for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]
    return pontos


def folha_de_movimento(video: Path, cortes: list[dict[str, Any]], pasta: Path, fps: float) -> Path:
    """Começo, meio e fim de cada cena numa imagem só (movimento.png). Sem navegador, fica a versão .html."""
    from ..desenho.rasterizar import ErroRasterizar, para_png

    fotos = pasta / "movimento"
    fotos.mkdir(parents=True, exist_ok=True)
    for velho in fotos.glob("q*.jpg"):
        velho.unlink()
    ultimo = int(duracao(video) * fps) - 1
    pedidos: list[int] = []
    for c in cortes:
        a, b = round(c["inicio_s"] * fps), min(ultimo, round(c["fim_s"] * fps) - 1)
        for alvo in (a + 1, (a + b) // 2, b - 1):
            pedidos.append(min(ultimo, max(alvo, pedidos[-1] + 1 if pedidos else 0)))
    unicos = sorted(set(pedidos))
    with tempfile.TemporaryDirectory() as tmp:  # num arquivo, porque a lista pode ser longa
        filtro = Path(tmp) / "filtro.txt"
        filtro.write_text("select='" + "+".join(f"eq(n,{n})" for n in unicos) + "',scale=-2:320", encoding="utf-8")
        _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-an", "-filter_script:v", str(filtro),
                "-fps_mode", "passthrough", "-q:v", "3", str(fotos / "q%04d.jpg")], "tirar os quadros da folha de movimento")
    nome = {n: f"movimento/q{k + 1:04d}.jpg" for k, n in enumerate(unicos)}
    w, h, _ = _video_info(video)
    larg = round(320 * w / h)
    colunas = 3 if larg < 260 else 2 if larg < 400 else 1
    cel = 3 * larg + 8
    blocos = []
    for k, c in enumerate(cortes):
        imgs = "".join(f'<img src="{nome[n]}" width="{larg}" height="320">' for n in pedidos[3 * k:3 * k + 3])
        blocos.append(f'<div class="c"><div class="f">{imgs}</div><p><b>{c["indice"]}</b> {c["inicio_s"]:.2f}–{c["fim_s"]:.2f}s '
                      f'{html.escape(str(c.get("texto") or c.get("tipo", ""))[:90])}</p></div>')
    linhas = -(-len(cortes) // colunas)
    pag = pasta / "movimento.html"
    pag.write_text('<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;padding:12px;background:#d8cfb8;'
                   'font:14px Helvetica,Arial,sans-serif;color:#221d19}'
                   f'.g{{display:grid;grid-template-columns:repeat({colunas},{cel}px);gap:14px}}.f{{display:flex;gap:4px}}'
                   'p{margin:4px 0 0;height:34px;overflow:hidden}</style></head><body><div class="g">' + "".join(blocos)
                   + "</div></body></html>", encoding="utf-8")
    try:
        return para_png(pag, pasta / "movimento.png", colunas * (cel + 14) + 10, linhas * 372 + 24)
    except ErroRasterizar:
        return pag


def semelhanca_do_loop(video: Path) -> float | None:
    """SSIM entre o primeiro e o último quadro: o vídeo recomeça sem emenda?"""
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a.png", Path(tmp) / "b.png"
        base = [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"]
        _rodar(base + ["-i", str(video), "-frames:v", "1", "-vf", "scale=360:-2", str(a)], "ler o primeiro quadro")
        _rodar(base + ["-sseof", "-0.5", "-i", str(video), "-vf", "scale=360:-2", "-update", "1", str(b)], "ler o último quadro")
        m = re.search(r"All:([\d.]+)", _erro_do_ffmpeg(["-i", str(a), "-i", str(b), "-lavfi", "ssim", "-f", "null", "-"]))
        return float(m[1]) if m else None


def conferir_video(video: Path, cortes: list[dict[str, Any]], pasta: Path, total_s: float | None = None,
                   tamanho: tuple[int, int] | None = None, lufs_alvo: float = -14.0, com_musica: bool = True,
                   nome: str = "qualidade") -> dict[str, Any]:
    """Todas as medições do vídeo pronto. Grava qualidade.md/.json e a folha de movimento."""
    pasta.mkdir(parents=True, exist_ok=True)
    w, h, fps = _video_info(video)
    dur = duracao(video)
    pontos: list[Ponto] = []

    def ponto(ok: bool, item: str, detalhe: str, grave: bool = False) -> None:
        pontos.append(Ponto("OK" if ok else "PROBLEMA" if grave else "AVISO", item, detalhe))

    if tamanho:
        ponto((w, h) == tuple(tamanho), "tamanho", f"{w}x{h} a {fps:g} quadros/s (esperado {tamanho[0]}x{tamanho[1]})", True)
    if total_s:
        ponto(abs(dur - total_s) <= .3, "duração", f"{dur:.2f}s (a sincronia pede {total_s:.2f}s)", True)
    parados = trechos_parados(video, cortes)
    pontos += parados or [Ponto("OK", "movimento", f"nenhum trecho parado por mais de {PARADA_MAX_S:g}s, nenhum quadro preto")]
    if cortes and cortes[-1]["tipo"] == "loop":
        s = semelhanca_do_loop(video)
        if s is not None:
            ponto(s >= SSIM_LOOP_VIDEO, "loop", f"o último quadro é {s:.0%} igual ao primeiro"
                  + ("" if s >= SSIM_LOOP_VIDEO else ": o recomeço pode dar um pulo"))
    som = medir_som(video)
    if som["lufs"] is None:
        ponto(False, "volume", "o vídeo está sem som", True)
    else:
        ponto(abs(som["lufs"] - lufs_alvo) <= 1, "volume", f"{som['lufs']:.1f} LUFS (alvo {lufs_alvo:g})")
        if som["pico"] is not None:
            ponto(som["pico"] <= -1, "pico", f"{som['pico']:.1f} dB (acima de -1 pode distorcer no celular)")
        if com_musica:
            ponto(som["canais"] == 2, "estéreo", f"{som['canais']} canal(is)")
    folha = folha_de_movimento(video, cortes, pasta, fps) if cortes else None
    resumo = {s: sum(p.situacao == s for p in pontos) for s in ("OK", "AVISO", "PROBLEMA")}
    r = {"video": str(video), "resumo": resumo, "pontos": [asdict(p) for p in pontos], "folha": str(folha) if folha else ""}
    linhas = ["# Qualidade do vídeo pronto", "", f"{resumo['OK']} OK, {resumo['AVISO']} aviso(s), {resumo['PROBLEMA']} problema(s).", "",
              "| Situação | Item | Medida |", "|---|---|---|"]
    linhas += [f"| {p.situacao} | {p.item} | {p.detalhe} |" for p in pontos]
    linhas += ["", "Olhe também a folha de movimento (movimento.png): começo, meio e fim de cada cena.", ""]
    (pasta / f"{nome}.md").write_text("\n".join(linhas), encoding="utf-8")
    (pasta / f"{nome}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r
