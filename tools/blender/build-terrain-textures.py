"""
Texturas do terreno: grama, terra, rocha e areia. Cada uma é um quadrado pequeno que se repete sem
emenda (o ruído de Perlin é periódico), no estilo retrô realista. O jogo mistura as quatro por
altura e inclinação (frontend/src/world/terrain.ts).

Rodar:  blender -b -P tools/blender/build-terrain-textures.py
Gera:   frontend/public/assets/textures/terrain-{grass,dirt,rock,sand}.png
        docs/previews/terrain-textures.png (cada textura repetida 2x2, para ver que não tem emenda)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib.textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: E402

TEX = 256
OUT = os.path.join(ROOT, 'frontend', 'public', 'assets', 'textures')
PREVIEW = os.path.join(ROOT, 'docs', 'previews', 'terrain-textures.png')


def grid():
    t = (np.arange(TEX) + 0.5) / TEX
    return np.meshgrid(t, t)


def tile(U, V, freq, octaves=4, seed=0, sx=1, sy=1, gain=0.5):
    """fBm que repete a cada 1 em U e V. sx/sy esticam o ruído (ex.: fios de grama na vertical)."""
    fx, fy = freq * sx, freq * sy
    return fbm2(U * fx, V * fy, octaves, (fx, fy), seed, gain)


def grain(seed, amount):
    return (np.random.default_rng(seed).random((TEX, TEX)) - 0.5)[..., None] * amount


def grass(U, V):
    # manchas largas bem leves (a variação grande vem da cor dos vértices, no jogo)
    patches = tile(U, V, 4, 3, seed=1)
    col = mix(srgb('#4c5d33'), srgb('#5d7039'), smoothstep(-0.4, 0.4, patches))
    # tufos: ruído fino, um pouco esticado na vertical, em duas escalas
    tufts = tile(U, V, 14, 3, seed=5, sx=2, sy=1)
    fine = tile(U, V, 30, 2, seed=9, sx=2, sy=1)
    col = mix(col, srgb('#7a8f47'), smoothstep(0.05, 0.5, tufts) * 0.6)
    col = mix(col, srgb('#35451f'), smoothstep(0.05, 0.45, -tufts) * 0.55)
    col = mix(col, srgb('#8c9c52'), smoothstep(0.25, 0.6, fine) * 0.45)
    col = mix(col, srgb('#2e3b1c'), smoothstep(0.3, 0.6, -fine) * 0.45)
    # capim seco, amarelado, em pontos pequenos
    dry = tile(U, V, 9, 3, seed=13)
    col = mix(col, srgb('#8f8c4c'), smoothstep(0.35, 0.6, dry) * 0.4)
    return col + grain(1, 0.035)


def dirt(U, V):
    base = tile(U, V, 4, 4, seed=21)
    col = mix(srgb('#4f3d2a'), srgb('#735b3f'), smoothstep(-0.5, 0.5, base))
    damp = tile(U, V, 2, 3, seed=25)
    col = mix(col, srgb('#3b2d20'), smoothstep(0.15, 0.6, damp) * 0.6)
    # pedrinhas: picos de um ruído fino, com sombra embaixo
    peb = tile(U, V, 20, 2, seed=29)
    shade = tile(U, (V + 0.012) % 1.0, 20, 2, seed=29)
    col = mix(col, srgb('#2b2118'), smoothstep(0.42, 0.55, shade) * 0.7)
    col = mix(col, srgb('#9a8b74'), smoothstep(0.45, 0.58, peb))
    return col + grain(2, 0.05)


def rock(U, V):
    base = tile(U, V, 3, 5, seed=41, gain=0.6)
    col = mix(srgb('#62625d'), srgb('#8f8c83'), smoothstep(-0.5, 0.5, base))
    # camadas inclinadas da rocha
    warp = tile(U, V, 2, 3, seed=45) * 0.35
    strata = np.sin((V * 9 + U * 2 + warp * 3) * 2 * np.pi)
    col = mix(col, srgb('#a29e92'), smoothstep(0.55, 1.0, strata) * 0.35)
    # rachaduras: onde o ruído cruza zero
    crack = np.abs(tile(U, V, 4, 3, seed=49))
    col = mix(col, srgb('#34353a'), (1 - smoothstep(0.0, 0.04, crack)) * 0.8)
    # musgo nas partes baixas do ruído
    moss = tile(U, V, 4, 3, seed=53)
    col = mix(col, srgb('#55603a'), smoothstep(0.3, 0.65, moss) * 0.5)
    return col + grain(3, 0.045)


def sand(U, V):
    base = tile(U, V, 3, 3, seed=61)
    col = mix(srgb('#b09d74'), srgb('#cdbb90'), smoothstep(-0.5, 0.5, base))
    # ondulações do vento e da água
    warp = tile(U, V, 3, 3, seed=65)
    ripple = np.sin((V * 14 + warp * 1.6) * 2 * np.pi)
    col = mix(col, srgb('#9c8a64'), smoothstep(0.2, 1.0, ripple) * 0.4)
    col = mix(col, srgb('#dccba2'), smoothstep(0.3, 1.0, -ripple) * 0.3)
    # conchinhas e pedrinhas raras
    speck = tile(U, V, 24, 2, seed=69)
    col = mix(col, srgb('#efe6cf'), smoothstep(0.52, 0.6, speck) * 0.8)
    col = mix(col, srgb('#6f6450'), smoothstep(0.52, 0.6, -speck) * 0.7)
    return col + grain(4, 0.05)


def save(px, name, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w = px.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.concatenate([np.clip(px, 0, 1), np.ones((h, w, 1))], axis=2)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()


def main():
    U, V = grid()
    tiles = []
    for name, fn in (('grass', grass), ('dirt', dirt), ('rock', rock), ('sand', sand)):
        px = fn(U, V)
        save(px, f'terrain-{name}', os.path.join(OUT, f'terrain-{name}.png'))
        tiles.append(np.tile(px, (2, 2, 1)))
    gap = np.full((TEX * 2, 8, 3), 0.1)
    row = np.concatenate([t for pair in zip(tiles, [gap] * 4) for t in pair][:-1], axis=1)
    save(row, 'terrain-preview', PREVIEW)
    size = sum(os.path.getsize(os.path.join(OUT, f'terrain-{n}.png')) for n in ('grass', 'dirt', 'rock', 'sand'))
    print(f'TERRAIN_TEXTURES_OK texturas=4 tamanho={TEX}px total={size // 1024} KB')


main()
