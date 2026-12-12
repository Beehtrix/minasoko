"""
Pátio dos canteiros de Iwane: onde os cortadores de pedra lavram os blocos de granito, encostado no
paredão do cânion (os fundos, -z, ficam contra a rocha). Duas peças no mesmo .glb, cada uma com a
origem no centro da própria base:

  quarry-yard  o pátio inteiro (10,5 x 8 m):
               - telheiro aberto de madeira desbotada sobre quatro pilares roliços e grossos, em pedras
                 de apoio, com o muro de pedra seca (S.DRYSTONE) nos fundos e as empenas abertas;
                 telhado de tábuas de duas águas, com varas e pedras soltas segurando as tábuas;
               - debaixo dele, a bancada de lavrar: laje de granito sobre dois pilaretes de pedra seca,
                 com um bloco sendo partido (fila de cunhas de ferro), um bloco já esquadrejado,
                 marreta, malho de madeira, cinzéis e o esquadro; lascas de pedra pelo chão;
               - ao lado, o guindaste de tripé: três troncos amarrados no alto, roldana pendurada, a
                 corda passando por ela, com um bloco de granito pendurado na linga de um lado e a
                 outra ponta amarrada numa perna, a sobra enrolada no chão;
               - em frente ao telheiro, a pilha de blocos cortados em três degraus de 0,36 m (a Nagi
                 sobe andando até 1,08 m e dali se pendura no beiral do telheiro);
               - no pátio, um matacão sendo partido com a fila de cunhas cravada no alto.
  stone-sled   trenó de madeira (shura) de 2,5 m, com dois patins de ponta virada, travessas e
               tábuas, levando um bloco grande de granito amarrado com corda de palha; a corda de
               puxar fica estendida no chão, na frente.

Jogo: a Nagi anda por baixo do telheiro de ponta a ponta (a aba de colisão do telhado fica a ~2,5 m
do chão no beiral; por dentro a colisão do telhado começa no mesmo nível, acima da cabeça dela).
O muro dos fundos, os pilares da frente, a bancada, a pilha, o matacão, as pernas do guindaste e o
bloco pendurado seguram; o alto do tripé (roldana e cruzamento) é um teto para quem pula do bloco. A pilha sobe em degraus de 0,36 m até 1,08 m; do alto dela, a 1,2 m do
beiral, ela pula, se pendura na aba (1,9 m acima dos pés), sobe e anda no telhado até a cumeeira.
O trenó é sólido (patins e bloco); ela sobe no bloco pulando.

Rodar:  blender -b -P tools/blender/build-quarry-yard.py   (ou: npm run assets:build -- quarry-yard)
Gera:   assets-src/quarry-yard.blend, frontend/public/assets/models/quarry-yard.glb,
        docs/previews/quarry-yard.png (e os closes quarry-yard-*.png)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, _bounds, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = {'quarry-yard': 8000, 'stone-sled': 3000}

# ---------- telheiro ----------
PX0, PX1 = -5.0, -0.8               # eixo dos pilares em x (dois vãos largos de pilar a pilar)
PZ0, PZ1 = -4.3, -1.1               # eixo dos pilares em z (fundos e frente)
POST_R = 0.16                       # raio do pilar roliço (grosso: segura o telhado com as pedras)
PLATE = 3.0                         # topo das vigas: a aba de colisão do beiral fica a ~2,96 m do chão
ROOF = dict(S.ROOF_BOARD, overhang=0.8, verge=0.5)
CZ_ROOF = (PZ0 + PZ1) / 2           # cumeeira (ao longo de x)
WALL_Z = (-4.86, PZ0 - POST_R)      # muro de pedra seca dos fundos: face de trás e face da frente
WALL_X = (PX0 - 0.32, PX1 + 0.32)
WALL_TOP = PLATE - 0.26             # o muro vai até debaixo da viga
BENCH = (-4.3, WALL_Z[1], -1.5, -3.62)   # bancada (x0, z0, x1, z1): encostada no muro
BENCH_H = 0.75

# ---------- pilha de blocos (em frente ao telheiro, à direita) ----------
PILE_X = (-2.1, -0.5)
PILE_BACK = -0.2                    # a face de trás fica logo à frente da borda do beiral (z = -0.3)
PILE = [(0.36, 3.0), (0.72, 2.2), (1.08, 1.4)]   # (topo do degrau, z da frente)

# ---------- guindaste de tripé ----------
CX, CZ = 3.2, -1.7                  # centro (debaixo do alto)
CR = 1.6                            # raio dos pés
AY = 4.4                            # onde as pernas se cruzam
LEG_DIRS = [(0.0, -1.0), (-0.866, 0.5), (0.866, 0.5)]   # pés: fundos, frente-esquerda, frente-direita
LEG_COL_H = 1.9                     # altura do prisma de colisão de cada perna
LOAD_H = (0.36, 0.25)               # meias medidas do bloco pendurado (x, z)
LOAD_Y = (0.75, 1.25)

# ---------- matacão sendo partido ----------
BOULDER = (3.3, 2.7, 0.66, 0.46, 0.78)   # centro x, z, meio comprimento, meia largura, altura


# =================== ajudantes ===================
def col_beam(b, a, c, w, h):
    """
    Sólido de colisão inclinado (viga de `a` a `c`, seção w x h). Usa beam(col=True) do kit, que cria
    o sólido convexo, e descarta a malha visível que vem junto.
    """
    mb = b.mb(S.DARK)
    nv, nf = len(mb.verts), len(mb.faces)
    b.beam(S.DARK, a, c, w, h, col=True)
    del mb.verts[nv:], mb.weights[nv:], mb.faces[nf:], mb.uvs[nf:], mb.smooth[nf:]


def ashlar(b, x0, x1, y0, y1, z0, z1, yaw=0.0, bev=0.025, mat=S.GRANITE, bottom=False):
    """
    Bloco de pedra lavrada: caixa com as quinas de cima chanfradas (o canteiro bate a aresta), girada
    `yaw` em torno do centro. Sem a face de baixo (assenta em algo).
    """
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    hu, hv = (x1 - x0) / 2, (z1 - z0) / 2
    cs, sn = math.cos(yaw), math.sin(yaw)

    def P(u, v, y):
        return Vector((cx + u * cs + v * sn, y, cz - u * sn + v * cs))

    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    lo = [P(u * hu, v * hv, y0) for u, v in corners]
    mid = [P(u * hu, v * hv, y1 - bev) for u, v in corners]
    top = [P(u * (hu - bev), v * (hv - bev), y1) for u, v in corners]
    c = Vector((cx, (y0 + y1) / 2, cz))
    for i in range(4):
        j = (i + 1) % 4
        out = (lo[i] + lo[j]) / 2 - c
        out.y = 0
        b.quad(mat, [lo[i], lo[j], mid[j], mid[i]], out=out)
        b.quad(mat, [mid[i], mid[j], top[j], top[i]], out=out + UP * 0.8)
    b.quad(mat, top, out=(0, 1, 0))
    if bottom:
        b.quad(mat, lo, out=(0, -1, 0))


def rock(b, rng, x, z, y_at, size=1.0, mat=S.STONE):
    """Pedra solta: tronco de pirâmide torto, com a base acompanhando a superfície `y_at(x, z)`."""
    rx, rz, h = (rng.uniform(0.13, 0.19) * size, rng.uniform(0.15, 0.22) * size, rng.uniform(0.1, 0.15) * size)
    yaw = rng.uniform(-0.6, 0.6)
    c, s = math.cos(yaw), math.sin(yaw)

    def corner(sx, sz, k):
        px, pz = sx * rx * k, sz * rz * k
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, y_at(px, pz) - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    y_top = y_at(x, z) + h * rng.uniform(0.8, 1.0)
    top = [(px, y_top + rng.uniform(-0.015, 0.015), pz) for px, pz in (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(mat, [base[i], base[j], top[j], top[i]], out=mid)
    for i in (1, 2):   # topo em dois triângulos (os quatro cantos não ficam no mesmo plano)
        b.quad(mat, [top[0], top[i], top[i + 1]], out=(0, 1, 0))


def cobble(b, rng, x, z, y_at, r=0.2, h=0.17, mat=S.GRANITE, n=6):
    """Pedra roliça (de rio), achatada, assentada na superfície `y_at(x, z)`: três anéis tortos e a tampa."""
    yaw = rng.uniform(0, math.pi)
    k = [rng.uniform(0.8, 1.15) for _ in range(n)]
    sx, sz = rng.uniform(0.85, 1.15), rng.uniform(0.75, 1.0)
    rows = [(0.0, 0.78), (0.4, 1.0), (0.82, 0.72)]
    P = []
    for f, s in rows:
        row = []
        for j in range(n):
            a = yaw + 2 * math.pi * j / n
            px, pz = x + r * s * k[j] * sx * math.cos(a), z + r * s * k[j] * sz * math.sin(a)
            base = y_at(px, pz) - 0.01 if f == 0 else y_at(x, z)
            row.append(Vector((px, base + h * f, pz)))
        P.append(row)
    UV = [[(0.3 * j / n, 0.1 * i) for j in range(n + 1)] for i in range(len(rows))]
    AD.grid(b, mat, P, UV, smooth=True, closed=True, inside=(x, y_at(x, z) + h * 0.4, z))
    c = Vector((x, y_at(x, z) + h, z))
    for j in range(n):
        b.quad(mat, [P[-1][j], P[-1][(j + 1) % n], c], [(0.0, 0.0), (0.05, 0.0), (0.025, 0.05)], out=(0, 1, 0))


def wedge(b, x, y, z, along=(1, 0, 0), size=1.0, lean=0.0):
    """Cunha de ferro (ya) cravada de pé no furo, com a cabeça larga e batida para fora do furo."""
    w, t, h = 0.045 * size, 0.03 * size, 0.09 * size
    prof = [(-w * 0.45, -0.02), (w * 0.45, -0.02), (w, h), (-w, h)]
    a = Vector(along).normalized()
    v = (UP + a * lean).normalized()
    AD.extrude(b, S.BRONZE, prof, (x, y, z), a, v, t)


def ring_around(axis_pt, axis_dir, r, n=7):
    """Pontos de um anel de raio `r` em volta do eixo (para amarrações em troncos)."""
    d = Vector(axis_dir).normalized()
    s = d.cross(UP if abs(d.dot(UP)) < 0.9 else Vector((1, 0, 0))).normalized()
    t = d.cross(s).normalized()
    return [Vector(axis_pt) + (s * math.cos(2 * math.pi * k / n) + t * math.sin(2 * math.pi * k / n)) * r
            for k in range(n + 1)]


def coil(b, x, z, radii=(0.22, 0.17, 0.12), y=0.025):
    """Rolo de corda de palha deitado no chão: anéis concêntricos."""
    for k, r in enumerate(radii):
        pts = [(x + r * math.cos(2 * math.pi * j / 9 + k), y + 0.012 * (k % 2), z + r * math.sin(2 * math.pi * j / 9 + k))
               for j in range(10)]
        AD.rope(b, S.THATCH, pts, 0.022, n=4)


# =================== telheiro ===================
def roof_top(z):
    """Altura da face de cima do telhado (sem as ripas) sobre a linha z."""
    o = ROOF
    ez = (PZ1 - PZ0) / 2 + o['overhang']
    tw = o['overhang'] / ez
    rise = math.tan(o['pitch']) * ez
    eave_y = PLATE + o['thickness'] - rise * tw
    return eave_y + math.tan(o['pitch']) * (ez - abs(z - CZ_ROOF))


def shed(b, rng):
    """Pilares, vigas, pendurais, mãos-francesas, o telhado de tábuas com varas e pedras, e o forro."""
    # Pilares roliços sobre pedras de apoio
    for x in (PX0, PX1):
        for z in (PZ0, PZ1):
            b.post(x, z, 0.1, PLATE - 0.12, size=POST_R * 2 / 1.08, mat=S.WOOD, col=False, shape='round')
            with b.details():
                AD.stone_base(b, x, z, 0.0, 0.16, POST_R + 0.12, POST_R + 0.06, n=7)
    # Colisão: só os pilares da frente (os de trás estão dentro da caixa do muro)
    for x in (PX0, PX1):
        b.col_box((x - POST_R, 0, PZ1 - POST_R), (x + POST_R, PLATE - 0.3, PZ1 + POST_R))

    # Vigas: frechal na frente e nos fundos (ao longo de x) e tirantes nas empenas (ao longo de z)
    for z in (PZ0, PZ1):
        b.box(S.DARK, (PX0 - 0.38, PLATE - 0.26, z - 0.12), (PX1 + 0.38, PLATE, z + 0.12), along='x')
    for x in (PX0, PX1):
        b.box(S.DARK, (x - 0.1, PLATE - 0.24, PZ0 - 0.2), (x + 0.1, PLATE - 0.04, PZ1 + 0.2), along='z')
    # Mãos-francesas dos pilares para o frechal (acima da cabeça)
    for x, sx in ((PX0, 1), (PX1, -1)):
        for z in (PZ0, PZ1):
            AD.chamfer_beam(b, S.DARK, (x + sx * POST_R * 0.8, PLATE - 0.95, z), (x + sx * 0.75, PLATE - 0.25, z), 0.1, 0.1)

    roof = b.roof((PX0, PZ0, PX1, PZ1), PLATE, ROOF, axis='x', gable_mat=S.PAPER, detail=True)
    b.parts.pop(S.PAPER, None)   # as empenas ficam abertas
    ex, ez = roof['half']
    th = ROOF['thickness']
    peak = roof['ridge_y'] - ROOF['ridge'][1] - th   # face de baixo das tábuas na cumeeira
    # Forro: a face de baixo das tábuas entre os frechais e a cumeeira (o kit só fecha os beirais)
    for zw in (PZ0, PZ1):
        b.quad(S.WOOD, [(-ex + (PX0 + PX1) / 2, PLATE, zw), (ex + (PX0 + PX1) / 2, PLATE, zw),
                        (ex + (PX0 + PX1) / 2, peak, CZ_ROOF), (-ex + (PX0 + PX1) / 2, peak, CZ_ROOF)], out=(0, -1, 0))
    # Terça da cumeeira e os pendurais que a seguram sobre os tirantes
    xm = (PX0 + PX1) / 2
    b.box(S.DARK, (xm - ex + 0.05, peak - 0.2, CZ_ROOF - 0.09), (xm + ex - 0.05, peak - 0.005, CZ_ROOF + 0.09), along='x')
    for x in (PX0, PX1):
        b.box(S.DARK, (x - 0.08, PLATE - 0.04, CZ_ROOF - 0.08), (x + 0.08, peak - 0.2, CZ_ROOF + 0.08), faces='xXzZ')
        # escoras do pendural até os frechais
        for z in (PZ0, PZ1):
            AD.chamfer_beam(b, S.DARK, (x, PLATE - 0.02, z + (0.25 if z < CZ_ROOF else -0.25)),
                            (x, peak - 0.35, CZ_ROOF + (-0.08 if z < CZ_ROOF else 0.08)), 0.08, 0.08)

    # Varas ao comprido e pedras soltas segurando as tábuas (enfeite: a colisão é a do telhado)
    x0, x1 = xm - ex + 0.12, xm + ex - 0.12
    with b.details():
        for sgn in (1, -1):
            for d in (0.55, 1.65):
                z = CZ_ROOF + sgn * (ez - d)
                y = roof_top(z) + 0.075
                AD.rope(b, S.WOOD, [(x0, y, z), (x1, y, z)], 0.045, n=6, caps=True)
                n = 6 if d < 1 else 4
                for i in range(n):
                    xr = x0 + 0.35 + (x1 - x0 - 0.7) * (i + 0.5) / n + rng.uniform(-0.2, 0.2)
                    zr = z - sgn * 0.27   # do lado de cima da vara, encostada nela
                    cobble(b, rng, xr, zr, lambda px, pz: roof_top(pz) + 0.03, r=rng.uniform(0.17, 0.23),
                           h=rng.uniform(0.13, 0.18))
    return roof


def back_wall(b, rng):
    """Muro de pedra seca dos fundos, encostado no paredão, com as pedras de capa soltas em cima."""
    x0, x1 = WALL_X
    z0, z1 = WALL_Z
    b.box(S.DRYSTONE, (x0, 0, z0), (x1, WALL_TOP, z1), along='y', faces='xXzZY')
    b.col_box((x0, 0, z0), (x1, WALL_TOP, PZ0 + POST_R + 0.01))
    with b.details():
        # Pedras de capa (lajes chatas, desencontradas)
        x = x0 + 0.02
        while x < x1 - 0.2:
            w = rng.uniform(0.38, 0.6)
            xb = min(x + w, x1 - 0.02)
            ashlar(b, x, xb, WALL_TOP, WALL_TOP + rng.uniform(0.07, 0.1), z0 + 0.03, z1 - rng.uniform(0.0, 0.05),
                   yaw=rng.uniform(-0.04, 0.04), bev=0.02, mat=S.DRYSTONE)
            x = xb + 0.03


def bench(b, rng):
    """Bancada de lavrar: dois pilaretes de pedra seca, a laje de granito e o que está em cima dela."""
    x0, z0, x1, z1 = BENCH
    slab = 0.16
    for xa, xb in ((x0 + 0.12, x0 + 0.62), (x1 - 0.62, x1 - 0.12)):
        b.box(S.DRYSTONE, (xa, 0, z0 + 0.06), (xb, BENCH_H - slab, z1 - 0.06), along='y', faces='xXzZ')
    ashlar(b, x0, x1, BENCH_H - slab, BENCH_H, z0, z1, bev=0.03, bottom=True)
    b.col_box((x0, 0, z0), (x1, BENCH_H, z1))
    y = BENCH_H
    # Bloco sendo partido: a fila de cunhas cravadas no risco
    bx0, bx1 = -3.75, -3.0
    ashlar(b, bx0, bx1, y, y + 0.42, z0 + 0.08, z1 - 0.1, yaw=0.03, bev=0.03)
    zc = (z0 + z1) / 2 - 0.01
    with b.details():
        b.box(S.DARK, (bx0 + 0.06, y + 0.421, zc - 0.006), (bx1 - 0.06, y + 0.423, zc + 0.006), along='x', faces='Y')
        for k in range(5):
            wedge(b, bx0 + 0.13 + k * 0.12, y + 0.42, zc, size=0.95, lean=0.05 * (k % 2))
    # Bloco já esquadrejado e outro menor, de pé
    ashlar(b, -2.6, -2.15, y, y + 0.3, z0 + 0.1, z0 + 0.46, yaw=-0.06, bev=0.02)
    ashlar(b, -1.95, -1.66, y, y + 0.38, z0 + 0.14, z0 + 0.42, yaw=0.12, bev=0.02)
    with b.details():
        # Marreta de ferro (cabeça de bronze escuro, cabo de madeira) deitada na frente
        hx, hz = -2.55, z1 - 0.14
        b.box(S.BRONZE, (hx - 0.11, y, hz - 0.045), (hx + 0.11, y + 0.09, hz + 0.045), along='x', faces='xXzZY')
        AD.rope(b, S.WOOD, [(hx, y + 0.045, hz + 0.045), (hx + 0.12, y + 0.04, hz + 0.5)], 0.018, n=5, caps=True)
        # Malho de madeira
        mx, mz = -4.05, z1 - 0.2
        AD.rope(b, S.WOOD, [(mx - 0.11, y + 0.07, mz), (mx + 0.11, y + 0.07, mz)], 0.07, n=7, caps=True)
        AD.rope(b, S.WOOD, [(mx, y + 0.06, mz + 0.06), (mx - 0.08, y + 0.03, mz + 0.42)], 0.016, n=5, caps=True)
        # Cinzéis (ferro) lado a lado e o esquadro
        for k in range(3):
            cx = -2.95 + k * 0.06
            AD.rope(b, S.BRONZE, [(cx, y + 0.012, z1 - 0.32), (cx + 0.02 * k, y + 0.012, z1 - 0.08)], [0.012, 0.008], n=4,
                    caps=True)
        b.box(S.BRONZE, (-2.05, y, z1 - 0.3), (-1.65, y + 0.006, z1 - 0.27), along='x', faces='xXzZY')
        b.box(S.BRONZE, (-2.05, y, z1 - 0.3), (-2.02, y + 0.006, z1 - 0.05), along='z', faces='xXzZY')
        # Lascas de pedra no chão em volta da bancada e na frente do muro
        for _ in range(26):
            lx = rng.uniform(x0 - 0.3, x1 + 0.4)
            lz = rng.uniform(z1 + 0.05, z1 + 0.9)
            r = rng.uniform(0.03, 0.07)
            a = rng.uniform(0, math.pi)
            pts = [(lx + r * math.cos(a + k * 2.1), 0.012 + 0.008 * (k == 0), lz + r * math.sin(a + k * 2.1)) for k in range(3)]
            b.quad(S.GRANITE, pts, out=(0, 1, 0))
        # Alavanca de ferro e um pau de alavanca encostados no muro, no canto da direita
        for xb, mat, r in ((-1.2, S.BRONZE, 0.018), (-1.05, S.WOOD, 0.035)):
            AD.rope(b, mat, [(xb, 0.0, z0 + 0.32), (xb + 0.05, 1.55, z0 + 0.03)], r, n=5, caps=True)
        # Cavilhas no muro, acima da bancada: um rolo de corda, um malho e o pano de enxugar o suor
        zw = z0
        for px in (-3.95, -2.75, -1.95):
            b.box(S.WOOD, (px - 0.018, 1.76, zw), (px + 0.018, 1.8, zw + 0.13), along='z', faces='xXyYZ')
        for k, r in enumerate((0.2, 0.17)):
            loop = [(-3.95 + r * 0.8 * math.sin(2 * math.pi * j / 10), 1.78 - r + r * math.cos(2 * math.pi * j / 10),
                     zw + 0.06 + 0.025 * k) for j in range(11)]
            AD.rope(b, S.THATCH, loop, 0.02, n=4)
        AD.rope(b, S.WOOD, [(-2.75, 1.79, zw + 0.09), (-2.75, 1.4, zw + 0.09)], 0.016, n=5, caps=True)
        AD.rope(b, S.WOOD, [(-2.86, 1.33, zw + 0.09), (-2.64, 1.33, zw + 0.09)], 0.06, n=7, caps=True)
        cloth = [(-2.07, 1.77, zw + 0.1), (-1.83, 1.77, zw + 0.1), (-1.85, 1.3, zw + 0.06), (-2.05, 1.32, zw + 0.05)]
        for face in (1, -1):
            b.quad(S.CLOTH, cloth, out=(0, 0.1, face))


def pile(b, rng):
    """
    Pilha de blocos cortados em três degraus de 0,36 m, subindo para o beiral do telheiro. Cada fiada
    são blocos de tamanhos desencontrados; o topo de cada bloco fica no topo do degrau de colisão.
    """
    xa, xb = PILE_X
    for top, zf in PILE:
        y0 = top - 0.36
        # colunas em x: duas ou três, com a junta em lugar diferente em cada fiada
        cut = {0.36: [xa, -1.25, xb], 0.72: [xa, -1.5, -0.95, xb], 1.08: [xa, -1.2, xb]}[top]
        depth = zf - PILE_BACK
        rows = max(1, round(depth / 0.8))
        for i in range(len(cut) - 1):
            zs = [PILE_BACK + depth * k / rows + (rng.uniform(-0.12, 0.12) if 0 < k < rows else 0.0) for k in range(rows + 1)]
            for k in range(rows):
                g = 0.012
                ashlar(b, cut[i] + g, cut[i + 1] - g, y0, top - rng.uniform(0.0, 0.008), zs[k] + g, zs[k + 1] - g,
                       yaw=rng.uniform(-0.025, 0.025), bev=0.03)
        b.col_box((xa, 0, PILE_BACK), (xb, top, zf))
    with b.details():
        # Calços de madeira entre fiadas e lascas ao pé da pilha
        for x, z, y in ((xa - 0.005, 2.6, 0.36), (xb + 0.005, 1.8, 0.72), (xa - 0.005, 0.9, 1.08)):
            b.box(S.WOOD, (x - 0.02, y - 0.05, z - 0.09), (x + 0.02, y - 0.005, z + 0.09), along='z', faces='xXzZY')
        for _ in range(12):
            lx = rng.uniform(xa - 0.4, xb + 0.4)
            lz = rng.uniform(3.05, 3.6)
            r = rng.uniform(0.03, 0.08)
            a = rng.uniform(0, math.pi)
            pts = [(lx + r * math.cos(a + k * 2.1), 0.012, lz + r * math.sin(a + k * 2.1)) for k in range(3)]
            b.quad(S.GRANITE, pts, out=(0, 1, 0))


# =================== guindaste de tripé ===================
def crane(b, rng):
    """Três troncos amarrados no alto, a roldana, a corda, o bloco pendurado na linga e a sobra enrolada."""
    apex = Vector((CX, AY, CZ))
    feet = [Vector((CX + CR * dx, 0.0, CZ + CR * dz)) for dx, dz in LEG_DIRS]
    for f, (dx, dz) in zip(feet, LEG_DIRS):
        d = (apex - f).normalized()
        f0 = f + d * 0.05   # o pé apoia na pedra (o anel do tronco inclinado não desce abaixo do chão)
        AD.rope(b, S.WOOD, [f0, f + (apex - f) * 0.5, apex + d * 0.4], [0.11, 0.097, 0.08], n=7, caps=True)
        # Colisão: prisma de três lados em volta do pé, com a ponta para dentro (o tronco se inclina
        # para o meio: a 1,9 m de altura ele está ~0,7 m para dentro do pé)
        u = Vector((-dx, 0, -dz))
        p = Vector((-dz, 0, dx)) * 0.2
        tri = [f - u * 0.17 + p, f + u * 0.95, f - u * 0.17 - p]
        b.col_prism([(q.x, q.z) for q in tri], 0, LEG_COL_H)
        with b.details():   # pedra chata debaixo do pé
            rock(b, rng, f.x, f.z, lambda px, pz: 0.02, size=1.5, mat=S.GRANITE)
    # Alto do tripé: quem pula de cima do bloco pendurado passava a cabeça pela roldana e pelo
    # cruzamento das pernas. Prisma de planta triangular (8 triângulos) com as pontas nas pernas,
    # de logo abaixo da roldana até o cruzamento (ali as pernas já estão a menos de 0,35 m do meio)
    y0 = AY - 0.75 - 0.2
    r = CR * (1 - y0 / AY) + 0.08
    b.col_prism([(CX + r * dx, CZ + r * dz) for dx, dz in LEG_DIRS], y0, AY + 0.15)
    with b.details():
        # Amarração no cruzamento das pernas
        AD.lathe(b, S.THATCH, CX, CZ, [(0.12, AY - 0.13), (0.15, AY - 0.06), (0.15, AY + 0.06), (0.12, AY + 0.13)], n=8)
        for k in range(3):
            AD.lathe(b, S.THATCH, CX, CZ, [(0.15, AY - 0.1 + 0.08 * k), (0.158, AY - 0.075 + 0.08 * k), (0.15, AY - 0.05 + 0.08 * k)],
                     n=8)

    # Roldana: no plano da corda que desce para a perna da frente-esquerda
    h = Vector((LEG_DIRS[1][0], 0, LEG_DIRS[1][1])).normalized()
    n = h.cross(UP).normalized()
    pc = Vector((CX, AY - 0.75, CZ))
    rs = 0.13
    AD.rope(b, S.THATCH, [(CX, AY - 0.12, CZ), (CX, pc.y + 0.24, CZ)], 0.022, n=5)              # pendura
    AD.rope(b, S.BRONZE, [(CX, pc.y + 0.24, CZ), (CX, pc.y + 0.18, CZ)], 0.02, n=5)               # gancho
    for s in (1, -1):   # bochechas
        AD.extrude(b, S.DARK, [(-0.12, -0.17), (0.12, -0.17), (0.12, 0.12), (0.06, 0.19), (-0.06, 0.19), (-0.12, 0.12)],
                   pc + n * (s * 0.05), h, UP, 0.025)
    AD.extrude(b, S.WOOD, [(rs * math.cos(2 * math.pi * k / 10), rs * math.sin(2 * math.pi * k / 10)) for k in range(10)],
               pc, h, UP, 0.05)
    with b.details():
        AD.rope(b, S.BRONZE, [pc - n * 0.08, pc + n * 0.08], 0.02, n=5, caps=True)   # eixo

    # Corda por cima da roldana: de um lado desce ao bloco, do outro vai à perna da frente-esquerda
    load_side = pc - h * (rs + 0.018)
    over = [pc + (h * -math.cos(math.pi * k / 6) + UP * math.sin(math.pi * k / 6)) * (rs + 0.018) for k in range(7)]
    foot = feet[1]
    wrap = foot + (apex - foot) * (1.35 / AY)
    hook = Vector((load_side.x, LOAD_Y[1] + 0.62, load_side.z))
    AD.rope(b, S.THATCH, [hook + UP * 0.12] + over + [wrap], 0.02, n=5)
    # Bloco pendurado na linga (duas voltas de corda por baixo dele) e o gancho de ferro
    lx, lz = load_side.x, load_side.z
    hx, hz = LOAD_H
    ashlar(b, lx - hx, lx + hx, LOAD_Y[0], LOAD_Y[1], lz - hz, lz + hz, bev=0.03, bottom=True)
    b.col_box((lx - hx - 0.02, LOAD_Y[0], lz - hz - 0.02), (lx + hx + 0.02, LOAD_Y[1] + 0.05, lz + hz + 0.02))
    with b.details():
        AD.rope(b, S.BRONZE, [hook + UP * 0.12, hook + UP * 0.02, hook + Vector((0.05, -0.04, 0)), hook + Vector((0.09, 0.02, 0))],
                0.016, n=4, caps=True)
        for dz in (-0.13, 0.13):
            e = hx + 0.02
            sling = [hook, (lx - e, LOAD_Y[1] + 0.01, lz + dz), (lx - e, LOAD_Y[0] - 0.015, lz + dz),
                     (lx + e, LOAD_Y[0] - 0.015, lz + dz), (lx + e, LOAD_Y[1] + 0.01, lz + dz), hook]
            AD.rope(b, S.THATCH, sling, 0.018, n=4)
        # Voltas da corda na perna e a sobra descendo até o rolo no chão
        leg = apex - foot
        for k in range(3):
            AD.rope(b, S.THATCH, ring_around(wrap + leg.normalized() * (0.05 * k - 0.05), leg, 0.125), 0.02, n=4)
        out = Vector((LEG_DIRS[1][0], 0, LEG_DIRS[1][1])) * 0.45
        end = foot + out + Vector((0.15, 0.04, 0.25))
        AD.rope(b, S.THATCH, [wrap + out * 0.25, (wrap + end) / 2 + out * 0.15, end], 0.02, n=4)
        coil(b, end.x, end.z)


# =================== matacão sendo partido ===================
def boulder(b, rng):
    """Matacão de granito bruto, chato em cima, com a fila de cunhas cravada ao longo do risco."""
    x, z, rx, rz, h = BOULDER
    n = 9
    rows = [(0.0, 0.93), (0.35, 1.0), (0.75, 0.94), (1.0, 0.8)]
    jit = [rng.uniform(0.82, 1.1) for _ in range(n)]
    P, UV = [], []
    for f, k in rows:
        y = h * f
        P.append([Vector((x + rx * k * jit[j] * math.cos(2 * math.pi * j / n), y + (rng.uniform(-0.02, 0.02) if 0 < f < 1 else 0),
                          z + rz * k * jit[j] * math.sin(2 * math.pi * j / n))) for j in range(n)])
        UV.append([(1.6 * j / n, y / T) for j in range(n + 1)])
    AD.grid(b, S.GRANITE, P, UV, smooth=True, closed=True, inside=(x, h * 0.5, z))
    top = P[-1]
    c = Vector((x, h, z))
    for j in range(n):
        b.quad(S.GRANITE, [top[j], top[(j + 1) % n], c], out=(0, 1, 0))
    b.col_box((x - rx, 0, z - rz), (x + rx, h, z + rz))
    with b.details():
        b.box(S.DARK, (x - rx * 0.72, h + 0.001, z - 0.008), (x + rx * 0.72, h + 0.003, z + 0.008), along='x', faces='Y')
        for k in range(6):
            wedge(b, x - rx * 0.6 + k * rx * 1.2 / 5, h, z, size=1.15, lean=0.06 * ((k % 3) - 1))
        # Lascas e uma cunha caída no chão
        for _ in range(10):
            lx, lz = x + rng.uniform(-rx - 0.4, rx + 0.4), z + rz + rng.uniform(0.05, 0.45)
            r, a = rng.uniform(0.03, 0.08), rng.uniform(0, math.pi)
            b.quad(S.GRANITE, [(lx + r * math.cos(a + k * 2.1), 0.012, lz + r * math.sin(a + k * 2.1)) for k in range(3)],
                   out=(0, 1, 0))


def build_yard():
    b = Building('quarry-yard', center=(-2.9, -2.7))
    rng = random.Random(41)
    # Chão de terra batida debaixo do telheiro (2 cm: sem colisão)
    b.box(S.EARTH, (PX0 - 0.5, 0, WALL_Z[1]), (PX1 + 0.5, 0.02, PZ1 + 0.45), faces='xXzY')
    shed_roof = shed(b, rng)
    back_wall(b, rng)
    bench(b, rng)
    pile(b, rng)
    crane(b, rng)
    boulder(b, rng)

    # Conferência das medidas de jogo
    lip = shed_roof['lip_y']
    top = PILE[-1][0]
    assert S.EAVE_GRAB[0] <= lip <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {lip:.2f}'
    assert lip - FASCIA >= S.OPENING_MIN[1], f'beiral baixo demais para passar por baixo: {lip - FASCIA:.2f}'
    assert S.LEDGE_STEP[0] + 0.1 <= lip - top <= S.LEDGE_STEP[1], f'do alto da pilha não alcança a aba: {lip - top:.2f}'
    for (y0, _), (y1, _) in zip([(0.0, 0)] + PILE, PILE):
        assert y1 - y0 <= S.STEP_MAX, 'degrau da pilha alto demais'
    print(f'QUARRY_YARD passagem: sob_aba={lip - FASCIA:.2f} aba={lip:.2f} alto_da_pilha={top:.2f} '
          f'aba_acima_da_pilha={lip - top:.2f} cumeeira={shed_roof["ridge_y"]:.2f} m')
    return b


# =================== trenó de pedra ===================
SLED_X = 0.42                        # eixo dos patins
SLED_Z = (-1.2, 0.85)                # trecho reto dos patins
SLED_DECK = 0.32                     # topo do estrado
SLED_BLOCK = (0.48, 0.62, -0.9, 0.62)   # meia largura, altura, z de trás, z da frente


def runner(b, x, h=0.18, w=0.13):
    """Patim: faixa de madeira ao longo de z, reta atrás e virada para cima na frente, sem emendas."""
    z0, z1 = SLED_Z
    c = [(z0, 0.09), (z1, 0.09), (z1 + 0.16, 0.12), (z1 + 0.28, 0.2), (z1 + 0.36, 0.31), (z1 + 0.39, 0.44)]
    nrm = []
    for i in range(len(c)):
        a, e = c[max(i - 1, 0)], c[min(i + 1, len(c) - 1)]
        t = Vector((e[0] - a[0], e[1] - a[1])).normalized()
        nrm.append(Vector((-t.y, t.x)))
    top = [(z + n.x * h / 2, y + n.y * h / 2) for (z, y), n in zip(c, nrm)]
    bot = [(z - n.x * h / 2, y - n.y * h / 2) for (z, y), n in zip(c, nrm)]
    bot[0] = (bot[0][0], 0.0)
    bot[1] = (bot[1][0], 0.0)
    for i in range(len(c) - 1):
        prof = [bot[i], bot[i + 1], top[i + 1], top[i]]
        AD.extrude(b, S.WOOD, prof, (x, 0, 0), (0, 0, 1), (0, 1, 0), w)


def build_sled():
    """Trenó de madeira (shura) com um bloco grande amarrado e a corda de puxar estendida na frente."""
    b = Building('stone-sled')
    z0, z1 = SLED_Z
    # Patins: trecho reto e a ponta virada para cima (+z)
    for sx in (1, -1):
        x = sx * SLED_X
        runner(b, x)
    # Travessas por cima dos patins e o estrado de tábuas
    for z in (-1.05, -0.4, 0.25, 0.75):
        b.box(S.DARK, (-SLED_X - 0.12, 0.18, z - 0.06), (SLED_X + 0.12, 0.27, z + 0.06), along='x', faces='xXzZY')
    for k in range(5):
        x = -0.48 + k * 0.24
        b.box(S.WOOD, (x - 0.11, 0.27, z0 + 0.04), (x + 0.11, SLED_DECK, z1 - 0.02), along='z', faces='xXzZY')
    # O bloco
    hw, hh, bz0, bz1 = SLED_BLOCK
    ashlar(b, -hw, hw, SLED_DECK, SLED_DECK + hh, bz0, bz1, yaw=0.02, bev=0.035)
    # Colisão: estrado com os patins e o bloco
    b.col_box((-SLED_X - 0.12, 0, z0), (SLED_X + 0.12, SLED_DECK, z1 + 0.4))
    b.col_box((-hw - 0.02, SLED_DECK, bz0 - 0.02), (hw + 0.02, SLED_DECK + hh, bz1 + 0.02))
    top = SLED_DECK + hh
    with b.details():
        # Amarração: duas voltas de corda por cima do bloco e por baixo das travessas, com calços nas quinas
        for z in (-0.55, 0.3):
            e = hw + 0.025
            loop = [(-e, 0.2, z), (-e, top - 0.03, z), (-e + 0.04, top + 0.02, z), (e - 0.04, top + 0.02, z), (e, top - 0.03, z),
                    (e, 0.2, z), (0.0, 0.16, z), (-e, 0.2, z)]
            AD.rope(b, S.THATCH, loop, 0.022, n=5)
            for s in (1, -1):
                b.box(S.WOOD, (s * hw - 0.05, top - 0.05, z - 0.07), (s * hw + 0.05, top + 0.012, z + 0.07), along='z', faces='xXzZY')
        # Corda ao comprido, por cima, prendendo as duas voltas
        AD.rope(b, S.THATCH, [(0.0, top + 0.03, -0.55), (0.0, top + 0.03, 0.3)], 0.018, n=4)
        # Corda de puxar: das pontas dos patins até o nó e estendida no chão
        knot = Vector((0.0, 0.08, z1 + 0.95))
        for sx in (1, -1):
            AD.rope(b, S.THATCH, [(sx * SLED_X, 0.4, z1 + 0.38), (sx * SLED_X * 0.5, 0.2, z1 + 0.7), knot], 0.022, n=5)
        AD.rope(b, S.THATCH, [knot, (0.05, 0.025, z1 + 1.3), (-0.08, 0.025, z1 + 1.65), (0.02, 0.025, z1 + 1.95)], 0.022, n=5,
                caps=True)
        # Alavanca de madeira deitada sobre o bloco
        AD.rope(b, S.WOOD, [(-0.3, top + 0.05, -0.75), (0.25, top + 0.05, 0.5)], 0.035, n=6, caps=True)
    return b


def placed(pieces, i, gap=2.0):
    """Origem da peça `i` no espaço da primeira, como o `finish` arruma as peças lado a lado (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


if __name__ == '__main__':
    pieces = [build_yard(), build_sled()]
    sled_at = placed(pieces, 1)

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('shed', dict(az=20, el=10, center=(-2.9, 1.6, -2.4), size=7.0)),
        ('bench', dict(az=-12, el=3, center=(-2.9, 1.25, -3.8), size=3.4)),
        ('pile', dict(az=55, el=14, center=(-1.3, 0.9, 1.4), size=4.4)),
        ('crane', dict(az=30, el=8, center=(CX, 2.3, CZ), size=5.2)),
        ('pulley', dict(az=30, el=5, center=(CX, AY - 0.6, CZ), size=1.4)),
        ('roof', dict(az=35, el=35, center=(-2.9, 3.2, -2.7), size=7.0)),
        ('boulder', dict(az=20, el=20, center=(BOULDER[0], 0.5, BOULDER[1]), size=2.4)),
        ('sled', dict(az=35, el=18, center=at(sled_at, 0.0, 0.5, 0.2), size=3.4)),
    ]
    finish(pieces, name='quarry-yard', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'QUARRY_YARD AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
