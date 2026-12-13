"""
Desgaste do Templo dos Sinos Afundados (fase 7), comum aos modelos do templo (porta, sino, balança,
ruínas, claustro): a mancha de maré na cor de vértice, cracas, algas, lodo, pedras soltas e caixas
orientadas. É o vocabulário do porão afundado (build-sunken-cellar.py), generalizado para uma linha
d'água em qualquer altura.

A mancha é cor de vértice (`finish(tint=...)` multiplica a oclusão assada), sem textura nova:
  - abaixo da linha d'água: pedra/madeira molhada, escura e esverdeada, limo nas faces de cima;
  - logo acima da linha: uma faixa clara de sal;
  - acima: seco, com musgo em manchas nas faces de cima;
  - bronze com verdete (verde, nunca ciano: o ciano frio é dos Afogados);
  - `orange(p)` marca o que é interativo (a corda da fechadura, a tira do tronco do sino): o papel
    tingido de laranja.
Para a linha sair nítida, as faces grandes precisam ser cortadas nela: use `vface`/`sbox` com
`splits` (as alturas da maré).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from . import arch_style as S
from .textures import fbm2

UP = Vector((0, 1, 0))


# =================== ruído e cores ===================
def noise(p, scale=1.6, seed=3):
    """fBm de Perlin de 0 a 1 num ponto 3D (dois planos cruzados de ruído 2D)."""
    a = fbm2(np.array([p.x * scale + p.z * 0.61 * scale]), np.array([p.y * scale]), 3, seed=seed)[0]
    c = fbm2(np.array([p.z * scale - p.x * 0.37 * scale]), np.array([p.y * scale * 0.9 + 7.3]), 3, seed=seed + 11)[0]
    return max(0.0, min(1.0, 0.5 + 0.55 * (a + c) / 2))


def mix(a, c, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, c))


def scale(col, k):
    return tuple(min(1.0, c * k) for c in col)


WET_DEEP = (0.3, 0.35, 0.27)       # pedra no fundo, sempre molhada
WET_HIGH = (0.46, 0.52, 0.38)      # pedra molhada logo abaixo da linha
SALT_COL = (1.0, 0.98, 0.92)       # faixa de sal
DRY = (0.78, 0.78, 0.74)           # pedra seca, acinzentada
MOSS = (0.48, 0.66, 0.32)
SLIME = (0.4, 0.5, 0.3)
BRONZE_CLEAN = (0.95, 0.88, 0.8)
VERDIGRIS = (0.5, 0.95, 0.62)      # verdete: verde (o ciano frio é dos Afogados)
ORANGE = (1.0, 0.56, 0.2)          # sobre o papel claro: laranja do que é interativo
WEED = (0.3, 0.42, 0.2)            # alga (palha tingida)


def make_tint(tide=1.2, salt=0.1, low=0.0, orange=None, dry_wood=(0.72, 0.7, 0.64), wet_wood=(0.5, 0.52, 0.44),
              lacquer=(0.45, 0.72, 0.68), seaweed=None, extra=None):
    """
    A função `tint(peça, material, ponto, normal, centro)` de `finish`: a maré até `tide` metros
    (pela altura do centro da face), a faixa de sal até `tide + salt`, `low` = o fundo (onde fica mais
    escuro). `orange(p, centro)`: True onde o papel vira a tira laranja do que é interativo.
    `seaweed(p, centro)`: True onde a palha é alga (padrão: abaixo da linha). `extra`: função que
    responde antes (devolve uma cor, ou None para seguir o padrão).
    """
    top = tide + salt

    def tint(piece, mat, p, n, c):
        if extra is not None:
            r = extra(piece, mat, p, n, c)
            if r is not None:
                return r
        k = 0.9 + 0.18 * noise(p, 1.3)
        wet = c.y < tide - 1e-4
        if mat in (S.STONE, S.GRANITE, S.DRYSTONE):
            if wet:
                col = mix(WET_DEEP, WET_HIGH, (p.y - low) / max(tide - low, 0.1))
                if n.y > 0.6:
                    col = mix(col, SLIME, 0.5)
                return scale(col, k)
            if c.y < top - 1e-4:
                return scale(SALT_COL, 0.96 + 0.06 * noise(p, 4.0))
            col = DRY
            m = noise(p, 1.1, seed=9)
            if n.y > 0.6:
                col = mix(col, MOSS, max(0.0, (m - 0.35) * 2.2))
            else:
                col = mix(col, MOSS, max(0.0, (m - 0.55) * 1.4))
            return scale(col, k)
        if mat == S.EARTH:                       # reboco de barro: escurecido e manchado embaixo
            if wet:
                return scale((0.36, 0.4, 0.28), k)
            if c.y < top - 1e-4:
                return scale((0.95, 0.93, 0.86), k)
            return scale(mix((0.68, 0.66, 0.6), (0.5, 0.58, 0.4), noise(p, 0.9, seed=4) - 0.3), k)
        if mat == S.PLASTER:                     # cracas (e reboco, se houver)
            return (0.86, 0.84, 0.76) if wet else (0.78, 0.78, 0.72)
        if mat in (S.WOOD, S.DARK):
            col = wet_wood if wet else dry_wood
            if not wet and c.y < top + 0.05:
                col = scale(col, 1.12)
            return scale(col, k)
        if mat == S.LACQUER:                     # laca desbotada; embaixo, limo por cima
            col = lacquer
            if wet:
                col = mix(col, (0.25, 0.4, 0.28), 0.6)
            else:
                col = mix(col, (0.6, 0.66, 0.5), max(0.0, noise(p, 1.4, seed=6) - 0.55) * 1.5)
            return scale(col, k)
        if mat == S.BRONZE:
            m = noise(p, 3.0, seed=21)
            m = min(1.0, max(0.0, 0.15 + 1.3 * (m - 0.35) + (0.35 if wet else 0.0)))
            return mix(BRONZE_CLEAN, VERDIGRIS, m)
        if mat in (S.TILE, S.KAWARA):
            return scale(mix((0.82, 0.84, 0.78), (0.6, 0.7, 0.48), noise(p, 2.0, seed=5) - 0.25), k)
        if mat == S.THATCH:
            is_weed = seaweed(p, c) if seaweed is not None else wet
            if is_weed:
                return scale(WEED, k)
            if n.y > 0.6:                        # manchas chatas viradas para cima: musgo
                return scale((0.42, 0.62, 0.3), k)
            return scale((0.7, 0.66, 0.52), k)
        if mat == S.PAPER:
            if orange is not None and orange(p, c):
                return ORANGE
            return (0.8, 0.76, 0.64)
        if mat == S.BASALT:
            return (0.3, 0.3, 0.3)
        return None

    return tint


# =================== faces cortadas na linha d'água ===================
def vface(b, mat, P, u0, u1, y0, y1, out, splits=(), holes=()):
    """
    Face vertical de u0 a u1 e y0 a y1 (P(u, y) -> ponto), cortada nas alturas `splits` (para a
    linha d'água sair nítida) e sem os buracos [(ua, ub, ya, yb)].
    """
    ys = sorted({y0, y1} | {s for s in splits if y0 + 1e-4 < s < y1 - 1e-4}
                | {h for hole in holes for h in hole[2:] if y0 + 1e-4 < h < y1 - 1e-4})
    for ya, yb in zip(ys, ys[1:]):
        ym = (ya + yb) / 2
        u, segs = u0, []
        for ha, hb, hy0, hy1 in sorted(holes):
            if hy0 < ym < hy1:
                if ha > u:
                    segs.append((u, ha))
                u = max(u, hb)
        if u < u1:
            segs.append((u, u1))
        for ua, ub in segs:
            b.quad(mat, [P(ua, ya), P(ub, ya), P(ub, yb), P(ua, yb)], out=out)


def along_x(z):
    return lambda u, y: Vector((u, y, z))


def along_z(x):
    return lambda u, y: Vector((x, y, u))


def sbox(b, mat, lo, hi, faces='xXyYzZ', along='y', splits=()):
    """Caixa alinhada com as faces de lado cortadas nas alturas `splits` (b.box não corta)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    if 'x' in faces:
        vface(b, mat, along_z(x0), z0, z1, y0, y1, (-1, 0, 0), splits)
    if 'X' in faces:
        vface(b, mat, along_z(x1), z0, z1, y0, y1, (1, 0, 0), splits)
    if 'z' in faces:
        vface(b, mat, along_x(z0), x0, x1, y0, y1, (0, 0, -1), splits)
    if 'Z' in faces:
        vface(b, mat, along_x(z1), x0, x1, y0, y1, (0, 0, 1), splits)
    rest = ''.join(f for f in faces if f in 'yY')
    if rest:
        b.box(mat, lo, hi, along=along, faces=rest)


# =================== caixas orientadas ===================
def rot_axes(yaw=0.0, pitch=0.0, roll=0.0):
    """Eixos (U, V, W) girados: yaw em torno de y, pitch em torno de x, roll em torno de z (radianos)."""
    m = Matrix.Rotation(yaw, 3, 'Y') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Z')
    return m @ Vector((1, 0, 0)), m @ Vector((0, 1, 0)), m @ Vector((0, 0, 1))


def obox(b, mat, c, axes, half, faces='xXyYzZ'):
    """Caixa orientada: centro `c`, eixos (U, V, W) e meias medidas (hu, hv, hw)."""
    c = Vector(c)
    U, V, W = (Vector(a) for a in axes)
    hu, hv, hw = half

    def P(i, j, k):
        return c + U * (i * hu) + V * (j * hv) + W * (k * hw)

    spec = {
        'x': ([(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)], -U),
        'X': ([(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], U),
        'y': ([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], -V),
        'Y': ([(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)], V),
        'z': ([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)], -W),
        'Z': ([(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], W),
    }
    for f in faces:
        pts, out = spec[f]
        b.quad(mat, [P(*q) for q in pts], out=out)


def beam_box(b, mat, a, c, w, h, faces='xXyYzZ', roll=0.0):
    """Caixa orientada de `a` até `c` (o eixo U segue o comprimento), seção w (lado) x h (altura)."""
    a, c = Vector(a), Vector(c)
    d = c - a
    U = d.normalized()
    side = UP.cross(U)
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    V = U.cross(side).normalized()
    if roll:
        R = Matrix.Rotation(roll, 3, U)
        side, V = R @ side, R @ V
    obox(b, mat, (a + c) / 2, (U, V, side), (d.length / 2, h / 2, w / 2), faces=faces)


# =================== vida da maré ===================
def frame_of(n):
    """Dois vetores tangentes a uma superfície de normal `n`."""
    n = Vector(n).normalized()
    t = n.cross(UP) if abs(n.y) < 0.9 else n.cross(Vector((1, 0, 0)))
    t.normalize()
    return t, n.cross(t).normalized()


def barnacle(b, rng, p, n, r):
    """Craca: cone baixo de quatro lados, achatado, com a boca no topo."""
    n = Vector(n).normalized()
    t, s = frame_of(n)
    p = Vector(p) - n * 0.004
    h = r * rng.uniform(0.7, 1.0)
    a0 = rng.uniform(0, 2 * math.pi)
    base, top = [], []
    for j in range(4):
        a = a0 + 2 * math.pi * j / 4
        d = t * math.cos(a) + s * math.sin(a)
        base.append(p + d * r * rng.uniform(0.85, 1.1))
        top.append(p + n * h + d * r * 0.42)
    for j in range(4):
        k = (j + 1) % 4
        mid = (base[j] + base[k]) / 2 - p
        b.quad(S.PLASTER, [base[j], base[k], top[k], top[j]], out=mid + n * 0.4)
    b.quad(S.PLASTER, top, out=n)


def barnacles(b, rng, P, n, u0, u1, y0, y1, count, size=(0.018, 0.034), bias=1.5):
    """Cracas espalhadas numa face (P(u, y) -> ponto, normal `n`), em grupos, mais densas embaixo."""
    made = 0
    if u1 - u0 < 0.08 or y1 - y0 < 0.08:
        return
    while made < count:
        cu = rng.uniform(u0, u1)
        cy = y0 + (y1 - y0) * rng.random() ** bias
        for _ in range(rng.randint(2, 5)):
            if made >= count:
                break
            u = min(max(cu + rng.uniform(-0.09, 0.09), u0 + 0.03), u1 - 0.03)
            y = min(max(cy + rng.uniform(-0.07, 0.07), y0 + 0.03), y1 - 0.03)
            barnacle(b, rng, P(u, y), n, rng.uniform(*size))
            made += 1


def weed(b, rng, top, n, length, width=0.06):
    """Fita de alga pendurada de `top`, colada na face de normal `n` (três segmentos, balançando)."""
    n = Vector(n).normalized()
    t, _ = frame_of(n)
    pts = [Vector(top) + n * 0.012]
    for i in range(3):
        sway = t * rng.uniform(-0.04, 0.04)
        pts.append(pts[-1] + Vector((0, -length / 3, 0)) + sway + n * 0.008)
    for i in range(3):
        w0, w1 = width * (1 - i / 4), width * (1 - (i + 1) / 4)
        b.quad(S.THATCH, [pts[i] - t * w0 / 2, pts[i] + t * w0 / 2, pts[i + 1] + t * w1 / 2, pts[i + 1] - t * w1 / 2],
               out=n)


def patch(b, rng, mat, c, n, r, k=7, lift=0.012):
    """Mancha chata e irregular (musgo, lodo) colada numa superfície de normal `n`."""
    n = Vector(n).normalized()
    t, s = frame_of(n)
    a0 = rng.uniform(0, 2 * math.pi)
    pts = []
    for j in range(k):
        a = a0 + 2 * math.pi * j / k
        rr = r * rng.uniform(0.6, 1.15)
        pts.append(Vector(c) + n * lift + (t * math.cos(a) + s * math.sin(a) * rng.uniform(0.7, 1.0)) * rr)
    b.quad(mat, pts, out=n)


def salt_line(b, rng, P, n, u0, u1, tide, step=0.35, rise=(0.03, 0.08)):
    """A marca da maré: fita clara de sal logo acima de `tide`, de borda de cima irregular."""
    n = Vector(n)
    k = max(1, int((u1 - u0) / step))
    us = [u0 + (u1 - u0) * i / k for i in range(k + 1)]
    tops = [tide + rng.uniform(*rise) for _ in us]
    for i in range(k):
        a, c = us[i], us[i + 1]
        b.quad(S.PLASTER, [P(a, tide - 0.012) + n * 0.003, P(c, tide - 0.012) + n * 0.003,
                           P(c, tops[i + 1]) + n * 0.003, P(a, tops[i]) + n * 0.003], out=n)


def rock(b, rng, x, z, y, size=1.0, mat=S.STONE):
    """Pedra solta: tronco de pirâmide torto assentado em y."""
    rx, rz, h = (rng.uniform(0.13, 0.19) * size, rng.uniform(0.15, 0.22) * size, rng.uniform(0.1, 0.15) * size)
    yaw = rng.uniform(-0.6, 0.6)
    c, s = math.cos(yaw), math.sin(yaw)

    def corner(sx, sz, k):
        px, pz = sx * rx * k, sz * rz * k
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, y - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    y_top = y + h * rng.uniform(0.8, 1.0)
    top = [(px, y_top + rng.uniform(-0.015, 0.015), pz) for px, pz in
           (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(mat, [base[i], base[j], top[j], top[i]], out=mid)
    for i in (1, 2):
        b.quad(mat, [top[0], top[i], top[i + 1]], out=(0, 1, 0))


def tuft(b, rng, base, h=None, mat=S.THATCH):
    """Tufo de capim: três lâminas cruzadas, dos dois lados."""
    base = Vector(base)
    h = h or rng.uniform(0.18, 0.32)
    for j in range(3):
        a = rng.uniform(0, math.pi) + j * math.pi / 3
        d = Vector((math.cos(a), 0, math.sin(a)))
        lean = Vector((rng.uniform(-0.06, 0.06), 0, rng.uniform(-0.06, 0.06)))
        w = 0.07
        pts = [base - d * w, base + d * w, base + lean + UP * h]
        nn = d.cross(UP)
        b.quad(mat, pts, out=nn)
        b.quad(mat, pts, out=-nn)


def crack(b, rng, P, n, u, y_top, y_bottom):
    """Rachadura escura em zigue-zague descendo a parede (fitas finas de basalto rente à face)."""
    n = Vector(n)
    pts = [(u, y_top)]
    while pts[-1][1] > y_bottom:
        pu, py = pts[-1]
        pts.append((pu + rng.uniform(-0.12, 0.12), max(y_bottom, py - rng.uniform(0.12, 0.28))))
    for (ua, ya), (uc, yc) in zip(pts, pts[1:]):
        wa, wc = rng.uniform(0.012, 0.026), rng.uniform(0.012, 0.026)
        a, c = P(ua, ya) + n * 0.004, P(uc, yc) + n * 0.004
        t = (P(ua + 1, ya) - P(ua, ya)).normalized()
        b.quad(S.BASALT, [a - t * wa, a + t * wa, c + t * wc, c - t * wc], out=n)


# =================== prévia: girar nós nos pivôs ===================
def turn_node(name, pivot, deg, axis='X'):
    """
    Gira o objeto do nó `name` (já no .blend, depois de `finish`) `deg` graus em torno do eixo do
    jogo `axis` ('X' ou 'Y') passando por `pivot` (espaço do jogo, relativo à peça). Só para a
    prévia: o jogo gira os nós com pivotNodes (world/tide-bells.ts).
    """
    import bpy
    from .mesh import to_bl
    ob = bpy.data.objects[name]
    p = Vector(to_bl(pivot))
    bl_axis = {'X': 'X', 'Y': 'Z'}[axis]
    ob.matrix_basis = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, bl_axis) @ Matrix.Translation(-p)


def translate_node(name, dy):
    """Sobe o nó `name` `dy` metros (y do jogo = z do Blender). Só para a prévia."""
    import bpy
    ob = bpy.data.objects[name]
    ob.matrix_basis = Matrix.Translation(Vector((0, 0, dy)))


def reset_node(name):
    import bpy
    bpy.data.objects[name].matrix_basis = Matrix.Identity(4)


def render_shots(prefix, shots, piece_index=0, pieces=None):
    """
    Renderiza quadros extras depois de `finish` (com o lock de render da máquina): cada um é
    (rótulo, quadro, antes) onde `antes()` arruma os nós (girar a porta, subir a comporta) e o
    quadro tem `center` no espaço do jogo relativo à peça `piece` do quadro (padrão: a primeira).
    Gera docs/previews/<prefix>-<rótulo>.png.
    """
    import fcntl
    import os
    import tempfile

    import bpy
    from . import preview
    from .architecture import ROOT
    from .mesh import to_bl
    hide = [o for o in bpy.data.objects if o.name.endswith('_col') or o.name == 'scale-figure']
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for label, shot, before in shots:
            shot = dict(shot)
            piece = shot.pop('piece', None)
            root = bpy.data.objects[piece] if piece else None
            if before:
                before()
            bpy.context.view_layer.update()
            off = root.location if root is not None else Vector()
            shot['center'] = off + Vector(to_bl(shot['center']))
            shot.setdefault('hide', hide)
            res = shot.pop('res', (900, 700))
            preview.render_grid(os.path.join(ROOT, 'docs', 'previews', f'{prefix}-{label}.png'), [shot], cols=1, res=res)
