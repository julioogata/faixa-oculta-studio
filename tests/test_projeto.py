import json

import pytest

from faixa_oculta_studio import servico
from faixa_oculta_studio.cli import main
from faixa_oculta_studio.erros import ErroProjeto, ErroRoteiro
from faixa_oculta_studio.projeto import Projeto


def test_fluxo_belchior(config, texto_belchior):
    r = servico.enviar_roteiro(config, texto_belchior)
    pid = r["projeto"]
    assert pid.endswith("-belchior")
    p = Projeto.abrir(config, pid)
    assert (p.pasta / "roteiro-original.txt").read_text(encoding="utf-8") == texto_belchior
    assert p.estado.etapas["roteiro"].situacao == "pronta"

    with pytest.raises(ErroProjeto):  # não valida antes de aprovar o roteiro
        servico.validar_padrao(config, pid)

    servico.aprovar_etapa(config, pid, "roteiro")
    v = servico.validar_padrao(config, pid)
    assert v["situacao"] == "pronta"  # tem itens para conferir, então espera o Julio
    servico.aprovar_etapa(config, pid, "validacao")
    st = servico.status_do_projeto(config, pid)
    assert st["etapa_atual"] == "personagens"
    assert "Aprovada por Julio" in (p.pasta / "log.txt").read_text(encoding="utf-8")


def test_validacao_parada_exige_excecao(config, texto_sandy):
    pid = servico.enviar_roteiro(config, texto_sandy)["projeto"]
    servico.aprovar_etapa(config, pid, "roteiro")
    v = servico.validar_padrao(config, pid)
    assert v["situacao"] == "parada"
    with pytest.raises(ErroProjeto):
        servico.aprovar_etapa(config, pid, "validacao")
    servico.aprovar_etapa(config, pid, "validacao", ["tema_inedito", "virada_30_45"], motivo="teste")
    p = Projeto.abrir(config, pid)
    assert p.estado.etapas["validacao"].excecoes == ["tema_inedito", "virada_30_45"]


def test_mesmo_titulo_nao_sobrescreve(config, texto_belchior):
    a = servico.enviar_roteiro(config, texto_belchior)["projeto"]
    b = servico.enviar_roteiro(config, texto_belchior)["projeto"]
    assert a != b and b.endswith("-2")
    assert {x["id"] for x in servico.listar_projetos(config)} == {a, b}


def test_roteiro_vazio(config):
    with pytest.raises(ErroRoteiro):
        servico.enviar_roteiro(config, "  ")


def test_cli(config, texto_belchior, tmp_path, monkeypatch, capsys):
    cfg = config.arquivo
    cfg.parent.mkdir(parents=True)
    cfg.write_text(f'[pastas]\nfaixa_oculta = "{config.pastas.faixa_oculta}"\n', encoding="utf-8")
    monkeypatch.setenv("FOS_CONFIG", str(cfg))
    arq = tmp_path / "roteiro.txt"
    arq.write_text(texto_belchior, encoding="utf-8")
    assert main(["novo", str(arq)]) == 0
    pid = json.loads(capsys.readouterr().out)["projeto"]
    assert main(["validar", pid]) == 1  # roteiro ainda não aprovado
    assert "espera a aprovação" in capsys.readouterr().err
    assert main(["aprovar", pid, "roteiro"]) == 0
    assert main(["validar", pid]) == 0
    assert "Validação do padrão" in capsys.readouterr().out
    assert main(["status", pid]) == 0
