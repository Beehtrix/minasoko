"""
Lanterna de pedra (tōrō, do tipo de pedestal que ladeia o caminho dos santuários): toda de granito
lavrado, de planta hexagonal com as peças redondas torneadas. De baixo para cima: degrau hexagonal,
base redonda com as pétalas de lótus viradas para baixo (kaeribana), fuste roliço com o anel do
meio (fushi), pétalas viradas para cima (ukebana) sob a plataforma hexagonal, caixa de fogo com
janelas de papel recuadas e o sol e a lua lavrados nas faces da frente, chapéu de águas côncavas com
nervuras nas quinas e as pontas enroladas para cima (warabite), e em cima a flor de lótus e a joia
(hōju). Tem 2,06 m de altura.

Kit 2 (detalhado): tudo torneado ou de seis lados, com as quinas lascadas de leve (ruído fBm no
raio, o mesmo em toda volta, para a peça não parecer de máquina). Nervuras, warabite e os relevos
do sol e da lua vão para o nó `_detail`. A colisão é a mesma de antes.

Jogo: é um obstáculo. A colisão é um prisma do tamanho da base, do chão ao topo do chapéu (a Nagi
esbarra e contorna; não alcança o topo com um pulo), e outro fino no lugar da joia, que impede que
ela se pendure no chapéu. Só com o pulo duplo ela consegue pousar em cima.

Rodar:  blender -b -P tools/blender/build-stone-lantern.py   (ou: npm run assets:build -- stone-lantern)
Gera:   assets-src/stone-lantern.blend, frontend/public/assets/models/stone-lantern.glb,
        docs/previews/stone-lantern.png
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402
from lib.textures import fbm2  # noqa: E402

T = S.TILE_M
N = 6                            # planta hexagonal, com uma face olhando para a frente
STEP = 2 * math.pi / N

# Apótemas (meia distância entre faces opostas) e alturas, de baixo para cima
BASE1_R, BASE1_Y = 0.44, 0.14    # degrau de baixo da base (a colisão tem esse apótema)
BASE2_Y = 0.30                   # topo da base de lótus
SHAFT_R, SHAFT_Y = 0.11, 1.00    # fuste (topo)
PLAT_R, PLAT_Y0, PLAT_Y = 0.33, 1.12, 1.22   # plataforma: lótus até PLAT_Y0, laje até PLAT_Y
BOX_R, BOX_Y = 0.215, 1.58       # caixa de fogo (topo)
WIN_W, WIN_H, WIN_IN = 0.15, 0.24, 0.035     # janelinha: largura, altura e recuo na pedra
EAVE_R, EAVE_Y, EAVE_T = 0.47, 1.61, 0.05    # beiral do chapéu: meio de cada lado (topo) e espessura
CURL, CURL_OUT = 0.09, 0.03      # quanto as quinas do chapéu sobem e avançam
ROOF_MID = (0.17, 1.76)          # onde as águas do chapéu terminam (apótema, altura)
ROOF_TOP = (0.05, 1.86)          # pescoço, onde a joia assenta
COL_JEWEL = 0.11                 # colisão: apótema do prisma da joia (menos de 0,25 m de face a face)
TOP_Y = 2.06                     # ponta da joia
# Só o miolo do painel 'shoji' (papel com uma cruz de ripas), sem a moldura nem a saia de madeira
PAPER = (0.26, 0.345, 0.74, 0.655)
CHIP = 0.012                     # lascado: variação relativa do raio


def chip(j, n, y, seed):
    """Ruído fBm do lascado no vértice j de n de um anel na altura y; fecha a volta sem emenda."""
    v = fbm2(np.array([4.0 * j / n]), np.array([y * 9.0]), 3, period=(4, None), seed=seed)
    return float(v[0])


def ring_xyz(r, y, n, apo=False, wave=None, rough=0.0, seed=0, turn=0.5):
    """Anel horizontal em volta do eixo vertical. `apo`: r é apótema. `wave`: (pétalas, fundo)."""
    pts = []
    for j in range(n):
        a = (j + turn) * 2 * math.pi / n
        rr = r / math.cos(math.pi / n) if apo else r
        if wave:
            count, amt = wave
            rr *= 1 - amt * (1 - abs(math.cos(count * a / 2)))
        if rough:
            rr *= 1 + rough * chip(j, n, y, seed)
        pts.append(Vector((rr * math.sin(a), y, rr * math.cos(a))))
    return pts


def turn_(b, mat, prof, n=12, sharp=(), caps='', smooth=True, apo=False, wave=None, rough=CHIP, seed=0):
    """
    Sólido de revolução (como AD.lathe) com três coisas a mais: planta de `n` lados medida pelo
    apótema (`apo`, para os sólidos hexagonais), pétalas (`wave`) e o lascado (`rough`).
    O perfil [(raio, y), ...] sobe por fora; as faces saem viradas para fora do eixo.
    """
    rmax = max(r for r, _ in prof) or 0.01
    du = 2 * math.pi * rmax / n / T
    dist = [0.0]
    for (ra, ya), (rb, yb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(rb - ra, yb - ya))
    cuts = [0] + sorted(i for i in sharp if 0 < i < len(prof) - 1) + [len(prof) - 1]
    for s0, s1 in zip(cuts, cuts[1:]):
        seg = prof[s0:s1 + 1]
        P = [ring_xyz(max(r, 1e-4), y, n, apo, wave, rough, seed) for r, y in seg]
        UV = [[(j * du, dist[s0 + i] / T) for j in range(n + 1)] for i in range(len(seg))]
        mid_y = sum(y for _, y in seg) / len(seg)
        AD.grid(b, mat, P, UV, smooth=smooth, closed=True, inside=(0.0, mid_y, 0.0))
    for key, k, out in (('y', 0, (0, -1, 0)), ('Y', len(prof) - 1, (0, 1, 0))):
        r, y = prof[k]
        if key in caps and r > 1e-4:
            rim = ring_xyz(r, y, n, apo, wave, rough, seed)
            b.quad(mat, rim, [(p.x / T, p.z / T) for p in rim], out=out)


def base(b):
    """Degrau hexagonal com a borda lascada e, em cima, a base redonda de pétalas viradas para baixo."""
    turn_(b, S.GRANITE, [(BASE1_R - 0.01, 0.0), (BASE1_R - 0.012, 0.1), (BASE1_R - 0.03, BASE1_Y)], n=N,
          sharp=(1,), caps='Y', smooth=False, apo=True, seed=1)
    # lótus: o bojo das pétalas (oito, de ponta redonda) e o colar que recebe o fuste
    turn_(b, S.GRANITE, [(0.34, BASE1_Y), (0.35, BASE1_Y + 0.03), (0.31, BASE1_Y + 0.08), (0.22, BASE1_Y + 0.13),
                         (0.17, BASE2_Y - 0.01)], n=24, wave=(8, 0.12), seed=2)
    turn_(b, S.GRANITE, [(0.17, BASE2_Y - 0.01), (0.165, BASE2_Y + 0.02), (SHAFT_R + 0.005, BASE2_Y + 0.02)], n=12,
          sharp=(1,), seed=3)


def shaft(b):
    """Fuste roliço que afina um pouco, com o anel saliente do meio (fushi) em três frisos."""
    yb, ym = BASE2_Y + 0.02, (BASE2_Y + SHAFT_Y) / 2
    turn_(b, S.GRANITE, [(SHAFT_R + 0.012, yb), (SHAFT_R + 0.005, ym - 0.06), (SHAFT_R + 0.025, ym - 0.04),
                         (SHAFT_R + 0.025, ym - 0.025), (SHAFT_R + 0.008, ym - 0.015), (SHAFT_R + 0.03, ym),
                         (SHAFT_R + 0.008, ym + 0.015), (SHAFT_R + 0.025, ym + 0.025), (SHAFT_R + 0.025, ym + 0.04),
                         (SHAFT_R, ym + 0.06), (SHAFT_R - 0.005, SHAFT_Y)], n=12,
          sharp=(1, 2, 3, 4, 5, 6, 7, 8, 9), seed=4)


def platform(b):
    """Pétalas viradas para cima (ukebana) abrindo do fuste até a laje hexagonal da plataforma."""
    turn_(b, S.GRANITE, [(SHAFT_R + 0.01, SHAFT_Y - 0.02), (SHAFT_R + 0.06, SHAFT_Y + 0.02),
                         (PLAT_R - 0.06, PLAT_Y0 - 0.04), (PLAT_R - 0.02, PLAT_Y0 + 0.005)], n=24,
          wave=(8, 0.1), seed=5)
    turn_(b, S.GRANITE, [(PLAT_R - 0.015, PLAT_Y0), (PLAT_R, PLAT_Y0 + 0.02), (PLAT_R, PLAT_Y - 0.015),
                         (PLAT_R - 0.02, PLAT_Y)], n=N, sharp=(1, 2), caps='Y', smooth=False, apo=True, seed=6)


def firebox(b):
    """
    Caixa de fogo: nas faces da frente, de trás e nas duas de trás dos lados, uma moldura de pedra
    em volta do vão recuado, com o papel no fundo; nas duas faces da frente dos lados, a pedra cheia
    com o sol (disco) e a lua (crescente) lavrados em relevo.
    """
    side = 2 * BOX_R * math.tan(math.pi / N)
    half, w = side / 2, WIN_W / 2
    y0, y1 = PLAT_Y, BOX_Y
    wy0 = (y0 + y1 - WIN_H) / 2
    wy1 = wy0 + WIN_H
    for i in range(N):
        a = (i + 1) * STEP                       # direção para onde a face olha
        nx, nz = math.sin(a), math.cos(a)        # para fora
        dx, dz = math.cos(a), -math.sin(a)       # ao longo da face

        def p(u, y, depth=0.0):
            r = BOX_R - depth
            return (nx * r + dx * u, y, nz * r + dz * u)

        def stone(pts, out, us, vs):
            b.quad(S.GRANITE, pts, [((i * side + half + u) / T, v / T) for u, v in zip(us, vs)], out=out)

        front = (nx, 0, nz)
        if i in (0, 4):                          # faces de 60 e 300 graus: sol e lua em relevo
            stone([p(-half, y0), p(half, y0), p(half, y1), p(-half, y1)], front, (-half, half, half, -half),
                  (y0, y0, y1, y1))
            cy = (y0 + y1) / 2
            with b.details():
                if i == 0:
                    shape = [(0.05 * math.cos(2 * math.pi * k / 10), 0.05 * math.sin(2 * math.pi * k / 10)) for k in range(10)]
                else:
                    outer = [(0.055 * math.cos(math.radians(d)), 0.055 * math.sin(math.radians(d)))
                             for d in range(60, 301, 40)]
                    inner = [(0.02 + 0.045 * math.cos(math.radians(d)), 0.045 * math.sin(math.radians(d)))
                             for d in range(270, 89, -45)]
                    shape = outer + inner
                AD.extrude(b, S.GRANITE, shape, p(0, cy, -0.006), (dx, 0, dz), (0, 1, 0), 0.024)
            continue
        for ua, ub, ya, yb in ((-half, -w, y0, y1), (w, half, y0, y1), (-w, w, y0, wy0), (-w, w, wy1, y1)):
            stone([p(ua, ya), p(ub, ya), p(ub, yb), p(ua, yb)], front, (ua, ub, ub, ua), (ya, ya, yb, yb))
        d = WIN_IN
        for u, sign in ((-w, 1), (w, -1)):       # laterais do vão
            stone([p(u, wy0), p(u, wy0, d), p(u, wy1, d), p(u, wy1)], (sign * dx, 0, sign * dz),
                  (u, u + sign * d, u + sign * d, u), (wy0, wy0, wy1, wy1))
        for y, sign in ((wy0, 1), (wy1, -1)):    # peitoril e verga
            stone([p(-w, y), p(w, y), p(w, y, d), p(-w, y, d)], (0, sign, 0),
                  (-w, w, w, -w), (y, y, y + sign * d, y + sign * d))
        u0, v0, u1, v1 = PAPER
        b.quad(S.PANELS, [p(-w, wy0, d), p(w, wy0, d), p(w, wy1, d), p(-w, wy1, d)],
               [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], out=front, rect=S.PANEL['shoji'])


def hat_ring(t):
    """
    Anel de doze pontos do chapéu na fração t da subida (0 = beiral, 1 = topo das águas): as seis
    quinas (que sobem e avançam perto do beiral) alternadas com o meio de cada lado. As águas são
    côncavas: rasas no beiral e mais íngremes perto do topo.
    """
    apo = EAVE_R + (ROOF_MID[0] - EAVE_R) * t
    y = EAVE_Y + (ROOF_MID[1] - EAVE_Y) * t ** 1.7
    k = (1 - t) ** 2
    pts = []
    for j in range(N):
        a = (j + 0.5) * STEP                                     # quina
        rc = apo / math.cos(math.pi / N) + CURL_OUT * k
        rc *= 1 + CHIP * chip(j, N, 3.0 + t, 7)
        pts.append(Vector((rc * math.sin(a), y + CURL * k, rc * math.cos(a))))
        a = (j + 1) * STEP                                       # meio do lado
        pts.append(Vector((apo * math.sin(a), y, apo * math.cos(a))))
    return pts


def hat(b):
    """
    Chapéu (kasa): três faixas côncavas de doze pontos, a borda do beiral, a face de baixo até a
    caixa de fogo; nervuras nas quinas e as pontas enroladas (warabite) no `_detail`.
    """
    ts = [0.0, 0.3, 0.62, 1.0]
    rings = [hat_ring(t) for t in ts]
    n = 2 * N
    for ra, rb in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            mid = (ra[j] + ra[k]) / 2
            out = (mid.x, 1.2, mid.z)
            b.quad(S.GRANITE, [ra[j], ra[k], rb[k], rb[j]], out=out)
    eave = rings[0]
    low = [p - Vector((0, EAVE_T, 0)) for p in eave]
    for j in range(n):
        k = (j + 1) % n
        mid = (eave[j] + eave[k]) / 2
        b.quad(S.GRANITE, [low[j], low[k], eave[k], eave[j]], out=(mid.x, 0, mid.z))
    # face de baixo: do beiral até o topo da caixa de fogo (seis quinas e seis meios de lado)
    box = []
    for j in range(N):
        a = (j + 0.5) * STEP
        rc = BOX_R / math.cos(math.pi / N)
        box.append(Vector((rc * math.sin(a), BOX_Y, rc * math.cos(a))))
        a = (j + 1) * STEP
        box.append(Vector((BOX_R * math.sin(a), BOX_Y, BOX_R * math.cos(a))))
    for j in range(n):
        k = (j + 1) % n
        b.quad(S.GRANITE, [box[j], box[k], low[k], low[j]], out=(0, -1, 0))
    # tampa do topo das águas, sob a lótus
    top = rings[-1]
    b.quad(S.GRANITE, top, out=(0, 1, 0))

    with b.details():
        for j in range(N):   # nervuras nas quinas
            pts = [r[2 * j] + Vector((0, 0.014, 0)) for r in rings]
            pts[0] = pts[0] - Vector((pts[0].x, 0, pts[0].z)).normalized() * 0.03
            AD.rope(b, S.GRANITE, pts, [0.016, 0.018, 0.018, 0.02], n=4, caps=False)
        # warabite: a ponta de cada quina se enrola para cima e para dentro
        curl = [(-0.08, -0.01), (0.0, -0.012), (0.03, 0.015), (0.045, 0.05), (0.04, 0.085), (0.015, 0.105),
                (-0.012, 0.1), (-0.025, 0.08), (-0.015, 0.06), (0.005, 0.065), (0.015, 0.05), (0.0, 0.03),
                (-0.04, 0.02)]
        for j in range(N):
            tip = eave[2 * j]
            out = Vector((tip.x, 0, tip.z)).normalized()
            AD.extrude(b, S.GRANITE, curl, tip - out * 0.035, out, (0, 1, 0), 0.065)


def crown(b):
    """Lótus virada para baixo sobre o chapéu, a flor que recebe a joia e a joia (hōju) em ponta."""
    r, y = ROOF_MID
    turn_(b, S.GRANITE, [(r + 0.02, y - 0.01), (r + 0.015, y + 0.02), (0.13, y + 0.06), (0.07, ROOF_TOP[1] - 0.01)],
          n=16, wave=(8, 0.1), seed=8)
    y0 = ROOF_TOP[1]
    turn_(b, S.GRANITE, [(0.05, y0 - 0.02), (0.06, y0), (0.11, y0 + 0.035), (0.115, y0 + 0.045), (0.09, y0 + 0.05),
                         (0.1, y0 + 0.07), (0.115, y0 + 0.1), (0.1, y0 + 0.14), (0.06, y0 + 0.17), (0.025, TOP_Y - 0.02),
                         (0.0, TOP_Y)], n=12, sharp=(3, 4), seed=9)


def build():
    b = Building('stone-lantern')
    base(b)
    shaft(b)
    platform(b)
    firebox(b)
    hat(b)
    crown(b)

    # Colisão: dois prismas. O de baixo tem o tamanho da base e vai até o topo do chapéu: é nele
    # que a Nagi esbarra, e é alto demais para ela subir pulando (o pulo dela, mais o degrau que
    # ela vence no ar, chega a 1,77 m). O de cima é a joia: fina demais para servir de borda, ela
    # ocupa o lugar onde a Nagi ficaria de pé depois de subir, e por isso ela não se pendura no
    # chapéu. (Com um prisma só, de topo plano, ela se pendurava e subia.)
    b.col_prism([(p.x, p.z) for p in ring_xyz(BASE1_R, 0, N, apo=True)], 0, ROOF_TOP[1])
    b.col_prism([(p.x, p.z) for p in ring_xyz(COL_JEWEL, 0, N, apo=True)], ROOF_TOP[1], JEWEL_TOP)
    return b


JEWEL_TOP = 2.05                 # topo do prisma de colisão da joia
CLOSE = [
    ('top', dict(az=30, el=15, center=(0.0, 1.7, 0.0), size=1.2)),
    ('base', dict(az=30, el=20, center=(0.0, 0.35, 0.0), size=1.1)),
]
finish(build(), budget=3000, closeups=CLOSE)
