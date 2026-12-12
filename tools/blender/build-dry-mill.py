"""
Moinho seco de Iwane (karasuisha): o moinho de pedra parado desde que o rio secou. Uma peça só:

  dry-mill  casa robusta de 3 x 2,5 ken (5,5 x 4,6 m de paredes) sobre um embasamento alto de pedra
            seca (1,3 m, fiadas de lascas claras sem argamassa, com as pedras de capa por cima), e o
            corpo de tábuas desbotadas pelo sol em cima dele. Telhado de tábuas de duas águas, com a
            cumeeira ao longo de x, e varas deitadas segurando pedras soltas (ishi-okiyane). Na
            frente (+z), a porta de correr de tábuas aberta, empurrada para a direita, o degrau de
            pedra, uma mó velha rachada encostada na base e os sacos de palha (kamasu) vazios,
            jogados no chão e pendurados na parede.
            No lado direito (+x), a roda d'água grande (4 m de diâmetro), de pé numa calha de
            tábuas secas e rachadas que corre ao longo da casa, com poeira no lugar da água: pás
            quebradas e faltando, um raio partido. O eixo entra na parede por um mancal de granito
            e apoia, do lado de fora, num pilar de pedra seca.
            Dentro (o chão é de terra batida), a roda dentada de pinos no eixo, a lanterna (pinhão
            de varetas) no eixo de pé, e as duas mós de granito sobre o estrado, com a tremonha.

Kit 2 (detalhado): pedras de capa irregulares, pilares chanfrados, mata-juntas, janelas de ripas,
caibros e ripas do telhado, pedras e varas, cintas de ferro do cubo, pinos da roda dentada, tábuas
rachadas e faltando na calha, montes de poeira.

Jogo: a Nagi entra pela porta (vão livre de 1,2 x 2,3 m) e anda pela sala; as paredes de pedra e
tábua seguram por dentro e por fora (colisão oca, uma caixa por parede). As mós e a engrenagem são
um bloco sólido. A aba de colisão do beiral fica a ~2,8 m do chão (o teto da sala, por dentro, a
~2,4 m): do chão ela se pendura no beiral da frente ou dos fundos, sobe e anda até a cumeeira. A
roda é sólida (duas caixas em cruz); a calha é um corredor de 0,9 m entre a casa e a tábua de fora,
e quem anda por ele para na roda. A roda desce 0,5 m abaixo da poeira (peça `sunk`).

Rodar:  blender -b -P tools/blender/build-dry-mill.py   (ou: npm run assets:build -- dry-mill)
Gera:   assets-src/dry-mill.blend, frontend/public/assets/models/dry-mill.glb,
        docs/previews/dry-mill.png (e os closes dry-mill-*.png)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = 8000

# ---------- casa ----------
X1, Z1 = 2.75, 2.3          # linha das paredes de tábua (meia largura, meia profundidade)
SOCLE = 1.3                 # topo do embasamento de pedra seca
SOC_OUT = 0.15              # quanto a pedra passa da tábua por fora
SOC_IN = 0.32               # e por dentro (a prateleira de pedra da sala)
XO, ZO = X1 + SOC_OUT, Z1 + SOC_OUT     # face de fora da pedra
XI, ZI = X1 - SOC_IN, Z1 - SOC_IN       # face de dentro da pedra
PLATE = 2.85                # topo das paredes: aba de colisão do beiral a ~2,83 m
POST = 0.18
ROOF = dict(S.ROOF_BOARD, pitch=math.radians(25), overhang=0.75, verge=0.4, thickness=0.12, ridge=(0.26, 0.14))
OVER = ROOF['overhang']
# Porta (na frente, à esquerda do meio): vão na pedra, ombreiras de madeira dentro dele
DOOR = (-0.6, 0.9)          # vão na pedra (x): as mós aparecem pela porta aberta
JAMB = 0.14                 # ombreira: o vão livre fica com 1,22 m
HEAD = 2.34                 # face de baixo da verga (a aba de colisão do telhado começa a ~2,38 m)
BACK_X = [-X1, -X1 / 3, X1 / 3, X1]
SIDE_Z = [-Z1, 0.0, Z1]
FRONT_MID = -1.65           # pilar do meio do pano da esquerda da frente

# ---------- roda ----------
WR = 2.0                    # raio (4 m de diâmetro)
WY = 1.5                    # eixo: a roda desce 0,5 m abaixo da poeira da calha
WZ = -0.3
WX0, WX1 = 3.35, 3.95       # faces de dentro e de fora da roda
RIM_IN, RIM_T, RIM_N = 1.8, 0.075, 24
BLADES, BLADE_IN = 20, 1.5
MISSING = {2, 7, 8, 15}     # pás que caíram
BROKEN = {4: 1.78, 11: 1.66, 18: 1.84}   # pás partidas: até onde ainda vão (raio)
SPOKES = 8
HUB_R, AXLE_R = 0.27, 0.13
AXLE_END = 4.88

# ---------- calha seca ----------
TZ = (-ZO, ZO)              # comprimento da calha (z): do canto de trás ao da frente da casa
TIN = (3.17, 3.25)          # tábua de dentro (x)
TOUT = (4.15, 4.23)         # tábua de fora
TH = 0.6                    # altura das tábuas
DUST = 0.05                 # nível da poeira no fundo
PIER = (4.23, 4.75)         # pilar de pedra seca do mancal de fora (x)
PIER_TOP = WY - AXLE_R - 0.08

# ---------- máquina (dentro) ----------
SHAFT_X = 0.75              # eixo de pé das mós (o eixo da roda atravessa a sala até a roda dentada)
PIT_X = (1.04, 1.16)        # roda dentada de pinos no eixo da roda
PIT_R = 0.5
HURST = (0.22, 1.32)        # estrado das mós (x)
HURST_Y = 0.35

WATER_UV = (0.31, 0.47)


# =================== auxiliares ===================
def drum(b, mat, c0, c1, r0, r1=None, sides=8, cap0=None, cap1=None):
    """Tronco de prisma regular de `c0` a `c1` (qualquer direção); cap0/cap1: material das tampas."""
    r1 = r0 if r1 is None else r1
    c0, c1 = Vector(c0), Vector(c1)
    axis = (c1 - c0).normalized()
    u = axis.cross(UP)
    if u.length < 1e-4:
        u = Vector((1, 0, 0))
    u.normalize()
    w = axis.cross(u)
    k = 1 / math.cos(math.pi / sides)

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


def lump(b, mat, x, z, r, h, rng, base_y, n=5, squash=1.0):
    """
    Pedra solta: tronco irregular de `n` lados, com a base acompanhando `base_y(x, z)` (o chão, a
    água do telhado) e o topo achatado. Arestas vivas, como pedra lascada.
    """
    rot = rng.random() * 2 * math.pi
    jit = [0.75 + 0.45 * rng.random() for _ in range(n)]
    rings = []
    for k_r, k_h in ((0.85, 0.0), (1.0, 0.45), (0.55, 1.0)):
        ring = []
        for j in range(n):
            a = rot + 2 * math.pi * j / n
            px = x + math.cos(a) * r * k_r * jit[j]
            pz = z + math.sin(a) * r * k_r * jit[j] * squash
            ring.append(Vector((px, base_y(px, pz) - 0.03 + h * k_h, pz)))
        rings.append(ring)
    c = Vector((x, base_y(x, z) + h * 0.4, z))
    for lo, hi in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            mid = (lo[j] + lo[k] + hi[j] + hi[k]) / 4
            b.quad(mat, [lo[j], lo[k], hi[k], hi[j]], out=mid - c)
    b.quad(mat, rings[-1], out=(0, 1, 0))


def wpt(angle, r, x, side=0.0):
    """Ponto no plano da roda: ângulo a partir da frente (+z) subindo, raio e desvio de lado."""
    s, c = math.sin(angle), math.cos(angle)
    return Vector((x, WY + r * s + side * c, WZ + r * c - side * s))


def rim(b, xa, xb):
    """Aro: anel liso por fora e por dentro, com os dois lados planos."""
    step = 2 * math.pi / RIM_N
    angles = [i * step for i in range(RIM_N)]
    for r, sign in ((WR, 1), (RIM_IN, -1)):
        P = [[wpt(a, r, x) for a in angles] for x in (xa, xb)]
        arc = r * step / T
        UV = [[(x / T, j * arc) for j in range(RIM_N + 1)] for x in (xa, xb)]
        mid = (P[0][0] + P[0][1] + P[1][0]) / 3
        center = Vector((mid.x, WY, WZ))
        inside = center if sign > 0 else mid + (mid - center) * 4
        AD.grid(b, S.WOOD, P, UV, smooth=True, closed=True, inside=inside)
    arc = (RIM_IN + WR) / 2 * step / T
    for x, out in ((xa, (-1, 0, 0)), (xb, (1, 0, 0))):
        for i, a0 in enumerate(angles):
            a1 = a0 + step
            b.quad(S.WOOD, [wpt(a0, RIM_IN, x), wpt(a0, WR, x), wpt(a1, WR, x), wpt(a1, RIM_IN, x)],
                   [(RIM_IN / T, i * arc), (WR / T, i * arc), (WR / T, (i + 1) * arc), (RIM_IN / T, (i + 1) * arc)],
                   out=out)


def blade(b, mat, angle, r0, r1, xa, xb, half, faces='uUE', skew=0.0):
    """Tábua no plano da roda, do raio r0 ao r1, entre xa e xb. `skew`: a ponta de fora torta (pá partida)."""
    def p(r, side, x):
        extra = skew * (x - xa) / max(xb - xa, 1e-6) if r == r1 else 0.0
        return wpt(angle, r + extra, x, side * half)

    s, c = math.sin(angle), math.cos(angle)
    for key, x, out in (('x', xa, (-1, 0, 0)), ('X', xb, (1, 0, 0))):
        if key in faces:
            b.quad(mat, [p(r0, -1, x), p(r0, 1, x), p(r1, 1, x), p(r1, -1, x)], out=out)
    for key, side in (('u', -1), ('U', 1)):
        if key in faces:
            b.quad(mat, [p(r0, side, xa), p(r0, side, xb), p(r1, side, xb), p(r1, side, xa)],
                   [(r0 / T, xa / T), (r0 / T, xb / T), (r1 / T, xb / T), (r1 / T, xa / T)], out=(0, side * c, -side * s))
    if 'E' in faces:
        b.quad(mat, [p(r1, -1, xa), p(r1, 1, xa), p(r1, 1, xb), p(r1, -1, xb)], out=(0, s, c))


def roof_y(info, z):
    """Topo da água do telhado (tábuas, sem curva) na distância |z| da cumeeira."""
    ez = Z1 + OVER
    return info['eave_y'] + (ez - abs(z)) * math.tan(ROOF['pitch'])


# =================== embasamento de pedra seca ===================
def socle(b, rng):
    """
    Embasamento de pedra seca: quatro panos grossos (0,47 m) com o vão da porta, a face de fora
    passando 0,15 m da tábua e a de dentro virando prateleira na sala. Por cima, as pedras de capa
    irregulares (dos dois lados da tábua), e cunhas de pedra nas quinas.
    """
    D = S.DRYSTONE
    b.box(D, (-XO, 0, -ZO), (-XI, SOCLE, ZO), along='y', faces='xXzZY')            # esquerda
    b.box(D, (XI, 0, -ZO), (XO, SOCLE, ZO), along='y', faces='xXzZY')              # direita
    b.box(D, (-XI, 0, -ZO), (XI, SOCLE, -ZI), along='y', faces='zZY')              # fundos
    b.box(D, (-XI, 0, ZI), (DOOR[0], SOCLE, ZO), along='y', faces='XzZY')          # frente, esquerda
    b.box(D, (DOOR[1], 0, ZI), (XI, SOCLE, ZO), along='y', faces='xzZY')           # frente, direita

    with b.details():
        # Pedras de capa: lajes de comprimento e altura variados, numa faixa de fora (da tábua à
        # borda) e noutra de dentro (a prateleira)
        def course(a, c, w_out, w_in):
            """Faixa de lajes do ponto de planta `a` ao `c` (sentido horário visto de cima)."""
            a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
            L = (c3 - a3).length
            t = (c3 - a3) / L
            n_out = Vector((t.z, 0, -t.x))       # para fora (a planta corre em sentido horário)
            u = 0.0
            while u < L - 0.05:
                ln = min(L - u, 0.35 + 0.3 * rng.random())
                h = 0.04 + 0.05 * rng.random()
                p, q = a3 + t * (u + 0.01), a3 + t * (u + ln - 0.01)
                for d0, d1 in ((0.04, w_out), (-w_in, -0.06)):
                    if d1 - d0 < 0.05:
                        continue
                    pts = [p + n_out * d0, q + n_out * d0, q + n_out * d1, p + n_out * d1]
                    lo = Vector((min(v.x for v in pts), SOCLE - 0.02, min(v.z for v in pts)))
                    hi = Vector((max(v.x for v in pts), SOCLE + h, max(v.z for v in pts)))
                    b.box(D, lo, hi, along='y', faces='xXzZY')
                u += ln
        course((-X1, -Z1), (X1, -Z1), SOC_OUT + 0.02, SOC_IN)
        course((X1, -Z1), (X1, Z1), SOC_OUT + 0.02, SOC_IN)
        course((X1, Z1), (DOOR[1], Z1), SOC_OUT + 0.02, SOC_IN)
        course((DOOR[0], Z1), (-X1, Z1), SOC_OUT + 0.02, SOC_IN)
        course((-X1, Z1), (-X1, -Z1), SOC_OUT + 0.02, SOC_IN)
        # Pedras de quina (cunhais) maiores, salientes 2 cm, alternando de lado a cada fiada
        for sx, sz in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            for k, (y0, y1) in enumerate(((0.0, 0.42), (0.42, 0.86), (0.86, SOCLE - 0.02))):
                lx, lz = (0.62, 0.36) if k % 2 == 0 else (0.36, 0.62)
                x0, x1 = sorted((sx * (XO + 0.02), sx * (XO - lx)))
                z0, z1 = sorted((sz * (ZO + 0.02), sz * (ZO - lz)))
                b.box(D, (x0, y0 + 0.01, z0), (x1, y1 - 0.01, z1), along='y', faces='xXzZyY')
        # Ombreiras de pedra da porta: blocos grandes nas duas faces do vão
        for x, sgn in ((DOOR[0], 1), (DOOR[1], -1)):
            for k, (y0, y1) in enumerate(((0.0, 0.48), (0.48, 0.92), (0.92, SOCLE - 0.02))):
                d = 0.24 if k % 2 == 0 else 0.14
                xa, xb = sorted((x, x - sgn * d))
                b.box(D, (xa, y0 + 0.01, ZO - 0.001), (xb, y1 - 0.01, ZO + 0.02), along='y', faces='xXZyY')


# =================== corpo de tábua ===================
def plank_wall(b, a, c, y0, y1, inner=True, battens=True):
    """
    Pano de tábuas desbotadas entre os pontos de planta `a` e `c`: face de fora na linha da parede,
    face de dentro 5 cm para dentro, e os mata-juntas de madeira escura por fora.
    """
    b.wall(a, c, y0, y1, S.WOOD)
    a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    n = UP.cross(c3 - a3).normalized()
    if n.dot((a3 + c3) / 2) < 0:
        n = -n
    L = (c3 - a3).length
    t = (c3 - a3) / L
    if inner:
        p, q = a3 - n * 0.05, c3 - n * 0.05
        b.quad(S.WOOD, [p + UP * y0, q + UP * y0, q + UP * y1, p + UP * y1], out=-n)
    if battens:
        with b.details():
            k = max(2, round(L / 0.55))
            for i in range(1, k):
                m = a3 + t * (L * i / k)
                lo, hi = m - t * 0.025, m + t * 0.025 + n * 0.025
                b.box(S.DARK, (min(lo.x, hi.x), y0 + 0.12, min(lo.z, hi.z)), (max(lo.x, hi.x), y1 - 0.12, max(lo.z, hi.z)),
                      faces=('xXzZ'))


def lattice_window(b, a, c, y0, y1):
    """Janela de ripas de pé com moldura, peitoril e verga, num pano de parede."""
    b.panel(a, c, y0, y1, 'lattice')
    a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    n = UP.cross(c3 - a3).normalized()
    if n.dot((a3 + c3) / 2) < 0:
        n = -n
    t = (c3 - a3).normalized()

    def box(u0, u1, ya, yb, d0, d1):
        p, q = a3 + t * u0 + n * d0, a3 + t * u1 + n * d1
        b.box(S.DARK, (min(p.x, q.x), ya, min(p.z, q.z)), (max(p.x, q.x), yb, max(p.z, q.z)),
              along='x' if abs(t.x) > 0.5 else 'z', faces='xXzZyY')

    L = (c3 - a3).length
    box(-0.1, L + 0.1, y0 - 0.07, y0, 0.0, 0.1)
    box(-0.06, L + 0.06, y1, y1 + 0.07, 0.0, 0.07)
    with b.details():
        for u in (-0.06, L):
            box(u, u + 0.06, y0, y1, 0.0, 0.06)
        m = round(L / 0.12)
        for i in range(1, m):
            u = L * i / m
            box(u - 0.018, u + 0.018, y0, y1, 0.03, 0.065)


def body(b):
    """Pilares, soleira, frechal, panos de tábua (por fora e por dentro), janelas e o forro da sala."""
    W = S.WOOD
    # Pilares chanfrados sobre a pedra (os da porta descem até o chão)
    posts = [(x, -Z1) for x in BACK_X] + [(sx * X1, 0.0) for sx in (1, -1)] + [(x, Z1) for x in (-X1, FRONT_MID, X1)]
    for x, z in posts:
        b.post(x, z, SOCLE, PLATE, size=POST, mat=W, col=False, shape='chamfer')
    for x in (DOOR[0] + JAMB / 2, DOOR[1] - JAMB / 2):
        b.post(x, Z1, 0.0, PLATE, size=JAMB, mat=W, col=False, shape='square')
    # Soleira sobre a pedra e frechal no topo, em volta (a soleira some no vão da porta)
    h = S.BEAM / 2
    yb = PLATE - S.BEAM * 1.3
    for ya, y1, segs in ((SOCLE, SOCLE + 0.12, [(-X1, DOOR[0]), (DOOR[1], X1)]), (yb, PLATE, [(-X1, X1)])):
        for x0, x1 in segs:
            b.box(W, (x0 - h, ya, Z1 - h), (x1 + h, y1, Z1 + h), along='x', faces='xXzZY')
        b.box(W, (-X1 - h, ya, -Z1 - h), (X1 + h, y1, -Z1 + h), along='x', faces='zZY')
        for sx in (1, -1):
            b.box(W, (sx * X1 - h, ya, -Z1 + h), (sx * X1 + h, y1, Z1 - h), along='z', faces='xXY')
    # Verga da porta e o pano acima dela
    b.box(W, (DOOR[0] - 0.12, HEAD, Z1 - 0.08), (DOOR[1] + 0.12, HEAD + 0.15, Z1 + 0.08), along='x', faces='xXyzZ')
    plank_wall(b, (DOOR[0], Z1), (DOOR[1], Z1), HEAD + 0.15, yb, battens=False)

    # Panos de tábua
    y0 = SOCLE + 0.12
    for i in range(3):
        plank_wall(b, (BACK_X[i], -Z1), (BACK_X[i + 1], -Z1), y0, yb)
    for sx in (1, -1):
        for i in range(2):
            plank_wall(b, (sx * X1, SIDE_Z[i]), (sx * X1, SIDE_Z[i + 1]), y0, yb)
    for xa, xc in ((-X1, FRONT_MID), (FRONT_MID, DOOR[0]), (DOOR[1], X1)):
        plank_wall(b, (xa, Z1), (xc, Z1), y0, yb)
    # Janelas de ripas: fundos (vão do meio), esquerda (vão da frente) e frente à direita
    lattice_window(b, (-0.55, -Z1), (0.55, -Z1), 1.62, 2.28)
    lattice_window(b, (-X1, 0.35), (-X1, 1.65), 1.62, 2.28)
    lattice_window(b, (-2.45, Z1), (-1.95, Z1), 1.62, 2.28)

    # Dentro: chão de terra batida, forro de tábuas e as duas linhas (tirantes) de lado a lado
    b.quad(S.EARTH, [(-XI, 0.01, -ZI), (XI, 0.01, -ZI), (XI, 0.01, ZI), (-XI, 0.01, ZI)], out=(0, 1, 0))
    b.quad(S.EARTH, [(DOOR[0], 0.01, ZI), (DOOR[1], 0.01, ZI), (DOOR[1], 0.01, ZO), (DOOR[0], 0.01, ZO)], out=(0, 1, 0))
    yc = yb - 0.01
    b.quad(W, [(-X1, yc, -Z1), (X1, yc, -Z1), (X1, yc, Z1), (-X1, yc, Z1)], out=(0, -1, 0))
    for x in (-X1 / 3, X1 / 3):
        b.box(S.DARK, (x - 0.08, yc - 0.18, -Z1), (x + 0.08, yc, Z1), along='z', faces='xXy')


# =================== porta, degrau, sacos e a mó velha ===================
def front_things(b, rng):
    """Porta de correr aberta, trilho, degrau de pedra, sacos de palha vazios e a mó rachada."""
    # Trilho de cima, em duas mãos de madeira, por cima da porta e do lugar dela aberta
    zr = ZO + 0.06
    b.box(S.DARK, (DOOR[0] - 0.1, HEAD - 0.02, ZO - 0.02), (2.4, HEAD + 0.08, zr + 0.05), along='x', faces='xXyYZ')
    with b.details():
        for x in (DOOR[0] - 0.05, DOOR[1] + 0.6, 2.32):
            b.box(S.DARK, (x - 0.04, HEAD + 0.08, Z1 + 0.04), (x + 0.04, HEAD + 0.2, zr + 0.04), faces='xXZY')
    # Folha de tábuas aberta (empurrada para a direita), com as travessas e o puxador
    x0, x1 = DOOR[1] + 0.02, DOOR[1] + 0.02 + (DOOR[1] - DOOR[0]) - 0.1
    zd = (zr - 0.03, zr + 0.02)
    b.box(S.WOOD, (x0, 0.04, zd[0]), (x1, HEAD - 0.02, zd[1]), along='y', faces='xXzZY')
    with b.details():
        for y in (0.3, 1.15, 2.0):
            b.box(S.DARK, (x0 + 0.04, y, zd[1]), (x1 - 0.04, y + 0.1, zd[1] + 0.025), along='x', faces='xXyYZ')
        b.box(S.BRONZE, (x0 + 0.1, 1.0, zd[1]), (x0 + 0.15, 1.2, zd[1] + 0.03), faces='xXyYZ')
        # uma tábua da folha rachou e caiu um pedaço (canto de baixo)
        b.box(S.DARK, (x1 - 0.32, 0.04, zd[1]), (x1 - 0.04, 0.22, zd[1] + 0.004), faces='Z')
    # Degrau de pedra na porta
    sx0, sx1 = DOOR[0] - 0.05, DOOR[1] + 0.05
    b.box(S.GRANITE, (sx0, 0.0, ZO), (sx1, 0.12, ZO + 0.5), along='x', faces='xXZY')
    b.col_box((sx0, 0.0, ZO), (sx1, 0.12, ZO + 0.5))

    # Mó velha rachada encostada na pedra, à esquerda da porta (um pedaço caído ao lado)
    r, th, lean = 0.42, 0.16, math.radians(14)
    n = Vector((0, math.sin(lean), math.cos(lean)))
    c = Vector((-2.05, r * math.cos(lean) + 0.02, ZO + r * math.sin(lean) + th / 2 + 0.01))
    drum(b, S.GRANITE, c - n * (th / 2), c + n * (th / 2), r, sides=12, cap0=None, cap1=S.GRANITE)
    with b.details():
        drum(b, S.DARK, c + n * (th / 2 - 0.004), c + n * (th / 2 + 0.004), 0.09, sides=6, cap1=S.DARK)   # olho
        # racha: faixa escura do olho até a borda
        a = c + n * (th / 2 + 0.006)
        side = Vector((1, 0, 0))
        down = n.cross(side).normalized()
        b.quad(S.DARK, [a + side * 0.02 - down * 0.08, a - side * 0.01 - down * 0.08, a - side * 0.05 - down * r,
                        a - side * 0.02 - down * r], out=n)
    lump(b, S.GRANITE, -2.6, ZO + 0.5, 0.16, 0.13, rng, lambda x, z: 0.0, n=5)

    # Sacos de palha (kamasu) vazios: dobrados no chão, à direita da porta, e um pendurado
    for cx, cz, w, d, turn in ((1.55, ZO + 0.75, 0.55, 0.8, 0.35), (1.95, ZO + 0.95, 0.5, 0.75, -0.25),
                               (1.75, ZO + 0.6, 0.45, 0.6, 1.2)):
        empty_sack(b, cx, cz, w, d, turn, rng)
    with b.details():
        b.box(S.DARK, (-1.15, 2.12, Z1), (-1.09, 2.17, Z1 + 0.12), along='z', faces='xXyYZ')   # cavilha
    hung_sack(b, -1.12, 2.15, Z1 + 0.06)


def empty_sack(b, cx, cz, w, d, turn, rng):
    """Saco de esteira de palha vazio, achatado no chão: uma grade baixa com dobras e a boca aberta."""
    cs, sn = math.cos(turn), math.sin(turn)
    nu, nv = 4, 4
    P, UV = [], []
    for i in range(nv + 1):
        row, uvr = [], []
        for j in range(nu + 1):
            u, v = (j / nu - 0.5) * w, (i / nv - 0.5) * d
            edge = min(j, nu - j, i, nv - i)
            y = 0.012 + (0.03 + 0.03 * rng.random()) * min(edge, 1) + (0.03 if i == nv - 1 else 0.0)
            row.append(Vector((cx + u * cs - v * sn, y, cz + u * sn + v * cs)))
            uvr.append((u / T * 1.5, v / T * 1.5))
        P.append(row)
        UV.append(uvr)
    AD.grid(b, S.THATCH, P, UV, smooth=True, inside=(cx, -1.0, cz))


def hung_sack(b, x, y, z):
    """Saco de palha vazio pendurado na cavilha: chato, mais largo embaixo, encostado na parede."""
    pts = [(-0.08, 0.0), (0.08, 0.0), (0.2, -0.45), (0.17, -0.78), (-0.19, -0.76), (-0.21, -0.42)]
    P = [Vector((x + u, y + v, z + 0.02 + 0.03 * (-v))) for u, v in pts]
    for out in (1, -1):
        b.quad(S.THATCH, [P[0], P[1], P[2], P[5]], out=(0, 0.1, out))
        b.quad(S.THATCH, [P[5], P[2], P[3], P[4]], out=(0, 0.05, out))
    AD.rope(b, S.DARK, [(x - 0.08, y - 0.02, z + 0.03), (x, y + 0.02, z + 0.05), (x + 0.08, y - 0.02, z + 0.03)], 0.012, n=4)


# =================== telhado com pedras ===================
def roof_stones(b, info, rng):
    """
    Varas deitadas ao longo das águas, presas nas pontas, e as pedras soltas apoiadas nelas, do lado
    de cima; mais umas pedras na cumeeira. É o telhado de tábua de Iwane (ishi-okiyane).
    """
    ex = X1 + ROOF['verge']
    ez = Z1 + OVER
    rr = 0.055
    for sgn in (1, -1):
        for d in (ez - 0.55, ez * 0.42):
            yp = roof_y(info, d) + rr * 0.9
            AD.rope(b, S.WOOD, [(-ex + 0.08, yp, sgn * d), (ex - 0.08, yp, sgn * d)], rr, n=6, caps=True)
            xs = [-ex + 0.45 + (2 * ex - 0.9) * k / 6 for k in range(7)]
            for x in xs:
                x += (rng.random() - 0.5) * 0.35
                r = 0.16 + 0.09 * rng.random()
                zc = sgn * (d - r * 0.75 - 0.04)
                lump(b, S.GRANITE, x, zc, r, 0.13 + 0.08 * rng.random(), rng, lambda px, pz: roof_y(info, pz),
                     n=6, squash=0.75)
    # Pedras na cumeeira
    yr = info['ridge_y']
    for x in (-2.3, -0.8, 0.7, 2.2):
        lump(b, S.GRANITE, x + (rng.random() - 0.5) * 0.3, 0.0, 0.2, 0.17, rng, lambda px, pz: yr + 0.01, n=6)


def gable_vent(b):
    """Respiro de ripas na empena da esquerda (na da direita passa o eixo da roda)."""
    b.panel((-X1, -0.45), (-X1, 0.45), PLATE + 0.25, PLATE + 0.75, 'lattice')
    with b.details():
        for y0, y1 in ((PLATE + 0.19, PLATE + 0.25), (PLATE + 0.75, PLATE + 0.81)):
            b.box(S.DARK, (-X1 - 0.07, y0, -0.53), (-X1, y1, 0.53), along='z', faces='xyYzZ')


# =================== roda, calha e pilar ===================
def wheel(b):
    """
    Roda de 4 m: dois aros, 8 raios de cada lado (um partido), 20 pás entre os aros (quatro caíram,
    três partidas), cubo com cintas de ferro e o eixo, da parede ao pilar de fora.
    """
    rim(b, WX0, WX0 + RIM_T)
    rim(b, WX1 - RIM_T, WX1)
    for xc in (WX0 + RIM_T / 2, WX1 - RIM_T / 2):
        for i in range(SPOKES):
            a = (i + 0.5) * 2 * math.pi / SPOKES
            r1 = RIM_IN + 0.04
            if xc > WXC and i == 2:       # raio partido: sobra um toco no cubo e outro no aro
                AD.chamfer_beam(b, S.WOOD, wpt(a, HUB_R - 0.04, xc), wpt(a, 0.85, xc), RIM_T - 0.015, 0.11, cut=0.22)
                AD.chamfer_beam(b, S.WOOD, wpt(a, 1.45, xc), wpt(a, r1, xc), RIM_T - 0.015, 0.11, cut=0.22, ends=True)
                continue
            AD.chamfer_beam(b, S.WOOD, wpt(a, HUB_R - 0.04, xc), wpt(a, r1, xc), RIM_T - 0.015, 0.11, cut=0.22, ends=False)
    for i in range(BLADES):
        if i in MISSING:
            continue
        a = math.pi / 2 + i * 2 * math.pi / BLADES
        r1 = BROKEN.get(i, WR + 0.06)
        skew = -0.12 if i in BROKEN else 0.0
        blade(b, S.WOOD, a, BLADE_IN, r1, WX0 + RIM_T, WX1 - RIM_T, 0.02, skew=skew)
    # Cubo e eixo (o eixo sai da parede, atravessa o cubo e apoia no pilar de fora)
    AD.rope(b, S.WOOD, [(WX0 - 0.1, WY, WZ), (WX0 - 0.06, WY, WZ), (WX1 + 0.06, WY, WZ), (WX1 + 0.1, WY, WZ)],
            [HUB_R - 0.05, HUB_R, HUB_R, HUB_R - 0.05], n=12, caps=True)
    AD.rope(b, S.DARK, [(PIT_X[0] - 0.08, WY, WZ), (AXLE_END, WY, WZ)], AXLE_R, n=10, caps=True)
    with b.details():
        for x in (WX0 - 0.04, WXC, WX1 + 0.04):
            AD.rope(b, S.BRONZE, [(x - 0.025, WY, WZ), (x + 0.025, WY, WZ)], HUB_R + 0.012, n=12)
        AD.rope(b, S.BRONZE, [(AXLE_END - 0.1, WY, WZ), (AXLE_END + 0.005, WY, WZ)], AXLE_R + 0.012, n=10, caps=True)
        # Chapas de ferro nas emendas dos aros (entre duas pás)
        for xa, xb in ((WX0 - 0.01, WX0 + RIM_T + 0.01), (WX1 - RIM_T - 0.01, WX1 + 0.01)):
            for i in range(6):
                a = math.pi / 2 + math.pi / BLADES + i * 2 * math.pi / 6
                blade(b, S.BRONZE, a, RIM_IN - 0.01, WR + 0.01, xa, xb, 0.035, faces='xXE')
    # Colisão: duas caixas em cruz (a alta no meio, a larga embaixo)
    b.col_box((WX0, 0, WZ - 1.0), (WX1, WY + WR, WZ + 1.0))
    b.col_box((WX0, 0, WZ - WR), (WX1, WY + 0.75, WZ + WR))


WXC = (WX0 + WX1) / 2


def trough(b, rng):
    """
    Calha de tábuas onde a roda está de pé: tábua de dentro encostada num aterro de pedra seca, tábua
    de fora em três fiadas com estacas, rachada e com pedaços faltando; no fundo, poeira em vez de
    água, amontoada debaixo da roda e escorrida para fora pelas pontas.
    """
    z0, z1 = TZ
    # Aterro de pedra seca entre a casa e a calha
    b.box(S.DRYSTONE, (XO, 0, z0), (TIN[0], TH + 0.02, z1), along='y', faces='YzZ')
    # Tábua de dentro (só a face da calha e o topo)
    b.box(S.WOOD, (TIN[0], 0.0, z0), (TIN[1], TH, z1), along='z', faces='XYzZ')
    # Tábua de fora: três fiadas em quatro lances entre estacas
    seams = [z0 + (z1 - z0) * k / 4 for k in range(5)]
    rows = [(0.0, 0.2), (0.2, 0.4), (0.4, TH)]
    gone = {(1, 2), (3, 2)}                # pedaços que caíram (lance, fiada)
    split = {(2, 1): 0.45, (0, 2): 0.7}    # tábuas rachadas: onde abre a fenda
    for k in range(4):
        za, zb = seams[k] + 0.006, seams[k + 1] - 0.006
        for r, (ya, yb) in enumerate(rows):
            if (k, r) in gone:
                # sobra um toco quebrado na ponta do lance
                b.box(S.WOOD, (TOUT[0], ya + 0.01, za), (TOUT[1], yb - 0.02, za + 0.22), along='z', faces='xXyYzZ')
                continue
            if (k, r) in split:
                f = split[(k, r)]
                zm = za + (zb - za) * f
                b.box(S.WOOD, (TOUT[0], ya + 0.004, za), (TOUT[1], yb - 0.004, zm - 0.03), along='z', faces='xXyYzZ')
                # a outra metade cedeu e entortou
                b.beam(S.WOOD, ((TOUT[0] + TOUT[1]) / 2, (ya + yb) / 2 - 0.03, zm + 0.02),
                       ((TOUT[0] + TOUT[1]) / 2 + 0.03, (ya + yb) / 2 - 0.07, zb), TOUT[1] - TOUT[0], yb - ya - 0.01)
                continue
            b.box(S.WOOD, (TOUT[0], ya + 0.004, za), (TOUT[1], yb - 0.004, zb), along='z', faces='xXyYzZ')
    # Por trás do buraco da tábua de fora: o escuro da terra
    for k, r in gone:
        ya, yb = rows[r]
        b.quad(S.EARTH, [(TOUT[0] + 0.002, ya, seams[k]), (TOUT[0] + 0.002, ya, seams[k + 1]),
                         (TOUT[0] + 0.002, yb, seams[k + 1]), (TOUT[0] + 0.002, yb, seams[k])], out=(1, 0, 0))
    # Estacas de fora
    stakes = [z for z in seams if not WZ - 0.5 < z < WZ + 0.5]   # a do meio fica dentro do pilar
    for z in stakes:
        b.post(TOUT[1] + 0.065, z, 0.0, TH + 0.14, size=0.13, mat=S.WOOD, col=False, shape='chamfer')
    with b.details():
        for z in stakes:   # cunha de cada estaca contra a tábua
            b.box(S.DARK, (TOUT[1], TH - 0.1, z - 0.05), (TOUT[1] + 0.03, TH - 0.02, z + 0.05), faces='XyYzZ')
    # Poeira: o fundo, o monte debaixo da roda e o leque escorrido pelas pontas
    b.quad(S.EARTH, [(TIN[1], DUST, z0), (TOUT[0], DUST, z0), (TOUT[0], DUST, z1), (TIN[1], DUST, z1)], out=(0, 1, 0))
    nz, nx = 6, 3
    P, UV = [], []
    for i in range(nz + 1):
        z = WZ - 1.7 + 3.4 * i / nz
        row, uvr = [], []
        for j in range(nx + 1):
            x = TIN[1] + (TOUT[0] - TIN[1]) * j / nx
            fz = math.cos(math.pi * (z - WZ) / 3.4) ** 2
            fx = 1.0 - 0.6 * abs(j / nx - 0.5)
            y = DUST + 0.005 + 0.16 * fz * fx * (0.8 + 0.4 * rng.random()) * (0 < i < nz)
            row.append(Vector((x, y, z)))
            uvr.append((x / T, z / T))
        P.append(row)
        UV.append(uvr)
    AD.grid(b, S.EARTH, P, UV, smooth=True, inside=(WXC, -1.0, WZ))
    for z, sgn in ((z1, 1), (z0, -1)):
        fan = [(TIN[1], z), (TOUT[0], z), (TOUT[0] + 0.25, z + sgn * 0.5), (WXC + 0.1, z + sgn * 0.85),
               (TIN[1] - 0.15, z + sgn * 0.45)]
        b.quad(S.EARTH, [(x, 0.015, zz) for x, zz in fan[:4]], out=(0, 1, 0))
        b.quad(S.EARTH, [(x, 0.015, zz) for x, zz in (fan[0], fan[3], fan[4])], out=(0, 1, 0))

    # Pilar de pedra seca do mancal de fora, com o coxim de madeira e as bochechas
    pz0, pz1 = WZ - 0.4, WZ + 0.4
    b.box(S.DRYSTONE, (PIER[0], 0, pz0), (PIER[1], PIER_TOP, pz1), along='y', faces='xXzZY')
    b.box(S.WOOD, (PIER[0] + 0.04, PIER_TOP, WZ - 0.3), (PIER[1] - 0.04, WY - AXLE_R + 0.01, WZ + 0.3), along='z',
          faces='xXzZY')
    for s in (1, -1):
        b.box(S.WOOD, (PIER[0] + 0.06, WY - AXLE_R, WZ + s * (AXLE_R + 0.06) - 0.05),
              (PIER[1] - 0.06, WY + 0.08, WZ + s * (AXLE_R + 0.06) + 0.05), faces='xXzZY')
    with b.details():
        for k, (y0, y1) in enumerate(((0.02, 0.42), (0.44, 0.84), (0.86, PIER_TOP - 0.02))):   # pedras de quina
            for s in (1, -1):
                z = pz1 if s > 0 else pz0
                lz = 0.32 if (k + (s > 0)) % 2 else 0.2
                za, zb = sorted((z + s * 0.02, z - s * lz))
                b.box(S.DRYSTONE, (PIER[1] - 0.3, y0, za), (PIER[1] + 0.02, y1, zb), along='y', faces='xXzZyY')

    # Mancal de granito na parede, onde o eixo entra
    b.box(S.GRANITE, (XO - 0.02, WY - 0.3, WZ - 0.3), (XO + 0.12, WY + 0.3, WZ + 0.3), along='z', faces='XyYzZ')
    with b.details():
        AD.rope(b, S.WOOD, [(XO + 0.12, WY, WZ), (XO + 0.18, WY, WZ)], AXLE_R + 0.04, n=10, caps=True)

    # Colisão: a tábua de fora (com as estacas) e o pilar; a de dentro fica na da parede da direita
    b.col_box((TOUT[0], 0, z0), (TOUT[1] + 0.13, TH, z1))
    b.col_box((TOUT[0], 0, pz0), (PIER[1], PIER_TOP, pz1))


# =================== máquina ===================
def millworks(b):
    """
    Dentro: a roda dentada de pinos (no eixo da roda d'água), a lanterna de varetas no eixo de pé,
    e as duas mós de granito no estrado, tocadas por cima; a tremonha pendurada na ponte do eixo.
    """
    zc = WZ
    # Estrado das mós
    b.box(S.WOOD, (HURST[0], 0, zc - 0.58), (HURST[1], HURST_Y, zc + 0.58), along='x', faces='xXzZY')
    # Mó de baixo (fixa) e a de cima (que gira), com o olho e os sulcos
    drum(b, S.GRANITE, (SHAFT_X, HURST_Y, zc), (SHAFT_X, HURST_Y + 0.22, zc), 0.47, sides=14, cap1=S.GRANITE)
    drum(b, S.GRANITE, (SHAFT_X, HURST_Y + 0.24, zc), (SHAFT_X, HURST_Y + 0.48, zc), 0.44, sides=14, cap1=S.GRANITE)
    top = HURST_Y + 0.48
    with b.details():
        drum(b, S.DARK, (SHAFT_X, top, zc), (SHAFT_X, top + 0.006, zc), 0.1, sides=8, cap1=S.DARK)
        for k in range(6):   # sulcos (o desenho da mó)
            a = k * math.pi / 3 + 0.2
            p = Vector((SHAFT_X + 0.12 * math.cos(a), top + 0.004, zc + 0.12 * math.sin(a)))
            q = Vector((SHAFT_X + 0.41 * math.cos(a + 0.3), top + 0.004, zc + 0.41 * math.sin(a + 0.3)))
            side = Vector((-math.sin(a), 0, math.cos(a))) * 0.012
            b.quad(S.DARK, [p - side, p + side, q + side, q - side], out=(0, 1, 0))
    # Eixo de pé, da mó de cima até a ponte; lanterna de varetas no alto
    bridge = 2.0
    AD.column(b, S.DARK, SHAFT_X, zc, top, bridge, 0.05, n=6)
    ly0, ly1 = 0.95, 1.2              # a lanterna pega os pinos de baixo da roda dentada
    for y in (ly0, ly1):
        drum(b, S.WOOD, (SHAFT_X, y - 0.03, zc), (SHAFT_X, y + 0.03, zc), 0.19, sides=10, cap0=S.WOOD, cap1=S.WOOD)
    with b.details():
        for k in range(8):
            a = k * math.pi / 4
            AD.column(b, S.WOOD, SHAFT_X + 0.15 * math.cos(a), zc + 0.15 * math.sin(a), ly0 + 0.03, ly1 - 0.03, 0.018, n=4)
    # Ponte do eixo de pé, nos dois pilares do estrado
    for s in (1, -1):
        b.post(SHAFT_X, zc + s * 0.55, HURST_Y, bridge + 0.12, size=0.12, mat=S.WOOD, col=False, shape='chamfer')
    b.box(S.WOOD, (SHAFT_X - 0.07, bridge, zc - 0.62), (SHAFT_X + 0.07, bridge + 0.12, zc + 0.62), along='z')
    # Roda dentada de pinos no eixo da roda d'água
    drum(b, S.WOOD, (PIT_X[0], WY, WZ), (PIT_X[1], WY, WZ), PIT_R, sides=14, cap0=S.WOOD, cap1=S.WOOD)
    with b.details():
        for k in range(12):
            a = k * 2 * math.pi / 12
            y, z = WY + (PIT_R - 0.07) * math.sin(a), WZ + (PIT_R - 0.07) * math.cos(a)
            b.box(S.DARK, (PIT_X[0] - 0.12, y - 0.025, z - 0.025), (PIT_X[0], y + 0.025, z + 0.025), along='x',
                  faces='xyYzZ')
        # braços em cruz na face da roda dentada
        b.box(S.DARK, (PIT_X[0] - 0.02, WY - PIT_R + 0.1, WZ - 0.04), (PIT_X[0], WY + PIT_R - 0.1, WZ + 0.04),
              faces='xyYzZ')
        b.box(S.DARK, (PIT_X[0] - 0.02, WY - 0.04, WZ - PIT_R + 0.1), (PIT_X[0], WY + 0.04, WZ + PIT_R - 0.1),
              along='z', faces='xyYzZ')
    # Tremonha (funil de tábuas) pendurada na ponte, com a bica até o olho da mó
    hx, hz = SHAFT_X - 0.36, zc + 0.3
    ya, yb = 1.32, 1.68
    lo = [Vector((hx + dx * 0.07, ya, hz + dz * 0.07)) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [Vector((hx + dx * 0.26, yb, hz + dz * 0.26)) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        mid = (lo[i] + lo[j] + hi[i] + hi[j]) / 4 - Vector((hx, (ya + yb) / 2, hz))
        b.quad(S.WOOD, [lo[i], lo[j], hi[j], hi[i]], out=mid)
        b.quad(S.DARK, [lo[i], lo[j], hi[j], hi[i]], out=-mid)
    with b.details():
        AD.chamfer_beam(b, S.WOOD, (hx, ya, hz), (SHAFT_X - 0.06, top + 0.06, zc + 0.06), 0.06, 0.04, cut=0.3)
        AD.rope(b, S.DARK, [(hx, yb, hz), (SHAFT_X - 0.05, bridge + 0.06, zc + 0.1)], 0.01, n=3)
    # Colisão: um bloco para tudo (estrado, mós, ponte, roda dentada)
    b.col_box((HURST[0] - 0.1, 0, WZ - 0.66), (XI, bridge + 0.12, WZ + 0.66))


# =================== tudo ===================
def collision_walls(b):
    """Paredes ocas: uma caixa por pano, do chão ao frechal (a da direita vai até a calha)."""
    b.col_box((-XO, 0, -ZO), (-XI, PLATE, ZO))                     # esquerda
    b.col_box((XI, 0, TZ[0]), (TIN[1], PLATE, ZO))                  # direita + aterro + tábua de dentro
    b.col_box((-XI, 0, -ZO), (XI, PLATE, -ZI))                      # fundos
    b.col_box((-XO, 0, ZI), (DOOR[0] + JAMB, PLATE, ZO + 0.4))      # frente, esquerda (com a mó encostada)
    b.col_box((DOOR[1] - JAMB, 0, ZI), (XI, PLATE, ZO + 0.11))      # frente, direita (com a porta aberta)


def build():
    rng = random.Random(7)
    b = Building('dry-mill')
    socle(b, rng)
    body(b)
    front_things(b, rng)
    info = b.roof((-X1, -Z1, X1, Z1), PLATE, ROOF, axis='x', gable_mat=S.WOOD, detail=True)
    roof_stones(b, info, rng)
    gable_vent(b)
    wheel(b)
    trough(b, rng)
    millworks(b)
    collision_walls(b)
    return b


CLOSE = [
    ('wheel', dict(az=70, el=10, center=(3.7, 1.5, -0.3), size=5.2)),
    ('door', dict(az=12, el=6, center=(0.3, 1.2, 2.5), size=3.4)),
    ('trough', dict(az=150, el=22, center=(3.7, 0.4, -2.2), size=3.2)),
    ('roof', dict(az=30, el=32, center=(0.0, 3.6, 1.2), size=5.0)),
    ('front', dict(az=-25, el=10, center=(-1.6, 1.2, 2.9), size=3.8)),
]

if __name__ == '__main__':
    finish(build(), budget=BUDGET, sunk=('dry-mill',), closeups=CLOSE)
