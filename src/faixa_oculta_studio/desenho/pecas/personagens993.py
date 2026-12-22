# Ponte entre o kit e a linguagem de cinema (personagens995.py). Cria só o que o kit não tiver; no kit antigo do Mac
# quase nada daqui entra, porque lá estas funções já existem (e as peças 996 em diante valem por cima).

try:
    HAND
except NameError:
    HAND = globals().get("PELE", "#F2C9A1")
try:
    tw
except NameError:
    def tw(sel, frm, to, t):
        return f'tl.fromTo("{sel}",{frm},{to},{t});'
try:
    blink
except NameError:
    def blink(pid, *ts):
        return "".join(f'tl.to("#{pid}-eyes",{{scaleY:.08,duration:.05,transformOrigin:"50% 50%"}},{t});tl.to("#{pid}-eyes",{{scaleY:1,duration:.07}},{t + .09:.2f});' for t in ts)
try:
    sil
except NameError:
    def sil(svg, c="#3a3440"):
        return re.sub(r'fill="#[0-9A-Fa-f]{3,6}"', f'fill="{c}"', svg)
try:
    walk
except NameError:
    def walk(pid, d, t0=0):
        return osc(f"#{pid}", "y: -9", d, .34, t0)
try:
    passos
except NameError:
    def passos(pid, d, h=34):
        return "".join(jump(pid, round(.05 + .42 * k, 2), h) for k in range(max(1, int((d - .1) / .42))))
try:
    multidao
except NameError:
    def multidao(pid, y=1300, n=9):
        """Plateia de costas, em silhueta, na frente do quadro."""
        return "".join(f'<g id="{pid}{k}" class="{pid}">' + _p(f"M{x - 66},{y + 60} C{x - 60},{y - 70} {x + 60},{y - 70} {x + 66},{y + 60}Z", fill="#2B2530", sw=5) + circ(x, y - 84 - (k % 3) * 14, 40, "#2B2530", 5) + "</g>"
                       for k, x in enumerate(range(-10, 740, max(1, 740 // n))))

    def multidao_js(pid, d):
        return "".join(osc(f"#{pid}{k}", f"y: -{12 + k % 3 * 5}", d, .5 + .08 * (k % 4)) for k in range(9))
try:
    fos_chuva
except NameError:
    def fos_chuva(pid, x0, y0, x1, y1, passo=52, per=120):
        gotas = "".join(f"M{x},{y} l-9,34 " for j, x in enumerate(range(x0, x1, passo)) for y in range(y0 - per + (j * 47) % per, y1, per))
        return f'<g id="{pid}"><path d="{gotas}" stroke="#DCE8F2" stroke-width="4" stroke-linecap="round" opacity=".6"/></g>'

    def fos_chuva_js(pid, d, per):
        return f'tl.fromTo("#{pid}",{{y:0}},{{y:{per},duration:.28,repeat:{max(0, math.ceil(d / .28) - 1)},ease:"none"}},0);'

# ---------- cenários e objetos do kit próprio (no Mac valem os da 996) ----------
FOS_PAREDES = {"parede_creme": "#E3C9A0", "parede_verde": "#7FA58F", "parede_noite": "#3A4266", "parede_roxa": "#6B4F86", "parede_vermelha": "#A8433D"}
FOS_FUNDOS = {**{k: None for k in FOS_PAREDES}, "rua_dia": None, "rua_chuva": None}


def fos_fundo(i, nome):
    if nome in ("rua_dia", "rua_chuva"):
        noite = nome == "rua_chuva"
        return f'<rect x="-60" y="-60" width="{W + 120}" height="{H + 120}" fill="{"#2E3650" if noite else "#A9D3E0"}"/>' + rua(CHAO, noite)
    listra = "".join(f'<rect x="{x}" y="-60" width="44" height="{CHAO + 80}" fill="#000" opacity=".05"/>' for x in range(-60, W + 60, 88))
    return (f'<rect x="-60" y="-60" width="{W + 120}" height="{CHAO + 80}" fill="{FOS_PAREDES[nome]}"/>' + listra
            + _p(f"M-60,{CHAO - 34} H{W + 60} V{CHAO} H-60Z", fill="#8A5A30", sw=5) + floor(CHAO))


try:
    FOS_OBJETOS
except NameError:
    FOS_OBJETOS = {  # nome -> (desenho, caixa x y largura altura na escala 1, fica no chão?)
        "disco": (lambda p, a="FAIXA", b="OCULTA": disco(p, 0, 0, 200, a, b), (-204, -204, 408, 408), False),
        "lp": (lambda p, a="": capa_lp(p, 0, 0, 1.0, a), (-124, -124, 248, 248), False),
        "calendario": (lambda p, a="", topo="ANO": calpage(p, 0, 0, 1.0, topo, str(a)), (-120, -146, 240, 280), False),
        "ano": (lambda p, a="": calpage(p, 0, 0, 1.0, "ANO", str(a), 230, "#2E6E74"), (-120, -146, 240, 280), False),
        "ideia": (lambda p: bulb(p, 0, 0), (-186, -186, 372, 320), False),
        "duvida": (lambda p: qmark(p, 0, 0), (-60, -100, 120, 180), False),
        "fita": (lambda p, a="DEMO": cassete(p, 0, 0, 1.0, 0, a), (-164, -104, 328, 208), False),
        "notas": (lambda p: f'<g id="{p}">' + notas(p + "n", -50, 50) + "</g>", (-130, -190, 300, 290), False),
        "cadeado": (lambda p: cadeado(p, 0, 0), (-70, -120, 140, 200), False),
        "papel": (lambda p, a="PROCESSO": papel(p, 0, 0, 1.0, a), (-66, -88, 132, 176), False),
        "celular": (lambda p, a="": celular(p, 0, 0, 1.0, "#8FD3E8", a), (-74, -134, 148, 268), False),
        "tv": (lambda p: camera_tv(p, 0, 0), (-130, -130, 260, 260), False),
        "cartaz": (lambda p, a="CADÊ", b="?": cartaz(p, 0, 0, 1.0, a, b), (-120, -160, 240, 320), False),
        "alto_falante": (lambda p: alto_falante(p, 0, 0), (-90, -120, 180, 240), False),
        "carimbo": (lambda p: fos_carimbo_obj(p), (-88, -196, 176, 214), False),
        "contrato": (lambda p: fos_contrato_obj(p), (-108, -144, 216, 288), False),
    }
    FOS_GENTE = {"pessoa": lambda p, x, y, s, f: person(p, x, y, s, body="camiseta", color="#2FA39A", flip=f)}

    def fos_objeto(pid, objeto, x, y, larg, alt):
        """Objeto do kit encaixado numa caixa (centro em x, y), sempre inteiro e no maior tamanho que couber."""
        nome, args = objeto[0], objeto[1:]
        if nome not in FOS_OBJETOS:
            raise ValueError(f"objeto desconhecido: {nome}")
        desenho, (bx, by, bw, bh), chao = FOS_OBJETOS[nome]
        e = min(larg / bw, alt / bh, 2.6)
        cy = min(y + alt / 2, CHAO + 70 * _mk()) - bh * e / 2 if chao else y
        return (f'<g transform="translate({x - (bx + bw / 2) * e:.0f},{cy - (by + bh / 2) * e:.0f}) scale({e:.3f})">'
                f'<g id="{pid}">{desenho(pid + "d", *args)}</g></g>')

    def _fos_objeto_js(pid, objeto, d):
        return pop(f"#{pid}", .04) + osc(f"#{pid}", "y: -14", d, .8, .42)

    def m_cena(i, apelido, fundo="pautado", atores=(), objeto=None, carimbo="", quando=None, nomes=(), gente=None, perto=False,
               lado="esquerda", canto=None, poses=(), chuva=False):
        """Os outros formatos (16:9, 1:1, 4:5) continuam com os moldes simples."""
        f = fundo if fundo in MOLDE_FUNDOS else "pautado"
        obj = objeto if objeto and objeto[0] in MOLDE_OBJETOS else None
        if len(atores) == 2:
            return m_dupla(i, apelido, atores[0], atores[1], carimbo, quando, nomes, f)
        if len(atores) == 1 and not obj:
            return m_personagem(i, apelido, atores[0], carimbo, quando, (list(nomes) + [""])[0], f)
        return m_objeto(i, apelido, obj or ("notas",), carimbo, quando, f, atores[0] if atores else None)
