# Moldes locais do Faixa Oculta Studio (módulo 5). Cada molde devolve (apelido, arte, textos, animação)
# para add(i, *molde(...)): uma linha por cena, montada só com peças do kit, sem IA e sem rede.
# Fundo padrão: papel pautado bege. "raios_*" são os fundos de raios já usados nos vídeos publicados.
# Os personagens entram por ator() (rosto da ficha aprovada), então a conferência de expressões vale igual.
# Módulo 6: as posições saem de W, H e CHAO (fos_formato), então o mesmo molde recompõe a cena em 16:9, 1:1 e 4:5.
# No 9:16 (720x1280, chão 905) os números são exatamente os do desenho aprovado.

MOLDE_FUNDOS = {
    "pautado": None,
    "raios_laranja": ("#F2A93B", "#F2C94C"), "raios_azul": ("#3F7FB0", "#5893C0"),
    "raios_verde": ("#3E9B5A", "#55B06F"), "raios_rosa": ("#E85D75", "#F08A9A"),
    "raios_roxo": ("#7A4FA0", "#8E63B4"), "raios_vermelho": ("#C0392B", "#D65A4A"),
}
MOLDE_OBJETOS = ("disco", "ano", "ideia", "duvida", "fita", "notas")


def _mk():
    """Escala do formato em relação ao 9:16 (1 no 9:16; no deitado, um pouco maior para encher o quadro)."""
    return min(H / 1280, W / 720) * (1.2 if W > H else 1)


def _mpe(extra=175):
    """Altura dos pés dos personagens (no 9:16: chão 905 + 175 = 1080)."""
    return round(CHAO + extra * _mk())


def _m_fundo(i, fundo):
    if fundo in FOS_FUNDOS:
        return fos_fundo(i, fundo)
    if fundo not in MOLDE_FUNDOS:
        raise ValueError(f"fundo fora dos moldes: {fundo}")
    cores = MOLDE_FUNDOS[fundo]
    return floor(CHAO) if cores is None else R(i, *cores)


def _m_fundo_js(i, fundo, d):
    return "" if MOLDE_FUNDOS.get(fundo) is None else RJ(i, d)


def _m_sem_tags(t):
    return re.sub(r"<[^>]+>", "", t)


def _m_carimbo(i, carimbo):
    if not carimbo:
        return ""
    return cst(f"st{i}", carimbo, TOP, round((130 if len(_m_sem_tags(carimbo)) <= 10 else 100) * _mk()))


def _m_carimbo_js(i, carimbo, sid, quando):
    if not carimbo:
        return ""
    return slam(f"#st{i}", .03 if quando is None else at(i, quando), -3, sid)


def _m_ator(spec, pid, x, y, s, angulo_padrao="frente", **kw):
    """spec = (funcao, expressao) ou (funcao, expressao, angulo)."""
    funcao, expressao = spec[0], spec[1]
    angulo = spec[2] if len(spec) > 2 else angulo_padrao
    return ator(funcao, pid, round(x), round(y), round(s, 3), expressao, angulo, **kw)


def _m_vida(pid, expressao, d):
    """Mexe o personagem o tempo todo e termina no repouso."""
    js = osc(f"#{pid}-head", "y: -6", d, .9)
    if expressao in ("alegre", "surpresa"):
        js += jump(pid, .05, round((50 if expressao == "surpresa" else 30) * _mk()))
    return js


def _m_nome(i, k, nome, x, top=None):
    if not nome:
        return ""
    top = max(_mpe(225), FOS_LEGENDA_FIM + 6) if top is None else top
    return tag(f"nm{i}{k}", nome, max(10, round(x - 80 * _mk())), top, f"font-size:{round(30 * _mk())}px;")


def _m_titulo_tamanho(titulo, largura=640):
    linhas = [_m_sem_tags(l) for l in re.split(r"<br\s*/?>", titulo, flags=re.I)]
    maior = max((len(l) for l in linhas), default=1) or 1
    return max(round(80 * _mk()), min(round(150 * _mk()), int(largura / (0.44 * maior))))


def m_capa(i, apelido, personagens, titulo, nomes=(), fundo="pautado"):
    """Capa (cena 0) e loop (última cena): chame igual nas duas para o loop voltar à capa sem emenda.

    personagens: até 3 specs (funcao, expressao[, angulo]); titulo: HTML com <br> e a palavra-chave em ORD();
    nomes: nome de cada personagem (tag), na mesma ordem.
    """
    n = len(personagens)
    k = _mk()
    linhas = len(re.split(r"<br\s*/?>", titulo, flags=re.I))
    arte = _m_fundo(i, fundo)
    pe = _mpe(195)
    if W > H * 1.2:  # deitado: título à esquerda, bonecos à direita
        tam = _m_titulo_tamanho(titulo, W * .46)
        alto = linhas * tam * 1.12
        topo = max(round(H * .2), round((H - alto) / 2))
        over = big(f"t{i}", titulo, topo, tam, f"left:{round(W * .03)}px;right:{round(W * .5)}px;")
        xs = {1: (.74,), 2: (.63, .86), 3: (.58, .74, .9)}.get(n, ())
        xs = tuple(W * f for f in xs)
        s = {1: 1.1, 2: 1.0, 3: .82}.get(n, 1.0) * k
    else:
        tam = _m_titulo_tamanho(titulo, W - 80)
        topo = round(H * .2)
        fim_titulo = topo + linhas * tam * 1.12  # o título fica entre 20% e 80% e as cabeças começam abaixo dele
        xs = {1: (.5,), 2: (.29, .71), 3: (.19, .5, .81)}.get(n, ())
        xs = tuple(W * f for f in xs)
        s = min({1: .95, 2: .85, 3: .7}.get(n, 1.0) * max(k, W / 720 * .8), (pe - fim_titulo - 24) / 565)
        over = big(f"t{i}", titulo, topo, tam)
    for j, (spec, x) in enumerate(zip(personagens, xs)):
        arte += _m_ator(spec, f"cp{i}{j}", x, pe, s)
    for j, (nome, x) in enumerate(zip(nomes, xs)):
        over += _m_nome(i, j, nome, x)
    vida = lambda d: _m_fundo_js(i, fundo, d) + "".join(osc(f"#cp{i}{j}-head", "y: -6", d, .9) for j in range(n))
    return f"c{i}-{apelido}", arte, over, vida


def m_personagem(i, apelido, spec, carimbo="", quando=None, nome="", fundo="pautado", objeto=None, **kw):
    """Um personagem falando com quem assiste (ou com um objeto ao lado, se objeto for dado)."""
    pid = f"p{i}"
    k = _mk()
    if objeto:
        x = W * .31
        arte = (_m_fundo(i, fundo) + _m_ator(spec, pid, x, _mpe(), .9 * k, "tres_quartos", **kw)
                + _m_obj(i, objeto, W * .72, H * .5, .8 * k))
    else:
        x = W / 2
        arte = _m_fundo(i, fundo) + _m_ator(spec, pid, x, _mpe(), 1.0 * k, **kw)
    sid = f"c{i}-{apelido}"
    over = _m_carimbo(i, carimbo) + _m_nome(i, 0, nome, x)
    js = lambda d: (_m_fundo_js(i, fundo, d) + _m_carimbo_js(i, carimbo, sid, quando) + _m_vida(pid, spec[1], d)
                    + (esc(f"#ob{i}", .12) + osc(f"#ob{i}", "y: -14", d, .8) if objeto else ""))
    return sid, arte, over, js


def m_dupla(i, apelido, esquerda, direita, carimbo="", quando=None, nomes=(), fundo="pautado"):
    """Dois personagens um de frente para o outro (três-quartos; o da direita vira para a esquerda)."""
    a, b = f"p{i}a", f"p{i}b"
    k = _mk()
    xa, xb = W * .29, W * .71
    arte = (_m_fundo(i, fundo) + _m_ator(esquerda, a, xa, _mpe(), .88 * k, "tres_quartos")
            + _m_ator(direita, b, xb, _mpe(), .88 * k, "tres_quartos", flip=True))
    sid = f"c{i}-{apelido}"
    over = _m_carimbo(i, carimbo) + "".join(_m_nome(i, j, n, x) for j, (n, x) in enumerate(zip(nomes, (xa, xb))))
    js = lambda d: (_m_fundo_js(i, fundo, d) + _m_carimbo_js(i, carimbo, sid, quando)
                    + _m_vida(a, esquerda[1], d) + _m_vida(b, direita[1], d))
    return sid, arte, over, js


def _m_obj(i, objeto, x, y, s):
    """objeto = (tipo, texto...) com tipo em MOLDE_OBJETOS."""
    tipo, args = objeto[0], list(objeto[1:])
    p = f"ob{i}"
    if tipo == "disco":
        l1, l2 = (args + ["", ""])[:2]
        svg = disco(f"{p}d", 0, 0, int(230 * s), l1, l2)
    elif tipo == "ano":
        svg = calpage(f"{p}c", 0, 0, s, "ANO", str(args[0] if args else ""), 230, "#2E6E74")
    elif tipo == "ideia":
        svg = bulb(f"{p}b", 0, 0, s)
    elif tipo == "duvida":
        svg = qmark(f"{p}q", 0, 0, 2.2 * s)
    elif tipo == "fita":
        svg = cassete(f"{p}k", 0, 0, s, -5, str(args[0] if args else ""))
    elif tipo == "notas":
        svg = f'<g transform="scale({s:.3f})">' + notas(f"{p}n", -40, 60) + "</g>"
    else:
        raise ValueError(f"objeto fora dos moldes: {tipo}")
    return f'<g transform="translate({round(x)},{round(y)})"><g id="{p}">{svg}</g></g>'


def m_objeto(i, apelido, objeto, carimbo="", quando=None, fundo="pautado", spec=None):
    """O objeto central grande no meio da cena; com spec, um personagem pequeno olha para ele."""
    sid = f"c{i}-{apelido}"
    k = _mk()
    if spec:
        arte = (_m_fundo(i, fundo) + _m_ator(spec, f"p{i}", W * .24, _mpe(185), .72 * k, "tres_quartos")
                + _m_obj(i, objeto, W * .65, H * (.62 if W > H else .52), 1.0 * k))
    else:
        arte = _m_fundo(i, fundo) + _m_obj(i, objeto, W / 2, H * (.59 if objeto[0] == "ano" else .5), 1.15 * k)
    js = lambda d: (_m_fundo_js(i, fundo, d) + _m_carimbo_js(i, carimbo, sid, quando) + esc(f"#ob{i}", .08)
                    + osc(f"#ob{i}", "y: -16", d, .8) + (_m_vida(f"p{i}", spec[1], d) if spec else ""))
    return sid, arte, _m_carimbo(i, carimbo), js


def m_tela_final(i, apelido, linhas, spec=None, fundo="pautado"):
    """Tela final: as chamadas na tela (nunca na narração), uma por linha, e um personagem acenando."""
    sid = f"c{i}-{apelido}"
    k = _mk()
    arte = _m_fundo(i, fundo) + (_m_ator(spec, f"p{i}", W / 2, _mpe(345 if H >= W else 160), .8 * k, arm_r=(-150, None)) if spec else "")
    over = "".join(STAMPC(f"tf{i}{j}", l, round(H * .234 + 170 * k * j), round((96 if len(_m_sem_tags(l)) <= 14 else 74) * k))
                   for j, l in enumerate(linhas))
    js = lambda d: (_m_fundo_js(i, fundo, d) + "".join(pop(f"#tf{i}{j}", round(.05 + .25 * j, 2)) for j in range(len(linhas)))
                    + (_m_vida(f"p{i}", spec[1], d) if spec else ""))
    return sid, arte, over, js


def m_proximo(i, apelido, linhas=("ASSISTA O", "PRÓXIMO VÍDEO"), spec=None, fundo="pautado"):
    """YouTube longo: tela de próximo vídeo (sem loop). Texto e personagem à esquerda apontando; o lado direito fica
    livre, com uma moldura tracejada onde o YouTube põe o elemento de tela final."""
    sid = f"c{i}-{apelido}"
    k = _mk()
    deitado = W > H
    xm, ym, wm, hm = (W * .52, H * .2, W * .42, H * .5) if deitado else (W * .1, H * .5, W * .8, H * .25)
    arte = _m_fundo(i, fundo) + (f'<rect id="pv{i}" x="{xm:.0f}" y="{ym:.0f}" width="{wm:.0f}" height="{hm:.0f}" rx="18" '
                                  f'fill="#FBF8EF" fill-opacity=".55" stroke="{INK}" stroke-width="6" stroke-dasharray="26 16"/>')
    if spec:
        x = W * (.3 if deitado else .5)
        arte += _m_ator(spec, f"p{i}", x, _mpe(), .75 * k, "tres_quartos" if deitado else "frente", arm_r=(-60, "point"))
    larg = f"left:{round(W * .03)}px;right:{round(W * .5)}px;" if deitado else ""
    destaque = lambda j, l: ORD(l) if j == len(linhas) - 1 and "<" not in l else l  # noqa: E731
    over = "".join(big(f"pv{i}t{j}", destaque(j, l), round(H * (.12 if deitado else .2)) + round(118 * k * j),
                       round(110 * k), larg) for j, l in enumerate(linhas))
    js = lambda d: (_m_fundo_js(i, fundo, d) + "".join(pop(f"#pv{i}t{j}", round(.05 + .2 * j, 2)) for j in range(len(linhas)))
                    + esc(f"#pv{i}", .3) + (_m_vida(f"p{i}", spec[1], d) if spec else ""))
    return sid, arte, over, js
