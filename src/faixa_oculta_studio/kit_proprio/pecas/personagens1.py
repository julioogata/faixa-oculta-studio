# Gente genérica do kit próprio (serve de exemplo para criar personagens novos).
def moca1(pid, x, y, s, **kw):  # cabelo crespo, moletom verde
    d = dict(body="moletom", color="#3E9B5A", hairk="crespo", hairc="#2A1B14", brows="up", mouth="grin", lid=0, cheeks=True)
    d.update(kw)
    return recol(person(pid, x, y, s, **d), "#A86F45", "#8F5936")


def rapaz1(pid, x, y, s, **kw):  # topete, camiseta azul
    d = dict(body="camiseta", color="#3F7FB0", hairk="topete", hairc="#5A3420", brows="up", mouth="grin", lid=0)
    d.update(kw)
    return person(pid, x, y, s, **d)


def reporter1(pid, x, y, s, **kw):  # cabelo curto, terno
    d = dict(body="terno", color="#4A5568", hairk="curto", hairc="#2A211B", mouth="talk", brows="up", lid=.1, arm_r=(-140, "mic"), arms_front=True)
    d.update(kw)
    return person(pid, x, y, s, **d)
