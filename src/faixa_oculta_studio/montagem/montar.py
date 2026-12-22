"""Etapa 6: montar e renderizar o vídeo no Mac.

1. Monta a pasta da composição como os vídeos do kit (video-NN): build.py e personagens aprovados, narração e
   palavras da legenda em assets/, e um atalho 'kit' ao lado (o build carrega o kit por ../kit, sem copiar).
2. Roda o build.py (gera compositions/ e index.html, com a legenda palavra por palavra).
3. Renderiza com o HyperFrames em 4K e reduz para 1080x1920 (desenho vetorial sai nítido): versão só narração.
4. Mesa de som: música-tema por baixo (volume do roteiro, subida no payoff falado, mais alta nas pausas e na tela
   final), efeitos próprios e volume final certo: versão final.
5. Tira a capa (primeiro quadro = thumbnail) e a versão leve (< 10 MB).
6. Confere o vídeo pronto (qualidade.md e a folha de movimento).
Render que não mudou é reaproveitado; `refazer_som` troca só o som, sem renderizar.
Nada é postado; a etapa fica 'pronta' esperando o OK do Julio.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..config import Config
from ..desenho.kit import pecas_studio
from ..erros import ErroProjeto, ErroStudio
from ..narracao.audio import _ffmpeg, _rodar, duracao
from ..projeto import Projeto, slug
from .audio_final import achar_subidas, medir_som, mixar
from .efeitos import gravar_efeitos, planejar_efeitos
from .qualidade import conferir_video
from .render import FORMATOS, render_com_cache, render_hyperframes, render_previa, versao_leve
from .vida import aplicar_vida

EXTENSOES_MUSICA = (".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg")


@dataclass
class ResultadoVideo:
    final: str = ""
    so_narracao: str = ""
    leve: str = ""
    capa: str = ""
    duracao_s: float = 0.0
    lufs_final: float | None = None
    avisos: list[str] = field(default_factory=list)
    outros_formatos: dict[str, str] = field(default_factory=dict)  # módulo 6: formato -> vídeo final
    renders: dict[str, str] = field(default_factory=dict)  # formato -> versão só narração (base para refazer o som)
    qualidade: dict[str, Any] = field(default_factory=dict)  # OK/AVISO/PROBLEMA do vídeo principal
    folha_movimento: str = ""


def achar_musica(projeto: Projeto, caminho: str | None) -> Path | None:
    if caminho:
        p = Path(caminho).expanduser()
        if not p.exists():
            raise ErroProjeto(f"Não achei a música em {p}.", "Confira o caminho do arquivo da música-tema.")
        return p
    for ext in EXTENSOES_MUSICA:
        p = projeto.pasta / f"musica{ext}"
        if p.exists():
            return p
    return None


def preparar_composicao(config: Config, projeto: Projeto, formato: str = "reels") -> Path:
    """Cria video/composicao (a pasta que o HyperFrames renderiza) e roda o build.py.

    Outros formatos: video/composicao-<formato>, com o build recomposto de cenas/formatos/<formato>.
    """
    from ..desenho.cenas import pasta_do_formato
    from ..desenho.formatos import LAYOUTS, ajustar_legendas

    from ..perfil_longo import formato_principal

    quadro = formato_principal(projeto.roteiro()) if formato == "reels" else formato  # "reels" = formato principal
    base = projeto.pasta / "video"
    pasta = base / ("composicao" if formato == "reels" else f"composicao-{formato}")
    (pasta / "assets").mkdir(parents=True, exist_ok=True)
    (pasta / "compositions").mkdir(exist_ok=True)
    atalho = base / "kit"
    if not atalho.exists():
        os.symlink(Path(config.pastas.kit).expanduser(), atalho, target_is_directory=True)
    build = pasta_do_formato(projeto, formato) / "build.py"
    if not build.exists():
        raise ErroProjeto("Não achei o build.py das cenas" + (f" no formato {formato}." if formato != "reels" else "."),
                          "Gere e aprove as cenas antes de montar o vídeo." if formato == "reels"
                          else f"Gere as cenas desse formato: fos cenas {projeto.id} --formato {formato}")
    shutil.copyfile(build, pasta / "build.py")
    for arq in (projeto.pasta / "personagens").glob("personagens*.py"):
        shutil.copyfile(arq, pasta / arq.name)
    for nome, codigo in pecas_studio().items():  # peças do Studio (rosto em três-quartos)
        (pasta / nome).write_text(codigo, encoding="utf-8")
    for nome in ("narracao.wav", "palavras.json"):
        origem = projeto.pasta / "audio" / nome
        if not origem.exists():
            raise ErroProjeto(f"Falta audio/{nome}.", "Mande a narração antes de montar o vídeo.")
        shutil.copyfile(origem, pasta / "assets" / nome)
    kit = Path(config.pastas.kit).expanduser()
    for nome in ("hyperframes.json", "package.json"):
        if (kit / nome).exists():
            shutil.copyfile(kit / nome, pasta / nome)
    (pasta / "meta.json").write_text(json.dumps({"id": projeto.id, "name": projeto.id}), encoding="utf-8")
    projeto.log.info("video", rodar_build(pasta))
    ajustar_legendas(pasta, LAYOUTS[quadro])
    if config.geracao.vida:
        n = aplicar_vida(pasta, ler_cortes(projeto))
        if n:
            projeto.log.info("video", f"Câmera lenta e piscadas em {n} cena(s).")
    return pasta


def ler_cortes(projeto: Projeto) -> list[dict[str, Any]]:
    """Os cortes das cenas aprovadas (índice, início, fim, texto e tipo)."""
    arq = projeto.pasta / "cenas" / "cenas.json"
    return json.loads(arq.read_text(encoding="utf-8")).get("cortes", []) if arq.exists() else []


def rodar_build(pasta: Path, dica: str = "Refaça as cenas (gerar_cenas) e aprove de novo.") -> str:
    """Roda o build.py da composição (gera compositions/ e index.html) e devolve a última linha que ele imprimiu."""
    r = subprocess.run([sys.executable, "build.py"], cwd=pasta, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not (pasta / "index.html").exists():
        ultima = ((r.stderr or r.stdout).strip().splitlines() or ["sem detalhes"])[-1]
        raise ErroStudio(f"O build.py das cenas não rodou: {ultima}", dica)
    return (r.stdout.strip().splitlines() or ["composição montada"])[-1]


def capa(video: Path, saida: Path) -> Path:
    _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-frames:v", "1", str(saida)],
           "tirar a capa")
    return saida


def _som_e_entrega(config: Config, projeto: Projeto, r: ResultadoVideo, trilha: Path | None, nome: str) -> ResultadoVideo:
    """A partir dos renders só narração (r.renders): mixagem, capa, versão leve, conferência e estado da etapa."""
    from ..perfil_longo import eh_longo, formato_principal

    roteiro = projeto.roteiro()
    pasta_video = projeto.pasta / "video"
    principal = formato_principal(roteiro)
    sinc = json.loads((projeto.pasta / "audio" / "sincronia.json").read_text(encoding="utf-8"))
    cortes = ler_cortes(projeto)
    som = config.som
    so_narracao = Path(r.renders[principal])
    r.so_narracao, r.duracao_s = str(so_narracao), round(duracao(so_narracao), 2)
    mix: dict[str, Any] | None = None
    if trilha is None:
        r.avisos.append("Sem música-tema: ponha o arquivo como musica.mp3 na pasta do projeto (ou passe o caminho) "
                        f"e rode fos som {projeto.id} (não renderiza de novo). Por enquanto só existe a versão com narração.")
    else:
        volume = roteiro.parte_a.volume_musica if roteiro.parte_a.volume_musica is not None else config.padrao.volume_musica
        palavras = json.loads((projeto.pasta / "audio" / "palavras.json").read_text(encoding="utf-8"))
        frases = sinc.get("frases") or [c for c in sinc["cenas"] if c.get("texto")]
        subidas = achar_subidas(roteiro, float(sinc["audio_s"]), config.padrao.subida_musica_s, frases)
        if roteiro.parte_a.subida_musica and not subidas:
            r.avisos.append(f"Não achei onde subir a música ('{roteiro.parte_a.subida_musica}'); ficou no volume {volume}.")
        efeitos = None
        arq_plano = pasta_video / "efeitos.json"
        arq_plano.unlink(missing_ok=True)
        if som.efeitos and cortes:
            estado = projeto.pasta / "cenas" / "estado.json"
            blocos = json.loads(estado.read_text(encoding="utf-8")).get("blocos", {}) if estado.exists() else {}
            plano = planejar_efeitos(cortes, blocos, [c["inicio_s"] for c in sinc["cenas"]], subidas)
            arq_plano.write_text(json.dumps([asdict(e) for e in plano], ensure_ascii=False, indent=1), encoding="utf-8")
            if plano:
                efeitos = gravar_efeitos(plano, r.duracao_s, pasta_video / "efeitos.wav", som.volume_efeitos)
            projeto.log.info("video", f"{len(plano)} efeito(s) sonoro(s) próprios no lugar.")
        mix = dict(volume=volume, subidas=subidas, palavras=palavras, efeitos=efeitos, som=som)
    finais: dict[str, Path] = {}
    for f, so in r.renders.items():
        sufixo = "" if f == principal else f"-{f}"
        finais[f] = mixar(Path(so), trilha, pasta_video / f"{nome}{sufixo}.mp4", **mix) if mix else Path(so)
        if f != principal:
            capa(finais[f], pasta_video / f"capa-{f}.png")
            r.outros_formatos[f] = str(finais[f])
    final = finais[principal]
    r.final = str(final)
    r.capa = str(capa(final, pasta_video / "capa.png"))
    # YouTube longo sobe o arquivo completo; a versão < 10 MB é só para o navegador
    r.leve = "" if eh_longo(roteiro) else str(versao_leve(final, pasta_video / "leve" / f"{nome}.mp4"))
    for f, video in finais.items():
        q = conferir_video(video, cortes, pasta_video / "qualidade" / f, float(sinc["total_s"]),
                           (FORMATOS[f].largura, FORMATOS[f].altura), som.lufs, com_musica=mix is not None)
        ruins = [f"{p['item']}: {p['detalhe']}" for p in q["pontos"] if p["situacao"] != "OK"]
        r.avisos += [x if f == principal else f"{FORMATOS[f].nome}: {x}" for x in ruins]
        if f == principal:
            r.qualidade, r.folha_movimento = q["resumo"], q["folha"]
    r.lufs_final = medir_som(final)["lufs"]
    (pasta_video / "video.json").write_text(json.dumps(asdict(r), ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos = [str(Path(a).relative_to(projeto.pasta)) for a in (r.final, r.so_narracao, r.leve, r.capa, r.folha_movimento,
                                                                *r.outros_formatos.values()) if a]
    arquivos = list(dict.fromkeys([*arquivos, f"video/qualidade/{principal}/qualidade.md"]))
    msg = f"Vídeo pronto: {r.duracao_s:.1f} s" + (f", {r.lufs_final:.1f} LUFS" if r.lufs_final is not None else "")
    if r.avisos:
        msg += ". Avisos: " + " | ".join(r.avisos)
    projeto.marcar("video", "pronta", msg + ". Assista e aprove.", arquivos)
    projeto.salvar()
    return r


def montar_video(config: Config, projeto: Projeto, musica: str | None = None, permitir_baixar: bool = False,
                 render=render_hyperframes) -> ResultadoVideo:
    projeto.pode_comecar("video")
    modo = config.geracao.modo_render
    if render is render_hyperframes:
        render = lambda pasta, saida, formato, baixar=False: render_hyperframes(pasta, saida, formato, baixar,  # noqa: E731
                                                                               modo=modo)
    from ..desenho.cenas import base_aprovada, pasta_do_formato
    from ..perfil_longo import formato_principal

    roteiro = projeto.roteiro()
    pasta_video = projeto.pasta / "video"
    pasta_video.mkdir(exist_ok=True)
    r = ResultadoVideo()
    formatos = [f for f in projeto.estado.formatos if f in FORMATOS] or ["reels"]
    trilha = achar_musica(projeto, musica)
    composicao = preparar_composicao(config, projeto)
    nome = _nome_do_video(roteiro.titulo, composicao)
    principal = formato_principal(roteiro)

    def renderizar(comp: Path, saida: Path, f: str) -> Path:
        def de_verdade(*a: Any) -> Path:
            projeto.log.info("video", f"Renderizando no HyperFrames ({FORMATOS[f].nome}, {FORMATOS[f].largura}x{FORMATOS[f].altura}). "
                                      "Isso leva alguns minutos.")
            return render(*a)

        video, reaproveitado = render_com_cache(de_verdade, comp, saida, FORMATOS[f], permitir_baixar, modo)
        if reaproveitado:
            projeto.log.info("video", f"{FORMATOS[f].nome}: nada mudou na imagem nem na voz; reaproveitei o render anterior.")
        return video

    r.renders[principal] = str(renderizar(composicao, pasta_video / f"{nome}-so-narracao.mp4", principal))
    for f in formatos:  # módulo 6: cada formato com as próprias cenas recompostas
        if f == "reels" or f == principal:
            continue
        base = pasta_do_formato(projeto, f) / "base.json"
        info = json.loads(base.read_text(encoding="utf-8")) if base.exists() else {}
        if info and not info.get("ok"):
            r.avisos.append(f"{FORMATOS[f].nome}: as cenas recompostas ainda têm problemas; refaça com "
                            f"fos cenas {projeto.id} --formato {f}. Não montei esse formato.")
            continue
        if info and info.get("base") != base_aprovada(projeto):
            r.avisos.append(f"{FORMATOS[f].nome}: as cenas principais ou a narração mudaram depois da recomposição; "
                            f"refaça com fos cenas {projeto.id} --formato {f}. Não montei esse formato.")
            continue
        try:
            r.renders[f] = str(renderizar(preparar_composicao(config, projeto, f), pasta_video / f"{nome}-{f}-so-narracao.mp4", f))
        except ErroStudio as e:  # um formato extra com erro não derruba o vídeo principal
            r.avisos.append(f"{FORMATOS[f].nome}: {e.mensagem} {e.o_que_fazer}".strip())
    return _som_e_entrega(config, projeto, r, trilha, nome)


def refazer_som(config: Config, projeto: Projeto, musica: str | None = None) -> ResultadoVideo:
    """Troca música, efeitos e volume usando o render que já existe. A etapa volta a esperar o OK do Julio."""
    projeto.pode_comecar("video")
    arq = projeto.pasta / "video" / "video.json"
    if arq.exists() and projeto.estado.etapas["video"].situacao == "pendente":
        raise ErroProjeto("O vídeo renderizado é da versão anterior: a narração, os personagens ou as cenas mudaram depois dele.",
                          f"Monte o vídeo de novo: fos video {projeto.id}")
    antigo = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    from ..perfil_longo import formato_principal

    renders = antigo.get("renders") or ({formato_principal(projeto.roteiro()): antigo["so_narracao"]} if antigo.get("so_narracao") else {})
    renders = {f: v for f, v in renders.items() if Path(v).exists()}
    if formato_principal(projeto.roteiro()) not in renders:
        raise ErroProjeto("Este projeto ainda não tem vídeo renderizado para refazer o som.",
                          f"Monte o vídeo primeiro: fos video {projeto.id}")
    trilha = achar_musica(projeto, musica)
    if trilha is None:
        raise ErroProjeto("Não achei a música-tema.", "Ponha musica.mp3 na pasta do projeto ou passe --musica caminho.")
    nome = Path(renders[formato_principal(projeto.roteiro())]).stem.removesuffix("-so-narracao")
    return _som_e_entrega(config, projeto, ResultadoVideo(renders=renders), trilha, nome)


def montar_previa(config: Config, projeto: Projeto, inicio_s: float | None = None, fim_s: float | None = None,
                  render=render_previa) -> dict[str, Any]:
    """Prévia rápida para olhar o movimento antes do render final. Não muda a etapa nem o vídeo final."""
    projeto.pode_comecar("video")
    if fim_s is not None and fim_s <= (inicio_s or 0):
        raise ErroProjeto("O fim da prévia tem que vir depois do início.", "Ex.: --inicio 10 --fim 16")
    pasta = projeto.pasta / "video" / "previa"
    video = render(preparar_composicao(config, projeto), pasta / "previa.mp4", inicio_s, fim_s)
    a, b = inicio_s or 0.0, (inicio_s or 0.0) + duracao(video)
    cortes = [{**c, "inicio_s": max(c["inicio_s"], a) - a, "fim_s": min(c["fim_s"], b) - a} for c in ler_cortes(projeto)
              if c["inicio_s"] < b - .1 and c["fim_s"] > a + .1]
    if inicio_s or fim_s:  # trecho: não há loop para comparar
        cortes = [{**c, "tipo": "narracao"} if c["tipo"] == "loop" else c for c in cortes]
    q = conferir_video(video, cortes, pasta, com_musica=False)
    return {"video": str(video), "qualidade": q["resumo"], "folha": q["folha"],
            "pontos": [p for p in q["pontos"] if p["situacao"] != "OK" and p["item"] not in ("volume", "pico")]}


def _nome_do_video(titulo: str, composicao: Path) -> str:
    numero = _numero_do_build(composicao / "build.py")
    return f"faixa-oculta-{numero}-{slug(titulo)[:30]}" if numero else f"faixa-oculta-{slug(titulo)[:30]}"


def _numero_do_build(build: Path) -> str:
    import re

    m = re.search(r"Faixa Oculta #(\d+)", build.read_text(encoding="utf-8")[:400])
    return m.group(1) if m else ""
