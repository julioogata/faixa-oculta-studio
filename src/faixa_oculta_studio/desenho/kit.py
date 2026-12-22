"""Ponte com o kit de peças do Faixa Oculta (pasta kit/ do Julio).

O visual do canal mora no kit: desenhos SVG escritos em Python (base, desenhos, extras, personagensNN...).
O Studio não copia nem muda o kit. Ele:
- lê o CATALOGO.md e um arquivo de personagens recente, para a IA desenhar no mesmo traço;
- confere o código que a IA escreveu antes de rodar (só desenho, nada de arquivos, rede ou sistema);
- roda o desenho num processo separado, com tempo limite, carregando o kit pelo próprio carregar.py.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ..erros import ErroConfiguracao, ErroStudio

W, H = 720, 1280  # tamanho de trabalho do kit (o render sobe para 4K e reduz para 1080x1920)

# O que o código da IA pode usar. Desenho é só texto SVG: não precisa abrir arquivo, importar sistema etc.
IMPORTS_LIVRES = {"math", "re", "random"}
NOMES_PROIBIDOS = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "input",
                   "breakpoint", "memoryview", "help", "exit", "quit"}
MODULOS_PROIBIDOS = {"os", "sys", "subprocess", "shutil", "socket", "pathlib", "importlib", "builtins", "io",
                     "urllib", "http", "glob", "pickle", "ctypes"}


# Peças do próprio Studio (não são do kit nem de um vídeo): entram em todo desenho e em toda composição do Studio,
# depois dos personagens. Hoje: tres_quartos() (rosto virado em três-quartos para qualquer personagem).
PASTA_PECAS_STUDIO = Path(__file__).parent / "pecas"


def pecas_studio() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(PASTA_PECAS_STUDIO.glob("personagens*.py"))}


class ErroDesenho(ErroStudio):
    """O código de um desenho não rodou ou não passou na conferência."""


def conferir_codigo(codigo: str) -> list[str]:
    """Problemas que impedem rodar o código da IA. Lista vazia = pode rodar."""
    try:
        arvore = ast.parse(codigo)
    except SyntaxError as e:
        return [f"erro de sintaxe na linha {e.lineno}: {e.msg}"]
    problemas: list[str] = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for n in no.names:
                if n.name.split(".")[0] not in IMPORTS_LIVRES:
                    problemas.append(f"linha {no.lineno}: import de '{n.name}' não é permitido")
        elif isinstance(no, ast.ImportFrom):
            if (no.module or "").split(".")[0] not in IMPORTS_LIVRES:
                problemas.append(f"linha {no.lineno}: import de '{no.module}' não é permitido")
        elif isinstance(no, ast.Name) and (no.id in NOMES_PROIBIDOS or no.id in MODULOS_PROIBIDOS):
            problemas.append(f"linha {no.lineno}: '{no.id}' não é permitido em desenho")
        elif isinstance(no, ast.Attribute) and no.attr.startswith("__"):
            problemas.append(f"linha {no.lineno}: atributo '{no.attr}' não é permitido")
    return problemas


def nome_valido(nome: str) -> bool:
    return bool(re.fullmatch(r"[a-z_][a-z0-9_]*", nome))


@dataclass
class Kit:
    pasta: Path

    def __post_init__(self) -> None:
        self.pasta = Path(self.pasta).expanduser()

    def conferir(self) -> None:
        faltando = [n for n in ("pecas", "CATALOGO.md", "carregar.py") if not (self.pasta / n).exists()]
        if faltando:
            raise ErroConfiguracao(f"O kit em {self.pasta} está incompleto (falta: {', '.join(faltando)}).",
                                   "Confira a pasta 'kit' em [pastas] no config.toml.")

    @property
    def pecas(self) -> Path:
        return self.pasta / "pecas"

    def catalogo(self) -> str:
        self.conferir()
        return (self.pasta / "CATALOGO.md").read_text(encoding="utf-8")

    def arquivos_personagens(self) -> list[Path]:
        return sorted(self.pecas.glob("personagens*.py"), key=_numero)

    def ultimo_numero(self) -> int:
        nums = [_numero(p) for p in self.arquivos_personagens()]
        videos = [_numero(p) for p in self.pasta.parent.glob("video-*") if p.is_dir()]
        return max(nums + videos + [0])

    def exemplo_personagens(self) -> str:
        """O arquivo de personagens mais recente: mostra para a IA o jeito de criar gente nova no kit."""
        arqs = self.arquivos_personagens()
        return arqs[-1].read_text(encoding="utf-8") if arqs else ""

    def modelo_build(self) -> str:
        arq = self.pasta / "modelo_build.py"
        return arq.read_text(encoding="utf-8") if arq.exists() else ""

    def exemplo_build(self) -> str:
        """O build.py do vídeo mais recente: mostra para a IA como as cenas são escritas."""
        builds = sorted((p for p in self.pasta.parent.glob("video-*/build.py")), key=lambda p: _numero(p.parent))
        return builds[-1].read_text(encoding="utf-8") if builds else ""

    def funcoes_existentes(self) -> set[str]:
        """Nomes de funções já definidas no kit (para a IA não sobrescrever sem querer)."""
        nomes: set[str] = set()
        for arq in self.pecas.glob("*.py"):
            nomes.update(re.findall(r"^def ([A-Za-z_][A-Za-z0-9_]*)\(", arq.read_text(encoding="utf-8"), re.M))
        return nomes

    def descricao_da_funcao(self, nome: str) -> str:
        """O comentário que o kit põe na linha do def (ex.: '# rosto redondo, topete...'), se houver."""
        for arq in sorted(self.pecas.glob("*.py")):
            m = re.search(rf"^def {re.escape(nome)}\(.*?#\s*(.+)$", arq.read_text(encoding="utf-8"), re.M)
            if m:
                return m.group(1).strip()
        return ""

    def desenhar(self, chamadas: dict[str, str], extras: dict[str, str] | None = None, timeout: int = 90) -> dict[str, str]:
        """Roda expressões do kit e devolve o SVG de cada uma.

        chamadas: {nome: expressão Python} — ex.: {"b1": 'belchior51("b1", 0, 0, 1.0, mouth="grin")'}
        extras: {nome_do_arquivo: código} — personagens novos (personagensNN.py) que entram depois dos do kit.
        Expressão que falhar volta como 'ERRO: ...' (as outras continuam).
        """
        self.conferir()
        extras = extras or {}
        for nome, codigo in extras.items():
            if not re.fullmatch(r"personagens\d+\.py", nome):
                raise ErroDesenho(f"Nome de arquivo inválido para personagens: {nome}.")
            problemas = conferir_codigo(codigo)
            if problemas:
                raise ErroDesenho("O código dos personagens não passou na conferência: " + "; ".join(problemas))
        with tempfile.TemporaryDirectory(prefix="fos-desenho-") as tmp:
            raiz = Path(tmp)
            os.symlink(self.pasta, raiz / "kit", target_is_directory=True)
            video = raiz / "video-fos"
            (video / "compositions").mkdir(parents=True)
            for nome, codigo in {**extras, **pecas_studio()}.items():
                (video / nome).write_text(codigo, encoding="utf-8")
            (video / "chamadas.json").write_text(json.dumps(chamadas, ensure_ascii=False), encoding="utf-8")
            (video / "rodar.py").write_text(_RODAR, encoding="utf-8")
            try:
                proc = subprocess.run([sys.executable, "-I", str(video / "rodar.py")], cwd=video, capture_output=True,
                                      text=True, timeout=timeout)
            except subprocess.TimeoutExpired as e:
                raise ErroDesenho(f"O desenho demorou mais de {timeout} s e foi interrompido.") from e
            if proc.returncode != 0:
                ultima = (proc.stderr.strip().splitlines() or ["sem mensagem"])[-1]
                raise ErroDesenho(f"O kit não carregou com os personagens novos: {ultima}", "A IA vai corrigir o código.")
            return json.loads((video / "saida.json").read_text(encoding="utf-8"))


    def previa_build(self, cabecalho: str, codigo: str, extras: dict[str, str] | None = None, timeout: int = 120) -> dict:
        """Roda um build.py (cabeçalho do Studio + código da IA) sem gerar arquivos.

        Devolve cada cena (arte SVG, textos, se é escura, início) e o CSS do kit. Só o código da IA é conferido;
        o cabeçalho é do Studio.
        """
        problemas = conferir_codigo(codigo)
        if problemas:
            raise ErroDesenho("O build não passou na conferência: " + "; ".join(problemas))
        corpo = cabecalho.replace(LINHA_CARREGAR, "") + codigo
        return self._rodar(_PREVIA, {"build.py": corpo}, extras or {}, timeout)

    def _rodar(self, script: str, dados: dict[str, str], extras: dict[str, str], timeout: int) -> dict:
        self.conferir()
        with tempfile.TemporaryDirectory(prefix="fos-previa-") as tmp:
            raiz = Path(tmp)
            os.symlink(self.pasta, raiz / "kit", target_is_directory=True)
            video = raiz / "video-fos"
            (video / "compositions").mkdir(parents=True)
            for nome, codigo in {**extras, **pecas_studio(), **dados}.items():
                (video / nome).write_text(codigo, encoding="utf-8")
            (video / "rodar.py").write_text(script, encoding="utf-8")
            try:
                proc = subprocess.run([sys.executable, "-I", str(video / "rodar.py")], cwd=video, capture_output=True,
                                      text=True, timeout=timeout)
            except subprocess.TimeoutExpired as e:
                raise ErroDesenho(f"O build demorou mais de {timeout} s e foi interrompido.") from e
            if proc.returncode != 0:
                ultima = (proc.stderr.strip().splitlines() or ["sem mensagem"])[-1]
                raise ErroDesenho(f"O kit não carregou: {ultima}")
            return json.loads((video / "saida.json").read_text(encoding="utf-8"))


LINHA_CARREGAR = 'exec(open(os.path.join(HERE, "..", "kit", "carregar.py")).read())'


def _numero(p: Path) -> int:
    m = re.findall(r"\d+", p.stem if p.is_file() else p.name)
    return int(m[0]) if m else 0


# Roda dentro da pasta temporária: carrega o kit do jeito dos vídeos (carregar.py) e avalia cada chamada.
_RODAR = r'''
import json, math, os, re, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "kit", "carregar.py")).read())
_saida = {}
for _nome, _expr in json.load(open(os.path.join(HERE, "chamadas.json"))).items():
    try:
        _saida[_nome] = str(eval(_expr))
    except Exception as _e:
        _saida[_nome] = "ERRO: " + type(_e).__name__ + ": " + str(_e)
json.dump(_saida, open(os.path.join(HERE, "saida.json"), "w"))
'''

# Prévia do build: carrega o kit, troca scene() por uma que só anota, e roda o build (sem a linha do carregar.py).
_PREVIA = r'''
import json, math, os, re, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "..", "kit", "carregar.py")).read())
_cenas = []
def scene(sid, d, art, html_over, js, dark=False, **kw):
    _cenas.append({"sid": sid, "d": d, "art": art, "over": html_over, "dark": bool(dark), "js_ok": isinstance(js, str),
                   "cinema": (re.findall(r"/\* fos-cine (\{.*?\}) \*/", js if isinstance(js, str) else "") or [""])[0]})
def finish():
    pass
_saida = {"cenas": [], "css": globals().get("CSS", "")}
try:
    exec(compile(open(os.path.join(HERE, "build.py")).read(), "build.py", "exec"))
    for (_sid, _ini, _d), _c in zip(S, _cenas):
        _c["inicio"] = _ini
    _saida["cenas"] = _cenas
    _saida["css"] = globals().get("CSS", "")  # depois do build: fos_formato() ajusta o tamanho
except Exception as _e:
    _tb = traceback.extract_tb(_e.__traceback__)
    _linha = [f.lineno for f in _tb if f.filename == "build.py"]
    _saida["erro"] = type(_e).__name__ + ": " + str(_e) + (f" (linha {_linha[-1]} do build)" if _linha else "")
json.dump(_saida, open(os.path.join(HERE, "saida.json"), "w"))
'''
