"""Cenas do vídeo de demonstração (Belchior), no kit próprio do Studio. Cada item: (resumo, personagens, código)."""

COMUM = '''
def CASA(i, b="", luz=False, y=520, h=410, x=150, w=420):
    return parede("#D9B48A", 1000) + janeloes(f"jn{i}", x, y, w, h, b, luz) + rua(1000)

def BEL(i, x, y, s, expr="neutra", ang="frente", **kw):
    return ator(belchior51, f"b{i}", x, y, s, expr, ang, **kw)

def GENTE(i, quem):
    return "".join(passante(x, y, s, cor, tp, f"pa{i}{k}") for k, (x, y, s, cor, tp) in enumerate(quem))

RUA_CAPA = ((90, 1262, .82, "#7A6F8E", 1), (250, 1268, .78, "#5B8C7A", 2), (470, 1264, .84, "#B0643C", 0), (640, 1268, .8, "#4F6D94", 2))
CAPA = lambda i: (CASA(i, BEL(i, 360, 1050, .78), y=580, h=360) + cartaz(f"ca{i}", 68, 770, .78, rot=-4) + cartaz(f"cb{i}", 652, 770, .78, rot=4) + GENTE(i, RUA_CAPA))
TIT = lambda i: (big(f"tt{i}", f'TODO MUNDO<br>PROCURAVA. ELE<br>TAVA NO {OR("VIDRO")}', 258, 92) + tag(f"nm{i}", "BELCHIOR", 266, 902))
def VID(i):
    """A cena vista através de uma vidraça: moldura fina e reflexo que anda (#vr{i})."""
    return (f'<g id="vr{i}"><path d="M-60,1280 L250,0 h110 L50,1280Z M110,1280 L420,0 h34 L144,1280Z M470,1280 L780,0 h90 L560,1280Z" fill="#fff" opacity=".17"/></g>'
            + f'<rect x="9" y="9" width="702" height="1262" fill="none" stroke="{INK}" stroke-width="34"/><rect x="9" y="9" width="702" height="1262" fill="none" stroke="#A06B3C" stroke-width="20"/>')

VJS = lambda i, d: osc(f"#vr{i}", "x: 46", d, d)
CAPA_JS = lambda i: lambda d: osc(f"#b{i}-head", "y: -6", d, .85) + "".join(passo(f"#pa{i}{k}", d) for k in range(4))
'''

B = lambda i, e="neutra", a="frente", m="": {"funcao": "belchior51", "pid": f"b{i}", "expressao": e, "angulo": a, "motivo": m}  # noqa: E731
Q = lambda f, pid, e, a, m: {"funcao": f, "pid": pid, "expressao": e, "angulo": a, "motivo": m}  # noqa: E731

CENAS = [
    ("capa: Belchior atrás dos nove janelões", [B(0, m="silhueta conhecida que ninguém vê")],
     'add(0, "c0-capa", CAPA(0), TIT(0), CAPA_JS(0))'),
    ("de dentro para fora: ele olha a rua passar", [B(1, "neutra", "tres_quartos", "vê a rua passar")],
     '''add(1, "c1-vidro", CASA(1, BEL(1, 330, 1110, 1.12, "neutra", "tres_quartos", look=(7, 3)), y=330, h=600, x=70, w=580) + GENTE(1, ((-40, 1266, .8, "#7A6F8E", 1), (-210, 1262, .8, "#B0643C", 2))),
    cst("st1", f'ATRÁS DO {OR("VIDRO")}', 120, 104),
    lambda d: slam("#st1", .35, -2, "c1") + headbob("b1", d, 5) + anda("#pa10", 700, d) + anda("#pa11", 760, d) + osc("#jn1-ref", "x: 34", d, d))'''),
    ("1976: a vitrine com o LP", [],
     '''add(2, "c2-1976", parede("#C97B4A", 1000) + vitrine("vt2", 70, 420, 580, 500, disco("ds2", 448, 640, 150, "ALUCINAÇÃO", "1976") + capa_lp("lp2", 260, 660, 1.25, "ALUCINAÇÃO", rot=-5) + capa_lp("la2", 170, 858, .4, "") + capa_lp("lb2", 300, 858, .4, "", "#3F7FB0") + capa_lp("lc2", 430, 858, .4, "", "#C0392B") + capa_lp("ld2", 560, 858, .4, "", "#3E9B5A")) + rua(1000),
    cst("st2", f'EM {OR("1976")}', 96, 118),
    lambda d: slam("#st2", .05, -3, "c2") + gira("#ds2", d, 200) + entra("#lp2", -260, 0, .05, .45) + balanca("#lp2", d, 2, .9) + osc("#vt2-ref", "x: 60", d, d))'''),
    ("trinta mil cópias em um mês", [],
     '''add(3, "c3-trintamil", raios("ry3", 360, 640, ("#F2A93B", "#F2C94C")) + "".join(capa_lp(f"pl{k}", 130 + (k % 4) * 153, 900 - (k // 4) * 62, .52, "", ("#D9A441", "#C0392B", "#3F7FB0", "#3E9B5A")[(k + k // 4) % 4], (-4, 3, -2, 5)[k % 4]) for k in range(12)) + floor(960) + disco("ds3", 360, 590, 120, "", "") + VID(3),
    cst("st3", '<span id="ct3" class="sun" style="display:inline-block;min-width:2.6em">30.000</span>', 150, 190) + cst("su3", "CÓPIAS EM 1 MÊS", 358, 72),
    lambda d: conta("ct3", 30000, .02, 1.0) + gira("#ds3", d, 260) + "".join(entra(f"#pl{k}", 0, -420, round(.04 + k * .07, 2), .3) for k in range(12)) + slam("#su3", .85, 0, "c3") + RJ(3, d) + VJS(3, d))'''),
    ("Elis transforma a música em hino", [Q("elis51", "e4", "alegre", "frente", "canta o hino")],
     '''add(4, "c4-elis", raios("ry4", 360, 620, ("#C0392B", "#D65A4A")) + floor(880, True) + alto_falante("af4", 92, 800, 1.0) + alto_falante("ag4", 628, 800, 1.0) + ator(elis51, "e4", 360, 1050, 1.12, "alegre", "frente", arm_l=(125, None)) + nota("na4", 150, 520, 1.3, LARANJA, True) + nota("nb4", 570, 480, 1.3, AZUL) + "".join(passante(50 + k * 104, 1306, .8, ("#7A6F8E", "#5B8C7A", "#B0643C")[k % 3], 0, f"pl4{k}") for k in range(7)) + VID(4),
    cst("st4", f'VIROU {OR("HINO")}', 130, 128) + tag("nm4", "ELIS REGINA", 246, 905),
    lambda d: slam("#st4", at(4, 10.5), -3, "c4") + headbob("e4", d, 12) + jig("e4", d) + osc("#af4", "scale: 1.06, transformOrigin: '50% 100%'", d, .42) + osc("#ag4", "scale: 1.06, transformOrigin: '50% 100%'", d, .42) + osc("#na4", "y: -50, rotation: 14", d, 1.2) + osc("#nb4", "y: -40, rotation: -12", d, 1.0) + "".join(osc(f"#pl4{k}", "y: -16", d, .42) for k in range(7)) + RJ(4, d) + VJS(4, d))'''),
    ("dívidas e processos caindo sobre ele", [B(5, "preocupada", "frente", "as dívidas chegam")],
     '''add(5, "c5-dividas", floor(905) + BEL(5, 360, 1090, 1.0, "preocupada", look=(0, -6), lid=.1) + papel("pa5", 120, 470, 1.15, "DÍVIDA", -12) + papel("pb5", 590, 500, 1.15, "PROCESSO", 10) + papel("pc5", 110, 770, 1.0, "PROCESSO", 8) + papel("pd5", 612, 800, 1.0, "DÍVIDA", -9) + VID(5),
    cst("st5", f'30 ANOS {OR("DEPOIS")}', 130, 110),
    lambda d: slam("#st5", .05, -2, "c5") + "".join(entra(f"#p{k}5", dx, -520, t, .45) + balanca(f"#p{k}5", d, 5, 1.0) for k, dx, t in (("a", -80, .3), ("b", 80, .55), ("c", -80, .8), ("d", 80, 1.05))) + headbob("b5", d, 5) + VJS(5, d))'''),
    ("contas bloqueadas: cadeado no vidro do banco", [],
     '''add(6, "c6-bloqueadas", parede("#8FA3AE", 1000) + ret(120, 300, 480, 90, INK, 6, 8) + txt(360, 366, "BANCO", 74, AMARELO) + ret(130, 410, 460, 590, "#5C6B74", 8, 4) + ret(154, 434, 200, 566, VIDRO, 6, 2) + ret(366, 434, 200, 566, VIDRO, 6, 2) + _p("M174,900 L300,450 M200,940 L330,480 M400,900 L520,450", sw=9, cor="#EAF4F5") + _p("M150,560 Q360,760 570,560 M150,820 Q360,640 570,820", sw=20) + _p("M150,560 Q360,760 570,560 M150,820 Q360,640 570,820", sw=9, cor="#B9BDC4") + rua(1000) + cadeado("cd6", 360, 700, 1.75),
    cst("st6", f'CONTAS {OR("BLOQUEADAS")}', 120, 100),
    lambda d: slam("#cd6", .12, 0, "c6") + slam("#st6", .62, 2, "c6") + balanca("#cd6", d, 3, .8))'''),
    ("ele desliga o celular", [B(7, "neutra", "tres_quartos", "decide desligar")],
     '''add(7, "c7-celular", floor(905) + BEL(7, 230, 1085, .95, "neutra", "tres_quartos", look=(8, 4)) + celular("cl7", 520, 690, 1.35, "#8FD3E8", "", 7) + f'<g transform="translate(520,690) scale(1.35) rotate(7)"><rect id="ap7" x="-56" y="-108" width="112" height="196" rx="6" fill="#11131A" opacity="0"/>{circ(0, -20, 30, "none", 8, 'style="stroke:#C0392B"')}{_p("M0,-62 V-24", sw=9, cor=VERMELHO)}</g>',
    cst("st7", f'{OR("DESLIGOU")}', 150, 140),
    lambda d: headbob("b7", d, 5) + entra("#cl7", 200, 0, 0, .3) + some("#ap7", .55, .15, 1) + slam("#st7", .55, -3, "c7"))'''),
    ("larga tudo: o ateliê e os carros", [B(8, "neutra", "tres_quartos", "vai embora sem olhar para trás")],
     '''add(8, "c8-larga", parede("#C9A27A", 1000) + ret(56, 420, 330, 300, CREME, 8, 4) + txt(221, 474, "ATELIÊ", 56) + janeloes("jn8", 80, 512, 282, 190, "", True, cols=3, lins=1) + ret(420, 470, 190, 530, "#7A4A2A", 8, 4) + circ(590, 750, 9, AMARELO, 3) + rua(1000) + carro("cr8", 180, 1210, .72, "#B8763E") + f'<g id="an8">{BEL(8, 480, 1130, .86, "neutra", "tres_quartos")}</g>',
    cst("st8", f'LARGOU {OR("TUDO")}', 140, 128),
    lambda d: slam("#st8", .5, -2, "c8") + anda("#an8", 330, d, .5) + passo("#b8", d) + osc("#jn8-ref", "x: 20", d, d))'''),
    ("um carro empoeirado em Congonhas", [],
     '''add(9, "c9-congonhas", f'<rect x="-40" y="-40" width="800" height="1000" fill="#F0B27A"/>' + predio(60, 900, 600, 190, "#B9BDC4", (6, 2), ((1, 0), (4, 1))) + ret(150, 640, 420, 76, INK, 6, 6) + txt(360, 698, "CONGONHAS", 66, AMARELO) + aviao("av9", 80, 470, .95) + rua(900) + carro("cr9", 360, 1218, 1.18, "#6E8CA0"),
    cst("st9", f'{OR("2")} CARROS ABANDONADOS', 130, 78),
    lambda d: slam("#st9", .06, 0, "c9") + anda("#av9", 560, d, 0, -90) + osc("#cr9", "y: -4", d, .8))'''),
    ("2009: a TV acha Belchior no Uruguai", [Q("reporter1", "r10", "surpresa", "tres_quartos", "achou"), B(10, "neutra", "frente", "é encontrado")],
     '''add(10, "c10-uruguai", parede("#9FC3A6", 1000) + janeloes("jn10", 330, 440, 340, 480, BEL(10, 500, 1090, 1.0, "neutra", look=(-7, 3)), cols=2, lins=2) + rua(1000) + ator(reporter1, "r10", 150, 1200, .92, "surpresa", "tres_quartos") + camera_tv("tv10", 640, 1010, .62),
    cst("st10", f'URUGUAI, {OR("2009")}', 140, 112) + tag("nm10", "REPÓRTER", 60, 1216),
    lambda d: slam("#st10", .1, -2, "c10") + headbob("b10", d, 4) + jump("r10", at(10, 22.4), 46) + headbob("r10", d, 7) + 'tl.to("#tv10luz",{opacity:.15,duration:.3,repeat:7,yoyo:true},0);' + osc("#jn10-ref", "x: 20", d, d))'''),
    ("ele sorri e nega", [B(11, "alegre", "frente", "sorri e nega ter sumido")],
     '''add(11, "c11-nega", parede("#9FC3A6", 1000) + janeloes("jn11", 60, 380, 600, 560, BEL(11, 360, 1190, 1.35, "alegre", lid=.2), cols=2, lins=1) + rua(1000),
    cst("st11", f'DISSE QUE {OR("NÃO SUMIU")}', 130, 92),
    lambda d: slam("#st11", at(11, 25.2), -3, "c11") + 'tl.to("#b11-head",{x:16,rotation:3,transformOrigin:"50% 90%",duration:.2,yoyo:true,repeat:' + str(max(1, int(d / .4) * 2 - 1)) + ',ease:"sine.inOut"},0);' + osc("#jn11-ref", "x: 26", d, d))'''),
    ("depois de 2012 ele some de verdade", [],
     '''add(12, "c12-2012", floor(905) + janeloes("jn12", 150, 560, 420, 330, "", True, cols=3, lins=1) + "".join(calpage(f"cp{k}", 360, 610, 1.3, "ANO", str(2017 - k), 230) for k in range(6)),
    cst("st12", f'AÍ SIM, {OR("SUMIU")}', 140, 118),
    lambda d: slam("#st12", at(12, 27.9), -2, "c12") + "".join(f'tl.to("#cp{5 - k}",{{y:-900,x:{(-1) ** k * 260},rotation:{(-1) ** k * 40},duration:.42,ease:"power2.in"}},{round(.45 + k * .3, 2)});' for k in range(5)) + osc("#jn12-ref", "x: 20", d, d))'''),
    ("de favor em favor, entre o Sul e o Uruguai", [],
     '''K13 = 46
M13 = (250, -90)
add(13, "c13-mapa", mapa("mp13", *M13, K13, True) + _p("M" + " L".join("{},{}".format(*ponto_mapa(a, b, *M13, K13)) for a, b in ((-56, -34.2), (-54.6, -32.6), (-52.4, -31.4), (-52.4, -29.7))), sw=7, cor=CREME, extra='stroke-dasharray="4 18"') + "".join(casinha(f"cs{k}", *ponto_mapa(a, b, *M13, K13), .5, c) for k, (a, b, c) in enumerate(((-56, -34.2, "#E8A24A"), (-54.6, -32.4, "#D98C8C"), (-52.6, -31.2, "#8FB8DE"), (-52.4, -29.4, "#F2C94C")))) + txt(150, 830, "URUGUAI", 50, CREME, extra='stroke="#221d19" stroke-width="7" paint-order="stroke"') + txt(420, 560, "SUL", 60, CREME, extra='stroke="#221d19" stroke-width="7" paint-order="stroke"') + VID(13),
    cst("st13", f'MORANDO DE {OR("FAVOR")}', 130, 104),
    lambda d: slam("#st13", .06, 0, "c13") + "".join(pop(f"#cs{k}", round(.15 + k * .4, 2)) for k in range(4)) + osc("#mp13", "y: -5", d, 1.1) + VJS(13, d))'''),
    ("Santa Cruz do Sul: os nove janelões", [B(14, "neutra", "frente", "vive ali, à vista de todos")],
     '''add(14, "c14-nove", CASA(14, BEL(14, 360, 1090, .98), y=330, h=600, x=60, w=600) + "".join(f'<g id="nu{k}" opacity="0">{txt(160 + (k % 3) * 200, 470 + (k // 3) * 200, str(k + 1), 120, CREME, extra='stroke="#221d19" stroke-width="12" paint-order="stroke"')}</g>' for k in range(9)),
    cst("st14", f'{OR("9")} JANELÕES', 120, 124),
    lambda d: "".join(f'tl.to("#nu{k}",{{opacity:1,duration:.08}},{round(.5 + k * .22, 2)});tl.to("#nu{k}",{{opacity:0,duration:.25}},{round(.82 + k * .22, 2)});' for k in range(9)) + slam("#st14", at(14, 33.2), -2, "c14") + headbob("b14", d, 5))'''),
    ("vidro transparente", [B(15, "neutra", "tres_quartos", "atrás do vidro limpo")],
     '''add(15, "c15-transparente", parede("#D9B48A", 1000) + janeloes("jn15", 40, 330, 640, 610, BEL(15, 340, 1270, 1.5, "neutra", "tres_quartos"), cols=2, lins=1) + rua(980),
    cst("st15", f'VIDRO {OR("TRANSPARENTE")}', 130, 96),
    lambda d: slam("#st15", .08, 2, "c15") + 'tl.fromTo("#jn15-ref",{x:-300},{x:260,duration:' + str(d) + ',ease:"none"},0);' + headbob("b15", d, 4))'''),
    ("todo mundo passava na frente", [B(16, "neutra", "frente", "vê todos passarem")],
     '''add(16, "c16-passam", CASA(16, BEL(16, 360, 1060, .86), y=440, h=490) + GENTE(16, ((-60, 1262, .8, "#7A6F8E", 1), (-250, 1266, .8, "#5B8C7A", 2), (-430, 1262, .8, "#B0643C", 0), (120, 1268, .8, "#4F6D94", 2), (330, 1264, .8, "#A8577E", 1))),
    cst("st16", f'TODO MUNDO {OR("PASSAVA")}', 160, 92),
    lambda d: slam("#st16", .1, -2, "c16") + "".join(anda(f"#pa16{k}", 640, d) for k in range(5)) + headbob("b16", d, 4))'''),
    ("ninguém reconhecia", [B(17, "preocupada", "frente", "ninguém o reconhece")],
     '''add(17, "c17-ninguem", parede("#D9B48A", 1000) + janeloes("jn17", 40, 330, 640, 610, BEL(17, 360, 1300, 1.6, "preocupada"), cols=3, lins=1) + rua(980) + GENTE(17, ((190, 1268, .8, "#7A6F8E", 1), (520, 1268, .8, "#5B8C7A", 0))),
    cst("st17", f'{OR("NINGUÉM")} RECONHECIA', 160, 84),
    lambda d: slam("#st17", .06, 3, "c17") + anda("#pa170", 260, d) + anda("#pa171", 260, d) + headbob("b17", d, 4))'''),
    ("2017: a luz de dentro apaga devagar", [],
     '''add(18, "c18-luz", CASA(18, ret(300, 700, 120, 230, "#8A5A30", 6, 8) + ret(276, 800, 168, 40, "#A8433D", 6, 8) + _p("M470,930 V660 M430,660 L450,600 H490 L510,660Z", fill=AMARELO, sw=6), y=400, h=530, x=90, w=540),
    cst("st18", f'{OR("2017")}', 150, 150),
    lambda d: pop("#st18", .25) + some("#jn18-luz", .35, round(d - .4, 2), .86) + osc("#jn18-ref", "x: 24", d, d))'''),
    ("aos setenta anos", [],
     '''add(19, "c19-setenta", parede("#4B4F66", 1000) + janeloes("jn19", 90, 400, 540, 530, "", True) + rua(1000, True) + "".join(f'<circle cx="{120 + (k * 211) % 500}" cy="{90 + (k * 67) % 240}" r="{4 + k % 3}" fill="{AMARELO}" stroke="{INK}" stroke-width="2"/>' for k in range(9)) + nota("nt19", 350, 730, 1.7, AMARELO),
    cst("st19", f'AOS {OR("70")} ANOS', 190, 110),
    lambda d: pop("#st19", .05) + osc("#nt19", "y: -36", d, d) + osc("#jn19-ref", "x: 20", d, d))'''),
    ("hoje: jovens cantam as músicas dele", [Q("moca1", "m20", "alegre", "tres_quartos", "canta junto"), Q("rapaz1", "z20", "alegre", "tres_quartos", "canta junto")],
     '''add(20, "c20-hoje", raios("ry20", 360, 640, ("#3E9B5A", "#55B06F")) + floor(905) + ator(moca1, "m20", 205, 1120, 1.0, "alegre", "tres_quartos", arm_r=(-118, "phone")) + ator(rapaz1, "z20", 520, 1120, 1.0, "alegre", "tres_quartos", flip=True, arm_r=(-150, None)) + disco("ds20", 360, 470, 92, "", "") + nota("nx20", 110, 500, 1.3, AMARELO, True) + nota("ny20", 590, 480, 1.3, CREME) + VID(20),
    cst("st20", f'E {OR("HOJE")}?', 130, 140),
    lambda d: slam("#st20", .06, -3, "c20") + headbob("m20", d, 12) + headbob("z20", d, 12) + jump("m20", .5, 40) + jump("z20", .8, 40) + jump("m20", 1.7, 40) + jump("z20", 2.0, 40) + gira("#ds20", d, 380) + osc("#nx20", "y: -46, rotation: 14", d, 1.0) + osc("#ny20", "y: -40, rotation: -12", d, .9) + RJ(20, d) + VJS(20, d))'''),
    ("sumir de tudo?", [B(21, "neutra", "tres_quartos", "a pergunta vira para quem assiste")],
     '''add(21, "c21-sumir", floor(905) + ret(430, 420, 220, 490, "#7A4A2A", 9, 4) + f'<rect x="446" y="436" width="188" height="474" fill="{VIDRO}"/>' + _p("M470,900 L560,446 M520,900 L610,446", sw=10, cor="#EAF4F5") + circ(462, 680, 9, AMARELO, 3) + BEL(21, 220, 1090, 1.0, "neutra", "tres_quartos", look=(8, 2)) + qmark("qm21", 540, 660, 1.2),
    cst("st21", f'{OR("SUMIR")} DE TUDO', 140, 120),
    lambda d: slam("#st21", at(21, 45.4), -2, "c21") + headbob("b21", d, 6) + pop("#qm21", .3) + balanca("#qm21", d, 7, 1.0))'''),
    ("ou enfrentar de frente?", [B(22, "surpresa", "frente", "encara quem assiste")],
     '''add(22, "c22-enfrentar", raios("ry22", 360, 640, ("#E8742A", "#F0924E")) + floor(905) + BEL(22, 360, 1190, 1.4, "surpresa", brows="up") + VID(22),
    cst("st22", f'OU {OR("ENFRENTAR")}?', 130, 122),
    lambda d: slam("#st22", .06, 3, "c22") + headbob("b22", d, 8) + jump("b22", .1, 30) + RJ(22, d) + VJS(22, d))'''),
    ("tela final: manda para alguém", [Q("moca1", "m23", "alegre", "frente", "convida")],
     '''add(23, "c23-manda", floor(905) + ator(moca1, "m23", 360, 1230, .95, "alegre", "frente", arm_r=(-120, "phone"), arm_l=(120, None)),
    cst("ta23", "MANDA PRA QUEM TE", 250, 84) + cst("tb23", f'{OR("APRESENTOU")}', 368, 124) + cst("tc23", "AO BELCHIOR", 522, 84),
    lambda d: pop("#ta23", .03) + pop("#tb23", .14) + pop("#tc23", .25) + headbob("m23", d, 10))'''),
    ("tela final: pede a próxima música", [Q("rapaz1", "z24", "alegre", "frente", "pergunta")],
     '''add(24, "c24-pede", floor(905) + ator(rapaz1, "z24", 360, 1230, .95, "alegre", "frente", arm_l=(130, None), arm_r=(-130, None)) + nota("nz24", 110, 760, 1.4, LARANJA, True) + nota("nw24", 600, 760, 1.4, AZUL),
    cst("ta24", "QUAL MÚSICA VOCÊ QUER", 250, 76) + cst("tb24", f'NA {OR("PRÓXIMA")}?', 360, 124) + cst("tc24", "PEDE NOS COMENTÁRIOS", 514, 76),
    lambda d: pop("#ta24", .03) + pop("#tb24", .14) + pop("#tc24", .25) + headbob("z24", d, 10) + osc("#nz24", "y: -30", d, .8) + osc("#nw24", "y: -30", d, .7))'''),
    ("tela final: segue a Faixa Oculta", [B(25, "alegre", "frente", "despedida")],
     '''add(25, "c25-segue", raios("ry25", 360, 600, ("#F2A93B", "#F2C94C")) + floor(905) + BEL(25, 360, 1230, .95, "alegre", arm_r=(-135, None)),
    cst("ta25", "SEGUE A", 250, 92) + cst("tb25", f'{OR("FAIXA OCULTA")}', 376, 142),
    lambda d: pop("#ta25", .03) + pop("#tb25", .16) + headbob("b25", d, 9) + RJ(25, d))'''),
    ("loop: volta à capa", [B(26, m="igual à capa")],
     'add(26, "c26-loop", CAPA(26), TIT(26), CAPA_JS(26))'),
]


def resposta():
    return {"comum": COMUM, "observacoes": "Demonstração no kit próprio do Studio.", "cenas": [
        {"indice": i, "resumo": r, "objeto_central": i not in (23, 24, 25), "personagens": p, "codigo": c} for i, (r, p, c) in enumerate(CENAS)]}
