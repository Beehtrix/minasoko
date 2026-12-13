"""
Portão afundado do Templo dos Sinos Afundados (fase 7): a entrada do templo que o mar engoliu, na
ilhota a leste do porão afundado, em Minasoko. Sem a chave, "Está trancada."; com a chave do templo
as duas folhas giram para dentro e a travessia leva ao mapa `templo`.

  - Moldura de madeira grossa: dois pilares chanfrados (0,36 m) sobre bases de pedra, a travessa
    (nuki) com a face de baixo a 3,6 m, a viga de cima (kasagi), dois apoios (kaerumata) entre elas e
    a placa (gaku) do templo, rachada e torta.
  - Vão livre de 3,2 x 3,6 m, centrado em x = 0, com uma soleira de pedra rente ao chão (sem colisão).
  - Muro curto dos dois lados (2 m cada, 0,6 de espessura, 2,6 de altura): base de pedra em fiadas,
    reboco de barro e um telhadinho de telha por cima. O da direita tem a ponta desmoronada.
  - Telhadinho de telha de duas águas sobre a moldura, meio desabado: a metade da direita quebrou;
    a água da frente escorregou e ficou apoiada no muro da direita, os caibros quebrados à mostra.
  - Folhas de tábuas verticais com travessas escuras, tachas de bronze nas travessas, dobradiças
    de bronze e argolas de puxar; a fechadura de bronze no meio, com uma corda laranja amarrada
    (o que é interativo é laranja).
  - Maré até ~1,2 m: pedra e madeira molhadas e esverdeadas, faixa de sal, cracas e algas.

Nós (filhos da peça, na mesma origem; o jogo gira):
  temple-door_leaf_l  folha da esquerda. Pivô na dobradiça (x = -1,6; z = 0), eixo y. Abre para
                      dentro (-z) com rotation.y > 0 (até ~+100°).
  temple-door_leaf_r  folha da direita. Pivô (x = +1,6; z = 0), eixo y. Abre com rotation.y < 0.
  temple-door_lock    a fechadura de bronze e a corda laranja (some ao abrir).
As folhas ficam de z = 0 a 0,1 (na frente da linha das dobradiças): abertas a 90° elas encostam na
face de dentro dos pilares sem entrar neles.

Colisão (sólidos convexos): os pilares, as travessas de cima, os muros e o telhado que ficou (com
a aba do beiral). As folhas e a fechadura NÃO têm colisão: o código põe um colisor no vão enquanto
a porta está fechada.

Rodar:  blender -b -P tools/blender/build-temple-door.py   (ou: npm run assets:build -- temple-door)
Gera:   assets-src/temple-door.blend, frontend/public/assets/models/temple-door.glb,
        docs/previews/temple-door.png e os closes temple-door-*.png (fechadura, maré, porta aberta)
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
from lib.architecture import Building, finish  # noqa: E402

UP = Vector((0, 1, 0))

# =================== medidas (metros) ===================
HW = 1.6                     # meia largura do vão livre (dobradiças em x = ±HW, z = 0)
OPEN_H = 3.6                 # altura livre do vão (face de baixo da travessa)
POST = 0.36                  # lado do pilar
PX = HW + POST / 2           # eixo dos pilares
POST_TOP = 4.1
NUKI = (OPEN_H, OPEN_H + 0.24)
KASAGI = (4.06, 4.3)         # viga de cima; o telhado assenta em KASAGI[1]
BEAM_X = PX + 0.42           # quanto as vigas passam dos pilares
# Folhas
LEAF_Z = (0.0, 0.1)          # espessura das tábuas (na frente da linha das dobradiças)
LEAF_Y = (0.03, OPEN_H - 0.03)
GAP = 0.012                  # meia fresta entre as folhas
RAILS = (0.42, 1.22, 2.32, 3.22)   # centro das travessas da frente
RAIL_H = 0.15
RAIL_T = 0.035
LOCK_Y = 1.45                # altura da fechadura (centro)
# Muros
WALL_X0, WALL_X1 = PX + POST / 2, PX + POST / 2 + 2.0
WALL_Z = 0.3
STONE_TOP = 1.0              # topo da base de pedra dos muros
WALL_TOP = 2.25              # topo do reboco; o telhadinho vai até ~2,62
CAP_TOP = 2.62
RUIN_X = WALL_X1 - 0.75      # o muro da direita desmoronou daqui para fora
# Telhado: só a parte da esquerda ficou de pé (até ROOF_X1)
ROOF_X1 = 0.75
ROOF = dict(S.ROOF_TILED, overhang=0.75, pitch=math.radians(27), lift=0.12, sag=0.3, thickness=0.14, lip=0.55,
            ridge=(0.26, 0.2), verge=0.45)
# Maré
TIDE = 1.2
SALT = 0.1
SPLITS = (TIDE, TIDE + SALT)


def stud(b, x, y, z, r=0.026, h=0.016, n=6):
    """Tacha de bronze de cabeça abaulada, saindo de uma face que olha para +z (em z)."""
    base = [Vector((x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
    top = [Vector((x + r * 0.55 * math.cos(2 * math.pi * k / n), y + r * 0.55 * math.sin(2 * math.pi * k / n), z + h))
           for k in range(n)]
    c = Vector((x, y, z))
    for k in range(n):
        j = (k + 1) % n
        b.quad(S.BRONZE, [base[k], base[j], top[j], top[k]], out=(base[k] + base[j]) / 2 - c + Vector((0, 0, 0.5)))
    b.quad(S.BRONZE, top, out=(0, 0, 1))


# =================== moldura ===================
def frame(b, rng):
    for s in (-1, 1):
        x = s * PX
        AD.stone_base(b, x, 0.0, 0.0, 0.3, POST * 0.95, POST * 0.72, n=8, mat=S.GRANITE)
        AD.column(b, S.DARK, x, 0.0, 0.26, POST_TOP, POST / 2, POST / 2 * 0.94, shape='chamfer')
        b.col_box((x - POST / 2, 0, -POST / 2), (x + POST / 2, POST_TOP, POST / 2))
        # Batente: ripa na face de dentro do pilar, atrás das folhas (onde elas encostam fechadas)
        xi = s * HW
        b.box(S.DARK, (min(xi, xi - s * 0.05), LEAF_Y[0], -0.1), (max(xi, xi - s * 0.05), OPEN_H, -0.02), faces='xXzZ')
    # Travessa (nuki) e viga de cima (kasagi), passando dos pilares
    b.box(S.DARK, (-BEAM_X + 0.1, NUKI[0], -0.11), (BEAM_X - 0.1, NUKI[1], 0.11), along='x')
    b.box(S.DARK, (-BEAM_X, KASAGI[0], -0.2), (BEAM_X, KASAGI[1], 0.2), along='x')
    b.col_box((-PX - POST / 2, NUKI[0], -0.2), (PX + POST / 2, KASAGI[1], 0.2))
    # Soleira de pedra rente ao chão (sem colisão: 4 cm)
    b.box(S.GRANITE, (-HW, 0.0, -0.16), (HW, 0.04, 0.16), along='x', faces='yYzZ')
    with b.details():
        # Apoios (kaerumata) entre a travessa e a viga
        for x in (-0.95, 0.95):
            prof = [(-0.26, 0), (0.26, 0), (0.18, 0.06), (0.1, 0.18), (0.08, KASAGI[0] - NUKI[1]),
                    (-0.08, KASAGI[0] - NUKI[1]), (-0.1, 0.18), (-0.18, 0.06)]
            AD.extrude(b, S.DARK, prof, (x, NUKI[1], 0), (1, 0, 0), (0, 1, 0), 0.12)
        # Pontas das vigas encapadas de bronze
        for s in (-1, 1):
            for (y0, y1), hz in ((NUKI, 0.11), (KASAGI, 0.2)):
                xe = s * (BEAM_X - (0.1 if hz < 0.15 else 0.0))
                b.box(S.BRONZE, (min(xe, xe - s * 0.12), y0 - 0.008, -hz - 0.008), (max(xe, xe - s * 0.12), y1 + 0.008, hz + 0.008),
                      faces=('X' if s > 0 else 'x') + 'yYzZ')
        # Placa do templo (gaku): moldura escura e tábua clara, torta, rachada, pendurada na viga
        U, V, Wv = W.rot_axes(roll=math.radians(-6), pitch=math.radians(-12))
        c = Vector((0.08, 3.98, 0.3))
        W.obox(b, S.DARK, c, (U, V, Wv), (0.34, 0.27, 0.035))
        W.obox(b, S.WOOD, c + Wv * 0.038, (U, V, Wv), (0.27, 0.2, 0.004), faces='Z')
        b.quad(S.BASALT, [c + Wv * 0.043 + U * 0.05 + V * 0.2, c + Wv * 0.043 + U * 0.08 + V * 0.2,
                          c + Wv * 0.043 + U * -0.02 + V * -0.2, c + Wv * 0.043 + U * -0.05 + V * -0.2], out=Wv)
        # Dobradiças nos pilares (as ferragens que ficam quando a folha gira)
        for s in (-1, 1):
            for yh in (0.62, 2.95):
                xi = s * HW
                b.box(S.BRONZE, (min(xi, xi + s * 0.07), yh - 0.05, -0.05), (max(xi, xi + s * 0.07), yh + 0.05, 0.05),
                      faces='xXyYzZ')
        # Corda sagrada podre na travessa
        y = NUKI[0] - 0.05
        pts = [(x, y - 0.12 * (1 - (x / 1.5) ** 2), 0.16) for x in [(-1.5 + 3.0 * i / 10) for i in range(11)]]
        AD.rope(b, S.THATCH, pts, 0.035, n=5, twist=3.0)
        for x in (-0.75, 0.62):
            AD.shide(b, x, y - 0.12 * (1 - (x / 1.5) ** 2) - 0.02, 0.18, length=0.3, width=0.05, steps=3)


# =================== folhas ===================
def leaf(b, rng, s):
    """Folha do lado `s` (-1 esquerda, +1 direita): tábuas, travessas, tachas, dobradiças e argola."""
    x_hinge, x_free = s * HW, s * GAP
    xa, xc = sorted((x_hinge, x_free))
    z0, z1 = LEAF_Z
    # Tábuas verticais desencontradas; as de baixo apodreceram (pé irregular)
    n = 4
    w = (xc - xa) / n
    for k in range(n):
        x0, x1 = xa + k * w + 0.004, xa + (k + 1) * w - 0.004
        y0 = LEAF_Y[0] + (rng.uniform(0.0, 0.12) if rng.random() < 0.6 else 0.0)
        y1 = LEAF_Y[1] - rng.uniform(0.0, 0.015)
        W.sbox(b, S.WOOD, (x0, y0, z0), (x1, y1, z1), faces='xXyYzZ', splits=SPLITS)
    # Travessas escuras na frente, com as tachas
    for yc in RAILS:
        ya, yb = yc - RAIL_H / 2, yc + RAIL_H / 2
        W.sbox(b, S.DARK, (xa + 0.03, ya, z1), (xc - 0.03, yb, z1 + RAIL_T), faces='xXyYZ', along='x', splits=SPLITS)
        for f in (0.12, 0.38, 0.62, 0.88):
            stud(b, xa + (xc - xa) * f, yc, z1 + RAIL_T)
    # Travessas de trás (do lado de dentro do templo)
    for yc in (0.8, 2.8):
        b.box(S.DARK, (xa + 0.05, yc - 0.09, z0 - 0.05), (xc - 0.05, yc + 0.09, z0), along='x', faces='xXyYz')
    # Dobradiças: chapas de bronze compridas sobre as travessas 1 e 4, do lado da dobradiça
    for yc in (RAILS[0], RAILS[-1]):
        xa2, xc2 = sorted((x_hinge - s * 0.02, x_hinge - s * 0.62))
        b.box(S.BRONZE, (xa2, yc - 0.045, z1 + RAIL_T), (xc2, yc + 0.045, z1 + RAIL_T + 0.008), faces='xXyYZ')
        b.box(S.BRONZE, (xa2, yc - 0.06, z0 - 0.008), (xc2, yc + 0.06, z0), faces='xXyYz')
    # Chapa da fechadura (fica na folha) e a argola de puxar
    xa3, xc3 = sorted((s * (GAP + 0.01), s * (GAP + 0.24)))
    b.box(S.BRONZE, (xa3, LOCK_Y - 0.11, z1), (xc3, LOCK_Y + 0.11, z1 + 0.01), faces='xXyYZ')
    for yy in (LOCK_Y - 0.035, LOCK_Y + 0.035):   # olhal (staple) por onde passa a barra da fechadura
        b.box(S.BRONZE, (s * 0.06 - 0.015, yy - 0.012, z1 + 0.01), (s * 0.06 + 0.015, yy + 0.012, z1 + 0.07), faces='xXyYZ')
    xr, yr = s * 0.42, LOCK_Y + 0.02
    b.box(S.BRONZE, (xr - 0.05, yr - 0.05, z1), (xr + 0.05, yr + 0.05, z1 + 0.012), faces='xXyYZ')
    AD.rope(b, S.BRONZE, [(xr + 0.07 * math.sin(2 * math.pi * k / 10), yr - 0.07 + 0.07 * math.cos(2 * math.pi * k / 10),
                           z1 + 0.03) for k in range(11)], 0.011, n=4)


def lock(b):
    """
    Fechadura de bronze (ebi-jō, a fechadura comprida de barra): corpo deitado na frente da fresta,
    a barra curva que passa nos olhais das duas folhas, e uma corda laranja amarrada nela, com a
    borla pendurada (o que é interativo é laranja).
    """
    z = LEAF_Z[1] + 0.09
    y = LOCK_Y
    # Corpo: cilindro achatado ao longo de x, de oito lados, com tampas
    pts = [(x, y, z) for x in (-0.2, -0.17, 0.17, 0.2)]
    AD.rope(b, S.BRONZE, pts, [0.035, 0.05, 0.05, 0.035], n=8, caps=True, smooth=False)
    for x in (-0.13, 0.13):
        AD.rope(b, S.BRONZE, [(x - 0.012, y, z), (x + 0.012, y, z)], 0.058, n=8, caps=True, smooth=False)
    # Barra curva que entra nos olhais
    arc = [(0.17 * math.cos(math.pi * k / 8), y + 0.0, z - 0.005 - 0.07 * math.sin(math.pi * k / 8)) for k in range(9)]
    AD.rope(b, S.BRONZE, arc, 0.012, n=5)
    # Corda laranja: duas voltas no corpo e a ponta pendurada com a borla
    for x in (-0.06, 0.06):
        ring = [(x + 0.012 * math.sin(math.pi * k / 4), y + 0.062 * math.cos(2 * math.pi * k / 8),
                 z + 0.062 * math.sin(2 * math.pi * k / 8)) for k in range(9)]
        AD.rope(b, S.PAPER, ring, 0.012, n=4)
    AD.rope(b, S.PAPER, [(0.06, y - 0.06, z + 0.01), (0.075, y - 0.2, z + 0.03), (0.07, y - 0.36, z + 0.03)], 0.012, n=4)
    AD.lathe(b, S.PAPER, 0.07, z + 0.03, [(0.016, y - 0.35), (0.03, y - 0.39), (0.034, y - 0.5), (0.0, y - 0.52)], n=6)


# =================== muros ===================
def wall(b, rng, s):
    """Muro do lado `s`: base de pedra, reboco de barro e telhadinho. O da direita desmoronou na ponta."""
    xa, xc = sorted((s * WALL_X0, s * WALL_X1))
    zs = WALL_Z
    ruin = s > 0
    x_ruin = s * RUIN_X
    # Base de pedra, um pouco mais larga
    W.sbox(b, S.STONE, (xa, 0.0, -zs - 0.05), (xc, STONE_TOP, zs + 0.05), faces='xXzZY' if not ruin else 'xzZY',
           along='x', splits=SPLITS)
    if ruin:
        # Ponta da base: blocos que sobraram em degrau
        b.quad(S.STONE, [(xc, 0, -zs - 0.05), (xc, 0, zs + 0.05), (xc, STONE_TOP, zs + 0.05), (xc, STONE_TOP, -zs - 0.05)],
               out=(1, 0, 0))
    # Reboco: inteiro no da esquerda; no da direita, até x_ruin e uma borda quebrada em degraus
    if not ruin:
        W.sbox(b, S.EARTH, (xa, STONE_TOP, -zs), (xc, WALL_TOP, zs), faces='xXzZ', along='x', splits=SPLITS)
        b.col_box((xa, 0, -zs - 0.05), (xc, CAP_TOP - 0.05, zs + 0.05))
    else:
        W.sbox(b, S.EARTH, (xa, STONE_TOP, -zs), (x_ruin, WALL_TOP, zs), faces='xzZ', along='x', splits=SPLITS)
        # borda quebrada: perfil em degraus de x_ruin para fora
        steps = [(x_ruin, WALL_TOP), (x_ruin + 0.18, 1.9), (x_ruin + 0.38, 1.62), (x_ruin + 0.55, 1.3), (xc, STONE_TOP + 0.08)]
        for (x0, y0), (x1, y1) in zip(steps, steps[1:]):
            for zf, out in ((zs, (0, 0, 1)), (-zs, (0, 0, -1))):
                b.quad(S.EARTH, [(x0, STONE_TOP, zf), (x1, STONE_TOP, zf), (x1, y1, zf), (x0, y0, zf)], out=out)
            b.quad(S.EARTH, [(x0, y1, -zs), (x0, y1, zs), (x0, y0, zs), (x0, y0, -zs)], out=(1, 0, 0))
            b.quad(S.EARTH, [(x0, y1, -zs), (x1, y1, -zs), (x1, y1, zs), (x0, y1, zs)], out=(0, 1, 0))
        b.quad(S.EARTH, [(xc, STONE_TOP, -zs), (xc, STONE_TOP, zs), (xc, STONE_TOP + 0.08, zs), (xc, STONE_TOP + 0.08, -zs)],
               out=(1, 0, 0))
        b.col_box((xa, 0, -zs - 0.05), (x_ruin, CAP_TOP - 0.05, zs + 0.05))
        b.col_box((x_ruin, 0, -zs - 0.05), (xc, STONE_TOP + 0.3, zs + 0.05))
    # Telhadinho do muro (duas águas de telha sobre uma tábua escura)
    xe = x_ruin if ruin else s * WALL_X1 + s * 0.12
    xa4, xc4 = sorted((s * (WALL_X0 - 0.02), xe))
    b.box(S.DARK, (xa4, WALL_TOP, -zs - 0.06), (xc4, WALL_TOP + 0.1, zs + 0.06), along='x', faces='xXyzZ')
    eave_y, ridge_y, ez = WALL_TOP + 0.08, CAP_TOP - 0.06, zs + 0.2
    for sg in (1, -1):
        b.quad(S.KAWARA, [(xa4 - 0.06, eave_y, sg * ez), (xc4 + 0.06, eave_y, sg * ez), (xc4 + 0.06, ridge_y, 0),
                          (xa4 - 0.06, ridge_y, 0)], out=(0, 1, sg))
        b.quad(S.DARK, [(xa4 - 0.06, eave_y - 0.05, sg * ez), (xc4 + 0.06, eave_y - 0.05, sg * ez), (xc4 + 0.06, eave_y, sg * ez),
                        (xa4 - 0.06, eave_y, sg * ez)], out=(0, 0, sg))
        b.quad(S.DARK, [(xa4 - 0.06, eave_y - 0.05, sg * ez), (xc4 + 0.06, eave_y - 0.05, sg * ez), (xc4 + 0.06, WALL_TOP + 0.1, sg * zs),
                        (xa4 - 0.06, WALL_TOP + 0.1, sg * zs)], out=(0, -1, 0))
    for xe2, out in ((xa4 - 0.06, -1), (xc4 + 0.06, 1)):
        b.quad(S.DARK, [(xe2, eave_y - 0.05, -ez), (xe2, eave_y - 0.05, ez), (xe2, eave_y, ez), (xe2, ridge_y, 0), (xe2, eave_y, -ez)],
               out=(out, 0, 0))
    AD.rope(b, S.TILE, [(xa4 - 0.08, ridge_y + 0.02, 0), (xc4 + 0.08, ridge_y + 0.02, 0)], 0.075, n=6, caps=True)
    with b.details():
        # Rachaduras no reboco e escorridos de limo descendo do telhadinho
        for zf, nz in ((zs + 0.001, 1), (-zs - 0.001, -1)):
            u = s * (WALL_X0 + rng.uniform(0.5, 1.1))
            W.crack(b, rng, W.along_x(zf), (0, 0, nz), u, WALL_TOP - 0.02, STONE_TOP + 0.35)
            for _ in range(3):
                x = s * (WALL_X0 + rng.uniform(0.15, (RUIN_X if ruin else WALL_X1) - WALL_X0 - 0.15))
                L = rng.uniform(0.35, 0.8)
                w = rng.uniform(0.08, 0.16)
                b.quad(S.THATCH, [(x - w / 2, WALL_TOP - L, zf + nz * 0.002), (x + w / 2, WALL_TOP - L * 0.8, zf + nz * 0.002),
                                  (x + w * 0.7, WALL_TOP, zf + nz * 0.002), (x - w * 0.7, WALL_TOP, zf + nz * 0.002)],
                       out=(0, 0, nz))
    if ruin:
        with b.details():
            # Telhas e pedaços de reboco caídos no pé da ponta quebrada
            for _ in range(7):
                x = rng.uniform(xc - 0.6, xc + 0.6)
                z = rng.uniform(-0.8, 0.9)
                if abs(z) < zs + 0.1 and x < xc + 0.05:
                    z = math.copysign(zs + 0.25 + rng.uniform(0, 0.4), z)
                W.rock(b, rng, x, z, 0.025, size=rng.uniform(0.8, 1.4), mat=S.STONE if rng.random() < 0.5 else S.EARTH)
            for _ in range(5):
                U, V, Wv = W.rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-0.12, 0.12), pitch=rng.uniform(-0.12, 0.12))
                W.obox(b, S.TILE, (rng.uniform(xc - 0.5, xc + 0.7), 0.05, rng.uniform(0.4, 1.0)), (U, V, Wv),
                       (rng.uniform(0.1, 0.15), 0.014, rng.uniform(0.09, 0.12)), faces='xXYzZ')


# =================== telhado meio desabado ===================
def roof(b, rng):
    rect = (-BEAM_X + 0.1, -0.22, ROOF_X1, 0.22)
    info = b.roof(rect, KASAGI[1], ROOF, axis='x', gable_mat=S.DARK, detail=True, col=True)
    # A metade da direita: a água da frente escorregou e ficou apoiada no muro da direita
    top0, top1 = Vector((ROOF_X1 + 0.15, KASAGI[1] + 0.02, 0.18)), Vector((BEAM_X + 0.15, KASAGI[1] - 0.12, 0.2))
    bot0, bot1 = Vector((WALL_X0 + 0.3, CAP_TOP + 0.02, WALL_Z + 0.32)), Vector((RUIN_X - 0.05, CAP_TOP - 0.02, WALL_Z + 0.25))
    n = (top1 - top0).cross(bot0 - top0)
    if n.y < 0:
        n = -n
    n.normalize()
    th = 0.12
    b.quad(S.KAWARA, [top0, top1, bot1, bot0], out=n)
    b.quad(S.DARK, [top0 - n * th, top1 - n * th, bot1 - n * th, bot0 - n * th], out=-n)
    for a, c in ((top0, top1), (top1, bot1), (bot1, bot0), (bot0, top0)):
        mid = (a + c) / 2 - (top0 + top1 + bot0 + bot1) / 4
        b.quad(S.DARK, [a, c, c - n * th, a - n * th], out=mid)
    with b.details():
        # Fiadas de telha redonda na água caída (algumas faltando)
        for k in range(7):
            f = (k + 0.5) / 7
            if k in (2, 5):
                continue
            a, c = top0.lerp(top1, f), bot0.lerp(bot1, f)
            AD.rope(b, S.TILE, [a + n * 0.05, a.lerp(c, 0.5) + n * 0.06, c + n * 0.05], 0.06, n=5, caps=True)
        # Caibros quebrados saindo da ponta do telhado que ficou, e a viga da cumeeira partida
        ridge = info['ridge_y']
        for z, dy in ((0.55, -0.25), (0.25, -0.1), (-0.3, -0.18), (-0.7, -0.35)):
            y0 = KASAGI[1] + 0.12 + (0.55 - abs(z)) * 0.5
            W.beam_box(b, S.DARK, (ROOF_X1 - 0.1, y0, z), (ROOF_X1 + rng.uniform(0.35, 0.7), y0 + dy, z * 1.08), 0.07, 0.08)
        W.beam_box(b, S.DARK, (ROOF_X1 - 0.2, ridge - 0.25, 0), (ROOF_X1 + 0.75, ridge - 0.65, 0.05), 0.12, 0.14)
        # Telhas soltas no chão, na frente à direita (longe do vão)
        for _ in range(6):
            U, V, Wv = W.rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-0.12, 0.12), pitch=rng.uniform(-0.12, 0.12))
            W.obox(b, S.TILE, (rng.uniform(2.1, 3.4), 0.05, rng.uniform(0.6, 1.4)), (U, V, Wv),
                   (rng.uniform(0.1, 0.15), 0.014, rng.uniform(0.09, 0.12)), faces='xXYzZ')
    return info


# =================== maré ===================
def tidal_life(b, rng):
    with b.details():
        faces = []
        for s in (-1, 1):
            xa, xc = sorted((s * WALL_X0, s * WALL_X1))
            for zf, nz in ((WALL_Z + 0.051, 1), (-WALL_Z - 0.051, -1)):
                faces.append((W.along_x(zf), xa + 0.1, xc - 0.1, (0, 0, nz)))
            xo = s * (WALL_X1 + 0.001)
            if s < 0:
                faces.append((W.along_z(xo), -WALL_Z, WALL_Z, (s, 0, 0)))
        for P, u0, u1, n in faces:
            W.salt_line(b, rng, P, n, u0, u1, TIDE)
            W.barnacles(b, rng, P, n, u0 + 0.05, u1 - 0.05, 0.03, TIDE - 0.04, int((u1 - u0) * 6), bias=1.4)
            for _ in range(int((u1 - u0) * 1.5)):
                W.weed(b, rng, P(rng.uniform(u0 + 0.1, u1 - 0.1), TIDE - rng.uniform(0.0, 0.1)), n,
                       rng.uniform(0.18, 0.35), rng.uniform(0.05, 0.08))
        # Cracas no pé dos pilares (as bases de pedra) e lodo em volta
        for s in (-1, 1):
            for k in range(8):
                a = rng.uniform(0, 2 * math.pi)
                r = POST / 2 + 0.005
                p = Vector((s * PX + r * math.cos(a), rng.uniform(0.32, TIDE - 0.1) ** 1.0, r * math.sin(a)))
                W.barnacle(b, rng, p, (math.cos(a), 0, math.sin(a)), rng.uniform(0.016, 0.026))
            W.patch(b, rng, S.EARTH, (s * PX, 0.004, 0.45), UP, 0.35, k=8, lift=0.004)


def leaf_life(b, rng, s):
    """Cracas e algas no pé da folha (vão junto com ela quando gira)."""
    xa, xc = sorted((s * HW, s * GAP))
    z = LEAF_Z[1] + 0.001
    W.barnacles(b, rng, W.along_x(z), (0, 0, 1), xa + 0.05, xc - 0.05, 0.12, RAILS[1] - RAIL_H / 2 - 0.03, 9,
                size=(0.014, 0.026), bias=1.6)
    for _ in range(3):
        W.weed(b, rng, (rng.uniform(xa + 0.1, xc - 0.1), RAILS[0] - RAIL_H / 2 - 0.01, z + RAIL_T), (0, 0, 1),
               rng.uniform(0.15, 0.25), 0.05)


def build():
    rng = random.Random(23)
    b = Building('temple-door')
    frame(b, rng)
    for s in (-1, 1):
        wall(b, rng, s)
    info = roof(b, rng)
    tidal_life(b, rng)
    with b.node('leaf_l'):
        leaf(b, rng, -1)
        leaf_life(b, rng, -1)
    with b.node('leaf_r'):
        leaf(b, rng, 1)
        leaf_life(b, rng, 1)
    with b.node('lock'):
        lock(b)
    b.roof_info = info
    return b


def orange(p, c):
    """A corda da fechadura (o único papel perto do meio do vão, na altura da fechadura)."""
    return abs(p.x) < 0.3 and LOCK_Y - 0.6 < p.y < LOCK_Y + 0.15 and p.z > 0.1


TINT = W.make_tint(tide=TIDE, salt=SALT, orange=orange, dry_wood=(0.6, 0.57, 0.52), wet_wood=(0.4, 0.44, 0.36),
                   seaweed=lambda p, c: c.y < TIDE + 0.05 or abs(abs(c.z) - WALL_Z) < 0.01)


if __name__ == '__main__':
    BUILT = build()
    CLOSE = [
        ('lock', dict(az=15, el=6, center=(0.0, LOCK_Y - 0.1, 0.2), size=1.3)),
        ('front', dict(az=0, el=6, center=(0.0, 2.2, 0.0), size=8.6)),
        ('tide', dict(az=-40, el=8, center=(-2.6, 0.9, 0.3), size=2.8)),
    ]
    finish(BUILT, budget=5000, closeups=CLOSE, tint=TINT, color_steps=32)
    shots = [
        ('open', dict(az=25, el=22, center=(0.0, 1.8, -0.4), size=8.0, piece='temple-door'),
         lambda: (W.turn_node('temple-door_leaf_l', (-HW, 0, 0), 95, 'Y'),
                  W.turn_node('temple-door_leaf_r', (HW, 0, 0), -95, 'Y'),
                  setattr(__import__('bpy').data.objects['temple-door_lock'], 'hide_render', True))),
        ('open-top', dict(az=0, el=89.9, center=(0.0, 1.8, -0.5), size=7.0, piece='temple-door'), None),
    ]
    W.render_shots('temple-door', shots)
    r = BUILT.roof_info
    print(f'TEMPLE_DOOR vao={2 * HW:.2f}x{OPEN_H:.2f} dobradicas=(±{HW}, z=0) fechadura_y={LOCK_Y} '
          f'telhado: aba={r["lip_y"]:.2f} cumeeira={r["ridge_y"]:.2f} muro={CAP_TOP}')
