"""Sincronia: frases, cortes de cena e batidas visuais a partir dos tempos reais das palavras.

Regras do pacote:
- a troca de cena acontece na frase, nunca no meio dela;
- nenhuma cena passa de 4 segundos sem mudança visual.
Dentro de uma frase longa, entram batidas (zoom, entrada de elemento, gesto) onde a voz respira,
no ritmo que o kit já usa nos vídeos #44 a #50 (~0,8 a 1,7 s).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from ..roteiro.texto import FraseTemporizada
from .alinhar import Palavra

FIM_DE_FRASE = (".", "?", "!")
CENA_MIN_S = 0.6
RESPIRO = (",", ";", ":", ".", "?", "!", "—")


@dataclass
class CenaSincronizada:
    indice: int
    frase: int
    texto: str
    inicio_s: float
    fim_s: float
    batidas_s: list[float] = field(default_factory=list)  # mudanças visuais dentro da cena

    @property
    def duracao_s(self) -> float:
        return self.fim_s - self.inicio_s


@dataclass
class Sincronia:
    cenas: list[CenaSincronizada]
    frases: list[FraseTemporizada]
    audio_s: float
    total_s: float
    tela_final_s: float
    avisos: list[str] = field(default_factory=list)

    @property
    def maior_trecho_sem_mudanca_s(self) -> float:
        maior = 0.0
        for c in self.cenas:
            marcos = [c.inicio_s, *c.batidas_s, c.fim_s]
            maior = max([maior] + [b - a for a, b in zip(marcos, marcos[1:])])
        return maior

    def para_dict(self) -> dict:
        d = asdict(self)
        d["maior_trecho_sem_mudanca_s"] = round(self.maior_trecho_sem_mudanca_s, 2)
        return d


def _q(t: float) -> float:
    """Arredonda para o quadro de 25 fps (0,04 s), como o kit."""
    return round(round(t / 0.04) * 0.04, 2)


def frases_reais(palavras: list[Palavra]) -> list[FraseTemporizada]:
    frases: list[FraseTemporizada] = []
    atual: list[Palavra] = []
    for p in palavras:
        atual.append(p)
        if p.text.rstrip("\"')»”").endswith(FIM_DE_FRASE):
            frases.append(_fechar(len(frases), atual))
            atual = []
    if atual:
        frases.append(_fechar(len(frases), atual))
    return frases


def _fechar(i: int, ps: list[Palavra]) -> FraseTemporizada:
    return FraseTemporizada(i, " ".join(p.text for p in ps), len(ps), ps[0].start, ps[-1].end)


def sincronizar(palavras: list[Palavra], cena_max_s: float = 4.0, batida_min_s: float = 0.8,
                batida_max_s: float = 1.7, tela_final_s: float = 5.0) -> Sincronia:
    if not palavras:
        raise ValueError("sem palavras")
    frases = frases_reais(palavras)
    audio_s = _q(palavras[-1].end + 0.05)
    cenas: list[CenaSincronizada] = []
    k = 0
    for f in frases:
        ps = palavras[k:k + f.palavras]
        k += f.palavras
        inicio = 0.0 if not cenas else _q(ps[0].start)
        batidas: list[float] = []
        ultima = inicio
        for anterior, p in zip(ps, ps[1:]):
            respira = anterior.text.endswith(RESPIRO) or p.start - anterior.end >= 0.2
            d = p.start - ultima
            if ps[-1].end - p.start < CENA_MIN_S:  # sobraria uma cena relâmpago no fim da frase
                break
            if (respira and d >= batida_min_s) or d >= batida_max_s:
                ultima = _q(p.start)
                batidas.append(ultima)
        cenas.append(CenaSincronizada(len(cenas), f.indice, f.texto, inicio, 0.0, batidas))
    for atual, prox in zip(cenas, cenas[1:]):
        atual.fim_s = prox.inicio_s
    cenas[-1].fim_s = audio_s
    total = _q(audio_s + tela_final_s)

    sinc = Sincronia(cenas, frases, audio_s, total, tela_final_s)
    if sinc.maior_trecho_sem_mudanca_s > cena_max_s:
        sinc.avisos.append(
            f"Há um trecho de {sinc.maior_trecho_sem_mudanca_s:.1f}s sem mudança visual (limite {cena_max_s:g}s): "
            "uma palavra muito longa ou pausa grande na narração."
        )
    nao_faladas = [p.text for p in palavras if not p.falada]
    if nao_faladas:
        sinc.avisos.append(f"{len(nao_faladas)} palavra(s) do roteiro não aparecem no áudio: {' '.join(nao_faladas[:12])}")
    return sinc


def cenas_em_texto(s: Sincronia) -> str:
    linhas = [f"Narração: {s.audio_s:.2f}s  |  vídeo: {s.total_s:.2f}s (tela final sem narração: {s.tela_final_s:g}s)",
              f"{len(s.cenas)} cenas (uma por frase), {sum(len(c.batidas_s) for c in s.cenas)} batidas visuais dentro delas",
              f"Maior trecho sem mudança visual: {s.maior_trecho_sem_mudanca_s:.2f}s", ""]
    for c in s.cenas:
        bat = f"  batidas em {', '.join(f'{b:.2f}' for b in c.batidas_s)}" if c.batidas_s else ""
        linhas.append(f"[{c.inicio_s:6.2f}–{c.fim_s:6.2f}] cena {c.indice + 1}: {c.texto}{bat}")
    if s.total_s - s.audio_s < 0.05:
        linhas.append("Sem tela final: a fala vai até o corte e o último corte fecha o loop")
    else:
        linhas.append(f"[{s.audio_s:6.2f}–{s.total_s:6.2f}] tela final, sem narração, volta ao primeiro frame (loop)")
    for a in s.avisos:
        linhas.append(f"AVISO: {a}")
    return "\n".join(linhas) + "\n"
