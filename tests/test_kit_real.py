"""Testes com o kit de verdade (só no Mac do Julio ou numa cópia do kit).

Rodam quando FOS_KIT_REAL aponta para a pasta kit/ (ex.: ~/Desktop/Skills Claudio/faixa-oculta/kit).
As imagens saem em FOS_SAIDA (padrão: pasta temporária) para o Julio olhar.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from faixa_oculta_studio.desenho.cenas import Corte, atores_da_cena, cabecalho_build, conferir_expressoes, montar_folha_html
from faixa_oculta_studio.desenho.kit import Kit
from faixa_oculta_studio.desenho.rasterizar import para_png

KIT = os.environ.get("FOS_KIT_REAL")
pytestmark = pytest.mark.skipif(not KIT, reason="precisa de FOS_KIT_REAL (pasta do kit de verdade)")


@pytest.fixture
def saida(tmp_path: Path) -> Path:
    p = Path(os.environ.get("FOS_SAIDA") or tmp_path).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


CENAS_EXPRESSAO = [
    ("ACORDOU!", 'floor(905) + ator(sandy, "s0", 360, 1100, 1.0, "surpresa", "frente", arm_l=(130, None), arm_r=(-130, None))',
     [("sandy", "s0", "surpresa", "frente")]),
    ("O SEGREDO", 'floor(905) + ator(noely, "n1", 210, 1080, .84, "preocupada", "tres_quartos") + '
                  'ator(feio, "f1", 520, 1080, .9, "alegre", "tres_quartos", flip=True)',
     [("noely", "n1", "preocupada", "tres_quartos"), ("feio", "f1", "alegre", "tres_quartos")]),
    ("NO ESTÚDIO", 'floor(905) + ator(sandy, "s2", 230, 1080, .9, "alegre", "tres_quartos", arm_r=(-150, "mic")) + '
                   'ator(junior, "j2", 520, 1080, .9, "neutra", "tres_quartos", flip=True)',
     [("sandy", "s2", "alegre", "tres_quartos"), ("junior", "j2", "neutra", "tres_quartos")]),
    ("VIROU HIT", 'floor(905) + ator(junior, "j3", 360, 1100, 1.0, "alegre", "frente")',
     [("junior", "j3", "alegre", "frente")]),
]


def test_expressao_planejada_no_kit_real(saida: Path):
    kit = Kit(Path(KIT).expanduser())
    cortes = [Corte(i, i * 2.0, i * 2.0 + 2.0, t, "narracao") for i, (t, _, _) in enumerate(CENAS_EXPRESSAO)]
    cab = cabecalho_build("Teste do módulo 2", 999, cortes, 8.0)
    codigo = "".join(f'add({i}, "c{i}-t", {arte}, cst("st{i}", "{t}", TOP, 110), lambda d: "")\n'
                     for i, (t, arte, _) in enumerate(CENAS_EXPRESSAO))
    previa = kit.previa_build(cab, codigo)
    assert "erro" not in previa, previa.get("erro")
    plano = [{"indice": i, "personagens": [dict(zip(("funcao", "pid", "expressao", "angulo"), a), motivo="teste")
                                            for a in atores]} for i, (_, _, atores) in enumerate(CENAS_EXPRESSAO)]
    problemas, avisos = conferir_expressoes(cortes, plano, previa, {"sandy", "noely", "feio", "junior"})
    assert problemas == [] and avisos == []
    assert atores_da_cena(previa["cenas"][1]["art"])[1] == {"funcao": "feio", "pid": "f1", "expressao": "alegre",
                                                            "angulo": "tres_quartos"}
    pagina, larg, alt = montar_folha_html(cortes, previa["cenas"], previa["css"], colunas=4, escala=0.5, plano=plano)
    (saida / "modulo2-expressoes.html").write_text(pagina, encoding="utf-8")
    png = para_png(saida / "modulo2-expressoes.html", saida / "modulo2-expressoes.png", larg, alt)
    assert png.stat().st_size > 50_000


def test_conferencia_cena_a_cena_no_50(saida: Path):
    """As 29 cenas do #50 (aprovado e publicado) passam na medição; uma cena estragada é apontada sozinha."""
    from faixa_oculta_studio.desenho.kit import LINHA_CARREGAR
    from faixa_oculta_studio.desenho.medir import conferir_cenas

    kit = Kit(Path(KIT).expanduser())
    video = kit.pasta.parent / "video-50"
    build = (video / "build.py").read_text(encoding="utf-8")
    i = build.index(LINHA_CARREGAR) + len(LINHA_CARREGAR)
    cab, cod = build[:i], build[i:].replace("finish()", "")
    extras = {"personagens50.py": (video / "personagens50.py").read_text(encoding="utf-8")}
    previa = kit.previa_build(cab, cod, extras)
    tipos = ["capa"] + ["narracao"] * 24 + ["tela_final"] * 3 + ["loop"]
    cortes = [Corte(k, c["inicio"], c["inicio"] + c["d"], "", tipos[k]) for k, c in enumerate(previa["cenas"])]
    assert len(cortes) == 29 and conferir_cenas(cortes, previa) == []
    estragado = kit.previa_build(cab, cod.replace('cst("st8", f\'{OR("SEGREDO!")}\', TOP, 150)',
                                                  'cst("st8", f\'{OR("SEGREDO!")}\', 1000, 150)'), extras)
    problemas = conferir_cenas(cortes, estragado)
    assert [p["cena"] for p in problemas] == [8] and "faixa da legenda" in problemas[0]["problema"]


def test_moldes_locais_no_kit_real(saida: Path):
    """Módulo 5: o rascunho por moldes roda no kit, passa na medição (título 20–80%, legenda, loop) e no plano."""
    from faixa_oculta_studio.desenho.cenas import ler_resposta, montar_codigo
    from faixa_oculta_studio.desenho.medir import conferir_cenas
    from faixa_oculta_studio.desenho.moldes import rascunho_por_moldes

    kit = Kit(Path(KIT).expanduser())
    textos = [("", "capa"), ("Em 1997 a Sandy acordou com uma música", "narracao"),
              ("Noely e o Feio guardaram o segredo", "narracao"), ("Virou hit no Brasil inteiro", "narracao"),
              ("O Junior teve uma ideia", "narracao"), ("Ninguém sabia por quê", "narracao"),
              ("SEGUE A FAIXA", "tela_final"), ("", "loop")]
    cortes = [Corte(i, i * 2.0, i * 2.0 + 2.0, t, tipo) for i, (t, tipo) in enumerate(textos)]
    pers = [{"funcao": f, "nome": f.capitalize()} for f in ("sandy", "noely", "feio", "junior")]
    resp = rascunho_por_moldes(cortes, pers, "A Sandy cantou pra secretária eletrônica", ["SECRETÁRIA"])
    estado = ler_resposta(resp, None, len(cortes))
    cab = cabecalho_build("Teste do módulo 5", 999, cortes, 14.0)
    codigo, _ = montar_codigo(estado, cab.count("\n"))
    previa = kit.previa_build(cab, codigo)
    assert "erro" not in previa, previa.get("erro")
    assert conferir_cenas(cortes, previa) == []
    plano = [estado["plano"][str(i)] for i in range(len(cortes))]
    problemas, _ = conferir_expressoes(cortes, plano, previa, {p["funcao"] for p in pers})
    assert problemas == []
    pagina, larg, alt = montar_folha_html(cortes, previa["cenas"], previa["css"], colunas=4, escala=0.5, plano=plano)
    (saida / "modulo5-moldes.html").write_text(pagina, encoding="utf-8")
    assert para_png(saida / "modulo5-moldes.html", saida / "modulo5-moldes.png", larg, alt).stat().st_size > 50_000


@pytest.mark.parametrize("formato", ["youtube", "quadrado", "feed45"])
def test_formatos_recompostos_no_kit_real(saida: Path, formato: str):
    """Módulo 6: as mesmas cenas dos moldes recompostas em 16:9, 1:1 e 4:5 passam na medição do formato."""
    from faixa_oculta_studio.desenho.cenas import ler_resposta, montar_codigo
    from faixa_oculta_studio.desenho.formatos import LAYOUTS
    from faixa_oculta_studio.desenho.medir import conferir_cenas
    from faixa_oculta_studio.desenho.moldes import rascunho_por_moldes

    kit = Kit(Path(KIT).expanduser())
    lay = LAYOUTS[formato]
    textos = [("", "capa"), ("Em 1997 a Sandy acordou com uma música", "narracao"),
              ("Noely e o Feio guardaram o segredo", "narracao"), ("Virou hit no Brasil inteiro", "narracao"),
              ("O Junior teve uma ideia", "narracao"), ("SEGUE A FAIXA", "tela_final"), ("", "loop")]
    cortes = [Corte(i, i * 2.0, i * 2.0 + 2.0, t, tipo) for i, (t, tipo) in enumerate(textos)]
    pers = [{"funcao": f, "nome": f.capitalize()} for f in ("sandy", "noely", "feio", "junior")]
    estado = ler_resposta(rascunho_por_moldes(cortes, pers, "A Sandy cantou pra secretária eletrônica", ["SECRETÁRIA"]),
                          None, len(cortes))
    cab = cabecalho_build("Teste do módulo 6", 999, cortes, 12.0, formato)
    codigo, _ = montar_codigo(estado, cab.count("\n"))
    previa = kit.previa_build(cab, codigo)
    assert "erro" not in previa, previa.get("erro")
    assert f'viewBox="0 0 {lay.largura} {lay.altura}"' in previa["css"] or f"width:{lay.largura}px" in previa["css"]
    assert conferir_cenas(cortes, previa, lay) == []
    pagina, larg, alt = montar_folha_html(cortes, previa["cenas"], previa["css"], colunas=4, escala=0.4, lay=lay)
    (saida / f"modulo6-{formato}.html").write_text(pagina, encoding="utf-8")
    assert para_png(saida / f"modulo6-{formato}.html", saida / f"modulo6-{formato}.png", larg, alt).stat().st_size > 50_000


def test_youtube_longo_no_kit_real(saida: Path):
    """Módulo 7: cenas do perfil longo em 16:9, sem loop, terminando na tela de próximo vídeo, fundo pautado."""
    from faixa_oculta_studio.desenho.cenas import ler_resposta, montar_codigo
    from faixa_oculta_studio.desenho.formatos import LAYOUTS
    from faixa_oculta_studio.desenho.medir import conferir_cenas
    from faixa_oculta_studio.desenho.moldes import rascunho_por_moldes
    from faixa_oculta_studio.perfil_longo import problemas_de_fundo

    kit = Kit(Path(KIT).expanduser())
    lay = LAYOUTS["youtube"]
    textos = [("", "capa"), ("Em 1997 a Sandy acordou com uma música", "narracao"),
              ("Noely e o Feio guardaram o segredo", "narracao"), ("SEGUE A FAIXA", "tela_final"), ("", "proximo")]
    cortes = [Corte(i, i * 2.0, i * 2.0 + 2.0, t, tipo) for i, (t, tipo) in enumerate(textos)]
    pers = [{"funcao": f, "nome": f.capitalize()} for f in ("sandy", "noely", "feio")]
    estado = ler_resposta(rascunho_por_moldes(cortes, pers, "A Sandy cantou pra secretária eletrônica", ["SECRETÁRIA"]),
                          None, len(cortes))
    cab = cabecalho_build("Teste do módulo 7", 999, cortes, 8.0, "youtube")
    codigo, _ = montar_codigo(estado, cab.count("\n"))
    previa = kit.previa_build(cab, codigo)
    assert "erro" not in previa, previa.get("erro")
    assert conferir_cenas(cortes, previa, lay) == []
    assert problemas_de_fundo(previa["cenas"], list(range(len(cortes)))) == []
    pagina, larg, alt = montar_folha_html(cortes, previa["cenas"], previa["css"], colunas=3, escala=0.4, lay=lay)
    (saida / "modulo7-youtube-longo.html").write_text(pagina, encoding="utf-8")
    assert para_png(saida / "modulo7-youtube-longo.html", saida / "modulo7-youtube-longo.png", larg, alt).stat().st_size > 50_000
