"""
Estábulo da vila (umaya): galpão comprido e baixo de 4 x 2 vãos, ABERTO NA FRENTE, para os cavalos e
o boi de carga. Fundo e laterais de barro com saia de tábuas sobre um rodapé de pedra, frente só de
pilares escuros, chão de terra e telhado de tábuas em duas águas, com ripas e pedras em cima. O
beiral da frente é mais comprido que o de trás: a terça dele fica 0,40 m à frente dos pilares, na
ponta dos tirantes, escorada por mãos-francesas.

Dentro: três baias de um vão (as da esquerda), separadas por meias-paredes de tábuas de 1,20 m e
fechadas na frente por duas traves de correr; em cada uma, palha no chão e um cocho no fundo. O
quarto vão (o da direita) é o depósito, aberto: monte de feno, cavalete com sela, arreios na parede,
forcado e balde. Na frente, a 1,5 m dos pilares, a trave de amarrar e um cocho d'água de pedra.
Sem animais: eles são modelos à parte.

Kit 2 (detalhado): telhado de tábuas com as ripas do kit descendo as águas, capa de tábuas na
cumeeira e pedras arredondadas encostadas nas ripas; pilares chanfrados, os da frente sobre pedras;
mãos-francesas curvas; mata-juntas na saia de tábuas e molduras nos respiros. Nas baias: meias-paredes
com corrimão roliço e travessa, varas roliças apoiadas em ganchos (a do meio tem uma portinhola de
tábuas com mão-francesa e dobradiças), cocho de tábuas inclinadas com cintas e pés. No depósito:
fardos de feno amarrados e um monte solto em cima, sela com manta e estribos de laca no cavalete,
régua de cavilhas com corda enrolada, cabresto, sandálias de palha do cavalo e foice; forcado roliço
e baldes de aduelas com aros. Na frente: trave de amarrar roliça com argolas, concha de bambu no
cocho de pedra, e a tabuinha da sorte (ferradura e amuleto) no pilar da entrada do depósito.
Nada disso tem colisão: os 14 sólidos são os mesmos de antes.

Jogo: a Nagi ENTRA andando no vão do depósito (1,66 m entre os pilares, 2,39 m livres sob o beiral).
A colisão do telhado é própria e OCA (aba plana no beiral da frente + uma laje inclinada por água),
para ela poder pular lá dentro: no meio da profundidade, onde o telhado é alto, ela pula as
meias-paredes de uma baia para a outra. Do chão, de fora, ela se pendura no beiral da frente (aba a
~2,84 m) e anda no telhado até a cumeeira.

Rodar:  blender -b -P tools/blender/build-stable.py   (ou: npm run assets:build -- stable)
Gera:   assets-src/stable.blend, frontend/public/assets/models/stable.glb,
        docs/previews/stable.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
NX, NZ = 4, 2                       # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2     # meia largura e meia profundidade das paredes
PLATE = 2.8                         # topo das paredes e da terça do beiral da frente
TOP_BEAM = S.BEAM * 1.3             # altura da viga do topo que frame() desenha
TIE_Y1 = PLATE - TOP_BEAM           # topo dos tirantes (passam por baixo da viga da frente)
TIE_Y0 = TIE_Y1 - 0.17
FOOT = 0.2                          # rodapé de pedra sob as paredes
SKIRT = 1.05                        # topo da saia de tábuas
INNER = 0.04                        # a face de dentro da parede fica este tanto para dentro do eixo
ZW = -Z1 + INNER                    # face de dentro da parede do fundo

# Telhado: o retângulo dele avança EXT além dos pilares da frente (a terça do beiral), então a
# cumeeira fica em z = EXT / 2 e o beiral da frente tem 1,0 m contra 0,6 m do de trás
EXT = 0.4
ZP = Z1 + EXT                       # eixo da terça do beiral da frente
CZ = EXT / 2                        # z da cumeeira
ROOF = dict(S.ROOF_BOARD, overhang=0.6, verge=0.5)
LIP = 0.9                           # largura da aba plana de colisão no beiral da frente
SLAB = 0.16                         # espessura das lajes inclinadas de colisão
RAFTER = 0.09                       # altura dos caibros sob o forro

# Baias (três vãos da esquerda) e depósito (vão da direita)
STALLS = [(-X1 + i * K, -X1 + (i + 1) * K) for i in range(3)]
DOOR_STALL = 1                      # a baia do meio fecha com portinhola; as outras, com varas
DIVIDERS = (-K, 0.0, K)             # meias-paredes; a última separa a baia 3 do depósito
DIV_H = 1.2
BAR, BAR_TOP, BAR_LOW = 0.09, 1.12, 0.6   # traves da frente das baias: seção, topo da de cima, eixo da de baixo
MANGER = (0.3, 0.7, 0.42)           # cocho: fundo, borda, profundidade
HAY = (K + 0.1, K + 1.22, -0.55)     # monte de feno: x0, x1, z da frente
RACK_X = X1 - 0.34                  # eixo do cavalete da sela
STORE_H = 1.0                       # altura da colisão do feno + cavalete

# Na frente: trave de amarrar e cocho d'água de pedra, a 1,5 m dos pilares
RAIL_Z = Z1 + 1.5
RAIL_X = (-3.25, -0.35)
RAIL_H = 1.1
TROUGH = (0.25, RAIL_Z - 0.3, 1.55, RAIL_Z + 0.3)
TROUGH_H = 0.48


# =================== peças miúdas ===================
def ring_pts(x, z, r, n, y):
    """Pontos de um polígono regular horizontal de raio (até o vértice) r, com uma face olhando para +z."""
    return [Vector((x + r * math.sin((j + 0.5) * 2 * math.pi / n), y, z + r * math.cos((j + 0.5) * 2 * math.pi / n)))
            for j in range(n)]


def bucket(b, x, z, r_bot, r_top, h, n=8, water=None, upside=False, hoops=(0.2, 0.75)):
    """
    Balde de aduelas (faces retas: cada uma é uma aduela) com aros escuros. `water`: profundidade
    da água abaixo da boca (desenha a parede de dentro e a água). `upside`: emborcado (fundo em cima).
    """
    lo_r, hi_r = (r_top, r_bot) if upside else (r_bot, r_top)
    lo, hi = ring_pts(x, z, lo_r, n, 0.0), ring_pts(x, z, hi_r, n, h)
    w = 2 * hi_r * math.sin(math.pi / n) / T
    for j in range(n):
        k = (j + 1) % n
        a = (j + 1) * 2 * math.pi / n
        out = (math.sin(a), 0, math.cos(a))
        uvs = [(j * w, 0), ((j + 1) * w, 0), ((j + 1) * w, h / T), (j * w, h / T)]
        b.quad(S.WOOD, [lo[j], lo[k], hi[k], hi[j]], uvs, out)
        if water is not None:
            wy = h - water
            mid = [p.lerp(q, (wy) / h) for p, q in zip(lo, hi)]
            b.quad(S.WOOD, [mid[j], mid[k], hi[k], hi[j]], uvs, tuple(-c for c in out))
    if water is not None:
        wy = h - water
        pts = [p.lerp(q, wy / h) for p, q in zip(lo, hi)]
        b.quad(S.DARK, pts, [(0.31 + p.x * 0.02, 0.47 + p.z * 0.02) for p in pts], (0, 1, 0))
    elif upside:
        b.quad(S.WOOD, hi, out=(0, 1, 0))
    with b.details():
        for f in hoops:   # aros: anel um tico mais largo que o balde, na mesma divisão
            ya, yb = h * f - 0.022, h * f + 0.022
            ra = lo_r + (hi_r - lo_r) * ya / h + 0.008
            rb = lo_r + (hi_r - lo_r) * yb / h + 0.008
            A, B = ring_pts(x, z, ra, n, ya), ring_pts(x, z, rb, n, yb)
            for j in range(n):
                k = (j + 1) % n
                a = (j + 1) * 2 * math.pi / n
                b.quad(S.DARK, [A[j], A[k], B[k], B[j]], out=(math.sin(a), 0, math.cos(a)))


def pole(b, mat, a, c, r, n=6, caps=True):
    """Vara roliça reta de `a` até `c` (trave, cavilha, cabo)."""
    AD.rope(b, mat, [a, c], r, n=n, caps=caps)


def loop(b, mat, c, axes, rx, ry, r, n=10, sides=4, arc=(0.0, 2 * math.pi)):
    """Laçada (corda enrolada, argola, aro): elipse de raios rx, ry no plano dos eixos `axes` = (u, v)."""
    u, v = Vector(axes[0]), Vector(axes[1])
    a0, a1 = arc
    pts = [Vector(c) + u * (rx * math.cos(a0 + (a1 - a0) * i / n)) + v * (ry * math.sin(a0 + (a1 - a0) * i / n))
           for i in range(n + 1)]
    AD.rope(b, mat, pts, r, n=sides)


def bale(b, x0, x1, y0, y1, z0, z1, ties=2):
    """Fardo de feno: bloco de palha com as quinas de cima chanfradas e cintas de corda escura."""
    c = 0.05
    xa, xb = x0, x1
    sec = [(z0, y0), (z1, y0), (z1, y1 - c), (z1 - c, y1), (z0 + c, y1), (z0, y1 - c)]
    for (za, ya), (zb, yb) in zip(sec, sec[1:]):
        if ya == yb == y0:
            continue
        n = Vector((0, -(zb - za), yb - ya))
        # face da volta: normal para fora do centro da seção
        mid = Vector((0, (ya + yb) / 2 - (y0 + y1) / 2, (za + zb) / 2 - (z0 + z1) / 2))
        if n.dot(mid) < 0:
            n = -n
        out = tuple(n)
        b.quad(S.THATCH, [(xa, ya, za), (xb, ya, za), (xb, yb, zb), (xa, yb, zb)], out=out)
    for xe, sx in ((xa, -1), (xb, 1)):
        b.quad(S.THATCH, [(xe, y, z) for z, y in sec], [(z / T, y / T) for z, y in sec], (sx, 0, 0))
    with b.details():
        for i in range(ties):
            x = xa + (xb - xa) * (i + 1) / (ties + 1)
            e = 0.012
            ring = [(z0 - e, y0 + 0.01), (z0 - e, y1 - c), (z0 + c, y1 + e), (z1 - c, y1 + e), (z1 + e, y1 - c),
                    (z1 + e, y0 + 0.01)]
            AD.rope(b, S.DARK, [(x, y, z) for z, y in ring], 0.014, n=4)


def stone(b, rng, x, z, base_y):
    """Pedra arredondada do telhado (enfeite: sem colisão), achatada e um pouco enterrada nas tábuas."""
    r = rng.uniform(0.13, 0.19)
    h = r * rng.uniform(0.75, 0.95)
    AD.lathe(b, S.STONE, x, z, [(r * 0.75, base_y - 0.04), (r, base_y + h * 0.3), (r * 0.8, base_y + h * 0.75),
                                (0.0, base_y + h)], n=6, turn=rng.uniform(0, 1))


def curved_brace(b, x, a, c, bow, w=0.085, depth=0.08, n=5):
    """
    Mão-francesa curva no plano z-y (de lado), de a = (z, y) a c = (z, y), com a barriga `bow`
    para baixo e para fora (negativa: em arco, para cima e para dentro). Peça recortada do kit, com o veio ao comprido.
    """
    a, c = Vector(a), Vector(c)
    d = (c - a).normalized()
    nrm = Vector((d.y, -d.x))               # para baixo/fora
    mid_line = [a.lerp(c, i / n) + nrm * (bow * math.sin(math.pi * i / n)) for i in range(n + 1)]
    lower, upper = [], []
    for i, p in enumerate(mid_line):
        t = (mid_line[min(i + 1, n)] - mid_line[max(i - 1, 0)]).normalized()
        m = Vector((t.y, -t.x))
        lower.append(p + m * (w / 2))
        upper.append(p - m * (w / 2))
    prof = [(p.x, p.y) for p in lower] + [(p.x, p.y) for p in reversed(upper)]
    AD.extrude(b, S.DARK, prof, (x, 0, 0), (0, 0, 1), (0, 1, 0), depth)


# =================== do script anterior ===================
def rafter(b, x, sign, eave, ridge, w=0.08, d=RAFTER):
    """
    Caibro sob o telhado, do beiral (ponto `eave` = (y, z) da face de baixo das tábuas) até a
    cumeeira (`ridge`). Só as faces que se veem de baixo: fundo, dois lados e o topo no beiral.
    """
    (ya, za), (yb, zb) = eave, ridge
    length = math.hypot(zb - za, yb - ya) / T
    h = w / 2
    b.quad(S.DARK, [(x - h, ya - d, za), (x + h, ya - d, za), (x + h, yb - d, zb), (x - h, yb - d, zb)],
           [(0, 0), (w / T, 0), (w / T, length), (0, length)], (0, -1, 0))
    for side in (-1, 1):
        xs = x + side * h
        b.quad(S.DARK, [(xs, ya - d, za), (xs, ya, za), (xs, yb, zb), (xs, yb - d, zb)],
               [(0, 0), (d / T, 0), (d / T, length), (0, length)], (side, 0, 0))
    b.quad(S.DARK, [(x - h, ya - d, za), (x + h, ya - d, za), (x + h, ya, za), (x - h, ya, za)],
           [(0, 0), (w / T, 0), (w / T, d / T), (0, d / T)], (0, 0, sign))


def col_slab(b, lo, hi, width, thick=SLAB):
    """
    Laje inclinada só de colisão: a face de cima vai do ponto `lo` ao `hi` (meio de cada borda) e tem
    `width` de largura. Usa beam(col=True) do kit, que cria o sólido convexo, e descarta a malha
    visível que vem junto (o kit não tem um sólido inclinado sem malha).
    """
    lo, hi = Vector(lo), Vector(hi)
    n = (hi - lo).normalized().cross(Vector((1, 0, 0)))
    if n.y < 0:
        n = -n
    mb = b.mb(S.DARK)
    nv, nf = len(mb.verts), len(mb.faces)
    b.beam(S.DARK, lo - n * (thick / 2), hi - n * (thick / 2), width, thick, col=True)
    del mb.verts[nv:], mb.weights[nv:], mb.faces[nf:], mb.uvs[nf:], mb.smooth[nf:]


# =================== paredes ===================
def walls(b):
    """Três paredes: por fora saia de tábuas e barro, por dentro o mesmo; rodapé de pedra; colisão."""
    top = PLATE - TOP_BEAM
    sides = (
        ((-X1, -Z1), (X1, -Z1), (0, 0, 1)),
        ((-X1, -Z1), (-X1, Z1), (1, 0, 0)),
        ((X1, -Z1), (X1, Z1), (-1, 0, 0)),
    )
    for a, c, inward in sides:
        b.center = (0.0, 0.0)
        b.wall(a, c, FOOT, SKIRT, S.WOOD)
        b.wall(a, c, SKIRT, top, S.EARTH)
        # Face de dentro: o kit só desenha a de fora, então viro o "centro" para o lado de fora
        b.center = (a[0] - inward[0] * 50, a[1] - inward[2] * 50)
        b.wall(a, c, 0, SKIRT, S.WOOD, offset=INNER)
        b.wall(a, c, SKIRT, top, S.EARTH, offset=INNER)
    b.center = (0.0, 0.0)

    # Régua escura sobre a saia e rodapé de pedra (as laterais fecham os cantos)
    e, f = 0.12, 0.05
    b.box(S.DARK, (-X1, SKIRT - 0.03, -Z1 - f), (X1, SKIRT + 0.08, -Z1), along='x', faces='zyY')
    b.box(S.STONE, (-X1, 0, -Z1 - e), (X1, FOOT, -Z1), faces='zY')
    for sign, out in ((-1, 'x'), (1, 'X')):
        xa, xb = sorted((sign * X1, sign * (X1 + f)))
        b.box(S.DARK, (xa, SKIRT - 0.03, -Z1), (xb, SKIRT + 0.08, Z1), along='z', faces=out + 'yY')
        xa, xb = sorted((sign * X1, sign * (X1 + e)))
        b.box(S.STONE, (xa, 0, -Z1 - e), (xb, FOOT, Z1 + e), faces=out + 'zZY')

    # Mata-juntas na saia de tábuas, por fora: quatro ripas por vão, entre os pilares (2,5 cm de relevo)
    with b.details():
        bw, bd = 0.045, 0.025
        for i in range(NX):
            for k in range(1, 5):
                x = -X1 + i * K + k * K / 5
                b.box(S.DARK, (x - bw / 2, FOOT, -Z1 - bd), (x + bw / 2, SKIRT - 0.03, -Z1), faces='xXzY')
        for sign in (-1, 1):
            for i in range(NZ):
                for k in range(1, 5):
                    z = -Z1 + i * K + k * K / 5
                    xa, xb = sorted((sign * X1, sign * (X1 + bd)))
                    b.box(S.DARK, (xa, FOOT, z - bw / 2), (xb, SKIRT - 0.03, z + bw / 2),
                          faces=('X' if sign > 0 else 'x') + 'zZY')

    # Face de dentro das vigas do topo (frame() só desenha a de fora) nos quatro lados
    h = S.BEAM / 2
    b.box(S.DARK, (-X1, top, -Z1), (X1, PLATE, -Z1 + h), along='x', faces='Z')
    b.box(S.DARK, (-X1, top, Z1 - h), (X1, PLATE, Z1), along='x', faces='z')
    b.box(S.DARK, (-X1, top, -Z1), (-X1 + h, PLATE, Z1), along='z', faces='X')
    b.box(S.DARK, (X1 - h, top, -Z1), (X1, PLATE, Z1), along='z', faces='x')

    # Respiro de treliça no alto do fundo de cada baia (por fora e por dentro), com moldura e peitoril por fora
    for x0, x1 in STALLS:
        b.center = (0.0, 0.0)
        b.panel((x0 + 0.46, -Z1), (x1 - 0.46, -Z1), 1.5, 2.05, 'lattice')
        b.center = (0.0, -50.0)
        b.panel((x0 + 0.46, -Z1), (x1 - 0.46, -Z1), 1.5, 2.05, 'lattice', offset=INNER + 0.02)
        xa, xb, m = x0 + 0.46, x1 - 0.46, 0.06
        b.box(S.DARK, (xa - m, 2.05, -Z1 - 0.06), (xb + m, 2.05 + m, -Z1), along='x', faces='xXyYz')
        b.box(S.DARK, (xa - m - 0.05, 1.5 - m, -Z1 - 0.09), (xb + m + 0.05, 1.5, -Z1), along='x', faces='xXyYz')
        for xs in (xa - m, xb):
            b.box(S.DARK, (xs, 1.5, -Z1 - 0.05), (xs + m, 2.05, -Z1), faces='xXz')
        with b.details():   # varões da treliça em relevo, por fora
            for k in range(1, 6):
                xv = xa + (xb - xa) * k / 6
                pole(b, S.DARK, (xv, 1.5, -Z1 - 0.035), (xv, 2.05, -Z1 - 0.035), 0.016, n=4, caps=False)
    b.center = (0.0, 0.0)

    # Colisão: uma placa por parede (as laterais cobrem os pilares de canto)
    o, i = 0.1, 0.1
    b.col_box((-X1 - o, 0, -Z1 - o), (X1 + o, PLATE, -Z1 + i))
    b.col_box((-X1 - o, 0, -Z1 + i), (-X1 + i, PLATE, Z1 + o))
    b.col_box((X1 - i, 0, -Z1 + i), (X1 + o, PLATE, Z1 + o))


# =================== telhado ===================
def roof_and_ceiling(b):
    """Telhado de tábuas com ripas e pedras; por baixo forro, caibros, terças, tirantes e mãos-francesas."""
    roof = b.roof((-X1, -Z1, X1, ZP), PLATE, ROOF, gable_mat=S.WOOD, col=False, detail=True, rafters=False)
    ex, ez = roof['half']
    th, tan = ROOF['thickness'], math.tan(ROOF['pitch'])
    zf, zb = CZ + ez, CZ - ez               # bordas dos beirais da frente e de trás
    crest = roof['eave_y'] + tan * ez       # topo das tábuas na cumeeira
    peak = crest - th                       # face de baixo das tábuas na cumeeira

    def roof_y(z):
        return roof['eave_y'] + tan * (ez - abs(z - CZ))

    # Colisão oca: aba plana no beiral da frente (onde ela se pendura) e uma laje por água. A da
    # frente sai da aba, como a do kit; a de trás acompanha as tábuas até a borda (sem aba)
    lip = roof['lip_y']
    b.col_box((-ex, lip - FASCIA, zf - LIP), (ex, lip, zf))
    col_slab(b, (0, lip, zf - LIP), (0, crest, CZ), 2 * ex)
    col_slab(b, (0, roof['eave_y'], zb), (0, crest, CZ), 2 * ex)

    # Forro: a face de baixo das tábuas entre as paredes (o kit só fecha os beirais) e a empena por dentro
    for z in (-Z1, ZP):
        b.quad(S.WOOD, [(-X1, PLATE, z), (X1, PLATE, z), (X1, peak, CZ), (-X1, peak, CZ)], out=(0, -1, 0))
    for sign in (-1, 1):
        x = sign * (X1 - S.BEAM / 2)
        b.quad(S.WOOD, [(x, PLATE, -Z1), (x, PLATE, ZP), (x, peak, CZ)], out=(-sign, 0, 0))
        # Respiro de treliça no alto da empena, por fora, com moldura
        b.panel((sign * X1, CZ - 0.45), (sign * X1, CZ + 0.45), PLATE + 0.1, PLATE + 0.5, 'lattice')
        xa, xb = sorted((sign * X1, sign * (X1 + 0.06)))
        out = 'X' if sign > 0 else 'x'
        for ya, yb in ((PLATE + 0.04, PLATE + 0.1), (PLATE + 0.5, PLATE + 0.56)):
            b.box(S.DARK, (xa, ya, CZ - 0.51), (xb, yb, CZ + 0.51), along='z', faces=out + 'yYzZ')
        for za, zc in ((CZ - 0.51, CZ - 0.45), (CZ + 0.45, CZ + 0.51)):
            b.box(S.DARK, (xa, PLATE + 0.1, za), (xb, PLATE + 0.5, zc), faces=out + 'zZ')

    # Caibros do beiral à cumeeira, a cada meio vão (as pontas aparecem por fora, sob o beiral)
    for i in range(-3, 4):
        rafter(b, i * K / 2, 1, (roof['eave_y'] - th, zf - 0.05), (peak, CZ))
        rafter(b, i * K / 2, -1, (roof['eave_y'] - th, zb + 0.05), (peak, CZ))
    # Cumeeira e terça do beiral da frente: passam pelas empenas e aparecem sob o beiral lateral
    xe = ex - 0.1
    b.box(S.DARK, (-xe, peak - 0.24, CZ - 0.07), (xe, peak - 0.07, CZ + 0.07), along='x', faces='xXyzZ')
    b.box(S.DARK, (-xe, TIE_Y1, ZP - 0.06), (xe, PLATE, ZP + 0.06), along='x', faces='xXyzZ')
    for sign in (-1, 1):  # pontas da viga do topo da parede do fundo, sob o beiral lateral
        xa, xb = sorted((sign * (X1 + S.POST / 2), sign * xe))
        b.box(S.DARK, (xa, TIE_Y1, -Z1 - 0.07), (xb, PLATE, -Z1 + 0.07), along='x',
              faces=('X' if sign > 0 else 'x') + 'yzZ')
    # Tirantes do fundo até a terça do beiral (nas pontas, só o balanço), pendurais e mãos-francesas
    # curvas do pilar até a ponta do tirante
    for i in range(NX + 1):
        x = -X1 + i * K
        inside = 0 < i < NX
        b.box(S.DARK, (x - 0.07, TIE_Y0, -Z1 + 0.07 if inside else Z1 + S.POST / 2), (x + 0.07, TIE_Y1, ZP + 0.14),
              along='z', faces='xXyZ')
        if inside:
            b.post(x, CZ, TIE_Y1, peak - 0.24, size=0.12, col=False, shape='chamfer')
        curved_brace(b, x, (Z1 + 0.06, 1.92), (ZP - 0.02, TIE_Y0 + 0.02), -0.06)

    # Capa da cumeeira: duas tábuas em V invertido por cima da junta das águas, com as pontas abertas
    with b.details():
        cap_w, cap_t = 0.2, 0.035
        cy = crest + 0.01
        for sign in (-1, 1):
            za, zc = CZ, CZ + sign * cap_w
            ya, yc = cy + cap_t, cy - tan * cap_w + cap_t
            b.quad(S.DARK, [(-ex - 0.04, ya, za), (ex + 0.04, ya, za), (ex + 0.04, yc, zc), (-ex - 0.04, yc, zc)],
                   [(0, 0), (2 * ex / T, 0), (2 * ex / T, cap_w / T), (0, cap_w / T)], (0, 1, sign))
            b.quad(S.DARK, [(-ex - 0.04, yc, zc), (ex + 0.04, yc, zc), (ex + 0.04, yc - cap_t, zc), (-ex - 0.04, yc - cap_t, zc)],
                   out=(0, 0, sign))
        for sx in (-1, 1):
            xe2 = sx * (ex + 0.04)
            for sign in (-1, 1):
                b.quad(S.DARK, [(xe2, cy, CZ), (xe2, cy - tan * cap_w, CZ + sign * cap_w),
                                (xe2, cy - tan * cap_w + cap_t, CZ + sign * cap_w), (xe2, cy + cap_t, CZ)], out=(sx, 0, 0))
        # Varas de amarrar a capa, a cada vão
        for i in range(NX + 1):
            x = -X1 + i * K
            pole(b, S.DARK, (x, cy + cap_t + 0.012 - tan * 0.19, CZ - 0.19), (x, cy + cap_t + 0.03, CZ), 0.014, n=4, caps=False)
            pole(b, S.DARK, (x, cy + cap_t + 0.03, CZ), (x, cy + cap_t + 0.012 - tan * 0.19, CZ + 0.19), 0.014, n=4, caps=False)

    # Tábuas cruzadas nas pontas da cumeeira: seguem as águas e passam do cume (silhueta)
    a = ROOF['pitch']
    for sx in (-1, 1):
        for sign in (-1, 1):
            d = (0, math.sin(a), -sign * math.cos(a))
            p = (0, math.cos(a), sign * math.sin(a))
            AD.extrude(b, S.DARK, [(-0.55, 0.0), (0.42, 0.0), (0.48, 0.11), (-0.55, 0.11)],
                       (sx * (ex + 0.03 + 0.04 * (sign > 0)), crest + 0.01, CZ), d, p, 0.04)

    # Ripas ao comprido do telhado e pedras redondas encostadas nelas pelo lado de cima, segurando
    # as tábuas (enfeite: sem colisão)
    rng = random.Random(23)
    for sign in (-1, 1):
        for row, d in enumerate((0.8, 1.9)):
            z = CZ + sign * d
            y = roof_y(z) + 0.035
            b.beam(S.DARK, (-ex + 0.12, y, z), (ex - 0.12, y, z), 0.1, 0.07, bottom=False)
            n = 3 if row == 0 else 2
            for k in range(n):
                x = (k + 0.5) / n * 2 * (ex - 0.7) - (ex - 0.7) + rng.uniform(-0.4, 0.4)
                zs = z - sign * rng.uniform(0.17, 0.21)
                stone(b, rng, x, zs, roof_y(zs) + 0.035)
    return roof, roof_y


# =================== baias ===================
def manger(b, xa, xb):
    """Cocho de tábuas encostado no fundo: frente inclinada, cabeceiras em trapézio, cintas, pés e feno."""
    m0, m1, depth = MANGER
    zf0, zf1 = ZW + depth - 0.1, ZW + depth            # pé e boca da tábua da frente
    b.quad(S.WOOD, [(xa, m0, zf0), (xb, m0, zf0), (xb, m1, zf1), (xa, m1, zf1)],
           [(xa / T, 0), (xb / T, 0), (xb / T, 0.42 / T), (xa / T, 0.42 / T)], (0, -0.25, 1))
    b.quad(S.WOOD, [(xa, m0, ZW), (xb, m0, ZW), (xb, m0, zf0), (xa, m0, zf0)], out=(0, -1, 0))
    for xe, sx in ((xa, -1), (xb, 1)):
        b.quad(S.WOOD, [(xe, m0, ZW), (xe, m0, zf0), (xe, m1, zf1), (xe, m1 + 0.03, ZW)], out=(sx, 0, 0))
    with b.details():
        # borda roliça na boca, cintas escuras e as pontas das cabeceiras
        pole(b, S.DARK, (xa - 0.03, m1 + 0.015, zf1 + 0.01), (xb + 0.03, m1 + 0.015, zf1 + 0.01), 0.03)
        for x in (xa + 0.25, xb - 0.25):
            b.quad(S.DARK, [(x - 0.03, m0 - 0.005, zf0 + 0.012), (x + 0.03, m0 - 0.005, zf0 + 0.012),
                            (x + 0.03, m1 - 0.01, zf1 + 0.012), (x - 0.03, m1 - 0.01, zf1 + 0.012)], out=(0, -0.25, 1))
    for x in (xa + 0.12, xb - 0.12):    # pés chanfrados
        AD.column(b, S.DARK, x, zf0 - 0.06, 0.0, m0, 0.04, shape='chamfer')
    rim = [(xa, m1, ZW), (xb, m1, ZW), (xb, m1, zf1), (xa, m1, zf1)]
    tip = ((xa + xb) / 2, m1 + 0.12, ZW + depth * 0.45)
    for i, out in enumerate(((0, 1, -1), (1, 1, 0), (0, 1, 1), (-1, 1, 0))):
        b.quad(S.THATCH, [rim[i], rim[(i + 1) % 4], tip], out=out)


def stall_door(b, x0, x1):
    """Portinhola de tábuas na frente da baia: travessas, mão-francesa, dobradiças e tranca."""
    xa, xb = x0 + S.POST / 2 + 0.02, x1 - S.POST / 2 - 0.02
    y0, y1 = 0.22, BAR_TOP
    b.box(S.WOOD, (xa, y0, Z1 - 0.02), (xb, y1, Z1 + 0.02), along='y', faces='xXyYzZ')
    with b.details():
        zt = Z1 + 0.02
        for k in range(1, 6):   # juntas das tábuas
            x = xa + (xb - xa) * k / 6
            b.quad(S.DARK, [(x - 0.006, y0, zt + 0.002), (x + 0.006, y0, zt + 0.002), (x + 0.006, y1, zt + 0.002),
                            (x - 0.006, y1, zt + 0.002)], out=(0, 0, 1))
        for ya in (y0 + 0.08, y1 - 0.18):   # travessas
            b.box(S.DARK, (xa + 0.04, ya, zt), (xb - 0.04, ya + 0.1, zt + 0.025), along='x', faces='yYzZx' + 'X')
        AD.chamfer_beam(b, S.DARK, (xa + 0.12, y0 + 0.18, zt + 0.0125), (xb - 0.12, y1 - 0.18, zt + 0.0125), 0.025, 0.08)
        for ya in (y0 + 0.13, y1 - 0.13):   # dobradiças de ferro do lado da meia-parede da esquerda
            b.box(S.DARK, (xa - 0.05, ya - 0.025, zt + 0.025), (xa + 0.3, ya + 0.025, zt + 0.035), along='x', faces='xXyYZ')
        b.box(S.DARK, (xb - 0.1, 0.72, zt), (xb + 0.09, 0.78, zt + 0.05), along='x', faces='xXyYZ')   # tranca


def stalls(b):
    """Baias: meias-paredes de tábuas, varas na frente (ou a portinhola), palha no chão e cocho no fundo."""
    for x in DIVIDERS:
        b.box(S.WOOD, (x - 0.035, 0, ZW), (x + 0.035, DIV_H - 0.08, Z1 - S.POST / 2), faces='xX')
        # Corrimão roliço em cima e uma travessa de cada lado
        pole(b, S.WOOD, (x, DIV_H - 0.045, ZW), (x, DIV_H - 0.045, Z1 - S.POST / 2), 0.05, n=6)
        with b.details():
            for s in (-1, 1):
                xa, xb = sorted((x + s * 0.035, x + s * 0.06))
                b.box(S.DARK, (xa, 0.5, ZW), (xb, 0.6, Z1 - S.POST / 2), along='z', faces=('X' if s > 0 else 'x') + 'yY')
        # A colisão vai até a frente do pilar: os pilares do meio da frente não têm colisão própria
        b.col_box((x - 0.08, 0, -Z1 + 0.1), (x + 0.08, DIV_H, Z1 + S.POST / 2))

    for i, (x0, x1) in enumerate(STALLS):
        if i == DOOR_STALL:
            stall_door(b, x0, x1)
        else:
            # Duas varas roliças apoiadas em ganchos de madeira presos aos pilares
            for y in (BAR_LOW, BAR_TOP - BAR / 2):
                pole(b, S.WOOD, (x0 + S.POST / 2 - 0.02, y, Z1), (x1 - S.POST / 2 + 0.02, y, Z1), BAR / 2, n=6)
                with b.details():
                    for xh, sx in ((x0 + S.POST / 2, 1), (x1 - S.POST / 2, -1)):
                        xa, xb = sorted((xh, xh + sx * 0.07))
                        b.box(S.DARK, (xa, y - BAR / 2 - 0.04, Z1 - 0.06), (xb, y - BAR / 2, Z1 + 0.06), faces='xXyYzZ')
                        b.box(S.DARK, (xa, y - BAR / 2, Z1 + 0.045), (xb, y + BAR / 2 + 0.01, Z1 + 0.07), faces='xXYzZ')
        # Cama de palha
        b.box(S.THATCH, (x0 + 0.1, 0.03, ZW + 0.02), (x1 - 0.1, 0.045, Z1 - 0.2), along='x', faces='Y')
        manger(b, x0 + 0.22, x1 - 0.22)

    # Colisão: as traves das três baias num prisma só (afina até o pilar do depósito, que a
    # meia-parede cobre) e os cochos numa cunha encostada no fundo
    m0, m1, depth = MANGER
    xa, xb = -X1 + 0.1, K - 0.08
    b.col_prism([(xa, Z1 - 0.07), (xa, Z1 + 0.07), (xb, Z1)], 0, BAR_TOP)
    b.col_ramp(((xa + xb) / 2, m1, -Z1 + 0.1), '+z', xb - xa, depth - 0.06)


# =================== depósito ===================
def stirrup(b, x, y, z, sx):
    """Estribo de laca (abumi) visto de lado: sola comprida e a frente em arco, pendurado numa tira."""
    prof = [(-0.07, 0.0), (0.15, 0.0), (0.16, 0.03), (0.06, 0.05), (-0.02, 0.14), (-0.07, 0.16), (-0.09, 0.1)]
    AD.extrude(b, S.LACQUER, [(u, v) for u, v in prof], (x, y - 0.42, z), (0, 0, 1), (0, 1, 0), 0.09)
    b.quad(S.DARK, [(x, y - 0.27, z - 0.06), (x, y - 0.27, z - 0.02), (x, y, z - 0.02), (x, y, z - 0.06)], out=(sx, 0, 0))


def store(b):
    """Depósito: fardos e feno no fundo, cavalete com sela, régua de cavilhas com arreios, forcado e balde."""
    x0, x1, z1 = HAY
    # Fardos de feno amarrados: dois no chão encostados no fundo, um deitado em cima, e um monte solto
    bale(b, x0, x0 + 0.9, 0.0, 0.42, ZW + 0.02, ZW + 0.5)
    bale(b, x0 + 0.04, x0 + 0.92, 0.0, 0.42, ZW + 0.53, ZW + 1.0)
    bale(b, x0 + 0.08, x0 + 0.96, 0.42, 0.82, ZW + 0.06, ZW + 0.52)
    hx0, hx1, hz = x0 + 0.05, x0 + 0.9, ZW + 0.56   # monte solto em cima do fardo da frente
    rim = [(hx0, 0.42, hz), (hx1, 0.42, hz), (hx1, 0.42, z1 - 0.06), (hx0, 0.42, z1 - 0.06)]
    mid = [(hx0 + 0.1, 0.56, hz + 0.02), (hx1 - 0.14, 0.53, hz + 0.05), (hx1 - 0.22, 0.5, z1 - 0.14), (hx0 + 0.16, 0.54, z1 - 0.12)]
    tip = ((hx0 + hx1) / 2 - 0.12, 0.62, (hz + z1) / 2 - 0.02)
    for i in range(4):
        j = (i + 1) % 4
        side = (Vector(rim[i]) + Vector(rim[j])) / 2 - Vector(tip)
        side.y = 0.5
        b.quad(S.THATCH, [rim[i], rim[j], mid[j], mid[i]], out=side)
        b.quad(S.THATCH, [mid[i], mid[j], tip], out=(0, 1, 0))
    b.box(S.THATCH, (x0 + 0.1, 0.03, z1 + 0.05), (X1 - 0.5, 0.045, z1 + 0.7), along='x', faces='Y')  # feno solto no chão

    # Cavalete encostado na parede direita, com a sela em cima
    x, za, zc = RACK_X, ZW + 0.08, -0.62
    AD.chamfer_beam(b, S.DARK, (x, 0.83, za), (x, 0.83, zc), 0.1, 0.1)
    for z, bottom in ((zc - 0.1, True), (za + 0.1, False)):
        for sign in (-1, 1):
            AD.chamfer_beam(b, S.DARK, (x + sign * 0.03, 0.8, z), (x + sign * 0.22, 0.0, z + 0.03), 0.06, 0.06, ends=bottom)
    zs0, zs1 = -1.36, -0.84  # sela: manta de pano por baixo, couro caído dos dois lados e os dois arções de laca
    low, high = [(x - 0.23, 0.62), (x + 0.23, 0.62)], [(x - 0.12, 0.95), (x + 0.12, 0.95)]
    for k, sx in ((0, -1), (1, 1)):
        b.quad(S.CLOTH, [(low[k][0] + sx * 0.02, 0.55, zs0 - 0.06), (low[k][0] + sx * 0.02, 0.55, zs1 + 0.06),
                         (high[k][0] + sx * 0.02, 0.93, zs1 + 0.06), (high[k][0] + sx * 0.02, 0.93, zs0 - 0.06)], out=(sx, 0.3, 0))
    b.quad(S.DARK, [(low[0][0], low[0][1], zs0), (low[0][0], low[0][1], zs1), (high[0][0], high[0][1], zs1), (high[0][0], high[0][1], zs0)], out=(-1, 0.3, 0))
    b.quad(S.DARK, [(low[1][0], low[1][1], zs0), (low[1][0], low[1][1], zs1), (high[1][0], high[1][1], zs1), (high[1][0], high[1][1], zs0)], out=(1, 0.3, 0))
    b.quad(S.DARK, [(high[0][0], 0.95, zs0), (high[1][0], 0.95, zs0), (high[1][0], 0.95, zs1), (high[0][0], 0.95, zs1)], out=(0, 1, 0))
    b.quad(S.DARK, [(low[0][0], 0.62, zs1), (low[1][0], 0.62, zs1), (high[1][0], 0.95, zs1), (high[0][0], 0.95, zs1)], out=(0, 0, 1))
    with b.details():
        for z, rise in ((zs1 - 0.05, 0.13), (zs0, 0.17)):   # arções: perfil em arco de laca
            prof = [(-0.15, 0.0), (0.15, 0.0), (0.13, rise * 0.7), (0.06, rise), (-0.06, rise), (-0.13, rise * 0.7)]
            AD.extrude(b, S.LACQUER, prof, (x, 0.9, z + 0.025), (1, 0, 0), (0, 1, 0), 0.05)
        for sx in (-1, 1):
            stirrup(b, x + sx * 0.235, 0.66, (zs0 + zs1) / 2, sx)
    # Feno e cavalete numa colisão só, da meia-parede à parede direita
    b.col_box((K + 0.08, 0, -Z1 + 0.1), (X1 - 0.1, STORE_H, z1))

    # Régua com cavilhas na parede direita: corda de palha enrolada, cabresto, sandálias de palha do
    # cavalo e a foice. Tudo encostado na parede (no máximo 0,1 m para fora)
    xw = X1 - INNER
    b.box(S.DARK, (xw - 0.045, 1.74, 0.16), (xw, 1.83, 1.4), along='z', faces='xyYzZ')
    pegs = (0.3, 0.68, 1.06)
    with b.details():
        for z in pegs:
            pole(b, S.WOOD, (xw - 0.045, 1.785, z), (xw - 0.13, 1.8, z), 0.016, n=5)
            b.box(S.DARK, (xw - 0.14, 1.78, z - 0.02), (xw - 0.12, 1.83, z + 0.02), faces='xyYzZ')
        # corda enrolada: três voltas de palha penduradas na primeira cavilha
        for k, (ry, dz) in enumerate(((0.3, 0.0), (0.27, 0.025), (0.32, -0.02))):
            loop(b, S.THATCH, (xw - 0.08 + 0.012 * k, 1.78 - ry, pegs[0] + dz), ((0, 1, 0), (0, 0, 1)), ry, 0.13, 0.025, n=10, sides=5)
        # cabresto: laçadas de corda escura e a testeira de laca
        z = pegs[1]
        loop(b, S.DARK, (xw - 0.07, 1.58, z), ((0, 1, 0), (0, 0, 1)), 0.2, 0.11, 0.012, n=10, sides=4)
        loop(b, S.DARK, (xw - 0.06, 1.38, z + 0.02), ((0, 1, 0), (0, 0, 1)), 0.1, 0.09, 0.012, n=8, sides=4)
        b.box(S.LACQUER, (xw - 0.09, 1.5, z - 0.12), (xw - 0.07, 1.55, z + 0.12), along='z', faces='xyYzZ')
        AD.rope(b, S.DARK, [(xw - 0.07, 1.77, z + 0.03), (xw - 0.06, 1.4, z + 0.16), (xw - 0.05, 1.05, z + 0.2)], 0.01, n=4)
        # sandálias de palha do cavalo (umagutsu): duas solas ovais penduradas pelo cordão
        z = pegs[2]
        for k, dz in enumerate((-0.07, 0.08)):
            c = Vector((xw - 0.055 - 0.02 * k, 1.5 - 0.03 * k, z + dz))
            sole = [(0.11 * math.cos(2 * math.pi * j / 8), 0.075 * math.sin(2 * math.pi * j / 8)) for j in range(8)]
            AD.extrude(b, S.THATCH, [(v, u) for u, v in sole], c, (0, 0, 1), (0, 1, 0), 0.04)
            AD.rope(b, S.THATCH, [c + Vector((0, 0.1, 0)), Vector((xw - 0.1, 1.79, z))], 0.008, n=3)
        # foice (kama) pendurada na régua, entre as cavilhas
        zk = 0.87
        pole(b, S.WOOD, (xw - 0.03, 1.73, zk), (xw - 0.03, 1.38, zk), 0.018, n=5)
        AD.extrude(b, S.DARK, [(0.0, 0.0), (0.2, -0.02), (0.26, 0.04), (0.18, 0.02), (0.0, 0.03)],
                   (xw - 0.03, 1.38, zk), (0, 0, 1), (0, 1, 0), 0.008)

    # Forcado de madeira encostado no canto da frente: cabo roliço e três dentes
    foot, head = Vector((xw - 0.42, 0.0, 1.35)), Vector((xw - 0.05, 1.5, 1.5))
    pole(b, S.WOOD, foot, head, 0.022, n=5)
    u = (head - foot).normalized()
    side = Vector((0, 0, 1))
    with b.details():
        pole(b, S.WOOD, head - side * 0.13, head + side * 0.13, 0.02, n=4)
        for k in (-1, 0, 1):
            a = head + side * (k * 0.1)
            pole(b, S.WOOD, a, a + side * (k * 0.03) + u * 0.36, 0.012, n=4, caps=False)
    # Balde emborcado ao lado do pilar
    bucket(b, K + 0.42, 1.35, 0.17, 0.15, 0.3, upside=True)


# =================== frente ===================
def yard(b):
    """Na frente: trave de amarrar (dois postes e a barra), cocho d'água de pedra e um balde."""
    xa, xb = RAIL_X
    for x in (xa + 0.28, xb - 0.28):
        b.post(x, RAIL_Z, 0, RAIL_H + 0.18, size=0.14, col=False, shape='round')
        AD.lathe(b, S.DARK, x, RAIL_Z, [(0.08, RAIL_H + 0.16), (0.085, RAIL_H + 0.2), (0.0, RAIL_H + 0.26)], n=8, sharp=(1,))
    pole(b, S.WOOD, (xa, RAIL_H - 0.05, RAIL_Z), (xb, RAIL_H - 0.05, RAIL_Z), 0.055, n=6)
    with b.details():
        # Argolas de ferro na barra e a corda de palha amarrada, com a ponta caída
        for xr in ((xa + xb) / 2 - 0.5, (xa + xb) / 2 + 0.3, xb - 0.6):
            loop(b, S.DARK, (xr, RAIL_H - 0.16, RAIL_Z + 0.06), ((1, 0, 0), (0, 1, 0)), 0.05, 0.06, 0.01, n=8, sides=4)
        xr = (xa + xb) / 2 + 0.3
        loop(b, S.THATCH, (xr, RAIL_H - 0.05, RAIL_Z), ((0, 1, 0), (0, 0, 1)), 0.075, 0.075, 0.025, n=8, sides=5)
        AD.rope(b, S.THATCH, [(xr, RAIL_H - 0.12, RAIL_Z + 0.07), (xr + 0.02, RAIL_H - 0.35, RAIL_Z + 0.09),
                              (xr - 0.01, RAIL_H - 0.6, RAIL_Z + 0.085)], [0.022, 0.02, 0.018], n=5, caps=True)
    b.col_box((xa, 0, RAIL_Z - 0.07), (xb, RAIL_H, RAIL_Z + 0.07))

    # Cocho d'água: bloco de pedra lavrada escavado, com a água escura lá dentro
    x0, z0, x1, z1 = TROUGH
    w, h, wy = 0.09, TROUGH_H, TROUGH_H - 0.1
    b.box(S.GRANITE, (x0, 0, z0), (x1, h, z1), faces='xXzZ')
    outer = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    inner = [(x0 + w, z0 + w), (x1 - w, z0 + w), (x1 - w, z1 - w), (x0 + w, z1 - w)]
    for i in range(4):
        j = (i + 1) % 4
        b.quad(S.GRANITE, [(outer[i][0], h, outer[i][1]), (outer[j][0], h, outer[j][1]), (inner[j][0], h, inner[j][1]), (inner[i][0], h, inner[i][1])],
               out=(0, 1, 0))
        mid = ((x0 + x1) / 2 - (inner[i][0] + inner[j][0]) / 2, 0, (z0 + z1) / 2 - (inner[i][1] + inner[j][1]) / 2)
        b.quad(S.GRANITE, [(inner[i][0], wy, inner[i][1]), (inner[j][0], wy, inner[j][1]), (inner[j][0], h, inner[j][1]), (inner[i][0], h, inner[i][1])],
               out=mid)
    # Água: um ponto só da madeira escura, para ficar lisa e sem veio (como no poço)
    b.quad(S.DARK, [(px, wy, pz) for px, pz in inner], [(0.31 + px * 0.02, 0.47 + pz * 0.02) for px, pz in inner], (0, 1, 0))
    b.col_box((x0, 0, z0), (x1, h, z1))
    with b.details():
        # Concha de bambu atravessada na borda do cocho
        hx = x1 - 0.35
        pole(b, S.BAMBOO, (hx - 0.05, h + 0.02, z0 + 0.03), (hx + 0.08, h + 0.03, z1 - 0.2), 0.013, n=4)
        AD.lathe(b, S.BAMBOO, hx + 0.08, z1 - 0.13, [(0.045, h - 0.02), (0.05, h + 0.06)], n=6, caps='y')
    # Balde com água ao lado do cocho
    bucket(b, x1 + 0.3, z1 - 0.12, 0.15, 0.17, 0.3, water=0.06)


def front_charms(b):
    """
    Tabuinha da sorte pregada na frente do pilar entre a baia 3 e o depósito, à vista de quem
    chega: a ferradura de pontas para cima e o amuleto de papel embaixo. Encostada no pilar
    (3 cm para fora), abaixo da mão-francesa.
    """
    zf = Z1 + S.POST / 2 + 0.005
    x, y0, y1 = K, 1.46, 1.84
    with b.details():
        # tabuinha com o telhadinho de duas águas, como as de santuário
        b.box(S.WOOD, (x - 0.1, y0, zf), (x + 0.1, y1, zf + 0.02), along='y', faces='xXyYZ')
        for sx in (-1, 1):
            b.quad(S.DARK, [(x, y1 + 0.07, zf), (x, y1 + 0.07, zf + 0.05), (x + sx * 0.13, y1 - 0.01, zf + 0.05),
                            (x + sx * 0.13, y1 - 0.01, zf)], out=(sx, 1, 0))
        # ferradura de ferro, pontas para cima
        ro, ri = 0.07, 0.045
        arc = [math.radians(a) for a in range(-35, 216, 25)]
        prof = [(ro * math.cos(a), -ro * math.sin(a)) for a in arc] + [(ri * math.cos(a), -ri * math.sin(a)) for a in reversed(arc)]
        AD.extrude(b, S.DARK, prof, (x, y1 - 0.1, zf + 0.03), (1, 0, 0), (0, 1, 0), 0.018)
        # amuleto de papel com o carimbo (traços inventados) embaixo da ferradura
        yp0, yp1 = y0 + 0.03, y1 - 0.2
        b.quad(S.PAPER, [(x - 0.055, yp0, zf + 0.022), (x + 0.055, yp0, zf + 0.022), (x + 0.055, yp1, zf + 0.022), (x - 0.055, yp1, zf + 0.022)],
               [(0.02, 0.02), (0.08, 0.02), (0.08, 0.12), (0.02, 0.12)], (0, 0, 1))
        for k, (dx, h) in enumerate(((-0.02, 0.07), (0.0, 0.09), (0.02, 0.05))):
            ya = yp1 - 0.025 - h
            b.quad(S.LACQUER, [(x + dx - 0.006, ya, zf + 0.024), (x + dx + 0.006, ya, zf + 0.024), (x + dx + 0.006, yp1 - 0.025, zf + 0.024),
                               (x + dx - 0.006, yp1 - 0.025, zf + 0.024)], out=(0, 0, 1))


def build():
    b = Building('stable')
    # Chão de terra batida, um pouco para fora da frente (3 cm: sem colisão)
    b.box(S.EARTH, (-X1, 0, -Z1), (X1, 0.03, Z1 + 0.5), faces='YZ')
    # Corpo aberto: a estrutura não fecha a colisão; paredes, meias-paredes e móveis têm a sua
    b.frame((-X1, -Z1, X1, Z1), 0, PLATE, NX, NZ, sill=False, col=False, post_shape='chamfer')
    for i in range(NX + 1):   # os pilares da frente pousam em pedras
        AD.stone_base(b, -X1 + i * K, Z1, 0.0, 0.13, 0.14, 0.11, n=7)
    walls(b)
    roof, roof_y = roof_and_ceiling(b)
    stalls(b)
    store(b)
    yard(b)
    front_charms(b)

    # Conferência das medidas de jogo
    lip = roof['lip_y']
    under_eave = lip - FASCIA                                   # sob a aba do beiral da frente
    drop = SLAB / math.cos(math.atan2(roof_y(CZ) - lip, roof['half'][1] - LIP))
    under_mid = roof_y(CZ) - drop                               # sob a laje, na cumeeira
    assert S.EAVE_GRAB[0] <= lip <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {lip:.2f}'
    assert under_eave >= S.OPENING_MIN[1], f'altura livre sob o beiral: {under_eave:.2f} m'
    assert TIE_Y0 >= S.OPENING_MIN[1], f'altura livre sob os tirantes: {TIE_Y0:.2f} m'
    assert K - S.POST >= S.OPENING_MIN[0]
    print(f'STABLE passagem: vao_do_deposito={K - S.POST:.2f} altura_livre_beiral={under_eave:.2f} '
          f'altura_livre_tirante={TIE_Y0:.2f} altura_livre_cumeeira={under_mid:.2f} m')
    return b


CLOSE = [
    ('stalls', dict(az=20, el=10, center=(-1.8, 1.0, 1.6), size=3.4)),
    ('store', dict(az=-12, el=12, center=(2.8, 0.8, -0.6), size=2.6)),
    ('pegs', dict(az=-40, el=5, center=(3.3, 1.45, 0.75), size=1.7)),
    ('charm', dict(az=-15, el=5, center=(1.82, 1.75, 1.9), size=1.0)),
    ('eave', dict(az=30, el=-8, center=(2.6, 2.5, 2.2), size=2.8)),
    ('roof', dict(az=15, el=35, center=(0.0, 3.4, 0.4), size=4.0)),
    ('corner', dict(az=80, el=5, center=(3.64, 1.9, 1.7), size=2.2)),
    ('yard', dict(az=35, el=15, center=(-0.6, 0.7, 3.5), size=3.4)),
]
finish(build(), budget=8000, closeups=CLOSE)
