"""
Cervo (shika, o cervo-sika do Japão): macho de pelagem de verão, castanha com pintas brancas, faixa
escura no lombo, espelho branco na garupa com a borda preta, cauda curta e galhada de três pontas
por haste. Anda em pequenos grupos nos campos e na beira da mata; pasta e foge aos saltos.

Kit 2 (lib/animal_detail.py): pele em superfícies lisas; crânio com órbita, globo do olho e a
glândula pré-orbital (a "lágrima" escura na frente do olho), focinho com a trufa úmida e as narinas;
orelhas grandes em concha; galhada em tubos (haste com roseta, ponta da testa e ponta do meio);
cascos fendidos com esporões atrás do boleto; jarrete, joelho e tendões no relevo; pintas brancas
soltas nos flancos; pelo no normal map.

Rodar:  npm run assets:build -- animal-deer
Gera:   assets-src/animal-deer.blend, assets-src/textures/animal-deer.png e -normal.png,
        docs/previews/animal-deer.png (-clay, -head), frontend/public/assets/models/animal-deer.glb,
        frontend/src/data/animal-deer-skeleton.json

Espaço do jogo: x = direita, y = cima, z = frente. Metros. De pé na origem.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import animal_detail as ad  # noqa: E402
from lib.animal_detail import Surface, belly, blob, eye_relief, groove, ridge, seg_dist, tube  # noqa: E402
from lib.mesh import ring_vs  # noqa: E402
from lib.textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402

# 0,93 m no ombro, 1,42 m do focinho à garupa.
# Os anéis que fazem os ossos (fore[0], fore[4], hind[0], hind[4], neck[0], neck[5] e tail[0]) estão
# onde estavam no kit 1: o esqueleto não muda.
SPEC = dict(
    body=[(-0.520, 0.805, 0.060, 0.070, 0.090), (-0.508, 0.800, 0.105, 0.112, 0.145), (-0.478, 0.792, 0.138, 0.140, 0.180),
          (-0.420, 0.782, 0.158, 0.152, 0.198), (-0.320, 0.768, 0.162, 0.160, 0.190), (-0.200, 0.752, 0.164, 0.162, 0.180),
          (-0.050, 0.735, 0.178, 0.176, 0.200), (0.110, 0.722, 0.180, 0.198, 0.222), (0.250, 0.732, 0.162, 0.198, 0.208),
          (0.370, 0.760, 0.134, 0.168, 0.182), (0.455, 0.786, 0.094, 0.116, 0.130), (0.500, 0.800, 0.045, 0.055, 0.065)],
    neck=[(0.390, 0.830, 0.092, 0.132, 0.136), (0.450, 0.930, 0.076, 0.106, 0.112), (0.500, 1.030, 0.065, 0.086, 0.092),
          (0.542, 1.128, 0.058, 0.071, 0.075), (0.572, 1.200, 0.057, 0.065, 0.068),
          (0.600, 1.255, 0.062, 0.066, 0.068),                                            # nuca: osso da cabeça
          (0.652, 1.272, 0.071, 0.060, 0.062), (0.702, 1.262, 0.065, 0.052, 0.058), (0.758, 1.240, 0.049, 0.043, 0.050),
          (0.815, 1.216, 0.037, 0.036, 0.042), (0.860, 1.197, 0.031, 0.031, 0.034), (0.890, 1.185, 0.025, 0.025, 0.027),
          (0.903, 1.180, 0.013, 0.013, 0.014)],
    head=5,
    tail=[(-0.500, 0.850, 0.030, 0.026), (-0.540, 0.818, 0.040, 0.022, 0.020), (-0.566, 0.765, 0.042, 0.019, 0.017),
          (-0.580, 0.714, 0.032, 0.015, 0.014), (-0.585, 0.688, 0.013, 0.009)],
    fore=dict(rings=[(0.100, 0.730, 0.350, 0.062, 0.095, 0.105), (0.100, 0.610, 0.345, 0.056, 0.076, 0.092),
                     (0.100, 0.505, 0.354, 0.043, 0.054, 0.058), (0.100, 0.400, 0.362, 0.029, 0.033, 0.033),
                     (0.100, 0.310, 0.365, 0.025, 0.029, 0.028),                          # joelho (carpo)
                     (0.100, 0.245, 0.363, 0.019, 0.021, 0.023), (0.100, 0.150, 0.360, 0.017, 0.019, 0.021),
                     (0.100, 0.088, 0.360, 0.020, 0.023, 0.026), (0.100, 0.062, 0.367, 0.019, 0.021, 0.022),
                     (0.100, 0.036, 0.375, 0.022, 0.028, 0.019), (0.100, 0.000, 0.384, 0.024, 0.036, 0.015)], joint=4),
    hind=dict(rings=[(0.105, 0.750, -0.330, 0.070, 0.125, 0.150), (0.110, 0.625, -0.330, 0.064, 0.105, 0.130),
                     (0.110, 0.525, -0.350, 0.050, 0.070, 0.088), (0.110, 0.440, -0.385, 0.033, 0.040, 0.048),
                     (0.110, 0.350, -0.420, 0.023, 0.026, 0.036),                         # jarrete
                     (0.110, 0.270, -0.415, 0.019, 0.022, 0.025), (0.110, 0.160, -0.408, 0.017, 0.020, 0.021),
                     (0.110, 0.088, -0.402, 0.020, 0.023, 0.026), (0.110, 0.062, -0.396, 0.019, 0.021, 0.022),
                     (0.110, 0.036, -0.389, 0.022, 0.028, 0.019), (0.110, 0.000, -0.381, 0.024, 0.036, 0.015)], joint=4),
    segments=dict(body=(16, 16), head=(20, 21), tail=(8, 6), fore=(8, 14), hind=(8, 14), ear=(10, 6)),
)

# Fileiras da cabeça: poucas no pescoço, muitas do crânio ao focinho
_V = ring_vs(ad.neck_rings(SPEC))
_V_POLL = _V[SPEC['head']]
SPEC['rows'] = dict(head=lambda t: np.interp(t, [0.0, 0.30, 1.0], [0.0, _V_POLL - 0.04, 1.0]))

# Pontos de referência tirados da pele lisa (sem relevo): olho, orelha, pedúnculo da galhada
_BASE = ad.surfaces(SPEC)


def on(surf, value, phi, axis=2, sink=0.0):
    """Ponto da pele lisa onde o centro passa por `value` (no eixo dado), a `phi` graus do alto, lado esquerdo."""
    V = np.array([surf.v_at(value, axis)])
    U = np.array([0.5 + phi / 360.0])
    P, n = surf.base(U, V)
    return tuple(P[0] - n[0] * sink)


HEAD = _BASE['head']
EYE = on(HEAD, 0.700, 58)
EYE_R = 0.0155
EAR_AT = on(HEAD, 0.598, 42, sink=0.004)
PED = on(HEAD, 0.655, 28, sink=0.006)                     # pedúnculo da galhada, dentro do crânio
NOSE_Z = 0.880
NOSE = on(HEAD, 0.893, 0)
GLAND = (on(HEAD, 0.727, 70), on(HEAD, 0.748, 80))         # glândula pré-orbital: do canto do olho para baixo
MOUTH = (on(HEAD, 0.888, 150), on(HEAD, 0.812, 118))       # do lábio, sob a trufa, ao canto da boca
CHEEK = on(HEAD, 0.668, 96)
THROAT = on(HEAD, 0.600, 175)

SPEC['ears'] = dict(at=EAR_AT, length=0.135, width=0.080, out=46, back=24, face=36, point=0.35, cup=0.6,
                    thick=0.007, bend=0.006)

# ---------- relevo ----------
def head_disp(U, V, P):
    h = eye_relief(P, EYE, EYE_R, bulge=0.55, socket=0.22, lid=0.08)
    ex, ey, ez = EYE
    h = h + ridge(P, (ex - 0.010, ey + 0.016, ez - 0.012), (ex - 0.012, ey + 0.014, ez + 0.014), 0.006, 0.0025)  # arcada
    h = h + groove(P, *GLAND, 0.0045, 0.0035)                                         # fenda da glândula
    h = h + blob(P, CHEEK, 0.026, 0.0045)                                            # masseter
    h = h + blob(P, on(HEAD, 0.768, 72), 0.016, -0.0025)                             # face cavada sob a órbita
    h = h + ridge(P, on(HEAD, 0.660, 130), on(HEAD, 0.735, 158), 0.007, 0.003)       # ramo da mandíbula
    h = h + blob(P, (0.0, HEAD_TOP, 0.660), 0.024, 0.0025, mirror=False)        # testa
    h = h + groove(P, *MOUTH, 0.0028, 0.0022)                                        # linha da boca
    h = h + groove(P, (0.010, NOSE[1] - 0.004, 0.896), (0.016, NOSE[1] + 0.001, 0.884), 0.0026, 0.0026)  # narina
    h = h + groove(P, (0.0, NOSE[1] - 0.006, 0.902), (0.0, NOSE[1] - 0.020, 0.893), 0.0018, 0.0012, mirror=False)  # filtro
    h = h + blob(P, on(HEAD, 0.880, 180), 0.010, 0.0025)                             # queixo
    h = h + blob(P, THROAT, 0.030, 0.006, mirror=False)                              # laringe
    h = h + groove(P, on(HEAD, 0.43, 98), on(HEAD, 0.56, 112), 0.010, 0.003)         # sulco da jugular
    return h


HEAD_TOP = on(HEAD, 0.660, 0)[1]
L, G = ad.ring_lengths(ad.neck_rings(SPEC))
NECK_FUR = ad.fur_micro(L, G, depth=0.0009, clump=0.010, seed=21)
FACE_FUR = ad.fur_micro(L, G, depth=0.0004, clump=0.004, seed=22)


def head_micro(U, V, P):
    z = P[..., 2]
    face = smoothstep(0.62, 0.68, z)
    nose = smoothstep(NOSE_Z - 0.006, NOSE_Z, z) * (P[..., 1] > NOSE[1] - 0.016)
    wet = 0.00025 * perlin2(U * 70, V * 140, (70, None), 3)              # pele da trufa, granulada
    return (NECK_FUR(U, V, P) * (1 - face) + FACE_FUR(U, V, P) * face) * (1 - nose) + nose * wet


def body_disp(U, V, P):
    h = blob(P, (0.150, 0.840, 0.330), 0.050, 0.006)                     # escápula
    h = h + ridge(P, (0.130, 0.700, 0.390), (0.155, 0.870, 0.300), 0.020, 0.004)  # espinha da escápula
    h = h + blob(P, (0.140, 0.585, 0.345), 0.030, 0.004)                 # cotovelo
    h = h + blob(P, (0.120, 0.905, -0.300), 0.026, 0.005)                # ponta da anca (íleo)
    h = h + blob(P, (0.160, 0.730, -0.150), 0.050, -0.006)               # flanco cavado
    h = h + blob(P, (0.150, 0.740, -0.400), 0.070, 0.007)                # coxa
    h = h + groove(P, (0.110, 0.860, -0.470), (0.120, 0.640, -0.470), 0.014, 0.004)  # separação da coxa atrás
    for k in range(5):                                                   # costelas, bem de leve
        zc = 0.04 + 0.05 * k
        h = h + groove(P, (0.175, 0.820, zc), (0.165, 0.620, zc - 0.02), 0.010, 0.0012)
    h = h + 0.0015 * fbm2(U * 10, V * 8, 2, (10, None), 31)
    return h


def tail_disp(U, V, P):
    return 0.0035 * (0.5 - np.abs(perlin2(U * 8 + V, V * 4, (8, None), 41))) * smoothstep(0.1, 0.4, V)


def hoof_relief(P, cx, cz, toe):
    """Casco fendido: sulco na frente e atrás, a coroa em cima e a sola."""
    h = groove(P, (cx, 0.038, cz + toe * 0.55), (cx, -0.002, cz + toe * 1.02), 0.0028, 0.0045, mirror=False)
    h = h + groove(P, (cx, 0.036, cz - 0.016), (cx, 0.000, cz - 0.016), 0.0028, 0.0025, mirror=False)
    h = h + ridge(P, (cx - 0.03, 0.039, cz), (cx + 0.03, 0.039, cz), 0.003, 0.0012, mirror=False)    # coroa
    return h


def leg_disp(part):
    if part == 'fore':
        cx, cz = 0.100, 0.370

        def fn(U, V, P):
            h = hoof_relief(P, cx, cz, 0.036)
            h = h + blob(P, (cx, 0.315, 0.392), 0.022, 0.004, mirror=False)            # joelho, na frente
            h = h + blob(P, (cx, 0.330, 0.338), 0.014, 0.003, mirror=False)            # osso acessório do carpo
            h = h + ridge(P, (cx, 0.280, 0.343), (cx, 0.110, 0.341), 0.006, 0.002, mirror=False)  # tendão
            h = h + blob(P, (cx, 0.090, 0.337), 0.012, 0.003, mirror=False)            # boleto
            h = h + blob(P, (cx, 0.540, 0.380), 0.030, 0.004, mirror=False)            # músculo do antebraço
            return h
    else:
        cx, cz = 0.110, -0.395

        def fn(U, V, P):
            h = hoof_relief(P, cx, cz, 0.036)
            h = h + blob(P, (cx, 0.360, -0.452), 0.013, 0.007, mirror=False)           # ponta do jarrete
            h = h + ridge(P, (cx, 0.520, -0.420), (cx, 0.370, -0.452), 0.008, 0.004, mirror=False)  # tendão de Aquiles
            h = h + ridge(P, (cx, 0.320, -0.433), (cx, 0.110, -0.424), 0.006, 0.002, mirror=False)  # tendão da canela
            h = h + blob(P, (cx, 0.090, -0.426), 0.012, 0.003, mirror=False)           # boleto
            h = h + blob(P, (cx, 0.560, -0.300), 0.030, 0.004, mirror=False)           # joelho (patela)
            return h
    return fn


def leg_micro(part):
    rr = ad.leg_rings(SPEC, part)
    fur = ad.fur_micro(*ad.ring_lengths(rr), depth=0.0006, clump=0.006, seed=13 if part == 'fore' else 17)

    def fn(U, V, P):
        horn = smoothstep(0.042, 0.036, P[..., 1])
        grain = 0.0003 * perlin2(U * 20, V * 160, (20, None), 5)              # estrias do casco
        return fur(U, V, P) * (1 - horn) + grain * horn
    return fn


RELIEF = dict(
    head=dict(disp=head_disp, micro=head_micro),
    body=dict(disp=body_disp),
    tail=dict(disp=tail_disp),
    fore=dict(disp=leg_disp('fore'), micro=leg_micro('fore')),
    hind=dict(disp=leg_disp('hind'), micro=leg_micro('hind')),
)

# ---------- galhada e esporões (lado esquerdo, em `limbs`: o kit espelha; pesos 'head' não mudam no espelho) ----------
RECT = dict(ad.RECT)
RECT.update(beam=ad.cell(13, 0, 14.5, 8), brow=ad.cell(14.5, 0, 16, 4), trez=ad.cell(14.5, 4, 16, 8),
            dew=ad.cell(11, 4, 12, 5))


def _p(base, d, k=0.92):
    return tuple(np.asarray(base) + k * np.asarray(d))


def antler_parts():
    b = PED
    beam_pts = [b, _p(b, (0.008, 0.028, -0.004)), _p(b, (0.014, 0.040, -0.006)), _p(b, (0.040, 0.100, -0.030)),
                _p(b, (0.075, 0.170, -0.052)), _p(b, (0.105, 0.235, -0.060)), _p(b, (0.125, 0.295, -0.055)),
                _p(b, (0.135, 0.345, -0.040)), _p(b, (0.136, 0.370, -0.028))]
    beam_r = [0.018, 0.021, 0.0155, 0.0135, 0.0118, 0.0100, 0.0082, 0.0055, 0.0020]
    w = {'head': 1}
    beam = Surface(tube(beam_pts, beam_r, w, ref=(0, 0, 1)), RECT['beam'], 7, 10,
                   micro=antler_micro, cap_end=0.002)
    root = _p(b, (0.017, 0.050, -0.008))
    brow = Surface(tube([_p(root, (-0.006, -0.004, -0.004)), root, _p(root, (0.006, 0.030, 0.045)),
                         _p(root, (0.008, 0.055, 0.085)), _p(root, (0.006, 0.068, 0.105))],
                        [0.0100, 0.0095, 0.0075, 0.0045, 0.0017], w, ref=(0, 1, 0)),
                   RECT['brow'], 6, 5, micro=antler_micro, cap_end=0.002)
    mid = _p(b, (0.098, 0.222, -0.060))
    trez = Surface(tube([_p(mid, (-0.004, -0.004, -0.006)), mid, _p(mid, (0.012, 0.040, 0.040)),
                         _p(mid, (0.018, 0.072, 0.066)), _p(mid, (0.018, 0.088, 0.076))],
                        [0.0090, 0.0085, 0.0065, 0.0040, 0.0015], w, ref=(0, 1, 0)),
                   RECT['trez'], 6, 5, micro=antler_micro, cap_end=0.002)
    return [beam, brow, trez]


def antler_micro(U, V, P):
    # estrias ao longo da haste e as pérolas perto da base
    gutter = 0.0005 * (0.5 - np.abs(perlin2(U * 9, V * 2, (9, None), 51)))
    pearl = 0.0006 * perlin2(U * 24, V * 30, (24, None), 52) * (1 - smoothstep(0.1, 0.5, V))
    return gutter + pearl


def dewclaws():
    out = []
    for part, (cx, y, zb, w) in (('fore', (0.100, 0.090, 0.338, 'forefoot_L')), ('hind', (0.110, 0.090, -0.424, 'hindfoot_L'))):
        back = -1.0
        for side in (-1, 1):
            x = cx + side * 0.010
            pts = [(x, y + 0.006, zb - back * 0.006), (x, y - 0.006, zb + back * 0.004),
                   (x + side * 0.002, y - 0.022, zb + back * 0.012), (x + side * 0.002, y - 0.030, zb + back * 0.013)]
            out.append(Surface(tube(pts, [0.0055, 0.0060, 0.0042, 0.0015], {w: 1}, ref=(0, 0, -1)), RECT['dew'], 4, 2,
                               linear=True, cap_end=0.001))
    return out


# ---------- cor ----------
COAT = srgb('#7f5a3a')
DARK = srgb('#4a2f1d')
PALE = srgb('#cdb794')
WHITE = srgb('#e9e2d2')
GREY = srgb('#8a7a68')      # rosto e canelas acinzentados
HOOF = srgb('#1a1613')
NOSE_C = srgb('#17120f')
BLACK = srgb('#14100d')
ANTLER = srgb('#b7a27c')
ANTLER_D = srgb('#5e4a33')
IRIS = srgb('#2a170c')


def grizzle(U, V, seed, amount=0.12):
    return (1 + amount * fbm2(U * 30, V * 12, 3, (30, None), seed))[..., None]


def rump_patch(P):
    """Espelho da garupa: (branco, borda preta), em volta da cauda e descendo atrás das coxas."""
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    behind = smoothstep(-0.40, -0.47, z)
    # coração: mais largo em cima, afinando para baixo entre as coxas
    half = 0.085 + 0.030 * smoothstep(0.62, 0.86, y) - 0.035 * smoothstep(0.86, 0.95, y)
    top = 0.925 - 0.03 * smoothstep(0.0, 0.08, x)
    n = 0.006 * perlin2(x * 60, y * 60, (None, None), 61)
    inside = smoothstep(0.006, -0.006, x - half + n) * smoothstep(0.006, -0.006, y - top + n) * smoothstep(0.56, 0.60, y)
    white = inside * behind
    edge = (smoothstep(0.024, 0.006, x - half + n) * smoothstep(0.03, 0.006, y - top + n) * smoothstep(0.70, 0.76, y)
            * smoothstep(-0.36, -0.42, z)) * (1 - white)
    return white, edge


SPOTS = []


def _spots():
    """Pintas do verão: duas fileiras soltas ao lado da faixa do lombo e outras espalhadas no flanco."""
    rng = np.random.default_rng(11)
    body = _BASE['body']
    pts = []
    for phi, z0, z1, step, r in ((26, -0.40, 0.30, 0.064, 0.0150), (41, -0.37, 0.26, 0.068, 0.0160)):
        for z in np.arange(z0, z1, step) + (step * 0.5 if phi == 41 else 0.0):
            pts.append((z + rng.uniform(-0.012, 0.012), phi + rng.uniform(-4, 4), r * rng.uniform(0.85, 1.15)))
    tries = 0
    while len(pts) < 46 and tries < 400:
        tries += 1
        z, phi = rng.uniform(-0.36, 0.22), rng.uniform(52, 88)
        if phi > 75 and z > 0.10:
            continue          # o peito fica liso
        if all(abs(z - q[0]) > 0.04 or abs(phi - q[1]) > 9 for q in pts):
            pts.append((z, phi, rng.uniform(0.011, 0.015)))
    for z, phi, r in pts:
        SPOTS.append((np.array(on(body, z, phi)), r))


_spots()


def spot_mask(P):
    Q = P.copy()
    Q[..., 0] = np.abs(Q[..., 0])
    m = np.zeros(P.shape[:-1])
    wob = 1 + 0.18 * perlin2(Q[..., 2] * 140, Q[..., 1] * 140, (None, None), 12)    # borda irregular
    for c, r in SPOTS:
        d = np.linalg.norm(Q - c, axis=-1) * wob
        m = np.maximum(m, smoothstep(r * 1.05, r * 0.75, d))
    return m


def paint_body(U, V, P):
    b = belly(U)
    col = mix(COAT, DARK, (1 - smoothstep(0.0, 0.25, b)) * 0.3)
    col = mix(col, DARK * 0.85, (1 - smoothstep(0.035, 0.075, b + 0.01 * perlin2(U * 10, V * 30, (10, None), 4))) * 0.8)  # faixa
    under = smoothstep(0.66, 0.84, b + 0.04 * perlin2(U * 16, V * 12, (16, None), 2))
    col = mix(col, PALE, under * 0.85)
    col = mix(col, COAT * 0.82, smoothstep(0.55, 0.65, b) * (1 - under) * 0.5)   # linha mais escura acima da barriga
    sp = spot_mask(P) * (b > 0.05) * (1 - under)
    col = mix(col, WHITE * 0.95, sp * 0.9)
    white, edge = rump_patch(P)
    col = mix(col, BLACK, edge * 0.85)
    col = mix(col, WHITE, white)
    return col * grizzle(U, V, 3, 0.10)


def paint_head(U, V, P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    b = belly(U)
    face = smoothstep(0.63, 0.70, z)
    col = mix(COAT, DARK, (1 - smoothstep(0.0, 0.25, b)) * 0.35 * (1 - face))     # nuca mais escura
    col = mix(col, GREY, face * 0.55)                                              # rosto acinzentado
    col = mix(col, COAT * 0.75, face * (1 - smoothstep(0.0, 0.35, b)) * 0.5)        # testa e chanfro mais escuros
    col = mix(col, PALE, smoothstep(0.72, 0.9, b) * (1 - face) * 0.8)              # garganta clara
    # queixo e lábios brancos, e a faixa clara atrás da trufa
    chin = smoothstep(0.70, 0.80, b) * smoothstep(0.80, 0.85, z)
    col = mix(col, WHITE, chin)
    lipband = np.exp(-((z - (NOSE_Z - 0.010)) / 0.006) ** 2) * (b > 0.25)
    col = mix(col, WHITE * 0.9, lipband * 0.6)
    # anel claro em volta do olho
    d_eye = ad._dist(P, EYE) / EYE_R
    col = mix(col, PALE, np.exp(-((d_eye - 1.45) / 0.3) ** 2) * 0.3)
    # glândula pré-orbital escura
    gland = np.exp(-(seg_dist(P, *GLAND) / 0.0055) ** 2)
    col = mix(col, BLACK, gland * 0.9)
    # boca e trufa
    lip = np.exp(-(seg_dist(P, *MOUTH) / 0.003) ** 2)
    col = mix(col, BLACK, lip * 0.85)
    nose = smoothstep(NOSE_Z - 0.006, NOSE_Z, z) * smoothstep(NOSE[1] - 0.020, NOSE[1] - 0.012, y)
    col = mix(col, NOSE_C, nose)
    wet = np.exp(-(np.hypot(np.abs(x) - 0.008, y - NOSE[1] - 0.006) / 0.004) ** 2) * nose      # brilho úmido pintado
    col = mix(col, srgb('#5a5250'), wet * 0.6)
    col = col * grizzle(U, V, 5, 0.07)
    liner = np.exp(-(np.maximum(d_eye - 1.0, 0) / 0.22) ** 2) * (d_eye < 1.5)
    col = mix(col, BLACK, liner * 0.85)
    return ad.paint_eye(col, P, EYE, EYE_R, IRIS, slit='h')


def paint_leg(part):
    def fn(U, V, P):
        y, z = P[..., 1], P[..., 2]
        side = np.abs(U - 0.5) * 2               # 0 na frente, 1 atrás
        col = mix(COAT, GREY, smoothstep(0.45, 0.25, y) * 0.55)            # canela acinzentada
        inner = np.clip(np.sin(2 * np.pi * U), 0, 1)                       # lado de dentro (-x): mais claro
        col = mix(col, PALE, inner * smoothstep(0.30, 0.55, y) * 0.55)
        col = mix(col, DARK, (1 - side) * smoothstep(0.30, 0.20, y) * smoothstep(0.04, 0.10, y) * 0.35)  # frente da canela
        if part == 'hind':
            white, edge = rump_patch(P)
            col = mix(mix(col, BLACK, edge * 0.85), WHITE, white)
            # glândula metatarsal: tufo claro do lado de fora da canela
            outer = np.clip(-np.sin(2 * np.pi * U), 0, 1)
            gland = np.exp(-((y - 0.225) / 0.022) ** 2) * smoothstep(0.55, 0.85, outer) * (z < -0.40)
            col = mix(col, PALE * 1.08, gland * 0.9)
        col = col * grizzle(U, V, 13, 0.08)
        horn = smoothstep(0.040, 0.035, y)
        col = mix(col, HOOF * (1 + 0.25 * perlin2(U * 16, V * 90, (16, None), 7))[..., None], horn)
        return col
    return fn


def paint_tail(U, V, P):
    b = belly(U)
    col = mix(WHITE, BLACK, (1 - smoothstep(0.05, 0.11, b)) * 0.85 * smoothstep(0.05, 0.2, V))   # risca preta em cima
    col = mix(col, COAT, (1 - smoothstep(0.0, 0.2, V)) * (1 - smoothstep(0.1, 0.3, b)) * 0.6)
    return col * grizzle(U, V, 9, 0.06)


def paint_ear(U, V, P):
    inner = np.abs(U - 0.5) < 0.24
    col = np.where(inner[..., None], mix(PALE * 0.85, WHITE * 0.92, smoothstep(0.15, 0.5, V)), mix(COAT, GREY, 0.4))
    col = mix(col, DARK, inner * (np.abs(U - 0.5) > 0.20) * smoothstep(0.35, 0.7, V) * 0.8)     # borda escura
    col = mix(col, DARK, (~inner) * smoothstep(0.7, 0.95, V) * 0.5)
    return col * grizzle(U, V, 15, 0.06)


def paint_antler(U, V, P):
    tip = smoothstep(0.62, 0.92, V)
    col = mix(ANTLER_D, ANTLER, smoothstep(0.0, 0.5, V))
    col = mix(col, srgb('#ece4d2'), tip)
    col = col * (1 + 0.18 * perlin2(U * 10, V * 3, (10, None), 53))[..., None]
    col = mix(col, ANTLER_D * 0.8, (1 - smoothstep(0.05, 0.22, V)) * 0.5)
    return col


def paint_dew(U, V, P):
    return HOOF * (1 + 0.2 * perlin2(U * 8, V * 8, (8, None), 9))[..., None] * np.ones(U.shape + (1,))


PAINT = dict(body=paint_body, head=paint_head, fore=paint_leg('fore'), hind=paint_leg('hind'), tail=paint_tail,
             ear=paint_ear, beam=paint_antler, brow=paint_antler, trez=paint_antler, dew=paint_dew)

# tufos: 0 = castanho, 1 = branco, 2 = claro, 3 = cinza
TUFT_COLORS = [(COAT, COAT * 1.1), (WHITE * 0.9, WHITE), (PALE * 0.9, PALE), (GREY, GREY * 1.1)]
RNG = np.random.default_rng(5)


def main():
    parts = ad.surfaces(SPEC, RELIEF, rect=RECT)
    tail = parts['tail']
    tufts = [
        # cauda: franja branca nas bordas, curta
        ad.tufts(tail, [(0.22, 0.75, 0.9), (0.78, 0.62, 0.8)], 0.028, 0.024, variant=1, flow=1, lift=0.2, droop=0.5, mirror=False),
    ]
    ad.finish('deer', SPEC, parts, PAINT, limbs=antler_parts() + dewclaws(), tufts_list=tufts,
              tuft_colors=TUFT_COLORS, rect=RECT, fill=tuple(COAT))
    print('OLHO', tuple(round(float(c), 3) for c in EYE), 'ORELHA', tuple(round(float(c), 3) for c in EAR_AT),
          'PEDUNCULO', tuple(round(float(c), 3) for c in PED))


main()
