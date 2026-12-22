"""Render local com o HyperFrames, nos formatos do projeto.

O desenho é vetorial (SVG). Para sair nítido em 1080x1920 a partir da composição do kit
(720x1280), o HyperFrames renderiza em 4K vertical (re-rasteriza o vetor) e o ffmpeg reduz
para o tamanho final. Nada depende de serviço online.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..diagnostico import VERSAO_HYPERFRAMES, achar, ambiente
from ..erros import ErroStudio
from ..narracao.audio import _ffmpeg, _rodar, duracao


@dataclass(frozen=True)
class Formato:
    nome: str
    largura: int
    altura: int
    preset_4k: str  # --resolution do HyperFrames com a mesma proporção
    zona_segura: str


FORMATOS = {
    "reels": Formato("Reels/TikTok/Shorts 9:16", 1080, 1920, "portrait-4k", "título entre 20% e 80% da altura (3:4 central)"),
    "youtube": Formato("YouTube 16:9", 1920, 1080, "landscape-4k", "longe da barra de progresso e dos botões"),
    "quadrado": Formato("Feed 1:1", 1080, 1080, "square-4k", "centro"),
    "feed45": Formato("Feed 4:5", 1080, 1350, "", "centro"),
}


MODOS_RENDER = ("4k", "como_publicado")


def render_hyperframes(pasta: Path, saida: Path, formato: Formato, permitir_baixar: bool = False,
                       timeout_s: int = 3600, modo: str = "4k") -> Path:
    """Roda `hyperframes render` na pasta da composição e devolve o MP4 no tamanho final.

    modo "4k": renderiza no preset 4K da mesma proporção e reduz (contorno liso).
    modo "como_publicado": renderiza no tamanho da composição (720x1280, como os vídeos já postados) e amplia
    (contorno áspero, o grão do papel fica igual ao dos vídeos publicados).
    """
    if modo not in MODOS_RENDER:
        raise ErroStudio(f"Modo de render desconhecido: {modo}.", "Use 4k ou como_publicado.")
    npx = achar("npx")
    if not npx:
        raise ErroStudio("Não achei o npx (Node.js) neste computador.", "Rode 'fos diagnostico'.")
    saida.parent.mkdir(parents=True, exist_ok=True)
    usar_4k = bool(formato.preset_4k) and modo == "4k"
    bruto = saida.with_name(saida.stem + ("-4k" if usar_4k else "-bruto") + saida.suffix)
    cmd = [npx, "--yes" if permitir_baixar else "--no-install", f"hyperframes@{VERSAO_HYPERFRAMES}", "render",
           "--output", str(bruto)]
    if usar_4k:
        # O 4K é passo intermediário e ainda será comprimido na redução: guarda quase sem perda (o padrão é CRF 16).
        cmd += ["--resolution", formato.preset_4k, "--crf", "8"]
    r = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True, env=ambiente(), timeout=timeout_s)
    if r.returncode != 0 or not bruto.exists():
        ultima = ((r.stderr or r.stdout).strip().splitlines() or ["sem detalhes"])[-1]
        raise ErroStudio(f"O render falhou: {ultima}", "Veja o log do projeto; o resto do projeto não foi mexido.")
    if bruto != saida:  # reduz do 4K ou amplia do tamanho da composição, sempre para o tamanho final
        _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(bruto),
                "-vf", f"scale={formato.largura}:{formato.altura}:flags=lanczos", "-c:v", "libx264", "-crf", "16",
                "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(saida)],
               "levar o render para o tamanho final")
        bruto.unlink(missing_ok=True)
    return saida


def _impressao(pasta: Path, formato: Formato, modo: str) -> str:
    """Tudo o que muda a imagem ou a voz do render: composição, narração, versão do HyperFrames, modo e arquivos do kit."""
    h = hashlib.sha256(f"{VERSAO_HYPERFRAMES}|{modo}|{formato}".encode())
    for arq in [pasta / "index.html", pasta / "hyperframes.json", *sorted((pasta / "compositions").rglob("*")),
                *sorted((pasta / "assets").rglob("*"))]:
        if arq.is_file():
            h.update(str(arq.relative_to(pasta)).encode() + b"\0" + arq.read_bytes())
    kit = pasta.parent / "kit"
    if kit.exists():  # fontes, imagens e scripts que a composição possa puxar do kit
        for raiz, subpastas, nomes in os.walk(kit.resolve()):
            subpastas[:] = sorted(d for d in subpastas if d not in ("node_modules", "__pycache__", ".git"))
            for n in sorted(nomes):
                if not n.endswith((".py", ".md", ".pyc")):
                    st = (Path(raiz) / n).stat()
                    h.update(f"{raiz}/{n}|{st.st_size}|{st.st_mtime_ns}".encode())
    return h.hexdigest()


def render_com_cache(render: Any, pasta: Path, saida: Path, formato: Formato, permitir_baixar: bool, modo: str) -> tuple[Path, bool]:
    """Renderiza só se algo mudou desde o último render deste arquivo. Devolve (vídeo, reaproveitou)."""
    marca = saida.with_name("." + saida.stem + ".render.json")
    atual = _impressao(pasta, formato, modo)
    if marca.exists() and saida.exists():
        d = json.loads(marca.read_text(encoding="utf-8"))
        if d.get("impressao") == atual and d.get("tamanho") == saida.stat().st_size:
            return saida, True
    marca.unlink(missing_ok=True)
    video = Path(render(pasta, saida, formato, permitir_baixar))
    marca.write_text(json.dumps({"impressao": atual, "tamanho": video.stat().st_size}), encoding="utf-8")
    return video, False


def render_previa(pasta: Path, saida: Path, inicio_s: float | None = None, fim_s: float | None = None,
                  timeout_s: int = 1800) -> Path:
    """Prévia rápida: tamanho da composição, qualidade de rascunho, o vídeo todo ou só um trecho."""
    npx = achar("npx")
    if not npx:
        raise ErroStudio("Não achei o npx (Node.js) neste computador.", "Rode 'fos diagnostico'.")
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.unlink(missing_ok=True)
    cmd = [npx, "--no-install", f"hyperframes@{VERSAO_HYPERFRAMES}", "render", "--output", str(saida), "--quality", "draft"]
    cmd += ["--start", f"{inicio_s:g}"] if inicio_s else []
    cmd += ["--end", f"{fim_s:g}"] if fim_s else []
    r = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True, env=ambiente(), timeout=timeout_s)
    if r.returncode != 0 or not saida.exists():
        ultima = ((r.stderr or r.stdout).strip().splitlines() or ["sem detalhes"])[-1]
        raise ErroStudio(f"A prévia falhou: {ultima}", "Rode 'fos diagnostico' e confira o HyperFrames.")
    return saida


def versao_leve(video: Path, saida: Path, limite_mb: float = 9.2) -> Path:
    """Versão < 10 MB para envio pelo navegador (mesma receita do finalizar.sh: 2 passadas)."""
    import tempfile

    total = duracao(video)
    kbps = int(limite_mb * 8e6 / total / 1000 - 128)
    if kbps < 300:
        raise ErroStudio("O vídeo é longo demais para caber em 10 MB com qualidade.", "Use o arquivo completo.")
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-c:v", "libx264",
                "-b:v", f"{kbps}k", "-passlogfile", str(Path(tmp) / "passe")]
        _rodar(base + ["-pass", "1", "-an", "-f", "null", "/dev/null"], "comprimir (1ª passada)")
        _rodar(base + ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(saida)],
               "comprimir (2ª passada)")
    return saida
