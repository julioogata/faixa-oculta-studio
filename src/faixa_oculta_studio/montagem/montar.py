"""Etapa 6: montar e renderizar o vídeo no Mac.

1. Monta a pasta da composição como os vídeos do kit (video-NN): build.py e personagens aprovados, narração e
   palavras da legenda em assets/, e um atalho 'kit' ao lado (o build carrega o kit por ../kit, sem copiar).
2. Roda o build.py (gera compositions/ e index.html, com a legenda palavra por palavra).
3. Renderiza com o HyperFrames em 4K e reduz para 1080x1920 (desenho vetorial sai nítido): versão só narração.
4. Põe a música-tema por baixo (volume do roteiro, subida no payoff): versão final.
5. Tira a capa (primeiro quadro = thumbnail), a versão leve (< 10 MB) e mede o volume (LUFS).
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

from ..config import Config
from ..desenho.kit import pecas_studio
from ..erros import ErroProjeto, ErroStudio
from ..narracao.audio import _ffmpeg, _rodar, duracao
from ..projeto import Projeto, slug
from .audio_final import achar_subidas, lufs, mixar
from .render import FORMATOS, render_hyperframes, versao_leve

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
    return pasta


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


def montar_video(config: Config, projeto: Projeto, musica: str | None = None, permitir_baixar: bool = False,
                 render=render_hyperframes) -> ResultadoVideo:
    projeto.pode_comecar("video")
    if render is render_hyperframes:
        modo = config.geracao.modo_render
        render = lambda pasta, saida, formato, baixar=False: render_hyperframes(pasta, saida, formato, baixar,  # noqa: E731
                                                                               modo=modo)
    roteiro = projeto.roteiro()
    pasta_video = projeto.pasta / "video"
    pasta_video.mkdir(exist_ok=True)
    r = ResultadoVideo()
    formatos = [f for f in projeto.estado.formatos if f in FORMATOS] or ["reels"]
    trilha = achar_musica(projeto, musica)
    composicao = preparar_composicao(config, projeto)
    numero = _numero_do_build(composicao / "build.py")
    nome = f"faixa-oculta-{numero}-{slug(roteiro.titulo)[:30]}" if numero else f"faixa-oculta-{slug(roteiro.titulo)[:30]}"
    from ..perfil_longo import eh_longo, formato_principal

    principal = FORMATOS[formato_principal(roteiro)]
    projeto.log.info("video", f"Renderizando no HyperFrames ({principal.nome}, {principal.largura}x{principal.altura}). "
                              "Isso leva alguns minutos.")
    so_narracao = render(composicao, pasta_video / f"{nome}-so-narracao.mp4", principal, permitir_baixar)
    r.so_narracao = str(so_narracao)
    r.duracao_s = round(duracao(so_narracao), 2)
    final = so_narracao
    mix = None
    if trilha is None:
        r.avisos.append("Sem música-tema: ponha o arquivo como musica.mp3 na pasta do projeto (ou passe o caminho) "
                        "e monte de novo. Por enquanto só existe a versão com narração.")
    else:
        sinc = json.loads((projeto.pasta / "audio" / "sincronia.json").read_text(encoding="utf-8"))
        volume = roteiro.parte_a.volume_musica or config.padrao.volume_musica
        subidas = achar_subidas(roteiro, float(sinc["audio_s"]), config.padrao.subida_musica_s)
        if roteiro.parte_a.subida_musica and not subidas:
            r.avisos.append(f"Não achei onde subir a música ('{roteiro.parte_a.subida_musica}'); ficou no volume {volume}.")
        mix = dict(volume=volume, subidas=subidas)
        final = mixar(so_narracao, trilha, pasta_video / f"{nome}.mp4", **mix)
    from ..desenho.cenas import base_aprovada, pasta_do_formato

    for f in formatos:  # módulo 6: cada formato com as próprias cenas recompostas
        if f == "reels" or f == formato_principal(roteiro):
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
            comp = preparar_composicao(config, projeto, f)
            projeto.log.info("video", f"Renderizando {FORMATOS[f].nome}.")
            so = render(comp, pasta_video / f"{nome}-{f}-so-narracao.mp4", FORMATOS[f], permitir_baixar)
            fin = mixar(so, trilha, pasta_video / f"{nome}-{f}.mp4", **mix) if mix else so
            capa(fin, pasta_video / f"capa-{f}.png")
            r.outros_formatos[f] = str(fin)
        except ErroStudio as e:  # um formato extra com erro não derruba o vídeo principal
            r.avisos.append(f"{FORMATOS[f].nome}: {e.mensagem} {e.o_que_fazer}".strip())
    r.final = str(final)
    r.capa = str(capa(final, pasta_video / "capa.png"))
    if eh_longo(roteiro):  # YouTube longo sobe o arquivo completo; a versão < 10 MB é só para o navegador
        r.leve = ""
    else:
        r.leve = str(versao_leve(final, pasta_video / "leve" / f"{nome}.mp4"))
    r.lufs_final = lufs(final)
    (pasta_video / "video.json").write_text(json.dumps(asdict(r), ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos = [str(Path(a).relative_to(projeto.pasta)) for a in (r.final, r.so_narracao, r.leve, r.capa,
                                                                *r.outros_formatos.values()) if a]
    arquivos = list(dict.fromkeys(arquivos))
    msg = f"Vídeo pronto: {r.duracao_s:.1f} s" + (f", {r.lufs_final:.1f} LUFS" if r.lufs_final is not None else "")
    if r.avisos:
        msg += ". Avisos: " + " | ".join(r.avisos)
    projeto.marcar("video", "pronta", msg + ". Assista e aprove.", arquivos)
    projeto.salvar()
    return r


def _numero_do_build(build: Path) -> str:
    import re

    m = re.search(r"Faixa Oculta #(\d+)", build.read_text(encoding="utf-8")[:400])
    return m.group(1) if m else ""
