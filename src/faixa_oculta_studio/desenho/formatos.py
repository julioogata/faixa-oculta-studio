"""Módulo 6: medidas de cada formato. Cada formato recompõe as cenas (nada de faixa vertical no meio).

O 9:16 (reels) é o padrão do canal e fica exatamente como sempre foi. Os outros têm o próprio tamanho de
composição, faixa da legenda, linha do chão e altura do carimbo; o título da capa continua medido entre 20% e 80%
da altura. Os números daqui e os de pecas/personagens997.py (FOS_LAYOUTS) são os mesmos (há teste para isso).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Layout:
    nome: str
    largura: int  # tamanho da composição (o render sobe para o tamanho final)
    altura: int
    legenda: tuple[int, int]  # faixa reservada à legenda palavra por palavra (y de/até)
    legenda_top: int  # onde a legenda é desenhada (top do .cg)
    chao: int  # linha do chão
    topo: int  # top do carimbo (TOP)
    descricao: str

    @property
    def titulo_min(self) -> float:
        return 0.20 * self.altura

    @property
    def titulo_max(self) -> float:
        return 0.80 * self.altura


LAYOUTS = {
    "reels": Layout("reels", 720, 1280, (960, 1110), 985, 905, 168, "9:16 vertical (Reels/TikTok/Shorts), o padrão do canal"),
    "youtube": Layout("youtube", 1280, 720, (560, 650), 572, 520, 56, "16:9 deitado (YouTube)"),
    "quadrado": Layout("quadrado", 1080, 1080, (830, 950), 845, 770, 96, "1:1 quadrado (feed)"),
    "feed45": Layout("feed45", 1080, 1350, (1040, 1180), 1055, 960, 130, "4:5 (feed do Instagram/Facebook)"),
}


def layout(nome: str | None) -> Layout:
    return LAYOUTS[nome or "reels"]


def regras_do_formato(lay: Layout, recompor: bool = True) -> str:
    """O que muda nas regras de cena fora do 9:16 (o texto das regras do canal fica como está)."""
    if lay.nome == "reels":
        return ""
    base = (f"FORMATO {lay.descricao}: composição {lay.largura}x{lay.altura}. O cabeçalho já chama fos_formato("
            f'"{lay.nome}"), que ajusta W, H, TOP ({lay.topo}), CHAO ({lay.chao}), floor() e R(). Nesta versão valem estas '
            f"medidas no lugar das do 9:16: título da capa entre y={lay.titulo_min:.0f} e y={lay.titulo_max:.0f}; "
            f"nada de texto na faixa da legenda (y={lay.legenda[0]} a y={lay.legenda[1]}); chão em CHAO; centro em W/2.")
    if not recompor:
        return base + " Distribua personagens e objetos no quadro deitado (lado a lado); os moldes m_* já se ajustam."
    return base + (" Recomponha cada cena aprovada do 9:16 para este quadro: mesma ordem, mesmos índices, mesmo texto, mesmo plano "
            "de expressões e o mesmo objeto central, com os personagens e objetos redistribuídos no espaço (lado a lado "
            "no 16:9). Nada de esticar nem de pôr a cena vertical no meio com faixas. Os moldes m_* já se ajustam sozinhos.")


def ajustar_legendas(pasta: Path, lay: Layout) -> None:
    """A legenda do kit é desenhada no top do 9:16; nos outros formatos, desce para a faixa do formato."""
    if lay.nome == "reels":
        return
    arq = pasta / "compositions" / "legendas.html"
    if arq.exists():
        texto = arq.read_text(encoding="utf-8")
        novo = re.sub(r"(\.cg\s*\{[^}]*?top:)\d+px", rf"\g<1>{lay.legenda_top}px", texto)
        arq.write_text(novo, encoding="utf-8")
