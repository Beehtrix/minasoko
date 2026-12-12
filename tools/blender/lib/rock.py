"""
Kit das pedras: todo `build-rock-<tipo>.py` monta as variações com `Rock` e termina em `finish`,
para que os tipos saiam com o mesmo contrato e a mesma prévia.

Contrato de uma pedra (o jogo depende dele, ver frontend/src/world/rocks.ts):
  - um arquivo `rock-<tipo>.glb` com três objetos, `<tipo>_a`, `<tipo>_b` e `<tipo>_c`;
  - um material só, `rock-<tipo>`, com a textura (pequena) dentro do .glb;
  - a pedra assenta na origem, com uma parte enterrada (o chão do jogo é irregular); y = cima;
  - a colisão não vai no .glb: `frontend/src/data/rock-<tipo>.json` leva, por variação, a altura, o
    raio e os pontos de cada bloco da pedra. O jogo faz um sólido convexo de cada bloco.

Uma pedra é feita de um ou mais blocos: uma esfera de poucos lados, amassada com ruído, cortada
por planos (as faces lascadas) e achatada. Nas laterais a textura dá a volta na pedra (u) e sobe com
a altura (v): por isso o musgo fica em cima e a umidade embaixo, pintados na própria textura. As
faces viradas para cima usam a faixa de cima da textura, projetada de cima.

Versão detalhada: a malha do jogo não é mais o bloco cru. Cada triângulo dele se divide em quatro
(`detail` vezes) e a pedra ganha, na malha, os degraus das camadas (estratos inclinados), lascas
nas quinas e calombos miúdos; o relevo fino (veios, rachaduras, grão, líquen) vai num normal map
de 256 px tirado da própria pintura. A colisão continua a do bloco cru: o detalhe só entra na pedra
(no máximo ~1 cm para fora), e a altura e o raio do .json são os da malha detalhada.
"""
import fcntl
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector
from mathutils import noise as mnoise

from . import bake, export, preview
from .architecture import _scale_figure
from .mesh import MeshBuilder, in_rect, to_bl
from .textures import Canvas, fbm2, mix, smoothstep, srgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

SHARP = math.radians(38)  # duas faces com mais que isto entre si formam uma quina viva
SIDE_V = 0.66  # a textura até aqui é a lateral da pedra (v = altura); daí para cima, o topo visto de cima
TOP_V = 0.69


def icosphere(level=1):
    """Esfera de raio 1 feita de triângulos iguais: 20 no nível 0, 80 no nível 1."""
    t = (1 + math.sqrt(5)) / 2
    verts = [Vector(v).normalized() for v in (
        (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
        (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
    )]
    faces = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
        (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
        (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]
    for _ in range(level):
        middle = {}

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in middle:
                verts.append(((verts[a] + verts[b]) / 2).normalized())
                middle[key] = len(verts) - 1
            return middle[key]

        split = []
        for a, b, c in faces:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            split += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        faces = split
    return verts, faces


class Rock:
    """Uma variação de pedra: a malha e os blocos da colisão."""

    def __init__(self, seed, wraps=2, detail=1):
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.wraps = wraps  # quantas vezes a textura dá a volta na pedra
        self.detail = detail  # quantas vezes cada triângulo do bloco se divide em quatro
        self.blobs = []     # (pontos, faces) de cada bloco cru, no espaço do jogo: a colisão
        self.sizes = []     # meio-tamanho e laje de cada bloco, para o detalhe
        self._fine = None

    def blob(self, size, center=(0, 0, 0), level=1, rough=0.16, lumps=3, cuts=5, sink=0.22, flat_top=None, turn=None):
        """
        Um bloco.
          size      meio-tamanho (x, y, z) antes dos cortes, em metros
          center    onde o bloco assenta: (x, altura da base acima do chão, z)
          rough     quanto cada vértice sai do lugar (fração do raio)
          lumps     calombos largos
          cuts      planos que lascam a pedra
          sink      fração da altura que fica abaixo de `center.y` (enterrada)
          flat_top  corta o topo reto nesta fração da altura (0 a 1): uma laje onde dá para subir
          turn      giro em torno do eixo vertical (rad); sem isto, sorteado
        """
        rng = self.rng
        dirs, faces = icosphere(level)
        lobes = [(_random_dir(rng), rng.uniform(-0.22, 0.3)) for _ in range(lumps)]
        planes = []
        for _ in range(cuts):
            n = _random_dir(rng)
            n.y = abs(n.y) * 0.8 - 0.15  # mais cortes de lado e de cima que por baixo
            planes.append((n.normalized(), rng.uniform(0.68, 0.9)))
        points = []
        for d in dirs:
            r = 1 + rng.uniform(-rough, rough) + sum(a * max(0.0, d.dot(n)) ** 2 for n, a in lobes)
            p = d * r
            for n, dist in planes:
                over = p.dot(n) - dist
                if over > 0:
                    p = p - n * over
            points.append(p)
        if flat_top is not None:
            top = -1 + 2 * flat_top
            points = [Vector((p.x, min(p.y, top), p.z)) for p in points]
        angle = rng.uniform(0, 2 * math.pi) if turn is None else turn
        co, si = math.cos(angle), math.sin(angle)
        low = min(p.y for p in points)
        high = max(p.y for p in points)
        placed = []
        for p in points:
            x, z = p.x * size[0], p.z * size[2]
            y = (p.y - low) / (high - low) * 2 * size[1] * (1 - sink) - 2 * size[1] * sink * (1 - (p.y - low) / (high - low))
            placed.append(Vector((center[0] + x * co - z * si, center[1] + y, center[2] + x * si + z * co)))
        self.blobs.append((placed, faces))
        self.sizes.append((size, flat_top))
        self._fine = None
        return self

    @property
    def triangles(self):
        return sum(len(f) for _, f, _ in self.fine())

    def fine(self):
        """Blocos detalhados: (pontos, faces, face do bloco cru de onde cada uma saiu)."""
        if self._fine is None:
            self._fine = []
            for i, ((points, faces), (size, flat_top)) in enumerate(zip(self.blobs, self.sizes)):
                pts, fs, parent = _subdivide(points, faces, self.detail)
                rng = np.random.default_rng(self.seed * 31 + i)   # à parte: o bloco cru não muda
                self._fine.append((_carve(pts, points, size, flat_top, rng), fs, parent))
        return self._fine

    def measure(self):
        pts = [p for points, _, _ in self.fine() for p in points]
        return dict(
            height=max(p.y for p in pts),
            below=-min(p.y for p in pts),
            radius=max(math.hypot(p.x, p.z) for p in pts),
        )

    def hulls(self):
        """Pontos de cada bloco, em (x, y, z, ...), arredondados: a colisão do jogo."""
        return [[round(c, 3) for p in points for c in p] for points, _ in self.blobs]

    def to_mesh(self):
        """
        Malha com quinas vivas onde as faces se dobram e luz suave no resto. Cada face leva os seus
        próprios vértices, com a normal média das vizinhas que estão quase no mesmo plano. O topo
        (projetado de cima) e a lateral são decididos pela face do bloco cru, para o detalhe não
        retalhar o mapeamento.
        """
        mb = MeshBuilder()
        shared = {}
        size = self.measure()
        low, high = -size['below'], size['height']
        every = [p for points, _, _ in self.fine() for p in points]
        span = max(max(p.z for p in every) - min(p.z for p in every), 1e-6)
        back = min(p.z for p in every)
        for (raw, raw_faces), (points, faces, parent) in zip(self.blobs, self.fine()):
            middle = sum(raw, Vector()) / len(raw)
            raw_n = [(raw[b] - raw[a]).cross(raw[c] - raw[a]) for a, b, c in raw_faces]
            raw_flip = [n.dot(sum((raw[v] for v in f), Vector()) / 3 - middle) < 0 for n, f in zip(raw_n, raw_faces)]
            raw_top = [n.length > 1e-9 and (-n if fl else n).normalized().y > 0.72 for n, fl in zip(raw_n, raw_flip)]
            normals = [(points[b] - points[a]).cross(points[c] - points[a]) for a, b, c in faces]
            around = {}
            for fi, f in enumerate(faces):
                for v in f:
                    around.setdefault(v, []).append(fi)
            # Normal de vértice única (o .glb junta os vértices iguais); onde a face foge dela, quina viva
            vnorm = {v: sum((normals[o].normalized() * min(normals[o].length, 1e-2) for o in fs_ if normals[o].length > 1e-12), Vector())
                     for v, fs_ in around.items()}
            for fi, f in enumerate(faces):
                if normals[fi].length < 1e-12:
                    continue  # face esmagada por um corte
                flip = raw_flip[parent[fi]]
                order = tuple(reversed(f)) if flip else f
                unit = normals[fi].normalized()
                ns = []
                for v in order:
                    n = vnorm[v] if vnorm[v].length > 1e-12 and unit.angle(vnorm[v]) < SHARP * 0.55 else unit
                    ns.append(-n if flip else n)
                pts = [points[v] for v in order]
                if raw_top[parent[fi]]:
                    # visto de cima: a faixa do topo cobre a pedra inteira de trás para a frente
                    k = (1 - TOP_V) / span
                    uvs = [(p.x * k, TOP_V + 0.02 + (1 - TOP_V - 0.04) * (p.z - back) / span) for p in pts]
                else:
                    uvs = self._uvs(pts, low, high)
                _shared_face(mb, shared, pts, uvs, ns)
        return mb

    def _uvs(self, pts, low, high):
        """u dá a volta na pedra (sem emenda dentro da face); v sobe com a altura."""
        center = sum(pts, Vector()) / len(pts)
        ref = math.atan2(center.z, center.x)
        uvs = []
        for p in pts:
            a = math.atan2(p.z, p.x) if math.hypot(p.x, p.z) > 0.02 else ref
            a = ref + math.atan2(math.sin(a - ref), math.cos(a - ref))
            v = (p.y - low) / max(high - low, 1e-6)
            uvs.append((a / (2 * math.pi) * self.wraps, (0.04 + 0.92 * v) * SIDE_V))
        return uvs


def _shared_face(mb, shared, pts, uvs, normals):
    """Como `MeshBuilder.add_face`, mas reaproveita o vértice de mesma posição e mesma normal: o .glb
    fica com um vértice por canto liso, não um por face."""
    idx = []
    for p, n in zip(pts, normals):
        n = n.normalized()
        key = (round(p.x, 5), round(p.y, 5), round(p.z, 5), round(n.x, 3), round(n.y, 3), round(n.z, 3))
        if key not in shared:
            shared[key] = len(mb.verts)
            mb.normals[len(mb.verts)] = n
            mb.verts.append(Vector(p))
            mb.weights.append({})
        idx.append(shared[key])
    mb.faces.append(tuple(idx))
    mb.uvs.append([in_rect((0, 0, 1, 1), u, v) for u, v in uvs])
    mb.smooth.append(True)


def _subdivide(points, faces, levels):
    """Cada triângulo vira quatro, `levels` vezes, sem mexer na forma. Devolve também a face de origem."""
    pts = list(points)
    parent = list(range(len(faces)))
    for _ in range(levels):
        middle = {}

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in middle:
                pts.append((pts[a] + pts[b]) / 2)
                middle[key] = len(pts) - 1
            return middle[key]

        split, origin = [], []
        for (a, b, c), o in zip(faces, parent):
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            split += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            origin += [o] * 4
        faces, parent = split, origin
    return pts, faces, parent


def _smooth01(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _carve(pts, raw, size, flat_top, rng):
    """
    O detalhe grande na malha: degraus de estratos inclinados, calombos miúdos e lascas nas quinas.
    Quase tudo para dentro do bloco cru (a colisão), nunca mais que ~1 cm para fora.
    """
    r = (size[0] + size[1] + size[2]) / 3
    center = sum(raw, Vector()) / len(raw)
    axis = Vector((rng.normal() * 0.35, 1.0, rng.normal() * 0.35)).normalized()
    period = r * rng.uniform(0.22, 0.32)
    phase = rng.uniform(0, 1)
    seed = Vector(rng.uniform(-50, 50, 3))
    top = max(p.y for p in raw)
    freq = 2.4 / r
    out = []
    for p in pts:
        d = p - center
        dn = d.normalized() if d.length > 1e-9 else Vector((0, 1, 0))
        t = p.dot(axis) / period + phase
        groove = _smooth01(0.55, 0.96, t - math.floor(t))
        q = p * freq + seed
        bumps = mnoise.noise(q) + 0.5 * mnoise.noise(q * 2.1) + 0.25 * mnoise.noise(q * 4.3)
        h = -0.030 * r * groove + 0.012 * r * bumps - 0.006 * r
        if flat_top is not None and dn.y > 0.75 and p.y > top - 0.02:
            h *= 0.3   # a laje de subir fica quase lisa
        if dn.y > 0.6:
            h = max(h, -0.006)   # no alto a pedra fica rente à colisão: a Nagi não flutua em cima dela
        out.append(p + dn * min(h, 0.01))
    # lascas: planos que cortam as quinas mais salientes
    for _ in range(28):
        n = Vector(rng.normal(size=3)).normalized()
        n.y = abs(n.y) * 0.7 - 0.1
        n.normalize()
        if n.y > 0.45:
            continue   # nada de lasca no topo
        reach = max((p - center).dot(n) for p in out)
        cut = reach - r * rng.uniform(0.03, 0.11) * (1 - 0.85 * max(0.0, n.y))   # o topo (onde se pisa) quase não perde altura
        out = [p - n * ((p - center).dot(n) - cut) if (p - center).dot(n) > cut else p for p in out]
    return out


def _random_dir(rng):
    v = Vector(rng.normal(size=3))
    return v.normalized()


def paint(name, path, size=256, dark='#55554f', light='#8c8a80', vein='#2e2f33', lichen='#a8a898', moss='#55603a',
          moss_amount=0.7, moss_from=0.55, damp='#3c3a33', damp_to=0.24, seed=0, relief=1.0):
    """
    Textura de pedra, que repete em u. Faixa de baixo (lateral, v = altura): úmida e escura junto ao
    chão, pedra com veios, rachaduras e líquen, musgo chegando ao topo. Faixa de cima: o topo da
    pedra visto de cima, tomado pelo musgo.

    Junto com a cor sai a altura de cada texel (rachaduras fundas, veios e camadas em degrau, grão,
    líquen e musgo por cima), que vira o normal map `<nome>-normal.png`. Devolve (cor, normal).
    """
    stone, moss_c = (srgb(dark), srgb(light)), srgb(moss)
    s = size
    split = int(round((SIDE_V + 0.015) * s))

    def base(tile):
        layers = tile(3, 3, 4, 1)
        col = mix(stone[0], stone[1], smoothstep(-0.45, 0.45, layers))
        # camadas inclinadas, mais claras, com degrau na borda
        band = tile(2, 7, 3, 5)
        col = mix(col, stone[1] * 1.08, smoothstep(0.2, 0.55, band) * 0.3)
        # poucas rachaduras, finas, compridas e quebradas, e uma rede de fissuras miúdas
        crack = np.abs(tile(2, 3, 3, 9) + 0.12 * tile(7, 7, 2, 10))
        fine = np.abs(tile(9, 9, 2, 11) + 0.4 * tile(19, 19, 1, 12))
        deep = (1 - smoothstep(0.004, 0.018, crack)) * smoothstep(-0.05, 0.25, tile(2, 2, 2, 15))   # só em parte da pedra
        hair = (1 - smoothstep(0.0, 0.03, fine)) * 0.5
        col = mix(col, srgb(vein), deep * 0.45 + hair * 0.15)
        # grão do granito: pintas escuras e claras
        speck = tile(40, 40, 1, 14)
        col = mix(col, srgb(vein), smoothstep(0.35, 0.6, speck) * 0.35)
        col = mix(col, stone[1] * 1.2, smoothstep(0.35, 0.6, -speck) * 0.25)
        # manchas de líquen, um pouco em relevo
        spots = smoothstep(0.4, 0.6, tile(8, 8, 2, 13))
        col = mix(col, srgb(lichen), spots * 0.45)
        height = 0.35 * layers + 0.25 * smoothstep(0.2, 0.55, band) - 1.2 * deep - 0.5 * hair + 0.15 * spots + 0.12 * speck
        return col, height

    def grain(shape, k):
        return np.random.default_rng(seed + k).random(shape) - 0.5

    def side(U, V):
        def tile(fx, fy, octaves, k):
            return fbm2(U * fx, V * fy, octaves, (fx, None), seed + k)

        col, height = base(tile)
        wobble = tile(6, 3, 3, 17)
        col = mix(col, srgb(damp), (1 - smoothstep(damp_to * 0.3, damp_to, V + wobble * 0.08)) * 0.8)
        patchy = smoothstep(-0.3, 0.25, tile(6, 5, 3, 21))
        moss = smoothstep(moss_from, moss_from + 0.25, V + wobble * 0.25) * patchy * moss_amount
        col = mix(col, moss_c, moss)
        col = col * (0.8 + 0.26 * V)[..., None]  # mais luz em cima, sombra junto ao chão
        g = grain(U.shape, 3)
        return col + g[..., None] * 0.045, height + 0.35 * moss * (1 + tile(24, 24, 2, 23)) + 0.25 * g

    def top(U, V):
        def tile(fx, fy, octaves, k):
            return fbm2(U * fx, V * fy, octaves, (fx, None), seed + 40 + k)

        col, height = base(tile)
        col = col * 1.06
        patchy = smoothstep(-0.35, 0.15, tile(5, 2, 3, 21))
        col = mix(col, moss_c, patchy * min(1.0, moss_amount * 1.25))
        tufts = smoothstep(0.2, 0.6, tile(12, 5, 2, 25)) * patchy * moss_amount
        col = mix(col, moss_c * 1.3, tufts * 0.6)
        g = grain(U.shape, 4)
        moss = patchy * min(1.0, moss_amount * 1.25)
        return col + g[..., None] * 0.045, height * (1 - 0.6 * moss) + 0.4 * moss + 0.5 * tufts + 0.25 * g

    u = (np.arange(s) + 0.5) / s
    v_side = (np.arange(split) + 0.5) / split
    v_top = (np.arange(s - split) + 0.5) / (s - split)
    col_s, h_s = side(*np.meshgrid(u, v_side))
    col_t, h_t = top(*np.meshgrid(u, v_top))
    color = np.concatenate([col_s, col_t], axis=0)
    height = np.concatenate([h_s, h_t], axis=0)

    canvas = Canvas(s)
    canvas.px[:] = np.clip(color, 0, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image = canvas.to_image(name, path)

    # Normal map: a altura em metros de texel (escala ajustada à mão), u repete, v não
    k = 0.9 * relief
    du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dv = np.gradient(height, axis=0)
    n = np.stack([-du * k, -dv * k, np.ones_like(height)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    normal = bpy.data.images.new(f'{name}-normal', s, s, alpha=False, is_data=True)
    normal.pixels.foreach_set(np.concatenate([n * 0.5 + 0.5, np.ones((s, s, 1))], axis=2).astype(np.float32).ravel())
    normal.filepath_raw = path.replace('.png', '-normal.png')
    normal.file_format = 'PNG'
    normal.save()
    return image, normal


def finish(kind, variants, image, budget, height, solid=True, spacing=None, frame=None):
    """
    Fecha um tipo de pedra. `variants`: dict nome ('a', 'b', 'c') -> Rock; `image`: a textura já
    salva em assets-src/textures/rock-<tipo>.png; `height`: faixa de altura esperada (m);
    `solid`: se a pedra bloqueia a Nagi (os blocos vão para o .json); `frame`: metros enquadrados
    na prévia.
    Gera:  assets-src/rock-<tipo>.blend · frontend/public/assets/models/rock-<tipo>.glb ·
           frontend/src/data/rock-<tipo>.json · docs/previews/rock-<tipo>.png (as variações lado a
           lado, de dois ângulos, com um boneco de 1,60 m para escala).
    """
    name = f'rock-{kind}'
    tag = name.upper().replace('-', '_')
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
    image, normal = image if isinstance(image, tuple) else (image, None)
    material = preview.make_material(name, image)
    if normal is not None:
        bake.add_normal_map(material, normal)

    sizes = {key: rock.measure() for key, rock in variants.items()}
    widest = max(s['radius'] for s in sizes.values())
    spacing = spacing or widest * 2 + 0.6
    objects, meshes = [], {}
    for i, (key, rock) in enumerate(variants.items()):
        meshes[key] = rock.to_mesh()
        obj = meshes[key].to_object(f'{kind}_{key}', material)
        obj.location.x = (i - (len(variants) - 1) / 2) * spacing  # lado a lado só no .blend
        objects.append(obj)

    export.save_blend(os.path.join(ROOT, 'assets-src', f'{name}.blend'))
    size = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', f'{name}.glb'), objects,
                             tangents=normal is not None, webp=88)
    export.write_json(
        os.path.join(ROOT, 'frontend', 'src', 'data', f'{name}.json'),
        {key: dict(height=round(sizes[key]['height'], 3), radius=round(sizes[key]['radius'], 3),
                   hulls=rock.hulls() if solid else []) for key, rock in variants.items()},
    )

    tall = max(s['height'] for s in sizes.values())
    wide = frame or spacing * len(variants) + 1.4
    preview.setup_scene(height=tall)
    figure = _scale_figure(preview.flat_material('scale-figure', (0.1, 0.75, 0.9)))
    figure.location = to_bl((-spacing * len(variants) / 2 - 0.15, 0, 0))
    ground = bpy.data.objects.new('preview-ground', bpy.data.meshes.new('preview-ground'))
    ground.data.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    ground.data.materials.append(preview.flat_material('preview-ground', (0.2, 0.26, 0.13)))
    bpy.context.scene.collection.objects.link(ground)
    res = (1100, int(1100 * min(0.75, max(0.3, (tall + 0.6) / wide + 0.12))))
    png = os.path.join(ROOT, 'docs', 'previews', f'{name}.png')
    os.makedirs(os.path.dirname(png), exist_ok=True)
    look = (-0.3, 0, min(tall, 1.7) * 0.42)
    # Um render de cada vez na máquina, mesmo com vários Blenders rodando em paralelo
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview.render_grid(png, [dict(az=18, el=14, center=look, size=wide), dict(az=205, el=32, center=look, size=wide)], cols=1, res=res)

    lo, hi = height
    for key, rock in variants.items():
        s = sizes[key]
        triangles = meshes[key].triangles
        print(f'{tag} variacao={key} triangulos={triangles} altura={s["height"]:.2f} raio={s["radius"]:.2f} '
              f'enterrado={s["below"]:.2f} m blocos={len(rock.blobs)}')
        if triangles > budget:
            print(f'{tag} AVISO variacao={key} passou do orcamento: {triangles} > {budget} triangulos')
        if not lo <= s['height'] <= hi:
            print(f'{tag} AVISO variacao={key} altura fora da faixa do tipo ({lo} a {hi} m): {s["height"]:.2f} m')
        if s['below'] < 0.03:
            print(f'{tag} AVISO variacao={key} a pedra precisa de uma parte enterrada (desce {s["below"]:.2f} m)')
    w, h = image.size
    print(f'{tag}_OK variacoes={len(variants)} glb={size / 1024:.0f} KB textura={w}x{h}px previa=docs/previews/{name}.png')
