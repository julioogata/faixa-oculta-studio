from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab
from faixa_oculta_studio.validacao.checklist import Status, ids_dos_itens, validar


def _status(v):
    return {r.id: r.status for r in v.resultados}


def test_belchior_passa(config, texto_belchior):
    v = validar(ler_roteiro_ab(texto_belchior), config)
    assert not v.bloqueia, v.relatorio()
    assert len(v.resultados) == len(ids_dos_itens("reels"))
    s = _status(v)
    assert s["payoff_3s"] is Status.OK
    assert s["virada_30_45"] is Status.OK
    assert s["legenda_seo"] is Status.OK


def test_sandy_para_no_tema_repetido_e_na_virada(config, texto_sandy):
    v = validar(ler_roteiro_ab(texto_sandy), config)
    assert v.bloqueia
    assert {r.id for r in v.falhas} == {"tema_inedito", "virada_30_45"}
    assert "PAREI" in v.relatorio()


def test_regras_que_quebram(config, texto_belchior):
    r = ler_roteiro_ab(texto_belchior)
    r.parte_b.narracao += " Segue a Faixa Oculta."
    r.parte_b.legenda_seo += " #mpb"
    r.parte_a.titulo_tela = "Todo mundo procurava"
    s = _status(validar(r, config))
    assert s["seguir_fora_narracao"] is Status.FALHOU
    assert s["legenda_seo"] is Status.FALHOU
    assert s["titulo_tela"] is Status.FALHOU
    assert s["pergunta_final"] is Status.FALHOU  # a narração não termina mais em pergunta


def test_pergunta_abstrata_falha(config, texto_belchior):
    r = ler_roteiro_ab(texto_belchior)
    r.parte_b.narracao = r.parte_b.narracao.replace(
        "Você já teve vontade de sumir de tudo, ou enfrentaria de frente?", "O que é a fama?"
    )
    assert _status(validar(r, config))["pergunta_final"] is Status.FALHOU


def test_volume_diferente_usa_o_do_julio(config, texto_belchior):
    r = ler_roteiro_ab(texto_belchior)
    r.parte_a.volume_musica = 15
    res = {x.id: x for x in validar(r, config).resultados}["musica"]
    assert res.status is Status.OK and "volume 15" in res.detalhe


def test_sem_historico_pede_conferencia(config, texto_belchior):
    v = validar(ler_roteiro_ab(texto_belchior), config, historico="", videos_existentes=[])
    assert _status(v)["tema_inedito"] is Status.CONFERIR
