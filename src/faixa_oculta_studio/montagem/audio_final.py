"""Mixagem final: música-tema sob a narração, no volume do padrão, com subida no payoff.

O volume segue a mesma escala das plataformas (0 a 100): 18 = 18% do volume = cerca de -15 dB,
o mesmo que o Julio usa no Facebook (18%) e no TikTok (-15 dB).

Sob a fala a música fica nesse volume; nas pausas da voz sobe um pouco, na tela final (sem narração) sobe mais, e
no payoff sobe na hora em que a cena é falada de verdade. A saída é estéreo e sempre no mesmo volume (-14 LUFS).

Saem duas versões, como o pacote pede:
- com música embutida (Instagram, Facebook, TikTok);
- só narração, de reserva para a plataforma que silenciar a música.
"""

from __future__ import annotations

import math
import re
import subprocess
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from ..config import Som
from ..diagnostico import achar, ambiente
from ..erros import ErroStudio
from ..roteiro.modelo import Roteiro
from ..roteiro.texto import sem_acento
from ..narracao.audio import _ffmpeg, _rodar, duracao


@dataclass
class Subida:
    inicio_s: float
    duracao_s: float
    motivo: str


def volume_para_db(volume: float) -> float:
    return 20 * math.log10(max(volume, 0.1) / 100)


def _palavras_chave(trecho: str) -> list[str]:
    vazias = {"cena", "cenas", "da", "do", "das", "dos", "na", "no", "nas", "nos", "de", "e", "a", "o", "os", "as",
              "em", "por", "segundos", "segundo", "subir", "3", "hoje"}
    return [w for w in re.findall(r"\w+", sem_acento(trecho.lower())) if w not in vazias and len(w) > 2]


def _radicais(texto: str) -> set[str]:
    """Começo das palavras com peso (5 letras), para "cantando" casar com "cantou" e "gravação" com "gravou"."""
    return {w[:5] for w in re.findall(r"\w+", sem_acento(texto.lower())) if len(w) > 3} - {
        "cena", "tela", "para", "pela", "pelo", "como", "mais", "dele", "dela", "numa", "num", "segun", "canto"}


def inicio_falado(descricao: str, previsto_s: float, frases: list[dict[str, Any]], audio_s: float) -> float:
    """Quando a cena do roteiro é falada de verdade: a frase com mais palavras em comum, perto do tempo previsto.

    Sem palavra em comum por perto, usa o início de frase mais próximo do previsto (a subida nunca entra no meio).
    """
    if not frases:
        return previsto_s
    alvo = _radicais(descricao)
    perto = [f for f in frases if abs(f["inicio_s"] - previsto_s) <= audio_s * 0.2]
    pontos = [(len(alvo & _radicais(f.get("texto", ""))) - 5 * abs(f["inicio_s"] - previsto_s) / audio_s, f) for f in perto
              if alvo & _radicais(f.get("texto", ""))]
    if pontos:
        return max(pontos, key=lambda x: x[0])[1]["inicio_s"]
    return min(frases, key=lambda f: abs(f["inicio_s"] - previsto_s))["inicio_s"]


def achar_subidas(roteiro: Roteiro, audio_s: float, duracao_subida_s: float = 3.0,
                  frases: list[dict[str, Any]] | None = None) -> list[Subida]:
    """Lê "subir por 3 segundos na cena X e na Y" e acha o tempo real dessas cenas.

    O tempo planejado na Parte A é convertido proporcionalmente para a duração real da narração; com `frases`
    (texto e início de cada frase gravada), a subida vai para a frase em que a cena é falada.
    """
    a = roteiro.parte_a
    if not a.subida_musica or not a.cenas:
        return []
    m = re.search(r"\bna\s+(?:cena|parte)\b(.*)", a.subida_musica, re.I)
    alvo = m.group(1) if m else a.subida_musica
    partes = re.split(r"\s+e\s+(?:na|no|nas|nos)\s+", alvo)
    fim_planejado = max(c.fim_s for c in a.cenas) or 1.0
    escala = audio_s / fim_planejado
    subidas: list[Subida] = []
    for parte in partes:
        chaves = _palavras_chave(parte)
        if not chaves:
            continue
        melhor, pontos = None, 0
        for c in a.cenas:
            desc = sem_acento(c.descricao.lower())
            n = sum(1 for k in chaves if k in desc)
            if n > pontos:
                melhor, pontos = c, n
        if melhor is not None:
            inicio = round(melhor.inicio_s * escala, 2)
            if frases:
                inicio = round(inicio_falado(melhor.descricao, inicio, frases, audio_s), 2)
            inicio = min(inicio, max(0.0, audio_s - duracao_subida_s))
            subidas.append(Subida(inicio, duracao_subida_s, f"cena {melhor.numero}: {parte.strip()}"))
    return subidas


@dataclass
class Trecho:
    """Um pedaço do vídeo em que a música fica num volume próprio (0 a 1)."""

    inicio_s: float
    fim_s: float
    volume: float
    rampa_s: float = 0.4


def trechos_da_musica(palavras: list[dict[str, Any]], total_s: float, som: Som, subidas: list[Subida] | None = None,
                      volume: float = 18) -> list[Trecho]:
    """Onde a música sai do volume sob a fala: pausas da voz, tela final e subidas do payoff."""
    trechos = [Trecho(s.inicio_s, s.inicio_s + s.duracao_s, som.volume_subida / 100) for s in subidas or []]
    fim = 0.0
    if palavras and volume > 0:  # volume 0 no roteiro = sem música fora das subidas
        for p, q in zip(palavras, palavras[1:]):
            if q["start"] - p["end"] >= som.pausa_min_s:  # sobe e já volta ao volume baixo quando a voz entra
                trechos.append(Trecho(p["end"] + 0.25, q["start"] - 0.25, max(volume, som.volume_pausa) / 100, 0.25))
        fim = palavras[-1]["end"]
        if total_s - fim > 1.5:
            trechos.append(Trecho(fim + 0.5, total_s + 1, max(volume, som.volume_tela_final) / 100, 0.5))
    return trechos


def _expr_trechos(base: float, trechos: list[Trecho]) -> str:
    """Volume da música no tempo; onde dois trechos se cruzam vale o mais alto (nunca soma)."""
    expr = "0"
    for t in trechos:
        sobe = f"clip((t-{t.inicio_s - t.rampa_s:.3f})/{t.rampa_s:.3f},0,1)"
        desce = f"clip(({t.fim_s + t.rampa_s:.3f}-t)/{t.rampa_s:.3f},0,1)"
        expr = f"max({expr},{t.volume - base:.4f}*min({sobe},{desce}))"
    return f"{base:.4f}+{expr}"


def _canais(arquivo: Path) -> int:
    ffprobe = achar("ffprobe")
    r = subprocess.run([ffprobe or "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels",
                        "-of", "csv=p=0", str(arquivo)], capture_output=True, text=True, env=ambiente())
    n = re.findall(r"\d+", r.stdout)
    return int(n[0]) if n else 0


def _estereo(arquivo: Path) -> str:
    """Filtro para 48 kHz estéreo. Mono vai igual para os dois lados (a conversão do ffmpeg baixaria 3 dB)."""
    return "aresample=48000," + ("pan=stereo|c0=c0|c1=c0" if _canais(arquivo) == 1 else
                                 "aformat=sample_fmts=fltp:channel_layouts=stereo")


def mixar(video: Path, musica: Path | None, saida: Path, volume: float = 18, subidas: list[Subida] | None = None,
          volume_subida: float | None = None, inicio_musica_s: float = 0.0, palavras: list[dict[str, Any]] | None = None,
          efeitos: Path | None = None, som: Som | None = None) -> Path:
    """Põe a música e os efeitos sob a narração do vídeo, em estéreo e no volume final certo, sem mexer na imagem."""
    som = som or Som()
    if volume_subida is not None:
        som = replace(som, volume_subida=int(volume_subida))
    if musica is not None and not musica.exists():
        raise ErroStudio(f"Não achei a música {musica}.", "Coloque o arquivo da música-tema na pasta do projeto.")
    total = duracao(video)
    entradas, partes, nomes = ["-i", str(video)], [], ["[voz]"]
    if _canais(video):
        # apad: a faixa de voz pode acabar antes do vídeo; a música tem que continuar na tela final.
        partes.append(f"[0:a]{_estereo(video)},apad,atrim=duration={total:.3f}[voz]")
    else:
        partes.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={total:.3f}[voz]")
    if musica is not None:
        expr = _expr_trechos(volume / 100, trechos_da_musica(palavras or [], total, som, subidas, volume))
        entradas += ["-i", str(musica)]
        partes.append(f"[{len(entradas) // 2 - 1}:a]atrim=start={inicio_musica_s:.3f},asetpts=PTS-STARTPTS,"
                      f"{_estereo(musica)},aloop=loop=-1:size=2e9,atrim=duration={total:.3f},volume='{expr}':eval=frame,"
                      f"afade=t=out:st={max(0.0, total - 1.0):.3f}:d=1[mus]")
        nomes.append("[mus]")
    if efeitos is not None:
        entradas += ["-i", str(efeitos)]
        partes.append(f"[{len(entradas) // 2 - 1}:a]{_estereo(efeitos)},apad,atrim=duration={total:.3f}[fx]")
        nomes.append("[fx]")
    partes.append(f"{''.join(nomes)}amix=inputs={len(nomes)}:duration=first:normalize=0[a]")
    comum = [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"]
    with tempfile.TemporaryDirectory() as tmp:
        mix = Path(tmp) / "mix.wav"  # 32 bits: não estoura antes de acertar o volume final
        _rodar(comum + entradas + ["-filter_complex", ";".join(partes), "-map", "[a]", "-c:a", "pcm_f32le", str(mix)],
               "misturar a música")
        medido = lufs(mix)
        ganho = 0.0 if medido is None or medido < -60 else max(-20.0, min(20.0, som.lufs - medido))
        for _ in range(2):  # o limitador pode tirar um pouco de volume: mede e corrige uma vez
            # O limitador trabalha em 192 kHz para segurar também o pico entre amostras (true peak).
            filtro = f"volume={ganho:.2f}dB,aresample=192000,alimiter=limit=0.79:level=disabled,aresample=48000"
            _rodar(comum + ["-i", str(video), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", filtro,
                            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(saida)], "gravar o som final")
            saiu = lufs(saida)
            if saiu is None or saiu < -60 or abs(saiu - som.lufs) <= 0.4:
                break
            ganho += som.lufs - saiu
    return saida


def pausas_do_audio(arquivo: Path, minimo_s: float = 0.7) -> list[dict[str, Any]]:
    """Sem as palavras da narração (vídeo antigo), acha onde a voz fala pelo silêncio. Mesmo formato das palavras."""
    if not _canais(arquivo):
        return []
    total = duracao(arquivo)
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(arquivo), "-vn", "-af",
                        f"apad,atrim=duration={total:.3f},silencedetect=n=-38dB:d={minimo_s}", "-f", "null", "-"],
                       capture_output=True, text=True, env=ambiente())
    ini = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)] 
    fim += [total] * (len(ini) - len(fim))
    falas, t = [], 0.0
    for a, b in zip(ini, fim):
        if a > t:
            falas.append({"text": "", "start": t, "end": a})
        t = b
    if t < total - 0.1:
        falas.append({"text": "", "start": t, "end": total})
    return falas


def medir_som(arquivo: Path) -> dict[str, float | None]:
    """Volume (LUFS) e pico real (dBTP) do arquivo pronto."""
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(arquivo), "-af",
                        "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True, env=ambiente())
    i = re.findall(r"\bI:\s+(-?\d+(?:\.\d+)?) LUFS", r.stderr)
    p = re.findall(r"Peak:\s+(-?\d+(?:\.\d+)?) dBFS", r.stderr)
    return {"lufs": float(i[-1]) if i else None, "pico": float(p[-1]) if p else None, "canais": _canais(arquivo)}


def lufs(arquivo: Path) -> float | None:
    return medir_som(arquivo)["lufs"]
