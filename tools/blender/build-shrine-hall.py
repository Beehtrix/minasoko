"""
Salão de santuário: corpo de reboco branco com estrutura de laca vermelha, portas de treliça na
frente, varanda em volta com guarda-corpo, escadaria de pedra e um telhado de telha em irimoya,
curvo e de beiral largo. Na frente, a corda de palha (shimenawa), o sino com a corda (suzu) e a
caixa de oferendas.

Kit 2 (detalhado): pilares redondos de laca sobre bases de pedra com anel de bronze no pé; consolos
(tokyō) no alto de cada pilar, contra a faixa de reboco branco; telhas redondas modeladas com os
discos no beiral, caibros de laca, cumeeira em camadas com telhas de demônio, beiradas da empena
arredondadas e o enfeite (gegyo); lanternas de papel penduradas nos quatro cantos do beiral;
molduras com profundidade em volta das portas e janelas; a varanda apoiada em pilaretes sobre
pedras, com o vão escuro por baixo e ferragens de bronze nos cantos; guarda-corpo com pilaretes de
cebola (giboshi) nas pontas; corda sagrada grossa sobre a porta do meio, com borlas e tiras de papel
(shide); e a caixa de oferendas com as ripas em cima. A colisão é a mesma da versão anterior.

A Nagi não entra: sobe a escadaria, dá a volta pela varanda (debaixo do beiral) e, do chão, pula
para se pendurar na aba do beiral e subir no telhado. Sobre a varanda, tudo o que sai da fachada
fica acima de ~2,1 m do piso; só a corda do sino e as borlas descem mais, por cima da caixa de
oferendas (que tem colisão e não deixa ninguém passar ali).

Rodar:  blender -b -P tools/blender/build-shrine-hall.py   (ou: npm run assets:build -- shrine-hall)
Gera:   assets-src/shrine-hall.blend, frontend/public/assets/models/shrine-hall.glb,
        docs/previews/shrine-hall.png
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
NX, NZ = 5, 3                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
FLOOR = 0.6                        # piso e varanda: três degraus acima do chão
PLATE = 3.2                        # topo das paredes (a aba do beiral fica a ~2,95 m do chão)
RAIL = 2.62                        # travessa acima das portas
DADO = 1.35                        # topo do lambri de tábuas
VER = 1.25                         # largura da varanda (fica inteira debaixo do beiral)
OVER = 1.4                         # beiral além da parede
HIP = 0.5                          # irimoya: quatro águas até a metade da subida
STAIR = 2.7                        # largura da escadaria
POST = 0.26                        # pilares redondos (só visual: a colisão do corpo é o bloco do frame)
BRACKET_Y = RAIL + S.BEAM / 2      # os consolos sentam na travessa de cima das portas
JAMB = 0.08                        # largura das molduras de porta e janela
DEPTH = 0.07                       # quanto as molduras saem da parede


def closed_bay(b, a, c, window=False):
    """Vão fechado: lambri de tábuas escuras, reboco branco e, se pedido, janela de treliça com moldura."""
    b.wall(a, c, FLOOR, DADO, S.DARK)
    b.wall(a, c, DADO, PLATE, S.PLASTER)
    if window:
        y0, y1 = DADO + 0.18, RAIL - 0.2
        a2, c2 = inset(a, c, 0.3)
        b.panel(a2, c2, y0, y1, 'lattice')
        moulding(b, a2, c2, y0, y1, sill=True)


def door_bay(b, a, c, pulls=False):
    """Vão com porta de santuário (duas folhas) entre ombreiras, tábuas dos lados e reboco em cima."""
    a2, c2 = inset(a, c, 0.24)
    b.wall(a, c, FLOOR, RAIL, S.DARK)
    b.panel(a2, c2, FLOOR + S.BEAM, RAIL - S.BEAM / 2 - 0.06, 'shrine-door', panels=2, offset=0.01)
    b.wall(a, c, RAIL, PLATE, S.PLASTER)
    moulding(b, a2, c2, FLOOR + S.BEAM, RAIL - S.BEAM / 2 - 0.06, sill=False)
    if pulls:   # puxadores de bronze no meio das duas folhas
        mid, out = plan_mid(a2, c2)
        with b.details():
            for s in (-1, 1):
                p = mid + Vector((s * 0.12, 0, 0)) if abs(out.z) > 0.5 else mid + Vector((0, 0, s * 0.12))
                disc(b, S.BRONZE, p + out * 0.03, FLOOR + 1.05, out, 0.045, 0.03)


def inset(a, c, d):
    """Encolhe o segmento de planta a–c em `d` metros de cada ponta."""
    a3, c3 = Vector((a[0], a[1])), Vector((c[0], c[1]))
    u = (c3 - a3).normalized()
    a3, c3 = a3 + u * d, c3 - u * d
    return (a3.x, a3.y), (c3.x, c3.y)


def plan_mid(a, c):
    """Meio do segmento de planta (como ponto 3D no chão) e a normal para fora do corpo."""
    mid = Vector(((a[0] + c[0]) / 2, 0, (a[1] + c[1]) / 2))
    out = Vector((0, 1, 0)).cross(Vector((c[0] - a[0], 0, c[1] - a[1]))).normalized()
    if out.dot(mid) < 0:
        out = -out
    return mid, out


def moulding(b, a, c, y0, y1, sill=True):
    """
    Moldura de laca em volta de uma abertura de `a` a `c` (planta), de y0 a y1: ombreiras, verga e,
    se pedido, peitoril; sai DEPTH da parede (dá sombra e profundidade).
    """
    mid, out = plan_mid(a, c)
    u = Vector((c[0] - a[0], 0, c[1] - a[1])).normalized()
    A, C = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    j = JAMB

    def piece(p0, p1, ya, yb, along):
        lo = p0 - out * 0.02
        hi = p1 + out * DEPTH
        x0, x1 = sorted((lo.x, hi.x))
        z0, z1 = sorted((lo.z, hi.z))
        b.box(S.LACQUER, (x0, ya, z0), (x1, yb, z1), along=along, faces='xXzZyY')

    along = 'x' if abs(u.x) > 0.5 else 'z'
    piece(A - u * j, A, y0 - (j if sill else 0), y1 + j, 'y')
    piece(C, C + u * j, y0 - (j if sill else 0), y1 + j, 'y')
    piece(A - u * j, C + u * j, y1, y1 + j, along)
    if sill:
        piece(A - u * (j + 0.04), C + u * (j + 0.04), y0 - j, y0, along)


def disc(b, mat, p, y, out, r, depth, n=6):
    """Disco (roseta, puxador) de `n` lados no plano da parede, centrado em (p.x, y, p.z), olhando para `out`."""
    side = Vector((0, 1, 0)).cross(out).normalized()
    prof = [(r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    AD.extrude(b, mat, prof, (p.x, y, p.z), side, (0, 1, 0), depth)


def underfloor(b, dx, dz):
    """
    Varanda sobre pilaretes: o vão de baixo fica escuro (tábuas recuadas) e, na borda, pilaretes de
    laca sobre pedras. A colisão continua o bloco do piso (a Nagi não entra ali de qualquer jeito).
    """
    back = 0.55
    b.box(S.DARK, (-dx + back, 0, -dz + back), (dx - back, FLOOR - 0.1, dz - back), along='x', faces='xXzZ')
    r, ins = 0.085, 0.12
    pts = []
    nx = max(2, round(2 * dx / K))
    nz = max(2, round(2 * dz / K))
    for i in range(nx + 1):
        x = -dx + ins + (2 * dx - 2 * ins) * i / nx
        pts += [(x, dz - ins), (x, -dz + ins)]
    for i in range(1, nz):
        z = -dz + ins + (2 * dz - 2 * ins) * i / nz
        pts += [(dx - ins, z), (-dx + ins, z)]
    for x, z in pts:
        if z > 0 and abs(x) < STAIR / 2 + 0.1:
            continue   # atrás da escadaria
        AD.column(b, S.LACQUER, x, z, 0.0, FLOOR - 0.16, r, n=8)
        with b.details():
            AD.stone_base(b, x, z, 0.0, 0.12, r * 1.9, r * 1.4)
    # Travessa baixa (ashigatame) ligando os pilaretes, rente à borda
    y0, y1 = 0.2, 0.3
    for x0, z0, x1, z1, along, faces in (
        (-dx + ins - 0.04, dz - ins - 0.04, dx - ins + 0.04, dz - ins + 0.04, 'x', 'ZyY'),
        (-dx + ins - 0.04, -dz + ins - 0.04, dx - ins + 0.04, -dz + ins + 0.04, 'x', 'zyY'),
        (dx - ins - 0.04, -dz + ins, dx - ins + 0.04, dz - ins, 'z', 'XyY'),
        (-dx + ins - 0.04, -dz + ins, -dx + ins + 0.04, dz - ins, 'z', 'xyY'),
    ):
        if z0 > 0:   # na frente, só dos lados da escadaria
            for xa, xb in ((x0, -STAIR / 2 - 0.05), (STAIR / 2 + 0.05, x1)):
                b.box(S.LACQUER, (xa, y0, z0), (xb, y1, z1), along=along, faces=faces + ('x' if xa > 0 else 'X'))
        else:
            b.box(S.LACQUER, (x0, y0, z0), (x1, y1, z1), along=along, faces=faces)


def posts_of(bays):
    """Pilares da volta do corpo: (x, z, direção para fora, é canto)."""
    out = []
    for px, pz in sorted({a for side in bays.values() for a, _ in side}):
        cx, cz = abs(abs(px) - X1) < 0.01, abs(abs(pz) - Z1) < 0.01
        d = Vector((math.copysign(1, px) if cx else 0, 0, math.copysign(1, pz) if cz else 0))
        out.append((px, pz, d.normalized(), cx and cz))
    return out


def giboshi(b, x, z, y):
    """Pilarete de canto do guarda-corpo, mais grosso, com a cebola de bronze (giboshi) em cima."""
    AD.column(b, S.LACQUER, x, z, y, y + 0.86, 0.065, n=8)
    AD.lathe(b, S.BRONZE, x, z, [(0.07, y + 0.84), (0.075, y + 0.9), (0.06, y + 0.92), (0.085, y + 0.98),
                                 (0.06, y + 1.05), (0.0, y + 1.14)], n=8, caps='y', sharp=(2,))


def shimenawa(b, x0, x1, z):
    """
    Corda sagrada grossa (estilo de Izumo) sobre a porta do meio, de um pilar ao outro, encostada
    na fachada: dois fios de palha torcidos em volta de uma curva caída, três borlas e tiras de
    papel. A corda fica acima de 2,2 m do piso; as borlas e o papel descem só sobre a caixa de oferendas.
    """
    y_end, sag = 3.0, 0.1

    def center(t):
        return Vector(((x0 + x1) / 2 + t * (x1 - x0) / 2, y_end - sag * (1 - t * t), z))

    n = 18
    for phase in (0.0, math.pi):
        pts, radii = [], []
        for i in range(n + 1):
            t = -1 + 2 * i / n
            thick = 0.045 + 0.04 * (1 - t * t)
            a = phase + t * 5 * math.pi
            pts.append(center(t) + Vector((0, math.cos(a), math.sin(a))) * thick * 0.55)
            radii.append(0.035 + 0.035 * (1 - t * t))
        AD.rope(b, S.THATCH, pts, radii, n=6, twist=1.5)
    for t in (-0.55, 0.0, 0.55):   # borlas de palha (sobre a caixa de oferendas)
        c = center(t)
        bot = c.y - (0.62 if t == 0 else 0.5)
        AD.lathe(b, S.THATCH, c.x, c.z, [(0.04, c.y - 0.06), (0.08, c.y - 0.18), (0.095, bot + 0.05), (0.0, bot)], n=6)
    for t in (-0.7, -0.25, 0.25, 0.7):   # tiras de papel
        c = center(t)
        AD.shide(b, c.x - 0.035, c.y - 0.05, c.z + 0.02, length=0.36 if abs(t) > 0.5 else 0.44, width=0.06)


def suzu(b, x, z, top):
    """
    Sino (suzu) pendurado do beiral na frente da porta do meio, com a corda trançada de pano
    vermelho e branco (suzu-no-o) descendo até pouco acima da caixa de oferendas.
    """
    y = top - 0.3   # o sino desce abaixo dos caibros, para aparecer debaixo do beiral
    b.box(S.DARK, (x - 0.01, y, z - 0.01), (x + 0.01, top, z + 0.01), faces='xXzZ')
    AD.lathe(b, S.BRONZE, x, z, [(0.03, y), (0.07, y - 0.02), (0.11, y - 0.09), (0.115, y - 0.16), (0.1, y - 0.22),
                                 (0.05, y - 0.25), (0.0, y - 0.26)], n=8, caps='')
    AD.lathe(b, S.BRONZE, x, z, [(0.0, y + 0.03), (0.025, y + 0.01), (0.03, y)], n=6)
    y0, y1 = y - 0.2, FLOOR + 0.95
    n = 10
    for phase, mat in ((0.0, S.LACQUER), (math.pi, S.PAPER)):
        pts = []
        for i in range(n + 1):
            yy = y0 + (y1 - y0) * i / n
            a = phase + i * 1.6
            pts.append(Vector((x + 0.022 * math.cos(a), yy, z + 0.022 * math.sin(a))))
        AD.rope(b, mat, pts, 0.026, n=5)
    AD.lathe(b, S.LACQUER, x, z, [(0.04, y1 + 0.02), (0.06, y1 - 0.1), (0.065, y1 - 0.22), (0.0, y1 - 0.24)], n=6)


def offering_box(b):
    """Caixa de oferendas (saisen-bako): a colisão de antes, ripas em cima e cantoneiras de bronze."""
    # (encostada na porta: sobram 0,77 m de varanda na frente dela para a Nagi passar)
    z0, z1 = Z1 + 0.08, Z1 + 0.48
    b.box(S.WOOD, (-0.55, FLOOR, z0), (0.55, FLOOR + 0.5, z1), along='x', faces='xXzZY', col=True)
    b.box(S.DARK, (-0.6, FLOOR + 0.46, Z1 + 0.05), (0.6, FLOOR + 0.55, z1), along='x', faces='xXZYy')
    with b.details():
        top = FLOOR + 0.55
        for k in range(5):   # ripas triangulares (a fenda entre elas é onde caem as moedas)
            zc = Z1 + 0.11 + k * 0.08
            AD.extrude(b, S.DARK, [(-0.035, 0), (0.035, 0), (0, 0.05)], (0, top, zc), (0, 0, 1), (0, 1, 0), 1.08)
        for sx in (-1, 1):   # cantoneiras de bronze: na quina de cima da frente e no pé
            x = sx * 0.6
            b.box(S.BRONZE, (min(x, x - sx * 0.08), FLOOR + 0.42, z1 - 0.08),
                  (max(x, x - sx * 0.08) + 0.005, top + 0.01, z1 + 0.01), faces='xXzZY')
            b.box(S.BRONZE, (sx * 0.555 - 0.025, FLOOR, z1 - 0.02), (sx * 0.555 + 0.025, FLOOR + 0.12, z1 + 0.01),
                  faces='xXzZY')
        disc(b, S.BRONZE, Vector((0, 0, z1 + 0.01)), FLOOR + 0.27, Vector((0, 0, 1)), 0.09, 0.02, n=10)


def build():
    b = Building('shrine-hall')
    rect = (-X1, -Z1, X1, Z1)
    dx, dz = X1 + VER, Z1 + VER     # meia largura e meia profundidade da varanda

    # Debaixo da varanda: pilaretes, travessa e o vão escuro (a colisão é o bloco do piso, mais abaixo)
    underfloor(b, dx, dz)

    # Corpo: estrutura de laca vermelha com pilares redondos sobre pedras
    bays = b.frame(rect, FLOOR, PLATE, NX, NZ, mat=S.LACQUER, post=POST, rail=RAIL - FLOOR, post_shape='round')
    front = bays['front']
    closed_bay(b, *front[0], window=True)
    for i, (a, c) in enumerate(front[1:4]):
        door_bay(b, a, c, pulls=(i == 1))
    closed_bay(b, *front[4], window=True)
    for side in ('left', 'right'):
        for i, (a, c) in enumerate(bays[side]):
            closed_bay(b, a, c, window=(i == 1))
    for i, (a, c) in enumerate(bays['back']):
        closed_bay(b, a, c, window=(i in (1, 3)))

    posts = posts_of(bays)
    with b.details():
        for x, z, d, corner in posts:
            AD.stone_base(b, x, z, FLOOR - 0.02, FLOOR + 0.12, POST * 0.85, POST * 0.62, n=10)
            AD.lathe(b, S.BRONZE, x, z, [(POST * 0.56, FLOOR + 0.1), (POST * 0.58, FLOOR + 0.16), (POST * 0.54, FLOOR + 0.19)],
                     n=10, caps='Y')
            # consolos no alto do pilar, sobre a travessa, contra a faixa de reboco
            AD.bracket_set(b, x, z, BRACKET_Y, d, steps=1, scale=0.9, reach=0.3, corner=corner)

    # Varanda em volta, de tábuas, com a borda de laca e cantoneiras de bronze
    b.deck((-dx, -dz, dx, dz), y=FLOOR, thickness=0.1, along='x', supports=False)
    e = 0.07
    for x0, z0, x1, z1, along, faces in (
        (-dx - e, dz - e, dx + e, dz + e, 'x', 'ZyYxX'), (-dx - e, -dz - e, dx + e, -dz + e, 'x', 'zyYxX'),
        (dx - e, -dz, dx + e, dz, 'z', 'XyY'), (-dx - e, -dz, -dx + e, dz, 'z', 'xyY'),
    ):
        b.box(S.LACQUER, (x0, FLOOR - 0.16, z0), (x1, FLOOR + 0.02, z1), along=along, faces=faces)
    with b.details():
        c = 0.2
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = sx * (dx + e + 0.01), sz * (dz + e + 0.01)
                for lo, hi in (((min(x, x - sx * c), FLOOR - 0.17, min(z, z - sz * 0.02)),
                                (max(x, x - sx * c), FLOOR + 0.03, max(z, z - sz * 0.02))),
                               ((min(x, x - sx * 0.02), FLOOR - 0.17, min(z, z - sz * c)),
                                (max(x, x - sx * 0.02), FLOOR + 0.03, max(z, z - sz * c)))):
                    b.box(S.BRONZE, lo, hi, faces='xXzZY')

    # Escadaria de pedra na frente e guarda-corpo no resto da volta
    b.steps((0, FLOOR, dz), '+z', STAIR, rise=0.2, run=0.36, mat=S.STONE)
    s = STAIR / 2 + 0.12
    for a, c in (((-dx, dz), (-s, dz)), ((s, dz), (dx, dz)), ((dx, dz), (dx, -dz)),
                 ((dx, -dz), (-dx, -dz)), ((-dx, -dz), (-dx, dz))):
        b.railing(a, c, FLOOR, height=0.78, mat=S.LACQUER)
    with b.details():   # pilaretes de cebola nos cantos e nas pontas do lado da escada
        for x, z in ((-dx, dz), (-s, dz), (s, dz), (dx, dz), (dx, -dz), (-dx, -dz)):
            giboshi(b, x, z, FLOOR)

    # Telhado de telha em irimoya, curvo, com empena de reboco e treliça
    roof = b.roof(rect, PLATE, S.ROOF_TILED, hip=HIP, gable_mat=S.PLASTER, overhang=OVER,
                  pitch=math.radians(31), lift=0.5, sag=0.42, corner_span=2.2, ridge=(0.38, 0.3),
                  detail=True, fascia_mat=S.LACQUER, rafter_mat=S.LACQUER, double_rafters=True,
                  gegyo=False)
    ridge = roof['ridge_y']
    xg = roof['half'][0] - (Z1 + OVER) * HIP - 0.4      # plano da empena (gable_inset padrão)
    for sign in (1, -1):
        gx = sign * xg
        # (baixa o bastante para os cantos da moldura não furarem as águas, que descem dos lados)
        b.panel((gx, -0.55), (gx, 0.55), ridge - 1.7, ridge - 1.0, 'lattice')
        moulding(b, (gx, -0.55), (gx, 0.55), ridge - 1.7, ridge - 1.0, sill=True)
    with b.details():
        # Enfeite da empena (gegyo) desenhado aqui, mais baixo e estreito que o do kit: com a empena
        # recuada do irimoya, as abas do padrão furavam as águas
        apex = ridge - 0.3 - 0.27
        w = 0.24
        prof = [(-w, 0.0), (-w * 0.7, -0.1), (-w * 0.35, -0.13), (0.0, -0.3), (w * 0.35, -0.13), (w * 0.7, -0.1), (w, 0.0)]
        for sign in (1, -1):
            AD.extrude(b, S.LACQUER, prof, (sign * (xg + 0.03), apex, 0.0), (0, 0, 1), (0, 1, 0), 0.06)
            disc(b, S.BRONZE, Vector((sign * (xg + 0.065), 0, 0)), apex - 0.1, Vector((sign, 0, 0)), 0.04, 0.02)
    with b.details():   # lanternas de papel penduradas nos cantos do beiral
        for tip in roof['tips']:
            AD.paper_lantern(b, tip.x, tip.y - 0.3, tip.z, cord=0.22, n=8)

    # Corda sagrada sobre a porta do meio, o sino e a caixa de oferendas
    (mx0, _), (mx1, _) = front[2]
    with b.details():
        shimenawa(b, mx0 + POST / 2 + 0.01, mx1 - POST / 2 - 0.01, Z1 + 0.17)
        suzu(b, 0.0, Z1 + 0.36, 3.02)
    offering_box(b)
    return b


CLOSE = [
    ('entrance', dict(az=15, el=6, center=(0.0, 2.2, Z1 + 0.6), size=4.4)),
    ('eave', dict(az=40, el=-8, center=(X1 + 0.7, 2.9, Z1 + 0.7), size=3.6)),
    ('rope', dict(az=20, el=-14, center=(0.0, 2.7, Z1 + 0.4), size=2.6)),
    ('gable', dict(az=70, el=14, center=(X1 + 0.6, 4.6, 0.0), size=5.0)),
]
finish(build(), budget=15000, closeups=CLOSE)
