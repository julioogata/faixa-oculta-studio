"""Alinha o texto CERTO do roteiro (grafia real) aos tempos da transcrição.

A transcrição erra nomes ("Sanji e Júnior" em vez de "Sandy & Junior"); a legenda karaoke usa
sempre o texto do roteiro, com o tempo de cada palavra vindo do áudio.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

from ..roteiro.texto import sem_acento

EQUIVALENTES = {"&": "e", "pra": "para", "pro": "para", "ta": "esta", "tava": "estava", "ce": "voce"}


def _norm(palavra: str) -> str:
    s = re.sub(r"[^a-z0-9&]", "", sem_acento(palavra.lower()))
    return EQUIVALENTES.get(s, s)


@dataclass
class Palavra:
    text: str
    start: float
    end: float
    falada: bool = True  # False quando a palavra do roteiro não foi achada no áudio


@dataclass
class Alinhamento:
    palavras: list[Palavra]
    divergencias: list[str] = field(default_factory=list)
    iguais: int = 0

    @property
    def taxa(self) -> float:
        return self.iguais / len(self.palavras) if self.palavras else 0.0

    def para_json(self) -> list[dict]:
        return [{"text": p.text, "start": round(p.start, 3), "end": round(p.end, 3)} for p in self.palavras]


def alinhar(texto_roteiro: str, transcricao: list[dict]) -> Alinhamento:
    certos = texto_roteiro.split()
    a = [_norm(w) for w in certos]
    b = [_norm(w["text"]) for w in transcricao]
    saida: list[Palavra | None] = [None] * len(certos)
    divergencias: list[str] = []
    iguais = 0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                w = transcricao[j1 + k]
                saida[i1 + k] = Palavra(certos[i1 + k], w["start"], w["end"])
            iguais += i2 - i1
        elif tag == "replace":
            falado = " ".join(w["text"] for w in transcricao[j1:j2])
            divergencias.append(f'"{" ".join(certos[i1:i2])}" no roteiro, "{falado}" no áudio')
            ini, fim = transcricao[j1]["start"], transcricao[j2 - 1]["end"]
            passo = (fim - ini) / (i2 - i1)
            for k in range(i2 - i1):
                saida[i1 + k] = Palavra(certos[i1 + k], ini + k * passo, ini + (k + 1) * passo)
        elif tag == "delete":
            divergencias.append(f'"{" ".join(certos[i1:i2])}" está no roteiro mas não achei no áudio')
        elif tag == "insert":
            extras = [w["text"] for w in transcricao[j1:j2]]
            if any(len(_norm(x)) > 2 for x in extras):  # "o", "a", "é" soltos são ruído da fala
                divergencias.append(f'"{" ".join(extras)}" foi falado mas não está no roteiro')

    # Palavras não faladas ficam no tempo da anterior, com duração zero.
    ultimo_fim = 0.0
    final: list[Palavra] = []
    for k, p in enumerate(saida):
        if p is None:
            p = Palavra(certos[k], ultimo_fim, ultimo_fim, falada=False)
        ultimo_fim = p.end
        final.append(p)
    return Alinhamento(final, divergencias, iguais)
