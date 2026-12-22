# Bonecos: corpo de palito, cabeça grande, pés em (0,0). Rosto entre y=-562 e y=-308, contorno em x=±84.
BASE = "M-58,-292 C-66,-240 -60,-200 -54,-160 L54,-160 C60,-200 66,-240 58,-292 C30,-306 -30,-306 -58,-292Z"


def calca(cor):
    return (_p("M-52,-172 L-46,-14 L-10,-14 L0,-120 L10,-14 L46,-14 L52,-172Z", fill=cor, sw=5)
            + _p("M-12,-12 L-12,0 L-62,0 C-62,-12 -48,-16 -40,-16Z M12,-12 L12,0 L62,0 C62,-12 48,-16 40,-16Z", fill=INK, sw=4))


def _pernas():
    return (_p("M-24,-165 L-28,-10 M24,-165 L28,-10", sw=12)
            + _p("M-18,-12 L-18,0 L-66,0 C-64,-12 -50,-16 -40,-16Z M18,-12 L18,0 L66,0 C64,-12 50,-16 40,-16Z", fill=INK, sw=4))


def _torso(kind, color):
    s = _p(BASE, fill=color, sw=5)
    if kind == "shirt":
        return s + _p("M-24,-300 L0,-268 L24,-300", fill=CREME, sw=4) + _p("M0,-262 L0,-166", sw=3)
    if kind in ("terno", "suit"):
        return s + _p("M-26,-301 L0,-226 L26,-301Z", fill=CREME, sw=4) + _p("M-7,-284 L7,-284 L10,-240 L0,-226 L-10,-240Z", fill=VERMELHO, sw=3)
    if kind == "camiseta":
        return s + _p("M-24,-299 Q0,-276 24,-299", sw=4)
    if kind == "moletom":
        return s + _p("M-34,-298 Q0,-258 34,-298", fill="#00000022", sw=4) + _p("M-34,-172 L-28,-206 L28,-206 L34,-172", sw=4)
    return s


def _hair(kind, color="#24201c"):
    if kind == "slick":  # lambido para trás, brilhando
        return _p("M-86,-440 C-102,-540 -56,-588 0,-588 C56,-588 102,-540 86,-440 C80,-486 66,-514 0,-520 C-66,-514 -80,-486 -86,-440Z", fill=color, sw=4.5) + _p("M-40,-572 C-52,-552 -56,-538 -58,-524 M0,-578 V-530 M40,-572 C52,-552 56,-538 58,-524", sw=3, cor="#51463E")
    if kind in ("curto", "short"):
        return _p("M-88,-440 C-104,-540 -50,-588 6,-584 C66,-586 104,-536 88,-440 C80,-480 66,-508 40,-520 C0,-504 -50,-504 -70,-512 C-80,-490 -84,-466 -88,-440Z", fill=color, sw=4.5)
    if kind == "topete":
        return _p("M-88,-446 C-100,-520 -80,-560 -40,-570 C-30,-620 60,-630 92,-576 C112,-540 98,-490 88,-446 C82,-480 74,-502 56,-516 C10,-500 -40,-506 -66,-518 C-80,-496 -86,-470 -88,-446Z", fill=color, sw=4.5)
    if kind == "longo":
        return _p("M-90,-300 C-124,-420 -112,-580 0,-586 C112,-580 124,-420 90,-300 C84,-300 74,-306 72,-312 C92,-420 72,-490 34,-522 C0,-500 -50,-494 -72,-500 C-88,-440 -86,-360 -72,-312 C-76,-304 -84,-300 -90,-300Z", fill=color, sw=4.5)
    if kind == "crespo":
        import_ = [(-92, -452, 34), (-88, -510, 40), (-50, -562, 42), (6, -582, 44), (58, -558, 42), (92, -506, 40), (94, -450, 34)]
        fundo = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{INK}" stroke-width="5"/>' for x, y, r in import_)
        return fundo + _p("M-84,-456 C-80,-520 -40,-548 4,-548 C50,-548 80,-520 84,-456 C60,-500 -50,-510 -84,-456Z", fill=color, sw=0.1)
    if kind == "coque":
        return circ(0, -606, 34, color, 5) + _hair("curto", color)
    return ""


NOMES_BOCA = ("flat", "grin", "o", "frown", "smile", "talk", "tristao", "cerrada", "deboche")


def _boca(tipo):
    if tipo == "grin":
        return _p("M-36,-352 Q0,-340 36,-352 Q28,-312 0,-312 Q-28,-312 -36,-352Z", fill="#7A2320", sw=5) + _p("M-31,-349 Q0,-338 31,-349 L27,-339 Q0,-330 -27,-339Z", fill=CREME, sw=2)
    if tipo == "o":
        return f'<ellipse cx="0" cy="-336" rx="14" ry="18" fill="#7A2320" stroke="{INK}" stroke-width="5"/>'
    if tipo == "talk":
        return f'<ellipse cx="0" cy="-338" rx="22" ry="13" fill="#7A2320" stroke="{INK}" stroke-width="5"/>'
    if tipo == "frown":
        return _p("M-26,-328 Q0,-350 26,-328", sw=5.5)
    if tipo == "smile":
        return _p("M-30,-346 Q0,-318 30,-346", sw=5.5)
    fortes = {"tristao": "M-26,-320 Q0,-350 26,-320", "cerrada": "M-24,-331 L24,-331", "deboche": "M-28,-326 C-12,-322 6,-330 24,-350 C27,-354 32,-354 34,-350"}
    return _p(fortes.get(tipo, "M-24,-338 Q0,-333 24,-338"), sw=5.5 if tipo not in fortes else 6.5)


def _olho(x, lid, look, fechado, iris=""):
    if fechado == "heart":
        return _p(f"M{x},-424 C{x - 40},-452 {x - 22},-482 {x},-462 C{x + 22},-482 {x + 40},-452 {x},-424Z", fill=VERMELHO, sw=4.5)
    if fechado:
        return _p(f"M{x - 17},-446 Q{x},-434 {x + 17},-446", sw=5)
    s = f'<ellipse cx="{x}" cy="-450" rx="21" ry="25" fill="#fff" stroke="{INK}" stroke-width="4.5"/>'
    s += f'<g id="{iris}"><circle cx="{x + look[0]}" cy="{-448 + look[1]}" r="9.5" fill="{INK}"/><circle cx="{x + look[0] + 3}" cy="{-452 + look[1]}" r="3" fill="#fff"/></g>'
    if lid > 0:  # pálpebra: pedaço de cima do olho na cor da pele
        y = -475 + 50 * min(.6, lid)
        dx = 21 * math.sqrt(max(0, 1 - ((y + 450) / 25) ** 2))
        s += _p(f"M{x - dx:.1f},{y:.1f} A21,25 0 0 1 {x + dx:.1f},{y:.1f}Z" if y < -450 else f"M{x - dx:.1f},{y:.1f} A21,25 0 1 1 {x + dx:.1f},{y:.1f}Z", fill=PELE, sw=4)
    return s


def _face(pid, brows="soft", mouth="flat", lid=0.3, look=(0, 3), cheeks=False, mustache=None, closed=False, nose=True):
    s = f'<g id="{pid}-eyes">' + _olho(-34, lid, look, closed, f"{pid}-ir1") + _olho(34, lid, look, closed, f"{pid}-ir2") + "</g>"
    sob = {"up": "M-56,-496 Q-36,-512 -16,-498 M16,-498 Q36,-512 56,-496", "worried": "M-58,-482 L-18,-500 M18,-500 L58,-482",
           "angry": "M-58,-502 L-18,-482 M18,-482 L58,-502", "vilao": "M-58,-502 Q-36,-494 -8,-466 M8,-466 Q36,-494 58,-502", "sleepy": "M-56,-486 L-16,-486 M16,-486 L56,-486"}
    s += "" if brows == "none" else _p(sob.get(brows, "M-56,-486 Q-36,-498 -16,-488 M16,-488 Q36,-498 56,-486"), sw=8)
    if cheeks:
        s += '<ellipse cx="-56" cy="-388" rx="15" ry="10" fill="#E8836F" opacity=".45"/><ellipse cx="56" cy="-388" rx="15" ry="10" fill="#E8836F" opacity=".45"/>'
    if nose:
        k = .8 if nose == "small" else 1
        s += _p(f"M{-6 * k},-424 C{-22 * k},-392 {-20 * k},-378 0,-378 C{20 * k},-378 {22 * k},-392 {6 * k},-424", fill=NARIZ, sw=4.5)
    s += f'<g id="{pid}-mouth">{_boca(mouth)}</g>'
    if mustache == "thick":
        s += _p("M0,-374 C-22,-382 -52,-372 -62,-336 C-44,-346 -20,-346 0,-352 C20,-346 44,-346 62,-336 C52,-372 22,-382 0,-374Z", fill="#1E1A17", sw=4)
    elif mustache:
        s += _p("M-30,-358 Q0,-372 30,-358", sw=7)
    return s


desenhos = _types.SimpleNamespace(face=_face, hair=_hair, torso=_torso, NOSE=NARIZ)


def _braco(lado, spec, cor, pid):
    """lado -1 (esquerda) ou 1; spec = (ângulo, item). Ângulo 0 = para baixo; direita negativa e esquerda positiva sobem."""
    ang, item = spec
    ident, grupo = f'{pid}-arm{"l" if lado < 0 else "r"}', f'{pid}-a{"l" if lado < 0 else "r"}'
    if item == "mic":  # dobra o cotovelo e traz o microfone para perto da boca
        x = lado
        mic = (f'<g transform="translate({58 * x},-300) rotate({-32 * x})"><rect x="-7" y="-4" width="14" height="52" rx="6" fill="#3A3A40" stroke="{INK}" stroke-width="4"/>'
               f'<circle cy="-16" r="17" fill="#B9BDC4" stroke="{INK}" stroke-width="5"/><path d="M-12,-20 L12,-10 M-12,-10 L10,-24" stroke="{INK}" stroke-width="2"/></g>')
        return (f'<g id="{grupo}"><g id="{ident}">' + _p(f"M{52 * x},-276 L{118 * x},-214 L{68 * x},-268", sw=12) + _p(f"M{52 * x},-276 L{92 * x},-239", sw=26)
                + _p(f"M{52 * x},-276 L{92 * x},-239", sw=17, cor=cor) + mic + circ(68 * x, -268, 12, PELE, 5) + "</g></g>")
    extra = ""
    if item == "phone":
        extra = f'<g transform="translate(0,140) rotate({-ang})"><rect x="-19" y="-52" width="38" height="66" rx="7" fill="#2B2E38" stroke="{INK}" stroke-width="5"/><rect x="-13" y="-45" width="26" height="48" rx="3" fill="#8FD3E8"/></g>'
    elif item == "point":
        extra = _p("M0,138 L0,164", sw=9)
    elif item == "stamp":
        extra = (f'<g transform="translate(0,150) rotate({-ang})">' + _p("M-11,-4 C-20,-24 -14,-44 0,-44 C14,-44 20,-24 11,-4 L9,16 H-9Z", fill="#8A5A34", sw=5) + _p("M-32,16 H32 L36,38 H-36Z", fill=VERMELHO, sw=5) + "</g>")
    elif item == "folha":
        extra = f'<g transform="translate(0,138) rotate({-ang})">' + ret(-28, -60, 56, 70, CREME, 5, 3) + _p("M-17,-44 H17 M-17,-30 H17 M-17,-16 H8", sw=3) + "</g>"
    elif item:
        extra = f'<g transform="translate(0,138) rotate({-ang})">{item}</g>'
    return (f'<g transform="translate({54 * lado},-276) rotate({ang})"><g id="{grupo}"><g id="{ident}">' + _p("M0,0 L0,130", sw=12) + _p("M0,4 L0,46", sw=27)
            + _p("M0,4 L0,46", sw=18, cor=cor) + extra + circ(0, 134, 12, PELE, 5) + "</g></g></g>")


def person(pid, x, y, s=1.0, body="shirt", color="#7FA7C9", hairk="curto", hairc="#2A211B", brows="soft", mouth="flat", lid=.3, look=(0, 3),
           cheeks=False, mustache=None, closed=False, nose=True, arm_l=(16, None), arm_r=(-16, None), arms_front=False, flip=False, arms=True, legs=True, **_):
    bracos = _braco(-1, arm_l, color, pid) + _braco(1, arm_r, color, pid) if arms else ""
    cabeca = (f'<g id="{pid}-head">' + _p("M0,-562 C-66,-562 -88,-500 -84,-432 C-82,-360 -50,-308 0,-308 C50,-308 82,-360 84,-432 C88,-500 66,-562 0,-562Z", fill=PELE, sw=6)
              + _p("M-84,-440 C-104,-452 -106,-408 -83,-404 M84,-440 C104,-452 106,-408 83,-404", fill=PELE, sw=5)
              + desenhos.hair(hairk, hairc) + desenhos.face(pid, brows, mouth, lid, look, cheeks, mustache, closed, nose) + "</g>")
    miolo = (f'<ellipse cx="0" cy="4" rx="92" ry="13" fill="#221d19" opacity=".22"/><g id="{pid}"><g id="{pid}-b">' + (_pernas() if legs else "") + ("" if arms_front else bracos)
             + desenhos.torso(body, color) + cabeca + (bracos if arms_front else "") + "</g></g>")
    return f'<g transform="translate({x},{y}) scale({-s if flip else s},{s})">{miolo}</g>'


def recol(svg, pele, nariz=None):
    svg = svg.replace(PELE, pele)
    return svg.replace(NARIZ, nariz) if nariz else svg


def with_back(svg, pid, atras):
    """Cabelo por trás da cabeça (anda junto com ela)."""
    return svg.replace(f'<g id="{pid}-head">', f'<g id="{pid}-head">{atras}', 1)


def passante(x, y, s=1.0, cor="#7A6F8E", tipo=0, id_=None):
    """Gente que passa: de perfil e sem rosto, para não competir com o personagem."""
    chapeu = _p("M-40,-226 H40 M-26,-228 C-26,-262 26,-262 26,-228Z", fill="#4A4038", sw=5) if tipo == 1 else ""
    bolsa = ret(20, -104, 38, 44, "#8A5A30", 5) if tipo == 2 else ""
    m = (_p("M-6,-80 L-30,0 M6,-80 L30,0", sw=10) + _p("M-30,-160 C-34,-110 -26,-84 -24,-74 H24 C26,-84 34,-110 30,-160 Q0,-176 -30,-160Z", fill=cor, sw=5)
         + bolsa + _p("M0,-148 L22,-96", sw=9) + circ(4, -204, 34, PELE, 5) + _p("M-30,-206 C-34,-250 30,-256 36,-218 C10,-226 -8,-222 -14,-190 C-24,-188 -30,-196 -30,-206Z", fill="#3A2A20", sw=4) + chapeu)
    return g(id_ or f"ps{x}{y}".replace("-", "n").replace(".", "_"), m, x, y, s)
