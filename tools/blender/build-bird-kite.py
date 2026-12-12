"""
Milhafre (tobi, o milhafre-preto do Japão): rapina castanho-escura de cabeça mais clara e riscada,
asas longas com as pontas abertas em dedos e uma janela clara na base delas, cauda longa com um
entalhe raso. Nunca pousa no jogo: plana alto em círculos sobre o litoral e as colinas.

Kit 2 (lib/bird_detail.py): corpo, pescoço e cabeça lisos, com as penas no normal map e as bordas
ruivas das penas pintadas sobre as mesmas escamas; cabeça de rapina com a arcada forte por cima do
olho e a máscara escura atrás dele; bico em gancho com a cera amarela e a narina; asa com o braço das
coberteiras (a faixa clara em cima, as coberteiras ruivas embaixo) sobre a placa das rêmiges, com os
seis dedos da ponta e a janela clara; cauda barrada com o entalhe raso; calções de pena e tarsos
curtos amarelos com escamas, dedos com garras curvas e pretas.

As pernas e os dedos são do próprio script: a perna do kit desce em proporções da altura do quadril
e, numa ave de perna curta como esta (quadril a 0,1 m), os anéis se cruzam.

Rodar:  npm run assets:build -- bird-kite
Gera:   assets-src/bird-kite.blend, assets-src/textures/bird-kite.png e -normal.png,
        docs/previews/bird-kite.png (-clay, -head), frontend/public/assets/models/bird-kite.glb,
        frontend/src/data/bird-kite-skeleton.json

Espaço do jogo: x = direita, y = cima, z = frente. Metros. Em pé na origem, asas abertas.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import bird, bird_detail as bd  # noqa: E402
from lib.bird_detail import blob, eye_relief, groove, paint_eye, ridge, seg_dist  # noqa: E402
from lib.mesh import ring, ring_vs  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import fbm2, mix, smoothstep, srgb  # noqa: E402

# Comprimento 0,6 m, envergadura 1,5 m. Os anéis que fazem os ossos (o do meio do corpo, neck[0],
# neck[2]) e o ombro, o pulso, o quadril e a base da cauda são os do kit 1.
SPEC = dict(
    body=[(-0.165, 0.152, 0.012, 0.010, 0.010), (-0.13, 0.151, 0.034, 0.028, 0.030), (-0.08, 0.149, 0.056, 0.046, 0.054),
          (0.0, 0.147, 0.070, 0.058, 0.066), (0.06, 0.152, 0.066, 0.056, 0.066), (0.105, 0.160, 0.048, 0.044, 0.052),
          (0.132, 0.167, 0.022, 0.022, 0.026)],
    neck=[
        (0.095, 0.163, 0.042, 0.042, 0.048), (0.135, 0.18, 0.035, 0.036, 0.038), (0.165, 0.192, 0.033, 0.040, 0.034),
        (0.183, 0.196, 0.029, 0.034, 0.029), (0.196, 0.1955, 0.024, 0.027, 0.023), (0.205, 0.1925, 0.017, 0.019, 0.016),
        (0.211, 0.1915, 0.011, 0.013, 0.010),
    ],
    head=2,
    beak=dict(length=0.026, radius=0.0078, drop=0.0, height=1.45, hook=0.008, gape=0.6),
    wing=dict(shoulder=(0.06, 0.18, 0.04), wrist=0.3, tip=0.69, chord_root=0.22, chord_wrist=0.25, chord_tip=0.21, sweep=0.13,
              covert=0.46, thick=0.05, camber=0.05, droop=0.03),
    tail=dict(base=(0.155, -0.11), length=0.26, width_base=0.08, width_tip=0.2, lift=0.0, vee=0.08),
    legs=dict(hip=(0.035, 0.1, -0.01), radius=0.008, foot=0.04, thigh=2.6, toes=dict(spread=32, back=0.6, radius=0.55)),
    segments=dict(head=(12, 24), beak=(8, 9), leg=(6, 10), toe=(4, 5)),
)

BROWN = srgb('#5a4532')
DARK = srgb('#2a2019')
RUFOUS = srgb('#77583b')
FRINGE = srgb('#9a7650')   # borda ruiva das penas
PALE = srgb('#a8926f')
WINDOW = srgb('#c9b997')
HEAD = srgb('#8a745a')
CERE = srgb('#c9a83a')
BEAK = srgb('#1a1716')
LEG = srgb('#c2a23c')
IRIS = srgb('#4e301a')
CLAW = srgb('#121010')

EYE_R = 0.0055


# ---------- pernas e dedos (do script: ver a docstring) ----------
TROUSER_Y = 0.056      # onde acabam os calções de pena e começa o tarso amarelo


def leg_rings(spec):
    legs = spec['legs']
    hx, hy, hz = legs['hip']
    r = legs['radius']
    t = legs['thigh']
    # (altura, raio, avanço em z): o calção é largo e cai um pouco para trás sobre o tarso
    pts = [(hy + 0.012, r * t * 0.95, 0.0), (hy - 0.005, r * t, -0.002), (0.078, r * t * 0.95, -0.004),
           (0.064, r * t * 0.75, -0.004), (TROUSER_Y, r * 1.35, -0.002), (0.048, r * 1.0, 0.0),
           (0.032, r * 0.95, 0.001), (0.018, r * 1.0, 0.002), (0.010, r * 1.15, 0.002), (0.004, r * 0.9, 0.002)]
    return [ring((hx, y, hz + dz), rr, rr, w={'leg_L': 1}, u_axis=(1, 0, 0), f_axis=(0, 0, 1)) for y, rr, dz in pts]


CLAW_T = 0.86          # fração do dedo onde começa a garra


def toe_rings(spec):
    """Três dedos para a frente e um para trás, cada um terminando numa garra que curva para baixo."""
    legs = spec['legs']
    hx, hy, hz = legs['hip']
    toes = dict(length=legs['foot'], spread=28, back=0.5, radius=0.6)
    toes.update(legs.get('toes', {}))
    r = legs['radius'] * toes['radius']
    out = []
    for ang, length in ((-toes['spread'], 0.85), (0, 1.0), (toes['spread'], 0.85), (180, toes['back'])):
        a = math.radians(ang)
        d = Vector((math.sin(a), 0, math.cos(a)))
        L = toes['length'] * length
        # (fração do comprimento, altura, raio): dedo com almofadas, garra grossa na base e fina na ponta
        prof = [(0.0, 0.010, r * 1.3), (0.35, 0.0075, r * 1.05), (0.65, 0.0068, r * 1.0), (CLAW_T, 0.0068, r * 0.75),
                (0.97, 0.0058, r * 0.5), (1.06, 0.0025, r * 0.28), (1.1, 0.0004, r * 0.06)]
        side = d.cross(Vector((0, 1, 0))).normalized()
        out.append([ring(tuple(Vector((hx, y, hz)) + d * L * f), rr, rr * 0.85, w={'leg_L': 1}, u_axis=tuple(side),
                         f_axis=(0, 1, 0)) for f, y, rr in prof])
    return out


def leg_surfaces(spec, paint_mask):
    rr = leg_rings(spec)
    cols, rows = spec['segments']['leg']
    length, girth = bd.ring_lengths(rr)
    feathers = bd.feather_micro(length, girth, size=0.008, depth=0.0005, flow=1, seed=21)
    scutes = bd.scutes_micro(length, girth, size=0.0035)
    split = ring_vs(rr)[4]

    def micro(U, V, P):
        k = smoothstep(split - 0.04, split + 0.02, V)
        return feathers(U, V, P) * (1 - k) + scutes(U, V, P) * k

    leg = Surface(rr, bd.RECT['leg'], cols, rows, micro=micro, cap_start=True, cap_end=True)
    toes = []
    cols, rows = spec['segments']['toe']
    for tr in toe_rings(spec):
        length, girth = bd.ring_lengths(tr)
        toes.append(Surface(tr, bd.RECT['toe'], cols, rows, micro=bd.scutes_micro(length, girth, size=max(girth / 5, 0.0015)),
                            cap_start=True, cap_end=True))
    paint_mask['leg_split'] = split
    paint_mask['claw'] = ring_vs(toe_rings(spec)[1])[3]
    return leg, toes


MASK = {}


# ---------- bico (do script: o cone do kit afina cedo demais para um bico de rapina) ----------
# (fração do comprimento, largura, altura de cima, altura de baixo), em frações do raio: alto e
# estreito, cheio até o meio; depois o gancho, com a mandíbula de baixo acabando antes.
BEAK_PROFILE = [(0.0, 1.0, 1.05, 0.95), (0.15, 1.0, 1.05, 0.9), (0.3, 0.92, 1.0, 0.8), (0.45, 0.8, 0.92, 0.65),
                (0.6, 0.66, 0.82, 0.5), (0.72, 0.52, 0.72, 0.36), (0.82, 0.4, 0.62, 0.22), (0.9, 0.28, 0.5, 0.12),
                (0.96, 0.15, 0.3, 0.08), (1.0, 0.04, 0.06, 0.03)]


def beak_rings(spec):
    beak = spec['beak']
    base, fwd, up = bd.beak_frame(spec)
    r, hgt = beak['radius'], beak.get('height', 1.0)
    start = base - fwd * r * 0.8          # a base entra na cabeça
    L = beak['length'] + r * 0.8
    out = []
    for t, w, top, bottom in BEAK_PROFILE:
        # a ponta curva para baixo e para trás: o gancho
        hook = beak['hook'] * smoothstep(0.5, 1.0, t) ** 1.6
        c = start + fwd * L * (t - 0.1 * smoothstep(0.8, 1.0, t) ** 2) - up * hook
        ref = r * hgt
        out.append(ring(tuple(c), max(r * w, 0.0004), max(ref * top, 0.0004), w={'head': 1}, rz_back=max(ref * bottom, 0.0004),
                        u_axis=(1, 0, 0), f_axis=tuple(up)))
    return out


def beak_surface(spec):
    cols, rows = spec['segments']['beak']
    return Surface(beak_rings(spec), bd.RECT['beak'], cols, rows, disp=beak_disp, cap_end=True)


# ---------- pontos da cabeça (na superfície lisa) ----------
def _head_point(head, u, z):
    v = head.v_at(z, axis=2)
    P, _ = head.base(np.array([u]), np.array([v]))
    return tuple(float(x) for x in P[0])


_HEAD0 = bd.surfaces(SPEC)['head']
# u = 0,5 é o alto da cabeça e 0,75 o lado esquerdo: o olho fica a uns 30 graus acima do meio do lado
EYE = _head_point(_HEAD0, 0.668, 0.193)
BROW = (_head_point(_HEAD0, 0.642, 0.184), _head_point(_HEAD0, 0.648, 0.2035))
MASK_END = _head_point(_HEAD0, 0.71, 0.168)          # a mancha escura vai do olho até a orelha
del _HEAD0


def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R, bulge=0.35, socket=0.3)
    # arcada forte por cima do olho, que dá o olhar de rapina
    h = h + ridge(P, BROW[0], BROW[1], 0.0028, 0.0032)
    h = h + blob(P, (0.0, 0.226, 0.178), 0.016, -0.0012, mirror=False)    # o alto achatado da cabeça
    h = h + blob(P, (0.022, 0.178, 0.19), 0.008, 0.0009)                   # bochecha
    return h


def beak_disp(U, V, P):
    base, fwd, up = bd.beak_frame(SPEC)
    beak = SPEC['beak']
    L, r = beak['length'], beak['radius']
    s = np.einsum('...k,k->...', P - np.array(base), np.array(fwd)) / L
    # a cera: uma luva grossa na base, com a borda marcada
    h = 0.0006 * (1 - smoothstep(0.24, 0.3, s)) * smoothstep(-0.2, 0.0, s)
    nostril = base + fwd * L * 0.13 + up * r * 0.35
    h = h + blob(P, (r * 0.72, nostril.y, nostril.z), 0.0016, -0.0009)
    # a comissura (a linha da boca), do canto até o meio do bico
    a = base - up * r * 0.6
    b = base + fwd * L * beak['gape'] - up * r * 0.9 - Vector((0, beak['drop'] * 0.4, 0))
    return h + groove(P, (r * 0.9, a.y, a.z), (r * 0.5, b.y, b.z), 0.0012, 0.0009)


RELIEF = dict(head=dict(disp=head_disp), beak=dict(disp=beak_disp))


# ---------- pintura ----------
_BODY_RINGS = bd.ring_lengths(bd.body_rings(SPEC))
_HEAD_RINGS = bd.ring_lengths(bd.neck_rings(SPEC))


def fringes(U, V, lg, flow, seed):
    """Borda das penas (0 a 1), nas mesmas escamas do normal map padrão do kit."""
    length, girth = lg
    size = max(girth / 10, 0.004)
    cols = max(6, int(round(girth / size)))
    s = bd.feather_scales(U, V, cols, length / (size * 0.8), flow, seed)
    return smoothstep(0.62, 0.8, s) * (1 - smoothstep(0.86, 0.95, s))


def plumage(U, V, seed, amount=0.6):
    """Castanho com manchas mais ruivas."""
    return mix(BROWN, RUFOUS, smoothstep(-0.2, 0.5, fbm2(U * 4, V * 4, 3, seed=seed)) * amount)


def streaks(U, V, count, seed, width=0.2):
    """Riscas escuras ao comprido (nas hastes das penas), quebradas pelo ruído."""
    s = np.abs(np.sin(U * np.pi * count + fbm2(U * 6, V * 3, 2, seed=seed) * 3)) < width
    broken = smoothstep(-0.35, 0.05, fbm2(U * count * 0.5, V * 5, 2, seed=seed + 1))
    return s * broken


def drops(U, V, count, seed):
    """Riscas curtas em gota (a haste escura de cada pena), espalhadas em fileiras desencontradas."""
    rows = count * 1.2
    y = V * rows
    row = np.floor(y)
    x = U * count + 0.5 * np.mod(row, 2) + 0.3 * fbm2(row, row * 0.37, 1, seed=seed)
    fx, fy = x - np.floor(x) - 0.5, y - row
    shape = np.exp(-(fx / (0.07 + 0.08 * fy)) ** 2) * smoothstep(0.1, 0.35, fy) * (1 - smoothstep(0.75, 0.95, fy))
    return shape * smoothstep(-0.4, 0.0, fbm2(np.floor(x), row, 1, seed=seed + 2))


def paint_body(U, V, P):
    col = plumage(U, V, 7)
    under = smoothstep(0.22, 0.4, np.abs(U - 0.5))                  # 0 nas costas, 1 na barriga
    col = mix(col, RUFOUS * 1.08, under * 0.55)
    # costas: penas castanho-escuras de borda ruiva; barriga: riscas escuras nas hastes
    patchy = smoothstep(-0.3, 0.3, fbm2(U * 7, V * 7, 2, seed=41))
    col = mix(col, FRINGE, fringes(U, V, _BODY_RINGS, -1, 0) * (1 - under * 0.7) * patchy * 0.4)
    col = mix(col, DARK, streaks(U, V, 26, 11) * under * smoothstep(0.2, 0.4, V) * 0.6)
    # o peito clareia para emendar com a cabeça; sob a cauda, as coberteiras mais claras
    col = mix(col, HEAD, smoothstep(0.78, 1.0, V) * 0.45)
    col = mix(col, PALE, (1 - smoothstep(0.08, 0.25, V)) * under * 0.4)
    return col


def paint_head(U, V, P):
    z = P[..., 2]
    # o pescoço castanho clareia para a cabeça cinza-parda, toda riscada de escuro
    col = mix(BROWN, HEAD, smoothstep(0.12, 0.165, z)) * (0.92 + 0.16 * fbm2(U * 6, V * 6, 2, seed=9))[..., None]
    col = mix(col, FRINGE, fringes(U, V, _HEAD_RINGS, 1, 7) * (1 - smoothstep(0.13, 0.16, z)) * 0.45)
    col = mix(col, DARK, streaks(U, V, 20, 13, 0.14) * 0.32)
    col = mix(col, PALE * 1.08, smoothstep(0.32, 0.46, np.abs(U - 0.5)) * smoothstep(0.15, 0.19, z) * 0.55)   # garganta
    # máscara escura atrás do olho e a sombra da arcada
    mask = np.exp(-(seg_dist(P, EYE, MASK_END) / 0.0075) ** 2)
    col = mix(col, DARK, np.clip(mask * 1.2, 0, 1) * 0.75)
    col = mix(col, DARK, np.exp(-(seg_dist(P, BROW[0], BROW[1]) / 0.0035) ** 2) * 0.5)
    # o canto da boca amarelo, junto da cera
    base, fwd, up = bd.beak_frame(SPEC)
    gape = base - up * SPEC['beak']['radius'] * 0.6 - fwd * 0.004
    col = mix(col, CERE, np.exp(-(seg_dist(P, (0.009, gape.y, gape.z - 0.004), (0.006, gape.y, gape.z + 0.004)) / 0.0025) ** 2))
    return paint_eye(col, P, EYE, EYE_R, IRIS, pupil=0.42, ring_col=DARK)


def paint_beak(U, V, P):
    base, fwd, up = bd.beak_frame(SPEC)
    beak = SPEC['beak']
    s = np.einsum('...k,k->...', P - np.array(base), np.array(fwd)) / beak['length']
    col = mix(CERE, srgb('#3a3632'), smoothstep(0.27, 0.31, s))     # a cera amarela, depois o bico córneo
    col = mix(col, BEAK, smoothstep(0.4, 0.75, s))                    # e a ponta do gancho preta
    nostril = base + fwd * beak['length'] * 0.13 + up * beak['radius'] * 0.35
    hole = blob(P, (beak['radius'] * 0.72, nostril.y, nostril.z), 0.0011, 1.0)
    return mix(col, BEAK, np.clip(hole * 1.5, 0, 1))


def paint_covert(U, V, P):
    col = plumage(U, V, 3) * (0.9 + 0.12 * fbm2(U * 14, V * 22, 2, seed=37))[..., None]
    below = smoothstep(0.26, 0.36, np.abs(U - 0.5))
    # em cima, a faixa clara em diagonal das coberteiras, do pulso para o corpo
    bar = np.exp(-((U - (0.38 + 0.06 * V)) / 0.055) ** 2) * smoothstep(0.03, 0.15, V) * (1 - smoothstep(0.5, 0.62, V))
    col = mix(col, PALE * 1.08, bar * (1 - below) * 0.85)
    # embaixo, as coberteiras ruivas riscadas; a borda da frente escura
    col = mix(col, mix(RUFOUS * 1.1, DARK, drops(V, U, 14, 17) * 0.6), below * 0.8)
    return mix(col, DARK, np.exp(-((U - 0.75) / 0.05) ** 2) * 0.35)


def paint_leg(U, V, P):
    split = MASK['leg_split']
    feather = plumage(U, V * 3, 19) * (1 - 0.25 * streaks(U, V, 10, 23))[..., None]
    tarsus = LEG * (0.92 + 0.12 * fbm2(U * 6, V * 30, 2, (6, None), 5))[..., None]
    return mix(feather, tarsus, smoothstep(split - 0.02, split + 0.02, V))


def paint_toe(U, V, P):
    return mix(LEG, CLAW, smoothstep(MASK['claw'] - 0.03, MASK['claw'] + 0.02, V))


def paint_wing(U, V):
    wing = SPEC['wing']
    hand = smoothstep(wing['wrist'] / wing['tip'] - 0.04, wing['wrist'] / wing['tip'] + 0.04, U)
    col = plumage(U, V, 3, 0.4) * 0.85
    flight = 1 - smoothstep(0.5, 0.6, V)                              # rêmiges atrás, coberteiras na frente
    # rêmiges: barras finas e apagadas, mais escuras nas primárias
    # cada rêmige com as suas barras retas, desencontradas das vizinhas
    phase = np.mod(np.floor(U * 16) * 2.399, 2 * np.pi)
    bars = 0.9 + 0.1 * smoothstep(0.1, 0.5, np.sin(V * 48 + phase))
    col = mix(col, col * bars[..., None] * (0.85 - 0.15 * hand)[..., None], flight)
    # a janela clara na base das primárias (vista de baixo, como uma placa pálida e barrada)
    window = smoothstep(0.5, 0.6, U) * (1 - smoothstep(0.74, 0.86, U)) * smoothstep(0.06, 0.2, V) * flight
    window = window * (0.75 + 0.25 * fbm2(U * 20, V * 6, 2, seed=31))
    col = mix(col, WINDOW * bars[..., None], np.clip(window, 0, 1) * 0.5)
    # na frente, as coberteiras de baixo, ruivas e riscadas
    under = mix(RUFOUS * 1.05, DARK, drops(V, U, 12, 29) * 0.55)
    col = mix(col, under, (1 - flight) * (1 - hand * 0.6) * 0.7)
    # pontas dos dedos bem escuras, e as hastes das penas
    col = mix(col, DARK, smoothstep(0.8, 0.92, U) * 0.85)
    quill = (np.abs(np.sin(U * np.pi * 16)) < 0.1) & (V < 0.55)
    col = mix(col, col * 0.72, quill)
    return col, bird.wing_alpha(U, V, taper=0.3, point=0.55, scallops=16, fingers=6, finger_from=0.68, round_tip=0.05)


def paint_tail(U, V):
    col = plumage(U, V, 5, 0.7) * 1.05
    # barras finas e apagadas, a ponta mais escura com a beirada clara
    col = col * (0.88 + 0.12 * (np.sin(V * 40 + np.abs(U - 0.5) * 3) > 0))[..., None]
    col = mix(col, DARK, (1 - smoothstep(0.08, 0.3, V)) * 0.45)
    col = mix(col, PALE, (1 - smoothstep(0.05, 0.09, V)) * 0.35)
    shaft = np.abs(np.sin(U * np.pi * 12)) < 0.07
    col = mix(col, col * 0.75, shaft & (V > 0.1))
    return col, bird.tail_alpha(U, V, fan=0.25, feathers=6, notch=0.18, round_tip=0.0)


PAINT = dict(body=paint_body, head=paint_head, beak=paint_beak, covert=paint_covert, leg=paint_leg, toe=paint_toe)
PLATES = dict(wing=paint_wing, tail=paint_tail, wing_height=lambda U, V: bd.remige_height(U, V, 16),
              tail_height=lambda U, V: bd.tail_height(U, V, 12))


def main():
    parts = bd.surfaces(SPEC, RELIEF)
    parts['leg'], parts['toes'] = leg_surfaces(SPEC, MASK)
    parts['beak'] = beak_surface(SPEC)
    leg = parts['leg']
    plumes = [
        # penas soltas dos calções, caindo sobre o tarso
        bd.tufts(leg, [(0.5, 0.32, 1.0), (0.22, 0.36, 0.9), (0.8, 0.3, 0.85), (0.02, 0.33, 0.8)],
                 0.028, 0.016, variant=0, flow=1, lift=0.18, droop=0.6, sink=0.003, mirror=False),
    ]
    print(f'BIRD_KITE olho={tuple(round(x, 4) for x in EYE)} arcada={[tuple(round(x, 4) for x in b) for b in BROW]}')
    bd.finish('kite', SPEC, parts, PAINT, PLATES, plumes=plumes,
              plume_colors=[(BROWN, RUFOUS * 1.1)], fill=tuple(BROWN), pose=bd.folded_pose(pitch=25))


main()
