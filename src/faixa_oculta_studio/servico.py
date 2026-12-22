"""As ações do Studio, usadas igualmente pelo terminal (cli.py) e pelo servidor MCP.

Cada ação devolve um dicionário com o estado claro e os caminhos dos arquivos gerados.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .config import Config
from .erros import ErroRoteiro, ErroStudio
from .projeto import Projeto, listar
from .roteiro.parser import eh_formato_ab, ler_roteiro_ab
from .validacao.checklist import validar

if TYPE_CHECKING:
    from .narracao.transcrever import Transcritor


def _perfil_normalizado(perfil: str | None) -> str | None:
    if not perfil:
        return None
    perfil = {"longo": "youtube_longo", "youtube": "youtube_longo"}.get(perfil, perfil)
    if perfil not in ("reels", "youtube_longo"):
        raise ErroRoteiro(f"Perfil desconhecido: {perfil}.", "Use reels ou youtube_longo.")
    return perfil


def _criar_projeto(config: Config, texto_original: str, roteiro: Any, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    p = Projeto.criar(config, texto_original, roteiro)
    if roteiro.perfil == "youtube_longo":
        p.estado.formatos = ["youtube"]
        p.salvar()
    arquivos = {"roteiro": str(p.pasta / "roteiro.md"), "pasta": str(p.pasta)}
    if extra and extra.get("conversao_md"):
        (p.pasta / "conversao.md").write_text(extra["conversao_md"], encoding="utf-8")
        arquivos["conversao"] = str(p.pasta / "conversao.md")
    return {
        "projeto": p.id,
        "situacao": "aguardando_aprovacao",
        "proximo_passo": f"Conferir roteiro.md{' e conversao.md' if 'conversao' in arquivos else ''} e aprovar a etapa "
                         f"'roteiro' do projeto {p.id}.",
        "perfil": roteiro.perfil,
        "pendencias": roteiro.pendencias,
        "arquivos": arquivos,
    }


def enviar_roteiro(config: Config, texto: str, perfil: str | None = None, cliente: Any = None) -> dict[str, Any]:
    """Cria um projeto a partir do roteiro e mostra a conversão para aprovação.

    perfil: "reels" (padrão) ou "youtube_longo"; sem ele, vale o que o roteiro disser ('Perfil: YouTube longo').
    Texto livre (sem Parte A e Parte B): vira roteiro A/B pela IA (módulo 8), sem inventar fatos, e espera o seu OK.
    """
    if not texto.strip():
        raise ErroRoteiro("O roteiro está vazio.", "Mande o texto do roteiro.")
    perfil = _perfil_normalizado(perfil)
    if not eh_formato_ab(texto):
        from .roteiro.converter import guardar_texto_livre, pedido_conversao
        from .roteiro.parser import perfil_do_texto

        perfil = perfil or perfil_do_texto(texto)
        from .desempenho import pistas_em_texto

        pedido = pedido_conversao(texto, perfil, pistas_em_texto(config))
        if cliente is not None or config.geracao.provedor_desenho == "api":
            from .ia import criar_cliente

            cliente = cliente or criar_cliente(config, Path(config.pastas.projetos) / "_cache" / "ia")
            return _criar_de_conversao(config, texto, cliente.pedir(pedido).json(), perfil)
        ident = guardar_texto_livre(config, texto, perfil)
        instrucoes = _pedido_em_texto(pedido)
        arq = Path(config.pastas.projetos) / "_conversoes" / f"{ident}.md"
        arq.write_text(instrucoes, encoding="utf-8")
        return {
            "situacao": "aguardando_conversao",
            "conversao": ident,
            "perfil": perfil,
            "instrucoes": instrucoes,
            "formato_da_resposta": pedido.esquema,
            "como_entregar": f"Converta seguindo as instruções e chame entregar_conversao(\"{ident}\", resposta). "
                             "O projeto nasce com a conversão esperando o OK do Julio.",
            "arquivos": {"pedido.md": str(arq)},
        }
    roteiro = ler_roteiro_ab(texto)
    if perfil:
        roteiro.perfil = perfil
    return _criar_projeto(config, texto, roteiro)


def _criar_de_conversao(config: Config, texto_original: str, dados: dict[str, Any], perfil: str) -> dict[str, Any]:
    from .roteiro.converter import conversao_em_markdown

    try:
        roteiro = ler_roteiro_ab(dados["roteiro_ab"])
    except ErroRoteiro as e:
        return {"situacao": "corrigir", "problemas": [e.mensagem],
                "o_que_fazer": "O roteiro convertido não está no formato A/B. Corrija e entregue de novo."}
    roteiro.origem = "texto_livre"
    roteiro.perfil = perfil if perfil == "youtube_longo" else roteiro.perfil
    roteiro.pendencias += [f"A confirmar: {x}" for x in dados.get("a_confirmar", [])]
    return _criar_projeto(config, texto_original, roteiro, {"conversao_md": conversao_em_markdown(dados)})


def entregar_conversao(config: Config, conversao: str, resposta: str | dict) -> dict[str, Any]:
    """Recebe a conversão de texto livre feita pelo Claude da assinatura e cria o projeto (esperando o OK do Julio)."""
    from .roteiro.converter import ler_texto_livre

    texto, perfil = ler_texto_livre(config, conversao)
    dados = json.loads(_resposta_valida(resposta, ("roteiro_ab", "o_que_assumi", "a_confirmar")))
    return _criar_de_conversao(config, texto, dados, perfil)


def revisar_roteiro(config: Config, projeto_id: str, cliente: Any = None) -> dict[str, Any]:
    """Revisão independente do roteiro (módulo 8): aponta problemas, não muda nada e não aprova nada."""
    from .roteiro.converter import pedido_revisao

    p = Projeto.abrir(config, projeto_id)
    r = p.roteiro()
    pedido = pedido_revisao((p.pasta / "roteiro.md").read_text(encoding="utf-8"), r.perfil)
    if cliente is not None or config.geracao.provedor_desenho == "api":
        from .ia import criar_cliente

        cliente = cliente or criar_cliente(config, p.pasta / "cache" / "ia")
        return _gravar_revisao(p, cliente.pedir(pedido).json())
    pasta = p.pasta / "revisao"
    pasta.mkdir(exist_ok=True)
    instrucoes = _pedido_em_texto(pedido)
    (pasta / "pedido.md").write_text(instrucoes, encoding="utf-8")
    return {
        "projeto": p.id,
        "situacao": "aguardando_revisao",
        "instrucoes": instrucoes,
        "formato_da_resposta": pedido.esquema,
        "como_entregar": "Para ser independente, faça a revisão numa conversa nova do Claude, sem o contexto em que o "
                         f"roteiro foi escrito, e entregue com entregar_revisao(\"{p.id}\", resposta).",
        "arquivos": {"pedido.md": str(pasta / "pedido.md")},
    }


def entregar_revisao(config: Config, projeto_id: str, resposta: str | dict) -> dict[str, Any]:
    p = Projeto.abrir(config, projeto_id)
    return _gravar_revisao(p, json.loads(_resposta_valida(resposta, ("veredito", "nota", "resumo", "pontos"))))


def _gravar_revisao(p: Projeto, dados: dict[str, Any]) -> dict[str, Any]:
    from .roteiro.converter import revisao_em_markdown

    pasta = p.pasta / "revisao"
    pasta.mkdir(exist_ok=True)
    (pasta / "revisao.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "revisao.md").write_text(revisao_em_markdown(p.estado.titulo, dados), encoding="utf-8")
    p.log.info("revisao", f"Revisão independente: {dados['veredito']}, nota {dados['nota']:g}, {len(dados['pontos'])} ponto(s).")
    return {"projeto": p.id, "situacao": "revisado", "veredito": dados["veredito"], "nota": dados["nota"],
            "pontos": len(dados["pontos"]), "o_que_fazer": "Mostre a revisão ao Julio; ele decide o que muda no roteiro.",
            "arquivos": {"revisao.md": str(pasta / "revisao.md")}}


def validar_padrao(config: Config, projeto_id: str) -> dict[str, Any]:
    """Confere o checklist item a item. Se algo falhar, para e mostra o quê."""
    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar("validacao")
    v = validar(p.roteiro(), config)
    (p.pasta / "validacao.md").write_text(v.relatorio(p.estado.titulo), encoding="utf-8")
    (p.pasta / "validacao.json").write_text(json.dumps(v.para_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    arquivos = ["validacao.md", "validacao.json"]
    if v.bloqueia:
        nomes = ", ".join(r.id for r in v.falhas)
        p.marcar("validacao", "parada", f"Parei: {len(v.falhas)} item(ns) falharam ({nomes}). Você decide.", arquivos)
        situacao = "parada"
    else:
        extra = f" {len(v.a_conferir)} para conferir." if v.a_conferir else ""
        p.marcar("validacao", "pronta", "Nenhum item falhou." + extra, arquivos)
        situacao = "pronta"
        if not v.a_conferir:
            p.aprovar("validacao", por="Studio (tudo OK)")
            situacao = "aprovada"
    return {
        "projeto": p.id,
        "situacao": situacao,
        "falhas": [{"id": r.id, "regra": r.regra, "detalhe": r.detalhe} for r in v.falhas],
        "conferir": [{"id": r.id, "regra": r.regra, "detalhe": r.detalhe} for r in v.a_conferir],
        "arquivos": {"validacao": str(p.pasta / "validacao.md")},
    }


def aprovar_etapa(config: Config, projeto_id: str, etapa: str, excecoes: list[str] | None = None,
                  motivo: str = "", por: str = "Julio") -> dict[str, Any]:
    p = Projeto.abrir(config, projeto_id)
    if etapa == "tudo":
        p.estado.aprovar_tudo = True
        p.salvar()
        p.log.info("projeto", f"{por} ligou 'aprovar tudo' neste projeto.")
        return {"projeto": p.id, "situacao": "aprovar_tudo_ligado", "etapa_atual": p.estado.etapa_atual()}
    p.aprovar(etapa, por=por, excecoes=excecoes, motivo=motivo)
    from . import cache

    extra: dict[str, Any] = {}
    if etapa == "personagens":
        extra["guardados_no_cache"] = cache.guardar_personagens(config, p)
    elif etapa == "cenas":
        extra["cenas_guardadas"] = cache.guardar_cenas(p)
    return {"projeto": p.id, "situacao": "aprovada", "etapa": etapa, "etapa_atual": p.estado.etapa_atual(), **extra}


def status_do_projeto(config: Config, projeto_id: str) -> dict[str, Any]:
    return Projeto.abrir(config, projeto_id).status()


def listar_projetos(config: Config) -> list[dict[str, Any]]:
    return listar(config)


def ler_arquivo_roteiro(caminho: str) -> str:
    arq = Path(caminho).expanduser()
    if not arq.exists():
        raise ErroRoteiro(f"Não achei o arquivo {arq}.", "Confira o caminho do roteiro.")
    return arq.read_text(encoding="utf-8")


# ----------------------------------------------------------------- narração e sincronia
ITENS_DE_TEMPO = ("payoff_3s", "conflito_15s", "cena_4s", "numero_12s", "virada_30_45", "duracao")


def preparar_narracao(config: Config, projeto_id: str, arquivo_audio: str, tratar_voz: bool = False,
                      velocidade: float | None = None, transcritor: "Transcritor | None" = None,
                      guia: bool = False) -> dict[str, Any]:
    """Importa a faixa anexada, transcreve, alinha ao roteiro e monta a sincronia das cenas."""
    import os
    import shutil

    from .narracao.alinhar import alinhar
    from .narracao.audio import importar, registrar_origem
    from .narracao.sincronia import cenas_em_texto, frases_reais, sincronizar
    from .narracao.transcrever import TranscritorHyperFrames

    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar("narracao")
    pad = config.padrao
    vel = pad.velocidade_narracao_anexada if velocidade is None else velocidade
    p.log.info("Narração", f"Importando {Path(arquivo_audio).name} (velocidade {vel:g}x"
                           f"{', com tratamento de voz' if tratar_voz else ''}).")
    roteiro = p.roteiro()
    pasta = p.pasta / "audio"
    nova = pasta / ".nova"  # só entra no lugar da atual depois de transcrita: se falhar, nada muda no projeto
    shutil.rmtree(nova, ignore_errors=True)
    try:
        audio = importar(Path(arquivo_audio), nova, velocidade=vel, tratar_voz=tratar_voz)
        p.log.info("Narração", f"Narração pronta: {audio.duracao_s:.2f}s. Transcrevendo para achar o tempo de cada palavra.")
        transcricao = (transcritor or TranscritorHyperFrames()).transcrever(audio.arquivo)
        al = alinhar(roteiro.parte_b.narracao, transcricao)
        sinc = sincronizar(al.palavras, pad.cena_max_s, pad.batida_min_s, pad.batida_max_s, pad.tela_final_s)
        registrar_origem(nova, audio.bruta, guia)
        for arq in [a for a in nova.iterdir() if a.is_file()]:
            os.replace(arq, pasta / arq.name)
    finally:
        shutil.rmtree(nova, ignore_errors=True)
    (pasta / "palavras.json").write_text(json.dumps(al.para_json(), ensure_ascii=False, indent=0), encoding="utf-8")
    (pasta / "sincronia.json").write_text(json.dumps(sinc.para_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    texto_cenas = cenas_em_texto(sinc)
    if al.divergencias:
        texto_cenas += "\nDiferenças entre o roteiro e o áudio (a legenda usa a grafia do roteiro):\n"
        texto_cenas += "".join(f"- {d}\n" for d in al.divergencias)
    (pasta / "cenas.txt").write_text(texto_cenas, encoding="utf-8")

    v = validar(roteiro, config, tempos=frases_reais(al.palavras), tempos_reais=True)
    de_tempo = [r for r in v.resultados if r.id in ITENS_DE_TEMPO]
    excecoes = set(p.estado.etapas["validacao"].excecoes)
    falhas = [r for r in de_tempo if r.status.value == "FALHOU" and r.id not in excecoes]
    linhas = ["# Conferência com os tempos reais da narração", "", "| Situação | Regra | Detalhe |", "|---|---|---|"]
    for r in de_tempo:
        sit = r.status.value + (" (exceção aprovada)" if r.id in excecoes and r.status.value == "FALHOU" else "")
        linhas.append(f"| {sit} | {r.regra} | {r.detalhe.replace('|', '/')} |")
    (pasta / "conferencia-tempos.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")

    arquivos = ["audio/narracao.wav", "audio/palavras.json", "audio/sincronia.json", "audio/cenas.txt",
                "audio/conferencia-tempos.md"]
    problemas = [f"{r.id}: {r.detalhe}" for r in falhas]
    if al.taxa < 0.6:
        problemas.insert(0, f"só {al.taxa:.0%} das palavras do roteiro foram achadas no áudio: "
                            "a narração gravada parece ser de outro texto")
    if problemas:
        p.marcar("narracao", "parada", "Parei: " + " | ".join(problemas), arquivos)
        situacao = "parada"
    elif sinc.avisos or al.divergencias:
        p.marcar("narracao", "pronta", f"{len(sinc.cenas)} cenas sincronizadas; confira os avisos em audio/cenas.txt.",
                 arquivos)
        situacao = "pronta"
    else:
        p.marcar("narracao", "pronta", f"{len(sinc.cenas)} cenas sincronizadas, sem avisos.", arquivos)
        p.aprovar("narracao", por="Studio (tudo OK)")
        situacao = "aprovada"
    return {
        "projeto": p.id,
        "situacao": situacao,
        "narracao_s": sinc.audio_s,
        "video_s": sinc.total_s,
        "cenas": len(sinc.cenas),
        "palavras_alinhadas": f"{al.taxa:.0%}",
        "divergencias": al.divergencias,
        "avisos": sinc.avisos,
        "problemas": problemas,
        "arquivos": {a: str(p.pasta / a) for a in arquivos},
    }



def narracao_guia(config: Config, projeto_id: str, ritmo: float = 1.26, falar: Any = None) -> dict[str, Any]:
    """Narração provisória com a voz do computador, para ver o vídeo inteiro antes da gravação do Julio.

    Nunca é aprovada sozinha: a voz que vai para o ar é a dele.
    """
    from .narracao.audio import narracao_e_guia
    from .narracao.voz_guia import gravar_voz_guia

    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar("narracao")
    if (p.pasta / "audio" / "narracao.wav").exists() and not narracao_e_guia(p.pasta / "audio"):
        raise ErroStudio("Este projeto já tem uma narração sua.", "Não troquei por voz de computador. Para refazer, mande outra gravação.")
    (p.pasta / "audio").mkdir(parents=True, exist_ok=True)
    wav, palavras = (falar or gravar_voz_guia)(p.roteiro().parte_b.narracao, p.pasta / "audio", ritmo)

    class _Tempos:
        def transcrever(self, _: Path) -> list[dict]:
            return palavras

    r = preparar_narracao(config, projeto_id, str(wav), velocidade=1.0, transcritor=_Tempos(), guia=True)
    if r["situacao"] == "aprovada":
        Projeto.abrir(config, projeto_id).marcar("narracao", "pronta", "VOZ-GUIA (provisória). Aprove só para ver o rascunho; troque pela sua "
                                                 "gravação antes de publicar.", list(r["arquivos"]))
        r["situacao"] = "pronta"
    r["voz_guia"] = True
    return r


# ------------------------------------------------------------------ desenho (personagens e cenas)
# Dois jeitos de desenhar, escolhidos em [geracao] provedor_desenho:
# - "assinatura" (padrão): o Claude do plano do Julio (Claude Code/Desktop) desenha. O Studio entrega o pedido
#   pelo MCP (gerar_personagens / gerar_cenas), recebe a resposta (entregar_personagens / entregar_cenas),
#   confere, monta a ficha/folha e devolve a imagem para o Claude olhar. Sem custo extra.
# - "api": o Studio chama a API da Anthropic sozinho (precisa de chave; cobra por uso).

ETAPAS_DESENHO = ("personagens", "cenas")


def _pedido_em_texto(pedido: Any) -> str:
    return "\n\n---\n\n".join([*pedido.fixo, "PEDIDO\n\n" + pedido.mensagem])


def pedido_de_desenho(config: Config, projeto_id: str, etapa: str, formato: str = "reels") -> dict[str, Any]:
    from .desenho.cenas import pasta_do_formato, pedido_cenas
    from .desenho.personagens import pedido_personagens

    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar(etapa)
    pasta = pasta_do_formato(p, formato) if etapa == "cenas" else p.pasta / etapa
    pasta.mkdir(parents=True, exist_ok=True)
    if etapa == "personagens":
        pedido, numero = pedido_personagens(config, p)
        (pasta / "numero.txt").write_text(str(numero), encoding="utf-8")
    else:
        pedido = pedido_cenas(config, p, formato=formato)
    texto = _pedido_em_texto(pedido)
    (pasta / "pedido.md").write_text(texto, encoding="utf-8")
    (pasta / "formato.json").write_text(json.dumps(pedido.esquema, ensure_ascii=False, indent=1), encoding="utf-8")
    return {
        "projeto": p.id,
        "situacao": "aguardando_desenho",
        "etapa": etapa,
        "formato": formato,
        "instrucoes": texto,
        "formato_da_resposta": pedido.esquema,
        "como_entregar": f"Escreva a resposta como um JSON nesse formato e chame entregar_{etapa}(projeto, resposta"
                         + (f', formato="{formato}"' if formato != "reels" else "") + "). "
                         "O Studio confere, desenha e devolve a imagem para você olhar e corrigir.",
        "arquivos": {"pedido.md": str(pasta / "pedido.md")},
    }


def _resposta_valida(resposta: str | dict, esquema_obrigatorio: tuple[str, ...]) -> str:
    if isinstance(resposta, dict):
        dados = resposta
    else:
        try:
            dados = json.loads(resposta)
        except json.JSONDecodeError as e:
            raise ErroStudio("A resposta não é um JSON válido.", f"Corrija o JSON (erro na linha {e.lineno}) e entregue de novo.") from e
    faltando = [k for k in esquema_obrigatorio if k not in dados]
    if faltando:
        raise ErroStudio(f"Faltam campos na resposta: {', '.join(faltando)}.", "Siga o formato_da_resposta do pedido.")
    return json.dumps(dados, ensure_ascii=False)


def _contar_tentativa(pasta: Path) -> int:
    arq = pasta / "tentativas.txt"
    n = int(arq.read_text() or 0) + 1 if arq.exists() else 1
    arq.write_text(str(n), encoding="utf-8")
    return n


def entregar_desenho(config: Config, projeto_id: str, etapa: str, resposta: str | dict,
                     formato: str = "reels") -> dict[str, Any]:
    """Recebe o desenho do Claude da assinatura, confere, monta a imagem e diz o que corrigir."""
    from .desenho.cenas import gerar_cenas as _cenas
    from .desenho.cenas import pasta_do_formato
    from .desenho.personagens import gerar_personagens as _pers
    from .desenho.rasterizar import ErroRasterizar, para_png
    from .ia import ClienteGravado

    from .desenho.cenas import normalizar_formato

    p = Projeto.abrir(config, projeto_id)
    formato = normalizar_formato(p, formato)
    pasta = pasta_do_formato(p, formato) if etapa == "cenas" else p.pasta / etapa
    pasta.mkdir(parents=True, exist_ok=True)
    limite = max(1, config.geracao.max_regeracoes_por_cena)
    tentativa = _contar_tentativa(pasta)
    if etapa == "personagens":
        texto = _resposta_valida(resposta, ("personagens", "codigo"))
        numero_arq = pasta / "numero.txt"
        numero = int(numero_arq.read_text()) if numero_arq.exists() else None
        r = _pers(config, p, ClienteGravado([texto]), numero=numero, conferir_visual=False, limite=1)
        origem, imagem, tam = pasta / "ficha.svg", pasta / "ficha.png", (None, None)
    else:
        texto = _resposta_valida(resposta, ("cenas",))
        r = _cenas(config, p, ClienteGravado([texto]), conferir_visual=False, limite=1, formato=formato, entrega=True)
        origem, imagem = pasta / "folha.html", pasta / "folha.png"
        medida = pasta / "folha.json"
        tam = tuple(json.loads(medida.read_text())) if medida.exists() else (None, None)
    p = Projeto.abrir(config, projeto_id)
    e = p.estado.etapas[etapa]
    png = None
    if origem.exists():
        try:
            png = str(para_png(origem, imagem, *tam))
        except ErroRasterizar as erro:
            p.log.aviso(etapa, erro.mensagem)
    if r.problemas:
        if tentativa >= limite:
            o_que_fazer = (f"Foram {tentativa} tentativas (limite {limite}). Pare e mostre os problemas ao Julio; "
                           "ele decide se aceita assim ou se você tenta de novo.")
        elif etapa == "cenas" and getattr(r, "refazer", None):
            o_que_fazer = (f"Refaça só as cenas {r.refazer} (instruções em 'instrucoes', também em cenas/pedido.md) e "
                           "chame entregar_cenas com só essas cenas; as outras já passaram e ficam como estão.")
        else:
            o_que_fazer = "Corrija os problemas e chame entregar_" + etapa + " de novo com a resposta inteira."
    elif formato != "reels":
        o_que_fazer = ("Olhe a imagem: cada cena tem que ser a mesma cena aprovada no 9:16, recomposta no quadro novo. "
                       "Se estiver certo, o formato entra sozinho na montagem do vídeo (montar_video).")
    else:
        o_que_fazer = ("Olhe a imagem com atenção (padrão do canal, traços dos personagens, objeto central, título na "
                       "área segura, nada na faixa da legenda). Se achar problema, corrija e entregue de novo. "
                       "Se estiver certo, mostre a imagem ao Julio e espere o OK dele para aprovar_etapa.")
    return {
        "projeto": p.id,
        "situacao": "corrigir" if r.problemas else "conferir_imagem",
        "etapa": etapa,
        "tentativa": tentativa,
        "limite": limite,
        "problemas": r.problemas,
        "o_que_fazer": o_que_fazer,
        **({"instrucoes": (pasta / "pedido.md").read_text(encoding="utf-8")}
           if etapa == "cenas" and r.problemas and getattr(r, "refazer", None) and (pasta / "pedido.md").exists() else {}),
        "imagem": png,
        "arquivos": ({Path(a).name: str(p.pasta / a) for a in e.arquivos} if formato == "reels" else
                     {n: str(pasta / n) for n in ("folha.png", "build.py") if (pasta / n).exists()}),
    }


def gerar_personagens(config: Config, projeto_id: str, cliente: Any = None, numero: int | None = None,
                      conferir_visual: bool = True) -> dict[str, Any]:
    """Etapa 3. Na assinatura, devolve o pedido para o Claude desenhar; na API, faz tudo sozinho."""
    from .desenho.personagens import gerar_personagens as _gerar
    from .ia import criar_cliente

    if cliente is None and config.geracao.provedor_desenho != "api":
        return pedido_de_desenho(config, projeto_id, "personagens")
    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar("personagens")
    cliente = cliente or criar_cliente(config, p.pasta / "cache" / "ia")
    r = _gerar(config, p, cliente, numero=numero, conferir_visual=conferir_visual)
    e = p.estado.etapas["personagens"]
    return {
        "projeto": p.id,
        "situacao": e.situacao,
        "mensagem": e.mensagem,
        "personagens": [{"nome": f.nome, "funcao": f.funcao, "do_kit": f.reusado, "tracos": f.tracos} for f in r.personagens],
        "tentativas": r.tentativas,
        "problemas": r.problemas,
        "custo_usd": r.custo_usd,
        "arquivos": {Path(a).name: str(p.pasta / a) for a in e.arquivos},
    }


def gerar_cenas(config: Config, projeto_id: str, cliente: Any = None, conferir_visual: bool = True,
                moldes: bool = False, formato: str = "reels") -> dict[str, Any]:
    """Etapa 4. Na assinatura, devolve o pedido para o Claude desenhar; na API, faz tudo sozinho.

    moldes=True: monta um rascunho só com os moldes locais (sem IA, sem custo), que passa pelas mesmas conferências.
    """
    from .desenho.cenas import gerar_cenas as _gerar
    from .ia import criar_cliente

    from .cache import cenas_reaproveitaveis
    from .desenho.cenas import preparar_cenas
    from .desenho.kit import Kit
    from .ia import ClienteGravado

    from .desenho.cenas import normalizar_formato

    p = Projeto.abrir(config, projeto_id)
    p.pode_comecar("cenas")
    formato = normalizar_formato(p, formato)
    ctx = preparar_cenas(config, p, Kit(config.pastas.kit), formato)
    from .cache import assinatura_roteiro

    reuso, refazer = cenas_reaproveitaveis(ctx.pasta, ctx.cortes, assinatura_roteiro(p))
    limite = None
    if reuso is not None and not refazer:  # tudo já aprovado: confere de novo sem pedir desenho
        cliente = ClienteGravado([])
    elif moldes:
        from .desenho.moldes import rascunho_por_moldes

        a = p.roteiro().parte_a
        resp = rascunho_por_moldes(ctx.cortes, ctx.personagens.get("personagens", []), a.titulo_tela or p.roteiro().titulo,
                                   a.palavras_laranja, a.objeto_central)
        cliente, conferir_visual, limite = ClienteGravado([json.dumps(resp, ensure_ascii=False)]), False, 1
        p.log.info("cenas", "Rascunho pelos moldes locais (sem IA).")
    elif cliente is None and config.geracao.provedor_desenho != "api":
        return pedido_de_desenho(config, projeto_id, "cenas", formato)
    cliente = cliente or criar_cliente(config, p.pasta / "cache" / "ia")
    r = _gerar(config, p, cliente, conferir_visual=conferir_visual, limite=limite, formato=formato)
    p = Projeto.abrir(config, projeto_id)
    png, pagina = ctx.pasta / "folha.png", ctx.pasta / "folha.html"
    if pagina.exists() and (ctx.pasta / "folha.json").exists() and not (png.exists() and png.stat().st_mtime >= pagina.stat().st_mtime):
        from .desenho.rasterizar import ErroRasterizar, para_png  # sem a conferência da IA ninguém desenhou a folha

        try:
            para_png(pagina, png, *json.loads((ctx.pasta / "folha.json").read_text()))
        except ErroRasterizar as erro:
            p.log.aviso("cenas", erro.mensagem)
    e = p.estado.etapas["cenas"]
    if formato != "reels":
        return {"projeto": p.id, "formato": formato, "situacao": "corrigir" if r.problemas else "pronto",
                "cortes": len(r.cortes), "tentativas": r.tentativas, "problemas": r.problemas, "custo_usd": r.custo_usd,
                "arquivos": {n: str(ctx.pasta / n) for n in ("folha.png", "folha.html", "build.py") if (ctx.pasta / n).exists()}}
    return {
        "projeto": p.id,
        "situacao": e.situacao,
        "mensagem": e.mensagem,
        "cortes": len(r.cortes),
        "tentativas": r.tentativas,
        "problemas": r.problemas,
        "custo_usd": r.custo_usd,
        "arquivos": {Path(a).name: str(p.pasta / a) for a in e.arquivos},
    }


def _resposta_video(p: Projeto, r: Any) -> dict[str, Any]:
    e = p.estado.etapas["video"]
    return {
        "projeto": p.id,
        "situacao": e.situacao,
        "mensagem": e.mensagem,
        "duracao_s": r.duracao_s,
        "lufs": r.lufs_final,
        "qualidade": r.qualidade,
        "avisos": r.avisos,
        "arquivos": {"final": r.final, "so_narracao": r.so_narracao, "leve": r.leve, "capa": r.capa},
        "outros_formatos": r.outros_formatos,
        "folha_movimento": r.folha_movimento,
        "imagem": r.folha_movimento if r.folha_movimento.endswith(".png") else None,
        "o_que_fazer": "Olhe a folha de movimento (começo, meio e fim de cada cena): nada pode sair do quadro, cobrir rosto "
                       "ou texto no caminho. Mostre ao Julio o que achar e espere o OK dele.",
    }


def montar_video(config: Config, projeto_id: str, musica: str | None = None, render: Any = None) -> dict[str, Any]:
    """Etapa 6: monta a composição, renderiza no Mac, faz o som, tira capa e versão leve e confere o vídeo pronto."""
    from .montagem.montar import montar_video as _montar

    p = Projeto.abrir(config, projeto_id)
    return _resposta_video(p, _montar(config, p, musica=musica, **({"render": render} if render else {})))


def refazer_som(config: Config, projeto_id: str, musica: str | None = None) -> dict[str, Any]:
    """Refaz só o som (música, efeitos, volume) do vídeo já renderizado."""
    from .montagem.montar import refazer_som as _refazer

    p = Projeto.abrir(config, projeto_id)
    return _resposta_video(p, _refazer(config, p, musica))


def previa_video(config: Config, projeto_id: str, inicio_s: float | None = None, fim_s: float | None = None,
                 render: Any = None) -> dict[str, Any]:
    """Prévia rápida (qualidade de rascunho) para olhar o movimento antes do render final."""
    from .montagem.montar import montar_previa

    p = Projeto.abrir(config, projeto_id)
    r = montar_previa(config, p, inicio_s, fim_s, **({"render": render} if render else {}))
    return {"projeto": p.id, "situacao": "previa", "imagem": r["folha"] if r["folha"].endswith(".png") else None,
            "o_que_fazer": "É rascunho: serve para conferir o movimento. O vídeo final sai com montar_video.", **r}


def sonorizar_arquivo(config: Config, video: str, musica: str, volume: float | None = None) -> dict[str, Any]:
    """Som novo para um vídeo pronto fora do Studio (precisa ser a versão só com narração). O original não muda."""
    from .montagem.audio_final import medir_som, mixar, pausas_do_audio

    origem, trilha = Path(video).expanduser(), Path(musica).expanduser()
    if not origem.exists():
        raise ErroStudio(f"Não achei o vídeo {origem}.", "Confira o caminho.")
    saida = origem.with_name(origem.stem.removesuffix("-so-narracao") + "-som-novo.mp4")
    if saida.exists():
        raise ErroStudio(f"Já existe {saida.name}.", "Renomeie ou apague esse arquivo antes de gerar outro.")
    mixar(origem, trilha, saida, volume=config.padrao.volume_musica if volume is None else volume, som=config.som,
          palavras=pausas_do_audio(origem, config.som.pausa_min_s))
    som = medir_som(saida)
    return {"situacao": "pronto", "lufs": som["lufs"], "pico_db": som["pico"], "arquivos": {"video": str(saida)}}


# ------------------------------------------------------------------ aberturas, desempenho e produção
def opcoes_de_abertura(config: Config, projeto_id: str, cliente: Any = None) -> dict[str, Any]:
    """Três aberturas e capas para o mesmo roteiro. Na assinatura devolve o pedido; na API faz sozinho."""
    from .desempenho import pistas_em_texto
    from .roteiro.aberturas import pedido_aberturas

    p = Projeto.abrir(config, projeto_id)
    pedido = pedido_aberturas(p.roteiro(), pistas_em_texto(config))
    pasta = p.pasta / "aberturas"
    pasta.mkdir(exist_ok=True)
    if cliente is not None or config.geracao.provedor_desenho == "api":
        from .ia import criar_cliente

        cliente = cliente or criar_cliente(config, p.pasta / "cache" / "ia")
        return entregar_aberturas(config, projeto_id, cliente.pedir(pedido).json())
    instrucoes = _pedido_em_texto(pedido)
    (pasta / "pedido.md").write_text(instrucoes, encoding="utf-8")
    return {"projeto": p.id, "situacao": "aguardando_aberturas", "instrucoes": instrucoes, "formato_da_resposta": pedido.esquema,
            "como_entregar": f"Escreva as 3 opções nesse formato e chame entregar_aberturas(\"{p.id}\", resposta).",
            "arquivos": {"pedido.md": str(pasta / "pedido.md")}}


def entregar_aberturas(config: Config, projeto_id: str, resposta: str | dict) -> dict[str, Any]:
    from .roteiro.aberturas import ESQUEMA, desenhar_capas, em_markdown, medir_opcao

    p = Projeto.abrir(config, projeto_id)
    opcoes = json.loads(_resposta_valida(resposta, ("opcoes",)))["opcoes"]
    campos = ESQUEMA["properties"]["opcoes"]["items"]["required"]
    if not opcoes or not all(isinstance(o, dict) and all(o.get(c) for c in campos) for o in opcoes):
        raise ErroStudio("Alguma opção de abertura veio incompleta.", f"Cada opção precisa de: {', '.join(campos)}.")
    for o in opcoes:
        o["problemas"] = medir_opcao(o, config.padrao.palavras_por_segundo)
    pasta = p.pasta / "aberturas"
    pasta.mkdir(exist_ok=True)
    (pasta / "opcoes.json").write_text(json.dumps(opcoes, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "aberturas.md").write_text(em_markdown(p.roteiro(), opcoes), encoding="utf-8")
    capas = None
    try:
        capas = desenhar_capas(config, p, opcoes)
    except ErroStudio as e:  # sem o desenho das capas as opções em texto continuam valendo
        p.log.aviso("aberturas", e.mensagem)
    p.log.info("aberturas", f"{len(opcoes)} opções de abertura" + (", com as capas desenhadas." if capas else "."))
    return {"projeto": p.id, "situacao": "escolher", "imagem": capas,
            "opcoes": [{"numero": k, **o} for k, o in enumerate(opcoes, 1)],
            "o_que_fazer": "Mostre as opções ao Julio. Só depois da escolha dele: escolher_abertura(projeto, numero).",
            "arquivos": {"aberturas.md": str(pasta / "aberturas.md"), **({"capas.png": capas} if capas else {})}}


def escolher_abertura(config: Config, projeto_id: str, numero: int) -> dict[str, Any]:
    """Aplica a opção no roteiro, que volta a esperar o OK e a validação. Só antes da narração gravada."""
    from .roteiro.aberturas import aplicar_opcao

    p = Projeto.abrir(config, projeto_id)
    arq = p.pasta / "aberturas" / "opcoes.json"
    if not arq.exists():
        raise ErroStudio("Este projeto ainda não tem opções de abertura.", f"Gere com: fos aberturas {p.id}")
    opcoes = json.loads(arq.read_text(encoding="utf-8"))
    if not 1 <= numero <= len(opcoes):
        raise ErroStudio(f"Não existe a opção {numero}.", f"Escolha de 1 a {len(opcoes)}.")
    if p.estado.etapas["narracao"].situacao != "pendente" or p.estado.etapas["cenas"].situacao != "pendente":
        raise ErroStudio("A narração ou as cenas já foram feitas com a abertura atual.",
                         "Trocar a primeira frase agora pede gravar de novo; crie um projeto novo com a abertura escolhida.")
    r = p.roteiro()
    aplicar_opcao(r, opcoes[numero - 1])
    p.salvar_roteiro(r)
    p.marcar("validacao", "pendente", "A abertura mudou: aprove o roteiro e valide de novo.", [])
    p.log.info("aberturas", f"Opção {numero} aplicada no roteiro.")
    return {"projeto": p.id, "situacao": "aguardando_aprovacao",
            "proximo_passo": "Conferir roteiro.md, aprovar o roteiro e validar de novo.", "arquivos": {"roteiro": str(p.pasta / "roteiro.md")}}


def desempenho(config: Config, arquivo: str | None = None) -> dict[str, Any]:
    """Importa os números dos posts (se vier um CSV) e refaz os aprendizados."""
    from .desempenho import analisar, importar_csv

    importado = importar_csv(config, arquivo) if arquivo else {}
    return {**analisar(config), **({"importados": importado["lidos"]} if importado else {})}


def produzir(config: Config, projeto_id: str, audio: str | None = None, musica: str | None = None, moldes: bool = False,
             tratar_voz: bool = False, transcritor: "Transcritor | None" = None, render: Any = None) -> dict[str, Any]:
    """Anda sozinho tudo o que der: faz cada etapa pronta para rodar e para onde precisa do Julio ou de um desenho.

    Nunca aprova por conta própria: só segue direto se o projeto estiver em 'aprovar tudo' (fos aprovar X tudo).
    """
    from .narracao.audio import gravacao_ja_usada, narracao_e_guia

    feito: list[str] = []

    def parar(motivo: str, passo: str, **extra: Any) -> dict[str, Any]:
        return {"projeto": projeto_id, "situacao": "parou", "feito": feito, "motivo": motivo, "proximo_passo": passo, **extra}

    for etapa in ("roteiro", "validacao", "narracao", "personagens", "cenas", "video", "pacote"):
        p = Projeto.abrir(config, projeto_id)
        sit = p.estado.etapas[etapa].situacao
        if etapa == "narracao" and audio and sit != "pendente" and not gravacao_ja_usada(p.pasta / "audio", Path(audio).expanduser()):
            sit = "pendente"  # veio outra gravação: entra no lugar da atual (a voz-guia, por exemplo)
        if sit == "aprovada":
            continue
        r: dict[str, Any] = {}
        if sit in ("pendente", "reprovada") and etapa != "roteiro":
            if etapa == "validacao":
                validar_padrao(config, projeto_id)
            elif etapa == "narracao":
                if not audio:
                    return parar("Falta a sua gravação da narração.", f"fos produzir {p.id} --audio narracao.m4a")
                preparar_narracao(config, projeto_id, audio, tratar_voz, transcritor=transcritor)
            elif etapa == "personagens":
                r = gerar_personagens(config, projeto_id)
            elif etapa == "cenas":
                r = gerar_cenas(config, projeto_id, moldes=moldes)
            elif etapa == "video":
                montar_video(config, projeto_id, musica, render)
            else:
                from .pacote import gerar_pacote

                gerar_pacote(p)
            if r.get("situacao") == "aguardando_desenho":
                return parar(f"A etapa '{etapa}' espera o desenho do Claude.", r["como_entregar"], pedido=r["arquivos"]["pedido.md"])
            feito.append(etapa)
            p = Projeto.abrir(config, projeto_id)
            sit = p.estado.etapas[etapa].situacao
        if sit == "aprovada":
            continue
        if sit == "pronta" and p.estado.aprovar_tudo:
            aprovar_etapa(config, projeto_id, etapa, por="aprovar tudo")
            continue
        if etapa == "pacote" and sit == "pronta":
            break
        e = p.estado.etapas[etapa]
        return parar(e.mensagem or f"A etapa '{etapa}' espera o seu OK.",
                     f"Confira e aprove: fos aprovar {p.id} {etapa}" if sit == "pronta" else "Veja o motivo e decida.",
                     etapa=etapa, arquivos=[str(p.pasta / a) for a in e.arquivos])
    guia = narracao_e_guia(Projeto.abrir(config, projeto_id).pasta / "audio")
    return {"projeto": projeto_id, "situacao": "pronto", "feito": feito,
            "proximo_passo": f"Rascunho com VOZ-GUIA: não poste. Troque pela sua gravação: fos produzir {projeto_id} --audio narracao.m4a"
            if guia else "Pacote pronto para você postar."}
