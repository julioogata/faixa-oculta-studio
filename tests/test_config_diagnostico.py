import pytest

from faixa_oculta_studio.config import carregar, carregar_chaves
from faixa_oculta_studio.diagnostico import diagnosticar, relatorio
from faixa_oculta_studio.erros import ErroConfiguracao


def test_config_padrao_sem_arquivo(tmp_path):
    c = carregar(tmp_path / "nao-existe.toml")
    assert c.padrao.volume_musica == 18
    assert c.padrao.velocidade_voz_ia == 1.2
    assert c.pastas.kit == c.pastas.faixa_oculta / "kit"


def test_config_le_valores_e_recusa_erro_de_grafia(tmp_path):
    arq = tmp_path / "config.toml"
    arq.write_text('[pastas]\nfaixa_oculta = "~/fo"\n[padrao]\nvolume_musica = 15\n', encoding="utf-8")
    c = carregar(arq)
    assert c.padrao.volume_musica == 15 and str(c.pastas.faixa_oculta).endswith("/fo")
    arq.write_text("[padrao]\nvolume_musik = 15\n", encoding="utf-8")
    with pytest.raises(ErroConfiguracao) as e:
        carregar(arq)
    assert "volume_musik" in str(e.value)


def test_chaves_ficam_fora(tmp_path):
    arq = tmp_path / "config.toml"
    arq.write_text("", encoding="utf-8")
    (tmp_path / "chaves.toml").write_text('anthropic = "sk-123"\nopenai = ""\n', encoding="utf-8")
    assert carregar_chaves(carregar(arq)) == {"anthropic": "sk-123"}


def test_diagnostico_sem_programas(config):
    itens = diagnosticar(config, rodar=lambda cmd, t: (127, ""), achar_fn=lambda nome: None)
    texto = relatorio(itens)
    assert "[FALTA] ffmpeg" in texto
    assert "Nada foi instalado" in texto


def test_diagnostico_tudo_pronto(config):
    kit = config.pastas.kit
    (kit / "pecas").mkdir(parents=True)
    (kit / "CATALOGO.md").write_text("", encoding="utf-8")
    (kit / "carregar.py").write_text("", encoding="utf-8")

    def rodar(cmd, timeout):
        return 0, "v22.1.0" if cmd[0].endswith("node") else "versao 1"

    itens = diagnosticar(config, rodar=rodar, achar_fn=lambda nome: f"/bin/{nome}")
    obrig = [i for i in itens if i.obrigatorio]
    assert all(i.pronto for i in obrig), relatorio(itens)
