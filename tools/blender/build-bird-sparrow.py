"""
Pardal (suzume, o pardal-montês das vilas japonesas): bolinha castanha de cauda curta, alto da cabeça
cor de chocolate, bochecha branca com uma mancha preta, babador preto e barriga bege-acinzentada.
Anda em bando no chão da vila, nos arrozais e nos beirais.

Kit 2 (lib/bird_detail.py): corpo rechonchudo (barriga mais funda que as costas), cabeça redonda e
grande, sem pescoço à vista; olho em volume; bico cônico curto e grosso, com a comissura; asa com o
braço das coberteiras (castanho, com as duas barrinhas brancas) sobre a placa das rêmiges; costas
listradas de preto e bege; pernas finas rosadas com quatro dedos; algumas penas soltas nos flancos.
Textura de 256 px (é pequeno e vem em bandos de seis).

As pernas e os dedos são do próprio script: os do kit usam folgas em metros pensadas para aves
grandes (o joelho 2 cm abaixo do quadril, os dedos 1 cm acima do chão), que num pardal de pernas
de 3 cm saem embaralhadas. Aqui as mesmas peças vêm em proporção ao quadril.

Rodar:  npm run assets:build -- bird-sparrow
Gera:   assets-src/bird-sparrow.blend, assets-src/textures/bird-sparrow.png e -normal.png,
        docs/previews/bird-sparrow.png (-clay, -head), frontend/public/assets/models/bird-sparrow.glb,
        frontend/src/data/bird-sparrow-skeleton.json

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
from lib.bird_detail import blob, eye_relief, groove, paint_eye, seg_dist  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402

TEX = 256
BUDGET = 1400

# Comprimento 0,14 m, envergadura 0,21 m, uns 0,08 m de altura; corpo rechonchudo e pernas curtas.
# Os anéis que fazem os ossos (o do meio do corpo, neck[0], neck[2]) são os do kit 1.
SPEC = dict(
    body=[(-0.037, 0.051, 0.006, 0.005, 0.005), (-0.027, 0.049, 0.016, 0.012, 0.015), (-0.013, 0.047, 0.023, 0.018, 0.022),
          (0.003, 0.046, 0.026, 0.020, 0.025), (0.019, 0.047, 0.025, 0.019, 0.024), (0.032, 0.050, 0.019, 0.015, 0.019),
          (0.042, 0.054, 0.010, 0.009, 0.010)],
    neck=[(0.03, 0.053, 0.017, 0.017, 0.019), (0.043, 0.06, 0.0165, 0.016, 0.018), (0.054, 0.064, 0.0165, 0.0165, 0.016),
          (0.063, 0.0635, 0.0145, 0.014, 0.0135), (0.069, 0.0615, 0.010, 0.0095, 0.009), (0.0725, 0.060, 0.0055, 0.0055, 0.005)],
    head=2,
    beak=dict(length=0.011, radius=0.0056, drop=0.0018, height=1.05, gape=0.75),
    wing=dict(shoulder=(0.02, 0.06, 0.02), wrist=0.04, tip=0.085, chord_root=0.052, chord_wrist=0.054, chord_tip=0.042, sweep=0.012,
              covert=0.5, thick=0.06, camber=0.06, droop=0.003),
    tail=dict(base=(0.052, -0.018), length=0.04, width_base=0.016, width_tip=0.03, lift=0.0, vee=0.08),
    legs=dict(hip=(0.011, 0.03, 0.002), radius=0.0022, foot=0.012, toes=dict(spread=26, back=0.7, radius=0.55)),
    segments=dict(body=(12, 10), head=(12, 14), beak=(6, 4), covert=(6, 6), leg=(5, 5), toe=(3, 2)),
)

EYE_R = 0.0028
EYE = (0.0143, 0.0665, 0.062)      # recalculado em main() sobre a superfície da cabeça
EAR = (0.0150, 0.062, 0.055)       # mancha preta da bochecha; idem

BROWN = srgb('#8a5f3c')      # castanho das costas e das asas
CHESTNUT = srgb('#93522c')   # castanho-avermelhado das coberteiras pequenas
CROWN = srgb('#6b3d26')      # chocolate do alto da cabeça
STREAK = srgb('#1e1814')     # riscas pretas das costas
BUFF = srgb('#c8a77c')       # riscas claras das costas
BELLY = srgb('#c9bfae')      # bege-acinzentado
FLANK = srgb('#b39d84')
RUMP = srgb('#8b735a')
CHEEK = srgb('#ece6d8')
BLACK = srgb('#16130f')
BAR = srgb('#e8dcc4')        # barrinhas claras da asa
QUILL = srgb('#4f3a28')      # rêmiges, mais escuras
EDGE = srgb('#a8784c')       # borda ruiva das rêmiges
BEAK = srgb('#26211e')
LEG = srgb('#c09084')        # rosado
IRIS = srgb('#2a1810')


# ---------- pernas e dedos em escala de pardal (ver a docstring) ----------
def leg_rings(spec):
    legs = spec['legs']
    hx, hy, hz = legs['hip']
    r = legs['radius']
    pts = [(hy + 0.004, r * 2.5), (hy - 0.001, r * 2.4), (hy * 0.72, r * 1.5), (hy * 0.6, r * 1.1),
           (hy * 0.45, r * 0.9), (hy * 0.15, r * 0.85), (0.0028, r * 1.0), (0.0012, r * 0.8)]
    return [ring((hx, y, hz), rr, rr, w={'leg_L': 1}, u_axis=(1, 0, 0), f_axis=(0, 0, 1)) for y, rr in pts]


def toe_rings(spec):
    legs = spec['legs']
    hx, hy, hz = legs['hip']
    toes = dict(length=legs['foot'], spread=28, back=0.5, radius=0.6)
    toes.update(legs.get('toes', {}))
    r = legs['radius'] * toes['radius']
    out = []
    for ang, length in ((-toes['spread'], 0.82), (0, 1.0), (toes['spread'], 0.82), (180, toes['back'])):
        a = math.radians(ang)
        d = Vector((math.sin(a), 0, math.cos(a)))
        L = toes['length'] * length
        pts = [Vector((hx, r * 1.1, hz)) + d * L * t + Vector((0, -r * 0.5 * t * t, 0)) for t in (0.0, 0.45, 0.85, 1.0)]
        radii = [r * 1.2, r * 0.9, r * 0.6, r * 0.2]
        out.append([ring(tuple(p), rr, rr * 0.8, w={'leg_L': 1}, u_axis=tuple(d.cross(Vector((0, 1, 0))).normalized()),
                         f_axis=(0, 1, 0)) for p, rr in zip(pts, radii)])
    return out


def own_legs(parts):
    cols, rows = SPEC['segments']['leg']
    rr = leg_rings(SPEC)
    length, girth = bd.ring_lengths(rr)
    parts['leg'] = Surface(rr, bd.RECT['leg'], cols, rows, micro=bd.scutes_micro(length, girth, size=max(girth / 6, 0.0012)),
                           cap_start=True, cap_end=True)
    cols, rows = SPEC['segments']['toe']
    parts['toes'] = []
    for rr in toe_rings(SPEC):
        length, girth = bd.ring_lengths(rr)
        parts['toes'].append(Surface(rr, bd.RECT['toe'], cols, rows, micro=bd.scutes_micro(length, girth, size=max(girth / 5, 0.001)),
                                     cap_start=True, cap_end=True))


def on_head(head, y, z):
    """Ponto da superfície lisa da cabeça, do lado +x, mais perto de (y, z)."""
    U, V = np.meshgrid(np.linspace(0.55, 0.98, 90), np.linspace(0.2, 1.0, 160))
    P, _ = head.base(U, V)
    d = (P[..., 1] - y) ** 2 + (P[..., 2] - z) ** 2 + 1e3 * (P[..., 0] < 0)
    i = np.unravel_index(np.argmin(d), d.shape)
    return tuple(float(c) for c in P[i])


# ---------- relevo ----------
def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R, bulge=0.5, socket=0.25)
    h = h + blob(P, (0.0, 0.079, 0.058), 0.010, 0.0008, mirror=False)    # alto da cabeça redondo
    h = h + blob(P, (0.0, 0.0605, 0.072), 0.004, 0.0004, mirror=False)   # testa sobre o bico
    return h


def beak_disp(U, V, P):
    base, fwd, up = bd.beak_frame(SPEC)
    L = SPEC['beak']['length']
    a = base + fwd * 0.001 - up * 0.0006
    b = base + fwd * L * SPEC['beak']['gape'] - up * 0.0005
    return groove(P, (0.0045, a.y, a.z), (0.0012, b.y, b.z), 0.0007, 0.0004)


def soft_feathers(rings, flow, seed):
    """Penas de contorno miúdas e rasas: o pardal é fofo, as escamas do padrão viram ondas grandes."""
    length, girth = bd.ring_lengths(rings)
    return bd.feather_micro(length, girth, size=max(girth / 18, 0.003), depth=0.00016, flow=flow, seed=seed)


RELIEF = dict(head=dict(disp=head_disp, micro=soft_feathers(bd.neck_rings(SPEC), 1, 7)),
              body=dict(micro=soft_feathers(bd.body_rings(SPEC), -1, 0)),
              beak=dict(disp=beak_disp))


# ---------- pintura ----------
def noise(P, scale, seed):
    return fbm2(np.abs(P[..., 0]) * scale + P[..., 1] * scale * 0.7, P[..., 2] * scale, 2, seed=seed)


def paint_body(U, V, P):
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    side = np.abs(U - 0.5) * 2              # 0 = costas, 1 = barriga
    back = BROWN * (0.9 + 0.2 * noise(P, 160, 7))[..., None]
    # costas listradas: riscas pretas e bege ao longo do corpo, quebradas pelo ruído
    wob = 0.0022 * perlin2(z * 160, x * 260, (None, None), 3)
    s = np.mod((x + wob) / 0.0068, 1.0)
    broken = smoothstep(-0.2, 0.0, fbm2(x * 200, z * 80, 2, seed=11))
    mantle = smoothstep(-0.022, -0.012, z) * (1 - smoothstep(0.02, 0.036, z)) * (1 - smoothstep(0.32, 0.46, side))
    back = mix(back, STREAK, smoothstep(0.32, 0.22, s) * broken * mantle * 0.9)
    back = mix(back, BUFF, ((s > 0.55) & (s < 0.75)) * broken * mantle * 0.7)
    # uropígio liso, castanho-acinzentado, perto da cauda
    back = mix(RUMP, back, smoothstep(-0.024, -0.012, z))
    belly = BELLY * (0.95 + 0.08 * noise(P, 140, 5))[..., None]
    flank = mix(belly, FLANK, (1 - smoothstep(0.55, 0.85, side)) * 0.9)
    flank = mix(flank, srgb('#d8d0c2'), smoothstep(0.85, 1.0, side) * 0.6)       # meio da barriga mais claro
    col = mix(back, flank, smoothstep(0.42, 0.56, side))
    # peito cinza perto do pescoço
    return mix(col, srgb('#b9b2a6'), smoothstep(0.025, 0.04, z) * smoothstep(0.55, 0.8, side) * 0.6)


def paint_head(U, V, P):
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    ex, ey, ez = EYE
    side = np.abs(U - 0.5) * 2               # 0 = nuca e alto da cabeça, 1 = garganta
    base, _, _ = bd.beak_frame(SPEC)
    # fundo: costas castanhas atrás, peito cinza na frente
    col = mix(BROWN * (0.92 + 0.15 * noise(P, 160, 4))[..., None], srgb('#bdb5a8'), smoothstep(0.45, 0.6, side))
    # bochecha e colar brancos
    cheek = smoothstep(ey - 0.0125, ey - 0.0095, y) * smoothstep(0.006, 0.009, x) * smoothstep(ez - 0.024, ez - 0.019, z)
    col = mix(col, CHEEK, cheek)
    # capuz chocolate: do alto da cabeça (logo acima do olho) até a nuca, cobrindo a nuca no meio
    edge = ey + 0.0031 + 0.16 * np.minimum(z - ez, 0) - 0.4 * np.maximum(z - ez, 0)
    cap = smoothstep(edge - 0.0006, edge + 0.0006, y) * smoothstep(ez - 0.03, ez - 0.022, z + 0.4 * (y - ey))
    nape = (1 - smoothstep(0.004, 0.007, x)) * smoothstep(ey - 0.006, ey - 0.002, y) * (1 - smoothstep(ez - 0.012, ez - 0.006, z))
    crown = CROWN * (0.92 + 0.14 * noise(P, 220, 9))[..., None]
    col = mix(col, crown, np.clip(cap + nape * (1 - side), 0, 1))
    # mancha preta no meio da bochecha
    col = mix(col, BLACK, smoothstep(0.0036, 0.0028, np.sqrt((x - EAR[0]) ** 2 + ((y - EAR[1]) * 1.1) ** 2 + (z - EAR[2]) ** 2)))
    # freio preto do bico ao olho
    lore = seg_dist(P, (ex, ey - 0.0004, ez), (0.0045, base.y + 0.0006, base.z - 0.001))
    col = mix(col, BLACK, smoothstep(0.0017, 0.0011, lore))
    # babador preto: do queixo à garganta
    bib = seg_dist(P, (0.0, base.y - 0.003, base.z - 0.004), (0.0, 0.052, 0.047))
    ragged = 0.0008 * perlin2(x * 900, y * 900, (None, None), 13)
    col = mix(col, BLACK, smoothstep(0.0082, 0.0068, bib + ragged) * smoothstep(base.y - 0.0015, base.y - 0.003, y))
    return paint_eye(col, P, EYE, EYE_R, IRIS, pupil=0.55, ring_col=srgb('#0e0a08'))


def paint_beak(U, V, P):
    col = mix(BEAK * 1.6, BEAK, smoothstep(0.0, 0.6, V))
    return mix(col, BEAK * 0.7, smoothstep(0.85, 1.0, V))


def paint_covert(U, V, P):
    # U: 0,25 = borda de trás do braço, 0,5 = em cima, 0,75 = borda da frente; perto de 0 e 1, embaixo
    fe = np.abs(np.sin(V * np.pi * 7 + 0.4 * perlin2(V * 9, U * 9, (None, None), 2)))     # penas ao longo do braço
    col = mix(CHESTNUT, BROWN * 0.85, smoothstep(0.5, 0.62, U) * 0.5)
    # coberteiras médias pretas, de ponta branca (a barrinha de cima)
    med = smoothstep(0.3, 0.34, U) * (1 - smoothstep(0.46, 0.52, U))
    col = mix(col, BLACK * 1.4, med * smoothstep(0.2, 0.7, fe))
    col = mix(col, BAR, smoothstep(0.31, 0.29, U) * smoothstep(0.235, 0.255, U) * (V < 0.8))
    # embaixo: forro cinza-bege
    under = smoothstep(0.2, 0.12, U) + smoothstep(0.8, 0.88, U)
    return mix(col, srgb('#b3a898'), np.clip(under, 0, 1))


def paint_leg(U, V, P):
    col = LEG * (0.92 + 0.16 * fbm2(U * 6, V * 20, 2, (6, None), 5))[..., None]
    return mix(BROWN, col, smoothstep(0.2, 0.32, V))     # coxa emplumada em cima


def paint_toe(U, V, P):
    return mix(LEG, srgb('#4a3a32'), smoothstep(0.8, 0.95, V))   # unha


def paint_wing(U, V):
    wing = SPEC['wing']
    span, wrist = wing['tip'], wing['wrist']
    widest = max(wing['chord_root'], wing['chord_wrist'], wing['chord_tip'])
    x = U * span
    chord = np.where(x <= wrist, wing['chord_root'] + (wing['chord_wrist'] - wing['chord_root']) * x / wrist,
                     wing['chord_wrist'] + (wing['chord_tip'] - wing['chord_wrist']) * (x - wrist) / (span - wrist))
    f = (1 - V) * widest / chord                         # fração da corda a partir da borda da frente
    k = 1 - 0.55 * U ** 1.5
    f_tr = wing['covert'] * k * 0.96                     # onde acaba o braço das coberteiras
    # rêmiges: centro escuro, borda ruiva (a borda de trás de cada pena), mais claras na ponta
    n = 11
    p = np.mod(U * n + 0.15 * perlin2(U * 4, V * 4, (None, None), 1), 1.0)
    col = mix(QUILL, EDGE, smoothstep(0.55, 0.95, p) * 0.8)
    col = mix(col, QUILL * 0.8, smoothstep(0.75, 0.95, U) * 0.4)
    # coberteiras grandes: centro preto, borda castanha e ponta bege de cada pena (a barrinha de baixo)
    inner = 1 - smoothstep(0.5, 0.66, U)
    pg = np.mod(U * 8.5 + 0.1 * perlin2(U * 6, V * 2, (None, None), 4), 1.0)
    tip = f_tr + 0.19 + 0.022 * np.sin(np.pi * pg)
    g = (f > f_tr - 0.05) & (f < tip)
    gc = mix(CHESTNUT, BLACK * 1.4, smoothstep(0.32, 0.22, np.abs(pg - 0.45)) * smoothstep(tip - 0.03, tip - 0.08, f))
    col = mix(col, gc, g * inner)
    col = mix(col, BAR, ((f > tip - 0.045) & (f < tip)) * inner * smoothstep(0.0, 0.15, pg) * smoothstep(1.0, 0.85, pg) * 0.9)
    # na frente (debaixo do braço): castanho
    col = mix(col, CHESTNUT, (f < f_tr - 0.05) * 0.8)
    return col, bird.wing_alpha(U, V, taper=0.42, point=0.5, scallops=10, round_tip=0.12)


def paint_tail(U, V):
    feather = np.abs(np.sin(U * np.pi * 6))
    col = mix(QUILL, BROWN * 1.1, smoothstep(0.3, 1.0, feather) * 0.7)
    col = mix(col, RUMP, smoothstep(0.75, 1.0, V) * 0.6)    # coberteiras na base
    return col, bird.tail_alpha(U, V, fan=0.45, feathers=6, notch=0.05, round_tip=0.25)


PAINT = dict(body=paint_body, head=paint_head, beak=paint_beak, covert=paint_covert, leg=paint_leg, toe=paint_toe)
PLATES = dict(wing=paint_wing, tail=paint_tail, wing_height=lambda U, V: bd.remige_height(U, V, 11))


def main():
    global EYE, EAR
    parts = bd.surfaces(SPEC, RELIEF)
    own_legs(parts)
    head, body = parts['head'], parts['body']
    EYE = on_head(head, 0.0665, 0.0625)
    EYE = (EYE[0] - EYE_R * 0.35, EYE[1], EYE[2])       # o centro do globo fica um pouco para dentro
    EAR = on_head(head, EYE[1] - 0.0068, EYE[2] - 0.0098)
    print(f'SPARROW olho={tuple(round(c, 4) for c in EYE)} bochecha={tuple(round(c, 4) for c in EAR)}')
    plumes = [

        # coberteiras de baixo da cauda, fofas
        bd.tufts(body, [(0.02, 0.12, 1.0), (0.97, 0.16, 0.8)], 0.013, 0.009, variant=0, flow=-1, lift=0.2, droop=0.4,
                 sink=0.0015, mirror=False),
    ]
    bd.finish('sparrow', SPEC, parts, PAINT, PLATES, plumes=plumes,
              plume_colors=[(BELLY * 1.3, BELLY), (BROWN, BROWN), (BELLY, BELLY), (BELLY, BELLY)],
              fill=tuple(BROWN), pose=bd.folded_pose(pitch=28), tex=TEX, budget=BUDGET)


main()
