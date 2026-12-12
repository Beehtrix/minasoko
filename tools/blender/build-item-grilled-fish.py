"""
Peixe assado: um ayu no shioyaki, peixe de rio de uns 18 cm atravessado por um espeto de bambu de
28 cm. O espeto é reto e o corpo ondula em S em volta dele (odori-gushi: o peixe parece nadar), com o
espeto entrando pela boca, aparecendo um pouco no flanco e saindo pela raiz da cauda. Pele dourada,
dorso oliva tostado, barriga clara, a mancha amarela atrás das guelras, bolhas e marcas de brasa, o
olho branco de cozido e o sal grosso crostado na cauda e nas nadadeiras (o keshō-jio, que impede que
queimem). O espeto é de bambu claro, chamuscado perto do peixe.

No jogo: deitado ao longo de x (cabeça para +x), em pé sobre a barriga, girando devagar; na mão, a
Nagi segura pela ponta de baixo do espeto, como quem tira o peixe da beira da fogueira.

Rodar:  npm run assets:build -- item-grilled-fish
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402

SHIFT = 0.010      # o peixe é desenhado com o focinho em x = 0,114; tudo anda isto para centrar o espeto
SNOUT = 0.114
CY = 0.0195        # altura do eixo (do espeto): a barriga encosta no chão
WAVE = 0.0065      # amplitude do S
LAMBDA = 0.150     # comprimento da onda do S

SKEWER_X = (-0.140, 0.140)
SKEWER_R = 0.0022

BACK = srgb('#4a4326')
FLANK = srgb('#b88d48')
BELLY = srgb('#e2c88f')
YELLOW = srgb('#d9a83a')
CHAR = srgb('#2e2116')
SCORCH = srgb('#7a4f26')
SALT = srgb('#eeebe2')
SALT_SHADOW = srgb('#c9c4b6')
FIN = srgb('#8a6c45')
EYE = srgb('#e8e2d2')
PUPIL = srgb('#3a3530')
BAMBOO = srgb('#cdb47e')
BAMBOO_DARK = srgb('#8d7346')

# Corpo (meia largura, meia altura, x no desenho do peixe), da raiz da cauda ao focinho
BODY = [
    (0.0010, 0.0020, -0.0420),
    (0.0030, 0.0055, -0.0360),
    (0.0040, 0.0075, -0.0250),
    (0.0062, 0.0120, -0.0050),
    (0.0085, 0.0165, 0.0200),
    (0.0098, 0.0185, 0.0450),
    (0.0095, 0.0172, 0.0700),
    (0.0085, 0.0142, 0.0880),
    (0.0066, 0.0098, 0.1000),
    (0.0042, 0.0060, 0.1080),
    (0.0019, 0.0030, 0.1125),
    (0.0005, 0.0008, SNOUT),
]
BX = np.array([b[2] for b in BODY])
BH = np.array([b[1] for b in BODY])


def fx(P):
    """x no desenho do peixe."""
    return P[..., 0] - SHIFT


def wave_z(x):
    """Desvio em z do corpo em cada x do desenho: zero na boca, ondulando até a cauda."""
    grow = 1.0 + 0.5 * np.clip((0.04 - x) / 0.11, 0, 1)
    return WAVE * grow * np.sin(2 * np.pi * (SNOUT - x) / LAMBDA)


def wave(U, V, P):
    out = np.zeros(P.shape)
    out[..., 2] = wave_z(fx(P))
    return out


def height(P):
    """Altura relativa no corpo: -1 na barriga, 0 no meio, 1 no dorso."""
    half = np.interp(fx(P), BX, BH)
    return np.clip((P[..., 1] - CY) / np.maximum(half, 1e-4), -1, 1)


def salt(P, amount):
    """Crosta de sal grosso: 0 a 1, `amount` da área coberta (0 a 1)."""
    n = noise3(P, 900, seed=31) * 0.6 + noise3(P, 2200, seed=32) * 0.4
    return smoothstep(0.55 - amount * 1.2, 0.75 - amount * 1.2, n)


def body_micro(U, V, P):
    blisters = smoothstep(0.35, 0.8, noise3(P, 260, seed=3))
    return 0.00035 * blisters + 0.00025 * salt(P, 0.05) + 0.00008 * fbm3(P, 700, 2, seed=4)


def paint_body(U, V, P):
    x = fx(P)
    h = height(P)
    n = fbm3(P, 120, 3, seed=5)
    # Dorso oliva tostado, flanco dourado, barriga clara
    col = mix(FLANK, BACK, smoothstep(0.15, 0.75, h + 0.15 * n)[..., None])
    col = mix(col, BELLY, smoothstep(-0.2, -0.75, h + 0.12 * n)[..., None])
    col = col * (0.93 + 0.1 * n)[..., None]
    # A mancha amarela do ayu, atrás das guelras
    d = np.hypot((x - 0.072) / 0.012, (h - 0.05) / 0.35)
    col = mix(col, YELLOW, (1 - smoothstep(0.6, 1.0, d))[..., None] * 0.55)
    # Tostado: mais escuro nas pontas finas (cabeça e raiz da cauda) e em bolhas de brasa
    ends = smoothstep(0.090, 0.112, x) + smoothstep(-0.015, -0.040, x)
    col = mix(col, SCORCH, np.clip(ends, 0, 1)[..., None] * 0.55)
    blot = smoothstep(0.1, 0.55, fbm3(P, 80, 3, seed=6))
    col = mix(col, SCORCH, blot[..., None] * 0.65)
    # Marcas de brasa: manchas largas e irregulares, escuras no meio
    burn = smoothstep(0.22, 0.6, fbm3(P, 110, 4, seed=7))
    col = mix(col, CHAR, burn[..., None] * 0.75)
    blister = smoothstep(0.6, 0.9, noise3(P, 260, seed=3)) * smoothstep(0.15, 0.45, fbm3(P, 110, 4, seed=7))
    col = mix(col, CHAR * 0.7, blister[..., None] * 0.35)
    # Tampa da guelra e boca
    gill = np.abs(x - (0.087 + 0.006 * h * h))
    col = mix(col, CHAR, (1 - smoothstep(0.0004, 0.0011, gill))[..., None] * 0.7 * (np.abs(h) < 0.85)[..., None])
    mouth = (1 - smoothstep(0.0003, 0.0009, np.abs(h + 0.05) * 0.008)) * smoothstep(0.105, 0.110, x)
    col = mix(col, CHAR, mouth[..., None] * 0.8)
    # Olho branco de cozido, com a pupila escura
    e = np.hypot(x - 0.1005, P[..., 1] - (CY + 0.0028))
    col = mix(col, CHAR, (1 - smoothstep(0.0030, 0.0036, e))[..., None])
    col = mix(col, EYE, (1 - smoothstep(0.0024, 0.0029, e))[..., None])
    col = mix(col, PUPIL, (1 - smoothstep(0.0009, 0.0013, e))[..., None])
    # Grãos de sal espalhados pelo corpo
    return mix(col, SALT, salt(P, 0.05)[..., None] * 0.9)


def fin_paint(amount):
    """Pintura e relevo de uma nadadeira: raios pelo comprimento, pontas queimadas e a crosta de sal
    (`amount`: quanto da nadadeira o sal cobre)."""

    def micro(U, V, P):
        return 0.0004 * salt(P, amount) + 0.00015 * np.cos(2 * np.pi * U * 9)

    def paint(U, V, P):
        rays = 0.5 + 0.5 * np.cos(2 * np.pi * U * 9)
        col = mix(FIN * 0.7, FIN, rays[..., None])
        col = mix(col, CHAR, smoothstep(0.5, 1.0, V)[..., None] * 0.5)    # as pontas queimam
        s = salt(P, amount) * (0.6 + 0.4 * smoothstep(0.0, 0.5, V))
        crust = mix(SALT_SHADOW, SALT, (0.5 + 0.5 * noise3(P, 1500, seed=33))[..., None])
        return mix(col, crust, s[..., None] * 0.95)

    return paint, micro


def paint_skewer(U, V, P):
    x = P[..., 0]
    col = shade(BAMBOO, 0.9 + 0.12 * fbm3(P, 300, 2, seed=40))
    fibers = noise3(np.stack([x * 30, P[..., 1] * 3000, P[..., 2] * 3000], axis=-1), 1.0, seed=41)
    col = col * (0.95 + 0.06 * fibers)[..., None]
    # Chamuscado perto do peixe e na ponta que sai da boca
    near = smoothstep(-0.070, -0.040, x) * smoothstep(0.140, 0.118, x)
    col = mix(col, BAMBOO_DARK, near[..., None] * 0.6)
    col = mix(col, CHAR, smoothstep(0.124, 0.136, x)[..., None] * 0.8)
    return mix(col, CHAR, (smoothstep(-0.075, -0.050, x) * (1 - smoothstep(-0.050, -0.040, x)))[..., None] * 0.5)


def fin(it, points, radii, salt_amount=0.5, cells=(1, 1), offset=wave, caps=0.0003):
    """Nadadeira: fita fina no plano xy (o espessor vai em z), ondulando com o corpo."""
    pts = [(x + SHIFT, CY + y, z) for x, y, z in points]
    paint, micro = fin_paint(salt_amount)
    return it.tube(pts, radii, paint, cols=6, rows=8, cells=cells, flat=0.0008, ref=(0, 0, 1), caps=caps,
                   micro=micro, offset=offset)


TAIL_X = (-0.0345, -0.0720)   # da raiz à ponta dos lobos (desenho do peixe)
TAIL_R = (0.0028, 0.0065, 0.0110, 0.0150, 0.0172)
NOTCH = 0.0135                # fundo da forquilha


def tail_offset(U, V, P):
    """Cauda: um leque reto pelo x, com o meio da beirada puxado para a frente (a forquilha) e
    ondulando com o corpo."""
    out = wave(U, V, P)
    x = fx(P)
    t = np.clip((TAIL_X[0] - x) / (TAIL_X[0] - TAIL_X[1]), 0, 1)
    half = np.interp(t, np.linspace(0, 1, len(TAIL_R)), TAIL_R)
    rel = np.clip(np.abs(P[..., 1] - CY) / half, 0, 1)
    out[..., 0] += NOTCH * t ** 2 * (1 - rel) ** 1.3
    return out


def build():
    it = Item('grilled-fish', tex=512, grid=4)
    body = [(w, h, x + SHIFT) for w, h, x in BODY]
    it.lathe(body, paint_body, cols=18, rows=26, cells=(2, 4), center=(CY, 0.0), axis='x', micro=body_micro,
             offset=wave, cap_start=False, cap_end=False)
    # Cauda em forquilha: dois lobos abrindo da raiz
    xs = np.linspace(TAIL_X[0], TAIL_X[1], len(TAIL_R))
    fin(it, [(x, 0.0, 0.0) for x in xs], list(TAIL_R), salt_amount=0.75, cells=(1, 1), offset=tail_offset,
        caps=False)   # sem tampa: o centro da tampa não seguiria a forquilha
    # Dorsal (alta, varrida para trás) e anal (embaixo, perto da cauda)
    fin(it, [(0.0480, 0.0150, 0), (0.0420, 0.0245, 0), (0.0320, 0.0335, 0)], [0.0130, 0.0090, 0.0022],
        salt_amount=0.6)
    fin(it, [(-0.0060, -0.0095, 0), (-0.0110, -0.0150, 0), (-0.0175, -0.0190, 0)], [0.0080, 0.0058, 0.0016],
        salt_amount=0.6)
    # Peitorais, uma de cada lado, rentes ao corpo atrás das guelras
    for side in (1, -1):
        fin(it, [(0.0850, -0.0060, side * 0.0086), (0.0770, -0.0085, side * 0.0102), (0.0690, -0.0100, side * 0.0114)],
            [0.0030, 0.0028, 0.0010])
    # Espeto de bambu, reto, com a ponta afinada saindo da boca
    xs = [SKEWER_X[0], -0.090, -0.030, 0.040, 0.100, 0.126, 0.135, SKEWER_X[1]]
    rs = [SKEWER_R * 1.05, SKEWER_R * 1.05, SKEWER_R, SKEWER_R, SKEWER_R * 0.95, SKEWER_R * 0.8, SKEWER_R * 0.5, 0.0003]
    it.tube([(x, CY, 0.0) for x in xs], rs, paint_skewer, cols=6, rows=14, cells=(1, 1), caps=0.0006)
    return it


finish(build(), grip=(SKEWER_X[0] + 0.020, CY, 0.0), icon=dict(az=0, el=18, rot=(0, 0, 34)), budget=2500)
