import pytest

from faixa_oculta_studio.erros import ErroRoteiro
from faixa_oculta_studio.roteiro.apresentar import roteiro_em_markdown
from faixa_oculta_studio.roteiro.modelo import Roteiro
from faixa_oculta_studio.roteiro.parser import eh_formato_ab, ler_roteiro_ab
from faixa_oculta_studio.roteiro.texto import desquebrar, estimar_tempos, frases, tem_numero_concreto


def test_belchior_partes_principais(texto_belchior):
    r = ler_roteiro_ab(texto_belchior)
    assert r.titulo == "Belchior"
    assert r.nota == 9
    assert r.ponto_fraco.startswith("Ponto fraco:")
    assert len(r.cuidados_factuais) == 6
    assert r.pendencias == []
    a = r.parte_a
    assert a.titulo_tela == "TODO MUNDO PROCURAVA. ELE TAVA NO VIDRO"
    assert a.palavras_laranja == ["VIDRO"]
    assert [p.nome for p in a.personagens] == ["Belchior", "Elis Regina"]
    assert a.personagens[0].descricao == "bigode e cabelo comprido"
    assert a.objeto_central.startswith("O vidro aparece em todas as cenas")
    assert [(c.inicio_s, c.fim_s) for c in a.cenas][:2] == [(0, 3), (3, 8)]
    assert a.cenas[0].rotulo == "thumbnail"
    assert a.cenas[4].rotulo == "gancho do meio"
    assert a.cenas[-1].rotulo == "virada e loop"
    assert a.textos_tela_final[-1] == "Segue a Faixa Oculta"
    assert a.musica_tema == "Como Nossos Pais" and a.volume_musica == 18
    b = r.parte_b
    assert b.velocidade == 1.2 and (b.alvo_min_s, b.alvo_max_s) == (45, 52)
    assert b.narracao.startswith("Todo mundo procurava Belchior.")
    assert b.narracao.endswith("ou enfrentaria de frente?")
    assert "Conferência" not in b.narracao
    assert b.legenda_seo.startswith("Você conhece a história real")
    assert b.fontes.startswith("BBC News Brasil")


def test_sandy_titulo_quebrado_e_personagens(texto_sandy):
    r = ler_roteiro_ab(texto_sandy)
    assert r.titulo == "Sandy & Junior e a secretária eletrônica"
    assert [p.nome for p in r.parte_a.personagens] == ["Sandy", "Junior", "Feio", "Noely"]
    assert r.parte_a.palavras_laranja == ["SECRETÁRIA"]
    assert r.ponto_fraco.startswith("alerta de saturação")
    assert len(r.parte_a.cenas) == 8


def test_texto_nao_ab_da_erro_claro():
    assert not eh_formato_ab("Era uma vez um cantor.")
    with pytest.raises(ErroRoteiro) as e:
        ler_roteiro_ab("Era uma vez um cantor.")
    assert "formato A/B" in str(e.value)


def test_aspas_curvas_e_texto_sem_quebras(texto_belchior):
    colado = desquebrar(texto_belchior.split("PARTE A")[0]) + "\n\nPARTE A — Gerador\n"
    colado += texto_belchior.split("PARTE A — Gerador de vídeo")[1].replace('"', "“", 1).replace('"', "”", 1)
    r = ler_roteiro_ab(colado)
    assert r.parte_a.titulo_tela == "TODO MUNDO PROCURAVA. ELE TAVA NO VIDRO"


def test_ida_e_volta_json(texto_belchior):
    r = ler_roteiro_ab(texto_belchior)
    assert Roteiro.de_json(r.para_json()) == r


def test_markdown_mostra_tudo(texto_sandy):
    md = roteiro_em_markdown(ler_roteiro_ab(texto_sandy))
    assert "A SANDY CANTOU PRA SECRETÁRIA ELETRÔNICA" in md
    assert "| 5 | 20–27s | gancho do meio |" in md


def test_frases_e_tempos():
    assert frases("Em 1976, ele vendeu. Você viu? Sim!") == ["Em 1976, ele vendeu.", "Você viu?", "Sim!"]
    t = estimar_tempos("Um dois três quatro. Cinco seis.", 2.0)
    assert (t[0].inicio_s, t[0].fim_s, t[1].fim_s) == (0, 2, 3)
    assert tem_numero_concreto("vendeu trinta mil em 1976") == ["1976", "trinta", "mil"]
