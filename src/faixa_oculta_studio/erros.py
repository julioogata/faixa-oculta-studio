"""Erros do Studio: sempre com uma mensagem em português e o que o Julio precisa fazer."""

from __future__ import annotations


class ErroStudio(Exception):
    """Erro que pode ser mostrado ao Julio sem traduzir nada de programação."""

    def __init__(self, mensagem: str, o_que_fazer: str = "") -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.o_que_fazer = o_que_fazer

    def __str__(self) -> str:
        if self.o_que_fazer:
            return f"{self.mensagem}\nO que fazer: {self.o_que_fazer}"
        return self.mensagem


class ErroRoteiro(ErroStudio):
    """O roteiro não pôde ser lido ou está incompleto."""


class ErroConfiguracao(ErroStudio):
    """O arquivo de configuração tem um problema."""


class ErroProjeto(ErroStudio):
    """Problema com a pasta ou o estado de um projeto."""
