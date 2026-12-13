"""
Ume, a barqueira velha da Vila das Palafitas: leva gente de barco de uma região a outra e conhece a
maré melhor que ninguém. Calma, de humor seco, já viu todas as marés. Visual retrô realista (era
PS2): velha miúda de 1,47 m, magra e rija, de ombros estreitos, costas um pouco arredondadas e a
cabeça adiantada (só na forma da malha: o esqueleto é o de sempre, sem rotação).

Rosto de velha: maçãs encovadas, queixo fino, rugas pintadas (pés de galinha, bolsas sob os olhos,
o sulco do nariz à boca, a testa), sobrancelhas grisalhas e ralas. Cabelo branco-acinzentado todo
puxado para trás, num coque baixo na nuca, preso por um grampo de madeira; sem o lenço das aldeãs.

Roupa de trabalho muito lavada: kosode de índigo desbotado (mais claro nos ombros, onde bate o sol),
com remendos costurados em sashiko, curto até o meio da coxa, mangas presas por um cordão de corda
(tasuki); faixa marrom-chá com o nó atrás; calça larga de trabalho (monpe) cinza-acastanhada, franzida
e amarrada no tornozelo; sandálias de palha.

O sinal da profissão: um rolo de corda de barco pendurado na faixa, do lado esquerdo dela; o
cachimbo comprido (kiseru) enfiado na frente da faixa, do lado direito; e o chapéu de palha
(sugegasa) pendurado nas costas por um cordão que passa pelos ombros e dá um nó no peito.

Mesmo corpo, esqueleto e contrato dos aldeões (lib/villager.py): ela entra no jogo como mais um tipo
de aldeão, com a mesma pose em código. As mãos são punhos vazios.

Rodar:  blender -b -P tools/blender/build-ume.py
Gera:   assets-src/ume.blend, assets-src/textures/ume.png e ume-normal.png,
        docs/previews/ume*.png, frontend/public/assets/models/ume.glb,
        frontend/src/data/ume-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-ume.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dela), y = cima, z = frente dela. Metros.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

from lib.mesh import ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, fold_field, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import (  # noqa: E402
    ANKLE, BODY, DRECT, EYE_U, EYE_Y, HEAD_ROWS, HZ, LX, OBI_BOTTOM, OBI_TOP, SLEEVE_END, DetailedVillager, cell, face_dense,
    flat, gauss, shade,
)

HEIGHT = 1.47
SCALE = HEIGHT / BODY

HEM_T = 0.735          # barra do kosode, no meio da coxa
GATHER_Y = 0.142       # onde a calça é franzida e amarrada, logo acima do tornozelo
LEAN = 0.012           # a cabeça vai um pouco para a frente (só a malha)

# Chapéu de palha nas costas: centro da aba, raio, fundura do cone e quanto a aba encosta em cima
HAT_C = (0.0, 1.175, -0.146)
HAT_R, HAT_DEPTH, HAT_TILT = 0.165, 0.070, 8.0
CORD_KNOT_Y = 1.300    # o nó do cordão do chapéu, no peito

RECTS = dict(DRECT)
del RECTS['band']
RECTS['tasuki'] = RECTS.pop('bandtie')
RECTS.update({
    'hat': cell(8, 0, 10, 2),
    'coil': cell(10, 0, 11, 2),
    'kiseru': cell(11, 0, 12, 2),
})

COLORS = {
    'kosode': srgb('#535e6f'),        # índigo desbotado de tanto lavar
    'kosode_sun': srgb('#7a828e'),    # o índigo queimado de sol nos ombros
    'patch': srgb('#45546b'),         # remendo de um índigo mais novo
    'thread': srgb('#d6d0c0'),        # a linha do sashiko
    'collar': srgb('#c6bfac'),
    'obi': srgb('#43362c'),           # marrom-chá
    'apron': srgb('#43362c'),
    'cord': srgb('#a68e66'),          # corda: tasuki e o cordão do chapéu
    'legs': srgb('#6e665a'),          # monpe cinza-acastanhada
    'legs_line': srgb('#585145'),
    'headcloth': srgb('#5c6c82'),
    'headcloth_mark': srgb('#d3ccb9'),
    'skin': srgb('#b98d6e'),          # pele curtida de sol e de rio
    'skin_dark': srgb('#6a4836'),
    'lip': srgb('#9a5d4d'),
    'hair': srgb('#c2bdb2'),          # branco-acinzentado
    'hair_dark': srgb('#8a847a'),
    'brow': srgb('#6a625a'),
    'straw': srgb('#a38c58'),
    'hat': srgb('#b39b63'),           # palha do chapéu
    'rope': srgb('#9c845c'),          # corda de barco, cânhamo
    'brass': srgb('#a8874a'),
    'bamboo': srgb('#4a2c1c'),
}


class Ume(DetailedVillager):
    def __init__(self):
        super().__init__('ume', scale=SCALE, shoulders=0.86, hips=1.0, limbs=0.80, woman=True, colors=COLORS, seed=520)
        self.rects = dict(RECTS)

    # ---------- anéis ----------
    def _rings(self):
        super()._rings()
        r, sh, ls = self.ring, self.sh, self.long_skirt
        k = self.k
        chest, hips = {'chest': 1}, {'hips': 1}

        # Tronco magro, peito chato e costas arredondadas; o kosode acaba no meio da coxa
        self.TORSO = [
            r((0, HEM_T, 0.004), 0.184, 0.146, ls(0.5, 0.95, 0.9), rz_back=0.148),
            r((0, 0.820, 0.004), 0.180, 0.138, ls(0.4, 0.65, 1.0), rz_back=0.142),
            r((0, 0.890, 0.004), 0.174, 0.128, ls(0.2, 0.3, 0.7), rz_back=0.130),
            r((0, 0.965, 0.002), 0.154, 0.114, hips, rz_back=0.116),
            r((0, 1.020, 0.002), 0.144, 0.108, hips, rz_back=0.108),
            r((0, 1.070, 0.002), 0.142, 0.108, {'hips': 0.4, 'spine': 0.6}, rz_back=0.108),
            r((0, 1.160, 0.004), 0.152 * sh, 0.114, {'spine': 0.5, 'chest': 0.5}, rz_back=0.120),
            r((0, 1.270, 0.006), 0.160 * sh, 0.116, chest, rz_back=0.134),
            r((0, 1.360, 0.008), 0.158 * sh, 0.102, chest, rz_back=0.128),
            r((0, 1.410, 0.008), 0.146 * sh, 0.080, chest, rz_back=0.104),
            r((0, 1.430, 0.010), 0.094, 0.062, chest, rz_back=0.078),
            r((0, 1.444, LEAN), 0.050, 0.052, {'chest': 0.5, 'neck': 0.5}, rz_back=0.056),
        ]

        # Cabeça um pouco à frente; queixo e mandíbula finos de velha, o crânio igual
        for i, ring_ in enumerate(self.HEAD):
            ring_['c'].z += (LEAN * 0.5 if i == 0 else LEAN) * k
        for i, f in ((1, 0.93), (2, 0.90), (3, 0.95)):
            self.HEAD[i]['rx'] *= f

        # Calça larga (monpe): folgada na coxa e na canela, franzida e amarrada no tornozelo
        th, sk = {'thigh_L': 1}, {'shin_L': 1}
        self.LEG = [
            r((LX, 0.945, 0.000), 0.066, 0.074, th),                    # some dentro do kosode
            r((LX, 0.840, 0.000), 0.078, 0.092, th),
            r((LX, 0.700, 0.004), 0.077, 0.090, th),
            r((LX, 0.560, 0.006), 0.073, 0.087, {'thigh_L': 0.75, 'shin_L': 0.25}),
            r((LX, 0.485, 0.008), 0.071, 0.084, {'thigh_L': 0.5, 'shin_L': 0.5}),
            r((LX, 0.400, 0.006), 0.067, 0.077, {'thigh_L': 0.2, 'shin_L': 0.8}),
            r((LX, 0.300, 0.002), 0.062, 0.069, sk),
            r((LX, 0.210, 0.000), 0.055, 0.060, sk),                    # o pano estufado sobre a amarra
            r((LX, GATHER_Y + 0.012, 0.002), 0.042, 0.046, sk),
            r((LX, 0.122, 0.002), 0.036, 0.040, sk),
            r((LX, 0.075, 0.002), 0.033, 0.039, {'shin_L': 0.5, 'foot_L': 0.5}),
        ]

        # Faixa estreita da cintura e o nó atrás
        w = {'hips': 0.5, 'spine': 0.5}
        obi_top = OBI_TOP[True]
        self.OBI = [self.around_torso(y, 0.007, w) for y in (OBI_BOTTOM - 0.004, (OBI_BOTTOM + obi_top) / 2, obi_top + 0.004)]
        _, _, back, cz = self.torso_at(1.050)
        zb = cz - back - 0.007 - 0.010
        self.OBI_KNOT = self.tube([(-0.046, 1.050, zb + 0.004), (0, 1.052, zb - 0.007), (0.046, 1.050, zb + 0.004)],
                                  [0.024, 0.030, 0.024], w, flat=[0.009, 0.013, 0.009], ref=(0, 0, -1))
        self.OBI_TAILS = []

        # Cordão das mangas (tasuki), refeito sobre o tronco novo
        path = [(92, 1.262), (52, 1.330), (50, 1.380), (62, 1.410), (118, 1.410), (140, 1.380), (158, 1.340), (180, 1.296), (214, 1.268), (268, 1.262)]
        self.TASUKI = self.tube([self.on_torso(deg, y, 0.004) for deg, y in path], [0.0058] * len(path), chest, ref=(0, 1, 0))

        # Coque baixo na nuca (anéis ao longo de -z) e o grampo de madeira que o atravessa
        hw = {'head': 1}
        bun_y, back = 1.497, (0, 1, 0)
        self.BUN = [r((0, bun_y, z), rx, rx * 0.86, hw, f_axis=back)
                    for z, rx in ((-0.052, 0.022), (-0.066, 0.036), (-0.084, 0.042), (-0.101, 0.036), (-0.112, 0.021), (-0.116, 0.006))]
        self.PIN = self.tube([(-0.060, bun_y + 0.012, -0.090), (0.0, bun_y + 0.006, -0.094), (0.058, bun_y - 0.004, -0.090)],
                             [0.0042, 0.0046, 0.0040], hw, ref=(0, 0, -1))

        # Chapéu de palha (sugegasa) nas costas: cone raso, a aba encostada e a ponta para trás
        s, c = math.sin(math.radians(HAT_TILT)), math.cos(math.radians(HAT_TILT))
        self.hat_f = np.array((0.0, c, s))          # da borda de baixo para a de cima, na aba
        self.hat_a = np.array((0.0, s, -c))         # o eixo, para trás
        profile = [(0.000, 1.00), (0.006, 0.985), (0.024, 0.72), (0.046, 0.42), (0.063, 0.14), (HAT_DEPTH, 0.03)]
        self.HAT = [r(tuple(np.array(HAT_C) + self.hat_a * d), HAT_R * f, None, chest, f_axis=tuple(self.hat_f)) for d, f in profile]

        # Cordão do chapéu: sai do alto da aba, sobe pelas costas, passa pelos ombros e dá um nó no peito
        self.CORDS = []
        for sg in (1, -1):
            start = self.hat_point(sg * 24, 0.010, 0.94)
            path = [start]
            for deg, y, grow in [(150, 1.372, 0.008), (128, 1.408, 0.008), (100, 1.428, 0.007), (72, 1.418, 0.008),
                                 (52, 1.378, 0.008), (34, 1.334, 0.009), (14, CORD_KNOT_Y + 0.006, 0.012)]:
                x, yy, z = self.on_torso(deg, y, grow)
                path.append((sg * x, yy, z))
            self.CORDS.append(self.tube(path, [0.0050] * len(path), chest, ref=(0, 1, 0)))
        _, _, fz = self.on_torso(0, CORD_KNOT_Y, 0.014)
        self.CORD_KNOT = self.tube([(-0.014, CORD_KNOT_Y + 0.002, fz - 0.002), (0, CORD_KNOT_Y, fz + 0.005), (0.014, CORD_KNOT_Y + 0.002, fz - 0.002)],
                                   [0.007, 0.010, 0.007], chest, flat=[0.006, 0.008, 0.006])

        # Rolo de corda pendurado na faixa, na frente do quadril esquerdo dela (x > 0)
        deg = math.radians(38)
        cx, cy, cz2 = self.on_torso(36, 0.905, 0.028)
        t = np.array((math.cos(deg), 0.0, -math.sin(deg)))     # ao longo do corpo, na horizontal
        n = np.array((math.sin(deg), 0.0, math.cos(deg)))      # para fora do corpo
        center = np.array((cx, cy, cz2))
        pts, ws = [], []
        steps = 12
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps + 0.0001
            p = center + t * (0.054 * math.sin(a)) + np.array((0, 1, 0)) * (0.086 * math.cos(a)) + n * (0.006 * math.cos(a))
            pts.append(tuple(p))
            low = 0.5 - 0.5 * math.cos(a)                          # 0 em cima, 1 embaixo
            ws.append({'hips': 1 - 0.45 * low, 'thigh_L': 0.45 * low} if low > 0.01 else {'hips': 1})
        self.COIL = self.tube(pts, [0.019] * len(pts), ws, flat=0.010, ref=tuple(n))
        self.COIL_TIE = self.tube([tuple(center + np.array((0, 0.080, 0)) - t * 0.020), tuple(center + np.array((0, 0.082, 0)) + n * 0.006),
                                   tuple(center + np.array((0, 0.080, 0)) + t * 0.020)], [0.011, 0.012, 0.011], {'hips': 1}, flat=0.016, ref=(0, 1, 0))

        # Cachimbo comprido (kiseru) enfiado na frente da faixa, do lado direito dela (x < 0)
        kp = []
        for deg_, y, grow in [(-5, 0.958, 0.014), (-9, 0.995, 0.016), (-14, 1.050, 0.018), (-19, 1.105, 0.018),
                              (-24, 1.150, 0.013), (-28, 1.186, 0.012), (-29.5, 1.198, 0.017), (-30, 1.203, 0.030)]:
            x, yy, z = self.on_torso(-deg_, y, grow)
            kp.append((-x, yy, z))
        self.KISERU = self.tube(kp, [0.0046, 0.0044, 0.0040, 0.0040, 0.0040, 0.0050, 0.0075, 0.0085], {'hips': 0.5, 'spine': 0.5}, ref=(1, 0, 0))

    def hat_point(self, deg, d, f):
        """Ponto da aba do chapéu: `deg` graus a partir do alto (positivo para o lado esquerdo dela), `d` para trás, `f` do raio."""
        a = math.radians(deg)
        u = np.array((1.0, 0.0, 0.0))
        p = np.array(HAT_C) + self.hat_a * d + (u * math.sin(a) + self.hat_f * math.cos(a)) * HAT_R * f
        return tuple(p)

    # ---------- cabelo e rosto ----------
    def hair_mask(self, U, y):
        """Cabelo todo puxado para o coque: a testa alta, as têmporas um pouco entradas, a orelha de fora."""
        du = np.abs(U - 0.5)
        edge = np.interp(du, [0.0, 0.08, 0.14, 0.19, 0.225, 0.27, 0.31, 0.40, 0.5], [1.614, 1.610, 1.590, 1.572, 1.570, 1.528, 1.492, 1.474, 1.472])
        return smoothstep(edge - 0.005, edge + 0.005, y)

    def scarf_mask(self, U, y):
        return np.zeros_like(U)

    def apron(self, U, y):
        z = np.zeros_like(U)
        return z, z

    def wrinkles(self, U, y):
        """Rugas, de 0 a 1: pés de galinha, sob os olhos, do nariz à boca, cantos da boca e a testa."""
        du = U - 0.5
        a = np.abs(du)
        out = np.zeros_like(U)
        # pés de galinha: três riscos curtos saindo do canto de fora de cada olho
        for slope, dy in ((0.30, 0.0030), (0.02, 0.0005), (-0.28, -0.0020)):
            line = EYE_Y + dy + slope * (a - 0.096)
            out = np.maximum(out, band(y - line, 0.0, 0.0007, 0.0007) * smoothstep(0.093, 0.099, a) * (1 - smoothstep(0.116, 0.128, a)) * 0.9)
        # bolsas sob os olhos: um arco raso logo abaixo da pálpebra de baixo
        for sg in (-1, 1):
            d = du - sg * EYE_U
            arc = EYE_Y - 0.0122 + 4.0 * d ** 2
            out = np.maximum(out, band(y - arc, 0.0, 0.0007, 0.0008) * (1 - smoothstep(0.020, 0.032, np.abs(d))) * 0.75)
        # sulco do nariz ao canto da boca
        t = np.clip((1.516 - y) / (1.516 - 1.476), 0, 1)
        line = 0.034 + 0.026 * t
        out = np.maximum(out, band(a - line, 0.0, 0.0022, 0.0022) * band(y, 1.496, 0.020, 0.004))
        # do canto da boca para baixo
        t = np.clip((1.482 - y) / (1.482 - 1.462), 0, 1)
        out = np.maximum(out, band(a - (0.055 + 0.006 * t), 0.0, 0.0018, 0.0018) * band(y, 1.472, 0.010, 0.004) * 0.6)
        # testa: duas linhas tremidas
        for yy in (1.586, 1.598):
            line = yy + 0.0018 * np.sin(a * 55 + yy * 300)
            out = np.maximum(out, band(y - line, 0.0, 0.0006, 0.0008) * (1 - smoothstep(0.070, 0.095, a)) * smoothstep(0.004, 0.016, a) * 0.6)
        # a prega da pálpebra de cima, um pouco caída para fora
        for sg in (-1, 1):
            d = du - sg * EYE_U
            crease = EYE_Y + 0.0095 - 3.0 * d ** 2 - 0.05 * np.maximum(sg * d, 0)
            out = np.maximum(out, band(y - crease, 0.0, 0.0006, 0.0008) * (1 - smoothstep(0.020, 0.030, np.abs(d))) * 0.55)
        # entre as sobrancelhas
        out = np.maximum(out, band(a, 0.009, 0.0012, 0.0012) * band(y, 1.577, 0.006, 0.003) * 0.5)
        return out * (1 - self.hair_mask(U, y))

    def head_disp(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        du = U - 0.5
        h = super().head_disp(U, V, P) / k
        for s in (-1, 1):
            h = h - 0.0045 * gauss(du - s * 0.118, 0.040) * gauss(y - 1.494, 0.016)                         # face encovada
            h = h + 0.0015 * gauss(du - s * 0.100, 0.030) * gauss(y - 1.530, 0.010)                         # maçã marcada
            h = h - 0.0016 * gauss(du - s * 0.160, 0.030) * gauss(y - 1.565, 0.016)                         # têmpora funda
        return k * h

    def hair_flow(self, U, y):
        """Fios penteados para o coque: no alto correm para trás (riscos verticais na textura), nos lados deitam rumo à nuca."""
        du = np.abs(U - 0.5)
        th = 0.85 * smoothstep(0.13, 0.32, du) * (1 - smoothstep(1.60, 1.66, y))
        phase = (U - 0.5) * 40 * np.cos(th) + np.sign(U - 0.5) * (y - 1.50) * 75 * np.sin(th)
        return np.sin(2 * np.pi * phase + 0.7 * perlin2(U * 8, y * 30, (8, None), self.seed + 31))

    def head_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        hair = self.hair_mask(U, y)
        old = 0.00028 * np.sin(U * 2 * np.pi * 64 + 14 * y + 2 * perlin2(U * 8, y * 30, (8, None), self.seed + 31)) * hair   # os fios da base, retos
        return super().head_micro(U, V, P) - k * old + k * (0.00008 * self.hair_flow(U, y) * hair - 0.0006 * self.wrinkles(U, y))

    def dpaint_head(self, U, V, P):
        """Como a das aldeãs (olhos, sobrancelhas e boca no mesmo lugar, para o retrato), com rugas e manchas de velha."""
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        side = np.sign(U - 0.5)
        dark = c['skin_dark']
        skin = self.skin(U, y, s + 21, 0.55)
        skin = mix(skin, dark, smoothstep(0.15, 0.30, du) * 0.22)
        skin = mix(skin, dark, (1 - smoothstep(1.440, 1.462, y)) * 0.35)
        skin = mix(skin, c['lip'], gauss(du - 0.105, 0.035) * gauss(y - 1.524, 0.014) * 0.18)               # sol nas maçãs
        skin = mix(skin, dark, gauss(du - 0.122, 0.042) * gauss(y - 1.494, 0.018) * 0.32)                    # face encovada
        skin = mix(skin, dark, gauss(du - 0.064, 0.040) * gauss(y - 1.556, 0.011) * 0.36)                    # órbitas
        skin = mix(skin, dark, gauss(du - 0.030, 0.010) * band(y, 1.526, 0.016, 0.010) * 0.30)               # lados do nariz
        skin = mix(skin, dark, gauss(du - 0.160, 0.030) * gauss(y - 1.565, 0.016) * 0.18)                    # têmporas
        # manchas da idade
        for (u0, y0, r0) in ((0.135, 1.556, 0.007), (-0.150, 1.528, 0.006), (0.110, 1.598, 0.005), (-0.090, 1.505, 0.004)):
            spot = np.exp(-(((U - 0.5 - u0) / r0) ** 2 + ((y - y0) / (r0 * 0.6)) ** 2))
            skin = mix(skin, srgb('#7d5139'), smoothstep(0.3, 0.8, spot) * 0.30)
        # rugas: o risco escuro e a luz logo acima dele
        wr = self.wrinkles(U, y)
        skin = mix(skin, srgb('#5a3828'), wr * 0.42)
        ear = gauss(du - 0.255, 0.024) * gauss(y - 1.535, 0.024)
        skin = mix(skin, dark, gauss(du - 0.250, 0.010) * gauss(y - 1.537, 0.012) * 0.6 + smoothstep(0.2, 0.5, ear) * 0.12)
        nostril = gauss(du - 0.020, 0.008) * gauss(y - 1.509, 0.0032)
        skin = mix(skin, srgb('#2a1710'), smoothstep(0.4, 0.8, nostril) * 0.85)
        mouth_y = 1.4880 + 0.03 * du
        skin = mix(skin, c['lip'], band(y, 1.4845, 0.0035, 0.003) * (1 - smoothstep(0.028, 0.042, du)) * 0.45)   # lábios finos
        skin = mix(skin, srgb('#3b1f17'), band(y, mouth_y, 0.0020, 0.0016) * (1 - smoothstep(0.046, 0.056, du)) * 0.85)

        for sgn in (-1, 1):
            cu = 0.5 + sgn * EYE_U
            eu = (U - cu) / 0.0270
            ey = (y - EYE_Y) / 0.0080 - 0.14 * eu * sgn
            e = eu ** 2 + ey ** 2
            inside = e < 1.0
            white = shade(srgb('#d2cabb'), 1 - 0.35 * np.clip(e, 0, 1))
            skin = mix(skin, white, 1 - smoothstep(0.85, 1.0, e))
            iris = ((U - cu) / 0.0125) ** 2 + ((y - EYE_Y) / 0.0072) ** 2
            skin = mix(skin, srgb('#2c1a10'), (1 - smoothstep(0.7, 1.0, iris)) * inside)
            skin = mix(skin, srgb('#080504'), (1 - smoothstep(0.2, 0.4, iris)) * inside)
            glint = ((U - cu + 0.004) / 0.0032) ** 2 + ((y - EYE_Y - 0.0030) / 0.0017) ** 2
            skin = mix(skin, srgb('#ffffff'), (1 - smoothstep(0.6, 1.0, glint)) * 0.7 * inside)
            lid = (1 - smoothstep(1.0, 1.9, e)) * smoothstep(0.6, 1.0, e) * (ey > -0.25)
            skin = mix(skin, srgb('#1a100c'), lid)
            # sobrancelha grisalha e rala, um pouco caída para fora
            brow_y = EYE_Y + 0.0170 - 0.05 * (du - 0.06) ** 2 * 10 - 0.020 * smoothstep(0.07, 0.11, du) * (du - 0.07)
            sparse = 0.75 + 0.25 * np.sin(U * 2 * np.pi * 90 + y * 400)
            brow = band(y, brow_y + 0.002, 0.0024, 0.0018) * smoothstep(0.016, 0.026, du) * (1 - smoothstep(0.098, 0.114, du))
            skin = mix(skin, c['brow'], brow * sparse * (side == sgn))

        col = mix(skin, self.hair_color(U, y), self.hair_mask(U, y))
        # sombra da raiz do cabelo na pele, bem de leve
        edge = self.hair_mask(U, y + 0.006) * (1 - self.hair_mask(U, y))
        return col * (1 - 0.18 * edge)[..., None]

    def hair_color(self, U, y):
        c, s = self.c, self.seed
        strands = self.hair_flow(U, y)
        streak = smoothstep(-0.1, 0.5, perlin2(U * 18, y * 40, (18, None), s + 33))                        # mechas mais escuras
        hair = mix(shade(c['hair'], 1.0 + 0.05 * strands), shade(c['hair_dark'], 1.0 + 0.07 * strands), streak * 0.45)
        return hair * (1 + 0.10 * smoothstep(1.60, 1.68, y))[..., None]

    # ---------- relevo ----------
    def leg_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        h = 0.0040 * fold_field(U, y, 4, 7, s + 41, 0.3) * smoothstep(0.20, 0.30, y)                       # pano folgado
        h = h + 0.0030 * fold_field(U, y, 3, 26, s + 42, 0.5) * gauss(y - 0.49, 0.06)                      # joelho
        h = h + 0.0030 * np.sin(U * 2 * np.pi * 9) * band(y, 0.175, 0.030, 0.020)                          # o franzido sobre a amarra
        return k * h * smoothstep(GATHER_Y - 0.004, GATHER_Y + 0.006, y)

    def leg_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        cloth = smoothstep(ANKLE - 0.002, ANKLE + 0.002, y)
        tie = band(y, GATHER_Y, 0.005, 0.002)
        h = self.cloth_micro(self.seed + 44, girth=0.5)(U, V, P) / k * cloth + 0.0016 * cloth + 0.0012 * tie
        return k * (h + 0.0008 * np.sin(U * 2 * np.pi * 14) * band(y, 0.128, 0.010, 0.004))                # franzido da barra

    def bun_micro(self, U, V, P):
        return self.k * (0.0009 * np.sin(U * 2 * np.pi * 12 + 9 * V) + 0.0004 * perlin2(U * 20, V * 10, (20, None), self.seed + 84))

    def hat_micro(self, U, V, P):
        k = self.k
        radial = np.sin(U * 2 * np.pi * 48)
        rings = np.sin(V * 2 * np.pi * 9)
        rim = band(V, 0.03, 0.04, 0.02)
        return k * (0.0006 * radial + 0.0008 * rings * (1 - rim) + 0.0016 * rim)

    def coil_micro(self, U, V, P):
        strands = np.abs(np.sin(U * 2 * np.pi * 1.5))            # três voltas de corda lado a lado
        twist = np.sin((U * 6 + V * 90) * 2 * np.pi)
        return self.k * (-0.0018 * (1 - strands) + 0.0006 * twist)

    # ---------- remendos ----------
    def patch(self, U, y):
        """Dois remendos de índigo mais novo, costurados em sashiko: na frente esquerda e no quadril direito."""
        inside = np.zeros(np.shape(U), dtype=bool)
        stitch = np.zeros(np.shape(U), dtype=bool)
        for u0, y0, hu, hy in ((0.665, 0.880, 0.050, 0.050), (0.300, 0.820, 0.040, 0.040)):
            px, py = (U - u0) / hu, (y - y0) / hy
            ins = (np.abs(px) < 1) & (np.abs(py) < 1)
            border = ins & ((np.abs(px) > 0.84) | (np.abs(py) > 0.84)) & (np.mod((px + py) * 6, 1.0) < 0.5)
            rows = ins & (np.abs(np.mod(py * 3.5, 1.0) - 0.5) < 0.07) & (np.mod(px * 9, 1.0) < 0.55) & (np.abs(px) < 0.75)
            inside |= ins
            stitch |= border | rows
        return inside, stitch

    # ---------- pintura ----------
    def dpaint_torso(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        col = self.cloth(c['kosode'], U, y, s + 1, 0.9)
        sun = smoothstep(1.20, 1.42, y) * (0.55 + 0.45 * smoothstep(-0.3, 0.4, perlin2(U * 8, y * 10, (8, None), s + 11)))
        col = mix(col, self.cloth(c['kosode_sun'], U, y, s + 12, 0.9), sun * 0.55)                          # desbotado de sol
        streaks = perlin2(U * 40, y * 4, (40, None), s + 13)
        col = col * (1 + 0.06 * streaks)[..., None]                                                         # o fio gasto, mais claro aqui e ali
        col = col * (1 - 0.10 * smoothstep(0.30, 0.48, du))[..., None]
        inside, stitch = self.patch(U, y)
        col = np.where(inside[..., None], self.cloth(c['patch'], U, y, s + 2, 0.9), col)
        col = np.where(stitch[..., None], flat(c['thread'], U) * 0.95, col)
        skin_mask, edge, over = self.collar(U, y)
        skin = self.skin(U, y, s + 3, 0.9) * 0.93
        skin = mix(skin, c['skin_dark'], (1 - smoothstep(1.30, 1.40, y)) * 0.35 + smoothstep(1.425, 1.444, y) * 0.35)
        col = np.where(skin_mask[..., None], skin, col)
        col = mix(col, self.cloth(c['collar'], U, y, s + 4, 0.9), edge)
        col = col * (1 - 0.16 * band(y, 0.955, 0.010, 0.012))[..., None]                                     # o pano junta sob a faixa
        col = col * (1 - 0.10 * smoothstep(1.02, 1.30, y) * (1 - smoothstep(1.30, 1.36, y)) * (du > 0.36))[..., None]   # o chapéu sombreia as costas
        return col * (1 - 0.25 * band(y, HEM_T + 0.022, 0.004, 0.003))[..., None]                            # bainha

    def dpaint_sleeve(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        col = self.cloth(c['kosode'], U, y, s + 51, 0.35)
        col = mix(col, self.cloth(c['kosode_sun'], U, y, s + 52, 0.35), smoothstep(1.24, 1.40, y) * 0.5)
        return col * (1 - 0.25 * band(y, SLEEVE_END + 0.014, 0.004, 0.003))[..., None]                       # bainha

    def dpaint_forearm(self, U, V, P):
        col = super().dpaint_forearm(U, V, P)
        y = P[..., 1] / self.k
        veins = band(np.abs(U - 0.5), 0.10, 0.006, 0.006) * smoothstep(0.90, 0.95, y) * (1 - smoothstep(1.02, 1.08, y))
        return mix(col, self.c['skin_dark'], veins * 0.18)                                                   # o braço rijo, de veia aparente

    def dpaint_leg(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        ankle = self.skin(U, y, s + 47) * 0.90
        col = self.cloth(c['legs'], U, y, s + 41, 0.5)
        stripes = band(np.mod(U * 16 + 0.15 * perlin2(U * 16, y * 6, (16, None), s + 45), 1.0), 0.5, 0.07, 0.05)
        col = mix(col, self.cloth(c['legs_line'], U, y, s + 46, 0.5), stripes * 0.55)                       # listras miúdas do tecido
        col = col * (1 - 0.18 * band(y, 0.175, 0.030, 0.020) * (0.5 + 0.5 * np.sin(U * 2 * np.pi * 9)))[..., None]   # franzido
        col = col * (1 - 0.12 * smoothstep(0.35, 0.10, y))[..., None]                                        # lama da beira d'água
        tie = band(y, GATHER_Y, 0.005, 0.002)
        col = mix(col, shade(c['cord'], 0.85 + 0.2 * np.sin((U * 3 + y * 300) * 2 * np.pi)), tie)
        col = col * (1 - 0.25 * band(y, 0.124, 0.004, 0.003))[..., None]                                     # barra
        return mix(ankle, col, smoothstep(ANKLE - 0.002, ANKLE + 0.002, y))

    def dpaint_bun(self, U, V, P):
        c, s = self.c, self.seed
        strands = np.sin(U * 2 * np.pi * 12 + 9 * V + 1.5 * perlin2(U * 6, V * 8, (6, None), s + 83))
        streak = smoothstep(-0.1, 0.5, perlin2(U * 6, V * 6, (6, None), s + 85))
        hair = mix(shade(c['hair'], 1.0 + 0.18 * strands), shade(c['hair_dark'], 1.0 + 0.2 * strands), streak * 0.5)
        return hair * (1 - 0.15 * smoothstep(0.75, 1.0, V))[..., None]

    def dpaint_hat(self, U, V, P):
        c, s = self.c, self.seed
        grain = perlin2(U * 24, V * 12, (24, None), s + 91)
        col = shade(c['hat'], 0.92 + 0.10 * np.sin(U * 2 * np.pi * 48) + 0.08 * grain)
        col = col * (1 - 0.14 * (0.5 + 0.5 * np.sin(V * 2 * np.pi * 9)))[..., None]                         # voltas da palha
        col = mix(col, srgb('#5d4a2c'), band(V, 0.03, 0.04, 0.02) * 0.75)                                    # a aba debruada
        weather = smoothstep(0.0, 0.6, perlin2(U * 6, V * 4, (6, None), s + 92))
        return mix(col, srgb('#7d6b4a'), weather * 0.35)                                                     # a palha velha, escurecida

    def dpaint_coil(self, U, V, P):
        c = self.c
        twist = np.sin((U * 6 + V * 90) * 2 * np.pi)
        strands = np.abs(np.sin(U * 2 * np.pi * 1.5))
        col = shade(c['rope'], (0.80 + 0.18 * twist) * (0.70 + 0.30 * strands))
        col = mix(col, srgb('#5e4a30'), smoothstep(0.0, 0.7, perlin2(U * 4, V * 20, (4, None), self.seed + 95)) * 0.25)   # sujeira de rio
        return col

    def dpaint_kiseru(self, U, V, P):
        c = self.c
        metal = np.maximum(1 - smoothstep(0.10, 0.12, V), smoothstep(0.80, 0.82, V))
        shine = 0.85 + 0.35 * np.sin(U * 2 * np.pi)
        bamboo = shade(c['bamboo'], 0.95 + 0.12 * np.sin(V * 2 * np.pi * 30))
        bamboo = mix(bamboo, srgb('#2a170e'), np.maximum.reduce([band(V, vv, 0.008, 0.004) for vv in (0.30, 0.52, 0.72)]))   # nós
        col = mix(bamboo, shade(c['brass'], shine), metal)
        return mix(col, srgb('#1a120c'), smoothstep(0.97, 1.0, V))                                           # o fornilho, por dentro

    # ---------- montagem ----------
    def surfaces(self):
        k, s = self.k, self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 24, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006 * k)
        head.v_rows = np.array([head.v_at(y * k) for y in HEAD_ROWS])
        tie = lambda rings, rows, seed: Surface(rings, R['tie'], 6, rows, micro=self.cloth_micro(seed, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        cord = lambda rings, rows: Surface(rings, R['tasuki'], 4, rows, micro=self.rope_micro, cap_start=True, cap_end=True)  # noqa: E731
        center = [
            Surface(self.TORSO, R['torso'], 20, 10, disp=self.torso_disp, micro=self.torso_micro, lip_start=(0.010 * k, 0.012 * k)),
            Surface(self.OBI, R['obi'], 20, 2, micro=self.obi_micro, lip_start=(0.007 * k, 0.003 * k), lip_end=(0.007 * k, 0.003 * k)),
            tie(self.OBI_KNOT, 3, s + 8),
            tie(self.PIN, 2, s + 9),
            head,
            Surface(self.BUN, R['bun'], 8, 5, micro=self.bun_micro, cap_start=True, cap_end=True),
            Surface(self.HAT, R['hat'], 16, v_rows=ring_vs(self.HAT), micro=self.hat_micro, cap_start=True, cap_end=True),
            Surface(self.COIL, R['coil'], 6, 12, micro=self.coil_micro, cap_start=True, cap_end=True),
            Surface(self.COIL_TIE, R['tie'], 6, 2, cap_start=True, cap_end=True),
            Surface(self.KISERU, R['kiseru'], 5, 8, cap_start=True, cap_end=True),
        ]
        limbs = [
            Surface(self.LEG, R['leg'], 10, 8, disp=self.leg_disp, micro=self.leg_micro),
            Surface(self.FOOT, R['foot'], 10, 7, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SOLE, R['sole'], 8, 5, micro=self.sole_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[0], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[1], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 10, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True,
                    lip_end=(0.010 * k, 0.018 * k)),
            Surface(self.FOREARM, R['forearm'], 8, 5),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004 * k),
            cord(self.TASUKI, 9),
        ]
        # o cordão do chapéu fica no meio (os dois lados juntos), dividindo o retângulo do tasuki
        center += [cord(self.CORDS[0], 7), cord(self.CORDS[1], 7), cord(self.CORD_KNOT, 2)]
        return center, limbs

    def painters(self):
        out = super().painters()
        out.update({'hat': self.dpaint_hat, 'coil': self.dpaint_coil, 'kiseru': self.dpaint_kiseru})
        return out

    def closeups(self):
        k = self.k
        return [('face', 1.55 * k, 0.40), ('torso', 1.10 * k, 0.62), ('back', 1.25 * k, 0.62), ('hands', 0.85 * k, 0.50),
                ('feet', 0.16 * k, 0.50)]


Ume().finish(clay='--clay' in sys.argv)
