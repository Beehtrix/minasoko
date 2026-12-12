"""
Chave do templo: chave japonesa antiga de ferro (do tipo warikagi), de uns 20 cm. Uma haste comprida e
redonda, com dois anéis de reforço; numa ponta a argola, chata, com um cordão vermelho desbotado
amarrado; na outra a haste dobra em esquadro e tem três dentes que voltam para trás, como um pente. O
ferro é escuro, comido de ferrugem, e o limo verde do templo afundado ficou nas dobras e por baixo.

No chão fica deitada ao longo de x, com a argola à esquerda; na mão da Nagi é segurada pela argola; no
ícone aparece vista de cima, na diagonal, com a argola embaixo e os dentes no alto.

Rodar:  npm run assets:build -- item-temple-key
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402

DX = 0.029          # desloca tudo para a caixa ficar centrada em x
DZ = -0.0045        # e em z
RS = 0.0050         # raio da haste
RING_R = 0.0190     # raio da argola (até o meio do arame)
RING_A = 0.0045     # raio do arame da argola
XR = -0.088 + DX    # centro da argola
X0 = XR + RING_R    # onde a haste sai da argola
X1 = 0.082 + DX     # onde a haste dobra
ARM = 0.030         # comprimento do braço dobrado (ao longo de +z)
Y = RS              # a haste encosta no chão

IRON = srgb('#34302d')
IRON_DARK = srgb('#1d1b1a')
RUST = srgb('#5c3a26')
RUST_LIGHT = srgb('#8a5230')
MOSS = srgb('#4a5e34')
MOSS_LIGHT = srgb('#6a8046')
CORD = srgb('#7a3a30')
CORD_FADED = srgb('#9c6e60')


# ---------------------------------------------------------------- pintura


def crevices(P):
    """Onde o limo se junta: na emenda da argola, rente aos anéis de reforço, na dobra e na raiz dos dentes."""
    x, z = P[..., 0], P[..., 2]
    m = np.zeros_like(x)
    for cx, cz, r in ((X0, DZ, 0.006), (X0 + 0.009, DZ, 0.008), (X1 - 0.016, DZ, 0.007), (X1 + 0.003, DZ + 0.004, 0.008),
                      (X1 + 0.004, DZ + 0.020, 0.010)):
        m = np.maximum(m, np.exp(-((x - cx) ** 2 + (z - cz) ** 2) / (r * r)))
    return m


def iron(U, V, P):
    """Ferro velho: escuro, tomado de ferrugem fosca, com o limo verde do templo afundado nas dobras."""
    col = shade(IRON, 0.92 + 0.14 * fbm3(P, 300, 3, seed=1))
    pits = smoothstep(0.25, 0.6, noise3(P, 1400, seed=2))
    col = mix(col, IRON_DARK, pits * 0.5)
    # ferrugem: um véu castanho quase por toda parte e pontos laranja onde ela ainda cresce
    veil = smoothstep(-0.4, 0.5, fbm3(P, 70, 4, seed=3))
    col = mix(col, RUST, veil * 0.45)
    spots = smoothstep(0.35, 0.65, fbm3(P, 260, 3, seed=4))
    col = mix(col, RUST_LIGHT, spots * 0.6)
    # limo: nas dobras, por baixo (onde ficou na lama) e em manchas macias por cima
    low = 1 - smoothstep(0.001, Y * 1.5, P[..., 1])
    patch = smoothstep(-0.08, 0.5, fbm3(P, 45, 4, seed=5))
    moss = np.clip(crevices(P) * 1.2 + low * 0.7 + patch * 0.75, 0, 1)
    moss = moss * smoothstep(-0.6, 0.3, noise3(P, 600, seed=6))     # o limo fica felpudo, não chapado
    moss_col = mix(MOSS, MOSS_LIGHT, smoothstep(0.0, 0.8, noise3(P, 900, seed=7)))
    return mix(col, moss_col, moss * 0.85)


def iron_micro(U, V, P):
    crust = 0.00025 * smoothstep(0.35, 0.65, fbm3(P, 260, 3, seed=4)) + 0.0001 * noise3(P, 900, seed=8)
    pits = -0.00015 * smoothstep(0.25, 0.6, noise3(P, 1400, seed=2))
    moss = 0.0002 * smoothstep(0.05, 0.55, fbm3(P, 45, 4, seed=5)) + 0.0002 * crevices(P)
    return crust + pits + moss


def paint_cord(U, V, P):
    """Cordão de seda trançado, vermelho que a água desbotou (mais claro em cima, sujo embaixo)."""
    twist = np.mod(U * 3 + V * 34, 1.0)
    k = 0.72 + 0.38 * np.sin(twist * np.pi)
    col = mix(CORD, CORD_FADED, smoothstep(-0.2, 0.6, fbm3(P, 120, 3, seed=11)) * 0.7)
    col = col * k[..., None]
    low = 1 - smoothstep(0.0, 0.004, P[..., 1])
    return mix(col, MOSS * 0.8, low * 0.45)


def cord_micro(U, V, P):
    return 0.0003 * np.sin(np.mod(U * 3 + V * 34, 1.0) * np.pi)


# ---------------------------------------------------------------- malha


def torus_profile(R, a, cy, n=12):
    """Perfil (raio, altura) de um toro deitado: o círculo do arame, dado uma volta."""
    out = []
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        out.append((R - a * math.cos(t), cy - a * math.sin(t)))
    return out


def build():
    it = Item('temple-key', tex=512, grid=4)

    # Haste: um pouco mais grossa perto da argola, afinando até a dobra
    xs = np.linspace(X0 - 0.002, X1, 9)
    rs = [RS * (1.08 - 0.12 * i / 8) for i in range(9)]
    it.tube([(x, Y, DZ) for x in xs], rs, iron, cols=10, rows=8, cells=(4, 1), micro=iron_micro, caps=False)

    # Argola chata, deitada
    it.lathe(torus_profile(RING_R, RING_A, RING_A, 12), iron, cols=16, rows=12, cells=(2, 1), center=(XR, DZ),
             axis='y', cap_start=False, cap_end=False, micro=iron_micro)

    # Anéis de reforço: na saída da argola e antes da dobra
    for xc, w, rr in ((X0 + 0.009, 0.007, RS * 1.55), (X1 - 0.016, 0.006, RS * 1.45)):
        prof = [(RS * 0.95, xc - w / 2), (rr * 0.9, xc - w / 2 + 0.0008), (rr, xc - w / 4), (rr, xc + w / 4),
                (rr * 0.9, xc + w / 2 - 0.0008), (RS * 0.95, xc + w / 2)]
        it.lathe(prof, iron, cols=10, rows=5, cells=(1, 1), center=(Y, DZ), axis='x', cap_start=False, cap_end=False,
                 micro=iron_micro)

    # Dobra em esquadro e o braço chato, ao longo de +z
    bend = [(X1 - 0.004, Y, DZ), (X1 + 0.001, Y, DZ + 0.001), (X1 + 0.004, Y, DZ + 0.005),
            (X1 + 0.004, Y * 0.85, DZ + ARM * 0.5), (X1 + 0.004, Y * 0.8, DZ + ARM)]
    it.tube(bend, [RS * 0.92, RS * 0.95, 0.0034, 0.0034, 0.0032], iron, cols=10, rows=8, cells=(1, 1),
            flat=[RS * 0.92, RS * 0.9, 0.0024, 0.0024, 0.0023], ref=(0, 1, 0), micro=iron_micro, caps=0.0012)

    # Três dentes que voltam para trás (-x), com a ponta dobrada para baixo
    for k, zt in enumerate((0.011, 0.020, ARM - 0.0015)):
        L = (0.013, 0.010, 0.015)[k]
        pts = [(X1 + 0.004, Y * 0.82, DZ + zt), (X1 - L * 0.5, Y * 0.82, DZ + zt), (X1 - L, Y * 0.78, DZ + zt)]
        it.tube(pts, [0.0021, 0.0020, 0.0018], iron, cols=6, rows=3, cells=(1, 1), flat=[0.0021, 0.0020, 0.0019],
                ref=(0, 1, 0), micro=iron_micro, caps=0.001)

    # Cordão: dá uma volta no arame do lado de fora da argola e solta duas pontas no chão
    cr = 0.0021
    xk = XR - RING_R
    knot = [(xk + 0.004, RING_A + 0.0032, DZ - 0.004), (xk, RING_A + 0.0042, DZ - 0.002),
            (xk - 0.0045, RING_A + 0.001, DZ), (xk - 0.004, RING_A - 0.0035, DZ + 0.002),
            (xk + 0.0045, RING_A - 0.0005, DZ + 0.004)]
    it.tube(knot, [cr * 1.2] * 5, paint_cord, cols=7, rows=8, cells=(1, 1), micro=cord_micro, caps=0.001)
    g = cr * 0.95
    tails = [
        [(xk - 0.003, RING_A + 0.002, DZ - 0.001), (xk - 0.011, g + 0.0015, DZ - 0.004), (xk - 0.020, g, DZ - 0.006),
         (xk - 0.029, g, DZ - 0.011), (xk - 0.035, g, DZ - 0.018)],
        [(xk - 0.003, RING_A + 0.001, DZ + 0.002), (xk - 0.011, g + 0.0012, DZ + 0.003), (xk - 0.021, g, DZ + 0.001),
         (xk - 0.031, g, DZ - 0.004), (xk - 0.039, g, DZ - 0.007)],
    ]
    for i, pts in enumerate(tails):
        it.tube(pts, [cr] * (len(pts) - 1) + [cr * 1.2], paint_cord, cols=6, rows=len(pts) * 3,
                cells=(1, 1) if i else (2, 1), micro=cord_micro, ref=(0, 1, 0), caps=0.0015)
    return it


finish(build(), grip=(XR, RING_A, DZ), icon=dict(az=8, el=18, rot=(90, 0, 38)), budget=2500)
