# Personagens do #51 (Belchior). Carregar (exec) depois do personagens50 e ANTES do tela_cheia.
# Novos: Belchior (bigodão preto, cabelo comprido ondulado até o ombro, camisa clara anos 70),
# Elis Regina (cabelo bem curto, olhos grandes, vestido laranja, microfone).
_h51, _t51 = desenhos.hair, desenhos.torso
PELE51, NARIZ51 = "#E9C4A0", "#D59A7E"
CAB_BEL, CAB_ELIS = "#1E1A17", "#3A2618"


def _hair51(kind, color="#24201c"):
    if kind == "belchior51":  # comprido, ondulado, repartido de lado
        return _p("M-92,-404 C-118,-520 -60,-590 6,-580 C72,-584 116,-520 92,-404 C84,-456 70,-500 30,-520 C-10,-506 -60,-500 -92,-404Z", fill=color, sw=4.5)
    if kind == "elis51":  # curtinho, rente, franja curta
        return _p("M-84,-432 C-96,-530 -44,-566 4,-562 C56,-566 98,-526 84,-432 C76,-478 56,-512 20,-514 C-20,-500 -60,-494 -84,-432Z", fill=color, sw=4.5)
    return _h51(kind, color)


def _torso51(kind, color):
    if kind == "belchior51":  # camisa clara aberta no peito, calça escura
        return (calca("#3B3530") + _t51("shirt", color) + _p("M-20,-296 L0,-250 L20,-296", sw=4))
    if kind == "elis51":  # vestido
        return (_p("M-54,-166 C-70,-110 -78,-70 -84,-40 L84,-40 C78,-70 70,-110 54,-166Z", fill=color, sw=5) + _p(BASE, fill=color))
    return _t51(kind, color)


desenhos.hair, desenhos.torso = _hair51, _torso51
BEL_BACK = _p("M0,-578 C-100,-582 -122,-500 -116,-420 C-112,-360 -124,-300 -104,-262 C-84,-254 -66,-268 -60,-300 L60,-300 C66,-268 84,-254 104,-262 C124,-300 112,-360 116,-420 C122,-500 100,-582 0,-578Z", fill=CAB_BEL, sw=5)


def belchior51(pid, x, y, s, **kw):
    d = dict(body="belchior51", color="#EFE6D2", hairk="belchior51", hairc=CAB_BEL, brows="soft", mouth="flat", lid=.35,
             mustache="thick", arms_front=True)
    d.update(kw)
    return recol(with_back(person(pid, x, y, s, **d), pid, BEL_BACK), PELE51, NARIZ51)


def elis51(pid, x, y, s, mic=True, **kw):
    d = dict(body="elis51", color="#E8833A", hairk="elis51", hairc=CAB_ELIS, brows="up", mouth="grin", lid=0, nose="small",
             cheeks=True, arms_front=True, arm_r=(-140, "mic") if mic else (-14, None))
    d.update(kw)
    return recol(person(pid, x, y, s, **d), PELE51, NARIZ51)
