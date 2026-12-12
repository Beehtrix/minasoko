"""
Raposa (kitsune, a raposa-vermelha do Japão): corpo esguio, patas finas de "meias" pretas, focinho
fino, orelhas grandes em pé e cauda cheia de ponta branca. Pelagem ruiva apagada, com peito, garganta
e bochechas brancos. Anda sozinha na beira da mata e nos campos; fareja, espreita e foge trotando.

Kit 2 (lib/animal_detail.py): pele em superfícies lisas, crânio com órbita, globo do olho, maçã do
rosto, linha da boca e trufa; dedos nas patas; orelhas em concha; tufos de pelo na bochecha, no peito
e na cauda; pelo no normal map.

Rodar:  npm run assets:build -- animal-fox
Gera:   assets-src/animal-fox.blend, assets-src/textures/animal-fox.png e -normal.png,
        docs/previews/animal-fox.png (-clay, -head), frontend/public/assets/models/animal-fox.glb,
        frontend/src/data/animal-fox-skeleton.json

Espaço do jogo: x = direita, y = cima, z = frente. Metros. De pé na origem.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import animal_detail as ad  # noqa: E402
from lib.animal_detail import belly, blob, eye_relief, groove, ridge, seg_dist  # noqa: E402
from lib.textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402

# 0,37 m no ombro, 0,69 m do focinho à garupa, mais 0,38 m de cauda.
# Os anéis que fazem os ossos (o primeiro e o do `joint` de cada pata, neck[0], neck[2] e tail[0])
# são os do kit 1: o esqueleto e as medidas não mudam.
SPEC = dict(
    body=[(-0.275, 0.300, 0.020, 0.028, 0.028), (-0.255, 0.292, 0.050, 0.060, 0.062), (-0.215, 0.286, 0.066, 0.075, 0.080),
          (-0.150, 0.282, 0.068, 0.078, 0.076), (-0.070, 0.281, 0.061, 0.072, 0.060), (0.010, 0.277, 0.066, 0.079, 0.080),
          (0.090, 0.274, 0.073, 0.094, 0.100), (0.150, 0.284, 0.064, 0.086, 0.094), (0.190, 0.294, 0.044, 0.060, 0.064),
          (0.212, 0.300, 0.020, 0.030, 0.030)],
    neck=[(0.150, 0.300, 0.056, 0.064), (0.195, 0.356, 0.052, 0.060),
          (0.235, 0.412, 0.060, 0.056, 0.058), (0.262, 0.424, 0.068, 0.058, 0.056), (0.290, 0.424, 0.068, 0.050, 0.054),
          (0.316, 0.412, 0.046, 0.038, 0.042), (0.342, 0.398, 0.029, 0.028, 0.028), (0.372, 0.389, 0.021, 0.021, 0.019),
          (0.400, 0.383, 0.015, 0.016, 0.013), (0.414, 0.381, 0.009, 0.010)],
    head=2,
    tail=[(-0.26, 0.32, 0.026, 0.026), (-0.33, 0.295, 0.054, 0.054), (-0.43, 0.26, 0.074, 0.072),
          (-0.54, 0.23, 0.070, 0.066), (-0.61, 0.215, 0.046, 0.044), (-0.648, 0.207, 0.016, 0.016)],
    fore=dict(rings=[(0.042, 0.275, 0.135, 0.024, 0.045), (0.043, 0.215, 0.138, 0.022, 0.030, 0.036),
                     (0.043, 0.160, 0.142, 0.017, 0.021), (0.043, 0.115, 0.145, 0.015, 0.018),
                     (0.043, 0.070, 0.146, 0.012, 0.013), (0.043, 0.030, 0.146, 0.013, 0.014),
                     (0.043, 0.012, 0.152, 0.016, 0.022, 0.012), (0.043, 0.000, 0.154, 0.015, 0.020, 0.010)], joint=3),
    hind=dict(rings=[(0.044, 0.285, -0.170, 0.027, 0.062), (0.046, 0.232, -0.160, 0.028, 0.054, 0.046),
                     (0.047, 0.188, -0.168, 0.021, 0.034), (0.047, 0.158, -0.192, 0.017, 0.022),
                     (0.047, 0.135, -0.210, 0.016, 0.021), (0.047, 0.080, -0.205, 0.012, 0.013),
                     (0.047, 0.030, -0.198, 0.013, 0.014), (0.047, 0.012, -0.191, 0.016, 0.022, 0.012),
                     (0.047, 0.000, -0.189, 0.015, 0.020, 0.010)], joint=4),
    ears=dict(at=(0.040, 0.455, 0.258), length=0.105, width=0.064, out=18, back=10, face=28, point=0.9, cup=0.55,
              thick=0.007, bend=0.004),
    segments=dict(tail=(12, 14)),
)

# ---------- rosto ----------
EYE = (0.041, 0.436, 0.307)
EYE_R = 0.0118
NOSE = (0.0, 0.384, 0.412)
MOUTH = ((0.009, 0.373, 0.400), (0.031, 0.389, 0.330))


def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R)
    h = h + blob(P, (0.060, 0.408, 0.284), 0.022, 0.004)                         # maçã do rosto
    h = h + ridge(P, (0.030, 0.451, 0.318), (0.052, 0.454, 0.294), 0.006, 0.0022)  # arcada sobre o olho
    h = h + blob(P, (0.0, 0.437, 0.330), 0.014, -0.0018, mirror=False)           # depressão entre os olhos
    h = h + groove(P, *MOUTH, 0.0028, 0.0020)                                    # linha da boca
    h = h + blob(P, (0.016, 0.384, 0.382), 0.009, 0.0016)                        # almofada dos bigodes
    h = h + blob(P, (0.005, 0.386, 0.414), 0.0026, -0.0016)                      # narinas
    h = h + blob(P, (0.0, 0.355, 0.205), 0.04, 0.006, mirror=False)              # papada de pelo na garganta
    return h


def head_micro(U, V, P):
    z = P[..., 2]
    face = smoothstep(0.30, 0.36, z)      # pelo curto no focinho
    long_fur = HEAD_FUR(U, V, P)
    short = FACE_FUR(U, V, P)
    nose = smoothstep(0.395, 0.402, z)
    return (long_fur * (1 - face) + short * face) * (1 - nose) + nose * 0.0003 * perlin2(U * 60, V * 120, (60, None), 3)


L, G = ad.ring_lengths(ad.neck_rings(SPEC))
HEAD_FUR = ad.fur_micro(L, G, depth=0.0010, clump=0.008, seed=21)
FACE_FUR = ad.fur_micro(L, G, depth=0.0004, clump=0.004, seed=22)


def body_disp(U, V, P):
    h = blob(P, (0.050, 0.330, 0.115), 0.032, 0.003)       # escápula
    h = h + blob(P, (0.055, 0.300, -0.185), 0.040, 0.004)  # anca
    h = h + 0.0025 * fbm2(U * 8, V * 6, 2, (8, None), 31)  # pelagem fofa, irregular
    return h


def tail_disp(U, V, P):
    # mechas grossas ao longo da cauda: a silhueta sai felpuda
    lock = 0.5 - np.abs(perlin2(U * 9 + 0.6 * V, V * 5, (9, None), 41))
    return (0.012 * lock + 0.004 * fbm2(U * 7, V * 9, 2, (7, None), 42)) * smoothstep(0.05, 0.3, V) * (1 - smoothstep(0.85, 1.0, V))


def paw_disp(cx, cz):
    """Quatro dedos na frente da pata: três sulcos entre eles e a almofada atrás."""
    def fn(U, V, P):
        h = np.zeros(P.shape[:-1])
        for dx in (-0.0075, 0.0, 0.0075):
            h = h + groove(P, (cx + dx, 0.018, cz + 0.002), (cx + dx, 0.001, cz + 0.018), 0.0018, 0.0016, mirror=False)
        return h + blob(P, (cx, 0.006, cz - 0.012), 0.007, 0.0015, mirror=False)
    return fn


def leg_disp(part):
    paw = paw_disp(*{'fore': (0.043, 0.150), 'hind': (0.047, -0.192)}[part])
    if part == 'fore':
        def fn(U, V, P):
            return paw(U, V, P) + blob(P, (0.043, 0.118, 0.130), 0.010, 0.0025, mirror=False)   # osso do carpo atrás
    else:
        def fn(U, V, P):
            return (paw(U, V, P) + blob(P, (0.047, 0.142, -0.226), 0.010, 0.004, mirror=False)  # calcanhar do jarrete
                    + ridge(P, (0.047, 0.20, -0.20), (0.047, 0.145, -0.225), 0.006, 0.002, mirror=False))  # tendão
    return fn


RELIEF = dict(
    head=dict(disp=head_disp, micro=head_micro),
    body=dict(disp=body_disp),
    tail=dict(disp=tail_disp),
    fore=dict(disp=leg_disp('fore')),
    hind=dict(disp=leg_disp('hind')),
)

# ---------- cor ----------
COAT = srgb('#a8673a')
DARK = srgb('#6a3f25')
PALE = srgb('#d4b089')
WHITE = srgb('#ebe4d6')
SOCK = srgb('#1f1915')
NOSE_C = srgb('#141110')
IRIS = srgb('#a8661c')


def grizzle(U, V, seed, amount=0.12):
    return (1 + amount * fbm2(U * 30, V * 12, 3, (30, None), seed))[..., None]


def paint_body(U, V, P):
    b = belly(U)
    col = mix(COAT, DARK, (1 - smoothstep(0.0, 0.3, b)) * 0.4)                 # lombo mais escuro
    col = mix(col, PALE, smoothstep(0.55, 0.8, b) * 0.6)
    low = 0.84 - 0.42 * smoothstep(0.78, 0.97, V)                             # o branco sobe pelo peito
    col = mix(col, WHITE * 0.92, smoothstep(low - 0.08, low + 0.05, b + 0.04 * perlin2(U * 20, V * 10, (20, None), 2)))
    return col * grizzle(U, V, 3)


def paint_head(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    b = belly(U)
    col = mix(COAT, DARK, (1 - smoothstep(0.0, 0.25, b)) * 0.3)
    # branco na garganta, nas bochechas e no lábio de baixo, mais alto no rosto
    face = smoothstep(0.27, 0.33, z)
    low = 0.62 - 0.12 * face + 0.03 * perlin2(U * 24, V * 16, (24, None), 6)
    col = mix(col, WHITE, smoothstep(low - 0.05, low + 0.04, b))
    # mancha escura do olho até o focinho, dos lados
    tear = np.exp(-(seg_dist(P, EYE, (0.017, 0.392, 0.375)) / 0.006) ** 2) * (b > 0.25) * (b < 0.62)
    col = mix(col, DARK * 0.8, tear * 0.7)
    # lábios e linha da boca pretos; trufa
    lip = np.exp(-(seg_dist(P, *MOUTH) / 0.0035) ** 2)
    col = mix(col, SOCK, lip * 0.9)
    nose = smoothstep(0.396, 0.401, z) * smoothstep(0.372, 0.378, y)
    col = mix(col, NOSE_C, nose)
    col = col * grizzle(U, V, 5, 0.08)
    del x
    # contorno escuro do olho, puxado para o focinho
    liner = np.exp(-(np.maximum(ad._dist(P, EYE) / EYE_R - 1.0, 0) / 0.25) ** 2) * (ad._dist(P, EYE) / EYE_R < 1.6)
    col = mix(col, SOCK, liner * 0.85)
    return ad.paint_eye(col, P, EYE, EYE_R, IRIS, slit='v')


def paint_leg(start):
    def fn(U, V, P):
        y = P[..., 1]
        front = np.abs(U - 0.5) < 0.3
        sock = smoothstep(start + 0.02, start - 0.02, y + 0.03 * front)
        col = mix(COAT, SOCK, sock)
        col = mix(col, PALE, (1 - sock) * smoothstep(0.6, 0.9, np.abs(U - 0.5) * 2) * 0.4)  # dentro da coxa mais claro
        return col * grizzle(U, V, 13, 0.08)
    return fn


def paint_tail(U, V, P):
    b = belly(U)
    col = mix(COAT, DARK, (1 - smoothstep(0.0, 0.35, b)) * 0.45)
    col = mix(col, PALE, smoothstep(0.6, 0.95, b) * 0.6)
    col = mix(col, DARK * 0.7, smoothstep(0.62, 0.76, V) * 0.5)   # escurece antes da ponta
    col = mix(col, WHITE, smoothstep(0.80, 0.86, V))
    return col * grizzle(U, V, 9, 0.16)


def paint_ear(U, V, P):
    inner = np.abs(U - 0.5) < 0.23
    col = np.where(inner[..., None], mix(PALE, WHITE, smoothstep(0.1, 0.5, V) * (np.abs(U - 0.5) > 0.08)), COAT)
    col = mix(col, SOCK, (~inner) * smoothstep(0.25, 0.45, V))     # costas pretas
    col = mix(col, SOCK, inner * (np.abs(U - 0.5) > 0.19) * smoothstep(0.4, 0.6, V))  # borda
    return col


PAINT = dict(body=paint_body, head=paint_head, fore=paint_leg(0.175), hind=paint_leg(0.150), tail=paint_tail, ear=paint_ear)

# tufos: 0 = ruivo, 1 = branco, 2 = cauda, 3 = ponta da cauda
TUFT_COLORS = [(COAT, COAT * 1.1), (PALE, WHITE), (COAT * 1.25, COAT * 1.2), (WHITE * 0.9, WHITE)]


RNG = np.random.default_rng(7)


def main():
    parts = ad.surfaces(SPEC, RELIEF)
    head, tail, body = parts['head'], parts['tail'], parts['body']
    cheek_v = head.v_at(0.275, axis=2)
    chest_v = head.v_at(0.17, axis=2)
    tufts = [
        # bochechas: o "colar" branco que abre para os lados
        ad.tufts(head, [(0.86, cheek_v - 0.03), (0.90, cheek_v), (0.83, cheek_v + 0.03), (0.93, cheek_v - 0.06), (0.80, cheek_v - 0.05)],
                 0.034, 0.024, variant=1, flow=-1, lift=0.55, droop=0.2),
        # peito
        ad.tufts(head, [(0.02, chest_v), (0.06, chest_v + 0.05), (0.98, chest_v + 0.1), (0.1, chest_v - 0.02)],
                 0.040, 0.030, variant=1, flow=-1, lift=0.35),
        # coxa de trás ("calça")
        ad.tufts(parts['hind'], [(0.05, 0.18), (0.95, 0.24), (0.0, 0.3)], 0.034, 0.03, variant=0, flow=1, lift=0.4, mirror=False),
        # cauda: em volta, da base à ponta
        # cauda: poucas mechas soltas, que só aparecem no contorno
        ad.tufts(tail, [(float(u), float(v), float(k)) for u, v, k in zip(RNG.uniform(0, 1, 14), RNG.uniform(0.25, 0.8, 14), RNG.uniform(0.7, 1.1, 14))],
                 0.07, 0.035, variant=2, flow=1, lift=0.4, droop=0.5, mirror=False),
        ad.tufts(tail, [((i + 0.3) / 5, 0.9) for i in range(5)], 0.05, 0.045, variant=3, flow=1, lift=0.2, mirror=False),
    ]
    ad.finish('fox', SPEC, parts, PAINT, tufts_list=tufts, tuft_colors=TUFT_COLORS, fill=tuple(COAT))


main()
