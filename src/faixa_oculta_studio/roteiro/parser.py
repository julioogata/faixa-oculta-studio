"""Leitura do roteiro no formato A/B que o Julio já usa.

Aceita o texto como vem do chat ou de PDF (linhas quebradas no meio da frase, aspas curvas).
O que não der para ler vira uma pendência, mostrada na hora de aprovar a conversão.
O parser nunca muda o texto do roteiro: só separa as partes.
"""

from __future__ import annotations

import re

from ..erros import ErroRoteiro
from .modelo import CenaRoteiro, ParteA, ParteB, Personagem, Roteiro
from .texto import desquebrar, normalizar_aspas

_MAIUSC = "A-ZÁÉÍÓÚÂÊÔÃÕÇÀÜ"
_RE_PARTE_A = re.compile(r"^\s*#*\s*PARTE\s+A\b.*$", re.M)
_RE_PARTE_B = re.compile(r"^\s*#*\s*PARTE\s+B\b.*$", re.M)
_RE_CENAS = re.compile(r"^\s*Cenas\b.*:\s*$", re.M | re.I)
_RE_MUSICA = re.compile(r"^\s*M[úu]sica[- ]tema\b", re.M | re.I)
_RE_ITEM = re.compile(r"^\s*(\d+)[.)]\s+", re.M)
_RE_TEMPO_CENA = re.compile(
    r"^(\d+(?:[.,]\d+)?)\s*[–—-]\s*(\d+(?:[.,]\d+)?)\s*s\b\s*(?:,\s*([^:]+?))?\s*:\s*(.*)$", re.S
)


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _itens_de_lista(bloco: str) -> list[str]:
    """Junta linhas quebradas em itens: um item novo começa depois de um ponto final."""
    itens: list[str] = []
    atual = ""
    for linha in bloco.splitlines():
        linha = re.sub(r"^\s*(?:[-•*]|\d+[.)])\s+", "", linha).strip()
        if not linha:
            continue
        novo = not atual or (atual.rstrip().endswith((".", "!", "?")) and re.match(f"[{_MAIUSC}\"0-9]", linha))
        if novo:
            if atual:
                itens.append(atual.strip())
            atual = linha
        else:
            atual += " " + linha
    if atual:
        itens.append(atual.strip())
    return itens


def _cabecalho(texto: str, r: Roteiro) -> None:
    linhas = [ln.strip() for ln in texto.strip().splitlines()]
    if not linhas:
        r.pendencias.append("Não achei o título do roteiro.")
        return
    titulo = linhas[0].lstrip("# ").strip()
    i = 1
    while i < len(linhas) and linhas[i] and linhas[i][0].islower():
        titulo += " " + linhas[i]
        i += 1
    r.titulo = re.sub(r"^Roteiro(?:\s+final)?\s*[—–-]\s*", "", titulo).strip()

    resto = "\n".join(linhas[i:])
    m_av = re.search(r"Avalia[çc][ãa]o\s*:", resto)
    m_cf = re.search(r"Cuidados factuais\s*:", resto, re.I)
    fim_resumo = m_av.start() if m_av else (m_cf.start() if m_cf else len(resto))
    r.resumo = desquebrar(resto[:fim_resumo])
    if m_av:
        r.avaliacao = desquebrar(resto[m_av.end(): m_cf.start() if m_cf else len(resto)])
        m_nota = re.search(r"(\d+(?:[.,]\d+)?)\s*/\s*10", r.avaliacao)
        if m_nota:
            r.nota = _num(m_nota.group(1))
        m_pf = re.search(r"(?:Ponto fraco|alerta de [^:]+)\s*:\s*(.*)", r.avaliacao, re.I)
        if m_pf:
            r.ponto_fraco = m_pf.group(0).strip()
    else:
        r.pendencias.append("Sem 'Avaliação:' (nota e ponto fraco).")
    if m_cf:
        r.cuidados_factuais = _itens_de_lista(resto[m_cf.end():])
    else:
        r.pendencias.append("Sem 'Cuidados factuais:'.")


def _personagens(descricao: str, excluir: set[str]) -> list[Personagem]:
    sem_aspas = re.sub(r'"[^"]*"', " ", descricao)
    padrao = re.compile(rf"\b([{_MAIUSC}]{{3,}}(?:\s+&?\s*[{_MAIUSC}]{{2,}})*)\b")
    achados = [m for m in padrao.finditer(sem_aspas) if m.group(1) not in excluir]
    pessoas: list[Personagem] = []
    for k, m in enumerate(achados):
        fim = achados[k + 1].start() if k + 1 < len(achados) else len(sem_aspas)
        trecho = sem_aspas[m.end():fim]
        trecho = re.split(r";|\.(?:\s|$)", trecho, maxsplit=1)[0]
        trecho = re.sub(r"^\s*,?\s*nomead[oa]s?(?:\s+na\s+primeira\s+apari[çc][ãa]o)?\s*,?\s*", "", trecho)
        trecho = trecho.strip(" ,:")
        nome = m.group(1).title().replace(" & ", " & ")
        if all(p.nome != nome for p in pessoas):
            pessoas.append(Personagem(nome=nome, descricao=trecho))
    return pessoas


def _cenas(bloco: str, r: Roteiro) -> None:
    posicoes = list(_RE_ITEM.finditer(bloco))
    for k, m in enumerate(posicoes):
        fim = posicoes[k + 1].start() if k + 1 < len(posicoes) else len(bloco)
        corpo = desquebrar(bloco[m.end():fim])
        mt = _RE_TEMPO_CENA.match(corpo)
        if not mt:
            r.pendencias.append(f"Cena {m.group(1)}: não achei o tempo no formato '0–3s:'.")
            r.parte_a.cenas.append(CenaRoteiro(int(m.group(1)), 0.0, 0.0, "", corpo))
            continue
        ini, fim_s, rotulo, desc = mt.groups()
        r.parte_a.cenas.append(
            CenaRoteiro(int(m.group(1)), _num(ini), _num(fim_s), (rotulo or "").strip().lower(), desc.strip())
        )
        m_tela = re.search(r"Na tela,?\s*sem narra[çc][ãa]o\s*:\s*(.*)", desc, re.I)
        if m_tela:
            r.parte_a.textos_tela_final = re.findall(r'"([^"]+)"', m_tela.group(1))


def _parte_a(texto: str, r: Roteiro) -> None:
    a = r.parte_a
    m_cenas = _RE_CENAS.search(texto)
    m_mus = _RE_MUSICA.search(texto)
    fim_desc = m_cenas.start() if m_cenas else (m_mus.start() if m_mus else len(texto))
    a.descricao_visual = desquebrar(texto[:fim_desc])

    m_tit = re.search(r'primeiro frame\s*:\s*"([^"]+)"', a.descricao_visual, re.I)
    if m_tit:
        a.titulo_tela = m_tit.group(1).strip()
    else:
        r.pendencias.append("Não achei o título da tela (\"visível no primeiro frame: ...\").")
    a.palavras_laranja = [
        p.strip() for p in re.findall(rf"\bcom\s+([{_MAIUSC}][{_MAIUSC} ]*?)\s+em\s+laranja", a.descricao_visual)
    ]
    if not a.palavras_laranja:
        r.pendencias.append("Não achei a palavra-chave do título em laranja (\"com PALAVRA em laranja\").")

    for frase in re.split(r"(?<=\.)\s+", a.descricao_visual):
        if re.search(r"todas as cenas", frase, re.I):
            a.objeto_central = frase.strip()
            break
    else:
        r.pendencias.append("Não achei o objeto visual central (\"... em todas as cenas\").")

    excluir = {p.upper() for p in a.palavras_laranja}
    a.personagens = _personagens(a.descricao_visual, excluir)
    if not a.personagens:
        r.pendencias.append("Não achei personagens nomeados em CAIXA ALTA na Parte A.")

    if m_cenas:
        _cenas(texto[m_cenas.end(): m_mus.start() if m_mus and m_mus.start() > m_cenas.end() else len(texto)], r)
    if not a.cenas:
        r.pendencias.append("Não achei a lista de cenas sincronizadas.")

    if m_mus:
        musica = desquebrar(texto[m_mus.start():])
        a.observacoes_musica = musica
        m = re.search(r'M[úu]sica[- ]tema\s+"([^"]+)"', musica, re.I)
        if m:
            a.musica_tema = m.group(1)
        m = re.search(r"volume\s+(\d+)", musica, re.I)
        if m:
            a.volume_musica = int(m.group(1))
        m = re.search(r"subir[^.;]*", musica, re.I)
        if m:
            a.subida_musica = m.group(0).strip()


def _parte_b(texto: str, r: Roteiro) -> None:
    b = r.parte_b
    m_narr = re.search(r"^.*Narra[çc][ãa]o.*:\s*$", texto, re.M | re.I)
    m_conf = re.search(r"^\s*Confer[êe]ncia do padr[ãa]o.*:?\s*$", texto, re.M | re.I)
    m_leg = re.search(r"^.*Legenda SEO.*pronta para colar\s*:\s*$", texto, re.M | re.I)
    if m_narr:
        cab = m_narr.group(0)
        m = re.search(r"velocidade\s+(\d+(?:[.,]\d+)?)\s*x", cab, re.I)
        if m:
            b.velocidade = _num(m.group(1))
        m = re.search(r"alvo de\s+(\d+)\s*[–—-]\s*(\d+)\s*segundos", cab, re.I)
        if m:
            b.alvo_min_s, b.alvo_max_s = _num(m.group(1)), _num(m.group(2))
        ini = m_narr.end()
    else:
        ini = 0
    fim_narr = m_conf.start() if m_conf else (m_leg.start() if m_leg else len(texto))
    b.narracao = desquebrar(texto[ini:fim_narr])
    if m_conf:
        b.conferencia_autor = _itens_de_lista(texto[m_conf.end(): m_leg.start() if m_leg else len(texto)])
    if m_leg:
        b.legenda_seo = desquebrar(texto[m_leg.end():])
        m = re.search(r"\bFontes?\s*:\s*(.+)$", b.legenda_seo)
        if m:
            b.fontes = m.group(1).strip()
    else:
        r.pendencias.append("Não achei a legenda SEO (\"Legenda SEO ... pronta para colar:\").")


def eh_formato_ab(texto: str) -> bool:
    return bool(_RE_PARTE_A.search(texto) and _RE_PARTE_B.search(texto))


def perfil_do_texto(texto: str) -> str:
    """'Perfil: YouTube longo' (ou 'Formato: YouTube longo') no roteiro marca o perfil longo."""
    return "youtube_longo" if re.search(r"(?:Perfil|Formato)\s*:\s*(?:v[íi]deo\s+)?(?:youtube\s+)?longo", texto, re.I) else "reels"


def ler_roteiro_ab(texto: str) -> Roteiro:
    """Separa um roteiro A/B nas partes do modelo. Não corrige nada do texto."""
    texto = normalizar_aspas(texto.replace("\r\n", "\n").replace("\f", "\n"))
    ma, mb = _RE_PARTE_A.search(texto), _RE_PARTE_B.search(texto)
    if not ma or not mb or mb.start() < ma.start():
        raise ErroRoteiro(
            "Este texto não está no formato A/B (faltam os títulos 'PARTE A' e 'PARTE B', nessa ordem).",
            "Mande no formato A/B ou peça a conversão de texto livre, que eu mostro para você aprovar.",
        )
    r = Roteiro(origem="ab", perfil=perfil_do_texto(texto))
    _cabecalho(texto[: ma.start()], r)
    _parte_a(texto[ma.end(): mb.start()], r)
    _parte_b(texto[mb.end():], r)
    if not r.parte_b.narracao:
        raise ErroRoteiro("A Parte B não tem narração.", "Cole a narração em bloco único depois do título da Parte B.")
    return r
