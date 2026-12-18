# Faixa Oculta Studio

Programa local que gera vídeos novos da Faixa Oculta a partir de um roteiro, mantendo o padrão
visual dos vídeos atuais, com um servidor MCP para agentes online comandarem o programa.

Estado em 18/12/2026:

| Módulo | Situação |
|---|---|
| 1. Diagnóstico | pronto |
| 2. Roteiro A/B | pronto (texto livre chega com o módulo de IA) |
| 3. Validação anti-flop | pronto |
| 4. Bíblia de personagens | pronto (pela assinatura via MCP, ou pela API) |
| 5. Cenas + conferência visual | pronto (pela assinatura via MCP, ou pela API) |
| 6. Narração anexada + sincronia | pronto |
| 7. Montagem e render | mixagem, render 1080x1920 e versão leve prontos; falta montar a composição a partir das cenas |
| 8. Legenda e pacote | pronto |
| 9. Projetos, aprovações e log | pronto |
| 10. MCP | pronto (`montar_video` responde "indisponível" até o módulo 7 terminar) |

## Instalar (no Mac)

```bash
cd "~/Desktop/Skills Claudio/faixa-oculta/studio"
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,mcp]"
fos diagnostico
```

O `fos diagnostico` confere Python, ffmpeg, Node, HyperFrames e as pastas da Faixa Oculta.
Ele não instala nada: só diz o que falta.

## Configurar

Opcional. Sem arquivo, valem os padrões do pacote (volume 18, cenas até 4 s, 1,20x...).

```bash
mkdir -p ~/.faixa-oculta-studio
cp exemplos/config.toml ~/.faixa-oculta-studio/config.toml
cp exemplos/chaves.toml ~/.faixa-oculta-studio/chaves.toml   # chaves de API, fora do repositório
```

## Gerar um vídeo novo (até onde já existe)

```bash
fos novo roteiro-belchior.txt          # cria o projeto e separa o roteiro em partes
# confira studio-projetos/<projeto>/roteiro.md
fos aprovar <projeto> roteiro
fos validar <projeto>                  # checklist anti-flop item a item; para se algo falhar
fos aprovar <projeto> validacao        # ou --excecao <item> --motivo "..." para seguir mesmo assim
fos status <projeto>
fos listar
```

Cada projeto fica numa pasta própria em `faixa-oculta/studio-projetos/`, com o roteiro original,
o roteiro separado, a validação, o estado das etapas e um `log.txt` em português.

## Narração

A narração padrão é a faixa que você anexa (m4a, mp3, wav...). Ela não é acelerada de novo.

```bash
fos narracao <projeto> ~/Downloads/narracao.mp3            # --tratar-voz para gravação de celular
```

Sai `audio/cenas.txt` com uma cena por frase (o corte nunca cai no meio da frase), as batidas
visuais dentro de cada cena (nenhum trecho passa de 4 s sem mudança) e as diferenças entre o
roteiro e o que foi falado. A legenda karaoke usa sempre a grafia do roteiro.

## Agentes online (MCP)

## Personagens e cenas (IA)

**Padrão: pela sua assinatura do Claude, sem custo extra.** O Claude Code/Desktop, ligado ao Studio pelo MCP,
chama `gerar_personagens`, recebe o pedido pronto (regras do canal, catálogo do kit, roteiro, tempos), desenha e
entrega com `entregar_personagens`. O Studio confere o código, desenha a ficha e devolve a imagem para o Claude
olhar e corrigir. O mesmo vale para `gerar_cenas` / `entregar_cenas`. No terminal: `fos personagens PROJETO`
grava o pedido em `personagens/pedido.md`, e `fos entregar PROJETO personagens resposta.json` confere a resposta.

**Opcional: pela API da Anthropic (cobra por uso).** Ponha `provedor_desenho = "api"` em `[geracao]` e a chave em
`~/.faixa-oculta-studio/chaves.toml` (`anthropic = "..."`) ou faça `ant auth login`. Aí o Studio faz tudo sozinho.
A chave nunca passa pelo MCP. Nos dois modos a IA escreve no traço do kit, sem mudar o kit:

```
fos personagens 2026-12-18-belchior   # personagens/personagensNN.py + ficha.png (4 expressões, 3 poses)
fos aprovar 2026-12-18-belchior personagens
fos cenas 2026-12-18-belchior         # cenas/build.py + folha.png (uma miniatura por corte)
```

Cada etapa confere o código (só desenho), roda no kit sem gerar arquivos, manda a imagem para a IA conferir e
refaz até `max_regeracoes_por_cena` vezes. Se não resolver, para e mostra os problemas. Respostas iguais ficam em
cache na pasta do projeto (não paga duas vezes). No modo API, custo aproximado: personagens US$ 0,20–0,60, cenas US$ 0,50–2,00
por vídeo (Claude Opus 5.5), somado em `estado.json` → `custos_estimados`. Se o modelo principal recusar um pedido,
a API tenta sozinha um modelo reserva (fallback ligado por padrão).

Ferramentas: `enviar_roteiro`, `validar_padrao`, `enviar_narracao`, `gerar_personagens`,
`entregar_personagens`, `gerar_cenas`, `entregar_cenas`, `montar_video`, `status_do_projeto`, `listar_projetos`, `aprovar_etapa`.

Claude Desktop (no Mac): em Configurações > Desenvolvedor > Editar configuração, acrescente:

```json
{
  "mcpServers": {
    "faixa-oculta-studio": {
      "command": "/Users/julio/Desktop/Skills Claudio/faixa-oculta/studio/.venv/bin/fos",
      "args": ["mcp"]
    }
  }
}
```

Para agentes na web (ChatGPT etc.), `fos mcp --http` abre o servidor só em 127.0.0.1; expor
para fora exige um túnel com senha, que só será montado com o seu OK.
As chaves de API nunca passam pelo MCP.

## Testes

```bash
pytest
```
