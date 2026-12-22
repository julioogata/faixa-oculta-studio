"""Pacote de postagem: legenda SEO, título, fontes e arquivo de conferência.

Nada é postado automaticamente: o pacote só junta o que o Julio precisa para postar.
"""

from __future__ import annotations

import json
from typing import Any

from .narracao.audio import narracao_e_guia
from .perfil_longo import descricao_youtube, eh_longo
from .projeto import Projeto


def gerar_pacote(p: Projeto, info_video: dict[str, Any] | None = None) -> dict[str, str]:
    r = p.roteiro()
    pasta = p.pasta / "pacote"
    pasta.mkdir(exist_ok=True)
    (pasta / "legenda.txt").write_text(r.parte_b.legenda_seo + "\n", encoding="utf-8")
    (pasta / "titulo.txt").write_text(r.parte_a.titulo_tela + "\n", encoding="utf-8")
    fontes = r.parte_b.fontes or "(o roteiro não trouxe fontes)"
    cuidados = "\n".join(f"- {c}" for c in r.cuidados_factuais)
    (pasta / "fontes.txt").write_text(f"Fontes: {fontes}\n\nCuidados factuais:\n{cuidados}\n", encoding="utf-8")

    linhas = [f"# Conferência: {r.titulo}", ""]
    guia = narracao_e_guia(p.pasta / "audio")
    if guia:
        linhas += ["**NÃO POSTE AINDA: a narração é a VOZ-GUIA (provisória). Troque pela sua gravação.**", ""]
    sinc = p.pasta / "audio" / "sincronia.json"
    s = json.loads(sinc.read_text(encoding="utf-8")) if sinc.exists() else None
    extras = []
    if eh_longo(r):  # módulo 7: descrição do YouTube com os capítulos, tirada da legenda SEO
        descricao, avisos = descricao_youtube(r, float(s["audio_s"]) if s else None)
        (pasta / "descricao-youtube.txt").write_text(descricao, encoding="utf-8")
        extras.append("pacote/descricao-youtube.txt")
        linhas.append("- Perfil: YouTube longo (16:9, capítulos, sem loop, termina na tela de próximo vídeo)")
        linhas += [f"- Aviso: {a}" for a in avisos]
    if s:
        linhas.append(f"- Duração: narração {s['audio_s']:.1f}s, vídeo {s['total_s']:.1f}s, {len(s['cenas'])} cenas")
        linhas.append(f"- Maior trecho sem mudança visual: {s['maior_trecho_sem_mudanca_s']:.2f}s")
    if r.parte_a.musica_tema:
        vol = r.parte_a.volume_musica if r.parte_a.volume_musica is not None else 18
        linhas.append(f"- Música: \"{r.parte_a.musica_tema}\", volume {vol}; {r.parte_a.subida_musica or 'sem subida'}")
    linhas += _linhas_do_video(p)
    for k, v in (info_video or {}).items():
        linhas.append(f"- {k}: {v}")
    linhas += ["", "## Checklist", ""]
    for nome in ("validacao.md", "audio/conferencia-tempos.md", "revisao/revisao.md"):
        arq = p.pasta / nome
        if arq.exists():
            linhas.append(arq.read_text(encoding="utf-8").split("\n", 1)[1].strip())
            linhas.append("")
    exc = p.estado.etapas["validacao"].excecoes
    if exc:
        linhas.append(f"Exceções aprovadas pelo Julio: {', '.join(exc)} ({p.estado.etapas['validacao'].motivo})")
    (pasta / "conferencia.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    arquivos = ["pacote/legenda.txt", "pacote/titulo.txt", "pacote/fontes.txt", "pacote/conferencia.md", *extras]
    p.marcar("pacote", "pronta", "Legenda, título, fontes e conferência prontos."
             + (" Rascunho com VOZ-GUIA: não poste." if guia else ""), arquivos)
    return {a: str(p.pasta / a) for a in arquivos}


def _linhas_do_video(p: Projeto) -> list[str]:
    """Qual arquivo postar e o que a conferência do vídeo pronto mediu (só se o vídeo está em dia)."""
    arq = p.pasta / "video" / "video.json"
    if not arq.exists() or p.estado.etapas["video"].situacao not in ("pronta", "aprovada"):
        return []
    v = json.loads(arq.read_text(encoding="utf-8"))
    linhas = [f"- {nome}: {v[k]}" for k, nome in (("final", "Vídeo para postar"), ("leve", "Versão leve (< 10 MB)"),
                                                  ("so_narracao", "Reserva só com narração"), ("capa", "Capa")) if v.get(k)]
    linhas += [f"- Outro formato ({f}): {a}" for f, a in v.get("outros_formatos", {}).items()]
    if v.get("lufs_final") is not None:
        linhas.append(f"- Volume final: {v['lufs_final']:.1f} LUFS")
    return linhas + [f"- Aviso do vídeo: {a}" for a in v.get("avisos", [])]


__all__ = ["gerar_pacote"]
