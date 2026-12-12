"""
Pepino: pepino japonês fino (uns 20 cm por 2,5 cm), levemente curvo, deitado ao longo de x. Casca
verde-escura com listras mais claras pelo comprimento, salpicada de espinhos pequenos (caroços com a
ponta clara, no relevo fino e na pintura), a mancha amarelada de onde ficou deitado na horta, o
cabinho verde-marrom cortado numa ponta e o resto seco da flor na outra.

No jogo: deitado no chão, girando devagar; na mão, a Nagi segura pelo meio. É o petisco do Mogu.

Rodar:  npm run assets:build -- item-cucumber
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402

HALF = 0.100       # meio comprimento (sem o cabinho)
R = 0.0127         # raio maior
CY = R             # o eixo fica a esta altura: a barriga encosta no chão
BOW = 0.010        # quanto o meio sai da reta (curva para a frente, em z)

SKIN = srgb('#2b4720')
SKIN_DARK = srgb('#182812')
STRIPE = srgb('#56783a')
WART_TIP = srgb('#c9d3a0')
GROUND_SPOT = srgb('#a9a865')
NECK = srgb('#5f7f37')
FLOWER = srgb('#8a6f38')
FLOWER_DARK = srgb('#4b3a1f')
STEM = srgb('#5d6a2e')
STEM_CUT = srgb('#9c9160')


def bow(x):
    """Desvio em z do eixo do pepino, em cada x (parábola: o meio sai BOW para a frente)."""
    t = np.clip(x / HALF, -1.2, 1.2)
    return BOW * (1 - t * t) - BOW * 0.5


def curve(U, V, P):
    """Deslocamento que entorta o pepino (o mesmo para a malha e o normal map)."""
    out = np.zeros(P.shape)
    out[..., 2] = bow(P[..., 0])
    return out


def ends(P):
    """0 no meio, 1 perto das pontas: as listras e os espinhos somem nas pontas."""
    return smoothstep(0.070, 0.096, np.abs(P[..., 0]))


def warts(P):
    """Espinhos: caroços miúdos e próximos, de ruído fino (0 a 1)."""
    return smoothstep(0.35, 0.75, noise3(P, 650, seed=4))


def stripes(U, P):
    """Listras claras pelo comprimento: ondas em volta do eixo, tortas por ruído no espaço."""
    wob = fbm3(P, 14, 2, seed=2)
    s = 0.5 + 0.5 * np.cos(2 * np.pi * (U * 13) + wob * 1.6)
    broken = smoothstep(-0.35, 0.35, fbm3(P, 70, 2, seed=6))
    return smoothstep(0.6, 0.97, s) * (0.25 + 0.75 * broken)


def disp(U, V, P):
    # Superfície levemente irregular (não é um cilindro perfeito)
    return 0.00035 * fbm3(P, 45, 2, seed=1) * (1 - ends(P) * 0.6)


def micro(U, V, P):
    w = warts(P) * (1 - ends(P) * 0.7)
    return 0.0007 * w + 0.00012 * fbm3(P, 250, 2, seed=8)


def paint(U, V, P):
    x = P[..., 0]
    n = fbm3(P, 80, 3, seed=3)
    col = mix(SKIN_DARK, SKIN, 0.55 + 0.45 * n)
    col = mix(col, STRIPE, stripes(U, P)[..., None] * 0.55 * (1 - ends(P))[..., None])
    # Mancha amarelada embaixo (U perto de 0 = a parte que encostava na terra)
    under = np.cos(2 * np.pi * U)            # 1 embaixo, -1 em cima
    spot = smoothstep(0.55, 0.95, under + 0.25 * fbm3(P, 40, 2, seed=9)) * smoothstep(0.085, 0.03, np.abs(x + 0.01))
    col = mix(col, GROUND_SPOT, spot[..., None] * 0.6)
    # Espinhos: base mais escura e ponta clara
    w = warts(P) * (1 - ends(P) * 0.7)
    col = mix(col, SKIN_DARK * 0.8, smoothstep(0.0, 0.3, w)[..., None] * 0.35)
    col = mix(col, WART_TIP, smoothstep(0.75, 1.0, w)[..., None] * 0.45)
    # Pescoço do lado do cabinho: mais claro e amarelado
    neck = smoothstep(0.080, 0.099, x)
    col = mix(col, NECK, neck[..., None] * 0.7)
    # Resto seco da flor, na outra ponta
    fl = smoothstep(-0.0982, -0.1002, x)
    fl_col = mix(FLOWER_DARK, FLOWER, (0.5 + 0.5 * noise3(P, 900, seed=5))[..., None])
    col = mix(col, fl_col, fl[..., None])
    ring = smoothstep(-0.0965, -0.0982, x) * (1 - fl)
    return mix(col, SKIN_DARK * 0.7, ring[..., None] * 0.6)


def paint_stem(U, V, P):
    n = fbm3(P, 600, 2, seed=12)
    col = shade(STEM, 0.9 + 0.15 * n)
    col = mix(col, STEM * 0.7, (0.5 + 0.5 * np.cos(2 * np.pi * U * 5))[..., None] * 0.35)   # quinas do cabinho
    return mix(col, STEM_CUT, smoothstep(0.86, 0.95, V)[..., None])


def build():
    it = Item('cucumber', tex=512, grid=4)
    prof = [
        (0.0003, -0.1010),
        (0.0040, -0.0995),
        (0.0072, -0.0965),
        (0.0100, -0.0915),
        (0.0118, -0.0830),
        (0.0125, -0.0650),
        (0.0127, -0.0300),
        (0.0126, 0.0100),
        (0.0121, 0.0500),
        (0.0111, 0.0740),
        (0.0094, 0.0880),
        (0.0070, 0.0960),
        (0.0040, 0.0995),
        (0.0004, 0.1008),
    ]
    it.lathe(prof, paint, cols=16, rows=30, cells=(2, 4), center=(CY, 0.0), axis='x', disp=disp, micro=micro,
             offset=curve, cap_start=False, cap_end=False)   # a tampa do kit não segue o `offset`
    # Cabinho: sai da ponta de +x, um pouco torto, com a base alargada
    xs = [0.0985, 0.1030, 0.1080, 0.1125]
    pts = [(x, CY + dy, float(bow(np.array(x))) + dz) for x, dy, dz in zip(xs, (0, 0.0003, 0.0009, 0.0016),
                                                                         (0, 0.0004, 0.0012, 0.0020))]
    it.tube(pts, [0.0034, 0.0021, 0.0018, 0.0019], paint_stem, cols=6, rows=6, cells=(1, 1), caps=0.0004)
    return it


finish(build(), grip=(0.0, CY, float(bow(np.array(0.0)))), icon=dict(az=0, el=35, rot=(0, 0, 32)), budget=1500)
