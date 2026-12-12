"""
Poço da vila: boca redonda de pedra (corpo de alvenaria e a borda de quatro pedras lavradas, com as
juntas abertas) com água escura lá dentro, laje de pedra em volta, dois pilares roliços de madeira
sobre pedras de base com um telhadinho de tábuas de duas águas, viga da roldana, roldana torneada
com a corda de palha passando no sulco, um balde pendurado sobre a boca e o outro lá embaixo, na
água (o par de baldes do tsurube), e a tampa de tábuas cobrindo metade da boca.

Kit 2 (detalhado): boca torneada com as juntas da borda, telhado de tábuas com ripas e caibros
(roof detail=True), enfeite recortado na empena, ponteiras de bronze nas terças e na cumeeira,
mãos-francesas e vigas chanfradas, roldana com sulco e eixo, baldes de aduelas com aros e a concha
(hishaku) de bambu pendurada por fora de um pilar. Nada disso tem colisão: os cinco sólidos são os
mesmos de antes.

Planta: os pilares ficam em x = -0,95 e +0,95, a cumeeira corre de um ao outro e as águas caem para
a frente (+z) e para trás.

Jogo: a boca (prisma maciço de 0,80 m), os pilares e o telhado seguram a Nagi. A laje do chão tem
5 cm e não tem colisão (ela pisa no chão e os pés somem na laje). A aba de colisão do beiral fica na
faixa em que ela se pendura vinda do chão.

Rodar:  blender -b -P tools/blender/build-well.py   (ou: npm run assets:build -- well)
Gera:   assets-src/well.blend, frontend/public/assets/models/well.glb, docs/previews/well.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- boca ----------
SIDES = 8              # a colisão da boca é um prisma de oito lados
CAP_R = 0.72           # apótema do prisma de colisão (1,44 m de face a face)
RIM_Y = 0.8            # topo da boca
INNER_R = 0.5          # raio do furo
WATER_Y = RIM_Y - 0.4  # água 0,40 m abaixo da borda
SLAB = (1.3, 1.1)      # meia largura e meia profundidade da laje do chão
SLAB_H = 0.05

# ---------- pilares e telhado ----------
POST_X = 0.95
POST = 0.14
PLATE = 2.48           # topo das terças, onde o telhado assenta
ROOF_HALF_Z = 0.42     # meia distância entre as terças
ROOF = dict(S.ROOF_BOARD, pitch=math.radians(28), overhang=0.45, verge=0.3)
BEAM_Y = 2.02          # eixo da viga da roldana

# ---------- roldana, corda e baldes ----------
WHEEL_R, WHEEL_T = 0.13, 0.06
WHEEL_Y = BEAM_Y - 0.07 - 0.17      # eixo da roldana
GROOVE = 0.105                      # raio no fundo do sulco, onde a corda corre
ROPE = 0.014
BUCKET_Y = 0.98                     # fundo do balde de cima (acima da borda)
BUCKET_H = 0.3
BUCKET_R = (0.13, 0.16)             # raio no fundo e na boca


def spin(b, mat, c, ax, prof, n=12, arc=None, sharp=(), caps='', ends=False, smooth=True):
    """
    Sólido de revolução em torno de um eixo qualquer (o AD.lathe só gira em volta do vertical):
    centro `c`, eixo `ax`, perfil [(raio, altura ao longo do eixo), ...]. O perfil anda em sentido
    anti-horário no plano (raio, altura), com o material à esquerda: subindo por fora, voltando por
    cima, descendo por dentro; as faces saem viradas para fora do material.
    `arc`: (a0, a1) em radianos faz só um gomo (pedra de um anel); `ends` fecha os dois cortes.
    `sharp`: índices do perfil com aresta viva. `caps`: 'y'/'Y' fecham o começo/fim do perfil.
    """
    c, ax = Vector(c), Vector(ax).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.dot(UP)) > 0.9 else UP
    e1 = (ref - ax * ref.dot(ax)).normalized()
    e2 = ax.cross(e1).normalized()
    full = arc is None
    a0, a1 = (0.0, 2 * math.pi) if full else arc
    cols = n if full else n + 1
    angles = [a0 + (a1 - a0) * j / n for j in range(cols)]

    def radial(a):
        return e1 * math.cos(a) + e2 * math.sin(a)

    def ring(r, h):
        return [c + ax * h + radial(a) * max(r, 1e-4) for a in angles]

    rmax = max(r for r, _ in prof) or 0.01
    du = (a1 - a0) * rmax / n / T
    dist = [0.0]
    for (ra, ha), (rb, hb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(rb - ra, hb - ha))
    cuts = [0] + sorted(i for i in sharp if 0 < i < len(prof) - 1) + [len(prof) - 1]
    mb = b.mb(mat)
    span = n
    for s0, s1 in zip(cuts, cuts[1:]):
        seg = prof[s0:s1 + 1]
        P = [ring(r, h) for r, h in seg]
        UV = [[(j * du, dist[s0 + i] / T) for j in range(n + 1)] for i in range(len(seg))]
        first = AD.grid(b, mat, P, UV, smooth=smooth, closed=full)
        # Orientação: a primeira face que não é degenerada decide para que lado todas olham
        for k in range(first, len(mb.faces)):
            v = [mb.verts[i] for i in mb.faces[k]]
            nrm = (v[1] - v[0]).cross(v[3] - v[0]) + (v[2] - v[1]).cross(v[3] - v[2])
            if nrm.length < 1e-10:
                continue
            i, j = divmod(k - first, span)
            (ra, ha), (rb, hb) = seg[i], seg[i + 1]
            want = radial((angles[j] + angles[(j + 1) % cols]) / 2 if j + 1 < cols else angles[j]) * (hb - ha) \
                - ax * (rb - ra)
            if nrm.dot(want) < 0:
                for q in range(first, len(mb.faces)):
                    mb.faces[q] = tuple(reversed(mb.faces[q]))
                    mb.uvs[q] = list(reversed(mb.uvs[q]))
            break
    for key, k, sign in (('y', 0, -1), ('Y', len(prof) - 1, 1)):
        r, h = prof[k]
        if key in caps and r > 1e-4:
            rim = ring(r, h)
            b.quad(mat, rim if full else rim + [c + ax * h], out=ax * sign)
    if ends and not full:
        for a, sign in ((a0, -1), (a1, 1)):
            pts = [c + ax * h + radial(a) * r for r, h in prof]
            tangent = radial(a + math.pi / 2)
            b.quad(mat, pts, [(r / T, h / T) for r, h in prof], out=tangent * sign)


def ring8(r, y):
    """Polígono de oito lados (apótema r) com as faces viradas para os eixos: a planta da colisão."""
    r = r / math.cos(math.pi / SIDES)
    return [(r * math.cos(2 * math.pi * (i + 0.5) / SIDES), y, r * math.sin(2 * math.pi * (i + 0.5) / SIDES))
            for i in range(SIDES)]


def slab(b):
    """Laje de pedra do chão com os cantos arredondados (a textura de pedra desenha as lajotas)."""
    sx, sz = SLAB
    rc, prof = 0.3, []
    for cx, cz, a0 in ((sx - rc, sz - rc, 0), (-sx + rc, sz - rc, 90), (-sx + rc, -sz + rc, 180), (sx - rc, -sz + rc, 270)):
        for k in range(4):
            a = math.radians(a0 + 30 * k)
            prof.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
    top = [(x, SLAB_H, z) for x, z in prof]
    b.quad(S.STONE, top, out=(0, 1, 0))
    for (ax_, az), (bx, bz) in zip(prof, prof[1:] + prof[:1]):
        b.quad(S.STONE, [(ax_, 0, az), (bx, 0, bz), (bx, SLAB_H, bz), (ax_, SLAB_H, az)], out=(ax_ + bx, 0, az + bz))


def mouth(b):
    """
    Boca torneada: corpo de alvenaria (a textura de pedra desenha as fiadas), assentado num rodapé,
    e a borda de cima em quatro pedras lavradas, cada uma um gomo do anel, com juntas abertas entre
    elas; por dentro, a parede de pedra desce até a água escura.
    """
    o = (0, 0, 0)
    spin(b, S.STONE, o, UP, [(0.71, 0.0), (0.71, 0.06), (0.675, 0.085), (0.68, 0.34), (0.665, 0.62)],
         n=16, sharp=(1, 2))
    gap = 0.018 / 0.7   # meia junta em radianos
    cap = [(0.5, 0.62), (0.655, 0.62), (0.705, 0.64), (0.725, 0.665), (0.725, 0.765), (0.71, 0.792),
           (0.685, RIM_Y), (0.525, RIM_Y), (0.505, 0.79), (0.5, 0.775)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        spin(b, S.GRANITE, o, UP, cap, n=4, arc=(a + gap, a + math.pi / 2 - gap), sharp=(1, 2, 4, 7), ends=True)
    spin(b, S.STONE, o, UP, [(INNER_R, 0.775), (INNER_R, WATER_Y - 0.01)], n=16, smooth=True)
    # Água: um ponto só da madeira escura, para ficar lisa e sem veio
    water = [(INNER_R * math.sin(2 * math.pi * k / 16), WATER_Y, INNER_R * math.cos(2 * math.pi * k / 16)) for k in range(16)]
    b.quad(S.DARK, water, [(0.31 + p[0] * 0.02, 0.47 + p[2] * 0.02) for p in water], out=(0, 1, 0))
    plan = [(p[0], p[2]) for p in ring8(CAP_R, 0)]
    b.col_prism(plan, 0, RIM_Y)


def lid(b):
    """Tampa de tábuas apoiada na borda, cobrindo a metade de trás da boca, com duas travessas e a alça."""
    y0, y1 = RIM_Y, RIM_Y + 0.03
    zs = [-0.62, -0.42, -0.23, -0.07]
    for za, zb in zip(zs, zs[1:]):
        za, zb = za + 0.005, zb - 0.005
        half = math.sqrt(0.7 ** 2 - za ** 2) - 0.02   # as quinas de fora ainda apoiam na borda
        b.box(S.WOOD, (-half, y0, za), (half, y1, zb), along='x', faces='xXzZY')
    with b.details():
        for x in (-0.2, 0.2):
            b.box(S.DARK, (x - 0.035, y1, -0.56), (x + 0.035, y1 + 0.025, -0.1), along='z', faces='xXzZY')
        AD.rope(b, S.THATCH, [(-0.1, y1 + 0.025, -0.38), (-0.06, y1 + 0.07, -0.38), (0.06, y1 + 0.07, -0.38),
                              (0.1, y1 + 0.025, -0.38)], 0.012, n=5)


def bucket(b, x, y, z, handle=True):
    """Balde de aduelas (a textura de tábuas faz as aduelas) com dois aros de bronze e o fundo escuro."""
    r0, r1 = BUCKET_R
    top = y + BUCKET_H
    rim = [(r0, y), (r1, top), (r1 - 0.015, top), (r1 - 0.02, top - 0.05)]
    AD.lathe(b, S.WOOD, x, z, rim, n=10, sharp=(1, 2), caps='y')
    inside = [(x + (r1 - 0.02) * math.sin(2 * math.pi * k / 10), top - 0.05, z + (r1 - 0.02) * math.cos(2 * math.pi * k / 10))
              for k in range(10)]
    b.quad(S.DARK, inside, out=(0, 1, 0))
    for f in (0.18, 0.74):  # aros
        ra, rb = r0 + (r1 - r0) * f + 0.007, r0 + (r1 - r0) * (f + 0.12) + 0.007
        ya, yb = y + BUCKET_H * f, y + BUCKET_H * (f + 0.12)
        AD.lathe(b, S.BRONZE, x, z, [(ra - 0.004, ya), (ra, ya + 0.006), (rb, yb - 0.006), (rb - 0.004, yb)], n=10,
                 sharp=(1, 2))
    if not handle:
        return top
    # Duas aduelas mais altas e a travessa entre elas, onde a corda amarra
    bar_y = top + 0.11
    for s in (1, -1):
        zs = z + s * (r1 - 0.02)
        b.box(S.WOOD, (x - 0.025, top - 0.04, zs - 0.015), (x + 0.025, bar_y + 0.025, zs + 0.015), faces='xXzZY')
    AD.chamfer_beam(b, S.DARK, (x, bar_y, z - r1 + 0.02), (x, bar_y, z + r1 - 0.02), 0.035, 0.035)
    return bar_y


def pulley(b):
    """Roldana torneada com o sulco da corda, eixo de ferro e as duas talas presas na viga."""
    h = WHEEL_T / 2
    c = (0.0, WHEEL_Y, 0.0)
    spin(b, S.WOOD, c, (0, 0, 1), [(0.0, -h), (WHEEL_R - 0.006, -h), (WHEEL_R, -h + 0.008), (GROOVE, 0.0),
                                    (WHEEL_R, h - 0.008), (WHEEL_R - 0.006, h), (0.0, h)], n=14, sharp=(1, 3, 5))
    spin(b, S.BRONZE, c, (0, 0, 1), [(0.0, -h - 0.075), (0.035, -h - 0.075), (0.035, -h), (0.035, h), (0.035, h + 0.075),
                                      (0.0, h + 0.075)], n=8, sharp=(1, 4))
    for s in (1, -1):  # talas
        z0, z1 = sorted((s * (h + 0.012), s * (h + 0.045)))
        b.box(S.DARK, (-0.05, WHEEL_Y - 0.07, z0), (0.05, BEAM_Y - 0.07, z1), faces='xXzZy')
        spin(b, S.BRONZE, (0, WHEEL_Y, s * (h + 0.045)), (0, 0, s), [(0.045, 0.0), (0.04, 0.012), (0.0, 0.016)], n=8,
             caps='y')


def rope(b, bar_y, low_bar_y):
    """
    Corda de palha: desce do sulco pela esquerda até o balde de cima, dá meia volta por cima da
    roldana e desce pela direita, por dentro da boca, até o balde que está na água.
    """
    rr = GROOVE + ROPE * 0.6
    pts = [(-rr, bar_y + 0.01, 0.0), (-rr, WHEEL_Y - 0.3, 0.0)]
    pts += [(-rr * math.cos(math.pi * k / 8), WHEEL_Y + rr * math.sin(math.pi * k / 8), 0.0) for k in range(9)]
    pts += [(rr, WHEEL_Y - 0.5, 0.0), (rr, RIM_Y, 0.0), (rr, low_bar_y + 0.01, 0.0)]
    AD.rope(b, S.THATCH, pts, ROPE, n=5, twist=3.0)
    # nós em volta das travessas dos baldes
    for x, y in ((-rr, bar_y), (rr, low_bar_y)):
        AD.lathe(b, S.THATCH, x, 0.0, [(0.012, y - 0.03), (0.028, y - 0.01), (0.028, y + 0.03), (0.012, y + 0.05)], n=6)


def ladle(b):
    """Concha de bambu (hishaku) pendurada num pino, na face de fora do pilar da direita."""
    x = POST_X + POST / 2 + 0.05   # eixo do cabo, 5 cm fora da face do pilar
    with b.details():
        spin(b, S.DARK, (POST_X + POST / 2 - 0.01, 1.5, 0.0), (1, 0, 0),
             [(0.0, 0.0), (0.01, 0.0), (0.01, 0.07), (0.016, 0.075), (0.0, 0.085)], n=6, sharp=(1, 2))   # pino
        AD.lathe(b, S.BAMBOO, x, 0.0, [(0.011, 0.97), (0.011, 1.5)], n=6, caps='Y')                    # cabo
        # copo de bambu de lado, com a boca virada para a frente
        spin(b, S.BAMBOO, (x, 0.93, -0.04), (0, 0, 1), [(0.0, 0.0), (0.045, 0.0), (0.047, 0.04), (0.045, 0.085),
                                                         (0.04, 0.085), (0.04, 0.075)], n=8, sharp=(1, 3, 4))
        b.quad(S.DARK, [(x + 0.04 * math.cos(2 * math.pi * k / 8), 0.93 + 0.04 * math.sin(2 * math.pi * k / 8), 0.035)
                        for k in range(8)], out=(0, 0, 1))


def gegyo(b, x, y, sign):
    """Enfeite recortado (gegyo) pregado no alto da empena, logo abaixo da cumeeira."""
    w, h = 0.26, 0.24
    prof = [(0, 0), (w * 0.55, -h * 0.15), (w, -h * 0.55), (w * 0.62, -h * 0.62), (w * 0.35, -h),
            (0, -h * 0.82), (-w * 0.35, -h), (-w * 0.62, -h * 0.62), (-w, -h * 0.55), (-w * 0.55, -h * 0.15)]
    AD.extrude(b, S.DARK, prof, (x + sign * 0.03, y, 0.0), (0, 0, 1), (0, 1, 0), 0.03)
    AD.extrude(b, S.BRONZE, [(0.03 * math.cos(2 * math.pi * k / 6), 0.03 * math.sin(2 * math.pi * k / 6)) for k in range(6)],
               (x + sign * 0.055, y - h * 0.45, 0.0), (0, 0, 1), (0, 1, 0), 0.025)


def build():
    b = Building('well')
    slab(b)
    mouth(b)
    lid(b)

    # Pilares roliços sobre pedras de base, braços sobre eles, terças e a viga da roldana
    arm_y = PLATE - 0.12 - 0.14
    for sign in (1, -1):
        x = sign * POST_X
        AD.stone_base(b, x, 0.0, 0.0, 0.14, 0.15, 0.12, n=10)
        b.post(x, 0, 0.13, arm_y + 0.02, size=0.15, mat=S.DARK, col=False, shape='round')
        b.col_box((x - POST / 2, 0, -POST / 2), (x + POST / 2, arm_y, POST / 2))
        with b.details():
            AD.lathe(b, S.BRONZE, x, 0.0, [(0.088, 0.13), (0.092, 0.15), (0.092, 0.2), (0.084, 0.21)], n=10, sharp=(1, 2))
        # braço sobre o pilar, com as pontas cortadas em viés
        za = ROOF_HALF_Z + 0.2
        for s in (1, -1):
            AD.extrude(b, S.DARK, [(0, arm_y), (s * za, arm_y), (s * (za + 0.04), arm_y + 0.14), (0, arm_y + 0.14)],
                       (x, 0, 0), (0, 0, 1), (0, 1, 0), 0.12)
        # mão-francesa do pilar ao braço, dos dois lados
        for s in (1, -1):
            AD.chamfer_beam(b, S.DARK, (x, arm_y - 0.42, s * 0.05), (x, arm_y + 0.02, s * (ROOF_HALF_Z - 0.04)), 0.06, 0.06)
    for s in (1, -1):
        z = s * ROOF_HALF_Z
        xe = POST_X + 0.22
        AD.chamfer_beam(b, S.DARK, (-xe, arm_y + 0.2, z), (xe, arm_y + 0.2, z), 0.12, 0.12, cut=0.18)
        with b.details():
            for sx in (1, -1):   # ponteiras de bronze nas terças
                x0, x1 = sorted((sx * (xe - 0.07), sx * (xe + 0.008)))
                b.box(S.BRONZE, (x0, arm_y + 0.135, z - 0.068), (x1, PLATE + 0.008, z + 0.068), along='x')
    AD.chamfer_beam(b, S.DARK, (-POST_X, BEAM_Y, 0), (POST_X, BEAM_Y, 0), 0.12, 0.14, cut=0.18)
    with b.details():
        for sx in (1, -1):   # cintas de bronze onde a viga entra nos pilares
            x0, x1 = sorted((sx * (POST_X - 0.16), sx * (POST_X - 0.1)))
            b.box(S.BRONZE, (x0, BEAM_Y - 0.078, -0.068), (x1, BEAM_Y + 0.078, 0.068), along='x', faces='xXyYzZ')

    # Telhadinho de tábuas de duas águas (ripas e caibros do kit 2), com empena de tábuas e forro
    rect = (-POST_X - 0.1, -ROOF_HALF_Z, POST_X + 0.1, ROOF_HALF_Z)
    roof = b.roof(rect, PLATE, ROOF, axis='x', gable_mat=S.WOOD, detail=True)
    peak = roof['ridge_y'] - ROOF['ridge'][1] - ROOF['thickness']
    x0, z0, x1, z1 = rect
    for z in (z0, z1):
        b.quad(S.WOOD, [(x0, PLATE, z), (x1, PLATE, z), (x1, peak, 0), (x0, peak, 0)], out=(0, -1, 0))
    for sign in (1, -1):
        x = sign * (x1 - 0.01)
        b.quad(S.WOOD, [(x, PLATE, z0), (x, PLATE, z1), (x, peak, 0)], out=(-sign, 0, 0))
    with b.details():
        ry = roof['ridge_y']
        hx = x1 + ROOF['verge'] + 0.0
        for sign in (1, -1):
            gegyo(b, sign * x1, peak - 0.02, sign)
        # capa roliça sobre a cumeeira, com as tampas de bronze nas pontas
        # (o rolo engole as quinas de cima da caixa da cumeeira)
        AD.rope(b, S.DARK, [(-hx + 0.03, ry - 0.05, 0.0), (hx - 0.03, ry - 0.05, 0.0)], 0.115, n=8)
        for sign in (1, -1):
            spin(b, S.BRONZE, (sign * (hx - 0.04), ry - 0.05, 0.0), (sign, 0, 0),
                 [(0.11, 0.0), (0.125, 0.01), (0.125, 0.04), (0.09, 0.06), (0.0, 0.065)], n=8, sharp=(1, 2), caps='y')

    # Roldana, balde de cima pendurado sobre a boca e o de baixo boiando na água
    pulley(b)
    with b.details():
        bar_y = bucket(b, -(GROOVE + ROPE * 0.6), BUCKET_Y, 0.0)
        low_bar = bucket(b, GROOVE + ROPE * 0.6, WATER_Y - 0.17, 0.0)
        rope(b, bar_y, low_bar)
    ladle(b)
    return b


CLOSE = [
    ('pulley', dict(az=25, el=8, center=(0.0, 1.55, 0.0), size=1.5)),
    ('mouth', dict(az=20, el=40, center=(0.0, 0.6, 0.0), size=2.0)),
    ('roof', dict(az=60, el=-10, center=(1.0, 2.45, 0.0), size=1.6)),
    ('gable', dict(az=35, el=20, center=(1.3, 2.6, 0.3), size=1.4)),
]
finish(build(), budget=3000, closeups=CLOSE)
