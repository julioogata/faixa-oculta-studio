# Peças das cenas do #52, usadas por várias cenas.
def TROFEU(i, x, y, s=1.0):
    return g(f"tr{i}", _p("M-44,-150 C-92,-150 -92,-84 -34,-80 M44,-150 C92,-150 92,-84 34,-80", sw=20) + _p("M-44,-150 C-92,-150 -92,-84 -34,-80 M44,-150 C92,-150 92,-84 34,-80", sw=8, cor=AMARELO)
             + _p("M-52,-170 H52 C52,-100 34,-62 0,-58 C-34,-62 -52,-100 -52,-170Z", fill=AMARELO, sw=7) + _p("M0,-58 V-28", sw=14) + ret(-38, -30, 76, 30, "#7A4A2A", 6, 4) + txt(0, -96, "Nº 1", 44), x, y, s)


def PAPEL(i, x, y, s=1.0, texto="???", rot=0, larg=300):
    """O papel com o título da música: o objeto que atravessa o vídeo."""
    return g(f"pp{i}", ret(-larg / 2, -62, larg, 124, CREME, 6, 3) + _p(f"M{-larg / 2 + 16},-36 H{larg / 2 - 16} M{-larg / 2 + 16},40 H{larg / 2 - 16}", sw=2, cor="#9DB7C9") + txt(0, 28, texto, 84), x, y, s, rot)


def PODIO(i):
    return (ret(22, 930, 330, 420, "#D9A441", 8, 4) + ret(6, 912, 362, 34, "#F2C94C", 8, 6))


def SELO(i, x, y, s=1.0, rot=-9, texto="PROIBIDO", fundo=False):
    """Marca do carimbo no papel."""
    return g(f"se{i}", f'<rect x="-150" y="-50" width="300" height="100" rx="10" fill="{'#F6DAD3' if fundo else '#C0392B'}" fill-opacity="{1 if fundo else .14}" stroke="#C0392B" stroke-width="11"/>' + txt(0, 31, texto, 88, VERMELHO), x, y, s, rot)


def TORRE(i, x, y, s=1.0, xis=False):
    m = _p("M-52,0 L0,-230 L52,0 M-40,-52 L30,-98 M40,-52 L-30,-98 M-24,-124 L14,-168 M24,-124 L-14,-168 M-40,-52 H40 M-24,-124 H24", sw=8)
    m += circ(0, -238, 12, VERMELHO, 5) + _p("M-34,-262 Q-58,-238 -34,-214 M34,-262 Q58,-238 34,-214 M-58,-280 Q-94,-238 -58,-196 M58,-280 Q94,-238 58,-196", sw=6)
    m += f'<g id="to{i}x">' + _p("M-58,-190 L58,-40 M58,-190 L-58,-40", sw=30) + _p("M-58,-190 L58,-40 M58,-190 L-58,-40", sw=18, cor=VERMELHO) + "</g>" if xis else ""
    return g(f"to{i}", m, x, y, s)


def MEIO(i, lado, x, y, s, texto):
    """Metade do papel cortado: lado -1 (esquerda) ou 1 (direita), com a borda serrilhada."""
    serra = "l12,-16 l-12,-15 l12,-16 l-12,-15 l12,-16 l-12,-15 l12,-16 l-12,-15"
    d = f"M-150,-62 H0 {'l12,15 l-12,16 l12,15 l-12,16 l12,15 l-12,16 l12,15 l-12,16'} H-150Z" if lado < 0 else f"M150,62 H0 {serra} H150Z"
    return g(f"m{'e' if lado < 0 else 'd'}{i}", _p(d, fill=CREME, sw=6) + txt(74 * lado, 28, texto, 84), x, y, s)


def TESOURA(i, x, y, s=1.0):
    lamina = lambda k, n: (f'<g id="te{i}{n}">' + _p(f"M{8 * k},20 L{-14 * k},-170 C{-2 * k},-176 {14 * k},-120 {22 * k},10Z", fill="#B9BDC4", sw=6)  # noqa: E731
                           + _p(f"M{4 * k},16 L{-30 * k},76", sw=24) + _p(f"M{4 * k},16 L{-30 * k},76", sw=12, cor=VERMELHO) + circ(-46 * k, 112, 36, "none", 24) + circ(-46 * k, 112, 36, "none", 12, 'style="stroke:#C0392B"') + "</g>")
    return g(f"te{i}", lamina(1, "a") + lamina(-1, "b") + circ(0, 8, 9, "#8C8577", 4), x, y, s)


def LISTA(i, x, y, linhas=9, larg=400, alt=560, s=1.0, foco=None):
    """A lista da rede de rádios; foco = linha em que está CHOP SUEY!."""
    passo = (alt - 120) / linhas
    m = ret(-larg / 2, 0, larg, alt, CREME, 7, 4) + ret(-larg / 2, 0, larg, 76, VERMELHO, 7, 4) + txt(0, 56, "NÃO TOCAR", 56, CREME)
    for k in range(linhas):
        yy = 112 + k * passo
        if k == foco:
            m += txt(0, yy + 26, "CHOP SUEY!", 78) + f'<ellipse id="el{i}" cx="0" cy="{yy}" rx="{larg * .46:.0f}" ry="50" fill="none" stroke="#C0392B" stroke-width="10"/>'
        else:
            w = (.62, .74, .5, .68, .56, .72, .6)[k % 7] * larg
            m += _p(f"M{-larg / 2 + 34},{yy:.0f} h{w:.0f}", sw=11, cor="#8C8577") + _p(f"M{larg / 2 - 58},{yy - 12:.0f} l24,24 m0,-24 l-24,24", sw=7, cor=VERMELHO)
    return g(f"li{i}", m, x, y, s)


def TELEFONE(i, x, y, s=1.0):
    base = _p("M-110,60 C-110,0 -70,-30 -56,-60 H56 C70,-30 110,0 110,60Z", fill=VERMELHO, sw=8) + circ(0, 8, 38, CREME, 6)
    base += "".join(circ(round(25 * math.cos(k * .785)), round(8 + 25 * math.sin(k * .785)), 5, INK, 1) for k in range(8))
    fone = f'<g id="te{i}f">' + _p("M-128,-62 C-120,-118 120,-118 128,-62 L72,-54 C66,-78 -66,-78 -72,-54Z", fill="#A8332A", sw=8) + "</g>"
    toque = f'<g id="te{i}t">' + _p("M-150,-112 L-190,-146 M-166,-70 H-214 M150,-112 L190,-146 M166,-70 H214 M0,-136 V-180", sw=10, cor=LARANJA) + "</g>"
    return g(f"te{i}", base + fone + toque, x, y, s)


def VIDEO(i, x, y, w, h, dentro):
    """Tela de vídeo: o papel do começo, agora com o clipe dentro."""
    return g(f"vd{i}", ret(-w / 2, -h / 2, w, h, "#1F2430", 10, 18) + f'<clipPath id="vc{i}"><rect x="{-w / 2 + 14}" y="{-h / 2 + 14}" width="{w - 28}" height="{h - 74}" rx="8"/></clipPath>'
             + f'<g clip-path="url(#vc{i})"><rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" fill="#E8742A"/>{dentro}</g>'
             + _p(f"M{-w / 2 + 70},{h / 2 - 32} H{w / 2 - 28}", sw=10, cor="#6A6F7C") + f'<g id="vb{i}">' + _p(f"M{-w / 2 + 70},{h / 2 - 32} H{w / 2 - 28}", sw=10, cor=VERMELHO) + "</g>"
             + _p(f"M{-w / 2 + 28},{h / 2 - 46} l24,14 l-24,14Z", fill=CREME, sw=2), x, y)




def BATE(sel, t, rot=0):
    """Marca de carimbo batendo no papel."""
    return f'tl.fromTo("{sel}",{{scale:2.6,opacity:0,transformOrigin:"50% 50%"}},{{scale:1,opacity:1,duration:.14,ease:"power4.in"}},{t});'


_face_sem_agente = desenhos.face


def _face_agente(pid, brows="soft", mouth="flat", lid=0.3, look=(0, 3), cheeks=False, mustache=None, closed=False, nose=True):
    if mustache != "agente52":
        return _face_sem_agente(pid, brows, mouth, lid, look, cheeks, mustache, closed, nose)
    s = _face_sem_agente(pid, "none", "flat", lid, look, False, None, closed, nose)
    s = re.sub(r'<g id="%s-(mouth|eyes)">.*?</g>' % pid, "", s, flags=re.S)
    s += _p("M-88,-462 L-64,-456 M88,-462 L64,-456", sw=8)
    s += _p("M-72,-470 H-6 L-10,-436 C-16,-414 -54,-412 -64,-432Z M72,-470 H6 L10,-436 C16,-414 54,-412 64,-432Z M-8,-462 H8", fill="#0E0E12", sw=6)
    s += _p("M-56,-460 L-42,-426 M22,-460 L36,-426", sw=6, cor="#6F7785")
    s += _p("M-70,-506 L-14,-484 M70,-506 L14,-484", sw=11)
    return s + f'<g id="{pid}-mouth">' + _p("M-30,-334 C-14,-350 14,-350 30,-334", sw=7) + "</g>" + _p("M-54,-392 C-46,-382 -44,-368 -48,-354 M54,-392 C46,-382 44,-368 48,-354", sw=4)


desenhos.face = _face_agente


def AGENTE(pid, x, y, s=1.0, **kw):
    """Agente da censura: terno preto, óculos escuros e cara de mau. Genérico, sem nome, órgão nem país."""
    d = dict(body="censor52", color="#17171D", hairk="curto", hairc="#1B1816", mouth="flat", mustache="agente52")
    d.update(kw)
    return recol(person(pid, x, y, s, **d).replace("#C0392B", "#17171D"), PELE_CENSOR, NAR_CENSOR)


def NOME52(x, y, t, tam=22):
    """Etiqueta de nome desenhada na cena: anda junto com a pessoa quando a câmera se mexe."""
    w = round(len(t) * tam * .74 + tam * 1.1)
    return f'<rect x="{x - w / 2:.0f}" y="{y}" width="{w}" height="{round(tam * 1.4)}" rx="10" fill="{INK}"/>' + txt(x, y + round(tam * 1.06), t, tam, CREME, "Inter")


def DE_COSTAS(desenhar):
    """Desenha com person() alguém de costas (nuca no lugar do rosto)."""
    antes = desenhos.face
    desenhos.face = _fos_nuca
    try:
        return desenhar()
    finally:
        desenhos.face = antes


def CAPA(i, quebrado=False):
    """As 4 camadas da capa: a banda pequena no pódio, o Censor enorme na frente e a sombra dele por cima de tudo."""
    sombra = f'<g id="sb{i}" opacity=".13">' + sil(censor52(f"sx{i}", 250, 1290, 1.75, arm_l=(150, carimbo52())), "#1b1424").replace(INK, "#1b1424").replace(f'id="sx{i}', f'data-s="sx{i}') + "</g>"
    fundo = floor(1090) + sombra
    meio = (PODIO(i) + TROFEU(i, 187, 912, .74) + ator(serj52, f"s{i}", 88, 914, .5, "alegre", "frente", arm_l=(140, None), arm_r=(-20, None))
            + ator(daron52, f"d{i}", 284, 914, .5, "alegre", "frente") + NOME52(88, 914, "SERJ") + NOME52(284, 914, "DARON") + PAPEL(i, 187, 1185, .92, "???", -3))
    mao = f'<g id="ci{i}">{carimbo52()}</g>' if quebrado else carimbo52()
    frente = ator(censor52, f"c{i}", 556, 1290, 1.16, "neutra", "frente", arm_l=(140, mao)) + NOME52(566, 1150, "O CENSOR", 26)
    if quebrado:
        frente += (f'<g id="cq{i}" opacity="0">' + g(f"ca{i}", _p("M-68,-17 H4 L-8,-4 L6,6 L-6,17 H-68Z", fill=VERMELHO, sw=5) + txt(-34, 12, "PROI", 32, CREME), 408, 1175, 1.15, -8)
                   + g(f"cb{i}", _p("M4,-17 H68 V17 H-6 L6,6 L-8,-4Z", fill=VERMELHO, sw=5) + txt(36, 12, "BIDO", 32, CREME), 392, 1236, 1.15, 17) + "</g>")
    return fundo, meio, "", frente


def TITULO(i):
    return big(f"tt{i}", f'ELES FORAM NÚMERO 1<br>NO DIA DO 11 DE SETEMBRO.<br>E FORAM {OR("CENSURADOS")}.', 262, 88, "left:14px;right:14px")


def PELE52(cena, pele):
    """A mão gigante do m_cine com a pele de quem está em cena."""
    sid, arte, over, js = cena
    return sid, arte.replace(PELE, pele), over, js


def NA_CAMADA(cena, camada, svg):
    """Soma um desenho a uma camada (fx, mx, ax, px) de uma cena pronta do m_cine."""
    sid, arte, over, js = cena
    i = sid[1:].split("-")[0]
    return sid, arte.replace(f'<g id="{camada}{i}">', f'<g id="{camada}{i}">{svg}', 1), over, js


def TROCA(de, para, t, dur=.16):
    """Um cartão vira no eixo e mostra o outro lado; o meio da virada cai em t."""
    return (f'tl.fromTo("{para}",{{scaleX:0,transformOrigin:"50% 50%"}},{{scaleX:0,duration:.01}},0);tl.to("{de}",{{scaleX:0,transformOrigin:"50% 50%",duration:{dur},ease:"power3.in"}},{t - dur:.3f});'
            f'tl.to("{para}",{{scaleX:1,duration:.26,ease:"back.out(1.8)"}},{t:.3f});')


def TELA(i, x, y, w, h, fase="a"):
    """O clipe: a banda tocando dentro da tela."""
    return VIDEO(i, x, y, w, h, raios(f"rt{i}", 0, -40, ("#C0392B", "#D65A4A")) + ator(serj52, f"s{i}", -w * .21, h * .56, h / 690, "alegre", "frente", arm_r=(-140, "mic")) + ator(daron52, f"d{i}", w * .25, h * .56, h / 690, "alegre", "frente"))
