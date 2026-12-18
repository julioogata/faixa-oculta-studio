"""Modelo de dados do roteiro no formato A/B da Faixa Oculta."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Personagem:
    nome: str
    descricao: str


@dataclass
class CenaRoteiro:
    numero: int
    inicio_s: float
    fim_s: float
    rotulo: str  # "thumbnail", "gancho do meio", "virada e loop"... ou vazio
    descricao: str

    @property
    def duracao_s(self) -> float:
        return self.fim_s - self.inicio_s


@dataclass
class ParteA:
    """Parte A: o que o gerador de vídeo precisa desenhar."""

    descricao_visual: str = ""
    titulo_tela: str = ""
    palavras_laranja: list[str] = field(default_factory=list)
    personagens: list[Personagem] = field(default_factory=list)
    objeto_central: str = ""
    cenas: list[CenaRoteiro] = field(default_factory=list)
    textos_tela_final: list[str] = field(default_factory=list)
    musica_tema: str = ""
    volume_musica: int | None = None
    subida_musica: str = ""
    observacoes_musica: str = ""


@dataclass
class ParteB:
    """Parte B: narração em bloco único e legenda."""

    narracao: str = ""
    velocidade: float | None = None
    alvo_min_s: float | None = None
    alvo_max_s: float | None = None
    conferencia_autor: list[str] = field(default_factory=list)
    legenda_seo: str = ""
    fontes: str = ""


@dataclass
class Roteiro:
    titulo: str = ""
    resumo: str = ""
    avaliacao: str = ""
    nota: float | None = None
    ponto_fraco: str = ""
    cuidados_factuais: list[str] = field(default_factory=list)
    parte_a: ParteA = field(default_factory=ParteA)
    parte_b: ParteB = field(default_factory=ParteB)
    origem: str = "ab"  # "ab" ou "texto_livre"
    perfil: str = "reels"  # "reels" (45–55s, loop) ou "youtube_longo" (3–5 min, capítulos, sem loop)
    pendencias: list[str] = field(default_factory=list)  # o que não deu para ler

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)

    def para_json(self) -> str:
        return json.dumps(self.para_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def de_dict(cls, d: dict[str, Any]) -> "Roteiro":
        a = dict(d.get("parte_a", {}))
        a["personagens"] = [Personagem(**p) for p in a.get("personagens", [])]
        a["cenas"] = [CenaRoteiro(**c) for c in a.get("cenas", [])]
        dados = {k: v for k, v in d.items() if k not in ("parte_a", "parte_b")}
        return cls(**dados, parte_a=ParteA(**a), parte_b=ParteB(**d.get("parte_b", {})))

    @classmethod
    def de_json(cls, texto: str) -> "Roteiro":
        return cls.de_dict(json.loads(texto))
