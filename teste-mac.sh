#!/bin/zsh
# Teste real no Mac do Julio: todos os testes automáticos + os testes com o kit de verdade + conferência do #50.
# Uso (dentro de studio/): ./teste-mac.sh     As imagens saem em ../studio-projetos/_testes/
#                          ./teste-mac.sh --render   também renderiza 6 s em 16:9, 1:1 e 4:5 no HyperFrames
set -u
setopt pipefail
cd "${0:A:h}"
export PATH="$HOME/.local/bin:$HOME/.local/node/bin:$PATH"
export FOS_KIT_REAL="${0:A:h:h}/kit"
export FOS_SAIDA="${0:A:h:h}/studio-projetos/_testes"
mkdir -p "$FOS_SAIDA"
if [[ "${1:-}" == "--render" ]]; then export FOS_RENDER=1; fi
echo "== Testes automáticos (com o kit de verdade) =="
.venv/bin/python -m pytest -q -p no:cacheprovider 2>&1 | tail -4
T=$?
echo "== Conferência do vídeo de referência (#50) =="
.venv/bin/fos referencia conferir --numero 50 | grep -E '"igual"|"resumo"'
echo "== Imagens dos testes =="
ls -1 "$FOS_SAIDA"
if [[ -n "${FOS_RENDER:-}" ]]; then echo "== Render por formato (tamanho e tempo) =="; cat "$FOS_SAIDA"/modulo6-render-*.txt 2>/dev/null; fi
exit $T
