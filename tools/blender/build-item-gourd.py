"""
Cabaça d'água (hyōtan): a cabaça clássica de duas bolas, a de baixo maior, com uns 22 cm de altura.
A casca é amarelo-dourada e envelhecida, com manchas escuras, veios de cima a baixo e a base mais
encardida. Na cintura, um cordão vermelho trançado dá a volta e faz um nó na frente: uma ponta cai
solta sobre a bola de baixo e a outra prende a rolha de madeira.

Duas versões saem deste mesmo script:
  - cheia (`gourd`): a rolha tampa a boca, e o cordão sobe pela bola de cima até ela;
  - vazia (`gourd-empty`): a boca fica aberta (escura por dentro) e a rolha pende do cordão, na
    frente da bola de baixo. Quem liga a versão vazia é build-item-gourd-empty.py (GOURD_EMPTY).

No jogo: em pé no chão; na mão, a Nagi a segura pela cintura, logo abaixo do nó.

Rodar:  npm run assets:build -- item-gourd
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402

EMPTY = bool(globals().get('GOURD_EMPTY', False))

# Perfil da cabaça (raio, altura), de baixo para cima
PROFILE = [
    (0.0013, 0.0),
    (0.024, 0.0012),
    (0.044, 0.0075),
    (0.057, 0.019),
    (0.0645, 0.037),
    (0.066, 0.053),
    (0.0615, 0.071),
    (0.050, 0.088),
    (0.035, 0.103),
    (0.0265, 0.1125),
    (0.027, 0.1195),
    (0.035, 0.1305),
    (0.0425, 0.1445),
    (0.0435, 0.156),
    (0.039, 0.169),
    (0.029, 0.1805),
    (0.0175, 0.1905),
    (0.0128, 0.1975),
    (0.0122, 0.2035),
]
MOUTH_Y = 0.2035
MOUTH_R = 0.0122
WAIST_Y = 0.116
CORD_R = 0.0028          # raio do cordão
PHI = math.radians(28)   # onde fica o nó: na frente, um pouco para a direita (lado da câmera do ícone)

SKIN = srgb('#c99a46')
SKIN_LIGHT = srgb('#e0bb6c')
SKIN_DARK = srgb('#8c5f28')
SPOT = srgb('#5e3c1a')
INSIDE = srgb('#22150b')

CORD = srgb('#a8261c')
CORD_LIGHT = srgb('#d04a36')
CORD_DARK = srgb('#5a0f0b')

CORK = srgb('#8a6640')
CORK_LIGHT = srgb('#b08a5c')
CORK_DARK = srgb('#4e3520')


def radius_at(y):
    """Raio da cabaça na altura y (perfil interpolado; a spline enche um pouco, daí a folga)."""
    r, h = zip(*PROFILE)
    return float(np.interp(y, h, r))


def around(phi, dist, y):
    """Ponto a `dist` do eixo, no ângulo `phi` (0 = frente, + = direita), na altura y."""
    return (dist * math.sin(phi), y, dist * math.cos(phi))


def hug(phi, ys, extra=0.0):
    """Linha que desce/sobe colada à casca, no ângulo phi, pelas alturas `ys`."""
    return [around(phi, radius_at(y) + CORD_R + 0.0012 + extra, y) for y in ys]


# ---------------------------------------------------------------- pintura


def paint_skin(U, V, P):
    y = P[..., 1]
    mottle = fbm3(P, 30, 4, seed=1)
    col = mix(SKIN, SKIN_LIGHT, smoothstep(-0.1, 0.5, mottle) * 0.7)
    # Veios de cima a baixo (o ruído esticado em y)
    streak = noise3(P * np.array([1.0, 0.12, 1.0]), 160, seed=4)
    col = col * (1.0 + 0.07 * streak)[..., None]
    # Manchas de velhice: grandes e suaves, e pintinhas escuras
    blot = smoothstep(0.15, 0.6, fbm3(P, 22, 4, seed=7))
    col = mix(col, SKIN_DARK, blot * 0.7)
    stain = smoothstep(0.35, 0.6, fbm3(P, 60, 3, seed=8))
    col = mix(col, SPOT, stain * 0.35)
    dots = smoothstep(0.62, 0.85, noise3(P, 300, seed=9)) * smoothstep(-0.2, 0.3, fbm3(P, 18, 2, seed=10))
    col = mix(col, SPOT, dots * 0.6)
    # Base encardida e a boca escurecida pelo uso
    dirt = 1 - smoothstep(0.0, 0.03, y)
    col = mix(col, SKIN_DARK, dirt * 0.5)
    lip = smoothstep(0.188, 0.2, y)
    col = mix(col, SKIN_DARK, lip * 0.45)
    # Por dentro da boca (só aparece na vazia)
    r = np.hypot(P[..., 0], P[..., 2])
    inside = smoothstep(MOUTH_Y - 0.012, MOUTH_Y - 0.011, y) * (1 - smoothstep(MOUTH_R - 0.0018, MOUTH_R - 0.0008, r))
    return mix(col, INSIDE, inside)


def micro_skin(U, V, P):
    return 0.00025 * fbm3(P, 120, 3, seed=2) + 0.00015 * smoothstep(0.62, 0.85, noise3(P, 300, seed=9))


def cord_paint(length):
    """Cordão trançado: fios em espiral (o padrão anda pelo comprimento do tubo)."""
    turns = length / 0.0075

    def paint(U, V, P):
        f = np.mod(U * 2 + V * turns, 1.0)
        strand = np.sin(np.pi * f)
        col = mix(CORD_DARK, CORD, smoothstep(0.05, 0.55, strand))
        col = mix(col, CORD_LIGHT, smoothstep(0.75, 1.0, strand) * 0.45)
        return col * (0.94 + 0.08 * fbm3(P, 300, 2, seed=5))[..., None]

    def micro(U, V, P):
        f = np.mod(U * 2 + V * turns, 1.0)
        return 0.0005 * np.sin(np.pi * f)

    return paint, micro


def paint_cork(U, V, P):
    grain = fbm3(P * np.array([1.0, 3.0, 1.0]), 260, 3, seed=12)
    col = mix(CORK_DARK, CORK, smoothstep(-0.5, 0.2, grain))
    col = mix(col, CORK_LIGHT, smoothstep(0.35, 0.7, grain) * 0.6)
    pores = smoothstep(0.5, 0.75, noise3(P, 900, seed=13))
    return mix(col, CORK_DARK, pores * 0.7)


def micro_cork(U, V, P):
    return 0.00025 * fbm3(P * np.array([1.0, 3.0, 1.0]), 260, 2, seed=12) - 0.0003 * smoothstep(0.5, 0.75, noise3(P, 900, seed=13))


def length_of(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def add_cord(it, points, radii, cells, cols=6, rows=None, ref=(0, 1, 0), caps=True, flat=None):
    paint, micro = cord_paint(length_of(points))
    it.tube(points, radii, paint, cols=cols, rows=rows, cells=cells, micro=micro, ref=ref, caps=caps,
            flat=flat)


# ---------------------------------------------------------------- montagem


def build():
    it = Item('gourd-empty' if EMPTY else 'gourd', tex=512, grid=8)

    profile = list(PROFILE)
    if EMPTY:
        # A boca aberta: a borda vira para dentro e desce um pouco (o fundo escuro fica na pintura)
        profile += [(0.0102, MOUTH_Y + 0.0006), (0.0088, MOUTH_Y - 0.003), (0.006, MOUTH_Y - 0.007),
                    (0.0004, MOUTH_Y - 0.008)]
    else:
        profile += [(0.0004, MOUTH_Y + 0.0002)]
    it.lathe(profile, paint_skin, cols=22, rows=30, cells=(8, 5), micro=micro_skin)

    # Cordão na cintura: uma volta inteira, começando e acabando no nó
    loop_r = radius_at(WAIST_Y) + CORD_R * 0.7
    n = 16
    loop = [around(PHI + 2 * math.pi * i / n, loop_r, WAIST_Y) for i in range(n + 1)]
    add_cord(it, loop, [CORD_R] * len(loop), cells=(1, 3), rows=24, caps=False)

    # O nó: um bolo curto de cordão, para fora da volta
    k0 = around(PHI, loop_r - 0.002, WAIST_Y)
    k1 = around(PHI, loop_r + 0.0075, WAIST_Y - 0.0008)
    knot = [k0, tuple((a + b) / 2 for a, b in zip(k0, k1)), k1]
    add_cord(it, knot, [0.0065, 0.0092, 0.0058], cells=(1, 1), cols=8, rows=4, ref=(0, 1, 0), caps=0.0025,
             flat=[0.0045, 0.0062, 0.0042])

    # Ponta solta: cai do nó sobre a bola de baixo, abrindo um pouco no fim (fios soltos)
    tail = hug(PHI - 0.10, [WAIST_Y - 0.004, 0.104, 0.093, 0.082, 0.072])
    add_cord(it, tail, [CORD_R, CORD_R, CORD_R, CORD_R * 1.15, CORD_R * 1.45], cells=(1, 3), rows=12,
             ref=(1, 0, 0), caps=0.0015)

    if EMPTY:
        # A rolha pende do cordão, encostada na barriga de baixo
        phi = PHI + 0.16
        line = hug(phi, [WAIST_Y - 0.004, 0.101, 0.086, 0.072, 0.061], extra=0.0008)
        top = around(phi, radius_at(0.052) + 0.0142, 0.0575)
        line.append(top)
        add_cord(it, line, [CORD_R] * len(line), cells=(1, 3), rows=14, ref=(1, 0, 0))
        cork_top = 0.056
        cork = [around(phi, radius_at(0.045) + 0.0145, cork_top - d) for d in (0.0, 0.0012, 0.006, 0.014, 0.0196, 0.0205)]
        it.tube(cork, [0.0085, 0.0118, 0.0124, 0.0112, 0.0102, 0.004], paint_cork, cols=12, rows=10, cells=(2, 2),
                micro=micro_cork, ref=(1, 0, 0), caps=True)
    else:
        # A rolha na boca (mais larga em cima, como uma tampa de madeira) e o cordão subindo até ela
        cork = [(0.0104, 0.199), (0.0128, MOUTH_Y), (0.0138, 0.2085), (0.0137, 0.2145), (0.0122, 0.2183),
                (0.006, 0.2194), (0.0004, 0.2196)]
        it.lathe(cork, paint_cork, cols=12, rows=10, cells=(2, 2), micro=micro_cork)
        line = hug(PHI + 0.12, [WAIST_Y + 0.004, 0.127, 0.139, 0.152, 0.166, 0.179, 0.19])
        line.append(around(PHI + 0.12, 0.0138 + CORD_R * 0.8, 0.2005))
        add_cord(it, line, [CORD_R] * len(line), cells=(1, 3), rows=14, ref=(1, 0, 0))
    return it


# A vazia aparece no ícone mais de cima e tombada de lado (leve, vazia): a boca aberta e escura e a
# rolha pendurada se leem de longe
ICON = dict(az=22, el=36, rot=(0, 0, -14)) if EMPTY else dict(az=22, el=22)
finish(build(), grip=(0.0, WAIST_Y, 0.0), icon=ICON, budget=2500)
