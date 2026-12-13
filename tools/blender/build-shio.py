"""
Shio, a mergulhadora (ama) da Vila das Palafitas: desce atrás de conchas e acha coisas no fundo
alagado; ensina sobre o mundo submerso. Direta, bem-humorada e forte. Visual retrô realista (era
PS2): mulher de 1,56 m, encorpada, de ombros mais largos e braços mais fortes que os das aldeãs, a
pele queimada de sol (bem mais escura que a das aldeãs).

Roupa de ama (isogi), toda de algodão branco: casaco curto transpassado, de mangas curtas, até o
quadril, preso na cintura por um cordão cru de duas voltas com o nó na frente; por baixo, calção
branco até o meio da coxa. A barra do casaco e a do calção ficam molhadas e manchadas de areia.
Descalça. Na testa, a faixa de pano branco (tenugui) amarrada atrás, com a estrela de proteção
(seiman, a estrela de cinco pontas num traço só) pintada em índigo na frente; o cabelo preto,
puxado para trás num coque baixo e curto, para não boiar. Acima da faixa, os óculos velhos de
mergulho: duas lentes redondas em aro de latão, presos por uma tira de couro.

O sinal da profissão: a sacola de rede (sukari), cheia de conchas, pendurada no quadril direito, e a
espátula de ferro (kaigane) de arrancar abalone, enfiada no cordão do lado esquerdo.

Mesmo corpo, esqueleto e contrato dos aldeões (lib/villager.py): ela entra no jogo como mais um tipo
de aldeão, com a mesma pose em código e as mesmas ferramentas na mão. As mãos são punhos vazios.

Rodar:  blender -b -P tools/blender/build-shio.py
Gera:   assets-src/shio.blend, assets-src/textures/shio.png e shio-normal.png,
        docs/previews/shio*.png, frontend/public/assets/models/shio.glb,
        frontend/src/data/shio-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-shio.py -- --clay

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
    BODY, DRECT, HEAD_ROWS, HZ, LAP_TOP, LX, SLEEVE_END, DetailedVillager, cell, face_dense, gauss, shade,
)

HEIGHT = 1.56
SCALE = HEIGHT / BODY

HEM_T = 0.800          # barra do casaco, no quadril
CUFF_T = 0.690         # barra do calção, no meio da coxa
BELT_Y = (1.012, 1.040)  # o cordão da cintura (embaixo, em cima)
BAND_Y = (1.590, 1.612, 1.634)   # a faixa da testa
STAR_Y = 1.6105        # centro da estrela na faixa
STAR_R = 0.0180        # raio da estrela (até as pontas)
GOGGLE_X, GOGGLE_Y = 0.031, 1.657   # centro das lentes, acima da faixa
STRAP_Y = 1.646        # a tira dos óculos, logo acima da faixa
BAG_DEG = -104         # a sacola de rede, no quadril direito (graus a partir da frente)
IRON_DEG = 36          # a espátula, na frente do quadril esquerdo
KNOT_DEG = -16         # o nó do cordão, na frente, um pouco à direita

RECTS = {n: DRECT[n] for n in ('torso', 'head', 'leg', 'sleeve', 'forearm', 'hand', 'foot', 'thumb', 'tie', 'bandtie', 'cord')}
RECTS.update({
    'band': cell(8, 2, 16, 4),      # a faixa larga: a estrela pede texels na volta
    'obi': cell(8, 0, 10, 2),       # o cordão da cintura
    'goggles': cell(10, 0, 12, 2),  # aro de latão e vidro
    'iron': cell(11, 4, 13, 8),     # a espátula (no lugar da sola: ela anda descalça)
    'bun': cell(13, 4, 16, 6),
    'net': cell(13, 6, 16, 8),      # a sacola de rede
})

COLORS = {
    'kosode': srgb('#d5cfbf'),        # algodão branco do isogi, já meio cru
    'collar': srgb('#c6bea9'),
    'wet': srgb('#8f8b7c'),           # o pano molhado, mais escuro
    'sand': srgb('#a8946c'),          # manchas de areia na barra
    'tenugui': srgb('#e0dbcd'),
    'indigo': srgb('#22346a'),        # a estrela de proteção
    'rope': srgb('#c4b896'),          # cordão da cintura
    'obi': srgb('#c4b896'),
    'net': srgb('#a98d5c'),           # corda da sacola
    'shell_a': srgb('#7b7563'),       # conchas de sazae
    'shell_b': srgb('#a59c8c'),       # abalone, de dentro meio perolado
    'brass': srgb('#b18c45'),
    'patina': srgb('#4f5a3d'),
    'glass': srgb('#1c3034'),
    'strap': srgb('#3a2a1f'),         # tira de couro velho
    'iron': srgb('#4a4946'),
    'rust': srgb('#7a4423'),
    'wood': srgb('#5f4329'),
    'headcloth': srgb('#e0dbcd'),     # (o kit pinta o lenço com isto; nela a máscara é zero)
    'headcloth_mark': srgb('#e0dbcd'),
    'skin': srgb('#a8744e'),          # queimada de sol
    'skin_dark': srgb('#62402b'),
    'lip': srgb('#92503f'),
    'hair': srgb('#131010'),
    'straw': srgb('#a38c58'),
}


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


class Shio(DetailedVillager):
    def __init__(self):
        super().__init__('shio', scale=SCALE, shoulders=1.0, hips=1.0, limbs=1.02, woman=True, colors=COLORS, seed=520)
        self.rects = dict(RECTS)

    # ---------- medidas ----------
    def head_at(self, y):
        """Medidas da cabeça na altura y (referência): (raio lateral, raio da frente, raio de trás, z do centro)."""
        k = self.k
        ys = [t['c'].y / k for t in self.HEAD]
        val = lambda f: float(np.interp(y, ys, [f(t) / k for t in self.HEAD]))  # noqa: E731
        return (val(lambda t: t['rx']), val(lambda t: t['rz']),
                val(lambda t: t['rz'] if t['rz_back'] is None else t['rz_back']), val(lambda t: t['c'].z))

    def around_head(self, y, grow, w):
        rx, rz, back, cz = self.head_at(y)
        return self.ring((0, y, cz), rx + grow, rz + grow, w, rz_back=back + grow)

    # ---------- anéis ----------
    def _rings(self):
        super()._rings()
        r, sh, hp, lm = self.ring, self.sh, self.hp, self.lm
        chest, hips = {'chest': 1}, {'hips': 1}

        # Tronco encorpado: ombros e peito largos, cintura marcada pelo cordão; o casaco acaba no quadril
        self.TORSO = [
            r((0, HEM_T, 0.004), 0.184 * hp, 0.136, self.skirt(0.9), rz_back=0.140),
            r((0, 0.880, 0.004), 0.175 * hp, 0.128, self.skirt(0.5), rz_back=0.130),
            r((0, 0.965, 0.002), 0.161 * hp, 0.117, hips, rz_back=0.119),
            r((0, 1.025, 0.002), 0.147, 0.110, hips, rz_back=0.108),
            r((0, 1.075, 0.002), 0.151, 0.115, {'hips': 0.4, 'spine': 0.6}, rz_back=0.112),
            r((0, 1.160, 0.004), 0.160 * sh, 0.125, {'spine': 0.5, 'chest': 0.5}, rz_back=0.117),
            r((0, 1.270, 0.006), 0.170 * sh, 0.132, chest, rz_back=0.123),
            r((0, 1.360, 0.004), 0.170 * sh, 0.117, chest, rz_back=0.118),
            r((0, 1.410, 0.000), 0.158 * sh, 0.089, chest, rz_back=0.095),
            r((0, 1.430, 0.000), 0.103, 0.069, chest, rz_back=0.075),
            r((0, 1.444, 0.000), 0.058, 0.060, {'chest': 0.5, 'neck': 0.5}, rz_back=0.062),
        ]

        # Braço forte: a manga curta um pouco mais justa, o antebraço mais grosso
        for ring_ in self.SLEEVE[3:]:
            ring_['rx'] *= 1.04
            ring_['rz'] *= 1.04
        for ring_, f in zip(self.FOREARM, (1.04, 1.06, 1.10, 1.12, 1.12, 1.10, 1.0)):
            ring_['rx'] *= f
            ring_['rz'] *= f

        # Perna: o calção largo até o meio da coxa (a barra é um degrau para dentro) e a perna nua
        th, sn = 'thigh_L', 'shin_L'
        self.LEG = [
            r((LX, 0.945, 0.000), 0.062 * lm, 0.070 * lm, {th: 1}),                       # some dentro do casaco
            r((LX + 0.004, 0.850, 0.000), 0.079, 0.089, {th: 1}),
            r((LX + 0.006, 0.770, 0.002), 0.084, 0.092, {th: 1}),
            r((LX + 0.006, CUFF_T + 0.016, 0.003), 0.084, 0.091, {th: 1}),
            r((LX + 0.005, CUFF_T, 0.003), 0.081, 0.088, {th: 1}),                        # a bainha
            r((LX + 0.002, CUFF_T - 0.006, 0.002), 0.071 * lm, 0.080 * lm, {th: 1}),      # a coxa, saindo do calção
            r((LX, 0.615, 0.003), 0.068 * lm, 0.077 * lm, {th: 0.9, sn: 0.1}),
            r((LX, 0.555, 0.004), 0.064 * lm, 0.072 * lm, {th: 0.75, sn: 0.25}),
            r((LX, 0.485, 0.006), 0.058 * lm, 0.068 * lm, {th: 0.5, sn: 0.5}, rz_back=0.064 * lm),
            r((LX, 0.420, 0.004), 0.058 * lm, 0.064 * lm, {th: 0.2, sn: 0.8}),
            r((LX, 0.340, 0.000), 0.057 * lm, 0.058 * lm, {sn: 1}, rz_back=0.068 * lm),   # panturrilha de quem nada
            r((LX, 0.240, -0.004), 0.050 * lm, 0.050 * lm, {sn: 1}, rz_back=0.062 * lm),
            r((LX, 0.125, 0.000), 0.039 * lm, 0.041 * lm, {sn: 1}),
            r((LX, 0.075, 0.002), 0.035, 0.041, {sn: 0.5, 'foot_L': 0.5}),
        ]

        # Descalça: o pé desce até o chão (a sola da sandália some)
        for ring_ in self.FOOT:
            ring_['c'].y -= 0.012 * self.k

        # Cordão da cintura, de duas voltas, e o nó na frente com as pontas caídas
        w = {'hips': 0.5, 'spine': 0.5}
        lo, hi = BELT_Y
        self.OBI = [self.around_torso(lo, 0.006, w), self.around_torso((lo + hi) / 2, 0.010, w), self.around_torso(hi, 0.006, w)]
        ky = (lo + hi) / 2
        a, b, c = (self.on_torso(KNOT_DEG + d, ky, g) for d, g in ((-5, 0.012), (0, 0.020), (5, 0.012)))
        self.OBI_KNOT = self.tube([a, b, c], [0.010, 0.013, 0.010], w, flat=[0.007, 0.010, 0.007], ref=(0, 1, 0))
        hang = {'hips': 1}
        self.OBI_TAILS = []
        for d, drop, rr in ((-3, 0.085, 0.0050), (2, 0.062, 0.0050)):
            path = [self.on_torso(KNOT_DEG + d, ky - 0.008, 0.020), self.on_torso(KNOT_DEG + d * 1.6, ky - drop * 0.5, 0.017),
                    self.on_torso(KNOT_DEG + d * 2.2, ky - drop, 0.016)]
            self.OBI_TAILS.append(self.tube(path, [rr, rr, rr * 0.9], hang, ref=(0, 0, 1)))

        # Coque baixo e curto, na nuca
        hw = {'head': 1}
        self.BUN = [
            r((0, 1.548, -0.088), 0.014, 0.010, hw),
            r((0, 1.534, -0.102), 0.028, 0.019, hw),
            r((0, 1.512, -0.108), 0.031, 0.021, hw),
            r((0, 1.490, -0.103), 0.022, 0.015, hw),
            r((0, 1.476, -0.094), 0.007, 0.005, hw),
        ]

        # Faixa da testa (tenugui dobrado), justa na cabeça, com o nó atrás e as pontas curtas
        self.BAND = [self.around_head(y, g, hw) for y, g in zip(BAND_Y, (0.0058, 0.0068, 0.0064))]
        zb = HZ - 0.112
        self.BAND_KNOT = self.tube([(-0.018, 1.611, zb + 0.003), (0, 1.610, zb - 0.009), (0.018, 1.611, zb + 0.003)],
                                   [0.011, 0.016, 0.011], hw, flat=[0.007, 0.011, 0.007], ref=(0, 0, -1))
        self.BAND_TAILS = [
            self.tube([(-0.010, 1.604, zb - 0.010), (-0.026, 1.574, zb - 0.014), (-0.036, 1.540, zb - 0.010)],
                      [0.011, 0.013, 0.013], hw, flat=0.003, ref=(0, 0, -1)),
            self.tube([(0.011, 1.604, zb - 0.011), (0.024, 1.580, zb - 0.015), (0.032, 1.556, zb - 0.013)],
                      [0.010, 0.012, 0.012], hw, flat=0.003, ref=(0, 0, -1)),
        ]

        # Tira de couro dos óculos, em volta da cabeça, logo acima da faixa
        self.STRAP = [self.around_head(STRAP_Y - 0.005, 0.0030, hw), self.around_head(STRAP_Y + 0.005, 0.0030, hw)]

        # Óculos de mergulho empurrados para cima: duas lentes em aro de latão, inclinadas para o alto
        self.GOGGLES = []
        rx, rz, _, cz = self.head_at(GOGGLE_Y)
        for s in (1, -1):
            x = s * GOGGLE_X
            z = cz + rz * math.sqrt(1 - (x / rx) ** 2)
            normal = unit((x / rx ** 2, 0.0, (z - cz) / rz ** 2))
            axis = unit(normal + np.array((0.0, 0.55, 0.0)))
            side = unit(np.cross((0.0, 1.0, 0.0), axis))
            up = unit(np.cross(axis, side))
            base = np.array((x, GOGGLE_Y, z))
            # (avanço ao longo do eixo, raio): fundo dentro do cabelo, copo, aro, vidro rebaixado, vidro abaulado
            profile = [(-0.004, 0.0190), (0.010, 0.0208), (0.0135, 0.0198), (0.0120, 0.0155), (0.0138, 0.0095)]
            self.GOGGLES.append([r(tuple(base + axis * d), rr, rr, hw, u_axis=tuple(side), f_axis=tuple(up)) for d, rr in profile])
        vs = ring_vs(self.GOGGLES[0])
        self.glass_v = (vs[2] + vs[3]) / 2

        # Sacola de rede (sukari), achatada contra o quadril direito; a boca presa logo abaixo do cordão
        self.NET = []
        for y, half, thick, grow in [(BELT_Y[0] - 0.002, 0.026, 0.010, 0.010), (0.990, 0.040, 0.018, 0.018), (0.945, 0.052, 0.027, 0.027),
                                     (0.885, 0.055, 0.030, 0.030), (0.835, 0.046, 0.025, 0.027), (0.800, 0.026, 0.015, 0.020)]:
            x, yy, z = self.on_torso(BAG_DEG, y, grow)
            trx, trz, back, tcz = self.torso_at(y)
            ang = math.radians(BAG_DEG)
            out = unit((math.sin(ang) / trx, 0.0, math.cos(ang) / (trz if math.cos(ang) >= 0 else back)))
            along = unit(np.cross((0.0, 1.0, 0.0), out))
            self.NET.append(r((x, yy, z), half, thick, hips, u_axis=tuple(along), f_axis=tuple(out)))

        # Espátula (kaigane): o cabo de madeira encordoado para fora, a lâmina enfiada sob o cordão
        path = [(IRON_DEG - 3, 1.118, 0.016), (IRON_DEG - 2, 1.080, 0.015), (IRON_DEG - 1, 1.050, 0.011), (IRON_DEG, BELT_Y[1] - 0.004, 0.006),
                (IRON_DEG + 1, BELT_Y[0] - 0.006, 0.006), (IRON_DEG + 2, 0.985, 0.008), (IRON_DEG + 3, 0.958, 0.010), (IRON_DEG + 4, 0.940, 0.011)]
        pts = [self.on_torso(d, y, g) for d, y, g in path]
        ang = math.radians(IRON_DEG)
        ref = (math.sin(ang), 0.0, math.cos(ang))
        self.IRON = self.tube(pts, [0.0105, 0.0105, 0.0100, 0.0125, 0.0135, 0.0140, 0.0135, 0.0115],
                              hips, flat=[0.0085, 0.0085, 0.0075, 0.0030, 0.0028, 0.0028, 0.0026, 0.0020], ref=ref)
        self.iron_v = ring_vs(self.IRON)[2] + 0.02

    # ---------- cabelo ----------
    def hair_mask(self, U, y):
        """Cabelo puxado para o coque baixo: cobre as têmporas e o alto das orelhas; a nuca fica coberta até o coque."""
        du = np.abs(U - 0.5)
        edge = np.interp(du, [0.0, 0.10, 0.17, 0.22, 0.26, 0.30, 0.40, 0.5], [1.604, 1.598, 1.572, 1.552, 1.546, 1.505, 1.476, 1.470])
        return smoothstep(edge - 0.006, edge + 0.006, y)

    # ---------- sem lenço, sem avental, sem remendo ----------
    def scarf_mask(self, U, y):
        return np.zeros_like(U)

    def apron(self, U, y):
        z = np.zeros_like(U)
        return z, z

    def patch(self, U, y):
        z = np.zeros(np.shape(U), dtype=bool)
        return z, z

    def collar(self, U, y):
        """Gola cruzada do casaco: a aba de cima desce em diagonal até o cordão e segue reta até a barra."""
        du = np.abs(U - 0.5)
        open_w = 0.078 * smoothstep(LAP_TOP, 1.432, y)
        skin = (du < open_w) & (y > LAP_TOP)
        edge = band(du, open_w + 0.011, 0.012, 0.003) * (y > LAP_TOP)
        top = BELT_Y[1]
        lap_u = np.where(y > top, 0.5 - 0.085 * (LAP_TOP - y) / (LAP_TOP - top), 0.415 - 0.012 * np.clip((top - y) / 0.2, 0, 1))
        low = (y <= LAP_TOP + 0.005)
        lap = band(U, lap_u - 0.011, 0.012, 0.003) * low
        nape = smoothstep(1.424, 1.430, y) * (du >= open_w)
        over = smoothstep(-0.004, 0.004, U - lap_u) * (1 - smoothstep(0.03, 0.10, U - lap_u)) * low
        return skin, np.maximum(np.maximum(edge, lap), nape), over

    # ---------- relevo ----------
    def torso_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        h = 0.0055 * gauss(y - (BELT_Y[1] + 0.028), 0.022) * (0.6 + 0.4 * fold_field(U, y, 5, 6, s + 1))    # o pano estufado sobre o cordão
        h = h + 0.0035 * fold_field(U, y, 6, 5, s + 2) * (1 - smoothstep(0.86, 0.98, y))                   # pregas da barra
        h = h - 0.0030 * band(y, (BELT_Y[0] + BELT_Y[1]) / 2, 0.014, 0.008)                                  # o cordão aperta
        side = np.maximum(gauss(np.abs(U - 0.5) - 0.25, 0.06), 0)
        h = h + 0.0040 * fold_field(U, y, 4, 22, s + 3, 0.6) * side * gauss(y - 1.30, 0.07)                   # axilas
        h = h + 0.0025 * fold_field(U, y, 5, 14, s + 4, 0.4) * gauss(y - 1.17, 0.08)                          # tronco
        return k * h

    def leg_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        shorts = smoothstep(CUFF_T + 0.004, CUFF_T + 0.014, y)
        h = 0.0035 * fold_field(U, y, 4, 14, s + 42, 0.4) * shorts                                            # pano do calção
        h = h + 0.0018 * gauss(y - 0.485, 0.03) * np.cos((U - 0.5) * 2 * np.pi)                               # joelho
        return k * h

    def leg_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        shorts = smoothstep(CUFF_T - 0.002, CUFF_T + 0.002, y)
        cuff = band(y, CUFF_T + 0.008, 0.007, 0.003)
        stitch = band(y, CUFF_T + 0.016, 0.0012, 0.0008) * (np.mod(U * 90, 1.0) < 0.6)
        return k * shorts * (0.0012 * cuff - 0.0004 * stitch) + self.cloth_micro(self.seed + 44, girth=0.5)(U, V, P) * shorts

    def obi_micro(self, U, V, P):
        """Duas voltas de cordão torcido."""
        twist = np.sin((U * 46 + np.where(V < 0.5, V, -V) * 3) * 2 * np.pi)
        return self.k * (0.0010 * twist - 0.0016 * band(V, 0.5, 0.05, 0.04))

    def bun_micro(self, U, V, P):
        tie = ring_vs(self.BUN)[1]
        return self.k * (0.0008 * np.sin(U * 2 * np.pi * 14 + 5 * V) + 0.0018 * band(V, tie, 0.05, 0.02))

    def tenugui_micro(self, U, V, P):
        fold = band(V, 0.5, 0.06, 0.05)
        return self.k * (-0.0006 * fold) + self.cloth_micro(self.seed + 24, 0.7, girth=0.6)(U, V, P)

    def goggles_micro(self, U, V, P):
        rim = band(V, (ring_vs(self.GOGGLES[0])[2]), 0.04, 0.03)
        return self.k * (0.0010 * rim + 0.0003 * np.sin(U * 2 * np.pi * 24) * (V < self.glass_v))

    def net_disp(self, U, V, P):
        # as conchas lá dentro empurram a rede
        lumps = perlin2(U * 5, V * 4, (5, None), self.seed + 91)
        return self.k * 0.0045 * np.clip(lumps, -0.3, 1) * smoothstep(0.12, 0.3, V) * (1 - smoothstep(0.85, 1.0, V))

    def net_lines(self, U, V):
        a, b = U * 14 + V * 8, U * 14 - V * 8
        line = np.maximum(band(np.mod(a, 1.0), 0.5, 0.07, 0.05), band(np.mod(b, 1.0), 0.5, 0.07, 0.05))
        knot = band(np.mod(a, 1.0), 0.5, 0.12, 0.06) * band(np.mod(b, 1.0), 0.5, 0.12, 0.06)
        mouth = 1 - smoothstep(0.08, 0.12, V)
        return line, knot, mouth

    def net_micro(self, U, V, P):
        line, knot, mouth = self.net_lines(U, V)
        rope = 0.0014 * np.maximum(line, mouth) + 0.0010 * knot
        return self.k * (rope - 0.0012 * (1 - np.maximum(line, mouth)))

    def iron_micro(self, U, V, P):
        handle = 1 - smoothstep(self.iron_v - 0.02, self.iron_v, V)
        wrap = np.sin((U + V * 40) * 2 * np.pi)
        pits = perlin2(U * 10, V * 30, (10, None), self.seed + 95)
        return self.k * (0.0008 * wrap * handle + 0.0003 * pits * (1 - handle))

    # ---------- pintura ----------
    def grime(self, U, y, top, seed):
        """Barra molhada e com areia: escurece de `top` para baixo, em manchas."""
        n = perlin2(U * 9, y * 22, (9, None), seed)
        wet = np.clip((1 - smoothstep(top - 0.06, top + 0.03, y)) * (0.55 + 0.45 * n), 0, 1)
        sand = smoothstep(0.15, 0.55, perlin2(U * 14, y * 40, (14, None), seed + 1)) * (1 - smoothstep(top - 0.02, top + 0.06, y))
        return wet, sand

    def white_cloth(self, U, y, seed, girth):
        col = self.cloth(self.c['kosode'], U, y, seed, girth)
        return col * (1 - 0.025 * band(np.mod(U * girth * 260, 1.0), 0.5, 0.18, 0.10))[..., None]   # a trama grossa do algodão

    def dpaint_torso(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        col = self.white_cloth(U, y, s + 1, 0.9)
        col = col * (1 - 0.08 * smoothstep(0.30, 0.48, du))[..., None]
        skin_mask, edge, over = self.collar(U, y)
        skin = self.skin(U, y, s + 3, 0.9) * 0.93
        skin = mix(skin, c['skin_dark'], (1 - smoothstep(1.30, 1.40, y)) * 0.30 + smoothstep(1.425, 1.444, y) * 0.35)
        col = np.where(skin_mask[..., None], skin, col)
        col = mix(col, self.cloth(c['collar'], U, y, s + 4, 0.9), edge)
        col = col * (1 - 0.18 * band(y, BELT_Y[1] + 0.006, 0.006, 0.010))[..., None]                        # sombra do pano estufado
        wet, sand = self.grime(U, y, HEM_T + 0.05, s + 5)
        col = mix(col, shade(c['wet'], 1 + 0.08 * perlin2(U * 20, y * 30, (20, None), s + 6)), wet * 0.65)
        col = mix(col, c['sand'], sand * 0.35)
        col = col * (1 - 0.06 * smoothstep(1.00, 0.85, y) * (np.abs(np.mod(U, 1.0) - (0.5 + BAG_DEG / 360)) < 0.08))[..., None]  # a sacola sombreia
        return col * (1 - 0.25 * band(y, HEM_T + 0.022, 0.004, 0.003))[..., None]                            # bainha

    def dpaint_sleeve(self, U, V, P):
        s, k = self.seed, self.k
        y = P[..., 1] / k
        col = self.white_cloth(U, y, s + 51, 0.35)
        col = mix(col, self.c['wet'], (1 - smoothstep(SLEEVE_END, SLEEVE_END + 0.05, y)) * 0.18)
        return col * (1 - 0.25 * band(y, SLEEVE_END + 0.014, 0.004, 0.003))[..., None]                       # bainha

    def dpaint_forearm(self, U, V, P):
        col = super().dpaint_forearm(U, V, P)
        y = P[..., 1] / self.k
        return col * (1 - 0.18 * band(y, SLEEVE_END - 0.006, 0.010, 0.010))[..., None]                        # sombra da manga

    def dpaint_leg(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        skin = self.skin(U, y, s + 47) * 0.95
        skin = mix(skin, c['skin_dark'], band(y, 0.485, 0.020, 0.025) * 0.20)                               # joelho
        skin = mix(skin, c['skin_dark'], (1 - smoothstep(0.10, 0.20, y)) * 0.20)                             # areia nos tornozelos
        skin = skin * (1 - 0.30 * band(y, CUFF_T - 0.010, 0.006, 0.008))[..., None]                          # sombra da barra
        cloth = self.white_cloth(U, y, s + 41, 0.55)
        cloth = cloth * (1 - 0.20 * band(y, CUFF_T + 0.016, 0.0014, 0.0010) * (np.mod(U * 90, 1.0) < 0.6))[..., None]   # pesponto
        cloth = cloth * (1 - 0.12 * band(np.abs(U - 0.5), 0.5, 0.010, 0.006))[..., None]                    # costura de dentro
        wet, sand = self.grime(U, y, CUFF_T + 0.04, s + 43)
        cloth = mix(cloth, c['wet'], wet * 0.6)
        cloth = mix(cloth, c['sand'], sand * 0.35)
        return mix(skin, cloth, smoothstep(CUFF_T - 0.003, CUFF_T + 0.001, y))

    def dpaint_head(self, U, V, P):
        col = super().dpaint_head(U, V, P)
        y = P[..., 1] / self.k
        col = col * (1 - 0.30 * band(y, 1.584, 0.007, 0.006))[..., None]                                     # sombra da faixa
        return col * (1 - 0.35 * band(y, STRAP_Y + 0.010, 0.004, 0.005))[..., None]                          # sombra da tira

    def dpaint_band(self, U, V, P):
        c, k = self.c, self.k
        x, y, z = P[..., 0] / k, P[..., 1] / k, P[..., 2] / k
        col = self.cloth(c['tenugui'], U, V * 0.05, self.seed + 25, 0.6)
        col = col * (1 - 0.12 * band(V, 0.5, 0.05, 0.05) - 0.10 * (1 - smoothstep(0.0, 0.12, V)) - 0.10 * smoothstep(0.88, 1.0, V))[..., None]
        # a estrela de cinco pontas num traço só (seiman), na frente
        ang = [math.radians(90 + 144 * i) for i in range(6)]
        pts = [(STAR_R * math.cos(a), STAR_Y + STAR_R * math.sin(a)) for a in ang]
        d = np.full(np.shape(x), 1.0)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            ex, ey = bx - ax, by - ay
            t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
            d = np.minimum(d, np.hypot(x - ax - t * ex, y - ay - t * ey))
        ink = (1 - smoothstep(0.0017, 0.0027, d)) * (z > 0)
        bleed = 0.85 + 0.15 * perlin2(U * 60, V * 4, (60, None), self.seed + 26)
        col = mix(col, shade(c['indigo'], bleed), ink * 0.95)
        return col

    def dpaint_bandtie(self, U, V, P):
        return self.cloth(self.c['tenugui'], U, V * 0.08, self.seed + 27, 0.1) * 0.96

    def dpaint_bun(self, U, V, P):
        vs = ring_vs(self.BUN)
        strands = np.sin(U * 2 * np.pi * 14 + 5 * V + 1.5 * perlin2(U * 6, V * 10, (6, None), self.seed + 83))
        hair = shade(self.c['hair'], 1.0 + 0.45 * strands + 0.25 * smoothstep(0.7, 1.0, V))
        tie = shade(self.c['rope'], 0.85 + 0.2 * np.sin((U * 2 + V * 80) * 2 * np.pi))
        return mix(hair, tie * 0.8, band(V, vs[1], 0.03, 0.015))

    def dpaint_obi(self, U, V, P):
        twist = np.sin((U * 46 + np.where(V < 0.5, V, -V) * 3) * 2 * np.pi)
        col = self.cloth(self.c['rope'], U, V * 0.05, self.seed + 5, 0.9)
        col = col * (0.88 + 0.12 * twist)[..., None] * (1 - 0.35 * band(V, 0.5, 0.05, 0.04))[..., None]
        wet = smoothstep(0.1, 0.6, perlin2(U * 8, V * 2, (8, None), self.seed + 7))
        return mix(col, self.c['wet'] * 1.05, wet * 0.25)

    def dpaint_tie(self, U, V, P):
        return shade(self.c['rope'], 0.86 + 0.14 * np.sin((U * 3 + V * 26) * 2 * np.pi))

    def dpaint_cord(self, U, V, P):
        col = self.cloth(self.c['strap'], U, V * 0.05, self.seed + 31, 0.6)
        return col * (1 + 0.25 * band(V, 0.5, 0.25, 0.2) * perlin2(U * 30, V * 3, (30, None), self.seed + 32))[..., None]

    def dpaint_goggles(self, U, V, P):
        c = self.c
        vs = ring_vs(self.GOGGLES[0])
        grain = perlin2(U * 16, V * 6, (16, None), self.seed + 33)
        brass = shade(c['brass'], 0.95 + 0.20 * grain + 0.25 * band(V, vs[2], 0.05, 0.04))
        brass = mix(brass, c['patina'], np.clip(smoothstep(0.1, 0.6, grain) * (1 - smoothstep(0.0, vs[1], V)) * 0.6, 0, 1))
        brass = brass * (1 - 0.45 * smoothstep(vs[2] + 0.02, self.glass_v, V))[..., None]                   # o rebaixo do vidro
        glass = shade(c['glass'], 1.0 + 0.4 * (1 - V))
        hi = band(np.mod(U + 0.15, 1.0), 0.5, 0.08, 0.05) * band(V, (self.glass_v + 1) / 2, 0.10, 0.05)     # reflexo do céu
        glass = mix(glass, srgb('#c9d6d4'), hi * 0.7)
        return mix(brass, glass, smoothstep(self.glass_v - 0.01, self.glass_v + 0.01, V))

    def dpaint_net(self, U, V, P):
        c, s = self.c, self.seed
        inside = shade(srgb('#2e2620'), 0.9 + 0.2 * perlin2(U * 10, V * 8, (10, None), s + 92))
        shells = perlin2(U * 5, V * 4, (5, None), s + 91)
        kind = perlin2(U * 9, V * 7, (9, None), s + 93)
        shell = mix(shade(c['shell_a'], 0.85 + 0.25 * np.sin(U * 90 + V * 30)), shade(c['shell_b'], 0.9 + 0.2 * kind), smoothstep(-0.1, 0.2, kind))
        col = mix(inside, shell, smoothstep(0.0, 0.25, shells) * 0.9)
        line, knot, mouth = self.net_lines(U, V)
        rope = shade(c['net'], 0.85 + 0.15 * np.sin((U * 30 + V * 12) * 2 * np.pi))
        col = mix(col, rope, np.clip(np.maximum(line, mouth) + knot * 0.5, 0, 1))
        return mix(col, c['wet'] * 0.8, smoothstep(0.75, 1.0, V) * 0.3)

    def dpaint_iron(self, U, V, P):
        c, s = self.c, self.seed
        handle = 1 - smoothstep(self.iron_v - 0.01, self.iron_v + 0.01, V)
        wrap = np.sin((U + V * 40) * 2 * np.pi)
        wood = shade(c['wood'], 0.9 + 0.15 * perlin2(U * 4, V * 30, (4, None), s + 96))
        cord = shade(c['rope'], 0.75 + 0.2 * wrap)
        grip = mix(wood, cord, smoothstep(-0.2, 0.2, wrap) * band(V, self.iron_v * 0.55, self.iron_v * 0.42, 0.02))
        rust = smoothstep(0.0, 0.4, perlin2(U * 6, V * 20, (6, None), s + 97))
        iron = mix(shade(c['iron'], 0.9 + 0.15 * perlin2(U * 12, V * 50, (12, None), s + 98)), c['rust'], rust * 0.55)
        edge = np.maximum.reduce([band(U, u, 0.04, 0.03) for u in (0.0, 0.5, 1.0)])                         # as bordas finas, gastas
        iron = mix(iron, srgb('#8d8b85'), np.clip(edge * 0.5 + smoothstep(0.9, 1.0, V) * 0.6, 0, 1))
        return mix(iron, grip, handle)

    # ---------- montagem ----------
    def surfaces(self):
        k, s = self.k, self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 24, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006 * k)
        head.v_rows = np.array([head.v_at(y * k) for y in HEAD_ROWS])
        tie = lambda rings, rows: Surface(rings, R['tie'], 5, rows, micro=self.rope_micro, cap_start=True, cap_end=True)  # noqa: E731
        btie = lambda rings, rows: Surface(rings, R['bandtie'], 6, rows, micro=self.cloth_micro(s + 28, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        gog = lambda rings: Surface(rings, R['goggles'], 10, v_rows=ring_vs(rings), linear=True, micro=self.goggles_micro, cap_end=0.0008 * k)  # noqa: E731
        center = [
            Surface(self.TORSO, R['torso'], 20, 12, disp=self.torso_disp, micro=self.torso_micro, lip_start=(0.010 * k, 0.012 * k)),
            Surface(self.OBI, R['obi'], 20, 2, micro=self.obi_micro, lip_start=(0.005 * k, 0.002 * k), lip_end=(0.005 * k, 0.002 * k)),
            tie(self.OBI_KNOT, 2), tie(self.OBI_TAILS[0], 2), tie(self.OBI_TAILS[1], 2),
            head,
            Surface(self.BUN, R['bun'], 8, 5, micro=self.bun_micro, cap_start=True, cap_end=True),
            Surface(self.BAND, R['band'], 22, 2, micro=self.tenugui_micro, lip_start=(0.004 * k, 0.002 * k), lip_end=(0.004 * k, 0.002 * k)),
            btie(self.BAND_KNOT, 2), btie(self.BAND_TAILS[0], 2), btie(self.BAND_TAILS[1], 2),
            Surface(self.STRAP, R['cord'], 16, 1),
            gog(self.GOGGLES[0]), gog(self.GOGGLES[1]),
            Surface(self.NET, R['net'], 10, v_rows=ring_vs(self.NET), disp=self.net_disp, micro=self.net_micro, cap_start=True, cap_end=0.004 * k),
            Surface(self.IRON, R['iron'], 6, v_rows=ring_vs(self.IRON), micro=self.iron_micro, cap_start=0.003 * k, cap_end=True),
        ]
        limbs = [
            Surface(self.LEG, R['leg'], 10, v_rows=ring_vs(self.LEG), disp=self.leg_disp, micro=self.leg_micro),
            Surface(self.FOOT, R['foot'], 10, 8, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 10, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True,
                    lip_end=(0.010 * k, 0.018 * k)),
            Surface(self.FOREARM, R['forearm'], 8, 6),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004 * k),
        ]
        return center, limbs

    def painters(self):
        out = super().painters()
        out.update({'goggles': self.dpaint_goggles, 'net': self.dpaint_net, 'iron': self.dpaint_iron})
        return out

    def closeups(self):
        k = self.k
        return [('face', 1.55 * k, 0.40), ('torso', 1.15 * k, 0.62), ('hip', 0.92 * k, 0.45), ('back', 1.38 * k, 0.55),
                ('hands', 0.85 * k, 0.50), ('feet', 0.16 * k, 0.50)]


Shio().finish(clay='--clay' in sys.argv)
