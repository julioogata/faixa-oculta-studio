# Movimento: cada função devolve um pedaço de JavaScript para a linha do tempo da cena (tl, do GSAP). Tempos em segundos da cena.
def at(i, segundo):
    """Segundo do vídeo -> segundo dentro da cena i."""
    return round(min(max(0.0, segundo - T[i]), max(0.0, T[i + 1] - T[i] - .25)), 2)


def slam(sel, t=0.03, rot=0, sid=""):
    return f'tl.fromTo("{sel}",{{scale:1.9,opacity:0,rotation:{rot * 3},transformOrigin:"50% 50%"}},{{scale:1,opacity:1,rotation:{rot},duration:.2,ease:"power4.in"}},{t});tl.to("{sel}",{{keyframes:[{{x:-5,y:4}},{{x:4,y:-3}},{{x:0,y:0}}],duration:.18}},{round(t + .2, 2)});'


def pop(sel, t=0.05):
    return f'tl.fromTo("{sel}",{{scale:0,opacity:0,transformOrigin:"50% 50%"}},{{scale:1,opacity:1,duration:.38,ease:"back.out(1.9)"}},{t});'


esc = pop


def osc(sel, vars_, d, periodo=.9, t0=0, extra=""):
    """Vai e volta sem parar e termina no repouso. t0 = começo; extra = mais propriedades (ex.: svgOrigin)."""
    d = max(.1, d - t0)
    n = max(1, round(d / periodo))
    return f'tl.to("{sel}",{{{vars_}{", " + extra if extra else ""},duration:{d / n / 2:.4f},repeat:{2 * n - 1},yoyo:true,ease:"sine.inOut"}},{t0});'


def headbob(pid, d, px=7):
    return osc(f"#{pid}-head", f"y: -{px}", d, .85)


def gira(sel, d, graus=40):
    return f'tl.to("{sel}",{{rotation:{graus},transformOrigin:"50% 50%",duration:{d},ease:"none"}},0);'


def balanca(sel, d, graus=5, periodo=1.1):
    return f'tl.fromTo("{sel}",{{rotation:-{graus},transformOrigin:"50% 50%"}},{{rotation:{graus},duration:{periodo / 2},repeat:{max(1, math.ceil(d / periodo * 2) - 1)},yoyo:true,ease:"sine.inOut"}},0);'


def jump(pid, t=.05, h=40):
    return f'tl.to("#{pid}",{{y:-{h},duration:.17,yoyo:true,repeat:1,ease:"power2.out"}},{t});'


jig = lambda pid, d: balanca(f"#{pid}", d, 3, .7)  # noqa: E731


def entra(sel, dx=0, dy=0, t=0.0, dur=.5):
    return f'tl.from("{sel}",{{x:{dx},y:{dy},opacity:0,duration:{dur},ease:"power3.out"}},{t});'


def anda(sel, dx, d, t=0.0, dy=0):
    """Atravessa a cena em velocidade constante."""
    return f'tl.fromTo("{sel}",{{x:0,y:0}},{{x:{dx},y:{dy},duration:{round(d - t, 2)},ease:"none"}},{t});'


def passo(sel, d):
    return f'tl.to("{sel}",{{y:-9,duration:.17,repeat:{max(1, int(d / .34) * 2 - 1)},yoyo:true,ease:"sine.inOut"}},0);'


def some(sel, t=0.0, dur=.4, para=0):
    return f'tl.to("{sel}",{{opacity:{para},duration:{dur}}},{t});'


def conta(id_, ate, t, dur, sufixo=""):
    """Contador que sobe num texto (#id_)."""
    return (f'(function(){{var o={{v:0}},e=document.querySelector("#{id_}");tl.to(o,{{v:{ate},duration:{dur},ease:"power2.out",'
            f'onUpdate:function(){{if(e)e.textContent=Math.round(o.v).toLocaleString("pt-BR")+"{sufixo}";}}}},{t});}})();')


def RJ(i, d):
    return f'tl.to("#ry{i}",{{rotation:{14 * d:.0f},svgOrigin:"0 0",duration:{d},ease:"none"}},0);'
