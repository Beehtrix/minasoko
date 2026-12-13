"""
Aldeões: gente comum da vila, sem arma nem armadura. Os dois modelos (homem e mulher) saem do mesmo
corpo, descrito aqui em medidas de referência (um adulto de 1,68 m) e depois encolhido por `scale`;
cada `build-villager-*.py` só diz as proporções, a roupa e as cores.

A roupa é a de quem trabalha: kosode de algodão tingido de índigo ou de casca de árvore, com a gola
cruzada (o lado esquerdo dele por cima), mangas até o cotovelo e faixa na cintura. O homem usa o
kosode curto sobre calça justa (momohiki) e uma faixa de pano na testa (hachimaki); a mulher, o
kosode arregaçado até o joelho, avental (maekake), cordão prendendo as mangas (tasuki), perneiras
de pano (kyahan) e lenço cobrindo o cabelo (tenugui). Os dois calçam sandálias de palha (waraji).

As mãos ficam fechadas e vazias: vassoura, enxada e fardo são postos nelas pelo jogo
(frontend/src/villagers/villager-props.ts), na altura `grip` do .json.

Espaço do jogo: x = direita do mundo (lado ESQUERDO dele), y = cima, z = frente dele. Metros.
"""
import math
import os

import numpy as np

from . import bake, character, detailed, export, preview, rig
from .mesh import ring
from .surface import Surface, tube
from .textures import band, fbm2, fold_field, mix, perlin2, smoothstep, srgb, weave

ROOT = character.ROOT

# ---------- medidas de referência (antes de `scale`) ----------
AX = 0.186   # centro do braço esquerdo
LX = 0.090   # centro da perna esquerda
HZ = 0.010   # a cabeça fica um pouco à frente do pescoço
EYE_Y = 1.552
BODY = 1.68
SLEEVE_END = 1.146   # boca da manga, logo acima do cotovelo
OBI_TOP = {False: 1.052, True: 1.105}
OBI_BOTTOM = 0.995
HEM = {False: 0.800, True: 0.470}
KYAHAN_TOP = 0.400
ANKLE = 0.118
GRIP = 0.070   # o meio do punho fica isto abaixo do osso da mão


def shade(color, amount):
    return color[None, None, :] * amount[..., None]


def flat(color, like):
    return shade(color, np.ones_like(like))








def nose(a):
    return 1 + 0.15 * math.exp(-(a / 0.30) ** 2)


class Villager:
    """
    O corpo de um aldeão: proporções, esqueleto e os anéis de base. O modelo em si sai de
    `DetailedVillager`, logo abaixo.

    name       nome do modelo (`villager-man`)
    scale      altura em relação ao corpo de referência (1,68 m)
    shoulders  largura dos ombros (1 = referência)
    hips       largura do quadril e da barra da roupa
    limbs      grossura de braços e pernas
    woman      kosode até o joelho, avental, lenço; senão, kosode curto, calça e faixa na testa
    colors     dict de cores sRGB já convertidas com `srgb`
    seed       muda as manchas e os vincos pintados
    """

    def __init__(self, name, *, scale, shoulders, hips, limbs, woman, colors, seed=0):
        self.name = name
        self.k = scale
        self.sh = shoulders
        self.hp = hips
        self.lm = limbs
        self.woman = woman
        self.c = colors
        self.seed = seed
        self.ax = AX * shoulders
        self._rings()

    # ---------- anéis ----------
    def ring(self, c, rx, rz=None, w=None, rz_back=None, **kw):
        k = self.k
        return ring(
            (c[0] * k, c[1] * k, c[2] * k), rx * k, None if rz is None else rz * k, w,
            rz_back=None if rz_back is None else rz_back * k, **kw,
        )

    def skirt(self, amount):
        """A barra da roupa acompanha as coxas, para não ser atravessada ao andar."""
        k = self.k

        def weights(p):
            side = max(0.0, min(1.0, (abs(p.x) / k - 0.02) / 0.08)) * amount
            return {'hips': 1 - side, ('thigh_L' if p.x > 0 else 'thigh_R'): side}
        return weights

    def long_skirt(self, front, back, side_amount):
        """
        Barra do kosode comprido: a saia passa do quadril para as coxas aos poucos, da cintura até a
        barra, como as saias de jogo da época. `front`/`back` = quanto vai para as coxas no meio da
        frente e de trás, `side_amount` nos lados. No meio o pano fica com as duas coxas pela metade:
        sentada ou ajoelhada, a parte de trás vai para baixo das coxas (em vez de ficar dura, presa ao
        quadril, e sair para trás em ponta) e a frente, um pouco mais presa ao quadril, cai entre os
        joelhos em vez de abrir a boca da saia para a frente.
        """
        k = self.k

        def ramp(v, a, b):
            t = max(0.0, min(1.0, (v - a) / (b - a)))
            return t * t * (3 - 2 * t)

        def weights(p):
            x, z = p.x / k, p.z / k
            center = back + (front - back) * ramp(z, -0.04, 0.04)
            legs = center + (side_amount - center) * ramp(abs(x), 0.02, 0.10)
            left = ramp(x, -0.07, 0.07)          # quanto da parte das coxas vai para a esquerda
            out = {'hips': 1 - legs, 'thigh_L': legs * left, 'thigh_R': legs * (1 - left)}
            return {b: w for b, w in out.items() if w > 1e-4}
        return weights

    def bones(self):
        k, ax = self.k, self.ax
        base = [
            ('hips', None, (0, 0.945, 0)),
            ('spine', 'hips', (0, 1.03, 0)),
            ('chest', 'spine', (0, 1.18, 0)),
            ('neck', 'chest', (0, 1.44, 0)),
            ('head', 'neck', (0, 1.50, 0)),
            ('upperArm_L', 'chest', (ax, 1.39, 0)),
            ('forearm_L', 'upperArm_L', (ax, 1.115, 0)),
            ('hand_L', 'forearm_L', (ax, 0.87, 0)),
            ('thigh_L', 'hips', (LX, 0.905, 0)),
            ('shin_L', 'thigh_L', (LX, 0.485, 0)),
            ('foot_L', 'shin_L', (LX, 0.075, 0)),
        ]
        return character.mirror_bones([(n, p, (x * k, y * k, z * k)) for n, p, (x, y, z) in base])

    def _rings(self):
        r, sh, hp, lm, ax = self.ring, self.sh, self.hp, self.lm, self.ax
        long = self.woman
        torso = []
        if long:
            torso += [
                r((0, 0.470, 0.004), 0.190 * hp, 0.150, self.long_skirt(0.5, 1.0, 0.85), rz_back=0.150),
                r((0, 0.640, 0.004), 0.187 * hp, 0.146, self.long_skirt(0.45, 0.9, 0.95), rz_back=0.146),
                r((0, 0.800, 0.004), 0.184 * hp, 0.136, self.long_skirt(0.4, 0.65, 1.0), rz_back=0.138),
                r((0, 0.880, 0.004), 0.178 * hp, 0.128, self.long_skirt(0.2, 0.3, 0.7), rz_back=0.130),
            ]
        else:
            torso += [
                r((0, 0.800, 0.004), 0.184 * hp, 0.136, self.skirt(0.9), rz_back=0.138),
                r((0, 0.880, 0.004), 0.178 * hp, 0.128, self.skirt(0.5), rz_back=0.130),
            ]
        torso += [
            r((0, 0.965, 0.002), 0.160 * hp, 0.116, {'hips': 1}, rz_back=0.118),
            r((0, 1.020, 0.002), 0.151, 0.113, {'hips': 1}, rz_back=0.112),
            r((0, 1.070, 0.002), 0.150, 0.114, {'hips': 0.4, 'spine': 0.6}, rz_back=0.112),
            r((0, 1.160, 0.004), 0.156 * sh, 0.124, {'spine': 0.5, 'chest': 0.5}, rz_back=0.116),
            r((0, 1.270, 0.006), 0.164 * sh, 0.130, {'chest': 1}, rz_back=0.120),
            r((0, 1.360, 0.004), 0.162 * sh, 0.116, {'chest': 1}, rz_back=0.114),
            r((0, 1.410, 0.000), 0.150 * sh, 0.088, {'chest': 1}, rz_back=0.094),
            r((0, 1.430, 0.000), 0.100, 0.068, {'chest': 1}, rz_back=0.074),
            r((0, 1.444, 0.000), 0.056, 0.058, {'chest': 0.5, 'neck': 0.5}, rz_back=0.060),
        ]
        self.TORSO = torso

        self.LEG = [
            r((LX, 0.945, 0), 0.060 * lm, 0.068 * lm, {'thigh_L': 1}),                 # some dentro do kosode
            r((LX, 0.840, 0), 0.082 * lm, 0.094 * lm, {'thigh_L': 1}),
            r((LX, 0.690, 0.002), 0.074 * lm, 0.084 * lm, {'thigh_L': 1}),
            r((LX, 0.555, 0.004), 0.064 * lm, 0.072 * lm, {'thigh_L': 0.75, 'shin_L': 0.25}),
            r((LX, 0.485, 0.006), 0.058 * lm, 0.068 * lm, {'thigh_L': 0.5, 'shin_L': 0.5}, rz_back=0.064 * lm),
            r((LX, 0.420, 0.004), 0.058 * lm, 0.064 * lm, {'thigh_L': 0.2, 'shin_L': 0.8}),
            r((LX, 0.340, 0.000), 0.056 * lm, 0.058 * lm, {'shin_L': 1}, rz_back=0.066 * lm),
            r((LX, 0.240, -0.004), 0.050 * lm, 0.050 * lm, {'shin_L': 1}, rz_back=0.062 * lm),
            r((LX, 0.125, 0.000), 0.039 * lm, 0.041 * lm, {'shin_L': 1}),
            r((LX, 0.075, 0.002), 0.035, 0.041, {'shin_L': 0.5, 'foot_L': 0.5}),
        ]

        up = (0, 1, 0)
        self.FOOT = [
            r((LX, 0.034, -0.058), 0.027, 0.031, {'foot_L': 1}, f_axis=up),
            r((LX, 0.047, -0.020), 0.039, 0.047, {'foot_L': 1}, f_axis=up),
            r((LX, 0.038, 0.048), 0.044, 0.038, {'foot_L': 1}, f_axis=up),
            r((LX, 0.027, 0.114), 0.047, 0.027, {'foot_L': 1}, f_axis=up),
            r((LX, 0.018, 0.162), 0.036, 0.018, {'foot_L': 1}, f_axis=up),
        ]

        self.ARM = [
            r((ax - 0.032, 1.416, 0), 0.012, 0.016, {'chest': 0.6, 'upperArm_L': 0.4}),
            r((ax - 0.020, 1.408, 0), 0.030, 0.038, {'chest': 0.5, 'upperArm_L': 0.5}),
            r((ax - 0.008, 1.390, 0), 0.045, 0.052, {'chest': 0.3, 'upperArm_L': 0.7}),
            r((ax - 0.001, 1.355, 0), 0.052, 0.058, {'chest': 0.1, 'upperArm_L': 0.9}),
            r((ax, 1.300, 0), 0.052, 0.060, {'upperArm_L': 1}),
            r((ax, 1.215, 0), 0.051, 0.061, {'upperArm_L': 1}),
            r((ax, 1.152, 0), 0.053, 0.065, {'upperArm_L': 1}),                       # boca da manga
            r((ax, SLEEVE_END - 0.004, 0), 0.037 * lm, 0.041 * lm, {'upperArm_L': 0.7, 'forearm_L': 0.3}),
            r((ax, 1.115, 0), 0.036 * lm, 0.039 * lm, {'upperArm_L': 0.5, 'forearm_L': 0.5}),
            r((ax, 1.085, 0), 0.037 * lm, 0.041 * lm, {'upperArm_L': 0.2, 'forearm_L': 0.8}),
            r((ax, 1.035, 0), 0.038 * lm, 0.041 * lm, {'forearm_L': 1}),
            r((ax, 0.930, 0), 0.031 * lm, 0.034 * lm, {'forearm_L': 1}),
            r((ax, 0.870, 0), 0.026, 0.029, {'forearm_L': 0.5, 'hand_L': 0.5}),
        ]

        w = {'hand_L': 1}
        self.HAND = [
            r((ax, 0.872, 0.000), 0.024, 0.029, w),
            r((ax, 0.842, 0.006), 0.025, 0.038, w),
            r((ax, 0.812, 0.010), 0.028, 0.043, w),
            r((ax, 0.776, 0.010), 0.027, 0.041, w),
            r((ax, 0.756, 0.010), 0.016, 0.028, w),
        ]

        self.HEAD = [
            r((0, 1.415, 0.000), 0.055, 0.058, {'neck': 1}),
            r((0, 1.450, HZ * 0.5), 0.052, 0.072, {'neck': 0.5, 'head': 0.5}, rz_back=0.064),
            r((0, 1.472, HZ), 0.062, 0.088, {'head': 1}, rz_back=0.080),
            r((0, 1.508, HZ), 0.076, 0.093, {'head': 1}, rz_back=0.092, mod=nose),
            r((0, 1.548, HZ), 0.080, 0.094, {'head': 1}, rz_back=0.100),
            r((0, 1.588, HZ), 0.082, 0.097, {'head': 1}, rz_back=0.104),
            r((0, 1.628, HZ), 0.078, 0.091, {'head': 1}, rz_back=0.098),
            r((0, 1.658, HZ), 0.059, 0.067, {'head': 1}, rz_back=0.074),
            r((0, 1.680, HZ), 0.026, 0.030, {'head': 1}),
        ]

        # Homem: o cabelo preso num nó, atrás e em cima. Mulher: o nó do lenço, na nuca.
        if long:
            self.BUN = [
                r((0, 1.520, -0.082), 0.020, 0.014, {'head': 1}),
                r((0, 1.500, -0.100), 0.040, 0.024, {'head': 1}),
                r((0, 1.462, -0.104), 0.030, 0.014, {'head': 1}),
                r((0, 1.440, -0.100), 0.010, 0.006, {'head': 1}),
            ]
        else:
            self.BUN = [
                r((0, 1.652, -0.030), 0.022, 0.024, {'head': 1}),
                r((0, 1.682, -0.040), 0.031, 0.034, {'head': 1}),
                r((0, 1.708, -0.044), 0.027, 0.030, {'head': 1}),
                r((0, 1.722, -0.044), 0.010, 0.012, {'head': 1}),
            ]


# =====================================================================================================
# O modelo: cada peça é uma superfície paramétrica (lib/surface.py), com o relevo grande na malha e
# o fino num normal map, e a roupa em camadas (kosode, faixa, sandália; faixa da testa nele; cordão
# das mangas e lenço nela; o avental dela é uma camada em relevo do próprio kosode).
# =====================================================================================================
DTEX = 512
DAO = 256   # a oclusão é suave: metade da resolução basta


def cell(x0, y0, x1, y1):
    return (x0 / 16, y0 / 16, x1 / 16, y1 / 16)


DRECT = {
    'torso': cell(0, 8, 8, 16),
    'head': cell(8, 8, 16, 16),
    'leg': cell(0, 0, 3, 8),
    'sleeve': cell(3, 0, 6, 8),
    'forearm': cell(6, 4, 8, 8),
    'hand': cell(6, 0, 8, 4),
    'foot': cell(8, 4, 11, 8),
    'sole': cell(11, 4, 13, 8),
    'bun': cell(13, 4, 16, 8),
    'obi': cell(8, 2, 16, 4),
    'band': cell(8, 0, 12, 2),
    'thumb': cell(12, 0, 13, 2),
    'tie': cell(13, 0, 14, 2),
    'bandtie': cell(14, 0, 15, 2),
    'cord': cell(15, 0, 16, 2),
}
UP = (0, 1, 0)
EYE_U = 0.064
LAP_TOP = 1.285     # onde as duas abas da gola se cruzam
HEAD_ROWS = [1.415, 1.450, 1.462, 1.474, 1.482, 1.490, 1.499, 1.509, 1.519, 1.531, 1.543, 1.552, 1.562, 1.573,
             1.588, 1.610, 1.632, 1.656, 1.674]
RELAXED = {'upperArm_L': (0, 0, 9), 'upperArm_R': (0, 0, -9)}
# Oclusão assada com braços e pernas um pouco abertos, para o corpo não sombrear os membros
OPEN = {'upperArm_L': (0, 0, 36), 'upperArm_R': (0, 0, -36), 'thigh_L': (0, 0, 7), 'thigh_R': (0, 0, -7)}
TEST_POSES = [
    character.walk_pose(),
    # sentado no banco, mãos nos joelhos
    {'thigh_L': (-85, 0, 6), 'shin_L': (88, 0, 0), 'thigh_R': (-85, 0, -6), 'shin_R': (88, 0, 0),
     'upperArm_L': (-40, 0, 6), 'upperArm_R': (-40, 0, -6), 'forearm_L': (-35, 0, 0), 'forearm_R': (-35, 0, 0)},
    # curvado na enxada
    {'spine': (28, 0, 0), 'chest': (14, 0, 0), 'thigh_L': (-30, 0, 0), 'shin_L': (30, 0, 0), 'thigh_R': (12, 0, 0),
     'upperArm_L': (-70, 0, 0), 'upperArm_R': (-50, 0, 0), 'forearm_L': (-30, 0, 0), 'forearm_R': (-60, 0, 0)},
]


def gauss(x, sigma):
    return np.exp(-(x / sigma) ** 2)


def face_dense(t):
    """Mais colunas na frente do rosto do que na nuca."""
    return t - 0.30 * np.sin(2 * np.pi * (t - 0.5)) / (2 * np.pi)


def tint(base, U, along, seed, girth=0.5, amount=0.08):
    """Cor de base com manchas largas de desgaste, sem emenda em u."""
    cycles = max(2, round(girth / 0.12))
    n = fbm2(U * cycles, along * 8, 3, (cycles, None), seed)
    return base[None, None, :] * (1 + amount * n)[..., None]


class DetailedVillager(Villager):
    """
    Mesmos parâmetros de `Villager`; gera o modelo com roupa em camadas, normal map e oclusão.

    Serve também de base a outros humanos detalhados (os inimigos): a subclasse troca os anéis
    (`_rings`), o esqueleto (`bones`), as peças (`surfaces`, `painters`, `rects`) e o que vai para o
    .json (`measures`), e reaproveita o resto (mãos, pés, sandálias, relevo de tecido, fechamento).
    """
    lx = LX                   # centro da perna esquerda (referência)
    cutout = False            # o alfa da cor recorta a malha (cabelo, pano rasgado)
    relaxed = RELAXED
    test_poses = TEST_POSES
    open_pose = OPEN          # pose da oclusão assada
    ao_lift = {}              # retângulos com a oclusão enfraquecida (ver adjust_ao)

    def __init__(self, name, **kw):
        super().__init__(name, **kw)
        # A aldeã não tem faixa na testa: o cordão das mangas fica no retângulo do nó dela
        self.rects = dict(DRECT)
        if self.woman:
            del self.rects['band']
            self.rects['tasuki'] = self.rects.pop('bandtie')

    # ---------- anéis ----------
    def tube(self, points, radii, w, flat=None, ref=(0, 0, 1)):
        k = self.k
        if flat is not None:
            flat = [f * k for f in flat] if isinstance(flat, (list, tuple)) else flat * k
        return tube([tuple(c * k for c in p) for p in points], [r * k for r in radii], w, flat=flat, ref=ref)

    def torso_at(self, y):
        """Medidas do tronco na altura y (referência): (raio lateral, raio da frente, raio de trás, z do centro)."""
        k = self.k
        ys = [t['c'].y / k for t in self.TORSO]
        val = lambda f: float(np.interp(y, ys, [f(t) / k for t in self.TORSO]))  # noqa: E731
        return (val(lambda t: t['rx']), val(lambda t: t['rz']),
                val(lambda t: t['rz'] if t['rz_back'] is None else t['rz_back']), val(lambda t: t['c'].z))

    def around_torso(self, y, grow, w):
        """Um anel em volta do tronco na altura y (referência), `grow` metros para fora."""
        rx, rz, back, cz = self.torso_at(y)
        return self.ring((0, y, cz), rx + grow, rz + grow, w, rz_back=back + grow)

    def on_torso(self, deg, y, grow):
        """Ponto sobre o tronco: `deg` graus a partir da frente (90 = lado esquerdo dele), `grow` metros para fora."""
        rx, rz, back, cz = self.torso_at(y)
        a = math.radians(deg)
        return ((rx + grow) * math.sin(a), y, cz + ((rz if math.cos(a) >= 0 else back) + grow) * math.cos(a))

    def _rings(self):
        super()._rings()
        r, ax, lm = self.ring, self.ax, self.lm
        for ring_ in self.HEAD:
            ring_['mod'] = None      # o nariz agora é relevo
        # o alto do crânio mais redondo (antes afinava num cone, escondido pela pintura)
        self.HEAD[-2] = r((0, 1.660, HZ), 0.064, 0.074, {'head': 1}, rz_back=0.082)
        self.HEAD[-1] = r((0, 1.674, HZ), 0.034, 0.040, {'head': 1}, rz_back=0.044)
        # ombro caído: a manga nasce mais para dentro e desce em rampa
        self.ARM[0] = r((ax - 0.050, 1.410, 0), 0.012, 0.016, {'chest': 0.7, 'upperArm_L': 0.3})
        self.ARM[1] = r((ax - 0.034, 1.402, 0), 0.030, 0.038, {'chest': 0.5, 'upperArm_L': 0.5})
        self.ARM[2] = r((ax - 0.016, 1.384, 0), 0.043, 0.051, {'chest': 0.3, 'upperArm_L': 0.7})
        self.ARM[3] = r((ax - 0.004, 1.350, 0), 0.050, 0.057, {'chest': 0.1, 'upperArm_L': 0.9})
        self.SLEEVE = self.ARM[:7]
        self.FOREARM = [r((ax, 1.205, 0), 0.040 * lm, 0.044 * lm, {'upperArm_L': 1})] + self.ARM[7:]

        w = {'hips': 0.5, 'spine': 0.5}
        long = self.woman
        obi_top = OBI_TOP[long]
        self.OBI = [self.around_torso(y, 0.007, w) for y in (OBI_BOTTOM - 0.004, (OBI_BOTTOM + obi_top) / 2, obi_top + 0.004)]
        hw = {'head': 1}
        if long:
            # nó largo da faixa, atrás
            zb = -0.124
            self.OBI_KNOT = self.tube([(-0.062, 1.050, zb + 0.004), (0, 1.052, zb - 0.012), (0.062, 1.050, zb + 0.004)],
                                      [0.032, 0.040, 0.032], w, flat=[0.010, 0.017, 0.010], ref=(0, 0, -1))
            self.OBI_TAILS = []
            # cordão das mangas (tasuki): sobe pela frente do ombro, cruza nas costas e passa sob o outro braço.
            # Só a metade esquerda; a outra é o espelho.
            path = [(92, 1.262), (52, 1.330), (50, 1.380), (62, 1.410), (118, 1.410), (140, 1.380), (158, 1.340), (180, 1.296), (214, 1.268), (268, 1.262)]
            self.TASUKI = self.tube([self.on_torso(deg, y, 0.004) for deg, y in path], [0.0058] * len(path), {'chest': 1}, ref=(0, 1, 0))
            # pontas do nó do lenço, na nuca
            self.SCARF_TAILS = [
                self.tube([(-0.010, 1.470, -0.104), (-0.024, 1.440, -0.106), (-0.030, 1.412, -0.100)], [0.010, 0.014, 0.015], hw, flat=0.003, ref=(0, 0, -1)),
                self.tube([(0.012, 1.470, -0.104), (0.022, 1.446, -0.108), (0.026, 1.426, -0.104)], [0.010, 0.013, 0.014], hw, flat=0.003, ref=(0, 0, -1)),
            ]
        else:
            z0 = 0.124
            self.OBI_KNOT = self.tube([(-0.030, 1.020, z0 - 0.004), (0, 1.022, z0 + 0.010), (0.030, 1.020, z0 - 0.004)],
                                      [0.013, 0.021, 0.013], w, flat=[0.008, 0.013, 0.008])
            hang = {'hips': 1}
            self.OBI_TAILS = [
                self.tube([(-0.008, 1.014, z0 + 0.008), (-0.022, 0.972, z0 + 0.016), (-0.030, 0.925, z0 + 0.016)], [0.012, 0.015, 0.016], hang, flat=0.0035),
                self.tube([(0.010, 1.014, z0 + 0.009), (0.020, 0.980, z0 + 0.018), (0.024, 0.950, z0 + 0.018)], [0.012, 0.014, 0.015], hang, flat=0.0035),
            ]
            # faixa de pano torcido na testa (hachimaki), com o nó atrás
            self.BAND = [
                r((0, 1.597, HZ), 0.0875, 0.1025, hw, rz_back=0.1100),
                r((0, 1.611, HZ), 0.0880, 0.1025, hw, rz_back=0.1100),
                r((0, 1.625, HZ), 0.0860, 0.1000, hw, rz_back=0.1075),
            ]
            zb = HZ - 0.112
            self.BAND_KNOT = self.tube([(-0.018, 1.611, zb + 0.002), (0, 1.610, zb - 0.010), (0.018, 1.611, zb + 0.002)],
                                       [0.010, 0.016, 0.010], hw, flat=[0.008, 0.012, 0.008], ref=(0, 0, -1))
            self.BAND_TAILS = [
                self.tube([(-0.006, 1.606, zb - 0.010), (-0.018, 1.570, zb - 0.014), (-0.026, 1.530, zb - 0.010)], [0.009, 0.012, 0.013], hw, flat=0.003, ref=(0, 0, -1)),
                self.tube([(0.008, 1.606, zb - 0.011), (0.016, 1.578, zb - 0.016), (0.019, 1.550, zb - 0.014)], [0.009, 0.011, 0.012], hw, flat=0.003, ref=(0, 0, -1)),
            ]

        # Punho fechado, com o polegar por cima dos dedos
        hd = {'hand_L': 1}
        self.THUMB = self.tube([(ax - 0.003, 0.850, 0.024), (ax - 0.009, 0.828, 0.044), (ax - 0.016, 0.803, 0.050), (ax - 0.022, 0.784, 0.042)],
                               [0.0135, 0.0120, 0.0105, 0.0070], hd, ref=(1, 0, 0))

        # Pé descalço na sandália de palha
        fw = {'foot_L': 1}
        fr = lambda y, z, rx, top, bottom: r((LX, y, z), rx, top, fw, rz_back=bottom, f_axis=UP)  # noqa: E731
        self.FOOT = [
            fr(0.040, -0.064, 0.016, 0.020, 0.020), fr(0.048, -0.048, 0.030, 0.040, 0.034), fr(0.050, -0.016, 0.036, 0.054, 0.037),
            fr(0.044, 0.030, 0.040, 0.041, 0.031), fr(0.038, 0.080, 0.045, 0.030, 0.025), fr(0.032, 0.125, 0.048, 0.024, 0.019),
            fr(0.027, 0.160, 0.044, 0.019, 0.014), fr(0.024, 0.182, 0.030, 0.013, 0.011),
        ]
        sr = lambda z, rx: r((LX, 0.0065, z), rx, 0.0065, fw, f_axis=UP, power=0.4)  # noqa: E731
        self.SOLE = [sr(-0.070, 0.022), sr(-0.058, 0.034), sr(-0.020, 0.040), sr(0.040, 0.045), sr(0.120, 0.053), sr(0.168, 0.049),
                     sr(0.190, 0.034), sr(0.198, 0.018)]
        post = (LX - 0.012, 0.045, 0.150)   # a tira passa entre o dedão e o segundo dedo
        self.STRAPS = [
            self.tube([post, (LX + 0.012, 0.066, 0.112), (LX + 0.037, 0.062, 0.070), (LX + 0.047, 0.030, 0.030), (LX + 0.046, 0.010, 0.016)],
                      [0.0050, 0.0055, 0.0055, 0.0055, 0.0050], fw, ref=UP),
            self.tube([post, (LX - 0.027, 0.064, 0.112), (LX - 0.039, 0.062, 0.070), (LX - 0.043, 0.030, 0.030), (LX - 0.041, 0.010, 0.016)],
                      [0.0050, 0.0055, 0.0055, 0.0055, 0.0050], fw, ref=UP),
        ]

    # ---------- relevo ----------
    def cloth_micro(self, seed, amount=1.0, girth=0.5):
        """Relevo fino de tecido: vincos miúdos sem direção dominante e o grão. `girth` = volta da peça (m)."""
        k = self.k
        cycles = max(3, round(girth / 0.045))

        def fn(U, V, P):
            y = P[..., 1] / k
            fine = fold_field(U, y, cycles, 22, seed) * 0.0006 + fold_field(U, y, cycles * 2, 50, seed + 5) * 0.0003
            return k * amount * (fine + weave(U, y, cycles * 10, 420, seed + 9) * 0.00020)
        return fn

    def collar(self, U, y):
        """Gola cruzada. Devolve (pele, borda, por_cima): o V aberto no pescoço, a tira da gola e a aba de cima."""
        du = np.abs(U - 0.5)
        open_w = 0.078 * smoothstep(LAP_TOP, 1.432, y)
        skin = (du < open_w) & (y > LAP_TOP)
        edge = band(du, open_w + 0.011, 0.012, 0.003) * (y > LAP_TOP)
        obi_top = OBI_TOP[self.woman]
        lap_u = np.where(y > obi_top, 0.5 - 0.085 * (LAP_TOP - y) / (LAP_TOP - obi_top), 0.415 - 0.02 * np.clip((obi_top - y) / 0.25, 0, 2))
        low = (y <= LAP_TOP + 0.005)
        lap = band(U, lap_u - 0.011, 0.012, 0.003) * low * (y > obi_top - 0.01)
        nape = smoothstep(1.424, 1.430, y) * (du >= open_w)
        over = smoothstep(-0.004, 0.004, U - lap_u) * (1 - smoothstep(0.03, 0.10, U - lap_u)) * low
        return skin, np.maximum(np.maximum(edge, lap), nape), over

    def apron(self, U, y):
        """Avental da aldeã (maekake), na frente, da faixa até acima da barra. Devolve (dentro, borda).
        É uma camada do próprio kosode: um pano solto atravessava a saia a cada passo."""
        du = np.abs(U - 0.5)
        bottom = HEM[True] + 0.085
        inside = (1 - smoothstep(0.131, 0.137, du)) * smoothstep(bottom - 0.003, bottom + 0.003, y) * (1 - smoothstep(OBI_BOTTOM + 0.008, OBI_BOTTOM + 0.014, y))
        edge = np.maximum(band(du, 0.126, 0.007, 0.004), band(y, bottom + 0.012, 0.007, 0.004)) * inside
        return inside, edge

    def patch(self, U, y):
        px, py = (U - 0.665) / 0.050, (y - 0.90) / 0.045
        inside = (np.abs(px) < 1) & (np.abs(py) < 1)
        stitch = inside & ((np.abs(px) > 0.82) | (np.abs(py) > 0.82)) & (np.mod((px + py) * 6, 1.0) < 0.5)
        return inside, stitch

    def torso_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        obi_top = OBI_TOP[self.woman]
        h = 0.0060 * gauss(y - (obi_top + 0.040), 0.030) * (0.6 + 0.4 * fold_field(U, y, 5, 6, s + 1))      # pano solto sobre a faixa
        if self.woman:
            h = h + 0.0065 * gauss(y - 0.955, 0.022) * (0.7 + 0.3 * fold_field(U, y, 7, 5, s + 7))           # a sobra do kosode arregaçado, dobrada sob a faixa
            h = h + 0.0030 * fold_field(U, y, 5, 3, s + 8) * (1 - smoothstep(0.50, 0.90, y))                  # pregas compridas da saia
        h = h + 0.0050 * fold_field(U, y, 6, 5, s + 2) * (1 - smoothstep(0.86, OBI_BOTTOM, y))               # pregas da barra
        side = np.maximum(gauss(np.abs(U - 0.5) - 0.25, 0.06), 0)
        h = h + 0.0040 * fold_field(U, y, 4, 22, s + 3, 0.6) * side * gauss(y - 1.30, 0.07)                   # axilas
        h = h + 0.0025 * fold_field(U, y, 5, 14, s + 4, 0.4) * gauss(y - 1.17, 0.08)                          # tronco
        return k * h

    def torso_micro(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        skin, edge, over = self.collar(U, y)
        inside, stitch = self.patch(U, y)
        h = self.cloth_micro(s + 5, girth=0.9)(U, V, P) / k
        h = h + 0.0022 * edge + 0.0014 * over + 0.0009 * inside + 0.0006 * stitch
        if self.woman:
            apron, hem = self.apron(U, y)
            h = h + 0.0024 * apron + 0.0008 * hem
        return k * np.where(skin, -0.0020, h)

    def hair_mask(self, U, y):
        du = np.abs(U - 0.5)
        nape = 1.478 + 0.03 * smoothstep(0.36, 0.30, du)
        hairline = 1.624 - 0.030 * smoothstep(0.08, 0.22, du)
        m = smoothstep(0.280, 0.310, du) * smoothstep(nape, nape + 0.016, y)
        m = np.maximum(m, smoothstep(0.200, 0.230, du) * smoothstep(1.556, 1.576, y))
        return np.maximum(m, smoothstep(hairline - 0.008, hairline + 0.006, y))

    def scarf_mask(self, U, y):
        """Lenço da aldeã (tenugui): cobre o topo, as orelhas e a nuca."""
        du = np.abs(U - 0.5)
        front = 1.606 - 0.050 * smoothstep(0.10, 0.24, du)
        return np.maximum(smoothstep(front - 0.005, front + 0.005, y), smoothstep(0.228, 0.248, du) * smoothstep(1.466, 1.484, y))

    def head_disp(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        du = U - 0.5
        a = np.abs(du)
        soft = 0.72 if self.woman else 1.0       # traços mais suaves nela
        h = 0.0185 * soft * gauss(du, 0.032 * soft) * np.exp(-((y - 1.514) / np.where(y > 1.514, 0.030, 0.009)) ** 2)   # nariz
        h = h + 0.0060 * soft * gauss(du, 0.017) * band(y, 1.548, 0.014, 0.012)                               # ponte do nariz
        h = h + 0.0050 * soft ** 2 * gauss(y - 1.571, 0.007) * (1 - smoothstep(0.10, 0.14, a))                # arcada
        h = h + 0.0032 * gauss(du, 0.050) * gauss(y - 1.487, 0.0075)                                          # boca
        h = h + 0.0045 * gauss(du, 0.055) * gauss(y - 1.457, 0.012)                                           # queixo
        h = h - 0.0020 * gauss(du, 0.040) * gauss(y - 1.473, 0.005)                                           # sulco sob o lábio
        for s in (-1, 1):
            d = du - s * EYE_U
            h = h - 0.0085 * gauss(d, 0.036) * gauss(y - 1.555, 0.012)                                        # órbita
            h = h + 0.0032 * gauss(d, 0.024) * gauss(y - EYE_Y, 0.0055)                                       # globo
            h = h + 0.0045 * gauss(du - s * 0.105, 0.045) * gauss(y - 1.528, 0.015)                           # maçã do rosto
            h = h - (0.0 if self.woman else 0.0035) * gauss(du - s * 0.125, 0.050) * gauss(y - 1.492, 0.018)  # face encovada (só nele)
            h = h + 0.0130 * gauss(du - s * 0.255, 0.024) * gauss(y - 1.535, 0.024)                           # orelha
            h = h - 0.0050 * gauss(du - s * 0.250, 0.010) * gauss(y - 1.537, 0.012)                           # a concha
        h = h + 0.0022 * self.hair_mask(U, y)
        if self.woman:
            scarf = self.scarf_mask(U, y)
            h = h + scarf * (0.0050 + 0.0025 * fold_field(U, y, 7, 16, self.seed + 26, 0.5))                  # o pano, com as dobras
        return k * h

    def head_micro(self, U, V, P):
        k, s0 = self.k, self.seed
        y = P[..., 1] / k
        du = U - 0.5
        a = np.abs(du)
        hair = self.hair_mask(U, y)
        h = 0.00028 * np.sin(U * 2 * np.pi * 64 + 14 * y + 2 * perlin2(U * 8, y * 30, (8, None), s0 + 31)) * hair   # fios
        skin = 1 - hair
        h = h - 0.0012 * band(y, 1.4880 + 0.03 * a, 0.0022, 0.0018) * (1 - smoothstep(0.046, 0.056, a)) * skin        # a linha da boca
        h = h - 0.0010 * gauss(a - 0.020, 0.008) * gauss(y - 1.509, 0.0035)                                           # narinas
        h = h - 0.0006 * gauss(a - 0.045, 0.008) * band(y, 1.500, 0.012, 0.010)                                       # vinco do nariz à boca
        for s in (-1, 1):
            d = (du - s * EYE_U) / 0.027
            lid = (y - EYE_Y) / 0.0066 - 0.9 + 0.5 * d ** 2
            h = h - 0.0008 * band(lid, 0.0, 0.22, 0.15) * (np.abs(d) < 1.15)                                          # pálpebra de cima
            h = h - 0.0004 * band((y - EYE_Y) / 0.0066 + 1.2 - 0.3 * d ** 2, 0.0, 0.2, 0.15) * (np.abs(d) < 1.0)      # olheira
        if self.woman:
            scarf = self.scarf_mask(U, y)
            h = h * (1 - scarf) + scarf * self.cloth_micro(s0 + 27, 0.8, girth=0.55)(U, V, P) / k
        return k * h

    def leg_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        h = 0.0035 * fold_field(U, y, 3, 30, s + 41, 0.5) * gauss(y - 0.49, 0.06)                             # joelho
        h = h + 0.0030 * fold_field(U, y, 4, 12, s + 42, 0.4) * smoothstep(0.55, 0.80, y)                     # coxa
        h = h + 0.0030 * fold_field(U, y, 3, 26, s + 43, 0.3) * gauss(y - 0.20, 0.06)                         # pano juntando no tornozelo
        if self.woman:
            return k * 0.0015 * fold_field(U, y, 3, 30, s + 43, 0.3) * band(y, 0.26, 0.12, 0.04)             # só o pano da perneira
        return k * h * smoothstep(ANKLE, ANKLE + 0.02, y)

    def leg_micro(self, U, V, P):
        k = self.k
        y = P[..., 1] / k
        if self.woman:
            # perneira de pano (kyahan), amarrada em cima e embaixo; acima dela, a pele
            wrap = smoothstep(ANKLE - 0.002, ANKLE + 0.002, y) * (1 - smoothstep(KYAHAN_TOP - 0.002, KYAHAN_TOP + 0.002, y))
            ties = np.maximum(band(y, KYAHAN_TOP - 0.022, 0.007, 0.003), band(y, ANKLE + 0.024, 0.007, 0.003))
            return k * wrap * (0.0020 + 0.0014 * ties) + self.cloth_micro(self.seed + 44, girth=0.3)(U, V, P) * wrap
        cloth = smoothstep(ANKLE - 0.002, ANKLE + 0.002, y)
        h = self.cloth_micro(self.seed + 44, girth=0.4)(U, V, P) / k * cloth + 0.0016 * cloth
        return k * (h + 0.0014 * band(y, ANKLE + 0.010, 0.006, 0.003))                                        # a amarra da barra

    def sleeve_disp(self, U, V, P):
        k, s = self.k, self.seed
        y = P[..., 1] / k
        h = 0.0032 * fold_field(U, y, 3, 9, s + 51, 0.9) * (1 - smoothstep(1.22, 1.36, y))                   # pano caído até a boca
        h = h + 0.0020 * fold_field(U, y, 3, 14, s + 52, 0.9) * gauss(y - 1.36, 0.04)                         # ombro
        return k * h

    def hand_micro(self, U, V, P):
        k = self.k
        z = P[..., 2] / k
        grooves = np.maximum.reduce([band(z, zz, 0.0022, 0.0020) for zz in (-0.012, 0.008, 0.028)])           # entre os dedos fechados
        knuckles = band(V, 0.62, 0.05, 0.04)
        return k * (-0.0012 * grooves * smoothstep(0.38, 0.55, V) + 0.0006 * knuckles)

    def toe_gaps(self, P):
        k = self.k
        x, z = P[..., 0] / k - self.lx, P[..., 2] / k
        return np.maximum.reduce([band(x, xx, 0.0016, 0.0016) for xx in (-0.012, 0.006, 0.020, 0.032)]) * smoothstep(0.138, 0.150, z)

    def foot_disp(self, U, V, P):
        k = self.k
        x, z = P[..., 0] / k - self.lx, P[..., 2] / k
        return -k * 0.0080 * gauss(x + 0.012, 0.0045) * smoothstep(0.130, 0.160, z)                          # o dedão separado

    def foot_micro(self, U, V, P):
        k = self.k
        z = P[..., 2] / k
        return k * (-0.0012 * self.toe_gaps(P) + 0.0005 * band(z, 0.150, 0.004, 0.004))

    def sole_micro(self, U, V, P):
        return self.k * (0.0012 * np.sin(P[..., 2] / self.k * 520) + 0.0005 * perlin2(U * 30, V * 60, (30, None), self.seed + 72))

    def rope_micro(self, U, V, P):
        return self.k * 0.0010 * np.sin((U * 3 + V * 26) * 2 * np.pi)

    def band_micro(self, U, V, P):
        return self.k * (0.0012 * np.sin((U * 36 + V * 1.2) * 2 * np.pi) + 0.0003 * perlin2(U * 60, V * 6, (60, None), self.seed + 25))   # pano torcido

    def obi_micro(self, U, V, P):
        y = P[..., 1] / self.k
        return self.k * 0.0010 * np.sin((y - OBI_BOTTOM) / 0.022 * 2 * np.pi) + self.cloth_micro(self.seed + 6, 0.6, girth=0.9)(U, V, P)

    def bun_micro(self, U, V, P):
        if self.woman:
            return self.cloth_micro(self.seed + 82, 0.8, girth=0.12)(U, V, P)
        return self.k * (0.0008 * np.sin(U * 2 * np.pi * 14 + 5 * V) + 0.0016 * band(V, 0.16, 0.07, 0.03))

    # ---------- pintura ----------
    def cloth(self, base, U, y, seed, girth=0.5):
        col = tint(base, U, y, seed, girth, 0.10)
        fade = fbm2(U * max(2, round(girth / 0.2)), y * 3, 2, (max(2, round(girth / 0.2)), None), seed + 2)
        return col * (1 + 0.07 * fade)[..., None]

    def skin(self, U, along, seed, girth=0.2):
        return tint(self.c['skin'], U, along, seed, girth, 0.05)

    def dpaint_torso(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        col = self.cloth(c['kosode'], U, y, s + 1, 0.9)
        col = col * (1 - 0.03 * band(np.mod(U * 40, 1.0), 0.5, 0.16, 0.10))[..., None]                      # listras finas, quase apagadas
        col = col * (1 - 0.10 * smoothstep(0.30, 0.48, du))[..., None]
        inside, stitch = self.patch(U, y)
        col = np.where(inside[..., None], self.cloth(c['patch'], U, y, s + 2, 0.9), col)
        col = np.where(stitch[..., None], flat(c['thread'], U), col)
        skin_mask, edge, over = self.collar(U, y)
        skin = self.skin(U, y, s + 3, 0.9) * 0.93
        skin = mix(skin, c['skin_dark'], (1 - smoothstep(1.30, 1.40, y)) * 0.35 + smoothstep(1.425, 1.444, y) * 0.35)
        col = np.where(skin_mask[..., None], skin, col)
        col = mix(col, self.cloth(c['collar'], U, y, s + 4, 0.9), edge)
        if self.woman:
            apron, hem = self.apron(U, y)
            cloth = self.cloth(c['apron'], U, y, s + 6, 0.9)
            col = mix(col, cloth * (1 - 0.22 * hem)[..., None], apron)
            col = mix(col, flat(c['cord'], U), band(y, OBI_BOTTOM - 0.010, 0.006, 0.003))                    # cordão do avental
        hem = HEM[self.woman]
        return col * (1 - 0.25 * band(y, hem + 0.022, 0.004, 0.003))[..., None]                              # bainha

    def dpaint_head(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        du = np.abs(U - 0.5)
        side = np.sign(U - 0.5)
        dark = c['skin_dark']
        skin = self.skin(U, y, s + 21, 0.55)
        skin = mix(skin, dark, smoothstep(0.15, 0.30, du) * 0.22)
        skin = mix(skin, dark, (1 - smoothstep(1.440, 1.462, y)) * 0.35)
        w = self.woman
        if not w:
            stubble = (1 - smoothstep(0.10, 0.20, du)) * (1 - smoothstep(1.490, 1.508, y)) * smoothstep(1.445, 1.458, y)
            skin = mix(skin, srgb('#5d5148'), stubble * 0.30)
        skin = mix(skin, c['lip'], gauss(du - 0.105, 0.035) * gauss(y - 1.522, 0.014) * (0.26 if w else 0.16))   # sol nas maçãs
        skin = mix(skin, dark, gauss(du - 0.125, 0.045) * gauss(y - 1.492, 0.018) * (0.10 if w else 0.30))       # face encovada
        skin = mix(skin, dark, gauss(du - 0.064, 0.040) * gauss(y - 1.556, 0.011) * 0.30)                    # órbitas
        skin = mix(skin, dark, gauss(du - 0.030, 0.010) * band(y, 1.526, 0.016, 0.010) * 0.30)               # lados do nariz
        ear = gauss(du - 0.255, 0.024) * gauss(y - 1.535, 0.024)
        skin = mix(skin, dark, gauss(du - 0.250, 0.010) * gauss(y - 1.537, 0.012) * 0.6 + smoothstep(0.2, 0.5, ear) * 0.12)
        nostril = gauss(du - 0.020, 0.008) * gauss(y - 1.509, 0.0032)
        skin = mix(skin, srgb('#2a1710'), smoothstep(0.4, 0.8, nostril) * 0.85)
        mouth_y = 1.4880 + 0.03 * du
        skin = mix(skin, c['lip'], band(y, 1.4840, 0.0050, 0.003) * (1 - smoothstep(0.030, 0.044, du)) * (0.8 if w else 0.5))
        skin = mix(skin, srgb('#3b1f17'), band(y, mouth_y, 0.0022, 0.0016) * (1 - smoothstep(0.046, 0.056, du)) * 0.9)

        for sgn in (-1, 1):
            cu = 0.5 + sgn * EYE_U
            eu = (U - cu) / 0.0270
            ey = (y - EYE_Y) / 0.0080 - 0.14 * eu * sgn
            e = eu ** 2 + ey ** 2
            inside = e < 1.0
            white = shade(srgb('#d2cabb'), 1 - 0.35 * np.clip(e, 0, 1))
            skin = mix(skin, white, 1 - smoothstep(0.85, 1.0, e))
            iris = ((U - cu) / 0.0125) ** 2 + ((y - EYE_Y) / 0.0072) ** 2
            skin = mix(skin, srgb('#2c1a10'), (1 - smoothstep(0.7, 1.0, iris)) * inside)
            skin = mix(skin, srgb('#080504'), (1 - smoothstep(0.2, 0.4, iris)) * inside)
            glint = ((U - cu + 0.004) / 0.0032) ** 2 + ((y - EYE_Y - 0.0030) / 0.0017) ** 2
            skin = mix(skin, srgb('#ffffff'), (1 - smoothstep(0.6, 1.0, glint)) * 0.7 * inside)
            lid = (1 - smoothstep(1.0, 1.9, e)) * smoothstep(0.6, 1.0, e) * (ey > -0.25)
            skin = mix(skin, srgb('#1a100c'), lid)
            brow_y = EYE_Y + 0.0170 - 0.05 * (du - 0.06) ** 2 * 10
            brow = band(y, brow_y + 0.002, 0.0022 if w else 0.0032, 0.0018) * smoothstep(0.016, 0.026, du) * (1 - smoothstep(0.098, 0.114, du))
            skin = mix(skin, srgb('#17100c'), brow * (side == sgn))

        strands = np.sin(U * 2 * np.pi * 64 + 14 * y + 2 * perlin2(U * 8, y * 30, (8, None), s + 31))
        hair = shade(c['hair'], 1.0 + 0.35 * strands + 0.4 * smoothstep(1.60, 1.68, y))
        col = mix(skin, hair, self.hair_mask(U, y))
        if w:
            # lenço índigo de pintas miúdas; uma mecha de cabelo aparece na testa
            wrap = self.cloth(c['headcloth'], U, y, s + 25, 0.55)
            dots = band(np.mod(U * 30 + 0.5 * np.floor(y * 110), 1.0), 0.5, 0.16, 0.08) * band(np.mod(y * 110, 1.0), 0.5, 0.20, 0.08)
            wrap = mix(wrap, c['headcloth_mark'], dots * 0.7)
            scarf = self.scarf_mask(U, y)
            col = col * (1 - 0.30 * smoothstep(0.0, 0.5, scarf) * (1 - scarf))[..., None]                    # sombra da borda
            return mix(col, wrap, smoothstep(0.4, 0.6, scarf))
        return col * (1 - 0.30 * band(y, 1.590, 0.008, 0.006))[..., None]                                    # sombra da faixa

    def dpaint_leg(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        ankle = self.skin(U, y, s + 47) * 0.92
        if self.woman:
            kyahan = self.cloth(c['legs'], U, y, s + 41, 0.3)
            ties = np.maximum(band(y, KYAHAN_TOP - 0.022, 0.007, 0.003), band(y, ANKLE + 0.024, 0.007, 0.003))
            kyahan = mix(kyahan, flat(c['cord'], U), ties)
            wrap = smoothstep(ANKLE - 0.002, ANKLE + 0.002, y) * (1 - smoothstep(KYAHAN_TOP - 0.002, KYAHAN_TOP + 0.002, y))
            return mix(ankle, kyahan, wrap)
        col = self.cloth(c['legs'], U, y, s + 41, 0.4)
        col = col * (1 - 0.30 * band(y, ANKLE + 0.010, 0.006, 0.004))[..., None]                             # barra amarrada
        return mix(ankle, col, smoothstep(ANKLE - 0.002, ANKLE + 0.002, y))

    def dpaint_sleeve(self, U, V, P):
        c, s, k = self.c, self.seed, self.k
        y = P[..., 1] / k
        col = self.cloth(c['kosode'], U, y, s + 51, 0.35)
        return col * (1 - 0.25 * band(y, SLEEVE_END + 0.014, 0.004, 0.003))[..., None]                       # bainha

    def dpaint_forearm(self, U, V, P):
        s, k = self.seed, self.k
        y = P[..., 1] / k
        skin = self.skin(U, y, s + 55)
        return mix(skin, self.c['skin_dark'], smoothstep(0.30, 0.50, np.abs(U - 0.5)) * 0.25)

    def dpaint_hand(self, U, V, P):
        z = P[..., 2] / self.k
        skin = self.skin(U, V * 0.1, self.seed + 61, 0.16)
        grooves = np.maximum.reduce([band(z, zz, 0.0022, 0.0020) for zz in (-0.012, 0.008, 0.028)])
        skin = mix(skin, self.c['skin_dark'], grooves * smoothstep(0.38, 0.55, V) * 0.7)
        return mix(skin, self.c['skin_dark'], smoothstep(0.85, 1.0, V) * 0.3)

    def dpaint_thumb(self, U, V, P):
        skin = self.skin(U, V * 0.07, self.seed + 62, 0.07)
        nail = smoothstep(0.78, 0.84, V) * (1 - smoothstep(0.12, 0.2, np.abs(U - 0.5)))
        return mix(skin, self.c['skin'] * 1.12, nail * 0.6)

    def dpaint_foot(self, U, V, P):
        s = self.seed
        z = P[..., 2] / self.k
        skin = self.skin(U, z, s + 71, 0.2) * 0.94
        skin = mix(skin, self.c['skin_dark'], self.toe_gaps(P) * 0.8)
        skin = mix(skin, self.c['skin_dark'], smoothstep(0.30, 0.42, np.abs(U - 0.5)) * 0.45)                 # a sola, suja
        return skin

    def dpaint_sole(self, U, V, P):
        z = P[..., 2] / self.k
        return shade(self.c['straw'], 0.80 + 0.12 * np.sin(z * 520) + 0.10 * perlin2(U * 30, V * 30, (30, None), self.seed + 72))

    def dpaint_cord(self, U, V, P):
        return shade(self.c['straw'], 0.66 + 0.18 * np.sin((U * 3 + V * 26) * 2 * np.pi))

    def dpaint_obi(self, U, V, P):
        y = P[..., 1] / self.k
        col = self.cloth(self.c['obi'], U, y, self.seed + 5, 0.9)
        return col * (1 - 0.16 * band(np.mod((y - OBI_BOTTOM) / 0.022, 1.0), 0.5, 0.08, 0.08))[..., None]

    def dpaint_tie(self, U, V, P):
        return self.cloth(self.c['obi'], U, V * 0.1, self.seed + 7, 0.1)

    def dpaint_band(self, U, V, P):
        col = self.cloth(self.c['headcloth'], U, V * 0.03, self.seed + 25, 0.6)
        return col * (0.88 + 0.16 * np.sin((U * 36 + V * 1.2) * 2 * np.pi))[..., None]

    def dpaint_bandtie(self, U, V, P):
        return self.cloth(self.c['headcloth'], U, V * 0.08, self.seed + 26, 0.1)

    def dpaint_tasuki(self, U, V, P):
        return shade(self.c['cord'], 0.90 + 0.14 * np.sin((U * 2 + V * 60) * 2 * np.pi))

    def dpaint_bun(self, U, V, P):
        if self.woman:
            return self.cloth(self.c['headcloth'], U, V * 0.08, self.seed + 81, 0.12)
        strands = np.sin(U * 2 * np.pi * 14 + 5 * V)
        hair = shade(self.c['hair'], 1.0 + 0.4 * strands)
        return mix(hair, self.c['headcloth'], band(V, 0.16, 0.07, 0.03))   # o cordão que prende o nó

    # ---------- montagem ----------
    def surfaces(self):
        k, s = self.k, self.seed
        R = self.rects
        long = self.woman
        head = Surface(self.HEAD, R['head'], 24, 1, disp=self.head_disp, micro=self.head_micro, u_warp=face_dense, cap_end=0.006 * k)
        head.v_rows = np.array([head.v_at(y * k) for y in HEAD_ROWS])
        tie = lambda rings, rows, seed: Surface(rings, R['tie'], 6, rows, micro=self.cloth_micro(seed, 0.6, girth=0.1), cap_start=True, cap_end=True)  # noqa: E731
        center = [
            Surface(self.TORSO, R['torso'], 20, 16 if long else 14, disp=self.torso_disp, micro=self.torso_micro, lip_start=(0.010 * k, 0.012 * k)),
            Surface(self.OBI, R['obi'], 22, 2, micro=self.obi_micro, lip_start=(0.007 * k, 0.003 * k), lip_end=(0.007 * k, 0.003 * k)),
            tie(self.OBI_KNOT, 3, s + 8),
        ] + [tie(t, 3 - i, s + 9 + i) for i, t in enumerate(self.OBI_TAILS)] + [
            head,
            Surface(self.BUN, R['bun'], 8, 5, micro=self.bun_micro, cap_start=True, cap_end=True),
        ]
        if long:
            center += [
                Surface(self.SCARF_TAILS[0], R['bun'], 6, 3, cap_start=True, cap_end=True),
                Surface(self.SCARF_TAILS[1], R['bun'], 6, 2, cap_start=True, cap_end=True),
            ]
        else:
            btie = lambda rings, rows: Surface(rings, R['bandtie'], 6, rows, cap_start=True, cap_end=True)  # noqa: E731
            center += [
                Surface(self.BAND, R['band'], 18, 2, micro=self.band_micro, lip_start=(0.004 * k, 0.002 * k), lip_end=(0.004 * k, 0.002 * k)),
                btie(self.BAND_KNOT, 3), btie(self.BAND_TAILS[0], 3), btie(self.BAND_TAILS[1], 2),
            ]
        limbs = [
            Surface(self.LEG, R['leg'], 10, 11, disp=self.leg_disp, micro=self.leg_micro),
            Surface(self.FOOT, R['foot'], 10, 8, disp=self.foot_disp, micro=self.foot_micro, cap_start=True, cap_end=True),
            Surface(self.SOLE, R['sole'], 8, 5, micro=self.sole_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[0], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.STRAPS[1], R['cord'], 4, 4, micro=self.rope_micro, cap_start=True, cap_end=True),
            Surface(self.SLEEVE, R['sleeve'], 12, 8, disp=self.sleeve_disp, micro=self.cloth_micro(s + 53, girth=0.35), cap_start=True,
                    lip_end=(0.010 * k, 0.018 * k)),
            Surface(self.FOREARM, R['forearm'], 8, 7),
            Surface(self.HAND, R['hand'], 10, 6, micro=self.hand_micro, cap_end=True),
            Surface(self.THUMB, R['thumb'], 6, 4, cap_start=True, cap_end=0.004 * k),
        ]
        if long:
            limbs.append(Surface(self.TASUKI, R['tasuki'], 4, 11, micro=self.rope_micro, cap_start=True, cap_end=True))
        return center, limbs

    def painters(self):
        return {
            'torso': self.dpaint_torso, 'head': self.dpaint_head, 'leg': self.dpaint_leg, 'sleeve': self.dpaint_sleeve,
            'forearm': self.dpaint_forearm, 'hand': self.dpaint_hand, 'thumb': self.dpaint_thumb, 'foot': self.dpaint_foot,
            'sole': self.dpaint_sole, 'cord': self.dpaint_cord, 'obi': self.dpaint_obi, 'tie': self.dpaint_tie,
            'band': self.dpaint_band, 'bandtie': self.dpaint_bandtie, 'bun': self.dpaint_bun,
            'tasuki': self.dpaint_tasuki,
        }

    def closeups(self):
        """Closes da prévia: (nome, altura do centro, altura enquadrada)."""
        k = self.k
        return [('face', 1.55 * k, 0.40), ('torso', 1.15 * k, 0.62), ('hands', 0.86 * k, 0.50), ('feet', 0.16 * k, 0.50)]

    def fill(self):
        """Cor do fundo do atlas (aparece nas bordas dos retângulos)."""
        return self.c['kosode']

    def measures(self, top):
        k = self.k
        return {
            'height': round(top, 3), 'body': round(BODY * k, 3), 'eyes': round(EYE_Y * k, 3),
            'grip': round(GRIP * k, 3), 'shoulder': round(self.ax * k, 3),
        }

    def adjust_ao(self, ao):
        """
        Retoca a oclusão assada antes de ir para a cor. O bake não vê o alfa: uma casca recortada (o
        cabelo comprido) sombreia por inteiro o que cobre. `ao_lift` = {retângulo: quanto da oclusão fica}.
        """
        n = ao.shape[0]
        for name, keep in self.ao_lift.items():
            u0, v0, u1, v1 = self.rects[name]
            part = ao[round(v0 * n):round(v1 * n), round(u0 * n):round(u1 * n)]
            part[:] = np.where(part > 1.5, part, 1 - (1 - part) * keep)
        return ao

    def extra_sheets(self, arm_obj, prefix):
        """Folhas de prévia a mais, depois das de sempre (a serpente da nure-onna não cabe nelas)."""

    def finish(self, clay=False):
        import bpy

        k, name = self.k, self.name
        tag = name.upper().replace('-', '_')
        bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
        export.reset_scene()
        center, limbs = self.surfaces()
        owners = detailed.first_of_each_rect(center + limbs)
        builder, left_faces = detailed.build_mesh(center, limbs)
        textures = os.path.join(ROOT, 'assets-src', 'textures')
        normal = detailed.bake_normals(owners, DTEX, f'{name}-normal', os.path.join(textures, f'{name}-normal.png'))

        work = preview.flat_material(f'{name}-clay', (0.42, 0.42, 0.44))
        bake.add_normal_map(work, normal)
        mesh_obj = builder.to_object(name, work)
        bones = self.bones()
        arm_obj = rig.build_armature(f'{name}-rig', bones)
        rig.bind(mesh_obj, arm_obj)
        preview.setup_scene(height=1.8)
        detailed.use_cycles()
        scene = bpy.context.scene
        top = max(v.y for v in builder.verts)
        low = min(v.y for v in builder.verts)
        closeups = self.closeups()
        stats = f'triangulos={builder.triangles} vertices={len(builder.verts)} altura={top:.3f} base={low:.3f}'

        if clay:
            detailed.render_sheets(arm_obj, f'{name}-clay', closeups, self.relaxed, self.test_poses)
            self.extra_sheets(arm_obj, f'{name}-clay')
            print(f'{tag}_CLAY_OK {stats} normal={DTEX}px')
            return

        detailed.set_pose(arm_obj, self.open_pose)
        ao = self.adjust_ao(bake.bake_ao(mesh_obj, DAO, skip_faces=set(left_faces) | builder.skip_bake))
        detailed.set_pose(arm_obj, {})
        scene.cycles.samples = 24
        color = detailed.paint_color(owners, self.rects, self.painters(), DTEX, self.fill())
        color.multiply(ao, 0.85)
        image = color.to_image(name, os.path.join(textures, f'{name}.png'))
        material = preview.make_material(name, image, cutout=self.cutout)
        bake.add_normal_map(material, normal)
        mesh_obj.data.materials.clear()
        mesh_obj.data.materials.append(material)
        bpy.data.materials.remove(work)

        measures = self.measures(top)
        export.write_json(
            os.path.join(ROOT, 'frontend', 'src', 'data', f'{name}-skeleton.json'),
            {'generatedBy': f'tools/blender/build-{name}.py', 'measures': measures, 'bones': rig.local_positions(bones)},
        )
        export.save_blend(os.path.join(ROOT, 'assets-src', f'{name}.blend'))
        size = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', f'{name}.glb'), [arm_obj, mesh_obj], tangents=True, webp=88)
        detailed.render_sheets(arm_obj, name, closeups, self.relaxed, self.test_poses)
        self.extra_sheets(arm_obj, name)
        print(f'{tag}_OK {stats} glb={size / 1024:.0f} KB textura={DTEX}px')
