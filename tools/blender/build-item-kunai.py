"""
Kunai: lâmina de arremesso de uns 22 cm, de ferro escuro forjado a martelo. A lâmina tem forma de
folha (losango alongado), com a nervura do meio na malha e os gumes afiados mais claros; o cabo é a
espiga de ferro enrolada bem apertada com cordão escuro, entre duas virolas, e termina na argola do
pomo. No chão fica deitada ao longo de x, com a face larga para cima; no ícone, na diagonal, de ponta
para o alto. A mão segura pelo meio do cabo.

Rodar:  npm run assets:build -- item-kunai
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

YC = 0.0056          # altura do eixo: o cabo encosta no chão
HANDLE = (-0.090, -0.004)   # cabo, de x a x
COLLAR = 0.0045      # largura das virolas de ferro nas pontas do cabo
PITCH = 0.0042       # passo da espiral do cordão
RING_R = 0.0095      # raio da linha do meio da argola
RING_T = 0.0026      # raio do arame da argola
RING_X = HANDLE[0] - 0.0018 - RING_R

IRON = srgb('#474641')
IRON_DARK = srgb('#2b2a2c')
IRON_EDGE = srgb('#b8b5aa')
IRON_RIDGE = srgb('#6c6a63')
RUST = srgb('#6e3f22')
CORD = srgb('#2c2520')
CORD_LIGHT = srgb('#64553f')
CORD_GROOVE = srgb('#120f0d')


# ---------------------------------------------------------------- ferro


def forged(P, seed=0):
    """Ferro forjado: manchas de carepa, marcas de martelo e uns pontos de ferrugem."""
    scale = fbm3(P, 160, 3, seed=seed)
    hammer = noise3(P, 520, seed=seed + 4)
    col = mix(IRON_DARK, IRON, 0.55 + 0.45 * scale)
    col = col * (0.93 + 0.08 * hammer)[..., None]
    rust = smoothstep(0.42, 0.7, fbm3(P, 700, 2, seed=seed + 9)) * smoothstep(0.0, 0.4, fbm3(P, 90, 2, seed=seed + 2))
    return mix(col, RUST, rust * 0.75)


def iron_micro(U, V, P):
    return 0.00006 * fbm3(P, 300, 2, seed=1)


# ---------------------------------------------------------------- lâmina


def blade_paint(U, V, P):
    # Na lathe deitada em x, sin(th) aponta para os gumes (z) e cos(th) para as nervuras (y);
    # a seção é um losango (power 2): a fração do caminho entre nervura e gume é sin².
    th = 2 * np.pi * U + np.pi
    toward_edge = np.sin(th) ** 2
    col = forged(P, seed=3)
    # Faixa do gume, afiada e polida (com a borda um pouco ondulada da pedra de afiar)
    wobble = 0.04 * noise3(P, 300, seed=7)
    bevel = smoothstep(0.66, 0.74, toward_edge + wobble)
    polish = mix(IRON_RIDGE, IRON_EDGE, smoothstep(0.7, 1.0, toward_edge))
    polish = polish * (0.92 + 0.1 * noise3(P * np.array([1.0, 1.0, 4.0]), 900, seed=5))[..., None]   # riscos da pedra, ao longo do gume
    col = mix(col, polish, bevel)
    # A nervura do meio, um fio mais claro
    ridge = 1 - smoothstep(0.0, 0.035, toward_edge)
    col = mix(col, IRON_RIDGE, ridge * 0.7)
    # Base da lâmina (perto do cabo) mais escura, onde não se afia
    base = 1 - smoothstep(0.004, 0.014, P[..., 0])
    return mix(col, IRON_DARK, base * 0.5)


def blade_micro(U, V, P):
    th = 2 * np.pi * U + np.pi
    toward_edge = np.sin(th) ** 2
    body = 0.00008 * fbm3(P, 260, 2, seed=1) * (1 - smoothstep(0.6, 0.75, toward_edge))
    return body


# ---------------------------------------------------------------- cabo


def cord_phase(U, P):
    """Fase da espiral do cordão (0 a 1 em cada volta)."""
    return np.mod(U + P[..., 0] / PITCH, 1.0)


def on_collar(P):
    x = P[..., 0]
    return np.maximum(1 - smoothstep(HANDLE[0] + COLLAR - 0.0005, HANDLE[0] + COLLAR + 0.0005, x),
                      smoothstep(HANDLE[1] - COLLAR - 0.0005, HANDLE[1] - COLLAR + 0.0005, x))


def handle_paint(U, V, P):
    t = cord_phase(U, P)
    crown = np.sin(np.pi * t)                  # 0 nos sulcos, 1 no alto do cordão
    fiber = noise3(P, 1400, seed=6)            # torção dos fios
    cord = mix(CORD_GROOVE, CORD, smoothstep(0.0, 0.45, crown))
    cord = mix(cord, CORD_LIGHT, smoothstep(0.55, 1.0, crown) * (0.5 + 0.4 * fiber))
    cord = cord * (0.9 + 0.12 * fbm3(P, 120, 2, seed=8))[..., None]   # sujeira de mão
    return mix(cord, forged(P, seed=11), on_collar(P))


def handle_micro(U, V, P):
    t = cord_phase(U, P)
    crown = np.sin(np.pi * t)
    return (0.0005 * crown + 0.00006 * noise3(P, 1400, seed=6)) * (1 - on_collar(P))


def ring_paint(U, V, P):
    # Gasta por fora (onde roça no chão e na mão), mais clara
    d = np.hypot(P[..., 0] - RING_X, P[..., 2])
    worn = smoothstep(RING_R, RING_R + RING_T * 0.9, d)
    return mix(forged(P, seed=21), IRON_RIDGE, worn * 0.45)


# ---------------------------------------------------------------- montagem


def build():
    it = Item('kunai', tex=512, grid=4)

    # Lâmina: losango alongado (power 2 deixa a seção em losango: nervura em cima e embaixo, gume dos lados)
    blade = [  # (meia largura em z, meia espessura em y, x)
        (0.0040, 0.0029, -0.008),
        (0.0046, 0.0031, -0.002),
        (0.0080, 0.0034, 0.006),
        (0.0150, 0.0036, 0.019),
        (0.0182, 0.0035, 0.032),
        (0.0168, 0.0032, 0.050),
        (0.0124, 0.0027, 0.070),
        (0.0068, 0.0020, 0.089),
        (0.0026, 0.0011, 0.104),
        (0.0003, 0.0003, 0.113),
    ]
    it.lathe(blade, blade_paint, cols=8, rows=26, cells=(4, 2), center=(YC, 0.0), axis='x', power=2.0,
             micro=blade_micro)

    # Cabo: espiga enrolada, levemente oval, com as virolas um pouco mais altas nas pontas
    h0, h1 = HANDLE
    r = YC
    handle = [
        (r * 0.55, r * 0.55, h0 - 0.0006),
        (r * 1.02, r * 0.98, h0),
        (r * 1.04, r * 1.00, h0 + COLLAR),
        (r * 0.98, r * 0.94, h0 + COLLAR + 0.001),
        (r * 1.00, r * 0.96, (h0 + h1) / 2),
        (r * 0.98, r * 0.94, h1 - COLLAR - 0.001),
        (r * 1.04, r * 1.00, h1 - COLLAR),
        (r * 1.02, r * 0.98, h1),
        (r * 0.70, r * 0.65, h1 + 0.0008),
    ]
    it.lathe(handle, handle_paint, cols=10, rows=18, cells=(4, 1), center=(YC, 0.0), axis='x',
             micro=handle_micro)

    # Pescoço do pomo e a argola, deitada no plano do chão
    it.lathe([(0.0028, h0 - 0.0028), (0.0034, h0 - 0.0004)], ring_paint, cols=8, rows=2, cells=(1, 1),
             center=(YC, 0.0), axis='x')
    n = 20
    ring = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n          # a emenda (a = 0) fica escondida no pescoço, do lado do cabo
        ring.append((RING_X + RING_R * math.cos(a), YC, RING_R * math.sin(a)))
    it.tube(ring, [RING_T] * len(ring), ring_paint, cols=8, rows=28, cells=(2, 1), ref=(0, 1, 0), caps=False,
            micro=iron_micro)
    return it


finish(build(), grip=((HANDLE[0] + HANDLE[1]) / 2, YC, 0.0), icon=dict(az=0, el=12, rot=(78, 0, 38)), budget=1500)
