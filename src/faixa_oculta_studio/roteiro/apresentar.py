"""Mostra o roteiro separado em partes, para o Julio conferir a conversão antes de aprovar."""

from __future__ import annotations

from .modelo import Roteiro


def roteiro_em_markdown(r: Roteiro) -> str:
    a, b = r.parte_a, r.parte_b
    L: list[str] = [f"# {r.titulo or '(sem título)'}", ""]
    origem = "formato A/B" if r.origem == "ab" else "texto livre convertido para A/B"
    L.append(f"Lido do {origem}. Confira se cada parte caiu no lugar certo antes de aprovar.")
    if r.pendencias:
        L += ["", "## Não consegui ler", ""] + [f"- {p}" for p in r.pendencias]
    if r.avaliacao:
        nota = f" (nota {r.nota:g}/10)" if r.nota is not None else ""
        L += ["", f"## Avaliação{nota}", "", r.avaliacao]
    if r.cuidados_factuais:
        L += ["", "## Cuidados factuais", ""] + [f"- {c}" for c in r.cuidados_factuais]

    L += ["", "## Parte A: gerador de vídeo", ""]
    L.append(f"- **Título na tela:** {a.titulo_tela or '(faltando)'}")
    L.append(f"- **Em laranja:** {', '.join(a.palavras_laranja) or '(faltando)'}")
    L.append(f"- **Objeto central:** {a.objeto_central or '(faltando)'}")
    if a.musica_tema:
        vol = a.volume_musica if a.volume_musica is not None else "padrão"
        L.append(f"- **Música-tema:** {a.musica_tema}, volume {vol}; {a.subida_musica or 'sem subida definida'}")
    L += ["", "**Personagens**", ""]
    L += [f"- {p.nome}: {p.descricao}" for p in a.personagens] or ["- (nenhum)"]
    L += ["", "**Cenas**", "", "| # | Tempo | Marca | O que aparece |", "|---|---|---|---|"]
    for c in a.cenas:
        L.append(f"| {c.numero} | {c.inicio_s:g}–{c.fim_s:g}s | {c.rotulo} | {c.descricao.replace('|', '/')} |")
    if a.textos_tela_final:
        L += ["", "**Na tela no final, sem narração**", ""] + [f"- {t}" for t in a.textos_tela_final]

    L += ["", "## Parte B: narração e legenda", ""]
    if b.velocidade or b.alvo_min_s:
        vel = f"{b.velocidade:g}x" if b.velocidade else "padrão"
        alvo = f", alvo {b.alvo_min_s:g}–{b.alvo_max_s:g}s" if b.alvo_min_s and b.alvo_max_s else ""
        L.append(f"Velocidade {vel}{alvo}.")
        L.append("")
    L += ["**Narração**", "", b.narracao, "", "**Legenda SEO**", "", b.legenda_seo or "(faltando)"]
    if b.conferencia_autor:
        L += ["", "**Conferência que veio no roteiro**", ""] + [f"- {c}" for c in b.conferencia_autor]
    return "\n".join(L) + "\n"
