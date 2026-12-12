"""
Sapatos mizugumo: um par de boias de madeira para os pés. Cada boia é um anel achatado de 35 cm,
feito de seis tábuas curvas emendadas (as juntas escuras, com cavilhas), duas travessas cruzadas por
baixo e, no meio, uma plataforma redonda de duas tábuas para o pé, com uma tira de pano índigo para os
dedos e um cordão de cânhamo para o calcanhar. A madeira é clara e gasta pela água, acinzentada nas
beiradas.

No chão ficam lado a lado, a da direita com a beirada apoiada sobre a da esquerda; na mão da Nagi o
par é segurado pela borda da boia da esquerda; no ícone aparecem de cima, em diagonal.

Rodar:  npm run assets:build -- item-mizugumo
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, perlin2  # noqa: E402

R_OUT = 0.175       # raio de fora do anel
R_IN = 0.118        # raio de dentro
H_RING = 0.034      # altura do anel
PLAT_R = 0.078      # raio da plataforma do pé
PLAT_Y = (0.012, 0.030)   # embaixo e em cima da plataforma
BAR_Y = 0.006       # meia altura das travessas
BOARDS = 6          # tábuas curvas por anel
TILT = math.asin(H_RING / (2 * R_OUT - 0.045))   # a boia da direita se apoia na outra

WOOD = srgb('#b6a383')
WOOD_GREY = srgb('#9d978a')
WOOD_DARK = srgb('#7d6a4f')
JOINT = srgb('#2f251b')
CLOTH = srgb('#46546d')
CLOTH_DARK = srgb('#2c3447')
HEMP = srgb('#8d7a55')


# ---------------------------------------------------------------- pintura


def wood_painter(Minv, seed):
    """Madeira gasta: veio que acompanha a curva das tábuas, acinzentada na beirada, juntas escuras."""
    def paint(U, V, P):
        L = P @ np.array(Minv.to_3x3()).T + np.array(Minv.translation)
        x, y, z = L[..., 0], L[..., 1], L[..., 2]
        r = np.hypot(x, z)
        ang = np.arctan2(z, x)
        board = np.floor((ang / (2 * np.pi) + 0.5) * BOARDS + 0.25)
        warp = 0.004 * fbm3(P, 40, 2, seed=seed)
        g = perlin2((r + 0.6 * y + warp) * 380, board * 7.3, seed=seed + 1)
        col = mix(WOOD, WOOD_DARK, smoothstep(0.1, 0.6, np.abs(g)) * 0.45)
        col = col * (0.94 + 0.08 * fbm3(P, 120, 3, seed=seed + 2))[..., None]
        # gasto pela água: cinza na beirada de fora e embaixo, em manchas
        grey = np.clip(smoothstep(R_OUT - 0.02, R_OUT, r) + (1 - smoothstep(0.0, 0.012, y)) * 0.8, 0, 1)
        grey = np.clip(grey + smoothstep(0.1, 0.6, fbm3(P, 25, 3, seed=seed + 3)) * 0.6, 0, 1)
        col = mix(col, WOOD_GREY, grey * 0.6)
        # juntas entre as tábuas, com duas cavilhas escuras em cima
        j = joints(ang, r)
        col = mix(col, JOINT, j * 0.9)
        col = mix(col, JOINT, pegs(ang, r, y) * 0.85)
        return col
    return paint


def joints(ang, r):
    """Linha escura onde uma tábua encosta na outra (o anel é cortado em `BOARDS` tábuas)."""
    a = np.mod(ang / (2 * np.pi) * BOARDS + 0.25, 1.0)
    d = np.minimum(a, 1 - a) * 2 * np.pi / BOARDS * np.maximum(r, 0.05)   # distância em metros
    return 1 - smoothstep(0.0008, 0.0020, d)


def pegs(ang, r, y):
    """Duas cavilhas de cada lado de cada junta, na face de cima."""
    a = np.mod(ang / (2 * np.pi) * BOARDS + 0.25, 1.0)
    s = (np.minimum(a, 1 - a)) * 2 * np.pi / BOARDS * r
    m = np.zeros_like(r)
    for rr in (R_IN + 0.016, R_OUT - 0.016):
        m = np.maximum(m, 1 - smoothstep(0.0025, 0.0040, np.hypot(s - 0.011, r - rr)))
    return m * smoothstep(H_RING - 0.004, H_RING - 0.001, y)


def ring_micro(Minv):
    def micro(U, V, P):
        L = P @ np.array(Minv.to_3x3()).T + np.array(Minv.translation)
        x, y, z = L[..., 0], L[..., 1], L[..., 2]
        r, ang = np.hypot(x, z), np.arctan2(z, x)
        board = np.floor((ang / (2 * np.pi) + 0.5) * BOARDS + 0.25)
        g = perlin2((r + 0.6 * y) * 380, board * 7.3, seed=2)
        return 0.00025 * smoothstep(0.1, 0.6, np.abs(g)) - 0.0012 * joints(ang, r) - 0.0006 * pegs(ang, r, y)
    return micro


def plank_painter(Minv, seed, along='x'):
    """Tábuas retas (plataforma e travessas): veio reto ao longo de `along`; a plataforma tem uma junta no meio."""
    def paint(U, V, P):
        L = P @ np.array(Minv.to_3x3()).T + np.array(Minv.translation)
        x, y, z = L[..., 0], L[..., 1], L[..., 2]
        a, b = (x, z) if along == 'x' else (z, x)
        warp = 0.003 * fbm3(P, 50, 2, seed=seed)
        g = perlin2(a * 12, (b + 0.6 * y + warp) * 380, seed=seed + 1)
        col = mix(WOOD, WOOD_DARK, smoothstep(0.1, 0.6, np.abs(g)) * 0.45)
        col = col * (0.95 + 0.07 * fbm3(P, 120, 3, seed=seed + 2))[..., None]
        col = mix(col, WOOD_GREY, smoothstep(0.0, 0.6, fbm3(P, 30, 3, seed=seed + 3)) * 0.45)
        if along == 'x':
            col = mix(col, JOINT, band(z, 0.0, 0.0010, 0.0006) * 0.9)
            col = mix(col, WOOD_DARK * 0.8, smoothstep(PLAT_R - 0.012, PLAT_R, np.hypot(x, z)) * 0.5 * (y > PLAT_Y[0] + 0.004))
        return col
    return paint


def paint_cloth(U, V, P):
    weave = 0.5 + 0.5 * np.sin(U * 2 * np.pi * 18) * np.sin(V * 2 * np.pi * 60)
    col = mix(CLOTH, CLOTH_DARK, 0.25 * weave + 0.3 * smoothstep(0.0, 0.7, fbm3(P, 90, 3, seed=31)))
    return mix(col, srgb('#6c7487'), smoothstep(0.2, 0.7, fbm3(P, 40, 2, seed=32)) * 0.35)   # desbotado


def paint_hemp(U, V, P):
    t = np.mod(U * 3 + V * 30, 1.0)
    return HEMP * (0.65 + 0.45 * np.sin(t * np.pi))[..., None] * (0.95 + 0.08 * noise3(P, 800, seed=33))[..., None]


# ---------------------------------------------------------------- peças com moldura


def lathe_m(it, profile, paint, M, cols, cells, rows=None, **kw):
    """Como Item.lathe em pé (eixo y), mas com a peça levada pela matriz M (para inclinar a boia)."""
    R3 = M.to_3x3()
    ua, fa = tuple(R3 @ Vector((1, 0, 0))), tuple(R3 @ Vector((0, 0, 1)))
    rings = [ring(tuple(M @ Vector((0.0, h, 0.0))), max(r, 1e-4), max(r, 1e-4), u_axis=ua, f_axis=fa) for r, h in profile]
    arc = [0.0]
    for a, b in zip(profile, profile[1:]):
        arc.append(arc[-1] + max(math.hypot(b[1] - a[1], b[0] - a[0]), 1e-6))
    arc = np.array(arc) / arc[-1]
    if rows is None:
        kw.setdefault('v_rows', arc)   # uma fileira em cada seção: as quinas não são cortadas
    s = Surface(rings, it.rect(cells), cols, rows, **kw)
    s.ts = arc
    s._grid = None
    return it.add(s, paint)


def tube_m(it, M, points, radii, paint, ref=(0, 1, 0), **kw):
    pts = [tuple(M @ Vector(p)) for p in points]
    return it.tube(pts, radii, paint, ref=tuple(M.to_3x3() @ Vector(ref)), **kw)


def ring_profile():
    """Seção do anel (raio, altura), dada uma volta: quinas arredondadas, faces retas subdivididas."""
    c = 0.003
    return [(R_IN, H_RING / 2), (R_IN, c), (R_IN + c, 0.0), ((R_IN + R_OUT) / 2, 0.0), (R_OUT - c, 0.0),
            (R_OUT, c), (R_OUT, H_RING / 2), (R_OUT, H_RING - c), (R_OUT - c, H_RING),
            (R_OUT - 0.019, H_RING), (R_IN + 0.019, H_RING), (R_IN + c, H_RING), (R_IN, H_RING - c), (R_IN, H_RING / 2)]


def float_(it, M, seed):
    """Uma boia: o anel, as travessas, a plataforma do pé e as amarras."""
    Minv = M.inverted()
    prof = ring_profile()
    lathe_m(it, prof, wood_painter(Minv, seed), M, cols=22, cells=(8, 2), linear=True,
            micro=ring_micro(Minv), cap_start=False, cap_end=False)

    # Travessas cruzadas, embaixo da plataforma, de um lado ao outro do anel
    yb = PLAT_Y[0] - BAR_Y + 0.001
    span = R_IN + 0.012
    tube_m(it, M, [(-span, yb, 0.0), (0.0, yb, 0.0), (span, yb, 0.0)], [0.013] * 3, plank_painter(Minv, seed + 5, 'x'),
           flat=BAR_Y, cols=8, rows=4, cells=(2, 1), caps=0.002)
    tube_m(it, M, [(0.0, yb - 0.0005, -span), (0.0, yb - 0.0005, 0.0), (0.0, yb - 0.0005, span)], [0.013] * 3,
           plank_painter(Minv, seed + 6, 'z'), flat=BAR_Y, cols=8, rows=4, cells=(2, 1), caps=0.002)

    # Plataforma redonda: face de cima plana (o perfil vai até perto do eixo)
    y0, y1 = PLAT_Y
    pp = [(PLAT_R * 0.02, y0), (PLAT_R * 0.6, y0), (PLAT_R - 0.002, y0), (PLAT_R, y0 + 0.002), (PLAT_R, y1 - 0.002),
          (PLAT_R - 0.002, y1), (PLAT_R - 0.007, y1), (PLAT_R * 0.5, y1), (PLAT_R * 0.02, y1)]
    lathe_m(it, pp, plank_painter(Minv, seed + 7, 'x'), M, cols=14, cells=(2, 2), linear=True)

    # Tira de pano para os dedos, em arco sobre a frente da plataforma
    xt = 0.024
    arch = [(xt, y1 - 0.003, -0.056), (xt, y1 + 0.010, -0.050), (xt + 0.002, y1 + 0.019, -0.026), (xt + 0.002, y1 + 0.021, 0.0),
            (xt + 0.002, y1 + 0.019, 0.026), (xt, y1 + 0.010, 0.050), (xt, y1 - 0.003, 0.056)]
    tube_m(it, M, arch, [0.015] * len(arch), paint_cloth, flat=0.0025, cols=6, rows=8, cells=(2, 1),
           caps=0.001)
    # Cordão do calcanhar, mais baixo, atrás
    xh = -0.036
    heel = [(xh, y1 - 0.002, -0.050), (xh - 0.004, y1 + 0.008, -0.044), (xh - 0.008, y1 + 0.014, -0.018),
            (xh - 0.009, y1 + 0.015, 0.0), (xh - 0.008, y1 + 0.014, 0.018), (xh - 0.004, y1 + 0.008, 0.044),
            (xh, y1 - 0.002, 0.050)]
    tube_m(it, M, heel, [0.0032] * len(heel), paint_hemp, cols=6, rows=8, cells=(2, 1), caps=0.001)


def build():
    it = Item('mizugumo', tex=512, grid=8)
    gap = 2 * R_OUT - 0.045           # a da direita encosta 4,5 cm por cima da outra
    ax, bx = -gap / 2, gap / 2
    za, zb = -0.035, 0.035
    MA = Matrix.Translation((ax, 0.0, za)) @ Matrix.Rotation(math.radians(20), 4, 'Y')
    # B: gira em torno da beirada de fora (o lado +x fica no chão) e sobe a beirada de dentro sobre A
    MB = (Matrix.Translation((bx + R_OUT, 0.0, zb)) @ Matrix.Rotation(-TILT, 4, 'Z')
          @ Matrix.Translation((-R_OUT, 0.0, 0.0)) @ Matrix.Rotation(math.radians(-35), 4, 'Y'))
    float_(it, MA, 1)
    float_(it, MB, 41)
    it.grip = tuple(MA @ Vector((-(R_IN + R_OUT) / 2, H_RING / 2, 0.0)))
    return it


item = build()
finish(item, grip=item.grip, icon=dict(az=15, el=55, rot=(0, 42, 0)), budget=2500)
