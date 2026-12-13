"""
Sino afundado do Templo dos Sinos Afundados (fase 7): um bonshō de bronze esverdeado (1,4 m com a
alça) pendurado num shōrō baixo e quebrado. O mesmo modelo serve de sino de comporta (o do átrio,
que alterna a água do pátio) e dos três sinos laterais do Salão dos Sinos (os do chefe).

  - Base de pedra baixa (0,2 m), rachada, com lajes desencontradas.
  - Dois pilares chanfrados sobre bases de pedra (x = ±1,05; z = 0). O da direita está torto: o pé
    escorregou na base e o topo pende para fora (calçado com uma cunha). A travessa do sino (ao longo
    de x) passa por cima dos dois; em cima de cada pilar uma viga deitada ao longo de z (hari), em
    balanço para a frente, e entre elas, na frente, a travessa do badalo.
  - O telhado caiu: sobraram dois caibros quebrados, a viga da cumeeira partida apoiada no pilar da
    esquerda e telhas no chão.
  - O sino (boca de 0,91 m, corpo de 1,2 m e a alça de dois dragões) pende do meio da travessa por um
    estribo de ferro e um pino ao longo de x, que passa no arco da alça. Faixas verticais, tetas e o
    assento de bater (lótus) virado para a frente (+z), onde o badalo bate. Verdete forte.
  - O badalo (tronco de 0,92 m deitado ao longo de z, apontando para o sino) pende da travessa da
    frente por quatro cordas que saem da mesma linha (y = STRIKER_PIVOT_Y, z = STRIKER_PIVOT_Z): um
    pêndulo rígido num eixo só. Uma tira de pano laranja amarrada no tronco e a corda de puxar
    laranja (o que é interativo é laranja).
  - Maré até ~1,0 m: pedra e madeira molhadas, faixa de sal, cracas e algas.

Nós soltos, na mesma origem da peça (o jogo gira, como em TIDE_BELL, world/tide-bells.ts):
  sunken-bell_striker  o badalo, as cordas, a tira e a corda de puxar. Pivô
                       (0, STRIKER_PIVOT_Y, STRIKER_PIVOT_Z), eixo x. rotation.x < 0 puxa para a frente
                       (+z, para a Nagi); > 0 leva ao sino (encosta com ≈ +2°).
  sunken-bell_bell     o sino e a alça. Pivô no pino (0, BELL_PIVOT_Y, 0), eixo x. rotation.x > 0 leva a
                       boca para trás (-z): é para lá que a pancada empurra.
A Nagi bate parada em (0, 0, NAGI_Z) = 1,8 m à frente, olhando para -z.

Colisão (sólidos convexos): a base, os dois pilares, as vigas de cima e o sino (prisma de oito lados
do tamanho da boca; a Nagi dá a volta). O badalo não tem colisão.

Rodar:  blender -b -P tools/blender/build-sunken-bell.py   (ou: npm run assets:build -- sunken-bell)
Gera:   assets-src/sunken-bell.blend, frontend/public/assets/models/sunken-bell.glb,
        docs/previews/sunken-bell.png e os closes sunken-bell-*.png (sino, badalo, balanço)
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib import temple_wear as W  # noqa: E402
from lib.architecture import Building, _emit, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- base e estrutura ----------
BASE_X, BASE_Z, BASE_Y = 1.45, 0.85, 0.2     # base de pedra: meia largura, meia profundidade, topo
POST_X = 1.05                                # eixo dos pilares
POST = 0.24
LEAN = (0.1, -0.03)                          # o pilar da direita: quanto o eixo anda (x, z) por metro de altura
BEAM_Y0 = 2.3                                # face de baixo da travessa do sino (topo dos pilares)
BEAM_Y1 = 2.52                               # topo da travessa = face de baixo das hari e da travessa do badalo
HARI_Y1 = 2.7
HARI_Z = (-0.55, 1.3)
# ---------- sino ----------
MOUTH = BASE_Y + 0.5                         # boca do sino
BELL_H = 1.2
BELL_PROFILE = [
    (0.455, 0.0), (0.462, 0.05), (0.452, 0.10),        # aba da boca
    (0.418, 0.115), (0.412, 0.52),                      # zona de baixo, com o assento de bater
    (0.428, 0.53), (0.428, 0.60),                       # faixa do meio
    (0.405, 0.61), (0.392, 0.96),                       # zona das tetas
    (0.405, 0.97), (0.405, 1.02),                       # faixa de cima
    (0.385, 1.03), (0.36, 1.10), (0.29, 1.16), (0.15, BELL_H), (0.0, BELL_H + 0.012),
]
BELL_SHARP = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
BELL_TOP = MOUTH + BELL_H
BELL_PIVOT_Y = BELL_TOP + 0.1                # pino de ferro ao longo de x, no arco da alça
# ---------- badalo ----------
LOG_Y = MOUTH + 0.4                          # eixo do tronco, na altura do assento de bater
LOG_R = 0.075
STRIKER_PIVOT_Y = BEAM_Y1                    # face de baixo da travessa do badalo
STRIKER_PIVOT_Z = 0.93
LOG_Z = (0.47, 1.39)                         # da ponta que bate (4 cm do assento) até o rabo
LOOPS_Z = (0.65, 1.21)
EYES_X = 0.09
NAGI_Z = 1.8
TIDE = 1.0
SALT = 0.08


def bell_r(h):
    for (r0, h0), (r1, h1) in zip(BELL_PROFILE, BELL_PROFILE[1:]):
        if h0 <= h <= h1 and h1 > h0:
            return r0 + (r1 - r0) * (h - h0) / (h1 - h0)
    return BELL_PROFILE[-1][0]


def revolve_inside(b, mat, prof, n=14):
    """Oco do sino visto de baixo: superfície de revolução com as faces para dentro."""
    step = 2 * math.pi / n

    def ring(r, y):
        return [Vector((max(r, 1e-4) * math.sin((j + 0.5) * step), y, max(r, 1e-4) * math.cos((j + 0.5) * step)))
                for j in range(n)]

    for (ra, ya), (rc, yc) in zip(prof, prof[1:]):
        P = [ring(ra, ya), ring(rc, yc)]
        UV = [[(j * 2 * math.pi * ra / n / T, ya / T) for j in range(n + 1)],
              [(j * 2 * math.pi * rc / n / T, yc / T) for j in range(n + 1)]]
        nr, ny = -(yc - ya), rc - ra
        a = P[0][0]
        radial = Vector((a.x, 0, a.z)).normalized()
        face = (P[0][0] + P[0][1] + P[1][0]) / 3
        AD.grid(b, mat, P, UV, smooth=True, closed=True, inside=face - (radial * nr + UP * ny) * 0.5)


def teat(b, ang, y, r_body, size=0.03, k=5):
    """Teta (chichi): botão de bronze saindo da superfície, na direção `ang` (de +z para +x)."""
    d = Vector((math.sin(ang), 0, math.cos(ang)))
    side = UP.cross(d).normalized()
    c = Vector((0, y, 0)) + d * (r_body - 0.004)

    def ring(rad, lift):
        return [c + d * lift + (side * math.cos(2 * math.pi * j / k) + UP * math.sin(2 * math.pi * j / k)) * rad
                for j in range(k)]

    P = [ring(size, 0.0), ring(size * 0.8, size * 0.85)]
    UV = [[(j / k * 0.1, 0.0) for j in range(k + 1)], [(j / k * 0.1, 0.03) for j in range(k + 1)]]
    AD.grid(b, S.BRONZE, P, UV, smooth=True, closed=True, inside=c - d * 0.1)
    apex = c + d * (size * 1.35)
    mb = b.mb(S.BRONZE)
    for j in range(k):
        p, q = P[1][j], P[1][(j + 1) % k]
        _emit(mb, [p, q, apex], [(0, 0), (0.02, 0), (0.01, 0.02)], (p + q) / 2 - c, smooth=True)


def bell(b):
    """Bonshō torneado: aba, faixas, faixas verticais, tetas, o assento de bater na frente e a alça de dragões."""
    m = MOUTH
    AD.lathe(b, S.BRONZE, 0.0, 0.0, [(r, m + h) for r, h in BELL_PROFILE], n=14, sharp=BELL_SHARP)
    revolve_inside(b, S.BRONZE, [(0.455, m), (0.395, m), (0.375, m + 0.55), (0.0, m + 0.6)])
    with b.details():
        # Faixas verticais nas diagonais (o assento de bater fica no painel da frente, livre)
        hs = [0.115, 0.3, 0.52, 0.61, 0.8, 0.97]
        outer = [(bell_r(h) + 0.012, m + h) for h in hs]
        inner = [(bell_r(h) - 0.03, m + h) for h in reversed(hs)]
        for ang in (0.25 * math.pi, 0.75 * math.pi, 1.25 * math.pi, 1.75 * math.pi):
            AD.extrude(b, S.BRONZE, outer + inner, (0, 0, 0), (math.sin(ang), 0, math.cos(ang)), (0, 1, 0), 0.05)
        # Tetas: 2 x 3 em cada um dos quatro painéis de cima
        for panel in range(4):
            mid = panel * math.pi / 2
            for da in (-0.22, 0.22):
                for h in (0.7, 0.8, 0.9):
                    teat(b, mid + da, m + h, bell_r(h))
        # Assento de bater em lótus, na frente
        h = LOG_Y - m
        lotus = [((0.085 if j % 2 == 0 else 0.066) * math.cos(math.pi * j / 8),
                  (0.085 if j % 2 == 0 else 0.066) * math.sin(math.pi * j / 8)) for j in range(16)]
        boss = [(0.035 * math.cos(math.pi * j / 3), 0.035 * math.sin(math.pi * j / 3)) for j in range(6)]
        r = bell_r(h)
        AD.extrude(b, S.BRONZE, lotus, (0, LOG_Y, r + 0.004), (1, 0, 0), (0, 1, 0), 0.03)
        AD.extrude(b, S.BRONZE, boss, (0, LOG_Y, r + 0.02), (1, 0, 0), (0, 1, 0), 0.03)
        # Uma rachadura descendo da boca (o sino ainda toca, mas está velho)
        rng = random.Random(4)
        pts = [(0.6, m + 0.02)]
        while pts[-1][1] < m + 0.42:
            pts.append((pts[-1][0] + rng.uniform(-0.06, 0.06), pts[-1][1] + rng.uniform(0.06, 0.12)))
        for (a0, y0), (a1, y1) in zip(pts, pts[1:]):
            P = [Vector((math.sin(a) * (bell_r(y - m) + 0.003), y, math.cos(a) * (bell_r(y - m) + 0.003))) for a, y in ((a0, y0), (a1, y1))]
            t0 = Vector((math.cos(a0), 0, -math.sin(a0))) * 0.008
            t1 = Vector((math.cos(a1), 0, -math.sin(a1))) * 0.005
            b.quad(S.BASALT, [P[0] - t0, P[0] + t0, P[1] + t1, P[1] - t1], out=(math.sin(a0), 0, math.cos(a0)))
    # Alça de dois dragões, no plano y-z (o pino passa ao longo de x pelo arco)
    dragon = [(0.17, 0.0), (0.17, 0.1), (0.205, 0.105), (0.245, 0.125), (0.235, 0.145), (0.19, 0.15),
              (0.17, 0.175), (0.13, 0.195), (0.1, 0.18), (0.06, 0.2), (0.0, 0.185),
              (-0.06, 0.2), (-0.1, 0.18), (-0.13, 0.195), (-0.17, 0.175), (-0.19, 0.15), (-0.235, 0.145),
              (-0.245, 0.125), (-0.205, 0.105), (-0.17, 0.1), (-0.17, 0.0),
              (-0.09, 0.0), (-0.09, 0.09), (-0.05, 0.125), (0.05, 0.125), (0.09, 0.09), (0.09, 0.0)]
    AD.extrude(b, S.BRONZE, dragon, (0, BELL_TOP - 0.02, 0), (0, 0, 1), (0, 1, 0), 0.08)


def hanger(b):
    """Pino de ferro (no arco da alça, ao longo de x) e o estribo que sobe até a travessa."""
    y = BELL_PIVOT_Y
    AD.rope(b, S.DARK, [(-0.08, y, 0), (0.08, y, 0)], 0.016, n=6, caps=True)
    for s in (1, -1):
        b.box(S.DARK, (s * 0.06 - 0.01, y - 0.03, -0.035), (s * 0.06 + 0.01, BEAM_Y0, 0.035), faces='xXzZy')
    b.box(S.DARK, (-0.09, BEAM_Y0 - 0.02, -0.08), (0.09, BEAM_Y0, 0.08), faces='xXzZy')


def striker(b):
    """Tronco de bater deitado em z, cintas de ferro, quatro cordas dos olhais, a tira e a corda de puxar."""
    z0, z1 = LOG_Z
    r = LOG_R
    AD.rope(b, S.WOOD, [(0, LOG_Y, z0), (0, LOG_Y, z0 + 0.3), (0, LOG_Y, z1 - 0.3), (0, LOG_Y, z1)],
            [r * 0.92, r, r, r * 0.95], n=8, caps=True)
    for za in (z0 + 0.03, z1 - 0.07):
        AD.rope(b, S.DARK, [(0, LOG_Y, za), (0, LOG_Y, za + 0.04)], r + 0.008, n=8, caps=True)
    top = Vector((0, STRIKER_PIVOT_Y - 0.02, STRIKER_PIVOT_Z))
    for zl in LOOPS_Z:
        for s in (1, -1):
            a = top + Vector((s * EYES_X, 0, 0))
            c = Vector((s * 0.025, LOG_Y + r * 0.6, zl))
            AD.rope(b, S.THATCH, [a, a.lerp(c, 0.5), c], 0.013, n=4, twist=1.5)
        loop = [(0.0 + (r + 0.014) * math.sin(2 * math.pi * k / 8), LOG_Y + (r + 0.014) * math.cos(2 * math.pi * k / 8), zl)
                for k in range(9)]
        AD.rope(b, S.THATCH, loop, 0.015, n=4, twist=1.5)
    # Tira de pano laranja amarrada no meio do tronco, com as duas pontas caindo
    zt = STRIKER_PIVOT_Z
    band = [((r + 0.012) * math.sin(2 * math.pi * k / 8), LOG_Y + (r + 0.012) * math.cos(2 * math.pi * k / 8), zt)
            for k in range(9)]
    AD.rope(b, S.PAPER, band, 0.016, n=4)
    for dz, dx in ((-0.03, 0.02), (0.035, -0.015)):
        p = Vector((0.0, LOG_Y - r - 0.01, zt + dz))
        q = p + Vector((dx, -0.28, dz * 0.6))
        side = Vector((1, 0, 0)) * 0.025
        b.quad(S.PAPER, [p - side, p + side, q + side * 0.8, q - side * 0.8], out=(0, 0, 1))
        b.quad(S.PAPER, [p - side, p + side, q + side * 0.8, q - side * 0.8], out=(0, 0, -1))
    # Corda de puxar laranja, do rabo até a altura da mão, com a borla
    zp = z1 - 0.1
    y_end = 0.72
    AD.rope(b, S.PAPER, [(0, LOG_Y - r, zp), (0.01, LOG_Y - 0.25, zp + 0.01), (0, y_end, zp)], 0.016, n=5, twist=1.5)
    AD.lathe(b, S.PAPER, 0.0, zp, [(0.02, y_end + 0.015), (0.036, y_end - 0.04), (0.04, y_end - 0.16), (0.0, y_end - 0.18)], n=6)


def base(b, rng):
    """Base de pedra baixa, de lajes desencontradas, com uma rachadura e um canto afundado."""
    x0, x1, z0, z1 = -BASE_X, BASE_X, -BASE_Z, BASE_Z
    W.sbox(b, S.STONE, (x0, 0, z0), (x1, BASE_Y, z1), faces='xXzZ', splits=(0.0,))
    # Topo em lajes (granito), três faixas desencontradas; a do canto da frente à direita afundou
    zs = [z0, -0.25, 0.35, z1]
    for i, (za, zc) in enumerate(zip(zs, zs[1:])):
        xs = [x0, -0.4 + 0.3 * i, x1] if i != 1 else [x0, 0.15, x1]
        for j, (xa, xc) in enumerate(zip(xs, xs[1:])):
            dy = -0.035 if (i == 2 and j == 1) else rng.uniform(-0.008, 0.008)
            b.box(S.GRANITE, (xa + 0.008, BASE_Y - 0.05 + dy, za + 0.008), (xc - 0.008, BASE_Y + dy, zc - 0.008), along='x',
                  faces='Y' + ('xXzZ' if dy < -0.02 else ''))
    b.col_box((x0, 0, z0), (x1, BASE_Y, z1))
    with b.details():
        W.crack(b, rng, W.along_x(z1 + 0.002), (0, 0, 1), 0.7, BASE_Y - 0.01, 0.01)


def posts(b, rng):
    for s in (-1, 1):
        x = s * POST_X
        lean = LEAN if s > 0 else (0.0, 0.0)
        foot = (x + (0.05 if s > 0 else 0.0), 0.0)
        AD.stone_base(b, foot[0], foot[1], BASE_Y - 0.02, BASE_Y + 0.14, POST * 1.15, POST * 0.8, n=8, mat=S.GRANITE)
        y0, y1 = BASE_Y + 0.12, BEAM_Y0 if s < 0 else BEAM_Y0 - 0.02
        fx, fz = foot[0] - lean[0] * y0, foot[1] - lean[1] * y0
        AD.column(b, S.DARK, fx, fz, y0, y1, POST / 2, POST / 2 * 0.92, shape='chamfer', lean=lean)
        top = (fx + lean[0] * y1, fz + lean[1] * y1)
        xa, xc = sorted((foot[0], top[0]))
        za, zc = sorted((foot[1], top[1]))
        b.col_box((xa - POST / 2, BASE_Y, za - POST / 2), (xc + POST / 2, BEAM_Y0, zc + POST / 2))
        if s > 0:
            with b.details():
                # Cunha de madeira calçando o pé que escorregou
                AD.extrude(b, S.WOOD, [(-0.12, 0), (0.12, 0), (-0.12, 0.08)], (foot[0] - 0.18, BASE_Y + 0.13, 0.0),
                           (1, 0, 0), (0, 1, 0), 0.16)


def frame(b, rng):
    """Travessa do sino (levemente torta, acompanhando o pilar), hari em balanço e travessa do badalo."""
    W.beam_box(b, S.DARK, (-POST_X - 0.3, BEAM_Y0 + 0.11, 0), (POST_X + 0.3 + 0.02, BEAM_Y0 + 0.11 - 0.025, -0.01), 0.16, 0.22)
    for s in (-1, 1):
        x = s * POST_X + (0.2 if s > 0 else 0.0)
        b.box(S.DARK, (x - 0.08, BEAM_Y1, HARI_Z[0]), (x + 0.08, HARI_Y1, HARI_Z[1]), along='z')
    z = STRIKER_PIVOT_Z
    b.box(S.DARK, (-POST_X + 0.08, BEAM_Y1, z - 0.07), (POST_X + 0.14, HARI_Y1, z + 0.07), along='x', faces='yzZ')
    b.col_box((-POST_X - 0.3, BEAM_Y0, -0.12), (POST_X + 0.35, BEAM_Y1, 0.12))
    b.col_box((-POST_X - 0.08, BEAM_Y1, HARI_Z[0]), (POST_X + 0.28, HARI_Y1, HARI_Z[1]))
    with b.details():
        # Olhais de ferro de onde saem as cordas do badalo (no eixo do giro)
        for s in (1, -1):
            b.box(S.DARK, (s * EYES_X - 0.015, STRIKER_PIVOT_Y - 0.03, z - 0.025), (s * EYES_X + 0.015, STRIKER_PIVOT_Y, z + 0.025),
                  faces='xXzZy')
        # Mão-francesa que sobrou do lado esquerdo
        AD.chamfer_beam(b, S.DARK, (-POST_X + 0.08, 1.85, 0), (-POST_X + 0.5, BEAM_Y0 + 0.01, 0), 0.09, 0.09, cut=0.2)
        # Shimenawa podre na frente da travessa do sino, com dois shide
        zf = 0.13
        xs = [-0.85 + 1.7 * k / 8 for k in range(9)]
        AD.rope(b, S.THATCH, [(x, BEAM_Y0 - 0.02 - 0.09 * math.sin(math.pi * (x + 0.85) / 1.7), zf) for x in xs], 0.03, n=5,
                twist=2.0, caps=True)
        for x in (-0.5, 0.45):
            AD.shide(b, x, BEAM_Y0 - 0.06 - 0.09 * math.sin(math.pi * (x + 0.85) / 1.7), zf + 0.02, length=0.28, width=0.05, steps=3)


def ruin(b, rng):
    """O telhado que caiu: caibros quebrados nas hari, a viga da cumeeira partida e telhas no chão."""
    with b.details():
        for s, z, L, dy in ((-1, -0.35, 0.7, 0.25), (-1, 0.6, 0.5, 0.18), (1, 0.2, 0.55, 0.2)):
            x = s * POST_X + (0.2 if s > 0 else 0.0)
            W.beam_box(b, S.DARK, (x, HARI_Y1 + 0.04, z), (x - s * L, HARI_Y1 + 0.04 + dy, z + rng.uniform(-0.1, 0.1)), 0.08, 0.09)
        # Cumeeira partida: uma ponta no chão, a outra na base, encostada no pilar da esquerda por trás
        W.beam_box(b, S.DARK, (-BASE_X - 0.6, 0.14, -1.25), (-POST_X + 0.05, BASE_Y + 1.05, -0.2), 0.16, 0.18)
        for _ in range(8):
            U, V, Wv = W.rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-0.1, 0.1), pitch=rng.uniform(-0.1, 0.1))
            x = rng.choice((rng.uniform(-2.1, -1.5), rng.uniform(1.55, 2.1)))
            W.obox(b, S.TILE, (x, 0.05, rng.uniform(-1.2, 0.8)), (U, V, Wv), (rng.uniform(0.1, 0.15), 0.015, rng.uniform(0.09, 0.12)),
                   faces='xXYzZ')
        for _ in range(4):
            W.rock(b, rng, rng.uniform(-2.0, 2.0), rng.choice((-1.15, 1.2)) + rng.uniform(-0.1, 0.1), 0.025, size=rng.uniform(0.7, 1.2))


def tidal_life(b, rng):
    with b.details():
        for P, u0, u1, n in ((W.along_x(BASE_Z + 0.001), -BASE_X, BASE_X, (0, 0, 1)), (W.along_x(-BASE_Z - 0.001), -BASE_X, BASE_X, (0, 0, -1)),
                             (W.along_z(BASE_X + 0.001), -BASE_Z, BASE_Z, (1, 0, 0)), (W.along_z(-BASE_X - 0.001), -BASE_Z, BASE_Z, (-1, 0, 0))):
            W.barnacles(b, rng, P, n, u0 + 0.05, u1 - 0.05, 0.02, BASE_Y - 0.03, int((u1 - u0) * 4), size=(0.014, 0.024))
        # Nos pilares: cracas embaixo, a faixa de sal e algas penduradas da linha
        for s in (-1, 1):
            x = s * POST_X + (0.06 if s > 0 else 0.0)
            for k in range(10):
                a = rng.uniform(0, 2 * math.pi)
                r = POST / 2 + 0.006
                y = BASE_Y + 0.15 + (TIDE - BASE_Y - 0.25) * rng.random() ** 1.5
                W.barnacle(b, rng, (x + r * math.cos(a), y, r * math.sin(a)), (math.cos(a), 0, math.sin(a)), rng.uniform(0.014, 0.024))
            for a in (0.3, 2.2, 4.1):
                p = Vector((x + (POST / 2 + 0.006) * math.cos(a), TIDE, (POST / 2 + 0.006) * math.sin(a)))
                W.weed(b, rng, p, (math.cos(a), 0, math.sin(a)), rng.uniform(0.2, 0.35), 0.06)
        for _ in range(4):
            W.patch(b, rng, S.THATCH, (rng.uniform(-1.2, 1.2), BASE_Y + 0.002, rng.uniform(-0.7, 0.7)), UP, rng.uniform(0.15, 0.3), lift=0.004)


def build():
    rng = random.Random(17)
    b = Building('sunken-bell')
    base(b, rng)
    posts(b, rng)
    frame(b, rng)
    hanger(b)
    ruin(b, rng)
    tidal_life(b, rng)
    with b.node('bell'):
        bell(b)
    rim = [(0.47 * math.cos(math.pi * (k + 0.5) / 4), 0.47 * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]
    b.col_prism(rim, MOUTH - 0.3 if MOUTH - 0.3 > BASE_Y else BASE_Y, BELL_TOP)
    with b.node('striker'):
        striker(b)
    return b


def orange(p, c):
    """O papel do badalo (tira e corda de puxar) é laranja; os shide da travessa ficam brancos."""
    return p.z > 0.4


def bronze_tint(piece, mat, p, n, c):
    """Verdete mais forte que o padrão: o sino passou anos debaixo d'água."""
    if mat != S.BRONZE:
        return None
    m = W.noise(p, 3.2, seed=21)
    drip = W.noise(Vector((p.x * 3.0, p.y * 0.4, p.z * 3.0)), 2.0, seed=5)
    low = 1.0 - min(1.0, max(0.0, (p.y - MOUTH) / 0.7))
    k = min(1.0, max(0.0, 0.25 + 1.2 * (m - 0.4) + 0.9 * max(0.0, drip - 0.5) + 0.35 * low))
    return W.mix(W.BRONZE_CLEAN, W.VERDIGRIS, k)


TINT_ALL = W.make_tint(tide=TIDE, salt=SALT, orange=orange, dry_wood=(0.62, 0.6, 0.55), wet_wood=(0.42, 0.46, 0.38),
                       seaweed=lambda p, c: c.y < TIDE + 0.05, extra=bronze_tint)


if __name__ == '__main__':
    BUILT = build()
    CLOSE = [
        ('bell', dict(az=25, el=-4, center=(0.0, MOUTH + 0.7, 0.0), size=2.0)),
        ('striker', dict(az=90, el=4, center=(0.0, 1.5, 0.6), size=2.8)),
        ('front', dict(az=12, el=8, center=(0.0, 1.4, 0.4), size=3.6)),
    ]
    finish(BUILT, budget=3500, closeups=CLOSE, tint=TINT_ALL, color_steps=32)
    shots = [
        ('swing-pulled', dict(az=90, el=4, center=(0.0, 1.5, 0.6), size=2.8, piece='sunken-bell'),
         lambda: W.turn_node('sunken-bell_striker', (0, STRIKER_PIVOT_Y, STRIKER_PIVOT_Z), -30)),
        ('swing-hit', dict(az=90, el=4, center=(0.0, 1.5, 0.6), size=2.8, piece='sunken-bell'),
         lambda: (W.turn_node('sunken-bell_striker', (0, STRIKER_PIVOT_Y, STRIKER_PIVOT_Z), 2.5),
                  W.turn_node('sunken-bell_bell', (0, BELL_PIVOT_Y, 0), 6))),
    ]
    W.render_shots('sunken-bell', shots)
    print(f'SUNKEN_BELL pivo_badalo=(0, {STRIKER_PIVOT_Y:.3f}, {STRIKER_PIVOT_Z:.3f}) pivo_sino=(0, {BELL_PIVOT_Y:.3f}, 0) '
          f'tronco_y={LOG_Y:.3f} boca={MOUTH:.2f} topo_sino={BELL_TOP:.2f} nagi=(0, 0, {NAGI_Z})')
