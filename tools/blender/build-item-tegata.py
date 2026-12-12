"""
Salvo-conduto (tegata): plaquinha de madeira clara de hinoki, 15 x 5 x 1 cm, com o topo arredondado e
um furo perto dele, por onde passa um cordão índigo desbotado amarrado em laço. Na face de cima, uma
coluna de caracteres pintados a pincel em tinta preta (inventados: não são ideogramas reais), uma
coluna menor ao lado e, embaixo, o carimbo vermelho do clã Kurozumi (o brasão do clã, um círculo com
um traço, o mesmo do chapéu dos soldados, dentro de um quadrado).

No chão fica deitada com a face escrita para cima e o laço do cordão solto na frente do topo; na mão
da Nagi é segurada pelo meio; no ícone aparece de frente, na diagonal, com a escrita à mostra.

Rodar:  npm run assets:build -- item-tegata
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402
from lib.textures import band, perlin2  # noqa: E402

L = 0.150          # comprimento (ao longo de x)
W = 0.050          # largura (z)
T = 0.010          # espessura (y)
TOP_R = W / 2      # o topo é um semicírculo da largura da plaquinha
LOOP = 0.028       # quanto o laço do cordão passa da ponta
DX = -LOOP / 2     # desloca tudo para a caixa ficar centrada em x
X_END = DX + L / 2           # ponta arredondada (o "alto" da plaquinha)
X_FOOT = DX - L / 2          # pé reto
HOLE = (X_END - 0.012, 0.0)  # furo do cordão (x, z)
HOLE_R = 0.0032

WOOD = srgb('#d9c6a0')
WOOD_DARK = srgb('#a88a5c')
WOOD_LATE = srgb('#b99d73')
INK = srgb('#17120f')
SEAL = srgb('#a8322a')
CORD = srgb('#43506b')
CORD_DARK = srgb('#272f42')


# ---------------------------------------------------------------- escrita


def _strokes(seed, size, cx, cz, count):
    """
    Uma coluna de `count` caracteres inventados, de cima (x maior) para baixo, cada um com 3 a 6 traços
    de pincel: horizontais, verticais, diagonais e pontos. Devolve segmentos (x0, z0, x1, z1, largura).
    Na plaquinha, "para baixo" na leitura é -x e "para a direita" é +z.
    """
    rng = np.random.default_rng(seed)
    out = []
    step = size * 1.12
    for i in range(count):
        ax = cx - i * step       # centro do caractere (ao longo do comprimento)
        s = size / 2
        w = size * 0.085
        n_h = rng.integers(1, 4)
        # traços horizontais (atravessam a largura), em alturas diferentes
        for k in range(n_h):
            a = ax + s * (0.75 - 1.5 * (k + rng.uniform(0.2, 0.8)) / n_h)
            half = s * rng.uniform(0.45, 0.9)
            off = rng.uniform(-0.15, 0.15) * s
            slope = rng.uniform(0.0, 0.10) * s
            out.append((a + slope, cz + off - half, a - slope, cz + off + half, w))
        # um ou dois verticais
        for k in range(rng.integers(1, 3)):
            b = cz + rng.uniform(-0.5, 0.5) * s
            top = ax + s * rng.uniform(0.55, 0.9)
            bot = ax - s * rng.uniform(0.4, 0.9)
            out.append((top, b, bot, b + rng.uniform(-0.06, 0.06) * s, w * 1.05))
        # diagonais (as "pernas" que caem para os lados)
        for k in range(rng.integers(0, 3)):
            side = rng.choice([-1, 1])
            a0 = ax + rng.uniform(-0.2, 0.3) * s
            out.append((a0, cz + rng.uniform(-0.1, 0.1) * s, a0 - s * rng.uniform(0.5, 0.8),
                        cz + side * s * rng.uniform(0.5, 0.85), w * 0.95))
        # pontos
        for k in range(rng.integers(0, 3)):
            a0 = ax + rng.uniform(-0.7, 0.7) * s
            b0 = cz + rng.uniform(-0.7, 0.7) * s
            out.append((a0 + 0.10 * s, b0 - 0.06 * s, a0 - 0.10 * s, b0 + 0.06 * s, w * 1.15))
    return out


STROKES = (_strokes(7, 0.0165, X_END - 0.034, 0.0035, 5)
           + _strokes(19, 0.0095, X_END - 0.040, -0.0150, 5))
SEAL_C = (X_FOOT + 0.018, 0.0105)   # carimbo, embaixo, à direita da coluna principal
SEAL_S = 0.0095                      # meio lado do quadrado do carimbo


def ink_mask(x, z):
    """Tinta dos traços: cada traço engrossa no começo (o pincel encosta) e afina no fim."""
    m = np.zeros_like(x)
    for x0, z0, x1, z1, w in STROKES:
        dx, dz = x1 - x0, z1 - z0
        ll = max(dx * dx + dz * dz, 1e-12)
        t = np.clip(((x - x0) * dx + (z - z0) * dz) / ll, 0.0, 1.0)
        d = np.hypot(x - (x0 + t * dx), z - (z0 + t * dz))
        width = w * (1.15 - 0.55 * t ** 1.5)
        m = np.maximum(m, 1 - smoothstep(width * 0.8, width * 1.15, d))
    return m


def seal_mask(x, z):
    """Carimbo: moldura quadrada e, dentro, o brasão Kurozumi (círculo com um traço no meio)."""
    u, v = (x - SEAL_C[0]) / SEAL_S, (z - SEAL_C[1]) / SEAL_S
    box = np.maximum(np.abs(u), np.abs(v))
    frame = band(box, 0.90, 0.09, 0.03)
    r = np.hypot(u, v)
    ring_ = band(r, 0.56, 0.12, 0.04)
    bar = band(u, 0.0, 0.11, 0.04) * (np.abs(v) < 0.42)
    return np.clip(frame + ring_ + bar, 0, 1)


# ---------------------------------------------------------------- pintura


def wood(P):
    """Madeira clara de veio reto ao longo do comprimento (o veio também aparece nas bordas)."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    warp = 0.0035 * fbm3(P, 60, 2, seed=4)
    g = perlin2(x * 18, (z + 0.8 * y + warp) * 420, seed=5)
    lines = smoothstep(0.15, 0.55, np.abs(g))
    col = mix(WOOD, WOOD_LATE, lines * 0.55)
    col = col * (0.95 + 0.06 * fbm3(P, 90, 3, seed=6))[..., None]
    # beiradas mais escuras (mão, poeira) e manchas de uso
    edge = np.maximum(smoothstep(0.016, 0.0245, np.abs(z - 0.0)), smoothstep(X_END - 0.030, X_END, x))
    col = mix(col, WOOD_DARK, edge * 0.30 + 0.25 * smoothstep(0.35, 0.8, fbm3(P, 35, 3, seed=8)))
    return col


def plank_micro(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    g = perlin2(x * 18, (z + 0.8 * y) * 420, seed=5)
    h = 0.00008 * smoothstep(0.15, 0.55, np.abs(g))
    top = smoothstep(T * 0.85, T * 0.97, y)
    h = h + 0.00010 * ink_mask(x, z) * top                               # a tinta fica um pouco por cima
    h = h - 0.00012 * seal_mask(x, z) * top
    hole = 1 - smoothstep(HOLE_R * 0.9, HOLE_R * 1.3, np.hypot(x - HOLE[0], z - HOLE[1]))
    return h - 0.0008 * hole


def paint_plank(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    col = wood(P)
    top = smoothstep(T * 0.85, T * 0.97, y)
    # tinta: preta, com o pincel falhando aqui e ali (fibra seca)
    dry = smoothstep(0.25, 0.75, perlin2(x * 900, z * 60, seed=12))
    ink = ink_mask(x, z) * top * (1 - 0.35 * dry)
    col = mix(col, INK, ink * 0.94)
    # carimbo vermelho, desbotado e falhado
    worn = smoothstep(0.30, 0.65, fbm3(P, 900, 2, seed=13))
    seal = seal_mask(x, z) * top * (1 - 0.45 * worn)
    col = mix(col, SEAL, seal * 0.9)
    # o furo (nas duas faces) e uma sombra de mão em volta dele
    r = np.hypot(x - HOLE[0], z - HOLE[1])
    col = mix(col, WOOD_DARK * 0.8, (1 - smoothstep(HOLE_R * 1.2, HOLE_R * 2.4, r)) * 0.5)
    col = mix(col, srgb('#1c140d'), 1 - smoothstep(HOLE_R * 0.85, HOLE_R * 1.05, r))
    return col


def paint_cord(U, V, P):
    """Cordão trançado: listras torcidas, mais escuro nos sulcos."""
    twist = np.mod(U * 3 + V * 38, 1.0)
    k = 0.75 + 0.35 * np.sin(twist * np.pi)
    col = shade(CORD, k * (0.95 + 0.08 * noise3(P, 700, seed=21)))
    return mix(col, CORD_DARK, 1 - smoothstep(0.0, 0.25, np.sin(twist * np.pi)))


def cord_micro(U, V, P):
    twist = np.mod(U * 3 + V * 38, 1.0)
    return 0.00035 * np.sin(twist * np.pi)


# ---------------------------------------------------------------- malha


def plank_profile():
    """Seções ao longo de x: (meia largura, meia espessura, x). Pé reto e topo redondo."""
    out = [
        (0.0006, 0.0004, X_FOOT),
        (W / 2 - 0.0012, T / 2 - 0.0008, X_FOOT),
        (W / 2, T / 2, X_FOOT + 0.0010),
        (W / 2, T / 2, X_FOOT + 0.045),
        (W / 2, T / 2, X_END - TOP_R - 0.020),
        (W / 2, T / 2, X_END - TOP_R),
    ]
    for a in (18, 34, 48, 60, 70, 78, 84):
        t = math.radians(a)
        out.append((TOP_R * math.cos(t), T / 2, X_END - TOP_R + TOP_R * math.sin(t)))
    out.append((0.0012, T / 2 - 0.0006, X_END - 0.0001))
    return out


PROFILE = plank_profile()


def arc_vs(profile):
    """O parâmetro v de cada seção, do mesmo jeito que Item.lathe calcula (para as fileiras caírem nelas)."""
    arc = [0.0]
    for a, b in zip(profile, profile[1:]):
        arc.append(arc[-1] + max(math.hypot(b[2] - a[2], b[0] - a[0]), 1e-6))
    return np.array(arc) / arc[-1]


VS = arc_vs(PROFILE)
RC = 0.0016   # raio das quinas da plaquinha


def rrect(t, hw, hh, rc):
    """
    Contorno de um retângulo de quinas redondas (meia largura hw, meia altura hh, raio rc) no parâmetro
    t (0 a 1) de comprimento de arco, saindo do meio de cima para o lado +largura. Devolve (a, b): a ao
    longo da largura, b da altura.
    """
    rc = np.minimum(rc, np.minimum(hw, hh) * 0.95)
    e1, e2, e3 = hw - rc, np.pi / 2 * rc, hh - rc   # meio lado de cima, quina, meio lado
    q = e1 + e2 + e3
    s = np.mod(t, 1.0) * 4 * q
    k = np.clip(np.floor(s / q), 0, 3)
    r = s - k * q
    r = np.where((k == 1) | (k == 3), q - r, r)       # os quadrantes ímpares andam ao contrário
    phi = np.clip((r - e1) / np.maximum(rc, 1e-9), 0, np.pi / 2)
    a = np.where(r < e1, r, np.where(r < e1 + e2, e1 + rc * np.sin(phi), hw))
    b = np.where(r < e1, hh, np.where(r < e1 + e2, e3 + rc * np.cos(phi), hh - rc - (r - e1 - e2)))
    return a * np.where(k >= 2, -1, 1), b * np.where((k == 1) | (k == 2), -1, 1)


def section(U, V):
    """
    Ponto da plaquinha no parâmetro (U, V). As seções do kit são superelipses, cuja textura se espreme
    no meio das faces planas; aqui cada seção vira um retângulo de quinas redondas com o U distribuído
    pelo comprimento do contorno, e a escrita fica com a mesma resolução na face inteira.
    """
    x = np.interp(V, VS, [p[2] for p in PROFILE])
    hw = np.interp(V, VS, [p[0] for p in PROFILE])
    hh = np.interp(V, VS, [p[1] for p in PROFILE])
    a, b = rrect(U - 0.5, hw, hh, RC)
    return np.stack([x, T / 2 + b, a], axis=-1)


def plank_offset(U, V, P):
    return section(U, V) - P


def ucols():
    """Colunas da malha: nas pontas das quinas da parte reta e espalhadas pela face de cima."""
    hw, hh = W / 2, T / 2
    e1, e2, e3 = hw - RC, np.pi / 2 * RC, hh - RC
    q = e1 + e2 + e3
    quarter = [0.0, e1 * 0.34 / q, e1 * 0.68 / q, e1 / q, (e1 + e2 / 2) / q, (e1 + e2) / q]
    fs = []
    for k in range(4):
        for f in quarter:
            fs.append((k + (f if k % 2 == 0 else 1 - f)) / 4)
    us = sorted({round((0.5 + f) % 1.0, 9) for f in fs})
    return np.array(us + [1.0])


def build():
    it = Item('tegata', tex=512, grid=4)
    rows = sorted(set(VS) | {(a + b) / 2 for a, b in zip(VS[2:5], VS[3:6])})
    uc = ucols()
    prof = [(p[0], p[1], p[2]) for p in PROFILE]
    plank = it.lathe(prof, lambda U, V, P: paint_plank(U, V, section(U, V)), cols=len(uc) - 1, cells=(4, 3),
                     center=(T / 2, 0.0), axis='x', linear=True, v_rows=rows, u_warp=lambda t: uc,
                     offset=plank_offset, micro=lambda U, V, P: plank_micro(U, V, section(U, V)))
    assert np.allclose(plank.ts, VS)

    # Cordão: entra pelo furo, passa por cima da ponta e faz um laço solto no chão
    hx, hz = HOLE
    y0 = T + 0.0018
    r = 0.0021
    g = r + 0.0003
    pts = [
        (hx - 0.0005, T - 0.003, hz + 0.0012),
        (hx, y0, hz + 0.0015),
        (hx + 0.008, y0 + 0.0004, hz + 0.0055),
        (X_END + 0.001, T * 0.55, hz + 0.0090),
        (X_END + 0.006, g, hz + 0.0125),
        (X_END + 0.017, g, hz + 0.0165),
        (X_END + 0.026, g, hz + 0.0100),
        (X_END + LOOP - 0.001, g, hz - 0.0010),
        (X_END + 0.024, g, hz - 0.0120),
        (X_END + 0.013, g, hz - 0.0150),
        (X_END + 0.004, g + 0.0005, hz - 0.0110),
        (X_END - 0.002, T * 0.75, hz - 0.0070),
        (hx + 0.006, y0 + 0.0006, hz - 0.0035),
        (hx + 0.0005, y0 + 0.0008, hz - 0.0010),
        (hx - 0.0008, T - 0.003, hz - 0.0008),
    ]
    it.tube(pts, [r] * len(pts), paint_cord, cols=7, rows=36, cells=(2, 1), ref=(0, 1, 0), micro=cord_micro)
    return it


finish(build(), grip=(DX, T / 2, 0.0), icon=dict(az=10, el=12, rot=(90, 0, 58)))
