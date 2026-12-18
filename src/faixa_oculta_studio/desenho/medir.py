"""Módulo 3: conferência automática de cada cena (sem IA), medida no navegador.

- Título da capa medido: tem que caber entre 20% e 80% da altura, com palavra-chave em laranja (.sun).
- Nenhum texto na faixa da legenda (y 960 a 1110 em 1280) e nenhum texto saindo da tela.
- Loop: a última cena tem que ficar igual à capa (comparação de imagem, SSIM).
Cada problema sai com o número da cena, para refazer só ela.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .formatos import LAYOUTS, Layout
from .rasterizar import ler_pagina, para_png

W, H = 720, 1280  # 9:16 (os outros formatos passam o Layout)
TITULO_MIN, TITULO_MAX = 0.20 * H, 0.80 * H
LEGENDA = (960, 1110)
SSIM_LOOP = 0.97
FOLGA = 6  # px: carimbo de ponta a ponta (como no #50) não conta como saindo da tela

_JS = """
<script>
document.fonts.ready.then(() => {
  const out = [];
  document.querySelectorAll('.fos-cena').forEach((c) => {
    const base = c.getBoundingClientRect();
    const itens = [];
    c.querySelectorAll(':scope .fos-over > *').forEach((e) => {
      const r = e.getBoundingClientRect();
      if (!e.textContent.trim() || r.width === 0) return;
      itens.push({tag: e.tagName.toLowerCase(), id: e.id, cls: e.className, texto: e.textContent.trim().slice(0, 60),
                  x0: r.left - base.left, y0: r.top - base.top, x1: r.right - base.left, y1: r.bottom - base.top,
                  laranja: !!e.querySelector('.sun') || e.classList.contains('sun')});
    });
    out.push(itens);
  });
  document.getElementById('fos-saida').textContent = JSON.stringify(out);
  window.__fos_ok = true;
});
</script>"""


def _pagina(cenas: list[dict[str, Any]], css: str, medir: bool, lay: Layout = LAYOUTS["reels"]) -> str:
    W, H = lay.largura, lay.altura
    blocos = []
    for k, c in enumerate(cenas):
        blocos.append(f'<div class="fos-cena" style="position:absolute;left:{k * W}px;top:0;width:{W}px;height:{H}px;overflow:hidden">'
                      f'<div id="root"><div class="paper{" dark" if c.get("dark") else ""}"></div>'
                      f'<svg class="art" viewBox="0 0 {W} {H}">{c["art"]}</svg><div class="fos-over">{c["over"]}</div></div></div>')
    return ('<!doctype html><html><head><meta charset="utf-8">'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=League+Gothic&family=Inter:wght@400;900&display=block">'
            f'<style>{css} body{{margin:0}} .fos-over{{position:absolute;inset:0}}</style></head><body>'
            + "".join(blocos) + '<pre id="fos-saida" style="display:none"></pre>' + (_JS if medir else "") + "</body></html>")


def medir_textos(cenas: list[dict[str, Any]], css: str, lay: Layout = LAYOUTS["reels"]) -> list[list[dict[str, Any]]]:
    with tempfile.TemporaryDirectory() as tmp:
        pag = Path(tmp) / "medir.html"
        pag.write_text(_pagina(cenas, css, True, lay), encoding="utf-8")
        return json.loads(ler_pagina(pag, lay.largura * len(cenas), lay.altura))


def problemas_de_layout(indices: list[int], medidas: list[list[dict[str, Any]]], capa: int | None,
                        lay: Layout = LAYOUTS["reels"]) -> list[dict[str, Any]]:
    W, H, LEGENDA = lay.largura, lay.altura, lay.legenda
    TITULO_MIN, TITULO_MAX = lay.titulo_min, lay.titulo_max
    problemas = []
    for i, itens in zip(indices, medidas):
        for e in itens:
            nome = f"texto «{e['texto'][:30]}»"
            if e["y1"] > LEGENDA[0] and e["y0"] < LEGENDA[1]:
                problemas.append({"cena": i, "problema": f"{nome} invade a faixa da legenda (y {e['y0']:.0f}–{e['y1']:.0f}; "
                                                         f"a faixa vai de {LEGENDA[0]} a {LEGENDA[1]})"})
            if e["x0"] < -FOLGA or e["x1"] > W + FOLGA or e["y0"] < -FOLGA or e["y1"] > H + FOLGA:
                problemas.append({"cena": i, "problema": f"{nome} sai da tela"})
        if i == capa:
            titulos = sorted(itens, key=lambda e: (e["x1"] - e["x0"]) * (e["y1"] - e["y0"]), reverse=True)
            if not titulos:
                problemas.append({"cena": i, "problema": "a capa não tem título"})
                continue
            t = titulos[0]
            if t["y0"] < TITULO_MIN or t["y1"] > TITULO_MAX:
                problemas.append({"cena": i, "problema": f"título da capa fora da área segura: vai de {t['y0'] / H:.0%} a "
                                                         f"{t['y1'] / H:.0%} da altura (tem que ficar entre 20% e 80%)"})
            if not t["laranja"]:
                problemas.append({"cena": i, "problema": "título da capa sem palavra-chave em laranja (OR/ORD)"})
    return problemas


def loop_igual_a_capa(capa: dict[str, Any], loop: dict[str, Any], css: str, lay: Layout = LAYOUTS["reels"]) -> float:
    """SSIM entre a primeira imagem da capa e a do loop (sem animação)."""
    from ..narracao.audio import _ffmpeg

    W, H = lay.largura, lay.altura
    with tempfile.TemporaryDirectory() as tmp:
        pag = Path(tmp) / "loop.html"
        pag.write_text(_pagina([capa, loop], css, False, lay), encoding="utf-8")
        png = para_png(pag, Path(tmp) / "loop.png", 2 * W, H)
        r = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(png), "-lavfi",
                            f"[0:v]split[x][y];[x]crop={W}:{H}:0:0[a];[y]crop={W}:{H}:{W}:0[b];[a][b]ssim", "-f", "null", "-"],
                           capture_output=True, text=True)
        m = re.search(r"All:([\d.]+)", r.stderr)
        return float(m[1]) if m else 0.0


def conferir_cenas(cortes: list[Any], previa: dict[str, Any], lay: Layout = LAYOUTS["reels"]) -> list[dict[str, Any]]:
    """Todas as conferências automáticas de layout; cada problema com o número da cena."""
    por_inicio = {round(c["inicio"], 2): c for c in previa.get("cenas", [])}
    pares = [(c.indice, por_inicio[round(c.inicio_s, 2)], c.tipo) for c in cortes if round(c.inicio_s, 2) in por_inicio]
    if not pares:
        return []
    css = previa.get("css", "")
    medidas = medir_textos([p[1] for p in pares], css, lay)
    capa = next((i for i, _, t in pares if t == "capa"), None)
    problemas = problemas_de_layout([p[0] for p in pares], medidas, capa, lay)
    loop = next(((i, c) for i, c, t in pares if t == "loop"), None)
    if capa is not None and loop:
        s = loop_igual_a_capa(pares[0][1], loop[1], css, lay)
        if s < SSIM_LOOP:
            problemas.append({"cena": loop[0], "problema": f"o loop não volta igual à capa (semelhança {s:.2f}; precisa "
                                                           f"de {SSIM_LOOP}): use a mesma arte e o mesmo título da cena 0"})
    return problemas
