"""Etapa de personagens: IA (gravada), conferência do código, ficha e regeração. Usa um kit mínimo de mentira."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from faixa_oculta_studio.config import Config, Pastas
from faixa_oculta_studio.desenho.kit import ErroDesenho, Kit, conferir_codigo
from faixa_oculta_studio.desenho.personagens import gerar_personagens, montar_ficha_svg, FichaPersonagem
from faixa_oculta_studio.ia import CacheLocal, ClienteGravado, Pedido, estimar_custo
from faixa_oculta_studio.projeto import Projeto
from faixa_oculta_studio.roteiro.parser import ler_roteiro_ab

CARREGAR = '''
import glob as _glob, types as _types
S = []
def _face(pid, brows="sleepy", mouth="flat", lid=0.45, look=(0, 3), cheeks=False, mustache=None, closed=False, nose=True):
    return f'<g id="{pid}-eyes"></g><path data-face="{mouth}" data-nose="{nose}"/>'
desenhos = _types.SimpleNamespace(face=_face, NOSE="#E2A09A")
CSS = ".paper { background:#ECE4CF; }"
def scene(sid, d, art, html_over, js, dark=False, **kw):
    pass
def finish():
    open(os.path.join(HERE, "index.html"), "w").write("<html>" + str(len(S)) + "</html>")
    print(f"ok: {len(S)} cenas")
def add(i, sid, art, over, js, **kw):
    d = round(T[i + 1] - T[i], 2)
    scene(sid, d, art, over, js(d) if callable(js) else js, **kw)
    S.append((sid, T[i], d))
def _p(d, fill="none", sw=6):
    return f'<path d="{d}" fill="{fill}" stroke="#221d19" stroke-width="{sw}"/>'
def person(pid, x, y, s=1.0, mouth="flat", brows="sleepy", flip=False, **kw):
    return (f'<g transform="translate({x},{y}) scale({s})"><g id="{pid}">' + _p("M0,0 L0,-300") + f'<circle cy="-420" r="90" data-m="{mouth}"/>'
            + desenhos.face(pid, brows, mouth, 0.45, (0, 3), False, None, False, True) + '</g></g>')
def velho(pid, x, y, s, **kw):
    return person(pid, x, y, s, **kw)
for _arq in sorted(_glob.glob(os.path.join(HERE, "personagens*.py"))):
    exec(open(_arq).read())
'''


def _kit(tmp: Path) -> Kit:
    k = tmp / "fo" / "kit"
    (k / "pecas").mkdir(parents=True)
    (k / "carregar.py").write_text(CARREGAR, encoding="utf-8")
    (k / "CATALOGO.md").write_text("# Catálogo\n- `person(pid, x, y, s, **kw)`\n- `velho(pid, x, y, s, **kw)`\n", encoding="utf-8")
    (k / "pecas" / "personagens50.py").write_text("def velho(pid, x, y, s, **kw):\n    return person(pid, x, y, s, **kw)\n",
                                                  encoding="utf-8")
    return Kit(k)


@pytest.fixture
def ambiente(tmp_path: Path, texto_belchior: str):
    kit = _kit(tmp_path)
    cfg = Config(pastas=Pastas(faixa_oculta=tmp_path / "fo", projetos=tmp_path / "proj", kit=kit.pasta))
    p = Projeto.criar(cfg, texto_belchior, ler_roteiro_ab(texto_belchior))
    p.marcar("validacao", "aprovada", "teste")
    p.salvar()
    return cfg, p, kit


CODIGO_BOM = '''
def belchior51(pid, x, y, s, **kw):
    d = dict(mouth="flat"); d.update(kw)
    return person(pid, x, y, s, **d) + _p("M-50,-356 L50,-356", sw=12)

def elis51(pid, x, y, s, **kw):
    return person(pid, x, y, s, **kw)
'''


def _resposta(codigo: str = CODIGO_BOM, funcoes=("belchior51", "elis51")) -> str:
    return json.dumps({"personagens": [
        {"nome": "Belchior", "funcao": funcoes[0], "reusado": False, "tracos": ["bigode", "cabelo comprido"],
         "referencias": [{"traco": "bigode", "fonte": "capa do disco Alucinação, 1976"}]},
        {"nome": "Elis Regina", "funcao": funcoes[1], "reusado": False, "tracos": ["cabelo curto", "microfone"],
         "referencias": [{"traco": "cabelo curto", "fonte": "fonte a confirmar"}]}],
        "codigo": codigo, "observacoes": ""})


def test_conferir_codigo_barra_o_que_nao_e_desenho():
    assert conferir_codigo("import math\ndef f():\n    return math.pi\n") == []
    assert conferir_codigo("import os\n")
    assert conferir_codigo("open('x').read()\n")
    assert conferir_codigo("x = ().__class__\n")
    assert conferir_codigo("from subprocess import run\n")
    assert "sintaxe" in conferir_codigo("def f(:\n")[0]


def test_kit_desenha_e_isola_erros(tmp_path: Path):
    kit = _kit(tmp_path)
    saida = kit.desenhar({"a": 'velho("v1", 0, 0, 1.0, mouth="grin")', "b": "nao_existe(1)"},
                         {"personagens51.py": CODIGO_BOM})
    assert 'id="v1"' in saida["a"] and 'data-m="grin"' in saida["a"]
    assert saida["b"].startswith("ERRO: NameError")
    with pytest.raises(ErroDesenho):
        kit.desenhar({"a": "1"}, {"personagens51.py": "import os\n"})
    with pytest.raises(ErroDesenho):
        kit.desenhar({"a": "1"}, {"personagens51.py": "def f(:\n"})


def test_gera_ficha_e_deixa_pronta_para_o_julio(ambiente):
    cfg, p, kit = ambiente
    cli = ClienteGravado([_resposta()])
    r = gerar_personagens(cfg, p, cli, kit=kit, numero=51, conferir_visual=False)
    assert r.problemas == [] and r.tentativas == 1 and r.arquivo_codigo == "personagens51.py"
    pasta = p.pasta / "personagens"
    assert (pasta / "personagens51.py").read_text() == CODIGO_BOM
    ficha = (pasta / "ficha.svg").read_text()
    assert "BELCHIOR" in ficha and "ELIS REGINA" in ficha and ficha.count('<g id="fr00') == 16 and ficha.count('<g id="fr01') == 16 and ficha.count('<g id="fp1') == 6
    # Três-quartos: a 2ª fileira passa pelo tres_quartos() (rosto em faixas + nariz de perfil); a de frente, não.
    assert 'a34c-fr010' in ficha and 'a34c-fr000' not in ficha and 'a34c-fp12' in ficha and 'a34c-fp10' not in ficha
    assert "capa do disco Alucinação, 1976" in ficha and 'width="2160"' in ficha  # fonte do traço; imagem em dobro
    assert p.estado.etapas["personagens"].situacao == "pronta"  # nunca aprovada sozinha
    pedido = cli.pedidos[0]
    assert "Belchior" in pedido.mensagem and "Sufixo dos nomes novos: 51" in pedido.mensagem
    assert any("Catálogo" in f for f in pedido.fixo) and pedido.esquema is not None


def test_regera_com_a_lista_de_problemas(ambiente):
    cfg, p, kit = ambiente
    ruim = _resposta(CODIGO_BOM.replace("def elis51", "def elis_errada"))
    cli = ClienteGravado([ruim, _resposta()])
    r = gerar_personagens(cfg, p, cli, kit=kit, numero=51, conferir_visual=False)
    assert r.tentativas == 2 and r.problemas == []
    assert "elis51() não está no código" in cli.pedidos[1].mensagem


def test_para_depois_do_limite_e_deixa_o_julio_decidir(ambiente):
    cfg, p, kit = ambiente
    cfg.geracao.max_regeracoes_por_cena = 2
    ruim = _resposta("import os\n" + CODIGO_BOM)
    cli = ClienteGravado([ruim, ruim])
    r = gerar_personagens(cfg, p, cli, kit=kit, numero=51, conferir_visual=False)
    assert r.tentativas == 2 and r.problemas
    assert p.estado.etapas["personagens"].situacao == "parada"


def test_nao_sobrescreve_peca_do_kit(ambiente):
    cfg, p, kit = ambiente
    cli = ClienteGravado([_resposta(CODIGO_BOM.replace("belchior51", "velho"), ("velho", "elis51"))] * 3)
    r = gerar_personagens(cfg, p, cli, kit=kit, numero=51, conferir_visual=False)
    assert any("já existe no kit" in x["problema"] for x in r.problemas)


def test_ficha_mostra_erro_de_desenho():
    f = [FichaPersonagem("Fulano", "fulano51", False, ["óculos"])]
    svg = montar_ficha_svg(f, {"0-rosto-0-0": "ERRO: NameError: x"})
    assert "ERRO: NameError" in svg and "sem desenho" in svg


def test_personagem_novo_sem_referencia_volta_para_corrigir(ambiente):
    cfg, p, kit = ambiente
    sem = json.loads(_resposta())
    sem["personagens"][0]["referencias"] = []
    cli = ClienteGravado([json.dumps(sem), _resposta()])
    r = gerar_personagens(cfg, p, cli, kit=kit, numero=51, conferir_visual=False)
    assert r.tentativas == 2 and r.problemas == []
    assert "faltam as referências dos traços" in cli.pedidos[1].mensagem


def test_cache_local_nao_paga_duas_vezes(tmp_path: Path):
    cli = ClienteGravado(["resposta"], cache=CacheLocal(tmp_path / "cache"))
    pedido = Pedido(fixo=["regras"], mensagem="oi")
    r1 = cli.pedir(pedido)
    r2 = cli.pedir(pedido)  # sem resposta gravada sobrando: só funciona se vier do cache
    assert r1.texto == r2.texto == "resposta" and r2.do_cache_local and r2.custo_usd == 0


def test_estimativa_de_custo():
    # 30 mil caracteres fixos em cache + 2 mil variáveis, 8 mil tokens de saída, 2 pedidos
    c = estimar_custo(2000, 8000, chamadas=2, caracteres_fixos=30000)
    assert 0.3 < c < 0.5


def test_servico_devolve_resumo_para_o_mcp(ambiente):
    from faixa_oculta_studio import servico

    cfg, p, kit = ambiente
    cfg.pastas.kit = kit.pasta
    r = servico.gerar_personagens(cfg, p.id, cliente=ClienteGravado([_resposta()]), numero=51,
                                  conferir_visual=False)
    assert r["situacao"] == "pronta" and r["personagens"][0]["funcao"] == "belchior51"
    assert "ficha.svg" in r["arquivos"]


def test_ficha_de_personagem_do_kit(tmp_path: Path, monkeypatch):
    from faixa_oculta_studio.desenho import personagens as P

    kit = _kit(tmp_path)
    (kit.pecas / "personagens50.py").write_text("def velho(pid, x, y, s, **kw):  # careca, bigode branco\n"
                                                "    return person(pid, x, y, s, **kw)\n", encoding="utf-8")
    monkeypatch.setattr(P, "para_png", lambda origem, destino: destino)
    cfg = Config(pastas=Pastas(faixa_oculta=tmp_path / "fo", projetos=tmp_path / "proj", kit=kit.pasta))
    r = P.ficha_do_kit(cfg, ["velho"], tmp_path / "f")
    ficha = (tmp_path / "f" / "ficha.svg").read_text()
    assert r["erros"] == {} and "careca, bigode branco" in ficha and "três-quartos" in ficha and "a34c-fr010" in ficha
    with pytest.raises(ErroDesenho, match="O kit não tem: nao_existe"):
        P.ficha_do_kit(cfg, ["nao_existe"], tmp_path / "g")
