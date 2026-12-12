"""
Máscara Kawauso: a máscara de lontra dos guardas Kawauso, solta, para a Nagi usar como disfarce. É a
mesma do inimigo (tools/blender/build-kawauso.py), com o mesmo feitio e as mesmas cores, um pouco
maior (18 cm de largura): madeira laqueada cor de marfim envelhecido, o alto da cabeça pintado de
castanho, duas orelhinhas redondas, os buracos fundos dos olhos com um fio vermelho em volta, focinho
curto e largo com o nariz escuro em coração, boca e bigodes entalhados e pintados. Como aqui ela não
está no capuz, ganha o fundo fechado em laca escura e os dois cordões ocre de amarrar, soltos.

No chão fica deitada de costas, com o rosto para cima e os cordões ao lado; na mão da Nagi é segurada
pela lateral; no ícone aparece de frente.

Rodar:  npm run assets:build -- item-kawauso-mask
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, finish, mix, noise3, shade, smoothstep, srgb  # noqa: E402
from lib.mesh import ring, ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import band, fbm2, perlin2  # noqa: E402

# ---------- medidas da máscara do inimigo (espaço do Kawauso: y = altura dele, z = frente) ----------
MASK_Y = 1.575
MASK_RX, MASK_RY = 0.081, 0.076
EYE_X, EYE_Y = 0.033, 1.603
CORD_Y = 1.612
Z_BACK = 0.091      # o fundo fechado da máscara solta
S = 1.10            # escala: a do inimigo tem 16 cm de largura; esta, 18

C = {
    'ivory': srgb('#dccfae'),        # a laca da máscara
    'ivory_old': srgb('#a48d63'),
    'fur': srgb('#7d5c3c'),          # o alto da cabeça da lontra, pintado
    'lacquer': srgb('#2b1b12'),
    'hole': srgb('#070504'),
    'red': srgb('#7c2f22'),
    'obi': srgb('#8f6a2a'),          # o ocre do cordão
    'obi_dark': srgb('#5c431a'),
}

# Do espaço do Kawauso para o do item: o fundo vai para y = 0 e o rosto fica virado para cima (o alto da
# cabeça aponta para -z, o queixo para +z)
M = Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Scale(S, 4) @ Matrix.Translation((0.0, -MASK_Y, -Z_BACK))
MINV = np.array(M.inverted())
R3 = M.to_3x3().normalized()


def to_k(P):
    """Pontos do item (metros) de volta ao espaço do Kawauso, onde as feições da máscara foram desenhadas."""
    return P @ MINV[:3, :3].T + MINV[:3, 3]


def gauss(x, sigma):
    return np.exp(-(x / sigma) ** 2)


def face_dense(t):
    """Mais colunas na frente do rosto do que na nuca (o mesmo do inimigo)."""
    return t - 0.30 * np.sin(2 * np.pi * (t - 0.5)) / (2 * np.pi)


def kring(c, rx, ry):
    """Anel do loft da máscara, dado no espaço do Kawauso e levado para o do item."""
    return ring(tuple(M @ Vector(c)), rx * S, ry * S, u_axis=tuple(R3 @ Vector((1, 0, 0))), f_axis=tuple(R3 @ Vector((0, 1, 0))))


# Anéis de trás para a frente: o fundo fechado (novo), depois os mesmos do inimigo (placa do rosto e focinho)
MASK_RINGS = [
    ((0, MASK_Y - 0.002, Z_BACK), 0.004, 0.004),
    ((0, MASK_Y - 0.001, Z_BACK + 0.0015), 0.062, 0.058),
    ((0, MASK_Y, Z_BACK + 0.006), 0.078, 0.073),
    ((0, MASK_Y, 0.102), MASK_RX, MASK_RY),
    ((0, MASK_Y - 0.001, 0.115), 0.073, 0.067),
    ((0, MASK_Y - 0.008, 0.124), 0.064, 0.050),
    ((0, 1.551, 0.132), 0.058, 0.035),
    ((0, 1.549, 0.158), 0.049, 0.029),
    ((0, 1.556, 0.169), 0.028, 0.019),
    ((0, 1.557, 0.1725), 0.016, 0.011),     # a ponta do nariz fecha em anéis (e não num leque, que estica a textura)
    ((0, 1.558, 0.1740), 0.0015, 0.001),
]
RIM = 3   # o anel da borda (o 2º do inimigo)
EAR_RINGS = [((0.060, 1.622, 0.094), 0.012, 0.012), ((0.067, 1.630, 0.104), 0.019, 0.018),
             ((0.068, 1.632, 0.110), 0.015, 0.014), ((0.068, 1.632, 0.114), 0.006, 0.006)]


# ---------------------------------------------------------------- feições (as do inimigo)


def mask_parts(K):
    x, y, z = K[..., 0], K[..., 1], K[..., 2]
    ax = np.abs(x)
    face = smoothstep(0.100, 0.110, z)
    snout = smoothstep(0.127, 0.131, z) * (1 - smoothstep(1.588, 1.596, y))
    eyes = np.zeros_like(x)
    for s in (-1, 1):
        ex = (x - s * EYE_X) / 0.0115
        ey = (y - EYE_Y) / 0.0090 - 0.15 * ex * s
        eyes = np.maximum(eyes, np.exp(-(ex ** 2 + ey ** 2)))
    whiskers = np.zeros_like(x)
    for slope, y0 in ((0.40, 1.557), (0.04, 1.549), (-0.36, 1.541)):
        line = band(y, y0 + slope * (ax - 0.050), 0.0016, 0.0010)
        whiskers = np.maximum(whiskers, line * smoothstep(0.048, 0.054, ax) * (1 - smoothstep(0.072, 0.080, ax)))
    return ax, face, snout, eyes, whiskers


def mask_disp(U, V, P):
    K = to_k(P)
    x, y = K[..., 0], K[..., 1]
    ax, face, snout, eyes, _ = mask_parts(K)
    h = -0.0090 * eyes * face
    h = h + 0.0035 * gauss(y - (EYE_Y + 0.017), 0.007) * gauss(ax - 0.034, 0.024) * face
    h = h + 0.0040 * gauss(ax - 0.026, 0.014) * gauss(y - 1.546, 0.010) * snout
    h = h + 0.0025 * gauss(x, 0.012) * gauss(y - 1.584, 0.012) * face * (1 - snout)
    return h * S


MASK_VS = ring_vs([kring(*r) for r in MASK_RINGS])


def mask_micro(U, V, P):
    K = to_k(P)
    x, y = K[..., 0], K[..., 1]
    ax, face, snout, eyes, whiskers = mask_parts(K)
    h = -0.0050 * smoothstep(0.35, 0.8, eyes) * face
    h = h - 0.0007 * whiskers * snout
    mouth = np.maximum(band(ax, 0.0, 0.0018, 0.0012) * (y < 1.548) * (y > 1.536),
                       band(y, 1.534 + 0.38 * ax - 5.0 * ax * ax, 0.0016, 0.0012) * (ax < 0.040))
    h = h - 0.0010 * mouth * snout
    for s in (-1, 1):
        h = h - 0.0012 * gauss(x - s * 0.009, 0.0035) * gauss(y - 1.558, 0.0030) * snout
    h = h + 0.0010 * band(V, MASK_VS[RIM], 0.035, 0.02)
    return (h + 0.00012 * perlin2(x * 260, y * 45, seed=81)) * S


def paint_mask(U, V, P):
    K = to_k(P)
    x, y = K[..., 0], K[..., 1]
    ax, face, snout, eyes, whiskers = mask_parts(K)
    veins = perlin2(x * 260, y * 45, seed=81)
    blot = fbm2(x * 40, y * 40, 3, seed=82)
    col = shade(C['ivory'], 0.95 + 0.07 * blot + 0.035 * veins)
    r = np.hypot(x / MASK_RX, (y - MASK_Y) / MASK_RY)
    col = mix(col, C['ivory_old'], smoothstep(0.62, 1.0, r) * 0.55 * (1 - snout))
    col = mix(col, C['ivory_old'], smoothstep(0.50, 0.75, fbm2(x * 70, y * 70, 2, seed=83)) * 0.30)
    # o alto da cabeça: pelo castanho pintado, numa curva que desce pelos lados
    brow = y - (1.622 - 4.0 * ax * ax)
    fur = shade(C['fur'], 0.9 + 0.2 * perlin2(x * 300, y * 80, seed=84))
    col = mix(col, fur, smoothstep(-0.005, 0.005, brow) * (1 - snout) * 0.9)
    # olhos: buracos escuros com um contorno vermelho fino
    col = mix(col, C['red'], smoothstep(0.16, 0.26, eyes) * face * 0.85)
    col = mix(col, C['hole'], smoothstep(0.28, 0.40, eyes) * face)
    # focinho: mais claro em cima, nariz largo escuro, boca e bigodes
    col = mix(col, C['ivory'] * 1.06, snout * smoothstep(1.540, 1.570, y) * 0.5)
    col = mix(col, C['ivory_old'], snout * (1 - smoothstep(1.520, 1.538, y)) * 0.6)
    nose = np.hypot(x / 0.024, (y - 1.561 - 0.10 * ax) / 0.013)
    col = mix(col, srgb('#1a1210'), (1 - smoothstep(0.85, 1.05, nose)) * smoothstep(0.150, 0.158, K[..., 2]))
    col = mix(col, srgb('#6a5a50'), np.exp(-((x + 0.006) / 0.007) ** 2 - ((y - 1.567) / 0.003) ** 2)
              * smoothstep(0.160, 0.166, K[..., 2]) * 0.7)
    mouth = np.maximum(band(ax, 0.0, 0.0022, 0.0015) * (y < 1.548) * (y > 1.536),
                       band(y, 1.534 + 0.38 * ax - 5.0 * ax * ax, 0.0020, 0.0015) * (ax < 0.040))
    col = mix(col, C['lacquer'], mouth * snout)
    for dx, dy in ((0.020, 1.5455), (0.031, 1.551), (0.030, 1.5405), (0.040, 1.546)):
        col = mix(col, C['lacquer'], (1 - smoothstep(0.0016, 0.0032, np.hypot(ax - dx, y - dy))) * snout)
    col = mix(col, C['lacquer'], whiskers * snout * 0.9)
    # a borda, o lado e o fundo: laca escura, gasta onde a máscara encosta no rosto
    side = 1 - smoothstep(MASK_VS[RIM] - 0.05, MASK_VS[RIM] - 0.005, V)
    back = shade(C['lacquer'], 1.0 + 0.25 * smoothstep(0.3, 0.8, noise3(P, 300, seed=85)))
    return mix(col, back, side)


def paint_ear(U, V, P):
    col = mix(shade(C['ivory'], 0.92 + 0.08 * perlin2(U * 8, V * 8, (8, None), 91)), C['fur'], 0.55)
    col = mix(col, C['lacquer'], 1 - smoothstep(0.10, 0.45, V))
    inner = (1 - smoothstep(0.30, 0.42, np.abs(U - 0.5))) * smoothstep(0.75, 0.9, V)
    return mix(col, srgb('#3a2418'), inner)


def paint_cord(U, V, P):
    """O cordão ocre do capuz, torcido."""
    twist = np.sin((U * 2 + V * 26) * 2 * np.pi)
    col = shade(C['obi'], 0.85 + 0.20 * twist)
    tip = smoothstep(0.93, 0.99, V)        # a ponta desfiada, mais clara
    return mix(col, C['obi'] * 1.25, tip * 0.6)


def cord_micro(U, V, P):
    return 0.0003 * np.sin((U * 2 + V * 26) * 2 * np.pi)


# ---------------------------------------------------------------- montagem


def build():
    it = Item('kawauso-mask', tex=512, grid=4)
    rings = [kring(*r) for r in MASK_RINGS]
    it.add(Surface(rings, it.rect((4, 3)), 24, 16, disp=mask_disp, micro=mask_micro, u_warp=face_dense,
                   cap_start=True, cap_end=True), paint_mask)
    for side in (1, -1):
        ear = [kring((c[0] * side, c[1], c[2]), rx, ry) for c, rx, ry in EAR_RINGS]
        it.add(Surface(ear, it.rect((1, 1)), 10, 3, cap_start=True, cap_end=True), paint_ear)

    # Cordões: saem dos lados, na altura do capuz, e descem soltos pelos lados até o queixo
    cr = 0.0026
    for side in (1, -1):
        p0 = M @ Vector((side * 0.074, CORD_Y, Z_BACK + 0.010))
        x0, z0 = p0.x, p0.z
        pts = [(x0 - side * 0.004, p0.y, z0), (x0 + side * 0.008, cr * 1.6, z0 - 0.004), (x0 + side * 0.018, cr, z0 + 0.012),
               (x0 + side * 0.022, cr, z0 + 0.045), (x0 + side * 0.017, cr, z0 + 0.085),
               (x0 + side * 0.022, cr, z0 + 0.115), (x0 + side * 0.030, cr, z0 + 0.135)]
        it.tube(pts, [cr] * 6 + [cr * 1.3], paint_cord, cols=6, rows=18, cells=(1, 1), ref=(0, 1, 0), micro=cord_micro,
                caps=0.002)
    return it


grip = tuple(M @ Vector((MASK_RX, MASK_Y, 0.100)))
finish(build(), grip=grip, icon=dict(az=0, el=8, rot=(90, 0, 0)))
