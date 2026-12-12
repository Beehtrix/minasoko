"""
Texturas do terreno: grama, terra, rocha e areia. Cada uma é um quadrado que se repete sem emenda
(o ruído de Perlin e as células são periódicos), no estilo retrô realista. O jogo mistura as quatro
por altura e inclinação (frontend/src/world/terrain-mesh.ts).

Cada material nasce de um mapa de altura: dele saem a cor (o que é alto clareia, o que é fundo
escurece) e o normal map, que o jogo usa para a luz do sol desenhar o relevo pequeno do chão: as
pedrinhas da terra, os degraus e as rachaduras da rocha, as ondas da areia, os fios da grama.

Rodar:  blender -b -P tools/blender/build-terrain-textures.py
Gera:   frontend/public/assets/textures/terrain-{grass,dirt,rock,sand}.png (cor, 512 px)
        frontend/public/assets/textures/terrain-{grass,dirt,rock,sand}-normal.png (256 px)
        docs/previews/terrain-textures.png (em cima a cor com a luz de lado, para ver o relevo;
        embaixo só a cor; cada textura repetida 2x2, para ver que não tem emenda)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib.textures import fbm2, mix, smoothstep, srgb  # noqa: E402

TEX = 512
NORMAL_TEX = 256
OUT = os.path.join(ROOT, 'frontend', 'public', 'assets', 'textures')
PREVIEW = os.path.join(ROOT, 'docs', 'previews', 'terrain-textures.png')


def grid():
    t = (np.arange(TEX) + 0.5) / TEX
    return np.meshgrid(t, t)


def tile(U, V, freq, octaves=4, seed=0, sx=1, sy=1, gain=0.5):
    """fBm que repete a cada 1 em U e V. sx/sy esticam o ruído (ex.: fios de grama na vertical)."""
    fx, fy = freq * sx, freq * sy
    return fbm2(U * fx, V * fy, octaves, (fx, fy), seed, gain)


def cells(U, V, n, seed, warp=None):
    """
    Células de Worley que repetem a cada 1: `n` x `n` pontos sorteados. Devolve a distância ao ponto
    mais perto e ao segundo (em lados de célula) e um número de 0 a 1 sorteado por célula.
    """
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.1, 0.9, (n, n, 2))
    ids = rng.random((n, n))
    gx, gy = U * n, V * n
    if warp is not None:
        gx, gy = gx + warp[0], gy + warp[1]
    ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    d1 = np.full(U.shape, 9.0)
    d2 = np.full(U.shape, 9.0)
    pick = np.zeros(U.shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = ix + dx, iy + dy
            p = pts[cy % n, cx % n]
            d = np.hypot(gx - (cx + p[..., 0]), gy - (cy + p[..., 1]))
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            pick = np.where(closer, ids[cy % n, cx % n], pick)
            d1 = np.where(closer, d, d1)
    return d1, d2, pick


def grain(seed, amount):
    return (np.random.default_rng(seed).random((TEX, TEX)) - 0.5)[..., None] * amount


def grass(U, V):
    # manchas largas bem leves (a variação grande vem da cor dos vértices, no jogo)
    patches = tile(U, V, 4, 3, seed=1)
    col = mix(srgb('#4c5d33'), srgb('#5d7039'), smoothstep(-0.4, 0.4, patches))
    # tufos: ruído fino, um pouco esticado na vertical, em duas escalas
    tufts = tile(U, V, 14, 3, seed=5, sx=2, sy=1)
    fine = tile(U, V, 30, 2, seed=9, sx=2, sy=1)
    # fios: riscos curtos e finos, em dois sentidos (o ruído esticado ora em U, ora em V)
    blades = np.maximum(tile(U, V, 24, 2, seed=71, sx=1, sy=4), tile(U, V, 24, 2, seed=73, sx=4, sy=1))
    col = mix(col, srgb('#7a8f47'), smoothstep(0.05, 0.5, tufts) * 0.6)
    col = mix(col, srgb('#35451f'), smoothstep(0.05, 0.45, -tufts) * 0.55)
    col = mix(col, srgb('#8c9c52'), smoothstep(0.25, 0.6, fine) * 0.45)
    col = mix(col, srgb('#2e3b1c'), smoothstep(0.3, 0.6, -fine) * 0.45)
    col = mix(col, srgb('#93a356'), smoothstep(0.3, 0.6, blades) * 0.25)
    # capim seco, amarelado, em pontos pequenos
    dry = tile(U, V, 9, 3, seed=13)
    col = mix(col, srgb('#8f8c4c'), smoothstep(0.35, 0.6, dry) * 0.4)
    # terra aparecendo entre os tufos, nos pontos mais baixos
    bare = smoothstep(0.32, 0.55, -tufts - 0.4 * fine)
    col = mix(col, srgb('#4a3e29'), bare * 0.45)
    height = 0.5 * tufts + 0.3 * fine + 0.15 * smoothstep(0.1, 0.6, blades) - 0.4 * bare
    return col + grain(1, 0.03), height, 5.0


def dirt(U, V):
    base = tile(U, V, 4, 4, seed=21)
    col = mix(srgb('#4f3d2a'), srgb('#735b3f'), smoothstep(-0.5, 0.5, base))
    damp = tile(U, V, 2, 3, seed=25)
    col = mix(col, srgb('#3b2d20'), smoothstep(0.15, 0.6, damp) * 0.6)
    # terra seca rachada em placas, onde não está úmida
    warp = (tile(U, V, 6, 2, seed=27) * 0.35, tile(U, V, 6, 2, seed=28) * 0.35)
    c1, c2, _ = cells(U, V, 7, 31, warp)
    dry = smoothstep(0.0, 0.35, -damp)
    crack = (1 - smoothstep(0.0, 0.06, c2 - c1)) * dry
    col = mix(col, srgb('#2a2016'), crack * 0.7)
    # pedrinhas: células sorteadas, cada uma uma cúpula com a cor própria e a sombra em volta
    p1, _, pid = cells(U, V, 22, 33)
    p1 = p1 * (1 + 0.3 * tile(U, V, 44, 2, seed=34))  # contorno irregular, não um disco
    radius = 0.12 + 0.2 * (pid - 0.8) / 0.2
    keep = (pid > 0.8).astype(float)
    dome = np.sqrt(np.clip(1 - (p1 / radius) ** 2, 0, 1)) * keep
    ring = smoothstep(radius * 1.5, radius, p1) * (dome == 0) * keep
    stone = mix(srgb('#5c4f40'), srgb('#7a6c59'), (pid - 0.8) / 0.2)
    col = mix(col, srgb('#2b2118'), ring * 0.3)
    col = mix(col, stone * (0.85 + 0.2 * dome[..., None]), smoothstep(0.0, 0.3, dome))
    # cascalho fino
    g1, _, gid = cells(U, V, 64, 35)
    speck = smoothstep(0.3, 0.16, g1) * (gid > 0.75)
    col = mix(col, srgb('#7f705b'), speck * 0.5)
    height = 0.25 * base - 0.25 * smoothstep(0.15, 0.6, damp) - 0.6 * crack + 1.1 * dome + 0.25 * speck
    return col + grain(2, 0.04), height, 6.0


def rock(U, V):
    base = tile(U, V, 3, 5, seed=41, gain=0.6)
    col = mix(srgb('#62625d'), srgb('#8f8c83'), smoothstep(-0.5, 0.5, base))
    # camadas inclinadas da rocha, em degraus: cada camada termina numa beirada
    warp = tile(U, V, 2, 3, seed=45) * 0.35
    phase = V * 9 + U * 2 + warp * 3
    frac = phase - np.floor(phase)
    step = smoothstep(0.0, 0.85, frac) - smoothstep(0.85, 1.0, frac)
    col = mix(col, srgb('#a29e92'), smoothstep(0.5, 0.85, frac) * smoothstep(1.0, 0.9, frac) * 0.4)
    col = mix(col, srgb('#3f3f40'), smoothstep(0.9, 1.0, frac) * 0.45)
    # rachaduras: onde o ruído cruza zero, com galhos mais finos
    crack = np.abs(tile(U, V, 4, 3, seed=49))
    twig = np.abs(tile(U, V, 9, 2, seed=51)) + 0.5 * smoothstep(-0.1, 0.3, tile(U, V, 5, 2, seed=52))
    deep = np.clip((1 - smoothstep(0.0, 0.018, crack)) + (1 - smoothstep(0.0, 0.012, twig)) * 0.5, 0, 1)
    col = mix(col, srgb('#34353a'), deep * 0.7)
    # musgo nas partes baixas do ruído e líquen em manchas redondas
    moss = tile(U, V, 4, 3, seed=53)
    col = mix(col, srgb('#55603a'), smoothstep(0.3, 0.65, moss) * 0.5)
    l1, _, lid = cells(U, V, 12, 55)
    lichen = smoothstep(0.3, 0.18, l1 * (1 + 0.6 * tile(U, V, 24, 2, seed=57))) * (lid > 0.8)
    col = mix(col, srgb('#a3a27e'), lichen * 0.3)
    # pintas do granito
    speck = tile(U, V, 64, 1, seed=59)
    col = mix(col, srgb('#c4c0b4'), smoothstep(0.45, 0.65, speck) * 0.3)
    col = mix(col, srgb('#2e2e30'), smoothstep(0.45, 0.65, -speck) * 0.3)
    height = 0.5 * base + 0.45 * step - 0.6 * deep + 0.15 * lichen + 0.1 * speck
    return col + grain(3, 0.035), height, 7.0


def sand(U, V):
    base = tile(U, V, 3, 3, seed=61)
    col = mix(srgb('#b09d74'), srgb('#cdbb90'), smoothstep(-0.5, 0.5, base))
    # ondulações do vento e da água: o lado do vento sobe devagar e o outro cai de uma vez
    warp = tile(U, V, 3, 3, seed=65)
    phase = V * 14 + warp * 1.6 + 0.15 * tile(U, V, 8, 2, seed=66)
    frac = phase - np.floor(phase)
    ripple = smoothstep(0.0, 0.75, frac) - smoothstep(0.75, 1.0, frac)
    col = mix(col, srgb('#9c8a64'), smoothstep(0.75, 1.0, frac) * 0.4)
    col = mix(col, srgb('#dccba2'), smoothstep(0.4, 0.75, frac) * smoothstep(1.0, 0.8, frac) * 0.3)
    # conchinhas e pedrinhas raras
    s1, _, sid = cells(U, V, 26, 69)
    shell = smoothstep(0.2, 0.09, s1) * (sid > 0.88)
    peb = smoothstep(0.18, 0.07, s1) * (sid < 0.06)
    col = mix(col, srgb('#efe6cf'), shell * 0.8)
    col = mix(col, srgb('#6f6450'), peb * 0.7)
    grains = tile(U, V, 96, 1, seed=67)
    col = col * (1 + 0.05 * grains[..., None])
    height = 0.6 * ripple + 0.2 * base + 0.3 * shell + 0.4 * peb + 0.08 * grains
    return col + grain(4, 0.04), height, 4.0


def normals_from(height, strength):
    """Normal map (espaço da textura: x = U, y = V, z = para fora) a partir da altura, sem emenda."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    n = np.stack([-gx * strength, -gy * strength, np.ones_like(height)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # média de 2x2 para os 256 px do arquivo
    k = TEX // NORMAL_TEX
    n = n.reshape(NORMAL_TEX, k, NORMAL_TEX, k, 3).mean(axis=(1, 3))
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def lit(col, normal):
    """A cor com uma luz rasante, só para a prévia."""
    k = TEX // NORMAL_TEX
    n = np.repeat(np.repeat(normal, k, axis=0), k, axis=1)
    light = np.array([-0.55, 0.45, 0.7])
    light /= np.linalg.norm(light)
    return col * (0.25 + 0.9 * np.clip(n @ light, 0, 1))[..., None]


def save(px, name, path, data=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w = px.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, is_data=data)
    rgba = np.concatenate([np.clip(px, 0, 1), np.ones((h, w, 1))], axis=2)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()


def main():
    U, V = grid()
    tiles, shaded = [], []
    names = ('grass', 'dirt', 'rock', 'sand')
    for name, fn in zip(names, (grass, dirt, rock, sand)):
        col, height, strength = fn(U, V)
        col = np.clip(col, 0, 1)
        normal = normals_from(height, strength)
        save(col, f'terrain-{name}', os.path.join(OUT, f'terrain-{name}.png'))
        save(normal * 0.5 + 0.5, f'terrain-{name}-normal', os.path.join(OUT, f'terrain-{name}-normal.png'), data=True)
        tiles.append(np.tile(col, (2, 2, 1)))
        shaded.append(np.tile(lit(col, normal), (2, 2, 1)))
    gap = np.full((TEX * 2, 16, 3), 0.1)
    rows = [np.concatenate([t for pair in zip(group, [gap] * 4) for t in pair][:-1], axis=1) for group in (shaded, tiles)]
    hgap = np.full((16, rows[0].shape[1], 3), 0.1)
    # a imagem do Blender começa de baixo: a linha de cima da prévia vai por último
    save(np.concatenate([rows[1], hgap, rows[0]], axis=0), 'terrain-preview', PREVIEW)
    size = sum(os.path.getsize(os.path.join(OUT, f'terrain-{n}{s}.png')) for n in names for s in ('', '-normal'))
    print(f'TERRAIN_TEXTURES_OK texturas=4 cor={TEX}px normal={NORMAL_TEX}px total={size // 1024} KB')


main()
