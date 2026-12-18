"""Etapa do vídeo: composição no formato do kit, render (simulado aqui), música, capa e versão leve."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from faixa_oculta_studio import servico
from faixa_oculta_studio.projeto import Projeto
from test_cenas import PALAVRAS, SINC, _codigo, _resp_cenas
from test_personagens import _resposta, ambiente  # noqa: F401

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")


def _tom(caminho, segundos, freq):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration={segundos}",
                    "-ar", "48000", "-ac", "1", str(caminho)], check=True)


def _render_falso(pasta, saida, formato, permitir_baixar=False):
    assert (pasta / "index.html").exists() and (pasta / "assets" / "narracao.wav").exists()
    assert (pasta.parent / "kit" / "carregar.py").exists()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=0xECE4CF:s={formato.largura}x{formato.altura}:d=11",
                    "-i", str(pasta / "assets" / "narracao.wav"), "-af", "apad", "-t", "11", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", str(saida)], check=True)
    return saida


@pytest.fixture
def pronto_para_video(ambiente):  # noqa: F811
    cfg, p, kit = ambiente
    servico.entregar_desenho(cfg, p.id, "personagens", _resposta())
    p = Projeto.abrir(cfg, p.id)
    p.aprovar("personagens")
    (p.pasta / "audio" / "sincronia.json").write_text(json.dumps(SINC))
    (p.pasta / "audio" / "palavras.json").write_text(json.dumps(PALAVRAS))
    _tom(p.pasta / "audio" / "narracao.wav", 6, 220)
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    p.marcar("narracao", "aprovada", "teste")
    p.salvar()
    servico.entregar_desenho(cfg, p.id, "cenas", _resp_cenas(_codigo()))
    p = Projeto.abrir(cfg, p.id)
    p.aprovar("cenas")
    return cfg, p


def test_monta_com_musica(pronto_para_video):
    cfg, p = pronto_para_video
    _tom(p.pasta / "musica.mp3", 20, 440)
    r = servico.montar_video(cfg, p.id, render=_render_falso)
    assert r["situacao"] == "pronta", r
    final, so = r["arquivos"]["final"], r["arquivos"]["so_narracao"]
    assert final.endswith("faixa-oculta-51-belchior.mp4") and so.endswith("-so-narracao.mp4") and final != so
    assert all(__import__("os").path.exists(v) for v in r["arquivos"].values())
    assert (p.pasta / "video" / "composicao" / "build.py").exists()
    assert (p.pasta / "video" / "composicao" / "personagens51.py").exists()
    assert 10.5 < r["duracao_s"] < 11.5


def test_sem_musica_avisa_e_entrega_so_narracao(pronto_para_video):
    cfg, p = pronto_para_video
    r = servico.montar_video(cfg, p.id, render=_render_falso)
    assert r["arquivos"]["final"] == r["arquivos"]["so_narracao"]
    assert any("Sem música-tema" in a for a in r["avisos"])


def test_build_quebrado_explica(pronto_para_video):
    cfg, p = pronto_para_video
    (p.pasta / "cenas" / "build.py").write_text("raise SystemExit('quebrado')\n")
    with pytest.raises(Exception, match="build.py das cenas não rodou"):
        servico.montar_video(cfg, p.id, render=_render_falso)
