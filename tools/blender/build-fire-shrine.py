"""
Santuário da montanha de Homura (fire-shrine): o salão do espírito do fogo, um marco da encosta do
vulcão. Fica no terreno do santuário, atrás do torii (z = +9,7) e das duas lanternas de pedra
(z = +7,3, x = ±2,7): a peça inteira cabe em z de -8,3 a +4,9 e x de -5,1 a +5,1.

  embasamento  plataforma alta de pedra de lava (S.BASALT, 1,4 m) com soco, capa de granito e o
               terraço de lajes atrás do salão; escadaria frontal de granito (cinco degraus de 0,28 m)
               entre duas abas de pedra (sode-ishi)
  salão        corpo de 3 x 2 vãos (7,2 x 4,0 m) de pilares redondos de laca vermelho-escura sobre
               bases de pedra, lambri de madeira escura e faixa de reboco em cima, portas de
               santuário nos três vãos da frente, consolos no alto dos pilares; varanda de tábuas na
               frente e nos lados, com guarda-corpo dos dois lados da escada
  telhado      de telha (kawara) de duas águas, estilo nagare: a água da frente, comprida e curva,
               passa por cima da varanda e da escadaria e se apoia em quatro pilares na borda do
               embasamento (ligados ao corpo por vigas curvas, ebi-kōryō); empenas de reboco com a
               estrutura de laca, tábuas de empena vermelhas, telhas redondas modeladas, caibros,
               terças aparentes, cumeeira em camadas com cinco roletes (katsuogi) e as tábuas
               cruzadas (chigi) nas pontas
  frente       corda sagrada grossa (shimenawa) sobre a porta do meio, com três borlas e as tiras de
               papel (shide); o sino (suzu) com a corda vermelha e branca sobre a caixa de oferendas;
               duas lanternas de ferro penduradas no alpendre
  braseiro     no chão, diante da escadaria: tanque baixo de pedra de lava (2,2 x 1,0 x 0,66 m) com a
               cinza, o carvão e as brasas, duas barras de ferro com a chaleira, os tenazes e o
               brasão da chama de três línguas (desenho próprio) na frente

Jogo: a Nagi sobe a escadaria até a varanda e para na caixa de oferendas ou nas portas (o corpo é
um bloco); anda na varanda de ponta a ponta debaixo do alpendre (nada abaixo de 2,0 m sobre o
piso); dá a volta pelos lados até o terraço de trás; ali, pula, se pendura na aba do beiral de trás
(2,8 m acima do terraço) e sobe até a cumeeira e desce pela água da frente. O braseiro, os pilares
do alpendre e o guarda-corpo seguram. O embasamento tem 1,4 m: do chão ela sobe nele pulando.

Rodar:  blender -b -P tools/blender/build-fire-shrine.py   (ou: npm run assets:build -- fire-shrine)
Gera:   assets-src/fire-shrine.blend, frontend/public/assets/models/fire-shrine.glb,
        docs/previews/fire-shrine.png (+ closes e -far)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish, spaced  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- planta ----------
FLOOR = 1.4                        # topo do embasamento = piso da varanda
X1, XM = 3.6, 1.5                  # meia largura do corpo e pilares do vão do meio (vão de 3,0 m)
BZ0, BZ1 = -4.8, -0.8              # fundo e frente do corpo
ZR = (BZ0 + BZ1) / 2               # cumeeira, sobre o meio do corpo
HALF_D = (BZ1 - BZ0) / 2           # 2,0 m da cumeeira à parede
BORDER = 0.3                       # capa de granito na borda do embasamento
PX = 5.0                           # meia largura do embasamento
PZ0, PZ1 = -8.2, 1.1               # fundo e frente do embasamento
DECK_X = PX - BORDER               # borda da varanda dos lados
DECK_Z = PZ1 - BORDER              # borda da varanda da frente
POST_Z = PZ1 - 0.15                # pilares do alpendre, sobre a capa da frente

# ---------- alturas ----------
PLATE = 4.4                        # topo das paredes
RAIL = FLOOR + 2.45                # travessa sobre as portas
SILL = FLOOR + 0.14
POST = 0.26                        # pilares redondos do corpo
TH = 0.22                          # espessura do telhado

# ---------- telhado nagare (perfil de cada água: y = R - A d + C d², d = distância da cumeeira) ----------
XR = X1 + 1.3                      # meia largura do telhado (beiral da empena de 1,3 m)
D_F = 2.2 - ZR                     # água da frente: beiral em z = +2,2, por cima da escadaria
D_B = 3.2                          # água de trás: beiral em z = -6,0
LIP = 0.6                          # aba de colisão do beiral de trás
LIP_Y = FLOOR + 2.8                # topo da aba (de onde a Nagi se pendura, a partir do terraço)
AF, CF = 0.55, 0.025               # água da frente: 29° na cumeeira, 14° no beiral
R = PLATE + TH + AF * HALF_D - CF * HALF_D ** 2     # cumeeira (face de cima das águas)


def _solve_back():
    """A e C da água de trás: passa sobre a parede em PLATE + TH e no meio da aba em LIP_Y."""
    h, dl = HALF_D, D_B - LIP / 2
    b1, b2 = R - (PLATE + TH), R - LIP_Y
    det = -h * dl * dl + h * h * dl
    return (-b1 * dl * dl + h * h * b2) / det, (h * b2 - dl * b1) / det


AB, CB = _solve_back()

# ---------- alpendre ----------
TIE_Y0, TIE_Y1 = 3.44, 3.58        # viga dos pilares do alpendre (só nos vãos dos lados)
POST_H = 0.24                      # pilares do alpendre

# ---------- escadaria ----------
STAIR_W, CHEEK = 2.6, 0.3
RISE, RUN = 0.28, 0.34
STEPS = math.ceil(FLOOR / RISE - 1e-6)
STAIR_LEN = STEPS * RUN
STAIR_FOOT = PZ1 + STAIR_LEN

# ---------- braseiro e caixa de oferendas ----------
BR_Z, BR_HX, BR_HZ, BR_H = 4.32, 1.1, 0.5, 0.66
BOX = (-0.6, BZ1 + 0.05, 0.6, BZ1 + 0.6)  # x0, z0, x1, z1
BOX_H = 0.55
BELL_Z = BZ1 + 0.47


# =================== perfil do telhado ===================
def roof_y(side, d):
    """Face de cima da água `side` (+1 frente, -1 fundo) a `d` metros (em planta) da cumeeira."""
    return R - AF * d + CF * d * d if side > 0 else R - AB * d + CB * d * d


def roof_slope(side, d):
    """Derivada dy/dd da água (negativa: desce para o beiral)."""
    return -AF + 2 * CF * d if side > 0 else -AB + 2 * CB * d


def rp(x, side, d, drop=0.0):
    return Vector((x, roof_y(side, d) - drop, ZR + side * d))


def roof_at(z):
    d = z - ZR
    return roof_y(1, d) if d >= 0 else roof_y(-1, -d)


FRONT_D = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, D_F]
BACK_D = [0.0, 0.5, 1.0, 1.5, 2.0, 2.6, D_B]


def noise(seed, k):
    """Número de -1 a 1, fixo para cada (seed, k)."""
    v = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453
    return 2 * (v - math.floor(v)) - 1


# =================== auxiliares de forma ===================
def _mean(pts):
    c = Vector()
    for p in pts:
        c += Vector(p)
    return c / len(pts)


def rect_ring(y, x0, x1, z0, z1, c=0.0):
    """Anel retangular horizontal na altura y; com `c` > 0, de cantos chanfrados (oito pontos)."""
    if c <= 0:
        return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    return [(x0 + c, y, z0), (x1 - c, y, z0), (x1, y, z0 + c), (x1, y, z1 - c),
            (x1 - c, y, z1), (x0 + c, y, z1), (x0, y, z1 - c), (x0, y, z0 + c)]


def loft(b, mat, rings, caps='', inward=False):
    """Liga anéis com o mesmo número de pontos por faces planas (para fora, ou para dentro com `inward`)."""
    cents = [_mean(r) for r in rings]
    for k in range(len(rings) - 1):
        lo, hi = rings[k], rings[k + 1]
        mid = (cents[k] + cents[k + 1]) / 2
        n = len(lo)
        for i in range(n):
            j = (i + 1) % n
            pts = [lo[i], lo[j], hi[j], hi[i]]
            out = _mean(pts) - mid
            b.quad(mat, pts, out=-out if inward else out)
    if 'Y' in caps:
        b.quad(mat, rings[-1], out=(0, 1, 0))
    if 'y' in caps:
        b.quad(mat, rings[0], out=(0, -1, 0))


def dressed_block(b, mat, lo, hi, bev):
    """Bloco de pedra lavrada com a quina de cima chanfrada."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    loft(b, mat, [rect_ring(y0, x0, x1, z0, z1, bev), rect_ring(y1 - bev, x0, x1, z0, z1, bev),
                  rect_ring(y1, x0 + bev, x1 - bev, z0 + bev, z1 - bev, bev * 0.6)], caps='Y')


def lump(b, mat, c, r, seed):
    """Pedaço de carvão (ou brasa): octaedro torto, oito faces."""
    c = Vector(c)
    dirs = [Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)), Vector((0, 0, -1))]
    turn = noise(seed, 1) * 0.8
    ring = []
    for i, d in enumerate(dirs):
        d = Vector((d.x * math.cos(turn) - d.z * math.sin(turn), 0, d.x * math.sin(turn) + d.z * math.cos(turn)))
        ring.append(c + d * r * (1.0 + 0.35 * noise(seed, 2 + i)) + UP * (r * 0.15 * noise(seed, 8 + i)))
    top = c + UP * r * (0.75 + 0.25 * noise(seed, 6))
    bot = c - UP * r * 0.5
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        b.quad(mat, [p, q, top], out=_mean([p, q, top]) - c)
        b.quad(mat, [q, p, bot], out=_mean([p, q, bot]) - c)


def disc(b, mat, center, out, r, depth, n=8):
    """Disco (roseta, puxador) de `n` lados no plano perpendicular a `out` (horizontal)."""
    out = Vector(out).normalized()
    side = UP.cross(out).normalized()
    prof = [(r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    AD.extrude(b, mat, prof, center, side, UP, depth)


# =================== embasamento e escadaria ===================
def podium(b):
    # Soco que sai um pouco, a parede de pedra de lava e a capa de granito em volta
    b.box(S.BASALT, (-PX - 0.06, 0, PZ0 - 0.06), (PX + 0.06, 0.14, PZ1 + 0.06), faces='xXzZY')
    b.box(S.BASALT, (-PX, 0.14, PZ0), (PX, FLOOR - 0.18, PZ1), faces='xXzZ')
    b.col_box((-PX, 0, PZ0), (PX, FLOOR, PZ1))
    o, y0 = 0.07, FLOOR - 0.18
    b.box(S.GRANITE, (-PX - o, y0, PZ1 - BORDER), (PX + o, FLOOR, PZ1 + o), along='x', faces='xXZYy')
    b.box(S.GRANITE, (-PX - o, y0, PZ0 - o), (PX + o, FLOOR, PZ0 + BORDER), along='x', faces='xXzYy')
    for s in (1, -1):
        xa, xc = sorted((s * (PX - BORDER), s * (PX + o)))
        b.box(S.GRANITE, (xa, y0, PZ0 + BORDER), (xc, FLOOR, PZ1 - BORDER), along='z', faces=('X' if s > 0 else 'x') + 'Yy')
    # Terraço de lajes atrás do salão e varanda de tábuas na frente e nos lados (rentes à capa)
    b.quad(S.STONE, [(-DECK_X, FLOOR, PZ0 + BORDER), (DECK_X, FLOOR, PZ0 + BORDER), (DECK_X, FLOOR, BZ0),
                     (-DECK_X, FLOOR, BZ0)], out=(0, 1, 0))
    b.box(S.WOOD, (-DECK_X, FLOOR - 0.02, BZ1), (DECK_X, FLOOR, DECK_Z), along='x', faces='Y')
    for s in (1, -1):
        xa, xc = sorted((s * X1, s * DECK_X))
        b.box(S.WOOD, (xa, FLOOR - 0.02, BZ0), (xc, FLOOR, BZ1), along='z', faces='Y')
    with b.details():
        # Pedras de canto (mais claras e salientes) e a fiada de pedras lavradas no meio da parede
        for sx in (1, -1):
            for sz, z in ((1, PZ1), (-1, PZ0)):
                for k, (ya, yc) in enumerate(((0.14, 0.55), (0.55, 0.92), (0.92, FLOOR - 0.18))):
                    w = 0.5 if k % 2 == 0 else 0.34
                    xa, xc = sorted((sx * (PX + 0.025), sx * (PX - w)))
                    za, zc = sorted((z + sz * 0.025, z - sz * (0.34 if k % 2 == 0 else 0.5)))
                    b.box(S.BASALT, (xa, ya + 0.01, za), (xc, yc - 0.01, zc), faces='xXzZ')
        # Bicas de ferro (gárgulas de água da chuva) nos lados
        for s in (1, -1):
            for z in (-6.0, -2.4):
                xa, xc = sorted((s * PX, s * (PX + 0.22)))
                b.box(S.BRONZE, (xa, FLOOR - 0.34, z - 0.05), (xc, FLOOR - 0.26, z + 0.05), along='x', faces='xXzZyY')


def stairs(b):
    # Degraus de granito (a colisão é uma rampa só, da largura da escada mais as abas)
    b.steps((0, FLOOR, PZ1), '+z', STAIR_W, rise=FLOOR / STEPS, run=RUN, mat=S.GRANITE, col=False)
    b.col_ramp((0, FLOOR, PZ1), '+z', STAIR_W + 2 * CHEEK, STAIR_LEN)
    # Abas de pedra (sode-ishi) dos dois lados, rentes à linha dos degraus, com a capa de granito
    L = STAIR_LEN + 0.04
    for s in (1, -1):
        x = s * (STAIR_W / 2 + CHEEK / 2)
        body = [(PZ1, 0.0), (PZ1 + L, 0.0), (PZ1 + L, 0.02), (PZ1, FLOOR - 0.06)]
        AD.extrude(b, S.BASALT, body, (x, 0, 0), (0, 0, 1), (0, 1, 0), CHEEK)
        cap = [(PZ1 - 0.0, FLOOR - 0.06), (PZ1 + L, 0.02), (PZ1 + L, 0.1), (PZ1, FLOOR + 0.02)]
        AD.extrude(b, S.GRANITE, cap, (x, 0, 0), (0, 0, 1), (0, 1, 0), CHEEK + 0.05)


# =================== corpo do salão ===================
FRONT_X = [-X1, -XM, XM, X1]
SIDE_Z = [BZ0, ZR, BZ1]


def bands(b):
    """Faixas de laca (soleira, travessa sobre as portas e viga de cima) em volta do corpo."""
    x0, z0, x1, z1 = -X1, BZ0, X1, BZ1
    s, h = POST / 2, 0.07
    for ya, yc in ((FLOOR, SILL), (RAIL - 0.07, RAIL + 0.07), (PLATE - 0.2, PLATE)):
        b.box(S.LACQUER, (x0 - s, ya, z1 - h), (x1 + s, yc, z1 + h), along='x', faces='ZyY')
        b.box(S.LACQUER, (x0 - s, ya, z0 - h), (x1 + s, yc, z0 + h), along='x', faces='zyY')
        b.box(S.LACQUER, (x1 - h, ya, z0 - s), (x1 + h, yc, z1 + s), along='z', faces='XyY')
        b.box(S.LACQUER, (x0 - h, ya, z0 - s), (x0 + h, yc, z1 + s), along='z', faces='xyY')


def outward(a, c):
    """Normal de planta do pano a–c, para fora do corpo."""
    A, C = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    n = UP.cross(C - A).normalized()
    if n.dot((A + C) / 2 - Vector((0, 0, ZR))) < 0:
        n = -n
    return n


def inset(a, c, d):
    A, C = Vector((a[0], a[1])), Vector((c[0], c[1]))
    u = (C - A).normalized()
    A, C = A + u * d, C - u * d
    return (A.x, A.y), (C.x, C.y)


def moulding(b, a, c, y0, y1, sill=False, j=0.08, depth=0.06):
    """Moldura de laca em volta de uma abertura de `a` a `c` (planta): ombreiras, verga e peitoril."""
    out = outward(a, c)
    A, C = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    u = (C - A).normalized()

    def piece(p0, p1, ya, yc):
        lo, hi = p0 - out * 0.02, p1 + out * depth
        x0, x1 = sorted((lo.x, hi.x))
        z0, z1 = sorted((lo.z, hi.z))
        b.box(S.LACQUER, (x0, ya, z0), (x1, yc, z1), along='x' if abs(u.x) > 0.5 else 'z', faces='xXzZyY')

    piece(A - u * j, A, y0 - (j if sill else 0), y1 + j)
    piece(C, C + u * j, y0 - (j if sill else 0), y1 + j)
    piece(A - u * j, C + u * j, y1, y1 + j)
    if sill:
        piece(A - u * (j + 0.04), C + u * (j + 0.04), y0 - j, y0)


def body(b):
    # Pilares redondos de laca sobre bases de pedra, com anel de bronze no pé
    ring = [(x, z) for x in FRONT_X for z in (BZ0, BZ1)] + [(x, ZR) for x in (-X1, X1)]
    for x, z in ring:
        b.post(x, z, FLOOR, PLATE, size=POST, mat=S.LACQUER, col=False, shape='round')
    bands(b)
    b.col_box((-X1, FLOOR, BZ0), (X1, PLATE, BZ1))

    # Frente: portas de santuário nos três vãos (três folhas no do meio), reboco em cima
    for i, (xa, xc) in enumerate(zip(FRONT_X, FRONT_X[1:])):
        a, c = (xa, BZ1), (xc, BZ1)
        b.wall(a, c, SILL, RAIL - 0.07, S.DARK)
        b.wall(a, c, RAIL + 0.07, PLATE - 0.2, S.PLASTER)
        a2, c2 = inset(a, c, POST / 2 + 0.1)
        b.panel(a2, c2, SILL, RAIL - 0.07, 'shrine-door', panels=3 if i == 1 else 2, offset=0.01)
        moulding(b, a2, c2, SILL, RAIL - 0.15)
    # Lados e fundos: lambri de tábuas escuras e reboco; janela de treliça no vão da frente dos lados
    for s in (1, -1):
        for k, (za, zc) in enumerate(zip(SIDE_Z, SIDE_Z[1:])):
            a, c = (s * X1, za), (s * X1, zc)
            b.wall(a, c, SILL, RAIL - 0.07, S.DARK)
            b.wall(a, c, RAIL + 0.07, PLATE - 0.2, S.PLASTER)
            if k == 1:
                a2, c2 = inset(a, c, 0.45)
                b.panel(a2, c2, FLOOR + 1.0, RAIL - 0.3, 'lattice', offset=0.012)
                moulding(b, a2, c2, FLOOR + 1.0, RAIL - 0.3, sill=True)
    for i, (xa, xc) in enumerate(zip(FRONT_X, FRONT_X[1:])):
        a, c = (xa, BZ0), (xc, BZ0)
        b.wall(a, c, SILL, RAIL - 0.07, S.DARK)
        b.wall(a, c, RAIL + 0.07, PLATE - 0.2, S.PLASTER)
        if i == 1:   # janela de treliça no vão do meio dos fundos
            a2, c2 = inset(a, c, 0.75)
            b.panel(a2, c2, FLOOR + 1.0, RAIL - 0.3, 'lattice', offset=0.012)
            moulding(b, a2, c2, FLOOR + 1.0, RAIL - 0.3, sill=True)

    with b.details():
        for x, z in ring:
            AD.stone_base(b, x, z, FLOOR - 0.01, FLOOR + 0.12, POST * 0.85, POST * 0.62, n=10)
            AD.lathe(b, S.BRONZE, x, z, [(POST * 0.56, FLOOR + 0.1), (POST * 0.58, FLOOR + 0.17), (POST * 0.54, FLOOR + 0.2)],
                     n=10, caps='Y')
            front = abs(z - BZ1) < 0.01
            cx, cz = abs(abs(x) - X1) < 0.01, abs(abs(z - ZR) - HALF_D) < 0.01
            d = Vector((math.copysign(1, x) if cx else 0, 0, math.copysign(1, z - ZR) if cz else 0)).normalized()
            if front:   # na frente as vigas curvas do alpendre chegam aqui: só o bloco e o braço ao longo da parede
                AD.bracket_set(b, x, z, RAIL + 0.07, (0, 0, 1), steps=1, scale=0.85, reach=0.28, arms=False)
            else:
                AD.bracket_set(b, x, z, RAIL + 0.07, d, steps=1, scale=0.85, reach=0.28, corner=cx and cz)
        # Ferragens das portas do meio: puxadores e cantoneiras de bronze
        for sx in (-1, 1):
            disc(b, S.BRONZE, (sx * 0.16, FLOOR + 1.15, BZ1 + 0.03), (0, 0, 1), 0.05, 0.03)
        for xa, xc in zip(FRONT_X, FRONT_X[1:]):
            (ax, _), (cx_, _) = inset((xa, BZ1), (xc, BZ1), POST / 2 + 0.1)
            for x in (ax + 0.07, cx_ - 0.07):
                for y in (SILL + 0.12, RAIL - 0.22):
                    b.box(S.BRONZE, (x - 0.07, y - 0.03, BZ1 + 0.01), (x + 0.07, y + 0.03, BZ1 + 0.03), along='x', faces='xXyYZ')


def gables(b):
    """Empenas de reboco nos lados do corpo, com a estrutura de laca (montante e travessa)."""
    zs = [ZR - d for d in reversed(BACK_D[:5])] + [ZR + d for d in FRONT_D[1:5]]
    for s in (1, -1):
        x = s * X1
        for za, zc in zip(zs, zs[1:]):
            ua, uc = roof_at(za) - TH, roof_at(zc) - TH
            b.quad(S.PLASTER, [(x, PLATE, za), (x, PLATE, zc), (x, uc, zc), (x, ua, za)], out=(s, 0, 0))
        xa, xc = sorted((x, x + s * 0.06))
        top = R - TH - 0.02
        b.box(S.LACQUER, (xa, PLATE, ZR - 0.08), (xc, top, ZR + 0.08), faces='xXzZ')
        y = PLATE + 0.42
        half = 0.0   # a travessa vai até onde o forro passa 3 cm acima dela, dos dois lados
        while min(roof_y(1, half + 0.02), roof_y(-1, half + 0.02)) - TH > y + 0.17:
            half += 0.02
        b.box(S.LACQUER, (xa, y, ZR - half), (xc, y + 0.14, ZR + half), along='z', faces='xXzZyY')
        for zc in (ZR - half * 0.55, ZR + half * 0.55):   # montantes curtos (tsuka) de cada lado
            b.box(S.LACQUER, (xa, PLATE, zc - 0.06), (xc, y, zc + 0.06), faces='xXzZ')


# =================== alpendre, guarda-corpo, lanternas ===================
def porch(b):
    floor_col = roof_y(1, D_F)   # fundo da colisão da água da frente
    for x in FRONT_X:
        b.post(x, POST_Z, FLOOR, TIE_Y1, size=POST_H, mat=S.LACQUER, col=False, shape='round')
        # colisão: prisma de três lados com a face reta para a varanda
        r = POST_H / 2
        b.col_prism([(x - r * 1.73, POST_Z - r), (x + r * 1.73, POST_Z - r), (x, POST_Z + 2 * r)], FLOOR, floor_col)
        with b.details():
            AD.stone_base(b, x, POST_Z, FLOOR - 0.01, FLOOR + 0.1, POST_H * 0.85, POST_H * 0.62, n=8)
            AD.lathe(b, S.BRONZE, x, POST_Z, [(POST_H * 0.56, FLOOR + 0.08), (POST_H * 0.58, FLOOR + 0.15),
                                              (POST_H * 0.54, FLOOR + 0.18)], n=8, caps='Y')
        # viga curva (ebi-kōryō) do alto do pilar até o pilar do corpo, por baixo dos caibros
        pts = []
        for k in range(6):
            t = k / 5
            z = POST_Z + (BZ1 + POST / 2 - POST_Z) * t
            pts.append(Vector((x, 3.52 + 0.5 * t + 0.04 * math.sin(math.pi * t), z)))
        for a, c in zip(pts, pts[1:]):
            b.beam(S.LACQUER, a, c, 0.12, 0.15, ends=False)
    # Viga dos pilares do alpendre, só nos vãos dos lados (o do meio fica livre sobre a escada)
    for s in (1, -1):
        xa, xc = sorted((s * (XM - POST_H / 2), s * (X1 + 0.3)))
        b.box(S.LACQUER, (xa, TIE_Y0, POST_Z - 0.07), (xc, TIE_Y1, POST_Z + 0.07), along='x', faces='xXzZyY')
    with b.details():
        for x in FRONT_X:   # consolo (funa-hijiki) e bloco no topo de cada pilar
            AD.block(b, S.LACQUER, (x, TIE_Y0, POST_Z), 0.13, 0.1, 0.1, taper_h=0.05, taper=0.75)
        for s in (1, -1):    # ponta da viga com o perfil recortado (kibana)
            prof = [(0, 0), (0.18, 0), (0.24, 0.04), (0.2, 0.09), (0.24, 0.14), (0, 0.14)]
            AD.extrude(b, S.LACQUER, [(u * s, v) for u, v in prof], (s * (X1 + 0.3), TIE_Y0, POST_Z), (1, 0, 0), (0, 1, 0), 0.12)
        # Lanternas de ferro penduradas na viga, uma em cada vão dos lados
        for s in (1, -1):
            iron_lantern(b, s * (XM + X1) / 2, TIE_Y0, POST_Z)


def iron_lantern(b, x, top, z):
    """Lanterna de ferro (tsuri-dōrō) pendurada: argola, chapéu sextavado, corpo de papel e a base."""
    b.box(S.BRONZE, (x - 0.012, top - 0.16, z - 0.012), (x + 0.012, top, z + 0.012), faces='xXzZ')
    y = top - 0.16
    AD.lathe(b, S.BRONZE, x, z, [(0.0, y + 0.04), (0.04, y), (0.2, y - 0.13), (0.21, y - 0.16), (0.15, y - 0.17)],
             n=6, caps='y', sharp=(2, 3), turn=0.0)
    AD.lathe(b, S.PAPER, x, z, [(0.12, y - 0.17), (0.12, y - 0.45)], n=6, smooth=False, turn=0.0)
    for k in range(6):   # montantes de ferro nas quinas
        a = 2 * math.pi * k / 6
        px, pz = x + 0.123 * math.sin(a), z + 0.123 * math.cos(a)
        b.box(S.BRONZE, (px - 0.012, y - 0.45, pz - 0.012), (px + 0.012, y - 0.17, pz + 0.012), faces='xXzZ')
    AD.lathe(b, S.BRONZE, x, z, [(0.0, y - 0.53), (0.15, y - 0.49), (0.15, y - 0.45)], n=6, caps='Y', turn=0.0)


def railing(b):
    """Guarda-corpo na borda da frente, dos dois lados da escadaria, com as cebolas de bronze nas pontas."""
    for s in (1, -1):
        a, c = (s * XM, POST_Z), (s * (PX - 0.15), POST_Z)
        b.railing(a, c, FLOOR, height=0.7, mat=S.LACQUER, col=True)
        with b.details():
            x = s * (PX - 0.15)
            AD.column(b, S.LACQUER, x, POST_Z, FLOOR, FLOOR + 0.78, 0.06, n=8)
            AD.lathe(b, S.BRONZE, x, POST_Z, [(0.065, FLOOR + 0.76), (0.07, FLOOR + 0.82), (0.055, FLOOR + 0.84),
                                              (0.08, FLOOR + 0.9), (0.055, FLOOR + 0.97), (0.0, FLOOR + 1.06)],
                     n=8, caps='y', sharp=(2,))


# =================== telhado ===================
def roof(b):
    # Águas (malha lisa da telha, com as fiadas pintadas na textura) e o forro escuro por baixo
    for side, ds in ((1, FRONT_D), (-1, BACK_D)):
        arc = [0.0]
        for da, dc in zip(ds, ds[1:]):
            arc.append(arc[-1] + (rp(0, side, dc) - rp(0, side, da)).length)
        UV = [[(-XR / T, a / T), (XR / T, a / T)] for a in arc]
        AD.grid(b, S.TILE, [[rp(-XR, side, d), rp(XR, side, d)] for d in ds], UV, inside=(0, 0, ZR + side * 1.5))
        AD.grid(b, S.DARK, [[rp(-XR, side, d, TH), rp(XR, side, d, TH)] for d in ds], UV,
                inside=(0, 30, ZR + side * 1.5), smooth=False)
        # tábua do beiral (laca) na borda
        e = ds[-1]
        a, c = rp(-XR, side, e, -0.02), rp(XR, side, e, -0.02)
        a2, c2 = rp(-XR, side, e, TH + 0.06), rp(XR, side, e, TH + 0.06)
        b.quad(S.LACQUER, [a, c, c2, a2], out=(0, 0, side))
    verges(b)
    ridge(b)
    purlins(b)
    with b.details():
        tiles(b)
        rafters(b)
    roof_collision(b)


def verges(b):
    """Tábuas de empena (hafu) de laca, do beiral de trás ao da frente, com a telha redonda por cima."""
    prof = [rp(0, -1, d) for d in reversed(BACK_D)] + [rp(0, 1, d) for d in FRONT_D[1:]]
    for sx in (1, -1):
        xo, xi = sx * (XR + 0.05), sx * (XR - 0.03)
        for p, q in zip(prof, prof[1:]):
            tp, tq, bp, bq = p.y + 0.03, q.y + 0.03, p.y - TH - 0.14, q.y - TH - 0.14
            for x, out in ((xo, sx), (xi, -sx)):
                b.quad(S.LACQUER, [(x, bp, p.z), (x, bq, q.z), (x, tq, q.z), (x, tp, p.z)], out=(out, 0, 0))
            b.quad(S.LACQUER, [(xi, bp, p.z), (xo, bp, p.z), (xo, bq, q.z), (xi, bq, q.z)], out=(0, -1, 0))
            b.quad(S.LACQUER, [(xi, tp, p.z), (xo, tp, p.z), (xo, tq, q.z), (xi, tq, q.z)], out=(0, 1, 0))
        for p, sz in ((prof[0], -1), (prof[-1], 1)):
            b.quad(S.LACQUER, [(xi, p.y - TH - 0.14, p.z), (xo, p.y - TH - 0.14, p.z), (xo, p.y + 0.03, p.z),
                               (xi, p.y + 0.03, p.z)], out=(0, 0, sz))
        with b.details():
            roll = [Vector((sx * (XR - 0.1), p.y + 0.05, p.z)) for p in prof]
            AD.rope(b, S.TILE, roll, 0.085, n=5, caps=True)
            # enfeite (gegyo) de laca e bronze sob o alto da empena
            w, h = 0.3, 0.32
            g = [(-w, 0.0), (-w * 0.7, -h * 0.35), (-w * 0.35, -h * 0.47), (0.0, -h), (w * 0.35, -h * 0.47), (w * 0.7, -h * 0.35), (w, 0.0)]
            AD.extrude(b, S.LACQUER, g, (sx * (XR + 0.07), R - TH - 0.1, ZR), (0, 0, 1), (0, 1, 0), 0.06)
            disc(b, S.BRONZE, (sx * (XR + 0.105), R - TH - 0.24, ZR), (sx, 0, 0), 0.06, 0.02)


def ridge(b):
    """Cumeeira em camadas (noshi) com o rolo em cima, os roletes (katsuogi) e as tábuas cruzadas (chigi)."""
    L = XR - 0.05
    y0 = R - 0.06
    for i in range(3):
        w = 0.46 * (1 - 0.12 * i) / 2
        b.box(S.TILE, (-L + 0.03 * i, y0 + 0.09 * i, ZR - w), (L - 0.03 * i, y0 + 0.09 * (i + 1), ZR + w), along='x',
              faces='xXzZY')
    cap_y = y0 + 0.27
    AD.rope(b, S.TILE, [(-L, cap_y, ZR), (L, cap_y, ZR)], 0.09, n=6, caps=True)
    # Katsuogi: roletes de madeira escura deitados de través sobre a cumeeira, com as pontas de bronze
    ky = cap_y + 0.17
    for x in (-3.3, -1.65, 0.0, 1.65, 3.3):
        a, c = Vector((x, ky, ZR - 0.42)), Vector((x, ky, ZR + 0.42))
        AD.rope(b, S.DARK, [a, c], 0.11, n=8, caps=True)
        b.box(S.DARK, (x - 0.05, cap_y, ZR - 0.06), (x + 0.05, ky, ZR + 0.06), faces='xXzZ')
        with b.details():
            for e, sg in ((a, -1), (c, 1)):
                AD.rope(b, S.BRONZE, [e - Vector((0, 0, sg * 0.03)), e + Vector((0, 0, sg * 0.015))], 0.118, n=8, caps=True)
    for sx in (1, -1):
        chigi(b, sx)


def chigi(b, sx, w=0.18, ext=1.35, depth=0.08):
    """Tábuas cruzadas (chigi) na ponta da cumeeira: cada uma segue a água de um lado, passa da cumeeira e termina a prumo."""
    x = sx * (XR - 0.02)
    for side in (1, -1):
        p1 = rp(x, side, 0.0) + UP * 0.12
        d = (p1 - (rp(x, side, 0.5) + UP * 0.12)).normalized()
        p0 = p1 - d * 0.55
        tip = p1 + d * ext
        n = Vector((0, -d.z, d.y))
        if n.y < 0:
            n = -n
        lo0, hi0 = p0 - n * (w * 0.5), p0 + n * (w * 0.5)
        lo1 = tip - n * (w * 0.5)
        hi1 = hi0 + d * ((lo1.z - hi0.z) / d.z)   # corte a prumo
        AD.extrude(b, S.DARK, [(p.z, p.y) for p in (lo0, lo1, hi1, hi0)], (x, 0, 0), (0, 0, 1), (0, 1, 0), depth)
        with b.details():
            AD.extrude(b, S.BRONZE, [(p.z, p.y) for p in (lo1 - d * 0.06, lo1, hi1, hi1 - d * 0.06)], (x, 0, 0), (0, 0, 1),
                       (0, 1, 0), depth + 0.012)


def purlins(b):
    """Terças e a viga da cumeeira aparentes debaixo do beiral da empena (só o trecho de fora do corpo)."""
    for side, d in ((1, 0.0), (1, 1.0), (-1, 1.0)):
        y = roof_y(side, d) - TH
        z = ZR + side * d
        for s in (1, -1):
            xa, xc = sorted((s * X1, s * (XR - 0.04)))
            b.box(S.DARK, (xa, y - 0.2, z - 0.08), (xc, y, z + 0.08), along='x', faces=('X' if s > 0 else 'x') + 'yzZ')


def frame_at(side, x, d):
    """Ponto da água e os eixos locais: `along` sobe para a cumeeira, `n` é a normal para cima."""
    p = rp(x, side, d)
    along = Vector((0, -roof_slope(side, d), -side)).normalized()
    across = Vector((1, 0, 0))
    n = across.cross(along)
    if n.y < 0:
        n = -n
    across = along.cross(n).normalized()
    return p, along, across, n


def tiles(b):
    """Fiadas de telha redonda (marugawara) com os discos no beiral, nas posições pintadas na textura."""
    r, pitch = S.TILE_R, S.TILE_PITCH
    n_side = int((XR - 0.22) / pitch - 0.5)
    for side, e in ((1, D_F), (-1, D_B)):
        n = max(2, math.ceil((e - 0.24) / 0.65))
        ds = [e - (e - 0.24) * k / n for k in range(n + 1)]
        for k in range(-n_side - 1, n_side + 1):
            x = pitch * (k + 0.5)
            if abs(x) > XR - 0.22:
                continue
            AD.half_roll(b, S.TILE, [frame_at(side, x, d) for d in ds], r, end_disc=r * 1.25)


def rafters(b):
    """Caibros escuros debaixo do forro, da linha da parede até o beiral."""
    w, h = 0.08, 0.1
    for side, ds in ((1, [HALF_D, 3.0, 4.0, D_F - 0.03]), (-1, [HALF_D, D_B - 0.03])):
        for x in spaced(-XR + 0.12, XR - 0.12, 0.45):
            tops = [rp(x, side, d, TH) for d in ds]
            sx = Vector((w / 2, 0, 0))
            dn = Vector((0, -h, 0))
            for a, c in zip(tops, tops[1:]):
                b.quad(S.DARK, [a - sx + dn, a + sx + dn, c + sx + dn, c - sx + dn], out=(0, -1, 0))
                for s in (1, -1):
                    b.quad(S.DARK, [a + sx * s, a + sx * s + dn, c + sx * s + dn, c + sx * s], out=(s, 0, 0))
            e = tops[-1]
            b.quad(S.DARK, [e - sx, e + sx, e + sx + dn, e - sx + dn], out=(0, 0, side))


def roof_collision(b):
    """
    Colisão do telhado: duas cunhas na água da frente (a de baixo cobre a varanda a 2,1 m do piso e
    a escadaria), uma na de trás e a aba plana do beiral de trás, onde a Nagi se pendura.
    """
    W = 2 * XR
    b.col_ramp((0, R, ZR), '+z', W, HALF_D, bottom_y=roof_y(1, HALF_D))
    b.col_ramp((0, roof_y(1, HALF_D), ZR + HALF_D), '+z', W, D_F - HALF_D, bottom_y=roof_y(1, D_F))
    b.col_ramp((0, R, ZR), '-z', W, D_B - LIP, bottom_y=LIP_Y)
    z_out, z_in = ZR - D_B, ZR - (D_B - LIP)
    b.col_prism([(-XR, z_out), (XR, z_out), (XR, z_in), (-XR, z_in)], LIP_Y - 0.45, LIP_Y)


# =================== frente: corda, sino, caixa de oferendas ===================
def shimenawa(b):
    """
    Corda sagrada grossa sobre a porta do meio, de um pilar ao outro: dois fios de palha torcidos em
    volta de uma curva caída, mais grossa no meio, três borlas e as tiras de papel. Acima de 2,4 m do
    piso; as borlas descem até 2,0 m, encostadas na fachada.
    """
    z, x1, y_end, sag = BZ1 + 0.17, XM - POST / 2 - 0.02, 4.16, 0.18

    def center(t):
        return Vector((t * x1, y_end - sag * (1 - t * t), z))

    n = 18
    for phase in (0.0, math.pi):
        pts, radii = [], []
        for i in range(n + 1):
            t = -1 + 2 * i / n
            thick = 0.05 + 0.05 * (1 - t * t)
            a = phase + t * 5 * math.pi
            pts.append(center(t) + Vector((0, math.cos(a), math.sin(a))) * thick * 0.55)
            radii.append(0.035 + 0.045 * (1 - t * t))
        AD.rope(b, S.THATCH, pts, radii, n=6, twist=1.5)
    for t in (-0.5, 0.0, 0.5):
        c = center(t)
        bot = c.y - (0.6 if t == 0 else 0.48)
        AD.lathe(b, S.THATCH, c.x, c.z, [(0.05, c.y - 0.08), (0.09, c.y - 0.2), (0.1, bot + 0.06), (0.0, bot)], n=6)
    for t in (-0.8, -0.27, 0.27, 0.8):
        c = center(t)
        AD.shide(b, c.x - 0.035, c.y - 0.08, c.z + 0.04, length=0.4 if abs(t) > 0.5 else 0.46, width=0.065)


def suzu(b):
    """Sino (suzu) pendurado num caibro, com a corda trançada vermelha e branca até a caixa de oferendas."""
    x, z = 0.0, BELL_Z
    top = roof_at(z) - TH - 0.1
    y = top - 0.12
    b.box(S.DARK, (x - 0.012, y, z - 0.012), (x + 0.012, top, z + 0.012), faces='xXzZ')
    AD.lathe(b, S.BRONZE, x, z, [(0.0, y + 0.03), (0.06, y), (0.12, y - 0.08), (0.13, y - 0.17), (0.11, y - 0.24),
                                 (0.05, y - 0.27), (0.0, y - 0.28)], n=8)
    y0, y1 = y - 0.22, FLOOR + 0.95
    n = 10
    for phase, mat in ((0.0, S.LACQUER), (math.pi, S.PAPER)):
        pts = []
        for i in range(n + 1):
            yy = y0 + (y1 - y0) * i / n
            a = phase + i * 1.6
            pts.append(Vector((x + 0.024 * math.cos(a), yy, z + 0.024 * math.sin(a))))
        AD.rope(b, mat, pts, 0.028, n=5)
    AD.lathe(b, S.LACQUER, x, z, [(0.045, y1 + 0.02), (0.065, y1 - 0.1), (0.07, y1 - 0.22), (0.0, y1 - 0.25)], n=6)


def offering_box(b):
    """Caixa de oferendas (saisen-bako) de madeira escura, encostada na porta do meio, com a grade de ripas."""
    x0, z0, x1, z1 = BOX
    b.box(S.DARK, (x0, FLOOR, z0), (x1, FLOOR + BOX_H - 0.06, z1), along='x', faces='xXzZ', col=False)
    b.col_box((x0, FLOOR, z0), (x1, FLOOR + BOX_H, z1))
    b.box(S.WOOD, (x0 - 0.04, FLOOR + BOX_H - 0.08, z0), (x1 + 0.04, FLOOR + BOX_H, z1 + 0.04), along='x', faces='xXZYy')
    with b.details():
        top = FLOOR + BOX_H
        for k in range(6):
            zc = z0 + 0.07 + k * (z1 - z0 - 0.1) / 5
            AD.extrude(b, S.WOOD, [(-0.035, 0), (0.035, 0), (0, 0.05)], (0, top, zc), (0, 0, 1), (0, 1, 0), x1 - x0)
        for sx in (-1, 1):
            x = sx * x1
            b.box(S.BRONZE, (min(x, x - sx * 0.1), FLOOR, z1 - 0.1), (max(x, x - sx * 0.1) + 0.005, FLOOR + 0.12, z1 + 0.008),
                  faces='xXzZY')
        flame_crest(b, (0.0, FLOOR + 0.24, z1 + 0.01), 0.15)


def flame_crest(b, c, r):
    """Brasão próprio do santuário: anel de bronze com três línguas de fogo subindo do meio."""
    cx, cy, cz = c
    ring = [Vector((cx + r * math.cos(2 * math.pi * k / 12), cy + r * math.sin(2 * math.pi * k / 12), cz)) for k in range(13)]
    AD.rope(b, S.BRONZE, ring, r * 0.12, n=4)
    tongue = [(0.0, -0.55), (0.28, -0.3), (0.3, 0.05), (0.12, 0.35), (0.16, 0.7), (0.0, 0.45), (-0.1, 0.15), (-0.24, -0.2)]
    for k, dx in enumerate((-0.42, 0.0, 0.42)):
        s = r * (0.55 if k != 1 else 0.75)
        AD.extrude(b, S.BRONZE, [(u * s, v * s) for u, v in tongue], (cx + dx * r, cy - (0.05 if k == 1 else 0.12) * r, cz),
                   (1, 0, 0), (0, 1, 0), 0.02)


# =================== braseiro ===================
def brazier(b):
    """
    Tanque baixo de pedra de lava sobre um soco de granito: cinza clara, o carvão empilhado e as
    brasas, duas barras de ferro com a chaleira, os tenazes apoiados na borda e o brasão na frente.
    """
    x0, x1, z0, z1 = -BR_HX, BR_HX, BR_Z - BR_HZ, BR_Z + BR_HZ
    wall = 0.15
    dressed_block(b, S.GRANITE, (x0 - 0.08, 0, z0 - 0.08), (x1 + 0.08, 0.1, z1 + 0.08), 0.03)
    # Corpo de fora, a borda lavrada e as paredes de dentro
    loft(b, S.BASALT, [rect_ring(0.1, x0, x1, z0, z1, 0.05), rect_ring(BR_H - 0.08, x0, x1, z0, z1, 0.05)])
    ix0, ix1, iz0, iz1 = x0 + wall, x1 - wall, z0 + wall, z1 - wall
    rim_o = rect_ring(BR_H - 0.08, x0 - 0.03, x1 + 0.03, z0 - 0.03, z1 + 0.03, 0.06)
    rim_t = rect_ring(BR_H, x0, x1, z0, z1, 0.05)
    loft(b, S.GRANITE, [rim_o, rim_t])
    inner_t = rect_ring(BR_H, ix0, ix1, iz0, iz1, 0.03)
    for i in range(8):   # topo da borda: faixa entre o contorno de fora e o de dentro
        j = (i + 1) % 8
        b.quad(S.GRANITE, [rim_t[i], rim_t[j], inner_t[j], inner_t[i]], out=(0, 1, 0))
    body_t = rect_ring(BR_H - 0.08, x0, x1, z0, z1, 0.05)
    for i in range(8):   # face de baixo da borda, só a faixa que sai do corpo (o meio é o poço)
        j = (i + 1) % 8
        b.quad(S.GRANITE, [rim_o[i], rim_o[j], body_t[j], body_t[i]], out=(0, -1, 0))
    ash_y = 0.44
    loft(b, S.BASALT, [rect_ring(ash_y, ix0, ix1, iz0, iz1, 0.03), inner_t], inward=True)
    b.quad(S.GRANITE, rect_ring(ash_y, ix0, ix1, iz0, iz1, 0.03), out=(0, 1, 0))   # cinza
    b.col_box((x0 - 0.03, 0, z0 - 0.03), (x1 + 0.03, BR_H, z1 + 0.03))

    with b.details():
        # Carvão (madeira escura) em monte baixo e as brasas (laca vermelha) no meio dele
        k = 0
        for i in range(12):
            for j in range(5):
                u = (i + 0.5) / 12 + 0.025 * noise(k, 1)
                v = (j + 0.5) / 5 + 0.04 * noise(k, 2)
                x = ix0 + 0.05 + (ix1 - ix0 - 0.1) * u
                z = iz0 + 0.05 + (iz1 - iz0 - 0.1) * v
                hump = 0.09 * (1 - abs(2 * u - 1)) * (1 - abs(2 * v - 1))
                ember = (2 <= i <= 9 and 1 <= j <= 3 and (i + j) % 3 == 0)
                lump(b, S.LACQUER if ember else S.DARK, (x, ash_y + 0.04 + hump, z), 0.075 + 0.015 * noise(k, 3), k)
                k += 1
        # Duas barras de ferro atravessando o tanque e a chaleira de ferro em cima, num canto
        for z in (BR_Z - 0.16, BR_Z + 0.16):
            b.box(S.BRONZE, (0.2, BR_H, z - 0.02), (x1 - 0.02, BR_H + 0.035, z + 0.02), along='x', faces='xXzZY')
        kx, ky = 0.62, BR_H + 0.035
        AD.lathe(b, S.BRONZE, kx, BR_Z, [(0.08, ky), (0.15, ky + 0.04), (0.17, ky + 0.1), (0.15, ky + 0.17),
                                         (0.08, ky + 0.2), (0.07, ky + 0.21)], n=10, caps='yY')
        AD.lathe(b, S.BRONZE, kx, BR_Z, [(0.07, ky + 0.21), (0.03, ky + 0.23), (0.025, ky + 0.25), (0.0, ky + 0.27)], n=6)
        AD.rope(b, S.BRONZE, [(kx + 0.14, ky + 0.1, BR_Z + 0.04), (kx + 0.22, ky + 0.15, BR_Z + 0.06),
                              (kx + 0.27, ky + 0.22, BR_Z + 0.07)], [0.03, 0.022, 0.016], n=5, caps=True)
        handle = [(kx - 0.12 + 0.24 * t / 6, ky + 0.2 + 0.16 * math.sin(math.pi * t / 6), BR_Z) for t in range(7)]
        AD.rope(b, S.BRONZE, handle, 0.013, n=4)
        # Tenazes (hibashi) apoiados na borda, para fora
        for dz in (-0.03, 0.03):
            AD.rope(b, S.BRONZE, [(-0.6, ash_y + 0.1, BR_Z + dz), (-0.85, BR_H + 0.02, z1 - wall * 0.5 + dz * 0.3),
                                  (-0.95, BR_H + 0.12, z1 + 0.08 + dz * 0.2)], 0.012, n=4, caps=True)
        flame_crest(b, (0.0, 0.36, z1 + 0.012), 0.12)


# =================== montagem ===================
def build():
    b = Building('fire-shrine', center=(0.0, ZR))
    podium(b)
    stairs(b)
    body(b)
    gables(b)
    porch(b)
    railing(b)
    roof(b)
    with b.details():
        shimenawa(b)
        suzu(b)
    offering_box(b)
    brazier(b)
    return b


def report(b):
    print(f'FIRE_SHRINE perfil: cumeeira={R:.2f} beiral_frente={roof_y(1, D_F):.2f} (z={ZR + D_F:.2f}) '
          f'beiral_tras={roof_y(-1, D_B):.2f} aba={LIP_Y:.2f} ({LIP_Y - FLOOR:.2f} sobre o piso) '
          f'tras A={AB:.3f} C={CB:.4f}')
    print(f'FIRE_SHRINE folgas: forro na borda da varanda={roof_at(DECK_Z) - TH - FLOOR:.2f} '
          f'colisao da agua da frente={roof_y(1, D_F) - FLOOR:.2f} sobre o piso')


CLOSE = [
    ('entrance', dict(az=18, el=6, center=(0.0, 2.6, 0.4), size=7.0)),
    ('rope', dict(az=12, el=-28, center=(0.0, 3.5, -0.5), size=3.6)),
    ('roof', dict(az=40, el=24, center=(XR - 0.6, 5.6, ZR), size=4.6)),
    ('brazier', dict(az=28, el=26, center=(0.0, 0.5, BR_Z), size=3.0)),
    ('back', dict(az=205, el=8, center=(0.0, 3.0, -6.0), size=9.0)),
]

shrine = build()
report(shrine)
finish(shrine, budget=13000, closeups=CLOSE)
