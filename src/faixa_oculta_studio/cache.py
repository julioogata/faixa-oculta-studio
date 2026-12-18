"""Módulo 4: cache do que o Julio já aprovou, para não desenhar (nem pagar) de novo.

<studio-projetos>/_cache/
  personagens/indice.json        nome -> função, arquivo, traços, referências, quando e em que projeto foi aprovado
  personagens/personagensNN.py   código aprovado (entra no desenho e na composição de quem reusar)
  personagens/<funcao>.png       ficha aprovada
Cenas: cada projeto guarda cenas/aprovado.json (cortes + código de cada cena). Se as cenas forem geradas de novo
(narração refeita, outro formato), as cenas com a mesma fala são reaproveitadas e só as diferentes vão para a IA.
"""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import Config


def pasta_cache(config: Config) -> Path:
    return Path(config.pastas.projetos) / "_cache"


def indice_personagens(config: Config) -> dict[str, dict[str, Any]]:
    arq = pasta_cache(config) / "personagens" / "indice.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def arquivos_personagens(config: Config) -> dict[str, str]:
    """{nome_do_arquivo: código} de todos os personagens aprovados no cache."""
    pasta = pasta_cache(config) / "personagens"
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(pasta.glob("personagens*.py"))} if pasta.exists() else {}


def funcoes_aprovadas(config: Config) -> dict[str, str]:
    """{função: arquivo} dos personagens aprovados."""
    return {d["funcao"]: d["arquivo"] for d in indice_personagens(config).values()}


def ultimo_numero(config: Config) -> int:
    """Maior número já usado por personagens do cache ou por projetos do Studio (o kit conta à parte)."""
    nums = [int(m.group(1)) for p in (pasta_cache(config) / "personagens").glob("personagens*.py")
            if (m := re.match(r"personagens(\d+)\.py", p.name))]
    for pj in Path(config.pastas.projetos).glob("*/personagens/personagens.json"):
        try:
            nums.append(int(json.loads(pj.read_text(encoding="utf-8")).get("numero") or 0))
        except (ValueError, json.JSONDecodeError):
            continue
    return max(nums + [0])


def guardar_personagens(config: Config, projeto: Any) -> list[str]:
    """Chamado quando o Julio aprova a ficha: guarda os personagens novos no cache. Devolve os nomes guardados."""
    pasta_pj = projeto.pasta / "personagens"
    arq = pasta_pj / "personagens.json"
    if not arq.exists():
        return []
    dados = json.loads(arq.read_text(encoding="utf-8"))
    destino = pasta_cache(config) / "personagens"
    destino.mkdir(parents=True, exist_ok=True)
    indice = indice_personagens(config)
    codigo = dados.get("arquivo_codigo") or ""
    if codigo and (pasta_pj / codigo).exists():
        shutil.copyfile(pasta_pj / codigo, destino / codigo)
    if (pasta_pj / "ficha.png").exists():
        for p in dados.get("personagens", []):
            if not p.get("reusado"):
                shutil.copyfile(pasta_pj / "ficha.png", destino / f"{p['funcao']}.png")
    guardados = []
    for p in dados.get("personagens", []):
        if p.get("reusado") or not codigo:
            continue
        indice[p["nome"].lower()] = {"nome": p["nome"], "funcao": p["funcao"], "arquivo": codigo, "tracos": p.get("tracos", []),
                                     "referencias": p.get("referencias", []), "projeto": projeto.id,
                                     "aprovado_em": datetime.now().isoformat(timespec="seconds")}
        guardados.append(p["nome"])
    (destino / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    return guardados


def assinatura_roteiro(projeto: Any) -> dict[str, Any]:
    """O que, fora da fala, muda o desenho das cenas: título da capa, palavras laranja, personagens, objeto central."""
    try:
        a = projeto.roteiro().parte_a
    except Exception:  # noqa: BLE001 - projeto sem roteiro legível: sem assinatura
        return {}
    pers = json.loads((projeto.pasta / "personagens" / "personagens.json").read_text(encoding="utf-8")) \
        if (projeto.pasta / "personagens" / "personagens.json").exists() else {}
    return {"titulo": a.titulo_tela, "laranja": list(a.palavras_laranja), "objeto": a.objeto_central,
            "personagens": sorted(p.get("funcao", "") for p in pers.get("personagens", []))}


def guardar_cenas(projeto: Any) -> bool:
    """Chamado quando o Julio aprova as cenas: guarda cortes + código de cada cena para reaproveitar."""
    pasta = projeto.pasta / "cenas"
    est, res = pasta / "estado.json", pasta / "cenas.json"
    if not (est.exists() and res.exists()):
        return False
    cortes = json.loads(res.read_text(encoding="utf-8"))["cortes"]
    (pasta / "aprovado.json").write_text(json.dumps(
        {"cortes": [{"texto": c["texto"], "tipo": c["tipo"]} for c in cortes],
         "estado": json.loads(est.read_text(encoding="utf-8")),
         "roteiro": assinatura_roteiro(projeto),
         "aprovado_em": datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def cenas_reaproveitaveis(pasta_cenas: Path, cortes: list[Any],
                          assinatura: dict[str, Any] | None = None) -> tuple[dict[str, Any] | None, dict[int, list[str]]]:
    """(estado aprovado, cenas a refazer) quando há cenas aprovadas para estes cortes; (None, {}) se não há.

    Personagens ou objeto central diferentes do aprovado: nada é reaproveitado. Título ou palavras laranja
    diferentes: refaz a capa e o loop."""
    arq = pasta_cenas / "aprovado.json"
    if not arq.exists():
        return None, {}
    a = json.loads(arq.read_text(encoding="utf-8"))
    if len(a["cortes"]) != len(cortes) or not a["estado"].get("blocos"):
        return None, {}
    refazer = {c.indice: [f"a fala desta cena mudou para «{c.texto}»; desenhe de novo para a fala nova"]
               for c, v in zip(cortes, a["cortes"]) if (c.texto, c.tipo) != (v["texto"], v["tipo"])}
    antes = a.get("roteiro") or {}
    if assinatura and antes:
        if (antes.get("personagens"), antes.get("objeto")) != (assinatura.get("personagens"), assinatura.get("objeto")):
            return None, {}
        if (antes.get("titulo"), antes.get("laranja")) != (assinatura.get("titulo"), assinatura.get("laranja")):
            for c in cortes:
                if c.tipo in ("capa", "loop"):
                    refazer.setdefault(c.indice, []).append(
                        f"o título da capa mudou para «{assinatura.get('titulo')}» (laranja: {assinatura.get('laranja')})")
    estado = dict(a["estado"])
    estado["refeitas"] = {}
    return estado, refazer
