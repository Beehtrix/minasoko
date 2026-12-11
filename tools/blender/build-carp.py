"""
Carpas do lago de Minasoko, em três pelagens com o mesmo corpo e o mesmo esqueleto:

  carp-magoi     a carpa selvagem (magoi): costas verde-oliva escuras, flancos bronze, barriga
                 creme, escamas grandes com a borda escura; a mais comum no lago
  carp-kohaku    carpa ornamental branca com manchas vermelhas nas costas (kohaku), fugida de algum
                 tanque da vila
  carp-yamabuki  carpa ornamental amarelo-ouro (yamabuki)

Corpo de carpa: dorso arqueado, cabeça curta de boca para baixo, nadadeira dorsal longa, cauda
bifurcada. 58 cm do focinho à ponta da cauda (o jogo varia o tamanho de cada uma). Quase sempre vista
de cima, pela superfície da água: a cor das costas e o desenho das manchas é o que importa.

Contrato (o jogo depende dele):
  - `carp.glb` com três malhas (`carp-magoi`, `carp-kohaku`, `carp-yamabuki`), cada uma presa ao seu
    esqueleto (`<nome>-rig`); um material só, `carp`, com o atlas de 128 px dentro do .glb e as
    nadadeiras recortadas pelo alfa, visíveis dos dois lados;
  - pose de descanso: reta, o meio do corpo na origem (y = 0 é a linha do meio), olhando para +z;
  - oito ossos, alinhados com o mundo (rotação de descanso = identidade), os mesmos nas três:
        root > body > head
                    > tail_1 > tail_2 > tail_3      (tail_3 leva a nadadeira da cauda)
                    > fin_L, fin_R                  (peitorais; L = +x, R = -x)
  - nenhuma animação no arquivo: o jogo ondula a cauda em código (girando tail_1..3 em y);
  - `frontend/src/data/carp-skeleton.json` leva os ossos e as medidas.

Rodar:  blender -b -P tools/blender/build-carp.py   (ou: npm run assets:build -- carp)
Gera:   assets-src/carp.blend, assets-src/textures/carp.png, docs/previews/carp.png,
        frontend/public/assets/models/carp.glb, frontend/src/data/carp-skeleton.json

Prévia: uma fileira por pelagem. Em cada uma: de cima (como se vê do barranco), de lado, de 3/4 e
de cima nadando (cauda dobrada, para conferir a pele). O cubo azul tem 10 cm de lado.

Espaço do jogo: x = direita, y = cima, z = frente. Metros.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from lib import export, preview, rig  # noqa: E402
from lib.mesh import MeshBuilder, ring  # noqa: E402
from lib.textures import Canvas, fbm2, mix, smoothstep, srgb  # noqa: E402

TEX = 128
BUDGET = 250
VARIANTS = ('magoi', 'kohaku', 'yamabuki')

# ---------- medidas ----------
# Anéis do corpo, da cauda para o focinho: (z, meia-largura, meia-altura de cima, de baixo, y do centro)
BODY = [
    (-0.205, 0.012, 0.022, 0.022, 0.000),   # pedúnculo, onde nasce a cauda
    (-0.170, 0.021, 0.033, 0.031, 0.000),
    (-0.110, 0.036, 0.052, 0.046, 0.002),
    (-0.040, 0.054, 0.071, 0.060, 0.004),
    (0.030, 0.063, 0.080, 0.066, 0.004),    # o dorso mais alto e o corpo mais largo
    (0.100, 0.061, 0.072, 0.063, 0.002),
    (0.150, 0.054, 0.060, 0.054, 0.000),    # borda do opérculo
    (0.200, 0.043, 0.048, 0.043, -0.004),
    (0.238, 0.030, 0.036, 0.032, -0.008),   # cabeça curta e rombuda
    (0.262, 0.020, 0.026, 0.022, -0.012),   # boca, um pouco para baixo
    (0.274, 0.012, 0.015, 0.013, -0.015),
    (0.280, 0.004, 0.005, 0.005, -0.016),   # ponta do focinho, rombuda
]
SNOUT = 0.280
TAIL_TIP = -0.31

# Ossos: a espinha vai do focinho à cauda; cada osso gira em torno do próprio ponto
SPINE = [('head', 0.16), ('body', 0.03), ('tail_1', -0.06), ('tail_2', -0.14), ('tail_3', -0.20)]
FIN = (0.047, -0.036, 0.125)  # peitoral esquerda; a direita é o espelho


def spine_weights(z):
    """Pesos de pele pela posição ao longo do corpo: cada trecho entre dois ossos se divide entre eles."""
    if z >= SPINE[0][1]:
        return {SPINE[0][0]: 1.0}
    if z <= SPINE[-1][1]:
        return {SPINE[-1][0]: 1.0}
    for (a, za), (b, zb) in zip(SPINE, SPINE[1:]):
        if zb <= z <= za:
            t = (za - z) / (za - zb)
            return {a: 1 - t, b: t}
    return {'body': 1.0}


def bones():
    pos = {name: (0.0, 0.0, z) for name, z in SPINE}
    return [
        ('root', None, (0.0, 0.0, 0.0)),
        ('body', 'root', pos['body']),
        ('head', 'body', pos['head']),
        ('tail_1', 'body', pos['tail_1']),
        ('tail_2', 'tail_1', pos['tail_2']),
        ('tail_3', 'tail_2', pos['tail_3']),
        ('fin_L', 'body', FIN),
        ('fin_R', 'body', (-FIN[0], FIN[1], FIN[2])),
    ]


# ---------- atlas: uma coluna por pelagem ----------
def rects(i):
    """Retângulos (u0, v0, u1, v1) da pelagem `i`: corpo em cima, nadadeiras embaixo."""
    u0, u1 = i / 3, (i + 1) / 3
    um = (u0 + u1) / 2
    return {
        'body': (u0, 0.3, u1, 1.0),     # u: em volta (0,5 = costas; 0 e 1 = barriga); v: da cauda (0) ao focinho (1)
        'caudal': (u0, 0.0, um, 0.3),   # u: de baixo (0) para cima (1); v: da ponta (0) à base (1)
        'dorsal': (um, 0.15, u1, 0.3),  # u: da frente (0) para trás (1); v: da base (0) à borda (1)
        'small': (um, 0.0, u1, 0.15),   # peitorais, ventrais e anal; u: da base (0) à ponta (1)
    }


# ---------- malha ----------
def plate(mb, points, uvs, rect):
    """Placa de nadadeira, com o peso de cada canto pela posição (ou o osso dado junto do ponto)."""
    base = len(mb.verts)
    mb.add_face([p for p, _ in points], uvs, rect)
    for k, (p, w) in enumerate(points):
        mb.weights[base + k] = w if w is not None else spine_weights(p[2])


def build_mesh(i):
    r = rects(i)
    mb = MeshBuilder()

    rings = [
        ring((0.0, yc, z), hw, top, rz_back=bottom, u_axis=(1, 0, 0), f_axis=(0, 1, 0), power=0.92,
             w=spine_weights(z))
        for z, hw, top, bottom, yc in BODY
    ]
    mb.loft(rings, r['body'], segments=8, cap_start=True, cap_end=True)

    # Cauda bifurcada: duas faixas, do pedúnculo à ponta; a forquilha vem do alfa
    zs = [(-0.198, 0.024), (-0.255, 0.058), (TAIL_TIP, 0.092)]
    for (za, ha), (zb, hb) in zip(zs, zs[1:]):
        va = (za - TAIL_TIP) / (zs[0][0] - TAIL_TIP)
        vb = (zb - TAIL_TIP) / (zs[0][0] - TAIL_TIP)
        plate(mb, [((0, -ha, za), None), ((0, ha, za), None), ((0, hb, zb), None), ((0, -hb, zb), None)],
              [(0, va), (1, va), (1, vb), (0, vb)], r['caudal'])

    # Dorsal longa: da altura das costas, alta na frente e baixa atrás
    back = [(0.075, 0.077, 0.036), (-0.005, 0.077, 0.03), (-0.095, 0.054, 0.016)]
    for (za, ya, ha), (zb, yb, hb) in zip(back, back[1:]):
        ua = (back[0][0] - za) / (back[0][0] - back[-1][0])
        ub = (back[0][0] - zb) / (back[0][0] - back[-1][0])
        plate(mb, [((0, ya - 0.004, za), None), ((0, yb - 0.004, zb), None), ((0, yb + hb, zb - 0.012), None), ((0, ya + ha, za - 0.018), None)],
              [(ua, 0), (ub, 0), (ub, 1), (ua, 1)], r['dorsal'])

    # Anal: pequena, embaixo, perto da cauda
    plate(mb, [((0, -0.044, -0.085), None), ((0, -0.032, -0.135), None), ((0, -0.058, -0.15), None), ((0, -0.07, -0.1), None)],
          [(0, 0), (0, 1), (1, 1), (1, 0)], r['small'])

    # Peitorais (osso próprio) e ventrais, dos dois lados
    side = MeshBuilder()
    fin_w = {'fin_L': 1.0}
    plate(side, [((FIN[0], FIN[1], FIN[2] + 0.01), {'fin_L': 0.6, 'body': 0.4}), ((FIN[0] - 0.002, FIN[1] - 0.006, FIN[2] - 0.022), {'fin_L': 0.6, 'body': 0.4}),
                 ((0.092, -0.064, 0.072), fin_w), ((0.088, -0.055, 0.112), fin_w)],
          [(0, 1), (0, 0), (1, 0), (1, 1)], r['small'])
    plate(side, [((0.038, -0.058, 0.03), None), ((0.036, -0.06, 0.0), None), ((0.06, -0.088, -0.015), None), ((0.06, -0.084, 0.02), None)],
          [(0, 1), (0, 0), (1, 0), (1, 1)], r['small'])
    mb.both_sides(side)
    return mb


# ---------- textura ----------
def scales(U, V, rows=13, around=11, seed=0):
    """Escamas grandes em fileiras desencontradas: 1 na borda de trás de cada escama, 0 no meio."""
    y = V * rows
    row = np.floor(y)
    x = U * around + 0.5 * (row % 2)
    fx = x - np.floor(x) - 0.5
    fy = y - row
    # a borda de trás de cada escama é um arco: mais escura perto do lado da cauda (fy pequeno)
    arc = fy - (0.45 - 1.6 * fx * fx)
    wobble = 0.08 * fbm2(U * 9, V * 9, 2, period=(9, None), seed=seed)
    return 1 - smoothstep(0.0, 0.14, np.abs(arc + wobble))


def eye(U, V, col, iris='#c9a63a'):
    """Olhos dos dois lados da cabeça, um pouco acima da linha do meio."""
    for cu in (0.31, 0.69):
        # a faixa do corpo é ~2x mais alta (no atlas) que larga em volta da cabeça: aperta v
        d = np.hypot((U - cu) / 0.05, (V - 0.845) / 0.026)
        col = mix(col, srgb(iris), (d < 1.0) * 0.95)
        col = mix(col, srgb('#0b0b0b'), (d < 0.55) * 1.0)
    return col


def gill(U, V, col, shade):
    """A borda do opérculo: um arco escuro de cima a baixo, logo atrás da cabeça."""
    side = np.minimum(np.abs(U - 0.25), np.abs(U - 0.75))
    arc = np.abs(V - (0.73 + 0.05 * (1 - smoothstep(0, 0.25, side))))
    return mix(col, shade, (1 - smoothstep(0.004, 0.012, arc)) * smoothstep(0.24, 0.1, side) * 0.7)


def counter(U):
    """0 nas costas (u = 0,5), 1 na barriga (u = 0 e 1)."""
    return np.abs(U - 0.5) * 2


def paint_magoi_body(U, V):
    back, flank, belly = srgb('#3a3e26'), srgb('#806b33'), srgb('#d6c89c')
    c = counter(U)
    col = mix(back, flank, smoothstep(0.15, 0.55, c))
    col = mix(col, belly, smoothstep(0.62, 0.9, c))
    col *= (0.92 + 0.12 * fbm2(U * 6, V * 6, 3, period=(6, None), seed=31))[..., None]
    edge = scales(U, V, seed=3) * (1 - smoothstep(0.7, 0.95, c))
    col = mix(col, col * 0.6, edge * 0.5)
    col = gill(U, V, col, srgb('#1c1e14'))
    head = smoothstep(0.74, 0.78, V)
    col = mix(col, mix(srgb('#353823'), srgb('#9a8a5a'), smoothstep(0.2, 0.75, c)), head * 0.6)
    return eye(U, V, col)


def kohaku_patches(U, V):
    """As manchas vermelhas: grandes, nas costas, sem descer à barriga; a cabeça leva uma também."""
    n = fbm2(U * 5 + 3, V * 4, 3, period=(5, None), seed=77)
    back = smoothstep(0.62, 0.35, counter(U))
    body = (smoothstep(0.08, 0.2, V) * smoothstep(0.74, 0.7, V)) * (n > -0.05)
    head = smoothstep(0.76, 0.8, V) * smoothstep(0.97, 0.93, V) * (fbm2(U * 4, V * 6, 2, period=(4, None), seed=5) > -0.25)
    return np.clip((body + head) * back, 0, 1)


def paint_kohaku_body(U, V):
    white, red = srgb('#eee8dc'), srgb('#c42a18')
    c = counter(U)
    col = mix(white, srgb('#f5f1e8'), smoothstep(0.6, 0.9, c))
    col = mix(col, red, kohaku_patches(U, V))
    edge = scales(U, V, seed=8) * (1 - smoothstep(0.6, 0.9, c))
    col = mix(col, col * 0.86, edge * 0.4)
    col = gill(U, V, col, srgb('#b9b0a0'))
    return eye(U, V, col, iris='#b9b2a2')


def paint_yamabuki_body(U, V):
    back, flank, belly = srgb('#d27f17'), srgb('#e9a63a'), srgb('#f4d68e')
    c = counter(U)
    col = mix(back, flank, smoothstep(0.1, 0.5, c))
    col = mix(col, belly, smoothstep(0.6, 0.92, c))
    edge = scales(U, V, seed=12)
    # escamas de brilho metálico: borda mais escura, miolo um pouco mais claro
    col = mix(col, np.minimum(col * 1.15, 1), (1 - edge) * 0.25 * (1 - smoothstep(0.7, 0.95, c)))
    col = mix(col, col * 0.75, edge * 0.5 * (1 - smoothstep(0.75, 0.95, c)))
    col = gill(U, V, col, srgb('#9a5a10'))
    return eye(U, V, col)


FIN_COLORS = {
    'magoi': ('#4a4232', '#2e2a20'),
    'kohaku': ('#ece4d6', '#d8cfc0'),
    'yamabuki': ('#eaa83e', '#c98424'),
}


def fin_paint(base, ray):
    def rays(U, V, along_u):
        # raios finos ao longo da nadadeira
        t = V if along_u else U
        stripe = (np.abs(np.sin(t * math.pi * 9)) < 0.25)
        return mix(srgb(base) * np.ones(U.shape + (1,)), srgb(ray), stripe * 0.55)
    return rays


def paint_caudal(base, ray):
    def fn(U, V):
        col = fin_paint(base, ray)(U, V, False)
        # forquilha: o miolo da ponta (v pequeno, u perto do meio) é recortado
        notch = V < 0.55 * (1 - np.abs(U - 0.5) * 2) ** 1.4
        lobes = (np.abs(U - 0.5) * 2) < 0.98 - 0.25 * (1 - V)
        ragged = 0.03 * np.sin(U * 40)
        alpha = (~notch) & lobes & (V > 0.02 + ragged * (1 - V))
        return col, alpha.astype(float)
    return fn


def paint_dorsal(base, ray):
    def fn(U, V):
        col = fin_paint(base, ray)(U, V, False)
        # borda de cima quase lisa, com o primeiro raio (o espinho da carpa) mais alto
        top = 0.9 - 0.03 * np.abs(np.sin(U * math.pi * 10)) + 0.1 * smoothstep(0.12, 0.0, U)
        return col, ((V < top) & (U < 0.99)).astype(float)
    return fn


def paint_small(base, ray):
    def fn(U, V):
        col = fin_paint(base, ray)(U, V, True)
        # nadadeira arredondada: ponta (u = 1) em leque
        r = np.hypot(U * 0.9, (V - 0.5) * 1.6)
        return col, (r < 0.95).astype(float)
    return fn


BODY_PAINT = {'magoi': paint_magoi_body, 'kohaku': paint_kohaku_body, 'yamabuki': paint_yamabuki_body}


def paint_texture(path):
    canvas = Canvas(TEX, fill='#808080', alpha=True)
    for i, name in enumerate(VARIANTS):
        r = rects(i)
        base, ray = FIN_COLORS[name]
        canvas.paint(r['body'], lambda U, V, f=BODY_PAINT[name]: (f(U, V), np.ones(U.shape)))
        canvas.paint(r['caudal'], paint_caudal(base, ray))
        canvas.paint(r['dorsal'], paint_dorsal(base, ray))
        canvas.paint(r['small'], paint_small(base, ray))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image('carp', path)


# ---------- montagem ----------
def make_fish(i, name, material, suffix=''):
    mb = build_mesh(i)
    obj = mb.to_object(f'carp-{name}{suffix}', material)
    arm = rig.build_armature(f'carp-{name}{suffix}-rig', bones())
    rig.bind(obj, arm)
    return mb, obj, arm


def cube_10cm():
    cube = bpy.data.objects.new('cubo-10cm', bpy.data.meshes.new('cubo-10cm'))
    h = 0.05
    cube.data.from_pydata(
        [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)], [],
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
    )
    cube.data.materials.append(preview.flat_material('cubo-10cm', (0.1, 0.75, 0.9)))
    bpy.context.scene.collection.objects.link(cube)
    return cube


def main():
    export.reset_scene()
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
    image = paint_texture(os.path.join(ROOT, 'assets-src', 'textures', 'carp.png'))
    material = preview.make_material('carp', image, cutout=True)

    fish = [make_fish(i, name, material) for i, name in enumerate(VARIANTS)]
    tris = fish[0][0].triangles

    length = SNOUT - TAIL_TIP
    height = max(b[2] for b in BODY) + max(b[3] for b in BODY) + 0.046  # com a dorsal
    width = 2 * 0.078  # de ponta a ponta das peitorais
    export.write_json(
        os.path.join(ROOT, 'frontend', 'src', 'data', 'carp-skeleton.json'),
        {
            'generatedBy': 'tools/blender/build-carp.py',
            'variants': [f'carp-{v}' for v in VARIANTS],
            'measures': {'length': round(length, 3), 'height': round(height, 3), 'width': round(width, 3),
                         'snout': SNOUT, 'tailTip': TAIL_TIP},
            'bones': rig.local_positions(bones()),
        },
    )
    export.save_blend(os.path.join(ROOT, 'assets-src', 'carp.blend'))
    objects = [o for _, mesh_obj, arm in fish for o in (arm, mesh_obj)]
    glb = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', 'carp.glb'), objects)

    # ---------- prévia ----------
    # Cada pelagem numa fileira (x do Blender); a cópia nadando fica ao lado, fora do .glb
    gap = 1.0
    swim = []
    for i, name in enumerate(VARIANTS):
        _, obj, arm = fish[i]
        arm.location.x = i * gap
        _, twin, twin_arm = make_fish(i, name, material, suffix='-nadando')
        twin_arm.location = (i * gap, 2.0, 0)
        rig.pose(twin_arm, {'head': (0, -6, 0), 'tail_1': (0, 14, 0), 'tail_2': (0, 20, 0), 'tail_3': (0, 26, 0),
                            'fin_L': (0, 0, -20), 'fin_R': (0, 0, 20)})
        swim.append(twin)
    preview.setup_scene(height=0.8)
    cube = cube_10cm()
    tiles = []
    everything = [o for _, obj, _ in fish for o in (obj,)] + swim
    for i in range(len(VARIANTS)):
        main_obj = fish[i][1]
        hide_main = [o for o in everything if o is not main_obj]
        hide_swim = [o for o in everything if o is not swim[i]]
        here = (i * gap, 0.0, 0.0)
        tiles += [
            dict(az=0, el=89, center=here, size=0.72, hide=hide_main),
            dict(az=90, el=0, center=here, size=0.72, hide=hide_main),
            dict(az=35, el=32, center=here, size=0.72, hide=hide_main),
            dict(az=0, el=89, center=(i * gap, 2.0, 0.0), size=0.72, hide=hide_swim),
        ]
    # o cubo fica num canto de cada quadro (mesma distância do peixe em todos)
    png = os.path.join(ROOT, 'docs', 'previews', 'carp.png')
    os.makedirs(os.path.dirname(png), exist_ok=True)
    rows = []
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(len(VARIANTS)):
            part = os.path.join(tmp, f'row-{i}.png')
            row_tiles = tiles[i * 4:i * 4 + 4]
            for t in row_tiles:
                t['hide'] = list(t['hide'])
            cube.location = (i * gap + 0.25, -0.24, -0.12)
            cube_swim = cube.copy()
            cube_swim.data = cube.data
            bpy.context.scene.collection.objects.link(cube_swim)
            cube_swim.location = (i * gap + 0.25, 2.0 - 0.24, -0.12)
            for t in row_tiles[:3]:
                t['hide'].append(cube_swim)
            row_tiles[3]['hide'].append(cube)
            preview.render_grid(part, row_tiles, cols=4, res=(360, 300))
            bpy.data.objects.remove(cube_swim)
            img = bpy.data.images.load(part)
            w, hgt = img.size
            px = np.empty(w * hgt * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            rows.append(px.reshape(hgt, w, 4))
            bpy.data.images.remove(img)
    sheet = np.concatenate(rows[::-1], axis=0)  # a linha 0 da imagem do Blender é a de baixo
    hgt, w, _ = sheet.shape
    out = bpy.data.images.new('preview-carp', w, hgt, alpha=False)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = png
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)

    print(f'CARP triangulos={tris} (cada pelagem) comprimento={length:.2f} altura={height:.2f} largura={width:.2f} m')
    if tris > BUDGET:
        print(f'CARP AVISO passou do orcamento: {tris} > {BUDGET} triangulos')
    print(f'CARP_OK glb={glb / 1024:.0f} KB textura={TEX}x{TEX}px previa=docs/previews/carp.png')


main()
