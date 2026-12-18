# Peças do Faixa Oculta Studio (não é de nenhum vídeo): rosto em três-quartos para qualquer personagem do kit.
# Uso: tres_quartos(lambda: sandy("s1", 360, 1000, 1.0, mouth="grin"))  -> a Sandy virada para a direita.
#      com flip=True no personagem, fica virada para a esquerda.
# Como funciona: o rosto de frente (olhos, sobrancelhas, olheiras, bochechas, boca, bigode, barba) é desenhado uma vez
# e redistribuído em faixas (ver A34_FAIXAS); o nariz de frente vira nariz de perfil. O contorno da cabeça, o cabelo e
# o corpo continuam os do kit.
# O rosto é dividido em faixas verticais; cada faixa leva um trecho de x (de frente) para outro (em três-quartos).
# As bordas (contorno, barba, brincos) ficam no lugar; o miolo (olhos, nariz, boca) anda para o lado do giro:
# a metade de longe encolhe e a de perto cresce, como quando a cabeça vira.
A34_FAIXAS = ((-300, -70, -84, -52), (-70, 0, -52, 9), (0, 70, 9, 76), (70, 300, 76, 84))  # (de, até) -> (de, até); emendas fora das bochechas
A34_ANCORA = (-84, 84)  # a primeira e a última faixa são esticadas a partir do contorno, não a partir de ±300
NARIZ34 = {True: (1.0, "#E2A09A"), "small": (0.8, "#E6B4A8")}


def _a34_nariz(tipo):
    esc, cor = NARIZ34.get(tipo, NARIZ34[True])
    return (f'<g transform="translate(9,-446) scale({esc})">'
            f'<path d="M-4,0 C2,24 16,52 32,70 C38,78 30,88 18,86 C10,85 4,80 -2,82 L-6,40Z" fill="{cor}"/>'
            + _p("M-4,0 C2,24 16,52 32,70 C38,78 30,88 18,86 C10,85 4,80 -2,82", sw=4.5)
            + _p("M10,78 Q14,72 20,76", sw=3) + "</g>")


def _a34_rosto(face_de_frente):
    def rosto(pid, *a, **k):
        a = list(a)
        if len(a) > 7:
            nariz, a[7] = a[7], False
        else:
            nariz, k["nose"] = k.get("nose", True), False
        corpo = face_de_frente(pid, *a, **k)
        cc = f"a34c-{pid}"
        s = ""
        for i, (x0, x1, y0, y1) in enumerate(A34_FAIXAS):
            # x' = esc * x + desl, com a faixa da borda ancorada no contorno (±84).
            ax0 = max(x0, A34_ANCORA[0]); ax1 = min(x1, A34_ANCORA[1])
            esc = (y1 - y0) / (ax1 - ax0)
            desl = y0 - esc * ax0
            clip = f"a34f{i}-{pid}"
            # As faixas se sobrepõem 1 unidade para não aparecer risco fino na emenda (bordas suavizadas).
            s += f'<clipPath id="{clip}"><rect x="{x0 - 1}" y="-900" width="{x1 - x0 + 2}" height="1200"/></clipPath>'
            dentro = f'<g id="{cc}">{corpo}</g>' if i == 0 else ""
            s += (f'<g transform="matrix({esc:.4f},0,0,1,{desl:.3f},0)">'
                  + (f'<g clip-path="url(#{clip})">{dentro}</g>' if i == 0 else f'<use href="#{cc}" clip-path="url(#{clip})"/>')
                  + "</g>")
        if nariz:
            s += _a34_nariz(nariz)
        return s
    return rosto


def tres_quartos(desenhar):
    """Desenha um personagem (qualquer função do kit que use person) com o rosto em três-quartos."""
    de_frente = desenhos.face
    desenhos.face = _a34_rosto(de_frente)
    try:
        return desenhar()
    finally:
        desenhos.face = de_frente


# ---------- expressão planejada por cena ----------
# As mesmas 4 expressões da ficha facial aprovada (o Studio confere que são iguais às de personagens.py).
EXPRESSOES_FOS = {
    "neutra": {},
    "alegre": {"mouth": "grin", "brows": "up"},
    "surpresa": {"mouth": "o", "brows": "up", "lid": 0},
    "preocupada": {"mouth": "frown", "brows": "worried"},
}
ANGULOS_FOS = ("frente", "tres_quartos")


def ator(funcao, pid, x, y, s=1.0, expressao="neutra", angulo="frente", **kw):
    """Um personagem aprovado numa cena, com a expressão e o ângulo do plano de expressões.

    Ex.: ator(sandy, "sa4", 360, 1090, 1.0, "surpresa", "tres_quartos", arm_l=(130, None))
    A expressão manda na boca e nas sobrancelhas; os outros parâmetros (braços, olhar, flip...) passam direto.
    O grupo leva marcas (data-fos-*) que o Studio lê para conferir a cena contra o plano.
    """
    if expressao not in EXPRESSOES_FOS:
        raise ValueError(f"expressão fora da ficha aprovada: {expressao}")
    if angulo not in ANGULOS_FOS:
        raise ValueError(f"ângulo desconhecido: {angulo}")
    params = dict(kw)
    params.update(EXPRESSOES_FOS[expressao])
    desenhar = lambda: funcao(pid, x, y, s, **params)  # noqa: E731
    svg = tres_quartos(desenhar) if angulo == "tres_quartos" else desenhar()
    return (f'<g data-fos-ator="{funcao.__name__}" data-fos-pid="{pid}" data-fos-expressao="{expressao}" '
            f'data-fos-angulo="{angulo}">{svg}</g>')
