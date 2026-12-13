"""
Destroços que boiam (fase 4, a Maré): cinco peças soltas no mesmo .glb, cada uma com a malha `<peça>` e a
colisão `<peça>_col` (uma caixa convexa só). O jogo move cada peça como um corpo cinemático: sobe e desce
com a maré e as ondas, inclina, deriva devagar e assenta no lodo quando a água baixa.

Convenção diferente das construções: a ORIGEM de cada peça fica na LINHA D'ÁGUA, no centro. O que está
abaixo de y = 0 é a parte submersa quando ela boia (o calado); o ponto mais baixo (o fundo) é onde ela
encosta no lodo. A caixa de colisão vai do fundo ao topo (na jangada, ao topo das tábuas; no caixote, ao
topo da tampa: o nó da corda passa um pouco), então o jogo pode medir as duas coisas por ela.

  flotsam-barrel  barril de saquê/água deitado, de aduelas com quatro aros de bambu, meio afundado
  flotsam-raft    jangadinha de quatro tábuas largas sobre três travessas, amarradas com corda de palha;
                  firme para a Nagi pular em cima (colisão = caixa plana do tamanho do topo, em +0,08)
  flotsam-crate   caixote de tábuas com cantoneiras, amarrado em cruz com corda e com a marca da casa
  flotsam-float   bóia de pesca de vidro verde numa rede de cordão, com a ponta da corda e um pedaço de
                  rede rasgada boiando ao lado
  flotsam-plank   tábua solta, quebrada numa ponta (com uma lasca), pregos tortos na outra

Madeira encharcada: a cor de vértice (`COLOR_0`) leva a oclusão assada E a faixa da água (o `tint` do
finish): escurece o que fica submerso, põe lodo e alga verde-oliva na linha d'água (a borda irregular sai
de um ruído de Perlin) e deixa úmido um palmo acima. As faces viradas para cima só ficam úmidas (a alga
pega nos lados e embaixo). As malhas de madeira são cortadas na horizontal nas bordas da faixa, para a cor
ter onde mudar. O vidro da bóia é o reboco branco pintado de verde na cor de vértice. No jogo, use a
variante do material com `vertexColors`.

A oclusão de cada peça é assada com o chão provisório encostado no fundo dela (a sombra de contato é a
do lodo, e o casco submerso não fica enterrado num chão em y = 0).

Rodar:  blender -b -P tools/blender/build-flotsam.py   (ou: npm run assets:build -- flotsam)
Gera:   assets-src/flotsam.blend, frontend/public/assets/models/flotsam.glb, docs/previews/flotsam.png,
        os closes docs/previews/flotsam-<peça>.png e docs/previews/flotsam-afloat.png (as cinco na água)
"""
import contextlib
import fcntl
import math
import os
import random
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib import preview  # noqa: E402
from lib.architecture import ROOT, Building, _bounds, finish  # noqa: E402
from lib.mesh import to_bl  # noqa: E402
from lib.textures import perlin2  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = {'flotsam-barrel': 500, 'flotsam-raft': 900, 'flotsam-crate': 500, 'flotsam-float': 500, 'flotsam-plank': 500}
BAND = (-0.06, 0.035)     # cortes horizontais nas bordas da faixa de lodo e alga
BOARDS = 8                # tábuas lado a lado numa repetição de arch-wood (o veio corre em v)

# ---------- medidas (y = 0 é a linha d'água) ----------
BARREL = dict(len=0.8, r_end=0.25, r_belly=0.275, axis_y=0.02)          # deitado, eixo em x
RAFT = dict(half_x=1.0, half_z=0.55, top=0.08, plank=0.05, bottom=-0.04)
CRATE = dict(half=0.3, bottom=-0.25, top=0.35)
FLOAT = dict(r=0.175, cy=0.11)                                          # bola de vidro
PLANK = dict(half_x=0.8, half_z=0.15, top=0.02, bottom=-0.04)


# =================== auxiliares ===================
def _mbs(b):
    return list(b.parts.values()) + list(b.detail.values())


@contextlib.contextmanager
def moved(b, fn):
    """Aplica `fn` aos vértices desenhados dentro do `with`."""
    before = {id(mb): len(mb.verts) for mb in _mbs(b)}
    yield
    for mb in _mbs(b):
        start = before.get(id(mb), 0)
        mb.verts[start:] = [fn(Vector(v)) for v in mb.verts[start:]]


def along(a, c):
    """Movimento rígido que leva a origem para `a` e o eixo y para a direção de `a` a `c`."""
    a, c = Vector(a), Vector(c)
    rot = UP.rotation_difference((c - a).normalized()).to_matrix()
    return lambda v: rot @ v + a


def revolve(b, mat, prof, n=10, hints=None, sharp=(), smooth=True, swap=False, turn=0.0):
    """Sólido de revolução em volta do eixo y local: `prof` = [(raio, y), ...] (como em build-village-props)."""
    segs = len(prof) - 1
    hints = hints or [(1.0, 0.0)] * segs
    step = 2 * math.pi / n
    rmax = max(r for r, _ in prof)
    circ = 2 * math.pi * rmax / n / T
    dist = [0.0]
    for (ra, ya), (rb, yb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(rb - ra, yb - ya))

    def P(k, j):
        r, y = prof[k]
        r = max(r, 1e-3)
        a = (j + turn) * step
        return Vector((r * math.sin(a), y, r * math.cos(a)))

    def uv(k, j):
        u, v = j * circ, dist[k] / T
        return (v, u) if swap else (u, v)

    def out_of(k, j):
        hr, hy = hints[k]
        mid = (P(k, j) + P(k, j + 1) + P(k + 1, j) + P(k + 1, j + 1)) / 4
        radial = Vector((mid.x, 0, mid.z))
        radial = radial.normalized() if radial.length > 1e-6 else Vector((0, 0, 1))
        return radial * hr + Vector((0, hy, 0)), mid

    cuts = [0] + sorted(k for k in sharp if 0 < k < segs) + [segs]
    for a0, a1 in zip(cuts, cuts[1:]):
        if smooth:
            rows = [[P(k, j) for j in range(n)] for k in range(a0, a1 + 1)]
            UV = [[uv(k, j) for j in range(n + 1)] for k in range(a0, a1 + 1)]
            out, mid = out_of(a0, 0)
            AD.grid(b, mat, rows, UV, smooth=True, closed=True, inside=mid - out * 0.05)
        else:
            for k in range(a0, a1):
                for j in range(n):
                    out, _ = out_of(k, j)
                    b.quad(mat, [P(k, j), P(k, j + 1), P(k + 1, j + 1), P(k + 1, j)],
                           [uv(k, j), uv(k, j + 1), uv(k + 1, j + 1), uv(k + 1, j)], out=out)


def disc(b, mat, r, y, n, up=1, turn=0.0):
    """Tampa plana de `n` lados no eixo y local, olhando para +y (`up` = 1) ou -y."""
    pts = [(r * math.sin((j + turn) * 2 * math.pi / n), y, r * math.cos((j + turn) * 2 * math.pi / n)) for j in range(n)]
    b.quad(mat, pts, [(0.5 + p[0] / T, 0.5 + p[2] / T) for p in pts], out=(0, up, 0))


def radius_at(prof, y):
    for (ra, ya), (rb, yb) in zip(prof, prof[1:]):
        if ya <= y <= yb:
            return ra + (rb - ra) * (y - ya) / (yb - ya)
    return prof[0][0] if y < prof[0][1] else prof[-1][0]


def band(b, mat, prof, y, w=0.02, d=0.016, n=10, turn=0.0):
    """Aro em volta de um perfil de revolução, na altura y: um rolo baixo de faces vivas."""
    r = radius_at(prof, y)
    revolve(b, mat, [(r - 0.003, y - w), (r + d, y), (r - 0.003, y + w)], n=n, swap=True, smooth=False,
            hints=[(1, -0.6), (1, 0.6)], turn=turn)


def strip(b, mat, pts, width, normal, two_sided=False):
    """Fita fina por uma polilinha (fio de rede), larga `width` na direção perpendicular a `normal`."""
    pts = [Vector(p) for p in pts]
    nrm = Vector(normal).normalized()
    run = 0.0
    for a, c in zip(pts, pts[1:]):
        side = (c - a).normalized().cross(nrm).normalized() * (width / 2)
        L = (c - a).length
        quad = [a - side, a + side, c + side, c - side]
        uvs = [(0.0, run / T), (width / T, run / T), (width / T, (run + L) / T), (0.0, (run + L) / T)]
        b.quad(mat, quad, uvs, out=nrm)
        if two_sided:
            b.quad(mat, quad, uvs, out=-nrm)
        run += L


def slab(b, mat, outline, y0, y1, tex):
    """
    Tábua recortada (contorno em planta [(x, z), ...]) de y0 a y1, comprida em x. O UV põe uma tábua só
    da textura (`tex`, de 0 a 7) na largura dela, com o veio ao longo de x.
    """
    mb = b.mb(mat)
    first = len(mb.faces)
    AD.extrude(b, mat, list(outline), (0, (y0 + y1) / 2, 0), (1, 0, 0), (0, 0, 1), y1 - y0)
    z0, z1 = min(z for _, z in outline), max(z for _, z in outline)
    for i in range(first, len(mb.faces)):
        P = [mb.verts[k] for k in mb.faces[i]]
        n = (P[1] - P[0]).cross(P[2] - P[0])
        uvs = []
        for p in P:
            across = (p.z - z0) / (z1 - z0)
            if abs(n.y) > 0.5 * n.length:                    # em cima e embaixo
                uvs.append(((tex + 0.08 + 0.84 * across) / BOARDS, p.x / T))
            elif abs(n.z) >= abs(n.x):                      # lados compridos
                uvs.append(((tex + 0.1) / BOARDS + (p.y - y0) / T, p.x / T))
            else:                                           # pontas (serradas ou lascadas)
                uvs.append(((tex + 0.08 + 0.84 * across) / BOARDS, (p.x + p.y - y0) / T))
        mb.uvs[i] = uvs


# =================== corte na faixa da água ===================
def slice_y(b, levels=BAND, mats=None, eps=1e-5):
    """
    Corta as faces da peça nos planos horizontais `levels` (só dos materiais `mats`, se dado): a cor da
    faixa da água muda nesses vértices. Vértices novos numa aresta são divididos entre as faces vizinhas
    (o liso continua liso). Só corta faces convexas: as tampas recortadas das tábuas, que não são,
    ficam na horizontal e nunca cruzam um plano.
    """
    for mat, mb in b.parts.items():
        if mats is not None and mat not in mats:
            continue
        faces, uvs, smooth = [], [], []
        cache = {}

        def cut(i, j, y):
            key = (min(i, j), max(i, j), y)
            if key not in cache:
                a, c = mb.verts[i], mb.verts[j]
                mb.verts.append(a.lerp(c, (y - a.y) / (c.y - a.y)))
                mb.weights.append({})
                cache[key] = len(mb.verts) - 1
            return cache[key]

        for f, uv, sm in zip(mb.faces, mb.uvs, mb.smooth):
            polys = [(list(f), [Vector((u, v, 0)) for u, v in uv])]
            for y in levels:
                out = []
                for idx, puv in polys:
                    s = [mb.verts[k].y - y for k in idx]
                    if all(x >= -eps for x in s) or all(x <= eps for x in s):
                        out.append((idx, puv))
                        continue
                    lo, hi = ([], []), ([], [])
                    for k in range(len(idx)):
                        k2 = (k + 1) % len(idx)
                        if s[k] <= eps:
                            lo[0].append(idx[k])
                            lo[1].append(puv[k])
                        if s[k] >= -eps:
                            hi[0].append(idx[k])
                            hi[1].append(puv[k])
                        if (s[k] < -eps and s[k2] > eps) or (s[k] > eps and s[k2] < -eps):
                            v = cut(idx[k], idx[k2], y)
                            w = puv[k].lerp(puv[k2], s[k] / (s[k] - s[k2]))
                            for side in (lo, hi):
                                side[0].append(v)
                                side[1].append(w)
                    out += [p for p in (lo, hi) if len(p[0]) >= 3]
                polys = out
            for idx, puv in polys:
                faces.append(tuple(idx))
                uvs.append([(p.x, p.y) for p in puv])
                smooth.append(sm)
        mb.faces, mb.uvs, mb.smooth = faces, uvs, smooth


# =================== barril ===================
def build_barrel():
    """Barril de aduelas deitado (eixo em x), boca e fundo rebaixados, quatro aros de bambu, meio afundado."""
    b = Building('flotsam-barrel')
    L, r0, rm, yc = BARREL['len'], BARREL['r_end'], BARREL['r_belly'], BARREL['axis_y']
    n = 10
    body = [(r0, 0.0), (rm - 0.01, 0.22 * L), (rm, 0.5 * L), (rm - 0.01, 0.78 * L), (r0, L)]
    lip, sink = 0.022, 0.03
    prof = [(r0 - lip, sink), (r0 - lip, 0.0)] + body + [(r0 - lip, L), (r0 - lip, L - sink)]
    hints = [(-1, 0), (0, -1)] + [(1, 0)] * (len(body) - 1) + [(0, 1), (-1, 0)]
    with moved(b, along((-L / 2, yc, 0), (L / 2, yc, 0))):
        revolve(b, S.WOOD, prof, n=n, hints=hints, sharp=(1, 2, 6, 7), smooth=False, swap=True, turn=0.5)
        disc(b, S.WOOD, r0 - lip, sink, n, up=-1, turn=0.5)
        disc(b, S.WOOD, r0 - lip, L - sink, n, turn=0.5)
        for f in (0.07, 0.24, 0.76, 0.93):
            band(b, S.BAMBOO, body, f * L, w=0.026, d=0.016, n=n, turn=0.5)
        # Travessa da tampa e a rolha do furo, na boca (+x)
        b.box(S.DARK, (-0.02, L - sink, -(r0 - lip) * 0.8), (0.02, L - sink + 0.014, (r0 - lip) * 0.8), faces='xXzZY')
        b.box(S.DARK, (0.09, L - sink, 0.06), (0.13, L - sink + 0.03, 0.1), faces='xXzZY')
    slice_y(b, mats=(S.WOOD,))
    # Colisão: a caixa que envolve o barril com os aros
    lo, hi = _bounds([b], [Vector()])
    b.col_box((-L / 2, lo.y, lo.z), (L / 2, hi.y, hi.z))
    return b


# =================== jangada ===================
def plank_outline(rng, x0, x1, z0, z1, broken=None):
    """Contorno de uma tábua em planta (x, z): pontas quase retas ou, em `broken` ('+x'/'-x'), lascadas."""
    def end(x, sgn, jag):
        if not jag:
            return [(x + sgn * rng.uniform(-0.01, 0.01), z) for z in ((z0, z1) if sgn > 0 else (z1, z0))]
        zs = [z0 + (z1 - z0) * k / 6 for k in range(7)]
        if sgn < 0:
            zs = zs[::-1]
        depth = [0.0, 0.07, 0.02, 0.12, 0.04, 0.09, 0.0]
        return [(x - sgn * dd, z) for dd, z in zip(depth, zs)]

    return end(x1, 1, broken == '+x') + end(x0, -1, broken == '-x')


def lash(b, xb, z_in, z_out, y_lo, y_hi, r=0.011, n=3):
    """
    Amarração da tábua de fora na travessa (eixo em z, centro em `xb`): a corda cruza a tábua na
    diagonal por cima, desce pela borda de fora, volta reta por baixo da travessa e sobe pela fresta.
    """
    s = 1 if z_out > z_in else -1
    mid = (z_in + z_out) / 2
    pts = [(xb - 0.045, y_hi, z_in + s * 0.015), (xb, y_hi + 0.004, mid), (xb + 0.045, y_hi, z_out - s * 0.015),
           (xb + 0.045, y_hi - 0.03, z_out + s * 0.006), (xb + 0.045, y_lo + 0.03, z_out + s * 0.006),
           (xb + 0.03, y_lo, z_out - s * 0.02), (xb, y_lo - 0.004, mid), (xb - 0.03, y_lo, z_in + s * 0.02),
           (xb - 0.045, y_lo + 0.03, z_in - s * 0.006), (xb - 0.045, y_hi - 0.03, z_in - s * 0.006),
           (xb - 0.045, y_hi, z_in + s * 0.015)]
    AD.rope(b, S.THATCH, pts, r, n=n, twist=3.0)


def build_raft():
    b = Building('flotsam-raft')
    rng = random.Random(41)
    hx, hz, top, th, bot = RAFT['half_x'], RAFT['half_z'], RAFT['top'], RAFT['plank'], RAFT['bottom']
    gap = 0.012
    w = (2 * hz - 3 * gap) / 4
    under = top - th                         # face de baixo das tábuas = topo das travessas
    # Quatro tábuas largas ao longo de x; a segunda quebrada numa ponta, a última lascada na outra
    ends = [(-0.99, 0.985, None), (-0.97, 1.0, '+x'), (-1.0, 0.97, None), (-0.93, 0.99, '-x')]
    for k, (x0, x1, broken) in enumerate(ends):
        z0 = -hz + k * (w + gap)
        y1 = top - (0.0, 0.004, 0.002, 0.006)[k]
        slab(b, S.WOOD, plank_outline(rng, x0, x1, z0, z0 + w, broken), under, y1, tex=(1, 4, 6, 2)[k])
    # Três travessas por baixo, cada uma com uma amarração em cada ponta, presa na tábua de fora
    for x in (-0.72, 0.02, 0.74):
        b.box(S.DARK, (x - 0.06, bot, -hz + 0.02), (x + 0.06, under, hz - 0.02), along='z', faces='xXyzZ')
        for s in (1, -1):
            lash(b, x, s * (hz - w), s * hz, bot - 0.004, top + 0.006)
        # Cabeças dos pregos nas tábuas do meio
        for k in (1, 2):
            z = -hz + k * (w + gap) + w / 2 + rng.uniform(-0.05, 0.05)
            b.box(S.BRONZE, (x - 0.012, top - 0.004, z - 0.012), (x + 0.012, top + 0.002, z + 0.012), faces='Y')
    # Ponta de corda solta, caindo pela borda e boiando
    AD.rope(b, S.THATCH, [(0.82, top + 0.008, hz - 0.12), (0.9, top + 0.006, hz + 0.02), (0.96, -0.01, hz + 0.1),
                          (1.08, -0.025, hz + 0.18), (1.22, -0.03, hz + 0.16)], 0.012, n=4, twist=3.0)
    slice_y(b, mats=(S.WOOD, S.DARK))
    # Colisão: caixa plana do tamanho do topo, do fundo (cordas por baixo das travessas) ao topo das tábuas
    lo, _ = _bounds([b], [Vector()])
    b.col_box((-hx, lo.y, -hz), (hx, top, hz))
    return b


# =================== caixote ===================
def wrap_loop(b, axis, at, half, y0, y1, r=0.013, out=0.012, round_=0.03):
    """Volta de corda em volta do caixote, num plano vertical (eixo `axis` = 'x' ou 'z' fixo em `at`)."""
    h = half + out
    lo, hi = y0 - out, y1 + out
    corners = [(-h, hi), (h, hi), (h, lo), (-h, lo)]
    pts = []
    for (u, y), (u2, y2) in zip(corners, corners[1:] + corners[:1]):
        d = Vector((u2 - u, y2 - y, 0)).normalized()
        pts.append((u + d.x * round_, y + d.y * round_))
        pts.append((u2 - d.x * round_, y2 - d.y * round_))
    pts.append(pts[0])
    AD.rope(b, S.THATCH, [(at, y, u) if axis == 'x' else (u, y, at) for u, y in pts], r, n=4, twist=3.0)


def mark(b, z, y):
    """Marca da casa pintada (inventada): um círculo com uma flecha para cima, no lado +z."""
    def bar(pa, pb, wid):
        pa, pb = Vector(pa), Vector(pb)
        d = (pb - pa).normalized()
        n_ = Vector((-d.y, d.x, 0)) * wid
        b.quad(S.DARK, [pa - n_, pb - n_, pb + n_, pa + n_], out=(0, 0, 1))

    with moved(b, lambda v: v + Vector((0, y, z))):
        ring_pts = [(0.075 * math.sin(2 * math.pi * j / 10), 0.075 * math.cos(2 * math.pi * j / 10), 0) for j in range(11)]
        for pa, pb in zip(ring_pts, ring_pts[1:]):
            bar(pa, pb, 0.009)
        for pa, pb in (((0, -0.05, 0), (0, 0.05, 0)), ((0, 0.05, 0), (-0.035, 0.015, 0)), ((0, 0.05, 0), (0.035, 0.015, 0))):
            bar(pa, pb, 0.01)


def build_crate():
    b = Building('flotsam-crate')
    h, y0, y1 = CRATE['half'], CRATE['bottom'], CRATE['top']
    c = h - 0.02           # o corpo fica 2 cm para dentro das cantoneiras
    lid = y1 - 0.025
    # Corpo de tábuas deitadas e o fundo; o escuro de dentro aparece na fresta da tampa quebrada
    b.box(S.WOOD, (-c, y0 + 0.01, -c), (c, lid, c), along='x', faces='xXyzZ')
    b.box(S.DARK, (-c, lid - 0.002, -c), (c, lid, c), faces='Y')
    # Cantoneiras em pé nos quatro cantos e ripas em cima e embaixo de cada lado
    for sx in (1, -1):
        for sz in (1, -1):
            b.box(S.DARK, (sx * h, y0, sz * h), (sx * (h - 0.06), lid, sz * (h - 0.06)),
                  faces=('X' if sx > 0 else 'x') + ('Z' if sz > 0 else 'z') + 'y')
    for ya, yb in ((y0, y0 + 0.06), (lid - 0.06, lid)):
        b.box(S.DARK, (-h + 0.06, ya, c), (h - 0.06, yb, h), along='x', faces='yYZ')
        b.box(S.DARK, (-h + 0.06, ya, -h), (h - 0.06, yb, -c), along='x', faces='yYz')
        b.box(S.DARK, (c, ya, -h + 0.06), (h, yb, h - 0.06), along='z', faces='yYX')
        b.box(S.DARK, (-h, ya, -h + 0.06), (-c, yb, h - 0.06), along='z', faces='yYx')
    # Tampa de três tábuas com frestas; a do meio quebrada na ponta
    w = (2 * h - 2 * 0.015) / 3
    rng = random.Random(3)
    for k in range(3):
        z0 = -h + k * (w + 0.015)
        x1 = h if k != 1 else h - 0.13
        out = plank_outline(rng, -h, x1, z0, z0 + w, broken='+x' if k == 1 else None)
        slab(b, S.WOOD, out, lid, y1, tex=(3, 5, 0)[k])
    mark(b, c + 0.002, 0.15)
    # Corda em cruz: uma volta em x, uma em z, e o nó em cima, no cruzamento
    wrap_loop(b, 'x', 0.06, h, y0, y1)
    wrap_loop(b, 'z', -0.05, h, y0, y1)
    with moved(b, lambda v: v + Vector((0.06, y1 + 0.02, -0.05))):
        revolve(b, S.THATCH, [(0.005, -0.02), (0.035, -0.005), (0.03, 0.015), (0.005, 0.025)], n=6, smooth=True)
    AD.rope(b, S.THATCH, [(0.09, y1 + 0.02, -0.03), (0.15, y1 + 0.018, 0.06), (0.2, y1 + 0.014, 0.1)], 0.01, n=3)
    slice_y(b, mats=(S.WOOD, S.DARK))
    # Colisão: a caixa do caixote, do fundo (a corda por baixo) ao topo da tampa
    lo, _ = _bounds([b], [Vector()])
    b.col_box((-h, lo.y, -h), (h, y1, h))
    return b


# =================== bóia de vidro ===================
def sphere_pt(r, lat, lon, cy):
    return Vector((r * math.cos(lat) * math.sin(lon), cy + r * math.sin(lat), r * math.cos(lat) * math.cos(lon)))


def build_float():
    b = Building('flotsam-float')
    rng = random.Random(9)
    R, cy = FLOAT['r'], FLOAT['cy']
    n = 10
    lats = [math.radians(a) for a in (-78, -52, -26, 0, 26, 52, 78)]
    # Bola de vidro lisa, com o "botão" do sopro em cima (o verde vem da cor de vértice)
    P = [[sphere_pt(R, la, 2 * math.pi * j / n, cy) for j in range(n)] for la in lats]
    UV = [[(j / n * 0.5, 0.5 + la / math.pi * 0.5) for j in range(n + 1)] for la in lats]
    AD.grid(b, S.PLASTER, P, UV, smooth=True, closed=True, inside=(0, cy, 0))
    for row, up in ((P[0], -1), (P[-1], 1)):
        b.quad(S.PLASTER, row, [(0.5 + p.x / T, 0.5 + p.z / T) for p in row], out=(0, up, 0))
    AD.lathe(b, S.PLASTER, 0.0, 0.0, [(0.03, cy + R * 0.97), (0.028, cy + R + 0.012), (0.0, cy + R + 0.016)], n=6,
             smooth=True)
    # Rede de cordão em losango: duas famílias de fios em espiral, da volta de baixo à de cima
    Rn = R + 0.004
    for fam in (1, -1):
        for k in range(5):
            lon0 = 2 * math.pi * k / 5
            pts = []
            for i in range(6):
                la = math.radians(-66 + 132 * i / 5)
                pts.append(sphere_pt(Rn, la, lon0 + fam * (la + math.radians(66)) * 0.75, cy))
            for p, q in zip(pts, pts[1:]):
                nrm = ((p + q) / 2 - Vector((0, cy, 0))).normalized()
                strip(b, S.DARK, [p, q], 0.013, nrm)
    for la in (66, -66):    # voltas de cima e de baixo, onde os fios se juntam
        y = cy + Rn * math.sin(math.radians(la))
        rr = Rn * math.cos(math.radians(la))
        AD.rope(b, S.DARK, [(rr * math.sin(2 * math.pi * j / 6), y, rr * math.cos(2 * math.pi * j / 6)) for j in range(7)],
                0.008, n=3)
    # Ponta da corda que prendia a bóia, saindo da volta de baixo e boiando para o lado (+x)
    yb = cy - R
    tail = [(0.05, yb + 0.03, 0.02), (0.12, yb + 0.012, 0.04), (0.22, yb + 0.008, 0.02), (0.33, yb + 0.01, -0.03),
            (0.44, yb + 0.012, -0.05)]
    AD.rope(b, S.THATCH, tail, 0.009, n=4, twist=3.0)
    # Pedaço de rede de pesca rasgada, preso na corda e boiando rente à água
    yn = yb + 0.012
    for fam in (1, -1):
        for k in range(4):
            u0 = 0.14 + 0.07 * k
            pts = []
            for i in range(4):
                t = i / 3
                pts.append((u0 + fam * 0.07 * (t - 0.5) + 0.05 * t + rng.uniform(-0.008, 0.008),
                            yn + rng.uniform(-0.004, 0.002), -0.01 - 0.26 * t))
            strip(b, S.DARK, pts, 0.01, (0, 1, 0))
    # Colisão: a caixa da bola (a corda e a rede são moles)
    b.col_box((-R, yb, -R), (R, cy + R + 0.016, R))
    return b


# =================== tábua solta ===================
def build_plank():
    b = Building('flotsam-plank')
    hx, hz, top, bot = PLANK['half_x'], PLANK['half_z'], PLANK['top'], PLANK['bottom']
    # Contorno em planta: ponta serrada em -x, ponta quebrada em lascas em +x
    outline = [(-hx, -hz), (0.5, -hz), (0.62, -0.13), (0.57, -0.09), (0.7, -0.07), (0.66, -0.03), (hx, -0.01),
               (0.73, 0.03), (0.76, 0.06), (0.66, 0.08), (0.64, 0.115), (0.56, hz), (-hx, hz)]

    def warp(v):   # leve empeno: a tábua torce em volta do eixo x e abaula no meio
        a = 0.03 * v.x
        return Vector((v.x, v.y * math.cos(a) + v.z * math.sin(a) + 0.005 * (1 - (v.x / hx) ** 2),
                       v.z * math.cos(a) - v.y * math.sin(a)))

    with moved(b, warp):
        slab(b, S.WOOD, outline, bot, top, tex=3)
        # Lasca que se soltou da ponta quebrada, levantada
        sliver = [(0.3, 0.115), (0.62, 0.125), (0.86, 0.14), (0.62, 0.15), (0.3, 0.15)]
        with moved(b, lambda v: Vector((v.x, v.y + max(0.0, v.x - 0.32) * 0.09, v.z))):
            slab(b, S.WOOD, sliver, top - 0.012, top + 0.004, tex=3)
        # Dois pregos tortos na ponta serrada e o furo do terceiro
        for z, bend in ((-0.08, (0.03, 0.0, 0.02)), (0.07, (-0.01, 0.0, -0.035))):
            p = Vector((-hx + 0.05, top, z))
            q = p + Vector((0, 0.045, 0))
            b.beam(S.BRONZE, p, q, 0.009, 0.009, bottom=False)
            b.beam(S.BRONZE, q, q + Vector(bend), 0.009, 0.009)
            b.box(S.BRONZE, (p.x - 0.012, top, z - 0.012), (p.x + 0.012, top + 0.003, z + 0.012), faces='xXzZY')
        b.box(S.DARK, (-hx + 0.04, top, -0.008), (-hx + 0.056, top + 0.001, 0.008), faces='Y')
    slice_y(b, mats=(S.WOOD,))
    # Colisão: a caixa da tábua empenada (os pregos e a ponta da lasca passam um pouco)
    lo, _ = _bounds([b], [Vector()])
    b.col_box((-hx, lo.y, -hz), (hx, top + 0.01, hz))
    return b


# =================== cor de vértice: faixa da água e vidro ===================
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def noise3(P, scale, seed=0):
    """Perlin no espaço (média de três planos, como lib/item.noise3), saída ~[-1, 1]."""
    x, y, z = P[:, 0] * scale, P[:, 1] * scale, P[:, 2] * scale
    return (perlin2(x, y + 31.7, seed=seed) + perlin2(y + 11.3, z, seed=seed + 1) + perlin2(z + 5.1, x + 17.9, seed=seed + 2)) / 1.5


def fbm3(P, scale, octaves=3, seed=0):
    total, amp, norm, f = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        total = total + amp * noise3(P, scale * f, seed + o * 7)
        norm += amp
        amp *= 0.5
        f *= 2.0
    return total / norm


def mix(a, c, t):
    return a + (c - a) * t[:, None]


DAMP = np.array([0.72, 0.68, 0.6])         # um palmo acima da água: madeira molhada
ALGAE = np.array([0.56, 0.86, 0.3])        # lodo e alga na linha d'água (verde-oliva)
SLIME = np.array([0.36, 0.52, 0.2])       # manchas mais escuras de lodo
WET = np.array([0.48, 0.5, 0.45])         # submerso: escuro e frio
DEEP = np.array([0.34, 0.38, 0.35])        # o fundo
GLASS = np.array([0.4, 0.82, 0.52])        # vidro verde da bóia (sobre o reboco branco)


def water_tint(P, up, seed):
    """
    Cor da faixa da água por vértice (P no espaço da peça, y = 0 na linha d'água; `up` = componente y da
    normal da face). Faces viradas para cima só ficam úmidas: a alga pega nos lados e embaixo.
    """
    n = fbm3(P, 9.0, seed=seed)
    d = P[:, 1] - 0.022 * n                                  # a linha d'água fica irregular
    col = np.ones((len(P), 3))
    col = mix(col, DAMP, smoothstep(0.16, 0.03, d))
    alg = smoothstep(0.055, 0.015, d) * smoothstep(-0.14, -0.05, d) * np.where(up > 0.6, 0.15, 1.0)
    spots = np.clip(0.5 + 0.9 * fbm3(P, 16.0, seed=seed + 3), 0, 1)
    col = mix(col, mix(np.tile(ALGAE, (len(P), 1)), SLIME, spots), alg)
    col = mix(col, WET, smoothstep(-0.05, -0.1, d) * (1 - alg * 0.5))
    col = mix(col, DEEP, smoothstep(-0.12, -0.3, d))
    return col


def make_tint(pieces):
    """A função `tint` do finish (peça, material, ponto, normal) -> cor, com memória por canto."""
    seeds = {b.name: 13 * i + 1 for i, b in enumerate(pieces)}
    memo = {}

    def tint(piece, mat, p, nrm, *_):   # (o finish também passa o centro da face; não uso)
        key = (piece, mat, round(p.x, 4), round(p.y, 4), round(p.z, 4), round(nrm.y, 2))
        if key not in memo:
            P = np.array([[p.x, p.y, p.z]])
            c = water_tint(P, np.array([nrm.y]), seeds.get(piece, 0))[0]
            if mat == S.PLASTER:   # vidro: a faixa da água vale pela metade
                c = GLASS * (0.92 + 0.08 * fbm3(P, 6.0, seed=5)[0]) * (0.55 + 0.45 * c)
            memo[key] = tuple(float(v) for v in np.clip(c, 0, 1))
        return memo[key]

    return tint


def ao_ground(pieces, margin=0.5):
    """Chão provisório da oclusão de cada peça, encostado no fundo dela."""
    out = {}
    for b in pieces:
        lo, hi = _bounds([b], [Vector()])
        out[b.name] = [(lo.x - margin, lo.z - margin, hi.x + margin, hi.z + margin, lo.y - 0.01)]
    return out


# =================== prévia na água ===================
def layout_offsets(pieces, cols, gap):
    """Onde o finish põe cada peça na prévia, relativo à primeira (o mesmo cálculo dele)."""
    offs, x, z, row_depth = [], 0.0, 0.0, 0.0
    for i, b in enumerate(pieces):
        lo, hi = _bounds([b], [Vector()])
        if i and i % cols == 0:
            x, z, row_depth = 0.0, z - row_depth - gap, 0.0
        offs.append(Vector((x - lo.x, 0, z - hi.z)))
        x += hi.x - lo.x + gap
        row_depth = max(row_depth, hi.z - lo.z)
    return [o - offs[0] for o in offs]


def render_afloat(pieces, offsets):
    """Depois do finish (a cena continua montada): cada peça boiando numa água opaca, para ver o bordo livre."""
    origin = Vector(bpy.data.objects[pieces[0].name].location)   # a primeira peça, na prévia
    water = bpy.data.meshes.new('water')
    s = 40.0
    water.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    w_obj = bpy.data.objects.new('water', water)
    w_obj.data.materials.append(preview.flat_material('water', (0.09, 0.2, 0.22)))
    bpy.context.scene.collection.objects.link(w_obj)
    hide = [o for o in bpy.data.objects if o.name.endswith('_col') or o.name == 'scale-figure']
    tiles = []
    for b, off in zip(pieces, offsets):
        lo, hi = _bounds([b], [Vector()])
        c = Vector(to_bl(((lo.x + hi.x) / 2 + off.x, 0.05, (lo.z + hi.z) / 2 + off.z))) + origin
        tiles.append(dict(az=30, el=18, size=max(hi.x - lo.x, hi.z - lo.z) * 1.2 + 0.4, center=c, hide=hide))
    png = os.path.join(ROOT, 'docs', 'previews', 'flotsam-afloat.png')
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview.render_grid(png, tiles, cols=5, res=(420, 360))
    bpy.data.objects.remove(w_obj)


CLOSE = [
    ('flotsam-barrel', 'barrel', dict(az=30, el=22, center=(0.0, 0.0, 0.0), size=1.2)),
    ('flotsam-barrel', 'barrel-side', dict(az=0, el=3, center=(0.0, 0.0, 0.0), size=1.1)),
    ('flotsam-raft', 'raft', dict(az=30, el=30, center=(0.0, 0.0, 0.0), size=2.6)),
    ('flotsam-raft', 'raft-under', dict(az=200, el=-30, center=(0.0, 0.0, 0.0), size=2.6)),
    ('flotsam-crate', 'crate', dict(az=35, el=22, center=(0.0, 0.05, 0.0), size=1.0)),
    ('flotsam-float', 'float', dict(az=30, el=24, center=(0.12, 0.05, -0.05), size=0.8)),
    ('flotsam-plank', 'plank', dict(az=25, el=28, center=(0.0, 0.0, 0.0), size=1.9)),
]

if __name__ == '__main__':
    pieces = [build_barrel(), build_raft(), build_crate(), build_float(), build_plank()]
    COLS, GAP = 3, 1.2
    offs = layout_offsets(pieces, COLS, GAP)
    rel = dict(zip([p.name for p in pieces], offs))
    closeups = [(label, dict(shot, center=tuple(rel[name] + Vector(shot['center'])))) for name, label, shot in CLOSE]
    finish(pieces, name='flotsam', budget=max(BUDGET.values()), cols=COLS, gap=GAP, closeups=closeups,
           sunk=[p.name for p in pieces], lod_preview=False, ao_ground=ao_ground(pieces), tint=make_tint(pieces))
    render_afloat(pieces, offs)
    for p in pieces:
        lo, hi = _bounds([p], [Vector()])
        clo = Vector([min(v[k] for v in p.col.verts) for k in range(3)])
        chi = Vector([max(v[k] for v in p.col.verts) for k in range(3)])
        half = (chi - clo) / 2
        print(f'FLOTSAM peca={p.name} triangulos={p.triangles} tamanho={hi.x - lo.x:.3f}x{hi.y - lo.y:.3f}x{hi.z - lo.z:.3f} '
              f'calado={-lo.y:.3f} topo={hi.y:.3f} fundo={lo.y:.3f} col_y=({clo.y:.3f}, {chi.y:.3f}) '
              f'col_centro=({(clo.x + chi.x) / 2:.3f}, {(clo.y + chi.y) / 2:.3f}, {(clo.z + chi.z) / 2:.3f}) '
              f'col_meia=({half.x:.3f}, {half.y:.3f}, {half.z:.3f})')
        if p.triangles > BUDGET[p.name]:
            print(f'FLOTSAM AVISO peca={p.name} passou do orcamento: {p.triangles} > {BUDGET[p.name]} triangulos')
