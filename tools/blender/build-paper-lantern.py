"""
Lanterna de papel vermelha (aka-chōchin) pendurada num poste de rua: o poste de madeira escura, um
braço curto no alto e a lanterna em forma de barril, de papel laqueado de vermelho, com aro preto
em cima e embaixo. É a luz das ruas, dos portões e dos postos de guarda: o Mogu apaga com o jato
d'água e a Nagi acende de novo (frontend/src/world/lanterns.ts, `paper-lantern`, chama a 1,70 m).

Jogo: o poste é um obstáculo fino (colisão do poste só); a lanterna fica acima da cabeça da Nagi
quando ela passa por baixo do braço (2,30 m).

Rodar:  blender -b -P tools/blender/build-paper-lantern.py   (ou: npm run assets:build -- paper-lantern)
Gera:   assets-src/paper-lantern.blend, frontend/public/assets/models/paper-lantern.glb,
        docs/previews/paper-lantern.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
N = 8                              # lados da lanterna (o kit não tem cilindro)

POST = 0.1                         # lado do poste
POST_Y = 2.45                      # topo do poste
ARM_Y = 2.3                        # braço: altura e alcance (a lanterna pende na ponta)
ARM_X = 0.55
CORD = (2.3, 2.02)                 # cordão: do braço até o aro de cima
# Corpo em barril: (apótema, altura) de baixo para cima; o aro preto fica nas pontas
BODY = [(0.11, 1.45), (0.17, 1.52), (0.2, 1.62), (0.205, 1.7), (0.2, 1.78), (0.17, 1.88), (0.11, 1.95)]
RIM_H = 0.035


def ring(c, r, n, turn=0.5):
    """Pontos de um polígono regular horizontal de `n` lados, de apótema r, em volta de c = (x, y, z)."""
    x, y, z = c
    rc = r / math.cos(math.pi / n)
    step = 2 * math.pi / n
    return [(x + rc * math.sin((i + turn) * step), y, z + rc * math.cos((i + turn) * step)) for i in range(n)]


def prism(b, mat, c0, c1, r0, r1=None, n=N, caps=''):
    """Tronco de prisma de `n` lados, do anel (c0, r0) ao anel (c1, r1); 'y'/'Y' fecham embaixo/em cima."""
    r1 = r0 if r1 is None else r1
    lo, hi = ring(c0, r0, n), ring(c1, r1, n)
    side = (r0 + r1) * math.tan(math.pi / n)
    dy = c1[1] - c0[1]
    v0 = c0[1] / T
    v1 = v0 + math.hypot(dy, r1 - r0) / T
    step = 2 * math.pi / n
    for i in range(n):
        j = (i + 1) % n
        a = (i + 1) * step
        out = (math.sin(a) * dy, r0 - r1, math.cos(a) * dy)
        u0, u1 = i * side / T, (i + 1) * side / T
        b.quad(mat, [lo[i], lo[j], hi[j], hi[i]], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], out=out)
    if 'Y' in caps:
        b.quad(mat, hi, out=(0, 1, 0))
    if 'y' in caps:
        b.quad(mat, lo, out=(0, -1, 0))


def build():
    b = Building('paper-lantern')
    # Poste e braço, de madeira escura; uma base de pedra pequena no pé
    b.box(S.GRANITE, (-0.12, 0, -0.12), (0.12, 0.12, 0.12), faces='xXzZY')
    b.box(S.DARK, (-POST / 2, 0.12, -POST / 2), (POST / 2, POST_Y, POST / 2), faces='xXzZY')
    b.beam(S.DARK, (0, ARM_Y, 0), (ARM_X + 0.06, ARM_Y, 0), 0.07, 0.07)
    # Cordão até a lanterna
    x = ARM_X
    b.box(S.DARK, (x - 0.01, CORD[1], -0.01), (x + 0.01, CORD[0], 0.01), faces='xXzZ')
    # Lanterna: aros pretos e o corpo de papel vermelho
    at = lambda y: (x, y, 0.0)  # noqa: E731
    lo_r, lo_y = BODY[0]
    hi_r, hi_y = BODY[-1]
    prism(b, S.DARK, at(lo_y - RIM_H), at(lo_y), lo_r + 0.015, lo_r + 0.015, caps='y')
    for (r0, y0), (r1, y1) in zip(BODY, BODY[1:]):
        prism(b, S.LACQUER, at(y0), at(y1), r0, r1)
    prism(b, S.DARK, at(hi_y), at(hi_y + RIM_H), hi_r + 0.015, hi_r + 0.015, caps='Y')

    # Colisão: só o poste (a lanterna fica acima da cabeça)
    b.col_box((-0.12, 0, -0.12), (0.12, POST_Y, 0.12))
    return b


finish(build(), budget=250)
