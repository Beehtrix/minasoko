"""
Água da fonte termal: um copo de um gomo de bambu (take-zutsu), de uns 9 cm de altura e 5,5 de
diâmetro, quase cheio da água leitosa e mineral das fontes de Homura. O nó fica embaixo (é ele que
fecha o fundo), com o anel saltado na casca, a cicatriz marrom da bainha e o pó branco logo abaixo;
a casca é verde-oliva amarelando, com fibras verticais e pintinhas; a borda é cortada reta e mostra a
madeira clara com os pontinhos dos feixes. O perfil do torno sobe por fora, passa pelo corte e desce
por dentro até abaixo da água; a água é um disco à parte, levemente abaulado.

No jogo: em pé no chão, girando devagar; na mão, a Nagi segura pelo meio do copo.

Rodar:  npm run assets:build -- item-hot-spring-water
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402

H = 0.090            # altura
R_OUT = 0.0273       # raio de fora
R_IN = 0.0243        # raio de dentro (parede de 3 mm)
NODE_Y = 0.0085      # o anel do nó
WATER_Y = 0.0845     # nível da água (quase cheio)

SKIN = srgb('#6d7a3a')
SKIN_DARK = srgb('#4b5628')
SKIN_YELLOW = srgb('#a39a52')
BLOOM = srgb('#c4c8b0')
SCAR = srgb('#6a5230')
NODE_LINE = srgb('#3a3c1e')
WOOD = srgb('#d6c696')
WOOD_DARK = srgb('#a8945e')
INNER = srgb('#cbbd8c')
WATER = srgb('#c3cfc6')
WATER_DEEP = srgb('#8aa29b')

# (raio, altura), de baixo para cima: o fundo (o corte abaixo do nó), o nó, a casca, o corte da borda
# e a parede de dentro até abaixo da água
PROFILE = [
    (0.0006, 0.0010), (0.0120, 0.0008), (0.0220, 0.0003), (0.0262, 0.0000),
    (0.0271, 0.0015), (0.0273, 0.0055), (0.0280, 0.0075), (0.0284, NODE_Y),
    (0.0279, 0.0097), (0.0274, 0.0125), (0.0273, 0.0300), (0.0272, 0.0600),
    (0.0271, 0.0880), (0.0267, 0.0899), (0.0256, 0.0902), (0.0247, 0.0896),
    (R_IN, 0.0880), (R_IN, 0.0800),
]
WATER_PROFILE = [(0.0006, WATER_Y + 0.0006), (0.0120, WATER_Y + 0.0005), (0.0200, WATER_Y + 0.0002),
                 (R_IN + 0.0004, WATER_Y - 0.0002)]


def v_rows(profile, step=0.0045):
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


def fibers(P, k_th=40.0, k_y=4.0, seed=0):
    """Fibras verticais da casca: ruído em volta do copo (fecha na volta), esticado na altura."""
    th = np.arctan2(P[..., 2], P[..., 0])
    Q = np.stack([np.cos(th) * k_th, P[..., 1] * k_y / 0.09, np.sin(th) * k_th], axis=-1)
    return noise3(Q, 1.0, seed=seed)


def zones(P):
    """Máscaras: o corte de cima, a parede de dentro e o corte do fundo."""
    r = np.hypot(P[..., 0], P[..., 2])
    y = P[..., 1]
    top = smoothstep(0.0890, 0.0897, y) * smoothstep(0.0270, 0.0266, r)
    inside = smoothstep(0.0258, 0.0250, r) * smoothstep(0.070, 0.075, y)
    inside = inside * (1 - top)
    bottom = smoothstep(0.0013, 0.0005, y)
    return top, inside, bottom, r, y


def micro(U, V, P):
    top, inside, bottom, r, y = zones(P)
    skin = 0.00007 * fibers(P, 60.0, 3.0, seed=1)
    cut = 0.0002 * smoothstep(0.55, 0.9, noise3(P, 1400, seed=2))     # os feixes no corte
    return skin * (1 - top - bottom) + cut * np.maximum(top, bottom)


def paint_cup(U, V, P):
    top, inside, bottom, r, y = zones(P)
    # Casca: verde-oliva, fibras verticais, amarelando em manchas
    f = fibers(P, 45.0, 3.0, seed=3) * 0.6 + fibers(P, 12.0, 1.5, seed=4) * 0.4
    col = mix(SKIN_DARK, SKIN, (0.55 + 0.45 * f)[..., None])
    yellow = smoothstep(-0.1, 0.6, fbm3(P, 35, 3, seed=5))
    col = mix(col, SKIN_YELLOW, yellow[..., None] * 0.55)
    col = mix(col, SKIN_DARK * 0.8, smoothstep(0.65, 0.9, noise3(P, 500, seed=6))[..., None] * 0.5)   # pintinhas
    # Nó: a linha escura no anel, a cicatriz marrom da bainha logo abaixo e o pó branco acima
    d = y - NODE_Y
    col = mix(col, NODE_LINE, (1 - smoothstep(0.0003, 0.0010, np.abs(d)))[..., None] * 0.8)
    scar = smoothstep(-0.0042, -0.0030, d) * (1 - smoothstep(-0.0018, -0.0010, d))
    col = mix(col, SCAR, (scar * (0.6 + 0.4 * fibers(P, 30.0, 1.0, seed=7)))[..., None] * 0.8)
    bloom = smoothstep(0.0012, 0.0024, d) * (1 - smoothstep(0.0035, 0.0075, d + 0.002 * fbm3(P, 120, 2, seed=12)))
    col = mix(col, BLOOM, (bloom * (0.5 + 0.5 * smoothstep(-0.4, 0.4, fbm3(P, 200, 2, seed=8))))[..., None] * 0.5)
    # A casca escurece um pouco junto do corte (onde a mão pega e a água respinga)
    col = mix(col, SKIN_DARK, smoothstep(0.084, 0.0895, y)[..., None] * 0.35)
    # Madeira dos cortes, com os pontinhos dos feixes; por dentro, a pele clara do bambu
    wood = mix(WOOD_DARK, WOOD, (0.6 + 0.4 * fbm3(P, 300, 2, seed=9))[..., None])
    wood = mix(wood, WOOD_DARK * 0.75, smoothstep(0.55, 0.9, noise3(P, 1400, seed=2))[..., None] * 0.7)
    inner = shade(INNER, 0.93 + 0.08 * fibers(P, 50.0, 2.0, seed=10))
    inner = mix(inner, WOOD_DARK, smoothstep(0.083, 0.078, y)[..., None] * 0.35)   # mais escuro perto da água
    col = mix(col, inner, inside[..., None])
    return mix(col, wood, np.maximum(top, bottom)[..., None])


def paint_water(U, V, P):
    r = np.hypot(P[..., 0], P[..., 2])
    col = mix(WATER, WATER_DEEP, smoothstep(0.008, 0.024, r)[..., None] * 0.6)
    # Nuvens minerais na água leitosa
    col = mix(col, WATER * 1.04, smoothstep(0.0, 0.6, fbm3(P, 110, 3, seed=11))[..., None] * 0.5)
    return mix(col, WATER_DEEP * 0.85, smoothstep(0.0228, R_IN + 0.0004, r)[..., None] * 0.5)


def build():
    it = Item('hot-spring-water', tex=512, grid=4)
    it.lathe(PROFILE, paint_cup, cols=22, cells=(4, 3), v_rows=v_rows(PROFILE), micro=micro, cap_end=False)
    it.lathe(WATER_PROFILE, paint_water, cols=22, cells=(1, 1), v_rows=np.linspace(0, 1, 5), cap_end=False)
    return it


finish(build(), grip=(0.0, 0.045, 0.0), icon=dict(az=25, el=34), budget=2000)
