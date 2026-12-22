"""Configuração do Studio.

Fica fora do repositório, em ``~/.faixa-oculta-studio/config.toml`` (ou no caminho da
variável ``FOS_CONFIG``). As chaves de API ficam num arquivo separado, ``chaves.toml``, na
mesma pasta, e nunca são devolvidas pelo servidor MCP.

Todo valor tem um padrão tirado do pacote de especificação, então o arquivo pode não existir.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - só no Python 3.10
    try:
        import tomli as tomllib
    except ImportError:  # sem tomli: só dá para usar os padrões
        tomllib = None  # type: ignore[assignment]

from .erros import ErroConfiguracao

PASTA_CONFIG_PADRAO = Path.home() / ".faixa-oculta-studio"
KIT_PROPRIO = Path(__file__).resolve().parent / "kit_proprio"
PASTA_FAIXA_OCULTA_PADRAO = Path.home() / "Desktop" / "Skills Claudio" / "faixa-oculta"


@dataclass
class Pastas:
    faixa_oculta: Path = PASTA_FAIXA_OCULTA_PADRAO
    projetos: Path | None = None  # padrão: <faixa_oculta>/studio-projetos
    kit: Path | None = None  # padrão: <faixa_oculta>/kit; "studio" usa o kit próprio que vem no programa

    def __post_init__(self) -> None:
        self.faixa_oculta = Path(self.faixa_oculta).expanduser()
        self.projetos = Path(self.projetos).expanduser() if self.projetos else self.faixa_oculta / "studio-projetos"
        if str(self.kit) == "studio":
            self.kit = KIT_PROPRIO
        self.kit = Path(self.kit).expanduser() if self.kit else self.faixa_oculta / "kit"


@dataclass
class Padrao:
    """Números do padrão da Faixa Oculta (pacote de 18/12/2026)."""

    duracao_min_s: float = 45.0
    duracao_max_s: float = 55.0
    # Perfil YouTube longo (decisão do Julio, 18/12): 3 a 5 minutos, capítulos, sem loop.
    longo_min_s: float = 180.0
    longo_max_s: float = 300.0
    longo_capitulos_min: int = 3
    palavras_alvo_min: int = 140
    palavras_alvo_max: int = 150
    # 140–150 palavras em ~50 s a 1,20x dão ~2,9 palavras por segundo.
    palavras_por_segundo: float = 2.9
    cena_max_s: float = 4.0
    # Batidas visuais dentro da cena, onde a voz respira (ritmo dos vídeos #44 a #50).
    batida_min_s: float = 0.8
    batida_max_s: float = 1.7
    # Tela final sem narração ("Manda pra...", "Qual música...", "Segue a Faixa Oculta").
    tela_final_s: float = 5.0
    volume_musica: int = 18
    subida_musica_s: float = 3.0
    velocidade_voz_ia: float = 1.20
    # A narração que o Julio anexa já vem no ritmo certo: não acelerar de novo.
    velocidade_narracao_anexada: float = 1.0


@dataclass
class Geracao:
    max_regeracoes_por_cena: int = 3
    provedor_desenho: str = "assinatura"  # assinatura (Claude do plano, pelo MCP) | api (chave da Anthropic)
    provedor_texto: str = "claude"
    # Traço do render: "4k" (HyperFrames em 4K reduzido: contorno liso) ou "como_publicado" (720x1280 como os
    # vídeos já postados, ampliado para o tamanho final: contorno áspero de sempre).
    modo_render: str = "4k"
    # Vida nas cenas: câmera bem lenta e piscadas, por cima da animação do kit (o traço não muda).
    vida: bool = True


@dataclass
class Som:
    """Mesa de som local (montagem/audio_final.py e efeitos.py). Volumes na escala 0 a 100, como a música."""

    lufs: float = -14.0  # volume final de todo vídeo
    volume_subida: int = 45  # música na subida do payoff
    volume_pausa: int = 28  # música quando a voz para para respirar (sob a fala vale volume_musica)
    volume_tela_final: int = 45  # música na tela final, que não tem narração
    pausa_min_s: float = 0.7  # pausa menor que isso não mexe na música
    efeitos: bool = True  # efeitos sonoros próprios (carimbo, troca de cena, subida, disco)
    volume_efeitos: int = 30


@dataclass
class Config:
    pastas: Pastas = field(default_factory=Pastas)
    padrao: Padrao = field(default_factory=Padrao)
    geracao: Geracao = field(default_factory=Geracao)
    som: Som = field(default_factory=Som)
    arquivo: Path | None = None

    @property
    def arquivo_chaves(self) -> Path:
        base = self.arquivo.parent if self.arquivo else PASTA_CONFIG_PADRAO
        return base / "chaves.toml"

    @property
    def historico_posts(self) -> Path:
        return self.pastas.faixa_oculta / "HISTORICO-POSTS.md"


def _montar(classe: type, dados: dict[str, Any], secao: str) -> Any:
    conhecidos = {f.name for f in fields(classe)}
    desconhecidos = set(dados) - conhecidos
    if desconhecidos:
        nomes = ", ".join(sorted(desconhecidos))
        raise ErroConfiguracao(
            f"A seção [{secao}] da configuração tem opções que eu não conheço: {nomes}.",
            "Confira a grafia no arquivo config.toml ou apague essas linhas.",
        )
    return classe(**dados)


def _exigir_toml(caminho: Path) -> None:
    if tomllib is None:
        raise ErroConfiguracao(
            f"Para ler {caminho} no Python 3.10 falta o pacote 'tomli'.",
            "Instale com: pip install tomli (ou use o Python 3.11 ou mais novo).",
        )


def caminho_config() -> Path:
    return Path(os.environ.get("FOS_CONFIG", PASTA_CONFIG_PADRAO / "config.toml")).expanduser()


def carregar(caminho: Path | None = None) -> Config:
    """Lê a configuração. Se o arquivo não existir, usa os padrões do pacote."""
    caminho = caminho or caminho_config()
    if not caminho.exists():
        return Config(arquivo=caminho)
    _exigir_toml(caminho)
    try:
        dados = tomllib.loads(caminho.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ErroConfiguracao(
            f"Não consegui ler {caminho}: {e}.",
            "Abra o arquivo e confira aspas e colchetes na linha indicada.",
        ) from e
    secoes = {"pastas": Pastas, "padrao": Padrao, "geracao": Geracao, "som": Som}
    extras = set(dados) - set(secoes)
    if extras:
        raise ErroConfiguracao(
            f"A configuração tem seções que eu não conheço: {', '.join(sorted(extras))}.",
            "As seções válidas são [pastas], [padrao], [geracao] e [som].",
        )
    partes = {nome: _montar(cls, dados.get(nome, {}), nome) for nome, cls in secoes.items()}
    return Config(**partes, arquivo=caminho)


def carregar_chaves(config: Config) -> dict[str, str]:
    """Lê as chaves de API. Só o programa local usa isto; nunca sai pelo MCP."""
    arq = config.arquivo_chaves
    if not arq.exists():
        return {}
    _exigir_toml(arq)
    try:
        dados = tomllib.loads(arq.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ErroConfiguracao(f"Não consegui ler {arq}: {e}.", "Confira as aspas das chaves.") from e
    return {str(k): str(v) for k, v in dados.items() if isinstance(v, str) and v}
