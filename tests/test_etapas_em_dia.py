"""Refazer uma etapa tira o OK do que foi feito com a versão antiga, e a gravação do Julio nunca é perdida."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from faixa_oculta_studio import servico
from faixa_oculta_studio.erros import ErroStudio
from faixa_oculta_studio.montagem.montar import refazer_som
from faixa_oculta_studio.narracao.sincronia import cenas_em_texto, sincronizar
from faixa_oculta_studio.narracao.alinhar import Palavra
from faixa_oculta_studio.pacote import gerar_pacote
from faixa_oculta_studio.projeto import Projeto
from test_kit_proprio import _falar, _wav, ate_narracao, cfg  # noqa: F401
from test_montar import _render_falso, _tom, pronto_para_video, pytestmark  # noqa: F401
from test_personagens import ambiente  # noqa: F401


class _Transcritor:
    def __init__(self, texto, passo=.36):
        self.texto, self.passo = texto, passo

    def transcrever(self, _):
        return [{"text": w, "start": round(.05 + k * self.passo, 2), "end": round(.05 + (k + .9) * self.passo, 2)}
                for k, w in enumerate(self.texto.split())]


class _Quebrado:
    def transcrever(self, _):
        raise ErroStudio("A transcrição falhou.", "Tente de novo.")


def _situacoes(c, pid):
    return {k: e.situacao for k, e in Projeto.abrir(c, pid).estado.etapas.items()}


def _gravar(c, pid, arq, transcritor=None):
    texto = Projeto.abrir(c, pid).roteiro().parte_b.narracao
    return servico.preparar_narracao(c, pid, str(arq), transcritor=transcritor or _Transcritor(texto))


def test_narracao_nova_tira_o_ok_de_cenas_video_e_pacote(pronto_para_video, tmp_path):  # noqa: F811
    c, p = pronto_para_video
    _tom(p.pasta / "musica.mp3", 20, 440)
    servico.montar_video(c, p.id, render=_render_falso)
    servico.aprovar_etapa(c, p.id, "video")
    arq = p.pasta / "audio" / "sincronia.json"
    arq.write_text(json.dumps({**json.loads(arq.read_text()), "maior_trecho_sem_mudanca_s": 1.5}))
    arqs = gerar_pacote(Projeto.abrir(c, p.id))
    md = Path(arqs["pacote/conferencia.md"]).read_text(encoding="utf-8")
    assert "faixa-oculta-51-belchior.mp4" in md and "LUFS" in md and "VOZ-GUIA" not in md
    _gravar(c, p.id, _wav(tmp_path / "nova.wav", 50))
    s = _situacoes(c, p.id)
    assert (s["cenas"], s["video"], s["pacote"]) == ("pendente",) * 3
    assert s["personagens"] == "aprovada" and s["validacao"] == "aprovada"
    assert "narração" in Projeto.abrir(c, p.id).estado.etapas["video"].mensagem.lower()
    # o render antigo tem a voz antiga: não serve de base para refazer o som, nem com as cenas em dia
    q = Projeto.abrir(c, p.id)
    for e in ("narracao", "cenas"):
        q.estado.etapas[e].situacao = "aprovada"
    with pytest.raises(ErroStudio, match="versão anterior"):
        refazer_som(c, q)


def test_som_refeito_so_tira_o_ok_do_pacote(pronto_para_video):  # noqa: F811
    c, p = pronto_para_video
    _tom(p.pasta / "musica.mp3", 20, 440)
    servico.montar_video(c, p.id, render=_render_falso)
    Projeto.abrir(c, p.id).marcar("pacote", "pronta", "teste")
    servico.refazer_som(c, p.id)
    s = _situacoes(c, p.id)
    assert (s["cenas"], s["video"], s["pacote"]) == ("aprovada", "pronta", "pendente")


def test_guia_nao_passa_por_cima_da_gravacao_que_a_substituiu(cfg, ate_narracao, tmp_path):  # noqa: F811
    servico.narracao_guia(cfg, ate_narracao, falar=_falar)
    servico.narracao_guia(cfg, ate_narracao, falar=_falar)  # guia sobre guia pode
    _gravar(cfg, ate_narracao, _wav(tmp_path / "minha.wav", 50))
    pasta = Projeto.abrir(cfg, ate_narracao).pasta / "audio"
    assert (pasta / "voz-guia.wav").exists()  # o rascunho antigo continua na pasta
    antes = (pasta / "narracao.wav").read_bytes()
    with pytest.raises(ErroStudio, match="já tem uma narração sua"):
        servico.narracao_guia(cfg, ate_narracao, falar=_falar)
    assert (pasta / "narracao.wav").read_bytes() == antes


def test_transcricao_que_falha_nao_estraga_a_narracao_atual(cfg, ate_narracao, tmp_path):  # noqa: F811
    _gravar(cfg, ate_narracao, _wav(tmp_path / "a.wav", 50))
    pasta = Projeto.abrir(cfg, ate_narracao).pasta / "audio"
    foto = {a.name: a.read_bytes() for a in pasta.iterdir() if a.is_file()}
    antes = _situacoes(cfg, ate_narracao)
    with pytest.raises(ErroStudio, match="transcrição falhou"):
        _gravar(cfg, ate_narracao, _wav(tmp_path / "b.wav", 40), _Quebrado())
    assert {a.name: a.read_bytes() for a in pasta.iterdir()} == foto and _situacoes(cfg, ate_narracao) == antes


def test_produzir_usa_a_gravacao_nova_no_lugar_da_guia(cfg, ate_narracao, tmp_path):  # noqa: F811
    servico.narracao_guia(cfg, ate_narracao, falar=_falar)
    servico.aprovar_etapa(cfg, ate_narracao, "narracao")
    md = Path(gerar_pacote(Projeto.abrir(cfg, ate_narracao))["pacote/conferencia.md"]).read_text(encoding="utf-8")
    assert "VOZ-GUIA" in md
    tr = _Transcritor(Projeto.abrir(cfg, ate_narracao).roteiro().parte_b.narracao)
    minha = _wav(tmp_path / "minha.wav", 50)
    r = servico.produzir(cfg, ate_narracao, audio=str(minha), transcritor=tr)
    assert "narracao" in r["feito"]
    if _situacoes(cfg, ate_narracao)["narracao"] != "aprovada":
        servico.aprovar_etapa(cfg, ate_narracao, "narracao")
    r = servico.produzir(cfg, ate_narracao, audio=str(minha), transcritor=tr)  # a mesma gravação: não refaz
    assert "narracao" not in r["feito"]


def test_erro_diz_para_gerar_quando_a_etapa_esta_pendente(cfg, ate_narracao):  # noqa: F811
    with pytest.raises(ErroStudio) as e:
        Projeto.abrir(cfg, ate_narracao).pode_comecar("video")
    assert "fos cenas" in e.value.o_que_fazer


def test_cenas_txt_sem_tela_final():
    ps = [Palavra(w, k * .5, k * .5 + .45) for k, w in enumerate("uma frase que vai até o corte.".split())]
    assert "o último corte fecha o loop" in cenas_em_texto(sincronizar(ps, tela_final_s=0))
    assert "volta ao primeiro frame" in cenas_em_texto(sincronizar(ps, tela_final_s=5))


def test_desenho_novo_entregue_vale_mais_que_o_aprovado(pronto_para_video):  # noqa: F811
    c, p = pronto_para_video
    servico.aprovar_etapa(c, p.id, "cenas")  # guarda as cenas aprovadas
    build = p.pasta / "cenas" / "build.py"
    dados = json.loads((p.pasta / "cenas" / "estado.json").read_text())
    k = sorted(dados["blocos"], key=int)[-1]
    nova = {**dados["plano"][k], "indice": int(k), "codigo": "# desenho novo\n" + dados["blocos"][k]}
    r = servico.entregar_desenho(c, p.id, "cenas", {"cenas": [nova]})  # só a cena que mudou
    assert not r["problemas"] and build.read_text(encoding="utf-8").count("# desenho novo") == 1
    assert all(b in build.read_text(encoding="utf-8") for b in dados["blocos"].values())  # as outras continuam
