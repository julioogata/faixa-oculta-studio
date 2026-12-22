"""Efeitos sonoros próprios do Studio: gerados aqui por conta (sem baixar nada, sem licença de terceiros).

- carimbo: batida grave quando o texto bate na tela;
- troca: "vush" curto quando muda a frase (não em toda batida, para não cansar);
- brilho: "plim" nas chamadas da tela final;
- subida: sopro crescente que termina onde a música sobe no payoff;
- disco: chiado de vinil quando um disco entra em cena.

O plano sai dos cortes aprovados e fica em video/efeitos.json, para conferir. A narração manda: nada de efeito no
primeiro segundo e sempre com espaço entre um e outro.
"""

from __future__ import annotations

import array
import math
import random
import re
import sys
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TAXA = 48000
ESPACO_S = 1.2  # tempo mínimo entre dois efeitos
PRIORIDADE = {"subida": 0, "carimbo": 1, "disco": 2, "brilho": 3, "troca": 4}


@dataclass
class Efeito:
    tipo: str
    inicio_s: float  # quando o som começa
    marca_s: float  # o instante da imagem a que ele pertence
    motivo: str


def _env(k: int, n: int, ataque: int) -> float:
    return min(1.0, k / max(1, ataque)) * min(1.0, (n - k) / (0.01 * TAXA))


def _carimbo() -> list[float]:
    r, n, fase, out, lp = random.Random(1), int(.26 * TAXA), 0.0, [], 0.0
    for k in range(n):
        t = k / TAXA
        fase += 2 * math.pi * (62 + 110 * math.exp(-t * 38)) / TAXA
        lp += .25 * (r.uniform(-1, 1) - lp)
        out.append((math.sin(fase) * math.exp(-t * 17) + .9 * lp * math.exp(-t * 70)) * _env(k, n, 30))
    return out


def _sopro(dur: float, f0: float, f1: float, forma: Any, semente: int) -> list[float]:
    """Ruído passado por um filtro que anda de f0 a f1 Hz."""
    r, n, grave, banda, out = random.Random(semente), int(dur * TAXA), 0.0, 0.0, []
    for k in range(n):
        x = k / n
        f = 2 * math.sin(math.pi * f0 * (f1 / f0) ** x / TAXA)
        grave += f * banda
        banda += f * (r.uniform(-1, 1) - grave - .7 * banda)
        out.append(banda * forma(x) * _env(k, n, 200))
    return out


def _brilho() -> list[float]:
    n = int(.5 * TAXA)
    return [sum(a * math.sin(2 * math.pi * f * k / TAXA) for f, a in ((1318.5, .6), (1975.5, .4), (2637, .2)))
            * math.exp(-k / TAXA * 9) * _env(k, n, 60) for k in range(n)]


def _disco() -> list[float]:
    r, n = random.Random(5), int(1.1 * TAXA)
    out = [r.uniform(-1, 1) * .03 for _ in range(n)]
    for _ in range(26):
        p, a, tam = r.randrange(n - 200), r.uniform(.3, 1), r.randrange(25, 120)
        for k in range(tam):
            out[p + k] += a * r.uniform(-1, 1) * math.exp(-k / tam * 5)
    return [v * math.sin(math.pi * k / n) ** .5 for k, v in enumerate(out)]


SONS = {
    "carimbo": _carimbo,
    "troca": lambda: _sopro(.34, 500, 2600, lambda x: math.sin(math.pi * x) ** 2, 2),
    "subida": lambda: _sopro(1.3, 300, 3800, lambda x: x ** 2.2, 3),
    "brilho": _brilho,
    "disco": _disco,
}
NIVEL = {"carimbo": 1.0, "troca": .55, "subida": .6, "brilho": .4, "disco": .4}
ANTECIPA = {"troca": .17, "subida": 1.3}  # quanto antes da marca o som começa


def _segundo_do_carimbo(i: int, codigo: str, inicio: float, fim: float) -> float | None:
    """Quando o carimbo da cena bate (segundos do vídeo), lido do código aprovado. None = cena sem carimbo."""
    molde = re.search(r"\*m_(personagem|dupla|objeto)\(", codigo)
    if not re.search(r"\bslam\(", codigo) and not (molde and re.search(r"\bOR\(|carimbo\s*=", codigo)):
        return None
    m = re.search(rf"\bat\(\s*{i}\s*,\s*(\d+(?:\.\d+)?)\s*\)", codigo) or re.search(r"\bquando\s*=\s*(\d+(?:\.\d+)?)", codigo)
    t = float(m.group(1)) if m else inicio + .03
    return t if inicio <= t < fim else inicio + .03


def planejar_efeitos(cortes: list[dict[str, Any]], blocos: dict[str, str], inicios_de_frase: list[float],
                     subidas: list[Any] | None = None) -> list[Efeito]:
    ideias = [Efeito("subida", max(0.0, s.inicio_s - ANTECIPA["subida"]), s.inicio_s, "a música sobe") for s in subidas or []
              if s.inicio_s > ANTECIPA["subida"] + 1]
    for c in cortes:
        i, a, b = c["indice"], c["inicio_s"], c["fim_s"]
        if c["tipo"] == "tela_final":
            ideias.append(Efeito("brilho", a + .05, a + .05, f"cena {i}: chamada na tela"))
        if c["tipo"] != "narracao":
            continue
        codigo = blocos.get(str(i), "")
        carimbo = _segundo_do_carimbo(i, codigo, a, b)
        if carimbo is not None:
            ideias.append(Efeito("carimbo", carimbo, carimbo, f"cena {i}: o carimbo bate"))
        if re.search(r"\bdisco\(|\(\s*\"disco\"", codigo):
            ideias.append(Efeito("disco", a + .05, a + .05, f"cena {i}: disco em cena"))
        if any(abs(a - f) < .05 for f in inicios_de_frase):
            ideias.append(Efeito("troca", a - ANTECIPA["troca"], a, f"cena {i}: frase nova"))
    escolhidos: list[Efeito] = []
    for e in sorted(ideias, key=lambda e: (PRIORIDADE[e.tipo], e.marca_s)):
        if e.inicio_s >= 1.0 and all(abs(e.marca_s - x.marca_s) >= ESPACO_S for x in escolhidos):
            escolhidos.append(e)
    return sorted(escolhidos, key=lambda e: e.inicio_s)


def gravar_efeitos(plano: list[Efeito], total_s: float, saida: Path, volume: float = 30) -> Path:
    """Uma faixa WAV do tamanho do vídeo com todos os efeitos no lugar."""
    faixa = array.array("f", bytes(4 * int(total_s * TAXA)))
    prontos: dict[str, list[float]] = {}
    for e in plano:
        if e.tipo not in prontos:
            som = SONS[e.tipo]()
            pico = max(map(abs, som)) or 1.0
            prontos[e.tipo] = [v / pico * NIVEL[e.tipo] * volume / 100 for v in som]
        p = int(e.inicio_s * TAXA)
        for k, v in enumerate(prontos[e.tipo]):
            if p + k >= len(faixa):
                break
            faixa[p + k] += v
    pcm = array.array("h", (int(max(-1.0, min(1.0, v)) * 32767) for v in faixa))
    if sys.byteorder == "big":  # pragma: no cover
        pcm.byteswap()
    saida.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(saida), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(pcm.tobytes())
    return saida
