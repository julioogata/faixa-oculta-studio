"""Mesa de som: subida na frase falada, música nas pausas, efeitos próprios, estéreo e volume final."""

from __future__ import annotations

import re
import shutil
import subprocess

import pytest

from faixa_oculta_studio.config import Som, carregar
from faixa_oculta_studio.montagem.audio_final import (Subida, achar_subidas, inicio_falado, medir_som, mixar,
                                                      pausas_do_audio, trechos_da_musica)
from faixa_oculta_studio.montagem.efeitos import ESPACO_S, SONS, gravar_efeitos, planejar_efeitos
from faixa_oculta_studio.narracao.audio import duracao, importar
from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab

com_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="precisa do ffmpeg")


def _ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, args)], check=True)


def _nivel(arquivo, inicio, freq, canal=1):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(inicio), "-t", "0.4", "-i", str(arquivo), "-af",
                        f"pan=mono|c0=c{canal},bandpass=f={freq}:w=20,volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    return float(re.search(r"mean_volume: (-?[\d.]+)", r.stderr)[1])


def test_subida_vai_para_a_frase_em_que_a_cena_e_falada(texto_sandy):
    frases = [{"inicio_s": 0.0, "texto": "A Sandy gravou um hit de Sandy & Junior numa secretária eletrônica."},
              {"inicio_s": 22.0, "texto": "O Feio mandou a Sandy ligar pra casa dele, em Campinas."},
              {"inicio_s": 30.4, "texto": "Aquela gravação caseira virou um dos maiores hits de Sandy & Junior."},
              {"inicio_s": 36.0, "texto": "Você já acordou com uma ideia e anotou correndo?"}]
    s = achar_subidas(ler_roteiro_ab(texto_sandy), 40.0, frases=frases)
    assert [x.inicio_s for x in s] == [30.4]  # sem as frases seria 27,2 s, no meio de outra frase


def test_sem_palavra_em_comum_usa_o_comeco_de_frase_mais_perto():
    fs = [{"inicio_s": 0.0, "texto": "Abertura."}, {"inicio_s": 9.0, "texto": "Outra coisa."}, {"inicio_s": 20.0, "texto": "Fim."}]
    assert inicio_falado("Multidão no palco", 11.0, fs, 40) == 9.0
    assert inicio_falado("Multidão no palco", 11.0, [], 40) == 11.0


def test_trechos_pausa_tela_final_e_volume_zero():
    ps = [{"start": 0, "end": 2}, {"start": 2.2, "end": 5}, {"start": 6, "end": 9}]
    t = trechos_da_musica(ps, 14, Som(), [Subida(6, 3, "x")], 18)
    assert [(x.inicio_s, x.volume) for x in t] == [(6, .45), (5.25, .28), (9.5, .45)]
    assert len(trechos_da_musica(ps, 14, Som(), [Subida(6, 3, "x")], 0)) == 1


@com_ffmpeg
def test_mixagem_estereo_no_volume_certo_e_musica_ate_o_fim(tmp_path):
    voz, mus, vid = tmp_path / "voz.wav", tmp_path / "m.wav", tmp_path / "v.mp4"
    _ff("-f", "lavfi", "-i", "aevalsrc='0.4*sin(2*PI*180*t)*lt(mod(t,4),3)':s=48000:d=8", "-ac", "1", voz)
    _ff("-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*330*t)|0.5*sin(2*PI*495*t)':s=48000:d=5", mus)
    _ff("-f", "lavfi", "-i", "color=c=beige:s=180x320:d=12", "-i", voz, "-c:v", "libx264", "-c:a", "aac", vid)
    ps = pausas_do_audio(vid)
    assert [round(p["start"]) for p in ps] == [0, 4] and round(ps[-1]["end"]) == 7  # a tela final não conta como fala
    saida = mixar(vid, mus, tmp_path / "o.mp4", palavras=ps)
    som = medir_som(saida)
    assert som["canais"] == 2 and abs(som["lufs"] + 14) <= .6 and som["pico"] <= -1
    assert duracao(saida) == pytest.approx(12, abs=.15)
    assert _nivel(saida, 1, 495) > _nivel(saida, 1, 495, canal=0) + 15  # os dois lados continuam diferentes
    fala, pausa, fim = _nivel(saida, 1, 495), _nivel(saida, 3.3, 495), _nivel(saida, 9.5, 495)
    assert pausa == pytest.approx(fala + 3.8, abs=1) and fim == pytest.approx(fala + 8, abs=1)


@com_ffmpeg
def test_narracao_sai_no_volume_do_padrao(tmp_path):
    _ff("-f", "lavfi", "-i", "aevalsrc='0.05*sin(2*PI*200*t)*(1+sin(2*PI*3*t))|0.02*sin(2*PI*200*t)':s=44100:d=6", tmp_path / "v.wav")
    n = importar(tmp_path / "v.wav", tmp_path / "audio")
    som = medir_som(n.arquivo)
    assert abs(som["lufs"] + 14) <= .7 and som["canais"] == 1


@com_ffmpeg
def test_narracao_muda_nao_quebra(tmp_path):
    _ff("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "2", tmp_path / "v.wav")
    assert importar(tmp_path / "v.wav", tmp_path / "audio").duracao_s == pytest.approx(2, abs=.1)


CORTES = [dict(indice=0, inicio_s=0, fim_s=3, tipo="capa"), dict(indice=1, inicio_s=3, fim_s=5, tipo="narracao"),
          dict(indice=2, inicio_s=5, fim_s=7, tipo="narracao"), dict(indice=3, inicio_s=7, fim_s=10, tipo="narracao"),
          dict(indice=4, inicio_s=10, fim_s=12, tipo="tela_final"), dict(indice=5, inicio_s=12, fim_s=14, tipo="loop")]


def test_plano_de_efeitos():
    blocos = {"1": 'add(1, "c1", x, y, lambda d: "")',
              "2": 'add(2, *m_personagem(2, "a", (f, "alegre"), f\'{OR("HIT")}\', quando=5.1))',
              "3": 'add(3, "c3", disco("d", 0, 0, 9), cst("st3", "X"), lambda d: slam("#st3", at(3, 99), -3, "c3"))'}
    p = planejar_efeitos(CORTES, blocos, [0, 3, 7], [Subida(9.9, 3, "")])
    marca = lambda tipo: [round(e.marca_s, 2) for e in p if e.tipo == tipo]  # noqa: E731
    assert marca("troca") == [3]  # a frase nova da cena 3 já tem o carimbo: não junta os dois
    assert marca("carimbo") == [5.1, 7.03]  # at() fora da cena: vale o começo dela
    assert marca("subida") == [9.9]
    marcas = sorted(e.marca_s for e in p)
    assert all(b - a >= ESPACO_S for a, b in zip(marcas, marcas[1:])) and min(e.inicio_s for e in p) >= 1
    assert all(e.marca_s < 12 for e in p)  # loop sem efeito


def test_faixa_de_efeitos_tem_som_so_no_lugar(tmp_path):
    import array
    import wave

    from faixa_oculta_studio.montagem.efeitos import Efeito

    for tipo in SONS:
        arq = gravar_efeitos([Efeito(tipo, 1.0, 1.0, "")], 3, tmp_path / f"{tipo}.wav", 30)
        with wave.open(str(arq)) as w:
            dados = array.array("h", w.readframes(w.getnframes()))
        assert len(dados) == 3 * 48000 and max(map(abs, dados[:48000])) == 0
        assert 1000 < max(map(abs, dados)) <= .31 * 32767, tipo


def test_config_do_som(tmp_path):
    arq = tmp_path / "config.toml"
    arq.write_text("[som]\nefeitos = false\nvolume_pausa = 20\n[geracao]\nvida = false\n")
    c = carregar(arq)
    assert c.som.efeitos is False and c.som.volume_pausa == 20 and c.som.lufs == -14 and c.geracao.vida is False
