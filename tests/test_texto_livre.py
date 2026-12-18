"""Módulo 8: texto livre -> A/B (sem inventar fatos, esperando o OK) e revisão independente."""

from __future__ import annotations

import json

from faixa_oculta_studio import servico
from faixa_oculta_studio.ia import ClienteGravado
from faixa_oculta_studio.projeto import Projeto

LIVRE = "Quero contar a história do Belchior que sumiu e foi achado no Uruguai em 2009. Ele morreu em 2017."


def _conv(texto_belchior):
    return json.dumps({"roteiro_ab": texto_belchior, "o_que_assumi": ["título da tela"],
                       "a_confirmar": ["quantos carros ele abandonou"]})


def test_texto_livre_pela_assinatura_vira_pedido_e_depois_projeto(config, texto_belchior):
    r = servico.enviar_roteiro(config, LIVRE)
    assert r["situacao"] == "aguardando_conversao" and r["conversao"].startswith("conv-")
    assert "Não invente fatos" in r["instrucoes"] and "PARTE A" in r["instrucoes"] and LIVRE in r["instrucoes"]
    criado = servico.entregar_conversao(config, r["conversao"], _conv(texto_belchior))
    assert criado["situacao"] == "aguardando_aprovacao"  # nunca aprovado sozinho
    p = Projeto.abrir(config, criado["projeto"])
    assert p.roteiro().origem == "texto_livre" and p.estado.etapas["roteiro"].situacao != "aprovada"
    assert (p.pasta / "roteiro-original.txt").read_text() == LIVRE  # o texto do Julio fica guardado como chegou
    assert "A confirmar: quantos carros ele abandonou" in p.roteiro().pendencias
    assert "quantos carros" in (p.pasta / "conversao.md").read_text()


def test_texto_livre_pela_api_e_conversao_quebrada(config, texto_belchior):
    r = servico.enviar_roteiro(config, LIVRE, cliente=ClienteGravado([_conv(texto_belchior)]))
    assert r["situacao"] == "aguardando_aprovacao"
    ruim = servico.enviar_roteiro(config, LIVRE + " 2", cliente=ClienteGravado([json.dumps(
        {"roteiro_ab": "sem partes", "o_que_assumi": [], "a_confirmar": []})]))
    assert ruim["situacao"] == "corrigir"


def test_perfil_longo_no_pedido(config):
    r = servico.enviar_roteiro(config, LIVRE, perfil="longo")
    assert r["perfil"] == "youtube_longo" and "capítulo N — Título" in r["instrucoes"]


def test_revisao_independente_nao_muda_nada(config, texto_belchior):
    pid = servico.enviar_roteiro(config, texto_belchior)["projeto"]
    antes = (Projeto.abrir(config, pid).pasta / "roteiro.json").read_text()
    pedido = servico.revisar_roteiro(config, pid)
    assert pedido["situacao"] == "aguardando_revisao" and "NÃO escreveu" in pedido["instrucoes"]
    rev = {"veredito": "ajustar", "nota": 8.5, "resumo": "Bom gancho; um número sem fonte.",
           "pontos": [{"tipo": "fato", "trecho": "trinta mil cópias", "problema": "precisa de fonte", "sugestao": "citar"}]}
    r = servico.entregar_revisao(config, pid, json.dumps(rev))
    p = Projeto.abrir(config, pid)
    assert r["veredito"] == "ajustar" and "precisa de fonte" in (p.pasta / "revisao" / "revisao.md").read_text()
    assert (p.pasta / "roteiro.json").read_text() == antes and p.estado.etapas["roteiro"].situacao != "aprovada"
    pela_api = servico.revisar_roteiro(config, pid, cliente=ClienteGravado([json.dumps(rev)]))
    assert pela_api["situacao"] == "revisado"
