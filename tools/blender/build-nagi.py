"""
Nagi, a protagonista. Visual retrô realista (era PS2): 1,60 m, proporções reais, poucos polígonos,
uma textura pintada. Gi índigo com capuz e máscara, faixas nos antebraços e canelas, katana curta
nas costas, couro no ombro e na cintura, gola do lenço laranja (a fita do lenço é simulada no jogo).

Rodar:  blender -b -P tools/blender/build-nagi.py
Gera:   assets-src/nagi.blend, assets-src/textures/nagi.png, docs/previews/nagi.png,
        frontend/public/assets/models/nagi.glb, frontend/src/data/nagi-skeleton.json

Espaço do jogo: x = direita do mundo (lado ESQUERDO da Nagi), y = cima, z = frente dela. Metros.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import export, preview, rig  # noqa: E402
from lib.mesh import MeshBuilder, ring, ring_vs  # noqa: E402
from lib.textures import Canvas, band, fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402

TEX = 512

# ---------- esqueleto (posições absolutas) ----------
BONES = [
    ('hips', None, (0, 0.90, 0)),
    ('spine', 'hips', (0, 0.98, 0)),
    ('chest', 'spine', (0, 1.12, 0)),
    ('neck', 'chest', (0, 1.37, 0)),
    ('head', 'neck', (0, 1.43, 0)),
    ('headLook', 'head', (0, 1.43, 0)),  # olhar procedural do jogo; a malha da cabeça segue este osso
    ('upperArm_L', 'chest', (0.158, 1.32, 0)),
    ('forearm_L', 'upperArm_L', (0.158, 1.06, 0)),
    ('hand_L', 'forearm_L', (0.158, 0.83, 0)),
    ('upperArm_R', 'chest', (-0.158, 1.32, 0)),
    ('forearm_R', 'upperArm_R', (-0.158, 1.06, 0)),
    ('hand_R', 'forearm_R', (-0.158, 0.83, 0)),
    ('thigh_L', 'hips', (0.085, 0.86, 0)),
    ('shin_L', 'thigh_L', (0.085, 0.46, 0)),
    ('foot_L', 'shin_L', (0.085, 0.07, 0)),
    ('thigh_R', 'hips', (-0.085, 0.86, 0)),
    ('shin_R', 'thigh_R', (-0.085, 0.46, 0)),
    ('foot_R', 'shin_R', (-0.085, 0.07, 0)),
]

# ---------- atlas (u0, v0, u1, v1) ----------
RECT = {
    'torso': (0.0, 0.5, 0.5, 1.0),
    'head': (0.5, 0.5, 1.0, 1.0),
    'leg': (0.0, 0.0, 0.25, 0.5),
    'arm': (0.25, 0.0, 0.5, 0.5),
    'foot': (0.5, 0.25, 0.625, 0.5),
    'hand': (0.625, 0.25, 0.75, 0.5),
    'scarf': (0.75, 0.25, 1.0, 0.5),
    'leather': (0.5, 0.0, 0.75, 0.25),
    'katana': (0.75, 0.0, 1.0, 0.25),
}

# ---------- cores ----------
INDIGO = srgb('#232b3f')
INDIGO_DARK = srgb('#191f2e')
TRIM = srgb('#3b4860')
UNDER = srgb('#10141d')
WRAP = srgb('#4a4b52')
SKIN = srgb('#d8ae8a')
SKIN_DARK = srgb('#8a6248')
LEATHER = srgb('#5e3d25')
STITCH = srgb('#a88a5c')
ORANGE = srgb('#e8842f')
STRAW = srgb('#8c7a54')
IRON = srgb('#2b2b30')
LACQUER = srgb('#131318')
ITO = srgb('#1a2132')
SAME = srgb('#cfc6a6')
CORD = srgb('#6e2a22')


def lerp(a, b, t):
    return a + (b - a) * t


def shade(color, amount):
    return color[None, None, :] * amount[..., None]


def cloth(U, V, base, seed=0, folds=1.0, period=8):
    """Tecido: trama fina, manchas largas e vincos pintados (Perlin fBm, sem emenda em u)."""
    grain = perlin2(U * 96, V * 96, (96, None), seed)
    drape = fbm2(U * period / 2, V * 2.2, 3, (period // 2, None), seed + 3)   # dobras verticais largas
    blot = fbm2(U * period, V * 9, 3, (period, None), seed + 5)               # desgaste
    amount = 0.96 + 0.26 * drape * folds + 0.06 * blot + 0.035 * grain
    return shade(base, amount)


def wrinkles(U, y, y0, width, freq=260.0, seed=0, strength=0.22):
    """Vincos horizontais pintados numa articulação (cotovelo, joelho, cintura). Devolve um fator."""
    wobble = 2.5 * perlin2(U * 5, y * 30, (5, None), seed)
    lines = (0.5 + 0.5 * np.sin((y - y0) * freq + wobble)) ** 3
    return 1 - strength * lines * band(y, y0, width, width)


def wraps(U, along, turns_per_m=38.0, seed=0):
    """Faixas enroladas: cada volta fica mais clara numa borda e tem uma linha escura na outra."""
    f = np.mod(along * turns_per_m + U, 1.0)
    grain = perlin2(U * 48, along * 200, (48, None), seed)
    amount = 0.74 + 0.40 * f + 0.07 * grain - 0.45 * (1 - smoothstep(0.0, 0.12, f))
    return shade(WRAP, amount)


def wrapped_distance(U, u_line):
    return np.abs(np.mod(U - u_line + 0.5, 1.0) - 0.5)


# ---------- anéis de cada parte ----------
def skirt(amount):
    """A barra do gi acompanha um pouco as coxas, para não ser atravessada ao andar."""
    def weights(p):
        side = max(0.0, min(1.0, (abs(p.x) - 0.02) / 0.08)) * amount
        return {'hips': 1 - side, ('thigh_L' if p.x > 0 else 'thigh_R'): side}
    return weights


TORSO = [
    ring((0, 0.765, 0.004), 0.156, 0.110, skirt(0.6), rz_back=0.116),
    ring((0, 0.840, 0.004), 0.154, 0.108, skirt(0.35), rz_back=0.116),
    ring((0, 0.920, 0.002), 0.146, 0.102, {'hips': 1}, rz_back=0.110),
    ring((0, 0.970, 0.000), 0.122, 0.090, {'hips': 0.5, 'spine': 0.5}, rz_back=0.088),
    ring((0, 1.030, 0.000), 0.112, 0.086, {'spine': 1}, rz_back=0.082),
    ring((0, 1.120, 0.004), 0.126, 0.104, {'spine': 0.4, 'chest': 0.6}, rz_back=0.090),
    ring((0, 1.220, 0.008), 0.140, 0.120, {'chest': 1}, rz_back=0.096),
    ring((0, 1.300, 0.004), 0.150, 0.100, {'chest': 1}, rz_back=0.096),
    ring((0, 1.345, 0.000), 0.112, 0.078, {'chest': 1}, rz_back=0.082),
    ring((0, 1.375, 0.000), 0.056, 0.056, {'chest': 0.5, 'neck': 0.5}, rz_back=0.058),
]

BELT = [
    ring((0, 0.938, 0.001), 0.144, 0.103, {'hips': 1}, rz_back=0.109),
    ring((0, 0.975, 0.000), 0.128, 0.096, {'hips': 0.5, 'spine': 0.5}, rz_back=0.094),
    ring((0, 1.012, 0.000), 0.120, 0.092, {'spine': 1}, rz_back=0.088),
]

LX = 0.085  # centro da perna esquerda
LEG = [
    ring((LX, 0.900, 0), 0.076, 0.090, {'thigh_L': 1}),
    ring((LX, 0.800, 0), 0.078, 0.092, {'thigh_L': 1}),
    ring((LX, 0.660, 0.002), 0.072, 0.082, {'thigh_L': 1}),
    ring((LX, 0.530, 0.004), 0.062, 0.070, {'thigh_L': 0.75, 'shin_L': 0.25}),
    ring((LX, 0.460, 0.006), 0.057, 0.068, {'thigh_L': 0.5, 'shin_L': 0.5}, rz_back=0.062),
    ring((LX, 0.400, 0.004), 0.060, 0.064, {'thigh_L': 0.2, 'shin_L': 0.8}),
    ring((LX, 0.360, 0.002), 0.064, 0.068, {'shin_L': 1}),
    ring((LX, 0.332, 0.000), 0.052, 0.054, {'shin_L': 1}, rz_back=0.058),
    ring((LX, 0.230, -0.004), 0.050, 0.048, {'shin_L': 1}, rz_back=0.062),
    ring((LX, 0.120, 0.000), 0.037, 0.039, {'shin_L': 1}),
    ring((LX, 0.070, 0.002), 0.035, 0.041, {'shin_L': 0.5, 'foot_L': 0.5}),
]

UP = (0, 1, 0)
FOOT = [
    ring((LX, 0.034, -0.058), 0.026, 0.030, {'foot_L': 1}, f_axis=UP),
    ring((LX, 0.046, -0.020), 0.038, 0.046, {'foot_L': 1}, f_axis=UP),
    ring((LX, 0.037, 0.050), 0.044, 0.037, {'foot_L': 1}, f_axis=UP),
    ring((LX, 0.027, 0.120), 0.047, 0.027, {'foot_L': 1}, f_axis=UP),
    ring((LX, 0.018, 0.172), 0.036, 0.018, {'foot_L': 1}, f_axis=UP),
]

AX = 0.158  # centro do braço esquerdo
ARM = [
    ring((AX - 0.014, 1.362, 0), 0.028, 0.032, {'chest': 0.5, 'upperArm_L': 0.5}),
    ring((AX, 1.328, 0), 0.048, 0.054, {'chest': 0.2, 'upperArm_L': 0.8}),
    ring((AX, 1.260, 0), 0.046, 0.052, {'upperArm_L': 1}),
    ring((AX, 1.160, 0), 0.041, 0.046, {'upperArm_L': 1}),
    ring((AX, 1.085, 0), 0.039, 0.042, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
    ring((AX, 1.060, 0), 0.038, 0.041, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
    ring((AX, 1.030, 0), 0.039, 0.042, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
    ring((AX, 0.980, 0), 0.039, 0.041, {'forearm_L': 1}),
    ring((AX, 0.966, 0), 0.033, 0.035, {'forearm_L': 1}),
    ring((AX, 0.880, 0), 0.028, 0.030, {'forearm_L': 1}),
    ring((AX, 0.830, 0), 0.024, 0.027, {'forearm_L': 0.5, 'hand_L': 0.5}),
]

HAND = [
    ring((AX, 0.830, 0.000), 0.022, 0.028, {'hand_L': 1}),
    ring((AX, 0.790, 0.004), 0.020, 0.040, {'hand_L': 1}),
    ring((AX, 0.750, 0.008), 0.019, 0.043, {'hand_L': 1}),
    ring((AX, 0.700, 0.012), 0.015, 0.038, {'hand_L': 1}),
    ring((AX, 0.665, 0.016), 0.010, 0.026, {'hand_L': 1}),
]
THUMB = [
    ring((AX - 0.004, 0.795, 0.036), 0.013, 0.013, {'hand_L': 1}),
    ring((AX - 0.008, 0.762, 0.056), 0.012, 0.012, {'hand_L': 1}),
    ring((AX - 0.010, 0.732, 0.062), 0.007, 0.007, {'hand_L': 1}),
]


def nose(a):
    return 1 + 0.10 * math.exp(-(a / 0.32) ** 2)


HZ = 0.010  # a cabeça fica um pouco à frente do pescoço
HEAD = [
    ring((0, 1.360, 0.000), 0.052, 0.055, {'neck': 1}),
    ring((0, 1.400, HZ * 0.5), 0.060, 0.066, {'neck': 0.5, 'headLook': 0.5}, rz_back=0.064),
    ring((0, 1.425, HZ), 0.066, 0.084, {'headLook': 1}, rz_back=0.078),
    ring((0, 1.455, HZ), 0.072, 0.090, {'headLook': 1}, rz_back=0.090, mod=nose),
    ring((0, 1.490, HZ), 0.076, 0.090, {'headLook': 1}, rz_back=0.098),
    ring((0, 1.525, HZ), 0.078, 0.094, {'headLook': 1}, rz_back=0.100),
    ring((0, 1.560, HZ), 0.072, 0.086, {'headLook': 1}, rz_back=0.092),
    ring((0, 1.590, HZ), 0.050, 0.058, {'headLook': 1}, rz_back=0.064),
    ring((0, 1.605, HZ), 0.022, 0.026, {'headLook': 1}),
]

COLLAR = [
    ring((0, 1.340, 0.000), 0.088, 0.086, {'chest': 1}),
    ring((0, 1.362, 0.002), 0.106, 0.108, {'chest': 1}, rz_back=0.104),
    ring((0, 1.390, 0.004), 0.108, 0.110, {'chest': 0.7, 'neck': 0.3}, rz_back=0.104),
    ring((0, 1.412, 0.004), 0.084, 0.090, {'chest': 0.5, 'neck': 0.5}, rz_back=0.080),
]
KNOT = [
    ring((0, 1.398, -0.106), 0.030, 0.022, {'chest': 1}),
    ring((0, 1.352, -0.118), 0.034, 0.024, {'chest': 1}),
]

PAULDRON = [
    ring((AX - 0.006, 1.388, 0), 0.020, 0.024, {'chest': 0.5, 'upperArm_L': 0.5}),
    ring((AX + 0.002, 1.366, 0), 0.054, 0.060, {'chest': 0.4, 'upperArm_L': 0.6}),
    ring((AX + 0.008, 1.320, 0), 0.062, 0.068, {'upperArm_L': 1}),
    ring((AX + 0.012, 1.262, 0), 0.066, 0.072, {'upperArm_L': 1}),
    ring((AX + 0.014, 1.250, 0), 0.058, 0.064, {'upperArm_L': 1}),
]

POUCH_U = (0.80, 0, -0.60)
POUCH_F = (0.60, 0, 0.80)
POUCH = [
    ring((0.108, 1.000, 0.078), 0.046, 0.026, {'hips': 1}, u_axis=POUCH_U, f_axis=POUCH_F, power=0.6),
    ring((0.112, 0.960, 0.082), 0.050, 0.032, {'hips': 1}, u_axis=POUCH_U, f_axis=POUCH_F, power=0.6),
    ring((0.114, 0.918, 0.082), 0.046, 0.028, {'hips': 1}, u_axis=POUCH_U, f_axis=POUCH_F, power=0.6),
]


def katana_rings():
    """Katana curta na diagonal das costas: cabo sobre o ombro direito, ponta junto ao quadril esquerdo."""
    pommel = Vector((-0.225, 1.565, -0.128))
    tip = Vector((0.185, 0.930, -0.140))
    d = (tip - pommel).normalized()
    back = Vector((0, 0, -1))
    side = d.cross(back).normalized()
    w = {'chest': 1}

    def at(dist, rx, rz):
        return ring(pommel + d * dist, rx, rz, w, u_axis=side, f_axis=back)

    return [
        at(0.000, 0.015, 0.011),   # pomo
        at(0.012, 0.019, 0.014),
        at(0.200, 0.018, 0.013),   # fim do cabo
        at(0.203, 0.040, 0.032),   # guarda
        at(0.213, 0.040, 0.032),
        at(0.216, 0.024, 0.015),   # boca da bainha
        at(0.680, 0.021, 0.013),
        at(0.750, 0.014, 0.009),   # ponta
    ]


KATANA = katana_rings()


def y_of(rings, axis=1):
    """Devolve função v -> coordenada (y por padrão) ao longo do loft."""
    vs = ring_vs(rings)
    cs = [r['c'][axis] for r in rings]
    if cs[0] > cs[-1]:
        return lambda V: np.interp(V, vs, cs)
    return lambda V: np.interp(V, vs, cs)


# ---------- pintura ----------
def paint_torso(U, V):
    y = np.interp(V, ring_vs(TORSO), [r['c'].y for r in TORSO])
    col = cloth(U, V, INDIGO, seed=1)

    # Sombra pintada: debaixo dos braços, sob o busto e na cintura
    underarm = np.maximum(band(U, 0.25, 0.06, 0.05), band(U, 0.75, 0.06, 0.05))
    underarm = underarm * smoothstep(1.04, 1.18, y) * (1 - smoothstep(1.30, 1.36, y))
    col = col * (1 - 0.30 * underarm[..., None])
    col = col * (1 - 0.12 * (band(y, 1.15, 0.03, 0.03) * band(U, 0.5, 0.16, 0.08))[..., None])
    col = col * wrinkles(U, y, 1.045, 0.03, 240, seed=3)[..., None]
    col = col * wrinkles(U, y, 0.90, 0.03, 200, seed=4, strength=0.15)[..., None]

    # Gola cruzada do gi: o lado esquerdo dela passa por cima
    lap1 = lerp(0.455, 0.585, (y - 1.0) / 0.37)
    lap2 = lerp(0.53, 0.415, (y - 1.08) / 0.29)
    upper = smoothstep(0.995, 1.005, y) * (1 - smoothstep(1.372, 1.378, y))
    opening = (U > lap2) & (U < lap1) & (y > 1.143) & (y < 1.376)
    under = shade(UNDER, 0.9 + 0.25 * perlin2(U * 90, V * 90, (90, None), 5))
    col = np.where(opening[..., None], under, col)
    trim = cloth(U, V, TRIM, seed=2, folds=0.4)
    col = mix(col, trim, band(U, lap2, 0.014) * upper * (y > 1.143) * (U < lap1 + 0.01))
    col = mix(col, trim, band(U, lap1, 0.016) * upper)
    col = mix(col, shade(INDIGO_DARK, np.ones_like(U) * 0.7), band(U, lap1 - 0.019, 0.003, 0.002) * upper)

    # Abaixo da faixa: a borda da aba da frente e a barra
    lower = 1 - smoothstep(0.93, 0.95, y)
    edge = lerp(0.47, 0.455, (y - 0.76) / 0.24)
    col = mix(col, trim, band(U, edge, 0.010) * lower)
    col = mix(col, shade(INDIGO_DARK, np.ones_like(U) * 0.7), band(U, edge - 0.013, 0.003, 0.002) * lower)
    col = mix(col, trim, 1 - smoothstep(0.770, 0.776, y))
    col = col * (1 - 0.25 * band(y, 0.781, 0.003, 0.002)[..., None])

    # Correia da katana: do ombro direito ao quadril esquerdo, pela frente e pelas costas
    t = (y - 0.99) / (1.36 - 0.99)
    strap_mask = smoothstep(0.985, 0.995, y) * (1 - smoothstep(1.368, 1.376, y))
    for u_line in (lerp(0.70, 0.34, t), lerp(0.70, 1.16, t)):
        dist = wrapped_distance(U, u_line)
        leather = shade(LEATHER, 0.85 + 0.2 * fbm2(U * 16, V * 16, 3, (16, None), 9))
        m = (1 - smoothstep(0.015, 0.019, dist)) * strap_mask
        col = mix(col, leather, m)
        col = col * (1 - 0.35 * ((1 - smoothstep(0.019, 0.024, dist)) * strap_mask - m)[..., None])
    return col


def paint_leather(U, V):
    amount = 0.85 + 0.22 * fbm2(U * 8, V * 6, 4, (8, None), 21)
    col = shade(LEATHER, amount)
    edge = np.minimum(V, 1 - V)
    col = col * (0.72 + 0.28 * smoothstep(0.0, 0.10, edge))[..., None]
    dashes = (np.mod(U * 28, 1.0) < 0.55).astype(float)
    stitches = (band(V, 0.16, 0.022, 0.01) + band(V, 0.84, 0.022, 0.01)) * dashes
    return mix(col, STITCH, stitches * 0.8)


def paint_leg(U, V):
    y = np.interp(V, ring_vs(LEG), [r['c'].y for r in LEG])
    pants = cloth(U, V, INDIGO, seed=11)
    pants = pants * (1 - 0.30 * band(y, 0.345, 0.022, 0.03))[..., None]   # sombra onde a calça dobra
    pants = pants * wrinkles(U, y, 0.47, 0.045, 230, seed=13)[..., None]
    pants = pants * wrinkles(U, y, 0.80, 0.04, 180, seed=14, strength=0.14)[..., None]
    col = mix(pants, wraps(U, y, 36.0, seed=12), 1 - smoothstep(0.330, 0.336, y))
    col = mix(col, shade(WRAP, np.ones_like(U) * 1.35), band(y, 0.326, 0.006, 0.002))  # amarra no topo
    return col


def paint_arm(U, V):
    y = np.interp(V, ring_vs(ARM), [r['c'].y for r in ARM])
    sleeve = cloth(U, V, INDIGO, seed=31)
    sleeve = sleeve * (1 - 0.28 * band(y, 0.985, 0.014, 0.02))[..., None]
    sleeve = sleeve * wrinkles(U, y, 1.065, 0.04, 260, seed=33)[..., None]
    sleeve = sleeve * wrinkles(U, y, 1.28, 0.03, 220, seed=34, strength=0.14)[..., None]
    col = mix(sleeve, wraps(U, y, 44.0, seed=32), 1 - smoothstep(0.970, 0.975, y))
    return col


def paint_hand(U, V):
    glove = shade(WRAP, 0.9 + 0.2 * fbm2(U * 8, V * 8, 3, (8, None), 41))
    skin = shade(SKIN, 0.95 + 0.08 * fbm2(U * 6, V * 6, 3, (6, None), 42))
    fingers = np.zeros_like(U)
    for u_line in (0.125, 0.25, 0.375, 0.625, 0.75, 0.875):
        fingers = np.maximum(fingers, band(U, u_line, 0.010, 0.008))
    skin = mix(skin, SKIN_DARK, fingers * smoothstep(0.58, 0.66, V) * 0.8)
    col = mix(glove, skin, smoothstep(0.50, 0.53, V))
    return col * (1 - 0.3 * band(V, 0.515, 0.012, 0.01))[..., None]


def paint_foot(U, V):
    top = np.abs(U - 0.5)   # 0 = peito do pé, 0,5 = sola
    tabi = cloth(U, V, INDIGO_DARK, seed=51, folds=0.5)
    sole = shade(STRAW, 0.8 + 0.2 * np.sin(V * 120) * 0.5 + 0.1 * perlin2(U * 30, V * 30, (30, None), 52))
    col = mix(tabi, sole, smoothstep(0.34, 0.37, top))
    rope = shade(STRAW, 0.85 + 0.25 * np.sin((U + V) * 160))
    upper = 1 - smoothstep(0.36, 0.38, top)
    thong = band(U, 0.5 - 0.05 * (V - 0.45), 0.020, 0.008) * smoothstep(0.44, 0.47, V) * (1 - smoothstep(0.86, 0.9, V))
    straps = np.maximum(band(V, 0.45, 0.030, 0.008), band(V, 0.14, 0.028, 0.008))
    col = mix(col, rope, np.maximum(straps, thong) * upper)
    col = col * (1 - 0.5 * band(U, 0.455, 0.008, 0.004) * smoothstep(0.86, 0.9, V))[..., None]  # dedo separado
    return col


def paint_head(U, V):
    y = np.interp(V, ring_vs(HEAD), [r['c'].y for r in HEAD])
    col = cloth(U, V, INDIGO, seed=61, folds=0.8)
    du = np.abs(U - 0.5)

    # Máscara: tecido um pouco mais claro, com vincos na horizontal e o volume do nariz
    mask_area = (1 - smoothstep(0.17, 0.21, du)) * (1 - smoothstep(1.462, 1.470, y)) * smoothstep(1.39, 1.41, y)
    mask_cloth = cloth(U, V, INDIGO * 1.18, seed=62, folds=0.6)
    mask_cloth = mask_cloth * (1 - 0.10 * np.sin(y * 900) * (1 - smoothstep(0.02, 0.12, du)))[..., None]
    nose_light = np.exp(-((du / 0.022) ** 2) - (((y - 1.452) / 0.016) ** 2))
    mask_cloth = mask_cloth * (1 + 0.28 * nose_light)[..., None]
    mask_cloth = mask_cloth * (1 - 0.18 * band(du, 0.045, 0.012, 0.02) * band(y, 1.445, 0.014, 0.01))[..., None]
    col = mix(col, mask_cloth, mask_area)

    # Abertura dos olhos (superelipse) com a pele sombreada pelo capuz
    sup = ((du / 0.132) ** 4 + (np.abs(y - 1.4925) / 0.0275) ** 4) ** 0.25
    window = 1 - smoothstep(0.94, 1.0, sup)
    skin = shade(SKIN, 0.97 + 0.05 * fbm2(U * 12, V * 12, 3, (12, None), 63))
    skin = skin * (1 - 0.30 * smoothstep(0.55, 1.0, sup))[..., None]
    skin = skin * (1 - 0.22 * smoothstep(1.500, 1.520, y))[..., None]
    skin = skin * (1 - 0.10 * band(U, 0.5, 0.010, 0.012) * (1 - smoothstep(1.478, 1.49, y)))[..., None]

    for s in (-1, 1):
        cu = 0.5 + s * 0.062
        eu = (U - cu) / 0.0250
        ey = (y - 1.4885) / 0.0062
        # canto de fora um pouco mais alto (olho amendoado)
        ey = ey - 0.25 * eu * s
        e = eu ** 2 + ey ** 2
        white = shade(srgb('#d6cec2'), 1 - 0.35 * np.clip(e, 0, 1))
        skin = mix(skin, white, 1 - smoothstep(0.85, 1.0, e))
        iris = ((U - cu) / 0.0108) ** 2 + ((y - 1.4888) / 0.0056) ** 2
        skin = mix(skin, srgb('#3a2416'), (1 - smoothstep(0.75, 1.0, iris)) * (e < 1.0))
        skin = mix(skin, srgb('#0c0806'), (1 - smoothstep(0.15, 0.3, iris)) * (e < 1.0))
        glint = ((U - cu + 0.004) / 0.003) ** 2 + ((y - 1.4915) / 0.0016) ** 2
        skin = mix(skin, srgb('#ffffff'), (1 - smoothstep(0.6, 1.0, glint)) * 0.85)
        lid = (1 - smoothstep(1.0, 1.7, e)) * smoothstep(0.7, 1.0, e) * (ey > -0.15)
        skin = mix(skin, srgb('#1c1210'), lid)
        brow_y = 1.5050 + 0.035 * (du - 0.03)
        brow = band(y, brow_y, 0.0020, 0.0010) * smoothstep(0.022, 0.03, du) * (1 - smoothstep(0.095, 0.108, du))
        skin = mix(skin, srgb('#22160f'), brow * (np.sign(U - 0.5) == s))

    col = mix(col, skin, window)
    rim = smoothstep(1.0, 1.05, sup) * (1 - smoothstep(1.16, 1.24, sup))
    col = mix(col, cloth(U, V, TRIM, seed=64, folds=0.3), rim)
    col = col * (1 - 0.45 * smoothstep(0.93, 1.0, sup) * (1 - smoothstep(1.0, 1.04, sup)))[..., None]
    return col


def paint_scarf(U, V):
    drape = fbm2(U * 3, V * 2.5, 3, (3, None), 71)
    folds = np.sin(V * 9 + 3.0 * perlin2(U * 4, V * 2, (4, None), 72)) * 0.5 + 0.5   # dobras largas, ao comprido
    amount = 0.88 + 0.16 * drape + 0.14 * folds + 0.03 * perlin2(U * 80, V * 40, (80, None), 73)
    return shade(ORANGE, amount)


def paint_katana(U, V):
    vs = ring_vs(KATANA)
    handle_end, guard_end = vs[2], vs[5]
    length = V * 0.75  # metros ao longo da arma
    grain = perlin2(U * 24, V * 120, (24, None), 81)

    a = np.mod(U * 2 + length * 26, 1.0)
    b = np.mod(U * 2 - length * 26, 1.0)
    diamonds = (np.abs(a - 0.5) < 0.17) & (np.abs(b - 0.5) < 0.17)
    handle = np.where(diamonds[..., None], shade(SAME, 0.9 + 0.1 * grain), shade(ITO, 0.9 + 0.3 * np.abs(a - 0.5)))
    handle = mix(handle, shade(IRON, 1 + 0.2 * grain), 1 - smoothstep(vs[1] - 0.004, vs[1], V))

    scabbard = shade(LACQUER, 1 + 0.15 * grain)
    scabbard = scabbard + 0.20 * band(U, 0.62, 0.03, 0.05)[..., None]           # brilho pintado da laca
    cord_v = guard_end + 0.045
    scabbard = mix(scabbard, shade(CORD, 0.8 + 0.4 * np.mod(U * 10 + V * 60, 1.0)), band(V, cord_v, 0.018, 0.003))
    scabbard = mix(scabbard, shade(IRON, 1.3 + 0.2 * grain), smoothstep(vs[6] - 0.01, vs[6], V))

    col = np.where((V < handle_end)[..., None], handle, scabbard)
    guard = shade(IRON, 1.1 + 0.3 * grain)
    return np.where(((V >= handle_end) & (V <= guard_end))[..., None], guard, col)


def paint_texture(path):
    canvas = Canvas(TEX, fill='#232b3f')
    canvas.paint(RECT['torso'], paint_torso)
    canvas.paint(RECT['head'], paint_head)
    canvas.paint(RECT['leg'], paint_leg)
    canvas.paint(RECT['arm'], paint_arm)
    canvas.paint(RECT['hand'], paint_hand)
    canvas.paint(RECT['foot'], paint_foot)
    canvas.paint(RECT['scarf'], paint_scarf)
    canvas.paint(RECT['leather'], paint_leather)
    canvas.paint(RECT['katana'], paint_katana)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image('nagi', path)


# ---------- malha ----------
def build_mesh():
    body = MeshBuilder()
    body.loft(TORSO, RECT['torso'], segments=16)
    body.loft(BELT, RECT['leather'], segments=16)
    body.loft(HEAD, RECT['head'], segments=16, cap_end=True)
    body.loft(COLLAR, RECT['scarf'], segments=12)
    body.loft(KNOT, RECT['scarf'], segments=6, cap_start=True, cap_end=True)
    body.loft(POUCH, RECT['leather'], segments=4, cap_start=True, cap_end=True, phase=math.pi / 4)
    body.loft(KATANA, RECT['katana'], segments=6, cap_start=True, cap_end=True)

    pauldron = MeshBuilder()
    pauldron.loft(PAULDRON, RECT['leather'], segments=10, cap_start=True)
    body.merge(pauldron)  # só no ombro esquerdo

    limbs = MeshBuilder()
    limbs.loft(LEG, RECT['leg'], segments=10)
    limbs.loft(FOOT, RECT['foot'], segments=8, cap_start=True, cap_end=True)
    limbs.loft(ARM, RECT['arm'], segments=10, cap_start=True)
    limbs.loft(HAND, RECT['hand'], segments=8, cap_end=True)
    limbs.loft(THUMB, RECT['hand'], segments=5, cap_end=True)
    body.both_sides(limbs)
    return body


def main():
    export.reset_scene()
    image = paint_texture(os.path.join(ROOT, 'assets-src', 'textures', 'nagi.png'))
    material = preview.make_material('nagi', image)

    builder = build_mesh()
    mesh_obj = builder.to_object('nagi', material)
    arm_obj = rig.build_armature('nagi-rig', BONES)
    rig.bind(mesh_obj, arm_obj)
    preview.setup_scene(height=1.7)

    export.write_json(
        os.path.join(ROOT, 'frontend', 'src', 'data', 'nagi-skeleton.json'),
        {'generatedBy': 'tools/blender/build-nagi.py', 'bones': rig.local_positions(BONES)},
    )
    export.save_blend(os.path.join(ROOT, 'assets-src', 'nagi.blend'))
    size = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', 'nagi.glb'), [arm_obj, mesh_obj])

    # Prévia em pose "A" (braços abertos), para conferir também a deformação dos ombros
    for side, sign in (('L', 1), ('R', -1)):
        bone = arm_obj.pose.bones[f'upperArm_{side}']
        bone.rotation_mode = 'XYZ'
        bone.rotation_euler = (0, 0, math.radians(38) * sign)
    preview.render_views(os.path.join(ROOT, 'docs', 'previews', 'nagi.png'), arm_obj)
    preview.render_views(
        os.path.join(ROOT, 'docs', 'previews', 'nagi-closeup.png'), arm_obj,
        angles=(-35, 0, 90, 180), center=1.36, height=0.62, res=(480, 480),
    )

    print(f'NAGI_OK triangulos={builder.triangles} vertices={len(builder.verts)} glb={size / 1024:.0f} KB textura={TEX}px')


main()
