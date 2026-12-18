# Formatos do Faixa Oculta Studio (módulo 6). O 9:16 é o padrão e não muda nada aqui.
# Nos outros formatos o cabeçalho do build chama fos_formato("youtube" | "quadrado" | "feed45") logo depois de
# carregar o kit: muda W, H (tamanho da composição), TOP (carimbo), CHAO, e troca floor() e R() por versões que
# cobrem o quadro inteiro. As medidas são as mesmas de faixa_oculta_studio/desenho/formatos.py.

FOS_LAYOUTS = {  # nome: (largura, altura, chão, topo do carimbo, fim da faixa da legenda)
    "reels": (720, 1280, 905, 168, 1110),
    "youtube": (1280, 720, 520, 56, 650),
    "quadrado": (1080, 1080, 770, 96, 950),
    "feed45": (1080, 1350, 960, 130, 1180),
}
FOS_FORMATO = "reels"
CHAO = 905
FOS_LEGENDA_FIM = 1110


def fos_formato(nome):
    global W, H, TOP, CHAO, FOS_FORMATO, FOS_LEGENDA_FIM, floor, R, GRAIN, CSS
    if nome not in FOS_LAYOUTS:
        raise ValueError(f"formato desconhecido: {nome}")
    W, H, CHAO, TOP, FOS_LEGENDA_FIM = FOS_LAYOUTS[nome]
    FOS_FORMATO = nome
    if nome == "reels":
        return
    CSS = CSS.replace("width:720px; height:1280px", f"width:{W}px; height:{H}px")
    GRAIN = GRAIN.replace("viewBox=\"0 0 720 1280\"", f'viewBox="0 0 {W} {H}"')

    def floor(y=None, dark=False):  # o mesmo chão de tábuas do tela_cheia.py, de ponta a ponta do quadro
        y = CHAO if y is None or y == 905 else y
        if dark:
            s = _fos_tabuas(y, ("#4A3550", "#3D2C47", "#553C58"), "#241a2e")
        else:
            s = _fos_tabuas(y, ("#C98F56", "#BC8049", "#D49B62"), "#8A5A30", ("#A8433D", "#F2C94C", "#2E6E74"))
        return s + _p(f"M-40,{y} C{W * .25:.0f},{y - 6} {W * .72:.0f},{y + 8} {W + 40},{y - 2}", sw=6)

    R = lambda n, a, b: raios(f"ry{n}", W // 2, int(H * .47), (a, b), 18, R=int(max(W, H) * 1.05)) + floor()  # noqa: E731


def _fos_tabuas(y, cols, linha, tapete=None):
    """Tábuas com ponto de fuga no meio do quadro e tapete oval (como _tabuas do kit, para qualquer W e H)."""
    vx, vy, yb = W / 2, y - 420 * H / 1280, H + 50
    px = lambda xb, yy: vx + (xb - vx) * (yy - vy) / (yb - vy)  # noqa: E731
    passo = 136 * W / 720 if W > 720 else 136
    xs, x = [], vx - passo / 2
    while x > -W * 1.4:
        x -= passo
    while x < W * 2.4:
        xs.append(x)
        x += passo
    s = f'<rect x="-40" y="{y}" width="{W + 80}" height="{yb - y}" fill="{cols[0]}"/>'
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        s += (f'<path d="M{px(a, y):.0f},{y} L{px(b, y):.0f},{y} L{b:.0f},{yb} L{a:.0f},{yb}Z" fill="{cols[k % len(cols)]}" '
              f'stroke="{linha}" stroke-width="4"/>')
        yy = y + (60 + (k * 137) % 300) * (H - y) / 375
        if yy < H:
            s += f'<path d="M{px(a, yy):.0f},{yy:.0f} L{px(b, yy):.0f},{yy:.0f}" stroke="{linha}" stroke-width="4"/>'
    if tapete:
        cy, f = y + (H - y) * .83, (H - y) / 375
        rx = min(W * .62, 450 * max(1, W / 720) * .85)
        s += (f'<ellipse cx="{W / 2:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{135 * f:.0f}" fill="{tapete[0]}" stroke="{INK}" stroke-width="6"/>'
              f'<ellipse cx="{W / 2:.0f}" cy="{cy:.0f}" rx="{rx * .88:.0f}" ry="{108 * f:.0f}" fill="none" stroke="{tapete[1]}" '
              f'stroke-width="14" stroke-dasharray="46 20"/>'
              f'<ellipse cx="{W / 2:.0f}" cy="{cy:.0f}" rx="{rx * .67:.0f}" ry="{76 * f:.0f}" fill="{tapete[2]}" stroke="{INK}" stroke-width="5"/>')
    return s
