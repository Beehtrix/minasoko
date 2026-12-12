"""
Javali (inoshishi, o javali do Japão): macho adulto, tronco pesado em cunha com a cernelha alta e a
garupa baixa, cabeça comprida em cone levada baixa, disco do focinho com as narinas, presas curtas e
claras e crina de cerdas da nuca ao lombo. Fuça o chão da mata e dos campos; acuado, investe.

Kit 2 (lib/animal_detail.py): pele em superfícies lisas; crânio com órbita, globo do olho, arcada,
bochecha cheia e linha da boca; disco do focinho em peça própria, com a borda e as narinas; presas em
tubo; cascos fendidos (sulco na frente e nos talões) com os esporões atrás; crina de cerdas em tufos
soltos ao longo do lombo e da nuca; pelagem áspera (cerdas grossas no relevo e no normal map); cauda
fina com o pincel na ponta.

Rodar:  npm run assets:build -- animal-boar
Gera:   assets-src/animal-boar.blend, assets-src/textures/animal-boar.png e -normal.png,
        docs/previews/animal-boar.png (-clay, -head), frontend/public/assets/models/animal-boar.glb,
        frontend/src/data/animal-boar-skeleton.json

Espaço do jogo: x = direita, y = cima, z = frente. Metros. De pé na origem.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import animal_detail as ad  # noqa: E402
from lib.animal_detail import belly, blob, cell, eye_relief, groove, ridge, seg_dist  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface, tube  # noqa: E402
from lib.textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402

# 0,72 m no ombro, 1,25 m do focinho à garupa.
# Os anéis que fazem os ossos (fore.rings[0] e [3], hind.rings[0] e [3], neck[0], neck[2] e tail[0])
# têm as mesmas posições do kit 1: o esqueleto e as medidas não mudam.
SPEC = dict(
    body=[(-0.460, 0.432, 0.030, 0.036), (-0.451, 0.433, 0.078, 0.090, 0.100), (-0.430, 0.429, 0.122, 0.135, 0.152),
          (-0.375, 0.422, 0.152, 0.172, 0.186), (-0.255, 0.416, 0.170, 0.196, 0.206), (-0.090, 0.418, 0.186, 0.216, 0.228),
          (0.060, 0.428, 0.196, 0.242, 0.246), (0.180, 0.442, 0.200, 0.268, 0.262), (0.290, 0.456, 0.180, 0.262, 0.255),
          (0.370, 0.452, 0.125, 0.196, 0.185), (0.410, 0.448, 0.055, 0.085, 0.080)],
    neck=[(0.290, 0.475, 0.160, 0.215), (0.390, 0.460, 0.145, 0.190, 0.196), (0.480, 0.435, 0.122, 0.150, 0.162),
          (0.545, 0.408, 0.104, 0.124, 0.134), (0.605, 0.385, 0.087, 0.100, 0.112), (0.665, 0.358, 0.071, 0.078, 0.090),
          (0.718, 0.333, 0.061, 0.064, 0.072), (0.760, 0.314, 0.056, 0.057, 0.062), (0.790, 0.302, 0.055, 0.056, 0.058)],
    head=2,
    tail=[(-0.435, 0.500, 0.022, 0.022), (-0.468, 0.480, 0.013, 0.013), (-0.494, 0.442, 0.010, 0.010),
          (-0.506, 0.392, 0.009, 0.009), (-0.512, 0.340, 0.011, 0.011), (-0.514, 0.300, 0.014, 0.014),
          (-0.515, 0.268, 0.008, 0.008)],
    fore=dict(rings=[(0.115, 0.400, 0.220, 0.056, 0.086, 0.094), (0.117, 0.322, 0.222, 0.047, 0.064, 0.070),
                     (0.118, 0.250, 0.226, 0.040, 0.050, 0.050), (0.118, 0.160, 0.230, 0.027, 0.030, 0.033),
                     (0.118, 0.110, 0.229, 0.022, 0.024, 0.025), (0.118, 0.062, 0.230, 0.020, 0.022, 0.023),
                     (0.118, 0.040, 0.234, 0.022, 0.027, 0.024), (0.118, 0.020, 0.240, 0.026, 0.035, 0.022, 1.15),
                     (0.118, 0.000, 0.244, 0.028, 0.041, 0.022, 1.25)], joint=3),
    hind=dict(rings=[(0.105, 0.420, -0.280, 0.060, 0.115, 0.125), (0.110, 0.340, -0.276, 0.052, 0.088, 0.094),
                     (0.112, 0.268, -0.292, 0.044, 0.058, 0.060), (0.112, 0.180, -0.345, 0.028, 0.031, 0.040),
                     (0.112, 0.120, -0.338, 0.022, 0.024, 0.026), (0.112, 0.066, -0.330, 0.020, 0.022, 0.023),
                     (0.112, 0.040, -0.326, 0.022, 0.027, 0.024), (0.112, 0.020, -0.320, 0.026, 0.035, 0.022, 1.15),
                     (0.112, 0.000, -0.316, 0.028, 0.041, 0.022, 1.25)], joint=3),
    ears=dict(at=(0.080, 0.535, 0.490), length=0.120, width=0.088, out=24, back=14, face=38, point=0.6, cup=0.45,
              thick=0.009, bend=0.010),
    segments=dict(body=(16, 13), head=(18, 19), tail=(8, 9), fore=(10, 12), hind=(10, 12), ear=(8, 5)),
    # pata: fileiras mais juntas embaixo, no casco
    rows=dict(fore=lambda t: 1 - (1 - t) ** 1.45, hind=lambda t: 1 - (1 - t) ** 1.45),
)

# Atlas: o padrão, com 'extra' e 'extra2' divididos entre o disco do focinho, a crina, as presas e os esporões
RECT = {k: v for k, v in ad.RECT.items() if k not in ('extra', 'extra2')}
RECT.update(disc=cell(13, 0, 16, 3), crest=cell(13, 3, 16, 8), tusk=cell(11, 4, 12, 8), dew=cell(12, 4, 13, 8))

# ---------- rosto ----------
EYE = (0.080, 0.462, 0.578)
EYE_R = 0.0105
MOUTH = ((0.042, 0.272, 0.765), (0.078, 0.322, 0.585))   # da quina do disco até embaixo do olho

# eixo do focinho no fim da cabeça (o mesmo da tampa da superfície)
_n7, _n8 = SPEC['neck'][-2], SPEC['neck'][-1]
_dz, _dy = _n8[0] - _n7[0], _n8[1] - _n7[1]
_len = math.hypot(_dz, _dy)
AXIS = np.array((0.0, _dy / _len, _dz / _len))      # para a frente, pelo focinho
UP = np.array((0.0, AXIS[2], -AXIS[1]))             # de través, para cima
SNOUT = np.array((0.0, _n8[1], _n8[0]))


def head_disp(U, V, P):
    z = P[..., 2]
    h = eye_relief(P, EYE, EYE_R, bulge=0.35, socket=0.5, lid=0.25)
    h = h + ridge(P, (0.068, 0.481, 0.562), (0.086, 0.477, 0.598), 0.008, 0.0035)  # arcada sobre o olho
    h = h + blob(P, (0.112, 0.372, 0.505), 0.050, 0.012)                          # bochecha cheia (masseter)
    h = h + blob(P, (0.090, 0.330, 0.560), 0.034, 0.006)                          # queixada
    h = h + groove(P, *MOUTH, 0.0045, 0.0035)                                     # linha da boca
    h = h + blob(P, (0.0, 0.520, 0.560), 0.030, -0.003, mirror=False)             # testa chata entre os olhos
    h = h + ridge(P, (0.030, 0.352, 0.775), (0.050, 0.440, 0.630), 0.007, 0.002)  # osso do focinho
    # rugas de través no alto do focinho
    wr = np.sin((z - 0.70) * 260) * smoothstep(0.66, 0.70, z) * (1 - smoothstep(0.75, 0.78, z))
    h = h + 0.0011 * wr * np.exp(-((belly(U) - 0.0) / 0.35) ** 2)
    return h


L_HEAD, G_HEAD = ad.ring_lengths(ad.neck_rings(SPEC))
HEAD_FUR = ad.fur_micro(L_HEAD, G_HEAD, depth=0.0016, clump=0.012, seed=21, skew=0.05)
FACE_FUR = ad.fur_micro(L_HEAD, G_HEAD, depth=0.0006, clump=0.006, seed=22)


def head_micro(U, V, P):
    z = P[..., 2]
    face = smoothstep(0.60, 0.68, z)      # pelo curto no focinho
    bare = smoothstep(0.76, 0.785, z)     # pele quase nua junto do disco
    return (HEAD_FUR(U, V, P) * (1 - face) + FACE_FUR(U, V, P) * face) * (1 - bare)


L_BODY, G_BODY = ad.ring_lengths(ad.body_rings(SPEC))
BODY_FUR = ad.fur_micro(L_BODY, G_BODY, depth=0.0018, clump=0.014, seed=31, skew=0.04)


def body_disp(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    top = np.exp(-((U - 0.5) / 0.05) ** 2)
    h = 0.022 * top * smoothstep(-0.20, 0.15, z) * (1 - smoothstep(0.30, 0.42, z))   # crina e cernelha alta
    h = h + blob(P, (0.150, 0.560, 0.220), 0.070, 0.008)          # escápula
    h = h + blob(P, (0.140, 0.470, -0.300), 0.080, 0.008)         # pernil
    h = h + blob(P, (0.0, 0.230, -0.050), 0.120, 0.008, mirror=False)   # barriga caída
    h = h + ridge(P, (0.180, 0.420, 0.050), (0.170, 0.430, -0.180), 0.025, -0.003)   # vazio do flanco
    # cerdas grossas em mechas: a silhueta sai áspera
    lock = 0.5 - np.abs(perlin2(U * 22 + 0.5 * V, V * 9, (22, None), 33))
    h = h + (0.004 * lock + 0.002 * fbm2(U * 8, V * 6, 2, (8, None), 34))
    del x, y
    return h


def tail_disp(U, V, P):
    return 0.004 * smoothstep(0.72, 0.85, V) * (1 - smoothstep(0.95, 1.0, V)) * (0.6 + 0.4 * perlin2(U * 6, V * 8, (6, None), 41))


def hoof_disp(cx, cz_front, cz_back):
    """`cz_front` = (z da frente do casco na coroa, z da frente na sola); `cz_back` = z dos talões."""
    """Casco fendido: sulco na frente e nos talões e a coroa do casco."""
    top, sole = cz_front

    def fn(U, V, P):
        h = groove(P, (cx, 0.036, top), (cx, -0.002, sole), 0.004, 0.007, mirror=False)
        h = h + groove(P, (cx, 0.022, cz_back), (cx, -0.002, cz_back + 0.002), 0.004, 0.005, mirror=False)
        h = h + ridge(P, (cx - 0.04, 0.038, top - 0.02), (cx + 0.04, 0.038, top - 0.02), 0.004, 0.0015, mirror=False)
        return h
    return fn


FORE_FRONT = (0.264, 0.287)    # frente do casco: na coroa e na sola
HIND_FRONT = (-0.297, -0.273)


def leg_disp(part):
    if part == 'fore':
        hoof = hoof_disp(0.118, FORE_FRONT, 0.222)

        def fn(U, V, P):
            return (hoof(U, V, P) + blob(P, (0.118, 0.160, 0.200), 0.014, 0.004, mirror=False)   # carpo atrás
                    + blob(P, (0.130, 0.260, 0.250), 0.035, 0.004, mirror=False))                 # antebraço
    else:
        hoof = hoof_disp(0.112, HIND_FRONT, -0.338)

        def fn(U, V, P):
            return (hoof(U, V, P) + blob(P, (0.112, 0.188, -0.385), 0.014, 0.006, mirror=False)  # calcanhar do jarrete
                    + ridge(P, (0.112, 0.27, -0.33), (0.112, 0.19, -0.382), 0.008, 0.003, mirror=False))  # tendão
    return fn


LEG_FUR = ad.fur_micro(0.42, 0.25, depth=0.0010, clump=0.010, seed=51)


def leg_micro(U, V, P):
    return LEG_FUR(U, V, P) * (1 - smoothstep(0.036, 0.030, P[..., 1]))   # o casco é liso


RELIEF = dict(
    head=dict(disp=head_disp, micro=head_micro, cap_end=True),
    body=dict(disp=body_disp, micro=BODY_FUR),
    tail=dict(disp=tail_disp),
    fore=dict(disp=leg_disp('fore'), micro=leg_micro),
    hind=dict(disp=leg_disp('hind'), micro=leg_micro),
)


# ---------- peças a mais ----------
def snout_disc():
    """Disco do focinho: cone muito raso na ponta da cabeça, da borda (v = 0) ao centro (v = 1)."""
    steps = [(-0.006, 1.05), (0.001, 1.02), (0.005, 0.90), (0.008, 0.66), (0.0095, 0.36), (0.010, 0.06)]
    rx, rz = _n8[2], (_n8[3] + _n8[4]) / 2
    rings = [ring(tuple(SNOUT + AXIS * a), rx * k, rz * k, w={'head': 1}, u_axis=(1, 0, 0), f_axis=tuple(UP))
             for a, k in steps]
    return Surface(rings, RECT['disc'], 14, 5, cap_end=True)


def tusk():
    """Presa esquerda de baixo: sai da quina da boca, sobe e abre para fora, com a ponta para trás."""
    pts = [(0.032, 0.292, 0.716), (0.054, 0.300, 0.714), (0.068, 0.320, 0.708), (0.076, 0.340, 0.696), (0.078, 0.354, 0.682)]
    rings = tube(pts, [0.0072, 0.0068, 0.0056, 0.0036, 0.0012], {'head': 1}, ref=(0, 0, 1))
    return Surface(rings, RECT['tusk'], 6, 6, cap_end=0.002)


# Crina: (z, y do lombo, altura das cerdas) da garupa à nuca, seguindo a linha de cima do tronco e do pescoço
CREST = [(-0.230, 0.616, 0.030), (-0.120, 0.633, 0.050), (0.000, 0.667, 0.068), (0.100, 0.705, 0.085),
         (0.190, 0.735, 0.098), (0.265, 0.744, 0.100), (0.325, 0.712, 0.094), (0.390, 0.665, 0.082),
         (0.445, 0.625, 0.060), (0.480, 0.600, 0.030)]


def _crest_weight(z):
    hip_z, chest_z = SPEC['hind']['rings'][0][2], SPEC['fore']['rings'][0][2]
    if z <= 0.29:
        t = float(smoothstep(hip_z, chest_z, z))
        return {'hips': 1 - t, 'chest': t}
    if z < 0.40:
        return {'chest': 0.5, 'neck': 0.5} if z < 0.35 else {'neck': 1}
    return {'neck': 0.5, 'head': 0.5}


def crest_fin():
    """
    Crina de perfil: uma lâmina fina em pé no meio do lombo, metade enterrada no corpo, recortada pelo
    alfa em cerdas. Os tufos (cartões) só aparecem de frente e de trás; a lâmina dá a crina vista de lado.
    Quatro colunas: u = 0,25 a 0,75 são as duas faces de cima (u = 0,5 é a ponta das cerdas).
    """
    rings = [ring((0, y - 0.012, z), 0.0025, h, w=_crest_weight(z), rz_back=0.03, u_axis=(1, 0, 0), f_axis=(0, 1, 0))
             for z, y, h in CREST]
    return Surface(rings, RECT['crest'], 4, 14, linear=False)


def dewclaws(cx, cz_back):
    """Dois esporões atrás da quartela, um pouco acima do chão, apontando para trás e para baixo."""
    out = []
    for dx in (-0.012, 0.012):
        pts = [(cx + dx, 0.062, cz_back + 0.010), (cx + dx * 1.1, 0.048, cz_back - 0.003), (cx + dx * 1.15, 0.034, cz_back - 0.008)]
        rings = tube(pts, [0.0085, 0.0078, 0.0050], {'forefoot_L' if cz_back > 0 else 'hindfoot_L': 1}, ref=(0, 1, 0))
        out.append(Surface(rings, RECT['dew'], 5, 2, cap_end=0.003))
    return out


# ---------- cor ----------
COAT = srgb('#3d332b')
DARK = srgb('#1c1815')
FLANK = srgb('#7a6249')
PALE = srgb('#8a745d')
HOOF = srgb('#26211e')
SNOUT_SKIN = srgb('#5b4740')
TUSK_COL = srgb('#e2d8bd')
IRIS = srgb('#3a2414')


def grizzle(U, V, seed, amount=0.14):
    """Pontas claras das cerdas: riscos compridos ao longo do pelo."""
    g = fbm2(U * 40, V * 10, 3, (40, None), seed)
    return (1 + amount * g)[..., None]


def paint_body(U, V, P):
    b = belly(U)
    col = mix(DARK, COAT, smoothstep(0.05, 0.25, b))                       # lombo quase preto
    flank = smoothstep(0.2, 0.42, b) * (1 - smoothstep(0.62, 0.85, b))
    tips = 0.5 + 0.5 * fbm2(U * 16, V * 7, 3, (16, None), 21)
    col = mix(col, FLANK, flank * (0.40 + 0.45 * tips))                    # flancos acastanhados, mesclados
    col = mix(col, DARK, smoothstep(0.8, 1.0, b) * 0.6)                    # barriga escura
    # peito (só embaixo, para o pescoço emendar sem costura de cor) e garupa mais escuros
    col = mix(col, DARK, (smoothstep(0.82, 0.98, V) * smoothstep(0.45, 0.8, b) + (1 - smoothstep(0.02, 0.12, V))) * 0.4)
    return col * grizzle(U, V, 3)


def paint_head(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    b = belly(U)
    col = mix(DARK, COAT, smoothstep(0.05, 0.3, b))
    # no pescoço, a mesma mescla parda dos flancos do corpo (sem costura de cor)
    flank = smoothstep(0.2, 0.42, b) * (1 - smoothstep(0.62, 0.85, b)) * (1 - smoothstep(0.42, 0.55, z))
    tips = 0.5 + 0.5 * fbm2(U * 16, V * 7, 3, (16, None), 23)
    col = mix(col, FLANK, flank * (0.40 + 0.45 * tips))
    col = mix(col, DARK, smoothstep(0.8, 1.0, b) * 0.6 * (1 - smoothstep(0.45, 0.6, z)))
    # bochecha e queixada mais claras (a faixa pálida do javali do Japão)
    cheek = np.exp(-(seg_dist(P, (0.10, 0.36, 0.47), (0.075, 0.32, 0.64)) / 0.045) ** 2)
    col = mix(col, PALE * 1.1, cheek * 0.72 * (0.7 + 0.3 * fbm2(U * 30, V * 14, 2, (30, None), 7)))
    # focinho acastanhado, mais claro para a ponta
    muzzle = smoothstep(0.62, 0.74, z)
    col = mix(col, mix(COAT, PALE, 0.5), muzzle * 0.55 * smoothstep(0.1, 0.45, b))
    col = col * grizzle(U, V, 5, 0.10)
    # linha da boca escura e lábio de baixo
    lip = np.exp(-(seg_dist(P, *MOUTH) / 0.006) ** 2)
    col = mix(col, DARK * 0.7, lip * 0.85)
    # pele da ponta, junto do disco
    col = mix(col, SNOUT_SKIN * 0.9, smoothstep(0.770, 0.788, z))
    # olho pequeno, fundo, com a pálpebra escura
    d = ad._dist(P, EYE) / EYE_R
    col = mix(col, DARK * 0.6, np.exp(-(np.maximum(d - 1.0, 0) / 0.35) ** 2) * (d < 1.8) * 0.85)
    del x, y
    return ad.paint_eye(col, P, EYE, EYE_R, IRIS, pupil=0.5)


def paint_leg(top, cx, cz_front):
    def fn(U, V, P):
        y = P[..., 1]
        col = mix(COAT, FLANK, 0.35 * smoothstep(top - 0.05, top + 0.12, y))
        col = mix(col, DARK, smoothstep(top, top - 0.08, y) * 0.85)       # canelas pretas
        col = col * grizzle(U, V, 13, 0.08)
        hoof = smoothstep(0.037, 0.032, y)
        col = mix(col, HOOF * (0.75 + 0.5 * smoothstep(0.03, 0.004, y))[..., None], hoof)   # casco gasto, mais claro embaixo
        col = mix(col, DARK * 0.4, smoothstep(0.039, 0.035, y) * smoothstep(0.030, 0.034, y) * 0.7)  # coroa do casco
        cleft = np.exp(-(seg_dist(P, (cx, 0.036, cz_front[0]), (cx, -0.002, cz_front[1]), mirror=False) / 0.0035) ** 2)
        return mix(col, srgb('#060505'), cleft * hoof * 0.9)
    return fn


def paint_tail(U, V, P):
    col = mix(COAT, DARK, smoothstep(0.55, 0.75, V))   # pincel preto na ponta
    return col * grizzle(U, V, 9, 0.1)


def paint_ear(U, V, P):
    inner = np.hypot((U - 0.5) / 0.24, (V - 0.38) / 0.36) < 1
    col = mix(mix(COAT, FLANK, 0.3), mix(SNOUT_SKIN, COAT, 0.4), inner * 0.7)
    col = mix(col, DARK, smoothstep(0.62, 0.92, V) * 0.75)    # ponta peluda e escura
    return col * grizzle(U, V, 11, 0.12)


def paint_disc(U, V, P):
    rel = P - SNOUT
    up = rel @ UP
    x = np.abs(P[..., 0])
    col = mix(mix(SNOUT_SKIN, DARK, 0.45), mix(SNOUT_SKIN, DARK, 0.15), smoothstep(0.75, 0.15, V))   # borda um pouco mais clara
    col = col * (1 + 0.10 * fbm2(U * 20, V * 6, 2, (20, None), 61))[..., None]
    nostril = np.hypot((x - 0.017) / 0.0085, (up + 0.006) / 0.013)
    col = mix(col, srgb('#0c0908'), smoothstep(1.0, 0.75, nostril))
    col = mix(col, SNOUT_SKIN * 0.55, smoothstep(1.4, 1.0, nostril) * (nostril > 1.0) * 0.6)
    return col


def _hash(k, seed):
    return np.modf(np.abs(np.sin(k * 12.9898 + seed * 78.233) * 43758.5453))[0]


def paint_crest(U, V, P):
    f = np.clip(1 - 4 * np.abs(U - 0.5), 0, 1)          # 0 na raiz (no lombo), 1 na ponta mais alta
    bristle = f < 0.10
    tip = np.zeros(U.shape)
    # duas camadas de mechas soltas, de largura, altura e inclinação sorteadas (v = 0 é a garupa)
    for count, lean, seed in ((34, 2.0, 1), (23, 1.4, 2)):
        s = V * count + f * lean + seed * 0.37
        k = np.floor(s)
        reach = 0.35 + 0.65 * _hash(k, seed)
        center = 0.5 + 0.35 * (_hash(k, seed + 5) - 0.5)
        width = (0.18 + 0.22 * _hash(k, seed + 9)) * np.clip(1 - f / reach, 0, 1) ** 0.7
        hit = np.abs((s - k) - center) < width
        bristle = bristle | hit
        tip = np.maximum(tip, hit * np.clip(f / reach, 0, 1))
    alpha = bristle & (np.abs(U - 0.5) < 0.25)
    col = mix(DARK * 0.8, mix(DARK, FLANK, 0.6), smoothstep(0.3, 0.95, tip))
    col = col * (1 + 0.12 * perlin2(V * 60, f * 3, seed=82))[..., None]
    return col, alpha.astype(float)


def paint_tusk(U, V, P):
    return mix(TUSK_COL * 0.6, TUSK_COL, smoothstep(0.1, 0.5, V)) * (1 + 0.06 * perlin2(U * 6, V * 20, (6, None), 71))[..., None]


def paint_dew(U, V, P):
    return HOOF * (1.0 + 0.5 * smoothstep(0.2, 1.0, V))[..., None] * np.ones(U.shape + (1,))


PAINT = dict(body=paint_body, head=paint_head, fore=paint_leg(0.30, 0.118, FORE_FRONT), hind=paint_leg(0.28, 0.112, HIND_FRONT), tail=paint_tail,
             ear=paint_ear, disc=paint_disc, crest=paint_crest, tusk=paint_tusk, dew=paint_dew)

# tufos: 0 = cerdas da crina, 1 = livre, 2 = pincel da cauda, 3 = franja da barriga
TUFT_COLORS = [(DARK, mix(DARK, FLANK, 0.2)), (COAT, mix(FLANK, PALE, 0.5)), (DARK, DARK * 1.3), (COAT, mix(COAT, FLANK, 0.5))]

RNG = np.random.default_rng(11)


def scatter(n, u0, u1, v0, v1, k0=0.8, k1=1.15):
    return [(float(u), float(v), float(k)) for u, v, k in
            zip(RNG.uniform(u0, u1, n), RNG.uniform(v0, v1, n), RNG.uniform(k0, k1, n))]


def main():
    parts = ad.surfaces(SPEC, RELIEF, rect=RECT)
    head, tail, body = parts['head'], parts['tail'], parts['body']
    print('cabeça: anéis')
    print(ad.head_info(SPEC))
    v_rump = body.v_at(-0.20, axis=2)
    v_wither = body.v_at(0.30, axis=2)
    v_ear = head.v_at(0.47, axis=2)
    tufts = [
        # crina: cerdas compridas e eriçadas, soltas, do meio do lombo à nuca, mais altas na cernelha
        ad.tufts(body, [(u, v, k * (0.6 + 0.6 * (v - v_rump) / (v_wither - v_rump)))
                        for u, v, k in scatter(9, 0.48, 0.52, v_rump, v_wither)],
                 0.100, 0.036, variant=0, flow=-1, lift=0.75, droop=0.35, mirror=False),
        ad.tufts(head, scatter(4, 0.48, 0.52, 0.02, v_ear * 0.9, 0.9, 1.2),
                 0.100, 0.036, variant=0, flow=-1, lift=0.75, droop=0.35, mirror=False),
        # franja da barriga
        ad.tufts(body, scatter(5, 0.04, 0.12, 0.3, 0.8), 0.045, 0.03, variant=3, flow=-1, lift=0.35, droop=0.5),
        # pincel da cauda
        ad.tufts(tail, scatter(7, 0.0, 1.0, 0.72, 0.95), 0.060, 0.022, variant=2, flow=1, lift=0.25, droop=0.4, mirror=False),
    ]
    limbs = [tusk()] + dewclaws(0.118, 0.204) + dewclaws(0.112, -0.355)
    ad.finish('boar', SPEC, parts, PAINT, center=[snout_disc(), crest_fin()], limbs=limbs, tufts_list=tufts,
              tuft_colors=TUFT_COLORS, rect=RECT, fill=tuple(COAT))


main()
