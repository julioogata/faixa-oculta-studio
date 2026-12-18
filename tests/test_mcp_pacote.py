import asyncio
import json

import pytest

from faixa_oculta_studio import servico
from faixa_oculta_studio.pacote import gerar_pacote
from faixa_oculta_studio.projeto import Projeto

mcp = pytest.importorskip("mcp")


def _chamar(servidor, nome, args):
    r = asyncio.run(servidor.call_tool(nome, args))
    return json.loads(r.content[0].text)


def test_ferramentas_do_pacote(config, texto_belchior, monkeypatch, tmp_path):
    from faixa_oculta_studio import mcp_servidor

    monkeypatch.setattr(mcp_servidor, "carregar", lambda: config)
    s = mcp_servidor.criar_servidor()
    nomes = {t.name for t in asyncio.run(s.list_tools())}
    assert {"enviar_roteiro", "validar_padrao", "gerar_personagens", "gerar_cenas", "montar_video",
            "status_do_projeto", "listar_projetos", "aprovar_etapa"} <= nomes

    r = _chamar(s, "enviar_roteiro", {"texto": texto_belchior})
    pid = r["projeto"]
    erro = _chamar(s, "validar_padrao", {"projeto": pid})
    assert erro["situacao"] == "erro" and "aprov" in erro["o_que_fazer"]
    _chamar(s, "aprovar_etapa", {"projeto": pid, "etapa": "roteiro"})
    assert _chamar(s, "validar_padrao", {"projeto": pid})["situacao"] == "pronta"
    st = _chamar(s, "status_do_projeto", {"projeto": pid})
    assert st["etapas"]["roteiro"]["situacao"] == "aprovada"
    assert "chave" not in json.dumps(st).lower()
    assert _chamar(s, "montar_video", {"projeto": pid})["situacao"] == "indisponivel"


def test_pacote(config, texto_belchior):
    pid = servico.enviar_roteiro(config, texto_belchior)["projeto"]
    p = Projeto.abrir(config, pid)
    arqs = gerar_pacote(p)
    leg = open(arqs["pacote/legenda.txt"], encoding="utf-8").read()
    assert leg.startswith("Você conhece a história real") and "#" not in leg
    assert "Como Nossos Pais" in open(arqs["pacote/conferencia.md"], encoding="utf-8").read()
