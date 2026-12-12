"""
Ninja Kawauso, soldado do daimyo (inimigo). Visual retrô realista (era PS2): homem de 1,70 m, magro,
proporções reais. Roupa de shinobi castanho-acinzentada, quase carvão (o índigo é da Nagi): casaco
curto de gola cruzada, capuz com uma gola caída sobre os ombros, calça folgada presa por faixas
enroladas nas canelas, faixas nos antebraços e no dorso das mãos, tabi escuro com sandálias de palha
e faixa de cintura ocre-escura com o nó e as pontas na frente do quadril esquerdo.

A marca do clã é a MÁSCARA DE LONTRA: madeira laqueada cor de marfim envelhecido, focinho curto e largo,
nariz escuro, bigodes entalhados e pintados, duas orelhinhas redondas no alto e os buracos fundos dos
olhos. Um cordão ocre a prende ao capuz, com o nó na nuca. Um tantō na bainha vai atravessado na parte
de trás da cintura, preso a `hips`.

Versão detalhada (o mesmo padrão dos aldeões, lib/villager.py): cada peça é uma superfície paramétrica,
com o relevo grande na malha e o fino num normal map de 512 px; cor de 512 px com oclusão assada.

Rodar:  blender -b -P tools/blender/build-kawauso.py
Gera:   assets-src/kawauso.blend, assets-src/textures/kawauso.png e kawauso-normal.png,
        docs/previews/kawauso*.png, frontend/public/assets/models/kawauso.glb,
        frontend/src/data/kawauso-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-kawauso.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dele), y = cima, z = frente dele. Metros.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import character  # noqa: E402
from lib.mesh import ring, ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, fbm2, fold_field, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import RELAXED, DetailedVillager, cell, face_dense, flat, gauss, shade  # noqa: E402

AX = 0.176  # centro do braço esquerdo
LX = 0.092  # centro da perna esquerda
HZ = 0.010  # a cabeça fica um pouco à frente do pescoço
UP = (0, 1, 0)

# ---------- esqueleto (o mesmo da versão anterior: o jogo depende dele) ----------
BONES = character.mirror_bones([
    ('hips', None, (0, 0.955, 0)),
    ('spine', 'hips', (0, 1.04, 0)),
    ('chest', 'spine', (0, 1.19, 0)),
    ('neck', 'chest', (0, 1.455, 0)),
    ('head', 'neck', (0, 1.515, 0)),
    ('upperArm_L', 'chest', (AX, 1.40, 0)),
    ('forearm_L', 'upperArm_L', (AX, 1.115, 0)),
    ('hand_L', 'forearm_L', (AX, 0.855, 0)),
    ('thigh_L', 'hips', (LX, 0.915, 0)),
    ('shin_L', 'thigh_L', (LX, 0.49, 0)),
    ('foot_L', 'shin_L', (LX, 0.075, 0)),
])

# ---------- atlas 512 px, em células de 32 px ----------
RECTS = {
    'torso': cell(0, 8, 8, 16),
    'hood': cell(8, 12, 16, 16),
    'mask': cell(8, 8, 16, 12),       # a máscara é o que se lê de longe
    'pants': cell(0, 0, 3, 8),
    'shin': cell(3, 0, 5, 8),
    'sleeve': cell(5, 4, 8, 8),
    'forearm': cell(5, 0, 7, 4),
    'hand': cell(7, 0, 9, 4),
    'thumb': cell(9, 0, 10, 2),
    'foot': cell(8, 4, 11, 8),
    'sole': cell(11, 4, 13, 8),
    'cowl': cell(13, 4, 16, 8),
    'obi': cell(10, 2, 16, 4),
    'tanto': cell(10, 0, 12, 2),
    'cord': cell(12, 0, 13, 2),
    'tie': cell(13, 0, 14, 2),
    'ear': cell(14, 0, 15, 2),
}

# ---------- cores ----------
COLORS = {
    'kosode': srgb('#40382f'),       # castanho-acinzentado, quase carvão (fundo do atlas)
    'cloth': srgb('#40382f'),
    'cloth_dark': srgb('#2a2520'),
    'trim': srgb('#5a4f41'),
    'under': srgb('#16130f'),
    'wrap': srgb('#786d5a'),         # faixas de linho cru, sujo
    'obi': srgb('#8f6a2a'),          # ocre-escuro
    'obi_dark': srgb('#5c431a'),
    'skin': srgb('#c79a74'),
    'skin_dark': srgb('#7a5640'),
    'straw': srgb('#8c7a54'),
    'ivory': srgb('#dccfae'),        # a laca da máscara
    'ivory_old': srgb('#a48d63'),
    'fur': srgb('#7d5c3c'),          # o alto da cabeça da lontra, pintado
    'lacquer': srgb('#2b1b12'),
    'hole': srgb('#070504'),
    'red': srgb('#7c2f22'),
    'iron': srgb('#2b2b30'),
    'wood': srgb('#3a2616'),
}

SLEEVE_END = 1.025
PANTS_END = 0.372
TABI_TOP = 0.100
OBI_BOTTOM, OBI_TOP = 0.974, 1.086
HEM = 0.845
MASK_Y = 1.575
MASK_RX, MASK_RY = 0.081, 0.076   # mais larga que alta: a cara chata da lontra
EYE_X, EYE_Y = 0.033, 1.603
CORD_Y = 1.612                    # o cordão que prende a máscara ao capuz


def wrapped_distance(U, u_line):
    return np.abs(np.mod(U - u_line + 0.5, 1.0) - 0.5)


def wrap_phase(U, y, turns):
    """Fase (0 a 1) de cada volta de uma faixa enrolada em espiral; a borda de cada volta fica em 0."""
    return np.mod(y * turns + U, 1.0)


def tanto_rings():
    """Tantō atravessado atrás da cintura: cabo para o lado direito dele, ponta para o quadril esquerdo."""
    pommel = Vector((-0.195, 1.100, -0.120))
    tip = Vector((0.145, 0.948, -0.140))
    d = (tip - pommel).normalized()
    back = Vector((0, 0, -1))
    side = d.cross(back).normalized()
    w = {'hips': 1}

    def at(dist, rx, rz):
        return ring(pommel + d * dist, rx, rz, w, u_axis=side, f_axis=back)

    return [
        at(0.000, 0.012, 0.010),   # pomo
        at(0.006, 0.016, 0.013),
        at(0.012, 0.018, 0.014),
        at(0.122, 0.017, 0.013),   # fim do cabo
        at(0.125, 0.030, 0.023),   # guarda
        at(0.135, 0.030, 0.023),
        at(0.138, 0.022, 0.015),   # boca da bainha
        at(0.330, 0.020, 0.013),
        at(0.360, 0.015, 0.010),
        at(0.374, 0.008, 0.006),   # ponta
    ]


class Kawauso(DetailedVillager):
    lx = LX
    relaxed = RELAXED
    test_poses = [
        character.walk_pose(),
        # passo de ninja: baixo, joelhos dobrados, tronco para a frente
        {'spine': (16, 0, 0), 'chest': (6, 0, 0), 'thigh_L': (-55, 0, 0), 'shin_L': (75, 0, 0), 'thigh_R': (12, 0, 0),
         'shin_R': (50, 0, 0), 'upperArm_L': (-25, 0, 8), 'upperArm_R': (20, 0, -8), 'forearm_L': (-45, 0, 0),
         'forearm_R': (-30, 0, 0), 'head': (-10, 0, 0)},
        # agachado, olhando para o lado
        {'thigh_L': (-95, 0, 10), 'shin_L': (120, 0, 0), 'thigh_R': (-60, 0, -10), 'shin_R': (130, 0, 0),
         'spine': (20, 0, 0), 'upperArm_L': (-45, 0, 6), 'upperArm_R': (-30, 0, -6), 'forearm_L': (-50, 0, 0),
         'forearm_R': (-60, 0, 0), 'neck': (0, 25, 0), 'head': (0, 45, 0)},
    ]

    def __init__(self):
        super().__init__('kawauso', scale=1.0, shoulders=AX / 0.186, hips=1.0, limbs=1.0, woman=False, colors=COLORS, seed=300)
        self.rects = dict(RECTS)
        self.mask_vs = ring_vs(self.MASK)

    def bones(self):
        return BONES

    # ---------- anéis ----------
    def _rings(self):
        r, ax, lx, sk = self.ring, self.ax, LX, self.skirt
        self.TORSO = [
            r((0, 0.845, 0.004), 0.178, 0.124, sk(0.6), rz_back=0.130),
            r((0, 0.900, 0.004), 0.170, 0.119, sk(0.35), rz_back=0.127),
            r((0, 0.975, 0.002), 0.152, 0.108, {'hips': 1}, rz_back=0.114),
            r((0, 1.030, 0.000), 0.136, 0.099, {'hips': 0.5, 'spine': 0.5}, rz_back=0.097),
            r((0, 1.092, 0.000), 0.132, 0.097, {'spine': 1}, rz_back=0.093),
            r((0, 1.187, 0.004), 0.146, 0.112, {'spine': 0.4, 'chest': 0.6}, rz_back=0.102),
            r((0, 1.293, 0.006), 0.160, 0.120, {'chest': 1}, rz_back=0.108),
            r((0, 1.378, 0.004), 0.156, 0.106, {'chest': 1}, rz_back=0.106),
            r((0, 1.426, 0.000), 0.124, 0.084, {'chest': 1}, rz_back=0.090),
            r((0, 1.458, 0.000), 0.060, 0.060, {'chest': 0.5, 'neck': 0.5}, rz_back=0.062),
        ]

        # Faixa de cintura, por fora do casaco; o nó e as duas pontas na frente do quadril esquerdo
        w = {'hips': 0.5, 'spine': 0.5}
        self.OBI = [self.around_torso(y, 0.007, w) for y in (OBI_BOTTOM, (OBI_BOTTOM + OBI_TOP) / 2, OBI_TOP)]
        hips = {'hips': 1}
        self.OBI_KNOT = self.tube([self.on_torso(12, 1.034, 0.013), self.on_torso(25, 1.030, 0.024), self.on_torso(38, 1.034, 0.013)],
                                  [0.014, 0.021, 0.014], hips, flat=[0.008, 0.012, 0.008])
        hang = [{'hips': 1}, {'hips': 1}, {'hips': 0.75, 'thigh_L': 0.25}, {'hips': 0.55, 'thigh_L': 0.45}]
        self.OBI_TAILS = [
            self.tube([self.on_torso(21, 1.018, 0.024), self.on_torso(20, 0.960, 0.016), self.on_torso(19, 0.905, 0.014),
                       self.on_torso(18, 0.862, 0.014)], [0.010, 0.012, 0.013, 0.013], hang, flat=0.0035),
            self.tube([self.on_torso(31, 1.018, 0.024), self.on_torso(35, 0.968, 0.016), self.on_torso(38, 0.928, 0.014)],
                      [0.009, 0.011, 0.012], hang[:3], flat=0.0035),
        ]

        # Calça folgada (karusan) até a canela; dela para baixo, a canela enrolada em faixas e o tabi
        self.PANTS = [
            r((lx, 0.955, 0.000), 0.070, 0.084, {'thigh_L': 1}),                   # some dentro do casaco
            r((lx, 0.850, 0.000), 0.078, 0.096, {'thigh_L': 1}),
            r((lx, 0.700, 0.002), 0.084, 0.096, {'thigh_L': 1}),
            r((lx, 0.565, 0.004), 0.080, 0.088, {'thigh_L': 0.75, 'shin_L': 0.25}),
            r((lx, 0.490, 0.006), 0.073, 0.083, {'thigh_L': 0.5, 'shin_L': 0.5}, rz_back=0.077),
            r((lx, 0.425, 0.004), 0.075, 0.081, {'thigh_L': 0.2, 'shin_L': 0.8}),
            r((lx, 0.388, 0.002), 0.073, 0.079, {'shin_L': 1}),
            r((lx, PANTS_END, 0.000), 0.062, 0.066, {'shin_L': 1}),                # a barra presa pela faixa
        ]
        self.SHIN = [
            r((lx, 0.430, 0.000), 0.048, 0.050, {'shin_L': 1}),                    # dentro da calça
            r((lx, 0.356, 0.000), 0.055, 0.057, {'shin_L': 1}, rz_back=0.061),
            r((lx, 0.245, -0.004), 0.052, 0.050, {'shin_L': 1}, rz_back=0.066),    # panturrilha
            r((lx, 0.128, 0.000), 0.040, 0.042, {'shin_L': 1}),
            r((lx, 0.075, 0.002), 0.037, 0.043, {'shin_L': 0.5, 'foot_L': 0.5}),
        ]

        # Pé no tabi (dedão separado) e sandália de palha
        fw = {'foot_L': 1}
        fr = lambda y, z, rx, top, bottom: r((lx, y, z), rx, top, fw, rz_back=bottom, f_axis=UP)  # noqa: E731
        self.FOOT = [
            fr(0.040, -0.066, 0.017, 0.021, 0.021), fr(0.049, -0.049, 0.031, 0.041, 0.035), fr(0.051, -0.016, 0.037, 0.055, 0.038),
            fr(0.045, 0.031, 0.041, 0.042, 0.032), fr(0.039, 0.082, 0.046, 0.031, 0.026), fr(0.033, 0.128, 0.049, 0.025, 0.020),
            fr(0.028, 0.164, 0.045, 0.020, 0.015), fr(0.025, 0.186, 0.031, 0.014, 0.012),
        ]
        sr = lambda z, rx: r((lx, 0.0065, z), rx, 0.0065, fw, f_axis=UP, power=0.4)  # noqa: E731
        self.SOLE = [sr(-0.072, 0.022), sr(-0.060, 0.035), sr(-0.020, 0.041), sr(0.040, 0.046), sr(0.122, 0.054), sr(0.172, 0.050),
                     sr(0.194, 0.035), sr(0.202, 0.018)]
        post = (lx - 0.012, 0.046, 0.153)
        self.STRAPS = [
            self.tube([post, (lx + 0.012, 0.067, 0.114), (lx + 0.038, 0.063, 0.071), (lx + 0.048, 0.031, 0.030), (lx + 0.047, 0.010, 0.016)],
                      [0.0050, 0.0055, 0.0055, 0.0055, 0.0050], fw, ref=UP),
            self.tube([post, (lx - 0.028, 0.065, 0.114), (lx - 0.040, 0.063, 0.071), (lx - 0.044, 0.031, 0.030), (lx - 0.042, 0.010, 0.016)],
                      [0.0050, 0.0055, 0.0055, 0.0055, 0.0050], fw, ref=UP),
        ]

        # Manga justa até o meio do antebraço; dela para baixo, o antebraço enrolado em faixas
        self.SLEEVE = [
            r((ax - 0.046, 1.420, 0), 0.012, 0.018, {'chest': 0.7, 'upperArm_L': 0.3}),
            r((ax - 0.030, 1.410, 0), 0.032, 0.042, {'chest': 0.5, 'upperArm_L': 0.5}),
            r((ax - 0.012, 1.386, 0), 0.046, 0.054, {'chest': 0.2, 'upperArm_L': 0.8}),
            r((ax - 0.002, 1.340, 0), 0.050, 0.057, {'upperArm_L': 1}),
            r((ax, 1.235, 0), 0.046, 0.052, {'upperArm_L': 1}),
            r((ax, 1.142, 0), 0.043, 0.047, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
            r((ax, 1.115, 0), 0.042, 0.045, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
            r((ax, 1.083, 0), 0.043, 0.046, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
            r((ax, SLEEVE_END, 0), 0.044, 0.046, {'forearm_L': 1}),                # boca da manga
        ]
        self.FOREARM = [
            r((ax, 1.080, 0), 0.033, 0.035, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
            r((ax, 1.010, 0), 0.036, 0.038, {'forearm_L': 1}),
            r((ax, 0.915, 0), 0.031, 0.033, {'forearm_L': 1}),
            r((ax, 0.855, 0), 0.027, 0.030, {'forearm_L': 0.5, 'hand_L': 0.5}),
        ]

        # Punho fechado, com o polegar por cima dos dedos (o mesmo dos aldeões, na altura da mão dele)
        hd = {'hand_L': 1}
        dy = -0.015
        self.HAND = [
            r((ax, 0.872 + dy, 0.000), 0.025, 0.030, hd),
            r((ax, 0.842 + dy, 0.006), 0.026, 0.039, hd),
            r((ax, 0.812 + dy, 0.010), 0.028, 0.043, hd),
            r((ax, 0.776 + dy, 0.010), 0.027, 0.041, hd),
            r((ax, 0.756 + dy, 0.010), 0.016, 0.028, hd),
        ]
        self.THUMB = self.tube([(ax - 0.003, 0.850 + dy, 0.024), (ax - 0.009, 0.828 + dy, 0.044), (ax - 0.016, 0.803 + dy, 0.050),
                                (ax - 0.022, 0.784 + dy, 0.042)], [0.0135, 0.0120, 0.0105, 0.0070], hd, ref=(1, 0, 0))

        # Capuz: a cabeça inteira é o pano, a máscara vai por cima
        self.HEAD = [
            r((0, 1.440, 0.000), 0.056, 0.059, {'neck': 1}),
            r((0, 1.483, HZ * 0.5), 0.065, 0.071, {'neck': 0.5, 'head': 0.5}, rz_back=0.069),
            r((0, 1.509, HZ), 0.073, 0.089, {'head': 1}, rz_back=0.084),
            r((0, 1.541, HZ), 0.079, 0.095, {'head': 1}, rz_back=0.096),
            r((0, 1.578, HZ), 0.083, 0.095, {'head': 1}, rz_back=0.105),
            r((0, 1.615, HZ), 0.085, 0.097, {'head': 1}, rz_back=0.107),
            r((0, 1.652, HZ), 0.079, 0.091, {'head': 1}, rz_back=0.099),
            r((0, 1.680, HZ), 0.058, 0.064, {'head': 1}, rz_back=0.070),
            r((0, 1.696, HZ), 0.028, 0.031, {'head': 1}, rz_back=0.034),
        ]
        hw = {'head': 1}
        zb = HZ - 0.106
        self.HOOD_KNOT = self.tube([(-0.020, CORD_Y - 0.004, zb + 0.002), (0, CORD_Y - 0.006, zb - 0.010), (0.020, CORD_Y - 0.004, zb + 0.002)],
                                   [0.008, 0.012, 0.008], hw, flat=[0.006, 0.009, 0.006], ref=(0, 0, -1))
        self.HOOD_TAIL = self.tube([(0.004, CORD_Y - 0.012, zb - 0.010), (0.008, 1.584, zb - 0.004), (0.011, 1.566, zb + 0.004)],
                                   [0.006, 0.007, 0.007], hw, flat=0.0025, ref=(0, 0, -1))

        # Gola do capuz caída sobre os ombros: mais alta dos lados, para passar por cima do ombro
        nw = {'neck': 1}
        self.COWL = [
            r((0, 1.505, 0.004), 0.075, 0.085, nw, rz_back=0.083),
            r((0, 1.482, 0.004), 0.108, 0.101, {'chest': 0.4, 'neck': 0.6}, rz_back=0.100),
            r((0, 1.462, 0.004), 0.150, 0.112, {'chest': 1}, rz_back=0.112),
            r((0, 1.436, 0.004), 0.192, 0.122, {'chest': 1}, rz_back=0.122),
            r((0, 1.412, 0.004), 0.214, 0.128, {'chest': 1}, rz_back=0.128),
        ]

        # A máscara: anéis de trás para a frente (o loft anda em +z). Do 2º ao 3º anel fica a placa do
        # rosto, onde estão os olhos; do 3º em diante, o focinho; o último anel é o nariz.
        self.MASK = [
            r((0, MASK_Y, 0.082), 0.060, 0.060, hw, f_axis=UP),
            r((0, MASK_Y, 0.102), MASK_RX, MASK_RY, hw, f_axis=UP),
            r((0, MASK_Y - 0.001, 0.115), 0.073, 0.067, hw, f_axis=UP),
            r((0, MASK_Y - 0.008, 0.124), 0.064, 0.050, hw, f_axis=UP),
            r((0, 1.551, 0.132), 0.058, 0.035, hw, f_axis=UP),
            r((0, 1.549, 0.158), 0.049, 0.029, hw, f_axis=UP),
            r((0, 1.556, 0.170), 0.026, 0.017, hw, f_axis=UP),
        ]
        # Orelhas pequenas e redondas, nos cantos de cima
        self.EAR = [
            r((0.060, 1.622, 0.084), 0.012, 0.012, hw, f_axis=UP),
            r((0.067, 1.630, 0.100), 0.019, 0.018, hw, f_axis=UP),
            r((0.068, 1.632, 0.108), 0.015, 0.014, hw, f_axis=UP),
            r((0.068, 1.632, 0.112), 0.006, 0.006, hw, f_axis=UP),
        ]
        self.TANTO = tanto_rings()

    def cowl_offset(self, U, V, P):
        """A frente e as costas da gola descem; os lados ficam sobre os ombros."""
        drop = 0.070 * np.cos(2 * np.pi * (U - 0.5)) ** 2 * V ** 1.2
        out = np.zeros(P.shape)
        out[..., 1] = -drop
        return out

    # ---------- casaco ----------
    def lap_u(self, y):
        """Onde corre a borda da aba de cima do casaco (o lado esquerdo dele passa por cima)."""
        upper = 0.455 + 0.130 * np.clip((y - 1.06) / 0.39, 0, 1)
        lower = 0.470 - 0.015 * np.clip((0.985 - y) / 0.14, 0, 1)
        return np.where(y > OBI_BOTTOM, upper, lower)

    def opening(self, U, y):
        """O V do casaco, aberto sobre a malha escura de baixo."""
        lap2 = 0.53 - 0.115 * (y - 1.145) / 0.31
        return (U > lap2) & (U < self.lap_u(y)) & (y > 1.212)

    def torso_disp(self, U, V, P):
        s = self.seed
        y = P[..., 1]
        h = 0.0055 * gauss(y - (OBI_TOP + 0.030), 0.024) * (0.6 + 0.4 * fold_field(U, y, 5, 6, s + 1))     # pano solto sobre a faixa
        h = h + 0.0045 * gauss(y - (OBI_BOTTOM - 0.022), 0.018) * (0.6 + 0.4 * fold_field(U, y, 6, 6, s + 9))  # e sob ela
        h = h + 0.0050 * fold_field(U, y, 6, 5, s + 2) * (1 - smoothstep(0.88, OBI_BOTTOM, y))             # abas do casaco
        side = gauss(np.abs(U - 0.5) - 0.25, 0.06)
        h = h + 0.0040 * fold_field(U, y, 4, 22, s + 3, 0.6) * side * gauss(y - 1.30, 0.07)                 # axilas
        h = h + 0.0025 * fold_field(U, y, 5, 14, s + 4, 0.4) * gauss(y - 1.17, 0.08)                        # tronco
        return h

    def torso_micro(self, U, V, P):
        s = self.seed
        y = P[..., 1]
        lap = self.lap_u(y)
        d = U - lap
        upper = (y > OBI_BOTTOM - 0.01) & (y < 1.452)
        lower = y < OBI_BOTTOM + 0.01
        over = smoothstep(-0.004, 0.004, d) * (1 - smoothstep(0.03, 0.12, d))
        edge = band(d, 0.010, 0.010, 0.003)
        h = self.cloth_micro(s + 5, girth=0.9)(U, V, P)
        h = h + (0.0016 * over + 0.0012 * edge) * (upper | lower)
        h = h + 0.0010 * (1 - smoothstep(HEM + 0.010, HEM + 0.016, y))                                   # barra dobrada
        return np.where(self.opening(U, y), h * 0.4 - 0.0016, h)

    # ---------- calça, faixas, tabi ----------
    def pants_disp(self, U, V, P):
        s = self.seed
        y = P[..., 1]
        h = 0.0065 * fold_field(U, y, 4, 7, s + 41, 0.3) * smoothstep(0.42, 0.62, y)                        # pano folgado
        h = h + 0.0040 * fold_field(U, y, 3, 28, s + 42, 0.5) * gauss(y - 0.49, 0.05)                       # joelho
        h = h + 0.0050 * fold_field(U, y, 9, 30, s + 43) * gauss(y - 0.395, 0.025)                          # franzido na faixa
        return h

    def shin_micro(self, U, V, P):
        y = P[..., 1]
        f = wrap_phase(U, y, 30.0)
        wraps = 0.0016 * f - 0.0008 * (1 - smoothstep(0.0, 0.10, f))
        top = band(y, PANTS_END - 0.006, 0.006, 0.002)                                                   # a amarra da barra
        tabi = 1 - smoothstep(TABI_TOP - 0.003, TABI_TOP + 0.003, y)
        cloth = self.cloth_micro(self.seed + 44, 0.6, girth=0.3)(U, V, P)
        return (1 - tabi) * (wraps + 0.0012 * top) + cloth + 0.0010 * band(y, TABI_TOP, 0.004, 0.002)

    def forearm_micro(self, U, V, P):
        y = P[..., 1]
        f = wrap_phase(U, y, 36.0)
        return 0.0014 * f - 0.0007 * (1 - smoothstep(0.0, 0.10, f)) + self.cloth_micro(self.seed + 54, 0.5, girth=0.2)(U, V, P)

    def hand_micro(self, U, V, P):
        f = wrap_phase(U, V * 0.12, 30.0)
        wrapped = 1 - smoothstep(0.40, 0.46, V)
        return super().hand_micro(U, V, P) * (1 - wrapped) + wrapped * (0.0012 * f - 0.0006 * (1 - smoothstep(0.0, 0.1, f)))

    def foot_micro(self, U, V, P):
        return super().foot_micro(U, V, P) * 0.6 + self.cloth_micro(self.seed + 75, 0.6, girth=0.25)(U, V, P)

    # ---------- capuz e gola ----------
    def mask_frame(self, P):
        """Distância elíptica ao contorno da máscara, vista de frente (1 = na borda)."""
        return np.hypot(P[..., 0] / (MASK_RX + 0.004), (P[..., 1] - MASK_Y) / (MASK_RY + 0.004))

    def behind_mask(self, P):
        return (self.mask_frame(P) > 1.05) | (P[..., 2] < 0.04)

    def hood_disp(self, U, V, P):
        s = self.seed
        y = P[..., 1]
        front = smoothstep(0.03, 0.06, P[..., 2])
        e = self.mask_frame(P)
        h = 0.0045 * gauss(e - 1.06, 0.07) * front                                                         # o pano apertado em volta da máscara
        h = h + 0.0030 * fold_field(U, y, 8, 40, s + 61, 0.3) * gauss(y - 1.470, 0.018)                     # franzido no pescoço
        h = h + 0.0020 * fold_field(U, y, 5, 12, s + 62, 0.5) * smoothstep(1.62, 1.68, y)                   # alto da cabeça
        return h

    def hood_micro(self, U, V, P):
        y = P[..., 1]
        seam = band(wrapped_distance(U, 0.0), 0.0, 0.006, 0.004) * smoothstep(1.50, 1.56, y)
        cord = band(y, CORD_Y, 0.0045, 0.0015) * self.behind_mask(P)
        twist = 0.5 + 0.5 * np.sin((U * 90 + y * 300) * 2 * np.pi)
        return self.cloth_micro(self.seed + 63, girth=0.55)(U, V, P) - 0.0008 * seam + cord * (0.0018 + 0.0006 * twist)

    def cowl_disp(self, U, V, P):
        return 0.0045 * fold_field(U, V * 0.12, 9, 30, self.seed + 71, 0.2) * smoothstep(0.2, 0.8, V)       # dobras que abrem para baixo

    # ---------- máscara ----------
    def mask_parts(self, P):
        """Máscaras de cada parte da madeira, a partir da posição (x, y, z)."""
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        ax = np.abs(x)
        face = smoothstep(0.100, 0.110, z)                         # a placa da frente e o focinho
        snout = smoothstep(0.127, 0.131, z) * (1 - smoothstep(1.588, 1.596, y))   # o focinho, abaixo dos olhos
        eyes = np.zeros_like(x)
        for s in (-1, 1):
            ex = (x - s * EYE_X) / 0.0115
            ey = (y - EYE_Y) / 0.0090 - 0.15 * ex * s
            eyes = np.maximum(eyes, np.exp(-(ex ** 2 + ey ** 2)))
        whiskers = np.zeros_like(x)
        for slope, y0 in ((0.40, 1.557), (0.04, 1.549), (-0.36, 1.541)):
            line = band(y, y0 + slope * (ax - 0.050), 0.0016, 0.0010)
            whiskers = np.maximum(whiskers, line * smoothstep(0.048, 0.054, ax) * (1 - smoothstep(0.072, 0.080, ax)))
        return ax, face, snout, eyes, whiskers

    def mask_disp(self, U, V, P):
        x, y = P[..., 0], P[..., 1]
        ax, face, snout, eyes, _ = self.mask_parts(P)
        h = -0.0090 * eyes * face                                                              # buracos dos olhos
        h = h + 0.0035 * gauss(y - (EYE_Y + 0.017), 0.007) * gauss(ax - 0.034, 0.024) * face                 # arcada
        h = h + 0.0040 * gauss(ax - 0.026, 0.014) * gauss(y - 1.546, 0.010) * snout                          # bochechas do focinho
        h = h + 0.0025 * gauss(x, 0.012) * gauss(y - 1.584, 0.012) * face * (1 - snout)                     # testa entre os olhos
        return h

    def mask_micro(self, U, V, P):
        x, y = P[..., 0], P[..., 1]
        ax, face, snout, eyes, whiskers = self.mask_parts(P)
        h = -0.0050 * smoothstep(0.35, 0.8, eyes) * face                                       # fundo dos olhos
        h = h - 0.0007 * whiskers * snout                                                                   # bigodes entalhados
        mouth = np.maximum(band(ax, 0.0, 0.0018, 0.0012) * (y < 1.548) * (y > 1.536),
                           band(y, 1.534 + 0.38 * ax - 5.0 * ax * ax, 0.0016, 0.0012) * (ax < 0.040))
        h = h - 0.0010 * mouth * snout
        for s in (-1, 1):
            h = h - 0.0012 * gauss(x - s * 0.009, 0.0035) * gauss(y - 1.558, 0.0030) * snout                # narinas
        rim = band(V, self.mask_vs[1], 0.035, 0.02)
        h = h + 0.0010 * rim                                                                                # a borda grossa da laca
        grain = perlin2(x * 260, y * 45, seed=81)
        return h + 0.00012 * grain

    # ---------- relevo de peças pequenas ----------
    def obi_micro(self, U, V, P):
        y = P[..., 1]
        turns = np.mod((y - OBI_BOTTOM) / ((OBI_TOP - OBI_BOTTOM) / 3) + 0.35 * U, 1.0)
        return 0.0012 * turns - 0.0008 * (1 - smoothstep(0.0, 0.12, turns)) + self.cloth_micro(self.seed + 6, 0.6, girth=0.9)(U, V, P)

    def tanto_micro(self, U, V, P):
        vs = ring_vs(self.TANTO)
        handle = (V > vs[2]) & (V < vs[3])
        a = np.mod(U * 2 + V * 9, 1.0)
        b = np.mod(U * 2 - V * 9, 1.0)
        diamonds = (np.abs(a - 0.5) < 0.17) & (np.abs(b - 0.5) < 0.17)
        cord = band(V, vs[6] + 0.09, 0.03, 0.008)
        return 0.0008 * diamonds * handle + 0.0010 * cord

    # ---------- pintura ----------
    def dpaint_torso(self, U, V, P):
        c, s = self.c, self.seed
        y = P[..., 1]
        col = self.cloth(c['cloth'], U, y, s + 1, 0.9)
        col = col * (1 - 0.10 * smoothstep(0.30, 0.48, np.abs(U - 0.5)))[..., None]
        lap = self.lap_u(y)
        d = U - lap
        trim = self.cloth(c['trim'], U, y, s + 2, 0.9)
        upper = (y > OBI_BOTTOM - 0.01) & (y < 1.452)
        lower = y < OBI_BOTTOM + 0.01
        col = mix(col, trim, band(d, 0.010, 0.010, 0.003) * (upper | lower))                                # a gola e a borda da aba
        col = mix(col, flat(c['cloth_dark'] * 0.7, U), band(d, -0.004, 0.003, 0.002) * (upper | lower))
        net = 0.75 + 0.35 * ((np.mod((U + y) * 46, 1.0) < 0.5) & (np.mod((U - y) * 46, 1.0) < 0.5))
        col = np.where(self.opening(U, y)[..., None], shade(c['under'], net), col)                          # a malha escura de baixo
        col = mix(col, trim, 1 - smoothstep(HEM + 0.008, HEM + 0.016, y))                                    # barra
        return col

    def dpaint_obi(self, U, V, P):
        c = self.c
        y = P[..., 1]
        turns = np.mod((y - OBI_BOTTOM) / ((OBI_TOP - OBI_BOTTOM) / 3) + 0.35 * U, 1.0)
        col = self.cloth(c['obi'], U, y, self.seed + 5, 0.9) * (0.86 + 0.18 * turns)[..., None]
        return mix(col, c['obi_dark'], (1 - smoothstep(0.0, 0.14, turns)) * 0.7)

    def dpaint_tie(self, U, V, P):
        col = self.cloth(self.c['obi'], U, V * 0.1, self.seed + 7, 0.1)
        fringe = smoothstep(0.90, 0.95, V) * (np.mod(U * 16, 1.0) < 0.45)
        return mix(col, self.c['obi_dark'], np.maximum(fringe * 0.7, band(U, 0.5, 0.04, 0.03) * 0.25))

    def wraps(self, U, y, turns, seed):
        """Faixas de linho enroladas: cada volta mais clara numa borda, com a linha escura na outra."""
        f = wrap_phase(U, y, turns)
        grain = perlin2(U * 32, y * 160, (32, None), seed)
        return shade(self.c['wrap'], 0.80 + 0.30 * f + 0.08 * grain - 0.40 * (1 - smoothstep(0.0, 0.14, f)))

    def dpaint_pants(self, U, V, P):
        c, s = self.c, self.seed
        y = P[..., 1]
        col = self.cloth(c['cloth'], U, y, s + 11, 0.55)
        col = col * (1 - 0.18 * band(U, 0.25, 0.07, 0.06) * smoothstep(0.55, 0.75, y))[..., None]           # dentro das coxas
        return col * (1 - 0.30 * smoothstep(0.40, PANTS_END, y))[..., None]                                 # a barra franzida, na sombra

    def dpaint_shin(self, U, V, P):
        c, s = self.c, self.seed
        y = P[..., 1]
        col = self.wraps(U, y, 30.0, s + 12)
        col = mix(col, shade(c['wrap'], np.ones_like(U) * 1.25), band(y, PANTS_END - 0.006, 0.006, 0.002))  # a amarra em cima
        tabi = self.cloth(c['cloth_dark'], U, y, s + 13, 0.3)
        return mix(col, tabi, 1 - smoothstep(TABI_TOP - 0.003, TABI_TOP + 0.003, y))

    def dpaint_sleeve(self, U, V, P):
        c, s = self.c, self.seed
        y = P[..., 1]
        col = self.cloth(c['cloth'], U, y, s + 31, 0.35)
        return col * (1 - 0.25 * band(y, SLEEVE_END + 0.012, 0.004, 0.003))[..., None]

    def dpaint_forearm(self, U, V, P):
        return self.wraps(U, P[..., 1], 36.0, self.seed + 32)

    def dpaint_hand(self, U, V, P):
        skin = super().dpaint_hand(U, V, P)
        wrap = self.wraps(U, V * 0.12, 30.0, self.seed + 33)
        return mix(wrap, skin, smoothstep(0.42, 0.46, V))

    def dpaint_foot(self, U, V, P):
        col = self.cloth(self.c['cloth_dark'], U, P[..., 2], self.seed + 51, 0.25)
        col = mix(col, self.c['under'], self.toe_gaps(P) * 0.8)
        return mix(col, flat(self.c['straw'] * 0.6, U), smoothstep(0.32, 0.42, np.abs(U - 0.5)) * 0.5)      # a sola, suja de palha

    def dpaint_hood(self, U, V, P):
        c, s = self.c, self.seed
        y = P[..., 1]
        col = self.cloth(c['cloth'], U, y, s + 61, 0.55)
        e = self.mask_frame(P)
        col = mix(col, c['under'], (1 - smoothstep(0.95, 1.05, e)) * smoothstep(0.03, 0.06, P[..., 2]) * 0.85)  # atrás da máscara
        cord = band(y, CORD_Y, 0.0045, 0.0015) * self.behind_mask(P)
        twist = np.sin((U * 90 + y * 300) * 2 * np.pi)
        col = mix(col, shade(c['obi'], 0.85 + 0.20 * twist), cord)
        seam = band(wrapped_distance(U, 0.0), 0.0, 0.006, 0.004) * smoothstep(1.50, 1.56, y)
        return col * (1 - 0.25 * seam)[..., None]

    def dpaint_cowl(self, U, V, P):
        c = self.c
        col = self.cloth(c['cloth'], U, V * 0.12, self.seed + 71, 1.0) * 1.06
        col = mix(col, self.cloth(c['trim'], U, V * 0.12, self.seed + 72, 1.0), smoothstep(0.86, 0.92, V))   # a barra
        return col

    def dpaint_mask(self, U, V, P):
        c = self.c
        x, y = P[..., 0], P[..., 1]
        ax, face, snout, eyes, whiskers = self.mask_parts(P)
        veins = perlin2(x * 260, y * 45, seed=81)
        blot = fbm2(x * 40, y * 40, 3, seed=82)
        col = shade(c['ivory'], 0.95 + 0.07 * blot + 0.035 * veins)
        r = np.hypot(x / MASK_RX, (y - MASK_Y) / MASK_RY)
        col = mix(col, c['ivory_old'], smoothstep(0.62, 1.0, r) * 0.55 * (1 - snout))
        col = mix(col, c['ivory_old'], smoothstep(0.50, 0.75, fbm2(x * 70, y * 70, 2, seed=83)) * 0.30)

        # o alto da cabeça da lontra: pelo castanho pintado, numa curva que desce pelos lados
        brow = y - (1.622 - 4.0 * ax * ax)
        fur = shade(c['fur'], 0.9 + 0.2 * perlin2(x * 300, y * 80, seed=84))
        col = mix(col, fur, smoothstep(-0.005, 0.005, brow) * (1 - snout) * 0.9)
        # olhos: buracos escuros com um contorno vermelho fino
        col = mix(col, c['red'], smoothstep(0.16, 0.26, eyes) * face * 0.85)
        col = mix(col, c['hole'], smoothstep(0.28, 0.40, eyes) * face)
        # focinho: mais claro em cima, nariz largo escuro, boca e bigodes
        col = mix(col, c['ivory'] * 1.06, snout * smoothstep(1.540, 1.570, y) * 0.5)
        col = mix(col, c['ivory_old'], snout * (1 - smoothstep(1.520, 1.538, y)) * 0.6)
        nose = np.hypot(x / 0.024, (y - 1.561 - 0.10 * ax) / 0.013)                                          # nariz largo, coração achatado
        col = mix(col, srgb('#1a1210'), (1 - smoothstep(0.85, 1.05, nose)) * smoothstep(0.150, 0.158, P[..., 2]))
        col = mix(col, srgb('#6a5a50'), np.exp(-((x + 0.006) / 0.007) ** 2 - ((y - 1.567) / 0.003) ** 2) * smoothstep(0.160, 0.166, P[..., 2]) * 0.7)
        mouth = np.maximum(band(ax, 0.0, 0.0022, 0.0015) * (y < 1.548) * (y > 1.536),
                           band(y, 1.534 + 0.38 * ax - 5.0 * ax * ax, 0.0020, 0.0015) * (ax < 0.040))
        col = mix(col, c['lacquer'], mouth * snout)
        for dx, dy in ((0.020, 1.5455), (0.031, 1.551), (0.030, 1.5405), (0.040, 1.546)):
            col = mix(col, c['lacquer'], (1 - smoothstep(0.0016, 0.0032, np.hypot(ax - dx, y - dy))) * snout)
        col = mix(col, c['lacquer'], whiskers * snout * 0.9)
        # a borda e o lado da máscara: laca escura
        side = 1 - smoothstep(self.mask_vs[1] - 0.05, self.mask_vs[1] - 0.005, V)
        return mix(col, c['lacquer'], side)

    def dpaint_ear(self, U, V, P):
        c = self.c
        col = mix(shade(c['ivory'], 0.92 + 0.08 * perlin2(U * 8, V * 8, (8, None), 91)), c['fur'], 0.55)
        col = mix(col, c['lacquer'], 1 - smoothstep(0.10, 0.45, V))
        inner = (1 - smoothstep(0.30, 0.42, np.abs(U - 0.5))) * smoothstep(0.75, 0.9, V)
        return mix(col, srgb('#3a2418'), inner)

    def dpaint_tanto(self, U, V, P):
        c = self.c
        vs = ring_vs(self.TANTO)
        grain = perlin2(U * 12, V * 60, (12, None), 95)
        a = np.mod(U * 2 + V * 9, 1.0)
        b = np.mod(U * 2 - V * 9, 1.0)
        diamonds = (np.abs(a - 0.5) < 0.17) & (np.abs(b - 0.5) < 0.17)
        handle = np.where(diamonds[..., None], shade(srgb('#cfc6a6'), 0.9 + 0.1 * grain), shade(c['obi_dark'], 0.9 + 0.5 * np.abs(a - 0.5)))
        handle = mix(handle, shade(c['iron'], 1.2 + 0.2 * grain), 1 - smoothstep(vs[2] - 0.01, vs[2], V))
        scabbard = shade(c['wood'], 1 + 0.2 * grain) + 0.10 * band(U, 0.62, 0.04, 0.06)[..., None]
        scabbard = mix(scabbard, shade(c['obi'], 0.8 + 0.4 * np.mod(U * 6 + V * 40, 1.0)), band(V, vs[6] + 0.09, 0.03, 0.008))
        scabbard = mix(scabbard, shade(c['iron'], 1.3 + 0.2 * grain), smoothstep(vs[8] - 0.02, vs[8], V))
        col = np.where((V < vs[3])[..., None], handle, scabbard)
        guard = shade(c['iron'], 1.2 + 0.3 * grain)
        return np.where(((V >= vs[3]) & (V <= vs[6]))[..., None], guard, col)

    # ---------- montagem ----------
    def surfaces(self):
        s = self.seed
        R = self.rects
        tie = lambda rings, rows, seed: Surface(rings, R['tie'], 6, rows, micro=self.cloth_micro(seed, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        mask = Surface(self.MASK, R['mask'], 18, 8, disp=self.mask_disp, micro=self.mask_micro, u_warp=face_dense, cap_end=0.003)
        center = [
            Surface(self.TORSO, R['torso'], 18, 13, disp=self.torso_disp, micro=self.torso_micro, lip_start=(0.010, 0.012)),
            Surface(self.OBI, R['obi'], 18, 2, micro=self.obi_micro, lip_start=(0.007, 0.003), lip_end=(0.007, 0.003)),
            tie(self.OBI_KNOT, 3, s + 8),
            tie(self.OBI_TAILS[0], 4, s + 9),
            tie(self.OBI_TAILS[1], 3, s + 10),
            tie(self.HOOD_KNOT, 3, s + 11),
            tie(self.HOOD_TAIL, 2, s + 12),
            Surface(self.HEAD, R['hood'], 18, 11, disp=self.hood_disp, micro=self.hood_micro, cap_end=0.004),
            Surface(self.COWL, R['cowl'], 20, 5, disp=self.cowl_disp, micro=self.cloth_micro(s + 73, girth=0.9), offset=self.cowl_offset,
                    lip_end=(0.008, 0.010)),
            mask,
            Surface(self.TANTO, R['tanto'], 6, v_rows=ring_vs(self.TANTO), linear=True, micro=self.tanto_micro, cap_start=True, cap_end=True),
        ]
        limbs = [
            Surface(self.PANTS, R['pants'], 10, 9, disp=self.pants_disp, micro=self.cloth_micro(s + 45, girth=0.55), lip_end=(0.008, 0.006)),
            Surface(self.SHIN, R['shin'], 8, 8, micro=self.shin_micro),
            Surface(self.FOOT, R['foot'], 10, 8, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SOLE, R['sole'], 8, 5, micro=self.sole_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[0], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[1], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 10, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True,
                    lip_end=(0.008, 0.012)),
            Surface(self.FOREARM, R['forearm'], 8, 5, micro=self.forearm_micro),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004),
            Surface(self.EAR, R['ear'], 10, 3, cap_start=True, cap_end=True),
        ]
        return center, limbs

    def painters(self):
        return {
            'torso': self.dpaint_torso, 'hood': self.dpaint_hood, 'mask': self.dpaint_mask, 'ear': self.dpaint_ear,
            'cowl': self.dpaint_cowl, 'obi': self.dpaint_obi, 'tie': self.dpaint_tie, 'tanto': self.dpaint_tanto,
            'pants': self.dpaint_pants, 'shin': self.dpaint_shin, 'sleeve': self.dpaint_sleeve, 'forearm': self.dpaint_forearm,
            'hand': self.dpaint_hand, 'thumb': self.dpaint_thumb, 'foot': self.dpaint_foot, 'sole': self.dpaint_sole,
            'cord': self.dpaint_cord,
        }

    def closeups(self):
        return [('face', 1.585, 0.32), ('torso', 1.15, 0.62), ('hands', 0.83, 0.50), ('feet', 0.16, 0.50)]

    def fill(self):
        return self.c['cloth']

    def measures(self, top):
        return {'height': round(top, 3), 'eyes': EYE_Y, 'shoulder': 1.40}


Kawauso().finish(clay='--clay' in sys.argv)
