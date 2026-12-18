"""Ferramentas de texto: frases, palavras, números e tempo estimado da narração."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

_ASPAS = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "\u00a0": " "})


def normalizar_aspas(texto: str) -> str:
    return texto.translate(_ASPAS)


def desquebrar(texto: str) -> str:
    """Junta linhas quebradas (de PDF ou de chat) num parágrafo só."""
    return re.sub(r"\s+", " ", texto).strip()


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def palavras(texto: str) -> list[str]:
    return re.findall(r"[\wÀ-ÿ&'-]+", texto)


def frases(texto: str) -> list[str]:
    """Divide a narração em frases (ponto final, interrogação ou exclamação)."""
    texto = desquebrar(texto)
    partes = re.split(r"(?<=[.!?])\s+(?=[\"'A-ZÀ-ÝÁÉÍÓÚÂÊÔÃÕÇ0-9])", texto)
    return [p.strip() for p in partes if p.strip()]


NUMEROS_POR_EXTENSO = {
    "dois", "duas", "três", "tres", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez",
    "onze", "doze", "treze", "catorze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito",
    "dezenove", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta",
    "noventa", "cem", "cento", "duzentos", "trezentos", "quinhentos", "mil", "milhão", "milhões",
    "bilhão", "bilhões", "primeiro", "primeira", "segundo", "segunda",
}


def tem_numero_concreto(texto: str) -> list[str]:
    """Números com algarismos ou por extenso (exceto "um"/"uma", comuns demais)."""
    achados = re.findall(r"\b\d[\d.,]*\b", texto)
    for p in palavras(texto):
        if p.lower() in NUMEROS_POR_EXTENSO:
            achados.append(p)
    return achados


def tem_ano(texto: str) -> list[str]:
    return re.findall(r"\b(1[89]\d\d|20\d\d)\b", texto)


@dataclass
class FraseTemporizada:
    indice: int
    texto: str
    palavras: int
    inicio_s: float
    fim_s: float

    @property
    def duracao_s(self) -> float:
        return self.fim_s - self.inicio_s


def estimar_tempos(narracao: str, palavras_por_segundo: float) -> list[FraseTemporizada]:
    """Tempo estimado de cada frase, antes de existir áudio.

    Depois que a narração existe, os tempos reais vêm do alinhamento palavra a palavra.
    """
    resultado: list[FraseTemporizada] = []
    t = 0.0
    for i, f in enumerate(frases(narracao)):
        n = len(palavras(f))
        d = n / palavras_por_segundo
        resultado.append(FraseTemporizada(i, f, n, round(t, 2), round(t + d, 2)))
        t += d
    return resultado


def texto_ate(tempos: list[FraseTemporizada], segundos: float) -> str:
    """Narração dita até `segundos` (frases que começam antes desse tempo)."""
    return " ".join(f.texto for f in tempos if f.inicio_s < segundos)


def texto_entre(tempos: list[FraseTemporizada], ini: float, fim: float) -> str:
    """Frases que tocam o intervalo [ini, fim]."""
    return " ".join(f.texto for f in tempos if f.fim_s > ini and f.inicio_s < fim)
