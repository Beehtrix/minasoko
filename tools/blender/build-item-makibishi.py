"""
Makibishi: três estrepes de ferro forjado, cada um com quatro pontas cônicas de seção meio quadrada,
abertas em tetraedro (uns 3 cm de ponta a ponta): seja como for que caia, uma ponta fica para cima.
Dois estão no chão, apoiados em três pontas; o terceiro caiu meio por cima deles, torto. Ferro escuro
com ferrugem nas juntas e as pontas um pouco mais claras, gastas da lima.
A mão segura o estrepe da esquerda, pelo nó do meio.

Rodar:  npm run assets:build -- item-makibishi
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

L = 0.017            # do nó até a ponta
R0 = 0.0034          # raio da ponta junto do nó
KNOT = 0.0040        # raio do nó do meio

IRON = srgb('#524d46')
IRON_DARK = srgb('#28262a')
IRON_TIP = srgb('#8d8a82')
RUST = srgb('#8a4c26')
RUST_DARK = srgb('#4a2b1a')

# Direções do tetraedro com uma ponta para cima (as outras três tocam o chão)
DOWN = -1.0 / 3.0
SIDE = math.sqrt(8.0) / 3.0
TETRA = [Vector((0.0, 1.0, 0.0))] + [Vector((SIDE * math.cos(a), DOWN, SIDE * math.sin(a)))
                                     for a in (math.radians(90), math.radians(210), math.radians(330))]


def iron_paint(center):
    """Ferro do estrepe com centro `center`: ferrugem mais forte junto do nó, pontas gastas e claras."""
    c = np.asarray(center)

    def paint(U, V, P):
        d = np.linalg.norm(P - c, axis=-1) / L
        col = mix(IRON_DARK, IRON, 0.55 + 0.45 * fbm3(P, 220, 3, seed=1))
        col = col * (0.92 + 0.1 * noise3(P, 900, seed=2))[..., None]
        # Ferrugem: manchas pelo corpo e mais forte na junta das pontas
        spots = smoothstep(0.15, 0.55, fbm3(P, 260, 3, seed=5))
        joint = 1 - smoothstep(0.25, 0.55, d)
        rust_amt = np.clip(spots * 0.7 + joint * 0.55 * (0.6 + 0.4 * noise3(P, 700, seed=7)), 0, 1)
        rust = mix(RUST_DARK, RUST, 0.5 + 0.5 * noise3(P, 1200, seed=8))
        col = mix(col, rust, rust_amt * 0.85)
        # Pontas limadas, mais claras
        tip = smoothstep(0.72, 0.95, d)
        return mix(col, IRON_TIP, tip * 0.75)

    return paint


def iron_micro(U, V, P):
    return 0.00007 * fbm3(P, 500, 2, seed=3)


def spikes(center, rot):
    """As quatro pontas de um estrepe: (início, fim, raio no início, raio no fim)."""
    m = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()
    c = Vector(center)
    return [(c, c + (m @ d).normalized() * L, R0, R0 * 0.06) for d in TETRA]


def caltrop(it, center, rot):
    """Um estrepe: o nó e as quatro pontas, giradas por `rot` (graus, x y z) em volta de `center`."""
    c = Vector(center)
    paint = iron_paint(center)
    knot = [(KNOT * 0.05, -KNOT), (KNOT * 0.75, -KNOT * 0.7), (KNOT, 0.0), (KNOT * 0.75, KNOT * 0.7),
            (KNOT * 0.05, KNOT)]
    it.lathe([(r, c.y + h) for r, h in knot], paint, cols=8, rows=4, center=(c.x, c.z), micro=iron_micro)
    for _, tip, _, _ in spikes(center, rot):
        d = (tip - c).normalized()
        pts = [c + d * (KNOT * 0.3), c + d * (L * 0.45), c + d * (L * 0.82), tip]
        ref = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
        # Seção meio quadrada (forjada) que vai virando redonda na ponta
        s = it.tube([tuple(p) for p in pts], [R0, R0 * 0.62, R0 * 0.26, R0 * 0.06], paint, cols=6, rows=6,
                    ref=tuple(ref), caps=0.0004, micro=iron_micro)
        s.params[:, 3] = [0.7, 0.75, 0.9, 1.0]        # power por anel (o tubo do kit não recebe power)


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.dot(ab)))
    return (p - (a + ab * t)).length, t


def rest_height(x, z, rot, others, step=0.0005):
    """
    Altura do nó para o estrepe cair em (x, z) com a rotação `rot`: desce até a primeira ponta encostar
    nas pontas dos `others` (lista de segmentos) ou no chão. Devolve (altura, altura se caísse no chão).
    """
    m = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()
    floor = -min((m @ d).y for d in TETRA) * L
    y = floor + 0.04
    while y > floor:
        for a, b, ra, rb in spikes((x, y - step, z), rot):
            for k in range(7):
                f = k / 6
                p = a + (b - a) * f
                r = ra + (rb - ra) * f
                for oa, ob, ora, orb in others:
                    dist, t = _seg_dist(p, oa, ob)
                    if dist < r + (ora + (orb - ora) * t) * 0.85:
                        return y, floor
        y -= step
    return floor, floor


def lean_on(others, near):
    """
    Procura onde e como o terceiro estrepe cai para ficar meio por cima dos outros: apoiado nas pontas
    deles, pouco acima do chão (não equilibrado na ponta de cima), perto de `near` (x, z).
    """
    best = None
    for rx in (25, 40, 55):
        for rz in (20, 45, 70):
            rot = (rx, 20, rz)
            for dx in (-0.006, -0.003, 0.0, 0.003, 0.006):
                for dz in (-0.004, 0.0, 0.004, 0.008):
                    x, z = near[0] + dx, near[1] + dz
                    y, floor = rest_height(x, z, rot, others, step=0.001)
                    lift = y - floor
                    if 0.003 <= lift <= 0.008:
                        score = abs(lift - 0.0055) + 0.2 * math.hypot(dx, dz)
                        if best is None or score < best[0]:
                            best = (score, (x, z), rot)
    _, (x, z), rot = best
    y, _ = rest_height(x, z, rot, others)
    return (x, y, z), rot


A = ((-0.0132, -DOWN * L, -0.0003), (0, 12, 0))
B = ((0.0168, -DOWN * L, -0.0023), (0, 47, 0))


def build():
    it = Item('makibishi', tex=512, grid=4)
    caltrop(it, *A)
    caltrop(it, *B)
    # O terceiro, caído meio por cima dos dois, apoiado nas pontas deles
    center, rot = lean_on(spikes(*A) + spikes(*B), near=(-0.0012, 0.0067))
    print('makibishi: terceiro estrepe em', tuple(round(c, 4) for c in center), 'girado', rot)
    caltrop(it, center, rot)
    return it


finish(build(), grip=A[0], icon=dict(az=-30, el=30), budget=1500)
