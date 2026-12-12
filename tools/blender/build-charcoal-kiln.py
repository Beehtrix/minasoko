"""
Forno de carvão de terra (sumigama) da Carvoaria, um lugarejo na mata, com a pilha de lenha e os
fardos de carvão que ficam ao lado. Um .glb com três peças, cada uma com a sua origem:

  charcoal-kiln   um monte só, baixo e alongado, de barro batido (5 m de comprimento em z, 3,6 m de
                  largura, 1,9 m de altura), arredondado como um casco de tartaruga, sobre uma fiada
                  de pedras. Na frente (+z) a boca: um alpendre de barro em abóbada com o arco de
                  aduelas de pedra, fechado com pedras e barro (só um furo de tiragem embaixo). No
                  fundo (-z) o respiro: uma chaminé baixa de pedra, preta de fuligem. Por cima, um
                  telheiro aberto de casca de cedro presa com varas e pedras, de empenas abertas,
                  sobre seis pilares roliços (beiral a ~2,8 m), para a chuva não desmanchar o barro.
  woodpile        pilha de lenha rachada entre dois pares de estacas, coberta com tiras de casca.
  charcoal-bales  quatro fardos de carvão em esteira de palha (sumidawara), amarrados com corda.

Kit 2 (detalhado): aduelas da boca, pedras do fechamento, furos de tiragem com moldura de pedra nos
flancos, manchas de fuligem (boca, chaminé e o barro em volta dela), rodo e pá encostados, cestos de
carvão, mãos-francesas, caibros, varas e pedras do telhado.

Jogo: é um telheiro aberto, a Nagi ANDA em volta do monte por baixo dele (corredor de ~1,2 m entre o
monte e os pilares; os pilares seguram). A colisão do telhado é oca (uma laje por água e uma aba
plana em cada beiral). O monte são três degraus de colisão (0,70 / 1,30 / 1,78 m): ela sobe pulando
de um para o outro, pelos lados ou pelas pontas, e fica em pé no alto sem bater a cabeça. A boca é
sólida. De fora, ela se pendura no beiral (aba a ~2,8 m), sobe e anda pelas águas até a cumeeira.
A pilha de lenha e os fardos são sólidos; ela sobe neles pulando.

Rodar:  blender -b -P tools/blender/build-charcoal-kiln.py   (ou: npm run assets:build -- charcoal-kiln)
Gera:   assets-src/charcoal-kiln.blend, frontend/public/assets/models/charcoal-kiln.glb,
        docs/previews/charcoal-kiln.png
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, _bounds, finish  # noqa: E402

T = S.TILE_M
BUDGET = {'charcoal-kiln': 8000, 'woodpile': 3000, 'charcoal-bales': 3000}

# ---------- telheiro ----------
XP, ZP = 3.0, 3.3                   # eixo dos pilares (meia largura e meio comprimento)
Z_POSTS = (-ZP, 0.0, ZP)
POST_R = 0.11                       # raio do pilar roliço
POST_COL = 0.2                      # raio do triângulo de colisão do pilar (cada pilar: um prisma de 3 lados)
PLATE = 2.8                         # topo das vigas
ROOF = dict(S.ROOF_SHINGLE, pitch=math.radians(25), sag=0.0, lift=0.0, overhang=0.7, verge=0.4, thickness=0.1,
            ridge=(0.24, 0.1))
LIP = 0.9                           # largura da aba plana de colisão no beiral
SLAB = 0.16                         # espessura das lajes inclinadas de colisão
RAFTER = 0.09

# ---------- monte ----------
MX, MZ, MH = 1.8, 2.4, 1.9          # meia largura, meio comprimento e altura do monte
PP, PV = 3.2, 2.3                   # expoentes da superelipse: planta (oval cheia) e seção (monte, não abóbada)
SEG = 20                            # faces em volta
# Colisão em três degraus: (meia largura, z de trás, z da frente, topo). Ao comprido (z) os de cima vão
# o mais longe que dá sem os cantos saírem do barro (ver a conferência em build_kiln), deixando pisos de
# ~0,5 m para ela pousar. Na largura e na altura ficam onde estão, mesmo com o barro sobrando entre eles:
# o segundo acima de 1,30 m faz o pulo cheio do chão parar na quina dele, e degraus mais largos fazem
# ela, descendo do monte correndo, passar por cima do primeiro e agarrar a aba do beiral por dentro.
STEPS = [(1.6, -2.25, 2.65, 0.7), (1.05, -1.7, 1.7, 1.3), (0.6, -1.2, 1.2, 1.78)]
PORCH_W, PORCH_H = 0.75, 0.6        # alpendre da boca: meia largura e altura das ombreiras (abóbada por cima)
PORCH_Z = (1.75, 2.6)
MOUTH_W, MOUTH_H, RING = 0.38, 0.42, 0.15
CHIMNEY = (-0.36, -3.0, 0.36, -2.3)
CHIMNEY_H = 2.3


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


def soot(b, pts, out):
    """Mancha de fuligem: face de madeira escura com a textura encolhida num ponto (fica um preto chapado)."""
    pts = [Vector(p) for p in pts]
    AD._emit(b.mb(S.DARK), pts, [(0.31 + p.x * 0.004, 0.47 + p.z * 0.004) for p in pts], out)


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


def disc(b, mat, c, nrm, r, depth, n=6, turn=0.5):
    """Tampa/pedra redonda (polígono de `n` lados com espessura), de frente para `nrm`."""
    nrm = Vector(nrm).normalized()
    U = nrm.cross(Vector((0, 1, 0)))
    if U.length < 1e-4:
        U = Vector((1, 0, 0))
    U.normalize()
    V = nrm.cross(U)   # U x V = nrm
    prof = [(r * math.cos(2 * math.pi * (k + turn) / n), r * math.sin(2 * math.pi * (k + turn) / n)) for k in range(n)]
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
    """Caibro sob a casca, do beiral (x, y) à cumeeira (0, y): fundo, dois lados e o topo no beiral."""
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


def rock(b, rng, x, z, y_at, size=1.0, mat=S.STONE):
    """Pedra solta: tronco de pirâmide torto, com a base acompanhando a superfície `y_at(x)`."""
    rx, rz, h = (rng.uniform(0.13, 0.19) * size, rng.uniform(0.17, 0.25) * size, rng.uniform(0.11, 0.16) * size)
    yaw = rng.uniform(-0.5, 0.5)
    c, s = math.cos(yaw), math.sin(yaw)

    def corner(sx, sz, k):
        px, pz = sx * rx * k, sz * rz * k
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, y_at(px) - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    top = [(px, y_at(x) + h * rng.uniform(0.8, 1.0), pz)
           for px, pz in (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(mat, [base[i], base[j], top[j], top[i]], out=mid)
    b.quad(mat, top, [(p[0] / T, p[2] / T) for p in top], (0, 1, 0))


# =================== telheiro ===================
def structure(b):
    """Seis pilares roliços sobre pedras, vigas do topo, travessas das empenas e mãos-francesas."""
    for sign in (-1, 1):
        x = sign * XP
        for z in Z_POSTS:
            b.post(x, z, 0, PLATE, size=POST_R * 2 / 1.08, col=False, shape='round')
            # Colisão: prisma de três lados em volta do pilar (uma quina para dentro do telheiro)
            b.col_prism([(x - sign * POST_COL, z), (x + sign * POST_COL / 2, z - POST_COL * 0.87),
                         (x + sign * POST_COL / 2, z + POST_COL * 0.87)], 0, PLATE - 0.2)
            with b.details():
                AD.stone_base(b, x, z, 0.0, 0.16, 0.22, 0.16, n=8, mat=S.STONE)
                # Amarração de corda de palha no alto do pilar
                AD.lathe(b, S.THATCH, x, z, [(POST_R + 0.012, PLATE - 0.34), (POST_R + 0.02, PLATE - 0.3),
                                             (POST_R + 0.012, PLATE - 0.26)], n=8)
        b.box(S.DARK, (x - 0.08, PLATE - 0.2, -ZP - 0.3), (x + 0.08, PLATE, ZP + 0.3), along='z', faces='xXyzZ')
        for z in Z_POSTS:
            for dz in (-1, 1):
                if abs(z + dz * 0.65) > ZP:
                    continue
                AD.chamfer_beam(b, S.DARK, (x, PLATE - 0.8, z + dz * POST_R), (x, PLATE - 0.2, z + dz * 0.65), 0.09, 0.09)
    # Travessas roliças sob as empenas (no meio não há: ela fica em pé no alto do monte), com mãos-francesas
    for z in (-ZP, ZP):
        AD.rope(b, S.DARK, [(-XP - 0.25, PLATE - 0.1, z), (XP + 0.25, PLATE - 0.1, z)], 0.09, n=8, caps=True)
        for sign in (-1, 1):
            AD.chamfer_beam(b, S.DARK, (sign * (XP - POST_R), PLATE - 0.8, z), (sign * (XP - 0.65), PLATE - 0.18, z), 0.09, 0.09)


def shed_roof(b, rng):
    """
    Telhado de casca de cedro em duas águas (cumeeira em z), de empenas abertas: forro de tábuas,
    caibros, terça da cumeeira com pendural nas empenas, varas e pedras segurando a casca.
    Colisão oca: uma laje por água e a aba plana em cada beiral.
    """
    rect = (-XP, -ZP, XP, ZP)
    # A empena fechada do kit sai num material que a peça não usa e é jogada fora: o telheiro é aberto
    roof = b.roof(rect, PLATE, ROOF, axis='z', gable_mat=S.PLASTER, col=False, detail=True, rafters=False)
    b.parts.pop(S.PLASTER, None)
    ex = roof['half'][0]                    # borda do beiral em x
    th, tan = ROOF['thickness'], math.tan(ROOF['pitch'])
    crest = roof['eave_y'] + tan * ex       # topo da casca na cumeeira
    peak = crest - th
    za, zb = -ZP - ROOF['verge'], ZP + ROOF['verge']

    def roof_y(x):
        return roof['eave_y'] + tan * (ex - abs(x))

    for sign in (-1, 1):
        xa, xb = sorted((sign * (ex - LIP), sign * ex))
        b.col_box((xa, roof['lip_y'] - FASCIA, za), (xb, roof['lip_y'], zb))
        col_slab(b, (sign * (ex - LIP), roof['lip_y'], (za + zb) / 2), (0, crest, (za + zb) / 2), zb - za)
        # Forro de tábuas (o kit só fecha os beirais)
        b.quad(S.WOOD, [(sign * XP, PLATE, za + 0.02), (sign * XP, PLATE, zb - 0.02), (0, peak, zb - 0.02), (0, peak, za + 0.02)],
               out=(0, -1, 0))
        with b.details():
            for z in (-3.45, -2.3, -1.15, 0.0, 1.15, 2.3, 3.45):
                rafter(b, z, sign, (ex - 0.05, roof['eave_y'] - th), peak)
            # Vara ao comprido e pedras segurando a casca (enfeite, sem colisão)
            x = 1.9
            y = roof_y(x) + 0.04
            AD.rope(b, S.BAMBOO, [(sign * x, y, za + 0.05), (sign * x, y, zb - 0.05)], 0.04, n=6, caps=True)
            for i in range(4):
                z = za + 0.6 + (zb - za - 1.2) * (i + 0.5) / 4 + rng.uniform(-0.3, 0.3)
                rock(b, rng, sign * (x + 0.12) + rng.uniform(-0.03, 0.03), z, roof_y)
    # Terça da cumeeira e pendural nas duas empenas
    b.box(S.DARK, (-0.08, peak - 0.24, za + 0.1), (0.08, peak - 0.07, zb - 0.1), along='z', faces='xXyzZ')
    for z in (-ZP, ZP):
        b.box(S.DARK, (-0.07, PLATE - 0.02, z - 0.07), (0.07, peak - 0.24, z + 0.07), faces='xXzZ')
    return roof, crest


# =================== monte ===================
def mound_pt(u, a, k=1.0):
    """
    Ponto do monte: `u` de 0 (pé) a 1 (alto), `a` = ângulo em volta (pi/2 = frente). Superelipse na
    planta e na seção, com uma ondulação leve (barro batido à mão). `k` afasta da superfície (manchas).
    """
    e = u * math.pi / 2
    rho = math.cos(e) ** (2 / PV)
    h = MH * math.sin(e) ** (2 / PV)
    c, s = math.cos(a), math.sin(a)
    wob = 1 + 0.03 * math.sin(3 * a + 0.7) * (1 - u) + 0.018 * math.sin(5 * a + 2.1)
    x = MX * rho * math.copysign(abs(c) ** (2 / PP), c) * wob
    z = MZ * rho * math.copysign(abs(s) ** (2 / PP), s) * wob
    y = h * (1 + 0.035 * math.sin(2 * a + 1.3) * math.sin(2 * e))
    return Vector((x * k, y * k, z * k))


def mound_height(x, z):
    """Altura do monte liso (sem a ondulação) sobre o ponto (x, z); 0 fora dele."""
    r = (abs(x / MX) ** PP + abs(z / MZ) ** PP) ** (1 / PP)
    return MH * (1 - r ** PV) ** (1 / PV) if r < 1 else 0.0


def mound(b):
    """O monte de barro, a fiada de pedras do pé e os furos de tiragem dos flancos."""
    us = [0.0, 0.1, 0.22, 0.36, 0.5, 0.64, 0.78, 0.9, 1.0]
    angles = [2 * math.pi * j / SEG for j in range(SEG)]
    P, UV = [], []
    arc = 0.0
    for i, u in enumerate(us):
        row = [mound_pt(u, a) for a in angles]
        if i:
            arc += (row[0] - P[-1][0]).length
        P.append(row)
        UV.append([(0.66 * j / T, arc / T) for j in range(SEG + 1)])
    AD.grid(b, S.EARTH, P, UV, smooth=True, closed=True, inside=(0, 0.3, 0))
    # Fiada de pedras no pé (segura o barro)
    foot = [mound_pt(0.0, a) for a in angles]
    rows = [[(p.x * 1.07, 0.0, p.z * 1.07) for p in foot], [(p.x * 1.06, 0.24, p.z * 1.06) for p in foot],
            [(p.x * 0.97, 0.3, p.z * 0.97) for p in foot]]
    AD.grid(b, S.STONE, rows, [[(0.68 * j / T, v) for j in range(SEG + 1)] for v in (0.0, 0.12, 0.17)], smooth=False, closed=True,
            inside=(0, 0.1, 0))
    with b.details():
        # Furos de tiragem: moldura de pedra e o furo preto, dois de cada lado
        for sign in (-1, 1):
            for z in (-0.95, 0.85):
                x = sign * MX * (1 - abs(z / MZ) ** PP) ** (1 / PP) * 1.02
                disc(b, S.GRANITE, (x, 0.5, z), (sign, 0.12, 0), 0.15, 0.12, n=7)
                c = Vector((x + sign * 0.062, 0.507, z))
                soot(b, [c + Vector((0, 0.07 * math.sin(t), 0.07 * math.cos(t))) for t in (0.4, 1.7, 2.9, 4.1, 5.3)], (sign, 0.12, 0))


def soot_patch(b, a0, a1, lows, highs, rows=2):
    """
    Mancha de fuligem sobre o monte, entre os ângulos a0 e a1, em línguas: `lows` e `highs` dão a
    faixa de u na borda de cada coluna (as pontas desencontradas fazem o recorte da mancha).
    """
    mb = b.mb(S.DARK)
    cols = len(lows) - 1
    for i in range(cols):
        for j in range(rows):
            pts = []
            for k, g in ((i, j / rows), (i + 1, j / rows), (i + 1, (j + 1) / rows), (i, (j + 1) / rows)):
                u = lows[k] + (highs[k] - lows[k]) * g
                pts.append(mound_pt(u, a0 + (a1 - a0) * k / cols, 1.012))
            mid = sum(pts, Vector()) / 4
            AD._emit(mb, pts, [(0.31 + p.x * 0.004, 0.47 + p.z * 0.004) for p in pts], mid - Vector((0, 0.4, 0)), smooth=True)


def streaks(b, pt, out, tips, body):
    """
    Fuligem em pontas sobre uma face: `pt(f, d)` dá o ponto na fração `f` da linha de base, a `d`
    metros dela; uma faixa de `body` de altura e uma ponta de `tips[k]` em cada trecho.
    """
    n = len(tips)
    for k, tip in enumerate(tips):
        fa, fb = k / n, (k + 1) / n
        soot(b, [pt(fa, 0), pt(fb, 0), pt(fb, body), pt(fa, body)], out)
        soot(b, [pt(fa, body), pt(fb, body), pt((fa + fb) / 2 + 0.2 / n * math.sin(k * 2.1), body + tip)], out)


def mouth(b):
    """Boca: alpendre de barro em abóbada, face de pedra, arco de aduelas e o fechamento de pedras e barro."""
    z0, z1 = PORCH_Z
    out_pts = arch_pts(PORCH_W, PORCH_H, n=8)
    AD.extrude(b, S.EARTH, out_pts, (0, 0, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), z1 - z0, caps=False)
    poly(b, S.STONE, [(u, v, z1) for u, v in out_pts], (0, 0, 1))
    zf = z1 + 0.012
    poly(b, S.EARTH, [(u, v, zf) for u, v in arch_pts(MOUTH_W, MOUTH_H)], (0, 0, 1))   # barro do fechamento
    b.col_box((-PORCH_W, 0, z0), (PORCH_W, PORCH_H + PORCH_W - 0.05, z1 + 0.08))
    with b.details():
        arch_ring(b, S.GRANITE, (0, 0, z1 + 0.06), (1, 0, 0), MOUTH_W, MOUTH_H, RING, 0.12)
        # Pedras do fechamento, assentadas no barro
        stones = [(-0.2, 0.34, 0.13, 6), (0.13, 0.3, 0.15, 5), (-0.05, 0.6, 0.14, 6), (0.21, 0.56, 0.1, 5), (-0.23, 0.6, 0.09, 5),
                  (0.25, 0.12, 0.1, 5), (-0.26, 0.1, 0.09, 6), (0.03, 0.74, 0.07, 5)]
        for k, (x, y, r, n) in enumerate(stones):
            disc(b, (S.STONE, S.GRANITE)[k % 2], (x, y, zf + 0.02), (0.1 * math.sin(k * 2.3), 0.1 * math.cos(k * 1.7), 1), r, 0.07,
                 n=n, turn=0.13 * k)
        # Furo de tiragem ao pé e a fuligem que sobe da boca pela face de pedra
        soot(b, [(-0.07, 0.01, zf + 0.004), (0.07, 0.01, zf + 0.004), (0.08, 0.11, zf + 0.004), (0.0, 0.15, zf + 0.004),
                 (-0.08, 0.1, zf + 0.004)], (0, 0, 1))
        top = MOUTH_H + MOUTH_W + RING * 1.25 - 0.03
        streaks(b, lambda f, d: (-0.27 + 0.56 * f, top + d, z1 + 0.006), (0, 0, 1), (0.1, 0.21, 0.25, 0.13), 0.06)
        # ... e pelo barro acima do alpendre
        soot_patch(b, math.pi / 2 - 0.13, math.pi / 2 + 0.16, [0.5, 0.47, 0.46, 0.46, 0.46, 0.47, 0.5],
                   [0.52, 0.65, 0.57, 0.76, 0.6, 0.69, 0.52])
    # Cinza e moinha de carvão no chão em frente à boca
    soot(b, [(-0.6, 0.034, z1 + 0.1), (0.5, 0.034, z1 + 0.1), (0.75, 0.034, z1 + 0.5), (0.3, 0.034, z1 + 0.85),
             (-0.4, 0.034, z1 + 0.8), (-0.8, 0.034, z1 + 0.45)], (0, 1, 0))


def chimney(b):
    """Respiro: colo de barro saindo do monte e a chaminé baixa de pedra, afinando para o alto, com a fuligem escorrida."""
    x0, z0, x1, z1 = CHIMNEY
    zc = (z0 + z1) / 2
    hb, ht = (x1 - x0) / 2 + 0.03, (x1 - x0) / 2 - 0.06   # meia largura no pé e no alto
    k = 1 / math.sin(math.pi / 4)                         # raio do torno de quatro lados -> meia largura
    H = CHIMNEY_H

    def half(y):
        return hb + (ht - hb) * y / H

    AD.lathe(b, S.EARTH, 0.0, z1 + 0.05, [(0.66, 0.0), (0.62, 0.7), (0.52, 1.15), (0.3, 1.42), (0.0, 1.5)], n=10)
    AD.lathe(b, S.STONE, 0.0, zc, [(hb * k, 0.0), (ht * k, H)], n=4, smooth=False)
    AD.lathe(b, S.STONE, 0.0, zc, [((hb + 0.1) * k, 0.0), ((hb + 0.09) * k, 0.34), ((hb + 0.01) * k, 0.42)], n=4, smooth=False)
    AD.lathe(b, S.GRANITE, 0.0, zc, [((ht + 0.07) * k, H - 0.22), ((ht + 0.07) * k, H - 0.06)], n=4, smooth=False, caps='yY')
    poly(b, S.STONE, [(-ht, H, zc - ht), (ht, H, zc - ht), (ht, H, zc + ht), (-ht, H, zc + ht)], (0, 1, 0))
    r = ht - 0.07
    soot(b, [(-r, H + 0.003, zc - r), (r, H + 0.003, zc - r), (r, H + 0.003, zc + r), (-r, H + 0.003, zc + r)], (0, 1, 0))
    b.col_box((-hb - 0.06, 0, zc - hb - 0.06), (hb + 0.06, H, zc + hb + 0.06))
    with b.details():
        # Fuligem escorrida das quatro faces, do colarinho para baixo
        y1 = H - 0.22
        tips = {(0, 1): (0.3, 0.55, 0.2, 0.7, 0.35), (0, -1): (0.5, 0.25, 0.75, 0.3, 0.45),
                (1, 0): (0.25, 0.6, 0.4, 0.2, 0.5), (-1, 0): (0.45, 0.2, 0.65, 0.5, 0.25)}
        for (dx, dz), tp in tips.items():
            def pt(f, d, dx=dx, dz=dz):
                y = y1 - d
                h = half(y) + 0.006
                t = (2 * f - 1) * half(y)
                return (dx * h + dz * t, y, zc + dz * h - dx * t)
            streaks(b, pt, (dx, 0, dz), tp, 0.1)
        # ... e no barro em volta do respiro
        soot_patch(b, -math.pi / 2 - 0.2, -math.pi / 2 + 0.2, [0.52, 0.46, 0.42, 0.4, 0.42, 0.46, 0.52],
                   [0.55, 0.7, 0.62, 0.8, 0.64, 0.72, 0.55])


# =================== miúdos em volta do monte (dentro do primeiro degrau de colisão) ===================
def basket(b, x, z, r=0.27, h=0.5, turn=0.0):
    """Cesto de bambu trançado cheio de carvão."""
    AD.lathe(b, S.BAMBOO, x, z, [(r * 0.72, 0.0), (r * 0.95, h * 0.5), (r, h)], n=10, caps='y', turn=turn)
    AD.lathe(b, S.DARK, x, z, [(r * 0.97, h - 0.05), (r * 0.6, h + 0.05), (0.0, h + 0.09)], n=7, smooth=False, turn=turn)
    with b.details():
        AD.lathe(b, S.THATCH, x, z, [(r + 0.01, h - 0.045), (r + 0.022, h - 0.01), (r + 0.004, h + 0.015)], n=10, turn=turn)
        AD.lathe(b, S.THATCH, x, z, [(r * 0.84 + 0.008, h * 0.24), (r * 0.86 + 0.008, h * 0.3)], n=10, turn=turn)
        for k, (a, tilt, length) in enumerate(((0.3 + turn, 0.5, 0.26), (2.2 + turn, 0.25, 0.3), (4.1 + turn, 0.6, 0.22), (5.4, 0.1, 0.28))):
            c = Vector((x + 0.09 * math.cos(a), h + 0.07, z + 0.09 * math.sin(a)))
            d = Vector((math.cos(a + 1.1), tilt, math.sin(a + 1.1))).normalized() * (length / 2)
            AD.chamfer_beam(b, S.DARK, c - d, c + d, 0.06, 0.055)


def tools(b):
    """Rodo de puxar brasa e pá de madeira com ponta de ferro, encostados ao lado direito da boca."""
    with b.details():
        # Rodo: cabo comprido encostado no monte, com a tábua atravessada no pé
        foot, top = Vector((1.32, 0.09, 2.5)), Vector((1.03, 1.62, 1.72))
        AD.rope(b, S.WOOD, [foot, top], 0.02, n=5, caps=True)
        side = Vector((1, 0, 0.25)).normalized() * 0.21
        b.beam(S.WOOD, foot - side, foot + side, 0.03, 0.17)
        # Pá: lâmina no chão, cabo encostado no ombro do alpendre
        foot, top = Vector((1.06, 0.03, 2.42)), Vector((0.56, 1.34, 2.3))
        d = (top - foot).normalized()
        u = d.cross(Vector((1, 0, 0))).normalized()
        if u.z < 0:
            u = -u
        AD.extrude(b, S.WOOD, [(-0.09, 0.03), (0.09, 0.03), (0.09, 0.27), (0.025, 0.34), (-0.025, 0.34), (-0.09, 0.27)], foot, u, d, 0.025)
        AD.extrude(b, S.BRONZE, [(-0.095, 0.0), (0.095, 0.0), (0.095, 0.08), (-0.095, 0.08)], foot, u, d, 0.032)
        AD.rope(b, S.WOOD, [foot + d * 0.3, top], 0.018, n=5, caps=True)
        b.beam(S.WOOD, top - u * 0.07, top + u * 0.07, 0.035, 0.035)


def clutter(b):
    """Cestos de carvão, carvão caído, pedras e barro de fechar a boca, nos cantos do monte."""
    rng = random.Random(17)
    basket(b, -1.22, 2.33, turn=0.3)
    basket(b, 1.2, -1.98, r=0.25, h=0.46, turn=0.1)
    # Monte de barro de fechar a boca e pedras soltas, ao pé do rodo
    AD.lathe(b, S.EARTH, 1.15, 2.4, [(0.3, 0.0), (0.24, 0.12), (0.1, 0.22), (0.0, 0.24)], n=7, turn=0.2)
    with b.details():
        for x, z in ((-0.86, 2.52), (-0.98, 2.6)):
            for k in range(2):
                c = Vector((x + 0.05 * k, 0.04 + 0.05 * k, z - 0.04 * k))
                d = Vector((math.cos(1.9 * k + x * 7), 0.12 * k, math.sin(1.9 * k + x * 7))).normalized() * 0.11
                AD.chamfer_beam(b, S.DARK, c - d, c + d, 0.06, 0.055)
        for x, z, size in ((1.45, 2.2, 0.8), (-1.3, -2.02, 1.0), (-1.05, -2.2, 0.75), (-1.48, -1.75, 0.7), (1.5, -1.7, 0.6)):
            rock(b, rng, x, z, lambda _x: 0.03, size=size, mat=(S.STONE if size > 0.7 else S.GRANITE))


def build_kiln():
    b = Building('charcoal-kiln')
    rng = random.Random(23)
    # Chão de terra batida sob o telheiro (3 cm: sem colisão)
    b.box(S.EARTH, (-XP - 0.35, 0, -ZP - 0.3), (XP + 0.35, 0.03, ZP + 0.3), faces='xXzZY')
    structure(b)
    roof, crest = shed_roof(b, rng)
    mound(b)
    mouth(b)
    chimney(b)
    tools(b)
    clutter(b)
    # Colisão do monte: três degraus (o de baixo engole os cestos, as ferramentas e as pedras dos cantos)
    for half, za, zb, top in STEPS:
        b.col_box((-half, 0, za), (half, top, zb))

    # Conferência das medidas de jogo
    ex = roof['half'][0]
    top_half, _, _, top_y = STEPS[-1]
    slope = (crest - roof['lip_y']) / (ex - LIP)   # a laje vai da aba à cumeeira (um pouco mais íngreme que a casca)
    under_top = crest - slope * top_half - SLAB * math.hypot(1, slope)   # laje sobre a borda do último degrau
    assert math.degrees(math.atan(slope)) <= S.SLOPE_MAX - 5, 'água íngreme demais para andar'
    corridor = XP - POST_COL - STEPS[0][0]
    assert S.EAVE_GRAB[0] <= roof['lip_y'] <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {roof["lip_y"]:.2f}'
    assert roof['lip_y'] - FASCIA >= S.OPENING_MIN[1], 'beiral baixo demais para passar por baixo'
    assert under_top - top_y >= 1.9, f'falta altura livre sobre o monte: {under_top - top_y:.2f}'
    assert corridor >= S.OPENING_MIN[0], f'corredor estreito: {corridor:.2f}'
    for (h0, za, zb, y0), (h1, _, _, y1) in zip([(0, 0, 0, 0.0)] + STEPS, STEPS):
        assert y1 - y0 <= 0.8, 'degrau do monte alto demais para o pulo curto'
    for half, za, zb, top in STEPS[1:]:   # os degraus de cima não saem do barro
        assert mound_height(half, zb) >= top - 0.12 and mound_height(half, za) >= top - 0.12, (half, top)
    print(f'CHARCOAL_KILN passagem: corredor={corridor:.2f} sob_aba={roof["lip_y"] - FASCIA:.2f} '
          f'degraus={"/".join(f"{s[3]:.2f}" for s in STEPS)} livre_no_alto={under_top - top_y:.2f} '
          f'cumeeira={crest:.2f} m')
    return b


# =================== pilha de lenha ===================
PILE_X, PILE_Z, PILE_H = 1.05, 0.33, 1.1    # meia largura e meio fundo das achas, altura da pilha
PILE_TOP = 1.27                             # topo da colisão (a cobertura de casca)


def split_log(b, rng, mat, x, y, z0, z1, r, kind=None):
    """
    Acha de lenha deitada ao longo de z, de z0 a z1, com o meio da ponta em (x, y): tora inteira
    (seis lados), meia tora ou um quarto de tora, girada ao acaso.
    """
    kind = kind or rng.choice(('round', 'half', 'half', 'quarter', 'quarter'))
    a0 = rng.choice((0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5)) * math.pi / 2 + rng.uniform(-0.25, 0.25)
    if kind == 'round':
        pts = [(r * math.cos(a0 + math.pi * k / 3), r * math.sin(a0 + math.pi * k / 3)) for k in range(6)]
    elif kind == 'half':
        pts = [(r * 1.1 * math.cos(a0 + math.pi * k / 3), r * 1.1 * math.sin(a0 + math.pi * k / 3)) for k in range(4)]
    else:
        pts = [(0.0, 0.0)] + [(r * 1.4 * math.cos(a0 + math.pi / 4 * k), r * 1.4 * math.sin(a0 + math.pi / 4 * k))
                              for k in range(3)]
    cu = sum(p[0] for p in pts) / len(pts)
    cv = sum(p[1] for p in pts) / len(pts)
    prof = [(u - cu, v - cv) for u, v in pts]
    y = max(y, 0.005 - min(v for _, v in prof))   # a fiada de baixo assenta no chão
    AD.extrude(b, mat, prof, (x, y, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), z1 - z0, grain='v')


def build_woodpile():
    """Lenha rachada em fiadas desencontradas entre dois pares de estacas, coberta com tiras de casca e pedras."""
    b = Building('woodpile')
    rng = random.Random(5)
    # Miolo da pilha (de longe ela continua lá; de perto fica atrás das pontas das achas)
    b.box(S.DARK, (-PILE_X + 0.1, 0, -PILE_Z + 0.05), (PILE_X - 0.1, PILE_H - 0.04, PILE_Z - 0.05), along='z', faces='xXzZY')
    with b.details():
        rows, dx = 6, 0.2
        hy = PILE_H / rows
        for i in range(rows):
            off = 0.1 if i % 2 else 0.0
            n = int((2 * PILE_X - 0.04 - off) / dx)
            for j in range(n):
                x = -PILE_X + 0.02 + off + dx * (j + 0.5) + rng.uniform(-0.015, 0.015)
                ja, jb = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
                split_log(b, rng, S.WOOD, x, hy * (i + 0.5), -PILE_Z + ja, PILE_Z + jb, rng.uniform(0.095, 0.11))
    # Dois pares de estacas, amarrados no alto com corda de palha
    for sx in (-1, 1):
        for sz in (-1, 1):
            AD.column(b, S.DARK, sx * (PILE_X + 0.07), sz * 0.2, 0, PILE_H + 0.32, 0.045, 0.035, n=6,
                      lean=(sx * 0.02, 0.0))
        with b.details():
            x = sx * (PILE_X + 0.07 + 0.02 * (PILE_H + 0.2))
            for dy in (0.0, 0.03):
                AD.rope(b, S.THATCH, [(x, PILE_H + 0.2 + dy, -0.25), (x, PILE_H + 0.2 + dy, 0.25)], 0.016, n=4, caps=True)
    # Cobertura: três tiras de casca de cedro sobrepostas, caindo para trás, com duas pedras por cima
    strips = [(-0.47, 1.12, -0.12, 1.19), (-0.2, 1.165, 0.17, 1.235), (0.1, 1.2, 0.47, 1.27)]
    for k, (za, ya, zb, yb) in enumerate(strips):
        th = 0.028
        x0, x1 = -PILE_X - 0.17 + 0.05 * (k % 2), PILE_X + 0.17 - 0.04 * (k == 1)
        prof = [(za, ya - th), (zb, yb - th), (zb, yb), (za, ya)]
        AD.extrude(b, S.SHINGLE, prof, ((x0 + x1) / 2, 0, 0), (0, 0, 1), (0, 1, 0), x1 - x0, grain='v')
    with b.details():
        rock(b, rng, -0.55, 0.05, lambda _x: 1.2, size=0.8)
        rock(b, rng, 0.62, -0.1, lambda _x: 1.19, size=0.7, mat=S.GRANITE)
        # Duas achas soltas ao pé das estacas
        split_log(b, rng, S.WOOD, -PILE_X - 0.2, 0.1, -0.3, 0.32, 0.1, kind='half')
        split_log(b, rng, S.WOOD, PILE_X + 0.2, 0.1, -0.33, 0.28, 0.1, kind='quarter')
    b.col_box((-PILE_X - 0.15, 0, -0.42), (PILE_X + 0.15, PILE_TOP, 0.42))
    return b


# =================== fardos de carvão ===================
BALE_R, BALE_L = 0.225, 0.86


def bale(b, x, y, dz=0.0, turn=0.0):
    """
    Fardo de carvão (sumidawara) deitado ao longo de z, com o eixo em (x, y): esteira de palha
    estufada, três amarras de corda, e as pontas abertas mostrando o carvão, presas com corda em cruz.
    """
    r, half = BALE_R, BALE_L / 2
    zs = [-half, -half + 0.07, -0.15, 0.15, half - 0.07, half]
    rr = [0.84 * r, 0.96 * r, r, r, 0.96 * r, 0.84 * r]
    AD.rope(b, S.THATCH, [(x, y, dz + z) for z in zs], rr, n=10)
    for s in (-1, 1):
        z = dz + s * half
        n = 10
        rim = [Vector((x + 0.84 * r * math.cos(2 * math.pi * j / n + turn), y + 0.84 * r * math.sin(2 * math.pi * j / n + turn), z))
               for j in range(n)]
        inner = [Vector((x + 0.6 * r * math.cos(2 * math.pi * j / n + turn), y + 0.6 * r * math.sin(2 * math.pi * j / n + turn),
                         z + s * 0.035)) for j in range(n)]
        for j in range(n):
            k = (j + 1) % n
            b.quad(S.THATCH, [rim[j], rim[k], inner[k], inner[j]],
                   [(j * 0.06, 0.0), ((j + 1) * 0.06, 0.0), ((j + 1) * 0.06, 0.05), (j * 0.06, 0.05)], out=(0, 0, s))
        AD._emit(b.mb(S.DARK), inner, [(0.3 + (p.x - x) / T, 0.3 + (p.y - y) / T) for p in inner], (0, 0, s))
        with b.details():
            # Pontas de carvão aparecendo e a corda em cruz
            for k, (a, d, rad) in enumerate(((0.5, 0.06, 0.035), (2.4, 0.07, 0.03), (4.3, 0.05, 0.04), (5.6, 0.0, 0.03))):
                c = Vector((x + d * math.cos(a + turn), y + d * math.sin(a + turn), z + s * 0.045))
                disc(b, S.DARK, c, (0, 0, s), rad, 0.03, n=5, turn=0.2 * k)
            for a in (turn + 0.4, turn + 0.4 + math.pi / 2):
                p = Vector((0.82 * r * math.cos(a), 0.82 * r * math.sin(a), 0))
                c = Vector((x, y, z + s * 0.05))
                AD.rope(b, S.THATCH, [c - p - Vector((0, 0, s * 0.05)), c - p * 0.3 + Vector((0, 0, s * 0.012)),
                                      c + p * 0.3 + Vector((0, 0, s * 0.012)), c + p - Vector((0, 0, s * 0.05))], 0.011, n=4)
    with b.details():
        for z in (-0.27, 0.0, 0.27):
            AD.rope(b, S.DARK, [(x, y, dz + z - 0.013), (x, y, dz + z + 0.013)], r + 0.008, n=10)


def build_bales():
    """Três fardos lado a lado e um por cima, no vão entre dois deles."""
    b = Building('charcoal-bales')
    d = 2 * BALE_R + 0.01
    for k, (x, dz) in enumerate(((-d, 0.02), (0.0, -0.03), (d, 0.015))):
        bale(b, x, BALE_R, dz, turn=0.7 * k)
    top_y = BALE_R + math.sqrt((2 * BALE_R) ** 2 - (d / 2) ** 2)
    bale(b, -d / 2, top_y, 0.01, turn=1.9)
    # Um punhado de carvão caído ao pé (miúdo, sem colisão: fica dentro da planta)
    with b.details():
        for k, (x, z, a) in enumerate(((0.52, 0.36, 0.4), (0.6, 0.4, 2.0), (-0.3, 0.38, 1.1))):
            dv = Vector((math.cos(a), 0, math.sin(a))) * 0.09
            c = Vector((x, 0.03, z))
            AD.chamfer_beam(b, S.DARK, c - dv, c + dv, 0.055, 0.05)
    # Colisão em dois degraus: a fiada de baixo e o fardo de cima
    half = BALE_L / 2 + 0.02
    b.col_box((-1.5 * d, 0, -half), (1.5 * d, 2 * BALE_R, half))
    b.col_box((-d / 2 - 0.27, 0, -half), (-d / 2 + 0.27, top_y + BALE_R - 0.01, half))
    return b


def placed(pieces, i, gap=2.0):
    """Origem da peça `i` no espaço da primeira, como o `finish` arruma as peças lado a lado (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


if __name__ == '__main__':
    pieces = [build_kiln(), build_woodpile(), build_bales()]
    pile_at, bales_at = (placed(pieces, i) for i in (1, 2))

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('mouth', dict(az=18, el=10, center=(0.0, 0.8, 2.4), size=3.4)),
        ('side', dict(az=80, el=12, center=(1.3, 1.2, 0.0), size=6.4)),
        ('chimney', dict(az=200, el=14, center=(0.0, 1.1, -2.4), size=4.2)),
        ('under', dict(az=35, el=4, center=(0.0, 1.7, 0.0), size=7.5)),
        ('woodpile', dict(az=25, el=14, center=at(pile_at, 0.0, 0.7, 0.0), size=3.0)),
        ('bales', dict(az=30, el=18, center=at(bales_at, 0.0, 0.42, 0.0), size=1.9)),
    ]
    finish(pieces, name='charcoal-kiln', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'CHARCOAL_KILN AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
