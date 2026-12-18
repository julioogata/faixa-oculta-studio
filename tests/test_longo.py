"""Módulo 7: perfil YouTube longo (3–5 min, capítulos, sem loop, tela de próximo vídeo)."""

from __future__ import annotations

from faixa_oculta_studio.desenho.cenas import Corte, montar_cortes
from faixa_oculta_studio.desenho.moldes import rascunho_por_moldes
from faixa_oculta_studio.perfil_longo import capitulos, capitulos_reais, descricao_youtube, problemas_de_fundo
from faixa_oculta_studio.roteiro.modelo import CenaRoteiro
from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab, perfil_do_texto
from faixa_oculta_studio.validacao.checklist import Status, ids_dos_itens, validar


def _longo(texto_belchior):
    r = ler_roteiro_ab(texto_belchior)
    r.perfil = "youtube_longo"
    r.parte_a.cenas = [
        CenaRoteiro(1, 0, 4, "thumbnail, capítulo 1 — o sumiço", "capa"),
        CenaRoteiro(2, 4, 20, "gancho", "x"), CenaRoteiro(3, 20, 40, "conflito", "x"), CenaRoteiro(4, 40, 60, "virada", "x"),
        CenaRoteiro(5, 60, 64, "capítulo 2 — a fuga", "x"), CenaRoteiro(6, 64, 90, "gancho", "x"),
        CenaRoteiro(7, 90, 120, "conflito", "x"), CenaRoteiro(8, 120, 150, "virada", "x"),
        CenaRoteiro(9, 150, 154, "capítulo 3 — a volta", "x"), CenaRoteiro(10, 154, 180, "gancho e conflito", "x"),
        CenaRoteiro(11, 180, 220, "virada", "x"), CenaRoteiro(12, 220, 225, "tela final", "tela de próximo vídeo"),
    ]
    r.parte_b.narracao = " ".join([r.parte_b.narracao] * 5)  # ~3,5 min
    return r


def test_perfil_pelo_texto():
    assert perfil_do_texto("Perfil: YouTube longo\n") == "youtube_longo"
    assert perfil_do_texto("Formato: vídeo longo") == "youtube_longo"
    assert perfil_do_texto("Roteiro Reels") == "reels"


def test_checklist_do_longo(config, texto_belchior):
    r = _longo(texto_belchior)
    v = validar(r, config)
    ids = {x.id for x in v.resultados}
    assert ids == set(ids_dos_itens("youtube_longo"))
    assert {"loop", "virada_30_45", "gancho_meio", "duracao"}.isdisjoint(ids)
    s = {x.id: x.status for x in v.resultados}
    assert s["capitulos"] is Status.OK and s["fim_proximo_video"] is Status.OK
    assert s["duracao_longo"] in (Status.OK, Status.CONFERIR)
    # regras do Reels continuam iguais para o Reels
    assert "loop" in ids_dos_itens("reels") and "capitulos" not in ids_dos_itens("reels")


def test_capitulo_sem_virada_e_loop_no_fim_falham(config, texto_belchior):
    r = _longo(texto_belchior)
    r.parte_a.cenas[10].rotulo = "gancho"
    r.parte_a.cenas[-1].descricao = "volta ao primeiro frame (loop)"
    s = {x.id: x for x in validar(r, config).resultados}
    assert s["capitulos"].status is Status.FALHOU and "cap. 3 sem virada" in s["capitulos"].detalhe
    assert s["fim_proximo_video"].status is Status.FALHOU


def test_descricao_com_capitulos(texto_belchior):
    r = _longo(texto_belchior)
    assert [c.titulo for c in capitulos(r)] == ["O sumiço", "A fuga", "A volta"]
    assert capitulos_reais(r, 450.0)[1] == (120.0, "A fuga")  # tempos levados para a narração real
    texto, avisos = descricao_youtube(r, 225.0)
    assert texto.startswith(r.parte_b.legenda_seo.strip()) and "00:00 O sumiço\n01:00 A fuga\n02:30 A volta" in texto
    assert avisos == []


def test_sem_loop_termina_na_tela_de_proximo_video():
    sinc = {"audio_s": 6.0, "total_s": 11.0, "cenas": [{"inicio_s": 0.0}, {"inicio_s": 3.0}]}
    pal = [{"text": "Oi", "start": 0.1, "end": 0.4}, {"text": "fim", "start": 3.2, "end": 3.6}]
    c = montar_cortes(sinc, pal, ["SEGUE A FAIXA"], loop=False)
    assert [x.tipo for x in c] == ["capa", "narracao", "tela_final", "proximo"]
    r = rascunho_por_moldes(c, [{"funcao": "sandy", "nome": "Sandy"}], "Teste", [])
    assert "m_proximo(3" in r["cenas"][-1]["codigo"]
    assert problemas_de_fundo([{"art": '<g id="ry2">'}], [2])[0]["cena"] == 2
    assert problemas_de_fundo([{"art": "<path/>"}], [2]) == []


def test_corte_tipo_doc():
    assert Corte(0, 0, 1, "", "proximo").tipo == "proximo"


def test_titulo_do_capitulo_para_na_virgula(texto_belchior):
    r = _longo(texto_belchior)
    r.parte_a.cenas[4].rotulo = "capítulo 2 — a fuga, gancho"
    assert capitulos(r)[1].titulo == "A fuga" and "gancho" in capitulos(r)[1].papeis
