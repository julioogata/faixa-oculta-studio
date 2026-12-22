# Câmera padrão do canal: um movimento próprio por cena, escolhido pelo que a cena conta.
# Uso: add(i, sid, camera(i, arte, fundo=..., frente=...), textos, lambda d: cam_arco(i, d) + ...)
# Os textos (cst, big, tag) ficam fora da câmera, sempre legíveis. cam_treme soma com qualquer outro movimento.
def camera(i, arte, fundo="", frente=""):
    """Põe o desenho na câmera. fundo e frente andam em velocidades diferentes no arco e na subida (profundidade)."""
    return (f'<filter id="cam{i}b" x="-40%" y="-5%" width="180%" height="110%"><feGaussianBlur id="cam{i}g" stdDeviation="0 0"/></filter>'
            f'<g id="cam{i}s"><g id="cam{i}"><g id="cam{i}f">{fundo}</g><g id="cam{i}m">{arte}</g><g id="cam{i}p">{frente}</g></g></g>')


def _cam(nome, js):
    return f"/*fos-cam:{nome}*/" + js


def _cam_o(x, y):
    return f'svgOrigin:"{round(W / 2 if x is None else x)} {round(H / 2 if y is None else y)}"'


def cam_crash(i, d, x=None, y=None, zoom=1.3, t=.08):
    """Crash zoom: salta para o alvo num instante, com um pequeno recuo no fim."""
    return _cam("crash", f'tl.fromTo("#cam{i}",{{scale:1,{_cam_o(x, y)}}},{{scale:{zoom * 1.05:.3f},duration:.2,ease:"power4.in"}},{t});'
                         f'tl.to("#cam{i}",{{scale:{zoom},duration:.22,ease:"power2.out"}},{t + .2:.2f});')


def _cam_borrao(i, de, para, t, dur):
    f = f'#cam{i}'
    return (f'tl.set("{f}",{{attr:{{filter:"url(#cam{i}b)"}}}},{t:.2f});tl.fromTo("#cam{i}g",{{attr:{{stdDeviation:"{de} 0"}}}},'
            f'{{attr:{{stdDeviation:"{para} 0"}},duration:{dur},ease:"power2.out",immediateRender:false}},{t:.2f});'
            + (f'tl.set("{f}",{{attr:{{filter:"none"}}}},{t + dur:.2f});' if para == 0 else ""))


def cam_whip_sai(i, d, lado=1, dur=.2):
    """Whip pan, primeira metade: a cena sai chicoteando. A cena seguinte entra com cam_whip_entra do mesmo lado."""
    t = max(0.0, d - dur)
    return _cam("whip", f'tl.fromTo("#cam{i}",{{x:0}},{{x:{-lado * W * 1.15:.0f},duration:{dur},ease:"power3.in"}},{t:.2f});' + _cam_borrao(i, 0.01, 60, t, dur))


def cam_whip_entra(i, d, lado=1, dur=.36):
    """Whip pan, segunda metade: a cena entra chicoteando e freia."""
    return _cam("whip", f'tl.fromTo("#cam{i}",{{x:{lado * W * 1.15:.0f}}},{{x:0,duration:{dur},ease:"power4.out"}},0);' + _cam_borrao(i, 60, 0, 0, dur))


def cam_sobe(i, d, altura=420, t=0.0, dur=None):
    """Grua: a câmera sobe acompanhando algo que cresce. Desenhe também acima do quadro (y negativo até -altura)."""
    dur = round(d - t if dur is None else dur, 2)
    return _cam("sobe", f'tl.fromTo("#cam{i}",{{y:0}},{{y:{altura},duration:{dur},ease:"sine.inOut"}},{t});'
                        f'tl.fromTo("#cam{i}f",{{y:0}},{{y:{-altura * .6:.0f},duration:{dur},ease:"sine.inOut"}},{t});')


def cam_triunfo(i, d, zoom=1.4, dur=None):
    """Grua de triunfo: começa baixa e perto, sobe e abre até mostrar tudo."""
    return _cam("triunfo", f'tl.fromTo("#cam{i}",{{scale:{zoom},{_cam_o(None, H)}}},{{scale:1,duration:{round(min(d, dur or d), 2)},ease:"power2.out"}},0);')


def cam_arco(i, d, lado=1, forca=60):
    """Arco curto em volta da cena: fundo e frente correm em sentidos opostos e o quadro inclina de leve."""
    k = lado * forca
    m = lambda alvo, a: f'tl.fromTo("{alvo}",{{x:{a:.0f}}},{{x:{-a:.0f},duration:{d},ease:"sine.inOut"}},0);'  # noqa: E731
    return _cam("arco", f'tl.fromTo("#cam{i}",{{scale:1.13,rotation:{-1.1 * lado},{_cam_o(None, None)}}},{{scale:1.13,rotation:{1.1 * lado},duration:{d},ease:"sine.inOut"}},0);'
                + m(f"#cam{i}f", -k * .45) + m(f"#cam{i}m", k * .35) + m(f"#cam{i}p", k))


def cam_push(i, d, x=None, y=None, zoom=1.25):
    """Push-in: avança com decisão até o detalhe que importa."""
    return _cam("push", f'tl.fromTo("#cam{i}",{{scale:1,{_cam_o(x, y)}}},{{scale:{zoom},duration:{d},ease:"power2.inOut"}},0);')


def cam_lento(i, d, x=None, y=None, zoom=1.2):
    """Zoom lento e constante numa palavra ou num rosto: para ironia e revelação. Use pouco."""
    return _cam("lento", f'tl.fromTo("#cam{i}",{{scale:1,{_cam_o(x, y)}}},{{scale:{zoom},duration:{d},ease:"none"}},0);')


def cam_recuo(i, d, x=None, y=None, zoom=1.8, dur=None):
    """Recuo que revela: começa num detalhe e abre até o tamanho do problema aparecer."""
    return _cam("recuo", f'tl.fromTo("#cam{i}",{{scale:{zoom},{_cam_o(x, y)}}},{{scale:1,duration:{round(min(d, dur or d), 2)},ease:"power3.inOut"}},0);')


def cam_lateral(i, d, lado=1, zoom=1.2):
    """Travelling: anda de lado acompanhando quem passa (lado=1: para a direita)."""
    k = lado * W * (zoom - 1) / 2 * .95
    return _cam("lateral", f'tl.fromTo("#cam{i}",{{x:{k:.0f},scale:{zoom},{_cam_o(None, None)}}},{{x:{-k:.0f},scale:{zoom},duration:{d},ease:"sine.inOut"}},0);')


def cam_parada(i, d, forca=2):
    """Câmera parada com leve tremor de mão: para silêncio e tensão."""
    n = max(2, round(d / .16))
    passos = ",".join(f"{{x:{forca * math.sin(k * 2.4):.1f},y:{forca * .7 * math.sin(k * 3.7 + 1):.1f}}}" for k in range(1, n)) + ",{x:0,y:0}"
    return _cam("parada", f'tl.to("#cam{i}",{{keyframes:[{passos}],duration:{d},ease:"none"}},0);')


def cam_treme(i, t, forca=14):
    """Só o tremor do impacto; soma com qualquer câmera."""
    f = forca
    return (f'tl.to("#cam{i}s",{{keyframes:[{{x:{-f},y:{f * .7:.0f}}},{{x:{f * .9:.0f},y:{-f * .6:.0f}}},{{x:{-f * .6:.0f},y:{f * .4:.0f}}},'
            f'{{x:{f * .3:.0f},y:{-f * .2:.0f}}},{{x:0,y:0}}],duration:.32,ease:"none"}},{t});')


def cam_impacto(i, d, t=.4, x=None, y=None, zoom=1.12, forca=16):
    """Impact shake: na batida o quadro pula para perto e treme."""
    return _cam("impacto", f'tl.fromTo("#cam{i}",{{scale:1,{_cam_o(x, y)}}},{{scale:{zoom},duration:.07,ease:"power4.out"}},{t});' + cam_treme(i, t, forca))


CAMERAS = {"crash": cam_crash, "arco": cam_arco, "push": cam_push, "lento": cam_lento, "recuo": lambda i, d: cam_recuo(i, d, zoom=1.35),
           "triunfo": cam_triunfo, "lateral": cam_lateral, "parada": cam_parada, "impacto": cam_impacto}


def com_camera(i, molde, nome="push"):
    """Dá um movimento de câmera a um molde: add(i, *com_camera(i, m_objeto(...), "arco"))."""
    sid, arte, over, js, *resto = molde
    return (sid, camera(i, arte), over, lambda d: CAMERAS[nome](i, d) + (js(d) if callable(js) else js), *resto)
