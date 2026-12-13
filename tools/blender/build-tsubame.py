"""
Tsubame, a mensageira da Vila das Palafitas: corre pelos telhados levando cartas entre as vilas.
Visual retrô realista (era PS2): moça jovem de 1,52 m, magra, de pernas e braços um pouco mais
compridos que os das aldeãs. Roupa de quem corre: kosode curto, arregaçado acima do joelho, de
algodão verde-azulado (asagi) com pintas de kasuri, gola clara, faixa índigo-escura com o nó atrás;
perneiras justas índigo (kyahan) amarradas com cordão vermelho-ferrugem e sandálias de palha. Sem o
lenço das aldeãs: o cabelo fica à mostra, preso num rabo alto, e na testa uma faixa vermelho-
ferrugem (hachimaki) com as pontas compridas atrás.

O sinal da profissão: a caixa de cartas laqueada (fumibako), preta, com a borda gasta mostrando o
vermelho de baixo e uma andorinha (tsubame) em ouro na tampa, presa às costas por um cordão
vermelho-ferrugem que passa pelos dois ombros e dá um nó no peito.

Mesmo corpo, esqueleto e contrato dos aldeões (lib/villager.py): ela entra no jogo como mais um tipo
de aldeão, com a mesma pose em código e as mesmas ferramentas na mão. As mãos são punhos vazios.

Rodar:  blender -b -P tools/blender/build-tsubame.py
Gera:   assets-src/tsubame.blend, assets-src/textures/tsubame.png e tsubame-normal.png,
        docs/previews/tsubame*.png, frontend/public/assets/models/tsubame.glb,
        frontend/src/data/tsubame-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-tsubame.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dela), y = cima, z = frente dela. Metros.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

from lib.mesh import ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import (  # noqa: E402
    ANKLE, BODY, DRECT, EYE_Y, GRIP, HEAD_ROWS, HZ, OBI_BOTTOM, OBI_TOP, SLEEVE_END, DetailedVillager, cell, face_dense, flat, shade,
)

HEIGHT = 1.52
SCALE = HEIGHT / BODY

# ---------- proporções (medidas de referência, antes de `scale`) ----------
# Pernas mais compridas: o quadril sobe e o tronco encurta, com a cabeça e os ombros no mesmo lugar
HIP_Y, HIP_UP = 0.945, 0.972
SHOULDER_Y = 1.39
G_X = [-1.0, 0.0, HIP_Y, SHOULDER_Y, 3.0]
G_Y = [-1.0, 0.0, HIP_UP, SHOULDER_Y, 3.0]
# Braços mais compridos: tudo abaixo do ombro desce um pouco
ARM_STRETCH = 1.035
H_X = [-1.0, SHOULDER_Y, 3.0]
H_Y = [SHOULDER_Y - (SHOULDER_Y + 1.0) * ARM_STRETCH, SHOULDER_Y, 3.0]
ARM_RECTS = ('sleeve', 'forearm', 'hand', 'thumb')

HEM_T = 0.590          # barra do kosode arregaçado, acima do joelho
KYAHAN_T = 0.465       # alto da perneira, logo abaixo do joelho

# Caixa de cartas, nas costas: centro em y, meia largura, meia altura, meia profundidade
BOX_Y, BOX_W, BOX_H, BOX_D = 1.236, 0.136, 0.046, 0.034
BOX_CORD_X = 0.066     # os dois cordões que abraçam a caixa
KNOT_Y = 1.238         # o nó do cordão, no peito

RECTS = dict(DRECT)
del RECTS['bandtie']
RECTS.update({
    'band': cell(8, 0, 10, 2),
    'box': cell(10, 0, 12, 2),
    'strap': cell(14, 0, 15, 2),
})

COLORS = {
    'kosode': srgb('#3f7a7c'),        # verde-azulado (asagi), mais vivo que o das aldeãs
    'kasuri': srgb('#c9d3c8'),        # as pintas claras do tecido
    'patch': srgb('#5d8a88'),
    'thread': srgb('#d2cbb8'),
    'collar': srgb('#d4ccb6'),
    'obi': srgb('#27303f'),           # índigo quase preto
    'apron': srgb('#27303f'),
    'cord': srgb('#93402a'),          # vermelho-ferrugem: cordão da caixa, amarras das perneiras
    'legs': srgb('#2f3b50'),          # perneiras índigo
    'headcloth': srgb('#9a432b'),     # a faixa da testa, no mesmo vermelho-ferrugem
    'headcloth_mark': srgb('#d3ccb9'),
    'skin': srgb('#d4a882'),
    'skin_dark': srgb('#8a5d42'),
    'lip': srgb('#b0604f'),
    'hair': srgb('#141110'),
    'straw': srgb('#a38c58'),
    'lacquer': srgb('#15100e'),
    'lacquer_red': srgb('#6e2418'),   # o vermelho de baixo da laca, aparecendo nas quinas gastas
    'gold': srgb('#b99a52'),
}


def remap(y, xs, ys):
    return np.interp(y, xs, ys)


class Tsubame(DetailedVillager):
    def __init__(self):
        super().__init__('tsubame', scale=SCALE, shoulders=0.88, hips=0.95, limbs=0.85, woman=True, colors=COLORS, seed=410)
        self.rects = dict(RECTS)

    # ---------- proporções ----------
    def _g(self, y):
        return remap(y, G_X, G_Y)

    def _h(self, y):
        return remap(y, H_X, H_Y)

    def bones(self):
        k = self.k
        out = []
        for name, parent, (x, y, z) in super().bones():
            f = self._h if name.startswith(('forearm', 'hand')) else self._g
            out.append((name, parent, (x, k * float(f(y / k)), z)))
        return out

    def _unwarp(self, fn, arm):
        """A pintura e o relevo foram escritos nas medidas de referência: desfaz o alongamento em P."""
        if fn is None:
            return None
        k = self.k
        xs, ys = (H_X, H_Y) if arm else (G_X, G_Y)

        def wrapped(U, V, P):
            Q = np.array(P, dtype=float, copy=True)
            Q[..., 1] = k * remap(Q[..., 1] / k, ys, xs)
            return fn(U, V, Q)
        return wrapped

    # ---------- anéis ----------
    def _rings(self):
        super()._rings()
        r, sh, hp, ls = self.ring, self.sh, self.hp, self.long_skirt
        chest, hips = {'chest': 1}, {'hips': 1}

        # Tronco magro; o kosode arregaçado acaba acima do joelho
        self.TORSO = [
            r((0, HEM_T, 0.004), 0.180 * hp, 0.140, ls(0.5, 0.95, 0.9), rz_back=0.142),
            r((0, 0.700, 0.004), 0.178 * hp, 0.136, ls(0.45, 0.8, 0.95), rz_back=0.138),
            r((0, 0.800, 0.004), 0.176 * hp, 0.130, ls(0.4, 0.65, 1.0), rz_back=0.132),
            r((0, 0.880, 0.004), 0.170 * hp, 0.122, ls(0.2, 0.3, 0.7), rz_back=0.124),
            r((0, 0.965, 0.002), 0.152 * hp, 0.110, hips, rz_back=0.112),
            r((0, 1.020, 0.002), 0.140, 0.104, hips, rz_back=0.103),
            r((0, 1.070, 0.002), 0.138, 0.105, {'hips': 0.4, 'spine': 0.6}, rz_back=0.102),
            r((0, 1.160, 0.004), 0.150 * sh, 0.118, {'spine': 0.5, 'chest': 0.5}, rz_back=0.108),
            r((0, 1.270, 0.006), 0.160 * sh, 0.124, chest, rz_back=0.112),
            r((0, 1.360, 0.004), 0.160 * sh, 0.110, chest, rz_back=0.108),
            r((0, 1.410, 0.000), 0.150 * sh, 0.085, chest, rz_back=0.089),
            r((0, 1.430, 0.000), 0.098, 0.066, chest, rz_back=0.071),
            r((0, 1.444, 0.000), 0.054, 0.056, {'chest': 0.5, 'neck': 0.5}, rz_back=0.058),
        ]

        # Queixo e mandíbula mais finos que os das aldeãs: rosto de moça
        for i, f in ((1, 0.95), (2, 0.92), (3, 0.96)):
            self.HEAD[i]['rx'] *= f

        # Faixa da cintura e o nó atrás, menor que o das aldeãs
        w = {'hips': 0.5, 'spine': 0.5}
        obi_top = OBI_TOP[True]
        self.OBI = [self.around_torso(y, 0.007, w) for y in (OBI_BOTTOM - 0.004, (OBI_BOTTOM + obi_top) / 2, obi_top + 0.004)]
        _, _, back, cz = self.torso_at(1.050)
        zb = cz - back - 0.007 - 0.010
        self.OBI_KNOT = self.tube([(-0.050, 1.050, zb + 0.004), (0, 1.052, zb - 0.008), (0.050, 1.050, zb + 0.004)],
                                  [0.026, 0.033, 0.026], w, flat=[0.009, 0.014, 0.009], ref=(0, 0, -1))
        self.OBI_TAILS = []

        # Faixa da testa (hachimaki), com o nó atrás e as pontas compridas, abertas para os lados do rabo
        hw = {'head': 1}
        self.BAND = [
            r((0, 1.597, HZ), 0.0875, 0.1025, hw, rz_back=0.1100),
            r((0, 1.611, HZ), 0.0880, 0.1025, hw, rz_back=0.1100),
            r((0, 1.625, HZ), 0.0860, 0.1000, hw, rz_back=0.1075),
        ]
        zb = HZ - 0.112
        self.BAND_KNOT = self.tube([(-0.018, 1.611, zb + 0.002), (0, 1.610, zb - 0.010), (0.018, 1.611, zb + 0.002)],
                                   [0.010, 0.016, 0.010], hw, flat=[0.008, 0.012, 0.008], ref=(0, 0, -1))
        self.BAND_TAILS = [
            self.tube([(-0.010, 1.606, zb - 0.010), (-0.038, 1.566, zb - 0.014), (-0.056, 1.516, zb - 0.006), (-0.062, 1.480, zb + 0.002)],
                      [0.010, 0.013, 0.014, 0.013], hw, flat=0.003, ref=(0, 0, -1)),
            self.tube([(0.011, 1.606, zb - 0.011), (0.036, 1.572, zb - 0.015), (0.050, 1.532, zb - 0.009)],
                      [0.010, 0.012, 0.013], hw, flat=0.003, ref=(0, 0, -1)),
        ]

        # Rabo alto: nasce no alto da nuca, sobe um pouco e cai até a altura do pescoço
        # (anéis feitos à mão, com o lado sempre em x: o `tube` vira o anel do avesso quando a linha passa de subir a descer)
        pts = [(0, 1.628, -0.048), (0, 1.654, -0.080), (0, 1.664, -0.106), (0, 1.634, -0.134), (0, 1.562, -0.147), (0, 1.496, -0.141), (0, 1.456, -0.128)]
        rx = [0.018, 0.021, 0.030, 0.033, 0.029, 0.019, 0.006]
        rz = [0.016, 0.019, 0.025, 0.027, 0.024, 0.016, 0.005]
        self.BUN = []
        for i, p in enumerate(pts):
            a, b = np.array(pts[max(i - 1, 0)]), np.array(pts[min(i + 1, len(pts) - 1)])
            t = (b - a) / np.linalg.norm(b - a)
            front = np.cross((1.0, 0.0, 0.0), t)
            self.BUN.append(r(p, rx[i], rz[i], hw, u_axis=(1, 0, 0), f_axis=tuple(front / np.linalg.norm(front))))

        # Caixa de cartas (fumibako), deitada nas costas
        _, _, back, cz = self.torso_at(BOX_Y)
        bz = cz - back - BOX_D + 0.002
        self.box_z = bz
        out = (0, 0, -1)
        b = lambda x, h, d: r((x, BOX_Y, bz), h, d, chest, u_axis=(0, 1, 0), f_axis=out, power=0.22)  # noqa: E731
        self.BOX = [
            b(-BOX_W, BOX_H - 0.010, BOX_D - 0.010),
            b(-BOX_W + 0.004, BOX_H, BOX_D),
            b(BOX_W - 0.004, BOX_H, BOX_D),
            b(BOX_W, BOX_H - 0.010, BOX_D - 0.010),
        ]

        # Cordão: sai do alto da caixa, sobe pelas costas, passa por cima do ombro e desce até o nó do peito
        top = BOX_Y + BOX_H
        self.CORDS = []
        for s in (1, -1):
            path = [(s * BOX_CORD_X, top + 0.002, bz - 0.004)]
            for deg, y, grow in [(150, 1.330, 0.005), (136, 1.380, 0.005), (118, 1.410, 0.005), (90, 1.425, 0.004),
                                 (66, 1.410, 0.005), (52, 1.365, 0.005), (34, 1.300, 0.006), (14, KNOT_Y + 0.006, 0.010)]:
                x, yy, z = self.on_torso(deg, y, grow)
                path.append((s * x, yy, z))
            self.CORDS.append(self.tube(path, [0.0058] * len(path), chest, ref=(0, 1, 0)))
        fx, fy, fz = self.on_torso(0, KNOT_Y, 0.012)
        self.CHEST_KNOT = self.tube([(-0.016, KNOT_Y + 0.002, fz - 0.002), (0, KNOT_Y, fz + 0.006), (0.016, KNOT_Y + 0.002, fz - 0.002)],
                                    [0.008, 0.012, 0.008], chest, flat=[0.006, 0.009, 0.006])
        self.CHEST_TAILS = [
            self.tube([(-0.004, KNOT_Y - 0.006, fz + 0.004), (-0.010, KNOT_Y - 0.040, fz + 0.004), (-0.012, KNOT_Y - 0.075, fz + 0.002)],
                      [0.0055, 0.0055, 0.0050], chest, ref=(0, 0, 1)),
            self.tube([(0.005, KNOT_Y - 0.006, fz + 0.004), (0.012, KNOT_Y - 0.032, fz + 0.004), (0.016, KNOT_Y - 0.058, fz + 0.002)],
                      [0.0055, 0.0055, 0.0050], chest, ref=(0, 0, 1)),
        ]

        # Alonga pernas e braços (ver G_* e H_*); cada anel uma vez só (o braço divide anéis entre listas)
        k = self.k
        seen = set()

        def apply(groups, f):
            for rings in groups:
                for ring_ in rings:
                    if id(ring_) in seen:
                        continue
                    seen.add(id(ring_))
                    ring_['c'].y = k * float(f(ring_['c'].y / k))
        apply([self.SLEEVE, self.FOREARM, self.HAND, self.THUMB], self._h)
        apply([self.TORSO, self.LEG, self.FOOT, self.SOLE, *self.STRAPS, self.OBI, self.OBI_KNOT, self.HEAD, self.BUN,
               self.BAND, self.BAND_KNOT, *self.BAND_TAILS, self.BOX, *self.CORDS, self.CHEST_KNOT, *self.CHEST_TAILS], self._g)

    # ---------- cabelo ----------
    def hair_mask(self, U, y):
        """Cabelo de moça, todo puxado para o rabo: cobre as têmporas e o alto das orelhas; a nuca fica à mostra."""
        du = np.abs(U - 0.5)
        # borda de baixo do cabelo, da testa (du = 0) à nuca (du = 0,5): desce em curva pela têmpora,
        # cobre o alto da orelha e acaba na nuca
        edge = np.interp(du, [0.0, 0.10, 0.17, 0.22, 0.26, 0.30, 0.40, 0.5], [1.606, 1.600, 1.574, 1.552, 1.546, 1.505, 1.472, 1.470])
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

    # ---------- relevo ----------
    def leg_disp(self, U, V, P):
        y = P[..., 1] / self.k
        return self.k * 0.0015 * band(y, 0.28, 0.13, 0.04) * np.sin(U * 2 * np.pi * 3 + 9 * y)    # o pano da perneira

    def kyahan(self, y):
        wrap = smoothstep(ANKLE - 0.002, ANKLE + 0.002, y) * (1 - smoothstep(KYAHAN_T - 0.002, KYAHAN_T + 0.002, y))
        ties = np.maximum.reduce([band(y, yy, 0.006, 0.003) for yy in (KYAHAN_T - 0.020, 0.300, ANKLE + 0.024)])
        return wrap, ties

    def leg_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        wrap, ties = self.kyahan(y)
        seam = band(np.abs(U - 0.5), 0.5, 0.012, 0.006)                                                     # a costura de trás
        return k * wrap * (0.0024 + 0.0016 * ties - 0.0006 * seam) + self.cloth_micro(self.seed + 44, girth=0.3)(U, V, P) * wrap

    def bun_micro(self, U, V, P):
        tie = ring_vs(self.BUN)[1]
        return self.k * (0.0008 * np.sin(U * 2 * np.pi * 14 + 5 * V) + 0.0018 * band(V, tie, 0.035, 0.012))

    @staticmethod
    def box_face(U):
        """
        Altura na caixa (-1 embaixo, 1 em cima), medida como a malha mostra: com só 8 colunas, o UV
        corre em linha reta de uma quina à outra, e não como a superfície quadrada (power) que o P dá.
        """
        uw = np.mod(U + 0.5, 1.0) - 0.5          # 0 na face de dentro, ±0,5 na de fora
        return np.clip(np.where(np.abs(uw) > 0.25, (U - 0.5) / 0.125, -uw / 0.125), -1, 1)

    def box_micro(self, U, V, P):
        k = self.k
        x, hy = P[..., 0] / k, self.box_face(U)
        cords = np.maximum.reduce([band(x, s * BOX_CORD_X, 0.005, 0.002) for s in (-1, 1)])
        lid = band(hy, 0.30, 0.05, 0.04)
        return k * (0.0018 * cords - 0.0010 * lid * (1 - cords))

    # ---------- pintura ----------
    def kasuri(self, U, y, cycles, seed):
        """Pintas de kasuri: tracinhos claros, de borda tremida, em fileiras desencontradas."""
        rows = y / 0.034
        cu = U * cycles + 0.5 * np.mod(np.floor(rows), 2)
        wob = 0.10 * perlin2(U * cycles * 2, y * 90, (cycles * 2, None), seed)
        fx = np.abs(np.mod(cu, 1.0) - 0.5) + wob * 0.5
        fy = np.abs(np.mod(rows, 1.0) - 0.5) + wob * 0.3
        keep = smoothstep(-0.25, 0.05, perlin2(U * cycles * 0.5, y * 14, (max(1, cycles // 2), None), seed + 1))   # umas pintas falham
        return (1 - smoothstep(0.09, 0.17, fx)) * (1 - smoothstep(0.05, 0.12, fy)) * keep

    def dpaint_torso(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        col = self.cloth(c['kosode'], U, y, s + 1, 0.9)
        col = mix(col, shade(c['kasuri'], 0.9 + 0.1 * perlin2(U * 20, y * 40, (20, None), s + 3)), self.kasuri(U, y, 36, s + 2) * 0.45)
        col = col * (1 - 0.10 * smoothstep(0.30, 0.48, du))[..., None]
        skin_mask, edge, over = self.collar(U, y)
        skin = self.skin(U, y, s + 3, 0.9) * 0.93
        skin = mix(skin, c['skin_dark'], (1 - smoothstep(1.30, 1.40, y)) * 0.35 + smoothstep(1.425, 1.444, y) * 0.35)
        col = np.where(skin_mask[..., None], skin, col)
        col = mix(col, self.cloth(c['collar'], U, y, s + 4, 0.9), edge)
        col = col * (1 - 0.22 * band(y, 0.955, 0.010, 0.012))[..., None]                                     # sombra da sobra arregaçada
        col = col * (1 - 0.06 * smoothstep(1.13, 1.30, y) * (np.abs(du - 0.5) < 0.22))[..., None]           # a caixa sombreia as costas
        return col * (1 - 0.25 * band(y, HEM_T + 0.022, 0.004, 0.003))[..., None]                            # bainha

    def dpaint_sleeve(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        col = self.cloth(c['kosode'], U, y, s + 51, 0.35)
        col = mix(col, flat(c['kasuri'], U) * 0.95, self.kasuri(U, y, 14, s + 52) * 0.45)
        return col * (1 - 0.25 * band(y, SLEEVE_END + 0.014, 0.004, 0.003))[..., None]                       # bainha

    def dpaint_leg(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        skin = self.skin(U, y, s + 47) * 0.94
        skin = mix(skin, c['skin_dark'], band(y, 0.485, 0.020, 0.025) * 0.18)                               # joelho
        wrap, ties = self.kyahan(y)
        cloth = self.cloth(c['legs'], U, y, s + 41, 0.3)
        cloth = cloth * (1 - 0.25 * band(np.abs(U - 0.5), 0.5, 0.012, 0.006))[..., None]                     # costura de trás
        cloth = mix(cloth, shade(c['cord'], 0.85 + 0.2 * np.sin((U * 3 + y * 300) * 2 * np.pi)), ties)
        return mix(skin, cloth, wrap)

    def dpaint_head(self, U, V, P):
        col = super().dpaint_head(U, V, P)
        y = P[..., 1] / self.k
        return col * (1 - 0.30 * band(y, 1.590, 0.008, 0.006))[..., None]                                    # sombra da faixa

    def dpaint_bun(self, U, V, P):
        vs = ring_vs(self.BUN)
        strands = np.sin(U * 2 * np.pi * 14 + 5 * V + 1.5 * perlin2(U * 6, V * 10, (6, None), self.seed + 83))
        hair = shade(self.c['hair'], 1.0 + 0.45 * strands + 0.25 * smoothstep(0.7, 1.0, V))
        tie = shade(self.c['headcloth'], 0.85 + 0.2 * np.sin((U * 2 + V * 80) * 2 * np.pi))
        return mix(hair, tie, band(V, vs[1], 0.035, 0.012))

    def dpaint_box(self, U, V, P):
        c, k = self.c, self.k
        x, hy = P[..., 0] / k, self.box_face(U)
        grain = perlin2(U * 8, V * 16, (8, None), self.seed + 91)
        col = shade(c['lacquer'], 1.0 + 0.25 * grain)
        # quinas gastas: o vermelho de baixo aparece nas arestas e nas pontas
        corner = np.maximum.reduce([band(U, u, 0.012, 0.03) for u in (0.125, 0.375, 0.625, 0.875)])
        ends = smoothstep(BOX_W - 0.010, BOX_W - 0.002, np.abs(x))
        wear = np.clip(np.maximum(corner, ends) * (0.5 + 0.5 * perlin2(U * 24, V * 40, (24, None), self.seed + 92)), 0, 1)
        col = mix(col, c['lacquer_red'], wear * 0.40)
        # tampa: o friso dela e um fio de ouro logo acima
        col = mix(col, srgb('#050302'), band(hy, 0.30, 0.05, 0.04))
        col = mix(col, c['gold'], band(hy, 0.48, 0.05, 0.04) * 0.8)
        # andorinha em ouro na face de fora (de costas para quem olha)
        outer = (np.abs(np.mod(U + 0.5, 1.0) - 0.5) > 0.38).astype(float)
        lx, ly = x / 0.050, hy + 0.10
        wing = band(ly - (0.05 - 0.80 * np.abs(lx) + 0.45 * lx ** 2), 0.0, 0.12, 0.06) * (np.abs(lx) < 0.95) * (np.abs(lx) > 0.05)
        body = (1 - smoothstep(0.8, 1.0, (lx / 0.13) ** 2 + ((ly + 0.02) / 0.22) ** 2))
        tail = np.maximum.reduce([band(lx - s * 0.30 * (-0.10 - ly), 0.0, 0.05, 0.03) * band(ly, -0.42, 0.30, 0.05) for s in (-1, 1)])
        col = mix(col, shade(c['gold'], 0.9 + 0.2 * grain), np.clip(np.maximum.reduce([wing, body, tail]), 0, 1) * outer * 0.9)
        # os dois cordões que abraçam a caixa
        cords = np.maximum.reduce([band(x, s * BOX_CORD_X, 0.005, 0.002) for s in (-1, 1)])
        cord = shade(c['cord'], 0.85 + 0.2 * np.sin((U * 30 + x * 600) * 2 * np.pi))
        return mix(col, cord, cords)

    # ---------- montagem ----------
    def surfaces(self):
        k, s = self.k, self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 24, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006 * k)
        head.v_rows = np.array([head.v_at(y * k) for y in HEAD_ROWS])
        tie = lambda rings, rows, seed: Surface(rings, R['tie'], 6, rows, micro=self.cloth_micro(seed, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        btie = lambda rings, rows: Surface(rings, R['band'], 6, rows, micro=self.band_micro, cap_start=True, cap_end=True)  # noqa: E731
        cord = lambda rings, rows: Surface(rings, R['strap'], 4, rows, micro=self.rope_micro, cap_start=True, cap_end=True)  # noqa: E731
        center = [
            Surface(self.TORSO, R['torso'], 20, 12, disp=self.torso_disp, micro=self.torso_micro, lip_start=(0.010 * k, 0.012 * k)),
            Surface(self.OBI, R['obi'], 20, 2, micro=self.obi_micro, lip_start=(0.007 * k, 0.003 * k), lip_end=(0.007 * k, 0.003 * k)),
            tie(self.OBI_KNOT, 3, s + 8),
            head,
            Surface(self.BUN, R['bun'], 8, 7, micro=self.bun_micro, cap_start=True, cap_end=True),
            Surface(self.BAND, R['band'], 18, 2, micro=self.band_micro, lip_start=(0.004 * k, 0.002 * k), lip_end=(0.004 * k, 0.002 * k)),
            btie(self.BAND_KNOT, 3), btie(self.BAND_TAILS[0], 3), btie(self.BAND_TAILS[1], 3),
            Surface(self.BOX, R['box'], 8, v_rows=ring_vs(self.BOX), linear=True, micro=self.box_micro, cap_start=True, cap_end=True),
            cord(self.CORDS[0], 9), cord(self.CORDS[1], 9),
            cord(self.CHEST_KNOT, 3), cord(self.CHEST_TAILS[0], 2), cord(self.CHEST_TAILS[1], 2),
        ]
        limbs = [
            Surface(self.LEG, R['leg'], 10, 10, disp=self.leg_disp, micro=self.leg_micro),
            Surface(self.FOOT, R['foot'], 10, 8, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SOLE, R['sole'], 8, 5, micro=self.sole_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[0], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[1], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 10, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True,
                    lip_end=(0.010 * k, 0.018 * k)),
            Surface(self.FOREARM, R['forearm'], 8, 6),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004 * k),
        ]
        arm_rects = {R[n] for n in ARM_RECTS}
        for surf in center + limbs:
            arm = surf.rect in arm_rects
            surf.disp = self._unwarp(surf.disp, arm)
            surf.micro = self._unwarp(surf.micro, arm)
        return center, limbs

    def painters(self):
        out = super().painters()
        out.update({'box': self.dpaint_box, 'strap': self.dpaint_tasuki})
        return {name: self._unwarp(fn, name in ARM_RECTS) for name, fn in out.items()}

    def closeups(self):
        k = self.k
        return [('face', 1.55 * k, 0.40), ('torso', 1.15 * k, 0.62), ('back', 1.38 * k, 0.55), ('hands', 0.85 * k, 0.50),
                ('feet', 0.16 * k, 0.50)]

    def measures(self, top):
        k = self.k
        return {
            'height': round(top, 3), 'body': round(BODY * k, 3), 'eyes': round(EYE_Y * k, 3),
            'grip': round(GRIP * ARM_STRETCH * k, 3), 'shoulder': round(self.ax * k, 3),
        }


Tsubame().finish(clay='--clay' in sys.argv)
