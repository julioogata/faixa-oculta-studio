# Traço, cores, papel e textos.
W, H, TOP = 720, 1280, 168
INK, PAPEL = "#221d19", "#ECE4CF"
LARANJA, AMARELO, VERMELHO, AZUL, VERDE, CREME = "#E8742A", "#F2C94C", "#C0392B", "#3F7FB0", "#3E9B5A", "#FBF8EF"
VIDRO, VIDRO_LUZ = "#A9CBD3", "#D3E7EA"
PELE, NARIZ = "#F2C9A1", "#E2A09A"


def _fonte(nome):
    return _b64.b64encode(open(os.path.join(_KIT, "fontes", nome), "rb").read()).decode()


CSS_FONTES = ("@font-face{font-family:'League Gothic';src:url(data:font/woff2;base64," + _fonte("league-gothic.woff2") + ") format('woff2')}"
              "@font-face{font-family:'Inter';font-weight:900;src:url(data:font/woff2;base64," + _fonte("inter-900.woff2") + ") format('woff2')}")
CSS = CSS_FONTES + """
#root, .fos-raiz { position:relative; width:720px; height:1280px; overflow:hidden; }
.paper { position:absolute; inset:0; background-color:#ECE4CF; background-image:
  linear-gradient(90deg, transparent 58px, rgba(192,57,43,.32) 58px, rgba(192,57,43,.32) 61px, transparent 61px),
  repeating-linear-gradient(180deg, transparent 0 42px, rgba(63,127,176,.24) 42px 44px); }
.paper.dark { background-color:#2B2A3A; background-image:repeating-linear-gradient(180deg, transparent 0 42px, rgba(255,255,255,.05) 42px 44px); }
.art { position:absolute; left:0; top:0; width:720px; height:1280px; }
.big { position:absolute; left:36px; right:36px; margin:0; text-align:center; font:400 100px/1.06 'League Gothic', Impact, sans-serif;
  color:#221d19; letter-spacing:.5px; -webkit-text-stroke:14px #FBF8EF; paint-order:stroke fill; text-transform:uppercase; }
.cst { position:absolute; left:0; right:0; margin:0 auto; width:max-content; max-width:660px; text-align:center; box-sizing:border-box;
  padding:.1em .3em .06em; font:400 110px/1 'League Gothic', Impact, sans-serif; color:#221d19; background:#FBF8EF;
  border:7px solid #221d19; border-radius:14px; box-shadow:8px 9px 0 #221d19; text-transform:uppercase; }
.sun { color:#E8742A; }
.tag { position:absolute; width:max-content; padding:.22em .55em .16em; font:900 30px/1 Inter, Helvetica, Arial, sans-serif; color:#FBF8EF;
  background:#221d19; border-radius:10px; letter-spacing:.5px; }
"""
GRAIN = ""  # o papel já vem no CSS


def _p(d, fill="none", sw=6, cor=None, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{cor or INK}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def ret(x, y, w, h, fill="none", sw=6, rx=6, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" {extra}/>'


def circ(x, y, r, fill="none", sw=6, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" {extra}/>'


def txt(x, y, t, tam=40, cor=None, fonte="League Gothic", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{fonte}" font-size="{tam}" fill="{cor or INK}" text-anchor="middle" '
            f'{"font-weight=%s900%s" % (chr(34), chr(34)) if fonte == "Inter" else ""} {extra}>{t}</text>')


def g(id_, miolo, x=0, y=0, s=1.0, rot=0):
    """Grupo que se anima por #id: a posição fica no grupo de fora, então o GSAP pode mexer no de dentro."""
    return f'<g transform="translate({x},{y}) scale({s}) rotate({rot})"><g id="{id_}">{miolo}</g></g>'


def OR(t):
    return f'<span class="sun">{t}</span>'


ORD = OR


def cst(id_, html_, top=None, tam=110, estilo=""):
    return f'<div id="{id_}" class="cst" style="top:{TOP if top is None else top}px;font-size:{tam}px;{estilo}">{html_}</div>'


STAMPC = cst


def big(id_, html_, top, tam=100, estilo=""):
    return f'<h1 id="{id_}" class="big" style="top:{top}px;font-size:{tam}px;{estilo}">{html_}</h1>'


def tag(id_, nome, left, top, estilo=""):
    return f'<div id="{id_}" class="tag" style="left:{left}px;top:{top}px;{estilo}">{nome}</div>'
