"""
Moinho d'água (suisha-goya): cabana de 2 x 2 ken sobre base alta de pedra, onde o arroz é pilado,
com telhado de palha de duas águas (cumeeira ao longo de z, empenas na frente e no fundo). Na
lateral direita (+x) fica a roda de madeira de 3,2 m, num canal de pedra; o eixo entra na parede e
apoia, do lado de fora, numa torre de quatro pilares sobre a borda do canal. A mesma torre segura a
ponta da calha, que vem de trás (-z) sobre um cavalete e despeja no alto da roda. Na frente, a base
avança num patamar com um degrau de pedra; ao lado da porta ficam os fardos de arroz, os sacos de
farinha, um barril e, no chão, o pilão de pedra (usu) com a mão de pilão (kine).

Kit 2 (detalhado): palha com rolos no beiral e nas beiradas da empena, caibros, travessas da
cumeeira chanfradas com amarras e as varas cruzadas nas pontas; pilares de quina chanfrada, saia
de tábuas com mata-juntas e a régua de cima, janelas com moldura e grade de ripas de verdade, porta
com batentes, lanterna de papel num braço ao lado da porta. A roda tem aros de verdade (anéis com
espessura, redondos), raios chanfrados, pás com espessura que passam um pouco do aro, cubo com
cintas de ferro e cunhas; o eixo é roliço e apoia em mancais de pedra (na parede e na torre). A
calha ganha os jugos (cintas de madeira em U) e mãos-francesas embaixo; a torre e o cavalete têm
pilares roliços sobre pedras e contraventamento em X. Fardos com tampas e amarras, sacos de
farinha amarrados, barril de aduelas com arcos de bambu, pilão de pedra torneado. A colisão é a
mesma da versão anterior (14 sólidos).

Jogo: a Nagi sobe o degrau até a porta e não entra. A roda é a única parte abaixo do chão (desce
0,5 m no canal); a colisão dela são três caixas em degraus, que acompanham o círculo. A calha é
uma caixa fina: dá para andar em cima (nada da malha passa do topo dela). A palha é íngreme e sem
aba: escorrega. A roda não gira no jogo (é malha fixa, no mesmo nó da cabana).

Rodar:  blender -b -P tools/blender/build-watermill.py   (ou: npm run assets:build -- watermill)
Gera:   assets-src/watermill.blend, frontend/public/assets/models/watermill.glb,
        docs/previews/watermill.png (e os closes watermill-*.png)
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
K = S.KEN

# ---------- cabana ----------
X1 = Z1 = K                # meia largura e meia profundidade das paredes (2 x 2 ken)
FOOT = 0.5                 # altura da base de pedra
PORCH = 0.9                # quanto a base avança na frente (patamar da porta)
PLATE = 3.0                # topo das paredes: o beiral grosso de palha deixa passar quem está no patamar
RAIL = 2.5                 # travessa acima da porta (porta de 2,0 m)
SKIRT = 1.4                # topo da saia de tábuas
# Beiral mais curto (a roda fica rente à parede) e capa de cumeeira menor, na medida da cabana
ROOF = dict(S.ROOF_THATCH, overhang=0.5, verge=0.4, ridge=(0.56, 0.26))
DOOR_X = -K / 2            # meio do vão da porta
STEP_W = 1.3
POST = 0.18                # pilares de quina chanfrada (só malha: a colisão do corpo é um bloco)

# ---------- roda ----------
WR = 1.6                   # raio (3,2 m de diâmetro)
WY = WR - 0.5              # eixo: a roda desce 0,5 m abaixo do chão
WZ = -0.5                  # eixo fora do pilar do meio da parede (entra no vão de trás)
WX0, WX1 = 2.6, 3.1        # faces de dentro e de fora (0,5 m de largura)
WXC = (WX0 + WX1) / 2
RIM_IN = 1.44              # raio de dentro dos aros
RIM_T = 0.07               # espessura de cada aro (em x)
RIM_N = 24                 # lados de cada aro
BLADES = 16                # pás
BLADE_IN = 1.26            # onde as pás começam
BLADE_OUT = WR + 0.03      # as pás passam um pouco do aro
SPOKES = 8                 # raios de cada lado
HUB_R, AXLE_R = 0.24, 0.12

# ---------- canal ----------
CANAL = (2.52, 3.18)       # paredes de dentro do canal (x)
CURB = (X1 + 0.2, 3.5)     # bordas de pedra: da base da cabana até depois da torre
CURB_H = 0.1
CANAL_Z = (WZ - 2.0, WZ + 2.0)

# ---------- torre do eixo e calha ----------
TOWER_Z = (WZ - 0.6, WZ + 0.6)      # os dois pórticos, um de cada lado do eixo
TOWER_X = (2.44, 3.3)               # pilares de dentro (entre a base e a roda) e de fora
PILLAR = 0.12
FLUME_TOP = 3.05                    # borda da calha: a Nagi alcança do chão (até ~3,1 m), na ponta de trás
FLUME_H = 0.24
FLUME_W = 0.44
FLUME_Y = FLUME_TOP - FLUME_H       # fundo da calha = topo das travessas (11 cm acima da roda)
BOARD = 0.04
TRESTLE_Z = -3.9                    # cavalete de trás, bem na ponta da calha
# De trás até logo depois do alto da roda. A ponta de trás passa só 5 cm do cavalete: assim a borda
# de pendurar é a ponta da calha (por baixo da calha, contra o cavalete, não há borda)
FLUME_Z = (TRESTLE_Z - 0.12, TOWER_Z[1] + 0.1)

WATER_UV = (0.31, 0.47)             # um ponto só da madeira escura: água lisa, sem veio


# =================== auxiliares (peças que o kit não tem) ===================
def drum(b, mat, c0, c1, r0, r1=None, sides=8, cap0=None, cap1=None, apothem=True):
    """
    Tronco de prisma regular do centro `c0` (raio r0) ao centro `c1` (raio r1), em qualquer direção,
    com as faces viradas para os eixos. O veio segue o comprimento. cap0/cap1: material da tampa.
    """
    r1 = r0 if r1 is None else r1
    c0, c1 = Vector(c0), Vector(c1)
    axis = (c1 - c0).normalized()
    u = axis.cross(Vector((0, 1, 0)))
    if u.length < 1e-4:
        u = Vector((1, 0, 0))
    u.normalize()
    w = axis.cross(u)
    k = 1 / math.cos(math.pi / sides) if apothem else 1.0

    def ring(c, r):
        return [c + (u * math.cos(2 * math.pi * (i + 0.5) / sides) + w * math.sin(2 * math.pi * (i + 0.5) / sides)) * r * k
                for i in range(sides)]

    low, high = ring(c0, r0), ring(c1, r1)
    seg = (low[0] - low[1]).length / T
    length = (c1 - c0).length / T
    for i in range(sides):
        j = (i + 1) % sides
        mid = (low[i] + low[j]) / 2 - c0
        b.quad(mat, [low[i], low[j], high[j], high[i]],
               [(i * seg, 0), ((i + 1) * seg, 0), ((i + 1) * seg, length), (i * seg, length)], out=mid)
    for cap, pts, c, out in ((cap0, low, c0, -axis), (cap1, high, c1, axis)):
        if cap:
            b.quad(cap, pts, [((p - c).dot(u) / T + 0.25, (p - c).dot(w) / T + 0.25) for p in pts], out=out)


def wheel_point(angle, r, x, side=0.0):
    """Ponto no plano da roda: ângulo a partir da frente (+z) subindo, raio, e desvio de lado."""
    s, c = math.sin(angle), math.cos(angle)
    return Vector((x, WY + r * s + side * c, WZ + r * c - side * s))


def tube_x(b, mat, x0, x1, r, n=12, caps=True, y=WY, z=WZ):
    """Cilindro liso deitado ao longo de x (eixo, cubo, cintas), centrado em (y, z)."""
    AD.rope(b, mat, [(x0, y, z), (x1, y, z)], r, n=n, caps=caps)


def rim(b, xa, xb):
    """
    Aro: anel de RIM_N lados entre xa e xb, do raio RIM_IN ao WR, com as faces de fora e de dentro
    lisas (lê redondo) e os dois lados planos.
    """
    step = 2 * math.pi / RIM_N
    angles = [i * step for i in range(RIM_N)]
    for r, sign in ((WR, 1), (RIM_IN, -1)):
        P = [[wheel_point(a, r, x) for a in angles] for x in (xa, xb)]
        arc = r * step / T
        UV = [[(x / T, j * arc) for j in range(RIM_N + 1)] for x in (xa, xb)]
        mid = (P[0][0] + P[0][1] + P[1][0]) / 3
        center = Vector((mid.x, WY, WZ))
        inside = center if sign > 0 else mid + (mid - center) * 4   # a de dentro olha para o eixo
        AD.grid(b, S.DARK, P, UV, smooth=True, closed=True, inside=inside)
    arc = (RIM_IN + WR) / 2 * step / T
    for x, out in ((xa, (-1, 0, 0)), (xb, (1, 0, 0))):
        for i, a0 in enumerate(angles):
            a1 = a0 + step
            b.quad(S.DARK, [wheel_point(a0, RIM_IN, x), wheel_point(a0, WR, x), wheel_point(a1, WR, x),
                            wheel_point(a1, RIM_IN, x)],
                   [(RIM_IN / T, i * arc), (WR / T, i * arc), (WR / T, (i + 1) * arc), (RIM_IN / T, (i + 1) * arc)],
                   out=out)


def plank(b, mat, angle, r0, r1, xa, xb, half, faces, grain='r'):
    """
    Tábua no plano da roda, do raio r0 ao r1 no ângulo dado, entre xa e xb, com meia espessura
    `half`. faces: 'x'/'X' = lados virados para -x/+x, 'u'/'U' = os dois flancos, 'E' = a ponta de
    fora. grain: 'r' = veio ao longo do raio, 'x' = de lado a lado.
    """
    def p(r, side, x):
        return wheel_point(angle, r, x, side * half)

    s, c = math.sin(angle), math.cos(angle)
    for key, x, out in (('x', xa, (-1, 0, 0)), ('X', xb, (1, 0, 0))):
        if key in faces:
            b.quad(mat, [p(r0, -1, x), p(r0, 1, x), p(r1, 1, x), p(r1, -1, x)],
                   [(0, r0 / T), (2 * half / T, r0 / T), (2 * half / T, r1 / T), (0, r1 / T)], out=out)
    for key, side in (('u', -1), ('U', 1)):
        if key in faces:
            uvs = [(xa / T, r0 / T), (xb / T, r0 / T), (xb / T, r1 / T), (xa / T, r1 / T)]
            if grain == 'x':
                uvs = [(v, u) for u, v in uvs]
            b.quad(mat, [p(r0, side, xa), p(r0, side, xb), p(r1, side, xb), p(r1, side, xa)], uvs,
                   out=(0, side * c, -side * s))
    if 'E' in faces:
        b.quad(mat, [p(r1, -1, xa), p(r1, 1, xa), p(r1, 1, xb), p(r1, -1, xb)],
               [(0, xa / T), (2 * half / T, xa / T), (2 * half / T, xb / T), (0, xb / T)], out=(0, s, c))


def water(b, x0, x1, z0, z1, y):
    """Lâmina d'água escura (como a do poço)."""
    b.quad(S.DARK, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [WATER_UV] * 4, out=(0, 1, 0))


def wall_frame(a, c):
    """Do vão (a, c) da parede: origem, direção ao longo e normal para fora (paredes nos eixos)."""
    a, c = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    along = (c - a).normalized()
    n = Vector((0, 1, 0)).cross(along)
    mid = (a + c) / 2
    if n.dot(mid) < 0:
        n = -n
    return a, along, n, (c - a).length


def wall_box(b, mat, a, c, u0, u1, y0, y1, d0, d1, along='y'):
    """
    Caixa encostada numa parede: de u0 a u1 metros ao longo do vão (a, c), de y0 a y1 e de d0 a d1
    para fora da parede. Sem a face de trás (contra a parede).
    """
    o, t, n, _ = wall_frame(a, c)
    if along == 'h':                 # veio ao longo da parede
        along = 'x' if abs(t.x) > 0.5 else 'z'
    p0, p1 = o + t * u0 + n * d0, o + t * u1 + n * d1
    lo = (min(p0.x, p1.x), y0, min(p0.z, p1.z))
    hi = (max(p0.x, p1.x), y1, max(p0.z, p1.z))
    back = {(1, 0): 'x', (-1, 0): 'X', (0, 1): 'z', (0, -1): 'Z'}[(round(n.x), round(n.z))]
    faces = ''.join(f for f in 'xXyYzZ' if f != back)
    b.box(mat, lo, hi, along=along, faces=faces)


# =================== partes ===================
def wheel(b):
    """
    Roda: dois aros redondos, 8 raios chanfrados de cada lado (saindo do cubo), 16 pás com
    espessura entre os aros, cubo com cintas de ferro e cunhas, e o eixo roliço.
    """
    rim(b, WX0, WX0 + RIM_T)
    rim(b, WX1 - RIM_T, WX1)
    # Raios: chanfrados, do cubo até dentro do aro (a ponta enterra nele)
    for xc in (WX0 + RIM_T / 2, WX1 - RIM_T / 2):
        for i in range(SPOKES):
            a = (i + 0.5) * 2 * math.pi / SPOKES
            AD.chamfer_beam(b, S.DARK, wheel_point(a, HUB_R - 0.04, xc), wheel_point(a, RIM_IN + 0.05, xc),
                            RIM_T - 0.02, 0.1, cut=0.22, ends=False)
    # Pás: tábuas com espessura entre os aros, passando um pouco da borda (a de cima fica de pé)
    for i in range(BLADES):
        a = math.pi / 2 + i * 2 * math.pi / BLADES
        plank(b, S.WOOD, a, BLADE_IN, WR - 0.01, WX0 + RIM_T, WX1 - RIM_T, 0.018, 'uU', grain='x')
        # a ponta que passa do aro vai de face a face da roda
        plank(b, S.WOOD, a, WR - 0.01, BLADE_OUT, WX0, WX1, 0.018, 'xXuUE', grain='x')
    # Cubo: tambor com as bordas chanfradas
    AD.rope(b, S.DARK, [(WX0 - 0.09, WY, WZ), (WX0 - 0.06, WY, WZ), (WX1 + 0.06, WY, WZ), (WX1 + 0.09, WY, WZ)],
            [HUB_R - 0.04, HUB_R, HUB_R, HUB_R - 0.04], n=12, caps=True)
    # Eixo roliço: sai da parede, atravessa o cubo e passa do mancal de fora
    tube_x(b, S.WOOD, X1 - 0.02, TOWER_X[1] + 0.3, AXLE_R, n=10)
    with b.details():
        # Cintas de ferro no cubo e cunhas entre os raios
        for x in (WX0 - 0.04, WXC, WX1 + 0.04):
            tube_x(b, S.BRONZE, x - 0.025, x + 0.025, HUB_R + 0.012, n=12, caps=False)
        for xc in (WX0 + RIM_T / 2, WX1 - RIM_T / 2):
            for i in range(SPOKES):
                a = i * 2 * math.pi / SPOKES
                plank(b, S.WOOD, a, HUB_R - 0.02, HUB_R + 0.07, xc - 0.025, xc + 0.025, 0.03, 'xXuUE')
        # Ponteira de ferro na ponta do eixo e chapas nas emendas dos aros
        tube_x(b, S.BRONZE, TOWER_X[1] + 0.22, TOWER_X[1] + 0.31, AXLE_R + 0.012, n=10)
        for xa, xb in ((WX0 - 0.012, WX0 + RIM_T + 0.012), (WX1 - RIM_T - 0.012, WX1 + 0.012)):
            for i in range(8):
                a = math.pi / 2 + math.pi / BLADES + i * 2 * math.pi / 8   # entre duas pás
                plank(b, S.BRONZE, a, RIM_IN - 0.01, WR + 0.01, xa, xb, 0.03, 'xXE')

    # Colisão: três caixas em degraus, do chão para cima, acompanhando o círculo
    for half_z, top in ((0.66, WY + WR), (1.0, WY + math.sqrt(WR * WR - 1.0)), (WR, WY + 0.7)):
        b.col_box((WX0, 0, WZ - half_z), (WX1, top, WZ + half_z))


def wall_bearing(b):
    """Mancal de pedra na parede: bloco de granito com o eixo entrando e um colar de madeira."""
    b.box(S.GRANITE, (X1, WY - 0.26, WZ - 0.26), (X1 + 0.1, WY + 0.26, WZ + 0.26), along='z', faces='XyYzZ')
    with b.details():
        b.box(S.GRANITE, (X1, WY - 0.32, WZ - 0.3), (X1 + 0.12, WY - 0.26, WZ + 0.3), faces='XYzZ')  # mísula
        tube_x(b, S.DARK, X1 + 0.1, X1 + 0.16, AXLE_R + 0.04, n=10)


def canal(b):
    """Canal da roda: duas bordas de pedra rentes ao chão e a água escura entre elas."""
    z0, z1 = CANAL_Z
    b.box(S.STONE, (CURB[0], 0, z0), (CANAL[0], CURB_H, z1), faces='XYzZ')
    b.box(S.STONE, (CANAL[1], 0, z0), (CURB[1], CURB_H, z1), faces='xXYzZ')
    water(b, CANAL[0], CANAL[1], z0, z1, 0.03)
    with b.details():
        # Cantos das bordas de granito lavrado, um palmo acima da água
        for x0, x1 in ((CANAL[0] - 0.08, CANAL[0] + 0.01), (CANAL[1] - 0.01, CANAL[1] + 0.08)):
            b.box(S.GRANITE, (x0, CURB_H, z0), (x1, CURB_H + 0.03, z1), along='z', faces='xXYzZ')


def x_brace(b, mat, p0, p1, q0, q1, w=0.06, h=0.05):
    """Duas mãos em X (de p0 a p1 e de q0 a q1), a segunda deslocada para não cruzar a primeira."""
    b.beam(mat, p0, p1, w, h)
    b.beam(mat, q0, q1, w, h)


def tower(b):
    """Torre sobre o canal: dois pórticos que seguram a ponta da calha e, do lado de fora, o mancal do eixo."""
    xi, xo = TOWER_X
    top = FLUME_Y
    for z in TOWER_Z:
        for x in (xi, xo):
            b.post(x, z, CURB_H + 0.1, top - 0.12, size=PILLAR, col=False, shape='round')
            AD.stone_base(b, x, z, CURB_H - 0.01, CURB_H + 0.12, 0.11, 0.085)
        # Travessa do topo, chanfrada, com as pontas passando dos pilares
        AD.chamfer_beam(b, S.DARK, (xi - 0.16, top - 0.06, z), (xo + 0.16, top - 0.06, z), 0.12, 0.12)
    # Viga do mancal entre os pilares de fora, com o mancal de pedra e o eixo deitado em cima
    seat = WY - AXLE_R
    b.box(S.DARK, (xo - 0.07, seat - 0.3, TOWER_Z[0]), (xo + 0.07, seat - 0.14, TOWER_Z[1]), along='z', faces='xXyY')
    b.box(S.STONE, (xo - 0.07, seat - 0.14, WZ - 0.24), (xo + 0.07, seat + 0.02, WZ + 0.24), faces='xXyYzZ')
    for s in (1, -1):   # bochechas de pedra dos dois lados do eixo
        b.box(S.STONE, (xo - 0.07, seat + 0.02, WZ + s * 0.13 - 0.06), (xo + 0.07, seat + 0.2, WZ + s * 0.13 + 0.06),
              faces='xXYzZ')
    # Travessa alta entre os pilares de fora (contraventamento)
    b.box(S.DARK, (xo - 0.04, 2.05, TOWER_Z[0]), (xo + 0.04, 2.17, TOWER_Z[1]), along='z', faces='xXyY')
    with b.details():
        # X no plano dos pilares de fora (dentro da placa de colisão): embaixo e no meio
        za, zb = TOWER_Z[0] + 0.05, TOWER_Z[1] - 0.05
        for y0, y1 in ((CURB_H + 0.25, seat - 0.32), (seat + 0.24, 2.03)):
            x_brace(b, S.DARK, (xo - 0.015, y0, za), (xo - 0.015, y1, zb), (xo + 0.015, y0, zb), (xo + 0.015, y1, za),
                    w=0.045, h=0.07)
        # Mãos-francesas no alto dos pilares de dentro (acima de 2,2 m), segurando a travessa
        for z in TOWER_Z:
            for s in (1, -1):
                b.beam(S.DARK, (xi + s * 0.04, 2.3, z), (xi + s * 0.3, top - 0.12, z), 0.05, 0.07)
        # Cunhas sobre as travessas, onde a calha apoia
        for z in TOWER_Z:
            for x in (WXC - FLUME_W / 2 - 0.05, WXC + FLUME_W / 2 + 0.05):
                b.box(S.WOOD, (x - 0.035, top, z - 0.05), (x + 0.035, top + 0.12, z + 0.05), faces='xXzZY')
    # Colisão: o lado de fora da torre é uma placa só (atrás dela está a roda)
    h = PILLAR / 2 + 0.01
    b.col_box((xo - h, 0, TOWER_Z[0] - h), (xo + h, top, TOWER_Z[1] + h))


def trestle(b, z):
    """Cavalete da calha: dois pilares roliços sobre pedras, travessa em cima, amarração e X embaixo."""
    xi, xo = WXC - 0.42, WXC + 0.42
    top = FLUME_Y
    for x in (xi, xo):
        AD.stone_base(b, x, z, -0.02, 0.14, 0.17, 0.12, n=8)
        b.post(x, z, 0.12, top - 0.12, size=PILLAR, col=False, shape='round')
    AD.chamfer_beam(b, S.DARK, (xi - 0.16, top - 0.06, z), (xo + 0.16, top - 0.06, z), 0.12, 0.12)
    b.box(S.DARK, (xi, 1.25, z - 0.035), (xo, 1.37, z + 0.035), along='x', faces='yYzZ')
    with b.details():
        x_brace(b, S.DARK, (xi, 0.3, z - 0.02), (xo, 1.22, z - 0.02), (xo, 0.3, z + 0.02), (xi, 1.22, z + 0.02),
                w=0.07, h=0.04)
        # Mãos-francesas para o lado da calha (atrás do cavalete ela já acaba), acima de 2,2 m
        for x in (xi, xo):
            b.beam(S.DARK, (x, 2.3, z + 0.04), (x, top - 0.04, z + 0.36), 0.05, 0.06)
        b.box(S.WOOD, (xi - 0.06, top - 0.04, z + 0.31), (xo + 0.06, top, z + 0.41), along='x', faces='xXyzZ')
    h = PILLAR / 2 + 0.01
    b.col_box((xi - h, 0, z - h), (xo + h, top, z + h))


def flume(b):
    """
    Calha: cocho de três tábuas em U, com água dentro, aberta nas duas pontas; por fora, os jugos de
    madeira (duas ripas de lado e uma por baixo) a cada 0,6 m. Nada passa do topo da calha.
    """
    z0, z1 = FLUME_Z
    x0, x1 = WXC - FLUME_W / 2, WXC + FLUME_W / 2
    y0, y1 = FLUME_Y, FLUME_TOP
    level = y1 - 0.08                                   # nível da água
    b.box(S.WOOD, (x0, y0, z0), (x1, y1, z1), along='z', faces='xXy')
    for xa, xb, inner in ((x0, x0 + BOARD, 'X'), (x1 - BOARD, x1, 'x')):
        b.box(S.WOOD, (xa, level, z0), (xb, y1, z1), along='z', faces=inner + 'Y')
        b.box(S.WOOD, (xa, y0, z0), (xb, y1, z1), faces='zZ')          # topos das tábuas de lado
    b.box(S.WOOD, (x0 + BOARD, y0, z0), (x1 - BOARD, y0 + BOARD, z1), along='x', faces='zZ')
    water(b, x0 + BOARD, x1 - BOARD, z0, z1, level)
    for z, out in ((z0, -1), (z1, 1)):                                 # a água vista de frente, nas pontas
        b.quad(S.DARK, [(x0 + BOARD, y0 + BOARD, z), (x1 - BOARD, y0 + BOARD, z), (x1 - BOARD, level, z),
                        (x0 + BOARD, level, z)], [WATER_UV] * 4, out=(0, 0, out))
    with b.details():
        n = max(2, round((z1 - z0) / 0.6))
        for k in range(n + 1):
            z = z0 + 0.08 + (z1 - z0 - 0.16) * k / n
            for xa, xb, faces in ((x0 - 0.03, x0, 'xyzZ'), (x1, x1 + 0.03, 'Xyz')):
                b.box(S.DARK, (xa, y0 - 0.03, z - 0.04), (xb, y1 - 0.015, z + 0.04), faces=faces + 'Y')
            b.box(S.DARK, (x0 - 0.03, y0 - 0.04, z - 0.04), (x1 + 0.03, y0, z + 0.04), along='x', faces='xXyzZ')
        # Bica na ponta de cima da roda: tábua que avança e guia a água
        b.box(S.WOOD, (x0 + 0.06, y0 - 0.02, z1 - 0.02), (x1 - 0.06, y0 + 0.02, z1 + 0.22), along='z', faces='xXyYZ')
    b.col_box((x0, y0, z0), (x1, y1, z1))


def tawara(b, cx, cy, z0, z1, r):
    """Fardo de palha de arroz (tawara) deitado ao longo de z: corpo abaulado, tampas e amarras."""
    zs = [z0 + 0.02, z0 + 0.08, z0 + 0.2, (z0 + z1) / 2, z1 - 0.2, z1 - 0.08, z1 - 0.02]
    rs = [r * k for k in (0.8, 0.94, 1.0, 1.03, 1.0, 0.94, 0.8)]
    AD.rope(b, S.THATCH, [(cx, cy, z) for z in zs], rs, n=10, caps=False, swap_uv=True)
    with b.details():
        for za, zb in ((z0, z0 + 0.03), (z1 - 0.03, z1)):              # tampas (sandawara)
            AD.rope(b, S.THATCH, [(cx, cy, za), (cx, cy, zb)], r * 0.86, n=10, caps=True)
        for z in (z0 + 0.14, (z0 + z1) / 2, z1 - 0.14):                 # amarras de corda
            AD.rope(b, S.DARK, [(cx, cy, z - 0.012), (cx, cy, z + 0.012)], r * 1.03 + 0.008, n=10)


def rice_bales(b, z0, z1):
    """Três fardos empilhados, com a boca para a frente."""
    r = 0.19
    for cx, cy in ((0.37, FOOT + r), (0.77, FOOT + r), (0.57, FOOT + r + 0.33)):
        tawara(b, cx, cy, z0, z1, r)


def sack(b, x, z, h, lean, turn=0.0):
    """
    Saco de farinha de pano claro: corpo achatado e barrigudo (seção oval), ombro caído, a boca
    franzida e amarrada e o tufo de pano por cima, um pouco tombado (`lean` = dx, dz no topo).
    """
    n = 10
    # (altura relativa, meia largura, meia espessura)
    rows = [(0.0, 0.13, 0.1), (0.06, 0.16, 0.125), (0.35, 0.17, 0.13), (0.62, 0.155, 0.115), (0.8, 0.1, 0.08),
            (0.88, 0.045, 0.04), (0.92, 0.04, 0.035), (0.98, 0.07, 0.06), (1.06, 0.02, 0.02)]
    cs, sn = math.cos(turn), math.sin(turn)
    P, UV = [], []
    for f, rx, rz in rows:
        y = FOOT + h * f
        ox, oz = x + lean[0] * f * f, z + lean[1] * f * f      # o topo cede mais que a base
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            u, v = rx * math.cos(a), rz * math.sin(a)
            ring.append(Vector((ox + u * cs - v * sn, y, oz + u * sn + v * cs)))
        P.append(ring)
        UV.append([(j * 0.11 / T * 2, y / T) for j in range(n + 1)])
    AD.grid(b, S.PLASTER, P, UV, smooth=True, closed=True, inside=(x, FOOT + h * 0.35, z))
    b.quad(S.PLASTER, P[0], out=(0, -1, 0))
    with b.details():
        yt = FOOT + h * 0.9
        ox, oz = x + lean[0] * 0.81, z + lean[1] * 0.81
        AD.lathe(b, S.THATCH, ox, oz, [(0.05, yt - 0.025), (0.05, yt + 0.02)], n=8)


def barrel(b, x, z):
    """Barril de aduelas abaulado, com três arcos de bambu trançado e tampa."""
    h = 0.76
    prof = [(0.26, FOOT), (0.29, FOOT + 0.2), (0.3, FOOT + h * 0.5), (0.29, FOOT + h - 0.2), (0.27, FOOT + h)]
    AD.lathe(b, S.WOOD, x, z, prof, n=12, caps='Y')
    with b.details():
        AD.lathe(b, S.WOOD, x, z, [(0.25, FOOT + h), (0.255, FOOT + h + 0.025)], n=12, caps='Y')   # tampa
        for f in (0.12, 0.3, 0.82):
            y0 = FOOT + h * f
            r = 0.012 + (0.26 + 0.04 * math.sin(math.pi * min(1.0, f + 0.05)))
            AD.lathe(b, S.BAMBOO, x, z, [(r, y0), (r, y0 + 0.05)], n=12)


def mortar(b, x, z):
    """
    Pilão de pedra (ishi-usu) torneado: pé largo, cintura, bojo e a boca cavada; a mão de pilão
    (kine), com a cabeça de pé dentro da boca e o cabo deitado até a beira do patamar.
    """
    top = 0.58
    prof = [(0.27, 0.0), (0.28, 0.05), (0.25, 0.1), (0.2, 0.22), (0.21, 0.32), (0.27, 0.46), (0.29, 0.54), (0.28, top)]
    AD.lathe(b, S.GRANITE, x, z, prof, n=12, sharp=(1, 2))
    n, r_in, bottom = 12, 0.2, 0.4
    k = 2 * math.pi / n

    def ring(r, y):
        return [Vector((x + r * math.sin((i + 0.5) * k), y, z + r * math.cos((i + 0.5) * k))) for i in range(n)]

    outer, lip, low = ring(0.28, top), ring(r_in, top), ring(0.12, bottom)
    for i in range(n):
        j = (i + 1) % n
        b.quad(S.GRANITE, [lip[i], lip[j], outer[j], outer[i]], out=(0, 1, 0))
        inward = Vector((x, 0, z)) - Vector((lip[i].x, 0, lip[i].z))
        b.quad(S.DARK, [low[i], low[j], lip[j], lip[i]], out=inward + Vector((0, 0.5, 0)))
    b.quad(S.DARK, low, out=(0, 1, 0))
    # Mão de pilão: a cabeça dentro da boca, o cabo encostado na base de pedra
    with b.details():
        AD.rope(b, S.DARK, [(x - 0.02, 0.44, z - 0.02), (x - 0.02, 0.48, z - 0.02), (x - 0.02, 0.84, z - 0.02),
                            (x - 0.02, 0.88, z - 0.02)], [0.06, 0.075, 0.075, 0.06], n=8, caps=True)
        AD.rope(b, S.WOOD, [(x - 0.02, 0.76, z + 0.12), (x - 0.02, 0.86, z - 0.55)], 0.026, n=6, caps=True)
    b.col_box((x - 0.29, 0, z - 0.29), (x + 0.29, 0.58, z + 0.29))


def skirt_battens(b, a, c):
    """Saia de tábuas: mata-juntas a cada ~0,3 m e a régua de cima, entre os pilares."""
    _, _, _, length = wall_frame(a, c)
    u0, u1 = POST / 2 + 0.02, length - POST / 2 - 0.02
    n = max(2, round((u1 - u0) / 0.3))
    with b.details():
        for i in range(1, n):
            u = u0 + (u1 - u0) * i / n
            wall_box(b, S.DARK, a, c, u - 0.022, u + 0.022, FOOT + S.BEAM, SKIRT - 0.04, 0.0, 0.025)
    wall_box(b, S.DARK, a, c, POST / 2, length - POST / 2, SKIRT - 0.05, SKIRT + 0.02, 0.0, 0.05, along='h')


def window(b, a, c, y0, y1):
    """Janela de ripas: moldura com peitoril saliente, verga, batentes e as ripas de verdade na frente."""
    _, _, _, length = wall_frame(a, c)
    u0, u1 = 0.3, length - 0.3
    wall_box(b, S.DARK, a, c, u0 - 0.1, u1 + 0.1, y0 - 0.08, y0, 0.0, 0.09, along='h')     # peitoril
    wall_box(b, S.DARK, a, c, u0 - 0.06, u1 + 0.06, y1, y1 + 0.07, 0.0, 0.06, along='h')   # verga
    with b.details():
        for u in (u0 - 0.06, u1):                                                         # batentes
            wall_box(b, S.DARK, a, c, u, u + 0.06, y0, y1, 0.0, 0.06)
        n = round((u1 - u0) / 0.11)
        for i in range(1, n):
            u = u0 + (u1 - u0) * i / n
            wall_box(b, S.WOOD, a, c, u - 0.018, u + 0.018, y0, y1, 0.035, 0.07)
        wall_box(b, S.DARK, a, c, u0, u1, (y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, 0.07, 0.09, along='h')


def door(b, a, c):
    """Porta de tábuas: batentes, soleira de madeira e a argola de ferro."""
    _, _, _, length = wall_frame(a, c)
    with b.details():
        for u in (POST / 2, length - POST / 2 - 0.08):
            wall_box(b, S.DARK, a, c, u, u + 0.08, FOOT + S.BEAM, RAIL - S.BEAM / 2, 0.0, 0.05)
        o, t, nrm, _ = wall_frame(a, c)
        p = o + t * (length / 2 + 0.12) + nrm * 0.05
        AD.rope(b, S.BRONZE, [(p.x + 0.06 * math.sin(i * math.pi / 4), 1.45 + 0.06 * math.cos(i * math.pi / 4), p.z)
                              for i in range(9)], 0.008, n=4)


def ridge_dressing(b, ridge):
    """
    Cumeeira: sela de palha arredondada por cima da caixa da cumeeira (que o telhado desenha),
    descendo até as águas dos dois lados e amarrada com corda; em cima, as varas cruzadas em X
    (karasu-odori) com a vara comprida deitada nos cruzamentos.
    """
    y1 = ridge - ROOF['ridge'][1]                 # topo da palha, onde a caixa da cumeeira começa
    tp = math.tan(ROOF['pitch'])
    half = [(0.68, -0.68 * tp - 0.03), (0.52, -0.44), (0.4, -0.1), (0.36, 0.22), (0.24, 0.33), (0.0, 0.36)]
    prof = half + [(-x, y) for x, y in reversed(half[:-1])]

    def z_end(dy):   # ponta reta em cima (cobre a caixa) e recuando embaixo, junto das beiradas
        return 2.27 - 0.3 * max(0.0, -0.1 - dy)

    P = [[Vector((x, y1 + y, sz * z_end(y))) for x, y in prof] for sz in (-1, 1)]
    run, acc = [0.0], 0.0
    for (xa, ya), (xb, yb) in zip(prof, prof[1:]):
        acc += math.hypot(xb - xa, yb - ya)
        run.append(acc)
    UV = [[(sz * 2.27 / T, d / T) for d in run] for sz in (-1, 1)]
    AD.grid(b, S.THATCH, P, UV, smooth=True, inside=(0, y1 - 1.0, 0))
    for sz in (1, -1):                            # pontas, em faixas simétricas (cada uma é plana)
        for (xa, ya), (xb, yb) in zip(half, half[1:]):
            b.quad(S.THATCH, [(xa, y1 + ya, sz * z_end(ya)), (xb, y1 + yb, sz * z_end(yb)),
                              (-xb, y1 + yb, sz * z_end(yb)), (-xa, y1 + ya, sz * z_end(ya))], out=(0, 0.3, sz))
    cross = y1 + 0.78
    for z in (-1.95, -0.65, 0.65, 1.95):
        for s in (1, -1):
            foot = Vector((s * 0.3, y1 + 0.12, z))
            mid = Vector((0.0, cross, z))
            tip = mid + (mid - foot).normalized() * 0.32
            AD.rope(b, S.DARK, [foot, tip], 0.045, n=6, caps=True)
    AD.rope(b, S.DARK, [(0, cross + 0.08, -2.4), (0, cross + 0.08, 2.4)], 0.065, n=8, caps=True)
    with b.details():
        for z in (-1.3, 0.0, 1.3):                # amarras de corda escura em volta da sela
            AD.rope(b, S.DARK, [(x * 1.03, y1 + y + 0.02, z) for x, y in prof], 0.022, n=4)
        for sz in (1, -1):                        # rolo de palha arredondando a borda das pontas
            AD.rope(b, S.THATCH, [(x * 0.97, y1 + y - 0.02, sz * (z_end(y) - 0.04)) for x, y in prof], 0.07, n=6,
                    swap_uv=True)


def gable_vent(b, z, sign):
    """Respiro de treliça na empena, com moldura."""
    b.panel((-0.4, z), (0.4, z), PLATE + 0.45, PLATE + 1.2, 'lattice')
    with b.details():
        zo = z + sign * 0.03
        for y0, y1 in ((PLATE + 0.39, PLATE + 0.45), (PLATE + 1.2, PLATE + 1.26)):
            b.box(S.DARK, (-0.48, y0, min(z, zo + sign * 0.04)), (0.48, y1, max(z, zo + sign * 0.04)), along='x',
                  faces='xXyYzZ')
        for x in (-0.46, 0.4):
            b.box(S.DARK, (x, PLATE + 0.45, min(z, zo + sign * 0.03)), (x + 0.06, PLATE + 1.2, max(z, zo + sign * 0.03)),
                  faces='xXzZ')


def door_lantern(b):
    """Lanterna de papel num braço preso ao pilar do meio da frente, por cima do patamar (fundo a 2,3 m)."""
    with b.details():
        b.beam(S.DARK, (0.0, 2.92, Z1 + 0.06), (0.0, 2.92, Z1 + 0.42), 0.05, 0.06)
        b.beam(S.DARK, (0.0, 2.6, Z1 + 0.08), (0.0, 2.9, Z1 + 0.3), 0.04, 0.04)
        AD.paper_lantern(b, 0.0, 2.89, Z1 + 0.36, r=0.14, h=0.34, cord=0.08, n=8)


def build():
    b = Building('watermill')
    rect = (-X1, -Z1, X1, Z1)
    front_z = Z1 + PORCH

    # Base alta de pedra, que avança na frente e vira o patamar da porta, com um degrau de pedra
    b.base((-X1 - 0.2, -Z1 - 0.2, X1 + 0.2, front_z), h=FOOT)
    b.steps((DOOR_X, FOOT, front_z), '+z', STEP_W, rise=0.25, run=0.36, mat=S.STONE)
    # Capa de pedra lavrada na borda da base (só malha: passa 4 cm da colisão)
    bx0, bz0, bx1, bz1 = -X1 - 0.24, -Z1 - 0.24, X1 + 0.24, front_z + 0.04
    w, cy0, cy1 = 0.28, FOOT - 0.09, FOOT + 0.01
    b.box(S.GRANITE, (bx0, cy0, bz0), (bx1, cy1, bz0 + w), along='x', faces='xXzZY')
    b.box(S.GRANITE, (bx0, cy0, bz1 - w), (bx1, cy1, bz1), along='x', faces='xXzZY')
    for xa, xb in ((bx0, bx0 + w), (bx1 - w, bx1)):
        b.box(S.GRANITE, (xa, cy0, bz0 + w), (xb, cy1, bz1 - w), along='z', faces='xXY')

    # Estrutura escura de quinas chanfradas, saia de tábuas com mata-juntas e barro
    bays = b.frame(rect, FOOT, PLATE, 2, 2, rail=RAIL - FOOT, post=POST, post_shape='chamfer')
    for side in ('front', 'right', 'back', 'left'):
        for i, (a, c) in enumerate(bays[side]):
            if side == 'front' and i == 0:              # porta de tábuas
                b.wall(a, c, FOOT, RAIL, 'door')
                b.wall(a, c, RAIL, PLATE, S.EARTH)
                door(b, a, c)
                continue
            b.wall(a, c, FOOT, SKIRT, S.WOOD)
            b.wall(a, c, SKIRT, PLATE, S.EARTH)
            skirt_battens(b, a, c)
            if (side, i) in (('front', 1), ('left', 1), ('back', 0)):   # janelas de ripas
                b.panel(a, c, SKIRT + 0.12, RAIL - 0.12, 'lattice')
                window(b, a, c, SKIRT + 0.12, RAIL - 0.12)

    # Telhado de palha de duas águas, cumeeira ao longo de z, empenas de tábuas com respiro
    roof = b.roof(rect, PLATE, ROOF, axis='z', gable_mat=S.WOOD, detail=True)
    ridge = roof['ridge_y']
    for sign in (1, -1):
        gable_vent(b, sign * Z1, sign)
    ridge_dressing(b, ridge)

    # Roda, canal, torre do eixo, calha e o cavalete de trás
    canal(b)
    wheel(b)
    wall_bearing(b)
    tower(b)
    flume(b)
    trestle(b, TRESTLE_Z)

    # Ao lado da porta: fardos de arroz, sacos de farinha e barril no patamar, pilão no chão
    rice_bales(b, Z1 + 0.05, Z1 + 0.67)
    sack(b, 1.08, Z1 + 0.2, 0.5, (0.03, -0.04), turn=0.3)
    sack(b, 1.1, Z1 + 0.5, 0.44, (-0.05, 0.05), turn=-0.4)
    barrel(b, 1.52, Z1 + 0.4)
    b.col_box((0.16, FOOT, Z1), (1.86, FOOT + 0.8, Z1 + 0.72))
    mortar(b, 0.75, front_z + 0.5)
    door_lantern(b)
    return b


CLOSE = [
    ('wheel', dict(az=60, el=8, center=(2.9, 1.3, -0.5), size=3.8)),
    ('front', dict(az=20, el=10, center=(0.4, 1.4, 2.4), size=3.4)),
    ('flume', dict(az=110, el=12, center=(2.9, 2.2, -2.4), size=4.4)),
    ('ridge', dict(az=35, el=20, center=(0.0, 4.6, 1.2), size=3.4)),
]
finish(build(), budget=8000, sunk=('watermill',), closeups=CLOSE)
