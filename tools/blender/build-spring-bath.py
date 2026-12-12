"""
Banho ao ar livre de Homura (rotenburo): o tanque raso de pedra de lava na beira da fonte termal,
fechado por uma cerca alta de bambu na frente e na direita, com a casinha de trocar roupa ao lado.

  spring-bath  tanque de 4 x 3 m de borda irregular: pedras de lava (S.BASALT) de topo chato,
               desencontradas, de cantos arredondados para dentro, assentadas sobre um miolo de
               pedra; o fundo é uma laje lisa de pedra (S.GRANITE) e as faces de dentro da borda,
               molhadas, saem do bloco mais escuro da textura. Não há água modelada.
               À esquerda, a casinha de trocar roupa (datsuijo) de 2,5 x 3 m sobre um soco de pedra
               de lava: tábuas escuras embaixo, barro em cima, madeiramento escuro, porta de tábuas
               com noren virada para o tanque, janela de treliça na frente e telhado de lasca de
               duas águas. A cerca de bambu fecha a frente (+z) e a direita (+x): na direita ela
               é a própria parede do tanque (o soco de pedra desce até o fundo) e na frente deixa a
               passagem de 1,1 m entre a ponta dela e a casinha. Um telheiro de uma água, de lasca,
               cobre a metade direita do tanque: encostado na cerca (os pilares altos ficam dentro
               dela) e apoiado do outro lado em dois pilares que pisam no fundo do tanque. Da cerca
               sai a bica de bambu (kakehi) que traz a água da fonte. Um banco de tábua com baldes
               (oke) encostado na cerca da frente, a lanterna de pedra pequena no canto e um
               caminho de lajes da passagem até a porta da casinha.

Jogo: a Nagi entra pela passagem (1,1 m de largura, beiral da casinha a 2,4 m), anda pelo chão de
dentro, sobe na borda (degrau de 0,34 m), anda nela pela frente, pela esquerda e pelos fundos,
desce no tanque (o fundo é o chão, 0,34 m abaixo da borda) e sai do mesmo jeito. Por baixo do
telheiro ela passa em pé na borda (a aba de colisão começa a 2,5 m do chão). A cerca segura nos
dois lados. Ela se pendura no beiral da casinha (aba a ~2,8 m do chão), sobe e anda até a cumeeira.
O telheiro tem aba no beiral e rampa até a cerca (dá para subir nele de dentro do tanque).
A colisão (160 triângulos) é: a casinha (corpo e telhado), três caixas da borda, duas da cerca,
os dois pilares do tanque, o telheiro (aba e rampa), a lanterna e o banco.

Rodar:  blender -b -P tools/blender/build-spring-bath.py   (ou: npm run assets:build -- spring-bath)
Gera:   assets-src/spring-bath.blend, frontend/public/assets/models/spring-bath.glb,
        docs/previews/spring-bath.png (e os closes spring-bath-*.png)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish, spaced  # noqa: E402
from lib.mesh import in_rect  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = 8000

# ---------- tanque ----------
TX0, TX1, TZ0, TZ1 = 0.0, 4.0, -2.5, 0.5   # vão do tanque (a colisão da borda contorna este retângulo)
RIM_W = 0.75                                # largura da borda de pedra
RIM_Y = 0.34                                # topo da borda: degrau que a Nagi sobe andando (até 0,38)
BED_Y = 0.03                                # topo da laje do fundo (o fundo é o chão)
CORNER_R = 0.7                              # raio da curva da linha do meio da borda nos cantos
OUTER_R = 0.6                               # raio dos dois cantos de fora (a colisão ali sobra uns 15 cm)
XO0, ZO0, ZO1 = TX0 - RIM_W, TZ0 - RIM_W, TZ1 + RIM_W   # contorno de fora da borda
# Retângulos sem junta da textura de pedra de lava (u0, v0, u1, v1): um bloco médio para o topo e
# as faces de fora, e o bloco mais escuro para as faces molhadas, viradas para dentro do tanque
BLOCK = (0.49, 0.22, 0.82, 0.51)
WET = (0.205, 0.22, 0.39, 0.51)
BLOCK_M = ((BLOCK[2] - BLOCK[0]) * T, (BLOCK[3] - BLOCK[1]) * T)
WET_M = ((WET[2] - WET[0]) * T, (WET[3] - WET[1]) * T)

# ---------- cerca ----------
FENCE_H = 2.4                               # topo da cerca
RF_X0, RF_X1 = TX1, TX1 + 0.2               # cerca da direita (colisão): a face de dentro é a parede do tanque
RF_Z0 = -3.4                                # ponta de trás da cerca da direita
FF_Z0, FF_Z1 = 2.92, 3.08                   # cerca da frente (colisão)
GAP_X0, GAP_X1 = -1.5, -0.4                 # passagem: da colisão da casinha à ponta da cerca

# ---------- casinha de trocar roupa ----------
HX0, HX1, HZ0, HZ1 = -4.0, -1.6, 0.1, 2.98  # paredes
HC = ((HX0 + HX1) / 2, (HZ0 + HZ1) / 2)
H_FOOT = 0.36                               # soco de pedra (o piso de dentro)
H_PLATE = 2.72                              # topo das paredes: a aba do beiral fica a ~2,8 m do chão
H_SKIRT = 1.25                              # topo das tábuas escuras (daí para cima, barro)
H_DOOR = 2.12                               # verga da porta
H_ROOF = dict(overhang=0.55, verge=0.35, sag=0.0, lift=0.15)

# ---------- telheiro ----------
SH_X0, SH_X1 = 1.35, TX1 + 0.45            # beiral baixo (sobre o tanque) e alto (além da cerca)
SH_Z0, SH_Z1 = -3.0, 1.0
SH_LOW = 2.85                               # topo do telhado no beiral baixo
SH_PITCH = math.radians(14)
SH_TH = 0.12
SH_LIP = 0.9
SH_POST_X = 1.75                            # pilares de dentro do tanque
SH_POST_ZS = (-2.15, 0.15)
SH_HIGH_X = (RF_X0 + RF_X1) / 2             # pilares altos, dentro da cerca

# ---------- coisas ----------
LANTERN = (3.55, 2.42)
BENCH = (0.6, 2.2, 2.52, 2.9)               # x0, x1, z0, z1
BENCH_Y = 0.42

RNG = random.Random(20261212)


def jit(a):
    return RNG.uniform(-a, a)


# =================== pedras da borda ===================
def rounded_path(pts, r, step=0.04):
    """Polilinha de cantos retos com os cantos arredondados (raio r): [(s, ponto, tangente)]."""
    P = [Vector((x, 0, z)) for x, z in pts]
    out = []

    def add(p, t):
        s = out[-1][0] + (p - out[-1][1]).length if out else 0.0
        out.append((s, p, t))

    for i in range(len(P) - 1):
        a, c = P[i], P[i + 1]
        d = (c - a).normalized()
        a2 = a + d * (r if i > 0 else 0.0)
        c2 = c - d * (r if i + 1 < len(P) - 1 else 0.0)
        n = max(1, math.ceil((c2 - a2).length / step))
        for k in range(n + 1):
            add(a2.lerp(c2, k / n), d)
        if i + 1 < len(P) - 1:     # arco do canto
            d2 = (P[i + 2] - c).normalized()
            center = c - d * r + d2 * r
            v0, v1 = (c - d * r) - center, (c + d2 * r) - center
            m = 8
            for k in range(1, m):
                f = k / m * math.pi / 2
                p = center + v0 * math.cos(f) + v1 * math.sin(f)
                t = (-v0 * math.sin(f) + v1 * math.cos(f)).normalized()
                add(p, t)
    return out


def path_at(path, s):
    """Ponto e tangente da linha da borda na distância s."""
    for (s0, p0, t0), (s1, p1, t1) in zip(path, path[1:]):
        if s <= s1:
            f = 0.0 if s1 - s0 < 1e-9 else max(0.0, (s - s0) / (s1 - s0))
            return p0.lerp(p1, f), t0.lerp(t1, f).normalized()
    return path[-1][1], path[-1][2]


def inward(t):
    """Normal para dentro do tanque (a linha da borda contorna o tanque com ele à esquerda)."""
    return Vector((t.z, 0, -t.x))


def outer_inside(x, z):
    """Dentro do contorno de fora da borda: o retângulo da colisão com os dois cantos de fora arredondados."""
    if x < XO0 - 1e-9 or z < ZO0 - 1e-9 or z > ZO1 + 1e-9:
        return False
    cx = XO0 + OUTER_R
    for cz, sgn in ((ZO0 + OUTER_R, -1), (ZO1 - OUTER_R, 1)):
        if x < cx and (z - cz) * sgn > 0:
            return (x - cx) ** 2 + (z - cz) ** 2 <= OUTER_R ** 2
    return True


def to_outer(p, d):
    """Do ponto p, na direção d (para fora), até o contorno de fora da borda."""
    lo, hi = 0.0, 2.0
    for _ in range(30):
        m = (lo + hi) / 2
        q = p + d * m
        if outer_inside(q.x, q.z):
            lo = m
        else:
            hi = m
    return p + d * lo


def tri(u):
    """Onda triangular de 0 a 1 (espelha a textura em vez de repetir: nunca cruza uma junta)."""
    u = u % 2.0
    return u if u <= 1.0 else 2.0 - u


def stone(b, ring, top, n_in, y_bot=-0.05, bevel=0.055):
    """
    Uma pedra de topo chato com a planta `ring` [(x, z), ...] (convexa, sentido qualquer): lados
    em dois anéis (pé um pouco mais largo, quina de cima chanfrada) e o topo. As faces viradas para
    `n_in` (para dentro do tanque) usam o bloco escuro da textura, as outras o bloco médio.
    """
    c = sum((Vector((x, 0, z)) for x, z in ring), Vector()) / len(ring)
    P = [Vector((x, 0, z)) for x, z in ring]

    def ring_at(scale_out, y):
        return [c + (p - c) * scale_out + UP * y for p in P]

    r0 = [c + (p - c) + (p - c).normalized() * 0.02 + UP * y_bot for p in P]
    r1 = ring_at(1.0, top - bevel)
    r2 = [c + (p - c) - (p - c).normalized() * bevel * 0.8 + UP * top for p in P]
    n = len(P)
    off = RNG.random()
    for lo, hi in ((r0, r1), (r1, r2)):
        for i in range(n):
            j = (i + 1) % n
            pts = [lo[i], lo[j], hi[j], hi[i]]
            edge = pts[1] - pts[0]
            out = edge.cross(UP)
            mid = (pts[0] + pts[1]) / 2
            if out.dot(mid - c) < 0:
                out = -out
            wet = out.normalized().dot(n_in) > 0.5
            rect, (mw, mh) = (WET, WET_M) if wet else (BLOCK, BLOCK_M)
            span = min(1.0, edge.length / mw)   # pedra mais longa que o bloco: estica um pouco
            ua = tri(off + i * 0.37) * (1 - span)
            ub = ua + span
            va, vb = [min(1.0, max(0.0, (p.y - y_bot) / mh)) for p in (pts[0], pts[3])]
            vc = min(1.0, max(0.0, (pts[2].y - y_bot) / mh))
            uvs = [in_rect(rect, ua, va), in_rect(rect, ub, va), in_rect(rect, ub, vc), in_rect(rect, ua, vb)]
            b.quad(S.BASALT, pts, uvs, out=out)
    # topo: projeção plana no bloco médio
    t = (P[1] - P[0]).normalized()
    s = UP.cross(t)
    uvs = []
    for p in r2:
        q = p - c
        u = 0.5 + q.dot(t) / BLOCK_M[0] * 0.9
        v = 0.5 + q.dot(s) / BLOCK_M[1] * 0.9
        uvs.append(in_rect(BLOCK, min(0.98, max(0.02, u)), min(0.98, max(0.02, v))))
    b.quad(S.BASALT, r2, uvs, out=(0, 1, 0))


def chamfered(pts, cut=0.06):
    """Corta as quinas de um polígono convexo (cada quina vira duas, a `cut` dela nos dois lados)."""
    out = []
    n = len(pts)
    for i in range(n):
        p = Vector(pts[i])
        a = Vector(pts[i - 1])
        c = Vector(pts[(i + 1) % n])
        la, lc = (a - p).length, (c - p).length
        out.append(p + (a - p) * min(0.4, cut / max(la, 1e-6)))
        out.append(p + (c - p) * min(0.4, cut / max(lc, 1e-6)))
    return [(q.x, q.y) for q in out]


def rim(b):
    """
    A borda: pedras desencontradas ao longo de um U (fundos, esquerda, frente) que termina na cerca;
    nos cantos de dentro elas fazem a curva (o tanque fica de cantos redondos). Por baixo, um miolo
    de pedra que aparece nas frestas. Colisão: três caixas, com topo em RIM_Y.
    """
    c = RIM_W / 2
    path = rounded_path([(TX1, TZ0 - c), (TX0 - c, TZ0 - c), (TX0 - c, TZ1 + c), (TX1, TZ1 + c)], CORNER_R)
    total = path[-1][0]
    s = 0.0
    cuts = []
    while s < total - 0.05:
        L = RNG.uniform(0.42, 0.82)
        if total - (s + L) < 0.35:
            L = total - s
        cuts.append((s, s + L))
        s += L
    gap = 0.025
    for i, (s0, s1) in enumerate(cuts):
        a = s0 + (gap if i else 0.0)
        e = s1 - (gap if i < len(cuts) - 1 else 0.0)
        plan_in, plan_out = [], []
        for k, sk in enumerate((a, (a + e) / 2, e)):
            p, t = path_at(path, sk)
            n = inward(t)
            inner = p + n * (c + RNG.uniform(-0.015, 0.05))
            outer = to_outer(p, -n) - n * RNG.uniform(-0.04, 0.07)
            if (k == 0 and i == 0) or (k == 2 and i == len(cuts) - 1):  # rente à cerca
                inner.x = outer.x = min(inner.x, TX1)
            plan_in.append(inner)
            plan_out.append(outer)
        _, tm = path_at(path, (a + e) / 2)
        n_in = inward(tm)
        top = RIM_Y + RNG.uniform(-0.028, 0.02)
        if RNG.random() < 0.4:
            # duas pedras lado a lado na largura da borda: a de fora um pouco mais baixa
            f = RNG.uniform(0.42, 0.6)
            mid = [q_in.lerp(q_out, f + jit(0.06)) for q_in, q_out in zip(plan_in, plan_out)]
            d = [(q_out - q_in).normalized() * 0.012 for q_in, q_out in zip(plan_in, plan_out)]
            ring_in = [(q.x, q.z) for q in plan_in + [m - dd for m, dd in reversed(list(zip(mid, d)))]]
            ring_out = [(q.x, q.z) for q in [m + dd for m, dd in zip(mid, d)] + list(reversed(plan_out))]
            stone(b, chamfered(ring_in, 0.05), top, n_in)
            stone(b, chamfered(ring_out, 0.05), top - RNG.uniform(0.0, 0.03), n_in)
        else:
            ring = [(q.x, q.z) for q in plan_in + list(reversed(plan_out))]
            stone(b, chamfered(ring, 0.05), top, n_in)

    # miolo de pedra (aparece nas frestas): faces de dentro e de fora um pouco recuadas, e o topo
    y = RIM_Y - 0.07
    r = 0.04
    b.box(S.BASALT, (XO0 + r, -0.03, ZO0 + r), (TX0 - r, y, ZO1 - r), faces='xzZY')
    b.box(S.BASALT, (TX0 - r, -0.03, ZO0 + r), (TX1, y, TZ0 - r), faces='zZY')
    b.box(S.BASALT, (TX0 - r, -0.03, TZ1 + r), (TX1, y, ZO1 - r), faces='zZY')
    b.box(S.BASALT, (TX0 - r, -0.03, TZ0 - r), (TX0 + r, y, TZ1 + r), faces='X')
    # colisão
    b.col_box((XO0, 0, ZO0), (TX0, RIM_Y, ZO1))
    b.col_box((TX0, 0, TZ1), (TX1, RIM_Y, ZO1))
    b.col_box((TX0, 0, ZO0), (TX1, RIM_Y, TZ0))
    return path


def bed(b):
    """Laje lisa do fundo, do tamanho do vão, com as bordas sumindo debaixo das pedras."""
    # Uma grade de 0,5 m (com vértices no meio, a oclusão assada escurece o fundo perto das pedras e
    # debaixo do telheiro); as bordas entram 7 cm debaixo das pedras
    e = 0.07
    xs = spaced(TX0 - e, TX1, 0.5)
    zs = spaced(TZ0 - e, TZ1 + e, 0.5)
    P = [[(x, BED_Y, z) for x in xs] for z in zs]
    UV = [[(x / T, z / T) for x in xs] for z in zs]
    AD.grid(b, S.GRANITE, P, UV, smooth=True, inside=(0, -1, 0))


def ground_rocks(b):
    """Pedras de lava meio enterradas em volta da borda (no máximo 8 cm acima do chão)."""
    with b.details():
        for x, z, hu, hv, yaw in ((-0.95, -3.35, 0.3, 0.2, 0.4), (-0.6, -3.6, 0.17, 0.12, 1.1),
                                  (1.7, -3.55, 0.24, 0.15, 2.0), (-1.0, -1.4, 0.18, 0.13, 0.9),
                                  (3.7, 1.5, 0.16, 0.11, 0.5)):
            cs, sn = math.cos(yaw), math.sin(yaw)
            ring = []
            for k in range(7):
                a = 2 * math.pi * k / 7
                rr = 1 + jit(0.15)
                u, v = hu * rr * math.cos(a), hv * rr * math.sin(a)
                ring.append((x + u * cs - v * sn, z + u * sn + v * cs))
            stone(b, ring, RNG.uniform(0.05, 0.08), Vector((0, 0, 1)), y_bot=-0.08, bevel=0.04)


# =================== cerca de bambu ===================
def fence_run(b, a, c, y0, y1, posts, foot_y, tall=()):
    """
    Um pano de cerca de bambu de `a` a `c` (pontos de planta), com 0,1 m de espessura: as duas faces
    de varas, o rolo de cima, três travessas de bambu dos dois lados, os pilares de madeira escura
    e o soco de pedra de lava até `foot_y`. `tall`: pilares que o telheiro desenha (mais altos).
    """
    A, C = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    d = (C - A).normalized()
    n = UP.cross(d)
    L = (C - A).length
    h = 0.05
    for sgn in (1, -1):
        off = n * (h * sgn)
        pts = [A + off + UP * y0, C + off + UP * y0, C + off + UP * y1, A + off + UP * y1]
        u0, u1 = 0.0, L / T
        b.quad(S.BAMBOO, pts, [(u0, y0 / T), (u1, y0 / T), (u1, y1 / T), (u0, y1 / T)], out=n * sgn)
    for p, sgn in ((A, -1), (C, 1)):   # pontas
        pts = [p - n * h + UP * y0, p + n * h + UP * y0, p + n * h + UP * y1, p - n * h + UP * y1]
        b.quad(S.BAMBOO, pts, [(0, y0 / T), (0.05, y0 / T), (0.05, y1 / T), (0, y1 / T)], out=d * sgn)
    # rolo de cima (feixe de bambu) e o soco
    AD.rope(b, S.BAMBOO, [A + UP * (y1 + 0.02), C + UP * (y1 + 0.02)], 0.065, n=6, caps=True)
    fh = 0.12
    lo = A - n * fh
    hi = C + n * fh
    b.box(S.BASALT, (min(lo.x, hi.x), -0.03, min(lo.z, hi.z)), (max(lo.x, hi.x), foot_y, max(lo.z, hi.z)),
          along='x' if abs(d.x) > 0.5 else 'z')
    with b.details():
        for yy in (y0 + 0.4, (y0 + y1) / 2 + 0.1, y1 - 0.3):
            for sgn in (1, -1):
                off = n * ((h + 0.025) * sgn)
                AD.rope(b, S.BAMBOO, [A + off + UP * yy, C + off + UP * yy], 0.025, n=5, caps=True)
            # amarrações de corda preta nos pilares
            for p in posts:
                q = Vector((p[0], 0, p[1]))
                for sgn in (1, -1):
                    off = n * ((h + 0.05) * sgn)
                    b.box(S.DARK, tuple(q + off - d * 0.05 + UP * (yy - 0.035)), tuple(q + off * 0.6 + d * 0.05 + UP * (yy + 0.035)),
                          along='x' if abs(d.x) > 0.5 else 'z', faces='yY' + ('zZ' if abs(d.x) > 0.5 else 'xX'))
    for x, z in posts:
        if any(abs(z - tz) < 1e-6 and abs(x - tx) < 1e-6 for tx, tz in tall):
            continue
        AD.column(b, S.DARK, x, z, foot_y - 0.02, y1 + 0.12, 0.065, n=8)
        AD.lathe(b, S.DARK, x, z, [(0.07, y1 + 0.12), (0.0, y1 + 0.17)], n=8, smooth=False)


def fences(b):
    # Direita: x = TX1 a TX1 + 0,2; a face de dentro é a parede do tanque entre os fundos e a frente
    xm = (RF_X0 + RF_X1) / 2
    zs = [RF_Z0 + 0.06, SH_POST_ZS[0], -1.0, SH_POST_ZS[1], 1.55, FF_Z1 - 0.1]
    fence_run(b, (xm, RF_Z0), (xm, FF_Z1), 0.42, FENCE_H, [(xm, z) for z in zs], 0.42,
              tall=[(xm, z) for z in SH_POST_ZS])
    b.col_box((RF_X0, 0, RF_Z0), (RF_X1, FENCE_H, FF_Z1))
    # Frente: da passagem até a cerca da direita
    zm = (FF_Z0 + FF_Z1) / 2
    xs = spaced(GAP_X1 + 0.07, RF_X0, 1.6)[:-1]
    fence_run(b, (GAP_X1, zm), (RF_X0 + 0.05, zm), 0.3, FENCE_H, [(x, zm) for x in xs], 0.3)
    b.col_box((GAP_X1, 0, FF_Z0), (RF_X1, FENCE_H, FF_Z1))


def kakehi(b):
    """Bica de bambu da fonte: atravessa a cerca a 0,95 m e despeja no tanque, com o apoio em forquilha."""
    z = -0.45
    y = 0.95
    with b.details():
        AD.rope(b, S.BAMBOO, [(TX1 + 0.45, y + 0.12, z), (TX1 + 0.1, y + 0.03, z), (TX1 - 0.3, y - 0.04, z)], 0.045,
                n=6, caps=True)
        # do lado de fora, o cano desce da encosta
        AD.rope(b, S.BAMBOO, [(TX1 + 0.45, y + 0.12, z), (TX1 + 0.55, y + 0.5, z - 0.4)], 0.045, n=6, caps=True)
        b.box(S.DARK, (TX1 - 0.32, y - 0.1, z - 0.03), (TX1 - 0.26, y - 0.055, z + 0.03), along='x')
        for sgn in (1, -1):   # forquilha encostada na cerca
            b.beam(S.DARK, (TX1 - 0.03, y - 0.55, z + sgn * 0.05), (TX1 - 0.27, y - 0.07, z + sgn * 0.035), 0.03, 0.03)


# =================== telheiro ===================
def shelter_y(x):
    """Topo do telhado do telheiro em x."""
    return SH_LOW + math.tan(SH_PITCH) * (x - SH_X0)


def shelter(b):
    """
    Telheiro de uma água, de lasca, descendo da cerca (+x) para o meio do tanque. Pilares altos na
    linha da cerca, dois pilares no tanque sobre pedras, terças, tirantes e caibros. Colisão como a
    dos outros telhados: aba plana no beiral baixo e rampa daí até o alto; os pilares do tanque.
    """
    x0, x1, z0, z1, th = SH_X0, SH_X1, SH_Z0, SH_Z1, SH_TH
    Y = shelter_y
    tan = math.tan(SH_PITCH)
    arc = (x1 - x0) / math.cos(SH_PITCH)
    top = [(x0, Y(x0), z0), (x0, Y(x0), z1), (x1, Y(x1), z1), (x1, Y(x1), z0)]
    b.quad(S.SHINGLE, top, [(z0 / T, 0), (z1 / T, 0), (z1 / T, arc / T), (z0 / T, arc / T)], out=(-tan, 1, 0))
    low = [(x, y - th, z) for x, y, z in top]
    b.quad(S.DARK, low, [(z / T, x / T) for x, _, z in low], out=(0, -1, 0))
    for x, sgn in ((x1, 1),):
        b.quad(S.SHINGLE, [(x, Y(x) - th, z0), (x, Y(x) - th, z1), (x, Y(x), z1), (x, Y(x), z0)],
               [(z0 / T, 0), (z1 / T, 0), (z1 / T, th / T), (z0 / T, th / T)], out=(sgn, 0, 0))
    # tábuas do beiral baixo e das beiradas
    b.box(S.DARK, (x0 - 0.035, Y(x0) - th - 0.05, z0 - 0.035), (x0 + 0.02, Y(x0) + 0.025, z1 + 0.035), along='z')
    for z, sgn in ((z0, -1), (z1, 1)):
        zz = z + sgn * 0.0175
        pts = [(x0, Y(x0) - th - 0.03, zz), (x1, Y(x1) - th - 0.03, zz), (x1, Y(x1) + 0.025, zz), (x0, Y(x0) + 0.025, zz)]
        for face in (1, -1):
            b.quad(S.DARK, pts, [(x0 / T, 0), (x1 / T, 0), (x1 / T, 0.08), (x0 / T, 0.08)], out=(0, 0, face))
        b.quad(S.DARK, [(x0, Y(x0) + 0.025, zz - 0.0175), (x1, Y(x1) + 0.025, zz - 0.0175),
                        (x1, Y(x1) + 0.025, zz + 0.0175), (x0, Y(x0) + 0.025, zz + 0.0175)], out=(-tan, 1, 0))
    with b.details():
        # fiadas de lasca em degrau
        step = 0.36
        xs = spaced(x0 + 0.05, x1 - 0.1, step)
        for xa, xb in zip(xs, xs[1:]):
            ya, yb = Y(xa) + 0.024, Y(xb) + 0.004
            b.quad(S.SHINGLE, [(xa, Y(xa), z0), (xa, Y(xa), z1), (xa, ya, z1), (xa, ya, z0)],
                   [(z0 / T, 0), (z1 / T, 0), (z1 / T, 0.012), (z0 / T, 0.012)], out=(-1, 0, 0))
            b.quad(S.SHINGLE, [(xa, ya, z0), (xa, ya, z1), (xb, yb, z1), (xb, yb, z0)],
                   [(z0 / T, xa / T), (z1 / T, xa / T), (z1 / T, xb / T), (z0 / T, xb / T)], out=(-tan, 1, 0))
        # caibros debaixo do forro
        for z in spaced(z0 + 0.15, z1 - 0.15, 0.5):
            b.beam(S.DARK, (x0 + 0.04, Y(x0) - th - 0.04, z), (x1 - 0.05, Y(x1) - th - 0.04, z), 0.06, 0.08, ends=True)
    # terças sobre os pilares, tirantes e pilares
    pur = 0.16
    for x in (SH_POST_X, SH_HIGH_X):
        yt = Y(x) - th - 0.08
        b.box(S.DARK, (x - 0.07, yt - pur, z0 + 0.15), (x + 0.07, yt, z1 - 0.15), along='z')
    for z in SH_POST_ZS:
        ya = Y(SH_POST_X) - th - 0.08 - pur
        yb = Y(SH_HIGH_X) - th - 0.08 - pur
        b.beam(S.DARK, (SH_POST_X - 0.2, ya - 0.07 - tan * 0.2, z), (SH_HIGH_X + 0.15, yb - 0.07 + tan * 0.15, z), 0.09, 0.13)
        y_top = ya
        AD.stone_base(b, SH_POST_X, z, BED_Y - 0.01, BED_Y + 0.1, 0.17, 0.12, n=7)
        AD.column(b, S.DARK, SH_POST_X, z, BED_Y + 0.08, y_top, 0.075, n=8)
        AD.column(b, S.DARK, SH_HIGH_X, z, 0.42, yb, 0.075, n=8)
        b.col_box((SH_POST_X - 0.09, 0, z - 0.09), (SH_POST_X + 0.09, Y(x0 + SH_LIP / 2) - FASCIA, z + 0.09))
    # colisão: aba plana no beiral baixo e a rampa até o alto
    lip_y = Y(x0 + SH_LIP / 2)
    b.col_box((x0, lip_y - FASCIA, z0), (x0 + SH_LIP, lip_y, z1))
    b.col_ramp((x1, Y(x1), (z0 + z1) / 2), '-x', z1 - z0, (x1 - x0) - SH_LIP, bottom_y=lip_y)
    b.roofs.append(dict(eave_y=Y(x0), lip_y=lip_y, ridge_y=Y(x1), plate_y=Y(SH_POST_X) - th))
    return lip_y


# =================== casinha de trocar roupa ===================
def noren(b, a, c, y_top, y_bot, out_n, strips=2):
    """Noren de pano na porta, preso num varão, com as tiras um pouco ondeadas."""
    A, C = Vector(a), Vector(c)
    n = Vector(out_n)
    AD.rope(b, S.DARK, [A + n * 0.05 + UP * (y_top + 0.02), C + n * 0.05 + UP * (y_top + 0.02)], 0.018, n=5, caps=True)
    for i in range(strips):
        p = A.lerp(C, i / strips + 0.01)
        q = A.lerp(C, (i + 1) / strips - 0.01)
        P, UV = [], []
        for y, amp in ((y_top, 0.0), ((y_top + y_bot) / 2, 0.012), (y_bot, 0.022)):
            row, uv = [], []
            for j in range(5):
                f = j / 4
                pt = p.lerp(q, f) + n * (0.04 + amp * math.cos(math.pi * j)) + UP * y
                row.append(pt)
                uv.append(((p - A).length / T + f * (q - p).length / T, y / T))
            P.append(row)
            UV.append(uv)
        mid = p.lerp(q, 0.5) + UP * ((y_top + y_bot) / 2)
        AD.grid(b, S.CLOTH, P, UV, smooth=True, inside=mid - n * 1.0)
    with b.details():   # a marca da casa de banho: três ondas de vapor em branco, na tira da direita
        p = A.lerp(C, 0.75) + n * 0.065
        side = (C - A).normalized()
        for k in (-1, 0, 1):
            pts = [p + side * (k * 0.07 + 0.02 * math.sin(2 * math.pi * f)) + UP * (y_bot + 0.1 + 0.28 * f) for f in
                   (0, 0.25, 0.5, 0.75, 1.0)]
            AD.rope(b, S.PLASTER, pts, 0.011, n=3, caps=True)


def hut(b):
    rect = (HX0, HZ0, HX1, HZ1)
    # soco de pedra de lava e a colisão do corpo (o soco inteiro, até o topo das paredes)
    b.box(S.BASALT, (HX0 - 0.1, -0.03, HZ0 - 0.1), (HX1 + 0.1, H_FOOT, HZ1 + 0.1), faces='xXzZY')
    b.box(S.GRANITE, (HX0 - 0.12, H_FOOT - 0.05, HZ0 - 0.12), (HX1 + 0.12, H_FOOT, HZ1 + 0.12), faces='xXzZY')
    b.col_box((HX0 - 0.1, 0, HZ0 - 0.1), (HX1 + 0.1, H_PLATE, HZ1 + 0.1))
    bays = b.frame(rect, H_FOOT, H_PLATE, 2, 2, rail=H_DOOR - H_FOOT, post_shape='chamfer', col=False)
    for side, lst in bays.items():
        for i, (a, c) in enumerate(lst):
            A, C = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
            n = UP.cross(C - A).normalized()
            mid = (A + C) / 2
            if n.dot(mid - Vector((HC[0], 0, HC[1]))) < 0:
                n = -n
            if side == 'right' and i == 1:          # porta de tábuas, virada para o tanque
                b.wall(a, c, H_FOOT, H_DOOR, S.DARK)
                b.panel(a, c, H_FOOT + 0.02, H_DOOR - 0.04, 'door', offset=0.025)
                b.wall(a, c, H_DOOR, H_PLATE, S.EARTH)
                noren(b, A + (C - A) * 0.08, A + (C - A) * 0.92, H_DOOR - 0.06, H_DOOR - 0.68, n)
                continue
            b.wall(a, c, H_FOOT, H_SKIRT, S.DARK)
            b.wall(a, c, H_SKIRT, H_PLATE, S.EARTH)
            with b.details():   # mata-juntas nas tábuas
                L = (C - A).length
                k = max(2, round(L / 0.45))
                d = (C - A).normalized()
                for j in range(1, k):
                    p = A + d * (L * j / k)
                    lo = p - d * 0.022 + UP * (H_FOOT + S.BEAM)
                    hi = p + d * 0.022 + n * 0.025 + UP * (H_SKIRT - 0.04)
                    b.box(S.DARK, tuple(lo), tuple(hi), faces='xXzZ')
            # régua sobre as tábuas
            lo = A + n * 0.0 + UP * (H_SKIRT - 0.04)
            hi = C + n * 0.05 + UP * (H_SKIRT + 0.04)
            b.box(S.DARK, tuple(lo), tuple(hi), along='x' if abs(n.z) > 0.5 else 'z')
            if side == 'front' and i == 0:          # janela de treliça na frente
                wa, wc = A.lerp(C, 0.2), A.lerp(C, 0.8)
                b.panel((wa.x, wa.z), (wc.x, wc.z), 1.4, 1.98, 'lattice', offset=0.03)
                b.box(S.DARK, (wa.x - 0.06, 1.34, HZ1), (wc.x + 0.06, 1.4, HZ1 + 0.09), along='x')
                b.box(S.DARK, (wa.x - 0.04, 1.98, HZ1), (wc.x + 0.04, 2.03, HZ1 + 0.06), along='x')
    # telhado de lasca de duas águas, cumeeira ao longo de z (empena na frente)
    b.roof(rect, H_PLATE, S.ROOF_SHINGLE, hip=0.0, axis='z', gable_mat=S.DARK, detail=True, gegyo=False, **H_ROOF)
    # degrau de pedra chata na porta e o caminho de lajes até a passagem
    with b.details():
        for x, z, rr, yaw in ((-1.2, 0.86, 0.25, 0.3), (-1.0, 1.65, 0.24, 1.2), (-0.98, 2.35, 0.22, 0.7),
                              (-0.95, 3.05, 0.24, 0.1), (-0.85, 3.75, 0.22, 0.9)):
            AD.lathe(b, S.GRANITE, x, z, [(rr, -0.03), (rr * 0.92, 0.035)], n=7, caps='Y', smooth=False, turn=yaw)


# =================== lanterna, banco e baldes ===================
def lantern(b, x, z):
    """Lanterna de pedra pequena (1,05 m): pé, fuste, mesa, caixa de fogo com janelas de papel e chapéu."""
    AD.lathe(b, S.GRANITE, x, z, [(0.19, 0.0), (0.19, 0.08), (0.14, 0.12)], n=6, caps='Y', smooth=False, sharp=(1,))
    AD.lathe(b, S.GRANITE, x, z, [(0.075, 0.1), (0.065, 0.5)], n=8)
    AD.lathe(b, S.GRANITE, x, z, [(0.12, 0.48), (0.17, 0.53), (0.17, 0.58)], n=6, caps='yY', smooth=False, sharp=(1,))
    w, y0, y1 = 0.12, 0.58, 0.82
    b.box(S.GRANITE, (x - w, y0, z - w), (x + w, y1, z + w), faces='xXzZ')
    for sgn in (1, -1):   # janelas de papel na frente e atrás, recuadas
        zz = z + sgn * (w + 0.004)
        b.quad(S.PAPER, [(x - 0.06, y0 + 0.05, zz), (x + 0.06, y0 + 0.05, zz), (x + 0.06, y1 - 0.05, zz),
                         (x - 0.06, y1 - 0.05, zz)], [(0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)], out=(0, 0, sgn))
    # chapéu de quatro águas com as pontas um pouco levantadas
    r, ye, ya = 0.27, 0.86, 1.0
    corners = [Vector((x + sx * r, ye + 0.02, z + sz * r)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    apex = Vector((x, ya, z))
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        m = (p + q) / 2
        mid = Vector((m.x, ye, m.z))
        b.quad(S.GRANITE, [p, mid, apex], out=(m - Vector((x, ye, z))) + UP * 0.6)
        b.quad(S.GRANITE, [mid, q, apex], out=(m - Vector((x, ye, z))) + UP * 0.6)
        b.quad(S.GRANITE, [p, q, Vector((q.x, ye - 0.04, q.z)), Vector((p.x, ye - 0.04, p.z))],
               out=m - Vector((x, ye, z)))
    b.quad(S.GRANITE, [Vector((p.x, ye - 0.04, p.z)) for p in corners], out=(0, -1, 0))
    AD.lathe(b, S.GRANITE, x, z, [(0.05, ya - 0.02), (0.055, ya + 0.04), (0.0, ya + 0.1)], n=6)
    b.col_box((x - 0.2, 0, z - 0.2), (x + 0.2, 1.05, z + 0.2))


def oke(b, x, z, y0, r=0.15, h=0.2, up=True, n=9):
    """Balde de banho de aduelas com dois aros; `up=False`: emborcado."""
    if up:
        AD.lathe(b, S.WOOD, x, z, [(r * 0.88, y0), (r, y0 + h)], n=n)
        AD.lathe(b, S.DARK, x, z, [(r - 0.018, y0 + h - 0.03), (r - 0.018, y0 + h - 0.002)], n=n, caps='Y')
        AD.lathe(b, S.WOOD, x, z, [(r, y0 + h - 0.004), (r - 0.018, y0 + h)], n=n, smooth=False)
    else:
        AD.lathe(b, S.WOOD, x, z, [(r, y0), (r * 0.88, y0 + h)], n=n, caps='Y')
    with b.details():
        for f in (0.22, 0.75):
            rr = (r * 0.88 + r * 0.12 * (f if up else 1 - f)) + 0.008
            AD.lathe(b, S.BRONZE, x, z, [(rr, y0 + h * f - 0.015), (rr, y0 + h * f + 0.015)], n=n)


def bench_and_buckets(b):
    x0, x1, z0, z1 = BENCH
    y = BENCH_Y
    b.box(S.WOOD, (x0, y - 0.06, z0), (x1, y, z1), along='x')
    for x in (x0 + 0.12, x1 - 0.18):
        b.box(S.DARK, (x, 0, z0 + 0.04), (x + 0.06, y - 0.06, z1 - 0.04), faces='xXzZ')
    b.box(S.DARK, (x0 + 0.18, 0.12, (z0 + z1) / 2 - 0.025), (x1 - 0.18, 0.18, (z0 + z1) / 2 + 0.025), along='x', faces='yYzZ')
    oke(b, x0 + 0.32, (z0 + z1) / 2, y, r=0.15, h=0.19)
    oke(b, x0 + 0.72, (z0 + z1) / 2 + 0.02, y, r=0.14, h=0.18, up=False)
    oke(b, x0 + 0.72, (z0 + z1) / 2 + 0.02, y + 0.18, r=0.13, h=0.17, up=False)
    oke(b, x1 - 0.5, (z0 + z1) / 2 - 0.01, 0.0, r=0.16, h=0.22)
    # banquinho de banho (koshikake) em cima, na ponta direita
    with b.details():
        sx = x1 - 0.28
        b.box(S.WOOD, (sx - 0.16, y + 0.17, z0 + 0.08), (sx + 0.16, y + 0.2, z1 - 0.08), along='x')
        for xx in (sx - 0.14, sx + 0.12):
            b.box(S.WOOD, (xx, y, z0 + 0.1), (xx + 0.02, y + 0.17, z1 - 0.1), faces='xXzZ')
        # toalha (tenugui) dobrada na borda do banco
        b.box(S.CLOTH, (x0 + 1.0, y - 0.12, z0 - 0.012), (x0 + 1.3, y + 0.012, z0 + 0.2), along='x', faces='yYxXz')
    b.col_box((x0, 0, z0), (x1, y, z1))


# =================== montagem ===================
def build():
    b = Building('spring-bath', center=HC)
    rim(b)
    bed(b)
    ground_rocks(b)
    fences(b)
    kakehi(b)
    shelter(b)
    hut(b)
    lantern(b, *LANTERN)
    bench_and_buckets(b)
    return b


if __name__ == '__main__':
    piece = build()
    CLOSE = [
        ('entrance', dict(az=-20, el=10, center=(-1.0, 1.3, 2.6), size=5.0)),
        ('tank', dict(az=20, el=35, center=(1.8, 0.4, -1.0), size=6.5)),
        ('shelter', dict(az=150, el=22, center=(2.6, 1.5, -1.0), size=6.0)),
        ('corner', dict(az=205, el=14, center=(2.4, 0.7, 2.5), size=3.6)),
        ('hut', dict(az=-40, el=10, center=(-2.8, 1.8, 1.5), size=5.5)),
        ('door', dict(az=70, el=30, center=(-1.6, 1.3, 0.9), size=4.0)),
        ('back', dict(az=200, el=18, center=(0.0, 1.2, -1.0), size=9.0)),
    ]
    finish(piece, budget=BUDGET, sunk=('spring-bath',), closeups=CLOSE)
