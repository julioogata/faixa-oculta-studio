"""Moldes locais (módulo 5): cenas montadas só com peças do kit, no Mac, sem IA e sem rede.

Os moldes ficam em pecas/personagens998.py (m_capa, m_personagem, m_dupla, m_objeto, m_tela_final) e entram em
todo build do Studio. Dois usos:
- a IA pode escrever uma cena como add(i, *m_personagem(...)): uma linha em vez de dezenas (menos tokens);
- `fos cenas --moldes` monta um rascunho inteiro aqui mesmo, a partir do roteiro e da narração, que passa pelas
  mesmas conferências (build, expressões, título 20–80%, loop) e pela sua aprovação.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from . import cinema

CATALOGO_MOLDES = """Moldes locais (peças do Studio, opcionais): uma cena inteira numa linha, add(i, *molde(...)).
Use quando a cena for simples; para algo especial, desenhe com as peças do kit como sempre.
- m_capa(i, apelido, [(funcao, expressao[, angulo]), ...até 3], titulo_html, nomes=("NOME", ...), fundo="pautado")
  -> capa e loop (chame igual nas duas); título com <br> entre linhas e a palavra-chave em ORD(); bonecos abaixo.
- m_personagem(i, apelido, (funcao, expressao[, angulo]), carimbo="", quando=None, nome="", fundo="pautado",
  objeto=None, **outros do boneco) -> um personagem; com objeto=("ideia",) ele olha para o objeto ao lado.
- m_dupla(i, apelido, (f1, expr1), (f2, expr2), carimbo="", quando=None, nomes=(), fundo="pautado")
  -> dois personagens frente a frente (três-quartos).
- m_objeto(i, apelido, objeto, carimbo="", quando=None, fundo="pautado", spec=None) -> o objeto central grande.
  objeto: ("disco", "LINHA 1", "LINHA 2") | ("ano", "1997") | ("ideia",) | ("duvida",) | ("fita", "RÓTULO") | ("notas",)
- m_tela_final(i, apelido, ["LINHA", ...], spec=(funcao, "alegre"), fundo="pautado") -> chamadas da tela final.
- m_proximo(i, apelido, ("ASSISTA O", "PRÓXIMO VÍDEO"), spec=(funcao, "alegre")) -> YouTube longo: última cena,
  sem loop, com o lado direito livre para o elemento de tela final do YouTube.
quando = segundo (do vídeo) em que o carimbo bate; fundo "pautado" (padrão) ou os raios já usados no canal
(raios_laranja, raios_azul, raios_verde, raios_rosa, raios_roxo, raios_vermelho). Os pids saem p{i}, p{i}a/p{i}b
(dupla) e cp{i}{k} (capa): use esses no plano de expressões."""

_ANO = re.compile(r"\b(1[89]\d\d|20\d\d)\b")
_PALAVRAS_EXPR = {
    "surpresa": ("acordou", "descobriu", "de repente", "ninguem", "nunca", "surpresa", "!"),
    "preocupada": ("problema", "medo", "triste", "proib", "sumiu", "morreu", "perdeu", "brig", "segredo", "nao pod"),
    "alegre": ("sucesso", "hit", "feliz", "cantou", "amor", "conseguiu", "ganhou", "vendeu", "festa", "riu"),
}
_OBJETOS = (
    (("disco", "hit", "sucesso", "vendeu", "lancou", "album"), "disco"),
    (("ideia", "pensou", "sonho", "sonhou", "inspir"), "ideia"),
    (("fita", "gravou", "gravacao", "secretaria", "cassete"), "fita"),
    (("por que", "segredo", "misterio", "ninguem sabe", "duvida", "?"), "duvida"),
)
_VAZIAS = {"de", "da", "do", "das", "dos", "e", "o", "a", "os", "as", "um", "uma", "que", "em", "no", "na", "pra",
           "para", "com", "se", "foi", "ele", "ela", "mas", "por", "seu", "sua"}


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def expressao_do_texto(texto: str, anterior: str | None = None) -> str:
    """Expressão pelo que é falado; sem pista, alterna neutra/alegre para o rosto não ficar igual em toda cena."""
    t = _sem_acento(texto)
    for expr in ("surpresa", "preocupada", "alegre"):
        if any(p in t for p in _PALAVRAS_EXPR[expr]):
            return expr
    return "alegre" if anterior == "neutra" else "neutra"


def palavra_chave(texto: str, laranjas: list[str], evitar: set[str] | None = None) -> str:
    """A palavra do carimbo: uma palavra laranja do roteiro falada no trecho; senão a palavra que dá o objeto ou a
    emoção do trecho; senão a mais longa (sem nomes de personagem, que já entram na etiqueta)."""
    t = _sem_acento(texto)
    for p in laranjas:
        if _sem_acento(p) in t:
            return p.upper()
    evitar = evitar or set()
    palavras = [re.sub(r"[^\wÀ-ú]", "", w) for w in texto.split()]
    palavras = [w for w in palavras if w and _sem_acento(w) not in _VAZIAS and _sem_acento(w) not in evitar]
    gatilhos = [k for ch, _ in _OBJETOS for k in ch] + [k for ks in _PALAVRAS_EXPR.values() for k in ks]
    for w in palavras:
        if any(_sem_acento(w).startswith(g) for g in gatilhos if len(g) > 2 and " " not in g):
            return w.upper()
    return max(palavras, key=len).upper() if palavras else ""


def _py(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False)


def _titulo_html(titulo: str, laranjas: list[str]) -> str:
    """Título da capa em até 3 linhas, com a(s) palavra(s) laranja do roteiro em ORD()."""
    palavras, linhas, atual = titulo.upper().split(), [], ""
    alvo = max(8, len(titulo) // 3 + 1)
    for w in palavras:
        if atual and len(atual) + 1 + len(w) > alvo and len(linhas) < 2:
            linhas.append(atual)
            atual = w
        else:
            atual = f"{atual} {w}".strip()
    linhas.append(atual)
    laranja = {_sem_acento(p) for x in laranjas for p in x.split()}
    if not laranja and palavras:
        laranja = {_sem_acento(max(palavras, key=len))}
    partes = []
    for linha in linhas:
        partes.append(" ".join("{ORD(" + _py(w) + ")}" if _sem_acento(re.sub(r"[^\wÀ-ú]", "", w)) in laranja else w
                               for w in linha.split()))
    return "f'" + "<br>".join(partes).replace("'", "’") + "'"


def rascunho_por_moldes(cortes: list[Any], personagens: list[dict[str, Any]], titulo: str,
                        laranjas: list[str] | None = None, objeto_central: str = "") -> dict[str, Any]:
    """Uma resposta no mesmo formato da IA (comum + cenas com plano e código), montada só com os moldes."""
    laranjas = laranjas or []
    chars = [(p["funcao"], p.get("nome") or p["funcao"]) for p in personagens]
    nomes = {_sem_acento(n.split()[0]): (f, n) for f, n in chars if n}
    ja_apareceu: set[str] = set()
    ultima: dict[str, str] = {}
    capa = chars[:3]
    exprs_capa = [("alegre" if k == 0 else "neutra") for k in range(len(capa))]
    cenas = []
    planos_do_video: list[tuple[dict[str, Any], Any, str, tuple[Any, ...]]] = []

    def plano(funcao: str, pid: str, expr: str, angulo: str, motivo: str) -> dict[str, str]:
        return {"funcao": funcao, "pid": pid, "expressao": expr, "angulo": angulo, "motivo": motivo}

    def capa_codigo(i: int) -> tuple[str, list[dict[str, str]]]:
        specs = ", ".join(f'({f}, "{e}")' for (f, _), e in zip(capa, exprs_capa))
        nomes_capa = ", ".join(_py(n.upper()) for _, n in capa) + ("," if len(capa) == 1 else "")
        cod = (f'add({i}, *m_capa({i}, "capa", [{specs}], {_titulo_html(titulo, laranjas)}, '
               f'nomes=({nomes_capa})))')
        return cod, [plano(f, f"cp{i}{k}", e, "frente", "capa: apresenta quem está na história")
                     for k, ((f, _), e) in enumerate(zip(capa, exprs_capa))]

    for c in cortes:
        i, texto = c.indice, c.texto
        if c.tipo in ("capa", "loop"):
            cod, pl = capa_codigo(i)
            if c.tipo == "capa":
                ja_apareceu.update(f for f, _ in capa)
            cenas.append({"indice": i, "resumo": "capa" if c.tipo == "capa" else "loop: volta à capa",
                          "objeto_central": False, "personagens": pl, "codigo": cod})
            continue
        if c.tipo == "proximo":
            pl, spec = [], ""
            if chars:
                spec = f', spec=({chars[0][0]}, "alegre")'
                pl = [plano(chars[0][0], f"p{i}", "alegre", "tres_quartos", "tela de próximo vídeo: aponta para o próximo")]
            cenas.append({"indice": i, "resumo": "tela de próximo vídeo", "objeto_central": False, "personagens": pl,
                          "codigo": f'add({i}, *m_proximo({i}, "proximo"{spec}))'})
            continue
        if c.tipo == "tela_final":
            pl, spec = [], ""
            if chars:
                spec = f', spec=({chars[0][0]}, "alegre")'
                pl = [plano(chars[0][0], f"p{i}", "alegre", "frente", "tela final: convida para seguir")]
            cod = f'add({i}, *m_tela_final({i}, "fim", [{_py(texto.upper())}]{spec}))'
            cenas.append({"indice": i, "resumo": f"tela final: {texto}", "objeto_central": False,
                          "personagens": pl, "codigo": cod})
            continue
        t = _sem_acento(texto)
        citados = []
        for chave, (f, n) in nomes.items():
            if re.search(rf"\b{re.escape(chave)}\b", t) and f not in [x[0] for x in citados]:
                citados.append((f, n))
        kw = palavra_chave(texto, laranjas, set(nomes))
        carimbo = f"f'{{OR({_py(kw)})}}'" if kw else '""'
        ano = _ANO.search(texto)
        apelido = re.sub(r"[^a-z0-9]", "", _sem_acento(kw))[:12] or "cena"

        def expr_de(f: str) -> str:
            e = expressao_do_texto(texto, ultima.get(f))
            ultima[f] = e
            return e

        def nome_se_novo(f: str, n: str) -> str:
            if f in ja_apareceu:
                return ""
            ja_apareceu.add(f)
            return n.upper()

        if ano:
            spec, pl = "", []
            if citados:
                f, n = citados[0]
                e = expr_de(f)
                spec, pl = f', spec=({f}, "{e}")', [plano(f, f"p{i}", e, "tres_quartos", "olha para a data")]
                nome_se_novo(f, n)
            a = ano.group(1)
            cod = f"add({i}, *m_objeto({i}, \"ano{a}\", (\"ano\", \"{a}\"), f'EM {{OR(\"{a}\")}}'{spec}))"
            resumo = f"a data {ano.group(1)}"
            cine = (pl, ("calendario", a), f"f'EM {{OR(\"{a}\")}}'", ("",))
        elif len(citados) >= 2:
            (f1, n1), (f2, n2) = citados[:2]
            e1, e2 = expr_de(f1), expr_de(f2)
            nm = (nome_se_novo(f1, n1), nome_se_novo(f2, n2))
            cod = (f'add({i}, *m_dupla({i}, "{apelido}", ({f1}, "{e1}"), ({f2}, "{e2}"), {carimbo}, '
                   f"nomes=({_py(nm[0])}, {_py(nm[1])})))")
            pl = [plano(f1, f"p{i}a", e1, "tres_quartos", texto), plano(f2, f"p{i}b", e2, "tres_quartos", texto)]
            resumo = f"{n1} e {n2}"
            cine = (pl, None, carimbo, nm)
        elif citados or not chars:
            f, n = citados[0] if citados else (None, "")
            obj = _objeto_do_texto(t)
            if f:
                e = expr_de(f)
                objeto = f', objeto=("{obj}",)' if obj in ("ideia", "duvida") else ""
                nome = nome_se_novo(f, n)
                cod = (f'add({i}, *m_personagem({i}, "{apelido}", ({f}, "{e}"), {carimbo}, '
                       f"nome={_py(nome)}{objeto}))")
                pl = [plano(f, f"p{i}", e, "tres_quartos" if objeto else "frente", texto)]
                resumo = n
                cine = (pl, (obj,) if objeto else None, carimbo, (nome,))
            else:
                cod, pl, resumo = _cena_objeto(i, apelido, obj, carimbo, titulo), [], obj
                cine = (pl, _objeto_cine(obj, titulo), carimbo, ())
        else:  # ninguém citado: o objeto do trecho, com o protagonista olhando
            obj = _objeto_do_texto(t)
            f = chars[0][0]
            e = expr_de(f)
            cod = _cena_objeto(i, apelido, obj, carimbo, titulo, f'({f}, "{e}")')
            pl, resumo = [plano(f, f"p{i}", e, "tres_quartos", texto)], obj
            cine = (pl, _objeto_cine(obj, titulo), carimbo, ())
        cenas.append({"indice": i, "resumo": resumo, "objeto_central": bool(objeto_central and _sem_acento(objeto_central) in t),
                      "personagens": pl, "codigo": cod})
        planos_do_video.append((cenas[-1], c, apelido, cine))
    _dirigir(planos_do_video)
    return {"comum": "# cenas montadas com os moldes locais do Studio (módulo 5)\n", "cenas": cenas,
            "observacoes": "Rascunho local por moldes (sem IA). Confira a folha e ajuste o que quiser."}


def _objeto_cine(obj: str, titulo: str) -> tuple[str, ...]:
    return (obj, *(x[:12] for x in titulo.upper().split()[:2])) if obj == "disco" else (obj,)


def _dirigir(cortes: list[tuple[dict[str, Any], Any, str, tuple[Any, ...]]]) -> None:
    """Direção do rascunho sem IA: um enquadramento e uma câmera por corte, dentro dos limites de cinema.py."""
    anterior, ousou, ousadas, easing = "", False, 0, 0
    for n, (cena, corte, apelido, (pl, objeto, carimbo, nomes)) in enumerate(cortes):
        i, d = cena["indice"], corte.fim_s - corte.inicio_s
        triste = any(p["expressao"] == "preocupada" for p in pl)
        if len(pl) == 2 or not pl:
            opcoes = ("medio", "holandes")
        elif objeto:
            opcoes = ("plongee", "holandes", "medio") if triste else ("medio", "contra", "holandes")
        else:
            opcoes = ("plongee", "aberto", "perto") if triste else ("contra", "perto", "holandes", "medio")
        plano = next(o for o in opcoes[n % len(opcoes):] + opcoes if o != anterior)
        ousada = "orbita" if not pl else "contra" if plano == "contra" else "dolly"
        pode = not ousou and n % 3 == 0 and ousadas < cinema.MAX_OUSADAS - 1 and d >= cinema.TEMPO_MINIMO[ousada]
        if pode:
            camera, ousadas = ousada, ousadas + 1
        elif d >= .8:
            camera, easing = cinema.EASING[easing % 3], easing + 1
        else:
            camera = "leve"
        anterior, ousou = plano, pode
        angulo = "tres_quartos" if len(pl) == 2 or (pl and objeto and plano in ("medio", "holandes")) else "frente"
        for p in pl:
            p["angulo"] = angulo
        atores = ", ".join(f'({p["funcao"]}, "{p["expressao"]}")' for p in pl)
        obj = f", objeto=({', '.join(map(_py, objeto))},)" if objeto else ""
        cena["codigo"] = (f'add({i}, *m_cine({i}, "{apelido}", "pautado", [{atores}]{obj}, carimbo={carimbo}, nomes=({", ".join(map(_py, nomes))}{"," if nomes else ""}), '
                          f'plano="{plano}", camera="{camera}", impacto={corte.inicio_s + d * .45:.2f}))')


def _objeto_do_texto(t: str) -> str:
    for chaves, obj in _OBJETOS:
        if any(k in t for k in chaves):
            return obj
    return "notas"


def _cena_objeto(i: int, apelido: str, obj: str, carimbo: str, titulo: str, spec: str = "") -> str:
    if obj == "disco":
        w = titulo.upper().split()
        arg = f'("disco", {_py(" ".join(w[:2]))}, {_py(" ".join(w[2:4]))})'
    elif obj == "fita":
        arg = f'("fita", {_py(" ".join(titulo.upper().split()[:2]))})'
    else:
        arg = f'("{obj}",)'
    return f'add({i}, *m_objeto({i}, "{apelido}", {arg}, {carimbo}' + (f", spec={spec}" if spec else "") + "))"
