# Faixa Oculta Studio

Programa local que gera vídeos novos da Faixa Oculta a partir de um roteiro, mantendo o padrão
visual dos vídeos atuais, com um servidor MCP para agentes online comandarem o programa.

Estado em 18/12/2026:

| Módulo | Situação |
|---|---|
| 1. Diagnóstico | pronto |
| 2. Roteiro A/B | pronto; texto livre vira A/B pela IA (sem inventar fatos) e espera o seu OK |
| 3. Validação anti-flop | pronto |
| 4. Bíblia de personagens | pronto (pela assinatura via MCP, ou pela API) |
| 5. Cenas + conferência visual | pronto (pela assinatura via MCP, ou pela API) |
| 6. Narração anexada + sincronia | pronto |
| 7. Montagem e render | pronto (`fos video`): 9:16 e também 16:9, 1:1 e 4:5 com as cenas recompostas; só narração, com música, capa e versão leve |
| 8. Legenda e pacote | pronto |
| 9. Projetos, aprovações e log | pronto |
| 10. MCP | pronto |

Atualização (módulos 0–8, 18/12/2026): referência do #50 e traço liso em 4K; ficha facial com 4 expressões e
2 ângulos; expressão planejada por cena; conferência cena a cena (título medido entre 20% e 80%, faixa da legenda,
texto fora da tela, loop igual à capa) refazendo só a cena que falhou; cache de personagens e cenas aprovados;
moldes locais (cenas sem IA); formatos 16:9, 1:1 e 4:5 recompostos; perfil YouTube longo; texto livre e
revisão independente do roteiro.

Atualização (22/12/2026): mesa de som (música abre nas pausas e na tela final, sobe na frase certa, efeitos próprios,
estéreo e volume final sempre em -14 LUFS); câmera lenta e piscadas; conferência do vídeo pronto com folha de movimento;
prévia rápida; render reaproveitado; três opções de abertura e capa; aprendizado com os números dos posts;
`fos produzir`, que faz sozinho o que não depende de você.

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

Comandos novos (módulos 3–8):

```bash
fos novo texto-livre.txt               # texto livre: gera o pedido de conversão (assinatura) ou converte (API)
fos conversao conv-xxxx resposta.json  # entrega a conversão feita pelo Claude; o projeto nasce esperando o seu OK
fos novo roteiro.txt --perfil longo    # perfil YouTube longo: 3–5 min, 16:9, capítulos, sem loop
fos revisar <projeto>                  # revisão independente do roteiro (só aponta; não muda nada)
fos cenas <projeto> --moldes           # rascunho das cenas só com os moldes locais (sem IA, sem custo)
fos cenas <projeto> --formato youtube  # recompõe as cenas 9:16 aprovadas em 16:9 (ou quadrado, feed45)
./teste-mac.sh [--render]              # teste real no Mac (com --render: 6 s em cada formato)
```

Som, conferência e produção em sequência:

```bash
fos produzir <projeto> --audio narracao.m4a --musica musica.mp3   # faz o que der e para onde precisa de você
fos previa <projeto> --inicio 10 --fim 16   # rascunho rápido para olhar o movimento (não muda a etapa)
fos som <projeto> --musica outra.mp3        # refaz só o som em segundos, sem renderizar
fos som video-so-narracao.mp4 --musica m.mp3   # som novo num vídeo antigo (o original não muda)
fos aberturas <projeto>                     # 3 aberturas e capas; depois --resposta opcoes.json e --escolher 2
fos desempenho numeros.csv                  # CSV com vídeo e retenção/visualizações; gera aprendizados.md
```

O vídeo pronto é medido em `video/qualidade/` (`qualidade.md` e `movimento.png`, com começo, meio e fim de cada cena).
Volumes, efeitos e movimento se ajustam ou se desligam em `[som]` e em `[geracao] vida`.

Perfil YouTube longo: no roteiro, `Perfil: YouTube longo`; a cena que abre cada capítulo leva o rótulo
`capítulo N — Título`, e cada capítulo tem cenas marcadas gancho, conflito e virada. O pacote gera
`descricao-youtube.txt` com a legenda SEO e os capítulos.

Cada projeto fica numa pasta própria em `faixa-oculta/studio-projetos/`, com o roteiro original,
o roteiro separado, a validação, o estado das etapas e um `log.txt` em português.

## Narração

A narração padrão é a faixa que você anexa (m4a, mp3, wav...). Ela não é acelerada de novo.

```bash
fos narracao <projeto> ~/Downloads/narracao.mp3            # --tratar-voz para gravação de celular
```

Ainda não gravou? `fos narracao <projeto> --guia` usa a voz do próprio computador (no Mac, a voz em português do
sistema) para você ver o vídeo inteiro. É provisória: não é aprovada sozinha e não substitui uma gravação sua.

Quando gravar, mande a sua por cima: `fos produzir <projeto> --audio narracao.m4a`. Depois disso a voz-guia não entra mais no
lugar dela. Se a transcrição falhar, a narração que já estava no projeto fica como estava.

Refazer uma etapa tira o OK das que dependem dela (narração ou personagens: cenas, vídeo e pacote; cenas: vídeo e pacote;
vídeo ou som: pacote). Nenhum arquivo é apagado, e as cenas aprovadas com a mesma fala são reaproveitadas.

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
fos personagens 2026-12-18-belchior   # personagens/personagensNN.py + ficha.png (8 expressões, 3 poses)
fos aprovar 2026-12-18-belchior personagens
fos cenas 2026-12-18-belchior         # cenas/build.py + folha.png (uma miniatura por corte)
```

Cada etapa confere o código (só desenho), roda no kit sem gerar arquivos, manda a imagem para a IA conferir e
refaz até `max_regeracoes_por_cena` vezes. Se não resolver, para e mostra os problemas. Respostas iguais ficam em
cache na pasta do projeto (não paga duas vezes). No modo API, custo aproximado: personagens US$ 0,20–0,60, cenas US$ 0,50–2,00
por vídeo (Claude Opus 5.5), somado em `estado.json` → `custos_estimados`. Se o modelo principal recusar um pedido,
a API tenta sozinha um modelo reserva (fallback ligado por padrão).

Ferramentas: `enviar_roteiro`, `validar_padrao`, `enviar_narracao`, `gerar_personagens`,
`entregar_personagens`, `gerar_cenas`, `entregar_cenas`, `montar_video`, `previa_video`, `refazer_som`,
`opcoes_de_abertura`, `entregar_aberturas`, `escolher_abertura`, `desempenho`, `produzir`, `status_do_projeto`, `listar_projetos`, `aprovar_etapa`.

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

## Kit próprio do Studio

O Studio traz um kit completo de desenho (`src/faixa_oculta_studio/kit_proprio`): bonecos, cenários (rua, vitrine,
nove janelões, mapa, palco), objetos, movimento e legenda karaoke, com as fontes e o GSAP dentro (licenças junto).
É um desenho novo, no mesmo padrão visual do canal; o seu kit continua sendo o padrão e não é tocado. Para usar o
do Studio, ponha `kit = "studio"` em `[pastas]` no config.toml. O `CATALOGO.md` da pasta lista as peças.

O vídeo do Belchior em `exemplos/belchior/` (cenas e trilha original geradas por código) foi feito inteiro com ele.

## Linguagem de cinema

O padrão que o Julio aprovou em 20 e 21/12/2026, trazido do Studio do Mac para cá. O visual do canal não muda; muda onde a câmera
está e como ela anda.

- **Enquadramentos**: contra-plongée, plongée, close, plano holandês, sobre o ombro, plano aberto e mão gigante vindo na câmera. Pelo
  menos 4 por vídeo e nunca o mesmo em cortes seguidos.
- **Câmeras** em 4 camadas (fundo, meio, personagem, frente): crash zoom, contra, whip, dolly zoom, órbita e rampa, no máximo 8 por
  vídeo e nunca em cortes seguidos; entre elas, empurra, recua e varre, que chegam na palavra, passam um pouco e assentam.
- **Personagens**: 8 expressões, reação do rosto antes da palavra, cabelo com atraso, respiração e 8 ações (carimbar, bater a porta,
  rasgar, expulsar, amassar, virar as costas, cantar, comemorar).
- **Emendas** (novo): `sai="esquerda"` numa cena e `entra="esquerda"` na seguinte. O corte cai no meio do movimento.

Peças em `desenho/pecas/`: 993 (ponte com o kit), 995 (enquadramentos, câmeras, ações), 999 (rostos), 9990 (easing) e 9991 (emendas
e cena livre `fos_cine`). As regras que o Studio cobra estão em `desenho/cinema.py`; a cena que foge volta para corrigir. Nos outros
formatos (16:9, 1:1, 4:5) valem os moldes simples. Exemplo: a abertura do #52 (`videos/52-chop-suey`, cenas 0 a 4); as cenas 5 em
diante ainda usam a câmera provisória e serão recusadas pela conferência até serem refeitas.

De onde veio cada ideia das habilidades do GitHub: `CREDITOS.md`.

## Testes

```bash
pytest -n auto   # em paralelo (ou só pytest)
```
