"""
Casa de comerciante com loja (machiya): a loja da rua do pouso. Casa de cidade de 4 x 4 vãos sobre
base de pedra baixa, de madeira escura e reboco. No térreo, três vãos de loja abertos para a rua,
com um estrado de exposição (tábuas a 0,4 m, com caixas, fardos de arroz e potes) e o interior
fechado por tábuas e shoji atrás dele; o quarto vão é a entrada, com porta de correr de grade de
ripas (kōshi) sobre papel e um noren índigo. Sobre toda a fachada corre um telhadinho de telha
(hisashi) com um noren curto e corrido (mizuhiki) preso na frente da terça do beiral. O andar de
cima é baixo (tsushi-nikai), de reboco branco, com duas janelas "gaiola de inseto" (mushiko-mado:
barras de reboco sobre fundo escuro) e a placa da loja (kanban) pregada na parede entre elas.
Telhado principal de telha de duas águas, com a cumeeira ao longo da rua, e nas duas empenas as
paredes corta-fogo (udatsu), que sobem acima do telhado com capeamento próprio de telha. Laterais
de tábuas escuras com mata-juntas e reboco em cima; nos fundos, porta de serviço, barril de chuva,
uma pilha de caixas e um saco de palha.

Kit 2 (detalhado): telhado principal com as telhas redondas modeladas, discos do beiral, cumeeira
em camadas e caibros (sem as telhas de demônio e as beiradas da empena, que ficariam enterradas no
udatsu); o telhadinho também ganha telhas redondas com discos, caibros, rolo nas pontas e arremate
em camadas na parede; udatsu com rolo de telha no topo e telhinha de demônio nas pontas; pilares
chanfrados sobre pedras (soseki); kōshi modelado na porta e nas janelas dos fundos; lanternas de
papel na entrada; mercadoria com potes torneados e fardos amarrados. A colisão é a mesma de antes.

Por onde a Nagi anda (ela não entra): sobe no estrado pulando e anda nele, debaixo do andar de cima;
do chão, vindo de fora, pendura na aba do telhadinho e sobe; de pé nele, do lado de fora do beiral
de cima, pula, agarra o beiral do telhado principal e anda até a cumeeira; o capeamento do udatsu
tem colisão (uma rampa por água). Na rua, debaixo do telhadinho, nada desce abaixo de 2,2 m; o que
fica mais baixo (noren da porta, kōshi, placa) está encostado na parede.

Rodar:  blender -b -P tools/blender/build-merchant-house.py   (ou: npm run assets:build -- merchant-house)
Gera:   assets-src/merchant-house.blend, frontend/public/assets/models/merchant-house.glb,
        docs/previews/merchant-house.png (e os closes merchant-house-*.png)
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
NX, NZ = 4, 4                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
ZF, ZB = Z1, -Z1                   # parede da frente e parede dos fundos
XS = [-X1 + i * K for i in range(NX + 1)]   # linhas dos pilares da frente
SX = XS[3]                         # a loja vai de -X1 até aqui; daqui até X1 é o vão da entrada
FOOT = 0.2                         # base de pedra
RAIL = 2.45                        # eixo da travessa sobre a loja e a porta
LINTEL = RAIL - S.BEAM / 2         # face de baixo dela (2,38 m): teto do vão da loja
P1 = 2.95                          # topo da estrutura do térreo
P2 = 4.55                          # topo das paredes de cima (~1,5 m acima do telhadinho)

# Loja: estrado de exposição no recuo dos três vãos
STAGE_H = 0.4                      # altura do estrado (ela sobe pulando)
STAGE_OUT = 0.12                   # quanto ele passa da linha dos pilares
ZR = ZF - 0.88                     # painéis que fecham o interior, atrás do estrado (1 m de fundo)

# Telhadinho (hisashi): placa reta de telha sobre toda a fachada
H_OV = 1.5                         # quanto sai da parede
H_TAN = math.tan(math.radians(13))
H_TH = 0.14                        # espessura na borda
H_EAVE = 2.67                      # topo da borda do beiral
H_TOP = H_EAVE + H_OV * H_TAN      # onde a telha encosta na parede (~3,02 m)
H_LIP = H_EAVE + 0.45 * H_TAN      # aba plana de colisão (~2,77 m): é nela que a Nagi pendura e anda
XH = X1 + 0.2                      # meia largura do telhadinho

# Telhado principal: duas águas retas, beiral curto na frente e no fundo (a borda fica 1,05 m para
# dentro da borda do telhadinho: é dali, de fora do beiral, que ela pula para agarrar)
M_OV = 0.45
M_PITCH = math.radians(28)
ROOF = dict(S.ROOF_TILED, overhang=M_OV, verge=0.05, pitch=M_PITCH, sag=0.0, lift=0.0)

# Udatsu: parede corta-fogo de reboco sobre cada empena, com capeamento de telha
U_IN, U_OUT = 0.14, 0.2            # quanto o corpo entra e sai da linha da parede
U_BODY = 0.3                       # altura do reboco acima da telha
U_CAP = 0.07                       # espessura do capeamento
U_CAP_HALF = 0.27                  # meia largura do capeamento (0,54 m)
U_XC = X1 + (U_OUT - U_IN) / 2     # eixo do udatsu

HEAD = 2.2                         # nada solto desce abaixo disso onde a Nagi passa


def drum(b, mat, x, z, r, y0, y1, sides=8, top=None, r_top=None):
    """Prisma de `sides` lados (barril); `r_top`: raio em cima, se diferente; `top`: material da tampa."""
    def ring(rad):
        return [(x + rad * math.cos(2 * math.pi * (i + 0.5) / sides), z + rad * math.sin(2 * math.pi * (i + 0.5) / sides))
                for i in range(sides)]
    lo, hi = ring(r), ring(r_top or r)
    for i in range(sides):
        j = (i + 1) % sides
        w = math.hypot(lo[j][0] - lo[i][0], lo[j][1] - lo[i][1]) / T
        out = ((lo[i][0] + lo[j][0]) / 2 - x, 0, (lo[i][1] + lo[j][1]) / 2 - z)
        b.quad(mat, [(lo[i][0], y0, lo[i][1]), (lo[j][0], y0, lo[j][1]), (hi[j][0], y1, hi[j][1]), (hi[i][0], y1, hi[i][1])],
               [(i * w, y0 / T), ((i + 1) * w, y0 / T), ((i + 1) * w, y1 / T), (i * w, y1 / T)], out)
    if top:
        b.quad(top, [(px, y1, pz) for px, pz in hi], [(px / T, pz / T) for px, pz in hi], (0, 1, 0))


def bale_ring(y, z, r, sides=6):
    return [(y + r * math.cos(2 * math.pi * (i + 0.5) / sides), z + r * math.sin(2 * math.pi * (i + 0.5) / sides))
            for i in range(sides)]


def bale(b, x0, x1, y, z, r=0.2, sides=6):
    """
    Fardo de arroz (tawara) deitado ao longo de x, com o eixo em (y, z): prisma de palha com as tampas
    de palha nas pontas e, no detalhe, três amarras de corda de palha em volta.
    """
    ring = bale_ring(y, z, r, sides)
    for i in range(sides):
        (ya, za), (yb, zb) = ring[i], ring[(i + 1) % sides]
        w = math.hypot(yb - ya, zb - za) / T
        b.quad(S.THATCH, [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)],
               [(i * w, x0 / T), (i * w, x1 / T), ((i + 1) * w, x1 / T), ((i + 1) * w, x0 / T)],
               (0, (ya + yb) / 2 - y, (za + zb) / 2 - z))
    for x, sign in ((x0, -1), (x1, 1)):
        b.quad(S.THATCH, [(x, py, pz) for py, pz in ring], [(pz / T + 0.3, py / T) for py, pz in ring], (sign, 0, 0))
    with b.details():
        band = bale_ring(y, z, r * 1.07, sides)
        for f in (0.12, 0.5, 0.88):
            xa = x0 + (x1 - x0) * f - 0.02
            for i in range(sides):
                (ya, za), (yb, zb) = band[i], band[(i + 1) % sides]
                b.quad(S.THATCH, [(xa, ya, za), (xa + 0.04, ya, za), (xa + 0.04, yb, zb), (xa, yb, zb)],
                       [(0, i * 0.05), (0.02, i * 0.05), (0.02, (i + 1) * 0.05), (0, (i + 1) * 0.05)],
                       (0, (ya + yb) / 2 - y, (za + zb) / 2 - z))


def pot(b, x, z, y, rad, h):
    """Pote de barro torneado (bojo, ombro, boca com lábio) com tampa de madeira."""
    AD.lathe(b, S.EARTH, x, z, [(rad * 0.62, y), (rad * 0.92, y + h * 0.28), (rad, y + h * 0.52),
                                (rad * 0.82, y + h * 0.8), (rad * 0.6, y + h * 0.9), (rad * 0.68, y + h)], n=8, sharp=(4,))
    AD.lathe(b, S.DARK, x, z, [(rad * 0.7, y + h - 0.01), (rad * 0.72, y + h + 0.02), (rad * 0.3, y + h + 0.05),
                               (0.0, y + h + 0.06)], n=8, sharp=(1,))


def band(b, mat, xa, xb, zs, lo, hi, sign, faces='oitbe', inner_lo=None):
    """
    Faixa que acompanha um perfil no plano (z, y) (as duas águas do telhado), de x = xa a xb. `lo` e
    `hi` dão a altura de baixo e de cima em cada z de `zs`. `faces`: o = face de fora (lado `sign`
    de x), i = de dentro (a partir de `inner_lo`, se dado), t = topo, b = fundo, e = pontas.
    """
    xa, xb = sorted((xa, xb))
    xo, xi = (xb, xa) if sign > 0 else (xa, xb)
    ilo = inner_lo or lo
    for z0, z1 in zip(zs, zs[1:]):
        if 'o' in faces:
            b.quad(mat, [(xo, lo(z0), z0), (xo, lo(z1), z1), (xo, hi(z1), z1), (xo, hi(z0), z0)], out=(sign, 0, 0))
        if 'i' in faces:
            b.quad(mat, [(xi, ilo(z0), z0), (xi, ilo(z1), z1), (xi, hi(z1), z1), (xi, hi(z0), z0)], out=(-sign, 0, 0))
        if 't' in faces:
            b.quad(mat, [(xa, hi(z0), z0), (xb, hi(z0), z0), (xb, hi(z1), z1), (xa, hi(z1), z1)], out=(0, 1, 0))
        if 'b' in faces:
            b.quad(mat, [(xa, lo(z0), z0), (xb, lo(z0), z0), (xb, lo(z1), z1), (xa, lo(z1), z1)], out=(0, -1, 0))
    if 'e' in faces:
        for z, out in ((zs[0], zs[0] - zs[1]), (zs[-1], zs[-1] - zs[-2])):
            b.quad(mat, [(xa, lo(z), z), (xb, lo(z), z), (xb, hi(z), z), (xa, hi(z), z)], out=(0, 0, out))


def koshi(b, x0, x1, y0, y1, z, out=1, rails=(), slat=0.03, pitch=0.072, depth=0.04, frame=0.06):
    """
    Grade de ripas verticais (kōshi) modelada na frente de uma parede, de x0 a x1 e y0 a y1, com a
    face de trás em z e a de fora para o lado `out` (+1 frente, -1 fundos): moldura e travessas
    escuras, ripas um pouco recuadas. `rails`: alturas das travessas do meio.
    """
    zf = z + out * depth
    zs = z + out * depth * 0.75
    lo_hi = lambda a, c: (min(a, c), max(a, c))  # noqa: E731
    za, zb = lo_hi(z, zf)
    fz = 'Z' if out > 0 else 'z'
    b.box(S.DARK, (x0, y0, za), (x0 + frame, y1, zb), faces='xX' + fz)
    b.box(S.DARK, (x1 - frame, y0, za), (x1, y1, zb), faces='xX' + fz)
    for ya, yb in [(y0, y0 + frame), (y1 - frame, y1)] + [(r - frame * 0.4, r + frame * 0.4) for r in rails]:
        b.box(S.DARK, (x0 + frame, ya, za), (x1 - frame, yb, zb), along='x', faces='yY' + fz)
    n = max(1, int((x1 - x0 - 2 * frame) / pitch))
    step = (x1 - x0 - 2 * frame) / n
    sa, sb = lo_hi(z, zs)
    for i in range(n - 1):
        x = x0 + frame + step * (i + 1)
        b.box(S.DARK, (x - slat / 2, y0 + frame, sa), (x + slat / 2, y1 - frame, sb), faces='xX' + fz)


def ground_floor(b):
    """Base, estrutura e paredes do térreo; o recuo da loja com o estrado."""
    b.base((-X1 - 0.1, ZB - 0.1, X1 + 0.1, ZF + 0.1), h=FOOT, col=False)
    b.frame((-X1, ZB, X1, ZF), FOOT, P1, NX, NZ, rail=RAIL - FOOT, col=False, post_shape='chamfer')
    sill = FOOT + S.BEAM
    band_top = P1 - S.BEAM * 1.3

    # Pedras sob os pilares que aparecem (os da loja ficam dentro do estrado)
    zs = [ZB + i * K for i in range(NZ + 1)]
    ring = [(x, ZB) for x in XS] + [(X1, ZF)] + [(x, z) for x in (-X1, X1) for z in zs[1:-1]]
    with b.details():
        for x, z in ring:
            AD.stone_base(b, x, z, FOOT - 0.02, FOOT + 0.08, S.POST * 0.95, S.POST * 0.72, n=6)

    # Frente: faixa de reboco sobre a travessa e, no vão da entrada, a porta de correr: papel atrás
    # e a grade de ripas (kōshi) modelada na frente, em duas folhas
    b.wall((-X1, ZF), (X1, ZF), RAIL, band_top, S.PLASTER)
    b.wall((SX, ZF), (X1, ZF), sill, LINTEL, 'shoji', panels=2)
    b.box(S.GRANITE, (SX + 0.2, 0, ZF + 0.1), (X1 - 0.2, 0.1, ZF + 0.62), faces='xXZY')
    s = S.POST / 2
    with b.details():
        mid = (SX + X1) / 2
        for xa, xb in ((SX + s, mid + 0.02), (mid - 0.02, X1 - s)):
            koshi(b, xa, xb, sill, LINTEL - 0.01, ZF, rails=(1.05,))

    # Recuo da loja: fundo de tábuas (1º vão) e shoji (2º e 3º), paredes dos lados e teto
    b.wall((XS[0], ZR), (XS[1], ZR), STAGE_H, LINTEL, S.WOOD)
    b.wall((XS[1], ZR), (SX, ZR), STAGE_H, LINTEL, 'shoji', panels=4)
    b.box(S.DARK, (XS[1] - 0.05, STAGE_H, ZR), (XS[1] + 0.05, LINTEL, ZR + 0.05), faces='xXZ')
    b.quad(S.PLASTER, [(-X1 + s, STAGE_H, ZR), (-X1 + s, STAGE_H, ZF - s), (-X1 + s, LINTEL, ZF - s), (-X1 + s, LINTEL, ZR)],
           out=(1, 0, 0))
    b.quad(S.PLASTER, [(SX - s, STAGE_H, ZR), (SX - s, STAGE_H, ZF - s), (SX - s, LINTEL, ZF - s), (SX - s, LINTEL, ZR)],
           out=(-1, 0, 0))
    b.quad(S.DARK, [(-X1, LINTEL, ZR), (SX, LINTEL, ZR), (SX, LINTEL, ZF - S.BEAM / 2), (-X1, LINTEL, ZF - S.BEAM / 2)],
           out=(0, -1, 0))
    # Prateleira no fundo de tábuas, com mãos-francesas e dois embrulhos
    b.box(S.DARK, (XS[0] + 0.2, 1.55, ZR), (XS[1] - 0.2, 1.6, ZR + 0.26), along='x', faces='xXyYZ')
    b.box(S.CLOTH, (XS[0] + 0.4, 1.6, ZR + 0.03), (XS[0] + 0.8, 1.78, ZR + 0.23), faces='xXYZ')
    b.box(S.WOOD, (XS[0] + 1.0, 1.6, ZR + 0.03), (XS[0] + 1.4, 1.84, ZR + 0.23), faces='xXYZ')
    with b.details():
        for x in (XS[0] + 0.3, XS[1] - 0.3):
            b.beam(S.DARK, (x, 1.3, ZR + 0.01), (x, 1.53, ZR + 0.22), 0.04, 0.04, ends=False)
        b.box(S.DARK, (XS[0] + 0.42, 1.78, ZR + 0.08), (XS[0] + 0.78, 1.8, ZR + 0.18), faces='xXYZ')   # amarração do pano

    # Estrado: tábuas, saia e a régua escura da borda
    zo = ZF + STAGE_OUT
    b.box(S.WOOD, (-X1, 0, ZR), (SX, STAGE_H, zo), along='z', faces='xXZY')
    b.box(S.DARK, (-X1, STAGE_H - 0.12, zo), (SX, STAGE_H + 0.005, zo + 0.05), along='x', faces='xXyYZ')
    with b.details():   # pés do estrado aparecendo na saia
        for x in XS[:3] + [SX - 0.06]:
            b.box(S.DARK, (x - 0.05, 0, zo), (x + 0.05, STAGE_H - 0.12, zo + 0.03), faces='xXZ')

    # Laterais e fundos: tábuas escuras com mata-juntas até a travessa, reboco em cima
    for a, c in (((-X1, ZB), (-X1, ZF)), ((X1, ZB), (X1, ZF)), ((-X1, ZB), (X1, ZB))):
        b.wall(a, c, FOOT, RAIL, S.DARK)
        b.wall(a, c, RAIL, band_top, S.PLASTER)
    d = 0.03
    for i in range(NZ):
        for f in (1 / 3, 2 / 3):
            z = ZB + (i + f) * K
            b.box(S.DARK, (-X1 - d, sill, z - 0.03), (-X1, LINTEL, z + 0.03), faces='xzZ')
            b.box(S.DARK, (X1, sill, z - 0.03), (X1 + d, LINTEL, z + 0.03), faces='XzZ')
    for i in (0, 2, 3):                          # nos fundos, menos no vão da porta de serviço
        for f in (1 / 3, 2 / 3):
            x = -X1 + (i + f) * K
            b.box(S.DARK, (x - 0.03, sill, ZB - d), (x + 0.03, LINTEL, ZB), faces='xXz')

    # Colisão do corpo: fundo, vão da entrada, o andar de cima sobre a loja, a parede da ponta do
    # recuo e os dois pilares soltos da frente (prismas de três lados); o estrado é um bloco
    b.col_box((-X1, 0, ZB), (X1, P2, ZR))
    b.col_box((SX - s, 0, ZR), (X1, P2, ZF))
    b.col_box((-X1, LINTEL, ZR), (SX - s, P2, ZF))
    b.col_prism([(-X1, ZR), (-X1, ZF + s), (-X1 + s, ZF + s)], 0, LINTEL)
    for x in XS[1:3]:
        b.col_prism([(x - 0.09, ZF - s), (x + 0.09, ZF - s), (x, ZF + s)], 0, LINTEL)
    b.col_box((-X1, 0, ZR), (SX - s, STAGE_H, zo + 0.05))


def goods(b):
    """Mercadoria em cima do estrado, no fundo do 1º vão e de metade do 2º (uma caixa de colisão)."""
    y, z0 = STAGE_H, ZR + 0.04
    x = XS[0] + 0.22
    b.box(S.WOOD, (x, y, z0), (x + 0.72, y + 0.44, z0 + 0.52), along='x', faces='xXZY')
    b.box(S.DARK, (x + 0.1, y + 0.44, z0 + 0.04), (x + 0.6, y + 0.74, z0 + 0.44), along='x', faces='xXzZY')
    with b.details():   # cintas da caixa e a tampa do caixote de cima
        for xa in (x + 0.08, x + 0.6):
            b.box(S.DARK, (xa, y, z0 + 0.52), (xa + 0.04, y + 0.44, z0 + 0.535), faces='xXZ')
        b.box(S.DARK, (x - 0.01, y + 0.4, z0 - 0.01), (x + 0.73, y + 0.45, z0 + 0.535), along='x', faces='xXZY')
        b.box(S.WOOD, (x + 0.08, y + 0.74, z0 + 0.02), (x + 0.62, y + 0.78, z0 + 0.46), along='x', faces='xXzZY')
    x += 0.84                                   # fardos de arroz: dois embaixo, um em cima
    r = 0.19
    bale(b, x, x + 0.72, y + r * 0.87, z0 + r, r)
    bale(b, x, x + 0.72, y + r * 0.87, z0 + 3 * r, r)
    bale(b, x + 0.03, x + 0.69, y + r * 0.87 * 3 - 0.03, z0 + 2 * r, r)
    x += 0.84 + 0.24                            # potes de barro com tampa de madeira
    for dx, dz, rad, h in ((0.0, 0.24, 0.2, 0.5), (0.46, 0.2, 0.17, 0.4), (0.25, 0.52, 0.13, 0.3)):
        pot(b, x + dx, z0 + dz, y, rad, h)
    b.col_box((XS[0], y, ZR), (x + 0.68, y + 0.8, z0 + 0.6))
    # Tabuleiros baixos no 3º vão (sem colisão), com o que está à venda
    for xa in (XS[2] + 0.35, XS[2] + 1.0):
        b.box(S.DARK, (xa, y, z0 + 0.06), (xa + 0.5, y + 0.07, z0 + 0.4), along='x', faces='xXzZ')
        b.box(S.THATCH if xa < XS[2] + 0.5 else S.EARTH, (xa + 0.03, y + 0.05, z0 + 0.09), (xa + 0.47, y + 0.055, z0 + 0.37),
              faces='Y')
    with b.details():
        for i in range(3):                      # tigelas no tabuleiro de barro
            cx = XS[2] + 1.12 + i * 0.13
            AD.lathe(b, S.EARTH, cx, z0 + 0.23, [(0.03, y + 0.055), (0.055, y + 0.08), (0.06, y + 0.1)], n=6)
        for i in range(2):                      # rolos de pano no de palha
            b.box(S.CLOTH, (XS[2] + 0.42, y + 0.055, z0 + 0.12 + i * 0.13), (XS[2] + 0.78, y + 0.13, z0 + 0.22 + i * 0.13),
                  along='x', faces='xXzZY')


def soffit(z):
    """Face de baixo do telhadinho em z."""
    return H_EAVE - H_TH + (ZF + H_OV - z) * H_TAN


def tile_top(z):
    """Face de cima do telhadinho em z."""
    return H_EAVE + (ZF + H_OV - z) * H_TAN


def hisashi(b):
    """
    Telhadinho corrido sobre a fachada (não existe no kit: é uma água só): placa reta de telha, forro
    escuro, tábua do beiral, arremate em camadas na parede, terça sob o beiral e um braço saindo de
    cada pilar. No detalhe: telhas redondas com os discos do beiral (nas mesmas fiadas que a
    textura pinta), rolo nas duas pontas, caibros e as ponteiras de bronze da terça.
    Colisão: uma aba plana só, como a do beiral de roof().
    """
    zo = ZF + H_OV
    v1 = math.hypot(H_OV, H_TOP - H_EAVE) / T
    plan = [(-XH, zo), (XH, zo), (XH, ZF), (-XH, ZF)]
    ys = (H_EAVE, H_EAVE, H_TOP, H_TOP)
    uvs = [(-XH / T, 0), (XH / T, 0), (XH / T, v1), (-XH / T, v1)]
    b.quad(S.TILE, [(x, y, z) for (x, z), y in zip(plan, ys)], uvs, (0, 1, 0.3))
    b.quad(S.DARK, [(x, y - H_TH, z) for (x, z), y in zip(plan, ys)], uvs, (0, -1, 0))
    b.quad(S.DARK, [(-XH, H_EAVE, zo), (XH, H_EAVE, zo), (XH, H_EAVE - H_TH, zo), (-XH, H_EAVE - H_TH, zo)],
           [(-XH / T, H_TH / T), (XH / T, H_TH / T), (XH / T, 0), (-XH / T, 0)], (0, 0, 1))
    for sign in (1, -1):
        x = sign * XH
        b.quad(S.DARK, [(x, H_EAVE, zo), (x, H_TOP, ZF), (x, H_TOP - H_TH, ZF), (x, H_EAVE - H_TH, zo)], out=(sign, 0, 0))
    # Arremate na parede: duas camadas de telha lisa e o rolo em cima
    b.box(S.TILE, (-XH, H_TOP - 0.06, ZF), (XH, H_TOP + 0.05, ZF + 0.2), along='x', faces='xXZY')
    b.box(S.TILE, (-XH + 0.03, H_TOP + 0.05, ZF), (XH - 0.03, H_TOP + 0.1, ZF + 0.15), along='x', faces='xXZY')
    AD.rope(b, S.TILE, [(-XH + 0.03, H_TOP + 0.1, ZF + 0.075), (XH - 0.03, H_TOP + 0.1, ZF + 0.075)], 0.055, n=6,
            caps=True)

    zp = zo - 0.3                               # terça do beiral
    b.box(S.DARK, (-XH + 0.12, soffit(zp) - 0.12, zp - 0.05), (XH - 0.12, soffit(zp) - 0.005, zp + 0.05), along='x',
          faces='xXyzZ')
    for x in XS:
        b.beam(S.DARK, (x, soffit(ZF + 0.08) - 0.065, ZF + 0.08), (x, soffit(zp) - 0.065, zp - 0.05), 0.09, 0.11,
               ends=False)

    with b.details():
        # Telhas redondas da placa, do beiral até o arremate
        along = Vector((0, H_TOP - H_EAVE, -H_OV)).normalized()
        across = Vector((1, 0, 0))
        nrm = across.cross(along).normalized()
        r, pitch = S.TILE_R, S.TILE_PITCH
        n_side = int((XH - r * 1.2) / pitch + 0.5)
        for k in range(-n_side, n_side):
            x = pitch * (k + 0.5)
            stations = [(Vector((x, tile_top(z), z)), along, across, nrm) for z in (zo, ZF + 0.14)]
            AD.half_roll(b, S.TILE, stations, r, end_disc=r * 1.25)
        # Rolo de telha nas duas pontas
        for sign in (1, -1):
            x = sign * (XH - 0.07)
            AD.rope(b, S.TILE, [(x, H_EAVE + 0.04, zo + 0.02), (x, H_TOP + 0.04, ZF + 0.18)], 0.075, n=5, caps=True)
        # Caibros debaixo do forro
        w, h = 0.07, 0.08
        n = 18
        for i in range(n):
            x = -XH + 0.14 + i * (2 * XH - 0.28) / (n - 1)
            za, zc = ZF + 0.02, zo - 0.03
            ya, yc = soffit(za), soffit(zc)
            pa = [(x - w / 2, ya - h, za), (x + w / 2, ya - h, za), (x + w / 2, yc - h, zc), (x - w / 2, yc - h, zc)]
            b.quad(S.DARK, pa, out=(0, -1, 0))
            for sx in (-1, 1):
                xs = x + sx * w / 2
                b.quad(S.DARK, [(xs, ya, za), (xs, ya - h, za), (xs, yc - h, zc), (xs, yc, zc)], out=(sx, 0, 0))
            b.quad(S.DARK, [(x - w / 2, yc, zc), (x + w / 2, yc, zc), (x + w / 2, yc - h, zc), (x - w / 2, yc - h, zc)],
                   out=(0, 0, 1))
        # Ponteiras de bronze na terça
        for sign in (1, -1):
            xa, xb = sorted((sign * (XH - 0.12), sign * (XH - 0.22)))
            b.box(S.BRONZE, (xa - 0.005, soffit(zp) - 0.13, zp - 0.06), (xb + 0.005, soffit(zp) - 0.005, zp + 0.06),
                  along='x', faces='xXyzZ')

    b.col_box((-XH, H_LIP - FASCIA, ZF), (XH, H_LIP, zo))
    b.roofs.append(dict(plate_y=P1, eave_y=H_EAVE, lip_y=H_LIP, ridge_y=H_TOP))
    return zp


def mizuhiki(b, zp):
    """
    Noren curto e corrido (mizuhiki) preso na frente da terça do telhadinho, só sobre os três vãos
    da loja (a entrada tem o seu noren e as lanternas): seis panos índigo, vistos dos dois lados, com
    o brasão claro pano sim, pano não. Termina acima de 2,2 m. Sem colisão.
    """
    z = zp + 0.065
    top = soffit(z) - 0.01
    low = HEAD + 0.04
    x0, x1 = -X1 + 0.1, SX - 0.06
    n, gap = 6, 0.04
    w = (x1 - x0 - (n - 1) * gap) / n
    for i in range(n):
        xa = x0 + i * (w + gap)
        pts = [(xa, low, z), (xa + w, low, z), (xa + w, top, z), (xa, top, z)]
        b.quad(S.CLOTH, pts, out=(0, 0, 1))
        b.quad(S.CLOTH, [(x, y, zz - 0.008) for x, y, zz in pts], out=(0, 0, -1))
        if i % 2 == 1:
            cx, cy, r = xa + w / 2, (top + low) / 2 - 0.01, 0.1
            b.quad(S.PLASTER, [(cx, cy - r, z + 0.008), (cx + r, cy, z + 0.008), (cx, cy + r, z + 0.008),
                               (cx - r, cy, z + 0.008)], out=(0, 0, 1))
    with b.details():   # vara de bambu por cima dos panos
        AD.rope(b, S.BAMBOO, [(x0 - 0.05, top - 0.02, z + 0.02), (x1 + 0.05, top - 0.02, z + 0.02)], 0.018, n=5,
                caps=True)


def door_noren(b):
    """
    Noren da porta: três panos índigo encostados no kōshi, numa vara de bambu sob a travessa, com o
    brasão da casa (círculo claro e losango) no pano do meio. Rente à parede (8 cm). Sem colisão.
    """
    z = ZF + 0.075
    top, low = LINTEL - 0.02, 1.62
    xa0, xb0 = SX + 0.18, X1 - 0.18
    n, gap = 3, 0.02
    w = (xb0 - xa0 - (n - 1) * gap) / n
    for i in range(n):
        xa = xa0 + i * (w + gap)
        b.quad(S.CLOTH, [(xa, low, z), (xa + w, low, z), (xa + w, top, z), (xa, top, z)], out=(0, 0, 1))
    cx, cy, r = (xa0 + xb0) / 2, top - 0.3, 0.17
    rim = [(cx + r * math.sin(2 * math.pi * k / 10), cy + r * math.cos(2 * math.pi * k / 10), z + 0.004) for k in range(10)]
    AD._emit(b.mb(S.PLASTER), rim, [(p[0] / T, p[1] / T) for p in rim], (0, 0, 1))
    q = r * 0.6
    b.quad(S.CLOTH, [(cx, cy - q, z + 0.008), (cx + q, cy, z + 0.008), (cx, cy + q, z + 0.008), (cx - q, cy, z + 0.008)],
           out=(0, 0, 1))
    with b.details():
        AD.rope(b, S.BAMBOO, [(SX + 0.1, top + 0.005, z + 0.01), (X1 - 0.1, top + 0.005, z + 0.01)], 0.018, n=5, caps=True)
        for x in (SX + 0.14, X1 - 0.14):        # ganchos na travessa
            b.box(S.DARK, (x - 0.015, top - 0.01, ZF), (x + 0.015, top + 0.04, z + 0.03), faces='xXyZ')


def entrance_lanterns(b):
    """
    Duas lanternas de papel penduradas no beiral do telhadinho, na frente do vão da entrada, logo
    atrás da tábua do beiral (aparecem da rua por baixo dela); o fundo fica acima de 2,2 m. Sem colisão.
    """
    zl = ZF + H_OV - 0.16
    top = soffit(zl) - 0.005
    r, h, cord = 0.14, 0.2, 0.02
    assert top - cord - 0.06 - h - 0.05 >= HEAD, 'lanterna da entrada baixa demais'
    with b.details():
        for x in (SX + 0.35, X1 - 0.35):
            AD.paper_lantern(b, x, top, zl, r=r, h=h, cord=cord, n=8)


def kanban(b):
    """
    Placa da loja (kanban) pregada na parede de cima, entre as duas mushiko-mado: moldura escura,
    tábua clara, o sinal da casa em relevo (montanha sobre um traço), cantoneiras de bronze e um
    chapéu de tábua em cima. Sai 11 cm da parede (a Nagi anda no telhadinho logo abaixo).
    """
    x0, x1, y0, y1 = -0.66, 0.66, H_TOP + 0.44, H_TOP + 1.02
    fr = 0.07
    z = ZF
    b.box(S.DARK, (x0, y0, z), (x1, y1, z + 0.07), along='x', faces='xXyYZ')
    b.box(S.WOOD, (x0 + fr, y0 + fr, z + 0.07), (x1 - fr, y1 - fr, z + 0.075), along='x', faces='Z')
    b.box(S.DARK, (x0 - 0.08, y1, z), (x1 + 0.08, y1 + 0.05, z + 0.11), along='x', faces='xXyYZ')
    with b.details():
        for sx in (x0, x1 - 0.1):
            for sy in (y0, y1 - 0.1):
                b.box(S.BRONZE, (sx - 0.005, sy - 0.005, z + 0.07), (sx + 0.105, sy + 0.105, z + 0.078), faces='xXyYZ')
        cy = (y0 + y1) / 2
        mark = [(-0.34, -0.03), (0.0, 0.18), (0.34, -0.03), (0.22, -0.03), (0.0, 0.07), (-0.22, -0.03)]
        AD.extrude(b, S.DARK, mark, (0, cy, z + 0.085), (1, 0, 0), (0, 1, 0), 0.02)
        b.box(S.DARK, (-0.26, cy - 0.12, z + 0.075), (0.26, cy - 0.07, z + 0.095), along='x', faces='xXyYZ')


def mushiko(b, xc, y0, y1, half, bars=9):
    """Janela 'gaiola de inseto': fundo escuro recuado, moldura e barras verticais de reboco."""
    z = ZF
    fr, out, bar_out = 0.1, 0.07, 0.05
    b.quad(S.DARK, [(xc - half, y0, z + 0.012), (xc + half, y0, z + 0.012), (xc + half, y1, z + 0.012),
                    (xc - half, y1, z + 0.012)], out=(0, 0, 1))
    b.box(S.PLASTER, (xc - half - fr, y1, z), (xc + half + fr, y1 + fr, z + out), faces='xXyYZ')
    b.box(S.PLASTER, (xc - half - fr, y0 - fr, z), (xc + half + fr, y0, z + out), faces='xXyYZ')
    for sign in (-1, 1):
        xa, xb = sorted((xc + sign * half, xc + sign * (half + fr)))
        b.box(S.PLASTER, (xa, y0, z), (xb, y1, z + out), faces='xXZ')
    pitch = 2 * half / bars
    for i in range(bars):
        x = xc - half + (i + 0.5) * pitch
        b.box(S.PLASTER, (x - pitch * 0.29, y0, z), (x + pitch * 0.29, y1, z + bar_out), faces='xXZ')
    with b.details():   # peitoril de tábua escura sob a moldura
        b.box(S.DARK, (xc - half - fr - 0.04, y0 - fr - 0.04, z), (xc + half + fr + 0.04, y0 - fr, z + 0.1), along='x',
              faces='xXyYZ')


def upper_floor(b):
    """Andar de cima baixo: bloco de reboco com cantos e viga de topo escuros e as duas mushiko-mado."""
    b.frame((-X1, ZB, X1, ZF), P1, P2, 1, 1, sill=False, col=False, post_shape='chamfer')
    top = P2 - S.BEAM * 1.3
    for a, c in (((-X1, ZF), (X1, ZF)), ((-X1, ZB), (X1, ZB)), ((-X1, ZB), (-X1, ZF)), ((X1, ZB), (X1, ZF))):
        b.wall(a, c, P1, top, S.PLASTER)
    for xc in (-2.0, 2.0):
        mushiko(b, xc, H_TOP + 0.5, H_TOP + 1.12, 0.95)
    for x in (-1.9, 1.9):                       # janelinhas de treliça nos fundos, com o kōshi modelado
        b.panel((x - 0.5, ZB), (x + 0.5, ZB), P1 + 0.45, P1 + 1.1, 'lattice')
        with b.details():
            koshi(b, x - 0.55, x + 0.55, P1 + 0.4, P1 + 1.15, ZB, out=-1, pitch=0.1)


def udatsu(b, roof):
    """
    Paredes corta-fogo: o reboco de cada empena sobe acima da telha, da borda de um beiral à do outro,
    com capeamento de telha e um rolo de telha em cima; nas pontas, uma telhinha de demônio olhando
    para a rua e para os fundos. Colisão: uma rampa por água.
    """
    ez = roof['half'][1]
    tan = math.tan(M_PITCH)
    ze = ez + 0.05

    def yr(z):                                  # topo da telha em z
        return roof['eave_y'] + tan * (ez - abs(z))

    zs = [ze, 0.0, -ze]
    cap_top = U_BODY + U_CAP
    for sign in (1, -1):
        xc = sign * U_XC
        band(b, S.PLASTER, sign * (X1 - U_IN), sign * (X1 + U_OUT), zs, lambda z: yr(z) - 0.2, lambda z: yr(z) + U_BODY,
             sign, faces='oibe', inner_lo=lambda z: yr(z) - 0.04)
        band(b, S.KAWARA, xc - U_CAP_HALF, xc + U_CAP_HALF, zs, lambda z: yr(z) + U_BODY, lambda z: yr(z) + cap_top,
             sign, faces='oitbe')
        AD.rope(b, S.TILE, [(xc, yr(z) + cap_top + 0.01, z) for z in zs], 0.065, n=6, caps=True)
        with b.details():
            for zsign in (1, -1):
                AD.onigawara(b, S.TILE, (xc, yr(ze) + U_BODY - 0.01, zsign * (ze + 0.04)), (0, 0, zsign),
                             width=0.42, height=0.24, depth=0.06)
        for zsign, direction in ((1, '+z'), (-1, '-z')):
            b.col_ramp((xc, yr(0) + cap_top, 0.0), direction, 2 * U_CAP_HALF, ze, bottom_y=yr(ze) + cap_top)
        # respiro de treliça no alto da empena
        b.panel((sign * X1, -0.4), (sign * X1, 0.4), P2 + 0.75, P2 + 1.3, 'lattice')
    return yr(0) + cap_top


def backyard(b):
    """Fundos: porta de serviço com soleira, janela, barril de chuva, uma pilha de caixas e um saco."""
    sill = FOOT + S.BEAM
    b.panel((XS[1] + 0.4, ZB), (XS[2] - 0.4, ZB), sill, 2.12, 'door')
    b.box(S.DARK, (XS[1] + 0.3, 2.12, ZB - 0.06), (XS[2] - 0.3, 2.24, ZB), along='x', faces='xXyYz')
    b.box(S.GRANITE, (XS[1] + 0.3, 0, ZB - 0.55), (XS[2] - 0.3, 0.12, ZB - 0.1), faces='xXzY')
    b.panel((XS[0] + 0.45, ZB), (XS[1] - 0.45, ZB), 1.25, 2.05, 'lattice')
    with b.details():
        for xa, xb in ((XS[1] + 0.32, XS[1] + 0.4), (XS[2] - 0.4, XS[2] - 0.32)):   # batentes da porta
            b.box(S.DARK, (xa, sill, ZB - 0.05), (xb, 2.12, ZB), faces='xXz')
        koshi(b, XS[0] + 0.4, XS[1] - 0.4, 1.2, 2.1, ZB, out=-1, pitch=0.1)
    # Barril de chuva no canto (visto de trás, à esquerda), com tampa e concha, e as caixas ao lado
    bx, bz, r = XS[4] - 0.5, ZB - 0.45, 0.33
    drum(b, S.WOOD, bx, bz, r * 0.9, 0, 0.92, r_top=r, top=S.DARK)
    b.box(S.DARK, (bx - r - 0.01, 0.6, bz - 0.02), (bx + r + 0.01, 0.66, bz + 0.02), along='x', faces='xXyY')
    b.box(S.WOOD, (bx - 0.1, 0.92, bz - 0.1), (bx + 0.1, 1.06, bz + 0.1), faces='xXzZY')
    with b.details():   # aros do barril
        for ya, rr in ((0.12, r * 0.92), (0.78, r * 0.99)):
            drum(b, S.DARK, bx, bz, rr + 0.012, ya, ya + 0.05)
    x0 = XS[3] + 0.1
    z1 = ZB - 0.12
    b.box(S.WOOD, (x0, 0, z1 - 0.6), (x0 + 0.78, 0.56, z1), along='x', faces='xXzY')
    b.box(S.WOOD, (x0 + 0.08, 0.56, z1 - 0.54), (x0 + 0.66, 1.0, z1 - 0.04), along='z', faces='xXzY')
    b.box(S.DARK, (x0 - 0.62, 0, z1 - 0.5), (x0 - 0.08, 0.46, z1 - 0.02), along='x', faces='xXzY')
    with b.details():   # saco de palha (kamasu) em cima da caixa escura, um pouco tombado
        sx, sz, y = x0 - 0.35, z1 - 0.26, 0.46
        AD.lathe(b, S.THATCH, sx, sz, [(0.13, y), (0.19, y + 0.07), (0.2, y + 0.22), (0.14, y + 0.34), (0.05, y + 0.4),
                                       (0.07, y + 0.44), (0.0, y + 0.45)],
                 n=7, base=(0.12, 0.0), sharp=(4,))
    b.col_box((x0 - 0.62, 0, ZB - 0.8), (XS[4] - 0.15, 0.92, ZB))


def build():
    b = Building('merchant-house')
    ground_floor(b)
    goods(b)
    zp = hisashi(b)
    mizuhiki(b, zp)
    door_noren(b)
    entrance_lanterns(b)
    upper_floor(b)
    kanban(b)
    # Sem telha de demônio nem rolo de beirada: ficariam enterrados no udatsu, que tem o seu capeamento.
    roof = b.roof((-X1, ZB, X1, ZF), P2, ROOF, hip=0.0, axis='x', gable_mat=S.PLASTER, detail=True, gegyo=False,
                  onigawara=False, verges=False)
    b.roofs.insert(0, b.roofs.pop())            # relatório: telhado principal primeiro
    cap = udatsu(b, roof)
    backyard(b)

    # Conferência das medidas de jogo
    step = roof['lip_y'] - H_LIP
    stage_clear = H_LIP - FASCIA - STAGE_H
    assert S.EAVE_GRAB[0] <= H_LIP <= S.EAVE_GRAB[1], f'aba do telhadinho fora do alcance: {H_LIP:.2f}'
    assert S.LEDGE_STEP[0] <= step <= S.LEDGE_STEP[1], f'do telhadinho ao beiral principal: {step:.2f}'
    assert stage_clear >= 1.85, f'folga sob o telhadinho em cima do estrado: {stage_clear:.2f}'
    print(f'MERCHANT_HOUSE rota: aba_telhadinho={H_LIP:.2f} beiral_principal=+{step:.2f} '
          f'faixa_livre_no_telhadinho={H_OV - M_OV:.2f} folga_sobre_estrado={stage_clear:.2f} '
          f'teto_da_loja_sobre_estrado={LINTEL - STAGE_H:.2f} udatsu_topo={cap:.2f} largura_capeamento={2 * U_CAP_HALF:.2f} m')
    return b


CLOSE = [
    ('front', dict(az=20, el=6, center=(0.6, 2.6, 4.2), size=6.0)),
    ('entrance', dict(az=-25, el=4, center=(2.7, 1.6, 4.0), size=3.0)),
    ('shop', dict(az=25, el=2, center=(-1.8, 1.3, 3.4), size=3.6)),
    ('udatsu', dict(az=35, el=10, center=(3.7, 5.2, 4.0), size=3.0)),
    ('back', dict(az=200, el=8, center=(1.5, 1.4, -3.9), size=4.4)),
]
finish(build(), budget=8000, closeups=CLOSE)
