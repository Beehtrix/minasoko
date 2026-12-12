"""
Oficina da vila (ferraria e carpintaria): galpão rústico de 4 x 3 vãos, ABERTO NA FRENTE. Paredes de
barro com saia de tábuas em três lados sobre um rodapé de pedra, frente só de pilares escuros, chão
de terra batida e telhado baixo e largo de tábuas em duas águas, com ripas e pedras em cima
segurando as tábuas. Por dentro aparecem o forro, os caibros, as terças e os tirantes.

Dentro: forja de pedra com coifa de barro e chaminé saindo pela água de trás, fole de caixa ao lado
da fornalha, tina de água com aros, bigorna sobre um toco, bancada de carpinteiro na parede direita
(com fardos de carvão na prateleira de baixo e lâminas numa estante na parede acima) e ferramentas
penduradas na parede do fundo. Por fora, tábuas encostadas na parede esquerda.

Kit 2 (detalhado): telhado de tábuas com ripas e caibros do kit, pedras roladas e tábuas de empena
com o enfeite pendurado (gegyo); pilares chanfrados sobre pedras, mãos-francesas sob a viga da
frente e a placa da oficina (círculo com traço e traços inventados) pendurada nela; chaminé de
pedra que afina, com anéis e capa; fornalha com boca de cinzas, brasas e carvão; ferramentas,
lâminas e o fole modelados; janelas com moldura e um toldo de tábuas com mãos-francesas em cada
empena. A colisão é a mesma da versão anterior.

Jogo: é a exceção entre as construções, a Nagi ENTRA andando pela frente (vãos de 1,66 m entre os
pilares, 2,36 m livres até a laje de colisão do telhado). A colisão é própria: três paredes, os
pilares da frente e os móveis grandes. Do chão ela se pendura no beiral da frente ou no de trás
(aba a ~2,8 m) e anda no telhado até a cumeeira. Os enfeites novos ficam dentro da colisão que já
existia (forja, bancada, bigorna, tina), encostados nas paredes (até ~0,1 m) ou acima de 2,2 m.

Rodar:  blender -b -P tools/blender/build-workshop.py   (ou: npm run assets:build -- workshop)
Gera:   assets-src/workshop.blend, frontend/public/assets/models/workshop.glb,
        docs/previews/workshop.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
NX, NZ = 4, 3                       # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2     # meia largura e meia profundidade das paredes
# Topo das paredes. Com o telhado abaixo, a aba de colisão fica a ~2,81 m (a Nagi alcança do chão) e a
# laje de colisão do telhado, que cobre a planta inteira, começa a ~2,36 m: dá para andar lá dentro
PLATE = 2.85
TOP_BEAM = S.BEAM * 1.3             # altura da viga do topo que frame() desenha
FOOT = 0.22                         # rodapé de pedra sob as paredes
SKIRT = 1.05                        # topo da saia de tábuas
INNER = 0.04                        # a face de dentro da parede fica este tanto para dentro do eixo
ROOF = dict(S.ROOF_BOARD, overhang=0.8, verge=0.55)
RAFTER_W, RAFTER_H, _ = S.RAFTER    # caibros de dentro iguais aos que o kit põe sob o beiral

# Forja (canto esquerdo do fundo), tina, bigorna e bancada: (x0, z0, x1, z1)
FORGE = (-3.56, -2.65, -2.2, -1.55)
HEARTH_H, HOOD_Y0, HOOD_Y1 = 0.8, 1.7, 2.45
HEARTH_X1 = -2.64                   # a fornalha vai até aqui; daí até FORGE[2], o fole
CHIMNEY = (-3.25, -2.62, -2.55, -2.02)
TUB = (-1.62, -2.2, 0.4, 0.62)      # x, z, raio, altura
ANVIL = (-2.15, -0.3)               # centro do toco
BENCH = (2.7, -2.0, 3.56, 0.4)
BENCH_H = 0.86
PLANKS_Z = (1.05, 2.45)             # tábuas encostadas por fora da parede esquerda
WIN_Z, WIN_Y = 0.55, (1.35, 2.15)   # janelas de treliça das laterais (meia largura, altura)


def cbox(b, mat, center, size, faces='xXyYzZ', along='y', col=False):
    """Caixa dada pelo centro da base (x, y0, z) e pelo tamanho (sx, sy, sz)."""
    (x, y, z), (sx, sy, sz) = center, size
    b.box(mat, (x - sx / 2, y, z - sz / 2), (x + sx / 2, y + sy, z + sz / 2), along=along, faces=faces, col=col)


def frustum(b, mat, rect, y0, y1, k=1.0, faces='xXzZ'):
    """
    Tronco de pirâmide de base retangular `rect` = (x0, z0, x1, z1) em y0; em y1 o retângulo encolhe
    para `k` do tamanho, em volta do mesmo centro (chaminé que afina, coifa). `faces` como em box.
    """
    x0, z0, x1, z1 = rect
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2

    def top(x, z):
        return (cx + (x - cx) * k, y1, cz + (z - cz) * k)

    sides = {
        'z': ((x1, z0), (x0, z0), (0, 0, -1)),
        'Z': ((x0, z1), (x1, z1), (0, 0, 1)),
        'x': ((x0, z0), (x0, z1), (-1, 0, 0)),
        'X': ((x1, z1), (x1, z0), (1, 0, 0)),
    }
    for key, ((ax, az), (bx, bz), out) in sides.items():
        if key in faces:
            b.quad(mat, [(ax, y0, az), (bx, y0, bz), top(bx, bz), top(ax, az)], out=out)
    if 'Y' in faces:
        b.quad(mat, [top(x0, z0), top(x1, z0), top(x1, z1), top(x0, z1)], out=(0, 1, 0))


def stroke(b, mat, cx, cy, z, length, width, angle=0.0):
    """Pincelada reta (retângulo achatado) no plano z, olhando para +z: traço de letreiro."""
    c, s = math.cos(angle), math.sin(angle)
    hl, hw = length / 2, width / 2
    pts = [(cx + u * c - v * s, cy + u * s + v * c, z) for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))]
    b.quad(mat, pts, out=(0, 0, 1))


def rock(b, rng, x, z, roof_y):
    """
    Pedra rolada sobre o telhado: anel de seis lados de raios desiguais, mais largo no meio e
    fechando em cima, com a base acompanhando a água. Sombreamento liso.
    """
    rx, rz, h = rng.uniform(0.17, 0.25), rng.uniform(0.13, 0.19), rng.uniform(0.11, 0.16)
    yaw = rng.uniform(0, math.pi)
    c, s = math.cos(yaw), math.sin(yaw)
    jitter = [rng.uniform(0.85, 1.12) for _ in range(6)]
    y0 = roof_y(z) - 0.02

    def ring(k, y):
        pts = []
        for j in range(6):
            a = 2 * math.pi * j / 6
            px, pz = math.cos(a) * rx * k * jitter[j], math.sin(a) * rz * k * jitter[j]
            wx, wz = x + px * c - pz * s, z + px * s + pz * c
            pts.append((wx, roof_y(wz) - 0.02 if y is None else y, wz))
        return pts

    P = [ring(0.9, None), ring(1.0, y0 + h * 0.45), ring(0.6, y0 + h * 0.95), ring(0.08, y0 + h * 1.08)]
    UV = [[(j * 0.12 / T, i * 0.08 / T) for j in range(7)] for i in range(4)]
    AD.grid(b, S.STONE, P, UV, smooth=True, closed=True, inside=(x, y0 + h * 0.4, z))


def walls(b):
    """Três paredes: por fora saia de tábuas e barro, por dentro barro; rodapé de pedra; colisão."""
    top = PLATE - TOP_BEAM
    sides = {
        'back': ((-X1, -Z1), (X1, -Z1), (0, 0, 1)),
        'left': ((-X1, -Z1), (-X1, Z1), (1, 0, 0)),
        'right': ((X1, -Z1), (X1, Z1), (-1, 0, 0)),
    }
    for a, c, inward in sides.values():
        b.center = (0.0, 0.0)
        b.wall(a, c, FOOT, SKIRT, S.WOOD)
        b.wall(a, c, SKIRT, top, S.EARTH)
        # Face de dentro: o kit só desenha a de fora, então viro o "centro" para o lado de fora
        b.center = (a[0] - inward[0] * 50, a[1] - inward[2] * 50)
        b.wall(a, c, 0, top, S.EARTH, offset=INNER)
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

    # Face de dentro das vigas do topo (frame() só desenha a de fora) nos quatro lados
    h = S.BEAM / 2
    b.box(S.DARK, (-X1, top, -Z1), (X1, PLATE, -Z1 + h), along='x', faces='Z')
    b.box(S.DARK, (-X1, top, Z1 - h), (X1, PLATE, Z1), along='x', faces='z')
    b.box(S.DARK, (-X1, top, -Z1), (-X1 + h, PLATE, Z1), along='z', faces='X')
    b.box(S.DARK, (X1 - h, top, -Z1), (X1, PLATE, Z1), along='z', faces='x')

    # Janelas de treliça no vão do meio das laterais (por fora e por dentro)
    y0, y1 = WIN_Y
    for x in (X1, -X1):
        b.center = (0.0, 0.0)
        b.panel((x, -WIN_Z), (x, WIN_Z), y0, y1, 'lattice')
        b.center = (x * 50, 0.0)
        b.panel((x, -WIN_Z), (x, WIN_Z), y0, y1, 'lattice', offset=INNER + 0.02)
    b.center = (0.0, 0.0)
    window_trim(b)

    # Colisão: uma placa por parede (as laterais cobrem os pilares de canto) e os pilares da frente
    o, i = 0.1, 0.1
    b.col_box((-X1 - o, 0, -Z1 - o), (X1 + o, PLATE, -Z1 + i))
    b.col_box((-X1 - o, 0, -Z1 + i), (-X1 + i, PLATE, Z1 + o))
    b.col_box((X1 - i, 0, -Z1 + i), (X1 + o, PLATE, Z1 + o))
    s = S.POST / 2
    for n in range(1, NX):
        x = -X1 + n * K
        b.col_box((x - s, 0, Z1 - s), (x + s, PLATE, Z1 + s))


def window_trim(b):
    """
    Por fora de cada janela lateral: moldura escura com peitoril e, por cima, um toldo de tábuas
    sobre duas mãos-francesas (no alto: a ponta de baixo das mãos fica rente à parede).
    """
    y0, y1 = WIN_Y
    m, d = 0.07, 0.06                 # largura e saliência da moldura
    for sign in (-1, 1):
        x = sign * X1

        def xs(a, c):
            return tuple(sorted((x + sign * a, x + sign * c)))

        out = 'X' if sign > 0 else 'x'
        xa, xb = xs(0.0, d)
        for z in (-WIN_Z - m, WIN_Z):           # montantes
            b.box(S.DARK, (xa, y0 - m, z), (xb, y1 + m, z + m), along='y', faces=out + 'zZyY')
        b.box(S.DARK, (xa, y1, -WIN_Z), (xb, y1 + m, WIN_Z), along='z', faces=out + 'yY')
        xa, xb = xs(0.0, d + 0.04)              # peitoril, um pouco mais saliente
        b.box(S.DARK, (xa, y0 - m - 0.03, -WIN_Z - m - 0.06), (xb, y0, WIN_Z + m + 0.06), along='z',
              faces=out + 'zZyY')
        with b.details():
            # Toldo de tábuas (hisashi): tábua inclinada, com a testeira na ponta
            ya, yb, reach = 2.44, 2.33, 0.42
            za, zb = -WIN_Z - 0.22, WIN_Z + 0.22
            p0, p1 = x, x + sign * reach
            b.quad(S.WOOD, [(p0, ya, za), (p0, ya, zb), (p1, yb, zb), (p1, yb, za)], out=(sign, 1, 0))
            b.quad(S.DARK, [(p0, ya - 0.03, za), (p0, ya - 0.03, zb), (p1, yb - 0.03, zb), (p1, yb - 0.03, za)],
                   out=(0, -1, 0))
            xa, xb = sorted((p1, p1 + sign * 0.03))
            b.box(S.DARK, (xa, yb - 0.08, za - 0.02), (xb, yb + 0.02, zb + 0.02), along='z', faces=out + 'zZyY')
            for z in (za + 0.12, zb - 0.12):
                b.quad(S.WOOD, [(p0, ya, z - 0.02), (p1, yb, z - 0.02), (p1, yb, z + 0.02), (p0, ya, z + 0.02)],
                       out=(0, 1, 0))
                # Mão-francesa: da parede (a 2,15 m) até debaixo da ponta do toldo
                AD.chamfer_beam(b, S.DARK, (x + sign * 0.03, 2.15, z), (x + sign * (reach - 0.06), yb - 0.05, z),
                                0.05, 0.05)
                xa, xb = xs(0.0, 0.04)
                b.box(S.DARK, (xa, 2.08, z - 0.04), (xb, 2.26, z + 0.04), faces=out + 'zZyY')


def roof_and_ceiling(b):
    """Telhado de tábuas com ripas e pedras; por baixo forro, caibros, terças, tirantes e pendurais."""
    roof = b.roof((-X1, -Z1, X1, Z1), PLATE, ROOF, gable_mat=S.WOOD, detail=True)
    ex, ez = roof['half']
    th, tan = ROOF['thickness'], math.tan(ROOF['pitch'])
    peak = roof['ridge_y'] - ROOF['ridge'][1] - th   # face de baixo das tábuas na cumeeira

    def roof_y(z):
        return roof['eave_y'] + tan * (ez - abs(z))

    # Forro: a face de baixo das tábuas entre as paredes (o kit só fecha os beirais) e a empena por dentro
    for z in (-Z1, Z1):
        b.quad(S.WOOD, [(-X1, PLATE, z), (X1, PLATE, z), (X1, peak, 0), (-X1, peak, 0)], out=(0, -1, 0))
    for sign in (-1, 1):
        x = sign * (X1 - S.BEAM / 2)
        b.quad(S.WOOD, [(x, PLATE, -Z1), (x, PLATE, Z1), (x, peak, 0)], out=(-sign, 0, 0))
        # Respiro de treliça no alto da empena, por fora, com moldura
        b.panel((sign * X1, -0.45), (sign * X1, 0.45), PLATE + 0.22, PLATE + 0.72, 'lattice')
        xa, xb = sorted((sign * X1, sign * (X1 + 0.06)))
        out = 'X' if sign > 0 else 'x'
        for ya, yb in ((PLATE + 0.16, PLATE + 0.22), (PLATE + 0.72, PLATE + 0.78)):
            b.box(S.DARK, (xa, ya, -0.51), (xb, yb, 0.51), along='z', faces=out + 'zZyY')

    # Caibros de dentro, da linha da parede à cumeeira, na mesma linha dos que o kit põe sob o beiral
    n_r = max(1, int(2 * ex / 0.4))
    for k in range(n_r + 1):
        x = -ex + 0.12 + k * (2 * ex - 0.24) / n_r
        if abs(x) > X1 - 0.12:
            continue
        for sign in (-1, 1):
            rafter(b, x, (PLATE, sign * Z1), (peak, 0.0))
    # Cumeeira e terças: passam pelas empenas e aparecem sob o beiral lateral
    xe = ex - 0.1
    b.box(S.DARK, (-xe, peak - 0.26, -0.08), (xe, peak - 0.07, 0.08), along='x', faces='xXyzZ')
    mid_y = (PLATE + peak) / 2 - RAFTER_H
    for z in (-Z1 / 2, Z1 / 2):
        b.box(S.DARK, (-xe, mid_y - 0.15, z - 0.07), (xe, mid_y, z + 0.07), along='x', faces='xXyzZ')
    for sign in (-1, 1):  # pontas das vigas do topo das paredes, sob o beiral lateral
        for z in (-Z1, Z1):
            xa, xb = sorted((sign * (X1 + S.POST / 2), sign * xe))
            b.box(S.DARK, (xa, PLATE - TOP_BEAM, z - 0.07), (xb, PLATE, z + 0.07), along='x',
                  faces=('X' if sign > 0 else 'x') + 'yzZ')
    # Tirantes de parede a parede e pendurais até a cumeeira (chanfrados)
    for x in (-K, 0.0, K):
        b.box(S.DARK, (x - 0.08, PLATE - 0.2, -Z1 + 0.07), (x + 0.08, PLATE, Z1 - 0.07), along='z', faces='xXy')
        b.post(x, 0.0, PLATE, peak - 0.26, size=0.13, col=False, shape='chamfer')

    gables(b, roof, ex, peak)

    # Ripas ao comprido do telhado e pedras em cima, segurando as tábuas (enfeite: sem colisão)
    rng = random.Random(11)
    for sign in (-1, 1):
        for row, z in enumerate((0.75, 1.85, 2.95)):
            y = roof_y(z) + 0.035
            b.beam(S.DARK, (-ex + 0.12, y, sign * z), (ex - 0.12, y, sign * z), 0.1, 0.07, bottom=False)
            n = 3 if row == 1 else 4
            for k in range(n):
                x = (k + 0.5) / n * 2 * (ex - 0.6) - (ex - 0.6) + rng.uniform(-0.35, 0.35)
                if sign < 0 and CHIMNEY[0] - 0.4 < x < CHIMNEY[2] + 0.4 and z > 1.3:
                    x = CHIMNEY[2] + 0.6  # longe da chaminé
                rock(b, rng, x, sign * z + rng.uniform(-0.03, 0.03), roof_y)
    return roof, roof_y


def rafter(b, x, eave, ridge, w=RAFTER_W, d=RAFTER_H):
    """
    Caibro de dentro, da linha da parede (ponto `eave` = (y, z) da face de baixo das tábuas) até a
    cumeeira (`ridge`). Só as faces que se veem de baixo: fundo e dois lados.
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


def gables(b, roof, ex, peak):
    """
    Tábuas de empena (hafu) por fora das beiradas, do beiral à cumeeira, com a ponta de baixo
    cortada em bisel, e o enfeite pendurado (gegyo) cobrindo o encontro lá em cima.
    """
    tan = math.tan(ROOF['pitch'])
    ez = roof['half'][1]
    top_y = roof['eave_y'] + tan * ez          # topo das tábuas na cumeeira
    w, depth = 0.24, 0.05                      # altura da tábua e espessura
    for sign in (-1, 1):
        x = sign * (ex + depth / 2 + 0.005)
        with b.details():
            for zs in (-1, 1):
                # Perfil no plano (u = z, v = y), da ponta do beiral à cumeeira
                z_end = zs * (ez + 0.08)
                y_end = roof['eave_y'] - tan * 0.08
                prof = [(z_end, y_end + 0.06), (z_end, y_end - w + 0.06),
                        (0.0, top_y - w + 0.04), (0.0, top_y + 0.06)]
                AD.extrude(b, S.DARK, prof, (x, 0, 0), (0, 0, 1), (0, 1, 0), depth)
            # Gegyo: placa recortada em leque pendurada no vértice, com dois olhos de bronze
            g = 0.3
            yv = top_y - w + 0.06
            prof = [(-0.07, yv + 0.02), (0.07, yv + 0.02), (0.14, yv - 0.12), (0.2, yv - g * 0.62), (0.11, yv - g * 0.8),
                    (0.0, yv - g), (-0.11, yv - g * 0.8), (-0.2, yv - g * 0.62), (-0.14, yv - 0.12)]
            AD.extrude(b, S.DARK, prof, (x, 0, 0), (0, 0, 1), (0, 1, 0), depth * 0.8)
            for zz in (-0.08, 0.08):
                AD.extrude(b, S.BRONZE, [(0.028 * math.cos(2 * math.pi * j / 8) + zz, 0.028 * math.sin(2 * math.pi * j / 8)
                                          + yv - g * 0.45) for j in range(8)],
                           (x + sign * depth * 0.45, 0, 0), (0, 0, 1), (0, 1, 0), 0.015)
    return peak


def front_posts(b):
    """Pedras sob os pilares da frente e mãos-francesas entre eles e a viga do topo (acima de 2,2 m)."""
    top = PLATE - TOP_BEAM
    s = S.POST / 2
    with b.details():
        for n in range(NX + 1):
            x = -X1 + n * K
            AD.stone_base(b, x, Z1, 0.0, 0.11, 0.15, 0.12, n=8)
            for side in (-1, 1):
                if abs(x + side * 0.5) > X1 or abs(x) < 0.01:   # no pilar do meio fica a placa
                    continue
                AD.chamfer_beam(b, S.DARK, (x + side * s, 2.28, Z1), (x + side * 0.5, top + 0.02, Z1), 0.08, 0.08)


def sign_board(b):
    """
    Placa da oficina pendurada na viga da frente, sobre o pilar do meio (a borda de baixo fica a
    2,26 m): moldura escura, tábua clara, o emblema de bronze (círculo cortado por um traço) e dois
    "ideogramas" inventados de cada lado.
    """
    top = PLATE - TOP_BEAM
    zf = Z1 + S.BEAM / 2
    x0, x1, y0, y1 = -0.66, 0.66, 2.26, 2.62
    with b.details():
        for x in (-0.45, 0.45):     # ganchos da viga à placa
            b.box(S.BRONZE, (x - 0.012, y1, zf + 0.02), (x + 0.012, top + 0.04, zf + 0.035), faces='xXzZ')
        b.box(S.DARK, (x0, y0, zf + 0.01), (x1, y1, zf + 0.06), along='x')
        z = zf + 0.065
        b.quad(S.WOOD, [(x0 + 0.05, y0 + 0.05, z), (x1 - 0.05, y0 + 0.05, z), (x1 - 0.05, y1 - 0.05, z),
                        (x0 + 0.05, y1 - 0.05, z)], out=(0, 0, 1))
        cy = (y0 + y1) / 2
        ring = [(0.1 * math.cos(2 * math.pi * j / 14), cy + 0.1 * math.sin(2 * math.pi * j / 14), z + 0.012)
                for j in range(15)]
        AD.rope(b, S.BRONZE, ring, 0.014, n=4)
        b.box(S.BRONZE, (-0.15, cy - 0.016, z), (0.15, cy + 0.016, z + 0.026), along='x', faces='xXyYZ')
        zs = z + 0.003
        for gx, flip in ((-0.38, 1), (0.38, -1)):
            stroke(b, S.DARK, gx, cy + 0.08, zs, 0.2, 0.035)
            stroke(b, S.DARK, gx - 0.04 * flip, cy, zs, 0.2, 0.03, angle=math.radians(90))
            stroke(b, S.DARK, gx + 0.05 * flip, cy - 0.01, zs, 0.13, 0.03, angle=math.radians(-60 * flip))
            stroke(b, S.DARK, gx + 0.03, cy - 0.09, zs, 0.16, 0.03, angle=math.radians(8))
            stroke(b, S.DARK, gx + 0.07 * flip, cy + 0.03, zs, 0.04, 0.035, angle=math.radians(45))


def forge(b, roof_y):
    """
    Forja de pedra: fornalha com boca de cinzas, brasas e carvão; coifa de barro sobre dois apoios,
    com moldura de madeira; chaminé que afina, com anéis e capa, saindo pela água de trás; fole de
    caixa ao lado da fornalha e ferramentas do fogo penduradas por cima dele.
    """
    x0, z0, x1, z1 = FORGE
    cx0, cz0, cx1, cz1 = CHIMNEY
    hx = HEARTH_X1
    top = roof_y(cz1) + 0.75
    # Corpo da fornalha (recuado 3 cm) e a laje de granito por cima, rente à colisão
    b.box(S.STONE, (x0, 0, z0), (hx - 0.03, HEARTH_H - 0.08, z1 - 0.03), faces='XZ')
    b.box(S.GRANITE, (x0, HEARTH_H - 0.08, z0), (hx, HEARTH_H, z1), faces='XZY')
    b.box(S.GRANITE, (x0, 0, z1 - 0.05), (hx, 0.1, z1), along='x', faces='XZY')   # degrau do pé
    mx, mz = (x0 + hx) / 2, (z0 + z1) / 2 + 0.1
    with b.details():
        # Boca de cinzas em arco na frente
        arch = [(-0.2, 0.12), (0.2, 0.12)] + [(0.2 * math.cos(math.pi * k / 6), 0.36 + 0.14 * math.sin(math.pi * k / 6))
                                              for k in range(7)]
        AD.extrude(b, S.GRANITE, [(u * 1.25, v - 0.02) for u, v in arch], (mx, 0, z1 - 0.03), (1, 0, 0), (0, 1, 0), 0.02)
        AD.extrude(b, S.DARK, arch, (mx, 0, z1 - 0.015), (1, 0, 0), (0, 1, 0), 0.012)
        # Leito de carvão com brasas e um montinho de carvão ao lado
        cbox(b, S.DARK, (mx, HEARTH_H, mz), (0.6, 0.03, 0.5), faces='xXzZY')
        rng = random.Random(3)
        for i in range(7):
            a = 2 * math.pi * i / 7
            AD.block(b, S.LACQUER if i % 2 else S.DARK, (mx + 0.15 * math.cos(a), HEARTH_H + 0.07, mz + 0.12 * math.sin(a)),
                     0.05, 0.04, 0.05, yaw=rng.uniform(0, 3))
        AD.lathe(b, S.LACQUER, mx, mz, [(0.1, HEARTH_H + 0.03), (0.06, HEARTH_H + 0.08), (0.0, HEARTH_H + 0.09)], n=6)
        for i in range(9):
            px = x0 + 0.12 + rng.uniform(0, 0.25)
            pz = z1 - 0.12 - rng.uniform(0, 0.3)
            AD.block(b, S.DARK, (px, HEARTH_H + 0.04 + 0.03 * (i % 3), pz), 0.05, 0.035, 0.04, yaw=rng.uniform(0, 3))
    # Apoios da coifa, dos dois lados da boca
    b.box(S.STONE, (x0, HEARTH_H, z0), (x0 + 0.16, HOOD_Y0, z0 + 0.7), faces='XZ')
    b.box(S.STONE, (hx - 0.16, HEARTH_H, z0), (hx, HOOD_Y0, z0 + 0.7), faces='xXZ')
    # Coifa de barro: do contorno da forja até a chaminé, com a boca escura de fuligem por baixo
    lo = [(x0, HOOD_Y0, z1), (x1, HOOD_Y0, z1), (x1, HOOD_Y0, z0), (x0, HOOD_Y0, z0)]
    hi = [(cx0, HOOD_Y1, cz1), (cx1, HOOD_Y1, cz1), (cx1, HOOD_Y1, cz0), (cx0, HOOD_Y1, cz0)]
    for i, out in ((0, (0, 0.4, 1)), (1, (1, 0.4, 0)), (3, (-1, 0.4, 0))):
        j = (i + 1) % 4
        b.quad(S.EARTH, [lo[i], lo[j], hi[j], hi[i]], out=out)
    b.quad(S.DARK, lo, out=(0, -1, 0))
    # Moldura de madeira em volta da boca da coifa e um anel de ferro no meio da subida
    b.box(S.DARK, (x0, HOOD_Y0 - 0.12, z1 - 0.02), (x1 + 0.02, HOOD_Y0, z1 + 0.03), along='x', faces='xXyYZ')
    b.box(S.DARK, (x1 - 0.03, HOOD_Y0 - 0.12, z0), (x1 + 0.02, HOOD_Y0, z1 - 0.02), along='z', faces='XyY')
    with b.details():
        t = 0.5
        mid = [tuple(p + (q - p) * t for p, q in zip(a, c)) for a, c in zip(lo, hi)]
        band = [tuple(p + (q - p) * (t + 0.07) for p, q in zip(a, c)) for a, c in zip(lo, hi)]
        for i, out in ((0, (0, 0.4, 1)), (1, (1, 0.4, 0))):
            j = (i + 1) % 4
            pts = [mid[i], mid[j], band[j], band[i]]
            push = 0.012
            pts = [(px + out[0] * push, py, pz + out[2] * push) for px, py, pz in pts]
            b.quad(S.BRONZE, pts, out=out)

    # Chaminé de pedra que afina, com anel de granito onde passa o telhado e outro perto do topo
    rect = (cx0, cz0, cx1, cz1)
    y_roof = roof_y(cz1)
    frustum(b, S.STONE, rect, HOOD_Y1, top - 0.28, k=0.9, faces='xXzZ')
    k_at = lambda y: 1.0 - 0.1 * (y - HOOD_Y1) / (top - 0.28 - HOOD_Y1)  # noqa: E731

    def collar(y, h, grow, mat=S.GRANITE):
        k = k_at(y)
        cx, cz = (cx0 + cx1) / 2, (cz0 + cz1) / 2
        hx_, hz_ = (cx1 - cx0) / 2 * k + grow, (cz1 - cz0) / 2 * k + grow
        b.box(mat, (cx - hx_, y, cz - hz_), (cx + hx_, y + h, cz + hz_), faces='xXzZyY')
        return cx, cz, hx_, hz_

    collar(y_roof - 0.02, 0.12, 0.05)                         # rufo onde a chaminé sai do telhado
    collar(top - 0.48, 0.08, 0.035)                           # anel no meio
    cx, cz, hx_, hz_ = collar(top - 0.28, 0.08, 0.05)         # anel de baixo da capa
    # Quatro pés de pedra nos cantos (a fumaça sai entre eles), a capa e o chapéu em ponta
    with b.details():
        for sx in (-1, 1):
            for sz in (-1, 1):
                px, pz = cx + sx * (hx_ - 0.1), cz + sz * (hz_ - 0.1)
                b.box(S.STONE, (px - 0.07, top - 0.2, pz - 0.07), (px + 0.07, top - 0.05, pz + 0.07), faces='xXzZ')
    b.box(S.DARK, (cx - hx_ + 0.06, top - 0.2, cz - hz_ + 0.06), (cx + hx_ - 0.06, top - 0.05, cz + hz_ - 0.06),
          faces='xXzZ')
    cap = (cx - hx_ - 0.05, cz - hz_ - 0.05, cx + hx_ + 0.05, cz + hz_ + 0.05)
    b.box(S.GRANITE, (cap[0], top - 0.05, cap[1]), (cap[2], top + 0.02, cap[3]), faces='xXzZyY')
    frustum(b, S.GRANITE, cap, top + 0.02, top + 0.12, k=0.15, faces='xXzZY')
    bellows(b, x1)
    fire_tools(b, x1, z0, z1)
    # Colisão: o bloco da forja até o forro e a chaminé acima do telhado
    b.col_box((x0, 0, z0), (x1, HOOD_Y1, z1))
    b.col_box((cx0, HOOD_Y1, cz0), (cx1, top, cz1))


def bellows(b, x1):
    """
    Fole de caixa (fuigo) ao lado da fornalha, dentro da colisão da forja: caixa de tábuas com
    réguas escuras nas quinas, tampa, a vareta do pistão saindo na frente com o cabo atravessado e o
    cano de barro que entra na fornalha.
    """
    _, z0, _, z1 = FORGE
    xa, xb = HEARTH_X1 + 0.03, x1 - 0.03
    za, zb = z0 + 0.15, z1 - 0.07
    h = 0.58
    b.box(S.WOOD, (xa, 0.06, za), (xb, h, zb), along='z', faces='xXzZY')
    with b.details():
        for z in (za, zb):              # réguas das quinas e o pé
            for x in (xa, xb):
                b.box(S.DARK, (x - 0.025, 0, z - 0.025), (x + 0.025, h + 0.02, z + 0.025), faces='xXzZY')
        for y in (0.06, h - 0.04):
            b.box(S.DARK, (xa - 0.015, y, za), (xb + 0.015, y + 0.05, zb), along='z', faces='xXY')
        b.box(S.DARK, (xa - 0.02, h, za - 0.02), (xb + 0.02, h + 0.03, zb + 0.02), along='z', faces='xXzZY')
        # Vareta do pistão e cabo atravessado, rente à frente
        cx, cy = (xa + xb) / 2, 0.36
        AD.chamfer_beam(b, S.DARK, (cx, cy, zb), (cx, cy, zb + 0.05), 0.04, 0.04)
        AD.chamfer_beam(b, S.WOOD, (xa + 0.02, cy, zb + 0.07), (xb - 0.02, cy, zb + 0.07), 0.05, 0.05)
        # Cano de barro do fole para a fornalha, por cima da laje
        # (sobe da tampa e entra de lado na fornalha, por baixo da laje)
        AD.rope(b, S.EARTH, [(cx, h + 0.02, za + 0.12), (cx, h + 0.08, za + 0.12), (cx - 0.06, h + 0.12, za + 0.12),
                             (HEARTH_X1 - 0.04, h + 0.12, za + 0.12)], 0.04, n=6)


def fire_tools(b, x1, z0, z1):
    """Tenaz, atiçador e pá do fogo pendurados num cabide de madeira sob a coifa, por cima do fole."""
    zw = z0 + 0.03
    xa, xb = HEARTH_X1 + 0.03, x1 - 0.03
    y = HOOD_Y0 - 0.16
    with b.details():
        b.box(S.DARK, (xa, y - 0.06, zw), (xb, y, zw + 0.05), along='x', faces='xXyYZ')
        z = zw + 0.08
        # Tenaz: duas hastes que se cruzam no rebite, com as bocas para baixo
        tx = xa + 0.1
        AD.chamfer_beam(b, S.BRONZE, (tx - 0.03, y - 0.02, z), (tx + 0.04, y - 0.62, z), 0.02, 0.02)
        AD.chamfer_beam(b, S.BRONZE, (tx + 0.03, y - 0.02, z + 0.015), (tx - 0.04, y - 0.62, z + 0.015), 0.02, 0.02)
        AD.chamfer_beam(b, S.BRONZE, (tx + 0.04, y - 0.62, z), (tx + 0.02, y - 0.74, z), 0.03, 0.02)
        AD.chamfer_beam(b, S.BRONZE, (tx - 0.04, y - 0.62, z + 0.015), (tx - 0.02, y - 0.74, z + 0.015), 0.03, 0.02)
        # Atiçador com o gancho na ponta
        px = tx + 0.14
        AD.chamfer_beam(b, S.BRONZE, (px, y - 0.02, z), (px, y - 0.8, z), 0.018, 0.018)
        AD.chamfer_beam(b, S.BRONZE, (px, y - 0.8, z), (px + 0.05, y - 0.86, z), 0.018, 0.018)
        AD.extrude(b, S.BRONZE, [(-0.03, 0), (0.03, 0), (0.03, 0.03), (-0.03, 0.03)], (px, y - 0.05, z), (1, 0, 0),
                   (0, 1, 0), 0.015)
        # Pá do carvão
        sx = tx + 0.27
        AD.chamfer_beam(b, S.WOOD, (sx, y - 0.02, z), (sx, y - 0.5, z), 0.025, 0.025)
        AD.extrude(b, S.BRONZE, [(-0.07, 0.0), (0.07, 0.0), (0.06, -0.2), (0.0, -0.23), (-0.06, -0.2)],
                   (sx, y - 0.5, z), (1, 0, 0), (0, 1, 0), 0.012)


def tub(b):
    """Tina de água (para temperar o ferro): aduelas que abrem para cima, dois aros e uma concha."""
    x, z, r, h = TUB
    AD.lathe(b, S.WOOD, x, z, [(r * 0.9, 0.0), (r, h)], n=12, smooth=False)
    AD.lathe(b, S.WOOD, x, z, [(r - 0.03, h), (r * 0.9 - 0.03, h - 0.12)], n=12, smooth=False)   # boca por dentro
    b.quad(S.TILE, [(x + (r - 0.04) * math.cos(2 * math.pi * j / 12 + math.pi / 12), h - 0.1,
                     z + (r - 0.04) * math.sin(2 * math.pi * j / 12 + math.pi / 12)) for j in range(12)], out=(0, 1, 0))
    with b.details():
        for y, rr in ((0.12, r * 0.92), (h - 0.14, r * 0.985)):
            AD.lathe(b, S.BAMBOO, x, z, [(rr + 0.012, y), (rr + 0.022, y + 0.025), (rr + 0.012, y + 0.05)], n=12)
        # Concha de bambu atravessada na boca
        AD.chamfer_beam(b, S.BAMBOO, (x - r - 0.02, h + 0.02, z + 0.05), (x + r * 0.5, h + 0.03, z - 0.06), 0.03, 0.03)
        AD.lathe(b, S.BAMBOO, x + r * 0.55, z - 0.07, [(0.06, h - 0.02), (0.065, h + 0.08)], n=8, caps='y')


def anvil(b):
    """
    Bigorna sobre um toco cintado: corpo de perfil recortado (pé largo, cintura, mesa e calcanhar),
    chifre torneado para a direita e uma marreta encostada no toco.
    """
    x, z = ANVIL
    h = 0.5
    AD.lathe(b, S.WOOD, x, z, [(0.28, 0.0), (0.26, 0.06), (0.25, h)], n=10, caps='Y', sharp=(1,))
    with b.details():
        AD.lathe(b, S.DARK, x, z, [(0.285, 0.0), (0.29, 0.03), (0.27, 0.08)], n=10)            # casca no pé
        for y in (0.12, h - 0.1):
            AD.lathe(b, S.BRONZE, x, z, [(0.258, y), (0.265, y + 0.02), (0.258, y + 0.04)], n=10)   # cintas
    y0 = h
    prof = [(-0.2, 0.0), (0.2, 0.0), (0.2, 0.04), (0.1, 0.08), (0.08, 0.16), (0.16, 0.2), (0.2, 0.24),
            (0.2, 0.36), (-0.26, 0.36), (-0.26, 0.28), (-0.12, 0.24), (-0.08, 0.16), (-0.1, 0.08), (-0.2, 0.04)]
    AD.extrude(b, S.BRONZE, prof, (x, y0, z), (1, 0, 0), (0, 1, 0), 0.2)
    with b.details():
        # Chifre: cone torneado deitado, da frente da mesa até a ponta
        pts = [(x + 0.19, y0 + 0.3, z), (x + 0.26, y0 + 0.305, z), (x + 0.32, y0 + 0.315, z), (x + 0.37, y0 + 0.33, z)]
        AD.rope(b, S.BRONZE, pts, [0.06, 0.042, 0.024, 0.006], n=8, caps=True)
        # Furo quadrado na mesa e uma peça de ferro sendo batida
        b.quad(S.DARK, [(x - 0.2, y0 + 0.362, z - 0.025), (x - 0.15, y0 + 0.362, z - 0.025), (x - 0.15, y0 + 0.362, z + 0.025),
                        (x - 0.2, y0 + 0.362, z + 0.025)], out=(0, 1, 0))
        AD.chamfer_beam(b, S.LACQUER, (x - 0.06, y0 + 0.38, z - 0.03), (x + 0.15, y0 + 0.38, z + 0.02), 0.035, 0.02)
        # Marreta encostada no toco: cabo chanfrado e cabeça torneada
        AD.chamfer_beam(b, S.WOOD, (x - 0.5, 0.0, z + 0.3), (x - 0.3, 0.72, z + 0.12), 0.045, 0.045)
        AD.rope(b, S.BRONZE, [(x - 0.29, 0.73, z - 0.02), (x - 0.29, 0.73, z + 0.24)], [0.06, 0.06], n=8, caps=True)
    b.col_box((x - 0.29, 0, z - 0.27), (x + 0.33, y0 + 0.36, z + 0.27))


def bench(b):
    """
    Bancada de carpinteiro na parede direita, com cavaletes, prateleira, caixa de ferramentas, um
    macete e, na prateleira de baixo, dois fardos de palha de carvão (tawara).
    """
    x0, z0, x1, z1 = BENCH
    b.box(S.WOOD, (x0, BENCH_H - 0.08, z0), (x1, BENCH_H, z1), along='z', faces='xyYzZ')
    for z in (z0 + 0.3, z1 - 0.3):
        b.box(S.DARK, (x0 + 0.08, 0, z - 0.06), (x1 - 0.06, BENCH_H - 0.08, z + 0.06), faces='xzZ')
    b.box(S.WOOD, (x0 + 0.1, 0.26, z0 + 0.36), (x1 - 0.06, 0.3, z1 - 0.36), along='z', faces='xY')
    # Caixa de ferramentas aberta, uma tábua aplainada e um macete de madeira
    b.box(S.DARK, (x0 + 0.3, BENCH_H, z0 + 0.15), (x1 - 0.08, BENCH_H + 0.2, z0 + 0.75), along='z', faces='xXzZ')
    b.box(S.WOOD, (x0 + 0.3, BENCH_H + 0.12, z0 + 0.15), (x1 - 0.08, BENCH_H + 0.13, z0 + 0.75), along='z', faces='Y')
    b.box(S.WOOD, (x0 + 0.08, BENCH_H, z0 + 1.0), (x0 + 0.34, BENCH_H + 0.05, z1 - 0.1), along='z', faces='xXzZY')
    cbox(b, S.WOOD, (x1 - 0.3, BENCH_H, z1 - 0.5), (0.13, 0.13, 0.24), along='z', faces='xXzZY')
    b.box(S.DARK, (x1 - 0.62, BENCH_H + 0.045, z1 - 0.52), (x1 - 0.3, BENCH_H + 0.085, z1 - 0.48), along='x', faces='xyYzZ')
    with b.details():
        # Plaina e formões na caixa; torno de madeira na ponta da frente
        AD.block(b, S.WOOD, (x0 + 0.5, BENCH_H + 0.21, z0 + 0.32), 0.04, 0.12, 0.05)
        for i in range(3):
            AD.chamfer_beam(b, S.DARK, (x0 + 0.42 + 0.07 * i, BENCH_H + 0.13, z0 + 0.5),
                            (x0 + 0.42 + 0.07 * i, BENCH_H + 0.3, z0 + 0.56), 0.03, 0.03)
        b.box(S.DARK, (x0 - 0.02, BENCH_H - 0.25, z1 - 0.26), (x0 + 0.04, BENCH_H + 0.06, z1 - 0.08), along='y', faces='xzZY')
        AD.chamfer_beam(b, S.WOOD, (x0 - 0.06, BENCH_H - 0.1, z1 - 0.17), (x0 + 0.12, BENCH_H - 0.1, z1 - 0.17), 0.035, 0.035)
        # Fardos de carvão na prateleira: rolos de palha amarrados, com o carvão aparecendo na boca
        for zc in (z0 + 0.72, z0 + 1.42):
            cx, cy, r, half = (x0 + x1) / 2 + 0.03, 0.3 + 0.17, 0.17, 0.3
            pts = [(cx, cy, zc - half), (cx, cy, zc - half * 0.5), (cx, cy, zc), (cx, cy, zc + half * 0.5), (cx, cy, zc + half)]
            AD.rope(b, S.THATCH, pts, [r * 0.8, r * 0.97, r, r * 0.97, r * 0.8], n=8, swap_uv=True)
            for zz, out in ((zc - half, -1), (zc + half, 1)):   # boca com o carvão estufando
                rim = [(cx + r * 0.8 * math.cos(2 * math.pi * j / 8), cy + r * 0.8 * math.sin(2 * math.pi * j / 8), zz)
                       for j in range(8)]
                AD._fan(b, S.DARK, (cx, cy, zz + out * 0.04), rim, (0, 0, out))
            for zz in (zc - half * 0.55, zc + half * 0.55):   # amarras
                ring =[(cx + (r * 0.99) * math.cos(2 * math.pi * j / 8), cy + (r * 0.99) * math.sin(2 * math.pi * j / 8), zz)
                        for j in range(9)]
                AD.rope(b, S.DARK, ring, 0.014, n=4)
    b.col_box((x0, 0, z0), (x1, BENCH_H, z1))


def blade_rack(b):
    """Estante de lâminas na parede direita, acima da bancada: dois cabides com pinos e três lâminas."""
    xw = X1 - INNER                       # face de dentro da parede
    za, zb = -1.95, -0.75
    with b.details():
        for z in (za + 0.12, zb - 0.12):
            b.box(S.DARK, (xw - 0.035, 1.2, z - 0.035), (xw, 1.98, z + 0.035), faces='xzZyY')
            for y in (1.32, 1.56, 1.8):
                b.box(S.DARK, (xw - 0.11, y - 0.03, z - 0.02), (xw - 0.035, y, z + 0.02), along='x', faces='xzZyY')
        # Lâminas deitadas nos pinos: espada longa, espada curta e uma faca de mato
        for y, length, width, sori in ((1.8, 1.1, 0.045, 0.03), (1.56, 0.8, 0.042, 0.02), (1.32, 0.55, 0.07, 0.0)):
            z0 = (za + zb) / 2 - length / 2
            hilt = 0.22 if length > 0.6 else 0.14
            blade_len = length - hilt
            n = 6
            top, bottom = [], []
            for k in range(n + 1):
                t = k / n
                lift = sori * 4 * t * (1 - t) + sori * t
                wk = width * (1 - 0.3 * t)
                top.append((hilt + blade_len * t, lift + wk))
                bottom.append((hilt + blade_len * t, lift))
            tip = (length + 0.03, sori + width * 0.4 if sori else width * 0.5)
            prof = bottom + [tip] + list(reversed(top))
            AD.extrude(b, S.TILE, prof, (xw - 0.075, y, z0), (0, 0, 1), (0, 1, 0), 0.008)
            # Cabo de madeira escura com a guarda de bronze
            AD.chamfer_beam(b, S.DARK, (xw - 0.075, y + width * 0.5, z0), (xw - 0.075, y + width * 0.5, z0 + hilt - 0.02),
                            0.03, width * 0.8)
            AD.extrude(b, S.BRONZE, [(-0.045, -0.035), (0.045, -0.035), (0.045, 0.035), (-0.045, 0.035)],
                       (xw - 0.075, y + width * 0.5, z0 + hilt - 0.01), (1, 0, 0), (0, 1, 0), 0.015)


def tools(b):
    """Ferramentas penduradas na parede do fundo, numa régua com pinos (enfeite, sem colisão)."""
    zw = -Z1 + INNER          # face de dentro da parede
    y = 1.86                  # topo da régua
    b.box(S.DARK, (0.25, y - 0.09, zw), (2.45, y, zw + 0.045), along='x', faces='xXyYZ')
    z = zw + 0.06
    with b.details():
        for px in (0.5, 0.95, 1.4, 1.85, 2.32):   # pinos
            b.box(S.DARK, (px - 0.02, y - 0.07, zw + 0.045), (px + 0.02, y - 0.03, zw + 0.1), along='z', faces='xXyYZ')
        # Serrote: cabo enrolado e lâmina que alarga para a ponta
        AD.chamfer_beam(b, S.DARK, (0.5, y - 0.03, z), (0.5, y - 0.45, z), 0.04, 0.03)
        teeth = []
        for k in range(12):          # fio de dentes do lado direito, do cabo para a ponta
            t = k / 11
            teeth.append((0.03 + 0.07 * t + (0.012 if k % 2 else 0.0), -0.55 * t))
        AD.extrude(b, S.TILE, [(-0.03, 0)] + teeth + [(0.02, -0.6), (-0.07, -0.55)], (0.5, y - 0.45, z),
                   (1, 0, 0), (0, 1, 0), 0.006)
        # Martelo de forja, pendurado pela cabeça, e um martelo pequeno
        AD.chamfer_beam(b, S.WOOD, (0.95, y - 0.12, z), (0.95, y - 0.85, z), 0.04, 0.035)
        AD.chamfer_beam(b, S.BRONZE, (0.83, y - 0.13, z), (1.08, y - 0.13, z), 0.09, 0.08)
        AD.chamfer_beam(b, S.WOOD, (1.17, y - 0.1, z), (1.17, y - 0.55, z), 0.03, 0.025)
        AD.chamfer_beam(b, S.BRONZE, (1.1, y - 0.1, z), (1.25, y - 0.1, z), 0.05, 0.05)
        # Tenaz: duas hastes cruzadas e o rebite
        AD.chamfer_beam(b, S.BRONZE, (1.36, y - 0.08, z), (1.47, y - 0.85, z), 0.025, 0.025)
        AD.chamfer_beam(b, S.BRONZE, (1.47, y - 0.08, z + 0.02), (1.36, y - 0.85, z + 0.02), 0.025, 0.025)
        AD.extrude(b, S.BRONZE, [(0.02 * math.cos(2 * math.pi * j / 6), 0.02 * math.sin(2 * math.pi * j / 6)) for j in range(6)],
                   (1.415, y - 0.23, z + 0.035), (1, 0, 0), (0, 1, 0), 0.02)
        # Machado: cabo e lâmina em cunha com o fio curvo
        AD.chamfer_beam(b, S.WOOD, (1.85, y - 0.05, z), (1.85, y - 0.8, z), 0.045, 0.035)
        AD.extrude(b, S.BRONZE, [(0.0, -0.08), (0.12, -0.12), (0.2, -0.17), (0.23, -0.07), (0.22, 0.04), (0.17, 0.09),
                                 (0.1, 0.05), (0.0, 0.03)],
                   (1.86, y - 0.22, z), (1, 0, 0), (0, 1, 0), 0.025)
        # Esquadro de carpinteiro (sashigane)
        AD.extrude(b, S.TILE, [(0, 0), (0.04, 0), (0.04, 0.56), (0.16, 0.56), (0.16, 0.6), (0, 0.6)],
                   (2.24, y - 0.7, z), (1, 0, 0), (0, 1, 0), 0.008)


def planks(b):
    """Tábuas encostadas por fora na parede esquerda; a colisão é uma rampa íngreme (ela não sobe)."""
    xw = -X1 - 0.1
    z0, z1 = PLANKS_Z
    rng = random.Random(5)
    n = 4
    for i in range(n):
        z = z0 + 0.17 + (z1 - z0 - 0.34) * i / (n - 1)
        top = rng.uniform(1.85, 2.2)
        run = rng.uniform(0.55, 0.72)
        b.beam(S.WOOD, (xw - run, 0.0, z), (xw + 0.02 * i, top, z + rng.uniform(-0.04, 0.04)), 0.3, 0.045, bottom=False)
    b.col_ramp((xw, 2.0, (z0 + z1) / 2), '-x', z1 - z0, 0.68)


def build():
    b = Building('workshop')
    rect = (-X1, -Z1, X1, Z1)
    # Chão de terra batida, um pouco para fora da frente (3 cm: sem colisão)
    b.box(S.EARTH, (-X1, 0, -Z1), (X1, 0.03, Z1 + 0.45), faces='YZ')
    # Corpo aberto: a estrutura não fecha a colisão; paredes, pilares e móveis têm a sua
    b.frame(rect, 0, PLATE, NX, NZ, sill=False, col=False, post_shape='chamfer')
    walls(b)
    roof, roof_y = roof_and_ceiling(b)
    front_posts(b)
    sign_board(b)
    forge(b, roof_y)
    tub(b)
    b.col_box((TUB[0] - 0.37, 0, TUB[1] - 0.37), (TUB[0] + 0.37, TUB[3], TUB[1] + 0.37))
    anvil(b)
    bench(b)
    blade_rack(b)
    tools(b)
    planks(b)

    # Conferência das medidas de jogo (a Nagi entra andando e alcança o beiral do chão)
    under = roof['lip_y'] - FASCIA
    assert S.EAVE_GRAB[0] <= roof['lip_y'] <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {roof["lip_y"]:.2f}'
    assert under >= S.OPENING_MIN[1], f'altura livre sob a laje do telhado: {under:.2f} m'
    assert K - S.POST >= S.OPENING_MIN[0]
    print(f'WORKSHOP passagem: vao_entre_pilares={K - S.POST:.2f} altura_livre_viga={PLATE - TOP_BEAM:.2f} '
          f'altura_livre_colisao={under:.2f} m')
    return b


CLOSE = [
    ('front', dict(az=15, el=-4, center=(-1.0, 2.0, 2.8), size=3.6)),
    ('forge', dict(az=0, el=4, center=(-2.7, 1.15, -1.9), size=2.3)),
    ('anvil', dict(az=35, el=6, center=(-1.9, 0.6, -0.6), size=1.7)),
    ('tools', dict(az=0, el=0, center=(1.2, 1.25, -2.6), size=2.8)),
    ('bench', dict(az=-50, el=0, center=(3.1, 1.15, -1.1), size=2.4)),
    ('chimney', dict(az=200, el=15, center=(-2.9, 3.6, -2.3), size=1.8)),
    ('gable', dict(az=70, el=8, center=(3.9, 2.9, 0.0), size=3.4)),
]
finish(build(), budget=8000, closeups=CLOSE)
