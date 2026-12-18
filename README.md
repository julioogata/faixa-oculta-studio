# Faixa Oculta Studio

Programa local que gera vídeos novos da Faixa Oculta a partir de um roteiro, mantendo o padrão
visual dos vídeos atuais, com um servidor MCP para agentes online comandarem o programa.

Estado: módulos 1 (diagnóstico), 2 (roteiro A/B), 3 (validação anti-flop) e 9 (projetos e
aprovações) prontos. Personagens, cenas, narração, render, pacote e MCP vêm a seguir.

## Instalar (no Mac)

```bash
cd "~/Desktop/Skills Claudio/faixa-oculta/studio"
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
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

## Testes

```bash
pytest
```
