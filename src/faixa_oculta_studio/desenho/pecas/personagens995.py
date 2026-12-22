# Linguagem de cinema do Faixa Oculta Studio (só no 9:16): vilão genérico, vida, ações, enquadramentos e câmera.
# m_cine(...) é o molde: uma linha por corte, montada com qualquer personagem da ficha e qualquer objeto do kit.
# Câmera: a cena tem 4 camadas, que andam em velocidades diferentes (parallax): fx = fundo, mx = meio, ax = atores,
# px = frente. Título, carimbo e karaokê ficam fora das camadas, então não se mexem com a câmera.
# Nomes com "fos_" para nunca bater com peças de vídeos.

import json as _fos_json
import math
import xml.etree.ElementTree as _fos_et

FOS_CAMADAS = {"fx": .45, "mx": .8, "ax": 1.0, "px": 1.35}  # quanto cada camada segue a câmera
FOS_SOBRA = 40  # o cenário passa do quadro 40 px para cada lado
FOS_PLANOS = ("medio", "perto", "contra", "plongee", "extremo", "holandes", "ombro", "aberto", "forcada", "olhos", "olho", "canto", "malas", "duelo")
FOS_CAMERAS = ("leve", "crash", "contra", "whip", "dolly", "orbita", "rampa")
FOS_ACOES = ("carimbar", "porta", "rasgar", "expulsar", "amassar", "costas", "cantar", "comemorar")
FOS_MAOS = ("punho", "dedo", "carimbo", "microfone")
_fos_nr = lambda v: round(float(v), 3)


# ---------- vilão sem nome: caricatura genérica ----------
def fos_vilao(pid, x, y, s=1.0, **kw):  # terno escuro, gravata vermelha, cabelo lambido; não é ninguém real
    d = dict(body="suit", color="#23222d", hairk="slick", hairc="#15131a", ears=True, arms_front=True, arm_l=(24, None), arm_r=(-24, None))
    d.update(kw)
    return person(pid, x, y, s, **d)


# ---------- objetos novos ----------
def fos_carimbo_obj(p):
    return (f'<g id="{p}">' + _p("M-26,-120 C-44,-150 -34,-190 0,-192 C34,-190 44,-150 26,-120 L18,-58 L-18,-58Z", fill="#8A5A34", sw=6)
            + _p("M-70,-58 L70,-58 L78,-12 L-78,-12Z", fill="#6B4C30", sw=6) + _p("M-84,-12 L84,-12 L84,14 L-84,14Z", fill="#C0392B", sw=6)
            + _p("M-16,-170 C-24,-158 -24,-146 -18,-136", sw=4).replace(INK, "#D9A877") + "</g>")


def fos_contrato_obj(p):
    linhas = "".join(f'<path d="M-72,{y} L{72 - (k % 3) * 22},{y}" stroke="#8d8780" stroke-width="7" stroke-linecap="round"/>' for k, y in enumerate(range(-72, 60, 26)))
    return (f'<g id="{p}">' + _p("M-104,-140 L104,-140 L104,140 L-104,140Z", fill="#FBF8EF", sw=6) + txt(0, -94, "CONTRATO", 38, INK) + linhas
            + _p("M-70,104 C-50,74 -40,124 -20,96 C-6,80 4,112 30,98", sw=5) + '<circle cx="66" cy="96" r="22" fill="#C0392B" stroke="' + INK + '" stroke-width="5"/></g>')


def fos_metades(pid, desenhar, caixa):
    """Qualquer objeto partido em dois por um raio: grupos {pid}-ma e {pid}-mb. Parado, aparece quebrado."""
    x, y, w, h = caixa
    m, x0, x1, y0, y1 = x + w / 2, x - 30, x + w + 30, y - 30, y + h + 30
    zig = [(m + (18 if k % 2 else -18) * w / 200, y0 + (y1 - y0) * k / 6) for k in range(7)]
    fio = " ".join(f"L{a:.1f},{b:.1f}" for a, b in zig)
    esq, dir_ = f"M{x0:.1f},{y0:.1f} {fio} L{x0:.1f},{y1:.1f}Z", f"M{x1:.1f},{y0:.1f} {fio} L{x1:.1f},{y1:.1f}Z"
    return f'<g id="{pid}-mi" opacity="0">{desenhar(pid + "i")}</g>' + "".join(
                   f'<g transform="translate({dx},{h * .03:.0f}) rotate({r} {m:.0f} {y + h:.0f})"><g id="{pid}-m{n}"><clipPath id="{pid}-c{n}"><path d="{d}"/></clipPath>'
                   f'<g clip-path="url(#{pid}-c{n})">{desenhar(pid + n)}</g>' + _p("M" + fio[1:], sw=5) + "</g></g>"
                   for n, d, dx, r in (("a", esq, -w * .09, -11), ("b", dir_, w * .09, 11)))


def fos_metades_js(pid, t, w=200):
    """Antes de t o objeto está inteiro; em t ele racha e as metades se afastam."""
    t = round(max(.034, t), 3)
    js = f'    tl.set("#{pid}-mi", {{ opacity: 1 }}, 0); tl.set("#{pid}-mi", {{ opacity: 0 }}, {t});\n'
    for n, dx, r in (("a", w * .07, 9), ("b", -w * .07, -9)):
        js += (f'    tl.set("#{pid}-m{n}", {{ opacity: 0, x: {dx:.0f}, rotation: {r}, svgOrigin: "0 0" }}, 0); tl.set("#{pid}-m{n}", {{ opacity: 1 }}, {t});\n'
               f'    tl.to("#{pid}-m{n}", {{ x: 0, rotation: 0, duration: .16, ease: "power3.out", svgOrigin: "0 0" }}, {t});\n')
    return js


# ---------- perspectiva: deforma o boneco inteiro, traço por traço ----------
_FOS_TOK = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?")
_FOS_N = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _fos_arco(x0, y0, rx, ry, fi, grande, horario, x, y):
    """Arco do SVG em pontos (bastam retinhas curtas neste traço)."""
    rx, ry, f = abs(rx), abs(ry), math.radians(fi)
    if rx < 1e-6 or ry < 1e-6:
        return [(x, y)]
    dx, dy = (x0 - x) / 2, (y0 - y) / 2
    a, b = math.cos(f) * dx + math.sin(f) * dy, -math.sin(f) * dx + math.cos(f) * dy
    lam = (a / rx) ** 2 + (b / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = max(0, (rx * ry) ** 2 - (rx * b) ** 2 - (ry * a) ** 2)
    den = (rx * b) ** 2 + (ry * a) ** 2 or 1e-9
    k = math.sqrt(num / den) * (-1 if bool(grande) == bool(horario) else 1)
    ca, cb = k * rx * b / ry, -k * ry * a / rx
    cx, cy = math.cos(f) * ca - math.sin(f) * cb + (x0 + x) / 2, math.sin(f) * ca + math.cos(f) * cb + (y0 + y) / 2
    t0, t1 = math.atan2((b - cb) / ry, (a - ca) / rx), math.atan2((-b - cb) / ry, (-a - ca) / rx)
    d = t1 - t0
    if horario and d < 0:
        d += 2 * math.pi
    if not horario and d > 0:
        d -= 2 * math.pi
    n = max(4, int(abs(d) / .3))
    return [(cx + rx * math.cos(t0 + d * j / n) * math.cos(f) - ry * math.sin(t0 + d * j / n) * math.sin(f),
             cy + rx * math.cos(t0 + d * j / n) * math.sin(f) + ry * math.sin(t0 + d * j / n) * math.cos(f)) for j in range(1, n + 1)]


def _fos_caminho(d, pt):
    """Reescreve um caminho SVG passando cada ponto por pt(x, y)."""
    toks, out, i, cmd = _FOS_TOK.findall(d), [], 0, ""
    x = y = sx = sy = 0.0
    ult = None  # último ponto de controle (S e T)
    P = lambda a, b: "%.1f,%.1f" % pt(a, b)  # noqa: E731
    while i < len(toks):
        if toks[i].isalpha() and toks[i].upper() in _FOS_N:
            cmd, i = toks[i], i + 1
        C, rel = cmd.upper(), cmd.islower()
        v = [float(t) for t in toks[i:i + _FOS_N[C]]]
        i += _FOS_N[C]
        bx, by = (x, y) if rel else (0.0, 0.0)
        if C == "Z":
            out.append("Z")
            x, y, ult = sx, sy, None
            continue
        if C == "H":
            v, C = [v[0] + bx, y], "L"
        elif C == "V":
            v, C = [x, v[0] + by], "L"
        elif C == "A":
            fim = (v[5] + bx, v[6] + by)
            out += ["L" + P(*q) for q in _fos_arco(x, y, *v[:5], *fim)]
            (x, y), ult = fim, None
            continue
        else:
            v = [c + (bx if j % 2 == 0 else by) for j, c in enumerate(v)]
        if C in "ML":
            if C == "L":  # reta comprida vira curva na perspectiva: um ponto no meio basta
                out.append("L" + P((x + v[0]) / 2, (y + v[1]) / 2))
            out.append(C + P(*v))
            if C == "M":
                sx, sy, cmd = v[0], v[1], "l" if rel else "L"
            ult = None
        elif C in "CS":
            if C == "S":
                v = [2 * x - ult[0], 2 * y - ult[1], *v] if ult else [x, y, *v]
            out.append("C" + " ".join(P(*v[j:j + 2]) for j in (0, 2, 4)))
            ult = v[2:4]
        else:
            if C == "T":
                v = [2 * x - ult[0], 2 * y - ult[1], *v] if ult else [x, y, *v]
            out.append("Q" + " ".join(P(*v[j:j + 2]) for j in (0, 2)))
            ult = v[0:2]
        x, y = v[-2:]
    return " ".join(out)


def _fos_matriz(t):
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for nome, args in re.findall(r"(\w+)\(([^)]*)\)", t or ""):
        a = [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", args)]
        if nome == "translate":
            n = (1, 0, 0, 1, a[0], a[1] if len(a) > 1 else 0)
        elif nome == "scale":
            n = (a[0], 0, 0, a[1] if len(a) > 1 else a[0], 0, 0)
        elif nome == "rotate":
            c, s = math.cos(math.radians(a[0])), math.sin(math.radians(a[0]))
            cx, cy = a[1:3] if len(a) > 2 else (0, 0)
            n = (c, s, -s, c, cx - c * cx + s * cy, cy - s * cx - c * cy)
        elif nome == "matrix":
            n = tuple(a)
        else:
            raise ValueError("transformação não prevista: " + nome)
        m = _fos_mult(m, n)
    return m


def _fos_mult(m, n):
    return (m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
            m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5])


def fos_deforma(svg, f):
    """O mesmo desenho com cada ponto passado por f(x, y) (coordenadas do quadro). Mantém os grupos e os ids."""
    def forma(e):
        g = lambda n, p=0.0: float(e.get(n, p))  # noqa: E731
        if e.tag == "path":
            return e.get("d")
        if e.tag in ("circle", "ellipse"):
            rx, ry = (g("r"), g("r")) if e.tag == "circle" else (g("rx"), g("ry"))
            cx, cy, k = g("cx"), g("cy"), .5523
            return (f"M{cx + rx},{cy} C{cx + rx},{cy + ry * k} {cx + rx * k},{cy + ry} {cx},{cy + ry} C{cx - rx * k},{cy + ry} {cx - rx},{cy + ry * k} {cx - rx},{cy} "
                    f"C{cx - rx},{cy - ry * k} {cx - rx * k},{cy - ry} {cx},{cy - ry} C{cx + rx * k},{cy - ry} {cx + rx},{cy - ry * k} {cx + rx},{cy}Z")
        if e.tag == "rect":
            x, y, w, h = g("x"), g("y"), g("width"), g("height")
            r = min(g("rx"), w / 2, h / 2)
            return (f"M{x + r},{y} L{x + w - r},{y} Q{x + w},{y} {x + w},{y + r} L{x + w},{y + h - r} Q{x + w},{y + h} {x + w - r},{y + h} "
                    f"L{x + r},{y + h} Q{x},{y + h} {x},{y + h - r} L{x},{y + r} Q{x},{y} {x + r},{y}Z")
        if e.tag == "line":
            return f'M{g("x1")},{g("y1")} L{g("x2")},{g("y2")}'
        if e.tag in ("polygon", "polyline"):
            n = re.findall(r"-?[\d.]+", e.get("points"))
            return "M" + " L".join(",".join(n[j:j + 2]) for j in range(0, len(n), 2)) + ("Z" if e.tag == "polygon" else "")
        raise ValueError("forma não prevista: " + e.tag)

    def anda(e, m):
        m = _fos_mult(m, _fos_matriz(e.attrib.pop("transform", "")))
        pt = lambda x, y: f(m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])  # noqa: E731
        if e.tag == "g":
            for filho in list(e):
                anda(filho, m)
        elif e.tag == "text":
            x, y = float(e.get("x", 0)), float(e.get("y", 0))
            X, Y = pt(x, y)
            e.set("transform", f"translate({X - x:.1f},{Y - y:.1f})")
        else:
            d = _fos_caminho(forma(e), pt)
            for n in ("x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "x1", "x2", "y1", "y2", "points"):
                e.attrib.pop(n, None)
            e.tag = "path"
            e.set("d", d)
            if e.get("stroke-width"):
                e.set("stroke-width", f'{float(e.get("stroke-width")) * math.sqrt(abs(m[0] * m[3] - m[1] * m[2])):.2f}')
    raiz = _fos_et.fromstring(f"<g>{svg}</g>")
    anda(raiz, (1, 0, 0, 1, 0, 0))
    return "".join(_fos_et.tostring(e, encoding="unicode") for e in raiz)


def _fos_perspectiva(plano, xc, pe, s):
    """f(x, y) do enquadramento, para um boneco de pé em (xc, pe) na escala s."""
    h = 548 * s
    larg, alt = {"malas": (lambda t: 1.1 - .1 * t, lambda t: 1.06 * t - .06 * t * t),
                 "contra": (lambda t: 1.42 - .62 * t, lambda t: 1.32 * t - .32 * t * t),
                 "plongee": (lambda t: .5 + .85 * t, lambda t: .34 * t + .5 * t * t),
                 "forcada": (lambda t: .52 + .5 * t, lambda t: .5 * t + .36 * t * t)}[plano]
    def f(x, y):
        t = max(-.2, min(1.5, (pe - y) / h))
        return xc + (x - xc) * larg(t), pe - h * alt(t)
    return f


def _fos_escurece(svg, k=.58):
    """O mesmo desenho na penumbra (para quem está de costas, perto da câmera)."""
    def cor(m):
        c = m.group(1)
        c = "".join(a * 2 for a in c) if len(c) == 3 else c
        return "#" + "".join(f"{int(int(c[j:j + 2], 16) * k):02x}" for j in (0, 2, 4))
    return re.sub(r"#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b", cor, svg)


# ---------- perspectiva forçada de anime: mão enorme vindo para a câmera ----------
def fos_mao(tipo, texto=""):
    """Mão gigante vista de frente, centro em 0,0, mais ou menos 260 px."""
    palma = _p("M-104,-58 C-118,20 -98,98 -40,112 L52,112 C104,96 118,18 100,-58 C60,-96 -66,-96 -104,-58Z", fill=HAND, sw=9)
    nos = "".join(_p(f"M{x - 27},-64 C{x - 30},-112 {x + 30},-112 {x + 27},-64 L{x + 25},8 C{x + 20},30 {x - 20},30 {x - 25},8Z", fill=HAND, sw=8) for x in (-76, -25, 26, 77))
    polegar = _p("M-112,28 C-70,4 20,16 46,44 C60,72 30,88 4,78 C-40,66 -84,84 -108,68Z", fill=HAND, sw=8)
    if tipo == "dedo":
        dobrados = "".join(_p(f"M{x - 25},-30 C{x - 28},-74 {x + 28},-74 {x + 25},-30 L{x + 23},28 C{x + 18},48 {x - 18},48 {x - 23},28Z", fill=HAND, sw=8) for x in (4, 50, 92))
        ponta = _p("M-146,-34 C-150,-104 -24,-108 -22,-34 C-20,44 -142,48 -146,-34Z", fill=HAND, sw=10) + _p("M-116,-58 C-106,-82 -66,-82 -54,-58", sw=6) + _p("M-112,-2 C-96,10 -72,10 -58,-2", sw=5)
        return palma + dobrados + polegar + ponta
    if tipo == "carimbo":
        base = _p("M-176,36 L176,20 L190,150 L-166,172Z", fill="#C0392B", sw=10) + _p("M-148,60 L150,46 L160,130 L-140,148Z", sw=6).replace(INK, "#F6C9BE")
        letras = f'<g transform="rotate(-3)">{txt(6, 118, texto or "NÃO", min(76, round(290 / max(3, len(texto or "NÃO")) / .42)), "#FBF8EF")}</g>'
        cabo = _p("M-44,-40 L48,-44 L64,40 L-56,44Z", fill="#8A5A34", sw=8)
        return cabo + '<g transform="translate(0,-40) scale(.86)">' + palma + nos + polegar + "</g>" + base + letras
    if tipo == "microfone":
        bola = ('<circle cx="-6" cy="-120" r="96" fill="#555a63" stroke="' + INK + '" stroke-width="10"/>'
                + "".join(_p(f"M{-88 + k * 34},-176 L{-62 + k * 34},-66", sw=4) + _p(f"M-94,{-164 + k * 34} L82,{-176 + k * 34}", sw=4) for k in range(5)))
        return _p("M-46,-60 L34,-60 L26,170 L-34,170Z", fill="#2a2a32", sw=9) + bola + _p("M-70,-44 L58,-44 L54,-16 L-66,-16Z", fill="#8d8780", sw=7) + '<g transform="translate(0,62) scale(.8)">' + palma + nos + polegar + "</g>"
    return palma + nos + polegar


def fos_linhas(cx, cy, r0=300, cor="#FBF8EF", n=34):
    """Linhas de velocidade: cunhas que vêm das beiradas e apontam para (cx, cy)."""
    s = ""
    for k in range(n):
        a, larg = 2 * math.pi * k / n + (.05 if k % 3 else -.04), (.016, .03, .022)[k % 3]
        r = r0 * (1 + (k * 37 % 10) / 22)
        q = [(cx + R0 * math.cos(a + b), cy + R0 * math.sin(a + b)) for R0, b in ((r, 0), (1700, larg), (1700, -larg))]
        s += f'<path d="M{q[0][0]:.0f},{q[0][1]:.0f} L{q[1][0]:.0f},{q[1][1]:.0f} L{q[2][0]:.0f},{q[2][1]:.0f}Z" fill="{cor}"/>'
    return s


def fos_braco_forcado(pid, ombro, mao, tipo, escala, texto=""):
    """Braço que engrossa do ombro até a mão gigante. O grupo cresce a partir do ombro."""
    (x0, y0), (x1, y1) = ombro, mao
    a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
    u, v = math.cos(a), math.sin(a)
    curva = lambda k, w0, w1: (f"M{x0 + u * w0 * k:.0f},{y0 + v * w0 * k:.0f} Q{(x0 + x1) / 2 + u * (w0 + w1) * .42 * k:.0f},{(y0 + y1) / 2 + v * (w0 + w1) * .42 * k + 26:.0f} {x1 + u * w1 * k:.0f},{y1 + v * w1 * k:.0f}")  # noqa: E731
    volta = curva(-1, 7, 46 * escala)
    m = re.match(r"M([^ ]+) Q([^ ]+) ([^ ]+)", volta)
    braco = f'<path d="{curva(1, 7, 46 * escala)} L{m[3]} Q{m[2]} {m[1]}Z" fill="{INK}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    return f'<g id="{pid}">{braco}<g transform="translate({x1:.0f},{y1:.0f}) scale({escala:.2f})">{fos_mao(tipo, texto)}</g></g>'


# ---------- vida ----------
def fos_vida(pid, expressao, d, origem=None, fase=0.0):
    """Respira, pisca e balança a cabeça; o cabelo vai atrás com um pequeno atraso. Termina no repouso."""
    pe = origem or ("0 0", "0 -300")
    js = osc(f"#{pid}-b", "scaleY: 1.018", d, 1.5, 0, f'svgOrigin: "{pe[0]}"') + osc(f"#{pid}-head", "y: -5", d, 1.1, .05)
    js += osc(f"#{pid}-head .fos-cab", "rotation: 1.6, x: 2", d, 1.1, .17, f'svgOrigin: "{pe[1]}"')
    if expressao != "apaixonada":
        t = .42 + fase
        while t < d - .18:
            js += blink(pid, round(t, 2))
            t += 1.55 + fase
    if expressao in ("alegre", "surpresa") and d > .6 and not origem:
        js += jump(pid, .05, 40 if expressao == "surpresa" else 24)
    return js


def fos_reage(pid, t):
    """Troca do rosto de antes para o da expressão, em t."""
    t = round(max(.03, t), 3)
    return (f'    tl.fromTo("#{pid}-f0", {{ opacity: 1 }}, {{ opacity: 1, duration: .01 }}, 0); tl.fromTo("#{pid}-f1", {{ opacity: 0 }}, {{ opacity: 0, duration: .01 }}, 0);\n'
            f'    tl.set("#{pid}-f0", {{ opacity: 0 }}, {t}); tl.set("#{pid}-f1", {{ opacity: 1 }}, {t});\n')


def fos_gesto(pid, lado, levanta, t, fim=0, prep=.16, inicio=None):
    """Gesto forte que termina em t: sobe devagar (speed ramp), prepara e desce seco; depois segura."""
    sel, org = f"#{pid}-a{lado}", 'svgOrigin: "0 0"'
    js = f'    tl.set("{sel}", {{ rotation: {levanta if t < .34 else (inicio or 0)}, {org} }}, 0);\n'
    if t >= .34:
        js += f'    tl.to("{sel}", {{ rotation: {levanta}, duration: {t - prep - .08 - .03:.3f}, ease: "power1.inOut", {org} }}, .03);\n'
        js += f'    tl.to("{sel}", {{ rotation: {levanta * 1.1:.1f}, duration: {prep:.3f}, ease: "sine.out", {org} }}, {t - prep - .08:.3f});\n'
    q = min(.08, max(.03, t - .03))
    return js + f'    tl.to("{sel}", {{ rotation: {fim}, duration: {q:.3f}, ease: "power4.in", {org} }}, {t - q:.3f});\n'


# ---------- olhar de diretor: close nos olhos e quadros fora do comum ----------
def fos_olhar_js(pid, expressao, d, t):
    """A emoção acontece no olho: a pupila, as pálpebras e a lágrima reagem em t (o momento da palavra)."""
    iris, cima, baixo = (f"#{pid}-{n}1, #{pid}-{n}2" for n in ("ir", "pa", "pb"))
    t = max(.1, min(t, d * .6))
    vai = lambda sel, de, para, quando, dur, ease="power2.out": tw(sel, f"{{ {de} }}", f'{{ {para}, duration: {max(.04, dur):.3f}, ease: "{ease}" }}', round(quando, 3))  # noqa: E731
    js = ""
    if expressao == "surpresa":  # arregala e treme
        js += vai(cima, "y: 9", "y: -3", t - .06, .1, "power4.out") + vai(baixo, "y: -3", "y: 3", t - .06, .1, "power4.out")
        js += "".join(f'    tl.set("{iris}", {{ x: {(-.7, .7)[k % 2]} }}, {t + .12 + k * .067:.3f});\n' for k in range(int(max(0, d - t - .2) / .067)))
    elif expressao == "preocupada":  # procura uma saída para os dois lados
        q, k = .06, 0
        js += f'    tl.set("{iris}", {{ x: -7 }}, 0);\n'
        while q + .34 < d:
            q, k = q + .34, k + 1
            js += f'    tl.to("{iris}", {{ x: {7 if k % 2 else -6}, duration: .09, ease: "power3.inOut" }}, {q:.3f});\n'
    elif expressao == "triste":  # ergue os olhos e a lágrima cai
        js += vai(iris, "y: 5", "y: -3", .05, d * .5, "sine.inOut") + vai(cima, "y: 5", "y: 0", .05, d * .5, "sine.inOut")
        js += vai(f"#{pid}-la", "y: -6, scaleY: .5, transformOrigin: '50% 0%'", "y: 0, scaleY: 1, transformOrigin: '50% 0%'", 0, t, "sine.out")
        js += f'    tl.to("#{pid}-la", {{ y: 64, duration: {max(.1, d - t):.3f}, ease: "power1.in" }}, {t:.3f});\n'
    elif expressao in ("dura", "vilao"):  # vira o olho para a câmera e aperta
        js += vai(iris, "x: -8", "x: 0", t - .08, .12, "power3.inOut") + vai(cima, "y: -7", "y: 2", t, .22) + vai(baixo, "y: 4", "y: -1", t, .22)
    elif expressao == "alegre":  # o olho sorri
        js += vai(baixo, "y: 5", "y: 0", t - .05, .2) + vai(cima, "y: 4", "y: -2", t - .05, .2)
    elif expressao == "neutra":
        js += vai(iris, "x: -8", "x: 0", t - .08, .14, "power3.inOut")
    return js


def fos_porta_malas():
    """De dentro do porta-malas: a tampa aberta em cima, a borda do carro embaixo. Cobre o quadro até as beiradas."""
    fora = "M-60,-60 L780,-60 L780,1340 L-60,1340Z"
    s = f'<path d="{fora} M40,330 C200,296 520,296 680,330 L640,1120 C520,1152 200,1152 80,1120Z" fill="#8E2A22" fill-rule="evenodd"/>'
    s += f'<path d="M-10,-60 L730,-60 L690,296 C520,262 200,262 30,296Z" fill="#241d22" stroke="{INK}" stroke-width="8"/>'
    s += _p("M40,330 C200,296 520,296 680,330 L640,1120 C520,1152 200,1152 80,1120Z", sw=12)
    s += _p("M62,352 L100,1102 M658,352 L620,1102", sw=5) + _p("M20,330 L-30,620 M700,330 L750,620", sw=14)
    s += _p("M316,1136 L404,1136 L396,1180 L324,1180Z", fill="#8d95a3", sw=6) + _p("M346,1150 L374,1150 L374,1180 L346,1180Z", fill=INK, sw=3)
    return s + _p("M-60,1200 C200,1232 520,1232 780,1200 L780,1340 L-60,1340Z", fill="#241d22", sw=8)


def fos_pernas_duelo():
    """Duas pernas enormes em primeiro plano, sem dono: quem importa aparece no meio delas."""
    perna = lambda f: _p(f"M{f(96)},-60 L{f(372)},-60 L{f(356)},70 C{f(296)},400 {f(214)},760 {f(184)},1150 L{f(6)},1150 C{f(20)},760 {f(70)},330 {f(96)},-60Z", fill="#34405c", sw=9)  # noqa: E731
    bota = lambda f: _p(f"M{f(-8)},1112 L{f(196)},1112 L{f(200)},1190 C{f(236)},1198 {f(256)},1222 {f(254)},1256 L{f(-34)},1256 C{f(-30)},1220 {f(-14)},1190 {f(-8)},1112Z", fill="#5A3622", sw=9) + _p(f"M{f(-30)},1232 L{f(250)},1232", sw=5)  # noqa: E731
    lados = (lambda v: v, lambda v: 720 - v)
    return "".join(perna(f) + bota(f) + _p(f"M{f(216)},60 C{f(180)},420 {f(116)},760 {f(96)},1100", sw=4) for f in lados)


# ---------- câmera ----------
def fos_tremida(sid, t, a=18):
    """Impacto: pico nos 2 primeiros quadros, parado em 0,2 s. Mexe só o desenho, nunca o texto."""
    q, sel = 1 / 30, f"#{sid}-cam"
    passos_ = ((-a, a * .6), (a * .85, -a * .5), (-a * .5, a * .3), (a * .25, -a * .15), (0, 0))
    return "".join(f'    tl.set("{sel}", {{ x: {x:.1f}, y: {y:.1f} }}, {t + k * q:.3f});\n' for k, (x, y) in enumerate(passos_))


def fos_cobre(z, fx, fy, x, y, largura=None, altura=None):
    """(x, y) do cenário limitado para nunca aparecer a beirada, com escala z em volta de (fx, fy)."""
    L, A = largura or W, altura or H
    return (min(fx * (z - 1), max(-(L - fx) * (z - 1), x)), min(fy * (z - 1), max(-(A - fy) * (z - 1), y)))


class FosCamera:
    """Câmera de uma cena. Cada movimento vale para as 4 camadas, com a profundidade de cada uma."""

    def __init__(self, i, foco, base=1.0):
        self.i, self.foco, self.js, self.quadros = i, foco, "", []

    def _valores(self, z, x, y, camada, prof=None):
        p = FOS_CAMADAS[camada] if prof is None else prof
        zc, xc, yc = 1 + (z - 1) * p, x * p, y * p
        if camada == "fx":
            zc = max(1.0, zc)
            xc, yc = fos_cobre(zc, *self.foco, xc, yc)
            self.quadros.append([_fos_nr(zc), *map(_fos_nr, self.foco), _fos_nr(xc), _fos_nr(yc)])
        return f'scale: {zc:.4f}, x: {xc:.1f}, y: {yc:.1f}, svgOrigin: "{self.foco[0]:.0f} {self.foco[1]:.0f}"'

    def poe(self, z=1.0, x=0, y=0, fundo=None):
        for c in FOS_CAMADAS:
            v = self._valores(fundo if c == "fx" and fundo else z, x, y, c, 1 if c == "fx" and fundo else None)
            self.js += f'    tl.set("#{c}{self.i}", {{ {v} }}, 0);\n'
        return self

    def vai(self, t, d, z=1.0, x=0, y=0, ease="sine.inOut", fundo=None, atores=None):
        for c in FOS_CAMADAS:
            z_ = fundo if c == "fx" and fundo else atores if c in ("ax", "px") and atores else z
            v = self._valores(z_, x, y, c, 1 if c == "fx" and fundo else None)
            self.js += f'    tl.to("#{c}{self.i}", {{ {v}, duration: {max(.02, d):.3f}, ease: "{ease}" }}, {t:.3f});\n'
        return self


def fos_camera(i, sid, nome, d, t, foco, variante=0, forca=1.0):
    """JS da câmera. t = momento do impacto (na cena); foco = ponto que interessa. Devolve (js, quadros do cenário)."""
    fx, fy = foco
    c = FosCamera(i, (round(fx), round(fy)))
    t = max(.12, min(t, d - .2)) if d > .4 else .1
    z1 = lambda z: 1 + (z - 1) * forca  # noqa: E731 - força menor quando a ação precisa ficar inteira no quadro
    if nome == "crash":
        puxa = min(.16, t - .03)
        c.poe(1.0).vai(0, max(.03, t - puxa), 1.03, ease="none")
        x, y = (360 - fx) * .9 * forca, (600 - fy) * .9 * forca
        c.vai(t - puxa, puxa, z1(1.95), x, y, "power4.in").vai(t, max(.1, d - t), z1(2.02), x, y, "none")
        c.js += fos_tremida(sid, t, 14)
    elif nome == "contra":
        c.poe(1.0, 0, 60).vai(0, min(d * .75, 1.3), 1.14, 0, -10, "power2.out").vai(min(d * .75, 1.3), max(.1, d - min(d * .75, 1.3)), 1.17, 0, -10, "none")
    elif nome == "dolly":
        c.poe(1.0, fundo=1.55).vai(min(.15, d * .1), d * .72, 1.06, ease="sine.inOut", fundo=1.0)
    elif nome == "orbita":
        c.poe(1.12, 46).vai(0, d, 1.12, -46, ease="sine.inOut")
        c.js += (f'    tl.fromTo("#gx{i}", {{ scaleX: .84, skewY: -5, svgOrigin: "{fx:.0f} {fy:.0f}" }}, {{ scaleX: 1, skewY: 0, duration: {d / 2:.3f}, ease: "sine.out", svgOrigin: "{fx:.0f} {fy:.0f}" }}, 0);\n'
                 f'    tl.to("#gx{i}", {{ scaleX: .84, skewY: 5, duration: {d / 2:.3f}, ease: "sine.in", svgOrigin: "{fx:.0f} {fy:.0f}" }}, {d / 2:.3f});\n'
                 f'    tl.fromTo("#gs{i}", {{ x: -60, scaleX: .8, transformOrigin: "50% 50%" }}, {{ x: 60, scaleX: .8, duration: {d:.3f}, ease: "sine.inOut", transformOrigin: "50% 50%" }}, 0);\n')
    elif nome == "rampa":
        seco = min(.12, t - .02)
        c.poe(1.0).vai(0, max(.03, t - seco), z1(1.1), (360 - fx) * .15, 0, "sine.out")
        c.vai(t - seco, seco, z1(1.42), (360 - fx) * .55 * forca, (600 - fy) * .4 * forca, "power4.in").vai(t, max(.1, d - t), z1(1.36), (360 - fx) * .55 * forca, (600 - fy) * .4 * forca, "power1.out")
        c.js += fos_tremida(sid, t, 12)
    elif nome == "leve":
        v = variante % 4
        if v == 0:
            c.poe(1.0).vai(0, d, 1.08, ease="none")
        elif v == 1:
            c.poe(1.09).vai(0, d, 1.0, ease="none")
        else:
            x = 26 if v == 2 else -26
            c.poe(1.09, x).vai(0, d, 1.09, -x, ease="none")
    return c.js, c.quadros


def _fos_sombra_chao(x, y, larg, op=.32):
    return f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{larg:.0f}" ry="{larg * .17:.0f}" fill="#1b1424" opacity="{op}"/>'


# ---------- ações: o personagem usa o objeto ----------
def _fos_acao(i, sid, acao, atores, d, t, kw, ator_, texto=""):
    """(camadas, js, foco, pids com vida). atores: specs; atores[0] faz a ação."""
    L = {"fx": "", "mx": "", "ax": "", "px": ""}
    p, js, vida = f"p{i}" if len(atores) == 1 else f"p{i}a", "", []
    q = f"p{i}b"
    if acao == "carimbar":
        x = 300 if len(atores) == 1 else 250
        L["ax"] += ator_(atores[0], p, x, 1010, 1.15, "frente", arm_r=(-6, "stamp"), arm_l=(16, None), arms_front=True, legs=False)
        mesa_ = _p("M-60,902 L780,902 L780,956 L-60,956Z", fill="#8A5A34", sw=7) + _p("M-30,956 L750,956 L750,1340 L-30,1340Z", fill="#6B4527", sw=7) + _p("M60,1010 L330,1010 L330,1190 L60,1190Z M400,1010 L670,1010 L670,1190 L400,1190Z", sw=5)
        xp = x + 1.15 * 64
        papel = _p(f"M{xp - 96:.0f},898 L{xp + 92:.0f},898 L{xp + 116:.0f},936 L{xp - 122:.0f},936Z", fill="#FBF8EF", sw=5)
        marca = f'<g id="ma{i}">' + _p(f"M{xp - 60:.0f},906 L{xp + 58:.0f},906 L{xp + 68:.0f},928 L{xp - 72:.0f},928Z", fill="#E05A4A", sw=4) + "</g>"
        L["ax"] += mesa_ + papel + marca
        js += tw(f"#ma{i}", "{ opacity: 0 }", "{ opacity: 1, duration: .03 }", t) + fos_gesto(p, "r", -118, t)
        vida, foco = [(p, atores[0][1])], (x, 1010 - 1.15 * 420)
        if len(atores) > 1:
            L["mx"] += ator_(atores[1], q, 590, 1010, .82, "tres_quartos", flip=True)
            vida.append((q, atores[1][1]))
    elif acao == "porta":
        vao = _p("M452,330 L690,330 L690,1010 L452,1010Z", fill="#14121b", sw=9) + _p("M430,306 L712,306 L712,1010 L690,1010 L690,330 L452,330 L452,1010 L430,1010Z", fill="#6B4527", sw=6)
        folha = (f'<g id="po{i}">' + _p("M456,334 L686,334 L686,1006 L456,1006Z", fill="#A8433D", sw=7) + _p("M486,372 L656,372 L656,620 L486,620Z M486,668 L656,668 L656,960 L486,960Z", sw=5)
                 + f'<circle cx="480" cy="690" r="13" fill="#F2C94C" stroke="{INK}" stroke-width="5"/></g>')
        dentro = ""
        if len(atores) > 1:
            dentro = ator_(atores[1], q, 572, 1000, .74, "frente")
            vida.append((q, atores[1][1]))
        poeira = f'<g id="pe{i}">' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#EDE6D6" stroke="{INK}" stroke-width="4"/>' for x, y, r in ((440, 985, 22), (412, 1000, 14), (704, 988, 20), (430, 330, 16))) + "</g>"
        L["mx"] += vao + dentro + folha + poeira
        L["ax"] += ator_(atores[0], p, 215, 1060, 1.0, "tres_quartos", arm_r=(-82, None))
        js += (tw(f"#po{i}", '{ scaleX: .12, svgOrigin: "686 670" }', '{ scaleX: 1, duration: .12, ease: "power4.in", svgOrigin: "686 670" }', round(max(.03, t - .12), 3))
               + tw(f"#pe{i}", "{ opacity: 0, scale: .4, transformOrigin: '50% 50%' }", "{ opacity: 1, scale: 1, duration: .14, transformOrigin: '50% 50%' }", t) + fos_gesto(p, "r", 46, t))
        vida.append((p, atores[0][1]))
        foco = (215, 1060 - 430)
    elif acao == "rasgar":
        L["ax"] += ator_(atores[0], p, 360, 1080, 1.16, "frente", arm_l=(-4, None), arm_r=(4, None), arms_front=True)
        mao = lambda x, y: f'<circle cx="{x}" cy="{y}" r="22" fill="{HAND}" stroke="{INK}" stroke-width="5"/>'  # noqa: E731
        L["ax"] += f'<g transform="translate(360,850) scale(.92)">{fos_metades(f"rg{i}", fos_contrato_obj, (-104, -140, 208, 280))}</g>' + mao(268, 880) + mao(452, 880)
        js += fos_metades_js(f"rg{i}", t, 320)
        vida, foco = [(p, atores[0][1])], (360, 1080 - 1.16 * 420)
    elif acao == "expulsar":
        L["ax"] += ator_(atores[0], p, 205, 1070, 1.06, "tres_quartos", arm_r=(-86, None))
        js += fos_gesto(p, "r", 60, t)
        vida.append((p, atores[0][1]))
        if len(atores) > 1:
            L["ax"] += f'<g id="sa{i}">' + ator_(atores[1], q, 556, 1040, .84, "tres_quartos") + "</g>"
            js += f'    tl.to("#sa{i}", {{ x: 70, duration: {max(.1, d - t):.3f}, ease: "power1.in" }}, {t:.3f});\n' + walk(q, d, round(t, 2))
        foco = (205, 1070 - 1.06 * 420)
    elif acao == "amassar":
        L["ax"] += ator_(atores[0], p, 250, 1070, 1.06, "tres_quartos", arm_r=(-64, None))
        cesto = _p("M520,880 L680,880 L660,1060 L540,1060Z", fill="#8d95a3", sw=7) + _p("M552,900 L562,1040 M600,900 L600,1040 M648,900 L638,1040", sw=4)
        bola = f'<g transform="translate(600,846)"><g id="bo{i}">' + _p("M-44,-8 L-26,-42 L10,-48 L42,-24 L46,12 L20,42 L-18,44 L-46,20Z", fill="#FBF8EF", sw=6) + _p("M-26,-42 L-6,-8 L42,-24 M-6,-8 L-18,44 M-6,-8 L46,12", sw=4) + "</g></g>"
        L["mx"] += bola + cesto
        js += (f'    tl.set("#bo{i}", {{ x: -232, y: -70, scale: 1.2 }}, 0);\n' + (f'    tl.to("#bo{i}", {{ scale: .9, duration: {max(.04, t - .06):.3f}, ease: "power1.in" }}, .03);\n' if t > .2 else "")
               + f'    tl.to("#bo{i}", {{ x: 0, duration: .34, ease: "none" }}, {t:.3f}); tl.to("#bo{i}", {{ y: -240, duration: .17, ease: "power2.out" }}, {t:.3f}); tl.to("#bo{i}", {{ y: 0, scale: 1, duration: .17, ease: "power2.in" }}, {t + .17:.3f});\n'
               + fos_gesto(p, "r", 40, t))
        vida, foco = [(p, atores[0][1])], (250, 1070 - 1.06 * 420)
    elif acao == "costas":
        L["ax"] += _fos_sombra_chao(360, 1010, 130) + f'<g id="vc{i}">' + ator_(atores[0], p, 360, 1010, .92, "frente", costas=True) + "</g>"
        js += (tw(f"#vc{i}", '{ scale: 1.28, svgOrigin: "360 905" }', f'{{ scale: .9, duration: {d:.3f}, ease: "none", svgOrigin: "360 905" }}', 0) + walk(p, d))
        foco = (360, 620)
    elif acao == "cantar":
        L["ax"] += ator_(atores[0], p, 360, 1080, 1.14, "frente", arm_r=(-170, "mic"), arm_l=(60, None), arms_front=True)
        L["mx"] += "".join(f'<g transform="translate({x},{y}) scale({s})"><g id="no{i}{k}">{notas(f"nt{i}{k}", 0, 0)}</g></g>' for k, (x, y, s) in enumerate(((70, 640, .8), (560, 560, .95), (580, 820, .7))))
        js += "".join(osc(f"#no{i}{k}", "y: -34, rotation: 10", d, .7 + .2 * k, .05) for k in range(3)) + osc(f"#{p}-al", "rotation: 16", d, .8, .1)
        vida, foco = [(p, atores[0][1])], (360, 1080 - 1.14 * 420)
    else:  # comemorar
        L["ax"] += ator_(atores[0], p, 360, 1080, 1.08, "frente", arm_l=(138, None), arm_r=(-138, None))
        cores = ("#F2C94C", "#E85D75", "#2FA39A", "#FF8A3D", "#FBF8EF")
        L["px"] += "".join(f'<g transform="translate({(k * 97) % 700 + 10},{(k * 211) % 1150 + 40}) rotate({k * 41 % 180})"><g class="cf{i}"><rect x="-11" y="-6" width="22" height="12" fill="{cores[k % 5]}" stroke="{INK}" stroke-width="2.5"/></g></g>' for k in range(26))
        js += f'    tl.fromTo(".cf{i}", {{ y: -60 }}, {{ y: 60, duration: {d:.3f}, ease: "none" }}, 0);\n' + passos(p, d, 34) + osc(f"#{p}-al", "rotation: 14", d, .34) + osc(f"#{p}-ar", "rotation: -14", d, .34)
        vida, foco = [(p, atores[0][1])], (360, 1080 - 1.08 * 420)
    return L, js, foco, vida


FOS_ACAO_IMPACTO = ("carimbar", "porta")  # estas tremem a tela no contato


# ---------- carimbo de texto ----------
def _fos_bate_texto(i, sid, t, treme=True):
    """O carimbo encosta exatamente em t. Na primeira palavra da cena ele já está na tela."""
    js = ""
    if t >= .07:
        q = min(.17, t - .03)
        js = tw(f"#st{i}", "{ opacity: 0, scale: 2.4, rotation: -6 }", '{ opacity: 1, scale: 1, rotation: -3, duration: %.3f, ease: "power4.in" }' % q, round(t - q, 3))
    else:
        js = f'    tl.set("#st{i}", {{ rotation: -3 }}, 0);\n'
    return js + (fos_tremida(sid, max(.034, t), 9) if treme else "")


# ---------- o molde ----------
def m_cine(i, apelido, fundo="parede_creme", atores=(), objeto=None, carimbo="", quando=None, nomes=(), gente=None, lado="esquerda",
           canto=None, poses=(), plano="medio", camera="leve", acao=None, impacto=None, antes=None, quebrado=False, problema=None,
           mao="punho", texto_mao="", de_costas=0, sombra=False, encaixe=False, menor=1.0):
    """Um corte com linguagem de cinema.

    atores: [(funcao, expressao)]; plano: um de FOS_PLANOS; camera: um de FOS_CAMERAS; acao: um de FOS_ACOES (atores[0] faz);
    impacto: segundo do vídeo em que a ação acontece; quando: segundo em que o carimbo de texto encosta; antes: expressão
    de atores[0] antes da palavra; quebrado: o objeto racha no impacto; problema: objeto que vira uma sombra enorme atrás
    (história sem pessoa má); mao: o que vem para a câmera na perspectiva forçada; encaixe: match cut com o corte anterior.
    """
    if FOS_FORMATO != "reels":  # os outros formatos continuam com o molde simples
        return m_cena(i, apelido, fundo, [a[:2] for a in atores], objeto, carimbo, quando, nomes, gente, False, lado, canto, poses)
    if plano not in FOS_PLANOS or camera not in FOS_CAMERAS or (acao and acao not in FOS_ACOES):
        raise ValueError(f"cena de cinema desconhecida: {plano}, {camera}, {acao}")
    sid, n, d = f"c{i}-{apelido}", len(atores), round(T[i + 1] - T[i], 2)
    ti = max(.034, (impacto if impacto is not None else quando if quando is not None else T[i]) - T[i])
    tc = max(0, (quando if quando is not None else T[i]) - T[i])
    poses = list(poses) + [{}] * n
    L = {"fx": "", "mx": "", "ax": "", "px": ""}
    js, vida, warp, foco, xs, gira = "", [], {}, (360, 600), (), False
    reage = antes if antes and n and antes != atores[0][1] and ti >= .4 else None

    def ator_(spec, pid, x, y, s, angulo, **kw):
        k = {**(dict(antes=reage) if reage and spec is atores[0] and "costas" not in kw else {}), **(dict(sombra=True) if sombra and spec[0] is fos_vilao else {}), **kw}
        return _m_ator(spec, pid, x, y, s, angulo, **k)

    def deformado(spec, pid, x, y, s, **kw):
        f = _fos_perspectiva(plano, x, y, s)
        warp[pid] = (f"{x:.0f} {y:.0f}", "%.0f %.0f" % f(x, y - 300 * s))
        vida.append((pid, spec[1]))
        return fos_deforma(ator_(spec, pid, x, y, s, "frente", **kw), f), f

    base_fundo, chao_js = _m_fundo(i, fundo), _m_fundo_js(i, fundo, d)
    if plano in ("contra", "malas"):
        base_fundo = f'<g transform="scale(1.28) translate(-78.75,0)">{base_fundo}</g>'
    elif plano == "plongee":
        base_fundo = f'<g transform="translate(-360,-1280) scale(2)">{base_fundo}</g>'
    L["fx"] += base_fundo
    if problema:
        L["fx"] += '<g opacity=".5">' + sil(fos_objeto(f"pb{i}", (problema,) if isinstance(problema, str) else problema, 360, 520, 640, 640), "#17121f").replace(INK, "#17121f") + "</g>"
        js += osc(f"#pb{i}", "scale: 1.07", d, 1.2, 0)

    p = f"p{i}"
    if acao:
        La, ja, foco, va = _fos_acao(i, sid, acao, atores, d, ti, {}, ator_, texto_mao)
        for c in L:
            L[c] += La[c]
        js, vida = js + ja, va
        xs = {"carimbar": (300, 590) if n == 1 else (250, 590), "porta": (215, 572), "expulsar": (205, 556), "amassar": (250,)}.get(acao, (360, 360))
    elif camera == "whip" and n == 2:  # dois cenários emendados; a câmera corre de um ator ao outro
        corte_ = lambda n, x, w, g: f'<clipPath id="wc{n}{i}"><rect x="{x}" y="-60" width="{w}" height="{H + 120}"/></clipPath><g clip-path="url(#wc{n}{i})">{g}</g>'  # noqa: E731
        L["fx"] = corte_("a", -60, W + 61, L["fx"]) + corte_("b", W, W + 60, f'<g transform="translate({2 * W},0) scale(-1,1)">{_m_fundo(f"{i}w", fundo)}</g>')
        L["ax"] += ator_(atores[0], p + "a", 360, 1080, 1.12, "tres_quartos") + ator_(atores[1], p + "b", 360 + W, 1080, 1.12, "tres_quartos", flip=True)
        L["px"] += f'<g id="rs{i}" opacity="0">' + "".join(f'<rect x="-80" y="{y}" width="{2 * W + 200}" height="{h}" fill="#FBF8EF" opacity=".55"/>' for y, h in ((150, 9), (330, 15), (470, 7), (700, 12), (860, 8), (1150, 14))) + "</g>"
        vida = [(p + "a", atores[0][1]), (p + "b", atores[1][1])]
        tv_ = max(.25, min(ti - .1, d - .45)) if d > .8 else d * .45
        js += "".join(f'    tl.to("#{c}{i}", {{ x: {-W}, duration: .2, ease: "power3.inOut" }}, {tv_:.3f});\n' for c in FOS_CAMADAS)
        js += f'    tl.set("#rs{i}", {{ opacity: 1 }}, {tv_ + .05:.3f}); tl.set("#rs{i}", {{ opacity: 0 }}, {tv_ + .17:.3f});\n'
        xs = (360, 360)
    elif plano == "ombro" and n == 2:
        k = de_costas % 2
        longe, perto_ = atores[1 - k], atores[k]
        pl, pp = p + "ab"[1 - k], p + "ab"[k]
        esq = lado == "esquerda"
        L["ax"] += ator_(longe, pl, 480 if esq else 240, 1040, .98, "tres_quartos", flip=esq)
        L["px"] += _fos_escurece(ator_(perto_, pp, 96 if esq else 624, 1760, 2.25, "frente", costas=True))
        vida, foco = [(pl, longe[1])], (480 if esq else 240, 1040 - .98 * 420)
        js += osc(f"#{pp}", "y: -5", d, 1.3)
        xs = (480 if esq else 240,) * 2
    elif plano == "forcada" and n:
        svg, f = deformado(atores[0], p, 400, 1120, 1.62, arms=False)
        ombro, mx_, my_ = f(400 - 48 * 1.62, 1120 - 282 * 1.62), 250, 870 if mao == "carimbo" else 800  # o texto do carimbo fica abaixo da legenda
        L["fx"] += f'<g opacity=".8">{fos_linhas(300, 660, 330)}</g>'
        L["ax"] += svg
        L["px"] += fos_braco_forcado(f"mg{i}", ombro, (mx_, my_), mao, 1.22, texto_mao)
        org = f'svgOrigin: "{ombro[0]:.0f} {ombro[1]:.0f}"'
        seco = min(.12, ti - .02)
        js += (f'    tl.set("#mg{i}", {{ scale: .28, {org} }}, 0);\n' + (f'    tl.to("#mg{i}", {{ scale: .22, duration: {ti - seco - .03:.3f}, ease: "sine.out", {org} }}, .03);\n' if ti - seco > .08 else "")
               + f'    tl.to("#mg{i}", {{ scale: 1.06, duration: {seco:.3f}, ease: "power4.in", {org} }}, {ti - seco:.3f}); tl.to("#mg{i}", {{ scale: 1, duration: .16, ease: "sine.out", {org} }}, {ti:.3f});\n'
               + fos_tremida(sid, ti, 18))
        foco, xs = (360, 640), (540,)
    elif plano in ("contra", "plongee") and n:
        x = 360 if n == 1 and not objeto else (250 if lado == "esquerda" else 470)
        pe, s = (1250, 1.52) if plano == "contra" else (960, 1.42)
        L["ax"] += (_fos_sombra_chao(x, pe, 150 if plano == "contra" else 105)) + deformado(atores[0], p, x, pe, s, **poses[0])[0]
        if objeto:
            xo = 720 - x
            L["mx"] += f'<g id="gx{i}">' + _fos_obj(i, objeto, xo, 620, 280, 330, quebrado) + "</g>"
            js += _fos_obj_js(i, objeto, d, ti, quebrado, sid)
        foco = (x, pe - (548 * s * .86 if plano == "contra" else 548 * s * .7))
        xs = (x,)
    elif plano == "extremo" and n:
        L["ax"] += ator_(atores[0], p, 360, 2790, 5.05, "frente")
        vida, foco = [(p, atores[0][1])], (360, 570)
        xs = (360,)
    elif plano in ("olhos", "olho") and n:  # os dois olhos enchem a tela, ou um olho só
        s = 6.1 if plano == "olhos" else 12.5
        cy = 620 if plano == "olhos" else 690  # longe do carimbo de texto
        dx = 0 if plano == "olhos" else (30 if i % 2 else -30) * s
        desenho = ator_(atores[0], p, 360 + dx, cy + 440 * s, s, "frente", olhar=True, arms=False, legs=False)
        giro = (4 if i % 2 else -4) if plano == "olhos" else 0
        L["ax"] += f'<g transform="rotate({giro} 360 {cy})"><g id="ol{i}">{desenho}</g></g>'
        js += tw(f"#ol{i}", '{ scale: 1, svgOrigin: "360 %d" }' % cy, f'{{ scale: 1.16, duration: {d:.3f}, ease: "sine.in", svgOrigin: "360 {cy}" }}', 0)
        js += fos_olhar_js(p, atores[0][1], d, ti) + (blink(p, round(d * .72, 2)) if d > 1.1 and atores[0][1] != "apaixonada" else "")
        foco, xs = (360, cy), (360,)
    elif plano == "canto" and n:  # meio rosto colado na beirada; o resto do quadro é vazio ou é o outro, lá no fundo
        esq, pa, s = lado == "esquerda", p if n == 1 else p + "a", 3.7
        L["px"] += f'<g id="ol{i}">' + ator_(atores[0], pa, 50 if esq else 670, 610 + 440 * s, s, "frente", olhar=True, arms=False, legs=False) + "</g>"
        js += fos_olhar_js(pa, atores[0][1], d, ti) + osc(f"#ol{i}", "y: -8", d, 1.4)
        xs = (170 if esq else 550, 530 if esq else 190)
        if n == 2:
            L["ax"] += _fos_sombra_chao(xs[1], 1040, 90) + ator_(atores[1], p + "b", xs[1], 1040, .62, "tres_quartos", flip=esq)
            vida = [(p + "b", atores[1][1])]
        foco = (xs[0], 610)
    elif plano == "malas" and n:
        pe, s = 1480, 1.72
        L["ax"] += deformado(atores[0], p, 360, pe, s)[0]
        L["px"] += fos_porta_malas()
        foco, xs = (360, 600), (360,)
    elif plano == "duelo" and n:
        L["mx"] += '<path d="M346,1046 L374,1046 L470,1330 L250,1330Z" fill="#1b1424" opacity=".3"/>'
        L["ax"] += ator_(atores[0], p, 360, 1050, .74, "frente")
        L["px"] += fos_pernas_duelo()
        vida, foco, xs = [(p, atores[0][1])], (360, 1050 - .74 * 420), (360,)
    elif plano == "aberto" and n:
        L["mx"] += f'<path d="M352,985 L372,985 L560,1290 L330,1290Z" fill="#1b1424" opacity=".28"/>'
        L["ax"] += ator_(atores[0], p, 360, 985, .46, "frente", **poses[0])
        vida, foco = [(p, atores[0][1])], (360, 800)
        xs = (360,)
    elif n == 2:
        for k, (fx_, vira) in enumerate(((.27, False), (.73, True))):
            L["ax"] += ator_(atores[k], p + "ab"[k], W * fx_, 1080, .9, "tres_quartos", flip=vira, **poses[k])
            vida.append((p + "ab"[k], atores[k][1]))
        if objeto:
            L["mx"] += f'<g id="gx{i}">' + _fos_obj(i, objeto, 360, 460, 170, 165, quebrado) + "</g>"
            js += _fos_obj_js(i, objeto, d, ti, quebrado, sid)
        xs, foco = (W * .27, W * .73), (W * .27, 700)
    elif n == 1 and (objeto or (gente and gente != "plateia")):
        esq = lado == "esquerda"
        xa, xo = (195, 512) if esq else (525, 208)
        if plano == "holandes":  # o quadro inclinado é mais fechado: tudo um pouco para o meio
            xa, xo = (235, 490) if esq else (485, 230)
        if objeto:
            L["mx"] += f'<g id="gx{i}">' + _fos_obj(i, objeto, xo, 640, *((270, 360) if plano == "holandes" else (360, 460)), quebrado) + "</g>"
            js += _fos_obj_js(i, objeto, d, ti, quebrado, sid)
        else:
            L["mx"] += FOS_GENTE[gente](f"g{i}", xo, 1080, .86, esq)
            js += osc(f"#g{i}-head", "y: -6", d, .8)
        L["ax"] += ator_(atores[0], p, xa, 1080, .96, "tres_quartos", flip=not esq, **poses[0])
        vida, foco, xs = [(p, atores[0][1])], (xa, 1080 - .96 * 420), (xa,)
    elif n == 1:
        s, pe = (1.62, 1425) if plano == "perto" else (1.08, 1095)
        L["ax"] += ator_(atores[0], p, 360, pe, s, "frente", **poses[0])
        vida, foco, xs = [(p, atores[0][1])], (360, pe - s * 420), (360,)
    else:
        if objeto and gente and gente != "plateia":
            L["mx"] += f'<g id="gx{i}">' + _fos_obj(i, objeto, 490, 640, 360, 460, quebrado) + "</g>" + FOS_GENTE[gente](f"g{i}", 180, 1080, .86, False)
            js += _fos_obj_js(i, objeto, d, ti, quebrado, sid) + osc(f"#g{i}-head", "y: -6", d, .8)
        elif objeto:
            L["mx"] += f'<g id="gs{i}">{_fos_sombra_chao(360, 962, 170)}</g><g id="gx{i}">' + _fos_obj(i, objeto, 360, 655, 530, 512, quebrado) + "</g>"
            js += _fos_obj_js(i, objeto, d, ti, quebrado, sid, encaixe or camera == "orbita")
            gira = True
            foco = (360, 655)
        elif gente and gente != "plateia":
            L["mx"] += FOS_GENTE[gente](f"g{i}", 360, 1080, 1.0, False)
            js += osc(f"#g{i}-head", "y: -6", d, .8)
    if camera == "orbita" and not gira:
        camera = "leve"
    if gente == "plateia":
        L["px"] += multidao(f"mu{i}")
        js += multidao_js(f"mu{i}", d)
    if fundo == "rua_chuva":
        L["px"] += fos_chuva(f"cv{i}", -60, -60, W + 70, H + 60)
        js += fos_chuva_js(f"cv{i}", d, 120)
    if canto and gente != "plateia" and not acao and plano in ("medio", "holandes"):
        L["px"] += fos_objeto(f"ca{i}", canto, 84, 1196, 124, 124)
    if camera == "whip":
        cj, quadros = "", []
    else:
        larga = acao in ("porta", "expulsar", "amassar", "rasgar")  # a porta, quem sai, o cesto e o papel têm de aparecer
        cj, quadros = fos_camera(i, sid, camera, d, ti, (400, 660) if larga else foco, 0 if plano in ("olhos", "olho", "duelo") else i, .3 if larga else 1.0)
    for k, (pid, e) in enumerate(vida):
        js += fos_vida(pid, e, d, warp.get(pid), .17 * k + .05 * (i % 4))
    if reage:
        js += fos_reage(p if n == 1 else p + "a", ti - .15)
    if acao in FOS_ACAO_IMPACTO and camera not in ("crash", "rampa"):
        js += fos_tremida(sid, ti, 20)
    corpo = "".join(f'<g id="{c}{i}">{L[c]}</g>' for c in FOS_CAMADAS)
    if plano == "holandes":
        corpo = f'<g transform="rotate({9 if i % 2 else -9} 360 640) translate(-115.2,-204.8) scale(1.32)">{corpo}</g>'
    over, jc = "", ""
    if carimbo:
        letras = max(1, len(_m_sem_tags(carimbo)))
        over = cst(f"st{i}", carimbo, TOP if menor == 1 else TOP - 30, round(min(130, (W - 120) / (.42 * letras)) * menor))
        livre = camera in ("crash", "rampa") or plano == "forcada" or acao in FOS_ACAO_IMPACTO
        jc = _fos_bate_texto(i, sid, tc, not livre)
    over += "".join(_m_nome(i, j, nm, x) for j, (nm, x) in enumerate(zip(nomes, xs)))
    marca = f"/* fos-cine {_fos_json.dumps(dict(plano=plano, camera=camera, acao=acao or '', quadros=quadros))} */\n"
    return sid, corpo, over, marca + "    " + chao_js + cj + js + jc


def _fos_obj(i, objeto, x, y, larg, alt, quebrado=False):
    if not quebrado:
        return fos_objeto(f"ob{i}", objeto, x, y, larg, alt)
    desenho, caixa, _ = FOS_OBJETOS[objeto[0]]
    e = min(larg / caixa[2], alt / caixa[3], 2.6) * .9
    return (f'<g transform="translate({x - (caixa[0] + caixa[2] / 2) * e:.0f},{y - (caixa[1] + caixa[3] / 2) * e:.0f}) scale({e:.3f})">'
            + fos_metades(f"ob{i}", lambda p: desenho(p, *objeto[1:]), caixa) + "</g>")


def _fos_obj_js(i, objeto, d, t, quebrado, sid, parado=False):
    if quebrado:
        return fos_metades_js(f"ob{i}", t, FOS_OBJETOS[objeto[0]][1][2]) + fos_tremida(sid, t, 16)
    return osc(f"#ob{i}", "y: -8", d, .9, .1) if parado else _fos_objeto_js(f"ob{i}", objeto, d)
