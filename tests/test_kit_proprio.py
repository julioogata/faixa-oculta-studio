"""Kit próprio do Studio, voz-guia e o exemplo do Belchior."""

import importlib.util
import math
import struct
import wave
from pathlib import Path

import pytest

from faixa_oculta_studio import servico
from faixa_oculta_studio.config import KIT_PROPRIO, Config, Padrao, Pastas
from faixa_oculta_studio.desenho.kit import Kit
from faixa_oculta_studio.erros import ErroStudio
from faixa_oculta_studio.narracao.alinhar import Palavra
from faixa_oculta_studio.narracao.sincronia import sincronizar
from faixa_oculta_studio.narracao.voz_guia import repartir
from faixa_oculta_studio.projeto import Projeto

RAIZ = Path(__file__).parent.parent
FONTE = "fonte a confirmar"


def _wav(caminho: Path, segundos: float) -> Path:
    with wave.open(str(caminho), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", int(6000 * math.sin(k / 9))) for k in range(int(segundos * 16000))))
    return caminho


def _falar(texto, pasta, ritmo):  # imita a voz-guia: 0,36 s por palavra, com pausa no fim da frase
    ps, t = [], 0.05
    for w in texto.split():
        ps.append({"text": w, "start": round(t, 2), "end": round(t + .34, 2)})
        t += .36 + (.16 if w[-1] in ".?!" else 0)
    return _wav(pasta / "voz-guia.wav", t), ps


@pytest.fixture
def cfg(tmp_path):
    return Config(pastas=Pastas(faixa_oculta=tmp_path, projetos=tmp_path / "p", kit="studio"), padrao=Padrao(batida_min_s=1.5, batida_max_s=2.8),
                  arquivo=tmp_path / "config.toml")


@pytest.fixture
def ate_narracao(cfg):
    pid = servico.enviar_roteiro(cfg, (RAIZ / "tests/dados/belchior-pdf.txt").read_text(encoding="utf-8"))["projeto"]
    servico.aprovar_etapa(cfg, pid, "roteiro")
    v = servico.validar_padrao(cfg, pid)
    servico.aprovar_etapa(cfg, pid, "validacao", [f["id"] for f in v["falhas"]], "teste")
    return pid


def test_kit_studio_so_quando_pedido(cfg, tmp_path):
    assert cfg.pastas.kit == KIT_PROPRIO
    assert Pastas(faixa_oculta=tmp_path).kit == tmp_path / "kit"


def test_todas_as_pecas_do_catalogo_existem_e_desenham():
    import re

    kit = Kit(KIT_PROPRIO)
    fonte = "\n".join(p.read_text(encoding="utf-8") for p in (KIT_PROPRIO / "pecas").glob("*.py"))
    citadas = set(re.findall(r"`(\w+)\(", kit.catalogo()))
    faltando = {n for n in citadas if not re.search(rf"(def {n}\(|^{n} = )", fonte, re.M)} - {"add"}
    assert not faltando
    svgs = kit.desenhar({"g": 'moca1("a", 0, 0, 1, mouth="o", closed=True)', "o": 'carro("c", 0, 0) + disco("d", 0, 0, 90, "A", "B") + mapa("m", 0, 0, 9, True)'})
    assert 'id="a-head"' in svgs["g"] and 'id="a-eyes"' in svgs["g"] and "NaN" not in svgs["o"]


def test_repartir_casa_virgula_com_a_pausa():
    ps = repartir("Em 1976, foi hino", 10.0, 2.0, [(0.3, 0.35), (0.9, 1.2)])
    assert [p["text"] for p in ps] == ["Em", "1976,", "foi", "hino"]
    assert ps[1]["end"] == 10.9 and ps[2]["start"] == 11.2 and ps[-1]["end"] == 12.0


def test_batida_nao_deixa_cena_relampago():
    ps = [Palavra(w, k * .5, k * .5 + .45) for k, w in enumerate("uma frase longa que segue até o fim, sim.".split())]
    s = sincronizar(ps, 4.0, 1.5, 2.8, 5.0)
    assert all(s.cenas[0].fim_s - b >= .6 for b in s.cenas[0].batidas_s)


def test_voz_guia_nunca_e_aprovada_sozinha_nem_troca_a_gravacao(cfg, ate_narracao):
    r = servico.narracao_guia(cfg, ate_narracao, falar=_falar)
    e = Projeto.abrir(cfg, ate_narracao).estado.etapas["narracao"]
    assert r["voz_guia"] and e.situacao != "aprovada"
    pasta = Projeto.abrir(cfg, ate_narracao).pasta / "audio"
    (pasta / "origem.json").unlink()  # projeto antigo, sem o registro de onde veio a voz
    (pasta / "voz-guia.wav").unlink()  # como se a narração fosse a gravação do Julio
    with pytest.raises(ErroStudio, match="já tem uma narração sua"):
        servico.narracao_guia(cfg, ate_narracao, falar=_falar)


def test_exemplo_belchior_passa_pelas_conferencias_do_studio(cfg, ate_narracao):
    servico.narracao_guia(cfg, ate_narracao, falar=_falar)
    servico.aprovar_etapa(cfg, ate_narracao, "narracao")
    p = Projeto.abrir(cfg, ate_narracao)
    (p.pasta / "personagens").mkdir(exist_ok=True)
    (p.pasta / "personagens" / "numero.txt").write_text("51")
    quem = [("Belchior", "belchior51", False), ("Elis Regina", "elis51", False), ("Repórter", "reporter1", True), ("Fã", "moca1", True), ("Fã 2", "rapaz1", True)]
    r = servico.entregar_desenho(cfg, ate_narracao, "personagens", {
        "personagens": [{"nome": n, "funcao": f, "reusado": u, "tracos": ["rosto"], "referencias": [{"traco": "rosto", "fonte": FONTE}]} for n, f, u in quem],
        "codigo": (RAIZ / "tests/dados/personagens-belchior.py").read_text(encoding="utf-8"), "observacoes": ""})
    assert not r["problemas"]
    # rascunho pelos moldes: passa e deixa a folha para olhar
    servico.aprovar_etapa(cfg, ate_narracao, "personagens")
    r = servico.gerar_cenas(cfg, ate_narracao, moldes=True)
    assert not r["problemas"] and (p.pasta / "cenas" / "folha.png").stat().st_size > 10_000
    # as cenas do exemplo, rodadas uma a uma no kit: nenhuma quebra e todas têm movimento
    spec = importlib.util.spec_from_file_location("cenas_belchior", RAIZ / "exemplos/belchior/cenas.py")
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    n = len(ex.CENAS)
    build = "\n".join(["DUR = %d.0" % (2 * n), "AUDIO = DUR", f"T = [2.0 * k for k in range({n + 1})]", ex.COMUM] + [c for *_, c in ex.CENAS])
    d = cfg.pastas.projetos / "roda"
    d.mkdir(parents=True)
    ns = {"HERE": str(d)}
    (d.parent / "kit").symlink_to(KIT_PROPRIO, target_is_directory=True)
    (d / "personagens51.py").write_text((RAIZ / "tests/dados/personagens-belchior.py").read_text(encoding="utf-8"), encoding="utf-8")
    from faixa_oculta_studio.desenho.kit import pecas_studio

    for nome, cod in pecas_studio().items():
        (d / nome).write_text(cod, encoding="utf-8")
    (d / "compositions").mkdir()
    exec(compile((KIT_PROPRIO / "carregar.py").read_text(encoding="utf-8"), "carregar.py", "exec"), ns)
    exec(compile(build, "build.py", "exec"), ns)
    assert len(ns["S"]) == n
    for f in (d / "compositions").glob("*.html"):
        t = f.read_text(encoding="utf-8")
        assert "tl." in t and "NaN" not in t


def test_sem_tela_final_o_ultimo_corte_falado_fecha_o_loop():
    from faixa_oculta_studio.desenho.cenas import montar_cortes

    sinc = {"cenas": [{"inicio_s": 0.0, "batidas_s": [2.0]}, {"inicio_s": 4.0}], "audio_s": 6.0, "total_s": 6.0}
    ps = [{"text": w, "start": t, "end": t + .4} for w, t in (("um", 0), ("dois", 2), ("três", 4))]
    cortes = montar_cortes(sinc, ps, ["Segue a Faixa Oculta"])
    assert [(c.tipo, c.texto) for c in cortes] == [("capa", "um"), ("narracao", "dois"), ("loop", "três")]
