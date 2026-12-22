# Monta as cenas (compositions/*.html), a legenda karaoke e o index.html para o HyperFrames.
S = []


def scene(sid, d, art, html_over, js, dark=False, **_):
    corpo = (f'<div class="fos-raiz"><div class="paper{" dark" if dark else ""}"></div><svg class="art" viewBox="0 0 {W} {H}"><g id="{sid}-cam">{art}</g></svg>{html_over}</div>')
    _grava(sid, corpo, js)


def _grava(sid, corpo, js, css=""):
    with open(os.path.join(HERE, "compositions", sid + ".html"), "w", encoding="utf-8") as f:
        f.write(f'<template id="{sid}-template"><div data-composition-id="{sid}" data-width="{W}" data-height="{H}">{f"<style>{css}</style>" if css else ""}{corpo}\n'
                f'<script>(function(){{window.__timelines=window.__timelines||{{}};var tl=gsap.timeline({{paused:true}});{js}\nwindow.__timelines["{sid}"]=tl;}})();</script></div></template>')


def add(i, sid, art, over, js, **kw):
    d = round(T[i + 1] - T[i], 2)
    scene(sid, d, art, over, js(d) if callable(js) else js, **kw)
    S.append((sid, T[i], d))


def _grupos(ps):
    """Legenda em grupos de até 3 palavras ou 18 letras; quebra na pontuação e na pausa."""
    out, atual = [], []
    for k, p in enumerate(ps):
        junto = " ".join(x["text"] for x in atual + [p])
        if atual and (len(atual) >= 3 or len(junto) > 18 or p["start"] - atual[-1]["end"] > .35 or atual[-1]["text"][-1:] in ".?!,;:"):
            out.append(atual)
            atual = []
        atual.append(p)
    return out + ([atual] if atual else [])


def _legendas(ps):
    css = (f".cg {{ position:absolute; left:20px; right:20px; top:985px; text-align:center; font:900 60px/1.1 Inter, Helvetica, Arial, sans-serif; color:#fff; "
           "-webkit-text-stroke:15px #221d19; paint-order:stroke fill; opacity:0; } .cg span { display:inline-block; margin:0 .12em; }")
    corpo, js, gs = "", "", _grupos(ps)
    for k, gr in enumerate(gs):
        corpo += f'<div class="cg" id="lg{k}">' + "".join(f'<span id="lg{k}w{j}">{p["text"].replace("&", "&amp;").replace("<", "&lt;")}</span>' for j, p in enumerate(gr)) + "</div>"
        ini = gr[0]["start"]
        fim = min(gr[-1]["end"] + .35, gs[k + 1][0]["start"] if k + 1 < len(gs) else gr[-1]["end"] + .35)
        js += f'tl.set("#lg{k}",{{opacity:1}},{ini:.2f});tl.set("#lg{k}",{{opacity:0}},{max(fim, ini + .1):.2f});'
        for j, p in enumerate(gr):
            js += (f'tl.set("#lg{k}w{j}",{{color:"#FF9A3D"}},{p["start"]:.2f});tl.fromTo("#lg{k}w{j}",{{scale:.92}},{{scale:1.08,duration:.09,yoyo:true,repeat:1}},{p["start"]:.2f});'
                   + (f'tl.set("#lg{k}w{j}",{{color:"#fff"}},{gr[j + 1]["start"]:.2f});' if j + 1 < len(gr) else ""))
    return corpo, js, css


def finish():
    import shutil
    shutil.copyfile(os.path.join(_KIT, "js", "gsap.min.js"), os.path.join(HERE, "assets", "gsap.min.js"))
    ps = json.load(open(os.path.join(HERE, "assets", "palavras.json"), encoding="utf-8"))
    corpo, js, css = _legendas(ps)
    _grava("legendas", f'<div class="fos-raiz">{corpo}</div>', js, css)
    clip = lambda sid, t, d, faixa, tipo: (f'<div id="{sid}" class="clip" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{t:.2f}" '  # noqa: E731
                                           f'data-duration="{d:.2f}" data-track-index="{faixa}" data-track-kind="{tipo}" data-width="{W}" data-height="{H}"></div>\n')
    clips = "".join(clip(sid, t, d, 1, "graphics") for sid, t, d in S) + clip("legendas", 0, DUR, 2, "captions")
    css_raiz = CSS.replace("#root, .fos-raiz", ".fos-raiz")
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><script src="assets/gsap.min.js"></script><style>body{{margin:0}}{css_raiz}</style></head><body>'
                f'<div id="principal" data-composition-id="principal" data-start="0" data-duration="{DUR:.2f}" data-width="{W}" data-height="{H}" style="position:relative;width:{W}px;height:{H}px;overflow:hidden">\n{clips}'
                f'<audio id="voz" src="assets/narracao.wav" data-start="0" data-duration="{AUDIO:.2f}" data-track-index="5" data-volume="1"></audio></div>'
                '<script>window.__timelines=window.__timelines||{};window.__timelines["principal"]=gsap.timeline({paused:true});</script></body></html>')
    print(f"ok: {len(S)} cenas, {DUR:.2f}s")
