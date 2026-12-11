"""
Mogu, o kappa companheiro. 1 m de altura, cabeça grande (um terço do corpo), olhos grandes, bico
curto de tartaruga, casco nas costas, mãos e pés com membrana e o prato d'água no alto da cabeça,
com mechas de cabelo em volta. Jovem e simpático.

Anatomia de anfíbio e tartaruga modelada: olhos em volume, bico com mandíbula, escudos do casco,
plastrão em placas, dedos com membrana. Cada peça é uma superfície paramétrica (lib/surface.py):
o relevo grande entra na malha; o fino vai para o normal map.

O prato é a barra de energia dele: a água é um disco preso ao osso `dish`, que o jogo sobe, desce
e esconde conforme o prato enche ou seca.

Rodar:  npm run assets:build -- mogu   (ou: blender -b -P tools/blender/build-mogu.py)
Gera:   assets-src/mogu.blend · assets-src/textures/mogu.png e mogu-normal.png ·
        frontend/public/assets/models/mogu.glb · frontend/src/data/mogu-skeleton.json · docs/previews/mogu*.png
Só a forma, em cinza:  blender -b -P tools/blender/build-mogu.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dele), y = cima, z = frente dele. Metros.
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

from lib import bake, character, detailed, export, preview, rig  # noqa: E402
from lib.mesh import in_rect, ring  # noqa: E402
from lib.surface import Surface, tube  # noqa: E402
from lib.textures import band, fbm2, fold_field, mix, perlin2, smoothstep, srgb  # noqa: E402

TEX = 1024
AO_TEX = 512    # a oclusão é suave: metade da resolução basta

AX = 0.165  # centro do braço esquerdo
LX = 0.08   # centro da perna esquerda
DISH_Y = 0.955

BONES = character.mirror_bones([
    ('hips', None, (0, 0.34, 0)),
    ('spine', 'hips', (0, 0.40, 0)),
    ('chest', 'spine', (0, 0.48, 0)),
    ('neck', 'chest', (0, 0.60, 0)),
    ('head', 'neck', (0, 0.64, 0)),
    ('dish', 'head', (0, DISH_Y, 0)),  # a água do prato: o jogo move este osso
    ('upperArm_L', 'chest', (AX - 0.01, 0.565, 0)),
    ('forearm_L', 'upperArm_L', (AX, 0.44, 0)),
    ('hand_L', 'forearm_L', (AX, 0.32, 0)),
    ('thigh_L', 'hips', (LX, 0.33, 0)),
    ('shin_L', 'thigh_L', (LX, 0.19, 0)),
    ('foot_L', 'shin_L', (LX, 0.05, 0)),
])


# ---------- atlas, em dezesseis avos do lado ----------
def cell(x0, y0, x1, y1):
    return (x0 / 16, y0 / 16, x1 / 16, y1 / 16)


RECT = {
    'torso': cell(0, 8, 8, 16),
    'head': cell(8, 8, 16, 16),
    'shell': cell(0, 0, 6, 8),
    'arm': cell(6, 0, 8, 8),
    'leg': cell(8, 0, 10, 8),
    'hand': cell(10, 4, 12, 8),
    'foot': cell(10, 0, 12, 4),
    'digit': cell(12, 4, 13, 8),
    'web': cell(13, 4, 14, 8),
    'beak': cell(12, 0, 14, 4),
    'dish': cell(14, 4, 16, 8),
    'water': cell(14, 2, 16, 4),
    'hair': cell(14, 0, 16, 2),
}


# ---------- utilidades de relevo ----------
def gauss(x, sigma):
    return np.exp(-(x / sigma) ** 2)


def around(U, u0):
    """Distância em u até u0, dando a volta pela costura."""
    return np.mod(U - u0 + 0.5, 1.0) - 0.5


def skin_micro(seed, girth=0.3, axis=1, amount=1.0):
    """Pele de anfíbio: verrugas baixas e rugas miúdas. `girth` = volta da peça, em metros."""
    cycles = max(3, round(girth / 0.035))

    def fn(U, V, P):
        along = P[..., axis]
        warts = smoothstep(0.42, 0.68, fbm2(U * cycles, along * 30, 2, (cycles, None), seed)) * 0.0006
        fine = fold_field(U, along, cycles, 36, seed + 3) * 0.0004
        return amount * (warts + fine)
    return fn


# ---------- tronco ----------
TORSO = [
    ring((0, 0.255, 0.000), 0.105, 0.090, {'hips': 1}),
    ring((0, 0.320, 0.004), 0.160, 0.135, {'hips': 1}, rz_back=0.120),
    ring((0, 0.390, 0.008), 0.172, 0.158, {'hips': 0.5, 'spine': 0.5}, rz_back=0.125),
    ring((0, 0.460, 0.006), 0.164, 0.148, {'spine': 0.5, 'chest': 0.5}, rz_back=0.120),
    ring((0, 0.530, 0.002), 0.146, 0.120, {'chest': 1}, rz_back=0.110),
    ring((0, 0.585, 0.000), 0.112, 0.090, {'chest': 1}, rz_back=0.090),
    ring((0, 0.622, 0.000), 0.066, 0.064, {'chest': 0.5, 'neck': 0.5}),
]
PLATE_SEAMS = (0.33, 0.40, 0.47, 0.53)   # costuras entre as placas do plastrão


def plastron(U, y):
    """1 dentro do plastrão (a barriga em placas), 0 na pele."""
    du = np.abs(U - 0.5)
    half = 0.150 - 0.030 * smoothstep(0.50, 0.59, y) - 0.030 * (1 - smoothstep(0.27, 0.33, y))
    return (1 - smoothstep(half - 0.006, half + 0.006, du)) * smoothstep(0.268, 0.282, y) * (1 - smoothstep(0.572, 0.588, y))


def torso_disp(U, V, P):
    y = P[..., 1]
    side = np.maximum(gauss(around(U, 0.25), 0.07), gauss(around(U, 0.75), 0.07))
    h = 0.0035 * fold_field(U, y, 3, 34, 1) * side * gauss(y - 0.55, 0.05)                  # pele franzida na axila
    h = h + 0.0040 * fold_field(U, y, 4, 30, 2) * (1 - smoothstep(0.27, 0.33, y))           # e na virilha
    return h


def torso_micro(U, V, P):
    y = P[..., 1]
    plate = plastron(U, y)
    seams = np.maximum(band(U, 0.5, 0.004, 0.003), np.maximum.reduce([band(y, yy, 0.0035, 0.003) for yy in PLATE_SEAMS]))
    h = plate * (0.0035 - 0.0030 * seams + 0.0004 * perlin2(U * 40, y * 60, (40, None), 3))
    return h + (1 - plate) * skin_micro(4, 1.0)(U, V, P)


# ---------- cabeça ----------
HZ = 0.012  # a cabeça fica um pouco à frente do pescoço
HEAD = [
    ring((0, 0.605, 0.000), 0.062, 0.060, {'neck': 1}),
    ring((0, 0.640, HZ * 0.5), 0.118, 0.110, {'neck': 0.4, 'head': 0.6}),
    ring((0, 0.690, HZ), 0.170, 0.160, {'head': 1}),
    ring((0, 0.750, HZ), 0.192, 0.180, {'head': 1}),
    ring((0, 0.815, HZ), 0.194, 0.182, {'head': 1}),
    ring((0, 0.875, HZ), 0.174, 0.166, {'head': 1}),
    ring((0, 0.920, HZ), 0.142, 0.138, {'head': 1}),
    ring((0, 0.946, HZ), 0.112, 0.110, {'head': 1}),
]
EYE_U, EYE_Y = 0.098, 0.800      # centro de cada olho (u a partir da frente, altura)
EYE_RU, EYE_RY = 0.040, 0.047    # meio eixo do olho em u e em altura


def eye_coords(U, y, s):
    """Coordenadas do olho do lado s: (eu, ey) valem ±1 na borda; e = distância ao centro, ao quadrado."""
    eu = (U - 0.5 - s * EYE_U) / EYE_RU
    ey = (y - EYE_Y) / EYE_RY
    return eu, ey, eu ** 2 + ey ** 2


def head_disp(U, V, P):
    y = P[..., 1]
    a = np.abs(U - 0.5)
    h = 0.009 * gauss(a, 0.11) * gauss(y - 0.672, 0.034)                                    # papo
    h = h + 0.007 * gauss(a - 0.165, 0.045) * gauss(y - 0.722, 0.034)                       # bochechas
    h = h + 0.003 * gauss(y - 0.868, 0.020) * (1 - smoothstep(0.17, 0.25, a))               # arcada sobre os olhos
    for s in (-1, 1):
        _, _, e = eye_coords(U, y, s)
        h = h + 0.015 * np.exp(-1.15 * e) - 0.0045 * gauss(np.sqrt(e) - 1.55, 0.35)         # globo saliente e a órbita em volta
    h = h + 0.0040 * fold_field(U, y, 6, 40, 11) * (1 - smoothstep(0.61, 0.665, y))         # pescoço franzido
    h = h + 0.0040 * fold_field(U, y, 12, 26, 12) * smoothstep(0.895, 0.93, y)              # pele em volta do prato
    return h


def head_micro(U, V, P):
    y = P[..., 1]
    h = skin_micro(13, 1.15)(U, V, P)
    for s in (-1, 1):
        eu, ey, e = eye_coords(U, y, s)
        inside = 1 - smoothstep(0.80, 0.96, e)
        globe = 0.0045 * np.sqrt(np.clip(1 - e / 0.96, 0, 1))                               # o globo, bojudo
        upper = smoothstep(-0.05, 0.10, ey - (0.66 - 0.34 * eu ** 2))                       # pálpebra de cima: um arco caído
        lower = smoothstep(-0.05, 0.10, -ey - (0.74 - 0.20 * eu ** 2))                      # e a de baixo, fina
        crease = band(e, 0.96, 0.10, 0.10)                                                  # o sulco em volta do olho
        h = h * (1 - inside) + inside * (globe + 0.0026 * upper + 0.0018 * lower) - 0.0014 * crease
    return h


def face_dense(t):
    """Mais colunas na frente do rosto do que na nuca."""
    return t - 0.45 * np.sin(2 * np.pi * (t - 0.5)) / (2 * np.pi)


HEAD_ROWS_Y = [0.605, 0.622, 0.640, 0.662, 0.686, 0.708, 0.728, 0.746, 0.762, 0.776, 0.788, 0.800, 0.812, 0.824, 0.838,
               0.853, 0.868, 0.884, 0.900, 0.916, 0.931, 0.946]

# ---------- bico ----------
UP = (0, 1, 0)
HEADW = {'head': 1}


def beak_ring(y, z, rx, top, bottom):
    return ring((0, y, z), rx, top, HEADW, rz_back=bottom, f_axis=UP)


BEAK = [
    beak_ring(0.744, 0.138, 0.100, 0.064, 0.060),
    beak_ring(0.742, 0.178, 0.090, 0.058, 0.050),
    beak_ring(0.739, 0.212, 0.070, 0.049, 0.038),
    beak_ring(0.734, 0.238, 0.046, 0.038, 0.024),
    beak_ring(0.726, 0.254, 0.022, 0.022, 0.012),
    beak_ring(0.716, 0.260, 0.006, 0.006, 0.004),
]
MOUTH_U = 0.236   # a linha da boca, em distância de u a partir do alto do bico


def mouth_line(U, V):
    """Distância (em u) até a linha da boca, que sobe nos cantos: um sorriso manso."""
    return np.abs(U - 0.5) - (MOUTH_U - 0.022 * (1 - smoothstep(0.0, 0.45, V)))


def beak_disp(U, V, P):
    d = mouth_line(U, V)
    return -0.0050 * smoothstep(0.0, 0.05, d) * (1 - smoothstep(0.75, 1.0, V))              # mandíbula recuada sob a maxila


def beak_micro(U, V, P):
    du = np.abs(U - 0.5)
    d = mouth_line(U, V)
    h = -0.0038 * band(d, 0.0, 0.008, 0.010)                                                # a linha da boca
    h = h - 0.0030 * gauss(du - 0.070, 0.016) * gauss(V - 0.30, 0.05)                       # narinas
    h = h + 0.00015 * np.sin(V * 40 + 3 * perlin2(U * 8, V * 6, (8, None), 21))              # estrias de crescimento
    return h + 0.0004 * perlin2(U * 30, V * 30, (30, None), 22)


# ---------- prato e cabelo ----------
DISH = [
    ring((0, 0.934, HZ), 0.117, 0.115, HEADW),
    ring((0, 0.956, HZ), 0.133, 0.131, HEADW),
    ring((0, 0.975, HZ), 0.137, 0.135, HEADW),
    ring((0, 0.985, HZ), 0.131, 0.129, HEADW),
    ring((0, 0.982, HZ), 0.117, 0.115, HEADW),
    ring((0, 0.968, HZ), 0.106, 0.104, HEADW),
    ring((0, 0.957, HZ), 0.086, 0.084, HEADW),
    ring((0, 0.953, HZ), 0.040, 0.039, HEADW),
]
WATER_Y = 0.972
WATER_R = 0.106


def dish_micro(U, V, P):
    return 0.0002 * np.sin(V * 60) * (1 - smoothstep(0.35, 0.45, V)) + 0.0005 * perlin2(U * 30, V * 40, (30, None), 31)


def head_radius(y):
    ys = [r['c'].y for r in HEAD]
    return float(np.interp(y, ys, [r['rx'] for r in HEAD])), float(np.interp(y, ys, [r['rz'] for r in HEAD]))


LOCKS = 17


def lock(i):
    """Uma mecha de cabelo: nasce sob a borda do prato e cai sobre a cabeça. Mais curta na frente."""
    ang = 2 * math.pi * (i + 0.5) / LOCKS
    front = 0.5 + 0.5 * math.cos(ang)
    length = 0.125 - 0.066 * front ** 2 + 0.030 * ((i * 37) % 5) / 4
    sway = 0.05 * (((i * 53) % 7) / 3 - 1)
    pts = []
    for k, t in enumerate((0.0, 0.38, 0.74, 1.0)):
        y = 0.952 - length * t
        rx, rz = head_radius(y)
        a = ang + sway * t
        out = 1.025 + 0.02 * (1 - t)
        pts.append((rx * out * math.sin(a), y, HZ + rz * out * math.cos(a)))
    return tube(pts, [0.022, 0.023, 0.015, 0.004], HEADW, flat=[0.006, 0.0055, 0.004, 0.002], ref=(math.sin(ang), 0, math.cos(ang)))


def hair_micro(U, V, P):
    return 0.00035 * np.sin(U * 2 * np.pi * 11 + 2 * np.sin(V * 5))


# ---------- casco ----------
SZ = -0.075  # o casco fica atrás da coluna
SHELL = [
    ring((0, 0.272, SZ), 0.022, 0.010, {'hips': 1}, rz_back=0.016),
    ring((0, 0.290, SZ), 0.085, 0.022, {'hips': 1}, rz_back=0.062),
    ring((0, 0.335, SZ), 0.165, 0.030, {'hips': 0.6, 'spine': 0.4}, rz_back=0.132),
    ring((0, 0.420, SZ), 0.206, 0.030, {'spine': 0.6, 'chest': 0.4}, rz_back=0.186),
    ring((0, 0.505, SZ), 0.201, 0.030, {'chest': 1}, rz_back=0.181),
    ring((0, 0.575, SZ), 0.152, 0.030, {'chest': 1}, rz_back=0.127),
    ring((0, 0.616, SZ), 0.075, 0.022, {'chest': 1}, rz_back=0.060),
    ring((0, 0.632, SZ), 0.020, 0.010, {'chest': 1}, rz_back=0.016),
]


def scutes(U, V):
    """
    Escudos da carapaça. Devolve (edge, back): `edge` vai de 0 no meio de cada escudo a 1 na costura;
    `back` é 1 nas costas (onde há escudos) e 0 na face de dentro.
    Uma fileira no meio das costas, uma de cada lado (desencontrada) e os pequenos da borda.
    """
    a = np.abs(around(U, 0.0))
    back = 1 - smoothstep(0.245, 0.262, a)
    Vw = 0.06 + 0.88 * np.clip(V, 0, 1)
    mid = np.modf(Vw * 5)[0]
    zig = 0.018 * (np.abs(2 * mid - 1) - 0.5)                                              # a costura em ziguezague: escudos de seis lados
    a1 = a + zig
    cu = np.where(a1 < 0.068, a1 / 0.068, np.where(a < 0.195, (a1 - 0.1315) / 0.0635, (a - 0.2275) / 0.0325))
    rows = np.where(a1 < 0.068, Vw * 5, np.where(a < 0.195, Vw * 5 + 0.5, Vw * 12))
    cv = 2 * (rows - np.floor(rows)) - 1
    return np.clip(np.maximum(np.abs(cu), np.abs(cv)), 0, 1), back


def shell_disp(U, V, P):
    a = np.abs(around(U, 0.0))
    ends = np.sin(np.pi * np.clip(V, 0, 1)) ** 0.5
    return (0.006 * gauss(a, 0.035) + 0.009 * gauss(a - 0.232, 0.028)) * ends               # quilha e a borda virada


def shell_micro(U, V, P):
    edge, back = scutes(U, V)
    h = 0.0036 * (1 - edge ** 2.5) - 0.0022 * smoothstep(0.86, 0.99, edge) + 0.00012 * np.sin(edge * 22)
    return back * h + 0.0005 * fbm2(U * 24, V * 24, 3, (24, None), 41)


# ---------- braços e mãos ----------
ARM = [
    ring((AX - 0.046, 0.596, 0), 0.008, 0.010, {'chest': 0.6, 'upperArm_L': 0.4}),
    ring((AX - 0.036, 0.592, 0), 0.022, 0.026, {'chest': 0.5, 'upperArm_L': 0.5}),
    ring((AX - 0.018, 0.580, 0), 0.040, 0.044, {'chest': 0.3, 'upperArm_L': 0.7}),
    ring((AX - 0.004, 0.556, 0), 0.047, 0.050, {'upperArm_L': 1}),
    ring((AX, 0.505, 0.002), 0.043, 0.048, {'upperArm_L': 1}),
    ring((AX, 0.462, 0), 0.038, 0.042, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
    ring((AX, 0.440, -0.002), 0.039, 0.042, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
    ring((AX, 0.418, 0), 0.040, 0.043, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
    ring((AX, 0.385, 0.002), 0.039, 0.042, {'forearm_L': 1}),
    ring((AX, 0.345, 0), 0.032, 0.035, {'forearm_L': 1}),
    ring((AX, 0.320, 0), 0.027, 0.031, {'forearm_L': 0.5, 'hand_L': 0.5}),
]


def arm_disp(U, V, P):
    y = P[..., 1]
    return 0.0012 * fold_field(U, y, 3, 45, 51, 0.5) * gauss(y - 0.440, 0.020) + 0.0010 * fold_field(U, y, 3, 50, 52, 0.5) * gauss(y - 0.325, 0.014)


HW = {'hand_L': 1}
HAND = [
    ring((AX, 0.322, 0.000), 0.027, 0.031, HW),
    ring((AX, 0.302, 0.003), 0.022, 0.040, HW, power=0.9),
    ring((AX, 0.280, 0.006), 0.019, 0.048, HW, power=0.8),
    ring((AX, 0.263, 0.007), 0.015, 0.048, HW, power=0.75),
    ring((AX, 0.256, 0.007), 0.008, 0.042, HW, power=0.75),
]


def finger_points(z, length, fan, curl=1.0):
    """Linha de um dedo, da junta à ponta, em pose relaxada: dobra para a palma (voltada para o corpo)."""
    p = Vector((AX, 0.266, z))
    pts, angle = [p.copy()], math.radians(5)
    for part, bend in ((0.44, 16), (0.32, 20), (0.24, 0)):
        p = p + Vector((-math.sin(angle), -math.cos(angle), fan)).normalized() * (length * part)
        pts.append(p.copy())
        angle += math.radians(bend * curl)
    return pts


FINGER_PTS = [finger_points(0.037, 0.064, 0.24, 0.8), finger_points(0.008, 0.070, 0.02), finger_points(-0.021, 0.060, -0.22, 1.2)]
FINGER_R = [0.0125, 0.0115, 0.0100, 0.0062]
FINGERS = [tube(pts, FINGER_R, HW, ref=(0, 0, 1)) for pts in FINGER_PTS]
THUMB = tube([(AX - 0.002, 0.304, 0.030), (AX - 0.008, 0.280, 0.054), (AX - 0.014, 0.256, 0.068), (AX - 0.018, 0.238, 0.074)],
             [0.0135, 0.0120, 0.0100, 0.0062], HW, ref=(1, 0, 0))


def web_between(a, b, weights, ref, flat=0.0035, reach=(0, 1, 2), shrink=0.95):
    """Membrana entre dois dedos: uma fita achatada que vai de um ao outro, da junta até perto da ponta."""
    pts, radii = [], []
    for k in reach:
        pa, pb = Vector(a[k]), Vector(b[k])
        pts.append((pa + pb) / 2)
        radii.append((pa - pb).length / 2 * shrink)
    return tube(pts, radii, weights, flat=flat, ref=ref)


HAND_WEBS = [web_between(FINGER_PTS[0], FINGER_PTS[1], HW, (1, 0, 0)), web_between(FINGER_PTS[1], FINGER_PTS[2], HW, (1, 0, 0))]


def digit_micro(U, V, P):
    # vincos das juntas e a unha na ponta
    return -0.0006 * (band(V, 0.44, 0.02, 0.015) + band(V, 0.76, 0.02, 0.015)) + 0.0010 * smoothstep(0.86, 0.90, V)


def web_micro(U, V, P):
    return 0.0005 * np.sin(U * 2 * np.pi * 5) + 0.0003 * perlin2(U * 12, V * 12, (12, None), 61)   # nervuras


# ---------- pernas e pés ----------
LEG = [
    ring((LX, 0.378, 0), 0.040, 0.050, {'thigh_L': 1}),
    ring((LX, 0.345, 0), 0.074, 0.086, {'thigh_L': 1}),
    ring((LX, 0.275, 0.002), 0.071, 0.080, {'thigh_L': 1}),
    ring((LX, 0.215, 0.004), 0.060, 0.066, {'thigh_L': 0.7, 'shin_L': 0.3}),
    ring((LX, 0.190, 0.008), 0.056, 0.064, {'thigh_L': 0.5, 'shin_L': 0.5}, rz_back=0.056),
    ring((LX, 0.165, 0.004), 0.054, 0.058, {'thigh_L': 0.2, 'shin_L': 0.8}),
    ring((LX, 0.115, -0.002), 0.048, 0.046, {'shin_L': 1}, rz_back=0.054),
    ring((LX, 0.075, 0.000), 0.041, 0.043, {'shin_L': 1}),
    ring((LX, 0.050, 0.002), 0.040, 0.044, {'shin_L': 0.5, 'foot_L': 0.5}),
]


def leg_disp(U, V, P):
    y = P[..., 1]
    return 0.0012 * fold_field(U, y, 3, 50, 72, 0.5) * gauss(y - 0.060, 0.014)


FW = {'foot_L': 1}


def foot_ring(x, y, z, rx, top, bottom):
    return ring((LX + x, y, z), rx, top, FW, rz_back=bottom, f_axis=UP)


# O pé é uma nadadeira só: três dedos grossos por cima e a membrana fina entre eles.
FOOT = [
    foot_ring(0.000, 0.030, -0.060, 0.022, 0.024, 0.024),
    foot_ring(0.000, 0.036, -0.046, 0.034, 0.034, 0.032),
    foot_ring(0.002, 0.040, -0.016, 0.044, 0.046, 0.036),
    foot_ring(0.006, 0.034, 0.030, 0.058, 0.032, 0.030),
    foot_ring(0.010, 0.024, 0.085, 0.080, 0.018, 0.020),
    foot_ring(0.013, 0.015, 0.140, 0.094, 0.008, 0.011),
    foot_ring(0.014, 0.011, 0.172, 0.090, 0.004, 0.007),
]
TOE_BASE, TOE_TIP = (-0.034, 0.002, 0.038), (-0.074, 0.003, 0.080)
TOE_Z0, TOE_Z1 = 0.050, 0.198


def toe_line(j, z):
    """x do dedo j (a partir do centro da perna) na distância z à frente."""
    k = (z - TOE_Z0) / (TOE_Z1 - TOE_Z0)
    return 0.012 + TOE_BASE[j] + (TOE_TIP[j] - TOE_BASE[j]) * k


def foot_disp(U, V, P):
    x, z = P[..., 0] - LX, P[..., 2]
    grow = smoothstep(0.02, 0.09, z)
    toes = np.maximum.reduce([gauss(x - toe_line(j, z), 0.013) for j in range(3)])
    top = smoothstep(0.22, 0.32, U) * (1 - smoothstep(0.68, 0.78, U))                       # dedos por cima; a sola fica chata
    return grow * toes * (0.011 * top + 0.002)


def foot_micro(U, V, P):
    x, z = P[..., 0] - LX, P[..., 2]
    toes = np.maximum.reduce([gauss(x - toe_line(j, z), 0.013) for j in range(3)])
    ribs = 0.0005 * np.sin((x - 0.012) / (0.02 + 0.5 * np.clip(z, 0, 1)) * 40) * (1 - toes) * smoothstep(0.05, 0.10, z)
    knuckles = -0.0007 * toes * (band(z, 0.105, 0.006, 0.005) + band(z, 0.150, 0.006, 0.005))
    return skin_micro(74, 0.25, axis=2, amount=0.6)(U, V, P) + ribs + knuckles


TOE_PTS = [[(LX + toe_line(j, z), 0.013 - 0.006 * (z - 0.150) / 0.048, z) for z in (0.150, 0.172, 0.188, TOE_Z1)] for j in range(3)]
TOES = [tube(pts, [0.0125, 0.0115, 0.0090, 0.0045], FW, flat=[0.0085, 0.0080, 0.0065, 0.0035], ref=UP) for pts in TOE_PTS]


# ---------- pintura ----------
SKIN = srgb('#6f9658')
SKIN_DARK = srgb('#3d5f34')
SKIN_LIGHT = srgb('#a9c287')
BELLY = srgb('#d3c48f')
BELLY_LINE = srgb('#9c8a58')
SHELL_COL = srgb('#3d5a3c')
SHELL_DARK = srgb('#22331f')
SHELL_RIM = srgb('#8a8450')
BEAK_COL = srgb('#cdb96e')
BEAK_DARK = srgb('#7d6a33')
DISH_COL = srgb('#d9d2b4')
WATER = srgb('#a6dde6')
HAIR = srgb('#18241f')
WEB = srgb('#9db873')
NAIL = srgb('#1d2a24')


def shade(color, k):
    return color[None, None, :] * np.asarray(k)[..., None]


def back_of(U):
    """0 na frente (u = 0,5), 1 atrás (a costura)."""
    return np.abs(U - 0.5) * 2


def skin(U, along, seed, girth=0.3):
    """Pele de anfíbio: verde manchado, com pintas escuras e o dorso mais escuro que a frente."""
    cycles = max(3, round(girth / 0.07))
    blotch = fbm2(U * cycles, along * 14, 3, (cycles, None), seed)
    col = shade(SKIN, 1.0 + 0.16 * blotch)
    col = mix(col, SKIN_LIGHT, smoothstep(0.15, 0.6, blotch) * 0.22)
    dots = smoothstep(0.50, 0.62, fbm2(U * cycles * 3, along * 42, 2, (cycles * 3, None), seed + 7))
    col = mix(col, SKIN_DARK, dots * 0.55)
    return mix(col, SKIN_DARK, smoothstep(0.50, 0.95, back_of(U)) * 0.40)


def paint_torso(U, V, P):
    y = P[..., 1]
    du = np.abs(U - 0.5)
    col = skin(U, y, 1, 1.0)
    plate = plastron(U, y)
    belly = shade(BELLY, 0.95 + 0.10 * fbm2(U * 10, y * 14, 3, (10, None), 5))
    seams = np.maximum(band(U, 0.5, 0.004, 0.003), np.maximum.reduce([band(y, yy, 0.0035, 0.003) for yy in PLATE_SEAMS]))
    belly = mix(belly, BELLY_LINE, seams * 0.8)
    belly = belly * (1 - 0.22 * smoothstep(0.09, 0.15, du))[..., None]
    return mix(col, belly, plate)


def paint_head(U, V, P):
    y = P[..., 1]
    du = np.abs(U - 0.5)
    col = skin(U, y, 11, 1.15)
    col = mix(col, SKIN_LIGHT, (1 - smoothstep(0.10, 0.22, du)) * (1 - smoothstep(0.66, 0.72, y)) * 0.8)   # papo claro
    col = mix(col, SKIN_LIGHT, gauss(du - 0.15, 0.035) * gauss(y - 0.725, 0.03) * 0.45)                    # bochechas
    for s in (-1, 1):
        eu, ey, e = eye_coords(U, y, s)
        col = mix(col, SKIN_DARK * 0.6, (1 - smoothstep(0.96, 1.45, e)) * 0.8)                              # contorno
        inside = 1 - smoothstep(0.84, 0.96, e)
        eye = shade(srgb('#efe9d6'), 1 - 0.20 * np.clip(e, 0, 1))
        iu, iy = eu + s * 0.12, ey + 0.06                    # íris um pouco para dentro: olhar manso, para a frente
        iris = (iu / 0.68) ** 2 + (iy / 0.70) ** 2
        ring_tone = 0.75 + 0.5 * np.clip(iris, 0, 1)
        eye = mix(eye, shade(srgb('#6b4a1f'), ring_tone), 1 - smoothstep(0.85, 1.0, iris))
        eye = mix(eye, srgb('#0d0a07'), 1 - smoothstep(0.26, 0.36, iris))
        glint = ((iu + 0.22) / 0.17) ** 2 + ((iy - 0.26) / 0.17) ** 2
        eye = mix(eye, srgb('#ffffff'), 1 - smoothstep(0.6, 1.0, glint))
        upper = smoothstep(-0.05, 0.10, ey - (0.66 - 0.34 * eu ** 2))
        lower = smoothstep(-0.05, 0.10, -ey - (0.74 - 0.20 * eu ** 2))
        eye = eye * (1 - 0.35 * smoothstep(0.30, 0.66, ey))[..., None]                                      # sombra da pálpebra
        lid = shade(SKIN, 0.82)
        eye = mix(mix(eye, lid, upper), lid, lower)
        col = mix(col, eye, inside)
    return mix(col, HAIR, smoothstep(0.895, 0.93, y) * 0.9)                                                 # raiz do cabelo


def paint_beak(U, V, P):
    du = np.abs(U - 0.5)   # 0 = em cima, 0,5 = embaixo
    d = mouth_line(U, V)
    col = shade(BEAK_COL, 0.92 + 0.14 * fbm2(U * 8, V * 8, 3, (8, None), 31) + 0.10 * (1 - du * 2))
    col = mix(col, BEAK_DARK, band(d, 0.0, 0.008, 0.008) * 0.9)                                             # a linha da boca
    col = mix(col, BEAK_DARK, smoothstep(0.02, 0.22, d) * 0.40)                                             # a mandíbula, mais escura
    nostril = gauss(du - 0.070, 0.018) * gauss(V - 0.30, 0.05)
    col = mix(col, srgb('#3a2710'), smoothstep(0.5, 0.8, nostril))
    return mix(col, BEAK_DARK, smoothstep(0.82, 1.0, V) * 0.6)                                              # a ponta


def paint_dish(U, V, P):
    col = shade(DISH_COL, 0.9 + 0.12 * fbm2(U * 8, V * 4, 3, (8, None), 41))
    col = col * (1 - 0.22 * (1 - smoothstep(0.0, 0.25, V)))[..., None]   # onde a borda sai da cabeça
    return mix(col, DISH_COL * 0.62, smoothstep(0.62, 0.72, V))           # o fundo, molhado


def paint_water(U, V):
    r = np.hypot(U - 0.5, V - 0.5) * 2
    col = shade(WATER, 1.0 - 0.18 * r + 0.06 * fbm2(U * 6, V * 6, 2, seed=43))
    return mix(col, srgb('#ffffff'), gauss(U - 0.36, 0.10) * gauss(V - 0.64, 0.05) * 0.7)


def paint_hair(U, V, P):
    strands = np.sin(U * 2 * np.pi * 11 + 2 * np.sin(V * 5))
    return shade(HAIR, 0.95 + 0.30 * strands + 0.5 * V)


def paint_shell(U, V, P):
    edge, back = scutes(U, V)
    col = shade(SHELL_COL, 1.12 - 0.34 * edge + 0.12 * fbm2(U * 12, V * 12, 3, (12, None), 21))
    col = mix(col, shade(SHELL_RIM, 0.8), (1 - edge) ** 2 * 0.22)                                           # o miolo de cada escudo, gasto
    col = mix(col, SHELL_DARK, smoothstep(0.84, 0.97, edge))
    rim = shade(SHELL_RIM, 0.9 + 0.15 * perlin2(U * 40, V * 40, (40, None), 23))
    return mix(rim, col, back)                                                                              # a face de dentro é lisa e clara


def paint_limb(seed, girth, dark_from=0.75):
    def fn(U, V, P):
        col = skin(U, P[..., 1], seed, girth)
        return mix(col, SKIN_DARK, smoothstep(dark_from, 1.0, V) * 0.25)
    return fn


def paint_hand(U, V, P):
    col = skin(U, P[..., 1], 65, 0.14)
    return mix(col, SKIN_DARK, smoothstep(0.5, 1.0, V) * 0.2)


def paint_foot(U, V, P):
    x, z = P[..., 0] - LX, P[..., 2]
    col = skin(U, z, 67, 0.25)
    toes = np.maximum.reduce([gauss(x - toe_line(j, z), 0.015) for j in range(3)])
    spread = smoothstep(0.03, 0.09, z)
    col = mix(col, WEB, spread * (1 - toes) * 0.85)                                                         # membrana clara
    col = mix(col, SKIN_DARK, spread * toes * 0.45)                                                         # dedos escuros
    sole = 1 - smoothstep(0.20, 0.28, np.abs(U - 0.5))
    return mix(col, shade(WEB, 0.8), sole * 0.6)


def paint_digit(U, V, P):
    col = mix(shade(SKIN, 0.95 + 0.08 * perlin2(U * 6, V * 6, (6, None), 69)), SKIN_DARK, 0.35)
    return mix(col, NAIL, smoothstep(0.84, 0.90, V))                                                        # unha


def paint_web(U, V, P):
    return shade(WEB, 0.95 + 0.10 * np.sin(U * 2 * np.pi * 5))


PAINT = {
    'torso': paint_torso,
    'head': paint_head,
    'beak': paint_beak,
    'dish': paint_dish,
    'shell': paint_shell,
    'hair': paint_hair,
    'arm': paint_limb(61, 0.27),
    'leg': paint_limb(63, 0.40),
    'hand': paint_hand,
    'foot': paint_foot,
    'digit': paint_digit,
    'web': paint_web,
}


# ---------- montagem ----------
def surfaces():
    """Todas as peças: as do meio e as do lado esquerdo (espelhadas depois)."""
    head = Surface(HEAD, RECT['head'], 32, 1, disp=head_disp, micro=head_micro, u_warp=face_dense)
    head.v_rows = np.array([head.v_at(y) for y in HEAD_ROWS_Y])
    center = [
        Surface(TORSO, RECT['torso'], 24, 16, disp=torso_disp, micro=torso_micro, cap_start=True),
        head,
        Surface(BEAK, RECT['beak'], 16, 9, disp=beak_disp, micro=beak_micro, cap_end=True),
        Surface(DISH, RECT['dish'], 20, 11, micro=dish_micro, cap_end=True),
        Surface(SHELL, RECT['shell'], 24, 14, disp=shell_disp, micro=shell_micro, cap_start=True, cap_end=True),
    ] + [Surface(lock(i), RECT['hair'], 4, 4, micro=hair_micro, cap_start=True, cap_end=True) for i in range(LOCKS)]
    limbs = [
        Surface(ARM, RECT['arm'], 12, 14, disp=arm_disp, micro=skin_micro(53, 0.27), cap_start=True),
        Surface(HAND, RECT['hand'], 12, 5, micro=skin_micro(54, 0.14), cap_end=True),
        Surface(FINGERS[0], RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
        Surface(FINGERS[1], RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
        Surface(FINGERS[2], RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
        Surface(THUMB, RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
        Surface(HAND_WEBS[0], RECT['web'], 4, 3, micro=web_micro, cap_start=True, cap_end=True),
        Surface(HAND_WEBS[1], RECT['web'], 4, 3, micro=web_micro, cap_start=True, cap_end=True),
        Surface(LEG, RECT['leg'], 12, 13, disp=leg_disp, micro=skin_micro(73, 0.4), cap_start=True),
        Surface(FOOT, RECT['foot'], 20, 10, disp=foot_disp, micro=foot_micro, cap_start=True, cap_end=True),
        Surface(TOES[0], RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
        Surface(TOES[1], RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
        Surface(TOES[2], RECT['digit'], 6, 4, micro=digit_micro, cap_start=True, cap_end=0.004),
    ]
    return center, limbs


def add_water(body):
    """A água do prato: um disco virado para cima, preso ao osso `dish`."""
    n = 16
    rim = [(WATER_R * math.sin(2 * math.pi * i / n), WATER_Y, HZ + WATER_R * math.cos(2 * math.pi * i / n)) for i in range(n)]
    uv = [(0.5 + 0.5 * math.sin(2 * math.pi * i / n), 0.5 + 0.5 * math.cos(2 * math.pi * i / n)) for i in range(n)]
    first = len(body.verts)
    body.add_fan((0, WATER_Y, HZ), rim, (0.5, 0.5), uv, RECT['water'], normals=[(0, 1, 0)] * (n + 1))
    for i in range(first, len(body.verts)):
        body.weights[i] = {'dish': 1}
    a, b, c = (body.verts[i] for i in body.faces[-1])
    if (b - a).cross(c - a).y < 0:
        for k in range(len(body.faces) - n, len(body.faces)):
            body.faces[k] = tuple(reversed(body.faces[k]))
            body.uvs[k] = list(reversed(body.uvs[k]))


RELAXED = {'upperArm_L': (0, 0, 10), 'upperArm_R': (0, 0, -10)}
TEST_POSES = [
    character.walk_pose(),
    # sentado, com as mãos nos joelhos
    {'thigh_L': (-88, 0, 10), 'shin_L': (95, 0, 0), 'thigh_R': (-88, 0, -10), 'shin_R': (95, 0, 0),
     'upperArm_L': (-35, 0, 8), 'upperArm_R': (-35, 0, -8), 'forearm_L': (-40, 0, 0), 'forearm_R': (-40, 0, 0), 'head': (-12, 0, 0)},
    # braçada de peito, pernas de rã
    {'upperArm_L': (-150, 0, 30), 'upperArm_R': (-150, 0, -30), 'thigh_L': (-40, 0, 40), 'thigh_R': (-40, 0, -40),
     'shin_L': (80, 0, 0), 'shin_R': (80, 0, 0), 'head': (-25, 0, 0)},
]
CLOSEUPS = [('face', 0.80, 0.46), ('body', 0.42, 0.56), ('feet', 0.14, 0.46)]


# Oclusão assada com braços e pernas um pouco abertos, para o corpo não sombrear os membros
OPEN = {'upperArm_L': (0, 0, 34), 'upperArm_R': (0, 0, -34), 'thigh_L': (0, 0, 8), 'thigh_R': (0, 0, -8)}


def render_webs(arm_obj, prefix):
    """Mãos e pés abertos para a câmera: confere dedos e membranas."""
    detailed.set_pose(arm_obj, {'thigh_L': (-90, 0, 14), 'thigh_R': (-90, 0, -14), 'upperArm_L': (0, 0, 80), 'upperArm_R': (0, 0, -80)})
    preview.render_views(os.path.join(ROOT, 'docs', 'previews', f'{prefix}-webs.png'), arm_obj, angles=(0, 180, 60), center=0.42, height=0.62, res=(640, 560))
    detailed.set_pose(arm_obj, {})


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    clay = '--clay' in args
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1

    export.reset_scene()
    center, limbs = surfaces()
    owners = detailed.first_of_each_rect(center + limbs)
    builder, left_faces = detailed.build_mesh(center, limbs)
    add_water(builder)
    water_faces = range(len(builder.faces) - 16, len(builder.faces))
    textures = os.path.join(ROOT, 'assets-src', 'textures')
    normal = detailed.bake_normals(owners, TEX, 'mogu-normal', os.path.join(textures, 'mogu-normal.png'))

    work = preview.flat_material('mogu-clay', (0.42, 0.42, 0.44))
    bake.add_normal_map(work, normal)
    mesh_obj = builder.to_object('mogu', work)
    arm_obj = rig.build_armature('mogu-rig', BONES)
    rig.bind(mesh_obj, arm_obj)
    preview.setup_scene(height=1.12)
    scene = bpy.context.scene
    scene.camera.location.z = 0.50
    detailed.use_cycles()

    top = max(v.y for v in builder.verts)
    low = min(v.y for v in builder.verts)
    if clay:
        detailed.render_sheets(arm_obj, 'mogu-clay', CLOSEUPS, RELAXED, TEST_POSES, res=(520, 640))
        render_webs(arm_obj, 'mogu-clay')
        print(f'MOGU_CLAY_OK triangulos={builder.triangles} vertices={len(builder.verts)} altura={top:.3f} base={low:.3f} normal={TEX}px')
        return

    # A água fica fora da oclusão: o jogo a sobe e desce, e ela não pode sombrear o fundo do prato
    detailed.set_pose(arm_obj, OPEN)
    ao = bake.bake_ao(mesh_obj, AO_TEX, skip_faces=set(left_faces) | set(water_faces) | builder.skip_bake)
    detailed.set_pose(arm_obj, {})
    scene.cycles.samples = 24
    color = detailed.paint_color(owners, RECT, PAINT, TEX, SKIN)
    color.multiply(ao, 0.85)
    rows, cols, U, V = bake.texel_grid(RECT['water'], TEX)
    color.px[rows, cols] = paint_water(U, V)
    image = color.to_image('mogu', os.path.join(textures, 'mogu.png'))
    material = preview.make_material('mogu', image)
    bake.add_normal_map(material, normal)
    mesh_obj.data.materials.clear()
    mesh_obj.data.materials.append(material)
    bpy.data.materials.remove(work)

    export.write_json(
        os.path.join(ROOT, 'frontend', 'src', 'data', 'mogu-skeleton.json'),
        {'generatedBy': 'tools/blender/build-mogu.py',
         'measures': {'height': round(top, 3), 'dish': DISH_Y, 'waterRadius': WATER_R, 'eyes': EYE_Y},
         'bones': rig.local_positions(BONES)},
    )
    export.save_blend(os.path.join(ROOT, 'assets-src', 'mogu.blend'))
    size = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', 'mogu.glb'), [arm_obj, mesh_obj], tangents=True, webp=88)

    detailed.render_sheets(arm_obj, 'mogu', CLOSEUPS, RELAXED, TEST_POSES, res=(520, 640))
    render_webs(arm_obj, 'mogu')
    print(f'MOGU_OK triangulos={builder.triangles} vertices={len(builder.verts)} altura={top:.3f} base={low:.3f} glb={size / 1024:.0f} KB textura={TEX}px')


main()
