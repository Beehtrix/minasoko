"""
Esqueleto. Todos os ossos ficam alinhados com o mundo (apontando para cima no Blender), de modo
que, no .glb, a rotação de descanso de cada osso é a identidade. Assim as animações do jogo,
escritas em eixos do mundo, valem direto, sem conversão.
"""
import bpy
from mathutils import Vector

from .mesh import to_bl


def build_armature(name, bones):
    """bones: lista de (nome, pai ou None, posição absoluta no espaço do jogo)."""
    arm = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    for bone_name, parent, pos in bones:
        eb = arm.edit_bones.new(bone_name)
        eb.head = Vector(to_bl(pos))
        eb.tail = eb.head + Vector((0, 0, 0.06))
        eb.align_roll(Vector((0, -1, 0)))
        if parent:
            eb.parent = arm.edit_bones[parent]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    obj.show_in_front = True
    return obj


def bind(mesh_obj, arm_obj):
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm_obj


def local_positions(bones):
    """Posição de cada osso relativa ao pai (para o jogo e os testes)."""
    absolute = {name: Vector(pos) for name, _, pos in bones}
    out = []
    for name, parent, pos in bones:
        p = Vector(pos) - absolute[parent] if parent else Vector(pos)
        out.append({'name': name, 'parent': parent, 'position': [round(c, 5) for c in p]})
    return out
