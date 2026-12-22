"""Etapa 4: cenas. Uma cena por trecho da narração, desenhadas pela IA com as peças do kit.

Como no fluxo de hoje (build.py do kit), o vídeo é uma lista de cortes T. O Studio monta essa lista a partir
da sincronia da narração (início de cada frase + batidas de respiração), acrescenta a tela final sem narração
(um corte por texto de tela final + o loop) e pede à IA o resto do build.py: capa, título, add() de cada corte e
a cena de loop, usando os personagens aprovados.

Depois o Studio:
1. confere o código (só desenho) e roda no kit sem gerar arquivos, capturando cada cena;
2. confere a estrutura: um add() por corte, nenhum repetido, nenhum faltando;
3. monta a folha de conferência (todas as cenas lado a lado, com o texto falado em cada uma);
4. manda a folha + a ficha de personagens para a IA conferir (padrão do canal, objeto central, personagens,
   título na área segura, texto fora da faixa da legenda, cena combinando com a fala);
5. regera com a lista de problemas até o limite; para e deixa o Julio decidir se não resolver.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..config import Config
from ..erros import ErroProjeto
from ..ia import ClienteBase, Pedido
from ..projeto import Projeto
from .formatos import LAYOUTS, Layout, regras_do_formato
from .kit import ErroDesenho, Kit, conferir_codigo
from .personagens import EXPRESSOES
from .rasterizar import ErroRasterizar, para_png

REGRAS_CENAS = """Você monta as cenas de um vídeo do canal Faixa Oculta (histórias da música brasileira), escrevendo o
build.py do kit de peças, igual aos vídeos anteriores. O visual é fixo: 9:16, ilustração 2D à mão, contorno preto
grosso, bonecos de palito com cabeça grande, cores chapadas, fundo de papel pautado bege (ou cenário do kit).

Regras do canal que valem para toda cena:
- Uma cena por corte da lista T que você recebe; a cena i usa add(i, "ci-apelido", arte, textos, animação).
  Use exatamente os índices de 0 até o último, cada um uma vez, na ordem.
- Cena 0 é a CAPA (primeiro quadro = thumbnail): título grande em caixa alta na área segura (entre 20% e 80% da
  altura, ou seja entre y=256 e y=1024 em 1280), com a palavra-chave em laranja (OR/ORD), personagens nomeados.
- A última cena é o LOOP: volta exatamente para a capa (mesma arte e título), para o vídeo recomeçar sem emenda.
- Cada cena mostra o que está sendo falado naquele trecho, com um objeto ou ação central; nada de cena repetida.
- O objeto central do roteiro aparece em todas as cenas em que o roteiro pede.
- Personagem aparece com o nome (tag/NOME) na primeira vez em que surge.
- Carimbo (cst) no TOP, com no máximo 4 palavras, a palavra-chave em OR(); o carimbo entra na hora em que a palavra
  é falada (use at(i, segundo)).
- Nada de texto na faixa da legenda (de y=960 a y=1110): a legenda palavra por palavra é desenhada ali depois.
- Chamada para seguir só na tela (textos da tela final), nunca na narração.
- A animação mexe a cena o tempo todo (o kit tem osc, headbob, slam, pop, jig...). Nenhum trecho parado.
- Não chame finish(); não abra arquivos; não importe módulos. AUDIO, DUR e T já estão definidos.

Câmera (padrão do canal): cada cena de narração tem UM movimento próprio, escolhido pelo que ela conta, e nunca o mesmo
da cena anterior. Se o roteiro disser o movimento da cena, é esse que vale. Ponha o desenho em camera(i, arte, fundo=,
frente=) e some um destes à animação (x, y = ponto para onde a câmera vai; os textos ficam fora da câmera):
- cam_crash(i, d, x, y, zoom=1.3): salto brusco para um rosto ou objeto (vilão, choque, piada).
- cam_whip_sai(i, d) no fim de uma cena + cam_whip_entra(i + 1, d) na seguinte: chicote entre duas cenas ligadas.
- cam_sobe(i, d, altura): sobe acompanhando algo que cresce (desenhe acima do quadro, com y negativo).
- cam_triunfo(i, d): começa baixo e perto, sobe e abre (vitória, virada).
- cam_arco(i, d, lado): gira em volta da banda ou do grupo; ponha cenário em fundo= e objetos em frente=.
- cam_push(i, d, x, y): avança até o detalhe. cam_recuo(i, d, x, y, zoom): abre e revela o tamanho do problema.
- cam_impacto(i, d, t, x, y): batida com tremor (carimbo, porta, queda). cam_treme(i, t) soma o tremor a outra câmera.
- cam_lateral(i, d, lado): acompanha quem anda. cam_parada(i, d): quase parada, para silêncio e tensão.
- cam_lento(i, d, x, y): zoom lento; só para uma palavra ou revelação, no máximo 2 vezes no vídeo.

Expressão planejada por cena (rosto aprovado na ficha):
- Antes de desenhar, planeje em 'cenas' cada personagem de cada cena: função, pid, expressão, ângulo e o motivo,
  tirado do que é falado naquele corte (ex.: "ela acorda com a ideia" -> surpresa).
- Expressões permitidas (as 4 da ficha aprovada): neutra, alegre, surpresa, preocupada. Ângulos: frente, tres_quartos.
  Use tres_quartos quando o personagem olha para alguém ou para um objeto ao lado (com flip=True ele vira para a
  esquerda); frente quando fala com quem assiste.
- Todo personagem aprovado entra na cena por ator(funcao, pid, x, y, s, expressao, angulo, **outros), por exemplo
  ator(sandy, "sa4", 360, 1090, 1.0, "surpresa", "tres_quartos", arm_l=(130, None)). Não passe mouth/brows: a
  expressão manda neles. O pid continua prefixando os ids (as animações por #pid-head etc. funcionam igual).
- A expressão acompanha a história: não repita a mesma expressão em todas as cenas; a virada pede mudança de rosto.
"""

ESQUEMA_CENAS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "comum": {"type": "string"},
        "cenas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"indice": {"type": "integer"}, "resumo": {"type": "string"},
                               "objeto_central": {"type": "boolean"}, "codigo": {"type": "string"},
                               "personagens": {
                                   "type": "array",
                                   "items": {
                                       "type": "object",
                                       "properties": {
                                           "funcao": {"type": "string"}, "pid": {"type": "string"},
                                           "expressao": {"type": "string", "enum": list(EXPRESSOES)},
                                           "angulo": {"type": "string", "enum": ["frente", "tres_quartos"]},
                                           "motivo": {"type": "string"},
                                       },
                                       "required": ["funcao", "pid", "expressao", "angulo", "motivo"],
                                       "additionalProperties": False,
                                   },
                               }},
                "required": ["indice", "resumo", "objeto_central", "personagens", "codigo"],
                "additionalProperties": False,
            },
        },
        "observacoes": {"type": "string"},
    },
    "required": ["comum", "cenas", "observacoes"],
    "additionalProperties": False,
}

ESQUEMA_CONFERENCIA_CENAS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "aprovado": {"type": "boolean"},
        "problemas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"cena": {"type": "integer"}, "problema": {"type": "string"}},
                "required": ["cena", "problema"],
                "additionalProperties": False,
            },
        },
        "resumo": {"type": "string"},
    },
    "required": ["aprovado", "problemas", "resumo"],
    "additionalProperties": False,
}


@dataclass
class Corte:
    indice: int
    inicio_s: float
    fim_s: float
    texto: str  # o que é falado (ou o texto de tela final)
    tipo: str  # capa | narracao | tela_final | loop | proximo (tela de próximo vídeo, YouTube longo)


@dataclass
class ResultadoCenas:
    cortes: list[Corte]
    tentativas: int
    aprovado_pela_conferencia: bool
    problemas: list[dict[str, Any]]
    custo_usd: float
    observacoes: str = ""
    resumos: list[dict[str, Any]] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    refazer: list[int] = field(default_factory=list)  # cenas que ainda precisam ser refeitas


def montar_cortes(sincronia: dict[str, Any], palavras: list[dict[str, Any]], textos_tela_final: list[str],
                  loop: bool = True) -> list[Corte]:
    """Lista de cortes do vídeo: um por frase e por batida, depois a tela final (um por texto) e o loop.

    Sem loop (YouTube longo), o último corte é a tela de próximo vídeo ("proximo").
    """
    marcos: list[float] = []
    for c in sincronia["cenas"]:
        marcos += [c["inicio_s"], *c.get("batidas_s", [])]
    marcos = sorted({round(m, 2) for m in marcos})
    audio, total = float(sincronia["audio_s"]), float(sincronia["total_s"])
    cortes: list[Corte] = []
    limites = marcos + [audio]
    for i, (a, b) in enumerate(zip(limites, limites[1:])):
        fala = " ".join(p["text"] for p in palavras if a - 0.01 <= p["start"] < b - 0.01)
        cortes.append(Corte(i, a, b, fala, "capa" if i == 0 else "narracao"))
    if total - audio < 0.05:  # tela_final_s = 0: a fala vai até o corte e o próprio último corte fecha o loop
        cortes[-1].tipo = "loop" if loop else "proximo"
        return cortes
    n_final = len(textos_tela_final) + 1
    passo = (total - audio) / n_final
    for k in range(n_final):
        a = round(audio + k * passo, 2)
        b = round(total if k == n_final - 1 else audio + (k + 1) * passo, 2)
        ultimo = k == n_final - 1
        fim = "loop" if loop else "proximo"
        cortes.append(Corte(len(cortes), a, b, "" if ultimo else textos_tela_final[k], fim if ultimo else "tela_final"))
    return cortes


def cabecalho_build(titulo: str, numero: int, cortes: list[Corte], audio_s: float, formato: str = "reels") -> str:
    t = [c.inicio_s for c in cortes] + [cortes[-1].fim_s]
    return (f'#!/usr/bin/env python3\n"""Faixa Oculta #{numero}: {titulo}. Gerado pelo Faixa Oculta Studio a partir do roteiro aprovado.\n'
            f'Personagens novos em personagens{numero}.py (nesta pasta). Rode: python3 build.py"""\n'
            "import os, math, re\n"
            "HERE = os.path.dirname(os.path.abspath(__file__))\n"
            'exec(open(os.path.join(HERE, "..", "kit", "carregar.py")).read())\n\n'
            + (f'fos_formato("{formato}")  # Studio: recomposição para outro formato (módulo 6)\n' if formato != "reels" else "")
            + f"AUDIO = {audio_s:.2f}\nDUR = {t[-1]:.2f}\nT = [{', '.join(f'{x:.2f}' for x in t)}]\n\n")


def _pedido_cenas(kit: Kit, projeto: Projeto, numero: int, cortes: list[Corte], cabecalho: str,
                  personagens: dict[str, Any], codigo_personagens: str, correcao: str = "",
                  refazer: dict[int, list[str]] | None = None, estado: dict[str, Any] | None = None) -> Pedido:
    r = projeto.roteiro()
    a = r.parte_a
    linhas = [f"Vídeo #{numero}: {r.titulo}", "",
              f"Título da capa: {a.titulo_tela}" + (f" (em laranja: {', '.join(a.palavras_laranja)})" if a.palavras_laranja else ""),
              f"Objeto central: {a.objeto_central or '(não definido)'}", "", "Personagens aprovados (use estas funções):"]
    linhas += [f"- {p['nome']}: {p['funcao']}(pid, x, y, s, **kw) — {'; '.join(p['tracos'])}" for p in personagens["personagens"]]
    linhas += ["", "Cenas do roteiro (plano do autor, com tempos estimados):"]
    linhas += [f"{c.numero}. {c.inicio_s:g}–{c.fim_s:g}s{' (' + c.rotulo + ')' if c.rotulo else ''}: {c.descricao}" for c in a.cenas]
    linhas += ["", "Cortes do vídeo (tempos reais da narração gravada):"]
    for c in cortes:
        rot = {"capa": "CAPA", "loop": "LOOP (volta à capa)", "tela_final": "TELA FINAL, só texto na tela"}.get(c.tipo, "")
        linhas.append(f"{c.indice}. {c.inicio_s:.2f}–{c.fim_s:.2f}s {rot} «{c.texto}»".replace("  ", " "))
    linhas += ["", "O build.py começa com este cabeçalho (já pronto, não repita):", "```python", cabecalho, "```",
               "Em 'comum' vão as funções e atalhos que mais de uma cena usa (arte da capa, título, NOME...). "
               "Em 'cenas', para cada corte: o resumo, se o objeto central aparece, o plano de personagens e em 'codigo' "
               "só o add(i, ...) daquela cena (e algum def só dela). Sem finish()."]
    if refazer:
        linhas = [f"Vídeo #{numero}: {r.titulo}. REFAZER SÓ AS CENAS {', '.join(map(str, sorted(refazer)))}; as outras "
                  "já passaram e ficam como estão.", "", "Código comum atual (já carregado):", "```python",
                  (estado or {}).get("comum", ""), "```"]
        for i in sorted(refazer):
            c = cortes[i]
            linhas += ["", f"Cena {i} ({c.tipo}) {c.inicio_s:.2f}–{c.fim_s:.2f}s «{c.texto}»", "Código atual:", "```python",
                       (estado or {}).get("blocos", {}).get(str(i), ""), "```", "Problemas:"]
            linhas += [f"- {x}" for x in refazer[i]]
        linhas += ["", "Devolva em 'cenas' só essas cenas, cada uma com plano de personagens e 'codigo' novo. "
                   "Deixe 'comum' vazio para manter o atual (se mudar, mande o comum inteiro e confira as outras cenas)."]
    elif correcao:
        linhas += ["", "A versão anterior teve estes problemas. Corrija todos e devolva tudo de novo:", correcao]
    from ..perfil_longo import REGRAS_CENAS_LONGO, eh_longo, formato_principal

    formato = formato_do_cabecalho(cabecalho)
    principal = formato == formato_principal(r)
    if not principal and not refazer:
        base = projeto.pasta / "cenas" / "estado.json"
        if base.exists():
            ref = json.loads(base.read_text(encoding="utf-8"))
            linhas += ["", "Cenas 9:16 APROVADAS pelo Julio (recomponha cada uma para este formato):", "```python",
                       ref.get("comum", "").rstrip()] + [ref["blocos"][k].strip() for k in sorted(ref.get("blocos", {}), key=int)] + ["```"]
            linhas += ["Plano de expressões aprovado (mantenha):"] + [
                f"{k}: " + ", ".join(f"{x['funcao']} {x['pid']} {x['expressao']} {x['angulo']}" for x in v.get("personagens", []))
                for k, v in sorted(ref.get("plano", {}).items(), key=lambda kv: int(kv[0]))]
    from .moldes import CATALOGO_MOLDES

    regras = REGRAS_CENAS
    if eh_longo(r):
        regras += "\n" + REGRAS_CENAS_LONGO + "\n" + regras_do_formato(LAYOUTS["youtube"], recompor=False)
    elif not principal:
        regras += "\n" + regras_do_formato(LAYOUTS[formato])
    fixo = [regras, CATALOGO_MOLDES, "CATÁLOGO DO KIT (uma linha por peça):\n\n" + kit.catalogo(),
            "MODELO DO build.py:\n\n```python\n" + kit.modelo_build() + "\n```",
            "EXEMPLO (build.py do vídeo mais recente):\n\n```python\n" + kit.exemplo_build() + "\n```"]
    if codigo_personagens and not refazer:
        linhas += ["", f"Código dos personagens novos (personagens{numero}.py, já carregado):", "```python", codigo_personagens, "```"]
    return Pedido(fixo=fixo, mensagem="\n".join(linhas), esquema=ESQUEMA_CENAS, esforco="high", max_tokens=96000)


def _pedido_conferencia(projeto: Projeto, cortes: list[Corte], folha: Path, ficha: Path | None) -> Pedido:
    a = projeto.roteiro().parte_a
    linhas = ["Confira a folha de cenas de um vídeo do canal Faixa Oculta (cada quadro é o primeiro instante da cena; "
              "a animação vem depois). " + ("A segunda imagem é a ficha de personagens aprovada." if ficha else ""),
              f"Título da capa: {a.titulo_tela}. Objeto central: {a.objeto_central}.",
              "Confira em cada cena: combina com o que é falado; personagens iguais à ficha e nomeados na 1ª aparição; "
              "objeto central presente quando o roteiro pede; nada cortado, sobreposto ou fora do lugar; nenhum texto na "
              "faixa da legenda (76% a 87% da altura); cenas diferentes entre si; capa com título grande na área segura "
              "(20% a 80% da altura) e palavra-chave em laranja; última cena igual à capa (loop).", ""]
    linhas += [f"{c.indice}. {c.tipo}: «{c.texto}»" for c in cortes]
    linhas += ["", "Aprove só sem nenhum problema. Diga o número da cena e o que corrigir."]
    imagens = [folha] + ([ficha] if ficha else [])
    return Pedido(fixo=[REGRAS_CENAS], mensagem="\n".join(linhas), imagens=imagens, esquema=ESQUEMA_CONFERENCIA_CENAS,
                  esforco="high", max_tokens=16000)


def montar_folha_html(cortes: list[Corte], cenas: list[dict[str, Any]], css: str, colunas: int = 5,
                      escala: float = 0.3, plano: list[dict[str, Any]] | None = None,
                      lay: Layout | None = None) -> tuple[str, int, int]:
    """Página com todas as cenas (miniaturas no tamanho do formato) e o texto de cada uma. Devolve (html, largura, altura)."""
    lay = lay or LAYOUTS["reels"]
    if lay.largura > lay.altura:
        escala, colunas = escala * 0.75, max(2, colunas - 2)
    W, H = lay.largura, lay.altura
    w, h = int(W * escala), int(H * escala)
    cel_h = h + 90
    rostos = {int(c.get("indice", -1)): ", ".join(f"{p['funcao']} {p['expressao']}{' 3/4' if p['angulo'] == 'tres_quartos' else ''}"
                                                  for p in c.get("personagens", [])) for c in (plano or [])}
    linhas = (len(cortes) + colunas - 1) // colunas
    larg, alt = colunas * (w + 12) + 12, linhas * (cel_h + 12) + 12
    por_inicio = {round(c["inicio"], 2): c for c in cenas}
    celulas = []
    for c in cortes:
        cena = por_inicio.get(round(c.inicio_s, 2))
        if cena is None:
            miolo = '<div class="falta">sem cena</div>'
        else:
            miolo = (f'<div class="mini" style="transform:scale({escala})"><div id="root">'
                     f'<div class="paper{" dark" if cena.get("dark") else ""}"></div>'
                     f'<svg class="art" viewBox="0 0 {W} {H}">{cena["art"]}</svg>{cena["over"]}</div></div>')
        celulas.append(f'<div class="cel"><div class="quadro" style="width:{w}px;height:{h}px">{miolo}'
                       f'<div class="legenda"></div></div><p><b>{c.indice}</b> {c.inicio_s:.2f}s · '
                       f'{html.escape(c.tipo if c.tipo != "narracao" else "")} {html.escape(c.texto[:70])}'
                       + (f'<br><i>{html.escape(rostos[c.indice][:60])}</i>' if rostos.get(c.indice) else "") + '</p></div>')
    pagina = f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=League+Gothic&family=Inter:wght@400;900&display=block">
<style>
{css}
body {{ margin:0; background:#d8cfb8; font-family:Inter, Helvetica, Arial, sans-serif; }}
.grade {{ display:grid; grid-template-columns:repeat({colunas}, {w}px); gap:12px; padding:12px; }}
.cel p {{ margin:4px 0 0; font-size:12px; line-height:1.25; height:76px; overflow:hidden; color:#221d19; }}
.cel p i {{ color:#7a4a1c; }}
.quadro {{ position:relative; overflow:hidden; border:2px solid #221d19; }}
.mini {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; transform-origin:0 0; }}
.mini svg.art {{ width:{W}px; height:{H}px; }}
.legenda {{ position:absolute; left:0; right:0; top:{lay.legenda[0] * escala:.0f}px; height:{(lay.legenda[1] - lay.legenda[0]) * escala:.0f}px; background:rgba(192,57,43,.18); }}
.falta {{ color:#C0392B; font-weight:900; padding:20px; }}
</style></head><body><div class="grade">{''.join(celulas)}</div></body></html>"""
    return pagina, larg, alt


def _problemas_estrutura(cortes: list[Corte], previa: dict[str, Any]) -> list[dict[str, Any]]:
    if previa.get("erro"):
        return [{"cena": -1, "problema": f"o build não rodou: {previa['erro']}"}]
    problemas: list[dict[str, Any]] = []
    inicios = [round(c["inicio"], 2) for c in previa["cenas"]]
    sids = [c["sid"] for c in previa["cenas"]]
    for c in cortes:
        n = inicios.count(round(c.inicio_s, 2))
        if n == 0:
            problemas.append({"cena": c.indice, "problema": f"falta o add({c.indice}, ...)"})
        elif n > 1:
            problemas.append({"cena": c.indice, "problema": f"add({c.indice}, ...) aparece {n} vezes"})
    for s in sorted({s for s in sids if sids.count(s) > 1}):
        problemas.append({"cena": -1, "problema": f"o nome de cena '{s}' se repete"})
    return problemas


def conferir_camera(cortes: list[Corte], previa: dict[str, Any]) -> list[dict[str, Any]]:
    """Cada cena de narração tem câmera própria, sem repetir a anterior e sem virar tudo zoom lento.

    Só vale para vídeo de verdade (8 cenas de narração ou mais)."""
    por_inicio = {round(c["inicio"], 2): c.get("cameras", []) for c in previa.get("cenas", [])}
    cenas = [(c.indice, por_inicio.get(round(c.inicio_s, 2), [])) for c in cortes if c.tipo == "narracao"]
    if len(cenas) < 8:
        return []
    problemas = [{"cena": i, "problema": "sem movimento de câmera: use camera() e uma das cam_*"} for i, cams in cenas if not cams]
    for (_, a), (i, b) in zip(cenas, cenas[1:]):
        if a and b and a[0] == b[0] and a[0] != "whip":
            problemas.append({"cena": i, "problema": f"câmera '{b[0]}' igual à da cena anterior: escolha outra"})
    lentas = [i for i, cams in cenas if "lento" in cams]
    problemas += [{"cena": i, "problema": "zoom lento demais no vídeo (no máximo 2 cenas): use outra câmera"} for i in lentas[2:]]
    return problemas


_MARCA = re.compile(r'data-fos-ator="([^"]+)" data-fos-pid="([^"]+)" data-fos-expressao="([^"]+)" data-fos-angulo="([^"]+)"')
_CABECA = re.compile(r'id="([A-Za-z0-9_]+)-head"')


def atores_da_cena(arte: str) -> list[dict[str, str]]:
    """Os personagens que a cena desenhou com ator(), lidos das marcas no SVG."""
    return [{"funcao": m[1], "pid": m[2], "expressao": m[3], "angulo": m[4]} for m in _MARCA.finditer(arte)]


def conferir_expressoes(cortes: list[Corte], plano: list[dict[str, Any]], previa: dict[str, Any],
                        aprovados: set[str]) -> tuple[list[dict[str, Any]], list[str]]:
    """Confere cada cena contra o plano de expressões. Devolve (problemas, avisos)."""
    problemas: list[dict[str, Any]] = []
    avisos: list[str] = []
    por_indice = {int(c.get("indice", -1)): c for c in plano}
    inicio_para_indice = {round(c.inicio_s, 2): c.indice for c in cortes}
    usadas: list[str] = []
    for cena in previa.get("cenas", []):
        i = inicio_para_indice.get(round(cena["inicio"], 2))
        if i is None:
            continue
        planejados = por_indice.get(i, {}).get("personagens", [])
        desenhados = atores_da_cena(cena["art"])
        for p in planejados:
            if p["funcao"] not in aprovados:
                problemas.append({"cena": i, "problema": f"{p['funcao']} não é personagem aprovado na ficha"})
            achou = [d for d in desenhados if d["pid"] == p["pid"]]
            if not achou:
                problemas.append({"cena": i, "problema": f"o plano tem {p['funcao']} ({p['pid']}), mas a cena não "
                                                         f"desenha ator({p['funcao']}, \"{p['pid']}\", ...)"})
                continue
            d = achou[0]
            if (d["funcao"], d["expressao"], d["angulo"]) != (p["funcao"], p["expressao"], p["angulo"]):
                problemas.append({"cena": i, "problema": f"{p['pid']}: o plano pede {p['funcao']} {p['expressao']} "
                                                         f"{p['angulo']}, a cena desenhou {d['funcao']} {d['expressao']} {d['angulo']}"})
            usadas.append(p["expressao"])
        pids_plano = {p["pid"] for p in planejados}
        for d in desenhados:
            if d["pid"] not in pids_plano:
                problemas.append({"cena": i, "problema": f"{d['funcao']} ({d['pid']}) está na cena mas não no plano"})
        marcados = {d["pid"] for d in desenhados}
        soltos = sorted({c for c in _CABECA.findall(cena["art"]) if not any(c.startswith(m) for m in marcados)})
        if soltos:
            avisos.append(f"cena {i}: rosto desenhado sem ator() ({', '.join(soltos)}); a expressão não foi conferida")
    if len(usadas) >= 4 and len(set(usadas)) == 1:
        problemas.append({"cena": -1, "problema": f"todas as cenas com personagem usam a mesma expressão ({usadas[0]}); "
                                                  "a expressão tem que acompanhar a história"})
    return problemas, avisos


@dataclass
class ContextoCenas:
    pasta: Path
    cortes: list[Corte]
    numero: int
    personagens: dict[str, Any]
    codigo_personagens: str
    extras: dict[str, str] | None
    cabecalho: str
    ficha: Path
    lay: Layout = LAYOUTS["reels"]


def formato_do_cabecalho(cabecalho: str) -> str:
    m = re.search(r'^fos_formato\("(\w+)"\)', cabecalho, re.M)
    return m.group(1) if m else "reels"


def normalizar_formato(projeto: Projeto, formato: str = "reels") -> str:
    """O formato principal do perfil (16:9 no YouTube longo) é sempre "reels" por dentro: mora em cenas/."""
    from ..perfil_longo import formato_principal

    return "reels" if formato == formato_principal(projeto.roteiro()) else formato


def pasta_do_formato(projeto: Projeto, formato: str = "reels") -> Path:
    formato = normalizar_formato(projeto, formato)
    return projeto.pasta / "cenas" if formato == "reels" else projeto.pasta / "cenas" / "formatos" / formato


def base_aprovada(projeto: Projeto) -> str:
    """Impressão das cenas principais aprovadas e dos tempos da narração: muda se algo for refeito."""
    import hashlib

    h = hashlib.sha256()
    for arq in (projeto.pasta / "cenas" / "aprovado.json", projeto.pasta / "audio" / "sincronia.json"):
        h.update(arq.read_bytes() if arq.exists() else b"-")
    return h.hexdigest()[:16]


def preparar_cenas(config: Config, projeto: Projeto, kit: Kit, formato: str = "reels") -> ContextoCenas:
    formato = normalizar_formato(projeto, formato) if formato in LAYOUTS else formato
    if formato not in LAYOUTS:
        raise ErroProjeto(f"Formato desconhecido: {formato}.", f"Os formatos são: {', '.join(LAYOUTS)}.")
    if formato == "reels":
        projeto.pode_comecar("cenas")
    elif projeto.estado.etapas["cenas"].situacao != "aprovada":
        raise ErroProjeto("Os outros formatos recompõem as cenas do 9:16 aprovadas, e elas ainda não foram aprovadas.",
                          f"Aprove as cenas primeiro: fos aprovar {projeto.id} cenas")
    if projeto.estado.etapas["narracao"].situacao not in ("aprovada", "pronta"):
        raise ErroProjeto("As cenas seguem os tempos da narração, que ainda não foi feita.",
                          "Mande a faixa de narração primeiro (fos narracao).")
    pasta = pasta_do_formato(projeto, formato)
    pasta.mkdir(parents=True, exist_ok=True)
    sinc = json.loads((projeto.pasta / "audio" / "sincronia.json").read_text(encoding="utf-8"))
    palavras = json.loads((projeto.pasta / "audio" / "palavras.json").read_text(encoding="utf-8"))
    pers = json.loads((projeto.pasta / "personagens" / "personagens.json").read_text(encoding="utf-8"))
    roteiro = projeto.roteiro()
    from ..perfil_longo import eh_longo

    longo = eh_longo(roteiro)
    cortes = montar_cortes(sinc, palavras, roteiro.parte_a.textos_tela_final, loop=not longo)
    quadro = "youtube" if longo and formato == "reels" else formato  # "reels" = formato principal do perfil
    numero = int(pers.get("numero") or kit.ultimo_numero() + 1)
    arq_pers = pers.get("arquivo_codigo") or ""
    codigo_pers = (projeto.pasta / "personagens" / arq_pers).read_text(encoding="utf-8") if arq_pers else ""
    extras = {a.name: a.read_text(encoding="utf-8") for a in sorted((projeto.pasta / "personagens").glob("personagens*.py"))}
    return ContextoCenas(pasta=pasta, cortes=cortes, numero=numero, personagens=pers, codigo_personagens=codigo_pers,
                         extras=extras or None,
                         cabecalho=cabecalho_build(roteiro.titulo, numero, cortes, float(sinc["audio_s"]), quadro),
                         ficha=projeto.pasta / "personagens" / "ficha.png", lay=LAYOUTS[quadro])


def pedido_cenas(config: Config, projeto: Projeto, kit: Kit | None = None, formato: str = "reels") -> Pedido:
    kit = kit or Kit(config.pastas.kit)
    from ..cache import cenas_reaproveitaveis

    c = preparar_cenas(config, projeto, kit, formato)
    from ..cache import assinatura_roteiro

    reuso, refazer = cenas_reaproveitaveis(c.pasta, c.cortes, assinatura_roteiro(projeto) if formato == "reels" else None)
    if reuso is not None and refazer:  # só as cenas cuja fala mudou
        return _pedido_cenas(kit, projeto, c.numero, c.cortes, c.cabecalho, c.personagens, c.codigo_personagens,
                             refazer=refazer, estado=reuso)
    return _pedido_cenas(kit, projeto, c.numero, c.cortes, c.cabecalho, c.personagens, c.codigo_personagens)


def ler_resposta(dados: dict[str, Any], anterior: dict[str, Any] | None, n_cortes: int) -> dict[str, Any]:
    """Junta a resposta da IA com o que já existia: resposta parcial (só algumas cenas) mantém as outras."""
    cenas = dados.get("cenas", [])
    if "codigo" in dados and not any(c.get("codigo") for c in cenas):  # formato antigo: um código só
        return {"comum": dados["codigo"], "blocos": {}, "plano": {str(c["indice"]): c for c in cenas}, "refeitas": {}}
    blocos = {str(int(c["indice"])): c.get("codigo", "") for c in cenas}
    plano = {str(int(c["indice"])): {k: v for k, v in c.items() if k != "codigo"} for c in cenas}
    if anterior and anterior.get("blocos") and len(blocos) < n_cortes:
        refeitas = dict(anterior.get("refeitas", {}))
        for k in blocos:
            refeitas[k] = refeitas.get(k, 0) + 1
        return {"comum": dados.get("comum") or anterior["comum"], "blocos": {**anterior["blocos"], **blocos},
                "plano": {**anterior.get("plano", {}), **plano}, "refeitas": refeitas}
    return {"comum": dados.get("comum", ""), "blocos": blocos, "plano": plano, "refeitas": {}}


def montar_codigo(estado: dict[str, Any], linhas_cabecalho: int) -> tuple[str, list[tuple[int, int, int]]]:
    """Código do build (comum + cenas em ordem) e o trecho de linhas de cada cena: [(cena, primeira, última)]."""
    partes, trechos = [estado["comum"].rstrip() + "\n"], []
    linha = linhas_cabecalho + partes[0].count("\n") + 1
    for k in sorted(estado["blocos"], key=int):
        bloco = "\n" + estado["blocos"][k].strip() + "\n"
        trechos.append((int(k), linha, linha + bloco.count("\n")))
        linha += bloco.count("\n")
        partes.append(bloco)
    return "".join(partes), trechos


def _cena_da_linha(erro: str, trechos: list[tuple[int, int, int]]) -> int:
    m = re.search(r"linha (\d+) do build", erro)
    if m:
        n = int(m.group(1))
        for cena, a, b in trechos:
            if a <= n <= b:
                return cena
    return -1


def gerar_cenas(config: Config, projeto: Projeto, cliente: ClienteBase, kit: Kit | None = None,
                conferir_visual: bool = True, limite: int | None = None, medir_layout: bool = True,
                formato: str = "reels", entrega: bool = False) -> ResultadoCenas:
    """Gera as cenas e confere cena a cena; quando só algumas falham, pede de novo só essas.

    entrega=True: o cliente traz um desenho novo já feito, que vale mais que as cenas aprovadas guardadas."""
    from .medir import conferir_cenas

    kit = kit or Kit(config.pastas.kit)
    ctx = preparar_cenas(config, projeto, kit, formato)
    pasta, cortes, numero, cabecalho, ficha, extras = ctx.pasta, ctx.cortes, ctx.numero, ctx.cabecalho, ctx.ficha, ctx.extras
    pers, codigo_pers = ctx.personagens, ctx.codigo_personagens
    limite = limite or max(1, config.geracao.max_regeracoes_por_cena) + 1
    por_cena = max(1, config.geracao.max_regeracoes_por_cena)
    from ..cache import cenas_reaproveitaveis

    arq_estado = pasta / "estado.json"
    estado = json.loads(arq_estado.read_text(encoding="utf-8")) if arq_estado.exists() else None
    from ..cache import assinatura_roteiro

    reuso, refazer_inicial = cenas_reaproveitaveis(pasta, cortes, assinatura_roteiro(projeto))
    if reuso is not None:
        estado = reuso
        projeto.log.info("cenas", f"Reaproveitando {len(cortes) - len(refazer_inicial)} cena(s) já aprovada(s)"
                         + (f"; refazer só {sorted(refazer_inicial)}." if refazer_inicial else "."))
    gasto_inicial = cliente.gasto_usd
    correcao, problemas, aprovado, obs, avisos = "", [], False, "", []
    refazer: dict[int, list[str]] = dict(refazer_inicial)
    pular_ia = reuso is not None and not refazer_inicial and not entrega  # tudo aprovado: só confere de novo, sem IA
    proximo: Pedido | None = None
    tentativa = 0
    aprovados = {x["funcao"] for x in pers.get("personagens", [])}
    for tentativa in range(1, limite + 1):
        ja_aprovadas = pular_ia
        if pular_ia:
            pular_ia = False
            projeto.log.info("cenas", "Todas as cenas vêm do cache de aprovadas; só confiro de novo, sem IA.")
        else:
            alvo = f"as cenas {sorted(refazer)}" if refazer else f"as {len(cortes)} cenas"
            projeto.log.info("cenas", f"Pedindo {alvo} à IA (tentativa {tentativa} de {limite}).")
            pedido = _pedido_cenas(kit, projeto, numero, cortes, cabecalho, pers, codigo_pers, correcao, refazer or None, estado)
            dados = cliente.pedir(pedido, usar_cache=not (correcao or refazer)).json()
            estado = ler_resposta(dados, estado if refazer or (estado and len(dados.get("cenas", [])) < len(cortes)) else None,
                                  len(cortes))
            obs = dados.get("observacoes", "") or obs
        codigo, trechos = montar_codigo(estado, cabecalho.count("\n"))
        arq_estado.write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")
        (pasta / "build.py").write_text(cabecalho + codigo.rstrip() + "\n\nfinish()\n", encoding="utf-8")
        resumos = [estado["plano"][k] for k in sorted(estado["plano"], key=int)]
        problemas = [{"cena": -1, "problema": p} for p in conferir_codigo(codigo)]
        if "finish(" in codigo:
            problemas.append({"cena": -1, "problema": "não chame finish(); o Studio chama no fim"})
        for cena, _, _ in trechos:
            if not re.search(rf"\badd\(\s*{cena}\s*,", estado["blocos"][str(cena)]):
                problemas.append({"cena": cena, "problema": f"o código da cena {cena} não tem add({cena}, ...)"})
        previa: dict[str, Any] = {"cenas": []}
        if not problemas:
            try:
                previa = kit.previa_build(cabecalho, codigo, extras)
            except ErroDesenho as e:
                previa = {"erro": e.mensagem, "cenas": []}
            if previa.get("erro"):
                problemas = [{"cena": _cena_da_linha(previa["erro"], trechos), "problema": f"o build não rodou: {previa['erro']}"}]
            else:
                problemas = _problemas_estrutura(cortes, previa)
        if not problemas:
            problemas, avisos = conferir_expressoes(cortes, resumos, previa, aprovados)
        if not problemas and any(c.tipo == "proximo" for c in cortes):  # YouTube longo: fundo sempre pautado
            from ..perfil_longo import problemas_de_fundo

            por_inicio = {round(x["inicio"], 2): x for x in previa.get("cenas", [])}
            pares = [(c.indice, por_inicio[round(c.inicio_s, 2)]) for c in cortes if round(c.inicio_s, 2) in por_inicio]
            problemas = problemas_de_fundo([p[1] for p in pares], [p[0] for p in pares])
        if not problemas and not ja_aprovadas:
            problemas = conferir_camera(cortes, previa)
        if not problemas and medir_layout:
            try:
                problemas = conferir_cenas(cortes, previa, ctx.lay)
            except ErroRasterizar as e:
                projeto.log.aviso("cenas", f"Sem medição automática do layout: {e.mensagem}")
        if previa.get("cenas"):
            pagina, larg, alt = montar_folha_html(cortes, previa["cenas"], previa.get("css", ""), plano=resumos, lay=ctx.lay)
            (pasta / "folha.html").write_text(pagina, encoding="utf-8")
            (pasta / "folha.json").write_text(json.dumps([larg, alt]), encoding="utf-8")
        if not problemas and ja_aprovadas:
            aprovado = True
        elif not problemas and conferir_visual:
            try:
                png = para_png(pasta / "folha.html", pasta / "folha.png", larg, alt)
                conf = cliente.pedir(_pedido_conferencia(projeto, cortes, png, ficha if ficha.exists() else None)).json()
                problemas = [] if conf["aprovado"] else list(conf["problemas"])
                aprovado = bool(conf["aprovado"]) and not problemas
                projeto.log.info("cenas", f"Conferência visual: {conf['resumo']}")
            except ErroRasterizar as e:
                projeto.log.aviso("cenas", f"Sem conferência automática: {e.mensagem}")
                problemas, aprovado = [], False
        if not problemas or aprovado:
            refazer = {}
            break
        por_cena_ok = estado["blocos"] and all(p["cena"] >= 0 for p in problemas)
        if por_cena_ok:
            refazer = {}
            for p in problemas:
                refazer.setdefault(int(p["cena"]), []).append(p["problema"])
            esgotadas = [i for i in refazer if estado["refeitas"].get(str(i), 0) >= por_cena]
            if esgotadas:
                projeto.log.aviso("cenas", f"Cenas {esgotadas} já foram refeitas {por_cena} vezes; paro para o Julio decidir.")
                break
            correcao = ""
        else:
            refazer = {}
            correcao = "\n".join(f"- cena {p['cena']}: {p['problema']}" if p["cena"] >= 0 else f"- {p['problema']}" for p in problemas)
        projeto.log.aviso("cenas", f"Tentativa {tentativa}: {len(problemas)} problema(s). "
                          + " ".join(f"[{p['cena']}] {p['problema']}" for p in problemas))
        proximo = _pedido_cenas(kit, projeto, numero, cortes, cabecalho, pers, codigo_pers, correcao, refazer or None, estado)
    custo = round(cliente.gasto_usd - gasto_inicial, 4)
    resumos = [estado["plano"][k] for k in sorted(estado["plano"], key=int)] if estado else []
    r = ResultadoCenas(cortes=cortes, tentativas=tentativa, aprovado_pela_conferencia=aprovado, problemas=problemas,
                       custo_usd=custo, observacoes=obs, resumos=resumos, avisos=avisos,
                       refazer=sorted(refazer) if problemas else [])
    if problemas and proximo is not None:
        from ..servico import _pedido_em_texto

        (pasta / "pedido.md").write_text(_pedido_em_texto(proximo), encoding="utf-8")
    (pasta / "expressoes.json").write_text(json.dumps(
        [{"indice": c.get("indice"), "personagens": c.get("personagens", [])} for c in resumos], ensure_ascii=False, indent=1),
        encoding="utf-8")
    (pasta / "cenas.json").write_text(json.dumps(asdict(r), ensure_ascii=False, indent=1), encoding="utf-8")
    projeto.estado.custos_estimados["cenas"] = round(projeto.estado.custos_estimados.get("cenas", 0) + custo, 4)
    rel = pasta.relative_to(projeto.pasta).as_posix()
    arquivos = [f"{rel}/{n}" for n in ("folha.png", "folha.html", "build.py", "cenas.json", "expressoes.json")
                if (pasta / n).exists()]
    if formato != "reels" and normalizar_formato(projeto, formato) != "reels":  # formato extra
        (pasta / "base.json").write_text(json.dumps({"base": base_aprovada(projeto), "ok": not problemas}), encoding="utf-8")
        situacao = "com problemas" if problemas else "pronto"
        projeto.log.info("cenas", f"Formato {ctx.lay.descricao}: {situacao} ({len(cortes)} cortes). Folha em {rel}/folha.png.")
        projeto.salvar()
        return r
    if problemas:
        quais = f" Refazer só as cenas {r.refazer}." if r.refazer else ""
        projeto.marcar("cenas", "parada", f"Parei depois de {tentativa} tentativa(s): {len(problemas)} problema(s) nas cenas."
                       f"{quais} Você decide.", arquivos)
    else:
        msg = "Cenas prontas e conferidas pela IA." if aprovado else "Cenas prontas e conferidas cena a cena."
        projeto.marcar("cenas", "pronta", f"{msg} {len(cortes)} cortes. Olhe a folha.png e aprove.", arquivos)
        if projeto.estado.aprovar_tudo and aprovado:
            projeto.aprovar("cenas", por="aprovar tudo")
            from ..cache import guardar_cenas

            guardar_cenas(projeto)
    projeto.salvar()
    return r
