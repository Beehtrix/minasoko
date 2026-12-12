"""
Chá de ervas: um yunomi (xícara de cerâmica sem alça, de uns 7 cm de altura e 6,5 de diâmetro) com
chá verde-amarelado até uns 80%. Esmalte terroso verde-acinzentado, mais grosso e escuro onde
escorreu (gotas descendo para o pé), ralo e marrom na borda, salpicado de pintinhas de ferro; o pé
de barro fica sem esmalte. O perfil do torno sobe por fora, dobra na borda e desce por dentro até
abaixo do chá; o chá é um disco à parte, levemente abaulado.

No jogo: em pé no chão, girando devagar; na mão, a Nagi segura pelo meio da xícara.

Rodar:  npm run assets:build -- item-herb-tea
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402

H = 0.070            # altura
TEA_Y = 0.056        # nível do chá (80%)
GLAZE_Y = 0.0115     # onde o esmalte termina (sem as gotas)

GLAZE = srgb('#69745a')
GLAZE_POOL = srgb('#3c4636')
GLAZE_PALE = srgb('#8e917a')
RIM = srgb('#7b5e40')
CLAY = srgb('#9a6a46')
CLAY_DARK = srgb('#6e4a32')
IRON = srgb('#3a2a1e')
TEA = srgb('#7f873a')
TEA_DEEP = srgb('#4a5524')

# (raio, altura), de baixo para cima: dentro do pé, o anel do pé, a parede de fora, a borda e a
# parede de dentro, até abaixo do nível do chá
PROFILE = [
    (0.0006, 0.0025), (0.0110, 0.0025), (0.0190, 0.0022), (0.0207, 0.0010),
    (0.0222, 0.0000), (0.0255, 0.0000), (0.0268, 0.0012), (0.0272, 0.0045),
    (0.0286, 0.0072), (0.0306, 0.0135), (0.0319, 0.0260), (0.0325, 0.0420),
    (0.0326, 0.0590), (0.0322, 0.0675), (0.0315, 0.0696), (0.0301, 0.0702),
    (0.0288, 0.0693), (0.0283, 0.0665), (0.0281, 0.0590), (0.0279, 0.0520),
]
TEA_PROFILE = [(0.0006, TEA_Y + 0.0006), (0.0100, TEA_Y + 0.0005), (0.0200, TEA_Y + 0.0002), (0.0286, TEA_Y - 0.0002)]


def v_rows(profile, step=0.004):
    """Fileiras da malha: uma em cada ponto do perfil (as quinas ficam) e mais nos trechos longos."""
    arc = [0.0]
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        arc.append(arc[-1] + math.hypot(r1 - r0, y1 - y0))
    out = []
    for a, b in zip(arc, arc[1:]):
        n = max(1, round((b - a) / step))
        out += [a + (b - a) * k / n for k in range(n)]
    out.append(arc[-1])
    return np.array(out) / arc[-1]


def polar(P):
    r = np.hypot(P[..., 0], P[..., 2])
    th = np.arctan2(P[..., 2], P[..., 0])
    return r, th, P[..., 1]


def ring_noise(th, y, k_th, k_y, seed):
    """Ruído em volta da xícara (fecha na volta) e esticado na altura: escorridos verticais."""
    Q = np.stack([np.cos(th) * k_th, y * k_y, np.sin(th) * k_th], axis=-1)
    return noise3(Q, 1.0, seed=seed)


def glaze_edge(th):
    """Altura onde o esmalte termina em cada ângulo: a linha base menos as gotas que escorreram."""
    drip = smoothstep(0.25, 0.75, ring_noise(th, np.zeros_like(th), 9.0, 0.0, 21))
    wide = 0.5 + 0.5 * ring_noise(th, np.zeros_like(th), 2.5, 0.0, 22)
    long = smoothstep(0.55, 0.8, ring_noise(th, np.zeros_like(th), 6.0, 0.0, 23))
    return GLAZE_Y + 0.0012 * wide - 0.0050 * drip - 0.0035 * drip * long


def zones(P):
    """Máscaras: dentro (parede interna), borda, e quanto há de esmalte (0 = barro do pé)."""
    r, th, y = polar(P)
    inside = (smoothstep(0.0300, 0.0292, r) * smoothstep(0.045, 0.050, y))
    rim = smoothstep(0.0688, 0.0699, y)
    glazed = smoothstep(-0.0004, 0.0004, y - glaze_edge(th))
    glazed = np.maximum(glazed, inside)
    return inside, rim, glazed, r, th, y


def micro(U, V, P):
    inside, rim, glazed, r, th, y = zones(P)
    clay = 0.00025 * fbm3(P, 500, 2, seed=3)                       # barro áspero
    edge = glazed * (1 - smoothstep(0.0, 0.004, y - glaze_edge(th))) * 0.0004   # a borda grossa do esmalte
    throw = 0.00007 * np.sin(y * 2 * np.pi / 0.009 + 2.0 * fbm3(P, 30, 2, seed=4))   # marcas do torno, leves
    return clay * (1 - glazed) + edge + throw * glazed * (1 - inside)


def paint_cup(U, V, P):
    inside, rim, glazed, r, th, y = zones(P)
    # Barro do pé
    clay = mix(CLAY_DARK, CLAY, (0.5 + 0.5 * fbm3(P, 160, 3, seed=5))[..., None])
    clay = mix(clay, IRON, smoothstep(0.6, 0.9, noise3(P, 900, seed=6))[..., None] * 0.5)
    # Esmalte: escorridos verticais, mais escuro onde junta (perto do fim, nas gotas e no fundo)
    runs = ring_noise(th, y, 14.0, 90.0, 7) * 0.6 + ring_noise(th, y, 5.0, 30.0, 8) * 0.4
    col = mix(GLAZE, GLAZE_PALE, smoothstep(0.1, 0.8, runs)[..., None] * 0.6)
    col = mix(col, GLAZE_POOL, smoothstep(-0.2, -0.7, runs)[..., None] * 0.45)
    pool = 1 - smoothstep(0.0, 0.007, y - glaze_edge(th))
    col = mix(col, GLAZE_POOL, (pool * (1 - inside))[..., None] * 0.75)
    # Pintinhas de ferro no esmalte
    col = mix(col, IRON, smoothstep(0.72, 0.95, noise3(P, 1100, seed=9))[..., None] * 0.6)
    # Por dentro, um pouco mais claro e liso; na borda, o esmalte ralo deixa o marrom aparecer
    col = mix(col, shade(GLAZE_PALE, 0.92 + 0.08 * fbm3(P, 120, 2, seed=10)), inside[..., None] * 0.55)
    col = mix(col, RIM, (rim * (0.6 + 0.4 * smoothstep(-0.3, 0.4, fbm3(P, 300, 2, seed=11))))[..., None])
    return mix(clay, col, glazed[..., None])


def paint_tea(U, V, P):
    r = np.hypot(P[..., 0], P[..., 2])
    col = mix(TEA, TEA_DEEP, smoothstep(0.012, 0.028, r)[..., None] * 0.7)
    col = col * (0.95 + 0.07 * fbm3(P, 90, 3, seed=12))[..., None]
    # Pedacinhos de erva no fundo e o anel mais escuro onde encosta na parede
    bits = smoothstep(0.8, 0.95, noise3(P, 700, seed=13))
    col = mix(col, TEA_DEEP * 0.6, bits[..., None] * 0.6)
    return mix(col, TEA_DEEP * 0.75, smoothstep(0.0265, 0.0284, r)[..., None] * 0.6)


def build():
    it = Item('herb-tea', tex=512, grid=4)
    it.lathe(PROFILE, paint_cup, cols=22, cells=(4, 3), v_rows=v_rows(PROFILE), micro=micro, cap_end=False)
    it.lathe(TEA_PROFILE, paint_tea, cols=22, cells=(1, 1), v_rows=np.linspace(0, 1, 5), cap_end=False)
    return it


finish(build(), grip=(0.0, 0.035, 0.0), icon=dict(az=25, el=34), budget=2000)
