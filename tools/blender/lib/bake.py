"""
Mapas assados para personagens detalhados.

O normal map não passa pelo Cycles: como cada peça é uma superfície paramétrica (lib/surface.py),
a normal da versão cheia é calculada texel a texel e escrita no espaço tangente da malha do jogo.
O resultado é o mesmo de um bake da malha alta para a baixa, sem os erros de raio entre camadas.
"""
import bpy
import numpy as np

from .mesh import UV_PAD


def texel_grid(rect, size):
    """
    Texels de um retângulo do atlas: (fatia de linhas, fatia de colunas, U, V), com U e V nas
    coordenadas da superfície (0 a 1 dentro da margem; um pouco além disso na margem).
    """
    x0, y0 = int(round(rect[0] * size)), int(round(rect[1] * size))
    x1, y1 = int(round(rect[2] * size)), int(round(rect[3] * size))
    u = ((np.arange(x0, x1) + 0.5) / size - rect[0] - UV_PAD) / (rect[2] - rect[0] - 2 * UV_PAD)
    v = ((np.arange(y0, y1) + 0.5) / size - rect[1] - UV_PAD) / (rect[3] - rect[1] - 2 * UV_PAD)
    U, V = np.meshgrid(u, v)
    return slice(y0, y1), slice(x0, x1), U, V


BAND = 512   # linhas de texel por faixa nos bakes em numpy


def bands(n):
    """Faixas [a, b) de até BAND linhas cobrindo 0..n."""
    return [(a, min(a + BAND, n)) for a in range(0, n, BAND)]


def _rgba(px, alpha):
    """Pixels para o Blender (float32, RGBA), sem montar uma cópia inteira em float64."""
    size = px.shape[0]
    out = np.empty((size, size, 4), dtype=np.float32)
    out[..., :3] = np.clip(px, 0, 1)
    out[..., 3] = 1.0 if alpha is None else alpha
    return out


class NormalCanvas:
    """Atlas de normais em espaço tangente (convenção do glTF: verde aponta para +v)."""

    def __init__(self, size):
        self.size = size
        self.px = np.empty((size, size, 3), dtype=np.float64)
        self.px[:] = (0.5, 0.5, 1.0)

    def bake(self, surface):
        rows, cols, U, V = texel_grid(surface.rect, self.size)
        block = self.px[rows, cols]
        # Em faixas de linhas, para o atlas grande (8192 px) caber na memória. Cada faixa leva uma
        # linha a mais de cada lado: o gradiente da borda sai igual ao da peça inteira
        for a, b in bands(U.shape[0]):
            lo, hi = max(a - 1, 0), min(b + 1, U.shape[0])
            tile = surface.normal_tile(U[lo:hi], V[lo:hi])
            block[a:b] = tile[a - lo:a - lo + (b - a)] * 0.5 + 0.5
        self.px[rows, cols] = block

    def to_image(self, name, path):
        img = bpy.data.images.new(name, self.size, self.size, alpha=False, is_data=True)
        img.pixels.foreach_set(_rgba(self.px, None).ravel())
        img.filepath_raw = path
        img.file_format = 'PNG'
        img.save()
        return img


def add_normal_map(material, image, strength=1.0):
    """Liga o normal map ao material (o exportador de glTF leva junto)."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Linear'
    normal = nodes.new('ShaderNodeNormalMap')
    normal.inputs['Strength'].default_value = strength
    links.new(tex.outputs['Color'], normal.inputs['Color'])
    links.new(normal.outputs['Normal'], bsdf.inputs['Normal'])


class ColorCanvas:
    """
    Atlas de cor para superfícies paramétricas. A pintura de cada peça recebe (U, V, P), com P = pontos
    da superfície lisa, e o relevo da peça já entra como luz pintada: cristas mais claras, vales escuros.
    Uma pintura pode devolver (cor, alfa) para recortar a peça (cabelo, pano rasgado); o atlas então
    ganha canal alfa.
    """

    def __init__(self, size, fill=(0.1, 0.1, 0.1)):
        self.size = size
        self.px = np.empty((size, size, 3), dtype=np.float64)
        self.px[:] = fill
        self.alpha = None

    def paint(self, surface, fn, relief=1.0):
        rows, cols, U, V = texel_grid(surface.rect, self.size)
        # Em faixas de linhas (a pintura é texel a texel), para o atlas grande caber na memória; a
        # média do relevo é a da peça inteira, somada numa primeira passada
        mean = 0.0
        if surface.disp:
            total = 0.0
            for a, b in bands(U.shape[0]):
                P, _ = surface.base(U[a:b], V[a:b])
                total += float(np.sum(surface.disp(U[a:b], V[a:b], P)))
            mean = total / U.size
        block = self.px[rows, cols]
        alpha_block = None
        for a, b in bands(U.shape[0]):
            Ub, Vb = U[a:b], V[a:b]
            P, _ = surface.base(Ub, Vb)
            out = fn(Ub, Vb, P)
            if isinstance(out, tuple):
                out, alpha = out
                if self.alpha is None:
                    self.alpha = np.ones((self.size, self.size))
                if alpha_block is None:
                    alpha_block = self.alpha[rows, cols]
                alpha_block[a:b] = np.clip(alpha, 0, 1)
            col = np.asarray(out, dtype=np.float64)
            tone = np.zeros(Ub.shape)
            if surface.micro:
                tone = tone + 36.0 * surface.micro(Ub, Vb, P)
            if surface.disp:
                tone = tone + 12.0 * (surface.disp(Ub, Vb, P) - mean)
            block[a:b] = col * np.clip(1.0 + relief * tone, 0.68, 1.25)[..., None]
        self.px[rows, cols] = block
        if alpha_block is not None:
            self.alpha[rows, cols] = alpha_block

    def multiply(self, ao, strength=0.8, floor=0.4):
        """Aplica a oclusão (imagem quadrada, de qualquer tamanho) por cima da cor. `floor`: a oclusão
        mais forte admitida, para o contato entre peças não virar mancha preta."""
        k = self.size // ao.shape[0]
        ao = np.repeat(np.repeat(ao, k, axis=0), k, axis=1)
        ao = np.where(ao > 1.5, 1.0, np.maximum(ao, floor))    # > 1,5: texel que o bake não alcançou (ver bake_ao)
        for _ in range(2):                  # suaviza o ruído do bake
            ao = (ao + np.roll(ao, 1, 0) + np.roll(ao, -1, 0) + np.roll(ao, 1, 1) + np.roll(ao, -1, 1)) / 5.0
        self.px *= (1.0 - strength + strength * ao)[..., None]

    def to_image(self, name, path):
        img = bpy.data.images.new(name, self.size, self.size, alpha=self.alpha is not None)
        img.pixels.foreach_set(_rgba(self.px, self.alpha).ravel())
        img.filepath_raw = path
        img.file_format = 'PNG'
        img.save()
        return img


def bake_ao(obj, size, skip_faces=(), samples=96, distance=0.12, margin=6):
    """
    Oclusão de ambiente da própria malha (sombra entre as camadas de roupa), assada no Cycles.
    `skip_faces`: faces que dividem o UV com outras (o lado espelhado) e não devem escrever no mapa.
    Devolve a oclusão como matriz (size, size), de 0 a 1.
    """
    scene = bpy.context.scene
    engine = scene.render.engine
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.world.light_settings.distance = distance

    mesh = obj.data
    main_name = mesh.uv_layers.active.name
    layer = mesh.uv_layers.new(name='bake')
    for fi in skip_faces:
        for li in mesh.polygons[fi].loop_indices:
            layer.data[li].uv = (0.0, 0.0)
    mesh.uv_layers.active = layer

    # Imagem em ponto flutuante, preenchida com 2: o que o bake não tocar fica marcado, sem se
    # confundir com oclusão total (0)
    image = bpy.data.images.new('ao-bake', size, size, alpha=False, is_data=True, float_buffer=True)
    image.pixels.foreach_set(np.full(size * size * 4, 2.0, dtype=np.float32))
    material = mesh.materials[0]
    nodes = material.node_tree.nodes
    node = nodes.new('ShaderNodeTexImage')
    node.image = image
    nodes.active = node

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='AO', margin=margin, use_clear=False)

    px = np.empty(size * size * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    ao = px.reshape(size, size, 4)[..., 0].astype(np.float64)

    nodes.remove(node)
    bpy.data.images.remove(image)
    mesh.uv_layers.remove(mesh.uv_layers['bake'])
    mesh.uv_layers.active = mesh.uv_layers[main_name]
    scene.render.engine = engine
    return ao
