"""
Tanuki (cão-guaxinim japonês, Nyctereutes viverrinus): o bicho de verdade, baixo, redondo e peludo.
Pelagem cinza-acastanhada amarelada com pontas pretas no lombo e nos ombros (a "cruz" escura), peito e
patas pretos, máscara preta em volta dos olhos descendo pelas bochechas, focinho curto e claro com a
ponta escura, orelhas pequenas e redondas de borda escura, cauda curta, grossa e caída, com anéis
apagados. Anda sozinho ou em par na beira da mata e perto da água, de noite e ao entardecer.

Kit 2 (lib/animal_detail.py): pele em superfícies lisas; silhueta fofa pelo relevo grande (mechas
grossas no tronco, na cauda e no alto das patas); crânio com órbita, globo do olho, arcada, maçã da
bochecha, linha da boca, almofada dos bigodes e trufa; dedos nas patas curtas; orelhas redondas em
concha; tufos de pelo soltos na bochecha (o "colar" que alarga a cara), nos flancos e na cauda; pelo
no normal map.

Rodar:  npm run assets:build -- animal-tanuki
Gera:   assets-src/animal-tanuki.blend, assets-src/textures/animal-tanuki.png e -normal.png,
        docs/previews/animal-tanuki.png (-clay, -head), frontend/public/assets/models/animal-tanuki.glb,
        frontend/src/data/animal-tanuki-skeleton.json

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

# 0,25 m no ombro, 0,55 m do focinho à garupa, cauda de 0,17 m.
# Os anéis que fazem os ossos (o primeiro e o do `joint` de cada pata, neck[0], neck[2] e tail[0])
# são os do kit 1: o esqueleto e as medidas não mudam.
SPEC = dict(
    body=[(-0.215, 0.172, 0.022, 0.026, 0.026), (-0.200, 0.170, 0.064, 0.068, 0.070), (-0.170, 0.166, 0.094, 0.094, 0.096),
          (-0.115, 0.162, 0.110, 0.104, 0.104), (-0.045, 0.158, 0.112, 0.106, 0.104), (0.025, 0.157, 0.110, 0.104, 0.100),
          (0.090, 0.160, 0.102, 0.100, 0.096), (0.145, 0.166, 0.086, 0.088, 0.088), (0.178, 0.171, 0.054, 0.058, 0.060),
          (0.194, 0.174, 0.020, 0.024, 0.024)],
    neck=[(0.120, 0.176, 0.080, 0.086), (0.168, 0.188, 0.078, 0.080, 0.082),
          (0.208, 0.198, 0.086, 0.076, 0.078), (0.236, 0.201, 0.080, 0.068, 0.068), (0.258, 0.196, 0.066, 0.058, 0.054),
          (0.278, 0.185, 0.045, 0.044, 0.041), (0.298, 0.175, 0.030, 0.030, 0.028), (0.316, 0.169, 0.022, 0.022, 0.019),
          (0.328, 0.166, 0.016, 0.016, 0.013), (0.335, 0.165, 0.009, 0.010)],
    head=2,
    tail=[(-0.195, 0.190, 0.032, 0.032), (-0.224, 0.168, 0.054, 0.052), (-0.243, 0.130, 0.064, 0.060),
          (-0.251, 0.090, 0.062, 0.058), (-0.250, 0.058, 0.050, 0.046), (-0.245, 0.034, 0.032, 0.030),
          (-0.240, 0.022, 0.012, 0.012)],
    fore=dict(rings=[(0.062, 0.150, 0.110, 0.040, 0.050), (0.062, 0.105, 0.112, 0.030, 0.034, 0.036),
                     (0.062, 0.060, 0.114, 0.022, 0.024), (0.062, 0.034, 0.116, 0.019, 0.021),
                     (0.062, 0.016, 0.120, 0.020, 0.026, 0.016), (0.062, 0.006, 0.124, 0.022, 0.030, 0.016),
                     (0.062, 0.000, 0.126, 0.020, 0.028, 0.014)], joint=2),
    hind=dict(rings=[(0.066, 0.160, -0.130, 0.046, 0.068), (0.066, 0.110, -0.126, 0.034, 0.046, 0.044),
                     (0.066, 0.065, -0.150, 0.022, 0.026), (0.066, 0.036, -0.146, 0.019, 0.021),
                     (0.066, 0.016, -0.140, 0.020, 0.026, 0.016), (0.066, 0.006, -0.134, 0.022, 0.030, 0.016),
                     (0.066, 0.000, -0.132, 0.020, 0.028, 0.014)], joint=2),
    ears=dict(at=(0.052, 0.258, 0.205), length=0.05, width=0.054, out=34, back=12, face=40, point=0.05, cup=0.5,
              thick=0.007, bend=0.002),
    segments=dict(body=(20, 14), head=(20, 18), tail=(12, 10), fore=(8, 10), hind=(8, 10)),
)

# ---------- rosto ----------
# Anéis da cabeça (head_info): a testa desce para o focinho em neck[4]-neck[5] (o "stop"); a ponta
# do focinho fica em z = 0,335. O olho fica de lado, na frente do stop, dentro da máscara.
EYE = (0.045, 0.242, 0.267)
EYE_R = 0.0088
NOSE_Z = 0.326                                       # a trufa começa aqui
MOUTH = ((0.009, 0.158, 0.327), (0.030, 0.166, 0.289))
CHEEK = (0.066, 0.186, 0.236)                        # maçã da bochecha, embaixo e atrás do olho


def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R, bulge=0.45, socket=0.4, lid=0.18)
    h = h + ridge(P, (0.032, 0.256, 0.274), (0.056, 0.250, 0.256), 0.0055, 0.0022)   # arcada sobre o olho
    h = h + blob(P, (0.0, 0.250, 0.282), 0.010, -0.0016, mirror=False)               # sela entre os olhos
    h = h + blob(P, CHEEK, 0.030, 0.011)                                              # bochecha cheia de pelo
    h = h + blob(P, (0.080, 0.200, 0.200), 0.030, 0.006)                              # o colar atrás da bochecha
    h = h + groove(P, *MOUTH, 0.0026, 0.0020)                                         # linha da boca
    h = h + blob(P, (0.016, 0.174, 0.312), 0.008, 0.0016)                             # almofada dos bigodes
    h = h + blob(P, (0.005, 0.171, 0.338), 0.0024, -0.0014)                           # narinas
    h = h + blob(P, (0.0, 0.140, 0.190), 0.040, 0.008, mirror=False)                  # papada de pelo na garganta
    # mechas grossas no crânio e na nuca (somem no focinho)
    lock = 0.5 - np.abs(perlin2(U * 9 + 0.4 * V, V * 6, (9, None), 61))
    return h + 0.004 * lock * (1 - smoothstep(0.235, 0.265, P[..., 2]))


L, G = ad.ring_lengths(ad.neck_rings(SPEC))
HEAD_FUR = ad.fur_micro(L, G, depth=0.0012, clump=0.008, seed=21)
FACE_FUR = ad.fur_micro(L, G, depth=0.0004, clump=0.004, seed=22)


def head_micro(U, V, P):
    z = P[..., 2]
    face = smoothstep(0.27, 0.30, z)      # pelo curto no focinho
    nose = smoothstep(NOSE_Z - 0.002, NOSE_Z + 0.003, z)
    return (HEAD_FUR(U, V, P) * (1 - face) + FACE_FUR(U, V, P) * face) * (1 - nose) \
        + nose * 0.0003 * perlin2(U * 60, V * 120, (60, None), 3)


BL, BG = ad.ring_lengths(ad.body_rings(SPEC))
BODY_FUR = ad.fur_micro(BL, BG, depth=0.0014, clump=0.012, seed=31)


def body_disp(U, V, P):
    b = belly(U)
    # mechas grossas e irregulares: a silhueta sai fofa, sem virar fileira
    lock = 0.5 - np.abs(perlin2(U * 8 + 0.5 * V, V * 5, (8, None), 51))
    h = (0.011 * lock + 0.004 * fbm2(U * 6, V * 5, 2, (6, None), 52)) * (1 - 0.4 * smoothstep(0.75, 1.0, b))
    h = h * smoothstep(0.0, 0.08, V) * (1 - smoothstep(0.93, 1.0, V))
    h = h + blob(P, (0.070, 0.195, 0.100), 0.040, 0.005)     # ombro
    h = h + blob(P, (0.072, 0.190, -0.140), 0.050, 0.008)    # anca
    h = h + blob(P, (0.0, 0.065, -0.010), 0.070, 0.006, mirror=False)   # barriga peluda, caída
    return h


def tail_disp(U, V, P):
    # mechas grossas ao longo da cauda
    lock = 0.5 - np.abs(perlin2(U * 8 + 0.6 * V, V * 4, (8, None), 41))
    return (0.012 * lock + 0.004 * fbm2(U * 7, V * 9, 2, (7, None), 42)) * smoothstep(0.08, 0.3, V) * (1 - smoothstep(0.85, 1.0, V))


def paw_disp(cx, cz):
    """Quatro dedos na frente da pata: três sulcos entre eles e a almofada atrás."""
    def fn(U, V, P):
        h = np.zeros(P.shape[:-1])
        for dx in (-0.0085, 0.0, 0.0085):
            h = h + groove(P, (cx + dx, 0.016, cz + 0.006), (cx + dx, 0.001, cz + 0.026), 0.0019, 0.0018, mirror=False)
        return h + blob(P, (cx, 0.006, cz - 0.012), 0.008, 0.0015, mirror=False)
    return fn


def leg_disp(part):
    cx, cz, top = {'fore': (0.062, 0.124, 0.06), 'hind': (0.066, -0.134, 0.07)}[part]
    paw = paw_disp(cx, cz)

    def fn(U, V, P):
        # o alto da pata, que aparece embaixo do tronco, tem pelo comprido; a canela é lisa
        lock = 0.5 - np.abs(perlin2(U * 6, V * 6, (6, None), 71 if part == 'fore' else 72))
        h = 0.006 * lock * smoothstep(top - 0.01, top + 0.03, P[..., 1])
        if part == 'hind':
            h = h + blob(P, (cx, 0.068, -0.170), 0.010, 0.003, mirror=False)    # calcanhar do jarrete
        return h + paw(U, V, P)
    return fn


RELIEF = dict(
    head=dict(disp=head_disp, micro=head_micro),
    body=dict(disp=body_disp, micro=BODY_FUR),
    tail=dict(disp=tail_disp),
    fore=dict(disp=leg_disp('fore')),
    hind=dict(disp=leg_disp('hind')),
)

# ---------- cor ----------
COAT = srgb('#8c7a5c')     # cinza-acastanhado amarelado
PALE = srgb('#c9b88f')     # flancos, focinho e sobrancelhas
DARK = srgb('#2c241d')     # pontas pretas do lombo e dos ombros
BLACK = srgb('#14110f')    # patas, máscara, peito
NOSE_C = srgb('#0c0a09')
IRIS = srgb('#3e2a16')     # castanho-âmbar escuro


def grizzle(U, V, seed, amount=0.14):
    """Pelo aguti: cada fio com faixas claras e escuras, que de longe vira um salpicado."""
    return (1 + amount * fbm2(U * 34, V * 14, 3, (34, None), seed))[..., None]


def paint_body(U, V, P):
    b = belly(U)
    z = P[..., 2]
    ragged = 0.1 * fbm2(U * 22, V * 7, 3, (22, None), 21)
    col = mix(COAT, PALE, smoothstep(0.35, 0.55, b) * (1 - smoothstep(0.62, 0.8, b)) * 0.5)   # flancos mais claros
    col = mix(col, DARK, (1 - smoothstep(0.14, 0.48, b + ragged)) * 0.85)                      # lombo salpicado
    # a "cruz": faixa escura que desce pelos ombros
    cross = (1 - smoothstep(0.022, 0.05, np.abs(z - 0.105) + ragged * 0.25)) * (1 - smoothstep(0.5, 0.78, b))
    col = mix(col, DARK, cross * 0.8)
    col = mix(col, DARK, smoothstep(0.7, 0.92, b + ragged) * 0.85)                             # barriga escura
    col = mix(col, BLACK, smoothstep(0.12, 0.17, z) * smoothstep(0.35, 0.65, b) * 0.9)         # peito preto
    return col * grizzle(U, V, 3)


def mask_of(P):
    """
    Máscara preta: uma mancha larga em volta de cada olho, que desce para trás pela bochecha e para a
    frente até o canto da boca; a ponte do focinho, entre as duas, fica clara.
    """
    ax = np.abs(P[..., 0])
    below = (EYE[0] + 0.002, EYE[1] - 0.009, EYE[2] - 0.002)
    eye = np.maximum(np.exp(-(ad._dist(P, EYE) / 0.017) ** 4), np.exp(-(ad._dist(P, below) / 0.023) ** 4))
    cheek = np.exp(-(seg_dist(P, below, (0.068, 0.182, 0.236)) / 0.022) ** 4)
    jaw = np.exp(-(seg_dist(P, below, (0.032, 0.176, 0.292)) / 0.014) ** 4)          # desce para o canto da boca
    ragged = 0.22 * perlin2(P[..., 2] * 240, P[..., 1] * 240, (None, None), 81)
    m = np.clip(np.maximum(np.maximum(eye, cheek), jaw) + ragged, 0, 1)
    return m * smoothstep(0.012, 0.022, ax)


def paint_head(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    b = belly(U)
    col = mix(COAT, DARK, (1 - smoothstep(0.0, 0.35, b)) * 0.5)                               # nuca e testa acinzentadas
    col = mix(col, PALE * 0.95, smoothstep(0.278, 0.302, z) * (1 - smoothstep(0.7, 0.9, b)) * 0.8)  # focinho claro
    # sobrancelha clara acima da máscara e o meio da testa
    brow = np.exp(-(seg_dist(P, (0.026, 0.260, 0.270), (0.056, 0.253, 0.252)) / 0.007) ** 2)
    col = mix(col, PALE * 1.05, brow * 0.75)
    col = mix(col, PALE, np.exp(-(seg_dist(P, (0.0, 0.255, 0.262), (0.0, 0.230, 0.300), mirror=False) / 0.013) ** 2) * 0.6)
    # bochecha de trás clara (o colar), garganta e peito escuros
    col = mix(col, PALE, np.exp(-(ad._dist(P, (0.080, 0.190, 0.200)) / 0.028) ** 2) * 0.6)
    col = mix(col, DARK, smoothstep(0.78, 0.95, b) * (1 - smoothstep(0.26, 0.30, z)) * 0.75)
    col = mix(col, BLACK, (1 - smoothstep(0.15, 0.19, z)) * smoothstep(0.45, 0.75, b) * 0.9)
    col = col * grizzle(U, V, 5, 0.10)
    col = mix(col, BLACK, mask_of(P) * 0.95)
    col = mix(col, PALE, brow * 0.5 * (P[..., 1] > EYE[1] + 0.012))      # a sobrancelha recorta a máscara
    # lábios e queixo escuros, trufa preta
    col = mix(col, BLACK, np.exp(-(seg_dist(P, *MOUTH) / 0.004) ** 2) * 0.9)
    col = mix(col, DARK, smoothstep(0.88, 0.98, b) * smoothstep(0.28, 0.31, z) * 0.7)
    nose = smoothstep(NOSE_Z - 0.002, NOSE_Z + 0.002, z) * smoothstep(0.160, 0.166, y)
    col = mix(col, NOSE_C, nose)
    del x
    return ad.paint_eye(col, P, EYE, EYE_R, IRIS, pupil=0.5, ring_col=srgb('#050404'))


def paint_leg(start):
    def fn(U, V, P):
        y = P[..., 1]
        col = mix(mix(COAT, PALE, 0.2), BLACK, smoothstep(start + 0.03, start - 0.03, y))   # patas pretas
        col = mix(col, DARK, smoothstep(start + 0.06, start, y) * 0.5)
        return col * grizzle(U, V, 13, 0.08)
    return fn


def paint_tail(U, V, P):
    b = belly(U)
    ragged = 0.1 * fbm2(U * 14, V * 6, 3, (14, None), 27)
    col = mix(COAT, PALE, smoothstep(0.4, 0.8, b) * 0.4)
    col = mix(col, DARK, (1 - smoothstep(0.1, 0.45, b + ragged)) * 0.7)                 # de cima escura
    bands = 0.5 + 0.5 * np.sin(V * 2 * np.pi * 3.5 + ragged * 6)                         # anéis apagados
    col = mix(col, DARK, bands * smoothstep(0.15, 0.3, V) * 0.22)
    col = mix(col, BLACK, smoothstep(0.70, 0.92, V + ragged) * 0.9)                      # ponta preta
    return col * grizzle(U, V, 9, 0.16)


def paint_ear(U, V, P):
    inner = np.abs(U - 0.5) < 0.22
    col = np.where(inner[..., None], mix(PALE * 0.9, PALE * 1.1, smoothstep(0.1, 0.5, V)), mix(COAT, DARK, 0.6))
    rim = smoothstep(0.16, 0.22, np.abs(U - 0.5)) * inner + smoothstep(0.55, 0.8, V)       # borda escura
    col = mix(col, BLACK, np.clip(rim, 0, 1) * 0.85)
    return col


PAINT = dict(body=paint_body, head=paint_head, fore=paint_leg(0.12), hind=paint_leg(0.13), tail=paint_tail, ear=paint_ear)

# tufos: 0 = pelagem, 1 = colar da bochecha (pontas escuras), 2 = cauda, 3 = barriga
TUFT_COLORS = [(COAT * 0.9, mix(COAT, PALE, 0.4)), (DARK * 1.6, COAT * 1.05), (DARK * 1.7, COAT * 0.9),
               (DARK * 1.3, mix(DARK, COAT, 0.5))]

RNG = np.random.default_rng(11)


def loose(n, u, v, k=(0.8, 1.1)):
    """`n` raízes soltas, ao acaso, num retângulo (u0, u1) x (v0, v1) da superfície."""
    return [(float(a), float(b), float(c)) for a, b, c in
            zip(RNG.uniform(*u, n), RNG.uniform(*v, n), RNG.uniform(*k, n))]


def main():
    parts = ad.surfaces(SPEC, RELIEF)
    head, tail, body = parts['head'], parts['tail'], parts['body']
    cheek_v = head.v_at(0.232, axis=2)
    tufts = [
        # bochechas: o colar que alarga a cara, para trás e para baixo
        ad.tufts(head, loose(7, (0.74, 0.90), (cheek_v - 0.11, cheek_v + 0.02), (0.75, 1.05)), 0.034, 0.028, variant=1,
                 flow=-1, lift=0.5, droop=0.4, sink=0.006),
        # barriga: franja solta que pende
        ad.tufts(body, loose(6, (0.90, 0.97), (0.2, 0.8)), 0.040, 0.034, variant=3, flow=-1, lift=0.45, droop=0.5),
        # cauda: poucas mechas soltas, que só aparecem no contorno
        ad.tufts(tail, loose(8, (0.0, 1.0), (0.3, 0.8)), 0.050, 0.032, variant=2, flow=1, lift=0.4, droop=0.5,
                 mirror=False),
        # coxa de trás ("calça")
        ad.tufts(parts['hind'], [(0.05, 0.25), (0.95, 0.3), (0.0, 0.36)], 0.032, 0.028, variant=0, flow=1, lift=0.4,
                 mirror=False),
    ]
    ad.finish('tanuki', SPEC, parts, PAINT, tufts_list=tufts, tuft_colors=TUFT_COLORS, fill=tuple(COAT))


main()
