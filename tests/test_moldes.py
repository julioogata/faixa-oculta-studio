"""Módulo 5: rascunho das cenas pelos moldes locais (sem IA)."""

from __future__ import annotations

import ast
import re

from faixa_oculta_studio.desenho.cenas import Corte
from faixa_oculta_studio.desenho.moldes import expressao_do_texto, palavra_chave, rascunho_por_moldes

CORTES = [Corte(0, 0, 2, "", "capa"), Corte(1, 2, 4, "Em 1997 a Sandy acordou", "narracao"),
          Corte(2, 4, 6, "Noely e o Feio guardaram o segredo", "narracao"), Corte(3, 6, 8, "Virou hit no Brasil", "narracao"),
          Corte(4, 8, 10, "Ela pensou numa ideia", "narracao"), Corte(5, 10, 12, "SEGUE A FAIXA", "tela_final"),
          Corte(6, 12, 14, "", "loop")]
PERS = [{"funcao": "sandy", "nome": "Sandy"}, {"funcao": "noely", "nome": "Noely"}, {"funcao": "feio", "nome": "Feio"}]


def test_rascunho_tem_uma_cena_por_corte_e_capa_igual_ao_loop():
    r = rascunho_por_moldes(CORTES, PERS, "A Sandy cantou pra secretária eletrônica", ["SECRETÁRIA"])
    cods = [c["codigo"] for c in r["cenas"]]
    assert [c["indice"] for c in r["cenas"]] == list(range(7))
    for i, cod in enumerate(cods):
        ast.parse(cod)
        assert cod.startswith(f"add({i}, *m_")
    assert cods[0].replace("(0", "(6") == cods[6]
    assert 'ORD("SECRETÁRIA")' in cods[0] and "m_cine(1" in cods[1] and '"calendario", "1997"' in cods[1]
    assert "m_cine(2" in cods[2] and "m_tela_final(5" in cods[5] and '"SEGUE A FAIXA"' in cods[5]
    planos = [re.search(r'plano="(\w+)", camera="(\w+)"', c).groups() for c in cods[1:5]]
    assert all(a[0] != b[0] for a, b in zip(planos, planos[1:]))  # nunca o mesmo enquadramento em cortes seguidos
    # plano de expressões com os pids que os moldes usam
    assert [x["pid"] for x in r["cenas"][2]["personagens"]] == ["p2a", "p2b"]
    assert r["cenas"][0]["personagens"][0]["pid"] == "cp00"


def test_expressao_e_palavra_chave():
    assert expressao_do_texto("Ela acordou!") == "surpresa"
    assert expressao_do_texto("o problema começou") == "preocupada"
    assert expressao_do_texto("virou sucesso") == "alegre"
    assert expressao_do_texto("andou na rua", "neutra") == "alegre"
    assert palavra_chave("cantou pra secretária", ["SECRETÁRIA"]) == "SECRETÁRIA"
    assert palavra_chave("e ela gravou", []) == "GRAVOU"
