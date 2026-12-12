"""
Garça (daisagi, a garça-branca-grande dos lagos e arrozais do Japão): toda branca, pescoço muito
comprido e fino em curva, bico longo e reto amarelo, pernas longas e pretas, asas largas e
arredondadas. Fica parada na água rasa das terras baixas e levanta voo devagar. Na época da cria,
as plumas compridas e rendadas das costas caem sobre a cauda.

Kit 2 (lib/bird_detail.py): corpo, pescoço e cabeça lisos, com as penas no normal map; olho em volume
com a pele nua (lore) até o bico; bico com a comissura; asa com o braço das coberteiras sobre a placa
das rêmiges; pernas com joelho e escamas, quatro dedos compridos; plumas nas costas e no peito.

Rodar:  npm run assets:build -- bird-heron
Gera:   assets-src/bird-heron.blend, assets-src/textures/bird-heron.png e -normal.png,
        docs/previews/bird-heron.png (-clay, -head), frontend/public/assets/models/bird-heron.glb,
        frontend/src/data/bird-heron-skeleton.json

Espaço do jogo: x = direita, y = cima, z = frente. Metros. Em pé na origem, asas abertas.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import bird, bird_detail as bd  # noqa: E402
from lib.bird_detail import blob, eye_relief, groove, paint_eye, seg_dist  # noqa: E402
from lib.textures import fbm2, mix, smoothstep, srgb  # noqa: E402

# Em pé chega a 0,9 m; envergadura 1,45 m; quadril a 0,45 m do chão.
# O pescoço sobe do peito em S: para a frente, recua um pouco e sobe até a cabeça.
# Os anéis que fazem os ossos (o do meio do corpo, neck[0], neck[5]) são os do kit 1.
SPEC = dict(
    body=[(-0.215, 0.505, 0.012, 0.010, 0.010), (-0.17, 0.502, 0.040, 0.034, 0.038), (-0.10, 0.498, 0.062, 0.056, 0.064),
          (0.0, 0.495, 0.074, 0.068, 0.080), (0.08, 0.502, 0.068, 0.062, 0.074), (0.14, 0.515, 0.050, 0.046, 0.054),
          (0.175, 0.528, 0.024, 0.024, 0.026)],
    neck=[
        (0.13, 0.525, 0.04, 0.042), (0.195, 0.595, 0.027, 0.03), (0.215, 0.675, 0.02, 0.022), (0.195, 0.755, 0.017, 0.019),
        (0.185, 0.825, 0.016, 0.018), (0.2, 0.872, 0.019, 0.021), (0.225, 0.887, 0.0215, 0.022, 0.020),
        (0.252, 0.888, 0.019, 0.020, 0.018), (0.276, 0.884, 0.013, 0.014, 0.012), (0.288, 0.882, 0.010, 0.010),
    ],
    head=5,
    beak=dict(length=0.12, radius=0.0105, drop=0.010, height=1.25, gape=0.55),
    wing=dict(shoulder=(0.06, 0.545, 0.06), wrist=0.3, tip=0.665, chord_root=0.22, chord_wrist=0.25, chord_tip=0.2, sweep=0.03,
              covert=0.5, thick=0.035, camber=0.06, droop=0.02),
    tail=dict(base=(0.5, -0.17), length=0.11, width_base=0.06, width_tip=0.11, lift=0.0, vee=0.1),
    legs=dict(hip=(0.035, 0.45, -0.01), radius=0.0075, foot=0.075, thigh=2.6, toes=dict(spread=30, back=0.45, radius=0.55)),
    segments=dict(head=(12, 26)),
)

EYE = (0.0175, 0.893, 0.246)
EYE_R = 0.0052

WHITE = srgb('#f0ede4')   # branco levemente quente
SHADE = srgb('#b3bac6')   # sombra azul-acinzentada das penas
BEAK = srgb('#d6aa36')
BEAK_TIP = srgb('#7d5d24')
LORE = srgb('#b8c25a')    # pele amarelo-esverdeada entre o olho e o bico
LEG = srgb('#1a1a1c')
IRIS = srgb('#d9c34a')


def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R, bulge=0.45)
    h = h + blob(P, (0.0, 0.905, 0.215), 0.016, 0.002, mirror=False)     # alto da cabeça
    h = h + blob(P, (0.012, 0.886, 0.262), 0.007, -0.0012)                # lore afundado
    return h


def beak_disp(U, V, P):
    base, fwd, up = bd.beak_frame(SPEC)
    L = SPEC['beak']['length']
    a = base + fwd * 0.004 - up * 0.001
    b = base + fwd * L * SPEC['beak']['gape'] - up * 0.0005
    return groove(P, (0.009, a.y, a.z), (0.004, b.y, b.z), 0.0016, 0.0012) + groove(P, (0.0, base.y + 0.009, base.z + 0.004),
                                                                                  (0.0, base.y + 0.006, base.z + 0.03), 0.002, 0.0006, mirror=False)


RELIEF = dict(head=dict(disp=head_disp), beak=dict(disp=beak_disp))


def plumage(U, V, seed, amount=0.25):
    cloud = smoothstep(-0.1, 0.6, fbm2(U * 4, V * 4, 3, seed=seed)) * amount
    return mix(WHITE, SHADE, np.clip(cloud, 0, 1))


def paint_body(U, V, P):
    col = plumage(U, V, 7)
    return mix(col, SHADE, smoothstep(0.25, 0.5, np.abs(U - 0.5)) * 0.25)   # barriga em sombra


def paint_head(U, V, P):
    col = plumage(U, V, 9, 0.18)
    col = mix(col, SHADE, smoothstep(0.3, 0.5, np.abs(U - 0.5)) * 0.25)     # garganta em sombra
    base, _, _ = bd.beak_frame(SPEC)
    lore = np.exp(-(seg_dist(P, EYE, (0.009, base.y + 0.002, base.z)) / 0.0045) ** 2)
    col = mix(col, LORE, np.clip(lore * 1.3, 0, 1))
    return paint_eye(col, P, EYE, EYE_R, IRIS, pupil=0.4, ring_col=LORE * 0.8)


def paint_beak(U, V, P):
    col = mix(BEAK, BEAK_TIP, smoothstep(0.65, 1.0, V))
    return mix(col, BEAK * 0.6, (np.abs(U - 0.5) > 0.38) * 0.3)   # embaixo um pouco mais escuro


def paint_covert(U, V, P):
    col = plumage(U, V, 3, 0.2)
    return mix(col, SHADE, (np.abs(U - 0.5) > 0.3) * 0.35)       # por baixo, em sombra


def paint_leg(U, V, P):
    return LEG * (0.9 + 0.2 * fbm2(U * 6, V * 30, 2, (6, None), 5))[..., None]


def paint_toe(U, V, P):
    return mix(LEG, srgb('#3a3632'), smoothstep(0.85, 0.95, V))   # unha


def paint_wing(U, V):
    col = plumage(U, V, 3, 0.15)
    quill = (np.abs(np.sin(U * np.pi * 13)) < 0.10) & (V < 0.6)
    col = mix(col, SHADE * 0.95, quill * 0.5)
    return col, bird.wing_alpha(U, V, taper=0.3, point=0.5, scallops=13, fingers=0, round_tip=0.22)


def paint_tail(U, V):
    col = plumage(U, V, 5, 0.2)
    return col, bird.tail_alpha(U, V, fan=0.4, feathers=6, round_tip=0.7)


PAINT = dict(body=paint_body, head=paint_head, beak=paint_beak, covert=paint_covert, leg=paint_leg, toe=paint_toe)
PLATES = dict(wing=paint_wing, tail=paint_tail, wing_height=lambda U, V: bd.remige_height(U, V, 13))


def lace(U, V, seed=0):
    """Pluma rendada: haste e barbas soltas, mais abertas para a ponta."""
    return bd.feather_alpha(U, V, seed, lacy=0.35 + 0.3 * V.mean())


def main():
    parts = bd.surfaces(SPEC, RELIEF)
    body, head = parts['body'], parts['head']
    plumes = [
        # plumas das costas, caindo sobre a cauda
        bd.tufts(body, [(0.47, 0.62, 1.0), (0.53, 0.6, 0.95), (0.42, 0.55, 0.9), (0.58, 0.55, 0.9), (0.5, 0.5, 0.85)],
                 0.22, 0.05, variant=0, flow=-1, lift=0.12, droop=0.6, sink=0.006, mirror=False),
        # penas soltas na base do pescoço, caindo sobre o peito
        bd.tufts(head, [(0.03, 0.12), (0.97, 0.12), (0.0, 0.18), (0.06, 0.08), (0.94, 0.08)],
                 0.07, 0.03, variant=1, flow=-1, lift=0.25, droop=0.4, mirror=False),
    ]
    bd.finish('heron', SPEC, parts, PAINT, PLATES, plumes=plumes, plume_colors=[(WHITE * 0.9, WHITE), (WHITE * 0.9, WHITE)],
              plume_alpha=lace, fill=tuple(WHITE), pose=bd.folded_pose(pitch=12))


main()
