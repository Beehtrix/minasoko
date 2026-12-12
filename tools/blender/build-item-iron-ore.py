"""
Minério de ferro: um pedaço de hematita de uns 10 cm, arrancado da encosta de Iwane. Pedra pesada,
irregular e angulosa, marrom-avermelhada, com veios escuros e pontos de metal cinza (pintados
claros, sem brilho, como manda a luz difusa do jogo).

A forma: uma esfera da peça de revolução empurrada até um poliedro de planos sorteados (as faces
de quebra), com as quinas um pouco gastas e calombos de ruído por cima. O fundo é um plano em
y = 0, onde a pedra assenta. Cada face ganha um tom um pouco diferente, para a forma angulosa se
ler mesmo de longe.

No jogo: no chão, como um torrão caído da carroça do minerador; na mão, a Nagi o segura pelo meio.

Rodar:  npm run assets:build -- item-iron-ore
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

A, B, C = 0.056, 0.040, 0.045    # semieixos do elipsoide de partida (x, y, z)
CY = B                           # centro: a base plana fica em y = 0
CENTER = np.array([0.0, CY, 0.0])

ORE = srgb('#5f3027')
ORE_DARK = srgb('#3f1f1b')
ORE_RUST = srgb('#7c4630')
VEIN = srgb('#2c1a17')
METAL = srgb('#8e8c8e')
METAL_DARK = srgb('#5c5a5c')
GREY_ORE = srgb('#4d4144')


def _planes(seed=11, count=9):
    """Faces de quebra: normal sorteada, distância um pouco dentro do elipsoide naquela direção."""
    rng = np.random.default_rng(seed)
    out = [(np.array([0.0, -1.0, 0.0]), CY)]     # a base, no chão
    top = np.array([0.25, 1.0, -0.15])
    top /= np.linalg.norm(top)
    out.append((top, B * 0.72))                   # o topo, lascado meio de lado
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(count):
        # espalha as normais pela parte de cima e dos lados (espiral de Fibonacci, mexida)
        y = 0.9 - 1.3 * (i + 0.5) / count
        r = math.sqrt(max(0.0, 1 - y * y))
        a = golden * i + rng.uniform(-0.4, 0.4)
        n = np.array([math.cos(a) * r, y, math.sin(a) * r]) + rng.normal(0, 0.18, 3)
        n /= np.linalg.norm(n)
        support = math.sqrt((A * n[0]) ** 2 + (B * n[1]) ** 2 + (C * n[2]) ** 2)
        out.append((n, support * rng.uniform(0.6, 0.8)))
    return out


PLANES = _planes()
NORMALS = np.stack([n for n, _ in PLANES])
DISTS = np.array([d for _, d in PLANES])


def _shape(P):
    """Raio da pedra na direção de P (a partir do centro), o índice da face e a direção."""
    d = P - CENTER
    dirs = d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
    ell = 1.0 / np.sqrt((dirs[..., 0] / A) ** 2 + (dirs[..., 1] / B) ** 2 + (dirs[..., 2] / C) ** 2)
    cos = dirs @ NORMALS.T                                   # (..., planos)
    dist = np.where(cos > 1e-3, DISTS / np.maximum(cos, 1e-3), 1.0)
    face = np.argmin(dist, axis=-1)
    hard = np.minimum(dist.min(axis=-1), ell)
    # quinas gastas: mínimo suave (as faces vizinhas se misturam um pouco perto da quina)
    k = 0.0015
    soft = -k * np.log(np.sum(np.exp(-(np.minimum(dist, ell[..., None]) - hard[..., None]) / k), axis=-1)) + hard
    return soft, face, dirs


def _turn(Q, seed):
    """Gira os pontos por uma rotação sorteada: o ruído deixa de seguir a grade dos eixos."""
    rng = np.random.default_rng(100 + seed)
    m, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    return Q @ m


def _rough(Q):
    """Calombos e lascas na superfície (metros)."""
    return 0.0018 * fbm3(Q, 40, 3, seed=1) + 0.0007 * np.abs(noise3(Q, 110, seed=5))


def offset(U, V, P):
    r, _, dirs = _shape(P)
    Q = CENTER + dirs * r[..., None]
    bottom = smoothstep(0.004, 0.0, Q[..., 1])     # a base não ganha calombos: assenta reta
    Q = Q + dirs * (_rough(Q) * (1 - bottom))[..., None]
    Q[..., 1] = np.maximum(Q[..., 1], 0.0)
    return Q - P


def _final(P):
    r, face, dirs = _shape(P)
    return CENTER + dirs * r[..., None], face


def micro(U, V, P):
    Q, _ = _final(P)
    grain = 0.00012 * fbm3(_turn(Q, 5), 600, 2, seed=7)
    vein = 0.0002 * smoothstep(0.05, 0.0, np.abs(fbm3(_turn(Q, 1), 45, 3, seed=3)))
    return grain - vein


def paint(U, V, P):
    Q, face = _final(P)
    blot = fbm3(Q, 35, 3, seed=2)
    col = mix(ORE_DARK, ORE, smoothstep(-0.55, 0.35, blot))
    col = mix(col, ORE_RUST, smoothstep(0.25, 0.7, fbm3(Q, 50, 2, seed=8)) * 0.7)
    # Cada face de quebra num tom um pouco diferente
    rng = np.random.default_rng(4)
    tones = rng.uniform(0.72, 1.15, len(PLANES))
    col = col * tones[face][..., None]
    # Veios escuros: onde o ruído cruza o zero (linhas finas e tortas)
    # (só em parte da pedra: somem e voltam, em vez de uma rede contínua)
    v = fbm3(_turn(Q, 1), 45, 3, seed=3)
    reach = smoothstep(-0.05, 0.35, fbm3(Q, 25, 2, seed=14))
    col = mix(col, VEIN, (1 - smoothstep(0.01, 0.05, np.abs(v))) * 0.8 * reach)
    v2 = fbm3(_turn(Q, 2), 110, 2, seed=13)
    col = mix(col, VEIN, (1 - smoothstep(0.01, 0.035, np.abs(v2))) * 0.4)
    # Manchas de hematita especular: cinza-arroxeado, de onde saem os pontos de metal
    cluster = smoothstep(0.0, 0.45, fbm3(_turn(Q, 6), 28, 3, seed=9))
    col = mix(col, GREY_ORE * (0.9 + 0.2 * fbm3(Q, 160, 2, seed=16))[..., None], cluster * 0.75)
    # Pontos de metal: grãos claros, quase só dentro das manchas
    spot = noise3(_turn(Q, 3), 480, seed=10) * noise3(_turn(Q, 4), 330, seed=15)
    metal = smoothstep(0.22 - 0.14 * cluster, 0.32 - 0.14 * cluster, spot)
    mcol = mix(METAL_DARK, METAL, smoothstep(0.25, 0.45, spot))
    col = mix(col, mcol, metal * 0.8)
    # Terra nas reentrâncias de baixo
    low = 1 - smoothstep(0.0, 0.012, Q[..., 1])
    col = mix(col, col * np.array([0.75, 0.7, 0.66]), low)
    return col


def build():
    it = Item('iron-ore', tex=512, grid=2)
    n = 14
    profile = []
    for i in range(n + 1):
        t = -math.pi / 2 + math.pi * i / n
        c = max(math.cos(t), 0.02)
        profile.append((A * 0.6 * c, C * 0.6 * c, CY + B * 0.6 * math.sin(t)))
    it.lathe(profile, paint, cols=30, rows=22, cells=(2, 2), offset=offset, micro=micro)
    return it


finish(build(), grip=(0.0, CY * 0.9, 0.0), icon=dict(az=30, el=30), budget=1500)
