"""
Pérola do rio: um mexilhão de rio aberto, de uns 8 cm, com as duas valvas deitadas lado a lado,
presas pela charneira (o ligamento escuro no meio), e dentro de uma delas uma pérola barroca:
torta, calombuda e rosada, de quase 1 cm.

Cada valva é uma peça de revolução fechada (o perfil sobe por fora até a borda, dobra e desce por
dentro), alongada e torta: a ponta da frente mais estreita, a de trás mais larga, o lado da
charneira mais reto. Por fora, a casca (perióstraco) é escura, marrom-oliva, com os anéis de
crescimento em volta do bico (o umbo, gasto e esbranquiçado). Por dentro, o nácar: branco-rosado
com reflexos lilás, verde-água e pêssego pintados (sem brilho), a margem arroxeada e as marcas dos
músculos.

No jogo: no chão, a concha aberta mostrando a pérola; na mão, a Nagi segura pela outra valva.

Rodar:  npm run assets:build -- item-river-pearl
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface  # noqa: E402

RX, RZ = 0.040, 0.021     # meio comprimento e meia largura de cada valva
OPEN = 14                  # graus: cada valva sobe um pouco do lado da charneira
PEARL_R = 0.0055

SHELL = srgb('#3b3424')
SHELL_OLIVE = srgb('#55502e')
SHELL_DARK = srgb('#201c14')
UMBO = srgb('#b5ab98')
NACRE = srgb('#e9ddd6')
NACRE_PINK = srgb('#e7c3c0')
NACRE_LILAC = srgb('#bdb3d9')
NACRE_GREEN = srgb('#b5d6c9')
NACRE_PEACH = srgb('#efd6bd')
MARGIN = srgb('#7d6c86')
LIGAMENT = srgb('#2a2018')
PEARL = srgb('#e6b8b0')
PEARL_LIGHT = srgb('#f6e2dc')
PEARL_LILAC = srgb('#d6c6d6')

# Perfil da valva: (fração do raio, altura). Por fora, do fundo à borda; depois, por dentro, de volta
OUTER = [(0.02, 0.0), (0.3, 0.0011), (0.55, 0.0033), (0.75, 0.0060), (0.9, 0.0087), (0.98, 0.0104), (1.0, 0.0112)]
INNER = [(0.985, 0.0119), (0.95, 0.0113), (0.85, 0.0091), (0.68, 0.0064), (0.45, 0.0043), (0.2, 0.0031), (0.02, 0.0028)]
PROFILE = OUTER + INNER
RIM_INDEX = len(OUTER)      # o primeiro anel de dentro
RIM_H = OUTER[-1][1]


class Valve:
    """
    Uma valva. `side` = -1 (a de trás, z < 0) ou 1 (a da frente). O eixo local x aponta para a ponta
    de trás do bicho (a mais larga) nas duas; z local aponta para a charneira.
    """

    def __init__(self, it, side):
        self.side = side
        tilt = math.radians(OPEN)
        self.ax = np.array([0.0, math.cos(tilt), side * math.sin(tilt)])     # sobe do lado da charneira
        self.ua = np.array([-float(side), 0.0, 0.0])
        self.fa = np.cross(self.ua, self.ax)                                 # aponta para a charneira
        self.flip = -float(side)         # x do mundo = x local * flip (a ponta larga fica em +x nas duas)
        # a borda da charneira (z local ~0,79 RZ no meio, depois do contorno) encosta em z = 0
        cz = side * (RZ * 0.79 * math.cos(tilt) - RIM_H * math.sin(tilt) - 0.0003)
        self.center = np.array([0.0, 0.0, cz])
        self.center[1] = -self._lowest()
        rings = [ring(tuple(self.center + self.ax * h), RX * k, RZ * k, u_axis=tuple(self.ua), f_axis=tuple(self.fa))
                 for k, h in PROFILE]
        s = Surface(rings, it.rect((2, 2)), 20, 16, offset=self.offset, micro=self.micro, cap_start=True,
                    cap_end=True)
        arc = [0.0]
        for (k0, h0), (k1, h1) in zip(PROFILE, PROFILE[1:]):
            arc.append(arc[-1] + max(math.hypot((k1 - k0) * RX * 0.6, h1 - h0), 1e-6))
        s.ts = np.array(arc) / arc[-1]
        s._grid = None
        self.v_rim = 0.5 * (s.ts[RIM_INDEX - 1] + s.ts[RIM_INDEX])
        self.surface = it.add(s, self.paint)

    def _lowest(self):
        th = np.linspace(0, 2 * np.pi, 64)
        low = 9.0
        for k, h in PROFILE:
            x, z = RX * k * np.cos(th), RZ * k * np.sin(th)
            y = self.ax[1] * h + self.fa[1] * z + self.ua[1] * x
            low = min(low, y.min())
        return low

    def local(self, P):
        d = P - self.center
        return d @ self.ua, d @ self.ax, d @ self.fa

    def shape(self, x, h, z):
        """Contorno de mexilhão: ponta da frente (x < 0, no mundo) estreita, a de trás larga, o lado da
        charneira (z > 0) mais reto. Devolve o deslocamento local (dx, dz)."""
        xs = x * self.flip / RX                    # -1 na ponta estreita, 1 na larga
        widen = 0.9 + 0.16 * xs
        zz = z * widen
        zz = np.where(z > 0, zz * (0.88 + 0.08 * xs), zz)
        dx = 0.002 * (z / RZ)                       # o contorno pende um pouco para a ponta larga
        return dx * self.flip, zz - z

    def offset(self, U, V, P):
        x, h, z = self.local(P)
        dx, dz = self.shape(x, h, z)
        return dx[..., None] * self.ua + dz[..., None] * self.fa

    def umbo(self, x, z):
        """Distância (0 no bico, 1 na borda) desde o umbo, perto da ponta estreita, junto à charneira."""
        x0, z0 = -0.55 * RX * self.flip, 0.7 * RZ
        return np.hypot((x - x0) / (RX * 1.5), (z - z0) / (RZ * 1.75))

    def micro(self, U, V, P):
        x, h, z = self.local(P)
        rho = self.umbo(x, z)
        outer = V < self.v_rim
        rings = 0.00009 * np.sin(rho * 2 * np.pi * 16 + 2.5 * fbm3(P, 120, 2, seed=3))
        rings += 0.00007 * smoothstep(0.6, 0.9, np.abs(np.sin(rho * 2 * np.pi * 4 + fbm3(P, 60, 2, seed=4))))
        nacre = 0.00002 * fbm3(P, 400, 2, seed=5)
        return np.where(outer, rings, nacre)

    def paint(self, U, V, P):
        x, h, z = self.local(P)
        rho = self.umbo(x, z)
        wob = fbm3(P, 80, 3, seed=6)
        # Por fora: anéis de crescimento, faixas oliva e marrom, umbo gasto
        bands = 0.5 + 0.5 * np.sin(rho * 2 * np.pi * 7 + 2.0 * wob)
        out = mix(SHELL_DARK, SHELL, smoothstep(0.1, 0.9, bands))
        out = mix(out, SHELL_OLIVE, smoothstep(0.2, 0.7, fbm3(P, 60, 2, seed=7)) * 0.6 * smoothstep(0.3, 0.8, rho))
        lines = smoothstep(0.85, 0.97, np.abs(np.sin(rho * 2 * np.pi * 4 + wob)))
        out = mix(out, SHELL_DARK * 0.7, lines * 0.6)
        out = mix(out, UMBO * (0.85 + 0.25 * fbm3(P, 300, 2, seed=8))[..., None], 1 - smoothstep(0.08, 0.2, rho + 0.05 * wob))
        out = out * (0.9 + 0.12 * fbm3(P, 500, 2, seed=9))[..., None]
        # Por dentro: nácar com reflexos (manchas largas de cor que se misturam), margem arroxeada
        n1 = fbm3(P, 70, 3, seed=10)
        n2 = fbm3(P, 55, 3, seed=11)
        inn = mix(NACRE, NACRE_PINK, smoothstep(-0.15, 0.4, n1) * 0.9)
        inn = mix(inn, NACRE_LILAC, smoothstep(-0.05, 0.4, n2) * 0.8)
        inn = mix(inn, NACRE_GREEN, smoothstep(0.1, 0.45, -n1) * 0.75)
        inn = mix(inn, NACRE_PEACH, smoothstep(0.15, 0.5, -n2) * 0.6)
        inn = inn * (0.92 + 0.08 * smoothstep(0.2, 0.8, rho))[..., None]   # mais fundo perto do bico
        # o nácar tem um "fio" de crescimento também, bem sutil
        inn = inn * (0.975 + 0.025 * np.sin(rho * 2 * np.pi * 18 + 5 * wob))[..., None]
        r = np.hypot(x / RX, z / RZ)
        inn = mix(inn, MARGIN, smoothstep(0.78, 0.95, r + 0.04 * wob) * 0.75)
        # marcas dos músculos: duas manchas ovais, a de trás maior
        for (mx, mz, sx, sz) in ((-0.62, 0.25, 0.14, 0.2), (0.5, 0.28, 0.2, 0.25)):
            d = np.hypot((x * self.flip / RX - mx) / sx, (z / RZ - mz) / sz)
            inn = mix(inn, NACRE_PEACH * 0.9, (1 - smoothstep(0.7, 1.0, d + 0.15 * wob)) * 0.55)
        # a borda de cima: casca escura, fina
        lip = smoothstep(self.v_rim - 0.015, self.v_rim, V) * (1 - smoothstep(self.v_rim + 0.005, self.v_rim + 0.02, V))
        col = np.where((V < self.v_rim)[..., None], out, inn)
        return mix(col, SHELL_DARK, lip * 0.7)


def pearl_disp(U, V, P):
    """Barroca: calombos grandes e um anel afundado em volta (o "cinto" das pérolas de rio)."""
    belt = -0.00045 * np.exp(-((V - 0.62) / 0.06) ** 2)
    return 0.0008 * fbm3(P, 150, 2, seed=20) + 0.0009 * noise3(P, 70, seed=21) + belt


def make_pearl_paint(center):
    def paint(U, V, P):
        d = P - center
        d = d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
        col = mix(PEARL, PEARL_LIGHT, smoothstep(-0.3, 0.6, fbm3(P, 300, 2, seed=22)) * 0.5)
        col = mix(col, PEARL_LILAC, smoothstep(0.1, 0.6, fbm3(P, 250, 2, seed=23)) * 0.4)
        # o lustre pintado: mais claro em cima, mais rosado embaixo (sem brilho de verdade)
        col = mix(col, PEARL_LIGHT, smoothstep(0.2, 0.95, d[..., 1]) * 0.5)
        return mix(col, PEARL * 0.85, smoothstep(0.0, -0.8, d[..., 1]) * 0.4)
    return paint


def build():
    it = Item('river-pearl', tex=512, grid=4)
    back = Valve(it, -1)
    front = Valve(it, 1)
    # A pérola, no fundo da valva de trás, para o lado da ponta larga
    inner_bottom = back.center + back.ax * INNER[-1][1]
    pc = inner_bottom + back.ax * (PEARL_R * 0.92) + back.fa * (-0.004) + np.array([0.008, 0.0, 0.0])
    n = 10
    prof = []
    for i in range(n + 1):
        t = -math.pi / 2 + math.pi * i / n
        c = max(math.cos(t), 0.03)
        # deitada ao longo de x (os polos ficam de lado, fora da vista de cima), um pouco ovalada e torta
        bulge = 1.0 + 0.1 * math.sin(t)
        prof.append((PEARL_R * c * bulge, PEARL_R * c * 0.9 * bulge, pc[0] + PEARL_R * 1.15 * math.sin(t)))
    it.lathe(prof, make_pearl_paint(pc), cols=12, rows=10, center=(pc[1], pc[2]), axis='x', disp=pearl_disp,
             cells=(1, 1))
    # O ligamento da charneira: um cordão escuro ao longo da junção, do lado da ponta estreita
    hinge_y = back.center[1] + back.ax[1] * RIM_H + back.fa[1] * RZ * 0.79
    pts = [(-0.030, hinge_y - 0.0012, 0.0), (-0.016, hinge_y + 0.0004, 0.0), (0.0, hinge_y + 0.0004, 0.0),
           (0.014, hinge_y - 0.0012, 0.0)]
    it.tube(pts, [0.0012, 0.0019, 0.0019, 0.0012], lambda U, V, P: LIGAMENT * (0.9 + 0.2 * fbm3(P, 400, 2, seed=30))[..., None],
            cols=6, rows=6, flat=0.0014, ref=(0, 1, 0))
    # A valva é uma casca dobrada (fora e dentro com normais opostas): confere que a orientação das
    # faces saiu para fora (o kit escolhe pela maioria dos vértices)
    for v in (back, front):
        assert v.surface.grid()[2] > 0, 'valva com as faces viradas para dentro'
    grip = front.center + front.ax * 0.003
    return it, grip


item, grip = build()
finish(item, grip=tuple(grip), icon=dict(az=20, el=55), budget=2000)
