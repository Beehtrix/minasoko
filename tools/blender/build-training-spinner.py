"""
Boneco giratório de treino: um poste grosso fincado no chão com dois colares de madeira que giram em
volta dele, cada um com um braço de bambu e uma almofada de palha amarrada na ponta. O braço alto
pede para a Nagi se abaixar (ou rolar por baixo); o baixo, para pular. É o boneco que revida no
pátio do dojo.

Duas peças no mesmo .glb, porque o jogo gira os braços em volta do poste:
  post   o poste redondo com a cabeça chanfrada, os pinos de parada dos colares, pedras e cunhas no pé
  arms   os dois colares e os dois braços (origem no eixo do poste, no chão): o alto aponta para +z e
         o baixo para -z, como o jogo espera (o código gira o nó em volta do y)

As medidas seguem SPINNER_SIZE e trainingConfig em frontend/src/combat/training-spinner.ts e
frontend/src/data/config.ts (poste de 1,75 m e 0,09 m de raio, colar de 0,14 m, braço alto a
1,30 m, baixo a 0,35 m, 1,15 m do eixo até a ponta).

Jogo: a colisão é feita pelo código (um cilindro do raio do colar, do chão ao topo); a caixa aqui é
só para a prévia. Os braços não têm colisão: o acerto deles é o teste de segmento do código.

Rodar:  blender -b -P tools/blender/build-training-spinner.py   (ou: npm run assets:build -- training-spinner)
Gera:   assets-src/training-spinner.blend, frontend/public/assets/models/training-spinner.glb,
        docs/previews/training-spinner.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
POST_R, POST_H = 0.09, 1.75
COLLAR_R, COLLAR_H = 0.14, 0.16
HIGH_AT, LOW_AT = 1.30, 0.35
ARM_LEN, ARM_R = 1.15, 0.045
PAD_LEN, PAD_R = 0.34, 0.1
BUDGET = 2400

rng = random.Random(11)


def count(b, mat):
    return len(b.mb(mat).faces)


def remap(b, mat, first, fn):
    """Aplica `fn(u, v)` nos UVs das faces de `mat` criadas desde `first`."""
    mb = b.mb(mat)
    for i in range(first, len(mb.faces)):
        mb.uvs[i] = [fn(u, v) for u, v in mb.uvs[i]]


def ring_at(y, r, n=14):
    return [(r * math.sin(2 * math.pi * k / n), y, r * math.cos(2 * math.pi * k / n)) for k in range(n + 1)]


def stone(b, cx, cz, rx, rz, h, rot):
    """Pedra solta calçando o poste: tronco de pirâmide baixo, girado `rot` graus."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(u, v, k, y):
        x, z = u * rx * k, v * rz * k
        return (cx + x * c - z * s, y, cz + x * s + z * c)

    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for (u0, v0), (u1, v1) in zip(corners, corners[1:] + corners[:1]):
        mid = at((u0 + u1) / 2, (v0 + v1) / 2, 1, 0)
        b.quad(S.GRANITE, [at(u0, v0, 1, 0), at(u1, v1, 1, 0), at(u1, v1, 0.6, h), at(u0, v0, 0.6, h)],
               out=(mid[0] - cx, 0.4, mid[2] - cz))
    b.quad(S.GRANITE, [at(u, v, 0.6, h) for u, v in corners], out=(0, 1, 0))


def build_post():
    b = Building('post')
    # Poste roliço, afinando um pouco, com a cabeça chanfrada e uma tampa de corda contra a chuva
    AD.column(b, S.DARK, 0, 0, 0.0, POST_H - 0.08, POST_R + 0.012, POST_R, n=10)
    AD.lathe(b, S.DARK, 0, 0, [(POST_R, POST_H - 0.08), (POST_R * 0.7, POST_H), (0.0, POST_H + 0.01)], n=10)
    AD.rope(b, S.DARK, ring_at(POST_H - 0.13, POST_R + 0.01), 0.014, n=4)
    # Pinos de parada: um em cima e um embaixo de cada colar, segurando a altura dele
    for y in (HIGH_AT - COLLAR_H / 2 - 0.03, HIGH_AT + COLLAR_H / 2 + 0.03, LOW_AT - COLLAR_H / 2 - 0.03,
              LOW_AT + COLLAR_H / 2 + 0.03):
        a = rng.uniform(0, math.pi)
        dx, dz = math.sin(a), math.cos(a)
        AD.rope(b, S.WOOD, [(-dx * (POST_R + 0.05), y, -dz * (POST_R + 0.05)), (dx * (POST_R + 0.05), y, dz * (POST_R + 0.05))],
                0.016, n=5, caps=True)
    # Cunhas batidas no pé e pedras calçando
    for a in (20, 140, 260):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pr = [(POST_R + 0.004, 0.0), (POST_R + 0.06, 0.0), (POST_R + 0.004, 0.17)]
        AD.extrude(b, S.WOOD, pr, (0, 0, 0), (s, 0, c), (0, 1, 0), 0.045)
    for cx, cz, rx, rz, hh, rot in ((0.21, 0.05, 0.15, 0.12, 0.19, 10), (-0.18, 0.14, 0.13, 0.11, 0.16, -25),
                                    (-0.07, -0.22, 0.16, 0.12, 0.21, 65), (0.16, -0.19, 0.11, 0.1, 0.14, 35)):
        stone(b, cx, cz, rx, rz, hh, rot)
    b.col_box((-0.2, 0, -0.2), (0.2, POST_H, 0.2))
    return b


def collar(b, y):
    """Colar de madeira em volta do poste: um anel grosso com duas cintas de corda."""
    h = COLLAR_H / 2
    AD.lathe(b, S.WOOD, 0, 0, [(COLLAR_R * 0.9, y - h), (COLLAR_R, y - h + 0.02), (COLLAR_R, y + h - 0.02),
                               (COLLAR_R * 0.9, y + h)], n=12, caps='yY')
    for dy in (-h + 0.035, h - 0.035):
        AD.rope(b, S.DARK, ring_at(y + dy, COLLAR_R + 0.006, n=12), 0.011, n=4)


def bamboo_arm(b, y, sign, stalk):
    """Braço de bambu saindo do colar para `sign`·z, com nós, a amarra no colar e a almofada de palha na ponta."""
    a = Vector((0, y, sign * (COLLAR_R - 0.03)))
    c = Vector((0, y - 0.015, sign * ARM_LEN))
    d = (c - a).normalized()
    circ = 2 * math.pi * ARM_R / T

    def stalk_uv(u, v):
        return ((stalk + 0.1 + 0.8 * min(1.0, u / circ)) / 16, v + 0.13 * stalk)

    first = count(b, S.BAMBOO)
    AD.rope(b, S.BAMBOO, [a, c], [ARM_R, ARM_R * 0.88], n=7, caps=True)
    remap(b, S.BAMBOO, first, stalk_uv)
    for k in (0.36, 0.7):          # nós
        p = a + d * (ARM_LEN * k)
        first = count(b, S.BAMBOO)
        AD.rope(b, S.BAMBOO, [p - d * 0.012, p + d * 0.012], ARM_R * 1.16, n=7)
        remap(b, S.BAMBOO, first, lambda u, v: ((stalk + 0.1 + 0.8 * min(1.0, u / (circ * 1.16))) / 16, 0.02))
    # Calço de madeira e amarra prendendo o bambu no colar
    p = a + d * 0.05
    AD.rope(b, S.DARK, [p - d * 0.04, p, p + d * 0.04], [ARM_R + 0.012, ARM_R + 0.02, ARM_R + 0.012], n=7)
    # Almofada de palha: um feixe amarrado nas duas pontas e no meio, cobrindo o fim do bambu
    p0 = c - d * PAD_LEN
    ts = (-0.03, 0.1, 0.4, 0.6, 0.9, 1.03)
    radii = (0.55, 0.95, 1.08, 1.08, 0.95, 0.55)
    AD.rope(b, S.THATCH, [p0 + d * (PAD_LEN * t) for t in ts], [PAD_R * k for k in radii], n=10, caps=True, swap_uv=True)
    for t in (0.12, 0.5, 0.88):
        q = p0 + d * (PAD_LEN * t)
        r = PAD_R * (0.98 if t != 0.5 else 1.1)
        ring = [q + Vector((math.cos(2 * math.pi * k / 10) * r, math.sin(2 * math.pi * k / 10) * r, 0)) for k in range(11)]
        AD.rope(b, S.DARK, ring, 0.012, n=4)
    # Fiapos soltos da almofada
    for _ in range(5):
        ang = rng.uniform(0, 2 * math.pi)
        q = p0 + d * (PAD_LEN * rng.uniform(0.15, 0.85))
        out = Vector((math.cos(ang), math.sin(ang), 0))
        AD.rope(b, S.THATCH, [q + out * PAD_R, q + out * (PAD_R + rng.uniform(0.04, 0.07)) + d * rng.uniform(-0.04, 0.04)],
                [0.008, 0.004], n=3, caps=True)


def build_arms():
    b = Building('arms')
    for y, sign, stalk in ((HIGH_AT, 1, 3), (LOW_AT, -1, 9)):
        collar(b, y)
        bamboo_arm(b, y, sign, stalk)
    return b


if __name__ == '__main__':
    pieces = [build_post(), build_arms()]
    finish(pieces, name='training-spinner', budget=BUDGET, gap=0.8)
