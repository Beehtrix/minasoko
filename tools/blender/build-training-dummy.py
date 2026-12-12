"""
Boneco de treino de palha (wara-ningyō): um poste de madeira fincado no chão e, preso nele, um corpo
de feixes de palha amarrados com corda escura, com braços em cruz e uma cabeça de palha com o
topete amarrado. É onde a Nagi treina os golpes no pátio do dojo.

Duas peças no mesmo .glb, porque o jogo mexe no corpo separado do poste:
  post   o poste redondo, com o topo escondido dentro da cabeça, pedras e cunhas no pé
  body   o corpo de palha (tronco, braços e cabeça), na altura em que fica no poste (origem no chão,
         como o poste). O jogo o gira em volta do meio do tronco (1,10 m) quando ele cai do poste

As medidas seguem DUMMY_SIZE em frontend/src/combat/training-dummy.ts (poste de 1,72 m, tronco de
0,72 a 1,48 m com 0,24 m de raio, braços a 1,30 m com 1 m de ponta a ponta, cabeça a 1,62 m).

Jogo: a colisão do boneco é feita pelo código (um cilindro do chão até a cabeça); a caixa do poste
aqui é só para a prévia. O corpo não tem colisão.

Rodar:  blender -b -P tools/blender/build-training-dummy.py   (ou: npm run assets:build -- training-dummy)
Gera:   assets-src/training-dummy.blend, frontend/public/assets/models/training-dummy.glb,
        docs/previews/training-dummy.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

POST_R, POST_H = 0.07, 1.72
BODY_FROM, BODY_TO, BODY_R = 0.72, 1.48, 0.24
ARMS_AT, ARMS_SPAN = 1.30, 1.0
HEAD_AT, HEAD_R = 1.62, 0.15
BUDGET = 2400

rng = random.Random(7)


def ring_at(y, r, n=14, wobble=0.0):
    """Um anel (para corda), de raio `r` na altura `y`, com um pouco de torto."""
    return [(r * math.sin(2 * math.pi * k / n) + wobble * math.sin(k * 1.7),
             y + wobble * 0.3 * math.cos(k * 2.3),
             r * math.cos(2 * math.pi * k / n)) for k in range(n + 1)]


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
    # Poste redondo, afinando para cima; o topo fica dentro da cabeça
    AD.column(b, S.DARK, 0, 0, 0.0, POST_H - 0.12, POST_R + 0.008, POST_R, n=10)
    AD.lathe(b, S.DARK, 0, 0, [(POST_R, POST_H - 0.12), (POST_R * 0.8, POST_H - 0.04), (0.0, POST_H)], n=10)
    # Cunhas batidas no pé e pedras calçando
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pr = [(POST_R + 0.002, 0.0), (POST_R + 0.05, 0.0), (POST_R + 0.002, 0.15)]
        AD.extrude(b, S.WOOD, pr, (0, 0, 0), (s, 0, c), (0, 1, 0), 0.04)
    for cx, cz, rx, rz, hh, rot in ((0.19, 0.07, 0.14, 0.11, 0.18, 15), (-0.16, 0.13, 0.12, 0.1, 0.15, -30),
                                    (-0.09, -0.19, 0.15, 0.11, 0.2, 70), (0.13, -0.17, 0.1, 0.09, 0.13, 40)):
        stone(b, cx, cz, rx, rz, hh, rot)
    b.col_box((-0.24, 0, -0.24), (0.24, HEAD_AT + HEAD_R, 0.24))
    return b


def straw(b, y0, y1, radii, n=14, caps=True):
    """Feixe de palha em pé: um tubo vertical com a palha correndo ao comprido (os raios de baixo para cima)."""
    k = len(radii) - 1
    pts = [(0.0, y0 + (y1 - y0) * i / k, 0.0) for i in range(k + 1)]
    AD.rope(b, S.THATCH, pts, list(radii), n=n, caps=caps, swap_uv=True)


def tie(b, yy, r, seed):
    """Amarra de corda escura em volta do feixe, com a ponta do nó caindo de um lado."""
    AD.rope(b, S.DARK, ring_at(yy, r, n=14, wobble=0.003), 0.015, n=4)
    a = 0.6 + seed * 2.1
    AD.rope(b, S.DARK, [(r * math.sin(a), yy, r * math.cos(a)), ((r + 0.04) * math.sin(a + 0.1), yy - 0.08, (r + 0.04) * math.cos(a + 0.1))],
            [0.014, 0.009], n=4, caps=True)


def build_body():
    b = Building('body')
    # Tronco: largo no peito, cintado na cintura e abrindo embaixo, onde a palha fica solta
    R = BODY_R
    straw(b, BODY_FROM, BODY_TO, [R * 1.08, R * 0.98, R * 0.86, R * 0.9, R * 1.0, R * 1.02, R * 0.9, R * 0.62])
    tie(b, BODY_FROM + 0.2, R * 0.88, 0)                 # cintura
    tie(b, BODY_TO - 0.2, R * 1.04, 1)                   # peito, logo abaixo dos braços
    # A barra: pontas de palha soltas, abertas para fora, em volta da saia
    for i in range(16):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / 16
        r0 = R * 1.02
        r1 = r0 + rng.uniform(0.03, 0.06)
        y0 = BODY_FROM + 0.05
        AD.rope(b, S.THATCH, [(r0 * math.sin(a), y0, r0 * math.cos(a)), (r1 * math.sin(a), y0 - rng.uniform(0.07, 0.11), r1 * math.cos(a))],
                [0.022, 0.008], n=3, caps=True)
    # Braços em cruz: um feixe deitado atravessando o peito, amarrado perto das pontas
    half = ARMS_SPAN / 2
    AD.rope(b, S.THATCH, [(-half, ARMS_AT - 0.015, 0), (-half * 0.55, ARMS_AT, 0), (half * 0.55, ARMS_AT, 0), (half, ARMS_AT - 0.015, 0)],
            [0.05, 0.068, 0.068, 0.05], n=8, caps=True, swap_uv=True)
    for x in (-half * 0.8, half * 0.8):
        ring = [(x, ARMS_AT + 0.07 * math.cos(2 * math.pi * k / 10), 0.07 * math.sin(2 * math.pi * k / 10)) for k in range(11)]
        AD.rope(b, S.DARK, ring, 0.013, n=4)
    # Cabeça: feixe redondo, amarrada no pescoço e com o topete amarrado em cima
    hy, hr = HEAD_AT, HEAD_R
    straw(b, hy - hr * 1.05, hy + hr * 0.95, [0.07, hr * 0.9, hr, hr * 0.92, hr * 0.62, 0.05], n=12)
    AD.rope(b, S.DARK, ring_at(hy - hr * 0.88, 0.078, n=10), 0.013, n=4)
    AD.rope(b, S.DARK, ring_at(hy + hr * 0.86, 0.058, n=10), 0.012, n=4)
    straw(b, hy + hr * 0.9, hy + hr + 0.09, [0.05, 0.04, 0.012], n=8)
    # Fiapos soltos saindo do tronco
    for i in range(8):
        a = rng.uniform(0, 2 * math.pi)
        yy = rng.uniform(BODY_FROM + 0.25, BODY_TO - 0.08)
        r0 = R * 0.95
        r1 = r0 + rng.uniform(0.05, 0.09)
        AD.rope(b, S.THATCH, [(r0 * math.sin(a), yy, r0 * math.cos(a)),
                              (r1 * math.sin(a + 0.05), yy - rng.uniform(0.03, 0.07), r1 * math.cos(a + 0.05))],
                [0.008, 0.004], n=3, caps=True)
    return b


if __name__ == '__main__':
    pieces = [build_post(), build_body()]
    finish(pieces, name='training-dummy', budget=BUDGET, gap=0.8)
