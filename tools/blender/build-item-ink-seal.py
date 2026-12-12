"""
Selo de tinta (inkan): um selo antigo de pedra-sabão esverdeada, com veios claros e escuros, de uns
6 cm de altura e 2,5 cm de lado. A seção é quadrada, de quinas gastas e polidas pela mão. Em cima, um
puxador entalhado em forma de nó (uma bola de laçadas cruzadas sobre um pescoço curto), furado de
frente a trás; por ali passa um cordão de seda vermelho, que dá a volta e termina num pendão.

A face de baixo está vermelha de tinta: um caractere inventado, em escrita de selo, dentro de uma
moldura; os traços ficam em relevo, vermelhão vivo, e o fundo rebaixado, vinho e mais escuro.

No jogo: em pé no chão; na mão, a Nagi o segura pelo meio. O ícone o mostra virado, com a face
vermelha para cima.

Rodar:  npm run assets:build -- item-ink-seal
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

HALF = 0.0125     # meio lado do selo
H = 0.041         # altura do corpo (o puxador vai até uns 6 cm)
FACE = 0.0112     # meio lado da face de baixo (antes da quina)
SQUARE = 0.26     # quanto a seção é quadrada (power do anel)
BALL_Y = 0.0515   # centro da bola do puxador
BALL_R = 0.0088

STONE = srgb('#7d8f74')
STONE_DARK = srgb('#52634c')
STONE_LIGHT = srgb('#a6b494')
VEIN = srgb('#cdd3b8')
VEIN_DARK = srgb('#3d4a39')
INK = srgb('#c3321f')
INK_DEEP = srgb('#6a1a12')
SILK = srgb('#b3261c')
SILK_LIGHT = srgb('#dc4a35')
SILK_DARK = srgb('#5c0f0b')

# Caractere inventado: traços retos (x0, x1, z0, z1), em frações do meio lado da face
STROKES = [
    (-0.60, 0.60, 0.50, 0.64),
    (-0.56, -0.42, -0.66, 0.56),
    (-0.56, 0.26, 0.04, 0.18),
    (0.13, 0.27, -0.30, 0.18),
    (-0.22, 0.62, -0.64, -0.50),
    (0.48, 0.62, -0.64, -0.02),
    (0.36, 0.56, 0.22, 0.40),
    (-0.28, -0.14, -0.40, -0.10),
]


# ---------------------------------------------------------------- pintura


def glyph(P):
    """Relevo do caractere e da moldura na face de baixo (1 = traço em relevo)."""
    wob = 0.03 * fbm3(P, 700, 2, seed=30)     # borda gasta, um pouco irregular
    a, b = P[..., 0] / FACE + wob, P[..., 2] / FACE - wob
    aa = 0.035
    out = np.zeros_like(a)
    for x0, x1, z0, z1 in STROKES:
        m = smoothstep(x0 - aa, x0 + aa, a) * (1 - smoothstep(x1 - aa, x1 + aa, a))
        m = m * smoothstep(z0 - aa, z0 + aa, b) * (1 - smoothstep(z1 - aa, z1 + aa, b))
        out = np.maximum(out, m)
    box = np.maximum(np.abs(a), np.abs(b))
    frame = smoothstep(0.76 - aa, 0.76 + aa, box) * (1 - smoothstep(0.90 - aa, 0.90 + aa, box))
    # Lascas na moldura (selo velho)
    chips = smoothstep(0.55, 0.7, noise3(P, 900, seed=31))
    return np.maximum(out, frame * (1 - chips))


def face_mask(P):
    """1 na face de baixo, 0 nas laterais."""
    return 1 - smoothstep(0.0002, 0.0009, P[..., 1])


def paint_stone(U, V, P):
    y = P[..., 1]
    base = fbm3(P, 90, 4, seed=1)
    col = mix(STONE_DARK, STONE, smoothstep(-0.5, 0.2, base))
    col = mix(col, STONE_LIGHT, smoothstep(0.2, 0.7, base) * 0.6)
    # Veios: linhas finas onde um ruído grande cruza o zero (claros) e alguns escuros
    v1 = np.abs(fbm3(P * np.array([1.0, 0.6, 1.0]), 70, 3, seed=2))
    col = mix(col, VEIN, (1 - smoothstep(0.015, 0.06, v1)) * 0.75)
    v2 = np.abs(fbm3(P, 110, 2, seed=3))
    col = mix(col, VEIN_DARK, (1 - smoothstep(0.006, 0.022, v2)) * smoothstep(-0.1, 0.3, fbm3(P, 40, 2, seed=7)) * 0.45)
    # Quinas gastas e polidas pela mão: mais claras
    corner = smoothstep(0.0095, 0.0122, np.minimum(np.abs(P[..., 0]), np.abs(P[..., 2])))
    col = mix(col, STONE_LIGHT, corner * 0.35 * (y < H - 0.001))
    # Tinta: a face toda, e um pouco subindo pelas laterais
    g = glyph(P)
    ink = mix(INK_DEEP, INK, g)
    ink = ink * (0.9 + 0.15 * fbm3(P, 400, 2, seed=4))[..., None]
    stain = (1 - smoothstep(0.0, 0.0035, y)) * smoothstep(0.1, 0.6, fbm3(P, 300, 2, seed=5) + 0.4)
    col = mix(col, INK_DEEP, stain * 0.55)
    return mix(col, ink, face_mask(P))


def micro_stone(U, V, P):
    v1 = np.abs(fbm3(P * np.array([1.0, 0.6, 1.0]), 70, 3, seed=2))
    rough = 0.00008 * fbm3(P, 500, 2, seed=6) - 0.00006 * (1 - smoothstep(0.015, 0.06, v1))
    return rough + 0.00045 * glyph(P) * face_mask(P)


def knot_grooves(P):
    """Laçadas cruzadas entalhadas na bola do puxador: 1 nos sulcos."""
    th = np.arctan2(P[..., 0], P[..., 2])
    yy = (P[..., 1] - BALL_Y) / BALL_R
    g1 = np.abs(np.sin(3 * th + 2.6 * yy))
    g2 = np.abs(np.sin(3 * th - 2.6 * yy))
    ball = smoothstep(0.044, 0.047, P[..., 1])
    return (1 - smoothstep(0.0, 0.22, np.minimum(g1, g2))) * ball


def knob_disp(U, V, P):
    th = np.arctan2(P[..., 0], P[..., 2])
    ball = smoothstep(0.045, 0.048, P[..., 1]) * (1 - smoothstep(0.057, 0.060, P[..., 1]))
    return 0.0007 * np.cos(6 * th) * ball


def paint_knob(U, V, P):
    col = paint_stone(U, V, P)
    return mix(col, VEIN_DARK, knot_grooves(P) * 0.55)


def micro_knob(U, V, P):
    return micro_stone(U, V, P) - 0.0006 * knot_grooves(P)


def silk_paint(length, threads=False):
    """Seda vermelha: cordão torcido, ou os fios soltos do pendão (`threads`)."""
    turns = length / 0.004

    def paint(U, V, P):
        if threads:
            f = np.mod(U * 22, 1.0)
            s = np.sin(np.pi * f) * (0.85 + 0.15 * noise3(P, 600, seed=40))
        else:
            s = np.sin(np.pi * np.mod(U * 2 + V * turns, 1.0))
        col = mix(SILK_DARK, SILK, smoothstep(0.05, 0.6, s))
        return mix(col, SILK_LIGHT, smoothstep(0.8, 1.0, s) * 0.4)

    def micro(U, V, P):
        if threads:
            return 0.00015 * np.sin(np.pi * np.mod(U * 22, 1.0))
        return 0.00025 * np.sin(np.pi * np.mod(U * 2 + V * turns, 1.0))

    return paint, micro


def length_of(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


# ---------------------------------------------------------------- montagem


def build():
    it = Item('ink-seal', tex=512, grid=8)

    body = [(0.0003, 0.0), (0.004, 0.0), (0.008, 0.0), (FACE, 0.0), (0.0121, 0.0003), (HALF, 0.0014),
            (HALF, 0.0200), (HALF, 0.0365), (0.0121, 0.0396), (0.0108, 0.0408), (0.0060, 0.0410), (0.0003, 0.0410)]
    it.lathe(body, paint_stone, cols=28, rows=24, cells=(8, 6), power=SQUARE, micro=micro_stone)

    # Puxador: pescoço curto e a bola de laçadas (sai um pouco de dentro do topo do corpo)
    knob = [(0.0094, 0.0402), (0.0076, 0.0428), (0.0068, 0.0450), (0.0080, 0.0475), (BALL_R, 0.0512),
            (0.0081, 0.0552), (0.0060, 0.0582), (0.0030, 0.0598), (0.0003, 0.0601)]
    it.lathe(knob, paint_knob, cols=16, rows=14, cells=(4, 2), power=0.75, disp=knob_disp, micro=micro_knob,
             cap_start=False)

    # Cordão: passa pelo furo da bola (de trás para a frente) e dá a volta pelo lado direito
    loop = [(0.0, BALL_Y, -0.0065), (0.0, BALL_Y - 0.0004, -0.0105), (0.0075, BALL_Y - 0.0016, -0.0118),
            (0.0135, BALL_Y - 0.0040, -0.0062), (0.0150, BALL_Y - 0.0058, 0.0), (0.0135, BALL_Y - 0.0040, 0.0062),
            (0.0075, BALL_Y - 0.0016, 0.0118), (0.0, BALL_Y - 0.0004, 0.0105), (0.0, BALL_Y, 0.0065)]
    paint, micro = silk_paint(length_of(loop))
    it.tube(loop, [0.0014] * len(loop), paint, cols=6, rows=20, cells=(2, 1), micro=micro, ref=(0, 1, 0), caps=False)

    # Nó onde o cordão se junta, e o pendão caindo ao lado do corpo
    knot = [(0.0148, BALL_Y - 0.0050, 0.0), (0.0156, BALL_Y - 0.0072, 0.0), (0.0162, BALL_Y - 0.0094, 0.0)]
    paint, micro = silk_paint(length_of(knot))
    it.tube(knot, [0.0024, 0.0030, 0.0020], paint, cols=6, rows=4, cells=(1, 1), micro=micro, caps=0.001)

    top = BALL_Y - 0.0094
    tassel = [(0.0166, top, 0.0), (0.0172, top - 0.0030, 0.0), (0.0176, top - 0.0055, 0.0),
              (0.0180, top - 0.0070, 0.0), (0.0184, top - 0.0150, 0.0), (0.0188, top - 0.0260, 0.0),
              (0.0190, top - 0.0290, 0.0)]
    paint, micro = silk_paint(length_of(tassel), threads=True)
    it.tube(tassel, [0.0020, 0.0029, 0.0022, 0.0028, 0.0036, 0.0042, 0.0030], paint, cols=8, rows=12, cells=(2, 1),
            micro=micro, ref=(0, 0, 1), caps=0.001)
    return it


finish(build(), grip=(0.0, 0.022, 0.0), icon=dict(az=30, el=35, rot=(-125, -18, 0)), budget=2500)
