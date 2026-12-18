from pathlib import Path

import pytest

from faixa_oculta_studio.config import Config, Pastas

DADOS = Path(__file__).parent / "dados"


@pytest.fixture
def texto_belchior() -> str:
    return (DADOS / "belchior-pdf.txt").read_text(encoding="utf-8")


@pytest.fixture
def texto_sandy() -> str:
    return (DADOS / "sandy-pdf.txt").read_text(encoding="utf-8")


@pytest.fixture
def config(tmp_path: Path) -> Config:
    fo = tmp_path / "faixa-oculta"
    fo.mkdir()
    (fo / "HISTORICO-POSTS.md").write_text(
        "- **#50 Sandy e a secretária eletrônica, \"Olha o Que o Amor Me Faz\" (18/12)**\n", encoding="utf-8"
    )
    (fo / "faixa-oculta-50-sandy-secretaria-eletronica.mp4").write_bytes(b"")
    return Config(pastas=Pastas(faixa_oculta=fo), arquivo=tmp_path / "cfg" / "config.toml")
