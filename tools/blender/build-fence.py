"""
Cerca modular de bambu: módulo reto, mourão de ponta/canto e módulo com porteira. São três peças no
mesmo .glb, cada uma com a própria origem; o jogo monta as cercas repetindo as peças.

Encaixe: a cerca corre no eixo x, centrada em z = 0. O módulo e a porteira vão de x = -1,82 a +1,82
(2 vãos); as pontas são retas e abertas, com meio mourão em cada uma (dois módulos encostados formam
um mourão inteiro). O mourão de ponta/canto fica na origem e os módulos entram nele por qualquer lado
(é ele que fecha a ponta de uma cerca e faz os cantos). As texturas dão uma volta por vão a partir
da ponta do módulo, então a repetição não deixa emenda.

Kit 2 (detalhado): o pano é de varas de bambu roliças (cada vara uma casca redonda na frente e
outra atrás, com a boca oca no corte de cima), preso por duas travessas de bambu de cada lado, com
nós em relevo, e amarrado com corda preta em X e as pontas soltas. Os mourões são oitavados, com o
topo cortado em bisel e uma volta de corda na altura das travessas; o mourão de ponta e os pilares
da porteira pisam numa pedra baixa. As folhas da porteira são quadros de bambu com escora,
penduradas nos pilares por dobradiças de corda. A emenda dos módulos cai no meio da face do
mourão oitavado (meia face de cada lado, no mesmo plano), então não aparece. A colisão é a mesma
de antes.

Jogo: a colisão é uma placa fina da altura da cerca (1,20 m). A Nagi não atravessa, mas pula por
cima (pulo de 1,40 m). Na porteira, o vão entre os pilares (1,48 m) fica livre, sem travessa em cima;
as folhas baixas ficam abertas para trás (-z), cada uma atrás do seu pilar.

Rodar:  blender -b -P tools/blender/build-fence.py   (ou: npm run assets:build -- fence)
Gera:   assets-src/fence.blend, frontend/public/assets/models/fence.glb, docs/previews/fence.png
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
HALF = K                  # meio comprimento do módulo (2 vãos)

# ---------- seção da cerca (igual no módulo e na porteira) ----------
STALKS = 16               # varas por vão: a textura de bambu (16 varas) dá uma volta por vão
STALK = K / STALKS        # 11,4 cm por vara
R_STALK = STALK / 2       # as varas encostam umas nas outras
LEVELS = (1.2, 1.15, 1.1, 1.04)   # alturas em que as varas são cortadas
# Recorte da borda de cima ao longo do módulo: (quantas varas seguidas, nível). 32 varas = 2 vãos
RUNS = [(2, 0), (1, 2), (3, 1), (1, 3), (2, 0), (2, 2), (1, 1), (3, 0), (1, 3),
        (1, 1), (3, 0), (2, 2), (1, 0), (2, 3), (3, 1), (1, 0), (2, 2), (1, 1)]
POST_H = 1.28
RAILS = (0.3, 0.92)       # altura do eixo das duas travessas
R_RAIL = 0.032            # travessa de bambu (uma de cada lado do pano)
Z_RAIL = R_STALK + R_RAIL * 0.55   # eixo da travessa: encostada (um pouco enterrada) nas varas
RAIL_NODES = (0.62,)      # nós da travessa, em metros a partir do começo de cada vão
RAIL_STRIP = 5            # faixa da textura (qual das 16 varas) que veste as travessas
TIES = (-K / 2, K / 2)    # amarras em X no módulo (no meio de cada vão)
COL_HALF = 0.08           # meia espessura da placa de colisão
COL_TOP = LEVELS[0]       # a colisão acompanha a vara mais alta

# ---------- mourões oitavados ----------
POST_A = 0.075            # apótema do mourão do módulo (0,15 m de face a face)
BEVEL = 0.07              # o corte em bisel do topo: a frente fica esse tanto mais baixa
ROPE = 0.011              # raio da corda preta das amarras

# ---------- mourão de ponta/canto ----------
END_POST = 0.2
END_POST_H = 1.42

# ---------- porteira ----------
GATE_POST_X = 0.82        # eixo dos pilares da porteira
GATE_POST = 0.16
GATE_POST_H = 1.68
LEAF_W = 0.72             # comprimento de cada folha (aberta para -z)
LEAF_Y = (0.1, 1.05)      # de onde a onde vai a folha
LEAF_COL_HALF = 0.04

BUDGET = {'fence': 1300, 'fence-post': 300, 'fence-gate': 2200}


def u_of(x):
    """Coordenada de textura ao longo da cerca: uma volta por vão, inteira nas pontas do módulo."""
    return (x + HALF) / K


def strip_u(k, f):
    """u dentro da faixa da vara `k` da textura (f de 0 a 1 atravessa a vara)."""
    return ((k % STALKS) + f) / STALKS


# =================== varas e travessas ===================
def stalk(b, i, top):
    """
    Vara `i` do módulo (contada da ponta -x), de pé do chão até `top`: casca redonda na frente e
    atrás (três faces lisas de cada lado) e a boca oca do corte, escura. A textura de cada vara é a
    faixa dela na textura de bambu, então os nós pintados continuam batendo de módulo a módulo.
    """
    xc = -HALF + (i + 0.5) * STALK
    for s in (1, -1):
        cols = [(xc + R_STALK * math.cos(math.pi * (1 - j / 3)), s * R_STALK * math.sin(math.pi * (1 - j / 3)))
                for j in range(4)]
        P = [[(x, y, z) for x, z in cols] for y in (0.0, top)]
        UV = [[(strip_u(i, j / 3), y / T) for j in range(4)] for y in (0.0, top)]
        AD.grid(b, S.BAMBOO, P, UV, smooth=True, inside=(xc, top / 2, 0.0))
    rim = [(xc + R_STALK * math.cos(math.pi * j / 3), top, R_STALK * math.sin(math.pi * j / 3)) for j in range(6)]
    b.quad(S.DARK, rim, [(0.3 + p[0] / T, 0.7 + p[2] / T) for p in rim], out=(0, 1, 0))


def bamboo_panel(b, x0, x1):
    """Pano de varas de x0 a x1, com a borda de cima recortada vara a vara."""
    i = 0
    for count, level in RUNS:
        for _ in range(count):
            xc = -HALF + (i + 0.5) * STALK
            if x0 - R_STALK * 0.5 <= xc <= x1 + R_STALK * 0.5:
                stalk(b, i, LEVELS[level])
            i += 1


def rail_stations(x0, x1):
    """Estações ao longo da travessa de x0 a x1: (x, raio), com o nó engrossado em cada vão."""
    st = [(x0, R_RAIL), (x1, R_RAIL)]
    for span in range(2):
        for d in RAIL_NODES:
            xn = -HALF + span * K + d
            if x0 + 0.03 < xn < x1 - 0.03:
                st += [(xn - 0.014, R_RAIL), (xn, R_RAIL * 1.16), (xn + 0.014, R_RAIL)]
    return sorted(st)


def rail(b, x0, x1, y, s, caps=()):
    """
    Travessa de bambu ao longo de x, do lado `s` do pano: meio cano para fora, com os nós. `caps`:
    pontas (x0 e/ou x1) que terminam num pilar e mostram a boca oca do corte.
    """
    segs = 4
    angs = [math.radians(-105 + 210 * j / segs) for j in range(segs + 1)]
    P, UV = [], []
    for x, r in rail_stations(x0, x1):
        P.append([(x, y + r * math.sin(a), s * (Z_RAIL + r * math.cos(a))) for a in angs])
        UV.append([(strip_u(RAIL_STRIP, j / segs), u_of(x)) for j in range(segs + 1)])
    AD.grid(b, S.BAMBOO, P, UV, smooth=True, inside=(x0, y, s * (Z_RAIL - 0.2)))
    for xe in caps:
        rim = [(xe, y + R_RAIL * math.sin(a), s * (Z_RAIL + R_RAIL * math.cos(a))) for a in angs]
        b.quad(S.DARK, rim + [(xe, y, s * Z_RAIL)], out=(xe, 0, 0))


def tie(b, x, y, zp=R_STALK, side=0, dangle=True):
    """
    Amarra de corda preta no cruzamento da travessa com o pano (ou com o mourão, `zp` = face dele):
    um X por cima da travessa dos dois lados e, na frente, as duas pontas soltas do nó caídas.
    `side` = +1/-1 desenha só a metade do X que fica desse lado (na emenda de dois módulos, cada um
    desenha a sua metade e o X fecha).
    """
    zp += ROPE * 0.6
    zr = Z_RAIL + R_RAIL + ROPE * 0.6           # por cima da travessa
    w, h = 0.045, 0.06
    for s in (1, -1):
        if side:
            for sy in (1, -1):
                AD.rope(b, S.DARK, [(x, y, s * zr), (x + side * w, y + sy * h, s * zp)], ROPE, n=3, twist=3.0)
            continue
        for sx in (1, -1):
            AD.rope(b, S.DARK, [(x - sx * w, y + h, s * zp), (x, y, s * zr), (x + sx * w, y - h, s * zp)], ROPE, n=3,
                    twist=3.0)
    if dangle:
        for dx, length in ((-0.012, 0.11), (0.016, 0.085)):
            AD.rope(b, S.DARK, [(x + dx * 0.3, y - 0.005, zr + 0.004), (x + dx * 1.6, y - length, zr - 0.01)],
                    ROPE * 0.8, n=3, twist=3.0)


# =================== mourões ===================
def octagon(a):
    """Cantos de um oitavado de apótema `a` com as faces viradas para os eixos, em volta de (0, 0)."""
    c = a * math.tan(math.pi / 8)
    return [(a, -c), (a, c), (c, a), (-c, a), (-a, c), (-a, -c), (-c, -a), (c, -a)]


def post_body(b, mat, x, a, y0, height, bevel, side=0):
    """
    Mourão oitavado de apótema `a`, do chão `y0` até `height` atrás, cortado em bisel (a frente
    fica `bevel` mais baixa). `side` = 0: inteiro em `x`. `side` = +1/-1: só a metade que fica para
    +x/-x da emenda em `x` (meio mourão da ponta do módulo); a face da emenda fica aberta e as faces
    da frente e de trás são cortadas no meio, no mesmo plano da outra metade.
    """
    def top(z):
        return height - bevel * (z + a) / (2 * a)

    pts = octagon(a)
    if side:
        cut = [(u, z) for u, z in pts if u * side > 1e-6]
        cut.sort(key=lambda p: math.atan2(p[1], p[0] * side))
        pts = [(0.0, -a)] + cut + [(0.0, a)]
    loop = pts
    run = 0.0
    n = len(loop) if not side else len(loop) - 1
    for k in range(n):
        (ua, za), (ub, zb) = loop[k], loop[(k + 1) % len(loop)]
        A, B = (x + ua, za), (x + ub, zb)
        e = math.hypot(ub - ua, zb - za)
        out = ((ua + ub) / 2, 0, (za + zb) / 2)
        b.quad(mat, [(A[0], y0, A[1]), (B[0], y0, B[1]), (B[0], top(B[1]), B[1]), (A[0], top(A[1]), A[1])],
               [(run / T, y0 / T), ((run + e) / T, y0 / T), ((run + e) / T, top(B[1]) / T), (run / T, top(A[1]) / T)],
               out=out)
        run += e
    cap = [(x + u, top(z), z) for u, z in loop]
    b.quad(mat, cap, [(0.6 + p[0] / T, 0.6 + p[2] / T) for p in cap], out=(0, 1, -bevel / (2 * a)))


def post_band(b, x, a, y, side=0, h=0.05):
    """Volta de corda preta em volta do mourão oitavado, na altura `y` (meia volta com `side`)."""
    a2 = a + ROPE
    pts = octagon(a2)
    if side:
        cut = [(u, z) for u, z in pts if u * side > 1e-6]
        cut.sort(key=lambda p: math.atan2(p[1], p[0] * side))
        pts = [(0.0, -a2)] + cut + [(0.0, a2)]
        n = len(pts) - 1
    else:
        n = len(pts)
    for k in range(n):
        (ua, za), (ub, zb) = pts[k], pts[(k + 1) % len(pts)]
        out = ((ua + ub) / 2, 0, (za + zb) / 2)
        b.quad(S.DARK, [(x + ua, y - h / 2, za), (x + ub, y - h / 2, zb), (x + ub, y + h / 2, zb), (x + ua, y + h / 2, za)],
               [(0.8 + k * 0.03, 0.1), (0.83 + k * 0.03, 0.1), (0.83 + k * 0.03, 0.1 + h / T), (0.8 + k * 0.03, 0.1 + h / T)],
               out=out)
        for yy, sy in ((y + h / 2, 1), (y - h / 2, -1)):   # rebordo de cima e de baixo, encostado no mourão
            b.quad(S.DARK, [(x + ua, yy, za), (x + ub, yy, zb), (x + ub * a / a2, yy, zb * a / a2),
                            (x + ua * a / a2, yy, za * a / a2)], out=(0, sy, 0))


def footing(b, x, r):
    """Pedra baixa e arredondada no pé de um mourão grosso."""
    AD.stone_base(b, x, 0.0, 0.0, 0.09, r * 1.1, r, n=8)


# =================== porteira ===================
def leaf(b, sign):
    """
    Folha baixa da porteira, aberta para trás: varas roliças num quadro de bambu (duas travessas,
    dois montantes e a escora), pendurada no pilar por duas dobradiças de corda.
    """
    x = sign * (GATE_POST_X - GATE_POST / 4)   # atrás do pilar, na metade de dentro
    z0, z1 = -GATE_POST / 2, -GATE_POST / 2 - LEAF_W
    y0, y1 = LEAF_Y
    rs, rf = 0.024, 0.03
    zs0, zs1 = z0 - 0.06, z1 + 0.06            # entre os montantes
    n = 11
    for k in range(n):
        z = zs0 + (zs1 - zs0) * (k + 0.5) / n
        top = y1 - 0.02 - 0.05 * ((k * 7) % 3) / 2
        AD.lathe(b, S.BAMBOO, x, z, [(rs, y0 + 0.04), (rs, top)], n=6, turn=0.0)
        rim = [(x + rs * math.cos(math.pi * j / 3), top, z + rs * math.sin(math.pi * j / 3)) for j in range(6)]
        b.quad(S.DARK, rim, out=(0, 1, 0))
    for y in (y0 + 0.14, y1 - 0.16):            # travessas, uma de cada lado das varas
        for s in (1, -1):
            AD.rope(b, S.BAMBOO, [(x + s * (rs + rf * 0.6), y, z0 - 0.02), (x + s * (rs + rf * 0.6), y, z1 + 0.01)], rf, n=6,
                    caps=True)
    for z in (z0 - 0.03, z1 + 0.03):            # montantes
        AD.lathe(b, S.BAMBOO, x, z, [(rf * 1.1, y0), (rf * 1.1, y1 + 0.02)], n=6, caps='Y')
    AD.rope(b, S.BAMBOO, [(x, y0 + 0.2, z0 - 0.05), (x, y1 - 0.22, z1 + 0.06)], rf * 0.9, n=6, caps=True)   # escora
    with b.details():
        # Dobradiças: uma volta de corda que abraça o pilar e o montante, em cima e embaixo
        px = sign * GATE_POST_X
        for y in (y0 + 0.2, y1 - 0.12):
            loop = []
            for j in range(9):
                a = 2 * math.pi * j / 8
                loop.append((px + sign * 0.012 + 0.09 * math.cos(a), y + 0.012 * math.sin(3 * a), -0.035 + 0.135 * math.sin(a)))
            AD.rope(b, S.DARK, loop, ROPE, n=3, twist=3.0)
        for y in (y0 + 0.14, y1 - 0.16):        # amarras das travessas nos montantes e na escora
            for z in (z0 - 0.03, z1 + 0.03):
                AD.lathe(b, S.DARK, x, z, [(rf * 1.1 + 0.01, y - 0.03), (rf * 1.1 + 0.01, y + 0.03)], n=6)


# =================== peças ===================
def section(b, x0, x1, ties, rails=None, caps=()):
    """Pano, travessas dos dois lados e amarras do trecho de x0 a x1 (travessas de `rails`)."""
    bamboo_panel(b, x0, x1)
    rx0, rx1 = rails or (x0, x1)
    for y in RAILS:
        for s in (1, -1):
            rail(b, rx0, rx1, y, s, caps)
    with b.details():
        for x in ties:
            for y in RAILS:
                tie(b, x, y)


def post_ties(b, x, side=0):
    """Amarras das travessas no mourão do módulo (inteiro, ou a metade de um lado da emenda)."""
    with b.details():
        for y in RAILS:
            tie(b, x, y, zp=POST_A, side=side, dangle=side >= 0)


def build_fence():
    b = Building('fence')
    section(b, -HALF, HALF, TIES)
    post_body(b, S.DARK, 0.0, POST_A, 0.0, POST_H, BEVEL)
    post_body(b, S.DARK, -HALF, POST_A, 0.0, POST_H, BEVEL, side=1)
    post_body(b, S.DARK, HALF, POST_A, 0.0, POST_H, BEVEL, side=-1)
    post_ties(b, 0.0)
    post_ties(b, -HALF, side=1)
    post_ties(b, HALF, side=-1)
    b.col_box((-HALF, 0, -COL_HALF), (HALF, COL_TOP, COL_HALF))
    return b


def build_post():
    b = Building('fence-post')
    a = END_POST / 2
    footing(b, 0.0, a * 1.45)
    post_body(b, S.DARK, 0.0, a, 0.05, END_POST_H, BEVEL * 1.2)
    with b.details():
        for y in RAILS:
            post_band(b, 0.0, a, y, h=0.06)
    h = END_POST / 2
    b.col_box((-h, 0, -h), (h, END_POST_H, h))
    return b


def build_gate():
    b = Building('fence-gate')
    g = GATE_POST / 2
    for sign in (1, -1):
        # Trecho de cerca da ponta do módulo até o pilar da porteira
        x0, x1 = sorted((sign * (GATE_POST_X + g), sign * HALF))
        xr = sign * (GATE_POST_X + 0.03)       # as travessas morrem no pilar, com a boca do corte
        section(b, x0, x1, [sign * (GATE_POST_X + g + HALF) / 2], rails=sorted((xr, sign * HALF)), caps=(xr,))
        post_body(b, S.DARK, sign * HALF, POST_A, 0.0, POST_H, BEVEL, side=-sign)
        post_ties(b, sign * HALF, side=-sign)
        footing(b, sign * GATE_POST_X, g * 1.4)
        post_body(b, S.DARK, sign * GATE_POST_X, g * 1.04, 0.05, GATE_POST_H, BEVEL * 1.2)
        with b.details():
            for y in RAILS:
                post_band(b, sign * GATE_POST_X, g * 1.04, y, h=0.06)
            post_band(b, sign * GATE_POST_X, g * 1.04, GATE_POST_H - 0.2, h=0.07)
        leaf(b, sign)

        # Colisão: o trecho de cerca, o pilar e a folha aberta; o vão entre os pilares fica livre
        b.col_box((x0, 0, -COL_HALF), (x1, COL_TOP, COL_HALF))
        xa, xb = sorted((sign * (GATE_POST_X - g), sign * (GATE_POST_X + g)))
        b.col_box((xa, 0, -g), (xb, GATE_POST_H, g))
        xl = sign * (GATE_POST_X - GATE_POST / 4)
        b.col_box((xl - LEAF_COL_HALF, 0, -g - LEAF_W - 0.05), (xl + LEAF_COL_HALF, LEAF_Y[1], -g))
    return b


CLOSE = [
    ('gate', dict(az=150, el=18, center=(5.56, 0.8, -0.3), size=3.4)),
    ('seam', dict(az=30, el=16, center=(-HALF, 0.7, 0.0), size=1.6)),
    ('module', dict(az=20, el=12, center=(0.0, 0.65, 0.0), size=4.0)),
]

if __name__ == '__main__':
    pieces = [build_fence(), build_post(), build_gate()]
    finish(pieces, name='fence', budget=max(BUDGET.values()), gap=0.8, closeups=CLOSE)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'FENCE AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
