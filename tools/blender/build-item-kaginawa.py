"""
Gancho kaginawa: gancho de ferro forjado de quatro garras curvas (uns 15 cm, da argola à ponta das
garras), com uma argola na outra ponta da haste e uma corda escura de cânhamo amarrada nela, enrolada
num rolo de três voltas.

No chão o gancho fica deitado ao lado do rolo, apoiado na argola e em duas garras (as outras duas
apontam para cima, em X); na mão da Nagi é segurado pela haste; no ícone aparece visto de cima, na
diagonal, com as garras abertas no alto e o rolo de corda embaixo.

Rodar:  npm run assets:build -- item-kaginawa
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface  # noqa: E402

# ---------- o gancho, no espaço dele (haste ao longo de x, argola em x = 0) ----------
SHANK = 0.110       # da argola à coroa
EYE_R = 0.011       # raio da argola (até o meio do arame)
EYE_A = 0.0034      # raio do arame da argola
CLAW_REACH = 0.040  # quanto as garras abrem para fora
HOOK_X = 0.003      # onde a argola fica no mundo
COIL = (-0.085, 0.000)      # centro do rolo de corda (x, z)
COIL_R = 0.044
ROPE_R = 0.0042

IRON = srgb('#302e2d')
IRON_DARK = srgb('#191818')
RUST = srgb('#5f3c27')
ROPE = srgb('#3b3128')
ROPE_LIGHT = srgb('#5a4b3a')
ROPE_DARK = srgb('#1e1914')


CLAW_RADII = [0.0052, 0.0050, 0.0046, 0.0040, 0.0033, 0.0024, 0.0010]


def claw_points(phi):
    """Garra que sai da coroa, abre para fora e volta para trás, com a ponta um pouco para dentro."""
    d = np.array([0.0, math.cos(phi), math.sin(phi)])
    path = [(SHANK + 0.004, 0.004), (SHANK + 0.012, 0.013), (SHANK + 0.014, 0.024), (SHANK + 0.008, 0.034),
            (SHANK - 0.004, CLAW_REACH), (SHANK - 0.018, CLAW_REACH + 0.001), (SHANK - 0.028, CLAW_REACH - 0.004)]
    return [tuple(np.array([x, 0, 0]) + d * r) for x, r in path]


CLAW_ANGLES = [math.radians(45 + 90 * k) for k in range(4)]


def lows(tilt):
    """Ponto mais baixo das garras e da argola, com a haste inclinada de `tilt`."""
    m = Matrix.Rotation(tilt, 4, 'Z')
    claws = min((m @ Vector(p)).y - r for phi in CLAW_ANGLES for p, r in zip(claw_points(phi), CLAW_RADII))
    eye = -EYE_R * math.sin(tilt) - EYE_A
    return claws, eye


def hook_frame():
    """
    Matriz do espaço do gancho para o mundo: a haste sobe da argola até a coroa no ângulo em que a argola
    e as duas garras de baixo encostam no chão ao mesmo tempo.
    """
    lo, hi = 0.0, math.radians(35)
    for _ in range(40):
        mid = (lo + hi) / 2
        claws, eye = lows(mid)
        lo, hi = (mid, hi) if claws < eye else (lo, mid)
    tilt = (lo + hi) / 2
    claws, eye = lows(tilt)
    return Matrix.Translation((HOOK_X, -min(claws, eye), 0.0)) @ Matrix.Rotation(tilt, 4, 'Z'), tilt


H, TILT = hook_frame()


def w(points):
    """Pontos do espaço do gancho levados para o mundo."""
    return [tuple(H @ Vector(p)) for p in points]


# ---------------------------------------------------------------- pintura


def paint_iron(U, V, P):
    """Ferro forjado escuro, com marcas de martelo e um pouco de ferrugem nas pontas e nas emendas."""
    col = shade(IRON, 0.9 + 0.16 * fbm3(P, 250, 3, seed=1))
    col = mix(col, IRON_DARK, smoothstep(0.2, 0.6, noise3(P, 900, seed=2)) * 0.45)
    rust = smoothstep(0.15, 0.55, fbm3(P, 80, 4, seed=3))
    return mix(col, RUST, rust * 0.55)


def iron_micro(U, V, P):
    return 0.00018 * smoothstep(0.0, 0.5, noise3(P, 500, seed=4)) - 0.0001 * smoothstep(0.2, 0.6, noise3(P, 900, seed=2))


def strands(U, V, length):
    """Os três cordões torcidos da corda: 0 no sulco, 1 no meio do cordão."""
    t = np.mod(U * 3 + V * length / 0.011, 1.0)
    return np.sin(t * np.pi)


def rope_painter(length):
    def paint(U, V, P):
        s = strands(U, V, length)
        col = mix(ROPE, ROPE_LIGHT, smoothstep(0.1, 0.8, fbm3(P, 60, 3, seed=11)) * 0.5)
        col = col * (0.62 + 0.45 * s)[..., None]
        fuzz = smoothstep(0.3, 0.7, noise3(P, 1500, seed=12))
        return mix(col, ROPE_LIGHT, fuzz * 0.25 * s)
    return paint


def rope_micro(length):
    def micro(U, V, P):
        return 0.0007 * strands(U, V, length) + 0.0001 * noise3(P, 1500, seed=12)
    return micro


# ---------------------------------------------------------------- peças


def closed_ring_surface(it, center, radius, wire, normal, paint, n=16, cols=6, cells=(1, 1), micro=None):
    """Argola fechada (toro) num plano qualquer: anéis com a tangente certa também na emenda."""
    c, nz = Vector(center), Vector(normal).normalized()
    a = nz.orthogonal().normalized()
    b = nz.cross(a)
    pts = [c + radius * (math.cos(2 * math.pi * i / n) * a + math.sin(2 * math.pi * i / n) * b) for i in range(n + 1)]
    rings = []
    for i, p in enumerate(pts):
        t = 2 * math.pi * i / n
        tangent = (-math.sin(t) * a + math.cos(t) * b).normalized()
        out = (p - c).normalized()
        rings.append(ring(tuple(p), wire, wire, u_axis=tuple(tangent.cross(out)), f_axis=tuple(out)))
    s = Surface(rings, it.rect(cells), cols, n, micro=micro, cap_start=False, cap_end=False)
    return it.add(s, paint)


def coil_points():
    """O rolo: três voltas empilhadas e um pouco tortas, saindo de perto da argola e terminando solto."""
    rng = np.random.default_rng(3)
    pts = []
    eye = H @ Vector((-EYE_R, 0, 0))
    # da argola até o rolo
    pts += [(eye.x - 0.003, eye.y, 0.0), (eye.x - 0.012, ROPE_R * 1.2, 0.004), (COIL[0] + COIL_R * 0.98, ROPE_R, COIL[1] + 0.012)]
    turns, per = 3, 14
    a0 = math.atan2(0.012, COIL_R)
    wob = rng.uniform(-1, 1, size=turns * per + 1)
    for i in range(1, turns * per + 1):
        f = i / per
        a = a0 + 2 * math.pi * f
        r = COIL_R * (1 - 0.06 * f / turns) + 0.0025 * wob[i]
        y = ROPE_R + ROPE_R * 1.7 * min(f, turns - 0.35)
        pts.append((COIL[0] + r * math.cos(a), y, COIL[1] + r * math.sin(a)))
    # a ponta solta desce do alto do rolo para o chão, para fora
    last = np.array(pts[-1])
    out = np.array([math.cos(a), 0.0, math.sin(a)])
    side = np.array([-math.sin(a), 0.0, math.cos(a)])
    for d, sd, y in ((0.012, 0.004, last[1]), (0.024, 0.010, ROPE_R * 2.4), (0.036, 0.018, ROPE_R)):
        q = last + out * d + side * sd
        pts.append((q[0], y, q[2]))
    return pts


def build():
    it = Item('kaginawa', tex=512, grid=4)
    # Corda: um tubo só, da argola ao rolo e às voltas (as alturas ficam no rolo; o resto vem do gancho)
    pts = coil_points()
    length = sum(np.linalg.norm(np.subtract(b, a)) for a, b in zip(pts, pts[1:]))
    radii = [ROPE_R] * (len(pts) - 1) + [ROPE_R * 1.15]
    it.tube(pts, radii, rope_painter(length), cols=6, rows=84, cells=(1, 4), ref=(0, 1, 0),
            micro=rope_micro(length), caps=0.002)

    # Haste: forjada, mais grossa no meio
    xs = np.linspace(EYE_R * 0.7, SHANK - 0.004, 6)
    sh = w([(x, 0, 0) for x in xs])
    it.tube(sh, [0.0050, 0.0056, 0.0058, 0.0058, 0.0056, 0.0054], paint_iron, cols=8, rows=6, cells=(1, 2),
            micro=iron_micro, caps=False)

    # Coroa: o nó de ferro de onde saem as garras
    cr = w([(SHANK - 0.010, 0, 0), (SHANK - 0.004, 0, 0), (SHANK + 0.002, 0, 0), (SHANK + 0.008, 0, 0)])
    it.tube(cr, [0.0060, 0.0085, 0.0085, 0.0055], paint_iron, cols=8, rows=4, cells=(1, 1), micro=iron_micro,
            caps=0.002)

    # Quatro garras em X: duas no chão, duas para cima
    for phi in CLAW_ANGLES:
        cp = w(claw_points(phi))
        it.tube(cp, CLAW_RADII, paint_iron, cols=6, rows=10, cells=(1, 1), micro=iron_micro, caps=0.0015)

    # Argola, deitada no plano da haste
    eye_c = H @ Vector((0.0, 0.0, 0.0))
    closed_ring_surface(it, tuple(eye_c), EYE_R, EYE_A, tuple(H.to_3x3() @ Vector((0, 1, 0))), paint_iron, n=16,
                        cols=6, cells=(2, 1), micro=iron_micro)

    # Nó da corda na argola: uma volta grossa em torno do arame
    ex = H @ Vector((-EYE_R, 0, 0))
    knot = [(ex.x + 0.004, ex.y + 0.006, 0.003), (ex.x - 0.001, ex.y + 0.0065, 0.000),
            (ex.x - 0.006, ex.y + 0.001, -0.002), (ex.x - 0.003, ex.y - 0.004, -0.003), (ex.x + 0.004, ex.y - 0.002, -0.004)]
    it.tube(knot, [ROPE_R * 1.1] * 5, rope_painter(0.04), cols=6, rows=8, cells=(1, 1), micro=rope_micro(0.04),
            caps=0.0015)

    return it


mid = H @ Vector((SHANK * 0.55, 0, 0))
finish(build(), grip=tuple(mid), icon=dict(az=-60, el=32), budget=2500)
