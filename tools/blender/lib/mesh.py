"""
Construção de malhas low-poly por "loft": anéis (seções) ligados ao longo de um caminho.

Tudo é descrito no espaço do JOGO (x = direita do mundo, y = cima, z = frente do personagem)
e convertido para o Blender (z para cima, personagem olhando para -Y) só na hora de criar o objeto.
Em cada anel, u = 0,5 é a frente e a costura (u = 0 e 1) fica atrás.
"""
import math

import bpy
from mathutils import Vector

UV_PAD = 0.004  # margem dentro de cada retângulo do atlas, contra vazamento entre vizinhos


def to_bl(p):
    """Jogo (x, y, z) -> Blender (x, -z, y)."""
    return (p[0], -p[2], p[1])


def ring(c, rx, rz=None, w=None, rz_back=None, u_axis=(1, 0, 0), f_axis=(0, 0, 1), power=1.0, mod=None):
    """
    Um anel do loft.
      c        centro (x, y, z)
      rx       raio no eixo lateral (u_axis)
      rz       raio para a frente (f_axis); rz_back = raio para trás, se diferente
      w        pesos de osso: dict {osso: peso} ou função(posição) -> dict
      power    < 1 deixa o anel mais quadrado
      mod      função(ângulo a partir da frente, em rad) -> multiplicador do raio
    """
    return {
        'c': Vector(c), 'rx': rx, 'rz': rx if rz is None else rz, 'rz_back': rz_back, 'w': w or {},
        'u_axis': Vector(u_axis), 'f_axis': Vector(f_axis), 'power': power, 'mod': mod,
    }


def in_rect(rect, u, v):
    """Coordenada (u, v) de 0 a 1 levada para dentro de um retângulo do atlas, com margem."""
    u0, v0, u1, v1 = rect
    return (u0 + UV_PAD + (u1 - u0 - 2 * UV_PAD) * u, v0 + UV_PAD + (v1 - v0 - 2 * UV_PAD) * v)


def ring_vs(rings):
    """Coordenada v (0 a 1) de cada anel, pela distância acumulada entre centros."""
    d = [0.0]
    for a, b in zip(rings, rings[1:]):
        d.append(d[-1] + max((b['c'] - a['c']).length, 1e-5))
    return [x / d[-1] for x in d]


class MeshBuilder:
    def __init__(self):
        self.verts = []    # Vector, espaço do jogo
        self.weights = []  # dict por vértice
        self.faces = []    # tuplas de índices
        self.uvs = []      # lista de (u, v) por face, na ordem dos vértices
        self.smooth = []   # bool por face
        self.normals = {}  # índice do vértice -> normal escolhida à mão (espaço do jogo)
        self.skip_bake = set()  # faces que não escrevem nos mapas assados (dividem o UV com outras)

    # ---------- loft ----------
    def loft(self, rings, rect, segments=8, cap_start=False, cap_end=False, phase=0.0, smooth=True):
        n = segments
        base = len(self.verts)
        first_face = len(self.faces)
        vs = ring_vs(rings)
        u0, v0, u1, v1 = rect
        u0 += UV_PAD; v0 += UV_PAD; u1 -= UV_PAD; v1 -= UV_PAD

        def uv(i, v):
            return (u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * v)

        for r in rings:
            for i in range(n):
                th = 2 * math.pi * i / n + math.pi + phase
                s, co = math.sin(th), math.cos(th)
                if r['power'] != 1.0:
                    s = math.copysign(abs(s) ** r['power'], s)
                    co = math.copysign(abs(co) ** r['power'], co)
                rz = r['rz'] if co >= 0 or r['rz_back'] is None else r['rz_back']
                k = r['mod'](math.atan2(s, co)) if r['mod'] else 1.0
                p = r['c'] + r['u_axis'] * (r['rx'] * s * k) + r['f_axis'] * (rz * co * k)
                self.verts.append(p)
                self.weights.append(r['w'](p) if callable(r['w']) else dict(r['w']))

        for ri in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                a = base + ri * n + i
                b = base + ri * n + j
                c = base + (ri + 1) * n + j
                d = base + (ri + 1) * n + i
                self.faces.append((a, b, c, d))
                self.uvs.append([uv(i, vs[ri]), uv(i + 1, vs[ri]), uv(i + 1, vs[ri + 1]), uv(i, vs[ri + 1])])
                self.smooth.append(smooth)

        for is_end, enabled in ((False, cap_start), (True, cap_end)):
            if not enabled:
                continue
            ri = len(rings) - 1 if is_end else 0
            r = rings[ri]
            center = len(self.verts)
            self.verts.append(r['c'].copy())
            self.weights.append(r['w'](r['c']) if callable(r['w']) else dict(r['w']))
            for i in range(n):
                j = (i + 1) % n
                a = base + ri * n + i
                b = base + ri * n + j
                tri = (a, b, center) if is_end else (b, a, center)
                uvs = [uv(i, vs[ri]), uv(i + 1, vs[ri]), uv(i + 0.5, vs[ri])]
                self.faces.append(tri)
                self.uvs.append(uvs if is_end else [uvs[1], uvs[0], uvs[2]])
                self.smooth.append(smooth)

        # Garante normais para fora: compara a 1ª face com a direção centro -> face
        f = self.faces[first_face]
        p = [self.verts[i] for i in f]
        normal = (p[1] - p[0]).cross(p[2] - p[0])
        outward = sum(p, Vector()) / len(p) - (rings[0]['c'] + rings[1]['c']) / 2
        if normal.dot(outward) < 0:
            for k in range(first_face, len(self.faces)):
                self.faces[k] = tuple(reversed(self.faces[k]))
                self.uvs[k] = list(reversed(self.uvs[k]))
        return vs

    # ---------- placas ----------
    def add_face(self, points, uvs, rect=(0, 0, 1, 1), smooth=False, normals=None):
        """
        Uma face solta (placa de folhagem, por exemplo). `uvs` vão de 0 a 1 dentro de `rect`.
        `normals`: uma normal por ponto, para a luz tratar a placa como parte de um volume.
        """
        base = len(self.verts)
        for i, p in enumerate(points):
            if normals:
                self.normals[len(self.verts)] = Vector(normals[i]).normalized()
            self.verts.append(Vector(p))
            self.weights.append({})
        self.faces.append(tuple(range(base, base + len(points))))
        self.uvs.append([in_rect(rect, u, v) for u, v in uvs])
        self.smooth.append(smooth)

    def add_fan(self, center, rim, uv_center, uv_rim, rect=(0, 0, 1, 1), smooth=True, normals=None):
        """
        Leque de triângulos com vértices compartilhados: um centro e uma volta de pontos em torno.
        `normals`: normal do centro seguida das normais da volta.
        """
        base = len(self.verts)
        for i, p in enumerate([center] + list(rim)):
            if normals:
                self.normals[len(self.verts)] = Vector(normals[i]).normalized()
            self.verts.append(Vector(p))
            self.weights.append({})
        uv = [in_rect(rect, *uv_center)] + [in_rect(rect, u, v) for u, v in uv_rim]
        n = len(rim)
        for i in range(n):
            j = (i + 1) % n
            self.faces.append((base, base + 1 + j, base + 1 + i))
            self.uvs.append([uv[0], uv[1 + j], uv[1 + i]])
            self.smooth.append(smooth)

    # ---------- composição ----------
    def merge(self, other):
        base = len(self.verts)
        self.verts += [v.copy() for v in other.verts]
        self.weights += [dict(w) for w in other.weights]
        self.skip_bake.update(i + len(self.faces) for i in other.skip_bake)
        self.faces += [tuple(i + base for i in f) for f in other.faces]
        self.uvs += [list(u) for u in other.uvs]
        self.smooth += list(other.smooth)
        self.normals.update({i + base: n.copy() for i, n in other.normals.items()})
        return self

    def mirrored(self):
        """Cópia espelhada em x, trocando ossos _L <-> _R."""
        def swap(name):
            if name.endswith('_L'):
                return name[:-2] + '_R'
            if name.endswith('_R'):
                return name[:-2] + '_L'
            return name

        m = MeshBuilder()
        m.verts = [Vector((-v.x, v.y, v.z)) for v in self.verts]
        m.weights = [{swap(k): w for k, w in d.items()} for d in self.weights]
        m.faces = [tuple(reversed(f)) for f in self.faces]
        m.uvs = [list(reversed(u)) for u in self.uvs]
        m.smooth = list(self.smooth)
        m.skip_bake = set(self.skip_bake)
        m.normals = {i: Vector((-n.x, n.y, n.z)) for i, n in self.normals.items()}
        return m

    def both_sides(self, part):
        """Adiciona a parte (feita para o lado esquerdo, +x) e o seu espelho."""
        self.merge(part)
        self.merge(part.mirrored())
        return self

    @property
    def triangles(self):
        return sum(len(f) - 2 for f in self.faces)

    # ---------- Blender ----------
    def to_object(self, name, material=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([to_bl(v) for v in self.verts], [], self.faces)
        uv_layer = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            for loop_index, uv in zip(poly.loop_indices, self.uvs[poly.index]):
                uv_layer.data[loop_index].uv = uv
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        mesh.update()
        if self.normals:
            # Normais escolhidas à mão onde houver; nas outras, a normal calculada pelo Blender
            mesh.normals_split_custom_set_from_vertices(
                [to_bl(self.normals[i]) if i in self.normals else tuple(v.normal) for i, v in enumerate(mesh.vertices)]
            )
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        if material:
            mesh.materials.append(material)

        groups = {}
        for vi, w in enumerate(self.weights):
            total = sum(w.values())
            if total <= 0:
                continue
            for bone, weight in w.items():
                if weight <= 0:
                    continue
                if bone not in groups:
                    groups[bone] = obj.vertex_groups.new(name=bone)
                groups[bone].add([vi], weight / total, 'REPLACE')
        return obj
