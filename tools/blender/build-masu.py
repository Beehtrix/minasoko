"""
Masu, o carpinteiro das palafitas: faz as passarelas, os atalhos e os consertos da Vila das Palafitas.
Rabugento e caprichoso: mede tudo com os olhos antes de falar e tem orgulho dos encaixes que faz.
Visual retrô realista (era PS2): homem de meia-idade de 1,66 m, seco e de braços compridos, com um
pouco de serragem na roupa. Cabelo curto e escuro, grisalho nas têmporas; na testa uma faixa de pano
cinza-claro torcida (nejiri hachimaki) com o nó na frente, do lado direito dele; atrás da orelha
esquerda, o lápis de carpinteiro (sumisashi), uma espátula chata de bambu com a ponta suja de tinta.

Roupa: casaco curto de trabalho (happi) marrom-sombra, aberto na frente, com a gola escura descendo
pelas bordas e, nas costas, o brasão claro de um "masu" (a caixa de medida, um quadrado dentro de
outro); por baixo, o avental-peitilho índigo (haragake) com o bolso na barriga, sobre uma camiseta
clara; faixa estreita quase preta na cintura, calça justa escura (momohiki) e botas de lona de dedo
separado (jika-tabi), com os colchetes do lado de dentro.

O sinal da profissão: o tinteiro de madeira de marcar linha (sumitsubo), pendurado do lado direito
do quadril, atrás, por um cordão da faixa; e o esquadro de aço (sashigane), um L chato enfiado na
faixa nas costas, na diagonal.

Mesmo corpo, esqueleto e contrato dos aldeões (lib/villager.py): ele entra no jogo como mais um tipo
de aldeão, com a mesma pose em código e as mesmas ferramentas na mão. As mãos são punhos vazios.

Rodar:  blender -b -P tools/blender/build-masu.py
Gera:   assets-src/masu.blend, assets-src/textures/masu.png e masu-normal.png,
        docs/previews/masu*.png, frontend/public/assets/models/masu.glb,
        frontend/src/data/masu-skeleton.json
Só a forma, em cinza:  blender -b -P tools/blender/build-masu.py -- --clay

Espaço do jogo: x = direita do mundo (lado ESQUERDO dele), y = cima, z = frente dele. Metros.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

from lib.surface import Surface  # noqa: E402
from lib.textures import band, fold_field, mix, perlin2, smoothstep, srgb  # noqa: E402
from lib.villager import (  # noqa: E402
    BODY, DRECT, EYE_Y, GRIP, HEAD_ROWS, HEM, HZ, SLEEVE_END, DetailedVillager, cell, face_dense,
    flat, gauss, shade,
)

HEIGHT = 1.66
SCALE = HEIGHT / BODY

# ---------- proporções (medidas de referência, antes de `scale`) ----------
# Braços compridos: tudo abaixo do ombro desce um pouco (os ossos e a malha)
SHOULDER_Y = 1.39
ARM_STRETCH = 1.045
H_X = [-1.0, SHOULDER_Y, 3.0]
H_Y = [SHOULDER_Y - (SHOULDER_Y + 1.0) * ARM_STRETCH, SHOULDER_Y, 3.0]
ARM_RECTS = ('sleeve', 'forearm', 'hand', 'thumb')

TABI_T = 0.250          # alto do cano da bota de lona (jika-tabi), com a calça enfiada dentro
BIB_TOP = 1.335         # beirada de cima do peitilho (haragake)
CREST_Y, CREST_R = 1.318, 0.046   # o brasão do masu nas costas: centro e meio lado do quadrado de fora

# Tinteiro (sumitsubo): ângulo em volta do tronco (graus a partir da frente; negativo = lado direito dele)
POT_DEG, POT_Y, POT_TILT = -155.0, 0.905, 38.0
# Esquadro (sashigane): ponta de baixo (escondida na faixa), o canto e a ponta do braço curto (x, y)
SQ_BOTTOM, SQ_CORNER, SQ_SHORT = (0.120, 1.000), (0.066, 1.236), 0.130
SQ_HALF, SQ_THICK = 0.0075, 0.0016

RECTS = dict(DRECT)
for gone in ('bun', 'cord'):
    del RECTS[gone]
RECTS.update({
    'band': cell(8, 0, 10, 2),
    'square': cell(10, 0, 12, 2),
    'potcord': cell(15, 0, 16, 2),
    'pencil': cell(13, 4, 14, 8),
    'wheel': cell(14, 4, 16, 6),
    'pot': cell(14, 6, 16, 8),
})

COLORS = {
    'kosode': srgb('#5b3f2a'),        # o happi, marrom-sombra
    'collar': srgb('#21170f'),        # a gola do happi, quase preta
    'crest': srgb('#d6cfbd'),         # o brasão das costas
    'bib': srgb('#2a3754'),           # o peitilho índigo
    'bib_trim': srgb('#1c2540'),
    'shirt': srgb('#b7b3a9'),         # a camiseta clara de baixo
    'obi': srgb('#26231f'),
    'legs': srgb('#30323a'),          # calça justa, índigo quase carvão
    'tabi': srgb('#1b1c21'),
    'rubber': srgb('#2e2c29'),
    'clasp': srgb('#a3905a'),         # os colchetes de latão da bota
    'headcloth': srgb('#c6c3bb'),     # a faixa torcida, cinza-claro
    'skin': srgb('#bd8b63'),
    'skin_dark': srgb('#70462d'),
    'lip': srgb('#86584a'),
    'hair': srgb('#1a1714'),
    'grey': srgb('#8e8a84'),          # o grisalho das têmporas
    'sawdust': srgb('#cdb488'),
    'wood': srgb('#b0854f'),          # o tinteiro, de keyaki
    'wood_dark': srgb('#5e3e24'),
    'ink': srgb('#0d0b0a'),
    'bamboo': srgb('#c8aa6c'),
    'steel': srgb('#8f969c'),
    'straw': srgb('#a38c58'),
}


def remap(y, xs, ys):
    return np.interp(y, xs, ys)


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


class Masu(DetailedVillager):
    def __init__(self):
        super().__init__('masu', scale=SCALE, shoulders=0.97, hips=0.94, limbs=0.86, woman=False, colors=COLORS, seed=530)
        self.rects = dict(RECTS)

    # ---------- proporções ----------
    def _h(self, y):
        return remap(y, H_X, H_Y)

    def bones(self):
        k = self.k
        out = []
        for name, parent, (x, y, z) in super().bones():
            if name.startswith(('forearm', 'hand')):
                y = k * float(self._h(y / k))
            out.append((name, parent, (x, y, z)))
        return out

    def _unwarp(self, fn):
        """A pintura e o relevo dos braços foram escritos nas medidas de referência: desfaz o alongamento em P."""
        if fn is None:
            return None
        k = self.k

        def wrapped(U, V, P):
            Q = np.array(P, dtype=float, copy=True)
            Q[..., 1] = k * remap(Q[..., 1] / k, H_Y, H_X)
            return fn(U, V, Q)
        return wrapped

    # ---------- ajudas ----------
    def torso_w(self, y):
        """Pesos de osso do tronco na altura y (referência), misturando os dos anéis vizinhos."""
        k = self.k
        rings = [t for t in self.TORSO if isinstance(t['w'], dict)]
        ys = [t['c'].y / k for t in rings]
        if y <= ys[0]:
            return dict(rings[0]['w'])
        if y >= ys[-1]:
            return dict(rings[-1]['w'])
        i = int(np.searchsorted(ys, y)) - 1
        f = (y - ys[i]) / (ys[i + 1] - ys[i])
        out = {}
        for w, a in ((rings[i]['w'], 1 - f), (rings[i + 1]['w'], f)):
            for b, x in w.items():
                out[b] = out.get(b, 0.0) + x * a
        return {b: x for b, x in out.items() if x > 1e-4}

    def on_back(self, x, y, grow):
        """Ponto nas costas, na altura y e no x dados (referência), `grow` metros para fora."""
        rx, rz, back, cz = self.torso_at(y)
        c = math.sqrt(max(0.0, 1 - (x / (rx + grow)) ** 2))
        return (x, y, cz - (back + grow) * c)

    # ---------- anéis ----------
    def _rings(self):
        super()._rings()
        r, ax = self.ring, self.ax
        hw = {'head': 1}

        # Rosto seco: o queixo e a mandíbula um pouco mais estreitos
        for i, f in ((1, 0.97), (2, 0.96)):
            self.HEAD[i]['rx'] *= f

        # Manga do happi: um pouco mais larga e quadrada na boca
        self.SLEEVE[5] = r((ax, 1.215, 0), 0.054, 0.064, {'upperArm_L': 1})
        self.SLEEVE[6] = r((ax, 1.152, 0), 0.058, 0.070, {'upperArm_L': 1})

        # Faixa torcida (nejiri hachimaki): mais grossa, um rolo de pano; não desce até as sobrancelhas
        self.BAND = [
            r((0, 1.598, HZ), 0.0880, 0.1030, hw, rz_back=0.1105),
            r((0, 1.612, HZ), 0.0925, 0.1075, hw, rz_back=0.1150),
            r((0, 1.627, HZ), 0.0870, 0.1010, hw, rz_back=0.1085),
        ]
        # o nó na frente, do lado direito dele, com as duas pontas espetadas para cima
        a = math.radians(-52)
        brx, brz = 0.0925, 0.1075
        p = np.array((brx * math.sin(a), 1.612, HZ + brz * math.cos(a)))
        n = unit((math.sin(a) / brx, 0, math.cos(a) / brz))
        t = unit((brx * math.cos(a), 0, -brz * math.sin(a)))
        kc = p + n * 0.013
        self.BAND_KNOT = self.tube([tuple(kc - t * 0.017 - n * 0.004), tuple(kc), tuple(kc + t * 0.017 - n * 0.004)],
                                   [0.010, 0.0145, 0.010], hw, flat=[0.008, 0.012, 0.008], ref=tuple(n))
        up = np.array((0, 1, 0))
        self.BAND_TAILS = [
            self.tube([tuple(kc + up * 0.006 - t * 0.004), tuple(kc + up * 0.020 + n * 0.006 - t * 0.010), tuple(kc + up * 0.032 + n * 0.010 - t * 0.020)],
                      [0.0075, 0.0068, 0.0040], hw, ref=tuple(t)),
            self.tube([tuple(kc + up * 0.004 + t * 0.005), tuple(kc + up * 0.016 + n * 0.008 + t * 0.013), tuple(kc + up * 0.024 + n * 0.012 + t * 0.024)],
                      [0.0072, 0.0064, 0.0038], hw, ref=tuple(t)),
        ]

        # Lápis de carpinteiro (sumisashi), chato, preso entre a orelha esquerda e a cabeça
        self.PENCIL = self.tube([(0.079, 1.578, -0.046), (0.0905, 1.561, -0.004), (0.0885, 1.549, 0.022), (0.081, 1.538, 0.046)],
                                [0.0046, 0.0050, 0.0048, 0.0030], hw, flat=[0.0017, 0.0019, 0.0019, 0.0012], ref=(1, 0, 0))

        # Tinteiro (sumitsubo) pendurado do lado direito do quadril, atrás, na diagonal: o carretel em
        # cima, perto do meio das costas, e o pote de tinta embaixo, para o lado
        a = math.radians(POT_DEG)
        n = np.array((math.sin(a), 0, math.cos(a)))                    # para fora do corpo
        th = np.array((math.cos(a), 0, -math.sin(a)))                  # em volta do corpo, para o lado dele
        t = unit(th * math.cos(math.radians(POT_TILT)) - np.array((0, 1, 0)) * math.sin(math.radians(POT_TILT)))
        side = unit(np.cross(t, n))
        if side[1] < 0:
            side = -side
        C = np.array(self.on_torso(POT_DEG, POT_Y, 0.032))
        self.pot = dict(c=C, t=t, n=n, side=side)
        hang = lambda f: {'hips': 1 - f, 'thigh_R': f} if f > 0 else {'hips': 1}  # noqa: E731
        L = 1.15
        prof = [(-0.069, 0.010, 0.011), (-0.062, 0.018, 0.018), (-0.052, 0.021, 0.019), (-0.012, 0.021, 0.019), (-0.005, 0.012, 0.013),
                (0.007, 0.023, 0.020), (0.034, 0.027, 0.022), (0.057, 0.021, 0.018), (0.067, 0.008, 0.008)]
        self.POT = [r(tuple(C + t * s_ * L), hh, dd, hang(0.2 * max(0.0, s_ / 0.067)), u_axis=tuple(side), f_axis=tuple(n), power=0.6)
                    for s_, hh, dd in prof]
        wc = C + t * (-0.032 * L)
        self.WHEEL = self.tube([tuple(wc - n * 0.0235), tuple(wc + n * 0.0235)], [0.0165, 0.0165], {'hips': 1}, ref=tuple(side))
        # o cordão, da faixa até a argola do carretel
        e = C + t * (-0.069 * L)
        ox, _, oz = self.on_torso(math.degrees(math.atan2(e[0], e[2])), 1.000, 0.012)
        self.POT_CORD = self.tube([(ox, 1.000, oz), ((ox + e[0]) / 2, (1.0 + e[1]) / 2, (oz + e[2]) / 2), tuple(e)],
                                  [0.0036, 0.0036, 0.0034], {'hips': 1}, ref=tuple(n))

        # Esquadro de aço (sashigane): o braço comprido enfiado na faixa, o curto atravessado nas costas
        d = unit(np.subtract(SQ_CORNER, SQ_BOTTOM))
        perp = np.array((-d[1], d[0]))
        if perp[0] > 0:
            perp = -perp                                    # o braço curto vai para o lado direito dele
        corner = np.array(SQ_CORNER) + d * SQ_HALF          # o canto de fora
        long_pts = [np.array(SQ_BOTTOM) + (corner - np.array(SQ_BOTTOM)) * f for f in (0.0, 0.35, 0.7, 1.0)]
        start = np.array(SQ_CORNER) - perp * SQ_HALF
        short_pts = [start + perp * SQ_SHORT * f for f in (0.0, 0.33, 0.67, 1.0)]
        g = 0.0036                                          # rente às costas: a faixa (0,007 para fora) o cobre
        self.SQUARE = []
        for pts in (long_pts, short_pts):
            path = [self.on_back(float(px), float(py), g) for px, py in pts]
            ws = [self.torso_w(float(py)) for _, py in pts]
            rings = self.tube(path, [SQ_HALF] * len(path), ws, flat=SQ_THICK, ref=(0, 0, -1))
            self.SQUARE.append(rings)

        # Bota de lona: a sola de borracha justa ao pé e mais grossa que a da sandália
        fw = {'foot_L': 1}
        up_ = (0, 1, 0)
        sr = lambda z, rx: r((self.lx, 0.0085, z), rx, 0.0085, fw, f_axis=up_, power=0.4)  # noqa: E731
        self.SOLE = [sr(-0.067, 0.019), sr(-0.056, 0.030), sr(-0.020, 0.036), sr(0.040, 0.040), sr(0.118, 0.047), sr(0.162, 0.043),
                     sr(0.183, 0.030), sr(0.190, 0.016)]

        # Alonga os braços (ver H_*); cada anel uma vez só (o braço divide anéis entre listas)
        k = self.k
        seen = set()
        for rings in (self.SLEEVE, self.FOREARM, self.HAND, self.THUMB):
            for ring_ in rings:
                if id(ring_) in seen:
                    continue
                seen.add(id(ring_))
                ring_['c'].y = k * float(self._h(ring_['c'].y / k))

    # ---------- cabelo ----------
    def hair_mask(self, U, y):
        """Cabelo curto: costeleta curta na frente da orelha, contorna o alto dela e desce rente até a nuca."""
        du = np.abs(U - 0.5)
        edge = np.interp(du, [0.0, 0.10, 0.15, 0.19, 0.215, 0.232, 0.25, 0.28, 0.31, 0.36, 0.5],
                         [1.600, 1.598, 1.588, 1.562, 1.536, 1.540, 1.562, 1.560, 1.526, 1.490, 1.480])
        return smoothstep(edge - 0.005, edge + 0.005, y)

    # ---------- o happi aberto, o peitilho e a camiseta ----------
    def happi(self, U, y):
        """Devolve (frente, gola, peitilho, alças, camiseta, pele): as regiões da frente do tronco."""
        du = np.abs(U - 0.5)
        e = 0.072 + 0.018 * smoothstep(1.27, 1.43, y)                       # meia abertura do happi
        front = 1 - smoothstep(e - 0.003, e + 0.003, du)
        eri = band(du, e + 0.018, 0.018, 0.003) * (1 - smoothstep(1.404, 1.410, y))
        eri = np.maximum(eri, smoothstep(1.404, 1.410, y) * (1 - front))      # a gola dá a volta na nuca
        bib = front * (1 - smoothstep(BIB_TOP - 0.002, BIB_TOP + 0.002, y))
        straps = front * band(du, 0.050 + (y - BIB_TOP) * 0.25, 0.009, 0.002) * smoothstep(BIB_TOP - 0.004, BIB_TOP, y)
        skin_w = 0.046 * smoothstep(1.372, 1.430, y)
        skin = front * (1 - smoothstep(skin_w - 0.004, skin_w, du)) * (y > 1.372)
        shirt = front * (1 - bib) * (1 - skin)
        return front, eri, bib, straps * (1 - skin), shirt, skin

    def pocket(self, U, y):
        """O bolso grande do peitilho, na barriga: (dentro, costura)."""
        du = np.abs(U - 0.5)
        inside = (1 - smoothstep(0.055, 0.059, du)) * smoothstep(1.098, 1.102, y) * (1 - smoothstep(1.208, 1.212, y))
        seam = inside * np.maximum(band(du, 0.051, 0.003, 0.0015), band(y, 1.203, 0.003, 0.0015))
        return inside, seam

    def crest(self, P):
        """O masu claro nas costas: quadrado dentro de quadrado, ligados pelas diagonais (a caixa vista de cima)."""
        k = self.k
        x, y, z = P[..., 0] / k, P[..., 1] / k, P[..., 2] / k
        dx, dy = np.abs(x), np.abs(y - CREST_Y)
        m = np.maximum(dx, dy)
        lines = np.maximum(band(m, CREST_R, 0.0045, 0.0012), band(m, CREST_R * 0.52, 0.0036, 0.0012))
        diag = band(dx - dy, 0.0, 0.0030, 0.0012) * (m > CREST_R * 0.52) * (m < CREST_R)
        return np.maximum(lines, diag) * (z < -0.03)

    def sawdust(self, U, y, cycles, seed, amount):
        """Serragem: pontinhos claros soltos, juntos em manchas."""
        fine = perlin2(U * cycles, y * cycles * 2.2, (cycles, None), seed)
        clump = smoothstep(-0.1, 0.5, perlin2(U * max(2, cycles // 12), y * 9, (max(2, cycles // 12), None), seed + 1))
        return smoothstep(0.40, 0.62, fine) * clump * amount

    # ---------- relevo ----------
    def torso_micro(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        front, eri, bib, straps, shirt, skin = self.happi(U, y)
        inside, seam = self.pocket(U, y)
        h = self.cloth_micro(s + 5, girth=0.9)(U, V, P) / k
        h = h - 0.0016 * front + 0.0026 * eri + 0.0007 * bib + 0.0005 * straps
        h = h + 0.0008 * band(y, BIB_TOP - 0.004, 0.004, 0.002) * front                                  # bainha do peitilho
        h = h + 0.0009 * inside * front - 0.0006 * seam
        return k * np.where(skin > 0.5, -0.0026, h)

    def leg_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        h = 0.0035 * fold_field(U, y, 3, 30, s + 41, 0.5) * gauss(y - 0.49, 0.06)                         # joelho
        h = h + 0.0028 * fold_field(U, y, 4, 12, s + 42, 0.4) * smoothstep(0.55, 0.80, y)                 # coxa
        h = h + 0.0025 * fold_field(U, y, 3, 26, s + 43, 0.3) * gauss(y - (TABI_T + 0.035), 0.03)         # a calça franzida na boca da bota
        return k * (h + 0.0032 * (1 - smoothstep(TABI_T - 0.004, TABI_T + 0.002, y)) * smoothstep(0.05, 0.09, y))   # o cano da bota

    def leg_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        boot = 1 - smoothstep(TABI_T - 0.002, TABI_T + 0.002, y)
        h = self.cloth_micro(self.seed + 44, girth=0.4)(U, V, P) / k
        h = h + 0.0016 * band(y, TABI_T - 0.006, 0.005, 0.002)                                           # a beirada do cano
        clasps = self.clasps(U, y)
        h = h + boot * (0.0010 * clasps - 0.0006 * band(U, 0.10, 0.004, 0.002))
        return k * h

    def clasps(self, U, y):
        """Os colchetes de latão (kohaze) do lado de dentro e de trás do cano."""
        rows = np.maximum.reduce([band(y, yy, 0.0045, 0.0015) for yy in (0.105, 0.140, 0.175, 0.210)])
        return rows * band(U, 0.135, 0.020, 0.006)

    def foot_micro(self, U, V, P):
        k = self.k
        z = P[..., 2] / k
        x = P[..., 0] / k - self.lx
        split = band(x + 0.012, 0.0, 0.0022, 0.0016) * smoothstep(0.120, 0.150, z)
        return k * (-0.0014 * split + 0.0006 * band(z, 0.150, 0.004, 0.004) + 0.0008 * smoothstep(0.30, 0.42, np.abs(U - 0.5)))

    def sole_micro(self, U, V, P):
        z = P[..., 2] / self.k
        return self.k * 0.0010 * np.sin(z * 380) * np.sin(P[..., 0] / self.k * 300)                     # as travas da borracha

    def pot_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        return k * (-0.0012 * band(y, 0.896, 0.004, 0.002) + 0.0004 * perlin2(U * 8, V * 30, (8, None), self.seed + 91))

    def square_micro(self, U, V, P):
        return self.k * 0.0003 * band(np.mod(V * 24, 1.0), 0.5, 0.06, 0.03)                             # os riscos da escala

    # ---------- pintura ----------
    def dpaint_torso(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        front, eri, bib, straps, shirt, skin_m = self.happi(U, y)
        col = self.cloth(c['kosode'], U, y, s + 1, 0.9)
        col = col * (1 - 0.10 * smoothstep(0.30, 0.48, du))[..., None]
        col = mix(col, shade(c['crest'], 0.92 + 0.08 * perlin2(U * 30, y * 60, (30, None), s + 9)), self.crest(P) * 0.92)
        col = mix(col, c['sawdust'], self.sawdust(U, y, 90, s + 11, 0.55) * smoothstep(0.98, 0.84, y))       # serragem na barra
        # o que aparece na abertura: peitilho índigo com o bolso, camiseta clara, o pescoço
        under = self.cloth(c['bib'], U, y, s + 2, 0.3)
        inside, seam = self.pocket(U, y)
        under = under * (1 - 0.18 * inside * band(y, 1.205, 0.006, 0.003))[..., None]                        # a boca do bolso
        under = mix(under, c['bib_trim'], seam * 0.8)
        under = mix(under, c['sawdust'], self.sawdust(U, y, 90, s + 12, 0.35))
        tee = self.cloth(c['shirt'], U, y, s + 3, 0.3)
        tee = mix(tee, flat(c['bib'], U) * 0.85, straps)
        skin = self.skin(U, y, s + 3, 0.9) * 0.93
        skin = mix(skin, c['skin_dark'], smoothstep(1.425, 1.444, y) * 0.35)
        under = mix(under, tee, shirt + straps)
        under = mix(under, skin, skin_m)
        under = under * (1 - 0.30 * band(du, 0.072 + 0.018 * smoothstep(1.27, 1.43, y) - 0.004, 0.004, 0.003))[..., None]   # sombra da borda
        col = mix(col, under, front)
        col = mix(col, self.cloth(c['collar'], U, y, s + 4, 0.9), eri)
        return col * (1 - 0.25 * band(y, HEM[False] + 0.022, 0.004, 0.003))[..., None]                       # bainha

    def dpaint_sleeve(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        col = self.cloth(c['kosode'], U, y, s + 51, 0.35)
        col = mix(col, c['sawdust'], self.sawdust(U, y, 40, s + 52, 0.45) * smoothstep(1.30, 1.17, y))
        col = mix(col, flat(c['collar'], U) * 1.1, band(y, SLEEVE_END + 0.026, 0.012, 0.002) * 0.85)           # a barra escura da manga
        return col * (1 - 0.25 * band(y, SLEEVE_END + 0.014, 0.004, 0.003))[..., None]

    def dpaint_forearm(self, U, V, P):
        col = super().dpaint_forearm(U, V, P)
        y = P[..., 1] / self.k
        veins = band(U + 0.04 * np.sin(y * 60), 0.47, 0.004, 0.004) * band(y, 0.98, 0.07, 0.03)             # o braço seco, de veia
        return mix(col, self.c['skin_dark'], veins * 0.25)

    def dpaint_leg(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        cloth = self.cloth(c['legs'], U, y, s + 41, 0.4)
        cloth = mix(cloth, c['legs'] * 1.35, band(y, 0.49, 0.05, 0.03) * 0.35)                               # joelho gasto
        cloth = mix(cloth, c['sawdust'], self.sawdust(U, y, 36, s + 42, 0.30) * band(y, 0.47, 0.09, 0.05))
        boot = self.cloth(c['tabi'], U, y, s + 43, 0.3)
        boot = boot * (1 - 0.35 * band(U, 0.10, 0.004, 0.002))[..., None]                                    # costura dos colchetes
        boot = mix(boot, c['clasp'], self.clasps(U, y))
        boot = boot * (1 + 0.25 * band(y, TABI_T - 0.006, 0.005, 0.002))[..., None]
        boot = mix(boot, c['sawdust'], self.sawdust(U, y, 30, s + 44, 0.3))
        return mix(boot, cloth, smoothstep(TABI_T - 0.002, TABI_T + 0.002, y))

    def dpaint_foot(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        z = P[..., 2] / k
        x = P[..., 0] / k - self.lx
        col = self.cloth(c['tabi'], U, z, s + 71, 0.3)
        col = col * (1 - 0.55 * band(x + 0.012, 0.0, 0.0022, 0.0016) * smoothstep(0.120, 0.150, z))[..., None]   # o dedão separado
        col = mix(col, c['rubber'] * 1.25, smoothstep(0.30, 0.42, np.abs(U - 0.5)))                         # a borracha subindo na beirada
        return mix(col, c['sawdust'], self.sawdust(U, z, 20, s + 72, 0.3))

    def dpaint_sole(self, U, V, P):
        z = P[..., 2] / self.k
        return shade(self.c['rubber'], 0.85 + 0.12 * np.sin(z * 380) + 0.06 * perlin2(U * 30, V * 30, (30, None), self.seed + 72))

    def dpaint_head(self, U, V, P):
        col = super().dpaint_head(U, V, P)
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        side = np.sign(U - 0.5)
        dark = c['skin_dark']
        hair = self.hair_mask(U, y)
        skin = 1 - hair
        # rugas de meia-idade: testa, vinco entre as sobrancelhas, sulco do nariz à boca
        fore = np.maximum(band(y, 1.582 + 0.04 * du ** 2, 0.0011, 0.0010), band(y, 1.589 + 0.04 * du ** 2, 0.0010, 0.0010))
        col = mix(col, dark, fore * (1 - smoothstep(0.07, 0.11, du)) * 0.20 * skin)
        col = mix(col, dark, band(du, 0.011, 0.0014, 0.0012) * band(y, 1.571, 0.007, 0.003) * 0.28)
        fold = band(du - (0.034 + (1.516 - y) * 0.75), 0.0, 0.0024, 0.0022) * band(y, 1.500, 0.017, 0.004)
        col = mix(col, dark, fold * 0.35)
        col = mix(col, dark, gauss(du - 0.064, 0.030) * band(y, EYE_Y - 0.010, 0.002, 0.002) * 0.25)       # olheira funda
        # sobrancelhas mais grossas e baixas no meio, um pouco grisalhas
        for sgn in (-1, 1):
            brow_y = EYE_Y + 0.0170 - 0.05 * (du - 0.06) ** 2 * 10
            brow = band(y, brow_y + 0.0015, 0.0044, 0.0016) * smoothstep(0.016, 0.026, du) * (1 - smoothstep(0.100, 0.116, du))
            grizzle = 0.85 + 0.35 * smoothstep(0.3, 0.8, perlin2(U * 120, y * 400, (120, None), s + 33))
            col = mix(col, shade(srgb('#1d1612'), grizzle), brow * (side == sgn))
        # grisalho nas têmporas e um pouco no resto do cabelo curto
        temples = smoothstep(0.15, 0.21, du) * (1 - smoothstep(0.33, 0.40, du)) * (1 - smoothstep(1.585, 1.630, y))
        strands = np.sin(U * 2 * np.pi * 64 + 14 * y + 2 * perlin2(U * 8, y * 30, (8, None), s + 31))
        salt = 0.5 + 0.5 * perlin2(U * 24, y * 70, (24, None), s + 34)
        grey = shade(c['grey'], 0.90 + 0.22 * strands)
        col = mix(col, grey, hair * np.clip(temples * (0.55 + 0.30 * salt) + 0.10 * smoothstep(0.6, 0.9, salt), 0, 1))
        return col

    def dpaint_band(self, U, V, P):
        col = self.cloth(self.c['headcloth'], U, V * 0.03, self.seed + 25, 0.6)
        return col * (0.86 + 0.16 * np.sin((U * 36 + V * 1.2) * 2 * np.pi))[..., None]                     # as voltas do pano torcido

    def dpaint_bandtie(self, U, V, P):
        col = self.cloth(self.c['headcloth'], U, V * 0.08, self.seed + 26, 0.1)
        return col * (0.85 + 0.18 * np.sin((U * 3 + V * 10) * 2 * np.pi))[..., None]

    def dpaint_pencil(self, U, V, P):
        c = self.c
        col = shade(c['bamboo'], 0.92 + 0.10 * np.sin(U * 2 * np.pi * 3) + 0.08 * perlin2(U * 4, V * 40, (4, None), self.seed + 95))
        col = mix(col, c['bamboo'] * 0.7, band(V, 0.30, 0.012, 0.006))                                       # o nó do bambu
        col = mix(col, c['ink'], smoothstep(0.80, 0.90, V))                                                  # a ponta de espátula, suja de tinta
        return mix(col, c['bamboo'] * 1.15, 1 - smoothstep(0.02, 0.05, V))                                   # o corte de trás

    def dpaint_pot(self, U, V, P):
        c, k, pot = self.c, self.k, self.pot
        rel = P / k - pot['c']
        s_ = rel @ pot['t'] / 1.15                     # ao longo do tinteiro (carretel < 0 < pote)
        up = rel @ pot['side']                         # para cima, em volta do eixo
        out = np.abs(rel @ pot['n'])                   # as duas faces de lado
        grain = perlin2(U * 6, V * 40, (6, None), self.seed + 93)
        col = shade(c['wood'], 0.88 + 0.14 * grain + 0.06 * np.sin(V * 140 + 3 * grain))
        col = mix(col, c['wood_dark'], band(s_, -0.0055, 0.004, 0.002) * 0.8)                              # a cintura entalhada
        col = mix(col, c['wood_dark'], band(s_, -0.032, 0.017, 0.003) * smoothstep(0.012, 0.016, out) * 0.85)   # a janela do carretel
        col = mix(col, c['ink'], smoothstep(0.012, 0.018, up) * band(s_, 0.032, 0.020, 0.004) * 0.9)         # a boca do pote, cheia de tinta
        col = mix(col, c['ink'], smoothstep(0.75, 0.98, V) * 0.35)                                           # a tinta escorrida na ponta
        return col

    def dpaint_wheel(self, U, V, P):
        return shade(self.c['wood_dark'], 0.85 + 0.25 * np.sin(U * 2 * np.pi * 4))

    def dpaint_potcord(self, U, V, P):
        return shade(srgb('#4a3a2a'), 0.75 + 0.25 * np.sin((U * 3 + V * 18) * 2 * np.pi))

    def dpaint_square(self, U, V, P):
        c = self.c
        col = shade(c['steel'], 0.85 + 0.20 * np.cos((U - 0.5) * 2 * np.pi) + 0.06 * perlin2(U * 4, V * 30, (4, None), self.seed + 97))
        ticks = band(np.mod(V * 24, 1.0), 0.5, 0.05, 0.03) * (np.abs(np.mod(U + 0.25, 0.5) - 0.25) < 0.2)
        return mix(col, srgb('#24272a'), ticks * 0.7)                                                       # a escala gravada

    # ---------- montagem ----------
    def surfaces(self):
        k, s = self.k, self.seed
        R = self.rects
        head = Surface(self.HEAD, R['head'], 24, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006 * k)
        head.v_rows = np.array([head.v_at(y * k) for y in HEAD_ROWS])
        tie = lambda rings, rows, seed: Surface(rings, R['tie'], 6, rows, micro=self.cloth_micro(seed, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        btie = lambda rings, rows: Surface(rings, R['bandtie'], 6, rows, micro=self.cloth_micro(s + 27, 0.6, girth=0.06), cap_start=True, cap_end=True)  # noqa: E731
        bar = lambda rings: Surface(rings, R['square'], 4, len(rings) - 1, linear=True, micro=self.square_micro, cap_start=True, cap_end=True)  # noqa: E731
        center = [
            Surface(self.TORSO, R['torso'], 20, 14, disp=self.torso_disp, micro=self.torso_micro, lip_start=(0.010 * k, 0.012 * k)),
            Surface(self.OBI, R['obi'], 22, 2, micro=self.obi_micro, lip_start=(0.007 * k, 0.003 * k), lip_end=(0.007 * k, 0.003 * k)),
            tie(self.OBI_KNOT, 3, s + 8),
        ] + [tie(t, 3 - i, s + 9 + i) for i, t in enumerate(self.OBI_TAILS)] + [
            head,
            Surface(self.BAND, R['band'], 20, 2, micro=self.band_micro, lip_start=(0.004 * k, 0.002 * k), lip_end=(0.004 * k, 0.002 * k)),
            btie(self.BAND_KNOT, 3), btie(self.BAND_TAILS[0], 2), btie(self.BAND_TAILS[1], 2),
            Surface(self.PENCIL, R['pencil'], 4, 3, cap_start=True, cap_end=True),
            Surface(self.POT, R['pot'], 8, len(self.POT) - 1, micro=self.pot_micro, cap_start=True, cap_end=True),
            Surface(self.WHEEL, R['wheel'], 8, 1, cap_start=True, cap_end=True),
            Surface(self.POT_CORD, R['potcord'], 4, 2, micro=self.rope_micro, cap_start=True, cap_end=True),
            bar(self.SQUARE[0]), bar(self.SQUARE[1]),
        ]
        limbs = [
            Surface(self.LEG, R['leg'], 10, 11, disp=self.leg_disp, micro=self.leg_micro),
            Surface(self.FOOT, R['foot'], 10, 8, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SOLE, R['sole'], 8, 5, micro=self.sole_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 12, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True,
                    lip_end=(0.010 * k, 0.018 * k)),
            Surface(self.FOREARM, R['forearm'], 8, 7),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004 * k),
        ]
        arm_rects = {R[n] for n in ARM_RECTS}
        for surf in limbs:
            if surf.rect in arm_rects:
                surf.disp = self._unwarp(surf.disp)
                surf.micro = self._unwarp(surf.micro)
        return center, limbs

    def painters(self):
        out = super().painters()
        out.update({'pencil': self.dpaint_pencil, 'pot': self.dpaint_pot, 'wheel': self.dpaint_wheel,
                    'potcord': self.dpaint_potcord, 'square': self.dpaint_square})
        return {name: (self._unwarp(fn) if name in ARM_RECTS else fn) for name, fn in out.items()}

    def closeups(self):
        k = self.k
        return [('face', 1.55 * k, 0.40), ('torso', 1.15 * k, 0.62), ('back', 1.10 * k, 0.62), ('hands', 0.85 * k, 0.50),
                ('feet', 0.16 * k, 0.50)]

    def measures(self, top):
        k = self.k
        return {
            'height': round(top, 3), 'body': round(BODY * k, 3), 'eyes': round(EYE_Y * k, 3),
            'grip': round(GRIP * ARM_STRETCH * k, 3), 'shoulder': round(self.ax * k, 3),
        }


Masu().finish(clay='--clay' in sys.argv)
