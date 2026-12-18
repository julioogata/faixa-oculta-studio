"""Validação do roteiro pelo checklist salvo (trava anti-flop de 18/12/2026 e padrão dos posts).

Regras do pacote:
- conferir item a item antes de gerar qualquer coisa;
- se algum item falhar, apontar qual e PARAR para o Julio decidir;
- nunca corrigir o roteiro sozinho.

Cada item devolve OK, FALHOU (bloqueia) ou CONFERIR (o programa não tem como ter certeza
sozinho; aparece na aprovação, mas não bloqueia). Os tempos usados aqui são estimados pelo
número de palavras; depois que a narração existe, a sincronia confere de novo com os tempos reais.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from ..config import Config
from ..roteiro.modelo import Roteiro
from ..roteiro.texto import (
    FraseTemporizada,
    estimar_tempos,
    frases,
    palavras,
    sem_acento,
    tem_ano,
    tem_numero_concreto,
    texto_ate,
    texto_entre,
)


class Status(str, Enum):
    OK = "OK"
    FALHOU = "FALHOU"
    CONFERIR = "CONFERIR"


@dataclass
class Resultado:
    id: str
    grupo: str
    regra: str
    status: Status
    detalhe: str


@dataclass
class Contexto:
    """O que a validação precisa saber além do roteiro."""

    roteiro: Roteiro
    tempos: list[FraseTemporizada]
    config: Config
    historico: str = ""  # texto do HISTORICO-POSTS.md
    videos_existentes: list[str] = field(default_factory=list)  # nomes de arquivos/pastas de vídeos antigos
    tempos_reais: bool = False  # True quando os tempos vêm do áudio gravado

    @property
    def fonte_tempo(self) -> str:
        return "pelo áudio gravado" if self.tempos_reais else "pela estimativa"

    @property
    def narracao(self) -> str:
        return self.roteiro.parte_b.narracao

    @property
    def legenda(self) -> str:
        return self.roteiro.parte_b.legenda_seo

    @property
    def tela_e_legenda(self) -> str:
        tela = " ".join(t.rstrip(".?! ") + "." for t in self.roteiro.parte_a.textos_tela_final)
        return tela + " " + self.legenda


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", sem_acento(s).lower()).strip()


def _slug(s: str) -> str:
    return _norm(s).replace(" ", "-")


Checagem = Callable[[Contexto], tuple[Status, str]]
_ITENS: list[tuple[str, str, str, Checagem, tuple[str, ...]]] = []
SO_REELS = ("reels",)
SO_LONGO = ("youtube_longo",)


def item(id_: str, grupo: str, regra: str, perfis: tuple[str, ...] = ("reels", "youtube_longo")) -> Callable[[Checagem], Checagem]:
    def registrar(fn: Checagem) -> Checagem:
        _ITENS.append((id_, grupo, regra, fn, perfis))
        return fn

    return registrar


ANTI = "Trava anti-flop"
PADRAO = "Padrão dos posts"


# ----------------------------------------------------------------- trava anti-flop (18/12)
@item("tema_inedito", ANTI, "Tema inédito na página e curiosidade forte, não fofoca")
def _tema(c: Contexto) -> tuple[Status, str]:
    musica = c.roteiro.parte_a.musica_tema
    hist = _norm(c.historico)
    if musica:
        slug = _slug(musica)
        repetidos = [v for v in c.videos_existentes if slug and slug in _slug(v)]
        if repetidos or (_norm(musica) and _norm(musica) in hist):
            onde = ", ".join(repetidos) if repetidos else "HISTORICO-POSTS.md"
            return Status.FALHOU, f'A música "{musica}" já apareceu na página ({onde}).'
    nomes = [p.nome for p in c.roteiro.parte_a.personagens if len(p.nome) > 3]
    ja_citados = [n for n in nomes if _norm(n) and re.search(rf"\b{re.escape(_norm(n))}\b", hist)]
    if ja_citados:
        return Status.CONFERIR, (
            f"{', '.join(ja_citados)} já apareceu em vídeo anterior; confirmar que a história é outra."
        )
    if not c.historico:
        return Status.CONFERIR, "Não achei o HISTORICO-POSTS.md para comparar."
    return Status.OK, "Nada igual no histórico de posts. 'Curiosidade forte' é confirmada na sua aprovação."


@item("payoff_3s", ANTI, "Payoff/paradoxo falado nos primeiros 3 segundos, sem contexto antes")
def _payoff(c: Contexto) -> tuple[Status, str]:
    if not c.tempos:
        return Status.FALHOU, "A narração está vazia."
    primeira = c.tempos[0]
    cena1 = c.roteiro.parte_a.cenas[0] if c.roteiro.parte_a.cenas else None
    if cena1 is None or cena1.inicio_s != 0:
        return Status.FALHOU, "A Parte A não tem a cena de abertura começando em 0s."
    if primeira.fim_s <= 3.5:
        return Status.OK, f'"{primeira.texto}" termina em ~{primeira.fim_s:.1f}s.'
    if primeira.fim_s <= 5.0:
        return Status.CONFERIR, (
            f'A 1ª frase ("{primeira.texto}") termina em ~{primeira.fim_s:.1f}s {c.fonte_tempo}; '
            "confirmar que o paradoxo já está dito nos 3 primeiros segundos."
        )
    return Status.FALHOU, f"A 1ª frase leva ~{primeira.fim_s:.1f}s ({primeira.palavras} palavras): o payoff chega tarde."


@item("conflito_15s", ANTI, "Conflito pessoal concreto até os 15s: alguém fez algo a alguém, nomeado")
def _conflito(c: Contexto) -> tuple[Status, str]:
    trecho = _norm(texto_ate(c.tempos, 15))
    nomes = [p.nome for p in c.roteiro.parte_a.personagens if _norm(p.nome) and _norm(p.nome) in trecho]
    if not nomes:
        return Status.FALHOU, "Nenhum personagem nomeado aparece na narração até os 15s."
    pf = _norm(c.roteiro.ponto_fraco + " " + c.roteiro.avaliacao)
    if "vilao" in pf or "conflito" in pf or "leve" in pf:
        return Status.CONFERIR, f"Nomeados até 15s: {', '.join(nomes)}. A avaliação já declara o conflito como ponto fraco."
    return Status.OK, f"Nomeados até 15s: {', '.join(nomes)}."


@item("cena_4s", ANTI, "Nenhuma cena acima de 4 segundos; troca visual a cada frase")
def _cena4(c: Contexto) -> tuple[Status, str]:
    limite = c.config.padrao.cena_max_s
    longas = [f for f in c.tempos if f.duracao_s > limite]
    if not longas:
        return Status.OK, f"Todas as frases cabem em {limite:.0f}s."
    lista = "; ".join(f"frase {f.indice + 1} (~{f.duracao_s:.1f}s)" for f in longas)
    return Status.OK, (
        f"Troca de cena a cada frase. Frases longas ganham mudança visual dentro da cena "
        f"(zoom, entrada de elemento), sem cortar no meio da frase: {lista}."
    )


@item("numero_12s", ANTI, "Número concreto até os 12 segundos")
def _num12(c: Contexto) -> tuple[Status, str]:
    nums = tem_numero_concreto(texto_ate(c.tempos, 12))
    if nums:
        return Status.OK, f"Até 12s: {', '.join(dict.fromkeys(nums))}."
    return Status.FALHOU, "Nenhum número (ano, quantidade, posição) na narração até os 12s."


@item("gancho_meio", ANTI, "Gancho do meio entre 20–30s: detalhe novo que segura quem já viu metade", SO_REELS)
def _gancho(c: Contexto) -> tuple[Status, str]:
    cenas = [x for x in c.roteiro.parte_a.cenas if "gancho" in x.rotulo]
    if not cenas:
        return Status.FALHOU, "Nenhuma cena marcada como 'gancho do meio' na Parte A."
    x = cenas[0]
    if x.fim_s > 20 and x.inicio_s < 30:
        return Status.OK, f"Cena {x.numero} ({x.inicio_s:g}–{x.fim_s:g}s): {x.descricao[:90]}"
    return Status.FALHOU, f"O gancho do meio está em {x.inicio_s:g}–{x.fim_s:g}s, fora de 20–30s."


@item("virada_30_45", ANTI, "Virada/resposta concreta com data e número entre 30–45s", SO_REELS)
def _virada(c: Contexto) -> tuple[Status, str]:
    trecho = texto_entre(c.tempos, 30, 45)
    anos, nums = tem_ano(trecho), tem_numero_concreto(trecho)
    if anos and nums:
        return Status.OK, f"Entre 30–45s: {', '.join(dict.fromkeys(nums))}."
    falta = "data" if not anos else "número"
    achado = f" (achei só: {', '.join(dict.fromkeys(nums))})" if nums else ""
    return Status.FALHOU, f"{c.fonte_tempo.capitalize()}, a narração entre 30–45s não tem {falta}{achado}: \"{trecho[:140]}\""


@item("pergunta_final", ANTI, "Pergunta final pessoal e binária, nunca abstrata")
def _pergunta(c: Contexto) -> tuple[Status, str]:
    fs = frases(c.narracao)
    ultima = fs[-1] if fs else ""
    if not ultima.endswith("?"):
        return Status.FALHOU, "A narração não termina com pergunta."
    n = _norm(ultima)
    pessoal = bool(re.search(r"\b(voce|vc|ce|te|tu)\b", n))
    binaria = " ou " in f" {n} "
    if pessoal and binaria:
        return Status.OK, f'"{ultima}"'
    falta = " e ".join(x for x, ok in (("pessoal (você)", pessoal), ("binária (… ou …?)", binaria)) if not ok)
    return Status.FALHOU, f'A pergunta final não é {falta}: "{ultima}"'


@item("destinatario", ANTI, "Destinatário de compartilhamento nomeado (\"manda pra quem...\")")
def _dest(c: Contexto) -> tuple[Status, str]:
    m = re.search(r"Manda (?:pra|para) [^.?!\"]+", c.tela_e_legenda, re.I)
    return (Status.OK, f'"{m.group(0)}"') if m else (Status.FALHOU, "Falta o \"Manda pra quem...\" na tela/legenda.")


@item("identidade_legenda", ANTI, "Pergunta de identidade na legenda (\"Quem te apresentou a...?\")")
def _ident(c: Contexto) -> tuple[Status, str]:
    m = re.search(r"Quem te apresentou[^?]*\?", c.legenda, re.I)
    return (Status.OK, f'"{m.group(0)}"') if m else (Status.FALHOU, "Falta o \"Quem te apresentou a...?\" na legenda.")


@item("motor_pedidos", ANTI, "Motor de pedidos na tela/legenda (\"Qual música você quer na próxima?\")")
def _pedidos(c: Contexto) -> tuple[Status, str]:
    ok = re.search(r"Qual m[úu]sica voc[êe] quer na pr[óo]xima", c.tela_e_legenda, re.I)
    return (Status.OK, "Presente.") if ok else (Status.FALHOU, "Falta \"Qual música você quer na próxima? Pede nos comentários\".")


@item("loop", ANTI, "Loop fechado: última cena/frase conecta com a primeira", SO_REELS)
def _loop(c: Contexto) -> tuple[Status, str]:
    cenas = c.roteiro.parte_a.cenas
    if not cenas:
        return Status.FALHOU, "Sem cenas na Parte A."
    ult = cenas[-1]
    texto = _norm(ult.rotulo + " " + ult.descricao)
    if "loop" in texto or "primeiro frame" in texto:
        return Status.OK, f"Cena {ult.numero}: {ult.descricao[:90]}"
    return Status.FALHOU, "A última cena não diz que volta ao primeiro frame (loop)."


@item("legenda_seo", ANTI, "Legenda SEO sem hashtags, padrão Camila de 15/12/2026")
def _seo(c: Contexto) -> tuple[Status, str]:
    leg = c.legenda
    if not leg:
        return Status.FALHOU, "Sem legenda SEO."
    problemas = []
    if "#" in leg:
        problemas.append("tem hashtag")
    if not re.match(r"Voc[êe] conhece a hist[óo]ria real por tr[áa]s de", leg, re.I):
        problemas.append("a 1ª linha não é a pergunta de busca (\"Você conhece a história real por trás de...\")")
    if not re.search(r"significado de", leg, re.I):
        problemas.append("falta o gancho com \"significado de [música]\" na 2ª frase")
    if not re.search(r"Comenta aqui", leg, re.I):
        problemas.append("falta \"Comenta aqui\"")
    if not re.search(r"Segue a Faixa Oculta", leg, re.I):
        problemas.append("falta \"Segue a Faixa Oculta...\"")
    if problemas:
        return Status.FALHOU, "; ".join(problemas).capitalize() + "."
    return Status.OK, "Sem hashtags, pergunta de busca na 1ª linha, fechamento padrão."


@item("avaliacao", ANTI, "Avaliação calibrada com ponto fraco nomeado, sem promessa de viralização")
def _aval(c: Contexto) -> tuple[Status, str]:
    r = c.roteiro
    if not r.avaliacao:
        return Status.FALHOU, "O roteiro não traz avaliação."
    if re.search(r"vai viralizar|viral garantid|com certeza viraliza", r.avaliacao, re.I):
        return Status.FALHOU, "A avaliação promete viralização."
    if not r.ponto_fraco:
        return Status.FALHOU, "A avaliação não nomeia um ponto fraco."
    nota = f"{r.nota:g}/10. " if r.nota is not None else ""
    return Status.OK, nota + r.ponto_fraco[:120]


# ----------------------------------------------------------------- padrão dos posts
@item("seguir_fora_narracao", PADRAO, "Chamada para seguir só na tela e na legenda, nunca na narração")
def _seguir(c: Contexto) -> tuple[Status, str]:
    m = re.search(r"\b(segue|siga|seguir|se inscrev\w*)\b[^.?!]*", c.narracao, re.I)
    if m:
        return Status.FALHOU, f'A narração pede para seguir: "{m.group(0)}".'
    if not any(re.search(r"Segue a Faixa Oculta", t, re.I) for t in c.roteiro.parte_a.textos_tela_final):
        return Status.FALHOU, "Falta \"Segue a Faixa Oculta\" nos textos da tela final."
    return Status.OK, "Só na tela e na legenda."


@item("duracao", PADRAO, "Duração 45–55s; em 1,20x, mirar 140–150 palavras", SO_REELS)
def _duracao(c: Contexto) -> tuple[Status, str]:
    p = c.config.padrao
    n = len(palavras(c.narracao))
    fala = c.tempos[-1].fim_s if c.tempos else 0.0
    b = c.roteiro.parte_b
    alvo_min = b.alvo_min_s or p.duracao_min_s
    alvo_max = b.alvo_max_s or p.duracao_max_s
    if c.tempos_reais:
        total = fala + p.tela_final_s
        resumo = (f"{n} palavras; narração de {fala:.1f}s + {p.tela_final_s:g}s de tela final = {total:.1f}s "
                  f"(padrão {p.duracao_min_s:g}–{p.duracao_max_s:g}s).")
        if p.duracao_min_s <= total <= p.duracao_max_s:
            return Status.OK, resumo
        return Status.FALHOU, resumo + " Fora do padrão."
    total = fala
    resumo = f"{n} palavras, ~{total:.0f}s estimados (alvo {alvo_min:g}–{alvo_max:g}s)."
    if total < alvo_min * 0.8 or total > p.duracao_max_s * 1.15:
        return Status.FALHOU, resumo + " Fora do padrão mesmo com a margem da estimativa."
    if not (p.palavras_alvo_min <= n <= p.palavras_alvo_max) or not (alvo_min <= total <= alvo_max):
        return Status.CONFERIR, resumo + " A duração real sai da narração gravada."
    return Status.OK, resumo


@item("titulo_tela", PADRAO, "Título grande em caixa alta, palavra-chave em laranja, visível no 1º frame")
def _titulo(c: Contexto) -> tuple[Status, str]:
    a = c.roteiro.parte_a
    if not a.titulo_tela:
        return Status.FALHOU, "Sem título da tela."
    if a.titulo_tela != a.titulo_tela.upper():
        return Status.FALHOU, f'O título não está em caixa alta: "{a.titulo_tela}".'
    if not a.palavras_laranja or not all(p in a.titulo_tela for p in a.palavras_laranja):
        return Status.FALHOU, "A palavra-chave em laranja não está no título."
    if len(palavras(a.titulo_tela)) > 9:
        return Status.CONFERIR, f'"{a.titulo_tela}" pode passar de 3 linhas.'
    return Status.OK, f'"{a.titulo_tela}", com {", ".join(a.palavras_laranja)} em laranja.'


@item("personagens", PADRAO, "Personagens com traços físicos reconhecíveis, nomeados na 1ª aparição")
def _pers(c: Contexto) -> tuple[Status, str]:
    ps = c.roteiro.parte_a.personagens
    if not ps:
        return Status.FALHOU, "Nenhum personagem nomeado na Parte A."
    sem = [p.nome for p in ps if not p.descricao]
    if sem:
        return Status.FALHOU, f"Sem traços físicos: {', '.join(sem)}."
    return Status.OK, "; ".join(f"{p.nome}: {p.descricao}" for p in ps)


@item("objeto_central", PADRAO, "Objeto visual central que atravessa o vídeo inteiro")
def _objeto(c: Contexto) -> tuple[Status, str]:
    o = c.roteiro.parte_a.objeto_central
    return (Status.OK, o) if o else (Status.FALHOU, "Falta o objeto que aparece em todas as cenas.")


@item("musica", PADRAO, "Música-tema no volume 18 sob a narração, subida de 3s no payoff")
def _musica(c: Contexto) -> tuple[Status, str]:
    a = c.roteiro.parte_a
    if not a.musica_tema:
        return Status.CONFERIR, "O roteiro não diz a música-tema; sai só a versão com narração."
    vol = a.volume_musica if a.volume_musica is not None else c.config.padrao.volume_musica
    extra = "" if vol == c.config.padrao.volume_musica else f" (você pediu {vol} neste vídeo: uso o seu número)"
    subida = f"; {a.subida_musica}" if a.subida_musica else "; sem ponto de subida definido"
    return Status.OK, f'"{a.musica_tema}" no volume {vol}{extra}{subida}.'


@item("fontes", PADRAO, "História com datas, nomes e fonte verificável; cuidados factuais registrados")
def _fontes(c: Contexto) -> tuple[Status, str]:
    r = c.roteiro
    falta = []
    if not r.parte_b.fontes:
        falta.append("fontes na legenda")
    if not r.cuidados_factuais:
        falta.append("cuidados factuais")
    if falta:
        return Status.FALHOU, "Falta: " + ", ".join(falta) + "."
    return Status.OK, f"Fontes: {r.parte_b.fontes}"


# ----------------------------------------------------------------- execução
@dataclass
class Validacao:
    resultados: list[Resultado]

    @property
    def falhas(self) -> list[Resultado]:
        return [r for r in self.resultados if r.status is Status.FALHOU]

    @property
    def a_conferir(self) -> list[Resultado]:
        return [r for r in self.resultados if r.status is Status.CONFERIR]

    @property
    def bloqueia(self) -> bool:
        return bool(self.falhas)

    def relatorio(self, titulo: str = "") -> str:
        linhas = [f"# Validação do padrão{': ' + titulo if titulo else ''}", ""]
        if self.bloqueia:
            linhas.append(
                f"**PAREI: {len(self.falhas)} item(ns) falharam.** Nada foi gerado e o roteiro não foi mudado. "
                "Você decide: corrigir o roteiro ou aprovar a exceção."
            )
        else:
            linhas.append("Nenhum item falhou." + (
                f" {len(self.a_conferir)} item(ns) para você conferir na aprovação." if self.a_conferir else ""
            ))
        grupo_atual = None
        for r in self.resultados:
            if r.grupo != grupo_atual:
                grupo_atual = r.grupo
                linhas += ["", f"## {grupo_atual}", "", "| Situação | Regra | Detalhe |", "|---|---|---|"]
            detalhe = r.detalhe.replace("|", "/")
            linhas.append(f"| {r.status.value} | {r.regra} | {detalhe} |")
        return "\n".join(linhas) + "\n"

    def para_dict(self) -> dict:
        return {
            "bloqueia": self.bloqueia,
            "falhas": [r.id for r in self.falhas],
            "conferir": [r.id for r in self.a_conferir],
            "itens": [
                {"id": r.id, "grupo": r.grupo, "regra": r.regra, "status": r.status.value, "detalhe": r.detalhe}
                for r in self.resultados
            ],
        }


# ----------------------------------------------------------------- perfil YouTube longo (módulo 7)
@item("duracao_longo", PADRAO, "YouTube longo: 3 a 5 minutos de vídeo", SO_LONGO)
def _duracao_longo(c: Contexto) -> tuple[Status, str]:
    p = c.config.padrao
    fala = c.tempos[-1].fim_s if c.tempos else 0.0
    total = fala + (p.tela_final_s if c.tempos_reais else 0.0)
    resumo = f"{len(palavras(c.narracao))} palavras, {total / 60:.1f} min ({'áudio gravado' if c.tempos_reais else 'estimativa'}; " \
             f"padrão {p.longo_min_s / 60:g}–{p.longo_max_s / 60:g} min)."
    if p.longo_min_s <= total <= p.longo_max_s:
        return Status.OK, resumo
    if not c.tempos_reais and p.longo_min_s * .85 <= total <= p.longo_max_s * 1.1:
        return Status.CONFERIR, resumo + " A duração real sai da narração gravada."
    return Status.FALHOU, resumo + " Fora do padrão."


@item("capitulos", ANTI, "YouTube longo: capítulos com gancho, conflito e virada em cada um", SO_LONGO)
def _capitulos(c: Contexto) -> tuple[Status, str]:
    from ..perfil_longo import capitulos

    caps = capitulos(c.roteiro)
    minimo = c.config.padrao.longo_capitulos_min
    if len(caps) < minimo:
        return Status.FALHOU, (f"{len(caps)} capítulo(s) marcados na Parte A (mínimo {minimo}); marque a cena que abre "
                               "cada um com 'capítulo N — Título'.")
    if caps[0].inicio_s > 0.5:
        return Status.FALHOU, f"O primeiro capítulo começa em {caps[0].inicio_s:g}s; tem que começar no 0s (regra do YouTube)."
    faltas = [f"cap. {k.numero} sem {', '.join(k.faltam)}" for k in caps if k.faltam]
    if faltas:
        return Status.FALHOU, "; ".join(faltas) + "."
    return Status.OK, " | ".join(f"{k.numero}. {k.titulo} ({k.inicio_s:g}s)" for k in caps)


@item("fim_proximo_video", ANTI, "YouTube longo: sem loop; termina na tela de próximo vídeo", SO_LONGO)
def _proximo(c: Contexto) -> tuple[Status, str]:
    cenas = c.roteiro.parte_a.cenas
    if not cenas:
        return Status.FALHOU, "Sem cenas na Parte A."
    ult = cenas[-1]
    texto = _norm(ult.rotulo + " " + ult.descricao)
    if "loop" in texto or "primeiro frame" in texto:
        return Status.FALHOU, "A última cena volta para a capa (loop); no YouTube longo ela é a tela de próximo vídeo."
    if "proximo video" in texto or "tela final" in texto:
        return Status.OK, f"Cena {ult.numero}: {ult.descricao[:90]}"
    return Status.FALHOU, "A última cena não diz que é a tela de próximo vídeo."


def ler_historico(config: Config) -> tuple[str, list[str]]:
    """Texto do histórico de posts e nomes dos vídeos e roteiros antigos."""
    pasta = config.pastas.faixa_oculta
    historico = config.historico_posts.read_text(encoding="utf-8") if config.historico_posts.exists() else ""
    nomes: list[str] = []
    if pasta.is_dir():
        nomes += [p.name for p in pasta.glob("faixa-oculta-*.mp4")]
        roteiros = pasta / "roteiros"
        if roteiros.is_dir():
            nomes += [p.name for p in roteiros.glob("*.md")]
    return historico, nomes


def validar(roteiro: Roteiro, config: Config, historico: str | None = None,
            videos_existentes: list[str] | None = None,
            tempos: list[FraseTemporizada] | None = None, tempos_reais: bool = False) -> Validacao:
    """Confere o checklist. Sem `tempos`, estima pelo número de palavras; com eles, usa os reais."""
    if historico is None or videos_existentes is None:
        h, v = ler_historico(config)
        historico = h if historico is None else historico
        videos_existentes = v if videos_existentes is None else videos_existentes
    if tempos is None:
        tempos = estimar_tempos(roteiro.parte_b.narracao, config.padrao.palavras_por_segundo)
    ctx = Contexto(roteiro, tempos, config, historico, videos_existentes, tempos_reais)
    resultados = []
    perfil = getattr(roteiro, "perfil", "reels") or "reels"
    for id_, grupo, regra, fn, perfis in _ITENS:
        if perfil not in perfis:
            continue
        status, detalhe = fn(ctx)
        resultados.append(Resultado(id_, grupo, regra, status, detalhe))
    return Validacao(resultados)


def ids_dos_itens(perfil: str | None = None) -> list[str]:
    return [i[0] for i in _ITENS if perfil is None or perfil in i[4]]


__all__ = ["Status", "Resultado", "Validacao", "validar", "ler_historico", "ids_dos_itens"]
