"""Conferência da linguagem de cinema: lê as marcas que a câmera deixa em cada cena e devolve o que fugiu do padrão.

O padrão é o que o Julio aprovou em 20 e 21/12/2026 (enquadramentos, câmeras ousadas com limite, easing) mais as emendas
entre cortes. Só vale para vídeo de verdade (8 cenas de narração ou mais).
"""

from __future__ import annotations

import json
import re
from typing import Any

EASING = ("empurra", "recua", "varre")  # uma por cena, sem teto
OUSADAS = ("crash", "contra", "whip", "dolly", "orbita", "rampa")
MAX_OUSADAS = 8
MIN_PLANOS = 4
MAX_CENA_S = 4.0
MAX_FORCADA = 4
TEMPO_MINIMO = {"orbita": 1.2, "dolly": 1.2, "whip": 1.2, "crash": .7, "contra": .7, "rampa": .7}
_MARCA = re.compile(r"/\* fos-cine (\{.*?\}) \*/")


def ler_marca(js: str) -> dict[str, Any]:
    """Plano, câmera e emendas de uma cena ({} quando ela não usa a linguagem de cinema)."""
    m = _MARCA.search(js or "")
    return json.loads(m[1]) if m else {}


def conferir(cenas: list[tuple[int, float, dict[str, Any], str]]) -> list[dict[str, Any]]:
    """cenas = [(índice, duração, marca, tipo)], na ordem do vídeo, com capa e loop."""
    if sum(tipo == "narracao" for *_, tipo in cenas) < 8:
        return []
    out: list[dict[str, Any]] = []
    erro = lambda i, texto: out.append({"cena": i, "problema": texto})  # noqa: E731
    for i, _, m, tipo in cenas:
        if tipo == "narracao" and not m:
            erro(i, "cena sem linguagem de cinema: use m_cine(...) ou fos_cine(...), com plano e câmera")
    for i, d, m, tipo in cenas:
        if tipo == "narracao" and d > MAX_CENA_S + .01:
            erro(i, f"cena de {d:.1f} s: nenhum plano passa de {MAX_CENA_S:.0f} s, divida em dois")
        cam = m.get("camera", "")
        if d < TEMPO_MINIMO.get(cam, 0):
            erro(i, f"câmera '{cam}' precisa de pelo menos {TEMPO_MINIMO[cam]} s e a cena tem {d:.2f} s")
    planos = {m["plano"] for *_, m, _ in cenas if m.get("plano")}
    if planos and len(planos) < MIN_PLANOS:
        erro(-1, f"só {len(planos)} enquadramento(s) no vídeo: use pelo menos {MIN_PLANOS}")
    ousadas = [i for i, _, m, _ in cenas if m.get("camera") in OUSADAS]
    for i in ousadas[MAX_OUSADAS:]:
        erro(i, f"movimentos ousados demais (máximo {MAX_OUSADAS} no vídeo): troque por empurra, recua, varre ou leve")
    for i in [i for i, _, m, _ in cenas if m.get("plano") == "forcada"][MAX_FORCADA:]:
        erro(i, f"perspectiva forçada demais (máximo {MAX_FORCADA} no vídeo)")
    for (_, _, a, _), (i, _, b, _) in zip(cenas, cenas[1:]):
        if not a or not b:
            continue
        if a.get("plano") and a.get("plano") == b.get("plano"):
            erro(i, f"enquadramento '{b['plano']}' igual ao do corte anterior: escolha outro")
        if a.get("camera") in OUSADAS and b.get("camera") in OUSADAS:
            erro(i, "dois movimentos ousados seguidos: um deles precisa respirar")
        if a.get("sai", "") != b.get("entra", ""):
            erro(i, f"emenda quebrada: o corte anterior sai para '{a.get('sai') or 'corte seco'}' e este entra por '{b.get('entra') or 'corte seco'}'")
    return out
