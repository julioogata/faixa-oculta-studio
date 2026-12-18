"""Módulo 2: expressão planejada por cena (plano da IA x o que a cena desenhou)."""

from __future__ import annotations

import json
import types

from faixa_oculta_studio.desenho.cenas import atores_da_cena, conferir_expressoes, gerar_cenas, montar_cortes
from faixa_oculta_studio.desenho.kit import pecas_studio
from faixa_oculta_studio.desenho.personagens import EXPRESSOES
from faixa_oculta_studio.ia import ClienteGravado
from test_cenas import PALAVRAS, SINC, com_narracao  # noqa: F401
from test_personagens import ambiente  # noqa: F401

EXPR = ["surpresa", "alegre", "preocupada", "neutra", "alegre"]
ANG = ["frente", "tres_quartos", "frente", "tres_quartos", "frente"]


def _codigo(expr=EXPR, ang=ANG):
    return "\n".join(f'add({i}, "c{i}-x", ator(belchior51, "b{i}", 360, 1000, 1.0, "{e}", "{a}", arm_l=(30, None)), '
                     f'\'<p class="big">CENA {i}</p>\', lambda d: "")' for i, (e, a) in enumerate(zip(expr, ang))) + "\n"


def _resp(codigo, expr=EXPR, ang=ANG, funcao="belchior51"):
    return json.dumps({"codigo": codigo, "observacoes": "", "cenas": [
        {"indice": i, "resumo": "x", "objeto_central": True,
         "personagens": [{"funcao": funcao, "pid": f"b{i}", "expressao": e, "angulo": a, "motivo": "fala"}]}
        for i, (e, a) in enumerate(zip(expr, ang))]})


def _preparar(p):
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)


def test_expressoes_da_peca_iguais_as_da_ficha():
    ns = {"desenhos": types.SimpleNamespace(face=None), "_p": lambda *a, **k: ""}
    exec(pecas_studio()["personagens999.py"], ns)  # noqa: S102 - peça do próprio Studio
    assert ns["EXPRESSOES_FOS"] == EXPRESSOES


def test_plano_cumprido_passa_e_vai_para_a_folha(com_narracao):  # noqa: F811
    cfg, p, kit = com_narracao
    _preparar(p)
    res = gerar_cenas(cfg, p, ClienteGravado([_resp(_codigo())]), kit=kit, conferir_visual=False, medir_layout=False)
    assert res.problemas == [] and res.tentativas == 1
    plano = json.loads((p.pasta / "cenas" / "expressoes.json").read_text())
    assert [c["personagens"][0]["expressao"] for c in plano] == EXPR
    folha = (p.pasta / "cenas" / "folha.html").read_text()
    assert "belchior51 surpresa" in folha and "belchior51 alegre 3/4" in folha
    build = (p.pasta / "cenas" / "build.py").read_text()
    assert 'ator(belchior51, "b0", 360, 1000, 1.0, "surpresa"' in build


def test_cena_fora_do_plano_volta_para_corrigir(com_narracao):  # noqa: F811
    cfg, p, kit = com_narracao
    _preparar(p)
    errado = _codigo(expr=["surpresa", "neutra", "preocupada", "neutra", "alegre"])  # cena 1 desenhou neutra
    cli = ClienteGravado([_resp(errado), _resp(_codigo())])
    res = gerar_cenas(cfg, p, cli, kit=kit, conferir_visual=False, medir_layout=False)
    assert res.tentativas == 2 and res.problemas == []
    assert "cena 1: b1: o plano pede belchior51 alegre tres_quartos, a cena desenhou belchior51 neutra" in cli.pedidos[1].mensagem


def test_sem_variacao_e_personagem_nao_aprovado(com_narracao):  # noqa: F811
    cfg, p, kit = com_narracao
    _preparar(p)
    igual = ["neutra"] * 5
    cli = ClienteGravado([_resp(_codigo(expr=igual), expr=igual)] * 5)
    res = gerar_cenas(cfg, p, cli, kit=kit, conferir_visual=False, medir_layout=False)
    assert any("mesma expressão" in x["problema"] for x in res.problemas)
    assert p.estado.etapas["cenas"].situacao == "parada"


def test_conferencia_direta():
    cortes = montar_cortes(SINC, PALAVRAS, ["SEGUE"])
    arte = ('<g data-fos-ator="sandy" data-fos-pid="s1" data-fos-expressao="alegre" data-fos-angulo="frente">'
            '<g id="s1-head"></g></g><g id="x9-head"></g>')
    assert atores_da_cena(arte) == [{"funcao": "sandy", "pid": "s1", "expressao": "alegre", "angulo": "frente"}]
    previa = {"cenas": [{"inicio": 0.0, "art": arte}]}
    plano = [{"indice": 0, "personagens": [
        {"funcao": "sandy", "pid": "s1", "expressao": "alegre", "angulo": "frente", "motivo": ""},
        {"funcao": "feio", "pid": "f1", "expressao": "neutra", "angulo": "frente", "motivo": ""}]}]
    problemas, avisos = conferir_expressoes(cortes, plano, previa, {"sandy"})
    textos = [x["problema"] for x in problemas]
    assert any("feio não é personagem aprovado" in t for t in textos)
    assert any("a cena não desenha ator(feio" in t for t in textos)
    assert avisos == ["cena 0: rosto desenhado sem ator() (x9); a expressão não foi conferida"]
