"""
Kit 2 dos animais de quatro patas: o mesmo contrato e o mesmo esqueleto de lib/animal.py (catorze
ossos, pose de descanso, .json de medidas), com a pele no nível dos personagens detalhados.

O que muda em relação ao kit 1:
  - cada peça (tronco, pescoço e cabeça, cauda, patas, orelhas) é uma superfície paramétrica
    (lib/surface.py): os anéis do `spec` viram pontos de controle de uma spline, e a silhueta sai
    lisa, sem facetas;
  - relevo grande na malha (focinho, órbita e globo do olho, ombro, jarrete, dedos, casco) e relevo
    fino no normal map (os fios do pelo), pelas funções `disp` e `micro` de cada peça;
  - orelhas em volume, em concha, em vez de placas;
  - tufos de pelo: cartões recortados pelo alfa enraizados na pele (bochecha, peito, cauda,
    crina), que quebram a silhueta;
  - cor de 512 px com oclusão assada e normal map de 512 px, em WebP dentro do .glb.

Contrato (o jogo depende dele, ver frontend/src/wildlife/): igual ao de lib/animal.py, com duas
diferenças: a textura é de 512 px e o material leva também o normal map (duas imagens no .glb).

Medidas (`spec`), em metros, no espaço do jogo (x = direita, y = cima, z = frente). Iguais às do kit 1,
com campos a mais opcionais no fim de cada anel:
  body   (z, y, meia-largura, meia-altura de cima[, meia-altura de baixo[, potência]])
  neck   (z, y, meia-largura, raio de cima[, raio de baixo[, potência]]); `head` = índice da cabeça
  tail   (z, y, meia-largura, raio de cima[, raio de baixo[, potência]])
  fore   dict(rings=[(x, y, z, raio em x, raio na frente[, raio atrás[, potência]]), ...], joint=i)
  hind   idem
  ears   dict(at, length, width, out, back, face, cup=0.5, thick=0.006, point=0.6, bend=0.0)
         `point` 0 = orelha redonda (tanuki), 1 = pontuda (raposa); `cup` = fundo da concha, em
         fração da meia largura; `bend` dobra a ponta para trás (metros)
  segments  opcional: dict(peça=(colunas, fileiras)); peças: body, head, tail, fore, hind, ear
  rows      opcional: dict(peça=função t -> v), para concentrar fileiras (t e v de 0 a 1)
Os ossos saem dos mesmos anéis do kit 1 (o primeiro anel e o do `joint` de cada pata, o primeiro
anel de `neck`, o de índice `head` e o primeiro da cauda): mantê-los iguais mantém o esqueleto.

Em cada peça u = 0,5 é: o lombo (tronco), a nuca e a testa (pescoço e cabeça), o lado de cima
(cauda), a frente (patas), a frente da concha (orelha). v vai da garupa ao peito, do peito ao
focinho, da base à ponta, do ombro ao chão, da base à ponta.
"""
import fcntl
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

from . import bake, export, preview, rig
from .animal import BONES, _across, _cube, bones_of, measures, stride_pose  # noqa: F401
from .mesh import MeshBuilder, UV_PAD, ring
from .surface import Surface, tube  # noqa: F401
from .textures import fbm2, mix, perlin2, smoothstep, srgb  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

TEX = 512
AO_TEX = 256    # a oclusão é suave: metade da resolução basta
BUDGET = 3500


def cell(x0, y0, x1, y1):
    """Retângulo do atlas em dezesseis avos do lado."""
    return (x0 / 16, y0 / 16, x1 / 16, y1 / 16)


# Atlas padrão (a espécie pode trocar por outro com as mesmas chaves e somar as suas)
RECT = {
    'body': cell(0, 8, 10, 16),
    'head': cell(10, 8, 16, 16),
    'fore': cell(0, 0, 3, 8),
    'hind': cell(3, 0, 6, 8),
    'tail': cell(6, 0, 9, 8),
    'tuft': cell(9, 0, 13, 4),      # cartões de pelo: TUFT_VARIANTS colunas, uma cor de tufo em cada
    'ear': cell(9, 4, 11, 8),
    'extra2': cell(11, 4, 13, 8),   # livre: casco, presa, o que a espécie quiser
    'extra': cell(13, 0, 16, 8),    # livre: galhada, crina
}
TUFT_VARIANTS = 4

SEGMENTS = dict(body=(18, 16), head=(20, 20), tail=(12, 12), fore=(8, 13), hind=(8, 13), ear=(10, 6))


# ---------- relevo por posição (P = pontos da superfície lisa; espelhado em x por padrão) ----------
def _dist(P, c, mirror=True):
    x = np.abs(P[..., 0]) if mirror else P[..., 0]
    return np.sqrt((x - c[0]) ** 2 + (P[..., 1] - c[1]) ** 2 + (P[..., 2] - c[2]) ** 2)


def blob(P, c, r, h, mirror=True):
    """Calombo (ou cova, com h < 0) gaussiano de raio r centrado em c."""
    return h * np.exp(-(_dist(P, c, mirror) / r) ** 2)


def seg_dist(P, a, b, mirror=True):
    """Distância de cada ponto ao segmento a-b."""
    Q = P.copy()
    if mirror:
        Q[..., 0] = np.abs(Q[..., 0])
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    ab = b - a
    t = np.clip(np.sum((Q - a) * ab, axis=-1) / max(float(ab @ ab), 1e-12), 0, 1)
    return np.linalg.norm(Q - (a + t[..., None] * ab), axis=-1)


def groove(P, a, b, width, depth, mirror=True):
    """Sulco (depth > 0 afunda) ao longo do segmento a-b: boca, separação dos dedos, fenda do casco."""
    return -depth * np.exp(-(seg_dist(P, a, b, mirror) / width) ** 2)


def ridge(P, a, b, width, height, mirror=True):
    """Crista ao longo do segmento a-b: arcada, tendão, músculo."""
    return height * np.exp(-(seg_dist(P, a, b, mirror) / width) ** 2)


def eye_relief(P, c, r, bulge=0.4, socket=0.35, lid=0.15):
    """
    Olho: globo saliente de raio r em c, a pálpebra em volta e a órbita afundada além dela.
    Os dois lados (espelhado em x). Devolve metros.
    """
    d = _dist(P, c) / r
    globe = bulge * r * np.sqrt(np.clip(1 - d ** 2, 0, 1))
    rim = lid * r * np.exp(-((d - 1.0) / 0.22) ** 2)
    hollow = -socket * r * np.exp(-((d - 1.6) / 0.45) ** 2)
    return globe + rim + hollow


def eye_mask(P, c, r):
    """(dentro do olho, distância relativa ao centro) para pintar íris, pupila e brilho."""
    d = _dist(P, c) / r
    return (d < 1.0).astype(float), d


def paint_eye(col, P, c, r, iris, pupil=0.45, ring_col=None, slit=None):
    """
    Pinta o olho na cor `col`: borda escura, íris, pupila (redonda, ou em fenda: slit = 'v' ou 'h')
    e o brilho fixo, um ponto claro em cima e à frente, como nos jogos da época.
    """
    inside, d = eye_mask(P, c, r)
    rim = smoothstep(0.86, 1.0, d) * inside
    col = mix(col, iris, inside)
    if slit:
        x = np.abs(P[..., 0]) - c[0]
        dy = (P[..., 1] - c[1]) / r
        dz = (P[..., 2] - c[2]) / r
        across = np.abs(dz if slit == 'v' else dy)
        along = np.abs(dy if slit == 'v' else dz)
        pup = (across < 0.18 * (1 - along ** 2)) & (along < 0.95)
        del x
    else:
        pup = d < pupil
    col = mix(col, srgb('#070505'), pup * inside)
    col = mix(col, ring_col if ring_col is not None else srgb('#120c09'), rim)
    hp = np.array([c[0], c[1] + r * 0.35, c[2] + r * 0.3])
    spark = (_dist(P, hp) / r < 0.2).astype(float) * inside
    return mix(col, srgb('#f4f1ea'), spark * 0.9)


# ---------- pelo ----------
def ring_lengths(rings):
    """(comprimento do caminho, volta média) de uma lista de anéis do kit."""
    cs = [Vector(r['c']) for r in rings]
    length = sum((b - a).length for a, b in zip(cs, cs[1:]))
    girth = sum(math.pi * (r['rx'] + (r['rz'] + (r['rz_back'] or r['rz'])) / 2) for r in rings) / len(rings)
    return max(length, 1e-3), max(girth, 1e-3)


def fur_field(length, girth, clump=0.010, seed=0, skew=0.0):
    """
    Campo de pelo de -0,5 a 1: mechas compridas ao longo de v (o sentido do pelo), finas em volta.
    `clump` = largura de uma mecha, em metros; `skew` inclina as mechas (voltas por comprimento).
    """
    cu = max(6, int(round(girth / clump)))
    cv = length / (clump * 3.2)

    def fn(U, V):
        x = (U + skew * V) * cu
        y = V * cv
        lock = 0.5 - np.abs(perlin2(x, y, (cu, None), seed))           # crista de cada mecha
        strand = perlin2(x * 3.0, y * 1.6, (cu * 3, None), seed + 7)    # fios dentro dela
        return 1.6 * lock + 0.35 * strand - 0.25
    return fn


def fur_micro(length, girth, depth=0.0009, clump=0.010, seed=0, skew=0.0, mask=None):
    """Relevo fino do pelo (vai para o normal map). `mask(U, V, P)`: onde há pelo (0 a 1)."""
    field = fur_field(length, girth, clump, seed, skew)

    def fn(U, V, P):
        h = depth * field(U, V)
        return h * mask(U, V, P) if mask else h
    return fn


def fur_tone(length, girth, clump=0.010, seed=0, skew=0.0, amount=0.22):
    """Sombra de pelo para multiplicar a cor (1 ± amount), do mesmo campo do relevo."""
    field = fur_field(length, girth, clump, seed, skew)

    def fn(U, V):
        return (1 + amount * (field(U, V) - 0.35))[..., None]
    return fn


def belly(U):
    """0 no lado de cima (u = 0,5) e 1 embaixo (u = 0 e 1)."""
    return np.abs(U - 0.5) * 2


def side_of(U):
    """-1 a 1: lado de cada ponto em volta da peça (seno do ângulo); 0 em cima e embaixo."""
    return -np.sin(2 * np.pi * U)


def tuft_alpha(U, V, strands=5, seed=0, taper=0.8):
    """Alfa de um cartão de pelo: mechas afinando da raiz (v = 0) à ponta (v = 1), com a raiz cheia."""
    rng = np.random.default_rng(seed)
    a = np.zeros(U.shape)
    for _ in range(strands):
        x0 = rng.uniform(0.18, 0.82)
        lean = rng.uniform(-0.18, 0.18)
        end = rng.uniform(0.7, 1.0)
        w = 0.16 * np.clip(1 - V / end, 0, 1) ** taper + 0.012
        x = x0 + lean * V ** 1.5 + 0.03 * np.sin(V * 7 + x0 * 9)
        a = np.maximum(a, (np.abs(U - x) < w) & (V < end))
    root = (V < 0.18) & (np.abs(U - 0.5) < 0.42 - V)
    return np.maximum(a, root).astype(float)


# ---------- anéis do spec ----------
def _opt(t, i, default):
    return t[i] if len(t) > i else default


def body_rings(spec):
    hip_z = spec['hind']['rings'][0][2]
    chest_z = spec['fore']['rings'][0][2]

    def spine(p):
        t = float(smoothstep(hip_z, chest_z, p.z))
        return {'hips': 1 - t, 'chest': t}

    return [ring((0, b[1], b[0]), b[2], b[3], w=spine, rz_back=_opt(b, 4, None), power=_opt(b, 5, 1.0),
                 u_axis=(1, 0, 0), f_axis=(0, 1, 0)) for b in spec['body']]


def neck_rings(spec):
    neck = spec['neck']
    out = []
    for i, n in enumerate(neck):
        bone = 'head' if i >= spec['head'] else 'neck'
        w = {bone: 1} if i > 0 else {'chest': 0.5, 'neck': 0.5}
        out.append(ring((0, n[1], n[0]), n[2], n[3], w=w, rz_back=_opt(n, 4, None), power=_opt(n, 5, 1.0),
                        u_axis=(1, 0, 0), f_axis=_across(neck, i)))
    return out


def tail_rings(spec):
    tail = spec['tail']
    out = []
    for i, n in enumerate(tail):
        w = {'tail': 1} if i > 0 else {'hips': 0.5, 'tail': 0.5}
        out.append(ring((0, n[1], n[0]), n[2], n[3], w=w, rz_back=_opt(n, 4, None), power=_opt(n, 5, 1.0),
                        u_axis=(1, 0, 0), f_axis=_across(tail, i, flip=True)))
    return out


def leg_rings(spec, part):
    upper, lower = {'fore': ('foreleg_L', 'forefoot_L'), 'hind': ('hindleg_L', 'hindfoot_L')}[part]
    joint = spec[part]['joint']
    out = []
    for i, r in enumerate(spec[part]['rings']):
        w = {upper: 1} if i < joint else ({upper: 0.5, lower: 0.5} if i == joint else {lower: 1})
        out.append(ring(r[:3], r[3], r[4], w=w, rz_back=_opt(r, 5, None), power=_opt(r, 6, 1.0),
                        u_axis=(1, 0, 0), f_axis=(0, 0, 1)))
    return out


def ear_frame(ear):
    """(base, ao longo, largura, normal da frente) da orelha esquerda, como no kit 1."""
    out, back, face = (math.radians(ear.get(k, v)) for k, v in (('out', 35), ('back', 10), ('face', 45)))
    base = Vector(ear['at'])
    along = Vector((math.sin(out), math.cos(out) * math.cos(back), -math.cos(out) * math.sin(back)))
    wide = Vector((math.cos(face), 0, -math.sin(face)))
    wide = (wide - along * wide.dot(along)).normalized()
    normal = wide.cross(along)
    if normal.x + normal.z < 0:
        normal = -normal
        wide = -wide
    return base, along, wide, normal


def ear_surface(ear, rect, cols, rows, micro=None):
    """Orelha esquerda em volume: uma folha grossa, em concha, da base (v = 0) à ponta (v = 1)."""
    base, along, wide, normal = ear_frame(ear)
    point = ear.get('point', 0.6)
    thick = ear.get('thick', 0.006)
    bend = ear.get('bend', 0.0)
    rings, ts = [], np.linspace(0, 1, 7)
    for t in ts:
        half = 0.5 * math.sin(math.pi * min(0.2 + t * 0.8, 1.0) ** (1 - 0.45 * point)) ** (0.6 + 0.5 * point)
        c = base + along * (ear['length'] * t - 0.01) - normal * bend * t * t
        rings.append(ring(tuple(c), max(ear['width'] * half, 0.0025), max(thick * (1 - 0.7 * t), 0.0012),
                          w={'head': 1}, u_axis=tuple(wide), f_axis=tuple(normal)))
    cup = ear.get('cup', 0.5)
    n = np.array(normal)

    def offset(U, V, P):
        s = -np.sin(2 * np.pi * U)
        half = 0.5 * np.sin(np.pi * np.clip(0.2 + V * 0.8, 0, 1) ** (1 - 0.45 * point)) ** (0.6 + 0.5 * point)
        depth = cup * ear['width'] * half * (1 - s ** 2) * (1 - 0.7 * V)
        return -depth[..., None] * n

    return Surface(rings, rect, cols, rows, offset=offset, micro=micro, cap_end=True)


# ---------- tufos ----------
def tufts(surface, roots, length, width, variant=0, flow=1, lift=0.35, droop=0.35, sink=0.004, mirror=True):
    """
    Cartões de pelo enraizados numa superfície, para quebrar a silhueta.
      roots    lista de (u, v) ou (u, v, escala) na superfície
      length   comprimento de um tufo; width = largura
      variant  coluna do retângulo 'tuft' (a cor do tufo; 0 a TUFT_VARIANTS - 1)
      flow     sentido do pelo: +1 = para v crescente, -1 = para v decrescente
      lift     quanto o tufo se levanta da pele (0 = deitado, 1 = em pé)
      droop    quanto a ponta volta a deitar
      mirror   repete do outro lado (u -> 1 - u), para peças do meio
    Devolve um dict para `finish(tufts=[...])`.
    """
    return dict(surface=surface, roots=roots, length=length, width=width, variant=variant, flow=flow,
                lift=lift, droop=droop, sink=sink, mirror=mirror)


def _add_tufts(builder, t, rect):
    s = t['surface']
    roots = list(t['roots'])
    if t['mirror']:
        roots += [(1 - r[0],) + tuple(r[1:]) for r in roots if abs(r[0] - 0.5) > 1e-3 and abs(r[0]) > 1e-3]
    U = np.array([r[0] for r in roots], dtype=float)
    V = np.array([r[1] for r in roots], dtype=float)
    k = np.array([r[2] if len(r) > 2 else 1.0 for r in roots])
    P = s.points(U, V)
    _, N = s.base(U, V)
    e = 0.01
    T = s.points(U, np.clip(V + e, 0, 1)) - s.points(U, np.clip(V - e, 0, 1))
    T = T / np.maximum(np.linalg.norm(T, axis=-1, keepdims=True), 1e-9) * t['flow']
    u0 = t['variant'] / TUFT_VARIANTS
    du = 1 / TUFT_VARIANTS
    first = len(builder.faces)
    for i in range(len(roots)):
        n, tan, L, W = Vector(N[i]), Vector(T[i]), t['length'] * k[i], t['width'] * k[i]
        side = n.cross(tan).normalized()
        d1 = (tan * (1 - t['lift']) + n * t['lift']).normalized()
        d2 = (tan * (1 - t['lift'] * (1 - t['droop'])) + n * t['lift'] * (1 - t['droop'])).normalized()
        root = Vector(P[i]) - n * t['sink']
        mid = root + d1 * L * 0.5
        tip = mid + d2 * L * 0.5
        w = s._weight(float(V[i]), root)
        for a, b, va, vb, wa, wb in ((root, mid, 0.0, 0.5, W * 0.5, W * 0.45), (mid, tip, 0.5, 1.0, W * 0.45, W * 0.35)):
            pts = [a - side * wa, a + side * wa, b + side * wb, b - side * wb]
            uvs = [(u0 + 0.02 * du, va), (u0 + 0.98 * du, va), (u0 + 0.98 * du, vb), (u0 + 0.02 * du, vb)]
            if (pts[1] - pts[0]).cross(pts[3] - pts[0]).dot(n) < 0:
                # a face da frente do cartão olha para fora, como a normal: o lado de trás sairia escuro
                pts, uvs = pts[::-1], uvs[::-1]
            builder.add_face(pts, uvs, rect, smooth=True, normals=[n] * 4)
            for j in range(len(builder.verts) - 4, len(builder.verts)):
                builder.weights[j] = dict(w)
    builder.skip_bake.update(range(first, len(builder.faces)))


def paint_tufts(canvas, rect, colors, seed=0, alpha_fn=None):
    """
    Pinta as colunas do retângulo 'tuft': `colors` = lista de (cor da raiz, cor da ponta), uma por
    variante. A raiz escurece, como pelo que sai de dentro da pelagem.
    """
    for k, (root, tip) in enumerate(colors):
        u0, v0, u1, v1 = rect
        sub = (u0 + (u1 - u0) * k / TUFT_VARIANTS, v0, u0 + (u1 - u0) * (k + 1) / TUFT_VARIANTS, v1)
        rows, cols, U, V = bake.texel_grid(sub, canvas.size)
        alpha = (alpha_fn or tuft_alpha)(np.clip(U, 0, 1), np.clip(V, 0, 1), seed=seed + k)
        tone = 1 + 0.18 * perlin2(U * 24, V * 3, (24, None), seed + 40 + k)
        col = mix(np.asarray(root) * 0.7, tip, smoothstep(0.0, 0.7, V)) * tone[..., None]
        if canvas.alpha is None:
            canvas.alpha = np.ones((canvas.size, canvas.size))
        canvas.px[rows, cols] = col
        canvas.alpha[rows, cols] = alpha


# ---------- montagem ----------
def base_spec(spec):
    """O spec só com os campos do kit 1 (para `measures`)."""
    out = dict(spec)
    for k in ('body', 'neck', 'tail'):
        out[k] = [tuple(r[:4]) for r in spec[k]]
    for k in ('fore', 'hind'):
        out[k] = dict(spec[k], rings=[tuple(r[:5]) for r in spec[k]['rings']])
    return out


def surfaces(spec, relief=None, rect=None):
    """
    As peças padrão do bicho, em dict: body, head, tail (no meio), fore, hind, ear (lado esquerdo).
    `relief`: {peça: dict(disp=fn, micro=fn, cap_end=..., ...)} (argumentos a mais de Surface).
    Sem `micro`, cada peça ganha o pelo padrão (fur_micro).
    """
    rect = rect or RECT
    relief = relief or {}
    seg = dict(SEGMENTS)
    seg.update(spec.get('segments', {}))
    warp = spec.get('rows', {})
    rings = dict(body=body_rings(spec), head=neck_rings(spec), tail=tail_rings(spec),
                 fore=leg_rings(spec, 'fore'), hind=leg_rings(spec, 'hind'))
    caps = dict(body=dict(cap_start=True, cap_end=True), head=dict(cap_end=0.004), tail=dict(cap_end=0.004),
                fore=dict(cap_end=True), hind=dict(cap_end=True))
    out = {}
    for name, rr in rings.items():
        cols, rows = seg[name]
        length, girth = ring_lengths(rr)
        opts = dict(caps[name])
        opts.setdefault('micro', fur_micro(length, girth, seed=len(out) * 11))
        opts.update(relief.get(name, {}))
        v_rows = None
        if name in warp:
            v_rows = [float(warp[name](t)) for t in np.linspace(0, 1, rows + 1)]
        out[name] = Surface(rr, rect[name], cols, rows, v_rows=v_rows, **opts)
    if spec.get('ears'):
        cols, rows = seg['ear']
        ear = spec['ears']
        micro = relief.get('ear', {}).get('micro', fur_micro(ear['length'], ear['width'] * 2, depth=0.0005, clump=0.006, seed=5))
        out['ear'] = ear_surface(ear, rect['ear'], cols, rows, micro=micro)
    return out


def head_info(spec):
    """Texto com o centro e os raios de cada anel da cabeça: para achar onde pôr olho e focinho."""
    lines = []
    for i, n in enumerate(spec['neck']):
        lines.append(f'  neck[{i}] z={n[0]:.3f} y={n[1]:.3f} meia-largura={n[2]:.3f} raio={n[3]:.3f}'
                     + (f' raio-baixo={n[4]:.3f}' if len(n) > 4 else '') + ('  <- cabeça' if i == spec['head'] else ''))
    return '\n'.join(lines)


def _sheet(png, tiles, cols, res):
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview.render_grid(png, tiles, cols=cols, res=res)


def finish(species, spec, parts, paint, center=(), limbs=(), tufts_list=(), tuft_colors=(),
           budget=BUDGET, pose=None, rect=None, fill=(0.3, 0.25, 0.2), ao_strength=0.8, fur_relief=3.0,
           ao_pose=None):
    """
    Fecha uma espécie no kit 2.
      parts       as peças padrão, de `surfaces(spec, relief)`
      paint       {retângulo: fn(U, V, P) -> cor ou (cor, alfa)} para body, head, tail, fore, hind,
                  ear e os retângulos das peças a mais
      center      peças a mais do meio (Surface), já com o retângulo delas (galhada, presas, crina)
      limbs       peças a mais do lado esquerdo, espelhadas (cascos soltos, esporões)
      tufts_list  lista de `tufts(...)`; tuft_colors = (raiz, ponta) de cada variante
      fur_relief  quanto o relevo fino escurece/clareia a cor pintada
      ao_pose     pose em que a oclusão é assada (padrão: a de descanso)
    Gera o mesmo que o kit 1 (.blend, .glb, .json, prévia) mais assets-src/textures/animal-<espécie>-normal.png,
    docs/previews/animal-<espécie>-clay.png (só a forma, em cinza) e -head.png (a cabeça de perto).
    Devolve (malha, armadura).
    """
    name = f'animal-{species}'
    tag = name.upper().replace('-', '_')
    rect = rect or RECT
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
    export.reset_scene()
    mid = [parts['body'], parts['head'], parts['tail']] + list(center)
    side_parts = [parts['fore'], parts['hind']] + ([parts['ear']] if 'ear' in parts else []) + list(limbs)
    center_names = {id(parts['body']), id(parts['head']), id(parts['tail'])} | {id(s) for s in center}

    body = MeshBuilder()
    for s in mid:
        s.add_to(body)
    side = MeshBuilder()
    for s in side_parts:
        s.add_to(side)
    for t in tufts_list:
        _add_tufts(body if id(t['surface']) in center_names else side, t, rect['tuft'])
    first = len(body.faces)
    body.both_sides(side)
    left_faces = set(range(first, first + len(side.faces)))

    owners, seen = [], set()
    for s in mid + side_parts:
        if s.rect not in seen:
            seen.add(s.rect)
            owners.append(s)
    textures = os.path.join(ROOT, 'assets-src', 'textures')
    os.makedirs(textures, exist_ok=True)
    canvas_n = bake.NormalCanvas(TEX)
    for s in owners:
        canvas_n.bake(s)
    normal = canvas_n.to_image(f'{name}-normal', os.path.join(textures, f'{name}-normal.png'))

    bones = bones_of(spec)
    size = measures(base_spec(spec))
    clay = preview.flat_material(f'{name}-clay', (0.42, 0.42, 0.44))
    bake.add_normal_map(clay, normal)
    mesh_obj = body.to_object(species, clay)
    arm_obj = rig.build_armature(f'{species}-rig', bones)
    rig.bind(mesh_obj, arm_obj)

    preview.setup_scene(height=1.0)   # câmera, luzes e o mundo (o bake da oclusão precisa dele)

    # Oclusão assada (o lado espelhado e os tufos não escrevem no mapa)
    if ao_pose:
        rig.pose(arm_obj, ao_pose)
        bpy.context.view_layer.update()
    ao = bake.bake_ao(mesh_obj, AO_TEX, skip_faces=left_faces | body.skip_bake, distance=0.08)
    for b in arm_obj.pose.bones:
        b.rotation_mode = 'QUATERNION'
        b.rotation_quaternion = (1, 0, 0, 0)
    color = bake.ColorCanvas(TEX, fill=tuple(fill))
    names = {r: k for k, r in rect.items()}
    for s in owners:
        color.paint(s, paint[names[s.rect]], relief=fur_relief)
    color.multiply(ao, ao_strength)
    if tuft_colors:
        paint_tufts(color, rect['tuft'], tuft_colors)
    if color.alpha is None:
        color.alpha = np.ones((TEX, TEX))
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
    mesh_obj.data.materials.clear()
    mesh_obj.data.materials.append(clay)

    # Prévia: um segundo bicho, em passada, ao lado (não vai para o .glb nem para o .blend)
    top = max(v.y for v in body.verts)
    back = min(v.z for v in body.verts)
    front = max(v.z for v in body.verts)
    cube_gap = 0.06
    frame = max(front - back + cube_gap + 0.25, top) * 1.16
    gap = frame * 3
    twin_mesh = body.to_object(f'{species}-passada', clay)
    twin_arm = rig.build_armature(f'{species}-passada-rig', bones)
    rig.bind(twin_mesh, twin_arm)
    twin_arm.location.x = gap
    rig.pose(twin_arm, pose or stride_pose())

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    blue = preview.flat_material('cubo-25cm', (0.1, 0.75, 0.9))
    mid_z = (back - cube_gap - 0.25 + front) / 2
    cubes = []
    for x in (0.0, gap):
        cube = _cube('cubo-25cm', 0.25, blue)
        cube.location = (x - size['width'] * 0.5 - 0.14, -(back - cube_gap - 0.125), 0)
        cubes.append(cube)
    rest_only = [twin_mesh, cubes[1]]
    twin_only = [mesh_obj, cubes[0]]
    mid_pt = (0.0, -mid_z, top * 0.5)
    twin = (gap, -mid_z, top * 0.5)
    head = spec['neck'][spec['head']]
    head_c = (0.0, -(head[0] + spec['neck'][-1][0]) / 2, head[1])
    head_size = max(size['length'], top) * 0.5
    tiles = [
        dict(az=90, el=4, center=mid_pt, size=frame, hide=rest_only),
        dict(az=40, el=14, center=mid_pt, size=frame, hide=rest_only),
        dict(az=0, el=6, center=mid_pt, size=frame, hide=rest_only),
        dict(az=0, el=88, center=mid_pt, size=frame, hide=rest_only),
        dict(az=90, el=4, center=twin, size=frame, hide=twin_only),
        dict(az=145, el=16, center=twin, size=frame, hide=twin_only),
        dict(az=-90, el=4, center=twin, size=frame, hide=twin_only),
        dict(az=55, el=8, center=head_c, size=head_size, hide=rest_only),
    ]
    head_tiles = [dict(az=az, el=el, center=head_c, size=head_size, hide=rest_only)
                  for az, el in ((90, 4), (35, 10), (0, 4), (150, 20))]
    out = os.path.join(ROOT, 'docs', 'previews')
    os.makedirs(out, exist_ok=True)
    _sheet(os.path.join(out, f'{name}-clay.png'), tiles, 4, (420, 360))

    for obj in (mesh_obj, twin_mesh):
        obj.data.materials.clear()
        obj.data.materials.append(material)
    _sheet(os.path.join(out, f'{name}.png'), tiles, 4, (420, 360))
    _sheet(os.path.join(out, f'{name}-head.png'), head_tiles, 4, (420, 420))


    print(head_info(spec))
    print(f'{tag} triangulos={body.triangles} comprimento={size["length"]:.2f} ombro={size["shoulder"]:.2f} '
          f'altura={size["height"]:.2f} largura={size["width"]:.2f} m')
    if body.triangles > budget:
        print(f'{tag} AVISO passou do orcamento: {body.triangles} > {budget} triangulos')
    for part in ('fore', 'hind'):
        if abs(spec[part]['rings'][-1][1]) > 1e-6:
            print(f'{tag} AVISO o casco de "{part}" nao esta em y = 0')
    print(f'{tag}_OK glb={glb / 1024:.0f} KB textura={TEX}px previa=docs/previews/{name}.png (-clay, -head)')
    return mesh_obj, arm_obj
