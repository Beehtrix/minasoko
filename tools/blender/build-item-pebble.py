"""
Pedrinha: seixo de rio liso e achatado, de uns 5 cm, cinza-azulado, com um veio branco de quartzo
atravessado de lado a lado. A forma é um elipsoide achatado, um pouco torto (ruído grande na malha),
com a barriga de baixo mais chata para assentar no chão. O veio é um plano inclinado que corta a
pedra: por isso dá a volta inteira, por cima e por baixo, sem emenda.

No jogo: deitada no chão, como se acabasse de sair do rio; na mão, a Nagi a segura pelo meio,
pronta para jogar.

Rodar:  npm run assets:build -- item-pebble
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

RX, RZ = 0.026, 0.019   # meio comprimento (x) e meia largura (z)
H = 0.019               # altura
CY = H / 2

STONE = srgb('#6c7882')
STONE_DARK = srgb('#4a545d')
STONE_LIGHT = srgb('#8e98a0')
VEIN = srgb('#e6e2d8')
VEIN_SHADOW = srgb('#b9b6ae')

# Plano do veio: quase em pé, atravessado na diagonal
VEIN_N = np.array([0.82, 0.18, -0.55])
VEIN_N = VEIN_N / np.linalg.norm(VEIN_N)
VEIN_D = 0.003


def vein(P, width=0.0016):
    """Máscara do veio (0 a 1): distância ao plano, com a borda ondulada."""
    d = np.sum((P - np.array([0.0, CY, 0.0])) * VEIN_N, axis=-1) - VEIN_D
    d = d + 0.0012 * fbm3(P, 90, 3, seed=4)
    w = width * (0.75 + 0.5 * (0.5 + 0.5 * noise3(P, 60, seed=9)))
    return 1 - smoothstep(w * 0.7, w * 1.15, np.abs(d))


def thin_vein(P):
    """Um veio fino que se ramifica do principal."""
    n = np.array([0.2, 0.3, 0.93])
    n = n / np.linalg.norm(n)
    d = np.sum((P - np.array([0.004, CY, 0.0])) * n, axis=-1) + 0.0015 * fbm3(P, 70, 3, seed=12)
    fade = smoothstep(-0.004, 0.012, P[..., 0])   # some na metade da pedra
    return (1 - smoothstep(0.00025, 0.0005, np.abs(d))) * fade


def disp(U, V, P):
    """Forma: o elipsoide fica torto e um lado mais gordo que o outro."""
    return 0.0016 * fbm3(P, 28, 2, seed=1) + 0.0007 * np.tanh(P[..., 0] * 60)


def micro(U, V, P):
    """Superfície quase lisa (gasta pela água): poros finos e o veio um pouco saltado."""
    return 0.00006 * fbm3(P, 500, 2, seed=6) + 0.00012 * vein(P)


def paint(U, V, P):
    blot = fbm3(P, 45, 3, seed=2)
    col = mix(STONE_DARK, STONE, smoothstep(-0.5, 0.3, blot))
    col = mix(col, STONE_LIGHT, smoothstep(0.2, 0.7, fbm3(P, 70, 2, seed=3)) * 0.6)
    # Pintas miúdas de mineral (claras e escuras)
    speck = noise3(P, 1400, seed=7)
    col = mix(col, STONE_LIGHT * 1.05, smoothstep(0.5, 0.8, speck) * 0.35)
    col = mix(col, STONE_DARK * 0.85, smoothstep(0.55, 0.8, -speck) * 0.3)
    # A barriga de baixo, que fica na lama, um pouco mais escura e quente
    under = 1 - smoothstep(0.002, 0.007, P[..., 1])
    col = mix(col, col * np.array([0.82, 0.8, 0.76]), under)
    v = vein(P)
    vcol = mix(VEIN_SHADOW, VEIN, smoothstep(-0.3, 0.4, fbm3(P, 200, 2, seed=8)))
    col = mix(col, vcol, v)
    col = mix(col, VEIN * 0.95, thin_vein(P) * 0.8)
    return col


def build():
    it = Item('pebble', tex=256, grid=2)
    profile = []
    n = 12
    for i in range(n + 1):
        t = -math.pi / 2 + math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        c = max(c, 0.02)
        # embaixo mais chato (assenta), em cima mais redondo
        squash = 0.7 if s < 0 else 1.0
        y = CY + (H / 2) * s * (squash if s < 0 else 1.0)
        rr = c ** 0.85
        profile.append((RX * rr, RZ * rr, y))
    # a base achatada encosta em y = 0
    lo = min(p[2] for p in profile)
    profile = [(a, b, h - lo) for a, b, h in profile]
    it.lathe(profile, paint, cols=24, rows=20, cells=(2, 2), disp=disp, micro=micro)
    return it


finish(build(), grip=(0.0, 0.008, 0.0), icon=dict(az=25, el=50))
