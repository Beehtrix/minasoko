"""
Mon: quatro moedas de cobre do período Edo (do tipo kan'ei tsūhō), de 2,4 cm, com o furo quadrado
no meio, o aro em relevo por fora e em volta do furo, e quatro caracteres em relevo, gastos (são
inventados: só traços, sem querer dizer nada). Cobre com pátina verde-marrom nos fundos e o metal
mais claro nos altos, onde o uso gastou. Enfiadas num cordão de cânhamo com um nó na ponta, caídas
meio espalhadas: cada moeda deitada de lado sobre o cordão, inclinada, com a borda no chão.

Cada moeda é uma peça de revolução fechada em anel (o perfil sai do furo, corre pelo verso até a
borda, sobe e volta pela frente até o furo de novo). Os anéis de perto do furo têm `power` baixo:
o círculo vira quadrado e vai se arredondando até a borda. O relevo dos caracteres fica no normal
map; o aro e o furo, na malha.

No jogo: no chão, as moedas girando devagar no cordão; na mão, a Nagi as segura pelo meio.

Rodar:  npm run assets:build -- item-mon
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

R = 0.012            # raio da moeda
HOLE = 0.0034        # meio lado do furo quadrado
T = 0.00055          # meia espessura do campo
RIM = 0.00078        # meia espessura no aro (o relevo)
SQ = 0.12            # `power` do furo: quase quadrado

COPPER = srgb('#9a5f3a')
COPPER_WORN = srgb('#c98d5a')
BRONZE = srgb('#5e3f2a')
PATINA = srgb('#566b4c')
PATINA_DARK = srgb('#36402f')
GRIME = srgb('#33281f')

CORD = srgb('#9c8762')
CORD_DARK = srgb('#5f5038')


# ---------------------------------------------------------------- uma peça de revolução em qualquer eixo


def revolve(it, profile, center, axis, ref, paint, cols, cells, **kw):
    """
    Como Item.lathe, mas com o eixo em qualquer direção (`axis`), e o perfil (raio, altura, power)
    medido a partir de `center`. `ref` diz para onde aponta o lado "x" dos anéis (o furo quadrado
    alinha com ele). Devolve a superfície e o referencial (ua, axis, fa).
    """
    ax = np.asarray(axis, float)
    ax /= np.linalg.norm(ax)
    ua = np.asarray(ref, float) - ax * np.dot(ref, ax)
    ua /= np.linalg.norm(ua)
    fa = np.cross(ua, ax)
    c0 = np.asarray(center, float)
    rings = [ring(tuple(c0 + ax * h), max(r, 1e-4), max(r, 1e-4), u_axis=tuple(ua), f_axis=tuple(fa), power=p)
             for r, h, p in profile]
    s = Surface(rings, it.rect(cells), cols, **kw)
    arc = [0.0]
    for a, b in zip(profile, profile[1:]):
        arc.append(arc[-1] + max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-6))
    s.ts = np.array(arc) / arc[-1]
    s._grid = None
    it.add(s, paint)
    return s, (ua, ax, fa)


# ---------------------------------------------------------------- moeda


def coin_profile():
    """Perfil fechado: do meio da parede do furo, pelo verso, pela borda, pela frente e de volta."""
    a = HOLE
    sq = SQ
    mid = (a + R) / 2
    return [
        (a, 0.0, sq),                        # meio da parede do furo (a costura fica escondida aqui)
        (a, -T, sq),                         # verso: campo liso
        (a + 0.0004, -T, sq),
        (mid, -T, 0.6),
        (R - 0.0012, -T, 1.0),
        (R - 0.0009, -RIM, 1.0),             # verso, aro de fora
        (R - 0.0001, -RIM, 1.0),
        (R, 0.0, 1.0),                       # a borda, gasta
        (R - 0.0001, RIM, 1.0),              # frente, aro de fora
        (R - 0.0011, RIM, 1.0),
        (R - 0.0014, T, 1.0),                # frente: campo com os caracteres
        (mid + 0.0018, T, 0.8),
        (mid - 0.0018, T, 0.38),
        (a + 0.0011, T, 0.22),
        (a + 0.0008, RIM, sq),               # frente, aro do furo
        (a + 0.00005, RIM, sq),
        (a, 0.0, sq),
    ]


def glyphs(seed):
    """Quatro caracteres inventados: segmentos (x0, y0, x1, y1) numa caixa de -1 a 1."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(4):
        segs = []
        # uma ou duas barras horizontais e uma vertical: o esqueleto do caractere
        for y in rng.choice([-0.6, -0.1, 0.4, 0.75], size=rng.integers(1, 3), replace=False):
            x0 = rng.uniform(-0.85, -0.4)
            segs.append((x0, y, rng.uniform(0.4, 0.85), y + rng.uniform(-0.08, 0.08)))
        x = rng.uniform(-0.3, 0.3)
        segs.append((x, rng.uniform(0.6, 0.9), x + rng.uniform(-0.1, 0.1), rng.uniform(-0.9, -0.5)))
        # dois ou três traços soltos: diagonais e pontos
        for _ in range(rng.integers(2, 4)):
            cx, cy = rng.uniform(-0.6, 0.6, 2)
            ang = rng.choice([0.8, 2.3, -0.7, 1.57]) + rng.normal(0, 0.15)
            ln = rng.uniform(0.25, 0.7)
            segs.append((cx, cy, cx + math.cos(ang) * ln, cy + math.sin(ang) * ln))
        out.append(np.array(segs))
    return out


def seg_dist(x, y, segs):
    d = np.full(x.shape, 9.0)
    for x0, y0, x1, y1 in segs:
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - (x0 + t * dx), y - (y0 + t * dy)))
    return d


class Coin:
    def __init__(self, it, center, axis, ref, seed):
        self.seed = seed
        self.glyphs = glyphs(seed)
        self.center = np.asarray(center, float)
        self.surface, self.frame = revolve(it, coin_profile(), center, axis, ref, self.paint, cols=16, cells=(3, 3),
                                           rows=2, linear=True, micro=self.micro, cap_start=False, cap_end=False)
        # uma fileira da malha em cada anel do perfil: o aro e o furo saem com quina
        self.surface.v_rows = self.surface.ts.copy()
        self.surface._grid = None

    def local(self, P):
        """Coordenadas na moeda: x e z no plano (alinhados com o furo) e h na direção do eixo."""
        ua, ax, fa = self.frame
        d = P - self.center
        return d @ ua, d @ ax, d @ fa

    def letters(self, P):
        """Máscara dos caracteres em relevo (0 a 1), já gasta, só na frente."""
        x, h, z = self.local(P)
        mid = (HOLE + R) / 2
        box = 0.0024
        m = np.zeros(x.shape)
        # em cima, embaixo, à direita, à esquerda do furo (a ordem de leitura tradicional)
        for (cx, cz), segs in zip(((0, mid), (0, -mid), (mid, 0), (-mid, 0)), self.glyphs):
            gx, gy = (x - cx) / box, (z - cz) / box
            d = seg_dist(gx, gy, segs)
            m = np.maximum(m, 1 - smoothstep(0.17, 0.26, d))
        wear = smoothstep(-0.35, 0.15, noise3(P, 900, seed=self.seed + 3))
        front = smoothstep(T * 0.5, T * 0.9, h)
        return m * (0.5 + 0.5 * wear) * front

    def zones(self, P):
        x, h, z = self.local(P)
        r = np.hypot(x, z)
        sqr = np.maximum(np.abs(x), np.abs(z))
        rim_out = smoothstep(R - 0.0016, R - 0.0011, r)
        rim_in = 1 - smoothstep(HOLE + 0.0008, HOLE + 0.0012, sqr)
        return h, rim_out, rim_in

    def micro(self, U, V, P):
        h, rim_out, rim_in = self.zones(P)
        bumps = 0.00002 * fbm3(P, 1500, 2, seed=self.seed)
        pits = -0.00003 * smoothstep(0.4, 0.8, noise3(P, 2200, seed=self.seed + 5))
        return 0.00018 * self.letters(P) + bumps + pits

    def paint(self, U, V, P):
        h, rim_out, rim_in = self.zones(P)
        high = np.maximum(np.maximum(rim_out, rim_in), self.letters(P))
        n = fbm3(P, 700, 3, seed=self.seed + 1)
        base = mix(BRONZE, COPPER, smoothstep(-0.5, 0.4, n))
        # Pátina nos fundos (campo), em manchas; os altos gastos mostram o cobre
        pat = smoothstep(-0.4, 0.25, fbm3(P, 450, 3, seed=self.seed + 2))
        col = mix(base, mix(PATINA_DARK, PATINA, smoothstep(-0.3, 0.5, n)), pat * 0.85 * (1 - 0.8 * high))
        col = mix(col, GRIME, smoothstep(0.3, 0.7, fbm3(P, 1200, 2, seed=self.seed + 4)) * 0.35 * (1 - high))
        col = mix(col, COPPER_WORN, high * (0.75 + 0.25 * smoothstep(-0.3, 0.4, n)))
        # A borda, de lado, gasta e escura
        edge = 1 - smoothstep(RIM * 0.55, RIM * 0.9, np.abs(h))
        col = mix(col, mix(BRONZE, COPPER, 0.5), edge * 0.5)
        return col


# ---------------------------------------------------------------- cordão


def cord_paint(U, V, P):
    """Cânhamo de dois cabos torcidos: faixas em hélice, fiapos claros e sujeira."""
    twist = np.sin(2 * np.pi * (2 * U + 40 * V))
    n = fbm3(P, 600, 2, seed=21)
    col = mix(CORD_DARK, CORD, 0.75 + 0.25 * smoothstep(-0.6, 0.4, n))
    return col * (0.84 + 0.16 * twist)[..., None]


CORD_R = 0.0013

# As moedas caídas: posição no chão (x, z), inclinação (graus), para onde a frente olha (1 = para a
# próxima moeda, -1 = para a anterior: aí o verso fica para cima) e um giro de lado (graus)
COINS = (
    ((-0.0128, 0.0118), 28, 1, 15),
    ((0.0152, 0.0188), 52, 1, -20),
    ((0.0312, -0.0062), 24, -1, 25),
    ((0.0042, -0.0172), 40, 1, -10),
)
KNOT_END = (-0.0378, 0.0198)
TAIL = ((-0.0158, -0.0202), (-0.0258, -0.0152))


def _flat(v):
    v = np.array([v[0], 0.0, v[1]]) if len(v) == 2 else np.array(v, float)
    v[1] = 0.0
    return v / np.linalg.norm(v)


def build():
    it = Item('mon', tex=512, grid=8)
    up = np.array([0.0, 1.0, 0.0])
    xz = [np.array([x, 0.0, z]) for (x, z), *_ in COINS]
    stops = [np.array([KNOT_END[0], 0.0, KNOT_END[1]])] + xz + [np.array([TAIL[0][0], 0.0, TAIL[0][1]])]
    path = [stops[0] + np.array([0.0, CORD_R, 0.0])]
    coins = []
    for k, ((x, z), tilt_deg, face, yaw_deg) in enumerate(COINS):
        here, prev, nxt = stops[k + 1], stops[k], stops[k + 2]
        go = _flat(nxt - prev)                       # o cordão segue de uma moeda à outra
        side = np.cross(go, up)
        yaw = math.radians(yaw_deg)
        lean = go * math.cos(yaw) + side * math.sin(yaw)
        tilt = math.radians(tilt_deg)
        through = up * math.cos(tilt) + lean * math.sin(tilt)     # o cordão passa no furo nesta direção
        if face < 0:
            through = -up * math.cos(tilt) + lean * math.sin(tilt)
        axis = through * face
        c = here + up * (R * math.sin(tilt) + RIM)                # a borda de baixo encosta no chão
        coins.append(Coin(it, c, axis, side + go * 0.3 * (k - 1.5), seed=7 + k * 13))
        # entra por um lado do furo e sai pelo outro, na direção do furo
        # entre uma moeda e outra o cordão desce até perto do chão, sem dobrar em quina
        if k > 0:
            mid_in = (path[-1] + (c - through * 0.006)) / 2
            mid_in[1] = CORD_R + 0.35 * max(mid_in[1] - CORD_R, 0.0)
            path.append(mid_in)
        path += [c - through * 0.006, c, c + through * 0.006]
    for x, z in TAIL:
        path.append(np.array([x, CORD_R, z]))
    path = np.array(path)
    path[:, 1] = np.maximum(path[:, 1], CORD_R)
    it.tube([tuple(p) for p in path], [CORD_R] * len(path), cord_paint, cols=6, rows=int(len(path) * 1.4), cells=(2, 5),
            ref=(0, 1, 0), micro=cord_micro)
    # O nó na ponta: uma bolota torta de cordão
    knot = path[0] + np.array([-0.0025, 0.0008, 0.0008])
    it.tube([tuple(knot + d) for d in ((-0.0018, 0.0, 0.0), (0.0, 0.0004, 0.0004), (0.0018, 0.0, 0.0))],
            [0.0019, 0.0026, 0.0019], cord_paint, cols=8, rows=6, cells=(2, 2), ref=(0, 1, 0), caps=0.0012,
            micro=cord_micro)
    # A moeda é um anel fechado (furo e borda com normais opostas): confere que a orientação das faces
    # saiu para fora (o kit escolhe pela maioria dos vértices)
    for c in coins:
        assert c.surface.grid()[2] > 0, 'moeda com as faces viradas para dentro'
    return it


def cord_micro(U, V, P):
    return 0.0002 * np.sin(2 * np.pi * (2 * U + 40 * V)) + 0.00003 * fbm3(P, 3000, 2, seed=22)


finish(build(), grip=(0.0, 0.006, 0.0), icon=dict(az=10, el=62), budget=2500)
