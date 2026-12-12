"""
Corvo (hashibuto-garasu, o corvo-de-bico-grosso do Japão): todo preto com brilho azulado e roxo nas
costas e nas asas, bico grosso e arqueado com a testa alta e íngreme, cauda em leque arredondada e as
pontas das asas abertas em dedos. Vive na vila e na mata; pousa em telhados e torii.

Kit 2 (lib/bird_detail.py): corpo, pescoço e cabeça lisos, com as penas no normal map; cabeça de testa
alta (o calombo sobe direto da base do bico), olho escuro em volume; bico grosso com a cumeeira
arqueada, a comissura e a ponta caindo de leve; cerdas nasais cobrindo a base do bico; asa com o braço
das coberteiras sobre a placa das rêmiges e cinco dedos na ponta; cauda em leque arredondada; pernas
pretas fortes com escamas e quatro dedos (o de trás comprido); penas soltas na garganta e nas coxas.

Rodar:  npm run assets:build -- bird-crow
Gera:   assets-src/bird-crow.blend, assets-src/textures/bird-crow.png e -normal.png,
        docs/previews/bird-crow.png (-clay, -head), frontend/public/assets/models/bird-crow.glb,
        frontend/src/data/bird-crow-skeleton.json

Espaço do jogo: x = direita, y = cima, z = frente. Metros. Em pé na origem, asas abertas.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import bird, bird_detail as bd  # noqa: E402
from lib.bird_detail import blob, eye_relief, groove, paint_eye, ridge  # noqa: E402
from lib.textures import fbm2, mix, smoothstep, srgb  # noqa: E402

# Comprimento 0,52 m, envergadura 1,0 m. Os anéis que fazem os ossos (o do meio do corpo, neck[0],
# neck[2]) são os do kit 1; os outros só dão forma.
SPEC = dict(
    body=[(-0.15, 0.168, 0.012, 0.010, 0.010), (-0.11, 0.166, 0.040, 0.034, 0.040), (-0.06, 0.163, 0.062, 0.054, 0.064),
          (0.0, 0.16, 0.072, 0.060, 0.074), (0.06, 0.166, 0.069, 0.058, 0.074), (0.11, 0.178, 0.058, 0.052, 0.062),
          (0.15, 0.194, 0.040, 0.036, 0.042)],
    neck=[
        (0.11, 0.18, 0.04, 0.04), (0.158, 0.206, 0.043, 0.042, 0.045), (0.2, 0.225, 0.035, 0.038, 0.036),
        (0.222, 0.232, 0.034, 0.038, 0.032), (0.242, 0.234, 0.029, 0.034, 0.024), (0.257, 0.231, 0.021, 0.026, 0.017),
        (0.266, 0.2305, 0.014, 0.018, 0.012),
    ],
    head=2,
    beak=dict(length=0.062, radius=0.010, drop=0.0, height=1.45, hook=0.003, gape=0.62),
    wing=dict(shoulder=(0.06, 0.2, 0.05), wrist=0.2, tip=0.44, chord_root=0.19, chord_wrist=0.2, chord_tip=0.17, sweep=0.05,
              covert=0.48, thick=0.05, camber=0.06, droop=0.012),
    tail=dict(base=(0.17, -0.11), length=0.2, width_base=0.07, width_tip=0.16, lift=0.0, vee=0.08),
    legs=dict(hip=(0.035, 0.12, -0.01), radius=0.0075, foot=0.042, thigh=2.6, toes=dict(spread=26, back=0.7, radius=0.7)),
    segments=dict(head=(12, 20), body=(14, 12)),
)

BLACK = srgb('#121318')
SHEEN = srgb('#2c3550')    # brilho azulado das costas e das asas
VIOLET = srgb('#2f2840')   # reflexo roxo nas coberteiras
DULL = srgb('#18181b')     # barriga, mais fosca
BEAK = srgb('#0e0e10')
BEAK_HI = srgb('#3a3b40')  # luz na cumeeira do bico (o arco aparece de longe)
LEG = srgb('#151516')
IRIS = srgb('#2a1d16')     # olho castanho muito escuro


def _head_surface():
    """A cabeça lisa, sem relevo: para achar o olho na superfície."""
    return bd.surfaces(SPEC)['head']


def _eye_point():
    head = _head_surface()
    v = head.v_at(0.241, axis=2)
    P, n = head.base(np.array([0.70]), np.array([v]))
    return tuple(P[0] - n[0] * 0.0015)


EYE = _eye_point()
EYE_R = 0.0055


def beak_points():
    base, fwd, up = bd.beak_frame(SPEC)
    return base, fwd, up


def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R, bulge=0.5, socket=0.25, lid=0.2)
    base, fwd, up = beak_points()
    # testa alta: o calombo sobe logo atrás da base do bico
    h = h + blob(P, (0.0, base.y + 0.03, base.z - 0.017), 0.015, 0.006, mirror=False)
    # arcada discreta sobre o olho
    h = h + ridge(P, (EYE[0] - 0.002, EYE[1] + 0.0065, EYE[2] - 0.006), (EYE[0] - 0.003, EYE[1] + 0.006, EYE[2] + 0.007), 0.003, 0.0012)
    # bochecha cheia embaixo do olho
    h = h + blob(P, (EYE[0], EYE[1] - 0.012, EYE[2] - 0.004), 0.008, 0.0015)
    return h


def beak_disp(U, V, P):
    base, fwd, up = beak_points()
    L = SPEC['beak']['length']
    g = SPEC['beak']['gape']
    a = base + fwd * 0.002 - up * 0.003
    b = base + fwd * L * g - up * (SPEC['beak']['drop'] * g * g + 0.002)
    h = groove(P, (0.0095, a.y, a.z), (0.004, b.y, b.z), 0.0016, 0.0012)
    # o arco do bico: o lado de cima estufa no meio e a mandíbula de baixo fica quase reta
    # (o kit afina o bico rápido demais: o corvo tem o bico grosso até perto da ponta)
    top = np.exp(-((U - 0.5) / 0.2) ** 2)
    body = np.sin(np.pi * np.clip(V, 0, 1) * 0.92) ** 0.7
    h = h + body * (0.0035 * top + 0.0016)
    # cumeeira: um filete em cima, da testa até a ponta
    top0 = base + up * SPEC['beak']['radius'] * SPEC['beak']['height'] * 0.85
    top1 = base + fwd * L * 0.8 - up * (SPEC['beak']['drop'] * 0.64 - 0.004)
    h = h + ridge(P, (0.0, top0.y, top0.z), (0.0, top1.y, top1.z), 0.0022, 0.0009, mirror=False)
    # narina (escondida pelas cerdas, mas deixa a cova)
    n = base + fwd * 0.012 + up * 0.004
    return h + blob(P, (0.006, n.y, n.z), 0.0025, -0.0008)


RELIEF = dict(head=dict(disp=head_disp), beak=dict(disp=beak_disp))


# ---------- pintura ----------
def plumage(U, V, seed, sheen=0.6):
    """Preto com o brilho azulado em manchas largas (só pintado: o material não tem especular)."""
    cloud = smoothstep(-0.35, 0.65, fbm2(U * 2.2, V * 2.2, 3, seed=seed))
    col = mix(BLACK, SHEEN, (0.25 + 0.6 * cloud) * sheen)
    return mix(col, VIOLET, smoothstep(0.2, 0.7, fbm2(U * 2, V * 2, 2, seed=seed + 11)) * sheen * 0.4)


def paint_body(U, V, P):
    top = 1 - smoothstep(0.12, 0.42, np.abs(U - 0.5))   # 1 nas costas, 0 na barriga
    col = plumage(U, V, 7, 0.35 + 0.45 * top)
    return mix(col, DULL, (1 - top) * 0.4)


def paint_head(U, V, P):
    top = 1 - smoothstep(0.15, 0.45, np.abs(U - 0.5))
    col = plumage(U, V, 9, 0.3 + 0.4 * top)
    # a garganta e as cerdas um pouco mais foscas
    col = mix(col, DULL, (1 - top) * 0.3)
    return paint_eye(col, P, EYE, EYE_R, IRIS, pupil=0.5, ring_col=srgb('#08080a'))


def paint_beak(U, V, P):
    top = np.exp(-((U - 0.5) / 0.08) ** 2)                    # cumeeira
    col = mix(BEAK, BEAK_HI, top * 0.55 * (1 - smoothstep(0.7, 1.0, V)))
    return mix(col, BEAK * 0.7, (np.abs(U - 0.5) > 0.38) * 0.4)   # mandíbula de baixo mais escura


def paint_covert(U, V, P):
    col = plumage(U, V, 3, 0.85)
    col = mix(col, VIOLET * 1.1, smoothstep(0.4, 0.8, fbm2(U * 5, V * 5, 2, seed=13)) * 0.35)
    return mix(col, DULL, (np.abs(U - 0.5) > 0.3) * 0.45)       # por baixo, fosco


def paint_leg(U, V, P):
    col = LEG * (0.9 + 0.25 * fbm2(U * 6, V * 30, 2, (6, None), 5))[..., None]
    thigh = 1 - smoothstep(0.08, 0.18, V)                       # a coxa é de pena
    return mix(col, plumage(U, V, 17, 0.3), thigh)


def paint_toe(U, V, P):
    return mix(LEG, srgb('#2c2a28'), smoothstep(0.86, 0.95, V))   # unha


FINGER_FROM = 0.7
FINGER_ENDS = (0.9, 0.955, 0.99, 0.975, 0.93)   # da pena de trás à da frente: as do meio são as mais compridas


def wing_alpha(U, V, taper=0.3, point=0.45):
    """
    A asa do kit 1 sem os dedos, e os dedos à mão: cinco primárias separadas por fendas largas, cada
    uma afinando e com a ponta redonda, de comprimentos diferentes (o contorno da ponta fica em arco).
    """
    plain = bird.wing_alpha(U, V, taper=taper, point=point, scallops=14, fingers=0, round_tip=0.0)
    chord = 1 - taper * U ** 1.6
    lead = point + (1 - point) * chord
    trail = point * (1 - chord) + 0.02
    n = len(FINGER_ENDS)
    s = (V - trail) / np.maximum(lead - trail, 1e-4)
    j = np.clip(np.floor(s * n), 0, n - 1).astype(int)
    fx = s * n - j - 0.5
    end = np.asarray(FINGER_ENDS)[j]
    half = 0.5 - 0.14 * smoothstep(FINGER_FROM, FINGER_FROM + 0.1, U) - 0.06 * smoothstep(FINGER_FROM, 1.0, U)
    half = half * np.sqrt(np.clip((end - U) / 0.05, 0, 1))
    finger = (s >= 0) & (s <= 1) & (np.abs(fx) < half)
    return np.where(U < FINGER_FROM, plain, finger.astype(float))


def paint_wing(U, V):
    col = plumage(U, V, 3, 0.75)
    # rêmiges: a haste e a borda de cada pena, e o roxo mais forte nas secundárias
    x = U * 14
    f = x - np.floor(x)
    col = col * (0.82 + 0.25 * smoothstep(0.0, 0.8, 1 - f))[..., None]
    col = mix(col, srgb('#0a0a0c'), (np.abs(f - 0.25) < 0.025) * (V < 0.6) * 0.6)
    col = mix(col, VIOLET, (1 - smoothstep(0.3, 0.6, U)) * 0.25)
    return col, wing_alpha(U, V)


def paint_tail(U, V):
    col = plumage(U, V, 5, 0.7)
    x = U * 6
    f = x - np.floor(x)
    col = col * (0.85 + 0.2 * (1 - np.abs(f - 0.5) * 2))[..., None]
    return col, bird.tail_alpha(U, V, fan=0.5, feathers=6, round_tip=0.75)


PAINT = dict(body=paint_body, head=paint_head, beak=paint_beak, covert=paint_covert, leg=paint_leg, toe=paint_toe)
PLATES = dict(wing=paint_wing, tail=paint_tail, wing_height=lambda U, V: bd.remige_height(U, V, 14),
              tail_height=lambda U, V: bd.tail_height(U, V, 6))


def plume_alpha(U, V, seed=0):
    """Variante 0: cerdas (haste e barbas soltas); 1: pena solta de ponta redonda."""
    if seed == 0:
        return bd.feather_alpha(U, V, seed, lacy=0.75)
    return bd.feather_alpha(U, V, seed)


def main():
    parts = bd.surfaces(SPEC, RELIEF)
    body, head, leg = parts['body'], parts['head'], parts['leg']
    v_bristle = head.v_at(0.262, axis=2)
    v_throat = head.v_at(0.2, axis=2)
    plumes = [
        # cerdas nasais: deitadas para a frente sobre a base do bico
        bd.tufts(head, [(0.5, v_bristle, 1.0), (0.57, v_bristle - 0.01, 0.85)],
                 0.018, 0.012, variant=0, flow=1, lift=0.0, droop=0.0, sink=0.002),
        # penas soltas da garganta (o corvo arrepia a garganta)
        bd.tufts(head, [(0.03, v_throat, 1.0), (0.1, v_throat + 0.06, 0.8), (0.97, v_throat - 0.04, 0.9)],
                 0.04, 0.026, variant=1, flow=-1, lift=0.3, droop=0.5, sink=0.004, mirror=False),
        # calças: penas da coxa caindo sobre a perna
        bd.tufts(leg, [(0.5, 0.06, 1.0), (0.2, 0.05, 0.8)], 0.035, 0.024, variant=1, flow=1, lift=0.25, droop=0.5, sink=0.004,
                 mirror=False),
    ]
    dark = BLACK * 0.8
    bd.finish('crow', SPEC, parts, PAINT, PLATES, plumes=plumes, plume_colors=[(dark, BLACK * 0.9), (dark, mix(BLACK, SHEEN, 0.4))],
              plume_alpha=plume_alpha, fill=tuple(BLACK), pose=bd.folded_pose(pitch=18))


main()
