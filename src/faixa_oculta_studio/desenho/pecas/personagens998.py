# Moldes locais do Faixa Oculta Studio (módulo 5). Cada molde devolve (apelido, arte, textos, animação)
# para add(i, *molde(...)): uma linha por cena, montada só com peças do kit, sem IA e sem rede.
# Fundo padrão: papel pautado bege. "raios_*" são os fundos de raios já usados nos vídeos publicados.
# Os personagens entram por ator() (rosto da ficha aprovada), então a conferência de expressões vale igual.

MOLDE_FUNDOS = {
    "pautado": None,
    "raios_laranja": ("#F2A93B", "#F2C94C"), "raios_azul": ("#3F7FB0", "#5893C0"),
    "raios_verde": ("#3E9B5A", "#55B06F"), "raios_rosa": ("#E85D75", "#F08A9A"),
    "raios_roxo": ("#7A4FA0", "#8E63B4"), "raios_vermelho": ("#C0392B", "#D65A4A"),
}
MOLDE_OBJETOS = ("disco", "ano", "ideia", "duvida", "fita", "notas")


def _m_fundo(i, fundo):
    if fundo not in MOLDE_FUNDOS:
        raise ValueError(f"fundo fora dos moldes: {fundo}")
    cores = MOLDE_FUNDOS[fundo]
    return floor(905) if cores is None else R(i, *cores)


def _m_fundo_js(i, fundo, d):
    return "" if MOLDE_FUNDOS.get(fundo) is None else RJ(i, d)


def _m_sem_tags(t):
    return re.sub(r"<[^>]+>", "", t)


def _m_carimbo(i, carimbo):
    if not carimbo:
        return ""
    return cst(f"st{i}", carimbo, TOP, 130 if len(_m_sem_tags(carimbo)) <= 10 else 100)


def _m_carimbo_js(i, carimbo, sid, quando):
    if not carimbo:
        return ""
    return slam(f"#st{i}", .03 if quando is None else at(i, quando), -3, sid)


def _m_ator(spec, pid, x, y, s, angulo_padrao="frente", **kw):
    """spec = (funcao, expressao) ou (funcao, expressao, angulo)."""
    funcao, expressao = spec[0], spec[1]
    angulo = spec[2] if len(spec) > 2 else angulo_padrao
    return ator(funcao, pid, x, y, s, expressao, angulo, **kw)


def _m_vida(pid, expressao, d):
    """Mexe o personagem o tempo todo e termina no repouso."""
    js = osc(f"#{pid}-head", "y: -6", d, .9)
    if expressao in ("alegre", "surpresa"):
        js += jump(pid, .05, 50 if expressao == "surpresa" else 30)
    return js


def _m_nome(i, k, nome, x, top=1130):
    return tag(f"nm{i}{k}", nome, max(10, x - 80), top, "font-size:30px;") if nome else ""


def _m_titulo_tamanho(titulo):
    linhas = [_m_sem_tags(l) for l in re.split(r"<br\s*/?>", titulo, flags=re.I)]
    maior = max((len(l) for l in linhas), default=1) or 1
    return max(80, min(150, int(640 / (0.44 * maior))))


def m_capa(i, apelido, personagens, titulo, nomes=(), fundo="pautado"):
    """Capa (cena 0) e loop (última cena): chame igual nas duas para o loop voltar à capa sem emenda.

    personagens: até 3 specs (funcao, expressao[, angulo]); titulo: HTML com <br> e a palavra-chave em ORD();
    nomes: nome de cada personagem (tag), na mesma ordem.
    """
    n = len(personagens)
    xs = {1: (360,), 2: (210, 510), 3: (140, 360, 580)}[n] if n else ()
    tam = _m_titulo_tamanho(titulo)
    linhas = len(re.split(r"<br\s*/?>", titulo, flags=re.I))
    fim_titulo = 256 + linhas * tam * 1.12  # o título fica entre 20% e 80% e as cabeças começam abaixo dele
    s = min({1: .95, 2: .85, 3: .7}.get(n, 1.0), (1100 - fim_titulo - 24) / 565)
    arte = _m_fundo(i, fundo)
    for k, (spec, x) in enumerate(zip(personagens, xs)):
        arte += _m_ator(spec, f"cp{i}{k}", x, 1100, round(s, 3))
    over = big(f"t{i}", titulo, 256, tam)
    for k, (nome, x) in enumerate(zip(nomes, xs)):
        over += _m_nome(i, k, nome, x)
    vida = lambda d: _m_fundo_js(i, fundo, d) + "".join(osc(f"#cp{i}{k}-head", "y: -6", d, .9) for k in range(n))
    return f"c{i}-{apelido}", arte, over, vida


def m_personagem(i, apelido, spec, carimbo="", quando=None, nome="", fundo="pautado", objeto=None, **kw):
    """Um personagem falando com quem assiste (ou com um objeto ao lado, se objeto for dado)."""
    pid = f"p{i}"
    if objeto:
        arte = _m_fundo(i, fundo) + _m_ator(spec, pid, 220, 1080, .9, "tres_quartos", **kw) + _m_obj(i, objeto, 520, 640, .8)
        x = 220
    else:
        arte = _m_fundo(i, fundo) + _m_ator(spec, pid, 360, 1080, 1.0, **kw)
        x = 360
    sid = f"c{i}-{apelido}"
    over = _m_carimbo(i, carimbo) + _m_nome(i, 0, nome, x)
    js = lambda d: (_m_fundo_js(i, fundo, d) + _m_carimbo_js(i, carimbo, sid, quando) + _m_vida(pid, spec[1], d)
                    + (esc(f"#ob{i}", .12) + osc(f"#ob{i}", "y: -14", d, .8) if objeto else ""))
    return sid, arte, over, js


def m_dupla(i, apelido, esquerda, direita, carimbo="", quando=None, nomes=(), fundo="pautado"):
    """Dois personagens um de frente para o outro (três-quartos; o da direita vira para a esquerda)."""
    a, b = f"p{i}a", f"p{i}b"
    arte = (_m_fundo(i, fundo) + _m_ator(esquerda, a, 210, 1080, .88, "tres_quartos")
            + _m_ator(direita, b, 510, 1080, .88, "tres_quartos", flip=True))
    sid = f"c{i}-{apelido}"
    over = _m_carimbo(i, carimbo) + "".join(_m_nome(i, k, n, x) for k, (n, x) in enumerate(zip(nomes, (210, 510))))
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
        svg = notas(f"{p}n", -40, 60)
    else:
        raise ValueError(f"objeto fora dos moldes: {tipo}")
    return f'<g transform="translate({x},{y})"><g id="{p}">{svg}</g></g>'


def m_objeto(i, apelido, objeto, carimbo="", quando=None, fundo="pautado", spec=None):
    """O objeto central grande no meio da cena; com spec, um personagem pequeno olha para ele."""
    sid = f"c{i}-{apelido}"
    if spec:
        arte = _m_fundo(i, fundo) + _m_ator(spec, f"p{i}", 170, 1090, .72, "tres_quartos") + _m_obj(i, objeto, 470, 660, 1.0)
    else:
        arte = _m_fundo(i, fundo) + _m_obj(i, objeto, 360, 760 if objeto[0] == "ano" else 640, 1.15)
    js = lambda d: (_m_fundo_js(i, fundo, d) + _m_carimbo_js(i, carimbo, sid, quando) + esc(f"#ob{i}", .08)
                    + osc(f"#ob{i}", "y: -16", d, .8) + (_m_vida(f"p{i}", spec[1], d) if spec else ""))
    return sid, arte, _m_carimbo(i, carimbo), js


def m_tela_final(i, apelido, linhas, spec=None, fundo="pautado"):
    """Tela final: as chamadas na tela (nunca na narração), uma por linha, e um personagem acenando."""
    sid = f"c{i}-{apelido}"
    arte = _m_fundo(i, fundo) + (_m_ator(spec, f"p{i}", 360, 1250, .8, arm_r=(-150, None)) if spec else "")
    over = "".join(STAMPC(f"tf{i}{k}", l, 300 + 170 * k, 96 if len(_m_sem_tags(l)) <= 14 else 74) for k, l in enumerate(linhas))
    js = lambda d: (_m_fundo_js(i, fundo, d) + "".join(pop(f"#tf{i}{k}", round(.05 + .25 * k, 2)) for k in range(len(linhas)))
                    + (_m_vida(f"p{i}", spec[1], d) if spec else ""))
    return sid, arte, over, js
