"""Módulo 0: rede de segurança.

Um vídeo que já existe (padrão: o #50) vira a referência do sistema atual:

- criar_referencia: monta a composição a partir da pasta video-NN (o mesmo build.py, personagens, narração e
  palavras), roda o build com o kit de hoje, guarda a impressão digital (sha256) de cada arquivo gerado, renderiza
  pelo caminho do Studio (HyperFrames 4K reduzido para 1080x1920), tira um quadro do meio de cada cena e compara
  esses quadros com o vídeo publicado (faixa-oculta-NN-*.mp4), para provar que o Studio reproduz o kit.
- conferir_referencia: refaz tudo numa pasta separada e diz o que mudou. Sem render (segundos): compara as
  impressões digitais do build. Com render (minutos): compara também os quadros, cena a cena.

Rodado antes e depois de cada módulo, mostra se alguma mudança alterou o que já saía. Nada da pasta video-NN nem
do kit é alterado: tudo é copiado para <studio-projetos>/_referencia/video-NN/.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from .config import Config
from .erros import ErroProjeto, ErroStudio
from .montagem.montar import capa, rodar_build
from .montagem.render import FORMATOS, MODOS_RENDER, render_hyperframes
from .narracao.audio import _ffmpeg, _rodar, duracao

# Quadros comparados em 720x1280, o tamanho em que o kit desenha (o vídeo publicado sai nesse tamanho).
LARGURA_QUADRO, ALTURA_QUADRO = 720, 1280
# SSIM mínimo entre um quadro novo e o da referência para contar como "igual" (1.0 = idêntico).
SSIM_IGUAL = 0.98
# SSIM mínimo entre o render do Studio e o vídeo publicado (render 4K reduzido x render direto em 720).
SSIM_PUBLICADO = 0.90

_CENA = re.compile(r'<div id="([^"]+)" class="clip" data-composition-id="[^"]+" data-composition-src="[^"]+" '
                   r'data-start="([\d.]+)" data-duration="([\d.]+)" data-track-index="\d+" data-track-kind="graphics"')


def pasta_referencia(config: Config, numero: str) -> Path:
    return Path(config.pastas.projetos) / "_referencia" / f"video-{numero}"


def _pasta_video(config: Config, numero: str) -> Path:
    pasta = Path(config.pastas.faixa_oculta) / f"video-{numero}"
    if not (pasta / "build.py").exists():
        raise ErroProjeto(f"Não achei {pasta.name}/build.py na pasta da Faixa Oculta.",
                          "Escolha um vídeo que já foi feito com o kit (ex.: 50).")
    return pasta


def montar_composicao(config: Config, numero: str, destino: Path) -> Path:
    """Copia o material de video-NN para destino/composicao (com o atalho 'kit' ao lado) e roda o build."""
    origem = _pasta_video(config, numero)
    if destino.exists():
        shutil.rmtree(destino)
    pasta = destino / "composicao"
    (pasta / "assets").mkdir(parents=True)
    (pasta / "compositions").mkdir()
    os.symlink(Path(config.pastas.kit).expanduser(), destino / "kit", target_is_directory=True)
    shutil.copyfile(origem / "build.py", pasta / "build.py")
    for arq in origem.glob("personagens*.py"):
        shutil.copyfile(arq, pasta / arq.name)
    for nome in ("narracao.wav", "palavras.json"):
        if not (origem / "assets" / nome).exists():
            raise ErroProjeto(f"Falta {origem.name}/assets/{nome}.", "Esse vídeo não tem o material completo.")
        shutil.copyfile(origem / "assets" / nome, pasta / "assets" / nome)
    for nome in ("hyperframes.json", "package.json", "meta.json"):
        fonte = origem / nome if (origem / nome).exists() else Path(config.pastas.kit) / nome
        if fonte.exists():
            shutil.copyfile(fonte, pasta / nome)
    rodar_build(pasta, "O build do vídeo de referência quebrou com o kit atual: alguma peça do kit mudou.")
    return pasta


def impressoes(pasta: Path) -> dict[str, str]:
    """sha256 de cada arquivo que o build gera (index.html e compositions/*.html)."""
    arquivos = [pasta / "index.html", *sorted((pasta / "compositions").glob("*.html"))]
    return {str(a.relative_to(pasta)): hashlib.sha256(a.read_bytes()).hexdigest() for a in arquivos}


def cenas_do_index(index: Path) -> list[dict]:
    cenas = [{"id": m[1], "inicio_s": float(m[2]), "duracao_s": float(m[3])}
             for m in _CENA.finditer(index.read_text(encoding="utf-8"))]
    if not cenas:
        raise ErroStudio("Não achei as cenas no index.html da composição.", "O formato do finish() do kit mudou?")
    return cenas


def tirar_quadros(video: Path, cenas: list[dict], pasta: Path) -> list[str]:
    """Um PNG 720x1280 do meio de cada cena."""
    pasta.mkdir(parents=True, exist_ok=True)
    nomes = []
    for i, c in enumerate(cenas):
        nome = f"{i:02d}-{c['id']}.png"
        t = c["inicio_s"] + c["duracao_s"] / 2
        _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video),
                "-frames:v", "1", "-vf", f"scale={LARGURA_QUADRO}:{ALTURA_QUADRO}:flags=lanczos", str(pasta / nome)],
               f"tirar o quadro da cena {c['id']}")
        nomes.append(nome)
    return nomes


def ssim(a: Path, b: Path) -> float:
    saida = _rodar_stderr([_ffmpeg(), "-hide_banner", "-i", str(a), "-i", str(b), "-lavfi",
                           f"[0:v]scale={LARGURA_QUADRO}:{ALTURA_QUADRO}[x];[1:v]scale={LARGURA_QUADRO}:{ALTURA_QUADRO}[y];"
                           "[x][y]ssim", "-f", "null", "-"])
    m = re.search(r"All:([\d.]+)", saida)
    if not m:
        raise ErroStudio("Não consegui comparar dois quadros (SSIM).", "Confira o ffmpeg com 'fos diagnostico'.")
    return round(float(m[1]), 4)


def _rodar_stderr(cmd: list[str]) -> str:
    import subprocess

    from .diagnostico import ambiente

    r = subprocess.run(cmd, capture_output=True, text=True, env=ambiente())
    if r.returncode != 0:
        raise ErroStudio("O ffmpeg falhou ao comparar quadros.", (r.stderr.strip().splitlines() or [""])[-1])
    return r.stderr


def _video_publicado(config: Config, numero: str) -> Path | None:
    achados = sorted(Path(config.pastas.faixa_oculta).glob(f"faixa-oculta-{numero}-*.mp4"))
    achados = [a for a in achados if "legenda" not in a.name]
    return achados[0] if achados else None


def _comparar(quadros: list[str], pasta_a: Path, pasta_b: Path, limite: float) -> list[dict]:
    return [{"quadro": q, "ssim": (s := ssim(pasta_a / q, pasta_b / q)), "igual": s >= limite} for q in quadros]


def _com_modo(render, modo: str):
    if modo not in MODOS_RENDER:
        raise ErroStudio(f"Modo de render desconhecido: {modo}.", "Use 4k ou como_publicado.")
    if render is render_hyperframes:
        return lambda pasta, saida, formato, baixar=False: render_hyperframes(pasta, saida, formato, baixar, modo=modo)
    return render


def _guardar_anterior(base: Path, modo: str) -> None:
    """Se já existe uma referência feita em outro modo de render, guarda-a em anterior-<modo> em vez de apagar."""
    arq = base / "referencia.json"
    if not arq.exists():
        return
    antigo = json.loads(arq.read_text(encoding="utf-8")).get("modo_render", "4k")
    if antigo == modo:
        return
    destino = base / f"anterior-{antigo}"
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir()
    for item in list(base.iterdir()):
        if item.name.startswith("anterior-") or item.name in ("trabalho", "conferencia"):
            continue
        shutil.move(str(item), destino / item.name)


def criar_referencia(config: Config, numero: str = "50", render=render_hyperframes,
                     permitir_baixar: bool = False, modo: str | None = None) -> dict:
    """Renderiza o vídeo de referência pelo Studio e guarda tudo o que a conferência precisa."""
    modo = modo or config.geracao.modo_render
    render = _com_modo(render, modo)
    base = pasta_referencia(config, numero)
    base.mkdir(parents=True, exist_ok=True)
    _guardar_anterior(base, modo)
    composicao = montar_composicao(config, numero, base / "trabalho")
    cenas = cenas_do_index(composicao / "index.html")
    video = render(composicao, base / f"referencia-{numero}.mp4", FORMATOS["reels"], permitir_baixar)
    quadros = tirar_quadros(video, cenas, base / "quadros")
    capa(video, base / "capa.png")
    ref = {
        "video": f"video-{numero}",
        "criada_em": datetime.now().isoformat(timespec="seconds"),
        "arquivo": video.name,
        "modo_render": modo,
        "duracao_s": round(duracao(video), 2),
        "cenas": cenas,
        "quadros": quadros,
        "impressoes": impressoes(composicao),
        "publicado": None,
    }
    publicado = _video_publicado(config, numero)
    if publicado:
        tirar_quadros(publicado, cenas, base / "quadros-publicado")
        comp = _comparar(quadros, base / "quadros", base / "quadros-publicado", SSIM_PUBLICADO)
        ref["publicado"] = {"arquivo": publicado.name, "duracao_s": round(duracao(publicado), 2),
                            "ssim_menor": min(c["ssim"] for c in comp), "cenas": comp,
                            "todas_parecidas": all(c["igual"] for c in comp)}
    (base / "referencia.json").write_text(json.dumps(ref, ensure_ascii=False, indent=1), encoding="utf-8")
    return ref


def conferir_referencia(config: Config, numero: str = "50", renderizar: bool = False, render=render_hyperframes,
                        permitir_baixar: bool = False) -> dict:
    """Refaz a referência numa pasta separada e diz o que mudou. Não mexe na referência guardada."""
    base = pasta_referencia(config, numero)
    arq = base / "referencia.json"
    if not arq.exists():
        raise ErroProjeto(f"Ainda não existe referência do video-{numero}.",
                          f"Rode antes: fos referencia criar --numero {numero}")
    ref = json.loads(arq.read_text(encoding="utf-8"))
    render = _com_modo(render, ref.get("modo_render", "4k"))
    composicao = montar_composicao(config, numero, base / "conferencia")
    agora = impressoes(composicao)
    antes = ref["impressoes"]
    mudaram = sorted(k for k in set(antes) | set(agora) if antes.get(k) != agora.get(k))
    r = {"video": ref["video"], "referencia_de": ref["criada_em"], "arquivos_iguais": not mudaram,
         "arquivos_que_mudaram": mudaram, "quadros": None}
    if renderizar:
        video = render(composicao, base / "conferencia" / f"conferencia-{numero}.mp4", FORMATOS["reels"],
                       permitir_baixar)
        quadros = tirar_quadros(video, ref["cenas"], base / "conferencia" / "quadros")
        comp = _comparar(quadros, base / "quadros", base / "conferencia" / "quadros", SSIM_IGUAL)
        r["quadros"] = {"ssim_menor": min(c["ssim"] for c in comp),
                        "cenas_diferentes": [c["quadro"] for c in comp if not c["igual"]], "cenas": comp}
    r["igual"] = r["arquivos_iguais"] and (not renderizar or not r["quadros"]["cenas_diferentes"])
    r["resumo"] = ("Igual à referência: nada do que já saía mudou." if r["igual"] else
                   "Mudou em relação à referência: " + ", ".join(
                       mudaram + (r["quadros"]["cenas_diferentes"] if renderizar else [])))
    (base / "conferencia" / "conferencia.json").write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                                           encoding="utf-8")
    return r
