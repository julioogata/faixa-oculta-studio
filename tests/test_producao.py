"""Vida nas cenas, controle de qualidade, render reaproveitado, som refeito, aberturas, desempenho e produção em sequência."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from faixa_oculta_studio import desempenho as D
from faixa_oculta_studio import servico
from faixa_oculta_studio.erros import ErroStudio
from faixa_oculta_studio.montagem.qualidade import conferir_video
from faixa_oculta_studio.montagem.vida import aplicar_vida
from faixa_oculta_studio.projeto import Projeto
from faixa_oculta_studio.roteiro.aberturas import medir_opcao
from test_montar import _render_falso, _tom, pronto_para_video, pytestmark  # noqa: F401
from test_personagens import _resposta, ambiente  # noqa: F401


def _clip(sid, ini, d, tipo="graphics"):
    return (f'<div id="{sid}" class="clip" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
            f'data-start="{ini}" data-duration="{d}" data-track-index="1" data-track-kind="{tipo}"></div>')


def test_vida_so_nas_cenas_de_narracao_e_uma_vez(tmp_path):
    (tmp_path / "compositions").mkdir()
    for s in ("capa", "a", "b", "legendas", "loop"):
        (tmp_path / "compositions" / f"{s}.html").write_text("<svg class='art'></svg><script>tl</script><p>fim</p>")
    (tmp_path / "index.html").write_text(_clip("capa", 0, 2) + _clip("a", 2, 1.5) + _clip("b", 3.5, 2) + _clip("loop", 5.5, 2)
                                         + _clip("legendas", 0, 7.5, "captions"))
    cortes = [dict(inicio_s=t, tipo=k) for t, k in ((0, "capa"), (2, "narracao"), (3.5, "narracao"), (5.5, "loop"))]
    assert aplicar_vida(tmp_path, cortes) == 2 and aplicar_vida(tmp_path, cortes) == 0
    ler = lambda s: (tmp_path / "compositions" / f"{s}.html").read_text()  # noqa: E731
    assert "fos-vida" in ler("a") and "fos-vida" in ler("b") and ler("a").endswith("<p>fim</p>")
    assert '"de": 1, "para": 1.045' in ler("a") and '"de": 1.045, "para": 1' in ler("b")  # aproxima, depois afasta
    assert all("fos-vida" not in ler(s) for s in ("capa", "loop", "legendas"))


def test_qualidade_acha_cena_parada_preto_e_loop_que_pula(tmp_path):
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=2", "-f", "lavfi", "-i",
                    "color=c=beige:s=270x480:r=30:d=2", "-f", "lavfi", "-i", "color=c=black:s=270x480:r=30:d=1", "-f", "lavfi", "-i",
                    "sine=frequency=300:duration=5", "-filter_complex", "[0][1][2]concat=n=3:v=1:a=0[v]", "-map", "[v]", "-map", "3:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(v)], check=True)
    cortes = [dict(indice=i, inicio_s=a, fim_s=b, tipo=t, texto=t) for i, (a, b, t) in
              enumerate(((0, 2, "capa"), (2, 4, "narracao"), (4, 5, "loop")))]
    q = conferir_video(v, cortes, tmp_path / "q", 5.0, (1080, 1920))
    ruins = {p["item"]: p for p in q["pontos"] if p["situacao"] != "OK"}
    assert "cena 1" in ruins["movimento"]["detalhe"] and ruins["quadro preto"]["situacao"] == "PROBLEMA"
    assert {"tamanho", "loop", "estéreo"} <= set(ruins) and "duração" not in ruins
    assert len(list((tmp_path / "q" / "movimento").glob("q*.jpg"))) == 9
    assert Path(q["folha"]).exists() and "Folha" not in q["folha"]


@pytest.fixture
def montado(pronto_para_video):  # noqa: F811
    cfg, p = pronto_para_video
    _tom(p.pasta / "musica.mp3", 20, 440)
    chamadas = []

    def render(pasta, saida, formato, permitir_baixar=False):
        chamadas.append(saida.name)
        return _render_falso(pasta, saida, formato, permitir_baixar)

    return cfg, p, render, chamadas, servico.montar_video(cfg, p.id, render=render)


def test_render_reaproveitado_ate_algo_mudar(montado):
    cfg, p, render, chamadas, r = montado
    assert len(chamadas) == 1 and abs(r["lufs"] + 14) < 1 and r["qualidade"]["OK"] >= 4 and r["folha_movimento"]
    servico.montar_video(cfg, p.id, render=render)
    assert len(chamadas) == 1
    _tom(p.pasta / "audio" / "narracao.wav", 6, 260)  # narração nova: renderiza de novo
    servico.montar_video(cfg, p.id, render=render)
    assert len(chamadas) == 2
    Path(r["arquivos"]["so_narracao"]).write_bytes(b"estragado")
    servico.montar_video(cfg, p.id, render=render)
    assert len(chamadas) == 3


def test_refazer_som_nao_renderiza_e_pede_ok_de_novo(montado):
    cfg, p, _, chamadas, r = montado
    servico.aprovar_etapa(cfg, p.id, "video")
    antes = Path(r["arquivos"]["so_narracao"]).read_bytes()
    _tom(p.pasta / "outra.mp3", 20, 700)
    r2 = servico.refazer_som(cfg, p.id, str(p.pasta / "outra.mp3"))
    assert len(chamadas) == 1 and r2["arquivos"]["final"] == r["arquivos"]["final"] and r2["situacao"] == "pronta"
    assert Path(r["arquivos"]["so_narracao"]).read_bytes() == antes


def test_refazer_som_sem_video_explica(pronto_para_video):  # noqa: F811
    cfg, p = pronto_para_video
    with pytest.raises(ErroStudio, match="ainda não tem vídeo"):
        servico.refazer_som(cfg, p.id)


def test_som_em_video_antigo_nao_mexe_no_original(montado, tmp_path):
    cfg, p, _, _, r = montado
    velho = tmp_path / "antigo-so-narracao.mp4"
    velho.write_bytes(Path(r["arquivos"]["so_narracao"]).read_bytes())
    s = servico.sonorizar_arquivo(cfg, str(velho), str(p.pasta / "musica.mp3"))
    assert s["arquivos"]["video"].endswith("antigo-som-novo.mp4") and abs(s["lufs"] + 14) < 1
    with pytest.raises(ErroStudio, match="Já existe"):
        servico.sonorizar_arquivo(cfg, str(velho), str(p.pasta / "musica.mp3"))


def test_previa_nao_muda_a_etapa(pronto_para_video):  # noqa: F811
    cfg, p = pronto_para_video

    def falso(pasta, saida, a, b):
        saida.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=270x480:r=30:d=3", str(saida)], check=True)
        return saida

    r = servico.previa_video(cfg, p.id, 1, 4, render=falso)
    assert r["situacao"] == "previa" and Path(r["folha"]).exists()
    assert Projeto.abrir(cfg, p.id).estado.etapas["video"].situacao == "pendente"
    with pytest.raises(ErroStudio, match="fim da prévia"):
        servico.previa_video(cfg, p.id, 5, 4, render=falso)


OPCAO = {"angulo": "paradoxo", "frase": "Belchior sumiu por dez anos", "titulo_tela": "ELE SUMIU", "palavras_laranja": ["SUMIU"],
         "por_que": "direto", "risco": "já conhecido"}


def test_aberturas_medir_e_escolher(ambiente):  # noqa: F811
    cfg, p, _ = ambiente
    assert medir_opcao(OPCAO, 2.9) == []
    ruim = {**OPCAO, "frase": "Uma frase comprida demais que demora muito para chegar no ponto da história toda", "titulo_tela": "Ele sumiu"}
    assert len(medir_opcao(ruim, 2.9)) == 3
    assert servico.opcoes_de_abertura(cfg, p.id)["situacao"] == "aguardando_aberturas"
    segunda = p.roteiro().parte_b.narracao.split(". ", 1)[1][:40]
    r = servico.entregar_aberturas(cfg, p.id, {"opcoes": [OPCAO, ruim]})
    assert [bool(o["problemas"]) for o in r["opcoes"]] == [False, True] and "Opção 2" in (p.pasta / "aberturas" / "aberturas.md").read_text()
    servico.escolher_abertura(cfg, p.id, 1)
    q = Projeto.abrir(cfg, p.id)
    novo = q.roteiro()
    assert novo.parte_b.narracao.startswith("Belchior sumiu por dez anos. ") and segunda in novo.parte_b.narracao
    assert novo.parte_a.titulo_tela == "ELE SUMIU"
    assert q.estado.etapas["roteiro"].situacao == "pronta" and q.estado.etapas["validacao"].situacao == "pendente"
    with pytest.raises(ErroStudio, match="incompleta"):
        servico.entregar_aberturas(cfg, p.id, {"opcoes": [{"frase": "x"}]})


def test_abertura_nao_troca_depois_da_narracao(pronto_para_video):  # noqa: F811
    cfg, p = pronto_para_video
    servico.entregar_aberturas(cfg, p.id, {"opcoes": [OPCAO]})
    with pytest.raises(ErroStudio, match="já foram feitas"):
        servico.escolher_abertura(cfg, p.id, 1)


@pytest.mark.parametrize("texto,valor", [("1.234", 1234), ("12,5%", 12.5), ("1,53 mi", 1.53e6), ("2 mil", 2000), ("3.4K", 3400),
                                         ("0:32", 32), ("1.234,5", 1234.5), ("47.125%", 47.125), ("", None), ("-", None)])
def test_le_numeros_como_vem_das_plataformas(texto, valor):
    assert D.numero(texto) == (pytest.approx(valor) if valor is not None else None)


def test_desempenho_compara_metades_e_avisa_amostra(config, tmp_path):
    arq = tmp_path / "n.csv"
    linhas = [f"#{40 + i};TikTok;{70 - 5 * i},5%;{45 + 3 * i}" for i in range(8)]
    arq.write_text("Vídeo;Plataforma;Retenção média;Duração\n" + "\n".join(linhas), encoding="utf-8")
    r = servico.desempenho(config, str(arq))
    assert r["importados"] == 8 and any("duração" in p for p in r["pistas"])
    md = Path(r["arquivos"]["aprendizados.md"]).read_text()
    assert "não prova causa" in md and "mediana 49.5 nos que foram melhor, 61.5" in md
    assert "PISTAS" in servico.enviar_roteiro(config, "Belchior sumiu e ninguém sabe por quê.")["instrucoes"]
    assert servico.desempenho(config, str(arq))["videos"] == 8  # importar de novo não duplica


def test_desempenho_com_poucos_videos_nao_conclui(config, tmp_path):
    arq = tmp_path / "n.csv"
    arq.write_text("titulo,views\nA,10\nB,20\n")
    r = servico.desempenho(config, str(arq))
    assert r["pistas"] == [] and "ainda não comparo" in Path(r["arquivos"]["aprendizados.md"]).read_text()
    arq.write_text("coisa,outra\n1,2\n")
    with pytest.raises(ErroStudio, match="precisa de uma coluna"):
        servico.desempenho(config, str(arq))


def test_produzir_para_onde_precisa_do_julio(config, texto_belchior):
    pid = servico.enviar_roteiro(config, texto_belchior)["projeto"]
    r = servico.produzir(config, pid)
    assert r["situacao"] == "parou" and r["etapa"] == "roteiro" and r["feito"] == []
    servico.aprovar_etapa(config, pid, "roteiro")
    r = servico.produzir(config, pid)
    assert r["feito"] == ["validacao"] and r["etapa"] == "validacao"
    assert Projeto.abrir(config, pid).estado.etapas["validacao"].situacao != "aprovada"  # nunca aprova sozinho
    servico.aprovar_etapa(config, pid, "validacao")
    assert "gravação" in servico.produzir(config, pid)["motivo"]


def test_produzir_vai_ate_o_video_e_o_pacote(pronto_para_video):  # noqa: F811
    cfg, p = pronto_para_video
    p.aprovar("roteiro")
    arq = p.pasta / "audio" / "sincronia.json"  # a sincronia de verdade traz este campo
    arq.write_text(json.dumps({**json.loads(arq.read_text()), "maior_trecho_sem_mudanca_s": 1.5}))
    r = servico.produzir(cfg, p.id, render=_render_falso)
    assert r["etapa"] == "video" and r["feito"] == ["video"]
    servico.aprovar_etapa(cfg, p.id, "video")
    r = servico.produzir(cfg, p.id)
    assert r["situacao"] == "pronto" and r["feito"] == ["pacote"]
