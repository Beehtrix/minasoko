"""
Forno de cerâmica em degraus (noborigama), ao lado da oficina do oleiro: três câmaras abobadadas de
barro em sequência, cada uma um degrau acima da outra sobre uma rampa de pedra, com a fornalha baixa
na frente (+z) e a chaminé de pedra no fundo (-z). Por cima, um telheiro aberto de tábuas com pedras,
em dois lances (o de trás mais alto, acompanhando a subida), sobre seis pilares.

Lateral direita: portinholas em arco fechadas com pedras e um respiro por câmara. Lateral esquerda,
sob o beiral: lenha em fiadas, torno de oleiro, tina de barro molhado e uma prateleira com potes e
tigelas crus (alguns esmaltados). Na frente, à direita, o monte de cacos.

Kit 2 (detalhado): as câmaras viram abóbadas lisas e arredondadas (meio barril "inchado", com as
pontas caindo em curva e a frente em cúpula), cada uma com a portinhola em arco de aduelas de pedra
fechada com tijolos, e bocas de alimentação redondas com moldura de pedra e tampa de barro dos dois
lados. A fornalha ganha a boca em arco com brasas, uma tampa de ferro encostada e a corda sagrada
(shimenawa) com tiras de papel; o coletor de fumaça é uma massa de barro arredondada e a chaminé tem
anéis de pedra. O telheiro tem pilares roliços sobre pedras, mãos-francesas chanfradas, ripas
modeladas nas águas e uma lanterna. A lenha é feita de achas rachadas com as pontas modeladas, e os
potes, tigelas e garrafas são torneados, numa prateleira de duas tábuas. A colisão é a mesma.

Jogo: é um telheiro aberto, a Nagi ANDA por baixo dele. A colisão do telhado é oca (uma laje por
água e uma aba plana em cada beiral do lance da frente), para ela andar no corredor da esquerda e
subir pulando da fornalha para as câmaras, de degrau em degrau, até a chaminé. De fora, ela se
pendura no beiral do lance da frente (aba a ~2,8 m), anda até a cumeeira e pula para o lance de trás.

Rodar:  blender -b -P tools/blender/build-kiln.py   (ou: npm run assets:build -- kiln)
Gera:   assets-src/kiln.blend, frontend/public/assets/models/kiln.glb, docs/previews/kiln.png
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

T = S.TILE_M
XP = 2.5                            # eixo dos pilares (meia largura do telheiro)
POST = 0.18
POST_R = 0.11                       # raio do pilar roliço (só visual: os pilares não têm colisão)
Z_FRONT, Z_MID, Z_BACK = 3.9, 0.9, -3.3   # fileiras de pilares
PLATE_F, PLATE_B = 2.8, 3.45        # topo das vigas do lance da frente e do de trás
ROOF = dict(S.ROOF_BOARD, overhang=0.7, verge=0.4)
LIP = 0.9                           # largura da aba plana de colisão no beiral do lance da frente
SLAB = 0.16                         # espessura das lajes inclinadas de colisão
RAFTER = 0.09

# Forno: fornalha e três câmaras de 2,0 m, cada uma 0,45 m acima da anterior
KX = 1.2                            # meia largura das câmaras
PLINTH_X = 1.28                     # meia largura da rampa de pedra
VAULT_H = 1.0                       # (antiga abóbada de 5 faces: a colisão usa o topo plano dela)
TOP_H = VAULT_H * math.sin(math.radians(72))
VAULT_TOP = 0.97                    # altura da abóbada lisa no meio (3 cm acima do topo da colisão)
VAULT_P = 3.0                       # expoente da superelipse: abóbada cheia, de ombros largos
VAULT_SEG = 12                      # faces em volta da abóbada
FIRE = (-0.8, 2.9, 0.8, 3.9)        # fornalha: x0, z0, x1, z1
FIRE_H = 0.75
CHAMBERS = [(2.9, 0.9, 0.2), (0.9, -1.1, 0.65), (-1.1, -3.1, 1.1)]   # z da frente, z de trás, base
FLUE_H = 3.2                        # coletor de fumaça de barro, entre a última câmara e a chaminé
CHIMNEY = (-0.4, -4.55, 0.4, -3.75)
CHIMNEY_H = 4.75

# Lateral esquerda (entre os pilares e a borda do beiral)
SIDE_X0, SIDE_X1 = -2.95, -2.33
WOOD_Z = (2.0, 3.98)                # lenha (a caixa de colisão engole o pilar do canto da frente)
WOOD_H = 1.15
WORK_Z = (-3.38, -0.2)              # prateleira, tina e torno (a caixa engole o pilar do canto de trás)
WORK_H = 0.85
RACK_Z = (-3.38, -1.75)


def poly(b, mat, pts, out):
    """Face plana de vários lados (convexa), com a textura projetada em metros."""
    pts = [Vector(p) for p in pts]
    n = Vector(out).normalized()
    if abs(n.y) > 0.7:
        uvs = [(p.x / T, p.z / T) for p in pts]
    else:
        t = Vector((0, 1, 0)).cross(n).normalized()
        uvs = [(p.dot(t) / T, p.y / T) for p in pts]
    AD._emit(b.mb(mat), pts, uvs, out)


def arch_pts(w, h, n=6):
    """Contorno de um vão em arco pleno: ombreiras de altura `h`, meia largura `w` (u, v)."""
    return [(w, 0.0)] + [(w * math.cos(math.pi * k / n), h + w * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(-w, 0.0)]


def arch_ring(b, mat, origin, U, w, h, ring, depth, n=6):
    """
    Moldura de pedra em volta de um vão em arco: duas ombreiras e `n` aduelas. `origin` = meio da
    soleira, no meio da espessura; `U` = direção horizontal ao longo da face (a face olha para U x cima).
    """
    V = (0, 1, 0)
    for s in (1, -1):
        prof = [(s * w, 0.0), (s * (w + ring), 0.0), (s * (w + ring), h), (s * w, h)]
        AD.extrude(b, mat, prof, origin, U, V, depth)
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        r1 = w + ring * (1.25 if k in (n // 2 - 1, n // 2) else 1.0)   # aduelas do alto um pouco maiores
        prof = [(w * math.cos(a0), h + w * math.sin(a0)), (r1 * math.cos(a0), h + r1 * math.sin(a0)),
                (r1 * math.cos(a1), h + r1 * math.sin(a1)), (w * math.cos(a1), h + w * math.sin(a1))]
        AD.extrude(b, mat, prof, origin, U, V, depth)


def disc(b, mat, c, nrm, r, depth, n=6):
    """Tampa/moldura redonda (polígono de `n` lados com espessura), de frente para `nrm`."""
    nrm = Vector(nrm).normalized()
    U = nrm.cross(Vector((0, 1, 0)))
    if U.length < 1e-4:
        U = Vector((1, 0, 0))
    U.normalize()
    V = nrm.cross(U)   # U x V = nrm
    prof = [(r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    AD.extrude(b, mat, prof, c, U, V, depth)


def col_slab(b, lo, hi, width, thick=SLAB):
    """
    Laje inclinada só de colisão: a face de cima vai do ponto `lo` ao `hi` (meio de cada borda) e tem
    `width` de largura. Usa beam(col=True) do kit, que cria o sólido convexo, e descarta a malha
    visível que vem junto (o kit não tem um sólido inclinado sem malha).
    """
    lo, hi = Vector(lo), Vector(hi)
    d = (hi - lo).normalized()
    up = d.cross(Vector((0, 1, 0)).cross(d).normalized())
    mb = b.mb(S.DARK)
    nv, nf = len(mb.verts), len(mb.faces)
    b.beam(S.DARK, lo - up * (thick / 2), hi - up * (thick / 2), width, thick, col=True)
    del mb.verts[nv:], mb.weights[nv:], mb.faces[nf:], mb.uvs[nf:], mb.smooth[nf:]


def rafter(b, z, sign, eave, peak, w=0.08, d=RAFTER):
    """Caibro sob as tábuas, do beiral (x, y) à cumeeira (0, y): fundo, dois lados e o topo no beiral."""
    (xa, ya), yb = eave, peak
    xa *= sign
    length = math.hypot(xa, yb - ya) / T
    h = w / 2
    b.quad(S.DARK, [(xa, ya - d, z - h), (xa, ya - d, z + h), (0, yb - d, z + h), (0, yb - d, z - h)],
           [(0, 0), (w / T, 0), (w / T, length), (0, length)], (0, -1, 0))
    for side in (-1, 1):
        zs = z + side * h
        b.quad(S.DARK, [(xa, ya - d, zs), (xa, ya, zs), (0, yb, zs), (0, yb - d, zs)],
               [(0, 0), (d / T, 0), (d / T, length), (0, length)], (0, 0, side))
    b.quad(S.DARK, [(xa, ya - d, z - h), (xa, ya - d, z + h), (xa, ya, z + h), (xa, ya, z - h)],
           [(0, 0), (w / T, 0), (w / T, d / T), (0, d / T)], (sign, 0, 0))


def rock(b, rng, x, z, roof_y):
    """Pedra sobre o telhado: tronco de pirâmide torto, com a base acompanhando a água."""
    rx, rz, h = rng.uniform(0.13, 0.19), rng.uniform(0.17, 0.25), rng.uniform(0.11, 0.16)
    yaw = rng.uniform(-0.5, 0.5)
    c, s = math.cos(yaw), math.sin(yaw)

    def corner(sx, sz, k):
        px, pz = sx * rx * k, sz * rz * k
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, roof_y(px) - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    top = [(px, roof_y(x) + h * rng.uniform(0.8, 1.0), pz)
           for px, pz in (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(S.STONE, [base[i], base[j], top[j], top[i]], out=mid)
    b.quad(S.STONE, top, [(p[0] / T, p[2] / T) for p in top], (0, 1, 0))


def lance(b, rng, rect, plate, lip, rafters, rocks):
    """
    Um lance do telheiro: telhado de tábuas (cumeeira em z) com as ripas do kit 2, forro, empenas por
    dentro, caibros, cumeeira, ripas e pedras. Colisão oca: uma laje por água e, se `lip`, a aba
    plana nos beirais.
    """
    x0, z0, x1, z1 = rect
    roof = b.roof(rect, plate, ROOF, axis='z', gable_mat=S.WOOD, col=False, detail=True, rafters=False)
    ex = roof['half'][0]                    # borda do beiral em x
    th, tan = ROOF['thickness'], math.tan(ROOF['pitch'])
    crest = roof['eave_y'] + tan * ex       # topo das tábuas na cumeeira
    peak = crest - th
    za, zb = z0 - ROOF['verge'], z1 + ROOF['verge']

    def roof_y(x):
        return roof['eave_y'] + tan * (ex - abs(x))

    for sign in (-1, 1):
        if lip:
            xa, xb = sorted((sign * (ex - LIP), sign * ex))
            b.col_box((xa, roof['lip_y'] - FASCIA, za), (xb, roof['lip_y'], zb))
            col_slab(b, (sign * (ex - LIP), roof['lip_y'], (za + zb) / 2), (0, crest, (za + zb) / 2), zb - za)
        else:
            col_slab(b, (sign * ex, roof['eave_y'], (za + zb) / 2), (0, crest, (za + zb) / 2), zb - za)
        # Forro (o kit só fecha os beirais)
        b.quad(S.WOOD, [(sign * XP, plate, z0), (sign * XP, plate, z1), (0, peak, z1), (0, peak, z0)], out=(0, -1, 0))
        with b.details():
            for z in rafters:
                rafter(b, z, sign, (ex - 0.05, roof['eave_y'] - th), peak)
        # Ripas ao comprido e pedras segurando as tábuas (enfeite, sem colisão)
        for k, x in enumerate((1.75,)):
            y = roof_y(x) + 0.035
            b.beam(S.DARK, (sign * x, y, za + 0.1), (sign * x, y, zb - 0.1), 0.1, 0.07, bottom=False)
            n = rocks[k]
            for i in range(n):
                z = za + 0.5 + (zb - za - 1.0) * (i + 0.5) / n + rng.uniform(-0.3, 0.3)
                rock(b, rng, sign * x + rng.uniform(-0.03, 0.03), z, roof_y)
    # Empenas vistas por dentro (o kit só desenha por fora)
    for z, out in ((z0 + 0.02, 1), (z1 - 0.02, -1)):
        b.quad(S.WOOD, [(-XP, plate, z), (XP, plate, z), (0, peak, z)], out=(0, 0, out))
    b.box(S.DARK, (-0.08, peak - 0.24, za + 0.1), (0.08, peak - 0.07, zb - 0.1), along='z', faces='xXyzZ')
    # Tábuas de empena com a ponta recortada na cumeeira (gegyo simples de tábua)
    with b.details():
        for z, out in ((za - 0.03, -1), (zb + 0.03, 1)):
            yc = crest + 0.02
            prof = [(-0.16, -0.05), (0.16, -0.05), (0.13, 0.12), (0.0, 0.2), (-0.13, 0.12)]
            AD.extrude(b, S.DARK, prof, (0, yc, z), (1, 0, 0), (0, 1, 0), 0.05)
    return roof, crest


def structure(b):
    """Seis pilares roliços sobre pedras, vigas do topo, travessas das empenas e mãos-francesas."""
    s = POST / 2
    for sign in (-1, 1):
        x = sign * XP
        for z, plate in ((Z_FRONT, PLATE_F), (Z_MID, PLATE_B), (Z_BACK, PLATE_B)):
            b.post(x, z, 0, plate, size=POST_R * 2 / 1.08, col=False, shape='round')
            with b.details():
                AD.stone_base(b, x, z, 0.0, 0.16, 0.2, 0.15, n=8, mat=S.STONE)
                AD.lathe(b, S.BRONZE, x, z, [(POST_R + 0.012, 0.16), (POST_R + 0.012, 0.22)], n=10, caps='Y')
        b.box(S.DARK, (x - 0.08, PLATE_F - 0.2, Z_MID + s), (x + 0.08, PLATE_F, Z_FRONT + 0.3), along='z', faces='xXyZ')
        b.box(S.DARK, (x - 0.08, PLATE_B - 0.2, Z_BACK - 0.3), (x + 0.08, PLATE_B, Z_MID + 0.3), along='z', faces='xXyzZ')
        for z, dz, plate in ((Z_FRONT, -1, PLATE_F), (Z_MID, 1, PLATE_F), (Z_MID, -1, PLATE_B), (Z_BACK, 1, PLATE_B)):
            AD.chamfer_beam(b, S.DARK, (x, plate - 0.8, z + dz * POST_R), (x, plate - 0.2, z + dz * 0.65), 0.09, 0.09)
        # Pontas das vigas do topo com capa de bronze
        with b.details():
            for z0, z1, plate in ((Z_FRONT + 0.22, Z_FRONT + 0.31, PLATE_F), (Z_BACK - 0.31, Z_BACK - 0.22, PLATE_B)):
                b.box(S.BRONZE, (x - 0.09, plate - 0.21, z0), (x + 0.09, plate + 0.005, z1), faces='xXyYzZ')
    # Travessas sob as empenas da frente e do fundo (no meio não há: ela passa em pé por cima das câmaras)
    b.box(S.DARK, (-XP + s, PLATE_F - 0.2, Z_FRONT - 0.07), (XP - s, PLATE_F, Z_FRONT + 0.07), along='x', faces='yzZ')
    b.box(S.DARK, (-XP + s, PLATE_B - 0.2, Z_BACK - 0.07), (XP - s, PLATE_B, Z_BACK + 0.07), along='x', faces='yzZ')
    # Lanterna de papel pendurada na viga da direita, sobre o chão livre (acima de 2,5 m)
    with b.details():
        AD.paper_lantern(b, XP, PLATE_B - 0.2, -1.15, r=0.15, h=0.36, cord=0.12, n=8)


# =================== forno ===================
def vault_xy(t, sx=1.0, sy=1.0):
    """Ponto da seção da abóbada (superelipse) no ângulo t (0 = pé da direita, pi = pé da esquerda)."""
    c, s = math.cos(t), math.sin(t)
    return KX * sx * math.copysign(abs(c) ** (2 / VAULT_P), c), VAULT_TOP * sy * abs(s) ** (2 / VAULT_P)


def vault_normal(t):
    """Normal (x, y) da seção da abóbada no ângulo t."""
    x, y = vault_xy(t)
    nx = math.copysign(abs(x / KX) ** (VAULT_P - 1) / KX, x)
    ny = (y / VAULT_TOP) ** (VAULT_P - 1) / VAULT_TOP
    n = math.hypot(nx, ny)
    return nx / n, ny / n


def vault(b, zf, zb, base):
    """
    Câmara abobadada lisa: meio barril de superelipse, com as pontas caindo em curva (cada câmara
    lê como um gomo) e as duas pontas fechadas por cúpulas rasas.
    """
    L = zf - zb
    ds = [0.0, 0.05, 0.14, 0.28, 0.45, L / 2, L - 0.45, L - 0.28, L - 0.14, L - 0.05, L]
    rr = 0.45

    def scale(d):
        e = min(d, L - d, rr) / rr
        k = math.sqrt(max(0.0, 1 - (1 - e) ** 2))
        return 0.93 + 0.07 * k, 0.8 + 0.2 * k

    ts = [math.pi * j / VAULT_SEG for j in range(VAULT_SEG + 1)]
    arc = [0.0]
    for ta, tb in zip(ts, ts[1:]):
        (xa, ya), (xb, yb) = vault_xy(ta), vault_xy(tb)
        arc.append(arc[-1] + math.hypot(xb - xa, yb - ya))
    P, UV = [], []
    for d in ds:
        sx, sy = scale(d)
        z = zf - d
        P.append([(vault_xy(t, sx, sy)[0], base + vault_xy(t, sx, sy)[1], z) for t in ts])
        UV.append([(a / T, z / T) for a in arc])
    AD.grid(b, S.EARTH, P, UV, smooth=True, inside=(0, base + 0.2, (zf + zb) / 2))
    for row, z, sgn in ((P[0], zf, 1), (P[-1], zb, -1)):   # cúpulas rasas nas pontas
        c = Vector((0, base + 0.3, z))
        rings = [[Vector(p) for p in row]]
        for k, push in ((0.62, 0.075), (0.22, 0.11)):
            rings.append([c + (Vector(p) - c) * k + Vector((0, 0, sgn * push)) for p in row])
        AD.grid(b, S.EARTH, rings, [[(p.x / T, p.y / T) for p in r_] for r_ in rings], smooth=True,
                inside=(0, base + 0.3, z - sgn * 0.5))
        tip = c + Vector((0, 0, sgn * 0.12))
        for p, q in zip(rings[-1], rings[-1][1:]):
            b.quad(S.EARTH, [p, q, tip], out=(0, 0.2, sgn))


def side_ports(b, zc, base, i):
    """
    Portinhola em arco na lateral direita, fechada com tijolos (aduelas de pedra em volta), e bocas
    de alimentação redondas com moldura de pedra e tampa de barro: uma à direita, duas à esquerda.
    Tudo encostado na abóbada, por dentro da largura da rampa de pedra.
    """
    w, h, ring = 0.27, 0.3, 0.09
    # Massa de barro que leva a portinhola até o prumo da rampa
    AD.extrude(b, S.EARTH, arch_pts(w + ring + 0.03, h), (1.05, base, zc), (0, 0, -1), (0, 1, 0), 0.3)
    with b.details():
        arch_ring(b, S.GRANITE, (1.215, base, zc), (0, 0, -1), w, h, ring, 0.08)
        AD.extrude(b, S.STONE, arch_pts(w, h), (1.2, base, zc), (0, 0, -1), (0, 1, 0), 0.02)
        # Bocas de alimentação no ombro da abóbada
        t = 0.34
        for sgn, dz in ((1, 0.68), (-1, 0.55), (-1, -0.55)):
            x, y = vault_xy(t)
            nx, ny = vault_normal(t)
            c = Vector((sgn * x, base + y, zc + dz))
            nrm = Vector((sgn * nx, ny, 0))
            disc(b, S.GRANITE, c + nrm * 0.02, nrm, 0.15, 0.1, n=8)
            disc(b, S.EARTH, c + nrm * 0.06, nrm, 0.095, 0.1, n=8)
            # alça da tampa: um toquinho de barro
            disc(b, S.EARTH, c + nrm * 0.12, nrm, 0.03, 0.04, n=4)


def firebox(b):
    """Fornalha: bloco de pedra com a boca em arco, brasas, capa de pedra, tampa e a corda sagrada."""
    x0, z0, x1, z1 = FIRE
    b.box(S.STONE, (x0, 0, z0), (x1, FIRE_H, z1), faces='xXZY', col=True)
    # Capa de pedra lavrada (1 cm acima do topo da colisão)
    b.box(S.GRANITE, (x0 - 0.03, FIRE_H - 0.06, z0), (x1 + 0.03, FIRE_H + 0.01, z1 + 0.03), faces='xXZY')
    w, h = 0.25, 0.2
    poly(b, S.DARK, [(u, v, z1 + 0.005) for u, v in arch_pts(w, h)], (0, 0, 1))
    b.quad(S.LACQUER, [(-0.19, 0.02, z1 + 0.012), (0.19, 0.02, z1 + 0.012), (0.12, 0.16, z1 + 0.012), (-0.1, 0.13, z1 + 0.012)],
           out=(0, 0, 1))
    with b.details():
        arch_ring(b, S.GRANITE, (0, 0, z1 + 0.045), (1, 0, 0), w, h, 0.11, 0.09)
        # Brasas e lenha queimando na boca
        for k, (x, tilt) in enumerate(((-0.1, 0.03), (0.06, -0.02), (0.0, 0.05))):
            AD.chamfer_beam(b, S.DARK, (x - 0.12, 0.05 + 0.05 * k, z1 + 0.02), (x + 0.12, 0.05 + 0.05 * k + tilt, z1 - 0.15),
                            0.07, 0.07)
        # Tampa de ferro da boca, encostada na parede à direita
        up = Vector((0, 0.97, -0.13)).normalized()
        foot = Vector((0.55, 0.0, z1 + 0.075))
        AD.extrude(b, S.BRONZE, [(-0.2, 0), (0.2, 0), (0.2, 0.36), (0, 0.46), (-0.2, 0.36)], foot, (1, 0, 0), up, 0.03)
        out = Vector((1, 0, 0)).cross(up)
        disc(b, S.BRONZE, foot + up * 0.3 + out * 0.03, out, 0.035, 0.03)   # puxador
        # Corda sagrada (shimenawa) sobre a boca, encostada na pedra, com tiras de papel
        z = z1 + 0.05
        pts = [Vector((-0.62 + 1.24 * k / 12, 0.7 - 0.05 * (1 - ((k - 6) / 6) ** 2), z)) for k in range(13)]
        for ph in (0.0, math.pi):
            twist = [p + Vector((0, math.cos(ph + k * 1.6), math.sin(ph + k * 1.6) * 0.5)) * 0.018 for k, p in enumerate(pts)]
            AD.rope(b, S.THATCH, twist, 0.022, n=5, twist=1.5)
        for k in (3, 9):
            AD.shide(b, pts[k].x - 0.03, pts[k].y - 0.02, z + 0.02, length=0.26, width=0.06)
    # Soleira de cinzas na frente da boca
    b.box(S.EARTH, (-0.5, 0, z1 + 0.13), (0.5, 0.04, z1 + 0.6), faces='xXZY')


def flue(b, zc, za, base_h):
    """Coletor de fumaça: massa de barro arredondada (superelipse em planta), afinando para o alto."""
    rows = [(0.0, 0.5, za), (1.6, 0.48, za * 0.97), (2.6, 0.45, za * 0.92), (3.0, 0.4, za * 0.84),
            (FLUE_H, 0.3, za * 0.7), (FLUE_H + 0.1, 0.0, 0.0)]
    n = 14
    P, UV = [], []
    for y, ax, az in rows:
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            c, s = math.cos(a), math.sin(a)
            ring.append((ax * math.copysign(abs(c) ** 0.5, c), y, zc + az * math.copysign(abs(s) ** 0.5, s)))
        P.append(ring)
        UV.append([(1.2 * j / n * 2 / T, y / T) for j in range(n + 1)])
    AD.grid(b, S.EARTH, P, UV, smooth=True, closed=True, inside=(0, base_h, zc))


def kiln(b):
    """Rampa de pedra em degraus, fornalha, três câmaras com portinholas e bocas, coletor e chaminé."""
    firebox(b)
    for i, (zf, zb, base) in enumerate(CHAMBERS):
        zc = (zf + zb) / 2
        # Degrau da rampa de pedra
        b.box(S.STONE, (-PLINTH_X, 0, zb), (PLINTH_X, base, zf), faces='xXYZ' + ('z' if i == 2 else ''))
        vault(b, zf, zb, base)
        side_ports(b, zc, base, i)
        # Colisão: uma caixa baixa por câmara, com o topo na altura do topo plano da antiga abóbada
        b.col_box((-0.95, 0, zb), (0.95, base + TOP_H, zf))

    # Coletor de barro e chaminé de pedra com anéis, colarinho e boca escura (uma caixa de colisão para os dois)
    zb = CHAMBERS[-1][1]
    cx0, cz0, cx1, cz1 = CHIMNEY
    flue(b, (cz1 + zb) / 2, (zb - cz1) / 2 + 0.03, 1.0)
    b.box(S.STONE, (cx0, 0, cz0), (cx1, CHIMNEY_H, cz1), faces='xXzZ')
    b.col_box((-0.5, 0, cz0), (0.5, CHIMNEY_H, zb))
    b.box(S.DARK, (cx0, CHIMNEY_H - 0.02, cz0), (cx1, CHIMNEY_H, cz1), faces='Y')
    b.box(S.GRANITE, (cx0 - 0.07, CHIMNEY_H - 0.24, cz0 - 0.07), (cx1 + 0.07, CHIMNEY_H - 0.1, cz1 + 0.07))
    b.box(S.STONE, (cx0 - 0.12, 0, cz0 - 0.12), (cx1 + 0.12, 0.5, cz1 + 0.12), faces='xXzZY')
    for y in (1.45, 2.75, 3.85):   # anéis de pedra lavrada
        b.box(S.GRANITE, (cx0 - 0.04, y, cz0 - 0.04), (cx1 + 0.04, y + 0.12, cz1 + 0.04), faces='xXzZyY')


# =================== lenha, oficina e cacos ===================
def split_log(b, rng, mat, x0, x1, y, z, r, kind=None):
    """
    Acha de lenha deitada ao longo de x, de x0 a x1, com o meio da ponta em (y, z): tora inteira
    (seis lados), meia tora ou um quarto de tora, girada ao acaso.
    """
    kind = kind or rng.choice(('round', 'round', 'half', 'quarter'))
    a0 = rng.choice((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5)) * math.pi / 2 + rng.uniform(-0.25, 0.25)
    if kind == 'round':
        pts = [(r * math.cos(a0 + math.pi * k / 3), r * math.sin(a0 + math.pi * k / 3)) for k in range(6)]
    elif kind == 'half':
        pts = [(r * math.cos(a0 + math.pi * k / 3), r * math.sin(a0 + math.pi * k / 3)) for k in range(4)]
    else:
        pts = [(0.0, 0.0)] + [(r * 1.3 * math.cos(a0 + math.pi / 4 * k), r * 1.3 * math.sin(a0 + math.pi / 4 * k))
                              for k in range(3)]
    cu = sum(p[0] for p in pts) / len(pts)
    cv = sum(p[1] for p in pts) / len(pts)
    prof = [(u - cu, v - cv) for u, v in pts]
    y = max(y, 0.005 - min(v for _, v in prof))   # a fiada de baixo assenta no chão
    AD.extrude(b, mat, prof, ((x0 + x1) / 2, y, z), (0, 0, 1), (0, 1, 0), x1 - x0, grain='v')


def firewood(b):
    """Lenha em fiadas desencontradas de achas entre duas estacas, com umas achas soltas por cima."""
    rng = random.Random(4)
    z0, z1 = WOOD_Z[0], WOOD_Z[1] - 0.22
    # Miolo da pilha (de longe ela continua lá; de perto fica atrás das pontas das achas)
    b.box(S.DARK, (SIDE_X0 + 0.07, 0, z0 + 0.08), (SIDE_X1 - 0.07, WOOD_H - 0.05, z1 - 0.06), along='x', faces='xXzZY')
    with b.details():
        rows, dz = 6, 0.2
        hy = WOOD_H / rows
        for i in range(rows):
            off = 0.1 if i % 2 else 0.0
            n = int((z1 - z0 - 0.1 - off) / dz)
            for j in range(n):
                y = hy * (i + 0.5)
                z = z0 + 0.1 + off + dz * (j + 0.5) + rng.uniform(-0.015, 0.015)
                ja, jb = rng.uniform(-0.01, 0.04), rng.uniform(-0.04, 0.01)
                split_log(b, rng, S.WOOD, SIDE_X0 + 0.01 + ja, SIDE_X1 - 0.01 + jb, y, z, rng.uniform(0.095, 0.11))
        for z, tilt in ((z0 + 0.5, 0.05), (z0 + 0.95, -0.04), (z0 + 1.3, 0.02)):
            split_log(b, rng, S.WOOD, SIDE_X0 + 0.02, SIDE_X1 + 0.03, WOOD_H + 0.03 + tilt, z, 0.1, kind='half')
    AD.column(b, S.DARK, SIDE_X1 - 0.12, z0, 0, WOOD_H + 0.25, 0.04, n=6)
    AD.column(b, S.DARK, SIDE_X0 + 0.12, z0, 0, WOOD_H + 0.25, 0.04, n=6)
    # Toco de rachar lenha, com o machado cravado
    tx, tz = SIDE_X1 - 0.25, z0 - 0.42
    AD.lathe(b, S.WOOD, tx, tz, [(0.21, 0.0), (0.2, 0.33), (0.19, 0.36)], n=9, caps='Y', sharp=(1,))
    with b.details():
        AD.chamfer_beam(b, S.WOOD, (tx + 0.02, 0.37, tz), (tx + 0.3, 0.72, tz + 0.1), 0.035, 0.035)
        AD.extrude(b, S.BRONZE, [(-0.06, -0.05), (0.07, -0.08), (0.07, 0.08), (-0.06, 0.05)], (tx + 0.02, 0.4, tz),
                   (0.25, -0.97, 0.0), (0, 0, 1), 0.025)
    b.col_box((SIDE_X0, 0, WOOD_Z[0]), (SIDE_X1, WOOD_H, WOOD_Z[1]))


# Perfis de peças torneadas: [(raio, altura)] de baixo para cima; terminam entrando na boca
JAR = [(0.08, 0), (0.14, 0.09), (0.13, 0.21), (0.07, 0.28), (0.075, 0.31), (0.0, 0.29)]
TALL = [(0.06, 0), (0.11, 0.16), (0.07, 0.29), (0.06, 0.34), (0.0, 0.32)]
BOTTLE = [(0.06, 0), (0.075, 0.11), (0.03, 0.2), (0.025, 0.28), (0.0, 0.27)]
BOWL = [(0.045, 0), (0.11, 0.05), (0.135, 0.09), (0.0, 0.05)]
BOWLS3 = [(0.045, 0), (0.11, 0.05), (0.135, 0.09), (0.11, 0.1), (0.135, 0.135), (0.11, 0.145), (0.135, 0.18), (0.0, 0.14)]
PLATES = [(0.08, 0), (0.15, 0.025), (0.13, 0.03), (0.15, 0.055), (0.13, 0.06), (0.15, 0.085), (0.0, 0.07)]


def turned(b, mat, x, z, prof, y=0.0, n=7):
    """Peça torneada (pote, garrafa, tigela) com o pé em `y`."""
    AD.lathe(b, mat, x, z, [(r, y + h) for r, h in prof], n=n, caps='y', turn=(x * 7 + z * 3) % 1)


def workplace(b):
    """Prateleira de duas tábuas com potes, tigelas e garrafas, tina de barro molhado e torno (uma caixa de colisão)."""
    z0, z1 = RACK_Z
    lo_y, hi_y = 0.14, 0.5
    xa, xb = SIDE_X0 + 0.04, SIDE_X1 - 0.04
    for y in (lo_y, hi_y):
        b.box(S.WOOD, (xa, y - 0.04, z0), (xb, y, z1), along='z')
    for z in (z0 + 0.06, z1 - 0.06):
        for x in (xa + 0.04, xb - 0.04):
            AD.column(b, S.DARK, x, z, 0, hi_y + 0.04, 0.03, shape='chamfer')
    with b.details():
        cx = (SIDE_X0 + SIDE_X1) / 2
        x1, x2 = cx - 0.13, cx + 0.13
        # Tábua de cima: potes crus e esmaltados, garrafas
        turned(b, S.EARTH, x1, z1 - 0.2, JAR, hi_y)
        turned(b, S.BRONZE, x2, z1 - 0.24, TALL, hi_y)
        turned(b, S.GRANITE, x1 + 0.03, z1 - 0.55, BOTTLE, hi_y, n=6)
        turned(b, S.EARTH, x2, z1 - 0.62, BOTTLE, hi_y, n=6)
        turned(b, S.LACQUER, x1, z1 - 0.95, JAR, hi_y)
        turned(b, S.EARTH, x2 - 0.02, z1 - 1.05, TALL, hi_y)
        turned(b, S.EARTH, x1 + 0.02, z1 - 1.38, BOWLS3, hi_y)   # pilha de tigelas
        # Tábua de baixo: tigelas emborcadas, pilha de pratos e um pote deitado
        turned(b, S.GRANITE, cx, z1 - 0.25, PLATES, lo_y)
        for k, z in enumerate((z1 - 0.62, z1 - 0.95)):
            turned(b, (S.BRONZE, S.EARTH)[k], cx, z, BOWL, lo_y)
        turned(b, S.EARTH, cx - 0.05, z1 - 1.35, JAR, lo_y)
    # Tina de barro molhado (aduelas com aros de bambu) e torno (disco sobre o eixo) com um pote começado
    tz = z1 + 0.5
    tx = (SIDE_X0 + SIDE_X1) / 2
    AD.lathe(b, S.WOOD, tx, tz, [(0.26, 0), (0.3, 0.6)], n=10, caps='y')
    AD.lathe(b, S.EARTH, tx, tz, [(0.285, 0.53), (0.12, 0.56), (0.0, 0.55)], n=10)
    AD.lathe(b, S.WOOD, tx, tz, [(0.3, 0.6), (0.275, 0.6), (0.275, 0.53)], n=10, sharp=(1,))
    with b.details():
        for y in (0.1, 0.42):
            r0 = 0.26 + 0.04 * y / 0.6
            AD.lathe(b, S.BAMBOO, tx, tz, [(r0 + 0.012, y), (r0 + 0.017, y + 0.05)], n=10)
        # Espátula de bambu e um bolo de barro na borda
        AD.chamfer_beam(b, S.BAMBOO, (tx - 0.2, 0.62, tz - 0.05), (tx + 0.18, 0.6, tz + 0.12), 0.04, 0.015)
    wz = z1 + 1.2
    wx = SIDE_X1 - 0.3
    AD.lathe(b, S.DARK, wx, wz, [(0.24, 0.0), (0.22, 0.08), (0.06, 0.1), (0.05, 0.46)], n=10, caps='y', sharp=(1, 2))
    AD.lathe(b, S.WOOD, wx, wz, [(0.28, 0.46), (0.3, 0.49), (0.3, 0.52)], n=12, caps='Y', sharp=(1,))
    with b.details():
        AD.lathe(b, S.EARTH, wx, wz, [(0.07, 0.52), (0.11, 0.58), (0.12, 0.65), (0.08, 0.72), (0.085, 0.75), (0.07, 0.75),
                                      (0.0, 0.7)], n=10)
    b.col_box((SIDE_X0, 0, WORK_Z[0]), (SIDE_X1 + 0.03, WORK_H, WORK_Z[1]))


def shards(b):
    """Monte de cacos na frente, à direita: um monte baixo, cacos soltos e um pote rachado."""
    cx, cz = 1.75, 4.25
    ring = [(cx + 0.62 * math.cos(a), 0.0, cz + 0.5 * math.sin(a)) for a in (0.3, 1.5, 2.7, 3.9, 5.2)]
    apex = (cx + 0.05, 0.34, cz - 0.03)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        b.quad(S.EARTH, [p, q, apex], out=((p[0] + q[0]) / 2 - cx, 0.6, (p[2] + q[2]) / 2 - cz))
    rng = random.Random(9)
    with b.details():
        for k in range(9):
            a, r = rng.uniform(0, 6.28), rng.uniform(0.15, 0.6)
            x, z = cx + r * math.cos(a), cz + r * 0.8 * math.sin(a)
            y = 0.34 * max(0.0, 1 - r / 0.62) + 0.035
            s = rng.uniform(0.09, 0.15)
            pts = [(x - s, y, z - s * 0.6), (x + s, y + rng.uniform(0, 0.07), z - s * 0.2), (x + s * 0.2, y + rng.uniform(0.02, 0.1), z + s)]
            b.quad((S.GRANITE, S.EARTH, S.BRONZE, S.EARTH)[k % 4], pts, out=(0, 1, 0))
        # Pote rachado ao pé do monte e uma tigela quebrada
        AD.lathe(b, S.EARTH, cx - 0.72, cz + 0.2, [(0.09, 0), (0.15, 0.07), (0.17, 0.16), (0.12, 0.25), (0.11, 0.25),
                                                   (0.0, 0.2)], n=9, caps='y')
        AD.lathe(b, S.BRONZE, cx + 0.5, cz + 0.45, [(0.04, 0), (0.1, 0.04), (0.12, 0.07), (0.1, 0.07), (0.0, 0.03)], n=7)


def build():
    b = Building('kiln')
    rng = random.Random(31)
    # Chão de terra batida sob o telheiro (3 cm: sem colisão)
    b.box(S.EARTH, (-XP - 0.45, 0, Z_BACK - 0.3), (XP + 0.3, 0.03, Z_FRONT + 0.3), faces='xXzZY')
    structure(b)
    front, crest_f = lance(b, rng, (-XP, Z_MID + ROOF['verge'] + 0.05, XP, Z_FRONT), PLATE_F, True, (2.1, 3.3), (2,))
    back, crest_b = lance(b, rng, (-XP, Z_BACK, XP, Z_MID), PLATE_B, False, (-2.4, -1.2, 0.1), (3,))
    kiln(b)
    firewood(b)
    workplace(b)
    shards(b)

    # Conferência das medidas de jogo
    cos = math.cos(ROOF['pitch'])
    under_f, under_b = crest_f - SLAB / cos, crest_b - SLAB / cos
    tops = [base + TOP_H for _, _, base in CHAMBERS]
    assert S.EAVE_GRAB[0] <= front['lip_y'] <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {front["lip_y"]:.2f}'
    assert front['lip_y'] - FASCIA >= S.OPENING_MIN[1], 'beiral baixo demais para passar por baixo'
    assert under_f - tops[1] >= 1.9 and under_b - tops[2] >= 1.9, 'falta altura livre sobre as câmaras'
    corridor = -PLINTH_X - SIDE_X1
    assert corridor >= S.OPENING_MIN[0]
    print(f'KILN passagem: corredor_esquerdo={corridor:.2f} sob_aba={front["lip_y"] - FASCIA:.2f} '
          f'topos_das_camaras={tops[0]:.2f}/{tops[1]:.2f}/{tops[2]:.2f} laje_na_cumeeira={under_f:.2f}/{under_b:.2f} '
          f'cumeeiras={crest_f:.2f}/{crest_b:.2f} m')
    return b


CLOSE = [
    ('front', dict(az=20, el=10, center=(0.0, 0.8, 3.6), size=2.6)),
    ('side', dict(az=80, el=12, center=(1.3, 1.2, -0.2), size=4.6)),
    ('workshop', dict(az=-70, el=15, center=(-2.6, 0.6, 0.3), size=4.6)),
    ('woodpile', dict(az=-60, el=10, center=(-2.7, 0.7, 2.6), size=2.2)),
]
finish(build(), budget=8000, closeups=CLOSE)
