"""
Hospedaria de dois andares (hatago): a maior casa da rua, onde os viajantes dormem. Térreo de
5 x 3 vãos sobre base de pedra baixa, com fachada de treliça, painéis de reboco com rodapé de tábuas
e a entrada no vão do meio (porta de correr com noren índigo); laterais e fundos de reboco com o
madeiramento aparente. Um telhadinho de telha (hisashi) corre pela frente e pelas duas laterais na
altura do piso de cima. O segundo andar é recuado meio vão na frente: no recuo fica a sacada, com
piso de tábuas e guarda-corpo, e os shoji atrás dela. Telhado principal de telha em irimoya, com os
cantos levantados. Nos fundos, a cozinha: um anexo baixo com telhado de uma água, lenha e um barril.

Kit 2 (detalhado): pilares chanfrados sobre pedras, telhado principal com telhas redondas, discos
no beiral, caibros, cumeeira em camadas com telhas de demônio e o gegyo nas empenas; o telhadinho
e a água da cozinha ganham as mesmas fiadas de telha (feitas aqui, porque roof() não faz saia em
três lados nem telhado de uma água), tábua de beiral e caibros. Na fachada: treliça (kōshi) de
ripas modeladas, portas de correr com moldura e almofada de tábua, noren curto preso acima da
porta, lanternas de caixa (kake-andon) encostadas na parede dos dois lados da entrada, janelas de
ripas com moldura em volta da casa, placa da hospedaria com moldura e telhadinho pendurada no
guarda-corpo, balaústres chanfrados, persianas de bambu (sudare) encostadas nos shoji e lanternas
de papel nos cantos do beiral principal. A colisão é a mesma da versão anterior.

Por onde a Nagi anda (ela não entra): do chão pendura na aba do telhadinho (frente ou laterais) e
sobe; pelas pontas abertas da sacada entra nela andando (ou pula o guarda-corpo); de pé na aba da
frente, do lado de fora do beiral de cima, pula, agarra o beiral do telhado principal e sobe até a
cumeeira. Pelos fundos: beiral da cozinha, água da cozinha e dali o beiral principal.
Os enfeites sem colisão ficam encostados nas paredes (até ~0,12 m para fora), dentro dos sólidos ou
mais de 2,2 m acima de onde ela pisa.

A origem fica no centro da planta inteira (com telhadinho e cozinha), por isso o corpo principal
está 0,7 m para a frente dela (ZC).

Rodar:  blender -b -P tools/blender/build-inn.py   (ou: npm run assets:build -- inn)
Gera:   assets-src/inn.blend, frontend/public/assets/models/inn.glb, docs/previews/inn.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
NX, NZ = 5, 3                      # vãos de frente e de fundo do térreo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes do térreo
ZC = 0.7                           # centro do corpo principal (a origem é o centro da planta toda)
ZF, ZB = ZC + Z1, ZC - Z1          # parede da frente e parede dos fundos
XS = [-X1 + i * K for i in range(NX + 1)]   # linhas dos pilares da frente
FOOT = 0.2                         # base de pedra
RAIL = 2.2                         # travessa acima da porta e das treliças do térreo
DADO = 0.95                        # topo do rodapé de tábuas

# Telhadinho (hisashi): placa reta de telha, na frente e nas laterais, presa na altura do piso de cima
H_OV = 1.1                         # quanto sai da parede do térreo
H_TAN = math.tan(math.radians(16))
H_TH = 0.14                        # espessura na borda
H_EAVE = 2.45                      # topo da borda do beiral
H_TOP = H_EAVE + H_OV * H_TAN      # onde a telha encosta na parede (~2,77 m)
H_LIP = H_EAVE + 0.45 * H_TAN      # aba plana de colisão (~2,58 m): é nela que a Nagi pendura e anda

# Segundo andar: recuado meio vão na frente (a sacada fica no recuo), alinhado nos lados e nos fundos
P1 = 2.73                          # topo da estrutura do térreo = pé da estrutura de cima
REC = K / 2                        # recuo da parede de cima
Z2 = ZF - REC                      # parede da frente do segundo andar
FLOOR2 = 2.81                      # piso da sacada (0,23 m acima da aba do telhadinho: ela sobe andando)
BALC_OUT = 0.2                     # quanto a sacada passa da parede do térreo, por cima das telhas
RAIL2 = FLOOR2 + 1.85              # travessa acima dos shoji
P2 = 5.36                          # topo das paredes de cima (a aba do beiral principal fica a ~5,33 m)
M_OV = 0.95                        # beiral do telhado principal: 1,06 m para dentro da borda do telhadinho
ZR = (ZB + Z2) / 2                 # eixo da cumeeira
# Irimoya com a quebra na fiada em que roof() já divide a colisão de um telhado curvo (dois troncos)
HIP = (S.ROOF_TILED['lip'] / ((Z2 - ZB) / 2 + M_OV) + 1.0) / 2

# Cozinha nos fundos: anexo baixo de dois vãos, com telhado de uma água encostado na parede
AX0, AX1 = XS[2], XS[4]
AXC = (AX0 + AX1) / 2
A_D = 2.0                          # profundidade
ZA = ZB - A_D                      # parede dos fundos do anexo
A_OV = 0.5                         # beiral
A_VERGE = 0.3                      # quanto o telhado passa das paredes laterais
A_TAN = 0.3                        # caimento (~17 graus)
A_TH = 0.12
A_TOP = 3.25                       # topo da telha na parede da casa
A_EAVE = A_TOP - (A_D + A_OV) * A_TAN        # topo da borda do beiral (2,50 m)
A_LIP = A_EAVE + 0.45 * A_TAN                # aba de colisão (~2,64 m)
A_PLATE = A_EAVE - A_TH + A_OV * A_TAN       # topo da parede dos fundos do anexo
A_BOARD = 1.45                     # topo das tábuas do anexo

# Kit 2
TR = S.TILE_R                      # raio da telha redonda
TP = S.TILE_PITCH                  # passo das fiadas (o mesmo que a textura arch-tile pinta)
RAFT_H = 0.06                      # altura dos caibros do telhadinho e da cozinha
POST_SHAPE = 'chamfer'             # pilares de quinas chanfradas


def wall_box(b, mat, a, c, y0, y1, depth, ends=True):
    """
    Caixa encostada por fora num pano de parede alinhado aos eixos, do ponto de planta `a` ao `c`,
    saindo `depth` (régua, travessa). Sem a face de trás; `ends=False` tira as pontas.
    """
    xa, xb = sorted((a[0], c[0]))
    za, zb = sorted((a[1], c[1]))
    if abs(a[1] - c[1]) < 1e-6:     # pano ao longo de x
        sign = 1 if za > b.center[1] else -1
        lo, hi = (xa, y0, za + min(0, sign * depth)), (xb, y1, za + max(0, sign * depth))
        faces, along = 'yY' + ('Z' if sign > 0 else 'z') + ('xX' if ends else ''), 'x'
    else:                           # pano ao longo de z
        sign = 1 if xa > b.center[0] else -1
        lo, hi = (xa + min(0, sign * depth), y0, za), (xa + max(0, sign * depth), y1, zb)
        faces, along = 'yY' + ('X' if sign > 0 else 'x') + ('zZ' if ends else ''), 'z'
    b.box(mat, lo, hi, along=along, faces=faces)


def part(a, c, f0, f1):
    """Trecho do pano a-c, das frações f0 a f1."""
    return ((a[0] + (c[0] - a[0]) * f0, a[1] + (c[1] - a[1]) * f0),
            (a[0] + (c[0] - a[0]) * f1, a[1] + (c[1] - a[1]) * f1))


def step(a, c, d):
    """Ponto a `d` metros de `a` na direção de `c`."""
    L = math.hypot(c[0] - a[0], c[1] - a[1])
    return (a[0] + (c[0] - a[0]) * d / L, a[1] + (c[1] - a[1]) * d / L)


def bars(b, a, c, y0, y1, pitch, w=0.03, depth=0.045, mat=S.DARK, skip=()):
    """Ripas verticais encostadas no pano a-c (treliça, janela de ripas), a cada ~`pitch` metros."""
    L = math.hypot(c[0] - a[0], c[1] - a[1])
    n = max(1, round(L / pitch))
    for i in range(n):
        u = (i + 0.5) / n * L
        if any(lo <= u <= hi for lo, hi in skip):
            continue
        wall_box(b, mat, step(a, c, u - w / 2), step(a, c, u + w / 2), y0, y1, depth)


def molding(b, a, c, y0, y1, w=0.06, depth=0.06, sill=0.085, mat=S.DARK):
    """Moldura em volta de uma abertura (a-c, y0-y1): verga, peitoril mais saliente e ombreiras."""
    a2, c2 = step(a, c, -w), step(c, a, -w)
    wall_box(b, mat, a2, c2, y1, y1 + w, depth)
    wall_box(b, mat, step(a, c, -w * 1.6), step(c, a, -w * 1.6), y0 - w, y0, sill)
    for p, q in ((a2, a), (c, c2)):
        wall_box(b, mat, p, q, y0, y1, depth * 0.85)


def slat_window(b, a, c, y0, y1, margin=0.2):
    """
    Janela de ripas (renji-mado) no meio de um vão: a treliça pintada fica atrás (é o que se vê de
    longe) e, no detalhe, a moldura saliente e as ripas quadradas na frente.
    """
    a2, c2 = part(a, c, margin, 1 - margin)
    b.panel(a2, c2, y0, y1, 'lattice')
    with b.details():
        molding(b, a2, c2, y0, y1)
        bars(b, a2, c2, y0, y1, 0.11, w=0.035, depth=0.05)
        wall_box(b, S.DARK, a2, c2, (y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, 0.035, ends=False)  # travessa


def barrel(b, x, z, r, h, sides=8):
    """Barril simples: prisma de aduelas com tampa escura e, no detalhe, dois aros."""
    ring = [(x + r * math.cos(2 * math.pi * (i + 0.5) / sides), z + r * math.sin(2 * math.pi * (i + 0.5) / sides))
            for i in range(sides)]
    for i, ((ax, az), (bx, bz)) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = math.hypot(bx - ax, bz - az) / T
        b.quad(S.WOOD, [(ax, 0, az), (bx, 0, bz), (bx, h, bz), (ax, h, az)],
               [(i * w, 0), ((i + 1) * w, 0), ((i + 1) * w, h / T), (i * w, h / T)],
               ((ax + bx) / 2 - x, 0, (az + bz) / 2 - z))
    b.quad(S.DARK, [(px, h, pz) for px, pz in ring], [(px / T, pz / T) for px, pz in ring], (0, 1, 0))
    with b.details():
        rr = r / math.cos(math.pi / sides) + 0.012     # passa por fora das quinas das aduelas
        for yh in (h * 0.18, h * 0.78):
            AD.lathe(b, S.DARK, x, z, [(rr, yh), (rr, yh + 0.045)], n=sides, smooth=False, sharp=())


# =================== telhas modeladas nas águas retas ===================
def tile_row(b, eave, top, up=(0, 1, 0)):
    """
    Uma fiada de telha redonda reta, do beiral (`eave`, ponto da superfície de cima, onde fica o
    disco) até `top`. É o mesmo meio-cano do telhado do kit (AD.half_roll), com duas estações.
    """
    eave, top = Vector(eave), Vector(top)
    along = (top - eave).normalized()
    up = Vector(up)
    n = (up - along * up.dot(along)).normalized()
    across = along.cross(n).normalized()
    stations = [(eave, along, across, n), (top, along, across, n)]
    AD.half_roll(b, S.TILE, stations, TR, end_disc=TR * 1.25)


def straight_rafter(b, a, c, w=0.07, h=RAFT_H):
    """Caibro reto do pé da parede (`a`) ao beiral (`c`), com o topo encostado no forro."""
    down = Vector((0, h / 2, 0))
    b.beam(S.DARK, Vector(a) - down, Vector(c) - down, w, h)


# =================== térreo ===================
def koshi(b, a, c, y0, y1):
    """Treliça de ripas (kōshi) num vão da fachada: régua em cima e embaixo e as ripas finas."""
    a2, c2 = step(a, c, S.POST / 2), step(c, a, S.POST / 2)
    bars(b, a2, c2, y0, y1, 0.072, w=0.028, depth=0.04)
    for ya, yb in ((y0 - 0.04, y0 + 0.02), (y1 - 0.02, y1 + 0.04)):
        wall_box(b, S.DARK, a2, c2, ya, yb, 0.055, ends=False)
    # duas travessas finas que amarram as ripas
    for yt in (y0 + (y1 - y0) * 0.36, y0 + (y1 - y0) * 0.72):
        wall_box(b, S.DARK, a2, c2, yt - 0.015, yt + 0.015, 0.03, ends=False)


def sliding_doors(b, a, c, y0, y1):
    """Duas folhas de correr: moldura de cada folha, travessa e a almofada de tábua embaixo."""
    a2, c2 = step(a, c, S.POST / 2), step(c, a, S.POST / 2)
    mid = part(a2, c2, 0.5, 0.5)[0]
    for k, (p, q) in enumerate(((a2, mid), (mid, c2))):
        d = 0.035 if k == 0 else 0.06      # a folha da direita corre por fora da outra
        s = 0.055
        for u0, u1 in ((p, step(p, q, s)), (step(q, p, s), q)):
            wall_box(b, S.DARK, u0, u1, y0, y1, d)
        wall_box(b, S.DARK, p, q, y1 - 0.07, y1, d, ends=False)
        wall_box(b, S.WOOD, step(p, q, s), step(q, p, s), y0, y0 + 0.5, d - 0.012, ends=False)   # almofada
        wall_box(b, S.DARK, step(p, q, s), step(q, p, s), y0 + 0.5, y0 + 0.56, d, ends=False)
        wall_box(b, S.DARK, step(p, q, s), step(q, p, s), y0, y0 + 0.06, d, ends=False)
        for f in (0.36, 0.64):    # duas ripas verticais finas no papel
            u = step(p, q, s + (math.hypot(q[0] - p[0], q[1] - p[1]) - 2 * s) * f)
            wall_box(b, S.DARK, step(u, q, -0.012), step(u, q, 0.012), y0 + 0.56, y1 - 0.07, d - 0.01)


def ground_floor(b):
    """Base, estrutura e paredes do térreo."""
    b.base((-X1 - 0.1, ZB - 0.1, X1 + 0.1, ZF + 0.1), h=FOOT, col=False)
    bays = b.frame((-X1, ZB, X1, ZF), FOOT, P1, NX, NZ, rail=RAIL - FOOT, col=False, post_shape=POST_SHAPE)
    b.col_box((-X1, 0, ZB), (X1, P1, ZF))       # base e térreo num bloco só (a Nagi não entra)
    front, right, back, left = bays['front'], bays['right'], bays['back'], bays['left']
    lintel = RAIL - S.BEAM / 2

    # Frente: reboco com rodapé nas pontas, treliça dos dois lados da entrada, porta de correr no meio
    for i in (0, 4):
        b.wall(*front[i], FOOT, DADO, S.WOOD)
        b.wall(*front[i], DADO, RAIL, S.PLASTER)
        wall_box(b, S.DARK, *front[i], DADO - 0.05, DADO + 0.06, 0.05, ends=False)
        slat_window(b, *front[i], DADO + 0.3, lintel - 0.2, margin=0.24)
    for i in (1, 3):
        b.wall(*front[i], FOOT, 0.72, S.WOOD)
        b.wall(*front[i], 0.72, lintel, 'lattice', panels=2)
        wall_box(b, S.DARK, *front[i], 0.66, 0.76, 0.06, ends=False)
        with b.details():
            koshi(b, *front[i], 0.78, lintel - 0.02)
    b.wall(*front[2], FOOT + S.BEAM, lintel, 'shoji', panels=2)
    with b.details():
        sliding_doors(b, *front[2], FOOT + S.BEAM, lintel)
    b.wall(front[0][0], front[4][1], RAIL, P1, S.PLASTER)

    # Laterais e fundos: reboco de alto a baixo, com mais uma travessa a meia altura
    for side, windows in ((right, (1,)), (left, (1,)), (back, (0, 4))):
        a, c = side[0][0], side[-1][1]
        b.wall(a, c, FOOT, P1, S.PLASTER)
        wall_box(b, S.DARK, a, c, 1.08, 1.2, 0.05, ends=False)
        for i in windows:
            slat_window(b, *side[i], 1.34, lintel - 0.14, margin=0.26)

    # Pedras sob os pilares (só malha, rente à base) e a pedra de soleira na entrada (rasa, sem colisão)
    with b.details():
        xs = [-X1 + i * K for i in range(NX + 1)]
        zs = [ZB + i * K for i in range(NZ + 1)]
        ring = [(x, z) for x in xs for z in (ZB, ZF)] + [(x, z) for z in zs[1:-1] for x in (-X1, X1)]
        for x, z in ring:
            AD.stone_base(b, x, z, FOOT - 0.02, FOOT + 0.09, 0.12, 0.1)
    b.box(S.GRANITE, (XS[2] + 0.1, 0, ZF + 0.1), (XS[3] - 0.1, 0.1, ZF + 0.62), faces='xXZY')
    return bays


def hisashi(b):
    """
    Telhadinho corrido (não existe no kit: roof() não faz saia em só três lados): placas retas de
    telha na frente e nas laterais, forro escuro, tábua de beiral e, no detalhe, as fiadas de telha
    redonda com os discos, os espigões dos dois cantos da frente, os caibros e a mão francesa de
    cada pilar da frente até a terça do beiral. Colisão: uma aba plana só.
    """
    xo, zo = X1 + H_OV, ZF + H_OV
    v1 = math.hypot(H_OV, H_TOP - H_EAVE) / T
    slabs = [([(-xo, zo), (xo, zo), (X1, ZF), (-X1, ZF)], [(-xo / T, 0), (xo / T, 0), (X1 / T, v1), (-X1 / T, v1)],
              (0, 1, 0.3))]
    for s in (1, -1):
        slabs.append(([(s * xo, ZB), (s * xo, zo), (s * X1, ZF), (s * X1, ZB)],
                      [(ZB / T, 0), (zo / T, 0), (ZF / T, v1), (ZB / T, v1)], (s * 0.3, 1, 0)))
    for plan, uvs, out in slabs:
        ys = (H_EAVE, H_EAVE, H_TOP, H_TOP)
        b.quad(S.TILE, [(x, y, z) for (x, z), y in zip(plan, ys)], uvs, out)
        b.quad(S.DARK, [(x, y - H_TH, z) for (x, z), y in zip(plan, ys)], uvs, (0, -1, 0))
        (ax, az), (bx, bz) = plan[0], plan[1]      # tábua do beiral
        length = math.hypot(bx - ax, bz - az) / T
        b.quad(S.DARK, [(ax, H_EAVE, az), (bx, H_EAVE, bz), (bx, H_EAVE - H_TH, bz), (ax, H_EAVE - H_TH, az)],
               [(0, H_TH / T), (length, H_TH / T), (length, 0), (0, 0)], (out[0], 0, out[2]))
    for s in (1, -1):
        # ponta das placas laterais, nos fundos
        b.quad(S.DARK, [(s * xo, H_EAVE, ZB), (s * X1, H_TOP, ZB), (s * X1, H_TOP - H_TH, ZB),
                        (s * xo, H_EAVE - H_TH, ZB)], out=(0, 0, -1))

    def soffit(z):
        return H_EAVE - H_TH + (zo - z) * H_TAN

    def surf(d):        # topo da telha a `d` metros da borda do beiral, para dentro
        return H_EAVE + d * H_TAN

    with b.details():
        # Fiadas da frente: cortam no espigão nas pontas e, no meio, param na borda da sacada
        stop_bal = zo - (ZF + BALC_OUT + 0.08)
        n = int(xo / TP) + 1
        for k in range(-n, n):
            x = TP * (k + 0.5)
            reach = H_OV - max(0.0, abs(x) + TR * 1.6 - X1)        # até o espigão
            if abs(x) < X1 + 0.12:
                reach = min(reach, stop_bal)
            if reach < 0.05 or abs(x) > xo - TR:
                continue
            tile_row(b, (x, surf(0), zo), (x, surf(reach), zo - reach))
        # Fiadas das laterais: do beiral até a parede de cima; na frente, até o espigão
        for s in (1, -1):
            for k in range(int((ZB + 0.1) / TP) - 1, int(zo / TP) + 1):
                z = TP * (k + 0.5)
                if z < ZB + TR * 1.4:
                    continue
                reach = min(H_OV - 0.03, H_OV - max(0.0, z + TR * 1.6 - ZF))
                if reach < 0.05:
                    continue
                tile_row(b, (s * xo, surf(0), z), (s * (xo - reach), surf(reach), z))
            # espigão do canto da frente, com a ponta levantada
            p0 = Vector((s * xo, H_EAVE + 0.05, zo))
            p1 = Vector((s * X1, H_TOP + 0.05, ZF))
            tip = p0 + (p0 - p1).normalized() * 0.14 + Vector((0, 0.07, 0))
            pts = [tip] + [p0.lerp(p1, f) for f in (0.0, 0.5, 1.0)]
            AD.rope(b, S.TILE, pts, [0.09, 0.11, 0.11, 0.11], n=5, caps=True)
            # rufo de telha onde a água lateral encosta na parede de cima
            AD.rope(b, S.TILE, [(s * (X1 + 0.06), H_TOP + 0.02, ZB + 0.05), (s * (X1 + 0.06), H_TOP + 0.02, ZF)],
                    0.07, n=5, caps=True)

        # Caibros debaixo do forro: na frente, da parede (ou do espigão) até o beiral; nas laterais idem
        n_r = int(2 * xo / 0.42)
        for k in range(n_r + 1):
            x = -xo + 0.15 + k * (2 * xo - 0.3) / n_r
            z_in = ZF + max(0.0, abs(x) - X1) + 0.06
            if zo - z_in < 0.15:
                continue
            straight_rafter(b, (x, soffit(z_in), z_in), (x, soffit(zo), zo - 0.01))
        for s in (1, -1):
            n_r = int((zo - ZB) / 0.42)
            for k in range(n_r + 1):
                z = ZB + 0.15 + k * (zo - ZB - 0.3) / n_r
                x_in = X1 + max(0.0, z - ZF) + 0.06
                if xo - x_in < 0.15:
                    continue
                d_in, d_out = xo - x_in, 0.01
                straight_rafter(b, (s * x_in, H_EAVE - H_TH + d_in * H_TAN, z),
                                (s * (xo - d_out), H_EAVE - H_TH + d_out * H_TAN, z))

        # Terça sob o beiral da frente (embaixo dos caibros) e mãos francesas saindo dos pilares
        zp = ZF + 0.9
        ytop = soffit(zp) - RAFT_H
        AD.chamfer_beam(b, S.DARK, (-xo + 0.3, ytop - 0.055, zp), (xo - 0.3, ytop - 0.055, zp), 0.1, 0.11)
        for x in XS:
            AD.chamfer_beam(b, S.DARK, (x, soffit(ZF + 0.08) - RAFT_H - 0.07, ZF + 0.06),
                            (x, ytop - 0.06, zp - 0.05), 0.08, 0.1)
    b.col_box((-xo, H_LIP - 0.45, ZB), (xo, H_LIP, zo))


# =================== segundo andar e sacada ===================
def upper_floor(b):
    """Estrutura e paredes do segundo andar (shoji na frente, para a sacada)."""
    rect = (-X1, ZB, X1, Z2)
    bays = b.frame(rect, P1, P2, NX, 1, rail=RAIL2 - P1, col=False, post_shape=POST_SHAPE)
    b.col_box((-X1, P1, ZB), (X1, P2, Z2))
    s = S.POST / 2
    for sign in (1, -1):            # pilares das laterais, em cima dos do térreo
        for z in (ZB + K, ZB + 2 * K):
            AD.column(b, S.DARK, sign * X1, z, P1, P2, s, shape=POST_SHAPE)
    front, right, back, left = bays['front'], bays['right'], bays['back'], bays['left']
    sill = P1 + S.BEAM
    lintel = RAIL2 - S.BEAM / 2
    b.wall(front[0][0], front[4][1], sill, lintel, 'shoji', panels=10)
    b.wall(front[0][0], front[4][1], RAIL2, P2, S.PLASTER)
    with b.details():
        # moldura de cada folha de shoji: montantes entre as folhas e a almofada de tábua embaixo
        for i in range(NX):
            a, c = front[i]
            m = part(a, c, 0.5, 0.5)[0]
            wall_box(b, S.DARK, step(m, c, -0.025), step(m, c, 0.025), sill, lintel, 0.03)   # encontro das folhas
            for p, q in ((a, step(a, c, 0.03)), (step(c, a, 0.03), c)):                       # montantes nos pilares
                wall_box(b, S.DARK, p, q, sill, lintel, 0.03)
            wall_box(b, S.WOOD, step(a, c, 0.08), step(c, a, 0.08), sill, sill + 0.3, 0.02, ends=False)
            wall_box(b, S.DARK, step(a, c, 0.08), step(c, a, 0.08), sill + 0.3, sill + 0.35, 0.03, ends=False)
    for side in (right, left):
        a, c = side[0][0], side[-1][1]
        b.wall(a, c, P1, P2, S.PLASTER)
        za, zb = ZB + K, ZB + 2 * K
        slat_window(b, (a[0], za), (a[0], zb), FLOOR2 + 0.75, lintel - 0.1, margin=0.4 / K)
    b.wall(back[0][0], back[4][1], P1, P2, S.PLASTER)
    for i in (0, 2, 4):
        slat_window(b, *back[i], FLOOR2 + 0.75, lintel - 0.1, margin=0.24)
    return bays


def sudare(b, x0, x1, y_top, y_low, z):
    """Persiana de bambu meio abaixada, encostada no shoji: tiras deitadas, rolo e dois cordões."""
    k = 3.0 / T                       # tiras finas: a textura das varas, deitada e apertada
    b.quad(S.BAMBOO, [(x0, y_low, z), (x1, y_low, z), (x1, y_top, z), (x0, y_top, z)],
           [(y_low * k, x0 / T), (y_low * k, x1 / T), (y_top * k, x1 / T), (y_top * k, x0 / T)], (0, 0, 1))
    AD.rope(b, S.BAMBOO, [(x0 - 0.02, y_low, z + 0.035), (x1 + 0.02, y_low, z + 0.035)], 0.035, n=6, caps=True)
    b.box(S.DARK, (x0 - 0.03, y_top - 0.02, z - 0.01), (x1 + 0.03, y_top + 0.03, z + 0.03), along='x', faces='xXyYZ')
    for x in (x0 + 0.2, x1 - 0.2):
        b.box(S.DARK, (x - 0.008, y_low - 0.05, z + 0.071), (x + 0.008, y_top, z + 0.08), faces='xXZ')


def glyphs(b, cx, cy, z, size):
    """Três letras de pincel estilizadas (traços retos) na placa, de cima para baixo da esquerda à direita."""
    shapes = [
        # 'yado' (hospedaria): telhado, pessoa e a casa da direita
        [(0.45, 0.9, 0.55, 1.0), (0.05, 0.8, 0.95, 0.87), (0.05, 0.62, 0.12, 0.87), (0.88, 0.62, 0.95, 0.87),
         (0.15, 0.05, 0.23, 0.7), (0.38, 0.58, 0.92, 0.65), (0.45, 0.05, 0.52, 0.55), (0.82, 0.05, 0.89, 0.55),
         (0.45, 0.28, 0.89, 0.34), (0.45, 0.05, 0.89, 0.11)],
        # traços de outra letra
        [(0.1, 0.85, 0.9, 0.92), (0.46, 0.05, 0.54, 0.92), (0.15, 0.55, 0.85, 0.62), (0.1, 0.3, 0.4, 0.36),
         (0.6, 0.3, 0.9, 0.36), (0.1, 0.05, 0.9, 0.12)],
        [(0.1, 0.8, 0.45, 0.87), (0.2, 0.05, 0.28, 0.87), (0.55, 0.88, 0.9, 0.95), (0.55, 0.6, 0.62, 0.95),
         (0.83, 0.6, 0.9, 0.95), (0.55, 0.55, 0.9, 0.62), (0.5, 0.3, 0.95, 0.37), (0.68, 0.05, 0.76, 0.55)],
    ]
    gap = size * 1.15
    for k, strokes in enumerate(shapes):
        ox = cx + (k - 1) * gap - size / 2
        oy = cy - size / 2
        for u0, v0, u1, v1 in strokes:
            xa, xb, ya, yb = ox + u0 * size, ox + u1 * size, oy + v0 * size, oy + v1 * size
            b.quad(S.DARK, [(xa, ya, z), (xb, ya, z), (xb, yb, z), (xa, yb, z)], out=(0, 0, 1))


def signboard(b, zr):
    """
    Placa da hospedaria pendurada por fora do guarda-corpo da sacada, de frente para a rua: tábua
    com moldura, as letras e um telhadinho de duas águas por cima. Fica entre o guarda-corpo e a
    borda do piso da sacada (não passa para o lado de onde a Nagi sobe).
    """
    w, y0, y1 = 0.78, FLOOR2 + 0.15, FLOOR2 + 0.66
    zb = zr + 0.05                    # costas da placa, rente aos pilaretes
    zf = zb + 0.025
    b.box(S.WOOD, (-w, y0, zb), (w, y1, zf), along='x', faces='xXyYZ')
    with b.details():
        f = 0.05
        for lo, hi in (((-w - f, y1, zb), (w + f, y1 + f, zf + 0.012)), ((-w - f, y0 - f, zb), (w + f, y0, zf + 0.012)),
                       ((-w - f, y0, zb), (-w, y1, zf + 0.012)), ((w, y0, zb), (w + f, y1, zf + 0.012))):
            b.box(S.DARK, lo, hi, along='x', faces='xXyYZ')
        glyphs(b, 0.0, (y0 + y1) / 2, zf + 0.003, (y1 - y0) * 0.72)
        # telhadinho: duas tábuas inclinadas de telha e o rolo da cumeeira, por cima da moldura
        ytop = y1 + f
        L = w + f + 0.08
        zm = zb + 0.035                  # cumeeira do telhadinho
        for zs in (zb + 0.0, zb + 0.07):
            b.quad(S.TILE, [(-L, ytop + 0.015, zs), (L, ytop + 0.015, zs), (L, ytop + 0.08, zm), (-L, ytop + 0.08, zm)],
                   out=(0, 1, zs - zm))
        for x in (-L, L):
            b.quad(S.DARK, [(x, ytop, zb), (x, ytop, zb + 0.07), (x, ytop + 0.08, zm)], out=(x, 0, 0))
        AD.rope(b, S.TILE, [(-L - 0.02, ytop + 0.09, zm), (L + 0.02, ytop + 0.09, zm)], 0.022, n=5, caps=True)


def balcony(b):
    """Sacada: piso de tábuas no recuo do segundo andar, guarda-corpo na frente, pontas abertas."""
    zf = ZF + BALC_OUT
    b.box(S.WOOD, (-X1, FLOOR2 - 0.1, Z2), (X1, FLOOR2, zf), along='x', faces='xXY')
    b.box(S.DARK, (-X1, FLOOR2 - 0.13, zf), (X1, FLOOR2 + 0.01, zf + 0.06), along='x', faces='xXZY')
    b.col_box((-X1, H_LIP, Z2), (X1, FLOOR2, zf + 0.06))
    zr = zf - 0.06
    b.railing((-X1 + 0.06, zr), (X1 - 0.06, zr), FLOOR2, height=0.8)
    with b.details():
        # Balaústres chanfrados entre os pilaretes do guarda-corpo, do piso ao corrimão
        n = 30
        for i in range(1, n):
            if i % 6 == 0:
                continue
            x = (-X1 + 0.06) + (2 * X1 - 0.12) * i / n
            AD.column(b, S.DARK, x, zr, FLOOR2, FLOOR2 + 0.77, 0.019, shape='chamfer')
        # capa de bronze no topo dos pilaretes
        m = max(1, math.ceil((2 * X1 - 0.12) / K - 1e-6))
        for i in range(m + 1):
            x = (-X1 + 0.06) + (2 * X1 - 0.12) * i / m
            AD.lathe(b, S.BRONZE, x, zr, [(0.055, FLOOR2 + 0.86), (0.06, FLOOR2 + 0.89), (0.035, FLOOR2 + 0.93),
                                          (0.0, FLOOR2 + 0.97)], n=6, caps='y')
        # tábua de beirada sob o piso da sacada, por cima das telhas
        b.box(S.DARK, (-X1 - 0.04, FLOOR2 - 0.05, zf + 0.06), (X1 + 0.04, FLOOR2 + 0.03, zf + 0.085), along='x',
              faces='xXZY')
    signboard(b, zr)
    # Sudare encostadas nos shoji, nos vãos 1 e 3
    with b.details():
        for i in (1, 3):
            sudare(b, XS[i] + 0.12, XS[i + 1] - 0.12, RAIL2 - 0.1, RAIL2 - 0.85, Z2 + 0.06)


# =================== entrada, rua e cozinha ===================
def noren(b):
    """
    Noren índigo curto na frente da porta: vara presa acima dos 2,2 m e quatro panos soltos rentes
    à fachada (0,1 m), vistos dos dois lados. Sem colisão.
    """
    z = ZF + 0.1
    top, low = 2.36, 1.5
    with b.details():
        AD.rope(b, S.DARK, [(XS[2] - 0.06, top + 0.03, z), (XS[3] + 0.06, top + 0.03, z)], 0.022, n=6, caps=True)
        for x in (XS[2] + 0.02, XS[3] - 0.02):     # suportes da vara
            b.box(S.DARK, (x - 0.025, top - 0.02, ZF + 0.06), (x + 0.025, top + 0.07, z + 0.03), faces='xXyYZ')
    w, gap, n = 0.37, 0.035, 4
    x0 = (XS[2] + XS[3]) / 2 - (n * w + (n - 1) * gap) / 2
    for i in range(n):
        xa = x0 + i * (w + gap)
        pts = [(xa, low, z), (xa + w, low, z), (xa + w, top, z), (xa, top, z)]
        b.quad(S.CLOTH, pts, out=(0, 0, 1))
        b.quad(S.CLOTH, [(x, y, zz - 0.006) for x, y, zz in pts], out=(0, 0, -1))
        if i in (1, 2):   # brasão claro nos dois panos do meio
            cx, cy, r = xa + w / 2, (top + low) / 2 + 0.08, 0.1
            b.quad(S.PLASTER, [(cx, cy - r, z + 0.008), (cx + r, cy, z + 0.008), (cx, cy + r, z + 0.008),
                               (cx - r, cy, z + 0.008)], out=(0, 0, 1))


def andon(b, x, y0, y1, w=0.28, d=0.1):
    """
    Lanterna de caixa (kake-andon) presa na fachada, rente à treliça: papel nos três lados com
    quinas e travessas de madeira, o brasão de laca na frente, tampa em telhadinho e o braço que a
    segura na parede.
    """
    z0 = ZF + 0.02
    z1 = z0 + d
    b.box(S.PAPER, (x - w / 2, y0, z0), (x + w / 2, y1, z1), faces='xXZ')
    b.box(S.DARK, (x - w / 2 - 0.015, y0 - 0.05, z0), (x + w / 2 + 0.015, y0, z1 + 0.015), faces='xXyYZ')
    for sx in (-1, 1):            # quinas de madeira
        xa = x + sx * w / 2
        b.box(S.DARK, (xa - 0.015, y0, z1 - 0.015), (xa + 0.015, y1, z1 + 0.005), faces='xXZ')
    for yt in (y0 + (y1 - y0) * 0.33, y0 + (y1 - y0) * 0.66):
        b.box(S.DARK, (x - w / 2, yt - 0.008, z1), (x + w / 2, yt + 0.008, z1 + 0.004), faces='yYZ')
    # brasão: losango de laca no terço de cima
    cy, r = y0 + (y1 - y0) * 0.8, 0.07
    b.quad(S.LACQUER, [(x, cy - r, z1 + 0.006), (x + r, cy, z1 + 0.006), (x, cy + r, z1 + 0.006),
                       (x - r, cy, z1 + 0.006)], out=(0, 0, 1))
    # tampa: base escura e duas águas de tábua
    b.box(S.DARK, (x - w / 2 - 0.03, y1, z0), (x + w / 2 + 0.03, y1 + 0.04, z1 + 0.03), faces='xXyYZ')
    yt, zm = y1 + 0.04, z0 + 0.0
    b.quad(S.DARK, [(x - w / 2 - 0.05, yt, z1 + 0.04), (x + w / 2 + 0.05, yt, z1 + 0.04),
                    (x + w / 2 + 0.05, yt + 0.08, zm), (x - w / 2 - 0.05, yt + 0.08, zm)], out=(0, 1, 1))
    for sx in (-1, 1):
        xa = x + sx * (w / 2 + 0.05)
        b.quad(S.DARK, [(xa, yt, z0), (xa, yt, z1 + 0.04), (xa, yt + 0.08, zm)], out=(sx, 0, 0))
    b.box(S.DARK, (x - 0.015, yt + 0.06, z0), (x + 0.015, yt + 0.24, z0 + 0.035), faces='xXZ')   # braço


def street_props(b):
    """Na frente, debaixo do telhadinho: banco de espera encostado e o barril de água da chuva com balde."""
    x0, x1, z0, z1 = XS[0] + 0.2, XS[1] - 0.2, ZF + 0.14, ZF + 0.56
    b.box(S.WOOD, (x0, 0.34, z0), (x1, 0.4, z1), along='x')
    for x in (x0 + 0.12, x1 - 0.12):
        b.box(S.DARK, (x - 0.04, 0, z0 + 0.04), (x + 0.04, 0.34, z1 - 0.04), faces='xXzZ')
    with b.details():
        # junta das duas tábuas do assento, travessa entre as pernas e mísulas sob o assento
        b.box(S.DARK, (x0 + 0.02, 0.398, (z0 + z1) / 2 - 0.006), (x1 - 0.02, 0.403, (z0 + z1) / 2 + 0.006), faces='Y')
        AD.chamfer_beam(b, S.DARK, (x0 + 0.16, 0.12, (z0 + z1) / 2), (x1 - 0.16, 0.12, (z0 + z1) / 2), 0.05, 0.06)
        for x in (x0 + 0.12, x1 - 0.12):
            for s in (-1, 1):
                b.box(S.DARK, (x - 0.03, 0.27, (z0 + z1) / 2 + s * 0.13 - 0.03),
                      (x + 0.03, 0.34, (z0 + z1) / 2 + s * 0.13 + 0.03), faces='xXzZy')
    b.col_box((x0, 0, z0), (x1, 0.4, z1))
    bx, bz, r = XS[5] - 0.55, ZF + 0.5, 0.31
    barrel(b, bx, bz, r, 0.82)
    b.box(S.WOOD, (bx - 0.13, 0.82, bz - 0.13), (bx + 0.13, 1.02, bz + 0.13), faces='xXzZ')
    b.box(S.DARK, (bx - 0.11, 0.98, bz - 0.11), (bx + 0.11, 0.99, bz + 0.11), faces='Y')
    b.col_prism([(bx - r, bz - r * 0.6), (bx + r, bz - r * 0.6), (bx, bz + r)], 0, 0.82)


def kitchen(b):
    """Cozinha nos fundos: tábuas embaixo, reboco em cima, porta, janela e telhado de uma água."""
    b.center = (AXC, (ZA + ZB) / 2)
    b.box(S.STONE, (AX0 - 0.08, 0, ZA - 0.08), (AX1 + 0.08, FOOT, ZB), faces='xXzY')
    s = S.POST / 2
    for x in (AX0, AXC, AX1):
        AD.column(b, S.DARK, x, ZA, FOOT, A_PLATE, s, shape=POST_SHAPE)
    a, c = (AX0, ZA), (AX1, ZA)
    b.wall(a, c, FOOT, A_BOARD, S.WOOD)
    b.wall(a, c, A_BOARD, A_PLATE, S.PLASTER)
    wall_box(b, S.DARK, a, c, A_PLATE - 0.16, A_PLATE, 0.07, ends=False)
    wall_box(b, S.DARK, a, c, A_BOARD - 0.05, A_BOARD + 0.06, 0.05, ends=False)
    side_top = A_TOP - A_TH - 0.01           # o reboco das laterais sobe em cunha até o forro
    for x, sign in ((AX0, -1), (AX1, 1)):
        a, c = (x, ZA), (x, ZB)
        b.wall(a, c, FOOT, A_BOARD, S.WOOD)
        b.quad(S.PLASTER, [(x, A_BOARD, ZA), (x, A_BOARD, ZB), (x, side_top, ZB), (x, A_PLATE, ZA)], out=(sign, 0, 0))
        wall_box(b, S.DARK, a, c, A_BOARD - 0.05, A_BOARD + 0.06, 0.05, ends=False)
    b.panel((AX0 + 0.42, ZA), (AXC - 0.42, ZA), FOOT, 2.05, 'door')
    with b.details():
        molding(b, (AX0 + 0.42, ZA), (AXC - 0.42, ZA), FOOT + 0.06, 2.05, sill=0.06)
    slat_window(b, (AXC, ZA), (AX1, ZA), 1.05, 1.8, margin=0.45 / K)
    b.box(S.GRANITE, (AX0 + 0.3, 0, ZA - 0.5), (AXC - 0.3, 0.1, ZA - 0.08), faces='xXzY')
    b.col_box((AX0, 0, ZA), (AX1, A_PLATE, ZB))

    # Telhado de uma água (não existe no kit): placa de telha, forro, borda do beiral e das laterais
    xa, xb, ze = AX0 - A_VERGE, AX1 + A_VERGE, ZA - A_OV
    v1 = math.hypot(A_D + A_OV, A_TOP - A_EAVE) / T
    plan = [(xb, ze), (xa, ze), (xa, ZB), (xb, ZB)]
    ys = (A_EAVE, A_EAVE, A_TOP, A_TOP)
    uvs = [(xb / T, 0), (xa / T, 0), (xa / T, v1), (xb / T, v1)]
    b.quad(S.TILE, [(x, y, z) for (x, z), y in zip(plan, ys)], uvs, (0, 1, -0.3))
    b.quad(S.DARK, [(x, y - A_TH, z) for (x, z), y in zip(plan, ys)], uvs, (0, -1, 0))
    b.quad(S.DARK, [(xa, A_EAVE, ze), (xb, A_EAVE, ze), (xb, A_EAVE - A_TH, ze), (xa, A_EAVE - A_TH, ze)],
           [(xa / T, A_TH / T), (xb / T, A_TH / T), (xb / T, 0), (xa / T, 0)], (0, 0, -1))
    for x, sign in ((xa, -1), (xb, 1)):
        b.quad(S.DARK, [(x, A_EAVE, ze), (x, A_TOP, ZB), (x, A_TOP - A_TH, ZB), (x, A_EAVE - A_TH, ze)],
               out=(sign, 0, 0))
    # fiada de telha de arremate onde a água encosta na parede da casa
    b.box(S.TILE, (xa, A_TOP - 0.06, ZB - 0.16), (xb, A_TOP + 0.08, ZB), along='x', faces='xXzY')
    with b.details():
        L = A_D + A_OV - 0.18                   # do beiral até o arremate
        for k in range(int(xa / TP) - 1, int(xb / TP) + 1):
            x = TP * (k + 0.5)
            if x < xa + TR * 1.8 or x > xb - TR * 1.8:
                continue
            tile_row(b, (x, A_EAVE, ze), (x, A_EAVE + L * A_TAN, ze + L))
        for x in (xa + 0.06, xb - 0.06):        # beiradas das laterais
            AD.rope(b, S.TILE, [(x, A_EAVE + 0.06, ze - 0.02), (x, A_TOP + 0.03, ZB - 0.16)], 0.08, n=5, caps=True)
        AD.rope(b, S.TILE, [(xa, A_TOP + 0.09, ZB - 0.08), (xb, A_TOP + 0.09, ZB - 0.08)], 0.07, n=5, caps=True)
        n_r = int((xb - xa) / 0.42)
        for k in range(n_r + 1):
            x = xa + 0.12 + k * (xb - xa - 0.24) / n_r
            z_in = ZA + 0.06 if AX0 < x < AX1 else ZB - 0.02

            def soffit(z):
                return A_EAVE - A_TH + (z - ze) * A_TAN
            straight_rafter(b, (x, soffit(z_in), z_in), (x, soffit(ze + 0.01), ze + 0.01))

    # Colisão: aba plana no beiral e uma rampa daí até a parede
    b.col_box((xa, A_LIP - 0.45, ze), (xb, A_LIP, ZB))
    b.col_ramp((AXC, A_TOP, ZB), '-z', xb - xa, A_D + A_OV - 0.9, bottom_y=A_LIP)

    # Lenha empilhada e um barril ao lado da cozinha, encostados na parede dos fundos
    z1 = ZB - 0.12
    x0, x1 = AX0 - 1.75, AX0 - 0.45
    b.box(S.DARK, (x0, 0, z1 - 0.46), (x1, 0.62, z1), along='x', faces='xXzY')
    b.box(S.WOOD, (x0 + 0.12, 0.62, z1 - 0.42), (x1 - 0.12, 0.88, z1 - 0.02), along='x', faces='xXzY')
    for x in (x0 - 0.03, x1 + 0.03):
        b.box(S.DARK, (x - 0.04, 0, z1 - 0.3), (x + 0.04, 1.0, z1 - 0.22), faces='xXzZY')
    with b.details():
        # pontas das toras empilhadas na frente da pilha
        r = 0.075
        for row in range(4):
            yr = 0.08 + row * 0.14
            off = (row % 2) * r
            n = int((x1 - x0 - 0.1 - off) / (2 * r + 0.01))
            for i in range(n):
                x = x0 + 0.08 + off + i * (2 * r + 0.01) + (0.01 if (i * 7 + row) % 3 else -0.01)
                AD.rope(b, S.WOOD, [(x, yr, z1 - 0.46 - 0.03), (x, yr, z1 - 0.3)], r * (0.85 + 0.15 * ((i + row) % 2)),
                        n=6, caps=True)
    barrel(b, x0 - 0.5, z1 - 0.3, 0.28, 0.8)
    b.col_box((x0 - 0.8, 0, z1 - 0.6), (x1 + 0.05, 0.84, ZB))
    b.center = (0.0, ZC)


def main_roof(b):
    """Telhado principal: telha modelada, irimoya, cantos levantados, empena de reboco com gegyo."""
    roof = b.roof((-X1, ZB, X1, Z2), P2, S.ROOF_TILED, hip=HIP, gable_mat=S.PLASTER, overhang=M_OV,
                  pitch=math.radians(28), sag=0.35, lift=0.34, corner_span=1.8, ridge=(0.36, 0.28),
                  detail=True, fascia_mat=S.DARK, double_rafters=True)
    # Lanternas de papel nos cantos do beiral; as da frente ficam 2,2 m acima da aba do telhadinho
    with b.details():
        for tip in roof['tips']:
            top = tip.y - 0.12
            if tip.z > ZC:
                cord = max(0.05, top - 0.53 - (H_LIP + 2.2))
            else:
                cord = 0.3
            AD.paper_lantern(b, tip.x, top, tip.z, cord=cord, n=8)
    return roof


def build():
    b = Building('inn', center=(0.0, ZC))
    ground_floor(b)
    hisashi(b)
    upper_floor(b)
    balcony(b)
    main_roof(b)
    noren(b)
    with b.details():
        for x in (XS[2] - 0.32, XS[3] + 0.32):
            andon(b, x, 1.2, 1.9)
    street_props(b)
    kitchen(b)
    return b


CLOSE = [
    ('entrance', dict(az=15, el=8, center=(0.0, 1.8, ZF + 0.5), size=4.6)),
    ('balcony', dict(az=25, el=14, center=(-1.5, 3.6, ZF), size=4.0)),
    ('eave', dict(az=40, el=12, center=(X1 + 0.6, 4.6, ZF - 0.4), size=4.0)),
    ('back', dict(az=200, el=14, center=(1.0, 2.0, ZB - 1.4), size=5.0)),
    ('gable', dict(az=-80, el=10, center=(-X1, 6.2, ZR), size=4.0)),
    ('side', dict(az=-90, el=4, center=(-X1, 3.4, ZF), size=3.0)),
]
finish(build(), budget=15000, closeups=CLOSE)
