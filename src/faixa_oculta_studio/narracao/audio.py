"""Narração: importar a faixa que o Julio anexa, tratar e deixar no volume padrão.

- A gravação do Julio NÃO é acelerada de novo (velocidade_narracao_anexada = 1,0 por padrão).
- Volume final: -14 LUFS, pico -1,5 dB, 48 kHz mono, como o kit já faz.
- Tratamento de voz (gravação de celular): os mesmos filtros do tratar_voz.sh.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from ..diagnostico import achar, ambiente
from ..erros import ErroStudio

FORMATOS_ACEITOS = (".m4a", ".mp3", ".wav", ".aac", ".ogg", ".flac", ".aiff", ".aif", ".caf")

# Mesma cadeia do tratar_voz.sh (gravação do iPhone).
FILTROS_VOZ = ",".join([
    "highpass=f=80",
    "afftdn=nf=-25:tn=1",
    "equalizer=f=200:t=q:w=1:g=-2",
    "equalizer=f=3500:t=q:w=1.2:g=2.5",
    "equalizer=f=10000:t=h:w=2000:g=1.5",
    "deesser=i=0.4:m=0.5:f=0.5",
    "acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=3",
    "silenceremove=stop_periods=-1:stop_duration=0.6:stop_threshold=-45dB",
])
NORMALIZAR = "loudnorm=I=-14:TP=-1.5:LRA=11"




def _normalizar_medido(origem: Path, filtros: list[str]) -> str:
    """loudnorm em 2 passadas: mede antes e aplica um ganho só, sem o sobe-e-desce da passada única."""
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(origem), "-af",
                        ",".join(filtros + ["aformat=channel_layouts=mono", NORMALIZAR + ":print_format=json"]), "-f", "null", "-"],
                       capture_output=True, text=True, env=ambiente())
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        valores = [float(m[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")]
    except (ValueError, KeyError):
        return NORMALIZAR
    if not all(math.isfinite(v) for v in valores):  # faixa muda
        return NORMALIZAR
    i, tp, lra, limiar, desvio = valores
    return (NORMALIZAR + f":measured_I={i}:measured_TP={tp}:measured_LRA={lra}:measured_thresh={limiar}:offset={desvio}"
            ":linear=true")


@dataclass
class NarracaoPronta:
    arquivo: Path
    bruta: Path
    duracao_s: float
    velocidade: float
    tratada: bool


def _ffmpeg() -> str:
    caminho = achar("ffmpeg")
    if not caminho:
        raise ErroStudio("Não achei o ffmpeg neste computador.", "Rode 'fos diagnostico' para ver o que falta.")
    return caminho


def _rodar(cmd: list[str], etapa: str) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, env=ambiente())
    if r.returncode != 0:
        ultima = (r.stderr.strip().splitlines() or ["sem detalhes"])[-1]
        raise ErroStudio(f"O ffmpeg falhou ao {etapa}: {ultima}", "Confira se o arquivo de áudio abre no seu Mac.")
    return r.stdout


def duracao(arquivo: Path) -> float:
    ffprobe = achar("ffprobe")
    if not ffprobe:
        raise ErroStudio("Não achei o ffprobe neste computador.", "Ele vem junto com o ffmpeg.")
    saida = _rodar([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(arquivo)],
                   "medir a duração")
    try:
        return float(json.loads(saida)["format"]["duration"])
    except (KeyError, ValueError) as e:
        raise ErroStudio(f"Não consegui medir a duração de {arquivo.name}.", "O arquivo pode estar corrompido.") from e


def _impressao(arquivo: Path) -> str:
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def registrar_origem(pasta_audio: Path, bruta: Path, guia: bool) -> None:
    """Anota de onde veio a narração atual: a voz-guia do computador ou uma gravação do Julio."""
    (pasta_audio / "origem.json").write_text(json.dumps({"guia": guia, "bruta": bruta.name, "sha256": _impressao(bruta)}),
                                             encoding="utf-8")


def _origem(pasta_audio: Path) -> dict | None:
    arq = pasta_audio / "origem.json"
    if arq.exists():
        return json.loads(arq.read_text(encoding="utf-8"))
    brutas = list(pasta_audio.glob("narracao-bruta.*"))  # projeto de antes do origem.json
    if not brutas:
        return None
    atual = max(brutas, key=lambda a: a.stat().st_mtime_ns)
    feita, sha = pasta_audio / "voz-guia.wav", _impressao(atual)
    return {"guia": feita.exists() and _impressao(feita) == sha, "bruta": atual.name, "sha256": sha}


def narracao_e_guia(pasta_audio: Path) -> bool:
    """A narração atual é a voz provisória do computador?"""
    return bool((_origem(pasta_audio) or {}).get("guia"))


def gravacao_ja_usada(pasta_audio: Path, arquivo: Path) -> bool:
    """Este arquivo já é a narração atual do projeto?"""
    o = _origem(pasta_audio)
    return bool(o and arquivo.exists() and _impressao(arquivo) == o["sha256"])


def _atempo(fator: float) -> list[str]:
    """atempo aceita 0,5–2,0 por filtro; encadeia se precisar."""
    filtros, f = [], fator
    while f > 2.0:
        filtros.append("atempo=2.0")
        f /= 2.0
    while f < 0.5:
        filtros.append("atempo=0.5")
        f /= 0.5
    if abs(f - 1.0) > 1e-6:
        filtros.append(f"atempo={f:.4f}")
    return filtros


def importar(origem: Path, pasta_audio: Path, velocidade: float = 1.0, tratar_voz: bool = False) -> NarracaoPronta:
    """Copia a faixa anexada para o projeto e gera audio/narracao.wav pronta para o vídeo."""
    origem = Path(origem).expanduser()
    if not origem.exists():
        raise ErroStudio(f"Não achei o arquivo de áudio {origem}.", "Confira o caminho da narração.")
    if origem.suffix.lower() not in FORMATOS_ACEITOS:
        raise ErroStudio(
            f"O formato {origem.suffix or '(sem extensão)'} não é de áudio que eu conheça.",
            f"Mande em {', '.join(FORMATOS_ACEITOS)}.",
        )
    if not 0.5 <= velocidade <= 2.0:
        raise ErroStudio(f"Velocidade {velocidade}x fora do razoável.", "Use um valor entre 0,5 e 2,0.")
    pasta_audio.mkdir(parents=True, exist_ok=True)
    bruta = pasta_audio / f"narracao-bruta{origem.suffix.lower()}"
    shutil.copyfile(origem, bruta)
    saida = pasta_audio / "narracao.wav"

    filtros = ([FILTROS_VOZ] if tratar_voz else []) + _atempo(velocidade)
    filtros += ["aformat=channel_layouts=mono", _normalizar_medido(bruta, filtros), "aresample=48000"]
    _rodar([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(bruta),
            "-af", ",".join(filtros), "-ac", "1", "-ar", "48000", str(saida)], "preparar a narração")
    return NarracaoPronta(saida, bruta, duracao(saida), velocidade, tratar_voz)
