"""
Casa de lavrador de Iwane, o planalto seco de terra: substitui as casas de palha de Minasoko nas
vilas de Iwane. Duas peças no mesmo .glb, cada uma com a origem no centro da própria base:

  stone-house       casa térrea de 4 x 3 vãos (7,3 x 5,5 m de paredes), cumeeira ao longo de x.
                    Até 1,2 m as paredes são de pedra seca (lascas claras empilhadas sem argamassa,
                    em talude, com as pedras de canto travadas); dali para cima, pilares e frechais
                    de madeira desbotada com barro entre eles. Telhado de tábuas de duas águas, pouco
                    inclinado (18 graus), do jeito de Iwane: três fileiras de varas atravessadas em
                    cada água segurando as tábuas, com pedras chatas encostadas nelas (ishioki-yane),
                    um tronco na cumeeira e pedras soltas aqui e ali. Na frente (+z), a porta de
                    correr de tábuas aberta sobre uma soleira de pedra, debaixo de um alpendre de
                    tábuas em mãos-francesas, e uma janelinha de grade. Dentro: chão de terra batida
                    (doma) à direita com o fogão de barro (kamado), e o assoalho de tábuas (itanoma)
                    à esquerda, com a pedra de degrau e o fogo de chão (irori) com o gancho e a chaleira.
                    Em volta: feixes de capim seco encostados na parede, o pilão de pedra com a mão
                    de pilão, dois cestos e a lenha empilhada na empena da esquerda.
  stone-house-yard  muro baixo de pedra seca em L (4 x 3 m, 0,9 m de altura, em talude, com as pedras
                    de cima atravessadas) e um varal de bambu (hasa) com feixes de capim secando.

Jogo: a Nagi entra pela porta (vão livre de 1,66 m de largura e ~2,3 m de altura), anda no chão de
terra até a parede do fundo e sobe no assoalho (0,32 m) pela pedra de degrau. As paredes seguram
(a colisão de cada pano vai do chão ao frechal, na espessura da pedra). Do chão, ela se pendura no
beiral da frente ou do fundo (aba de colisão a ~2,8 m), sobe e anda até a cumeeira; também se
pendura na beira do alpendre (2,33 m), sobe nele e dali pula para o telhado. O pilão com os cestos,
o fogão, o gancho do irori e a lenha são sólidos; os feixes de capim vão junto com a colisão do pano
da frente à esquerda da porta. A pedra de degrau do assoalho é uma rampa de colisão (debaixo da aba
do beiral, que faz de teto a 2,34 m, ela não sobe 0,32 m num passo só).
No quintal, o muro é baixo (0,9 m): ela não passa andando, mas pula por cima (ou sobe nele). O varal
é sólido até 1,6 m (os feixes descem quase até o chão), abaixo da altura em que ela se pendura.

Rodar:  blender -b -P tools/blender/build-stone-house.py   (ou: npm run assets:build -- stone-house)
Gera:   assets-src/stone-house.blend, frontend/public/assets/models/stone-house.glb,
        docs/previews/stone-house.png (e os closes stone-house-*.png)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = {'stone-house': 7000, 'stone-house-yard': 3000}

# ---------- casa ----------
NX, NZ = 4, 3
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade da linha das paredes
STONE_H = 1.2                      # topo da pedra seca
D_IN = 0.22                        # face de dentro da pedra (para dentro da linha da parede)
D_OUT0, D_OUT1 = 0.27, 0.2         # face de fora da pedra no pé e no topo (talude)
SILL = 0.12                        # soleira de madeira (dodai) sobre a pedra
PLATE = 2.8                        # topo do frechal: a aba de colisão do beiral fica a ~2,79 m
KETA = 0.18                        # altura do frechal
TW = 0.05                          # meia espessura do pano de barro
DOOR_X = 0.83                      # meia largura do vão livre da porta
JAMB = 0.91                        # eixo dos pilares da porta
LINTEL = 2.25                      # face de baixo da verga
SOLE = 0.05                        # topo da soleira de pedra (rente ao chão)
FLOOR = 0.32                       # assoalho (itanoma)
FLOOR_X = -JAMB                    # borda do assoalho (para +x fica o chão de terra)
PITCH = math.radians(18)
OVER = 0.8                         # beiral das águas (frente e fundo)
VERGE = 0.55                       # beiral das empenas
ROOF = dict(S.ROOF_BOARD, pitch=PITCH, overhang=OVER, verge=VERGE, thickness=0.1, ridge=(0.32, 0.1), ridge_mat=S.WOOD,
            rafter=(0.07, 0.08, 0.62))
EZ, EX = Z1 + OVER, X1 + VERGE     # meias medidas do telhado
WIN = (2.96, 0.36, 1.5, 1.98)      # janelinha da frente: centro x, meia largura, peitoril, verga
CANOPY = (1.3, Z1 + 0.1, Z1 + 1.75)  # alpendre: meia largura, de onde sai e até onde vai (z)
CANOPY_COL = (2.2, 2.33)           # laje de colisão do alpendre (fora do beiral)
WOOD_X = X1 + D_OUT0 + 0.5         # fundo da lenha na empena da esquerda
DOOR_RAIL = (2.23, 2.31)           # trilho de cima da porta de correr (por fora, na frente da pedra)
STONE_UV = (0.46, 0.5)             # canto do retângulo de uma pedra só dentro de arch-drystone (pedras soltas)

FRONT_POSTS = [-X1, -(X1 + JAMB) / 2, -JAMB, JAMB, (X1 + JAMB) / 2, X1]
BACK_POSTS = [-X1 + 2 * X1 * i / NX for i in range(NX + 1)]
SIDE_POSTS = [-Z1 + 2 * Z1 * i / NZ for i in range(NZ + 1)]


def roof_top(z):
    """Altura da face de cima das águas a `z` (mesma conta de Building.roof, sem curva)."""
    eave_y = PLATE + ROOF['thickness'] - math.tan(PITCH) * OVER
    return eave_y + math.tan(PITCH) * (EZ - abs(z))


# =================== auxiliares ===================
def flat_stone(b, rng, x, z, ground, mat=S.DRYSTONE, size=1.0, flat=1.0):
    """
    Pedra chata e arredondada: tronco de seis lados, torto, com a base acompanhando `ground(x, z)`
    (o telhado ou o chão). A textura vem de dentro de uma pedra só de `arch-drystone` (sem as
    juntas da fiada). `flat` achata.
    """
    n = 6
    rx, rz = rng.uniform(0.15, 0.2) * size, rng.uniform(0.12, 0.17) * size
    h = rng.uniform(0.07, 0.11) * size * flat
    yaw = rng.uniform(0, math.pi)
    c, s = math.cos(yaw), math.sin(yaw)
    k_top = rng.uniform(0.62, 0.76)
    ox, oz = rng.uniform(-0.03, 0.03) * size, rng.uniform(-0.03, 0.03) * size
    du, dv = STONE_UV[0] + rng.uniform(0, 0.03), STONE_UV[1] + rng.uniform(0, 0.03)

    def at(j, k, dx=0.0, dz=0.0):
        a = 2 * math.pi * j / n
        px, pz = math.cos(a) * rx * k * jit[j] + dx, math.sin(a) * rz * k * jit[j] + dz
        return x + px * c - pz * s, z + px * s + pz * c

    jit = [rng.uniform(0.85, 1.1) for _ in range(n)]
    base = [(px, ground(px, pz) - 0.02, pz) for px, pz in (at(j, 1.0) for j in range(n))]
    top_y = max(p[1] for p in base) + h
    tilt = [rng.uniform(-0.012, 0.012) for _ in range(n)]
    top = [(px, top_y + tilt[j], pz) for j, (px, pz) in enumerate(at(j, k_top, ox, oz) for j in range(n))]
    span = 0.09
    for j in range(n):
        i2 = (j + 1) % n
        mid = ((base[j][0] + base[i2][0]) / 2 - x, 0.35, (base[j][2] + base[i2][2]) / 2 - z)
        uv = [(du + span * j / n, dv), (du + span * (j + 1) / n, dv), (du + span * (j + 1) / n, dv + 0.025),
              (du + span * j / n, dv + 0.025)]
        b.quad(mat, [base[j], base[i2], top[i2], top[j]], uv, out=mid)
    b.quad(mat, top, [(du + 0.045 + 0.04 * math.cos(2 * math.pi * j / n), dv + 0.05 + 0.035 * math.sin(2 * math.pi * j / n))
                      for j in range(n)], (0, 1, 0))


def pole(b, mat, a, c, r, r1=None, n=6, caps=True):
    """Vara roliça (tubo) de `a` a `c`, de raio r afinando para r1."""
    AD.rope(b, mat, [Vector(a), Vector(c)], [r, r if r1 is None else r1], n=n, caps=caps)


def sheaf(b, x, z, h, r=0.11, lean=(0.0, 0.0), n=6):
    """Feixe de capim seco de pé: pé aberto, cintura amarrada e a ponta de novo aberta, inclinado `lean`."""
    prof = [(r * 1.15, 0.0), (r * 0.92, h * 0.18), (r * 0.62, h * 0.3), (r * 0.78, h * 0.4), (r * 0.86, h * 0.68),
            (r * 0.62, h * 0.88), (r * 0.18, h)]
    AD.lathe(b, S.THATCH, x, z, prof, n=n, base=lean, caps='')
    y = h * 0.3   # amarrilho de palha torcida
    AD.lathe(b, S.DARK, x, z, [(r * 0.66, y - 0.03), (r * 0.66, y + 0.03)], n=n, base=lean)


def basket(b, x, z, r0, r1, h, mat=S.BAMBOO, n=8, rim=S.DARK):
    """Cesto trançado: parede por fora, por dentro e o fundo, com o aro de cima."""
    AD.lathe(b, mat, x, z, [(r0, 0.0), (r1 * 0.97, h * 0.8), (r1, h)], n=n)
    inner = [(r1 * 0.92, h), (r1 * 0.88, h * 0.8), (r0 * 0.9, 0.04)]
    first = len(b.mb(mat).faces)
    AD.lathe(b, mat, x, z, inner, n=n)
    mb = b.mb(mat)
    for i in range(first, len(mb.faces)):   # parede de dentro: as faces olham para o eixo
        mb.faces[i] = tuple(reversed(mb.faces[i]))
        mb.uvs[i] = list(reversed(mb.uvs[i]))
    AD.lathe(b, mat, x, z, [(r0 * 0.9, 0.04), (0.0, 0.041)], n=n, smooth=False)
    AD.lathe(b, rim, x, z, [(r1 * 1.03, h - 0.03), (r1 * 1.03, h + 0.015), (r1 * 0.9, h + 0.015)], n=n, sharp=(1,))


# =================== paredes ===================
def stone_run(b, axis, line, u0, u1, out, ends=(True, True)):
    """
    Pano de pedra seca ao longo de `axis` ('x' ou 'z'), na linha de parede `line` (z ou x fixo), de
    u0 a u1. `out`: sinal do lado de fora. Face de fora em talude (D_OUT0 no pé, D_OUT1 no topo),
    face de dentro de pé, topo plano. `ends`: desenha as cabeceiras (em talude também, para o canto
    fechar com o pano do lado).
    """
    def P(u, y, d):
        w = line + out * d
        return Vector((u, y, w)) if axis == 'x' else Vector((w, y, u))

    o = Vector((0, 0, out)) if axis == 'x' else Vector((out, 0, 0))
    b.quad(S.DRYSTONE, [P(u0, 0, D_OUT0), P(u1, 0, D_OUT0), P(u1, STONE_H, D_OUT1), P(u0, STONE_H, D_OUT1)],
           out=o + UP * 0.2)
    b.quad(S.DRYSTONE, [P(u0, 0, -D_IN), P(u1, 0, -D_IN), P(u1, STONE_H, -D_IN), P(u0, STONE_H, -D_IN)], out=-o)
    b.quad(S.DRYSTONE, [P(u0, STONE_H, -D_IN), P(u1, STONE_H, -D_IN), P(u1, STONE_H, D_OUT1), P(u0, STONE_H, D_OUT1)],
           out=UP)
    along = Vector((1, 0, 0)) if axis == 'x' else Vector((0, 0, 1))
    for u, sgn, on in ((u0, -1, ends[0]), (u1, 1, ends[1])):
        if not on:
            continue
        b.quad(S.DRYSTONE, [P(u, 0, -D_IN), P(u, 0, D_OUT0), P(u, STONE_H, D_OUT1), P(u, STONE_H, -D_IN)],
               out=along * sgn)


def corner_stones(b, rng):
    """Pedras de canto travadas (comprida e curta alternando), um pouco salientes no talude."""
    with b.details():
        for sx in (1, -1):
            for sz in (1, -1):
                y = 0.0
                k = 0
                while y < STONE_H - 0.05:
                    h = min(rng.uniform(0.3, 0.4), STONE_H - y)
                    if STONE_H - y - h < 0.15:
                        h = STONE_H - y
                    long_x = (k % 2 == 0)
                    d = D_OUT0 + (D_OUT1 - D_OUT0) * (y + h / 2) / STONE_H + 0.04
                    lx, lz = (0.62, 0.36) if long_x else (0.36, 0.62)
                    cx, cz = sx * (X1 + d), sz * (Z1 + d)
                    lo = (cx - sx * lx, y + 0.015, cz - sz * lz)
                    hi = (cx, y + h - 0.015, cz)
                    faces = ('X' if sx > 0 else 'x') + ('Z' if sz > 0 else 'z') + 'yY'
                    b.box(S.DRYSTONE, lo, hi, along='y', faces=faces)
                    y += h
                    k += 1


def through_stones(b, rng):
    """Algumas pedras de amarração com a cabeça saliente no pano (quebram a parede lisa)."""
    runs = [('x', Z1, 1, -X1 + 0.7, -JAMB - 0.3), ('x', Z1, 1, JAMB + 0.3, X1 - 0.7),
            ('x', -Z1, -1, -X1 + 0.7, X1 - 0.7), ('z', X1, 1, -Z1 + 0.7, Z1 - 0.7), ('z', -X1, -1, -Z1 + 0.7, Z1 - 0.7)]
    with b.details():
        for axis, line, out, u0, u1 in runs:
            n = max(1, int((u1 - u0) / 1.1))
            for i in range(n):
                u = u0 + (u1 - u0) * (i + rng.uniform(0.25, 0.75)) / n
                y = rng.uniform(0.25, 0.95)
                w, h = rng.uniform(0.2, 0.34), rng.uniform(0.1, 0.16)
                d = D_OUT0 + (D_OUT1 - D_OUT0) * y / STONE_H
                if axis == 'x':
                    z0 = line + out * (d - 0.02)
                    z1 = line + out * (d + 0.035)
                    b.box(S.DRYSTONE, (u - w / 2, y, min(z0, z1)), (u + w / 2, y + h, max(z0, z1)),
                          faces='xXyY' + ('Z' if out > 0 else 'z'))
                else:
                    x0 = line + out * (d - 0.02)
                    x1 = line + out * (d + 0.035)
                    b.box(S.DRYSTONE, (min(x0, x1), y, u - w / 2), (max(x0, x1), y + h, u + w / 2),
                          faces='zZyY' + ('X' if out > 0 else 'x'))


def timber_run(b, axis, line, u0, u1, out, posts, skip=None):
    """
    Parede de madeira e barro sobre a pedra: soleira (dodai), frechal (keta), pilares chanfrados e o
    barro dos dois lados, com a travessa (nuki) por fora. `skip` = (u_a, u_b): trecho do vão da porta.
    """
    def P(u, y, d):
        w = line + out * d
        return Vector((u, y, w)) if axis == 'x' else Vector((w, y, u))

    def box(mat, ua, ub, ya, yb, da, db, faces):
        p, q = P(ua, ya, da), P(ub, yb, db)
        lo = tuple(min(p[k], q[k]) for k in range(3))
        hi = tuple(max(p[k], q[k]) for k in range(3))
        b.box(mat, lo, hi, along=axis, faces=faces)

    o = Vector((0, 0, out)) if axis == 'x' else Vector((out, 0, 0))
    y0, y1 = STONE_H + SILL, PLATE - KETA
    side = 'zZ' if axis == 'x' else 'xX'
    ext = 0.0 if axis == 'z' else 0.22   # o frechal das águas passa da empena (ponta da viga)
    # soleira sobre a pedra e frechal no topo
    spans = [(u0, u1)] if skip is None else [(u0, skip[0]), (skip[1], u1)]
    for ua, ub in spans:
        box(S.WOOD, ua, ub, STONE_H, y0, -0.09, 0.09, side + 'Y')
    box(S.WOOD, u0 - ext, u1 + ext, y1, PLATE, -0.1, 0.1, side + 'yY' + ('xX' if axis == 'x' else 'zZ'))
    # barro dos dois lados (com o vão da porta)
    for ua, ub in spans:
        for d, n in ((TW, o), (-TW, -o)):
            b.quad(S.EARTH, [P(ua, y0, d), P(ub, y0, d), P(ub, y1, d), P(ua, y1, d)], out=n)
    if skip is not None:
        for d, n in ((TW, o), (-TW, -o)):
            b.quad(S.EARTH, [P(skip[0], LINTEL + 0.12, d), P(skip[1], LINTEL + 0.12, d), P(skip[1], y1, d),
                             P(skip[0], y1, d)], out=n)
    # pilares
    for u in posts:
        if skip is not None and skip[0] - 0.2 < u < skip[1] + 0.2:
            continue
        x, z = (u, line) if axis == 'x' else (line, u)
        b.post(x, z, y0, y1, size=0.16, mat=S.WOOD, col=False, shape='chamfer')
    # travessa de fora (nuki), mais escura, a meia altura do barro
    with b.details():
        yn = 2.02
        for ua, ub in spans:
            box(S.DARK, ua + 0.08, ub - 0.08, yn - 0.05, yn + 0.05, TW, TW + 0.035, ('Z' if out > 0 else 'z') + 'yY'
                if axis == 'x' else ('X' if out > 0 else 'x') + 'yY')


def walls(b, rng):
    # pedra seca: frente (dois panos, com o vão da porta), fundo e lados
    stone_run(b, 'x', Z1, -X1 - D_OUT0, -DOOR_X, 1)
    stone_run(b, 'x', Z1, DOOR_X, X1 + D_OUT0, 1)
    stone_run(b, 'x', -Z1, -X1 - D_OUT0, X1 + D_OUT0, -1)
    for sx in (1, -1):
        stone_run(b, 'z', sx * X1, -Z1 + D_IN, Z1 - D_IN, sx, ends=(False, False))
    corner_stones(b, rng)
    through_stones(b, rng)
    # madeira e barro em cima
    timber_run(b, 'x', Z1, -X1, X1, 1, FRONT_POSTS, skip=(-JAMB, JAMB))
    timber_run(b, 'x', -Z1, -X1, X1, -1, BACK_POSTS)
    for sx in (1, -1):
        timber_run(b, 'z', sx * X1, -Z1, Z1, sx, SIDE_POSTS)

    # colisão: um bloco por pano, do chão ao frechal, na espessura da pedra
    # o da esquerda da porta vai até a frente dos feixes de capim encostados nele
    b.col_box((-X1 - D_OUT0, 0, Z1 - D_IN), (-DOOR_X, PLATE, Z1 + 0.86))
    b.col_box((DOOR_X, 0, Z1 - D_IN), (X1 + D_OUT0, PLATE, Z1 + 0.37))   # com a folha da porta, aberta por fora
    b.col_box((-X1 - D_OUT0, 0, -Z1 - D_OUT0), (X1 + D_OUT0, PLATE, -Z1 + D_IN))
    b.col_box((X1 - D_IN, 0, -Z1 + D_IN), (X1 + D_OUT0, PLATE, Z1 - D_IN))
    b.col_box((-X1 - D_OUT0, 0, -Z1 + D_IN), (-X1 + D_IN, PLATE, Z1 - D_IN))


def door(b):
    """
    Porta de correr de tábuas, aberta: a folha correu para a direita por fora, pendurada no trilho
    de cima, na frente da pedra. Os dois pilares do vão, a verga, o batente na cabeceira da pedra e
    a soleira de pedra rente ao chão.
    """
    zf = Z1
    for sx in (1, -1):
        b.post(sx * JAMB, zf, SOLE, PLATE - KETA, size=0.16, mat=S.WOOD, col=False, shape='chamfer')
        b.box(S.WOOD, (sx * DOOR_X - 0.03, SOLE, zf - D_IN), (sx * DOOR_X + 0.03, STONE_H, zf + D_OUT1),
              faces=('x' if sx > 0 else 'X') + 'zZ')
    b.box(S.WOOD, (-JAMB - 0.1, LINTEL, zf - 0.1), (JAMB + 0.1, LINTEL + 0.12, zf + 0.1), along='x', faces='xXyzZ')
    # soleira de pedra (rente ao chão) e o trilho de baixo
    b.box(S.GRANITE, (-DOOR_X - 0.05, 0.0, zf - D_IN), (DOOR_X + 0.05, SOLE, zf + 0.62), faces='xXzZY')
    b.box(S.DARK, (-DOOR_X, SOLE, zf + 0.27), (2.62, SOLE + 0.02, zf + 0.38), along='x', faces='xXzZY')
    # trilho de cima, preso na parede por dois calços
    zr0, zr1 = zf + 0.28, zf + 0.37
    b.box(S.DARK, (-1.0, DOOR_RAIL[0], zr0), (2.64, DOOR_RAIL[1], zr1), along='x')
    for x in (-0.98, 2.58):
        b.box(S.DARK, (x - 0.05, DOOR_RAIL[0], zf + TW), (x + 0.05, DOOR_RAIL[1], zr0), along='z', faces='xXyY')
    # a folha: tábuas com as travessas e o puxador
    x0, x1 = DOOR_X - 0.06, DOOR_X - 0.06 + 1.74
    y0, y1 = SOLE + 0.02, DOOR_RAIL[0] - 0.01
    zl = zf + 0.305
    b.quad(S.PANELS, [(x0, y0, zl + 0.02), (x1, y0, zl + 0.02), (x1, y1, zl + 0.02), (x0, y1, zl + 0.02)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, 0, 1), rect=S.PANEL['door'])
    b.box(S.WOOD, (x0, y0, zl - 0.02), (x1, y1, zl + 0.02), along='y', faces='xXyYz')
    with b.details():
        b.box(S.BRONZE, (x0 + 0.1, 0.95, zl + 0.02), (x0 + 0.14, 1.15, zl + 0.045), faces='xXyYZ')


def window(b, cx, hw, y0, y1, line, out):
    """Janelinha de grade (na parede z = `line`, de fora para `out`): moldura, peitoril, verga e ripas de pé."""
    def Z(d):
        return line + out * d

    def zz(d0, d1):
        return min(Z(d0), Z(d1)), max(Z(d0), Z(d1))

    face = 'Z' if out > 0 else 'z'
    u0, u1 = cx - hw, cx + hw
    for d, o in ((TW + 0.004, out), (-TW - 0.004, -out)):
        b.quad(S.DARK, [(u0, y0, Z(d)), (u1, y0, Z(d)), (u1, y1, Z(d)), (u0, y1, Z(d))], out=(0, 0, o))
    fw = 0.07
    za, zb = zz(0.0, TW + 0.1)
    b.box(S.WOOD, (u0 - fw - 0.05, y0 - 0.06, za), (u1 + fw + 0.05, y0, zb), along='x', faces='xXyY' + face)
    za, zb = zz(0.0, TW + 0.07)
    b.box(S.WOOD, (u0 - fw - 0.02, y1, za), (u1 + fw + 0.02, y1 + fw, zb), along='x', faces='xXyY' + face)
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):
        b.box(S.WOOD, (ua, y0, za), (ub, y1, zb), faces='xX' + face)
    with b.details():
        bars = max(3, round(2 * hw / 0.12))
        za, zb = zz(TW + 0.02, TW + 0.064)
        for k in range(bars):
            u = u0 + 2 * hw * (k + 0.5) / bars
            b.box(S.DARK, (u - 0.022, y0, za), (u + 0.022, y1, zb), faces='xX' + face)
        za, zb = zz(TW + 0.01, TW + 0.07)
        b.box(S.WOOD, (u0, (y0 + y1) / 2 - 0.02, za), (u1, (y0 + y1) / 2 + 0.02, zb), along='x', faces='yY' + face)


def canopy(b, rng):
    """
    Alpendre de tábuas sobre a porta, em balanço: uma travessa pregada na parede, dois braços dela
    até a viga da frente, os caibros e as tábuas com ripas, a vara com duas pedras. Fica debaixo do
    beiral grande e não tem pilares no chão (o caminho da porta fica livre).
    """
    hw, za, zb = CANOPY
    ya, yb = 2.47, 2.32            # face de cima das tábuas: junto da parede e na ponta

    def top(z):
        return ya + (yb - ya) * (z - za) / (zb - za)

    zbeam = zb - 0.2
    # tábuas (em cima, embaixo, a ponta e os lados)
    b.quad(S.WOOD, [(-hw, top(za), za), (hw, top(za), za), (hw, top(zb), zb), (-hw, top(zb), zb)],
           [(-hw / T, 0), (hw / T, 0), (hw / T, (zb - za) / T), (-hw / T, (zb - za) / T)], out=(0, 1, 0.1))
    b.quad(S.WOOD, [(-hw, top(za) - 0.04, za), (hw, top(za) - 0.04, za), (hw, top(zb) - 0.04, zb),
                    (-hw, top(zb) - 0.04, zb)], out=(0, -1, 0))
    b.box(S.DARK, (-hw, top(zb) - 0.06, zb), (hw, top(zb) + 0.01, zb + 0.03), along='x', faces='xXZyY')
    for sx in (1, -1):
        x = sx * hw
        b.quad(S.WOOD, [(x, top(za) - 0.04, za), (x, top(zb) - 0.04, zb), (x, top(zb), zb), (x, top(za), za)],
               out=(sx, 0, 0))
    # viga da frente, travessa na parede e os dois braços
    b.box(S.WOOD, (-hw + 0.06, CANOPY_COL[0], zbeam - 0.06), (hw - 0.06, top(zbeam) - 0.04, zbeam + 0.06), along='x',
          faces='xXyzZ')
    b.box(S.WOOD, (-hw - 0.05, 2.34, Z1 + TW), (hw + 0.05, 2.44, Z1 + TW + 0.09), along='x', faces='xXyYZ')
    for sx in (1, -1):
        x = sx * (hw - 0.12)
        b.beam(S.WOOD, (x, 2.39, Z1 + TW + 0.05), (x, CANOPY_COL[0] + 0.05, zbeam), 0.08, 0.08)
        # cunha debaixo do braço, junto da parede
        b.box(S.WOOD, (x - 0.035, 2.2, Z1 + TW), (x + 0.035, 2.34, Z1 + TW + 0.2), along='z', faces='xXyZ')
    with b.details():
        # caibros debaixo das tábuas
        for k in range(5):
            x = -hw + 0.12 + (2 * hw - 0.24) * k / 4
            b.beam(S.WOOD, (x, top(za) - 0.075, za + 0.02), (x, top(zb) - 0.075, zb - 0.04), 0.05, 0.07)
        # ripas sobre as tábuas e a vara com duas pedras
        for k in range(6):
            x = -hw + 0.1 + (2 * hw - 0.2) * k / 5
            pole(b, S.DARK, (x, top(za) + 0.015, za + 0.05), (x, top(zb) + 0.015, zb - 0.02), 0.022, n=4, caps=False)
    zp = za + (zb - za) * 0.55
    pole(b, S.WOOD, (-hw + 0.05, top(zp) + 0.07, zp), (hw - 0.05, top(zp) + 0.07, zp), 0.045, n=6)
    for x in (-0.6, 0.45):
        flat_stone(b, rng, x, zp + 0.2, lambda px, pz: top(pz) + 0.02, size=0.9)
    b.col_box((-hw, CANOPY_COL[0], EZ), (hw, CANOPY_COL[1], zb + 0.03))


# =================== telhado ===================
def roof(b, rng):
    rect = (-X1, -Z1, X1, Z1)
    info = b.roof(rect, PLATE, ROOF, hip=0.0, axis='x', gable_mat=S.WOOD, detail=True)
    th = ROOF['thickness']

    # tronco na cumeeira, com três pedras
    ridge_top = info['ridge_y']
    pole(b, S.WOOD, (-EX + 0.05, ridge_top + 0.06, 0.0), (EX - 0.05, ridge_top + 0.06, 0.0), 0.085, n=7)
    for x in (-2.4, 0.2, 2.7):
        flat_stone(b, rng, x + rng.uniform(-0.2, 0.2), 0.0, lambda px, pz: ridge_top + 0.12, size=0.85, flat=0.9)

    # ishioki: três varas atravessadas em cada água; as pedras chatas ficam logo acima de cada vara
    # (a vara não deixa a pedra escorregar) e a vara segura as tábuas
    rows = (EZ - 0.42, EZ - 1.5, EZ - 2.55)
    for sgn in (1, -1):
        for r_i, zr in enumerate(rows):
            z = sgn * zr
            y = roof_top(zr) + 0.08
            pole(b, S.WOOD, (-EX + 0.08, y, z), (EX - 0.08, y + 0.01, z), 0.05, n=6)
            n = 11
            for k in range(n):
                if rng.random() < 0.1:
                    continue        # aqui e ali falta uma pedra
                x = -EX + 0.35 + (2 * EX - 0.7) * (k + rng.uniform(0.3, 0.7)) / n
                zz = sgn * (zr - rng.uniform(0.23, 0.28))
                flat_stone(b, rng, x, zz, lambda px, pz: roof_top(pz) + 0.035, size=rng.uniform(1.05, 1.35))
    # pedras soltas (as que rolaram até a vara de baixo) e uma tábua remendada
    for x, zr in ((-3.2, EZ - 0.72), (1.4, EZ - 1.8), (3.5, EZ - 0.7), (-0.8, EZ - 1.82)):
        sgn = 1 if x > 0 else -1
        flat_stone(b, rng, x, sgn * zr, lambda px, pz: roof_top(pz) + 0.035, size=0.75)
    with b.details():
        x0, x1, zr = -1.6, -0.9, (1.0, 2.0)
        pts = [(x0, roof_top(zr[0]) + 0.03, zr[0]), (x1, roof_top(zr[0]) + 0.03, zr[0]),
               (x1, roof_top(zr[1]) + 0.03, zr[1]), (x0, roof_top(zr[1]) + 0.03, zr[1])]
        b.quad(S.WOOD, pts, [(0.2, 0.1), (0.55, 0.1), (0.55, 0.6), (0.2, 0.6)], out=(0, 1, 0.3))

    # empenas: mata-juntas, respiro de grade, terças com a ponta para fora sob o beiral da empena
    for sx in (1, -1):
        x = sx * (X1 + 0.012)
        for z in [k * 0.45 for k in range(-6, 7)]:
            if abs(z) < 0.2:
                continue
            y1 = roof_top(z) - th - 0.03
            if y1 <= PLATE + 0.05:
                continue
            b.quad(S.DARK, [(x, PLATE, z - 0.028), (x, PLATE, z + 0.028), (x, y1, z + 0.028), (x, y1, z - 0.028)],
                   [(0, PLATE / T), (0.028, PLATE / T), (0.028, y1 / T), (0, y1 / T)], (sx, 0, 0))
        # respiro da fumaça (kemuri-dashi) no alto da empena
        yv0, yv1, hzv = PLATE + 0.36, PLATE + 0.64, 0.32
        xv = sx * (X1 + 0.02)
        b.quad(S.PANELS, [(xv, yv0, -hzv), (xv, yv0, hzv), (xv, yv1, hzv), (xv, yv1, -hzv)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], out=(sx, 0, 0), rect=S.PANEL['lattice'])
        lo, hi = sorted((sx * X1, sx * (X1 + 0.06)))
        b.box(S.DARK, (lo, yv0 - 0.05, -hzv - 0.05), (hi, yv0, hzv + 0.05), along='z', faces='xXyY')
        b.box(S.DARK, (lo, yv1, -hzv - 0.05), (hi, yv1 + 0.05, hzv + 0.05), along='z', faces='xXyY')
        # terças: a da cumeeira e duas a meia água, com a ponta para fora
        for z in (0.0, -1.45, 1.45):
            y = roof_top(z) - th - (0.12 if z == 0 else 0.08)
            lo, hi = sorted((sx * (X1 - 0.05), sx * (EX - 0.1)))
            b.box(S.DARK, (lo, y - 0.15, z - 0.07), (hi, y, z + 0.07), along='x', faces='yzZ' + ('X' if sx > 0 else 'x'))
    return info


def interior(b, rng):
    """
    O lado de dentro: forro das águas e das empenas, linhas e pendurais, chão de terra, o
    assoalho com a pedra de degrau, o fogo de chão (irori) e o fogão de barro (kamado).
    """
    th = ROOF['thickness']
    xi, zi = X1 - TW, Z1 - TW
    # forro: a face de baixo das águas e as empenas por dentro (madeira escurecida da fumaça)
    for sgn in (1, -1):
        ya, yb = roof_top(zi) - th - 0.02, roof_top(0.16) - th - 0.02
        b.quad(S.DARK, [(-xi, ya, sgn * zi), (xi, ya, sgn * zi), (xi, yb, sgn * 0.16), (-xi, yb, sgn * 0.16)],
               out=(0, -1, -sgn * 0.3))
        b.quad(S.DARK, [(-xi, yb, sgn * 0.16), (xi, yb, sgn * 0.16), (xi, yb, 0.0), (-xi, yb, 0.0)], out=(0, -1, 0))
    for sx in (1, -1):
        x = sx * xi
        apex = roof_top(0.0) - th - 0.02
        b.quad(S.DARK, [(x, PLATE - KETA, -zi), (x, PLATE - KETA, zi), (x, roof_top(zi) - th - 0.02, zi), (x, apex, 0.0),
                        ], out=(-sx, 0, 0))
        b.quad(S.DARK, [(x, PLATE - KETA, -zi), (x, apex, 0.0), (x, roof_top(zi) - th - 0.02, -zi)], out=(-sx, 0, 0))
    # linhas (de frente a fundo), pendurais e a viga da cumeeira
    ridge_under = roof_top(0.0) - th - 0.02
    for x in (-K, 0.0, K):
        b.box(S.DARK, (x - 0.09, PLATE - 0.22, -zi), (x + 0.09, PLATE, zi), along='z', faces='xXyY')
        b.box(S.DARK, (x - 0.06, PLATE, -0.06), (x + 0.06, ridge_under - 0.14, 0.06), faces='xXzZ')
    b.box(S.DARK, (-xi, ridge_under - 0.16, -0.08), (xi, ridge_under, 0.08), along='x', faces='yzZ')

    # chão de terra batida (doma)
    b.quad(S.EARTH, [(FLOOR_X, 0.006, -Z1 + D_IN), (X1 - D_IN, 0.006, -Z1 + D_IN), (X1 - D_IN, 0.006, Z1 - D_IN),
                     (FLOOR_X, 0.006, Z1 - D_IN)], out=UP)
    # assoalho (itanoma): tábuas, a borda escura (kamachi) e o escuro debaixo
    x0, z0, z1 = -X1 + D_IN, -Z1 + D_IN, Z1 - D_IN
    b.box(S.WOOD, (x0, FLOOR - 0.03, z0), (FLOOR_X, FLOOR, z1), along='z', faces='Y')
    b.box(S.DARK, (FLOOR_X - 0.09, FLOOR - 0.1, z0), (FLOOR_X, FLOOR + 0.004, z1), along='z', faces='XY')
    b.quad(S.DARK, [(FLOOR_X - 0.06, 0.0, z0), (FLOOR_X - 0.06, 0.0, z1), (FLOOR_X - 0.06, FLOOR - 0.1, z1),
                    (FLOOR_X - 0.06, FLOOR - 0.1, z0)], out=(1, 0, 0))
    b.col_box((x0, 0, z0), (FLOOR_X, FLOOR, z1))
    # pedra de degrau (kutsunugi-ishi). Debaixo da aba do beiral (o teto de colisão, a 2,34 m) ela
    # não sobe 0,32 m num passo só: a colisão do degrau é uma rampa, da largura da pedra
    AD.lathe(b, S.GRANITE, FLOOR_X + 0.3, 0.0, [(0.42, 0.0), (0.41, 0.1), (0.33, 0.16)], n=8, caps='Y', smooth=False)
    b.col_ramp((FLOOR_X, FLOOR, 0.0), '+x', 0.9, 0.6)

    # fogo de chão (irori) com o gancho (jizai-kagi) e a chaleira
    ix, iz, ih = -2.15, 0.25, 0.42
    b.box(S.DARK, (ix - ih - 0.07, FLOOR - 0.02, iz - ih - 0.07), (ix + ih + 0.07, FLOOR + 0.012, iz + ih + 0.07),
          along='x', faces='Y')
    b.quad(S.STONE, [(ix - ih, FLOOR + 0.014, iz - ih), (ix + ih, FLOOR + 0.014, iz - ih), (ix + ih, FLOOR + 0.014, iz + ih),
                     (ix - ih, FLOOR + 0.014, iz + ih)], [(0.1, 0.1), (0.12, 0.1), (0.12, 0.12), (0.1, 0.12)], out=UP)
    with b.details():
        for a in (0.3, 1.9, 3.6):   # tições em estrela
            ca, sa = math.cos(a), math.sin(a)
            pole(b, S.DARK, (ix + 0.05 * ca, FLOOR + 0.05, iz + 0.05 * sa), (ix + 0.36 * ca, FLOOR + 0.04, iz + 0.36 * sa),
                 0.035, n=5)
        pole(b, S.BAMBOO, (ix, PLATE + 0.02, iz), (ix, 1.25, iz), 0.035, n=6)
        b.box(S.DARK, (ix - 0.18, 1.32, iz - 0.03), (ix + 0.12, 1.42, iz + 0.03), along='x')   # o peixe de madeira (trava)
        pole(b, S.BRONZE, (ix, 1.25, iz), (ix, 0.98, iz), 0.012, n=4)
        AD.lathe(b, S.BRONZE, ix, iz, [(0.0, 0.66), (0.17, 0.7), (0.2, 0.8), (0.16, 0.92), (0.07, 0.96), (0.035, 1.0)],
                 n=8, caps='Y')
        pole(b, S.BRONZE, (ix + 0.17, 0.92, iz), (ix + 0.27, 0.99, iz), 0.018, n=4)
    # a viga de onde o gancho pende, apoiada na linha da esquerda e no frechal da empena
    b.box(S.DARK, (-X1 + 0.05, PLATE, iz - 0.07), (-K + 0.09, PLATE + 0.15, iz + 0.07), along='x', faces='yYzZ')
    b.col_prism([(ix + 0.33, iz - 0.25), (ix - 0.12, iz + 0.33), (ix - 0.27, iz - 0.25)][::-1], FLOOR, 2.35)

    # fogão de barro (kamado) no canto do fundo, com duas bocas e as panelas
    kx0, kx1, kz0, kz1, kh = X1 - D_IN - 1.25, X1 - D_IN, -Z1 + D_IN, -Z1 + D_IN + 0.72, 0.66
    b.box(S.EARTH, (kx0, 0, kz0), (kx1, kh, kz1), faces='xZY')
    b.box(S.DARK, (kx0 - 0.02, kh - 0.06, kz0), (kx1, kh + 0.02, kz1 + 0.02), along='x', faces='xZY')
    for k, cx in enumerate((kx0 + 0.34, kx0 + 0.92)):
        cz = (kz0 + kz1) / 2
        b.quad(S.DARK, [(cx - 0.14, 0.08, kz1 + 0.004), (cx + 0.14, 0.08, kz1 + 0.004), (cx + 0.14, 0.32, kz1 + 0.004),
                        (cx - 0.14, 0.32, kz1 + 0.004)], out=(0, 0, 1))
        with b.details():
            AD.lathe(b, S.BRONZE, cx, cz, [(0.2, kh + 0.02), (0.25, kh + 0.08), (0.24, kh + 0.2), (0.2, kh + 0.23)], n=8)
            AD.lathe(b, S.WOOD, cx, cz, [(0.23, kh + 0.23), (0.23, kh + 0.25), (0.0, kh + 0.26)], n=8, smooth=False)
            if k == 0:
                AD.lathe(b, S.WOOD, cx, cz, [(0.025, kh + 0.25), (0.025, kh + 0.32)], n=4, caps='Y')
    b.col_box((kx0, 0, kz0), (kx1, kh + 0.25, kz1))


# =================== coisas de fora ===================
def sheaves(b, rng):
    """Feixes de capim seco encostados na pedra, à esquerda da porta."""
    zc = Z1 + D_OUT0 + 0.36
    for k, x in enumerate((-3.5, -3.2, -2.9, -2.6, -2.3, -2.0, -1.7, -1.4, -1.12)):
        h = rng.uniform(1.36, 1.58)
        dz = -(0.36 - 0.06) / h            # o topo encosta na beira da pedra
        dx = rng.uniform(-0.06, 0.06)
        sheaf(b, x + rng.uniform(-0.03, 0.03), zc + rng.uniform(-0.03, 0.04), h, r=rng.uniform(0.1, 0.125), lean=(dx, dz))


def mortar(b, rng):
    """Pilão de pedra (ishi-usu) com a mão de pilão encostada, e os dois cestos ao lado."""
    mx, mz = 2.6, Z1 + 1.35
    AD.lathe(b, S.GRANITE, mx, mz, [(0.37, 0.0), (0.38, 0.07), (0.32, 0.13), (0.34, 0.4), (0.37, 0.45), (0.33, 0.48)], n=10,
             sharp=(2,))
    first = len(b.mb(S.GRANITE).faces)
    AD.lathe(b, S.GRANITE, mx, mz, [(0.27, 0.48), (0.22, 0.4), (0.1, 0.3), (0.0, 0.28)], n=10)
    mb = b.mb(S.GRANITE)
    for i in range(first, len(mb.faces)):
        mb.faces[i] = tuple(reversed(mb.faces[i]))
        mb.uvs[i] = list(reversed(mb.uvs[i]))
    with b.details():
        AD.lathe(b, S.THATCH, mx, mz, [(0.21, 0.36), (0.0, 0.38)], n=8, smooth=False)   # grão no fundo
        # mão de pilão (kine): vara com a cabeça grossa, encostada no pilão
        pole(b, S.WOOD, (mx - 0.05, 0.43, mz - 0.05), (mx + 0.55, 1.55, mz - 0.38), 0.035, n=6)
        pole(b, S.WOOD, (mx - 0.12, 0.33, mz - 0.01), (mx + 0.03, 0.62, mz - 0.1), 0.075, 0.07, n=8)
    # cestos: o alto de carregar nas costas e um raso com batatas
    basket(b, 3.45, Z1 + 0.75, 0.16, 0.25, 0.62, mat=S.BAMBOO)
    basket(b, 3.2, Z1 + 1.45, 0.26, 0.32, 0.18, mat=S.THATCH)
    with b.details():
        for k in range(5):
            a = 2 * math.pi * k / 5 + 0.4
            AD.lathe(b, S.EARTH, 3.2 + 0.13 * math.cos(a), Z1 + 1.45 + 0.13 * math.sin(a),
                     [(0.0, 0.09), (0.06, 0.13), (0.055, 0.18), (0.0, 0.21)], n=5)
    b.col_box((mx - 0.36, 0.0, Z1 + 0.45), (3.75, 0.66, mz + 0.4))


def woodpile(b, rng):
    """Lenha rachada empilhada na empena da esquerda, entre duas estacas, com uma tábua por cima."""
    xa, xb = -WOOD_X, -X1 - D_OUT0
    za, zb, top = -1.6, 1.4, 1.0
    b.box(S.DARK, (xa + 0.03, 0.0, za), (xb, top - 0.04, zb), along='x', faces='xzZ')
    b.box(S.WOOD, (xa - 0.04, top - 0.04, za - 0.06), (xb + 0.04, top, zb + 0.06), along='z', faces='xXzZY')
    for z in (za - 0.06, zb + 0.06):
        b.box(S.DARK, (xa - 0.02, 0.0, z - 0.04), (xa + 0.06, top + 0.12, z + 0.04), faces='xXzZY')
    with b.details():
        r = 0.1
        pitch_y, pitch_z = 2 * r * 0.9, 2 * r * 1.0
        n = 5
        i = 0
        while r + i * pitch_y < top - 0.04 - r * 0.8:
            y = r + i * pitch_y
            z = za + r + (i % 2) * pitch_z / 2
            while z < zb - r * 0.9:
                # tora rachada: polígono torto de cinco lados, com a ponta saindo um pouco da pilha
                yaw = rng.uniform(0, 2 * math.pi)
                rad = [r * rng.uniform(0.7, 1.05) for _ in range(n)]
                ring = [(y + rad[k] * math.sin(yaw + 2 * math.pi * k / n), z + rad[k] * math.cos(yaw + 2 * math.pi * k / n))
                        for k in range(n)]
                x0 = xa - rng.uniform(0.0, 0.05)
                du, dv = rng.uniform(0.0, 0.8), rng.uniform(0.0, 0.8)
                cap = [(x0, yy, zz) for yy, zz in ring]
                b.quad(S.WOOD, cap, [(du + (zz - z) * 0.4, dv + (yy - y) * 0.4) for yy, zz in ring], out=(-1, 0, 0))
                for k in range(n):
                    (ya, za_), (yb, zb_) = ring[k], ring[(k + 1) % n]
                    mid = (0, (ya + yb) / 2 - y, (za_ + zb_) / 2 - z)
                    b.quad(S.DARK, [(x0, ya, za_), (x0, yb, zb_), (xa + 0.05, yb, zb_), (xa + 0.05, ya, za_)], out=mid)
                z += pitch_z
            i += 1
    b.col_box((xa - 0.04, 0.0, za - 0.1), (xb, top, zb + 0.1))


def build_house():
    b = Building('stone-house')
    rng = random.Random(1907)
    walls(b, rng)
    door(b)
    window(b, *WIN, Z1, 1)
    window(b, -0.95, 0.3, 1.55, 1.95, -Z1, -1)
    canopy(b, rng)
    roof(b, rng)
    interior(b, rng)
    sheaves(b, rng)
    mortar(b, rng)
    woodpile(b, rng)
    return b


# =================== quintal: muro em L e varal ===================
YARD_H = 0.9


def yard_wall(b, rng, x0, z0, x1, z1, ends):
    """
    Muro de pedra seca em talude, de planta (x0, z0)-(x1, z1) no pé, altura YARD_H, com as pedras
    de cima atravessadas. `ends`: quais cabeceiras desenhar ('x', 'X', 'z', 'Z').
    """
    bat = 0.07
    h = YARD_H
    lo = Vector((x0, 0, z0))
    hi = Vector((x1, 0, z1))
    along_x = (x1 - x0) > (z1 - z0)
    # pé e topo (o topo recua `bat` nos lados longos)
    if along_x:
        tb = [(x0, z0 + bat), (x1, z0 + bat), (x1, z1 - bat), (x0, z1 - bat)]
    else:
        tb = [(x0 + bat, z0), (x1 - bat, z0), (x1 - bat, z1), (x0 + bat, z1)]
    bot = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    keys = ['z', 'X', 'Z', 'x']          # lado de cada aresta: (0-1) z0, (1-2) x1, (2-3) z1, (3-0) x0
    outs = [(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)]
    for i in range(4):
        j = (i + 1) % 4
        long_side = (keys[i] in 'zZ') == along_x
        if not long_side and keys[i] not in ends:
            continue
        pts = [(bot[i][0], 0.0, bot[i][1]), (bot[j][0], 0.0, bot[j][1]), (tb[j][0], h, tb[j][1]), (tb[i][0], h, tb[i][1])]
        b.quad(S.DRYSTONE, pts, out=Vector(outs[i]) + UP * 0.1)
    b.quad(S.DRYSTONE, [(p[0], h, p[1]) for p in tb], out=UP)
    # pedras de cima, atravessadas no muro
    with b.details():
        if along_x:
            u0, u1, wa, wb = x0 + 0.02, x1 - 0.02, z0 + bat - 0.02, z1 - bat + 0.02
        else:
            u0, u1, wa, wb = z0 + 0.02, z1 - 0.02, x0 + bat - 0.02, x1 - bat + 0.02
        u = u0
        while u < u1 - 0.12:
            L = min(rng.uniform(0.24, 0.4), u1 - u)
            t = rng.uniform(0.07, 0.12)
            ja, jb = rng.uniform(-0.03, 0.02), rng.uniform(-0.02, 0.03)
            if along_x:
                lo_, hi_ = (u + 0.015, h - 0.02, wa + ja), (u + L - 0.015, h + t, wb + jb)
                b.box(S.DRYSTONE, lo_, hi_, along='x', faces='xXzZY')
            else:
                lo_, hi_ = (wa + ja, h - 0.02, u + 0.015), (wb + jb, h + t, u + L - 0.015)
                b.box(S.DRYSTONE, lo_, hi_, along='z', faces='xXzZY')
            u += L
    b.col_box((x0, 0, z0), (x1, h + 0.06, z1))


def bamboo(b, a, c, r=0.032, n=6, caps=True):
    pole(b, S.BAMBOO, a, c, r, n=n, caps=caps)


def build_yard():
    b = Building('stone-house-yard')
    rng = random.Random(77)
    # muro em L: o braço comprido no fundo (ao longo de x) e o curto à esquerda (ao longo de z)
    t = 0.56
    yard_wall(b, rng, -2.0, -1.5, 2.0, -1.5 + t, ends='xX')
    yard_wall(b, rng, -2.0, -1.5 + t, -2.0 + t, 1.5, ends='Z')
    with b.details():   # pedras caídas no pé da ponta do muro
        for x, z in ((2.25, -1.1), (2.4, -1.45)):
            flat_stone(b, rng, x, z, lambda px, pz: 0.02, mat=S.DRYSTONE, size=1.1, flat=1.4)
    # varal de bambu (hasa): três pés em tesoura, duas varas e os feixes de capim montados na de cima
    zr, xa, xb = 0.3, -0.75, 1.65
    y_top, y_low = 1.56, 1.02
    for x in (xa, (xa + xb) / 2, xb):
        for s in (1, -1):   # pernas em tesoura, cruzando acima da vara de cima
            bamboo(b, (x, 0.0, zr + s * 0.32), (x, y_top + 0.32, zr - s * 0.12), r=0.03)
        with b.details():   # amarrilho de palha no cruzamento
            b.box(S.THATCH, (x - 0.04, y_top - 0.02, zr - 0.04), (x + 0.04, y_top + 0.04, zr + 0.04), faces='xXzZY')
    bamboo(b, (xa - 0.25, y_top + 0.03, zr), (xb + 0.25, y_top + 0.03, zr), r=0.035, n=6)
    bamboo(b, (xa - 0.15, y_low, zr + 0.16), (xb + 0.15, y_low, zr + 0.16), r=0.028, n=6)
    n = 9
    for k in range(n):
        x = xa + 0.17 + (xb - xa - 0.34) * k / (n - 1)
        if abs(x - (xa + xb) / 2) < 0.08:
            x += 0.1
        drop = rng.uniform(0.62, 0.78)
        sp = rng.uniform(0.17, 0.22)
        pts = [(x, y_top - drop, zr + sp), (x, y_top - drop * 0.45, zr + 0.11), (x, y_top + 0.06, zr + 0.02),
               (x, y_top + 0.06, zr - 0.02), (x, y_top - drop * 0.45, zr - 0.11), (x, y_top - drop * 0.95, zr - sp)]
        AD.rope(b, S.THATCH, pts, [0.075, 0.05, 0.045, 0.045, 0.05, 0.075], n=6, caps=True)
    # um feixe encostado no muro
    sheaf(b, -1.2, -1.5 + t + 0.25, 1.15, r=0.1, lean=(0.03, -0.2))
    b.col_box((xa - 0.3, 0.0, zr - 0.34), (xb + 0.3, 1.6, zr + 0.34))
    b.col_box((-1.42, 0.0, -1.5 + t), (-0.98, 1.0, -1.5 + t + 0.42))
    return b


if __name__ == '__main__':
    pieces = [build_house(), build_yard()]
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    lo1, hi1 = _bounds([pieces[1]], [Vector()])
    yard_at = Vector((hi0.x + 2.0 - lo1.x, 0, hi0.z - hi1.z))

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('entrance', dict(az=14, el=8, center=(0.3, 1.5, Z1 + 0.6), size=5.6)),
        ('sheaves', dict(az=-30, el=10, center=(-2.6, 1.0, Z1 + 0.5), size=3.6)),
        ('mortar', dict(az=35, el=12, center=(3.0, 0.8, Z1 + 1.0), size=3.0)),
        ('woodpile', dict(az=-90, el=8, center=(-X1 - 0.6, 1.2, 0.0), size=5.0)),
        ('roof', dict(az=30, el=35, center=(1.5, 3.3, 0.5), size=6.0)),
        ('back', dict(az=200, el=10, center=(0.0, 1.6, -Z1), size=8.5)),
        ('yard', dict(az=30, el=18, center=at(yard_at, 0.0, 0.8, 0.0), size=5.5)),
        ('yard-back', dict(az=215, el=18, center=at(yard_at, 0.0, 0.8, 0.0), size=5.5)),
    ]
    finish(pieces, name='stone-house', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:   # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'STONE_HOUSE AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
