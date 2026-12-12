"""
Bordo japonês (momiji), a árvore ornamental do outono: tronco curto e sinuoso de casca lisa, que se
abre baixo em duas ou três pernadas tortas; copa mais larga que alta, em andares horizontais de
folhas vermelhas com ar entre eles. Visual retrô realista: madeira em poucos lados (mais no tronco,
que a Nagi vê de perto) e folhagem em placas recortadas pelo alfa da textura, com normal map das
nervuras das folhas e do relevo leve da casca. No jogo é o ponto de cor do cenário, perto das casas,
do santuário e do lago.

São três variações (a, b, c), com a mesma textura: a grande e larga, a assimétrica e a jovem.

Rodar:  blender -b -P tools/blender/build-tree-maple.py
Gera:   assets-src/tree-maple.blend, assets-src/textures/tree-maple.png,
        assets-src/textures/tree-maple-normal.png, docs/previews/tree-maple.png,
        frontend/public/assets/models/tree-maple.glb

Espaço do jogo: x = direita, y = cima, z = frente. Metros. A base do tronco fica na origem.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bpy  # noqa: E402, F401
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import export, tree  # noqa: E402
from lib.mesh import MeshBuilder, ring  # noqa: E402
from lib.textures import Canvas, fbm2, mix, smoothstep, srgb  # noqa: E402

TEX = 512
BARK_REPEAT = 1.6  # metros de tronco por repetição da casca
UP = Vector((0, 1, 0))

# Atlas: faixa da esquerda = casca (repete na vertical); o quadrado grande = o andar de folhas visto
# de cima (é o teto que a Nagi vê por baixo e o que a câmera vê do alto); embaixo, o andar visto de
# lado, baixo e largo
RECT_BARK = (0.0, 0.0, 0.25, 1.0)
RECT_TOP = (0.25, 0.25, 1.0, 1.0)
RECT_SIDE = (0.25, 0.0, 1.0, 0.25)
SIDE_ASPECT = 3.0  # largura / altura do retângulo de lado
TOP_UV = 0.485  # raio, no retângulo, onde ficam os vértices da borda do andar (longe da emenda do atlas)
TOP_SIDES = 9  # lados da cúpula de um andar: o recorte das folhas cabe no polígono sem ser cortado em reta
CARD_HANG = 0.68  # fração da placa de lado que fica abaixo do centro do andar

# Relevo do normal map: quanto a altura pintada inclina a luz (a casca é lisa; as folhas têm nervura)
BARK_RELIEF = 5.0
LEAF_RELIEF = 9.0

# Outono terroso: do vinho do miolo ao amarelo-alaranjado das pontas, sem vermelho estourado
LEAF_RAMP = [
    (0.0, srgb('#3a181b')),
    (0.25, srgb('#5f2220')),
    (0.5, srgb('#872c27')),
    (0.7, srgb('#a2402a')),
    (0.86, srgb('#b16230')),
    (1.0, srgb('#bf8a45')),
]
LEAF_UNDER = srgb('#7a2b22')  # cor por baixo das áreas transparentes
TWIG = srgb('#2e2522')

# Folha palmada: (ângulo do lobo em graus, comprimento); o lobo do meio é o maior
LOBES = {
    5: [(0, 1.0), (55, 0.88), (-55, 0.88), (112, 0.62), (-112, 0.62)],
    7: [(0, 1.0), (47, 0.92), (-47, 0.92), (94, 0.74), (-94, 0.74), (138, 0.48), (-138, 0.48)],
}
PALM = 0.27  # raio do miolo da folha, onde os lobos se juntam (em raios de folha)
LOBE_WIDTH = 0.46  # meia-largura do lobo, em frações do comprimento dele (antes do afinamento)
TEETH = 7  # dentes da serra ao longo de um lobo

# height = altura total; fork = altura da bifurcação; radius = raio do tronco; tier = raio de um andar
# de folhagem. Cada pernada tem az (graus), reach (alcance na horizontal), top (altura da ponta) e os
# galhos de segunda ordem, cada um com o seu andar: (desvio de azimute, distância do eixo, altura).
# Os de fora fecham a saia da copa; os de dentro sobem e formam o andar do meio. A primeira pernada
# é a continuação do tronco e leva a guia, que fecha o topo.
# crown = (andares em volta da guia, distância deles à guia em raios de andar, quanto a guia puxa
# para o lado da primeira pernada, em frações do alcance dela). steps = onde entram os andares menores
# em degrau: só ao lado dos andares da saia, ou também dos de dentro (na jovem, de copa pequena e rala)
VARIANTS = {
    # a maior: três pernadas, copa larga para todos os lados
    'a': dict(seed=7, height=6.2, fork=1.5, radius=0.19, tier=1.46, crown=(3, 0.8, 0.12), limbs=[
        dict(az=25, reach=2.35, top=3.35, subs=[(-41, 2.3, 3.05), (40, 2.25, 3.5), (-22, 1.7, 4.45), (30, 1.55, 4.7)]),
        dict(az=150, reach=2.6, top=2.85, subs=[(-40, 2.4, 3.15), (42, 2.5, 2.8), (18, 1.8, 4.3), (-30, 1.6, 4.05)]),
        dict(az=265, reach=2.5, top=3.1, subs=[(-38, 2.3, 2.95), (40, 2.4, 3.4), (-18, 1.7, 4.5), (28, 1.75, 4.15)]),
    ]),
    # assimétrica: o tronco segue numa pernada comprida e baixa, que puxa a copa para um lado
    'b': dict(seed=19, height=5.2, fork=1.4, radius=0.18, tier=1.33, crown=(3, 0.85, 0.5), limbs=[
        dict(az=195, reach=3.0, top=2.7, subs=[(-36, 2.7, 2.85), (38, 2.75, 2.65), (-28, 1.55, 3.45), (22, 1.75, 3.7), (4, 2.1, 3.3)]),
        dict(az=60, reach=1.35, top=3.5, subs=[(-60, 1.45, 3.15), (58, 1.4, 3.6), (8, 0.8, 4.2)]),
        dict(az=318, reach=1.7, top=3.1, subs=[(-48, 1.7, 3.25), (46, 1.5, 3.5), (-8, 1.0, 4.0)]),
    ]),
    # jovem: mais ereta e estreita, duas pernadas
    'c': dict(seed=31, height=4.4, fork=1.45, radius=0.16, tier=1.05, crown=(3, 0.75, 0.15), steps='all', limbs=[
        dict(az=40, reach=1.2, top=3.15, subs=[(-62, 1.4, 2.95), (58, 1.35, 3.3), (-12, 0.75, 3.65), (34, 0.9, 3.8)]),
        dict(az=215, reach=1.45, top=2.85, subs=[(-58, 1.45, 3.1), (56, 1.4, 2.8), (14, 0.85, 3.55), (-28, 0.9, 3.4)]),
    ]),
}


# ---------- textura ----------
# Cada pintura devolve a cor (e o alfa, na folhagem) e a altura do relevo, que vira o normal map.
def ramp(t):
    """Cor da folha para o tom t (0 = vinho do miolo, 1 = amarelo-alaranjado da ponta exposta)."""
    t = np.clip(t, 0, 1)
    stops = [s for s, _ in LEAF_RAMP]
    return np.stack([np.interp(t, stops, [c[k] for _, c in LEAF_RAMP]) for k in range(3)], axis=-1)


def window(X, Y, cx, cy, r):
    """Fatia da grade que cobre o quadrado de lado 2r em volta de (cx, cy): cada folha só pinta ali."""
    xs, ys = X[0], Y[:, 0]
    return (slice(np.searchsorted(ys, cy - r), np.searchsorted(ys, cy + r)),
            slice(np.searchsorted(xs, cx - r), np.searchsorted(xs, cx + r)))


def leaf_shape(X, Y, cx, cy, r, rot, points):
    """
    Folha palmada: um miolo pequeno de onde saem os lobos lanceolados (estreitos na base, largos no
    meio, ponta fina) com a borda serrilhada, e o cabinho do lado oposto ao lobo do meio.
    Devolve a máscara da folha, a distância ao centro (0 a 1 na ponta do lobo maior), a nervura de
    cada lobo (0 a 1) e a máscara do cabinho.
    """
    dx, dy = (X - cx) / r, (Y - cy) / r
    d = np.hypot(dx, dy)
    phi = np.arctan2(dy, dx) - rot
    mask = d < PALM
    vein = np.zeros(X.shape)
    for ang, length in LOBES[points]:
        rel = phi - math.radians(ang)
        t, s = d * np.cos(rel), np.abs(d * np.sin(rel))
        u = np.clip(t / length, 0, 1)
        w = LOBE_WIDTH * length * np.sqrt(u) * (1 - u) ** 1.15
        w *= 1 - 0.28 * ((u * TEETH) % 1)  # dentes que apontam para a ponta do lobo
        mask |= (t > 0) & (u < 1) & (s < w)
        vein = np.maximum(vein, np.exp(-(s / 0.06) ** 2) * (t > 0) * (u < 0.85))
    # o cabinho sai para trás do lobo do meio, fino e curto
    t, s = -d * np.cos(phi), np.abs(d * np.sin(phi))
    stem = (t > 0) & (t < 0.62) & (s < 0.06) & ~mask
    return mask, d, vein, stem


def paint_leaves(X, Y, layers, leaves, rng, h0, h1):
    """
    Pinta as folhas (cx, cy, raio, giro, tom) na ordem dada: as últimas ficam por cima, e também mais
    altas no relevo (de h0 a h1), para a borda de uma folha fazer degrau sobre a de baixo.
    """
    rgb, alpha, height = layers
    for k, (cx, cy, r, rot, tone) in enumerate(leaves):
        win = window(X, Y, cx, cy, r * 1.05)
        mask, d, vein, stem = leaf_shape(X[win], Y[win], cx, cy, r, rot, 7 if rng.random() < 0.6 else 5)
        # centro mais escuro que as pontas: as folhas se separam umas das outras sem contorno
        col = ramp(tone - 0.16 + 0.3 * d)
        col = mix(col, ramp(tone - 0.34), vein * 0.45)  # nervuras um tom abaixo
        base = h0 + (h1 - h0) * k / max(1, len(leaves) - 1)
        # a folha é uma cúpula rasa, com as nervuras afundadas
        h = base + 0.16 * np.sqrt(np.clip(1 - d * d, 0, 1)) - 0.09 * vein
        for img, value in ((rgb, col), (alpha, 1.0), (height, h)):
            part = img[win]
            part[mask] = value[mask] if np.ndim(value) else value
        part = rgb[win]
        part[stem] = ramp(tone - 0.4)
        alpha[win][stem] = 1
        height[win][stem] = base + 0.05


def twigs(rng, start, angle, length, depth, width):
    """Raminhos angulosos: cada trecho quebra de direção e se abre em dois. Devolve trechos (p, q, meia-largura)."""
    out = []

    def grow(p, a, size, d):
        q = (p[0] + math.cos(a) * size, p[1] + math.sin(a) * size)
        out.append((p, q, width * (0.6 + 0.2 * d)))
        if d > 0:
            for s in (-1, 1):
                grow(q, a + s * rng.uniform(0.3, 0.8), size * rng.uniform(0.6, 0.85), d - 1)

    grow(start, angle, length, depth)
    return out


def paint_twigs(X, Y, layers, segments, base):
    """Raminhos escuros, roliços no relevo (`base` = altura deles na pilha de folhas)."""
    rgb, alpha, height = layers
    for (px, py), (qx, qy), w in segments:
        vx, vy = qx - px, qy - py
        t = np.clip(((X - px) * vx + (Y - py) * vy) / (vx * vx + vy * vy), 0, 1)
        dist = np.hypot(X - px - t * vx, Y - py - t * vy) / w
        mask = dist < 1
        shade = np.sqrt(np.clip(1 - dist * dist, 0, 1))
        rgb[mask] = mix(TWIG * 0.75, TWIG * 1.25, shade)[mask]
        alpha[mask] = 1
        height[mask] = np.maximum(height[mask], (base + 0.14 * shade)[mask])


def leaf_bed(X, Y, inside, seed, grain=1.0):
    """O miolo cheio da placa: folhas na sombra, em manchas de vinho, com alguns vãos de céu."""
    rgb = np.empty(X.shape + (3,))
    rgb[:] = LEAF_UNDER  # mesmo onde é transparente, a cor é de folha: a borda não escurece de longe
    alpha = np.zeros(X.shape)
    blotch = fbm2(X * 9 * grain, Y * 9 * grain, 3, seed=seed)
    fine = fbm2(X * 40 * grain, Y * 40 * grain, 2, seed=seed + 7)  # o grão das folhas pequenas lá dentro
    gaps = fbm2(X * 5.5 * grain, Y * 5.5 * grain, 2, seed=seed + 40)
    bed = inside & (gaps > -0.3)
    rgb[bed] = ramp(0.12 + 0.2 * smoothstep(-0.4, 0.4, blotch) + 0.08 * fine)[bed]
    alpha[bed] = 1
    # no relevo o miolo fica embaixo de tudo, levemente encaroçado
    height = np.where(bed, 0.1 + 0.06 * blotch + 0.05 * fine, 0.06)
    return [rgb, alpha, height]


def paint_top(U, V):
    """Andar de folhas visto de cima: cachos em volta dos raminhos, folhas soltas na borda."""
    rng = np.random.default_rng(303)
    X, Y = U, V
    rad = np.hypot(X - 0.5, Y - 0.5)
    ang = np.arctan2(Y - 0.5, X - 0.5)

    def edge(a):
        # contorno em quatro cachos desiguais, todo dentro do polígono da malha (o recorte não é cortado
        # em reta). Os cachos ficam em 0, 90, 180 e 270 graus: é por baixo deles que passam as placas de lado
        return 0.33 + 0.03 * np.cos(a * 4) + 0.03 * np.sin(a * 3 + 1.0) + 0.016 * np.sin(a * 5 + 2.3) + 0.01 * np.sin(a * 7 + 0.4)

    # a borda do miolo cheio é roída pelo ruído: não aparece como um arco liso entre as folhas
    ragged = 0.035 * fbm2(X * 16, Y * 16, 2, seed=5)
    layers = leaf_bed(X, Y, rad < edge(ang) - 0.045 + ragged, 3, grain=1.4)
    rgb, alpha, height = layers
    # o centro do andar é fechado: os vãos ficam em volta, cada andar girado de um jeito
    core = (rad < 0.13) & (alpha < 0.5)
    rgb[core] = ramp(0.2)
    alpha[core] = 1
    height[core] = 0.1
    leaves = []
    while len(leaves) < 520:
        a = rng.uniform(0, 2 * math.pi)
        k = math.sqrt(rng.uniform(0, 1))
        r = float(edge(a)) * k
        tone = 0.3 + 0.4 * k ** 2.2 + rng.uniform(-0.2, 0.2)
        if k > 0.8 and rng.random() < 0.12:
            tone = rng.uniform(0.86, 1.0)  # toques amarelo-alaranjados nas pontas mais expostas
        # na borda as folhas apontam para fora: o recorte fica com as pontas dos lobos
        rot = a + rng.uniform(-1.0, 1.0)
        leaves.append((0.5 + r * math.cos(a), 0.5 + r * math.sin(a), rng.uniform(0.03, 0.046), rot, tone))
    leaves.sort(key=lambda leaf: leaf[4] + rng.uniform(-0.25, 0.25))
    dark = [leaf for leaf in leaves if leaf[4] < 0.38]
    paint_leaves(X, Y, layers, dark, rng, 0.2, 0.4)
    # os raminhos entram entre a sombra e as folhas de fora: aparecem no miolo, de cima e de baixo
    segments = []
    a0 = rng.uniform(0, 2 * math.pi)
    for k in range(5):
        segments += twigs(rng, (0.5, 0.5), a0 + k * math.pi * 0.4 + rng.uniform(-0.3, 0.3), 0.11, 3, 0.0055)
    paint_twigs(X, Y, layers, segments, 0.42)
    paint_leaves(X, Y, layers, [leaf for leaf in leaves if leaf[4] >= 0.38], rng, 0.45, 0.85)
    return rgb, alpha, height


def paint_side(U, V):
    """
    Andar visto de lado: uma faixa arqueada, baixa e larga, com as pontas caindo. Uma ponta fica um
    pouco mais alta que a outra e há um vão leve entre dois cachos, para as placas não parecerem réguas.
    """
    rng = np.random.default_rng(11)
    X, Y = U * SIDE_ASPECT, V

    def q(x):
        return (x - SIDE_ASPECT / 2) / (SIDE_ASPECT / 2 - 0.12)

    def middle(x):
        return 0.6 - 0.24 * q(x) ** 2 + 0.04 * q(x) + 0.025 * np.sin(x * 6.0 + 11)

    def half(x):
        t = 0.3 * np.sqrt(np.clip(1 - q(x) ** 4, 0, 1))
        return t * (1 - 0.5 * np.exp(-((x - 1.9) / 0.16) ** 2))

    ragged = 0.035 * fbm2(X * 10, Y * 10, 2, seed=8)
    layers = leaf_bed(X, Y, np.abs(Y - middle(X)) < half(X) - 0.06 + ragged, 11)
    rgb, alpha, height = layers
    leaves = []
    while len(leaves) < 240:
        x = rng.uniform(0.2, SIDE_ASPECT - 0.2)
        h = float(half(x))
        if h < 0.06:
            continue
        k = rng.uniform(-1, 1)
        y = float(middle(x)) + k * (h - 0.03)
        # em cima e nas pontas a luz bate; por baixo e no miolo fica a sombra
        tone = 0.37 + 0.27 * k + 0.22 * abs(float(q(x))) ** 2 + rng.uniform(-0.15, 0.2)
        if (k > 0.6 or abs(float(q(x))) > 0.8) and rng.random() < 0.14:
            tone = rng.uniform(0.86, 1.0)
        # as folhas pendem: a ponta do lobo maior para baixo, menos no alto do andar
        rot = -math.pi / 2 + rng.uniform(-1.3, 1.3) if k < 0.5 else rng.uniform(0, 2 * math.pi)
        leaves.append((x, y, rng.uniform(0.08, 0.115), rot, tone))
    leaves.sort(key=lambda leaf: leaf[4] + rng.uniform(-0.25, 0.25))
    paint_leaves(X, Y, layers, [leaf for leaf in leaves if leaf[4] < 0.35], rng, 0.2, 0.4)
    # o galho que sustenta o andar: quebrado em ângulos, com raminhos subindo para as folhas
    segments = []
    x, y = 0.3, float(middle(0.3) - half(0.3) * 0.5)
    while x < SIDE_ASPECT - 0.4:
        nx = x + rng.uniform(0.25, 0.4)
        ny = float(middle(nx) - half(nx) * 0.55) + rng.uniform(-0.04, 0.04)
        segments.append(((x, y), (nx, ny), 0.02))
        segments += twigs(rng, (nx, ny), math.pi / 2 + rng.uniform(-0.7, 0.7), 0.14, 1, 0.014)
        x, y = nx, ny
    paint_twigs(X, Y, layers, segments, 0.42)
    paint_leaves(X, Y, layers, [leaf for leaf in leaves if leaf[4] >= 0.35], rng, 0.45, 0.85)
    return rgb, alpha, height


def paint_bark(U, V):
    """
    Casca fina e lisa, cinza-acastanhada: manchas claras, estrias rasas na vertical, lenticelas
    atravessadas, sem placas. No relevo, só ondulação leve, as estrias afundadas e as lenticelas saltadas.
    """
    def tile(fx, fy, octaves, seed):
        """fBm que repete nas bordas; fx e fy (inteiros) são quantas vezes o ruído cabe em cada eixo."""
        return fbm2(U * fx, V * fy, octaves, (fx, fy), seed)

    swell = tile(3, 5, 4, 3)
    col = mix(srgb('#51473f'), srgb('#695e54'), smoothstep(-0.4, 0.4, swell))
    # manchas claras (líquen) e manchas mais quentes
    lichen = smoothstep(0.2, 0.42, tile(4, 9, 4, 9))
    col = mix(col, srgb('#8f8778'), lichen * 0.7)
    col = mix(col, srgb('#5e4a3b'), smoothstep(0.2, 0.5, tile(3, 6, 3, 21)) * 0.5)
    # estrias finas e compridas, que acompanham o tronco
    streak = 1 - smoothstep(0.0, 0.07, np.abs(tile(6, 2, 4, 13)))
    col = mix(col, srgb('#332c28'), streak * 0.55)
    # lenticelas: risquinhos curtos atravessados
    dots = smoothstep(0.45, 0.6, tile(3, 24, 3, 17))
    col = mix(col, srgb('#38302b'), dots * 0.6)
    grain = (np.random.default_rng(5).random(U.shape) - 0.5)[..., None] * 0.03
    height = 0.5 + 0.12 * swell - 0.22 * streak + 0.1 * dots + 0.04 * lichen
    return col + grain, height


def paint_texture(path, normal_path):
    canvas = Canvas(TEX, fill='#7a2b22', alpha=True)
    relief = tree.HeightAtlas(TEX)
    for rect, fn, strength in ((RECT_BARK, paint_bark, BARK_RELIEF), (RECT_TOP, paint_top, LEAF_RELIEF),
                               (RECT_SIDE, paint_side, LEAF_RELIEF)):
        out = {}

        def color(U, V, fn=fn, out=out):
            *paint, out['height'] = fn(U, V)
            return paint[0] if len(paint) == 1 else tuple(paint)

        canvas.paint(rect, color)
        relief.paint(rect, lambda U, V, out=out: out['height'], strength)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image('tree-maple', path), relief.to_image('tree-maple-normal', normal_path)


# ---------- malha ----------
def heading(az):
    a = math.radians(az)
    return Vector((math.cos(a), 0, math.sin(a)))


def add_branch(mb, points, radii, sides, mods=None):
    """
    Galho por loft ao longo de uma linha quebrada. Os anéis seguem a linha por transporte paralelo
    (cada anel herda o eixo do anterior), para o galho não torcer nas quebras. `mods`: por anel, uma
    função (ângulo) -> multiplicador do raio, ou None.
    """
    rings = []
    u = None
    for i, (p, r) in enumerate(zip(points, radii)):
        t = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        if u is None:
            u = t.cross(UP)
            if u.length < 0.2:
                u = Vector((1, 0, 0))
        u = (u - t * u.dot(t)).normalized()
        rings.append(ring(p, r, u_axis=u, f_axis=t.cross(u), mod=mods[i] if mods else None))
    length = sum((b - a).length for a, b in zip(points, points[1:]))
    mb.loft(rings, tree.bark_rect(RECT_BARK, length, BARK_REPEAT), segments=sides)


def rounded(points, radii, cut=0.24):
    """
    Arredonda os cotovelos da linha quebrada: cada quina vira dois anéis, um de cada lado, a `cut` do
    trecho. O galho continua torto, mas não dobra como cano.
    """
    pts, rs = [points[0]], [radii[0]]
    for i in range(1, len(points) - 1):
        for j in (i - 1, i + 1):
            pts.append(points[i].lerp(points[j], cut))
            rs.append(radii[i] + (radii[j] - radii[i]) * cut)
    return pts + [points[-1]], rs + [radii[-1]]


def along(points, s):
    """Ponto na linha quebrada, com s de 0 a 1 contado por trechos."""
    x = s * (len(points) - 1)
    i = min(int(x), len(points) - 2)
    return points[i].lerp(points[i + 1], x - i)


def add_tier(mb, center, radius, rng, stats):
    """
    Um andar de folhagem: cúpula bem rasa vista de cima (o teto de folhas para quem passa por baixo)
    e duas placas cruzadas, baixas e largas, penduradas nela. O lado de fora do andar cai um pouco,
    como a ponta dos ramos do bordo. `radius` é o da malha; as folhas ocupam uns 3/4 dele.
    `stats` junta a contagem de andares e a altura da folha mais baixa.
    """
    c = Vector(center)
    flat = Vector((c.x, 0, c.z))
    out = flat.normalized() if flat.length > 0.3 else heading(rng.uniform(0, 360))
    slope = rng.uniform(0.06, 0.18)
    lean = heading(rng.uniform(0, 360)) * rng.uniform(0.0, 0.1)  # cada andar tomba um pouco para um lado
    # normais puxadas para cima e para fora: o andar pega luz como um volume achatado
    normal = tree.puffy(c - Vector((0, 0.15 * radius, 0)), radius, lift=1.0, out=0.6)

    def drop(p):
        d = (Vector(p) - c).dot(out) / radius
        return -slope * radius * d - 0.1 * radius * max(0.0, d) ** 2 + (Vector(p) - c).dot(lean)

    n = TOP_SIDES
    turn = rng.uniform(0, 2 * math.pi)
    rim, uv_rim = [], []
    for i in range(n):
        a = turn + i * 2 * math.pi / n
        r = radius * rng.uniform(0.82, 1.12)
        p = c + Vector((math.cos(a) * r, 0, math.sin(a) * r))
        # a borda ondula para cima e para baixo: o andar não é um prato
        p.y += drop(p) - 0.08 * radius + rng.uniform(-0.05, 0.05) * radius
        rim.append(p)
        uv_rim.append((0.5 + TOP_UV * math.cos(a - turn), 0.5 + TOP_UV * math.sin(a - turn)))
    top = c + Vector((0, 0.14 * radius, 0))
    mb.add_fan(top, rim, (0.5, 0.5), uv_rim, RECT_TOP, normals=[(0, 1, 0)] + [normal(p) for p in rim])

    height = 2 * radius / SIDE_ASPECT
    for k in range(2):
        # as placas seguem os cachos do desenho de cima e param antes da borda: a ponta de uma placa
        # sobrando para fora das folhas vira um espeto visto de cima ou de baixo
        a = turn + k * math.pi / 2 + rng.uniform(-0.12, 0.12)
        side = Vector((math.cos(a), 0, math.sin(a))) * (0.86 * radius)
        lo, hi = c - side, c + side
        # a faixa de folhas da placa acompanha a cúpula por baixo: não espeta lâminas acima do teto
        lo.y += drop(lo) - CARD_HANG * height
        hi.y += drop(hi) - CARD_HANG * height
        lift = Vector((0, height, 0))
        card = [lo, hi, hi + lift, lo + lift]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if rng.random() < 0.5:
            uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
        mb.add_face(card, uvs, RECT_SIDE, smooth=True, normals=[normal(p) for p in card])
        # nos cantos de baixo a placa é transparente: as folhas começam uns 15% acima
        stats['low'] = min(stats['low'], lo.y + 0.15 * height, hi.y + 0.15 * height)
    stats['low'] = min(stats['low'], min(p.y for p in rim))
    stats['tiers'] += 1


def build_maple(seed, height, fork, radius, tier, crown, limbs, steps='skirt'):
    rng = np.random.default_rng(seed)
    mb = MeshBuilder()
    stats = dict(low=float('inf'), tiers=0)
    bow = heading(rng.uniform(0, 360))
    wave = Vector((-bow.z, 0, bow.x)) * (1 if rng.random() < 0.5 else -1)

    def trunk(y):
        """
        Eixo do tronco: uma barriga para um lado e um S para o outro, sempre a menos de ~10 cm do eixo
        vertical (o colisor é um cilindro na origem). Na raiz e na bifurcação ele passa pelo eixo.
        """
        t = min(1.0, max(0.0, y - 0.1) / (fork - 0.1))  # sai do chão a prumo: a raiz assenta nivelada
        return bow * (0.09 * math.sin(math.pi * t)) + wave * (0.07 * math.sin(2 * math.pi * t)) + UP * y

    def limb_path(spec, start):
        """Pernada torta: sobe abrindo, quebra de direção duas vezes e termina quase deitada."""
        out = heading(spec['az'])
        across = Vector((-out.z, 0, out.x))
        reach, rise = spec['reach'], spec['top'] - start.y
        sign = 1 if rng.random() < 0.5 else -1
        # o primeiro trecho abre pouco (no máximo 30 cm): até o alto do colisor a pernada segue perto do eixo
        steps = ((min(0.16, 0.3 / reach), 0.45, 0.10), (0.42, 0.8, -0.14), (0.75, 0.98, 0.09), (1.0, 0.95, -0.03))
        points = [start]
        for along_k, up_k, side_k in steps:
            wobble = sign * side_k * reach * rng.uniform(0.7, 1.3)
            points.append(start + out * (reach * along_k) + across * wobble + UP * (rise * up_k))
        return points

    def twig(p0, p2, r0, side):
        """Galho de quatro lados, em cotovelo: sobe primeiro e depois abre para o lado. Devolve o cotovelo."""
        run = p2 - p0
        flat = Vector((run.x, 0, run.z))
        across = Vector((-flat.z, 0, flat.x)).normalized() if flat.length > 0.05 else Vector((1, 0, 0))
        # a quebra vale também para os galhos que sobem quase a prumo
        p1 = p0 + flat * 0.3 + UP * (run.y * 0.58 + 0.1 * flat.length) + across * (0.13 * run.length * side)
        add_branch(mb, [p0, p1, p2], [r0, r0 * 0.62, 0.014], 4)
        return p1, r0 * 0.62

    # Tronco e primeira pernada num loft só: a árvore não parece um poste com galhos espetados.
    # No pé, quatro raízes desiguais alargam o tronco (a sapata some no chão); na bifurcação, o tronco
    # engrossa um pouco, como o colar de onde saem as pernadas
    spurs = rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi)

    def flare(amount):
        return lambda th: 1 + amount * (0.5 + 0.5 * math.cos(4 * th + spurs[0])) ** 2 * (0.75 + 0.25 * math.cos(th + spurs[1]))

    main = limbs[0]
    ys = [-0.12, 0.06, 0.3, 0.42 * fork, 0.72 * fork, fork]
    points = [trunk(y) for y in ys]
    radii = [radius * 1.38, radius * 1.16, radius * 1.0, radius * 0.94, radius * 0.88, radius * 0.92]
    mods = [flare(0.6), flare(0.3), flare(0.06), None, None, None]
    limb_r = radius * 0.62
    path, rs = rounded(limb_path(main, points[-1]), [radius * 0.92] + [limb_r * k for k in (0.9, 0.68, 0.45, 0.2)])
    points += path[1:]
    radii += rs[1:]
    mods += [None] * (len(path) - 1)
    add_branch(mb, points, radii, 8, mods)
    paths = [(main, path, limb_r)]

    # As outras pernadas saem de dentro do tronco, um pouco abaixo da bifurcação
    for i, spec in enumerate(limbs[1:]):
        start = trunk(fork - 0.12 - 0.16 * i) + heading(spec['az']) * 0.03
        r0 = radius * (0.6 - 0.05 * i)
        path, rs = rounded(limb_path(spec, start), [r0 * k for k in (1.0, 0.85, 0.65, 0.42, 0.18)])
        add_branch(mb, path, rs, 6)
        paths.append((spec, path, r0))

    for spec, path, r0 in paths:
        reach = spec['reach']
        add_tier(mb, path[-1] + UP * 0.12, tier * rng.uniform(1.0, 1.12), rng, stats)
        # Galhos de segunda ordem: cada um termina no seu andar
        for d_az, far, y in spec['subs']:
            inner = far < 0.8 * reach  # sobe para o andar do meio
            az = spec['az'] + d_az + rng.uniform(-5, 5)
            end = heading(az) * (far * rng.uniform(0.95, 1.05))
            end.y = y + rng.uniform(-0.08, 0.08)
            s = (0.4 if inner else 0.52) + rng.uniform(-0.1, 0.08)
            side = 1 if d_az > 0 else -1
            elbow, r1 = twig(along(path, s), end, r0 * (0.55 - 0.3 * s) + 0.014, side)
            size = tier * (rng.uniform(0.82, 0.94) if inner else rng.uniform(0.92, 1.05))
            add_tier(mb, end + UP * 0.1, size, rng, stats)
            if inner and steps == 'skirt':
                continue
            # Na saia, um andar menor ao lado e um pouco abaixo, com o seu raminho saindo do cotovelo: a
            # borda da copa fica em degraus. No miolo da copa grande não: lá o ar entre os andares é o
            # que faz o bordo
            sat = end + heading(az + side * rng.uniform(70, 100)) * (size * rng.uniform(0.6, 0.75))
            sat.y -= rng.uniform(0.12, 0.26) if not inner else rng.uniform(-0.05, 0.12)
            add_branch(mb, [elbow, sat], [r1 * 0.7, 0.01], 3)
            add_tier(mb, sat + UP * 0.08, size * rng.uniform(0.58, 0.68), rng, stats)
        # um andar pequeno por cima da pernada, entre o miolo e a saia
        add_tier(mb, along(path, 0.72) + UP * (0.4 + rng.uniform(0, 0.2)), tier * 0.74, rng, stats)

    # A guia: sobe da primeira pernada em zigue-zague e fecha o topo com um cacho de andares pequenos
    around, spread, pull = crown
    spec, path, r0 = paths[0]
    p0 = along(path, 0.3)
    top_r = tier * 0.85
    lead = heading(spec['az'])
    tip = lead * (spec['reach'] * pull) + UP * (height - (1 - CARD_HANG) * 2 * top_r / SIDE_ASPECT - 0.1 - 0.12 * top_r)
    kink = Vector((-lead.z, 0, lead.x)) * 0.22
    guide = [p0, p0.lerp(tip, 0.35) + kink, p0.lerp(tip, 0.7) - kink * 0.8, tip]
    add_branch(mb, guide, [r0 * 0.5, r0 * 0.4, r0 * 0.28, 0.014], 4)
    add_tier(mb, tip + UP * 0.1, top_r, rng, stats)
    a = spec['az'] + 180 + rng.uniform(-30, 30)
    for k in range(around):
        a += 360 / around + rng.uniform(-20, 20)
        end = Vector((tip.x, 0, tip.z)) + heading(a) * (tier * spread) + UP * (tip.y - tier * rng.uniform(0.22, 0.4))
        q = guide[2] + UP * rng.uniform(-0.15, 0.1)
        add_branch(mb, [q, end], [0.028, 0.012], 3)
        add_tier(mb, end + UP * 0.08, tier * 0.82, rng, stats)
    # dois andares pequenos agarrados à guia, um de cada lado: o miolo da copa não fica só de varas
    for k, s in enumerate((0.38, 0.72)):
        d = heading(a + 90 + 180 * k + rng.uniform(-30, 30))
        add_tier(mb, along(guide, s) + d * (tier * 0.42) + UP * 0.05, tier * 0.66, rng, stats)
    return mb, stats


def main():
    export.reset_scene()
    textures = os.path.join(ROOT, 'assets-src', 'textures')
    image, normal = paint_texture(os.path.join(textures, 'tree-maple.png'), os.path.join(textures, 'tree-maple-normal.png'))
    built = {name: build_maple(**params) for name, params in VARIANTS.items()}
    for name, (mb, stats) in built.items():
        # madeira = vértices sem normal escolhida à mão. O colisor do jogo é um cilindro de 0,2 m de
        # raio e 1,7 m de altura na origem: o tronco tem de caber perto dele, e a Nagi (1,6 m) passa
        # por baixo da copa
        fork = VARIANTS[name]['fork']
        wood = [v for i, v in enumerate(mb.verts) if i not in mb.normals]
        trunk_off = max(math.hypot(v.x, v.z) for v in wood if 0.3 < v.y <= fork)
        wood_off = max(math.hypot(v.x, v.z) for v in wood if 0.3 < v.y <= 1.7)
        print(f'TREE_MAPLE_INFO variacao={name} andares={stats["tiers"]} folhagem_mais_baixa={stats["low"]:.2f} m '
              f'tronco_ate_a_bifurcacao_cabe_em_raio={trunk_off:.2f} m madeira_ate_1.7m_cabe_em_raio={wood_off:.2f} m')
        if stats['low'] < 1.9:
            print(f'TREE_MAPLE AVISO variacao={name} folhagem baixa demais para a Nagi passar: {stats["low"]:.2f} m')
        if wood_off > 0.35:
            print(f'TREE_MAPLE AVISO variacao={name} galho a {wood_off:.2f} m do eixo abaixo de 1,7 m: fora do colisor')
    tree.finish('maple', {name: mb for name, (mb, _) in built.items()}, image, spacing=9.0, normal=normal)


main()
