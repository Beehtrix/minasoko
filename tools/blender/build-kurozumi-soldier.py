"""
Soldado Kurozumi: ashigaru (soldado de infantaria) do daimyo Kurozumi, o inimigo humano comum, que
guarda portões e postos. Visual retrô realista (era PS2): homem adulto de 1,68 m (1,72 m com o
chapéu), corpo firme. Chapéu de guerra cônico e baixo (jingasa) de laca preta com o brasão do clã
em branco na frente (um círculo com um traço), preso por um cordão sob o queixo; couraça de placas
(okegawa-dō) de laca preta com cordões vermelho-escuros, alças sobre os ombros e uma faixa de pano
claro na cintura; saiote de seis painéis de lâminas (kusazuri); mangas e calça cinza-azuladas,
protetores de antebraço (kote) e de canela (suneate) com talas, sandálias de palha. Rosto à mostra,
sério, com a sombra do chapéu sobre os olhos.

A lança (yari) de 2,3 m fica na mão direita, na vertical, com a base no chão. Toda a malha dela
é presa só ao osso `weapon` (filho de `hand_R`, no ponto da empunhadura): o jogo inclina a lança
girando esse osso.

Versão detalhada (o mesmo padrão dos aldeões, lib/villager.py): o corpo, o rosto, as mãos e os pés
são os dos aldeões (o esqueleto é o mesmo do corpo de referência); couraça, saiote, chapéu, guardas
e lança são peças em camadas, com o relevo grande na malha e o fino num normal map de 512 px.

Rodar:  blender -b -P tools/blender/build-kurozumi-soldier.py
Gera:   assets-src/kurozumi-soldier.blend, assets-src/textures/kurozumi-soldier.png e
        kurozumi-soldier-normal.png, docs/previews/kurozumi-soldier*.png,
        frontend/public/assets/models/kurozumi-soldier.glb, frontend/src/data/kurozumi-soldier-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-kurozumi-soldier.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dele), y = cima, z = frente dele. Metros.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import character  # noqa: E402
from lib.mesh import ring, ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import EYE_Y, HEAD_ROWS, DetailedVillager, cell, face_dense, gauss, shade  # noqa: E402

NAME = 'kurozumi-soldier'
AX = 0.192  # centro do braço esquerdo (ombros largos, afastados pela couraça)
LX = 0.090  # centro da perna esquerda
HZ = 0.010
UP = (0, 1, 0)

# A lança: na vertical, logo à frente e por fora do braço direito (lado -x), livre da aba do chapéu
FIST_DX, FIST_DZ = 0.040, 0.045          # quanto o punho direito sai do eixo do braço para abraçar a haste
SPEAR_X = -(AX + FIST_DX + 0.008)
SPEAR_Z = FIST_DZ + 0.012
SPEAR_LEN = 2.30
SPEAR_BLADE = 2.095
GRIP_Y = 0.800                           # altura da empunhadura (meio do punho)

DO_BOTTOM = 0.990   # borda de baixo da couraça
DO_TOP = 1.370      # borda de cima da couraça
DO_PLATES = 6
SASH_Y = 1.048      # meio da faixa de cintura, sobre a couraça
SKIRT_TOP = 0.985   # os painéis do saiote penduram da borda da couraça
SKIRT_CORDS = 0.930 # até aqui, os cordões que os penduram; daí para baixo, as lâminas
SKIRT_HEM = 0.735
PANELS = 6
SUNEATE_TOP = 0.392
SUNEATE_BOTTOM = 0.122
KOTE_TOP = 1.045
KOTE_BOTTOM = 0.878
HAT_TOP = Vector((0, 1.716, 0)).y        # o .json guarda o valor em precisão simples, como antes

RECTS = {
    'head': cell(8, 8, 16, 16),
    'do': cell(0, 10, 8, 16),
    'torso': cell(0, 8, 4, 10),
    'kusazuri': cell(4, 8, 8, 10),
    'hat': cell(0, 3, 6, 8),
    'leg': cell(6, 2, 9, 8),
    'suneate': cell(9, 4, 11, 8),
    'sleeve': cell(11, 4, 14, 8),
    'kote': cell(14, 4, 16, 8),
    'foot': cell(0, 0, 3, 3),
    'sole': cell(3, 0, 5, 3),
    'spear': cell(5, 0, 6, 3),
    'hand': cell(9, 0, 11, 4),
    'thumb': cell(11, 2, 12, 4),
    'cord': cell(12, 2, 13, 4),
    'obi': cell(13, 2, 16, 4),
    'tie': cell(11, 0, 12, 2),
    'strap': cell(12, 0, 14, 2),
    'chin': cell(14, 0, 15, 2),
}

COLORS = {
    'kosode': srgb('#3d4856'),       # mangas e calça cinza-azuladas
    'collar': srgb('#222933'),
    'legs': srgb('#3d4856'),
    'lacquer': srgb('#1b1b20'),
    'lacquer_light': srgb('#4a4c56'),
    'cord': srgb('#7a2a24'),
    'cord_dark': srgb('#48160f'),
    'kote': srgb('#23252b'),
    'iron': srgb('#4b4d54'),
    'obi': srgb('#8d8774'),          # faixa de pano claro
    'skin': srgb('#c9996f'),
    'skin_dark': srgb('#7c5238'),
    'lip': srgb('#8a5a48'),
    'hair': srgb('#16120f'),
    'straw': srgb('#a38c58'),
    'wood': srgb('#6e4c2e'),
    'steel': srgb('#9a9da3'),
    'crest': srgb('#ddd8c8'),
    'headcloth': srgb('#8d8774'),
}


def wrapped_distance(U, u_line):
    return np.abs(np.mod(U - u_line + 0.5, 1.0) - 0.5)


def plate_phase(y):
    """Fase (0 em baixo, 1 em cima) de cada placa da couraça."""
    return np.mod((y - DO_BOTTOM) / ((DO_TOP - DO_BOTTOM) / DO_PLATES), 1.0)


def lame_phase(y):
    """Fase (0 em cima, 1 embaixo) de cada lâmina do saiote."""
    return np.mod((SKIRT_CORDS - y) / ((SKIRT_CORDS - SKIRT_HEM) / 4), 1.0)


class Soldier(DetailedVillager):
    test_poses = [
        character.walk_pose(),
        # estocada: a lança baixa para a frente, o corpo avança
        {'thigh_L': (-45, 0, 0), 'shin_L': (40, 0, 0), 'thigh_R': (25, 0, 0), 'shin_R': (20, 0, 0), 'spine': (10, 0, 0),
         'upperArm_R': (-50, 0, -6), 'forearm_R': (-30, 0, 0), 'upperArm_L': (-60, 0, 10), 'forearm_L': (-40, 0, 0),
         'weapon': (-75, 0, 0)},
        # de joelho, de guarda
        {'thigh_L': (-90, 0, 4), 'shin_L': (95, 0, 0), 'thigh_R': (-10, 0, -4), 'shin_R': (120, 0, 0),
         'upperArm_L': (-30, 0, 6), 'forearm_L': (-40, 0, 0), 'head': (0, 30, 0)},
    ]

    def __init__(self):
        super().__init__(NAME, scale=1.0, shoulders=AX / 0.186, hips=1.0, limbs=1.0, woman=False, colors=COLORS, seed=500)
        self.rects = dict(RECTS)

    def bones(self):
        # o esqueleto de antes: o corpo de referência, com as pernas 2 mm mais afastadas
        return character.mirror_bones([
            ('hips', None, (0, 0.945, 0)),
            ('spine', 'hips', (0, 1.03, 0)),
            ('chest', 'spine', (0, 1.18, 0)),
            ('neck', 'chest', (0, 1.44, 0)),
            ('head', 'neck', (0, 1.50, 0)),
            ('upperArm_L', 'chest', (AX, 1.39, 0)),
            ('forearm_L', 'upperArm_L', (AX, 1.115, 0)),
            ('hand_L', 'forearm_L', (AX, 0.87, 0)),
            ('thigh_L', 'hips', (0.092, 0.905, 0)),
            ('shin_L', 'thigh_L', (0.092, 0.485, 0)),
            ('foot_L', 'shin_L', (0.092, 0.075, 0)),
        ]) + [('weapon', 'hand_R', (SPEAR_X, GRIP_Y, SPEAR_Z))]

    # ---------- anéis ----------
    def torso_weights(self, y):
        """Pesos do tronco na altura y (os dos anéis do corpo, misturados)."""
        ys = [t['c'].y for t in self.TORSO]
        k = int(np.clip(np.searchsorted(ys, y) - 1, 0, len(ys) - 2))
        f = float(np.clip((y - ys[k]) / (ys[k + 1] - ys[k]), 0, 1))
        out = {}
        for t, amount in ((self.TORSO[k], 1 - f), (self.TORSO[k + 1], f)):
            w = t['w'] if isinstance(t['w'], dict) else {'hips': 1}
            for bone, x in w.items():
                out[bone] = out.get(bone, 0.0) + x * amount
        return out

    def armor_ring(self, y, side, front, back=None):
        rx, rz, rb, cz = self.torso_at(y)
        return ring((0, y, cz), rx + side, rz + front, self.torso_weights(y), rz_back=rb + (front if back is None else back))

    def _rings(self):
        super()._rings()
        r, ax = self.ring, self.ax
        for ring_ in self.HEAD:
            ring_['mod'] = None
        # o pano de baixo só aparece no pescoço e nos ombros: basta o tronco até a cintura
        self.TORSO_UNDER = [t for t in self.TORSO if t['c'].y > 0.79]

        # Couraça: um barril de placas, um pouco mais largo embaixo
        ys = np.linspace(DO_BOTTOM, DO_TOP, DO_PLATES + 1)
        self.DO = [self.armor_ring(y, 0.006 + 0.006 * (1 - t), 0.020 + 0.004 * (1 - t), 0.018) for y, t in zip(ys, np.linspace(0, 1, len(ys)))]
        self.DO_V = sorted({v for y in ys[1:-1] for v in (self.v_on(self.DO, y - 0.0025), self.v_on(self.DO, y + 0.0025))} | {0.0, 1.0})

        # Faixa de pano por cima da couraça, com o nó na frente
        sw = self.torso_weights(SASH_Y)
        self.SASH = [self.armor_ring(y, 0.016, 0.030, 0.028) for y in (SASH_Y - 0.022, SASH_Y, SASH_Y + 0.022)]
        for s in self.SASH:
            s['w'] = sw
        zf = self.torso_at(SASH_Y)[1] + 0.034
        self.SASH_KNOT = self.tube([(-0.028, SASH_Y - 0.002, zf - 0.004), (0, SASH_Y - 0.004, zf + 0.010), (0.028, SASH_Y - 0.002, zf - 0.004)],
                                   [0.013, 0.020, 0.013], sw, flat=[0.008, 0.012, 0.008])
        self.SASH_TAILS = [
            self.tube([(-0.006, SASH_Y - 0.014, zf + 0.008), (-0.016, 0.990, zf + 0.014), (-0.022, 0.950, zf + 0.020)],
                      [0.011, 0.014, 0.015], {'hips': 1}, flat=0.0035),
            self.tube([(0.008, SASH_Y - 0.014, zf + 0.009), (0.016, 0.998, zf + 0.016), (0.020, 0.968, zf + 0.020)],
                      [0.011, 0.013, 0.014], {'hips': 1}, flat=0.0035),
        ]

        # Alças laqueadas da couraça sobre os ombros (só a esquerda; a outra é o espelho)
        cw = {'chest': 1}
        self.STRAP = self.tube([(0.098, DO_TOP + 0.004, 0.128), (0.104, 1.410, 0.072), (0.110, 1.431, 0.000), (0.104, 1.410, -0.074),
                                (0.098, DO_TOP + 0.004, -0.118)], [0.017, 0.018, 0.018, 0.018, 0.017], cw, flat=0.004, ref=(0, 1, 1))

        # Saiote: seis painéis soltos, cada um acompanha a coxa do seu lado
        self.PANELS = []
        for i in range(PANELS):
            a = 2 * math.pi * (i + 0.5) / PANELS       # entre a frente e o lado: as pernas passam pelas frestas
            rings = []
            for y, t in ((SKIRT_TOP, 0.0), (SKIRT_CORDS, 0.25), ((SKIRT_CORDS + SKIRT_HEM) / 2, 0.6), (SKIRT_HEM, 1.0)):
                rx = 0.172 + 0.040 * t
                rz = (0.138 if math.cos(a) >= 0 else 0.132) + 0.026 * t
                c = Vector((rx * math.sin(a), y, 0.004 + rz * math.cos(a)))
                tangent = Vector((rx * math.cos(a), 0, -rz * math.sin(a))).normalized()
                normal = Vector((math.sin(a) / rx, 0, math.cos(a) / rz)).normalized()
                half = 0.088 + 0.020 * t
                rings.append(ring(c, half, 0.0055, self.skirt(0.25 + 0.65 * t), rz_back=0.0035, u_axis=tangent, f_axis=normal, power=0.35))
            self.PANELS.append(rings)

        # Calça justa (a dos aldeões) e a guarda da canela por cima
        lw = lambda y: self.LEG[int(np.argmin([abs(t['c'].y - y) for t in self.LEG]))]['w']  # noqa: E731
        lx = self.lx
        self.SUNEATE = [r((lx, y, 0.006 * (1 if y > 0.2 else 0)), rx, rz, lw(y), rz_back=rb)
                        for y, rx, rz, rb in ((SUNEATE_TOP, 0.068, 0.074, 0.070), (0.330, 0.064, 0.070, 0.074),
                                              (0.240, 0.060, 0.062, 0.072), (SUNEATE_BOTTOM + 0.004, 0.046, 0.050, 0.050))]

        # Manga comprida até o punho e a guarda do antebraço por cima
        self.SLEEVE = list(self.ARM)
        self.KOTE = [r((ax, y, 0), rx, rz, w) for y, rx, rz, w in (
            (KOTE_TOP, 0.046, 0.048, {'upperArm_L': 0.1, 'forearm_L': 0.9}), (0.990, 0.044, 0.046, {'forearm_L': 1}),
            (0.930, 0.038, 0.041, {'forearm_L': 1}), (KOTE_BOTTOM, 0.032, 0.036, {'forearm_L': 0.6, 'hand_L': 0.4}))]

        # Mão direita fechada em volta da haste (a esquerda, solta, é a dos aldeões)
        hw = {'hand_R': 1}
        grip = [(0.0, 0.0), (0.55, 0.55), (1.0, 1.0), (1.0, 1.0), (1.0, 1.0)]
        self.HAND_R = [ring((-(h['c'].x + FIST_DX * gx), h['c'].y, h['c'].z + FIST_DZ * gz), h['rx'], h['rz'], hw, rz_back=h['rz_back'])
                       for h, (gx, gz) in zip(self.HAND, grip)]
        self.THUMB_R = [ring((-(t['c'].x + FIST_DX), t['c'].y, t['c'].z + FIST_DZ), t['rx'], t['rz'], hw,
                             u_axis=(-t['u_axis'].x, t['u_axis'].y, t['u_axis'].z), f_axis=(-t['f_axis'].x, t['f_axis'].y, t['f_axis'].z))
                        for t in self.THUMB]

        # Cordão do chapéu: desce pela face e passa debaixo do queixo (metade esquerda)
        h = {'head': 1}
        self.CHIN = self.tube([(0.080, 1.606, 0.008), (0.083, 1.548, 0.016), (0.074, 1.496, 0.034), (0.052, 1.462, 0.058), (0.000, 1.449, 0.072)],
                              [0.0042] * 5, h, ref=(1, 0, 0))

        # Jingasa: do bico para a aba e, por baixo, de volta até a cabeça
        self.HAT = [r((0, y, HZ), rad, rad, h) for y, rad in (
            (HAT_TOP, 0.012), (1.694, 0.062), (1.658, 0.136), (1.612, 0.208), (1.603, 0.206), (1.632, 0.082))]

        # Yari: conto de ferro no chão, haste de madeira, trecho laqueado, colar e ponta
        sw_ = {'weapon': 1}
        self.SPEAR = [ring((SPEAR_X, y, SPEAR_Z), rx, rz, sw_) for y, rx, rz in (
            (0.000, 0.009, 0.009), (0.012, 0.016, 0.016), (0.075, 0.016, 0.016), (0.080, 0.0135, 0.0135),
            (2.020, 0.013, 0.013), (2.026, 0.018, 0.018), (2.086, 0.016, 0.016), (SPEAR_BLADE, 0.021, 0.008),
            (2.225, 0.016, 0.006), (SPEAR_LEN, 0.002, 0.002))]

    @staticmethod
    def v_on(rings, y):
        cs = [t['c'].y for t in rings]
        return float(np.interp(y, cs, ring_vs(rings)))

    # ---------- relevo ----------
    def under_micro(self, U, V, P):
        y = P[..., 1]
        skin, edge, over = self.collar(U, y)
        h = self.cloth_micro(self.seed + 5, girth=0.9)(U, V, P) + 0.0022 * edge + 0.0014 * over
        return np.where(skin, -0.0020, h)

    def do_disp(self, U, V, P):
        f = plate_phase(P[..., 1])
        return 0.0032 * (1 - f) * smoothstep(0.0, 0.08, f)      # a borda de baixo de cada placa salta por cima da de baixo

    def do_micro(self, U, V, P):
        y = P[..., 1]
        f = plate_phase(y)
        du = np.abs(U - 0.5)
        rivets = gauss(f - 0.45, 0.10) * gauss(np.mod(U * 22, 1.0) - 0.5, 0.06)
        laces = band(y, 1.300, 0.012, 0.004) * (np.mod(U * 32, 1.0) < 0.5) * (1 - smoothstep(0.13, 0.16, du))
        edges = band(y, DO_TOP - 0.008, 0.007, 0.003) + band(y, DO_BOTTOM + 0.007, 0.006, 0.003)
        twist = np.sin((U * 64 + y * 40) * 2 * np.pi)
        lac = 0.00008 * perlin2(U * 64, y * 64, (64, None), self.seed + 1)
        return 0.0012 * rivets + (0.0012 + 0.0003 * twist) * np.clip(laces + edges, 0, 1) + lac

    def sash_micro(self, U, V, P):
        y = P[..., 1]
        return -0.0010 * band(y, SASH_Y, 0.003, 0.003) + self.cloth_micro(self.seed + 6, 0.8, girth=1.0)(U, V, P)

    def panel_micro(self, U, V, P):
        y = P[..., 1]
        f = lame_phase(y)
        lames = (0.0016 * f - 0.0012 * (1 - smoothstep(0.0, 0.08, f))) * (y < SKIRT_CORDS)
        cords = (np.mod(U * 18, 1.0) < 0.45) * (y > SKIRT_CORDS + 0.004) * 0.0012
        stitch = (f < 0.20) * gauss(np.mod(U * 3 + 0.5, 1.0) - 0.5, 0.08) * 0.0008 * (y < SKIRT_CORDS)
        return lames + cords + stitch

    def splint_micro(self, count, top, bottom):
        def fn(U, V, P):
            y = P[..., 1]
            g = np.mod(U * count, 1.0)
            bar = band(g, 0.5, 0.30, 0.06)
            ties = band(y, top - 0.030, 0.008, 0.003) + band(y, bottom + 0.030, 0.008, 0.003)
            return 0.0022 * bar + 0.0012 * np.clip(ties, 0, 1) + self.cloth_micro(self.seed + 45, 0.4, girth=0.3)(U, V, P) * (1 - bar)
        return fn

    def splint_disp(self, count):
        def fn(U, V, P):
            return 0.0025 * band(np.mod(U * count, 1.0), 0.5, 0.30, 0.10)
        return fn

    def hat_micro(self, U, V, P):
        vs = ring_vs(self.HAT)
        r = np.hypot(P[..., 0], P[..., 2] - HZ)
        top = V < vs[3]
        ridges = band(np.mod(r / 0.045, 1.0), 0.0, 0.05, 0.05) * top * (r > 0.02)
        x, s = self.crest_xy(U, V)
        crest = np.clip(band(np.hypot(x, s), 0.050, 0.0085, 0.003) + band(s, 0.0, 0.0095, 0.003) * (np.abs(x) < 0.030), 0, 1)
        knob = (r < 0.016) * top
        return 0.0008 * ridges + 0.0008 * crest * top + 0.0020 * knob

    def crest_xy(self, U, V):
        """Posição sobre o cone do chapéu, em metros, a partir do centro do brasão (na frente)."""
        vs = ring_vs(self.HAT)
        radii = [t['rx'] for t in self.HAT]
        slope = [0.0]
        for a, b in zip(self.HAT, self.HAT[1:]):
            slope.append(slope[-1] + math.hypot(b['rx'] - a['rx'], b['c'].y - a['c'].y))
        r = np.interp(V, vs, radii)
        s = np.interp(V, vs, slope)
        s_c = float(np.interp(0.125, radii[:4], slope[:4]))
        return (U - 0.5) * 2 * math.pi * r, s - s_c

    def spear_micro(self, U, V, P):
        y = P[..., 1]
        cord = band(y, 1.85, 0.014, 0.003) + band(y, 2.00, 0.014, 0.003)
        grain = perlin2(U * 8, y * 60, (8, None), self.seed + 81)
        ridge = band(U, 0.5, 0.05, 0.08) * (y > SPEAR_BLADE)
        return 0.0010 * np.clip(cord, 0, 1) * np.sin(y * 160 * 2 * np.pi) ** 2 + 0.00015 * grain * (y < 2.02) + 0.0010 * ridge

    # ---------- pintura ----------
    def lacquer(self, U, y, seed, base=None):
        """Laca preta: quase lisa, com manchas largas de desgaste."""
        base = self.c['lacquer'] if base is None else base
        return shade(base, 1.0 + 0.20 * fbm2(U * 8, y * 6, 3, (8, None), seed) + 0.05 * perlin2(U * 64, y * 64, (64, None), seed + 1))

    def cord_color(self, U, y):
        return shade(self.c['cord'], 0.85 + 0.3 * np.mod(U * 64 + y * 40, 1.0))

    def dpaint_torso(self, U, V, P):
        c = self.c
        y = P[..., 1]
        col = self.cloth(c['kosode'], U, y, self.seed + 1, 0.9)
        skin_mask, edge, over = self.collar(U, y)
        skin = self.skin(U, y, self.seed + 3, 0.9) * 0.93
        col = np.where(skin_mask[..., None], mix(skin, c['skin_dark'], smoothstep(1.425, 1.444, y) * 0.35), col)
        return mix(col, self.cloth(c['collar'], U, y, self.seed + 4, 0.9), edge)

    def dpaint_do(self, U, V, P):
        c = self.c
        y = P[..., 1]
        f = plate_phase(y)
        du = np.abs(U - 0.5)
        col = self.lacquer(U, y, self.seed + 11)
        col = col * (1 + 0.55 * band(f, 0.82, 0.10, 0.08) - 0.40 * (1 - smoothstep(0.0, 0.10, f)))[..., None]   # o rebordo de cada placa
        rivets = gauss(f - 0.45, 0.10) * gauss(np.mod(U * 22, 1.0) - 0.5, 0.06)
        col = mix(col, c['lacquer_light'], smoothstep(0.3, 0.7, rivets) * 0.6)
        col = col * (1 + 0.30 * band(U, 0.41, 0.035, 0.05))[..., None]                                     # brilho largo pintado
        cord = self.cord_color(U, y)
        col = mix(col, cord, band(y, DO_TOP - 0.008, 0.007, 0.003))
        col = mix(col, cord, band(y, DO_BOTTOM + 0.007, 0.006, 0.003))
        laces = band(y, 1.300, 0.012, 0.004) * (np.mod(U * 32, 1.0) < 0.5) * (1 - smoothstep(0.13, 0.16, du))
        return mix(col, cord, laces)

    def dpaint_obi(self, U, V, P):
        y = P[..., 1]
        col = self.cloth(self.c['obi'], U, y, self.seed + 5, 1.0)
        return col * (1 - 0.25 * band(y, SASH_Y, 0.003, 0.003))[..., None]

    def dpaint_tie(self, U, V, P):
        return self.cloth(self.c['obi'], U, V * 0.1, self.seed + 7, 0.1)

    def dpaint_strap(self, U, V, P):
        col = self.lacquer(U, V * 0.3, self.seed + 9) * 1.25
        edge = 1 - smoothstep(0.30, 0.40, np.abs(np.mod(U, 0.5) - 0.25))
        return mix(col, self.cord_color(U, V * 0.3), (1 - edge) * band(np.abs(U - 0.5), 0.25, 0.25, 0.02) * 0)

    def dpaint_kusazuri(self, U, V, P):
        c = self.c
        y = P[..., 1]
        f = lame_phase(y)
        lame = self.lacquer(U, y, self.seed + 13)
        lame = lame * (1 + 0.8 * band(f, 0.30, 0.10, 0.10) - 0.55 * smoothstep(0.86, 1.0, f))[..., None]
        stitch = (f < 0.20) * band(np.mod(U * 3 + 0.5, 1.0), 0.5, 0.20, 0.06)
        cord = self.cord_color(U, y)
        lame = mix(lame, cord, stitch)
        lame = mix(lame, cord, 1 - smoothstep(SKIRT_HEM + 0.008, SKIRT_HEM + 0.013, y))                  # barra
        dark = shade(c['collar'], 0.55 + 0.1 * perlin2(U * 40, y * 40, (40, None), 11))
        hang = np.where((np.mod(U * 18, 1.0) < 0.45)[..., None], cord * 0.9, dark)
        return np.where((y > SKIRT_CORDS)[..., None], hang, lame)

    def splints(self, U, y, count, seed, top, bottom):
        c = self.c
        base = shade(c['kote'], 0.85 + 0.25 * perlin2(U * 40, y * 80, (40, None), seed))
        g = np.mod(U * count, 1.0)
        metal = self.lacquer(U, y, seed + 1) * 1.25 * (1 + 0.9 * band(g, 0.36, 0.06, 0.06))[..., None]
        col = mix(base, metal, band(g, 0.5, 0.30, 0.06))
        ties = np.clip(band(y, top - 0.030, 0.008, 0.003) + band(y, bottom + 0.030, 0.008, 0.003), 0, 1)
        return mix(col, shade(c['cord'], 0.85 + 0.3 * np.mod(U * 20 + y * 120, 1.0)), ties)

    def dpaint_suneate(self, U, V, P):
        return self.splints(U, P[..., 1], 5, self.seed + 45, SUNEATE_TOP, SUNEATE_BOTTOM)

    def dpaint_kote(self, U, V, P):
        return self.splints(U, P[..., 1], 4, self.seed + 55, KOTE_TOP, KOTE_BOTTOM)

    def dpaint_leg(self, U, V, P):
        y = P[..., 1]
        col = self.cloth(self.c['legs'], U, y, self.seed + 41, 0.4)
        ankle = self.skin(U, y, self.seed + 47) * 0.9
        return mix(ankle, col, smoothstep(SUNEATE_BOTTOM - 0.012, SUNEATE_BOTTOM - 0.004, y))

    def dpaint_sleeve(self, U, V, P):
        return self.cloth(self.c['kosode'], U, P[..., 1], self.seed + 51, 0.35)

    def dpaint_hand(self, U, V, P):
        skin = super().dpaint_hand(U, V, P)
        guard = shade(self.c['kote'], 0.9 + 0.3 * fbm2(U * 8, V * 8, 3, (8, None), 63))
        back = 1 - smoothstep(0.20, 0.28, np.abs(U - 0.5))      # o dorso da mão leva a ponta do kote
        return mix(skin, guard, back * (1 - smoothstep(0.30, 0.36, V)))

    def dpaint_head(self, U, V, P):
        col = super().dpaint_head(U, V, P)
        return col * (1 - 0.18 * smoothstep(EYE_Y - 0.016, EYE_Y + 0.026, P[..., 1]))[..., None]           # sombra do chapéu

    def dpaint_chin(self, U, V, P):
        return shade(self.c['obi'], 0.85 + 0.2 * np.sin((U * 3 + V * 30) * 2 * np.pi))

    def dpaint_hat(self, U, V, P):
        c = self.c
        vs = ring_vs(self.HAT)
        r = np.hypot(P[..., 0], P[..., 2] - HZ)
        top = (V < (vs[3] + vs[4]) / 2)
        col = self.lacquer(U, r, self.seed + 31)
        col = col * (1 + 0.6 * band(U, 0.40, 0.03, 0.05))[..., None]
        col = col * (1 - 0.25 * band(np.mod(r / 0.045, 1.0), 0.0, 0.06, 0.05))[..., None]
        col = mix(col, c['lacquer_light'], band(V, vs[3] - 0.012, 0.010, 0.004) * 0.9)                     # friso da aba
        col = mix(col, shade(c['iron'], np.ones_like(U) * 1.2), 1 - smoothstep(0.012, 0.020, r))           # botão do bico
        x, s = self.crest_xy(U, V)
        crest = np.clip(band(np.hypot(x, s), 0.050, 0.0085, 0.003) + band(s, 0.0, 0.0095, 0.003) * (np.abs(x) < 0.030), 0, 1)
        col = mix(col, shade(c['crest'], 0.95 + 0.06 * perlin2(U * 60, V * 60, (60, None), 33)), crest)
        under = shade(c['cord_dark'], 0.9 + 0.3 * fbm2(U * 8, V * 8, 3, (8, None), 35))
        return np.where(top[..., None], col, under)

    def dpaint_spear(self, U, V, P):
        c = self.c
        y = P[..., 1]
        grain = perlin2(U * 8, y * 60, (8, None), 81)
        wood = shade(c['wood'], 0.92 + 0.22 * grain + 0.10 * perlin2(U * 4, y * 9, (4, None), 82))
        iron = shade(c['iron'], 0.9 + 0.25 * grain)
        col = np.where((y < 0.078)[..., None], iron, wood)
        col = np.where((y > 1.84)[..., None], shade(c['lacquer'], 1.2 + 0.3 * grain), col)
        col = mix(col, shade(c['cord'], 0.85 + 0.3 * np.mod(y * 160, 1.0)), np.clip(band(y, 1.85, 0.014, 0.003) + band(y, 2.00, 0.014, 0.003), 0, 1))
        col = np.where((y > 2.022)[..., None], iron * 1.15, col)
        ridge = np.maximum(band(U, 0.5, 0.05, 0.08), wrapped_distance(U, 0.0) < 0.06)
        blade = shade(c['steel'], 0.82 + 0.30 * ridge + 0.06 * grain)
        return np.where((y > SPEAR_BLADE - 0.004)[..., None], blade, col)

    # ---------- montagem ----------
    def surfaces(self):
        s = self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 20, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006)
        rows = [y for y in HEAD_ROWS if y not in (1.462, 1.482, 1.499, 1.519, 1.562, 1.656)]
        head.v_rows = np.array([head.v_at(y) for y in rows])
        do = Surface(self.DO, R['do'], 18, v_rows=self.DO_V, disp=self.do_disp, micro=self.do_micro,
                     lip_start=(0.008, 0.004), lip_end=(0.008, 0.004))
        hat_v = ring_vs(self.HAT)
        hat = Surface(self.HAT, R['hat'], 20, v_rows=sorted(set(hat_v) | {(hat_v[0] + hat_v[1]) / 2, (hat_v[1] + hat_v[2]) / 2, (hat_v[2] + hat_v[3]) / 2}),
                      linear=True, micro=self.hat_micro, cap_start=True)
        tie = lambda rings, rows, seed: Surface(rings, R['tie'], 6, rows, micro=self.cloth_micro(seed, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        center = [
            Surface(self.TORSO_UNDER, R['torso'], 14, 7, micro=self.under_micro),
            do,
            Surface(self.SASH, R['obi'], 18, 2, micro=self.sash_micro, lip_start=(0.006, 0.003), lip_end=(0.006, 0.003)),
            tie(self.SASH_KNOT, 3, s + 8), tie(self.SASH_TAILS[0], 3, s + 9), tie(self.SASH_TAILS[1], 2, s + 10),
            head, hat,
            Surface(self.SPEAR, R['spear'], 6, v_rows=ring_vs(self.SPEAR), linear=True, micro=self.spear_micro, cap_start=True, cap_end=True),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004),
            Surface(self.HAND_R, R['hand'], 10, 6, cap_end=True),
            Surface(self.THUMB_R, R['thumb'], 6, 4, cap_start=True, cap_end=0.004),
        ] + [Surface(p, R['kusazuri'], 6, 4, micro=self.panel_micro, cap_start=True, cap_end=True) for p in self.PANELS]
        limbs = [
            Surface(self.LEG, R['leg'], 10, 8, disp=self.leg_disp, micro=self.cloth_micro(s + 44, girth=0.4)),
            Surface(self.SUNEATE, R['suneate'], 10, 4, disp=self.splint_disp(5), micro=self.splint_micro(5, SUNEATE_TOP, SUNEATE_BOTTOM),
                    lip_start=(0.005, 0.004), lip_end=(0.005, 0.004)),
            Surface(self.FOOT, R['foot'], 8, 7, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SOLE, R['sole'], 8, 5, micro=self.sole_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[0], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[1], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 10, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True),
            Surface(self.KOTE, R['kote'], 8, 3, disp=self.splint_disp(4), micro=self.splint_micro(4, KOTE_TOP, KOTE_BOTTOM),
                    lip_start=(0.004, 0.004), lip_end=(0.004, 0.004)),
            Surface(self.STRAP, R['strap'], 4, 6, micro=self.do_micro),
            Surface(self.CHIN, R['chin'], 4, 4, micro=self.rope_micro),
        ]
        return center, limbs

    def painters(self):
        return {
            'torso': self.dpaint_torso, 'do': self.dpaint_do, 'kusazuri': self.dpaint_kusazuri, 'head': self.dpaint_head,
            'hat': self.dpaint_hat, 'leg': self.dpaint_leg, 'suneate': self.dpaint_suneate, 'sleeve': self.dpaint_sleeve,
            'kote': self.dpaint_kote, 'foot': self.dpaint_foot, 'sole': self.dpaint_sole, 'spear': self.dpaint_spear,
            'hand': self.dpaint_hand, 'thumb': self.dpaint_thumb, 'cord': self.dpaint_cord, 'obi': self.dpaint_obi,
            'tie': self.dpaint_tie, 'strap': self.dpaint_strap, 'chin': self.dpaint_chin,
        }

    def closeups(self):
        return [('face', 1.56, 0.40), ('torso', 1.10, 0.70), ('hands', 0.84, 0.50), ('feet', 0.20, 0.50)]

    def fill(self):
        return self.c['lacquer']

    def measures(self, top):
        return {'height': round(top, 3), 'body': 1.68, 'hatTop': HAT_TOP, 'eyes': EYE_Y, 'spearLength': SPEAR_LEN, 'grip': GRIP_Y}


Soldier().finish(clay='--clay' in sys.argv)
