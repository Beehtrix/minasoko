"""
O Abade do Templo Afundado, o chefe da fase 7: o monge que ficou no templo quando o rio o engoliu e
que o rio devolveu transformado. Visual retrô realista (era PS2): homem muito alto (2,35 m em pé; o
jogo o curva até uns 2,2 m), magro e ossudo, careca, pele cinza-azulada de afogado (tons frios e
apagados: o ciano é só do brilho do rio, pelo código, na derrota), olhos leitosos, faces encovadas.

Veste o koromo de monge, comprido até o tornozelo, encharcado, encardido de lodo e rasgado na barra
e na boca das mangas largas (recortadas pelo alfa), com a faixa de cintura e o kesa (o pano de monge,
atravessado do ombro esquerdo ao quadril direito). Algas compridas pendem dos ombros e do sino;
cracas cobrem os ombros, o sino e o pé do cajado. Descalço.

Nas costas, um sino de bronze (bonshō) rachado, preso por cordas que passam pelos ombros e em volta
do tronco: a malha do sino é toda do osso `bell` (filho de `chest`). Na mão direita, o cajado de
monge (shakujō), com a argola de metal no topo e as seis argolinhas soltas: toda a malha do cajado
é do osso `staff` (filho de `hand_R`, na empunhadura).

Versão detalhada (o mesmo padrão dos aldeões, lib/villager.py, com o corpo de referência esticado
por `scale`): rosto, mãos e pés são os dos aldeões; koromo, mangas, kesa, cordas, algas, sino e
cajado são peças em superfícies paramétricas, com o relevo grande na malha e o fino num normal map
de 512 px; cor de 512 px com oclusão assada.

Rodar:  blender -b -P tools/blender/build-abade.py      (ou: npm run assets:build -- abade)
Gera:   assets-src/abade.blend, assets-src/textures/abade.png e abade-normal.png,
        docs/previews/abade*.png, frontend/public/assets/models/abade.glb,
        frontend/src/data/abade-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-abade.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dele), y = cima, z = frente dele. Metros.
As medidas abaixo são do corpo de referência (1,68 m) e ficam `K` vezes maiores.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from mathutils import Vector  # noqa: E402

from lib import character, preview  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, fbm2, fold_field, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import EYE_U, EYE_Y, HEAD_ROWS, DetailedVillager, cell, face_dense, gauss, shade  # noqa: E402

K = 1.40            # 1,68 m × 1,40 = 2,35 m em pé
SHOULDERS = 1.06
AX = 0.186 * SHOULDERS
LX = 0.090
HZ = 0.010
UP = (0, 1, 0)

HEM = 0.150         # barra do koromo (o alfa rasga para cima daqui)
OBI_Y = 1.030       # meio da faixa de cintura
SLEEVE_END = 0.900  # boca das mangas largas
# O sino nas costas (eixo vertical, boca para baixo)
BELL_Z = -0.285
BELL_MOUTH = 0.985
BELL_TOP = 1.405
BELL_R = 0.150
# O cajado: na vertical, logo à frente dos dedos da mão direita (lado -x)
STAFF_X = -(AX + 0.004)
STAFF_Z = 0.058
STAFF_BASE = 0.015
STAFF_TOP = 1.640
GRIP_Y = 0.800
LOOP_Y = 1.745      # meio da argola do topo
LOOP_W = 0.068
LOOP_H = 0.100

BONES = character.mirror_bones([
    ('hips', None, (0, 0.945 * K, 0)),
    ('spine', 'hips', (0, 1.03 * K, 0)),
    ('chest', 'spine', (0, 1.18 * K, 0)),
    ('neck', 'chest', (0, 1.44 * K, 0)),
    ('head', 'neck', (0, 1.50 * K, 0)),
    ('upperArm_L', 'chest', (AX * K, 1.39 * K, 0)),
    ('forearm_L', 'upperArm_L', (AX * K, 1.115 * K, 0)),
    ('hand_L', 'forearm_L', (AX * K, 0.87 * K, 0)),
    ('thigh_L', 'hips', (LX * K, 0.905 * K, 0)),
    ('shin_L', 'thigh_L', (LX * K, 0.485 * K, 0)),
    ('foot_L', 'shin_L', (LX * K, 0.075 * K, 0)),
]) + [
    ('bell', 'chest', (0, 1.30 * K, BELL_Z * K)),
    ('staff', 'hand_R', (STAFF_X * K, GRIP_Y * K, STAFF_Z * K)),
]

# ---------- atlas 512 px, em células de 32 px ----------
RECTS = {
    'robe': cell(0, 8, 8, 16),
    'head': cell(8, 8, 16, 16),
    'sleeve': cell(0, 2, 4, 8),
    'leg': cell(4, 2, 6, 8),
    'bell': cell(6, 4, 10, 8),
    'weed': cell(10, 4, 12, 8),
    'forearm': cell(12, 4, 14, 8),
    'hand': cell(14, 4, 16, 8),
    'foot': cell(0, 0, 3, 2),
    'kesa': cell(3, 0, 6, 2),
    'staff': cell(6, 0, 8, 4),
    'metal': cell(8, 0, 10, 4),
    'obi': cell(10, 2, 16, 4),
    'rope': cell(10, 0, 14, 2),
    'thumb': cell(14, 0, 15, 2),
}

# Tons frios e apagados: nada de ciano saturado (o brilho do rio é do código)
COLORS = {
    'robe': srgb('#3f4446'),
    'robe_shade': srgb('#2c3133'),
    'wet': srgb('#252b2d'),
    'silt': srgb('#6a6858'),
    'algae': srgb('#3c4733'),
    'barnacle': srgb('#a39f90'),
    'barnacle_dark': srgb('#4b4a42'),
    'kesa': srgb('#4e4530'),
    'kesa_dark': srgb('#2e2a1d'),
    'obi': srgb('#3a3a33'),
    'skin': srgb('#677176'),
    'skin_dark': srgb('#3b444a'),
    'lip': srgb('#4c5360'),
    'vein': srgb('#4d5a6a'),
    'bronze': srgb('#4a3f2b'),
    'bronze_dark': srgb('#1f1b14'),
    'patina': srgb('#4f6058'),
    'wood': srgb('#4a3d2e'),
    'wood_dark': srgb('#241d16'),
    'iron': srgb('#5a5648'),
    'iron_dark': srgb('#2b2a25'),
    'rope': srgb('#6b6350'),
    'weed': srgb('#2d3925'),
    'weed_light': srgb('#4f5a37'),
    # as chaves que os pintores herdados dos aldeões leem
    'kosode': srgb('#3f4446'), 'hair': srgb('#202426'), 'straw': srgb('#6b6350'), 'cord': srgb('#6b6350'),
    'legs': srgb('#3f4446'), 'headcloth': srgb('#3f4446'), 'collar': srgb('#2c3133'), 'patch': srgb('#3f4446'),
    'thread': srgb('#3f4446'),
}


def lerp(a, b, t):
    return a + (b - a) * t


def barnacles(U, V, freq, seed, amount):
    """Manchas de cracas: pontos claros em grupos, onde o ruído de baixo deixa (0 a 1)."""
    group = smoothstep(1 - amount, 1.0, fbm2(U * 3, V * 3, 3, (3, None), seed) * 0.5 + 0.5)
    dots = smoothstep(0.35, 0.65, perlin2(U * freq, V * freq, (freq, None), seed + 1))
    return group * dots


class Abade(DetailedVillager):
    lx = LX
    cutout = True
    # O corpo de pé, os braços um pouco abertos (o jogo o curva em código)
    relaxed = {'upperArm_L': (20, 0, 8), 'upperArm_R': (20, 0, -6), 'spine': (14, 0, 0), 'chest': (8, 0, 0), 'neck': (-10, 0, 0), 'head': (-8, 0, 0)}
    ao_lift = {'robe': 0.85}
    test_poses = [
        # varrida com o cajado, curvado
        {'spine': (24, -20, 0), 'chest': (10, -15, 0), 'neck': (-14, 0, 0), 'upperArm_R': (-70, 0, -40), 'forearm_R': (-20, 0, 0),
         'upperArm_L': (-30, 0, 10), 'forearm_L': (-40, 0, 0), 'thigh_L': (-30, 0, 0), 'shin_L': (35, 0, 0), 'thigh_R': (15, 0, 0), 'shin_R': (20, 0, 0)},
        # de joelhos, a cabeça baixa
        {'thigh_L': (-90, 0, 6), 'shin_L': (120, 0, 0), 'foot_L': (-30, 0, 0), 'thigh_R': (-10, 0, -6), 'shin_R': (100, 0, 0),
         'spine': (30, 0, 0), 'chest': (10, 0, 0), 'head': (20, 0, 0), 'upperArm_L': (-20, 0, 6), 'upperArm_R': (-35, 0, -6),
         'forearm_R': (-40, 0, 0)},
        # tocando o sino das costas: o cajado erguido para trás, por cima do ombro
        {'spine': (-8, 0, 0), 'chest': (-6, 0, 0), 'head': (-12, 0, 0), 'upperArm_R': (-150, 0, -25), 'forearm_R': (-60, 0, 0),
         'upperArm_L': (-40, 0, 20), 'forearm_L': (-30, 0, 0)},
    ]

    def __init__(self):
        super().__init__('abade', scale=K, shoulders=SHOULDERS, hips=1.1, limbs=0.92, woman=False, colors=COLORS, seed=910)
        self.rects = dict(RECTS)

    def bones(self):
        return BONES

    # ---------- anéis ----------
    def _rings(self):
        super()._rings()
        r, ax, ls = self.ring, self.ax, self.long_skirt
        # Koromo: comprido até o tornozelo, largo, a barra afasta das pernas para não ser atravessada
        self.TORSO = [
            r((0, HEM, 0.006), 0.222, 0.182, ls(0.55, 0.9, 0.95), rz_back=0.190),
            r((0, 0.320, 0.006), 0.214, 0.172, ls(0.55, 0.9, 0.95), rz_back=0.180),
            r((0, 0.520, 0.006), 0.205, 0.160, ls(0.5, 0.85, 0.95), rz_back=0.168),
            r((0, 0.720, 0.004), 0.196, 0.148, ls(0.45, 0.7, 0.9), rz_back=0.154),
            r((0, 0.860, 0.004), 0.186, 0.136, ls(0.25, 0.35, 0.6), rz_back=0.140),
            r((0, 0.960, 0.002), 0.170, 0.122, {'hips': 1}, rz_back=0.124),
            r((0, 1.020, 0.002), 0.158, 0.116, {'hips': 1}, rz_back=0.116),
            r((0, 1.075, 0.002), 0.156, 0.117, {'hips': 0.4, 'spine': 0.6}, rz_back=0.116),
            r((0, 1.165, 0.004), 0.162, 0.126, {'spine': 0.5, 'chest': 0.5}, rz_back=0.120),
            r((0, 1.270, 0.006), 0.170, 0.130, {'chest': 1}, rz_back=0.124),
            r((0, 1.360, 0.004), 0.168, 0.116, {'chest': 1}, rz_back=0.118),
            r((0, 1.410, 0.000), 0.154, 0.088, {'chest': 1}, rz_back=0.096),
            r((0, 1.430, 0.000), 0.098, 0.066, {'chest': 1}, rz_back=0.074),
            r((0, 1.444, 0.000), 0.052, 0.054, {'chest': 0.5, 'neck': 0.5}, rz_back=0.056),
        ]
        w = {'hips': 0.5, 'spine': 0.5}
        self.OBI = [self.around_torso(y, 0.007, w) for y in (OBI_Y - 0.030, OBI_Y, OBI_Y + 0.030)]

        # Crânio raspado um pouco mais largo em cima (sem o volume do cabelo, a cabeça parecia um ovo)
        for ring_ in self.HEAD:
            if ring_['c'].y > 1.54 * self.k:
                ring_['rx'] *= 1.06
                ring_['rz'] *= 1.03
        # Pescoço magro: os anéis de baixo da cabeça dos aldeões, mais finos
        self.HEAD[0] = r((0, 1.415, 0.000), 0.046, 0.050, {'neck': 1})
        self.HEAD[1] = r((0, 1.450, HZ * 0.5), 0.046, 0.064, {'neck': 0.5, 'head': 0.5}, rz_back=0.058)

        # Kesa: o pano atravessado do ombro esquerdo ao quadril direito, pela frente e por trás
        path = [(-95, 0.985), (-62, 1.030), (-28, 1.115), (4, 1.215), (30, 1.315), (52, 1.405), (90, 1.432), (128, 1.405),
                (158, 1.320), (-168, 1.215), (-138, 1.100), (-112, 1.010), (-95, 0.985)]
        kw = [{'chest': 1} if y > 1.16 else {'spine': 0.5, 'hips': 0.5} for _, y in path]
        self.KESA = self.strip([self.on_torso(d, y, 0.012) for d, y in path], [0.040] * len(path), kw, 0.0045)

        # Mangas largas do koromo: nascem no ombro, pendem num saco atrás do braço, boca rasgada
        sx = ax + 0.012
        self.SLEEVE = [
            r((ax - 0.050, 1.410, 0), 0.016, 0.020, {'chest': 0.7, 'upperArm_L': 0.3}),
            r((ax - 0.030, 1.398, 0), 0.040, 0.050, {'chest': 0.4, 'upperArm_L': 0.6}),
            r((ax - 0.008, 1.360, 0), 0.056, 0.066, {'chest': 0.1, 'upperArm_L': 0.9}),
            r((sx, 1.280, -0.004), 0.060, 0.074, {'upperArm_L': 1}, rz_back=0.084),
            r((sx, 1.180, -0.010), 0.062, 0.080, {'upperArm_L': 1}, rz_back=0.104),
            r((sx, 1.115, -0.016), 0.062, 0.082, {'upperArm_L': 0.5, 'forearm_L': 0.5}, rz_back=0.122),
            r((sx, 1.050, -0.020), 0.062, 0.082, {'upperArm_L': 0.15, 'forearm_L': 0.85}, rz_back=0.140),
            r((sx, 0.975, -0.022), 0.062, 0.080, {'forearm_L': 1}, rz_back=0.152),
            r((sx, SLEEVE_END, -0.022), 0.060, 0.078, {'forearm_L': 1}, rz_back=0.156),
        ]
        lm = self.lm
        self.FOREARM = [
            r((ax, 1.205, 0), 0.036 * lm, 0.040 * lm, {'upperArm_L': 1}),
            r((ax, 1.115, 0), 0.033 * lm, 0.036 * lm, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
            r((ax, 1.035, 0), 0.035 * lm, 0.038 * lm, {'forearm_L': 1}),
            r((ax, 0.930, 0), 0.028 * lm, 0.031 * lm, {'forearm_L': 1}),
            r((ax, 0.870, 0), 0.024, 0.027, {'forearm_L': 0.5, 'hand_L': 0.5}),
        ]
        # Cordas do sino: da frente do peito, sobre o ombro, até o alto do sino; e uma volta pela cintura
        bw = lambda z: {'bell': 1} if z < -0.20 else {'chest': 1}  # noqa: E731
        pts = [(0.070, 1.180, 0.128), (0.105, 1.300, 0.112), (0.122, 1.400, 0.060), (0.118, 1.430, -0.030),
               (0.098, 1.405, -0.130), (0.070, BELL_TOP - 0.020, -0.215), (0.040, BELL_TOP + 0.004, BELL_Z + 0.030)]
        self.ROPE = self.tube(pts, [0.0085] * len(pts), [bw(p[2]) for p in pts], ref=(1, 0, 0))
        y = 1.135
        loop = [(0.0, y, 0.128), (0.105, y, 0.106), (0.168, y, 0.010), (0.170, y - 0.010, -0.120), (0.145, y - 0.020, -0.230),
                (0.100, y - 0.025, BELL_Z - 0.080), (0.000, y - 0.028, BELL_Z - BELL_R - 0.012)]
        lw = [{'spine': 0.4, 'chest': 0.6} if p[2] > -0.18 else {'bell': 1} for p in loop]
        self.ROPE_LOOP = self.tube(loop, [0.0085] * len(loop), lw, ref=UP)

        # Algas: tiras chatas que pendem dos ombros (duas de cada lado, espelhadas) e do sino
        def weed(x, y, z, length, width, sway, seed, w_of):
            pts, radii = [], []
            for i in range(6):
                t = i / 5
                pts.append((x + sway * math.sin(t * 2.6 + seed), y - length * t, z + 0.012 * math.sin(t * 4 + seed)))
                radii.append(width * (1 - 0.55 * t))
            return self.strip(pts, radii, [w_of(t) for t in np.linspace(0, 1, 6)], 0.0018, center=(0, BELL_Z) if z < -0.2 else (0, 0))
        self.WEEDS = [
            weed(0.150, 1.400, 0.050, 0.420, 0.026, 0.020, 1.0, lambda t: {'chest': 1}),
            weed(0.120, 1.380, -0.100, 0.520, 0.022, -0.018, 2.3, lambda t: {'chest': 1}),
        ]
        self.BELL_WEEDS = [
            weed(0.060, BELL_MOUTH + 0.10, BELL_Z - BELL_R - 0.004, 0.460, 0.024, 0.016, 3.1, lambda t: {'bell': 1}),
            weed(-0.090, BELL_MOUTH + 0.06, BELL_Z - BELL_R + 0.020, 0.380, 0.020, -0.014, 4.7, lambda t: {'bell': 1}),
        ]

        # O sino de bronze: boca com a borda grossa, corpo reto, ombro redondo, topo achatado
        bwgt = {'bell': 1}
        br = lambda yy, rr: r((0, yy, BELL_Z), rr, rr, bwgt)  # noqa: E731
        self.BELL = [
            br(BELL_MOUTH, BELL_R * 0.90), br(BELL_MOUTH + 0.004, BELL_R), br(BELL_MOUTH + 0.040, BELL_R * 1.01),
            br(BELL_MOUTH + 0.060, BELL_R * 0.95), br(BELL_MOUTH + 0.200, BELL_R * 0.93), br(BELL_TOP - 0.080, BELL_R * 0.91),
            br(BELL_TOP - 0.030, BELL_R * 0.82), br(BELL_TOP - 0.006, BELL_R * 0.62), br(BELL_TOP, BELL_R * 0.36),
        ]
        # A alça do topo (ryūzu): um arco de bronze
        arch = [(-0.055, BELL_TOP - 0.004, BELL_Z), (-0.050, BELL_TOP + 0.040, BELL_Z), (-0.022, BELL_TOP + 0.068, BELL_Z),
                (0.022, BELL_TOP + 0.068, BELL_Z), (0.050, BELL_TOP + 0.040, BELL_Z), (0.055, BELL_TOP - 0.004, BELL_Z)]
        self.CROWN = self.tube(arch, [0.016, 0.017, 0.017, 0.017, 0.017, 0.016], bwgt, flat=0.022, ref=(0, 0, 1))

        # O cajado: a haste, a argola pontuda do topo e as argolinhas soltas penduradas nela
        sw = {'staff': 1}
        haste = [(STAFF_X, STAFF_BASE + (STAFF_TOP - STAFF_BASE) * t, STAFF_Z) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        self.STAFF = self.tube(haste, [0.016, 0.015, 0.014, 0.014, 0.013], sw, ref=(0, 0, 1))
        self.FERRULE = self.tube([(STAFF_X, STAFF_BASE - 0.004, STAFF_Z), (STAFF_X, STAFF_BASE + 0.07, STAFF_Z)], [0.019, 0.018], sw, ref=(0, 0, 1))
        loop_pts = []
        for i in range(17):
            a = i / 16 * 2 * math.pi
            # ponta em cima: a argola afina para cima como uma folha
            tip = 1 + 0.25 * max(0.0, -math.cos(a)) ** 2
            loop_pts.append((STAFF_X + LOOP_W * math.sin(a) * (1 - 0.35 * max(0.0, -math.cos(a))), LOOP_Y - LOOP_H * math.cos(a) * tip, STAFF_Z))
        self.LOOP = self.tube(loop_pts, [0.0075] * len(loop_pts), sw, ref=(0, 0, 1))
        self.KNOB = self.tube([(STAFF_X, LOOP_Y + LOOP_H * 1.22, STAFF_Z), (STAFF_X, LOOP_Y + LOOP_H * 1.30, STAFF_Z),
                               (STAFF_X, LOOP_Y + LOOP_H * 1.42, STAFF_Z)], [0.016, 0.014, 0.004], sw, ref=(0, 0, 1))
        self.RINGLETS = []
        for side in (-1, 1):
            for j, dy in enumerate((-0.050, 0.000, 0.045)):
                cx = STAFF_X + side * (LOOP_W * (1.02 - 0.12 * j))
                cy = LOOP_Y + dy - 0.022
                pts = [(cx + side * 0.004 * math.sin(a), cy - 0.024 * math.cos(a), STAFF_Z + 0.024 * math.sin(a))
                       for a in np.linspace(0, 2 * math.pi, 9)]
                self.RINGLETS.append(self.tube(pts, [0.0045] * 9, sw, ref=(1, 0, 0)))

    def strip(self, points, widths, weights, thick, center=(0, 0)):
        """
        Fita chata deitada sobre o corpo (o kesa, as algas): a largura ao longo da superfície e a
        espessura para fora, a partir do eixo vertical em `center` (x, z), em medidas de referência.
        """
        k = self.k
        pts = [Vector(p) for p in points]
        out = []
        for i, p in enumerate(pts):
            tangent = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            radial = Vector((p.x - center[0], 0, p.z - center[1]))
            radial = radial if radial.length > 1e-5 else Vector((0, 0, 1))
            front = (radial - tangent * radial.dot(tangent)).normalized()
            side = tangent.cross(front).normalized()
            w = weights[i] if isinstance(weights, (list, tuple)) else weights
            out.append(ring(tuple(c * k for c in p), widths[i] * k, thick * k, w, u_axis=side, f_axis=front))
        return out

    # ---------- relevo ----------
    def hair_mask(self, U, y):
        # careca: o crânio raspado, sem cabelo
        return np.zeros_like(U)

    def head_disp(self, U, V, P):
        y = P[..., 1] / self.k
        du = U - 0.5
        h = super().head_disp(U, V, P) / self.k
        for s in (-1, 1):
            h = h - 0.0055 * gauss(du - s * 0.062, 0.040) * gauss(y - (EYE_Y + 0.002), 0.016)      # olhos fundos
            h = h - 0.0050 * gauss(du - s * 0.115, 0.045) * gauss(y - 1.495, 0.022)                # faces encovadas
            h = h + 0.0030 * gauss(du - s * 0.100, 0.030) * gauss(y - 1.530, 0.012)                # maçãs ossudas
        h = h + 0.0025 * gauss(y - 1.585, 0.010) * (1 - smoothstep(0.10, 0.16, np.abs(du)))         # testa marcada
        return self.k * h

    def robe_disp(self, U, V, P):
        s = self.seed
        y = P[..., 1] / self.k
        h = 0.0075 * fold_field(U, y, 8, 2.0, s + 1, 0.05) * (1 - smoothstep(0.80, 1.00, y))        # pregas compridas que escorrem
        h = h + 0.0050 * gauss(y - (OBI_Y - 0.050), 0.025) * (0.6 + 0.4 * fold_field(U, y, 7, 6, s + 2))   # franzido sob a faixa
        h = h + 0.0040 * fold_field(U, y, 6, 8, s + 3, 0.3) * band(y, 1.20, 0.18, 0.08)
        side = gauss(np.abs(U - 0.5) - 0.25, 0.06)
        h = h + 0.0040 * fold_field(U, y, 4, 22, s + 4, 0.6) * side * gauss(y - 1.30, 0.07)
        crust = barnacles(U, y, 70, s + 5, 0.35) * smoothstep(1.28, 1.40, y)                         # cracas nos ombros
        return self.k * (h + 0.0030 * crust)

    def robe_micro(self, U, V, P):
        y = P[..., 1] / self.k
        drips = fold_field(U, y, 40, 4, self.seed + 6) * (1 - smoothstep(0.4, 1.0, y))
        return self.cloth_micro(self.seed + 7, girth=1.0)(U, V, P) + self.k * 0.0006 * drips

    def sleeve_disp(self, U, V, P):
        y = P[..., 1] / self.k
        return self.k * 0.0050 * fold_field(U, y, 5, 4, self.seed + 41, 0.2) * smoothstep(1.32, 1.16, y)

    def bell_disp(self, U, V, P):
        y = P[..., 1] / self.k
        h = 0.0030 * band(y, BELL_MOUTH + 0.050, 0.006, 0.003) + 0.0025 * band(y, BELL_MOUTH + 0.205, 0.005, 0.003)
        h = h + 0.0025 * band(y, BELL_TOP - 0.085, 0.005, 0.003)
        # os mamilos (chichi): três fileiras de botões no alto, em quatro painéis
        panel = np.mod(U * 4, 1.0)
        knobs = gauss(np.mod(panel * 4, 1.0) - 0.5, 0.18) * band(panel, 0.5, 0.30, 0.04)
        rows = np.maximum.reduce([gauss(y - yy, 0.010) for yy in (BELL_TOP - 0.120, BELL_TOP - 0.150, BELL_TOP - 0.180)])
        h = h + 0.0060 * knobs * rows
        h = h - 0.0040 * self.crack(U, y)
        return self.k * h

    def crack(self, U, y):
        """A rachadura: sobe da boca, torta, pelo lado de trás do sino (o de fora, que se vê)."""
        u0 = 0.52 + 0.035 * perlin2(y * 9, 0.3, seed=self.seed + 81) + 0.012 * perlin2(y * 40, 0.7, seed=self.seed + 82)
        top = BELL_MOUTH + 0.30
        return band(U, u0, 0.004, 0.003) * (1 - smoothstep(top - 0.04, top, y))

    def bell_micro(self, U, V, P):
        y = P[..., 1] / self.k
        pits = perlin2(U * 60, y * 60, (60, None), self.seed + 83)
        crust = barnacles(U, y, 50, self.seed + 84, 0.45)
        return self.k * (0.0004 * pits + 0.0018 * crust)

    def wood_micro(self, U, V, P):
        y = P[..., 1] / self.k
        crust = barnacles(U, y, 30, self.seed + 61, 0.6) * (1 - smoothstep(0.20, 0.40, y))
        return self.k * (0.0005 * perlin2(U * 6, V * 40, (6, None), self.seed + 62) + 0.0016 * crust)

    def weed_micro(self, U, V, P):
        return self.k * 0.0006 * perlin2(U * 4, V * 30, (4, None), self.seed + 91)

    def foot_micro(self, U, V, P):
        return super().foot_micro(U, V, P)

    # ---------- pintura ----------
    def soaked(self, base, U, y, seed, period=8):
        drape = fbm2(U * period, y * 1.6, 3, (period, None), seed + 3)
        blot = fbm2(U * period, y * 9, 3, (period, None), seed + 5)
        return shade(base, 0.92 + 0.20 * drape + 0.08 * blot)

    def dpaint_robe(self, U, V, P):
        c, s = self.c, self.seed
        y = P[..., 1] / self.k
        du = np.abs(U - 0.5)
        col = self.soaked(c['robe'], U, y, s + 1)
        col = mix(col, c['robe_shade'], smoothstep(0.30, 0.48, du) * 0.30)
        # a gola cruzada do koromo, escura, e o V do peito
        open_w = 0.060 * smoothstep(1.30, 1.432, y)
        skin_mask = (du < open_w) & (y > 1.30)
        lap = 0.5 - 0.10 * np.clip((1.30 - y) / 0.27, 0, 1)
        edge = band(du, open_w + 0.012, 0.012, 0.003) * (y > 1.30) + band(U, lap - 0.012, 0.012, 0.003) * (y <= 1.305) * (y > OBI_Y)
        chest = shade(c['skin'], 0.78 + 0.10 * fbm2(U * 12, y * 30, 3, (12, None), s + 2))
        chest = mix(chest, c['skin_dark'], (1 - smoothstep(1.30, 1.40, y)) * 0.6)
        col = np.where(skin_mask[..., None], chest, col)
        col = mix(col, c['robe_shade'] * 0.75, np.clip(edge, 0, 1))
        # lodo e algas: o encardido sobe da barra; manchas verdes nas pregas de baixo
        col = mix(col, c['silt'], smoothstep(0.0, 0.6, fbm2(U * 8, y * 9, 4, (8, None), s + 9)) * 0.40)
        col = mix(col, c['algae'], smoothstep(0.1, 0.6, fbm2(U * 6, y * 5, 3, (6, None), s + 10)) * (1 - smoothstep(0.3, 0.8, y)) * 0.55)
        level = 0.62 + 0.20 * fbm2(U * 6, y * 0, 3, (6, None), s + 11)
        wet = 1 - smoothstep(level - 0.06, level + 0.03, y)
        col = mix(col, shade(c['wet'], 0.92 + 0.15 * fbm2(U * 9, y * 3, 2, (9, None), s + 12)), wet * 0.65)
        col = col * (1 - 0.30 * (1 - smoothstep(HEM, HEM + 0.20, y)))[..., None]
        # cracas nos ombros
        crust = barnacles(U, y, 70, s + 5, 0.35) * smoothstep(1.28, 1.40, y)
        col = mix(col, shade(c['barnacle'], 0.85 + 0.25 * perlin2(U * 140, y * 140, (140, None), s + 13)), crust * 0.85)
        # a barra rasgada em farrapos compridos
        tatter = np.abs(np.sin(U * np.pi * 9 + 2.4 * perlin2(U * 5, y * 0, (5, None), s + 14)))
        tear = HEM + 0.010 + 0.17 * tatter ** 1.7 * (0.5 + 0.5 * np.abs(np.sin(U * np.pi * 3 + 0.7)))
        rip = band(np.mod(U * 6 + 0.2 + 0.03 * np.sin(y * 40), 1.0), 0.5, 0.030 * (1 - smoothstep(HEM + 0.05, HEM + 0.32, y)), 0.004)
        return col, ((y > tear) & (rip < 0.5)).astype(float)

    def dpaint_obi(self, U, V, P):
        y = P[..., 1] / self.k
        col = self.soaked(self.c['obi'], U, y, self.seed + 15)
        return mix(col, self.c['silt'], smoothstep(0.2, 0.7, fbm2(U * 6, y * 20, 3, (6, None), self.seed + 16)) * 0.3)

    def dpaint_kesa(self, U, V, P):
        c = self.c
        # retalhos costurados (o kesa é feito de pedaços), desbotados e manchados de lodo
        patch = np.floor(V * 9) + np.floor(U * 2)
        tone = 0.85 + 0.20 * np.mod(patch * 0.618, 1.0)
        col = shade(c['kesa'], tone + 0.10 * perlin2(U * 4, V * 30, (4, None), self.seed + 21))
        seam = band(np.mod(V * 9, 1.0), 0.0, 0.03, 0.02) + band(np.mod(V * 9, 1.0), 1.0, 0.03, 0.02)
        col = mix(col, c['kesa_dark'], np.clip(seam, 0, 1) * 0.7)
        col = mix(col, c['silt'], smoothstep(0.1, 0.7, fbm2(U * 3, V * 8, 3, (3, None), self.seed + 22)) * 0.35)
        tear = 0.03 + 0.05 * np.abs(perlin2(V * 40, 0.5, seed=self.seed + 23))
        return col, ((U > tear) & (U < 1 - tear)).astype(float)

    def dpaint_sleeve(self, U, V, P):
        c = self.c
        y = P[..., 1] / self.k
        col = self.soaked(c['robe'], U, y, self.seed + 41, period=4)
        col = mix(col, c['robe_shade'], (band(U, 0.0, 0.12, 0.08) + band(U, 1.0, 0.12, 0.08)) * 0.6)
        col = mix(col, c['silt'], smoothstep(0.1, 0.6, fbm2(U * 4, y * 10, 3, (4, None), self.seed + 43)) * 0.32)
        col = mix(col, c['wet'], (1 - smoothstep(1.00, 1.12, y)) * 0.55)
        crust = barnacles(U, y, 40, self.seed + 44, 0.30) * smoothstep(1.30, 1.38, y)
        col = mix(col, c['barnacle'], crust * 0.8)
        tear = 0.90 + 0.10 * np.abs(np.sin(U * np.pi * 7 + 2.0 * perlin2(U * 4, V * 0, (4, None), self.seed + 45)))
        rip = band(np.mod(U * 3 + 0.4, 1.0), 0.5, 0.05 * smoothstep(0.75, 1.0, V), 0.004)
        return col, ((V < tear) & (rip < 0.5)).astype(float)

    def drowned(self, col, U, along, seed):
        """Pele de afogado: veias apagadas e manchas mais escuras."""
        veins = band(np.abs(perlin2(U * 10, along * 14, (10, None), seed)), 0.0, 0.025, 0.02)
        col = mix(col, self.c['vein'], veins * 0.12)
        return mix(col, self.c['skin_dark'], smoothstep(0.2, 0.7, fbm2(U * 5, along * 6, 3, (5, None), seed + 1)) * 0.30)

    def dpaint_head(self, U, V, P):
        c = self.c
        y = P[..., 1] / self.k
        du = np.abs(U - 0.5)
        # a sombra da faixa da testa dos aldeões não vale para ele (é careca, sem faixa)
        col = super().dpaint_head(U, V, P) / (1 - 0.30 * band(y, 1.590, 0.008, 0.006))[..., None]
        # olhos leitosos, sem íris: o rio levou a cor
        for sgn in (-1, 1):
            cu = 0.5 + sgn * EYE_U
            e = ((U - cu) / 0.0270) ** 2 + ((y - EYE_Y) / 0.0080 - 0.14 * (U - cu) / 0.027 * sgn) ** 2
            milk = shade(srgb('#9ea7a6'), 0.9 - 0.25 * np.clip(e, 0, 1))
            col = mix(col, milk, (1 - smoothstep(0.55, 0.95, e)) * 0.92)
            col = mix(col, srgb('#5d6667'), (1 - smoothstep(0.0, 0.25, ((U - cu) / 0.010) ** 2 + ((y - EYE_Y) / 0.006) ** 2)) * 0.5)
        col = self.drowned(col, U, y, self.seed + 24)
        col = mix(col, c['skin_dark'], smoothstep(1.62, 1.69, y) * 0.15)
        # cracas na nuca e uma mancha de lodo no crânio
        crust = barnacles(U, y, 90, self.seed + 25, 0.25) * smoothstep(0.30, 0.42, du) * smoothstep(1.46, 1.52, y)
        col = mix(col, c['barnacle'], crust * 0.7)
        return mix(col, c['silt'], smoothstep(0.3, 0.8, fbm2(U * 5, y * 8, 3, (5, None), self.seed + 26)) * smoothstep(1.62, 1.68, y) * 0.12)

    def dpaint_leg(self, U, V, P):
        y = P[..., 1] / self.k
        col = self.skin(U, y, self.seed + 47, 0.3)
        col = self.drowned(col, U, y, self.seed + 48)
        return mix(col, self.c['silt'], (1 - smoothstep(0.08, 0.30, y)) * 0.35)

    def dpaint_forearm(self, U, V, P):
        y = P[..., 1] / self.k
        col = self.skin(U, y, self.seed + 55)
        return self.drowned(mix(col, self.c['skin_dark'], smoothstep(0.30, 0.50, np.abs(U - 0.5)) * 0.25), U, y, self.seed + 56)

    def dpaint_foot(self, U, V, P):
        return mix(super().dpaint_foot(U, V, P), self.c['silt'], 0.30)

    def dpaint_bell(self, U, V, P):
        c = self.c
        y = P[..., 1] / self.k
        col = shade(c['bronze'], 0.85 + 0.25 * fbm2(U * 8, y * 10, 4, (8, None), self.seed + 85))
        # pátina verde-acinzentada, apagada, nas partes de cima e escorrendo
        patina = smoothstep(0.0, 0.6, fbm2(U * 6, y * 6, 4, (6, None), self.seed + 86)) * (0.4 + 0.6 * smoothstep(1.10, 1.35, y))
        col = mix(col, shade(c['patina'], 0.85 + 0.2 * perlin2(U * 30, y * 30, (30, None), self.seed + 87)), patina * 0.7)
        bands = band(y, BELL_MOUTH + 0.050, 0.006, 0.003) + band(y, BELL_MOUTH + 0.205, 0.005, 0.003) + band(y, BELL_TOP - 0.085, 0.005, 0.003)
        col = mix(col, c['bronze'] * 1.15, np.clip(bands, 0, 1) * 0.6)
        col = mix(col, c['bronze_dark'], self.crack(U, y) * 0.95)
        crust = barnacles(U, y, 50, self.seed + 84, 0.45)
        col = mix(col, shade(c['barnacle'], 0.8 + 0.3 * perlin2(U * 120, y * 120, (120, None), self.seed + 88)), crust * 0.85)
        col = col * (1 - 0.35 * (1 - smoothstep(BELL_MOUTH, BELL_MOUTH + 0.03, y)))[..., None]
        return col

    def dpaint_metal(self, U, V, P):
        c = self.c
        col = shade(c['iron'], 0.85 + 0.25 * perlin2(U * 8, V * 30, (8, None), self.seed + 71))
        return mix(col, c['patina'], smoothstep(0.2, 0.7, fbm2(U * 3, V * 6, 3, (3, None), self.seed + 72)) * 0.35)

    def dpaint_staff(self, U, V, P):
        c = self.c
        y = P[..., 1] / self.k
        grain = perlin2(U * 6, V * 40, (6, None), self.seed + 62)
        col = shade(c['wood'], 0.85 + 0.25 * grain + 0.08 * perlin2(U * 24, V * 24, (24, None), self.seed + 63))
        col = mix(col, c['wood_dark'], smoothstep(0.25, 0.7, fbm2(U * 4, V * 5, 3, (4, None), self.seed + 64)) * 0.5)
        crust = barnacles(U, y, 30, self.seed + 61, 0.6) * (1 - smoothstep(0.20, 0.40, y))
        return mix(col, c['barnacle'], crust * 0.85)

    def dpaint_rope(self, U, V, P):
        return shade(self.c['rope'], 0.70 + 0.22 * np.sin((U * 3 + V * 40) * 2 * np.pi) + 0.08 * perlin2(U * 8, V * 30, (8, None), self.seed + 73))

    def dpaint_weed(self, U, V, P):
        c = self.c
        col = shade(c['weed'], 0.85 + 0.3 * perlin2(U * 3, V * 20, (3, None), self.seed + 92))
        col = mix(col, c['weed_light'], smoothstep(0.2, 0.8, perlin2(U * 2, V * 8, (2, None), self.seed + 93)) * 0.5)
        edge = 0.08 + 0.10 * np.abs(perlin2(V * 30, U * 0, seed=self.seed + 94)) + 0.30 * smoothstep(0.75, 1.0, V)
        return col, ((np.abs(U - 0.5) < 0.5 - edge * 0.5) | ((U > 0.2) & (U < 0.8) & (V < 0.85))).astype(float)

    # ---------- montagem ----------
    def surfaces(self):
        k, s = self.k, self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 24, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006 * k)
        head.v_rows = np.array([head.v_at(y * k) for y in HEAD_ROWS])
        rope = lambda rings, rows: Surface(rings, R['rope'], 5, rows, micro=self.rope_micro, cap_start=True, cap_end=True)  # noqa: E731
        metal = lambda rings, cols, rows: Surface(rings, R['metal'], cols, rows, cap_start=True, cap_end=True)  # noqa: E731
        weed = lambda rings: Surface(rings, R['weed'], 3, 7, micro=self.weed_micro, cap_end=True)  # noqa: E731
        center = [
            Surface(self.TORSO, R['robe'], 26, 22, disp=self.robe_disp, micro=self.robe_micro),
            Surface(self.OBI, R['obi'], 24, 2, micro=self.obi_micro, lip_start=(0.006 * k, 0.003 * k), lip_end=(0.006 * k, 0.003 * k)),
            Surface(self.KESA, R['kesa'], 4, 24, micro=self.cloth_micro(s + 21, 0.6, girth=0.1)),
            head,
            Surface(self.BELL, R['bell'], 20, 12, disp=self.bell_disp, micro=self.bell_micro, cap_start=True, cap_end=True),
            Surface(self.CROWN, R['bell'], 6, 6, cap_start=True, cap_end=True),
            Surface(self.STAFF, R['staff'], 7, 8, micro=self.wood_micro, cap_end=True),
            Surface(self.FERRULE, R['metal'], 7, 1, cap_start=True),
            metal(self.LOOP, 6, 18),
            metal(self.KNOB, 6, 2),
            rope(self.ROPE_LOOP, 10),
        ] + [metal(rl, 4, 8) for rl in self.RINGLETS] + [weed(w) for w in self.BELL_WEEDS]
        limbs = [
            Surface(self.LEG, R['leg'], 10, 10, disp=self.leg_disp),
            Surface(self.FOOT, R['foot'], 10, 8, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 14, 10, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.45), cap_start=True),
            Surface(self.FOREARM, R['forearm'], 8, 6),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004 * k),
            rope(self.ROPE, 10),
        ] + [weed(w) for w in self.WEEDS]
        return center, limbs

    def painters(self):
        return {
            'robe': self.dpaint_robe, 'head': self.dpaint_head, 'sleeve': self.dpaint_sleeve, 'leg': self.dpaint_leg,
            'bell': self.dpaint_bell, 'weed': self.dpaint_weed, 'forearm': self.dpaint_forearm, 'hand': self.dpaint_hand,
            'foot': self.dpaint_foot, 'kesa': self.dpaint_kesa, 'staff': self.dpaint_staff, 'metal': self.dpaint_metal,
            'obi': self.dpaint_obi, 'rope': self.dpaint_rope, 'thumb': self.dpaint_thumb,
        }

    def closeups(self):
        k = self.k
        return [('face', 1.55 * k, 0.42 * k), ('bell', 1.20 * k, 0.70 * k), ('staff', LOOP_Y * k, 0.40 * k), ('feet', 0.16 * k, 0.50 * k)]

    def fill(self):
        return self.c['robe']

    def measures(self, top):
        k = self.k
        return {
            'height': round(top, 3), 'eyes': round(EYE_Y * k, 3), 'shoulder': round(1.39 * k, 3),
            'staffTop': round((LOOP_Y + LOOP_H * 1.42) * k, 3), 'staffGrip': round(GRIP_Y * k, 3),
            'bellMouth': round(BELL_MOUTH * k, 3), 'bellTop': round(BELL_TOP * k, 3), 'bellRadius': round(BELL_R * k, 3),
        }


# Ele é mais alto que os aldeões (e o cajado mais ainda): a prévia enquadra 2,8 m
_setup = preview.setup_scene
preview.setup_scene = lambda height=1.8, **kw: _setup(height=2.8, **kw)
Abade().finish(clay='--clay' in sys.argv)
