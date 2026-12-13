"""
A balança e a comporta da Sala do recipiente (fase 7, Templo dos Sinos Afundados): o Mogu se curva
perto da balança e despeja o prato no recipiente de bronze; com água bastante, o travessão desce
na frente, o contrapeso sobe atrás, puxa a corrente e a comporta sobe. Duas peças no mesmo .glb:

  sluice-balance  base de pedra, dois postes de madeira (um garfo, x = ±0,2) com o eixo de bronze
                  ao longo de x a PIVOT_Y, e o travessão de 3 m deitado ao longo de z, nivelado
                  (é a pose de repouso: vazio). Na ponta da frente (+z) o recipiente de bronze,
                  pendurado num estribo de barras de bronze (rígido), com a boca a ~0,75 m do chão
                  (o Mogu tem 0,9 m: despeja de cima). Uma tira laranja amarrada no estribo marca onde
                  despejar. Na ponta de trás (-z) o contrapeso: um bloco de pedra amarrado com corda
                  num gancho. Da ponta de trás desce a corrente que vai para a comporta (o pedaço que
                  balança vai com o travessão; o que corre no chão até a borda da peça, para -z, fica).
                  Um batente de madeira no chão, debaixo do recipiente, onde ele assenta cheio.
  sluice-gate     comporta de pedra e madeira: dois pilares de granito em blocos (x de ±1,2 a ±1,8)
                  com a ranhura por onde a tábua corre, soleira de pedra rente ao chão, dois postes de
                  madeira continuando os pilares até o pórtico de cima (a tábua sobe por dentro dele),
                  a roldana no meio do pórtico e a corrente que sobe da tábua, passa na roldana e desce
                  por trás até o chão, para -z. Vão livre de 2,4 x 2,6 m (x = ±1,2; y de 0 a 2,6).

Nós (filhos, na mesma origem; o jogo gira/sobe):
  sluice-balance_beam    o travessão, o eixo e o pedaço da corrente que balança. Pivô (0, PIVOT_Y, 0),
                         eixo x. rotation.x > 0 baixa a ponta da frente (o recipiente); em 16° o
                         recipiente assenta no batente.
  sluice-balance_basin   o recipiente e o estribo; filho do beam (vai junto).
  sluice-balance_weight  o contrapeso e o gancho; filho do beam (vai junto).
  sluice-gate_panel      a tábua grossa (2,6 x 2,6 x 0,25 m, com as pontas na ranhura) e as cintas de
                         bronze; o jogo sobe em y. Sem colisão no .glb (o código põe/tira o colisor).

Colisão (sólidos convexos): a base e os postes da balança (o travessão e o recipiente não têm: eles
se mexem); os pilares, os postes e o pórtico da comporta (a tábua e a soleira não).

Rodar:  blender -b -P tools/blender/build-sluice-balance.py   (ou: npm run assets:build -- sluice-balance)
Gera:   assets-src/sluice-balance.blend, frontend/public/assets/models/sluice-balance.glb,
        docs/previews/sluice-balance.png e closes (balança abaixada, comporta aberta)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib import export  # noqa: E402
from lib import temple_wear as W  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

UP = Vector((0, 1, 0))

# =================== balança ===================
PIVOT_Y = 1.6                # eixo do travessão
FORK_X = 0.2                 # os dois postes do garfo, x = ±FORK_X
POST = 0.2
BEAM_W, BEAM_H = 0.16, 0.2   # seção do travessão
BEAM_Z = (-1.6, 1.45)        # pontas do travessão (3,05 m)
BASIN_Z = 1.3                # eixo do recipiente
BASIN_R = 0.4                # raio da boca
BASIN_RIM = 0.75             # altura da boca com o travessão nivelado
BASIN_D = 0.3                # fundura
WEIGHT_Z = -1.2
TILT = 16                    # graus: o travessão todo abaixado (o recipiente no batente)
PAD = (0.9, 0.3, 0.45)       # base de pedra: meia largura (x), altura, meia profundidade (z)
TIDE_B = 1.1

# =================== comporta ===================
GW, GH = 1.2, 2.6            # meia largura e altura do vão
PIER = (GW, GW + 0.6)        # pilares de granito em x
PIER_Z = 0.4                 # meia profundidade dos pilares
PIER_TOP = 2.9
GANTRY_Y = 5.2               # face de baixo do pórtico de cima
GANTRY_TOP = 5.5
PANEL_T = 0.125              # meia espessura da tábua
RISE = 2.4                   # quanto a tábua sobe (o código)
TIDE_G = 1.7


def basin(b):
    """Recipiente de bronze (bacia funda com aba e pé), o estribo de barras e a tira laranja."""
    y0 = BASIN_RIM - BASIN_D
    prof = [(0.0, y0 - 0.06), (0.17, y0 - 0.06), (0.2, y0), (0.3, y0 + 0.05), (0.37, y0 + 0.16), (BASIN_R, BASIN_RIM - 0.02),
            (BASIN_R + 0.04, BASIN_RIM), (BASIN_R + 0.03, BASIN_RIM + 0.03)]
    AD.lathe(b, S.BRONZE, 0.0, BASIN_Z, prof, n=12, sharp=(1, 2, 6))
    # Por dentro (a boca é o que se vê de cima)
    inner = [(BASIN_R + 0.03, BASIN_RIM + 0.03), (BASIN_R - 0.015, BASIN_RIM + 0.01), (0.34, y0 + 0.14), (0.2, y0 + 0.03),
             (0.0, y0 + 0.02)]
    step = 2 * math.pi / 12
    for (ra, ya), (rc, yc) in zip(inner, inner[1:]):
        P = [[Vector((r * math.sin((j + 0.5) * step), y, BASIN_Z + r * math.cos((j + 0.5) * step))) for j in range(12)]
             for r, y in ((ra, ya), (rc, yc))]
        UV = [[(j / 12, y / 2) for j in range(13)] for _, y in ((ra, ya), (rc, yc))]
        AD.grid(b, S.BRONZE, P, UV, smooth=True, closed=True, inside=Vector((0, BASIN_RIM + 1.0, BASIN_Z)))
    # Água no fundo, escura
    AD.lathe(b, S.STONE, 0.0, BASIN_Z, [(0.3, y0 + 0.1), (0.0, y0 + 0.1)], n=12, caps='')
    # Estribo: duas barras de bronze do travessão até a aba, e o arco por baixo do pé
    top = PIVOT_Y - BEAM_H / 2
    for s in (-1, 1):
        x = s * (BASIN_R + 0.06)
        AD.rope(b, S.BRONZE, [(s * 0.1, top + 0.02, BASIN_Z), (x, top - 0.25, BASIN_Z), (x, BASIN_RIM + 0.02, BASIN_Z)], 0.018,
                n=5)
        AD.rope(b, S.BRONZE, [(x, BASIN_RIM + 0.02, BASIN_Z), (x * 0.92, y0 + 0.05, BASIN_Z), (x * 0.5, y0 - 0.08, BASIN_Z),
                              (0.0, y0 - 0.1, BASIN_Z)], 0.016, n=5)
    # Abraçadeira do estribo no travessão
    b.box(S.BRONZE, (-BEAM_W / 2 - 0.02, top - 0.02, BASIN_Z - 0.06), (BEAM_W / 2 + 0.02, PIVOT_Y + BEAM_H / 2 + 0.02, BASIN_Z + 0.06),
          faces='xXyYzZ')
    # Tira laranja amarrada na barra da direita, com as pontas caindo: "despeje aqui"
    x = BASIN_R + 0.06
    ring = [(x + 0.03 * math.sin(2 * math.pi * k / 6), BASIN_RIM + 0.3, BASIN_Z + 0.03 * math.cos(2 * math.pi * k / 6)) for k in range(7)]
    AD.rope(b, S.PAPER, ring, 0.012, n=4)
    for dz in (-0.025, 0.03):
        p = Vector((x + 0.03, BASIN_RIM + 0.29, BASIN_Z + dz))
        q = p + Vector((0.04, -0.22, dz))
        side = Vector((0, 0, 0.022))
        for out in ((1, 0, 0), (-1, 0, 0)):
            b.quad(S.PAPER, [p - side, p + side, q + side, q - side], out=out)


def weight(b, rng):
    """Contrapeso: bloco de pedra amarrado com corda, pendurado num gancho de ferro na ponta de trás."""
    top = PIVOT_Y - BEAM_H / 2
    z = WEIGHT_Z
    b.box(S.DARK, (-0.03, top - 0.32, z - 0.03), (0.03, top, z + 0.03), faces='xXzZ')
    AD.rope(b, S.DARK, [(0, top - 0.32, z), (0.0, top - 0.42, z + 0.06), (0, top - 0.48, z)], 0.022, n=5)
    # Bloco de pedra (granito lavrado gasto)
    yb1 = top - 0.5
    yb0 = yb1 - 0.55
    U, V, Wv = W.rot_axes(yaw=0.12)
    W.obox(b, S.GRANITE, (0, (yb0 + yb1) / 2, z), (U, V, Wv), (0.3, (yb1 - yb0) / 2, 0.24))
    # Cordas em cruz em volta do bloco
    for ang in (0.0, math.pi / 2):
        d = Vector((math.cos(ang), 0, math.sin(ang)))
        ring = []
        for k in range(9):
            a = 2 * math.pi * k / 8
            ring.append(Vector((0, (yb0 + yb1) / 2, z)) + d * (math.cos(a) * (0.31 if ang == 0 else 0.25))
                        + UP * (math.sin(a) * ((yb1 - yb0) / 2 + 0.015)))
        AD.rope(b, S.THATCH, ring, 0.018, n=4)


def beam(b, rng):
    """Travessão (viga chanfrada), o eixo de bronze e a corrente que sobe da ponta de trás."""
    z0, z1 = BEAM_Z
    AD.chamfer_beam(b, S.DARK, (0, PIVOT_Y, z0), (0, PIVOT_Y, z1), BEAM_W, BEAM_H, cut=0.15)
    AD.rope(b, S.BRONZE, [(-FORK_X - 0.12, PIVOT_Y, 0), (FORK_X + 0.12, PIVOT_Y, 0)], 0.035, n=8, caps=True)
    with b.details():
        for z in (z0 + 0.12, z1 - 0.12, -0.25, 0.25):
            b.box(S.BRONZE, (-BEAM_W / 2 - 0.01, PIVOT_Y - BEAM_H / 2 - 0.01, z - 0.03),
                  (BEAM_W / 2 + 0.01, PIVOT_Y + BEAM_H / 2 + 0.01, z + 0.03), faces='xXyYzZ')
    # Corrente: da ponta de trás (no anel de baixo do travessão) até perto do chão
    chain(b, Vector((0, PIVOT_Y - BEAM_H / 2, z0 + 0.06)), Vector((0, 0.5, z0 + 0.06)))


def chain(b, a, c, link=0.09, r=0.035):
    """Corrente de elos alternados (caixinhas vazadas de quatro lados), de `a` a `c`."""
    a, c = Vector(a), Vector(c)
    d = c - a
    n = max(1, int(d.length / link))
    u = d.normalized()
    side = UP.cross(u) if abs(u.dot(UP)) < 0.9 else Vector((1, 0, 0))
    side.normalize()
    for k in range(n):
        p = a + u * (link * (k + 0.5))
        s = side if k % 2 == 0 else u.cross(side).normalized()
        W.obox(b, S.DARK, p, (u, s, u.cross(s).normalized()), (link * 0.62, r, 0.008), faces='yYzZ')


def build_balance():
    rng = random.Random(31)
    b = Building('sluice-balance')
    # Base de pedra e os postes do garfo
    px, ph, pz = PAD
    W.sbox(b, S.STONE, (-px, 0, -pz), (px, ph, pz), faces='xXzZY', splits=(TIDE_B,))
    b.col_box((-px, 0, -pz), (px, ph, pz))
    for s in (-1, 1):
        x = s * FORK_X
        AD.column(b, S.DARK, x, 0.0, ph, PIVOT_Y + 0.32, POST / 2, POST / 2 * 0.92, shape='chamfer')
        b.box(S.DARK, (x - POST / 2 - 0.02, PIVOT_Y + 0.32, -POST / 2 - 0.02), (x + POST / 2 + 0.02, PIVOT_Y + 0.4, POST / 2 + 0.02),
              faces='xXyYzZ')
    b.col_box((-FORK_X - POST / 2, ph, -POST / 2), (FORK_X + POST / 2, PIVOT_Y + 0.4, POST / 2))
    with b.details():
        # Mãos-francesas dos dois lados e cunhas no pé dos postes
        for s in (-1, 1):
            AD.chamfer_beam(b, S.DARK, (s * (FORK_X + 0.6), ph, 0), (s * (FORK_X + 0.08), 1.05, 0), 0.1, 0.1, cut=0.2)
        # Batente debaixo do recipiente (onde ele assenta cheio) e o anel da corrente no chão
        y_stop, z_stop = tilted(BASIN_RIM - BASIN_D - 0.06, BASIN_Z)
        b.box(S.DARK, (-0.3, 0, z_stop - 0.14), (0.3, max(0.05, y_stop - 0.005), z_stop + 0.14), along='x', faces='xXzZY')
        # Corrente que segue pelo chão até a borda da peça (para a comporta)
        z0 = BEAM_Z[0] + 0.06
        AD.rope(b, S.BRONZE, [(0, 0.06, z0 + 0.1), (0.1, 0.06, z0), (0, 0.06, z0 - 0.1), (-0.1, 0.06, z0)], 0.02, n=4)
        chain(b, Vector((0, 0.05, z0 - 0.12)), Vector((0, 0.05, -2.4)), r=0.03)
        # Vida da maré
        for P, u0, u1, n in ((W.along_x(pz + 0.001), -px, px, (0, 0, 1)), (W.along_x(-pz - 0.001), -px, px, (0, 0, -1)),
                             (W.along_z(px + 0.001), -pz, pz, (1, 0, 0)), (W.along_z(-px - 0.001), -pz, pz, (-1, 0, 0))):
            W.barnacles(b, rng, P, n, u0 + 0.05, u1 - 0.05, 0.03, ph - 0.03, int((u1 - u0) * 5), size=(0.014, 0.024))
        for s in (-1, 1):
            for a in (0.4, 2.6):
                p = Vector((s * FORK_X + (POST / 2 + 0.005) * math.cos(a), TIDE_B, (POST / 2 + 0.005) * math.sin(a)))
                W.weed(b, rng, p, (math.cos(a), 0, math.sin(a)), rng.uniform(0.2, 0.32), 0.05)
            for k in range(5):
                a = rng.uniform(0, 2 * math.pi)
                W.barnacle(b, rng, (s * FORK_X + (POST / 2 + 0.005) * math.cos(a), rng.uniform(ph + 0.05, TIDE_B - 0.1),
                                    (POST / 2 + 0.005) * math.sin(a)), (math.cos(a), 0, math.sin(a)), rng.uniform(0.014, 0.022))
    with b.node('beam'):
        beam(b, rng)
    with b.node('basin'):
        basin(b)
    with b.node('weight'):
        weight(b, rng)
    return b


# =================== comporta ===================
def pier(b, rng, s):
    """Pilar de granito em blocos (fiadas desencontradas) com a ranhura da tábua do lado do vão."""
    x0, x1 = sorted((s * PIER[0], s * PIER[1]))
    rows = [0.0, 0.55, 1.05, 1.62, 2.2, PIER_TOP]
    for k, (y0, y1) in enumerate(zip(rows, rows[1:])):
        inset = 0.02 if k % 2 else 0.0
        W.sbox(b, S.GRANITE, (x0 + inset, y0 + 0.008, -PIER_Z - inset), (x1 - inset, y1 - 0.008, PIER_Z + inset),
               faces='xXzZY' if k == len(rows) - 2 else 'xXzZ', splits=(TIDE_G, TIDE_G + 0.08))
    # A ranhura: duas réguas de granito do lado do vão (a tábua corre entre elas)
    xi = s * PIER[0]
    b.col_box((x0, 0, -PIER_Z), (x1, PIER_TOP, PIER_Z))
    # Poste de madeira que continua o pilar até o pórtico, com a guia da tábua
    xp = s * (PIER[0] + 0.22)
    AD.column(b, S.DARK, xp, 0.0, PIER_TOP, GANTRY_Y, 0.13, 0.12, shape='chamfer')
    b.box(S.DARK, (min(xi, xi + s * 0.1), PIER_TOP - 0.1, -PANEL_T - 0.08), (max(xi, xi + s * 0.1), GANTRY_Y, -PANEL_T - 0.02),
          faces='xXzZ')
    b.box(S.DARK, (min(xi, xi + s * 0.1), PIER_TOP - 0.1, PANEL_T + 0.02), (max(xi, xi + s * 0.1), GANTRY_Y, PANEL_T + 0.08),
          faces='xXzZ')
    b.col_box((xp - 0.14, PIER_TOP, -0.14), (xp + 0.14, GANTRY_Y, 0.14))


def panel(b, rng):
    """A tábua grossa: tábuas horizontais, montantes escuros, cintas de bronze e o olhal da corrente."""
    x0, x1 = -GW - 0.08, GW + 0.08
    ys = [0.02, 0.66, 1.3, 1.95, GH]
    for k, (y0, y1) in enumerate(zip(ys, ys[1:])):
        W.sbox(b, S.WOOD, (x0, y0 + 0.006, -PANEL_T), (x1, y1 - 0.006, PANEL_T), faces='xXyYzZ', along='x',
               splits=(TIDE_G,))
    for x in (-0.75, 0.0, 0.75):
        for zf, sg in ((PANEL_T, 1), (-PANEL_T, -1)):
            za, zc = sorted((zf, zf + sg * 0.05))
            W.sbox(b, S.DARK, (x - 0.09, 0.02, za), (x + 0.09, GH, zc), faces=('Z' if sg > 0 else 'z') + 'xXY', splits=(TIDE_G,))
    with b.details():
        for y in (0.3, 2.3):
            for zf, sg in ((PANEL_T + 0.05, 1), (-PANEL_T - 0.05, -1)):
                za, zc = sorted((zf, zf + sg * 0.008))
                b.box(S.BRONZE, (x0 + 0.05, y - 0.05, za), (x1 - 0.05, y + 0.05, zc), along='x', faces=('Z' if sg > 0 else 'z') + 'xXyY')
        # Cracas no pé da tábua
        for zf, n in ((PANEL_T + 0.051, (0, 0, 1)), (-PANEL_T - 0.051, (0, 0, -1))):
            W.barnacles(b, rng, W.along_x(zf), n, x0 + 0.1, x1 - 0.1, 0.05, 0.6, 14, size=(0.014, 0.026), bias=1.7)
    # Olhal da corrente no topo
    AD.rope(b, S.BRONZE, [(-0.07 * math.cos(math.pi * k / 6), GH + 0.03 + 0.08 * math.sin(math.pi * k / 6), 0) for k in range(7)],
            0.018, n=4)
    b.box(S.BRONZE, (-0.12, GH - 0.02, -PANEL_T - 0.01), (0.12, GH + 0.03, PANEL_T + 0.01), along='x', faces='xXyYzZ')


def build_gate():
    rng = random.Random(53)
    b = Building('sluice-gate')
    for s in (-1, 1):
        pier(b, rng, s)
    # Soleira de pedra rente ao chão, com a ranhura (sem colisão)
    b.box(S.GRANITE, (-GW, 0.0, -0.4), (GW, 0.03, 0.4), along='x', faces='yYzZ')
    b.box(S.STONE, (-GW + 0.02, 0.0, -PANEL_T - 0.01), (GW - 0.02, 0.031, PANEL_T + 0.01), along='x', faces='Y')
    # Pórtico de cima: viga dupla sobre os postes, o mancal e a roldana
    xg = PIER[1] + 0.1
    for zc in (-0.2, 0.2):
        b.box(S.DARK, (-xg, GANTRY_Y, zc - 0.09), (xg, GANTRY_TOP, zc + 0.09), along='x')
    b.col_box((-xg, GANTRY_Y, -0.3), (xg, GANTRY_TOP, 0.3))
    # Roldana (eixo em x, gira no plano y-z) sobre a viga de trás: a corrente sobe da tábua pela
    # fresta entre as duas vigas (z = 0), passa por cima da roda e desce por trás (z = -2R), até o chão
    wr = 0.27
    wheel_y, wheel_z = GANTRY_TOP + wr + 0.04, -wr
    for xc in (-0.12, 0.12):
        b.box(S.DARK, (xc - 0.03, GANTRY_TOP, wheel_z - 0.08), (xc + 0.03, wheel_y + 0.08, wheel_z + 0.08), faces='xXyYzZ')
    AD.rope(b, S.DARK, [(-0.16, wheel_y, wheel_z), (0.16, wheel_y, wheel_z)], 0.03, n=6, caps=True)
    AD.rope(b, S.WOOD, [(-0.06, wheel_y, wheel_z), (0.06, wheel_y, wheel_z)], wr - 0.02, n=12, caps=True, smooth=False)
    for xc in (-0.065, 0.065):
        AD.rope(b, S.BRONZE, [(xc - 0.01, wheel_y, wheel_z), (xc + 0.01, wheel_y, wheel_z)], wr, n=12, caps=False)
    with b.details():
        # A corrente: do olhal da tábua sobe, passa por cima da roldana e desce por trás até o chão,
        # onde corre para -z até a borda da peça (rumo à balança)
        chain(b, Vector((0.0, GH + 0.1, 0.0)), Vector((0.0, wheel_y, 0.0)))
        arc = [Vector((0.0, wheel_y + wr * math.sin(math.pi * k / 6), wheel_z + wr * math.cos(math.pi * k / 6))) for k in range(7)]
        for a, c in zip(arc, arc[1:]):
            chain(b, a, c)
        # por trás: em diagonal até o poste da direita e pelas costas do pilar até o chão (fora do vão)
        xr = PIER[0] + 0.3
        chain(b, Vector((0.0, wheel_y, 2 * wheel_z)), Vector((xr, GANTRY_Y - 0.2, 2 * wheel_z)))
        chain(b, Vector((xr, GANTRY_Y - 0.2, 2 * wheel_z)), Vector((xr, 0.06, 2 * wheel_z)))
        chain(b, Vector((xr, 0.05, 2 * wheel_z)), Vector((xr, 0.05, -1.3)), r=0.03)
        # Escorridos de limo e cracas nos pilares
        for s in (-1, 1):
            x0, x1 = sorted((s * PIER[0], s * PIER[1]))
            for zf, n in ((PIER_Z + 0.001, (0, 0, 1)), (-PIER_Z - 0.001, (0, 0, -1))):
                P = W.along_x(zf)
                W.salt_line(b, rng, P, n, x0, x1, TIDE_G)
                W.barnacles(b, rng, P, n, x0 + 0.05, x1 - 0.05, 0.05, TIDE_G - 0.05, 10)
                for _ in range(2):
                    W.weed(b, rng, P(rng.uniform(x0 + 0.1, x1 - 0.1), TIDE_G - 0.02), n, rng.uniform(0.2, 0.35), 0.06)
            xo = s * (PIER[1] + 0.001)
            W.salt_line(b, rng, W.along_z(xo), (s, 0, 0), -PIER_Z, PIER_Z, TIDE_G)
    with b.node('panel'):
        panel(b, rng)
    return b


def tilted(y, z, deg=TILT):
    """Onde o ponto (y, z) da balança nivelada vai parar com o travessão girado `deg` graus."""
    a = math.radians(deg)
    dy, dz = y - PIVOT_Y, z
    return PIVOT_Y + dy * math.cos(a) - dz * math.sin(a), dy * math.sin(a) + dz * math.cos(a)


def orange(p, c):
    """A tira do estribo do recipiente."""
    return p.z > 0.8


TINT_B = W.make_tint(tide=TIDE_B, salt=0.08, orange=orange, dry_wood=(0.62, 0.6, 0.55), wet_wood=(0.42, 0.46, 0.38))
TINT_G = W.make_tint(tide=TIDE_G, salt=0.08, dry_wood=(0.62, 0.6, 0.55), wet_wood=(0.42, 0.46, 0.38))


def tint(piece, mat, p, n, c):
    return (TINT_G if piece == 'sluice-gate' else TINT_B)(piece, mat, p, n, c)


def nest_children():
    """
    Antes de exportar: o recipiente e o contrapeso viram filhos do travessão (no .glb, nós filhos do
    `sluice-balance_beam`), para girarem junto quando o jogo gira o travessão.
    """
    original = export.export_glb

    def wrapped(path, objects, *args, **kw):
        import bpy
        beam_ob = bpy.data.objects['sluice-balance_beam']
        for name in ('sluice-balance_basin', 'sluice-balance_weight'):
            ob = bpy.data.objects[name]
            ob.parent = beam_ob
            ob.matrix_parent_inverse.identity()
        return original(path, objects, *args, **kw)

    export.export_glb = wrapped


if __name__ == '__main__':
    pieces = [build_balance(), build_gate()]
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    nest_children()
    CLOSE = [
        ('basin', dict(az=35, el=25, center=(0.0, 0.9, BASIN_Z), size=1.6)),
    ]
    finish(pieces, name='sluice-balance', budget=2800, gap=3.0, closeups=CLOSE, tint=tint, color_steps=32)
    shots = [
        ('down', dict(az=-90, el=6, center=(0.0, 1.2, 0.0), size=4.2, piece='sluice-balance'),
         lambda: W.turn_node('sluice-balance_beam', (0, PIVOT_Y, 0), TILT)),
        ('gate-open', dict(az=30, el=15, center=(0.0, 3.0, 0.0), size=7.0, piece='sluice-gate'),
         lambda: W.translate_node('sluice-gate_panel', RISE)),
    ]
    W.render_shots('sluice-balance', shots)
    drop = BASIN_Z * math.sin(math.radians(TILT))
    print(f'SLUICE_BALANCE pivo_travessao=(0, {PIVOT_Y}, 0) recipiente=(0, z={BASIN_Z}) boca={BASIN_RIM} '
          f'(abaixado {TILT} graus: desce {drop:.2f} m) comporta_vao={2 * GW}x{GH} tabua_sobe={RISE}')
