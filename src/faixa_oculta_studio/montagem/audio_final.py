"""Mixagem final: música-tema sob a narração, no volume do padrão, com subida no payoff.

O volume segue a mesma escala das plataformas (0 a 100): 18 = 18% do volume = cerca de -15 dB,
o mesmo que o Julio usa no Facebook (18%) e no TikTok (-15 dB).

Saem duas versões, como o pacote pede:
- com música embutida (Instagram, Facebook, TikTok);
- só narração, de reserva para a plataforma que silenciar a música.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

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


def achar_subidas(roteiro: Roteiro, audio_s: float, duracao_subida_s: float = 3.0) -> list[Subida]:
    """Lê "subir por 3 segundos na cena X e na Y" e acha o tempo real dessas cenas.

    O tempo planejado na Parte A é convertido proporcionalmente para a duração real da narração.
    Fica registrado no arquivo de conferência para o Julio ajustar se quiser.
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
            inicio = min(inicio, max(0.0, audio_s - duracao_subida_s))
            subidas.append(Subida(inicio, duracao_subida_s, f"cena {melhor.numero}: {parte.strip()}"))
    return subidas


def _expr_volume(base: float, alto: float, subidas: list[Subida], rampa: float = 0.4) -> str:
    """Expressão do filtro volume do ffmpeg: base, subindo até `alto` em cada subida."""
    expr = f"{base:.4f}"
    for s in subidas:
        a, b = s.inicio_s, s.inicio_s + s.duracao_s
        # trapézio: sobe em `rampa`, fica alto, desce em `rampa`
        sobe = f"clip((t-{a - rampa:.3f})/{rampa:.3f},0,1)"
        desce = f"clip(({b + rampa:.3f}-t)/{rampa:.3f},0,1)"
        expr = f"({expr})+({alto - base:.4f})*min({sobe},{desce})"
    return expr


def mixar(video: Path, musica: Path, saida: Path, volume: float = 18, subidas: list[Subida] | None = None,
          volume_subida: float = 45, inicio_musica_s: float = 0.0) -> Path:
    """Põe a música sob o áudio do vídeo (a narração), sem mexer na imagem."""
    if not musica.exists():
        raise ErroStudio(f"Não achei a música {musica}.", "Coloque o arquivo da música-tema na pasta do projeto.")
    total = duracao(video)
    base, alto = volume / 100, volume_subida / 100
    expr = _expr_volume(base, alto, subidas or [])
    filtro = (
        f"[1:a]atrim=start={inicio_musica_s:.3f},asetpts=PTS-STARTPTS,aloop=loop=-1:size=2e9,"
        f"atrim=duration={total:.3f},volume='{expr}':eval=frame,"
        f"afade=t=out:st={max(0.0, total - 1.0):.3f}:d=1[m];"
        "[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]"
    )
    _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-i", str(musica),
            "-filter_complex", filtro, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(saida)], "misturar a música")
    return saida


def lufs(arquivo: Path) -> float | None:
    import subprocess

    from ..diagnostico import ambiente

    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(arquivo), "-af", "ebur128=framelog=quiet",
                        "-f", "null", "-"], capture_output=True, text=True, env=ambiente())
    achados = re.findall(r"\bI:\s+(-?\d+(?:\.\d+)?) LUFS", r.stderr)
    return float(achados[-1]) if achados else None
