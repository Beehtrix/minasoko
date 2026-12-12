"""
Cedro japonês (sugi), a conífera alta e reta das encostas e dos santuários: tronco em coluna, de
casca marrom-avermelhada em tiras compridas, e copa cônica e estreita, de ramos pendentes em "saias"
sobrepostas, verde escuro meio azulado com as pontas mais claras. Visual retrô realista: tronco de
doze lados com o pé aberto em contrafortes e raízes, galhos que entram nas saias, e folhagem em placas
recortadas pelo alfa da textura. O normal map dá o relevo das tiras da casca e dos cordões de escamas.

São três variações (a, b, c), com a mesma textura: a velha e alta, a do meio (mais cheia, tronco
levemente curvo) e a jovem (copa baixa e larga em proporção).

Rodar:  blender -b -P tools/blender/build-tree-cedar.py
Gera:   assets-src/tree-cedar.blend, assets-src/textures/tree-cedar.png,
        assets-src/textures/tree-cedar-normal.png, docs/previews/tree-cedar.png,
        frontend/public/assets/models/tree-cedar.glb

Espaço do jogo: x = direita, y = cima, z = frente. Metros. A base do tronco fica na origem.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import export, tree  # noqa: E402
from lib.mesh import MeshBuilder, ring  # noqa: E402
from lib.textures import Canvas, fbm2, mix, smoothstep, srgb  # noqa: E402

TEX = 512
BARK_REPEAT = 3.0  # metros de tronco por repetição da casca (as tiras são compridas)
BARK_TURNS = 2     # a faixa de casca dá duas voltas no tronco: o dobro de resolução na largura
TRUNK_SIDES = 12

# Atlas: faixa estreita à esquerda = casca (repete na vertical e fecha na horizontal); em cima, a
# saia (fecha na horizontal, barra recortada embaixo); embaixo, o ramo solto e a roseta de ramos
RECT_BARK = (0.0, 0.0, 0.25, 1.0)
RECT_SKIRT = (0.25, 0.5, 1.0, 1.0)
RECT_SPRAY = (0.25, 0.0, 0.5, 0.5)
RECT_ROSETTE = (0.5, 0.0, 1.0, 0.5)

# A casca e a saia fecham na horizontal, e uma é vizinha da outra no atlas: de longe (mipmap) o
# marrom vazaria para a emenda das saias e o verde para a do tronco. Por isso a malha usa só o
# miolo de cada faixa, e a pintura continua o desenho (periódico) pela margem de GUTTER pixels.
GUTTER = 12


def inset(rect):
    """O miolo de uma faixa do atlas: o retângulo de UV que a malha usa."""
    return (rect[0] + GUTTER / TEX, rect[1], rect[2] - GUTTER / TEX, rect[3])


def inner(U, rect):
    """Coordenada u da pintura medida no miolo da faixa: 0 e 1 nas bordas que a malha usa."""
    width = (rect[2] - rect[0]) * TEX
    return (U * width - GUTTER) / (width - 2 * GUTTER)


UV_BARK = inset(RECT_BARK)
UV_SKIRT = inset(RECT_SKIRT)

LEAF_DARK = srgb('#12261f')
LEAF_MID = srgb('#214437')
LEAF_LIGHT = srgb('#5a875f')
TWIG = srgb('#4a3023')

UP = Vector((0, 1, 0))

# height: altura; crown_base: onde começa a copa; crown_radius: raio na parte mais larga;
# radius: raio do tronco junto ao chão (sem a raiz); bend: desvio do topo (curva leve);
# layers: saias; low: largura da saia mais baixa em relação à mais larga (árvore velha afina embaixo);
# power: perfil da copa (1 = cone; maior = ogiva, mais colunar); gap: saias com um lado falhado;
# stubs: tocos secos; roots: raízes que saem do pé
VARIANTS = {
    'a': dict(seed=7, height=14.0, crown_base=5.5, crown_radius=2.2, radius=0.34, bend=0.0, layers=11,
              low=0.72, power=1.7, gap=3, stubs=2, roots=5),
    'b': dict(seed=19, height=11.5, crown_base=4.0, crown_radius=2.5, radius=0.32, bend=0.6, layers=11,
              low=0.85, power=1.35, gap=1, stubs=1, roots=5),
    'c': dict(seed=31, height=9.0, crown_base=2.5, crown_radius=2.15, radius=0.30, bend=0.0, layers=10,
              low=1.0, power=1.1, gap=0, stubs=0, roots=4),
}


# ---------- textura ----------
def paint_bark(U, V):
    """
    Casca do sugi: tiras fibrosas compridas, marrom-avermelhadas, soltas nas pontas, com sulcos entre
    elas. Devolve (cor, altura): a tira é abaulada, o sulco é fundo e a fibra risca a tira ao comprido.
    """
    U = inner(U, RECT_BARK)

    def tile(fx, fy, octaves, seed):
        """fBm que repete nas bordas; fx e fy (inteiros) são quantas vezes o ruído cabe em cada eixo."""
        return fbm2(U * fx, V * fy, octaves, (fx, fy), seed)

    rng = np.random.default_rng(606)
    count = 10  # tiras na largura da faixa (a faixa dá BARK_TURNS voltas no tronco)
    su = U * count + 0.8 * tile(2, 2, 2, 5) + 0.22 * tile(5, 6, 2, 9)  # tiras levemente tortas
    index = np.floor(su).astype(int) % count
    across = su - np.floor(su)
    tone = 0.55 * rng.uniform(0, 1, count)[index] + 0.45 * (0.5 + 0.9 * tile(count, 2, 3, 7))
    col = mix(srgb('#4a2c1f'), srgb('#855640'), smoothstep(0.1, 0.8, tone))
    col = mix(col, srgb('#a8846e'), smoothstep(0.62, 1.0, tone) * 0.7)  # tira velha, acinzentada
    # o meio da tira é claro, as beiras entram na sombra
    bulge = np.sin(across * math.pi) ** 0.7
    col = col * (0.88 + 0.17 * bulge)[..., None]
    edge = np.minimum(across, 1 - across)
    width = 0.13 + 0.09 * tile(3, 4, 2, 11)
    groove = 1 - smoothstep(0.0, 2.2 * width, edge)
    col = mix(col, srgb('#2e170f'), groove * 0.6)
    col = mix(col, srgb('#140a07'), 1 - smoothstep(0.3 * width, width, edge))
    # onde uma tira acaba e a de baixo aparece: degrau escuro e a ponta solta, mais clara, logo acima
    along = (V * 2 + rng.uniform(0, 1, count)[index] + 0.2 * tile(6, 3, 2, 17)) % 1.0
    loose = smoothstep(0.012, 0.03, along) - smoothstep(0.03, 0.12, along)
    col = mix(col, srgb('#c09a80'), loose * 0.25)
    step = 1 - smoothstep(0.006, 0.016, along)
    col = mix(col, srgb('#1c0e09'), step * 0.6)
    # fibra: riscos finos na vertical, uns grossos e uns bem finos (a 512 px eles cabem)
    fiber = tile(26, 2, 2, 23)
    hair = tile(52, 3, 2, 29)
    col = col * (1 + 0.2 * fiber + 0.1 * hair)[..., None]
    # Relevo: tira abaulada, sulco fundo, a ponta solta levanta e a tira de baixo some sob ela
    height = 0.55 * bulge - 0.35 * groove + 0.25 * loose - 0.3 * step + 0.14 * fiber + 0.08 * hair
    height = height * (1 - 0.25 * along)  # cada tira desce um pouco até onde a de cima a cobre
    return col, height


def shoots(X, Y, items, period=None):
    """
    Raminhos do sugi (cordões de agulhas curtas): cada item é (x, y, ângulo, comprimento, largura,
    tom) e vira uma folha comprida, serrilhada, escura na raiz e clara na ponta. Os últimos da lista
    ficam por cima. `period`: largura em que o desenho fecha na horizontal. Devolve (cor, alfa,
    altura): o cordão é redondo, e cada escama sobe até a ponta dela e cai na seguinte.
    """
    rgb = np.empty(X.shape + (3,))
    rgb[:] = LEAF_MID  # mesmo onde é transparente, a cor é de folha: a borda não escurece de longe
    alpha = np.zeros(X.shape)
    height = np.zeros(X.shape)
    for x0, y0, ang, length, width, tone in items:
        # só a caixa em volta do raminho: a pintura a 512 px fica rápida
        reach = length + width * 2
        box = np.abs(Y - y0) < reach
        if not period:
            box &= np.abs(X - x0) < reach
        if not box.any():
            continue
        rows = np.where(box.any(axis=1))[0]
        cols = np.where(box.any(axis=0))[0]
        sl = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
        dx, dy = X[sl] - x0, Y[sl] - y0
        if period:
            dx = (dx + period / 2) % period - period / 2
        ca, sa = math.cos(ang), math.sin(ang)
        along = dx * ca + dy * sa
        side = dy * ca - dx * sa
        t = np.clip(along / length, 0, 1)
        w = width * (0.45 + 0.55 * smoothstep(0, 0.3, t)) * (1 - t) ** 0.5
        # serrilha das agulhas, desencontrada de um lado e do outro
        phase = along * 170 + np.sign(side) * 1.6 + x0 * 40
        w = w * (1 + 0.32 * np.sin(phase))
        mask = (along > 0) & (along < length) & (np.abs(side) < w)
        col = mix(LEAF_DARK, LEAF_MID, smoothstep(0.0, 0.6, t))
        col = mix(col, LEAF_LIGHT, smoothstep(0.55, 1.0, t))
        off = np.abs(side) / np.maximum(w, 1e-6)
        rib = 0.82 + 0.18 * smoothstep(0.0, 0.7, off)
        col = col * (tone * rib)[..., None]
        scale = (phase / (2 * math.pi)) % 1.0  # escama: sobe da base até a ponta e cai na próxima
        h = np.sqrt(np.clip(1 - off ** 2, 0, 1)) * (0.55 + 0.45 * scale) * (0.75 + 0.25 * t)
        rgb[sl][mask] = col[mask]
        alpha[sl][mask] = 1
        height[sl][mask] = h[mask]
    return rgb, alpha, height


def paint_skirt(U, V):
    """Saia de ramos pendentes: fileiras de raminhos caindo umas sobre as outras; a barra é em pontas."""
    rng = np.random.default_rng(303)
    aspect = (UV_SKIRT[2] - UV_SKIRT[0]) / (UV_SKIRT[3] - UV_SKIRT[1])  # largura do desenho, que fecha em si mesmo
    X, Y = inner(U, RECT_SKIRT) * aspect, V
    p1, p2, p3, p4 = rng.uniform(0, 6.28, 4)

    def point(x):
        """0 a 1: quanto a barra desce ali. Cinco pontas grandes (fins de galho) e umas menores."""
        k = 2 * math.pi * x / aspect
        return 0.5 + 0.32 * math.sin(5 * k + p1) + 0.13 * math.sin(13 * k + p2) + 0.07 * math.sin(29 * k + p4)

    items = []
    per_row = 34
    for row in range(9):  # de baixo para cima: cada fileira cobre a raiz da de baixo
        y0 = 0.36 + row * 0.085
        for k in range(per_row):
            x = (k + rng.uniform(0.1, 0.9)) / per_row * aspect
            spread = 0.25
            if row == 0:
                # a barra: comprimentos bem desencontrados, uns raminhos soltos passam da linha
                length = 0.06 + 0.3 * point(x) + rng.uniform(-0.05, 0.05)
                spread = 0.38
            elif row == 1:
                length = 0.15 + 0.2 * point(x) + rng.uniform(-0.04, 0.04)
            else:
                length = rng.uniform(0.24, 0.33)
            ang = -math.pi / 2 + rng.uniform(-spread, spread)
            # as fileiras de cima são mais escuras: a barra clara de uma saia destaca sobre o miolo da de baixo
            tone = rng.uniform(0.85, 1.15) * max(0.5, 1.05 - 0.1 * row)
            tone *= 1 + 0.14 * math.sin(2 * math.pi * 3 * x / aspect + p3 + row * 1.3)  # tufos mais claros e mais escuros
            items.append((x, y0 + rng.uniform(-0.02, 0.02), ang, length, rng.uniform(0.03, 0.042), tone))
    rgb, alpha, height = shoots(X, Y, items, period=aspect)
    # miolo fechado e escuro por trás dos raminhos de cima: fundo, no relevo
    core = (Y > 0.4) & (alpha < 0.5)
    rgb[core] = LEAF_DARK * 0.8
    alpha[core] = 1
    height[core] = 0.0
    return rgb, alpha, height


def frond(x0, y0, ang, length, half, rng, count):
    """
    Um galho em espinha de peixe: raminhos compridos saindo dos dois lados e apontando para a frente,
    cada vez mais curtos, até a ponta. O contorno sai em dentes grandes e termina em bico.
    """
    items = []
    ca, sa = math.cos(ang), math.sin(ang)
    for i in reversed(range(count)):  # da ponta para a raiz: a ponta clara de um cobre a raiz do outro
        s = i / (count - 1)
        d = 0.8 * s * length
        shade = 0.7 + 0.42 * s
        for sgn in (-1, 1):
            spread = sgn * (0.66 - 0.26 * s) + rng.uniform(-0.1, 0.1)
            ln = half * 1.8 * (1 - 0.68 * s) * rng.uniform(0.85, 1.1)
            k = d + rng.uniform(-0.01, 0.01)
            items.append((x0 + ca * k, y0 + sa * k, ang + spread, ln, half * 0.27, shade * rng.uniform(0.85, 1.12)))
        # um raminho no eixo, para o meio do galho não ficar oco; o último é o bico
        ln = half * (1.9 if i == count - 1 else 1.3)
        items.append((x0 + ca * d, y0 + sa * d, ang + rng.uniform(-0.12, 0.12), ln, half * 0.3, shade * rng.uniform(0.8, 0.95)))
    return items


def paint_spray(U, V):
    """Ramo solto visto de frente: o galho sobe do pé (v = 0) até a ponta (v = 1)."""
    rng = np.random.default_rng(404)
    X, Y = U * 0.5, V
    rgb, alpha, height = shoots(X, Y, frond(0.25, 0.01, math.pi / 2, 0.74, 0.23, rng, 11))
    twig = (np.abs(X - 0.25) < 0.012) & (Y < 0.6) & (alpha < 0.5)
    rgb[twig] = TWIG
    alpha[twig] = 1
    height[twig] = 0.3
    return rgb, alpha, height


def paint_rosette(U, V):
    """Roda de galhos vista de baixo (ou de cima): é o que a Nagi vê quando olha para dentro da copa."""
    rng = np.random.default_rng(505)
    items = []
    arms = 9
    angles = [k * 2 * math.pi / arms + rng.uniform(-0.18, 0.18) for k in range(arms)]
    for a in angles:
        reach = rng.uniform(0.31, 0.37)
        items += frond(0.5 + 0.04 * math.cos(a), 0.5 + 0.04 * math.sin(a), a, reach * 1.15, 0.16, rng, 8)
    rgb, alpha, height = shoots(U, V, items)
    # os galhos por baixo dos raminhos, visíveis nos vãos
    dx, dy = U - 0.5, V - 0.5
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    for a in angles:
        diff = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
        twig = (rad * np.sin(np.minimum(diff, math.pi / 2)) < 0.014) & (diff < 1.0) & (rad < 0.36) & (alpha < 0.5)
        rgb[twig] = TWIG
        alpha[twig] = 1
        height[twig] = 0.3
    return rgb, alpha, height


def soften(h, passes, wrap):
    """
    Borra o relevo de leve (filtro 1-2-1): sem o chiado de pixel, o normal map comprime bem melhor.
    `wrap`: a faixa repete na vertical (casca); nas outras, a borda não se mistura com a do outro lado.
    """
    for _ in range(passes):
        p = np.pad(h, 1, mode='wrap' if wrap else 'edge')
        h = (p[:-2, 1:-1] + 2 * p[1:-1, 1:-1] + p[2:, 1:-1]) / 4
        p = np.pad(h, 1, mode='edge')
        h = (p[1:-1, :-2] + 2 * p[1:-1, 1:-1] + p[1:-1, 2:]) / 4
    return h


def paint_texture(path, normal_path):
    """
    Pinta a cor e o relevo de cada faixa numa passada só: a pintura devolve a cor (ou cor e alfa) e,
    por último, a altura. O `HeightAtlas` usa a mesma grade do `Canvas`, então a altura é reaproveitada.
    """
    canvas = Canvas(TEX, fill='#214437', alpha=True)
    relief = tree.HeightAtlas(TEX)
    for rect, fn, strength in (
        (RECT_BARK, paint_bark, 4.5),
        (RECT_SKIRT, paint_skirt, 2.8),
        (RECT_SPRAY, paint_spray, 2.8),
        (RECT_ROSETTE, paint_rosette, 2.8),
    ):
        out = {}

        def color(U, V, fn=fn, out=out):
            *paint, out['height'] = fn(U, V)
            return paint[0] if len(paint) == 1 else tuple(paint)

        canvas.paint(rect, color)
        relief.paint(rect, lambda U, V, out=out, wrap=rect is RECT_BARK: soften(out['height'], 2, wrap), strength)
    for name, rect in (('saia', RECT_SKIRT), ('ramo', RECT_SPRAY), ('roseta', RECT_ROSETTE)):
        x0, y0, x1, y1 = (int(round(c * TEX)) for c in rect)
        print(f'TREE_CEDAR textura {name}: {canvas.alpha[y0:y1, x0:x1].mean() * 100:.0f}% opaca')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image('tree-cedar', path), relief.to_image('tree-cedar-normal', normal_path)


# ---------- malha ----------
def flat(v):
    """A parte horizontal de um vetor."""
    return Vector((v.x, 0, v.z))


def add_trunk(mb, sections, sides=TRUNK_SIDES):
    """
    Tronco por anéis, como o `loft`, mas com a casca dando BARK_TURNS voltas em torno dele (o `loft`
    estica a faixa do atlas numa volta só, e a faixa da casca aqui é estreita).
    `sections`: lista de (centro, raio, multiplicadores do raio por lado ou None).
    """
    rows, dist = [], [0.0]
    for k, (c, r, lobes) in enumerate(sections):
        if k:
            dist.append(dist[-1] + (c - sections[k - 1][0]).length)
        row = []
        for i in range(sides):
            a = 2 * math.pi * i / sides
            d = Vector((math.cos(a), 0, math.sin(a)))
            row.append((c + d * (r * (lobes[i] if lobes else 1.0)), d))
        rows.append(row)
    rect = tree.bark_rect(UV_BARK, dist[-1], BARK_REPEAT)
    per_turn = sides // BARK_TURNS
    for k in range(len(rows) - 1):
        v0, v1 = dist[k] / dist[-1], dist[k + 1] / dist[-1]
        for i in range(sides):
            j = (i + 1) % sides
            u0 = (i % per_turn) / per_turn
            u1 = u0 + 1 / per_turn
            corners = [rows[k][i], rows[k + 1][i], rows[k + 1][j], rows[k][j]]
            mb.add_face(
                [p for p, _ in corners], [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], rect,
                smooth=True, normals=[n for _, n in corners],
            )


def skirt_turn(sides, radius):
    """Lados por volta da textura: pontas da barra de uns 0,55 m em toda saia, grande ou pequena."""
    want = sides * 2.8 / (2 * math.pi * radius)
    return min((d for d in range(2, sides + 1) if sides % d == 0), key=lambda d: abs(d - want))


def add_skirt(mb, apex, drop, radius, rng, gap=False):
    """
    Uma saia de ramos pendentes: guarda-chuva pregueado preso no tronco em `apex`, que cai `drop`
    metros até a barra, de raio `radius`. Os lados alternam galho (comprido, cai mais) e vão entre
    galhos (curto, mais alto): a copa não vira uma pilha de cones lisos, nem de frente nem no contorno.
    O pano tem três voltas (meio, ombro e barra) e faz barriga, como ramo carregado que verga.
    `gap`: falta um galho de um lado (árvore velha). Devolve os ombros dos galhos (onde o galho de
    madeira por baixo da saia termina).
    """
    sides = 10 if radius >= 1.45 else 8 if radius >= 0.85 else 6
    per_turn = skirt_turn(sides, radius)
    turn = rng.uniform(0, 2 * math.pi)
    short = 2 * int(rng.integers(0, sides // 2)) if gap else -9
    lean = rng.uniform(0, 2 * math.pi)
    shift = Vector((math.cos(lean), 0, math.sin(lean))) * (radius * rng.uniform(0.0, 0.16))  # a saia pende para um lado
    mid, shoulder, hem, lift, limbs = [], [], [], [], []
    for i in range(sides):
        a = turn + 2 * math.pi * i / sides + rng.uniform(-0.1, 0.1)
        d = Vector((math.cos(a), 0, math.sin(a)))
        valley = i % 2 == 1
        k = rng.uniform(0.68, 0.8) if valley else rng.uniform(0.94, 1.16)
        fall = rng.uniform(0.66, 0.8) if valley else rng.uniform(0.95, 1.2)
        if i == short:
            k, fall = k * 0.55, fall * 0.75
        jit = rng.uniform(0.94, 1.06)
        mid.append(apex + shift * 0.4 + d * (radius * 0.5 * k * jit) - UP * (drop * rng.uniform(0.2, 0.28)))
        # o ombro sai para fora da reta entre o meio e a barra: a saia fica cheia, não um cone liso
        shoulder.append(apex + shift * 0.75 + d * (radius * 0.84 * k * jit) - UP * (drop * fall * rng.uniform(0.5, 0.58)))
        hem.append(apex + shift + d * (radius * k * rng.uniform(0.97, 1.03)) - UP * (drop * fall))
        lift.append(0.6 if valley else 1.0)  # os vãos recebem menos luz de cima: dá fundo às pregas
        if not valley and i != short:
            limbs.append(shoulder[-1])

    # Normais de volume: para fora do tronco e para cima, mais deitadas na barra
    def normal(p, up):
        return flat(p - apex).normalized() + UP * up

    for i in range(sides):
        j = (i + 1) % sides
        u0 = (i % per_turn) / per_turn
        u1 = u0 + 1 / per_turn
        n_mid = [normal(mid[i], 1.2 * lift[i]), normal(mid[j], 1.2 * lift[j])]
        n_sh = [normal(shoulder[i], 0.85 * lift[i]), normal(shoulder[j], 0.85 * lift[j])]
        n_hem = [normal(hem[i], 0.5 * lift[i]), normal(hem[j], 0.5 * lift[j])]
        mb.add_face(
            [mid[i], apex, mid[j]], [(u0, 0.62), ((u0 + u1) / 2, 1.0), (u1, 0.62)], UV_SKIRT,
            smooth=True, normals=[n_mid[0], UP, n_mid[1]],
        )
        mb.add_face(
            [shoulder[i], mid[i], mid[j], shoulder[j]], [(u0, 0.3), (u0, 0.62), (u1, 0.62), (u1, 0.3)], UV_SKIRT,
            smooth=True, normals=[n_sh[0], n_mid[0], n_mid[1], n_sh[1]],
        )
        mb.add_face(
            [hem[i], shoulder[i], shoulder[j], hem[j]], [(u0, 0.0), (u0, 0.3), (u1, 0.3), (u1, 0.0)], UV_SKIRT,
            smooth=True, normals=[n_hem[0], n_sh[0], n_sh[1], n_hem[1]],
        )
    return limbs


def add_spray(mb, root, out, length, width, droop, roll):
    """
    Ramo solto que sai da copa, caindo para a ponta: duas placas em cruz ao longo do galho, uma
    deitada (rolada de `roll`) e uma de pé, para ele ter corpo visto de lado, de cima e de baixo.
    """
    side = Vector((-out.z, 0, out.x))
    p0 = Vector(root)
    p1 = p0 + out * length - UP * (droop * length)
    axis = flat(p0 - out * 0.3)
    lit = flat(p0 - axis).normalized() * 0.7 + UP
    lying = (side * math.cos(roll) + UP * math.sin(roll)) * (width / 2)
    standing = (UP * math.cos(roll) - side * math.sin(roll)) * (width * 0.42)
    for half in (lying, standing):
        card = [p0 - half, p0 + half, p1 + half, p1 - half]
        puff = half.normalized() * 0.6
        mb.add_face(card, [(0, 0), (1, 0), (1, 1), (0, 1)], RECT_SPRAY, smooth=True,
                    normals=[lit - puff, lit + puff, lit + puff, lit - puff])


def add_rosette(mb, center, radius, sag, rng):
    """Roda de galhos por dentro da saia: fecha a copa para quem olha de baixo (e de cima)."""
    c = Vector(center)
    n = 7
    turn = rng.uniform(0, 2 * math.pi)
    rim, uv_rim = [], []
    for i in range(n):
        a = turn + i * 2 * math.pi / n
        rim.append(c + Vector((math.cos(a), 0, math.sin(a))) * (radius * rng.uniform(0.9, 1.1)) - UP * (sag * rng.uniform(0.7, 1.3)))
        uv_rim.append((0.5 + 0.5 * math.cos(a - turn), 0.5 + 0.5 * math.sin(a - turn)))
    puffy = tree.puffy(c, radius)
    mb.add_fan(c, rim, (0.5, 0.5), uv_rim, RECT_ROSETTE, normals=[UP] + [puffy(p) + UP * 0.5 for p in rim])


def add_limb(mb, p0, p1, r0, tip=0.35, cap=False):
    """Galho de três lados de `p0` a `p1` (os que seguram as saias, e os tocos secos do tronco limpo)."""
    axis = (p1 - p0).normalized()
    across = axis.cross(UP)
    across = across.normalized() if across.length > 1e-4 else Vector((1, 0, 0))
    lift = across.cross(axis).normalized()
    mb.loft(
        [ring(p0, r0, u_axis=across, f_axis=lift), ring(p1, r0 * tip, u_axis=across, f_axis=lift)],
        tree.bark_rect(UV_BARK, (p1 - p0).length, BARK_REPEAT), segments=3, cap_end=cap,
    )


def add_spike(mb, p0, p1, r0):
    """
    Galho que entra na saia: três lados que fecham em ponta em `p1` (a ponta some na folhagem).
    Três triângulos e cinco vértices: cabem muitos na copa sem estourar o .glb.
    """
    axis = (p1 - p0).normalized()
    across = axis.cross(UP).normalized()
    lift = across.cross(axis).normalized()
    rect = tree.bark_rect(UV_BARK, (p1 - p0).length, BARK_REPEAT)
    dirs = [across * math.cos(a) + lift * math.sin(a) for a in (math.pi / 2, math.pi / 2 + 2.094, math.pi / 2 + 4.189)]
    for k in range(3):
        a, b = dirs[k], dirs[(k + 1) % 3]
        mb.add_face([p0 + a * r0, p1, p0 + b * r0], [(k / 3, 0), (0.5, 1), ((k + 1) / 3, 0)], rect,
                    smooth=True, normals=[a, axis, b])


def add_root(mb, foot, out, length, r0):
    """
    Raiz de superfície: sai do pé do tronco, desce e some no chão. Seção em triângulo com a quina
    para cima (uma lombada, como o contraforte), larga embaixo; a base fica enterrada.
    """
    across = Vector((-out.z, 0, out.x))
    p1 = foot + out * (length * 0.5) - UP * 0.26
    p2 = foot + out * length - UP * 0.42
    mb.loft(
        [ring(foot, r0 * 1.2, r0, u_axis=across, f_axis=UP),
         ring(p1, r0 * 1.0, r0 * 0.6, u_axis=across, f_axis=UP),
         ring(p2, r0 * 0.5, r0 * 0.25, u_axis=across, f_axis=UP)],
        tree.bark_rect(UV_BARK, length, BARK_REPEAT), segments=3, phase=math.pi,
    )


def weld(mb):
    """
    Junta os vértices repetidos (mesma posição e mesma normal): as placas soltas do tronco e das saias
    viram uma malha só. Com tangentes, cada vértice pesa 48 bytes no .glb, e sem isso o arquivo não
    caberia no limite. Onde o UV muda (costura da textura) o exportador separa de novo, sozinho.
    """
    index, remap, verts, normals = {}, [], [], {}
    for i, v in enumerate(mb.verts):
        n = mb.normals.get(i)
        key = tuple(round(c, 5) for c in v) + (tuple(round(c, 4) for c in n) if n is not None else ())
        if key not in index:
            index[key] = len(verts)
            if n is not None:
                normals[len(verts)] = n
            verts.append(v)
        remap.append(index[key])
    mb.faces = [tuple(remap[i] for i in f) for f in mb.faces]
    mb.verts, mb.normals, mb.weights = verts, normals, [{} for _ in verts]
    return mb


def build_cedar(seed, height, crown_base, crown_radius, radius, bend, layers, low, power, gap, stubs, roots):
    rng = np.random.default_rng(seed)
    mb = MeshBuilder()
    bend_az = rng.uniform(0, 2 * math.pi)
    bend_dir = Vector((math.cos(bend_az), 0, math.sin(bend_az)))

    def trunk(y):
        """Eixo do tronco: reto até 30% da altura (cabe no colisor); dali para cima, a curva leve, se houver."""
        t = min(max((y / height - 0.3) / 0.7, 0.0), 1.0)
        return bend_dir * (bend * t * t) + Vector((0, y, 0))

    def trunk_radius(y):
        return radius * (0.1 + 0.9 * (1 - min(max(y / height, 0.0), 1.0)) ** 0.85)

    def azimuth(a):
        return Vector((math.cos(a), 0, math.sin(a)))

    # Pé: as raízes saem de lados do tronco (vértices), e o anel ali vira contraforte
    sides = TRUNK_SIDES
    turn = int(rng.integers(0, sides))
    root_sides = sorted({(turn + round(k * sides / roots + rng.uniform(-0.4, 0.4))) % sides for k in range(roots)})
    buttress = [0.86 + rng.uniform(-0.04, 0.04) for _ in range(sides)]
    for i in root_sides:
        buttress[i] = rng.uniform(1.3, 1.45)
        for j in (i - 1, (i + 1) % sides):
            buttress[j] = max(buttress[j], 1.02)

    def lobes(amount):
        return [1 + (b - 1) * amount for b in buttress]

    # Tronco: pé alargado em contrafortes, coluna limpa até a copa e, por dentro dela, até o bico
    top = height - 0.5
    crown = height - crown_base
    sections = [
        (trunk(-0.14), radius * 1.36, lobes(1.0)),
        (trunk(0.08), radius * 1.3, lobes(0.85)),
        (trunk(0.32), radius * 1.15, lobes(0.5)),
        (trunk(0.7), radius * 1.04, lobes(0.15)),
        (trunk(1.3), trunk_radius(1.3), None),
        (trunk(crown_base), trunk_radius(crown_base), None),
    ] + [(trunk(y), trunk_radius(y), None) for y in (crown_base + (top - crown_base) * f for f in (0.35, 0.7, 1.0))]
    add_trunk(mb, sections)
    reach = max(math.hypot(v.x, v.z) for v in mb.verts if 0.9 <= v.y <= 6.5)

    # Raízes de superfície, continuando os contrafortes chão afora
    for i in root_sides:
        out = azimuth(2 * math.pi * i / sides + rng.uniform(-0.08, 0.08))
        foot = Vector((0, 0.36, 0)) + out * (radius * 0.9)
        # a ponta fica a uns 80 cm do eixo: junto ao chão, a árvore não pode passar de 90 cm
        add_root(mb, foot, out, 0.8 - radius * 0.9 - rng.uniform(0.0, 0.1), radius * rng.uniform(0.3, 0.36))

    # Tocos de galho seco no tronco limpo
    for k in range(stubs):
        y = crown_base * (0.62 + 0.26 * k) + rng.uniform(-0.2, 0.2)
        out = azimuth(rng.uniform(0, 2 * math.pi))
        p0 = trunk(y) + out * (trunk_radius(y) * 0.5)
        length = rng.uniform(0.45, 0.7)
        add_limb(mb, p0, p0 + out * length + UP * (rng.uniform(0.15, 0.5) * length), 0.055, tip=0.7, cap=True)

    # Copa: saias de baixo para cima, cada uma girada e sobreposta à de baixo, menores para o topo
    gaps = set(rng.choice(np.arange(1, layers - 2), size=gap, replace=False).tolist()) if gap else set()
    az = rng.uniform(0, 2 * math.pi)
    for i in range(layers):
        # mais juntas no alto, onde são curtas: cada saia cobre a parte de cima (lisa) da de baixo
        s = 0.88 * (1 - (1 - i / (layers - 1)) ** 1.35)
        r = crown_radius * (1 - s ** power) ** 0.8 * (low + (1 - low) * float(smoothstep(0.0, 0.22, s)))
        r *= rng.uniform(0.92, 1.08)
        drop = min(2.2, max(0.9, 0.5 + 0.75 * r))
        hem_y = crown_base + crown * s
        drop = min(drop, height - 0.35 - hem_y)
        apex = trunk(hem_y + drop)
        limbs = add_skirt(mb, apex, drop, r, rng, gap=i in gaps)

        # galhos de madeira por baixo das saias largas: do tronco até o ombro de cada galho da saia,
        # um palmo por baixo do pano (de baixo, a Nagi vê a copa armada em galhos, não oca)
        if r >= 0.85:
            y = apex.y - 0.08
            r0 = trunk_radius(y) * 0.3 + 0.025
            for k in rng.choice(len(limbs), size=min(3, len(limbs)), replace=False):
                end = limbs[int(k)] - UP * 0.14
                add_spike(mb, trunk(y), trunk(y) + (end - trunk(y)) * 0.95, r0)

        # ramos soltos, saindo por entre as saias: quebram o contorno de cone
        for _ in range(4 if r >= 1.4 else 3 if r >= 0.6 else 2):
            az += math.radians(137.5) + rng.uniform(-0.5, 0.5)
            out = azimuth(az)
            length = max(0.6, r * rng.uniform(0.5, 0.8))
            root = trunk(hem_y + drop * rng.uniform(0.3, 0.7)) + out * (r * 0.34)
            droop = rng.uniform(0.15, 0.6) + 0.7 * (1 - min(1.0, r / 1.2))  # no alto, mais caídos: o topo fecha em bico
            add_spray(mb, root, out, length, max(0.7, min(1.5, 1.1 * length)), droop, rng.uniform(-0.5, 0.5))

        # por baixo das saias mais baixas: roda de galhos (a Nagi olha de baixo)
        if i < 4:
            add_rosette(mb, trunk(hem_y + drop * 0.62), r * 0.9, drop * 0.3, rng)

    # Bico: três ramos em estrela, de pé, no alto do tronco
    tip = trunk(height)
    a = rng.uniform(0, math.pi)
    for k in range(3):
        w = azimuth(a + k * math.pi / 3) * 0.5
        foot = trunk(height - 1.8)
        card = [foot - w, foot + w, tip + w, tip - w]
        mb.add_face(card, [(0, 0), (1, 0), (1, 1), (0, 1)], RECT_SPRAY, smooth=True,
                    normals=[flat(p - foot).normalized() * 0.8 + UP for p in card])
    return weld(mb), reach


def main():
    export.reset_scene()
    textures = os.path.join(ROOT, 'assets-src', 'textures')
    image, normal = paint_texture(os.path.join(textures, 'tree-cedar.png'), os.path.join(textures, 'tree-cedar-normal.png'))
    built = {name: build_cedar(**params) for name, params in VARIANTS.items()}
    tree.finish('cedar', {name: mb for name, (mb, _) in built.items()}, image, spacing=7.0, normal=normal)
    # O colisor do jogo é um cilindro de 0,34 m de raio e 6 m de altura: o tronco tem de caber nele
    for name, (_, reach) in built.items():
        print(f'TREE_CEDAR tronco variacao={name} raio_maximo_de_0.9_a_6.5_m={reach:.3f} (colisor 0.34)')


main()
