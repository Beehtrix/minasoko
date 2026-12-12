"""
Casa do chefe da vila (shoya): a maior e mais rica da vila, para contrastar com as casas de fazenda
de palha. Corpo de 7 x 4 vãos sobre base de pedra, estrutura de madeira escura aparente, reboco
branco com lambri de tábuas, shoji na frente e na lateral direita, varanda (engawa) em L com pedra
de degrau, entrada marcada (genkan) com alpendre de telha de duas águas, telhado de telha em
irimoya levemente curvo com empena de reboco, respiro de fumaça na cumeeira e, nos fundos, uma ala
de cozinha mais baixa, com o próprio telhado de duas águas, lenha e barris ao lado.

Kit 2 (detalhado): os três telhados com telhas redondas modeladas, discos no beiral, caibros,
cumeeira em camadas com telhas de demônio e o enfeite (gegyo) nas empenas; pilares chanfrados no
corpo e na ala; no alpendre, pilares redondos sobre pedras com anel de bronze, pontas de viga
encapadas de bronze, a empena com montante e travessa aparentes e o brasão (mon) da família em
bronze, duas lanternas de papel penduradas nas pontas da viga (por fora dos pilares) e, sobre a
porta, a tábua com o brasão; janelas com moldura, peitoril e grade de ripas modelada; bandeiras de
treliça (ranma) sobre os shoji; varanda com as frestas das tábuas, pontas das vigas encapadas de
bronze e toquinhos redondos; barris com aros e a lenha com os topos das toras. A colisão é a mesma
da versão anterior.

Por onde a Nagi anda: sobe na varanda pelas pedras de degrau (uma na frente dos shoji, outra na ponta
que dá para a entrada) e anda nela debaixo do beiral; passa por baixo do alpendre; do chão, pendura
na aba do beiral (de qualquer lado) e sobe até a cumeeira; pela ala dos fundos, pendura no beiral
dela (mais baixo), sobe a água e segue andando para o telhado principal, que nasce de dentro do
telhado da ala. Fora das pedras a borda da varanda segura quem anda (debaixo do beiral não há folga
para subir o degrau de 0,36 m sozinha): encostada nela, um pulo põe em cima.
Enfeites: na varanda, tudo fica encostado na parede (até ~0,1 m para fora); debaixo do alpendre
nada desce abaixo da viga (2,48 m); as lanternas ficam por fora dos pilares, fora da passagem.

A origem fica no centro da planta inteira (com alpendre e ala), por isso o corpo principal está
0,4 m para a frente dela (ZC).

Rodar:  blender -b -P tools/blender/build-house-chief.py   (ou: npm run assets:build -- house-chief)
Gera:   assets-src/house-chief.blend, frontend/public/assets/models/house-chief.glb,
        docs/previews/house-chief.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
NX, NZ = 7, 4                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
ZC = 0.4                           # centro do corpo principal (a origem é o centro da planta toda)
ZF, ZB = ZC + Z1, ZC - Z1          # parede da frente e parede dos fundos
FOOT = 0.3                         # altura da base de pedra
FLOOR = S.FLOOR_H                  # varanda
PLATE = 2.95                       # topo das paredes (a aba do beiral fica a ~2,8 m do chão)
RAIL = 2.2                         # travessa acima das portas e dos shoji
DADO = 1.15                        # topo do lambri de tábuas
OVER = 1.2                         # beiral além da parede
VER = 1.05                         # largura da varanda (inteira debaixo do beiral)
STEP_W = 0.9                       # largura da pedra de degrau na ponta da varanda
POST = 0.19                        # pilares chanfrados do corpo (só visual: a colisão é o bloco do corpo)
DEPTH = 0.07                       # quanto as molduras saem da parede
JAMB = 0.07                        # largura das molduras
# Irimoya: a quebra fica na mesma fiada em que roof() divide a colisão de um telhado curvo (o meio
# entre a aba e a cumeeira); assim a colisão tem dois troncos em vez de três.
HIP = (S.ROOF_TILED['lip'] / ((ZF - ZB) / 2 + OVER) + 1.0) / 2

# Telhado detalhado: com o espaçamento padrão das telhas (0,33 m) o telhado grande sozinho passa do
# orçamento da casa. As fiadas ficam a 2/3 m (o dobro), com a telha mais grossa: nesse passo os
# frisos pintados na textura (a cada 1/3 m) caem sempre rentes às bordas das telhas, em todas as
# fiadas igual (com 0,5 ou 0,55 m eles ficavam soltos entre as telhas, xadrez). Caibros mais
# espaçados no telhado grande, nenhum na ala (o beiral dela é curto) e os do kit no alpendre.
TILES = dict(detail=True, tile_pitch=2 / 3, tile_r=0.14)

XS = [-X1 + i * K for i in range(NX + 1)]   # linhas dos pilares da frente
VX0 = XS[3]                        # a varanda da frente começa aqui (quatro vãos de shoji)

# Entrada (genkan): porta no 2º vão, alpendre de duas águas com a empena para a frente
GC = (XS[1] + XS[2]) / 2           # eixo da entrada
PORCH_W = 1.5                      # meia distância entre os pilares do alpendre
PORCH_D = 1.6                      # quanto o alpendre avança da parede
PORCH_PLATE = 2.7                  # topo dos pilares (sobram 2,29 m livres por baixo na colisão)
PORCH_BACK = 1.3                   # quanto o telhado dele entra no telhado principal

# Ala da cozinha, nos fundos: dois vãos de largura, encostada do 5º ao 6º vão
WX0, WX1 = XS[4], XS[6]
WXC = (WX0 + WX1) / 2
WING_D = 2.4                       # profundidade
ZW = ZB - WING_D                   # parede dos fundos da ala
WING_FOOT = 0.2
WING_PLATE = 2.35                  # a aba do beiral da ala fica a ~2,45 m do chão
WING_BOARD = 1.5                   # topo das tábuas da ala
WING_IN = 0.7                      # quanto o telhado dela entra no telhado principal


# =================== peças encostadas na parede ===================
def outward(b, a, c):
    """Eixo ('x' ou 'z') e sinal da normal para fora do pano de planta a–c (alinhado aos eixos)."""
    if abs(a[1] - c[1]) < 1e-6:
        return 'z', (1 if a[1] > b.center[1] else -1)
    return 'x', (1 if a[0] > b.center[0] else -1)


def stick(b, mat, a, c, y0, y1, d0, d1, ends=True, top=True, bottom=True, grain=None):
    """
    Peça encostada no pano a–c (planta), de y0 a y1 e de `d0` a `d1` metros para fora da parede
    (régua, moldura, ripa, tábua). Sem a face de trás; `ends`, `top` e `bottom` ligam as outras.
    """
    ax, sign = outward(b, a, c)
    if ax == 'z':
        xa, xb = sorted((a[0], c[0]))
        za, zb = sorted((a[1] + sign * d0, a[1] + sign * d1))
        lo, hi = (xa, y0, za), (xb, y1, zb)
        faces = ('Z' if sign > 0 else 'z') + ('xX' if ends else '')
        run = xb - xa
    else:
        za, zb = sorted((a[1], c[1]))
        xa, xb = sorted((a[0] + sign * d0, a[0] + sign * d1))
        lo, hi = (xa, y0, za), (xb, y1, zb)
        faces = ('X' if sign > 0 else 'x') + ('zZ' if ends else '')
        run = zb - za
    faces += ('y' if bottom else '') + ('Y' if top else '')
    along = grain or (ax == 'z' and 'x' or 'z') if run > y1 - y0 else 'y'
    b.box(mat, lo, hi, along=along, faces=faces)


def wall_box(b, mat, a, c, y0, y1, depth, ends=True):
    """Caixa encostada por fora no pano a–c, saindo `depth` (régua, soleira, viga de topo)."""
    stick(b, mat, a, c, y0, y1, 0.0, depth, ends=ends)


def part(a, c, f0, f1):
    """Trecho do pano a-c, das frações f0 a f1."""
    return ((a[0] + (c[0] - a[0]) * f0, a[1] + (c[1] - a[1]) * f0),
            (a[0] + (c[0] - a[0]) * f1, a[1] + (c[1] - a[1]) * f1))


def grow(a, c, d):
    """Estica o segmento de planta a–c `d` metros de cada ponta (negativo encolhe)."""
    L = math.hypot(c[0] - a[0], c[1] - a[1])
    ux, uz = (c[0] - a[0]) / L, (c[1] - a[1]) / L
    return (a[0] - ux * d, a[1] - uz * d), (c[0] + ux * d, c[1] + uz * d)


def plan_point(b, a, c, f, d):
    """Ponto (x, z) na fração `f` do pano a–c, `d` metros para fora, e a normal (nx, nz)."""
    ax, sign = outward(b, a, c)
    x, z = a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f
    n = (0, sign) if ax == 'z' else (sign, 0)
    return (x + n[0] * d, z + n[1] * d), n


def moulding(b, a, c, y0, y1, sill=True, mat=S.DARK):
    """
    Moldura em volta de uma abertura de `a` a `c` (planta), de y0 a y1: ombreiras, verga e, se
    pedido, peitoril um pouco mais largo; sai DEPTH da parede (dá sombra e profundidade).
    """
    j = JAMB
    lo = y0 - (j if sill else 0.0)
    A0, A1 = grow(a, c, j)
    stick(b, mat, A0, a, lo, y1 + j, 0.0, DEPTH, top=False, bottom=not sill)
    stick(b, mat, c, A1, lo, y1 + j, 0.0, DEPTH, top=False, bottom=not sill)
    stick(b, mat, A0, A1, y1, y1 + j, 0.0, DEPTH, ends=True)
    if sill:
        S0, S1 = grow(a, c, j + 0.05)
        stick(b, mat, S0, S1, y0 - j - 0.03, y0, 0.0, DEPTH + 0.03)


def window(b, a, c, y0=DADO + 0.14, y1=RAIL - 0.14, margin=0.17, bars=True):
    """
    Janela no meio de um vão: treliça pintada, moldura com peitoril e, por cima, a grade de ripas
    verticais modelada (koshi), rente à parede.
    """
    a2, c2 = part(a, c, margin, 1 - margin)
    b.panel(a2, c2, y0, y1, 'lattice')
    moulding(b, a2, c2, y0, y1)
    if bars:
        L = math.hypot(c2[0] - a2[0], c2[1] - a2[1])
        n = max(3, round(L / 0.13))
        w = 0.035 / L
        with b.details():
            for k in range(1, n):
                f = k / n
                p, q = part(a2, c2, f - w / 2, f + w / 2)
                stick(b, S.DARK, p, q, y0, y1, 0.02, 0.06, top=False, bottom=False)
            for yy in (y0 + (y1 - y0) * 0.33, y0 + (y1 - y0) * 0.66):   # duas travessas finas
                stick(b, S.DARK, a2, c2, yy - 0.015, yy + 0.015, 0.035, 0.05, ends=False)


def mon(b, x, y, z, normal, r=0.12):
    """
    Brasão (mon) da família, de bronze: disco de 12 lados, um pouco saliente, com cinco pétalas
    redondas escuras em volta do centro (flor de ameixa) e um miolo. `normal`: (nx, nz).
    """
    nx, nz = normal
    u = (nz, 0, 0) if nz else (0, 0, -nx)   # lado (horizontal) no plano da parede
    disc = [(r * math.cos(2 * math.pi * (k + 0.5) / 12), r * math.sin(2 * math.pi * (k + 0.5) / 12)) for k in range(12)]
    AD.extrude(b, S.BRONZE, disc, (x + nx * 0.01, y, z + nz * 0.01), u, (0, 1, 0), 0.02)
    for k in range(5):
        a = math.pi / 2 + 2 * math.pi * k / 5
        cu, cv = r * 0.5 * math.cos(a), r * 0.5 * math.sin(a)
        petal = [(cu + r * 0.26 * math.cos(2 * math.pi * j / 8), cv + r * 0.26 * math.sin(2 * math.pi * j / 8))
                 for j in range(8)]
        AD.extrude(b, S.DARK, petal, (x + nx * 0.024, y, z + nz * 0.024), u, (0, 1, 0), 0.008)
    dot = [(r * 0.14 * math.cos(2 * math.pi * k / 6), r * 0.14 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
    AD.extrude(b, S.BRONZE, dot, (x + nx * 0.03, y, z + nz * 0.03), u, (0, 1, 0), 0.008)


def closed(b, a, c, top=PLATE, y0=FOOT, dado=DADO, rail=True):
    """Pano fechado: lambri de tábuas, reboco branco até `top` e uma régua escura entre os dois."""
    b.wall(a, c, y0, dado, S.WOOD)
    b.wall(a, c, dado, top, S.PLASTER)
    if rail:
        wall_box(b, S.DARK, a, c, dado - 0.05, dado + 0.06, 0.05, ends=False)


def ranma(b, a, c):
    """Bandeira de treliça (ranma) entre a travessa dos shoji e a viga de topo."""
    a2, c2 = grow(a, c, -POST / 2 - 0.04)
    y0, y1 = RAIL + S.BEAM / 2 + 0.06, PLATE - S.BEAM * 1.3 - 0.06
    b.panel(a2, c2, y0, y1, 'lattice')


def barrel(b, x, z, r, h, sides=8):
    """Barril: prisma de aduelas com tampa escura e dois aros."""
    ring = [(x + r * math.cos(2 * math.pi * (i + 0.5) / sides), z + r * math.sin(2 * math.pi * (i + 0.5) / sides))
            for i in range(sides)]
    for i, ((ax, az), (bx, bz)) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = math.hypot(bx - ax, bz - az) / T
        b.quad(S.WOOD, [(ax, 0, az), (bx, 0, bz), (bx, h, bz), (ax, h, az)],
               [(i * w, 0), ((i + 1) * w, 0), ((i + 1) * w, h / T), (i * w, h / T)],
               ((ax + bx) / 2 - x, 0, (az + bz) / 2 - z))
    b.quad(S.DARK, [(px, h, pz) for px, pz in ring], [(px / T, pz / T) for px, pz in ring], (0, 1, 0))
    with b.details():
        rc = r + 0.012   # um pouco maior que o barril (o aro de 8 lados casa com as aduelas)
        for ya in (0.12, h - 0.16):
            AD.lathe(b, S.DARK, x, z, [(rc, ya), (rc, ya + 0.05)], n=sides, smooth=False, turn=0.5)


def smoke_vent(b, x, ridge_y, half_x=0.62, half_z=0.42):
    """
    Respiro de fumaça montado na cumeeira (não existe no kit): caixa de madeira escura com treliça
    dos dois lados e uma capinha de telha de duas águas com o rolo na cumeeira. Colisão: uma caixa.
    """
    y0, y1 = ridge_y - 0.62, ridge_y + 0.28      # a caixa desce até entrar nas águas do telhado
    b.box(S.DARK, (x - half_x, y0, ZC - half_z), (x + half_x, y1, ZC + half_z), faces='xXzZ')
    for sign in (1, -1):
        z = ZC + sign * half_z
        b.panel((x - half_x + 0.1, z), (x + half_x - 0.1, z), ridge_y - 0.2, y1 - 0.04, 'lattice')
    ex, ez, top, th = half_x + 0.16, half_z + 0.2, y1 + 0.3, 0.07
    for sign in (1, -1):
        za = ZC + sign * ez
        pts = [(x - ex, y1, za), (x + ex, y1, za), (x + ex, top, ZC), (x - ex, top, ZC)]
        b.quad(S.KAWARA, pts, out=(0, 1, sign * 0.3))
        b.quad(S.DARK, [(px, py - th, pz) for px, py, pz in pts], out=(0, -1, 0))
        b.quad(S.KAWARA, [(x - ex, y1, za), (x + ex, y1, za), (x + ex, y1 - th, za), (x - ex, y1 - th, za)],
               out=(0, 0, sign))
        xe = x + sign * half_x                  # triângulo de madeira que fecha cada ponta
        b.quad(S.DARK, [(xe, y1, ZC - half_z), (xe, y1, ZC + half_z), (xe, top - th, ZC)], out=(sign, 0, 0))
    AD.rope(b, S.TILE, [(x - ex - 0.04, top + 0.02, ZC), (x + ex + 0.04, top + 0.02, ZC)], 0.07, n=6, caps=True)
    b.col_box((x - half_x, y0, ZC - half_z), (x + half_x, top, ZC + half_z))


# =================== corpo, varanda, entrada, ala ===================
def main_body(b):
    """Base, estrutura e paredes do corpo principal. Devolve os vãos de cada lado."""
    rect = (-X1, ZB, X1, ZF)
    b.base((-X1 - 0.1, ZB - 0.1, X1 + 0.1, ZF + 0.1), h=FOOT, col=False)
    # capa de pedra lavrada na borda da base (só malha)
    b.box(S.GRANITE, (-X1 - 0.14, FOOT - 0.07, ZB - 0.14), (X1 + 0.14, FOOT + 0.01, ZF + 0.14), faces='xXzZY')
    bays = b.frame(rect, FOOT, PLATE, NX, NZ, rail=RAIL - FOOT, col=False, post=POST, post_shape='chamfer')
    b.col_box((-X1, 0, ZB), (X1, PLATE, ZF))    # base e corpo num bloco só (a Nagi não entra)
    front, right, back, left = bays['front'], bays['right'], bays['back'], bays['left']

    # Frente: janela, porta de entrada (duas folhas), janela e quatro vãos de shoji para a varanda
    closed(b, *front[0], top=RAIL)
    window(b, *front[0])
    b.wall(*front[1], FOOT, RAIL, 'door', panels=2)
    closed(b, *front[2], top=RAIL)
    window(b, *front[2])
    b.wall(front[3][0], front[6][1], FOOT, RAIL, 'shoji', panels=8)
    b.wall(front[0][0], front[6][1], RAIL, PLATE, S.PLASTER)
    for a, c in front[3:]:
        ranma(b, a, c)
    entrance_door(b, *front[1])

    # Lateral direita (a da varanda): dois vãos de shoji na frente e dois fechados, com janela
    b.wall(right[0][0], right[1][1], FOOT, RAIL, 'shoji', panels=4)
    closed(b, right[2][0], right[3][1], top=RAIL)
    window(b, *right[2])
    b.wall(right[0][0], right[3][1], RAIL, PLATE, S.PLASTER)
    for a, c in right[:2]:
        ranma(b, a, c)

    # Fundos: tudo fechado (a ala cobre o 2º e o 3º vãos de quem olha de trás)
    closed(b, back[0][0], back[6][1])
    for i in (0, 3, 5):
        window(b, *back[i], bars=False)

    # Lateral esquerda (a de serviço): porta de tábuas e uma janela
    b.wall(left[0][0], left[3][1], FOOT, DADO, S.WOOD)
    b.wall(left[0][0], left[3][1], DADO, PLATE, S.PLASTER)
    door = part(*left[1], 0.2, 0.8)
    wall_box(b, S.DARK, left[0][0], door[0], DADO - 0.05, DADO + 0.06, 0.05, ends=False)
    wall_box(b, S.DARK, door[1], left[3][1], DADO - 0.05, DADO + 0.06, 0.05, ends=False)
    b.panel(*door, FOOT, 2.1, 'door')
    moulding(b, *door, FOOT, 2.1, sill=False)
    window(b, *left[3])
    return bays


def entrance_door(b, a, c):
    """
    Porta de entrada: puxadores de bronze nas duas folhas e, no reboco por cima da travessa, a
    tábua com o brasão da família (moldura escura, tábua clara e o mon de bronze).
    """
    (mx, mz), n = plan_point(b, a, c, 0.5, 0.0)
    with b.details():
        for s in (-1, 1):
            p, q = (mx + s * 0.1 - 0.025, mz), (mx + s * 0.1 + 0.025, mz)
            stick(b, S.BRONZE, p, q, FOOT + 0.75, FOOT + 0.98, 0.0, 0.03)
    y0, y1 = RAIL + 0.13, RAIL + 0.47
    p, q = (mx - 0.55, mz), (mx + 0.55, mz)
    stick(b, S.DARK, p, q, y0, y1, 0.0, 0.04)
    p2, q2 = (mx - 0.49, mz), (mx + 0.49, mz)
    stick(b, S.WOOD, p2, q2, y0 + 0.05, y1 - 0.05, 0.0, 0.05, ends=False, top=False, bottom=False)
    with b.details():
        mon(b, mx, (y0 + y1) / 2, mz + 0.05, n, r=0.12)
    return y0, y1


def veranda(b):
    """Varanda em L (frente e lateral direita), em toquinhos, com duas pedras de degrau."""
    dx, dz = X1 + VER, ZF + VER
    b.box(S.WOOD, (VX0, FLOOR - 0.1, ZF), (dx, FLOOR, dz), along='x', faces='xXZY')
    b.box(S.WOOD, (X1, FLOOR - 0.1, ZB), (dx, FLOOR, ZF), along='z', faces='XzY')
    # Borda escura sob a beirada e toquinhos redondos sobre pedras
    b.box(S.DARK, (VX0, FLOOR - 0.22, dz - 0.1), (dx, FLOOR - 0.1, dz - 0.02), along='x', faces='xzZ')
    b.box(S.DARK, (dx - 0.1, FLOOR - 0.22, ZB), (dx - 0.02, FLOOR - 0.1, dz - 0.1), along='z', faces='xXz')
    feet = [(x, dz - 0.06) for x in [VX0 + 0.1] + XS[4:] + [dx - 0.06]]
    feet += [(dx - 0.06, max(ZB + 0.1, ZF - i * K)) for i in range(NZ + 1)]
    for x, z in feet:
        AD.column(b, S.DARK, x, z, 0.0, FLOOR - 0.22, 0.06, n=6)
    with b.details():
        # Frestas entre as tábuas do piso (frente: tábuas ao longo de x; lateral: ao longo de z)
        y = FLOOR + 0.004
        for k in range(1, 5):
            z = ZF + 0.08 + (dz - ZF - 0.08) * k / 5
            b.quad(S.DARK, [(VX0, y, z - 0.008), (VX0, y, z + 0.008), (dx - 0.1, y, z + 0.008), (dx - 0.1, y, z - 0.008)],
                   out=(0, 1, 0))
            x = X1 + 0.08 + (dx - X1 - 0.08) * k / 5
            b.quad(S.DARK, [(x - 0.008, y, ZB), (x + 0.008, y, ZB), (x + 0.008, y, ZF - 0.1), (x - 0.008, y, ZF - 0.1)],
                   out=(0, 1, 0))
        # Pontas das vigas do piso na frente, saindo da borda escura, com capa de bronze
        ends = [VX0 + 0.45 + i * 0.9 for i in range(int((dx - VX0 - 0.6) / 0.9) + 1)]
        y0, y1 = FLOOR - 0.2, FLOOR - 0.11
        for x in ends:
            if abs(x - (VX0 + X1) / 2) < 0.85:
                continue   # atrás da pedra de degrau
            b.box(S.DARK, (x - 0.04, y0, dz - 0.02), (x + 0.04, y1, dz + 0.03), along='z', faces='xXy')
            b.box(S.BRONZE, (x - 0.04, y0, dz + 0.03), (x + 0.04, y1, dz + 0.04), faces='xXZY')
    # Colisão: um bloco só para as duas pernas do L (o resto dele fica dentro do corpo da casa)
    b.col_box((VX0, 0, ZB), (dx, FLOOR, dz))
    # Pedras de degrau (rampa na colisão): uma na frente dos shoji e uma na ponta, para quem vem da entrada
    b.steps(((VX0 + X1) / 2, FLOOR, dz), '+z', 1.5, run=0.4, mat=S.GRANITE)
    b.steps((VX0, FLOOR, ZF + 0.08 + STEP_W / 2), '-x', STEP_W, run=0.4, mat=S.GRANITE)


def genkan(b):
    """
    Entrada: laje de pedra, dois pilares redondos sobre pedras, vigas com as pontas de bronze, um
    telhadinho de duas águas que sai do principal, a empena com montante, travessa e o brasão, e
    as lanternas de papel nas pontas da viga da frente.
    """
    pz = ZF + PORCH_D
    b.box(S.GRANITE, (GC - PORCH_W - 0.3, 0, ZF + 0.1), (GC + PORCH_W + 0.3, 0.07, pz + 0.3), faces='xXZY')
    b.box(S.GRANITE, (XS[1] + 0.12, 0.07, ZF + 0.1), (XS[2] - 0.12, 0.2, ZF + 0.48), faces='xXZY')
    top = PORCH_PLATE
    beam_end = PORCH_W + 0.22
    for sign in (-1, 1):
        x = GC + sign * PORCH_W
        # Colisão do pilar: prisma de três lados (8 triângulos em vez de 12), com a face plana para a frente
        b.post(x, pz, 0.17, top, size=0.18, col=False, shape='round')
        b.col_prism([(x - 0.1, pz + 0.09), (x + 0.1, pz + 0.09), (x, pz - 0.11)], 0, top)
        AD.stone_base(b, x, pz, 0.07, 0.2, 0.18, 0.14, n=8)
        with b.details():
            AD.lathe(b, S.BRONZE, x, pz, [(0.11, 0.19), (0.11, 0.26)], n=10, caps='Y')
            AD.lathe(b, S.BRONZE, x, pz, [(0.106, top - 0.3), (0.106, top - 0.22)], n=10)
        b.box(S.DARK, (x - 0.07, top - 0.2, ZF), (x + 0.07, top, pz), along='z', faces='xXy')
        # ponta da viga da frente encapada de bronze
        xe = GC + sign * beam_end
        x0, x1 = sorted((xe, xe - sign * 0.1))
        b.box(S.BRONZE, (x0 - 0.005, top - 0.225, pz - 0.085), (x1 + 0.005, top + 0.005, pz + 0.085), faces='xXyzZ')
    b.box(S.DARK, (GC - beam_end, top - 0.22, pz - 0.08), (GC + beam_end, top, pz + 0.08),
          along='x', faces='xXyzZ')
    roof = b.roof((GC - PORCH_W, ZF - PORCH_BACK, GC + PORCH_W, pz), top, S.ROOF_TILED, hip=0.0, axis='z',
                  overhang=0.45, verge=0.35, pitch=math.radians(30), sag=0.0, lift=0.0, thickness=0.16, lip=0.5,
                  ridge=(0.26, 0.18), **TILES)
    ridge = roof['ridge_y']

    # Empena: montante (tsuka) no meio e travessa (nuki) aparentes, e o brasão no cruzamento
    apex = ridge - 0.18 - 0.03             # onde o triângulo da empena encontra o forro
    rise = apex - top
    zf = pz + 0.005
    b.box(S.DARK, (GC - 0.06, top, zf), (GC + 0.06, apex - 0.1, zf + 0.04), faces='xXZ')
    ny = top + rise * 0.28
    half = PORCH_W * (1 - (ny + 0.05 - top) / rise) - 0.12
    b.box(S.DARK, (GC - half, ny - 0.05, zf), (GC + half, ny + 0.05, zf + 0.04), along='x', faces='xXZyY')
    with b.details():
        mon(b, GC, ny, zf + 0.04, (0, 1), r=0.14)
        # lanternas de papel nas pontas da viga da frente, por fora dos pilares
        for sign in (-1, 1):
            AD.paper_lantern(b, GC + sign * beam_end, top - 0.22, pz, r=0.11, h=0.32, cord=0.1, n=8)
    return roof


def wing(b):
    """Ala da cozinha nos fundos: mais baixa, de tábuas e reboco, com porta, janela e duas águas."""
    b.center = (WXC, (ZW + ZB) / 2)
    b.box(S.STONE, (WX0 - 0.1, 0, ZW - 0.1), (WX1 + 0.1, WING_FOOT, ZB), faces='xXzY')
    for x in (WX0, WXC, WX1):
        AD.column(b, S.DARK, x, ZW, WING_FOOT, WING_PLATE, POST / 2, shape='chamfer')
    sides = (((WX0, ZB), (WX0, ZW)), ((WX0, ZW), (WX1, ZW)), ((WX1, ZW), (WX1, ZB)))
    for a, c in sides:
        b.wall(a, c, WING_FOOT, WING_BOARD, S.WOOD)
        b.wall(a, c, WING_BOARD, WING_PLATE, S.PLASTER)
        wall_box(b, S.DARK, a, c, WING_PLATE - 0.18, WING_PLATE, 0.07, ends=False)
        wall_box(b, S.DARK, a, c, WING_FOOT, WING_FOOT + 0.12, 0.07, ends=False)
        wall_box(b, S.DARK, a, c, WING_BOARD - 0.05, WING_BOARD + 0.06, 0.05, ends=False)
    b.panel((WX0 + 0.4, ZW), (WXC - 0.4, ZW), WING_FOOT, 2.0, 'door')
    moulding(b, (WX0 + 0.4, ZW), (WXC - 0.4, ZW), WING_FOOT + 0.12, 2.0, sill=False)
    window(b, (WXC + 0.45, ZW), (WX1 - 0.45, ZW), 1.0, 1.75, margin=0.0)
    window(b, (WX1, ZW + 0.7), (WX1, ZW + 1.7), 1.0, 1.75, margin=0.0, bars=False)
    b.box(S.GRANITE, (WX0 + 0.3, 0, ZW - 0.5), (WXC - 0.3, 0.1, ZW - 0.1), faces='xXzY')
    b.col_box((WX0, 0, ZW), (WX1, WING_PLATE, ZB))
    roof = b.roof((WX0, ZW, WX1, ZB + WING_IN), WING_PLATE, S.ROOF_TILED, hip=0.0, axis='z', overhang=0.55,
                  verge=0.35, pitch=math.radians(26), sag=0.0, lift=0.0, thickness=0.16, ridge=(0.26, 0.18),
                  rafters=False, **TILES)
    b.panel((WXC - 0.32, ZW), (WXC + 0.32, ZW), WING_PLATE + 0.06, WING_PLATE + 0.42, 'lattice')
    b.center = (0.0, ZC)
    return roof


def yard_props(b):
    """Lenha empilhada e dois barris encostados nos fundos, ao lado da ala (uma caixa de colisão)."""
    z1 = ZB - 0.12
    x0, x1 = -1.75, -0.4
    b.box(S.DARK, (x0, 0, z1 - 0.46), (x1, 0.62, z1), along='x', faces='xXzY')
    b.box(S.WOOD, (x0 + 0.12, 0.62, z1 - 0.42), (x1 - 0.12, 0.9, z1 - 0.02), along='x', faces='xXzY')
    for x in (x0 - 0.03, x1 + 0.03):
        b.box(S.DARK, (x - 0.04, 0, z1 - 0.3), (x + 0.04, 1.02, z1 - 0.22), faces='xXzZY')
    with b.details():   # topos das toras na frente da pilha (discos rentes à face da lenha)
        r = 0.075
        hexa = [(r * math.cos(2 * math.pi * k / 6), r * math.sin(2 * math.pi * k / 6)) for k in range(6)]
        for row in range(4):
            y = 0.09 + row * 0.15
            off = 0.0 if row % 2 else 0.08
            n = int((x1 - x0 - 0.12 - off) / 0.16)
            for i in range(n):
                x = x0 + 0.1 + off + i * 0.16
                pts = [(x + u, y + v, z1 - 0.47) for u, v in hexa]
                AD._emit(b.mb(S.WOOD), pts, [(0.5 + u / r / 2, 0.5 + v / r / 2) for u, v in hexa], (0, 0, -1))
    barrel(b, 0.0, z1 - 0.32, 0.29, 0.84)
    barrel(b, 0.58, z1 - 0.3, 0.27, 0.78)
    b.col_box((x0 - 0.05, 0, z1 - 0.6), (0.86, 0.86, ZB))


def build():
    b = Building('house-chief', center=(0.0, ZC))
    main_body(b)
    veranda(b)
    genkan(b)
    wing(b)

    # Telhado principal: telha, irimoya, levemente curvo, com empena de reboco
    roof = b.roof((-X1, ZB, X1, ZF), PLATE, S.ROOF_TILED, hip=HIP, gable_mat=S.PLASTER, overhang=OVER,
                  pitch=math.radians(28), sag=0.3, lift=0.32, corner_span=1.8, ridge=(0.36, 0.28),
                  rafter=(0.09, 0.11, 0.7), **TILES)
    ridge = roof['ridge_y']
    half = roof['half'][0] - (Z1 + OVER) * HIP      # meia cumeeira = borda da empena
    for sign in (1, -1):
        gx = sign * (half - 0.4)                    # plano da empena (gable_inset padrão)
        y0, y1 = ridge - 1.22, ridge - 0.94   # abaixo do gegyo do kit
        b.panel((gx, ZC - 0.5), (gx, ZC + 0.5), y0, y1, 'lattice')
        b.center = (0.0, ZC)
        moulding(b, (gx, ZC - 0.5), (gx, ZC + 0.5), y0, y1)
    smoke_vent(b, -1.6, ridge)
    yard_props(b)
    return b


CLOSE = [
    ('entrance', dict(az=10, el=-4, center=(GC, 2.2, ZF + 1.2), size=4.6)),
    ('side-door', dict(az=-70, el=4, center=(-X1, 1.6, ZB + 1.5 * K), size=3.6)),
    ('veranda', dict(az=40, el=10, center=(X1 + 0.3, 1.4, ZF + 0.4), size=4.0)),
    ('gable', dict(az=70, el=14, center=(X1 - 0.5, 4.3, ZC), size=4.6)),
    ('back', dict(az=200, el=10, center=(WXC - 1.5, 1.6, ZW + 1.0), size=6.0)),
]
finish(build(), budget=8000, closeups=CLOSE)
