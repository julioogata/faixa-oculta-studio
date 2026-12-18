# Faixa Oculta Studio

Programa local que gera vídeos novos da Faixa Oculta a partir de um roteiro, mantendo o padrão
visual dos vídeos atuais, com um servidor MCP para agentes online comandarem o programa.

Estado em 18/12/2026:

| Módulo | Situação |
|---|---|
| 1. Diagnóstico | pronto |
| 2. Roteiro A/B | pronto (texto livre chega com o módulo de IA) |
| 3. Validação anti-flop | pronto |
| 4. Bíblia de personagens | em construção (precisa da chave de API) |
| 5. Cenas + conferência visual | em construção (precisa da chave de API) |
| 6. Narração anexada + sincronia | pronto |
| 7. Montagem e render | mixagem, render 1080x1920 e versão leve prontos; falta montar a composição a partir das cenas |
| 8. Legenda e pacote | pronto |
| 9. Projetos, aprovações e log | pronto |
| 10. MCP | pronto (as ferramentas das etapas em construção respondem "indisponível") |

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

Ferramentas: `enviar_roteiro`, `validar_padrao`, `enviar_narracao`, `gerar_personagens`,
`gerar_cenas`, `montar_video`, `status_do_projeto`, `listar_projetos`, `aprovar_etapa`.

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
