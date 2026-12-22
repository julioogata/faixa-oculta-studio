"""Trilha original da demonstração: violão dedilhado, baixo e percussão leve, tudo gerado por código (só Python).

Não é "Como Nossos Pais" nem imita a melodia dela. Uso: python trilha.py musica.wav [segundos]
"""

import array
import math
import random
import sys
import wave

SR, BPM = 32000, 92
ACORDES = (("Lá m", (45, 57, 60, 64, 69)), ("Fá", (41, 57, 60, 65, 69)), ("Dó", (48, 55, 60, 64, 67)), ("Sol", (43, 55, 59, 62, 67)),
           ("Ré m", (50, 57, 62, 65, 69)), ("Lá m", (45, 57, 60, 64, 69)), ("Mi", (40, 56, 59, 64, 68)), ("Lá m", (45, 57, 60, 64, 72)))
DEDILHADO = (0, 2, 3, 4, 3, 2, 4, 3)  # qual corda em cada colcheia


def corda(midi, dur, rng, brilho=.5):
    """Corda dedilhada (Karplus-Strong)."""
    n = max(2, round(SR / (440 * 2 ** ((midi - 69) / 12)) - .5))
    buf = [rng.uniform(-1, 1) for _ in range(n)]
    for _ in range(2):  # dedo, não palheta: tira o chiado do ataque
        buf = [brilho * buf[k] + (1 - brilho) * buf[k - 1] for k in range(n)]
    out, i = [0.0] * int(dur * SR), 0
    for k in range(len(out)):
        v = buf[i]
        out[k] = v
        j = i + 1 if i + 1 < n else 0
        buf[i] = .4982 * (v + buf[j])
        i = j
    fim = min(len(out), int(.05 * SR))
    for k in range(fim):
        out[-1 - k] *= k / fim
    return out


def gerar(segundos):
    rng = random.Random(1976)
    total = int(segundos * SR)
    esq, dir_ = [0.0] * total, [0.0] * total

    def soma(som, t, ganho, pan):
        ini = int(t * SR)
        a, b = ganho * math.cos(pan * math.pi / 2), ganho * math.sin(pan * math.pi / 2)
        for k in range(min(len(som), total - ini)):
            esq[ini + k] += som[k] * a
            dir_[ini + k] += som[k] * b

    colcheia, memoria, t, passo = 30 / BPM, {}, 0.0, 0

    def nota(m, d, br=.5):
        if (m, d, br) not in memoria:
            memoria[(m, d, br)] = corda(m, d, rng, br)
        return memoria[(m, d, br)]

    vassoura = [rng.uniform(-1, 1) * math.exp(-k / (SR * .035)) for k in range(int(.14 * SR))]
    bumbo = [math.sin(2 * math.pi * (52 + 50 * math.exp(-k / (SR * .02))) * k / SR) * math.exp(-k / (SR * .09)) for k in range(int(.35 * SR))]
    while t < segundos:
        acorde = ACORDES[(passo // 8) % len(ACORDES)][1]
        k = passo % 8
        soma(nota(acorde[DEDILHADO[k]], 1.6), t + rng.uniform(0, .008), .5 if k else .6, .38)
        if k in (0, 5):
            soma(nota(acorde[0] - (12 if acorde[0] > 45 else 0), 1.2, .3), t, .75, .5)
        if passo >= 16:  # a percussão entra depois dos primeiros compassos
            if k in (0, 4):
                soma(bumbo, t, .32, .5)
            soma(vassoura, t, .11 if k in (2, 6) else .035, .62)
        if passo >= 32 and k in (0, 3, 6):  # segunda voz, mais aguda, do outro lado
            soma(nota(acorde[4 if k == 0 else 3 if k == 3 else 2] + 12, 1.4), t + .012, .3, .72)
        t += colcheia
        passo += 1
    pico = max(max(map(abs, esq)), max(map(abs, dir_)))
    fim = int(1.2 * SR)
    dados = array.array("h")
    for k in range(total):
        g = .7 / pico * min(1, (total - k) / fim) * 32767
        dados.append(int(esq[k] * g))
        dados.append(int(dir_[k] * g))
    return dados


if __name__ == "__main__":
    dados = gerar(float(sys.argv[2]) if len(sys.argv) > 2 else 60)
    with wave.open(sys.argv[1], "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(dados.tobytes())
