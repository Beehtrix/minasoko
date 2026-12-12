"""
Fogueira de acampamento: roda de pedras de rio (achatadas, cada uma de um jeito), cama de cinza com
brasas e toquinhos, toras em pé encostadas umas nas outras, com a ponta de cima carvoada, e mais
três de reserva, com casca, deitadas ao lado. Uma peça só. O fogo em si (chama, brasas que sobem e
luz) é do jogo (frontend/src/title/campfire.ts): aqui fica só o que é sólido.

A chama nasce na origem, a 0,12 m do chão; as toras em pé fecham um vão no meio para ela.

Jogo: a colisão é um prisma baixo em volta das pedras. A Nagi não pisa no fogo, mas pula por cima.

Rodar:  blender -b -P tools/blender/build-campfire.py   (ou: npm run assets:build -- campfire)
Gera:   assets-src/campfire.blend, frontend/public/assets/models/campfire.glb, docs/previews/campfire.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
RING_R = 0.56             # raio do eixo da roda de pedras
STONES = 9
ASH_R = 0.47
LOGS = 5                  # toras em pé
LOG_FOOT = 0.36           # a que distância do centro cada tora apoia no chão
LOG_TOP = (0.05, 0.5)     # (distância do centro, altura) da ponta de cima
LOG_R = 0.05              # raio das toras (a seção antiga tinha 0,1 de lado)
CHAR = 0.62               # daqui (fração do comprimento) para cima a tora está carvoada
COL_R, COL_H = 0.7, 0.3
ASH_UV = (0.31, 0.47)     # um ponto só da madeira escura, sem veio: a cinza não tem textura de tábua
CHAR_UV = (0.109, 0.672)  # o ponto mais escuro e liso da madeira escura: carvão

rng = random.Random(11)


def ring(r, y, sides, cx=0.0, cz=0.0, turn=0.0, squash=1.0):
    """Anel de `sides` lados em volta de (cx, cz); `squash` achata num dos eixos (pedra oblonga)."""
    pts = []
    for i in range(sides):
        a = 2 * math.pi * (i + 0.5) / sides
        px, pz = r * math.cos(a), r * squash * math.sin(a)
        pts.append((cx + px * math.cos(turn) - pz * math.sin(turn), y, cz + px * math.sin(turn) + pz * math.cos(turn)))
    return pts


def cap(b, mat, rim, out, scale=1.0):
    """Tampa plana de um tubo (ponta de tora): o anel vira um polígono, com a textura em volta do centro."""
    rim = [Vector(p) for p in rim]
    c = sum(rim, Vector()) / len(rim)
    k = len(rim)
    uvs = [(0.5 + math.cos(2 * math.pi * j / k) * scale, 0.5 + math.sin(2 * math.pi * j / k) * scale) for j in range(k)]
    AD._emit(b.mb(mat), rim, uvs, Vector(out))
    return c


def stone(b, cx, cz, r, h, turn, squash, sides=8, rows=((0.9, 0.0), (1.0, 0.38), (0.72, 0.8), (0.14, 1.0))):
    """
    Pedra de rio irregular: anéis do pé (um pouco enterrado) ao ombro e ao topo, cada lado com um
    raio próprio (calombos e faces achatadas) e o topo inclinado; sombreado liso, como pedra rolada.
    O último anel é miúdo, quase no alto: a tampa que sobra é pequena e o domo fica liso.
    """
    bumps = [rng.uniform(0.78, 1.14) for _ in range(sides)]
    lumps = [[rng.uniform(0.93, 1.07) for _ in range(sides)] for _ in rows]   # calombo de cada vértice
    tilt = (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25))   # o topo não é horizontal
    # `rows`: (fração do raio, fração da altura) de cada anel, do pé ao topo
    # Textura desenrolada a partir do alto (distância pela superfície, em volta do centro): sem o
    # leque de riscos que o mapa cilíndrico faz no domo
    dist = [0.0]
    for (fa, ya), (fb, yb) in zip(rows[::-1], rows[::-1][1:]):
        dist.append(dist[-1] + math.hypot((fa - fb) * r, (ya - yb) * h))
    dist = dist[::-1]
    P, UV = [], []
    for k, (fr, fy) in enumerate(rows):
        row, uv = [], []
        for j in range(sides + 1):
            a = 2 * math.pi * (j % sides + 0.5) / sides
            rr = r * fr * (bumps[j % sides] * lumps[k][j % sides] if k else (bumps[j % sides] + 1) / 2)
            px, pz = rr * math.cos(a), rr * squash * math.sin(a)
            x = cx + px * math.cos(turn) - pz * math.sin(turn)
            z = cz + px * math.sin(turn) + pz * math.cos(turn)
            y = h * fy + (tilt[0] * (x - cx) + tilt[1] * (z - cz)) * fy
            ang, d = a + turn, dist[k] + 0.14 * r
            uv.append(((cx + math.cos(ang) * d) / T, (cz + math.sin(ang) * d) / T))
            if j < sides:
                row.append((x, max(y, 0.0), z))
        P.append(row)
        UV.append(uv)
    AD.grid(b, S.GRANITE, P, UV, smooth=True, closed=True, inside=(cx, h * 0.4, cz))
    top = [Vector(p) for p in P[-1]]
    AD._emit(b.mb(S.GRANITE), top, [(p.x / T, p.z / T) for p in top], Vector((0, 1, 0)))


def log(b, pts, radii, mat, sides=8, foot=None, tip=None, charred=False):
    """
    Tora como tubo pela polilinha; `foot`/`tip`: material da tampa de cada ponta (None = aberta).
    `charred`: carvão, sem veio (a textura toda no ponto mais escuro, como a cinza).
    """
    mb = b.mb(mat)
    first = len(mb.uvs)
    P = AD.rope(b, mat, pts, radii, n=sides)
    if foot:
        cap(b, foot, P[0], Vector(pts[0]) - Vector(pts[1]), 0.02)
    if tip:
        cap(b, tip, P[-1], Vector(pts[-1]) - Vector(pts[-2]), 0.02)
    if charred:
        for k in range(first, len(mb.uvs)):
            mb.uvs[k] = [(CHAR_UV[0] + u * 0.005, CHAR_UV[1] + v * 0.005) for u, v in mb.uvs[k]]


def ash_uv(p):
    """UV da cinza: o monte inteiro cabe num canto pequeno e escuro da textura."""
    return ASH_UV[0] + p[0] * 0.03, ASH_UV[1] + p[2] * 0.03


def ash_bed(b):
    """Cama de cinza: um monte baixo de borda irregular, mais alto no meio, onde a lenha queimou."""
    sides = 12
    rows = [(1.0, 0.003), (0.8, 0.022), (0.45, 0.036), (0.18, 0.041)]
    edge = [rng.uniform(0.92, 1.06) for _ in range(sides)]
    P, UV = [], []
    for fr, y in rows:
        row = []
        for j in range(sides):
            a = 2 * math.pi * (j + 0.5) / sides
            rr = ASH_R * fr * (edge[j] if fr > 0.5 else 1.0)
            row.append((rr * math.cos(a), y, rr * math.sin(a)))
        P.append(row)
        UV.append([ash_uv(p) for p in row + row[:1]])
    AD.grid(b, S.DARK, P, UV, smooth=True, closed=True, inside=(0, -1, 0))
    AD._emit(b.mb(S.DARK), [Vector(p) for p in P[-1]], [ash_uv(p) for p in P[-1]], Vector((0, 1, 0)))


def standing_logs(b):
    """Toras em pé: cada uma sai do chão e encosta no meio, desencontrada das outras, com a ponta carvoada."""
    for i in range(LOGS):
        a = 2 * math.pi * i / LOGS + 0.3 + rng.uniform(-0.15, 0.15)
        foot = Vector((LOG_FOOT * math.cos(a), 0.045, LOG_FOOT * math.sin(a)))
        lean = a + math.pi + rng.uniform(-0.5, 0.5)
        tr, ty = LOG_TOP
        top = Vector((tr * math.cos(lean), ty + rng.uniform(-0.06, 0.05), tr * math.sin(lean)))
        r = LOG_R * rng.uniform(0.85, 1.1)
        bend = Vector((rng.uniform(-0.02, 0.02), 0, rng.uniform(-0.02, 0.02)))
        mid = foot.lerp(top, 0.35) + bend
        char = foot.lerp(top, CHAR) + bend * 0.5
        burnt = foot.lerp(top, 0.84)
        # Parte de baixo: com casca (escura) ou rachada (clara); a ponta cortada aparece no pé
        body = S.DARK if i % 2 else S.WOOD
        log(b, [foot, mid, char], [r, r * 0.98, r * 0.95], body, foot=S.WOOD)
        # Ponta queimada: carvão que afina até um toco rombudo
        log(b, [char, burnt, top], [r * 0.95, r * 0.72, r * 0.38], S.DARK, tip=S.DARK, charred=True)


def spare_logs(b):
    """Lenha de reserva, deitada fora da roda: tora com casca e as pontas cortadas, de madeira clara."""
    # (x, z, giro, altura do eixo, comprimento, raio): as duas de baixo no chão, a terceira por cima
    spares = ((1.02, 0.2, 0.25, 0.058, 0.62, 0.056), (1.14, 0.3, 0.1, 0.055, 0.56, 0.052),
              (1.07, 0.27, 0.4, 0.162, 0.6, 0.054))
    for k, (x, z, turn, y, length, r) in enumerate(spares):
        d = Vector((math.sin(turn), 0, math.cos(turn))) * (length / 2)
        a, c = Vector((x, y, z)) - d, Vector((x, y, z)) + d
        sag = Vector((rng.uniform(-0.015, 0.015), 0, rng.uniform(-0.015, 0.015)))
        log(b, [a, (a + c) / 2 + sag, c], [r, r * 1.04, r * 0.96], S.DARK, sides=8, foot=S.WOOD, tip=S.WOOD)
        if k == 0:
            # Um galho cortado rente, saindo da casca
            with b.details():
                base = (a + c) / 2 + sag + Vector((0.0, r * 0.6, 0.0))
                AD.rope(b, S.DARK, [base, base + Vector((0.05, 0.05, -0.02))], [0.018, 0.015], n=5, caps=True)


def coals(b):
    """Brasas (laca vermelha, que o fogo do jogo ilumina), carvões e toquinhos meio queimados na cinza."""
    for i in range(10):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.03, 0.28)
        s = rng.uniform(0.014, 0.028)
        mat = S.LACQUER if i % 3 else S.DARK
        # Meio enterradas na cinza: só a parte de cima, chanfrada, aparece
        y = 0.041 - 0.012 * (d / 0.3) ** 2 + s * 0.35
        AD.block(b, mat, (d * math.cos(a), y, d * math.sin(a)), s, s * rng.uniform(0.6, 1.0), s * 0.7,
                 taper_h=s * 0.3, taper=0.75, yaw=rng.uniform(0, math.pi))
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.9 + rng.uniform(-0.3, 0.3)
        d = rng.uniform(0.12, 0.24)
        turn = a + rng.uniform(0.9, 2.2)
        mid = Vector((d * math.cos(a), 0.05, d * math.sin(a)))
        half = Vector((math.cos(turn), rng.uniform(-0.05, 0.05), math.sin(turn))) * rng.uniform(0.06, 0.09)
        log(b, [mid - half, mid + half], [0.026, 0.02], S.DARK, sides=6, foot=S.DARK, tip=S.DARK, charred=True)


def build():
    b = Building('campfire')
    ash_bed(b)
    for i in range(STONES):
        a = 2 * math.pi * i / STONES + rng.uniform(-0.12, 0.12)
        r = RING_R + rng.uniform(-0.03, 0.04)
        size = rng.uniform(0.13, 0.21)
        stone(b, r * math.cos(a), r * math.sin(a), size, size * rng.uniform(0.62, 0.95),
              a + math.pi / 2 + rng.uniform(-0.4, 0.4), rng.uniform(0.65, 0.9))
    standing_logs(b)
    spare_logs(b)
    with b.details():
        coals(b)
        # Seixos miúdos entre as pedras grandes, para a roda não parecer um colar
        for k in (0, 3, 5, 7):
            a = 2 * math.pi * (k + 0.5) / STONES + rng.uniform(-0.1, 0.1)
            r = RING_R + rng.uniform(0.1, 0.15)
            size = rng.uniform(0.05, 0.08)
            stone(b, r * math.cos(a), r * math.sin(a), size, size * 0.7, rng.uniform(0, math.pi), 0.75, sides=6,
                  rows=((0.95, 0.0), (1.0, 0.45), (0.25, 1.0)))

    plan = [(p[0], p[2]) for p in ring(COL_R, 0, 8)]
    b.col_prism(plan, 0, COL_H)
    return b


# De perto: as pedras, a cinza com as brasas e as pontas carvoadas (docs/previews/campfire-close.png)
finish(build(), budget=1500, closeups=[('close', dict(az=30, el=35, center=(0.2, 0.15, 0.1), size=1.9))])
