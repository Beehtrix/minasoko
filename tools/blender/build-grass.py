"""
Grama: tufos baixos, que cobrem o chão onde ele é de grama, e capim alto, que nasce em manchas nos
campos abertos. Placas recortadas pelo alfa da textura, cada uma dobrada em dois ou três gomos que
abrem para fora como as folhas de um tufo de verdade, e espalhadas em leque em volta do pé (não uma
cruz perfeita). A normal é quase para cima: a luz bate nelas como bate no chão, e a base (na cor da
textura do terreno) emenda com ele. Na textura, as lâminas têm nervura clara, borda escura, pé
sombreado e as de trás mais escuras que as da frente.

Cinco peças no mesmo .glb: `tuft_a`, `tuft_b`, `tuft_c` (tufos) e `tall_a`, `tall_b` (capim alto).

Rodar:  blender -b -P tools/blender/build-grass.py
Gera:   assets-src/grass.blend, assets-src/textures/grass.png, docs/previews/grass.png,
        frontend/public/assets/models/grass.glb

Espaço do jogo: x = direita, y = cima, z = frente. Metros. Cada peça nasce na origem.
"""
import fcntl
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib import export, preview  # noqa: E402
from lib.architecture import _scale_figure  # noqa: E402
from lib.mesh import MeshBuilder, to_bl  # noqa: E402
from lib.textures import Canvas, mix, srgb  # noqa: E402

TEX = 256
BUDGET = {'tuft': 20, 'tall': 30}

# Atlas: em cima, o tufo (largo e baixo); embaixo, dois capins altos
RECT_TUFT = (0.0, 0.5, 1.0, 1.0)
RECT_TALL_A = (0.0, 0.0, 0.5, 0.5)
RECT_TALL_B = (0.5, 0.0, 1.0, 0.5)

# As cores da textura de grama do terreno (build-terrain-textures.py), do pé à ponta
ROOT_GREEN = srgb('#3f5029')
MID_GREEN = srgb('#536634')
TIP_GREEN = srgb('#788c42')
DRY = srgb('#989456')
SEED = srgb('#b9a86a')

# largura, altura, placas, gomos por placa, quanto o topo abre para fora, retângulo, semente
PIECES = {
    'tuft_a': dict(width=0.62, height=0.34, cards=5, segs=2, flare=0.1, rect=RECT_TUFT, seed=3),
    'tuft_b': dict(width=0.8, height=0.27, cards=5, segs=2, flare=0.14, rect=RECT_TUFT, seed=5),
    'tuft_c': dict(width=0.48, height=0.43, cards=5, segs=2, flare=0.08, rect=RECT_TUFT, seed=8),
    'tall_a': dict(width=0.85, height=1.12, cards=5, segs=3, flare=0.2, rect=RECT_TALL_A, seed=11),
    'tall_b': dict(width=0.7, height=0.86, cards=5, segs=3, flare=0.16, rect=RECT_TALL_B, seed=13),
}


# ---------- textura ----------
def blades(U, V, rng, count, height, lean, width, dry=0.0, seeds=False, curl=0.0):
    """
    Lâminas saindo da base, cada uma curvada para um lado. Devolve (cor, alfa). Desenhadas de trás
    para a frente: as primeiras (de trás) mais escuras, com a nervura clara no meio, a borda escura e
    o pé sombreado pelas outras. `curl`: parte das lâminas tomba a ponta para o lado.
    """
    rgb = np.empty(U.shape + (3,))
    rgb[:] = MID_GREEN  # a cor de fora do recorte também é de grama: a borda não escurece de longe
    alpha = np.zeros(U.shape)
    grain = 0.94 + 0.06 * np.sin(U * 517.0 + np.sin(V * 91.0) * 3.0) * np.sin(V * 233.0 + U * 37.0)
    for n in range(count):
        depth = n / max(count - 1, 1)  # 0 = fundo, 1 = frente
        x0 = 0.06 + 0.88 * rng.random()
        h = height * rng.uniform(0.5, 1.0) * (0.85 + 0.15 * depth)
        tip = x0 + rng.uniform(-lean, lean)
        w = width * rng.uniform(0.6, 1.25)
        t = np.clip(V / h, 0, 1)
        bend = t ** 1.6
        if curl and rng.random() < curl:
            bend = t ** 3.2 * 1.8  # a ponta pesa e tomba
        center = x0 + (tip - x0) * bend
        half = w * (1 - t) ** 0.55 + 0.003
        off = np.abs(U - center) / half
        mask = (V < h) & (off < 1)
        tone = rng.uniform(0.88, 1.14) * (0.88 + 0.14 * depth)
        col = mix(mix(ROOT_GREEN, MID_GREEN, np.clip(t * 2.2, 0, 1)), TIP_GREEN, np.clip(t * 1.6 - 0.6, 0, 1))
        if dry and rng.random() < dry:
            col = mix(col, DRY, np.clip(t * 1.5 - 0.3, 0, 1) * rng.uniform(0.5, 0.85))
        # nervura clara no meio, borda escura: a lâmina tem dobra, não é uma fita chapada
        rib = np.clip(1 - off * 3.0, 0, 1)
        edge = np.clip(off * 1.6 - 0.9, 0, 1)
        shade = tone * (1 + 0.14 * rib - 0.16 * edge) * grain
        col = col * shade[..., None]
        if seeds and rng.random() < 0.35:
            # espiga na ponta, com os grãos em degrau
            head = ((V - h * 0.9) / (h * 0.1)) ** 2 + ((U - center) / (w * 0.9 + 0.008)) ** 2 < 1
            beads = 0.92 + 0.08 * np.sin(V * 160.0)
            mask = mask | head
            col = np.where(head[..., None], SEED[None, None, :] * (beads * (0.9 + 0.1 * depth))[..., None], col)
        rgb[mask] = col[mask]
        alpha[mask] = 1
    # pé sombreado: perto do chão as lâminas se tapam umas às outras
    rgb *= (0.86 + 0.2 * np.clip(V / 0.3, 0, 1) ** 0.7)[..., None]
    alpha[V < 0.03] = 1  # o pé fechado, sem buraco junto ao chão
    rgb[V < 0.03] = ROOT_GREEN * 0.85
    return rgb, alpha


def paint_texture(path):
    canvas = Canvas(TEX, fill='#536634', alpha=True)
    canvas.paint(RECT_TUFT, lambda U, V: blades(U, V, np.random.default_rng(7), 70, 0.95, 0.08, 0.011, dry=0.15, curl=0.2))
    canvas.paint(RECT_TALL_A, lambda U, V: blades(U, V, np.random.default_rng(19), 26, 0.97, 0.18, 0.022, dry=0.3, seeds=True, curl=0.3))
    canvas.paint(RECT_TALL_B, lambda U, V: blades(U, V, np.random.default_rng(23), 24, 0.97, 0.22, 0.026, dry=0.4, curl=0.35))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image('grass', path)


# ---------- malha ----------
def build(width, height, cards, segs, flare, rect, seed):
    """
    Placas em leque em volta do pé, cada uma em `segs` gomos que abrem para fora com a altura (a
    curva de uma folha que pesa). A normal é quase para cima, com um pouco para fora: o tufo pega
    luz como o chão, mas o lado de sol fica um pouco mais claro.
    """
    rng = np.random.default_rng(seed)
    mb = MeshBuilder()
    rows = [k / segs for k in range(segs + 1)]
    for k in range(cards):
        a = k * math.pi / cards + rng.uniform(-0.25, 0.25) + 0.3
        dx, dz = math.cos(a), math.sin(a)  # ao longo da placa
        nx, nz = -dz, dx  # para onde a placa abre
        side = 1 if k % 2 else -1
        w = width * rng.uniform(0.75, 1.0) / 2
        h = height * rng.uniform(0.86, 1.0)
        # o pé sai um pouco do centro, para o lado de onde a placa abre
        cx, cz = nx * side * 0.025, nz * side * 0.025
        lean = flare * rng.uniform(0.7, 1.3) * side
        flip = rng.random() < 0.5
        ring = []
        for t in rows:
            out = lean * t ** 1.7
            ww = w * (1 + 0.12 * t)
            y = -0.04 + (h + 0.04) * t - abs(lean) * 0.25 * t ** 2  # a ponta que abre também desce um pouco
            px, pz = cx + nx * out, cz + nz * out
            ring.append(((px - dx * ww, y, pz - dz * ww), (px + dx * ww, y, pz + dz * ww), t))
        normal = (nx * side * 0.35, 1, nz * side * 0.35)
        for (l0, r0, t0), (l1, r1, t1) in zip(ring, ring[1:]):
            u0, u1 = (1, 0) if flip else (0, 1)
            mb.add_face([l0, r0, r1, l1], [(u0, t0), (u1, t0), (u1, t1), (u0, t1)], rect, smooth=True, normals=[normal] * 4)
    return mb


def main():
    export.reset_scene()
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
    image = paint_texture(os.path.join(ROOT, 'assets-src', 'textures', 'grass.png'))
    material = preview.make_material('grass', image, cutout=True)

    spacing = 1.3
    objects, meshes = [], {}
    for i, (name, params) in enumerate(PIECES.items()):
        meshes[name] = build(**params)
        obj = meshes[name].to_object(name, material)
        obj.location.x = (i - (len(PIECES) - 1) / 2) * spacing  # lado a lado só no .blend
        objects.append(obj)

    export.save_blend(os.path.join(ROOT, 'assets-src', 'grass.blend'))
    size = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', 'grass.glb'), objects, webp=90)

    preview.setup_scene(height=1.7)
    figure = _scale_figure(preview.flat_material('scale-figure', (0.1, 0.75, 0.9)))
    figure.location = to_bl((-spacing * len(PIECES) / 2 - 0.3, 0, 0))
    ground = bpy.data.objects.new('preview-ground', bpy.data.meshes.new('preview-ground'))
    ground.data.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    ground.data.materials.append(preview.flat_material('preview-ground', (0.1, 0.14, 0.055)))
    bpy.context.scene.collection.objects.link(ground)
    png = os.path.join(ROOT, 'docs', 'previews', 'grass.png')
    wide = spacing * len(PIECES) + 1.6
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview.render_grid(
            png,
            [dict(az=12, el=8, center=(-0.3, 0, 0.7), size=wide), dict(az=40, el=38, center=(-0.3, 0, 0.5), size=wide)],
            cols=1,
            res=(1100, 420),
        )

    for name, mb in meshes.items():
        budget = BUDGET[name.split('_')[0]]
        print(f'GRASS peca={name} triangulos={mb.triangles} altura={PIECES[name]["height"]:.2f} largura={PIECES[name]["width"]:.2f} m')
        if mb.triangles > budget:
            print(f'GRASS AVISO peca={name} passou do orcamento: {mb.triangles} > {budget} triangulos')
    print(f'GRASS_OK pecas={len(PIECES)} glb={size / 1024:.0f} KB textura={TEX}x{TEX}px previa=docs/previews/grass.png')


main()
