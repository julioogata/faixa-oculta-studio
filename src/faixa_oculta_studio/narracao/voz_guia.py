"""Voz-guia: narração provisória feita no próprio computador, para ver o vídeo inteiro antes da gravação do Julio.

Mac: comando 'say' com uma voz em português do Brasil. Linux: RHVoice. Sem rede e sem custo.
Como cada frase é falada separada, o tempo das frases é exato e não precisa transcrever; dentro da frase, as palavras
são repartidas pelo tamanho e pelas pausas de verdade. É rascunho: para publicar, mande a sua gravação.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from ..erros import ErroStudio
from ..roteiro.texto import frases
from .audio import _ffmpeg, _rodar, duracao

PAUSA_S = 0.16  # entre frases
PONTUACAO = (",", ";", ":", "—")


def _falar(texto: str, saida: Path, ritmo: float) -> None:
    if shutil.which("say"):
        vozes = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
        m = re.search(r"^(.+?)\s+pt_BR", vozes, re.M)
        if not m:
            raise ErroStudio("O Mac não tem voz em português do Brasil.", "Baixe em Ajustes > Acessibilidade > Conteúdo Falado (ex.: Luciana).")
        bruto = saida.with_suffix(".aiff")
        r = subprocess.run(["say", "-v", m.group(1).strip(), "-r", str(round(175 * ritmo)), "-o", str(bruto), "--", texto], capture_output=True, text=True)
    elif shutil.which("RHVoice-test"):
        bruto = saida.with_suffix(".rh.wav")
        r = subprocess.run(["RHVoice-test", "-p", "Leticia-F123", "-r", str(round(100 * ritmo)), "-o", str(bruto)], input=texto, capture_output=True, text=True)
    else:
        raise ErroStudio("Não achei uma voz neste computador para a voz-guia.", "No Mac ela já vem no sistema (say); no Linux, instale o RHVoice.")
    if r.returncode != 0 or not bruto.exists():
        raise ErroStudio("A voz-guia não conseguiu falar uma frase.", (r.stderr.strip().splitlines() or ["sem detalhes"])[-1])
    corta = "silenceremove=start_periods=1:start_threshold=-50dB"
    _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(bruto), "-af", f"{corta},areverse,{corta},areverse", "-ac", "1",
            "-ar", "48000", str(saida)], "limpar a voz-guia")


def _pausas(wav: Path) -> list[tuple[float, float]]:
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(wav), "-af", "silencedetect=n=-42dB:d=0.07", "-f", "null", "-"], capture_output=True, text=True)
    fim, total = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)], duracao(wav)
    return [(a, b) for a, b in zip((float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)), fim) if a > .05 and b < total - .05]


def repartir(frase: str, inicio: float, dur: float, pausas: list[tuple[float, float]]) -> list[dict]:
    """Tempo de cada palavra: cada vírgula casa com a pausa mais longa que sobrar, na ordem; o resto vai pelo tamanho."""
    blocos: list[list[str]] = [[]]
    ps = frase.split()
    for k, w in enumerate(ps):
        blocos[-1].append(w)
        if w.endswith(PONTUACAO) and k < len(ps) - 1:
            blocos.append([])
    n = len(blocos) - 1
    if len(pausas) >= n:
        cortes = sorted(sorted(pausas, key=lambda x: x[0] - x[1])[:n])
    else:  # a voz não parou em alguma vírgula: reparte tudo pelo tamanho
        blocos, cortes = [ps], []
    limites = [0.0] + [x for c in cortes for x in c] + [dur]
    out = []
    for k, bloco in enumerate(blocos):
        a, b = limites[2 * k], limites[2 * k + 1]
        pesos = [len(re.sub(r"\W", "", w)) + 1.5 for w in bloco]
        t = a
        for w, p in zip(bloco, pesos):
            fim = t + (b - a) * p / sum(pesos)
            out.append({"text": w, "start": round(inicio + t, 3), "end": round(inicio + fim, 3)})
            t = fim
    return out


def gravar_voz_guia(texto: str, pasta: Path, ritmo: float = 1.2) -> tuple[Path, list[dict]]:
    """Grava pasta/voz-guia.wav e devolve (arquivo, palavras com tempo)."""
    fs = frases(texto)
    if not fs:
        raise ErroStudio("O roteiro não tem narração.", "Confira a Parte B.")
    tmp = pasta / "voz-guia"
    tmp.mkdir(parents=True, exist_ok=True)
    partes, ps, t = [], [], 0.05
    for k, f in enumerate(fs):
        wav = tmp / f"f{k:03d}.wav"
        _falar(f, wav, ritmo)
        d = duracao(wav)
        ps += repartir(f, t, d, _pausas(wav))
        partes.append((wav, t))
        t += d + PAUSA_S
    saida = pasta / "voz-guia.wav"
    entradas = [x for w, _ in partes for x in ("-i", str(w))]
    filtro = ";".join(f"[{k}]adelay={round(ini * 1000)}:all=1[a{k}]" for k, (_, ini) in enumerate(partes))
    filtro += ";" + "".join(f"[a{k}]" for k in range(len(partes))) + f"amix=inputs={len(partes)}:duration=longest:normalize=0,apad=pad_dur=0.1[o]"
    _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *entradas, "-filter_complex", filtro, "-map", "[o]", str(saida)], "juntar a voz-guia")
    shutil.rmtree(tmp)
    return saida, ps
