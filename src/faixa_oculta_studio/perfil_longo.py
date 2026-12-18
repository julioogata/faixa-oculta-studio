"""Módulo 7: perfil YouTube longo (3–5 min, 16:9, capítulos, sem loop, termina na tela de próximo vídeo).

As regras do Reels (45–55s, loop) ficam como estão; este perfil só vale para roteiros marcados
'Perfil: YouTube longo' (ou criados com fos novo --perfil longo).

Capítulos no roteiro: na Parte A, a cena que abre um capítulo leva o rótulo 'capítulo N — Título'
(ex.: '12. 60–64s, capítulo 2 — A fuga: ...'). Dentro de cada capítulo, as cenas marcadas 'gancho', 'conflito'
e 'virada' fecham o ciclo do capítulo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .roteiro.modelo import Roteiro

PERFIS = ("reels", "youtube_longo")
_RE_CAP = re.compile(r"cap[íi]tulo\s*(\d+)\s*(?:[—–:\-]\s*([^,;]*))?", re.I)


def eh_longo(roteiro: Roteiro) -> bool:
    return roteiro.perfil == "youtube_longo"


def formato_principal(roteiro: Roteiro) -> str:
    return "youtube" if eh_longo(roteiro) else "reels"


@dataclass
class Capitulo:
    numero: int
    titulo: str
    inicio_s: float
    fim_s: float
    papeis: list[str] = field(default_factory=list)  # gancho, conflito, virada achados nas cenas do capítulo

    @property
    def faltam(self) -> list[str]:
        return [p for p in ("gancho", "conflito", "virada") if p not in self.papeis]


def capitulos(roteiro: Roteiro) -> list[Capitulo]:
    cenas = roteiro.parte_a.cenas
    caps: list[Capitulo] = []
    for c in cenas:
        m = _RE_CAP.search(c.rotulo)
        if m:
            titulo = (m.group(2) or "").strip(" .,;") or f"Capítulo {m.group(1)}"
            caps.append(Capitulo(int(m.group(1)), titulo[:1].upper() + titulo[1:], c.inicio_s, c.fim_s))
        if caps:
            caps[-1].fim_s = max(caps[-1].fim_s, c.fim_s)
            for papel in ("gancho", "conflito", "virada"):
                if papel in c.rotulo and papel not in caps[-1].papeis:
                    caps[-1].papeis.append(papel)
    return caps


def _mmss(s: float) -> str:
    s = max(0, int(round(s)))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def capitulos_reais(roteiro: Roteiro, audio_s: float | None) -> list[tuple[float, str]]:
    """Início de cada capítulo no vídeo: tempos do roteiro levados para a duração real da narração gravada."""
    caps = capitulos(roteiro)
    if not caps:
        return []
    fim_roteiro = max((c.fim_s for c in roteiro.parte_a.cenas), default=0.0) or 1.0
    fator = (audio_s / fim_roteiro) if audio_s else 1.0
    out = [(0.0 if k == 0 else round(c.inicio_s * fator, 1), c.titulo) for k, c in enumerate(caps)]
    return out


def descricao_youtube(roteiro: Roteiro, audio_s: float | None) -> tuple[str, list[str]]:
    """Descrição do YouTube: a legenda SEO do roteiro + a lista de capítulos. Devolve (texto, avisos)."""
    caps = capitulos_reais(roteiro, audio_s)
    avisos = []
    if len(caps) < 3:
        avisos.append(f"O YouTube só mostra capítulos com 3 ou mais; o roteiro tem {len(caps)}.")
    curtos = [t for (a, t), (b, _) in zip(caps, caps[1:]) if b - a < 10]
    if curtos:
        avisos.append(f"Capítulos com menos de 10 s (o YouTube ignora): {', '.join(curtos)}.")
    linhas = [roteiro.parte_b.legenda_seo.strip(), "", "Capítulos:"] + [f"{_mmss(a)} {t}" for a, t in caps]
    return "\n".join(linhas).strip() + "\n", avisos


REGRAS_CENAS_LONGO = """PERFIL YOUTUBE LONGO (vale no lugar das regras de loop do Reels):
- Sem loop: a última cena é a TELA DE PRÓXIMO VÍDEO (m_proximo), com o lado direito livre para o elemento de
  tela final do YouTube. A capa continua sendo a cena 0, com título entre 20% e 80% da altura.
- Fundo sempre o papel pautado bege com o chão de tábuas (floor/CHAO). Nada de raios nem cenário temático:
  cenário fora do pautado só com aprovação do Julio para este vídeo.
- Capítulos: a primeira cena de cada capítulo leva no carimbo o título do capítulo. Cada capítulo tem gancho,
  conflito e virada, e a cena mostra o que está sendo falado, como no Reels."""


def problemas_de_fundo(cenas_previa: list[dict[str, Any]], indices: list[int]) -> list[dict[str, Any]]:
    """No perfil longo o fundo é sempre o pautado: raios (R) ou palco viram problema da cena."""
    problemas = []
    for i, c in zip(indices, cenas_previa):
        if 'id="ry' in c.get("art", ""):
            problemas.append({"cena": i, "problema": "fundo de raios: no YouTube longo o fundo é sempre o papel pautado bege "
                                                     "(cenário diferente só com aprovação do Julio)"})
    return problemas
