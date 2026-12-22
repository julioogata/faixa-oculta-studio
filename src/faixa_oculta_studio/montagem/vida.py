"""Vida nas cenas: câmera bem lenta e piscadas, por cima da animação que o kit já faz.

O traço, as poses, os textos e a legenda não mudam: só entram dois movimentos na linha do tempo de cada cena da
composição do Studio (nada é escrito no kit nem nos vídeos antigos).
- câmera: a arte aproxima ou afasta até 4,5% durante a cena, alternando; os textos ficam parados.
- piscada: os olhos (#pid-eyes) fecham por um instante, em momento diferente para cada personagem.
Capa, loop e tela final ficam como estão: a capa é a thumbnail e o loop tem que voltar igual a ela.
Se o kit já anima aquele elemento, o Studio não mexe nele.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ZOOM = 1.045
MARCA = "fos-vida"

_CLIP = re.compile(r'<div\b[^>]*\bdata-composition-src="[^"]+"[^>]*>')

_JS = """<script data-%(marca)s="1">
(function () {
  try {
    var c = %(dados)s, tl = (window.__timelines || {})[c.id];
    if (!tl || !tl.to || !tl.getTweensOf && !window.gsap) return;
    var livre = function (el) {
      return !window.gsap.getTweensOf(el).some(function (t) {
        var v = t.vars || {}; return "scale" in v || "scaleX" in v || "scaleY" in v || "transform" in v;
      });
    };
    var raizes = document.querySelectorAll('[data-composition-id="' + c.id + '"]');
    var achar = function (sel) {
      var out = [];
      raizes.forEach(function (r) { r.querySelectorAll(sel).forEach(function (e) { if (out.indexOf(e) < 0) out.push(e); }); });
      return out;
    };
    achar("svg.art").forEach(function (arte) {
      if (!c.de || !livre(arte)) return;
      tl.fromTo(arte, {scale: c.de, transformOrigin: "50%% 45%%"},
                {scale: c.para, duration: c.d, ease: "none", immediateRender: c.de !== 1}, 0);
    });
    achar('[id$="-eyes"]').forEach(function (olhos, k) {
      if (!livre(olhos)) return;
      for (var t = c.pisca + k * 0.37; t < c.d - 0.25; t += 2.6 + k * 0.3)
        tl.to(olhos, {scaleY: 0.08, transformOrigin: "50%% 50%%", duration: 0.07, repeat: 1, yoyo: true, ease: "none"}, t);
    });
  } catch (e) { /* sem vida extra: a cena sai como o kit desenhou */ }
})();
</script>"""


def cenas_do_index(index: Path) -> list[dict[str, Any]]:
    """Cada cena do index.html da composição: id, arquivo, início e duração (sem a faixa das legendas)."""
    cenas = []
    for m in _CLIP.finditer(index.read_text(encoding="utf-8")):
        at = dict(re.findall(r'([\w-]+)="([^"]*)"', m[0]))
        if at.get("data-track-kind", "graphics") != "graphics" or "legendas" in at.get("data-composition-src", ""):
            continue
        if at.get("data-composition-id") and at.get("data-start") and at.get("data-duration"):
            cenas.append({"id": at["data-composition-id"], "arquivo": at["data-composition-src"],
                          "inicio_s": float(at["data-start"]), "duracao_s": float(at["data-duration"])})
    return cenas


def aplicar_vida(pasta: Path, cortes: list[dict[str, Any]]) -> int:
    """Acrescenta câmera e piscadas às cenas de narração da composição. Devolve quantas cenas ganharam vida."""
    tipo = {round(c["inicio_s"], 2): c["tipo"] for c in cortes}
    n = 0
    for cena in cenas_do_index(pasta / "index.html"):
        arq = pasta / cena["arquivo"]
        d = cena["duracao_s"]
        if tipo.get(round(cena["inicio_s"], 2)) != "narracao" or d < .5 or not arq.exists():
            continue
        texto = arq.read_text(encoding="utf-8")
        fim = texto.rfind("</script>")
        if f"data-{MARCA}" in texto or fim < 0:
            continue
        zoom = round(1 + (ZOOM - 1) * min(1.0, d / 1.5), 4)  # cena curta anda menos: a velocidade fica parecida
        de, para = (1, zoom) if n % 2 == 0 else (zoom, 1)
        if "/* fos-cine " in texto:  # a cena já tem câmera própria: só piscadas
            de = para = 0
        dados = {"id": cena["id"], "d": d, "de": de, "para": para, "pisca": round(.35 + (n * .29) % .8, 2)}
        fim += len("</script>")
        arq.write_text(texto[:fim] + "\n" + _JS % {"marca": MARCA, "dados": json.dumps(dados)} + texto[fim:], encoding="utf-8")
        n += 1
    return n
