"""
Ruínas soltas do Templo dos Sinos Afundados (fase 7): as peças que o mapa espalha pelo pátio, pelo
lago do claustro e pelo Salão dos Sinos. Um .glb com seis peças, cada uma com a origem no chão, no
meio da planta, frente para +z:

  temple-pillar-stump   toco de coluna de granito: tambor de Ø 1,0 m e 1,2 m de altura sobre um
                        plinto quadrado baixo, topo PLANO (onde a Nagi pousa com os mizugumo para
                        recarregar o fôlego), lascas na quina de cima, musgo, cracas e algas.
  temple-pillar-fallen  coluna de madeira laqueada (Ø 0,62 m, 5 m), deitada ao longo de x: o pé ainda
                        com a cinta de bronze, a outra ponta lascada; pedras em volta.
  temple-beam-fallen    viga de madeira escura (0,3 x 0,36, 4,6 m) caída ao longo de x: a ponta da
                        esquerda no chão, a da direita apoiada num bloco de pedra (sobe 9°, dá para
                        andar por cima), com a ponteira de bronze e os encaixes à mostra.
  temple-steps          escada de granito de 3 degraus (3 m de largura, 0,18 de espelho), descendo para
                        +z, com o patamar de cima e as pedras de lado (sode-ishi).
  temple-altar          altar baixo de pedra (1,6 x 0,9 x 0,8 m): soco, corpo com o painel rebaixado na
                        frente e o tampo moldurado; em cima, o incensário de bronze e um vaso quebrado.
  temple-chest          baú laqueado de templo (karabitsu, 1,0 x 0,64 m, pés de gato), cantoneiras de
                        bronze, cordão laranja com a borla na frente (o que é interativo é laranja).
                        A tampa é o nó `temple-chest_lid`: dobradiça atrás no topo, eixo x, pivô
                        (0; LID_Y; -CHEST_D/2); abrir = rotation.x negativa (até ~-105°).

Colisão (sólidos convexos): o tambor (prisma de 12 lados) e o plinto; a coluna e a viga (sólidos
deitados); a escada (rampa + patamar); o altar; o baú (o corpo e a tampa fechada, numa caixa só).

Rodar:  blender -b -P tools/blender/build-temple-ruins.py   (ou: npm run assets:build -- temple-ruins)
Gera:   assets-src/temple-ruins.blend, frontend/public/assets/models/temple-ruins.glb,
        docs/previews/temple-ruins.png e closes (toco, baú fechado e aberto)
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
from lib.architecture import Building, finish  # noqa: E402

UP = Vector((0, 1, 0))
TIDE = 0.9
SPLITS = (TIDE, TIDE + 0.08)

# Toco
STUMP_R, STUMP_H = 0.5, 1.2
PLINTH = (0.68, 0.15)        # meia largura e altura do plinto
# Coluna caída
COL_R, COL_L = 0.31, 5.0
# Viga caída
BEAM_L, BEAM_W, BEAM_H = 4.6, 0.3, 0.36
BEAM_RISE = (0.18, 0.9)      # altura do eixo nas duas pontas
# Escada
STEP_N, STEP_RISE, STEP_RUN, STEP_W = 3, 0.18, 0.36, 3.0
LANDING = 0.6
# Altar
ALTAR = (0.8, 0.45, 0.8)     # meia largura, meia profundidade, altura
# Baú
CHEST_W, CHEST_D = 1.0, 0.64
LEG_H = 0.12
LID_Y = 0.62                 # topo do corpo = altura da dobradiça
LID_TOP = 0.82


def ring_pts(r, y, n, turn=0.5, cx=0.0, cz=0.0):
    return [Vector((cx + r * math.sin((j + turn) * 2 * math.pi / n), y, cz + r * math.cos((j + turn) * 2 * math.pi / n)))
            for j in range(n)]


# =================== toco de coluna ===================
def build_stump():
    rng = random.Random(3)
    b = Building('temple-pillar-stump')
    p, ph = PLINTH
    W.sbox(b, S.GRANITE, (-p, 0, -p), (p, ph, p), faces='xXzZY', splits=SPLITS)
    b.col_box((-p, 0, -p), (p, ph, p))
    # Tambor: base moldurada, fuste, a quina de cima com um chanfro curto; cortado na linha d'água
    prof = [(STUMP_R + 0.1, ph), (STUMP_R + 0.1, ph + 0.08), (STUMP_R + 0.03, ph + 0.13), (STUMP_R, ph + 0.18), (STUMP_R, TIDE),
            (STUMP_R, TIDE + 0.08), (STUMP_R, STUMP_H - 0.04), (STUMP_R - 0.03, STUMP_H)]
    AD.lathe(b, S.GRANITE, 0.0, 0.0, prof, n=12, smooth=True, sharp=(1, 2, 3, 4, 5, 6), caps='Y')
    rim = [(STUMP_R * math.cos(math.pi * (k + 0.5) / 6), STUMP_R * math.sin(math.pi * (k + 0.5) / 6)) for k in range(12)]
    b.col_prism(rim, ph, STUMP_H)
    with b.details():
        # Lascas na quina de cima (degraus rasos, sem mexer no topo plano)
        for a in (0.6, 2.3, 4.4):
            for k in range(2):
                c = Vector((math.sin(a + k * 0.25) * (STUMP_R - 0.002), STUMP_H - 0.05 - k * 0.04, math.cos(a + k * 0.25) * (STUMP_R - 0.002)))
                n = Vector((math.sin(a), 0, math.cos(a)))
                W.patch(b, rng, S.BASALT, c, n, 0.05 + 0.02 * k, k=5, lift=0.003)
        # Uma rachadura descendo o fuste
        a0 = 2.0
        pts = [(a0, STUMP_H - 0.02)]
        while pts[-1][1] > ph + 0.3:
            pts.append((pts[-1][0] + rng.uniform(-0.12, 0.12), pts[-1][1] - rng.uniform(0.12, 0.22)))
        for (a1, y1), (a2, y2) in zip(pts, pts[1:]):
            P1 = Vector((math.sin(a1) * (STUMP_R + 0.004), y1, math.cos(a1) * (STUMP_R + 0.004)))
            P2 = Vector((math.sin(a2) * (STUMP_R + 0.004), y2, math.cos(a2) * (STUMP_R + 0.004)))
            t1 = Vector((math.cos(a1), 0, -math.sin(a1))) * 0.014
            t2 = Vector((math.cos(a2), 0, -math.sin(a2))) * 0.01
            b.quad(S.BASALT, [P1 - t1, P1 + t1, P2 + t2, P2 - t2], out=(math.sin(a1), 0, math.cos(a1)))
        # Musgo no topo (fora do meio) e manchas de lodo
        for k in range(4):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0.25, 0.38)
            W.patch(b, rng, S.THATCH, (math.sin(a) * rr, STUMP_H + 0.002, math.cos(a) * rr), UP, rng.uniform(0.08, 0.14), k=6,
                    lift=0.002)
        # Cracas e algas
        for k in range(26):
            a = rng.uniform(0, 2 * math.pi)
            y = ph + 0.2 + (TIDE - ph - 0.25) * rng.random() ** 1.6
            n = Vector((math.sin(a), 0, math.cos(a)))
            W.barnacle(b, rng, n * (STUMP_R + 0.002) + UP * y, n, rng.uniform(0.016, 0.03))
        for k in range(6):
            a = 2 * math.pi * k / 6 + rng.uniform(-0.3, 0.3)
            n = Vector((math.sin(a), 0, math.cos(a)))
            W.weed(b, rng, n * (STUMP_R + 0.002) + UP * (TIDE - 0.02), n, rng.uniform(0.2, 0.4), 0.07)
        for sx, sz in ((1, 1), (-1, -1), (1, -1)):
            W.barnacles(b, rng, W.along_x(sz * (p + 0.001)), (0, 0, sz), -p + 0.05, p - 0.05, 0.02, ph - 0.02, 4,
                        size=(0.012, 0.02))
    return b


# =================== coluna caída ===================
def build_fallen():
    rng = random.Random(5)
    b = Building('temple-pillar-fallen')
    x0, x1 = -COL_L / 2, COL_L / 2
    r = COL_R
    y = r + 0.025
    n = 10
    # Fuste laqueado deitado ao longo de x (corda grossa = cilindro), dividido para a mancha
    xs = [x0 + 0.25, -1.2, 0.3, 1.6, x1 - 0.35]
    pts = [(x, y, 0.0) for x in xs]
    AD.rope(b, S.LACQUER, pts, r, n=n, caps=False, smooth=True)
    # Pé: cinta de bronze (nemaki) e o topo do pé com a espiga
    AD.rope(b, S.BRONZE, [(x0, y, 0), (x0 + 0.25, y, 0)], r + 0.02, n=n, caps=True, smooth=True)
    AD.rope(b, S.DARK, [(x0 - 0.12, y, 0), (x0, y, 0)], r * 0.45, n=6, caps=True, smooth=False)
    # Ponta lascada: anel irregular e lascas em pontas
    tip = x1 - 0.35
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        L0 = rng.uniform(0.05, 0.35)
        L1 = rng.uniform(0.05, 0.35)
        p0 = Vector((tip, y + r * math.sin(a0), r * math.cos(a0)))
        p1 = Vector((tip, y + r * math.sin(a1), r * math.cos(a1)))
        q0 = p0 + Vector((L0, 0, 0)) - (p0 - Vector((tip, y, 0))) * 0.25
        q1 = p1 + Vector((L1, 0, 0)) - (p1 - Vector((tip, y, 0))) * 0.25
        mid = (p0 + p1) / 2 - Vector((tip, y, 0))
        b.quad(S.DARK, [p0, p1, q1, q0], out=mid)
        b.quad(S.DARK, [q0, q1, Vector((tip + 0.12, y, 0))], out=(1, 0, 0))
    b.col_extrude([(r * math.cos(2 * math.pi * k / 8), y + r * math.sin(2 * math.pi * k / 8)) for k in range(8)], x0, x1 - 0.2)
    with b.details():
        # Rachaduras no comprido, cracas na metade de baixo, alga em cima de um lado
        for xa in (-1.7, 0.6):
            c = Vector((xa, y + r * 0.92, r * 0.38))
            W.beam_box(b, S.BASALT, c, c + Vector((rng.uniform(0.9, 1.4), 0.0, 0.04)), 0.02, 0.01)
        for k in range(24):
            x = rng.uniform(x0 + 0.4, x1 - 0.6)
            a = rng.uniform(-math.pi * 0.95, -math.pi * 0.05) if rng.random() < 0.8 else rng.uniform(0, math.pi)
            nn = Vector((0, math.sin(a), math.cos(a)))
            W.barnacle(b, rng, Vector((x, y, 0)) + nn * (r + 0.002), nn, rng.uniform(0.016, 0.028))
        # Laca descascada: manchas de madeira escura à mostra
        for k in range(7):
            x = rng.uniform(x0 + 0.5, x1 - 0.7)
            a = rng.uniform(-0.2, math.pi + 0.2)
            nn = Vector((0, math.sin(a), math.cos(a)))
            W.patch(b, rng, S.WOOD, Vector((x, y, 0)) + nn * r, nn, rng.uniform(0.1, 0.2), k=6, lift=0.004)
        for k in range(5):
            x = rng.uniform(x0 + 0.5, x1 - 0.7)
            nn = Vector((0, 0.3, 1)).normalized()
            W.weed(b, rng, Vector((x, y, 0)) + nn * (r + 0.005), Vector((0, 0, 1)), rng.uniform(0.15, 0.25), 0.07)
        for x, z in ((-1.4, 0.55), (0.9, -0.5), (2.2, 0.45)):
            W.rock(b, rng, x, z, 0.025, size=rng.uniform(1.0, 1.6), mat=S.GRANITE)
    return b


# =================== viga caída ===================
def build_beam():
    rng = random.Random(9)
    b = Building('temple-beam-fallen')
    x0, x1 = -BEAM_L / 2, BEAM_L / 2
    a = Vector((x0, BEAM_RISE[0], 0))
    c = Vector((x1, BEAM_RISE[1], 0))
    b.beam(S.DARK, a, c, BEAM_W, BEAM_H, col=True)
    d = (c - a).normalized()
    # Bloco de pedra que segura a ponta alta
    rx = x1 - 0.45
    top = BEAM_RISE[1] - BEAM_H / 2 * math.cos(math.atan2(c.y - a.y, c.x - a.x)) - 0.08
    W.sbox(b, S.STONE, (rx - 0.35, 0, -0.38), (rx + 0.35, top, 0.38), faces='xXzZY', splits=SPLITS)
    b.col_box((rx - 0.35, 0, -0.38), (rx + 0.35, top, 0.38))
    with b.details():
        # Ponteira de bronze na ponta baixa e os encaixes (furos de espiga) por cima
        W.beam_box(b, S.BRONZE, a - d * 0.01, a + d * 0.22, BEAM_W + 0.02, BEAM_H + 0.02, faces='xyYzZ')
        side = UP.cross(d).normalized()
        up = d.cross(side).normalized()
        for f in (0.35, 0.62):
            p = a.lerp(c, f) + up * (BEAM_H / 2 + 0.002)
            W.obox(b, S.BASALT, p, (d, up, side), (0.08, 0.001, 0.06), faces='Y')
        # Ponta de cima quebrada: lascas
        for k in range(4):
            q = c + side * rng.uniform(-0.12, 0.12) + up * rng.uniform(-0.14, 0.14)
            W.beam_box(b, S.DARK, q - d * 0.02, q + d * rng.uniform(0.12, 0.28), 0.05, 0.05)
        # Pedras e cracas
        W.rock(b, rng, x0 + 0.5, 0.5, 0.025, size=1.3)
        W.rock(b, rng, 0.3, -0.5, 0.025, size=1.0)
        for k in range(14):
            f = rng.uniform(0.08, 0.7)
            p = a.lerp(c, f)
            if p.y > TIDE:
                continue
            sgn = rng.choice((-1, 1))
            W.barnacle(b, rng, p + side * sgn * (BEAM_W / 2 + 0.002) + up * rng.uniform(-0.12, 0.12), side * sgn,
                       rng.uniform(0.016, 0.026))
    return b


# =================== escada ===================
def build_steps():
    rng = random.Random(13)
    b = Building('temple-steps')
    H = STEP_N * STEP_RISE
    run = STEP_RUN * (STEP_N - 1)          # os degraus de baixo; o de cima é o patamar
    D = LANDING + STEP_RUN * STEP_N        # a rampa de colisão vai um piso além do último degrau
    z0 = -D / 2                            # fundo do patamar
    zt = z0 + LANDING                      # borda do patamar (de onde a escada desce para +z)
    zf = zt + STEP_RUN * STEP_N            # onde a rampa toca o chão
    hw = STEP_W / 2
    # Patamar (bloco de granito) e os degraus do kit (colisão em rampa)
    W.sbox(b, S.GRANITE, (-hw, 0, z0), (hw, H, zt), faces='xXzY')
    b.col_box((-hw, 0, z0), (hw, H, zt))
    b.steps((0, H, zt), '+z', STEP_W, rise=STEP_RISE, run=STEP_RUN, mat=S.GRANITE)
    # Pedras de lado (sode-ishi): blocos com o topo em rampa, do patamar até o pé
    yb, yt = 0.16, H + 0.12
    z_end = zt + run + 0.1
    for s in (-1, 1):
        x0, x1 = sorted((s * hw, s * (hw + 0.28)))
        b.box(S.STONE, (x0, 0, z0), (x1, yt, zt), faces='xXzY')
        b.quad(S.STONE, [(x0, yt, zt), (x1, yt, zt), (x1, yb, z_end), (x0, yb, z_end)], out=(0, 1, 1))
        for x, sx in ((x0, -1), (x1, 1)):
            b.quad(S.STONE, [(x, 0, zt), (x, yt, zt), (x, yb, z_end), (x, 0, z_end)], out=(sx, 0, 0))
        b.quad(S.STONE, [(x0, 0, z_end), (x1, 0, z_end), (x1, yb, z_end), (x0, yb, z_end)], out=(0, 0, 1))
        b.col_box((x0, 0, z0), (x1, yt, zt))
    with b.details():
        # Juntas das lajes do patamar, cracas nos espelhos, musgo e capim
        for x in (-0.75, 0.0, 0.75):
            b.quad(S.BASALT, [(x - 0.008, H + 0.002, z0), (x + 0.008, H + 0.002, z0), (x + 0.008, H + 0.002, zt),
                              (x - 0.008, H + 0.002, zt)], out=UP)
        for i in range(STEP_N):
            z = zt + i * STEP_RUN + 0.001
            y_top = H - i * STEP_RISE
            W.barnacles(b, rng, W.along_x(z), (0, 0, 1), -hw + 0.1, hw - 0.1, y_top - STEP_RISE + 0.02, y_top - 0.02, 5,
                        size=(0.012, 0.022))
        for k in range(5):
            W.patch(b, rng, S.THATCH, (rng.uniform(-hw + 0.2, hw - 0.2), H + 0.002, rng.uniform(z0 + 0.1, zt - 0.1)), UP,
                    rng.uniform(0.1, 0.22), lift=0.002)
        for s in (-1, 1):
            W.tuft(b, rng, (s * (hw + 0.14), yt, z0 + 0.25))
    b.front = zf
    return b


# =================== altar ===================
def build_altar():
    rng = random.Random(21)
    b = Building('temple-altar')
    hx, hz, h = ALTAR
    # Soco, corpo recuado com o painel da frente e o tampo moldurado
    W.sbox(b, S.GRANITE, (-hx, 0, -hz), (hx, 0.14, hz), faces='xXzZY', splits=SPLITS)
    W.sbox(b, S.GRANITE, (-hx + 0.08, 0.14, -hz + 0.08), (hx - 0.08, h - 0.16, hz - 0.08), faces='xXzZ', splits=SPLITS)
    W.sbox(b, S.GRANITE, (-hx + 0.03, h - 0.16, -hz + 0.03), (hx - 0.03, h - 0.1, hz - 0.03), faces='xXzZy', splits=SPLITS)
    W.sbox(b, S.GRANITE, (-hx, h - 0.1, -hz), (hx, h, hz), faces='xXzZyY', splits=SPLITS)
    b.col_box((-hx, 0, -hz), (hx, h, hz))
    # Painel rebaixado na frente (moldura e o fundo um dedo para dentro) com o mon do templo
    zf = hz - 0.08
    x0, x1, y0, y1 = -hx + 0.22, hx - 0.22, 0.24, h - 0.26
    b.quad(S.STONE, [(x0, y0, zf - 0.03), (x1, y0, zf - 0.03), (x1, y1, zf - 0.03), (x0, y1, zf - 0.03)], out=(0, 0, 1))
    for (pa, pb, out) in (((x0, y0), (x1, y0), (0, 1, 0)), ((x1, y1), (x0, y1), (0, -1, 0))):
        b.quad(S.GRANITE, [(pa[0], pa[1], zf), (pb[0], pb[1], zf), (pb[0], pb[1], zf - 0.03), (pa[0], pa[1], zf - 0.03)], out=out)
    for x, out in ((x0, (1, 0, 0)), (x1, (-1, 0, 0))):
        b.quad(S.GRANITE, [(x, y0, zf), (x, y1, zf), (x, y1, zf - 0.03), (x, y0, zf - 0.03)], out=out)
    with b.details():
        # Mon: anel de bronze com três vírgulas (tomoe simplificado em três gotas)
        cy = (y0 + y1) / 2
        AD.rope(b, S.BRONZE, [(0.11 * math.sin(2 * math.pi * k / 12), cy + 0.11 * math.cos(2 * math.pi * k / 12), zf - 0.02)
                              for k in range(13)], 0.012, n=4)
        for k in range(3):
            a = 2 * math.pi * k / 3
            AD.extrude(b, S.BRONZE, [(0.035 * math.cos(t), 0.035 * math.sin(t)) for t in [2 * math.pi * j / 6 for j in range(6)]],
                       (0.05 * math.sin(a), cy + 0.05 * math.cos(a), zf - 0.02), (1, 0, 0), (0, 1, 0), 0.012)
        # Incensário de bronze (três pés), um vaso quebrado e cinza
        AD.lathe(b, S.BRONZE, 0.0, 0.05, [(0.1, h + 0.05), (0.15, h + 0.08), (0.17, h + 0.16), (0.15, h + 0.2), (0.16, h + 0.22),
                                          (0.13, h + 0.22)], n=10, caps='y')
        AD.lathe(b, S.STONE, 0.0, 0.05, [(0.13, h + 0.2), (0.0, h + 0.2)], n=10)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.3
            W.beam_box(b, S.BRONZE, (0.12 * math.sin(a), h + 0.07, 0.05 + 0.12 * math.cos(a)), (0.15 * math.sin(a), h, 0.05 + 0.15 * math.cos(a)),
                       0.03, 0.03)
        for k in range(2):
            AD.extrude(b, S.BRONZE, [(-0.03, 0), (0.03, 0), (0.035, 0.06), (-0.035, 0.06)], (k * 0.32 - 0.16, h + 0.2, 0.05), (1, 0, 0),
                       (0, 1, 0), 0.02)
        # Vaso caído e quebrado (meia casca)
        U, V, Wv = W.rot_axes(yaw=0.6, roll=math.radians(85))
        base = Vector((0.52, h + 0.09, -0.1))
        prof = [(0.05, 0.0), (0.09, 0.06), (0.1, 0.16), (0.06, 0.24), (0.07, 0.28)]
        P = [[base + V * yy + U * (rr * math.cos(math.pi * j / 4)) + Wv * (rr * math.sin(math.pi * j / 4)) for j in range(5)]
             for rr, yy in prof]
        UV = [[(j / 4, yy) for j in range(5)] for _, yy in prof]
        AD.grid(b, S.PLASTER, P, UV, smooth=True)
        AD.grid(b, S.PLASTER, [list(reversed(row)) for row in P], [list(reversed(row)) for row in UV], smooth=True)
        # Cracas no soco e lodo no tampo
        for P_, n, u0, u1 in ((W.along_x(hz + 0.001), (0, 0, 1), -hx, hx), (W.along_z(hx + 0.001), (1, 0, 0), -hz, hz),
                              (W.along_z(-hx - 0.001), (-1, 0, 0), -hz, hz)):
            W.barnacles(b, rng, P_, n, u0 + 0.05, u1 - 0.05, 0.02, 0.12, 5, size=(0.012, 0.02))
        W.patch(b, rng, S.THATCH, (-0.5, h + 0.002, 0.15), UP, 0.14, lift=0.002)
    return b


# =================== baú ===================
def build_chest():
    rng = random.Random(7)
    b = Building('temple-chest')
    hx, hz = CHEST_W / 2, CHEST_D / 2
    y0, y1 = LEG_H, LID_Y
    t = 0.035
    # Pés de gato (karabitsu): seis pés recortados, dois na frente, dois atrás, um de cada lado
    leg = [(-0.08, 0.0), (-0.03, 0.0), (0.0, 0.05), (0.03, 0.0), (0.08, 0.0), (0.09, LEG_H), (-0.09, LEG_H)]
    for x, z, ax in ((-0.3, hz - 0.02, (1, 0, 0)), (0.3, hz - 0.02, (1, 0, 0)), (-0.3, -hz + 0.02, (1, 0, 0)),
                     (0.3, -hz + 0.02, (1, 0, 0)), (hx - 0.02, 0.0, (0, 0, 1)), (-hx + 0.02, 0.0, (0, 0, 1))):
        AD.extrude(b, S.LACQUER, leg, (x, 0.0, z), ax, (0, 1, 0), 0.035)
    # Corpo laqueado, borda de cima e o fundo escuro por dentro
    b.box(S.LACQUER, (-hx, y0, -hz), (hx, y1, hz), along='x', faces='xXzZy')
    rim = [((-hx, -hz), (hx, -hz + t)), ((-hx, hz - t), (hx, hz)), ((-hx, -hz + t), (-hx + t, hz - t)),
           ((hx - t, -hz + t), (hx, hz - t))]
    for (xa, za), (xc, zc) in rim:
        b.quad(S.LACQUER, [(xa, y1, za), (xc, y1, za), (xc, y1, zc), (xa, y1, zc)], out=(0, 1, 0))
    yi = y0 + 0.04
    b.box(S.DARK, (-hx + t, yi, -hz + t), (hx - t, y1, hz - t), along='x', faces='y')
    lo, hi = (-hx + t, yi, -hz + t), (hx - t, y1, hz - t)
    b.quad(S.DARK, [(lo[0], lo[1], lo[2]), (lo[0], lo[1], hi[2]), (lo[0], hi[1], hi[2]), (lo[0], hi[1], lo[2])], out=(1, 0, 0))
    b.quad(S.DARK, [(hi[0], lo[1], lo[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (hi[0], hi[1], lo[2])], out=(-1, 0, 0))
    b.quad(S.DARK, [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2])], out=(0, 0, 1))
    b.quad(S.DARK, [(lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])], out=(0, 0, -1))
    # Ferragens: cantoneiras de bronze nas quinas de pé, a faixa de baixo e o espelho da frente
    e = 0.006
    for sx in (-1, 1):
        for sz in (-1, 1):
            xa, xc = sorted((sx * hx, sx * (hx - 0.1)))
            za, zc = sorted((sz * hz, sz * (hz - 0.1)))
            b.box(S.BRONZE, (xa, y0, min(sz * hz, sz * (hz + e))), (xc, y1 - 0.005, max(sz * hz, sz * (hz + e))),
                  faces=('Z' if sz > 0 else 'z') + 'xXY')
            b.box(S.BRONZE, (min(sx * hx, sx * (hx + e)), y0, za), (max(sx * hx, sx * (hx + e)), y1 - 0.005, zc),
                  faces=('X' if sx > 0 else 'x') + 'zZY')
    b.box(S.BRONZE, (-hx - e, y0, -hz - e), (hx + e, y0 + 0.04, hz + e), along='x', faces='xXzZY')
    lock_c = Vector((0, y1 - 0.09, hz + 0.004))
    AD.extrude(b, S.BRONZE, [(0.09 * math.cos(2 * math.pi * k / 8 + math.pi / 8), 0.075 * math.sin(2 * math.pi * k / 8 + math.pi / 8))
                             for k in range(8)], lock_c, (1, 0, 0), (0, 1, 0), 0.008)
    # Alças laterais
    for sx in (-1, 1):
        xp = sx * (hx + 0.006)
        b.box(S.BRONZE, (min(xp, sx * hx), y1 - 0.16, -0.07), (max(xp, sx * hx), y1 - 0.09, 0.07), faces=('X' if sx > 0 else 'x') + 'yYzZ')
        ring = [(sx * (hx + 0.028), y1 - 0.14 - 0.08 * math.sin(math.pi * k / 8), 0.1 * math.cos(math.pi * k / 8)) for k in range(9)]
        AD.rope(b, S.BRONZE, ring, 0.01, n=4)
    with b.details():
        for _ in range(6):
            u = rng.uniform(-hx + 0.08, hx - 0.08)
            W.barnacle(b, rng, (u, rng.uniform(y0 + 0.05, y0 + 0.14), hz + 0.001), (0, 0, 1), rng.uniform(0.01, 0.018))
        for _ in range(3):
            u = rng.uniform(-hz + 0.08, hz - 0.08)
            W.barnacle(b, rng, (hx + 0.001, rng.uniform(y0 + 0.05, y0 + 0.14), u), (1, 0, 0), rng.uniform(0.01, 0.018))

    # Tampa: nó à parte que gira na dobradiça de trás
    with b.node('lid'):
        lx, lz = hx + 0.018, hz + 0.018
        ya, yb = y1, LID_TOP - 0.07
        b.box(S.LACQUER, (-lx, ya, -lz), (lx, yb, lz), along='x', faces='xXzZ')
        b.box(S.DARK, (-lx, ya, -lz), (lx, yb, lz), along='x', faces='y')
        k = 0.08
        top = [(-lx + k, LID_TOP, -lz + k), (lx - k, LID_TOP, -lz + k), (lx - k, LID_TOP, lz - k), (-lx + k, LID_TOP, lz - k)]
        low = [(-lx, yb, -lz), (lx, yb, -lz), (lx, yb, lz), (-lx, yb, lz)]
        outs = [(0, 1, -1), (1, 1, 0), (0, 1, 1), (-1, 1, 0)]
        for i in range(4):
            j = (i + 1) % 4
            b.quad(S.LACQUER, [low[i], low[j], top[j], top[i]], out=outs[i])
        b.quad(S.LACQUER, top, out=(0, 1, 0))
        # Cantoneiras dobradas por cima, a fita da frente e as dobradiças de trás
        for sx in (-1, 1):
            for sz in (-1, 1):
                xa, xc = sorted((sx * (lx + e), sx * (lx - 0.11)))
                za, zc = sorted((sz * (lz + e), sz * (lz - 0.11)))
                b.box(S.BRONZE, (xa, ya + 0.01, za), (xc, yb + 0.004, zc), faces='xXzZY')
        b.box(S.BRONZE, (-0.06, ya - 0.002, lz), (0.06, yb, lz + 0.008), faces='xXyYZ')
        for x in (-0.3, 0.3):
            b.box(S.BRONZE, (x - 0.05, ya - 0.06, -lz - e), (x + 0.05, yb, -lz), faces='xXyYz')
        # Mon de bronze no tampo
        AD.lathe(b, S.BRONZE, 0.0, 0.0, [(0.09, LID_TOP), (0.08, LID_TOP + 0.008), (0.0, LID_TOP + 0.01)], n=10)
        # Cordão laranja (sanada-himo) com a borla, preso no ferrolho da frente: o que é interativo
        zc = lz + 0.02
        AD.rope(b, S.PAPER, [(0.0, ya + 0.03, zc), (0.02, ya - 0.06, zc + 0.01), (0.0, ya - 0.14, zc + 0.01)], 0.012, n=4)
        AD.lathe(b, S.PAPER, 0.0, zc + 0.01, [(0.016, ya - 0.13), (0.028, ya - 0.17), (0.032, ya - 0.27), (0.0, ya - 0.29)], n=6)
        AD.rope(b, S.PAPER, [(-0.3, yb - 0.02, lz + 0.012), (-0.1, yb - 0.035, lz + 0.014), (0.1, yb - 0.035, lz + 0.014),
                             (0.3, yb - 0.02, lz + 0.012)], 0.01, n=4)
    b.col_box((-hx - 0.02, 0, -hz - 0.02), (hx + 0.02, LID_TOP, hz + 0.02))
    return b


def orange(p, c):
    """O cordão do baú (o único papel das ruínas)."""
    return True


TINT = W.make_tint(tide=TIDE, salt=0.08, orange=orange, dry_wood=(0.62, 0.6, 0.55), wet_wood=(0.42, 0.46, 0.38))


def tint(piece, mat, p, n, c):
    if piece == 'temple-chest':
        # O baú ficou guardado no alto do altar: laca escurecida, quase sem mancha de maré
        if mat == S.LACQUER:
            return W.scale((0.55, 0.72, 0.7), 0.88 + 0.16 * W.noise(p, 2.0))
        if mat == S.BRONZE:
            return W.mix(W.BRONZE_CLEAN, W.VERDIGRIS, max(0.0, W.noise(p, 4.0, seed=8) - 0.35) * 1.4)
    return TINT(piece, mat, p, n, c)


if __name__ == '__main__':
    pieces = [build_stump(), build_fallen(), build_beam(), build_steps(), build_altar(), build_chest()]
    CLOSE = [
        ('stump', dict(az=30, el=30, center=(0.0, 0.7, 0.0), size=2.4)),
    ]
    finish(pieces, name='temple-ruins', budget=1500, cols=3, gap=1.5, closeups=CLOSE, tint=tint, color_steps=32)
    hinge = (0, LID_Y, -CHEST_D / 2)
    shots = [
        ('chest', dict(az=30, el=22, center=(0.0, 0.45, 0.0), size=1.8, piece='temple-chest'), None),
        ('chest-open', dict(az=30, el=22, center=(0.0, 0.55, 0.0), size=1.8, piece='temple-chest'),
         lambda: W.turn_node('temple-chest_lid', hinge, -105)),
        ('steps', dict(az=40, el=20, center=(0.0, 0.3, 0.0), size=4.2, piece='temple-steps'),
         lambda: W.reset_node('temple-chest_lid')),
    ]
    W.render_shots('temple-ruins', shots)
    print(f'TEMPLE_RUINS bau: pivo_tampa=(0, {LID_Y}, {-CHEST_D / 2}) topo={LID_TOP} toco: topo={STUMP_H} raio={STUMP_R}')
