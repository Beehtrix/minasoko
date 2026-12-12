"""
Nure-onna, a "mulher molhada": inimigo sobrenatural da margem do lago. Visual retrô realista (era
PS2): cabeça e tronco de mulher adulta, de pele lívida, cabelo preto comprido e encharcado que
escorre pelas costas e cobre parte do rosto, olhos amarelos de cobra e um quimono velho, verde-musgo,
colado ao corpo, aberto no peito e rasgado na cintura. Da cintura para baixo, um corpo de serpente
de 3,6 m: dorso quase preto com escamas em losango, ventre amarelado com as placas atravessadas.

Pose de descanso: o tronco erguido na vertical sobre a origem (quadris a 0,80 m), olhando para +z;
dos quadris a serpente desce em curva para trás até o chão e segue reta ao longo de -z. O jogo é que
a ondula, girando os ossos `tail_1` a `tail_8` (um a cada 45 cm do corpo de serpente).

Versão detalhada (o mesmo padrão dos aldeões, lib/villager.py): o rosto é o da aldeã, subido até a
altura do dela e encovado; quimono, gola, cordão, barra rasgada, mangas, cabelo e serpente são peças
em superfícies paramétricas, com o relevo grande na malha e o fino (escamas, placas do ventre,
trama do pano, fios) num normal map de 512 px. O alfa da cor recorta a barra, as mangas e o cabelo.

Rodar:  blender -b -P tools/blender/build-nure-onna.py
Gera:   assets-src/nure-onna.blend, assets-src/textures/nure-onna.png e nure-onna-normal.png,
        docs/previews/nure-onna*.png, frontend/public/assets/models/nure-onna.glb,
        frontend/src/data/nure-onna-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-nure-onna.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dela), y = cima, z = frente dela. Metros.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import character, detailed, preview  # noqa: E402
from lib.mesh import ring, ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, fbm2, fold_field, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import DetailedVillager, cell, face_dense, gauss, shade  # noqa: E402

# ---------- a serpente: caminho, raios e ossos ----------
HIPS_Y = 0.80
TAIL_LENGTH = 3.6
TAIL_SPACING = TAIL_LENGTH / 8   # 45 cm entre um osso e o seguinte
TAIL_FIRST = 0.15                # distância, ao longo do corpo, dos quadris até `tail_1`
GROUND = 0.004                   # folga do ventre para o chão

_R_S = (0.0, 0.15, 0.35, 1.0, 1.8, 2.6, 3.1, 3.4, 3.55, 3.6)
_R_R = (0.148, 0.156, 0.160, 0.156, 0.135, 0.098, 0.062, 0.034, 0.016, 0.006)


def tail_radius(s):
    """Raio lateral do corpo de serpente a `s` metros dos quadris."""
    return float(np.interp(s, _R_S, _R_R))


def tail_dorsal(s):
    """Raio para o lado do dorso (na cintura, casa com as costas do tronco)."""
    return tail_radius(s) * float(np.interp(s, (0.0, 0.6), (0.81, 0.95)))


def tail_ventral(s):
    """Raio para o lado do ventre (na cintura, casa com a barriga do tronco)."""
    return tail_radius(s) * float(np.interp(s, (0.0, 0.6), (0.785, 0.88)))


def _arc_radius():
    """Raio do quarto de círculo que leva dos quadris ao chão, de modo que o ventre pouse em y = 0."""
    r = 0.66
    for _ in range(8):
        r = HIPS_Y - tail_ventral(math.pi * r / 2) - GROUND
    return r


ARC_R = _arc_radius()
ARC_LEN = math.pi * ARC_R / 2


def tail_point(s):
    """Centro do corpo de serpente a `s` metros dos quadris e o eixo que aponta para o dorso."""
    if s < ARC_LEN:
        th = s / ARC_R
        return (0.0, HIPS_Y - ARC_R * math.sin(th), -ARC_R * (1 - math.cos(th))), (0.0, math.sin(th), -math.cos(th))
    return (0.0, tail_ventral(s) + GROUND, -ARC_R - (s - ARC_LEN)), (0.0, 1.0, 0.0)


TAIL_NAMES = tuple(f'tail_{i}' for i in range(1, 9))
TAIL_BONE_S = [TAIL_FIRST + i * TAIL_SPACING for i in range(8)]


def tail_weights(s):
    """Cada osso manda inteiro no meio do seu trecho e divide meio a meio com o vizinho na junta."""
    if s <= 1e-4:
        return {'hips': 1}
    names = ('hips',) + TAIL_NAMES
    x = (s - TAIL_FIRST) / TAIL_SPACING
    i = int(math.floor(x))
    t = x - i
    cur = names[i + 1]
    if t < 0.5:
        return {names[i]: 0.5 - t, cur: 0.5 + t}
    if i + 2 >= len(names):
        return {cur: 1}
    return {cur: 1.5 - t, names[i + 2]: t - 0.5}


AX = 0.150  # centro do braço esquerdo

BONES = character.mirror_bones([
    ('hips', None, (0, HIPS_Y, 0)),
    ('spine', 'hips', (0, 0.88, 0)),
    ('chest', 'spine', (0, 1.02, 0)),
    ('neck', 'chest', (0, 1.27, 0)),
    ('head', 'neck', (0, 1.33, 0)),
    ('upperArm_L', 'chest', (AX, 1.22, 0)),
    ('forearm_L', 'upperArm_L', (AX, 0.96, 0)),
    ('hand_L', 'forearm_L', (AX, 0.73, 0)),
]) + [
    (name, 'hips' if i == 0 else TAIL_NAMES[i - 1], tuple(round(c, 4) for c in tail_point(TAIL_BONE_S[i])[0]))
    for i, name in enumerate(TAIL_NAMES)
]

# ---------- atlas 512 px, em células de 32 px ----------
RECTS = {
    'tail': cell(12, 0, 16, 16),     # 3,6 m de serpente: a faixa inteira do lado direito
    'head': cell(0, 10, 6, 16),
    'hair': cell(6, 8, 12, 16),
    'torso': cell(0, 4, 6, 10),
    'skirt': cell(6, 4, 12, 8),
    'sleeve': cell(0, 0, 3, 4),
    'forearm': cell(3, 0, 5, 4),
    'hand': cell(5, 0, 7, 4),
    'thumb': cell(7, 0, 8, 2),
    'collar': cell(8, 2, 12, 4),
    'cord': cell(8, 0, 12, 2),
}

COLORS = {
    'skin': srgb('#929c97'),
    'skin_dark': srgb('#4a5654'),
    'skin_blue': srgb('#788591'),
    'socket': srgb('#2f3238'),
    'lip': srgb('#5a4a52'),
    'eye': srgb('#b3962c'),
    'eye_light': srgb('#d8c45c'),
    'hair': srgb('#0d0f12'),
    'hair_sheen': srgb('#46525c'),
    'kimono': srgb('#2e3930'),
    'kimono_dark': srgb('#171e19'),
    'kimono_trim': srgb('#56604d'),
    'cord': srgb('#3a3428'),
    'scale': srgb('#1f3024'),
    'scale_dark': srgb('#0b120e'),
    'scale_light': srgb('#3f5232'),
    'belly': srgb('#a39a6c'),
    'belly_line': srgb('#5e5636'),
}

# ---------- anéis ----------
TORSO = [
    ring((0, 0.800, 0.000), 0.150, 0.118, {'hips': 1}, rz_back=0.122),
    ring((0, 0.850, 0.000), 0.140, 0.104, {'hips': 1}, rz_back=0.108),
    ring((0, 0.900, 0.000), 0.116, 0.088, {'hips': 0.5, 'spine': 0.5}, rz_back=0.086),
    ring((0, 0.950, 0.000), 0.108, 0.084, {'spine': 1}, rz_back=0.080),
    ring((0, 1.020, 0.004), 0.120, 0.100, {'spine': 0.4, 'chest': 0.6}, rz_back=0.088),
    ring((0, 1.120, 0.008), 0.134, 0.116, {'chest': 1}, rz_back=0.094),
    ring((0, 1.200, 0.004), 0.144, 0.098, {'chest': 1}, rz_back=0.094),
    ring((0, 1.245, 0.000), 0.108, 0.076, {'chest': 1}, rz_back=0.080),
    ring((0, 1.275, 0.000), 0.052, 0.052, {'chest': 0.5, 'neck': 0.5}, rz_back=0.054),
]

# A barra rasgada do quimono: uma saia curta, recortada pelo alfa, que esconde a passagem para a serpente
SKIRT = [
    ring((0, 0.905, 0.000), 0.121, 0.093, {'hips': 0.5, 'spine': 0.5}, rz_back=0.091),
    ring((0, 0.850, 0.000), 0.148, 0.112, {'hips': 1}, rz_back=0.116),
    ring((0, 0.775, -0.002), 0.166, 0.134, {'hips': 0.85, 'tail_1': 0.15}, rz_back=0.142),
    ring((0, 0.690, -0.010), 0.180, 0.148, {'hips': 0.6, 'tail_1': 0.4}, rz_back=0.160),
]


HZ = 0.010  # a cabeça fica um pouco à frente do pescoço
HEAD = [
    ring((0, 1.260, 0.000), 0.048, 0.050, {'neck': 1}),
    ring((0, 1.296, HZ * 0.5), 0.047, 0.060, {'neck': 0.5, 'head': 0.5}, rz_back=0.060),
    ring((0, 1.318, HZ), 0.055, 0.079, {'head': 1}, rz_back=0.076),
    ring((0, 1.352, HZ), 0.067, 0.088, {'head': 1}, rz_back=0.090),
    ring((0, 1.390, HZ), 0.074, 0.089, {'head': 1}, rz_back=0.098),
    ring((0, 1.425, HZ), 0.077, 0.093, {'head': 1}, rz_back=0.100),
    ring((0, 1.460, HZ), 0.071, 0.085, {'head': 1}, rz_back=0.092),
    ring((0, 1.490, HZ), 0.050, 0.058, {'head': 1}, rz_back=0.064),
    ring((0, 1.505, HZ), 0.022, 0.026, {'head': 1}),
]
EYE_Y = 1.388
EYE_U = 0.062

# O cabelo: um tubo em volta da cabeça que desce pelas costas e pelo peito; o alfa abre o rosto,
# separa as mechas da frente do véu das costas e recorta as pontas
HAIR_RINGS = [
    ring((0, 1.513, HZ - 0.004), 0.020, 0.022, {'head': 1}),
    ring((0, 1.498, HZ), 0.058, 0.068, {'head': 1}, rz_back=0.074),
    ring((0, 1.462, HZ), 0.080, 0.095, {'head': 1}, rz_back=0.102),
    ring((0, 1.425, HZ), 0.087, 0.104, {'head': 1}, rz_back=0.110),
    ring((0, 1.390, HZ), 0.086, 0.103, {'head': 1}, rz_back=0.109),
    ring((0, 1.352, HZ), 0.083, 0.110, {'head': 1}, rz_back=0.103),
    ring((0, 1.310, HZ * 0.5), 0.084, 0.100, {'head': 0.6, 'neck': 0.4}, rz_back=0.096),
    ring((0, 1.270, 0.000), 0.096, 0.092, {'neck': 0.5, 'chest': 0.5}, rz_back=0.094),
    ring((0, 1.225, 0.000), 0.148, 0.112, {'chest': 1}, rz_back=0.108),
    ring((0, 1.120, 0.004), 0.148, 0.136, {'chest': 1}, rz_back=0.104),
    ring((0, 1.020, 0.002), 0.138, 0.120, {'chest': 0.6, 'spine': 0.4}, rz_back=0.100),
    ring((0, 0.930, 0.000), 0.130, 0.106, {'spine': 1}, rz_back=0.100),
    ring((0, 0.840, 0.000), 0.152, 0.122, {'spine': 0.5, 'hips': 0.5}, rz_back=0.130),
]

ARM = [
    ring((AX - 0.026, 1.256, 0), 0.016, 0.022, {'chest': 0.6, 'upperArm_L': 0.4}),
    ring((AX - 0.010, 1.243, 0), 0.034, 0.040, {'chest': 0.4, 'upperArm_L': 0.6}),
    ring((AX - 0.002, 1.212, 0), 0.043, 0.049, {'chest': 0.15, 'upperArm_L': 0.85}),
    ring((AX, 1.150, 0), 0.042, 0.047, {'upperArm_L': 1}),
    ring((AX, 1.060, 0), 0.037, 0.041, {'upperArm_L': 1}),
    ring((AX, 0.985, 0), 0.034, 0.037, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
    ring((AX, 0.960, 0), 0.033, 0.036, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
    ring((AX, 0.930, 0), 0.034, 0.037, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
    ring((AX, 0.880, 0), 0.033, 0.035, {'forearm_L': 1}),
    ring((AX, 0.790, 0), 0.026, 0.028, {'forearm_L': 1}),
    ring((AX, 0.730, 0), 0.021, 0.024, {'forearm_L': 0.5, 'hand_L': 0.5}),
]

# Mãos magras, de dedos compridos
HAND = [
    ring((AX, 0.730, 0.000), 0.019, 0.025, {'hand_L': 1}),
    ring((AX, 0.690, 0.004), 0.018, 0.037, {'hand_L': 1}),
    ring((AX, 0.650, 0.008), 0.017, 0.040, {'hand_L': 1}),
    ring((AX, 0.595, 0.012), 0.013, 0.034, {'hand_L': 1}),
    ring((AX, 0.550, 0.016), 0.007, 0.020, {'hand_L': 1}),
]
THUMB = [
    ring((AX - 0.004, 0.695, 0.032), 0.012, 0.012, {'hand_L': 1}),
    ring((AX - 0.008, 0.660, 0.052), 0.010, 0.010, {'hand_L': 1}),
    ring((AX - 0.010, 0.622, 0.058), 0.005, 0.005, {'hand_L': 1}),
]

# Anéis da serpente: três por osso (na junta e a um e dois terços do trecho) e a ponta
TAIL_S = [round(0.15 * i, 3) for i in range(24)] + [3.55, TAIL_LENGTH]


def tail_rings():
    out = []
    for s in TAIL_S:
        c, dorsal = tail_point(s)
        # f_axis = dorso: u = 0,5 fica em cima (no chão, f_axis = (0, 1, 0)) e o ventre em u = 0 e 1
        out.append(ring(c, tail_radius(s), tail_dorsal(s), tail_weights(s), rz_back=tail_ventral(s), f_axis=dorsal))
    return out


TAIL = tail_rings()
TAIL_V = ring_vs(TAIL)
FACE_DY = 1.552 - EYE_Y   # o rosto dos aldeões, subido até a altura do dela
EYE_UD = 0.064            # afastamento dos olhos em u (o mesmo do relevo dos aldeões)
CORD_Y = 0.930
SLEEVE_END = 0.860

# Pose da prévia: a serpente ondulando, o tronco inclinado para a frente e o braço esquerdo erguido
POSE = {
    'tail_3': (0, 22, 0), 'tail_4': (0, -38, 0), 'tail_5': (0, 38, 0), 'tail_6': (0, -38, 0),
    'tail_7': (0, 38, 0), 'tail_8': (0, -30, 0),
    'spine': (10, 0, 0), 'chest': (6, 10, 0), 'head': (8, -16, 0),
    'upperArm_L': (-72, 0, 8), 'forearm_L': (-38, 0, 0), 'upperArm_R': (-8, 0, -6),
}
# O bote: a serpente enrolada para trás, o tronco lançado para a frente com as duas mãos
STRIKE = {
    'tail_1': (-12, 0, 0), 'tail_2': (0, 30, 0), 'tail_3': (0, 45, 0), 'tail_4': (0, 45, 0),
    'tail_5': (0, 40, 0), 'tail_6': (0, 35, 0),
    'spine': (24, 0, 0), 'chest': (12, 0, 0), 'head': (-14, 0, 0),
    'upperArm_L': (-80, 0, 16), 'forearm_L': (-20, 0, 0), 'upperArm_R': (-80, 0, -16), 'forearm_R': (-20, 0, 0),
}


def opening(y, wobble=None):
    """Meia largura (em u) do peito aberto entre as abas do quimono, mais larga no pescoço."""
    half = np.interp(y, (0.86, 0.95, 1.10, 1.20, 1.26), (0.060, 0.034, 0.040, 0.070, 0.120))
    return half if wobble is None else half + wobble


def hairline(du):
    return 1.452 - 0.10 * du


def scale_pattern(Ud, s):
    """Losangos das escamas: (distância à borda da escama, de 0 no meio a 0,5 na borda; volta das placas do ventre)."""
    a = np.mod(Ud * 16 + s * 18, 1.0)
    b = np.mod(Ud * 16 - s * 18, 1.0)
    return np.maximum(np.abs(a - 0.5), np.abs(b - 0.5)), np.mod(s / 0.05, 1.0)


def tail_s(V):
    return np.interp(V, TAIL_V, TAIL_S)


class NureOnna(DetailedVillager):
    cutout = True
    relaxed = {'upperArm_L': (0, 0, 6), 'upperArm_R': (0, 0, -6)}
    test_poses = [POSE, STRIKE]
    open_pose = {'upperArm_L': (0, 0, 36), 'upperArm_R': (0, 0, -36)}
    ao_lift = {'head': 0.25, 'torso': 0.30}   # a casca do cabelo cobre o rosto e o peito

    def __init__(self):
        super().__init__('nure-onna', scale=1.0, shoulders=AX / 0.186, hips=1.0, limbs=1.0, woman=True, colors=COLORS, seed=800)
        self.rects = dict(RECTS)

    def bones(self):
        return BONES

    # ---------- anéis ----------
    def _rings(self):
        r = ring
        self.TORSO = TORSO
        self.SKIRT = SKIRT
        self.HEAD = HEAD
        self.HAIR = HAIR_RINGS
        self.TAIL = TAIL
        w = {'hips': 0.4, 'spine': 0.6}
        self.CORD = [self.around_torso(y, 0.005, w) for y in (CORD_Y - 0.008, CORD_Y, CORD_Y + 0.008)]

        # Gola (eri): da nuca, contornando o pescoço, desce pela borda do peito aberto até a cintura.
        # Só o lado esquerdo dela; o direito sai espelhado.
        path = [(178, 1.262), (130, 1.265), (85, 1.258)]
        path += [(math.degrees(2 * math.pi * (opening(y) + 0.016)), y) for y in (1.236, 1.205, 1.160, 1.100, 1.040, 0.985, 0.940)]
        weights = [{'chest': 1} if y > 1.10 else {'chest': 0.5, 'spine': 0.5} if y > 1.0 else {'spine': 1} for _, y in path]
        self.COLLAR = self.tube([self.on_torso(d, y, 0.006) for d, y in path], [0.014] * len(path), weights, flat=0.0042, ref=(0, 0, 1))

        # Manga justa e rasgada no antebraço, um pouco mais larga que o braço
        self.SLEEVE = [
            r((AX - 0.042, 1.248, 0), 0.016, 0.022, {'chest': 0.6, 'upperArm_L': 0.4}),
            r((AX - 0.018, 1.236, 0), 0.036, 0.042, {'chest': 0.4, 'upperArm_L': 0.6}),
            r((AX - 0.004, 1.204, 0), 0.047, 0.053, {'chest': 0.15, 'upperArm_L': 0.85}),
            r((AX, 1.150, 0), 0.046, 0.051, {'upperArm_L': 1}),
            r((AX, 1.060, 0), 0.041, 0.045, {'upperArm_L': 1}),
            r((AX, 0.985, 0), 0.039, 0.042, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
            r((AX, 0.960, 0), 0.039, 0.042, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
            r((AX, 0.930, 0), 0.040, 0.043, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
            r((AX, 0.890, 0), 0.040, 0.043, {'forearm_L': 1}),
            r((AX, SLEEVE_END, 0), 0.041, 0.044, {'forearm_L': 1}),
        ]
        self.FOREARM = [
            r((AX, 0.950, 0), 0.031, 0.034, {'upperArm_L': 0.4, 'forearm_L': 0.6}),
            r((AX, 0.880, 0), 0.031, 0.033, {'forearm_L': 1}),
            r((AX, 0.790, 0), 0.025, 0.027, {'forearm_L': 1}),
            r((AX, 0.730, 0), 0.020, 0.024, {'forearm_L': 0.5, 'hand_L': 0.5}),
        ]
        self.HAND = HAND
        hd = {'hand_L': 1}
        self.THUMB = self.tube([(AX - 0.004, 0.698, 0.030), (AX - 0.008, 0.662, 0.050), (AX - 0.010, 0.622, 0.057)],
                               [0.011, 0.009, 0.005], hd, ref=(1, 0, 0))

    # ---------- relevo ----------
    def shifted(self, P):
        Q = P.copy()
        Q[..., 1] += FACE_DY
        return Q

    def scarf_mask(self, U, y):
        return np.zeros_like(U)

    def hair_mask(self, U, y):
        """Raiz do cabelo (y nas medidas dos aldeões, como a base chama)."""
        du = np.abs(U - 0.5)
        yn = y - FACE_DY
        hl = hairline(du)
        return np.maximum(smoothstep(hl - 0.006, hl + 0.004, yn), smoothstep(0.185, 0.21, du + 0.3 * np.maximum(yn - 1.36, 0)))

    def head_disp(self, U, V, P):
        y = P[..., 1]
        du = U - 0.5
        h = super().head_disp(U, V, self.shifted(P))
        for s in (-1, 1):
            h = h - 0.0045 * gauss(du - s * 0.062, 0.040) * gauss(y - (EYE_Y + 0.002), 0.015)     # olhos fundos
            h = h - 0.0050 * gauss(du - s * 0.115, 0.040) * gauss(y - 1.334, 0.022)               # maçãs encovadas
        return h

    def torso_layers(self, U, y):
        """Máscaras do tronco: (pele do peito aberto, quimono, barra rasgada da cintura, onde a pele já é escama)."""
        du = np.abs(U - 0.5)
        half = opening(y, 0.008 * perlin2(y * 9, y * 0, seed=15))
        hem = 0.868 + 0.028 * fbm2(U * 8, y * 0, 2, (8, None), 21)
        cloth = smoothstep(-0.004, 0.004, du - half) * smoothstep(hem - 0.004, hem + 0.004, y)
        creep = 0.885 + 0.06 * fbm2(U * 12, y * 10, 3, (12, None), 23)
        snake = 1 - smoothstep(creep - 0.03, creep + 0.03, y)
        return half, cloth, hem, snake

    def snake_relief(self, Ud, s, taper=1.0):
        edge, scute = scale_pattern(Ud, s)
        du = np.abs(Ud - 0.5)
        dorsal = 0.0011 * (1 - smoothstep(0.30, 0.47, edge)) + 0.0004 * (0.5 - edge)
        belly = 0.0013 * scute - 0.0011 * (1 - smoothstep(0.0, 0.14, scute))
        return taper * mix1(dorsal, belly, smoothstep(0.34, 0.385, du))

    def torso_disp(self, U, V, P):
        s = self.seed
        y = P[..., 1]
        du = np.abs(U - 0.5)
        half, cloth, hem, snake = self.torso_layers(U, y)
        h = 0.0028 * cloth                                                                                 # o quimono por cima da pele
        h = h + cloth * 0.0035 * fold_field(U, y, 7, 6, s + 1, 0.1)                                        # pano molhado colado
        h = h + cloth * 0.0040 * gauss(y - (CORD_Y - 0.018), 0.014) * (0.6 + 0.4 * fold_field(U, y, 8, 6, s + 2))   # franzido sob o cordão
        skin = 1 - cloth
        clav = gauss(y - (1.228 + 0.10 * du), 0.006) * smoothstep(0.012, 0.03, du) * (1 - smoothstep(0.09, 0.12, du))
        h = h + skin * (0.0030 * clav - 0.0018 * gauss(du, 0.010) * band(y, 1.08, 0.08, 0.04))             # clavículas e esterno
        h = h - skin * 0.0030 * gauss(y - 1.252, 0.010)                                                    # a cova do pescoço
        return h

    def torso_micro(self, U, V, P):
        y = P[..., 1]
        du = np.abs(U - 0.5)
        half, cloth, hem, snake = self.torso_layers(U, y)
        ribs = (0.5 + 0.5 * np.sin(y * 150)) ** 2 * band(y, 1.00, 0.06, 0.03) * smoothstep(0.008, 0.03, du)
        skin = -0.0006 * ribs
        scales = self.snake_relief(np.mod(U + 0.5, 1.0), HIPS_Y - y)
        body = skin * (1 - snake) + scales * snake
        torn = 0.0008 * band(y, hem + 0.006, 0.004, 0.003)                                                 # fios soltos na barra
        return np.where(cloth > 0.5, self.cloth_micro(self.seed + 5, girth=0.8)(U, V, P) + torn, body)

    def skirt_disp(self, U, V, P):
        y = P[..., 1]
        return 0.0060 * fold_field(U, y, 9, 3, self.seed + 31, 0.05) * smoothstep(0.0, 0.4, V)

    def hair_disp(self, U, V, P):
        y = P[..., 1]
        below = 1 - smoothstep(1.40, 1.46, y)
        clumps = np.abs(fold_field(U, y, 14, 3, self.seed + 41))
        return 0.0060 * clumps * below + 0.0018 * fold_field(U, y, 10, 6, self.seed + 42) * (1 - below)

    def hair_micro(self, U, V, P):
        y = P[..., 1]
        return 0.0006 * np.sin(U * 2 * np.pi * 56 + 3 * perlin2(U * 8, y * 4, (8, None), self.seed + 43))

    def sleeve_disp(self, U, V, P):
        y = P[..., 1]
        return 0.0035 * fold_field(U, y, 4, 10, self.seed + 51, 0.3) * (1 - smoothstep(1.10, 1.22, y))

    def open_hand_micro(self, U, V, P):
        grooves = np.maximum.reduce([band(U, u, 0.012, 0.010) for u in (0.125, 0.25, 0.375, 0.625, 0.75, 0.875)])
        return -0.0012 * grooves * smoothstep(0.48, 0.58, V)

    def tail_disp(self, U, V, P):
        s = tail_s(V)
        du = np.abs(U - 0.5)
        taper = np.interp(s, _R_S, _R_R) / 0.16
        h = 0.0040 * taper * gauss(du, 0.07)                                                                # a crista do dorso
        return h - 0.0030 * taper * smoothstep(0.40, 0.48, du)                                              # o ventre achatado no chão

    def tail_micro(self, U, V, P):
        s = tail_s(V)
        return self.snake_relief(U, s, np.interp(s, _R_S, _R_R) / 0.16 * 0.5 + 0.5)

    # ---------- pintura ----------
    def wet_cloth(self, base, U, y, seed, period=8):
        """Pano encharcado: trama fina, manchas largas e escorridos na vertical."""
        drape = fbm2(U * period / 2, y * 3.0, 3, (period // 2, None), seed + 3)
        drips = perlin2(U * 32, y * 4.0, (32, None), seed + 5)
        return shade(base, 0.92 + 0.24 * drape + 0.10 * drips)

    def pale_skin(self, U, along, seed, period=6):
        """Pele lívida: cinzenta, com manchas frias."""
        blot = fbm2(U * period, along * 6, 3, (period, None), seed)
        col = shade(self.c['skin'], 0.97 + 0.07 * blot)
        return mix(col, self.c['skin_blue'], smoothstep(0.1, 0.6, fbm2(U * period, along * 4, 2, (period, None), seed + 9)) * 0.35)

    def scales(self, Ud, s, seed=0):
        """
        Pele da serpente. Ud = volta do corpo com o dorso em 0,5 (ventre em 0 e 1); s = metros ao longo
        do corpo. Dorso quase preto com escamas em losango e uma fileira de losangos grandes; ventre
        amarelado, com as placas atravessadas.
        """
        c = self.c
        du = np.abs(Ud - 0.5)
        edge, scute = scale_pattern(Ud, s)
        noise = fbm2(Ud * 8, s * 6, 3, (8, None), seed)
        dorsal = shade(c['scale'], 0.78 + 0.55 * (0.5 - edge) + 0.14 * noise)
        dorsal = mix(dorsal, c['scale_dark'], smoothstep(0.38, 0.48, edge) * 0.8)

        ph = np.abs(np.mod(s / 0.30, 1.0) - 0.5)
        d = du / 0.15 + ph / 0.5
        dorsal = mix(dorsal, c['scale_light'], band(d, 0.84, 0.09, 0.06) * 0.42)
        dorsal = mix(dorsal, c['scale_dark'], (1 - smoothstep(0.45, 0.72, d)) * 0.65)
        spot = ((du - 0.25) / 0.035) ** 2 + ((ph - 0.5) / 0.16) ** 2
        dorsal = mix(dorsal, c['scale_light'], (1 - smoothstep(0.5, 1.0, spot)) * 0.28)
        dorsal = mix(dorsal, c['hair_sheen'], band(du, 0.09, 0.02, 0.03) * 0.10)   # brilho de molhado

        belly = shade(c['belly'], 0.80 + 0.22 * scute + 0.08 * noise)
        belly = mix(belly, c['belly_line'], (1 - smoothstep(0.0, 0.16, scute)) * 0.8)
        # perto da cintura as placas ainda têm a cor da pele dela; o amarelo vem aos poucos
        pale = shade(c['skin'], 0.72 + 0.26 * scute + 0.06 * noise)
        pale = mix(pale, c['skin_dark'], (1 - smoothstep(0.0, 0.16, scute)) * 0.7)
        belly = mix(pale, belly, smoothstep(0.05, 0.85, s))
        belly = belly * (0.62 + 0.38 * smoothstep(0.36, 0.47, du))[..., None]
        return mix(dorsal, belly, smoothstep(0.34, 0.385, du))

    def dpaint_tail(self, U, V, P):
        s = tail_s(V)
        col = self.scales(U, s, 3)
        du = np.abs(U - 0.5)
        col = col * (1 - 0.25 * smoothstep(0.42, 0.5, du) * smoothstep(0.8, 1.1, s))[..., None]   # contato com o chão
        col = col * (1 - 0.30 * (1 - smoothstep(0.02, 0.16, s)))[..., None]                       # debaixo da barra
        return mix(col, self.c['scale_dark'], smoothstep(3.3, 3.6, s) * 0.5)

    def dpaint_torso(self, U, V, P):
        c = self.c
        y = P[..., 1]
        du = np.abs(U - 0.5)
        half, cloth, hem, snake = self.torso_layers(U, y)
        col = self.wet_cloth(c['kimono'], U, y, 11)
        underarm = np.maximum(band(U, 0.25, 0.06, 0.05), band(U, 0.75, 0.06, 0.05))
        col = col * (1 - 0.25 * underarm * smoothstep(0.94, 1.08, y) * (1 - smoothstep(1.20, 1.26, y)))[..., None]
        col = mix(col, c['kimono_dark'], (1 - smoothstep(0.88, 0.98, y)) * 0.35)                   # mais encharcado embaixo
        col = col * (1 - 0.30 * band(y, CORD_Y - 0.018, 0.010, 0.008))[..., None]                   # sombra do cordão

        skin = self.pale_skin(U, y, 17)
        skin = skin * (1 - 0.22 * band(du, 0.0, 0.006, 0.010) * smoothstep(0.95, 1.02, y) * (1 - smoothstep(1.12, 1.18, y)))[..., None]   # esterno
        clav = band(y, 1.228 + 0.10 * du, 0.004, 0.006) * smoothstep(0.012, 0.03, du)
        skin = mix(skin, c['skin_dark'], clav * 0.45)
        skin = mix(skin, c['skin_dark'], band(y, 1.262, 0.016, 0.014) * 0.45)                     # debaixo do queixo
        ribs = (0.5 + 0.5 * np.sin(y * 150)) ** 2 * band(y, 1.00, 0.06, 0.03) * smoothstep(0.008, 0.03, du)
        skin = mix(skin, c['skin_dark'], ribs * 0.22)
        skin = skin * (0.70 + 0.30 * smoothstep(0.0, 0.035, half - du))[..., None]                 # sombra da gola
        skin = skin * (0.86 + 0.14 * smoothstep(0.92, 1.20, y))[..., None]

        # Onde o pano acaba rasgado, a pele vira escama: a barriga clara na frente, o dorso escuro atrás
        snake_col = self.scales(np.mod(U + 0.5, 1.0), HIPS_Y - y, 3)
        body = mix(skin, snake_col, snake)
        body = body * (0.62 + 0.38 * (1 - smoothstep(hem - 0.05, hem, y)))[..., None]              # sombra da barra
        col = mix(body, col, cloth)
        return col * (1 - 0.35 * band(y, hem + 0.006, 0.004, 0.003) * cloth)[..., None]           # a borda esfiapada

    def dpaint_collar(self, U, V, P):
        y = P[..., 1]
        col = self.wet_cloth(self.c['kimono_trim'], U, y, 19, period=4)
        return mix(col, self.c['kimono_dark'], (1 - smoothstep(0.95, 1.10, y)) * 0.4)

    def dpaint_cord(self, U, V, P):
        return shade(self.c['cord'], 0.80 + 0.30 * (np.mod(U * 40 + P[..., 1] * 60, 1.0) > 0.5))

    def dpaint_skirt(self, U, V, P):
        """A barra do quimono: v = 0 na cintura, v = 1 nas pontas, rasgadas em tiras."""
        c = self.c
        y = P[..., 1]
        du = np.abs(U - 0.5)
        col = self.wet_cloth(c['kimono'], U, y, 31)
        col = mix(col, c['kimono_dark'], smoothstep(0.25, 1.0, V) * 0.65)
        rag = fbm2(U * 6, V * 0, 2, (6, None), 33)
        length = 0.38 + 0.62 * np.abs(np.sin(U * np.pi * 9 + 3.0 * rag)) ** 0.7
        length = length * (0.75 + 0.25 * smoothstep(0.1, 0.3, du))
        slits = smoothstep(0.55, 0.7, perlin2(U * 32, V * 1.5, (32, None), 35)) * smoothstep(0.35, 0.6, V)
        front = du < 0.035 + 0.075 * V                                             # aberta na frente
        col = mix(col, c['kimono_trim'], band(du, 0.035 + 0.075 * V + 0.02, 0.014, 0.006) * 0.8)
        return col, ((V < length) & (slits < 0.5) & ~front).astype(float)

    def dpaint_sleeve(self, U, V, P):
        c = self.c
        y = P[..., 1]
        col = self.wet_cloth(c['kimono'], U, y, 41, period=4)
        col = col * (1 - 0.18 * smoothstep(1.16, 1.26, y))[..., None]                               # sombra do cabelo no ombro
        col = mix(col, c['kimono_dark'], smoothstep(0.70, 1.0, V) * 0.45)
        tear = 0.90 + 0.10 * np.abs(np.sin(U * np.pi * 5 + 2.0 * perlin2(U * 4, V * 0, (4, None), 45)))
        return col, (V < tear).astype(float)

    def dpaint_forearm(self, U, V, P):
        c = self.c
        y = P[..., 1]
        skin = self.pale_skin(U, y, 45, period=4)
        veins = smoothstep(0.35, 0.6, perlin2(U * 8, y * 30, (8, None), 47))
        skin = mix(skin, c['skin_blue'] * 0.8, veins * 0.3)
        return skin * (0.65 + 0.35 * (1 - smoothstep(SLEEVE_END - 0.05, SLEEVE_END + 0.01, y)))[..., None]   # sombra da manga

    def dpaint_hand(self, U, V, P):
        c = self.c
        skin = self.pale_skin(U, V * 0.1, 51, period=4)
        fingers = np.maximum.reduce([band(U, u, 0.012, 0.010) for u in (0.125, 0.25, 0.375, 0.625, 0.75, 0.875)])
        skin = mix(skin, c['skin_dark'] * 0.7, fingers * smoothstep(0.48, 0.58, V) * 0.85)
        skin = mix(skin, c['skin_dark'], smoothstep(0.55, 1.0, V) * 0.35)                          # pontas arroxeadas
        return mix(skin, srgb('#22262a'), smoothstep(0.90, 0.96, V) * (1 - fingers) * 0.9)       # unhas escuras

    def dpaint_thumb(self, U, V, P):
        skin = self.pale_skin(U, V * 0.1, 53, period=3)
        return mix(skin, srgb('#22262a'), smoothstep(0.80, 0.95, V) * 0.8)

    def dpaint_head(self, U, V, P):
        c = self.c
        y = P[..., 1]
        d = U - 0.5
        du = np.abs(d)
        col = self.pale_skin(U, y, 61, period=8)
        col = col * (1 - 0.30 * smoothstep(0.09, 0.24, du))[..., None]

        # Olheiras fundas, maçãs do rosto magras
        socket = np.exp(-(((du - EYE_UD) / 0.048) ** 2) - (((y - EYE_Y - 0.002) / 0.021) ** 2))
        col = mix(col, c['socket'], socket * 0.75)
        hollow = np.exp(-(((du - 0.115) / 0.035) ** 2) - (((y - 1.334) / 0.026) ** 2))
        col = mix(col, c['skin_dark'], hollow * 0.45)
        brow = band(y, EYE_Y + 0.0155 - 0.06 * np.abs(du - EYE_UD), 0.0035, 0.004) * band(du, EYE_UD, 0.04, 0.02)
        col = mix(col, c['socket'], brow * 0.5)                                      # arcada, sem sobrancelha

        # Narinas e a sombra debaixo do nariz (o nariz em si é relevo)
        nostril = gauss(du - 0.020, 0.008) * gauss(y - 1.345, 0.0032)
        col = mix(col, srgb('#1c1a1d'), smoothstep(0.4, 0.8, nostril) * 0.85)
        col = col * (1 - 0.20 * np.exp(-((du / 0.03) ** 2) - (((y - 1.339) / 0.005) ** 2)))[..., None]

        # Boca fina e larga, de cantos caídos
        mouth_y = 1.3240 - 0.07 * np.maximum(du - 0.035, 0)
        wide = 1 - smoothstep(0.052, 0.060, du)
        col = mix(col, c['lip'], band(y, mouth_y, 0.0045, 0.003) * (1 - smoothstep(0.030, 0.046, du)) * 0.40)
        col = mix(col, srgb('#17110f'), band(y, mouth_y, 0.0013, 0.0012) * wide)
        col = col * (1 - 0.18 * np.exp(-((du / 0.035) ** 2) - (((y - 1.308) / 0.006) ** 2)))[..., None]

        # Olhos de cobra: amarelos, pupila em fenda, sem brilho amigo
        for s in (-1, 1):
            cu = 0.5 + s * EYE_UD
            eu = (U - cu) / 0.0275
            ey = (y - EYE_Y) / 0.0070
            ey = ey - 0.22 * eu * s  # canto de fora um pouco mais alto
            e = eu ** 2 + ey ** 2
            col = mix(col, srgb('#120e0d'), 1 - smoothstep(1.0, 1.7, e))
            ball = shade(c['eye'], 1 - 0.45 * np.clip(e, 0, 1))
            glow = ((U - cu) / 0.012) ** 2 + ((y - EYE_Y) / 0.0065) ** 2
            ball = mix(ball, c['eye_light'], (1 - smoothstep(0.2, 1.0, glow)) * 0.55)
            ball = ball * (1 - 0.45 * smoothstep(0.25, 0.9, ey))[..., None]      # sombra da pálpebra
            col = mix(col, ball, 1 - smoothstep(0.82, 1.0, e))
            slit = ((U - cu) / 0.0048) ** 2 + ((y - EYE_Y) / 0.0068) ** 2
            col = mix(col, srgb('#050404'), (1 - smoothstep(0.7, 1.0, slit)) * (e < 1.0))

        # Pescoço e debaixo do queixo
        col = col * (1 - 0.40 * (1 - smoothstep(1.285, 1.312, y)))[..., None]

        # Raiz do cabelo e mechas molhadas coladas na testa e nas têmporas
        hair = shade(c['hair'], 0.9 + 0.5 * perlin2(U * 64, y * 30, (64, None), 63))
        scalp = self.hair_mask(U, y + FACE_DY)
        for u_line, y_end, width in ((0.5 - 0.020, 1.398, 0.0030), (0.5 + 0.050, 1.352, 0.0030), (0.5 - 0.105, 1.335, 0.005),
                                     (0.5 + 0.118, 1.318, 0.005), (0.5 + 0.014, 1.425, 0.0028), (0.5 + 0.082, 1.33, 0.0030)):
            wob = 0.006 * perlin2(y * 40, U * 0 + u_line * 50, seed=67)
            lock = band(U, u_line + wob, width, 0.002) * smoothstep(y_end, y_end + 0.03, y)
            scalp = np.maximum(scalp, lock)
        return mix(col, hair, scalp)

    def dpaint_hair(self, U, V, P):
        """Cabelo liso e encharcado: v = 0 no alto da cabeça. Devolve (cor, alfa)."""
        c = self.c
        y = P[..., 1]
        d = U - 0.5
        du = np.abs(d)
        strands = perlin2(U * 48, V * 2.5, (48, None), 71)
        col = shade(c['hair'], 0.75 + 0.9 * np.clip(strands, -0.5, 1))
        sheen = band(y, 1.445 + 0.012 * perlin2(U * 12, V * 0, (12, None), 72), 0.016, 0.014) + 0.6 * band(y, 1.13, 0.03, 0.03)
        col = mix(col, c['hair_sheen'], np.clip(sheen, 0, 1) * smoothstep(-0.1, 0.5, strands) * 0.55)

        rag = perlin2(U * 12, V * 0, (12, None), 73)
        tooth = np.abs(np.sin(U * np.pi * 13 + 2.5 * rag)) ** 0.8
        end_back = 0.86 + 0.11 * tooth          # o véu das costas vai até a cintura
        end_front = 0.99 + 0.13 * tooth         # as mechas da frente, até debaixo do peito
        end_side = 1.205 + 0.04 * tooth         # nos ombros o cabelo se abre
        back = (du > 0.355) & (y > end_back)
        front = (du > 0.050) & (du < 0.165) & (y > end_front)
        upper = y > end_side

        # O rosto: uma abertura em ogiva, mais fechada do lado direito dela (cobre meio olho)
        wob = 0.007 * perlin2(y * 25, U * 0, seed=75)
        left = np.where(y > 1.29, -0.066, -0.050) + wob
        right = np.where(y > 1.29, 0.104, 0.050) + wob
        arch = 1.468 - 0.95 * np.abs(d - 0.018)
        window = (d > left) & (d < right) & (y < arch)
        w2 = 0.010 * perlin2(y * 15, U * 0 + 1.2, seed=77)
        loose = (np.abs(d - 0.030 - w2) < 0.007) & (y > 1.345)                     # um fio solto atravessando o rosto

        alpha = (upper | back | front) & (~window | loose)
        thin = smoothstep(0.45, 0.7, perlin2(U * 48, V * 1.5, (48, None), 79))
        near_end = np.where(du > 0.355, y < end_back + 0.10, y < end_front + 0.08) & (y < 1.18)
        alpha &= ~(near_end & (thin > 0.5))                                          # as pontas se desfazem em fios
        return col, alpha.astype(float)

    # ---------- montagem ----------
    def surfaces(self):
        s = self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 20, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.004)
        rows = [1.260, 1.286, 1.310, 1.326, 1.345, 1.355, 1.367, 1.379, 1.388, 1.398, 1.409, 1.424, 1.446, 1.468, 1.492, 1.505]
        head.v_rows = np.array([head.v_at(y) for y in rows])
        tail_rows = np.interp(np.linspace(0.0, TAIL_LENGTH, 35), TAIL_S, TAIL_V)
        center = [
            Surface(self.TORSO, R['torso'], 20, 15, disp=self.torso_disp, micro=self.torso_micro),
            Surface(self.CORD, R['cord'], 18, 2, micro=self.rope_micro, lip_start=(0.003, 0.002), lip_end=(0.003, 0.002)),
            Surface(self.SKIRT, R['skirt'], 18, 4, disp=self.skirt_disp, micro=self.cloth_micro(s + 32, girth=0.9)),
            head,
            Surface(self.HAIR, R['hair'], 20, 17, disp=self.hair_disp, micro=self.hair_micro, cap_start=True),
            Surface(self.TAIL, R['tail'], 16, v_rows=tail_rows, disp=self.tail_disp, micro=self.tail_micro, cap_end=True),
        ]
        limbs = [
            Surface(self.COLLAR, R['collar'], 4, 9, micro=self.cloth_micro(s + 9, 0.6, girth=0.05), cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 10, 9, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.3), cap_start=True),
            Surface(self.FOREARM, R['forearm'], 6, 4),
            Surface(self.HAND, R['hand'], 8, 6, micro=self.open_hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 3, cap_start=True, cap_end=0.003),
        ]
        return center, limbs

    def painters(self):
        return {
            'tail': self.dpaint_tail, 'head': self.dpaint_head, 'hair': self.dpaint_hair, 'torso': self.dpaint_torso,
            'skirt': self.dpaint_skirt, 'sleeve': self.dpaint_sleeve, 'forearm': self.dpaint_forearm, 'hand': self.dpaint_hand,
            'thumb': self.dpaint_thumb, 'collar': self.dpaint_collar, 'cord': self.dpaint_cord,
        }

    def closeups(self):
        return [('face', 1.385, 0.34), ('torso', 1.06, 0.60), ('hands', 0.78, 0.50), ('waist', 0.70, 0.80)]

    def fill(self):
        return self.c['kimono']

    def measures(self, top):
        return {
            'height': round(top, 3), 'tailLength': TAIL_LENGTH, 'tailSpacing': TAIL_SPACING, 'tailFirst': TAIL_FIRST,
            'tailRadius': 0.16, 'hips': HIPS_Y, 'eyes': EYE_Y,
        }

    def extra_sheets(self, arm_obj, prefix):
        """A serpente inteira: de lado e de 3/4 em descanso; de cima e de 3/4 ondulando."""
        far = ARC_R + TAIL_LENGTH - ARC_LEN
        mid = (0.0, (far - 0.7) / 2, 0.45)          # Blender: y = -z do jogo, z = y do jogo
        size = far + 1.3
        tiles = [dict(az=90, el=4, center=mid, size=size), dict(az=-35, el=22, center=mid, size=size)]
        posed = [dict(az=90, el=80, center=mid, size=size), dict(az=140, el=18, center=mid, size=size)]
        out = os.path.join(character.ROOT, 'docs', 'previews')
        for pose, group, suffix in ((self.relaxed, tiles, 'body'), (POSE, posed, 'body-pose')):
            detailed.set_pose(arm_obj, pose)
            preview.render_grid(os.path.join(out, f'{prefix}-{suffix}.png'), group, cols=2, res=(640, 360))
        detailed.set_pose(arm_obj, {})

def mix1(a, b, t):
    """Mistura de escalares (mix() é para cores)."""
    return a + (b - a) * t


NureOnna().finish(clay='--clay' in sys.argv)
