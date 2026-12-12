"""
Funayūrei, o fantasma de afogado que paira sobre a água do lago e pede uma concha para encher o
barco. Visual retrô realista (era PS2): figura adulta de 1,65 m, magra, um pouco curvada. Quimono
fúnebre branco (kyōkatabira) encharcado e encardido, fechado ao contrário (lado direito por cima,
como se veste um morto), mangas largas e caídas, cordão na cintura, pano triangular de morto na
testa (tenkan), cabelo preto, comprido e molhado, pele lívida e olhos fundos. Na mão direita, a
concha de cabo comprido (hishaku).

Não tem pés: o quimono afina para baixo e termina numa barra rasgada, recortada pelo alfa da
textura (o jogo o faz flutuar). Os ossos das pernas existem, escondidos dentro do quimono, e puxam
um pouco a saia. A concha é presa só ao osso `weapon`, filho de `hand_R`.

Versão detalhada (o mesmo padrão dos aldeões, lib/villager.py): o rosto é o dos aldeões, abatido;
quimono, gola, mangas, cabelo e concha são peças em superfícies paramétricas, com o relevo grande na
malha e o fino num normal map de 512 px. O alfa da cor recorta a barra, as mangas e as mechas.

Rodar:  blender -b -P tools/blender/build-funayurei.py
Gera:   assets-src/funayurei.blend, assets-src/textures/funayurei.png e funayurei-normal.png,
        docs/previews/funayurei*.png, frontend/public/assets/models/funayurei.glb,
        frontend/src/data/funayurei-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-funayurei.py -- --clay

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
from lib.villager import DetailedVillager, cell, face_dense, gauss, shade  # noqa: E402

AX = 0.166   # centro do braço esquerdo
AZ = 0.028   # os ombros ficam um pouco à frente (ele é curvado)
LX = 0.085   # centro da perna esquerda (só osso)
HZ = 0.058   # a cabeça pende para a frente do pescoço
EYE_Y = 1.510
FACE_DY = 1.552 - EYE_Y   # o rosto dos aldeões, descido até a altura do dele
CORD_Y = 1.035

GRIP = (-(AX - 0.018), 0.772, AZ + 0.010)

BONES = character.mirror_bones([
    ('hips', None, (0, 0.92, 0)),
    ('spine', 'hips', (0, 1.00, 0)),
    ('chest', 'spine', (0, 1.14, 0.008)),
    ('neck', 'chest', (0, 1.39, 0.038)),
    ('head', 'neck', (0, 1.45, 0.048)),
    ('upperArm_L', 'chest', (AX, 1.34, AZ)),
    ('forearm_L', 'upperArm_L', (AX, 1.08, AZ)),
    ('hand_L', 'forearm_L', (AX, 0.85, AZ)),
    ('thigh_L', 'hips', (LX, 0.88, 0)),
    ('shin_L', 'thigh_L', (LX, 0.47, 0)),
    ('foot_L', 'shin_L', (LX, 0.08, 0)),
]) + [('weapon', 'hand_R', GRIP)]

RECTS = {
    'body': cell(0, 0, 6, 16),
    'hair': cell(6, 8, 12, 16),
    'head': cell(12, 10, 16, 16),
    'sleeve': cell(6, 2, 10, 8),
    'collar': cell(10, 4, 12, 8),
    'skin': cell(10, 2, 11, 4),
    'hand': cell(12, 6, 14, 10),
    'thumb': cell(11, 2, 12, 4),
    'wood': cell(14, 6, 16, 10),
    'tenkan': cell(12, 4, 14, 6),
    'band': cell(14, 4, 16, 6),
    'cord': cell(12, 2, 16, 4),
}

COLORS = {
    'kimono': srgb('#adb5b6'),
    'kimono_shade': srgb('#7f8a90'),
    'wet': srgb('#56636c'),
    'grime': srgb('#7d7c68'),
    'cord': srgb('#9a9f9b'),
    'tenkan': srgb('#d2d5cf'),
    'skin': srgb('#a1a99e'),
    'skin_dark': srgb('#56625a'),
    'socket': srgb('#2b302f'),
    'lip': srgb('#676574'),
    'hair': srgb('#0d0f12'),
    'hair_sheen': srgb('#3a4450'),
    'wood': srgb('#6c5a43'),
    'wood_dark': srgb('#33291f'),
}


def skirt(amount):
    """A saia acompanha um pouco as coxas, para balançar na passada."""
    def weights(p):
        side = max(0.0, min(1.0, (abs(p.x) - 0.02) / 0.08)) * amount
        return {'hips': 1 - side, ('thigh_L' if p.x > 0 else 'thigh_R'): side}
    return weights


class Funayurei(DetailedVillager):
    cutout = True
    relaxed = {}
    ao_lift = {'head': 0.25}   # a casca do cabelo cobre o rosto
    test_poses = [
        # oferece a concha, inclinado para a frente
        {'spine': (14, 0, 0), 'chest': (8, 0, 0), 'head': (12, 0, 0), 'upperArm_R': (-55, 0, -6), 'forearm_R': (-35, 0, 0),
         'upperArm_L': (-15, 0, 8), 'thigh_L': (-20, 0, 0), 'thigh_R': (10, 0, 0)},
        # à deriva, os braços soltos para trás
        {'spine': (-6, 0, 0), 'head': (-10, 25, 0), 'upperArm_L': (25, 0, 12), 'upperArm_R': (25, 0, -12),
         'forearm_L': (-20, 0, 0), 'forearm_R': (-20, 0, 0), 'thigh_L': (15, 0, 0), 'thigh_R': (-15, 0, 0)},
    ]

    def __init__(self):
        super().__init__('funayurei', scale=1.0, shoulders=AX / 0.186, hips=1.0, limbs=1.0, woman=False, colors=COLORS, seed=700)
        self.rects = dict(RECTS)

    def bones(self):
        return BONES

    # ---------- anéis ----------
    def _rings(self):
        r = ring
        self.TORSO = [
            r((0, 0.000, 0.000), 0.078, 0.056, skirt(0.5)),
            r((0, 0.100, 0.000), 0.094, 0.068, skirt(0.5)),
            r((0, 0.240, 0.000), 0.110, 0.080, skirt(0.5)),
            r((0, 0.420, 0.002), 0.126, 0.092, skirt(0.5), rz_back=0.096),
            r((0, 0.600, 0.004), 0.138, 0.100, skirt(0.5), rz_back=0.106),
            r((0, 0.760, 0.004), 0.138, 0.102, skirt(0.45), rz_back=0.112),
            r((0, 0.860, 0.004), 0.139, 0.102, skirt(0.3), rz_back=0.112),
            r((0, 0.930, 0.002), 0.136, 0.098, {'hips': 1}, rz_back=0.106),
            r((0, 0.990, 0.000), 0.124, 0.090, {'hips': 0.5, 'spine': 0.5}, rz_back=0.088),
            r((0, 1.045, 0.000), 0.116, 0.086, {'spine': 1}, rz_back=0.082),
            r((0, 1.140, 0.008), 0.128, 0.098, {'spine': 0.4, 'chest': 0.6}, rz_back=0.090),
            r((0, 1.240, 0.018), 0.142, 0.104, {'chest': 1}, rz_back=0.098),
            r((0, 1.315, 0.028), 0.148, 0.096, {'chest': 1}, rz_back=0.098),
            r((0, 1.362, 0.034), 0.108, 0.076, {'chest': 1}, rz_back=0.084),
            r((0, 1.398, 0.040), 0.050, 0.052, {'chest': 0.5, 'neck': 0.5}, rz_back=0.056),
        ]
        w = {'hips': 0.5, 'spine': 0.5}
        self.CORD = [self.around_torso(y, 0.004, w) for y in (CORD_Y - 0.009, CORD_Y, CORD_Y + 0.009)]

        # Gola: a aba direita dele passa por cima, do pescoço até a esquerda da cintura (como num morto)
        cw = {'chest': 1}
        over = [(-170, 1.380), (-110, 1.392), (-55, 1.366), (-22, 1.300), (4, 1.215), (24, 1.120), (30, 1.050)]
        under = [(170, 1.380), (110, 1.392), (55, 1.366), (26, 1.300), (10, 1.250)]
        weights = lambda path: [{'chest': 1} if y > 1.14 else {'spine': 1} for _, y in path]  # noqa: E731
        self.COLLAR = [
            self.tube([self.on_torso(d, y, 0.007) for d, y in over], [0.017] * len(over), weights(over), flat=0.0045, ref=(0, 0, 1)),
            self.tube([self.on_torso(d, y, 0.004) for d, y in under], [0.016] * len(under), weights(under), flat=0.0040, ref=(0, 0, 1)),
        ]

        hw = {'head': 1}
        self.HEAD = [
            r((0, 1.380, 0.038), 0.040, 0.044, {'neck': 1}),
            r((0, 1.418, 0.046), 0.041, 0.050, {'neck': 0.5, 'head': 0.5}, rz_back=0.058),
            r((0, 1.437, HZ), 0.040, 0.073, hw, rz_back=0.072),
            r((0, 1.458, HZ), 0.055, 0.084, hw, rz_back=0.084),
            r((0, 1.482, HZ), 0.066, 0.088, hw, rz_back=0.092),
            r((0, 1.512, HZ), 0.073, 0.089, hw, rz_back=0.098),
            r((0, 1.546, HZ), 0.075, 0.092, hw, rz_back=0.100),
            r((0, 1.580, HZ), 0.070, 0.085, hw, rz_back=0.092),
            r((0, 1.610, HZ), 0.050, 0.058, hw, rz_back=0.064),
            r((0, 1.625, HZ), 0.022, 0.026, hw),
        ]
        # Cabelo: um tubo do alto da cabeça até a cintura, colado ao corpo; o alfa abre o rosto e as mechas
        self.HAIR = [
            r((0, 1.642, HZ), 0.024, 0.028, hw),
            r((0, 1.629, HZ), 0.055, 0.063, hw, rz_back=0.069),
            r((0, 1.598, HZ), 0.077, 0.092, hw, rz_back=0.099),
            r((0, 1.555, HZ), 0.082, 0.099, hw, rz_back=0.107),
            r((0, 1.500, HZ), 0.083, 0.098, hw, rz_back=0.106),
            r((0, 1.440, 0.052), 0.082, 0.094, {'head': 0.6, 'neck': 0.4}, rz_back=0.100),
            r((0, 1.385, 0.040), 0.090, 0.094, {'neck': 0.4, 'chest': 0.6}, rz_back=0.098),
            r((0, 1.300, 0.030), 0.110, 0.116, {'chest': 1}, rz_back=0.120),
            r((0, 1.180, 0.014), 0.110, 0.120, {'chest': 1}, rz_back=0.120),
            r((0, 1.070, 0.002), 0.100, 0.106, {'chest': 0.5, 'spine': 0.5}, rz_back=0.108),
            r((0, 0.990, 0.000), 0.092, 0.102, {'spine': 0.7, 'hips': 0.3}, rz_back=0.110),
        ]
        # Tenkan: a faixa em volta da cabeça, por cima do cabelo, e o triângulo de pé na testa
        self.BAND = [
            r((0, 1.560, HZ), 0.087, 0.104, hw, rz_back=0.112),
            r((0, 1.575, HZ), 0.087, 0.104, hw, rz_back=0.112),
            r((0, 1.590, HZ), 0.083, 0.099, hw, rz_back=0.106),
        ]
        tilt = Vector((0, 0.25, 0.97)).normalized()
        self.TENKAN = [r((0, y, HZ + z), rx, 0.0035, hw, f_axis=tuple(tilt), power=0.6) for y, z, rx in (
            (1.578, 0.106, 0.048), (1.610, 0.100, 0.034), (1.640, 0.092, 0.017), (1.667, 0.082, 0.002))]

        SX = AX + 0.010   # a manga pende um pouco para fora do braço
        self.SLEEVE = [
            r((AX - 0.050, 1.356, AZ), 0.026, 0.040, {'chest': 0.6, 'upperArm_L': 0.4}),
            r((AX - 0.016, 1.332, AZ), 0.040, 0.054, {'chest': 0.25, 'upperArm_L': 0.75}),
            r((AX + 0.002, 1.270, AZ), 0.044, 0.057, {'upperArm_L': 1}, rz_back=0.063),
            r((SX, 1.170, AZ), 0.045, 0.058, {'upperArm_L': 1}, rz_back=0.077),
            r((SX, 1.105, AZ), 0.045, 0.058, {'upperArm_L': 0.7, 'forearm_L': 0.3}, rz_back=0.087),
            r((SX, 1.080, AZ), 0.045, 0.058, {'upperArm_L': 0.5, 'forearm_L': 0.5}, rz_back=0.091),
            r((SX, 1.050, AZ), 0.045, 0.058, {'upperArm_L': 0.2, 'forearm_L': 0.8}, rz_back=0.097),
            r((SX, 0.980, AZ), 0.045, 0.058, {'forearm_L': 1}, rz_back=0.111),
            r((SX, 0.910, AZ), 0.044, 0.057, {'forearm_L': 1}, rz_back=0.123),
            r((SX, 0.845, AZ), 0.042, 0.056, {'forearm_L': 1}, rz_back=0.129),
        ]
        self.FOREARM = [
            r((AX, 0.990, AZ), 0.026, 0.028, {'forearm_L': 1}),
            r((AX, 0.900, AZ), 0.023, 0.025, {'forearm_L': 1}),
            r((AX, 0.850, AZ), 0.021, 0.025, {'forearm_L': 0.5, 'hand_L': 0.5}),
        ]
        hd = {'hand_L': 1}
        self.HAND = [
            r((AX, 0.850, AZ + 0.000), 0.019, 0.026, hd),
            r((AX, 0.810, AZ + 0.004), 0.018, 0.038, hd),
            r((AX, 0.770, AZ + 0.008), 0.017, 0.041, hd),
            r((AX, 0.740, AZ + 0.010), 0.016, 0.040, hd),
            r((AX, 0.710, AZ + 0.012), 0.013, 0.035, hd),
            r((AX, 0.680, AZ + 0.016), 0.008, 0.022, hd),
        ]
        self.THUMB = self.tube([(AX - 0.004, 0.815, AZ + 0.034), (AX - 0.008, 0.782, AZ + 0.054), (AX - 0.010, 0.752, AZ + 0.060)],
                               [0.012, 0.011, 0.006], hd, ref=(1, 0, 0))

        # Hishaku: cabo comprido e, na ponta, o copo cilíndrico atravessado pelo cabo
        grip = Vector(GRIP)
        d = Vector((0, -0.5, 0.866))
        n = Vector((0, 0.866, 0.5))
        ww = {'weapon': 1}
        side = (1, 0, 0)
        self.HANDLE = [ring(grip - d * 0.10, 0.010, 0.010, ww, u_axis=side, f_axis=n), ring(grip + d * 0.44, 0.009, 0.009, ww, u_axis=side, f_axis=n)]
        c = grip + d * 0.47
        self.CUP = [
            ring(c - n * 0.036, 0.041, 0.041, ww, u_axis=side, f_axis=d),
            ring(c + n * 0.036, 0.043, 0.043, ww, u_axis=side, f_axis=d),
            ring(c + n * 0.036, 0.036, 0.036, ww, u_axis=side, f_axis=d),
            ring(c - n * 0.022, 0.034, 0.034, ww, u_axis=side, f_axis=d),
        ]

    # ---------- relevo ----------
    def shifted(self, P):
        Q = P.copy()
        Q[..., 1] += FACE_DY
        return Q

    def head_disp(self, U, V, P):
        y = P[..., 1]
        du = U - 0.5
        h = super().head_disp(U, V, self.shifted(P))
        for s in (-1, 1):
            h = h - 0.0050 * gauss(du - s * 0.060, 0.040) * gauss(y - (EYE_Y + 0.002), 0.016)      # olhos fundos
            h = h - 0.0045 * gauss(du - s * 0.110, 0.045) * gauss(y - 1.466, 0.020)                # bochechas encovadas
        return h

    def head_micro(self, U, V, P):
        h = super().head_micro(U, V, self.shifted(P))
        mo = (np.abs(U - 0.5) / 0.036) ** 2 + ((P[..., 1] - 1.456 + 0.10 * np.abs(U - 0.5)) / 0.0058) ** 2
        return h - 0.0016 * (1 - smoothstep(0.55, 0.9, mo))                                            # boca entreaberta

    def body_disp(self, U, V, P):
        s = self.seed
        y = P[..., 1]
        h = 0.0060 * fold_field(U, y, 9, 2.5, s + 1, 0.04) * (1 - smoothstep(0.70, 0.95, y))                   # pregas que escorrem
        h = h + 0.0040 * fold_field(U, y, 6, 8, s + 2, 0.3) * band(y, 1.10, 0.20, 0.08)                        # tronco
        h = h + 0.0050 * gauss(y - (CORD_Y - 0.020), 0.014) * (0.6 + 0.4 * fold_field(U, y, 7, 6, s + 3))     # franzido sob o cordão
        h = h + 0.0030 * gauss(y - (CORD_Y + 0.022), 0.012) * (0.6 + 0.4 * fold_field(U, y, 7, 6, s + 4))
        return h

    def body_micro(self, U, V, P):
        y = P[..., 1]
        drips = fold_field(U, y, 40, 4, self.seed + 5) * (1 - smoothstep(0.4, 1.0, y))                         # vincos miúdos do pano molhado
        return self.cloth_micro(self.seed + 6, girth=0.8)(U, V, P) + 0.0006 * drips

    def hair_disp(self, U, V, P):
        y = P[..., 1]
        below = 1 - smoothstep(1.48, 1.56, y)
        return 0.0060 * fold_field(U, y, 14, 3, self.seed + 31) * below + 0.0020 * fold_field(U, y, 10, 6, self.seed + 32) * (1 - below)

    def hair_micro(self, U, V, P):
        y = P[..., 1]
        return 0.0006 * np.sin(U * 2 * np.pi * 56 + 3 * perlin2(U * 8, y * 4, (8, None), self.seed + 33))

    def sleeve_disp(self, U, V, P):
        y = P[..., 1]
        return 0.0045 * fold_field(U, y, 5, 4, self.seed + 41, 0.2) * smoothstep(1.30, 1.15, y)

    def open_hand_micro(self, U, V, P):
        z = P[..., 2] - AZ
        grooves = np.maximum.reduce([band(z, zz, 0.0018, 0.0016) for zz in (-0.010, 0.008, 0.026)])
        return -0.0012 * grooves * smoothstep(0.40, 0.55, V)

    def wood_micro(self, U, V, P):
        return 0.0004 * perlin2(U * 6, V * 40, (6, None), self.seed + 61)

    # ---------- pintura ----------
    def cloth(self, base, U, y, seed, girth=0.5, period=8):
        drape = fbm2(U * period, y * 1.6, 3, (period, None), seed + 3)
        blot = fbm2(U * period, y * 9, 3, (period, None), seed + 5)
        return shade(base, 0.95 + 0.20 * drape + 0.07 * blot)

    def dpaint_body(self, U, V, P):
        c = self.c
        y = P[..., 1]
        du = np.abs(U - 0.5)
        col = self.cloth(c['kimono'], U, y, self.seed + 1)
        sides = np.maximum(band(U, 0.25, 0.07, 0.06), band(U, 0.75, 0.07, 0.06))
        col = mix(col, c['kimono_shade'], sides * smoothstep(0.86, 1.05, y) * (1 - smoothstep(1.30, 1.36, y)) * 0.5)
        col = mix(col, c['kimono_shade'], smoothstep(0.30, 0.5, du) * 0.25)
        # o V do peito, aberto entre as abas da gola
        over = 0.580 + (0.452 - 0.580) * (y - 1.03) / 0.37
        under = 0.480 + (0.548 - 0.480) * (y - 1.24) / 0.16
        opening = (U > over + 0.02) & (U < under - 0.01) & (y > 1.26)
        chest = shade(c['skin'], 0.72 + 0.08 * fbm2(U * 12, y * 30, 3, (12, None), 6))
        chest = mix(chest, c['skin_dark'], np.clip((1 - smoothstep(1.26, 1.39, y)) * 0.7, 0, 1))
        col = np.where(opening[..., None], chest, col)
        # encardido e a água que sobe da barra, com a linha da maré
        col = mix(col, c['grime'], smoothstep(0.0, 0.55, fbm2(U * 8, y * 9, 4, (8, None), 9)) * 0.42)
        level = 0.50 + 0.26 * fbm2(U * 6, y * 0, 3, (6, None), 11) + 0.05 * perlin2(U * 24, y * 0, (24, None), 12)
        wet = 1 - smoothstep(level - 0.05, level + 0.03, y)
        col = mix(col, shade(c['wet'], 0.90 + 0.15 * fbm2(U * 9, y * 3, 2, (9, None), 13)), wet * 0.78)
        col = col * (1 - 0.22 * band(y, level, 0.012, 0.014))[..., None]
        col = col * (1 - 0.35 * (1 - smoothstep(0.0, 0.22, y)))[..., None]
        col = col * (1 - 0.30 * band(y, CORD_Y - 0.020, 0.008, 0.008))[..., None]
        # a barra rasgada: farrapos compridos e rasgos que sobem
        tatter = np.abs(np.sin(U * np.pi * 8 + 2.4 * perlin2(U * 5, y * 0, (5, None), 13)))
        tear = 0.012 + 0.21 * tatter ** 1.6 * (0.55 + 0.45 * np.abs(np.sin(U * np.pi * 3 + 0.7)))
        rip = band(np.mod(U * 5 + 0.3 + 0.03 * np.sin(y * 40), 1.0), 0.5, 0.035 * (1 - smoothstep(0.10, 0.34, y)), 0.004)
        return col, ((y > tear) & (rip < 0.5)).astype(float)

    def dpaint_collar(self, U, V, P):
        col = self.cloth(self.c['kimono'], U, V * 0.3, self.seed + 7) * 1.05
        return mix(col, self.c['grime'], smoothstep(0.1, 0.6, fbm2(U * 3, V * 4, 2, (3, None), 8)) * 0.3)

    def dpaint_cord(self, U, V, P):
        return shade(self.c['cord'], 0.85 + 0.25 * (np.mod(U * 40 + P[..., 1] * 60, 1.0) > 0.5))

    def dpaint_head(self, U, V, P):
        c = self.c
        y = P[..., 1]
        du = np.abs(U - 0.5)
        col = shade(c['skin'], 0.98 + 0.07 * fbm2(U * 12, y * 12, 3, (12, None), 21))
        col = mix(col, c['skin_dark'], smoothstep(0.10, 0.22, du) * 0.40)
        cheek = np.exp(-(((du - 0.105) / 0.040) ** 2) - (((y - 1.468) / 0.024) ** 2))
        col = mix(col, c['skin_dark'], cheek * 0.45)
        col = col * (1 - 0.45 * (1 - smoothstep(1.415, 1.441, y)))[..., None]
        socket = np.exp(-(((du - 0.060) / 0.046) ** 2) - (((y - (EYE_Y + 0.001)) / 0.023) ** 2))
        col = mix(col, c['socket'], np.clip(socket * 1.25, 0, 1) * 0.90)
        eu = (du - 0.060) / 0.031
        ey = (y - EYE_Y) / 0.0085 + 0.35 * eu
        col = mix(col, srgb('#050606'), 1 - smoothstep(0.75, 1.0, eu ** 2 + ey ** 2))
        dull = ((du - 0.058) / 0.0075) ** 2 + ((y - EYE_Y) / 0.0040) ** 2
        col = mix(col, srgb('#7f8a86'), (1 - smoothstep(0.5, 1.0, dull)) * 0.15)
        brow = band(y, 1.533 - 0.10 * (du - 0.03), 0.0028, 0.002) * smoothstep(0.022, 0.032, du) * (1 - smoothstep(0.090, 0.105, du))
        col = mix(col, srgb('#1a1c1c'), brow * 0.7)
        col = mix(col, c['socket'], np.exp(-((du / 0.020) ** 2) - (((y - 1.4715) / 0.0035) ** 2)) * 0.6)   # sob o nariz
        mo = (du / 0.036) ** 2 + ((y - 1.4560 + 0.10 * du) / 0.0058) ** 2
        col = mix(col, c['lip'], (1 - smoothstep(1.0, 2.2, mo)) * 0.75)
        col = mix(col, srgb('#0d0a0b'), 1 - smoothstep(0.55, 0.9, mo))
        scalp = np.maximum(smoothstep(0.195, 0.225, du) * smoothstep(1.43, 1.45, y), smoothstep(1.558, 1.570, y))
        hair = shade(c['hair'], 0.9 + 0.5 * perlin2(U * 60, y * 4, (60, None), 23))
        return mix(col, hair, scalp)

    def dpaint_hair(self, U, V, P):
        c = self.c
        y = P[..., 1]
        du = np.abs(U - 0.5)
        strands = perlin2(U * 56, V * 2.5, (56, None), 31)
        clumps = perlin2(U * 14, V * 1.5, (14, None), 33)
        col = shade(c['hair'], 0.85 + 0.9 * np.clip(strands, 0, 1) + 0.5 * clumps)
        sheen = band(y, 1.585, 0.030, 0.03) + 0.6 * band(y, 1.30, 0.05, 0.05)
        col = mix(col, c['hair_sheen'], np.clip(sheen * (0.35 + 0.65 * np.clip(strands + 0.3, 0, 1)), 0, 1) * 0.55)
        # a janela do rosto, abaixo da faixa da testa, estreitando sob o queixo, com mechas soltas por cima
        half = 0.135 + (0.060 - 0.135) * smoothstep(1.47, 1.37, y) + 0.012 * perlin2(U * 0 + 3.3, V * 9, seed=35)
        window = (du < half) & (y < 1.578)
        lock_a = (band(U, 0.575 + 0.012 * np.sin(y * 31), 0.022, 0.002) > 0.5) & (y > 1.455 + 0.05 * np.abs(U - 0.575) / 0.022)
        lock_b = (band(U, 0.425 - 0.010 * np.sin(y * 27), 0.009, 0.002) > 0.5) & (y > 1.49)
        lock_c = (band(U, 0.535 + 0.006 * np.sin(y * 40), 0.006, 0.002) > 0.5) & (y > 1.50)
        window = window & ~(lock_a | lock_b | lock_c)
        length = 0.80 + 0.20 * np.abs(np.sin(U * np.pi * 9 + 2.0 * perlin2(U * 7, V * 0, (7, None), 37)))
        length = length * (0.84 + 0.16 * smoothstep(0.12, 0.30, du))
        gaps = (perlin2(U * 40, V * 1.2, (40, None), 39) > 0.25) & (V > 0.62 * length)
        return col, ((V < length) & ~window & ~gaps).astype(float)

    def dpaint_sleeve(self, U, V, P):
        c = self.c
        y = P[..., 1]
        col = self.cloth(c['kimono'], U, y, self.seed + 41, period=4)
        col = mix(col, c['kimono_shade'], (band(U, 0.0, 0.10, 0.08) + band(U, 1.0, 0.10, 0.08)) * 0.6)
        col = mix(col, c['grime'], smoothstep(0.1, 0.6, fbm2(U * 4, y * 10, 3, (4, None), 43)) * 0.28)
        level = 1.02 + 0.10 * fbm2(U * 4, y * 0, 3, (4, None), 44)
        col = mix(col, c['wet'], (1 - smoothstep(level - 0.04, level + 0.03, y)) * 0.6)
        col = col * (1 - 0.25 * smoothstep(0.90, 1.0, V))[..., None]
        tear = 0.94 + 0.06 * np.abs(np.sin(U * np.pi * 6 + 2.0 * perlin2(U * 4, V * 0, (4, None), 45)))
        return col, (V < tear).astype(float)

    def dpaint_skin(self, U, V, P):
        col = shade(self.c['skin'], 0.92 + 0.10 * fbm2(U * 4, V * 6, 3, (4, None), 51))
        return mix(col, self.c['skin_dark'], 0.25 + 0.25 * (1 - V))

    def dpaint_hand(self, U, V, P):
        c = self.c
        z = P[..., 2] - AZ
        col = shade(c['skin'], 0.94 + 0.09 * fbm2(U * 6, V * 6, 3, (6, None), 53))
        grooves = np.maximum.reduce([band(z, zz, 0.0018, 0.0016) for zz in (-0.010, 0.008, 0.026)])
        col = mix(col, c['skin_dark'], grooves * smoothstep(0.40, 0.55, V) * 0.8)
        col = mix(col, c['skin_dark'], (1 - smoothstep(0.0, 0.25, V)) * 0.35)
        return mix(col, srgb('#5d6470'), smoothstep(0.88, 0.97, V) * 0.5)

    def dpaint_thumb(self, U, V, P):
        return mix(shade(self.c['skin'], 0.95 + 0.05 * V), srgb('#5d6470'), smoothstep(0.75, 0.95, V) * 0.5)

    def dpaint_wood(self, U, V, P):
        c = self.c
        grain = perlin2(U * 6, V * 40, (6, None), 61)
        col = shade(c['wood'], 0.85 + 0.25 * grain + 0.08 * perlin2(U * 24, V * 24, (24, None), 62))
        return mix(col, c['wood_dark'], smoothstep(0.25, 0.7, fbm2(U * 4, V * 5, 3, (4, None), 63)) * 0.6)

    def dpaint_tenkan(self, U, V, P):
        c = self.c
        col = shade(c['tenkan'], 0.95 + 0.08 * perlin2(U * 16, V * 4, (16, None), 71))
        return mix(col, c['grime'], smoothstep(0.2, 0.7, fbm2(U * 6, V * 2, 2, (6, None), 72)) * 0.25)

    # ---------- montagem ----------
    def surfaces(self):
        s = self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 20, 15, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.004)
        wood_v = ring_vs(self.CUP)
        center = [
            Surface(self.TORSO, R['body'], 22, 22, disp=self.body_disp, micro=self.body_micro),
            Surface(self.CORD, R['cord'], 18, 2, micro=self.rope_micro, lip_start=(0.003, 0.002), lip_end=(0.003, 0.002)),
            Surface(self.COLLAR[0], R['collar'], 4, 8, micro=self.cloth_micro(s + 9, 0.6, girth=0.05), cap_start=True, cap_end=True),
            Surface(self.COLLAR[1], R['collar'], 4, 5, cap_start=True, cap_end=True),
            head,
            Surface(self.HAIR, R['hair'], 20, 18, disp=self.hair_disp, micro=self.hair_micro, cap_start=True),
            Surface(self.BAND, R['band'], 18, 2, micro=self.cloth_micro(s + 72, 0.6, girth=0.6), lip_start=(0.003, 0.002), lip_end=(0.003, 0.002)),
            Surface(self.TENKAN, R['tenkan'], 6, 3, micro=self.cloth_micro(s + 71, 0.5, girth=0.1), cap_end=True),
            Surface(self.HANDLE, R['wood'], 6, 2, micro=self.wood_micro, cap_start=True, cap_end=True),
            Surface(self.CUP, R['wood'], 14, v_rows=wood_v, linear=True, micro=self.wood_micro, cap_start=True, cap_end=True),
        ]
        limbs = [
            Surface(self.SLEEVE, R['sleeve'], 14, 11, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.4), cap_start=True),
            Surface(self.FOREARM, R['skin'], 6, 3),
            Surface(self.HAND, R['hand'], 8, 6, micro=self.open_hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 3, cap_start=True, cap_end=0.003),
        ]
        return center, limbs

    def painters(self):
        return {
            'body': self.dpaint_body, 'hair': self.dpaint_hair, 'head': self.dpaint_head, 'sleeve': self.dpaint_sleeve,
            'collar': self.dpaint_collar, 'skin': self.dpaint_skin, 'hand': self.dpaint_hand, 'thumb': self.dpaint_thumb,
            'wood': self.dpaint_wood, 'tenkan': self.dpaint_tenkan, 'band': self.dpaint_tenkan, 'cord': self.dpaint_cord,
        }

    def closeups(self):
        return [('face', 1.50, 0.36), ('torso', 1.10, 0.70), ('hands', 0.80, 0.50), ('hem', 0.20, 0.50)]

    def fill(self):
        return self.c['kimono']

    def measures(self, top):
        return {'height': round(top, 3), 'eyes': EYE_Y, 'ladleLength': 0.61}


Funayurei().finish(clay='--clay' in sys.argv)
