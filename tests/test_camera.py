"""Linguagem de cinema: enquadramentos, câmeras com limite, emendas casadas; o padrão aprovado em 20 e 21/12/2026."""

import json

from faixa_oculta_studio.desenho import cinema
from faixa_oculta_studio.desenho.cenas import REGRAS_CENAS, Corte, conferir_camera
from faixa_oculta_studio.desenho.kit import Kit
from faixa_oculta_studio.montagem.vida import aplicar_vida

PLANOS = ["contra", "medio", "holandes", "plongee", "perto", "aberto", "forcada", "medio", "contra"]
CAMERAS = ["crash", "leve", "dolly", "empurra", "contra", "recua", "rampa", "varre", "leve"]


def _conferir(muda=(), n=9, dur=2.0):
    marcas = [dict(plano=p, camera=c, entra="", sai="") for p, c in zip(PLANOS[:n], CAMERAS)]
    for i, k in muda:
        marcas[i] = {**marcas[i], **k} if k else None
    cortes = [Corte(i, i * dur, i * dur + dur, "x", "narracao") for i in range(n)]
    r = conferir_camera(cortes, {"cenas": [{"inicio": i * dur, "cinema": json.dumps(m) if m else ""} for i, m in enumerate(marcas)]})
    return [(p["cena"], p["problema"]) for p in r]


def test_direcao_boa_passa_e_video_curto_nao_entra():
    assert _conferir() == [] and _conferir([(0, None)], n=5) == []


def test_aponta_cada_fuga_do_padrao():
    assert [c for c, _ in _conferir([(3, None)])] == [3]
    assert "igual ao do corte anterior" in _conferir([(1, {"plano": "contra"})])[0][1]
    assert "ousados seguidos" in _conferir([(1, {"camera": "crash"})])[0][1]
    assert "emenda quebrada" in _conferir([(1, {"sai": "esquerda"}), (2, {"entra": "direita"})])[0][1]
    assert _conferir([(1, {"sai": "esquerda"}), (2, {"entra": "esquerda"})]) == []
    assert len([x for x in _conferir(dur=4.5) if "divida" in x[1]]) == 9
    assert {c for c, t in _conferir(dur=1.0) if "pelo menos" in t} == {2}  # dolly em cena curta
    assert any("enquadramento(s)" in t for _, t in _conferir([(i, {"plano": ("medio", "perto")[i % 2]}) for i in range(9)]))


CENAS = "\n".join(f'add({k}, *m_cine({k}, "x", "parede_creme", {a}, carimbo="OI", quando={k * 2 + 1.2}, impacto={k * 2 + 1.2}{extra}))' for k, (a, extra) in enumerate(
    [("[(fos_vilao, 'vilao')]", f', plano="{p}", camera="{c}"') for p, c in (("contra", "contra"), ("plongee", "empurra"), ("extremo", "crash"), ("holandes", "recua"), ("aberto", "dolly"), ("perto", "varre"), ("forcada", "rampa"))]
    + [("[(fos_vilao, 'vilao'), (fos_vilao, 'triste')]", x) for x in (', plano="ombro"', ', camera="whip"')]
    + [("[(fos_vilao, 'dura')]", f', acao="{a}", antes="neutra"') for a in ("carimbar", "porta", "rasgar", "expulsar", "amassar", "costas", "cantar", "comemorar")]
    + [("[]", ', objeto=("disco",), camera="orbita"'), ("[]", ', objeto=("contrato",), quebrado=True')]))


def test_todos_os_planos_cameras_e_acoes_rodam_no_kit_proprio(tmp_path):
    n = CENAS.count("add(")
    k = n * 2
    extra = (f'\nadd({n}, *fos_cine({n}, "a", fundo=floor(905), ator=fos_no_plano("contra", (fos_vilao, "vilao"), "z1", 360, 1250, 1.5), plano="contra", sai="esquerda"))'
             f'\nadd({n + 1}, *fos_cine({n + 1}, "b", fundo=floor(905), plano="medio", camera="varre", quando={k + 3}, entra="esquerda", sai="dentro"))')
    kit = Kit(__import__("pathlib").Path(cinema.__file__).parents[1] / "kit_proprio")
    p = kit.previa_build(f"AUDIO = DUR = {k + 4}.0\nT = [2.0 * k for k in range({n + 3})]\n", CENAS + extra, {})
    assert not p.get("erro"), p.get("erro")
    marcas = [json.loads(c["cinema"]) for c in p["cenas"]]
    assert len(marcas) == n + 2 and marcas[0]["plano"] == "contra" and marcas[-1]["entra"] == marcas[-2]["sai"] == "esquerda"
    assert all(c["art"].count("<g") == c["art"].count("</g>") for c in p["cenas"])


def test_as_regras_citam_tudo_que_existe():
    for nome in (*cinema.OUSADAS, *cinema.EASING, "m_cine", "fos_cine", "fos_no_plano", "contra", "plongee", "extremo", "holandes", "ombro", "aberto", "forcada"):
        assert nome in REGRAS_CENAS


def test_vida_nao_soma_zoom_na_cena_que_ja_tem_camera(tmp_path):
    (tmp_path / "compositions").mkdir()
    (tmp_path / "compositions" / "a.html").write_text("<svg class='art'></svg><script>/* fos-cine {} */</script>")
    (tmp_path / "index.html").write_text('<div data-composition-id="a" data-composition-src="compositions/a.html" data-start="0" data-duration="2" data-track-kind="graphics">')
    assert aplicar_vida(tmp_path, [{"inicio_s": 0, "tipo": "narracao"}]) == 1
    assert '"de": 0, "para": 0' in (tmp_path / "compositions" / "a.html").read_text()
