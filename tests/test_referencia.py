"""Módulo 0: vídeo de referência e conferência do que mudou. Kit e render de mentira; ffmpeg de verdade."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from faixa_oculta_studio import referencia as R
from faixa_oculta_studio.cli import main
from faixa_oculta_studio.config import Config, Pastas
from faixa_oculta_studio.erros import ErroProjeto, ErroStudio

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")

# Kit mínimo com o mesmo formato de saída do finish() real: index.html com um clip por cena + legendas.
CARREGAR = '''
S = []
COR = "#ECE4CF"
def scene(sid, d, cor=None):
    S.append((sid, d, cor or COR))
def finish():
    t, clips = 0.0, []
    for i, (sid, d, cor) in enumerate(S):
        open(os.path.join(HERE, "compositions", f"c{i}-{sid}.html"), "w").write(f"<div style='background:{cor}'></div>")
        clips.append(f'<div id="c{i}-{sid}" class="clip" data-composition-id="c{i}-{sid}" data-composition-src="compositions/c{i}-{sid}.html" data-start="{round(t, 2)}" data-duration="{d:.2f}" data-track-index="1" data-track-kind="graphics" data-width="720" data-height="1280"></div>')
        t += d
    clips.append(f'<div id="legendas" class="clip" data-composition-id="legendas" data-composition-src="compositions/legendas.html" data-start="0" data-duration="{t}" data-track-index="2" data-track-kind="captions" data-width="720" data-height="1280"></div>')
    open(os.path.join(HERE, "compositions", "legendas.html"), "w").write(open(os.path.join(HERE, "assets", "palavras.json")).read())
    open(os.path.join(HERE, "index.html"), "w").write("<html>" + "\\n".join(clips) + "</html>")
    print(f"ok: {len(S)} cenas")
'''

BUILD = '''import os, math, re
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "kit", "carregar.py")).read())
"""Faixa Oculta #50"""
scene("capa", 1.0, "#ECE4CF")
scene("meio", 1.0, "#E07A2E")
scene("fim", 1.0, "#221D19")
finish()
'''


def _render_falso(pasta: Path, saida: Path, formato, permitir_baixar=False) -> Path:
    """Pinta cada cena com a cor que o 'kit' escreveu em compositions/, nos tempos do index.html."""
    cenas = R.cenas_do_index(pasta / "index.html")
    partes = []
    for c in cenas:
        cor = (pasta / "compositions" / f"{c['id']}.html").read_text().split("background:")[1][:7]
        partes.append(f"color=c=0x{cor[1:]}:s={formato.largura}x{formato.altura}:d={c['duracao_s']}")
    filtros = ";".join(f"{p}[v{i}]" for i, p in enumerate(partes))
    filtros += ";" + "".join(f"[v{i}]" for i in range(len(partes))) + f"concat=n={len(partes)}:v=1:a=0[v]"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-filter_complex", filtros, "-map", "[v]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(saida)], check=True)
    return saida


@pytest.fixture
def cfg(tmp_path: Path) -> Config:
    fo = tmp_path / "fo"
    (fo / "kit").mkdir(parents=True)
    (fo / "kit" / "carregar.py").write_text(CARREGAR)
    v = fo / "video-50"
    (v / "assets").mkdir(parents=True)
    (v / "build.py").write_text(BUILD)
    (v / "personagens50.py").write_text("# personagens\n")
    (v / "assets" / "palavras.json").write_text(json.dumps([{"w": "OLHA", "s": 0.1, "e": 0.4}]))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "3",
                    str(v / "assets" / "narracao.wav")], check=True)
    return Config(pastas=Pastas(faixa_oculta=fo, projetos=tmp_path / "proj", kit=fo / "kit"))


def test_cria_referencia_e_compara_com_o_publicado(cfg: Config):
    publicado = Path(cfg.pastas.faixa_oculta) / "faixa-oculta-50-sandy.mp4"
    _render_falso_publicado = R.montar_composicao(cfg, "50", Path(cfg.pastas.projetos) / "pub")
    from faixa_oculta_studio.montagem.render import FORMATOS
    pequeno = FORMATOS["reels"].__class__("teste", 720, 1280, "", "")
    _render_falso(_render_falso_publicado, publicado, pequeno)

    ref = R.criar_referencia(cfg, "50", render=_render_falso)
    base = R.pasta_referencia(cfg, "50")
    assert [c["id"] for c in ref["cenas"]] == ["c0-capa", "c1-meio", "c2-fim"]  # legenda não conta como cena
    assert len(ref["quadros"]) == 3 and all((base / "quadros" / q).exists() for q in ref["quadros"])
    assert (base / "capa.png").exists() and (base / "referencia-50.mp4").exists()
    assert "index.html" in ref["impressoes"] and "compositions/legendas.html" in ref["impressoes"]
    assert ref["publicado"]["todas_parecidas"] and ref["publicado"]["ssim_menor"] > 0.98
    # A pasta original do vídeo não é tocada.
    assert sorted(p.name for p in (Path(cfg.pastas.faixa_oculta) / "video-50").iterdir()) == \
        ["assets", "build.py", "personagens50.py"]


def test_conferencia_sem_mudanca_diz_igual(cfg: Config):
    R.criar_referencia(cfg, "50", render=_render_falso)
    r = R.conferir_referencia(cfg, "50", renderizar=True, render=_render_falso)
    assert r["igual"] and r["arquivos_iguais"] and r["quadros"]["cenas_diferentes"] == []
    assert r["quadros"]["ssim_menor"] >= 0.99


def test_conferencia_acha_a_cena_que_mudou(cfg: Config):
    R.criar_referencia(cfg, "50", render=_render_falso)
    build = Path(cfg.pastas.faixa_oculta) / "video-50" / "build.py"
    build.write_text(BUILD.replace('"#E07A2E"', '"#2E7AE0"'))  # alguém mexeu numa peça: a cena do meio mudou de cor
    r = R.conferir_referencia(cfg, "50", renderizar=True, render=_render_falso)
    assert not r["igual"]
    assert r["arquivos_que_mudaram"] == ["compositions/c1-meio.html"]
    assert r["quadros"]["cenas_diferentes"] == ["01-c1-meio.png"]
    # A referência guardada continua a original.
    ref = json.loads((R.pasta_referencia(cfg, "50") / "referencia.json").read_text())
    assert "c1-meio" in json.dumps(ref)


def test_conferencia_rapida_sem_render(cfg: Config):
    R.criar_referencia(cfg, "50", render=_render_falso)
    kit = Path(cfg.pastas.kit) / "carregar.py"
    kit.write_text(kit.read_text().replace('COR = "#ECE4CF"', 'COR = "#FFFFFF"'))  # mudou o kit
    build = Path(cfg.pastas.faixa_oculta) / "video-50" / "build.py"
    build.write_text(BUILD.replace('scene("capa", 1.0, "#ECE4CF")', 'scene("capa", 1.0)'))
    r = R.conferir_referencia(cfg, "50")
    assert r["quadros"] is None and not r["igual"] and r["arquivos_que_mudaram"] == ["compositions/c0-capa.html"]


def test_erros_explicados(cfg: Config):
    with pytest.raises(ErroProjeto, match="Ainda não existe referência"):
        R.conferir_referencia(cfg, "50")
    with pytest.raises(ErroProjeto, match="video-49/build.py"):
        R.criar_referencia(cfg, "49", render=_render_falso)
    (Path(cfg.pastas.faixa_oculta) / "video-50" / "build.py").write_text(BUILD + "raise SystemExit('quebrou')\n")
    with pytest.raises(ErroStudio, match="build do vídeo de referência quebrou"):
        R.criar_referencia(cfg, "50", render=_render_falso)


def test_cli_conferir_sem_referencia(cfg: Config, monkeypatch, capsys):
    monkeypatch.setattr("faixa_oculta_studio.cli.carregar", lambda: cfg)
    assert main(["referencia", "conferir"]) == 1
    assert "fos referencia criar" in capsys.readouterr().err


def test_trocar_o_modo_guarda_a_referencia_anterior(cfg: Config):
    R.criar_referencia(cfg, "50", render=_render_falso, modo="4k")
    ref = R.criar_referencia(cfg, "50", render=_render_falso, modo="como_publicado")
    base = R.pasta_referencia(cfg, "50")
    assert ref["modo_render"] == "como_publicado"
    antiga = json.loads((base / "anterior-4k" / "referencia.json").read_text())
    assert antiga["modo_render"] == "4k" and (base / "anterior-4k" / "referencia-50.mp4").exists()
    assert R.conferir_referencia(cfg, "50")["igual"]
    with pytest.raises(ErroStudio, match="Modo de render desconhecido"):
        R.criar_referencia(cfg, "50", render=_render_falso, modo="8k")


@pytest.mark.parametrize("modo,tem_resolucao", [("4k", True), ("como_publicado", False)])
def test_render_hyperframes_por_modo(tmp_path: Path, monkeypatch, modo, tem_resolucao):
    from faixa_oculta_studio.montagem import render as M

    chamadas = []
    run_original = subprocess.run

    def falso_run(cmd, **kw):
        if "--output" not in cmd:  # o ffmpeg do próprio render roda de verdade
            return run_original(cmd, **kw)
        chamadas.append(cmd)
        saida = Path(cmd[cmd.index("--output") + 1])
        run_original(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=720x1280:d=1",
                        "-pix_fmt", "yuv420p", str(saida)], check=True)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(M, "achar", lambda nome: "/usr/bin/npx")
    monkeypatch.setattr(M.subprocess, "run", falso_run)
    saida = M.render_hyperframes(tmp_path, tmp_path / "v.mp4", M.FORMATOS["reels"], modo=modo)
    monkeypatch.undo()
    assert ("--resolution" in chamadas[0]) == tem_resolucao
    from faixa_oculta_studio.narracao.audio import _rodar
    info = _rodar(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                   "-of", "csv=p=0", str(saida)], "medir")
    assert info.strip() == "1080,1920" and not list(tmp_path.glob("v-*.mp4"))
