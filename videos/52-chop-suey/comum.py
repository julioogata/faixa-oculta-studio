# Peças das cenas do #52, usadas por várias cenas.
def TROFEU(i, x, y, s=1.0):
    return g(f"tr{i}", _p("M-44,-150 C-92,-150 -92,-84 -34,-80 M44,-150 C92,-150 92,-84 34,-80", sw=20) + _p("M-44,-150 C-92,-150 -92,-84 -34,-80 M44,-150 C92,-150 92,-84 34,-80", sw=8, cor=AMARELO)
             + _p("M-52,-170 H52 C52,-100 34,-62 0,-58 C-34,-62 -52,-100 -52,-170Z", fill=AMARELO, sw=7) + _p("M0,-58 V-28", sw=14) + ret(-38, -30, 76, 30, "#7A4A2A", 6, 4) + txt(0, -96, "Nº 1", 44), x, y, s)


def PAPEL(i, x, y, s=1.0, texto="???", rot=0, larg=300):
    """O papel com o título da música: o objeto que atravessa o vídeo."""
    return g(f"pp{i}", ret(-larg / 2, -62, larg, 124, CREME, 6, 3) + _p(f"M{-larg / 2 + 16},-36 H{larg / 2 - 16} M{-larg / 2 + 16},40 H{larg / 2 - 16}", sw=2, cor="#9DB7C9") + txt(0, 28, texto, 84), x, y, s, rot)


def PODIO(i):
    return (ret(22, 930, 330, 420, "#D9A441", 8, 4) + ret(6, 912, 362, 34, "#F2C94C", 8, 6))


def CAPA(i):
    return (floor(1090) + PODIO(i) + TROFEU(i, 190, 912, .72)
            + ator(serj52, f"s{i}", 92, 914, .5, "alegre", "frente", arm_l=(140, None), arm_r=(-20, None))
            + ator(daron52, f"d{i}", 290, 914, .5, "alegre", "frente")
            + PAPEL(i, 187, 1190, .92, "???", -3)
            + ator(censor52, f"c{i}", 560, 1262, .98, "neutra", "frente", arm_l=(136, carimbo52())))


def TITULO(i):
    return big(f"tt{i}", f'ELES FORAM NÚMERO 1<br>NO DIA DO 11 DE SETEMBRO.<br>E FORAM {OR("CENSURADOS")}.', 262, 88, "left:14px;right:14px")
