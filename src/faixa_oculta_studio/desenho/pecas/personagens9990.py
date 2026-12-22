# Movimento com easing (conceito GSAP) do Faixa Oculta Studio. Só muda COMO as coisas se mexem, nunca o que é desenhado:
# nenhum traço, cor, texto, título, tempo de corte ou legenda sai daqui. Entra depois das outras peças e troca só as funções
# de movimento. Regra da palavra: todo movimento forte CHEGA no segundo da palavra; o que sobra depois dele é o assentar.
# É a última peça das de movimento: tem de carregar depois da 995 e da 999.

FOS_CAMERAS_EASING = ("empurra", "recua", "varre")  # aceleram, freiam e assentam
FOS_CAMERAS = FOS_CAMERAS + FOS_CAMERAS_EASING
_fos_corpo = {}  # pid -> (escala, ponto do pé, segundo em que o corpo fica livre)
_mov_ator, _mov_camera, _mov_gesto, _mov_reage = _m_ator, fos_camera, fos_gesto, fos_reage


def _m_ator(spec, pid, x, y, s, angulo_padrao="frente", **kw):  # só anota o tamanho: boneco grande mexe menos
    _fos_corpo[pid] = (max(.4, s), "0 0", 0)
    return _mov_ator(spec, pid, x, y, s, angulo_padrao, **kw)


def _fos_ciclo(d, per):
    """Período mais perto de per que fecha voltas inteiras na cena (termina no repouso, sem parar no meio)."""
    return (d - .06) / max(1, round((d - .06) / per))


def fos_vida(pid, expressao, d, origem=None, fase=0.0):
    """Vida mesmo parado: respira, balança o peso, pisca, e o cabelo vai atrás da cabeça. Entra assentando no chão."""
    pe = origem or ("0 0", "0 -300")
    k = 1 / max(1, _fos_corpo.get(pid, (1,))[0])
    org, livre, js = f'svgOrigin: "{pe[0]}"', 0, ""
    if d >= .6:
        resp, cab, peso = _fos_ciclo(d, 1.5), _fos_ciclo(d, 1.15), _fos_ciclo(d, 2.3)
        lado = 1 if sum(map(ord, pid)) % 2 else -1
        js += osc(f"#{pid}-b", f"scaleY: {1 + .018 * min(1, resp / 1.2):.4f}", d, resp, 0, org)
        js += osc(f"#{pid}", f"rotation: {lado * .9 * k * min(1, peso / 1.2):.3f}", d, peso, 0, org)
        js += osc(f"#{pid}-head", "y: -5", d, cab, 0)
        js += osc(f"#{pid}-head .fos-cab", "rotation: 1.6, x: 2", d, cab, .1, f'svgOrigin: "{pe[1]}"')
    if expressao != "apaixonada":
        t = .42 + fase
        while t < d - .18:
            js += blink(pid, round(t, 2))
            t += 1.55 + fase
    if d >= .45:
        pula = expressao in ("alegre", "surpresa") and d > .6 and not origem
        if pula:  # sobe esticando, cai e amassa de leve
            js += jump(pid, .05, 40 if expressao == "surpresa" else 24)
            js += _fos_amassa(pid, org, ((1 + .02 * k, .05, .14, "power2.out"), (1 - .028 * k, .19, .18, "power2.in"), (1, .37, .26, "back.out(2)")))
            livre = .63
        else:
            js += tw(f"#{pid}", f"{{ scaleY: {1 - .025 * k:.4f}, scaleX: {1 + .016 * k:.4f}, {org} }}",
                     f'{{ scaleY: 1, scaleX: 1, duration: .32, ease: "back.out(2.2)", {org} }}', 0)
            livre = .32
    _fos_corpo[pid] = (1 / k, pe[0], livre)
    return js


def _fos_amassa(pid, org, passos_):
    """Estica e amassa sem mudar o volume: (altura, quando, duração, ease)."""
    return "".join(f'    tl.to("#{pid}", {{ scaleY: {v:.4f}, scaleX: {1 - (v - 1) * .65:.4f}, duration: {q:.3f}, ease: "{e}", {org} }}, {t:.3f});\n'
                   for v, t, q, e in passos_)


def fos_reage(pid, t):
    """A troca de rosto ganha corpo: encolhe antes, estica até a palavra (t + 0,15 s) e assenta."""
    js = _mov_reage(pid, t)
    s, pe, livre = _fos_corpo.get(pid, (1, "0 0", 0))
    k = 1 / max(1, s)
    if t - .07 >= livre:
        js += _fos_amassa(pid, f'svgOrigin: "{pe}"', ((1 - .024 * k, t - .07, .07, "power2.out"), (1 + .026 * k, t, .15, "power2.out"),
                                                     (1, t + .15, .34, "elastic.out(1,.55)")))
    return js


def fos_gesto(pid, lado, levanta, t, fim=0, prep=.16, inicio=None):
    """O gesto chega na palavra como antes; depois o braço passa um pouco do ponto (ou quica, se bateu na mesa) e assenta."""
    para = 1 if fim > levanta else -1
    passa = fim + (-5 if fim == 0 else 7) * para
    fecha = lambda r, quando, q, e: f'    tl.to("#{pid}-a{lado}", {{ rotation: {r}, duration: {q}, ease: "{e}", svgOrigin: "0 0" }}, {quando:.3f});\n'  # noqa: E731
    return _mov_gesto(pid, lado, levanta, t, fim, prep, inicio) + fecha(passa, t, .07, "sine.out") + fecha(fim, t + .07, .24, "sine.inOut")


def fos_camera(i, sid, nome, d, t, foco, variante=0, forca=1.0):
    """As câmeras de sempre sem trecho em velocidade constante, e três que chegam na palavra, passam um pouco e assentam."""
    if nome not in FOS_CAMERAS_EASING:
        js, quadros = _mov_camera(i, sid, nome, d, t, foco, variante, forca)
        return js.replace('ease: "none"', 'ease: "sine.inOut"'), quadros
    fx, fy = foco
    lado = abs(fx - 360) > 60  # há algo do outro lado do quadro: aproxima pelo meio e menos, para nada sair da tela
    if lado and nome != "varre":
        fx = 360
    c = FosCamera(i, (round(fx), round(fy)))
    t = max(.32, min(t, d - .3))
    ida, volta = min(.34, t - .02), min(.26, d - t)
    resto = d - t - volta
    puxa = max(-40, min(40, (360 - fx) * .2))
    antes, pico, fica = {"empurra": ((1.0, 0), (1.15, 0), (1.1, 0)) if lado else ((1.0, 0), (1.2, puxa * 1.15), (1.16, puxa)),
                         "recua": ((1.15 if lado else 1.2, puxa), (1.0, 0), (1.03, puxa * .15)),
                         "varre": ((1.15, 46), (1.15, -48), (1.15, -38))}[nome]
    c.poe(antes[0], antes[1])
    if t - ida > .1:  # antes da palavra, um respiro bem leve para o lado contrário
        c.vai(0, t - ida, antes[0] + .012, antes[1] * 1.04, ease="sine.inOut")
    c.vai(t - ida, ida, *pico, ease="power3.inOut").vai(t, volta, *fica, ease="sine.inOut")
    if resto > .1:
        c.vai(t + volta, resto, fica[0] + .012, fica[1], ease="sine.inOut")
    return c.js, c.quadros
