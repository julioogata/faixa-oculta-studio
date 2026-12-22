"""Câmera padrão: cada cena com um movimento próprio, sem repetir e sem virar tudo zoom lento."""

import math

from faixa_oculta_studio.desenho.cenas import REGRAS_CENAS, Corte, conferir_camera
from faixa_oculta_studio.desenho.kit import pecas_studio
from faixa_oculta_studio.montagem.vida import aplicar_vida

NS = {"W": 720, "H": 1280, "math": math}
exec(pecas_studio()["personagens996.py"], NS)  # noqa: S102 - peça do próprio Studio


def _conferir(cams):
    cortes = [Corte(i, i * 2, i * 2 + 2, "x", "narracao") for i in range(len(cams))]
    return conferir_camera(cortes, {"cenas": [{"inicio": i * 2, "cameras": c} for i, c in enumerate(cams)]})


def test_confere_falta_repeticao_e_excesso_de_zoom_lento():
    boas = [["crash"], ["whip"], ["whip"], ["sobe"], ["lento"], ["arco"], ["lento"], ["push"]]
    assert _conferir(boas) == [] and _conferir([[]] * 5) == []  # vídeo curto de teste não entra na regra
    assert [p["cena"] for p in _conferir([*boas, [], ["push"], ["push"], ["lento"]])] == [8, 10, 11]


def test_todas_as_cameras_marcam_o_nome_e_estao_nas_regras():
    for nome in [n for n in NS if n.startswith("cam_") and n != "cam_treme"]:
        assert "/*fos-cam:" in NS[nome](3, 2.0) and "#cam3" in NS[nome](3, 2.0) and nome in REGRAS_CENAS
    sid, arte, _, js = NS["com_camera"](1, ("c1", "<g/>", "", lambda d: "JS;"), "arco")
    assert 'id="cam1"' in arte and js(2).endswith("JS;") and "fos-cam:arco" in js(2)


def test_vida_nao_soma_zoom_na_cena_que_ja_tem_camera(tmp_path):
    (tmp_path / "compositions").mkdir()
    (tmp_path / "compositions" / "a.html").write_text("<svg class='art'></svg><script>/*fos-cam:push*/</script>")
    (tmp_path / "index.html").write_text('<div data-composition-id="a" data-composition-src="compositions/a.html" data-start="0" data-duration="2" data-track-kind="graphics">')
    assert aplicar_vida(tmp_path, [{"inicio_s": 0, "tipo": "narracao"}]) == 1
    assert '"de": 0, "para": 0' in (tmp_path / "compositions" / "a.html").read_text()
