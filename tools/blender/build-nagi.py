"""
Nagi, a protagonista. 1,60 m, proporções reais, roupa em camadas modeladas: gi índigo cruzado com
capuz e máscara, mangas e calça folgadas presas por faixas, obi de tecido com couro e bolsa, tabi e
sandália, katana curta nas costas, ombreira de couro, gola do lenço laranja (a fita é simulada no jogo).

Cada peça é uma superfície paramétrica (lib/surface.py): o relevo grande (dobras, camadas, feições)
entra na malha; o relevo fino vai para o normal map.

Rodar:  blender -b -P tools/blender/build-nagi.py            (ou: npm run assets:build -- nagi)
Gera:   assets-src/nagi.blend, assets-src/textures/nagi.png e nagi-normal.png, docs/previews/nagi*.png,
        frontend/public/assets/models/nagi.glb, frontend/src/data/nagi-skeleton.json
Com "-- --clay" gera só as prévias em cinza (forma e normal map), sem tocar nos arquivos do jogo.
Com "-- --hd" gera a Nagi do inventário, vista de perto: ~90 mil triângulos, atlas de 8192 px, o relevo
fino também na malha e forma própria (anatomia sob a roupa, tecido com peso, juntas nas mãos, tabi com
formato de pé; ver a seção "só na HD"), em arquivos com o sufixo -hd (nagi-hd.glb, nagi-hd.png...).
Não mexe na Nagi do jogo nem no esqueleto.

O esqueleto é o de sempre: as animações do jogo, escritas para estes ossos, não mudam.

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

from lib import bake, detailed, export, preview, rig  # noqa: E402
from lib.detailed import set_pose  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface, tube  # noqa: E402
from lib.textures import band, fbm2, fold_field, mix, perlin2, smoothstep, srgb, weave  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HD = '--hd' in ARGS     # a Nagi do inventário: só aparece de perto, numa tela própria

TEX = 8192 if HD else 2048      # atlas de cor e de normais
AO_TEX = TEX // 2               # a oclusão é suave: metade da resolução basta
DENSITY = 2.75 if HD else 1.0   # colunas e fileiras de cada peça (2,75 nas duas direções: ~90 mil triângulos)
MESH_MICRO = 1.0 if HD else 0.0  # na HD, camadas, costuras e vincos entram na malha (ver Surface.mesh_micro)
NAME = 'nagi-hd' if HD else 'nagi'


def dense(n):
    """Colunas ou fileiras de uma peça na versão em curso."""
    return max(n, int(round(n * DENSITY)))


def dense_rows(values):
    """Fileiras dadas uma a uma (a cabeça): na HD, mais fileiras entre as de sempre, que continuam lá."""
    values = list(values)
    if DENSITY == 1.0:
        return values
    total = values[-1] - values[0]
    target = dense(len(values) - 1)
    out = []
    # Cada vão se divide em partes iguais, mais partes nos vãos maiores
    for a, b in zip(values[:-1], values[1:]):
        parts = max(1, int(round((b - a) / total * target)))
        out.extend(a + (b - a) * k / parts for k in range(parts))
    return out + [values[-1]]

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


# ---------- atlas, em dezesseis avos do lado ----------
def cell(x0, y0, x1, y1):
    return (x0 / 16, y0 / 16, x1 / 16, y1 / 16)


RECT = {
    'gi': cell(0, 8, 8, 16),
    'head': cell(8, 10, 14, 16),
    'pants': cell(0, 0, 4, 8),
    'sleeve': cell(4, 0, 7, 8),
    'shin': cell(7, 4, 9, 8),
    'forearm': cell(7, 0, 9, 4),
    'obi': cell(8, 8, 14, 10),
    'scarf': cell(9, 6, 14, 8),
    'cowl': cell(9, 4, 14, 6),
    'foot': cell(9, 0, 11, 4),
    'hand': cell(11, 0, 13, 4),
    'finger': cell(13, 0, 14, 4),
    'sole': cell(14, 0, 16, 2),
    'cord': cell(14, 2, 15, 4),
    'tie': cell(15, 2, 16, 4),
    'pouch': cell(14, 4, 16, 6),
    'belt': cell(14, 6, 16, 8),
    'pauldron': cell(14, 8, 16, 10),
    'katana': cell(14, 10, 16, 16),
}


# ---------- utilidades de relevo ----------
def gauss(x, sigma):
    return np.exp(-(x / sigma) ** 2)


def around(U, u0):
    """Distância em u até u0, dando a volta pela costura."""
    return np.mod(U - u0 + 0.5, 1.0) - 0.5


def cloth_micro(seed, amount=1.0, girth=0.5):
    """Relevo fino de tecido: vincos miúdos sem direção dominante e o grão. `girth` = volta da peça, em metros."""
    cycles = max(3, round(girth / 0.045))
    def fn(U, V, P):
        y = P[..., 1]
        fine = fold_field(U, y, cycles, 22, seed) * 0.0006 + fold_field(U, y, cycles * 2, 50, seed + 5) * 0.0003
        return amount * (fine + weave(U, y, cycles * 14, 620, seed + 9) * 0.00015)
    return fn


def wraps_micro(turns_per_m, seed):
    """Faixa enrolada: cada volta sobe um degrau sobre a anterior."""
    def fn(U, V, P):
        y = P[..., 1]
        f = np.mod(y * turns_per_m + U, 1.0)
        step = 0.0022 * f - 0.0022 * smoothstep(0.90, 1.0, f) * f
        return step + weave(U, y, 60, 700, seed) * 0.00025
    return fn


# ---------- gi (tronco e barra) ----------
def skirt(amount):
    """A barra do gi acompanha um pouco as coxas, para não ser atravessada ao andar."""
    def weights(p):
        side = max(0.0, min(1.0, (abs(p.x) - 0.02) / 0.08)) * amount
        return {'hips': 1 - side, ('thigh_L' if p.x > 0 else 'thigh_R'): side}
    return weights


GI = [
    ring((0, 0.775, 0.004), 0.176, 0.128, skirt(0.6), rz_back=0.136),
    ring((0, 0.840, 0.004), 0.168, 0.120, skirt(0.35), rz_back=0.128),
    ring((0, 0.920, 0.002), 0.150, 0.106, {'hips': 1}, rz_back=0.114),
    ring((0, 0.970, 0.000), 0.119, 0.090, {'hips': 0.5, 'spine': 0.5}, rz_back=0.088),
    ring((0, 1.030, 0.000), 0.108, 0.086, {'spine': 1}, rz_back=0.081),
    ring((0, 1.120, 0.004), 0.122, 0.104, {'spine': 0.4, 'chest': 0.6}, rz_back=0.090),
    ring((0, 1.220, 0.008), 0.137, 0.119, {'chest': 1}, rz_back=0.097),
    ring((0, 1.300, 0.004), 0.146, 0.100, {'chest': 1}, rz_back=0.097),
    ring((0, 1.345, 0.000), 0.112, 0.080, {'chest': 1}, rz_back=0.085),
    ring((0, 1.375, 0.000), 0.060, 0.058, {'chest': 0.5, 'neck': 0.5}, rz_back=0.060),
]

CROSS_Y = 1.143  # altura em que as duas lapelas se cruzam


def gi_layers(U, y):
    """
    Camadas do gi: cada painel é mais alto na borda e assenta para trás, como tecido grosso sobreposto.
    A lapela esquerda dela passa por cima; na abertura aparece a roupa de baixo.
    """
    e = 0.003
    lap1 = 0.455 + 0.130 * (y - 1.0) / 0.37     # borda da lapela de cima
    lap2 = 0.530 - 0.115 * (y - 1.08) / 0.29    # borda da lapela de baixo
    above = smoothstep(0.985, 1.0, y)
    crossed = smoothstep(CROSS_Y - 0.004, CROSS_Y + 0.004, y)
    d1 = U - lap1
    d2 = lap2 - U
    left = smoothstep(-e, e, d1)
    right = smoothstep(-e, e, d2)
    h = 0.0075 * left * np.exp(-np.maximum(d1, 0) / 0.11) * above
    h = h + 0.0060 * right * (1 - left) * np.exp(-np.maximum(d2, 0) / 0.11) * crossed
    h = h - 0.0008 * (band(d1, 0.036, 0.0025, 0.0015) * above + band(d2, 0.036, 0.0025, 0.0015) * crossed * (1 - left))   # pesponto da gola
    edge = 0.470 - 0.015 * (y - 0.76) / 0.24    # abaixo da faixa, a aba da frente
    below = 1 - smoothstep(0.93, 0.95, y)
    d3 = U - edge
    h = h + 0.0070 * smoothstep(-e, e, d3) * np.exp(-np.maximum(d3, 0) / 0.11) * below
    return h


def strap_mask(U, y):
    """Correia da katana: do ombro direito ao quadril esquerdo, pela frente e pelas costas."""
    t = (y - 0.99) / (1.36 - 0.99)
    span = smoothstep(0.985, 0.995, y) * (1 - smoothstep(1.368, 1.376, y))
    front = band(around(U, 0.70 + (0.34 - 0.70) * t), 0.0, 0.018, 0.006)
    back = band(around(U, 0.70 + (1.16 - 0.70) * t), 0.0, 0.018, 0.006)
    return np.maximum(front, back) * span


def gi_disp(U, V, P):
    y = P[..., 1]
    # tecido franzido acima da faixa, caimento no peito e nas costas, ondas na barra
    h = 0.0060 * fold_field(U, y, 11, 3, 1) * gauss(y - 1.085, 0.060)
    h = h + 0.0035 * perlin2(U * 4 + y * 3, y * 5, (4, None), 2) * smoothstep(1.10, 1.20, y) * (1 - smoothstep(1.30, 1.36, y))
    low = 1 - smoothstep(0.79, 0.95, y)
    h = h + 0.0150 * fold_field(U, y, 9, 2.0, 3) * low - 0.014 * gi_slit(U) * low
    # tecido puxado debaixo dos braços
    side = np.maximum(gauss(around(U, 0.25), 0.06), gauss(around(U, 0.75), 0.06))
    h = h + 0.0040 * fold_field(U, y, 3, 30, 4) * side * gauss(y - 1.17, 0.08)
    return h


def gi_slit(U):
    return np.maximum(gauss(around(U, 0.25), 0.030), gauss(around(U, 0.75), 0.030))


def gi_offset(U, V, P):
    """A barra abre em fendas dos lados e a bainha não é reta: sobe nas fendas e ondula."""
    y = P[..., 1]
    low = 1 - smoothstep(0.80, 0.93, y)
    out = np.zeros_like(P)
    out[..., 1] = low * (0.075 * gi_slit(U) + 0.010 * fold_field(U, 0 * y, 5, 1, 7))
    return out


def gi_micro(U, V, P):
    y = P[..., 1]
    hem = 0.0012 * band(y, 0.790, 0.004, 0.002)   # costura da barra
    return cloth_micro(5, girth=0.8)(U, V, P) + hem + gi_layers(U, y) + 0.0055 * strap_mask(U, y)


# ---------- obi, cinto de couro, bolsa ----------
OBI = [
    ring((0, 0.945, 0.001), 0.143, 0.106, {'hips': 1}, rz_back=0.113),
    ring((0, 0.975, 0.000), 0.127, 0.099, {'hips': 0.5, 'spine': 0.5}, rz_back=0.097),
    ring((0, 1.005, 0.000), 0.120, 0.097, {'spine': 1}, rz_back=0.092),
    ring((0, 1.038, 0.000), 0.119, 0.098, {'spine': 1}, rz_back=0.093),
]


def obi_disp(U, V, P):
    y = P[..., 1]
    turn = np.mod((y - 0.945) / 0.031 + 0.35 * U, 1.0)          # três voltas, levemente inclinadas
    return 0.0030 * turn - 0.0030 * smoothstep(0.88, 1.0, turn) * turn + 0.0015 * fold_field(U, y, 9, 20, 21)


BELT = [
    ring((0, 0.976, 0.000), 0.1310, 0.1040, {'hips': 0.5, 'spine': 0.5}, rz_back=0.1015),
    ring((0, 0.979, 0.000), 0.1330, 0.1060, {'hips': 0.5, 'spine': 0.5}, rz_back=0.1035),
    ring((0, 1.003, 0.000), 0.1285, 0.1045, {'spine': 1}, rz_back=0.0995),
    ring((0, 1.006, 0.000), 0.1265, 0.1025, {'spine': 1}, rz_back=0.0975),
]


def leather_micro(seed):
    def fn(U, V, P):
        dashes = (np.mod(U * 60, 1.0) < 0.55).astype(float)
        stitch = -0.0006 * (band(V, 0.2, 0.05, 0.02) + band(V, 0.8, 0.05, 0.02)) * dashes
        return stitch + 0.0005 * perlin2(U * 40, V * 12, (40, None), seed)
    return fn


POUCH_U = (0.80, 0, -0.60)
POUCH_F = (0.60, 0, 0.80)


def pouch_ring(p, rx, rz):
    return ring(p, rx, rz, {'hips': 1}, u_axis=POUCH_U, f_axis=POUCH_F, power=0.55)


POUCH = [
    pouch_ring((0.110, 1.002, 0.086), 0.040, 0.020),
    pouch_ring((0.112, 0.996, 0.088), 0.048, 0.028),
    pouch_ring((0.114, 0.960, 0.090), 0.051, 0.032),
    pouch_ring((0.116, 0.924, 0.090), 0.049, 0.030),
    pouch_ring((0.116, 0.916, 0.089), 0.040, 0.022),
]


def pouch_disp(U, V, P):
    # a aba fecha por cima da frente da bolsa
    flap = smoothstep(0.40, 0.44, V) * (1 - smoothstep(0.16, 0.20, np.abs(U - 0.5)))
    return 0.004 * flap


# Nó do obi à frente, do lado direito dela, com duas pontas caídas
KNOT_W = {'hips': 1}
OBI_KNOT = tube([(-0.082, 0.992, 0.097), (-0.060, 0.990, 0.110), (-0.036, 0.992, 0.112)], [0.014, 0.022, 0.014], KNOT_W, flat=[0.012, 0.018, 0.012])
OBI_TAILS = [
    tube([(-0.058, 0.988, 0.116), (-0.066, 0.930, 0.128), (-0.072, 0.870, 0.134), (-0.076, 0.815, 0.132)],
         [0.016, 0.021, 0.023, 0.024], [{'hips': 1}, {'hips': 1}, {'hips': 0.6, 'thigh_R': 0.4}, {'hips': 0.5, 'thigh_R': 0.5}], flat=0.004),
    tube([(-0.050, 0.986, 0.118), (-0.040, 0.935, 0.130), (-0.032, 0.890, 0.136), (-0.028, 0.850, 0.134)],
         [0.015, 0.019, 0.021, 0.021], [{'hips': 1}, {'hips': 1}, {'hips': 0.7, 'thigh_R': 0.3}, {'hips': 0.6, 'thigh_R': 0.4}], flat=0.004),
]

# ---------- pernas ----------
LX = 0.085  # centro da perna esquerda
PANTS = [
    ring((LX, 0.905, 0.000), 0.072, 0.088, {'thigh_L': 1}),
    ring((LX, 0.800, 0.000), 0.083, 0.096, {'thigh_L': 1}),
    ring((LX, 0.660, 0.002), 0.080, 0.090, {'thigh_L': 1}),
    ring((LX, 0.530, 0.004), 0.072, 0.080, {'thigh_L': 0.75, 'shin_L': 0.25}),
    ring((LX, 0.460, 0.006), 0.068, 0.077, {'thigh_L': 0.5, 'shin_L': 0.5}, rz_back=0.072),
    ring((LX, 0.400, 0.004), 0.070, 0.076, {'thigh_L': 0.2, 'shin_L': 0.8}),
    ring((LX, 0.362, 0.002), 0.073, 0.079, {'shin_L': 1}),
    ring((LX, 0.336, 0.000), 0.066, 0.071, {'shin_L': 1}),
    ring((LX, 0.324, 0.000), 0.053, 0.058, {'shin_L': 1}),
]


def pants_disp(U, V, P):
    y = P[..., 1]
    h = 0.0100 * fold_field(U, y, 6, 1.4, 11, skew=0.12) * smoothstep(0.40, 0.56, y)   # pregas ao comprido
    h = h + 0.0080 * fold_field(U, y, 2, 20, 12) * gauss(y - 0.470, 0.060)       # amontoado no joelho
    h = h + 0.0110 * fold_field(U, y, 4, 26, 13) * gauss(y - 0.378, 0.034)       # e sobre a faixa da canela
    return h * smoothstep(0.322, 0.340, y)


SHIN = [
    ring((LX, 0.350, 0.000), 0.046, 0.048, {'shin_L': 1}, rz_back=0.052),
    ring((LX, 0.300, -0.002), 0.050, 0.048, {'shin_L': 1}, rz_back=0.059),
    ring((LX, 0.230, -0.004), 0.048, 0.046, {'shin_L': 1}, rz_back=0.060),
    ring((LX, 0.150, -0.001), 0.040, 0.040, {'shin_L': 1}, rz_back=0.046),
    ring((LX, 0.100, 0.000), 0.036, 0.038, {'shin_L': 1}),
    ring((LX, 0.070, 0.002), 0.035, 0.041, {'shin_L': 0.5, 'foot_L': 0.5}),
]

UP = (0, 1, 0)
FOOT_W = {'foot_L': 1}


def foot_ring(y, z, rx, top, bottom):
    return ring((LX, y, z), rx, top, FOOT_W, rz_back=bottom, f_axis=UP)


FOOT = [
    foot_ring(0.040, -0.064, 0.016, 0.020, 0.020),
    foot_ring(0.048, -0.048, 0.030, 0.040, 0.034),
    foot_ring(0.050, -0.016, 0.036, 0.054, 0.037),
    foot_ring(0.044, 0.030, 0.040, 0.041, 0.031),
    foot_ring(0.038, 0.080, 0.045, 0.030, 0.025),
    foot_ring(0.032, 0.125, 0.047, 0.024, 0.019),
    foot_ring(0.027, 0.160, 0.042, 0.019, 0.014),
    foot_ring(0.024, 0.180, 0.029, 0.013, 0.011),
    foot_ring(0.023, 0.189, 0.012, 0.007, 0.007),
]


def foot_disp(U, V, P):
    # dedão separado do tabi: um sulco na ponta, do lado de dentro do pé
    inner = P[..., 0] - LX + 0.011
    return -0.009 * gauss(inner, 0.0045) * smoothstep(0.128, 0.160, P[..., 2])


def foot_micro(U, V, P):
    seam = 0.0010 * band(np.abs(U - 0.5), 0.0, 0.006, 0.003)   # costura no peito do pé
    return seam + 0.0004 * fold_field(U, P[..., 2], 8, 40, 51)


def sole_ring(z, rx):
    return ring((LX, 0.0065, z), rx, 0.0065, FOOT_W, f_axis=UP, power=0.4)


SOLE = [sole_ring(-0.068, 0.020), sole_ring(-0.058, 0.031), sole_ring(-0.020, 0.037), sole_ring(0.040, 0.041),
        sole_ring(0.120, 0.049), sole_ring(0.165, 0.045), sole_ring(0.188, 0.031), sole_ring(0.196, 0.016)]


def sole_micro(U, V, P):
    return 0.0012 * np.sin(P[..., 2] * 520) + 0.0005 * perlin2(U * 30, V * 60, (30, None), 52)   # palha trançada


POST = (LX - 0.011, 0.046, 0.150)   # onde a tira passa entre os dedos
STRAPS = [
    tube([POST, (LX + 0.012, 0.066, 0.112), (LX + 0.036, 0.062, 0.070), (LX + 0.046, 0.030, 0.030), (LX + 0.044, 0.010, 0.016)],
         [0.0050, 0.0055, 0.0055, 0.0055, 0.0050], FOOT_W, ref=(0, 1, 0)),
    tube([POST, (LX - 0.026, 0.064, 0.112), (LX - 0.038, 0.062, 0.070), (LX - 0.042, 0.030, 0.030), (LX - 0.039, 0.010, 0.016)],
         [0.0050, 0.0055, 0.0055, 0.0055, 0.0050], FOOT_W, ref=(0, 1, 0)),
]
ANKLE_TIE = [
    ring((LX, 0.088, 0.000), 0.0385, 0.0415, {'shin_L': 0.6, 'foot_L': 0.4}),
    ring((LX, 0.096, 0.000), 0.0400, 0.0425, {'shin_L': 0.8, 'foot_L': 0.2}),
    ring((LX, 0.104, 0.000), 0.0390, 0.0410, {'shin_L': 1}),
]


def rope_micro(U, V, P):
    return 0.0010 * np.sin((U * 3 + V * 26) * 2 * np.pi)


# ---------- braços ----------
AX = 0.158  # centro do braço esquerdo
SLEEVE = [
    ring((AX - 0.034, 1.360, 0.000), 0.010, 0.014, {'chest': 0.6, 'upperArm_L': 0.4}),
    ring((AX - 0.026, 1.356, 0.000), 0.026, 0.032, {'chest': 0.5, 'upperArm_L': 0.5}),
    ring((AX - 0.012, 1.343, 0.000), 0.042, 0.050, {'chest': 0.35, 'upperArm_L': 0.65}),
    ring((AX - 0.003, 1.318, 0.000), 0.051, 0.058, {'chest': 0.15, 'upperArm_L': 0.85}),
    ring((AX + 0.002, 1.270, 0.000), 0.053, 0.059, {'upperArm_L': 1}),
    ring((AX + 0.002, 1.170, 0.000), 0.050, 0.055, {'upperArm_L': 1}),
    ring((AX, 1.090, 0.000), 0.049, 0.053, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
    ring((AX, 1.060, -0.002), 0.050, 0.054, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
    ring((AX, 1.030, -0.003), 0.054, 0.059, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
    ring((AX + 0.002, 0.994, -0.005), 0.055, 0.060, {'forearm_L': 1}),
    ring((AX, 0.968, -0.002), 0.046, 0.049, {'forearm_L': 1}),
]


def sleeve_disp(U, V, P):
    y = P[..., 1]
    h = 0.0080 * fold_field(U, y, 4, 2.5, 31, skew=0.9) * smoothstep(1.08, 1.16, y) * (1 - smoothstep(1.29, 1.34, y))
    h = h + 0.0090 * fold_field(U, y, 2, 22, 32) * gauss(y - 1.060, 0.055)       # amontoado no cotovelo
    h = h + 0.0090 * fold_field(U, y, 3, 28, 33) * gauss(y - 1.000, 0.030)       # e na boca da manga
    return h


FOREARM = [
    ring((AX, 1.000, 0.000), 0.036, 0.038, {'forearm_L': 1}),
    ring((AX, 0.960, 0.000), 0.035, 0.037, {'forearm_L': 1}),
    ring((AX, 0.900, 0.000), 0.031, 0.033, {'forearm_L': 1}),
    ring((AX, 0.850, 0.000), 0.026, 0.029, {'forearm_L': 1}),
    ring((AX, 0.830, 0.000), 0.023, 0.028, {'forearm_L': 0.5, 'hand_L': 0.5}),
]

HW = {'hand_L': 1}
HAND = [
    ring((AX, 0.832, 0.000), 0.021, 0.027, HW),
    ring((AX, 0.812, 0.003), 0.017, 0.032, HW, power=0.85),
    ring((AX, 0.790, 0.006), 0.015, 0.040, HW, power=0.75),
    ring((AX, 0.765, 0.007), 0.014, 0.042, HW, power=0.70),
    ring((AX, 0.746, 0.007), 0.012, 0.040, HW, power=0.65),
    ring((AX, 0.739, 0.007), 0.007, 0.036, HW, power=0.65),
]


def hand_micro(U, V, P):
    # borda da luva de faixa no dorso da mão
    return 0.0012 * (1 - smoothstep(0.50, 0.53, V)) + 0.0003 * perlin2(U * 20, V * 30, (20, None), 41)


def finger(z, length, radius, curl=1.0, fan=0.0):
    """Um dedo, da junta até a ponta, em pose relaxada: dobra para a palma (voltada para o corpo)."""
    p = Vector((AX, 0.750, z))
    pts, radii, angle = [p.copy()], [radius], math.radians(6)
    for part, bend, taper in ((0.44, 20, 0.92), (0.30, 26, 0.84), (0.26, 0, 0.62)):
        p = p + Vector((-math.sin(angle), -math.cos(angle), fan)).normalized() * (length * part)
        pts.append(p.copy())
        radii.append(radius * taper)
        angle += math.radians(bend * curl)
    return tube(pts, radii, HW, ref=(0, 0, 1))


FINGERS = [finger(0.035, 0.066, 0.0086, 0.8, 0.10), finger(0.016, 0.074, 0.0090, 1.1, 0.03), finger(-0.003, 0.069, 0.0086, 1.3, -0.04), finger(-0.021, 0.054, 0.0076, 1.5, -0.12)]
THUMB = tube([(AX - 0.001, 0.816, 0.024), (AX - 0.007, 0.790, 0.043), (AX - 0.013, 0.763, 0.054), (AX - 0.018, 0.740, 0.058)],
             [0.0135, 0.0115, 0.0095, 0.0060], HW, ref=(1, 0, 0))


def finger_micro(U, V, P):
    # vincos nas juntas
    return -0.0005 * (band(V, 0.44, 0.02, 0.015) + band(V, 0.74, 0.02, 0.015))


# ---------- só na HD: anatomia sob a roupa, tecido com peso, mãos e pés de gente ----------
# A Nagi do jogo é de longe e de poucos triângulos; a do inventário é vista de perto. Na HD a roupa
# murcha um pouco (cai em vez de inflar), ganha vincos fundos onde dobra e deixa ver o corpo
# por baixo (ombro, escápula, cotovelo, joelho); mãos e pés ganham juntas, nós e o formato do pé.
# Ângulo em volta de uma peça: U = 0,5 é a frente, 0 e 1 as costas.

def front_of(U):
    """1 na frente da peça, -1 atrás."""
    return np.cos(2 * np.pi * (U - 0.5))


def side_of(U):
    """Nos membros esquerdos: -1 do lado de dentro (rumo ao corpo), 1 do lado de fora."""
    return np.sin(2 * np.pi * (U - 0.5))


def creases(U, along, cycles, freq, seed, skew=0.0):
    """Vincos de tecido: sulcos marcados (-1) entre lombadas largas e baixas (até ~0,3)."""
    x = (U + skew * along) * cycles
    line = 1 - np.abs(perlin2(x, along * freq, (cycles, None), seed))
    return 0.3 * (1 - line) - line ** 4


def deflate(rings, scales):
    """Anéis com o raio multiplicado (um fator por anel): a roupa menos estufada."""
    out = []
    for r, k in zip(rings, scales):
        r = dict(r)
        r['rx'] *= k
        r['rz'] *= k
        if r['rz_back'] is not None:
            r['rz_back'] *= k
        out.append(r)
    return out


def plus(*fns):
    fns = [f for f in fns if f]
    return (lambda U, V, P: sum(f(U, V, P) for f in fns)) if fns else None


def gi_hd(U, V, P):
    y = P[..., 1]
    x = P[..., 0]
    fr = front_of(U)
    back = smoothstep(0.2, 0.7, -fr)
    h = 0.0060 * back * (gauss(np.abs(x) - 0.060, 0.030) * gauss(y - 1.235, 0.045))      # escápulas
    h = h - 0.0035 * back * gauss(x, 0.012) * smoothstep(1.00, 1.08, y) * (1 - smoothstep(1.28, 1.34, y))   # sulco da coluna
    front = smoothstep(0.3, 0.8, fr)
    h = h + 0.0070 * front * gauss(np.abs(x) - 0.058, 0.040) * gauss(y - 1.205, 0.040)   # peito sob o gi
    h = h - 0.0030 * front * gauss(y - 1.155, 0.012) * gauss(np.abs(x) - 0.06, 0.05)    # dobra embaixo do peito
    h = h + 0.0040 * gauss(np.abs(x) - 0.135, 0.020) * gauss(y - 1.300, 0.025)          # alto do ombro
    # vincos que descem dos ombros e se juntam na faixa; dobras fundas acima da faixa
    h = h + 0.0030 * creases(U, y, 7, 3, 101, skew=0.05) * smoothstep(1.00, 1.06, y) * (1 - smoothstep(1.24, 1.32, y))
    h = h + 0.0030 * creases(U, y, 12, 18, 102) * gauss(y - 0.995, 0.030)
    # a barra pesa: pregas verticais vivas abaixo da faixa
    h = h + 0.0060 * creases(U, y, 10, 3, 103) * (1 - smoothstep(0.84, 0.93, y))
    return h


PANTS_HD = deflate(PANTS, [1.0, 0.90, 0.88, 0.90, 0.94, 0.97, 1.0, 1.0, 1.0])


def pants_hd(U, V, P):
    y = P[..., 1]
    fr = front_of(U)
    sd = side_of(U)
    h = 0.0060 * creases(U, y, 7, 2.2, 111, skew=0.10) * smoothstep(0.44, 0.60, y) * (1 - smoothstep(0.84, 0.90, y))   # o tecido cai da anca
    h = h + 0.0050 * gauss(fr - 1, 0.35) * gauss(y - 0.472, 0.030)                     # joelho por baixo
    h = h + 0.0040 * creases(U, y, 3, 30, 112) * smoothstep(0.2, 0.8, -fr) * gauss(y - 0.470, 0.035)   # atrás do joelho
    # vincos da virilha, em leque, do lado de dentro da coxa
    inner = smoothstep(0.2, 0.8, -sd)
    h = h + 0.0040 * creases(U, y, 5, 6, 113, skew=0.6) * inner * smoothstep(0.66, 0.78, y) * (1 - smoothstep(0.86, 0.90, y))
    return h * smoothstep(0.322, 0.340, y)


SLEEVE_HD = deflate(SLEEVE, [1, 1, 1, 0.97, 0.92, 0.90, 0.90, 0.92, 0.95, 1.0, 1.0])


def sleeve_hd(U, V, P):
    y = P[..., 1]
    fr = front_of(U)
    sd = side_of(U)
    h = 0.0060 * smoothstep(0.2, 0.8, sd) * gauss(y - 1.285, 0.035)                     # deltoide
    h = h + 0.0060 * smoothstep(0.3, 0.9, -fr) * gauss(y - 1.060, 0.020)                # ponta do cotovelo
    h = h + 0.0040 * creases(U, y, 3, 28, 121) * smoothstep(0.1, 0.7, fr) * gauss(y - 1.065, 0.030)   # dobra de dentro do cotovelo
    # o pano pendurado do ombro: vincos compridos, do lado de dentro e de trás (sovaco)
    hang = smoothstep(0.0, 0.6, -sd)
    h = h + 0.0040 * creases(U, y, 5, 3, 122, skew=0.3) * hang * smoothstep(1.10, 1.18, y) * (1 - smoothstep(1.28, 1.33, y))
    return h


def forearm_hd(U, V, P):
    # o antebraço sob a faixa: mais largo perto do cotovelo, achatado no punho
    y = P[..., 1]
    return 0.0030 * gauss(y - 0.955, 0.035) * smoothstep(-0.3, 0.6, side_of(U))


def hand_hd(U, V, P):
    y, x, z = P[..., 1], P[..., 0], P[..., 2]
    back = smoothstep(AX + 0.002, AX + 0.010, x)
    palm = smoothstep(AX - 0.002, AX - 0.010, x)
    h = np.zeros_like(y)
    for fz in (0.035, 0.016, -0.003, -0.021):
        h = h + 0.0040 * back * gauss(z - fz, 0.0065) * gauss(y - 0.752, 0.008)          # nós dos dedos
        h = h + 0.0010 * back * gauss(z - fz * 0.8, 0.0030) * smoothstep(0.800, 0.770, y) * smoothstep(0.745, 0.770, y)   # tendões
    h = h + 0.0060 * palm * gauss(z - 0.030, 0.012) * gauss(y - 0.795, 0.018)            # base do polegar
    h = h + 0.0030 * palm * gauss(z + 0.018, 0.012) * gauss(y - 0.790, 0.022)            # lado do mindinho
    h = h - 0.0020 * palm * gauss(y - 0.770, 0.006)                                      # vinco da palma
    return h


def finger_hd(spec):
    """Um dedo de gente: falanges que afinam no meio, juntas mais grossas, ponta chata e a unha."""
    z, length, radius, curl, fan = spec
    p = Vector((AX, 0.750, z))
    pts, radii, flats, angle = [p.copy()], [radius * 1.05], [radius * 0.90], math.radians(6)
    for part, bend, taper in ((0.44, 20, 0.92), (0.30, 26, 0.84), (0.26, 0, 0.62)):
        step = Vector((-math.sin(angle), -math.cos(angle), fan)).normalized() * (length * part)
        mid = p + step * 0.5
        p = p + step
        pts += [mid.copy(), p.copy()]
        last = taper == 0.62
        radii += [radius * (taper + 0.04) * 0.90, radius * taper * (0.80 if last else 1.0)]
        flats += [radius * (taper + 0.04) * 0.78, radius * taper * (0.70 if last else 0.88)]
        angle += math.radians(bend * curl)
    return tube(pts, radii, HW, flat=flats, ref=(0, 0, 1))


def finger_hd_disp(U, V, P):
    # unha: placa no dorso do último terço, com a borda saliente
    back = gauss(np.mod(U - 0.25 + 0.5, 1.0) - 0.5, 0.09)
    return 0.0007 * back * smoothstep(0.74, 0.80, V) * (1 - smoothstep(0.97, 1.0, V))


FINGER_SPECS = [(0.035, 0.066, 0.0086, 0.8, 0.10), (0.016, 0.074, 0.0090, 1.1, 0.03), (-0.003, 0.069, 0.0086, 1.3, -0.04), (-0.021, 0.054, 0.0076, 1.5, -0.12)]
FINGERS_HD = [finger_hd(f) for f in FINGER_SPECS]

# Tabi: o peito do pé mais reto e firme, sola chata, calcanhar e o dedão marcados
FOOT_HD = [dict(r, power=p, rz=r['rz'] * t) for r, p, t in zip(FOOT, [1.0, 0.95, 0.85, 0.80, 0.78, 0.78, 0.82, 0.9, 1.0],
                                                             [1.0, 1.0, 1.0, 0.95, 0.85, 0.80, 0.80, 0.85, 1.0])]   # ponta mais baixa


def foot_hd(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    top = smoothstep(0.030, 0.045, y)
    h = 0.0030 * creases(U, z, 6, 60, 131) * top * gauss(z + 0.005, 0.025)              # vincos no peito do pé, onde dobra
    h = h + 0.0040 * gauss(x - (LX - 0.024), 0.010) * gauss(z - 0.150, 0.025) * top      # o dedão levanta o tecido
    for k, dx in enumerate((-0.002, 0.012, 0.024, 0.034)):
        h = h + 0.0018 * gauss(x - (LX + dx), 0.005) * gauss(z - (0.152 - 0.008 * k), 0.010) * top   # os outros dedos
    h = h - 0.0030 * gauss(x - (LX - 0.040), 0.008) * gauss(z - 0.040, 0.035) * (1 - top)   # arco por dentro
    return h


# ---------- cabeça ----------
HZ = 0.010  # a cabeça fica um pouco à frente do pescoço
HL = {'headLook': 1}
HEAD = [
    ring((0, 1.355, 0.000), 0.050, 0.052, {'neck': 1}, rz_back=0.054),
    ring((0, 1.390, 0.004), 0.052, 0.056, {'neck': 0.7, 'headLook': 0.3}, rz_back=0.058),
    ring((0, 1.408, 0.008), 0.056, 0.074, {'neck': 0.4, 'headLook': 0.6}, rz_back=0.066),
    ring((0, 1.425, HZ), 0.062, 0.087, HL, rz_back=0.078),
    ring((0, 1.445, HZ), 0.068, 0.090, HL, rz_back=0.086),
    ring((0, 1.470, HZ), 0.072, 0.090, HL, rz_back=0.094),
    ring((0, 1.495, HZ), 0.075, 0.089, HL, rz_back=0.099),
    ring((0, 1.525, HZ), 0.077, 0.093, HL, rz_back=0.102),
    ring((0, 1.555, HZ), 0.074, 0.089, HL, rz_back=0.098),
    ring((0, 1.580, HZ), 0.062, 0.074, HL, rz_back=0.084),
    ring((0, 1.598, HZ), 0.040, 0.048, HL, rz_back=0.056),
    ring((0, 1.605, HZ), 0.012, 0.014, HL, rz_back=0.016),
]
EYE_U, EYE_Y = 0.062, 1.4885


def eye_window(U, y):
    """Abertura do capuz: 0 no centro, 1 na borda (superelipse)."""
    du = np.abs(U - 0.5)
    mid = 1.4915 + 0.035 * du                    # a faixa sobe um pouco para as têmporas
    return ((du / 0.158) ** 2.6 + (np.abs(y - mid) / 0.0245) ** 2.6) ** (1 / 2.6)


def head_disp(U, V, P):
    y = P[..., 1]
    du = U - 0.5
    sup = eye_window(U, y)
    cloth = smoothstep(0.94, 1.0, sup)
    h = 0.0050 * cloth + 0.0022 * band(sup, 1.09, 0.09, 0.05)                      # tecido e a bainha da abertura
    h = h + 0.0150 * gauss(du, 0.032) * np.exp(-((y - 1.457) / np.where(y > 1.457, 0.024, 0.012)) ** 2)   # nariz
    h = h + 0.0050 * (gauss(du, 0.085) - gauss(du, 0.032)) * gauss(y - 1.452, 0.016) * cloth   # máscara esticada do nariz às maçãs
    h = h + 0.0065 * gauss(du, 0.016) * band(y, 1.488, 0.016, 0.012)               # ponte do nariz
    for s in (-1, 1):
        d = du - s * EYE_U
        h = h - 0.0075 * gauss(d, 0.036) * gauss(y - 1.491, 0.013)                 # órbita
        h = h + 0.0030 * gauss(d, 0.024) * gauss(y - EYE_Y - 0.0015 * s * d / 0.024, 0.0052)   # globo, com o canto de fora mais alto
        h = h + 0.0030 * gauss(du - s * 0.105, 0.045) * gauss(y - 1.468, 0.016)    # maçã do rosto
        h = h + 0.0050 * gauss(du - s * 0.250, 0.030) * gauss(y - 1.485, 0.020)    # orelha sob o capuz
    h = h + 0.0032 * gauss(y - 1.5075, 0.0065) * (1 - smoothstep(0.10, 0.14, np.abs(du)))   # sobrancelha
    h = h + 0.0020 * gauss(du, 0.05) * gauss(y - 1.418, 0.012)                      # queixo
    # tecido do capuz puxado para o nó da nuca e franzido no pescoço
    back = 1 - smoothstep(0.16, 0.30, np.abs(du))
    h = h + 0.0030 * fold_field(U, y, 10, 9, 61) * cloth * (1 - back) * smoothstep(1.40, 1.46, y)
    h = h + 0.0030 * fold_field(U, y, 3, 55, 62) * (1 - smoothstep(1.40, 1.425, y))
    return h


def head_micro(U, V, P):
    y = P[..., 1]
    sup = eye_window(U, y)
    cloth = smoothstep(0.94, 1.0, sup)
    h = cloth_micro(63, 0.8, girth=0.5)(U, V, P) * cloth
    # máscara esticada sobre o nariz: vincos na horizontal
    mask = (1 - smoothstep(1.462, 1.470, y)) * (1 - smoothstep(0.10, 0.20, np.abs(U - 0.5)))
    h = h + 0.0009 * fold_field(U, y, 4, 70, 64) * mask
    for s in (-1, 1):
        d = (U - 0.5 - s * EYE_U) / 0.026
        lid = (y - EYE_Y - 0.0015 * s * d) / 0.0058 - 0.9 + 0.5 * d ** 2            # arco da pálpebra de cima
        h = h - 0.0007 * band(lid, 0.0, 0.22, 0.15) * (np.abs(d) < 1.15) * (1 - cloth)
    return h


def face_dense(t):
    """Mais colunas na frente do rosto do que na nuca."""
    return t - 0.42 * np.sin(2 * np.pi * (t - 0.5)) / (2 * np.pi)


HEAD_ROWS_Y = [1.355, 1.375, 1.392, 1.408, 1.420, 1.432, 1.443, 1.452, 1.460, 1.467, 1.474, 1.481, 1.4885, 1.496,
               1.503, 1.510, 1.518, 1.528, 1.542, 1.557, 1.572, 1.586, 1.598, 1.605]

# Nó do capuz na nuca, com duas pontas curtas
HOOD_KNOT = tube([(-0.020, 1.512, -0.094), (0.000, 1.510, -0.103), (0.020, 1.512, -0.094)], [0.010, 0.016, 0.010], HL, flat=[0.009, 0.013, 0.009], ref=(0, 0, -1))
HOOD_TAILS = [
    tube([(-0.006, 1.506, -0.104), (-0.016, 1.476, -0.112), (-0.024, 1.446, -0.114), (-0.028, 1.424, -0.112)], [0.010, 0.014, 0.016, 0.016], HL, flat=0.0035, ref=(0, 0, -1)),
    tube([(0.008, 1.506, -0.105), (0.014, 1.480, -0.114), (0.017, 1.458, -0.116), (0.018, 1.440, -0.114)], [0.010, 0.013, 0.014, 0.014], HL, flat=0.0035, ref=(0, 0, -1)),
]

# Gola do capuz, caída sobre os ombros
COWL = [
    ring((0, 1.395, 0.004), 0.072, 0.080, {'chest': 0.6, 'neck': 0.4}, rz_back=0.074),
    ring((0, 1.372, 0.003), 0.088, 0.086, {'chest': 0.9, 'neck': 0.1}, rz_back=0.086),
    ring((0, 1.350, 0.002), 0.112, 0.088, {'chest': 1}, rz_back=0.091),
    ring((0, 1.328, 0.003), 0.130, 0.096, {'chest': 1}, rz_back=0.097),
    ring((0, 1.308, 0.004), 0.141, 0.104, {'chest': 1}, rz_back=0.100),
]


def cowl_offset(U, V, P):
    """Bainha em bico na frente e nas costas, mais curta sobre os ombros."""
    low = smoothstep(1.36, 1.31, P[..., 1])
    out = np.zeros_like(P)
    out[..., 1] = low * (0.022 * np.abs(np.sin(2 * np.pi * U)) - 0.012 + 0.006 * fold_field(U, 0 * U, 7, 1, 73))
    return out


def cowl_disp(U, V, P):
    y = P[..., 1]
    return 0.004 + 0.0050 * fold_field(U, y, 9, 6, 71) * smoothstep(1.39, 1.35, y)


# Lenço laranja enrolado no pescoço (a fita solta é do jogo) e o nó na nuca, onde a fita nasce
SCARF = [
    ring((0, 1.348, 0.002), 0.090, 0.094, {'chest': 1}, rz_back=0.090),
    ring((0, 1.364, 0.003), 0.099, 0.104, {'chest': 0.9, 'neck': 0.1}, rz_back=0.096),
    ring((0, 1.384, 0.004), 0.096, 0.102, {'chest': 0.7, 'neck': 0.3}, rz_back=0.093),
    ring((0, 1.402, 0.004), 0.082, 0.089, {'chest': 0.5, 'neck': 0.5}, rz_back=0.079),
]


def scarf_disp(U, V, P):
    y = P[..., 1]
    turn = np.mod((y - 1.348) / 0.027 + 0.9 * U, 1.0)          # duas voltas inclinadas
    coil = 0.0055 * np.sin(turn * np.pi) ** 0.7
    return coil + 0.0035 * fold_field(U, y, 5, 30, 81)


SCARF_KNOT = [
    ring((0, 1.398, -0.094), 0.018, 0.013, {'chest': 1}),
    ring((0, 1.384, -0.106), 0.030, 0.022, {'chest': 1}),
    ring((0, 1.362, -0.112), 0.032, 0.024, {'chest': 1}),
    ring((0, 1.346, -0.108), 0.020, 0.015, {'chest': 1}),
]

# ---------- ombreira (só no ombro esquerdo) ----------
PAULDRON = [
    ring((AX - 0.030, 1.376, 0.000), 0.010, 0.014, {'chest': 0.5, 'upperArm_L': 0.5}),
    ring((AX - 0.022, 1.372, 0.000), 0.030, 0.036, {'chest': 0.5, 'upperArm_L': 0.5}),
    ring((AX - 0.008, 1.358, 0.000), 0.050, 0.058, {'chest': 0.4, 'upperArm_L': 0.6}),
    ring((AX + 0.006, 1.325, 0.000), 0.063, 0.070, {'upperArm_L': 1}),
    ring((AX + 0.013, 1.262, 0.000), 0.069, 0.075, {'upperArm_L': 1}),
    ring((AX + 0.014, 1.236, 0.000), 0.067, 0.073, {'upperArm_L': 1}),
]


def pauldron_disp(U, V, P):
    y = P[..., 1]
    lame = np.mod((1.360 - y) / 0.042, 1.0)                     # três lâminas sobrepostas
    return 0.0045 * lame * (1 - smoothstep(1.352, 1.362, y)) - 0.002


def pauldron_micro(U, V, P):
    y = P[..., 1]
    lame = np.mod((1.360 - y) / 0.042, 1.0)
    dashes = (np.mod(U * 44, 1.0) < 0.5).astype(float)
    return -0.0006 * band(lame, 0.82, 0.05, 0.03) * dashes + 0.0005 * perlin2(U * 30, V * 20, (30, None), 91)


# ---------- katana ----------
def katana_rings():
    """Katana curta na diagonal das costas: cabo sobre o ombro direito, ponta junto ao quadril esquerdo."""
    pommel = Vector((-0.225, 1.565, -0.132))
    tip = Vector((0.185, 0.930, -0.146))
    d = (tip - pommel).normalized()
    back = Vector((0, 0, -1))
    side = d.cross(back).normalized()
    w = {'chest': 1}

    def at(dist, rx, rz, power=1.0):
        return ring(pommel + d * dist, rx, rz, w, u_axis=side, f_axis=back, power=power)

    return [
        at(0.000, 0.008, 0.006), at(0.004, 0.016, 0.012), at(0.014, 0.018, 0.013),   # pomo
        at(0.018, 0.016, 0.0115), at(0.196, 0.016, 0.0115),                         # cabo
        at(0.198, 0.019, 0.014), at(0.203, 0.019, 0.014),                           # colar
        at(0.204, 0.040, 0.033, 0.8), at(0.211, 0.040, 0.033, 0.8),                 # guarda
        at(0.212, 0.019, 0.013), at(0.222, 0.023, 0.0145),                          # boca da bainha
        at(0.262, 0.0215, 0.0135), at(0.266, 0.024, 0.016), at(0.286, 0.024, 0.016), at(0.290, 0.0213, 0.0133),  # anel do cordão
        at(0.690, 0.019, 0.012), at(0.694, 0.021, 0.014), at(0.744, 0.017, 0.011), at(0.752, 0.008, 0.005),      # ponteira
    ]


KATANA = katana_rings()
KATANA_TS = [0.0]
for _a, _b in zip(KATANA, KATANA[1:]):
    KATANA_TS.append(KATANA_TS[-1] + (_b['c'] - _a['c']).length)
KATANA_TS = [t / KATANA_TS[-1] for t in KATANA_TS]


def katana_micro(U, V, P):
    # trançado do cabo: losangos em relevo
    a = np.mod(U * 2 + V * 20, 1.0)
    b = np.mod(U * 2 - V * 20, 1.0)
    diamonds = np.maximum(np.abs(a - 0.5), np.abs(b - 0.5))
    handle = (V > KATANA_TS[3]) & (V < KATANA_TS[4])
    return np.where(handle, 0.0012 * smoothstep(0.15, 0.25, diamonds), 0.0)


# ---------- cores ----------
INDIGO = srgb('#232b3f')
INDIGO_DARK = srgb('#191f2e')
TRIM = srgb('#3b4860')
UNDER = srgb('#10141d')
SLATE = srgb('#34363f')
WRAP = srgb('#4a4b52')
SKIN = srgb('#d8ae8a')
SKIN_DARK = srgb('#8a6248')
LEATHER = srgb('#5e3d25')
LEATHER_DARK = srgb('#4a2f1c')
STITCH = srgb('#a88a5c')
ORANGE = srgb('#e8842f')
STRAW = srgb('#8c7a54')
IRON = srgb('#2b2b30')
LACQUER = srgb('#131318')
ITO = srgb('#1a2132')
SAME = srgb('#cfc6a6')
CORD = srgb('#6e2a22')


def tint(base, U, along, seed, girth=0.5, amount=0.08):
    """Cor de base com manchas largas de desgaste, sem emenda em u."""
    cycles = max(2, round(girth / 0.12))
    n = fbm2(U * cycles, along * 8, 3, (cycles, None), seed)
    return base[None, None, :] * (1 + amount * n)[..., None]


def paint_gi(U, V, P):
    y = P[..., 1]
    e = 0.003
    col = tint(INDIGO, U, y, 101, 0.8)
    trim = tint(TRIM, U, y, 102, 0.8, 0.05)
    lap1 = 0.455 + 0.130 * (y - 1.0) / 0.37
    lap2 = 0.530 - 0.115 * (y - 1.08) / 0.29
    above = smoothstep(0.985, 1.0, y)
    crossed = smoothstep(CROSS_Y - 0.004, CROSS_Y + 0.004, y)
    d1, d2 = U - lap1, lap2 - U
    left, right = smoothstep(-e, e, d1), smoothstep(-e, e, d2)
    col = mix(col, tint(UNDER, U, y, 103, 0.8), (1 - left) * (1 - right) * crossed)        # roupa de baixo
    col = mix(col, trim, band(d1, 0.018, 0.018, 0.002) * above)                             # golas
    col = mix(col, trim, band(d2, 0.018, 0.018, 0.002) * crossed * (1 - left))
    edge = 0.470 - 0.015 * (y - 0.76) / 0.24
    below = 1 - smoothstep(0.93, 0.95, y)
    col = mix(col, trim, band(U - edge, 0.010, 0.010, 0.002) * below)                       # borda da aba
    col = mix(col, trim, 1 - smoothstep(0.022, 0.028, V))                                   # barra
    leather = tint(LEATHER, U, y, 104, 0.8, 0.12)
    return mix(col, leather, strap_mask(U, y))


def paint_cloth(base, seed, girth):
    return lambda U, V, P: tint(base, U, P[..., 1], seed, girth)


def paint_wraps(turns_per_m, seed):
    def fn(U, V, P):
        y = P[..., 1]
        f = np.mod(y * turns_per_m + U, 1.0)
        amount = 0.80 + 0.30 * f - 0.40 * (1 - smoothstep(0.0, 0.10, f))
        return tint(WRAP, U, y, seed, 0.25, 0.06) * amount[..., None]
    return fn


def paint_leather(base, seed):
    def fn(U, V, P):
        col = base[None, None, :] * (0.88 + 0.20 * fbm2(U * 8, V * 6, 4, (8, None), seed))[..., None]
        dashes = (np.mod(U * 60, 1.0) < 0.55).astype(float)
        stitches = (band(V, 0.2, 0.05, 0.02) + band(V, 0.8, 0.05, 0.02)) * dashes
        return mix(col, STITCH, 0.7 * stitches)
    return fn


def paint_pauldron(U, V, P):
    y = P[..., 1]
    lame = np.mod((1.360 - y) / 0.042, 1.0)
    col = LEATHER_DARK[None, None, :] * (0.90 + 0.22 * fbm2(U * 8, V * 6, 4, (8, None), 111))[..., None]
    col = col * (0.80 + 0.28 * smoothstep(0.0, 0.5, lame))[..., None]      # cada lâmina escurece sob a de cima
    dashes = (np.mod(U * 44, 1.0) < 0.5).astype(float)
    return mix(col, STITCH, 0.7 * band(lame, 0.82, 0.05, 0.03) * dashes)


def paint_head(U, V, P):
    y = P[..., 1]
    du = np.abs(U - 0.5)
    sup = eye_window(U, y)
    col = tint(INDIGO, U, y, 121, 0.5)
    skin = tint(SKIN, U, y, 122, 0.5, 0.04)
    skin = skin * (1 - 0.28 * smoothstep(0.55, 1.0, sup))[..., None]                    # sombra do capuz na pele
    skin = skin * (1 - 0.14 * gauss(du, 0.012) * (1 - smoothstep(1.474, 1.488, y)))[..., None]

    for s in (-1, 1):
        cu = 0.5 + s * EYE_U
        eu = (U - cu) / 0.0250
        ey = (y - EYE_Y) / 0.0062 - 0.22 * eu * s                                       # canto de fora mais alto
        e = eu ** 2 + ey ** 2
        inside = e < 1.0
        white = srgb('#d6cec2')[None, None, :] * (1 - 0.35 * np.clip(e, 0, 1))[..., None]
        skin = mix(skin, white, 1 - smoothstep(0.85, 1.0, e))
        iris = ((U - cu) / 0.0108) ** 2 + ((y - EYE_Y - 0.0003) / 0.0056) ** 2
        skin = mix(skin, srgb('#3a2416'), (1 - smoothstep(0.75, 1.0, iris)) * inside)
        skin = mix(skin, srgb('#0c0806'), (1 - smoothstep(0.15, 0.30, iris)) * inside)
        glint = ((U - cu + 0.004) / 0.0030) ** 2 + ((y - EYE_Y - 0.0030) / 0.0016) ** 2
        skin = mix(skin, srgb('#ffffff'), (1 - smoothstep(0.6, 1.0, glint)) * 0.85)
        lash = (1 - smoothstep(1.0, 1.7, e)) * smoothstep(0.7, 1.0, e) * (ey > -0.15)   # cílios de cima
        skin = mix(skin, srgb('#1c1210'), lash)
        side = np.sign(U - 0.5) == s
        brow_y = 1.5075 + 0.030 * (du - 0.03)
        brow = band(y, brow_y, 0.0015, 0.0010) * smoothstep(0.022, 0.030, du) * (1 - smoothstep(0.096, 0.110, du))
        skin = mix(skin, srgb('#22160f'), brow * side)

    col = mix(col, skin, 1 - smoothstep(0.94, 1.0, sup))
    col = mix(col, tint(TRIM, U, y, 123, 0.5, 0.05), band(sup, 1.09, 0.09, 0.03))       # bainha da abertura
    return col * (1 - 0.40 * band(sup, 0.975, 0.03, 0.02))[..., None]                   # sombra junto à borda


def paint_hand(U, V, P):
    glove = tint(WRAP, U, V * 0.1, 131, 0.14)
    skin = tint(SKIN, U, V * 0.1, 132, 0.14, 0.04)
    col = mix(glove, skin, smoothstep(0.50, 0.53, V))
    return col * (1 - 0.3 * band(V, 0.52, 0.012, 0.01))[..., None]


def paint_finger(U, V, P):
    skin = tint(SKIN, U, V * 0.07, 133, 0.06, 0.04)
    joints = band(V, 0.44, 0.02, 0.015) + band(V, 0.74, 0.02, 0.015)
    return mix(skin, SKIN_DARK, 0.35 * joints)


def paint_scarf(U, V, P):
    y = P[..., 1]
    return tint(ORANGE, U, y, 141, 0.6, 0.10)


def paint_sole(U, V, P):
    z = P[..., 2]
    return STRAW[None, None, :] * (0.85 + 0.12 * np.sin(z * 520) + 0.08 * perlin2(U * 30, V * 60, (30, None), 151))[..., None]


def paint_cord(U, V, P):
    return STRAW[None, None, :] * (0.90 + 0.20 * np.sin((U * 3 + V * 26) * 2 * np.pi))[..., None]


def paint_katana(U, V, P):
    t = KATANA_TS
    grain = perlin2(U * 24, V * 160, (24, None), 161)
    iron = IRON[None, None, :] * (1.15 + 0.25 * grain)[..., None]
    a = np.mod(U * 2 + V * 20, 1.0)
    b = np.mod(U * 2 - V * 20, 1.0)
    diamonds = np.maximum(np.abs(a - 0.5), np.abs(b - 0.5)) < 0.17
    handle = np.where(diamonds[..., None], SAME[None, None, :] * (0.9 + 0.1 * grain)[..., None],
                      ITO[None, None, :] * (0.9 + 0.5 * np.abs(a - 0.5))[..., None])
    lacquer = LACQUER[None, None, :] * (1 + 0.15 * grain)[..., None] + 0.16 * band(U, 0.62, 0.03, 0.05)[..., None]
    col = lacquer
    col = np.where((V < t[4])[..., None], handle, col)
    col = np.where((V < t[3])[..., None], iron, col)                                   # pomo
    col = np.where(((V >= t[4]) & (V < t[6]))[..., None], STITCH[None, None, :] * (0.8 + 0.2 * grain)[..., None], col)   # colar
    col = np.where(((V >= t[6]) & (V < t[9]))[..., None], iron, col)                   # guarda
    col = np.where(((V >= t[12]) & (V <= t[13]))[..., None], CORD[None, None, :] * (0.8 + 0.4 * np.mod(U * 10 + V * 200, 1.0))[..., None], col)
    return np.where((V >= t[15])[..., None], iron, col)                                # ponteira


PAINT = {
    'gi': paint_gi,
    'head': paint_head,
    'pants': paint_cloth(INDIGO, 171, 0.5),
    'sleeve': paint_cloth(INDIGO, 172, 0.33),
    'shin': paint_wraps(36.0, 173),
    'forearm': paint_wraps(44.0, 174),
    'obi': paint_cloth(SLATE, 175, 0.7),
    'tie': paint_cloth(SLATE, 176, 0.1),
    'scarf': paint_scarf,
    'cowl': paint_cloth(INDIGO_DARK, 177, 0.7),
    'foot': lambda U, V, P: tint(INDIGO_DARK, U, P[..., 2], 178, 0.25),
    'hand': paint_hand,
    'finger': paint_finger,
    'sole': paint_sole,
    'cord': paint_cord,
    'pouch': paint_leather(LEATHER, 179),
    'belt': paint_leather(LEATHER, 180),
    'pauldron': paint_pauldron,
    'katana': paint_katana,
}


# ---------- montagem ----------
def surfaces():
    """Todas as peças: (superfície, espelhar?)."""
    def hd(normal, extra):
        return extra if HD else normal
    gi = Surface(GI, RECT['gi'], dense(32), dense(28), disp=plus(gi_disp, hd(None, gi_hd)), micro=gi_micro, offset=gi_offset, lip_start=(0.010, 0.012))
    head = Surface(HEAD, RECT['head'], dense(32), dense(1), disp=head_disp, micro=head_micro, u_warp=face_dense, cap_end=True)
    head.v_rows = np.array([head.v_at(y) for y in dense_rows(HEAD_ROWS_Y)])

    center = [
        gi,
        Surface(OBI, RECT['obi'], dense(32), dense(6), disp=obi_disp, micro=cloth_micro(22, 0.7, girth=0.7), lip_start=(0.008, 0.004), lip_end=(0.008, 0.004)),
        Surface(BELT, RECT['belt'], dense(32), v_rows=[0.0, 0.10, 0.90, 1.0], linear=True, micro=leather_micro(23)),
        Surface(POUCH, RECT['pouch'], dense(12), dense(6), disp=pouch_disp, micro=leather_micro(24), cap_start=True, cap_end=True),
        Surface(OBI_TAILS[0], RECT['tie'], dense(8), dense(5), cap_start=True, cap_end=True, micro=cloth_micro(26, 0.6, girth=0.1)),
        Surface(OBI_TAILS[1], RECT['tie'], dense(8), dense(4), cap_start=True, cap_end=True, micro=cloth_micro(27, 0.6, girth=0.1)),
        Surface(OBI_KNOT, RECT['tie'], dense(8), dense(4), cap_start=0.006, cap_end=0.006, micro=cloth_micro(25, 0.6, girth=0.1)),
        head,
        Surface(COWL, RECT['cowl'], dense(24), dense(5), disp=cowl_disp, offset=cowl_offset, micro=cloth_micro(72, girth=0.7), lip_end=(0.004, 0.002)),
        Surface(HOOD_KNOT, RECT['cowl'], dense(8), dense(4), cap_start=0.004, cap_end=0.004),
        Surface(HOOD_TAILS[0], RECT['cowl'], dense(6), dense(4), cap_start=True, cap_end=True),
        Surface(HOOD_TAILS[1], RECT['cowl'], dense(6), dense(3), cap_start=True, cap_end=True),
        Surface(SCARF, RECT['scarf'], dense(24), dense(6), disp=scarf_disp, micro=cloth_micro(82, 0.8, girth=0.6), lip_start=(0.012, -0.004), lip_end=(0.016, -0.006)),
        Surface(SCARF_KNOT, RECT['scarf'], dense(10), dense(5), cap_start=0.006, cap_end=0.006, micro=cloth_micro(83, 0.8, girth=0.15)),
        Surface(PAULDRON, RECT['pauldron'], dense(16), dense(12), disp=pauldron_disp, micro=pauldron_micro, cap_start=True, lip_end=(0.006, 0.004)),
        Surface(KATANA, RECT['katana'], dense(8), v_rows=KATANA_TS, linear=True, micro=katana_micro, cap_start=True, cap_end=True),
    ]
    limbs = [
        Surface(hd(PANTS, PANTS_HD), RECT['pants'], dense(16), dense(20), disp=plus(pants_disp, hd(None, pants_hd)), micro=cloth_micro(14, girth=0.5)),
        Surface(SHIN, RECT['shin'], dense(12), dense(7), micro=wraps_micro(36.0, 15)),
        Surface(hd(FOOT, FOOT_HD), RECT['foot'], dense(14), dense(12), disp=plus(foot_disp, hd(None, foot_hd)), micro=foot_micro, cap_start=True, cap_end=True),
        Surface(SOLE, RECT['sole'], dense(10), dense(7), micro=sole_micro, cap_start=True, cap_end=True),
        Surface(STRAPS[0], RECT['cord'], dense(5), dense(6), micro=rope_micro, cap_start=True, cap_end=True),
        Surface(STRAPS[1], RECT['cord'], dense(5), dense(6), micro=rope_micro, cap_start=True, cap_end=True),
        Surface(ANKLE_TIE, RECT['cord'], dense(12), dense(2), micro=rope_micro),
        Surface(hd(SLEEVE, SLEEVE_HD), RECT['sleeve'], dense(16), dense(20), disp=plus(sleeve_disp, hd(None, sleeve_hd)), micro=cloth_micro(34, girth=0.33), cap_start=True, lip_end=(0.010, 0.016)),
        Surface(FOREARM, RECT['forearm'], dense(12), dense(6), disp=hd(None, forearm_hd), micro=wraps_micro(44.0, 35)),
        Surface(HAND, RECT['hand'], dense(12), dense(6), disp=hd(None, hand_hd), micro=hand_micro, cap_end=True),
        Surface(THUMB, RECT['finger'], dense(6), dense(5), micro=finger_micro, cap_start=True, cap_end=0.004),
    ] + [Surface(f, RECT['finger'], dense(6), dense(5) * (2 if HD else 1), disp=hd(None, finger_hd_disp), micro=finger_micro, cap_start=True, cap_end=0.003)
         for f in hd(FINGERS, FINGERS_HD)]
    for s in center + limbs:
        s.mesh_micro = MESH_MICRO
    return center, limbs


RELAXED = {'upperArm_L': (0, 0, 14), 'upperArm_R': (0, 0, -14)}        # como ela fica parada no jogo
OPEN = {'upperArm_L': (0, 0, 38), 'upperArm_R': (0, 0, -38), 'thigh_L': (0, 0, 7), 'thigh_R': (0, 0, -7)}
TEST_POSES = [   # passada larga, agachada e braços erguidos
    {'thigh_L': (-55, 0, 0), 'shin_L': (60, 0, 0), 'thigh_R': (30, 0, 0), 'shin_R': (25, 0, 0),
     'upperArm_L': (40, 0, 12), 'forearm_L': (-50, 0, 0), 'upperArm_R': (-45, 0, -12), 'forearm_R': (-70, 0, 0), 'spine': (8, 0, 0)},
    {'thigh_L': (-95, 0, 8), 'shin_L': (110, 0, 0), 'thigh_R': (-95, 0, -8), 'shin_R': (110, 0, 0), 'spine': (20, 0, 0),
     'upperArm_L': (-30, 0, 20), 'upperArm_R': (-30, 0, -20), 'forearm_L': (-60, 0, 0), 'forearm_R': (-60, 0, 0)},
    {'upperArm_L': (0, 0, 150), 'upperArm_R': (-150, 0, -10), 'forearm_R': (-30, 0, 0), 'chest': (0, 25, 0), 'headLook': (0, -30, 0)},
]


def render_sheets(arm_obj, prefix, closeups):
    detailed.render_sheets(arm_obj, prefix, closeups, RELAXED, TEST_POSES)


def main():
    clay = '--clay' in ARGS

    export.reset_scene()
    center, limbs = surfaces()
    owners = detailed.first_of_each_rect(center + limbs)
    builder, left_faces = detailed.build_mesh(center, limbs)
    textures = os.path.join(ROOT, 'assets-src', 'textures')
    normal = detailed.bake_normals(owners, TEX, f'{NAME}-normal', os.path.join(textures, f'{NAME}-normal.png'))

    work = preview.flat_material('nagi-clay', (0.42, 0.42, 0.44))
    bake.add_normal_map(work, normal)
    mesh_obj = builder.to_object(NAME, work)
    arm_obj = rig.build_armature('nagi-rig', BONES)
    rig.bind(mesh_obj, arm_obj)
    preview.setup_scene(height=1.7)
    detailed.use_cycles()
    scene = bpy.context.scene

    if clay:
        render_sheets(arm_obj, f'{NAME}-clay', [('head', 1.44, 0.44), ('torso', 1.12, 0.56), ('hands', 0.86, 0.52), ('feet', 0.20, 0.52)])
        print(f'NAGI_CLAY_OK triangulos={builder.triangles} vertices={len(builder.verts)} normal={TEX}px')
        return

    # Oclusão assada com braços e pernas um pouco abertos, para o corpo não sombrear os membros
    set_pose(arm_obj, OPEN)
    ao = bake.bake_ao(mesh_obj, AO_TEX, skip_faces=set(left_faces) | builder.skip_bake)
    set_pose(arm_obj, {})
    scene.cycles.samples = 24
    color = detailed.paint_color(owners, RECT, PAINT, TEX, INDIGO)
    color.multiply(ao, 0.85)
    image = color.to_image(NAME, os.path.join(textures, f'{NAME}.png'))
    del color
    material = preview.make_material(NAME, image)
    bake.add_normal_map(material, normal)
    mesh_obj.data.materials.clear()
    mesh_obj.data.materials.append(material)
    bpy.data.materials.remove(work)

    if not HD:   # o esqueleto é o mesmo nas duas; quem manda nele é a Nagi do jogo
        export.write_json(
            os.path.join(ROOT, 'frontend', 'src', 'data', 'nagi-skeleton.json'),
            {'generatedBy': 'tools/blender/build-nagi.py', 'bones': rig.local_positions(BONES)},
        )
    export.save_blend(os.path.join(ROOT, 'assets-src', f'{NAME}.blend'))
    size = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', f'{NAME}.glb'), [arm_obj, mesh_obj], tangents=True, webp=88)

    render_sheets(arm_obj, NAME, [('closeup', 1.44, 0.44), ('torso', 1.12, 0.56), ('feet', 0.20, 0.52)])
    print(f'NAGI_OK triangulos={builder.triangles} vertices={len(builder.verts)} glb={size / 1024:.0f} KB textura={TEX}px')


main()
