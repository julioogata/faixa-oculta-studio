"""Comandos de terminal do Faixa Oculta Studio (``fos``)."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__, servico
from .config import carregar
from .diagnostico import diagnosticar, relatorio
from .erros import ErroStudio


def _imprimir(dados: object) -> None:
    print(json.dumps(dados, ensure_ascii=False, indent=2))


def _resumo_pedido(r: dict) -> dict:
    """No modo assinatura o pedido é longo: no terminal mostra só onde ele está e o próximo passo."""
    if r.get("situacao") != "aguardando_desenho":
        return r
    return {"projeto": r["projeto"], "situacao": r["situacao"], "pedido": r["arquivos"]["pedido.md"],
            "proximo_passo": f"Peça ao Claude para ler o pedido e entregar com: fos entregar {r['projeto']} {r['etapa']} resposta.json"
                             + (f" --formato {r['formato']}" if r.get("formato", "reels") != "reels" else "")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fos", description="Faixa Oculta Studio: vídeos novos a partir de um roteiro.")
    ap.add_argument("--versao", action="version", version=f"Faixa Oculta Studio {__version__}")
    sub = ap.add_subparsers(dest="comando", required=True, metavar="comando")

    sub.add_parser("diagnostico", help="confere o que está instalado, sem instalar nada")

    s = sub.add_parser("novo", help="cria um projeto a partir de um arquivo de roteiro")
    s.add_argument("arquivo", help="arquivo .txt ou .md com o roteiro A/B")
    s.add_argument("--perfil", choices=["reels", "longo"], help="reels (45–55s, padrão) ou longo (YouTube 3–5 min)")

    s = sub.add_parser("conversao", help="entrega a conversão de texto livre feita pelo Claude e cria o projeto")
    s.add_argument("conversao", help="id da conversão (conv-...)")
    s.add_argument("arquivo", help="arquivo .json com a resposta no formato do pedido")
    s = sub.add_parser("revisar", help="revisão independente do roteiro (aponta problemas, não muda nada)")
    s.add_argument("projeto")
    s.add_argument("--resposta", help="arquivo .json com a revisão feita pelo Claude (modo assinatura)")

    s = sub.add_parser("validar", help="confere o roteiro pelo checklist anti-flop")
    s.add_argument("projeto")

    s = sub.add_parser("aprovar", help="aprova uma etapa (ou 'tudo')")
    s.add_argument("projeto")
    s.add_argument("etapa", help="roteiro, validacao, personagens, cenas, narracao, video, pacote ou tudo")
    s.add_argument("--excecao", action="append", default=[], help="item da validação aprovado como exceção")
    s.add_argument("--motivo", default="")

    s = sub.add_parser("narracao", help="importa a sua faixa de narração e sincroniza com o roteiro")
    s.add_argument("projeto")
    s.add_argument("audio", nargs="?", help="arquivo da narração (m4a, mp3, wav...)")
    s.add_argument("--guia", action="store_true", help="voz provisória do computador, só para ver o rascunho")
    s.add_argument("--tratar-voz", action="store_true", help="limpa a gravação de celular (como o tratar_voz.sh)")
    s.add_argument("--velocidade", type=float, default=None, help="acelerar a faixa (padrão: não mexe)")
    s.add_argument("--transcricao", default=None, help="usar uma transcrição que já existe (transcript.json)")

    s = sub.add_parser("personagens", help="a IA desenha os personagens e monta a ficha para você aprovar")
    s.add_argument("projeto")
    s.add_argument("--numero", type=int, help="número do vídeo (sufixo das peças novas); padrão: o próximo")
    s = sub.add_parser("cenas", help="a IA desenha uma cena por corte da narração e monta a folha para você aprovar")
    s.add_argument("projeto")
    s.add_argument("--moldes", action="store_true", help="rascunho só com os moldes locais (sem IA, sem custo)")
    s.add_argument("--formato", default="reels", choices=["reels", "youtube", "quadrado", "feed45"],
                   help="recompõe as cenas 9:16 aprovadas em outro formato (16:9, 1:1 ou 4:5)")
    s = sub.add_parser("entregar", help="entrega o desenho feito pelo Claude (JSON) para conferir e montar a imagem")
    s.add_argument("projeto")
    s.add_argument("etapa", choices=["personagens", "cenas"])
    s.add_argument("arquivo", help="arquivo .json com a resposta no formato do pedido")
    s.add_argument("--formato", default="reels", choices=["reels", "youtube", "quadrado", "feed45"])
    s = sub.add_parser("video", help="monta e renderiza o vídeo no Mac (só narração, com música, capa e versão leve)")
    s.add_argument("projeto")
    s.add_argument("--musica", help="arquivo da música-tema (padrão: musica.mp3 na pasta do projeto)")
    s = sub.add_parser("previa", help="prévia rápida do vídeo (rascunho) para conferir o movimento antes do render final")
    s.add_argument("projeto")
    s.add_argument("--inicio", type=float, help="segundo inicial (padrão: o começo)")
    s.add_argument("--fim", type=float, help="segundo final (padrão: o fim)")
    s = sub.add_parser("som", help="refaz só o som (música, efeitos, volume), sem renderizar de novo")
    s.add_argument("projeto", help="projeto do Studio, ou o arquivo .mp4 de um vídeo antigo só com narração")
    s.add_argument("--musica", help="arquivo da música-tema")
    s.add_argument("--volume", type=float, help="só para arquivo .mp4: volume da música, 0 a 100")
    s = sub.add_parser("aberturas", help="três opções de abertura e capa para você escolher")
    s.add_argument("projeto")
    s.add_argument("--resposta", help="arquivo .json com as opções escritas pelo Claude (modo assinatura)")
    s.add_argument("--escolher", type=int, help="aplica a opção no roteiro (que volta a esperar o seu OK)")
    s = sub.add_parser("desempenho", help="aprende com os números dos posts (CSV com vídeo e retenção/visualizações)")
    s.add_argument("arquivo", nargs="?", help="CSV para importar; sem ele, só refaz a análise")
    s = sub.add_parser("produzir", help="faz sozinho todas as etapas que der e para onde precisa de você")
    s.add_argument("projeto")
    s.add_argument("--audio", help="a sua gravação da narração")
    s.add_argument("--tratar-voz", action="store_true")
    s.add_argument("--musica")
    s.add_argument("--moldes", action="store_true", help="cenas pelos moldes locais (sem IA)")
    s = sub.add_parser("pacote", help="gera legenda, título, fontes e conferência do projeto")
    s.add_argument("projeto")

    s = sub.add_parser("ficha", help="ficha facial (4 expressões, frente e três-quartos) de personagens que já estão no kit")
    s.add_argument("funcoes", nargs="+", help="nomes das funções do kit (ex.: sandy junior)")
    s.add_argument("--saida", default=None, help="pasta da ficha (padrão: studio-projetos/_fichas/<nomes>)")

    s = sub.add_parser("referencia", help="rede de segurança: vídeo de referência e conferência do que mudou")
    s.add_argument("acao", choices=["criar", "conferir"])
    s.add_argument("--numero", default="50", help="vídeo do kit usado como referência (padrão: 50)")
    s.add_argument("--render", action="store_true", help="na conferência, renderiza de novo e compara cena a cena")
    s.add_argument("--modo", choices=["4k", "como_publicado"], help="traço do render ao criar (padrão: o da configuração)")

    s = sub.add_parser("mcp", help="inicia o servidor MCP para agentes online")
    s.add_argument("--http", action="store_true", help="HTTP em 127.0.0.1 (para usar atrás de túnel com senha)")
    s.add_argument("--porta", type=int, default=8765)

    s = sub.add_parser("status", help="mostra em que etapa o projeto está")
    s.add_argument("projeto")

    sub.add_parser("listar", help="lista os projetos")

    args = ap.parse_args(argv)
    try:
        config = carregar()
        if args.comando == "diagnostico":
            itens = diagnosticar(config)
            print(relatorio(itens))
            return 0 if all(i.pronto or not i.obrigatorio for i in itens) else 1
        if args.comando == "novo":
            r = servico.enviar_roteiro(config, servico.ler_arquivo_roteiro(args.arquivo), args.perfil)
            if r["situacao"] == "aguardando_conversao":
                r = {k: v for k, v in r.items() if k not in ("instrucoes", "formato_da_resposta")}
                r["proximo_passo"] = (f"Texto livre: peça ao Claude para ler {r['arquivos']['pedido.md']} e entregar com "
                                      f"fos conversao {r['conversao']} resposta.json")
            _imprimir(r)
        elif args.comando == "conversao":
            from pathlib import Path

            r = servico.entregar_conversao(config, args.conversao, Path(args.arquivo).expanduser().read_text(encoding="utf-8"))
            _imprimir(r)
            return 2 if r.get("situacao") == "corrigir" else 0
        elif args.comando == "revisar":
            from pathlib import Path

            if args.resposta:
                r = servico.entregar_revisao(config, args.projeto, Path(args.resposta).expanduser().read_text(encoding="utf-8"))
            else:
                r = servico.revisar_roteiro(config, args.projeto)
                if r["situacao"] == "aguardando_revisao":
                    r = {k: v for k, v in r.items() if k not in ("instrucoes", "formato_da_resposta")}
            _imprimir(r)
        elif args.comando == "validar":
            r = servico.validar_padrao(config, args.projeto)
            print(open(r["arquivos"]["validacao"], encoding="utf-8").read())
            return 2 if r["situacao"] == "parada" else 0
        elif args.comando == "aprovar":
            _imprimir(servico.aprovar_etapa(config, args.projeto, args.etapa, args.excecao, args.motivo))
        elif args.comando == "narracao":
            from pathlib import Path

            from .narracao.transcrever import TranscritorArquivo

            if bool(args.audio) == args.guia:
                raise ErroStudio("Diga qual narração usar.", "Mande o arquivo da sua gravação ou use --guia (voz provisória), um dos dois.")
            tr = TranscritorArquivo(Path(args.transcricao).expanduser()) if args.transcricao else None
            r = (servico.narracao_guia(config, args.projeto) if args.guia else
                 servico.preparar_narracao(config, args.projeto, args.audio, args.tratar_voz, args.velocidade, tr))
            _imprimir(r)
            return 2 if r["situacao"] == "parada" else 0
        elif args.comando == "personagens":
            r = servico.gerar_personagens(config, args.projeto, numero=args.numero)
            _imprimir(_resumo_pedido(r))
            return 2 if r["situacao"] == "parada" else 0
        elif args.comando == "cenas":
            r = servico.gerar_cenas(config, args.projeto, moldes=args.moldes, formato=args.formato)
            _imprimir(_resumo_pedido(r))
            return 2 if r["situacao"] == "parada" else 0
        elif args.comando == "entregar":
            from pathlib import Path

            texto = Path(args.arquivo).expanduser().read_text(encoding="utf-8")
            r = servico.entregar_desenho(config, args.projeto, args.etapa, texto, formato=args.formato)
            _imprimir(r)
            return 2 if r["situacao"] == "corrigir" else 0
        elif args.comando == "video":
            _imprimir(servico.montar_video(config, args.projeto, args.musica))
        elif args.comando == "previa":
            _imprimir(servico.previa_video(config, args.projeto, args.inicio, args.fim))
        elif args.comando == "som":
            if args.projeto.lower().endswith((".mp4", ".mov", ".m4v")):
                if not args.musica:
                    raise ErroStudio("Falta a música.", "Use: fos som video.mp4 --musica musica.mp3")
                _imprimir(servico.sonorizar_arquivo(config, args.projeto, args.musica, args.volume))
            else:
                _imprimir(servico.refazer_som(config, args.projeto, args.musica))
        elif args.comando == "aberturas":
            from pathlib import Path

            if args.escolher is not None:
                r = servico.escolher_abertura(config, args.projeto, args.escolher)
            elif args.resposta:
                r = servico.entregar_aberturas(config, args.projeto, Path(args.resposta).expanduser().read_text(encoding="utf-8"))
            else:
                r = servico.opcoes_de_abertura(config, args.projeto)
                r = {k: v for k, v in r.items() if k not in ("instrucoes", "formato_da_resposta")}
            _imprimir(r)
        elif args.comando == "desempenho":
            _imprimir(servico.desempenho(config, args.arquivo))
        elif args.comando == "produzir":
            _imprimir(servico.produzir(config, args.projeto, args.audio, args.musica, args.moldes, args.tratar_voz))
        elif args.comando == "pacote":
            from .pacote import gerar_pacote
            from .projeto import Projeto

            _imprimir(gerar_pacote(Projeto.abrir(config, args.projeto)))
        elif args.comando == "ficha":
            from pathlib import Path

            from .desenho.personagens import ficha_do_kit

            saida = Path(args.saida).expanduser() if args.saida else Path(config.pastas.projetos) / "_fichas" / "-".join(args.funcoes)[:60]
            _imprimir(ficha_do_kit(config, args.funcoes, saida))
        elif args.comando == "referencia":
            from . import referencia

            if args.acao == "criar":
                r = referencia.criar_referencia(config, args.numero, modo=args.modo)
                _imprimir({k: v for k, v in r.items() if k not in ("impressoes", "cenas", "quadros")})
            else:
                r = referencia.conferir_referencia(config, args.numero, renderizar=args.render)
                _imprimir(r)
                return 0 if r["igual"] else 3
        elif args.comando == "mcp":
            from .mcp_servidor import rodar

            rodar(http=args.http, porta=args.porta)
        elif args.comando == "status":
            from .projeto import Projeto

            print(Projeto.abrir(config, args.projeto).status_texto())
        elif args.comando == "listar":
            projetos = servico.listar_projetos(config)
            if not projetos:
                print("Nenhum projeto ainda.")
            for p in projetos:
                print(f"{p['id']:<45} {p['etapa_atual']:<12} {p['titulo']}")
        return 0
    except ErroStudio as e:
        print(f"Não deu certo: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
