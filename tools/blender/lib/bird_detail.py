"""
Kit 2 dos pássaros: o mesmo contrato e o mesmo esqueleto de lib/bird.py (onze ossos, asas abertas no
descanso, .json de medidas), com o corpo no nível dos personagens detalhados.

O que muda em relação ao kit 1:
  - corpo, pescoço e cabeça, bico, pernas e dedos são superfícies paramétricas (lib/surface.py),
    lisas, com relevo na malha (olho, comissura do bico, joelho, escamas grossas) e penas no normal
    map (escamas de pena em fileiras sobrepostas);
  - a asa ganha volume: um braço com as coberteiras (uma casca grossa na borda da frente) por cima
    da placa das rêmiges, que continua recortada pelo alfa (o contorno das penas, os dedos da ponta),
    agora curvada e com o normal map das hastes;
  - a cauda é uma placa em leque com o mesmo alfa, levemente em V;
  - plumas: cartões recortados pelo alfa enraizados no corpo (penas de enfeite, crista, topete);
  - cor e normal map de 512 px (256 nos pássaros pequenos), oclusão assada, WebP dentro do .glb.

Contrato (o jogo depende dele, ver frontend/src/wildlife/): igual ao de lib/bird.py, com duas
diferenças: a textura passa de 128 px e o material leva também o normal map (duas imagens no .glb).

Medidas (`spec`): iguais às do kit 1, com campos a mais opcionais:
  body   (z, y, meia-largura, meia-altura de cima[, meia-altura de baixo[, potência]]); o anel do meio
         (índice len // 2) dá o osso `body`: com mais anéis, mantenha-o no meio
  neck   (z, y, meia-largura, raio de cima[, raio de baixo[, potência]])
  beak   dict(length, radius, drop, height=1.0, hook=0.0, gape=0.5): `height` = altura/largura do
         bico; `hook` = quanto a ponta curva para baixo (rapinas); `gape` = até onde vai a boca
  wing   o do kit 1 e mais: covert=0.45 (fração da corda coberta pelo braço), thick=0.06 (espessura do
         braço / corda), camber=0.06 (curva da placa / corda), droop=0.0 (a ponta cai, metros)
  tail   o do kit 1 e mais: vee=0.12 (quanto as bordas sobem, fração da largura)
  legs   o do kit 1 e mais: thigh=2.2 (raio da coxa emplumada / raio), toes=dict(length, spread=28,
         back=0.5, radius=0.6) (comprimento do dedo do meio; abertura em graus; dedo de trás em fração;
         raio em fração do raio da perna)
  segments opcional: dict(peça=(colunas, fileiras)); peças: body, head, beak, covert, leg, toe

Em cada peça u = 0,5 é: as costas (corpo), a nuca (pescoço e cabeça), o lado de cima (bico, braço da
asa), a frente (perna, dedo). v vai da cauda ao peito, do peito ao alto da cabeça, da base à ponta,
do ombro à ponta da asa, do quadril ao chão.
"""
import fcntl
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

from . import bake, export, preview, rig
from .animal import _across
from .animal_detail import (TUFT_VARIANTS, _add_tufts, _dist, blob, eye_relief, groove, paint_eye,  # noqa: F401
                            paint_tufts, ridge, seg_dist, tufts)
from .bird import _apply_pose, bones_of, measures, perched_pose, tail_alpha, wing_alpha  # noqa: F401
from .mesh import MeshBuilder, UV_PAD, ring
from .surface import Surface
from .textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

TEX = 512
BUDGET = 2500


def cell(x0, y0, x1, y1):
    return (x0 / 16, y0 / 16, x1 / 16, y1 / 16)


RECT = {
    'wing': cell(0, 0, 10, 6),       # placa das rêmiges: u do ombro (0) à ponta (1); v da borda de trás (0) à da frente (1)
    'tail': cell(10, 0, 14, 6),      # u de um lado ao outro; v da ponta (0) à base (1)
    'covert': cell(14, 0, 16, 6),    # braço da asa: u em volta (0,5 = em cima, 0,75 = borda da frente); v do ombro à ponta
    'body': cell(0, 8, 8, 16),
    'head': cell(8, 8, 12, 16),
    'beak': cell(12, 12, 14, 16),
    'leg': cell(14, 12, 15, 16),
    'toe': cell(15, 12, 16, 16),
    'plume': cell(12, 8, 16, 12),    # cartões de pena: TUFT_VARIANTS colunas
    'extra': cell(0, 6, 8, 8),
    'extra2': cell(8, 6, 16, 8),
}
SEGMENTS = dict(body=(16, 14), head=(12, 22), beak=(8, 6), covert=(8, 10), leg=(6, 8), toe=(4, 3))


# ---------- penas ----------
def feather_scales(U, V, cols, rows, flow=-1, seed=0):
    """
    Escamas de pena, de 0 a 1: fileiras deslocadas de penas de ponta redonda, cada uma subindo até a
    borda livre e caindo sob a seguinte. `flow` = -1: a borda livre fica para o lado de v menor (o
    corpo vai da cauda ao peito e as penas apontam para trás).
    """
    jitter = 0.15 * perlin2(U * cols * 0.5, V * rows * 0.5, (max(1, cols // 2), None), seed)
    y = V * rows * (-flow) + jitter
    row = np.floor(y)
    x = U * cols + 0.5 * (np.mod(row, 2))
    fx = x - np.floor(x) - 0.5
    t = y - row + 0.32 * (2 * fx) ** 2
    return np.mod(t, 1.0)


def feather_micro(length, girth, size=0.012, depth=0.0004, flow=-1, seed=0, mask=None):
    """Relevo fino das penas de contorno (vai para o normal map). `size` = largura de uma pena."""
    cols = max(6, int(round(girth / size)))
    rows = length / (size * 0.8)

    def fn(U, V, P):
        s = feather_scales(U, V, cols, rows, flow, seed)
        h = depth * (smoothstep(0.0, 0.85, s) - smoothstep(0.85, 1.0, s) * 0.9)
        h = h + depth * 0.25 * perlin2(U * cols * 4, V * rows * 2, (cols * 4, None), seed + 3)
        return h * mask(U, V, P) if mask else h
    return fn


def scutes_micro(length, girth, size=0.004, depth=0.00035, seed=0):
    """Escamas da perna: anéis atravessados, com as juntas afundadas."""
    rows = length / size
    cols = max(4, int(round(girth / (size * 1.5))))

    def fn(U, V, P):
        y = V * rows
        x = U * cols + 0.5 * np.mod(np.floor(y), 2)
        e = np.minimum(np.abs(y - np.round(y)), 0.6 * np.abs(x - np.round(x)))
        return -depth * np.exp(-(e / 0.12) ** 2)
    return fn


def remige_height(U, V, count=12, seed=0):
    """Altura (0 a 1) da placa da asa: a haste de cada rêmige e o vane caindo para o lado de trás."""
    x = U * count + 0.12 * perlin2(U * 3, V * 3, (None, None), seed)
    f = x - np.floor(x)
    shaft = np.exp(-((f - 0.25) / 0.04) ** 2)
    vane = 1 - f
    coverts = smoothstep(0.55, 0.62, V) * (0.6 + 0.4 * np.mod(U * count * 1.6 + 0.3 * np.floor(V * 6), 1.0))
    return 0.5 * vane + 0.6 * shaft + 0.4 * coverts


def tail_height(U, V, count=6):
    x = U * count
    f = x - np.floor(x)
    return 0.5 * (1 - np.abs(f - 0.5) * 2) + 0.5 * np.exp(-((f - 0.5) / 0.05) ** 2)


def bake_height(canvas, rect, height_fn, size_u, size_v, depth):
    """
    Normal map de uma placa a partir de uma altura h(U, V) (0 a 1). `size_u`, `size_v` = metros que o
    retângulo cobre em u e em v; `depth` = metros de relevo para h = 1.
    """
    rows, cols, U, V = bake.texel_grid(rect, canvas.size)
    h = height_fn(U, V) * depth
    du = size_u / max(U.shape[1], 1)
    dv = size_v / max(U.shape[0], 1)
    gy, gx = np.gradient(h, dv, du)
    n = np.stack([-gx, -gy, np.ones_like(h)], axis=-1)
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    canvas.px[rows, cols] = n * 0.5 + 0.5


def paint_rect(canvas, rect, fn):
    """Pinta um retângulo do atlas que não é superfície (placa): fn(U, V) -> cor ou (cor, alfa)."""
    rows, cols, U, V = bake.texel_grid(rect, canvas.size)
    out = fn(np.clip(U, 0, 1), np.clip(V, 0, 1))
    if isinstance(out, tuple):
        out, alpha = out
        if canvas.alpha is None:
            canvas.alpha = np.ones((canvas.size, canvas.size))
        canvas.alpha[rows, cols] = np.clip(alpha, 0, 1)
    canvas.px[rows, cols] = np.asarray(out, dtype=np.float64) * np.ones(U.shape + (1,))


def feather_alpha(U, V, seed=0, lacy=0.0):
    """Alfa de uma pena solta: haste no meio, vane de ponta redonda; `lacy` abre as barbas (pluma)."""
    half = 0.42 * np.sin(np.pi * np.clip(V * 0.92 + 0.08, 0, 1)) ** 0.6
    inside = np.abs(U - 0.5) < half
    if lacy:
        barbs = np.abs(np.sin((V * 26 + np.abs(U - 0.5) * 9) * np.pi))
        inside &= (barbs > lacy) | (np.abs(U - 0.5) < 0.04)
    return inside.astype(float)


# ---------- anéis ----------
def _opt(t, i, default):
    return t[i] if len(t) > i else default


def base_spec(spec):
    """O spec só com os campos do kit 1 (para `measures` e `bones_of`)."""
    out = dict(spec)
    for k in ('body', 'neck'):
        out[k] = [tuple(r[:4]) for r in spec[k]]
    return out


def body_rings(spec):
    return [ring((0, b[1], b[0]), b[2], b[3], w={'body': 1}, rz_back=_opt(b, 4, None), power=_opt(b, 5, 1.0),
                 u_axis=(1, 0, 0), f_axis=(0, 1, 0)) for b in spec['body']]


def neck_rings(spec):
    neck = spec['neck']
    out = []
    for i, n in enumerate(neck):
        bone = 'head' if i >= spec['head'] else 'neck'
        w = {bone: 1} if i > 0 else {'body': 0.5, 'neck': 0.5}
        out.append(ring((0, n[1], n[0]), n[2], n[3], w=w, rz_back=_opt(n, 4, None), power=_opt(n, 5, 1.0),
                        u_axis=(1, 0, 0), f_axis=_across(neck, i)))
    return out


def beak_frame(spec):
    """(base, frente, cima) do bico, como no kit 1."""
    neck = spec['neck']
    a, b = neck[-2], neck[-1]
    d = Vector((0, b[1] - a[1], b[0] - a[0])).normalized()
    forward = Vector((0, -0.15, 1)).normalized() if abs(d.z) < 0.5 else d
    base = Vector((0, b[1] - neck[-1][3] * 0.25, b[0])) + forward * neck[-1][3] * 0.5
    up = Vector((0, forward.z, -forward.y))
    return base, forward, up


def beak_rings(spec):
    beak = spec['beak']
    base, forward, up = beak_frame(spec)
    base = base - forward * beak['radius'] * 0.8          # a base entra na cabeça
    L = beak['length'] + beak['radius'] * 0.8
    out = []
    for t in np.linspace(0, 1, 7):
        drop = beak.get('drop', 0) * t * t + beak.get('hook', 0) * smoothstep(0.6, 1.0, t) ** 2
        c = base + forward * L * t - Vector((0, drop, 0))
        k = (1 - t) ** 0.85 * (1 - 0.88 * t ** 6)
        r = max(beak['radius'] * k, 0.0006)
        out.append(ring(tuple(c), r, max(r * beak.get('height', 1.0), 0.0006), w={'head': 1},
                        u_axis=(1, 0, 0), f_axis=tuple(up)))
    return out


def _chord(wing, x):
    span = wing['tip']
    if x <= wing['wrist']:
        t = x / wing['wrist']
        return wing['chord_root'] * (1 - t) + wing['chord_wrist'] * t
    t = (x - wing['wrist']) / (span - wing['wrist'])
    return wing['chord_wrist'] * (1 - t) + wing['chord_tip'] * t


def _front(wing, x):
    sz = wing['shoulder'][2]
    return sz + wing['chord_root'] * 0.38 - wing.get('sweep', 0) * x / wing['tip']


def _wing_y(wing, x, f):
    """Altura da placa a `x` do ombro e na fração `f` da corda (0 = borda da frente)."""
    sy = wing['shoulder'][1]
    chord = _chord(wing, x)
    return sy + wing.get('camber', 0.06) * chord * math.sin(math.pi * min(f * 1.3, 1.0)) - wing.get('droop', 0.0) * (x / wing['tip']) ** 2


def _wing_weight(wing, x):
    blend = wing['wrist'] * 0.12
    t = float(smoothstep(wing['wrist'] - blend, wing['wrist'] + blend, x))
    return {'wing_L': 1 - t, 'wingtip_L': t} if 0 < t < 1 else ({'wing_L': 1} if t == 0 else {'wingtip_L': 1})


def covert_rings(spec):
    """O braço da asa: uma casca grossa sobre a frente da placa, do ombro até perto da ponta."""
    wing = spec['wing']
    sx = wing['shoulder'][0]
    frac = wing.get('covert', 0.55)
    thick = wing.get('thick', 0.05)
    out = []
    xs = [-0.02 * wing['tip']] + list(np.linspace(0.0, wing['tip'] * 0.93, 8)[1:])
    for x in xs:
        xc = max(x, 0.0)
        chord = _chord(wing, xc)
        k = 1 - 0.55 * (xc / wing['tip']) ** 1.5
        half = chord * frac * k / 2
        z = _front(wing, xc) - half * 0.92
        # assenta sobre a corcova da placa (a curva sobe até um terço da corda)
        y = wing['shoulder'][1] + wing.get('camber', 0.06) * chord * 0.95 - wing.get('droop', 0.0) * (xc / wing['tip']) ** 2 \
            + chord * thick * k * 0.15
        w = _wing_weight(wing, x)
        # bojudo em cima, quase rente à placa embaixo
        out.append(ring((sx + x, y, z), half, chord * thick * k, w=w, rz_back=chord * thick * k * 0.3,
                        u_axis=(0, 0, 1), f_axis=(0, 1, 0)))
    return out


def leg_rings(spec):
    legs = spec['legs']
    hx, hy, hz = legs['hip']
    r = legs['radius']
    thigh = legs.get('thigh', 2.2)
    f = foot_y(spec)
    # folgas proporcionais ao quadril: em ave de perna curta os anéis não podem trocar de ordem
    pts = [(hy + min(0.01, 0.12 * hy), r * thigh * 1.1), (hy - min(0.02, 0.15 * hy), r * thigh), (hy * 0.82, r * 1.25),
           (hy * 0.6, r * 1.05), (hy * 0.45, r * 1.25), (hy * 0.38, r * 1.0), (max(0.05 * hy, 2 * f), r * 0.95),
           (f, r * 1.05), (f / 3, r * 0.9)]
    return [ring((hx, y, hz), rr, rr, w={'leg_L': 1}, u_axis=(1, 0, 0), f_axis=(0, 0, 1)) for y, rr in pts]


def foot_y(spec):
    """Altura do tornozelo: 1,2 cm nas aves altas, menos nas de perna curta."""
    return min(0.012, 0.12 * spec['legs']['hip'][1])


def toe_rings(spec):
    """Os quatro dedos (três para a frente, um para trás), cada um uma lista de anéis."""
    legs = spec['legs']
    hx, hy, hz = legs['hip']
    toes = dict(length=legs['foot'], spread=28, back=0.5, radius=0.6)
    toes.update(legs.get('toes', {}))
    r = legs['radius'] * toes['radius']
    out = []
    for ang, length in ((-toes['spread'], 0.85), (0, 1.0), (toes['spread'], 0.85), (180, toes['back'])):
        a = math.radians(ang)
        d = Vector((math.sin(a), 0, math.cos(a)))
        L = toes['length'] * length
        f = foot_y(spec)
        pts = [Vector((hx, f * 0.83, hz)) + d * L * t + Vector((0, f * 0.33 * (1 - t) - f * 0.17 * t * t, 0)) for t in (0.0, 0.35, 0.7, 0.92, 1.0)]
        radii = [r * 1.25, r, r * 0.85, r * 0.6, r * 0.15]
        out.append([ring(tuple(p), rr, rr * 0.8, w={'leg_L': 1}, u_axis=tuple(d.cross(Vector((0, 1, 0))).normalized()),
                         f_axis=(0, 1, 0)) for p, rr in zip(pts, radii)])
    return out


def ring_lengths(rings):
    cs = [Vector(r['c']) for r in rings]
    length = sum((b - a).length for a, b in zip(cs, cs[1:]))
    girth = sum(math.pi * (r['rx'] + (r['rz'] + (r['rz_back'] or r['rz'])) / 2) for r in rings) / len(rings)
    return max(length, 1e-3), max(girth, 1e-3)


# ---------- placas ----------
def _plate(builder, grid, uvs, rect, weights, normal=(0, 1, 0)):
    """Placa em grade: `grid` e `uvs` são listas de fileiras de pontos; normais escolhidas à mão."""
    n = Vector(normal)
    for i in range(len(grid) - 1):
        for j in range(len(grid[0]) - 1):
            pts = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            uv = [uvs[i][j], uvs[i][j + 1], uvs[i + 1][j + 1], uvs[i + 1][j]]
            ws = [weights[i][j], weights[i][j + 1], weights[i + 1][j + 1], weights[i + 1][j]]
            if (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[3]) - Vector(pts[0])).dot(n) < 0:
                pts, uv, ws = pts[::-1], uv[::-1], ws[::-1]
            builder.add_face(pts, uv, rect, smooth=True, normals=[n] * 4)
            for k, w in zip(range(len(builder.verts) - 4, len(builder.verts)), ws):
                builder.weights[k] = dict(w)


def wing_plate(builder, spec, rect, nx=9, nz=4):
    """A placa das rêmiges da asa esquerda, curvada, com as coordenadas do kit 1."""
    wing = spec['wing']
    sx = wing['shoulder'][0]
    span = wing['tip']
    widest = max(wing['chord_root'], wing['chord_wrist'], wing['chord_tip'])
    xs = sorted(set(list(np.linspace(0, span, nx)) + [wing['wrist']]))
    grid, uvs, ws = [], [], []
    for x in xs:
        chord = _chord(wing, x)
        front = _front(wing, x)
        row, uv, w = [], [], []
        for f in np.linspace(0, 1, nz):
            z = front - chord * f
            row.append((sx + x, _wing_y(wing, x, f), z))
            uv.append((x / span, 1.0 - chord * f / widest))
            w.append(_wing_weight(wing, x))
        grid.append(row)
        uvs.append(uv)
        ws.append(w)
    _plate(builder, grid, uvs, rect, ws)


def tail_plate(builder, spec, rect, nv=3, nu=4):
    tail = spec['tail']
    ty, tz = tail['base']
    wb, wt = tail['width_base'] / 2, tail['width_tip'] / 2
    end_y, end_z = ty + tail.get('lift', 0), tz - tail['length']
    vee = tail.get('vee', 0.12)
    widest = max(wb, wt)
    grid, uvs, ws = [], [], []
    for t in np.linspace(0, 1, nv):          # da base à ponta
        half = wb * (1 - t) + wt * t
        y0 = ty * (1 - t) + end_y * t
        z = tz * (1 - t) + end_z * t
        row, uv, w = [], [], []
        for a in np.linspace(-1, 1, nu):
            row.append((a * half, y0 + vee * half * 2 * abs(a) - 0.004, z))
            uv.append((0.5 + 0.5 * a * half / widest, 1 - t))
            w.append({'tail': 1})
        grid.append(row)
        uvs.append(uv)
        ws.append(w)
    _plate(builder, grid, uvs, rect, ws)


# ---------- montagem ----------
def surfaces(spec, relief=None, rect=None):
    """
    As peças do pássaro em dict: body, head, beak (no meio), covert, leg, toes (lado esquerdo).
    `relief`: {peça: dict(disp=fn, micro=fn, ...)}; sem `micro`, cada peça ganha as penas padrão.
    """
    rect = rect or RECT
    relief = relief or {}
    seg = dict(SEGMENTS)
    seg.update(spec.get('segments', {}))
    rings = dict(body=body_rings(spec), head=neck_rings(spec), beak=beak_rings(spec), covert=covert_rings(spec), leg=leg_rings(spec))
    caps = dict(body=dict(cap_start=True, cap_end=True), head=dict(cap_end=0.003), beak=dict(cap_end=True),
                covert=dict(cap_end=0.004), leg=dict(cap_start=True, cap_end=True))
    out = {}
    for name, rr in rings.items():
        cols, rows = seg[name]
        length, girth = ring_lengths(rr)
        opts = dict(caps[name])
        if name in ('body', 'head'):
            opts['micro'] = feather_micro(length, girth, size=max(girth / 10, 0.004), flow=-1 if name == 'body' else 1, seed=len(out) * 7)
        elif name == 'covert':
            opts['micro'] = feather_micro(length, girth, size=max(girth / 8, 0.006), flow=1, seed=5)
        elif name == 'leg':
            opts['micro'] = scutes_micro(length, girth, size=max(girth / 6, 0.002))
        opts.update(relief.get(name, {}))
        out[name] = Surface(rr, rect[name], cols, rows, **opts)
    cols, rows = seg['toe']
    out['toes'] = []
    for rr in toe_rings(spec):
        length, girth = ring_lengths(rr)
        opts = dict(micro=scutes_micro(length, girth, size=max(girth / 5, 0.0015)), cap_start=True, cap_end=True)
        opts.update(relief.get('toe', {}))
        out['toes'].append(Surface(rr, rect['toe'], cols, rows, **opts))
    return out


# Asa fechada, como no jogo (frontend/src/wildlife/bird-pose.ts): dobra para trás rente ao corpo, a
# borda da frente sobe e encosta na espinha, e a asa encolhe (o braço dobrado em Z tem metade do
# comprimento, a corda fica estreita): assenta no flanco e as pontas chegam à cauda.
FOLD_YAW = 86.0
FOLD_DROOP = -100.0
FOLD_SPAN = 0.55
FOLD_CHORD = 0.62
TIP_SHRINK = 0.8


def folded_pose(pitch=25.0):
    return perched_pose(pitch=pitch, fold=FOLD_YAW, droop=FOLD_DROOP, tuck=TIP_SHRINK)


def apply_pose(arm, pose):
    """Pose do kit 1, mais a asa encolhida (no comprimento e na corda) quando ela está dobrada."""
    _apply_pose(arm, pose)
    if 'wing_L' in pose and pose['wing_L'][0] == 'fold':
        for name in ('wing_L', 'wing_R'):
            rest = arm.data.bones[name].matrix_local.to_3x3()
            span = max(range(3), key=lambda i: abs(rest.col[i].x))    # x do jogo = x do Blender
            chord = max(range(3), key=lambda i: abs(rest.col[i].y))   # z do jogo = y do Blender
            scale = [1.0, 1.0, 1.0]
            scale[span] = FOLD_SPAN
            scale[chord] = FOLD_CHORD
            arm.pose.bones[name].scale = scale


def _sheet(png, tiles, cols, res):
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview.render_grid(png, tiles, cols=cols, res=res)


def finish(species, spec, parts, paint, plates, center=(), limbs=(), plumes=(), plume_colors=(), plume_alpha=None,
           budget=BUDGET, pose=None, rect=None, tex=TEX, fill=(0.5, 0.5, 0.5), ao_strength=0.75, relief_tone=2.0):
    """
    Fecha uma espécie no kit 2.
      parts         as peças de `surfaces(spec, relief)`
      paint         {retângulo: fn(U, V, P) -> cor} para body, head, beak, covert, leg, toe e as peças a mais
      plates        {'wing': fn(U, V) -> (cor, alfa), 'tail': idem}: as placas recortadas (ver wing_alpha
                    e tail_alpha); 'wing_height' e 'tail_height' opcionais: fn(U, V) -> 0 a 1, o relevo
      center/limbs  peças a mais (Surface) do meio e do lado esquerdo
      plumes        lista de `tufts(...)` (de lib/animal_detail) com rect 'plume'; plume_colors =
                    (raiz, ponta) de cada variante; plume_alpha = forma (padrão: feather_alpha)
    Gera o mesmo que o kit 1 (.blend, .glb, .json, prévia) mais assets-src/textures/bird-<espécie>-normal.png,
    docs/previews/bird-<espécie>-clay.png (só a forma) e -head.png (a cabeça de perto).
    """
    name = f'bird-{species}'
    tag = name.upper().replace('-', '_')
    rect = rect or RECT
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
    export.reset_scene()

    mid = [parts['body'], parts['head'], parts['beak']] + list(center)
    side_parts = [parts['covert'], parts['leg']] + list(parts['toes']) + list(limbs)
    center_ids = {id(s) for s in mid}
    body = MeshBuilder()
    for s in mid:
        s.add_to(body)
    plate_first = len(body.faces)
    tail_plate(body, spec, rect['tail'])
    tail_faces = set(range(plate_first, len(body.faces)))
    side = MeshBuilder()
    for s in side_parts:
        s.add_to(side)
    wing_plate(side, spec, rect['wing'])
    for t in plumes:
        _add_tufts(body if id(t['surface']) in center_ids else side, t, rect['plume'])
    first = len(body.faces)
    body.both_sides(side)
    left_faces = set(range(first, first + len(side.faces)))
    del tail_faces

    owners, seen = [], set()
    for s in mid + side_parts:
        if s.rect not in seen:
            seen.add(s.rect)
            owners.append(s)
    textures = os.path.join(ROOT, 'assets-src', 'textures')
    os.makedirs(textures, exist_ok=True)
    wing, tail = spec['wing'], spec['tail']
    canvas_n = bake.NormalCanvas(tex)
    for s in owners:
        canvas_n.bake(s)
    widest = max(wing['chord_root'], wing['chord_wrist'], wing['chord_tip'])
    bake_height(canvas_n, rect['wing'], plates.get('wing_height', remige_height), wing['tip'], widest, 0.002)
    bake_height(canvas_n, rect['tail'], plates.get('tail_height', tail_height), max(tail['width_base'], tail['width_tip']),
                tail['length'], 0.0015)
    normal = canvas_n.to_image(f'{name}-normal', os.path.join(textures, f'{name}-normal.png'))

    bones = bones_of(base_spec(spec))
    size = measures(base_spec(spec))
    clay = preview.flat_material(f'{name}-clay', (0.42, 0.42, 0.44))
    bake.add_normal_map(clay, normal)
    mesh_obj = body.to_object(species, clay)
    arm_obj = rig.build_armature(f'{species}-rig', bones)
    rig.bind(mesh_obj, arm_obj)
    preview.setup_scene(height=1.0)

    ao = bake.bake_ao(mesh_obj, tex // 2, skip_faces=left_faces | body.skip_bake, distance=max(size['length'] * 0.12, 0.02))
    color = bake.ColorCanvas(tex, fill=tuple(fill))
    names = {r: k for k, r in rect.items()}
    for s in owners:
        color.paint(s, paint[names[s.rect]], relief=relief_tone)
    color.multiply(ao, ao_strength)
    # As placas ficam fora da oclusão: são uma folha só, vista dos dois lados, e a sombra do braço da
    # asa (que só existe em cima) sairia como uma faixa escura também embaixo e na asa dobrada
    paint_rect(color, rect['wing'], plates['wing'])
    paint_rect(color, rect['tail'], plates['tail'])
    if plume_colors:
        paint_tufts(color, rect['plume'], plume_colors, alpha_fn=plume_alpha or feather_alpha)
    if color.alpha is None:
        color.alpha = np.ones((tex, tex))
    image = color.to_image(name, os.path.join(textures, f'{name}.png'))
    material = preview.make_material(name, image, cutout=True)
    bake.add_normal_map(material, normal)

    export.write_json(
        os.path.join(ROOT, 'frontend', 'src', 'data', f'{name}-skeleton.json'),
        {'generatedBy': f'tools/blender/build-{name}.py', 'measures': size, 'bones': rig.local_positions(bones)},
    )
    mesh_obj.data.materials.clear()
    mesh_obj.data.materials.append(material)
    export.save_blend(os.path.join(ROOT, 'assets-src', f'{name}.blend'))
    glb = export.export_glb(os.path.join(ROOT, 'frontend', 'public', 'assets', 'models', f'{name}.glb'),
                            [arm_obj, mesh_obj], tangents=True, webp=88)

    # Prévia: asas abertas em cima; embaixo, uma segunda ave pousada
    gap = (size['span'] * 0.5 + max(size['length'], 0.3)) * 3
    twin_mesh = body.to_object(f'{species}-pousado', material)
    twin_arm = rig.build_armature(f'{species}-pousado-rig', bones)
    rig.bind(twin_mesh, twin_arm)
    twin_arm.location.x = gap
    apply_pose(twin_arm, pose or folded_pose())
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    cube = bpy.data.objects.new('cubo-10cm', bpy.data.meshes.new('cubo-10cm'))
    h = 0.05
    cube.data.from_pydata(
        [(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0), (-h, -h, 2 * h), (h, -h, 2 * h), (h, h, 2 * h), (-h, h, 2 * h)], [],
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
    )
    cube.data.materials.append(preview.flat_material('cubo-10cm', (0.1, 0.75, 0.9)))
    bpy.context.scene.collection.objects.link(cube)
    frame = max(size['span'], size['length'], size['height']) * 1.25
    perched = max(size['length'], size['height'] * 1.6, 0.2) * 1.7
    mid_y = size['height'] * 0.5
    front = size['length'] * 0.2
    open_tiles = [dict(az=az, el=el, center=(0.0, -front, mid_y), size=frame, hide=[twin_mesh]) for az, el in ((0, 88), (155, 14), (90, 6))]
    perch_tiles = [dict(az=az, el=el, center=(gap, -front, mid_y), size=perched, hide=[mesh_obj]) for az, el in ((150, 16), (90, 6), (25, 30))]
    # cabeça de perto, na ave pousada: o centro segue o osso da cabeça já na pose
    bpy.context.view_layer.update()
    neck = spec['neck']
    hc = neck[spec['head']]
    m = twin_arm.matrix_world @ twin_arm.pose.bones['head'].matrix
    fwd = (m.to_3x3() @ Vector((0, -1, 0))).normalized()
    head_c = tuple(m.translation + fwd * spec['beak']['length'] * 0.45)
    head_size = max(spec['beak']['length'] * 2.4, (neck[-1][0] - hc[0]) * 4, 0.08)
    out = os.path.join(ROOT, 'docs', 'previews')
    os.makedirs(out, exist_ok=True)

    def sheets(png, material_now):
        for obj in (mesh_obj, twin_mesh):
            obj.data.materials.clear()
            obj.data.materials.append(material_now)
        with tempfile.TemporaryDirectory() as tmp:
            rows = []
            for i, (tiles, x, s) in enumerate(((open_tiles, 0.0, frame), (perch_tiles, gap, perched))):
                cube.location = (x - s * 0.4 - 0.06, -front, 0)
                part = os.path.join(tmp, f'row-{i}.png')
                _sheet(part, tiles, 3, (420, 360))
                img = bpy.data.images.load(part)
                w, hgt = img.size
                px = np.empty(w * hgt * 4, dtype=np.float32)
                img.pixels.foreach_get(px)
                rows.append(px.reshape(hgt, w, 4))
                bpy.data.images.remove(img)
            sheet = np.concatenate(rows[::-1], axis=0)
            hgt, w, _ = sheet.shape
            img = bpy.data.images.new('preview-bird', w, hgt, alpha=False)
            img.pixels.foreach_set(sheet.ravel())
            img.filepath_raw = png
            img.file_format = 'PNG'
            img.save()
            bpy.data.images.remove(img)

    sheets(os.path.join(out, f'{name}-clay.png'), clay)
    sheets(os.path.join(out, f'{name}.png'), material)
    cube.location = (gap + 10, 0, 0)
    _sheet(os.path.join(out, f'{name}-head.png'),
           [dict(az=az, el=el, center=head_c, size=head_size, hide=[mesh_obj]) for az, el in ((90, 4), (35, 10), (0, 4), (150, 20))], 4, (420, 420))

    print(f'{tag} triangulos={body.triangles} envergadura={size["span"]:.2f} comprimento={size["length"]:.2f} '
          f'altura={size["height"]:.2f} perna={size["legLength"]:.2f} m')
    if body.triangles > budget:
        print(f'{tag} AVISO passou do orcamento: {body.triangles} > {budget} triangulos')
    print(f'{tag}_OK glb={glb / 1024:.0f} KB textura={tex}px previa=docs/previews/{name}.png (-clay, -head)')
    return mesh_obj, arm_obj
