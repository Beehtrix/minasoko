"""
Fluxo comum dos personagens detalhados (Nagi, Mogu): peças em superfícies paramétricas
(lib/surface.py), normal map e cor por peça (lib/bake.py), prévias em cinza e com cor.
"""
import os

import bpy

from . import bake, preview, rig
from .mesh import MeshBuilder

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def build_mesh(center, limbs):
    """
    Junta as peças do meio e as do lado esquerdo (espelhadas para o direito). Devolve a malha e as
    faces do lado esquerdo dos membros, que dividem o UV com o lado direito.
    """
    body = MeshBuilder()
    for s in center:
        s.add_to(body)
    side = MeshBuilder()
    for s in limbs:
        s.add_to(side)
    first = len(body.faces)
    body.both_sides(side)
    return body, range(first, first + len(side.faces))


def first_of_each_rect(surfaces):
    """As peças que dividem um retângulo (dedos, cordões) usam o mapa da primeira."""
    seen, out = set(), []
    for s in surfaces:
        if s.rect not in seen:
            seen.add(s.rect)
            out.append(s)
    return out


def bake_normals(owners, size, name, path):
    canvas = bake.NormalCanvas(size)
    for s in owners:
        canvas.bake(s)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return canvas.to_image(name, path)


def paint_color(owners, rects, paint, size, fill):
    """`rects`: {nome: retângulo}; `paint`: {nome: função de pintura (U, V, P)}."""
    names = {rect: name for name, rect in rects.items()}
    canvas = bake.ColorCanvas(size, fill=tuple(fill))
    for s in owners:
        canvas.paint(s, paint[names[s.rect]])
    return canvas


def set_pose(arm_obj, rotations):
    for bone in arm_obj.pose.bones:
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = (1, 0, 0, 0)
    rig.pose(arm_obj, rotations)
    bpy.context.view_layer.update()


def use_cycles(samples=24):
    """Prévia em Cycles: o EEVEE vaza luz entre camadas finas (roupa, membranas)."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True


def render_sheets(arm_obj, prefix, closeups, relaxed, poses, res=(520, 860), close_res=(520, 520)):
    """
    Folhas de prévia em docs/previews: `<prefix>.png` (quatro vistas na pose `relaxed`), um close por
    item de `closeups` (nome, altura do centro, altura enquadrada) e uma folha por pose de teste.
    """
    out = os.path.join(ROOT, 'docs', 'previews')
    set_pose(arm_obj, relaxed)
    preview.render_views(os.path.join(out, f'{prefix}.png'), arm_obj, res=res)
    for name, center, height in closeups:
        preview.render_views(os.path.join(out, f'{prefix}-{name}.png'), arm_obj, center=center, height=height, res=close_res)
    for i, p in enumerate(poses):
        set_pose(arm_obj, p)
        preview.render_views(os.path.join(out, f'{prefix}-pose-{i + 1}.png'), arm_obj, angles=(-35, 90, 180), res=res)
    set_pose(arm_obj, {})
