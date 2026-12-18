"""Módulo 6: medidas dos formatos e legenda no lugar certo."""

from __future__ import annotations

import ast

from faixa_oculta_studio.desenho.cenas import Corte, cabecalho_build, formato_do_cabecalho
from faixa_oculta_studio.desenho.formatos import LAYOUTS, ajustar_legendas, regras_do_formato
from faixa_oculta_studio.desenho.kit import PASTA_PECAS_STUDIO


def test_medidas_iguais_no_studio_e_na_peca():
    arvore = ast.parse((PASTA_PECAS_STUDIO / "personagens997.py").read_text(encoding="utf-8"))
    peca = next(ast.literal_eval(n.value) for n in arvore.body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FOS_LAYOUTS")
    for nome, lay in LAYOUTS.items():
        assert peca[nome] == (lay.largura, lay.altura, lay.chao, lay.topo, lay.legenda[1])
    assert LAYOUTS["reels"].legenda == (960, 1110) and LAYOUTS["reels"].titulo_min == 256


def test_cabecalho_do_formato():
    cortes = [Corte(0, 0, 2, "", "capa"), Corte(1, 2, 4, "", "loop")]
    assert "fos_formato" not in cabecalho_build("x", 1, cortes, 3.0)
    cab = cabecalho_build("x", 1, cortes, 3.0, "youtube")
    assert formato_do_cabecalho(cab) == "youtube" and formato_do_cabecalho("") == "reels"
    assert regras_do_formato(LAYOUTS["reels"]) == "" and "1280x720" in regras_do_formato(LAYOUTS["youtube"])


def test_legenda_desce_para_a_faixa_do_formato(tmp_path):
    (tmp_path / "compositions").mkdir()
    arq = tmp_path / "compositions" / "legendas.html"
    arq.write_text("<style>.cg { position:absolute; left:0; right:0; top:985px; }</style>")
    ajustar_legendas(tmp_path, LAYOUTS["reels"])
    assert "top:985px" in arq.read_text()
    ajustar_legendas(tmp_path, LAYOUTS["youtube"])
    assert "top:572px" in arq.read_text()
