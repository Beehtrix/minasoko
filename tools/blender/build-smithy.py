"""
Forja de Homura (kajiya): a oficina de um ferreiro da vila da encosta do vulcão. Duas peças no
mesmo .glb, cada uma com a origem no centro da própria base:

  smithy         casa térrea de 4 x 3 vãos (7,3 x 5,5 m de paredes), com a cumeeira ao longo de x.
                 Rodapé grosso de pedra de lava (basalto) com juntas de barro vermelho, saia de
                 tábua escura com mata-juntas e barro queimado em cima. A fachada (+z) é quase toda
                 aberta: um vão largo de dois vãos (3,5 m livres, sem pilar no meio) sob uma verga
                 pesada, com a grade de respiro da fumaça por cima e um noren curto com o brasão da
                 forja; as duas portas de correr de tábua estão abertas, empurradas para a frente dos
                 vãos dos lados. Dentro, no chão de terra batida: a fornalha de barro arredondada com a
                 boca acesa (brasas) e o leito de carvão em cima, a coifa de barro e a chaminé que
                 atravessa o forro e a água de trás do telhado (pedra de lava por fora, com o colar de
                 barro e o chapéu de telha); o fole de caixa (fuigo) ao lado, as duas tinas de água, a
                 bigorna (kanatoko) num toco cintado, com a barra em brasa e a tenaz em cima, e a
                 marreta encostada; ferramentas penduradas na parede do fundo (tenazes, martelos,
                 atiçador) e as foices e enxadas feitas para os lavradores na parede da esquerda.
                 Telhado de telha pesado em irimoya, com a cinza do vulcão assentada no alto das águas
                 e na cumeeira (mais clara). Por fora: o monte de carvão encostado na parede da
                 esquerda e o feixe de barras de ferro amarrado, encostado na da direita.
  quench-trough  cuba comprida de pedra de lava (2 x 0,64 m), sobre dois calços, cheia de água
                 escura, com a tenaz atravessada na borda; ao lado, o banco de amolar com a pedra de
                 amolar no suporte e o balde da água.

Kit 2 (detalhado): pilares chanfrados, pedras de base, mata-juntas, janelas de ripas, telhas
redondas com os discos do beiral, cumeeira em camadas com as telhas de demônio, caibros, a grade de
respiro, a cinza assentada (malha própria, de granito claro), brasas (laca), ferragens (bronze).

Jogo: a Nagi ENTRA andando pelo vão da frente (3,5 m de largura; a verga fica a 2,3 m e a laje de
colisão do telhado a ~2,45 m do chão; ela tem 1,8 m) e anda pelo chão de terra. As paredes seguram;
a fornalha (com a coifa), o fole com as tinas e a bigorna têm colisão. Do chão ela se pendura no
beiral em qualquer lado (aba de colisão a ~2,9 m), sobe e anda pelas águas da frente e de trás até
a cumeeira (pelas pontas, até a empena do irimoya). O monte de carvão é uma rampa: ela sobe nele.
O feixe de barras é uma rampa íngreme (ela não sobe). A cuba e o banco de amolar são sólidos.
No telhado, a chaminé é sólida até a ponta do chapéu, com a aba do chapéu (na altura da cabeça dela).

Rodar:  blender -b -P tools/blender/build-smithy.py   (ou: npm run assets:build -- smithy)
Gera:   assets-src/smithy.blend, frontend/public/assets/models/smithy.glb,
        docs/previews/smithy.png (e os closes smithy-*.png)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, _bounds, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
NX, NZ = 4, 3                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes (3,64 x 2,73)
PLATE = 2.9                        # topo das paredes: aba de colisão do beiral a ~2,9 m, laje a ~2,45 m
TOP_BEAM = S.BEAM * 1.3            # altura da viga do topo que frame() desenha
FOOT = 0.5                         # topo do rodapé de pedra de lava
SKIRT = 1.5                        # topo da saia de tábua escura
POST = 0.18
RAIL = 2.3                         # face de baixo da verga do vão largo (e topo das portas)
LINTEL = 0.16                      # altura da verga
OPEN_X = K                         # pilares do vão largo em x = ±K
HIP = 0.5                          # irimoya: quatro águas até a metade da subida, empena daí para cima
OVER = 0.9
ROOF = dict(S.ROOF_TILED, overhang=OVER)
TILES = dict(tile_pitch=0.4, tile_r=0.08, rafter=(0.08, 0.1, 0.55))
INNER = 0.06                       # face de dentro das paredes, para dentro do eixo
BUDGET = {'smithy': 8000, 'quench-trough': 3000}
# Só para conferir o lado de dentro: SMITHY_CUTAWAY=1 tira o telhado e o forro e grava a prévia à parte
CUTAWAY = bool(os.environ.get('SMITHY_CUTAWAY'))

# Móveis de dentro: (x0, z0, x1, z1)
FURNACE = (-0.75, -2.07, 0.65, 0.6)        # centro x, z e meias medidas da fornalha de barro
FURNACE_H = 0.8
FORGE_COL = (-1.45, -2.73, -0.05, -1.4)    # fornalha + coifa (até o forro)
HOOD_Y0, HOOD_Y1 = 1.62, 2.35
CHIMNEY = (-1.05, -2.35, -0.45, -1.75)
CHIMNEY_TOP = 4.6
BELLOWS = (0.02, -2.62, 0.5, -1.5)
BELLOWS_H = 0.62
TUBS = [(1.05, -2.15, 0.38, 0.56), (1.7, -2.33, 0.27, 0.46)]   # x, z, raio, altura
WORK_COL = (0.0, -2.73, 1.98, -1.3)        # fole + tinas: um bloco só
ANVIL = (-0.35, -0.6)
STUMP_H = 0.42
COAL = (0.7, 2.3)                          # monte de carvão por fora da parede esquerda (z)
COAL_H, COAL_RUN = 0.72, 1.0
BARS = (-2.35, -1.05)                      # feixe de barras por fora da parede direita (z)


# =================== ajudantes ===================
class Bay:
    """
    Um vão de parede visto de fora: `u` corre da esquerda para a direita de quem olha (0 a L),
    `d` sai da parede para fora (metros) e `y` é a altura.
    """

    def __init__(self, a, c):
        a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
        n = UP.cross(c3 - a3).normalized()
        if n.dot((a3 + c3) / 2) < 0:
            n = -n
        right = UP.cross(n)
        if (c3 - a3).dot(right) < 0:
            a3, c3 = c3, a3
        self.o, self.r, self.n, self.L = a3, right, n, (c3 - a3).length

    def p(self, u, y, d=0.0):
        return self.o + self.r * u + self.n * d + UP * y

    def ends(self):
        q = self.p(self.L, 0)
        return (self.o.x, self.o.z), (q.x, q.z)

    def box(self, b, mat, u0, u1, y0, y1, d0, d1, along='y', bottom=True, top=True, back=False):
        """Caixa no vão, sem a face encostada na parede (`back`: desenha ela também)."""
        p0, p1 = self.p(u0, y0, d0), self.p(u1, y1, d1)
        lo = tuple(min(p0[k], p1[k]) for k in range(3))
        hi = tuple(max(p0[k], p1[k]) for k in range(3))
        k = 0 if abs(self.n.x) > 0.5 else 2
        face = ('X' if self.n[k] < 0 else 'x') if k == 0 else ('Z' if self.n[k] < 0 else 'z')
        faces = ''.join(f for f in 'xXyYzZ' if (back or f != face) and (bottom or f != 'y') and (top or f != 'Y'))
        if along == 'u':
            along = 'x' if abs(self.r.x) > 0.5 else 'z'
        b.box(mat, lo, hi, along=along, faces=faces)

    def quad(self, b, mat, u0, u1, y0, y1, d, out=1):
        b.quad(mat, [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)], out=self.n * out)


def SOOT_UV(u, v):
    """UV de fuligem: um ponto escuro da madeira, quase sem variar (preto chapado)."""
    return (0.31 + u * 0.004, 0.47 + v * 0.004)


def soot(b, pts, out):
    """Mancha de fuligem: face de madeira escura com a textura encolhida num ponto."""
    pts = [Vector(p) for p in pts]
    AD._emit(b.mb(S.DARK), pts, [SOOT_UV(p.x, p.y + p.z) for p in pts], out)


def coal_uv(u, v):
    """UV do carvão: o ponto mais escuro da pedra de lava (um preto quase neutro, chapado)."""
    return (0.344 + u * 0.003, 0.406 + v * 0.003)


def flatten(b, mat, start, uv=coal_uv):
    """Troca o UV das faces de `mat` criadas desde `start` por um ponto chapado da textura."""
    mb = b.mb(mat)
    for i in range(start, len(mb.faces)):
        mb.uvs[i] = [uv(k * 0.3, k * 0.2) for k in range(len(mb.uvs[i]))]


def poly(b, mat, pts, out):
    """Face plana de vários lados (convexa), com a textura projetada em metros."""
    pts = [Vector(p) for p in pts]
    n = Vector(out).normalized()
    if abs(n.y) > 0.7:
        uvs = [(p.x / T, p.z / T) for p in pts]
    else:
        t = UP.cross(n).normalized()
        uvs = [(p.dot(t) / T, p.y / T) for p in pts]
    AD._emit(b.mb(mat), pts, uvs, out)


def sup_ring(cx, cz, hx, hz, y, n=16, p=3.0):
    """Anel de superelipse (retângulo de cantos redondos) em volta de (cx, cz), na altura y."""
    pts = []
    for j in range(n):
        a = 2 * math.pi * (j + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        pts.append(Vector((cx + hx * math.copysign(abs(c) ** (2 / p), c), y,
                           cz + hz * math.copysign(abs(s) ** (2 / p), s))))
    return pts


def sup_body(b, mat, cx, cz, hx, hz, levels, n=16, p=3.0, flat=False):
    """
    Corpo de barro moldado: anéis de superelipse (escala, y) de baixo para cima, sombreado liso.
    `flat`: a textura encolhida num ponto (fuligem: um preto chapado, sem veio).
    """
    P = [sup_ring(cx, cz, hx * k, hz * k, y, n, p) for k, y in levels]
    per = 2 * (hx + hz) * 1.7
    dist = [0.0]
    for (ka, ya), (kb, yb) in zip(levels, levels[1:]):
        dist.append(dist[-1] + math.hypot((ka - kb) * hx, yb - ya))
    UV = [[(j * per / n / T, dist[i] / T) for j in range(n + 1)] for i in range(len(levels))]
    if flat:
        UV = [[SOOT_UV(u, v) for u, v in row] for row in UV]
    AD.grid(b, mat, P, UV, smooth=True, closed=True, inside=(cx, P[0][0].y, cz))
    return P


def frustum(b, mat, lo_rect, hi_rect, y0, y1, faces='xXzZ'):
    """Tronco entre dois retângulos (x0, z0, x1, z1) em y0 e y1 (coifa, chaminé que afina)."""
    (a0, b0, c0, d0), (a1, b1, c1, d1) = lo_rect, hi_rect
    sides = {
        'z': ((c0, b0, c1, b1), (a0, b0, a1, b1), (0, 0, -1)),
        'Z': ((a0, d0, a1, d1), (c0, d0, c1, d1), (0, 0, 1)),
        'x': ((a0, b0, a1, b1), (a0, d0, a1, d1), (-1, 0, 0)),
        'X': ((c0, d0, c1, d1), (c0, b0, c1, b1), (1, 0, 0)),
    }
    for key, ((px0, pz0, px1, pz1), (qx0, qz0, qx1, qz1), out) in sides.items():
        if key in faces:
            b.quad(mat, [(px0, y0, pz0), (qx0, y0, qz0), (qx1, y1, qz1), (px1, y1, pz1)], out=out)
    if 'Y' in faces:
        b.quad(mat, [(a1, y1, b1), (c1, y1, b1), (c1, y1, d1), (a1, y1, d1)], out=(0, 1, 0))
    if 'y' in faces:
        b.quad(mat, [(a0, y0, b0), (c0, y0, b0), (c0, y0, d0), (a0, y0, d0)], out=(0, -1, 0))


def roof_y(z):
    """Altura do topo das águas da frente/de trás a `z` (sem o levantar dos cantos): a conta de Building.roof."""
    o = ROOF
    ez = Z1 + OVER
    rise = math.tan(o['pitch']) * ez
    tw = OVER / ez

    def prof(t):
        return rise * ((1 - o['sag']) * t + o['sag'] * t * t)
    eave_y = PLATE + o['thickness'] - prof(tw)
    return eave_y + prof(1 - abs(z) / ez)


def tongs(b, x, y, z, length=0.62, open_=0.04, axis=(1, 0, 0)):
    """Tenaz pendurada pela ponta dos cabos em (x, y, z): duas hastes que se cruzam e a boca embaixo."""
    ax = Vector(axis)
    top = Vector((x, y, z))
    piv = top - UP * (length * 0.72)
    end = top - UP * length
    for s, dz in ((1, 0.0), (-1, 0.014)):
        off = Vector((0, 0, dz))
        AD.chamfer_beam(b, S.BRONZE, top + ax * (s * 0.025) + off, piv - ax * (s * 0.012) + off, 0.018, 0.018, ends=False)
        AD.chamfer_beam(b, S.BRONZE, piv - ax * (s * 0.012) + off, end + ax * (s * open_) + off, 0.024, 0.02)


def hammer(b, x, y, z, handle=0.5, head=0.16, r=0.035):
    """Martelo pendurado de cabeça para cima: cabeça de ferro deitada em x e o cabo descendo."""
    AD.chamfer_beam(b, S.WOOD, (x, y - 0.02, z), (x, y - handle, z), 0.03, 0.026)
    AD.chamfer_beam(b, S.BRONZE, (x - head / 2, y, z), (x + head / 2, y, z), r * 2, r * 2)


# =================== paredes ===================
def skirt_bay(b, bay, battens=True):
    """Vão fechado por fora: saia de tábua escura (com mata-juntas) e barro queimado até a viga do topo."""
    a, c = bay.ends()
    b.wall(a, c, FOOT, SKIRT, S.DARK)
    b.wall(a, c, SKIRT, PLATE, S.EARTH)
    bay.box(b, S.DARK, 0.0, bay.L, SKIRT - 0.04, SKIRT + 0.05, 0.0, 0.05, along='u')
    if battens:
        with b.details():
            n = max(2, round(bay.L / 0.55))
            for k in range(1, n):
                u = bay.L * k / n
                bay.box(b, S.DARK, u - 0.026, u + 0.026, FOOT, SKIRT - 0.04, 0.0, 0.028, bottom=False, top=False)


def renji_window(b, bay, y0, y1, width=1.0, bars=7):
    """Janela de ripas (renji-mado): moldura, peitoril e ripas de pé, com o escuro de dentro atrás."""
    u0, u1 = (bay.L - width) / 2, (bay.L + width) / 2
    fw = 0.07
    bay.quad(b, S.DARK, u0, u1, y0, y1, 0.008)
    bay.box(b, S.DARK, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.07, along='u')
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.06, y0, 0.0, 0.1, along='u')
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.07, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + width * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - 0.024, u + 0.024, y0, y1, 0.01, 0.048, bottom=False, top=False)


def inner_face(b, mat, a, c, y0, y1, inward):
    """Face de dentro de uma parede, de `a` a `c` (pontos de planta já recuados), olhando para `inward`."""
    b.quad(mat, [(a[0], y0, a[1]), (c[0], y0, c[1]), (c[0], y1, c[1]), (a[0], y1, a[1])], out=inward)


def walls(b):
    """Estrutura, rodapé de pedra de lava, saia de tábua e barro; faces de dentro; colisão das paredes."""
    rect = (-X1, -Z1, X1, Z1)
    b.frame(rect, FOOT, PLATE, 1, 1, sill=False, col=False, post=POST, post_shape='chamfer')
    back_x = [-X1 + K * i for i in range(NX + 1)]
    side_z = [-Z1 + K * i for i in range(NZ + 1)]
    for x in back_x[1:-1]:
        b.post(x, -Z1, FOOT, PLATE, size=POST, col=False, shape='chamfer')
    for z in side_z[1:-1]:
        for sx in (1, -1):
            b.post(sx * X1, z, FOOT, PLATE, size=POST, col=False, shape='chamfer')

    # Rodapé grosso de pedra de lava: sai 0,1 m da parede, com a aresta de cima de pedra lavrada
    e = 0.11
    b.box(S.BASALT, (-X1 - e, 0, -Z1 - e), (X1 + e, FOOT, -Z1 + 0.02), along='x', faces='xXzY')
    for sx in (1, -1):
        xa, xb = sorted((sx * (X1 + e), sx * (X1 - 0.02)))
        b.box(S.BASALT, (xa, 0, -Z1 - e), (xb, FOOT, Z1 + e), along='z', faces=('X' if sx > 0 else 'x') + 'zZY')
        xa, xb = sorted((sx * (X1 - 0.02), sx * (OPEN_X - POST / 2)))
        b.box(S.BASALT, (xa, 0, Z1 - 0.02), (xb, FOOT, Z1 + e), along='x', faces='ZY' + ('x' if sx > 0 else 'X'))

    # Vãos por fora
    back = [Bay((back_x[i], -Z1), (back_x[i + 1], -Z1)) for i in range(NX)]
    for bay in back:
        skirt_bay(b, bay)
    for sx in (1, -1):
        for i in range(NZ):
            bay = Bay((sx * X1, side_z[i]), (sx * X1, side_z[i + 1]))
            skirt_bay(b, bay)
            if i == 1:
                renji_window(b, bay, SKIRT + 0.18, RAIL - 0.12)
    for sx in (1, -1):   # vãos dos lados da fachada (as portas abertas ficam na frente deles)
        bay = Bay((sx * X1, Z1), (sx * OPEN_X, Z1))
        skirt_bay(b, bay, battens=False)

    # Faces de dentro: barro escurecido de fuligem (a oclusão faz o resto)
    top = PLATE - TOP_BEAM
    xi, zi = X1 - INNER, Z1 - INNER
    inner_face(b, S.EARTH, (-xi, -zi), (xi, -zi), 0, top, (0, 0, 1))
    inner_face(b, S.EARTH, (-xi, -zi), (-xi, zi), 0, top, (1, 0, 0))
    inner_face(b, S.EARTH, (xi, -zi), (xi, zi), 0, top, (-1, 0, 0))
    for sx in (1, -1):
        inner_face(b, S.EARTH, (sx * xi, zi), (sx * (OPEN_X + POST / 2), zi), 0, top, (0, 0, -1))
    # Vigas do topo por dentro (frame() só desenha a face de fora)
    h = S.BEAM / 2
    b.box(S.DARK, (-X1, top, -Z1), (X1, PLATE, -Z1 + h), along='x', faces='Zy')
    b.box(S.DARK, (-X1, top, Z1 - h), (X1, PLATE, Z1), along='x', faces='zy')
    b.box(S.DARK, (-X1, top, -Z1), (-X1 + h, PLATE, Z1), along='z', faces='Xy')
    b.box(S.DARK, (X1 - h, top, -Z1), (X1, PLATE, Z1), along='z', faces='xy')

    # Colisão: uma placa por parede (as laterais cobrem os cantos) e os dois lados da fachada. A do
    # fundo é uma cunha (face de dentro a prumo, a de fora quase a prumo): 8 triângulos em vez de 12
    o, i = 0.12, 0.1
    b.col_ramp((0.0, PLATE, -Z1 + i), '-z', 2 * (X1 + o), i + o + 0.02)
    b.col_box((-X1 - o, 0, -Z1 + i), (-X1 + i, PLATE, Z1 + o))
    b.col_box((X1 - i, 0, -Z1 + i), (X1 + o, PLATE, Z1 + o))
    for sx in (1, -1):
        xa, xb = sorted((sx * (X1 - i), sx * (OPEN_X - POST / 2)))
        b.col_box((xa, 0, Z1 - i), (xb, PLATE, Z1 + 0.22))


def ceiling(b):
    """Forro de tábua escura na altura do topo das paredes, com dois tirantes e as terças à mostra."""
    b.quad(S.DARK, [(-X1, PLATE - 0.01, -Z1), (X1, PLATE - 0.01, -Z1), (X1, PLATE - 0.01, Z1), (-X1, PLATE - 0.01, Z1)],
           out=(0, -1, 0))
    for x in (-K, K):
        b.box(S.DARK, (x - 0.08, PLATE - 0.24, -Z1 + 0.06), (x + 0.08, PLATE - 0.01, Z1 - 0.06), along='z', faces='xXy')
    with b.details():
        for z in (-0.9, 0.9):
            b.box(S.DARK, (-X1 + 0.06, PLATE - 0.12, z - 0.06), (X1 - 0.06, PLATE - 0.01, z + 0.06), along='x', faces='zZy')


# =================== fachada aberta ===================
def front(b):
    """
    Vão largo de dois vãos (sem pilar no meio): pilares chanfrados sobre pedras, verga pesada que
    também leva o trilho de cima das portas, a grade de respiro da fumaça por cima, a soleira de
    pedra de lava rente ao chão e as duas portas de correr abertas, na frente dos vãos dos lados.
    """
    for sx in (1, -1):
        x = sx * OPEN_X
        b.post(x, Z1, 0.1, PLATE, size=POST, col=False, shape='chamfer')
        AD.stone_base(b, x, Z1, 0.0, 0.12, 0.17, 0.13, n=8, mat=S.BASALT)
    # Verga (kamoi) de ponta a ponta, funda: o trilho das portas corre nela
    b.box(S.DARK, (-X1 - 0.08, RAIL, Z1 - 0.08), (X1 + 0.08, RAIL + LINTEL, Z1 + 0.24), along='x')
    # Grade de respiro (ranma) entre a verga e a viga do topo, no vão largo
    y0, y1 = RAIL + LINTEL, PLATE - TOP_BEAM
    b.quad(S.DARK, [(-OPEN_X, y0, Z1 - 0.3), (OPEN_X, y0, Z1 - 0.3), (OPEN_X, y1, Z1 - 0.3), (-OPEN_X, y1, Z1 - 0.3)],
           out=(0, 0, 1))
    with b.details():
        n = 15
        for k in range(n):
            x = -OPEN_X + POST / 2 + (2 * OPEN_X - POST) * (k + 0.5) / n
            b.box(S.DARK, (x - 0.028, y0, Z1 - 0.03), (x + 0.028, y1, Z1 + 0.03), faces='xXzZ')
        b.box(S.DARK, (-OPEN_X, (y0 + y1) / 2 - 0.02, Z1 - 0.035), (OPEN_X, (y0 + y1) / 2 + 0.02, Z1 + 0.035), along='x',
              faces='zZyY')
    # Soleira de pedra de lava (5 cm: ela passa por cima) e o trilho de baixo das portas
    b.box(S.BASALT, (-OPEN_X + POST / 2, 0, Z1 - 0.12), (OPEN_X - POST / 2, 0.05, Z1 + 0.14), along='x', faces='zZY')
    for sx in (1, -1):
        xa, xb = sorted((sx * (OPEN_X + 0.04), sx * (X1 + 0.08)))
        b.box(S.DARK, (xa, 0, Z1 + 0.11), (xb, 0.05, Z1 + 0.24), along='x', faces='xXzZY')
        sliding_door(b, xa + 0.02, xb - 0.04, Z1 + 0.14, sx)
    noren(b)


def sliding_door(b, x0, x1, z, side):
    """Porta de correr de tábua, aberta: montantes e travessas escuros, cintas de ferro e o puxador."""
    y0, y1 = 0.05, RAIL - 0.005
    d = 0.05
    b.box(S.WOOD, (x0, y0, z), (x1, y1, z + d), faces='xXYZz')
    dd = z + d
    for xa, xb in ((x0, x0 + 0.08), (x1 - 0.08, x1)):
        b.box(S.DARK, (xa, y0, dd), (xb, y1, dd + 0.025), faces='xXZY')
    with b.details():
        for ya in (y0, y0 + 0.72, y0 + 1.5, y1 - 0.09):
            b.box(S.DARK, (x0 + 0.08, ya, dd), (x1 - 0.08, ya + 0.09, dd + 0.022), along='x', faces='yYZ')
        for ya in (y0 + 0.4, y0 + 1.86):
            b.box(S.BRONZE, (x0 + 0.08, ya, dd), (x1 - 0.08, ya + 0.045, dd + 0.03), along='x', faces='yYZ')
        hx = x0 + 0.2 if side > 0 else x1 - 0.2
        b.box(S.BRONZE, (hx - 0.025, 0.95, dd), (hx + 0.025, 1.15, dd + 0.04), faces='xXyYZ')


def crest(b, c, r, mat=S.PLASTER):
    """
    Brasão da forja, chapado e olhando para +z: um aro, a chama de três línguas no meio e a
    bigorna (barra deitada com o pé) embaixo dela. Desenho próprio (de nenhum clã ou casa).
    """
    c = Vector(c)
    out = (0, 0, 1)

    def P(u, v):
        return c + Vector((u * r, v * r, 0))

    n = 12
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        b.quad(mat, [P(math.cos(a0), math.sin(a0)), P(math.cos(a1), math.sin(a1)),
                     P(0.82 * math.cos(a1), 0.82 * math.sin(a1)), P(0.82 * math.cos(a0), 0.82 * math.sin(a0))], out=out)
    # chama: a língua do meio e as duas dos lados
    b.quad(mat, [P(-0.16, -0.12), P(0.16, -0.12), P(0.06, 0.3), P(0.0, 0.6)], out=out)
    b.quad(mat, [P(-0.16, -0.12), P(0.0, 0.6), P(-0.06, 0.3)], out=out)
    for s in (1, -1):
        b.quad(mat, [P(s * 0.12, -0.12), P(s * 0.32, -0.12), P(s * 0.4, 0.3), P(s * 0.24, 0.08)], out=out)
    # bigorna
    b.quad(mat, [P(-0.5, -0.2), P(0.5, -0.2), P(0.42, -0.34), P(-0.5, -0.34)], out=out)
    b.quad(mat, [P(-0.16, -0.34), P(0.16, -0.34), P(0.24, -0.58), P(-0.24, -0.58)], out=out)


def noren(b):
    """Noren curto na verga do vão largo: vara de bambu, três panos e o brasão da forja no do meio."""
    half, z = 1.05, Z1 + 0.27
    y_top, drop = RAIL + 0.03, 0.4
    AD.rope(b, S.BAMBOO, [(-half - 0.1, y_top, z), (half + 0.1, y_top, z)], 0.02, n=5, caps=True)
    y_bar = y_top - 0.1
    for face in (1, -1):
        b.quad(S.CLOTH, [(-half, y_bar, z), (half, y_bar, z), (half, y_top, z), (-half, y_top, z)], out=(0, 0, face))
    w = 2 * half / 3
    for i in range(3):
        xa, xb = -half + w * i + 0.015, -half + w * (i + 1) - 0.015
        sway = 0.0 if i == 1 else 0.035 * (1 if i else -1)
        pts = [(xa, y_top - drop, z + sway), (xb, y_top - drop, z + sway * 0.4), (xb, y_bar, z), (xa, y_bar, z)]
        for face in (1, -1):
            b.quad(S.CLOTH, pts, out=(0, 0, face))
    crest(b, (0, y_top - 0.1 - (drop - 0.1) / 2, z + 0.006), (drop - 0.1) * 0.44)


# =================== a forja ===================
def furnace(b):
    """
    Fornalha de barro arredondada sobre um degrau de pedra de lava: o leito de carvão afundado em
    cima, com as brasas; a boca em arco na frente (pedra de lava em volta, escuro e brasas); a coifa
    de barro por cima, pendurada no forro por dois tirantes de ferro, e a chaminé.
    """
    cx, cz, hx, hz = FURNACE
    H = FURNACE_H
    b.box(S.BASALT, (cx - hx - 0.06, 0, cz - hz), (cx + hx + 0.06, 0.12, cz + hz + 0.08), faces='xXZY')
    sup_body(b, S.EARTH, cx, cz, hx, hz, [(1.0, 0.1), (0.99, 0.5), (0.96, H - 0.12)], n=16, p=3.2)
    sup_body(b, S.DARK, cx, cz, hx, hz, [(0.96, H - 0.12), (0.92, H - 0.04), (0.82, H), (0.68, H - 0.01), (0.6, H - 0.1)],
             n=16, p=3.2, flat=True)
    pit = sup_ring(cx, cz, hx * 0.6, hz * 0.6, H - 0.1, n=16, p=3.2)
    for i in range(len(pit)):
        soot(b, [pit[i], pit[(i + 1) % len(pit)], (cx, H - 0.1, cz)], (0, 1, 0))
    # Fuligem lambendo a frente, da boca para cima (segue a barriga do barro)
    def front_z(y):
        k = 0.99 + (0.96 - 0.99) * (y - 0.5) / (H - 0.12 - 0.5) if y > 0.5 else 0.99
        return cz + hz * k + 0.006
    ys = [0.5, 0.6, H - 0.11]
    ws = [0.3, 0.24, 0.34]
    for (ya, wa), (yb, wb) in zip(zip(ys, ws), zip(ys[1:], ws[1:])):
        soot(b, [(cx - wa, ya, front_z(ya)), (cx + wa, ya, front_z(ya)), (cx + wb, yb, front_z(yb)),
                 (cx - wb, yb, front_z(yb))], (0, 0, 1))
    rng = random.Random(7)
    with b.details():
        # Brasas no leito (laca: o vermelho da brasa) e carvão em volta
        for i in range(11):
            a = 2 * math.pi * i / 11 + rng.uniform(-0.2, 0.2)
            rr = rng.uniform(0.1, 0.3)
            mat = S.LACQUER if i % 3 != 2 else S.DARK
            AD.block(b, mat, (cx + rr * math.cos(a), H - 0.04 + rng.uniform(0, 0.03), cz + 0.12 + rr * 0.7 * math.sin(a)),
                     0.05, 0.04, 0.05, yaw=rng.uniform(0, 3))
        # Cano de barro do fole (tuyère) entrando pelo lado direito
        AD.rope(b, S.EARTH, [(cx + hx + 0.2, 0.42, cz - 0.1), (cx + hx - 0.05, 0.42, cz - 0.1)], 0.05, n=6, caps=True)
    # Boca em arco na frente: moldura de pedra de lava, o escuro de dentro e as brasas na soleira
    zf = cz + hz
    w, hs, y0 = 0.22, 0.3, 0.14
    arch = [(w, 0.0)] + [(w * math.cos(math.pi * k / 6), hs + w * math.sin(math.pi * k / 6)) for k in range(7)] + [(-w, 0.0)]
    outer = [(u * 1.45 if abs(u) > 1e-6 else 0.0, v * 1.0 + (0.1 if v > hs else 0.0)) for u, v in arch]
    AD.extrude(b, S.BASALT, outer, (cx, y0 - 0.02, zf + 0.005), (1, 0, 0), (0, 1, 0), 0.07)
    start = len(b.mb(S.BASALT).faces)
    AD.extrude(b, S.BASALT, arch, (cx, y0, zf + 0.045), (1, 0, 0), (0, 1, 0), 0.012)
    flatten(b, S.BASALT, start)
    b.box(S.LACQUER, (cx - w + 0.03, y0, zf + 0.04), (cx + w - 0.03, y0 + 0.12, zf + 0.056), along='x', faces='yYZ')
    with b.details():
        for i in range(6):
            AD.block(b, S.LACQUER if i % 2 == 0 else S.DARK, (cx - 0.16 + 0.065 * i, y0 + 0.05, zf + 0.09),
                     0.035, 0.03, 0.05, yaw=rng.uniform(0, 3))

    # Coifa de barro: do contorno da fornalha até a chaminé, com a boca preta de fuligem
    x0, z0, x1, z1 = FORGE_COL
    lo = (x0, -Z1 + INNER, x1, z1)
    hi = CHIMNEY
    frustum(b, S.EARTH, lo, hi, HOOD_Y0, HOOD_Y1, faces='xXZ')
    b.quad(S.DARK, [(x0, HOOD_Y0, lo[1]), (x1, HOOD_Y0, lo[1]), (x1, HOOD_Y0, z1), (x0, HOOD_Y0, z1)], out=(0, -1, 0))
    b.box(S.DARK, (x0 - 0.03, HOOD_Y0 - 0.1, z1 - 0.02), (x1 + 0.03, HOOD_Y0 + 0.02, z1 + 0.04), along='x', faces='xXyYZ')
    for sx, x in ((-1, x0), (1, x1)):
        xa, xb = sorted((x, x + sx * 0.05))
        b.box(S.DARK, (xa, HOOD_Y0 - 0.1, lo[1]), (xb, HOOD_Y0 + 0.02, z1 - 0.02), along='z', faces='xXyY')
    with b.details():
        for x in (x0 + 0.12, x1 - 0.12):     # tirantes de ferro do forro até a boca da coifa
            AD.chamfer_beam(b, S.BRONZE, (x, HOOD_Y0 + 0.02, z1 + 0.01), (x, PLATE - 0.01, z1 + 0.01), 0.025, 0.025,
                            ends=False)
        # cinta de ferro no meio da subida da coifa
        t = 0.55
        mid = [(a + (c - a) * t) for a, c in zip(lo, hi)]
        ym = HOOD_Y0 + (HOOD_Y1 - HOOD_Y0) * t
        b.box(S.BRONZE, (mid[0] - 0.012, ym, mid[3] - 0.01), (mid[2] + 0.012, ym + 0.05, mid[3] + 0.012), along='x',
              faces='xXZyY')
    chimney(b)
    b.col_box((x0, 0, -Z1 + 0.1), (x1, PLATE, z1))


def chimney(b):
    """
    Chaminé: barro por dentro (da coifa até o forro), pedra de lava acima do telhado, afinando, com
    o colar de barro onde atravessa a água de trás, um anel e, no topo, quatro pés de pedra e um
    chapéu de telha em pirâmide (a fumaça sai por baixo dele).
    """
    cx0, cz0, cx1, cz1 = CHIMNEY
    b.box(S.EARTH, (cx0, HOOD_Y1, cz0), (cx1, PLATE, cz1), faces='xXzZ')
    shrink = 0.05
    top_rect = (cx0 + shrink, cz0 + shrink, cx1 - shrink, cz1 - shrink)
    y_lo = roof_y(cz0) - 0.1
    frustum(b, S.BASALT, CHIMNEY, top_rect, y_lo, CHIMNEY_TOP, faces='xXzZ')

    def rect_at(y, grow):
        k = (y - y_lo) / (CHIMNEY_TOP - y_lo)
        r = [a + (c - a) * k for a, c in zip(CHIMNEY, top_rect)]
        return (r[0] - grow, r[1] - grow, r[2] + grow, r[3] + grow)

    # Colar de barro rente ao telhado: a borda de baixo acompanha a água (cai para trás)
    g = 0.06
    ya, yb = roof_y(cz0) - 0.04, roof_y(cz1) - 0.04
    xa, za, xb, zb = cx0 - g, cz0 - g, cx1 + g, cz1 + g
    hgt = 0.2
    yza, yzb = roof_y(za) - 0.04, roof_y(zb) - 0.04
    b.quad(S.STONE, [(xa, yzb, zb), (xb, yzb, zb), (xb, yzb + hgt, zb), (xa, yzb + hgt, zb)], out=(0, 0, 1))
    b.quad(S.STONE, [(xb, yza, za), (xa, yza, za), (xa, yza + hgt, za), (xb, yza + hgt, za)], out=(0, 0, -1))
    for x, out in ((xa, (-1, 0, 0)), (xb, (1, 0, 0))):
        b.quad(S.STONE, [(x, yza, za), (x, yzb, zb), (x, yzb + hgt, zb), (x, yza + hgt, za)], out=out)
    b.quad(S.STONE, [(xa, yza + hgt, za), (xb, yza + hgt, za), (xb, yzb + hgt, zb), (xa, yzb + hgt, zb)], out=(0, 1, 0.3))
    del ya, yb
    # Cinta de ferro no meio e o topo
    r = rect_at(CHIMNEY_TOP - 0.45, 0.02)
    b.box(S.BRONZE, (r[0], CHIMNEY_TOP - 0.45, r[1]), (r[2], CHIMNEY_TOP - 0.39, r[3]), faces='xXzZyY')
    r = rect_at(CHIMNEY_TOP, 0.04)
    b.box(S.BASALT, (r[0], CHIMNEY_TOP - 0.06, r[1]), (r[2], CHIMNEY_TOP, r[3]), faces='xXzZY')
    cx, cz = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    hx_, hz_ = (r[2] - r[0]) / 2, (r[3] - r[1]) / 2
    leg = 0.2
    for sx in (-1, 1):
        for sz in (-1, 1):
            px, pz = cx + sx * (hx_ - 0.07), cz + sz * (hz_ - 0.07)
            b.box(S.BASALT, (px - 0.06, CHIMNEY_TOP, pz - 0.06), (px + 0.06, CHIMNEY_TOP + leg, pz + 0.06), faces='xXzZ')
    b.box(S.DARK, (cx - hx_ + 0.1, CHIMNEY_TOP, cz - hz_ + 0.1), (cx + hx_ - 0.1, CHIMNEY_TOP + 0.01, cz + hz_ - 0.1),
          faces='Y')
    # Chapéu: laje de pedra e a pirâmide de telha
    yc = CHIMNEY_TOP + leg
    m = 0.14
    b.box(S.BASALT, (cx - hx_ - m, yc, cz - hz_ - m), (cx + hx_ + m, yc + 0.05, cz + hz_ + m), faces='xXzZy')
    apex = Vector((cx, yc + 0.32, cz))
    cs = [Vector((cx - hx_ - m - 0.04, yc + 0.04, cz - hz_ - m - 0.04)), Vector((cx + hx_ + m + 0.04, yc + 0.04, cz - hz_ - m - 0.04)),
          Vector((cx + hx_ + m + 0.04, yc + 0.04, cz + hz_ + m + 0.04)), Vector((cx - hx_ - m - 0.04, yc + 0.04, cz + hz_ + m + 0.04))]
    for i in range(4):
        p, q = cs[i], cs[(i + 1) % 4]
        mid = (p + q) / 2 - Vector((cx, yc, cz))
        b.quad(S.TILE, [p, q, apex], out=mid + UP * 0.3)
    # Colisão: um sólido só, do frechal até a ponta do chapéu. Em z ele abre do corpo da chaminé
    # até a borda do chapéu (que sai 0,17 m para cada lado, na altura da cabeça de quem está no
    # telhado ao lado); em x fica no meio-termo entre o corpo e o chapéu (0,1 m para fora do corpo).
    # Perfil de 5 pontos estendido em x: 16 triângulos.
    edge = hz_ + m + 0.04
    b.col_extrude([(cz0, PLATE), (cz1, PLATE), (cz + edge, yc + 0.04), (cz, apex.y), (cz - edge, yc + 0.04)],
                  cx0 - 0.1, cx1 + 0.1)
    return apex.y


def bellows(b):
    """
    Fole de caixa (fuigo) do lado direito da fornalha: caixa comprida de tábua com réguas escuras
    nas quinas e cintas, a tampa, a vareta do pistão saindo na frente com o cabo atravessado, e o
    cano de barro que entra na fornalha.
    """
    xa, za, xb, zb = BELLOWS
    h = BELLOWS_H
    b.box(S.WOOD, (xa, 0.05, za), (xb, h, zb), along='z', faces='xXzZY')
    for z in (za, zb):
        for x in (xa, xb):
            b.box(S.DARK, (x - 0.025, 0, z - 0.025), (x + 0.025, h + 0.02, z + 0.025), faces='xXzZY')
    with b.details():
        for y in (0.05, h - 0.05):
            b.box(S.DARK, (xa - 0.015, y, za), (xb + 0.015, y + 0.05, zb), along='z', faces='xXY')
        b.box(S.DARK, (xa - 0.02, h, za - 0.02), (xb + 0.02, h + 0.035, zb + 0.02), along='z', faces='xXzZY')
        for z in (za + 0.35, zb - 0.35):
            b.box(S.BRONZE, (xa - 0.02, 0.1, z - 0.02), (xb + 0.02, h - 0.06, z + 0.02), faces='xXzZ')
        cx, cy = (xa + xb) / 2, 0.36
        AD.chamfer_beam(b, S.DARK, (cx, cy, zb), (cx, cy, zb + 0.12), 0.035, 0.035)
        AD.chamfer_beam(b, S.WOOD, (xa + 0.02, cy, zb + 0.14), (xb - 0.02, cy, zb + 0.14), 0.05, 0.05)
        for x in (xa + 0.06, xb - 0.06):
            AD.chamfer_beam(b, S.DARK, (x, cy, zb + 0.02), (x, cy, zb + 0.14), 0.03, 0.03)


def tub(b, x, z, r, h, scoop=False):
    """Tina de água de aduelas, com dois aros de bambu e a água escura dentro."""
    AD.lathe(b, S.WOOD, x, z, [(r * 0.9, 0.0), (r, h)], n=12, smooth=False)
    AD.lathe(b, S.WOOD, x, z, [(r - 0.03, h), (r * 0.9 - 0.03, h - 0.1)], n=12, smooth=False)
    b.quad(S.TILE, [(x + (r - 0.04) * math.cos(2 * math.pi * j / 12 + math.pi / 12), h - 0.08,
                     z + (r - 0.04) * math.sin(2 * math.pi * j / 12 + math.pi / 12)) for j in range(12)], out=(0, 1, 0))
    with b.details():
        for y, rr in ((0.1, r * 0.92), (h - 0.12, r * 0.985)):
            AD.lathe(b, S.BAMBOO, x, z, [(rr + 0.01, y), (rr + 0.02, y + 0.025), (rr + 0.01, y + 0.05)], n=12)
        if scoop:   # concha de cabo comprido atravessada na boca
            AD.chamfer_beam(b, S.BAMBOO, (x - r - 0.05, h + 0.03, z + 0.06), (x + r * 0.4, h + 0.02, z - 0.05), 0.028, 0.028)
            AD.lathe(b, S.BAMBOO, x + r * 0.45, z - 0.06, [(0.06, h - 0.03), (0.065, h + 0.07)], n=8, caps='y')


def anvil(b):
    """
    Bigorna japonesa (kanatoko): bloco de ferro que alarga um pouco para a mesa, encaixado num toco
    cintado; na mesa, a barra em brasa e a tenaz que a segura; a marreta encostada no toco e o
    martelo de mão deitado na borda.
    """
    x, z = ANVIL
    h = STUMP_H
    AD.lathe(b, S.WOOD, x, z, [(0.3, 0.0), (0.27, 0.06), (0.26, h)], n=10, caps='Y', sharp=(1,))
    with b.details():
        AD.lathe(b, S.DARK, x, z, [(0.305, 0.0), (0.3, 0.035), (0.28, 0.08)], n=10)
        for y in (0.12, h - 0.1):
            AD.lathe(b, S.BRONZE, x, z, [(0.268, y), (0.275, y + 0.02), (0.268, y + 0.04)], n=10)
    a, c = 0.17, 0.12                         # meia largura (x) e meia profundidade (z) da mesa
    y1 = h + 0.24
    frustum(b, S.BRONZE, (x - a * 0.82, z - c * 0.82, x + a * 0.82, z + c * 0.82), (x - a, z - c, x + a, z + c),
            h, y1 - 0.03, faces='xXzZ')
    b.box(S.BRONZE, (x - a - 0.01, y1 - 0.03, z - c - 0.01), (x + a + 0.01, y1, z + c + 0.01), faces='xXzZY')
    with b.details():
        # Furo quadrado da mesa, a barra em brasa e a tenaz segurando a barra
        b.quad(S.DARK, [(x + a - 0.07, y1 + 0.002, z - 0.025), (x + a - 0.02, y1 + 0.002, z - 0.025),
                        (x + a - 0.02, y1 + 0.002, z + 0.025), (x + a - 0.07, y1 + 0.002, z + 0.025)], out=(0, 1, 0))
        AD.chamfer_beam(b, S.LACQUER, (x - 0.1, y1 + 0.017, z + 0.02), (x + 0.1, y1 + 0.017, z - 0.01), 0.034, 0.03)
        for dz in (0.012, -0.012):
            AD.chamfer_beam(b, S.BRONZE, (x - 0.1, y1 + 0.02, z + 0.02 + dz), (x - 0.36, y1 + 0.05, z + 0.12 + dz * 2),
                            0.02, 0.02)
        # Marreta encostada no toco (cabo chanfrado e cabeça deitada) e martelo de mão na borda
        AD.chamfer_beam(b, S.WOOD, (x + 0.4, 0.0, z + 0.16), (x + 0.24, 0.6, z + 0.06), 0.045, 0.045)
        AD.chamfer_beam(b, S.BRONZE, (x + 0.23, 0.64, z - 0.06), (x + 0.23, 0.64, z + 0.18), 0.1, 0.1)
        AD.chamfer_beam(b, S.WOOD, (x - 0.05, h + 0.02, z + 0.2), (x + 0.2, h + 0.02, z + 0.22), 0.03, 0.03)
        AD.chamfer_beam(b, S.BRONZE, (x - 0.06, h + 0.035, z + 0.14), (x - 0.06, h + 0.035, z + 0.28), 0.05, 0.05)
    b.col_box((x - 0.38, 0, z - 0.3), (x + 0.42, y1, z + 0.3))


def tools_rack(b):
    """Régua de pinos na parede do fundo, por cima das tinas: tenazes, martelos, o atiçador e a pá do carvão."""
    zw = -Z1 + INNER
    x0, x1, y = 0.52, 1.92, 1.88
    b.box(S.DARK, (x0, y - 0.1, zw), (x1, y, zw + 0.045), along='x', faces='xXyYZ')
    z = zw + 0.07
    with b.details():
        xs = [0.65, 0.83, 1.01, 1.21, 1.42, 1.61, 1.79]
        for px in xs:
            b.box(S.DARK, (px - 0.018, y - 0.075, zw + 0.045), (px + 0.018, y - 0.04, zw + 0.1), along='z', faces='xXyYZ')
        tongs(b, xs[0], y - 0.05, z, 0.7, 0.03)
        tongs(b, xs[1], y - 0.05, z + 0.005, 0.62, 0.06)
        tongs(b, xs[2], y - 0.05, z, 0.55, 0.02)
        hammer(b, xs[3], y - 0.07, z, handle=0.55, head=0.18, r=0.04)
        hammer(b, xs[4], y - 0.07, z, handle=0.42, head=0.13, r=0.03)
        # atiçador com gancho e a pá do carvão
        AD.chamfer_beam(b, S.BRONZE, (xs[5], y - 0.04, z), (xs[5], y - 0.95, z), 0.018, 0.018)
        AD.chamfer_beam(b, S.BRONZE, (xs[5], y - 0.95, z), (xs[5] + 0.06, y - 1.01, z), 0.018, 0.018)
        AD.chamfer_beam(b, S.WOOD, (xs[6], y - 0.04, z), (xs[6], y - 0.62, z), 0.026, 0.026)
        AD.extrude(b, S.BRONZE, [(-0.08, 0.0), (0.08, 0.0), (0.07, -0.22), (0.0, -0.25), (-0.07, -0.22)],
                   (xs[6], y - 0.62, z), (1, 0, 0), (0, 1, 0), 0.012)


def farm_tools(b):
    """Foices e cabeças de enxada feitas para os lavradores, penduradas na parede da esquerda."""
    xw = -X1 + INNER
    x = xw + 0.05
    y = 1.95
    b.box(S.DARK, (xw, y - 0.09, -1.5), (xw + 0.04, y, 0.5), along='z', faces='zZyYX')
    with b.details():
        for i, zc in enumerate((-1.3, -1.0, -0.7)):     # foices: cabo de madeira e lâmina curva
            AD.chamfer_beam(b, S.WOOD, (x, y - 0.06, zc), (x, y - 0.46, zc), 0.03, 0.03)
            blade = [(0.0, 0.0), (0.06, -0.03), (0.15, -0.04), (0.24, -0.02), (0.27, 0.02), (0.18, 0.0), (0.08, 0.02),
                     (0.0, 0.04)]
            AD.extrude(b, S.BRONZE, [(-u * 0.9, v) for u, v in blade], (x, y - 0.1, zc + 0.015), (0, 0, 1), (0, 1, 0), 0.008)
        for zc in (-0.25, 0.2):                         # cabeças de enxada (kuwa), lâmina larga com o olho
            AD.extrude(b, S.BRONZE, [(-0.09, 0.0), (0.09, 0.0), (0.11, -0.24), (0.0, -0.27), (-0.11, -0.24)],
                       (x, y - 0.08, zc), (0, 0, 1), (0, 1, 0), 0.012)
            AD.lathe(b, S.BRONZE, x, zc, [(0.03, y - 0.1), (0.03, y - 0.03)], n=6)


# =================== por fora ===================
def lump(b, mat, x, z, r, h, rng, n=5):
    """Pedra rolada baixa: anel de `n` lados de raios desiguais, fechando em cima (sombreado liso)."""
    jit = [rng.uniform(0.8, 1.15) for _ in range(n)]
    yaw = rng.uniform(0, math.pi)
    rows = []
    for k, y in ((0.9, 0.0), (1.0, h * 0.45), (0.55, h * 0.95)):
        rows.append([Vector((x + r * k * jit[j] * math.cos(yaw + 2 * math.pi * j / n), y,
                             z + r * k * jit[j] * math.sin(yaw + 2 * math.pi * j / n))) for j in range(n)])
    UV = [[(j * r / T, i * h / T) for j in range(n + 1)] for i in range(3)]
    AD.grid(b, mat, rows, UV, smooth=True, closed=True, inside=(x, h * 0.3, z))
    AD._fan(b, mat, (x, h * 1.05, z), rows[-1], (0, 1, 0), smooth=True)


def coal_heap(b):
    """
    Monte de carvão encostado na parede da esquerda, por fora: o monte preto de fuligem, os pedaços
    soltos (cinza-chumbo) por cima, as pedras de lava em volta do pé e a pá enfiada. A colisão é uma
    rampa: ela sobe no monte.
    """
    z0, z1 = COAL
    zc, hz = (z0 + z1) / 2, (z1 - z0) / 2
    xw = -X1 - 0.11
    rng = random.Random(21)
    rings = [(1.0, 0.0), (0.72, 0.22), (0.42, 0.46), (0.12, 0.68)]
    n = 10
    P = []
    for k, y in rings:
        row = []
        for j in range(n + 1):
            a = math.pi * j / n                        # meia volta: de z1 a z0 pelo lado de fora
            c, s = math.cos(a), math.sin(a)
            wob = 1.0 + (rng.uniform(-0.07, 0.07) if 0 < j < n and y > 0 else 0.0)
            px = xw - COAL_RUN * k * wob * abs(s) ** 0.6
            pz = zc + hz * (0.25 + 0.75 * k) * math.copysign(abs(c) ** 0.6, c) * wob
            row.append(Vector((px, y + (rng.uniform(-0.02, 0.03) if y > 0 else 0.0), pz)))
        P.append(row)
    UV = [[coal_uv(j * 0.3, i * 0.3) for j in range(n + 1)] for i in range(len(rings))]
    AD.grid(b, S.BASALT, P, UV, smooth=True, inside=(xw + 0.3, 0.2, zc))
    top = P[-1]
    for i in range(len(top) - 1):
        pts = [top[i], top[i + 1], Vector((xw - 0.04, 0.74, zc))]
        AD._emit(b.mb(S.BASALT), pts, [coal_uv(k, 0) for k in range(3)], (0, 1, 0))
    with b.details():
        start = len(b.mb(S.TILE).faces)
        for i in range(18):                           # pedaços de carvão por cima
            k = rng.uniform(0.15, 0.92)
            a = rng.uniform(0.15, math.pi - 0.15)
            y = 0.68 * (1 - (k - 0.12) / 0.88) + 0.03
            AD.block(b, S.TILE, (xw - COAL_RUN * k * math.sin(a) ** 0.6, y + 0.035, zc + hz * k * math.cos(a)),
                     rng.uniform(0.04, 0.07), rng.uniform(0.03, 0.05), 0.06, yaw=rng.uniform(0, 3))
        flatten(b, S.TILE, start, lambda u, v: (0.344 + u * 0.01, 0.844 + v * 0.01))   # o brilho cinza-chumbo
        for j in range(6):                            # pedras de lava em volta do pé do monte
            a = math.pi * (j + 0.5) / 6
            px = xw - (COAL_RUN + 0.1) * math.sin(a) ** 0.6
            pz = zc + (hz + 0.1) * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a))
            lump(b, S.BASALT, px, pz, rng.uniform(0.11, 0.15), rng.uniform(0.11, 0.16), rng)
        # Pá do carvão enfiada no monte: cabo e a lâmina de ferro meio enterrada
        foot = Vector((xw - 0.45, 0.3, z1 - 0.4))
        tip = Vector((xw - 0.85, 1.2, z1 - 0.2))
        AD.chamfer_beam(b, S.WOOD, foot, tip, 0.035, 0.035)
        d = (tip - foot).normalized()
        AD.extrude(b, S.BRONZE, [(-0.11, 0.0), (0.11, 0.0), (0.1, -0.26), (-0.1, -0.26)], foot + d * 0.02,
                   (0, 0, 1), d, 0.012)
    b.col_ramp((xw, COAL_H, zc), '-x', 2 * hz - 0.2, COAL_RUN)


def iron_bars(b):
    """
    Dois feixes de barras de ferro (o ferro bruto que vem da tatara), encostados de pé na parede da
    direita, por fora, com os pés num calço de madeira, cada um amarrado com duas voltas de corda de
    palha. Colisão: rampa íngreme (ela não sobe).
    """
    z0, z1 = BARS
    xw = X1 + 0.11
    rng = random.Random(4)
    b.box(S.DARK, (xw + 0.32, 0, z0 - 0.02), (xw + 0.56, 0.1, z1 + 0.02), along='z', faces='xXzZY')
    side = Vector((0, 0, 1))
    pack = [(-0.05, -0.024), (0.0, -0.026), (0.05, -0.024), (-0.075, 0.024), (-0.025, 0.026), (0.025, 0.026),
            (0.075, 0.024)]
    for zc, lean in ((z0 + 0.32, 0.0), (z1 - 0.38, 0.06)):
        foot = Vector((xw + 0.44, 0.1, zc))
        top = Vector((xw + 0.1, 1.82, zc + lean))
        d = (top - foot).normalized()
        nrm = d.cross(side).normalized()
        for s, t in pack:
            off = side * s + nrm * t
            dl = rng.uniform(-0.1, 0.06)
            b.beam(S.BRONZE, foot + off, top + off + d * dl, 0.042, 0.042)
        with b.details():
            for f in (0.3, 0.72):     # duas voltas de corda de palha
                c = foot + (top - foot) * f
                ring = [c + side * (0.115 * math.cos(2 * math.pi * k / 8)) + nrm * (0.06 * math.sin(2 * math.pi * k / 8))
                        for k in range(9)]
                AD.rope(b, S.THATCH, ring, 0.014, n=4)
    b.col_ramp((xw + 0.01, 1.85, (z0 + z1) / 2), '+x', z1 - z0 + 0.1, 0.6)


# =================== cinza assentada ===================
def ash(b, roof):
    """
    Cinza do vulcão assentada no alto das águas da frente e de trás: uma faixa clara em cada vão
    entre as fiadas de telha, da cumeeira até onde o vento deixou (comprimentos desiguais, ponta
    afinando; os rolos de telha ficam escuros por cima), mais curtas nas pontas; e um rolo de cinza
    sobre a cumeeira, que fica mais clara.
    Granito claro; só a malha, a colisão é a do telhado.
    """
    ez = Z1 + OVER
    ex = X1 + OVER
    L = ex - ez * HIP - 0.06                 # meia largura das águas acima da quebra do irimoya
    lift = 0.035

    def P(sgn, l, t, rise):
        z = sgn * ez * (1 - t)
        return Vector((l, roof_y(z) + rise, z))

    pitch, r_tile = TILES['tile_pitch'], TILES['tile_r']
    t_top = 1 - 0.08 / ez
    rng = random.Random(9)
    half = (pitch - r_tile) / 2               # a faixa entra um pouco debaixo dos rolos
    for sgn in (1, -1):
        k_max = int(L / pitch)
        for k in range(-k_max, k_max + 1):    # um vão entre fiadas a cada l = pitch * k
            l = pitch * k
            if abs(l) + half > L:
                continue
            edge = abs(l) / L
            t_end = rng.choice((0.58, 0.64, 0.7, 0.76, 0.82)) + rng.uniform(-0.03, 0.03)
            t_end += 0.15 * max(0.0, (edge - 0.65) / 0.35) ** 2
            ts = [t_top, t_end + (t_top - t_end) * 0.5, t_end + 0.04]
            rows = []
            for i, t in enumerate(ts):
                w = half * (1.0 if i < 2 else 0.85)
                rows.append([P(sgn, l - w, t, lift), P(sgn, l + w, t, lift)])
            tip = P(sgn, l + rng.uniform(-0.04, 0.04), t_end - 0.012, 0.01)
            for (pa, pb), (qa, qb) in zip(rows, rows[1:]):
                poly(b, S.GRANITE, [pa, pb, qb, qa], (0, 1, 0))
            poly(b, S.GRANITE, [rows[-1][0], rows[-1][1], tip], (0, 1, 0))
    # Rolo de cinza sobre a cumeeira, com a espessura variando
    rh = ROOF['ridge'][1]
    cap_y = roof['ridge_y'] - rh - 0.06 + rh * 0.72 + 0.05
    Lr = ex - ez * HIP + 0.05
    pts = [(-Lr + 2 * Lr * k / 8, cap_y + 0.01 * math.sin(k * 1.7), 0.0) for k in range(9)]
    radii = [0.11 + 0.025 * math.sin(k * 2.3 + 0.5) for k in range(9)]
    AD.rope(b, S.GRANITE, pts, radii, n=6, caps=True)


# =================== a forja inteira ===================
def build_smithy():
    b = Building('smithy')
    # Chão de terra batida por dentro e um pouco para fora do vão (sem colisão: 2 cm)
    b.box(S.EARTH, (-X1, 0, -Z1), (X1, 0.02, Z1 + 0.6), faces='YZ')
    walls(b)
    if not CUTAWAY:
        ceiling(b)
    front(b)
    furnace(b)
    bellows(b)
    for i, (x, z, r, h) in enumerate(TUBS):
        tub(b, x, z, r, h, scoop=(i == 0))
    xa, za, xb, zb = WORK_COL
    b.col_box((xa, 0, -Z1 + 0.1), (xb, 0.66, zb))
    anvil(b)
    tools_rack(b)
    farm_tools(b)
    coal_heap(b)
    iron_bars(b)
    if CUTAWAY:
        return b
    roof = b.roof((-X1, -Z1, X1, Z1), PLATE, ROOF, hip=HIP, axis='x', detail=True, fascia_mat=S.DARK, gable_mat=S.DARK,
                  **TILES)
    ash(b, roof)

    # Conferência das medidas de jogo
    under = roof['lip_y'] - FASCIA
    assert S.EAVE_GRAB[0] <= roof['lip_y'] <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {roof["lip_y"]:.2f}'
    assert under >= S.OPENING_MIN[1], f'altura livre sob a laje do telhado: {under:.2f} m'
    assert RAIL >= S.OPENING_MIN[1]
    assert 2 * OPEN_X - POST >= S.OPENING_MIN[0]
    print(f'SMITHY passagem: vao={2 * OPEN_X - POST:.2f} verga={RAIL:.2f} laje_do_telhado={under:.2f} '
          f'aba={roof["lip_y"]:.2f} cumeeira={roof["ridge_y"]:.2f} m')
    return b


# =================== a cuba de temperar ===================
TR_X, TR_Z, TR_H = 1.0, 0.32, 0.6     # meio comprimento, meia largura e altura da cuba
TR_CX = -0.45                         # centro da cuba (o banco de amolar fica em +x)
WATER = TR_H - 0.1
STAND = (0.85, -0.26, 1.4, 0.26)       # banco de amolar
STAND_H = 0.38


def build_quench_trough():
    b = Building('quench-trough')
    x0, x1 = TR_CX - TR_X, TR_CX + TR_X
    z0, z1 = -TR_Z, TR_Z
    w = 0.1
    # Dois calços de pedra lavrada e a cuba de pedra de lava em cima
    for x in (x0 + 0.35, x1 - 0.35):
        b.box(S.GRANITE, (x - 0.16, 0, z0 - 0.05), (x + 0.16, 0.1, z1 + 0.05), along='z', faces='xXzZY')
    y0 = 0.1
    b.box(S.BASALT, (x0, y0, z0), (x1, TR_H, z1), along='x', faces='xXzZy')
    # Borda (quatro faixas) e as faces de dentro até a água escura
    for lo, hi in (((x0, z0), (x1, z0 + w)), ((x0, z1 - w), (x1, z1)), ((x0, z0 + w), (x0 + w, z1 - w)),
                   ((x1 - w, z0 + w), (x1, z1 - w))):
        b.quad(S.BASALT, [(lo[0], TR_H, lo[1]), (hi[0], TR_H, lo[1]), (hi[0], TR_H, hi[1]), (lo[0], TR_H, hi[1])],
               out=(0, 1, 0))
    xi0, xi1, zi0, zi1 = x0 + w, x1 - w, z0 + w, z1 - w
    for a, c, out in (((xi0, zi0), (xi1, zi0), (0, 0, 1)), ((xi1, zi1), (xi0, zi1), (0, 0, -1)),
                      ((xi0, zi1), (xi0, zi0), (1, 0, 0)), ((xi1, zi0), (xi1, zi1), (-1, 0, 0))):
        b.quad(S.BASALT, [(a[0], WATER, a[1]), (c[0], WATER, c[1]), (c[0], TR_H, c[1]), (a[0], TR_H, a[1])], out=out)
    b.quad(S.TILE, [(xi0, WATER, zi0), (xi1, WATER, zi0), (xi1, WATER, zi1), (xi0, WATER, zi1)], out=(0, 1, 0))
    with b.details():
        # Bico de escoar na ponta e o tampão de madeira
        AD.rope(b, S.BASALT, [(x0 + 0.02, 0.22, 0.0), (x0 - 0.08, 0.2, 0.0)], 0.04, n=6, caps=True)
        AD.rope(b, S.WOOD, [(x0 - 0.06, 0.2, 0.0), (x0 - 0.13, 0.195, 0.0)], [0.026, 0.03], n=6, caps=True)
        # Tenaz atravessada na borda, com a ponta dentro da água, e uma lâmina mergulhada
        for dz in (0.0, 0.018):
            AD.chamfer_beam(b, S.BRONZE, (x0 + 0.5, TR_H + 0.02, z1 + 0.12 + dz), (x0 + 0.75, TR_H + 0.015, z1 - 0.02 + dz),
                            0.02, 0.02)
            AD.chamfer_beam(b, S.BRONZE, (x0 + 0.75, TR_H + 0.015, z1 - 0.02 + dz), (x0 + 0.9, WATER + 0.02, 0.05 + dz),
                            0.02, 0.02)
        AD.extrude(b, S.TILE, [(0.0, 0.0), (0.42, 0.02), (0.46, 0.045), (0.0, 0.035)], (x0 + 0.9, WATER - 0.005, 0.05),
                   (1, 0, 0), (0, 0.15, 1), 0.006)
    b.col_box((x0, 0, z0 - 0.05), (x1, TR_H, z1 + 0.05))

    # Banco de amolar: tábua grossa em quatro pés, o suporte da pedra e a pedra; o balde no chão
    sx0, sz0, sx1, sz1 = STAND
    b.box(S.WOOD, (sx0, STAND_H - 0.06, sz0), (sx1, STAND_H, sz1), along='x')
    for x in (sx0 + 0.06, sx1 - 0.06):
        for z in (sz0 + 0.06, sz1 - 0.06):
            b.box(S.DARK, (x - 0.035, 0, z - 0.035), (x + 0.035, STAND_H - 0.06, z + 0.035), faces='xXzZ')
    mx = (sx0 + sx1) / 2
    b.box(S.DARK, (mx - 0.16, STAND_H, -0.08), (mx + 0.16, STAND_H + 0.05, 0.08), along='x', faces='xXzZY')
    b.box(S.GRANITE, (mx - 0.12, STAND_H + 0.05, -0.04), (mx + 0.12, STAND_H + 0.11, 0.04), along='x', faces='xXzZY')
    with b.details():
        for x in (mx - 0.13, mx + 0.13):      # cunhas que travam a pedra
            b.box(S.DARK, (x - 0.012, STAND_H + 0.05, -0.05), (x + 0.012, STAND_H + 0.1, 0.05), faces='xXzZY')
        # Faca deitada no banco e o pano de enxugar
        AD.extrude(b, S.TILE, [(0.0, 0.0), (0.24, 0.0), (0.27, 0.03), (0.0, 0.035)], (sx0 + 0.05, STAND_H + 0.004, sz1 - 0.08),
                   (1, 0, 0), (0, 0, -1), 0.006)
        AD.chamfer_beam(b, S.DARK, (sx0 + 0.02, STAND_H + 0.015, sz1 - 0.06), (sx0 - 0.1, STAND_H + 0.015, sz1 - 0.06),
                        0.03, 0.025)
        b.quad(S.CLOTH, [(sx1 - 0.2, STAND_H + 0.003, sz0 + 0.03), (sx1 - 0.03, STAND_H + 0.003, sz0 + 0.03),
                         (sx1 - 0.03, STAND_H + 0.003, sz0 + 0.2), (sx1 - 0.2, STAND_H + 0.003, sz0 + 0.2)], out=(0, 1, 0))
    tub(b, mx, sz1 + 0.24, 0.17, 0.26)
    b.col_box((sx0, 0, sz0), (sx1, STAND_H + 0.11, sz1 + 0.42))
    return b


if __name__ == '__main__' and CUTAWAY:
    finish([build_smithy()], name='smithy-cutaway', budget=99999, models_dir=os.environ['SMITHY_CUTAWAY'], ao=True,
           lod_preview=False, closeups=[
               ('top', dict(az=10, el=55, center=(0.0, 0.8, -1.2), size=6.5)),
               ('left', dict(az=-60, el=40, center=(-2.6, 1.2, -0.8), size=4.0)),
               ('forge', dict(az=15, el=30, center=(-0.4, 0.9, -1.6), size=3.0)),
           ])
elif __name__ == '__main__':
    pieces = [build_smithy(), build_quench_trough()]
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    lo1, hi1 = _bounds([pieces[1]], [Vector()])
    trough_at = Vector((hi0.x + 2.0 - lo1.x, 0, hi0.z - hi1.z))

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('front', dict(az=12, el=6, center=(0.0, 1.5, Z1), size=6.0)),
        ('inside', dict(az=8, el=8, center=(-0.2, 1.0, -1.6), size=3.6)),
        ('coal', dict(az=-60, el=14, center=(-4.1, 0.6, 1.5), size=3.0)),
        ('bars', dict(az=70, el=8, center=(X1 + 0.3, 1.0, -1.7), size=2.6)),
        ('roof', dict(az=30, el=32, center=(0.0, 4.0, 0.0), size=9.0)),
        ('chimney', dict(az=200, el=18, center=(-0.75, 4.2, -2.0), size=2.6)),
        ('trough', dict(az=25, el=16, center=at(trough_at, 0.0, 0.4, 0.0), size=3.2)),
    ]
    finish(pieces, name='smithy', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:   # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'SMITHY AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
