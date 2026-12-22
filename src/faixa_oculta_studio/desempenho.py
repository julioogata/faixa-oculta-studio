"""Aprender com os resultados: junta os números dos posts (CSV exportado ou planilha) com o que cada vídeo tinha.

- importar: lê um CSV com uma linha por vídeo (nomes de coluna em português ou inglês) e guarda no Studio.
- analisar: compara a metade que segurou mais gente com a que segurou menos e grava aprendizados.md.
O resumo entra nos pedidos de conversão de roteiro e de abertura, como pista, nunca como regra. É só associação em
poucos vídeos: não prova causa, e o arquivo diz sempre quantos vídeos entraram.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from statistics import median
from typing import Any

from .config import Config
from .erros import ErroStudio
from .roteiro.texto import frases, palavras, sem_acento, tem_numero_concreto

COLUNAS = {
    "video": ("video", "numero", "titulo", "title", "post", "nome", "descricao", "description"),
    "plataforma": ("plataforma", "platform", "rede"),
    "retencao": ("retencao", "retencao media", "retention", "average percentage viewed", "porcentagem media vista",
                 "porcentagem visualizada media", "taxa de retencao"),
    "tempo_medio_s": ("tempo medio", "tempo medio assistido", "average watch time", "tempo medio de visualizacao", "duracao media da visualizacao"),
    "views": ("views", "visualizacoes", "plays", "reproducoes", "alcance", "reach"),
    "compartilhamentos": ("compartilhamentos", "shares"),
    "salvamentos": ("salvamentos", "saves", "salvos"),
    "comentarios": ("comentarios", "comments"),
    "curtidas": ("curtidas", "likes", "gostei"),
    "duracao_s": ("duracao", "duration", "duracao do video"),
}
MINIMO = 6  # menos vídeos que isso não dá para comparar metade com metade
NOMES = {"duracao_s": "duração (s)", "palavras_abertura": "palavras na 1ª frase", "palavras_narracao": "palavras na narração",
         "numero_na_abertura": "tem número na 1ª frase", "palavras_titulo": "palavras no título da tela", "cortes": "número de cortes",
         "personagens": "número de personagens"}


def _chave(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"[_()%/-]+", " ", sem_acento(t.lower()))).strip()


def numero(texto: str) -> float | None:
    """Lê "1.234", "12,5%", "1,53 mi", "2 mil", "3.4K" e "0:32" (minutos:segundos)."""
    t = sem_acento(str(texto or "").strip().lower())
    if re.fullmatch(r"(\d+:)?\d+:\d{2}", t):
        s = 0
        for parte in t.split(":"):
            s = s * 60 + int(parte)
        return float(s)
    m = re.search(r"-?\d[\d.,]*", t)
    if not m:
        return None
    n, resto = m[0].rstrip(".,"), t[m.end():].strip()
    fator = 1e6 if re.match(r"(mi|m)\b", resto) else 1e3 if re.match(r"(mil|k)\b", resto) else 1
    if "," in n and "." in n:
        n = n.replace(".", "").replace(",", ".") if n.rfind(",") > n.rfind(".") else n.replace(",", "")
    elif "," in n:
        n = n.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3}){2,}", n) else n.replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", n) and fator == 1 and "%" not in t:
        n = n.replace(".", "")
    return float(n) * fator


def _pasta(config: Config) -> Path:
    return Path(config.pastas.projetos) / "_desempenho"


def importar_csv(config: Config, arquivo: str) -> dict[str, Any]:
    arq = Path(arquivo).expanduser()
    if not arq.exists():
        raise ErroStudio(f"Não achei o arquivo {arq}.", "Confira o caminho do CSV.")
    bruto = arq.read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    primeira = texto.splitlines()[0] if texto.strip() else ""
    leitor = csv.DictReader(texto.splitlines(), delimiter=max(";,\t", key=primeira.count))
    mapa: dict[str, str] = {}
    for campo, nomes in COLUNAS.items():
        for nome in nomes:  # na ordem: o nome mais específico ganha
            achada = next((c for c in leitor.fieldnames or [] if c and _chave(c) == nome), None)
            if achada:
                mapa[campo] = achada
                break
    if "video" not in mapa or not {"retencao", "tempo_medio_s", "views"} & set(mapa):
        raise ErroStudio("O CSV precisa de uma coluna com o vídeo (video, número ou título) e pelo menos uma de retenção, "
                         "tempo médio ou visualizações.", f"As colunas que achei: {', '.join(c for c in leitor.fieldnames or [] if c) or 'nenhuma'}.")
    pasta = _pasta(config)
    pasta.mkdir(parents=True, exist_ok=True)
    guardado = _ler(config)
    n = 0
    for linha in leitor:
        video = (linha.get(mapa["video"]) or "").strip()
        if not video:
            continue
        plataforma = (linha.get(mapa.get("plataforma", ""), "") or "").strip().lower()
        d: dict[str, Any] = {"video": video, "plataforma": plataforma}
        for campo in set(mapa) - {"video", "plataforma"}:
            v = numero(linha.get(mapa[campo]) or "")
            if v is not None:
                d[campo] = v
        guardado[f"{_chave(video)}|{plataforma}"] = {**guardado.get(f"{_chave(video)}|{plataforma}", {}), **d}
        n += 1
    (pasta / "dados.json").write_text(json.dumps(guardado, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"situacao": "ok", "lidos": n, "total_guardado": len(guardado), "colunas": mapa}


def _ler(config: Config) -> dict[str, dict[str, Any]]:
    arq = _pasta(config) / "dados.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def _projetos_por_video(config: Config) -> list[tuple[str, str, dict[str, Any]]]:
    """(número, título, características) de cada projeto do Studio."""
    from .projeto import Projeto, listar

    saida = []
    for item in listar(config):
        p = Projeto.abrir(config, item["id"])
        r = p.roteiro()
        fs = frases(r.parte_b.narracao)
        abertura = fs[0] if fs else ""
        c = {"palavras_abertura": len(palavras(abertura)), "numero_na_abertura": int(bool(tem_numero_concreto(abertura))),
             "palavras_narracao": len(palavras(r.parte_b.narracao)), "palavras_titulo": len(palavras(r.parte_a.titulo_tela)),
             "personagens": len(r.parte_a.personagens)}
        sinc, pers, cen = (p.pasta / x for x in ("audio/sincronia.json", "personagens/personagens.json", "cenas/cenas.json"))
        if sinc.exists():
            c["duracao_s"] = json.loads(sinc.read_text(encoding="utf-8"))["total_s"]
        if cen.exists():
            c["cortes"] = len(json.loads(cen.read_text(encoding="utf-8")).get("cortes", []))
        num = str(json.loads(pers.read_text(encoding="utf-8")).get("numero", "")) if pers.exists() else ""
        saida.append((num, _chave(r.titulo), c))
    return saida


def analisar(config: Config) -> dict[str, Any]:
    dados = list(_ler(config).values())
    if not dados:
        raise ErroStudio("Ainda não há números guardados.", "Importe um CSV: fos desempenho importar numeros.csv")
    projetos = _projetos_por_video(config)
    for d in dados:
        m = re.search(r"#\s*(\d+)", d["video"]) or re.fullmatch(r"\s*(\d{1,4})\s*", d["video"])
        num, ch = m.group(1) if m else "", _chave(re.sub(r"#\s*\d+", "", d["video"]))
        c = next((c for n, t, c in projetos if (num and n == num) or (not num and len(ch) > 5 and ch == t)), {})
        d["caracteristicas"] = {**c, **({"duracao_s": d["duracao_s"]} if "duracao_s" in d else {})}
    # Uma métrica só, da que melhor mede "segurou gente" para a que pior mede; e uma plataforma de cada vez.
    grupos: dict[str, list[dict[str, Any]]] = {}
    for d in dados:
        grupos.setdefault(d["plataforma"] or "geral", []).append(d)
    linhas = ["# O que os números dizem", "",
              "Associação em poucos vídeos: serve de pista para testar, não prova causa.", ""]
    resumo: list[str] = []
    for nome, grupo in sorted(grupos.items()):
        metrica = max(("retencao", "tempo_medio_s", "views"), key=lambda k: sum(k in d for d in grupo))
        com = sorted((d for d in grupo if metrica in d), key=lambda d: d[metrica], reverse=True)
        rotulo = {"retencao": "retenção (%)", "tempo_medio_s": "tempo médio (s)", "views": "visualizações"}[metrica]
        linhas += [f"## {nome}: {len(com)} vídeo(s), por {rotulo}", "", f"| Vídeo | {rotulo} |", "|---|---|"]
        linhas += [f"| {d['video'][:70].replace('|', '/')} | {d[metrica]:g} |" for d in com] + [""]
        if len(com) < MINIMO:
            linhas += [f"Com menos de {MINIMO} vídeos ainda não comparo o que funcionou melhor.", ""]
            continue
        meio = len(com) // 2
        achou = False
        for k, rot in NOMES.items():
            a = [d["caracteristicas"][k] for d in com[:meio] if k in d["caracteristicas"]]
            b = [d["caracteristicas"][k] for d in com[-meio:] if k in d["caracteristicas"]]
            if min(len(a), len(b)) < 3:
                continue
            if k == "numero_na_abertura":
                texto = f"{rot}: {sum(a)} de {len(a)} nos que foram melhor, {sum(b)} de {len(b)} nos que foram pior"
                difere = abs(sum(a) / len(a) - sum(b) / len(b)) >= .3
            else:
                ma, mb = median(a), median(b)
                texto = f"{rot}: mediana {ma:g} nos que foram melhor, {mb:g} nos que foram pior ({len(a)} e {len(b)} vídeos)"
                difere = abs(ma - mb) >= .1 * max(abs(ma), abs(mb), 1)
            linhas.append(f"- {texto}" + ("" if difere else " (sem diferença clara)"))
            achou = True
            if difere:
                resumo.append(f"{nome}: {texto}")
        linhas += [""] if achou else ["Ainda faltam projetos do Studio ligados a esses vídeos para comparar as características.", ""]
    pasta = _pasta(config)
    (pasta / "aprendizados.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    (pasta / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False), encoding="utf-8")
    return {"situacao": "ok", "videos": len(dados), "pistas": resumo, "arquivos": {"aprendizados.md": str(pasta / "aprendizados.md")}}


def pistas_em_texto(config: Config) -> str:
    """As pistas da última análise, para entrar nos pedidos à IA. Vazio se não houver."""
    arq = _pasta(config) / "resumo.json"
    pistas = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else []
    if not pistas:
        return ""
    return ("PISTAS DOS NÚMEROS DO CANAL (associação em poucos vídeos; use para desempatar, nunca contra o checklist nem os fatos):\n"
            + "\n".join(f"- {p}" for p in pistas))
