"""
Bomba de fumaça (metsubushi / hōrokudama): bola de uns 7 cm de barro coberta de papel colado em gomos e
laqueada de cinza-escuro, amarrada com um barbante de cânhamo cruzado por cima e por baixo. No alto, no
nó do barbante, sai um pavio curto de papel torcido, de ponta queimada. As emendas dos gomos e os dois
discos de papel dos polos ficam na pintura e no relevo fino; o barbante e o pavio são modelados.
No chão fica pousada, com o pavio para cima. A mão segura pelo meio.

Rodar:  npm run assets:build -- item-smoke-bomb
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

R = 0.034            # raio da bola
TW = 0.0014          # raio do barbante
TW_R = R + 0.0005    # raio da linha do barbante (meio afundado no papel)
CY = TW_R + TW       # centro: o barbante de baixo encosta no chão
TOP = CY + R
GORES = 8
POLE = 0.009         # raio dos discos de papel dos polos

LACQUER = srgb('#3e3d3b')
LACQUER_DARK = srgb('#262524')
LACQUER_WORN = srgb('#6a655c')
PAPER_EDGE = srgb('#57534c')
HEMP = srgb('#a88f5e')
HEMP_DARK = srgb('#6b5838')
FUSE = srgb('#b8703e')
FUSE_DARK = srgb('#5e3520')
CHAR = srgb('#1c1916')


# ---------------------------------------------------------------- bola


def gore_coords(U, P):
    """Posição dentro do gomo (0 a 1 de uma emenda à outra) e distância (m) até o polo mais perto."""
    g = np.mod(U * GORES, 1.0)
    rho = np.hypot(P[..., 0], P[..., 2])
    return g, rho


def seam_masks(U, P):
    """Emendas do papel: a borda do gomo de cima (que se sobrepõe) e a borda dos discos dos polos."""
    g, rho = gore_coords(U, P)
    wob = 0.012 * noise3(P, 400, seed=4)
    seam = 1 - smoothstep(0.0, 0.035, g + wob)              # borda de um gomo, logo depois da emenda
    shadow = smoothstep(0.955, 1.0, g + wob)                  # sombra da borda, do outro lado
    pole = smoothstep(POLE - 0.0004, POLE + 0.0004, rho + 0.0006 * noise3(P, 500, seed=6))
    disc_edge = smoothstep(POLE - 0.0006, POLE, rho) * (1 - smoothstep(POLE, POLE + 0.0006, rho))
    return seam * pole, shadow * pole, disc_edge


def ball_disp(U, V, P):
    """Cada gomo estufa um pouco (o papel colado puxa nas emendas)."""
    g, rho = gore_coords(U, P)
    lat = np.clip(rho / R, 0, 1)
    return 0.0007 * np.sin(np.pi * g) * lat ** 2


def ball_micro(U, V, P):
    seam, shadow, disc = seam_masks(U, P)
    paper = 0.00005 * fbm3(P, 900, 2, seed=2)
    return 0.00018 * seam + 0.00015 * disc + paper - 0.00008 * shadow


def ball_paint(U, V, P):
    g, rho = gore_coords(U, P)
    col = mix(LACQUER_DARK, LACQUER, 0.6 + 0.4 * fbm3(P, 90, 3, seed=1))
    # Laca gasta no alto dos gomos e no "equador" (onde a bola rola e é pega), mostrando o papel por baixo
    lat = np.clip(rho / R, 0, 1)
    rub = np.sin(np.pi * g) * lat ** 3 * (0.5 + 0.5 * fbm3(P, 160, 2, seed=8))
    col = mix(col, LACQUER_WORN, smoothstep(0.45, 0.85, rub) * 0.55)
    # Fibra do papel sob a laca, bem leve
    col = col * (0.95 + 0.06 * noise3(P, 1100, seed=3))[..., None]
    seam, shadow, disc = seam_masks(U, P)
    col = mix(col, PAPER_EDGE, seam * 0.8)
    col = mix(col, LACQUER_DARK * 0.6, shadow * 0.7)
    col = mix(col, PAPER_EDGE, disc * 0.7)
    # Mancha de fuligem em volta do pavio
    top = smoothstep(0.012, 0.0, np.hypot(P[..., 0], P[..., 2])) * smoothstep(CY, TOP, P[..., 1])
    return mix(col, CHAR, top * 0.45)


# ---------------------------------------------------------------- barbante e pavio


def hemp_paint(U, V, P):
    twist = np.mod(U * 2 + V * 90, 1.0)                     # dois fios torcidos
    strand = np.sin(np.pi * twist)
    col = mix(HEMP_DARK, HEMP, smoothstep(0.1, 0.8, strand))
    return col * (0.88 + 0.14 * fbm3(P, 300, 2, seed=12))[..., None]


def hemp_micro(U, V, P):
    twist = np.mod(U * 2 + V * 90, 1.0)
    return 0.00025 * np.sin(np.pi * twist)


def knot_paint(U, V, P):
    col = mix(HEMP_DARK, HEMP, 0.5 + 0.5 * noise3(P, 1500, seed=13))
    return col * (0.9 + 0.1 * fbm3(P, 400, 2, seed=14))[..., None]


def fuse_paint(U, V, P):
    twist = np.mod(U + V * 9, 1.0)                          # papel torcido em espiral
    col = mix(FUSE_DARK, FUSE, smoothstep(0.05, 0.6, np.sin(np.pi * twist)))
    col = col * (0.9 + 0.12 * noise3(P, 900, seed=15))[..., None]
    burnt = smoothstep(0.84, 0.97, V + 0.04 * noise3(P, 800, seed=16))
    return mix(col, CHAR, burnt)


def fuse_micro(U, V, P):
    twist = np.mod(U + V * 9, 1.0)
    return 0.0002 * np.sin(np.pi * twist)


# ---------------------------------------------------------------- montagem


def loop(phi, n=24):
    """Volta do barbante num plano vertical (direção `phi` no chão), começando e terminando embaixo."""
    d = np.array([math.cos(phi), 0.0, math.sin(phi)])
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + 2 * math.pi * i / n
        p = np.array([0.0, CY, 0.0]) + TW_R * (math.cos(a) * d + math.sin(a) * np.array([0.0, 1.0, 0.0]))
        pts.append(tuple(p))
    ref = tuple(np.cross(d, [0.0, 1.0, 0.0]))
    return pts, ref


def build():
    it = Item('smoke-bomb', tex=512, grid=4)

    prof = []
    n = 14
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        prof.append((max(R * math.cos(a), R * 0.02), CY + R * math.sin(a)))
    it.lathe(prof, ball_paint, cols=20, rows=14, cells=(4, 2), disp=ball_disp, micro=ball_micro)

    # Duas voltas de barbante cruzadas
    for phi in (0.0, math.pi / 2):   # sobre as emendas (os gomos se encontram nos eixos e nas diagonais)
        pts, ref = loop(phi)
        it.tube(pts, [TW] * len(pts), hemp_paint, cols=5, rows=30, cells=(2, 1), ref=ref, caps=False,
                micro=hemp_micro)

    # Nó no alto e o pavio saindo dele
    knot = [(0.0005, TOP - 0.0004), (0.0034, TOP + 0.0005), (0.0036, TOP + 0.0022), (0.0026, TOP + 0.0036),
            (0.0012, TOP + 0.0044)]
    it.lathe(knot, knot_paint, cols=8, rows=5, cells=(1, 1))
    # As duas pontas do barbante, soltas do nó e caídas sobre a bola
    for phi, reach in ((0.8, 0.40), (1.75, 0.33)):
        tail = []
        for i in range(5):
            th = 0.06 + reach * i / 4
            rr = TW_R + TW * 0.6
            tail.append((rr * math.sin(th) * math.cos(phi), CY + rr * math.cos(th), rr * math.sin(th) * math.sin(phi)))
        it.tube(tail, [TW * 1.05, TW, TW, TW * 0.95, TW * 0.9], hemp_paint, cols=5, rows=8, cells=(1, 1),
                ref=(-math.sin(phi), 0.0, math.cos(phi)), caps=0.0005, micro=hemp_micro)

    fuse = [(0.0, TOP + 0.002, 0.0), (0.0004, TOP + 0.010, 0.0003), (0.0020, TOP + 0.018, 0.0010),
            (0.0054, TOP + 0.0245, 0.0022), (0.0098, TOP + 0.0282, 0.0034)]
    it.tube(fuse, [0.0019, 0.0017, 0.0015, 0.0013, 0.0011], fuse_paint, cols=6, rows=12, cells=(1, 1), caps=0.0006,
            micro=fuse_micro)
    return it


finish(build(), grip=(0.0, CY, 0.0), icon=dict(az=25, el=30), budget=1800)
