"""
Celeiro dos terraços de Iwane (terrace-granary): o depósito de grão dos lavradores, no alto dos
terraços de plantio abandonados. Toma o lugar do armazém nos mapas de Iwane.

Um depósito de tábuas desbotadas pelo sol (3,6 x 2,6 m de paredes), erguido do chão sobre seis
pilares curtos de pedra seca (1,1 m) com uma laje de pedra e o disco de madeira guarda-rato
(nezumi-gaeshi) em cima de cada um; o piso fica a 1,4 m do chão e avança meio metro na frente,
como uma soleira corrida. Telhado alto de palha velha, de quatro águas, com remendos de palha mais
nova presos por varas de bambu e a cumeeira coberta por duas tábuas em V. Na frente (+z), separado
do piso por um vão de um palmo (os ratos não pulam), um patamar de pedra seca na altura do piso,
com uma tábua solta fazendo a ponte; a escada de pedra desce do patamar para a direita (+x), ao
longo da fachada. A porta é de duas folhas de tábua, trancada por uma tranca de madeira em três
suportes, com o cadeado de madeira no meio. Nos lados, embaixo do beiral: à esquerda, os sacos de
palha vazios (kamasu) dobrados e empilhados, um saco largado em pé e a peneira grande encostada;
à direita, os cestos de bambu vazios, um deles tombado.

Jogo:
  - a Nagi sobe a escada (degraus de 0,28 m; a colisão é uma rampa de ~36 graus), atravessa o
    patamar e a tábua e para na soleira, diante da porta. A porta e as paredes seguram (o bloco do
    corpo avança 0,12 m na frente para a tranca não entrar nela);
  - embaixo do piso a altura livre é de 1,20 m: em pé ela não passa (bate no piso, que segura), mas
    agachada (cápsula de 1,10 m) atravessa de um lado ao outro pelo corredor do meio, entre as
    duas fileiras de pilares. Se tentar levantar embaixo, continua agachada (não fica presa) e sai
    do outro lado; os pilares seguram;
  - do patamar (1,4 m) ela pula, se pendura no beiral da frente (aba de colisão a ~3,95 m do chão,
    2,55 m acima do patamar), sobe e anda pela água da frente até a cumeeira (palha a 37 graus).
    Do chão o beiral fica alto demais: o caminho para o telhado é a escada e o patamar;
  - debaixo do beiral, no patamar e na soleira, ela passa em pé: a palha mais baixa do beiral
    fica a ~3,28 m do chão (1,88 m acima do piso).

Rodar:  blender -b -P tools/blender/build-terrace-granary.py   (ou: npm run assets:build -- terrace-granary)
Gera:   assets-src/terrace-granary.blend, frontend/public/assets/models/terrace-granary.glb,
        docs/previews/terrace-granary.png (e os closes terrace-granary-*.png)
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
UP = Vector((0, 1, 0))
BUDGET = 6000

# ---------- corpo e piso ----------
BX, BZ = S.KEN, 1.3                # meia largura e meia profundidade das paredes (3,64 x 2,6 m)
FLOOR = 1.4                        # topo do piso
BOARDS = FLOOR - 0.07              # face de baixo das tábuas do piso
SILL = BOARDS - 0.09               # face de baixo das vigas que correm sobre os discos
UNDER = 1.2                        # face de baixo da colisão do piso (a Nagi agachada tem 1,10 m)
FX = BX + 0.15                     # meia largura do piso
FZB, FZF = -(BZ + 0.15), BZ + 0.5  # fundo e frente do piso (meio metro de soleira na frente)
FRONT_COL = 0.12                   # o bloco de colisão do corpo avança isto na frente (tranca)
POST = 0.18

# ---------- pilares de pedra seca ----------
PIL_X, PIL_Z = (-1.55, 0.0, 1.55), (-1.05, 1.05)
PIL_TOP = 1.04                     # topo da pedra seca
PIL_B, PIL_T = 0.34, 0.28          # meio lado do pilar no pé e no topo
PIL_COL = 0.31                     # meio lado da caixa de colisão
CAP = PIL_TOP + 0.06               # topo da laje de pedra (o disco assenta nela)

# ---------- patamar e escada ----------
LX = 1.0                           # meia largura do patamar
LZ0, LZ1 = FZF + 0.3, 3.8          # o patamar começa depois do vão de um palmo
STAIR_Z, STAIR_W = 3.2, 1.0        # eixo e largura da escada, que desce para +x
RISE, RUN = FLOOR / 5, 0.38        # cinco degraus de 0,28 m

# ---------- telhado ----------
# A colisão sobe da borda de dentro da aba (que fica abaixo da palha) até a cumeeira: com 37 graus
# e aba de 0,6 m ela sai a ~42 graus, abaixo dos 45 em que a Nagi ainda anda (com 40 graus e aba de
# 0,9 m passava de 48 e ela parava no pé da água).
PITCH = math.radians(37)
OV = 0.9                           # beiral além das paredes
TH = 0.4                           # espessura da palha na borda
LIP = 0.6                          # aba plana de colisão no beiral
EX, EZ = BX + OV, BZ + OV
ROOF_RISE = math.tan(PITCH) * EZ
# O rolo do beiral (kit 2) desce 1,06 x TH abaixo do topo da borda: o beiral fica alto o bastante
# para ela passar em pé no piso e no patamar, com folga, debaixo da palha.
EAVE_Y = FLOOR + 1.8 + 0.08 + TH * 1.06
PLATE = EAVE_Y - TH + ROOF_RISE * (OV / EZ)
ROOF = dict(S.ROOF_THATCH, pitch=PITCH, sag=0.0, overhang=OV, thickness=TH, lip=LIP, ridge=(0.2, 0.05),
            ridge_mat=S.THATCH, rafter=(0.08, 0.09, 0.62))

# ---------- porta ----------
DOOR_X = 0.55                      # meia largura do vão
DOOR_Y0 = FLOOR + 0.1              # topo da soleira
DOOR_Y1 = FLOOR + 1.8              # face de baixo da verga
NUKI = (FLOOR + 0.85, FLOOR + 1.72)   # travessas aparentes das paredes


# =================== ajudantes ===================
def axis_lathe(b, mat, p0, p1, profile, n, phase=0.0, caps='', smooth=True, inward=False, weave=1.0):
    """
    Sólido de revolução de `n` lados em volta do eixo p0 -> p1 (em qualquer direção).
    `profile` = [(fração do eixo, raio)]. `inward`: as faces olham para o eixo (o lado de dentro
    de um cesto ou de um aro). `caps`: 'start', 'end' ou 'both' (tampas planas). `weave`: repete a
    textura tantas vezes a mais em volta (tiras finas de bambu num cesto).
    """
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    length = d.length
    d.normalize()
    ref = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, 1))
    u = d.cross(ref).normalized()
    v = d.cross(u)
    girth = 2 * math.pi * max(r for _, r in profile) / n * weave

    def ring(f, r):
        return [p0 + d * (f * length) + (u * math.cos(a) + v * math.sin(a)) * max(r, 1e-4)
                for a in (phase + 2 * math.pi * i / n for i in range(n))]

    P = [ring(f, r) for f, r in profile]
    UV = [[(j * girth / T, f * length / T) for j in range(n + 1)] for f, _ in profile]
    mid = p0 + d * (length / 2)
    if inward:
        a = phase + math.pi / n
        inside = mid + (u * math.cos(a) + v * math.sin(a)) * 50.0
    else:
        inside = mid
    AD.grid(b, mat, P, UV, smooth=smooth, closed=True, inside=inside)
    if caps in ('end', 'both'):
        b.quad(mat, P[-1], out=d)
    if caps in ('start', 'both'):
        b.quad(mat, P[0], out=-d)
    return P


def annulus(b, mat, outer, inner, out):
    """Faixa plana entre dois anéis com o mesmo número de pontos (a borda de um cesto, de um aro)."""
    n = len(outer)
    for j in range(n):
        k = (j + 1) % n
        b.quad(mat, [outer[j], outer[k], inner[k], inner[j]], out=out)


def slab(b, mat, c, half_u, half_v, thick, yaw=0.0, tilt=None):
    """
    Placa retangular deitada (saco dobrado, tábua solta): centro da face de baixo em `c`, girada
    `yaw` em volta do eixo vertical. `tilt` = vetor do lado `v` (para placas inclinadas).
    """
    U = Vector((math.cos(yaw), 0, -math.sin(yaw)))
    V = Vector(tilt).normalized() if tilt else Vector((math.sin(yaw), 0, math.cos(yaw)))
    N = U.cross(V).normalized()
    if N.y < 0:
        V = -V
        N = -N
    prof = [(-half_u, -half_v), (half_u, -half_v), (half_u, half_v), (-half_u, half_v)]
    AD.extrude(b, mat, prof, Vector(c) + N * (thick / 2), U, V, thick, grain='u')


# =================== pilares de pedra seca ===================
def pillar(b, x, z):
    """
    Pilar curto de pedra seca (fiadas sem argamassa, afinando um pouco para cima), a laje de pedra
    por cima e o disco guarda-rato de madeira: chanfrado embaixo (o rato não acha onde agarrar).
    """
    k = math.sqrt(2)
    AD.lathe(b, S.DRYSTONE, x, z, [(PIL_B * k, 0.0), (PIL_T * k, PIL_TOP)], n=4, smooth=False, turn=0.5)
    b.box(S.GRANITE, (x - PIL_T - 0.05, PIL_TOP, z - PIL_T - 0.05), (x + PIL_T + 0.05, CAP, z + PIL_T + 0.05),
          faces='xXzZy')
    AD.lathe(b, S.WOOD, x, z, [(0.18, CAP), (0.42, CAP + 0.05), (0.47, CAP + 0.075), (0.47, SILL - 0.01),
                               (0.43, SILL - 0.003), (0.18, SILL - 0.003)], n=12, sharp=(1, 2, 3, 4))
    b.col_box((x - PIL_COL, 0, z - PIL_COL), (x + PIL_COL, UNDER, z + PIL_COL))


# =================== piso ===================
def floor(b):
    """Vigas sobre os discos, travessas, o tabuado com a tábua de borda e a colisão (laje fina)."""
    e = FX - 0.08
    for z in PIL_Z:   # vigas mestras ao longo de x, cada uma sobre uma fileira de pilares
        ym = (SILL + BOARDS) / 2
        AD.chamfer_beam(b, S.DARK, (-e, ym, z), (e, ym, z), 0.2, BOARDS - SILL, cut=0.2)
    for x in PIL_X:   # travessas ao longo de z, por cima das vigas (sustentam a soleira em balanço)
        b.box(S.DARK, (x - 0.07, BOARDS - 0.07, FZB + 0.06), (x + 0.07, BOARDS, FZF - 0.04), along='z', faces='xXyzZ')
    b.box(S.WOOD, (-FX, BOARDS, FZB), (FX, FLOOR, FZF), along='x')
    b.box(S.DARK, (-FX, BOARDS - 0.03, FZF - 0.05), (FX, FLOOR - 0.005, FZF + 0.01), along='x', faces='xXyZ')
    # A colisão vai até o patamar: o vão de um palmo é estreito demais para ela cair nele
    b.col_box((-FX, UNDER, FZB), (FX, FLOOR, LZ0))
    # Tábua solta fazendo a ponte até o patamar
    for i, x in enumerate((-0.42, 0.0, 0.42)):
        y = FLOOR + 0.004 * i
        b.box(S.WOOD, (x - 0.2, y, FZF - 0.12), (x + 0.2, y + 0.04, LZ0 + 0.14), along='z', faces='xXzZY')


# =================== corpo de tábuas ===================
def wall_boards(b):
    """Paredes de tábuas de pé, travessas aparentes, pilares chanfrados e as tábuas trocadas."""
    rect = (-BX, -BZ, BX, BZ)
    b.frame(rect, FLOOR, PLATE, 1, 1, post=POST, post_shape='chamfer', col=False)
    b.col_box((-BX, FLOOR, -BZ), (BX, PLATE, BZ + FRONT_COL))
    for x in (0.0,):
        b.post(x, -BZ, FLOOR, PLATE, size=POST, col=False, shape='chamfer')
    for sx in (1, -1):
        b.post(sx * BX, 0.0, FLOOR, PLATE, size=POST, col=False, shape='chamfer')
        b.post(sx * (DOOR_X + 0.07), BZ, FLOOR, PLATE, size=0.14, col=False, shape='chamfer')
    # Panos de tábua
    b.wall((-BX, -BZ), (BX, -BZ), FLOOR, PLATE, S.WOOD)
    for sx in (1, -1):
        b.wall((sx * BX, -BZ), (sx * BX, BZ), FLOOR, PLATE, S.WOOD)
        b.wall((sx * BX, BZ), (sx * DOOR_X, BZ), FLOOR, PLATE, S.WOOD)
    b.wall((-DOOR_X, BZ), (DOOR_X, BZ), DOOR_Y1, PLATE, S.WOOD)
    # Travessas aparentes (nuki) nos quatro lados; na frente, interrompidas pela porta
    h = 0.05
    for y in NUKI:
        b.box(S.DARK, (-BX, y - h, -BZ - 0.04), (BX, y + h, -BZ), along='x', faces='xXyYz')
        for sx in (1, -1):
            xa, xb = sorted((sx * BX, sx * (BX + 0.04)))
            b.box(S.DARK, (xa, y - h, -BZ), (xb, y + h, BZ), along='z', faces='zZyY' + ('X' if sx > 0 else 'x'))
            if y < DOOR_Y1:
                xa, xb = sorted((sx * BX, sx * (DOOR_X + 0.14)))
                b.box(S.DARK, (xa, y - h, BZ), (xb, y + h, BZ + 0.04), along='x', faces='xXyYZ')
            else:
                b.box(S.DARK, (-BX, y - h, BZ), (BX, y + h, BZ + 0.04), along='x', faces='xXyYZ')
    with b.details():
        # Tábuas trocadas (mais escuras, novas) na parede de trás e na do lado esquerdo
        for x0, w, y0, y1 in ((-1.1, 0.24, FLOOR + 0.1, FLOOR + 1.6), (0.55, 0.2, FLOOR + 0.9, PLATE - 0.15)):
            b.box(S.DARK, (x0, y0, -BZ - 0.012), (x0 + w, y1, -BZ), along='y', faces='xXyYz')
        b.box(S.DARK, (-BX - 0.012, FLOOR + 0.2, 0.35), (-BX, FLOOR + 1.5, 0.58), faces='zZyYx')
    for sx in (1, -1):
        vent(b, sx)


def vent(b, sx):
    """Respiro alto na parede do lado: moldura escura, fundo escuro e grade de bambu."""
    y0, y1, hz = NUKI[1] + 0.12, NUKI[1] + 0.5, 0.36
    x = sx * BX
    b.quad(S.DARK, [(x + sx * 0.004, y0, -hz), (x + sx * 0.004, y0, hz), (x + sx * 0.004, y1, hz),
                    (x + sx * 0.004, y1, -hz)], out=(sx, 0, 0))
    xa, xb = sorted((x, x + sx * 0.06))
    fx = 'X' if sx > 0 else 'x'
    b.box(S.DARK, (xa, y0 - 0.06, -hz - 0.06), (xb, y0, hz + 0.06), along='z', faces='yYzZ' + fx)
    b.box(S.DARK, (xa, y1, -hz - 0.06), (xb, y1 + 0.06, hz + 0.06), along='z', faces='yYzZ' + fx)
    for s in (1, -1):
        b.box(S.DARK, (xa, y0, s * hz), (xb, y1, s * (hz + 0.06)), faces='zZ' + fx)
    with b.details():
        for i in range(5):
            z = -hz + 2 * hz * (i + 1) / 6
            AD.column(b, S.BAMBOO, x + sx * 0.03, z, y0, y1, 0.018, n=5)


def door(b):
    """
    Porta de duas folhas de tábua entre os batentes, com a soleira e a verga; a tranca de madeira
    (kannuki) atravessada em três suportes e o cadeado de madeira (kura-jō) no meio, de cunha.
    Nada passa de FRONT_COL para fora da parede (a colisão do corpo cobre).
    """
    z = BZ
    b.quad(S.DARK, [(-DOOR_X, DOOR_Y0, z - 0.06), (DOOR_X, DOOR_Y0, z - 0.06), (DOOR_X, DOOR_Y1, z - 0.06),
                    (-DOOR_X, DOOR_Y1, z - 0.06)], out=(0, 0, 1))
    # Soleira e verga, saindo dos dois lados
    b.box(S.DARK, (-DOOR_X - 0.2, FLOOR, z - 0.05), (DOOR_X + 0.2, DOOR_Y0, z + 0.08), along='x', faces='xXYZ')
    b.box(S.DARK, (-DOOR_X - 0.3, DOOR_Y1, z - 0.05), (DOOR_X + 0.3, DOOR_Y1 + 0.13, z + 0.07), along='x',
          faces='xXyYZ')
    # Folhas: tábuas de pé (a textura) com três sarrafos cada e a fresta do meio
    for s in (1, -1):
        xa, xb = sorted((s * 0.008, s * (DOOR_X - 0.01)))
        b.box(S.WOOD, (xa, DOOR_Y0, z - 0.05), (xb, DOOR_Y1, z), faces='Z' + ('x' if s > 0 else 'X'))
        for y in (DOOR_Y0 + 0.2, (DOOR_Y0 + DOOR_Y1) / 2 - 0.25, DOOR_Y1 - 0.22):
            b.box(S.DARK, (xa + 0.03, y - 0.045, z), (xb - 0.03, y + 0.045, z + 0.025), along='x', faces='xXyYZ')
    # Tranca: três suportes (dois nos batentes e um no meio) e a barra grossa por cima
    ym = (DOOR_Y0 + DOOR_Y1) / 2 + 0.08
    for x in (-(DOOR_X + 0.07), 0.0, DOOR_X + 0.07):
        b.box(S.DARK, (x - 0.06, ym - 0.12, z), (x + 0.06, ym + 0.1, z + 0.11), faces='xXyYZ')
    b.box(S.WOOD, (-DOOR_X - 0.3, ym - 0.06, z + 0.025), (DOOR_X + 0.3, ym + 0.06, z + 0.105), along='x', faces='xXyYZ')
    with b.details():
        # Cadeado de madeira: caixa, a cunha atravessada e o cordão com a plaqueta
        b.box(S.DARK, (-0.09, ym + 0.06, z + 0.03), (0.09, ym + 0.26, z + 0.11), faces='xXyYZ')
        b.box(S.WOOD, (-0.13, ym + 0.13, z + 0.06), (0.13, ym + 0.18, z + 0.115), along='x', faces='xXyYZ')
        AD.rope(b, S.THATCH, [(0.1, ym + 0.15, z + 0.1), (0.15, ym - 0.05, z + 0.11), (0.14, ym - 0.2, z + 0.11)],
                0.008, n=4)
        b.box(S.WOOD, (0.09, ym - 0.36, z + 0.105), (0.19, ym - 0.2, z + 0.115), faces='xXyYZ')
        # Cravos de ferro nos sarrafos
        for s in (1, -1):
            for y in (DOOR_Y0 + 0.2, DOOR_Y1 - 0.22):
                for x in (0.12, DOOR_X - 0.1):
                    b.box(S.BRONZE, (s * x - 0.015, y - 0.015, z + 0.025), (s * x + 0.015, y + 0.015, z + 0.035),
                          faces='xXyYZ')


# =================== patamar e escada de pedra ===================
def landing(b):
    """
    Patamar de pedra seca na altura do piso, com as faces de fora em talude (mais largo no pé), as
    lajes de cima com as frestas, e a escada de cinco degraus descendo para a direita ao longo da
    fachada (blocos de pedra seca com o piso de laje).
    """
    top = FLOOR - 0.08
    bat = 0.1   # quanto o pé avança além do topo (só visual: a colisão é o bloco do topo)
    lo = [(-LX - bat, LZ0), (LX + bat, LZ0), (LX + bat, LZ1 + bat), (-LX - bat, LZ1 + bat)]
    hi = [(-LX, LZ0), (LX, LZ0), (LX, LZ1), (-LX, LZ1)]
    c = Vector((0, 0, (LZ0 + LZ1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        pts = [(lo[i][0], 0, lo[i][1]), (lo[j][0], 0, lo[j][1]), (hi[j][0], top, hi[j][1]), (hi[i][0], top, hi[i][1])]
        mid = (Vector(pts[0]) + Vector(pts[1])) / 2 - c
        mid.y = 0
        b.quad(S.DRYSTONE, pts, out=mid)
    b.quad(S.DRYSTONE, [(x, top, z) for x, z in hi], out=(0, 1, 0))
    # Lajes de cima, de tamanhos diferentes, com as frestas
    d = LZ1 - LZ0 + 0.04
    slabs = [(-LX - 0.04, -0.03, -0.05, 1.3), (-0.02, -0.03, LX + 0.04, 0.95), (-0.02, 0.98, LX + 0.04, 1.3),
             (-LX - 0.04, 1.33, 0.4, d), (0.43, 1.33, LX + 0.04, d)]
    for x0, z0, x1, z1 in slabs:
        b.box(S.GRANITE, (x0, top, LZ0 + z0), (x1, FLOOR, LZ0 + z1), along='x', faces='xXzZY')
    b.col_box((-LX, 0, LZ0), (LX, FLOOR, LZ1))
    # Escada: degrau i tem o piso em FLOOR - i * RISE
    n = round(FLOOR / RISE)
    hz = STAIR_W / 2
    for i in range(1, n):
        x0, x1 = LX + (i - 1) * RUN, LX + i * RUN
        y = FLOOR - i * RISE
        b.box(S.DRYSTONE, (x0, 0, STAIR_Z - hz), (x1, y - 0.07, STAIR_Z + hz), faces='zZX')
        b.box(S.GRANITE, (x0 - 0.02, y - 0.07, STAIR_Z - hz - 0.03), (x1 + 0.03, y, STAIR_Z + hz + 0.03), along='z',
              faces='XzZY')
    b.col_ramp((LX, FLOOR, STAIR_Z), '+x', STAIR_W, n * RUN)


# =================== telhado: remendos e cumeeira ===================
def water(side, l, t, lift=0.0):
    """Ponto no topo da palha da água `side` ('+z', '-z', '+x', '-x'), a `l` do meio e na subida t."""
    sgn = 1 if side[0] == '+' else -1
    y = EAVE_Y + ROOF_RISE * t
    if side[1] == 'z':
        p = Vector((l, y, sgn * EZ * (1 - t)))
        n = Vector((0, EZ, sgn * ROOF_RISE))
    else:
        p = Vector((sgn * (EX - EZ * t), y, l))
        n = Vector((sgn * ROOF_RISE, EZ, 0))
    return p + n.normalized() * lift


def patch(b, side, poly, lift=0.022, k=0.85, du=0.31, dv=0.13):
    """
    Remendo de palha mais nova: uma almofada um pouco mais alta que a palha velha, de contorno
    torto (`poly` = [(l, t), ...], convexo), com as fiadas desencontradas das de volta (a textura em
    outra escala e deslocada), e uma vara de bambu atravessada que a prende.
    """
    lo = [water(side, l, t) for l, t in poly]
    hi = [water(side, l, t, lift) for l, t in poly]
    t0 = min(t for _, t in poly)
    slope = math.hypot(EZ, ROOF_RISE)                  # metros de água por unidade de t
    uvs = [(l / T + du, dv + (t - t0) * slope * k / T) for l, t in poly]
    n = (hi[1] - hi[0]).cross(hi[2] - hi[0])
    b.quad(S.THATCH, hi, uvs, out=n if n.y > 0 else -n)
    c = sum(hi, Vector()) / len(hi)
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        b.quad(S.THATCH, [lo[i], lo[j], hi[j], hi[i]], out=(hi[i] + hi[j]) / 2 - c)
    with b.details():
        ls = [l for l, _ in poly]
        tm = sum(t for _, t in poly) / len(poly)
        ends = [water(side, min(ls) - 0.1, tm, lift + 0.025), water(side, max(ls) + 0.1, tm, lift + 0.025)]
        AD.rope(b, S.BAMBOO, ends, 0.022, n=5, caps=True)


def ridge_cap(b, ridge_y):
    """
    Duas tábuas em V cobrindo a cumeeira de palha (assentadas na palha, um pouco além das pontas
    da cumeeira), com as pontas fechadas, duas amarras e a vara de bambu comprida por cima.
    """
    y1 = ridge_y - ROOF['ridge'][1]                 # topo da palha na cumeeira
    L = EX - EZ + 0.24
    half = 0.42
    apex, foot = y1 + 0.2, y1 - half * math.tan(PITCH) + 0.02
    for sz in (1, -1):
        b.quad(S.WOOD, [(-L, apex, 0), (L, apex, 0), (L, foot, sz * half), (-L, foot, sz * half)], out=(0, 1, sz))
        b.quad(S.DARK, [(-L, foot, sz * half), (L, foot, sz * half), (L, foot - 0.035, sz * half),
                        (-L, foot - 0.035, sz * half)], out=(0, 0, sz))
    for sx in (1, -1):
        b.quad(S.WOOD, [(sx * L, apex, 0), (sx * L, foot, half), (sx * L, foot, -half)], out=(sx, 0, 0))
    with b.details():
        for x in (-L + 0.25, L - 0.25):
            AD.rope(b, S.DARK, [(x, foot - 0.02, half + 0.02), (x, apex + 0.025, 0), (x, foot - 0.02, -half - 0.02)],
                    0.018, n=4)
        AD.rope(b, S.BAMBOO, [(-L - 0.12, apex + 0.04, 0), (L + 0.12, apex + 0.04, 0)], 0.035, n=6, caps=True)


# =================== coisas dos lados ===================
def folded_sack(b, c, hu, hv, th, yaw):
    """
    Saco de palha vazio (kamasu) dobrado no chão: uma almofada baixa, de bordas arredondadas e o
    meio estufado. A textura da palha vai miúda e entre as faixas (não parece tábua).
    """
    c = Vector(c)
    U = Vector((math.cos(yaw), 0, -math.sin(yaw)))
    V = Vector((math.sin(yaw), 0, math.cos(yaw)))

    def P(u, v, y):
        return c + U * (u * hu) + V * (v * hv) + UP * y

    def uv(u, v):
        return (u * hu / T * 1.3, 0.37 + v * hv / T * 0.22)

    ring = [(-1, -1), (0, -1.06), (1, -1), (1.04, 0), (1, 1), (0, 1.06), (-1, 1), (-1.04, 0)]
    edge = th * 0.55
    for i in range(8):
        (ua, va), (ub, vb) = ring[i], ring[(i + 1) % 8]
        out = (P(ua, va, 0) + P(ub, vb, 0)) / 2 - c
        out.y = 0
        b.quad(S.THATCH, [P(ua * 0.96, va * 0.96, 0), P(ub * 0.96, vb * 0.96, 0), P(ub, vb, edge), P(ua, va, edge)],
               [uv(ua, 0), uv(ub, 0), uv(ub, 0.12), uv(ua, 0.12)], out=out)
        b.quad(S.THATCH, [P(ua, va, edge), P(ub, vb, edge), P(0, 0, th)], [uv(ua, va), uv(ub, vb), uv(0, 0)],
               out=(0, 1, 0))


def slumped_sack(b, x, z, h=0.55):
    """Saco de grão quase vazio largado em pé: fundo bojudo, a boca amarrada e a ponta caída."""
    prof = [(0.0, 0.16), (0.12, 0.25), (0.35, 0.23), (0.62, 0.15), (0.8, 0.07), (0.86, 0.065), (1.0, 0.11)]
    axis_lathe(b, S.THATCH, (x, 0.025, z), (x + 0.04, h, z + 0.07), prof, 8, caps='both', weave=0.6)
    with b.details():
        axis_lathe(b, S.DARK, (x + 0.035, h * 0.8, z + 0.056), (x + 0.036, h * 0.86, z + 0.06),
                   [(0, 0.075), (1, 0.072)], 6)


def sacks(b, x, z, pillar_x):
    """
    Lado esquerdo: sacos de palha (kamasu) vazios, três dobrados e empilhados e um largado em pé
    atrás da pilha; e a peneira grande (furui) encostada na face de fora do pilar de trás.
    """
    y = 0.0
    for hu, hv, th, yaw, dx, dz in ((0.48, 0.32, 0.08, 0.08, 0.0, 0.0), (0.46, 0.3, 0.075, -0.17, 0.03, -0.02),
                                    (0.44, 0.31, 0.07, 0.32, -0.04, 0.03)):
        folded_sack(b, (x + dx, y, z + dz), hu, hv, th, yaw)
        y += th * 0.8
    with b.details():   # amarras de corda no saco de cima
        yaw = 0.32
        c = Vector((x - 0.04, y - 0.056 + 0.055, z + 0.03))
        U = Vector((math.cos(yaw), 0, -math.sin(yaw)))
        V = Vector((math.sin(yaw), 0, math.cos(yaw)))
        for f in (-0.25, 0.25):
            AD.rope(b, S.DARK, [c + U * (f * 0.8) - V * 0.33 - UP * 0.03, c + U * (f * 0.8) + UP * 0.012,
                                c + U * (f * 0.8) + V * 0.33 - UP * 0.03], 0.012, n=4)
    slumped_sack(b, x + 0.12, z - 0.52)
    # Peneira: aro de madeira e o fundo de bambu trançado; de pé, deitando contra o pilar (+x)
    r, h = 0.44, 0.1
    axis = Vector((-1.0, 0.3, 0.0)).normalized()   # o fundo olha para fora (-x) e um pouco para cima
    up = axis.cross(Vector((0, 0, 1)))              # o "alto" da peneira, no plano dela (deita para +x)
    top_x = pillar_x - 0.03                          # a borda de cima encosta no pilar
    c0 = Vector((top_x - up.x * r, up.y * r + 0.01, z + 0.32))
    outer = axis_lathe(b, S.WOOD, c0, c0 + axis * h, [(0, r), (1, r)], 14)
    inner = axis_lathe(b, S.WOOD, c0, c0 + axis * h, [(0, r - 0.025), (1, r - 0.025)], 14, inward=True)
    annulus(b, S.WOOD, outer[-1], inner[-1], axis)
    annulus(b, S.WOOD, outer[0], inner[0], -axis)
    mesh = [p + axis * 0.03 for p in inner[0]]
    uvs = [(0.5 + 0.3 * math.cos(2 * math.pi * j / 14), 0.5 + 0.3 * math.sin(2 * math.pi * j / 14)) for j in range(14)]
    b.quad(S.BAMBOO, mesh, uvs, out=axis)
    b.quad(S.BAMBOO, mesh, uvs, out=-axis)
    b.col_box((x - 0.55, 0, z - 0.8), (pillar_x, 0.9, z + 0.78))


def basket(b, base, axis, r0=0.17, r1=0.23, h=0.34, n=10):
    """Cesto de bambu vazio (sem tampa): por fora, por dentro, o fundo e a borda escura."""
    base, axis = Vector(base), Vector(axis).normalized()
    top = base + axis * h
    outer = axis_lathe(b, S.BAMBOO, base, top, [(0, r0 * 0.82), (0.12, r0), (0.6, r0 + (r1 - r0) * 0.7), (1, r1)], n,
                       caps='start', weave=3.0)
    inner = axis_lathe(b, S.BAMBOO, base, top, [(0.08, r0 - 0.02), (1, r1 - 0.02)], n, inward=True, weave=3.0)
    b.quad(S.BAMBOO, inner[0], out=axis)
    annulus(b, S.DARK, outer[-1], inner[-1], axis)
    with b.details():   # aro de reforço no meio
        f = 0.55
        axis_lathe(b, S.DARK, base + axis * (h * f - 0.02), base + axis * (h * f + 0.02),
                   [(0, r0 + (r1 - r0) * 0.64 + 0.008), (1, r0 + (r1 - r0) * 0.66 + 0.008)], n)


def baskets(b, x, z):
    """Lado direito: cestos vazios, dois em pé um dentro do outro, um terceiro em pé e um tombado."""
    basket(b, (x - 0.15, 0.0, z - 0.25), (0, 1, 0))
    basket(b, (x - 0.15, 0.2, z - 0.25), (0, 1, 0), r0=0.15, r1=0.205, h=0.3)
    basket(b, (x + 0.27, 0.0, z + 0.05), (0, 1, 0), r0=0.15, r1=0.2, h=0.3)
    # Tombado: o eixo sobe o bastante para a lateral do cesto (que abre para a boca) ficar no chão
    lean = math.atan2(0.23 - 0.17, 0.34)
    d = Vector((0.6, 0.0, 0.8))
    tip = d * math.cos(lean) + UP * math.sin(lean)
    basket(b, (x - 0.3, 0.18, z + 0.2), tip)
    b.col_box((x - 0.5, 0, z - 0.5), (x + 0.5, 0.55, z + 0.62))


# =================== montagem ===================
def build():
    b = Building('terrace-granary')
    for x in PIL_X:
        for z in PIL_Z:
            pillar(b, x, z)
    floor(b)
    wall_boards(b)
    door(b)
    landing(b)

    roof = b.roof((-BX, -BZ, BX, BZ), PLATE, ROOF, hip=1.0, axis='x', gable_mat=S.DARK, detail=True)
    ridge_cap(b, roof['ridge_y'])
    # Remendos de palha mais nova nas águas
    patch(b, '+z', [(-1.55, 0.3), (-0.7, 0.28), (-0.45, 0.4), (-0.6, 0.58), (-1.35, 0.6), (-1.65, 0.45)])
    patch(b, '+z', [(0.5, 0.46), (1.05, 0.44), (1.2, 0.56), (1.0, 0.68), (0.45, 0.62)])
    patch(b, '+x', [(-0.8, 0.3), (0.2, 0.32), (0.4, 0.46), (0.1, 0.58), (-0.7, 0.55)])
    patch(b, '-z', [(0.0, 0.3), (1.0, 0.27), (1.2, 0.42), (0.95, 0.62), (0.15, 0.6)])
    patch(b, '-x', [(-0.1, 0.4), (0.6, 0.42), (0.6, 0.6), (0.05, 0.63)])

    sacks(b, -2.75, -1.45, -PIL_X[-1] - PIL_COL - 0.03)
    baskets(b, 2.45, -1.3)

    eave_low = roof['eave_y'] - TH * 1.06
    print(f'TERRACE_GRANARY piso={FLOOR:.2f} livre_embaixo={UNDER:.2f} placa={PLATE:.2f} '
          f'beiral={roof["eave_y"]:.2f} palha_mais_baixa={eave_low:.2f} (sobre o piso {eave_low - FLOOR:.2f}) '
          f'aba={roof["lip_y"]:.2f} (sobre o patamar {roof["lip_y"] - FLOOR:.2f}) cumeeira={roof["ridge_y"]:.2f} m')
    return b


CLOSE = [
    ('door', dict(az=18, el=8, center=(0.0, FLOOR + 1.0, BZ + 0.3), size=3.0)),
    ('landing', dict(az=40, el=12, center=(1.2, 1.0, 2.9), size=4.6)),
    ('pillars', dict(az=60, el=3, center=(0.4, 0.8, 0.0), size=4.2)),
    ('sacks', dict(az=-60, el=12, center=(-2.45, 0.45, -1.2), size=2.2)),
    ('baskets', dict(az=70, el=14, center=(2.4, 0.35, -1.1), size=1.8)),
    ('roof', dict(az=30, el=34, center=(0.4, 4.7, 0.6), size=6.4)),
    ('back', dict(az=200, el=10, center=(0.0, 2.8, -1.0), size=7.0)),
]

finish(build(), budget=BUDGET, closeups=CLOSE)
