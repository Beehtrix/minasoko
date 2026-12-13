"""
Retratos em busto para a caixa de diálogo: o modelo do jogo (o .blend já pronto), posado e com a cara
mudada em tempo de execução, renderizado com fundo transparente e contorno de nanquim.

A cara muda sem tocar na malha: um remendo de textura cobre a região dos olhos no atlas de cor e no
de normais (um nó de imagem por cima do original, só ali). No remendo:
  - a pele em volta é deformada (sobrancelhas sobem, descem e se juntam; a pálpebra que fecha é a pele
    de cima esticada por cima do olho, a que abre é a pele recolhida);
  - o olho aberto (branco, íris, pupila, brilho, cílios) é repintado dentro das novas pálpebras, com a
    mesma receita das pinturas dos scripts de modelo (paint_head).
Tudo é medido no espaço da pintura: U (a volta da cabeça, 0,5 = frente) e y (altura no jogo), e,
perto de cada olho, em unidades do olho: a (para fora, ±1 nos cantos) e b (para cima, ±1 na borda).

O resto da expressão é pose: ossos no espaço do jogo (lib/rig.py: x baixa a cabeça / leva o braço
para trás, y vira para o lado esquerdo dele, z inclina).
"""
import math
import os
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from . import rig
from .mesh import UV_PAD
from .textures import smoothstep

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
INK = (0.09, 0.07, 0.06)


def lin(hex_color):
    """Cor de luz (linear) a partir do hexadecimal sRGB."""
    h = hex_color.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def enc(hex_color):
    """Cor de pintura (como fica gravada no atlas: sRGB de 0 a 1)."""
    h = hex_color.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------- cena ----------
def open_character(blend):
    """Abre o .blend e devolve (esqueleto, malha). Tira câmeras e luzes da prévia do modelo."""
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    arm = next(o for o in scene.objects if o.type == 'ARMATURE')
    meshes = [o for o in scene.objects if o.type == 'MESH' and o.parent == arm]
    if not meshes:
        raise RuntimeError(f'{blend}: nenhuma malha presa ao esqueleto {arm.name}')
    for o in list(scene.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o)
    return arm, max(meshes, key=lambda o: len(o.data.vertices))


def use_gpu(scene):
    """Cycles na GPU (Metal) quando houver; senão, CPU."""
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP'):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            devices = [d for d in prefs.devices if d.type == kind]
            if devices:
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = 'GPU'
                return kind
    except Exception as err:  # noqa: BLE001
        print('PORTRAIT sem GPU:', err)
    scene.cycles.device = 'CPU'
    return 'CPU'


def setup_render(samples=64):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    # Na CPU por padrão: no Mac, o Metal compilando os kernels travou o modo headless
    print('PORTRAIT dispositivo:', use_gpu(scene) if os.environ.get('PORTRAIT_GPU') else 'CPU')


def stage_lights(hemi=1.5, key=2.1, rim=0.9):
    """
    A luz do palco do inventário (frontend/src/ui/nagi-stage.ts), em coordenadas da câmera: céu
    quente e chão escuro (hemisfério #f4e4c8 / #5b4a3c), key quente #ffe0b0 de frente, de cima e da
    direita da imagem, e contraluz frio #9fb4d8 de trás e da esquerda.
    """
    scene = bpy.context.scene
    world = bpy.data.worlds.new('portrait-world')
    if hasattr(world, 'use_nodes'):
        world.use_nodes = True
    nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == 'BACKGROUND'), None) or nt.nodes.new('ShaderNodeBackground')
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_WORLD'), None) or nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = -1.0
    ramp.inputs['From Max'].default_value = 1.0
    mixc = nt.nodes.new('ShaderNodeMix')
    mixc.data_type = 'RGBA'
    mixc.inputs[6].default_value = (*lin('#5b4a3c'), 1)
    mixc.inputs[7].default_value = (*lin('#f4e4c8'), 1)
    nt.links.new(coord.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Value'])
    nt.links.new(ramp.outputs['Result'], mixc.inputs['Factor'])
    nt.links.new(mixc.outputs[2], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = hemi / math.pi
    scene.world = world

    def sun(name, color, energy, direction):
        light = bpy.data.lights.new(name, 'SUN')
        light.energy = energy
        light.color = lin(color)
        light.angle = math.radians(4)
        obj = bpy.data.objects.new(name, light)
        obj.rotation_euler = (-Vector(direction)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(obj)

    # jogo (x, y, z) -> Blender (x, -z, y); no palco a câmera fica em +z do jogo
    sun('portrait-key', '#ffe0b0', key, (2.2, -3.4, 4.0))
    sun('portrait-rim', '#9fb4d8', rim, (-3.0, 2.5, 2.5))


def camera(bottom, top, x=0.0, lens=85.0, aspect=(3, 4), above=0.0):
    """
    Câmera de frente (olhando +Y do Blender), enquadrando de `bottom` a `top` (altura no jogo) na
    distância do personagem, com `x` de folga lateral (o personagem vai para -x na imagem) e a
    câmera `above` metros acima do meio, apontada para o meio.
    """
    scene = bpy.context.scene
    data = bpy.data.cameras.new('portrait-camera')
    data.lens = lens
    data.sensor_fit = 'VERTICAL'
    data.sensor_height = 24.0
    height = top - bottom
    dist = (height / 2) / math.tan(math.atan(12.0 / lens))
    mid = (bottom + top) / 2
    cam = bpy.data.objects.new('portrait-camera', data)
    cam.location = (x, -dist, mid + above)
    look = Vector((x, 0.0, mid)) - cam.location
    cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
    data.clip_start = 0.05
    data.clip_end = 50
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = aspect[0] * 400, aspect[1] * 400
    return cam


# ---------- pose ----------
def mirror(rotations):
    """Completa o lado direito a partir do esquerdo (`upperArm_L` -> `upperArm_R`, y e z trocam de sinal)."""
    out = dict(rotations)
    for name, (x, y, z) in rotations.items():
        if name.endswith('_L'):
            out.setdefault(name[:-2] + '_R', (x, -y, -z))
    return out


def set_pose(arm, rotations, turn):
    """Zera o esqueleto, aplica `rotations` (graus, eixos do jogo) e vira o corpo `turn` graus."""
    for bone in arm.pose.bones:
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = (1, 0, 0, 0)
    rig.pose(arm, {k: v for k, v in rotations.items() if k in arm.pose.bones})
    arm.rotation_euler = (0, 0, math.radians(turn))
    bpy.context.view_layer.update()


# ---------- remendo da cara ----------
def _material_images(mesh_obj):
    """(material, nó da cor, nó das normais) da malha."""
    mat = mesh_obj.data.materials[0]
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    color = bsdf.inputs['Base Color'].links[0].from_node
    normal = None
    if bsdf.inputs['Normal'].links:
        nmap = bsdf.inputs['Normal'].links[0].from_node
        if nmap.inputs['Color'].links:
            normal = nmap.inputs['Color'].links[0].from_node
    return mat, color, normal


def _crop(image, x0, y0, x1, y1):
    """Pedaço [y0:y1, x0:x1] do atlas (linhas de baixo para cima, como o Blender guarda)."""
    w, h = image.size
    px = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    out = px.reshape(h, w, 4)[y0:y1, x0:x1].copy()
    del px
    return out


def _bilinear(img, x, y):
    """Amostra `img` (h, w, c) nas coordenadas de pixel (x, y), com centros em inteiros."""
    h, w = img.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    fx = (x - x0)[..., None]
    fy = (y - y0)[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


class Face:
    """
    A região dos olhos de um personagem, pronta para receber expressões (`apply(mood)`).

    `spec` (ver tools/blender/build-portrait.py):
      rect          retângulo da cabeça no atlas (u0, v0, u1, v1)
      eye_u, eye_y  centro de cada olho: U a partir da frente e altura (m)
      ru, ry        meio eixo do olho em U e em altura
      tilt          o canto de fora mais alto (b sobe tilt por unidade de a)
      lids(a)       as pálpebras de sempre: (b de cima, b de baixo) na coordenada inclinada
      rim           o olho só existe dentro de a² + b² < rim (globo em volume, Mogu); None = sem limite
      skin_above    até onde (em b, acima da pálpebra) a pele estica quando ela fecha
      skin_below    idem, abaixo da pálpebra de baixo
      brow          dict(b, slope, a_in, a_out, width) da sobrancelha pintada, ou None
      paint         dict com as cores e medidas do olho (white, iris, pupil, glint, lash...)
      mouth         dict(y, half_u, unit, sigma, open_h) da boca pintada (aldeões), ou nada (máscara, bico)
      crop          (meia largura em U, y de baixo, y de cima) da região do remendo
      eye_px        pixels do remendo por meio olho (o remendo é ampliado até ter isto)
    """

    def __init__(self, mesh_obj, spec):
        self.spec = spec
        self.mesh = mesh_obj
        self.mat, color_node, normal_node = _material_images(mesh_obj)
        self.color_src = color_node.image
        self.normal_src = normal_node.image if normal_node else None
        size = self.color_src.size[0]
        self.size = size
        u0, v0, u1, v1 = spec['rect']
        self.u0, self.v0 = u0 + UV_PAD, v0 + UV_PAD
        self.uw, self.vh = u1 - u0 - 2 * UV_PAD, v1 - v0 - 2 * UV_PAD
        self._fit_rows(spec)

        # Região do atlas (pixels inteiros) e a ampliação do remendo
        du, ylo, yhi = spec['crop']
        vlo, vhi = self.v_of_y(ylo), self.v_of_y(yhi)
        ax0 = int(math.floor((self.u0 + self.uw * (0.5 - du)) * size))
        ax1 = int(math.ceil((self.u0 + self.uw * (0.5 + du)) * size))
        ay0 = int(math.floor((self.v0 + self.vh * min(vlo, vhi)) * size))
        ay1 = int(math.ceil((self.v0 + self.vh * max(vlo, vhi)) * size))
        self.box = (ax0, ay0, ax1, ay1)
        margin = 8
        self.mx0, self.my0 = max(ax0 - margin, 0), max(ay0 - margin, 0)
        self.src_color = _crop(self.color_src, self.mx0, self.my0, min(ax1 + margin, size), min(ay1 + margin, size))
        self.src_normal = (_crop(self.normal_src, self.mx0, self.my0, min(ax1 + margin, size), min(ay1 + margin, size))
                           if self.normal_src else None)
        eye_native = spec['ru'] * self.uw * size
        self.zoom = max(1, int(math.ceil(spec.get('eye_px', 60) / eye_native)))
        pw, ph = (ax1 - ax0) * self.zoom, (ay1 - ay0) * self.zoom

        # Coordenadas de cada texel do remendo: atlas -> (U, y)
        jx = (np.arange(pw) + 0.5) / self.zoom + ax0      # em pixels do atlas (bordas em inteiros)
        jy = (np.arange(ph) + 0.5) / self.zoom + ay0
        U = (jx / size - self.u0) / self.uw
        V = (jy / size - self.v0) / self.vh
        self.U, self.Y = np.meshgrid(U, self.y_of_v(V))
        # Sem ida e volta y -> V (a malha tem trechos onde y quase não muda com V): o deslocamento
        # em y vira deslocamento em V pela inclinação local, suavizada
        dy = np.gradient(self.Y[:, 0], V)
        dy = np.convolve(np.pad(dy, 6, mode='edge'), np.ones(13) / 13, mode='valid')
        dy = np.maximum(np.abs(dy), 0.25 * np.median(np.abs(dy)))
        self.Vg = np.repeat(V[:, None], len(U), axis=1)
        self.dVdy = np.repeat((1 / dy)[:, None], len(U), axis=1)
        self.pw, self.ph = pw, ph
        # O remendo encosta no original sem costura: as deformações somem perto da borda
        tu = np.minimum(np.abs(self.U - (0.5 - du)), np.abs(self.U - (0.5 + du))) / du
        tv = np.minimum(np.abs(self.Y - ylo), np.abs(self.Y - yhi)) / (yhi - ylo)
        self.taper = smoothstep(0.0, 0.15, tu) * smoothstep(0.0, 0.12, tv)
        self.du_dx = self._u_direction()
        self._wire()

    # --- medidas tiradas da malha ---
    def _head_loops(self):
        me = self.mesh.data
        uv = np.empty(len(me.loops) * 2, dtype=np.float32)
        me.uv_layers.active.data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        vidx = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get('vertex_index', vidx)
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)[vidx]
        U = (uv[:, 0] - self.u0) / self.uw
        V = (uv[:, 1] - self.v0) / self.vh
        inside = (U > 0) & (U < 1) & (V > 0) & (V < 1)
        return U[inside], V[inside], co[inside], vidx[inside]

    def _fit_rows(self, spec):
        """y (altura do jogo = z do Blender) em função de V, pela malha da frente da cabeça."""
        U, V, co, _ = self._head_loops()
        front = np.abs(U - 0.5) < 0.12
        V, Y = V[front], co[front, 2]
        order = np.argsort(V)
        V, Y = V[order], Y[order]
        keys, start = np.unique(np.round(V, 4), return_index=True)
        ys = np.array([np.median(Y[a:b]) for a, b in zip(start, list(start[1:]) + [len(Y)])])
        if ys[-1] < ys[0]:
            keys, ys = keys[::-1], ys[::-1]
        ys = np.maximum.accumulate(ys)
        self._rows = (keys, ys)

    def y_of_v(self, v):
        keys, ys = self._rows
        order = np.argsort(keys)
        return np.interp(v, keys[order], ys[order])

    def v_of_y(self, y):
        keys, ys = self._rows
        return float(np.interp(y, ys, keys)) if np.isscalar(y) else np.interp(y, ys, keys)

    def _u_direction(self):
        """+1 se U cresce para +x (lado esquerdo dele), -1 se para -x."""
        U, _, co, _ = self._head_loops()
        front = np.abs(U - 0.5) < 0.1
        return 1.0 if np.corrcoef(U[front], co[front, 0])[0, 1] > 0 else -1.0

    def eye_vertices(self):
        """Índice do vértice mais perto do centro de cada olho (para enquadrar o close)."""
        U, V, co, vidx = self._head_loops()
        out = []
        for s in (-1, 1):
            d = (U - 0.5 - s * self.spec['eye_u']) ** 2 + ((co[:, 2] - self.spec['eye_y']) * 2.0) ** 2
            out.append(int(vidx[int(np.argmin(d))]))
        return out

    # --- nós do material ---
    def _wire(self):
        nt = self.mat.node_tree
        nodes, links = nt.nodes, nt.links
        size = self.size
        ax0, ay0, ax1, ay1 = self.box
        lo = (ax0 / size, ay0 / size, 0)
        scale = (size / (ax1 - ax0), size / (ay1 - ay0), 1)
        coord = nodes.new('ShaderNodeUVMap')
        sub = nodes.new('ShaderNodeVectorMath')
        sub.operation = 'SUBTRACT'
        sub.inputs[1].default_value = lo
        mul = nodes.new('ShaderNodeVectorMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = scale
        links.new(coord.outputs['UV'], sub.inputs[0])
        links.new(sub.outputs[0], mul.inputs[0])

        self.patch_color = bpy.data.images.new('portrait-face', self.pw, self.ph, alpha=True)
        self.patch_normal = bpy.data.images.new('portrait-face-normal', self.pw, self.ph, alpha=True, is_data=True)
        empty = np.zeros(self.pw * self.ph * 4, dtype=np.float32)      # transparente até a primeira cara
        self.patch_color.pixels.foreach_set(empty)
        self.patch_normal.pixels.foreach_set(empty)

        def overlay(src_node, image, data):
            tex = nodes.new('ShaderNodeTexImage')
            tex.image = image
            tex.extension = 'CLIP'
            tex.interpolation = 'Linear'
            links.new(mul.outputs[0], tex.inputs['Vector'])
            mix = nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            target = src_node.outputs['Color'].links[0].to_socket
            links.new(tex.outputs['Alpha'], mix.inputs['Factor'])
            links.new(src_node.outputs['Color'], mix.inputs[6])
            links.new(tex.outputs['Color'], mix.inputs[7])
            links.new(mix.outputs[2], target)

        _, color_node, normal_node = _material_images(self.mesh)
        overlay(color_node, self.patch_color, False)
        if normal_node:
            overlay(normal_node, self.patch_normal, True)

    # --- a expressão ---
    def apply(self, face):
        """
        Pinta o remendo com a cara `face`. Chaves (todas opcionais; pálpebras e sobrancelhas como
        (canto de dentro, canto de fora)):
          upper, lower   quanto cada pálpebra fecha (fração da abertura; negativo abre mais)
          lower_arc      a de baixo sobe mais no meio (olho de sorriso)
          brow, arch     subida das sobrancelhas (unidades de meio olho) e o arco no meio
          knit           sobrancelhas juntando (unidades de meio olho em U)
          furrow         vinco entre as sobrancelhas
          cheek          maçãs subindo sob os olhos (leva junto a borda da máscara)
          gaze           olhar (x para o lado esquerdo dele = direita da imagem, y para cima)
          iris           tamanho da íris (1 = o de sempre)
          smile, open    cantos da boca (+ sobe) e boca entreaberta (só com `mouth` no spec)
        """
        sp = self.spec
        pt = sp['paint']
        U, Y = self.U, self.Y
        side = np.where(U >= 0.5, 1.0, -1.0)
        ru, ry = sp['ru'], sp['ry']

        # 1. Sobrancelhas (e a pele em volta): o ponto do remendo vem de onde estava antes
        qU, qY = U.copy(), Y.copy()
        eu = (U - 0.5 - side * sp['eye_u']) / ru
        a = side * eu
        b = (Y - sp['eye_y']) / ry
        brow = sp.get('brow')
        if brow:
            lift_in, lift_out = face.get('brow', (0.0, 0.0))
            arch = face.get('arch', 0.0)
            knit = face.get('knit', 0.0)
            t = np.clip((a - brow['a_in']) / (brow['a_out'] - brow['a_in']), 0, 1)
            lift = lerp(lift_in, lift_out, smoothstep(0, 1, t)) + arch * np.sin(np.pi * t)
            line = brow['b'] + brow['slope'] * (a - brow['a_in'])
            win = np.exp(-0.5 * ((b - line) / brow['width']) ** 2)
            win = win * (1 - smoothstep(brow['a_out'] + 0.2, brow['a_out'] + 1.4, a))      # some depois da ponta de fora
            qY = qY - lift * ry * win
            mid = smoothstep(0.0, 0.012, np.abs(U - 0.5))                                    # o meio da testa não sai do lugar
            pull = knit * ru * win * mid * (1 - smoothstep(brow['a_in'] + 0.6, brow['a_out'], a))
            qU = qU + side * pull          # o ponto que aparece aqui vinha de mais para fora: a sobrancelha chega para dentro
        if face.get('cheek'):
            # maçãs do rosto subindo (sorriso): a pele e a borda de baixo da máscara sobem sob os olhos
            win = np.exp(-0.5 * (a / 1.6) ** 2) * np.exp(-0.5 * ((b + 2.8) / 1.5) ** 2)
            qY = qY - face['cheek'] * ry * win
        mouth = sp.get('mouth')
        if mouth:
            # cantos da boca: sobem no sorriso, descem na tristeza (o meio fica)
            dm = (U - 0.5) / mouth['half_u']
            win = np.exp(-0.5 * ((Y - mouth['y']) / mouth['sigma']) ** 2) * (1 - smoothstep(1.1, 1.7, np.abs(dm)))
            qY = qY - face.get('smile', 0.0) * mouth['unit'] * np.minimum(dm ** 2, 1.3) * win
        qU = U + (qU - U) * self.taper
        qY = Y + (qY - Y) * self.taper

        # 2. Pálpebras, na coordenada já deformada pela sobrancelha
        eu = (qU - 0.5 - side * sp['eye_u']) / ru
        a = side * eu
        b = (qY - sp['eye_y']) / ry
        bt = b - sp['tilt'] * a
        inside_a = np.abs(a) < 1.0
        up0, lo0 = sp['lids'](np.clip(a, -1, 1))
        up0 = np.where(inside_a, up0, 0.0)
        lo0 = np.where(inside_a, lo0, 0.0)
        span = up0 - lo0
        t = np.clip((a + 1) / 2, 0, 1)                    # 0 no canto de dentro, 1 no de fora
        fu = lerp(*face.get('upper', (0.0, 0.0)), t)
        fl = lerp(*face.get('lower', (0.0, 0.0)), t)
        total = fu + fl
        squeeze = np.where(total > 0.92, 0.92 / np.maximum(total, 1e-6), 1.0)
        fu, fl = fu * squeeze, fl * squeeze
        # `lower_arc`: a pálpebra de baixo sobe mais no meio que nos cantos (olho de sorriso)
        arc = np.clip(1 - a ** 2, 0, 1) ** face.get('lower_arc', 0.0)
        up = up0 - fu * span
        lo = lo0 + fl * span * arc
        # A pele em cima da pálpebra: estica quando ela desce, recolhe quando ela sobe
        top = np.maximum(up0, up) + sp['skin_above'] * (np.maximum(span, 0) / np.maximum(span.max(), 1e-6)) ** 0.5
        drop = up0 - up
        w_up = 1 - smoothstep(0.0, 1.0, (bt - up) / np.maximum(top - up, 1e-3))
        src_bt = np.where(bt >= up, bt + drop * w_up, bt)
        bottom = np.minimum(lo0, lo) - sp['skin_below'] * (np.maximum(span, 0) / np.maximum(span.max(), 1e-6)) ** 0.5
        rise = lo - lo0
        w_lo = 1 - smoothstep(0.0, 1.0, (lo - bt) / np.maximum(lo - bottom, 1e-3))
        src_bt = np.where(bt <= lo, src_bt - rise * w_lo, src_bt)
        sY = qY + (src_bt - bt) * ry * self.taper

        # Amostra o atlas original
        size = self.size
        sx = (self.u0 + self.uw * qU) * size - 0.5 - self.mx0
        sy = (self.v0 + self.vh * (self.Vg + (sY - Y) * self.dVdy)) * size - 0.5 - self.my0
        col = _bilinear(self.src_color, sx, sy)
        nor = _bilinear(self.src_normal, sx, sy) if self.src_normal is not None else None

        # 3. O olho aberto, repintado entre as pálpebras novas
        px_b = self._aa()
        open_ = smoothstep(lo - px_b, lo + px_b, bt) * (1 - smoothstep(up - px_b, up + px_b, bt)) * inside_a
        open_ = open_ * (span > 0.05)
        if sp.get('rim'):
            open_ = open_ * (1 - smoothstep(sp['rim'] - 0.06, sp['rim'], a ** 2 + b ** 2))
        e = np.clip(a ** 2 + bt ** 2, 0, 1)
        white = enc(pt['white'])[None, None, :] * (1 - pt.get('white_shade', 0.35) * e)[..., None]
        shadow = smoothstep(pt.get('lid_shadow', 0.45), 0.0, up - bt)                   # sombra da pálpebra de cima
        white = white * (1 - 0.30 * shadow)[..., None]
        gx, gy = face.get('gaze', (0.0, 0.0))
        iris_scale = face.get('iris', 1.0)
        ic_eu = side * pt['iris_at'][0] + gx * self.du_dx
        ic_b = pt['iris_at'][1] + gy
        ri_u, ri_b = pt['iris_r'][0] * iris_scale, pt['iris_r'][1] * iris_scale
        ir = ((eu - ic_eu) / ri_u) ** 2 + ((b - ic_b) / ri_b) ** 2
        eye = white
        iris_col = enc(pt['iris'])[None, None, :]
        if pt.get('iris_ring'):
            iris_col = iris_col * (pt['iris_ring'][0] + pt['iris_ring'][1] * np.clip(ir, 0, 1))[..., None]
        eye = eye + (iris_col - eye) * (1 - smoothstep(0.80, 1.0, ir))[..., None]
        p0, p1 = pt['pupil_r']
        eye = eye + (enc(pt['pupil'])[None, None, :] - eye) * (1 - smoothstep(p0, p1, ir))[..., None]
        eye = eye * (1 - 0.30 * shadow)[..., None]
        go_u, go_b, gr_u, gr_b, gk = pt['glint']
        glint = ((eu - ic_eu - go_u * iris_scale) / gr_u) ** 2 + ((b - ic_b - go_b * iris_scale) / gr_b) ** 2
        eye = eye + (1 - eye) * ((1 - smoothstep(0.6, 1.0, glint)) * gk * (1 - 0.6 * shadow))[..., None]
        rgb = col[..., :3]
        rgb = rgb + (eye - rgb) * open_[..., None]

        # Cílios em cima, a linha da pálpebra embaixo e a dobra da pálpebra
        edge = inside_a | (np.abs(a) < 1.12)
        if pt.get('lash'):
            lw = pt['lash_w'] * (0.7 + 0.6 * t)
            d = bt - up
            lash = smoothstep(-px_b * 1.5, 0.0, d) * (1 - smoothstep(lw - px_b, lw + px_b, d)) * edge * (span > 0.02)
            lash = lash * (1 - smoothstep(0.92, 1.12, np.abs(a)))
            rgb = rgb + (enc(pt['lash'])[None, None, :] - rgb) * lash[..., None]
        if pt.get('lower_line'):
            d = lo - bt
            line = smoothstep(-px_b, 0.0, d) * (1 - smoothstep(pt['lower_line'], pt['lower_line'] + 2 * px_b, d)) * inside_a
            rgb = rgb * (1 - 0.35 * line * (span > 0.02))[..., None]
        if pt.get('crease'):
            # a dobra acompanha a pálpebra: desce junto quando ela fecha
            dist = bt - (up + pt['crease'] * (1.0 - 0.4 * np.clip(fu, 0, 1)))
            crease = np.exp(-0.5 * (dist / 0.12) ** 2) * (1 - smoothstep(0.85, 1.15, np.abs(a)))
            rgb = rgb * (1 - 0.18 * crease)[..., None]
        if face.get('furrow') and brow:
            # vinco entre as sobrancelhas (cara fechada)
            dx = np.abs(U - 0.5) / ru
            fur = np.exp(-0.5 * ((dx - 0.55) / 0.22) ** 2) * np.exp(-0.5 * ((b - brow['b'] + 0.6) / 0.9) ** 2)
            rgb = rgb * (1 - face['furrow'] * fur * self.taper)[..., None]

        if mouth and face.get('open'):
            # boca entreaberta (susto): um oval escuro no meio da linha da boca
            o = face['open']
            dm = (U - 0.5) / (mouth['half_u'] * 0.5 * (0.7 + 0.3 * o))
            dv = (Y - mouth['y'] + 0.25 * mouth['open_h'] * o) / (mouth['open_h'] * o)
            hole = 1 - smoothstep(0.65, 1.0, dm ** 2 + dv ** 2)
            dark = enc('#2a120c')[None, None, :] * (0.7 + 0.3 * np.clip(dv + 1, 0, 1))[..., None]
            rgb = rgb + (dark - rgb) * hole[..., None]

        out = np.concatenate([np.clip(rgb, 0, 1), np.ones_like(rgb[..., :1])], axis=-1).astype(np.float32)
        self.patch_color.pixels.foreach_set(out.ravel())
        self.patch_color.update()
        if nor is not None:
            nrgb = nor[..., :3]
            nout = np.concatenate([nrgb, np.ones_like(nrgb[..., :1])], axis=-1).astype(np.float32)
            self.patch_normal.pixels.foreach_set(nout.ravel())
            self.patch_normal.update()

    def _aa(self):
        """Meio pixel do remendo, em unidades de b (largura das bordas suaves)."""
        dy = np.gradient(self.Y[:, 0]).mean()
        return float(abs(dy) / self.spec['ry']) * 1.0

    def debug_save(self, path):
        px = np.empty(self.pw * self.ph * 4, dtype=np.float32)
        self.patch_color.pixels.foreach_get(px)
        _save(path, px.reshape(self.ph, self.pw, 4))


# ---------- imagem ----------
def render(path):
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def downscale(px, k):
    """Reduz `k` vezes com média ponderada pelo alfa (as bordas não escurecem)."""
    h, w, _ = px.shape
    p = px[: h - h % k, : w - w % k].reshape(h // k, k, w // k, k, 4)
    a = p[..., 3:4]
    rgb = (p[..., :3] * a).sum(axis=(1, 3)) / np.maximum(a.sum(axis=(1, 3)), 1e-6)
    return np.concatenate([rgb, a.mean(axis=(1, 3))], axis=-1)


def outline(px, width=2, color=INK, strength=0.92):
    """
    Contorno de nanquim em volta da silhueta, `width` pixels, de borda suave (disco). A borda da
    imagem repete o último pixel: onde o busto é cortado pelo quadro não nasce contorno.
    """
    a = px[..., 3]
    pad = int(math.ceil(width)) + 1
    big = np.pad(a, pad, mode='edge')
    grown = a.copy()
    h, w = a.shape
    for dy in range(-pad, pad + 1):
        for dx in range(-pad, pad + 1):
            r = math.hypot(dx, dy)
            k = float(np.clip(width + 0.5 - r, 0, 1))
            if k <= 0:
                continue
            grown = np.maximum(grown, big[pad + dy:pad + dy + h, pad + dx:pad + dx + w] * k)
    edge = np.clip(grown - a, 0, 1) * strength
    out = px.copy()
    alpha = np.clip(a + edge, 0, 1)
    out[..., :3] = (px[..., :3] * a[..., None] + np.asarray(color) * edge[..., None]) / np.maximum(alpha[..., None], 1e-6)
    out[..., 3] = alpha
    return out


def _image(name, px, alpha=True):
    h, w, _ = px.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha)
    img.pixels.foreach_set(np.ascontiguousarray(px, dtype=np.float32).ravel())
    return img


def _save(path, px, alpha=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = _image(os.path.basename(path), px, alpha)
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def save_webp(path, px, quality=90):
    """Grava RGBA em WebP com as configurações de imagem da cena (qualidade e alfa)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene = bpy.context.scene
    settings = scene.render.image_settings
    saved = (settings.file_format, settings.color_mode, settings.quality)
    settings.file_format = 'WEBP'
    settings.color_mode = 'RGBA'
    settings.quality = quality
    img = _image(os.path.basename(path), px)
    img.save_render(path, scene=scene)
    bpy.data.images.remove(img)
    settings.file_format, settings.color_mode, settings.quality = saved


def save_png(path, px, alpha=True):
    _save(path, px, alpha)


def on_paper(px, paper=(0.86, 0.80, 0.66)):
    """A imagem RGBA por cima do papel (para a prévia)."""
    a = px[..., 3:4]
    out = np.empty_like(px)
    out[..., :3] = px[..., :3] * a + np.asarray(paper) * (1 - a)
    out[..., 3] = 1
    return out


def resize(px, w, h):
    """Redimensiona (bilinear) para w × h."""
    H, W = px.shape[:2]
    xs = (np.arange(w) + 0.5) * W / w - 0.5
    ys = (np.arange(h) + 0.5) * H / h - 0.5
    X, Y = np.meshgrid(xs, ys)
    return _bilinear(px, X, Y)


def project(scene, cam, world_co, res):
    """Posição (x, y) em pixels (origem embaixo à esquerda, como as imagens do Blender)."""
    p = world_to_camera_view(scene, cam, world_co)
    return p.x * res[0], p.y * res[1]


def deformed_vertex(obj, index):
    """Posição no mundo de um vértice depois do esqueleto."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    co = ev.matrix_world @ me.vertices[index].co
    ev.to_mesh_clear()
    return co


def run(cid, spec, moods, out_dir, preview_path, export=True, only=None, scratch=None):
    """
    Gera os retratos de `cid`: um por expressão de `moods` ({mood: dict(pose=, face=)}).
    `spec`: blend, frame (bottom, top, x, above, lens), turn, base (pose comum), face (Face) ou None.
    """
    arm, mesh = open_character(spec['blend'])
    bpy.context.preferences.filepaths.save_version = 0
    setup_render(int(os.environ.get('PORTRAIT_SAMPLES', spec.get('samples', 64))))
    stage_lights(**spec.get('lights', {}))
    fr = spec['frame'](arm) if callable(spec['frame']) else spec['frame']
    face_spec = spec.get('face')
    if callable(face_spec):
        face_spec = face_spec(arm)
    cam = camera(fr['bottom'], fr['top'], x=fr.get('x', 0.0), lens=fr.get('lens', 85.0), above=fr.get('above', 0.0))
    scene = bpy.context.scene
    res = (scene.render.resolution_x, scene.render.resolution_y)
    face = Face(mesh, face_spec) if face_spec else None
    eyes = face.eye_vertices() if face else []
    print(f'PORTRAIT {cid}: remendo {face.pw}x{face.ph} (x{face.zoom})' if face else f'PORTRAIT {cid}: sem remendo')

    finals, closes = [], []
    names = [m for m in moods if not only or m in only]
    with tempfile.TemporaryDirectory() as tmp:
        for mood in names:
            m = moods[mood]
            pose = mirror({**spec.get('base', {}), **m.get('pose', {})})
            set_pose(arm, pose, spec['turn'] + m.get('turn', 0.0))
            if face and not os.environ.get('PORTRAIT_NOFACE'):
                face.apply(m.get('face', {}))
                if scratch:
                    face.debug_save(os.path.join(scratch, f'patch-{cid}-{mood}.png'))
            big = render(os.path.join(tmp, f'{mood}.png'))
            small = outline(downscale(big, 2), width=2)
            finals.append(small)
            if export:
                save_webp(os.path.join(out_dir, f'{cid}-{mood}.webp'), small)
            # Close dos olhos (na resolução do render), para conferir a expressão
            if eyes:
                pts = [project(scene, cam, deformed_vertex(mesh, i), res) for i in eyes]
                cx = sum(p[0] for p in pts) / len(pts)
                cy = sum(p[1] for p in pts) / len(pts)
            else:
                cx, cy = res[0] * 0.5, res[1] * 0.75
            cw, ch = spec.get('close', (480, 300))
            x0 = int(np.clip(cx - cw / 2, 0, res[0] - cw))
            y0 = int(np.clip(cy - ch * 0.42, 0, res[1] - ch))
            closes.append(on_paper(big[y0:y0 + ch, x0:x0 + cw]))
            print(f'PORTRAIT_MOOD {cid} {mood}')

    # Prévia: os retratos lado a lado (em cima) e o close dos olhos de cada um (embaixo)
    tw, th = 360, 480
    top = np.concatenate([on_paper(resize(f, tw, th)) for f in finals], axis=1)
    cw, ch = closes[0].shape[1], closes[0].shape[0]
    bottom = np.concatenate([resize(c, tw, int(round(ch * tw / cw))) for c in closes], axis=1)
    gap = np.full((8, top.shape[1], 4), (0.25, 0.2, 0.17, 1), dtype=np.float32)
    sheet = np.concatenate([bottom, gap, top], axis=0)       # linha 0 é a de baixo
    save_png(preview_path, sheet, alpha=False)
    return names
