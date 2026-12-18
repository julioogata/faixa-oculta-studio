"""Desenho pela assinatura: o Studio entrega o pedido, o Claude do plano desenha e entrega pelo MCP."""

from __future__ import annotations

import asyncio
import json

import pytest

from faixa_oculta_studio import servico
from test_cenas import PALAVRAS, SINC, _codigo, _resp_cenas
from test_personagens import CODIGO_BOM, _resposta, ambiente  # noqa: F401


def test_pedido_e_entrega_de_personagens(ambiente):  # noqa: F811
    cfg, p, kit = ambiente
    assert cfg.geracao.provedor_desenho == "assinatura"
    ped = servico.gerar_personagens(cfg, p.id)
    assert ped["situacao"] == "aguardando_desenho" and "Belchior" in ped["instrucoes"]
    assert "personagens" in ped["formato_da_resposta"]["properties"]
    numero = int((p.pasta / "personagens" / "numero.txt").read_text())

    ruim = json.loads(_resposta(CODIGO_BOM.replace("def elis51", "def elis_x"), (f"belchior{numero}", f"elis{numero}")))
    ruim["codigo"] = ruim["codigo"].replace("belchior51", f"belchior{numero}")
    r1 = servico.entregar_desenho(cfg, p.id, "personagens", json.dumps(ruim))
    assert r1["situacao"] == "corrigir" and r1["tentativa"] == 1 and "Corrija" in r1["o_que_fazer"]

    bom = _resposta(CODIGO_BOM.replace("51", str(numero)), (f"belchior{numero}", f"elis{numero}"))
    r2 = servico.entregar_desenho(cfg, p.id, "personagens", bom)
    assert r2["situacao"] == "conferir_imagem" and r2["tentativa"] == 2 and r2["problemas"] == []
    assert f"personagens{numero}.py" in r2["arquivos"]


def test_resposta_invalida_explica(ambiente):  # noqa: F811
    cfg, p, kit = ambiente
    with pytest.raises(Exception, match="JSON"):
        servico.entregar_desenho(cfg, p.id, "personagens", "isso não é json")
    with pytest.raises(Exception, match="codigo"):
        servico.entregar_desenho(cfg, p.id, "personagens", json.dumps({"personagens": []}))


def test_limite_de_tentativas_manda_parar(ambiente):  # noqa: F811
    cfg, p, kit = ambiente
    cfg.geracao.max_regeracoes_por_cena = 2
    ruim = _resposta("import os\n" + CODIGO_BOM)
    servico.entregar_desenho(cfg, p.id, "personagens", ruim)
    r = servico.entregar_desenho(cfg, p.id, "personagens", ruim)
    assert "Pare e mostre os problemas ao Julio" in r["o_que_fazer"]


def test_cenas_pelo_mcp_com_imagem(ambiente, monkeypatch):  # noqa: F811
    from faixa_oculta_studio import mcp_servidor

    cfg, p, kit = ambiente
    from faixa_oculta_studio.projeto import Projeto

    servico.entregar_desenho(cfg, p.id, "personagens", _resposta())
    p = Projeto.abrir(cfg, p.id)
    p.aprovar("personagens")
    (p.pasta / "audio" / "sincronia.json").write_text(json.dumps(SINC))
    (p.pasta / "audio" / "palavras.json").write_text(json.dumps(PALAVRAS))
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    p.marcar("narracao", "aprovada", "teste")
    p.salvar()
    monkeypatch.setattr(mcp_servidor, "carregar", lambda: cfg)
    s = mcp_servidor.criar_servidor()
    ped = json.loads(asyncio.run(s.call_tool("gerar_cenas", {"projeto": p.id})).content[0].text)
    assert ped["situacao"] == "aguardando_desenho" and "Belchior sumiu." in ped["instrucoes"]
    res = asyncio.run(s.call_tool("entregar_cenas", {"projeto": p.id, "resposta": _resp_cenas(_codigo())}))
    dados = json.loads(res.content[0].text)
    assert dados["situacao"] == "conferir_imagem", dados
    if dados["imagem"]:  # só quando há navegador para fotografar
        assert res.content[1].type == "image"
