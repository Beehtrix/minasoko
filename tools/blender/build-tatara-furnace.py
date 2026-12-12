"""
A grande fornalha tatara de Homura: o galpão alto (takadono) onde a vila dos ferreiros funde o ferro
da areia. Uma peça só, com a origem no centro da base e a entrada larga olhando para +z:

  tatara-furnace  galpão de 6 x 5 vãos (10,9 x 9,1 m de paredes), de planta quase quadrada, com o
                  telhado alto de telha cinza em duas águas (cumeeira em x, beiral de 1,2 m) e, na
                  cumeeira, o lanternim (koshi-yane): um telhadinho elevado sobre venezianas, por onde
                  sai a fumaça. Paredes baixas de pedra de lava (basalto) em volta, com barro por cima
                  nos vãos fechados; nos lados, os três vãos do meio são abertos acima do muro, só com
                  ripas de pé. Na frente, a entrada de dois vãos (3,4 m livres) com a corda sagrada
                  (shimenawa) e as tiras de papel.
                  Dentro, no meio do chão de terra, o forno: uma caixa comprida e baixa de barro
                  (3,1 x 1,3 x 1,2 m), preta de fuligem em cima, com a boca acesa, as ventaneiras de
                  bambu dos dois lados ligadas ao duto de ar e os furos de escória nas pontas. Dos dois
                  lados, os foles de pedal (tenbin-fuigo): a caixa do fole com a tábua grande de
                  balancim sobre o cavalete e as cordas em que os sopradores se seguram. Em volta, os
                  quatro pilares grossos (oshitate-bashira) com as vigas que os amarram; nas pontas do
                  forno, o monte de carvão e o de areia de ferro, com o cesto e a pá; ferramentas
                  longas (varões de ferro, rodo e pá) encostadas no muro do fundo, e o oratório do
                  deus do ferro (kamidana) no alto da parede. Lá fora, à direita, a pilha de blocos de
                  ferro bruto (kera) saídos do forno; à esquerda, fardos de carvão em pirâmide.

Kit 2 (detalhado): telhas redondas com os discos do beiral, cumeeira em camadas com as telhas de
demônio, caibros, enfeite da empena; pilares chanfrados, tesouras do telhado por dentro (vigas,
pendurais, terças e cumeeira), forro escurecido de fumaça, venezianas do lanternim.

Jogo (a colisão são 148 triângulos em sólidos convexos; o limite é 160):
  - as paredes são caixas de pé (faces inclinadas para trás "seguram" a Nagi no ar: o controle a dá
    por pousada nelas);
  - ela entra pela frente (a aba do beiral passa a 2,3 m) e anda em volta do forno, entre o cercado
    e as paredes, sem bater a cabeça: o telhado é oco por dentro (uma laje inclinada por água);
  - o forno, os foles e os quatro pilares do meio ficam num cercado sagrado (guarda-corpo e corda
    entre os pilares), que é um sólido só: um prisma de cinco lados que sobe até debaixo do telhado,
    com o alto paralelo às águas. Ela não pisa no fogo nem nos foles, e não se pendura no cercado;
  - as águas têm ~39 graus: ela anda nelas, mas não as agarra como borda (a normal tem y < 0,8); só a
    aba plana do beiral da frente e do fundo (~2,8 m) é borda de pendurar. Por isso, de dentro, ela
    não sobe pelo vão entre a parede e o telhado;
  - de fora, ela se pendura no beiral, sobe e anda pela água até o lanternim, um prisma de cinco
    lados de paredes de pé e alto íngreme;
  - a pilha de kera e a de fardos de carvão são caixas.

Rodar:  blender -b -P tools/blender/build-tatara-furnace.py   (ou: npm run assets:build -- tatara-furnace)
Gera:   assets-src/tatara-furnace.blend, frontend/public/assets/models/tatara-furnace.glb,
        docs/previews/tatara-furnace.png (e os closes tatara-furnace-*.png)
"""
import fcntl
import math
import os
import random
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib import preview  # noqa: E402
from lib.architecture import FASCIA, ROOT, Building, _bounds, _emit, finish, spaced  # noqa: E402
from lib.mesh import to_bl  # noqa: E402

NAME = 'tatara-furnace'
BUDGET = 15000
K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- galpão ----------
NX, NZ = 6, 5
X1, Z1 = NX * K / 2, NZ * K / 2      # meia largura e meia profundidade das paredes (5,46 x 4,55)
PLATE = 3.1                           # topo das paredes
LOW = 1.1                             # topo do muro de basalto
WT = 0.18                             # meia espessura do muro
SILL = 0.12                           # viga deitada em cima do muro
POST = 0.24                           # pilar de parede (chanfrado)
RAIL = 2.6                            # verga da entrada
RAIL_OPEN = 2.35                      # travessa em cima das ripas dos vãos abertos
DOOR = K - POST / 2                   # meia largura livre da entrada
# Bancadas: 'c' fechado (barro), 'w' fechado com janela, 'o' aberto (ripas), 'e' entrada
FRONT = 'cweewc'
BACK = 'cwccwc'
SIDE = 'coooc'

# ---------- telhado ----------
OVER, VERGE = 1.2, 0.9
ROOF = dict(S.ROOF_TILED, pitch=math.radians(36), sag=0.15, lift=0.2, overhang=OVER, verge=VERGE)
TILES = dict(tile_pitch=0.5, tile_r=0.085, rafter=(0.09, 0.1, 0.7))
EZ = Z1 + OVER                        # borda do beiral em z
EX = X1 + VERGE                       # borda do beiral da empena em x
LIP = 0.9                             # aba plana de colisão no beiral
SLAB = 0.35                           # espessura da laje de colisão na cumeeira

# ---------- forno, foles, pilares centrais ----------
FURNACE = [(0.0, 1.57, 0.64), (0.3, 1.6, 0.67), (0.7, 1.55, 0.6), (1.02, 1.48, 0.5), (1.2, 1.45, 0.46)]
FH = FURNACE[-1][0]
MOUTH = (1.18, 0.17, 0.2)            # boca: meia largura x, meia largura z, fundo
BX, BZ0, BZ1 = 1.95, 1.3, 2.8        # caixa do fole: meia largura e faixa de z
DUCT = (0.86, 1.06)                   # duto de ar (faixa de z)
OX, OZ, OR = 2.45, 2.75, 0.2          # pilares centrais, nos cantos do cercado do forno
PEN = (OX + OR + 0.05, OZ + OR + 0.05)  # meia largura x e z do sólido do cercado
O_TOP = 4.2                           # topo dos pilares centrais (vigas)

# ---------- lanternim ----------
LX, LZ = 1.5 * K, 0.75
L_UP = 1.0                            # placa do lanternim acima da cumeeira
L_ROOF = dict(S.ROOF_TILED, pitch=math.radians(30), sag=0.1, lift=0.12, overhang=0.55, verge=0.45, thickness=0.14,
              ridge=(0.26, 0.2))

# ---------- kera e fardos de carvão ----------
KERA = (6.85, -1.5, 8.55, 1.3, 0.72)  # caixa da pilha: x0, z0, x1, z1, altura
BALE_R = 0.22                         # raio do fardo de carvão
BALE_Z = -1.0                         # meio da pilha de fardos, encostada no muro da esquerda
# caixa de colisão dos fardos: x de fora, x do muro, altura e meia profundidade
BALES = (-X1 - WT - 6 * BALE_R - 0.1, -X1 - WT, 4 * BALE_R + 0.02, 0.84)


# =================== perfil do telhado (as mesmas contas de Building.roof) ===================
class Pitch:
    def __init__(self, ez, over, plate, o):
        self.ez, self.plate, self.th, self.sag = ez, plate, o['thickness'], o['sag']
        self.rise = math.tan(o['pitch']) * ez
        self.tw = over / ez
        self.eave = plate + self.th - self.prof(self.tw)

    def prof(self, t):
        return self.rise * ((1 - self.sag) * t + self.sag * t * t)

    def y(self, z):
        """Topo da telha a `z` metros da cumeeira (medido em planta)."""
        t = 1 - abs(z) / self.ez
        return self.eave + self.prof(t)

    def under(self, z):
        """Face de baixo do telhado (forro) a `z` da cumeeira."""
        return self.y(z) - self.th


MAIN = Pitch(EZ, OVER, PLATE, ROOF)
CREST = MAIN.y(0.0)                   # topo da telha na cumeeira
L_PLATE = CREST + L_UP


# =================== ajudantes ===================
def flat(b, mat, pts, out, at=(0.31, 0.47), k=0.004):
    """Face de cor chapada: a textura encolhida num ponto (fuligem com S.DARK, brasa com S.LACQUER)."""
    pts = [Vector(p) for p in pts]
    _emit(b.mb(mat), pts, [(at[0] + p.x * k, at[1] + (p.z + p.y) * k) for p in pts], out)


def col_hull(b, faces):
    """Sólido convexo de colisão a partir das faces dadas (cada uma, um polígono convexo)."""
    allp = [Vector(p) for f in faces for p in f]
    c = sum(allp, Vector()) / len(allp)
    start = len(b.col.faces)
    for f in faces:
        f = [Vector(p) for p in f]
        mid = sum(f, Vector()) / len(f)
        _emit(b.col, f, [(0, 0)] * len(f), mid - c)
    b._solid(start)


def col_extrude(b, section, axis, a0, a1):
    """
    Prisma de colisão: o polígono convexo `section` [(u, y), ...] (u = z se axis='x', x se axis='z')
    levado de a0 a a1 ao longo do eixo. Seção triangular: 8 triângulos.
    """
    def P(s, u, y):
        return (s, y, u) if axis == 'x' else (u, y, s)
    n = len(section)
    faces = [[P(a0, u, y) for u, y in section], [P(a1, u, y) for u, y in section]]
    for i in range(n):
        (u0, y0), (u1, y1) = section[i], section[(i + 1) % n]
        faces.append([P(a0, u0, y0), P(a0, u1, y1), P(a1, u1, y1), P(a1, u0, y0)])
    col_hull(b, faces)


class Bay:
    """Um vão de parede: `u` corre ao longo (0 a L), `d` sai para fora, `y` é a altura."""

    def __init__(self, a, c):
        a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
        n = UP.cross(c3 - a3).normalized()
        if n.dot((a3 + c3) / 2) < 0:
            n = -n
        self.o, self.r, self.n, self.L = a3, (c3 - a3).normalized(), n, (c3 - a3).length

    def p(self, u, y, d=0.0):
        return self.o + self.r * u + self.n * d + UP * y

    def quad(self, b, mat, u0, u1, y0, y1, d, inward=False, rect=None):
        n = -self.n if inward else self.n
        pts = [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)]
        if rect is not None:
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if inward:
                uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
            b.quad(mat, pts, uvs, out=n, rect=rect)
        else:
            b.quad(mat, pts, out=n)

    def box(self, b, mat, u0, u1, y0, y1, d0, d1, along='y', faces='xXyYzZ'):
        p0, p1 = self.p(u0, y0, d0), self.p(u1, y1, d1)
        lo = tuple(min(p0[k], p1[k]) for k in range(3))
        hi = tuple(max(p0[k], p1[k]) for k in range(3))
        if along == 'u':
            along = 'x' if abs(self.r.x) > 0.5 else 'z'
        b.box(mat, lo, hi, along=along, faces=faces)


def lump(b, rng, mat, c, size, yaw=None, ground=True, flat_at=None):
    """Bloco irregular (kera, escória, pedra): caixa torta de oito cantos sacudidos."""
    sx, sy, sz = size
    yaw = rng.uniform(0, math.pi) if yaw is None else yaw
    cs, sn = math.cos(yaw), math.sin(yaw)
    cx, cy, cz = c
    P = {}
    for ix in (-1, 1):
        for iy in (-1, 1):
            for iz in (-1, 1):
                k = rng.uniform(0.72, 1.0) if iy > 0 else rng.uniform(0.9, 1.08)
                x, z = ix * sx * k + rng.uniform(-0.04, 0.04) * sx, iz * sz * k + rng.uniform(-0.04, 0.04) * sz
                y = cy + iy * sy * (rng.uniform(0.8, 1.1) if iy > 0 else 1.0)
                if ground and iy < 0:
                    y = max(0.0, y)
                P[(ix, iy, iz)] = Vector((cx + x * cs + z * sn, y, cz - x * sn + z * cs))
    faces = [
        [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)], [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
        [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)],
        [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)],
    ]
    if not ground:
        faces.append([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)])
    center = sum(P.values(), Vector()) / 8
    for f in faces:
        pts = [P[k] for k in f]
        mid = sum(pts, Vector()) / 4
        if flat_at is not None:
            flat(b, mat, pts, mid - center, at=flat_at, k=0.05)
        else:
            b.quad(mat, pts, out=mid - center)


def heap(b, mat, x, z, rx, rz, h, n=10, uv=1.0, seed=0, flat_at=None):
    """Monte (carvão, areia): perfil de cone arredondado, planta oval um pouco torta."""
    rng = random.Random(seed)
    wob = [1 + rng.uniform(-0.08, 0.08) for _ in range(n)]
    prof = [(1.0, 0.0), (0.8, 0.36), (0.55, 0.7), (0.28, 0.92), (0.0, 1.0)]
    P, UV = [], []
    for i, (r, f) in enumerate(prof[:-1]):
        row = [Vector((x + rx * r * wob[j] * math.cos(2 * math.pi * j / n), h * f, z + rz * r * wob[j] * math.sin(2 * math.pi * j / n)))
               for j in range(n)]
        P.append(row)
        if flat_at is not None:
            UV.append([(flat_at[0] + 0.01 * j / n, flat_at[1] + 0.01 * i) for j in range(n + 1)])
        else:
            UV.append([(uv * 2 * math.pi * max(rx, rz) * r * j / n / T, uv * h * f * 1.6 / T) for j in range(n + 1)])
    AD.grid(b, mat, P, UV, smooth=True, closed=True, inside=(x, 0.0, z))
    apex = Vector((x, h, z))
    rim = P[-1]
    for j in range(n):
        p, q = rim[j], rim[(j + 1) % n]
        mid = (p + q + apex) / 3
        uvs = [UV[-1][j], UV[-1][j + 1], UV[-1][j]]
        _emit(b.mb(mat), [p, q, apex], uvs, mid - Vector((x, 0.0, z)), smooth=True)


# =================== paredes ===================
def wall_lines():
    """As quatro paredes: (nome, lista de vãos (a, c) da esquerda para a direita de quem olha de fora, tipos)."""
    xs = [-X1 + K * i for i in range(NX + 1)]
    zs = [-Z1 + K * j for j in range(NZ + 1)]
    return [
        ('front', [((xs[i], Z1), (xs[i + 1], Z1)) for i in range(NX)], FRONT),
        ('back', [((xs[i + 1], -Z1), (xs[i], -Z1)) for i in reversed(range(NX))], BACK),
        ('right', [((X1, zs[j + 1]), (X1, zs[j])) for j in reversed(range(NZ))], SIDE),
        ('left', [((-X1, zs[j]), (-X1, zs[j + 1])) for j in range(NZ)], SIDE),
    ]


def basalt_walls(b):
    """Muro de pedra de lava em volta (aberto na entrada), com a viga deitada em cima."""
    e = WT
    pieces = [
        ((-X1 - e, 0, -Z1 - e), (X1 + e, LOW, -Z1 + e), 'x'),                        # fundo
        ((-X1 - e, 0, -Z1 + e), (-X1 + e, LOW, Z1 - e), 'z'),                        # esquerda
        ((X1 - e, 0, -Z1 + e), (X1 + e, LOW, Z1 - e), 'z'),                          # direita
        ((-X1 - e, 0, Z1 - e), (-K, LOW, Z1 + e), 'x'),                              # frente, à esquerda
        ((K, 0, Z1 - e), (X1 + e, LOW, Z1 + e), 'x'),                                # frente, à direita
    ]
    for lo, hi, along in pieces:
        b.box(S.BASALT, lo, hi, along='y', faces='xXzZY')
        s = 0.13
        if along == 'x':
            b.box(S.DARK, (lo[0], LOW, (lo[2] + hi[2]) / 2 - s), (hi[0], LOW + SILL, (lo[2] + hi[2]) / 2 + s), along='x',
                  faces='xXzZY')
        else:
            b.box(S.DARK, ((lo[0] + hi[0]) / 2 - s, LOW, lo[2] - (2 * e if lo[2] < 0 else 0)),
                  ((lo[0] + hi[0]) / 2 + s, LOW + SILL, hi[2] + (2 * e if hi[2] > 0 else 0)), along='z', faces='xXzZY')
    with b.details():
        # Pedras maiores de canto (o muro amarrado nas quinas) e a fiada de baixo, saliente
        rng = random.Random(4)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for k, (y0, y1) in enumerate(((0.0, 0.42), (0.42, 0.78), (0.78, LOW))):
                    long_x = (k % 2 == 0)
                    ax = 0.62 if long_x else 0.24
                    az = 0.24 if long_x else 0.62
                    cx, cz = sx * (X1 + WT - ax + 0.02), sz * (Z1 + WT - az + 0.02)
                    b.box(S.BASALT, (cx - ax, y0 + 0.01, cz - az), (cx + ax, y1 - 0.01, cz + az), faces='xXzZY')
        for lo, hi, along in pieces:
            b.box(S.BASALT, (lo[0] - 0.05, 0, lo[2] - 0.05), (hi[0] + 0.05, 0.22, hi[2] + 0.05), faces='xXzZY')
        del rng


def bay_fill(b, bay, kind):
    """Um vão acima do muro: barro (com janela de treliça), ripas abertas ou a entrada."""
    u0, u1 = POST / 2, bay.L - POST / 2
    top = PLATE - 0.2
    y0 = LOW + SILL
    if kind == 'e':
        return
    if kind in 'cw':
        for inward, d in ((False, 0.05), (True, -0.05)):
            bay.quad(b, S.EARTH, u0, u1, y0, top, d, inward)
        with b.details():   # travessa de madeira no meio do barro (nuki)
            bay.box(b, S.DARK, u0, u1, 2.15, 2.25, -0.07, 0.07, along='u', faces='yYzZxX')
        if kind == 'w':
            m = bay.L / 2
            wy0, wy1 = 1.45, 2.05
            for inward, d in ((False, 0.075), (True, -0.075)):
                bay.quad(b, S.PANELS, m - 0.5, m + 0.5, wy0, wy1, d, inward, rect=S.PANEL['lattice'])
            fw = 0.07
            bay.box(b, S.DARK, m - 0.5 - fw, m + 0.5 + fw, wy1, wy1 + fw, -0.09, 0.09, along='u')
            bay.box(b, S.DARK, m - 0.5 - fw - 0.05, m + 0.5 + fw + 0.05, wy0 - 0.06, wy0, -0.09, 0.12, along='u')
            for ua, ub in ((m - 0.5 - fw, m - 0.5), (m + 0.5, m + 0.5 + fw)):
                bay.box(b, S.DARK, ua, ub, wy0, wy1, -0.09, 0.09, faces='xXzZ')
        return
    # 'o': ripas de pé até a travessa, barro acima dela
    bay.box(b, S.DARK, u0, u1, RAIL_OPEN, RAIL_OPEN + 0.12, -0.08, 0.08, along='u')
    for inward, d in ((False, 0.05), (True, -0.05)):
        bay.quad(b, S.EARTH, u0, u1, RAIL_OPEN + 0.12, top, d, inward)
    with b.details():
        n = int((u1 - u0) / 0.17)
        for k in range(n):
            u = u0 + (u1 - u0) * (k + 0.5) / n
            bay.box(b, S.DARK, u - 0.028, u + 0.028, y0, RAIL_OPEN, -0.04, 0.04, faces='xXzZ')


def walls(b):
    """Muro, pilares, vigas do topo e os vãos de cima; a entrada com a verga e o barro acima dela."""
    basalt_walls(b)
    # Pilares: nos vãos do muro saem de cima dele; os da entrada vão ao chão sobre pedras
    posts = set()
    for _name, bays, _kinds in wall_lines():
        for a, c in bays:
            posts.add((round(a[0], 4), round(a[1], 4)))
            posts.add((round(c[0], 4), round(c[1], 4)))
    for x, z in sorted(posts):
        door = abs(z - Z1) < 1e-3 and abs(abs(x) - K) < 1e-3
        if abs(z - Z1) < 1e-3 and abs(x) < 1e-3:
            continue   # no meio da entrada não há pilar
        y0 = 0.0 if door else LOW + SILL
        b.post(x, z, y0, PLATE - 0.2, size=POST, col=False, shape='chamfer')
        if door:
            with b.details():
                AD.stone_base(b, x, z, 0.0, 0.14, 0.24, 0.17, n=8, mat=S.GRANITE)
    # Vigas do topo (keta) em volta
    h = 0.13
    y0, y1 = PLATE - 0.2, PLATE
    b.box(S.DARK, (-X1 - 0.2, y0, Z1 - h), (X1 + 0.2, y1, Z1 + h), along='x', faces='xXzZyY')
    b.box(S.DARK, (-X1 - 0.2, y0, -Z1 - h), (X1 + 0.2, y1, -Z1 + h), along='x', faces='xXzZyY')
    for sx in (-1, 1):
        b.box(S.DARK, (sx * X1 - h, y0, -Z1 - 0.2), (sx * X1 + h, y1, Z1 + 0.2), along='z', faces='xXzZyY')
    # Vãos
    for _name, bays, kinds in wall_lines():
        for (a, c), kind in zip(bays, kinds):
            bay_fill(b, Bay(a, c), kind)
    # Entrada: verga, barro acima e a soleira de pedra rente ao chão
    b.box(S.DARK, (-K, RAIL, Z1 - 0.12), (K, RAIL + 0.16, Z1 + 0.12), along='x', faces='yYzZ')
    for out, z in ((1, Z1 + 0.05), (-1, Z1 - 0.05)):
        b.quad(S.EARTH, [(-K + 0.12, RAIL + 0.16, z), (K - 0.12, RAIL + 0.16, z), (K - 0.12, PLATE - 0.2, z),
                         (-K + 0.12, PLATE - 0.2, z)], out=(0, 0, out))
    b.box(S.GRANITE, (-K + 0.1, 0, Z1 - 0.2), (K - 0.1, 0.03, Z1 + 0.2), along='x', faces='zZY')


# =================== telhado e estrutura de dentro ===================
def ceiling(b):
    """Forro escurecido debaixo das águas (o kit só fecha o beiral) e o barro das empenas por dentro."""
    zs = [Z1, 3.4, 2.2, 1.1, 0.0]
    for sgn in (1, -1):
        for za, zb in zip(zs, zs[1:]):
            ya, yb = MAIN.under(za) - 0.01, MAIN.under(zb) - 0.01
            pts = [(-X1, ya, sgn * za), (X1, ya, sgn * za), (X1, yb, sgn * zb), (-X1, yb, sgn * zb)]
            b.quad(S.DARK, pts, out=(0, -1, 0))
    curve = [(-Z1 + 0.0, PLATE)] + [(z, MAIN.under(abs(z)) - 0.02) for z in (-3.4, -2.2, -1.1, 0.0, 1.1, 2.2, 3.4)] + [(Z1, PLATE)]
    for sx in (-1, 1):
        x = sx * (X1 - 0.06)
        for (za, ya), (zb, yb) in zip(curve, curve[1:]):
            pts = [(x, PLATE, za), (x, PLATE, zb), (x, yb, zb), (x, ya, za)]
            b.quad(S.EARTH, pts, out=(-sx, 0, 0))


def trusses(b):
    """Vigas que atravessam o galpão (hari) sobre as paredes, pendurais, terças e a cumeeira."""
    xs = [-2 * K, -K, 0.0, K, 2 * K]
    for x in xs:   # na altura das vigas do topo (o forro encosta nelas na linha das paredes)
        b.box(S.DARK, (x - 0.13, PLATE - 0.28, -Z1), (x + 0.13, PLATE, Z1), along='z', faces='xXyY')
    top = PLATE
    ridge_lo = MAIN.under(0.0) - 0.24
    b.box(S.DARK, (-X1, ridge_lo, -0.12), (X1, MAIN.under(0.0), 0.12), along='x', faces='xXyzZ')
    for sz in (-1, 1):
        z = sz * 3.0
        y1 = MAIN.under(3.0 + 0.1)
        b.box(S.DARK, (-X1, y1 - 0.16, z - 0.09), (X1, y1, z + 0.09), along='x', faces='xXyzZ')
    with b.details():
        for x in xs:
            b.post(x, 0.0, top, ridge_lo, size=0.16, col=False)
            for sz in (-1, 1):
                b.post(x, sz * 3.0, top, MAIN.under(3.1) - 0.16, size=0.14, col=False)
            # escoras do pendural até a terça
            for sz in (-1, 1):
                b.beam(S.DARK, (x, top + 0.6, sz * 0.1), (x, MAIN.under(1.6) - 0.05, sz * 1.6), 0.1, 0.1, ends=False)


def central_posts(b):
    """Os quatro pilares grossos (oshitate-bashira) em volta do forno, com as vigas que os amarram."""
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * OX, sz * OZ
            AD.column(b, S.DARK, x, z, 0.0, O_TOP, OR, OR * 0.92, n=10)
            with b.details():
                AD.stone_base(b, x, z, 0.0, 0.16, 0.34, 0.26, n=8, mat=S.BASALT)
                # Cinta de ferro no pé do pilar (o calor racha a madeira)
                AD.lathe(b, S.BRONZE, x, z, [(OR + 0.012, 0.3), (OR + 0.016, 0.36), (OR + 0.012, 0.42)], n=10)
    for sz in (-1, 1):   # vigas ao comprido, por cima: delas pendem as cordas dos foles
        b.box(S.DARK, (-OX - 0.35, O_TOP - 0.36, sz * OZ - 0.16), (OX + 0.35, O_TOP, sz * OZ + 0.16), along='x')
    for sx in (-1, 1):   # e de través, mais baixas
        b.box(S.DARK, (sx * OX - 0.15, O_TOP - 0.72, -OZ - 0.35), (sx * OX + 0.15, O_TOP - 0.4, OZ + 0.35), along='z')
    # Cercado sagrado: guarda-corpo de madeira entre os pilares, na altura da cintura, e uma corda com
    # papel na frente e no fundo (ninguém além dos ferreiros passa)
    for sz in (-1, 1):
        b.box(S.WOOD, (-OX, 0.92, sz * (OZ + 0.06) - 0.05), (OX, 1.02, sz * (OZ + 0.06) + 0.05), along='x')
        b.box(S.DARK, (-OX, 0.0, sz * (OZ + 0.06) - 0.04), (OX, 0.1, sz * (OZ + 0.06) + 0.04), along='x', faces='xXzZY')
    for sx in (-1, 1):
        b.box(S.WOOD, (sx * (OX + 0.06) - 0.05, 0.92, -OZ), (sx * (OX + 0.06) + 0.05, 1.02, OZ), along='z')
        b.box(S.DARK, (sx * (OX + 0.06) - 0.04, 0.0, -OZ), (sx * (OX + 0.06) + 0.04, 0.1, OZ), along='z', faces='xXzZY')
    with b.details():
        for sz in (-1, 1):
            z = sz * (OZ + OR + 0.02)
            pts = [(x, 2.3 - 0.22 * (1 - (x / OX) ** 2), z) for x in spaced(-OX, OX, 0.7)]
            AD.rope(b, S.THATCH, pts, 0.03, n=5, caps=True, twist=0.8)
            for x in (-1.2, 0.0, 1.2):
                AD.shide(b, x - 0.04, 2.3 - 0.22 * (1 - (x / OX) ** 2) - 0.03, z + sz * 0.03, length=0.22, width=0.05, steps=3)


def lanternim(b):
    """Lanternim (koshi-yane): telhadinho sobre a cumeeira, em venezianas por onde sai a fumaça."""
    yb = MAIN.y(LZ)                        # o telhado grande no pé das venezianas
    # Soleiras deitadas no telhado, pilares e vigas do topo
    for sz in (-1, 1):
        z = sz * LZ
        b.box(S.DARK, (-LX - 0.1, yb - 0.08, z - 0.09), (LX + 0.1, yb + 0.12, z + 0.09), along='x', faces='xXzZY')
        b.box(S.DARK, (-LX - 0.1, L_PLATE - 0.14, z - 0.08), (LX + 0.1, L_PLATE, z + 0.08), along='x', faces='xXzZyY')
        for x in (-LX, 0.0, LX):
            b.post(x, z, yb + 0.1, L_PLATE - 0.14, size=0.16, col=False)
        # Fundo escuro de fumaça atrás das venezianas
        flat(b, S.DARK, [(-LX, yb + 0.1, z - sz * 0.05), (LX, yb + 0.1, z - sz * 0.05), (LX, L_PLATE - 0.14, z - sz * 0.05),
                         (-LX, L_PLATE - 0.14, z - sz * 0.05)], (0, 0, sz))
        # Venezianas: tábuas inclinadas, a borda de fora mais baixa (a chuva escorre para fora)
        with b.details():
            n = 4
            for k in range(n):
                y = yb + 0.22 + (L_PLATE - 0.32 - yb - 0.22) * (k + 0.5) / n
                prof = [(-0.07, 0.06), (0.1, -0.06), (0.1, -0.035), (-0.07, 0.085)]
                AD.extrude(b, S.WOOD, [(sz * u, v) for u, v in prof], (0.0, y, z), (0, 0, 1), (0, 1, 0), 2 * LX - 0.1)
    for sx in (-1, 1):
        b.box(S.DARK, (sx * LX - 0.08, L_PLATE - 0.14, -LZ - 0.1), (sx * LX + 0.08, L_PLATE, LZ + 0.1), along='z',
              faces='xXzZyY')
        # Ponta fechada de tábua, do telhado grande até a placa
        x = sx * (LX + 0.02)
        zs = [-LZ, -0.4, 0.0, 0.4, LZ]
        for za, zb in zip(zs, zs[1:]):
            b.quad(S.DARK, [(x, MAIN.y(za) - 0.02, za), (x, MAIN.y(zb) - 0.02, zb), (x, L_PLATE - 0.14, zb),
                            (x, L_PLATE - 0.14, za)], out=(sx, 0, 0))
    return b.roof((-LX, -LZ, LX, LZ), L_PLATE, L_ROOF, hip=0.0, axis='x', gable_mat=S.DARK, col=False, detail=True,
                  fascia_mat=S.DARK, tile_pitch=0.42, tile_r=0.075, rafter=(0.07, 0.08, 0.5))


# =================== forno e foles ===================
def ring8(hx, hz, y, c=0.16):
    """Anel do forno: retângulo de cantos chanfrados (oito pontos)."""
    pts = [(hx, -hz + c), (hx, hz - c), (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c), (-hx + c, -hz), (hx - c, -hz)]
    return [Vector((x, y, z)) for x, z in pts]


def furnace(b):
    """O forno de barro: corpo, boca acesa, fuligem, ventaneiras, duto de ar e furos de escória."""
    rings = [ring8(hx, hz, y) for y, hx, hz in FURNACE]
    per = []
    for r in rings:
        d, acc = [0.0], 0.0
        for i in range(8):
            acc += (r[(i + 1) % 8] - r[i]).length
            d.append(acc)
        per.append(d)
    # Barro cru embaixo, preto de fuligem em cima (cada faixa, um material)
    bands = [(0, 1, S.EARTH, None), (1, 2, S.EARTH, None), (2, 3, S.DARK, (0.31, 0.47)), (3, 4, S.DARK, (0.31, 0.47))]
    for i0, i1, mat, at in bands:
        P = [rings[i0], rings[i1]]
        if at is None:
            UV = [[(per[i][j] / T, FURNACE[i][0] / T) for j in range(9)] for i in (i0, i1)]
        else:
            UV = [[(at[0] + 0.002 * j, at[1] + 0.002 * i) for j in range(9)] for i in (i0, i1)]
        AD.grid(b, mat, P, UV, smooth=False, closed=True, inside=(0, 0.6, 0))
    # Borda de cima e a boca
    mx, mz, md = MOUTH
    top = rings[-1]
    inner = ring8(mx, mz, FH + 0.01, c=0.06)
    for j in range(8):
        k = (j + 1) % 8
        flat(b, S.DARK, [top[j], top[k], inner[k], inner[j]], (0, 1, 0), at=(0.32, 0.46))
    low = ring8(mx - 0.03, mz - 0.03, FH - md, c=0.05)
    for j in range(8):
        k = (j + 1) % 8
        mid = (inner[j] + inner[k]) / 2
        flat(b, S.DARK, [inner[j], inner[k], low[k], low[j]], Vector((-mid.x, 0, -mid.z)), at=(0.3, 0.5))
    # Brasa no fundo da boca, com tições de carvão por cima
    flat(b, S.LACQUER, low[::-1], (0, 1, 0), at=(0.5, 0.5), k=0.02)
    rng = random.Random(9)
    with b.details():
        for k in range(9):
            x = -mx + 0.15 + (2 * mx - 0.3) * (k + rng.uniform(0.1, 0.9)) / 9
            c = Vector((x, FH - md + 0.04, rng.uniform(-0.06, 0.06)))
            d = Vector((math.cos(k * 1.7), 0.1, math.sin(k * 1.7))).normalized() * rng.uniform(0.07, 0.11)
            AD.chamfer_beam(b, S.DARK, c - d, c + d, 0.07, 0.06)
        # A borda da fuligem não é reta: manchas arredondadas descendo pelas faces compridas
        (ya, _, za_), (yb, _, zb_) = FURNACE[1], FURNACE[2]

        def face_z(y):   # meia largura da face comprida entre os anéis 1 e 2
            return za_ + (zb_ - za_) * (y - ya) / (yb - ya) + 0.006
        for sz in (-1, 1):
            x = -1.32
            while x < 1.1:
                w = min(rng.uniform(0.18, 0.34), (1.32 - x) / 2)
                drop = rng.uniform(0.05, 0.16)
                pts = []
                for k in range(7):
                    a = math.pi * k / 6
                    y = yb - drop * math.sin(a) + 0.002
                    pts.append((x + w * (1 - math.cos(a)), y, sz * face_z(y)))
                flat(b, S.DARK, pts, (0, -0.2, sz))
                x += 2 * w * rng.uniform(0.7, 1.0)
    # Ventaneiras de bambu (do duto até o pé do forno) e o duto de ar, de cada lado
    za, zb = DUCT
    for sz in (-1, 1):
        b.box(S.DARK, (-1.45, 0.08, min(sz * za, sz * zb)), (1.45, 0.36, max(sz * za, sz * zb)), along='x', faces='xXzZY')
        with b.details():
            for x in spaced(-1.2, 1.2, 0.27):
                AD.rope(b, S.BAMBOO, [(x, 0.27, sz * (za + 0.02)), (x, 0.3, sz * (FURNACE[1][2] - 0.02))], 0.028, n=5)
            for x in (-1.45, 1.45):  # pés do duto
                b.box(S.DARK, (x - 0.05, 0.0, min(sz * za, sz * zb) + 0.03), (x + 0.05, 0.08, max(sz * za, sz * zb) - 0.03),
                      faces='xXzZ')
    # Furos de escória nas pontas: boca escura com a brasa, canaleta e escória no chão
    for sx in (-1, 1):
        x = sx * (FURNACE[0][1] + 0.012)
        flat(b, S.DARK, [(x, 0.02, 0.2), (x, 0.02, -0.06), (x, 0.2, -0.06), (x, 0.26, 0.07), (x, 0.2, 0.2)], (sx, 0, 0))
        flat(b, S.LACQUER, [(x + sx * 0.004, 0.03, 0.15), (x + sx * 0.004, 0.03, -0.01), (x + sx * 0.004, 0.14, -0.01),
                            (x + sx * 0.004, 0.17, 0.07), (x + sx * 0.004, 0.14, 0.15)], (sx, 0, 0), at=(0.5, 0.5), k=0.02)
        x0, x1 = sorted((sx * FURNACE[0][1], sx * 2.2))
        flat(b, S.DARK, [(x0, 0.018, -0.05), (x1, 0.018, -0.12), (x1, 0.018, 0.3), (x0, 0.018, 0.2)], (0, 1, 0))
        e0, e1 = sorted((sx * FURNACE[0][1], sx * (FURNACE[0][1] + 0.35)))   # a escória ainda em brasa
        flat(b, S.LACQUER, [(e0, 0.022, 0.03), (e1, 0.022, 0.05), (e1, 0.022, 0.12), (e0, 0.022, 0.12)], (0, 1, 0),
             at=(0.5, 0.5), k=0.02)
        with b.details():
            for k in range(4):
                lump(b, rng, S.DARK, (sx * (1.75 + 0.13 * k), 0.03, 0.08 + 0.1 * math.sin(k * 2.0)), (0.06, 0.04, 0.05),
                     flat_at=(0.3, 0.5))


def bellows(b):
    """Os dois foles de pedal (tenbin-fuigo): caixa, cavalete, a tábua de balancim e as cordas."""
    for sz in (-1, 1):
        z0, z1 = sorted((sz * BZ0, sz * BZ1))
        zc = (z0 + z1) / 2
        b.box(S.DARK, (-BX, 0, z0), (BX, 0.3, z1), along='x', faces='xXzZY')
        # Cavalete no meio e a tábua grande, inclinada (um lado embaixo, o outro em cima)
        b.box(S.DARK, (-0.14, 0.3, z0 + 0.08), (0.14, 0.42, z1 - 0.08), along='z', faces='xXzZY')
        tilt = 0.12 * (1 if sz > 0 else -1)
        a, c = Vector((-BX + 0.1, 0.48 + tilt, zc)), Vector((BX - 0.1, 0.48 - tilt, zc))
        b.beam(S.WOOD, a, c, w=(z1 - z0) - 0.22, h=0.06)
        with b.details():
            # Travessas da tábua e as duas pegadas onde os sopradores pisam
            for f in (0.04, 0.3, 0.7, 0.96):
                p = a.lerp(c, f)
                b.beam(S.DARK, p + Vector((0, 0.035, -(z1 - z0) / 2 + 0.12)), p + Vector((0, 0.035, (z1 - z0) / 2 - 0.12)),
                       0.07, 0.03)
            # Borda da caixa: tábuas de cima nas quatro beiradas
            b.box(S.WOOD, (-BX - 0.02, 0.3, z0 - 0.02), (BX + 0.02, 0.34, z0 + 0.08), along='x', faces='xXzZY')
            b.box(S.WOOD, (-BX - 0.02, 0.3, z1 - 0.08), (BX + 0.02, 0.34, z1 + 0.02), along='x', faces='xXzZY')
            # Cordas penduradas da viga dos pilares, com o pau de segurar na ponta
            for x in (-1.45, -1.15, 1.15, 1.45):
                top = Vector((x, O_TOP - 0.36, sz * OZ))
                end = Vector((x, 1.75, sz * (OZ - 0.05)))
                AD.rope(b, S.THATCH, [top, end], 0.014, n=4)
                b.beam(S.WOOD, end + Vector((-0.1, 0, 0)), end + Vector((0.1, 0, 0)), 0.035, 0.035)
        # Bocal: do fole ao duto de ar
        za = sz * DUCT[1]
        b.box(S.DARK, (-0.17, 0.1, min(za, sz * BZ0)), (0.17, 0.3, max(za, sz * BZ0)), along='z', faces='xXY')


def heaps_and_tools(b):
    """Montes nas pontas do forno (carvão à esquerda, areia de ferro à direita), cesto, pás e ferramentas."""
    rng = random.Random(31)
    heap(b, S.DARK, -1.98, -0.85, 0.26, 0.42, 0.48, seed=2, flat_at=(0.31, 0.47))
    heap(b, S.GRANITE, 1.98, -0.85, 0.26, 0.42, 0.42, seed=5, uv=0.6)
    with b.details():
        # Pedaços de carvão por cima e em volta do monte
        for k in range(10):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0.15, 0.95)
            c = Vector((-1.98 + 0.27 * r * math.cos(a), 0.04 + 0.4 * (1 - r) ** 1.3, -0.85 + 0.44 * r * math.sin(a)))
            d = Vector((math.cos(a * 3), 0.2, math.sin(a * 3))).normalized() * 0.07
            AD.chamfer_beam(b, S.DARK, c - d, c + d, 0.06, 0.05)
        # Cesto de bambu com carvão, na ponta esquerda
        x, z, r, h = -1.95, 0.72, 0.22, 0.38
        AD.lathe(b, S.BAMBOO, x, z, [(r * 0.74, 0.0), (r * 0.95, h * 0.5), (r, h)], n=9, caps='y')
        AD.lathe(b, S.DARK, x, z, [(r * 0.97, h - 0.04), (r * 0.55, h + 0.05), (0.0, h + 0.08)], n=7, smooth=False)
        AD.lathe(b, S.THATCH, x, z, [(r + 0.01, h - 0.04), (r + 0.02, h - 0.01), (r + 0.004, h + 0.012)], n=9)
        # Pá de madeira de jogar a areia, fincada no monte da direita
        foot, top = Vector((1.9, 0.3, -0.7)), Vector((2.05, 1.35, -0.35))
        d = (top - foot).normalized()
        u = d.cross(Vector((0, 0, 1))).normalized()
        AD.extrude(b, S.WOOD, [(-0.11, -0.05), (0.11, -0.05), (0.11, 0.2), (0.03, 0.27), (-0.03, 0.27), (-0.11, 0.2)], foot, u, d,
                   0.025)
        AD.rope(b, S.WOOD, [foot + d * 0.25, top], 0.02, n=5, caps=True)
    # Ferramentas longas encostadas no muro do fundo (varões de ferro, rodo, pá) e cestos vazios
    with b.details():
        for sx, xs in ((-1, (-4.45, -4.3, -4.12)), (1, (3.95, 4.12, 4.3))):
            for k, x in enumerate(xs):
                foot = Vector((x + 0.05 * k, 0.0, -Z1 + 0.3))
                top = Vector((x - 0.08 * sx, 2.35 + 0.08 * k, -Z1 + 0.07))
                if k == 0:     # varão de ferro com a ponta em gancho
                    AD.rope(b, S.BRONZE, [foot, top, top + Vector((0, 0.08, 0.06))], 0.017, n=4, caps=True)
                elif k == 1:   # rodo de puxar escória: cabo e a chapa de ferro no pé
                    AD.rope(b, S.WOOD, [foot + Vector((0, 0.08, 0)), top], 0.02, n=5, caps=True)
                    b.beam(S.BRONZE, foot + Vector((-0.16, 0.08, 0)), foot + Vector((0.16, 0.08, 0)), 0.02, 0.14)
                else:          # varão comprido de cutucar o forno
                    AD.rope(b, S.BRONZE, [foot, top + Vector((0, 0.3, 0.0))], 0.015, n=4, caps=True)
    del rng


def kamidana(b):
    """Oratório do deus do ferro na parede do fundo, por dentro: prateleira, casinha, corda e papel."""
    z = -Z1 + 0.06
    y = 2.05
    b.box(S.DARK, (-0.7, y - 0.05, z), (0.7, y, z + 0.38), along='x', faces='xXyYZ')
    with b.details():
        for x in (-0.55, 0.55):  # mãos-francesas
            b.beam(S.DARK, (x, y - 0.38, z + 0.02), (x, y - 0.04, z + 0.3), 0.05, 0.05, ends=False)
        b.box(S.WOOD, (-0.2, y, z + 0.06), (0.2, y + 0.3, z + 0.3), along='y', faces='xXzZY')
        for s in (-1, 1):   # telhadinho da casinha
            b.quad(S.DARK, [(-0.27, y + 0.3, z + 0.18 + s * 0.17), (0.27, y + 0.3, z + 0.18 + s * 0.17), (0.27, y + 0.42, z + 0.18),
                            (-0.27, y + 0.42, z + 0.18)], out=(0, 1, s))
        b.box(S.PAPER, (-0.06, y + 0.05, z + 0.3), (0.06, y + 0.2, z + 0.302), faces='Z')
        AD.rope(b, S.THATCH, [(-0.66, y + 0.46, z + 0.38), (0.0, y + 0.38, z + 0.4), (0.66, y + 0.46, z + 0.38)], 0.025, n=5,
                caps=True)
        for x in (-0.33, 0.33):
            AD.shide(b, x, y + 0.4, z + 0.4, length=0.24, width=0.05, steps=3)
        for x in (-0.55, 0.55):   # vasos de sakaki
            AD.lathe(b, S.GRANITE, x, z + 0.2, [(0.04, y), (0.05, y + 0.08), (0.03, y + 0.12)], n=6, caps='y')


def shimenawa(b):
    """Corda sagrada sobre a entrada, com as franjas e as tiras de papel (o forno é um lugar de deus)."""
    z = Z1 + 0.16
    y = RAIL - 0.3      # abaixo da tábua do beiral, para quem chega ver; o pé da corda fica a ~2,1 m
    pts = [(x, y - 0.14 * (1 - (x / DOOR) ** 2), z) for x in spaced(-DOOR - 0.05, DOOR + 0.05, 0.6)]
    r = [0.05 + 0.03 * (1 - (p[0] / DOOR) ** 2) for p in pts]
    AD.rope(b, S.THATCH, pts, r, n=6, caps=True, twist=0.8)
    with b.details():
        for x in (-1.1, -0.37, 0.37, 1.1):
            yy = y - 0.14 * (1 - (x / DOOR) ** 2) - 0.06
            AD.rope(b, S.THATCH, [(x, yy, z), (x, yy - 0.12, z + 0.01)], [0.025, 0.012], n=4)
        for x in (-0.74, 0.0, 0.74):
            yy = y - 0.14 * (1 - (x / DOOR) ** 2) - 0.05
            AD.shide(b, x - 0.04, yy, z + 0.02, length=0.22, width=0.05, steps=3)


def floor(b):
    """Chão de terra batida por dentro, escuro de fuligem e de pó de carvão em volta do forno."""
    e = WT
    b.quad(S.EARTH, [(-X1 + e, 0.008, -Z1 + e), (X1 - e, 0.008, -Z1 + e), (X1 - e, 0.008, Z1 - e), (-X1 + e, 0.008, Z1 - e)],
           out=(0, 1, 0))
    rng = random.Random(3)
    n = 14
    rim = []
    for j in range(n):
        a = 2 * math.pi * j / n
        k = rng.uniform(0.9, 1.1)
        rim.append((3.1 * k * math.cos(a), 0.013, 3.2 * k * math.sin(a)))
    flat(b, S.DARK, rim, (0, 1, 0), at=(0.35, 0.42))


def kera_pile(b):
    """Blocos de ferro bruto (kera) saídos do forno, empilhados lá fora, à direita, sobre um estrado."""
    x0, z0, x1, z1, h = KERA
    rng = random.Random(12)
    # Estrado de toras
    for z in (z0 + 0.25, (z0 + z1) / 2, z1 - 0.25):
        AD.rope(b, S.WOOD, [(x0 + 0.05, 0.09, z), (x1 - 0.05, 0.09, z)], 0.09, n=6, caps=True)
    b.box(S.WOOD, (x0 + 0.1, 0.15, z0 + 0.1), (x1 - 0.1, 0.2, z1 - 0.1), along='x', faces='xXzZY')
    # Blocos: os grandes embaixo, menores por cima. O ferro bruto sai poroso e escuro, com a crosta
    # de escória avermelhada: a textura da pedra de lava, bem encolhida, dá esse aspecto
    big = [(x0 + 0.42, z0 + 0.5), (x0 + 1.25, z0 + 0.45), (x0 + 0.4, z0 + 1.35), (x0 + 1.28, z0 + 1.3), (x0 + 0.45, z1 - 0.55),
           (x0 + 1.25, z1 - 0.5)]
    for k, (x, z) in enumerate(big):
        bloom(b, rng, x, 0.2, z, 0.4, 0.3, uv=0.45 if k % 2 else 0.6)
    with b.details():
        for k, (x, z) in enumerate(((x0 + 0.85, z0 + 0.9), (x0 + 0.8, z0 + 1.85), (x0 + 1.0, z1 - 0.95))):
            bloom(b, rng, x, 0.42, z, 0.3, 0.26, uv=0.5)
        for k in range(5):   # cacos caídos em volta
            x = rng.uniform(x0 - 0.2, x1 + 0.1)
            z = z1 + rng.uniform(0.05, 0.3) if k % 2 else z0 - rng.uniform(0.05, 0.3)
            bloom(b, rng, x, 0.0, z, 0.1, 0.08, n=5, uv=0.4)


def bloom(b, rng, x, y0, z, r, h, n=7, uv=0.5):
    """Bloco de kera: massa torta e achatada (três anéis sacudidos e o topo), de pedra de lava encolhida."""
    radii = [rng.uniform(0.75, 1.15) for _ in range(n)]
    rows = [(0.86, 0.0), (1.0, 0.45), (0.7, 0.85)]
    yaw = rng.uniform(0, math.pi)
    P, UV = [], []
    for f, v in rows:
        ring_ = []
        for j in range(n):
            a = yaw + 2 * math.pi * j / n
            rr = r * f * radii[j] * rng.uniform(0.92, 1.05)
            ring_.append(Vector((x + rr * math.cos(a), y0 + h * v * rng.uniform(0.9, 1.1), z + rr * math.sin(a) * 0.85)))
        P.append(ring_)
        UV.append([(uv * j / n, uv * v * 0.5) for j in range(n + 1)])
    AD.grid(b, S.BASALT, P, UV, smooth=True, closed=True, inside=(x, y0 + h * 0.4, z))
    top = Vector((x + rng.uniform(-0.05, 0.05) * r, y0 + h, z))
    for j in range(n):
        p, q = P[-1][j], P[-1][(j + 1) % n]
        _emit(b.mb(S.BASALT), [p, q, top], [(uv * j / n, uv * 0.42), (uv * (j + 1) / n, uv * 0.42), (uv * 0.5, uv * 0.5)],
              (p + q + top) / 3 - Vector((x, y0, z)), smooth=True)
    if y0 > 0.01:
        _emit(b.mb(S.BASALT), P[0][::-1], [(0.5, 0.5)] * n, (0, -1, 0))


def charcoal_bales(b):
    """
    Fardos de carvão (sumidawara) empilhados lá fora, encostados no muro da esquerda: três de largura,
    duas fiadas e dois fardos de fundo. A colisão é a caixa que os envolve.
    """
    r, length = BALE_R, 0.8
    x_wall = -X1 - WT
    for row in range(2):
        y = r + row * 2 * r
        for k in range(3):
            x = x_wall - r - 0.03 - 2 * r * k + (0.04 if row else 0.0)
            for dz in (-length / 2 - 0.01, length / 2 + 0.01):
                bale(b, x, y, BALE_Z + dz, length, r, turn=0.6 * k + row)


def bale(b, x, y, z, length, r, turn=0.0):
    """Um fardo deitado ao longo de z: esteira de palha estufada, as pontas de carvão e as amarras."""
    half = length / 2
    zs = [-half, -half + 0.06, 0.0, half - 0.06, half]
    rr = [0.82 * r, 0.96 * r, r, 0.96 * r, 0.82 * r]
    AD.rope(b, S.THATCH, [(x, y, z + dz) for dz in zs], rr, n=8)
    for s in (-1, 1):
        rim = [Vector((x + 0.82 * r * math.cos(2 * math.pi * j / 8 + turn), y + 0.82 * r * math.sin(2 * math.pi * j / 8 + turn),
                       z + s * half)) for j in range(8)]
        flat(b, S.DARK, rim, (0, 0, s))
    with b.details():
        for dz in (-0.22, 0.22):
            AD.rope(b, S.DARK, [(x, y, z + dz - 0.012), (x, y, z + dz + 0.012)], r + 0.008, n=8)


# =================== colisão ===================
def collision(b, lip_y):
    """Os sólidos de colisão (148 triângulos): ver o cabeçalho."""
    def under(z):
        # face de baixo da laje: da ponta da aba (EZ - LIP, lip_y) até (0, CREST - SLAB)
        return lip_y + (CREST - SLAB - lip_y) * (1 - abs(z) / (EZ - LIP))
    # Paredes da frente e do fundo: caixas de pé, um pouco abaixo da laje (por dentro não sobra vão
    # entre a parede e o telhado onde ela caiba)
    wy = min(PLATE, under(Z1 + WT)) - 0.03
    b.col_box((-X1 - WT, 0.0, -Z1 - WT), (X1 + WT, wy, -Z1 + WT))
    for sx in (-1, 1):
        a0, a1 = sorted((sx * (X1 + WT), sx * DOOR))
        b.col_box((a0, 0.0, Z1 - WT), (a1, wy, Z1 + WT))
    # Paredes dos lados com a empena: cinco lados, o alto rente à laje (íngreme: não é borda)
    for sx in (-1, 1):
        ze = Z1 + WT
        col_extrude(b, [(-ze, 0.0), (ze, 0.0), (ze, under(ze) - 0.03), (0.0, under(0.0) - 0.03), (-ze, under(ze) - 0.03)],
                    'x', sx * X1 - WT, sx * X1 + WT)
    # Cercado do forno (forno, foles e os quatro pilares): um prisma de cinco lados até debaixo da laje
    px, pz = PEN
    col_extrude(b, [(-pz, 0.0), (pz, 0.0), (pz, under(pz) - 0.1), (0.0, under(0.0) - 0.1), (-pz, under(pz) - 0.1)],
                'x', -px, px)
    # Telhado oco: em cada água, a aba plana do beiral e a laje da aba até a cumeeira
    for sz in (-1, 1):
        col_extrude(b, [(sz * EZ, lip_y - FASCIA), (sz * EZ, lip_y), (sz * (EZ - LIP), lip_y)], 'x', -EX, EX)
        col_extrude(b, [(sz * (EZ - LIP), lip_y), (0.0, CREST), (0.0, CREST - SLAB)], 'x', -EX, EX)
    # Lanternim: prisma de cinco lados, do telhado grande até a cumeeira dele. As faces de cima são
    # mais íngremes que o limite da borda (normal com y < 0,8): ela não se pendura nem sobe nele
    lr = b.roofs[-1]
    ez = LZ + L_ROOF['overhang']
    col_extrude(b, [(-ez, CREST - 1.0), (ez, CREST - 1.0), (ez, lr['eave_y']), (0.0, lr['ridge_y'] + 0.1), (-ez, lr['eave_y'])],
                'x', -LX - L_ROOF['verge'], LX + L_ROOF['verge'])
    # Pilha de kera e pilha de fardos de carvão
    x0, z0, x1, z1, h = KERA
    b.col_box((x0 - 0.05, 0.0, z0 - 0.05), (x1 + 0.05, h, z1 + 0.05))
    x0, x1, h, dz = BALES
    b.col_box((x0, 0.0, BALE_Z - dz), (x1, h, BALE_Z + dz))


def build():
    b = Building(NAME)
    floor(b)
    walls(b)
    roof = b.roof((-X1, -Z1, X1, Z1), PLATE, ROOF, hip=0.0, axis='x', gable_mat=S.DARK, col=False, detail=True,
                  fascia_mat=S.DARK, corner_span=1.8, ridge=(0.42, 0.32), **TILES)
    assert abs(roof['eave_y'] - MAIN.eave) < 1e-6, 'conta do perfil do telhado diferente da do kit'
    ceiling(b)
    trusses(b)
    central_posts(b)
    lroof = lanternim(b)
    furnace(b)
    bellows(b)
    heaps_and_tools(b)
    kamidana(b)
    shimenawa(b)
    kera_pile(b)
    charcoal_bales(b)
    lip = roof['lip_y']
    collision(b, lip)

    # ---------- conferência das medidas de jogo ----------
    slope = math.degrees(math.atan((CREST - lip) / (EZ - LIP)))
    l_eave = lroof['lip_y']
    stand_z = LZ + L_ROOF['overhang'] + 0.35
    stand_y = lip + (CREST - lip) * (1 - stand_z / (EZ - LIP))
    corridor_side = X1 - WT - PEN[0]
    corridor_back = Z1 - WT - PEN[1]
    assert S.EAVE_GRAB[0] - 0.05 <= lip <= S.EAVE_GRAB[1], f'aba do beiral fora do alcance: {lip:.2f}'
    assert lip - FASCIA >= S.OPENING_MIN[1], 'beiral baixo demais para passar por baixo'
    # anda na água (< SLOPE_MAX), mas não a agarra como borda (normal com y < 0,8: mais de 36,9 graus)
    assert 37.0 <= slope <= S.SLOPE_MAX, f'água fora da faixa: {slope:.1f} graus'
    assert 2 * DOOR >= 3.0 and RAIL >= S.OPENING_MIN[1]
    assert corridor_side >= 1.2 and corridor_back >= 1.2, (corridor_side, corridor_back)
    lr = b.roofs[-1]
    l_slope = (lr['ridge_y'] + 0.1 - lr['eave_y']) / (LZ + L_ROOF['overhang'])
    assert 1 / math.hypot(1, l_slope) < 0.8, 'o alto do lanternim não pode virar borda de pendurar'
    assert lr['eave_y'] - stand_y > S.LEDGE_STEP[0] - 0.2 and lr['eave_y'] - stand_y > 1.4, 'lanternim baixo: ela pularia nele'
    lo, hi = _bounds([b], [Vector()])
    assert -10.0 <= lo.x and hi.x <= 10.0 and -8.0 <= lo.z and hi.z <= 8.0, (lo, hi)
    print(f'TATARA_FURNACE passagem: aba={lip:.2f} sob_aba={lip - FASCIA:.2f} agua={slope:.1f}graus '
          f'cumeeira={CREST:.2f} lanternim: placa={L_PLATE:.2f} aba={l_eave:.2f} topo={b.roofs[-1]["ridge_y"]:.2f} '
          f'parada_no_telhado={stand_y:.2f} corredores: lado={corridor_side:.2f} fundo={corridor_back:.2f} '
          f'caixa=({lo.x:.2f}, {lo.z:.2f}) a ({hi.x:.2f}, {hi.z:.2f}) altura={hi.y:.2f}')
    return b


def section_views(b, shots):
    """
    Cortes para ver por dentro (o `finish` só vê de fora): a câmera ortográfica fica a 200 m e o
    plano de corte (clip_start) tira tudo o que está a menos de `cut` metros do centro, do lado dela.
    """
    lo, hi = _bounds([b], [Vector()])
    off = Vector((-(lo.x + hi.x) / 2, 0, -(lo.z + hi.z) / 2))   # onde o `finish` deixou a peça
    hide = [o for o in bpy.data.objects if o.name.endswith('_col') or o.name == 'scale-figure']
    cam = bpy.context.scene.camera
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for label, shot in shots:
            shot = dict(shot)
            cut = shot.pop('cut')
            shot['center'] = to_bl(Vector(shot['center']) + off)
            shot['hide'] = hide
            res = shot.pop('res', (900, 700))
            cam.data.clip_start = 200 - cut
            preview.render_grid(os.path.join(ROOT, 'docs', 'previews', f'{NAME}-{label}.png'), [shot], cols=1, res=res)
        cam.data.clip_start = 0.1


if __name__ == '__main__':
    piece = build()
    CLOSE = [
        ('entrance', dict(az=16, el=8, center=(0.0, 2.0, Z1 + 0.5), size=8.0)),
        ('lanternim', dict(az=30, el=22, center=(0.0, 6.6, 0.0), size=7.5)),
        ('side', dict(az=80, el=8, center=(X1, 2.2, 0.0), size=10.0)),
        ('kera', dict(az=55, el=18, center=(7.7, 0.5, 0.0), size=3.8)),
        ('back', dict(az=200, el=10, center=(0.0, 2.5, -Z1), size=12.0)),
    ]
    finish(piece, name=NAME, budget=BUDGET, closeups=CLOSE)
    section_views(piece, [
        ('inside', dict(az=25, el=32, center=(0.0, 0.8, 0.8), size=10.0, cut=2.0)),
        ('furnace', dict(az=15, el=22, center=(0.0, 0.7, 0.9), size=5.0, cut=1.2)),
        ('bellows', dict(az=70, el=18, center=(1.0, 1.2, 1.6), size=5.5, cut=1.0)),
        ('roof-inside', dict(az=10, el=6, center=(0.0, 3.0, -0.5), size=11.0, cut=1.0)),
    ])
