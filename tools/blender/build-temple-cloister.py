"""
Claustro (kairō) do Templo dos Sinos Afundados (fase 7): o corredor coberto que contorna o pátio
alagado, e os muros do templo. Peças de 4 m ao longo de x (x de -2 a +2), que se emendam ponta com
ponta; origem no chão, no meio do corredor, frente para +z. Um .glb com seis peças:

  temple-cloister-straight  4 m de corredor: piso de tábuas elevado a 0,4 m (com o degrau de pedra de
                            0,2 m nos dois lados), duas fileiras de pilares redondos de laca vermelha
                            desbotada e lodosa (x = ±1; z = ±1,3) sobre bases de pedra, travessas,
                            forro plano de tábuas, telhado de telha de duas águas ao longo de x (as
                            pontas acabam rente em x = ±2: a empena fica entre as peças, escondida sobre
                            o forro) e uma lanterna de bronze pendurada no meio.
  temple-cloister-corner    a esquina: o corredor vem de -x e vira para -z (os braços chegam a x = -2 e
                            a z = -2; o canto de fora fica em +x/+z). Dois telhados cruzados (empenas
                            para +x e +z). Planta de x -2..1,8 e z -2..1,8.
  temple-cloister-broken    o corredor com o telhado desabado no meio: sobram as duas pontas do telhado
                            (com caibros quebrados pendurados), um pilar da frente partido, a viga e o
                            telhado caídos encostados nos pilares de trás. A passagem do meio do piso
                            fica livre.
  temple-cloister-balcony   a sacada: o corredor elevado a 2,2 m sobre um embasamento de pedra (paredes
                            de pedra em fiadas, maciço), com guarda-corpo dos dois lados; na frente, o
                            guarda-corpo caiu entre os dois pilares (x de -1 a +1): é por ali que a Nagi
                            sobe, pendurando na borda do piso (topo plano a 2,2 m).
  temple-wall               muro de 4 m (0,5 de espessura, 2,6 de altura): base de pedra, reboco de
                            barro e o telhadinho de telha por cima.
  temple-wall-end           o fim do muro: 3,3 m de muro e um pilar de pedra (0,7 m) na ponta de +x.

Maré até ~1,0 m em tudo: pedra e madeira molhadas, faixa de sal, cracas e algas.

Colisão (sólidos convexos): o piso (bloco do chão até o topo), os degraus, os pilares, os
guarda-corpos (sacada) e o telhado: um sólido que acompanha as águas, com o fundo a ~0,25 m abaixo
da aba (a Nagi sobe o degrau e anda no piso sem bater a cabeça; as medidas saem no relatório).

Rodar:  blender -b -P tools/blender/build-temple-cloister.py   (ou: npm run assets:build -- temple-cloister)
Gera:   assets-src/temple-cloister.blend, frontend/public/assets/models/temple-cloister.glb,
        docs/previews/temple-cloister.png e closes de cada peça
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib import temple_wear as W  # noqa: E402
from lib.architecture import Building, _emit, finish  # noqa: E402

UP = Vector((0, 1, 0))

HALF = 2.0                   # meia peça em x
DECK_Y = 0.4                 # piso do corredor
DECK_Z = 1.45                # meia largura do piso
STEP_Y, STEP_Z = 0.2, 1.85   # degrau de pedra (topo) e até onde ele vai
COL_X, COL_Z = 1.0, 1.3      # pilares
COL_R = 0.15
PLATE = 3.1                  # topo dos pilares: forro e telhado
BALCONY_Y = 2.2              # piso da sacada
ROOF = dict(S.ROOF_TILED, overhang=0.75, pitch=math.radians(27), lift=0.0, sag=0.25, thickness=0.16, lip=0.6,
            ridge=(0.28, 0.2), verge=0.0)
ROOF_OPTS = dict(gegyo=False, onigawara=False, verges=False)
HULL_DROP = 0.25             # o fundo do sólido do telhado fica isto abaixo da aba
TIDE = 1.0
SPLITS = (TIDE, TIDE + 0.08)
# Muro
WALL_T = 0.25                # meia espessura
WALL_STONE = 0.9
WALL_TOP = 2.25
WALL_CAP = 2.6
PIER = (1.3, 2.0, 0.35)      # pilar do fim do muro: x0, x1, meia profundidade


# =================== colisão auxiliar ===================
def col_extrude_z(b, profile, z0, z1):
    """Como Building.col_extrude, mas o perfil é [(x, y), ...] estendido em z de z0 a z1 (convexo)."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in profile))

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    lower, upper = half(pts), half(reversed(pts))
    prof = lower[:-1] + upper[:-1]
    n = len(prof)
    cx = sum(p[0] for p in prof) / n
    cy = sum(p[1] for p in prof) / n
    start = len(b.col.faces)
    zero = [(0, 0)] * 4
    for (ax, ay), (bx, by) in zip(prof, prof[1:] + prof[:1]):
        mid = Vector(((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))
        _emit(b.col, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], zero, mid)
    for z, d in ((z0, -1), (z1, 1)):
        _emit(b.col, [(x, y, z) for x, y in prof], [(0, 0)] * n, (0, 0, d))
    b._solid(start)


def roof_hull(b, info, a0, a1, axis='x', c=0.0):
    """Sólido do telhado de duas águas: do fundo (aba - HULL_DROP) até a cumeeira, de a0 a a1 no eixo."""
    e = info['half'][1] if axis == 'x' else info['half'][0]
    lip = info['lip_y']
    top = info['ridge_y'] - ROOF['ridge'][1] - 0.04
    prof = [(c - e, lip - HULL_DROP), (c + e, lip - HULL_DROP), (c + e, lip), (c, top), (c - e, lip)]
    if axis == 'x':
        b.col_extrude(prof, a0, a1)
    else:
        col_extrude_z(b, prof, a0, a1)


# =================== peças comuns ===================
def pillar(b, rng, x, z, y0, y1, broken=False):
    """Pilar redondo de laca desbotada sobre base de pedra, com laca descascada e lodo embaixo."""
    AD.stone_base(b, x, z, y0, y0 + 0.14, COL_R * 1.7, COL_R * 1.25, n=8)
    if broken:
        # partido em bisel: lascas na ponta
        AD.column(b, S.LACQUER, x, z, y0 + 0.12, y1, COL_R, COL_R * 0.97, n=10)
        for k in range(5):
            a = 2 * math.pi * k / 5 + rng.uniform(-0.2, 0.2)
            p = Vector((x + math.sin(a) * COL_R * 0.7, y1, z + math.cos(a) * COL_R * 0.7))
            W.beam_box(b, S.DARK, p - UP * 0.05, p + UP * rng.uniform(0.1, 0.3) + Vector((math.sin(a), 0, math.cos(a))) * 0.04,
                       0.04, 0.05)
        b.col_box((x - COL_R, y0, z - COL_R), (x + COL_R, y1, z + COL_R))
        return
    AD.column(b, S.LACQUER, x, z, y0 + 0.12, y1, COL_R, COL_R * 0.95, n=10)
    b.col_box((x - COL_R, y0, z - COL_R), (x + COL_R, y1, z + COL_R))
    if y0 < TIDE - 0.3:
        # Lodo da maré: uma capa escura do pé até a linha d'água, de borda de cima ondulada
        top = [TIDE + rng.uniform(-0.08, 0.02) for _ in range(10)]
        r = COL_R * 1.04
        for j in range(10):
            a0, a1 = 2 * math.pi * j / 10, 2 * math.pi * (j + 1) / 10
            p0 = Vector((x + r * math.sin(a0), 0, z + r * math.cos(a0)))
            p1 = Vector((x + r * math.sin(a1), 0, z + r * math.cos(a1)))
            yb = y0 + 0.13
            b.quad(S.THATCH, [p0 + UP * yb, p1 + UP * yb, p1 + UP * top[(j + 1) % 10], p0 + UP * top[j]],
                   out=(p0 + p1) / 2 - Vector((x, 0, z)))
    with b.details():
        for k in range(2):
            a = rng.uniform(0, 2 * math.pi)
            y = rng.uniform(y0 + 0.6, y1 - 0.4)
            n = Vector((math.sin(a), 0, math.cos(a)))
            W.patch(b, rng, S.WOOD, Vector((x, y, z)) + n * (COL_R + 0.002), n, rng.uniform(0.06, 0.11), k=5, lift=0.003)


def deck_floor(b, rng, x0, x1, z0, z1, y=DECK_Y, steps=('front', 'back'), notch=None):
    """Piso de tábuas (ao longo de z) com a borda escura e o degrau de pedra nos lados pedidos."""
    b.deck((x0, z0, x1, z1), y=y, thickness=0.1, mat=S.WOOD, along='z', supports=True, col=True)
    # Borda (viga de beira) nos lados compridos
    for zz, sg in ((z1, 1), (z0, -1)):
        za, zc = sorted((zz, zz - sg * 0.12))
        W.sbox(b, S.DARK, (x0, y - 0.18, za), (x1, y + 0.01, zc), faces=('Z' if sg > 0 else 'z') + 'Y', along='x')
    for side in steps:
        if side == 'front':
            lo, hi = (x0, 0, z1), (x1, STEP_Y, STEP_Z)
        elif side == 'back':
            lo, hi = (x0, 0, -STEP_Z), (x1, STEP_Y, z0)
        elif side == 'right':
            lo, hi = (x1, 0, z0), (STEP_Z, STEP_Y, z1)
        W.sbox(b, S.GRANITE, lo, hi, faces='xXzZY', along='x')
        b.col_box(lo, hi)


def ceiling(b, rng, x0, x1, z0, z1, y=PLATE):
    """Forro plano de tábuas na altura das vigas, com as ripas (detalhe) por baixo."""
    b.quad(S.DARK, [(x0, y - 0.005, z0), (x1, y - 0.005, z0), (x1, y - 0.005, z1), (x0, y - 0.005, z1)], out=(0, -1, 0))
    with b.details():
        n = max(1, int((x1 - x0) / 0.5))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            x = min(max(x, x0 + 0.03), x1 - 0.03)
            b.box(S.WOOD, (x - 0.025, y - 0.05, z0), (x + 0.025, y - 0.005, z1), along='z', faces='xXy')


def ties(b, xs, zs, y_top=PLATE):
    """Vigas no topo dos pilares: ao longo de x nas fileiras e ao longo de z em cada par de pilares."""
    for z in zs:
        b.box(S.DARK, (xs[0], y_top - 0.24, z - 0.08), (xs[1], y_top, z + 0.08), along='x', faces='zZy')
    with b.details():
        for z in zs:
            b.box(S.DARK, (xs[0], y_top - 0.72, z - 0.06), (xs[1], y_top - 0.6, z + 0.06), along='x', faces='zZyY')


def roof(b, rect, plate, axis='x'):
    return b.roof(rect, plate, ROOF, axis=axis, gable_mat=S.PLASTER, col=False, detail=True, **ROOF_OPTS)


def lantern(b, x, z, top):
    """Lanterna de bronze (tsuri-dōrō) pendurada do forro: corrente, chapéu, corpo vazado e argola."""
    with b.details():
        b.box(S.DARK, (x - 0.01, top - 0.18, z - 0.01), (x + 0.01, top, z + 0.01), faces='xXzZ')
        y = top - 0.18
        AD.lathe(b, S.BRONZE, x, z, [(0.02, y), (0.08, y - 0.03), (0.2, y - 0.12), (0.17, y - 0.14), (0.0, y - 0.14)], n=6,
                 sharp=(2, 3))
        AD.lathe(b, S.PAPER, x, z, [(0.11, y - 0.14), (0.12, y - 0.36), (0.1, y - 0.4)], n=6)
        for k in range(6):
            a = 2 * math.pi * (k + 0.5) / 6
            p = Vector((x + 0.125 * math.sin(a), 0, z + 0.125 * math.cos(a)))
            b.box(S.BRONZE, (p.x - 0.012, y - 0.4, p.z - 0.012), (p.x + 0.012, y - 0.14, p.z + 0.012), faces='xXzZ')
        AD.lathe(b, S.BRONZE, x, z, [(0.0, y - 0.46), (0.13, y - 0.42), (0.13, y - 0.4), (0.0, y - 0.4)], n=6)


def tidal(b, rng, faces, top=TIDE, count=5.0, weeds=1.2, salt=True):
    """Cracas, sal e algas nas faces [(P, u0, u1, n, y0)]; `top` = até onde (a linha do sal, se `salt`)."""
    with b.details():
        for P, u0, u1, n, y0 in faces:
            if salt:
                W.salt_line(b, rng, P, n, u0, u1, top)
            W.barnacles(b, rng, P, n, u0 + 0.05, u1 - 0.05, y0 + 0.02, top - 0.04, int((u1 - u0) * count), size=(0.014, 0.026))
            for _ in range(int((u1 - u0) * weeds)):
                W.weed(b, rng, P(rng.uniform(u0 + 0.1, u1 - 0.1), top - rng.uniform(0.0, 0.06)), n, rng.uniform(0.18, 0.32),
                       rng.uniform(0.05, 0.07))


def pillar_life(b, rng, pts, y0, top=TIDE):
    with b.details():
        for x, z in pts:
            for k in range(6):
                a = rng.uniform(0, 2 * math.pi)
                n = Vector((math.sin(a), 0, math.cos(a)))
                y = y0 + 0.15 + (top - y0 - 0.2) * rng.random() ** 1.4
                W.barnacle(b, rng, Vector((x, y, z)) + n * (COL_R + 0.003), n, rng.uniform(0.012, 0.02))


# =================== corredor reto ===================
def build_straight(name='temple-cloister-straight', broken=False):
    rng = random.Random(61 if not broken else 67)
    b = Building(name)
    deck_floor(b, rng, -HALF, HALF, -DECK_Z, DECK_Z)
    pts = [(x, z) for x in (-COL_X, COL_X) for z in (-COL_Z, COL_Z)]
    for x, z in pts:
        is_broken = broken and (x, z) == (COL_X, COL_Z)
        pillar(b, rng, x, z, 0.0, 1.55 if is_broken else PLATE, broken=is_broken)
    pillar_life(b, rng, pts, DECK_Y)
    if not broken:
        ties(b, (-HALF, HALF), (-COL_Z, COL_Z))
        ceiling(b, rng, -HALF, HALF, -COL_Z, COL_Z)
        info = roof(b, (-HALF, -COL_Z, HALF, COL_Z), PLATE)
        roof_hull(b, info, -HALF, HALF)
        lantern(b, 0.0, 0.0, PLATE)
        b.info = info
    else:
        broken_roof(b, rng)
    tidal(b, rng, [(W.along_x(STEP_Z + 0.001), -HALF, HALF, (0, 0, 1), 0.0), (W.along_x(-STEP_Z - 0.001), -HALF, HALF, (0, 0, -1), 0.0)],
          top=STEP_Y, count=2.5, weeds=0.0, salt=False)
    return b


def broken_roof(b, rng):
    """As duas pontas do telhado que ficaram, os caibros pendurados e o entulho do meio (fora da passagem)."""
    left, right = -0.75, 0.9
    ties(b, (-HALF, left + 0.25), (-COL_Z,))
    ties(b, (-HALF, -0.3), (COL_Z,))
    ties(b, (right - 0.2, HALF), (-COL_Z,))
    ceiling(b, rng, -HALF, left, -COL_Z, COL_Z)
    ceiling(b, rng, right, HALF, -COL_Z, COL_Z)
    for x0, x1 in ((-HALF, left), (right, HALF)):
        info = roof(b, (x0, -COL_Z, x1, COL_Z), PLATE)
        roof_hull(b, info, x0, x1)
        b.info = info
    with b.details():
        # Caibros quebrados pendurados das bordas
        for x, sx in ((left, 1), (right, -1)):
            for z in (-1.6, -0.9, 0.7, 1.5):
                y0 = PLATE + 0.25 + (1.3 - abs(z)) * 0.45
                W.beam_box(b, S.DARK, (x - sx * 0.1, y0, z), (x + sx * rng.uniform(0.3, 0.6), y0 - rng.uniform(0.2, 0.6), z * 1.05),
                           0.07, 0.08)
        # O telhado caído: uma laje de telhas encostada nos pilares de trás, vinda da água de trás
        a, c = Vector((-0.6, 2.3, -1.75)), Vector((0.8, 2.15, -1.75))
        d0, d1 = Vector((-0.75, DECK_Y + 0.05, -0.75)), Vector((0.95, DECK_Y + 0.05, -0.8))
        n = (c - a).cross(d0 - a)
        if n.y < 0:
            n = -n
        n.normalize()
        b.quad(S.KAWARA, [a, c, d1, d0], out=n)
        b.quad(S.DARK, [a - n * 0.1, c - n * 0.1, d1 - n * 0.1, d0 - n * 0.1], out=-n)
        for k in range(5):
            f = (k + 0.5) / 5
            p, q = a.lerp(c, f), d0.lerp(d1, f)
            AD.rope(b, S.TILE, [p + n * 0.05, q + n * 0.05], 0.06, n=5, caps=True)
        # Viga da cumeeira caída no piso, ao longo de x, encostada na fileira de trás
        W.beam_box(b, S.DARK, (-1.7, DECK_Y + 0.12, -1.05), (1.6, DECK_Y + 0.3, -0.95), 0.2, 0.22)
        # Telhas soltas no piso (fora do meio)
        for _ in range(9):
            U, V, Wv = W.rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-0.1, 0.1), pitch=rng.uniform(-0.1, 0.1))
            z = rng.choice((rng.uniform(-1.35, -0.7), rng.uniform(0.75, 1.35)))
            W.obox(b, S.TILE, (rng.uniform(-1.4, 1.4), DECK_Y + 0.03, z), (U, V, Wv), (rng.uniform(0.1, 0.15), 0.014, rng.uniform(0.09, 0.12)),
                   faces='xXYzZ')
        # O pedaço de cima do pilar partido, caído no degrau da frente
        AD.rope(b, S.LACQUER, [(COL_X + 0.3, STEP_Y + 0.14, 1.66), (COL_X - 1.2, STEP_Y + 0.14, 1.7)], COL_R * 0.95, n=10, caps=True)


# =================== esquina ===================
def build_corner():
    rng = random.Random(71)
    b = Building('temple-cloister-corner')
    # Piso: o quadrado do canto mais os braços até x = -2 e z = -2
    x0, z0, x1, z1 = -HALF, -HALF, DECK_Z, DECK_Z
    b.deck((x0, z0, x1, z1), y=DECK_Y, thickness=0.1, mat=S.WOOD, along='z', supports=True, col=True)
    for lo, hi, faces in (((x0, DECK_Y - 0.18, z1 - 0.12), (x1, DECK_Y + 0.01, z1), 'ZY'),
                          ((x1 - 0.12, DECK_Y - 0.18, z0), (x1, DECK_Y + 0.01, z1), 'XY')):
        b.box(S.DARK, lo, hi, faces=faces)
    # Degrau de pedra em L do lado de fora (+z e +x); do lado de dentro, os degraus dos braços
    for lo, hi in (((x0, 0, z1), (STEP_Z, STEP_Y, STEP_Z)), ((x1, 0, z0), (STEP_Z, STEP_Y, z1))):
        W.sbox(b, S.GRANITE, lo, hi, faces='xXzZY', along='x')
        b.col_box(lo, hi)
    pts = [(x, z) for x in (-COL_Z, COL_Z) for z in (-COL_Z, COL_Z)]
    for x, z in pts:
        pillar(b, rng, x, z, 0.0, PLATE)
    pillar_life(b, rng, pts, DECK_Y)
    # Vigas: ao longo de x nas fileiras z = ±1,3 (do braço até o canto) e ao longo de z em x = ±1,3
    for z in (-COL_Z, COL_Z):
        b.box(S.DARK, (-HALF, PLATE - 0.24, z - 0.08), (COL_Z + 0.08, PLATE, z + 0.08), along='x', faces='xXzZy')
    for x in (-COL_Z, COL_Z):
        b.box(S.DARK, (x - 0.08, PLATE - 0.24, -HALF), (x + 0.08, PLATE, COL_Z + 0.08), along='z', faces='xXzZy')
    ceiling(b, rng, -HALF, COL_Z, -COL_Z, COL_Z)
    ceiling(b, rng, -COL_Z, COL_Z, -HALF, -COL_Z)
    # Dois telhados cruzados: um ao longo de x (empena em +x) e outro ao longo de z (empena em +z)
    e = COL_Z + ROOF['overhang']
    a = roof(b, (-HALF, -COL_Z, e, COL_Z), PLATE, axis='x')
    c = roof(b, (-COL_Z, -HALF, COL_Z, e), PLATE, axis='z')
    roof_hull(b, a, -HALF, e, axis='x')
    roof_hull(b, c, -HALF, e, axis='z')
    b.info = a
    lantern(b, 0.0, 0.0, PLATE)
    tidal(b, rng, [(W.along_x(STEP_Z + 0.001), -HALF, STEP_Z, (0, 0, 1), 0.0), (W.along_z(STEP_Z + 0.001), -HALF, STEP_Z, (1, 0, 0), 0.0)],
          top=STEP_Y, count=2.5, weeds=0.0, salt=False)
    return b


# =================== sacada ===================
def build_balcony():
    rng = random.Random(83)
    b = Building('temple-cloister-balcony')
    y = BALCONY_Y
    # Embasamento de pedra maciço, do chão até o piso, com a borda de tábuas por cima
    W.sbox(b, S.STONE, (-HALF, 0, -DECK_Z), (HALF, y - 0.2, DECK_Z), faces='xXzZ', along='x', splits=SPLITS)
    b.box(S.WOOD, (-HALF, y - 0.1, -DECK_Z), (HALF, y, DECK_Z), along='z', faces='zZY')
    for zz, sg in ((DECK_Z, 1), (-DECK_Z, -1)):
        za, zc = sorted((zz, zz + sg * 0.02))
        b.box(S.DARK, (-HALF, y - 0.22, za), (HALF, y + 0.01, zc), along='x', faces=('Z' if sg > 0 else 'z') + 'yY')
    b.col_box((-HALF, 0, -DECK_Z), (HALF, y, DECK_Z))
    # Mísulas de madeira sob a borda e a porta de depósito tapada na frente
    with b.details():
        for x in (-1.5, -0.5, 0.5, 1.5):
            AD.extrude(b, S.DARK, [(0, 0), (0.0, 0.28), (0.04, 0.28), (0.04, 0.12)], (x, y - 0.5, DECK_Z), (0, 0, 1), (0, 1, 0), 0.1)
        b.quad(S.PANELS, [(-0.5, 0.0, DECK_Z + 0.02), (0.5, 0.0, DECK_Z + 0.02), (0.5, 1.5, DECK_Z + 0.02), (-0.5, 1.5, DECK_Z + 0.02)],
               uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, 0, 1), rect=S.PANEL['door'])
        b.box(S.GRANITE, (-0.62, 1.5, DECK_Z), (0.62, 1.68, DECK_Z + 0.08), along='x', faces='xXyYZ')
        for P, n in ((W.along_x(DECK_Z + 0.001), (0, 0, 1)), (W.along_x(-DECK_Z - 0.001), (0, 0, -1))):
            W.crack(b, rng, P, n, rng.choice((-1.3, 1.2)), y - 0.25, 0.4)
    # Pilares da galeria em cima, vigas, forro e telhado
    plate = y + (PLATE - DECK_Y)
    pts = [(x, z) for x in (-COL_X, COL_X) for z in (-COL_Z, COL_Z)]
    for x, z in pts:
        pillar(b, rng, x, z, y, plate)
    ties(b, (-HALF, HALF), (-COL_Z, COL_Z), y_top=plate)
    ceiling(b, rng, -HALF, HALF, -COL_Z, COL_Z, y=plate)
    info = roof(b, (-HALF, -COL_Z, HALF, COL_Z), plate)
    roof_hull(b, info, -HALF, HALF)
    b.info = info
    # Guarda-corpo: atrás inteiro; na frente só das pontas aos pilares (entre eles caiu)
    rail_z = DECK_Z - 0.06
    b.railing((-HALF, -rail_z), (HALF, -rail_z), y, height=0.75, mat=S.DARK, col=True)
    for xa, xb in ((-HALF, -COL_X - COL_R), (COL_X + COL_R, HALF)):
        b.railing((xa, rail_z), (xb, rail_z), y, height=0.75, mat=S.DARK, col=True)
    with b.details():
        # Pedaços do guarda-corpo que caiu: um pilarete torto e a travessa pendurada para fora
        W.beam_box(b, S.DARK, (-COL_X + 0.15, y, rail_z), (-COL_X + 0.32, y + 0.55, rail_z + 0.18), 0.08, 0.08)
        W.beam_box(b, S.DARK, (COL_X - 0.15, y + 0.02, rail_z), (COL_X - 0.6, y - 0.55, rail_z + 0.2), 0.07, 0.07)
        W.beam_box(b, S.DARK, (0.6, y + 0.04, rail_z - 0.15), (-0.5, y + 0.06, rail_z - 0.45), 0.07, 0.07)
        # Marcas na borda de onde a Nagi sobe: tábua da borda gasta e cracas no embasamento
        lantern(b, 0.0, 0.0, plate)
    tidal(b, rng, [(W.along_x(DECK_Z + 0.001), -HALF, -0.6, (0, 0, 1), 0.0), (W.along_x(DECK_Z + 0.001), 0.6, HALF, (0, 0, 1), 0.0),
                   (W.along_x(-DECK_Z - 0.001), -HALF, HALF, (0, 0, -1), 0.0)])
    return b


# =================== muros ===================
def wall_run(b, rng, x0, x1, end_x0=False, end_x1=False):
    """Muro de x0 a x1: base de pedra, reboco de barro, telhadinho. `end_*`: fecha a ponta (face de lado)."""
    t = WALL_T
    faces = 'zZY' + ('x' if end_x0 else '') + ('X' if end_x1 else '')
    W.sbox(b, S.STONE, (x0, 0, -t - 0.04), (x1, WALL_STONE, t + 0.04), faces=faces, along='x', splits=SPLITS)
    W.sbox(b, S.EARTH, (x0, WALL_STONE, -t), (x1, WALL_TOP, t), faces=faces.replace('Y', ''), along='x', splits=SPLITS)
    b.col_box((x0, 0, -t - 0.04), (x1, WALL_CAP - 0.05, t + 0.04))
    # Telhadinho: tábua, duas águas de telha e o rolo da cumeeira
    eave_y, ridge_y, ez = WALL_TOP + 0.08, WALL_CAP - 0.06, t + 0.2
    xa, xc = x0, x1
    b.box(S.DARK, (xa, WALL_TOP, -t - 0.06), (xc, WALL_TOP + 0.1, t + 0.06), along='x', faces='yzZ' + ('x' if end_x0 else '') + ('X' if end_x1 else ''))
    for sg in (1, -1):
        b.quad(S.KAWARA, [(xa, eave_y, sg * ez), (xc, eave_y, sg * ez), (xc, ridge_y, 0), (xa, ridge_y, 0)], out=(0, 1, sg))
        b.quad(S.DARK, [(xa, eave_y - 0.05, sg * ez), (xc, eave_y - 0.05, sg * ez), (xc, eave_y, sg * ez), (xa, eave_y, sg * ez)],
               out=(0, 0, sg))
        b.quad(S.DARK, [(xa, eave_y - 0.05, sg * ez), (xc, eave_y - 0.05, sg * ez), (xc, WALL_TOP + 0.1, sg * t),
                        (xa, WALL_TOP + 0.1, sg * t)], out=(0, -1, 0))
    for xe, out, on in ((xa, -1, end_x0), (xc, 1, end_x1)):
        if on:
            b.quad(S.DARK, [(xe, eave_y - 0.05, -ez), (xe, eave_y - 0.05, ez), (xe, eave_y, ez), (xe, ridge_y, 0), (xe, eave_y, -ez)],
                   out=(out, 0, 0))
    AD.rope(b, S.TILE, [(xa, ridge_y + 0.02, 0), (xc, ridge_y + 0.02, 0)], 0.075, n=6, caps=end_x0 or end_x1)
    with b.details():
        # Telhas redondas do beiral (discos) e escorridos de limo, rachaduras
        n = int((xc - xa) / 0.33)
        for k in range(n):
            x = xa + (k + 0.5) * (xc - xa) / n
            for sg in (1, -1):
                AD.rope(b, S.TILE, [(x, eave_y + 0.02, sg * (ez - 0.02)), (x, ridge_y - 0.02, sg * 0.06)], 0.045, n=4)
        for zf, nz in ((t + 0.001, 1), (-t - 0.001, -1)):
            W.crack(b, rng, W.along_x(zf), (0, 0, nz), rng.uniform(x0 + 0.6, x1 - 0.6), WALL_TOP - 0.02, WALL_STONE + 0.3)
            for _ in range(3):
                x = rng.uniform(x0 + 0.2, x1 - 0.2)
                L = rng.uniform(0.35, 0.8)
                w = rng.uniform(0.08, 0.16)
                b.quad(S.THATCH, [(x - w / 2, WALL_TOP - L, zf + nz * 0.002), (x + w / 2, WALL_TOP - L * 0.8, zf + nz * 0.002),
                                  (x + w * 0.7, WALL_TOP, zf + nz * 0.002), (x - w * 0.7, WALL_TOP, zf + nz * 0.002)], out=(0, 0, nz))
    tidal(b, rng, [(W.along_x(t + 0.041), x0, x1, (0, 0, 1), 0.0), (W.along_x(-t - 0.041), x0, x1, (0, 0, -1), 0.0)], count=4.0,
          top=WALL_STONE - 0.02)


def build_wall():
    rng = random.Random(91)
    b = Building('temple-wall')
    wall_run(b, rng, -HALF, HALF)
    return b


def build_wall_end():
    rng = random.Random(93)
    b = Building('temple-wall-end')
    x0, x1, hz = PIER
    wall_run(b, rng, -HALF, x0)
    # Pilar de pedra da ponta: blocos de granito desencontrados e um chapéu de quatro águas
    rows = [0.0, 0.62, 1.2, 1.85, 2.45]
    for k, (ya, yb) in enumerate(zip(rows, rows[1:])):
        d = 0.02 if k % 2 else 0.0
        W.sbox(b, S.GRANITE, (x0 - d, ya + 0.006, -hz - d), (x1 + d, yb - 0.006, hz + d), faces='xXzZ', splits=SPLITS)
    top = rows[-1]
    b.box(S.GRANITE, (x0 - 0.08, top, -hz - 0.08), (x1 + 0.08, top + 0.14, hz + 0.08), faces='xXzZy')
    apex = Vector(((x0 + x1) / 2, top + 0.42, 0))
    corners = [(x0 - 0.08, -hz - 0.08), (x1 + 0.08, -hz - 0.08), (x1 + 0.08, hz + 0.08), (x0 - 0.08, hz + 0.08)]
    for (ax, az), (cx, cz) in zip(corners, corners[1:] + corners[:1]):
        mid = Vector(((ax + cx) / 2 - apex.x, 0.4, (az + cz) / 2))
        b.quad(S.GRANITE, [(ax, top + 0.14, az), (cx, top + 0.14, cz), apex], out=mid)
    b.col_box((x0 - 0.08, 0, -hz - 0.08), (x1 + 0.08, top + 0.14, hz + 0.08))
    tidal(b, rng, [(W.along_x(hz + 0.021), x0, x1, (0, 0, 1), 0.0), (W.along_z(x1 + 0.021), -hz, hz, (1, 0, 0), 0.0),
                   (W.along_x(-hz - 0.021), x0, x1, (0, 0, -1), 0.0)], count=6.0)
    return b


TINT = W.make_tint(tide=TIDE, salt=0.08, dry_wood=(0.6, 0.58, 0.54), wet_wood=(0.42, 0.46, 0.38),
                   seaweed=lambda p, c: c.y < TIDE + 0.05 or (abs(c.z) < 0.3 and c.y > 1.0))


def tint(piece, mat, p, n, c):
    if mat == S.PAPER:              # a lanterna: papel velho, escurecido
        return (0.62, 0.58, 0.48)
    if mat == S.PANELS:             # a porta de depósito da sacada, encharcada
        return (0.5, 0.54, 0.46) if c.y < TIDE else (0.7, 0.7, 0.66)
    if mat == S.THATCH and piece.startswith('temple-wall') and c.y > TIDE:
        return (0.42, 0.6, 0.3)     # escorridos de limo no reboco
    return TINT(piece, mat, p, n, c)


if __name__ == '__main__':
    pieces = [build_straight(), build_corner(), build_straight('temple-cloister-broken', broken=True), build_balcony(),
              build_wall(), build_wall_end()]
    finish(pieces, name='temple-cloister', budget=4000, cols=3, gap=2.0, tint=tint, color_steps=32)
    shots = [
        ('straight', dict(az=30, el=18, center=(0.0, 1.8, 0.0), size=6.0, piece='temple-cloister-straight'), None),
        ('inside', dict(az=80, el=3, center=(0.0, 1.6, 0.0), size=4.5, piece='temple-cloister-straight'), None),
        ('corner', dict(az=35, el=30, center=(0.0, 1.8, 0.0), size=6.5, piece='temple-cloister-corner'), None),
        ('broken', dict(az=25, el=30, center=(0.0, 1.6, 0.0), size=6.0, piece='temple-cloister-broken'), None),
        ('balcony', dict(az=20, el=12, center=(0.0, 2.8, 0.0), size=7.0, piece='temple-cloister-balcony'), None),
        ('walls', dict(az=30, el=18, center=(2.5, 1.3, 0.0), size=9.0, piece='temple-wall'), None),
    ]
    W.render_shots('temple-cloister', shots)
    for p in pieces:
        info = getattr(p, 'info', None)
        if info:
            floor = BALCONY_Y if p.name.endswith('balcony') else DECK_Y
            print(f'TEMPLE_CLOISTER {p.name}: piso={floor} aba={info["lip_y"]:.2f} fundo_colisao_telhado={info["lip_y"] - HULL_DROP:.2f} '
                  f'livre_sobre_o_piso={info["lip_y"] - HULL_DROP - floor:.2f} cumeeira={info["ridge_y"]:.2f}')
