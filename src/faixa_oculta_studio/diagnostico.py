"""Diagnóstico do computador: confere o que o Studio precisa, sem instalar nada.

Cada item diz se está pronto, o que foi achado e, quando falta, o que fazer.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .config import Config

# Versão do HyperFrames que os vídeos atuais usam (kit/package.json).
VERSAO_HYPERFRAMES = "0.9.78"

# Os scripts do kit acrescentam estas pastas ao PATH; o Studio faz igual.
PASTAS_EXTRAS = ("~/.local/bin", "~/.local/node/bin", "/opt/homebrew/bin", "/usr/local/bin")


@dataclass
class Item:
    nome: str
    pronto: bool
    achado: str
    como_resolver: str = ""
    obrigatorio: bool = True


Rodar = Callable[[list[str], float], tuple[int, str]]


def _rodar(cmd: list[str], timeout: float = 20.0) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=ambiente())
        return r.returncode, (r.stdout + r.stderr).strip()
    except FileNotFoundError:
        return 127, ""
    except subprocess.TimeoutExpired:
        return 124, "demorou demais para responder"


def ambiente() -> dict[str, str]:
    """PATH com as pastas que o kit também usa."""
    env = dict(os.environ)
    extras = [str(Path(p).expanduser()) for p in PASTAS_EXTRAS]
    env["PATH"] = os.pathsep.join(extras + [env.get("PATH", "")])
    return env


def achar(programa: str) -> str | None:
    return shutil.which(programa, path=ambiente()["PATH"])


def _primeira_linha(texto: str) -> str:
    return texto.splitlines()[0] if texto else ""


def checar_python() -> Item:
    v = sys.version_info
    ok = v >= (3, 10)
    return Item(
        "Python 3.10 ou mais novo",
        ok,
        f"Python {v.major}.{v.minor}.{v.micro}",
        "" if ok else "Instalar um Python mais novo (por exemplo, pelo site python.org).",
    )


def checar_programa(nome: str, descricao: str, como: str, rodar: Rodar = _rodar,
                    achar_fn: Callable[[str], str | None] = achar) -> Item:
    caminho = achar_fn(nome)
    if not caminho:
        return Item(descricao, False, "não encontrado", como)
    codigo, saida = rodar([caminho, "-version" if nome.startswith("ff") else "--version"], 20.0)
    versao = _primeira_linha(saida) if codigo == 0 else "encontrado, mas não respondeu"
    return Item(descricao, codigo == 0, f"{versao} ({caminho})", "" if codigo == 0 else como)


def checar_node(rodar: Rodar = _rodar, achar_fn: Callable[[str], str | None] = achar) -> Item:
    caminho = achar_fn("node")
    como = "Instalar o Node.js 18 ou mais novo (site nodejs.org)."
    if not caminho:
        return Item("Node.js 18 ou mais novo", False, "não encontrado", como)
    codigo, saida = rodar([caminho, "--version"], 20.0)
    m = re.match(r"v(\d+)", saida or "")
    ok = codigo == 0 and m is not None and int(m.group(1)) >= 18
    return Item("Node.js 18 ou mais novo", ok, f"{saida or 'sem resposta'} ({caminho})", "" if ok else como)


def checar_hyperframes(rodar: Rodar = _rodar, achar_fn: Callable[[str], str | None] = achar) -> Item:
    """Confere se o HyperFrames já está baixado no cache do npx (sem baixar nada)."""
    npx = achar_fn("npx")
    nome = f"HyperFrames {VERSAO_HYPERFRAMES} (render e transcrição)"
    if not npx:
        return Item(nome, False, "npx não encontrado", "Instalar o Node.js, que traz o npx.")
    codigo, saida = rodar([npx, "--no-install", f"hyperframes@{VERSAO_HYPERFRAMES}", "--version"], 60.0)
    if codigo == 0:
        return Item(nome, True, _primeira_linha(saida) or "pronto")
    return Item(
        nome, False, "ainda não está no cache deste computador",
        f"Na primeira vez ele é baixado com: npx hyperframes@{VERSAO_HYPERFRAMES} --version "
        "(eu só rodo isso com o seu OK).",
    )


def checar_pasta(nome: str, pasta: Path, arquivos: tuple[str, ...] = (), como: str = "") -> Item:
    if not pasta.is_dir():
        return Item(nome, False, f"pasta não existe: {pasta}", como or "Conferir o caminho em [pastas] no config.toml.")
    faltando = [a for a in arquivos if not (pasta / a).exists()]
    if faltando:
        return Item(nome, False, f"{pasta} (faltam: {', '.join(faltando)})", como or "Conferir se a pasta é a certa.")
    return Item(nome, True, str(pasta))


def checar_config(config: Config) -> list[Item]:
    itens = []
    arq = config.arquivo
    if arq and arq.exists():
        itens.append(Item("Arquivo de configuração", True, str(arq), obrigatorio=False))
    else:
        itens.append(Item(
            "Arquivo de configuração", True,
            f"não existe ({arq}); usando os padrões do pacote", obrigatorio=False,
        ))
    chaves = config.arquivo_chaves
    if chaves.exists():
        from .config import carregar_chaves

        nomes = sorted(carregar_chaves(config))
        achado = f"{chaves} com: {', '.join(nomes) if nomes else 'nenhuma chave preenchida'}"
        itens.append(Item("Chaves de API", bool(nomes), achado,
                          "" if nomes else "Preencher a chave do provedor escolhido em chaves.toml.",
                          obrigatorio=False))
    else:
        itens.append(Item(
            "Chaves de API", False, f"ainda não criado ({chaves})",
            "Só será preciso no módulo de personagens e cenas; o guia explica como criar.",
            obrigatorio=False,
        ))
    return itens


def diagnosticar(config: Config, rodar: Rodar = _rodar,
                 achar_fn: Callable[[str], str | None] = achar) -> list[Item]:
    p = config.pastas
    return [
        checar_python(),
        checar_programa("ffmpeg", "ffmpeg (áudio e vídeo)", "Instalar o ffmpeg (por exemplo: brew install ffmpeg).",
                        rodar, achar_fn),
        checar_programa("ffprobe", "ffprobe (medir duração)", "Vem junto com o ffmpeg.", rodar, achar_fn),
        checar_node(rodar, achar_fn),
        checar_hyperframes(rodar, achar_fn),
        checar_pasta("Pasta da Faixa Oculta", p.faixa_oculta, ("HISTORICO-POSTS.md",)),
        checar_pasta("Kit de desenhos", p.kit, ("CATALOGO.md", "carregar.py", "pecas")),
        *checar_config(config),
    ]


def relatorio(itens: list[Item]) -> str:
    linhas = ["Diagnóstico do Faixa Oculta Studio", ""]
    for i in itens:
        marca = "OK  " if i.pronto else ("FALTA" if i.obrigatorio else "OPC ")
        linhas.append(f"[{marca}] {i.nome}: {i.achado}")
        if not i.pronto and i.como_resolver:
            linhas.append(f"        O que fazer: {i.como_resolver}")
    faltando = [i for i in itens if i.obrigatorio and not i.pronto]
    linhas.append("")
    if faltando:
        linhas.append(f"Faltam {len(faltando)} itens obrigatórios. Nada foi instalado.")
    else:
        linhas.append("Tudo o que é obrigatório está pronto.")
    return "\n".join(linhas)
