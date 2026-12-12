"""
Canto dos pescadores na praia da vila. Quatro peças no mesmo .glb, cada uma com a origem no centro
da própria base:

  fishing-hut  cabana tosca de 2 x 2 vãos, de tábuas verticais desencontradas, com porta de tábuas,
               janela de tampa levantada (apoiada numa vara) e telhado de tábuas de duas águas preso
               por ripas e pedras. Na lateral direita, um telheirinho sobre a bancada de limpar peixe
               (com lulas secando); na esquerda, remos, uma vara de bambu e cestos; na frente, um barril.
  pier         passarela de tábuas de 1,8 x 10 m ao longo de z: a ponta de TERRA em -z (rampa curta),
               a ponta do MAR em +z (dois postes de amarração com corda). As estacas descem 3 m
               abaixo de y = 0 (o fundo do mar desce): por isso a peça é `sunk`.
  boat         barco de pesca de fundo chato (5,1 m de casco), proa levantada para +z, popa reta, três
               travessas, um remo comprido (ro) e uma vara deitados, rede amontoada na proa; pousado
               em dois dormentes na areia.
  net-rack     varal de secar redes: dois pares de varas de bambu cruzadas, travessa a ~2,1 m e uma
               rede dobrada por cima dela.

Kit 2 (detalhado):
  cabana   pilares redondos sobre pedras chatas, mata-juntas escuras sobre as tábuas e rodapé,
           telhado de tábua com ripas (detail=True) e caibros, ripas chanfradas segurando as pedras,
           cumeeira de palha amarrada com varas cruzadas (umanori), enfeite pendurado nas empenas,
           batentes na porta com cortina (noren) de pano, moldura na janela, rede pendurada na parede
           de trás com boias, rolos de corda, peixes secando, remos de cabo roliço e pá recortada,
           barril de conserva torneado com pedra na tampa, cestos e covo de bambu, lanterna de papel
           sobre a bancada, esteios redondos amarrados com corda.
  píer     tábuas soltas com as pontas irregulares e frestas, estacas e longarinas roliças com
           amarras de corda, postes de amarração torneados com corda enrolada caindo na água e uma
           lanterna pendurada num braço de bambu por fora do tabuleiro.
  barco    casco curvo liso em fiadas (três tábuas por lado), borda arredondada, friso, cavernas
           por dentro, dormentes roliços, remo de cabo roliço e pá recortada, vara de bambu com nós,
           boias torneadas e uma lanterna de proa pendurada à frente do bico.
  varal    varas de bambu roliças com nós, amarras de corda no cruzamento, rede em malha de faixas
           cruzadas (losangos) caindo em dobras dos dois lados da travessa, embolada em cima, com a
           corda das boias numa barra e os pesos de pedra na outra.
A colisão das quatro peças é a mesma de antes (sólido por sólido).

Jogo: na cabana a Nagi não entra; pendura no beiral da frente ou no de trás e sobe no telhado, ou
sobe primeiro no telheirinho. No píer sobe andando pela rampa e corre até a ponta do mar. No barco
sobe pulando a borda (0,7 m) e anda dentro, passando por cima das travessas. O varal só bloqueia.

Rodar:  blender -b -P tools/blender/build-fishing-hut.py   (ou: npm run assets:build -- fishing-hut)
Gera:   assets-src/fishing-hut.blend, frontend/public/assets/models/fishing-hut.glb,
        docs/previews/fishing-hut.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, _beam, _bounds, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = {'fishing-hut': 8000, 'pier': 3000, 'boat': 3000, 'net-rack': 3000}
LATTICE = S.PANEL['lattice']


# =================== auxiliares (não existem no kit) ===================
def cbox(b, mat, center, size, faces='xXyYzZ', along='y', col=False):
    """Caixa dada pelo centro da base (x, y0, z) e pelo tamanho (sx, sy, sz)."""
    (x, y, z), (sx, sy, sz) = center, size
    b.box(mat, (x - sx / 2, y, z - sz / 2), (x + sx / 2, y + sy, z + sz / 2), along=along, faces=faces, col=col)


def col_beam(b, a, c, w, h):
    """Só a colisão de `b.beam(..., col=True)`: a mesma caixa orientada, sem malha visível."""
    start = len(b.col.faces)
    _beam(b.col, a, c, w, h)
    b._solid(start)


def remap(b, mat, first, fn):
    """Aplica `fn(u, v)` nos UVs das faces de `mat` criadas desde `first` (no nó em uso)."""
    mb = b.mb(mat)
    for i in range(first, len(mb.faces)):
        mb.uvs[i] = [fn(u, v) for u, v in mb.uvs[i]]


def count(b, mat):
    return len(b.mb(mat).faces)


def pole(b, mat, a, c, r, r1=None, n=6, caps=True):
    """Vara roliça (tubo) de `a` a `c`, de raio r afinando para r1."""
    AD.rope(b, mat, [Vector(a), Vector(c)], [r, r if r1 is None else r1], n=n, caps=caps)


def bamboo_pole(b, a, c, r=0.035, stalk=0, nodes=0.42, n=6):
    """
    Vara de bambu roliça com nós: cada volta do tubo mostra um colmo inteiro da textura (16 colmos
    por repetição), e um anel um pouco mais grosso a cada `nodes` metros (no nó de detalhe).
    """
    a, c = Vector(a), Vector(c)
    d = c - a
    L = d.length
    d.normalize()
    circ = 2 * math.pi * r / T

    def stalk_uv(u, v):
        return ((stalk + 0.1 + 0.8 * min(1.0, u / circ)) / 16, v + 0.13 * stalk)

    first = count(b, S.BAMBOO)
    AD.rope(b, S.BAMBOO, [a, c], r, n=n, caps=False)
    remap(b, S.BAMBOO, first, stalk_uv)
    with b.details():
        k = 1
        while k * nodes < L - 0.15:
            p = a + d * (k * nodes + 0.05 * math.sin(stalk + k))
            first = count(b, S.BAMBOO)
            AD.rope(b, S.BAMBOO, [p - d * 0.012, p + d * 0.012], r * 1.14, n=n)
            remap(b, S.BAMBOO, first, lambda u, v: ((stalk + 0.1 + 0.8 * min(1.0, u / (circ * 1.14))) / 16, 0.02))
            k += 1


def lashing(b, p, d, r, w=0.07, mat=S.THATCH, n=6):
    """Amarra de corda: algumas voltas em volta de uma vara (de raio r) no ponto p, ao longo de d."""
    p, d = Vector(p), Vector(d).normalized()
    pts = [p - d * w / 2, p - d * w * 0.35, p + d * w * 0.35, p + d * w / 2]
    first = count(b, mat)
    AD.rope(b, mat, pts, [r + 0.004, r + 0.014, r + 0.014, r + 0.004], n=n)
    remap(b, mat, first, lambda u, v: (u, v * 9))   # as faixas da palha viram as voltas da corda


def band_v(b, x, z, y0, y1, r, mat=S.THATCH, n=8):
    """Amarra de corda em volta de um poste em pé (de raio r), de y0 a y1."""
    first = count(b, mat)
    AD.lathe(b, mat, x, z, [(r, y0), (r + 0.014, y0 + 0.012), (r + 0.014, y1 - 0.012), (r, y1)], n=n)
    remap(b, mat, first, lambda u, v: (u, v * 9))


def coil(b, x, z, y0, y1, r, turns=2.5, rope_r=0.022, per_turn=8, phase=0.0):
    """Corda enrolada em hélice em volta de um poste em pé, de y0 a y1. Devolve o ponto do fim."""
    n = int(turns * per_turn)
    pts = []
    for i in range(n + 1):
        a = phase + 2 * math.pi * i / per_turn
        pts.append(Vector((x + r * math.cos(a), y0 + (y1 - y0) * i / n, z + r * math.sin(a))))
    AD.rope(b, S.THATCH, pts, rope_r, n=4, twist=2.0)
    return pts[-1]


def spindle(b, mat, a, c, r, n=6):
    """Peça torneada deitada (boia, peso): fuso de `a` a `c`, gordo no meio."""
    a, c = Vector(a), Vector(c)
    pts = [a.lerp(c, t) for t in (0.0, 0.2, 0.5, 0.8, 1.0)]
    AD.rope(b, mat, pts, [r * 0.25, r * 0.85, r, r * 0.85, r * 0.25], n=n, caps=True)


def flip(b, mat, first):
    """Vira as faces de `mat` criadas desde `first` (parede de dentro de uma vasilha)."""
    mb = b.mb(mat)
    for i in range(first, len(mb.faces)):
        mb.faces[i] = tuple(reversed(mb.faces[i]))
        mb.uvs[i] = list(reversed(mb.uvs[i]))


def drum_lathe(b, mat, x, z, prof, n=8, cap=None, cap_y=None):
    """
    Vasilha torneada (cesto, tina, balde): parede por fora, parede por dentro da boca até `cap_y`
    e o fundo/conteúdo `cap` lá.
    """
    AD.lathe(b, mat, x, z, prof, n=n)
    if cap:
        r_top, y_top = prof[-1]
        r = min(pr for pr, _ in prof[-2:]) * 0.96
        first = count(b, mat)
        AD.lathe(b, mat, x, z, [(r, cap_y), (r_top * 0.97, y_top)], n=n)
        flip(b, mat, first)
        AD.lathe(b, cap, x, z, [(r, cap_y - 0.01), (r, cap_y)], n=n, caps='Y')


def net_mesh(b, surf, length, x0, x1, nrm, cell=0.3, step=0.2, width=0.03, mat=S.DARK, two_sided=True):
    """
    Rede de malha em losango: faixas finas cruzadas sobre a superfície `surf(x, s)` (s = distância
    descendo do topo, de 0 a `length(x)`), entre x0 e x1. `cell`: passo das faixas ao longo de x;
    `step`: tamanho de cada trecho. `nrm(x)`: lado de fora. Com `two_sided`, desenha as duas faces
    (a rede se vê pelos dois lados e o material do jogo não é de dupla face).
    """
    nx = max(2, math.ceil((x1 - x0) / step))
    xs = [x0 + (x1 - x0) * k / nx for k in range(nx + 1)]
    Ls = [length(x) for x in xs]
    Lmax = max(Ls)
    uv = [(0, 0), (width / T, 0), (width / T, step / T), (0, step / T)]
    for fam in (1, -1):
        c = (x0 - Lmax) if fam > 0 else x0
        c_end = x1 if fam > 0 else x1 + Lmax
        while c <= c_end + 1e-6:
            for k in range(nx):
                xa, xb, La, Lb = xs[k], xs[k + 1], Ls[k], Ls[k + 1]
                sa, sb = fam * (xa - c), fam * (xb - c)
                # trecho dentro de 0 <= s <= L (as duas restrições são lineares em t)
                t0, t1 = 0.0, 1.0
                for g0, g1 in ((sa, sb), (La - width - sa, Lb - width - sb)):
                    if g0 < 0 and g1 < 0:
                        t0, t1 = 1.0, 0.0
                        break
                    if g0 < 0:
                        t0 = max(t0, g0 / (g0 - g1))
                    elif g1 < 0:
                        t1 = min(t1, g0 / (g0 - g1))
                if t1 - t0 < 0.15:
                    continue
                pa_x, pb_x = xa + (xb - xa) * t0, xa + (xb - xa) * t1
                pa_s, pb_s = sa + (sb - sa) * t0, sa + (sb - sa) * t1
                pts = [surf(pa_x, pa_s), surf(pb_x, pb_s), surf(pb_x, pb_s + width), surf(pa_x, pa_s + width)]
                n = nrm((pa_x + pb_x) / 2)
                b.quad(mat, pts, uv, n)
                if two_sided:
                    b.quad(mat, pts, uv, tuple(-v for v in n))
            c += cell


def net_quad(b, pts, out, u=(0.0, 1.0), v=(0.0, 1.0)):
    """Pano de rede: um pedaço do miolo da treliça do atlas (sem a moldura). pts: baixo-esq, baixo-dir, cima-dir, cima-esq."""
    m = 0.07
    (u0, u1), (v0, v1) = [(m + (1 - 2 * m) * a, m + (1 - 2 * m) * c) for a, c in (u, v)]
    b.quad(S.PANELS, pts, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)][:len(pts)], out, rect=LATTICE)


def fish(b, p, along, across, length=0.2, mat=S.KAWARA, depth=0.025):
    """Peixe recortado (seco ou fresco): corpo em fuso e rabo em V, de `p` (cabeça) ao longo de `along`."""
    L, w = length, length * 0.17
    prof = [(0, 0), (L * 0.15, w * 0.8), (L * 0.45, w), (L * 0.75, w * 0.55), (L * 0.82, w * 0.25),
            (L, w * 0.85), (L * 0.95, 0), (L, -w * 0.85), (L * 0.82, -w * 0.25), (L * 0.75, -w * 0.55),
            (L * 0.45, -w), (L * 0.15, -w * 0.8)]
    AD.extrude(b, mat, prof, p, along, across, depth)


def rock(b, rng, x, z, roof_y, slope_x=False):
    """Pedra sobre o telhado: tronco de pirâmide torto, com a base acompanhando a água."""
    rx, rz, h = rng.uniform(0.15, 0.22), rng.uniform(0.12, 0.17), rng.uniform(0.1, 0.15)
    yaw = rng.uniform(0, math.pi)
    c, s = math.cos(yaw), math.sin(yaw)
    ox, oz = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)

    def corner(sx, sz, k, dx=0.0, dz=0.0):
        px, pz = sx * rx * k + dx, sz * rz * k + dz
        return x + px * c - pz * s, z + px * s + pz * c

    def y_at(px, pz):
        return roof_y(px if slope_x else pz)

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, y_at(px, pz) - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    top = [(px, y_at(x, z) + h * rng.uniform(0.8, 1.0), pz)
           for px, pz in (corner(sx, sz, rng.uniform(0.5, 0.7), ox, oz) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(S.STONE, [base[i], base[j], top[j], top[i]], out=mid)
    b.quad(S.STONE, top, [(p[0] / T, p[2] / T) for p in top], (0, 1, 0))


def paper_lantern(b, x, top_y, z, r=0.1, h=0.26, cord=0.15, n=8):
    AD.paper_lantern(b, x, top_y, z, r=r, h=h, cord=cord, n=n)


# =================== cabana ===================
X1 = Z1 = K                         # meia largura e meia profundidade (2 x 2 vãos)
PLATE = 2.45                        # topo das paredes: a aba de colisão do beiral fica a ~2,5 m
TOP_BEAM = S.BEAM * 1.3
ROOF = dict(S.ROOF_BOARD, overhang=0.6, verge=0.45)
# Telheirinho da bancada, na lateral direita (+x)
SHED_WALL = X1 + 0.07               # encosta na face da viga do topo
SHED_RUN = 1.3
SHED_Z = (-1.35, 1.35)
SHED_TOP, SHED_LOW, SHED_TH = 2.34, 2.02, 0.07
SHED_POST_X = X1 + 1.2
BENCH = (X1 + 0.1, -0.95, X1 + 0.72, 0.75)   # x0, z0, x1, z1
BENCH_H = 0.78
BARREL = (0.02, Z1 + 0.44)
BASKETS = (-X1 - 0.42, 1.05)
DOOR = (-1.385, -0.435)
WINDOW = (0.46, 1.36, 1.08, 1.74)

OUT = {'front': (0, 0, 1), 'back': (0, 0, -1), 'right': (1, 0, 0), 'left': (-1, 0, 0)}


def wall_point(side, u, y, d=0.0):
    """Ponto sobre uma parede da cabana: `u` ao longo dela (x na frente/fundo, z nas laterais), `d` para fora."""
    return {'front': (u, y, Z1 + d), 'back': (u, y, -Z1 - d), 'right': (X1 + d, y, u), 'left': (-X1 - d, y, u)}[side]


def plank(b, side, cell, y0, y1, lean=0.0, proud=0.035, tex=0):
    """
    Tábua pregada por cima da parede, ocupando a faixa `cell` de 25 cm (a mesma grade da textura),
    de y0 a y1, um pouco torta (`lean`). Mostra uma tábua inteira da textura (`tex` = qual das 8).
    """
    ua, ub = cell * 0.25 + 0.012, (cell + 1) * 0.25 - 0.012

    def P(u, y, d):
        return wall_point(side, u + lean * (y - y0), y, d)

    us = ((tex + 0.1) / 8, (tex + 0.9) / 8)
    b.quad(S.WOOD, [P(ua, y0, proud), P(ub, y0, proud), P(ub, y1, proud), P(ua, y1, proud)],
           [(us[0], y0 / T), (us[1], y0 / T), (us[1], y1 / T), (us[0], y1 / T)], OUT[side])
    along = (1, 0, 0) if side in ('front', 'back') else (0, 0, 1)
    for u, sign in ((ua, -1), (ub, 1)):
        b.quad(S.DARK, [P(u, y0, 0), P(u, y0, proud), P(u, y1, proud), P(u, y1, 0)], out=tuple(sign * c for c in along))


def strip(b, side, u0, u1, y0, y1, proud, mat=S.DARK, top=True, ends=True):
    """Ripa aplicada na parede (mata-junta, rodapé, batente): frente, lados e o topo."""
    def P(u, y, d):
        return wall_point(side, u, y, d)

    w, h = abs(u1 - u0), y1 - y0
    vert = h > w
    uv = [(0, y0 / T), (w / T, y0 / T), (w / T, y1 / T), (0, y1 / T)] if vert else \
        [(u0 / T, 0), (u1 / T, 0), (u1 / T, h / T), (u0 / T, h / T)]
    b.quad(mat, [P(u0, y0, proud), P(u1, y0, proud), P(u1, y1, proud), P(u0, y1, proud)], uv, OUT[side])
    along = (1, 0, 0) if side in ('front', 'back') else (0, 0, 1)
    if ends:
        for u, sign in ((u0, -1), (u1, 1)):
            b.quad(mat, [P(u, y0, 0), P(u, y0, proud), P(u, y1, proud), P(u, y1, 0)], out=tuple(sign * c for c in along))
    if top:
        b.quad(mat, [P(u0, y1, 0), P(u1, y1, 0), P(u1, y1, proud), P(u0, y1, proud)], out=(0, 1, 0))


def shed_roof(b):
    """
    Telheirinho de uma água (não existe no kit): tábuas descendo da parede direita, numa travessa
    sobre dois esteios. Colisão como a de `roof`: laje plana no beiral (onde a Nagi se pendura) e
    uma rampa daí até a parede. Entra em `b.roofs` para sair no relatório.
    """
    s0, s1 = SHED_Z
    w, run, th = SHED_WALL, SHED_RUN, SHED_TH
    tan = (SHED_TOP - SHED_LOW) / run
    arc = math.hypot(run, SHED_TOP - SHED_LOW)
    uvs = [(s0 / T, arc / T), (s1 / T, arc / T), (s1 / T, 0), (s0 / T, 0)]
    b.quad(S.WOOD, [(w, SHED_TOP, s0), (w, SHED_TOP, s1), (w + run, SHED_LOW, s1), (w + run, SHED_LOW, s0)], uvs, (0, 1, 0))
    b.quad(S.DARK, [(w, SHED_TOP - th, s0), (w, SHED_TOP - th, s1), (w + run, SHED_LOW - th, s1), (w + run, SHED_LOW - th, s0)],
           uvs, (0, -1, 0))
    b.quad(S.WOOD, [(w + run, SHED_LOW, s0), (w + run, SHED_LOW, s1), (w + run, SHED_LOW - th, s1), (w + run, SHED_LOW - th, s0)],
           [(s0 / T, th / T), (s1 / T, th / T), (s1 / T, 0), (s0 / T, 0)], (1, 0, 0))
    for s, sign in ((s0, -1), (s1, 1)):
        b.quad(S.DARK, [(w, SHED_TOP, s), (w + run, SHED_LOW, s), (w + run, SHED_LOW - th, s), (w, SHED_TOP - th, s)],
               [(0, 0), (0, arc / T), (th / T, arc / T), (th / T, 0)], (0, 0, sign))

    def top_y(x):
        return SHED_TOP - tan * (x - w)

    # Ripas descendo a água (as juntas das tábuas) e caibros por baixo
    with b.details():
        for z in (-1.0, -0.34, 0.34, 1.0):
            AD.half_roll(b, S.DARK, [(Vector((x, top_y(x), z)), Vector((1, -tan, 0)).normalized(), Vector((0, 0, 1)),
                                      Vector((tan, 1, 0)).normalized()) for x in (w + 0.02, w + run - 0.02)], 0.03, raise_=0.0)
        for z in (-1.15, -0.4, 0.4, 1.15):
            b.beam(S.DARK, (w, SHED_TOP - th - 0.035, z), (w + run - 0.05, SHED_LOW - th - 0.035, z), 0.06, 0.07, bottom=True)

    # Travessa sobre dois esteios redondos, amarrados com corda
    under = top_y(SHED_POST_X) - th
    b.box(S.DARK, (SHED_POST_X - 0.05, under - 0.1, s0 + 0.05), (SHED_POST_X + 0.05, under, s1 - 0.05), along='z', faces='xXyzZ')
    for z in (s0 + 0.15, s1 - 0.15):
        b.post(SHED_POST_X, z, 0, under - 0.1, size=0.1, shape='round')
        with b.details():
            band_v(b, SHED_POST_X, z, under - 0.26, under - 0.12, 0.054)
            AD.stone_base(b, SHED_POST_X, z, 0.0, 0.08, 0.1, 0.08, n=7)
    # Uma ripa e duas pedras segurando as tábuas
    xr = w + run - 0.35
    b.beam(S.DARK, (xr, top_y(xr) + 0.05, s0 + 0.08), (xr, top_y(xr) + 0.05, s1 - 0.08), 0.09, 0.06, bottom=False)
    rng = random.Random(4)
    for z in (-0.75, 0.6):
        rock(b, rng, xr - 0.22, z, lambda x: top_y(x) + 0.03, slope_x=True)
    # Lulas secando, penduradas na travessa (duas faces cada)
    with b.details():
        for i, z in enumerate((-0.9, -0.55, -0.2, 0.3, 0.62)):
            x = SHED_POST_X + 0.052
            y = under - 0.1 - 0.02 * (i % 2)
            pts = [(x, y - 0.34, z), (x, y - 0.1, z + 0.075), (x, y, z), (x, y - 0.1, z - 0.075)]
            b.quad(S.PLASTER, pts, out=(1, 0, 0))
            b.quad(S.PLASTER, [(px - 0.004, py, pz) for px, py, pz in pts], out=(-1, 0, 0))
            for k in (-1, 0, 1):   # tentáculos
                b.quad(S.PLASTER, [(x, y - 0.34, z + 0.02 * k), (x, y - 0.34, z + 0.02 * k + 0.012),
                                   (x, y - 0.5 + 0.03 * abs(k), z + 0.03 * k + 0.006)], out=(1, 0, 0))
        # Lanterna de papel pendurada sobre a bancada
        paper_lantern(b, BENCH[0] + 0.16, top_y(BENCH[0] + 0.16) - th, 0.05, r=0.1, h=0.24, cord=0.36)

    lip = min(0.9, run * 0.6)
    lip_y = SHED_LOW + tan * lip / 2
    b.col_box((w, lip_y - FASCIA, s0), (w + run, lip_y, s1))
    b.col_ramp((w, SHED_TOP, (s0 + s1) / 2), '+x', s1 - s0, run - lip, bottom_y=lip_y)
    info = dict(eave_y=SHED_LOW, lip_y=lip_y, ridge_y=SHED_TOP, plate_y=under)
    b.roofs.append(info)
    return info


def fish_bench(b):
    """Bancada de limpar peixe sob o telheirinho: tábua de corte, dois peixes, faca e uma tina de água."""
    x0, z0, x1, z1 = BENCH
    b.box(S.WOOD, (x0, BENCH_H - 0.06, z0), (x1, BENCH_H, z1), along='z', faces='XyYzZ')
    for z in (z0 + 0.22, z1 - 0.22):
        b.box(S.DARK, (x0 + 0.04, 0, z - 0.05), (x1 - 0.05, BENCH_H - 0.06, z + 0.05), faces='XzZ')
    # Tábua de corte com dois peixes, a faca e um balde pequeno
    bx0, bz0, bx1, bz1 = x0 + 0.12, -0.5, x1 - 0.08, 0.2
    yb = BENCH_H + 0.035
    b.box(S.DARK, (bx0, BENCH_H, bz0), (bx1, yb, bz1), along='z', faces='xXzZY')
    with b.details():
        for fx, fz in ((bx0 + 0.12, -0.44), (bx0 + 0.29, -0.22)):
            fish(b, (fx, yb + 0.013, fz), (0.15, 0, 1), (1, 0, 0), length=0.34, depth=0.026)
        y = BENCH_H + 0.01
        b.quad(S.BRONZE, [(x0 + 0.2, y, 0.38), (x0 + 0.26, y, 0.38), (x0 + 0.25, y, 0.6), (x0 + 0.2, y, 0.62)], out=(0, 1, 0))
        b.box(S.DARK, (x0 + 0.195, BENCH_H, 0.25), (x0 + 0.24, BENCH_H + 0.03, 0.38), faces='xXzZY')
    b.col_box((x0, 0, z0), (x1, BENCH_H, z1))
    # Tina de água no chão, na ponta da bancada (aduelas, aro de bambu e a água)
    tx, tz = x0 + 0.34, z1 + 0.32
    drum_lathe(b, S.WOOD, tx, tz, [(0.22, 0), (0.24, 0.17), (0.25, 0.34)], n=10, cap=S.KAWARA, cap_y=0.27)
    with b.details():
        band_v(b, tx, tz, 0.05, 0.11, 0.225, mat=S.BAMBOO, n=10)
        band_v(b, tx, tz, 0.24, 0.3, 0.245, mat=S.BAMBOO, n=10)


def oar(b, z, foot, top_y, tilt):
    """Remo encostado por fora na parede esquerda, com a pá para cima: cabo roliço e pá recortada."""
    xw = -X1 - 0.1
    a, c = Vector((xw - foot, 0.0, z)), Vector((xw, top_y, z + tilt))
    mid = a.lerp(c, 0.62)
    d = (c - a).normalized()
    pole(b, S.DARK, a, mid + d * 0.08, 0.024)
    L = (c - mid).length
    prof = [(0, -0.03), (0.18, -0.06), (L - 0.12, -0.068), (L, -0.045), (L + 0.02, 0), (L, 0.045), (L - 0.12, 0.068),
            (0.18, 0.06), (0, 0.03)]
    AD.extrude(b, S.WOOD, prof, mid, d, (0, 0, 1), 0.026, grain='u')
    with b.details():
        lashing(b, mid + d * 0.04, d, 0.026, w=0.06)


def hut_net(b):
    """Rede pendurada em dois pinos na parede de trás, caindo em dobras, com boias na barra."""
    xa, xb = -1.45, 0.75
    zw = -Z1 - 0.07

    def top(x):
        return 2.1 - 0.16 * math.sin(math.pi * (x - xa) / (xb - xa))

    def length(x):
        return 1.0 + 0.18 * math.sin(2.4 * x + 0.6) + 0.12 * math.sin(math.pi * (x - xa) / (xb - xa))

    def fold(x):
        return 0.025 * math.sin(2 * math.pi * x / 0.55 + 0.3) + 0.012 * math.sin(2 * math.pi * x / 0.23)

    def surf(x, s):
        k = s / max(length(x), 1e-3)
        return Vector((x, top(x) - s, zw - fold(x) * (0.3 + 0.7 * k) - 0.02 * k))

    with b.details():
        net_mesh(b, surf, length, xa, xb, lambda x: (0, 0, -1), cell=0.24, step=0.16, width=0.022, two_sided=False)
        # corda de cima, entre os pinos, e a barra com as boias
        AD.rope(b, S.THATCH, [surf(xa + (xb - xa) * k / 8, 0.0) + Vector((0, 0.01, -0.005)) for k in range(9)], 0.014, n=4)
        AD.rope(b, S.THATCH, [surf(xa + (xb - xa) * k / 10, length(xa + (xb - xa) * k / 10) - 0.01) for k in range(11)],
                0.012, n=4)
        for x in (xa, xb):   # pinos
            pole(b, S.DARK, (x, top(x) + 0.02, -Z1), (x, top(x) + 0.05, -Z1 - 0.12), 0.02, n=5)
        for k, x in enumerate((-1.1, -0.45, 0.25)):
            p = surf(x, length(x) - 0.02)
            spindle(b, S.WOOD, p + Vector((-0.07, 0, -0.02)), p + Vector((0.07, 0, -0.02)), 0.045)


def build_hut():
    b = Building('fishing-hut')
    rect = (-X1, -Z1, X1, Z1)
    bays = b.frame(rect, 0, PLATE, 2, 2, sill=False, post_shape='round')
    for side in ('front', 'back', 'left', 'right'):
        for a, c in bays[side]:
            b.wall(a, c, 0, PLATE, S.WOOD)
    # Pilares sobre pedras chatas
    for x in (-X1, 0.0, X1):
        for z in (-Z1, 0.0, Z1):
            if x or z:
                AD.stone_base(b, x, z, 0.0, 0.1, 0.13, 0.11, n=8)

    # Tábuas desencontradas pregadas por cima: (faixa de 25 cm, y0, y1, torta)
    top = PLATE - TOP_BEAM
    boards = {
        'back': [(-6, 0, 1.75, 0.0), (-4, 0.55, top, 0.01), (-2, 0, 2.05, -0.012), (1, 0, top, 0.0), (3, 0.3, 1.5, 0.015),
                 (5, 0.9, top, 0.0), (6, 0, 1.3, -0.01)],
        'left': [(-6, 0, 2.0, 0.01), (-3, 0.7, top, 0.0), (-2, 0, 1.45, -0.012), (2, 0, top, 0.0), (5, 0.45, top, 0.012)],
        'right': [(-7, 0, top, 0.0), (6, 0, 1.9, -0.01)],
        'front': [(-7, 0, top, 0.008), (1, 0, 1.0, 0.0), (6, 0, 2.0, -0.01)],
    }
    for side, rows in boards.items():
        for n, (cell, y0, y1, lean) in enumerate(rows):
            plank(b, side, cell, y0, y1, lean, proud=0.03 + 0.012 * (n % 2), tex=(cell * 3 + n) % 8)

    # Mata-juntas (ripas escuras cobrindo as juntas) e rodapé
    dx0, dx1 = DOOR
    battens = {'back': (-1.5, -1.0, -0.5, 0.5, 1.0, 1.5), 'left': (-1.5, -1.0, -0.5, 0.5, 1.0, 1.5),
               'right': (-1.5, -1.0, -0.5, 0.5, 1.0, 1.5), 'front': (-1.66, -0.2, 0.2, 1.62)}
    for side, us in battens.items():
        for u in us:
            strip(b, side, u - 0.028, u + 0.028, 0.2, top, 0.062, top=False)
        spans = [(-X1 + 0.09, X1 - 0.09)] if side != 'front' else [(-X1 + 0.09, dx0 - 0.11), (dx1 + 0.11, X1 - 0.09)]
        for u0, u1 in spans:
            strip(b, side, u0, u1, 0.0, 0.2, 0.05, ends=side == 'front')

    # Porta de tábuas (1,92 m), batentes, verga, cortina (noren) e uma laje de pedra na soleira
    b.panel((dx0, Z1), (dx1, Z1), 0.04, 1.96, 'door')
    b.box(S.DARK, (dx0 - 0.08, 1.96, Z1), (dx1 + 0.08, 2.07, Z1 + 0.06), along='x', faces='xXyYZ')
    for x in (dx0 - 0.04, dx1 + 0.04):
        AD.chamfer_beam(b, S.DARK, (x, 0.0, Z1 + 0.035), (x, 1.96, Z1 + 0.035), 0.08, 0.07, ends=False)
    b.box(S.GRANITE, (dx0 - 0.05, 0, Z1 + 0.05), (dx1 + 0.05, 0.07, Z1 + 0.6), faces='xXZY')
    with b.details():
        noren(b, dx0, dx1)

    # Janela com moldura e a tampa de madeira levantada, apoiada numa vara
    wx0, wx1, wy0, wy1 = WINDOW
    b.panel((wx0, Z1), (wx1, Z1), wy0, wy1, 'lattice')
    b.box(S.DARK, (wx0 - 0.05, wy0 - 0.06, Z1), (wx1 + 0.05, wy0, Z1 + 0.07), along='x', faces='xXyYZ')
    for x in (wx0 - 0.03, wx1 + 0.03):
        AD.chamfer_beam(b, S.DARK, (x, wy0, Z1 + 0.03), (x, wy1 + 0.02, Z1 + 0.03), 0.06, 0.06, ends=False)
    b.box(S.DARK, (wx0 - 0.07, wy1, Z1), (wx1 + 0.07, wy1 + 0.07, Z1 + 0.06), along='x', faces='xXyYZ')
    hinge = Vector(((wx0 + wx1) / 2, wy1 + 0.05, Z1 + 0.05))
    ang = math.radians(72)
    edge = hinge + Vector((0, -math.cos(ang), math.sin(ang))) * 0.72
    b.beam(S.WOOD, hinge, edge, wx1 - wx0 + 0.1, 0.03)
    lid_up = Vector((0, -math.cos(ang), math.sin(ang))).cross(Vector((1, 0, 0))).normalized()
    if lid_up.y < 0:
        lid_up = -lid_up
    with b.details():
        for x in (wx0 + 0.08, wx1 - 0.08):   # travessas da tampa
            b.beam(S.DARK, hinge + Vector((x - hinge.x, 0, 0)) + lid_up * 0.025,
                   edge + Vector((x - hinge.x, 0, 0)) + lid_up * 0.025, 0.05, 0.025, bottom=False)
    pole(b, S.DARK, (wx0 + 0.14, wy0, Z1 + 0.05), (wx0 + 0.14, edge.y - 0.01, edge.z - 0.06), 0.017, n=5)

    # Telhado de tábuas de duas águas (ripas e caibros do kit 2), com ripas e pedras
    roof = b.roof(rect, PLATE, ROOF, gable_mat=S.WOOD, detail=True)
    ex, ez = roof['half']
    tan = math.tan(ROOF['pitch'])

    def roof_y(z):
        return roof['eave_y'] + tan * (ez - abs(z))

    rng = random.Random(23)
    for sign in (-1, 1):
        for row, z in enumerate((0.8, 1.8)):
            y = roof_y(z) + 0.075
            AD.chamfer_beam(b, S.DARK, (-ex + 0.1, y, sign * z), (ex - 0.1, y, sign * z), 0.1, 0.07)
            n = 2 if row == 0 else 3
            for k in range(n):
                x = ((k + 0.5) / n * 2 - 1) * (ex - 0.5) + rng.uniform(-0.3, 0.3)
                rock(b, rng, x, sign * (z - 0.2) + rng.uniform(-0.03, 0.03), lambda zz: roof_y(zz) + 0.03)
    ridge(b, roof, roof_y, ex)
    gables(b, roof, roof_y, ex)

    shed = shed_roof(b)
    fish_bench(b)

    # Lateral esquerda: dois remos e uma vara de bambu encostados, cestos e um covo
    oar(b, -0.95, 0.5, 2.25, 0.06)
    oar(b, -0.62, 0.62, 2.12, -0.04)
    bamboo_pole(b, (-X1 - 1.0, 0, 0.2), (-X1 - 0.07, 3.0, 0.05), r=0.026, stalk=5)
    bx, bz = BASKETS
    drum_lathe(b, S.THATCH, bx, bz, [(0.17, 0.0), (0.25, 0.08), (0.29, 0.26), (0.26, 0.41), (0.22, 0.44)], n=9,
               cap=S.DARK, cap_y=0.38)
    drum_lathe(b, S.THATCH, bx + 0.08, bz + 0.6, [(0.26, 0.0), (0.32, 0.08), (0.34, 0.18), (0.33, 0.2)], n=10,
               cap=S.THATCH, cap_y=0.17)
    with b.details():
        band_v(b, bx, bz, 0.4, 0.45, 0.22, mat=S.BAMBOO, n=9)
        band_v(b, bx + 0.08, bz + 0.6, 0.16, 0.21, 0.33, mat=S.BAMBOO, n=10)
        # covo de bambu (dō) deitado no cesto raso, com a boca em funil
        a, c = Vector((bx + 0.12, 0.31, bz + 0.33)), Vector((bx + 0.02, 0.33, bz + 0.98))
        pts = [a.lerp(c, t) for t in (0.0, 0.08, 0.3, 0.7, 0.9, 1.0)]
        AD.rope(b, S.BAMBOO, pts, [0.06, 0.11, 0.125, 0.12, 0.09, 0.03], n=8, caps=True)
        for t in (0.25, 0.75):
            lashing(b, a.lerp(c, t), c - a, 0.12, w=0.04)
        # rolo de corda pendurado num pino da parede esquerda
        hang = Vector((-X1 - 0.08, 1.72, 0.55))
        pole(b, S.DARK, (-X1, hang.y + 0.02, hang.z), (-X1 - 0.13, hang.y + 0.05, hang.z), 0.018, n=5)
        for k, rr in enumerate((0.16, 0.14)):
            pts = [Vector((hang.x - 0.015 * k, hang.y - rr + rr * math.cos(2 * math.pi * i / 10),
                           hang.z + rr * math.sin(2 * math.pi * i / 10) * 0.9)) for i in range(11)]
            AD.rope(b, S.THATCH, pts, 0.018, n=4, twist=2.0)
    b.col_box((bx - 0.3, 0, bz - 0.28), (bx + 0.38, 0.4, bz + 0.9))

    # Barril de conserva na frente, entre a porta e a janela: aduelas, aros de bambu, tampa e pedra
    x, z = BARREL
    prof = [(0.27, 0.0), (0.3, 0.2), (0.31, 0.42), (0.3, 0.62), (0.28, 0.8)]
    drum_lathe(b, S.WOOD, x, z, prof, n=10, cap=S.DARK, cap_y=0.76)
    with b.details():
        for y in (0.12, 0.62):
            r = 0.3 if y > 0.5 else 0.288
            band_v(b, x, z, y, y + 0.07, r, mat=S.BAMBOO, n=10)
    AD.lathe(b, S.STONE, x + 0.02, z - 0.01, [(0.0, 0.755), (0.13, 0.775), (0.16, 0.845), (0.11, 0.935), (0.0, 0.955)], n=7)
    b.col_box((x - 0.29, 0, z - 0.29), (x + 0.29, 0.8, z + 0.29))

    with b.details():
        hut_net(b)
        dried_fish(b)

    assert S.EAVE_GRAB[0] <= roof['lip_y'] <= S.EAVE_GRAB[1], f'aba do beiral fora do alcance: {roof["lip_y"]:.2f}'
    assert S.LEDGE_STEP[0] <= shed['lip_y'] <= S.LEDGE_STEP[1]
    return b


def noren(b, dx0, dx1):
    """Cortina de pano (noren) em três folhas na frente da porta, numa vara, com o brasão no meio."""
    z = Z1 + 0.1
    y0, y1 = 1.42, 2.04
    pole(b, S.DARK, (dx0 - 0.1, y1 + 0.02, z), (dx1 + 0.1, y1 + 0.02, z), 0.016, n=5)
    w = (dx1 - dx0 + 0.12) / 3
    for i in range(3):
        xa = dx0 - 0.06 + i * w + 0.008
        xb = xa + w - 0.016
        sway = (0.01, -0.006, 0.012)[i]
        b.quad(S.CLOTH, [(xa + sway, y0, z + 0.01), (xb + sway, y0, z + 0.01), (xb, y1, z), (xa, y1, z)],
               [(xa / T, y0 / T), (xb / T, y0 / T), (xb / T, y1 / T), (xa / T, y1 / T)], (0, 0, 1))
    # Brasão: círculo com um traço (anel e barra brancos), na folha do meio
    cx, cy, r0, r1 = (dx0 + dx1) / 2 + 0.002, 1.78, 0.085, 0.065
    zc = z + 0.008
    for k in range(10):
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        pts = [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), zc), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), zc),
               (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), zc), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), zc)]
        b.quad(S.PLASTER, pts, out=(0, 0, 1))
    b.quad(S.PLASTER, [(cx - r1, cy - 0.012, zc), (cx + r1, cy - 0.012, zc), (cx + r1, cy + 0.012, zc), (cx - r1, cy + 0.012, zc)],
           out=(0, 0, 1))


def dried_fish(b):
    """Cordão de peixes secando na parede da frente, entre a janela e o canto."""
    x, z = 1.6, Z1 + 0.075
    b.box(S.DARK, (x - 0.006, 1.0, z - 0.006), (x + 0.006, 2.02, z + 0.006), faces='xXzZ')
    pole(b, S.DARK, (x, 2.03, Z1), (x, 2.05, Z1 + 0.11), 0.015, n=5)
    for k, y in enumerate((1.95, 1.72, 1.49, 1.26)):
        s = 1 if k % 2 else -1
        fish(b, (x + 0.005 * s, y, z + 0.012), (0.12 * s, -1, 0), (1, 0.12 * s, 0), length=0.22, depth=0.02)


def ridge(b, roof, roof_y, ex):
    """Cumeeira de palha amarrada e três pares de varas cruzadas por cima (umanori)."""
    y = roof['ridge_y']
    AD.rope(b, S.THATCH, [(-ex - 0.05, y - 0.02, 0), (0, y + 0.0, 0), (ex + 0.05, y - 0.02, 0)], [0.1, 0.12, 0.1],
            n=6, caps=True, swap_uv=True)
    for x in (-1.4, 0.0, 1.4):
        for s in (1, -1):
            a = Vector((x + 0.04 * s, roof_y(0.75) + 0.035, -0.75 * s))
            c = Vector((x - 0.03 * s, y + 0.25, 0.15 * s))
            pole(b, S.DARK, a, c, 0.034, n=6)
        with b.details():
            lashing(b, (x, y + 0.13, 0), (1, 0, 0), 0.05, w=0.09)
    with b.details():
        for x in (-2.0, -0.7, 0.7, 2.0):
            lashing(b, (x, y - 0.01, 0), (1, 0, 0), 0.115, w=0.07, mat=S.DARK)


def gables(b, roof, roof_y, ex):
    """Empenas: mata-juntas no triângulo de tábua e um enfeite recortado pendurado no alto."""
    th = ROOF['thickness']
    for sgn in (1, -1):
        for z in (-1.2, -0.6, 0.0, 0.6, 1.2):
            y1 = roof_y(z) - th - 0.02
            x = sgn * (X1 + 0.03)
            b.quad(S.DARK, [(x, PLATE, z - 0.028), (x, PLATE, z + 0.028), (x, y1, z + 0.028), (x, y1, z - 0.028)],
                   [(0, PLATE / T), (0.028, PLATE / T), (0.028, y1 / T), (0, y1 / T)], (sgn, 0, 0))
            for s in (1, -1):
                b.quad(S.DARK, [(sgn * X1, PLATE, z + s * 0.028), (x, PLATE, z + s * 0.028), (x, y1, z + s * 0.028),
                                (sgn * X1, y1, z + s * 0.028)], out=(0, 0, s))
    with b.details():
        top = roof['ridge_y'] - ROOF['ridge'][1] - 0.02
        w, d = 0.24, 0.3
        prof = [(-w, 0.0), (-w * 0.7, -d * 0.35), (-w * 0.35, -d * 0.47), (0.0, -d), (w * 0.35, -d * 0.47),
                (w * 0.7, -d * 0.35), (w, 0.0)]
        for sgn in (1, -1):
            AD.extrude(b, S.DARK, prof, (sgn * (ex + 0.03), top, 0.0), (0, 0, 1), UP, 0.05)


# =================== píer ===================
PIER_W = 0.9                        # meia largura do tabuleiro
PIER_Z = (-5.0, -4.0, 5.0)          # pé da rampa (terra), começo do tabuleiro, ponta do mar
DECK = 0.35                         # topo do tabuleiro
DEPTH = -3.0                        # até onde as estacas descem
PAIRS = (-3.7, -1.3, 1.1, 3.5)      # z dos pares de estacas
MOOR = (0.7, 4.7, 1.45)             # postes de amarração: x, z, topo
LONG_PLANKS = {-11: (1, 0.09), -7: (-1, 0.07), -2: (1, 0.06), 1: (-1, 0.1), 8: (1, 0.08), 11: (-1, 0.06), 16: (-1, 0.09)}


def deck_planks(b, rng):
    """Tábuas soltas do tabuleiro: pontas irregulares (umas passam, outras ficam curtas) e frestas."""
    z0, z1 = PIER_Z[1], PIER_Z[2]
    w = PIER_W
    n = round((z1 - z0) / 0.25)
    for k in range(n):
        cell = round(z0 / 0.25) + k
        za, zb = z0 + k * 0.25 + 0.009, z0 + (k + 1) * 0.25 - 0.009
        ends = []
        for side in (-1, 1):
            e = [rng.uniform(-0.03, 0.035), rng.uniform(-0.03, 0.035)]
            if cell in LONG_PLANKS and LONG_PLANKS[cell][0] == side:
                extra = LONG_PLANKS[cell][1]
                e = [extra + rng.uniform(-0.02, 0.0), extra + rng.uniform(-0.02, 0.0)]
            ends.append([side * (w + v) for v in e])
        (la, lb), (ra, rb) = ends
        y = DECK - rng.uniform(0.0, 0.006)
        yb = DECK - 0.055
        tex = rng.randrange(8)
        us = ((tex + 0.1) / 8, (tex + 0.9) / 8)
        top = [(la, y, za), (ra, y, za), (rb, y, zb), (lb, y, zb)]
        b.quad(S.WOOD, top, [(us[0], la / T), (us[0], ra / T), (us[1], rb / T), (us[1], lb / T)], (0, 1, 0))
        for (pa, pb), out in (((la, lb), (-1, 0, 0)), ((ra, rb), (1, 0, 0))):
            b.quad(S.WOOD, [(pa, yb, za), (pb, yb, zb), (pb, y, zb), (pa, y, za)],
                   [(0, 0), (0.12, 0), (0.12, 0.03), (0, 0.03)], out)
        b.quad(S.DARK, [(la, yb, za), (ra, yb, za), (ra, y, za), (la, y, za)], out=(0, 0, -1))
        b.quad(S.DARK, [(lb, yb, zb), (rb, yb, zb), (rb, y, zb), (lb, y, zb)], out=(0, 0, 1))
        b.quad(S.DARK, [(la, yb, za), (ra, yb, za), (rb, yb, zb), (lb, yb, zb)], out=(0, -1, 0))


def build_pier():
    b = Building('pier')
    z_foot, z0, z1 = PIER_Z
    w = PIER_W
    rng = random.Random(11)
    # Tabuleiro: tábuas atravessadas soltas, sobre um forro escuro que aparece nas frestas
    b.box(S.DARK, (-w + 0.02, DECK - 0.06, z0), (w - 0.02, DECK - 0.05, z1), along='z', faces='Y')
    deck_planks(b, rng)
    # Longarinas roliças sob as tábuas e travessas roliças ligando cada par de estacas
    for x in (-0.45, 0.45):
        pole(b, S.DARK, (x, DECK - 0.13, z0 + 0.03), (x, DECK - 0.13, z1 - 0.03), 0.07, n=6)
    for z in PAIRS + (MOOR[1],):
        pole(b, S.DARK, (-w - 0.1, 0.085, z), (w + 0.1, 0.085, z), 0.065, n=6)
    # Estacas roliças dos dois lados, de alturas um pouco diferentes, amarradas às travessas
    tops = (0.5, 0.44, 0.47, 0.53, 0.45, 0.5, 0.52, 0.46)
    for i, z in enumerate(PAIRS):
        for j, sign in enumerate((-1, 1)):
            x = sign * (w + 0.085)
            t = tops[i * 2 + j]
            AD.lathe(b, S.DARK, x, z, [(0.1, DEPTH), (0.094, t - 0.04), (0.08, t)], n=8, caps='Y', sharp=(1,))
            with b.details():
                band_v(b, x, z, 0.02, 0.15, 0.094)
                band_v(b, x, z, DECK - 0.17, DECK - 0.08, 0.094)
    # Escoras em X entre as estacas dos pares do lado do mar (dentro d'água)
    for z, y_top, y_low in ((PAIRS[2], -0.1, -1.7), (PAIRS[3], -0.1, -2.0)):
        for n, sign in enumerate((-1, 1)):
            zb = z + 0.115 + 0.045 * n
            pole(b, S.DARK, (sign * (w + 0.085), y_top, zb), (-sign * (w + 0.085), y_low, zb), 0.045, n=6)
    # Postes de amarração na ponta do mar, torneados, com corda enrolada caindo na água
    mx, mz, mtop = MOOR
    for sign in (-1, 1):
        x = sign * mx
        AD.lathe(b, S.DARK, x, mz, [(0.11, DEPTH), (0.105, 1.2), (0.095, mtop - 0.1), (0.125, mtop - 0.08),
                                     (0.125, mtop - 0.02), (0.06, mtop + 0.02)], n=8, sharp=(2, 4))
        with b.details():
            end = coil(b, x, mz, 0.96, 1.16, 0.12, turns=2.5, phase=0.0 if sign > 0 else math.pi)
            tail = [end, Vector((x + sign * 0.14, 1.02, mz + 0.05)), Vector((sign * 0.96, 0.62, mz + 0.12)),
                    Vector((sign * 1.06, 0.25, mz + 0.16)), Vector((sign * 1.1, -0.35, mz + 0.2))]
            AD.rope(b, S.THATCH, tail, 0.02, n=4, twist=2.0)
        b.col_box((x - 0.11, DECK, mz - 0.11), (x + 0.11, mtop, mz + 0.11))
    # Lanterna num braço de bambu, por fora do tabuleiro (sobre a água)
    bamboo_pole(b, (mx - 0.08, mtop - 0.12, mz), (mx + 0.68, mtop + 0.12, mz), r=0.02, stalk=7, nodes=0.3)
    with b.details():
        lashing(b, (mx, mtop - 0.09, mz), (1, 0.3, 0), 0.11, w=0.06)
        paper_lantern(b, mx + 0.62, mtop + 0.1, mz, r=0.11, h=0.28, cord=0.16)
    # Rampa de tábuas na ponta de terra, com ripas para não escorregar
    ramp_w = 1.5
    b.beam(S.WOOD, (0, 0.03, z_foot), (0, DECK - 0.024, z0 + 0.01), ramp_w, 0.05, bottom=False)
    for z in (-4.75, -4.45, -4.15):
        y = 0.055 + (z - z_foot) * (DECK - 0.055) / (z0 - z_foot)
        b.box(S.DARK, (-ramp_w / 2 + 0.05, y - 0.01, z - 0.03), (ramp_w / 2 - 0.05, y + 0.03, z + 0.03), along='x', faces='zZY')

    # Colisão: o tabuleiro (uma caixa só, sem emendas), a rampa e os dois postes (acima)
    b.col_box((-w, 0.05, z0), (w, DECK, z1))
    b.col_ramp((0, DECK, z0), '-z', ramp_w, z0 - z_foot, bottom_y=0.0)
    return b


# =================== barco ===================
LIFT = 0.1                          # altura dos dormentes em que o casco pousa
PLANK = 0.04                        # espessura do costado
# Seções do casco, da popa à proa: z, e (meia largura, altura) do fundo, da quina e da borda
STATIONS = [
    (-2.40, (0.36, 0.07), (0.52, 0.30), (0.58, 0.62)),
    (-1.20, (0.44, 0.01), (0.60, 0.25), (0.65, 0.58)),
    (0.30, (0.44, 0.00), (0.61, 0.25), (0.66, 0.58)),
    (1.40, (0.31, 0.05), (0.48, 0.31), (0.55, 0.64)),
    (2.15, (0.11, 0.27), (0.23, 0.50), (0.29, 0.78)),
]
STEM = ((0.55, 2.48), (0.73, 2.57), (1.0, 2.72))   # (altura, z) do fundo, da quina e da borda no bico da proa
THWARTS = (-1.7, -0.35, 0.95)
THWART_Y = LIFT + 0.03 + 0.3        # topo das travessas: degrau de 0,30 m sobre o fundo


def hull_half(z, level):
    """Meia largura do casco em z, no fundo (0), na quina (1) ou na borda (2)."""
    for a, c in zip(STATIONS, STATIONS[1:]):
        if a[0] <= z <= c[0]:
            k = (z - a[0]) / (c[0] - a[0])
            return a[1 + level][0] + (c[1 + level][0] - a[1 + level][0]) * k
    raise ValueError(z)


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (3 * p1 - p0 - 3 * p2 + p3) * t3)


def hull_lines(sub=3):
    """
    Linhas do casco (lado direito) amostradas numa curva suave entre as seções: fundo, quina e
    borda. Devolve uma lista de linhas, cada uma uma lista de pontos da popa ao bico.
    """
    lines = []
    for level in range(3):
        ctrl = [Vector((st[1 + level][0], st[1 + level][1] + LIFT, st[0])) for st in STATIONS]
        ctrl.append(Vector((0.0, STEM[level][0] + LIFT, STEM[level][1])))
        ext = [ctrl[0] * 2 - ctrl[1]] + ctrl + [ctrl[-1] * 2 - ctrl[-2]]
        pts = []
        for i in range(len(ctrl) - 1):
            for j in range(sub):
                p = catmull(ext[i], ext[i + 1], ext[i + 2], ext[i + 3], j / sub)
                p.x = max(p.x, 0.0)
                pts.append(p)
        pts.append(ctrl[-1].copy())
        lines.append(pts)
    return lines


def build_boat():
    b = Building('boat')
    bottom, chine, rail = hull_lines()
    rows = len(rail)
    mid = []
    for c, r in zip(chine, rail):   # meio do costado, um pouco bojudo (duas fiadas acima da quina)
        p = c.lerp(r, 0.5)
        p.x += 0.014 * min(1.0, r.x / 0.3)
        mid.append(p)
    lines_out = [bottom, chine, mid, rail]
    inner = [[Vector((max(p.x - PLANK, 0.0), p.y + (0.03 if n == 0 else 0.0), p.z)) for p in line]
             for n, line in enumerate((bottom, chine, rail))]

    def m(p, sign):
        return Vector((p.x * sign, p.y, p.z))

    def strake(la, lc, s, tex, inside, mat=S.WOOD):
        """Uma fiada do costado: grade lisa entre duas linhas; a textura mostra uma tábua só."""
        P = [[m(la[i], s), m(lc[i], s)] for i in range(rows)]
        u0, u1 = (tex + 0.1) / 8, (tex + 0.9) / 8
        UV = [[(u0, la[i].z / T), (u1, lc[i].z / T)] for i in range(rows)]
        AD.grid(b, mat, P, UV, smooth=True, inside=inside)

    z0 = rail[0].z
    for s in (1, -1):
        out_in = (0.0, 0.5, z0)
        for k, tex in enumerate((2, 5, 6)):
            strake(lines_out[k], lines_out[k + 1], s, tex, out_in)
        far = (s * 3.0, 0.5, z0)
        strake(inner[0], inner[1], s, 4, far)
        strake(inner[1], inner[2], s, 7, far)
        # borda: tampa escura entre o costado e o lado de dentro, e o friso por fora
        rim_o = [r + Vector((0.02 * min(1.0, r.x / 0.3), 0, 0)) for r in rail]
        P = [[m(rim_o[i], s), m(inner[2][i], s)] for i in range(rows)]
        AD.grid(b, S.DARK, P, [[(0, p[0].z / T), (0.03, p[0].z / T)] for p in P], smooth=False, inside=(0, -5, z0))
        with b.details():
            AD.rope(b, S.DARK, [m(p + Vector((0.012 * min(1.0, p.x / 0.3), 0.0, 0)), s) for p in rim_o], 0.026, n=5)
            AD.rope(b, S.DARK, [m(p + Vector((0.008 * min(1.0, p.x / 0.3), 0, 0)), s) for p in mid], 0.016, n=4)
    # Fundo por fora e por dentro
    P = [[m(p, -1), p] for p in bottom]
    AD.grid(b, S.DARK, P, [[(-p.x / T, p.z / T), (p.x / T, p.z / T)] for p in bottom], smooth=False, inside=(0, 2.0, z0))
    P = [[m(p, -1), p] for p in inner[0]]
    AD.grid(b, S.WOOD, P, [[(0.36, p.z / T), (0.49, p.z / T)] for p in inner[0]], smooth=False, inside=(0, -2.0, z0))
    # Popa reta (espelho): por fora, por dentro e a borda
    o = [bottom[0], chine[0], mid[0], rail[0]]
    b.quad(S.WOOD, [m(o[0], -1), o[0], o[1], o[2], o[3], m(o[3], -1), m(o[2], -1), m(o[1], -1)], out=(0, 0, -1))
    i_ = [inner[0][0], inner[1][0], inner[2][0]]
    zt = STATIONS[0][0]
    back = [Vector((p.x, p.y, zt + 0.05)) for p in i_]
    b.quad(S.WOOD, [m(back[0], -1), back[0], back[1], back[2], m(back[2], -1), m(back[1], -1)], out=(0, 0, 1))
    b.quad(S.DARK, [m(i_[2], -1), i_[2], back[2], m(back[2], -1)], out=(0, 1, 0))
    with b.details():   # tábuas do espelho (frisos horizontais)
        for y in (0.3, 0.5):
            x = hull_half(-2.39, 1) + (y + LIFT - chine[0].y) / (rail[0].y - chine[0].y) * 0.06
            b.box(S.DARK, (-x, y + LIFT - 0.015, zt - 0.025), (x, y + LIFT + 0.015, zt), along='x', faces='zyY')
    # Talha-mar: a peça grossa da proa, passando da borda, com a ponta de bronze
    tip = [bottom[-1], chine[-1], rail[-1]]
    b.beam(S.DARK, tip[0] + Vector((0, -0.05, -0.03)), tip[2] + Vector((0, 0.12, 0.07)), 0.07, 0.13)
    with b.details():
        top = tip[2] + Vector((0, 0.12, 0.07))
        b.beam(S.BRONZE, top - Vector((0, 0.1, 0.03)), top + Vector((0, 0.01, 0.003)), 0.08, 0.14)
    # Cavernas por dentro (as costelas do casco), entre as travessas
    with b.details():
        for zc in (-2.05, -1.05, 0.3, 1.45):
            i = min(range(rows), key=lambda k: abs(rail[k].z - zc))
            pts = [inner[0][i], inner[1][i], inner[2][i]]
            for s in (1, -1):
                for pa, pc in zip(pts, pts[1:]):
                    a, c = m(pa, s) + Vector((-s * 0.015, 0.0, 0)), m(pc, s) + Vector((-s * 0.015, -0.03, 0))
                    b.quad(S.DARK, [a, c, c + Vector((0, 0, 0.05)), a + Vector((0, 0, 0.05))], out=(-s, 0.3, 0))
            a, c = m(pts[0], -1) + Vector((0, 0.012, 0)), pts[0] + Vector((0, 0.012, 0))
            b.quad(S.DARK, [a, c, c + Vector((0, 0, 0.05)), a + Vector((0, 0, 0.05))], out=(0, 1, 0))

    # Travessas (bancos) atravessando o costado, com as pontas para fora
    for z in THWARTS:
        frac = (THWART_Y - LIFT - 0.27) / 0.33
        half = hull_half(z, 1) + (hull_half(z, 2) - hull_half(z, 1)) * frac + 0.07
        b.box(S.DARK, (-half, THWART_Y - 0.05, z - 0.11), (half, THWART_Y, z + 0.11), along='x', faces='xXYzZ')
    # Dormentes roliços na areia
    for z in (-1.5, 0.55):
        pole(b, S.DARK, (-0.78, 0.05, z), (0.78, 0.05, z), 0.05, n=6)

    # Remo comprido (ro): cabo roliço e pá recortada, amarrados, apoiado na travessa e na popa
    a, c = Vector((0.40, THWART_Y + 0.035, 0.98)), Vector((0.42, 0.57, -0.5))
    pole(b, S.DARK, a, c, 0.028)
    pa, pc = Vector((0.42, 0.55, -0.38)), Vector((0.44, 0.765, -2.62))
    d = (pc - pa).normalized()
    side = UP.cross(d).normalized()
    L = (pc - pa).length
    prof = [(0, -0.03), (0.35, -0.05), (L - 0.5, -0.07), (L - 0.06, -0.075), (L, -0.04), (L, 0.04), (L - 0.06, 0.075),
            (L - 0.5, 0.07), (0.35, 0.05), (0, 0.03)]
    AD.extrude(b, S.WOOD, prof, pa, d, side, 0.03)
    with b.details():
        lashing(b, (0.42, 0.56, -0.44), d, 0.035, w=0.14)
    # Vara de bambu de empurrar o barco, do outro lado
    bamboo_pole(b, (-0.40, THWART_Y + 0.03, 1.02), (-0.435, 0.775, -2.7), r=0.026, stalk=9)

    # Rede amontoada na proa, com duas boias de madeira
    floor = LIFT + 0.1
    base = [(-0.3, 1.2), (0.3, 1.2), (0.36, 1.55), (0.16, 2.0), (-0.16, 2.0), (-0.36, 1.55)]
    crest = [(-0.14, 1.36, 0.27), (0.12, 1.33, 0.32), (0.2, 1.6, 0.36), (0.07, 1.82, 0.4), (-0.08, 1.8, 0.36), (-0.2, 1.58, 0.3)]
    lo = [(x, floor - 0.08 + max(0.0, z - 1.4) * 0.3, z) for x, z in base]
    hi = [(x, floor + h + max(0.0, z - 1.4) * 0.3, z) for x, z, h in crest]
    for i in range(6):
        j = (i + 1) % 6
        mid_ = ((lo[i][0] + lo[j][0]) / 2, 0.5, (lo[i][2] + lo[j][2]) / 2 - 1.6)
        net_quad(b, [lo[i], lo[j], hi[j], hi[i]], mid_, u=(i / 3 % 1, i / 3 % 1 + 1 / 3), v=(0.0, 0.5))
    b.quad(S.PANELS, hi, [((0.15 + 0.7 * (p[0] + 0.25) / 0.5) * 0.5, (0.15 + 0.7 * (p[2] - 1.3) / 0.55) * 0.5) for p in hi], (0, 1, 0))
    with b.details():
        spindle(b, S.WOOD, (-0.08, floor + 0.41, 1.5), (0.13, floor + 0.4, 1.52), 0.05)
        spindle(b, S.WOOD, (-0.1, floor + 0.39, 1.62), (-0.1, floor + 0.41, 1.82), 0.045)
        AD.rope(b, S.THATCH, [(0.13, floor + 0.4, 1.52), (0.22, floor + 0.33, 1.6), (0.3, floor + 0.2, 1.75)], 0.012, n=4)

    # Lanterna de proa: vara no bico com um braço para a frente e a lanterna pendurada por fora
    with b.details():
        base_ = Vector((0.0, 0.95, 2.56))
        topp = Vector((0.0, 1.78, 2.62))
        pole(b, S.DARK, base_, topp, 0.02, n=5)
        pole(b, S.DARK, topp + Vector((0, -0.03, -0.02)), Vector((0.0, 1.8, 2.98)), 0.014, n=5)
        lashing(b, (0.0, 1.16, 2.575), topp - base_, 0.02, w=0.05)
        paper_lantern(b, 0.0, 1.79, 2.95, r=0.085, h=0.2, cord=0.12)

    # Colisão: fundo, costados em dois trechos por lado, espelho da popa, bico da proa e travessas
    deck = LIFT + 0.03
    b.col_prism([(-0.52, -2.4), (0.52, -2.4), (0.62, 0.3), (0.3, 1.95), (-0.3, 1.95), (-0.62, 0.3)], 0, deck)
    for s in (1, -1):
        b.col_prism([(s * 0.58, -2.4), (s * 0.66, 0.3), (s * 0.56, 0.3), (s * 0.48, -2.4)][::s], 0, LIFT + 0.6)
        b.col_prism([(s * 0.66, 0.3), (s * 0.36, 1.92), (s * 0.26, 1.92), (s * 0.56, 0.3)][::s], 0, LIFT + 0.66)
    b.col_box((-0.58, 0, -2.4), (0.58, LIFT + 0.62, -2.3))
    b.col_prism([(-0.36, 1.92), (0.36, 1.92), (0.04, 2.72), (-0.04, 2.72)], 0, LIFT + 0.76)
    for z in THWARTS:
        b.col_box((-0.52, deck, z - 0.11), (0.52, THWART_Y, z + 0.11))
    return b


# =================== varal de redes ===================
RACK_X = 1.9                        # eixo de cada par de varas cruzadas
RACK_FOOT = 0.5                     # afastamento dos pés
RACK_CROSS = 2.0                    # altura em que as varas se cruzam
RACK_BAR = 2.1                      # eixo da travessa
NET_X = 1.62                        # a rede vai de -NET_X a +NET_X
NET_FRONT = [(0.62, 0.2), (0.3, 0.3), (0.46, 0.23), (0.28, 0.32), (0.66, 0.19)]   # barra da frente: (altura, z)
NET_BACK = [(1.25, -0.15), (1.0, -0.2), (1.12, -0.16), (0.95, -0.21), (1.3, -0.14)]


def hem_at(table, x):
    """Altura e z da barra da rede em x (tabela em cinco pontos de -NET_X a +NET_X), com uma ondulação."""
    k = (x + NET_X) / (2 * NET_X) * 4
    j = min(int(k), 3)
    f = k - j
    y, z = (table[j][n] + (table[j + 1][n] - table[j][n]) * f for n in range(2))
    return y + 0.04 * math.sin(7.3 * x + 0.4), z


def build_net_rack():
    b = Building('net-rack')
    top = 2.42
    for n, sx in enumerate((-1, 1)):
        for k, sz in enumerate((1, -1)):
            x = sx * RACK_X + (0.036 if k else -0.036)
            z_top = -sz * RACK_FOOT * (top - RACK_CROSS) / RACK_CROSS
            a, c = (x, 0, sz * RACK_FOOT), (x, top - 0.06 * k, z_top)
            bamboo_pole(b, a, c, r=0.036, stalk=2 + 5 * n + 3 * k, nodes=0.5)
            col_beam(b, a, c, 0.07, 0.07)
        # Amarras de corda no cruzamento e em volta da travessa
        with b.details():
            band_v(b, sx * RACK_X, 0.0, RACK_CROSS - 0.08, RACK_CROSS + 0.02, 0.075)
            lashing(b, (sx * RACK_X, RACK_BAR, 0), (1, 0, 0), 0.05, w=0.1)
            AD.rope(b, S.THATCH, [(sx * RACK_X + 0.02 * sx, RACK_CROSS - 0.06, 0.07), (sx * RACK_X + 0.03 * sx, RACK_CROSS - 0.2, 0.09),
                                  (sx * RACK_X + 0.02 * sx, RACK_CROSS - 0.34, 0.08)], 0.01, n=4)
    bamboo_pole(b, (-RACK_X - 0.4, RACK_BAR, 0), (RACK_X + 0.4, RACK_BAR + 0.02, 0), r=0.034, stalk=11)

    # Rede dobrada sobre a travessa: embolada em cima, pano comprido na frente (+z) e curto atrás,
    # em malha de losangos (as duas faces) caindo em dobras
    ridge = RACK_BAR + 0.045

    def fold(x):
        return 0.06 * math.sin(2 * math.pi * x / 0.75 + 0.4) + 0.025 * math.sin(2 * math.pi * x / 0.31 + 1.1)

    def panel(table, zs):
        top_ = lambda x: Vector((x, ridge - 0.05, zs * 0.06))   # noqa: E731

        def hem(x):
            y, z = hem_at(table, x)
            return Vector((x, y, z))

        def length(x):
            return (hem(x) - top_(x)).length

        def surf(x, s):
            k = min(1.0, s / length(x))
            p = top_(x).lerp(hem(x), k)
            p.z += zs * (fold(x) * k ** 0.8 + 0.05 * math.sin(math.pi * k))
            p.x += 0.03 * math.sin(3.1 * x) * k
            return p

        net_mesh(b, surf, length, -NET_X, NET_X, lambda x: (0, 0.2, zs), cell=0.32, step=0.2, width=0.027)
        return surf, length

    front = panel(NET_FRONT, 1)
    back = panel(NET_BACK, -1)
    # A rede embolada por cima da travessa
    xs = [-NET_X - 0.04 + (2 * NET_X + 0.08) * k / 16 for k in range(17)]
    AD.rope(b, S.DARK, [(x, ridge - 0.015 + 0.02 * math.sin(5.3 * x), 0.02 * math.sin(4.1 * x + 0.5)) for x in xs],
            [0.05 + 0.035 * abs(math.sin(4.7 * x + 1)) * (0.6 + 0.4 * math.sin(1.9 * x)) for x in xs], n=6, caps=True)
    with b.details():
        # Cordas das bordas e das barras; boias de madeira atrás e pesos de pedra na frente
        for surf, length in (front, back):
            for x in (-NET_X, NET_X):
                AD.rope(b, S.THATCH, [surf(x, length(x) * k / 4) for k in range(5)], 0.009, n=4)
            hx = [-NET_X + 2 * NET_X * k / 9 for k in range(10)]
            AD.rope(b, S.THATCH, [surf(x, length(x) - 0.015) for x in hx], 0.013, n=4)
        surf, length = back
        for x in (-1.25, -0.4, 0.45, 1.3):
            p = surf(x, length(x)) + Vector((0, -0.02, -0.02))
            spindle(b, S.WOOD, p - Vector((0.09, 0, 0)), p + Vector((0.09, 0, 0)), 0.045)
        surf, length = front
        for x in (-1.35, -0.7, 0.0, 0.7, 1.35):
            p = surf(x, length(x) - 0.015)
            AD.lathe(b, S.STONE, p.x, p.z + 0.01, [(0.0, p.y - 0.05), (0.035, p.y - 0.035), (0.04, p.y - 0.005), (0.0, p.y + 0.015)],
                     n=6)
    # Cesto de palha ao pé do varal, com um rolo de corda
    cx, cz = RACK_X + 0.1, 0.95
    drum_lathe(b, S.THATCH, cx, cz, [(0.18, 0.0), (0.24, 0.1), (0.27, 0.3), (0.26, 0.36)], n=9, cap=S.DARK, cap_y=0.3)
    with b.details():
        band_v(b, cx, cz, 0.31, 0.36, 0.26, mat=S.BAMBOO, n=9)
        coil(b, cx, cz, 0.3, 0.35, 0.15, turns=1.5, rope_r=0.02)

    # Colisão: as varas (acima, a mesma caixa da viga do kit) e a rede, numa caixa fina até o chão
    b.col_box((-NET_X, 0, -0.1), (NET_X, ridge, 0.12))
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
    pieces = [build_hut(), build_pier(), build_boat(), build_net_rack()]
    pier_at, boat_at, rack_at = (placed(pieces, i) for i in (1, 2, 3))

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('entrance', dict(az=15, el=6, center=(-0.1, 1.25, Z1), size=4.0)),
        ('side', dict(az=75, el=8, center=(X1 + 0.6, 1.3, 0.0), size=3.8)),
        ('back', dict(az=200, el=8, center=(-0.3, 1.4, -Z1), size=4.2)),
        ('left', dict(az=-75, el=10, center=(-X1 - 0.3, 1.2, 0.3), size=3.8)),
        ('bench', dict(az=35, el=4, center=(X1 + 0.6, 1.4, 0.2), size=3.0)),
        ('roof', dict(az=30, el=28, center=(0.0, 2.9, 0.0), size=6.0)),
        ('pier-end', dict(az=35, el=10, center=at(pier_at, 0.0, 0.8, 4.2), size=3.4)),
        ('pier-deck', dict(az=60, el=25, center=at(pier_at, 0.0, 0.2, -1.0), size=5.0)),
        ('boat', dict(az=40, el=22, center=at(boat_at, 0.0, 0.6, 0.2), size=5.6)),
        ('bow', dict(az=60, el=6, center=at(boat_at, 0.0, 1.1, 2.3), size=2.2)),
        ('net-rack', dict(az=20, el=6, center=at(rack_at, 0.0, 1.2, 0.0), size=4.8)),
        ('net-rack-back', dict(az=200, el=6, center=at(rack_at, 0.0, 1.2, 0.0), size=4.8)),
    ]
    finish(pieces, name='fishing-hut', budget=max(BUDGET.values()), sunk=('pier',), closeups=CLOSE)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'FISHING_HUT AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
