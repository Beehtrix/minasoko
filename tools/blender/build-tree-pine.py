"""
Pinheiro-negro (kuromatsu), o pinheiro do litoral japonês: tronco torto e inclinado, casca escura
em placas, galhos quase horizontais com "almofadas" de agulhas em camadas. Visual retrô realista:
tronco de poucos lados (com pé alargado e raízes curtas) e folhagem em placas recortadas pelo alfa
da textura, com normal map do relevo (placas e sulcos da casca, tufos de agulhas).

São três variações (a, b, c), com a mesma textura, para o bosque não parecer carimbado.

Rodar:  blender -b -P tools/blender/build-tree-pine.py
Gera:   assets-src/tree-pine.blend, assets-src/textures/tree-pine.png,
        assets-src/textures/tree-pine-normal.png, docs/previews/tree-pine.png,
        frontend/public/assets/models/tree-pine.glb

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
BARK_REPEAT = 2.0  # metros de tronco por repetição da casca

# Atlas: metade esquerda = casca (repete na vertical e fecha na horizontal); direita = agulhas
# vistas de cima e de lado
RECT_BARK = (0.0, 0.0, 0.5, 1.0)
RECT_PAD = (0.5, 0.5, 1.0, 1.0)
RECT_SIDE = (0.5, 0.0, 1.0, 0.5)

# A casca fecha na horizontal e encosta nas agulhas (e, pela repetição, na borda oposta do atlas):
# de longe (mipmap) o verde vazaria para a costura do tronco. A malha usa só o miolo da faixa, e a
# pintura continua o desenho (periódico) pela margem de GUTTER pixels.
GUTTER = 8
UV_BARK = (RECT_BARK[0] + GUTTER / TEX, RECT_BARK[1], RECT_BARK[2] - GUTTER / TEX, RECT_BARK[3])

NEEDLE_DARK = srgb('#1d3522')
NEEDLE_MID = srgb('#2f4f2c')
NEEDLE_LIGHT = srgb('#5a7a40')
NEEDLE_DEEP = srgb('#132418')  # agulhas do fundo da almofada, na sombra das de cima
TWIG = srgb('#3a2c22')

# altura, inclinação, curva, abertura dos galhos, raio da base, número de galhos
VARIANTS = {
    'a': dict(seed=11, height=8.2, lean=1.5, bend=0.8, spread=2.8, radius=0.27, branches=8, sweep=0.0),
    'b': dict(seed=23, height=6.2, lean=2.1, bend=1.0, spread=3.1, radius=0.25, branches=7, sweep=0.25),
    'c': dict(seed=37, height=4.8, lean=2.5, bend=0.75, spread=2.6, radius=0.21, branches=6, sweep=0.7),
}


# ---------- textura ----------
def paint_bark(U, V):
    """Casca em placas: placas cinza-escuras, sulcos fundos avermelhados, rachaduras atravessadas."""
    width = (RECT_BARK[2] - RECT_BARK[0]) * TEX
    U = (U * width - GUTTER) / (width - 2 * GUTTER)  # 0 e 1 nas bordas do miolo que a malha usa

    def tile(fx, fy, octaves, seed):
        """fBm que repete nas bordas; fx e fy (inteiros) são quantas vezes o ruído cabe em cada eixo."""
        return fbm2(U * fx, V * fy, octaves, (fx, fy), seed)

    plates = tile(4, 4, 5, 3)
    col = mix(srgb('#332c27'), srgb('#5b5048'), smoothstep(-0.45, 0.45, plates))
    # placas claras e descascadas
    flake = smoothstep(0.2, 0.55, tile(6, 5, 4, 7))
    col = mix(col, srgb('#776c60'), flake * 0.55)
    # Sulcos fundos em rede (o casco de tartaruga do pinheiro velho): as linhas do |ruído| fecham
    # placas mais compridas que largas, com fundo avermelhado
    furrow = np.abs(tile(9, 7, 3, 11))
    fissure = 1 - smoothstep(0.03, 0.15, furrow)
    col = mix(col, srgb('#4a2c20'), fissure * 0.65)
    col = mix(col, srgb('#120e0c'), 1 - smoothstep(0.0, 0.06, furrow))
    # rachaduras curtas atravessadas, que partem as placas compridas (só em parte delas)
    cross = (1 - smoothstep(0.0, 0.03, np.abs(tile(3, 13, 3, 17)))) * smoothstep(-0.05, 0.15, tile(4, 6, 2, 29))
    col = mix(col, srgb('#1a1512'), cross * 0.75)
    # escamas finas na face das placas
    scale = tile(24, 20, 2, 23)
    col = col * (1 + 0.08 * scale)[..., None]
    grain = (np.random.default_rng(5).random(U.shape) - 0.5)[..., None] * 0.025

    # Relevo: a placa é alta e abaulada, o sulco é fundo, a rachadura corta a placa
    plate = smoothstep(0.0, 0.2, furrow)
    height = (0.5 * plate + 0.15 * smoothstep(-0.5, 0.5, plates) + 0.08 * flake + 0.04 * scale
              - 0.25 * plate * cross)
    return col + grain, height


def tufts(U, V, items, rng, fan=None):
    """
    Tufos de agulhas: cada tufo é um leque de riscos saindo de um ponto. `items`: (x, y, raio, z),
    com z de 0 (fundo da almofada, escuro) a 1 (topo, claro); os mais altos são pintados por cima.
    `fan`: se dado, as agulhas só apontam para cima (seno do ângulo maior que `fan`).
    Devolve (cor, alfa, altura).
    """
    rgb = np.empty(U.shape + (3,))
    rgb[:] = NEEDLE_MID  # mesmo onde é transparente, a cor é de agulha: a borda não escurece de longe
    alpha = np.zeros(U.shape)
    height = np.zeros(U.shape)
    us, vs = U[0], V[:, 0]
    for cx, cy, r, z in sorted(items, key=lambda t: t[3]):
        r *= rng.uniform(0.8, 1.2)
        # só a janela em volta do tufo: são centenas de tufos
        i0, i1 = np.searchsorted(vs, [cy - r, cy + r])
        j0, j1 = np.searchsorted(us, [cx - r, cx + r])
        if i1 <= i0 or j1 <= j0:
            continue
        u, v = U[i0:i1, j0:j1], V[i0:i1, j0:j1]
        dx, dy = u - cx, v - cy
        d = np.hypot(dx, dy) / r
        phi = np.arctan2(dy, dx)
        needles = int(rng.integers(12, 19))
        spoke = np.abs(np.sin(phi * needles / 2 + rng.uniform(0, 6.28)))
        edge = 0.42 + 0.5 * d
        mask = (d < 1) & ((d < 0.25) | (spoke > edge))
        if fan is not None:
            mask &= (np.sin(phi) > fan) | (d < 0.25)
        tone = rng.uniform(0.88, 1.18)
        col = mix(NEEDLE_DARK, NEEDLE_LIGHT, smoothstep(0.1, 1.0, d) * (0.6 + 0.4 * z))
        col = mix(NEEDLE_DEEP, col, 0.6 + 0.4 * z) * tone
        # cada agulha é um risco arredondado; o tufo sobe no meio (o raminho) e desce nas pontas
        ridge = smoothstep(0.0, 1.0, (spoke - edge) / np.maximum(1 - edge, 1e-3))
        h = 0.45 * z + 0.3 * (1 - d) + 0.1 * ridge
        rgb[i0:i1, j0:j1][mask] = col[mask]
        alpha[i0:i1, j0:j1][mask] = 1
        height[i0:i1, j0:j1][mask] = h[mask]
    return rgb, alpha, height


def clump_tufts(rng, clumps, density, radius, fan=False):
    """Espalha tufos em "nuvens" de agulhas (x, y, raio, quanto sobe): os do meio de cada nuvem ficam no alto."""
    items = []
    for cx, cy, cr, top in clumps:
        for _ in range(int(density * (cr / 0.15) ** 2)):
            a = rng.uniform(0, 2 * math.pi)
            q = math.sqrt(rng.uniform(0, 1))
            x, y = cx + q * cr * math.cos(a), cy + q * cr * math.sin(a)
            # de lado, a nuvem é mais clara em cima; de cima, no meio
            z = (y - (cy - cr)) / (2 * cr) if fan else 1 - q * q
            items.append((x, y, radius, top * (0.4 + 0.6 * z)))
    return items


def paint_pad(U, V):
    """Almofada de agulhas vista de cima: nuvens de tufos em volta de uma do meio, contorno em lóbulos."""
    rng = np.random.default_rng(101)
    clumps = [(0.5 + rng.uniform(-0.04, 0.04), 0.5 + rng.uniform(-0.04, 0.04), 0.16, 0.9)]
    turn = rng.uniform(0, 2 * math.pi)
    for k in range(7):
        a = turn + k * 2 * math.pi / 7 + rng.uniform(-0.25, 0.25)
        cr = rng.uniform(0.12, 0.16)
        dist = min(rng.uniform(0.2, 0.26), 0.38 - cr)
        clumps.append((0.5 + dist * math.cos(a), 0.5 + dist * math.sin(a), cr, rng.uniform(0.7, 1.0)))
    items = clump_tufts(rng, clumps, 34, 0.062)
    # camada do fundo: tufos escuros que fecham os vãos entre as nuvens (sem tapar tudo: a borda fica rendada)
    for _ in range(50):
        a = rng.uniform(0, 2 * math.pi)
        q = 0.36 * math.sqrt(rng.uniform(0, 1))
        items.append((0.5 + q * math.cos(a), 0.5 + q * math.sin(a), 0.07, 0.0))
    rgb, alpha, height = tufts(U, V, items, rng)
    # raminhos por baixo dos tufos, visíveis nos vãos
    dx, dy = U - 0.5, V - 0.5
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    twig = np.zeros(U.shape, dtype=bool)
    for k in range(7):
        a = k * 2 * math.pi / 7 + 0.3
        diff = np.abs(np.arctan2(np.sin(ang - a), np.cos(ang - a)))
        twig |= (rad * np.sin(np.minimum(diff, math.pi / 2)) < 0.01) & (diff < 1.0) & (rad < 0.32)
    under = twig & (alpha < 0.5)
    rgb[under] = TWIG
    alpha[under] = 1
    height[under] = 0.0
    return (rgb, alpha), height


def paint_side(U, V):
    """Almofada vista de lado: nuvens de tufos apontando para cima, sobre o galho, mais cheia na base."""
    rng = np.random.default_rng(202)
    clumps = []
    n = 7
    for k in range(n):
        x = 0.2 + 0.6 * (k + rng.uniform(-0.15, 0.15)) / (n - 1)
        dome = math.sqrt(max(0.0, 1 - ((x - 0.5) / 0.42) ** 2))
        cr = rng.uniform(0.1, 0.13) * (0.75 + 0.35 * dome)
        clumps.append((x, 0.33 + 0.14 * dome * rng.uniform(0.8, 1.0), cr, rng.uniform(0.7, 0.95)))
    clumps.append((0.5, 0.52, 0.13, 1.0))  # o miolo, mais alto: almofada larga e de topo achatado
    items = clump_tufts(rng, clumps, 26, 0.085, fan=True)
    # agulhas baixas e escuras ao longo do galho, na sombra da almofada
    for _ in range(36):
        x = rng.uniform(0.15, 0.85)
        items.append((x, rng.uniform(0.22, 0.36), 0.07, 0.3))
    rgb, alpha, height = tufts(U, V, items, rng, fan=-0.25)
    # o galho passando por baixo, afinando para as pontas (ponta quadrada vira um risco preto de longe)
    branch = np.abs(V - (0.2 + 0.03 * np.sin(U * 9))) < 0.014 * (1 - np.abs(U - 0.5) / 0.42)
    under = branch & (alpha < 0.5)
    rgb[under] = TWIG
    alpha[under] = 1
    height[under] = 0.1
    return (rgb, alpha), height


def paint_texture(path, normal_path):
    """Pinta o atlas de cor e, das mesmas pinturas, o relevo do normal map."""
    canvas = Canvas(TEX, fill='#2f4f2c', alpha=True)
    relief = tree.HeightAtlas(TEX)
    for rect, fn, strength in ((RECT_BARK, paint_bark, 7.0), (RECT_PAD, paint_pad, 2.5), (RECT_SIDE, paint_side, 2.5)):
        out = {}

        def color(U, V, fn=fn, out=out):
            col, out['h'] = fn(U, V)
            return col

        canvas.paint(rect, color)
        relief.paint(rect, lambda U, V, out=out: out['h'], strength)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image('tree-pine', path), relief.to_image('tree-pine-normal', normal_path)


# ---------- malha ----------
def bark_rect(length):
    """Retângulo de UV que repete a casca a cada BARK_REPEAT metros."""
    return tree.bark_rect(UV_BARK, length, BARK_REPEAT)


def add_pad(mb, center, radius, rng, layers=2, cards=3):
    """
    Almofada de agulhas: uma ou duas cúpulas rasas empilhadas (a de baixo mais larga, como a saia da
    almofada) vistas de cima, e placas em estrela vistas de lado.
    """
    c = Vector(center)
    n = 8
    turn = rng.uniform(0, 2 * math.pi)
    flip = 1 if rng.uniform() < 0.5 else -1  # textura espelhada em metade das almofadas: menos carimbo
    # Normais puxadas para cima e para fora: a luz trata a almofada como um volume arredondado,
    # e as placas de lado não ficam chapadas. A camada de baixo vira mais para fora (fica na sombra).
    for layer in range(layers):
        lower = layers > 1 and layer == 0
        scale = 1.0 if lower or layers == 1 else 0.78
        drop = -0.2 * radius if lower else 0.0
        spin = turn + (math.pi / n if lower else 0.0) + layer * 1.3
        puffy = tree.puffy(c, radius, lift=0.75 if lower else 1.0, out=0.8 if lower else 0.55)
        rim, uv_rim = [], []
        for i in range(n):
            a = spin + i * 2 * math.pi / n
            r = radius * scale * rng.uniform(0.86, 1.12)
            sag = -(0.12 if lower else 0.06) * radius
            rim.append(c + Vector((math.cos(a) * r, drop + sag, math.sin(a) * r)))
            uv_rim.append((0.5 + 0.5 * math.cos(a - spin), 0.5 + 0.5 * flip * math.sin(a - spin)))
        top = c + Vector((0, drop + (0.12 if lower else 0.2) * radius, 0))
        normals = [Vector((0, 1, 0))] + [puffy(p) for p in rim]
        mb.add_fan(top, rim, (0.5, 0.5), uv_rim, RECT_PAD, normals=normals)
    # Placas de lado: enchem a espessura entre a saia e a cúpula, sem passar por cima dela (de cima,
    # uma placa que sobra aparece como um risco escuro em estrela)
    height = 0.7 * radius
    bottom = c.y - 0.42 * radius
    puffy = tree.puffy(c, radius)
    for k in range(cards):
        a = turn + 0.5 + k * math.pi / cards
        side = Vector((math.cos(a), 0, math.sin(a))) * radius * 0.96
        card = [
            (c.x - side.x, bottom, c.z - side.z),
            (c.x + side.x, bottom, c.z + side.z),
            (c.x + side.x, bottom + height, c.z + side.z),
            (c.x - side.x, bottom + height, c.z - side.z),
        ]
        u0, u1 = (0, 1) if k % 2 == 0 else (1, 0)
        mb.add_face(card, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], RECT_SIDE, smooth=True,
                    normals=[puffy(p) for p in card])


def bark_mod(lobes, amount, seed):
    """Raio do anel por ângulo: um pouco irregular, e com calombos na direção das raízes (`lobes`)."""
    def mod(a):
        k = 1 + 0.05 * math.sin(3 * a + seed) + 0.03 * math.sin(5 * a + 2 * seed)
        for b in lobes:
            k += amount * max(0.0, math.cos(a - b)) ** 6
        return k
    return mod


def add_branch(mb, p0, out, length, r0, rng, sides=6):
    """
    Galho quase horizontal, em zigue-zague (o pinheiro cresce aos trancos). Devolve os pontos do
    eixo, para as forquilhas e as almofadas.
    """
    across = Vector((-out.z, 0, out.x))
    pts = [p0]
    for f, rise in ((0.35, 0.17), (0.7, 0.23), (1.0, 0.19)):
        jog = across * length * rng.uniform(-0.08, 0.08)
        pts.append(p0 + out * length * f + Vector((0, length * rise * rng.uniform(0.8, 1.2), 0)) + jog)
    radii = (r0, r0 * 0.72, r0 * 0.5, r0 * 0.28)
    mb.loft([ring(p, r, u_axis=across, f_axis=(0, 1, 0)) for p, r in zip(pts, radii)], bark_rect(length),
            segments=sides)
    return pts


def build_pine(seed, height, lean, bend, spread, radius, branches, sweep):
    # Dois sorteios: o do esqueleto (tronco, direção e tamanho dos galhos, lugar das almofadas) segue
    # a mesma ordem da versão de poucos detalhes, para o bosque manter as mesmas árvores; o dos
    # detalhes (raízes, forquilhas, forma das almofadas) é à parte
    rng = np.random.default_rng(seed)
    dr = np.random.default_rng(seed + 1000)

    def old_pad():
        rng.uniform(size=7)  # a almofada antiga sorteava giro e seis raios

    mb = MeshBuilder()
    lean_az = rng.uniform(0, 2 * math.pi)
    wiggle = rng.uniform(1.1, 1.7)
    phase = rng.uniform(0, 2 * math.pi)
    lean_dir = Vector((math.cos(lean_az), 0, math.sin(lean_az)))
    side_dir = Vector((-math.sin(lean_az), 0, math.cos(lean_az)))

    def trunk(t):
        along = lean * t ** 1.3 + bend * math.sin(t * math.pi * wiggle + phase) * t
        across = bend * 0.6 * math.sin(t * math.pi * 2.1 + phase * 1.7) * t
        return lean_dir * along + side_dir * across + Vector((0, height * t, 0))

    def trunk_radius(t):
        return radius * (1 - t) ** 0.75 + 0.035

    # Raízes curtas saindo do pé: as direções (azimute) também empurram os calombos do tronco
    root_az = [dr.uniform(0, 2 * math.pi)]
    for _ in range(3):
        root_az.append(root_az[-1] + dr.uniform(1.25, 1.9))
    # ângulo medido como no anel do loft: a partir de +z, girando para +x
    lobes = [math.atan2(math.cos(a), math.sin(a)) for a in root_az]

    # Tronco: pé alargado em calombos, afinando até a copa
    base = [(-0.12, 1.42, 0.35), (0.14, 1.22, 0.25), (0.42, 1.08, 0.1)]
    ts = [0.1, 0.18, 0.27, 0.37, 0.47, 0.57, 0.67, 0.77, 0.87, 0.94, 1.0]
    rings = [ring(trunk(max(y, 0) / height) + Vector((0, min(y, 0), 0)), trunk_radius(y / height) * k,
                  mod=bark_mod(lobes, amount, seed)) for y, k, amount in base]
    rings += [ring(trunk(t), trunk_radius(t), mod=bark_mod(lobes, 0.0, seed + 7 * t)) for t in ts]
    mb.loft(rings, bark_rect(height), segments=9, cap_end=True)

    for a in root_az:
        out = Vector((math.cos(a), 0, math.sin(a)))
        across = Vector((-out.z, 0, out.x))
        reach = radius * dr.uniform(2.7, 3.1)
        pts = [(out * radius * 0.45 + Vector((0, 0.45, 0)), radius * 0.5),
               (out * reach * 0.5 + Vector((0, 0.16, 0)), radius * 0.34),
               (out * reach + Vector((0, -0.06, 0)), radius * 0.13)]
        mb.loft([ring(p, r, u_axis=across, f_axis=(0, 1, 0)) for p, r in pts], bark_rect(reach), segments=5)

    # Toco de um galho que quebrou há muito tempo, no meio do tronco
    t = dr.uniform(0.25, 0.35)
    a = lean_az + dr.uniform(1.5, 2.5)
    out = Vector((math.cos(a), 0, math.sin(a)))
    across = Vector((-out.z, 0, out.x))
    r = trunk_radius(t) * 0.4
    tip = trunk(t) + out * (trunk_radius(t) + 0.14) + Vector((0, 0.1, 0))
    mb.loft([ring(trunk(t), r, u_axis=across, f_axis=(0, 1, 0)), ring(tip, r * 0.55, u_axis=across, f_axis=(0, 1, 0))],
            bark_rect(0.3), segments=6, cap_end=True)

    # Galhos: os de baixo mais compridos; saem girando em volta do tronco (ângulo áureo)
    az = rng.uniform(0, 2 * math.pi)
    for i in range(branches):
        t = 0.42 + 0.5 * i / (branches - 1) + rng.uniform(-0.02, 0.02)
        az += math.radians(137.5) + rng.uniform(-0.4, 0.4)
        # árvore varrida pelo vento: os galhos puxam para o lado da inclinação
        a = math.atan2(
            (1 - sweep) * math.sin(az) + sweep * math.sin(lean_az),
            (1 - sweep) * math.cos(az) + sweep * math.cos(lean_az),
        )
        out = Vector((math.cos(a), 0, math.sin(a)))
        length = spread * (1.15 - 0.75 * t) * rng.uniform(0.8, 1.2)
        r0 = trunk_radius(t) * 0.5 + 0.02
        pts = add_branch(mb, trunk(t), out, length, r0, dr)
        pad = min(1.9, max(0.95, 0.72 * length))
        old_pad()
        add_pad(mb, pts[3] + Vector((0, 0.1, 0)), pad, dr)
        if length > 1.5:
            old_pad()
        # Forquilha: um ramo sai do meio do galho para o lado, com a sua almofada
        if length > 1.2:
            fa = a + dr.choice([-1, 1]) * dr.uniform(0.55, 0.9)
            fout = Vector((math.cos(fa), 0, math.sin(fa)))
            fl = length * dr.uniform(0.4, 0.5)
            fork = add_branch(mb, pts[1], fout, fl, r0 * 0.6, dr, sides=4)
            add_pad(mb, fork[3] + Vector((0, 0.12, 0)), pad * 0.68, dr, layers=1 if length < 2.2 else 2, cards=2)

    # Copa: almofadas no topo, achatadas, como no pinheiro velho
    top = trunk(1.0)
    old_pad()
    add_pad(mb, top + Vector((0, 0.4, 0)), 1.5, dr)
    a = rng.uniform(0, 2 * math.pi)
    for k in range(3):
        a += 2 * math.pi / 3 + rng.uniform(-0.4, 0.4)
        old_pad()
        add_pad(mb, trunk(0.9) + Vector((math.cos(a) * 1.0, 0.15, math.sin(a) * 1.0)), 1.1, dr)
    return mb


def main():
    export.reset_scene()
    tex = os.path.join(ROOT, 'assets-src', 'textures')
    image, normal = paint_texture(os.path.join(tex, 'tree-pine.png'), os.path.join(tex, 'tree-pine-normal.png'))
    tree.finish('pine', {name: build_pine(**params) for name, params in VARIANTS.items()}, image, spacing=7.0,
                normal=normal)


main()
