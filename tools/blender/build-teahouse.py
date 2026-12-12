"""
Casa de chá de beira de estrada (chaya): o ponto de descanso dos viajantes. Casinha simples de
3 x 3 vãos sob um telhado só, de lascas de madeira em duas águas (cumeeira ao longo de x). Os dois
vãos do fundo são a parte fechada (barro com saia de tábuas; para a frente, uma porta de correr de
shoji e uma janela de treliça); o vão da frente é um alpendre ABERTO de chão de terra batida,
sustentado por quatro pilares, com o forro e os caibros aparentes.

No alpendre e na frente: três bancos-plataforma (shogi), os dois de fora cobertos com o pano
vermelho (um deles com a bandeja de chá), o fogareiro de barro com a chaleira de bronze sobre uma
base de pedra, um barril d'água com a concha, uma estante com potes, o noren índigo pendurado numa
vara de bambu no vão do meio e uma lanterna de papel alta num poste ao lado da entrada.

Kit 2 (detalhado): telhado de lascas com as fiadas em degrau e os caibros aparentes no beiral (os
do alpendre continuam os do beiral até a parede), pilares roliços sobre pedras arredondadas, vigas
com as pontas saindo dos pilares, a placa (kanban) na viga da frente, duas lanternas de papel
penduradas, janela de varas de bambu (renji-mado) com moldura na frente da parte fechada, janela
redonda (marumado) com grade de bambu do lado direito, bancos com travessas e o pano caído em
pregas, o guarda-sol de papel (nodate-gasa) aberto sobre o banco da esquerda e a bandeira (nobori)
num mastro de bambu no banco da direita. A colisão é a mesma da versão anterior.

Jogo: a Nagi ENTRA andando no alpendre pelo vão do meio (ou pelos lados), passando por baixo do
noren, que não tem colisão. A parte fechada é um bloco só. Os bancos têm colisão (ela sobe pulando).
De fora, ela se pendura no beiral da frente ou no de trás (aba de colisão a ~2,8 m) e anda no
telhado até a cumeeira. O guarda-sol e a bandeira saem de dentro dos bancos e ficam acima de 2,2 m;
as lanternas do alpendre terminam a 2,2 m. A lanterna do poste é sólida até o telhadinho (uma caixa
da largura dela, do chão a 2,36 m): de cima do banco, a cabeça da Nagi fica na altura dela.

Rodar:  blender -b -P tools/blender/build-teahouse.py   (ou: npm run assets:build -- teahouse)
Gera:   assets-src/teahouse.blend, frontend/public/assets/models/teahouse.glb,
        docs/previews/teahouse.png (+ closes e -far)
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
N = 3                               # vãos de frente e de fundo
X1 = Z1 = N * K / 2                 # meia largura e meia profundidade da planta
ZW = Z1 - K                         # parede da frente da parte fechada (o alpendre vai de ZW a Z1)
# Topo das paredes. Com o telhado de lascas, a aba de colisão fica a ~2,78 m (a Nagi alcança do chão,
# e também de cima dos bancos da frente) e a laje de colisão do telhado, que cobre a planta inteira,
# começa a ~2,33 m: ela anda no alpendre e ainda cabe em pé em cima do banco de dentro
PLATE = 2.85
TOP_BEAM = S.BEAM * 1.3             # altura da viga do topo que frame() desenha
FOOT = 0.2                          # base de pedra da parte fechada
SKIRT = 1.0                         # topo da saia de tábuas
RAIL = 2.25                         # travessa acima da porta
ROOF = dict(S.ROOF_SHINGLE)
BENCH_H = 0.4                       # altura dos bancos
RAFTER = 0.1                        # altura dos caibros sob o forro

# Bancos (x0, z0, x1, z1): um dentro do alpendre, sob a janela, e dois na frente, logo depois da linha
# do beiral (debaixo dele o pulo esbarra na laje do telhado; fora, o banco serve de degrau para o beiral)
BENCH_IN = (-2.55, 1.1, -0.75, 1.7)
BENCH_LEFT = (-2.85, 3.95, -1.05, 4.55)    # o do guarda-sol
BENCH_RIGHT = (0.95, 3.95, 2.75, 4.55)     # o da bandeja e da bandeira
STOVE = (1.38, 1.86, 2.14, 2.58)           # base de pedra do fogareiro
STOVE_H = 0.36
BARREL = (2.43, 2.22)                      # centro do barril, encostado na base do fogareiro
SHELF = (1.1, ZW + 0.08, 2.4, ZW + 0.4)    # estante de potes, na parede do vão direito
SHELF_H = 1.5
NOREN_Y = (1.75, 2.35)                     # de onde até onde o pano desce
LANTERN = (-0.88, 4.25)                    # poste da lanterna, na ponta do banco, fora do beiral
# Guarda-sol: o cabo sai de um furo no banco da esquerda; a aba fica a 2,27 m e não encosta no beiral
UMBRELLA = (-2.08, 4.45)
UMB_R, UMB_RIM, UMB_TOP = 0.85, 2.27, 2.61
# Bandeira: mastro na ponta do banco da direita; o pano vai para fora (+x), de 2,35 m para cima
NOBORI = (2.66, 4.46)
FLAG_Y = (2.35, 4.02)
FLAG_W = 0.55
LAMP_TOP = 2.76                            # onde o cordão das lanternas do alpendre encosta no forro


def lathe(b, mat, x, z, profile, sides=6, top=None, phase=0.5, around=False):
    """
    Sólido de revolução facetado em torno do eixo vertical em (x, z). `profile` = [(raio, y), ...],
    de baixo para cima. `top`: material da tampa no último anel. `phase` = 0 põe uma face virada
    para +z (com 6 lados); 0,5 põe uma quina. `around`: gira a textura para o veio dar a volta (aros).
    """
    def ring(r, y):
        return [(x + r * math.cos(2 * math.pi * (i + phase) / sides), y, z + r * math.sin(2 * math.pi * (i + phase) / sides))
                for i in range(sides)]

    rings = [ring(r, y) for r, y in profile]
    v = 0.0
    for (r0, y0), (r1, y1), lo, hi in zip(profile, profile[1:], rings, rings[1:]):
        slant = math.hypot(r1 - r0, y1 - y0)
        w = 2 * max(r0, r1) * math.sin(math.pi / sides) / T
        for i in range(sides):
            j = (i + 1) % sides
            mid = 2 * math.pi * (i + phase + 0.5) / sides
            out = (math.cos(mid) * (y1 - y0), r0 - r1, math.sin(mid) * (y1 - y0))
            uvs = [(i * w, v / T), ((i + 1) * w, v / T), ((i + 1) * w, (v + slant) / T), (i * w, (v + slant) / T)]
            if around:
                uvs = [(q, p) for p, q in uvs]
            b.quad(mat, [lo[i], lo[j], hi[j], hi[i]], uvs, out)
        v += slant
    if top:
        b.quad(top, rings[-1], [(p[0] / T, p[2] / T) for p in rings[-1]], (0, 1, 0))


def rafter(b, x, pts, cap=None, w=0.08, d=RAFTER):
    """
    Caibro encostado por baixo do telhado, passando pelos pontos (y, z) da face de baixo das lascas.
    Só o que se vê de baixo: fundo e dois lados em cada trecho, e o topo na ponta se `cap` (+1 ou -1:
    para que lado a ponta olha).
    """
    h = w / 2
    v = 0.0
    for (ya, za), (yb, zb) in zip(pts, pts[1:]):
        length = math.hypot(zb - za, yb - ya) / T
        b.quad(S.DARK, [(x - h, ya - d, za), (x + h, ya - d, za), (x + h, yb - d, zb), (x - h, yb - d, zb)],
               [(0, v), (w / T, v), (w / T, v + length), (0, v + length)], (0, -1, 0))
        for side in (-1, 1):
            xs = x + side * h
            b.quad(S.DARK, [(xs, ya - d, za), (xs, ya, za), (xs, yb, zb), (xs, yb - d, zb)],
                   [(0, v), (d / T, v), (d / T, v + length), (0, v + length)], (side, 0, 0))
        v += length
    if cap:
        (ya, za) = pts[0]
        b.quad(S.DARK, [(x - h, ya - d, za), (x + h, ya - d, za), (x + h, ya, za), (x - h, ya, za)],
               [(0, 0), (w / T, 0), (w / T, d / T), (0, d / T)], (0, 0, cap))


# =================== paredes, janelas ===================
def wall_axes(b, a, c):
    """Meio do pano de parede entre os pontos de planta a e c, a direção 'direita' de quem olha de fora e a normal para fora."""
    a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    mid = (a3 + c3) / 2
    n = UP.cross(c3 - a3).normalized()
    if n.dot(mid - Vector((b.center[0], 0, b.center[1]))) < 0:
        n = -n
    return mid, UP.cross(n), n, (c3 - a3).length / 2


def wbox(b, mat, P, s0, s1, y0, y1, d0, d1, along='y'):
    """Caixa encostada na parede: de s0 a s1 ao longo dela, y0 a y1 de altura, d0 a d1 para fora (sem o fundo)."""
    lo, hi = P(s0, y0, d0), P(s1, y1, d1)
    n = P(0, 0, 1) - P(0, 0, 0)
    back = ('x' if n.x > 0.5 else 'X' if n.x < -0.5 else 'z' if n.z > 0.5 else 'Z')
    b.box(mat, lo, hi, along=along, faces=''.join(f for f in 'xXyYzZ' if f != back))


def lattice_window(b, a, c, y0, y1, inset=0.36, bars=7):
    """
    Janela de varas de bambu (renji-mado): shoji por trás, moldura escura com peitoril de tábua e as
    varas verticais amarradas por duas travessas de bambu.
    """
    mid, u, n, half = wall_axes(b, a, c)
    w = half - inset

    def P(s, y, d):
        return mid + u * s + n * d + UP * y

    b.quad(S.PANELS, [P(-w, y0, 0.012), P(w, y0, 0.012), P(w, y1, 0.012), P(-w, y1, 0.012)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], n, rect=S.PANEL['shoji'])
    f = 0.07
    wbox(b, S.DARK, P, -w - f, w + f, y1, y1 + f, 0, 0.07, along='x')            # verga
    wbox(b, S.WOOD, P, -w - f - 0.05, w + f + 0.05, y0 - 0.06, y0, 0, 0.11, along='x')   # peitoril
    for s in (-w - f, w):                                                           # ombreiras
        wbox(b, S.DARK, P, s, s + f, y0, y1, 0, 0.06)
    with b.details():
        for k in range(bars):
            s = -w + 2 * w * (k + 0.5) / bars
            p = P(s, 0, 0.035)
            AD.column(b, S.BAMBOO, p.x, p.z, y0, y1, 0.017, n=6)
        for t in (0.3, 0.72):
            y = y0 + (y1 - y0) * t
            AD.rope(b, S.BAMBOO, [P(-w, y, 0.058), P(w, y, 0.058)], 0.013, n=5)


def round_window(b, a, c, yc, r):
    """
    Janela redonda (marumado): disco de shoji recuado, aro escuro com espessura e a grade de bambu
    (varas verticais e duas travessas) presa por dentro do aro.
    """
    mid, u, n, _half = wall_axes(b, a, c)
    seg = 18

    def Q(rad, ang, d):
        return mid + u * (rad * math.cos(ang)) + UP * (yc + rad * math.sin(ang)) + n * d

    angs = [2 * math.pi * i / seg for i in range(seg)]
    rect = S.PANEL['shoji']
    for a0, a1 in zip(angs, angs[1:] + angs[:1]):
        pts = [Q(0, 0, 0.012), Q(r, a0, 0.012), Q(r, a1, 0.012)]
        uvs = [(0.5, 0.5)] + [(0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)) for t in (a0, a1)]
        b.quad(S.PANELS, pts, uvs, n, rect=rect)
        ro, d = r + 0.09, 0.06
        b.quad(S.DARK, [Q(r, a0, d), Q(r, a1, d), Q(ro, a1, d), Q(ro, a0, d)], out=n)                     # face do aro
        mid_a = (a0 + a1) / 2
        radial = u * math.cos(mid_a) + UP * math.sin(mid_a)
        b.quad(S.DARK, [Q(ro, a0, 0), Q(ro, a1, 0), Q(ro, a1, d), Q(ro, a0, d)], out=radial)                # borda de fora
        b.quad(S.DARK, [Q(r, a0, 0.012), Q(r, a1, 0.012), Q(r, a1, d), Q(r, a0, d)], out=-radial)          # vão
    with b.details():
        for s in (-0.6, -0.3, 0.0, 0.3, 0.6):
            h = math.sqrt(max(r * r - (s * r) ** 2, 0.0))
            p = mid + u * (s * r) + n * 0.035
            AD.column(b, S.BAMBOO, p.x, p.z, yc - h, yc + h, 0.016, n=6)
        for t in (-0.35, 0.35):
            h = math.sqrt(r * r - (t * r) ** 2)
            y = yc + t * r
            AD.rope(b, S.BAMBOO, [mid + u * -h + n * 0.05 + UP * y, mid + u * h + n * 0.05 + UP * y], 0.013, n=5)


def earth_bay(b, a, c, window=None):
    """
    Vão fechado: saia de tábuas, barro e uma faixa de reboco em cima. `window`: 'panel' (treliça
    pintada, com moldura), 'bamboo' (varas de bambu modeladas) ou 'round' (janela redonda).
    """
    b.wall(a, c, FOOT, SKIRT, S.WOOD)
    b.wall(a, c, SKIRT, RAIL, S.EARTH)
    b.wall(a, c, RAIL, PLATE, S.PLASTER)
    if window == 'bamboo':
        lattice_window(b, a, c, SKIRT + 0.25, RAIL - 0.2)
    elif window == 'round':
        round_window(b, a, c, (SKIRT + RAIL) / 2 + 0.02, 0.46)
    elif window == 'panel':
        (ax, az), (cx, cz) = a, c
        k = 0.36 / math.hypot(cx - ax, cz - az)
        p = (ax + (cx - ax) * k, az + (cz - az) * k)
        q = (cx + (ax - cx) * k, cz + (az - cz) * k)
        b.panel(p, q, SKIRT + 0.2, RAIL - 0.2, 'lattice')
        mid, u, n, half = wall_axes(b, a, c)
        w = half - 0.36

        def P(s, y, d):
            return mid + u * s + n * d + UP * y

        wbox(b, S.DARK, P, -w - 0.06, w + 0.06, RAIL - 0.2, RAIL - 0.14, 0, 0.06, along='x')
        wbox(b, S.WOOD, P, -w - 0.1, w + 0.1, SKIRT + 0.14, SKIRT + 0.2, 0, 0.1, along='x')
        for s in (-w - 0.06, w):
            wbox(b, S.DARK, P, s, s + 0.06, SKIRT + 0.2, RAIL - 0.2, 0, 0.05)


def rolled_blind(b, sign):
    """Persiana de bambu (sudare) enrolada no alto da abertura do lado do alpendre, presa por dois cordões."""
    x = sign * X1
    y = PLATE - TOP_BEAM - 0.06
    za, zb = ZW + 0.18, Z1 - 0.15
    AD.rope(b, S.BAMBOO, [(x, y, za), (x, y, zb)], 0.055, n=8, caps=True, swap_uv=True)
    with b.details():
        for z in (za + 0.3, zb - 0.3):
            loop = [(math.sin(a) * 0.064, math.cos(a) * 0.064) for a in (0.0, 1.2, 2.2, 3.14, 4.1, 5.1, 6.28)]
            AD.rope(b, S.PAPER, [(x + dx, y + 0.06 + dy if k in (0, 6) else y + dy, z) for k, (dx, dy) in enumerate(loop)],
                    0.008, n=4)


def awning(b, a, c, y=RAIL + 0.2, out=0.55, drop=0.13):
    """
    Alpendrezinho de tábuas (hisashi) sobre uma porta: tábua inclinada com a testeira escura, duas
    mãos-francesas recortadas e as ripas por cima. Fica abaixo dos caibros do beiral e acima de 2,2 m.
    """
    mid, u, n, half = wall_axes(b, a, c)
    w = half - 0.05

    def P(s, yy, d):
        return mid + u * s + n * d + UP * yy

    th = 0.04
    top = [P(-w, y, 0), P(w, y, 0), P(w, y - drop, out), P(-w, y - drop, out)]
    b.quad(S.WOOD, top, out=n + UP * 3)
    b.quad(S.WOOD, [p - UP * th for p in top], out=n - UP * 3)
    b.quad(S.DARK, [P(-w, y - drop - th - 0.03, out), P(w, y - drop - th - 0.03, out), P(w, y - drop + 0.01, out),
                    P(-w, y - drop + 0.01, out)], out=n)
    for s in (-w, w):
        b.quad(S.DARK, [P(s, y - th, 0), P(s, y, 0), P(s, y - drop, out), P(s, y - drop - th, out)], out=u * s)
    with b.details():
        for k in range(6):   # ripas por cima
            s = -w + 0.1 + (2 * w - 0.2) * k / 5
            AD.rope(b, S.DARK, [P(s, y + 0.012, 0.02), P(s, y - drop + 0.012, out - 0.02)], 0.014, n=4)
        for s in (-w + 0.15, w - 0.15):   # mãos-francesas
            prof = [(0, 0), (0, -0.42), (0.06, -0.42), (out - 0.06, -0.04), (out - 0.06, 0)]
            AD.extrude(b, S.DARK, prof, P(s, y - th - (drop - 0.02) * 0.06 / out, 0), n, UP, 0.06)


def open_bay(b, a, c, kind):
    """Vão com porta até a travessa e reboco em cima."""
    b.wall(a, c, FOOT, RAIL, kind)
    b.wall(a, c, RAIL, PLATE, S.PLASTER)


def closed_part(b):
    """Os dois vãos do fundo: base de pedra, estrutura, paredes e um bloco só de colisão."""
    rect = (-X1, -Z1, X1, ZW)
    b.center = (0.0, (ZW - Z1) / 2)
    b.base((-X1 - 0.12, -Z1 - 0.12, X1 + 0.12, ZW + 0.12), h=FOOT, col=False)
    # Capa da base de pedra lavrada (só malha, sem colisão como a base)
    b.box(S.GRANITE, (-X1 - 0.15, FOOT - 0.06, -Z1 - 0.15), (X1 + 0.15, FOOT + 0.01, ZW + 0.15), faces='xXzZY')
    bays = b.frame(rect, FOOT, PLATE, N, N - 1, rail=RAIL - FOOT, col=False, post_shape='chamfer')
    b.col_box((-X1 - 0.1, 0, -Z1 - 0.1), (X1 + 0.1, PLATE, ZW + 0.1))

    # Frente (para o alpendre): janela de bambu, porta de correr de shoji e o vão da estante
    front = bays['front']
    earth_bay(b, *front[0], window='bamboo')
    open_bay(b, *front[1], 'shoji')
    earth_bay(b, *front[2])
    for i, (a, c) in enumerate(bays['right']):
        earth_bay(b, a, c, window='round' if i == 0 else None)
    for a, c in bays['left']:
        earth_bay(b, a, c)
    for i, (a, c) in enumerate(bays['back']):
        if i == 0:
            open_bay(b, a, c, 'door')   # porta de serviço, de tábuas, com o alpendrezinho de tábuas
            awning(b, a, c)
        else:
            earth_bay(b, a, c, window='panel' if i == 2 else None)
    # Soleira de pedra na porta de trás
    (ax, _), (cx, _) = bays['back'][0]
    b.box(S.GRANITE, (min(ax, cx) + 0.2, 0, -Z1 - 0.5), (max(ax, cx) - 0.2, 0.1, -Z1 - 0.12), faces='xXzY')


def porch(b):
    """O vão da frente: chão de terra batida, quatro pilares roliços sobre pedras e as vigas do topo."""
    # Chão de terra batida do alpendre até depois dos bancos da frente (3 cm: sem colisão)
    b.box(S.EARTH, (-X1 - 0.3, 0, ZW + 0.12), (X1 + 0.3, 0.03, Z1 + 2.0), faces='xXYZ')
    s, h = S.POST / 2, S.BEAM / 2
    for i in range(N + 1):
        x = -X1 + i * K
        AD.stone_base(b, x, Z1, 0.0, 0.12, 0.19, 0.14, n=8)
        b.post(x, Z1, 0.08, PLATE, shape='round')
        with b.details():   # anel de bronze no pé e cabeça do pilar
            AD.lathe(b, S.BRONZE, x, Z1, [(0.098, 0.1), (0.1, 0.14), (0.094, 0.17)], n=10, caps='Y')
    # Viga da frente (vista por fora e por dentro), com as pontas saindo dos pilares do canto (kibana)
    # e vigas laterais, da parte fechada aos pilares
    b.box(S.DARK, (-X1 - s, PLATE - TOP_BEAM, Z1 - h), (X1 + s, PLATE, Z1 + h), along='x', faces='zZy')
    for sign in (-1, 1):
        x0, x1 = sorted((sign * (X1 + s), sign * (X1 + 0.34)))
        b.box(S.DARK, (x0, PLATE - TOP_BEAM + 0.03, Z1 - h + 0.01), (x1, PLATE - 0.01, Z1 + h - 0.01), along='x',
              faces=('X' if sign > 0 else 'x') + 'zZyY')
        b.box(S.DARK, (sign * X1 - h, PLATE - TOP_BEAM, ZW + s), (sign * X1 + h, PLATE, Z1 - s), along='z', faces='xXy')


def roof_and_ceiling(b):
    """Telhado de lascas; por baixo, no alpendre, o forro, os caibros e o fecho da parede e das empenas."""
    roof = b.roof((-X1, -Z1, X1, Z1), PLATE, ROOF, axis='x', gable_mat=S.EARTH, detail=True)
    ez = roof['half'][1]
    th, sag = ROOF['thickness'], ROOF['sag']
    rise = math.tan(ROOF['pitch']) * ez

    def under(z):
        """Altura da face de baixo das lascas em z (a mesma curva de roof())."""
        t = 1 - abs(z) / ez
        return roof['eave_y'] + rise * ((1 - sag) * t + sag * t * t) - th

    assert abs(under(Z1) - PLATE) < 1e-6
    zm = (ZW + Z1) / 2   # roof() quebra a curva de meio em meio vão: o forro acompanha as mesmas fiadas
    ym, yw = under(zm), under(ZW)
    # Forro do alpendre: a face de baixo das lascas (o kit só fecha os beirais)
    for (za, ya), (zb, yb) in (((Z1, PLATE), (zm, ym)), ((zm, ym), (ZW, yw))):
        b.quad(S.WOOD, [(-X1, ya, za), (X1, ya, za), (X1, yb, zb), (-X1, yb, zb)], out=(0, -1, 0))
    # Parede de tábuas acima da viga da parte fechada, até o forro
    b.quad(S.WOOD, [(-X1, PLATE, ZW), (X1, PLATE, ZW), (X1, yw, ZW), (-X1, yw, ZW)], out=(0, 0, 1))
    # Empena vista por dentro do alpendre (o kit só desenha a face de fora)
    for sign in (-1, 1):
        x = sign * (X1 - S.BEAM / 2)
        b.quad(S.EARTH, [(x, PLATE, Z1), (x, PLATE, ZW), (x, ym, zm)], out=(-sign, 0, 0))
        b.quad(S.EARTH, [(x, PLATE, ZW), (x, yw, ZW), (x, ym, zm)], out=(-sign, 0, 0))

    # Caibros do alpendre: continuam os do beiral (o kit desenha do beiral até a viga da frente, com o
    # mesmo espaçamento) da viga até a parede da parte fechada
    h0 = roof['half'][0]
    n_r = int(2 * h0 / S.RAFTER[2])
    with b.details():
        for k in range(n_r + 1):
            x = -h0 + 0.12 + k * (2 * h0 - 0.24) / n_r
            if abs(x) < X1 - 0.15:
                rafter(b, x, [(PLATE, Z1), (ym, zm), (yw, ZW)])

    # Empenas: pendural e tirante escuros sobre o barro, e uma treliça de ventilação no alto
    peak = under(0.0)
    for sign in (-1, 1):
        x0, x1 = sorted((sign * X1, sign * (X1 + 0.05)))
        out = 'X' if sign > 0 else 'x'
        b.box(S.DARK, (x0, PLATE, -0.08), (x1, peak - 0.05, 0.08), faces=out + 'zZ')
        yt = PLATE + 0.85
        half = (peak - yt) / (peak - PLATE) * Z1 - 0.12
        b.box(S.DARK, (x0, yt - 0.07, -half), (x1, yt + 0.07, half), along='z', faces=out + 'yY')
        # Respiro de ripas dos dois lados do pendural, entre o tirante e a cumeeira
        xv = sign * (X1 + 0.03)
        for zs in (-1, 1):
            za, zb = sorted((zs * 0.2, zs * 0.62))
            b.quad(S.PANELS, [(xv, yt + 0.2, za), (xv, yt + 0.2, zb), (xv, yt + 0.52, zb), (xv, yt + 0.52, za)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], (sign, 0, 0), rect=S.PANEL['lattice'])
            x2 = sorted((sign * X1, sign * (X1 + 0.07)))
            b.box(S.DARK, (x2[0], yt + 0.15, za - 0.05), (x2[1], yt + 0.2, zb + 0.05), along='z', faces=out + 'zZY')
    return roof


# =================== mobília da frente ===================
def cloth_drape(b, x0, x1, z, y_top, drop, out_sign, folds=4):
    """Pano caído na beira do banco, com pregas: a barra embaixo ondula para fora e para dentro."""
    cols = folds * 4
    P, UV = [], []
    for row, (y, wave) in enumerate(((y_top, 0.0), (y_top - drop * 0.5, 0.012), (y_top - drop, 0.022))):
        line, uvs = [], []
        for k in range(cols + 1):
            x = x0 + (x1 - x0) * k / cols
            dz = out_sign * (0.012 + wave * (1 + math.sin(2 * math.pi * folds * k / cols)))
            line.append(Vector((x, y, z + dz)))
            uvs.append(((x - x0) / T, (y_top - y) / T))
        P.append(line)
        UV.append(uvs)
    AD.grid(b, S.LACQUER, P, UV, inside=(0.5 * (x0 + x1), y_top - drop * 0.5, z - out_sign))


def shogi(b, rect, cloth=False, tray=False):
    """
    Banco-plataforma (shogi) de 1,8 x 0,6 m, com 0,4 m de altura: tampo de tábuas com testeira,
    quatro pés com travessas embaixo. `cloth`: o pano vermelho (hi-mōsen) por cima, caindo em pregas
    na frente e atrás. `tray`: a bandeja de chá com duas xícaras.
    """
    x0, z0, x1, z1 = rect
    b.box(S.WOOD, (x0, BENCH_H - 0.05, z0), (x1, BENCH_H, z1), along='x', faces='xXzZY')
    # Testeira escura sob o tampo e os pés
    b.box(S.DARK, (x0 + 0.06, BENCH_H - 0.13, z0 + 0.03), (x1 - 0.06, BENCH_H - 0.05, z1 - 0.03), along='x', faces='xXzZy')
    for x in (x0 + 0.12, x1 - 0.12):
        for z in (z0 + 0.08, z1 - 0.08):
            b.box(S.DARK, (x - 0.035, 0, z - 0.035), (x + 0.035, BENCH_H - 0.13, z + 0.035), faces='xXzZ')
    with b.details():   # travessas baixas entre os pés
        for z in (z0 + 0.08, z1 - 0.08):
            b.box(S.DARK, (x0 + 0.155, 0.1, z - 0.02), (x1 - 0.155, 0.15, z + 0.02), along='x', faces='zZyY')
        for x in (x0 + 0.12, x1 - 0.12):
            b.box(S.DARK, (x - 0.02, 0.17, z0 + 0.115), (x + 0.02, 0.21, z1 - 0.115), along='z', faces='xXyY')
    y = BENCH_H
    if cloth:
        e, y = 0.012, BENCH_H + 0.012
        xa, xb = x0 + 0.2, x1 - 0.2
        b.quad(S.LACQUER, [(xa, y, z0 - e), (xb, y, z0 - e), (xb, y, z1 + e), (xa, y, z1 + e)], out=(0, 1, 0))
        cloth_drape(b, xa, xb, z1, y, 0.24, 1)
        cloth_drape(b, xa, xb, z0, y, 0.24, -1)
        for x, sign in ((xa, -1), (xb, 1)):   # a beirada do pano dos lados
            b.quad(S.LACQUER, [(x, y, z0 - e), (x, y, z1 + e), (x, y - 0.012, z1 + e), (x, y - 0.012, z0 - e)],
                   out=(sign, 0, 0))
    if tray:
        tx, tz = x1 - 0.5, (z0 + z1) / 2
        with b.details():
            b.box(S.DARK, (tx - 0.17, y, tz - 0.12), (tx + 0.17, y + 0.025, tz + 0.12), along='x', faces='xXzZY')
            for cx, cz in ((tx - 0.07, tz + 0.03), (tx + 0.08, tz - 0.03)):
                AD.lathe(b, S.PLASTER, cx, cz, [(0.025, y + 0.025), (0.042, y + 0.06), (0.045, y + 0.09)], n=8, caps='Y')
            # dango no prato: três bolinhos num espeto
            AD.lathe(b, S.PLASTER, tx - 0.5, tz, [(0.08, y), (0.09, y + 0.015)], n=8, caps='Y')
            for k in range(3):
                AD.lathe(b, S.EARTH, tx - 0.5 - 0.05 + k * 0.05, tz,
                         [(0.0, y + 0.02), (0.025, y + 0.03), (0.025, y + 0.05), (0.0, y + 0.06)], n=6)
    b.col_box((x0, 0, z0), (x1, BENCH_H, z1))


def wagasa(b, x, z):
    """
    Guarda-sol de papel (nodate-gasa) aberto: cone baixo de papel vermelho com o anel branco, cabeça
    escura, as varetas por baixo seguindo o papel e as escoras até o corredor no cabo. O cabo sai do
    banco, dentro da colisão dele; a aba fica acima de 2,2 m.
    """
    n = 16
    radii = [UMB_R, UMB_R * 0.8, UMB_R * 0.6, UMB_R * 0.44, UMB_R * 0.32, UMB_R * 0.16, 0.05]

    def height(r):
        return UMB_RIM + (UMB_TOP - UMB_RIM) * (1 - r / UMB_R) ** 0.8

    def ring(r, dy=0.0):
        return [Vector((x + r * math.sin(2 * math.pi * j / n), height(r) + dy, z + r * math.cos(2 * math.pi * j / n)))
                for j in range(n)]

    def sheet(mat, rs, dy, inside):
        P = [ring(r, dy) for r in rs]
        UV, dist = [], 0.0
        for i, r in enumerate(rs):
            if i:
                dist += math.hypot(rs[i - 1] - r, height(rs[i - 1]) - height(r))
            circ = 2 * math.pi * r / n / T
            UV.append([(j * circ, dist / T) for j in range(n + 1)])
        AD.grid(b, mat, P, UV, smooth=True, closed=True, inside=inside)

    below, above = (x, UMB_RIM - 4.0, z), (x, UMB_TOP + 4.0, z)
    # Por cima: vermelho, anel branco (janome) e vermelho de novo até a cabeça
    sheet(S.LACQUER, radii[:4], 0.0, below)
    sheet(S.PAPER, radii[3:5], 0.0, below)
    sheet(S.LACQUER, radii[4:], 0.0, below)
    # Por baixo, o avesso do papel e a borda
    sheet(S.LACQUER, radii, -0.01, above)
    outer, lower = ring(UMB_R), ring(UMB_R, -0.01)
    for j in range(n):
        k = (j + 1) % n
        mid = (outer[j] + outer[k]) / 2
        b.quad(S.LACQUER, [outer[j], outer[k], lower[k], lower[j]], out=(mid.x - x, 0, mid.z - z))
    # Cabo e cabeça
    AD.column(b, S.BAMBOO, x, z, 0.0, UMB_TOP + 0.03, 0.017, n=6)
    AD.lathe(b, S.DARK, x, z, [(0.06, UMB_TOP - 0.03), (0.065, UMB_TOP + 0.02), (0.035, UMB_TOP + 0.06), (0.0, UMB_TOP + 0.1)],
             n=8)
    with b.details():
        runner_y = UMB_RIM - 0.04
        AD.lathe(b, S.DARK, x, z, [(0.03, runner_y - 0.04), (0.04, runner_y), (0.03, runner_y + 0.05)], n=8, caps='yY')
        for j in range(n):
            a = 2 * math.pi * j / n
            d = Vector((math.sin(a), 0, math.cos(a)))
            pts = [Vector((x, 0, z)) + d * r + UP * (height(r) - 0.018) for r in (UMB_R - 0.01, UMB_R * 0.6, UMB_R * 0.3, 0.06)]
            AD.rope(b, S.BAMBOO, pts, 0.007, n=3)
            foot = Vector((x, runner_y, z)) + d * 0.035
            AD.rope(b, S.BAMBOO, [foot, Vector((x, 0, z)) + d * (UMB_R * 0.5) + UP * (height(UMB_R * 0.5) - 0.02)], 0.006, n=3)


def nobori(b, x, z):
    """
    Bandeira (nobori) de pano índigo com a faixa branca em cima, presa por alças a um mastro de bambu
    e esticada por uma vara no alto. O mastro sai do banco; o pano começa a 2,35 m e vai para +x.
    """
    y0, y1 = FLAG_Y
    top = y1 + 0.3
    AD.column(b, S.BAMBOO, x, z, 0.0, top, 0.024, 0.018, n=6)
    AD.lathe(b, S.DARK, x, z, [(0.026, top), (0.03, top + 0.03), (0.0, top + 0.07)], n=6)
    xa, xb = x + 0.03, x + 0.03 + FLAG_W
    band = y1 - 0.2

    def flag(mat, ya, yb):
        cols = 6
        rows = [ya, yb]
        for side in (1, -1):
            P, UV = [], []
            for y in rows:
                line, uvs = [], []
                for k in range(cols + 1):
                    t = k / cols
                    xx = xa + (xb - xa) * t
                    sway = 0.04 * math.sin(math.pi * 1.5 * t) * t + 0.03 * t * (y1 - y) / (y1 - y0)
                    line.append(Vector((xx, y, z + sway + side * 0.004)))
                    uvs.append(((xx - xa) / T * 2, (y - y0) / T * 2))
                P.append(line)
                UV.append(uvs)
            AD.grid(b, mat, P, UV, inside=(x + 0.3, (ya + yb) / 2, z - side))

    flag(S.CLOTH, y0, band)
    flag(S.PAPER, band, y1)
    # Vara de cima (yokobō), que segura a ponta do pano
    AD.rope(b, S.BAMBOO, [(x, y1 + 0.03, z), (xb + 0.05, y1 + 0.03, z)], 0.012, n=5, caps=True)
    with b.details():   # alças de pano em volta do mastro
        for k in range(6):
            y = y0 + 0.08 + (band - y0 - 0.16) * k / 5
            AD.lathe(b, S.PAPER, x, z, [(0.034, y - 0.035), (0.034, y + 0.035)], n=6)


def stove_and_barrel(b):
    """Fogareiro de barro com a chaleira de bronze sobre a base de pedra, e o barril d'água ao lado."""
    x0, z0, x1, z1 = STOVE
    b.box(S.STONE, (x0, 0, z0), (x1, STOVE_H, z1), faces='xXzZY')
    x, z = (x0 + x1) / 2, (z0 + z1) / 2
    y = STOVE_H
    lathe(b, S.EARTH, x, z, [(0.23, y), (0.29, y + 0.1), (0.29, y + 0.26)], sides=6, top=S.DARK, phase=0)
    # Boca do fogo, virada para a frente, com a brasa acesa
    zf = z + 0.29 * math.cos(math.pi / 6)
    b.box(S.DARK, (x - 0.1, y + 0.1, zf), (x + 0.1, y + 0.21, zf + 0.006), faces='Z')
    b.box(S.LACQUER, (x - 0.07, y + 0.11, zf), (x + 0.07, y + 0.17, zf + 0.012), faces='Z')
    # Chaleira: corpo bojudo, tampa com pegador, bico e alça
    y += 0.26
    with b.details():
        AD.lathe(b, S.BRONZE, x, z, [(0.11, y), (0.17, y + 0.04), (0.185, y + 0.1), (0.15, y + 0.17), (0.08, y + 0.21)],
                 n=10, caps='Y')
        AD.lathe(b, S.BRONZE, x, z, [(0.03, y + 0.21), (0.03, y + 0.235), (0.0, y + 0.26)], n=6)
        b.beam(S.BRONZE, (x - 0.15, y + 0.12, z), (x - 0.28, y + 0.2, z), 0.04, 0.04)
        AD.rope(b, S.BRONZE, [(x, y + 0.17, z - 0.14), (x, y + 0.3, z - 0.1), (x, y + 0.34, z), (x, y + 0.3, z + 0.1),
                              (x, y + 0.17, z + 0.14)], 0.012, n=5)

    # Barril de aduelas com aros de bambu, tampa e a concha de bambu em cima
    bx, bz = BARREL
    body = [(0.24, 0.0), (0.285, 0.36), (0.25, 0.72)]
    lathe(b, S.WOOD, bx, bz, body, sides=8, top=S.WOOD)
    for ya, ra, rb in ((0.1, 0.2525, 0.26), (0.56, 0.2678, 0.262)):
        lathe(b, S.BAMBOO, bx, bz, [(ra + 0.012, ya), (rb + 0.012, ya + 0.06)], sides=8, around=True)
    with b.details():
        b.beam(S.BAMBOO, (bx - 0.3, 0.745, bz + 0.2), (bx + 0.02, 0.745, bz - 0.02), 0.025, 0.025, bottom=False)
        AD.lathe(b, S.BAMBOO, bx + 0.03, bz - 0.05, [(0.05, 0.72), (0.055, 0.8)], n=6, caps='Y')
    # Um bloco só para os dois (ficam encostados)
    b.col_box((x0, 0, z0), (bx + 0.27, 0.75, z1))


def shelf(b):
    """Estante de três prateleiras encostada na parede, com potes, caixas e tigelas."""
    x0, z0, x1, z1 = SHELF
    for x in (x0, x1 - 0.04):
        b.box(S.DARK, (x, 0, z0), (x + 0.04, SHELF_H, z1), faces='xXZY')
    levels = (0.5, 1.0, SHELF_H - 0.04)
    for y in levels:
        b.box(S.WOOD, (x0 + 0.04, y - 0.04, z0), (x1 - 0.04, y, z1), along='x', faces='YZy' if y > 0.9 else 'YZ')
    zc = (z0 + z1) / 2 + 0.02

    def jar(mat, x, y, r, h):
        AD.lathe(b, mat, x, zc, [(r * 0.6, y), (r, y + h * 0.45), (r * 0.8, y + h * 0.8), (r * 0.45, y + h * 0.9),
                                 (r * 0.5, y + h)], n=8, caps='Y')

    def crate(mat, x, y, w, h, d=0.2):
        b.box(mat, (x - w / 2, y, zc - d / 2), (x + w / 2, y + h, zc + d / 2), along='x', faces='xXzZY')

    with b.details():
        jar(S.EARTH, x0 + 0.26, levels[0], 0.14, 0.34)
        jar(S.GRANITE, x0 + 0.62, levels[0], 0.12, 0.28)
        crate(S.WOOD, x1 - 0.32, levels[0], 0.36, 0.24)
        jar(S.BRONZE, x1 - 0.26, levels[1], 0.11, 0.26)
        crate(S.LACQUER, x0 + 0.28, levels[1], 0.26, 0.13)
        for k in range(4):   # pilha de tigelas
            AD.lathe(b, S.PLASTER, x0 + 0.68, zc, [(0.04, levels[1] + k * 0.03), (0.07, levels[1] + k * 0.03 + 0.03)],
                     n=8, caps='Y')
        crate(S.WOOD, x0 + 0.5, levels[2], 0.3, 0.16)
    b.col_box((x0, 0, z0), (x1, SHELF_H, z1))


def noren(b):
    """Noren índigo de quatro panos, com fendas, numa vara de bambu presa aos pilares do vão do meio."""
    y0, y1 = NOREN_Y
    zp = Z1 + 0.17
    half = K / 2
    AD.rope(b, S.BAMBOO, [(-half - 0.24, y1 + 0.01, zp), (half + 0.24, y1 + 0.01, zp)], 0.024, n=6, caps=True)
    for sign in (-1, 1):  # ganchos de madeira nos pilares
        x = sign * half
        b.box(S.DARK, (x - 0.025, y1 - 0.06, Z1 + S.POST / 2), (x + 0.025, y1 - 0.012, zp + 0.05), along='z', faces='xXyZ')
    # Faixa inteira em cima e quatro panos soltos embaixo, cada um um pouco torto (dois lados)
    w, split = 2 * half - 0.12, y1 - 0.16
    xa = -w / 2

    def cloth(pts):
        b.quad(S.CLOTH, pts, out=(0, 0, 1))
        b.quad(S.CLOTH, [(px, py, pz - 0.008) for px, py, pz in pts], out=(0, 0, -1))

    cloth([(xa, split, zp), (xa + w, split, zp), (xa + w, y1, zp), (xa, y1, zp)])
    n, gap = 4, 0.025
    pw = (w - gap * (n - 1)) / n
    for i, sway in enumerate((0.03, -0.02, 0.025, -0.035)):
        xl = xa + i * (pw + gap)
        cloth([(xl, y0, zp + sway), (xl + pw, y0, zp + sway * 0.4), (xl + pw, split, zp), (xl, split, zp)])
    # Brasão branco no meio da faixa de cima (disco de papel dos dois lados)
    with b.details():
        cy = (split + y1) / 2
        AD.extrude(b, S.PAPER, [(0.055 * math.cos(2 * math.pi * k / 10), 0.055 * math.sin(2 * math.pi * k / 10))
                                for k in range(10)], (0, cy, zp - 0.004), (1, 0, 0), (0, 1, 0), 0.016)


def signboard(b):
    """
    Placa vertical (kanban) presa na frente do pilar do canto esquerdo: tábua clara com moldura
    escura, quatro letras pintadas e um telhadinho em cima. Sai 4 cm da colisão do pilar.
    """
    x, zf = -X1, Z1 + S.POST / 2
    y0, y1, w = 1.05, 2.1, 0.15
    b.box(S.DARK, (x - w - 0.03, y0 - 0.03, zf), (x + w + 0.03, y1 + 0.03, zf + 0.03), faces='xXyYZ')
    b.box(S.WOOD, (x - w, y0, zf + 0.03), (x + w, y1, zf + 0.04), faces='Z')
    # Telhadinho de duas águas sobre a placa
    yr, e = y1 + 0.13, w + 0.08
    for sx in (1, -1):
        b.quad(S.DARK, [(x, yr, zf - 0.01), (x, yr, zf + 0.1), (x + sx * e, y1 + 0.02, zf + 0.1), (x + sx * e, y1 + 0.02, zf - 0.01)],
               out=(sx, 1, 0))
    b.quad(S.DARK, [(x - e, y1 + 0.02, zf + 0.1), (x + e, y1 + 0.02, zf + 0.1), (x, yr, zf + 0.1)], out=(0, 0, 1))
    with b.details():   # quatro letras pintadas, de cima para baixo
        for k in range(4):
            yc = y1 - 0.15 - k * 0.24
            b.box(S.DARK, (x - 0.07, yc - 0.03, zf + 0.04), (x + 0.07, yc - 0.01, zf + 0.046), faces='Z')
            b.box(S.DARK, (x - 0.012, yc - 0.09, zf + 0.04), (x + 0.012, yc + 0.07, zf + 0.046), faces='Z')
            b.box(S.DARK, (x - 0.06 + 0.03 * (k % 2), yc - 0.08, zf + 0.04), (x - 0.03 + 0.03 * (k % 2), yc - 0.05, zf + 0.046),
                  faces='Z')


def lantern(b):
    """Lanterna de papel alta (andon), num poste roliço ao lado da entrada, com um telhadinho de tábuas."""
    x, z = LANTERN
    b.post(x, z, 0, 1.82, size=0.1, shape='round', col=False)
    # Colisão: uma caixa só, do chão até a pirâmide do telhadinho (onde ela tem a largura da
    # lanterna), em vez de só o poste: em cima do banco, a cabeça da Nagi fica na altura da
    # lanterna (1,86 a 2,26 m) e entrava nela; pulando ao lado, o corpo atravessava.
    b.col_box((x - 0.15, 0, z - 0.15), (x + 0.15, 2.36, z + 0.15))
    AD.stone_base(b, x, z, 0.0, 0.1, 0.13, 0.09, n=8)
    b.box(S.DARK, (x - 0.2, 1.82, z - 0.2), (x + 0.2, 1.86, z + 0.2), along='x')
    r, ya, yb = 0.15, 1.86, 2.26
    corners = [(x - r, z + r), (x + r, z + r), (x + r, z - r), (x - r, z - r)]
    outs = [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)]
    for (p, q), out in zip(zip(corners, corners[1:] + corners[:1]), outs):
        b.quad(S.PANELS, [(p[0], ya, p[1]), (q[0], ya, q[1]), (q[0], yb, q[1]), (p[0], yb, p[1])],
               [(0, 0), (1, 0), (1, 1), (0, 1)], out, rect=S.PANEL['shoji'])
    with b.details():   # cantoneiras escuras da lanterna
        for cx_, cz_ in corners:
            b.box(S.DARK, (cx_ - 0.02, ya, cz_ - 0.02), (cx_ + 0.02, yb, cz_ + 0.02), faces='xXzZ')
    e, top = 0.3, (x, yb + 0.2, z)
    eave = [(x - e, yb, z + e), (x + e, yb, z + e), (x + e, yb, z - e), (x - e, yb, z - e)]
    for (p, q), out in zip(zip(eave, eave[1:] + eave[:1]), outs):
        b.quad(S.WOOD, [p, q, top], out=(out[0], 0.6, out[2]))
    b.quad(S.DARK, eave, out=(0, -1, 0))
    AD.lathe(b, S.DARK, x, z, [(0.04, yb + 0.17), (0.05, yb + 0.22), (0.0, yb + 0.28)], n=6)


def build():
    b = Building('teahouse')
    closed_part(b)
    porch(b)
    roof = roof_and_ceiling(b)
    shogi(b, BENCH_IN)
    shogi(b, BENCH_LEFT, cloth=True)
    shogi(b, BENCH_RIGHT, cloth=True, tray=True)
    stove_and_barrel(b)
    shelf(b)
    noren(b)
    signboard(b)
    for sign in (-1, 1):
        rolled_blind(b, sign)
    lantern(b)
    wagasa(b, *UMBRELLA)
    nobori(b, *NOBORI)
    with b.details():   # lanternas de papel penduradas do forro do beiral, entre os caibros, perto dos cantos
        for sx in (-1, 1):
            AD.paper_lantern(b, sx * (X1 - 0.45), LAMP_TOP, Z1 + 0.2, r=0.14, h=0.34, cord=0.1, n=8)

    # Conferência das medidas de jogo (a Nagi entra andando no alpendre e alcança o beiral do chão)
    clear = roof['lip_y'] - FASCIA
    assert S.EAVE_GRAB[0] <= roof['lip_y'] <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {roof["lip_y"]:.2f}'
    assert clear >= S.OPENING_MIN[1], f'altura livre sob a laje do telhado: {clear:.2f} m'
    assert K - S.POST >= S.OPENING_MIN[0]
    assert clear - BENCH_H >= 1.85, 'não cabe em pé em cima do banco, debaixo do beiral'
    lantern_low = LAMP_TOP - 0.1 - 0.06 - 0.34 - 0.05
    assert lantern_low >= 2.2 - 1e-6, f'lanterna do alpendre baixa demais: {lantern_low:.2f}'
    assert UMB_RIM >= 2.2 and FLAG_Y[0] >= 2.2
    print(f'TEAHOUSE passagem: vao_entre_pilares={K - S.POST:.2f} altura_livre_viga={PLATE - TOP_BEAM:.2f} '
          f'altura_livre_colisao={clear:.2f} noren={NOREN_Y[0]:.2f}-{NOREN_Y[1]:.2f} m '
          f'lanternas>={lantern_low:.2f} guarda-sol>={UMB_RIM:.2f} bandeira>={FLAG_Y[0]:.2f} m')
    return b


CLOSE = [
    ('porch', dict(az=20, el=8, center=(0.0, 1.7, Z1 + 0.6), size=6.4)),
    ('benches', dict(az=-30, el=14, center=(-1.6, 1.5, 4.2), size=4.2)),
    ('window', dict(az=70, el=6, center=(X1, 1.7, ZW - K / 2), size=2.6)),
    ('eave', dict(az=25, el=-14, center=(1.6, 2.5, 3.0), size=3.4)),
    ('sign', dict(az=15, el=2, center=(-X1, 1.6, Z1), size=2.0)),
    ('umbrella', dict(az=-20, el=-12, center=(-2.08, 2.3, 4.45), size=2.4)),
    ('back', dict(az=200, center=(1.6, 1.8, -Z1), size=3.4, el=-4)),
]
finish(build(), budget=8000, closeups=CLOSE)
