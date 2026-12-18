import json
import shutil
import subprocess
from pathlib import Path

import pytest

from faixa_oculta_studio import servico
from faixa_oculta_studio.narracao.alinhar import alinhar
from faixa_oculta_studio.narracao.audio import importar
from faixa_oculta_studio.narracao.sincronia import sincronizar
from faixa_oculta_studio.narracao.transcrever import TranscritorArquivo, ler_transcricao
from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab

DADOS = Path(__file__).parent / "dados"
TEM_FFMPEG = shutil.which("ffmpeg") is not None


@pytest.fixture
def transcricao_sandy():
    return ler_transcricao(DADOS / "sandy50-transcript.json")


def test_alinha_grafia_certa(texto_sandy, transcricao_sandy):
    r = ler_roteiro_ab(texto_sandy)
    al = alinhar(r.parte_b.narracao, transcricao_sandy)
    textos = [p.text for p in al.palavras]
    assert textos[:8] == ["A", "Sandy", "gravou", "um", "hit", "de", "Sandy", "&"]
    assert al.taxa > 0.9
    assert any("Sanji" in d for d in al.divergencias)
    assert all(a.start <= b.start for a, b in zip(al.palavras, al.palavras[1:]))


def test_sincronia_corta_na_frase_e_respeita_4s(texto_sandy, transcricao_sandy):
    r = ler_roteiro_ab(texto_sandy)
    al = alinhar(r.parte_b.narracao, transcricao_sandy)
    s = sincronizar(al.palavras)
    assert len(s.cenas) == 9  # uma por frase da narração
    assert s.cenas[0].inicio_s == 0 and s.cenas[1].texto.startswith("Em 1997")
    assert s.maior_trecho_sem_mudanca_s <= 4.0
    assert s.audio_s == pytest.approx(40.44, abs=0.05)
    assert s.total_s == pytest.approx(s.audio_s + 5, abs=0.05)
    for a, b in zip(s.cenas, s.cenas[1:]):
        assert a.fim_s == b.inicio_s


def test_palavra_nao_falada_vira_aviso():
    tr = [{"text": "Todo", "start": 0, "end": .2}, {"text": "mundo", "start": .2, "end": .5}]
    al = alinhar("Todo mundo procurava.", tr)
    s = sincronizar(al.palavras)
    assert al.palavras[2].falada is False
    assert any("não aparecem no áudio" in a for a in s.avisos)


@pytest.mark.skipif(not TEM_FFMPEG, reason="sem ffmpeg")
def test_importar_audio_normaliza(tmp_path):
    origem = tmp_path / "voz.mp3"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=3",
                    "-ac", "2", str(origem)], check=True)
    n = importar(origem, tmp_path / "audio", velocidade=1.25)
    assert n.arquivo.exists() and n.bruta.exists()
    assert n.duracao_s == pytest.approx(2.4, abs=0.15)


@pytest.mark.skipif(not TEM_FFMPEG, reason="sem ffmpeg")
def test_fluxo_narracao_sandy_para_na_virada(config, texto_sandy, tmp_path):
    pid = servico.enviar_roteiro(config, texto_sandy)["projeto"]
    servico.aprovar_etapa(config, pid, "roteiro")
    servico.validar_padrao(config, pid)
    with pytest.raises(Exception):
        servico.preparar_narracao(config, pid, "x.wav")  # validação ainda parada
    servico.aprovar_etapa(config, pid, "validacao", ["tema_inedito", "virada_30_45"], motivo="teste")
    audio = tmp_path / "narr.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=41", str(audio)], check=True)
    r = servico.preparar_narracao(config, pid, str(audio), transcritor=TranscritorArquivo(DADOS / "sandy50-transcript.json"))
    assert r["cenas"] == 9
    assert r["situacao"] == "pronta"  # há divergências de grafia para conferir
    conf = Path(r["arquivos"]["audio/conferencia-tempos.md"]).read_text(encoding="utf-8")
    assert "exceção aprovada" in conf
    palavras = json.loads(Path(r["arquivos"]["audio/palavras.json"]).read_text(encoding="utf-8"))
    assert palavras[1]["text"] == "Sandy"
