"""Conversa com o Claude (API da Anthropic) para desenhar personagens e cenas.

Um único ponto de contato com a IA, para:
- guardar a chave longe do MCP (ela vem só de ~/.faixa-oculta-studio/chaves.toml ou do `ant auth login`);
- somar o custo de cada pedido (o PDF pede estimativa de custo por projeto);
- reaproveitar respostas iguais (cache em disco: pedir de novo a mesma coisa não paga de novo);
- trocar a IA por um cliente gravado nos testes, sem gastar nada.
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

from ..config import Config, carregar_chaves
from ..erros import ErroConfiguracao, ErroStudio

MODELO = "claude-opus-5-5"
# US$ por milhão de tokens (tabela da Anthropic, dez/2026). Escrita no cache custa 1,25x a entrada.
PRECOS = {"claude-opus-5-5": {"entrada": 4.00, "saida": 20.00, "cache_lido": 0.20, "cache_criado": 5.00}}
BETA_FALLBACK = "server-side-fallback-2026-07-01"
CHARS_POR_TOKEN = 3.3  # média para português e código Python, só para estimar antes de pedir


class ErroIA(ErroStudio):
    """A IA não respondeu do jeito esperado."""


@dataclass
class Resposta:
    texto: str
    entrada: int = 0
    saida: int = 0
    cache_lido: int = 0
    cache_criado: int = 0
    modelo: str = MODELO
    do_cache_local: bool = False

    @property
    def custo_usd(self) -> float:
        if self.do_cache_local:
            return 0.0
        p = PRECOS.get(self.modelo, PRECOS[MODELO])
        return (self.entrada * p["entrada"] + self.saida * p["saida"] + self.cache_lido * p["cache_lido"]
                + self.cache_criado * p["cache_criado"]) / 1_000_000

    def json(self) -> Any:
        """O texto da resposta lido como JSON (as respostas estruturadas vêm assim)."""
        try:
            return json.loads(self.texto)
        except json.JSONDecodeError as e:
            raise ErroIA("A IA respondeu num formato que não consegui ler.", "Peça de novo; se repetir, me avise.") from e


@dataclass
class Pedido:
    """Tudo o que vai para a IA. `fixo` é a parte que se repete (regras, catálogo do kit) e fica em cache."""

    fixo: list[str]
    mensagem: str
    imagens: list[Path] = field(default_factory=list)
    esquema: dict[str, Any] | None = None  # resposta em JSON com este formato
    esforco: str = "high"
    max_tokens: int = 64000

    def chave(self, modelo: str) -> str:
        h = hashlib.sha256()
        for parte in (modelo, *self.fixo, self.mensagem, json.dumps(self.esquema, sort_keys=True), self.esforco):
            h.update(parte.encode("utf-8"))
            h.update(b"\0")
        for img in self.imagens:
            h.update(Path(img).read_bytes())
        return h.hexdigest()[:32]


def estimar_custo(caracteres_entrada: int, tokens_saida: int, chamadas: int = 1,
                  caracteres_fixos: int = 0, modelo: str = MODELO) -> float:
    """Custo aproximado (US$) antes de pedir. A parte fixa é cobrada cheia uma vez e depois como cache lido."""
    p = PRECOS.get(modelo, PRECOS[MODELO])
    fixos = caracteres_fixos / CHARS_POR_TOKEN
    variavel = caracteres_entrada / CHARS_POR_TOKEN
    custo = fixos * p["cache_criado"] + max(chamadas - 1, 0) * fixos * p["cache_lido"]
    custo += chamadas * (variavel * p["entrada"] + tokens_saida * p["saida"])
    return round(custo / 1_000_000, 4)


class CacheLocal:
    """Respostas guardadas em disco pela 'impressão digital' do pedido."""

    def __init__(self, pasta: Path | None) -> None:
        self.pasta = pasta

    def ler(self, chave: str) -> Resposta | None:
        if self.pasta is None:
            return None
        arq = self.pasta / f"{chave}.json"
        if not arq.exists():
            return None
        r = Resposta(**json.loads(arq.read_text(encoding="utf-8")))
        r.do_cache_local = True
        return r

    def gravar(self, chave: str, r: Resposta) -> None:
        if self.pasta is None:
            return
        self.pasta.mkdir(parents=True, exist_ok=True)
        dados = asdict(r)
        dados["do_cache_local"] = False
        (self.pasta / f"{chave}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


class ClienteBase:
    modelo = MODELO

    def __init__(self, cache: CacheLocal | None = None) -> None:
        self.cache = cache or CacheLocal(None)
        self.gasto_usd = 0.0
        self.chamadas = 0

    def pedir(self, pedido: Pedido, usar_cache: bool = True) -> Resposta:
        chave = pedido.chave(self.modelo)
        if usar_cache:
            guardada = self.cache.ler(chave)
            if guardada is not None:
                return guardada
        r = self._pedir(pedido)
        self.chamadas += 1
        self.gasto_usd += r.custo_usd
        self.cache.gravar(chave, r)
        return r

    def _pedir(self, pedido: Pedido) -> Resposta:  # pragma: no cover - implementado nas classes filhas
        raise NotImplementedError


def _bloco_imagem(caminho: Path) -> dict[str, Any]:
    tipo = "image/jpeg" if caminho.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    dados = base64.standard_b64encode(caminho.read_bytes()).decode("ascii")
    return {"type": "image", "source": {"type": "base64", "media_type": tipo, "data": dados}}


class ClienteClaude(ClienteBase):
    """Cliente de verdade. Usa streaming (respostas longas) e a reserva automática de modelo se o Opus recusar."""

    def __init__(self, chave: str | None = None, modelo: str = MODELO, cache: CacheLocal | None = None) -> None:
        super().__init__(cache)
        try:
            import anthropic
        except ImportError as e:
            raise ErroConfiguracao("Falta a biblioteca da Anthropic.",
                                   'Rode, na pasta do studio: .venv/bin/pip install -e ".[ia]" (precisa do seu OK).') from e
        self._anthropic = anthropic
        self.modelo = modelo
        self._c = anthropic.Anthropic(api_key=chave) if chave else anthropic.Anthropic()

    def _pedir(self, pedido: Pedido) -> Resposta:
        a = self._anthropic
        sistema = [{"type": "text", "text": t} for t in pedido.fixo]
        if sistema:
            sistema[-1]["cache_control"] = {"type": "ephemeral"}
        conteudo: list[dict[str, Any]] = [_bloco_imagem(Path(i)) for i in pedido.imagens]
        conteudo.append({"type": "text", "text": pedido.mensagem})
        saida: dict[str, Any] = {"effort": pedido.esforco}
        if pedido.esquema is not None:
            saida["format"] = {"type": "json_schema", "schema": pedido.esquema}
        try:
            with self._c.beta.messages.stream(
                model=self.modelo,
                max_tokens=pedido.max_tokens,
                system=sistema,
                messages=[{"role": "user", "content": conteudo}],
                thinking={"type": "adaptive"},
                output_config=saida,
                betas=[BETA_FALLBACK],
                fallbacks="default",
            ) as fluxo:
                msg = fluxo.get_final_message()
        except a.AuthenticationError as e:
            raise ErroConfiguracao("A chave da Anthropic não foi aceita.",
                                   "Confira a chave em ~/.faixa-oculta-studio/chaves.toml (ou rode 'ant auth login').") from e
        except a.RateLimitError as e:
            raise ErroIA("A Anthropic pediu para esperar (limite de uso).", "Tente de novo em alguns minutos.") from e
        except a.APIConnectionError as e:
            raise ErroIA("Não consegui falar com a Anthropic.", "Confira a internet e tente de novo.") from e
        except a.APIStatusError as e:
            raise ErroIA(f"A Anthropic recusou o pedido ({e.status_code}).", "Me mande o log.txt do projeto.") from e
        except TypeError as e:  # sem nenhuma credencial configurada
            raise ErroConfiguracao("Não achei a chave da Anthropic.",
                                   "Rode 'ant auth login' ou ponha a chave em ~/.faixa-oculta-studio/chaves.toml.") from e
        if msg.stop_reason == "refusal":
            raise ErroIA("A IA se recusou a fazer este pedido.", "Reveja o texto do roteiro e me avise.")
        if msg.stop_reason == "max_tokens":
            raise ErroIA("A resposta da IA ficou grande demais e foi cortada.", "Divida o pedido (menos cenas por vez).")
        texto = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        u = msg.usage
        return Resposta(texto=texto, entrada=u.input_tokens or 0, saida=u.output_tokens or 0,
                        cache_lido=u.cache_read_input_tokens or 0, cache_criado=u.cache_creation_input_tokens or 0,
                        modelo=getattr(msg, "model", self.modelo) or self.modelo)


class ClienteGravado(ClienteBase):
    """Cliente de teste: devolve respostas prontas (texto ou função do pedido) e guarda os pedidos feitos."""

    def __init__(self, respostas: Sequence[str | Callable[[Pedido], str]], cache: CacheLocal | None = None) -> None:
        super().__init__(cache)
        self.respostas = list(respostas)
        self.pedidos: list[Pedido] = []

    def _pedir(self, pedido: Pedido) -> Resposta:
        self.pedidos.append(pedido)
        if not self.respostas:
            raise ErroIA("O cliente gravado ficou sem respostas.")
        r = self.respostas.pop(0)
        texto = r(pedido) if callable(r) else r
        return Resposta(texto=texto, entrada=len("".join(pedido.fixo) + pedido.mensagem) // 4, saida=len(texto) // 4)


def criar_cliente(config: Config, pasta_cache: Path | None = None) -> ClienteBase:
    """Cria o cliente com a chave do arquivo local (ou o login do `ant`). A chave nunca passa pelo MCP."""
    chave = carregar_chaves(config).get("anthropic") or None
    return ClienteClaude(chave=chave, cache=CacheLocal(pasta_cache))
