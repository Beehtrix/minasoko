"""
Kit dos itens: cada item do inventário (frontend/src/data/items.ts) vira um modelo pequeno, em tamanho
real, e um ícone renderizado dele.

Usa o mesmo caminho dos personagens detalhados: cada peça é uma superfície paramétrica
(lib/surface.py), com relevo grande na malha e relevo fino no normal map, a cor pintada por código
texel a texel (a função recebe U, V e P, o ponto da superfície em metros), e a oclusão assada por cima.

Convenções (espaço do JOGO, metros): x = direita, y = cima, z = frente. O item fica deitado ou em pé
como ficaria no chão, com a base em y = 0 e centrado em x e z. `grip` é o ponto onde a mão da Nagi
segura (o jogo põe esse ponto na palma).

Uso, num build-item-<id>.py:

    it = Item('onigiri')
    it.lathe([(0.0, 0.0), (0.05, 0.004), ...], paint_rice, cols=16)
    it.tube([(0, 0, 0), (0, 0.1, 0)], [0.01, 0.008], paint_stick)
    finish(it, grip=(0, 0.03, 0))

Gera:
    frontend/public/assets/models/items/<id>.glb     o modelo (textura WebP embutida)
    frontend/public/assets/icons/items/<id>.png      o ícone, 128 px, fundo transparente
    frontend/src/data/item-art/<id>.json             medidas e o ponto de pegar, para o jogo
    assets-src/items/<id>.blend, assets-src/textures/items/<id>.png (e -normal)
    docs/previews/item-<id>.png                      prévia: quatro vistas e o ícone ampliado
"""
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from . import bake, export, preview
from .mesh import MeshBuilder, ring
from .surface import Surface
from .surface import tube as tube_rings
from .textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: F401  (reexportados para os scripts)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ICON_PX = 128


# ---------------------------------------------------------------- pintura


def shade(col, k):
    """Cor `col` (3,) multiplicada por `k` (matriz): a mesma cor, mais clara ou escura em cada texel."""
    return np.asarray(col)[None, None, :] * np.asarray(k)[..., None]


def grain(U, V, su, sv, seed=0, octaves=3, period_u=True):
    """fBm em (U, V) com `su` x `sv` células, periódico em U (a costura das peças de revolução fecha)."""
    return fbm2(U * su, V * sv, octaves, (su if period_u else None, None), seed)


def noise3(P, scale, seed=0):
    """Ruído de Perlin no espaço (P em metros, `scale` células por metro), igual em todas as faces da
    peça: média de três planos, sem riscos nas laterais. Saída aproximada em [-1, 1]."""
    x, y, z = P[..., 0] * scale, P[..., 1] * scale, P[..., 2] * scale
    n = perlin2(x, y + 31.7, seed=seed) + perlin2(y + 11.3, z, seed=seed + 1) + perlin2(z + 5.1, x + 17.9, seed=seed + 2)
    return n / 1.5


def fbm3(P, scale, octaves=3, seed=0, gain=0.5):
    """fBm de `noise3`: manchas, veios suaves, sujeira."""
    total, amp, norm, f = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        total = total + amp * noise3(P, scale * f, seed + o * 7)
        norm += amp
        amp *= gain
        f *= 2.0
    return total / norm


def flat(col, amount=0.08, seed=0, scale=12):
    """Pintura de uma cor só, com uma variação leve (para peças pequenas e lisas)."""
    c = srgb(col) if isinstance(col, str) else np.asarray(col)

    def paint(U, V, P):
        return shade(c, 1.0 + amount * grain(U, V, scale, scale, seed))

    return paint


# ---------------------------------------------------------------- o item


class Item:
    """
    Junta as peças de um item. Cada peça ganha um retângulo do atlas (`cells`: largura e altura, em
    células de uma grade `grid` x `grid`); peças grandes ou muito pintadas pedem mais células.
    """

    def __init__(self, item_id, tex=256, grid=4):
        self.id = item_id
        self.tex = tex
        self.grid = grid
        self.parts = []
        self._used = np.zeros((grid, grid), dtype=bool)

    # ---------- atlas ----------
    def rect(self, cells=(1, 1)):
        w, h = cells
        g = self.grid
        for row in range(g - h + 1):
            for col in range(g - w + 1):
                if not self._used[row:row + h, col:col + w].any():
                    self._used[row:row + h, col:col + w] = True
                    return (col / g, row / g, (col + w) / g, (row + h) / g)
        raise RuntimeError(f'{self.id}: o atlas {g}x{g} encheu; use Item(..., grid=maior)')

    # ---------- peças ----------
    def add(self, surface, paint):
        """Peça já montada (uma Surface com o retângulo vindo de `rect`)."""
        self.parts.append((surface, paint))
        return surface

    def lathe(self, profile, paint, cols=12, rows=None, cells=(1, 1), center=(0.0, 0.0), axis='y', cap_start=True,
              cap_end=True, power=1.0, **kw):
        """
        Peça de revolução. `profile`: lista de (raio, altura) ou (raio_x, raio_z, altura), de baixo para
        cima (ao longo de `axis`: 'y' em pé, 'x' ou 'z' deitada). `power` < 1 deixa a seção quadrada
        (caixas, tábuas): também pode vir por ponto, como 4º valor de (raio_x, raio_z, altura, power).
        `center`: onde o eixo passa (as outras duas coordenadas). Os outros argumentos vão para Surface
        (disp, micro, offset, v_rows, lip_*...).
        Para uma face plana (fundo de copo, frente de moeda), leve o perfil até um raio bem pequeno
        (uns 2% do raio) em vez de usar a tampa: a tampa é um leque e a textura nela estica.
        """
        rings = []
        for p in profile:
            rx, rz, h = (p[0], p[0], p[1]) if len(p) == 2 else p[:3]
            pw = p[3] if len(p) > 3 else power
            if axis == 'y':
                c, ua, fa = (center[0], h, center[1]), (1, 0, 0), (0, 0, 1)
            elif axis == 'x':
                c, ua, fa = (h, center[0], center[1]), (0, 0, 1), (0, 1, 0)
            else:
                c, ua, fa = (center[0], center[1], h), (1, 0, 0), (0, 1, 0)
            rings.append(ring(c, max(rx, 1e-4), max(rz, 1e-4), u_axis=ua, f_axis=fa, power=pw))
        rows = rows or max(2, (len(profile) - 1) * 2)
        s = Surface(rings, self.rect(cells), cols, rows, cap_start=cap_start, cap_end=cap_end, **kw)
        # v pelo comprimento do perfil (raio e altura), não só pela distância entre centros: assim as
        # faces planas (tampas que fecham até o eixo) recebem a parte justa da malha e da textura
        arc = [0.0]
        for a, b in zip(rings, rings[1:]):
            arc.append(arc[-1] + max(math.hypot((b['c'] - a['c']).length, b['rx'] - a['rx']), 1e-6))
        s.ts = np.array(arc) / arc[-1]
        s._grid = None
        return self.add(s, paint)

    def tube(self, points, radii, paint, cols=8, rows=None, cells=(1, 1), flat=None, ref=(0, 0, 1), caps=True,
             linear=False, **kw):
        """
        Tubo por uma linha quebrada (espetos, cordas, cabos, tiras). `flat`: raio na outra direção
        (fita achatada). `caps`: fecha as pontas (True, ou um número: o quanto a ponta avança, arredondada).
        """
        rings = tube_rings(points, radii, {}, flat=flat, ref=ref)
        rows = rows or max(2, (len(points) - 1) * 3)
        s = Surface(rings, self.rect(cells), cols, rows, cap_start=caps, cap_end=caps, linear=linear, **kw)
        return self.add(s, paint)

    def box(self, center, size, paint, round_=0.35, bevel=0.15, cols=16, cells=(1, 1), axis='y', **kw):
        """
        Bloco de cantos arredondados (tábua, placa, lingote): `size` = (x, y, z) em metros, ao longo de
        `axis`. `round_` (0 a 1) arredonda a seção (0 = quina viva); `bevel` (fração do comprimento)
        chanfra as duas pontas.
        """
        sx, sy, sz = size
        cx, cy, cz = center
        if axis == 'y':
            lo, hi, rx, rz, c2 = cy - sy / 2, cy + sy / 2, sx / 2, sz / 2, (cx, cz)
        elif axis == 'x':
            lo, hi, rx, rz, c2 = cx - sx / 2, cx + sx / 2, sz / 2, sy / 2, (cy, cz)
        else:
            lo, hi, rx, rz, c2 = cz - sz / 2, cz + sz / 2, sx / 2, sy / 2, (cx, cy)
        pw = 0.08 + 0.9 * round_
        if bevel:
            b = (hi - lo) * bevel
            k = 1 - min(b / max(min(rx, rz), 1e-6), 0.35)
            profile = [(rx * k, rz * k, lo, pw), (rx, rz, lo + b, pw), (rx, rz, hi - b, pw), (rx * k, rz * k, hi, pw)]
        else:
            profile = [(rx, rz, lo, pw), (rx, rz, hi, pw)]
        return self.lathe(profile, paint, cols=cols, rows=len(profile) * 2, cells=cells, center=c2, axis=axis,
                          linear=True, **kw)


# ---------------------------------------------------------------- acabamento


def _bounds(builder):
    P = np.array([tuple(v) for v in builder.verts])
    return P.min(axis=0), P.max(axis=0)


def _rotation(rot):
    """Rotação (graus, nos eixos do JOGO, aplicada em x, depois y, depois z) como matriz do Blender."""
    rx, ry, rz = (math.radians(a) for a in rot)
    # jogo x = Blender x; jogo y = Blender z; jogo z = Blender -y
    return Matrix.Rotation(-rz, 4, 'Y') @ Matrix.Rotation(ry, 4, 'Z') @ Matrix.Rotation(rx, 4, 'X')


def _look(cam, az, el, center, size, aspect=1.0):
    """Câmera ortográfica olhando `center` (Blender) de azimute/elevação (graus; az 0 = de frente)."""
    a, e = math.radians(az), math.radians(el)
    away = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = Vector(center) + away * 50
    cam.rotation_euler = (-away).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = size
    cam.data.clip_end = 200


def _fit(obj, cam, az, el, margin=1.12):
    """Centro e tamanho enquadrado do objeto visto da câmera (o lado maior da imagem)."""
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    _look(cam, az, el, (0, 0, 0), 1)
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    local = [inv @ c for c in corners]
    xs, ys = [p.x for p in local], [p.y for p in local]
    mid_cam = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0))
    center = cam.matrix_world @ mid_cam
    # tira a componente da profundidade: o centro só precisa estar na linha de visão
    size = max(max(xs) - min(xs), max(ys) - min(ys)) * margin
    return center, size


def _render(path, res):
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _save_png(path, px, alpha=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, _ = px.shape
    out = bpy.data.images.new(os.path.basename(path), w, h, alpha=alpha)
    out.pixels.foreach_set(np.ascontiguousarray(px, dtype=np.float32).ravel())
    out.filepath_raw = path
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)


def _downscale(px, k):
    """Reduz `k` vezes com média ponderada pelo alfa (as bordas do ícone não escurecem)."""
    h, w, _ = px.shape
    p = px[: h - h % k, : w - w % k].reshape(h // k, k, w // k, k, 4)
    a = p[..., 3:4]
    rgb = (p[..., :3] * a).sum(axis=(1, 3)) / np.maximum(a.sum(axis=(1, 3)), 1e-6)
    return np.concatenate([rgb, a.mean(axis=(1, 3))], axis=-1)


def _outline(px, color=(0.09, 0.07, 0.06), width=1):
    """Contorno escuro fino em volta do ícone, para ele se ler em cima do papel e da barra."""
    a = px[..., 3]
    grown = a.copy()
    for dy in range(-width, width + 1):
        for dx in range(-width, width + 1):
            grown = np.maximum(grown, np.roll(np.roll(a, dy, 0), dx, 1))
    edge = np.clip(grown - a, 0, 1)[..., None]
    out = px.copy()
    out[..., :3] = px[..., :3] * a[..., None] + np.asarray(color) * edge
    out[..., 3] = np.clip(a + edge[..., 0] * 0.85, 0, 1)
    out[..., :3] /= np.maximum(out[..., 3:4], 1e-6)
    return out


def _lights():
    """Luz do ícone: a mesma para todos, vinda do alto à esquerda, com um contraluz quente."""
    for name, energy, rot, color in (('icon-key', 3.2, (40, 0, -40), (1.0, 0.96, 0.9)),
                                     ('icon-fill', 0.9, (70, 0, 120), (0.85, 0.9, 1.0)),
                                     ('icon-rim', 1.6, (-55, 0, 160), (1.0, 0.85, 0.65))):
        light = bpy.data.lights.new(name, 'SUN')
        light.energy = energy
        light.color = color
        obj = bpy.data.objects.new(name, light)
        obj.rotation_euler = tuple(math.radians(a) for a in rot)
        bpy.context.scene.collection.objects.link(obj)


def finish(item, grip=None, icon=None, ao=0.75, ao_distance=None, fill=(0.3, 0.3, 0.3), cutout=False, budget=1500,
           views=None):
    """
    Monta o objeto, assa normal e oclusão, pinta, exporta e renderiza ícone e prévia.
      grip         ponto (jogo) onde a mão segura; sem isto, o centro da caixa
      icon         dict(az=, el=, rot=(x, y, z)): ângulo do ícone (padrão az 30, el 35) e uma rotação
                   só para o ícone (graus, eixos do jogo), para pôr itens compridos na diagonal
      ao           força da oclusão (0 a 1); `ao_distance` (m), alcance (padrão: 1/5 do item)
      cutout       a pintura devolve alfa: recorte (franjas, papel rasgado)
      budget       triângulos no máximo (passou, o script falha: simplifique as peças)
      views        lista de (az, el) para a prévia (padrão: quatro vistas)
    """
    bpy.context.preferences.filepaths.save_version = 0
    export.reset_scene()
    iid = item.id

    builder = MeshBuilder()
    for s, _ in item.parts:
        s.add_to(builder)
    tris = builder.triangles
    if tris > budget:
        raise RuntimeError(f'{iid}: {tris} triângulos, acima do orçamento de {budget}')
    lo, hi = _bounds(builder)
    size = hi - lo

    # Mapas: normal (relevo fino) e cor, por peça (as que dividem retângulo usam a pintura da primeira)
    textures = os.path.join(ROOT, 'assets-src', 'textures', 'items')
    os.makedirs(textures, exist_ok=True)
    seen, owners = set(), []
    for s, paint in item.parts:
        if s.rect not in seen:
            seen.add(s.rect)
            owners.append((s, paint))
    ncanvas = bake.NormalCanvas(item.tex)
    for s, _ in owners:
        ncanvas.bake(s)
    normal = ncanvas.to_image(f'{iid}-normal', os.path.join(textures, f'{iid}-normal.png'))

    work = preview.flat_material(f'{iid}-clay', (0.5, 0.5, 0.5))
    bake.add_normal_map(work, normal)
    obj = builder.to_object(iid, work)

    preview.setup_scene(height=float(max(size)) * 1.3, res=(512, 512))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    reach = ao_distance or float(max(size)) / 5
    occlusion = bake.bake_ao(obj, max(64, item.tex // 2), skip_faces=builder.skip_bake, distance=reach)

    color = bake.ColorCanvas(item.tex, fill=fill)
    for s, paint in owners:
        color.paint(s, paint)
    color.multiply(occlusion, ao)
    image = color.to_image(iid, os.path.join(textures, f'{iid}.png'))
    material = preview.make_material(iid, image, cutout=cutout)
    bake.add_normal_map(material, normal)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    bpy.data.materials.remove(work)

    # Jogo
    grip = tuple(grip) if grip is not None else tuple(float(x) for x in (lo + hi) / 2)
    export.write_json(
        os.path.join(ROOT, 'frontend', 'src', 'data', 'item-art', f'{iid}.json'),
        {'generatedBy': f'tools/blender/build-item-{iid}.py',
         'size': [round(float(x), 4) for x in size],
         'center': [round(float(x), 4) for x in (lo + hi) / 2],
         'grip': [round(float(x), 4) for x in grip],
         'triangles': tris},
    )
    export.save_blend(os.path.join(ROOT, 'assets-src', 'items', f'{iid}.blend'))
    glb = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', 'items', f'{iid}.glb'),
                            [obj], tangents=True, webp=88)

    # Luz própria (a da prévia é cinza e chapada demais para um ícone pequeno)
    for o in list(scene.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o)
    _lights()
    scene.view_settings.view_transform = 'Standard'
    cam = scene.camera
    base = obj.matrix_world.copy()

    with tempfile.TemporaryDirectory() as tmp:
        # Ícone: transparente, renderizado grande e reduzido (bordas limpas), com contorno
        ic = dict(az=30, el=35, rot=(0, 0, 0))
        ic.update(icon or {})
        obj.matrix_world = _rotation(ic['rot']) @ base
        scene.render.film_transparent = True
        center, fit = _fit(obj, cam, ic['az'], ic['el'], margin=1.08)
        _look(cam, ic['az'], ic['el'], center, fit)
        big = _render(os.path.join(tmp, 'icon.png'), (ICON_PX * 4, ICON_PX * 4))
        small = _outline(_downscale(big, 4))
        _save_png(os.path.join(ROOT, 'frontend', 'public', 'assets', 'icons', 'items', f'{iid}.png'), small)
        obj.matrix_world = base

        # Prévia: vistas em fundo cinza e o ícone ampliado (pixel a pixel) no fim
        scene.render.film_transparent = False
        tiles = []
        for az, el in views or ((30, 30), (120, 15), (-90, 0), (0, 85)):
            center, fit = _fit(obj, cam, az, el, margin=1.2)
            _look(cam, az, el, center, fit)
            tiles.append(_render(os.path.join(tmp, f'v{len(tiles)}.png'), (384, 384)))
        up = np.repeat(np.repeat(small, 3, axis=0), 3, axis=1)
        pad = np.full((384, 384, 4), (0.86, 0.80, 0.66, 1.0), dtype=np.float32)   # papel do inventário
        o = (384 - up.shape[0]) // 2
        a = up[..., 3:4]
        pad[o:o + up.shape[0], o:o + up.shape[1], :3] = up[..., :3] * a + pad[o:o + up.shape[0], o:o + up.shape[1], :3] * (1 - a)
        tiles.append(pad)
        sheet = np.concatenate(tiles, axis=1)
        _save_png(os.path.join(ROOT, 'docs', 'previews', f'item-{iid}.png'), sheet, alpha=False)

    print(f'ITEM_OK {iid} triangulos={tris} tamanho={size[0]:.3f}x{size[1]:.3f}x{size[2]:.3f} m glb={glb / 1024:.0f} KB')
