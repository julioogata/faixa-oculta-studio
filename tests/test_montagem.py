import shutil
import subprocess

import pytest

from faixa_oculta_studio.montagem.audio_final import _expr_trechos, achar_subidas, lufs, mixar, volume_para_db
from faixa_oculta_studio.montagem.render import versao_leve
from faixa_oculta_studio.narracao.audio import duracao
from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab

TEM_FFMPEG = shutil.which("ffmpeg") is not None


def test_volume_18_e_cerca_de_menos_15_db():
    assert volume_para_db(18) == pytest.approx(-14.9, abs=0.1)


def test_subidas_belchior_e_sandy(texto_belchior, texto_sandy):
    b = achar_subidas(ler_roteiro_ab(texto_belchior), audio_s=50.0)
    assert [s.motivo.split(":")[0] for s in b] == ["cena 2", "cena 8"]
    assert b[0].inicio_s == pytest.approx(3.0)
    s = achar_subidas(ler_roteiro_ab(texto_sandy), audio_s=40.0)
    assert [x.motivo.split(":")[0] for x in s] == ["cena 7"]
    assert s[0].inicio_s == pytest.approx(34 * 40 / 50, abs=0.01)


def test_expressao_volume():
    from faixa_oculta_studio.montagem.audio_final import Trecho

    e = _expr_trechos(0.18, [Trecho(10, 13, 0.45), Trecho(12, 15, 0.28)])
    # base 18%, sobe até 45%; onde os trechos se cruzam vale o mais alto (max), nunca a soma
    assert e.startswith("0.1800+max(max(0,0.2700*min(") and "0.1000*min(" in e
    assert _expr_trechos(0.18, []) == "0.1800+0"


@pytest.mark.skipif(not TEM_FFMPEG, reason="sem ffmpeg")
def test_mixar_e_versao_leve(tmp_path, texto_sandy):
    video = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=beige:s=360x640:d=8",
                    "-f", "lavfi", "-i", "sine=frequency=300:duration=8", "-shortest", "-c:v", "libx264",
                    "-c:a", "aac", str(video)], check=True)
    musica = tmp_path / "m.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=500:duration=3",
                    str(musica)], check=True)
    sub = achar_subidas(ler_roteiro_ab(texto_sandy), audio_s=6.0)
    com = mixar(video, musica, tmp_path / "com.mp4", volume=18, subidas=sub)
    assert duracao(com) == pytest.approx(8, abs=0.2)
    assert lufs(com) is not None and lufs(com) > lufs(video) - 0.5
    leve = versao_leve(com, tmp_path / "leve.mp4", limite_mb=1)
    assert leve.stat().st_size < 1.2e6
