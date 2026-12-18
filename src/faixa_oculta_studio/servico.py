"""As ações do Studio, usadas igualmente pelo terminal (cli.py) e pelo servidor MCP.

Cada ação devolve um dicionário com o estado claro e os caminhos dos arquivos gerados.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import Config
from .erros import ErroRoteiro
from .projeto import Projeto, listar
from .roteiro.parser import eh_formato_ab, ler_roteiro_ab
from .validacao.checklist import validar


def enviar_roteiro(config: Config, texto: str) -> dict[str, Any]:
    """Cria um projeto a partir do roteiro e mostra a conversão para aprovação."""
    if not texto.strip():
        raise ErroRoteiro("O roteiro está vazio.", "Mande o texto do roteiro.")
    if not eh_formato_ab(texto):
        raise ErroRoteiro(
            "Este roteiro não está no formato A/B.",
            "A conversão de texto livre chega com o módulo de IA; por enquanto mande no formato A/B.",
        )
    roteiro = ler_roteiro_ab(texto)
    p = Projeto.criar(config, texto, roteiro)
    return {
        "projeto": p.id,
        "situacao": "aguardando_aprovacao",
        "proximo_passo": f"Conferir roteiro.md e aprovar a etapa 'roteiro' do projeto {p.id}.",
        "pendencias": roteiro.pendencias,
        "arquivos": {"roteiro": str(p.pasta / "roteiro.md"), "pasta": str(p.pasta)},
    }


def validar_padrao(config: Config, projeto_id: str) -> dict[str, Any]:
    """Confere o checklist item a item. Se algo falhar, para e mostra o quê."""
    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar("validacao")
    v = validar(p.roteiro(), config)
    (p.pasta / "validacao.md").write_text(v.relatorio(p.estado.titulo), encoding="utf-8")
    (p.pasta / "validacao.json").write_text(json.dumps(v.para_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    arquivos = ["validacao.md", "validacao.json"]
    if v.bloqueia:
        nomes = ", ".join(r.id for r in v.falhas)
        p.marcar("validacao", "parada", f"Parei: {len(v.falhas)} item(ns) falharam ({nomes}). Você decide.", arquivos)
        situacao = "parada"
    else:
        extra = f" {len(v.a_conferir)} para conferir." if v.a_conferir else ""
        p.marcar("validacao", "pronta", "Nenhum item falhou." + extra, arquivos)
        situacao = "pronta"
        if not v.a_conferir:
            p.aprovar("validacao", por="Studio (tudo OK)")
            situacao = "aprovada"
    return {
        "projeto": p.id,
        "situacao": situacao,
        "falhas": [{"id": r.id, "regra": r.regra, "detalhe": r.detalhe} for r in v.falhas],
        "conferir": [{"id": r.id, "regra": r.regra, "detalhe": r.detalhe} for r in v.a_conferir],
        "arquivos": {"validacao": str(p.pasta / "validacao.md")},
    }


def aprovar_etapa(config: Config, projeto_id: str, etapa: str, excecoes: list[str] | None = None,
                  motivo: str = "", por: str = "Julio") -> dict[str, Any]:
    p = Projeto.abrir(config, projeto_id)
    if etapa == "tudo":
        p.estado.aprovar_tudo = True
        p.salvar()
        p.log.info("projeto", f"{por} ligou 'aprovar tudo' neste projeto.")
        return {"projeto": p.id, "situacao": "aprovar_tudo_ligado", "etapa_atual": p.estado.etapa_atual()}
    p.aprovar(etapa, por=por, excecoes=excecoes, motivo=motivo)
    return {"projeto": p.id, "situacao": "aprovada", "etapa": etapa, "etapa_atual": p.estado.etapa_atual()}


def status_do_projeto(config: Config, projeto_id: str) -> dict[str, Any]:
    return Projeto.abrir(config, projeto_id).status()


def listar_projetos(config: Config) -> list[dict[str, Any]]:
    return listar(config)


def ler_arquivo_roteiro(caminho: str) -> str:
    arq = Path(caminho).expanduser()
    if not arq.exists():
        raise ErroRoteiro(f"Não achei o arquivo {arq}.", "Confira o caminho do roteiro.")
    return arq.read_text(encoding="utf-8")
