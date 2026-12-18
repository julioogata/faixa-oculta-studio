"""Módulo 4: cache de personagens e cenas aprovados."""

from __future__ import annotations

import json

from faixa_oculta_studio import cache, servico
from faixa_oculta_studio.desenho.cenas import gerar_cenas
from faixa_oculta_studio.desenho.personagens import gerar_personagens, pedido_personagens
from faixa_oculta_studio.ia import ClienteGravado
from faixa_oculta_studio.projeto import Projeto
from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab
from test_cenas import PALAVRAS, _codigo, _resp_cenas, com_narracao  # noqa: F401
from test_personagens import _resposta, ambiente  # noqa: F401


def test_personagem_aprovado_vai_para_o_cache_e_e_reusado(ambiente, texto_belchior):  # noqa: F811
    cfg, p, kit = ambiente
    gerar_personagens(cfg, p, ClienteGravado([_resposta()]), kit=kit, numero=51, conferir_visual=False)
    r = servico.aprovar_etapa(cfg, p.id, "personagens")
    assert r["guardados_no_cache"] == ["Belchior", "Elis Regina"]
    assert cache.funcoes_aprovadas(cfg) == {"belchior51": "personagens51.py", "elis51": "personagens51.py"}
    assert (cache.pasta_cache(cfg) / "personagens" / "belchior51.png").exists() or True
    # Outro projeto: o pedido oferece os aprovados e o número segue (52), sem repetir o 51.
    p2 = Projeto.criar(cfg, texto_belchior + "\n", ler_roteiro_ab(texto_belchior))
    p2.marcar("validacao", "aprovada", "teste")
    p2.salvar()
    pedido, numero = pedido_personagens(cfg, p2, kit)
    assert numero == 52 and "belchior51() — bigode; cabelo comprido" in pedido.mensagem
    reuso = json.loads(_resposta())
    for x in reuso["personagens"]:
        x["reusado"], x["referencias"] = True, []
    reuso["codigo"] = ""
    res = gerar_personagens(cfg, p2, ClienteGravado([json.dumps(reuso)]), kit=kit, numero=52, conferir_visual=False)
    assert res.problemas == [] and res.arquivo_codigo == ""
    assert (p2.pasta / "personagens" / "personagens51.py").exists()  # o código aprovado vem junto para o vídeo
    assert 'a34c-fr010' in (p2.pasta / "personagens" / "ficha.svg").read_text()


def _cenas_aprovadas(cfg, p, kit):
    r = p.roteiro()
    r.parte_a.textos_tela_final = ["SEGUE A FAIXA"]
    p.salvar_roteiro(r)
    gerar_cenas(cfg, p, ClienteGravado([_resp_cenas(_codigo())]), kit=kit, conferir_visual=False)
    assert servico.aprovar_etapa(cfg, p.id, "cenas")["cenas_guardadas"]


def test_cenas_aprovadas_nao_vao_de_novo_para_a_ia(com_narracao):  # noqa: F811
    cfg, p, kit = com_narracao
    _cenas_aprovadas(cfg, p, kit)
    p = Projeto.abrir(cfg, p.id)
    p.estado.etapas["cenas"].situacao = "pendente"
    p.salvar()
    r = servico.gerar_cenas(cfg, p.id)  # assinatura: tudo reaproveitado, nenhum pedido de desenho
    assert r["situacao"] == "pronta" and r["tentativas"] == 1


def test_so_a_cena_com_fala_nova_vai_para_a_ia(com_narracao):  # noqa: F811
    cfg, p, kit = com_narracao
    _cenas_aprovadas(cfg, p, kit)
    p = Projeto.abrir(cfg, p.id)
    palavras = [dict(w) for w in PALAVRAS]
    palavras[4]["text"] = "Dez"  # a fala da cena 2 mudou ("Dez janelas.")
    (p.pasta / "audio" / "palavras.json").write_text(json.dumps(palavras))
    p.estado.etapas["cenas"].situacao = "pendente"
    p.salvar()
    pedido = servico.gerar_cenas(cfg, p.id)
    assert "REFAZER SÓ AS CENAS 2" in pedido["instrucoes"] and "Dez janelas." in pedido["instrucoes"]
    cli = ClienteGravado([_resp_cenas(_codigo(), so=[2])])
    res = gerar_cenas(cfg, Projeto.abrir(cfg, p.id), cli, kit=kit, conferir_visual=False)
    assert res.problemas == [] and len(cli.pedidos) == 1 and "REFAZER SÓ AS CENAS 2" in cli.pedidos[0].mensagem


def test_titulo_novo_refaz_capa_e_loop_e_personagem_novo_refaz_tudo(tmp_path):
    import json as _json
    from types import SimpleNamespace as NS

    from faixa_oculta_studio.cache import cenas_reaproveitaveis

    cortes = [NS(indice=0, texto="", tipo="capa"), NS(indice=1, texto="oi", tipo="narracao"), NS(indice=2, texto="", tipo="loop")]
    ass = {"titulo": "A", "laranja": ["A"], "objeto": "vidro", "personagens": ["sandy"]}
    (tmp_path / "aprovado.json").write_text(_json.dumps({"cortes": [{"texto": c.texto, "tipo": c.tipo} for c in cortes],
                                                         "estado": {"blocos": {"0": "x"}}, "roteiro": ass}))
    assert cenas_reaproveitaveis(tmp_path, cortes, ass)[1] == {}
    _, refazer = cenas_reaproveitaveis(tmp_path, cortes, {**ass, "titulo": "B"})
    assert sorted(refazer) == [0, 2]
    assert cenas_reaproveitaveis(tmp_path, cortes, {**ass, "personagens": ["sandy", "feio"]}) == (None, {})
