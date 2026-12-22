# Personagens do #52 (Chop Suey!). Carregar (exec) depois dos personagens do kit.
# Novos: Serj Tankian (cabelo cacheado volumoso, cavanhaque comprido), Daron Malakian (cabelo médio despenteado,
# guitarra) e O CENSOR (caricatura genérica: terno escuro, sobrancelha franzida, boca torta, carimbo).
_h52, _t52, _f52 = desenhos.hair, desenhos.torso, desenhos.face
PELE_SERJ, NAR_SERJ = "#DDAE82", "#C78A68"
PELE_DARON, NAR_DARON = "#EBC29A", "#D79A80"
PELE_CENSOR, NAR_CENSOR = "#E8B79C", "#CF7F72"
CAB52 = "#1E1916"


def _hair52(kind, color="#24201c"):
    if kind == "serj52":  # cachos que caem dos lados da testa
        cachos = [(-84, -470, 26), (-78, -512, 30), (-52, -546, 32), (-14, -562, 32), (26, -560, 32), (60, -540, 31), (82, -506, 29), (86, -466, 25)]
        s = "".join(circ(x, y, r, color, 4.5) for x, y, r in cachos)
        s += _p("M-78,-474 C-70,-520 -30,-540 4,-540 C40,-540 70,-520 80,-474 C60,-500 34,-512 6,-510 C-26,-512 -56,-502 -78,-474Z", fill=color, sw=.1)
        return s + _p("M-60,-540 q14,-14 28,0 M-14,-556 q14,-14 28,0 M34,-548 q14,-12 26,4 M-86,-500 q10,-14 24,-6", sw=3, cor="#51463E")
    if kind == "daron52":  # repicado, mechas na testa
        return _p("M-92,-396 C-112,-500 -72,-588 4,-586 C76,-588 114,-500 92,-396 L80,-430 L78,-476 L58,-510 L50,-470 L30,-516 L14,-476 L-8,-518 L-26,-474 L-42,-514 L-62,-468 L-76,-486 L-80,-430Z", fill=color, sw=4.5)
    if kind == "censor52":  # ralo, puxado para trás com gel, entradas grandes
        return (_p("M-86,-446 C-100,-530 -58,-580 0,-580 C58,-580 100,-530 86,-446 C82,-486 74,-508 60,-520 C44,-548 20,-534 0,-514 C-20,-534 -44,-548 -60,-520 C-74,-508 -82,-486 -86,-446Z", fill=color, sw=4.5)
                + _p("M-46,-552 C-30,-566 -14,-560 -4,-540 M46,-552 C30,-566 14,-560 4,-540", sw=3, cor="#6A625C"))
    return _h52(kind, color)


def _torso52(kind, color):
    if kind == "serj52":  # camisa preta com faixa vermelha no peito
        return calca("#4A4A55") + _p(BASE, fill=color, sw=5) + _p("M-60,-246 L60,-246 L58,-218 L-58,-218Z", fill="#C0392B", sw=4) + _p("M-24,-299 Q0,-272 24,-299", sw=4, cor="#8C8577")
    if kind == "daron52":  # regata clara
        return calca("#2E3A55") + _p(BASE, fill=color, sw=5) + _p("M-28,-301 Q0,-254 28,-301", fill=PELE, sw=4)
    if kind == "censor52":  # terno escuro largo, gravata vermelha, crachá
        return (calca("#1F2029") + _p("M-66,-294 C-82,-240 -78,-196 -70,-150 L70,-150 C78,-196 82,-240 66,-294 C30,-308 -30,-308 -66,-294Z", fill=color, sw=5)
                + _p("M-28,-303 L0,-216 L28,-303Z", fill=CREME, sw=4) + _p("M-8,-288 L8,-288 L12,-236 L0,-218 L-12,-236Z", fill="#C0392B", sw=3)
                + _p("M-28,-303 L-44,-262 L0,-210 L44,-262 L28,-303", sw=4) + _p("M0,-210 V-152", sw=4) + circ(9, -182, 4, "#8C8577", 2))
    return _t52(kind, color)


def _face52(pid, brows="soft", mouth="flat", lid=0.3, look=(0, 3), cheeks=False, mustache=None, closed=False, nose=True):
    if mustache == "serj52":  # cavanhaque comprido e bigode fino que desce até ele
        barba = _p("M-46,-362 C-40,-374 -14,-376 0,-370 C14,-376 40,-374 46,-362 C50,-340 44,-322 30,-310 C26,-280 14,-250 2,-226 C-12,-250 -26,-280 -30,-310 C-44,-322 -50,-340 -46,-362Z", fill=CAB52, sw=4.5)
        barba += _p("M-10,-300 C-8,-276 -4,-262 0,-246 M12,-302 C10,-280 8,-268 4,-254", sw=3, cor="#51463E")
        boca = f'<ellipse cx="0" cy="-338" rx="33" ry="15" fill="{PELE}"/>' if mouth in ("flat", "frown", "smile") else ""
        return barba + boca + _f52(pid, brows, mouth, lid, look, cheeks, None, closed, nose)
    if mustache == "censor52":  # sempre franzido, olhar de desprezo e boca torta (o rosto do vilão não relaxa)
        if mouth == "o" and lid == 0:  # pego no flagra: a única hora em que ele se assusta
            s = re.sub(r'<g id="%s-mouth">.*?</g>' % pid, "", _f52(pid, "none", "flat", 0, look, False, None, closed, nose), flags=re.S)
            return (s + f'<g id="{pid}-mouth"><ellipse cx="4" cy="-334" rx="17" ry="21" fill="#7A2320" stroke="{INK}" stroke-width="6"/></g>'
                    + _p("M-60,-522 C-46,-540 -26,-540 -14,-528 L-16,-518 C-28,-528 -44,-526 -56,-512Z M60,-522 C46,-540 26,-540 14,-528 L16,-518 C28,-528 44,-526 56,-512Z", fill=INK, sw=5))
        s = _f52(pid, "none", "flat", max(lid, .34), look, False, None, closed, nose)
        s = re.sub(r'<g id="%s-mouth">.*?</g>' % pid, "", s, flags=re.S)
        bocas = {"grin": "M-34,-330 C-14,-322 14,-330 40,-356 C36,-322 0,-308 -34,-330Z", "o": "M-24,-344 C0,-356 22,-350 30,-342 C26,-320 -14,-318 -24,-344Z"}
        boca = _p(bocas[mouth], fill="#7A2320", sw=5) if mouth in bocas else _p("M-32,-328 C-12,-334 8,-332 38,-350 M38,-350 L46,-342", sw=6.5)
        dentes = _p("M-20,-326 C-6,-324 14,-328 32,-343", sw=5, cor=CREME) if mouth == "grin" else ""
        rugas = _p("M-7,-498 L-3,-478 M8,-498 L4,-478 M-58,-396 C-48,-388 -46,-372 -50,-356 M58,-396 C48,-388 48,-376 54,-364", sw=4)
        sobr = _p("M-66,-508 L-14,-474 L-14,-486 L-62,-524Z M66,-514 L14,-474 L14,-486 L62,-530Z", fill=INK, sw=5)
        return s + f'<g id="{pid}-mouth">{boca}{dentes}</g>' + rugas + sobr
    return _f52(pid, brows, mouth, lid, look, cheeks, mustache, closed, nose)



def _hair52v(kind, color="#24201c"):  # o mesmo cabelo, num grupo com nome: balança com um pequeno atraso
    s = _hair52(kind, color)
    if kind in ("serj52", "daron52", "censor52"):
        FOS_CABELO["cor"] = color
        return f'<g class="fos-cab">{s}</g>'
    return s


desenhos.hair, desenhos.torso, desenhos.face = _hair52v, _torso52, _face52
SERJ_BACK = "".join(circ(x, y, r, CAB52, 5) for x, y, r in ((-104, -470, 32), (-112, -420, 34), (-108, -366, 34), (-92, -322, 30), (104, -470, 32), (112, -420, 34), (108, -366, 34), (92, -322, 30), (-84, -528, 36), (84, -528, 36), (-40, -574, 38), (40, -574, 38), (0, -586, 36)))
SERJ_BACK += _p("M-92,-520 H92 L100,-320 H-100Z", fill=CAB52, sw=.1)
DARON_BACK = _p("M0,-584 C-100,-588 -118,-500 -110,-420 L-122,-336 L-98,-350 L-92,-306 L-62,-330 L62,-330 L92,-306 L98,-350 L122,-336 L110,-420 C118,-500 100,-588 0,-584Z", fill=CAB52, sw=5)


def carimbo52(texto="PROIBIDO", s=1.0):
    """Carimbo de madeira (para a mão do censor): cabo em cima, base vermelha embaixo."""
    return (f'<g transform="scale({s})">' + _p("M-13,14 C-20,-6 -26,-30 0,-34 C26,-30 20,-6 13,14Z", fill="#A06B3C", sw=5) + ret(-62, 14, 124, 30, "#7A4A2A", 5, 6)
            + ret(-68, 42, 136, 34, "#C0392B", 5, 4) + txt(0, 70, texto, 34, CREME) + "</g>")


def guitarra52():
    return ('<g transform="translate(16,-176) rotate(24)">' + _p("M-34,-11 L-196,-9 L-196,9 L-34,11Z", fill="#7A4A2A", sw=5)
            + _p("M-196,-13 L-240,-20 L-236,14 L-196,13Z", fill=CAB52, sw=5) + _p("M-60,-10 V10 M-88,-9 V9 M-116,-9 V9 M-144,-8 V8 M-170,-8 V8", sw=3, cor="#E9DDBD")
            + _p("M-48,-20 C-58,-58 -22,-62 -6,-40 C8,-34 20,-60 52,-54 C84,-42 82,42 52,54 C20,60 8,34 -6,40 C-22,62 -58,58 -48,20Z", fill="#C0392B", sw=6)
            + ret(-20, -13, 12, 26, INK, 2, 3) + ret(6, -13, 12, 26, INK, 2, 3) + ret(32, -16, 12, 32, "#B9BDC4", 4, 3) + _p("M-196,-3 L36,-5 M-196,3 L36,5", sw=2, cor="#E9DDBD") + "</g>")


def serj52(pid, x, y, s, **kw):
    d = dict(body="serj52", color="#26242B", hairk="serj52", hairc=CAB52, brows="soft", mouth="flat", lid=.1, mustache="serj52", arms_front=True)
    d.update(kw)
    return recol(with_back(person(pid, x, y, s, **d), pid, SERJ_BACK), PELE_SERJ, NAR_SERJ)


def daron52(pid, x, y, s, guitarra=True, **kw):
    d = dict(body="daron52", color="#EFE6D2", hairk="daron52", hairc=CAB52, brows="soft", mouth="flat", lid=.05, arms_front=True)
    if guitarra:
        d.update(arm_l=(66, None), arm_r=(26, None))
    d.update(kw)
    svg = with_back(person(pid, x, y, s, **d), pid, DARON_BACK)
    if guitarra:  # a guitarra fica na frente do corpo e atrás das mãos
        marca = f'<g transform="translate(-54,-276) rotate({d["arm_l"][0]})">'
        svg = svg.replace(marca, f'<g id="{pid}-git">{guitarra52()}</g>' + marca, 1)
    return recol(svg, PELE_DARON, NAR_DARON)


def censor52(pid, x, y, s, carimbo=True, **kw):
    d = dict(body="censor52", color="#2B2C38", hairk="censor52", hairc="#3A332E", mouth="flat", lid=.36, mustache="censor52", arms_front=True)
    if carimbo:
        d["arm_l"] = (128, carimbo52())
    d.update(kw)
    return recol(person(pid, x, y, s, **d), PELE_CENSOR, NAR_CENSOR)
