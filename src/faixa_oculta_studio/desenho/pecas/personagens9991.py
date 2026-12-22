# Emendas entre cortes e cena livre de cinema. Vem depois da 995 (enquadramentos e câmeras) e da 9990 (easing).
# As ideias de montagem foram aprendidas em habilidades públicas (créditos em CREDITOS.md); o código é do Studio.
# Nada aqui muda traço, cor, texto, título ou legenda: só o desenho viaja; carimbo, título e karaokê ficam parados.

FOS_LADOS = {"esquerda": (-1, 0), "direita": (1, 0), "cima": (0, -1), "baixo": (0, 1)}  # para onde o desenho anda
FOS_EMENDAS = (*FOS_LADOS, "dentro")
FOS_SAI_S, FOS_ENTRA_S = .17, .3
_FOS_MARCA = re.compile(r"/\* fos-cine (\{.*?\}) \*/")


def fos_emenda(i, cena, entra=None, sai=None):
    """Corta no meio do movimento: a cena sai acelerando e a seguinte entra freando, no mesmo eixo e no mesmo sentido.

    cena = (sid, arte, textos, animação), como m_cine e fos_cine devolvem. entra e sai: um de FOS_EMENDAS.
    Quem usa sai="esquerda" na cena i usa entra="esquerda" na cena i + 1; o Studio confere o par.
    """
    sid, arte, over, js = cena
    for v in (entra, sai):
        if v and v not in FOS_EMENDAS:
            raise ValueError(f"emenda desconhecida: {v}")
    if not entra and not sai:
        return cena
    d = round(T[i + 1] - T[i], 2)
    # o vizinho espelhado cobre a beirada enquanto o desenho viaja; só aparece durante a emenda
    lados = {l for v in (entra, sai) if v for l in (((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)) if v == "dentro" else ((-FOS_LADOS[v][0], -FOS_LADOS[v][1]), FOS_LADOS[v]))}
    espelho = "".join(f'<use href="#ea{i}" transform="translate({0 if a == 0 else (2 * W if a > 0 else 0)},{0 if b == 0 else (2 * H if b > 0 else 0)}) scale({-1 if a else 1},{-1 if b else 1})"/>' for a, b in sorted(lados))
    arte = (f'<filter id="ef{i}" filterUnits="userSpaceOnUse" x="-90" y="-90" width="{W + 180}" height="{H + 180}"><feGaussianBlur id="eg{i}" stdDeviation="0 0"/></filter>'
            f'<g id="es{i}"><g id="em{i}"><g id="eq{i}" opacity="0">{espelho}</g><g id="ea{i}">{arte}</g></g></g>')
    centro = f'svgOrigin:"{W / 2:.0f} {H / 2:.0f}"'

    def borra(de, para, t, dur, ease):
        return (f'tl.fromTo("#eg{i}",{{attr:{{stdDeviation:"{de}"}}}},{{attr:{{stdDeviation:"{para}"}},duration:{dur},ease:"{ease}",immediateRender:false}},{t});')

    def rastro(v):
        a, b = FOS_LADOS.get(v, (0, 0))
        return f"{38 if a else 0} {38 if b else 0}"

    def anima(dur):
        s = js(dur) if callable(js) else js
        s += "" if entra else f'tl.set("#eq{i}",{{opacity:0}},0);'
        if entra:
            a, b = FOS_LADOS.get(entra, (0, 0))
            de = "scale:.72,x:0,y:0" if entra == "dentro" else f"scale:1,x:{-a * W * .8:.0f},y:{-b * H * .6:.0f}"
            s += f'tl.fromTo("#eq{i}",{{opacity:1}},{{opacity:1,duration:{FOS_ENTRA_S - .01:.2f}}},0);tl.set("#eq{i}",{{opacity:0}},{FOS_ENTRA_S});'
            s += f'tl.fromTo("#em{i}",{{{de},{centro}}},{{scale:1,x:0,y:0,duration:{FOS_ENTRA_S},ease:"power4.out",{centro}}},0);'
            if entra != "dentro":
                s += f'tl.set("#es{i}",{{attr:{{filter:"url(#ef{i})"}}}},0);tl.set("#es{i}",{{attr:{{filter:"none"}}}},.14);' + borra(rastro(entra), "0.01 0.01", 0, .14, "power2.out")
        if sai:
            a, b = FOS_LADOS.get(sai, (0, 0))
            t = round(d - FOS_SAI_S, 3)
            para = "scale:1.5" if sai == "dentro" else f"x:{a * W * .8:.0f},y:{b * H * .6:.0f}"
            s += f'tl.set("#eq{i}",{{opacity:1}},{t});tl.to("#em{i}",{{{para},duration:{FOS_SAI_S},ease:"power4.in",{centro}}},{t});'
            if sai != "dentro":
                s += f'tl.set("#es{i}",{{attr:{{filter:"url(#ef{i})"}}}},{t + .06:.3f});' + borra("0.01 0.01", rastro(sai), round(t + .06, 3), round(FOS_SAI_S - .06, 3), "power2.in")
        m = _FOS_MARCA.search(s)
        dados = {**(_fos_json.loads(m[1]) if m else {}), "entra": entra or "", "sai": sai or ""}
        return f"/* fos-cine {_fos_json.dumps(dados)} */\n" + _FOS_MARCA.sub("", s)
    return sid, arte, over, anima


def _fos_lente(plano, x, pe, s, forte=0.0):
    """A perspectiva do plano; forte (0 a .6) abre mais a lente: o que está perto da câmera cresce, o que está longe some."""
    f, h = _fos_perspectiva(plano, x, pe, s), 548 * s
    lado = 1 if plano == "contra" else -1

    def g_(a, b):
        t = max(0, min(1, (pe - b) / h))
        X, Y = f(a, b)
        return x + (X - x) * (1 + lado * forte * (.5 - t)), pe - (pe - Y) * (1 - lado * forte * .25 * t)
    return g_


def fos_no_plano(plano, spec, pid, x, pe, s, sombra=True, forte=0.0, **kw):
    """Personagem da ficha deformado pelo enquadramento (contra, plongee, forcada, malas), de pé em (x, pe). Traço igual."""
    f = _fos_lente(plano, x, pe, s, forte)
    chao = _fos_sombra_chao(x, pe, 100 * s) if sombra else ""
    return chao + fos_deforma(_m_ator(spec, pid, x, pe, s, "frente", **kw), f)


def fos_no_plano_vida(plano, pid, expressao, x, pe, s, d, fase=0.0, forte=0.0):
    f = _fos_lente(plano, x, pe, s, forte)
    return fos_vida(pid, expressao, d, (f"{x:.0f} {pe:.0f}", "%.0f %.0f" % f(x, pe - 300 * s)), fase)


def fos_cine(i, apelido, fundo="", meio="", ator="", frente="", over="", js="", plano="medio", camera="leve", quando=None,
             foco=(360, 600), forca=1.0, acao="", entra=None, sai=None, inclina=0):
    """Cena livre com a câmera de cinema: você desenha as 4 camadas, o Studio move cada uma na sua velocidade.

    plano: o enquadramento que você desenhou (um de FOS_PLANOS); camera: um de FOS_CAMERAS; quando: segundo do vídeo em
    que a câmera chega (a palavra); foco: ponto que interessa; inclina: graus do plano holandês (8 a 15).
    O fundo tem de passar 60 px de cada beirada.
    """
    if plano not in FOS_PLANOS or camera not in FOS_CAMERAS:
        raise ValueError(f"cena de cinema desconhecida: {plano}, {camera}")
    sid = f"c{i}-{apelido}"
    if plano == "holandes" and not inclina:
        inclina = 9 if i % 2 else -9
    arte = "".join(f'<g id="{c}{i}">{v}</g>' for c, v in zip(FOS_CAMADAS, (fundo, meio, ator, frente)))
    if inclina:
        z = 1 + abs(math.sin(math.radians(inclina))) * 2.05  # cobre as quinas
        arte = f'<g transform="rotate({inclina} 360 640) translate({360 * (1 - z):.1f},{640 * (1 - z):.1f}) scale({z:.3f})">{arte}</g>'

    def anima(d):
        t = (T[i] + d * .5 if quando is None else quando) - T[i]
        cj, quadros = fos_camera(i, sid, camera, d, t, foco, i, forca)
        marca = f"/* fos-cine {_fos_json.dumps(dict(plano=plano, camera=camera, acao=acao, quadros=quadros))} */\n"
        return marca + cj + (js(d) if callable(js) else js)
    return fos_emenda(i, (sid, arte, over, anima), entra, sai)


def fos_apaga(id_, t, op=.5, dur=.5):
    """Luz que cai em t: a sala escurece e sobra quem importa. Ponha fos_penumbra(id_) no fim da camada do meio."""
    return f'tl.fromTo("#{id_}",{{opacity:0}},{{opacity:{op},duration:{dur},ease:"power2.inOut"}},{t});'


def fos_penumbra(id_):
    return f'<rect id="{id_}" x="-400" y="-400" width="{W + 800}" height="{H + 800}" fill="#14121b" opacity="0"/>'


def fos_estilhaco(id_, itens):
    """Coisas soltas que passam bem perto da câmera (papel, disco, confete). itens = [(svg, x, y, escala, giro)]."""
    return "".join(f'<g transform="translate({x},{y}) scale({s}) rotate({r})"><g id="{id_}{k}">{v}</g></g>' for k, (v, x, y, s, r) in enumerate(itens))


def fos_voa(id_, t, dx, dy, dur=.42, giro=160, cresce=2.2):
    """Voa na direção da câmera e sai do quadro. O efeito começa no mesmo quadro da causa."""
    return f'tl.fromTo("#{id_}",{{x:0,y:0,scale:1,rotation:0,opacity:1}},{{x:{dx},y:{dy},scale:{cresce},rotation:{giro},duration:{dur},ease:"power2.in",transformOrigin:"50% 50%"}},{t});tl.set("#{id_}",{{opacity:0}},{t + dur:.3f});'
