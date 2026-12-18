"""Transcrição com tempo de cada palavra, usando o HyperFrames (Parakeet), como o kit já faz.

O programa não baixa nada sozinho: se o HyperFrames não estiver no cache do npx, ele para e
pede o seu OK.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Protocol

from ..diagnostico import VERSAO_HYPERFRAMES, achar, ambiente
from ..erros import ErroStudio


class Transcritor(Protocol):
    def transcrever(self, wav: Path) -> list[dict]:
        """Lista de palavras: {"text", "start", "end"} em segundos."""


def ler_transcricao(arquivo: Path) -> list[dict]:
    dados = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    palavras = dados if isinstance(dados, list) else dados.get("words", [])
    return [{"text": str(w["text"]), "start": float(w["start"]), "end": float(w["end"])} for w in palavras]


class TranscritorHyperFrames:
    def __init__(self, versao: str = VERSAO_HYPERFRAMES, idioma: str = "pt", permitir_baixar: bool = False) -> None:
        self.versao = versao
        self.idioma = idioma
        self.permitir_baixar = permitir_baixar

    def transcrever(self, wav: Path) -> list[dict]:
        npx = achar("npx")
        if not npx:
            raise ErroStudio("Não achei o npx (Node.js) neste computador.", "Rode 'fos diagnostico'.")
        pasta = wav.parent
        antes = {p: p.stat().st_mtime for p in pasta.rglob("transcript.json")}
        flag = "--yes" if self.permitir_baixar else "--no-install"
        cmd = [npx, flag, f"hyperframes@{self.versao}", "transcribe", wav.name,
               "--engine", "auto", "--language", self.idioma]
        r = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True, env=ambiente(), timeout=900)
        if r.returncode != 0:
            if not self.permitir_baixar and "npx" in (r.stderr + r.stdout).lower():
                raise ErroStudio(
                    f"O HyperFrames {self.versao} não está baixado neste computador.",
                    "Diga se posso baixar (é o mesmo que o kit já usa).",
                )
            ultima = ((r.stderr or r.stdout).strip().splitlines() or ["sem detalhes"])[-1]
            raise ErroStudio(f"A transcrição falhou: {ultima}", "Confira se a narração tem voz audível.")
        novos = [p for p in pasta.rglob("transcript.json") if antes.get(p) != p.stat().st_mtime]
        if not novos:
            raise ErroStudio("A transcrição terminou mas não gerou o transcript.json.", "Tente de novo.")
        destino = pasta / "transcricao.json"
        palavras = ler_transcricao(novos[0])
        destino.write_text(json.dumps(palavras, ensure_ascii=False, indent=1), encoding="utf-8")
        return palavras


class TranscritorArquivo:
    """Usa uma transcrição que já existe (útil para refazer só a sincronia, sem pagar nada)."""

    def __init__(self, arquivo: Path) -> None:
        self.arquivo = arquivo

    def transcrever(self, wav: Path) -> list[dict]:
        return ler_transcricao(self.arquivo)
