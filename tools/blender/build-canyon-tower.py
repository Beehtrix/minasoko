"""
Torre de vigia do cânion (Iwane): o marco no alto do planalto, de onde se vê o cânion do rio seco.
Substitui a torre de vigia de madeira (build-watchtower.py) na província da terra.

canyon-tower  base maciça de pedra seca (S.DRYSTONE) em talude, de 5,2 x 5,2 m no chão e 4,4 x 4,4 m
              no alto, com 4,2 m de altura: as paredes se inclinam para dentro como as bases de
              castelo, em dois lances separados por uma cinta de lajes a 2,1 m, com as quinas de
              pedra lavrada em amarração (uma comprida, uma curta, alternando), uma fiada de
              capeamento por cima e pedras roladas meio enterradas no pé. Na frente, à direita, o
              degrau de pedra (um contraforte em talude até a cinta, 2,1 m). Sobre a base, a
              estrutura de madeira desbotada: quatro pilares roliços inclinados para dentro sobre
              pedras, travessas, mãos-francesas no primeiro andar (as faces ficam livres para
              passar), cruzetas em X amarradas no segundo, um patamar a 6,8 m e a plataforma coberta
              a 9,4 m, com guarda-corpo de saia de tábuas. Telhado de tábuas em duas águas com pedras
              por cima, presas por varas (o telhado de Iwane), forro, sino de alarme (hanshō) com o
              malho num braço por fora do guarda-corpo da frente e um mastro de bambu na cumeeira
              com a bandeirola da vigia: pano índigo com uma montanha estilizada de dois picos sobre
              um traço (desenho próprio, de nenhum clã). A escada de mão, só de enfeite, fica
              guardada deitada debaixo do balanço leste da plataforma, pendurada por cordas (onde a
              Nagi não anda). Cerca de 14 m até a ponta do mastro.

Subida da Nagi, sempre pendurando-se em bordas (S.LEDGE_STEP), com os patamares alternando de lado:
  chão (diante do degrau, na frente)        -> degrau de pedra a 2,1 m (empurrando para -z)
  degrau de pedra                           -> topo da base a 4,2 m (contra o lance de cima, -z)
  topo da base (metade leste, x > 0)        -> patamar a 6,8 m (metade oeste, borda em x = 0, -x)
  patamar (canto da frente, z > NOTCH_Z)    -> plataforma a 9,4 m, pelo alçapão (borda em x = 0, +x)
O alçapão é o canto da frente à esquerda da plataforma; o guarda-corpo corre em volta da plataforma
inteira e também na borda de trás do alçapão: andando, só se cai pelo lado por onde se chega.

Colisão (só sólidos convexos, 152 triângulos): a base em dois blocos a prumo, cada um na meia altura
do talude do seu lance (uma parede de colisão inclinada para dentro vira "chão" para o controle da
Nagi e a prende no ar ao pular contra ela); o degrau de 21 cm entre os dois fica debaixo da cinta,
que é onde se vê. O degrau de pedra também é um bloco a prumo. Os quatro pilares (prismas
triangulares inclinados, como na torre de vigia), o patamar, a plataforma em L (dois sólidos com a
face de pendurar), cinco trechos de guarda-corpo e uma cunha no telhado. Travessas, cruzetas, sino,
bandeirola, escada guardada e pedras do telhado não têm colisão.

Rodar:  blender -b -P tools/blender/build-canyon-tower.py   (ou: npm run assets:build -- canyon-tower)
Gera:   assets-src/canyon-tower.blend, frontend/public/assets/models/canyon-tower.glb,
        docs/previews/canyon-tower.png (e os closes canyon-tower-*.png)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _emit, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- base de pedra ----------
FOOT = 2.62                  # meia largura da base no chão
BATTER = 0.1                 # quanto a parede entra por metro de altura (talude)
TOP = 4.2                    # topo da base (onde a Nagi anda)
COPING = 0.2                 # altura da fiada de capeamento
STEP_Y = 2.1                 # topo do degrau de pedra (contraforte da frente)
STEP_X = (-0.45, 1.45)       # o degrau no chão, de x0 a x1
STEP_Z = 3.6                 # frente do degrau, no chão
STEP_BATTER = 0.1
BAND_H = 0.18                # altura da cinta de lajes na altura do degrau
COL_A = FOOT - BATTER * STEP_Y / 2          # colisão a prumo do lance de baixo (meia altura do talude)
COL_B = FOOT - BATTER * (STEP_Y + TOP) / 2  # e do lance de cima
BAND_OUT = COL_A + 0.045     # a cinta cobre o degrau entre os dois blocos de colisão

# ---------- estrutura de madeira ----------
POST0 = 1.45                 # do centro ao eixo dos pilares, no topo da base
LEAN = 0.04                  # quanto o pilar entra por metro de altura
L2, DECK = 6.8, 9.4          # patamar e plataforma (degraus de 2,6 m)
PLATE = 11.7                 # topo dos pilares, onde o telhado apoia (2,3 m livres sobre a plataforma)
HALF = 1.75                  # meia largura da plataforma
NOTCH_Z = -0.1               # alçapão: de x = -HALF a 0 e de NOTCH_Z até a frente
GRAB = 0.6                   # face vertical de colisão sob cada borda agarrável
GIRT = 0.14                  # altura das travessas
RAIL_H = 0.85                # guarda-corpo
POST_R0, POST_R1 = 0.15, 0.125
BELL_X = 0.8                 # sino: braço por fora do guarda-corpo da frente, à direita
BELL_Z = HALF + 0.42
ROOF_OVER = 1.0              # beiral do telhado além dos pilares
MAST_X = -1.55               # mastro da bandeirola, na cumeeira, perto da empena esquerda

# ---------- escada de mão (enfeite), guardada debaixo do balanço leste da plataforma ----------
LAD_X = 1.5
LAD_HALF = 0.21
LAD_LEN = 2.0


def half(y):
    """Meia largura da base de pedra na altura y."""
    return FOOT - BATTER * y


def off(y):
    """Distância do centro ao eixo dos pilares na altura y."""
    return POST0 - LEAN * (y - TOP)


# =================== ajudantes ===================
def col_hull(b, bottom, top):
    """Sólido de colisão convexo entre dois polígonos com o mesmo número de pontos (tronco, prisma inclinado)."""
    bottom, top = [Vector(p) for p in bottom], [Vector(p) for p in top]
    start = len(b.col.faces)
    c = sum(bottom + top, Vector()) / (2 * len(bottom))
    n = len(bottom)
    for i in range(n):
        j = (i + 1) % n
        pts = [bottom[i], bottom[j], top[j], top[i]]
        _emit(b.col, pts, [(0, 0)] * 4, sum(pts, Vector()) / 4 - c)
    _emit(b.col, top, [(0, 0)] * n, (0, 1, 0))
    _emit(b.col, bottom, [(0, 0)] * n, (0, -1, 0))
    b._solid(start)


# Pedras inteiras dentro da textura arch-drystone (u0, v0, u1, v1): uma pedra lavrada (quina,
# capeamento) recebe uma delas esticada em cada face, sem as juntas da parede no meio.
STONE_RECTS = [(0.42, 0.45, 0.68, 0.70), (0.165, 0.45, 0.37, 0.70), (0.48, 0.225, 0.74, 0.335),
               (0.245, 0.225, 0.445, 0.335), (0.88, 0.45, 0.99, 0.70)]
UNIT = [(0, 0), (1, 0), (1, 1), (0, 1)]


def vis_hull(b, mat, bottom, top, sides=None, cap_top=True, cap_bottom=False, rect=None):
    """
    Malha de um bloco entre dois polígonos (mesmo número de pontos, de baixo e de cima): paredes em
    talude, pedras de quina. `sides`: índices das faces laterais a desenhar (padrão: todas).
    `rect`: cada face recebe esse retângulo da textura inteiro (uma pedra só), em vez da textura em metros.
    """
    bottom, top = [Vector(p) for p in bottom], [Vector(p) for p in top]
    c = sum(bottom + top, Vector()) / (2 * len(bottom))
    n = len(bottom)
    uv = UNIT if rect else None
    for i in range(n):
        if sides is not None and i not in sides:
            continue
        j = (i + 1) % n
        pts = [bottom[i], bottom[j], top[j], top[i]]
        b.quad(mat, pts, uvs=uv, rect=rect, out=sum(pts, Vector()) / 4 - c)
    if cap_top:
        b.quad(mat, top, uvs=uv and UNIT[:len(top)], rect=rect, out=(0, 1, 0))
    if cap_bottom:
        b.quad(mat, bottom, uvs=uv and UNIT[:len(bottom)], rect=rect, out=(0, -1, 0))


def dressed(b, lo, hi, rng, faces='all'):
    """Pedra lavrada em caixa (capeamento, lajes): cada face com uma pedra inteira da textura."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    vis_hull(b, S.DRYSTONE, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
             [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], cap_bottom=True, rect=rng.choice(STONE_RECTS))


def square(h, y, cx=0.0, cz=0.0):
    """Quadrado de meia largura h na altura y (sentido anti-horário visto de cima)."""
    return [(cx - h, y, cz - h), (cx + h, y, cz - h), (cx + h, y, cz + h), (cx - h, y, cz + h)]


def ring(c, r, n=8, axis='y'):
    """Pontos de um anel fechado (n + 1 pontos) em volta de `c`, no plano perpendicular a `axis`."""
    c = Vector(c)
    pts = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        u, v = r * math.cos(a), r * math.sin(a)
        pts.append(c + (Vector((u, 0, v)) if axis == 'y' else Vector((0, u, v)) if axis == 'x' else Vector((u, v, 0))))
    return pts


def pebble(b, mat, c, r, h, rng, n=6):
    """Pedra arredondada e irregular (as do telhado): três anéis tortos e a tampa de cima."""
    cx, cy, cz = c
    yaw = rng.uniform(0, math.pi)
    jit = [rng.uniform(0.82, 1.15) for _ in range(n)]
    rows = []
    for fy, fr in ((-0.45, 0.82), (0.0, 1.0), (0.32, 0.72)):
        rows.append([(cx + r * fr * jit[j] * math.cos(yaw + 2 * math.pi * j / n) * (1.0 if j % 2 else 0.9),
                      cy + h * fy + rng.uniform(-0.012, 0.012),
                      cz + r * fr * jit[j] * math.sin(yaw + 2 * math.pi * j / n)) for j in range(n)])
    circ = 2 * math.pi * r / T
    UV = [[(circ * j / n, (cy + h * fy) / T) for j in range(n + 1)] for fy in (-0.45, 0.0, 0.32)]
    AD.grid(b, mat, rows, UV, smooth=True, closed=True, inside=(cx, cy, cz))
    apex = (cx + rng.uniform(-0.02, 0.02), cy + h * 0.5, cz + rng.uniform(-0.02, 0.02))
    top = rows[-1]
    for j in range(n):
        p, q = Vector(top[j]), Vector(top[(j + 1) % n])
        _emit(b.mb(mat), [p, q, Vector(apex)], [(p.x / T, p.z / T), (q.x / T, q.z / T), (apex[0] / T, apex[2] / T)],
              (p + q) / 2 - Vector((cx, cy - h, cz)), smooth=True)


# =================== base de pedra seca ===================
def ring_slabs(b, rng, y0, y1, e, inner, skip=()):
    """
    Fiada de lajes lavradas em volta da base, de y0 a y1, entre as meias larguras `inner` e `e`:
    a da frente e a de trás correm de ponta a ponta, as dos lados entre elas. `skip`: trechos (x0, x1)
    da frente onde não vai laje (o degrau de pedra).
    """
    for side in range(4):
        x = -e
        while x < e - 0.05:
            L = rng.uniform(0.55, 0.95)
            xb = min(e, x + L)
            if e - xb < 0.35:
                xb = e
            for s0, s1 in skip if side == 0 else ():
                if x < s0 < xb:
                    xb = s0
                if s0 <= x < s1:
                    x, xb = s1, min(e, s1 + L)
            a, c = x + 0.012, xb - 0.012
            ya = y0 - rng.uniform(0.0, 0.03)
            if side == 0:      # frente: corre de ponta a ponta
                lo, hi = (a, ya, inner), (c, y1, e)
            elif side == 1:    # fundos
                lo, hi = (a, ya, -e), (c, y1, -inner)
            elif side == 2:    # direita: entre as lajes da frente e dos fundos
                a, c = max(a, -inner + 0.012), min(c, inner - 0.012)
                lo, hi = (inner, ya, a), (e, y1, c)
            else:
                a, c = max(a, -inner + 0.012), min(c, inner - 0.012)
                lo, hi = (-e, ya, a), (-inner, y1, c)
            if (hi[0] - lo[0]) > 0.1 and (hi[2] - lo[2]) > 0.1:
                dressed(b, lo, hi, rng)
            x = xb


def quoins(b, rng, y_from, y_to, course=0.48):
    """Quinas em amarração (sangi-zumi) de y_from a y_to: a pedra comprida alterna de lado a cada fiada."""
    k = 0
    n = max(1, round((y_to - y_from) / course))
    step = (y_to - y_from) / n
    for k in range(n):
        ya, yb = y_from + k * step + 0.012, y_from + (k + 1) * step - 0.012
        Lx, Lz = (0.95, 0.5) if k % 2 == 0 else (0.5, 0.95)
        for sx in (1, -1):
            for sz in (1, -1):
                ha, hb = half(ya) + 0.04, half(yb) + 0.04

                def poly(h, yy):
                    xs, zs = sorted((sx * h, sx * (h - Lx))), sorted((sz * h, sz * (h - Lz)))
                    return [(xs[0], yy, zs[0]), (xs[1], yy, zs[0]), (xs[1], yy, zs[1]), (xs[0], yy, zs[1])]

                vis_hull(b, S.DRYSTONE, poly(ha, ya), poly(hb, yb), cap_top=True, cap_bottom=True,
                         rect=rng.choice(STONE_RECTS))


def stone_base(b, rng):
    """
    Tronco de pirâmide de pedra seca em dois lances, separados pela cinta de lajes na altura do
    degrau, com as quinas de pedra lavrada em amarração e a fiada de capeamento.
    Colisão: dois blocos a prumo (uma parede de colisão em talude vira chão para o controle da Nagi
    e a prende no ar), cada um na meia altura do seu lance; o degrau entre eles fica debaixo da cinta.
    """
    y1 = TOP - COPING
    band0 = STEP_Y - BAND_H
    vis_hull(b, S.DRYSTONE, square(half(0.0), 0.0), square(half(band0), band0), cap_top=False)
    vis_hull(b, S.DRYSTONE, square(half(STEP_Y), STEP_Y), square(half(y1), y1), cap_top=False)
    # Piso do topo (as lajes do capeamento cobrem a borda)
    b.quad(S.DRYSTONE, square(half(TOP) - 0.2, TOP - 0.01), out=(0, 1, 0))
    b.col_box((-COL_A, 0.0, -COL_A), (COL_A, STEP_Y, COL_A))
    b.col_box((-COL_B, STEP_Y, -COL_B), (COL_B, TOP, COL_B))

    # Cinta (na altura do degrau) e capeamento: lajes de comprimentos variados
    x0, x1 = STEP_X
    k = STEP_BATTER * STEP_Y
    ring_slabs(b, rng, band0, STEP_Y, BAND_OUT, half(STEP_Y) - 0.25, skip=[(x0 + k - 0.06, x1 - k + 0.06)])
    ring_slabs(b, rng, y1, TOP, half(TOP) + 0.06, half(TOP) - 0.5)
    quoins(b, rng, 0.0, band0)
    quoins(b, rng, STEP_Y, y1)

    # Pé da parede: uma fiada de pedras roladas meio enterradas, quase todas dentro do talude
    # (saem uns 5 cm: os pés da Nagi quase não entram nelas)
    def on_face(side, u, h):
        """Ponto (x, z) da face `side` (0 frente, 1 fundos, 2 direita, 3 esquerda): `u` ao longo, `h` do centro."""
        return {0: (u, h), 1: (-u, -h), 2: (h, -u), 3: (-h, u)}[side]

    with b.details():
        for side in range(4):
            u = -FOOT + 0.45
            while u < FOOT - 0.45:
                r = rng.uniform(0.24, 0.32)
                if not (side == 0 and STEP_X[0] - 0.3 < u < STEP_X[1] + 0.3):
                    px, pz = on_face(side, u, FOOT + 0.04 - r)
                    hh = rng.uniform(0.3, 0.38)
                    pebble(b, S.DRYSTONE, (px, 0.45 * hh + 0.016, pz), r, hh, rng)
                u += r * 1.7 + rng.uniform(0.0, 0.1)


def stone_step(b, rng):
    """
    Degrau de pedra na frente, à direita: contraforte baixo em talude, com lajes por cima. É o
    primeiro patamar da subida (2,1 m: só se chega pendurando-se).
    """
    x0, x1 = STEP_X
    zb = half(0.0) - 0.7     # o fundo fica dentro da base
    k = STEP_BATTER * STEP_Y
    bottom = [(x0, 0.0, zb), (x1, 0.0, zb), (x1, 0.0, STEP_Z), (x0, 0.0, STEP_Z)]
    b.col_box((x0 + k / 2, 0.0, zb), (x1 - k / 2, STEP_Y, STEP_Z - k / 2))   # a prumo, na meia altura do talude
    y1 = STEP_Y - 0.16
    t = STEP_BATTER * y1
    vis_hull(b, S.DRYSTONE, bottom, [(x0 + t, y1, zb), (x1 - t, y1, zb), (x1 - t, y1, STEP_Z - t), (x0 + t, y1, STEP_Z - t)],
             sides=(1, 2, 3), cap_top=False)
    # Lajes do topo: três pedras grandes, 4 cm para fora
    front = STEP_Z - k + 0.04
    zs = [zb, zb + (front - zb) * 0.42, zb + (front - zb) * 0.73, front]
    for za, zc in zip(zs, zs[1:]):
        dressed(b, (x0 + k - 0.04, y1, za + 0.012), (x1 - k + 0.04, STEP_Y, zc - 0.012), rng)
    # Quinas do degrau em pedra lavrada
    y = 0.0
    n = 0
    while y < y1 - 0.2:
        ya, yb = y + 0.012, min(y + 0.48, y1) - 0.012
        for x_edge, sgn in ((x0, 1), (x1, -1)):
            L = 0.42 if n % 2 == 0 else 0.26
            W = 0.26 if n % 2 == 0 else 0.42

            def poly(yy):
                tt = STEP_BATTER * yy - 0.035
                xa = x_edge + sgn * tt
                zf = STEP_Z - tt
                xs = sorted((xa, xa + sgn * W))
                return [(xs[0], yy, zf - L), (xs[1], yy, zf - L), (xs[1], yy, zf), (xs[0], yy, zf)]

            vis_hull(b, S.DRYSTONE, poly(ya), poly(yb), cap_top=True, cap_bottom=True, rect=rng.choice(STONE_RECTS))
        y += 0.48
        n += 1


# =================== estrutura de madeira ===================
def post(b, sx, sz):
    """Pilar roliço inteiriço do topo da base ao telhado, sobre uma pedra; colisão: prisma triangular inclinado."""
    x, z = sx * POST0, sz * POST0
    AD.stone_base(b, x, z, TOP - 0.01, TOP + 0.14, 0.29, 0.2, n=8)
    x_axis, z_axis = sx * (POST0 + LEAN * TOP), sz * (POST0 + LEAN * TOP)   # o lathe inclina a partir de y = 0
    AD.column(b, S.WOOD, x_axis, z_axis, TOP + 0.1, PLATE + 0.02, POST_R0, POST_R1, n=10, lean=(-sx * LEAN, -sz * LEAN))

    def tri(y):
        cx, cz = sx * off(y), sz * off(y)
        base = math.atan2(sz, sx)
        return [(cx + 0.12 * math.cos(base + a), y, cz + 0.12 * math.sin(base + a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]

    col_hull(b, tri(TOP), tri(PLATE))
    with b.details():
        # Cinta de ferro no pé e anel de corda logo acima
        y = TOP + 0.2
        r = POST_R0 + 0.006
        AD.lathe(b, S.BRONZE, x_axis, z_axis, [(r, y - 0.06), (r + 0.008, y - 0.045), (r + 0.008, y), (r, y + 0.01)],
                 n=10, base=(-sx * LEAN, -sz * LEAN))
        for dy in (0.12, 0.16):
            pts = [(sx * off(y + dy) + (r + 0.012) * math.cos(a), y + dy, sz * off(y + dy) + (r + 0.012) * math.sin(a))
                   for a in (2 * math.pi * k / 8 for k in range(9))]
            AD.rope(b, S.THATCH, pts, 0.015, n=4)


def girts(b, top, reach=None, w=0.12, mat=S.WOOD):
    """Anel de travessas com o topo em `top`. `reach`: pontas passando dos pilares (balanço)."""
    o = off(top - GIRT / 2)
    r = reach or o + 0.18
    for s in (1, -1):
        b.box(mat, (-r, top - GIRT, s * o - w / 2), (r, top, s * o + w / 2), along='x')
        b.box(mat, (s * o - w / 2, top - GIRT, -r), (s * o + w / 2, top, r), along='z')


def lash(b, c, da, db, turns=2, r=0.014):
    """Amarra de corda em X no cruzamento de duas tábuas (direções `da` e `db`, centro `c`)."""
    c, da, db = Vector(c), Vector(da).normalized(), Vector(db).normalized()
    n = da.cross(db).normalized()
    cos_t = max(-0.99, min(0.99, da.dot(db)))
    side = 0.1 / math.sqrt(1 - cos_t * cos_t)
    half_a = side * math.cos(math.acos(cos_t) / 2)
    half_b = side * math.sin(math.acos(cos_t) / 2)
    bis_a, bis_b = (da + db).normalized(), (da - db).normalized()
    for e, f, reach in ((bis_a, bis_b, half_a), (bis_b, bis_a, half_b)):
        for k in range(turns):
            shift = f * (k - (turns - 1) / 2) * 0.026
            pts = []
            for i in range(9):
                t = 2 * math.pi * i / 8 + math.pi / 8
                cu, sn = math.cos(t), math.sin(t)
                pts.append(c + shift + e * ((reach + 0.02) * math.copysign(abs(cu) ** 0.5, cu))
                           + n * (0.08 * math.copysign(abs(sn) ** 0.5, sn)))
            AD.rope(b, S.THATCH, pts, r, n=4)


def x_braces(b, y0, y1):
    """Cruzetas em X nas quatro faces, entre dois anéis de travessas, amarradas no meio."""
    o0, o1 = off(y0), off(y1)
    t = o0 / (o0 + o1)
    ym, om = y0 + t * (y1 - y0), o0 + t * (o1 - o0)
    for s in (1, -1):
        for k, (ua, ub) in enumerate(((-1, 1), (1, -1))):
            p0, p1 = s * (o0 + 0.07 * k - 0.035), s * (o1 + 0.07 * k - 0.035)
            b.beam(S.WOOD, (ua * o0, y0, p0), (ub * o1, y1, p1), 0.06, 0.11, ends=False)
            b.beam(S.WOOD, (p0, y0, ua * o0), (p1, y1, ub * o1), 0.06, 0.11, ends=False)
        with b.details():
            dy, dn = y1 - y0, s * (o1 - o0)
            lash(b, (0, ym, s * om), (o0 + o1, dy, dn), (-(o0 + o1), dy, dn))
            lash(b, (s * om, ym, 0), (dn, dy, o0 + o1), (dn, dy, -(o0 + o1)))


def knee_braces(b, y0, y1, run=0.62):
    """Mãos-francesas nos cantos do primeiro andar (as faces ficam livres para passar)."""
    o0, o1 = off(y0), off(y1)
    for s in (1, -1):
        for u in (1, -1):
            b.beam(S.WOOD, (u * o0, y0, s * o0), (u * (o1 - run), y1, s * o1), 0.07, 0.1, ends=False)
            b.beam(S.WOOD, (s * o0, y0, u * o0), (s * o1, y1, u * (o1 - run)), 0.07, 0.1, ends=False)


def deck_struts(b, y0, y1, reach):
    """Escoras dos pilares até as pontas das travessas que seguram o balanço da plataforma."""
    o0, o1 = off(y0), off(y1)
    for s in (1, -1):
        for u in (1, -1):
            b.beam(S.WOOD, (u * o0, y0, s * o0), (u * reach, y1, s * o1), 0.07, 0.09, ends=False)
            b.beam(S.WOOD, (s * o0, y0, u * o0), (s * o1, y1, u * reach), 0.07, 0.09, ends=False)


def railing(b, runs, posts, y):
    """
    Guarda-corpo: pilaretes com tampa, corrimão chanfrado, vara no meio e saia de tábuas por fora.
    `runs`: [((ax, az), (bx, bz), (ix, iz))], com um ponto (ix, iz) do lado de dentro (onde a Nagi
    anda). Colisão: prisma de planta triangular por trecho, com a face plana para dentro.
    """
    for x, z in posts:
        AD.column(b, S.WOOD, x, z, y, y + RAIL_H + 0.05, 0.055, n=8)
        with b.details():
            AD.lathe(b, S.DARK, x, z, [(0.07, y + RAIL_H + 0.05), (0.075, y + RAIL_H + 0.08), (0.0, y + RAIL_H + 0.15)],
                     n=8, caps='y', sharp=(1,))
    for (ax, az), (bx, bz), (ix, iz) in runs:
        AD.chamfer_beam(b, S.WOOD, (ax, y + RAIL_H, az), (bx, y + RAIL_H, bz), 0.09, 0.07)
        AD.rope(b, S.WOOD, [(ax, y + RAIL_H * 0.5, az), (bx, y + RAIL_H * 0.5, bz)], 0.028, n=6)
        d = Vector((bx - ax, 0, bz - az)).normalized()
        nrm = Vector((d.z, 0, -d.x))
        mid = Vector(((ax + bx) / 2, 0, (az + bz) / 2))
        if nrm.dot(mid - Vector((ix, 0, iz))) < 0:
            nrm = -nrm
        # Saia de tábuas (koshiita), do lado de fora dos pilaretes
        a = Vector((ax, 0, az)) + nrm * 0.075 - d * 0.04
        c = Vector((bx, 0, bz)) + nrm * 0.075 + d * 0.04
        lo, hi = a - nrm * 0.012, c + nrm * 0.012
        b.box(S.WOOD, (min(lo.x, hi.x), y - 0.12, min(lo.z, hi.z)), (max(lo.x, hi.x), y + 0.42, max(lo.z, hi.z)),
              along='y', faces='xXzZY')
        with b.details():
            # Ripas de mata-junta na saia
            L = (c - a).length
            for k in range(1, max(2, int(L / 0.45))):
                p = a.lerp(c, k / max(2, int(L / 0.45))) + nrm * 0.012
                q = p + nrm * 0.02
                lo2 = (min(p.x, q.x) - abs(d.x) * 0.025, y - 0.1, min(p.z, q.z) - abs(d.z) * 0.025)
                hi2 = (max(p.x, q.x) + abs(d.x) * 0.025, y + 0.4, max(p.z, q.z) + abs(d.z) * 0.025)
                b.box(S.DARK, lo2, hi2, along='y', faces='xXzZY')
        n6 = nrm * 0.06
        b.col_prism([(ax - n6.x, az - n6.z), (bx - n6.x, bz - n6.z), (mid.x + n6.x, mid.z + n6.z)], y, y + RAIL_H)


def ladder(b, y):
    """
    Escada de mão de varas roliças guardada deitada debaixo do balanço leste da plataforma,
    pendurada por cordas no piso. Só enfeite, sem colisão: fica onde a Nagi não anda (o patamar é
    do outro lado e o topo da base, 4 m abaixo).
    """
    x0, x1 = LAD_X - LAD_HALF, LAD_X + LAD_HALF
    for x in (x0, x1):
        AD.rope(b, S.WOOD, [(x, y, -LAD_LEN / 2), (x, y, LAD_LEN / 2)], 0.04, n=6, caps=True)
    n = round(LAD_LEN / 0.4)
    for k in range(1, n):
        z = -LAD_LEN / 2 + LAD_LEN * k / n
        AD.rope(b, S.WOOD, [(x0 - 0.05, y + 0.005, z), (x1 + 0.05, y + 0.005, z)], 0.024, n=5, caps=True)
    floor = DECK - 0.12
    for z in (-0.62, 0.62):                    # duas lingadas de corda até o piso
        for x in (x0, x1):
            AD.rope(b, S.THATCH, [(x, y - 0.045, z), (x, floor, z)], 0.013, n=4)
        AD.rope(b, S.THATCH, [(x0 - 0.02, y - 0.05, z), (x1 + 0.02, y - 0.05, z)], 0.013, n=4)


def alarm_bell(b, y_arm):
    """
    Sino de alarme (hanshō) num braço preso por fora da borda da frente da plataforma, à direita:
    montante encostado na saia, o braço saindo para a frente com a mão-francesa, o sino e o malho.
    Tudo por fora do guarda-corpo, fora de onde a Nagi anda.
    """
    zp = HALF + 0.11
    y0 = DECK - 0.45
    AD.chamfer_beam(b, S.DARK, (BELL_X, y0, zp), (BELL_X, y_arm + 0.06, zp), 0.08, 0.08)
    AD.chamfer_beam(b, S.DARK, (BELL_X, y_arm, zp - 0.04), (BELL_X, y_arm, BELL_Z + 0.12), 0.07, 0.09)
    yb = y_arm - 0.125
    AD.lathe(b, S.BRONZE, BELL_X, BELL_Z,
             [(0.0, yb), (0.035, yb - 0.005), (0.06, yb - 0.03), (0.1, yb - 0.06), (0.115, yb - 0.16),
              (0.12, yb - 0.26), (0.135, yb - 0.3), (0.135, yb - 0.32), (0.11, yb - 0.32)],
             n=12, sharp=(3, 6, 7))
    with b.details():
        b.beam(S.DARK, (BELL_X, y_arm - 0.42, zp), (BELL_X, y_arm - 0.02, zp + 0.3), 0.05, 0.06)
        for yy in (DECK - 0.05, DECK + RAIL_H - 0.05):
            AD.rope(b, S.THATCH, [(BELL_X + 0.06 * math.cos(a), yy, zp + 0.06 * math.sin(a))
                                  for a in (2 * math.pi * k / 8 for k in range(9))], 0.013, n=4)
        top = y_arm - 0.045
        b.box(S.BRONZE, (BELL_X - 0.01, top - 0.08, BELL_Z - 0.01), (BELL_X + 0.01, top, BELL_Z + 0.01), faces='xXzZ')
        for yy in (yb - 0.11, yb - 0.21):
            AD.lathe(b, S.BRONZE, BELL_X, BELL_Z, [(0.112, yy), (0.126, yy + 0.008), (0.126, yy + 0.022), (0.112, yy + 0.03)],
                     n=12, sharp=(1, 2))
        mx, mz = BELL_X - 0.17, BELL_Z + 0.08
        b.box(S.THATCH, (mx - 0.006, y_arm - 0.3, mz - 0.006), (mx + 0.006, y_arm - 0.04, mz + 0.006), faces='xXzZ')
        AD.rope(b, S.WOOD, [(mx, y_arm - 0.3, mz), (mx, y_arm - 0.62, mz)], 0.018, n=5, caps=True)
        AD.rope(b, S.DARK, [(mx - 0.08, y_arm - 0.66, mz), (mx + 0.08, y_arm - 0.66, mz)], 0.045, n=6, caps=True)


def flag(b, x, y_top, z, w=0.92, h=0.6):
    """
    Bandeirola de pano índigo no mastro, ondulando para +x, dos dois lados, com o sinal da vigia de
    Iwane em papel claro: uma montanha de dois picos (o menor à esquerda) sobre um traço de pincel.
    """
    nu, nv = 6, 2

    def wave(u):
        return 0.07 * math.sin(math.pi * 1.6 * u / w) * (u / w)

    def P(i, j, side):
        u, v = w * i / nu, h * j / nv
        return (x + 0.03 + u, y_top - h + v - 0.05 * (u / w), z + wave(u) + side * 0.003)

    for side in (1, -1):
        Pm = [[P(i, j, side) for j in range(nv + 1)] for i in range(nu + 1)]
        UV = [[(w * i / nu / T, h * j / nv / T) for j in range(nv + 1)] for i in range(nu + 1)]
        AD.grid(b, S.CLOTH, Pm, UV, inside=(x + w / 2, y_top - h / 2, z - side * 2))

        def at(u, v, lift=0.01):
            # ponto do pano em (u, v) (metros a partir do canto de baixo junto ao mastro)
            return (x + 0.03 + u, y_top - h + v - 0.05 * (u / w), z + wave(u) + side * lift)

        def tri(a, c, d, n=3):
            # triângulo (u, v) do desenho, subdividido para acompanhar a onda do pano
            def P(i, j):
                k = n - i - j
                return (a[0] * k / n + c[0] * i / n + d[0] * j / n, a[1] * k / n + c[1] * i / n + d[1] * j / n)

            for i in range(n):
                for j in range(n - i):
                    b.quad(S.PAPER, [at(*P(i, j)), at(*P(i + 1, j)), at(*P(i, j + 1))], out=(0, 0, side))
                    if i + j < n - 1:
                        b.quad(S.PAPER, [at(*P(i + 1, j)), at(*P(i + 1, j + 1)), at(*P(i, j + 1))], out=(0, 0, side))

        cu, by = w * 0.5, h * 0.3
        # Montanha: silhueta de dois picos (o menor à esquerda) em leque a partir do meio da base
        sil = [(-0.25, 0.0), (-0.12, 0.17), (-0.05, 0.12), (0.06, 0.3), (0.25, 0.0)]
        for (u0, v0), (u1, v1) in zip(sil, sil[1:]):
            tri((cu, by), (cu + u0, by + v0), (cu + u1, by + v1), n=2 if v0 + v1 < 0.3 else 3)
        # Traço de pincel embaixo, mais grosso à esquerda, em trechos que acompanham o pano
        y_line = by - 0.075
        for k in range(6):
            ua, ub = -0.3 + 0.1 * k, -0.2 + 0.1 * k
            ta, tb = (ua + 0.3) / 0.6, (ub + 0.3) / 0.6
            b.quad(S.PAPER, [at(cu + ua, y_line - 0.028 + 0.014 * ta), at(cu + ub, y_line - 0.028 + 0.014 * tb),
                             at(cu + ub, y_line + 0.03 - 0.018 * tb), at(cu + ua, y_line + 0.03 - 0.018 * ta)],
                   out=(0, 0, side))


def roof_stones(b, roof, p, rng):
    """
    Pedras por cima das tábuas do telhado, encostadas em varas roliças deitadas ao longo das águas
    (o telhado de tábua com pedras de Iwane).
    """
    ez = p + ROOF_OVER
    ex = p + ROOF_OVER
    eave = roof['eave_y']
    tan_p = math.tan(math.radians(22))

    def surf(z):
        return eave + tan_p * (ez - abs(z)) + 0.035    # topo das ripas

    for sgn in (1, -1):
        for frac in (0.3, 0.68):
            zr = sgn * ez * (1 - frac)          # posição da vara, medida do beiral para dentro
            yv = surf(zr) + 0.05
            AD.rope(b, S.WOOD, [(-ex + 0.12, yv, zr), (ex - 0.12, yv, zr)], 0.05, n=6, caps=True)
            xs = [-ex + 0.35 + (2 * ex - 0.7) * k / 5 for k in range(6)]
            for xk in xs:
                xx = xk + rng.uniform(-0.12, 0.12)
                r = rng.uniform(0.13, 0.18)
                hh = rng.uniform(0.15, 0.2)
                zz = zr - sgn * (0.05 + r * 0.85)   # encostada na vara, do lado de cima
                pebble(b, S.GRANITE, (xx, surf(zz) + hh * 0.3, zz), r, hh, rng)
        with b.details():
            # Amarras das varas nos caibros das empenas
            for sx in (1, -1):
                for frac in (0.3, 0.68):
                    zr = sgn * ez * (1 - frac)
                    yv = surf(zr) + 0.05
                    AD.rope(b, S.THATCH, ring((sx * (ex - 0.3), yv, zr), 0.065, n=6, axis='x'), 0.012, n=4)


def build():
    b = Building('canyon-tower')
    rng = random.Random(41)

    # --- base de pedra seca, degrau e escada de enfeite ---
    stone_base(b, rng)
    stone_step(b, rng)

    # --- estrutura de madeira ---
    for sx in (1, -1):
        for sz in (1, -1):
            post(b, sx, sz)
    floor2, floor3 = L2 - 0.08, DECK - 0.1      # face de baixo das tábuas
    girts(b, floor2)
    girts(b, floor3, reach=HALF)
    knee_braces(b, TOP + 1.05, floor2 - GIRT)
    x_braces(b, floor2, floor3 - GIRT)
    deck_struts(b, floor3 - 0.8, floor3 - GIRT / 2, HALF - 0.08)
    ladder(b, floor3 - 0.62)

    # --- patamar: metade oeste; borda agarrável em x = 0 ---
    o = off(L2) + 0.06
    b.box(S.WOOD, (-o, floor2, -o), (0, L2, o), along='x')
    b.box(S.DARK, (-0.07, floor2 - 0.24, -o), (0.07, floor2, o), along='z', faces='xXyzZ')
    b.col_box((-o, L2 - GRAB, -o), (0, L2, o))      # 0,6: sobram 2,0 m para passar por baixo

    # --- plataforma em L: o canto da frente à esquerda é o alçapão por onde se chega ---
    b.box(S.WOOD, (0, floor3, -HALF), (HALF, DECK, HALF), along='x')
    b.box(S.WOOD, (-HALF, floor3, -HALF), (0, DECK, NOTCH_Z), along='x', faces='xyYzZ')
    b.box(S.DARK, (-0.07, floor3 - 0.24, -HALF), (0.07, floor3, HALF), along='z', faces='xXyzZ')
    b.box(S.DARK, (-HALF, floor3 - 0.24, NOTCH_Z - 0.07), (-0.07, floor3, NOTCH_Z + 0.07), along='x', faces='xzZy')
    # Tábua de borda escura em volta do piso e vigas de borda sob o guarda-corpo do alçapão
    e = HALF + 0.03
    for lo, hi, along in (((-e, floor3 - 0.04, -e), (e, DECK + 0.005, -HALF), 'x'),
                          ((HALF, floor3 - 0.04, -e), (e, DECK + 0.005, e), 'z'),
                          ((0, floor3 - 0.04, HALF), (e, DECK + 0.005, e), 'x'),
                          ((-e, floor3 - 0.04, -e), (-HALF, DECK + 0.005, NOTCH_Z), 'z')):
        b.box(S.DARK, lo, hi, along=along, faces='xXzZyY')
    b.box(S.DARK, (-e, floor3 - 0.1, HALF - 0.12), (0, DECK + 0.005, e), along='x', faces='xXzZyY')
    b.box(S.DARK, (-e, floor3 - 0.1, NOTCH_Z), (-HALF + 0.12, DECK + 0.005, HALF), along='z', faces='xXzZyY')
    b.col_box((0, DECK - GRAB, -HALF), (HALF, DECK, HALF))
    b.col_box((-HALF, DECK - GRAB, -HALF), (0, DECK, NOTCH_Z))

    r = HALF - 0.06
    zr = NOTCH_Z - 0.07
    railing(b, y=DECK, runs=[
        ((-r, -r), (-r, r), (0, 0)), ((-r, r), (r, r), (0, 0)), ((r, r), (r, -r), (0, 0)), ((r, -r), (-r, -r), (0, 0)),
        ((-r, zr), (-0.06, zr), (-0.8, -1.0)),          # borda de trás do alçapão
    ], posts=[(-r, -r), (-r, zr), (-r, r), (0, r), (r, r), (r, 0), (r, -r), (0, -r), (-0.06, zr)])

    # --- telhado de tábuas em duas águas com pedras, sobre os pilares ---
    p = off(PLATE)
    for s in (1, -1):
        b.box(S.WOOD, (-p - 0.2, PLATE - GIRT, s * p - 0.07), (p + 0.2, PLATE, s * p + 0.07), along='x', faces='xXzZy')
        b.box(S.WOOD, (s * p - 0.07, PLATE - GIRT, -p - 0.2), (s * p + 0.07, PLATE, p + 0.2), along='z', faces='xXzZy')
    b.quad(S.WOOD, [(-p, PLATE - 0.01, -p), (p, PLATE - 0.01, -p), (p, PLATE - 0.01, p), (-p, PLATE - 0.01, p)],
           out=(0, -1, 0))   # forro: de baixo não se vê o céu
    roof = b.roof((-p, -p, p, p), PLATE, S.ROOF_BOARD, hip=0.0, axis='x', overhang=ROOF_OVER, verge=ROOF_OVER,
                  gable_mat=S.WOOD, col=False, detail=True)
    ex, ez = roof['half']
    ridge = roof['eave_y'] + math.tan(math.radians(22)) * ez
    # Colisão do telhado: uma cunha do beiral à cumeeira (acima da cabeça de quem está na plataforma)
    start = len(b.col.faces)
    ey = roof['eave_y']
    corners = [Vector((-ex, ey, -ez)), Vector((ex, ey, -ez)), Vector((ex, ey, ez)), Vector((-ex, ey, ez))]
    rl, rr = Vector((-ex, ridge, 0)), Vector((ex, ridge, 0))
    zero = [(0, 0)] * 4
    _emit(b.col, [corners[2], corners[3], rl, rr], zero, (0, 1, 1))
    _emit(b.col, [corners[0], corners[1], rr, rl], zero, (0, 1, -1))
    _emit(b.col, [corners[1], corners[2], rr], zero[:3], (1, 0, 0))
    _emit(b.col, [corners[3], corners[0], rl], zero[:3], (-1, 0, 0))
    _emit(b.col, corners, zero, (0, -1, 0))
    b._solid(start)
    roof_stones(b, roof, p, rng)

    # --- mastro de bambu com a bandeirola, na cumeeira ---
    top = roof['ridge_y']
    mast = top + 1.7
    AD.column(b, S.BAMBOO, MAST_X, 0, top - 0.1, mast, 0.032, 0.024, n=6)
    with b.details():
        for k in range(4):
            yy = top + 0.35 + 0.32 * k
            AD.lathe(b, S.BAMBOO, MAST_X, 0, [(0.03, yy - 0.01), (0.035, yy), (0.03, yy + 0.01)], n=6)
        AD.lathe(b, S.DARK, MAST_X, 0, [(0.032, mast), (0.042, mast + 0.03), (0.0, mast + 0.09)], n=6, caps='y')
        AD.rope(b, S.THATCH, ring((MAST_X, top + 0.02, 0), 0.06, n=6), 0.014, n=4)
        AD.rope(b, S.THATCH, ring((MAST_X, top + 0.07, 0), 0.06, n=6), 0.014, n=4)
    flag(b, MAST_X, mast - 0.06, 0.0)

    # --- sino de alarme por fora do guarda-corpo da frente ---
    alarm_bell(b, roof['eave_y'] - 0.32)
    return b


CLOSE = [
    ('top', dict(az=-30, el=8, center=(0.0, 10.6, 1.0), size=4.6)),
    ('frame', dict(az=30, el=10, center=(0.0, 6.8, 0.8), size=4.4)),
    ('base', dict(az=30, el=12, center=(0.4, 2.2, 2.0), size=5.6)),
    ('step', dict(az=10, el=6, center=(0.75, 1.4, 3.0), size=3.0)),
    ('roof', dict(az=20, el=35, center=(0.0, 12.0, 0.0), size=4.6)),
    ('flag', dict(az=-10, el=6, center=(MAST_X + 0.5, 13.4, 0.0), size=1.6)),
    ('ladder', dict(az=60, el=-4, center=(1.5, 8.7, 0.0), size=3.4)),
]

if __name__ == '__main__':
    finish(build(), budget=13000, closeups=CLOSE)
