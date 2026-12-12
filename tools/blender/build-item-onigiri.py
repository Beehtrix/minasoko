"""
Onigiri: bolinho de arroz em triângulo de cantos redondos, em pé, com a folha de alga (nori)
dobrada em volta da base, na frente e atrás. Os grãos aparecem no relevo fino e na pintura.

Rodar:  npm run assets:build -- item-onigiri
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402
from lib.textures import fbm2  # noqa: E402

R = 0.044          # raio médio do triângulo
TRI = 0.15         # quanto a seção vira triângulo (0 = disco)
THICK = 0.036      # espessura (frente a trás)
CY = R * (1 - TRI)  # o centro fica a esta altura: a base, achatada, encosta no chão
NORI_TOP = 0.034   # até onde a alga sobe, na frente e atrás
NORI_HALF = 0.024  # meia largura da faixa de alga

RICE = srgb('#efe8d8')
RICE_SHADOW = srgb('#cfc4ad')
NORI = srgb('#1c2620')
NORI_SHEEN = srgb('#34443a')


def angle(P):
    """Ângulo em volta do eixo (z), 0 = para cima."""
    return np.arctan2(P[..., 0], P[..., 1] - CY)


def tri(U, V, P):
    """Relevo grande: o disco vira triângulo de cantos redondos (o raio cresce nos cantos)."""
    r = np.hypot(P[..., 0], P[..., 1] - CY)
    return r * TRI * np.cos(3 * angle(P))


def grains(P, scale=380):
    """Grãos de arroz: manchas alongadas de ruído fino, 0 a 1."""
    return smoothstep(0.12, 0.5, noise3(P, scale, seed=3))


def nori_mask(P):
    """A faixa de alga: da base até NORI_TOP, larga NORI_HALF, dobrada pelos dois lados (frente e trás)."""
    y = P[..., 1]
    x = P[..., 0]
    edge_wobble = 0.0012 * fbm2(x * 400, y * 400, 2, seed=8)
    up = 1 - smoothstep(NORI_TOP - 0.0008, NORI_TOP + 0.0008, y + edge_wobble)
    side = 1 - smoothstep(NORI_HALF - 0.0008, NORI_HALF + 0.0008, np.abs(x) + edge_wobble)
    return up * side


def micro(U, V, P):
    rice = 0.0007 * grains(P) + 0.0002 * fbm3(P, 160, 2, seed=5)
    nori = 0.00015 * fbm2(P[..., 0] * 400, P[..., 1] * 60, 2, seed=9)   # fibras da folha
    m = nori_mask(P)
    return rice * (1 - m) + nori * m + 0.0004 * m   # a folha fica um pouco por cima do arroz


def paint(U, V, P):
    g = grains(P)
    rice = mix(RICE_SHADOW, RICE, 0.55 + 0.45 * g)
    rice = rice * (0.96 + 0.05 * fbm3(P, 150, 3, seed=2))[..., None]
    fiber = fbm2(P[..., 0] * 400, P[..., 1] * 60, 3, seed=11)
    nori = mix(NORI, NORI_SHEEN, smoothstep(-0.1, 0.6, fiber) * 0.6)
    m = nori_mask(P)
    col = mix(rice, nori, m)
    # Um fio de arroz aparecendo na borda da alga
    border = smoothstep(0.0, 0.5, m) * (1 - smoothstep(0.5, 1.0, m))
    return mix(col, RICE_SHADOW, border * 0.4)


def build():
    it = Item('onigiri', tex=512, grid=2)
    h = THICK / 2
    profile = [
        (R * 0.02, -h),
        (R * 0.40, -h * 0.99),
        (R * 0.72, -h * 0.93),
        (R * 0.91, -h * 0.76),
        (R, -h * 0.40),
        (R, h * 0.40),
        (R * 0.91, h * 0.76),
        (R * 0.72, h * 0.93),
        (R * 0.40, h * 0.99),
        (R * 0.02, h),
    ]
    it.lathe(profile, paint, cols=24, rows=18, cells=(2, 2), center=(0.0, CY), axis='z', disp=tri, micro=micro)
    return it


finish(build(), grip=(0.0, CY, 0.0), icon=dict(az=20, el=20))
