"""
Casa de barcos (funaya) da Enseada do Poente, o lugarejo de pescadores na praia. Duas peças no
mesmo .glb, cada uma com a origem no centro da própria base:

  boathouse  funaya de dois andares, 6 m de largura (x) por 8 m de fundo (z), a fachada (empena)
             para +z, o lado do mar. O térreo é a garagem do barco, aberta na frente: chão de terra
             batida com toras de arrasto (koro) até fora da boca, pilares grossos chanfrados nos
             cantos, um barco de pesca com estrado guardado dentro, remos, rede, cordas e boias nas
             paredes. Em cima fica a moradia: tábua escura, janelas de treliça, porta de shoji para
             uma varandinha estreita sobre a boca da garagem e telhado de tábuas de duas águas com a
             cumeeira ao longo de z, preso por ripas e pedras. Na lateral direita (+x), um telheiro
             baixo cheio de lenha; na esquerda, uma escada de mão encostada.
  fish-rack  secador de peixe: armação de varas de bambu (3 m de largura, 2 m de altura, 0,8 m de
             fundo) com cinco varas de peixes abertos (himono) e uma peneira de palha embaixo.

Kit 2 (detalhado): pilares chanfrados sobre pedras, mata-juntas e rodapé, barrotes do forro da
garagem, mãos-francesas, consolos e barrotes da varanda, guarda-corpo com rede estendida, molduras
nas janelas, telhado de tábua com ripas e caibros, terças aparecendo sob a empena, enfeite pendurado
no alto da empena, pedras sobre as ripas, boias de vidro em rede de corda, rolos de corda, lanterna
de papel na boca da garagem, peixes secando, lenha empilhada em topos de tora.

Jogo: a Nagi entra andando pela boca da garagem (vão livre de 2,9 m de altura por 5,4 m de
largura), dá a volta no barco ou pula para cima do estrado dele (0,5 m; a borda e a proa têm colisão). As
paredes do fundo e das laterais seguram. A varanda é um bloco só com o andar de cima (ela não sobe
ali). De fora, ela se pendura na beira do telheiro de lenha (2,6 m), sobe nele, daí se pendura no
beiral da água direita (a ~2,4 m acima) e anda até a cumeeira. O secador de peixe é um bloco sólido
(os peixes vão quase até o chão: ela não passa por baixo); de topo plano a 2 m, dá para subir nele.

Rodar:  blender -b -P tools/blender/build-boathouse.py   (ou: npm run assets:build -- boathouse)
Gera:   assets-src/boathouse.blend, frontend/public/assets/models/boathouse.glb,
        docs/previews/boathouse.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))
BUDGET = {'boathouse': 8000, 'fish-rack': 3000}
LATTICE = S.PANEL['lattice']


# =================== auxiliares (a mesma linguagem do canto dos pescadores) ===================
def remap(b, mat, first, fn):
    """Aplica `fn(u, v)` nos UVs das faces de `mat` criadas desde `first` (no nó em uso)."""
    mb = b.mb(mat)
    for i in range(first, len(mb.faces)):
        mb.uvs[i] = [fn(u, v) for u, v in mb.uvs[i]]


def count(b, mat):
    return len(b.mb(mat).faces)


def pole(b, mat, a, c, r, r1=None, n=6, caps=True):
    """Vara roliça (tubo) de `a` a `c`, de raio r afinando para r1."""
    AD.rope(b, mat, [Vector(a), Vector(c)], [r, r if r1 is None else r1], n=n, caps=caps)


def bamboo_pole(b, a, c, r=0.035, stalk=0, nodes=0.42, n=6):
    """Vara de bambu roliça com nós: um colmo inteiro da textura por volta e um anel a cada `nodes` metros."""
    a, c = Vector(a), Vector(c)
    d = c - a
    L = d.length
    d.normalize()
    circ = 2 * math.pi * r / T

    def stalk_uv(u, v):
        return ((stalk + 0.1 + 0.8 * min(1.0, u / circ)) / 16, v + 0.13 * stalk)

    first = count(b, S.BAMBOO)
    AD.rope(b, S.BAMBOO, [a, c], r, n=n, caps=False)
    remap(b, S.BAMBOO, first, stalk_uv)
    with b.details():
        k = 1
        while k * nodes < L - 0.15:
            p = a + d * (k * nodes + 0.05 * math.sin(stalk + k))
            first = count(b, S.BAMBOO)
            AD.rope(b, S.BAMBOO, [p - d * 0.012, p + d * 0.012], r * 1.14, n=n)
            remap(b, S.BAMBOO, first, lambda u, v: ((stalk + 0.1 + 0.8 * min(1.0, u / (circ * 1.14))) / 16, 0.02))
            k += 1


def lashing(b, p, d, r, w=0.07, mat=S.THATCH, n=6):
    """Amarra de corda: algumas voltas em volta de uma vara (de raio r) no ponto p, ao longo de d."""
    p, d = Vector(p), Vector(d).normalized()
    pts = [p - d * w / 2, p - d * w * 0.35, p + d * w * 0.35, p + d * w / 2]
    first = count(b, mat)
    AD.rope(b, mat, pts, [r + 0.004, r + 0.014, r + 0.014, r + 0.004], n=n)
    remap(b, mat, first, lambda u, v: (u, v * 9))   # as faixas da palha viram as voltas da corda


def band_v(b, x, z, y0, y1, r, mat=S.THATCH, n=8):
    """Amarra de corda em volta de um poste em pé (de raio r), de y0 a y1."""
    first = count(b, mat)
    AD.lathe(b, mat, x, z, [(r, y0), (r + 0.014, y0 + 0.012), (r + 0.014, y1 - 0.012), (r, y1)], n=n)
    remap(b, mat, first, lambda u, v: (u, v * 9))


def spindle(b, mat, a, c, r, n=6):
    """Peça torneada deitada (boia de madeira): fuso de `a` a `c`, gordo no meio."""
    a, c = Vector(a), Vector(c)
    pts = [a.lerp(c, t) for t in (0.0, 0.2, 0.5, 0.8, 1.0)]
    AD.rope(b, mat, pts, [r * 0.25, r * 0.85, r, r * 0.85, r * 0.25], n=n, caps=True)


def flip(b, mat, first):
    """Vira as faces de `mat` criadas desde `first` (parede de dentro de uma vasilha)."""
    mb = b.mb(mat)
    for i in range(first, len(mb.faces)):
        mb.faces[i] = tuple(reversed(mb.faces[i]))
        mb.uvs[i] = list(reversed(mb.uvs[i]))


def drum_lathe(b, mat, x, z, prof, n=8, cap=None, cap_y=None):
    """Vasilha torneada (cesto, peneira): parede por fora, por dentro da boca até `cap_y` e o fundo `cap` lá."""
    AD.lathe(b, mat, x, z, prof, n=n)
    if cap:
        r_top, y_top = prof[-1]
        r = min(pr for pr, _ in prof[-2:]) * 0.96
        first = count(b, mat)
        AD.lathe(b, mat, x, z, [(r, cap_y), (r_top * 0.97, y_top)], n=n)
        flip(b, mat, first)
        AD.lathe(b, cap, x, z, [(r, cap_y - 0.01), (r, cap_y)], n=n, caps='Y')


def net_mesh(b, surf, length, x0, x1, nrm, cell=0.3, step=0.2, width=0.03, mat=S.DARK, two_sided=True):
    """
    Rede de malha em losango: faixas finas cruzadas sobre a superfície `surf(x, s)` (s = distância
    descendo do topo, de 0 a `length(x)`), entre x0 e x1. `nrm(x)`: lado de fora.
    """
    nx = max(2, math.ceil((x1 - x0) / step))
    xs = [x0 + (x1 - x0) * k / nx for k in range(nx + 1)]
    Ls = [length(x) for x in xs]
    Lmax = max(Ls)
    uv = [(0, 0), (width / T, 0), (width / T, step / T), (0, step / T)]
    for fam in (1, -1):
        c = (x0 - Lmax) if fam > 0 else x0
        c_end = x1 if fam > 0 else x1 + Lmax
        while c <= c_end + 1e-6:
            for k in range(nx):
                xa, xb, La, Lb = xs[k], xs[k + 1], Ls[k], Ls[k + 1]
                sa, sb = fam * (xa - c), fam * (xb - c)
                t0, t1 = 0.0, 1.0
                for g0, g1 in ((sa, sb), (La - width - sa, Lb - width - sb)):
                    if g0 < 0 and g1 < 0:
                        t0, t1 = 1.0, 0.0
                        break
                    if g0 < 0:
                        t0 = max(t0, g0 / (g0 - g1))
                    elif g1 < 0:
                        t1 = min(t1, g0 / (g0 - g1))
                if t1 - t0 < 0.15:
                    continue
                pa_x, pb_x = xa + (xb - xa) * t0, xa + (xb - xa) * t1
                pa_s, pb_s = sa + (sb - sa) * t0, sa + (sb - sa) * t1
                pts = [surf(pa_x, pa_s), surf(pb_x, pb_s), surf(pb_x, pb_s + width), surf(pa_x, pa_s + width)]
                n = nrm((pa_x + pb_x) / 2)
                b.quad(mat, pts, uv, n)
                if two_sided:
                    b.quad(mat, pts, uv, tuple(-v for v in n))
            c += cell


def net_quad(b, pts, out, u=(0.0, 1.0), v=(0.0, 1.0)):
    """Pano de rede: um pedaço do miolo da treliça do atlas (sem a moldura)."""
    m = 0.07
    (u0, u1), (v0, v1) = [(m + (1 - 2 * m) * a, m + (1 - 2 * m) * c) for a, c in (u, v)]
    b.quad(S.PANELS, pts, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)][:len(pts)], out, rect=LATTICE)


def rock(b, rng, x, z, roof_y):
    """Pedra sobre o telhado: tronco de pirâmide torto, com a base acompanhando a água (que desce em x)."""
    rx, rz, h = rng.uniform(0.13, 0.18), rng.uniform(0.16, 0.23), rng.uniform(0.1, 0.15)
    yaw = rng.uniform(-0.5, 0.5)
    c, s = math.cos(yaw), math.sin(yaw)
    ox, oz = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)

    def corner(sx, sz, k, dx=0.0, dz=0.0):
        px, pz = sx * rx * k + dx, sz * rz * k + dz
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, roof_y(px) - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    top = [(px, roof_y(x) + h * rng.uniform(0.8, 1.0), pz)
           for px, pz in (corner(sx, sz, rng.uniform(0.5, 0.7), ox, oz) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(S.STONE, [base[i], base[j], top[j], top[i]], out=mid)
    b.quad(S.STONE, top, [(p[0] / T, p[2] / T) for p in top], (0, 1, 0))


def glass_float(b, x, y, z, r=0.13, cord=0.2):
    """Boia de vidro (ukidama) numa rede de corda, pendurada de (x, y + r + cord, z). `y`: centro da bola."""
    AD.lathe(b, S.BRONZE, x, z, [(0.0, y - r), (r * 0.72, y - r * 0.7), (r, y), (r * 0.72, y + r * 0.7), (0.0, y + r)], n=8)
    k = r + 0.006
    for ax in ((0.7, 0.7),):   # a volta de corda da rede que segura a bola
        pts = [(x + ax[0] * k * math.sin(a), y + k * math.cos(a), z + ax[1] * k * math.sin(a))
               for a in (2 * math.pi * i / 6 for i in range(7))]
        AD.rope(b, S.THATCH, pts, 0.01, n=3)
    if cord > 0:
        AD.rope(b, S.THATCH, [(x, y + r, z), (x, y + r + cord, z)], 0.008, n=3)


def rope_coil(b, hang, along, out, r=0.16, loops=2):
    """Rolo de corda pendurado num pino em `hang`, no plano da parede (`along`), afastado para `out`."""
    hang, along, out = Vector(hang), Vector(along).normalized(), Vector(out).normalized()
    pole(b, S.DARK, hang - out * 0.08 + UP * 0.02, hang + out * 0.06 + UP * 0.05, 0.018, n=5)
    for k in range(loops):
        rr = r - 0.02 * k
        pts = [hang + out * (0.015 * k) + UP * (-rr + rr * math.cos(2 * math.pi * i / 10))
               + along * (rr * 0.9 * math.sin(2 * math.pi * i / 10)) for i in range(11)]
        AD.rope(b, S.THATCH, pts, 0.018, n=4, twist=2.0)


def merge(b, sub, off, yaw=0.0):
    """
    Traz para `b` tudo o que foi desenhado em `sub` (malha, detalhe e colisão), girado de `yaw` em
    torno de y e posto em `off`. Os sólidos de colisão continuam separados (ganham números novos).
    """
    c, s = math.cos(yaw), math.sin(yaw)
    off = Vector(off)

    def tr(v):
        return Vector((off.x + v.x * c + v.z * s, off.y + v.y, off.z - v.x * s + v.z * c))

    def copy(dst, src):
        base = len(dst.verts)
        dst.verts += [tr(v) for v in src.verts]
        dst.weights += [{} for _ in src.verts]
        dst.faces += [tuple(i + base for i in f) for f in src.faces]
        dst.smooth += list(src.smooth)
        return base

    for parts, into_detail in ((sub.parts, False), (sub.detail, True)):
        for mat, src in parts.items():
            if into_detail:
                with b.details():
                    dst = b.mb(mat)
            else:
                dst = b.mb(mat)
            copy(dst, src)
            dst.uvs += [list(uv) for uv in src.uvs]
    copy(b.col, sub.col)
    b.col.uvs += [[(uv[0][0] + b.col_parts, 0.5)] * len(uv) for uv in sub.col.uvs]
    b.col_parts += sub.col_parts


# =================== medidas da casa ===================
X1, Z1 = 3.0, 4.0                   # meia largura e meia profundidade
G_TOP = 2.9                         # vão livre da garagem (fundo das vigas do sobrado): sobra 1,1 m de pulo,
                                    # o bastante para passar a borda do barco (0,7 m) sem bater a cabeça no forro
FLOOR2 = 3.14                       # piso do andar de cima (topo das vigas)
PLATE = 5.05                        # topo das paredes
WALL_T = 0.12                       # espessura visível das paredes do térreo
WALL_COL = 0.3                      # espessura da colisão delas (cobre os pilares e o que pende na parede)
BALC = 0.75                         # quanto a varanda avança sobre a boca da garagem
BALC_Y = FLOOR2 - 0.02              # topo das tábuas da varanda
ROOF = dict(S.ROOF_BOARD, pitch=math.radians(26), overhang=0.7, verge=0.95)
# Telheiro de lenha na lateral direita
SHED_Z = (-3.1, 0.5)
SHED_W = X1 + 0.1                   # encosta na face da viga
SHED_RUN = 1.6
SHED_TOP, SHED_LOW, SHED_TH = 2.72, 2.5, 0.07
SHED_COL = 2.61                     # topo (plano) da colisão: a média da água
SHED_POST_X = SHED_W + SHED_RUN - 0.2
# Barco guardado
BOAT_AT = (-0.55, 0.0, -0.2)
LADDER_Z = -1.6

OUT = {'front': (0, 0, 1), 'back': (0, 0, -1), 'right': (1, 0, 0), 'left': (-1, 0, 0)}


def wall_point(side, u, y, d=0.0):
    """Ponto sobre uma parede da casa: `u` ao longo dela (x na frente/fundo, z nas laterais), `d` para fora."""
    return {'front': (u, y, Z1 + d), 'back': (u, y, -Z1 - d), 'right': (X1 + d, y, u), 'left': (-X1 - d, y, u)}[side]


def strip(b, side, u0, u1, y0, y1, proud, mat=S.DARK, top=True, ends=True, base=0.0):
    """Ripa aplicada na parede (mata-junta, rodapé, moldura): frente, lados e o topo."""
    def P(u, y, d):
        return wall_point(side, u, y, d)

    w, h = abs(u1 - u0), y1 - y0
    vert = h > w
    uv = [(0, y0 / T), (w / T, y0 / T), (w / T, y1 / T), (0, y1 / T)] if vert else \
        [(u0 / T, 0), (u1 / T, 0), (u1 / T, h / T), (u0 / T, h / T)]
    b.quad(mat, [P(u0, y0, proud), P(u1, y0, proud), P(u1, y1, proud), P(u0, y1, proud)], uv, OUT[side])
    along = (1, 0, 0) if side in ('front', 'back') else (0, 0, 1)
    if ends:
        for u, sign in ((u0, -1), (u1, 1)):
            b.quad(mat, [P(u, y0, base), P(u, y0, proud), P(u, y1, proud), P(u, y1, base)], out=tuple(sign * c for c in along))
    if top:
        b.quad(mat, [P(u0, y1, base), P(u1, y1, base), P(u1, y1, proud), P(u0, y1, proud)], out=(0, 1, 0))
        b.quad(mat, [P(u0, y0, base), P(u1, y0, base), P(u1, y0, proud), P(u0, y0, proud)], out=(0, -1, 0))


def window(b, side, u0, u1, y0, y1, kind='lattice', panels=1):
    """Janela (ou porta) do atlas com moldura de madeira clara: peitoril, verga e ombreiras."""
    def plan(u):
        p = wall_point(side, u, 0)
        return (p[0], p[2])

    b.panel(plan(u0), plan(u1), y0, y1, kind, panels=panels, offset=0.035)
    strip(b, side, u0 - 0.1, u1 + 0.1, y0 - 0.07, y0, 0.09, mat=S.WOOD)
    strip(b, side, u0 - 0.1, u1 + 0.1, y1, y1 + 0.07, 0.075, mat=S.WOOD)
    with b.details():
        for u in (u0 - 0.06, u1):
            strip(b, side, u, u + 0.06, y0, y1, 0.06, mat=S.WOOD, top=False)


# =================== barco guardado na garagem ===================
LIFT = 0.095                        # altura das toras em que o casco pousa
PLANK = 0.04                        # espessura do costado
# Seções do casco, da popa à proa: z, e (meia largura, altura) do fundo, da quina e da borda
STATIONS = [
    (-2.40, (0.36, 0.07), (0.52, 0.30), (0.58, 0.62)),
    (-1.20, (0.44, 0.01), (0.60, 0.25), (0.65, 0.58)),
    (0.30, (0.44, 0.00), (0.61, 0.25), (0.66, 0.58)),
    (1.40, (0.31, 0.05), (0.48, 0.31), (0.55, 0.64)),
    (2.15, (0.11, 0.27), (0.23, 0.50), (0.29, 0.78)),
]
STEM = ((0.55, 2.48), (0.73, 2.57), (1.0, 2.72))   # (altura, z) do fundo, da quina e da borda no bico da proa
BEAMS = (-1.7, -0.35, 0.95)         # travessas (funabari) que seguram o estrado, com as pontas para fora
DECK_Y = LIFT + 0.42                # topo do estrado de tábuas (onde a Nagi pisa)
DECK_END = 1.78                     # o estrado vai da popa até aqui; daí à proa fica a rede amontoada


def hull_half(z, level):
    """Meia largura do casco em z, no fundo (0), na quina (1) ou na borda (2)."""
    for a, c in zip(STATIONS, STATIONS[1:]):
        if a[0] <= z <= c[0]:
            k = (z - a[0]) / (c[0] - a[0])
            return a[1 + level][0] + (c[1 + level][0] - a[1 + level][0]) * k
    raise ValueError(z)


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (3 * p1 - p0 - 3 * p2 + p3) * t3)


def hull_lines(sub=3):
    """Linhas do casco (lado direito) numa curva suave entre as seções: fundo, quina e borda, da popa ao bico."""
    lines = []
    for level in range(3):
        ctrl = [Vector((st[1 + level][0], st[1 + level][1] + LIFT, st[0])) for st in STATIONS]
        ctrl.append(Vector((0.0, STEM[level][0] + LIFT, STEM[level][1])))
        ext = [ctrl[0] * 2 - ctrl[1]] + ctrl + [ctrl[-1] * 2 - ctrl[-2]]
        pts = []
        for i in range(len(ctrl) - 1):
            for j in range(sub):
                p = catmull(ext[i], ext[i + 1], ext[i + 2], ext[i + 3], j / sub)
                p.x = max(p.x, 0.0)
                pts.append(p)
        pts.append(ctrl[-1].copy())
        lines.append(pts)
    return lines


def build_boat():
    """
    O barco de pesca (o mesmo casco do canto dos pescadores), com estrado de tábuas a 0,5 m: a
    Nagi pula para cima dele e anda; a borda (0,2 m acima do estrado) tem colisão.
    """
    b = Building('boat')
    bottom, chine, rail = hull_lines()
    rows = len(rail)
    mid = []
    for c, r in zip(chine, rail):   # meio do costado, um pouco bojudo
        p = c.lerp(r, 0.5)
        p.x += 0.014 * min(1.0, r.x / 0.3)
        mid.append(p)
    lines_out = [bottom, chine, mid, rail]
    inner = [[Vector((max(p.x - PLANK, 0.0), p.y, p.z)) for p in line] for line in (chine, rail)]

    def m(p, sign):
        return Vector((p.x * sign, p.y, p.z))

    def strake(la, lc, s, tex, inside, mat=S.WOOD):
        """Uma fiada do costado: grade lisa entre duas linhas; a textura mostra uma tábua só."""
        P = [[m(la[i], s), m(lc[i], s)] for i in range(rows)]
        u0, u1 = (tex + 0.1) / 8, (tex + 0.9) / 8
        UV = [[(u0, la[i].z / T), (u1, lc[i].z / T)] for i in range(rows)]
        AD.grid(b, mat, P, UV, smooth=True, inside=inside)

    z0 = rail[0].z
    for s in (1, -1):
        out_in = (0.0, 0.5, z0)
        for k, tex in enumerate((2, 5, 6)):
            strake(lines_out[k], lines_out[k + 1], s, tex, out_in)
        strake(inner[0], inner[1], s, 7, (s * 3.0, 0.5, z0))
        # borda: tampa escura entre o costado e o lado de dentro, e o friso por fora
        rim_o = [r + Vector((0.02 * min(1.0, r.x / 0.3), 0, 0)) for r in rail]
        P = [[m(rim_o[i], s), m(inner[1][i], s)] for i in range(rows)]
        AD.grid(b, S.DARK, P, [[(0, p[0].z / T), (0.03, p[0].z / T)] for p in P], smooth=False, inside=(0, -5, z0))
        with b.details():
            AD.rope(b, S.DARK, [m(p + Vector((0.012 * min(1.0, p.x / 0.3), 0.0, 0)), s) for p in rim_o], 0.026, n=5)
    # Fundo por fora
    P = [[m(p, -1), p] for p in bottom]
    AD.grid(b, S.DARK, P, [[(-p.x / T, p.z / T), (p.x / T, p.z / T)] for p in bottom], smooth=False, inside=(0, 2.0, z0))
    # Popa reta (espelho): por fora, por dentro (acima do estrado) e a borda
    o = [bottom[0], chine[0], mid[0], rail[0]]
    b.quad(S.WOOD, [m(o[0], -1), o[0], o[1], o[2], o[3], m(o[3], -1), m(o[2], -1), m(o[1], -1)], out=(0, 0, -1))
    zt = STATIONS[0][0]
    i_ = [inner[0][0], inner[1][0]]
    back = [Vector((p.x, p.y, zt + 0.05)) for p in i_]
    b.quad(S.WOOD, [m(back[0], -1), back[0], back[1], m(back[1], -1)], out=(0, 0, 1))
    b.quad(S.DARK, [m(i_[1], -1), i_[1], back[1], m(back[1], -1)], out=(0, 1, 0))
    with b.details():   # tábuas do espelho (frisos horizontais)
        for y in (0.3, 0.5):
            x = hull_half(-2.39, 1) + (y + LIFT - chine[0].y) / (rail[0].y - chine[0].y) * 0.06
            b.box(S.DARK, (-x, y + LIFT - 0.015, zt - 0.025), (x, y + LIFT + 0.015, zt), along='x', faces='zyY')
    # Talha-mar: a peça grossa da proa, passando da borda, com a ponta de bronze
    tip = [bottom[-1], chine[-1], rail[-1]]
    b.beam(S.DARK, tip[0] + Vector((0, -0.05, -0.03)), tip[2] + Vector((0, 0.12, 0.07)), 0.07, 0.13)
    with b.details():
        top = tip[2] + Vector((0, 0.12, 0.07))
        b.beam(S.BRONZE, top - Vector((0, 0.1, 0.03)), top + Vector((0, 0.01, 0.003)), 0.08, 0.14)

    # Estrado de tábuas atravessadas, da popa até a rede da proa, acompanhando o costado
    def deck_half(i):
        c, r = inner[0][i], inner[1][i]
        k = (DECK_Y - c.y) / (r.y - c.y)
        return c.x + (r.x - c.x) * k

    deck_rows = [i for i in range(rows) if rail[i].z <= DECK_END and chine[i].y < DECK_Y - 0.02]
    P = [[Vector((-deck_half(i), DECK_Y, max(rail[i].z, zt + 0.05))), Vector((deck_half(i), DECK_Y, max(rail[i].z, zt + 0.05)))]
         for i in deck_rows]
    AD.grid(b, S.WOOD, P, [[(p[0].z / T, p[0].x / T), (p[1].z / T, p[1].x / T)] for p in P], smooth=False, inside=(0, -5, 0))
    last = P[-1]
    b.quad(S.DARK, [last[0], last[1], last[1] - Vector((0, 0.3, 0)), last[0] - Vector((0, 0.3, 0))], out=(0, 0, 1))
    with b.details():   # frestas entre os painéis do estrado
        for z in (-1.75, -1.05, -0.35, 0.35, 1.05):
            i = min(deck_rows, key=lambda k: abs(rail[k].z - z))
            h = deck_half(i) - 0.02
            b.box(S.DARK, (-h, DECK_Y, z - 0.012), (h, DECK_Y + 0.004, z + 0.012), along='x', faces='Y')
    # Travessas sob o estrado, atravessando o costado com as pontas para fora
    for z in BEAMS:
        half = hull_half(z, 2) + 0.07
        b.box(S.DARK, (-half, DECK_Y - 0.1, z - 0.07), (half, DECK_Y - 0.01, z + 0.07), along='x', faces='xXyYzZ')
    # Toras de arrasto debaixo do casco
    for z in (-1.5, 0.55):
        pole(b, S.DARK, (-0.85, 0.035, z), (0.85, 0.045, z), 0.05, n=6)

    # Remo comprido (ro) deitado no estrado, com a pá apoiada na popa; do outro lado, a vara de empurrar
    stern_y = rail[0].y + 0.035
    a, c = Vector((0.3, DECK_Y + 0.03, 1.0)), Vector((0.33, DECK_Y + 0.04, -0.55))
    pole(b, S.DARK, a, c, 0.028)
    pa, pc = Vector((0.33, DECK_Y + 0.035, -0.45)), Vector((0.36, stern_y, -2.62))
    d = (pc - pa).normalized()
    side = UP.cross(d).normalized()
    L = (pc - pa).length
    prof = [(0, -0.03), (0.35, -0.05), (L - 0.5, -0.07), (L - 0.06, -0.075), (L, -0.04), (L, 0.04), (L - 0.06, 0.075),
            (L - 0.5, 0.07), (0.35, 0.05), (0, 0.03)]
    AD.extrude(b, S.WOOD, prof, pa, d, side, 0.03)
    with b.details():
        lashing(b, pa.lerp(c, 0.5), d, 0.035, w=0.14)
    bamboo_pole(b, (-0.3, DECK_Y + 0.03, 1.1), (-0.37, stern_y, -2.7), r=0.026, stalk=9)

    # Rede amontoada na proa, com duas boias de madeira
    floor = DECK_Y + 0.05
    base = [(-0.3, 1.25), (0.3, 1.25), (0.36, 1.55), (0.16, 2.0), (-0.16, 2.0), (-0.36, 1.55)]
    crest = [(-0.14, 1.4, 0.27), (0.12, 1.37, 0.32), (0.2, 1.6, 0.36), (0.07, 1.82, 0.4), (-0.08, 1.8, 0.36), (-0.2, 1.58, 0.3)]
    lo = [(x, floor - 0.08, z) for x, z in base]
    hi = [(x, floor + h + max(0.0, z - 1.4) * 0.2, z) for x, z, h in crest]
    for i in range(6):
        j = (i + 1) % 6
        mid_ = ((lo[i][0] + lo[j][0]) / 2, 0.5, (lo[i][2] + lo[j][2]) / 2 - 1.6)
        net_quad(b, [lo[i], lo[j], hi[j], hi[i]], mid_, u=(i / 3 % 1, i / 3 % 1 + 1 / 3), v=(0.0, 0.5))
    b.quad(S.PANELS, hi, [((0.15 + 0.7 * (p[0] + 0.25) / 0.5) * 0.5, (0.15 + 0.7 * (p[2] - 1.3) / 0.55) * 0.5) for p in hi], (0, 1, 0))
    with b.details():
        spindle(b, S.WOOD, (-0.08, floor + 0.41, 1.5), (0.13, floor + 0.4, 1.52), 0.05)
        spindle(b, S.WOOD, (-0.1, floor + 0.39, 1.62), (-0.1, floor + 0.41, 1.82), 0.045)
        AD.rope(b, S.THATCH, [(0.13, floor + 0.4, 1.52), (0.22, floor + 0.33, 1.6), (0.3, floor + 0.2, 1.75)], 0.012, n=4)

    # Colisão simples: o casco cheio até o estrado, a borda em dois trechos por lado e o bico da proa.
    # O espelho da popa fica sem sólido próprio (o orçamento da peça é de 160 triângulos): são 0,2 m
    # acima do estrado, que ela passaria andando de qualquer jeito, como passa a borda.
    b.col_prism([(-0.52, -2.4), (0.52, -2.4), (0.62, 0.3), (0.3, 1.95), (-0.3, 1.95), (-0.62, 0.3)], 0, DECK_Y)
    for s in (1, -1):
        b.col_prism([(s * 0.58, -2.4), (s * 0.66, 0.3), (s * 0.56, 0.3), (s * 0.48, -2.4)][::s], 0, LIFT + 0.6)
        b.col_prism([(s * 0.66, 0.3), (s * 0.36, 1.92), (s * 0.26, 1.92), (s * 0.56, 0.3)][::s], 0, LIFT + 0.66)
    b.col_prism([(-0.36, 1.92), (0.36, 1.92), (0.04, 2.72), (-0.04, 2.72)], 0, LIFT + 0.76)
    return b


# =================== térreo: a garagem ===================
def garage(b):
    # Chão de terra batida e toras de arrasto (koro) do fundo até fora da boca, a caminho do mar
    b.box(S.EARTH, (-X1 + 0.02, 0.0, -Z1 + 0.02), (X1 - 0.02, 0.012, Z1 + 0.05), faces='Y')
    bx = BOAT_AT[0]
    for k, z in enumerate((2.75, 3.6, 4.45, 5.25)):
        pole(b, S.DARK, (bx - 0.9 + 0.06 * (k % 2), 0.045, z), (bx + 0.9 + 0.05 * (k % 3), 0.045, z + 0.03 * (k % 2)), 0.05, n=6)

    # Paredes de tábua (vistas por fora e por dentro) no fundo e nas laterais
    for sx in (-1, 1):
        b.box(S.WOOD, (sx * (X1 - WALL_T), 0, -Z1), (sx * X1, G_TOP, Z1 - 0.1), faces='xX')
        b.col_box((sx * (X1 - WALL_COL), 0, -Z1), (sx * X1, G_TOP, Z1))
    b.box(S.WOOD, (-X1, 0, -Z1), (X1, G_TOP, -Z1 + WALL_T), faces='zZ')
    b.col_box((-X1, 0, -Z1), (X1, G_TOP, -Z1 + WALL_COL))

    # Pilares: grossos e chanfrados nos cantos da boca, quadrados ao longo das paredes
    for sx in (-1, 1):
        x = sx * (X1 - 0.1)
        b.post(x, Z1 - 0.12, 0.08, G_TOP, size=0.3, shape='chamfer', col=False)
        AD.stone_base(b, x, Z1 - 0.12, 0.0, 0.12, 0.26, 0.21, n=8)
        for z in (-Z1 + 0.09, -1.33, 1.33):
            b.post(sx * (X1 - WALL_T / 2), z, 0, G_TOP, size=0.2, col=False)
    for x in (-1.0, 1.0):
        b.post(x, -Z1 + WALL_T / 2, 0, G_TOP, size=0.2, col=False)

    # Vigas do sobrado em volta (a da frente é a verga da boca) e o forro com os barrotes
    b.box(S.DARK, (-X1 - 0.12, G_TOP, Z1 - 0.2), (X1 + 0.12, FLOOR2, Z1 + 0.1), along='x', faces='xXyzZ')
    b.box(S.DARK, (-X1 - 0.1, G_TOP, -Z1 - 0.1), (X1 + 0.1, FLOOR2, -Z1 + 0.16), along='x', faces='xXyzZ')
    for sx in (-1, 1):
        lo, hi = sorted((sx * (X1 - 0.16), sx * (X1 + 0.1)))
        b.box(S.DARK, (lo, G_TOP, -Z1 + 0.16), (hi, FLOOR2, Z1 - 0.2), along='z', faces='xXy')
    b.box(S.WOOD, (-X1 + 0.1, FLOOR2 - 0.05, -Z1 + 0.1), (X1 - 0.1, FLOOR2 - 0.04, Z1 - 0.15), along='z', faces='y')
    for z in (-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0):
        b.box(S.DARK, (-X1 + 0.16, G_TOP + 0.04, z - 0.07), (X1 - 0.16, FLOOR2 - 0.05, z + 0.07), along='x', faces='yzZ')
    # Mãos-francesas dos pilares da boca até a verga (acima da cabeça da Nagi)
    for sx in (-1, 1):
        AD.chamfer_beam(b, S.DARK, (sx * (X1 - 0.2), G_TOP - 0.62, Z1 - 0.12), (sx * (X1 - 0.85), G_TOP + 0.02, Z1 - 0.12), 0.12, 0.12)

    with b.details():
        # Mata-juntas e rodapé por fora (a lateral direita fica atrás da lenha no trecho do telheiro)
        for side, half in (('back', X1), ('left', Z1), ('right', Z1)):
            us = [u * 0.5 for u in range(int(-half / 0.5) + 1, int(half / 0.5))]
            for u in us:
                if side == 'right' and SHED_Z[0] < u < SHED_Z[1]:
                    continue
                if abs(u) > half - 0.3:
                    continue
                strip(b, side, u - 0.028, u + 0.028, 0.22, G_TOP, 0.03, top=False)
            strip(b, side, -half + 0.1, half - 0.1, 0.0, 0.22, 0.045, ends=False)


def garage_gear(b):
    """O que fica pendurado dentro da garagem: remos, rede com boias, cordas, boias de vidro e um covo."""
    xin = -X1 + WALL_T
    # Dois remos deitados em pinos na parede esquerda
    for k, (y, z0) in enumerate(((1.62, -2.9), (1.9, -2.5))):
        x = xin + 0.07
        a, mid_, c = Vector((x, y, z0)), Vector((x, y, z0 + 2.1)), Vector((x, y + 0.01, z0 + 3.7))
        pole(b, S.DARK, a, mid_ + Vector((0, 0, 0.08)), 0.024)
        L = (c - mid_).length
        prof = [(0, -0.03), (0.18, -0.06), (L - 0.12, -0.068), (L, -0.045), (L + 0.02, 0), (L, 0.045), (L - 0.12, 0.068),
                (0.18, 0.06), (0, 0.03)]
        AD.extrude(b, S.WOOD, prof, mid_, (0, 0, 1), UP, 0.026)
        with b.details():
            lashing(b, mid_ + Vector((0, 0, 0.04)), (0, 0, 1), 0.026, w=0.06)
            for z in (z0 + 0.5, z0 + 2.6):
                pole(b, S.DARK, (xin, y - 0.06, z), (xin + 0.16, y - 0.075 + 0.03 * k, z), 0.018, n=5)

    # Rede pendurada em dois pinos na parede do fundo, caindo em dobras, com boias de madeira na barra
    xa, xb = -2.3, 0.9
    zw = -Z1 + WALL_T + 0.07

    def top(x):
        return 2.15 - 0.18 * math.sin(math.pi * (x - xa) / (xb - xa))

    def length(x):
        return 1.05 + 0.18 * math.sin(2.4 * x + 0.6) + 0.12 * math.sin(math.pi * (x - xa) / (xb - xa))

    def fold(x):
        return 0.025 * math.sin(2 * math.pi * x / 0.55 + 0.3) + 0.012 * math.sin(2 * math.pi * x / 0.23)

    def surf(x, s):
        k = s / max(length(x), 1e-3)
        return Vector((x, top(x) - s, zw + fold(x) * (0.3 + 0.7 * k) + 0.02 * k))

    with b.details():
        net_mesh(b, surf, length, xa, xb, lambda x: (0, 0, 1), cell=0.36, step=0.27, width=0.024, two_sided=False)
        AD.rope(b, S.THATCH, [surf(xa + (xb - xa) * k / 8, 0.0) + Vector((0, 0.01, 0.005)) for k in range(9)], 0.014, n=4)
        AD.rope(b, S.THATCH, [surf(xa + (xb - xa) * k / 10, length(xa + (xb - xa) * k / 10) - 0.01) for k in range(11)],
                0.012, n=4)
        for x in (xa, xb):
            pole(b, S.DARK, (x, top(x) + 0.02, -Z1 + WALL_T), (x, top(x) + 0.05, -Z1 + WALL_T + 0.13), 0.02, n=5)
        for x in (-1.8, -0.9, 0.0, 0.6):
            p = surf(x, length(x) - 0.02)
            spindle(b, S.WOOD, p + Vector((-0.07, 0, 0.02)), p + Vector((0.07, 0, 0.02)), 0.045)
        # Na parede direita, por dentro: dois rolos de corda, um cacho de boias de vidro e um covo de bambu
        xr = X1 - WALL_T - 0.03
        rope_coil(b, (xr, 1.85, -2.4), (0, 0, 1), (-1, 0, 0))
        rope_coil(b, (xr, 1.7, -1.75), (0, 0, 1), (-1, 0, 0), r=0.13)
        pole(b, S.DARK, (X1 - WALL_T, 2.05, 0.3), (xr - 0.12, 2.08, 0.3), 0.018, n=5)
        glass_float(b, xr - 0.1, 1.72, 0.3, r=0.12, cord=0.2)
        a, c = Vector((xr - 0.1, 1.3, -0.75)), Vector((xr - 0.1, 1.9, -0.7))
        AD.rope(b, S.BAMBOO, [a.lerp(c, t) for t in (0.0, 0.08, 0.3, 0.7, 0.9, 1.0)], [0.05, 0.09, 0.105, 0.1, 0.08, 0.03], n=7, caps=True)
        AD.rope(b, S.THATCH, [c, c + Vector((0.05, 0.12, 0))], 0.008, n=3)
        pole(b, S.DARK, (X1 - WALL_T, 2.0, -0.7), (xr - 0.1, 2.03, -0.7), 0.018, n=5)
        # Na parede do fundo, à direita da rede: um cordão de peixes secando
        x, z = 1.9, -Z1 + WALL_T + 0.06
        b.box(S.DARK, (x - 0.006, 1.0, z - 0.006), (x + 0.006, 2.02, z + 0.006), faces='xXzZ')
        for k, y in enumerate((1.95, 1.72, 1.49, 1.26)):
            s = 1 if k % 2 else -1
            dried_fish(b, (x + 0.005 * s, y, z + 0.012), (0.12 * s, -1, 0), (1, 0.12 * s, 0), length=0.22)


def dried_fish(b, p, along, across, length=0.2, mat=S.KAWARA, depth=0.02):
    """Peixe inteiro seco: corpo em fuso e rabo em V, de `p` (cabeça) ao longo de `along`."""
    L, w = length, length * 0.17
    prof = [(0, 0), (L * 0.15, w * 0.8), (L * 0.45, w), (L * 0.75, w * 0.55), (L * 0.82, w * 0.25),
            (L, w * 0.85), (L * 0.95, 0), (L, -w * 0.85), (L * 0.82, -w * 0.25), (L * 0.75, -w * 0.55),
            (L * 0.45, -w), (L * 0.15, -w * 0.8)]
    AD.extrude(b, mat, prof, p, along, across, depth)


# =================== andar de cima, varanda e telhado ===================
def upper_floor(b):
    rect = (-X1, -Z1, X1, Z1)
    bays = b.frame(rect, FLOOR2, PLATE, 3, 4, sill=True, col=False)
    for side in ('front', 'back', 'left', 'right'):
        for a, c in bays[side]:
            b.wall(a, c, FLOOR2, PLATE, S.DARK)
    # Um bloco só para a moradia e a varanda (a Nagi não entra nem sobe ali)
    b.col_box((-X1, G_TOP, -Z1), (X1, PLATE, Z1 + BALC))

    # Travessa clara na altura do peitoril, de pilar a pilar (quebra o pano escuro)
    sill = FLOOR2 + 0.72
    for side, half in (('front', X1), ('back', X1), ('left', Z1), ('right', Z1)):
        strip(b, side, -half + 0.08, half - 0.08, sill - 0.16, sill - 0.07, 0.05, mat=S.WOOD, ends=False)
    # Janelas de treliça nas laterais e no fundo; na frente, a porta de shoji entre duas janelas
    for side in ('left', 'right'):
        for u0 in (-2.75, -0.75, 1.25):
            window(b, side, u0, u0 + 1.5, sill, sill + 0.8)
    window(b, 'back', -0.75, 0.75, sill, sill + 0.8)
    for u0 in (-2.7, 1.5):
        window(b, 'front', u0, u0 + 1.2, sill, sill + 0.8)
    window(b, 'front', -0.8, 0.8, FLOOR2 + 0.14, FLOOR2 + 1.68, kind='shoji', panels=2)


def balcony(b):
    """Varandinha estreita sobre a boca da garagem: barrotes em balanço, consolos, tábuas e guarda-corpo."""
    z0, z1 = Z1 + 0.1, Z1 + BALC
    b.box(S.WOOD, (-X1 - 0.06, BALC_Y - 0.06, z0), (X1 + 0.06, BALC_Y, z1), along='x', faces='xXyYZ')
    for x in (-2.75, -1.4, 0.0, 1.4, 2.75):
        b.box(S.DARK, (x - 0.06, BALC_Y - 0.2, z0), (x + 0.06, BALC_Y - 0.06, z1 + 0.09), along='z', faces='xXyZY')
    with b.details():
        for x in (-2.75, 2.75):   # consolos recortados sob os barrotes de canto
            prof = [(0.0, 0.0), (0.6, 0.0), (0.6, -0.06), (0.42, -0.12), (0.2, -0.3), (0.1, -0.52), (0.0, -0.56)]
            AD.extrude(b, S.DARK, prof, (x, BALC_Y - 0.2, z0), (0, 0, 1), UP, 0.08)
    rz = z1 - 0.07
    b.railing((-X1, rz), (X1, rz), BALC_Y, height=0.72, col=False)
    for sx in (-1, 1):
        for h, sec in ((0.72, 0.08), (0.72 * 0.45, 0.05)):
            b.beam(S.DARK, (sx * X1, BALC_Y + h, Z1 + 0.08), (sx * X1, BALC_Y + h, rz), sec, sec, ends=False)

    with b.details():
        # Rede estendida sobre o corrimão, caindo pela frente, com duas boias de vidro penduradas
        xa, xb = -2.5, -0.6
        top_y = BALC_Y + 0.72 + 0.045

        def length(x):
            return 0.62 + 0.12 * math.sin(3.1 * x + 0.5)

        def surf(x, s):
            k = s / length(x)
            return Vector((x + 0.02 * math.sin(5 * x) * k, top_y - s, rz + 0.05 + 0.03 * math.sin(9 * x + 1) * k + 0.03 * k))

        net_mesh(b, surf, length, xa, xb, lambda x: (0, 0, 1), cell=0.3, step=0.22, width=0.022, two_sided=False)
        AD.rope(b, S.DARK, [(x, top_y - 0.01 + 0.012 * math.sin(7 * x), rz) for x in (xa - 0.03, -2.0, -1.5, -1.0, xb + 0.03)],
                [0.03, 0.045, 0.035, 0.045, 0.03], n=5, caps=True)
        AD.rope(b, S.THATCH, [surf(xa + (xb - xa) * k / 6, length(xa + (xb - xa) * k / 6) - 0.01) for k in range(7)], 0.011, n=4)
        glass_float(b, 0.75, BALC_Y + 0.2, rz + 0.17, r=0.13, cord=0.38)
        glass_float(b, 1.05, BALC_Y + 0.0, rz + 0.15, r=0.11, cord=0.6)
        # Lanterna de papel pendurada sob a varanda, do lado direito da boca (acima da cabeça)
        AD.paper_lantern(b, 1.9, BALC_Y - 0.2, z1 - 0.2, r=0.15, h=0.34, cord=0.08)
        # Cacho de boias de vidro e um rolo de corda no pilar esquerdo da boca
        px, pz = -X1 + 0.1, Z1 + 0.06
        pole(b, S.DARK, (px, 2.1, pz - 0.03), (px, 2.13, pz + 0.16), 0.02, n=5)
        glass_float(b, px - 0.02, 1.72, pz + 0.17, r=0.13, cord=0.26)
        glass_float(b, px + 0.14, 1.5, pz + 0.16, r=0.11, cord=0.5)
        glass_float(b, px - 0.13, 1.36, pz + 0.15, r=0.1, cord=0.66)


def roof_and_gables(b):
    rect = (-X1, -Z1, X1, Z1)
    roof = b.roof(rect, PLATE, ROOF, axis='z', gable_mat=S.WOOD, detail=True)
    ex, ez = roof['half']           # meio beiral em x (águas) e meia empena em z
    tan = math.tan(ROOF['pitch'])
    th = ROOF['thickness']

    def roof_y(x):
        return roof['eave_y'] + tan * (ex - abs(x))

    # Ripas ao longo das águas, com pedras em cima (o vento do mar)
    rng = random.Random(31)
    for sign in (-1, 1):
        for row, x in enumerate((1.25, 2.75)):
            y = roof_y(x) + 0.065
            AD.chamfer_beam(b, S.DARK, (sign * x, y, -ez + 0.12), (sign * x, y, ez - 0.12), 0.1, 0.07)
            n = 3 if row == 0 else 4
            for k in range(n):
                z = ((k + 0.5) / n * 2 - 1) * (ez - 0.6) + rng.uniform(-0.35, 0.35)
                rock(b, rng, sign * (x + 0.2) + rng.uniform(-0.02, 0.02), z, lambda xx: roof_y(xx) + 0.03)

    # Empenas: mata-juntas no triângulo, respiro de treliça, terças aparecendo e o enfeite pendurado
    for sgn in (1, -1):
        z = sgn * (Z1 + 0.03)
        for x in (-2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5):
            if abs(x) < 0.4:
                continue
            y1 = roof_y(x) - th - 0.03
            b.quad(S.DARK, [(x - 0.028, PLATE, z), (x + 0.028, PLATE, z), (x + 0.028, y1, z), (x - 0.028, y1, z)],
                   [(0, PLATE / T), (0.028, PLATE / T), (0.028, y1 / T), (0, y1 / T)], (0, 0, sgn))
        side = 'front' if sgn > 0 else 'back'
        window(b, side, -0.36, 0.36, PLATE + 0.3, PLATE + 0.92)
        # terças: a da cumeeira e duas a meia água, com a ponta para fora sob o beiral da empena
        for x in (0.0, -1.7, 1.7):
            y = roof_y(x) - th - (0.2 if x == 0 else 0.13)
            b.beam(S.DARK, (x, y, sgn * (Z1 - 0.05)), (x, y, sgn * (ez - 0.12)), 0.16, 0.18)
        for sx in (-1, 1):
            b.beam(S.DARK, (sx * X1, PLATE - 0.09, sgn * Z1), (sx * X1, PLATE - 0.09, sgn * (ez - 0.2)), 0.14, 0.16)
    with b.details():
        top = roof['ridge_y'] - ROOF['ridge'][1] - 0.02
        w, d = 0.26, 0.34
        prof = [(-w, 0.0), (-w * 0.7, -d * 0.35), (-w * 0.35, -d * 0.47), (0.0, -d), (w * 0.35, -d * 0.47),
                (w * 0.7, -d * 0.35), (w, 0.0)]
        for sgn in (1, -1):
            AD.extrude(b, S.DARK, prof, (0.0, top, sgn * (ez + 0.03)), (1, 0, 0), UP, 0.05)
    return roof


# =================== telheiro de lenha e escada de mão ===================
def woodshed(b):
    """
    Telheiro de uma água na lateral direita, cheio de lenha até o forro. A colisão é um bloco só,
    do chão ao telhado (topo plano, na média da água): é o degrau por onde a Nagi chega ao beiral.
    """
    s0, s1 = SHED_Z
    w, run, th = SHED_W, SHED_RUN, SHED_TH
    tan = (SHED_TOP - SHED_LOW) / run
    arc = math.hypot(run, SHED_TOP - SHED_LOW)
    uvs = [(s0 / T, arc / T), (s1 / T, arc / T), (s1 / T, 0), (s0 / T, 0)]
    b.quad(S.WOOD, [(w, SHED_TOP, s0), (w, SHED_TOP, s1), (w + run, SHED_LOW, s1), (w + run, SHED_LOW, s0)], uvs, (0, 1, 0))
    b.quad(S.DARK, [(w, SHED_TOP - th, s0), (w, SHED_TOP - th, s1), (w + run, SHED_LOW - th, s1), (w + run, SHED_LOW - th, s0)],
           uvs, (0, -1, 0))
    b.quad(S.WOOD, [(w + run, SHED_LOW, s0), (w + run, SHED_LOW, s1), (w + run, SHED_LOW - th, s1), (w + run, SHED_LOW - th, s0)],
           [(s0 / T, th / T), (s1 / T, th / T), (s1 / T, 0), (s0 / T, 0)], (1, 0, 0))
    for s, sign in ((s0, -1), (s1, 1)):
        b.quad(S.DARK, [(w, SHED_TOP, s), (w + run, SHED_LOW, s), (w + run, SHED_LOW - th, s), (w, SHED_TOP - th, s)],
               [(0, 0), (0, arc / T), (th / T, arc / T), (th / T, 0)], (0, 0, sign))

    def top_y(x):
        return SHED_TOP - tan * (x - w)

    n_ = Vector((tan, 1, 0)).normalized()
    with b.details():
        for z in spaced_in(s0 + 0.12, s1 - 0.12, 5):   # ripas descendo a água
            AD.half_roll(b, S.DARK, [(Vector((x, top_y(x), z)), Vector((1, -tan, 0)).normalized(), Vector((0, 0, 1)), n_)
                                     for x in (w + 0.02, w + run - 0.02)], 0.03, raise_=0.0)
        for z in spaced_in(s0 + 0.25, s1 - 0.25, 5):   # caibros
            b.beam(S.DARK, (w, SHED_TOP - th - 0.035, z), (w + run - 0.05, SHED_LOW - th - 0.035, z), 0.06, 0.07, bottom=True)
    # Travessa sobre três esteios redondos, amarrados com corda
    under = top_y(SHED_POST_X) - th
    b.box(S.DARK, (SHED_POST_X - 0.05, under - 0.1, s0 + 0.05), (SHED_POST_X + 0.05, under, s1 - 0.05), along='z', faces='xXyzZ')
    posts = (s0 + 0.15, (s0 + s1) / 2, s1 - 0.15)
    for z in posts:
        b.post(SHED_POST_X, z, 0, under - 0.1, size=0.11, shape='round', col=False)
        with b.details():
            band_v(b, SHED_POST_X, z, under - 0.26, under - 0.12, 0.06)
            AD.stone_base(b, SHED_POST_X, z, 0.0, 0.08, 0.11, 0.09, n=7)
    # Uma ripa e duas pedras segurando as tábuas
    xr = w + run - 0.4
    b.beam(S.DARK, (xr, top_y(xr) + 0.05, s0 + 0.08), (xr, top_y(xr) + 0.05, s1 - 0.08), 0.09, 0.06, bottom=False)
    rng = random.Random(4)
    for z in (-2.3, -0.4):
        rock(b, rng, xr - 0.24, z, lambda x: top_y(x) + 0.03)

    # Lenha: duas pilhas entre os esteios, com os topos das toras para fora
    face = SHED_POST_X - 0.1
    r = 0.15
    rng = random.Random(9)
    for za, zb in ((posts[0] + 0.12, posts[1] - 0.12), (posts[1] + 0.12, posts[2] - 0.12)):
        top = 0.0
        row = 0
        logs = []
        while True:
            y = r * 1.08 + row * r * 1.72
            if y + r > under - 0.16:
                break
            n = int((zb - za) / (2 * r)) - (row % 2)
            pad = ((zb - za) - n * 2 * r) / 2
            for k in range(n):
                logs.append((y + rng.uniform(-0.01, 0.01), za + pad + r + k * 2 * r, r * rng.uniform(0.82, 1.0)))
            top = y + r
            row += 1
        b.box(S.DARK, (X1 + 0.02, 0, za), (face, top - 0.05, zb), along='x', faces='XzZY')
        with b.details():
            for y, z, rr in logs:
                out = rng.uniform(0.015, 0.05)
                # topo da tora: polígono torto de sete lados, cada um num tom da textura (um pedacinho dela)
                ph, u0, v0 = rng.uniform(0, 1), rng.uniform(0.05, 0.9), rng.uniform(0.05, 0.9)
                ks = [rng.uniform(0.86, 1.0) for _ in range(7)]
                rim = [(face + out, y + rr * ks[j] * math.cos(2 * math.pi * (j + ph) / 7),
                        z + rr * ks[j] * math.sin(2 * math.pi * (j + ph) / 7)) for j in range(7)]
                b.quad(S.WOOD, rim, [(u0 + 0.012 * math.cos(2 * math.pi * j / 7), v0 + 0.03 * math.sin(2 * math.pi * j / 7))
                                     for j in range(7)], (1, 0, 0))
    # Um machado cravado num cepo não cabe no bloco: fica só a lenha. Colisão: um bloco do chão ao telhado
    b.col_box((X1, 0, s0), (w + run, SHED_COL, s1))
    info = dict(eave_y=SHED_LOW, lip_y=SHED_COL, ridge_y=SHED_TOP, plate_y=under)
    b.roofs.append(info)
    return info


def spaced_in(a, c, n):
    return [a + (c - a) * k / (n - 1) for k in range(n)]


def ladder(b):
    """Escada de mão encostada por fora na parede esquerda, até a viga do sobrado."""
    foot, top = Vector((-X1 - 0.8, 0.012, LADDER_Z)), Vector((-X1 - 0.13, FLOOR2 + 0.3, LADDER_Z))
    for dz in (-0.22, 0.22):
        o = Vector((0, 0, dz))
        b.beam(S.WOOD, foot + o, top + o * 0.9, 0.05, 0.07)
    with b.details():
        for k in range(9):
            p = foot.lerp(top, 0.09 + 0.1 * k)
            pole(b, S.DARK, p + Vector((0, 0, -0.25)), p + Vector((0, 0, 0.25)), 0.02, n=4)
        # um rolo de corda e um cordão de peixes na mesma parede
        rope_coil(b, (-X1 - 0.05, 1.8, 0.9), (0, 0, 1), (-1, 0, 0))
        x, z = -X1 - 0.07, 2.3
        b.box(S.DARK, (x - 0.006, 1.0, z - 0.006), (x + 0.006, 2.02, z + 0.006), faces='xXzZ')
        pole(b, S.DARK, (-X1, 2.03, z), (-X1 - 0.11, 2.05, z), 0.015, n=5)
        for k, y in enumerate((1.95, 1.72, 1.49, 1.26)):
            s = 1 if k % 2 else -1
            dried_fish(b, (x - 0.012, y, z + 0.005 * s), (0, -1, 0.12 * s), (0, 0.12 * s, 1), length=0.22)


def build_boathouse():
    b = Building('boathouse')
    garage(b)
    merge(b, build_boat(), BOAT_AT)
    garage_gear(b)
    upper_floor(b)
    balcony(b)
    roof = roof_and_gables(b)
    shed = woodshed(b)
    ladder(b)
    assert S.OPENING_MIN[1] <= G_TOP and 2 * (X1 - WALL_COL) >= 3.0
    assert S.EAVE_GRAB[0] <= shed['lip_y'] <= S.EAVE_GRAB[1], f'telheiro fora do alcance: {shed["lip_y"]:.2f}'
    step = roof['lip_y'] - shed['lip_y']
    assert S.LEDGE_STEP[0] <= step <= S.LEDGE_STEP[1], f'do telheiro ao beiral: {step:.2f}'
    return b


# =================== secador de peixe ===================
RACK_X = 1.36                       # eixo dos pés
RACK_Z = 0.36                       # afastamento dos pés (0,8 m de fundo com as varas)
RACK_TOP = 2.0                      # varas de cima
RACK_LOW = 1.2                      # varas de baixo
RACK_HALF = (1.5, 0.4)              # meia largura e meio fundo da colisão


def open_fish(b, rng, x, y, z, size=0.34):
    """
    Peixe aberto (himono) pendurado pela cabeça em (x, y, z): corpo em escudo, mais largo em cima,
    e o rabo em V; a carne (papel) para a frente e a pele (cinza) para trás, um pouco virado.
    """
    yaw = rng.uniform(-0.35, 0.35)
    ax = Vector((math.cos(yaw), 0, math.sin(yaw)))
    nrm = Vector((-math.sin(yaw), 0, math.cos(yaw)))
    s = size * rng.uniform(0.85, 1.1)
    w = s * 0.3
    body = [(0, 0), (-w * 0.7, -s * 0.04), (-w, -s * 0.28), (-w * 0.8, -s * 0.55), (-w * 0.22, -s * 0.82),
            (w * 0.22, -s * 0.82), (w * 0.8, -s * 0.55), (w, -s * 0.28), (w * 0.7, -s * 0.04)]
    tail = [(0, -s * 0.78), (-w * 0.55, -s), (0, -s * 0.93), (w * 0.55, -s)]
    o = Vector((x, y, z))
    for prof in (body, tail):
        pts = [o + ax * u + UP * v for u, v in prof]
        uv = [(0.25 + u / (4 * w) * 0.4, 0.5 + v / s * 0.4) for u, v in prof]
        b.quad(S.PAPER, pts, uv, nrm)
        b.quad(S.KAWARA, [p - nrm * 0.006 for p in pts], [(u / T, v / T) for u, v in prof], -nrm)
    # a espinha, escura, no meio da carne
    sp = [o + ax * u + UP * v + nrm * 0.003 for u, v in ((-0.008, -s * 0.06), (0.008, -s * 0.06), (0.006, -s * 0.8), (-0.006, -s * 0.8))]
    b.quad(S.DARK, sp, out=nrm)


def build_fish_rack():
    b = Building('fish-rack')
    rng = random.Random(17)
    # Quatro pés de bambu, um pouco abertos embaixo, e as travessas das pontas em dois níveis
    for n, sx in enumerate((-1, 1)):
        x = sx * RACK_X
        for k, sz in enumerate((1, -1)):
            a, c = (x + 0.03 * sx, 0, sz * (RACK_Z + 0.03)), (x, RACK_TOP + 0.1 - 0.05 * k, sz * (RACK_Z - 0.06))
            bamboo_pole(b, a, c, r=0.036, stalk=2 + 5 * n + 3 * k, nodes=0.5)
        for y, r in ((RACK_TOP - 0.07, 0.028), (RACK_LOW - 0.07, 0.028), (0.35, 0.024)):
            bamboo_pole(b, (x - 0.045 * sx, y, -RACK_Z - 0.1), (x - 0.045 * sx, y + 0.01, RACK_Z + 0.1), r=r, stalk=4 + n, nodes=0.3)
            with b.details():
                for sz in (1, -1):
                    lashing(b, (x - 0.02 * sx, y, sz * (RACK_Z - 0.03 - 0.02 * (y < 1))), (0, 1, 0), 0.045, w=0.1)
    # Varas compridas: três em cima, duas embaixo, com os peixes abertos enfiados pela cabeça
    rows = [(RACK_TOP - 0.01, -0.3), (RACK_TOP, 0.0), (RACK_TOP - 0.012, 0.3), (RACK_LOW - 0.01, -0.18), (RACK_LOW, 0.2)]
    for k, (y, z) in enumerate(rows):
        bamboo_pole(b, (-1.5, y + 0.004 * k, z), (1.5, y - 0.004 * k, z), r=0.024, stalk=1 + 3 * k, nodes=0.45)
        n = 8 if k % 2 == 0 else 7
        with b.details():
            for i in range(n):
                x = -1.18 + 2.36 * (i + 0.5 * (k % 2)) / (n - 1 + (k % 2)) + rng.uniform(-0.03, 0.03)
                if abs(abs(x) - RACK_X) < 0.12:
                    continue
                open_fish(b, rng, x, y - 0.005, z + 0.026, size=0.36 if y > 1.5 else 0.32)
    # Peneira de palha no chão, debaixo do secador, com os peixes que ainda vão para a vara
    cx, cz = 0.55, 0.02
    drum_lathe(b, S.THATCH, cx, cz, [(0.3, 0.0), (0.36, 0.05), (0.38, 0.11), (0.37, 0.13)], n=10, cap=S.THATCH, cap_y=0.09)
    with b.details():
        band_v(b, cx, cz, 0.09, 0.135, 0.375, mat=S.BAMBOO, n=10)
        for k, (dx, dz, yaw) in enumerate(((-0.12, -0.05, 0.3), (0.06, 0.08, -0.5), (0.1, -0.12, 1.2))):
            dried_fish(b, (cx + dx, 0.105 + 0.004 * k, cz + dz), (math.cos(yaw), 0, math.sin(yaw)),
                       (-math.sin(yaw), 0, math.cos(yaw)), length=0.26, depth=0.02)
    # Balde de madeira da salmoura na outra ponta
    tx, tz = -0.75, 0.0
    drum_lathe(b, S.WOOD, tx, tz, [(0.17, 0.0), (0.19, 0.16), (0.2, 0.3)], n=9, cap=S.KAWARA, cap_y=0.24)
    with b.details():
        band_v(b, tx, tz, 0.05, 0.1, 0.175, mat=S.BAMBOO, n=9)
        band_v(b, tx, tz, 0.22, 0.27, 0.195, mat=S.BAMBOO, n=9)

    # Colisão: sólido inteiro (os peixes descem até 0,85 m: a Nagi não passa por baixo), topo plano
    b.col_box((-RACK_HALF[0], 0, -RACK_HALF[1]), (RACK_HALF[0], RACK_TOP + 0.03, RACK_HALF[1]))
    return b


def placed(pieces, i, gap=2.0):
    """Origem da peça `i` no espaço da primeira, como o `finish` arruma as peças lado a lado (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


if __name__ == '__main__':
    pieces = [build_boathouse(), build_fish_rack()]
    rack_at = placed(pieces, 1)

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('mouth', dict(az=12, el=8, center=(0.0, 1.5, Z1), size=7.5)),
        ('inside', dict(az=-28, el=14, center=(-0.3, 1.1, 1.0), size=6.5)),
        ('balcony', dict(az=25, el=14, center=(0.0, 3.6, Z1 + 0.4), size=7.0)),
        ('shed', dict(az=70, el=14, center=(X1 + 0.8, 1.6, -1.2), size=6.0)),
        ('left', dict(az=-70, el=12, center=(-X1 - 0.3, 2.2, 0.0), size=9.5)),
        ('fish-rack', dict(az=20, el=8, center=at(rack_at, 0.0, 1.05, 0.0), size=3.8)),
    ]
    finish(pieces, name='boathouse', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'BOATHOUSE AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
