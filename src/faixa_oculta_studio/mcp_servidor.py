"""Servidor MCP embutido: deixa Claude, ChatGPT ou outro agente comandar o Studio.

- Cada ferramenta devolve um estado claro ("situacao") e os caminhos dos arquivos gerados.
- As chaves de API nunca saem por aqui: ficam só no programa local.
- Erros voltam em português, com o que fazer, em vez de erro de programação.

Rodar:  fos mcp            (stdio, para Claude Desktop / Claude Code no Mac)
        fos mcp --http     (streamable HTTP em 127.0.0.1, para usar atrás de um túnel com senha)
"""

from __future__ import annotations

import functools
from typing import Any, Callable

from . import servico
from .config import carregar
from .erros import ErroStudio

INSTRUCOES = (
    "Faixa Oculta Studio: gera vídeos da página Faixa Oculta a partir de um roteiro no formato A/B. "
    "Fluxo: enviar_roteiro (texto livre: entregar_conversao) -> [revisar_roteiro, opcional] -> aprovar_etapa(roteiro) -> "
    "validar_padrao -> aprovar_etapa(validacao) -> enviar_narracao -> gerar_personagens -> aprovar -> gerar_cenas "
    "(moldes=True: rascunho local sem IA) -> aprovar -> [gerar_cenas formato=youtube/quadrado/feed45] -> montar_video "
    "-> aprovar. Perfil YouTube longo: enviar_roteiro(perfil='youtube_longo'). "
    "Desenho pela assinatura (padrão): gerar_personagens e gerar_cenas devolvem 'instrucoes' e 'formato_da_resposta'; "
    "VOCÊ desenha seguindo as instruções e entrega com entregar_personagens / entregar_cenas. O Studio confere o "
    "código, desenha e devolve a imagem; olhe a imagem com atenção, corrija o que estiver errado e entregue de novo "
    "(até o limite de tentativas). Depois mostre a imagem ao Julio. "
    "Nunca aprove uma etapa sem o OK explícito do Julio. Nunca corrija o roteiro sozinho: se a validação "
    "parar, mostre os itens ao Julio. Nada é postado automaticamente."
)


def _seguro(fn: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(fn)
    def envolvido(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except ErroStudio as e:
            return {"situacao": "erro", "mensagem": e.mensagem, "o_que_fazer": e.o_que_fazer}
        except Exception as e:  # noqa: BLE001 - o agente recebe uma mensagem clara, nunca um traceback
            return {"situacao": "erro", "mensagem": f"Erro inesperado: {type(e).__name__}.",
                    "o_que_fazer": "Veja o log.txt do projeto ou rode o comando no terminal."}

    return envolvido


def _com_imagem(resultado: dict) -> list:
    """Resposta + a imagem (reduzida) para o agente ver o desenho direto na conversa."""

    saida: list = [resultado]
    caminho = resultado.get("imagem") if isinstance(resultado, dict) else None
    if caminho:
        try:
            from mcp.server.mcpserver import Image
        except ImportError:  # pragma: no cover - SDK 1.x
            from mcp.server.fastmcp import Image
        saida.append(Image(data=_reduzir(caminho), format="png"))
    return saida


def _reduzir(caminho: str, largura_max: int = 1400) -> bytes:
    """A folha de cenas pode ser grande; reduz para caber como imagem na conversa (Pillow se houver)."""
    from pathlib import Path

    dados = Path(caminho).read_bytes()
    try:
        import io

        from PIL import Image as Pil
    except ImportError:
        return dados
    im = Pil.open(io.BytesIO(dados))
    if im.width > largura_max:
        im = im.resize((largura_max, round(im.height * largura_max / im.width)))
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def criar_servidor() -> Any:
    try:
        from mcp.server.mcpserver import MCPServer as Servidor  # SDK 2.x
    except ImportError:  # pragma: no cover - SDK 1.x
        from mcp.server.fastmcp import FastMCP as Servidor

    mcp = Servidor("faixa-oculta-studio", instructions=INSTRUCOES)

    @mcp.tool()
    @_seguro
    def enviar_roteiro(texto: str, perfil: str = "") -> dict:
        """Cria um projeto a partir de um roteiro no formato A/B (Parte A e Parte B). Texto livre também serve: aí
        volta 'instrucoes' para você converter para A/B (sem inventar fatos) e entregar com entregar_conversao.
        perfil: "" (o que o roteiro disser; padrão Reels) ou "youtube_longo" (3–5 min, 16:9, capítulos, sem loop).
        Devolve o id do projeto e o arquivo roteiro.md para o Julio conferir a conversão."""
        return servico.enviar_roteiro(carregar(), texto, perfil or None)

    @mcp.tool()
    @_seguro
    def entregar_conversao(conversao: str, resposta: str) -> dict:
        """Entrega a conversão do texto livre para A/B (JSON no formato pedido por enviar_roteiro). Cria o projeto com
        a conversão esperando o OK do Julio; o que foi assumido e o que falta confirmar ficam em conversao.md."""
        return servico.entregar_conversao(carregar(), conversao, resposta)

    @mcp.tool()
    @_seguro
    def revisar_roteiro(projeto: str) -> dict:
        """Revisão independente do roteiro: aponta problemas de fato, de padrão, de gancho e de clareza, curto. Não muda
        o roteiro e não aprova nada. Pela assinatura, faça a revisão numa conversa nova e entregue com entregar_revisao."""
        return servico.revisar_roteiro(carregar(), projeto)

    @mcp.tool()
    @_seguro
    def entregar_revisao(projeto: str, resposta: str) -> dict:
        """Entrega a revisão independente (JSON no formato pedido por revisar_roteiro); grava revisao/revisao.md."""
        return servico.entregar_revisao(carregar(), projeto, resposta)

    @mcp.tool()
    @_seguro
    def validar_padrao(projeto: str) -> dict:
        """Confere o roteiro pelo checklist anti-flop, item a item. Se algum item falhar, a
        situação volta 'parada' com os itens: mostre ao Julio e espere a decisão dele."""
        return servico.validar_padrao(carregar(), projeto)

    @mcp.tool()
    @_seguro
    def enviar_narracao(projeto: str, caminho_audio: str, tratar_voz: bool = False) -> dict:
        """Importa a faixa de narração do Julio (caminho no Mac), alinha cada palavra ao roteiro e
        monta a sincronia das cenas. tratar_voz=True limpa gravação de celular."""
        return servico.preparar_narracao(carregar(), projeto, caminho_audio, tratar_voz)

    @mcp.tool()
    @_seguro
    def gerar_personagens(projeto: str) -> dict:
        """Cria a bíblia de personagens do roteiro: a IA desenha no traço do kit e o Studio monta a ficha
        (4 expressões em close e 3 poses) e confere. Gasta créditos da API da Anthropic; diga o custo ao Julio."""
        return servico.gerar_personagens(carregar(), projeto)

    @mcp.tool()
    @_seguro
    def gerar_cenas(projeto: str, moldes: bool = False, formato: str = "reels") -> dict:
        """Gera uma cena por corte da narração (frase e respiração) com as peças do kit, monta a folha de conferência
        e confere, refazendo só as cenas que falharem. Pela assinatura devolve o pedido para você desenhar (pode usar
        os moldes m_* numa linha por cena). moldes=True monta um rascunho só com os moldes locais, sem IA e sem custo.
        formato="youtube" (16:9), "quadrado" (1:1) ou "feed45" (4:5): recompõe as cenas 9:16 já aprovadas nesse quadro."""
        return servico.gerar_cenas(carregar(), projeto, moldes=moldes, formato=formato)

    @mcp.tool()
    def entregar_personagens(projeto: str, resposta: str) -> list:
        """Entrega os personagens que você desenhou (JSON no formato pedido por gerar_personagens).
        Devolve os problemas encontrados e a imagem da ficha (4 expressões e 3 poses de cada um) para você conferir."""
        return _com_imagem(_seguro(servico.entregar_desenho)(carregar(), projeto, "personagens", resposta))

    @mcp.tool()
    def entregar_cenas(projeto: str, resposta: str, formato: str = "reels") -> list:
        """Entrega as cenas que você escreveu (JSON com o código do build.py, no formato pedido por gerar_cenas).
        Devolve os problemas encontrados e a imagem da folha com todas as cenas para você conferir.
        formato: o mesmo pedido em gerar_cenas (reels, youtube, quadrado ou feed45)."""
        return _com_imagem(_seguro(servico.entregar_desenho)(carregar(), projeto, "cenas", resposta, formato))

    @mcp.tool()
    @_seguro
    def montar_video(projeto: str, musica: str = "") -> dict:
        """Monta e renderiza o vídeo no Mac: versão só narração, versão final com a música-tema por baixo
        (volume do roteiro, subida no payoff), capa (1º quadro) e versão leve < 10 MB. Leva alguns minutos.
        musica: caminho do arquivo da música no Mac (ou deixe vazio se já houver musica.mp3 na pasta do projeto)."""
        return servico.montar_video(carregar(), projeto, musica or None)

    @mcp.tool()
    @_seguro
    def status_do_projeto(projeto: str) -> dict:
        """Mostra em que etapa o projeto está, o que foi aprovado e os arquivos de cada etapa."""
        return servico.status_do_projeto(carregar(), projeto)

    @mcp.tool()
    @_seguro
    def listar_projetos() -> dict:
        """Lista os projetos, do mais novo para o mais antigo."""
        return {"situacao": "ok", "projetos": servico.listar_projetos(carregar())}

    @mcp.tool()
    @_seguro
    def aprovar_etapa(projeto: str, etapa: str, excecoes: list[str] | None = None, motivo: str = "") -> dict:
        """Registra a aprovação do Julio para uma etapa: roteiro, validacao, personagens, cenas,
        narracao, video ou pacote ('tudo' liga a aprovação automática do projeto).
        Use SOMENTE quando o Julio aprovou explicitamente. Na validação parada, cada item que
        falhou precisa vir em 'excecoes', com o motivo que o Julio deu."""
        return servico.aprovar_etapa(carregar(), projeto, etapa, excecoes or [], motivo, por="Julio (via agente)")

    return mcp


def rodar(http: bool = False, porta: int = 8765) -> None:
    servidor = criar_servidor()
    if http:
        servidor.run("streamable-http", host="127.0.0.1", port=porta)
    else:
        servidor.run("stdio")
