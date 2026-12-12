"""Salvar o .blend, exportar o .glb e escrever dados para o jogo."""
import json
import os

import bpy


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=path)


def export_glb(path, objects, images=True, tangents=False, webp=None, colors=False):
    """
    `images=False`: o .glb leva só os nomes dos materiais; o jogo aplica texturas compartilhadas.
    `colors`: exporta a cor de vértice ativa (`COLOR_0`; nas construções, a oclusão assada).
    `tangents`: exporta tangentes (modelos com normal map). `webp`: qualidade (0 a 100) para gravar
    as texturas em WebP, bem menores que PNG.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_animations=False,
        export_skins=True,
        export_image_format=('WEBP' if webp else 'AUTO') if images else 'NONE',
        export_tangents=tangents,
        **({'export_image_quality': webp} if webp else {}),
        **({'export_vertex_color': 'ACTIVE', 'export_all_vertex_colors': False} if colors else {}),
    )
    return os.path.getsize(path)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
