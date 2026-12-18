"""Etapa de cenas: cortes pela narração, prévia do build no kit, estrutura e regeração (IA gravada)."""

from __future__ import annotations

import json

import pytest

from faixa_oculta_studio.desenho.cenas import cabecalho_build, gerar_cenas, montar_cortes, montar_folha_html
from faixa_oculta_studio.ia import ClienteGravado
from test_personagens import _resposta, ambiente  # noqa: F401 - fixture reaproveitada
from faixa_oculta_studio.desenho.personagens import gerar_personagens

SINC = {"audio_s": 6.0, "total_s": 11.0, "tela_final_s": 5.0,
        "cenas": [{"inicio_s": 0.0, "fim_s": 3.0, "batidas_s": [1.5]}, {"inicio_s": 3.0, "fim_s": 6.0, "batidas_s": []}]}
PALAVRAS = [{"text": t, "start": s, "end": s + 0.4} for t, s in
            (("Belchior", 0.1), ("sumiu.", 0.6), ("Ninguém", 1.6), ("achou.", 2.2), ("Nove", 3.1), ("janelas.", 3.6))]


def test_cortes_pela_narracao_e_tela_final():
    c = montar_cortes(SINC, PALAVRAS, ["SEGUE A FAIXA"])
    assert [x.tipo for x in c] == ["capa", "narracao", "narracao", "tela_final", "loop"]
    assert [x.inicio_s for x in c] == [0.0, 1.5, 3.0, 6.0, 8.5] and c[-1].fim_s == 11.0
    assert c[0].texto == "Belchior sumiu." and c[2].texto == "Nove janelas." and c[3].texto == "SEGUE A FAIXA"
    cab = cabecalho_build("Belchior", 51, c, 6.0)
    assert "T = [0.00, 1.50, 3.00, 6.00, 8.50, 11.00]" in cab and "DUR = 11.00" in cab


CAPA_OVER = ('<h1 class="big" style="position:absolute;top:400px;left:50px;right:50px;font-size:90px;margin:0">'
             'BELCHIOR <span class="sun">SUMIU</span></h1>')
COMUM = f"CAPA = lambda p: belchior51(p, 360, 1000, 1.0)\nTIT = {CAPA_OVER!r}\n"


def _bloco(i, n=5, extra=""):
    if i in (0, n - 1):  # capa e loop: mesma arte e mesmo título
        return f'add({i}, "c{i}-capa", CAPA("k{i}"), TIT, lambda d: ""){extra}'
    return (f'add({i}, "c{i}-x", belchior51("b{i}", 360, 1000, 1.0), '
            f'\'<p style="position:absolute;top:200px;left:40px;margin:0">CENA {i}</p>\', lambda d: ""){extra}')


def _codigo(n=5, pular=None):
    return {i: _bloco(i, n) for i in range(n) if i != pular}


def _resp_cenas(codigo, so=None):
    if isinstance(codigo, str):  # formato antigo: um código só
        return json.dumps({"codigo": codigo, "observacoes": "",
                           "cenas": [{"indice": i, "resumo": "x", "objeto_central": True} for i in range(5)]})
    idx = so if so is not None else range(5)
    return json.dumps({"comum": "" if so is not None else COMUM, "observacoes": "", "cenas": [
        {"indice": i, "resumo": "x", "objeto_central": True, "personagens": [], "codigo": codigo.get(i, "")} for i in idx]})


@pytest.fixture
def com_narracao(ambiente):  # noqa: F811
    cfg, p, kit = ambiente
    gerar_personagens(cfg, p, ClienteGravado([_resposta()]), kit=kit, numero=51, conferir_visual=False)
    p.aprovar("personagens")
    (p.pasta / "audio" / "sincronia.json").write_text(json.dumps(SINC))
    (p.pasta / "audio" / "palavras.json").write_text(json.dumps(PALAVRAS))
    p.marcar("narracao", "aprovada", "teste")
    p.salvar()
    return cfg, p, kit


def test_gera_cenas_e_folha(com_narracao):
    cfg, p, kit = com_narracao
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    cli = ClienteGravado([_resp_cenas(_codigo())])
    res = gerar_cenas(cfg, p, cli, kit=kit, conferir_visual=False)
    assert res.problemas == [] and res.tentativas == 1
    build = (p.pasta / "cenas" / "build.py").read_text()
    assert build.startswith("#!/usr/bin/env python3") and build.rstrip().endswith("finish()")
    folha = (p.pasta / "cenas" / "folha.html").read_text()
    assert folha.count('class="cel"') == 5 and "Belchior sumiu." in folha
    assert "personagens51.py" in cli.pedidos[0].mensagem and "def belchior51" in cli.pedidos[0].mensagem
    assert p.estado.etapas["cenas"].situacao == "pronta"


def test_regera_quando_falta_cena(com_narracao):
    cfg, p, kit = com_narracao
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    cli = ClienteGravado([_resp_cenas(_codigo(pular=2)), _resp_cenas(_codigo(), so=[2])])
    res = gerar_cenas(cfg, p, cli, kit=kit, conferir_visual=False)
    assert res.tentativas == 2 and res.problemas == []
    assert "REFAZER SÓ AS CENAS 2" in cli.pedidos[1].mensagem


def test_erro_no_build_vira_correcao(com_narracao):
    cfg, p, kit = com_narracao
    cfg.geracao.max_regeracoes_por_cena = 1
    cli = ClienteGravado([_resp_cenas("add(0, 'c0', nao_existe(), '', '')\n")])
    res = gerar_cenas(cfg, p, cli, kit=kit, conferir_visual=False, limite=1)
    assert "NameError" in res.problemas[0]["problema"] and "linha" in res.problemas[0]["problema"]
    assert p.estado.etapas["cenas"].situacao == "parada"


def test_folha_marca_cena_que_faltou():
    c = montar_cortes(SINC, PALAVRAS, [])
    pagina, w, h = montar_folha_html(c, [{"inicio": 0.0, "art": "<circle r='5'/>", "over": "", "dark": False}], "")
    assert pagina.count("sem cena") == len(c) - 1 and w > 0 and h > 0


def test_refaz_so_a_cena_que_falhou(com_narracao):
    cfg, p, kit = com_narracao
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    ruim = _codigo()
    ruim[2] = ruim[2].replace("top:200px", "top:1000px")  # texto na faixa da legenda
    ruim[3] = 'add(3, "c3-x", nao_existe(), "", lambda d: "")'  # erro só nesta cena
    cli = ClienteGravado([_resp_cenas(ruim), _resp_cenas(_codigo(), so=[3]), _resp_cenas(_codigo(), so=[2])])
    res = gerar_cenas(cfg, p, cli, kit=kit, conferir_visual=False)
    assert res.problemas == [] and res.tentativas == 3
    assert "REFAZER SÓ AS CENAS 3" in cli.pedidos[1].mensagem and "NameError" in cli.pedidos[1].mensagem
    assert "REFAZER SÓ AS CENAS 2" in cli.pedidos[2].mensagem and "faixa da legenda" in cli.pedidos[2].mensagem
    estado = json.loads((p.pasta / "cenas" / "estado.json").read_text())
    assert estado["refeitas"] == {"3": 1, "2": 1} and estado["blocos"]["1"] == _codigo()[1]


def test_titulo_fora_da_area_e_loop_diferente(com_narracao):
    cfg, p, kit = com_narracao
    cfg.geracao.max_regeracoes_por_cena = 1
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    ruim = _codigo()
    ruim[4] = 'add(4, "c4-x", belchior51("b4", 100, 600, .5), "", lambda d: "")'
    resp = json.loads(_resp_cenas(ruim))
    resp["comum"] = resp["comum"].replace("top:400px", "top:60px")
    res = gerar_cenas(cfg, p, ClienteGravado([json.dumps(resp)] * 2), kit=kit, conferir_visual=False)
    textos = " ".join(x["problema"] for x in res.problemas)
    assert "título da capa fora da área segura" in textos and "loop não volta igual à capa" in textos
    assert res.refazer == [0, 4] and p.estado.etapas["cenas"].situacao == "parada"
    assert "REFAZER SÓ AS CENAS 0, 4" in (p.pasta / "cenas" / "pedido.md").read_text()
