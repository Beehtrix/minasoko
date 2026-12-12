"""
Santuário do espírito da água (suijin) da Aldeia da Nascente, na margem da lagoa de montanha: duas
peças no mesmo .glb, cada uma com a origem no centro da própria base e a fachada para +z.

  water-shrine   o conjunto inteiro num aterro baixo de pedras (5 x 7 m; o fundo, -z, é o lado da
                 água). De +z para -z: torii pequeno de laca vermelha (vão de 1,6 m, 2,3 m livres)
                 com a corda sagrada e as tiras de papel; lajes de pisar; pontezinha de tábuas em
                 arco (1,2 x 2 m, sem guarda-corpo, só o meio-fio) sobre o reguinho de pedras; o
                 pátio, com duas lanterninhas de pedra; e a capela (hokora grande, 1,4 m de corpo,
                 2,7 m até a cumeeira) sobre a base de pedras empilhadas: varandinha com gradil,
                 portinhas de treliça com ferragens, escadinha, alpendre em dois pilaretes com
                 consolos e vigas curvas, telhado de casca de cipreste de duas águas curvo, com a
                 água da frente mais comprida (nagare), fiadas em degrau, caibros, tábuas de empena,
                 tábuas cruzadas (chigi), roletes (katsuogi) e capa de cobre na cumeeira, corda
                 sagrada, o sino com a corda vermelha e branca e a pedra de oferendas (tigelas, o
                 pepino na bandeja, a garrafinha de saquê). Em volta, pedras musgosas e a estaca de
                 bambu com o pano votivo.
  offering-box   caixa de oferendas (saisen-bako) de madeira, 1,0 x 0,5 x 0,6 m, sobre dois pés,
                 com a grade de ripas em cima, cantoneiras de bronze e o brasão das três gotas.

Jogo: a Nagi passa por baixo do torii (os dois pilares seguram), anda nas lajes, atravessa a
pontezinha andando (rampa, patamar, rampa: 18 graus) e chega ao pátio em frente à capela. A capela,
a base e a pedra de oferendas são um bloco só de 2,0 m (ver NO_LOW_STEP) com duas cunhas em cima
(ver NO_HANG): ela não entra, não sobe e não se pendura. As lanternas, a pedra grande da estaca e a
caixa de oferendas seguram; as pedras baixas da borda e do reguinho não (ela passa por cima).
O chão do jogo é plano em y = 0: o aterro é só a borda de pedras e o chão batido, rente ao chão.

Rodar:  blender -b -P tools/blender/build-water-shrine.py   (ou: npm run assets:build -- water-shrine)
Gera:   assets-src/water-shrine.blend, frontend/public/assets/models/water-shrine.glb,
        docs/previews/water-shrine.png (+ closes e -far)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Euler, Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

# NO_LOW_STEP: nenhuma colisão tem degrau baixo (laje, base, soco) com outra parede logo atrás: o
# controle tenta subir, não cabe e a Nagi afunda no chão enquanto desliza. Por isso a capela é um
# bloco só do chão para cima, do tamanho da base mais a pedra de oferendas.
# NO_HANG: a Nagi se pendura em qualquer topo plano que fique de 1,3 a 2,1 m acima dos pés dela
# durante o pulo. Por isso o que passa de 1,3 m termina em duas cunhas de mais de 37° (o controle só
# agarra topo com normal quase vertical), com um calço comprido sobre a aresta de cima (`ridge_block`).
BUDGET = {'water-shrine': 8000, 'offering-box': 3000}
MOSS = S.BRONZE   # o kit não tem musgo: a pátina verde-parda do bronze faz as manchas
T = S.TILE_M

# ---------- planta (z): torii, lajes, ponte, pátio, capela ----------
HALF_X, FRONT_Z, BACK_Z = 2.5, 3.5, -3.5
TORII_Z = 3.25
BRIDGE_Z, BRIDGE_HALF, BRIDGE_W = 1.0, 1.0, 0.6     # centro, meio comprimento, meia largura
BRIDGE_LOW, BRIDGE_RISE = 0.03, 0.22                # topo das tábuas nas pontas e flecha do arco
BROOK_HALF = 0.24                                   # meia largura do leito do reguinho

# ---------- torii ----------
POST_X = 0.90                  # eixo do pilar no chão (vão livre de 1,6 m entre as colisões)
LEAN = 0.02                    # quanto o pilar entra por metro de altura
R_FOOT, R_TOP = 0.085, 0.072
T_BASE_H, T_RING_H = 0.12, 0.16
NUKI_Y, NUKI_H, NUKI_HALF, NUKI_X = 2.30, 0.11, 0.04, 1.22   # face de baixo da nuki = altura livre
SHIMAKI_Y, SHIMAKI_H, SHIMAKI_HALF = 2.64, 0.09, 0.07
KASAGI_H, KASAGI_HALF = 0.10, 0.09
CAP_HALF, CAP_EDGE, CAP_PEAK = 0.11, 0.02, 0.05
TIP, END_LOW, SORI, METAL = 1.50, 1.42, 0.10, 0.12
T_STATIONS = [0.4 + (TIP - 0.4) * k / 6 for k in range(7)]
POST_TOP = SHIMAKI_Y + 0.04
TORII_COL_TOP = 2.96           # aresta das cunhas de colisão das travessas

# ---------- capela ----------
BASE = (-1.0, -3.42, 1.0, -1.33)     # base de pedras (x0, z0, x1, z1)
BASE_H = 0.45
OFFER_Z, OFFER_H, OFFER_X = -1.08, 0.16, 0.38   # pedra de oferendas, encostada na frente da base
FLOOR_Y = 0.75                       # varandinha e piso da capela
BODY = (-0.7, -3.2, 0.7, -1.8)       # corpo (x0, z0, x1, z1)
DECK = (-0.9, -3.32, 0.9, -1.68)     # varandinha
PLATE_Y = 1.9                        # topo das paredes
PORCH_Z = -1.47                      # eixo dos pilaretes do alpendre (em cima da base)
RIDGE_Z, RIDGE_TOP = -2.5, 2.6       # cumeeira: sobre o meio do corpo
ROOF_X, ROOF_TH, ROOF_C = 1.0, 0.09, 0.4   # meia largura, espessura e curvatura do telhado
ROOF_A = (RIDGE_TOP - (PLATE_Y + ROOF_TH) + ROOF_C * 0.7 ** 2) / 0.7
FRONT_D = [0.0, 0.2, 0.45, 0.7, 0.95, 1.23]   # estações da água da frente (distância da cumeeira)
BACK_D = [0.0, 0.3, 0.6, 0.92]                # e da de trás
DOOR_X, DOOR_Y0, DOOR_Y1 = 0.36, FLOOR_Y + 0.11, PLATE_Y - 0.26
COL_EAVE, COL_RIDGE, COL_RIDGE_Z = 2.0, 3.0, -2.27   # colisão da capela: topo do bloco e aresta das cunhas
LANTERN = (1.55, -0.55)              # lanterninhas: (x, z), uma de cada lado do pátio (longe da parede: sem vão para ela ficar presa)
STAKE = (-1.78, 2.36)                # estaca do pano votivo
BOULDER = (-2.05, 2.08)              # pedra grande ao pé da estaca


# =================== auxiliares de forma ===================
def ngon(c, rx, rz=None, n=8, turn=0.5):
    """Anel horizontal de `n` cantos em volta de c = (x, y, z); com turn = 0,5 uma face olha para +z."""
    x, y, z = c
    rz = rx if rz is None else rz
    step = 2 * math.pi / n
    return [(x + rx * math.sin((i + turn) * step), y, z + rz * math.cos((i + turn) * step)) for i in range(n)]


def rect_ring(y, x0, x1, z0, z1):
    """Anel retangular horizontal na altura y."""
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]


def chamfer_ring(y, x0, x1, z0, z1, c):
    """Anel retangular de cantos chanfrados (`c`), oito pontos."""
    return [(x0 + c, y, z0), (x1 - c, y, z0), (x1, y, z0 + c), (x1, y, z1 - c),
            (x1 - c, y, z1), (x0 + c, y, z1), (x0, y, z1 - c), (x0, y, z0 + c)]


def _mean(pts):
    c = Vector()
    for p in pts:
        c += Vector(p)
    return c / len(pts)


def loft(b, mat, rings, caps=''):
    """Liga anéis com o mesmo número de pontos por faces planas voltadas para fora. `caps`: 'y' e 'Y'."""
    cents = [_mean(r) for r in rings]
    for k in range(len(rings) - 1):
        lo, hi = rings[k], rings[k + 1]
        mid = (cents[k] + cents[k + 1]) / 2
        n = len(lo)
        for i in range(n):
            j = (i + 1) % n
            pts = [lo[i], lo[j], hi[j], hi[i]]
            b.quad(mat, pts, out=_mean(pts) - mid)
    if 'Y' in caps:
        b.quad(mat, rings[-1], out=cents[-1] - cents[-2])
    if 'y' in caps:
        b.quad(mat, rings[0], out=cents[0] - cents[1])


def stone_block(b, mat, lo, hi, bev, top=True, jit=0.0, plain=False):
    """
    Bloco de pedra lavrada com as arestas chanfradas (`bev`): o chanfro das juntas faz as fiadas
    aparecerem. `jit` entorta o topo; `plain` é a pedra de fiada, mais simples (quatro cantos).
    """
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    c, i = bev * 0.8, bev * 0.6
    if plain:   # só o chanfro de cima (a junta de baixo é o chanfro da pedra que está embaixo)
        rings = [rect_ring(y0, x0, x1, z0, z1), rect_ring(y1 - bev, x0, x1, z0, z1),
                 rect_ring(y1 + jit, x0 + i * 1.6, x1 - i * 1.6, z0 + i * 1.6, z1 - i * 1.6)]
    else:
        rings = [chamfer_ring(y0, x0 + i, x1 - i, z0 + i, z1 - i, c), chamfer_ring(y0 + bev, x0, x1, z0, z1, c + bev * 0.4),
                 chamfer_ring(y1 - bev, x0, x1, z0, z1, c + bev * 0.4), chamfer_ring(y1 + jit, x0 + i, x1 - i, z0 + i, z1 - i, c)]
    loft(b, mat, rings, caps='Y' if top else '')


def surf(b, mat, P, closed=True, inside=None, smooth=True):
    """
    Superfície lisa em grade (AD.grid) com a textura em metros: P[i][j], i de baixo para cima (ou
    ao longo), j em volta. Vira as faces para fora: do centro de cada anel, ou de `inside`.
    """
    P = [[Vector(p) for p in row] for row in P]
    rows, cols = len(P), len(P[0])
    cents = [_mean(row) for row in P]
    dist = [0.0]
    for i in range(1, rows):
        dist.append(dist[-1] + sum((P[i][j] - P[i - 1][j]).length for j in range(cols)) / cols)
    span = cols if closed else cols - 1
    per = max(sum((row[(j + 1) % cols] - row[j]).length for j in range(span)) for row in P)
    UV = [[(per * j / span / T, dist[i] / T) for j in range(span + 1)] for i in range(rows)]
    first = AD.grid(b, mat, P, UV, smooth=smooth, closed=closed)
    mb = b.mb(mat)
    i = max(0, (rows - 2) // 2)
    f = mb.faces[first + i * span]
    a, c, d = (mb.verts[f[0]], mb.verts[f[1]], mb.verts[f[3]])
    ref = Vector(inside) if inside is not None else (cents[i] + cents[i + 1]) / 2
    if (c - a).cross(d - a).dot(_mean([mb.verts[q] for q in f]) - ref) < 0:
        for q in range(first, len(mb.faces)):
            mb.faces[q] = tuple(reversed(mb.faces[q]))
            mb.uvs[q] = list(reversed(mb.uvs[q]))


def blob(b, mat, c, r, n=8, rings=5, rot=(0, 0, 0), lat=(-90, 90)):
    """Elipsoide liso de centro c e raios r = (rx, ry, rz), girado por `rot` (graus); `lat`: faixa de latitudes."""
    c, M = Vector(c), Euler([math.radians(a) for a in rot]).to_matrix()
    P = []
    for i in range(rings + 1):
        a = math.radians(lat[0] + (lat[1] - lat[0]) * i / rings)
        ca = max(math.cos(a), 1e-3)
        P.append([c + M @ Vector((r[0] * ca * math.sin((j + 0.5) * 2 * math.pi / n), r[1] * math.sin(a),
                                  r[2] * ca * math.cos((j + 0.5) * 2 * math.pi / n))) for j in range(n)])
    surf(b, mat, P, inside=c)


def noise(seed, k):
    """Número de -1 a 1, fixo para cada (seed, k): as pedras saem desiguais, mas sempre as mesmas."""
    v = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453
    return 2 * (v - math.floor(v)) - 1


def rock(b, x, z, rx, rz, h, seed, mat=S.STONE, n=5, moss=False):
    """Pedra bruta assentada no chão: prisma torto de `n` lados, bojudo no meio, topo inclinado."""
    turn = 0.5 + 0.5 * noise(seed, 1)
    cx, cz = x + 0.1 * rx * noise(seed, 2), z + 0.1 * rz * noise(seed, 3)
    tx, tz = 0.12 * noise(seed, 4), 0.12 * noise(seed, 5)
    lo = ngon((x, 0.0, z), rx * 0.9, rz * 0.9, n=n, turn=turn)
    mid = [(p[0] * 1.0, h * (0.5 + 0.12 * noise(seed, 10 + i)), p[2])
           for i, p in enumerate(ngon((x, 0.0, z), rx * (1.0 + 0.06 * noise(seed, 6)), rz, n=n, turn=turn + 0.06))]
    hi = [(p[0], h + tx * (p[0] - cx) + tz * (p[2] - cz), p[2]) for p in ngon((cx, 0.0, cz), rx * 0.6, rz * 0.6, n=n, turn=turn + 0.12)]
    loft(b, mat, [lo, mid, hi], caps='Y')
    if moss:   # almofada de musgo que transborda do topo
        blob(b, MOSS, (cx + 0.2 * rx * noise(seed, 7), h * 0.72, cz + 0.2 * rz * noise(seed, 8)), (rx * 0.74, h * 0.42, rz * 0.74),
             n=5, rings=2, lat=(0, 90))


def slab(b, x, z, rx, rz, seed, top=0.05, n=6):
    """Laje de pisar (tobi-ishi): pedra chata de contorno irregular, rente ao chão."""
    turn = 0.5 * noise(seed, 1)
    lo = [(p[0] + 0.05 * noise(seed, 20 + i), 0.0, p[2] + 0.05 * noise(seed, 30 + i)) for i, p in
          enumerate(ngon((x, 0.0, z), rx, rz, n=n, turn=turn))]
    hi = [(x + (p[0] - x) * 0.9, top, z + (p[2] - z) * 0.9) for p in lo]
    loft(b, S.GRANITE, [lo, hi], caps='Y')


def ridge_block(b, half_x, y, z):
    """
    Calço de colisão sobre uma aresta de cunhas (ao longo de x) na altura y (ver NO_HANG): comprido,
    para ocupar o lugar onde ela ficaria de pé (0,5 m para dentro de cada ponta), e com 0,22 m de
    largura, para o topo dele não virar borda (o controle procura o topo 0,25 m para dentro).
    """
    b.col_box((-half_x, y + 0.07, z - 0.11), (half_x, y + 0.15, z + 0.11))


def cup(b, x, y, z, r=0.032, h=0.03, mat=S.PLASTER, n=6):
    """Copinho ou tigela de oferenda."""
    AD.lathe(b, mat, x, z, [(r * 0.55, y), (r * 0.6, y + h * 0.2), (r, y + h)], n=n, caps='Y', sharp=(1,))


def twisted_rope(b, center, k=12, r=0.012, turns=5.0, thick=(0.013, 0.02), n=4):
    """Corda de palha (shimenawa) de dois fios torcidos em volta da curva `center(t)`, t de -1 a 1, mais grossa no meio."""
    for ph in (0.0, math.pi):
        pts, rad = [], []
        for i in range(k + 1):
            t = -1 + 2 * i / k
            a = ph + t * turns * math.pi
            pts.append(center(t) + Vector((0, math.cos(a), math.sin(a))) * r)
            rad.append(thick[0] + (thick[1] - thick[0]) * (1 - t * t))
        AD.rope(b, S.THATCH, pts, rad, n=n, twist=1.5)


def suzu(b, x, z, top, low):
    """Sino (suzu) de bronze pendurado, com a corda trançada vermelha e branca descendo dele."""
    b.box(S.DARK, (x - 0.006, top - 0.05, z - 0.006), (x + 0.006, top, z + 0.006), faces='xXzZ')
    yc = top - 0.05 - 0.05
    blob(b, S.BRONZE, (x, yc, z), (0.055, 0.052, 0.055), n=7, rings=4)
    AD.lathe(b, S.BRONZE, x, z, [(0.0, yc + 0.045), (0.015, yc + 0.058), (0.0, yc + 0.07)], n=5)
    b.quad(S.DARK, [(x - 0.04, yc - 0.016, z + 0.054), (x + 0.04, yc - 0.016, z + 0.054),
                    (x + 0.04, yc - 0.005, z + 0.054), (x - 0.04, yc - 0.005, z + 0.054)], out=(0, 0, 1))
    y0 = yc - 0.055
    for k, mat in enumerate((S.LACQUER, S.PAPER)):
        pts = []
        for i in range(13):
            t = i / 12
            a = k * math.pi + t * 8 * math.pi
            pts.append((x + 0.009 * math.cos(a), y0 - (y0 - low) * t, z + 0.009 * math.sin(a)))
        AD.rope(b, mat, pts, 0.011, n=3, twist=3.0)
    AD.lathe(b, S.LACQUER, x, z, [(0.015, low), (0.028, low - 0.06), (0.0, low - 0.085)], n=5)   # borla


# =================== aterro: chão batido, borda de pedras, reguinho, lajes ===================
def brook_z(x):
    """z do meio do reguinho em x (ele serpenteia um pouco)."""
    return BRIDGE_Z + 0.1 * math.sin(x * 1.15 + 0.4)


def embankment(b):
    # Chão batido do aterro, rente ao chão, dos dois lados do reguinho
    b.quad(S.EARTH, [(-2.15, 0.02, -3.3), (2.15, 0.02, -3.3), (2.3, 0.02, -1.2), (2.25, 0.02, 0.7), (-2.25, 0.02, 0.7),
                     (-2.3, 0.02, -1.2)], out=(0, 1, 0))
    b.quad(S.EARTH, [(-2.25, 0.02, 1.3), (2.25, 0.02, 1.3), (2.3, 0.02, 2.6), (2.1, 0.02, 3.4), (-2.1, 0.02, 3.4),
                     (-2.3, 0.02, 2.6)], out=(0, 1, 0))
    # Leito do reguinho: uma faixa de pedra lisa que serpenteia, com seixos
    xs = [-2.45 + 4.9 * k / 10 for k in range(11)]
    for xa, xc in zip(xs, xs[1:]):
        b.quad(S.GRANITE, [(xa, 0.03, brook_z(xa) - BROOK_HALF - 0.12), (xc, 0.03, brook_z(xc) - BROOK_HALF - 0.12),
                           (xc, 0.03, brook_z(xc) + BROOK_HALF + 0.12), (xa, 0.03, brook_z(xa) + BROOK_HALF + 0.12)], out=(0, 1, 0))
    with b.details():
        for k, x in enumerate((-1.9, -1.2, 0.95, 1.5, 2.1)):
            rock(b, x, brook_z(x) + 0.12 * noise(k, 40), 0.07 + 0.02 * noise(k, 41), 0.06, 0.05 + 0.015 * noise(k, 42),
                 seed=60 + k, mat=S.GRANITE, n=4)

    seed = 0
    # Margens do reguinho: uma fila de pedras de cada lado (baixas debaixo da ponte)
    n_bank = 10
    for side in (1, -1):
        for k in range(n_bank):
            seed += 1
            x = -2.3 + 4.6 * k / (n_bank - 1) + 0.05 * noise(seed, 50)
            under = abs(x) < BRIDGE_W + 0.2
            h = 0.1 + 0.015 * noise(seed, 51) if under else 0.15 + 0.05 * noise(seed, 51)
            rock(b, x, brook_z(x) + side * (BROOK_HALF + 0.12 + 0.03 * noise(seed, 52)), 0.19 + 0.03 * noise(seed, 53),
                 0.13 + 0.02 * noise(seed, 54), h, seed=seed, moss=(seed % 6 == 2 and not under))
    # Borda do aterro: pedras assentadas nos lados e no fundo (maiores do lado da água), e na frente
    for side in (1, -1):
        zs = [-3.05 + 6.2 * k / 12 for k in range(13)]
        for k, z in enumerate(zs):
            seed += 1
            if abs(z - BRIDGE_Z) < 0.4:
                continue   # o reguinho atravessa a borda
            big = 1.0 + 0.25 * max(0.0, -z / 3.0)
            rock(b, side * (2.3 + 0.05 * noise(seed, 55)), z + 0.05 * noise(seed, 56), (0.2 + 0.03 * noise(seed, 57)) * big,
                 (0.27 + 0.03 * noise(seed, 58)) * big, (0.19 + 0.06 * noise(seed, 59)) * big, seed=seed, n=6 if k % 2 else 5, moss=(seed % 5 == 1))
    for k in range(9):
        seed += 1
        x = -2.0 + 4.0 * k / 8
        rock(b, x + 0.04 * noise(seed, 55), -3.3 + 0.04 * noise(seed, 56), 0.27 + 0.03 * noise(seed, 57), 0.2 + 0.03 * noise(seed, 58),
             0.25 + 0.07 * noise(seed, 59), seed=seed, n=6 if k % 2 else 5, moss=(seed % 4 == 0))
    for x, z, r, h in ((1.5, 3.36, 0.2, 0.16), (2.0, 3.25, 0.24, 0.22), (-1.45, 3.38, 0.19, 0.14), (-2.0, 3.2, 0.22, 0.2)):
        seed += 1
        rock(b, x, z, r, r * 0.8, h, seed=seed, moss=(x > 1.8))

    # Lajes de pisar: do torii à ponte e da ponte à capela
    for k, (x, z, rx, rz) in enumerate(((0.0, 3.22, 0.5, 0.26), (-0.06, 2.72, 0.42, 0.25), (0.08, 2.28, 0.46, 0.2),
                                        (0.04, -0.32, 0.46, 0.24), (-0.05, -0.8, 0.5, 0.22))):
        slab(b, x, z, rx, rz, seed=80 + k)
    with b.details():   # pedrinhas entre as lajes
        for k, (x, z) in enumerate(((0.55, 2.55), (-0.6, 2.95), (0.62, -0.55))):
            rock(b, x, z, 0.07, 0.055, 0.045, seed=90 + k, mat=S.GRANITE, n=4)


# =================== torii ===================
def torii_axis(y):
    return POST_X - LEAN * y


def torii_radius(y):
    return R_FOOT + (R_TOP - R_FOOT) * y / POST_TOP


def torii_beams(b, z0):
    """Shimaki, kasagi e capa num perfil só, dobrado nas estações para as pontas subirem (como em build-torii.py)."""
    total = SHIMAKI_H + KASAGI_H
    prof = [(SHIMAKI_HALF, 0.0), (SHIMAKI_HALF, SHIMAKI_H), (KASAGI_HALF, SHIMAKI_H), (KASAGI_HALF, total),
            (CAP_HALF, total + CAP_EDGE), (0.0, total + CAP_PEAK)]
    dist = [0.0]
    for (za, ha), (zb, hb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(zb - za, hb - ha))
    mats = [S.LACQUER, S.LACQUER, S.LACQUER, S.DARK, S.DARK]

    def pt(x, k, sz):
        z, h = prof[k]
        t = max(0.0, abs(x) - T_STATIONS[0]) / (TIP - T_STATIONS[0])
        if abs(x) > TIP - 1e-6:   # ponta cortada em viés: avança conforme sobe
            x = math.copysign(END_LOW + (TIP - END_LOW) * h / total, x)
        return (x, SHIMAKI_Y + SORI * t * t + h, z0 + sz * z)

    def uv(p, k, grain):
        return (dist[k] / T, p[0] / T) if grain else (p[0] / T, dist[k] / T)

    xs = [-x for x in reversed(T_STATIONS)] + T_STATIONS
    xs = sorted(set(xs) | {TIP - METAL, -(TIP - METAL)})
    for xa, xb in zip(xs, xs[1:]):
        metal = min(abs(xa), abs(xb)) >= TIP - METAL - 1e-6
        for sz in (1, -1):
            for k, mat in enumerate(mats):
                mat = S.BRONZE if metal else mat
                pts = [pt(xa, k, sz), pt(xb, k, sz), pt(xb, k + 1, sz), pt(xa, k + 1, sz)]
                grain = mat == S.DARK
                out = [(0, 0, sz), (0, -1, 0), (0, 0, sz), (0, -1, sz), (0, 1, 0)][k]
                b.quad(mat, pts, [uv(pts[0], k, grain), uv(pts[1], k, grain), uv(pts[2], k + 1, grain), uv(pts[3], k + 1, grain)],
                       out=out)
        b.quad(S.BRONZE if metal else S.LACQUER, [pt(xa, 0, 1), pt(xb, 0, 1), pt(xb, 0, -1), pt(xa, 0, -1)], out=(0, -1, 0))
    for sx in (1, -1):   # topos das pontas, de bronze
        x = sx * TIP
        b.quad(S.BRONZE, [pt(x, 0, 1), pt(x, 1, 1), pt(x, 1, -1), pt(x, 0, -1)], out=(sx, 0, 0))
        b.quad(S.BRONZE, [pt(x, 2, 1), pt(x, 3, 1), pt(x, 3, -1), pt(x, 2, -1)], out=(sx, 0, 0))
        b.quad(S.BRONZE, [pt(x, 3, 1), pt(x, 4, 1), pt(x, 5, 1), pt(x, 4, -1), pt(x, 3, -1)], out=(sx, 0, 0))


def torii(b):
    z0 = TORII_Z
    rc = 1.06
    for s in (1, -1):
        x0 = s * torii_axis(0)
        lean = (-s * LEAN, 0.0)
        y0, y1 = T_BASE_H, T_BASE_H + T_RING_H
        AD.stone_base(b, x0, z0, 0.0, y0, 0.19, 0.14, n=8)
        AD.lathe(b, S.LACQUER, x0, z0, [(torii_radius(y1) * rc, y1), (torii_radius(POST_TOP) * rc, POST_TOP)], n=8, base=lean)
        with b.details():
            # anel escuro no pé (nemaki), friso de bronze sobre ele e o anel de bronze no alto (daiwa)
            AD.lathe(b, S.DARK, x0, z0, [(torii_radius(y0) * rc + 0.02, y0), (torii_radius(y0) * rc + 0.024, y0 + 0.03),
                                          (torii_radius(y1) * rc + 0.018, y1 - 0.03), (torii_radius(y1) * rc + 0.01, y1)],
                     n=8, caps='Y', base=lean, sharp=(1, 2))
            AD.lathe(b, S.BRONZE, x0, z0, [(torii_radius(y1) * rc + 0.012, y1 - 0.005), (torii_radius(y1) * rc + 0.015, y1 + 0.03)],
                     n=8, caps='Y', base=lean)
            ya = SHIMAKI_Y - 0.13
            AD.lathe(b, S.BRONZE, x0, z0, [(torii_radius(ya) * rc + 0.004, ya), (torii_radius(ya) * rc + 0.02, ya + 0.02),
                                            (torii_radius(ya) * rc + 0.02, ya + 0.07), (torii_radius(ya) * rc + 0.004, ya + 0.09)],
                     n=8, base=lean, sharp=(1, 2))
        # Colisão: uma caixa por pilar, do chão à nuki (o vão livre entre as duas é de 1,58 m)
        b.col_box((s * POST_X - 0.11, 0, z0 - 0.11), (s * POST_X + 0.11, NUKI_Y, z0 + 0.11))

    # Nuki: travessa reta que atravessa os pilares, com as cunhas e as pontas encapadas de bronze
    nuki_top = NUKI_Y + NUKI_H
    b.box(S.LACQUER, (-NUKI_X, NUKI_Y, z0 - NUKI_HALF), (NUKI_X, nuki_top, z0 + NUKI_HALF), along='x')
    face_in = torii_axis(nuki_top) - torii_radius(nuki_top)
    face_out = torii_axis(nuki_top) + torii_radius(nuki_top)
    with b.details():
        for s in (1, -1):
            for xa, xc in ((face_in + 0.01, face_in - 0.09), (face_out - 0.01, face_out + 0.09)):
                xa, xc = s * xa, s * xc
                h0, h1 = 0.045, 0.015
                b.quad(S.DARK, [(xa, nuki_top + h0, z0 - NUKI_HALF), (xa, nuki_top + h0, z0 + NUKI_HALF),
                                (xc, nuki_top + h1, z0 + NUKI_HALF), (xc, nuki_top + h1, z0 - NUKI_HALF)], out=(0, 1, 0))
                for sz in (1, -1):
                    zf = z0 + sz * NUKI_HALF
                    b.quad(S.DARK, [(xa, nuki_top, zf), (xc, nuki_top, zf), (xc, nuki_top + h1, zf), (xa, nuki_top + h0, zf)], out=(0, 0, sz))
            xa, xc = sorted((s * (NUKI_X - 0.06), s * (NUKI_X + 0.006)))
            b.box(S.BRONZE, (xa, NUKI_Y - 0.006, z0 - NUKI_HALF - 0.006), (xc, nuki_top + 0.006, z0 + NUKI_HALF + 0.006), along='x')
    # Montante central (gakuzuka) entre a nuki e a shimaki
    b.box(S.LACQUER, (-0.05, nuki_top, z0 - 0.035), (0.05, SHIMAKI_Y, z0 + 0.035), faces='xXzZ')
    torii_beams(b, z0)

    with b.details():
        # Corda sagrada sob a nuki, de um pilar ao outro, com borlas de palha e tiras de papel
        x_end = torii_axis(NUKI_Y) - torii_radius(NUKI_Y) - 0.02
        zr = z0 + NUKI_HALF + 0.045

        def center(t):
            return Vector((t * x_end, NUKI_Y - 0.035 - 0.07 * (1 - t * t), zr))
        twisted_rope(b, center, k=12, r=0.016, turns=6.0, thick=(0.018, 0.03))
        for t in (-0.5, 0.0, 0.5):
            c = center(t)
            AD.lathe(b, S.THATCH, c.x, c.z, [(0.014, c.y - 0.025), (0.028, c.y - 0.09), (0.032, c.y - 0.17), (0.0, c.y - 0.18)], n=4)
        for t in (-0.75, -0.25, 0.25, 0.75):
            c = center(t)
            AD.shide(b, c.x - 0.022, c.y - 0.02, c.z + 0.014, length=0.2, width=0.044)

    # Colisão das travessas: duas cunhas de costas uma para a outra, da face de baixo da nuki até
    # acima da capa (íngremes: não há topo plano para agarrar), e o calço sobre a aresta
    for d in ('+z', '-z'):
        b.col_ramp((0, TORII_COL_TOP, z0), d, 2 * TIP, 0.14, bottom_y=NUKI_Y)
    ridge_block(b, TIP - 0.4, TORII_COL_TOP, z0)


# =================== pontezinha ===================
def deck_y(z):
    """Altura do topo das tábuas da ponte em z (arco em parábola)."""
    u = (z - BRIDGE_Z) / BRIDGE_HALF
    return BRIDGE_LOW + BRIDGE_RISE * (1 - u * u)


def bridge(b):
    z0, z1 = BRIDGE_Z - BRIDGE_HALF, BRIDGE_Z + BRIDGE_HALF
    th = 0.045
    # Soleiras de pedra nas duas pontas
    for za, zc in ((z1 - 0.06, z1 + 0.22), (z0 - 0.22, z0 + 0.06)):
        stone_block(b, S.GRANITE, (-BRIDGE_W - 0.1, 0, za), (BRIDGE_W + 0.1, 0.045, zc), 0.015, plain=True)
    # Duas longarinas em arco por baixo das tábuas
    zs = [z0 + 2 * BRIDGE_HALF * k / 6 for k in range(7)]
    for x in (-0.4, 0.4):
        for za, zc in zip(zs, zs[1:]):
            ta, tc = max(0.0, deck_y(za) - th), max(0.0, deck_y(zc) - th)
            ba, bc = max(0.0, ta - 0.1), max(0.0, tc - 0.1)
            for s in (1, -1):
                xs = x + s * 0.04
                b.quad(S.DARK, [(xs, ba, za), (xs, bc, zc), (xs, tc, zc), (xs, ta, za)], out=(s, 0, 0))
            b.quad(S.DARK, [(x - 0.04, ba, za), (x + 0.04, ba, za), (x + 0.04, bc, zc), (x - 0.04, bc, zc)], out=(0, -1, 0))
    # Tábuas atravessadas, uma a uma, acompanhando o arco (com a folga entre elas)
    n = 10
    for k in range(n):
        za = z0 + 2 * BRIDGE_HALF * k / n + 0.006
        zc = z0 + 2 * BRIDGE_HALF * (k + 1) / n - 0.006
        w = BRIDGE_W - 0.012 * (k % 2) + 0.01 * noise(k, 70)
        ya, yc = deck_y(za), deck_y(zc)
        hi = [(-w, ya, za), (w, ya, za), (w, yc, zc), (-w, yc, zc)]
        lo = [(p[0], max(0.0, p[1] - th), p[2]) for p in hi]
        loft(b, S.WOOD, [lo, hi], caps='Y')
    # Meio-fio baixo (6 cm) nas beiradas, com as pontas encapadas de bronze: não é guarda-corpo
    zk = [z0 + 0.04 + (2 * BRIDGE_HALF - 0.08) * k / 6 for k in range(7)]
    for x in (-BRIDGE_W + 0.07, BRIDGE_W - 0.07):
        for i, (za, zc) in enumerate(zip(zk, zk[1:])):
            b.beam(S.DARK, (x, deck_y(za) + 0.028, za), (x, deck_y(zc) + 0.028, zc), 0.07, 0.06, ends=i in (0, 5), bottom=False)
        with b.details():
            for za, zc in ((zk[0], zk[0] + 0.06), (zk[-1] - 0.06, zk[-1])):
                b.box(S.BRONZE, (x - 0.04, deck_y(za) - 0.005, za - 0.004), (x + 0.04, deck_y(za) + 0.066, zc + 0.004), along='z')
    with b.details():   # cabeças dos cravos de ferro nas tábuas, sobre as longarinas
        for k in range(n):
            z = z0 + 2 * BRIDGE_HALF * (k + 0.5) / n
            for x in (-0.4, 0.4):
                y = deck_y(z) + 0.004
                b.quad(S.DARK, [(x - 0.013, y, z - 0.013), (x + 0.013, y, z - 0.013), (x + 0.013, y, z + 0.013), (x - 0.013, y, z + 0.013)],
                       out=(0, 1, 0))

    # Colisão: rampa, patamar e rampa (18 graus), da largura das tábuas; ela atravessa andando
    top = BRIDGE_LOW + BRIDGE_RISE - 0.01
    flat = 0.35
    b.col_box((-BRIDGE_W - 0.02, 0, BRIDGE_Z - flat), (BRIDGE_W + 0.02, top, BRIDGE_Z + flat))
    for sz, d in ((1, '+z'), (-1, '-z')):
        b.col_ramp((0, top, BRIDGE_Z + sz * flat), d, 2 * BRIDGE_W + 0.04, BRIDGE_HALF - flat + 0.1, bottom_y=0.0)


# =================== lanterninha de pedra ===================
def lantern(b, x, z, seed):
    """Lanterna de pedra baixa (1,0 m): pé, fuste curto, mesa, caixa do fogo com janelas, chapéu e joia."""
    n = 6
    AD.lathe(b, S.GRANITE, x, z, [(0.2, 0.0), (0.21, 0.06), (0.085, 0.14)], n=n, sharp=(1,))
    AD.lathe(b, S.GRANITE, x, z, [(0.08, 0.14), (0.07, 0.3), (0.08, 0.44)], n=n)
    AD.lathe(b, S.GRANITE, x, z, [(0.085, 0.44), (0.17, 0.5), (0.17, 0.54), (0.125, 0.55)], n=n, sharp=(1, 2))
    AD.lathe(b, S.GRANITE, x, z, [(0.12, 0.55), (0.12, 0.74)], n=n)
    AD.lathe(b, S.GRANITE, x, z, [(0.13, 0.74), (0.26, 0.765), (0.265, 0.8), (0.1, 0.9), (0.055, 0.915)], n=n, sharp=(1, 2), caps='y')
    AD.lathe(b, S.GRANITE, x, z, [(0.04, 0.915), (0.062, 0.96), (0.0, 1.02)], n=n)
    with b.details():
        # janelas da caixa do fogo: quatro escuras e duas com o papel, nas faces do hexágono
        ap = 0.12 * math.cos(math.pi / n)
        for k in range(n):
            a = (k + 1.0) * 2 * math.pi / n
            out = Vector((math.sin(a), 0, math.cos(a)))
            side = Vector((math.cos(a), 0, -math.sin(a)))
            c = Vector((x, 0, z)) + out * (ap + 0.004)
            w = 0.036
            b.quad(S.PAPER if k % 3 == 0 else S.DARK,
                   [c - side * w + Vector((0, 0.59, 0)), c + side * w + Vector((0, 0.59, 0)), c + side * w + Vector((0, 0.71, 0)),
                    c - side * w + Vector((0, 0.71, 0))], out=out)
        # musgo no chapéu e no pé
        blob(b, MOSS, (x + 0.07 * noise(seed, 1), 0.83, z + 0.08 * noise(seed, 2)), (0.13, 0.035, 0.11), n=5, rings=2, lat=(0, 90))
        blob(b, MOSS, (x - 0.13 * noise(seed, 3), 0.03, z + 0.14), (0.1, 0.05, 0.08), n=5, rings=2, lat=(0, 90))
    # Colisão: uma caixa do chão ao chapéu (1,0 m: baixa demais para pendurar; pulando ela sobe em cima)
    b.col_box((x - 0.2, 0, z - 0.2), (x + 0.2, 0.99, z + 0.2))


# =================== estaca com o pano votivo ===================
def votive_stake(b):
    bx, bz = BOULDER
    rock(b, bx, bz, 0.36, 0.3, 0.44, seed=120, n=7, moss=True)
    rock(b, bx + 0.42, bz - 0.2, 0.15, 0.13, 0.16, seed=121)
    x, z = STAKE
    top = 2.35
    lean = (0.02, -0.015)

    def at(y, dx=0.0):
        return Vector((x + lean[0] * y + dx, y, z + lean[1] * y))

    AD.lathe(b, S.BAMBOO, x, z, [(0.024, 0.0), (0.019, top)], n=6, base=lean)
    with b.details():
        for y in (0.5, 1.05, 1.6, 2.1):   # nós do bambu
            AD.lathe(b, S.BAMBOO, x, z, [(0.022, y - 0.012), (0.027, y), (0.022, y + 0.012)], n=6, base=lean)
        AD.lathe(b, S.BAMBOO, x, z, [(0.019, top), (0.0, top + 0.03)], n=6, base=lean)
        # corda de palha que amarra a estaca à pedra
        AD.rope(b, S.THATCH, [at(0.32) + Vector((0.03 * math.cos(a), 0.01 * math.sin(2 * a), 0.03 * math.sin(a)))
                              for a in [2 * math.pi * k / 6 for k in range(7)]], 0.008, n=3)
    # Vareta de cima e o pano comprido (nobori), preso na estaca por alças, ondulando um pouco
    arm_y, w, y_low = top - 0.1, 0.34, 0.95
    b.beam(S.BAMBOO, at(arm_y, -0.03), at(arm_y, w + 0.05), 0.018, 0.018)
    rows = 6
    P = []
    for i in range(rows + 1):
        t = i / rows
        y = arm_y - 0.015 - (arm_y - 0.015 - y_low) * t
        row = []
        for j in range(3):
            u = j / 2
            wave = 0.05 * t * math.sin(3.2 * t + 1.6 * u) + 0.03 * u * t
            row.append(at(y, 0.03 + (w - 0.02 * t) * u) + Vector((0, 0.012 * t * math.sin(5 * u), wave)))
        P.append(row)
    for i in range(rows):
        band = S.PAPER if i in (1, 4) else S.CLOTH   # duas faixas brancas no pano índigo (sem letreiro)
        for j in range(2):
            pts = [P[i + 1][j], P[i + 1][j + 1], P[i][j + 1], P[i][j]]
            for sgn in (1, -1):
                b.quad(band, pts, out=(0, 0, sgn))
    with b.details():
        for i in (0, 2, 4):   # alças de pano em volta da estaca
            p = P[i][0]
            b.box(S.CLOTH, (p.x - 0.055, p.y - 0.05, p.z - 0.024), (p.x + 0.005, p.y - 0.01, p.z + 0.024), along='x', faces='xzZyY')
    # Colisão: uma caixa para a pedra grande, que cobre o pé da estaca (o pano fica acima da cabeça dela)
    b.col_box((bx - 0.36, 0, bz - 0.3), (x + 0.1, 0.42, z + 0.1))


# =================== capela ===================
def roof_y(d):
    """Altura da face de cima do telhado a `d` metros (em planta) da cumeeira: curva que abre para o beiral."""
    return RIDGE_TOP - ROOF_A * d + ROOF_C * d * d


def rp(x, s, d, drop=0.0):
    """Ponto do telhado: lado `s` (+1 frente, -1 fundo), a `d` da cumeeira, `drop` abaixo da face de cima."""
    return Vector((x, roof_y(d) - drop, RIDGE_Z + s * d))


def chapel_base(b):
    x0, z0, x1, z1 = BASE
    # Soco lavrado, duas fiadas de pedras empilhadas (juntas desencontradas) e a laje de cima
    stone_block(b, S.GRANITE, (x0, 0, z0), (x1, 0.1, z1), 0.025, top=False)
    courses = (((0.1, 0.27), (x0 + 0.03, -0.32, 0.36, x1 - 0.03), (z0 + 0.03, -2.45, z1 - 0.03)),
               ((0.27, 0.4), (x0 + 0.04, -0.5, 0.04, 0.55, x1 - 0.04), (z0 + 0.04, -2.85, -2.0, z1 - 0.04)))
    for (ya, yc), xs, zs in courses:
        for i, (xa, xc) in enumerate(zip(xs, xs[1:])):
            for k, (za, zc) in enumerate(zip(zs, zs[1:])):
                if 0 < i < len(xs) - 2 and 0 < k < len(zs) - 2:
                    continue   # pedra de dentro: ninguém vê
                j = noise(i * 7 + k, ya * 10)
                stone_block(b, S.STONE, (xa, ya, za), (xc, yc, zc), 0.022, jit=0.006 * j, plain=True, top=False)
    stone_block(b, S.GRANITE, (x0 + 0.02, 0.4, z0 + 0.02), (x1 - 0.02, BASE_H, z1 - 0.02), 0.018)
    # Musgo nas juntas e no pé da base, e a pedra de oferendas na frente
    for (x, y, z), r in (((-0.98, 0.1, -2.2), 0.13), ((-1.0, 0.0, -1.5), 0.16), ((1.02, 0.0, -2.6), 0.15)):
        blob(b, MOSS, (x, y, z), (r, r * 0.45, r * 0.8), n=5, rings=2, lat=(0, 90))
    stone_block(b, S.GRANITE, (-OFFER_X, 0, z1 - 0.01), (OFFER_X, OFFER_H, OFFER_Z), 0.02)


def offerings(b):
    """Oferendas na pedra: a bandeja com o pepino (para o kappa), tigelas de arroz e de água, a garrafinha de saquê e os copinhos."""
    y, z = OFFER_H, (BASE[3] + OFFER_Z) / 2
    # bandejinha de madeira com pé (sanbō) e o pepino em cima
    b.box(S.WOOD, (-0.085, y, z - 0.05), (0.085, y + 0.045, z + 0.05), faces='xXzZ')
    b.box(S.WOOD, (-0.13, y + 0.045, z - 0.075), (0.13, y + 0.065, z + 0.075), along='x')
    pts = [(-0.1 + 0.2 * k / 5, y + 0.065 + 0.02, z + 0.01 + 0.02 * math.sin(math.pi * k / 5)) for k in range(6)]
    AD.rope(b, S.BAMBOO, pts, [0.012, 0.02, 0.021, 0.021, 0.019, 0.011], n=6, caps=True)
    # à esquerda: tigela com o montinho de arroz e tigela de água
    cup(b, -0.25, y, z + 0.02, r=0.05, h=0.04, n=7)
    blob(b, S.PLASTER, (-0.25, y + 0.035, z + 0.02), (0.04, 0.035, 0.04), n=6, rings=2, lat=(0, 90))
    cup(b, -0.33, y, z - 0.05, r=0.032, h=0.028)
    # à direita: garrafinha de saquê (tokkuri) e dois copinhos
    AD.lathe(b, S.PLASTER, 0.24, z, [(0.028, y), (0.042, y + 0.04), (0.04, y + 0.075), (0.016, y + 0.105), (0.013, y + 0.125),
                                     (0.02, y + 0.14)], n=7, caps='Y')
    AD.lathe(b, S.LACQUER, 0.24, z, [(0.0135, y + 0.106), (0.0175, y + 0.112), (0.0135, y + 0.118)], n=7)   # o cordão do gargalo
    cup(b, 0.32, y, z + 0.055, r=0.026, h=0.024)
    cup(b, 0.31, y, z - 0.06, r=0.026, h=0.024)


def doors(b, z1):
    """Portinhas de treliça: fundo escuro, batente, duas folhas com almofada embaixo e treliça em cima, ferragens."""
    zd = z1 + 0.003
    b.quad(S.DARK, [(-DOOR_X, DOOR_Y0, zd), (DOOR_X, DOOR_Y0, zd), (DOOR_X, DOOR_Y1, zd), (-DOOR_X, DOOR_Y1, zd)], out=(0, 0, 1))
    for s in (1, -1):
        xa, xc = sorted((s * DOOR_X, s * (DOOR_X + 0.04)))
        b.box(S.DARK, (xa, DOOR_Y0 - 0.03, z1), (xc, DOOR_Y1 + 0.04, z1 + 0.04), faces='xXyYZ')
    b.box(S.DARK, (-DOOR_X - 0.07, DOOR_Y1, z1), (DOOR_X + 0.07, DOOR_Y1 + 0.05, z1 + 0.05), along='x', faces='xXyYZ')
    b.box(S.DARK, (-DOOR_X - 0.04, DOOR_Y0 - 0.04, z1), (DOOR_X + 0.04, DOOR_Y0, z1 + 0.05), along='x', faces='xXYZ')
    mid_y = DOOR_Y0 + (DOOR_Y1 - DOOR_Y0) * 0.34
    with b.details():
        for s in (1, -1):
            xa, xc = sorted((s * 0.004, s * (DOOR_X - 0.012)))
            zf = z1 + 0.008
            for ya, yc in ((DOOR_Y0, DOOR_Y0 + 0.04), (mid_y - 0.02, mid_y + 0.02), (DOOR_Y1 - 0.04, DOOR_Y1)):
                b.box(S.WOOD, (xa, ya, zf), (xc, yc, zf + 0.024), along='x', faces='yYZ')
            for xs_ in (xa, xc - 0.035):
                b.box(S.WOOD, (xs_, DOOR_Y0, zf), (xs_ + 0.035, DOOR_Y1, zf + 0.026), faces='xXZ')
            b.quad(S.WOOD, [(xa, DOOR_Y0 + 0.04, zf + 0.01), (xc, DOOR_Y0 + 0.04, zf + 0.01), (xc, mid_y - 0.02, zf + 0.01),
                            (xa, mid_y - 0.02, zf + 0.01)], out=(0, 0, 1))
            for k in range(1, 5):   # treliça: quatro montantes e cinco travessas finas
                xk = xa + 0.035 + (xc - xa - 0.07) * k / 5
                b.box(S.WOOD, (xk - 0.007, mid_y + 0.02, zf + 0.004), (xk + 0.007, DOOR_Y1 - 0.04, zf + 0.018), faces='xXZ')
            for k in range(1, 6):
                yk = mid_y + 0.02 + (DOOR_Y1 - 0.04 - mid_y - 0.02) * k / 6
                b.box(S.WOOD, (xa + 0.035, yk - 0.007, zf + 0.004), (xc - 0.035, yk + 0.007, zf + 0.018), along='x', faces='yYZ')
            # Ferragens: dobradiças compridas de ferro, cantoneiras de bronze e a argola do puxador
            xo = s * (DOOR_X - 0.012)
            for yh in (DOOR_Y0 + 0.1, mid_y + 0.1, DOOR_Y1 - 0.1):
                b.box(S.DARK, (min(xo, xo - s * 0.12), yh - 0.014, zf + 0.026), (max(xo, xo - s * 0.12), yh + 0.014, zf + 0.033),
                      along='x', faces='yYZ')
            for yh in (DOOR_Y0 + 0.022, DOOR_Y1 - 0.022):
                b.box(S.BRONZE, (min(s * 0.006, s * 0.07), yh - 0.022, zf + 0.026), (max(s * 0.006, s * 0.07), yh + 0.022, zf + 0.032),
                      along='x', faces='xXyYZ')
            AD.extrude(b, S.BRONZE, [(0.024 * math.cos(2 * math.pi * k / 6), 0.024 * math.sin(2 * math.pi * k / 6)) for k in range(6)],
                       (s * 0.045, mid_y, zf + 0.032), (1, 0, 0), (0, 1, 0), 0.01)
            ring = [Vector((s * 0.045 + 0.022 * math.sin(2 * math.pi * k / 6), mid_y - 0.03 - 0.022 * math.cos(2 * math.pi * k / 6), zf + 0.044))
                    for k in range(7)]
            AD.rope(b, S.BRONZE, ring, 0.005, n=3)


def koran(b):
    """Gradil baixo (kōran) da varandinha: pilaretes com a ponteira de bronze, corrimão e travessa, nos lados, no fundo e nos cantos da frente."""
    x0, z0, x1, z1 = DECK
    xa, xc, za, zc = x0 + 0.035, x1 - 0.035, z0 + 0.035, z1 - 0.035
    posts = [(xa, za), (xc, za), (xa, zc), (xc, zc), (xa, (za + zc) / 2), (xc, (za + zc) / 2), (0.0, za), (-0.47, zc), (0.47, zc)]
    for x, z in posts:
        b.box(S.LACQUER, (x - 0.022, FLOOR_Y, z - 0.022), (x + 0.022, FLOOR_Y + 0.25, z + 0.022), faces='xXzZ')
        AD.lathe(b, S.BRONZE, x, z, [(0.03, FLOOR_Y + 0.25), (0.032, FLOOR_Y + 0.27), (0.0, FLOOR_Y + 0.33)], n=4, turn=0.0, sharp=(1,))
    runs = [((xa, za), (xa, zc)), ((xc, za), (xc, zc)), ((xa, za), (xc, za)), ((xa, zc), (-0.47, zc)), ((0.47, zc), (xc, zc))]
    for (ax, az), (cx, cz) in runs:
        for y, sec in ((FLOOR_Y + 0.21, 0.03), (FLOOR_Y + 0.1, 0.022)):
            b.beam(S.LACQUER, (ax, y, az), (cx, y, cz), sec, sec, ends=False)


def chigi(b, s, w=0.07, ext=0.36, depth=0.04):
    """Tábuas cruzadas (chigi) na empena do lado `s`: as tábuas da empena continuam acima da cumeeira e se cruzam, com a ponta a prumo."""
    x = s * (ROOF_X + 0.006)
    for sgn in (1, -1):
        p1 = rp(x, sgn, 0.0)
        d = (p1 - rp(x, sgn, 0.3)).normalized()
        p0 = p1 - d * 0.2
        tip = p1 + d * ext
        n = Vector((0, -d.z, d.y))
        if n.y < 0:
            n = -n
        lo0, hi0 = p0 - n * (w * 0.5), p0 + n * (w * 0.5)
        lo1 = tip - n * (w * 0.5)
        hi1 = hi0 + d * ((lo1.z - hi0.z) / d.z)   # corte a prumo: a ponta de cima no mesmo z da de baixo
        AD.extrude(b, S.DARK, [(p.z, p.y) for p in (lo0, lo1, hi1, hi0)], (x, 0, 0), (0, 0, 1), (0, 1, 0), depth)
        AD.extrude(b, S.BRONZE, [(p.z, p.y) for p in (lo1 - d * 0.045, lo1, hi1, hi1 - d * 0.045)], (x, 0, 0), (0, 0, 1), (0, 1, 0),
                   depth + 0.008)


def chapel_roof(b):
    """Telhado de casca de cipreste de duas águas curvo, com a água da frente mais comprida (nagare)."""
    for s, ds in ((1, FRONT_D), (-1, BACK_D)):
        arc = [0.0]
        for da, dc in zip(ds, ds[1:]):
            arc.append(arc[-1] + math.hypot(dc - da, roof_y(dc) - roof_y(da)))
        UV = [[(-ROOF_X / T, a / T), (ROOF_X / T, a / T)] for a in arc]
        AD.grid(b, S.SHINGLE, [[rp(-ROOF_X, s, d), rp(ROOF_X, s, d)] for d in ds], UV, inside=(0, 0, RIDGE_Z))
        AD.grid(b, S.DARK, [[rp(-ROOF_X, s, d, ROOF_TH), rp(ROOF_X, s, d, ROOF_TH)] for d in ds], UV, inside=(0, 9, RIDGE_Z))
        # borda do beiral, em duas camadas (a de baixo um pouco recuada)
        e = ds[-1]
        b.quad(S.SHINGLE, [rp(-ROOF_X, s, e), rp(ROOF_X, s, e), rp(ROOF_X, s, e, ROOF_TH * 0.55), rp(-ROOF_X, s, e, ROOF_TH * 0.55)],
               out=(0, 0, s))
        e2 = e - 0.025
        b.quad(S.SHINGLE, [rp(-ROOF_X, s, e2, ROOF_TH * 0.5), rp(ROOF_X, s, e2, ROOF_TH * 0.5), rp(ROOF_X, s, e2, ROOF_TH + 0.03),
                           rp(-ROOF_X, s, e2, ROOF_TH + 0.03)], out=(0, 0, s))
        b.quad(S.SHINGLE, [rp(-ROOF_X, s, e2, ROOF_TH + 0.03), rp(ROOF_X, s, e2, ROOF_TH + 0.03), rp(ROOF_X, s, e2 - 0.07, ROOF_TH + 0.03),
                           rp(-ROOF_X, s, e2 - 0.07, ROOF_TH + 0.03)], out=(0, -1, 0))
        # tábua de empena (hafu) acompanhando a curva, dos dois lados
        for sx in (1, -1):
            for da, dc in zip(ds, ds[1:]):
                pa, pc = rp(0, s, da), rp(0, s, dc)
                for xf, out in ((sx * (ROOF_X + 0.026), sx), (sx * (ROOF_X - 0.014), -sx)):   # face de fora e de dentro
                    b.quad(S.DARK, [(xf, pa.y + 0.012, pa.z), (xf, pc.y + 0.012, pc.z), (xf, pc.y - 0.15, pc.z), (xf, pa.y - 0.15, pa.z)],
                           out=(out, 0, 0))
                xa, xc = sx * (ROOF_X - 0.014), sx * (ROOF_X + 0.026)
                b.quad(S.DARK, [(xa, pa.y - 0.15, pa.z), (xc, pa.y - 0.15, pa.z), (xc, pc.y - 0.15, pc.z), (xa, pc.y - 0.15, pc.z)], out=(0, -1, 0))
                b.quad(S.DARK, [(xa, pa.y + 0.012, pa.z), (xc, pa.y + 0.012, pa.z), (xc, pc.y + 0.012, pc.z), (xa, pc.y + 0.012, pc.z)], out=(0, 1, 0))
        with b.details():
            # fiadas da casca em degrau
            for d in [x for x in ([0.24, 0.46, 0.68, 0.88, 1.06] if s > 0 else [0.24, 0.46, 0.68]) if x < e - 0.1]:
                pa, pc = rp(-ROOF_X, s, d), rp(ROOF_X, s, d)
                along = (rp(0, s, d - 0.02) - rp(0, s, d)).normalized()
                nrm = along.cross(Vector((1, 0, 0)))
                if nrm.y < 0:
                    nrm = -nrm
                up = nrm * 0.018
                b.quad(S.SHINGLE, [pa, pc, pc + up, pa + up], out=-along)
                b.quad(S.SHINGLE, [pa + up, pc + up, rp(ROOF_X, s, d - 0.07) + up * 0.15, rp(-ROOF_X, s, d - 0.07) + up * 0.15], out=nrm)
            # caibros debaixo do beiral, da parede até a borda (em dois trechos, acompanhando a curva)
            cuts = [0.7, 0.96, e - 0.03] if s > 0 else [0.7, e - 0.03]
            for k in range(7):
                x = -ROOF_X + 0.1 + k * (2 * ROOF_X - 0.2) / 6
                for da, dc in zip(cuts, cuts[1:]):
                    b.beam(S.DARK, rp(x, s, da, ROOF_TH + 0.02), rp(x, s, dc, ROOF_TH + 0.02), 0.035, 0.04, ends=dc == cuts[-1], bottom=True)

    # Empenas: tábuas até o telhado, montante, trave e o enfeite de bronze (gegyo) sob a cumeeira
    xg = BODY[2]
    zs = [-0.7, -0.35, 0.0, 0.2, 0.45, 0.7]
    for sx in (1, -1):
        for da, dc in zip(zs, zs[1:]):
            b.quad(S.WOOD, [(sx * xg, PLATE_Y, RIDGE_Z + da), (sx * xg, PLATE_Y, RIDGE_Z + dc), (sx * xg, roof_y(abs(dc)) - ROOF_TH, RIDGE_Z + dc),
                            (sx * xg, roof_y(abs(da)) - ROOF_TH, RIDGE_Z + da)], out=(sx, 0, 0))
        with b.details():
            xo = sx * (xg + 0.012)
            b.box(S.DARK, (xo - 0.014, PLATE_Y, RIDGE_Z - 0.035), (xo + 0.014, roof_y(0) - ROOF_TH - 0.02, RIDGE_Z + 0.035), faces='xXzZ')
            b.box(S.DARK, (xo - 0.014, PLATE_Y + 0.22, RIDGE_Z - 0.4), (xo + 0.014, PLATE_Y + 0.27, RIDGE_Z + 0.4), along='z', faces='xXyY')
            w, d = 0.11, 0.11
            prof = [(-w, 0.0), (-w * 0.7, -d * 0.35), (-w * 0.35, -d * 0.47), (0.0, -d), (w * 0.35, -d * 0.47), (w * 0.7, -d * 0.35), (w, 0.0)]
            AD.extrude(b, S.BRONZE, prof, (sx * (ROOF_X + 0.034), roof_y(0) - 0.13, RIDGE_Z), (0, 0, 1), (0, 1, 0), 0.02)

    # Cumeeira: viga escura com a capa de cobre, três roletes (katsuogi) e as tábuas cruzadas
    b.box(S.DARK, (-ROOF_X - 0.05, RIDGE_TOP - 0.05, RIDGE_Z - 0.06), (ROOF_X + 0.05, RIDGE_TOP + 0.07, RIDGE_Z + 0.06), along='x',
          faces='xXzZ')
    b.box(S.BRONZE, (-ROOF_X - 0.07, RIDGE_TOP + 0.07, RIDGE_Z - 0.08), (ROOF_X + 0.07, RIDGE_TOP + 0.1, RIDGE_Z + 0.08), along='x')
    for x in (-0.56, 0.0, 0.56):
        a, c = Vector((x, RIDGE_TOP + 0.137, RIDGE_Z - 0.17)), Vector((x, RIDGE_TOP + 0.137, RIDGE_Z + 0.17))
        AD.rope(b, S.DARK, [a, c], 0.04, n=6, caps=True)
        with b.details():
            for e_, sg in ((a, 1), (c, -1)):
                AD.rope(b, S.BRONZE, [e_ - Vector((0, 0, sg * 0.004)), e_ + Vector((0, 0, sg * 0.035))], 0.043, n=6, caps=True)
    for s in (1, -1):
        chigi(b, s)


def chapel(b):
    x0, z0, x1, z1 = BODY
    chapel_base(b)
    # Soleiras e saia de tábuas sob o piso, varandinha, corpo de tábuas e cunhais redondos
    b.box(S.DARK, (x0 - 0.04, BASE_H, z0 - 0.04), (x1 + 0.04, BASE_H + 0.09, z1 + 0.04), along='x', faces='xXzZ')
    b.box(S.WOOD, (x0, BASE_H + 0.09, z0), (x1, FLOOR_Y - 0.07, z1), faces='xXzZ')
    b.box(S.DARK, (DECK[0], FLOOR_Y - 0.07, DECK[1]), (DECK[2], FLOOR_Y, DECK[3]), along='x', faces='xXzZYy')
    b.box(S.WOOD, (x0, FLOOR_Y, z0), (x1, PLATE_Y, z1), faces='xXzZ')
    for x in (x0, x1):
        for z in (z0, z1):
            b.post(x, z, FLOOR_Y, PLATE_Y, size=0.1, col=False, shape='round')
        b.panel((x, z0 + 0.4), (x, z1 - 0.4), FLOOR_Y + 0.42, PLATE_Y - 0.3, 'lattice', offset=0.014)
    # Faixas (nageshi) no pé e no alto das paredes e a viga de cima, com as pontas passando dos cunhais
    for ya, yc, out in ((FLOOR_Y, FLOOR_Y + 0.07, 0.016), (PLATE_Y - 0.26, PLATE_Y - 0.2, 0.016), (PLATE_Y - 0.09, PLATE_Y, 0.03)):
        b.box(S.DARK, (x0 - out, ya, z0 - out), (x1 + out, yc, z1 + out), along='x', faces='xXzZyY')
    # Escadinha de dois degraus com as pernas laterais, da varandinha à base
    zs = DECK[3]
    b.box(S.WOOD, (-0.36, BASE_H, zs), (0.36, FLOOR_Y - 0.1, zs + 0.12), along='x', faces='xXYZ')
    b.box(S.WOOD, (-0.36, BASE_H, zs + 0.12), (0.36, FLOOR_Y - 0.2, zs + 0.24), along='x', faces='xXYZ')
    for s in (1, -1):
        AD.extrude(b, S.DARK, [(0.0, 0.0), (0.26, 0.0), (0.26, 0.13), (0.13, 0.13), (0.13, 0.23), (0.0, 0.23)],
                   (s * 0.38, BASE_H, zs), (0, 0, 1), (0, 1, 0), 0.035)
    doors(b, z1)

    # Alpendre: pilaretes redondos sobre a base, consolos, a viga da frente e as vigas curvas (ebi-kōryō)
    beam_top = roof_y(abs(PORCH_Z - RIDGE_Z)) - ROOF_TH - 0.004
    beam_low = beam_top - 0.08
    post_top = beam_low - 0.14
    for x in (x0, x1):
        sx = 1 if x > 0 else -1
        b.post(x, PORCH_Z, BASE_H, post_top, size=0.085, col=False, shape='round')
        with b.details():
            AD.lathe(b, S.BRONZE, x, PORCH_Z, [(0.058, BASE_H), (0.056, BASE_H + 0.06), (0.047, BASE_H + 0.075)], n=8, caps='Y')
            AD.bracket_set(b, x, PORCH_Z, post_top, (0, 0, 1), steps=1, mat=S.DARK, scale=0.4, arms=False)
            xa, xc = sorted((x + sx * 0.2, x + sx * 0.235))
            b.box(S.BRONZE, (xa, beam_low - 0.006, PORCH_Z - 0.036), (xc, beam_top + 0.006, PORCH_Z + 0.036), along='x')
        pts = []
        for k in range(6):
            t = k / 5
            pts.append((x, PLATE_Y - 0.16 + (post_top + 0.03 - PLATE_Y + 0.16) * t + 0.07 * math.sin(math.pi * t) * (1 - 0.5 * t),
                        z1 + (PORCH_Z - z1) * t))
        AD.rope(b, S.DARK, pts, [0.036, 0.034, 0.03, 0.028, 0.028, 0.03], n=4)
    b.box(S.DARK, (x0 - 0.23, beam_low, PORCH_Z - 0.03), (x1 + 0.23, beam_top, PORCH_Z + 0.03), along='x', faces='xXyzZ')

    chapel_roof(b)
    with b.details():
        koran(b)
        offerings(b)
        # mata-juntas no fundo e moldura das janelas de treliça dos lados
        for xk in (-0.42, -0.14, 0.14, 0.42):
            b.box(S.DARK, (xk - 0.018, FLOOR_Y + 0.07, z0 - 0.014), (xk + 0.018, PLATE_Y - 0.26, z0), faces='xXz')
        for x in (x0, x1):
            xo = x + (0.022 if x > 0 else -0.022)
            ya, yc, za, zc = FLOOR_Y + 0.42, PLATE_Y - 0.3, z0 + 0.4, z1 - 0.4
            for p, q in (((ya, za), (ya, zc)), ((yc, za), (yc, zc)), ((ya, za), (yc, za)), ((ya, zc), (yc, zc))):
                b.beam(S.DARK, (xo, p[0], p[1]), (xo, q[0], q[1]), 0.035, 0.035)
        # cravos de bronze nas pontas da viga de cima (ferragens)
        for x in (x0 - 0.03, x1 + 0.03):
            for z in (z0 - 0.03, z1 + 0.03):
                b.box(S.BRONZE, (x - 0.028, PLATE_Y - 0.1, z - 0.028), (x + 0.028, PLATE_Y - 0.075, z + 0.028), faces='xXzZy')
        # corda sagrada entre os pilaretes, com três tiras de papel, e o sino com a corda
        cy, rz = post_top - 0.07, PORCH_Z + 0.075

        def rope_c(t):
            return Vector((t * (x1 - 0.05), cy - 0.08 * (1 - t * t), rz))
        twisted_rope(b, rope_c, k=9, r=0.013, turns=4.0, thick=(0.014, 0.024))
        for t in (-0.6, 0.0, 0.6):
            c = rope_c(t)
            AD.shide(b, c.x - 0.02, c.y - 0.016, c.z + 0.014, length=0.2, width=0.04)
        bell_z = PORCH_Z - 0.1
        suzu(b, 0.0, bell_z, roof_y(abs(bell_z - RIDGE_Z)) - ROOF_TH, FLOOR_Y + 0.25)

    # Colisão: um bloco do chão para cima, da base mais a pedra de oferendas (NO_LOW_STEP), até 2,0 m
    # (no alto do pulo, 1,4 m, o controle ainda sobe um degrau de 0,4 m: um topo a menos de 1,8 m ela
    # alcança); em cima, duas cunhas de 40 graus cobrindo o bloco todo, com a aresta no meio dele, e o
    # calço sobre a aresta (NO_HANG). A colisão passa um pouco do telhado, onde ninguém chega.
    bx0, bz0, bx1, _ = BASE
    back = bz0 - 0.03
    b.col_box((bx0, 0, back), (bx1, COL_EAVE, OFFER_Z))
    b.col_ramp((0, COL_RIDGE, COL_RIDGE_Z), '+z', bx1 - bx0, OFFER_Z - COL_RIDGE_Z, bottom_y=COL_EAVE)
    b.col_ramp((0, COL_RIDGE, COL_RIDGE_Z), '-z', bx1 - bx0, COL_RIDGE_Z - back, bottom_y=COL_EAVE)
    ridge_block(b, bx1 - 0.38, COL_RIDGE, COL_RIDGE_Z)


def build_shrine():
    b = Building('water-shrine')
    embankment(b)
    torii(b)
    bridge(b)
    chapel(b)
    for s in (1, -1):
        lantern(b, s * LANTERN[0], LANTERN[1], seed=130 + s)
    votive_stake(b)
    return b


# =================== caixa de oferendas ===================
BOX_X, BOX_Z, BOX_H, BOX_FOOT = 0.5, 0.25, 0.6, 0.1


def build_offering_box():
    b = Building('offering-box')
    rim = 0.09                       # altura do aro de cima
    y0, y1 = BOX_FOOT, BOX_H - rim   # corpo de tábuas
    # Dois pés (geta) atravessados, de pontas chanfradas
    for s in (1, -1):
        AD.extrude(b, S.DARK, [(-BOX_Z - 0.03, 0.0), (BOX_Z + 0.03, 0.0), (BOX_Z + 0.03, 0.055), (BOX_Z - 0.01, BOX_FOOT),
                               (-BOX_Z + 0.01, BOX_FOOT), (-BOX_Z - 0.03, 0.055)], (s * 0.34, 0, 0), (0, 0, 1), (0, 1, 0), 0.11)
    # Corpo, um pouco mais estreito que o aro, com a faixa de baixo, os montantes dos cantos e o do meio
    bx, bz = BOX_X - 0.035, BOX_Z - 0.035
    b.box(S.WOOD, (-bx, y0, -bz), (bx, y1, bz), along='x', faces='xXzZy')
    b.box(S.DARK, (-bx - 0.015, y0, -bz - 0.015), (bx + 0.015, y0 + 0.06, bz + 0.015), along='x', faces='xXzZY')
    for sx in (1, -1):
        for sz in (1, -1):
            xa, xc = sorted((sx * (bx + 0.012), sx * (bx - 0.05)))
            za, zc = sorted((sz * (bz + 0.012), sz * (bz - 0.05)))
            b.box(S.DARK, (xa, y0 + 0.06, za), (xc, y1, zc), faces='xXzZ')
    for sz in (1, -1):
        za, zc = sorted((sz * bz, sz * (bz + 0.012)))
        b.box(S.DARK, (-0.03, y0 + 0.06, za), (0.03, y1, zc), faces='xXzZ')
    # Aro de cima: quatro peças grossas em volta da boca
    w = 0.075
    b.box(S.DARK, (-BOX_X, y1, BOX_Z - w), (BOX_X, BOX_H, BOX_Z), along='x')
    b.box(S.DARK, (-BOX_X, y1, -BOX_Z), (BOX_X, BOX_H, -BOX_Z + w), along='x')
    for s in (1, -1):
        xa, xc = sorted((s * BOX_X, s * (BOX_X - w)))
        b.box(S.DARK, (xa, y1, -BOX_Z + w), (xc, BOX_H, BOX_Z - w), along='z', faces='xXyY')
    # Boca: duas tábuas em funil para a fenda do meio e a grade de ripas (de quina para cima) por cima
    mx, mz = BOX_X - w, BOX_Z - w
    for s in (1, -1):
        b.quad(S.DARK, [(-mx, BOX_H - 0.035, s * mz), (mx, BOX_H - 0.035, s * mz), (mx, BOX_H - 0.17, s * 0.025), (-mx, BOX_H - 0.17, s * 0.025)],
               out=(0, 1, -s))
    b.quad(S.DARK, [(-mx, BOX_H - 0.17, -0.025), (mx, BOX_H - 0.17, -0.025), (mx, BOX_H - 0.17, 0.025), (-mx, BOX_H - 0.17, 0.025)],
           out=(0, 1, 0))
    n = 11
    for k in range(n):
        x = -mx + 2 * mx * (k + 0.5) / n
        yt, yb = BOX_H - 0.004, BOX_H - 0.04
        for s in (1, -1):
            b.quad(S.WOOD, [(x, yt, -mz), (x, yt, mz), (x + s * 0.022, yb, mz), (x + s * 0.022, yb, -mz)], out=(s, 0.6, 0))
    with b.details():
        # Cantoneiras de bronze no aro e na faixa de baixo, cravos nos montantes
        for sx in (1, -1):
            for sz in (1, -1):
                xa, xc = sorted((sx * (BOX_X + 0.005), sx * (BOX_X - 0.1)))
                za, zc = sorted((sz * (BOX_Z + 0.005), sz * (BOX_Z - 0.1)))
                b.box(S.BRONZE, (xa, y1 + 0.012, za), (xc, BOX_H + 0.005, zc), faces='xXzZY')
                xa, xc = sorted((sx * (bx + 0.02), sx * (bx - 0.06)))
                za, zc = sorted((sz * (bz + 0.02), sz * (bz - 0.06)))
                b.box(S.BRONZE, (xa, y0 - 0.004, za), (xc, y0 + 0.05, zc), faces='xXzZY')
                for yk in (y0 + 0.13, y1 - 0.06):
                    for (cx, cz), out in (((sx * (bx - 0.02), sz * (bz + 0.012)), (0, 0, sz)), ((sx * (bx + 0.012), sz * (bz - 0.02)), (sx, 0, 0))):
                        U = (1, 0, 0) if out[0] == 0 else (0, 0, 1)
                        AD.extrude(b, S.BRONZE, [(0.012 * math.cos(2 * math.pi * k / 5), 0.012 * math.sin(2 * math.pi * k / 5)) for k in range(5)],
                                   (cx + out[0] * 0.004, yk, cz + out[2] * 0.004), U, (0, 1, 0), 0.008)
        # Brasão das três gotas d'água (original), de bronze, nos dois painéis da frente
        cy = (y0 + 0.06 + y1) / 2
        for px in (-0.24, 0.24):
            for k in range(3):
                a = math.pi / 2 + k * 2 * math.pi / 3
                c = Vector((px + 0.04 * math.cos(a), cy + 0.04 * math.sin(a), bz + 0.006))
                U, V = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
                drop = [(-0.028, 0.0), (-0.012, -0.02), (0.012, -0.022), (0.026, 0.0), (0.012, 0.022), (-0.012, 0.02)]
                AD.extrude(b, S.BRONZE, drop, c, U, V, 0.008)
        # Juntas das tábuas da frente e do fundo
        for sz in (1, -1):
            for yk in (y0 + 0.17, y0 + 0.29):
                za, zc = sorted((sz * bz, sz * (bz + 0.004)))
                for xa, xc in ((-bx + 0.05, -0.03), (0.03, bx - 0.05)):
                    b.box(S.DARK, (xa, yk - 0.004, za), (xc, yk + 0.004, zc), along='x', faces='zZ')

    # Colisão: uma caixa só (0,6 m: ela não passa; pulando, sobe em cima)
    b.col_box((-BOX_X, 0, -BOX_Z), (BOX_X, BOX_H, BOX_Z))
    return b


def placed(pieces, i, gap=2.0):
    """Onde finish() põe a peça `i` na prévia, relativo à primeira (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


if __name__ == '__main__':
    pieces = [build_shrine(), build_offering_box()]
    box_at = placed(pieces, 1)
    CLOSE = [
        ('chapel', dict(az=25, el=12, center=(0.0, 1.45, -2.2), size=4.2)),
        ('chapel-side', dict(az=80, el=8, center=(0.0, 1.5, -2.3), size=4.2)),
        ('chapel-back', dict(az=205, el=14, center=(0.0, 1.4, -2.5), size=4.4)),
        ('door', dict(az=12, el=6, center=(0.0, 0.95, -1.5), size=2.3)),
        ('roof', dict(az=40, el=35, center=(0.0, 2.3, -2.3), size=3.4)),
        ('torii', dict(az=20, el=8, center=(0.0, 1.5, TORII_Z), size=4.0)),
        ('bridge', dict(az=50, el=22, center=(0.0, 0.3, BRIDGE_Z), size=4.2)),
        ('whole', dict(az=60, el=18, center=(0.0, 1.2, 0.0), size=9.0)),
        ('offering-box', dict(az=30, el=22, center=tuple(box_at + Vector((0, 0.3, 0))), size=1.9)),
    ]
    finish(pieces, name='water-shrine', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:   # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'WATER_SHRINE AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
