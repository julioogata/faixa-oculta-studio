"""Projetos: uma pasta por vídeo, com roteiro, estado das etapas, aprovações e log.

Estrutura de um projeto::

    studio-projetos/2026-12-18-belchior/
        roteiro-original.txt   o texto exatamente como chegou
        roteiro.json           o roteiro separado em partes (para aprovar)
        roteiro.md             o mesmo, para ler
        validacao.md           o checklist marcado
        estado.json            em que etapa está, o que foi aprovado e por quem
        log.txt                tudo o que aconteceu, em português
        personagens/ cenas/ audio/ video/ pacote/

O programa só avança uma etapa depois que a anterior foi aprovada, a menos que o projeto
esteja em "aprovar tudo" (o Julio escolhe isso quando confiar no resultado).
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .config import Config
from .erros import ErroProjeto
from .log import Log
from .roteiro.modelo import Roteiro
from .roteiro.texto import sem_acento

ETAPAS = ("roteiro", "validacao", "personagens", "cenas", "narracao", "video", "pacote")
NOMES_ETAPAS = {
    "roteiro": "Roteiro convertido",
    "validacao": "Validação do padrão",
    "personagens": "Folha de personagens",
    "cenas": "Cenas geradas",
    "narracao": "Narração e sincronia",
    "video": "Vídeo final",
    "pacote": "Legenda e pacote de postagem",
}
# Etapas que o Julio aprova (as outras avançam sozinhas quando dão certo).
ETAPAS_COM_APROVACAO = ("roteiro", "personagens", "cenas", "video")
SUBPASTAS = ("personagens", "cenas", "audio", "video", "pacote")
# O que cada etapa precisa ter aprovado antes. A narração pode andar junto com os desenhos.
DEPENDE_DE = {
    "roteiro": (),
    "validacao": ("roteiro",),
    "personagens": ("validacao",),
    "cenas": ("personagens",),
    "narracao": ("validacao",),
    "video": ("cenas", "narracao"),
    "pacote": ("video",),
}
# O que deixa de valer quando uma etapa é refeita (cenas seguem os tempos da narração; o vídeo leva cenas e voz).
AFETA = {
    "personagens": ("cenas", "video", "pacote"),
    "narracao": ("cenas", "video", "pacote"),
    "cenas": ("video", "pacote"),
    "video": ("pacote",),
}
COMO_FAZER = {
    "roteiro": "fos novo roteiro.txt",
    "validacao": "fos validar {id}",
    "personagens": "fos personagens {id}",
    "cenas": "fos cenas {id}",
    "narracao": "fos narracao {id} narracao.m4a",
    "video": "fos video {id}",
}


def agora() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def slug(texto: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", sem_acento(texto).lower()).strip("-")
    return s[:50].rstrip("-") or "video"


@dataclass
class EstadoEtapa:
    situacao: str = "pendente"  # pendente | pronta | aprovada | reprovada | parada
    mensagem: str = ""
    arquivos: list[str] = field(default_factory=list)
    atualizado_em: str = ""
    aprovado_por: str = ""
    excecoes: list[str] = field(default_factory=list)  # itens da validação aprovados como exceção
    motivo: str = ""


@dataclass
class Estado:
    id: str
    titulo: str
    criado_em: str
    aprovar_tudo: bool = False
    formatos: list[str] = field(default_factory=lambda: ["reels"])
    etapas: dict[str, EstadoEtapa] = field(default_factory=lambda: {e: EstadoEtapa() for e in ETAPAS})
    custos_estimados: dict[str, float] = field(default_factory=dict)

    @classmethod
    def de_dict(cls, d: dict[str, Any]) -> "Estado":
        etapas = {e: EstadoEtapa(**d.get("etapas", {}).get(e, {})) for e in ETAPAS}
        resto = {k: v for k, v in d.items() if k != "etapas"}
        return cls(**resto, etapas=etapas)

    def etapa_atual(self) -> str:
        for e in ETAPAS:
            if self.etapas[e].situacao != "aprovada":
                return e
        return "concluido"


class Projeto:
    def __init__(self, pasta: Path) -> None:
        self.pasta = pasta
        if not self.arquivo_estado.exists():
            raise ErroProjeto(f"Não achei um projeto em {pasta}.", "Confira o nome com 'fos listar'.")
        self.estado = Estado.de_dict(json.loads(self.arquivo_estado.read_text(encoding="utf-8")))
        self.log = Log(self.pasta / "log.txt")

    # ------------------------------------------------------------- caminhos
    @property
    def arquivo_estado(self) -> Path:
        return self.pasta / "estado.json"

    @property
    def arquivo_roteiro(self) -> Path:
        return self.pasta / "roteiro.json"

    @property
    def id(self) -> str:
        return self.estado.id

    # ------------------------------------------------------------- criação
    @classmethod
    def criar(cls, config: Config, texto_original: str, roteiro: Roteiro, data: _dt.date | None = None) -> "Projeto":
        base = config.pastas.projetos
        base.mkdir(parents=True, exist_ok=True)
        data = data or _dt.date.today()
        nome = f"{data.isoformat()}-{slug(roteiro.titulo)}"
        pasta, n = base / nome, 2
        while pasta.exists():
            pasta, n = base / f"{nome}-{n}", n + 1
        pasta.mkdir()
        for sub in SUBPASTAS:
            (pasta / sub).mkdir()
        (pasta / "roteiro-original.txt").write_text(texto_original, encoding="utf-8")
        estado = Estado(id=pasta.name, titulo=roteiro.titulo, criado_em=agora())
        _gravar_json(pasta / "estado.json", _estado_dict(estado))
        p = cls(pasta)
        p.salvar_roteiro(roteiro)
        p.log.info("projeto", f"Projeto criado: {pasta.name}")
        return p

    @classmethod
    def abrir(cls, config: Config, id_ou_pasta: str) -> "Projeto":
        caminho = Path(id_ou_pasta).expanduser()
        if not caminho.is_absolute():
            caminho = config.pastas.projetos / id_ou_pasta
        return cls(caminho)

    # ------------------------------------------------------------- dados
    def salvar(self) -> None:
        _gravar_json(self.arquivo_estado, _estado_dict(self.estado))

    def salvar_roteiro(self, roteiro: Roteiro) -> None:
        _gravar_texto(self.arquivo_roteiro, roteiro.para_json())
        from .roteiro.apresentar import roteiro_em_markdown

        _gravar_texto(self.pasta / "roteiro.md", roteiro_em_markdown(roteiro))
        msg = "Roteiro separado em partes; aguardando sua aprovação."
        if roteiro.pendencias:
            msg += f" {len(roteiro.pendencias)} ponto(s) que não consegui ler."
        self.marcar("roteiro", "pronta", msg, ["roteiro.md", "roteiro.json"])

    def roteiro(self) -> Roteiro:
        return Roteiro.de_json(self.arquivo_roteiro.read_text(encoding="utf-8"))

    def marcar(self, etapa: str, situacao: str, mensagem: str, arquivos: list[str] | None = None) -> None:
        e = self.estado.etapas[etapa]
        e.situacao = situacao
        e.mensagem = mensagem
        if arquivos is not None:
            e.arquivos = arquivos
        e.atualizado_em = agora()
        self.salvar()
        nivel = self.log.decisao if situacao in ("pronta", "parada") else self.log.info
        nivel(NOMES_ETAPAS[etapa], mensagem)
        if situacao in ("pronta", "parada"):  # acabou de ser refeita
            self._desatualizar(etapa)

    def _desatualizar(self, etapa: str) -> None:
        """Tira o OK do que foi feito com a versão antiga desta etapa. Nenhum arquivo é apagado."""
        voltam = [d for d in AFETA.get(etapa, ()) if self.estado.etapas[d].situacao != "pendente"]
        for d in voltam:
            e = self.estado.etapas[d]
            e.situacao, e.aprovado_por, e.motivo, e.atualizado_em = "pendente", "", "", agora()
            e.mensagem = f"Refazer: a etapa '{NOMES_ETAPAS[etapa]}' mudou depois desta."
        if voltam:
            self.salvar()
            self.log.aviso(NOMES_ETAPAS[etapa], "Mudou, então precisa(m) ser refeita(s): "
                           + ", ".join(NOMES_ETAPAS[d] for d in voltam) + ".")

    # ------------------------------------------------------------- aprovação
    def pode_comecar(self, etapa: str) -> None:
        """Erro claro se a etapa anterior ainda não foi aprovada."""
        for anterior in DEPENDE_DE[etapa]:
            e = self.estado.etapas[anterior]
            if e.situacao == "pendente" and anterior in COMO_FAZER:
                raise ErroProjeto(
                    f"A etapa '{NOMES_ETAPAS[etapa]}' precisa de '{NOMES_ETAPAS[anterior]}', que ainda não está feita."
                    + (f" {e.mensagem}" if e.mensagem else ""),
                    f"Faça com: {COMO_FAZER[anterior].format(id=self.id)} e depois aprove.",
                )
            if e.situacao != "aprovada":
                raise ErroProjeto(
                    f"A etapa '{NOMES_ETAPAS[etapa]}' espera a aprovação de '{NOMES_ETAPAS[anterior]}'.",
                    f"Aprove com: fos aprovar {self.id} {anterior}",
                )

    def aprovar(self, etapa: str, por: str = "Julio", excecoes: list[str] | None = None, motivo: str = "") -> None:
        if etapa not in ETAPAS:
            raise ErroProjeto(f"Não existe a etapa '{etapa}'.", f"As etapas são: {', '.join(ETAPAS)}.")
        e = self.estado.etapas[etapa]
        if e.situacao == "pendente":
            raise ErroProjeto(f"A etapa '{NOMES_ETAPAS[etapa]}' ainda não foi feita.", "Gere a etapa antes de aprovar.")
        if etapa == "validacao" and e.situacao == "parada":
            falhas = set(self._falhas_validacao())
            excecoes = list(excecoes or [])
            faltando = falhas - set(excecoes)
            if faltando:
                raise ErroProjeto(
                    f"A validação parou nos itens: {', '.join(sorted(faltando))}.",
                    "Corrija o roteiro, ou aprove cada item como exceção dizendo o motivo.",
                )
            e.excecoes = sorted(excecoes)
        e.situacao = "aprovada"
        e.aprovado_por = por
        e.motivo = motivo
        e.atualizado_em = agora()
        self.salvar()
        extra = f" (exceções: {', '.join(e.excecoes)})" if e.excecoes else ""
        self.log.info(NOMES_ETAPAS[etapa], f"Aprovada por {por}{extra}." + (f" Motivo: {motivo}" if motivo else ""))

    def reprovar(self, etapa: str, motivo: str, por: str = "Julio") -> None:
        e = self.estado.etapas[etapa]
        e.situacao, e.motivo, e.aprovado_por, e.atualizado_em = "reprovada", motivo, por, agora()
        self.salvar()
        self.log.decisao(NOMES_ETAPAS[etapa], f"Reprovada por {por}: {motivo}")

    def _falhas_validacao(self) -> list[str]:
        arq = self.pasta / "validacao.json"
        if not arq.exists():
            return []
        return json.loads(arq.read_text(encoding="utf-8")).get("falhas", [])

    # ------------------------------------------------------------- resumo
    def status(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "titulo": self.estado.titulo,
            "pasta": str(self.pasta),
            "etapa_atual": self.estado.etapa_atual(),
            "aprovar_tudo": self.estado.aprovar_tudo,
            "etapas": {
                e: {
                    "nome": NOMES_ETAPAS[e],
                    "situacao": s.situacao,
                    "mensagem": s.mensagem,
                    "arquivos": [str(self.pasta / a) for a in s.arquivos],
                    "excecoes": s.excecoes,
                }
                for e, s in self.estado.etapas.items()
            },
        }

    def status_texto(self) -> str:
        s = self.status()
        linhas = [f"{s['titulo']}  ({s['id']})", f"Pasta: {s['pasta']}", f"Etapa atual: {s['etapa_atual']}", ""]
        for e, d in s["etapas"].items():
            linhas.append(f"  {d['situacao']:<10} {d['nome']}" + (f": {d['mensagem']}" if d["mensagem"] else ""))
        return "\n".join(linhas)


def listar(config: Config) -> list[dict[str, Any]]:
    base = config.pastas.projetos
    if not base.is_dir():
        return []
    projetos = []
    for p in sorted(base.iterdir(), reverse=True):
        if (p / "estado.json").exists():
            try:
                pr = Projeto(p)
            except (ErroProjeto, ValueError, TypeError):
                continue
            projetos.append({"id": pr.id, "titulo": pr.estado.titulo, "etapa_atual": pr.estado.etapa_atual()})
    return projetos


def _estado_dict(e: Estado) -> dict[str, Any]:
    return asdict(e)


def _gravar_texto(caminho: Path, texto: str) -> None:
    """Grava de forma atômica: nunca deixa um arquivo pela metade se o programa cair."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=caminho.parent, prefix=".tmp-", suffix=caminho.suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        os.replace(tmp, caminho)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _gravar_json(caminho: Path, dados: Any) -> None:
    _gravar_texto(caminho, json.dumps(dados, ensure_ascii=False, indent=2))
