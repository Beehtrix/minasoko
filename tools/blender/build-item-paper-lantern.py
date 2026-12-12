"""
Lanterna de papel (chōchin de mão): uns 20 cm de altura e 11 de diâmetro. O papel de washi, creme e
quente, fica esticado sobre costelas de bambu, que aparecem como anéis em relevo (o papel cede um
pouco entre uma e outra). A tampa e o fundo são aros de madeira laqueada de preto, gastos na
quina; em cima, uma alça de arame em arco. Na frente, um mon (brasão) de três vírgulas (mitsudomoe)
pintado em vermelho.

No jogo: em pé no chão; na mão, a Nagi a segura pela alça (à noite o papel brilha por dentro).

Rodar:  npm run assets:build -- item-paper-lantern
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

BODY_LO, BODY_HI = 0.015, 0.166   # onde o papel começa e acaba (escondido dentro dos aros)
R_END, R_MID = 0.034, 0.055       # raio do papel nas pontas e no meio
RIBS = 13                         # vãos entre costelas
SAG = 0.0013                      # quanto o papel cede entre duas costelas
CAP_R = 0.0368                    # raio dos aros de madeira
TOP_Y = 0.179                     # topo da tampa
ARC_TOP = 0.207                   # topo da alça
MON_Y = 0.092                     # centro do mon
MON_R = 0.024                     # raio do mon

PAPER = srgb('#f0e0bb')
PAPER_WARM = srgb('#e2c48e')
PAPER_STAIN = srgb('#c9a66c')
RIB = srgb('#b8976a')
RED = srgb('#a8281d')
RED_DARK = srgb('#7c1a13')
LACQUER = srgb('#1d1714')
LACQUER_WORN = srgb('#5c3b22')
SOOT = srgb('#0e0b0a')
IRON = srgb('#2e2b28')
IRON_RUST = srgb('#5a3a26')


def shape(y):
    """Raio do papel na altura y (barril de pontas estreitas)."""
    t = np.clip((y - BODY_LO) / (BODY_HI - BODY_LO), 0, 1)
    return R_END + (R_MID - R_END) * np.sin(np.pi * t) ** 0.62


RIB_YS = [BODY_LO + (BODY_HI - BODY_LO) * i / RIBS for i in range(RIBS + 1)]


def rib_dist(y):
    """Distância (m) até a costela mais próxima."""
    return np.min(np.abs(np.asarray(y)[..., None] - np.array(RIB_YS)), axis=-1)


# ---------------------------------------------------------------- pintura


def tomoe(a, b):
    """Mitsudomoe: três vírgulas girando, mais um aro fino em volta. Máscara 0 a 1 em (a, b), metros."""
    rho = np.hypot(a, b) / MON_R
    th = np.arctan2(b, a)
    out = np.zeros_like(rho)
    aa = 0.022   # meia largura da borda (antisserrilhado), em frações do raio
    span = math.radians(150)
    for k in range(3):
        tk = math.radians(90 + 120 * k)
        # cabeça: um disco
        hx, hy = 0.40 * math.cos(tk), 0.40 * math.sin(tk)
        d = np.hypot(np.cos(th) * rho - hx, np.sin(th) * rho - hy)
        out = np.maximum(out, 1 - smoothstep(0.27 - aa, 0.27 + aa, d))
        # cauda: nasce do lado de fora da cabeça e corre em volta, no sentido horário, afinando
        t = np.mod(tk - th, 2 * np.pi) / span
        inside = (t >= 0) & (t <= 1)
        tc = np.clip(t, 0, 1)
        outer = 0.67 + 0.22 * np.sin(tc * np.pi / 2)
        inner = 0.40 + (outer - 0.40) * tc ** 0.7
        band = smoothstep(inner - aa, inner + aa, rho) * (1 - smoothstep(outer - aa, outer + aa, rho))
        out = np.maximum(out, band * inside)
    ring = smoothstep(0.97, 1.0, rho) * (1 - smoothstep(1.08, 1.11, rho))
    return np.maximum(out, ring)


def paint_paper(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    fiber = fbm3(P, 500, 3, seed=1)
    long = noise3(P * np.array([2.5, 0.6, 2.5]), 220, seed=2)
    col = mix(PAPER, PAPER_WARM, smoothstep(-0.2, 0.6, fbm3(P, 25, 3, seed=3)) * 0.45)
    col = col * (1.0 + 0.05 * fiber + 0.03 * long)[..., None]
    # Fumaça e mão: o papel amarela perto dos aros
    ends = 1 - smoothstep(0.0, 0.03, np.minimum(y - BODY_LO, BODY_HI - y))
    col = mix(col, PAPER_STAIN, ends * 0.4)
    stain = smoothstep(0.35, 0.65, fbm3(P, 45, 3, seed=6))
    col = mix(col, PAPER_WARM, stain * 0.4)
    # As costelas aparecem por trás do papel como linhas mais escuras
    rib = 1 - smoothstep(0.0003, 0.0011, rib_dist(y))
    col = mix(col, RIB, rib * 0.55)
    # O mon, de frente (z+): coordenadas na superfície (arco e altura)
    a = np.arctan2(x, z) * shape(y)
    b = y - MON_Y
    wobble = 0.0004 * fbm3(P, 300, 2, seed=8)   # pincelada, borda irregular
    m = tomoe(a + wobble, b - wobble) * (z > 0)
    ink = mix(RED, RED_DARK, smoothstep(-0.2, 0.6, fiber) * 0.5)
    col = mix(col, ink, m * (1 - rib * 0.35))
    return col


def micro_paper(U, V, P):
    y = P[..., 1]
    ridge = np.exp(-(rib_dist(y) / 0.0009) ** 2)
    return 0.0005 * ridge + 0.00012 * fbm3(P, 500, 2, seed=1)


def paint_lacquer(U, V, P):
    col = mix(LACQUER, LACQUER * 1.6, smoothstep(-0.3, 0.7, fbm3(P, 120, 3, seed=11)) * 0.5)
    # Gasto: a laca sai nas quinas de cima e de baixo dos aros
    y = P[..., 1]
    r = np.hypot(P[..., 0], P[..., 2])
    edge = smoothstep(CAP_R - 0.003, CAP_R - 0.0008, r)
    wear = smoothstep(0.1, 0.5, fbm3(P, 260, 3, seed=12) + 0.4 * edge - 0.25)
    rim = np.where(y < 0.09, 1 - smoothstep(0.0015, 0.004, np.abs(y - 0.0)) + 1 - smoothstep(0.001, 0.003, np.abs(y - 0.0155)),
                   1 - smoothstep(0.001, 0.003, np.abs(y - TOP_Y)) + 1 - smoothstep(0.001, 0.003, np.abs(y - 0.1625)))
    col = mix(col, LACQUER_WORN, wear * np.clip(rim, 0, 1) * edge * 0.85)
    soot = (1 - smoothstep(0.0175, 0.0188, r)) * (y > 0.09)
    return mix(col, SOOT, soot)


def micro_lacquer(U, V, P):
    return 0.0001 * fbm3(P, 260, 2, seed=12)


def paint_iron(U, V, P):
    return mix(IRON, IRON_RUST, smoothstep(0.1, 0.6, fbm3(P, 400, 3, seed=20)) * 0.6)


# ---------------------------------------------------------------- montagem


def build():
    it = Item('paper-lantern', tex=512, grid=8)

    # Papel: um anel de controle em cada costela e no meio de cada vão (o papel cede ali)
    profile = []
    for i in range(RIBS * 2 + 1):
        y = BODY_LO + (BODY_HI - BODY_LO) * i / (RIBS * 2)
        r = float(shape(y)) - (SAG * float(shape(y)) / R_MID if i % 2 else 0.0)
        profile.append((r, y))
    paper = it.lathe(profile, paint_paper, cols=24, rows=len(profile) - 1, cells=(8, 6), micro=micro_paper,
                     cap_start=False, cap_end=False)
    # As fileiras da malha caem bem em cima das costelas e dos vãos (silhueta em anéis)
    paper.v_rows = paper.ts.copy()
    paper._grid = None

    # Fundo: aro de madeira com a face de baixo plana
    bottom = [(0.0008, 0.0), (0.020, 0.0), (0.0345, 0.0003), (CAP_R, 0.0022), (CAP_R, 0.0135), (0.0350, 0.0158),
              (0.0315, 0.0165)]
    it.lathe(bottom, paint_lacquer, cols=22, rows=8, cells=(4, 1), micro=micro_lacquer, cap_end=False)

    # Tampa: aro de madeira com uma boca larga em cima (por onde sai o calor da vela), fundo de fuligem
    top = [(0.0315, 0.1655), (0.0350, 0.1662), (CAP_R, 0.1685), (CAP_R, TOP_Y - 0.0022), (0.0345, TOP_Y - 0.0002),
           (0.0270, TOP_Y), (0.0195, TOP_Y - 0.0006), (0.0185, TOP_Y - 0.003), (0.0008, TOP_Y - 0.003)]
    it.lathe(top, paint_lacquer, cols=22, rows=10, cells=(4, 1), micro=micro_lacquer, cap_start=False,
             cap_end=False)

    # Alça: arame em arco, preso dos dois lados da tampa
    pts = []
    for i in range(11):
        t = math.pi * i / 10
        pts.append((-0.0315 * math.cos(t), TOP_Y - 0.004 + (ARC_TOP - TOP_Y + 0.002) * math.sin(t), 0.0))
    it.tube(pts, [0.002] * len(pts), paint_iron, cols=6, rows=20, cells=(1, 1), caps=True)
    return it


finish(build(), grip=(0.0, ARC_TOP - 0.002, 0.0), icon=dict(az=12, el=18), budget=2500)
