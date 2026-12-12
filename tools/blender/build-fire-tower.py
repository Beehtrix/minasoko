"""
Torre de incêndio de aldeia (hinomi-yagura) e o espantalho do Sítio do Poente.

fire-tower  torre esguia de varas, de 2,6 x 2,6 m no chão a 1,8 x 1,8 m no alto e ~11 m de altura:
            quatro postes roliços inclinados para dentro sobre pedras, cinco anéis de travessas
            passantes com cunha, cruzetas em X de varas amarradas em três níveis, uma plataforma
            pequena a 7,5 m com guarda-corpo baixo, telhadinho de lascas em quatro águas com ponta
            de bronze e o sino de alarme (hanshō) com o martelinho pendurados na trave, sob o forro.
            Kit 2: amarras de corda nos nós, cunhas, ferragens da escada, baldes, ganchos de incêndio
            (tobiguchi) e um rolo de corda pendurados dentro da base, e uma plaqueta de madeira com
            pinceladas inventadas presa no poste da frente.
scarecrow   espantalho (kakashi): cruz de bambu com casaco de palha (mino), chapéu cônico (kasa)
            e rosto de pano com três traços. 1,9 m.

Subida da Nagi, pela escada de mão da face da frente (+z), em três lances que alternam de lado.
Ela empurra contra o lance (para -z), pula, pendura-se na borda do piso onde o lance chega e sobe:
  chão, diante do lance 1 (à direita)        -> piso 1 a 2,5 m (o topo da base fechada)
  sacada 1 (por fora, à esquerda), lance 2   -> piso 2 a 5,0 m (faixa da frente, por dentro)
  sacada 2 (por fora, à direita), lance 3    -> plataforma a 7,5 m, pelo vão do guarda-corpo
Em cada piso ela passa de dentro para a sacada pelo meio da face da frente, entre os dois lances
(essa face não tem cruzetas acima da base, para a passagem ficar livre).

Colisão (154 triângulos, só sólidos convexos): os quatro postes (prismas triangulares inclinados),
a base fechada pelas cruzetas (uma caixa do chão ao piso 1: ninguém passa por baixo, por isso os
baldes e ganchos ficam lá dentro), os três lances da escada (um prisma fino cada, a prumo, com a
face de fora na borda do piso de cima), a faixa do piso 2, as duas sacadas, a plataforma, os quatro trechos do
guarda-corpo e uma pirâmide no telhado. O espantalho é só um poste fino.

Rodar:  blender -b -P tools/blender/build-fire-tower.py   (ou: npm run assets:build -- fire-tower)
Gera:   assets-src/fire-tower.blend, frontend/public/assets/models/fire-tower.glb,
        docs/previews/fire-tower.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, _emit, finish  # noqa: E402

BASE = 1.3                     # do centro ao eixo de cada poste, no chão (2,6 x 2,6 m)
TOP = 0.9                      # idem no topo dos postes (1,8 x 1,8 m)
L1, L2, DECK = 2.5, 5.0, 7.5   # pisos: degraus de 2,5 m (S.LEDGE_STEP: de 1,7 a 3,0 m)
PLATE = 9.9                    # topo dos postes, onde o telhado apoia (2,4 m livres sobre a plataforma)
LEAN = (BASE - TOP) / PLATE    # quanto o poste entra por metro de altura
LEG_R0, LEG_R1 = 0.12, 0.095   # raio do poste no pé e no topo
STONE_H = 0.14
GIRT_W, GIRT_H = 0.09, 0.13    # travessas (nuki)
# Borda da frente de cada piso (z): é onde o lance chega e onde a Nagi se pendura. Os lances ficam a
# prumo (uma parede de colisão inclinada para dentro prende quem pula contra ela), então a torre
# afina por trás deles: o lance 2 nasce rente à face e chega 15 cm à frente dela.
EDGE1, EDGE2, EDGE3 = 1.42, 1.2, 1.09
CAGE = 1.34                    # meia largura da base fechada (caixa a prumo) e do piso 1
LAD_IN = 0.04                  # eixo da escada atrás da face de fora da colisão dela
LAD_HALF = 0.18                # meia largura da escada
BALCONY = 0.85                 # quanto a sacada passa da borda do piso de cima (lugar para a Nagi ficar diante do lance)
DECK_HALF = 1.22               # meia largura da plataforma (em balanço dos lados e atrás)
RAIL_H = 0.7                   # guarda-corpo baixo
# Lances da escada: (y de baixo, y de cima, x embaixo, x em cima, z da borda); de lado acompanham o poste vizinho
# O topo de cada lance fica a uns 45 cm do poste: mais perto, o poste (que se inclina para dentro
# na altura da cabeça) não deixa a Nagi subir na borda. Entre o lance que chega e o que sai sobra,
# no meio da face, a passagem de dentro para a sacada.
FLIGHTS = [(0.0, L1, 0.72, 0.66, EDGE1), (L1, L2, -0.7, -0.66, EDGE2), (L2, DECK, 0.66, 0.62, EDGE3)]
BAL1_X = (-(BASE - LEAN * L1) - 0.14, 0.18)    # sacada 1: da ponta esquerda até antes do lance 1
BAL2_X = (-0.2, (BASE - LEAN * L2) + 0.14)     # sacada 2: de depois do lance 2 até a ponta direita
STRIP = 1.0                    # profundidade da faixa de piso do nível 2
RAIL_END_X = -0.05              # o guarda-corpo da frente vai da esquerda até aqui (o resto é a chegada da escada)


def off(y):
    """Distância do centro ao eixo dos postes na altura y."""
    return BASE - LEAN * y


def leg_r(y):
    return LEG_R0 + (LEG_R1 - LEG_R0) * y / PLATE


def col_hull(b, bottom, top):
    """Sólido de colisão convexo entre dois polígonos com o mesmo número de pontos (prisma inclinado, tronco)."""
    bottom, top = [Vector(p) for p in bottom], [Vector(p) for p in top]
    start = len(b.col.faces)
    c = sum(bottom + top, Vector()) / (2 * len(bottom))
    n = len(bottom)
    for i in range(n):
        j = (i + 1) % n
        pts = [bottom[i], bottom[j], top[j], top[i]]
        _emit(b.col, pts, [(0, 0)] * 4, sum(pts, Vector()) / 4 - c)
    _emit(b.col, top, [(0, 0)] * n, (0, 1, 0))
    _emit(b.col, bottom, [(0, 0)] * n, (0, -1, 0))
    b._solid(start)


def col_pyramid(b, x0, z0, x1, z1, y, apex):
    """Pirâmide de colisão de base retangular (6 triângulos)."""
    start = len(b.col.faces)
    base = [Vector((x0, y, z0)), Vector((x1, y, z0)), Vector((x1, y, z1)), Vector((x0, y, z1))]
    apex = Vector(apex)
    c = Vector(((x0 + x1) / 2, y, (z0 + z1) / 2))
    for i in range(4):
        p, q = base[i], base[(i + 1) % 4]
        _emit(b.col, [p, q, apex], [(0, 0)] * 3, (p + q) / 2 - c + Vector((0, 0.5, 0)))
    _emit(b.col, base, [(0, 0)] * 4, (0, -1, 0))
    b._solid(start)


def ring(c, r, n=8, axis='y'):
    """Pontos de um anel fechado (n + 1 pontos) em volta de `c`, no plano perpendicular a `axis`."""
    c = Vector(c)
    pts = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        u, v = r * math.cos(a), r * math.sin(a)
        pts.append(c + (Vector((u, 0, v)) if axis == 'y' else Vector((0, u, v)) if axis == 'x' else Vector((u, v, 0))))
    return pts


# =================== estrutura ===================
def leg(b, sx, sz):
    """Poste roliço inteiriço sobre uma pedra; colisão: prisma triangular fino e inclinado, com a quina para fora."""
    x, z = sx * BASE, sz * BASE
    AD.stone_base(b, x, z, 0.0, STONE_H, 0.3, 0.2, n=8)
    AD.column(b, S.DARK, x, z, STONE_H - 0.04, PLATE + 0.02, LEG_R0, LEG_R1, n=8, lean=(-sx * LEAN, -sz * LEAN))

    def tri(y):
        cx, cz = sx * off(y), sz * off(y)
        base = math.atan2(sz, sx)
        return [(cx + 0.11 * math.cos(base + a), y, cz + 0.11 * math.sin(base + a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]

    col_hull(b, tri(0.0), tri(PLATE))
    with b.details():
        # Cinta de ferro no pé, logo acima da pedra
        y = STONE_H + 0.05
        AD.lathe(b, S.BRONZE, x, z, [(leg_r(y) + 0.008, y), (leg_r(y) + 0.014, y + 0.02), (leg_r(y) + 0.008, y + 0.07)],
                 n=8, base=(-sx * LEAN, -sz * LEAN))


def node_lash(b, y):
    """Amarra de corda (duas voltas gordas) em cada poste, logo abaixo de um anel de travessas."""
    with b.details():
        for sx in (1, -1):
            for sz in (1, -1):
                r = leg_r(y) + 0.004
                AD.lathe(b, S.THATCH, sx * BASE, sz * BASE,
                         [(r, y - 0.09), (r + 0.02, y - 0.065), (r + 0.02, y - 0.025), (r, y)],
                         n=8, base=(-sx * LEAN, -sz * LEAN))


def girts(b, top, reach=None, wedges=True):
    """
    Anel de travessas com o topo em `top`, passando pelos postes: as pontas saem 16 cm e levam uma
    cunha. `reach`: pontas até essa distância do centro (o balanço da plataforma), sem cunha.
    """
    o = off(top - GIRT_H / 2)
    r = reach or o + 0.16
    w = GIRT_W / 2
    for s in (1, -1):
        b.box(S.DARK, (-r, top - GIRT_H, s * o - w), (r, top, s * o + w), along='x')
        b.box(S.DARK, (s * o - w, top - GIRT_H, -r), (s * o + w, top, r), along='z')
    node_lash(b, top - GIRT_H - 0.01)
    if reach or not wedges:
        return
    with b.details():
        ym = top - GIRT_H / 2
        d = o + leg_r(ym) + 0.03       # a cunha fica rente ao poste, atravessando a ponta da travessa
        for s in (1, -1):
            for u in (1, -1):
                b.box(S.WOOD, (u * d - 0.014, ym - 0.1, s * o - 0.022), (u * d + 0.014, ym + 0.12, s * o + 0.022))
                b.box(S.WOOD, (s * o - 0.022, ym - 0.1, u * d - 0.014), (s * o + 0.022, ym + 0.12, u * d + 0.014))


def lash(b, c, da, db, r=0.014):
    """Amarra de corda no cruzamento de duas varas (direções `da` e `db`), em X, uma volta em cada sentido."""
    c, da, db = Vector(c), Vector(da).normalized(), Vector(db).normalized()
    n = da.cross(db).normalized()
    cos_t = max(-0.99, min(0.99, da.dot(db)))
    side = 0.09 / math.sqrt(1 - cos_t * cos_t)
    half_a = side * math.cos(math.acos(cos_t) / 2)
    half_b = side * math.sin(math.acos(cos_t) / 2)
    bis_a, bis_b = (da + db).normalized(), (da - db).normalized()
    for e, reach in ((bis_a, half_a), (bis_b, half_b)):
        pts = []
        for i in range(9):
            t = 2 * math.pi * i / 8 + math.pi / 8
            cu, sn = math.cos(t), math.sin(t)
            pts.append(c + e * ((reach + 0.02) * math.copysign(abs(cu) ** 0.5, cu))
                       + n * (0.085 * math.copysign(abs(sn) ** 0.5, sn)))
        AD.rope(b, S.THATCH, pts, r, n=4)


def x_brace(b, y0, y1, face):
    """Cruzeta em X de duas varas roliças numa face ('+z', '-z', '+x' ou '-x'), amarrada no cruzamento."""
    s = 1 if face[0] == '+' else -1
    o0, o1 = off(y0), off(y1)
    t = o0 / (o0 + o1)
    ym, om = y0 + t * (y1 - y0), o0 + t * (o1 - o0)

    def P(u, y, depth):
        return (u, y, s * depth) if face[1] == 'z' else (s * depth, y, u)

    for k, (ua, ub) in enumerate(((-1, 1), (1, -1))):
        d = 0.07 * k - 0.035        # uma vara por fora da outra
        AD.rope(b, S.WOOD, [P(ua * (o0 - 0.02), y0, o0 + d), P(ub * (o1 - 0.02), y1, o1 + d)], 0.036, n=5)
    with b.details():
        dy, dn = y1 - y0, s * (o1 - o0)
        if face[1] == 'z':
            lash(b, (0, ym, s * om), (o0 + o1, dy, dn), (-(o0 + o1), dy, dn))
        else:
            lash(b, (s * om, ym, 0), (dn, dy, o0 + o1), (dn, dy, -(o0 + o1)))


def ladder(b, y0, y1, x0, x1, edge):
    """
    Um lance da escada de mão, de varas roliças, a prumo na face da frente. Colisão: prisma fino com
    a face plana para fora (em z = `edge`), do pé à borda do piso de cima: é contra ela que a Nagi
    empurra para subir.
    """
    def x(y):
        return x0 + (x1 - x0) * (y - y0) / (y1 - y0)

    def z(_y):
        return edge - LAD_IN

    top = y1 + 0.1
    for s in (1, -1):
        AD.rope(b, S.WOOD, [(x(y0) + s * LAD_HALF, y0, z(y0)), (x(top) + s * LAD_HALF, top, z(top))], 0.032, n=5, caps=True)
    n = round((y1 - y0 - 0.3) / 0.34)
    for k in range(n + 1):   # degraus fora do `_detail`: de longe a escada ainda é escada
        y = y0 + 0.3 + (y1 - y0 - 0.42) * k / n
        AD.rope(b, S.WOOD, [(x(y) - LAD_HALF - 0.05, y, z(y)), (x(y) + LAD_HALF + 0.05, y, z(y))], 0.02, n=4, caps=True)
    w = LAD_HALF + 0.02

    def tri(y):
        return [(x(y) - w, y, edge), (x(y) + w, y, edge), (x(y), y, edge - 0.12)]

    col_hull(b, tri(y0), tri(y1))
    with b.details():
        for s in (1, -1):
            # Amarra de corda no topo (na borda do piso) e sapata de ferro no pé
            dy = -0.05
            AD.rope(b, S.THATCH, ring((x(y1 + dy) + s * LAD_HALF, y1 + dy, z(y1 + dy)), 0.045, n=6), 0.014, n=4)
            cx, cz = x(y0 + 0.06) + s * LAD_HALF, z(y0 + 0.06)
            b.box(S.BRONZE, (cx - 0.042, y0 + 0.005, cz - 0.042), (cx + 0.042, y0 + 0.12, cz + 0.042), faces='xXzZY')
            # Gancho de ferro que prende o montante na travessa do piso de cima
            cx, cz = x(y1 - 0.2) + s * LAD_HALF, z(y1 - 0.2)
            b.box(S.BRONZE, (cx - 0.045, y1 - 0.24, cz - 0.1), (cx + 0.045, y1 - 0.2, cz + 0.045), faces='xXzZyY')


def balcony(b, y, x0, x1, zi, zo, thick=0.15):
    """
    Sacada de tábuas por fora da face da frente, na altura `y`: é de onde a Nagi alcança o lance
    seguinte. Barrotes em balanço e mãos-francesas roliças que descem até uma vara da face.
    """
    b.box(S.WOOD, (x0, y - 0.06, zi), (x1, y, zo), along='x')
    b.box(S.DARK, (x0 - 0.02, y - 0.1, zo), (x1 + 0.02, y + 0.005, zo + 0.03), along='x')   # tábua de borda
    b.col_box((x0, y - thick, zi - 0.05), (x1, y, zo))
    ledger = y - 0.62
    oz = off(ledger)
    AD.rope(b, S.WOOD, [(-oz, ledger, oz + 0.05), (oz, ledger, oz + 0.05)], 0.04, n=5)   # vara onde as mãos-francesas apoiam
    xs = [x0 + 0.1, (x0 + x1) / 2, x1 - 0.1]
    for x in xs:
        b.box(S.DARK, (x - 0.04, y - 0.18, off(y) - 0.25), (x + 0.04, y - 0.06, zo - 0.02), along='z', faces='xXyzZ')
        AD.rope(b, S.WOOD, [(x, ledger, oz + 0.07), (x, y - 0.17, zo - 0.2)], 0.03, n=5)
    with b.details():
        for x in xs:   # amarra no pé de cada mão-francesa
            AD.rope(b, S.THATCH, ring((x, ledger, oz + 0.06), 0.054, n=6, axis='x'), 0.013, n=4)


def railing(b, runs, posts, y):
    """Guarda-corpo baixo: pilaretes roliços, corrimão chanfrado e uma vara no meio; colisão por trecho (8 triângulos)."""
    for x, z in posts:
        AD.column(b, S.DARK, x, z, y, y + RAIL_H + 0.06, 0.045, n=6)
    for (ax, az), (bx, bz) in runs:
        AD.chamfer_beam(b, S.DARK, (ax, y + RAIL_H, az), (bx, y + RAIL_H, bz), 0.08, 0.06)
        AD.rope(b, S.WOOD, [(ax, y + RAIL_H * 0.5, az), (bx, y + RAIL_H * 0.5, bz)], 0.024, n=5)
        nx, nz = (bz - az), -(bx - ax)
        k = 0.06 / math.hypot(nx, nz) * (1 if nx * (ax + bx) + nz * (az + bz) > 0 else -1)
        nx, nz = nx * k, nz * k   # 6 cm para fora da plataforma; a face plana fica para dentro
        b.col_prism([(ax - nx, az - nz), (bx - nx, bz - nz), ((ax + bx) / 2 + nx, (az + bz) / 2 + nz)], y, y + RAIL_H)
    with b.details():
        for x, z in posts:   # amarra de corda do corrimão em cada pilarete
            AD.rope(b, S.THATCH, ring((x, y + RAIL_H - 0.06, z), 0.055, n=6), 0.011, n=4)


# =================== miúdos ===================
def bucket(b, x, y_top, z):
    """Balde de incêndio de aduelas, com aros e alça, pendurado por uma corda que vai até `y_top`."""
    y1 = y_top - 0.3     # boca do balde
    y0 = y1 - 0.27
    AD.lathe(b, S.WOOD, x, z, [(0.105, y0), (0.135, y1)], n=8, caps='yY')
    b.box(S.DARK, (x - 0.15, y1 + 0.1, z - 0.02), (x + 0.15, y1 + 0.135, z + 0.02), along='x')   # alça: travessa
    for s in (1, -1):
        b.box(S.DARK, (x + s * 0.13 - 0.018, y1 - 0.02, z - 0.02), (x + s * 0.13 + 0.018, y1 + 0.1, z + 0.02), faces='xXzZ')
    with b.details():
        for yy, r in ((y0 + 0.04, 0.112), (y1 - 0.05, 0.133)):
            AD.lathe(b, S.BRONZE, x, z, [(r, yy), (r + 0.008, yy + 0.012), (r + 0.003, yy + 0.03)], n=8)
        AD.rope(b, S.THATCH, [(x, y1 + 0.13, z), (x, y_top, z)], 0.012, n=4)


def fire_hook(b, x, y_bar, z, length=1.5):
    """Gancho de incêndio (tobiguchi): vara com bico de ferro, pendurada pelo bico na vara `y_bar`."""
    AD.rope(b, S.WOOD, [(x, y_bar - length, z + 0.05), (x, y_bar - 0.02, z + 0.05)], 0.02, n=5, caps=True)
    with b.details():
        AD.rope(b, S.BRONZE, [(x, y_bar - 0.12, z + 0.05), (x, y_bar + 0.03, z + 0.05), (x, y_bar + 0.055, z),
                              (x, y_bar + 0.02, z - 0.07), (x, y_bar - 0.06, z - 0.1)], [0.024, 0.022, 0.018, 0.014, 0.004], n=4)


def tools(b):
    """Baldes, ganchos de incêndio e um rolo de corda numa vara pendurada sob o piso 1, dentro da base fechada."""
    y, z = 1.95, -0.3
    AD.rope(b, S.BAMBOO, [(-1.02, y, z), (1.02, y, z)], 0.028, n=6, caps=True)
    for x in (-0.9, 0.9):
        AD.rope(b, S.THATCH, [(x, y, z), (x, L1 - 0.08, z)], 0.013, n=4)
        with b.details():
            AD.rope(b, S.THATCH, ring((x, y, z), 0.04, axis='x'), 0.011, n=4)
    for x in (-0.62, -0.42, -0.22):
        fire_hook(b, x, y, z)
    for x in (0.2, 0.55):
        bucket(b, x, y, z)
    # Rolo de corda
    AD.rope(b, S.THATCH, ring((-0.02, y - 0.2, z), 0.16, n=8, axis='z'), 0.03, n=4)
    with b.details():
        AD.rope(b, S.THATCH, ring((-0.02, y - 0.24, z + 0.03), 0.14, n=8, axis='z'), 0.026, n=4)
        AD.rope(b, S.THATCH, ring((-0.02, y - 0.03, z), 0.05, axis='x'), 0.012, n=4)


def plaque(b):
    """
    Plaqueta de madeira presa na frente do poste dianteiro esquerdo, com telhadinho de ripa e três
    pinceladas inventadas (não é escrita de verdade).
    """
    y0, y1 = 1.12, 1.9
    ym = (y0 + y1) / 2
    x = -off(ym)
    z = off(ym) + leg_r(ym) + 0.012
    b.box(S.WOOD, (x - 0.1, y0, z), (x + 0.1, y1, z + 0.025), along='y', faces='xXyYZ')
    b.box(S.DARK, (x - 0.14, y1, z - 0.02), (x + 0.14, y1 + 0.035, z + 0.07), along='x')
    zs = z + 0.029

    def stroke(x0, ya, x1, yb, w0, w1):
        ux, uy = x1 - x0, yb - ya
        ln = math.hypot(ux, uy)
        px, py = -uy / ln, ux / ln
        b.quad(S.DARK, [(x + x0 - px * w0, ya - py * w0, zs), (x + x1 - px * w1, yb - py * w1, zs),
                        (x + x1 + px * w1, yb + py * w1, zs), (x + x0 + px * w0, ya + py * w0, zs)], out=(0, 0, 1))

    with b.details():
        cy = y1 - 0.15                      # uma bola cheia no alto...
        disc = [(x + 0.05 * math.cos(2 * math.pi * k / 8), cy + 0.05 * math.sin(2 * math.pi * k / 8), zs) for k in range(8)]
        for k in range(8):
            b.quad(S.DARK, [(x, cy, zs), disc[k], disc[(k + 1) % 8]], out=(0, 0, 1))
        stroke(-0.03, y1 - 0.27, -0.04, y1 - 0.6, 0.012, 0.018)    # ...e três pinceladas soltas embaixo
        stroke(0.035, y1 - 0.3, 0.03, y1 - 0.46, 0.013, 0.009)
        stroke(0.01, y1 - 0.56, 0.06, y1 - 0.66, 0.015, 0.008)
        for yy in (y0 + 0.07, y1 - 0.05):   # cravos de ferro
            b.box(S.BRONZE, (x - 0.012, yy - 0.012, z + 0.025), (x + 0.012, yy + 0.012, z + 0.034), faces='xXyYZ')
        for yy in (y0 + 0.16, y1 - 0.2):    # corda que segura a plaqueta no poste
            AD.rope(b, S.THATCH, ring((x, yy, off(yy)), leg_r(yy) + 0.03, n=8), 0.011, n=4)


def alarm_bell(b):
    """Sino de alarme (hanshō) de bronze pendurado na trave, sob o forro, com o martelinho ao lado."""
    yb = PLATE - 0.23
    b.box(S.DARK, (-off(PLATE), PLATE - 0.17, -0.05), (off(PLATE), PLATE - 0.03, 0.05), along='x', faces='zZy')
    AD.lathe(b, S.BRONZE, 0, 0,
             [(0.0, yb), (0.035, yb - 0.005), (0.06, yb - 0.03), (0.1, yb - 0.06), (0.115, yb - 0.16),
              (0.12, yb - 0.26), (0.135, yb - 0.3), (0.135, yb - 0.32), (0.11, yb - 0.32)], n=10, sharp=(3, 6, 7))
    with b.details():
        b.box(S.BRONZE, (-0.012, yb - 0.01, -0.012), (0.012, PLATE - 0.17, 0.012), faces='xXzZ')
        for yy in (yb - 0.11, yb - 0.21):                # cintas em relevo
            AD.lathe(b, S.BRONZE, 0, 0, [(0.112, yy), (0.126, yy + 0.008), (0.126, yy + 0.022), (0.112, yy + 0.03)],
                     n=10, sharp=(1, 2))
        AD.rope(b, S.THATCH, ring((0, PLATE - 0.1, 0), 0.085, axis='x'), 0.012, n=4)   # corda do sino na trave
        # Martelinho de madeira, pendurado por um cordão ao lado do sino
        mx, mz = 0.24, 0.0
        b.box(S.THATCH, (mx - 0.006, yb - 0.02, mz - 0.006), (mx + 0.006, PLATE - 0.17, mz + 0.006), faces='xXzZ')
        AD.rope(b, S.WOOD, [(mx, yb - 0.02, mz), (mx, yb - 0.26, mz)], 0.016, n=5, caps=True)
        AD.rope(b, S.DARK, [(mx - 0.075, yb - 0.29, mz), (mx + 0.075, yb - 0.29, mz)], 0.04, n=6, caps=True)


def build_tower():
    b = Building('fire-tower')

    # --- estrutura: postes e anéis de travessas ---
    for sx in (1, -1):
        for sz in (1, -1):
            leg(b, sx, sz)
    floor1, floor2, floor3 = L1 - 0.07, L2 - 0.07, DECK - 0.07   # face de baixo das tábuas
    girts(b, 0.5)
    girts(b, floor1)
    girts(b, floor2)
    girts(b, floor3, reach=DECK_HALF)
    girts(b, PLATE, wedges=False)

    # --- cruzetas: a base fecha nas quatro faces; acima dela a face da frente fica livre ---
    for face in ('+z', '-z', '+x', '-x'):
        x_brace(b, 0.5, floor1 - GIRT_H, face)
    for face in ('-z', '+x', '-x'):
        x_brace(b, L1 + 0.02, floor2 - GIRT_H, face)
        x_brace(b, L2 + 0.02, floor3 - GIRT_H, face)

    # --- base fechada + piso 1 (o topo do tronco é o piso) ---
    b.col_box((-CAGE, 0.0, -CAGE), (CAGE, L1, EDGE1))
    b.box(S.WOOD, (-CAGE, floor1, -CAGE), (CAGE, L1, EDGE1), along='x')
    b.box(S.DARK, (-CAGE - 0.02, floor1 - 0.04, EDGE1), (CAGE + 0.02, L1 + 0.005, EDGE1 + 0.03), along='x')   # tábua de borda
    tools(b)
    plaque(b)

    # --- sacada 1 e os lances 1 e 2 ---
    balcony(b, L1, *BAL1_X, EDGE1 + 0.03, EDGE2 + BALCONY)
    ladder(b, *FLIGHTS[0])
    ladder(b, *FLIGHTS[1])

    # --- piso 2: faixa da frente, por dentro, e a sacada 2 ---
    o = off(L2) + 0.06
    z1 = EDGE2
    b.box(S.WOOD, (-o, floor2, z1 - STRIP), (o, L2, z1), along='x')
    b.box(S.DARK, (-o, floor2 - 0.12, z1 - STRIP - 0.03), (o, L2 + 0.005, z1 - STRIP + 0.05), along='x')   # barrote da borda de trás
    b.col_box((-o, L2 - 0.15, z1 - STRIP), (o, L2, z1))
    balcony(b, L2, *BAL2_X, EDGE2, EDGE3 + BALCONY)
    ladder(b, *FLIGHTS[2])

    # --- plataforma: em balanço dos lados e atrás; na frente termina na borda onde a escada chega ---
    h, zf = DECK_HALF, EDGE3
    b.box(S.WOOD, (-h, floor3, -h), (h, DECK, zf), along='x')
    e = h + 0.03
    for lo, hi, along in (((-e, floor3 - 0.05, -e), (-h, DECK + 0.005, zf), 'z'), ((h, floor3 - 0.05, -e), (e, DECK + 0.005, zf), 'z'),
                          ((-e, floor3 - 0.05, -e), (e, DECK + 0.005, -h), 'x')):
        b.box(S.DARK, lo, hi, along=along)
    b.col_box((-h, DECK - 0.15, -h), (h, DECK, zf))
    for sx in (1, -1):       # escoras roliças do balanço, dos postes às pontas das travessas
        for sz in (1, -1):
            y0 = floor3 - 0.7
            o0, o1 = off(y0), off(floor3 - GIRT_H)
            AD.rope(b, S.WOOD, [(sx * o0, y0, sz * o0), (sx * (h - 0.06), floor3 - GIRT_H, sz * o1)], 0.03, n=5)
            if sz < 0:
                AD.rope(b, S.WOOD, [(sx * o0, y0, sz * o0), (sx * o1, floor3 - GIRT_H, sz * (h - 0.06))], 0.03, n=5)
    r, rf = h - 0.06, zf - 0.06
    railing(b, y=DECK,
            runs=[((-r, -r), (-r, rf)), ((-r, -r), (r, -r)), ((r, -r), (r, rf)), ((-r, rf), (RAIL_END_X, rf))],
            posts=[(-r, -r), (-r, 0), (-r, rf), (0, -r), (r, -r), (r, 0), (r, rf), (-0.6, rf), (RAIL_END_X, rf)])

    # --- telhadinho de lascas em quatro águas, com as pontas do beiral levantadas ---
    p = off(PLATE)
    b.quad(S.WOOD, [(-p, PLATE - 0.02, -p), (p, PLATE - 0.02, -p), (p, PLATE - 0.02, p), (-p, PLATE - 0.02, p)],
           out=(0, -1, 0))   # forro: de baixo não se vê o céu
    roof = b.roof((-p, -p, p, p), PLATE, S.ROOF_SHINGLE, hip=1.0, pitch=math.radians(32), overhang=0.45,
                  thickness=0.12, lift=0.14, col=False, detail=True)
    e, top = roof['half'][0], roof['ridge_y']
    # Espigões: uma vara fina em cada quina, acompanhando a curva das águas (as do kit são grossas demais aqui)
    sag, lift, tw = S.ROOF_SHINGLE['sag'], 0.14, 0.45 / e
    rise = math.tan(math.radians(32)) * e
    for sx in (1, -1):
        for sz in (1, -1):
            pts = []
            for t in (-0.04, tw / 2, tw, (tw + 1) / 2, 0.97):
                y = roof['eave_y'] + rise * ((1 - sag) * t + sag * t * t) + lift * max(0.0, 1 - t / tw) ** 2
                pts.append((sx * e * (1 - t), y + 0.03, sz * e * (1 - t)))
            AD.rope(b, S.DARK, pts, 0.045, n=5, caps=True)
    col_pyramid(b, -e, -e, e, e, roof['eave_y'], (0, top, 0))
    # Ponta: tampa de madeira e a agulha de bronze
    AD.lathe(b, S.DARK, 0, 0, [(0.17, top - 0.1), (0.15, top + 0.02), (0.07, top + 0.08)], n=8, caps='y')
    AD.lathe(b, S.BRONZE, 0, 0, [(0.06, top + 0.07), (0.075, top + 0.1), (0.04, top + 0.14), (0.028, top + 0.22), (0.0, top + 0.31)],
             n=6, sharp=(1,))
    alarm_bell(b)
    return b


# =================== espantalho ===================
def build_scarecrow():
    b = Building('scarecrow')
    arm_y = 1.38
    AD.column(b, S.BAMBOO, 0, 0, 0.0, 1.72, 0.032, 0.026, n=6)
    AD.rope(b, S.BAMBOO, [(-0.8, arm_y - 0.03, 0.035), (0.8, arm_y + 0.03, 0.035)], 0.024, n=6, caps=True)
    b.col_box((-0.07, 0.0, -0.07), (0.07, 1.8, 0.07))

    def shell(levels, n=10, jag=0.0, mat=S.THATCH):
        """Casca de anéis elípticos [(y, rx, rz), ...] de cima para baixo; `jag`: barra desfiada no último anel."""
        P, UV, dist = [], [], 0.0
        for i, (y, rx, rz) in enumerate(levels):
            if i:
                dist += math.hypot(y - levels[i - 1][0], rx - levels[i - 1][1])
            last = i == len(levels) - 1
            P.append([(rx * math.sin(2 * math.pi * j / n), y - (jag * (j % 2) if last else 0.0),
                       rz * math.cos(2 * math.pi * j / n)) for j in range(n)])
            UV.append([(2 * math.pi * levels[-1][1] * j / n / S.TILE_M, dist / S.TILE_M) for j in range(n + 1)])
        AD.grid(b, mat, P, UV, smooth=False, closed=True, inside=(0, levels[0][0] - 0.05, 0))

    # Casaco de palha (mino): a capa dos ombros por cima da saia, as duas com a barra desfiada
    shell([(1.0, 0.2, 0.15), (0.72, 0.3, 0.24), (0.5, 0.36, 0.3)], jag=0.09)
    shell([(1.47, 0.07, 0.07), (1.4, 0.3, 0.13), (1.22, 0.47, 0.2), (0.96, 0.56, 0.26)], jag=0.1)
    for s in (1, -1):   # mangas: feixes de palha nos braços, abrindo nas pontas como vassoura
        y = arm_y + s * 0.02
        AD.rope(b, S.THATCH, [(s * 0.4, y - 0.02, 0.035), (s * 0.62, y - 0.01, 0.035), (s * 0.7, y, 0.035), (s * 0.92, y - 0.03, 0.035)],
                [0.11, 0.07, 0.045, 0.085], n=6, caps=True)
    # Cabeça: saco de pano amarrado no pescoço, com dois olhos e a boca pintados
    AD.lathe(b, S.PLASTER, 0, 0, [(0.05, 1.45), (0.115, 1.5), (0.128, 1.57), (0.11, 1.65), (0.04, 1.7)], n=8)
    # Chapéu cônico de palha (kasa), com o lado de baixo
    rim = [(0.37 * math.sin(2 * math.pi * j / 10), 1.66, 0.37 * math.cos(2 * math.pi * j / 10)) for j in range(10)]
    AD.lathe(b, S.THATCH, 0, 0, [(0.37, 1.66), (0.19, 1.775), (0.0, 1.88)], n=10, turn=0.0)
    for j in range(10):
        b.quad(S.THATCH, [rim[j], rim[(j + 1) % 10], (0, 1.8, 0)], out=(0, -1, 0))
    with b.details():
        zf = 0.124
        for s in (1, -1):   # olhos: dois traços caídos
            b.quad(S.DARK, [(s * 0.03, 1.585, zf), (s * 0.075, 1.6, zf - 0.012), (s * 0.075, 1.622, zf - 0.012), (s * 0.03, 1.605, zf)],
                   out=(0, 0, 1))
        b.quad(S.DARK, [(-0.045, 1.525, zf - 0.004), (0.04, 1.515, zf - 0.004), (0.04, 1.532, zf - 0.004), (-0.045, 1.54, zf - 0.004)],
               out=(0, 0, 1))
        AD.rope(b, S.THATCH, ring((0, 1.465, 0), 0.075, n=8), 0.014, n=4)                 # nó do pescoço
        # Cinto de corda por cima da capa e amarra da cruz
        AD.rope(b, S.THATCH, [(0.5 * 0.52 * math.sin(a) * 2, 1.1 - 0.02 * math.cos(a), 0.25 * math.cos(a))
                              for a in (2 * math.pi * k / 10 for k in range(11))], 0.016, n=4)
        AD.rope(b, S.THATCH, ring((0, 0.3, 0), 0.04, n=6), 0.011, n=4)
        AD.rope(b, S.THATCH, ring((0, 0.33, 0), 0.04, n=6), 0.011, n=4)
        for yy in (0.12, 0.42):   # nós do bambu no poste
            AD.lathe(b, S.BAMBOO, 0, 0, [(0.032, yy - 0.008), (0.037, yy), (0.032, yy + 0.008)], n=6)
        AD.lathe(b, S.DARK, 0, 0, [(0.03, 1.86), (0.04, 1.88), (0.0, 1.9)], n=6)          # nó do alto do chapéu
    return b


def placed(pieces, i, gap=2.0):
    """Origem da peça `i` no espaço da primeira, como o `finish` arruma as peças lado a lado (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


if __name__ == '__main__':
    pieces = [build_tower(), build_scarecrow()]
    crow = placed(pieces, 1)
    CLOSE = [
        ('top', dict(az=25, el=6, center=(0.0, 9.0, 0.6), size=4.4)),
        ('mid', dict(az=30, el=10, center=(0.0, 4.4, 1.2), size=5.2)),
        ('base', dict(az=20, el=8, center=(0.0, 1.4, 1.3), size=4.2)),
        ('back', dict(az=200, el=10, center=(0.0, 1.5, -1.0), size=4.2)),
        ('scarecrow', dict(az=20, el=8, center=tuple(crow + Vector((0, 1.0, 0))), size=2.6)),
    ]
    finish(pieces, name='fire-tower', budget=8000, closeups=CLOSE)
