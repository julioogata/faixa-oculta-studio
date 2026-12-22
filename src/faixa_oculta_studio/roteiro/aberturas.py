"""Opções de abertura e capa: três jeitos de começar o mesmo vídeo, sem inventar fato, para o Julio escolher.

A IA (assinatura ou API) escreve; o Studio mede cada uma pelo padrão (tempo da frase, tamanho do título, laranja) e,
com os personagens aprovados, desenha as três capas lado a lado com os moldes locais.
"""

from __future__ import annotations

import json
from typing import Any

from ..ia import Pedido
from .modelo import Roteiro
from .texto import frases, palavras

REGRAS = """Você escreve aberturas para vídeos curtos do canal Faixa Oculta (histórias da música brasileira).
Escreva exatamente 3 opções bem diferentes entre si para começar o MESMO roteiro:
- 'frase': a primeira frase da narração, no lugar da atual. Diz o payoff ou o paradoxo já nos 3 primeiros segundos
  (até 10 palavras), sem contexto antes, sem pergunta genérica, sem "você sabia".
- 'titulo_tela': título da capa em CAIXA ALTA, até 9 palavras, que funcione sozinho como thumbnail.
- 'palavras_laranja': 1 ou 2 palavras exatamente como estão no título: a que carrega a curiosidade.
- 'angulo': o que muda nesta opção (ex.: paradoxo, objeto, conflito entre pessoas, número).
- 'por_que': uma frase curta e calibrada; 'risco': o ponto fraco dela. Nunca prometa viralização.
Use só fatos que estão no roteiro. Não mude nomes, datas nem números, e a frase tem que emendar com a segunda frase atual."""

_TEXTO = {"type": "string"}
ESQUEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"opcoes": {"type": "array", "items": {
        "type": "object",
        "properties": {"angulo": _TEXTO, "frase": _TEXTO, "titulo_tela": _TEXTO,
                       "palavras_laranja": {"type": "array", "items": _TEXTO}, "por_que": _TEXTO, "risco": _TEXTO},
        "required": ["angulo", "frase", "titulo_tela", "palavras_laranja", "por_que", "risco"],
        "additionalProperties": False}}},
    "required": ["opcoes"],
    "additionalProperties": False,
}


def pedido_aberturas(r: Roteiro, pistas: str = "") -> Pedido:
    linhas = [f"Vídeo: {r.titulo}", f"Título atual da capa: {r.parte_a.titulo_tela}", f"Objeto central: {r.parte_a.objeto_central}", "",
              "Narração atual:", r.parte_b.narracao, "", "Cuidados factuais:", *[f"- {c}" for c in r.cuidados_factuais]]
    return Pedido(fixo=[REGRAS] + ([pistas] if pistas else []), mensagem="\n".join(linhas), esquema=ESQUEMA, esforco="high", max_tokens=8000)


def medir_opcao(o: dict[str, Any], palavras_por_segundo: float) -> list[str]:
    """O que na opção foge do padrão do canal (vazio = passou)."""
    p = []
    seg = len(palavras(o["frase"])) / palavras_por_segundo
    if len(frases(o["frase"])) != 1:
        p.append("a abertura tem que ser uma frase só")
    if seg > 3.5:
        p.append(f"a frase leva ~{seg:.1f}s; o payoff tem que caber em 3 a 3,5s")
    t = o["titulo_tela"]
    if t != t.upper():
        p.append("o título não está em caixa alta")
    if len(palavras(t)) > 9:
        p.append("o título passa de 9 palavras")
    if not o["palavras_laranja"] or not all(w in t for w in o["palavras_laranja"]):
        p.append("a palavra laranja não está no título")
    return p


def aplicar_opcao(r: Roteiro, o: dict[str, Any]) -> None:
    """Troca a primeira frase da narração, o título da capa e a palavra laranja."""
    fs = frases(r.parte_b.narracao)
    primeira = o["frase"].strip()
    primeira += "" if primeira[-1:] in ".?!" else "."
    r.parte_b.narracao = " ".join([primeira, *fs[1:]])
    r.parte_a.titulo_tela = o["titulo_tela"].strip()
    r.parte_a.palavras_laranja = list(o["palavras_laranja"])


def em_markdown(r: Roteiro, opcoes: list[dict[str, Any]]) -> str:
    fs = frases(r.parte_b.narracao)
    linhas = [f"# Aberturas: {r.titulo}", "", f"**Atual:** “{fs[0] if fs else ''}” · capa: {r.parte_a.titulo_tela}", ""]
    for k, o in enumerate(opcoes, 1):
        linhas += [f"## Opção {k}: {o['angulo']}", "", f"- Primeira frase: “{o['frase']}”",
                   f"- Capa: {o['titulo_tela']} (laranja: {', '.join(o['palavras_laranja'])})", f"- Por quê: {o['por_que']}",
                   f"- Risco: {o['risco']}", f"- Padrão: {'; '.join(o['problemas']) if o['problemas'] else 'passou'}", ""]
    return "\n".join(linhas)


def desenhar_capas(config: Any, projeto: Any, opcoes: list[dict[str, Any]]) -> str | None:
    """As capas das opções lado a lado, com os personagens aprovados e os moldes locais."""
    from ..desenho.cenas import Corte, cabecalho_build, montar_folha_html
    from ..desenho.formatos import LAYOUTS
    from ..desenho.kit import Kit
    from ..desenho.moldes import rascunho_por_moldes
    from ..desenho.rasterizar import para_png
    from ..perfil_longo import eh_longo

    arq = projeto.pasta / "personagens" / "personagens.json"
    if projeto.estado.etapas["personagens"].situacao != "aprovada" or not arq.exists():
        return None
    pers = json.loads(arq.read_text(encoding="utf-8"))
    extras = {a.name: a.read_text(encoding="utf-8") for a in (projeto.pasta / "personagens").glob("personagens*.py")}
    formato = "youtube" if eh_longo(projeto.roteiro()) else "reels"
    cortes = [Corte(k, 2.0 * k, 2.0 * k + 2, f"opção {k + 1}: {o['angulo']}", "capa") for k, o in enumerate(opcoes)]
    codigo = ""
    for c, o in zip(cortes, opcoes):
        r = rascunho_por_moldes([c], pers["personagens"], o["titulo_tela"], o["palavras_laranja"])
        codigo += r["cenas"][0]["codigo"].replace('"capa"', f'"capa{c.indice}"', 1) + "\n"
    cab = cabecalho_build("capas", int(pers.get("numero") or 0), cortes, 2.0 * len(cortes), formato)
    previa = Kit(config.pastas.kit).previa_build(cab, codigo, extras)
    if previa.get("erro"):
        projeto.log.aviso("aberturas", f"Não consegui desenhar as capas: {previa['erro']}")
        return None
    pagina, larg, alt = montar_folha_html(cortes, previa["cenas"], previa["css"], colunas=len(cortes), escala=.5, lay=LAYOUTS[formato])
    pasta = projeto.pasta / "aberturas"
    (pasta / "capas.html").write_text(pagina, encoding="utf-8")
    return str(para_png(pasta / "capas.html", pasta / "capas.png", larg, alt))
