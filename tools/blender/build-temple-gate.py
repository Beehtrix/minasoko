"""
Portão de templo de dois andares (nijūmon): base baixa de pedra lavrada, doze colunas redondas de
laca vermelha, passagem no vão do meio (aberta de frente a fundo, com as duas folhas de tábuas
vermelhas encostadas para dentro), nichos dos guardiões fechados nos vãos laterais (treliça na
frente, reboco nos lados), um telhado de telha em saia a toda a volta, andar de cima recuado com
sacada e guarda-corpo, janelas de treliça, a placa sobre a passagem e um telhado irimoya.

Kit 2 (detalhado): colunas redondas sobre bases de pedra, consolos (tokyō) em degraus no topo de
cada coluna com a faixa de reboco branco atrás e um apoio (kentozuka) no meio de cada vão, pontas
das vigas encapadas de bronze, telhas redondas modeladas com os discos no beiral, caibros de laca,
cumeeira em camadas com as telhas de demônio, espigões arredondados com sinos de vento no telhado
de cima, lanternas de papel nos cantos do beiral de baixo, guarda-corpo com pilaretes de cebola
(giboshi) e travessas chanfradas, molduras nas janelas, folhas da porta com cravos de bronze e a
placa (gaku) com moldura e telhadinho. A colisão e as alturas dos beirais são as mesmas de antes.

Planta de 3 x 2 ken (5,46 x 3,64 m); o vão do meio é mais largo (2,2 m) que os dos nichos (1,63 m).

Jogo: a Nagi atravessa a passagem andando e correndo (1,9 m livres entre as colunas; a viga mais
baixa da passagem fica a 2,6 m do chão). Do chão, vinda de fora, pendura na aba do primeiro telhado
(~2,94 m); de pé nela, do lado de fora do beiral de cima, pula e pendura na aba do segundo telhado
(~2,5 m acima) e anda até a cumeeira. Da aba de baixo ela também sobe andando a água até a sacada
(o guarda-corpo é enfeite, sem colisão, como no pagode).

Rodar:  blender -b -P tools/blender/build-temple-gate.py   (ou: npm run assets:build -- temple-gate)
Gera:   assets-src/temple-gate.blend, frontend/public/assets/models/temple-gate.glb,
        docs/previews/temple-gate.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

K = S.KEN
X1, Z1 = 1.5 * K, K        # meia largura e meia profundidade (eixo das colunas)
CX = 1.1                   # eixo das colunas da passagem (vão do meio de 2,2 m)
COL = 0.15                 # meia espessura da coluna (0,3 m entre faces)
FOOT = 0.2                 # base de pedra lavrada
BASE_OUT = 0.55            # quanto a base passa do eixo das colunas
PLATE1 = 3.25              # onde o primeiro telhado assenta (a aba de colisão sai ~0,3 m abaixo)
BRACKET = 0.25             # faixa de mísulas da versão anterior (só serve para achar Y1)
Y1 = PLATE1 - BRACKET      # topo da colisão dos nichos
TOP1 = 2.8                 # topo das colunas do térreo; daí até PLATE1, reboco com os consolos na frente
HEAD = 0.2                 # viga de cima (kashiranuki): a passagem fica com TOP1 - HEAD - FOOT = 2,4 m livres
DADO = 0.85                # topo do lambri da frente dos nichos
RAIL_H = 0.12              # altura das travessas
UPPER = 2.3                # base da travessa de cima dos nichos
T_RAIL = 0.06              # meia espessura das travessas (saem 6 cm do reboco)

# Primeiro telhado: saia de quatro águas, cortada onde começa a sacada. Aba de colisão de 0,7 m:
# com 0,9 m o primeiro tronco da colisão passava de 40 graus e ela não subia andando até a sacada.
OVER1 = 1.5
ROOF1 = dict(pitch=math.radians(28), sag=0.45, lift=0.45, overhang=OVER1, lip=0.7)

# Andar de cima: recuado 0,42 m; a sacada (0,4 m) acaba em cima da linha das colunas de baixo.
X2, Z2 = X1 - 0.42, Z1 - 0.42
BALCONY = 0.4
# Onde o telhado de cima assenta. A aba dele fica ~2,8 m acima da de baixo (ela agarra até 3,0) e a
# colisão do beiral (0,45 m) deixa 1,87 m livres sobre o piso da sacada: com menos ela não cabe
PLATE2 = 5.85
BAND2 = 0.4                # faixa de reboco dos consolos do andar de cima
SILL = 0.6                 # travessa sob as janelas, acima do piso da sacada
RAIL_TOP = 0.6             # altura do guarda-corpo
# Telhado de cima: irimoya. O beiral fica 0,92 m para dentro do de baixo, para ela pular de pé na
# aba de baixo e agarrar a de cima vinda de fora.
OVER2 = 1.0
HIP2 = 0.55
ROOF2 = dict(pitch=math.radians(27), sag=0.35, lift=0.4, overhang=OVER2, lip=0.75, ridge=(0.4, 0.34))


def rail_x(b, x0, x1, z, y0, y1, faces, t=T_RAIL, mat=S.LACQUER):
    """Travessa ao longo de x, centrada em z. `faces`: 'z', 'Z' (lados que aparecem), 'y', 'Y'."""
    b.box(mat, (x0, y0, z - t), (x1, y1, z + t), along='x', faces=faces)


def rail_z(b, x, z0, z1, y0, y1, faces, t=T_RAIL, mat=S.LACQUER):
    """Travessa ao longo de z, centrada em x."""
    b.box(mat, (x - t, y0, z0), (x + t, y1, z1), along='z', faces=faces)


def perimeter(hx, hz):
    """Os quatro lados de um retângulo centrado, como pares de pontos de planta (para `wall`)."""
    return (((-hx, hz), (hx, hz)), ((hx, -hz), (-hx, -hz)), ((hx, hz), (hx, -hz)), ((-hx, -hz), (-hx, hz)))


def bracket_band(b, hx, hz, y0, y1, posts, steps, scale):
    """
    Faixa de consolos entre o topo das colunas e o forro do beiral: reboco branco atrás, um conjunto
    de consolos (blocos e braços de laca) em cima de cada coluna, saindo para fora (nos cantos, na
    diagonal também), e um apoio curto com bloco (kentozuka) no meio de cada vão.
    `posts`: [(x, z)] das colunas da volta.
    """
    for a, c in perimeter(hx, hz):
        b.wall(a, c, y0 - 0.02, y1 + 0.02, S.PLASTER)
    with b.details():
        for x, z in posts:
            corner = abs(abs(x) - hx) < 1e-6 and abs(abs(z) - hz) < 1e-6
            if corner:
                out = (x, 0, z)
            elif abs(abs(z) - hz) < 1e-6:
                out = (0, 0, z)
            else:
                out = (x, 0, 0)
            AD.bracket_set(b, x, z, y0, out, steps=steps if corner else 1, scale=scale, reach=0.26,
                           corner=corner, arms=True)
        # Apoio no meio de cada vão: pé curto de laca sobre a viga e o bloco em cima, encostados no reboco
        xs = sorted({x for x, _ in posts})
        zs = sorted({z for _, z in posts})
        mids = [((xa + xc) / 2, sz * hz, (0, 0, sz)) for xa, xc in zip(xs, xs[1:]) for sz in (1, -1)]
        mids += [(sx * hx, (za + zc) / 2, (sx, 0, 0)) for za, zc in zip(zs, zs[1:]) for sx in (1, -1)]
        h = 0.17 * scale
        for x, z, out in mids:
            yaw = math.atan2(out[0], out[2])
            AD.block(b, S.LACQUER, (x, y0 + h, z), 0.05, 0.07, h, yaw=yaw, top=False)
            AD.block(b, S.LACQUER, (x, y0 + h + 0.09 * scale, z), 0.09 * scale, 0.09 * scale, 0.09 * scale,
                     taper_h=0.04 * scale, taper=0.7, yaw=yaw)


def ground_posts():
    """Colunas da volta do térreo (as duas do meio da passagem ficam por dentro)."""
    out = [(x, z) for x in (-X1, -CX, CX, X1) for z in (-Z1, Z1)]
    return out + [(sx * X1, 0.0) for sx in (1, -1)]


def window(b, a, c, y0, y1, out, w=0.07, d=0.05):
    """
    Janela de treliça com moldura de laca em volta: o painel do atlas um pouco para fora do reboco e
    quatro réguas de moldura por cima das bordas dele. `out`: normal da parede (x ou z).
    """
    b.panel(a, c, y0, y1, 'lattice', panels=2)
    ox, oz = out[0] * (0.03 + d / 2), out[1] * (0.03 + d / 2)
    pa = (a[0] + ox, a[1] + oz)
    pc = (c[0] + ox, c[1] + oz)
    with b.details():
        for y in (y0, y1):
            b.beam(S.LACQUER, (pa[0], y, pa[1]), (pc[0], y, pc[1]), d, w)
        for p in (pa, pc):
            b.beam(S.LACQUER, (p[0], y0 - w / 2, p[1]), (p[0], y1 + w / 2, p[1]), w if out[0] == 0 else d,
                   d if out[0] == 0 else w)
        mx, mz = (pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2   # montante do meio
        b.beam(S.LACQUER, (mx, y0, mz), (mx, y1, mz), 0.04, 0.04)


def niche(b, sign):
    """Nicho de um guardião: treliça sobre lambri na frente, reboco nos outros três lados."""
    xa, xb = sign * CX, sign * X1
    lo, hi = min(xa, xb), max(xa, xb)
    b.center = (sign * (CX + X1) / 2, 0.0)   # as quatro paredes olham para fora do nicho
    top = TOP1 - HEAD
    # frente: lambri de tábuas, treliça de madeira e uma faixa de reboco em cima
    b.wall((xa, Z1), (xb, Z1), FOOT, DADO, S.DARK)
    b.wall((xa, Z1), (xb, Z1), DADO + RAIL_H, UPPER, 'lattice', panels=2)
    b.wall((xa, Z1), (xb, Z1), UPPER + RAIL_H, top, S.PLASTER)
    rail_x(b, lo + COL, hi - COL, Z1, DADO, DADO + RAIL_H, 'ZY')
    rail_x(b, lo + COL, hi - COL, Z1, UPPER, UPPER + RAIL_H, 'ZyY')
    with b.details():
        # montante entre as duas treliças, rodapé escuro e frisos do lambri
        mx = sign * (CX + X1) / 2
        b.box(S.LACQUER, (mx - 0.05, DADO + RAIL_H, Z1), (mx + 0.05, UPPER, Z1 + 0.06), faces='xXZ')
        rail_x(b, lo + COL, hi - COL, Z1, FOOT, FOOT + 0.1, 'ZY', t=0.04, mat=S.DARK)
        for k in (1, 2, 3):
            x = lo + COL + (hi - lo - 2 * COL) * k / 4
            b.box(S.DARK, (x - 0.025, FOOT + 0.1, Z1), (x + 0.025, DADO, Z1 + 0.03), faces='xXZ')
    # fundos e os dois lados: reboco, com uma travessa na altura do lambri
    b.wall((xa, -Z1), (xb, -Z1), FOOT, top, S.PLASTER)
    rail_x(b, lo + COL, hi - COL, -Z1, DADO, DADO + RAIL_H, 'zyY')
    out, inn = ('X', 'x') if sign > 0 else ('x', 'X')
    b.wall((xb, -Z1), (xb, Z1), FOOT, top, S.PLASTER)
    b.wall((xa, -Z1), (xa, Z1), FOOT, top, S.PLASTER)
    for z0, z1 in ((-Z1 + COL, -COL), (COL, Z1 - COL)):
        rail_z(b, xb, z0, z1, DADO, DADO + RAIL_H, out + 'yY')
    rail_z(b, xa, COL, Z1 - COL, DADO, DADO + RAIL_H, inn + 'yY')   # atrás, a folha da porta cobre
    b.center = (0.0, 0.0)
    # colisão: um bloco por nicho, com as colunas da passagem e a folha aberta dentro
    b.col_box((sign * (CX - COL), 0, -Z1 - COL), (sign * (X1 + COL), Y1, Z1 + COL))


def door_leaf(b, sign):
    """
    Folha de tábuas vermelhas, aberta para dentro e encostada no nicho: três cintas de bronze,
    fileiras de cravos (os pregos de cabeça redonda das portas de templo) e o espelho da argola.
    """
    x_wall = sign * (CX - T_RAIL - 0.01)     # costas da folha, rente às travessas
    x_face = sign * (CX - COL + 0.02)        # face que aparece (2 cm para dentro da face da coluna)
    z0, z1 = -COL - 0.95, -COL               # da coluna do meio para os fundos
    y0, y1 = FOOT + 0.05, TOP1 - HEAD - 0.05
    face = 'x' if sign > 0 else 'X'
    b.box(S.LACQUER, (min(x_wall, x_face), y0, z0), (max(x_wall, x_face), y1, z1), faces=face + 'zZY')
    xf = x_face - sign * 0.015
    bands = (y0 + 0.28, (y0 + y1) / 2, y1 - 0.28)
    for y in bands:      # três cintas de bronze
        b.box(S.BRONZE, (min(xf, x_face), y - 0.06, z0), (max(xf, x_face), y + 0.06, z1), along='z',
              faces=face + 'yY')
    with b.details():
        # cravos: cinco fileiras de quatro entre as cintas (discos de seis lados, saindo da folha)
        rows = [y0 + 0.14, (bands[0] + bands[1]) / 2 - 0.2, (bands[0] + bands[1]) / 2 + 0.2,
                (bands[1] + bands[2]) / 2 - 0.2, (bands[1] + bands[2]) / 2 + 0.2]
        hexa = [(0.032 * math.cos(math.pi * k / 3), 0.032 * math.sin(math.pi * k / 3)) for k in range(6)]
        for y in rows:
            for k in range(4):
                z = z0 + 0.14 + (z1 - z0 - 0.28) * k / 3
                AD.extrude(b, S.BRONZE, hexa, (x_face - sign * 0.012, y, z), (0, 0, 1), (0, 1, 0), 0.024)
        # espelho da argola, na borda de fechar, com a argola pendurada
        xr = x_face - sign * 0.012
        AD.extrude(b, S.BRONZE, [(0.11 * math.cos(math.pi * k / 4), 0.11 * math.sin(math.pi * k / 4)) for k in range(8)],
                   (xr, 1.36, z0 + 0.22), (0, 0, 1), (0, 1, 0), 0.03)
        ring = [(x_face - sign * 0.04, 1.36 - 0.11 - 0.07 * (1 - math.cos(2 * math.pi * k / 10)),
                 z0 + 0.22 + 0.07 * math.sin(2 * math.pi * k / 10)) for k in range(11)]
        AD.rope(b, S.BRONZE, ring, 0.012, n=4)


def balcony_rail(b, hx, hz, y):
    """
    Guarda-corpo de laca da sacada (enfeite, sem colisão): pilaretes de canto com a cebola de bronze
    (giboshi), balaústres chanfrados na linha das colunas de cima e duas travessas chanfradas.
    """
    xs = [-X2 + 2 * X2 * i / 3 for i in (1, 2)]
    with b.details():
        for sx in (-1, 1):
            for sz in (-1, 1):
                AD.column(b, S.LACQUER, sx * hx, sz * hz, y, y + RAIL_TOP + 0.06, 0.05, n=8)
                AD.lathe(b, S.BRONZE, sx * hx, sz * hz,
                         [(0.055, y + RAIL_TOP + 0.06), (0.075, y + RAIL_TOP + 0.12), (0.05, y + RAIL_TOP + 0.19),
                          (0.0, y + RAIL_TOP + 0.28)], n=8, caps='y')
        for sgn in (-1, 1):
            for x in xs:
                AD.column(b, S.LACQUER, x, sgn * hz, y, y + RAIL_TOP, 0.035, n=6, shape='chamfer')
            AD.column(b, S.LACQUER, sgn * hx, 0.0, y, y + RAIL_TOP, 0.035, n=6, shape='chamfer')
        for h, sec in ((0.06, 0.05), (0.3, 0.05), (RAIL_TOP - 0.03, 0.07)):  # travessa de baixo, do meio e corrimão
            ya = y + h
            for sgn in (-1, 1):
                AD.chamfer_beam(b, S.LACQUER, (-hx, ya, sgn * hz), (hx, ya, sgn * hz), sec, sec)
                AD.chamfer_beam(b, S.LACQUER, (sgn * hx, ya, -hz), (sgn * hx, ya, hz), sec, sec)


def plaque(b, y0, y1, z, width=1.0):
    """
    Placa (gaku) do portão, pendurada no meio da frente de cima: moldura de laca, tábua escura com os
    traços de bronze, cantos
    de bronze e um telhadinho de duas águas. Sai no máximo 0,2 m da parede (a sacada é estreita).
    """
    w = width / 2
    b.box(S.LACQUER, (-w, y0, z), (w, y1, z + 0.05), faces='xXyYZ')
    b.quad(S.DARK, [(-w + 0.07, y0 + 0.07, z + 0.055), (w - 0.07, y0 + 0.07, z + 0.055),
                    (w - 0.07, y1 - 0.07, z + 0.055), (-w + 0.07, y1 - 0.07, z + 0.055)], out=(0, 0, 1))
    with b.details():
        for sx in (-1, 1):   # cantoneiras de bronze
            for yy, sy in ((y0, 1), (y1, -1)):
                cx_, cy_ = sx * (w - 0.04), yy + sy * 0.04
                b.box(S.BRONZE, (cx_ - 0.05, cy_ - 0.05, z + 0.05), (cx_ + 0.05, cy_ + 0.05, z + 0.062), faces='xXyYZ')
        # três ideogramas sugeridos por traços de bronze em relevo (sem texto de verdade)
        hh = (y1 - y0 - 0.14) / 2 * 0.8    # meia altura de um ideograma (cabe na tábua)
        for k in (-1, 0, 1):
            gx = k * (w - 0.07) * 0.62
            for dy, hw in ((0.75, 0.09), (0.0, 0.05), (-0.75, 0.08)):
                gy = (y0 + y1) / 2 + dy * hh
                b.box(S.BRONZE, (gx - hw, gy - 0.018, z + 0.055), (gx + hw, gy + 0.018, z + 0.07), faces='xXyYZ')
            b.box(S.BRONZE, (gx - 0.018, (y0 + y1) / 2 - hh, z + 0.055), (gx + 0.018, (y0 + y1) / 2 + hh, z + 0.07),
                  faces='xXyYZ')
        # telhadinho
        zf, zb, yr, e, th = z + 0.14, z, y1 + 0.22, w + 0.08, 0.05
        for sx in (1, -1):
            b.quad(S.DARK, [(0, yr, zb), (0, yr, zf), (sx * e, y1, zf), (sx * e, y1, zb)], out=(sx, 1, 0))
            b.quad(S.DARK, [(0, yr - th, zb), (sx * e, y1 - th, zb), (sx * e, y1 - th, zf), (0, yr - th, zf)],
                   out=(sx, -1, 0))
            b.quad(S.DARK, [(sx * e, y1 - th, zf), (sx * e, y1, zf), (0, yr, zf), (0, yr - th, zf)], out=(0, 0, 1))
            b.quad(S.DARK, [(sx * e, y1 - th, zb), (sx * e, y1 - th, zf), (sx * e, y1, zf), (sx * e, y1, zb)],
                   out=(sx, 0, 0))


def head_beams(b):
    """
    Vigas de cima do térreo (kashiranuki): anel por fora, com as pontas passando dos cantos e
    encapadas de bronze (kibana), as duas da passagem e a do meio, sobre as folhas.
    """
    hb, ext = 0.08, 0.24
    y0, y1 = TOP1 - HEAD, TOP1
    rail_x(b, -X1 - ext, X1 + ext, Z1, y0, y1, 'zZyxX', t=hb)
    rail_x(b, -X1 - ext, X1 + ext, -Z1, y0, y1, 'zZyxX', t=hb)
    for sgn, f in ((1, 'X'), (-1, 'x')):
        rail_z(b, sgn * X1, -Z1 - ext, Z1 + ext, y0 + 0.01, y1, 'xXyzZ', t=hb - 0.005)
        rail_z(b, sgn * CX, -Z1 + hb, Z1 - hb, y0, y1, ('x' if sgn > 0 else 'X') + 'y', t=hb)
    rail_x(b, -CX + hb, CX - hb, 0.0, y0, y1, 'zZy', t=hb)
    e, m = 0.01, 0.1   # capas de bronze nas pontas
    for sx in (1, -1):
        for sz in (1, -1):
            xa, xc = sorted((sx * (X1 + ext + e), sx * (X1 + ext - m)))
            b.box(S.BRONZE, (xa, y0 - e, sz * Z1 - hb - e), (xc, y1 + e, sz * Z1 + hb + e), along='x', faces='xXyYzZ')
            za, zc = sorted((sz * (Z1 + ext + e), sz * (Z1 + ext - m)))
            b.box(S.BRONZE, (sx * X1 - hb - e, y0 - e, za), (sx * X1 + hb + e, y1 + e, zc), along='z', faces='xXyYzZ')


def build():
    b = Building('temple-gate')
    rect1 = (-X1, -Z1, X1, Z1)
    bx, bz = X1 + BASE_OUT, Z1 + BASE_OUT

    # Base de pedra lavrada e um degrau baixo de cada lado da passagem (colisão em rampa)
    b.base((-bx, -bz, bx, bz), h=FOOT, mat=S.GRANITE)
    for sgn, d in ((1, '+z'), (-1, '-z')):
        b.steps((0, FOOT, sgn * bz), d, 2.6, rise=0.1, run=0.32, mat=S.GRANITE)

    # Colunas redondas de laca sobre bases de pedra, e os nichos
    for x in (-X1, -CX, CX, X1):
        for z in (-Z1, 0.0, Z1):
            AD.stone_base(b, x, z, FOOT - 0.02, FOOT + 0.12, 0.2, 0.17, n=10)
            AD.column(b, S.LACQUER, x, z, FOOT + 0.1, TOP1, COL + 0.005, COL - 0.01, n=12)
    for sign in (1, -1):
        niche(b, sign)
        door_leaf(b, sign)

    head_beams(b)
    # Forro de tábuas da passagem, com três vigas escuras atravessando
    yc = TOP1 - 0.03
    b.quad(S.WOOD, [(-CX, yc, -Z1), (CX, yc, -Z1), (CX, yc, Z1), (-CX, yc, Z1)], out=(0, -1, 0))
    with b.details():
        for z in (-Z1 / 2, Z1 / 2):
            b.box(S.DARK, (-CX + 0.08, yc - 0.1, z - 0.05), (CX - 0.08, yc, z + 0.05), along='x', faces='zZy')

    # Consolos do térreo (um degrau: com dois, os blocos do canto furavam a água, que aqui é baixa)
    bracket_band(b, X1, Z1, TOP1, PLATE1, ground_posts(), steps=1, scale=0.85)

    # Primeiro telhado: saia cortada na borda da sacada, com caibros de laca e lanternas nos cantos
    ez1 = Z1 + OVER1
    cut = 1 - (Z2 + BALCONY) / ez1
    roof1 = b.roof(rect1, PLATE1, S.ROOF_TILED, hip=1.0, cut=cut, corner_span=ez1 * 0.42, detail=True,
                   fascia_mat=S.LACQUER, rafter_mat=S.LACQUER, double_rafters=True, **ROOF1)
    fy = roof1['ridge_y']     # piso da sacada (topo plano da colisão da saia)
    with b.details():
        for tip in roof1['tips']:
            AD.paper_lantern(b, tip.x, tip.y - 0.12, tip.z, cord=0.3, n=6)

    # Andar de cima: sacada, estrutura de laca, reboco e uma janela de treliça em cada face
    sx_, sz_ = X2 + BALCONY, Z2 + BALCONY
    b.box(S.LACQUER, (-sx_ - 0.05, fy - 0.12, -sz_ - 0.05), (sx_ + 0.05, fy + 0.05, sz_ + 0.05), along='x',
          faces='xXzZ')
    b.box(S.WOOD, (-sx_ - 0.05, fy - 0.12, -sz_ - 0.05), (sx_ + 0.05, fy + 0.05, sz_ + 0.05), along='x', faces='Y')
    balcony_rail(b, sx_ - 0.04, sz_ - 0.04, fy + 0.05)

    rect2 = (-X2, -Z2, X2, Z2)
    top2 = PLATE2 - BAND2
    bays = b.frame(rect2, fy, top2, 3, 1, mat=S.LACQUER, post=0.2, sill=False, rail=SILL, col=False,
                   post_shape='round')
    b.col_box((-X2, fy, -Z2), (X2, PLATE2, Z2))
    w0, w1 = fy + SILL + S.BEAM / 2, fy + SILL + 0.62
    for side, walls in bays.items():
        for j, (a, c) in enumerate(walls):
            b.wall(a, c, fy, top2, S.PLASTER)
            if side in ('front', 'back') and j == 1:
                n = (0, 1 if side == 'front' else -1)
                window(b, (a[0] * 0.86, a[1]), (c[0] * 0.86, c[1]), w0, w1, n)
            elif side in ('left', 'right'):
                n = (1 if side == 'right' else -1, 0)
                window(b, (a[0], a[1] * 0.5), (c[0], c[1] * 0.5), w0, w1, n)
    posts2 = [(-X2 + 2 * X2 * i / 3, sz) for i in range(4) for sz in (-Z2, Z2)]
    bracket_band(b, X2, Z2, top2, PLATE2, posts2, steps=1, scale=0.8)
    plaque(b, w1 + 0.1, top2 - 0.3, Z2 + 0.08, width=1.0)

    # Telhado de cima: irimoya, com cumeeira em camadas, telhas de demônio, enfeite na empena e sinos
    b.roof(rect2, PLATE2, S.ROOF_TILED, hip=HIP2, axis='x', gable_mat=S.PLASTER,
           corner_span=(Z2 + OVER2) * 0.42, detail=True, fascia_mat=S.LACQUER, rafter_mat=S.LACQUER,
           bells=True, **ROOF2)
    return b


CLOSE = [
    ('eave', dict(az=35, el=12, center=(3.4, 3.0, 2.5), size=3.6)),
    ('brackets', dict(az=20, el=-12, center=(1.9, 2.95, 2.3), size=3.4)),
    ('upper', dict(az=15, el=6, center=(0.6, 5.0, 1.6), size=4.2)),
    ('passage', dict(az=30, el=-6, center=(0, 2.0, 1.2), size=3.8)),
]
finish(build(), budget=15000, closeups=CLOSE)
