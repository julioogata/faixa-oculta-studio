# Kit próprio do Faixa Oculta Studio. O build.py de cada vídeo carrega este arquivo com exec(); HERE é a pasta do vídeo.
# Ordem: peças do kit, depois os personagens*.py do vídeo (que podem trocar desenhos.hair, desenhos.torso, desenhos.face).
import base64 as _b64
import glob as _glob
import json
import math
import os
import re
import types as _types

_KIT = os.path.join(HERE, "..", "kit")
for _n in ("base", "gente", "objetos", "cenarios", "movimento", "saida"):
    exec(compile(open(os.path.join(_KIT, "pecas", _n + ".py"), encoding="utf-8").read(), _n + ".py", "exec"))
for _arq in sorted(_glob.glob(os.path.join(_KIT, "pecas", "personagens*.py"))) + sorted(_glob.glob(os.path.join(HERE, "personagens*.py"))):
    exec(compile(open(_arq, encoding="utf-8").read(), os.path.basename(_arq), "exec"))
