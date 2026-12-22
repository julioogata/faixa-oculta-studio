# Fundos e lugares.
def floor(y=905, dark=False):
    cols, linha = (("#4A3550", "#3D2C47", "#553C58"), "#241a2e") if dark else (("#C98F56", "#BC8049", "#D49B62"), "#8A5A30")
    s = f'<rect x="-40" y="{y}" width="{W + 80}" height="{H - y + 60}" fill="{cols[0]}"/>'
    vx, base = W / 2, H + 60
    for k in range(-9, 10):
        a, b = vx + k * 62, vx + (k + 1) * 62
        A, B = vx + k * 190, vx + (k + 1) * 190
        s += f'<path d="M{a},{y} L{b},{y} L{B},{base} L{A},{base}Z" fill="{cols[k % 3]}" stroke="{linha}" stroke-width="4"/>'
    return s + _p(f"M-40,{y} C{W * .25:.0f},{y - 6} {W * .72:.0f},{y + 8} {W + 40},{y - 2}", sw=6)


def raios(id_, cx, cy, cores, n=18, R=1300):
    s = f'<rect x="-40" y="-40" width="{W + 80}" height="{H + 80}" fill="{cores[0]}"/><g transform="translate({cx},{cy})"><g id="{id_}">'
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + .5) / n
        s += f'<path d="M0,0 L{R * math.cos(a):.0f},{R * math.sin(a):.0f} L{R * math.cos(b):.0f},{R * math.sin(b):.0f}Z" fill="{cores[1]}"/>'
    return s + "</g></g>"


R = lambda n, a, b: raios(f"ry{n}", W // 2, 600, (a, b)) + floor(905)  # noqa: E731


def rua(y=940, noite=False):
    c1, c2 = ("#4B4F66", "#3A3D52") if noite else ("#B9B2A2", "#8F8A80")
    return (f'<rect x="-40" y="{y}" width="{W + 80}" height="{H - y + 60}" fill="{c1}"/>' + _p(f"M-40,{y} H{W + 40}", sw=6) + f'<rect x="-40" y="{y + 90}" width="{W + 80}" height="{H}" fill="{c2}"/>'
            + _p(f"M-40,{y + 90} H{W + 40}", sw=6) + _p(f"M0,{y + 215} H{W}", sw=10, cor="#F2E3B0", extra='stroke-dasharray="60 46"'))


def predio(x, y, w, h, cor, janelas=(3, 5), acesas=()):
    s = ret(x, y - h, w, h, cor, 6, 2)
    cx, cy = janelas
    for i in range(cx):
        for j in range(cy):
            s += ret(round(x + w * (i + .22) / cx, 1), round(y - h + h * (j + .2) / cy, 1), round(w * .56 / cx, 1), round(h * .5 / cy, 1), AMARELO if (i, j) in acesas else VIDRO, 4, 2)
    return s


def janeloes(id_, x, y, w, h, dentro="", escuro=False, reflexo=True, cols=3, lins=3):
    """Nove janelões (3x3) de vidro transparente; 'dentro' é o que se vê atrás do vidro. #id_-luz apaga a luz de dentro."""
    clip = f"{id_}-c"
    s = f'<clipPath id="{clip}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
    s += ret(x - 20, y - 20, w + 40, h + 40, "#8A5A30", 8, 6)
    s += f'<g clip-path="url(#{clip})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{"#39425A" if escuro else "#F1D9A0"}"/>{dentro}'
    s += f'<rect id="{id_}-luz" x="{x}" y="{y}" width="{w}" height="{h}" fill="#1D2236" opacity="{.35 if escuro else 0}"/>'
    s += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{VIDRO}" opacity=".1"/>'
    if reflexo:
        s += f'<g id="{id_}-ref">' + "".join(f'<path d="M{x + w * a:.0f},{y + h} L{x + w * (a + .34):.0f},{y} h{w * b:.0f} L{x + w * (a + b):.0f},{y + h}Z" fill="#fff" opacity=".2"/>' for a, b in ((-.05, .1), (.12, .04), (.55, .13))) + "</g>"
    s += "</g>"
    for k in range(1, cols):
        s += _p(f"M{x + w * k / cols:.0f},{y} V{y + h}", sw=17) + _p(f"M{x + w * k / cols:.0f},{y} V{y + h}", sw=8, cor="#A06B3C")
    for k in range(1, lins):
        s += _p(f"M{x},{y + h * k / lins:.0f} H{x + w}", sw=17) + _p(f"M{x},{y + h * k / lins:.0f} H{x + w}", sw=8, cor="#A06B3C")
    return s + ret(x, y, w, h, "none", 7, 2)


def parede(cor="#D9B48A", y=940):
    tij = "".join(f'<path d="M{(k * 97 + 30) % 700},{120 + (k * 173) % (y - 200)} h44 v18 h-44Z" fill="none" stroke="{INK}" stroke-width="3" opacity=".25"/>' for k in range(18))
    return f'<rect x="-40" y="-40" width="{W + 80}" height="{y + 40}" fill="{cor}"/>' + tij


def vitrine(id_, x, y, w, h, dentro, letreiro="DISCOS", cor=None):
    s = ret(x - 24, y - 24, w + 48, h + 60, "#7A4A2A", 8, 6) + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#F6E7BF"/>{dentro}'
    s += f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{VIDRO}" opacity=".2"/>' + f'<g id="{id_}-ref"><path d="M{x + 40},{y + h} L{x + 190},{y} h60 L{x + 100},{y + h}Z M{x + 130},{y + h} L{x + 280},{y} h22 L{x + 152},{y + h}Z" fill="#fff" opacity=".3"/></g>' + ret(x, y, w, h, "none", 7, 2)
    n, lt = 8, (w + 80) / 8
    s += "".join(f'<path d="M{x - 40 + k * lt:.0f},{y - 92} h{lt:.0f} v66 a{lt / 2:.0f},22 0 0 1 {-lt:.0f},0Z" fill="{(cor or VERMELHO) if k % 2 else CREME}" stroke="{INK}" stroke-width="5"/>' for k in range(n))
    return s + ret(x + w / 2 - 130, y - 172, 260, 84, INK, 6, 8) + txt(x + w / 2, y - 110, letreiro, 68, AMARELO)


# Contornos simplificados (longitude, latitude), só para reconhecer o lugar.
_BRASIL = [(-51.6, 4.2), (-50, 1), (-48.4, -.6), (-44.5, -2.4), (-41.5, -2.8), (-38.5, -3.7), (-36.6, -4.8), (-35.2, -5.6), (-34.8, -8), (-37, -11), (-38.8, -13), (-39, -17), (-40.4, -20.8), (-42, -22.9), (-44.8, -23.3), (-48, -25.2), (-48.7, -28), (-50.2, -30), (-52.2, -32.2), (-53.4, -33.7), (-55.8, -30.9), (-57.6, -30.2), (-55.2, -27.9), (-53.7, -26.8), (-54.5, -25.5), (-54.3, -24), (-55.8, -22.3), (-57.9, -22), (-57.8, -18), (-60, -16.2), (-60.4, -13.8), (-65.3, -10.6), (-68.6, -11.1), (-70.6, -9.5), (-73.7, -7.3), (-73, -5), (-70, -4.3), (-69.5, 1), (-67, 1.8), (-64, 2), (-64, 4.2), (-60.7, 5), (-59.9, 2), (-57, 2), (-54.5, 2.3)]
_URUGUAI = [(-53.4, -33.7), (-54.3, -34.7), (-56.2, -34.9), (-58, -34.2), (-58.2, -32.4), (-57.6, -30.2), (-55.8, -30.9)]


def _contorno(pts, x0, y0, k):
    return "M" + " L".join(f"{x0 + (a + 54) * k:.1f},{y0 - (b + 15) * k:.1f}" for a, b in pts) + "Z"


def ponto_mapa(lon, lat, x, y, k):
    return round(x + (lon + 54) * k, 1), round(y - (lat + 15) * k, 1)


def mapa(id_, x, y, k=13.0, uruguai=False):
    """Mapa do Brasil centrado perto de (x, y); k = pixels por grau. Com uruguai=True desenha também o Uruguai."""
    s = _p(_contorno(_BRASIL, 0, 0, k), fill=VERDE, sw=7)
    s += _p(_contorno(_URUGUAI, 0, 0, k), fill="#6FA8DC", sw=6) if uruguai else ""
    return g(id_, s, x, y)


def casinha(id_, x, y, s=1.0, cor="#E8A24A", acesa=True):
    return g(id_, ret(-70, -100, 140, 100, cor, 7, 3) + _p("M-90,-96 L0,-172 L90,-96Z", fill="#A8433D", sw=7) + ret(-50, -76, 42, 40, AMARELO if acesa else "#39425A", 5, 2) + _p("M-29,-76 V-36 M-50,-56 H-8", sw=4) + ret(14, -70, 36, 70, "#7A4A2A", 5, 3), x, y, s)


def aviao(id_, x, y, s=1.0):
    return g(id_, _p("M-150,0 C-150,-26 -120,-30 -90,-30 H100 C140,-30 166,-10 168,4 C160,24 130,26 90,26 H-90 L-150,0Z", fill=CREME, sw=7) + _p("M-120,-26 L-152,-92 H-116 L-74,-30Z", fill=AZUL, sw=6) + _p("M-10,8 L-70,86 H-34 L58,10Z", fill="#B9BDC4", sw=6) + "".join(circ(a, -8, 7, VIDRO, 3) for a in range(-60, 110, 30)), x, y, s)
