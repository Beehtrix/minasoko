"""
Torre de canto de castelo (sumi-yagura): base alta de pedra com as faces inclinadas (ishigaki) e
os cantos de pedra lavrada, um bloco branco e fechado de dois andares (o de baixo com a metade
inferior revestida de tábuas escuras deitadas, seteiras e uma janela de grade com a tampa de
madeira aberta para cima), telhado de telha em saia entre os andares e, em cima, um irimoya de
telha com cumeeira alta, peixes de bronze (shachihoko) nas pontas e um frontão triangular
(chidori-hafu) na água da frente. Na face de dentro do forte (-z), uma porta de tábuas no nível do
topo da base, com um patamar e uma escada de madeira que desce encostada na base.

Kit 2 (detalhado): a face da base faz a curva côncava do ishigaki (mais deitada no pé, quase em pé
no alto), com uma fiada de capa de pedra lavrada e os blocos dos cantos alternando comprido e curto
(sangi-zumi) em relevo; ripas verticais modeladas sobre as tábuas deitadas; seteiras triangulares e
quadradas com moldura de reboco em relevo e o vão chanfrado; janelas de grade com barras rebocadas,
moldura, peitoril e verga; porta com ferragens de bronze; os dois telhados com telhas redondas,
espigões modelados e o beiral e os caibros rebocados de branco (como no castle-keep); o irimoya de cima com cumeeira em camadas, telhas de demônio,
peixes de bronze, enfeites de bronze (gegyo) e treliça vertical (kitsure-goshi) nas empenas; e o
chidori-hafu com tábuas de empena rebocadas, telhas, rolos nas beiradas e no rincão, telha de demônio e
gegyo. A colisão é a mesma da versão anterior.

Caminho da Nagi (simulado com o controle real): sobe a escada andando (32 graus) até o patamar
(3,0 m) e a porta; do patamar, do lado de fora do beiral, pula e se pendura na aba do telhado em
saia (5,8 m); de pé nessa aba, pendura no beiral de cima (8,6 m) e anda até a cumeeira (10,2 m),
pelas águas da frente e de trás (a empena e o frontão seguram; ela contorna). A parede da base
não se sobe pelo meio das faces (a saliência de cima é estreita para ela se içar); nos quatro
cantos, onde a saliência é mais funda, ela alcança o topo (3,0 m) pendurando-se.

Rodar:  blender -b -P tools/blender/build-castle-turret.py   (ou: npm run assets:build -- castle-turret)
Gera:   assets-src/castle-turret.blend, frontend/public/assets/models/castle-turret.glb,
        docs/previews/castle-turret.png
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
UP = Vector((0, 1, 0))
BASE_H = 3.0                    # altura da base de pedra
FOOT, TOP = 3.8, 3.2            # meia largura da base no pé e no topo (7,6 m afinando para 6,4 m)
COL = 3.45                      # meia largura da colisão da base (prisma reto)
CAP_Y = BASE_H - 0.24           # pé da fiada de capa (a face curva vai do chão até aqui)
CAP_OUT = 0.05                  # quanto a capa passa da face no alto
H1, H2 = 1.5 * K, K             # meia largura do 1º andar (3 ken) e do 2º (2 ken)
PLATE1 = 5.86                   # topo das paredes do 1º andar (a aba do telhado em saia fica a ~5,8 m)
BOARDS = BASE_H + 1.4           # topo do revestimento de tábuas
OV1 = 0.9                       # beiral do telhado em saia
PITCH1 = math.radians(28)
STEP = 2.8                      # da aba do telhado em saia à aba do telhado de cima
OV2 = OV1 + (H1 - H2) - 0.9     # o beiral de cima fica 0,9 m para dentro do de baixo (ela pula de fora dele)
PITCH2, SAG2, HIP2, LIP2 = math.radians(32), 0.3, 0.55, 0.6
RIDGE2 = (0.36, 0.36)           # cumeeira do telhado de cima (largura, altura)
SHACHI = 1.15                   # escala dos peixes de bronze (o perfil tem ~1 m de altura)
GABLE_INSET2 = 0.35
# Telhados do kit 2 com o beiral e os caibros rebocados de branco, como os do castle-keep (o mesmo castelo)
EAVES = dict(detail=True, fascia_mat=S.PLASTER, rafter_mat=S.PLASTER)
# Escada: porta e patamar no vão esquerdo da face de trás (de quem olha de dentro do forte: x < 0)
DOOR_X, DOOR_W, DOOR_H = -K, 1.1, 1.95
LAND_X0, LAND_X1 = DOOR_X - 0.8, DOOR_X + 0.8
STAIR_Z0, STAIR_Z1 = -4.95, -3.85      # a escada desce para +x, rente ao pé da base
RISE, RUN, NSTEPS = 0.1875, 0.3, 16     # 32 graus

AXES = {  # lado -> (eixo ao longo da parede, sinal para fora, face escondida de uma caixa encostada)
    'front': ('x', 1, 'z'), 'back': ('x', -1, 'Z'), 'right': ('z', 1, 'x'), 'left': ('z', -1, 'X'),
}


def P(side, half, s, y, d=0.0):
    """Ponto na parede `side` de um corpo de meia largura `half`: `s` ao longo dela, `d` para fora."""
    axis, sign, _ = AXES[side]
    return (s, y, sign * (half + d)) if axis == 'x' else (sign * (half + d), y, s)


def normal(side):
    axis, sign, _ = AXES[side]
    return (0, 0, sign) if axis == 'x' else (sign, 0, 0)


def along_vec(side):
    """Direção de `s` crescente ao longo da parede."""
    return (1, 0, 0) if AXES[side][0] == 'x' else (0, 0, 1)


def side_box(b, mat, side, half, s0, s1, y0, y1, depth, along=None, back=0.0, faces=None):
    """Caixa encostada na parede, saindo `depth` para fora (sem a face de trás)."""
    axis, _, hidden = AXES[side]
    lo, hi = P(side, half, s0, y0, back), P(side, half, s1, y1, depth)
    b.box(mat, lo, hi, along=along or axis, faces=(faces or 'xXyYzZ').replace(hidden, ''))


def span(side, half, s0, s1):
    """Dois pontos de planta sobre a parede (para b.panel)."""
    a, c = P(side, half, s0, 0), P(side, half, s1, 0)
    return (a[0], a[2]), (c[0], c[2])


def base_half(y):
    """
    Meia largura da face da base na altura y: curva côncava do ishigaki (ogi-no-kōbai), deitada
    no pé e quase em pé no alto, de FOOT no chão a TOP no pé da capa.
    """
    f = max(0.0, 1.0 - y / CAP_Y)
    return TOP + (FOOT - TOP) * f ** 1.45


def stone_base(b):
    """
    Base de pedra: face curva em fiadas, capa de pedra lavrada no alto (passa um pouco da face) e
    blocos de canto em relevo, alternando comprido e curto de uma fiada para a outra (sangi-zumi).
    """
    rows = [CAP_Y * k / 6 for k in range(7)]
    cap = TOP + CAP_OUT
    for side in AXES:
        n = normal(side)
        for y0, y1 in zip(rows, rows[1:]):
            h0, h1 = base_half(y0), base_half(y1)
            b.quad(S.STONE, [P(side, h0, -h0, y0), P(side, h0, h0, y0), P(side, h1, h1, y1), P(side, h1, -h1, y1)], out=n)
        # capa: face em pé, aba de baixo e o topo plano em volta do 1º andar
        b.quad(S.GRANITE, [P(side, cap, -cap, CAP_Y), P(side, cap, cap, CAP_Y), P(side, cap, cap, BASE_H),
                           P(side, cap, -cap, BASE_H)], out=n)
        b.quad(S.GRANITE, [P(side, TOP, -TOP, CAP_Y), P(side, TOP, TOP, CAP_Y), P(side, cap, cap, CAP_Y),
                           P(side, cap, -cap, CAP_Y)], out=(0, -1, 0))
        b.quad(S.GRANITE, [P(side, cap, -cap, BASE_H), P(side, cap, cap, BASE_H), P(side, H1, H1, BASE_H),
                           P(side, H1, -H1, BASE_H)], out=(0, 1, 0))
        # juntas da capa: sulcos escuros finos (quadros de pedra de ~1,3 m)
        for s in (-2.0, -0.65, 0.65, 2.0):
            b.quad(S.DARK, [P(side, cap, s - 0.012, CAP_Y + 0.01, 0.002), P(side, cap, s + 0.012, CAP_Y + 0.01, 0.002),
                            P(side, cap, s + 0.012, BASE_H - 0.01, 0.002), P(side, cap, s - 0.012, BASE_H - 0.01, 0.002)],
                   out=n)
    corner_stones(b)
    # Colisão: um prisma reto a meio caminho entre o pé e o topo. (Cunhas acompanhando a face
    # não servem: o controle dá a Nagi por "no chão" encostada numa face de 77 graus, e ela
    # ficava parada no meio da parede depois de pular contra ela.)
    b.col_prism([(-COL, -COL), (COL, -COL), (COL, COL), (-COL, COL)], 0.0, BASE_H)


def corner_stones(b):
    """Blocos de canto: cada fiada sai 5 cm da face, com uma junta funda entre as fiadas."""
    courses, gap, d = 5, 0.03, 0.05
    ch = CAP_Y / courses
    for side in AXES:
        n = normal(side)
        parity = 0 if AXES[side][0] == 'x' else 1
        u = along_vec(side)
        for i in range(courses):
            y0, y1 = i * ch + gap / 2, (i + 1) * ch - gap / 2
            h0, h1 = base_half(y0), base_half(y1)
            w = 1.05 if (i + parity) % 2 == 0 else 0.55
            for e in (1, -1):
                # face da frente: do canto (onde encontra o bloco da outra face) até o fim do bloco
                c0, c1 = e * (h0 + d), e * (h1 + d)
                i0, i1 = e * (h0 - w), e * (h1 - w)
                b.quad(S.GRANITE, [P(side, h0, c0, y0, d), P(side, h0, i0, y0, d), P(side, h1, i1, y1, d),
                                   P(side, h1, c1, y1, d)], out=n)
                # ponta do bloco (o degrau de 5 cm para a face de pedra)
                b.quad(S.GRANITE, [P(side, h0, i0, y0, 0), P(side, h0, i0, y0, d), P(side, h1, i1, y1, d),
                                   P(side, h1, i1, y1, 0)], out=tuple(-e * k for k in u))
                # topo do bloco (aparece na junta; o fundo quase não se vê)
                b.quad(S.GRANITE, [P(side, h1, c1, y1, 0), P(side, h1, i1, y1, 0), P(side, h1, i1, y1, d),
                                   P(side, h1, c1, y1, d)], out=(0, 1, 0))


def clapboards(b, side, y0, y1, rows=5):
    """
    Tábuas escuras deitadas e sobrepostas (shitami-ita), cada uma saindo 4 cm em baixo, presas por
    ripas verticais (oshibuchi) modeladas; régua em cima.
    """
    axis, _, _ = AXES[side]
    n = normal(side)
    h = (y1 - y0) / rows
    for i in range(rows):
        ya, yb = y0 + i * h, y0 + (i + 1) * h
        pts = [P(side, H1, -H1, ya, 0.05), P(side, H1, H1, ya, 0.05), P(side, H1, H1, yb, 0.01), P(side, H1, -H1, yb, 0.01)]
        uvs = [(ya / T, -H1 / T), (ya / T, H1 / T), (yb / T, H1 / T), (yb / T, -H1 / T)]  # veio deitado
        b.quad(S.DARK, pts, uvs, out=n)
        if i:  # a face de baixo de cada tábua (vista de quem olha de baixo)
            b.quad(S.DARK, [P(side, H1, -H1, ya, 0.05), P(side, H1, H1, ya, 0.05), P(side, H1, H1, ya, 0.0), P(side, H1, -H1, ya, 0.0)],
                   out=(0, -1, 0))
    for e in (1, -1):  # fecha as pontas no canto
        s = e * H1
        b.quad(S.DARK, [P(side, H1, s, y0, 0.0), P(side, H1, s, y0, 0.05), P(side, H1, s, y1, 0.05), P(side, H1, s, y1, 0.0)],
               out=(e, 0, 0) if axis == 'x' else (0, 0, e))
    side_box(b, S.DARK, side, H1, -H1 - 0.06, H1 + 0.06, y1 - 0.02, y1 + 0.1, 0.1)   # régua sobre as tábuas
    # ripas verticais: 9 por face, a não ser onde fica a porta
    with b.details():
        n_b = 9
        for k in range(n_b):
            s = -H1 + (k + 0.5) * 2 * H1 / n_b
            if side == 'back' and DOOR_X - DOOR_W / 2 - 0.35 < s < DOOR_X + DOOR_W / 2 + 0.35:
                continue
            side_box(b, S.DARK, side, H1, s - 0.035, s + 0.035, y0, y1 - 0.02, 0.085, along='y', faces='xXzZ')


def offset_poly(poly, delta):
    """Polígono convexo (anti-horário) recuado `delta` para dentro, aresta por aresta."""
    k = len(poly)
    lines = []
    for i in range(k):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
        dx, dy = bx - ax, by - ay
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln, dx / ln          # normal para dentro (polígono anti-horário)
        lines.append(((ax + nx * delta, ay + ny * delta), (dx, dy)))
    out = []
    for i in range(k):
        (p, d1), (q, d2) = lines[i - 1], lines[i]
        det = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((q[0] - p[0]) * d2[1] - (q[1] - p[1]) * d2[0]) / det
        out.append((p[0] + d1[0] * t, p[1] + d1[1] * t))
    return out


def loophole(b, side, half, s, y, shape='tri'):
    """
    Seteira (sama): triangular (para arco) ou quadrada (para arma de fogo). Moldura de reboco em
    relevo, com a borda da frente plana e o vão chanfrado para dentro até o buraco escuro. O buraco
    fica na malha (de longe ainda aparece); a moldura vai para o detalhe.
    """
    if shape == 'tri':
        hole = [(-0.13, 0.0), (0.13, 0.0), (0.0, 0.24)]
    else:
        hole = [(-0.11, 0.0), (0.11, 0.0), (0.11, 0.22), (-0.11, 0.22)]
    hole = [(u + s, v + y) for u, v in hole]
    rim = offset_poly(hole, -0.05)      # borda de dentro da face da frente
    outer = offset_poly(hole, -0.12)    # contorno da moldura
    depth, n = 0.06, normal(side)

    def W(uv, d):
        return P(side, half, uv[0], uv[1], d)

    b.quad(S.DARK, [W(p, 0.012) for p in hole], out=n)
    with b.details():
        k = len(hole)
        for i in range(k):
            j = (i + 1) % k
            mid = ((outer[i][0] + outer[j][0]) / 2 - s, (outer[i][1] + outer[j][1]) / 2 - y)
            side_out = Vector(P(side, 0, mid[0], mid[1], 0)) - Vector(P(side, 0, 0, 0, 0))
            b.quad(S.PLASTER, [W(outer[i], 0), W(outer[j], 0), W(outer[j], depth), W(outer[i], depth)], out=side_out)
            b.quad(S.PLASTER, [W(outer[i], depth), W(outer[j], depth), W(rim[j], depth), W(rim[i], depth)], out=n)
            b.quad(S.PLASTER, [W(rim[i], depth), W(rim[j], depth), W(hole[j], 0.012), W(hole[i], 0.012)],
                   out=tuple(a * 0.3 - c for a, c in zip(n, side_out)))


def window(b, side, half, s, y0, w, h, flap=False, bars=7):
    """
    Janela de grade (renji-mado): fundo escuro recuado, barras verticais rebocadas, moldura de
    reboco em quatro réguas que saem da parede, peitoril e verga. `flap`: tampa de tábuas aberta para
    cima, em duas escoras (tsuki-age-do).
    """
    s0, s1, y1 = s - w / 2, s + w / 2, y0 + h
    f, d = 0.09, 0.1
    b.quad(S.DARK, [P(side, half, s0, y0, 0.01), P(side, half, s1, y0, 0.01), P(side, half, s1, y1, 0.01),
                    P(side, half, s0, y1, 0.01)], out=normal(side))
    side_box(b, S.PLASTER, side, half, s0 - f, s0, y0, y1, d, along='y', faces='xXzZ')     # ombreiras
    side_box(b, S.PLASTER, side, half, s1, s1 + f, y0, y1, d, along='y', faces='xXzZ')
    side_box(b, S.PLASTER, side, half, s0 - f - 0.06, s1 + f + 0.06, y1, y1 + 0.1, d + 0.02)        # verga
    side_box(b, S.PLASTER, side, half, s0 - f - 0.1, s1 + f + 0.1, y0 - 0.1, y0, d + 0.06)         # peitoril
    with b.details():
        for k in range(bars):
            c = s0 + (k + 0.5) * w / bars
            side_box(b, S.PLASTER, side, half, c - 0.028, c + 0.028, y0, y1, 0.07, along='y', faces='xXzZ')
    if not flap:
        return
    hinge, tip = P(side, half, s, y1 + 0.16, 0.12), P(side, half, s, y1 - 0.24, 0.94)
    b.beam(S.WOOD, hinge, tip, w + 0.3, 0.045)
    for e in (-1, 1):
        sp = s + e * (w / 2 + 0.04)
        b.beam(S.DARK, P(side, half, sp, y0 - 0.05, 0.14), P(side, half, sp, y1 - 0.28, 0.86), 0.04, 0.04, ends=False)
    with b.details():   # ferragens de bronze nas pontas da tampa
        for e in (-1, 1):
            for frac in (0.08, 0.92):
                p = Vector(hinge).lerp(Vector(tip), frac)
                c = p + Vector(along_vec(side)) * (e * (w / 2 + 0.1))
                b.box(S.BRONZE, c - Vector((0.05, 0.05, 0.05)), c + Vector((0.05, 0.05, 0.05)), faces='xXyYzZ')


def door(b):
    """Porta de tábuas na face de trás, com batente escuro, soleira e ferragens de bronze."""
    s0, s1, top = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2, BASE_H + DOOR_H
    b.panel(*span('back', H1, s0, s1), BASE_H + 0.06, top, 'door', offset=0.075)
    for a, c in ((s0 - 0.14, s0), (s1, s1 + 0.14)):
        side_box(b, S.DARK, 'back', H1, a, c, BASE_H, top, 0.12, along='y', faces='xXzZ')
    side_box(b, S.DARK, 'back', H1, s0 - 0.2, s1 + 0.2, top, top + 0.16, 0.15)
    side_box(b, S.DARK, 'back', H1, s0 - 0.28, s1 + 0.28, top + 0.16, top + 0.24, 0.2)   # verga de cima
    side_box(b, S.GRANITE, 'back', H1, s0 - 0.14, s1 + 0.14, BASE_H, BASE_H + 0.06, 0.3, faces='xXYzZ')
    with b.details():
        for yb in (BASE_H + 0.5, top - 0.45):      # faixas de bronze sobre as ferragens pintadas
            side_box(b, S.BRONZE, 'back', H1, s0 + 0.03, s1 - 0.03, yb - 0.04, yb + 0.04, 0.09)
        AD.extrude(b, S.BRONZE, [(0.07 * math.cos(2 * math.pi * k / 8), 0.07 * math.sin(2 * math.pi * k / 8))
                                 for k in range(8)], P('back', H1, DOOR_X + 0.3, BASE_H + 0.95, 0.1), (1, 0, 0),
                   (0, 1, 0), 0.02)   # argola (espelho redondo)


def stairs(b):
    """Patamar em pilares diante da porta e escada aberta (banzos e degraus) descendo para +x."""
    y, zc, width = BASE_H, (STAIR_Z0 + STAIR_Z1) / 2, STAIR_Z1 - STAIR_Z0
    # patamar: tábuas sobre duas vigas, do topo da base até a linha de fora da escada
    b.box(S.WOOD, (LAND_X0, y - 0.08, STAIR_Z0), (LAND_X1, y, -TOP), along='z', faces='xXyYz')
    for x in (LAND_X0 + 0.08, LAND_X1 - 0.08):
        b.box(S.DARK, (x - 0.07, y - 0.26, STAIR_Z0), (x + 0.07, y - 0.08, -TOP - 0.05), along='z', faces='xXyz')
        for z in (STAIR_Z0 + 0.09, STAIR_Z1 + 0.05):
            b.post(x, z, 0, y - 0.26, col=False)
            AD.stone_base(b, x, z, 0.0, 0.12, 0.13, 0.1, n=6)
    for z in (STAIR_Z0 + 0.09, STAIR_Z1 + 0.05):   # travessas entre os pilares
        b.box(S.DARK, (LAND_X0 + 0.08, 1.3, z - 0.05), (LAND_X1 - 0.08, 1.44, z + 0.05), along='x', faces='yYzZ')
    b.col_box((LAND_X0, y - 0.4, STAIR_Z0), (LAND_X1, y, -COL + 0.05))
    # Debaixo do patamar: os pilares e as travessas (1,3 m, na altura do peito) de cada lado comprido
    # são uma parede fina até o patamar; o vão entre elas, aberto na ponta -x, continua livre.
    for z0, z1 in ((STAIR_Z0, STAIR_Z0 + 0.18), (STAIR_Z1 - 0.03, -COL + 0.05)):
        b.col_box((LAND_X0, 0, z0), (LAND_X1, y - 0.4, z1))

    # degraus e banzos
    slope = RISE / RUN
    for i in range(1, NSTEPS):
        x0, ty = LAND_X1 + (i - 1) * RUN, y - i * RISE
        b.box(S.WOOD, (x0 - 0.02, ty - 0.05, STAIR_Z0 + 0.03), (x0 + RUN + 0.02, ty, STAIR_Z1 - 0.03), along='z', faces='xXyY')
    length = NSTEPS * RUN
    x_end = LAND_X1 + length - 0.78
    for z in (STAIR_Z0 + 0.04, STAIR_Z1 - 0.04):
        b.beam(S.DARK, (LAND_X1, y - 0.3, z), (x_end, y - 0.3 - (x_end - LAND_X1) * slope, z), 0.08, 0.24)
    # cavalete no meio do vão e pedra de apoio no pé
    xm = LAND_X1 + length * 0.5
    ym = y - 0.3 - (xm - LAND_X1) * slope - 0.14
    for z in (STAIR_Z0 + 0.04, STAIR_Z1 - 0.04):
        b.post(xm, z, 0, ym, size=0.12, col=False)
    b.box(S.DARK, (xm - 0.05, ym - 0.3, STAIR_Z0 + 0.04), (xm + 0.05, ym - 0.18, STAIR_Z1 - 0.04), along='z', faces='xXyY')
    b.box(S.GRANITE, (LAND_X1 + length - 0.75, 0, STAIR_Z0 - 0.1), (LAND_X1 + length + 0.25, 0.07, STAIR_Z1 + 0.1), faces='xXzZY')
    b.col_ramp((LAND_X1, y, zc), '+x', width, length, 0.0)

    # corrimão do lado de fora (enfeite, sem colisão): patamar e lance
    zr, hr = STAIR_Z0 + 0.04, 0.85
    posts = [(LAND_X0 + 0.05, y), (LAND_X1, y)] + [(LAND_X1 + f * length, y - f * length * slope) for f in (0.5, 0.94)]
    for x, py in posts:
        b.box(S.DARK, (x - 0.045, py - 0.1, zr - 0.045), (x + 0.045, py + hr + 0.06, zr + 0.045), faces='xXzZY')
        with b.details():   # capa de bronze no alto de cada pilarete
            b.box(S.BRONZE, (x - 0.055, py + hr + 0.02, zr - 0.055), (x + 0.055, py + hr + 0.1, zr + 0.055), faces='xXzZY')
    for h in (hr, hr * 0.5):
        b.beam(S.DARK, (LAND_X0 + 0.05, y + h, zr), (LAND_X1, y + h, zr), 0.06, 0.06, ends=False)
        b.beam(S.DARK, (LAND_X1, y + h, zr), (posts[-1][0] + 0.12, posts[-1][1] + h - 0.12 * slope, zr), 0.06, 0.06)
    xr = LAND_X0 + 0.05   # guarda na ponta do patamar
    b.box(S.DARK, (xr - 0.045, y - 0.1, -TOP - 0.55), (xr + 0.045, y + hr + 0.06, -TOP - 0.46), faces='xXzZY')
    for h in (hr, hr * 0.5):
        b.beam(S.DARK, (xr, y + h, zr), (xr, y + h, -TOP - 0.5), 0.06, 0.06, ends=False)


def gegyo(b, c, u_axis, width=0.3, depth=0.05, slope=0.0):
    """
    Enfeite de bronze (gegyo) pendurado sob o encontro das tábuas de empena, com o botão (rokuyō).
    `slope`: queda das tábuas por metro, para o topo do enfeite acompanhar a borda de baixo delas.
    """
    w = width
    prof = [(-w, 0.0), (-w * 0.8, -0.1), (-w * 0.55, -0.1), (-w * 0.4, -0.2), (-w * 0.15, -0.22), (0.0, -0.36),
            (w * 0.15, -0.22), (w * 0.4, -0.2), (w * 0.55, -0.1), (w * 0.8, -0.1), (w, 0.0)]
    prof = [(u, v - slope * abs(u)) for u, v in prof]
    c = Vector(c)
    AD.extrude(b, S.BRONZE, prof, c, u_axis, UP, depth)
    n = Vector(u_axis).cross(UP).normalized()
    knob = [(0.055 * math.cos(2 * math.pi * k / 6), -0.12 + 0.055 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
    for sgn in (1, -1):
        AD.extrude(b, S.BRONZE, knob, c + n * sgn * (depth / 2 + 0.012), u_axis, UP, 0.025)


def chidori_hafu(b, roof, ez, rise):
    """
    Frontão triangular na água da frente do telhado de cima: duas aguinhas de telha, tábuas de
    empena rebocadas com gegyo de bronze, empena de reboco com o respiro, cumeeirinha com telha
    de demônio na ponta e rolos de telha nas beiradas e no rincão (onde encontra a água grande).
    """
    def y(t):
        return roof['eave_y'] + rise * ((1 - SAG2) * t + SAG2 * t * t)

    tf, w, height, out = 0.34, 1.0, 0.72, 0.16
    zf, yb = ez * (1 - tf), y(tf) - 0.04
    ya = yb + height
    tb = tf
    while y(tb) < ya + 0.05:   # onde a cumeeirinha encontra a água
        tb += 0.01
    zb = ez * (1 - tb)
    th = 0.12
    slope = height / w          # queda das aguinhas por metro, para os lados

    def roof_y(z):              # altura da água grande na profundidade z
        return y(1 - z / ez)

    def valley_x(z):            # onde a aguinha encontra a água grande (rincão)
        return min(w, max(0.0, (ya - roof_y(z)) / slope))

    for e in (1, -1):
        top = [(0, ya, zf + out), (e * w, yb, zf + out), (e * w, yb, zf), (0, ya, zb)]
        run = math.hypot(w, height)
        b.quad(S.TILE, top, [(zf + out, run), (zf + out, 0), (zf, 0), (zb, run)], out=(e * 0.5, 1, 0))
        low = [(0, ya - th, zf + out), (e * w, yb - th, zf + out), (e * w, yb - th, zf), (0, ya - th, zf)]
        b.quad(S.PLASTER, low, out=(-e * 0.5, -1, 0))
        b.quad(S.PLASTER, [(e * w, yb, zf + out), (e * w, yb, zf), (e * w, yb - th, zf), (e * w, yb - th, zf + out)], out=(e, 0, 0))
        # tábua de empena (hafu-ita) rebocada: mais funda que a borda, com a ponta virando para cima
        zc = zf + out + 0.03
        tip = w + 0.12
        prof = [(0.0, ya + 0.04), (e * tip, yb + 0.04 - 0.12 * slope + 0.05), (e * (tip + 0.02), yb - 0.16),
                (e * (w - 0.1), yb - 0.16 + 0.1 * slope), (0.0, ya - 0.18)]
        AD.extrude(b, S.PLASTER, [(u, v) for u, v in prof], (0, 0, zc), (1, 0, 0), (0, 1, 0), 0.07)
    b.quad(S.PLASTER, [(-w, yb - th, zf), (w, yb - th, zf), (0, ya - th, zf)], out=(0, 0, 1))
    b.box(S.DARK, (-0.14, yb + 0.12, zf), (0.14, yb + 0.34, zf + 0.03), faces='xXyYZ')   # respiro da empena
    # cumeeirinha: duas camadas e o rolo
    b.box(S.TILE, (-0.12, ya - 0.04, zb - 0.1), (0.12, ya + 0.08, zf + out + 0.02), along='z', faces='xXYZ')
    b.box(S.TILE, (-0.1, ya + 0.08, zb - 0.1), (0.1, ya + 0.15, zf + out + 0.0), along='z', faces='xXYZ')
    AD.rope(b, S.TILE, [(0, ya + 0.17, zb - 0.05), (0, ya + 0.17, zf + out)], 0.07, n=6, caps=True)

    with b.details():
        AD.onigawara(b, S.TILE, (0, ya - 0.08, zf + out + 0.08), (0, 0, 1), width=0.44, height=0.42, depth=0.1)
        gegyo(b, (0, ya - 0.17, zf + out + 0.03), (1, 0, 0), width=0.26, slope=slope)
        # telhas redondas nas aguinhas: do beiral (ou do rincão) até a cumeeirinha
        r = S.TILE_R * 0.9
        z = zf + out - 0.1
        while z > zb + 0.1:
            x_end = w if z >= zf else valley_x(z) + 0.04
            if x_end > 0.2:
                for e in (1, -1):
                    nrm = Vector((e * slope, 1, 0)).normalized()
                    alongv = Vector((-e, slope, 0)).normalized()
                    across = alongv.cross(nrm)
                    stations = []
                    for x in (x_end, 0.1):   # a aguinha é plana
                        stations.append((Vector((e * x, ya - slope * x, z)), alongv, across, nrm))
                    AD.half_roll(b, S.TILE, stations, r, raise_=0.01, end_disc=r * 1.25 if z >= zf else None)
            z -= S.TILE_PITCH * 0.8
        # rolos nas beiradas (sobre as tábuas de empena) e no rincão
        for e in (1, -1):
            AD.rope(b, S.TILE, [(e * (w + 0.1), yb + 0.02, zf + out - 0.04), (0.0, ya + 0.06, zf + out - 0.04)], 0.08,
                    n=5, caps=True)
            vz = [zf + (zb - zf) * k / 3 for k in range(4)]
            pts = [(e * valley_x(zz), roof_y(zz) + 0.03, zz) for zz in vz if valley_x(zz) > 0.03]
            if len(pts) >= 2:
                AD.rope(b, S.TILE, pts, 0.075, n=4, caps=True)
    # Colisão: um prisma baixo de planta triangular (ela contorna o frontão, não o atravessa), com a
    # frente nas tábuas de empena (antes parava na empena e ela entrava 0,2 m no beiral das aguinhas)
    zfc = zf + out + 0.06
    b.col_prism([(-w * 0.8, zfc), (w * 0.8, zfc), (0, zb + 0.2)], yb - 0.3, ya - 0.3)


def shachi_profile(core=False):
    """
    Perfil do peixe (u para a ponta da cumeeira, v para cima): linha do corpo da cabeça (deitada,
    olhando para dentro) até o rabo (levantado, curvando de volta para dentro), engrossada dos dois
    lados, com a boca aberta, uma barbatana nas costas e o rabo em leque de duas pontas.
    `core`: só o miolo do corpo e da cabeça, mais estreito (a camada grossa do meio).
    """
    line = [(-0.30, 0.13), (-0.12, 0.12), (0.02, 0.2), (0.07, 0.36), (0.03, 0.54), (-0.06, 0.68), (-0.14, 0.78)]
    width = [0.15, 0.16, 0.15, 0.125, 0.095, 0.07, 0.05]
    k = 0.72 if core else 1.0
    C = [Vector((u, v, 0)) for u, v in line]
    tang = [(C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized() for i in range(len(C))]
    nrm = [Vector((-t.y, t.x, 0)) for t in tang]     # lado de cima da cabeça (costas)
    back = [C[i] + nrm[i] * width[i] * k for i in range(len(C))]
    belly = [C[i] - nrm[i] * width[i] * k for i in range(len(C))]
    if core:
        pts = [Vector((-0.38, 0.07, 0))] + belly[:6] + list(reversed(back[:6]))
        pts += [Vector((-0.36, 0.23, 0)), Vector((-0.42, 0.16, 0))]
    else:
        end, d, n = C[-1], tang[-1], nrm[-1]
        tail = [end + d * 0.18 - n * 0.17, end + d * 0.07, end + d * 0.2 + n * 0.17]
        fin = C[3] + nrm[3] * (width[3] + 0.1) - tang[3] * 0.05
        pts = [Vector((-0.44, 0.04, 0))] + belly + tail + list(reversed(back[4:])) + [fin] + list(reversed(back[:4]))
        pts += [Vector((-0.4, 0.26, 0)), Vector((-0.47, 0.18, 0)), Vector((-0.39, 0.12, 0))]   # testa, focinho e boca
    return [(p.x * SHACHI, p.y * SHACHI) for p in pts]


def shachihoko(b, x, y, sgn):
    """
    Peixe-tigre de bronze (shachihoko) na ponta da cumeeira, no mesmo desenho do castle-keep: duas
    camadas do perfil (a inteira, fina, com a barbatana e o rabo; e o miolo, grosso), olhos e as
    nadadeiras do peito abertas para os lados. Cabeça para dentro, rabo levantado. `sgn`: +1 na ponta +x.
    """
    o = Vector((x, y, 0))
    u = Vector((sgn, 0, 0))
    AD.extrude(b, S.BRONZE, shachi_profile(), o, u, UP, 0.1)
    AD.extrude(b, S.BRONZE, shachi_profile(core=True), o, u, UP, 0.24)
    with b.details():
        fin = [(0.0, 0.0), (0.17, -0.07), (0.13, 0.08)]
        eye = [(0.035 * math.cos(math.pi * k / 3), 0.035 * math.sin(math.pi * k / 3)) for k in range(6)]
        for sz in (1, -1):    # nadadeiras do peito, abertas para os lados, e os olhos
            c = o + (u * -0.1 + UP * 0.1) * SHACHI + Vector((0, 0, sz * 0.12))
            AD.extrude(b, S.BRONZE, fin, c, Vector((-sgn * 0.4, 0, sz)), UP, 0.02)
            c = o + (u * -0.3 + UP * 0.19) * SHACHI + Vector((0, 0, sz * 0.125))
            AD.extrude(b, S.DARK, eye, c, (1, 0, 0), UP, 0.02)


def gable_lattice(b, roof2, ez2, rise2):
    """Treliça vertical escura (kitsure-goshi) nas duas empenas do irimoya, com a régua de baixo."""
    def y(t):
        return roof2['eave_y'] + rise2 * ((1 - SAG2) * t + SAG2 * t * t)

    xg = (H2 + OV2) - ez2 * HIP2 - GABLE_INSET2
    y0 = y(HIP2) - 0.03
    hz0 = ez2 * (1 - HIP2)
    with b.details():
        for sgn in (1, -1):
            x0, x1 = sorted((sgn * xg, sgn * (xg + 0.04)))
            face = 'X' if sgn > 0 else 'x'
            b.box(S.DARK, (min(x0, x1), y0, -hz0 + 0.1), (max(x0, x1) + 0.0, y0 + 0.12, hz0 - 0.1), along='z',
                  faces=face + 'yYzZ')
            for k in range(8):
                z = -hz0 + 0.25 + k * (2 * hz0 - 0.5) / 7
                y_top = y(1 - abs(z) / ez2) - 0.08
                if y_top - y0 < 0.2:
                    continue
                b.box(S.DARK, (x0, y0 + 0.12, z - 0.025), (x1, y_top, z + 0.025), faces=face + 'zZY')
            # logo abaixo do forro do beiral, com o topo seguindo a queda dele perto da cumeeira
            gegyo(b, (sgn * (xg + 0.06), y(1) - S.ROOF_TILED['thickness'] - 0.03, 0.0), (0, 0, 1), width=0.3,
                  slope=math.tan(PITCH2) * (1 + SAG2))


def build():
    b = Building('castle-turret')
    stone_base(b)

    # ---------- 1º andar: tábuas deitadas em baixo, reboco em cima ----------
    for side in AXES:
        clapboards(b, side, BASE_H, BOARDS)
        n = normal(side)
        b.quad(S.PLASTER, [P(side, H1, -H1, BOARDS), P(side, H1, H1, BOARDS), P(side, H1, H1, PLATE1), P(side, H1, -H1, PLATE1)], out=n)
    b.col_box((-H1, BASE_H, -H1), (H1, PLATE1, H1))
    slit_y = BOARDS + 0.5
    for side, places in (('front', (-K, K)), ('right', (-K, 0, K)), ('left', (-K, 0, K)), ('back', (0, K))):
        for i, s in enumerate(places):
            loophole(b, side, H1, s, slit_y, 'tri' if (i + (side in ('right', 'left'))) % 2 else 'sq')
    window(b, 'front', H1, 0.0, BOARDS + 0.3, 1.3, 0.72, flap=True, bars=8)
    door(b)
    stairs(b)

    # ---------- telhado em saia ----------
    rect1, rect2 = (-H1, -H1, H1, H1), (-H2, -H2, H2, H2)
    ez1 = H1 + OV1
    roof1 = b.roof(rect1, PLATE1, S.ROOF_TILED, hip=1.0, cut=1 - H2 / ez1, overhang=OV1, pitch=PITCH1, sag=0.0,
                   lift=0.4, corner_span=ez1 * 0.42, **EAVES)
    y2 = roof1['ridge_y']

    # ---------- 2º andar ----------
    ez2 = H2 + OV2
    rise2 = math.tan(PITCH2) * ez2
    # topo da parede de cima calculado para a aba do beiral ficar STEP acima da aba de baixo
    tl = LIP2 / ez2 / 2
    tw = OV2 / ez2

    def prof(t):
        return rise2 * ((1 - SAG2) * t + SAG2 * t * t)

    plate2 = roof1['lip_y'] + STEP - S.ROOF_TILED['thickness'] + prof(tw) - prof(tl)
    for side in AXES:
        n = normal(side)
        b.quad(S.PLASTER, [P(side, H2, -H2, y2 - 0.1), P(side, H2, H2, y2 - 0.1), P(side, H2, H2, plate2), P(side, H2, -H2, plate2)],
               out=n)
        side_box(b, S.DARK, side, H2, -H2 - 0.1, H2 + 0.1, y2 - 0.08, y2 + 0.16, 0.1, faces='xXYzZ')   # rodapé sobre a saia
        window(b, side, H2, 0.0, y2 + 0.75, 1.2, 0.7, bars=6)
        for i, s in enumerate((-1.3, 1.3)):
            loophole(b, side, H2, s, y2 + 0.85, 'tri' if i else 'sq')
    b.col_box((-H2, y2, -H2), (H2, plate2, H2))

    # ---------- telhado de cima: irimoya com a cumeeira em x ----------
    roof2 = b.roof(rect2, plate2, S.ROOF_TILED, hip=HIP2, axis='x', overhang=OV2, pitch=PITCH2, sag=SAG2, lift=0.4,
                   lip=LIP2, corner_span=ez2 * 0.42, ridge=RIDGE2, gable_inset=GABLE_INSET2,
                   gegyo=False, **EAVES)
    # peixes de bronze nas pontas, em cima do rolo da cumeeira
    rw, rh = RIDGE2
    y_ridge = roof2['ridge_y'] - rh - 0.06            # pé das camadas da cumeeira
    cap_top = y_ridge + rh * 0.72 + rw * 0.3
    L = (H2 + OV2) - ez2 * HIP2 + 0.12                # meia largura da cumeeira com a ponta
    for sgn in (1, -1):
        shachihoko(b, sgn * (L - 0.12), cap_top - 0.02, sgn)
    gable_lattice(b, roof2, ez2, rise2)
    chidori_hafu(b, roof2, ez2, rise2)
    return b


CLOSE = [
    ('roof', dict(az=25, el=14, center=(0.4, 9.9, 1.4), size=4.8)),
    ('wall', dict(az=30, el=4, center=(1.2, 4.6, 2.9), size=3.6)),
    ('base', dict(az=45, el=10, center=(3.3, 1.7, 3.3), size=3.8)),
    ('shachi', dict(az=10, el=6, center=(1.0, 11.0, 0.0), size=1.8)),
    ('door', dict(az=200, el=6, center=(-1.6, 4.1, -3.0), size=3.2)),
]
finish(build(), budget=8000, closeups=CLOSE)
