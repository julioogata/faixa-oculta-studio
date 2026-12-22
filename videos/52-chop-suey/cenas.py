"""As 24 cenas do vídeo 52 (Chop Suey!). Cada item: (resumo, personagens, código)."""

from pathlib import Path

COMUM = (Path(__file__).parent / "comum.py").read_text(encoding="utf-8")
P = lambda f, pid, e, a, m: {"funcao": f, "pid": pid, "expressao": e, "angulo": a, "motivo": m}  # noqa: E731
SE = lambda i, e="alegre", a="frente", m="reage": P("serj52", f"s{i}", e, a, m)  # noqa: E731
DA = lambda i, e="alegre", a="frente", m="reage": P("daron52", f"d{i}", e, a, m)  # noqa: E731
CE = lambda i, e="neutra", a="frente", m="despreza": P("censor52", f"c{i}", e, a, m)  # noqa: E731

CENAS = [
    ("capa: a banda pequena no pódio, o Censor enorme na frente", [SE(0), DA(0), CE(0)],
     '''add(0, *fos_cine(0, "capa", *CAPA(0), over=TITULO(0), plano="medio", camera="crash", quando=.85, foco=(360, 860), forca=.08, sai="dentro",
    js=lambda d: fos_vida("s0", "alegre", d) + fos_vida("d0", "alegre", d, None, .2) + fos_vida("c0", "neutra", d, None, .1) + osc("#tr0", "y: -7", d, .8)
    + osc("#sb0", "x: 26", d, 1.6) + fos_gesto("c0", "l", 22, 2.25, -30) + fos_tremida("c0-capa", 2.25, 20)))'''),
    ("close no olhar do Censor", [CE(1, "vilao")],
     '''add(1, *fos_cine(1, "olhar", fundo=floor(1190), ator=ator(censor52, "c1", 360, 2960, 5.05, "vilao", "frente", carimbo=False, arms=False), over=cst("st1", OR("O CENSOR"), 140, 110),
    plano="extremo", camera="empurra", quando=3.82, entra="dentro",
    js=lambda d: tw("#c1-ir1,#c1-ir2", "{ x: -9 }", '{ x: 2, duration: .14, ease: "power3.inOut" }', .4) + slam("#st1", .14, -3, "c1")))'''),
    ("censurados: o carimbo desce em cima da câmera", [CE(2, "vilao")],
     '''add(2, *fos_cine(2, "censurados", fundo=floor(1150) + f'<g opacity=".7">{fos_linhas(360, 600, 330, LARANJA)}</g>',
    ator=fos_no_plano("contra", (censor52, "vilao"), "c2", 360, 1330, 1.8, forte=.5, carimbo=False, arm_l=(150, None)),
    frente=f'<g id="ft2" opacity="0"><rect x="-300" y="-300" width="1320" height="1900" fill="#ECE4CF"/>' + '<g transform="translate(360,690) rotate(-5)">' + ret(-250, -250, 500, 560, CREME, 9, 6) + ret(-218, -218, 436, 420, AMARELO, 7, 4)
    + serj52("fs2", -100, 262, .78, mouth="grin") + daron52("fd2", 110, 262, .78, mouth="grin", guitarra=False) + ret(-250, 204, 500, 106, CREME, 0, 0) + ret(-250, -250, 500, 560, "none", 9, 6) + "</g>"
    + SELO(2, 360, 790, 1.75, -11, fundo=True) + PAPEL(2, 360, 1172, .6, "???", 3) + "</g>" + f'<g id="bx2">' + '<g transform="translate(250,560)">' + carimbo52() + "</g></g>",
    over=cst("st2", OR("CENSURADOS"), 150, 128), plano="contra", camera="leve", quando=4.6,
    js=lambda d: fos_no_plano_vida("contra", "c2", "vilao", 360, 1330, 1.8, d, .3, .5) + 'tl.to("#bx2",{scale:.86,y:-40,duration:.18,ease:"sine.out",svgOrigin:"250 600"},.02);tl.to("#bx2",{scale:9,x:110,y:60,duration:.2,ease:"power4.in",svgOrigin:"250 600"},.2);'
    + 'tl.set("#ft2",{opacity:1},.4);tl.to("#bx2",{y:-1500,duration:.2,ease:"power3.in"},.45);' + fos_tremida("c2-censurados", .4, 30) + slam("#st2", .5, -3, "c2") + osc("#se2", "scale: 1.03, transformOrigin: '50% 50%'", d, .5, .6)))'''),
    ("os dias voltam: as folhas correm do 11 para o 4", [],
     '''add(3, *fos_cine(3, "volta", fundo=floor(1080), meio=calpage("cp311", 360, 730, 1.9, "SET 2001", "11", 240) + "".join(calpage(f"cp3{n}", 360 + (n % 3 - 1) * 5, 730 + n % 2 * 5, 1.9, "SET 2001", str(n), 240) for n in range(10, 3, -1)),
    frente=PAPEL(3, 560, 1222, .8, "???", 4), over=cst("st3", f'UMA SEMANA {OR("ANTES")}', 180, 92), plano="holandes", camera="varre", quando=6.63, sai="direita",
    js=lambda d: "".join(f'tl.fromTo("#cp3{n}",{{x:{(-520, 500, -90)[n % 3]},y:{(-420, 380, 760)[n % 3]},scale:2.3,rotation:{(-70, 60, 40)[n % 3]},opacity:0,transformOrigin:"50% 50%"}},{{x:0,y:0,scale:1,rotation:0,opacity:1,duration:.24,ease:"power3.in"}},{.06 + .122 * (10 - n):.3f});' for n in range(10, 3, -1))
    + slam("#st3", at(3, 6.4), -2, "c3") + fos_tremida("c3-volta", 1.03, 16)))'''),
    ("Serj joga o Toxicity na câmera", [SE(4), DA(4)],
     '''add(4, *fos_cine(4, "toxicity", fundo=floor(1010) + f'<g opacity=".8">{fos_linhas(300, 760, 330, LARANJA)}</g>', meio=ator(daron52, "d4", 150, 1130, .84, "alegre", "frente") + NOME52(152, 1134, "DARON MALAKIAN", 20),
    ator=fos_no_plano("forcada", (serj52, "alegre"), "s4", 478, 1200, 1.5, arms=False) + NOME52(500, 1160, "SERJ TANKIAN", 22),
    frente=f'<g id="mg4">' + '<g transform="translate(330,880)">' + f'<g id="ds4w">{disco("ds4", 0, 0, 128)}</g>' + capa_lp("lp4", 0, 0, 1.0, "TOXICITY", "#B5A03A", -7) + f'<g transform="translate(96,78) scale(.42) rotate(12)">{fos_mao("punho").replace(PELE, PELE_SERJ)}</g></g></g>',
    over=cst("st4", OR("TOXICITY"), 160, 132), plano="forcada", camera="empurra", quando=9.06, foco=(360, 720), entra="direita",
    js=lambda d: fos_vida("d4", "alegre", d) + osc("#d4-ar", "rotation: 12", 1.6, .18, .3) + fos_no_plano_vida("forcada", "s4", "alegre", 478, 1200, 1.5, d, .3) + jump("s4", .1, 30) + jump("d4", .64, 40) + jump("s4", .95, 24)
    + 'tl.fromTo("#mg4",{scale:.42,svgOrigin:"430 930"},{scale:.42,svgOrigin:"430 930",duration:.001},0);tl.to("#mg4",{scale:.34,duration:.26,ease:"sine.out",svgOrigin:"430 930"},1.3);tl.to("#mg4",{scale:1.62,duration:.14,ease:"power4.in",svgOrigin:"430 930"},1.56);tl.to("#mg4",{scale:1.42,duration:.3,ease:"sine.inOut",svgOrigin:"430 930"},1.7);tl.to("#ds4w",{x:-104,duration:.4,ease:"back.out(1.6)"},1.9);'
    + osc("#ds4", "rotation: 50", d, 1.2) + fos_tremida("c4-toxicity", 1.7, 20) + slam("#st4", at(4, 8.95), -3, "c4")))'''),
    ("220 mil: a pilha sobe e a câmera sobe junto", [SE(5, "surpresa"), DA(5)],
     '''add(5, *fos_cine(5, "pilha", fundo=f'<g id="gf5">' + '<rect x="-100" y="-1700" width="920" height="2900" fill="#F2C94C"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#F7DC86"/>' for x, y, r in ((90, 300, 70), (620, 80, 90), (120, -260, 60), (600, -480, 80), (160, -760, 90), (560, -1020, 60))) + floor(1000) + "</g>",
    meio='<g id="gm5">' + "".join(f'<g id="dk{k}">{ret(250 + (k * 37) % 30 - 15, 1080 - k * 46, 260, 46, ("#C0392B", "#3F7FB0", "#B5A03A", "#3E9B5A")[k % 4], 6, 5)}{ret(268 + (k * 37) % 30 - 15, 1093 - k * 46, 78, 19, CREME, 3, 2)}</g>' for k in range(38))
    + ator(serj52, "s5", 118, 1130, .46, "surpresa", "frente", arm_l=(120, None), arm_r=(-120, None)) + '<g id="tp5">' + ator(daron52, "d5", 380, -622, .8, "alegre", "frente", guitarra=False, arm_l=(140, None), arm_r=(-140, None)) + PAPEL(5, 380, -560, .72, "???", -2) + "</g></g>",
    frente='<g id="gp5">' + fos_estilhaco("lv5", [(capa_lp(f"lq{k}", 0, 0, .9, "", c), x, y, 1, r) for k, (x, y, r, c) in enumerate(((40, 200, 20, "#C0392B"), (700, -240, -24, "#3F7FB0"), (30, -760, 14, "#3E9B5A"), (690, -1200, -12, "#B5A03A")))]) + "</g>",
    over=cst("ct5b", '<span id="ct5" class="sun" style="display:inline-block;min-width:3.1em">220 MIL</span>', 124, 160) + cst("su5", "CÓPIAS EM 1 SEMANA", 304, 66), plano="aberto", camera="leve",
    js=lambda d: "".join(f'tl.to("#{c}",{{y:{y},duration:1.72,ease:"power2.inOut"}},.06);' for c, y in (("gf5", 620), ("gm5", 1500), ("gp5", 2050))) + conta("ct5", 220, .02, 1.5, " MIL")
    + "".join(f'tl.from("#dk{k}",{{y:-420,x:{(-60, 60)[k % 2]},opacity:0,duration:.18,ease:"power2.in"}},{.02 + k * .03:.2f});' for k in range(38)) + 'tl.from("#tp5",{y:-420,duration:.3,ease:"power3.in"},1.5);' + fos_tremida("c5-pilha", 1.8, 16)
    + slam("#su5", at(5, 11.87), 0, "c5") + jump("d5", 1.95, 50) + jump("d5", 2.32, 40) + blink("d5", 2.2)))'''),
    ("o telefone gigante toca", [SE(6, "surpresa", "tres_quartos"), DA(6, "surpresa", "tres_quartos")],
     '''add(6, *fos_cine(6, "telefone", fundo=fos_fundo(6, "parede_creme"), meio=ator(serj52, "s6", 128, 1010, .62, "surpresa", "tres_quartos", antes="neutra") + ator(daron52, "d6", 312, 1006, .62, "surpresa", "tres_quartos", antes="neutra", guitarra=False),
    frente=ret(-300, 1130, 1500, 500, "#8A5A30", 9, 0) + PAPEL(6, 180, 1176, .62, "???", -4) + '<g transform="translate(520,1000)"><g id="tz6">' + re.sub(r'<g id="te6t">.*?</g>', "", TELEFONE(6, 0, 0, 1.6)) + "</g></g>", over=cst("st6", OR("TRIIIM!"), 170, 150),
    plano="holandes", camera="dolly", quando=14.44, foco=(500, 940),
    js=lambda d: fos_vida("s6", "neutra", d) + fos_vida("d6", "neutra", d, None, .2) + fos_reage("s6", 1.56) + fos_reage("d6", 1.64) + slam("#st6", 1.6, -4, "c6") + ''
    + 'tl.to("#tz6",{rotation:4,y:-14,duration:.045,repeat:15,yoyo:true},1.62);tl.to("#te6f",{y:-34,rotation:-8,duration:.09,repeat:7,yoyo:true,ease:"sine.out",transformOrigin:"50% 100%"},1.62);' + fos_tremida("c6-telefone", 1.62, 14) + jump("s6", 1.64, 46) + jump("d6", 1.74, 46)))'''),
    ("número 1: o troféu enorme visto do chão", [SE(7), DA(7)],
     '''add(7, *fos_cine(7, "numero1", fundo=raios("ry7", 360, 760, ("#E8742A", "#F0924E")) + floor(1160), ator=fos_no_plano("contra", (serj52, "alegre"), "s7", 118, 1300, 1.12, arm_l=(150, None), arm_r=(-150, None)) + fos_no_plano("contra", (daron52, "alegre"), "d7", 606, 1300, 1.12, guitarra=False, arm_l=(150, None), arm_r=(-150, None)),
    frente='<g id="tw7">' + TROFEU(7, 362, 1130, 2.0) + "</g>" + PAPEL(7, 362, 1195, .7, "???", -3) + "".join(f'<g transform="translate({(k * 97) % 700 + 10},{(k * 211) % 1150 + 40}) rotate({k * 41 % 180})"><g class="cf7"><rect x="-13" y="-7" width="26" height="14" fill="{(AMARELO, VERMELHO, AZUL, CREME)[k % 4]}" stroke="{INK}" stroke-width="3"/></g></g>' for k in range(26)),
    over=cst("st7", f'{OR("Nº 1")} DA BILLBOARD', 170, 104), plano="contra", camera="empurra", quando=15.97,
    js=lambda d: RJ(7, d) + fos_no_plano_vida("contra", "s7", "alegre", 118, 1300, 1.12, d) + fos_no_plano_vida("contra", "d7", "alegre", 606, 1300, 1.12, d, .2) + 'tl.fromTo("#tw7",{y:900},{y:0,duration:.34,ease:"power4.in"},.47);' + fos_tremida("c7-numero1", .81, 22)
    + 'tl.fromTo(".cf7",{opacity:0},{opacity:0,duration:.001},0);tl.set(".cf7",{opacity:1},.81);tl.fromTo(".cf7",{y:-420},{y:260,duration:1.2,ease:"power1.out"},.81);' + slam("#st7", .84, -3, "c7") + "".join(jump(p, t, 60) for p, t in (("s7", .84), ("d7", .92), ("s7", 1.26), ("d7", 1.36)))))'''),
    ("no mesmo dia: a sala escura, a banda de costas, a luz da TV", [SE(8, "preocupada"), DA(8, "preocupada")],
     '''add(8, *fos_cine(8, "onze", fundo='<rect x="-90" y="-90" width="900" height="1500" fill="#23222F"/><rect x="-90" y="1000" width="900" height="420" fill="#1A1923"/>' + _p("M-90,1000 H820", sw=6), meio=calpage("cl8", 360, 480, 1.25, "SET 2001", "11", 250, "#4A5568") + calpage("cm8", 360, 480, 1.25, "SET 2001", "10", 250)
    + '<path id="lz8" d="M800,640 L-90,860 V1400 H800Z" fill="#7FA6C9" opacity=".2"/>', ator=_fos_sombra_chao(250, 1130, 90) + _fos_sombra_chao(470, 1130, 90) + ator(serj52, "s8", 250, 1130, .72, "preocupada", "frente", costas=True, mustache=None) + ator(daron52, "d8", 470, 1130, .72, "preocupada", "frente", costas=True, guitarra=False),
    frente=PAPEL(8, 360, 1195, .42, "???", 3), over="", plano="aberto", camera="leve",
    js=lambda d: osc("#s8-b", "scaleY: 1.014", d, 1.9, 0, 'svgOrigin: "0 0"') + osc("#d8-b", "scaleY: 1.014", d, 2, 0, 'svgOrigin: "0 0"') + 'tl.to("#cm8",{scaleY:0,transformOrigin:"50% 0%",duration:.3,ease:"power3.in"},.4);tl.to("#lz8",{opacity:.42,duration:.22,repeat:7,yoyo:true,ease:"sine.inOut"},.2);tl.to("#s8-head",{y:14,rotation:-4,duration:.7,ease:"sine.inOut"},1.0);tl.to("#d8-head",{y:14,rotation:4,duration:.7,ease:"sine.inOut"},1.15);' + fos_tremida("c8-onze", .99, 6)), dark=True)'''),
    ("por cima do ombro do Censor: os agentes e as torres", [CE(9, "neutra")],
     '''add(9, *fos_cine(9, "rede", fundo=floor(900) + "".join(TORRE(f"9{k}", x, y, s) for k, (x, y, s) in enumerate(((90, 896, .95), (330, 880, .75), (610, 896, 1.05)))), meio=AGENTE("a9", 300, 1050, .74) + AGENTE("b9", 470, 1070, .78) + AGENTE("e9", 640, 1100, .84),
    frente=_fos_escurece(ator(censor52, "c9", 110, 1700, 2.15, "neutra", "frente", costas=True, carimbo=False, arm_r=(-150, carimbo52("NÃO", .8))), .62) + NOME52(560, 1160, "O CENSOR", 26) + PAPEL(9, 560, 1236, .5, "???", 3),
    over=cst("st9", f'A MAIOR REDE DE {OR("RÁDIOS")}', 180, 74), plano="ombro", camera="varre", quando=21.04,
    js=lambda d: osc("#c9", "y: -6", d, 1.4) + "".join(f'tl.from("#{p}",{{y:-1300,duration:.24,ease:"power3.in"}},{t});' for p, t in (("a9", .3), ("b9", .5), ("e9", .7))) + fos_tremida("c9-rede", .54, 8) + fos_tremida("c9-rede", .94, 12) + slam("#st9", at(9, 20.66), -2, "c9")
    + "".join(osc(f"#to9{k}", "y: -6", d, .6 + .1 * k) for k in range(3)) + 'tl.fromTo("#c9-ar",{y:520},{y:0,duration:.2,ease:"power4.in"},2.56);' + fos_tremida("c9-rede", 2.76, 14)))'''),
    ("1.100 torres vistas de cima, apagando em onda", [],
     '''add(10, *fos_cine(10, "torres", fundo='<rect x="-90" y="-90" width="900" height="600" fill="#A9D3E0"/>' + '<rect x="-90" y="480" width="900" height="980" fill="#7FA58F"/>' + _p("M-90,480 H820", sw=6), meio="".join(TORRE(f"10{r}{c}", 360 + (c - (2 + r % 2) / 2) * (150 + r * 62), 560 + r * r * 34 + r * 48, .36 + r * .2, True) for r in range(5) for c in range(3 + r % 2)),
    frente=PAPEL(10, 360, 1180, .6, "???", 2), over=cst("ct10b", '<span id="ct10" class="sun" style="display:inline-block;min-width:1.95em">1.100</span> RÁDIOS', 160, 116), plano="plongee", camera="recua", quando=22.98, sai="baixo",
    js=lambda d: conta("ct10", 1100, .1, 1.0) + slam("#ct10b", .04, 0, "c10") + "".join(BATE(f"#to10{r}{c}x", round(1.62 + r * .2 + c * .05, 2)) + osc(f"#to10{r}{c}", "y: -5", 1.6, .4 + .07 * c) for r in range(5) for c in range(3 + r % 2)) + "".join(fos_tremida("c10-torres", round(1.76 + r * .2, 2), 7) for r in range(5))))'''),
    ("o Censor carimba a lista das 160 músicas", [P("censor52", "p11", "vilao", "frente", "manda não tocar")],
     '''add(11, *fos_emenda(11, NA_CAMADA(m_cine(11, "lista", "pautado", [(censor52, "vilao")], carimbo=f'{OR("160+")} MÚSICAS', quando=25.6, impacto=26.68, acao="carimbar", camera="crash", texto_mao=""), "mx", LISTA(11, 585, 330, 9, 250, 560, .95)), entra="baixo"))'''),
    ("dentro da lista: o nome deles circulado", [],
     '''add(12, *fos_cine(12, "nela", meio='<rect x="-200" y="-200" width="1120" height="1700" fill="#8A5A30"/>' + LISTA(12, 360, 330, 7, 660, 900, 1.0, 2), frente=PAPEL(12, 560, 1200, .7, "???", -4)
    + '<g id="lp12"><g transform="translate(700,760) rotate(38)">' + _p("M-22,0 H22 V-420 H-22Z", fill=VERMELHO, sw=8) + _p("M-22,0 L0,54 L22,0Z", fill="#E8C79A", sw=7) + "</g></g>", over=cst("st12", f'ESTAVA {OR("NELA")}', 150, 132), plano="holandes", camera="empurra", quando=28.81, foco=(360, 650),
    js=lambda d: 'tl.fromTo("#el12",{strokeDasharray:1700,strokeDashoffset:1700},{strokeDashoffset:0,duration:.5,ease:"power2.inOut"},.75);tl.fromTo("#lp12",{x:260,y:260},{x:40,y:-20,duration:.4,ease:"power3.out"},.3);tl.to("#lp12",{keyframes:[{x:-260,y:-120},{x:-560,y:-60},{x:-300,y:20},{x:30,y:-40}],duration:.5,ease:"none"},.75);tl.to("#lp12",{x:420,y:300,duration:.3,ease:"power3.in"},1.4);' + slam("#st12", 1.08, -3, "c12") + fos_tremida("c12-nela", 1.25, 16)))'''),
    ("a ironia: o papel vira e mostra Suicide", [SE(13, "surpresa"), DA(13, "surpresa")],
     '''add(13, *fos_cine(13, "ironia", fundo=fos_fundo(13, "parede_noite"), meio=PAPEL("13b", 360, 560, 1.95, "SUICIDE") + PAPEL(13, 360, 560, 1.95, "???"), ator=ator(serj52, "s13", 150, 1500, 1.35, "surpresa", "frente", antes="neutra", look=(7, -9)) + ator(daron52, "d13", 580, 1500, 1.35, "surpresa", "frente", antes="neutra", guitarra=False, look=(-7, -9)),
    over=cst("st13", f'O TÍTULO {OR("ANTES")}', 170, 104), plano="perto", camera="dolly", quando=31.6, foco=(360, 600),
    js=lambda d: fos_vida("s13", "neutra", d) + fos_vida("d13", "neutra", d, None, .3) + fos_reage("s13", 2.0) + fos_reage("d13", 2.1) + slam("#st13", at(13, 30.7), -2, "c13") + osc("#pp13", "y: -9", 1.9, .95) + TROCA("#pp13", "#pp13b", 2.14)))'''),
    ("a tesoura gigante vem da câmera e corta no meio", [],
     '''add(14, *fos_cine(14, "corte", fundo=fos_fundo(14, "parede_noite"), meio=MEIO(14, -1, 352, 560, 1.95, "SUI") + MEIO(14, 1, 368, 560, 1.95, "CIDE") + f'<g id="in14">{PAPEL("14b", 360, 560, 1.95, "SUICIDE")}</g>', frente=TESOURA(14, 360, 900, 2.7),
    over=cst("st14", f'CORTARAM NO {OR("MEIO")}', 170, 104), plano="forcada", camera="empurra", quando=33.75,
    js=lambda d: 'tl.fromTo("#te14",{y:210},{y:120,duration:.55,ease:"sine.out"},0);tl.fromTo("#te14a",{rotation:0},{rotation:-20,svgOrigin:"0 8",duration:.5,ease:"sine.inOut"},.05);tl.fromTo("#te14b",{rotation:0},{rotation:20,svgOrigin:"0 8",duration:.5,ease:"sine.inOut"},.05);tl.to("#te14",{y:-70,duration:.16,ease:"power4.in"},.91);tl.to("#te14a,#te14b",{rotation:0,duration:.12,ease:"power4.in",svgOrigin:"0 8"},.95);'
    + 'tl.fromTo("#me14,#md14",{opacity:0},{opacity:0,duration:.001},0);tl.set("#in14",{opacity:0},1.07);tl.set("#me14,#md14",{opacity:1},1.07);tl.to("#me14",{x:-20,rotation:-6,duration:.4,ease:"back.out(2.4)"},1.07);tl.to("#md14",{x:20,rotation:6,duration:.4,ease:"back.out(2.4)"},1.07);tl.to("#te14",{y:480,duration:.34,ease:"power2.in"},1.3);' + fos_tremida("c14-corte", 1.07, 24) + slam("#st14", 1.02, -2, "c14")))'''),
    ("as metades viram Chop Suey", [],
     '''add(15, *fos_cine(15, "vira", fundo=raios("ry15", 360, 560, ("#7A4FA0", "#8E63B4")) + floor(1040), ator='<ellipse id="gs15" cx="360" cy="1120" rx="190" ry="20" fill="#1b1424" opacity=".25"/><g id="gx15">' + MEIO("15n", -1, 336, 560, 1.68, "CHOP") + MEIO("15n", 1, 384, 560, 1.68, "SUEY!") + MEIO(15, -1, 336, 560, 1.68, "SUI") + MEIO(15, 1, 384, 560, 1.68, "CIDE") + "</g>",
    frente=fos_estilhaco("nt15", [(nota(f"nq{k}", 0, 0, 1.7, c, k % 2 == 0), x, y, 1, r) for k, (x, y, r, c) in enumerate(((120, 860, -10, LARANJA), (610, 830, 12, AZUL), (360, 1190, 4, VERDE)))]), over=cst("st15", f'VIROU {OR("CHOP SUEY!")}', 170, 110), plano="medio", camera="orbita", quando=35.6, foco=(360, 560),
    js=lambda d: RJ(15, d) + 'tl.fromTo("#me15",{rotation:-6},{rotation:-6,duration:.001},0);tl.fromTo("#md15",{rotation:6},{rotation:6,duration:.001},0);' + TROCA("#me15", "#me15n", .89, .12) + TROCA("#md15", "#md15n", 1.18, .12) + fos_tremida("c15-vira", .89, 12) + fos_tremida("c15-vira", 1.18, 20) + slam("#st15", 1.14, -2, "c15")
    + "".join(f'tl.fromTo("#nt15{k}",{{scale:0,transformOrigin:"50% 50%"}},{{scale:1.2,duration:.24,ease:"back.out(2.4)"}},{1.2 + .06 * k:.2f});' for k in range(3))))'''),
    ("a cancela da gravadora abre por cima da câmera", [],
     '''add(16, *fos_cine(16, "cancela", fundo='<rect x="-90" y="-90" width="900" height="1300" fill="#A9D3E0"/>' + rua(1060), meio=fos_deforma(predio(250, 1060, 400, 640, "#8FA3AE", (3, 4), ((0, 1), (2, 2))), lambda x, y: (450 + (x - 450) * (1.25 - .55 * (1060 - y) / 640), y)) + ret(306, 500, 290, 80, INK, 6, 6) + txt(451, 562, "GRAVADORA", 66, AMARELO),
    ator=PAPEL(16, 222, 900, 1.1, "CHOP SUEY!", -4), frente=ret(18, 1010, 84, 400, "#4A4A52", 9, 8) + circ(60, 1040, 24, VERMELHO, 7) + '<g transform="translate(60,1040)"><g id="bar16">' + ret(-24, -30, 900, 60, CREME, 9, 8) + "".join(ret(60 + k * 170, -30, 86, 60, VERMELHO, 7, 0) for k in range(5)) + circ(0, 0, 20, INK, 4) + "</g></g>",
    over=cst("st16", f'PRO SINGLE {OR("PASSAR")}', 170, 106), plano="contra", camera="varre", quando=37.05, sai="esquerda",
    js=lambda d: osc("#pp16", "y: -10", .9, .3) + 'tl.fromTo("#bar16",{rotation:0},{rotation:5,duration:.14,ease:"sine.out",svgOrigin:"0 0"},.76);tl.to("#bar16",{rotation:-74,duration:.34,ease:"power4.in",svgOrigin:"0 0"},.9);tl.to("#bar16",{rotation:-68,duration:.3,ease:"sine.inOut",svgOrigin:"0 0"},1.24);tl.to("#pp16",{x:-30,rotation:-10,duration:.16,ease:"sine.out"},1.2);tl.to("#pp16",{x:560,rotation:6,duration:.6,ease:"power3.in"},1.36);' + slam("#st16", 1.3, -2, "c16")))'''),
    ("tiraram do ar: o carimbo na cara", [P("censor52", "p17", "vilao", "frente", "tira do ar")],
     '''add(17, *fos_emenda(17, NA_CAMADA(PELE52(m_cine(17, "doar", "pautado", [(censor52, "vilao")], carimbo=f'TIRARAM DO {OR("AR")}', quando=39.12, impacto=39.07, plano="forcada", camera="rampa", mao="carimbo", texto_mao="PROIBIDO", menor=.8), PELE_CENSOR), "mx", PAPEL(17, 556, 1172, .55, "CHOP SUEY!", 5)), entra="esquerda"))'''),
    ("o papel proibido vira a tela do clipe", [SE(18), DA(18)],
     '''add(18, *fos_cine(18, "video", fundo=fos_fundo(18, "parede_noite"), meio=TELA(18, 360, 690, 610, 540) + PAPEL(18, 360, 690, 1.95, "CHOP SUEY!", -3) + SELO(18, 360, 800, 1.45, -9, fundo=True), frente=multidao("mu18", 1330, 9),
    over=cst("st18", f'1º VÍDEO DE {OR("METAL")}', 160, 108), plano="medio", camera="empurra", quando=42.66, foco=(360, 690), sai="dentro",
    js=lambda d: TROCA("#pp18", "#vd18", .97, .14) + osc("#pp18", "rotation: 2", .7, .35) + 'tl.to("#se18",{y:420,x:-90,rotation:-60,duration:.5,ease:"power2.in"},.97);tl.set("#se18",{opacity:0},1.47);' + fos_tremida("c18-video", .97, 16) + fos_vida("s18", "alegre", d) + fos_vida("d18", "alegre", d, None, .2) + gira("#rt18", d, 40) + multidao_js("mu18", d)
    + "".join(jump(p, t, 40) for p, t in (("s18", 1.4), ("d18", 1.6), ("s18", 1.9), ("d18", 2.1), ("s18", 2.4))) + slam("#st18", at(18, 42.5), -2, "c18")))'''),
    ("dentro do clipe: 1 bilhão, e o PROIBIDO cai em pedaços", [SE(19), DA(19)],
     '''add(19, *fos_cine(19, "bilhao", fundo=raios("ry19", 360, 640, ("#C0392B", "#D65A4A")) + floor(1120, True), ator=fos_no_plano("contra", (serj52, "alegre"), "s19", 190, 1210, 1.2, arm_l=(150, None), arm_r=(-140, "mic")) + fos_no_plano("contra", (daron52, "alegre"), "d19", 545, 1210, 1.2),
    frente=multidao("mu19", 1310, 9) + g("qa19", _p("M-150,-50 H12 L-14,-18 L16,12 L-10,50 H-150Z", fill="#E9A79F", sw=6) + txt(-72, 31, "PROI", 88, VERMELHO), 360, 780, 1.8, -8) + g("qb19", _p("M12,-50 H150 V50 H-10 L16,12 L-14,-18Z", fill="#E9A79F", sw=6) + txt(80, 31, "BIDO", 88, VERMELHO), 360, 780, 1.8, -8),
    over=cst("st19", OR("1 BILHÃO"), 160, 190) + cst("su19", "DE VISUALIZAÇÕES", 372, 70), plano="contra", camera="contra", quando=43.95, entra="dentro",
    js=lambda d: RJ(19, d) + multidao_js("mu19", d) + fos_no_plano_vida("contra", "s19", "alegre", 190, 1210, 1.2, d) + fos_no_plano_vida("contra", "d19", "alegre", 545, 1210, 1.2, d, .2) + slam("#st19", .2, -3, "c19") + slam("#su19", .72, 0, "c19") + fos_tremida("c19-bilhao", .4, 24)
    + 'tl.to("#qa19",{x:-260,y:420,rotation:-80,duration:.8,ease:"power2.in"},.4);tl.to("#qb19",{x:260,y:420,rotation:80,duration:.8,ease:"power2.in"},.4);tl.set("#qa19,#qb19",{opacity:0},1.2);' + "".join(jump(p, t, 60) for p, t in (("s19", .42), ("d19", .5), ("s19", .84), ("d19", .94), ("s19", 1.26), ("d19", 1.34)))))'''),
    ("você, de costas, vendo o clipe pela primeira vez", [SE(20), DA(20)],
     '''add(20, *fos_cine(20, "lembra", fundo=fos_fundo(20, "parede_roxa"), meio=ret(130, 900, 460, 160, "#6B4527", 8, 6) + TELA(20, 360, 660, 500, 440) + NOME52(360, 990, "2001", 24), ator='<path id="lz20" d="M120,880 H600 L820,1400 H-100Z" fill="#F2C94C" opacity=".16"/>',
    frente=_fos_escurece(DE_COSTAS(lambda: person("v20", 236, 1765, 1.5, body="moletom", color="#2FA39A", hairk="curto", hairc="#3A2A20") + person("w20", 510, 1795, 1.5, body="camiseta", color="#E8742A", hairk="topete", hairc="#1E1916")), .66) + PAPEL(20, 600, 1200, .42, "CHOP SUEY!", 4),
    over=cst("st20", f'VOCÊ {OR("LEMBRA")} ONDE ESTAVA?', 180, 72), plano="ombro", camera="recua", quando=46.87,
    js=lambda d: slam("#st20", at(20, 45.6), -2, "c20") + fos_vida("s20", "alegre", d) + fos_vida("d20", "alegre", d, None, .2) + gira("#rt20", d, 40) + 'tl.to("#lz20",{opacity:.3,duration:.19,repeat:15,yoyo:true,ease:"sine.inOut"},0);' + "".join(f'tl.to("#{p}-head",{{y:{y},duration:.19,repeat:15,yoyo:true,ease:"sine.inOut"}},0);' for p, y in (("v20", 14), ("w20", -14)))
    + "".join(jump(p, round(.2 + k * .38, 2), 34) for k, p in enumerate(("s20", "d20", "s20", "d20", "s20", "d20", "s20")))))'''),
    ("o Censor pego no flagra, visto de cima", [CE(21, "surpresa")],
     '''add(21, *fos_cine(21, "flagra", fundo='<rect x="-90" y="-90" width="900" height="1500" fill="#23222F"/>' + '<ellipse id="fo21" cx="360" cy="960" rx="350" ry="270" fill="#F2E3B0"/>', meio='<path id="cn21" d="M250,-90 H470 L700,960 H20Z" fill="#F2E3B0" opacity=".28"/>', ator=fos_no_plano("plongee", (censor52, "surpresa"), "c21", 380, 1130, 1.62, carimbo=False, antes="vilao", arm_l=(38, None), arm_r=(-38, None)) + PAPEL(21, 262, 1130, .68, "CHOP SUEY!", -12) + SELO(21, 266, 1150, .5, -20, fundo=True),
    over=cst("st21", f'OU {OR("DESCOBRIU")} AGORA?', 120, 88), plano="plongee", camera="crash", quando=49.08, foco=(370, 700), forca=.25,
    js=lambda d: 'tl.fromTo("#fo21,#cn21",{opacity:0},{opacity:0,duration:.001},0);tl.set("#fo21",{opacity:1},.3);tl.set("#cn21",{opacity:.28},.3);' + fos_reage("c21", .42) + fos_no_plano_vida("plongee", "c21", "neutra", 380, 1130, 1.62, d, .5) + slam("#st21", .3, 2, "c21") + 'tl.to("#c21",{x:9,duration:.05,repeat:13,yoyo:true},.72);' + fos_tremida("c21-flagra", 1.46, 14) + 'tl.to("#pp21",{scale:1.14,transformOrigin:"50% 50%",duration:.14,repeat:3,yoyo:true,ease:"sine.inOut"},1.46);'), dark=True)'''),
    ("comenta aqui: o dedo do Serj aponta para você", [P("serj52", "p22", "alegre", "frente", "chama quem assiste")],
     '''add(22, *NA_CAMADA(PELE52(m_cine(22, "comenta", "pautado", [(serj52, "alegre")], carimbo=f'{OR("COMENTA")} AQUI', quando=50.72, impacto=51.0, plano="forcada", camera="leve", mao="dedo", menor=.8), PELE_SERJ), "mx", PAPEL(22, 580, 1190, .62, "CHOP SUEY!", 4)))'''),
    ("loop: a capa outra vez, com o carimbo quebrado", [SE(23), DA(23), CE(23)],
     '''add(23, *fos_cine(23, "loop", *CAPA(23, True), over=TITULO(23) + big("pg23", f'MANDA PRO AMIGO<br>QUE GRITA<br>{OR("WAKE UP!")}', 262, 88, "opacity:0") + cst("sg23", f'SEGUE A {OR("FAIXA OCULTA")}', 150, 60, "opacity:0"), plano="medio", camera="recua", quando=53.47, foco=(360, 860),
    js=lambda d: 'tl.set("#ci23",{opacity:0},.5);tl.set("#cq23",{opacity:1},.5);tl.fromTo("#tt23",{opacity:0},{opacity:0,duration:.001},0);tl.fromTo("#pg23",{opacity:1},{opacity:1,duration:.001},0);tl.to("#sg23",{opacity:1,duration:.15},.1);tl.fromTo("#cq23",{y:-420},{y:0,duration:.3,ease:"power2.in"},.5);' + fos_tremida("c23-loop", .8, 16)
    + f'tl.to("#pg23,#sg23",{{opacity:0,duration:.1}},{d - .42:.2f});tl.to("#tt23",{{opacity:1,duration:.1}},{d - .34:.2f});tl.to("#fx23,#mx23,#ax23,#px23",{{scale:1,x:0,y:0,duration:.36,ease:"sine.inOut",overwrite:"auto"}},{d - .38:.2f});'
    + fos_vida("s23", "alegre", d) + fos_vida("d23", "alegre", d, None, .2) + fos_vida("c23", "neutra", d, None, .1) + osc("#tr23", "y: -7", d, .8) + jump("s23", 1.3, 40) + jump("d23", 1.5, 40) + jump("s23", 1.9, 60) + jump("d23", 1.95, 60)))'''),
]


def resposta():
    return {"comum": COMUM, "observacoes": "O papel com o título atravessa o vídeo e vira a tela do clipe na cena 18.", "cenas": [
        {"indice": i, "resumo": r, "objeto_central": True, "personagens": p, "codigo": c} for i, (r, p, c) in enumerate(CENAS)]}
