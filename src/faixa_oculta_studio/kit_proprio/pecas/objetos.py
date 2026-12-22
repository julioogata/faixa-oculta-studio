# Objetos. Todos centrados em (x, y), com escala s e id para animar.
def disco(id_, x, y, r, l1="", l2="", cor=None):
    sulcos = "".join(f'<circle r="{r * k:.0f}" fill="none" stroke="#4A453F" stroke-width="2.5"/>' for k in (.9, .8, .7, .6, .5))
    brilho = f'<path d="M0,0 L{r * .62:.0f},{-r * .7:.0f} A{r * .94:.0f},{r * .94:.0f} 0 0 1 {r * .86:.0f},{-r * .36:.0f}Z M0,0 L{-r * .62:.0f},{r * .7:.0f} A{r * .94:.0f},{r * .94:.0f} 0 0 1 {-r * .86:.0f},{r * .36:.0f}Z" fill="#fff" opacity=".13"/>'
    rot = (txt(0, -r * .07, l1, round(r * .15), CREME) if l1 else "") + (txt(0, r * .22, l2, round(r * .13), CREME) if l2 else "")
    return g(id_, circ(0, 0, r, "#1d1a18", 7) + sulcos + brilho + circ(0, 0, round(r * .38), cor or LARANJA, 5) + rot + circ(0, 0, round(r * .04), PAPEL, 3), x, y)


def capa_lp(id_, x, y, s=1.0, titulo="", cor="#D9A441", rot=0):
    m = ret(-120, -120, 240, 240, cor, 7, 6) + "".join(f'<circle cx="0" cy="14" r="{r}" fill="none" stroke="{INK}" stroke-width="4" opacity=".55"/>' for r in (30, 50, 70)) + ret(-108, -108, 216, 46, CREME, 4, 3) + txt(0, -73, titulo, 36)
    return g(id_, m, x, y, s, rot)


def calpage(id_, x, y, s, topo, numero, larg=230, cor=None):
    m = ret(-larg / 2, -130, larg, 260, CREME, 7, 12) + _p(f"M{-larg / 2},-68 V-118 Q{-larg / 2},-130 {-larg / 2 + 12},-130 H{larg / 2 - 12} Q{larg / 2},-130 {larg / 2},-118 V-68Z", fill=cor or VERMELHO, sw=7)
    m += txt(0, -82, topo, 42, CREME) + txt(0, 72, numero, round(min(150, larg * 2.2 / max(1, len(str(numero)))))) + "".join(circ(dx, -132, 9, "#8C8577", 4) for dx in (-larg * .28, larg * .28))
    return g(id_, m, x, y, s)


def bulb(id_, x, y, s=1.0):
    raios_ = _p("M0,-150 V-182 M106,-106 L128,-128 M-106,-106 L-128,-128 M150,0 H182 M-150,0 H-182", sw=9, cor=LARANJA)
    return g(id_, raios_ + _p("M-44,70 C-46,30 -96,10 -92,-42 C-88,-124 88,-124 92,-42 C96,10 46,30 44,70Z", fill=AMARELO, sw=7) + _p("M-24,64 L-30,-10 L0,16 L30,-10 L24,64", sw=5) + ret(-40, 72, 80, 44, "#8C8577", 6, 8) + _p("M-40,94 H40", sw=5), x, y, s)


def qmark(id_, x, y, s=1.0):
    return g(id_, txt(0, 62, "?", 190, LARANJA, extra=f'stroke="{INK}" stroke-width="9" paint-order="stroke"'), x, y, s)


def cassete(id_, x, y, s=1.0, rot=0, rotulo=""):
    rolo = lambda n, cx: f'<g transform="translate({cx},8)"><g id="{id_}r{n}">' + circ(0, 0, 26, CREME, 5) + _p("M-14,0 H14 M0,-14 V14", sw=5) + "</g></g>"  # noqa: E731
    return g(id_, ret(-160, -100, 320, 200, "#4A4A52", 8, 16) + ret(-138, -84, 276, 60, CREME, 5, 6) + txt(0, -40, rotulo, 40) + ret(-92, -24, 184, 64, "#2B2A30", 5, 30) + rolo(1, -56) + rolo(2, 56) + _p("M-90,100 L-76,58 H76 L90,100", fill="#6A6A74", sw=6), x, y, s, rot)


def nota(id_, x, y, s=1.0, cor=None, dupla=False):
    c = cor or INK
    m = (f'<ellipse cx="-16" cy="0" rx="17" ry="13" transform="rotate(-18 -16 0)" fill="{c}" stroke="{INK}" stroke-width="4"/>' + _p("M0,-4 V-72", sw=7))
    m += (f'<ellipse cx="38" cy="-10" rx="17" ry="13" transform="rotate(-18 38 -10)" fill="{c}" stroke="{INK}" stroke-width="4"/>' + _p("M54,-14 V-84 L0,-72", sw=9)) if dupla else _p("M0,-72 C6,-52 28,-50 24,-26", sw=7)
    return g(id_, m, x, y, s)


def notas(id_, x, y, s=1.0):
    return f'<g transform="translate({x},{y}) scale({s})">' + nota(f"{id_}1", 0, 0, 1.5, LARANJA, True) + nota(f"{id_}2", 130, -90, 1.2, AZUL) + nota(f"{id_}3", -110, -110, 1.1, VERDE) + "</g>"


def cadeado(id_, x, y, s=1.0):
    return g(id_, _p("M-38,-20 V-58 C-38,-112 38,-112 38,-58 V-20", sw=26) + _p("M-38,-20 V-58 C-38,-112 38,-112 38,-58 V-20", sw=13, cor="#B9BDC4") + ret(-62, -24, 124, 104, AMARELO, 7, 14) + circ(0, 18, 13, INK, 2) + _p("M0,20 V48", sw=10), x, y, s)


def papel(id_, x, y, s=1.0, titulo="PROCESSO", rot=0, cor=None):
    return g(id_, ret(-62, -84, 124, 168, CREME, 6, 4) + ret(-62, -84, 124, 38, cor or VERMELHO, 5, 4) + txt(0, -55, titulo, 30, CREME) + _p("M-42,-24 H42 M-42,-2 H42 M-42,20 H42 M-42,42 H10", sw=4, cor="#8C8577"), x, y, s, rot)


def celular(id_, x, y, s=1.0, tela="#8FD3E8", texto="", rot=0):
    return g(id_, ret(-70, -130, 140, 260, "#2B2E38", 8, 20) + f'<rect id="{id_}t" x="-56" y="-108" width="112" height="196" rx="6" fill="{tela}"/>' + circ(0, 108, 10, "#6A6F7C", 3) + (txt(0, 6, texto, 44, CREME) if texto else ""), x, y, s, rot)


def carro(id_, x, y, s=1.0, cor="#6E8CA0", poeira=True):
    c = _p("M-230,-40 C-234,-84 -204,-94 -150,-100 C-118,-150 -92,-172 -40,-172 H54 C98,-172 124,-140 150,-100 C206,-94 234,-80 230,-40Z", fill=cor, sw=8)
    c += _p("M-126,-102 C-104,-140 -86,-152 -44,-152 H-4 V-102Z", fill=VIDRO, sw=6) + _p("M14,-152 H50 C82,-152 102,-132 124,-102 H14Z", fill=VIDRO, sw=6)
    c += _p("M4,-100 V-44 M22,-82 H46", sw=5) + circ(-212, -68, 11, AMARELO, 4) + ret(208, -80, 20, 20, VERMELHO, 4, 4)
    for dx in (-130, 132):
        c += circ(dx, -36, 42, "#2B2825", 7) + circ(dx, -36, 17, "#B9BDC4", 5)
    if poeira:
        c += '<path d="M-204,-88 C-160,-104 -120,-98 -96,-130 C-60,-166 20,-168 60,-160 C104,-148 126,-108 190,-94 C120,-104 60,-116 0,-108 C-70,-104 -140,-84 -204,-88Z" fill="#C9B48A" opacity=".75"/>'
        c += _p("M-88,-134 L-60,-112 M-60,-140 L-34,-116", sw=5, cor="#E9DDBD")
    return f'<ellipse cx="{x}" cy="{y + 4}" rx="{240 * s:.0f}" ry="{16 * s:.0f}" fill="#221d19" opacity=".25"/>' + g(id_, c, x, y, s)


def camera_tv(id_, x, y, s=1.0):
    return g(id_, _p("M0,40 L-70,300 M0,40 L70,300 M0,40 V300", sw=11) + ret(-104, -56, 208, 112, "#3A3D47", 8, 12) + _p("M-104,-26 L-164,-52 V52 L-104,26Z", fill="#6A6F7C", sw=7) + circ(-52, -86, 34, "#4E5260", 7) + circ(38, -86, 34, "#4E5260", 7) + f'<circle id="{id_}luz" cx="72" cy="-24" r="12" fill="{VERMELHO}" stroke="{INK}" stroke-width="4"/>' + txt(-10, 22, "TV", 56, CREME), x, y, s)


def cartaz(id_, x, y, s=1.0, l1="CADÊ", l2="BELCHIOR?", rot=0):
    return g(id_, ret(-78, -100, 156, 200, CREME, 6, 3) + txt(0, -52, l1, 48) + circ(0, -2, 32, "#D8CDB2", 5) + _p("M-19,8 C-10,-4 10,-4 19,8", sw=8) + txt(0, 80, l2, 41, VERMELHO) + circ(0, -90, 6, VERMELHO, 3), x, y, s, rot)


def alto_falante(id_, x, y, s=1.0):
    return g(id_, ret(-70, -110, 140, 220, "#4A4038", 8, 10) + circ(0, -56, 28, "#8C8577", 6) + circ(0, 38, 48, "#8C8577", 7) + circ(0, 38, 18, INK, 3), x, y, s)
