"""Módulo 8: texto livre -> roteiro A/B, e revisão independente do roteiro.

Conversão: o texto livre do Julio vira um roteiro no formato A/B do canal. Nada é inventado: o que o texto não
diz vira 'a confirmar' e aparece para o Julio. A conversão nunca é aprovada sozinha: o projeto nasce com a etapa
'roteiro' esperando o OK dele, com o que foi assumido listado ao lado.

Revisão independente: um revisor que não escreveu o roteiro (especialista em história da música brasileira e em
vídeos curtos) aponta problemas concretos, curto e objetivo. Ele não reescreve nada e não aprova nada.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from ..config import Config
from ..erros import ErroRoteiro
from ..ia import Pedido

MODELO_AB = Path(__file__).with_name("modelo-ab.txt")

REGRAS_CONVERSAO = """Você converte um TEXTO LIVRE do Julio (canal Faixa Oculta, histórias da música brasileira) para o
formato A/B do canal, igual ao modelo abaixo, sem mudar o padrão salvo.
- Use só o que o texto diz. Não invente fatos, datas, números, nomes nem falas. O que faltar para o padrão vira um
  item em 'a_confirmar' (e, no roteiro, fica marcado [A CONFIRMAR] em vez de virar fato).
- Mantenha as palavras do Julio na narração sempre que der; ajuste só o necessário para caber no formato.
- Siga a estrutura do modelo: título, resumo, Avaliação (nota e ponto fraco honestos, sem promessa de viralização),
  Cuidados factuais, PARTE A (visual, título da tela em caixa alta com a palavra laranja, personagens com traços,
  objeto central, cenas numeradas 'N. a–bs, rótulo: descrição', textos da tela final, música-tema e volume) e
  PARTE B (narração em bloco único, legenda SEO, fontes).
- Não mude, não remova e não "melhore" nenhuma regra do padrão; se o texto pedir algo contra o padrão, mantenha o
  padrão e explique em 'o_que_assumi'.
- Em 'o_que_assumi', liste cada escolha sua que não estava no texto (curto)."""

REGRAS_CONVERSAO_LONGO = """PERFIL YOUTUBE LONGO: escreva 'Perfil: YouTube longo' no cabeçalho; 3 a 5 minutos de narração;
vídeo 16:9; na PARTE A, a cena que abre cada capítulo leva o rótulo 'capítulo N — Título' (mínimo 3 capítulos, o
primeiro no 0s); dentro de cada capítulo, cenas com rótulos gancho, conflito e virada; sem loop: a última cena é a
tela de próximo vídeo; fundo sempre o papel pautado bege."""

ESQUEMA_CONVERSAO: dict[str, Any] = {
    "type": "object",
    "properties": {
        "roteiro_ab": {"type": "string"},
        "o_que_assumi": {"type": "array", "items": {"type": "string"}},
        "a_confirmar": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["roteiro_ab", "o_que_assumi", "a_confirmar"],
    "additionalProperties": False,
}

REGRAS_REVISAO = """Você é o REVISOR INDEPENDENTE do canal Faixa Oculta: especialista em história da música brasileira e em
vídeos curtos. Você NÃO escreveu este roteiro e não conhece a conversa em que ele foi feito; leia como alguém de fora.
- Aponte só problemas concretos, cada um com o trecho, o problema e uma sugestão curta. Seja curto e objetivo.
- Fatos: confira datas, números, nomes e atribuições contra os 'Cuidados factuais' e contra o que você sabe; o que
  precisar de fonte, marque tipo 'fato'. Nunca afirme como certo o que não é.
- Padrão: confira o checklist do canal (abaixo); só aponte o que estiver fora.
- Não reescreva o roteiro, não aprove nada e não mude regra do padrão: quem decide é o Julio.
- Nota de 0 a 10, calibrada, sem promessa de viralização. Veredito: aprovar, ajustar ou bloquear (bloquear só para
  erro de fato grave ou quebra do padrão)."""

ESQUEMA_REVISAO: dict[str, Any] = {
    "type": "object",
    "properties": {
        "veredito": {"type": "string", "enum": ["aprovar", "ajustar", "bloquear"]},
        "nota": {"type": "number"},
        "resumo": {"type": "string"},
        "pontos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["fato", "padrao", "gancho", "clareza"]},
                    "trecho": {"type": "string"},
                    "problema": {"type": "string"},
                    "sugestao": {"type": "string"},
                },
                "required": ["tipo", "trecho", "problema", "sugestao"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["veredito", "nota", "resumo", "pontos"],
    "additionalProperties": False,
}


def _checklist_em_texto(perfil: str) -> str:
    from ..validacao.checklist import _ITENS

    return "CHECKLIST DO PADRÃO (não mude):\n" + "\n".join(f"- {regra}" for _, _, regra, _, perfis in _ITENS if perfil in perfis)


def pedido_conversao(texto_livre: str, perfil: str = "reels", pistas: str = "") -> Pedido:
    regras = REGRAS_CONVERSAO + ("\n\n" + REGRAS_CONVERSAO_LONGO if perfil == "youtube_longo" else "")
    fixo = [regras, _checklist_em_texto(perfil), "MODELO (roteiro A/B aprovado do canal):\n\n" + MODELO_AB.read_text(encoding="utf-8")]
    fixo += [pistas] if pistas else []
    return Pedido(fixo=fixo, mensagem="TEXTO LIVRE DO JULIO:\n\n" + texto_livre.strip(), esquema=ESQUEMA_CONVERSAO,
                  esforco="high", max_tokens=32000)


def pasta_conversoes(config: Config) -> Path:
    p = Path(config.pastas.projetos) / "_conversoes"
    p.mkdir(parents=True, exist_ok=True)
    return p


def guardar_texto_livre(config: Config, texto: str, perfil: str) -> str:
    """Guarda o texto original até a conversão voltar; devolve o id da conversão."""
    ident = "conv-" + hashlib.sha256(texto.encode("utf-8")).hexdigest()[:10]
    (pasta_conversoes(config) / f"{ident}.json").write_text(json.dumps({"texto": texto, "perfil": perfil}, ensure_ascii=False),
                                                           encoding="utf-8")
    return ident


def ler_texto_livre(config: Config, ident: str) -> tuple[str, str]:
    arq = pasta_conversoes(config) / f"{ident}.json"
    if not arq.exists():
        raise ErroRoteiro(f"Não achei a conversão {ident}.", "Mande o texto livre de novo (enviar_roteiro).")
    d = json.loads(arq.read_text(encoding="utf-8"))
    return d["texto"], d.get("perfil", "reels")


def conversao_em_markdown(dados: dict[str, Any]) -> str:
    linhas = ["# Conversão do texto livre", "", "Confira antes de aprovar: nada aqui foi aprovado sozinho.", "",
              "## O que foi assumido (não estava no seu texto)", ""]
    linhas += [f"- {x}" for x in dados.get("o_que_assumi", [])] or ["- nada"]
    linhas += ["", "## A confirmar (não entrou como fato)", ""]
    linhas += [f"- {x}" for x in dados.get("a_confirmar", [])] or ["- nada"]
    linhas += ["", "## Roteiro A/B gerado", "", "```", dados["roteiro_ab"].strip(), "```", ""]
    return "\n".join(linhas)


def pedido_revisao(roteiro_texto: str, perfil: str) -> Pedido:
    return Pedido(fixo=[REGRAS_REVISAO, _checklist_em_texto(perfil)],
                  mensagem="ROTEIRO PARA REVISAR:\n\n" + roteiro_texto.strip(), esquema=ESQUEMA_REVISAO,
                  esforco="high", max_tokens=16000)


def revisao_em_markdown(titulo: str, d: dict[str, Any]) -> str:
    linhas = [f"# Revisão independente: {titulo}", "",
              f"**Veredito:** {d['veredito']} · **Nota:** {d['nota']:g}/10", "", d["resumo"].strip(), ""]
    if d["pontos"]:
        linhas += ["| Tipo | Trecho | Problema | Sugestão |", "|---|---|---|---|"]
        linhas += [f"| {p['tipo']} | {p['trecho'][:80]} | {p['problema']} | {p['sugestao']} |".replace("\n", " ")
                   for p in d["pontos"]]
    else:
        linhas.append("Nenhum ponto a corrigir.")
    linhas += ["", "_O revisor não muda o roteiro nem aprova etapa: quem decide é o Julio._", ""]
    return "\n".join(linhas)
