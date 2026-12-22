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
# As mesmas expressões da ficha facial aprovada (o Studio confere que são iguais às de personagens.py).
getattr(desenhos, "MOUTHS", {}).update(deboche="M-28,-326 C-12,-322 6,-330 24,-350 C27,-354 32,-354 34,-350", tristao="M-26,-320 Q0,-350 26,-320",
                       cerrada="M-24,-331 L24,-331")
getattr(desenhos, "BROWS", {}).update(vilao=("M-58,-496 Q-36,-490 -7,-460", "M7,-460 Q36,-490 58,-496"))
EXPRESSOES_FOS = {
    "neutra": {},
    "alegre": {"mouth": "grin", "brows": "up"},
    "surpresa": {"mouth": "o", "brows": "up", "lid": 0},
    "preocupada": {"mouth": "frown", "brows": "worried"},
    "triste": {"mouth": "tristao", "brows": "worried", "lid": 0.55, "look": (0, 8)},
    "apaixonada": {"mouth": "grin", "brows": "up", "closed": "heart", "cheeks": True},
    "vilao": {"mouth": "deboche", "brows": "vilao", "lid": 0.42, "look": (5, 4)},
    "dura": {"mouth": "cerrada", "brows": "angry", "lid": 0.35},
}
ANGULOS_FOS = ("frente", "tres_quartos")
# O que faz o personagem ser ele mesmo vem só da ficha. Mudar isto numa cena reprova a cena.
FOS_APARENCIA = {"hairk", "hairc", "color", "body", "skin", "headshape", "hatk", "hatc", "mustache", "nose", "ears", "pearls",
                 "cabelo", "cor", "roupa", "cor_roupa", "pele", "barba", "bigode", "oculos", "chapeu", "mulher"}
_FOS_FACE_ORDEM = ("brows", "mouth", "lid", "look", "cheeks", "mustache", "closed", "nose")  # ordem de desenhos.face
_FOS_FACE_PADRAO = {"brows": "sleepy", "mouth": "flat", "lid": 0.45, "look": (0, 3), "cheeks": False, "closed": False}
FOS_CABELO = {"cor": None}  # cor do último cabelo desenhado (para a nuca, quando o personagem está de costas)
_fos_hair0 = getattr(desenhos, "hair", None)


def _fos_hair(kind, color="#24201c"):
    """O mesmo cabelo do kit, só que num grupo com nome, para balançar com um pequeno atraso."""
    FOS_CABELO["cor"] = color
    return f'<g class="fos-cab">{_fos_hair0(kind, color)}</g>'


if _fos_hair0:
    desenhos.hair = _fos_hair


def _fos_rosto_extra(face0, expressao, sombra):
    def rosto(pid, *a, **k):
        s = face0(pid, *a, **k)
        if expressao == "triste":  # lágrima
            s += _p("M-40,-414 C-52,-394 -50,-380 -40,-379 C-30,-380 -28,-394 -40,-414Z", fill="#8CCBEF", sw=3)
        if sombra:  # sombra de vilão na metade de cima do rosto
            s += '<path d="M-81,-432 C-82,-486 -60,-546 0,-546 C60,-546 82,-486 81,-432 C50,-446 -50,-446 -81,-432Z" fill="#1b1424" opacity=".42"/>'
        return s
    return rosto


def _fos_rosto_reacao(face0, antes):
    """Dois rostos: o de antes (some) e o da expressão. Parado, aparece o da expressão."""
    def rosto(pid, *a, **k):
        a0, novo = list(a), {**_FOS_FACE_PADRAO, **EXPRESSOES_FOS[antes]}
        for n, v in novo.items():
            j = _FOS_FACE_ORDEM.index(n)
            if j < len(a0):
                a0[j] = v
            else:
                k = {**k, n: v}
        gente = globals().get("FOS_PESSOAS", {})
        if pid in gente:
            gente[pid + "q"] = gente[pid]
        return f'<g id="{pid}-f0" opacity="0">{face0(pid + "q", *a0, **k)}</g><g id="{pid}-f1">{face0(pid, *a, **k)}</g>'
    return rosto


def _fos_nuca(pid, *a, **k):
    """Personagem de costas: no lugar do rosto, a nuca com a cor do cabelo."""
    cor = FOS_CABELO["cor"]
    return "" if not cor else (_p("M0,-546 C62,-546 82,-482 80,-412 C78,-366 60,-340 34,-326 C12,-336 -12,-336 -34,-326 C-60,-340 -78,-366 -80,-412 C-82,-482 -62,-546 0,-546Z", fill=cor, sw=5)
                               + _p("M-30,-500 C-40,-450 -38,-400 -28,-360 M0,-510 C-4,-450 -2,-400 2,-356 M32,-500 C42,-450 40,-400 28,-360", sw=3))


def ator(funcao, pid, x, y, s=1.0, expressao="neutra", angulo="frente", antes=None, sombra=False, costas=False, olhar=False, **kw):
    """Um personagem aprovado numa cena, com a expressão e o ângulo do plano de expressões.

    Ex.: ator(sandy, "sa4", 360, 1090, 1.0, "surpresa", "tres_quartos", arm_l=(130, None))
    A expressão manda na boca e nas sobrancelhas; os outros parâmetros (braços, olhar, flip...) passam direto.
    antes: expressão que aparece primeiro (a troca é animada por fos_reage); sombra: sombra de vilão no rosto;
    costas: de costas para a câmera.
    O grupo leva marcas (data-fos-*) que o Studio lê para conferir a cena contra o plano e contra a ficha.
    """
    if expressao not in EXPRESSOES_FOS or (antes and antes not in EXPRESSOES_FOS):
        raise ValueError(f"expressão fora da ficha aprovada: {expressao}")
    if angulo not in ANGULOS_FOS:
        raise ValueError(f"ângulo desconhecido: {angulo}")
    fora = ",".join(sorted(set(kw) & FOS_APARENCIA))
    params = dict(kw)
    params.update(EXPRESSOES_FOS[expressao])
    face0 = desenhos.face
    FOS_CABELO["cor"] = None
    try:
        desenhos.face = _fos_nuca if costas else _fos_rosto_extra(face0, expressao, sombra)
        if angulo == "tres_quartos" and not costas:
            desenhos.face = _a34_rosto(desenhos.face)
        if antes and antes != expressao and not costas:
            desenhos.face = _fos_rosto_reacao(desenhos.face, antes)
        while True:
            try:
                svg = funcao(pid, x, y, s, **params)
                break
            except TypeError as e:  # personagem do kit que não aceita algum detalhe do rosto: fica sem ele
                m = re.search(r"unexpected keyword argument '(\w+)'|multiple values for (?:keyword )?argument '(\w+)'", str(e))
                nome = m and (m[1] or m[2])
                if not nome or nome not in params or nome in ("mouth", "brows"):
                    raise
                params.pop(nome)
    finally:
        desenhos.face = face0
    return (f'<g data-fos-ator="{funcao.__name__}" data-fos-pid="{pid}" data-fos-expressao="{expressao}" '
            f'data-fos-angulo="{angulo}"' + (f' data-fos-fora="{fora}"' if fora else "") + f'>{svg}</g>')
