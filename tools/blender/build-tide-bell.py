"""
Sino da maré: sino de bronze pequeno, num pórtico baixo de vila de pescadores, na beira do Alagado.
A Nagi bate nele com o tronco de madeira (shumoku) e a maré corre para a próxima virada (fase 4).
É o irmão menor e rústico da torre do sino (build-bell-tower.py).

  - Dois postes chanfrados de madeira gasta de sal (x = ±0,8 m, z = 0) sobre pedras de pé, com mãos-
    francesas; a travessa do sino (ao longo de x) entre os postes; em cima de cada poste uma viga
    deitada ao longo de z (hari), em balanço para a frente; entre as duas, na frente, a travessa do
    badalo. Telhadinho de tábuas de duas águas, com ripas e duas pedras em cada água.
  - Tablado de tábuas sobre dormentes e pedras, de 2,2 x 1,0 m e 0,2 m de altura, debaixo do pórtico.
  - O sino (≈0,61 m com a alça, boca de 0,45 m) pende do meio da travessa por um estribo de ferro e
    um pino ao longo de x, que passa no arco da alça. Faixas verticais, tetas e o assento de bater
    (lótus) virado para a frente, onde o badalo bate.
  - O badalo (um tronco de 0,8 m deitado ao longo de z, apontando para o sino) pende da travessa da
    frente por quatro fios de corda que saem todos da mesma linha (y = 2,0, z = 0,66): visto de lado
    é um "Λ", visto de frente um "V". Assim ele é um pêndulo rígido em torno de um eixo só.
  - Corda de palha (shimenawa) com duas tiras de papel (shide) na frente da travessa do sino.

Nós soltos, na mesma origem da peça (o jogo gira):
  tide-bell_striker  o badalo, as cordas e a corda de puxar. Pivô (0, STRIKER_PIVOT_Y, STRIKER_PIVOT_Z),
                     eixo x. rotation.x < 0 puxa para a frente (+z, para a Nagi; até -25° a ponta
                     não chega no peito dela); > 0 leva ao sino (encosta com ≈ +3°).
  Cor de vértice (`finish(tint=...)`): verdete no sino e o cinza do sal na madeira.
  tide-bell_bell     o sino e a alça. Pivô no pino (0, BELL_PIVOT_Y, 0), eixo x. rotation.x > 0 leva a
                     boca para trás (-z): é para lá que a pancada empurra.

Colisão (sólidos convexos): o tablado e os dois postes. O sino, o badalo e o telhado não têm colisão
(ver BELL_COL e ROOF_COL). A Nagi bate do lado da frente:
parada em (0, 0, NAGI_Z), olhando para -z; daí para a frente não há nada.

Rodar:  blender -b -P tools/blender/build-tide-bell.py   (ou: npm run assets:build -- tide-bell)
Gera:   assets-src/tide-bell.blend, frontend/public/assets/models/tide-bell.glb,
        docs/previews/tide-bell.png (e os closes -bell, -striker, -front e -swing: badalo puxado e sino
        balançando, girados nos pivôs, para conferir os eixos)
"""
import inspect
import math
import os
import random
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _emit, finish  # noqa: E402
from lib.textures import fbm2  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- planta e alturas ----------
DECK_X, DECK_Z = 1.1, 0.5          # meia largura e meia profundidade do tablado
DECK_Y = 0.2                       # topo do tablado
POST_X = 0.8                       # eixo dos postes (x = ±0,8, z = 0)
POST = 0.16                        # lado do poste (e da colisão)
POST_TOP = 2.0                     # topo dos postes: as vigas de cima (hari) apoiam aqui
BEAM_Y0 = 1.86                     # face de baixo da travessa do sino (vai até POST_TOP)
PLATE = 2.12                       # topo das hari e da travessa do badalo: o telhado apoia aqui
HARI_Z = (-0.6, 1.0)             # as hari, em balanço para a frente (cobrem o badalo)
ROOF_PITCH = math.radians(24)
ROOF = dict(S.ROOF_BOARD, overhang=0.25, verge=0.2, pitch=ROOF_PITCH, thickness=0.08, ridge=(0.14, 0.05),
            rafter=(0.07, 0.08, 0.5))
# Telhado sem colisão: com um sólido a 2,03 m ela não subia mais no tablado (o degrau automático precisa de
# 0,4 m livres acima da cabeça, e o tablado inteiro fica debaixo do telhado). Pulando ali, a cabeça passa
# pelo telhado. True volta o sólido (do beiral à cumeeira, fundo em ROOF_COL_Y)
ROOF_COL = False
ROOF_COL_Y = 2.03

# ---------- sino ----------
MOUTH = 1.18                       # boca do sino
# Perfil (raio, altura sobre a boca), de baixo para cima: o da torre do sino, reduzido e mais simples
BELL_PROFILE = [
    (0.225, 0.0), (0.229, 0.025), (0.224, 0.05),        # aba da boca
    (0.207, 0.057), (0.204, 0.26),                      # zona de baixo, com o assento de bater
    (0.212, 0.265), (0.212, 0.30),                      # faixa do meio, em relevo
    (0.200, 0.305), (0.194, 0.47),                      # zona das tetas
    (0.201, 0.475), (0.19, 0.49),                       # faixa de cima
    (0.15, 0.515), (0.08, 0.53), (0.0, 0.535),          # ombro e coroa
]
BELL_SHARP = (2, 3, 4, 5, 6, 7, 8, 9, 10)
BELL_TOP = MOUTH + 0.525           # base da alça (um pouco abaixo da coroa)
BELL_PIVOT_Y = BELL_TOP + 0.03     # pino de ferro ao longo de x, no arco da alça
# ---------- badalo ----------
LOG_Y = MOUTH + 0.18               # eixo do tronco, na altura do assento de bater
LOG_R = 0.06
LOG_Z = (0.26, 1.06)               # da ponta que bate (4 cm do assento de lótus) até o rabo
STRIKER_PIVOT_Y = POST_TOP         # face de baixo da travessa do badalo, onde as cordas prendem
STRIKER_PIVOT_Z = 0.66             # meio do tronco (o centro de massa fica debaixo do pivô)
LOOPS_Z = (0.42, 0.90)             # laços das cordas no tronco
EYES_X = 0.07                      # olhais na travessa (x = ±0,07): as quatro cordas saem deles
# ---------- onde a Nagi bate ----------
NAGI_Z = 1.7                       # parada em (0, 0, 1,7), olhando para -z
# O sino sem colisão (pedido): ela atravessa o sino andando pelo meio do tablado. True põe um prisma de
# oito lados do tamanho da boca, do tablado à travessa (como na torre do sino); o badalo fica sem colisão
BELL_COL = False


def bell_r(h):
    """Raio de fora do sino a `h` metros acima da boca (interpolado no perfil)."""
    for (r0, h0), (r1, h1) in zip(BELL_PROFILE, BELL_PROFILE[1:]):
        if h0 <= h <= h1 and h1 > h0:
            return r0 + (r1 - r0) * (h - h0) / (h1 - h0)
    return BELL_PROFILE[-1][0]


def revolve_inside(b, mat, prof, n=16):
    """Oco do sino visto de baixo: superfície de revolução com as faces para dentro (como na torre)."""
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


def teat(b, ang, y, r_body, size=0.016, k=5):
    """Teta (chichi): botão de bronze saindo da superfície, na direção `ang` (de +z para +x)."""
    d = Vector((math.sin(ang), 0, math.cos(ang)))
    side = UP.cross(d).normalized()
    c = Vector((0, y, 0)) + d * (r_body - 0.003)

    def ring(rad, lift):
        return [c + d * lift + (side * math.cos(2 * math.pi * j / k) + UP * math.sin(2 * math.pi * j / k)) * rad
                for j in range(k)]

    P = [ring(size, 0.0), ring(size * 0.8, size * 0.85)]
    UV = [[(j / k * 0.05, 0.0) for j in range(k + 1)], [(j / k * 0.05, 0.015) for j in range(k + 1)]]
    AD.grid(b, S.BRONZE, P, UV, smooth=True, closed=True, inside=c - d * 0.1)
    apex = c + d * (size * 1.35)
    mb = b.mb(S.BRONZE)
    for j in range(k):
        p, q = P[1][j], P[1][(j + 1) % k]
        _emit(mb, [p, q, apex], [(0, 0), (0.01, 0), (0.005, 0.01)], (p + q) / 2 - c, smooth=True)


def bell(b):
    """
    Sino torneado: aba, faixas em relevo, quatro faixas verticais, tetas nos quatro painéis de cima,
    o assento de bater em lótus na frente (+z) e a alça em arco no plano y-z (o pino passa ao longo
    de x). Oco por dentro.
    """
    m = MOUTH
    AD.lathe(b, S.BRONZE, 0.0, 0.0, [(r, m + h) for r, h in BELL_PROFILE], n=14, sharp=BELL_SHARP)
    revolve_inside(b, S.BRONZE, [(0.225, m), (0.196, m), (0.186, m + 0.3), (0.0, m + 0.33)], n=14)
    with b.details():
        # Faixas verticais (kesa-dasuki) nas diagonais, para não cair no assento de bater
        hs = [0.057, 0.26, 0.305, 0.47]
        outer = [(bell_r(h) + 0.006, m + h) for h in hs]
        inner = [(bell_r(h) - 0.015, m + h) for h in reversed(hs)]
        for ang in (0.25 * math.pi, 0.75 * math.pi, 1.25 * math.pi, 1.75 * math.pi):
            AD.extrude(b, S.BRONZE, outer + inner, (0, 0, 0), (math.sin(ang), 0, math.cos(ang)), (0, 1, 0), 0.026)
        # Tetas: 2 x 2 em cada painel de cima, entre as faixas
        for panel in range(4):
            mid = panel * math.pi / 2
            for da in (-0.2, 0.2):
                for h in (0.36, 0.42):
                    teat(b, mid + da, m + h, bell_r(h))
        # Assento de bater (tsukiza) em lótus, na frente, onde o badalo encosta
        h = LOG_Y - m
        lotus = [((0.048 if j % 2 == 0 else 0.037) * math.cos(math.pi * j / 6),
                  (0.048 if j % 2 == 0 else 0.037) * math.sin(math.pi * j / 6)) for j in range(12)]
        boss = [(0.02 * math.cos(math.pi * j / 3), 0.02 * math.sin(math.pi * j / 3)) for j in range(6)]
        r = bell_r(h)
        AD.extrude(b, S.BRONZE, lotus, (0, LOG_Y, r + 0.002), (1, 0, 0), (0, 1, 0), 0.014)
        AD.extrude(b, S.BRONZE, boss, (0, LOG_Y, r + 0.01), (1, 0, 0), (0, 1, 0), 0.014)
    # Alça (ryūzu simplificada): arco no plano y-z, por onde passa o pino de ferro
    handle = [(0.075, 0.0), (0.075, 0.04), (0.095, 0.05), (0.09, 0.066), (0.06, 0.085), (0.0, 0.077),
              (-0.06, 0.085), (-0.09, 0.066), (-0.095, 0.05), (-0.075, 0.04), (-0.075, 0.0),
              (-0.034, 0.0), (-0.034, 0.042), (-0.018, 0.056), (0.018, 0.056), (0.034, 0.042), (0.034, 0.0)]
    AD.extrude(b, S.BRONZE, handle, (0, BELL_TOP, 0), (0, 0, 1), (0, 1, 0), 0.05)


def hanger(b):
    """Pino de ferro (no arco da alça, ao longo de x) e o estribo que o prende embaixo da travessa."""
    y = BELL_PIVOT_Y
    AD.rope(b, S.DARK, [(-0.055, y, 0), (0.055, y, 0)], 0.011, n=6, caps=True)
    for s in (1, -1):
        b.box(S.DARK, (s * 0.034 - 0.006, y - 0.022, -0.022), (s * 0.034 + 0.006, BEAM_Y0, 0.022), faces='xXzZy')
        b.box(S.DARK, (s * 0.062 - 0.008, y - 0.014, -0.014), (s * 0.062, y + 0.014, 0.014), faces='xXzZyY')  # cabeça do pino
    b.box(S.DARK, (-0.05, BEAM_Y0 - 0.012, -0.05), (0.05, BEAM_Y0, 0.05), faces='xXzZy')


def striker(b):
    """
    Badalo (shumoku): tronco roliço deitado em z, com cintas de ferro nas pontas, laçado em dois
    pontos; os quatro fios de corda saem dos dois olhais da travessa (mesma linha, o eixo do giro).
    A corda de puxar pende do rabo, do lado da Nagi.
    """
    z0, z1 = LOG_Z
    r = LOG_R
    AD.rope(b, S.WOOD, [(0, LOG_Y, z0), (0, LOG_Y, z0 + 0.3), (0, LOG_Y, z1 - 0.3), (0, LOG_Y, z1)],
            [r * 0.92, r, r, r * 0.95], n=8, caps=True)
    for za in (z0 + 0.025, z1 - 0.06):
        AD.rope(b, S.DARK, [(0, LOG_Y, za), (0, LOG_Y, za + 0.035)], r + 0.007, n=8, caps=True)
    top = Vector((0, STRIKER_PIVOT_Y - 0.02, STRIKER_PIVOT_Z))
    for zl in LOOPS_Z:
        for s in (1, -1):
            a = top + Vector((s * EYES_X, 0, 0))
            c = Vector((s * 0.02, LOG_Y + r * 0.6, zl))
            AD.rope(b, S.THATCH, [a, a.lerp(c, 0.5) + Vector((0, 0, 0)), c], 0.011, n=4, twist=1.5)
        loop = [(0.0 + (r + 0.012) * math.sin(2 * math.pi * k / 8), LOG_Y + (r + 0.012) * math.cos(2 * math.pi * k / 8), zl)
                for k in range(9)]
        AD.rope(b, S.THATCH, loop, 0.013, n=4, twist=1.5)
    # Corda de puxar, do rabo até a altura da mão, com a borla de palha
    zp = z1 - 0.1
    y_end = 0.86
    AD.rope(b, S.THATCH, [(0, LOG_Y - r, zp), (0.008, LOG_Y - 0.25, zp + 0.01), (0, y_end, zp)], 0.014, n=5, twist=1.5)
    AD.lathe(b, S.THATCH, 0.0, zp, [(0.018, y_end + 0.015), (0.032, y_end - 0.04), (0.036, y_end - 0.15),
                                    (0.0, y_end - 0.165)], n=6)


def rock(b, rng, x, z, roof_y, slope_dir):
    """Pedra chata sobre a água do telhado (tronco de pirâmide torto, a base seguindo a água)."""
    rx, rz, h = rng.uniform(0.11, 0.15), rng.uniform(0.09, 0.12), rng.uniform(0.07, 0.1)
    yaw = rng.uniform(0, math.pi)
    c, s = math.cos(yaw), math.sin(yaw)

    def corner(sx, sz, k):
        px, pz = sx * rx * k, sz * rz * k
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, roof_y(pz) - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    top = [(px, roof_y(z) + h * rng.uniform(0.8, 1.0), pz) for px, pz in (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(S.STONE, [base[i], base[j], top[j], top[i]], out=mid)
    b.quad(S.STONE, top, [(p[0] / T, p[2] / T) for p in top], (0, 1, 0))


def deck(b):
    """Tablado de tábuas desencontradas sobre dois dormentes e pedras; pedras de pé sob os postes."""
    rng = random.Random(7)
    n = 5
    w = 2 * DECK_Z / n
    for k in range(n):
        z0 = -DECK_Z + k * w + 0.006
        x0 = -DECK_X + rng.uniform(-0.03, 0.05)
        x1 = DECK_X + rng.uniform(-0.05, 0.03)
        y1 = DECK_Y - rng.uniform(0.0, 0.012)
        b.box(S.WOOD, (x0, y1 - 0.055, z0), (x1, y1, z0 + w - 0.012), along='x', faces='xXzZY')
    for x in (-0.42, 0.42):
        b.box(S.DARK, (x - 0.06, 0.06, -DECK_Z - 0.04), (x + 0.06, DECK_Y - 0.055, DECK_Z + 0.04), along='z', faces='xXzZ')
    # Pedras soltas debaixo dos dormentes e nos cantos
    for x, z in ((-0.42, -0.4), (-0.42, 0.4), (0.42, -0.4), (0.42, 0.4)):
        AD.lathe(b, S.STONE, x + rng.uniform(-0.03, 0.03), z, [(0.13, 0.0), (0.11, 0.05), (0.06, 0.08)], n=5, smooth=False,
                 turn=rng.uniform(0, 1))
    # Pedras de pé dos postes, saindo pelo tablado
    for s in (1, -1):
        AD.stone_base(b, s * POST_X, 0.0, 0.0, DECK_Y + 0.06, 0.24, 0.15, n=8, mat=S.STONE)
    b.col_box((-DECK_X, 0, -DECK_Z), (DECK_X, DECK_Y, DECK_Z))


def frame(b):
    """Postes, travessa do sino, hari em balanço, travessa do badalo e as mãos-francesas."""
    for s in (1, -1):
        x = s * POST_X
        AD.column(b, S.WOOD, x, 0.0, DECK_Y + 0.04, POST_TOP, POST / 2, POST / 2 * 0.9, shape='chamfer')
        b.col_box((x - POST / 2, 0, -POST / 2), (x + POST / 2, PLATE, POST / 2))
        # hari: viga deitada ao longo de z, em cima do poste
        b.box(S.WOOD, (x - 0.06, POST_TOP, HARI_Z[0]), (x + 0.06, PLATE, HARI_Z[1]), along='z')
    # Travessa do sino, passando pelos postes e saindo um palmo de cada lado
    b.box(S.WOOD, (-POST_X - 0.24, BEAM_Y0, -0.065), (POST_X + 0.24, POST_TOP, 0.065), along='x')
    # Travessa do badalo, entre as hari (encaixada), na frente
    z = STRIKER_PIVOT_Z
    b.box(S.WOOD, (-POST_X + 0.06, POST_TOP, z - 0.055), (POST_X - 0.06, PLATE, z + 0.055), along='x', faces='yzZ')
    with b.details():
        # Mãos-francesas: do poste à travessa do sino (em x) e do poste às hari (em z)
        for s in (1, -1):
            x = s * POST_X
            AD.chamfer_beam(b, S.DARK, (x - s * 0.06, 1.5, 0), (x - s * 0.42, BEAM_Y0 + 0.01, 0), 0.07, 0.07, cut=0.2)
            AD.chamfer_beam(b, S.DARK, (x, 1.52, 0.07), (x, POST_TOP + 0.01, 0.52), 0.07, 0.07, cut=0.2)
            AD.chamfer_beam(b, S.DARK, (x, 1.6, -0.07), (x, POST_TOP + 0.01, -0.42), 0.07, 0.07, cut=0.2)
            # Cavilhas de madeira atravessando a travessa e o poste
            b.box(S.DARK, (x - 0.02, BEAM_Y0 + 0.05, -0.08), (x + 0.02, BEAM_Y0 + 0.09, 0.08), along='z', faces='xXyYzZ')
            # Amarra de corda no pé do poste
            AD.lathe(b, S.THATCH, x, 0.0, [(POST / 2 * 1.02, 0.42), (POST / 2 + 0.014, 0.435), (POST / 2 + 0.014, 0.52),
                                           (POST / 2 * 1.02, 0.535)], n=8)
        # Olhais de ferro de onde saem as cordas do badalo (no eixo do giro)
        for s in (1, -1):
            b.box(S.DARK, (s * EYES_X - 0.012, POST_TOP - 0.025, z - 0.02), (s * EYES_X + 0.012, POST_TOP, z + 0.02),
                  faces='xXzZy')


def shimenawa(b):
    """
    Corda de palha (shimenawa) caindo em arco na frente da travessa do sino, de poste a poste, com
    duas tiras de papel (shide) dos lados do sino. Fica acima da alça e longe das cordas do badalo.
    """
    z = 0.065 + 0.03
    y0, sag = POST_TOP - 0.05, 0.07

    def y_at(x):
        t = (x + POST_X - 0.1) / (2 * POST_X - 0.2)
        return y0 - sag * math.sin(math.pi * t)

    xs = [-POST_X + 0.1 + k * (2 * POST_X - 0.2) / 8 for k in range(9)]
    AD.rope(b, S.THATCH, [(x, y_at(x), z) for x in xs], 0.022, n=5, twist=2.0, caps=True)
    for x in (-0.32, 0.32):
        AD.shide(b, x - 0.025, y_at(x) - 0.015, z, along=(1, 0, 0), length=0.24, width=0.05)


def build():
    b = Building('tide-bell')
    deck(b)
    frame(b)
    hanger(b)
    with b.node('bell'):
        bell(b)
    if BELL_COL:
        r = 0.23 / math.cos(math.pi / 8)
        b.col_prism([(r * math.cos(math.pi * (k + 0.5) / 4), r * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)],
                    DECK_Y, BEAM_Y0)
    with b.node('striker'):
        striker(b)
    with b.details():
        shimenawa(b)

    # Telhadinho de tábuas, duas águas (cumeeira em x), com ripas, caibros e pedras
    rect = (-POST_X - 0.06, HARI_Z[0], POST_X + 0.06, HARI_Z[1])
    roof = b.roof(rect, PLATE, ROOF, axis='x', gable_mat=S.WOOD, col=False, detail=True)
    ex, ez = roof['half']
    cz = (HARI_Z[0] + HARI_Z[1]) / 2
    tan = math.tan(ROOF_PITCH)
    th = ROOF['thickness']

    def roof_y(z):
        return roof['eave_y'] + tan * (ez - abs(z - cz))

    rng = random.Random(11)
    for sign in (1, -1):
        zr = cz + sign * ez * 0.45
        y = roof_y(zr) + 0.05
        AD.chamfer_beam(b, S.DARK, (-ex + 0.08, y, zr), (ex - 0.08, y, zr), 0.08, 0.05)
        for x in (-0.5, 0.45):
            rock(b, rng, x + rng.uniform(-0.08, 0.08), zr - sign * 0.16, lambda zz: roof_y(zz) + 0.02, sign)
    # Colisão do telhado (desligada: ver ROOF_COL)
    top = roof['eave_y'] + tan * ez
    if ROOF_COL:
        b.col_extrude([(cz - ez, ROOF_COL_Y), (cz + ez, ROOF_COL_Y), (cz + ez, roof['eave_y']), (cz, top),
                       (cz - ez, roof['eave_y'])], -ex, ex)
    b.roof_info = dict(roof, top=top, th=th, cz=cz)
    return b


# ---------- cor de vértice (finish(tint=...)): verdete no sino, madeira desbotada de sal ----------
BRONZE_CLEAN = (0.95, 0.9, 0.84)  # bronze escurecido, sem verdete
VERDIGRIS = (0.42, 0.95, 0.78)    # verde-azulado do verdete (o verde precisa vencer o marrom da textura)
SALT = (0.9, 0.97, 1.0)           # madeira seca, desbotada de sal (o mesmo tom do tide-post)


def tint(piece, mat, p, n, center=None):
    """
    Multiplicador RGB de cada canto. No sino: manchas grandes de verdete mais escorridos verticais
    (ruído esticado na altura), mais carregados perto da boca, onde a água do mar respinga e escorre.
    Na madeira: o cinza do sal, com manchas leves.
    """
    if mat == S.BRONZE:
        ang = np.array([math.atan2(p.x, p.z) / (2 * math.pi) + 0.5])
        h = np.array([p.y - MOUTH])
        big = fbm2(ang * 5, h * 6, 4, period=(5, None), seed=21)[0]
        drip = fbm2(ang * 24, h * 1.2, 3, period=(24, None), seed=5)[0]
        low = 1.0 - min(1.0, max(0.0, (p.y - MOUTH) / 0.55))
        m = min(1.0, max(0.0, 0.1 + 1.1 * big + 1.1 * max(drip, 0.0) + 0.3 * low))
        return tuple(np.asarray(BRONZE_CLEAN) * (1 - m) + np.asarray(VERDIGRIS) * m)
    if mat in (S.WOOD, S.DARK):
        noise = fbm2(np.array([p.x * 1.7 + p.z * 1.1]), np.array([p.y * 2.3]), 3, seed=8)[0]
        return tuple(np.asarray(SALT) * (1 + 0.07 * noise))
    return None


CLOSE = [
    ('bell', dict(az=30, el=-4, center=(0.0, MOUTH + 0.35, 0.0), size=1.0)),
    ('striker', dict(az=90, el=4, center=(0.0, 1.55, 0.55), size=1.7)),
    ('front', dict(az=12, el=8, center=(0.0, 1.45, 0.4), size=2.6)),
]
BUILT = build()
# `tint` é recente no kit: sem ele o modelo sai igual, só sem o verdete e o cinza do sal
extra = dict(tint=tint) if 'tint' in inspect.signature(finish).parameters else {}
finish(BUILT, budget=2500, closeups=CLOSE, **extra)
r = BUILT.roof_info
print(f'TIDE_BELL telhado: beiral={r["eave_y"]:.3f} (z={r["cz"] + r["half"][1]:.2f}) cumeeira={r["ridge_y"]:.3f} '
      f'pivo_badalo=(0, {STRIKER_PIVOT_Y:.3f}, {STRIKER_PIVOT_Z:.3f}) pivo_sino=(0, {BELL_PIVOT_Y:.3f}, 0) '
      f'tronco_y={LOG_Y:.3f} nagi=(0, 0, {NAGI_Z})')


def swing_preview():
    """
    O mesmo quadro de lado, com o badalo puxado (-30°) e o sino balançando (+6°), girados nos pivôs
    que o jogo vai usar: confere que as cordas ficam presas nos olhais e a alça no pino.
    """
    import fcntl
    import tempfile

    import bpy
    from lib import preview
    from lib.architecture import ROOT
    from lib.mesh import to_bl
    from mathutils import Matrix

    root = bpy.data.objects['tide-bell']
    striker_ob = bpy.data.objects['tide-bell_striker']
    bell_ob = bpy.data.objects['tide-bell_bell']

    def turn(ob, pivot, deg):
        p = Vector(to_bl(pivot))
        ob.matrix_basis = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-p)

    hide = [bpy.data.objects[n] for n in ('tide-bell_col', 'scale-figure')]
    shots = []
    for s_deg, b_deg in ((-30, 0), (3.5, 6)):
        shots.append((s_deg, b_deg))
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for label, (s_deg, b_deg) in zip(('pulled', 'hit'), shots):
            turn(striker_ob, (0, STRIKER_PIVOT_Y, STRIKER_PIVOT_Z), s_deg)
            turn(bell_ob, (0, BELL_PIVOT_Y, 0), b_deg)
            bpy.context.view_layer.update()
            shot = dict(CLOSE[1][1], center=root.location + Vector(to_bl(CLOSE[1][1]['center'])), hide=hide)
            preview.render_grid(os.path.join(ROOT, 'docs', 'previews', f'tide-bell-swing-{label}.png'), [shot], cols=1,
                                res=(900, 700))
    turn(striker_ob, (0, 0, 0), 0)
    turn(bell_ob, (0, 0, 0), 0)
    print('TIDE_BELL_SWING_OK previas=docs/previews/tide-bell-swing-pulled.png, docs/previews/tide-bell-swing-hit.png')


swing_preview()
