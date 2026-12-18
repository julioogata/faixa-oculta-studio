"""Etapa 3: bíblia de personagens.

Para cada personagem do roteiro, a IA (Claude) escreve o desenho em Python no mesmo traço do kit
(personagensNN.py), ou reaproveita um personagem que o kit já tem. O Studio então:
1. confere e roda o código no kit (sem mexer no kit);
2. monta a ficha: rosto em close com 4 expressões + corpo inteiro em 3 poses, nome e traços;
3. manda a ficha (imagem) para a IA conferir se cada traço do roteiro aparece e se o padrão do canal se manteve;
4. se algo falhar, pede correção com a lista de problemas (até o limite de regerações do config);
5. deixa a etapa 'pronta' para o Julio aprovar. Nada é aprovado sozinho.
"""

from __future__ import annotations

import html
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..config import Config
from ..ia import ClienteBase, Pedido
from ..projeto import Projeto
from .kit import ErroDesenho, Kit, conferir_codigo, nome_valido
from .rasterizar import ErroRasterizar, para_png

EXPRESSOES = {  # nome -> parâmetros do person() do kit
    "neutra": {},
    "alegre": {"mouth": "grin", "brows": "up"},
    "surpresa": {"mouth": "o", "brows": "up", "lid": 0},
    "preocupada": {"mouth": "frown", "brows": "worried"},
}
POSES = {
    "parado": {},
    "braços para cima": {"arm_l": (130, None), "arm_r": (-130, None)},
    "de lado (espelhado)": {"flip": True, "arm_r": (-60, None)},
}

REGRAS = """Você desenha personagens para o canal Faixa Oculta (vídeos curtos sobre histórias da música brasileira).
O visual é fixo e não pode mudar: ilustração 2D feita à mão, contorno preto grosso, bonecos com corpo de palito e
cabeça grande, cores chapadas, fundo de papel pautado bege. Os desenhos são SVG escritos em Python, no kit de peças
cujo catálogo vem abaixo. Tudo é desenhado em 720x1280; o boneco fica em pé com os pés em (x, y), na escala s.

Como criar um personagem novo (siga o exemplo do arquivo de personagens mais recente, mais abaixo):
- Use person(pid, x, y, s, body=..., color=..., hairk=..., hairc=..., brows=..., mouth=..., ...) do kit e os
  ajudantes já existentes (recol para cor de pele, with_back para cabelo atrás da cabeça, _p para caminhos SVG).
- Cabelo, roupa e detalhes próprios entram trocando desenhos.hair / desenhos.torso / desenhos.face, como no exemplo,
  sempre caindo no original para os tipos que não são seus.
- Cada personagem é uma função def nome(pid, x, y, s, **kw) que aceita e repassa os parâmetros do person()
  (mouth, brows, lid, look, arm_l, arm_r, flip...) e devolve o SVG. O pid prefixa os ids (o kit anima por eles).
- Nomes de funções e tipos novos levam o sufixo numérico do vídeo (ex.: belchior51, "cabelo51") para não
  sobrescrever peças antigas. Não redefina funções que já existem no kit.
- Pessoas reais: traços reconhecíveis (cabelo, barba, óculos, roupa típica, instrumento), sem caricatura ofensiva.
- O código é só desenho: pode usar math, re e as peças do kit. Não abra arquivos, não importe outros módulos.
- Se o kit já tem o personagem (mesma pessoa, mesma fase da vida), reaproveite a função existente e não escreva
  código novo para ele.
"""

ESQUEMA_PERSONAGENS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "personagens": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "nome": {"type": "string"},
                    "funcao": {"type": "string"},
                    "reusado": {"type": "boolean"},
                    "tracos": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["nome", "funcao", "reusado", "tracos"],
                "additionalProperties": False,
            },
        },
        "codigo": {"type": "string"},
        "observacoes": {"type": "string"},
    },
    "required": ["personagens", "codigo", "observacoes"],
    "additionalProperties": False,
}

ESQUEMA_CONFERENCIA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "aprovado": {"type": "boolean"},
        "problemas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"personagem": {"type": "string"}, "problema": {"type": "string"}},
                "required": ["personagem", "problema"],
                "additionalProperties": False,
            },
        },
        "resumo": {"type": "string"},
    },
    "required": ["aprovado", "problemas", "resumo"],
    "additionalProperties": False,
}


@dataclass
class FichaPersonagem:
    nome: str
    funcao: str
    reusado: bool
    tracos: list[str]
    erros: list[str] = field(default_factory=list)


@dataclass
class ResultadoPersonagens:
    personagens: list[FichaPersonagem]
    arquivo_codigo: str  # nome do personagensNN.py (vazio se todos foram reaproveitados)
    tentativas: int
    aprovado_pela_conferencia: bool
    problemas: list[dict[str, str]]
    custo_usd: float
    observacoes: str = ""
    numero: int = 0


def _pedido_desenho(kit: Kit, projeto: Projeto, numero: int, correcao: str = "") -> Pedido:
    r = projeto.roteiro()
    a = r.parte_a
    linhas = [f"Vídeo #{numero}: {r.titulo}", f"Sufixo dos nomes novos: {numero}", "", "Personagens do roteiro:"]
    linhas += [f"- {p.nome}: {p.descricao}" for p in a.personagens]
    if a.objeto_central:
        linhas += ["", f"Objeto central (aparece em todas as cenas; não é personagem): {a.objeto_central}"]
    linhas += ["", "Cenas previstas (para saber poses e roupas):"]
    linhas += [f"{c.numero}. {c.descricao}" for c in a.cenas]
    linhas += ["", f"O arquivo novo vai se chamar personagens{numero}.py. Liste em 'personagens' todos os personagens do "
               "roteiro (novos e reaproveitados), com a função e os traços que fazem cada um ser reconhecido. "
               "Em 'codigo' vai o arquivo inteiro (vazio se todos forem reaproveitados)."]
    if correcao:
        linhas += ["", "A versão anterior teve estes problemas. Corrija todos e devolva o arquivo inteiro de novo:", correcao]
    fixo = [REGRAS, "CATÁLOGO DO KIT (uma linha por peça):\n\n" + kit.catalogo(),
            "EXEMPLO (arquivo de personagens mais recente do kit):\n\n```python\n" + kit.exemplo_personagens() + "\n```"]
    return Pedido(fixo=fixo, mensagem="\n".join(linhas), esquema=ESQUEMA_PERSONAGENS, esforco="high")


def _chamadas_ficha(fichas: list[FichaPersonagem]) -> dict[str, str]:
    chamadas: dict[str, str] = {}
    for i, f in enumerate(fichas):
        for j, (nome, kw) in enumerate(EXPRESSOES.items()):
            chamadas[f"{i}-rosto-{j}"] = f'{f.funcao}("fr{i}{j}", 0, 0, 1.0, **{kw!r})'
        for j, (nome, kw) in enumerate(POSES.items()):
            chamadas[f"{i}-pose-{j}"] = f'{f.funcao}("fp{i}{j}", 0, 0, 1.0, **{kw!r})'
    return chamadas


def montar_ficha_svg(fichas: list[FichaPersonagem], desenhos: dict[str, str]) -> str:
    """Folha de 1080 de largura: por personagem, 4 rostos em close e 3 poses de corpo inteiro."""
    larg, alt_rosto, alt_corpo, alt_titulo = 1080, 300, 520, 90
    bloco = alt_titulo + alt_rosto + alt_corpo + 30
    altura = max(bloco * len(fichas), 200)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{altura}" viewBox="0 0 {larg} {altura}">',
              f'<rect width="{larg}" height="{altura}" fill="#ECE4CF"/>',
              "<style>text{font-family:Inter,Helvetica,Arial,sans-serif;fill:#221d19}</style>"]
    for i, f in enumerate(fichas):
        y0 = i * bloco
        tracos = html.escape("; ".join(f.tracos))[:150]
        partes.append(f'<text x="24" y="{y0 + 44}" font-size="34" font-weight="900">{html.escape(f.nome.upper())}'
                      f'<tspan font-size="20" font-weight="400"> · {html.escape(f.funcao)}{" (do kit)" if f.reusado else " (novo)"}</tspan></text>')
        partes.append(f'<text x="24" y="{y0 + 76}" font-size="18">{tracos}</text>')
        for j, nome in enumerate(EXPRESSOES):
            x = j * (larg / 4)
            svg = desenhos.get(f"{i}-rosto-{j}", "")
            partes.append(_celula(svg, x, y0 + alt_titulo, larg / 4, alt_rosto, "-150 -640 300 400", nome))
        for j, nome in enumerate(POSES):
            x = j * (larg / 3)
            svg = desenhos.get(f"{i}-pose-{j}", "")
            partes.append(_celula(svg, x, y0 + alt_titulo + alt_rosto, larg / 3, alt_corpo, "-260 -660 520 700", nome))
    partes.append("</svg>")
    return "\n".join(partes)


def _celula(svg: str, x: float, y: float, w: float, h: float, recorte: str, legenda: str) -> str:
    if not svg or svg.startswith("ERRO"):
        conteudo = (f'<text x="{w / 2:.0f}" y="{h / 2:.0f}" text-anchor="middle" font-size="18" fill="#C0392B">'
                    f'{html.escape((svg or "sem desenho")[:60])}</text>')
    else:
        conteudo = f'<svg x="0" y="0" width="{w:.0f}" height="{h - 30:.0f}" viewBox="{recorte}">{svg}</svg>'
    return (f'<g transform="translate({x:.0f},{y:.0f})"><rect x="6" y="0" width="{w - 12:.0f}" height="{h - 8:.0f}" '
            f'rx="10" fill="#F3E9D2" stroke="#221d19" stroke-width="2"/>{conteudo}'
            f'<text x="{w / 2:.0f}" y="{h - 18:.0f}" text-anchor="middle" font-size="18">{html.escape(legenda)}</text></g>')


def _pedido_conferencia(projeto: Projeto, fichas: list[FichaPersonagem], imagem: Path) -> Pedido:
    r = projeto.roteiro()
    linhas = ["Confira esta ficha de personagens do canal Faixa Oculta.",
              "Para cada personagem: o roteiro pede os traços abaixo. Eles aparecem e dá para reconhecer a pessoa?",
              "Confira também o padrão do canal: contorno preto grosso, cores chapadas, corpo de palito, cabeça grande, "
              "nada cortado ou fora do lugar (cabelo solto da cabeça, olhos fora do rosto, braço quebrado), "
              "e as 4 expressões precisam ser diferentes entre si.", ""]
    descr = {p.nome: p.descricao for p in r.parte_a.personagens}
    for f in fichas:
        linhas.append(f"- {f.nome} ({f.funcao}): roteiro diz '{descr.get(f.nome, '')}'; traços: {'; '.join(f.tracos)}")
    linhas += ["", "Aprove só se não houver nenhum problema. Descreva cada problema de forma que dê para corrigir no código."]
    return Pedido(fixo=[REGRAS], mensagem="\n".join(linhas), imagens=[imagem], esquema=ESQUEMA_CONFERENCIA, esforco="high",
                  max_tokens=16000)


def pedido_personagens(config: Config, projeto: Projeto, kit: Kit | None = None, numero: int | None = None) -> tuple[Pedido, int]:
    """O pedido para quem for desenhar (a API ou o Claude da assinatura pelo MCP) e o número do vídeo."""
    kit = kit or Kit(config.pastas.kit)
    numero = numero or kit.ultimo_numero() + 1
    return _pedido_desenho(kit, projeto, numero), numero


def gerar_personagens(config: Config, projeto: Projeto, cliente: ClienteBase, kit: Kit | None = None,
                      numero: int | None = None, conferir_visual: bool = True,
                      limite: int | None = None) -> ResultadoPersonagens:
    projeto.pode_comecar("personagens")
    kit = kit or Kit(config.pastas.kit)
    numero = numero or kit.ultimo_numero() + 1
    pasta = projeto.pasta / "personagens"
    pasta.mkdir(exist_ok=True)
    limite = limite or max(1, config.geracao.max_regeracoes_por_cena)
    existentes = kit.funcoes_existentes()
    gasto_inicial = cliente.gasto_usd
    correcao, problemas, aprovado = "", [], False
    fichas: list[FichaPersonagem] = []
    codigo, obs, nome_arq = "", "", f"personagens{numero}.py"
    tentativa = 0
    for tentativa in range(1, limite + 1):
        projeto.log.info("personagens", f"Pedindo os personagens à IA (tentativa {tentativa} de {limite}).")
        dados = cliente.pedir(_pedido_desenho(kit, projeto, numero, correcao), usar_cache=not correcao).json()
        fichas = [FichaPersonagem(nome=p["nome"], funcao=p["funcao"], reusado=bool(p["reusado"]), tracos=list(p["tracos"]))
                  for p in dados["personagens"]]
        codigo, obs = dados.get("codigo", ""), dados.get("observacoes", "")
        problemas = _problemas_de_codigo(fichas, codigo, existentes, projeto)
        desenhos: dict[str, str] = {}
        if not problemas:
            try:
                desenhos = kit.desenhar(_chamadas_ficha(fichas), {nome_arq: codigo} if codigo.strip() else None)
            except ErroDesenho as e:
                problemas = [{"personagem": "(arquivo)", "problema": e.mensagem}]
        for k, svg in desenhos.items():
            if svg.startswith("ERRO"):
                i = int(k.split("-")[0])
                fichas[i].erros.append(svg)
                problemas.append({"personagem": fichas[i].nome, "problema": f"{k}: {svg}"})
        if codigo.strip():
            (pasta / nome_arq).write_text(codigo, encoding="utf-8")
        svg_ficha = montar_ficha_svg(fichas, desenhos)
        (pasta / "ficha.svg").write_text(svg_ficha, encoding="utf-8")
        if not problemas and conferir_visual:
            try:
                png = para_png(pasta / "ficha.svg", pasta / "ficha.png")
                conf = cliente.pedir(_pedido_conferencia(projeto, fichas, png)).json()
                problemas = list(conf["problemas"]) if not conf["aprovado"] else []
                aprovado = bool(conf["aprovado"]) and not problemas
                projeto.log.info("personagens", f"Conferência visual: {conf['resumo']}")
            except ErroRasterizar as e:
                problemas, aprovado = [], False
                projeto.log.aviso("personagens", f"Sem conferência automática: {e.mensagem}")
                break
        elif not problemas:
            aprovado = False
            break
        if aprovado:
            break
        correcao = "\n".join(f"- {p['personagem']}: {p['problema']}" for p in problemas)
        projeto.log.aviso("personagens", f"Tentativa {tentativa}: {len(problemas)} problema(s). " + correcao.replace("\n", " "))
    custo = round(cliente.gasto_usd - gasto_inicial, 4)
    resultado = ResultadoPersonagens(personagens=fichas, arquivo_codigo=nome_arq if codigo.strip() else "",
                                     tentativas=tentativa, aprovado_pela_conferencia=aprovado, problemas=problemas,
                                     custo_usd=custo, observacoes=obs, numero=numero)
    (pasta / "personagens.json").write_text(json.dumps(asdict(resultado), ensure_ascii=False, indent=2), encoding="utf-8")
    projeto.estado.custos_estimados["personagens"] = round(projeto.estado.custos_estimados.get("personagens", 0) + custo, 4)
    arquivos = [f"personagens/{n}" for n in ("ficha.svg", "ficha.png", "personagens.json", resultado.arquivo_codigo)
                if n and (pasta / n).exists()]
    if problemas:
        projeto.marcar("personagens", "parada",
                       f"Parei depois de {tentativa} tentativa(s): {len(problemas)} problema(s) na ficha. Você decide.", arquivos)
    else:
        msg = "Ficha pronta e conferida pela IA." if aprovado else "Ficha pronta (sem conferência automática)."
        projeto.marcar("personagens", "pronta", f"{msg} Olhe a ficha.png e aprove.", arquivos)
        if projeto.estado.aprovar_tudo and aprovado:
            projeto.aprovar("personagens", por="aprovar tudo")
    projeto.salvar()
    return resultado


def _problemas_de_codigo(fichas: list[FichaPersonagem], codigo: str, existentes: set[str],
                         projeto: Projeto) -> list[dict[str, str]]:
    problemas: list[dict[str, str]] = []
    nomes_roteiro = {p.nome.lower() for p in projeto.roteiro().parte_a.personagens}
    nomes_ficha = {f.nome.lower() for f in fichas}
    for faltando in sorted(nomes_roteiro - nomes_ficha):
        problemas.append({"personagem": faltando, "problema": "personagem do roteiro sem ficha"})
    for f in fichas:
        if not nome_valido(f.funcao):
            problemas.append({"personagem": f.nome, "problema": f"nome de função inválido: {f.funcao}"})
        elif f.reusado and f.funcao not in existentes:
            problemas.append({"personagem": f.nome, "problema": f"marcado como do kit, mas o kit não tem {f.funcao}()"})
        elif not f.reusado and f"def {f.funcao}(" not in codigo:
            problemas.append({"personagem": f.nome, "problema": f"a função {f.funcao}() não está no código"})
        elif not f.reusado and f.funcao in existentes:
            problemas.append({"personagem": f.nome, "problema": f"{f.funcao}() já existe no kit; use um nome com o sufixo do vídeo"})
    if codigo.strip():
        problemas += [{"personagem": "(código)", "problema": p} for p in conferir_codigo(codigo)]
    return problemas
