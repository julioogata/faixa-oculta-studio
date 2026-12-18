"""Log em português: uma linha por acontecimento, na tela e no log.txt do projeto."""

from __future__ import annotations

import datetime as _dt
import sys
from pathlib import Path


class Log:
    """Escreve mensagens com a etapa em que o programa está.

    Cada linha vai para a tela (stderr, se `na_tela`) e, se houver arquivo, para o log do projeto.
    """

    def __init__(self, arquivo: Path | None = None, na_tela: bool = True) -> None:
        self.arquivo = arquivo
        self.na_tela = na_tela

    def _escrever(self, nivel: str, etapa: str, mensagem: str) -> None:
        agora = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = f"[{agora}] {nivel:<7} {etapa}: {mensagem}"
        if self.na_tela:
            # stderr: a saída padrão fica livre para resultados (e para o MCP).
            print(linha, file=sys.stderr)
        if self.arquivo is not None:
            self.arquivo.parent.mkdir(parents=True, exist_ok=True)
            with self.arquivo.open("a", encoding="utf-8") as f:
                f.write(linha + "\n")

    def info(self, etapa: str, mensagem: str) -> None:
        self._escrever("INFO", etapa, mensagem)

    def aviso(self, etapa: str, mensagem: str) -> None:
        self._escrever("AVISO", etapa, mensagem)

    def erro(self, etapa: str, mensagem: str) -> None:
        self._escrever("ERRO", etapa, mensagem)

    def decisao(self, etapa: str, mensagem: str) -> None:
        """Algo que precisa do Julio para seguir."""
        self._escrever("DECIDIR", etapa, mensagem)
