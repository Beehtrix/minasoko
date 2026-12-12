"""
Salão de treino (dojo): onde os guerreiros da vila treinam. Largo, baixo e sóbrio: estrutura de
madeira escura, reboco branco, um telhado grande de telha em irimoya com a cumeeira bem marcada e,
na frente, uma varanda de um vão de fundo debaixo do próprio telhado, com escada central de pedra.

São três peças no mesmo .glb, cada uma com a própria origem:
  dojo           o salão (planta de 6 x 4 vãos: 3 de corpo fechado + 1 de varanda na frente)
  training-post  poste de treino (makiwara) fincado no chão, com corda de palha e pedras na base
  weapon-rack    cavalete com armas de madeira (naginata, lança, bastão e espadas)

Kit 2 (detalhado): telhado de telha modelada (fiadas redondas, discos do beiral, cumeeira em camadas
com telhas de demônio, gegyo nas empenas, caibros em duas camadas) e lanternas de papel nas pontas da
frente do beiral; pilares redondos, os da varanda com anel no pé e as pontas das vigas (kibana)
recortadas; portas de correr de shoji com a grade (kumiko), o rodapé e a moldura modelados; janelas
altas com moldura e grade de ripas; rodapé de tábuas com mata-juntas; placa grande (gaku) com
moldura sobre a entrada e a tabuleta do dojo no pilar, com telhadinho; letras inventadas em traços
de pincel (não são ideogramas reais, nem brasão de ninguém); tambor (taiko) de barril com as
tachas e as argolas, num berço; espadas de madeira curvas na parede; quadro de nomes dos alunos.
Poste de treino redondo, com a corda de palha enrolada em espiral, amarras e topo arredondado.
Cavalete chanfrado, com travessa de cima de pontas levantadas, ganchos recortados, naginata e lança
de madeira com as pontas modeladas, bastão e espadas de madeira encostadas atrás.
A colisão é a mesma da versão anterior (mesmas chamadas, mesmos números), mais um prisma raso ao
longo da cumeeira de telha, que é bem mais alta que a colisão do kit.

Jogo: a Nagi não entra no salão. Sobe a escada andando, anda pela varanda inteira (as duas pontas
são fechadas por um pano de parede; no canto direito fica o tambor) e, do chão, pendura na aba do
beiral (2,90 m) por qualquer lado e sobe até a cumeeira; pelas laterais ela para no pé da empena e
contorna pela água da frente ou dos fundos. O poste e o cavalete seguram quem anda; pulando contra
eles ela passa por cima, como na cerca (nenhum dos dois é borda de pendurar).

Rodar:  blender -b -P tools/blender/build-dojo.py   (ou: npm run assets:build -- dojo)
Gera:   assets-src/dojo.blend, frontend/public/assets/models/dojo.glb, docs/previews/dojo.png
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))

# ---------- salão ----------
NX = 6                             # vãos de frente
X1 = NX * K / 2                    # meia largura
ZB, ZW, ZF = -2 * K, K, 2 * K      # fundos, fachada (recuada um vão) e linha dos pilares da varanda
FLOOR = 0.5                        # piso e varanda
PLATE = 2.95                       # topo das paredes (a aba de colisão do beiral fica a ~2,9 m do chão)
RAIL = FLOOR + 2.0                 # travessa acima dos shoji
SKIRT = FLOOR + 0.85               # topo do rodapé de tábuas
DECK_Z = ZF + 0.3                  # borda da frente da varanda
OVER = 1.0                         # beiral além da linha dos pilares
HIP = 0.5                          # irimoya: quatro águas até a metade da subida
PITCH = math.radians(29)
STAIR = 3.3                        # largura da escada (cabe entre os dois pilares do meio)
VPOST = 0.18                       # lado dos pilares da varanda
SILL_TOP = FLOOR + S.BEAM          # topo da soleira do frame
RAIL_LOW = RAIL - S.BEAM / 2       # face de baixo da travessa

BUDGET = {'dojo': 8000, 'training-post': 3000, 'weapon-rack': 3000}


# =================== ajudantes: peças num referencial girado ===================
def orient(a, c, out):
    """Origem e direção U de um pano de `a` a `c` (pontos de planta) com N = U x cima olhando para `out`."""
    a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
    U = (c3 - a3).normalized()
    if U.cross(UP).dot(Vector(out)) < 0:
        a3, c3 = c3, a3
        U = -U
    return a3, U, (c3 - a3).length


def obox(b, mat, o, U, V, lo, hi, faces='xXyYzZ'):
    """
    Caixa num referencial girado: ponto = o + U*u + V*v + N*n, N = U x V, com (u, v, n) de `lo` a
    `hi`. `faces` como em Building.box, com x = u, y = v e z = n.
    """
    o, U, V = Vector(o), Vector(U).normalized(), Vector(V).normalized()
    N = U.cross(V).normalized()

    def P(u, v, n):
        return o + U * u + V * v + N * n

    (u0, v0, n0), (u1, v1, n1) = lo, hi
    sides = {
        'x': ([P(u0, v0, n0), P(u0, v1, n0), P(u0, v1, n1), P(u0, v0, n1)], -U),
        'X': ([P(u1, v0, n0), P(u1, v1, n0), P(u1, v1, n1), P(u1, v0, n1)], U),
        'y': ([P(u0, v0, n0), P(u1, v0, n0), P(u1, v0, n1), P(u0, v0, n1)], -V),
        'Y': ([P(u0, v1, n0), P(u1, v1, n0), P(u1, v1, n1), P(u0, v1, n1)], V),
        'z': ([P(u0, v0, n0), P(u1, v0, n0), P(u1, v1, n0), P(u0, v1, n0)], -N),
        'Z': ([P(u0, v0, n1), P(u1, v0, n1), P(u1, v1, n1), P(u0, v1, n1)], N),
    }
    for f in faces:
        pts, out = sides[f]
        b.quad(mat, pts, out=out)


def stroke(b, mat, o, U, V, p, q, w, taper=0.7, lift=0.004):
    """Traço de pincel de `p` a `q` (coordenadas u, v no plano), largo `w` no começo e `w*taper` no fim."""
    o, U, V = Vector(o), Vector(U).normalized(), Vector(V).normalized()
    N = U.cross(V).normalized()
    p, q = Vector((p[0], p[1])), Vector((q[0], q[1]))
    d = (q - p)
    if d.length < 1e-5:
        return
    s = Vector((-d.y, d.x)).normalized()
    pts2 = [p - s * w / 2, q - s * w * taper / 2, q + s * w * taper / 2, p + s * w / 2]
    b.quad(mat, [o + U * x + V * y + N * lift for x, y in pts2], out=N)


def glyph(b, mat, o, U, V, cu, cv, size, seed, lift=0.004):
    """
    Uma letra inventada de traços de pincel dentro do quadrado de lado `size` com canto (cu, cv).
    Parece escrita, mas não é um ideograma real (sorteio fixo pela `seed`).
    """
    rng = random.Random(seed)
    w = 0.11
    strokes = []
    if rng.random() < 0.5:   # radical estreito à esquerda e corpo à direita
        strokes.append(((0.1, 0.92), (0.26, 0.8), w * 0.8, 0.5))
        strokes.append(((0.22, 0.74), (0.2, 0.1), w, 0.6))
        if rng.random() < 0.6:
            strokes.append(((0.06, 0.34), (0.3, 0.46), w * 0.7, 0.4))
        x0 = 0.42
    else:                    # tampa em cima e corpo embaixo
        strokes.append(((0.5, 0.97), (0.55, 0.86), w, 0.5))
        strokes.append(((0.1, 0.8), (0.9, 0.82), w * 0.9, 0.7))
        x0 = 0.15
    rows = sorted(rng.sample([0.18, 0.38, 0.58, 0.72], rng.randint(2, 3)))
    for y in rows:
        a = x0 + rng.uniform(0.0, 0.12)
        strokes.append(((a, y), (rng.uniform(0.78, 0.92), y + rng.uniform(0.0, 0.04)), w * 0.85, 0.75))
    xs = rng.sample([x0 + 0.06, (x0 + 0.9) / 2, 0.84], rng.randint(1, 2))
    for x in xs:
        strokes.append(((x, rng.uniform(0.7, 0.8)), (x + rng.uniform(-0.03, 0.02), rng.uniform(0.08, 0.22)), w, 0.55))
    strokes.append(((x0 + 0.1, 0.5), (x0 + 0.22, 0.42), w * 0.8, 0.5))   # ponto no corpo
    if rng.random() < 0.6:   # varrida para a esquerda e para a direita
        m = (x0 + 0.9) / 2
        strokes.append(((m, 0.42), (x0 - 0.04, 0.04), w * 0.9, 0.3))
        strokes.append(((m + 0.02, 0.36), (0.95, 0.04), w * 0.9, 0.35))
    else:
        strokes.append(((x0 + 0.2, 0.3), (x0 + 0.28, 0.2), w * 0.9, 0.6))
    for (pu, pv), (qu, qv), sw, tp in strokes:
        stroke(b, mat, o, U, V, (cu + pu * size, cv + pv * size), (cu + qu * size, cv + qv * size), sw * size, tp, lift)


def disc(n, r, phase=0.0):
    return [(r * math.cos(2 * math.pi * (k + phase) / n), r * math.sin(2 * math.pi * (k + phase) / n)) for k in range(n)]


# =================== salão ===================
def closed_bay(b, a, c, window=False):
    """Vão fechado: rodapé de tábuas, reboco branco e, se pedido, janela de treliça alta."""
    b.wall(a, c, FLOOR, SKIRT, S.WOOD)
    b.wall(a, c, SKIRT, PLATE, S.PLASTER)
    if window:
        b.panel(a, c, RAIL - 0.78, RAIL - 0.07, 'lattice', panels=2)


def shoji_bay(b, a, c):
    """Vão com duas folhas de shoji até a travessa e reboco em cima."""
    b.wall(a, c, FLOOR, RAIL, 'shoji', panels=2)
    b.wall(a, c, RAIL, PLATE, S.PLASTER)


def skirt_battens(b, a, c, out):
    """Régua escura no topo do rodapé de tábuas (vão fechado)."""
    o, U, L = orient(a, c, out)
    with b.details():
        obox(b, S.DARK, o, U, UP, (0.08, SKIRT - 0.035, 0.0), (L - 0.08, SKIRT + 0.025, 0.035), faces='yYZ')


def window(b, a, c, out, y0, y1, bars=True):
    """Moldura com peitoril e grade de ripas sobre a treliça de um vão (janela alta)."""
    o, U, L = orient(a, c, out)
    u0, u1 = 0.1, L - 0.1
    with b.details():
        obox(b, S.DARK, o, U, UP, (u0 - 0.06, y0 - 0.07, 0.0), (u1 + 0.06, y0, 0.08), faces='xXyYZ')      # peitoril
        obox(b, S.DARK, o, U, UP, (u0 - 0.05, y1 - 0.02, 0.0), (u1 + 0.05, y1 + 0.04, 0.06), faces='xXyZ')  # verga
        for ua, ub in ((u0 - 0.05, u0), (u1, u1 + 0.05)):                                              # ombreiras
            obox(b, S.DARK, o, U, UP, (ua, y0, 0.0), (ub, y1 - 0.02, 0.06), faces='xXZ')
        if bars:
            n = int((u1 - u0) / 0.2)
            for i in range(1, n):
                u = u0 + (u1 - u0) * i / n
                obox(b, S.WOOD, o, U, UP, (u - 0.018, y0, 0.03), (u + 0.018, y1 - 0.02, 0.05), faces='Z')


def shoji_doors(b, a, c):
    """Duas folhas de shoji modeladas (papel, moldura, rodapé de tábua e kumiko) sobre o vão da fachada."""
    o, U, L = orient(a, c, (0, 0, 1))
    v0, v1 = SILL_TOP, RAIL_LOW
    w = (L - 0.18) / 2 + 0.02
    with b.details():
        for i in range(2):
            u0 = 0.09 + i * (w - 0.04)
            u1 = u0 + w
            n0 = 0.012 + i * 0.03                # as folhas correm em trilhos diferentes
            koshi = v0 + 0.3
            # papel (u ao longo da folha, linhas finas do papel a cada ~0,3 m)
            pts = [o + U * u0 + UP * koshi + Vector((0, 0, 0)), o + U * u1 + UP * koshi, o + U * u1 + UP * v1, o + U * u0 + UP * v1]
            N = U.cross(UP)
            pts = [p + N * (n0 + 0.004) for p in pts]
            h = (v1 - koshi) / 0.3 / 38
            b.quad(S.PAPER, pts, uvs=[(0, 0), ((u1 - u0) / T, 0), ((u1 - u0) / T, h), (0, h)], out=N)
            # rodapé de tábua
            obox(b, S.WOOD, o, U, UP, (u0, v0, n0), (u1, koshi, n0 + 0.025), faces='YZ')
            # moldura
            for ua, ub in ((u0, u0 + 0.045), (u1 - 0.045, u1)):
                obox(b, S.WOOD, o, U, UP, (ua, v0, n0), (ub, v1, n0 + 0.035), faces='xXZ')
            obox(b, S.WOOD, o, U, UP, (u0 + 0.045, v1 - 0.05, n0), (u1 - 0.045, v1, n0 + 0.035), faces='yZ')
            obox(b, S.WOOD, o, U, UP, (u0 + 0.045, koshi - 0.01, n0), (u1 - 0.045, koshi + 0.035, n0 + 0.035), faces='YZ')
            # kumiko: 3 verticais e 4 horizontais
            ia, ib = u0 + 0.045, u1 - 0.045
            ja, jb = koshi + 0.035, v1 - 0.05
            for k in range(1, 4):
                u = ia + (ib - ia) * k / 4
                obox(b, S.WOOD, o, U, UP, (u - 0.01, ja, n0), (u + 0.01, jb, n0 + 0.02), faces='Z')
            for k in range(1, 5):
                v = ja + (jb - ja) * k / 5
                obox(b, S.WOOD, o, U, UP, (ia, v - 0.01, n0), (ib, v + 0.01, n0 + 0.02), faces='Z')


def gaku(b):
    """
    Placa grande (gaku) sobre a entrada, pendurada na viga da frente e inclinada para quem chega:
    moldura de madeira clara com profundidade, tábua escura, três letras inventadas pintadas de branco
    (lêem-se na sombra do beiral) e cantoneiras de bronze.
    """
    y0, y1, z0, z1 = 2.27, 2.68, ZF + 0.085, ZF + 0.19
    o = Vector((0, y0, z0))
    V = Vector((0, y1 - y0, z1 - z0))
    H = V.length
    U = Vector((1, 0, 0))
    w, m = 0.98, 0.06
    obox(b, S.DARK, o, U, V, (-w + m, m, 0.0), (w - m, H - m, 0.03), faces='Z')                      # tábua
    obox(b, S.DARK, o, U, V, (-w, 0.0, -0.01), (w, H, 0.0), faces='z')                                # costas
    for lo, hi, f in (((-w, 0.0, -0.01), (w, m, 0.06), 'xXyYZ'), ((-w, H - m, -0.01), (w, H, 0.06), 'xXyYZ'),
                      ((-w, m, -0.01), (-w + m, H - m, 0.06), 'xXZ'), ((w - m, m, -0.01), (w, H - m, 0.06), 'xXZ')):
        obox(b, S.WOOD, o, U, V, lo, hi, faces=f)                                                     # moldura
    with b.details():
        size = H - 2 * m - 0.03
        for i in range(3):
            cu = (i - 1) * 0.5 - size / 2
            glyph(b, S.PLASTER, o + U.cross(V.normalized()).normalized() * 0.03, U, V, cu, m + 0.015, size, (16, 22, 35)[i])
        for su in (1, -1):   # cantoneiras de bronze nos quatro cantos
            for top in (False, True):
                v = H - 0.11 if top else 0.0
                ua = su * w - (0.11 if su > 0 else 0.0)
                obox(b, S.BRONZE, o, U, V, (ua, v, 0.06), (ua + 0.11, v + 0.11, 0.068), faces='Z')
        for su in (1, -1):   # argolas e cordão até a viga
            top = o + V * 0.98
            AD.rope(b, S.DARK, [Vector((su * 0.6, top.y, top.z - 0.01)), Vector((su * 0.6, PLATE - 0.24, ZF + 0.07))], 0.008, n=4)


def kanban(b, x):
    """
    Tabuleta do dojo pregada na frente do pilar: tábua clara com moldura, quatro letras inventadas
    em coluna e um telhadinho de duas águas por cima (acima da cabeça de quem anda na varanda).
    """
    zc = ZF
    o, U, V = Vector((x, 0, zc)), Vector((1, 0, 0)), UP
    w, y0, y1 = 0.15, 1.0, 2.18
    obox(b, S.WOOD, o, U, V, (-w, y0, 0.1), (w, y1, 0.13), faces='Z')
    for lo, hi, f in (((-w - 0.04, y0 - 0.04, 0.09), (w + 0.04, y0, 0.15), 'xXyYZ'),
                      ((-w - 0.04, y1, 0.09), (w + 0.04, y1 + 0.04, 0.15), 'xXyYZ'),
                      ((-w - 0.04, y0, 0.09), (-w, y1, 0.15), 'xXZ'), ((w, y0, 0.09), (w + 0.04, y1, 0.15), 'xXZ')):
        obox(b, S.DARK, o, U, V, lo, hi, faces=f)
    # telhadinho: perfil em chevron estendido na direção z
    yr, ye = y1 + 0.24, y1 + 0.06
    prof = [(-0.25, ye), (0.0, yr), (0.25, ye), (0.25, ye - 0.03), (0.0, yr - 0.035), (-0.25, ye - 0.03)]
    AD.extrude(b, S.DARK, prof, (x, 0, zc + 0.13), (1, 0, 0), (0, 1, 0), 0.2)
    with b.details():
        AD.rope(b, S.TILE, [(x, yr + 0.01, zc + 0.03), (x, yr + 0.01, zc + 0.235)], 0.025, n=6, caps=True)
        size = (y1 - y0 - 0.12) / 4
        for i in range(4):
            glyph(b, S.DARK, o + Vector((0, 0, 0.13)), U, V, -size / 2, y1 - 0.06 - (i + 1) * size, size, (31, 18, 27, 44)[i])
        for v in (y0 + 0.08, y1 - 0.08):   # pregos de bronze
            AD.lathe(b, S.BRONZE, x, zc + 0.155, [(0.018, v - 0.012), (0.018, v + 0.012)], n=6, caps='yY')


def taiko(b, tx, ty, tz0, tz1, tr):
    """
    Tambor de barril (taiko) deitado, com as peles para frente e para trás: corpo escuro bojudo,
    peles claras, uma fiada de tachas de bronze em cada borda, as argolas dos lados e o berço de
    madeira com as duas baquetas no pé. Tudo dentro da caixa de colisão de antes.
    """
    za, zb = tz0 + 0.06, tz1 - 0.06
    zs = [za + (zb - za) * k / 4 for k in range(5)]
    radii = [tr * (0.86 + 0.14 * math.sin(math.pi * k / 4)) for k in range(5)]
    AD.rope(b, S.DARK, [(tx, ty, z) for z in zs], radii, n=10)
    rh = radii[0] + 0.012
    for z, s in ((za, -1), (zb, 1)):
        AD.extrude(b, S.PLASTER, disc(10, rh, 0.5), (tx, ty, z + s * 0.004), (1, 0, 0), (0, 1, 0), 0.012)
    with b.details():
        for z, s in ((za, -1), (zb, 1)):
            ring = [Vector((tx + r * math.cos(a), ty + r * math.sin(a), z - s * 0.016))
                    for r, a in [(radii[0] + 0.02, 2 * math.pi * (k + 0.5) / 10) for k in range(11)]]
            AD.rope(b, S.BRONZE, ring, 0.016, n=3)
    # berço: duas tábuas recortadas no formato do tambor, ligadas por duas réguas no chão
    cy = ty - FLOOR
    arc = []
    for k in range(6):
        a = math.radians(-35 - 110 * k / 5)
        arc.append((0.37 * math.cos(a), cy + 0.37 * math.sin(a)))
    for z in (tz0 + 0.14, tz1 - 0.14):
        prof = [(-0.4, 0.0), (0.4, 0.0), (0.4, 0.07), (arc[0][0], arc[0][1])] + arc[1:] + [(-0.4, 0.07)]
        AD.extrude(b, S.DARK, prof, (tx, FLOOR, z), (1, 0, 0), (0, 1, 0), 0.07)
    for s in (1, -1):
        b.box(S.DARK, (tx + s * 0.33 - 0.035, FLOOR, tz0 + 0.1), (tx + s * 0.33 + 0.035, FLOOR + 0.06, tz1 - 0.1),
              along='z', faces='xXzZY')
    with b.details():   # baquetas deitadas sobre a régua da direita
        for k, dz in enumerate((0.0, 0.05)):
            AD.rope(b, S.WOOD, [(tx + 0.31 + 0.025 * k, FLOOR + 0.075, tz0 + 0.18 + dz),
                                (tx + 0.35 - 0.02 * k, FLOOR + 0.075, tz1 - 0.2 + dz)], [0.017, 0.013], n=5, caps=True)


def bokken(b, a, c, r=0.017, sori=0.02, n=5):
    """
    Espada de madeira de `a` (ponta) a `c` (pomo): lâmina curva, guarda (tsuba) escura e cabo
    escuro. A curva (sori) é para cima do plano que contém a lâmina e o vetor `cima`.
    """
    a, c = Vector(a), Vector(c)
    d = (c - a)
    L = d.length
    d.normalize()
    side = d.cross(UP)
    if side.length < 0.2:
        side = d.cross(Vector((0, 0, 1)))
    side.normalize()
    bend = side.cross(d).normalized()
    if bend.dot(UP) < 0 and abs(d.y) < 0.9:
        bend = -bend

    def at(t):
        return a + d * (L * t) + bend * (sori * math.sin(math.pi * t))

    blade = [at(0.72 * k / n) for k in range(n + 1)]
    AD.rope(b, S.WOOD, blade, [r * 0.6] + [r] * n, n=5, caps=True)
    AD.rope(b, S.DARK, [at(0.735), at(1.0)], [r * 1.1, r * 1.05], n=5, caps=True)
    g = at(0.725)
    AD.extrude(b, S.DARK, disc(6, 0.04, 0.5), g, side, bend, 0.012)


def build_dojo():
    b = Building('dojo', center=(0.0, (ZB + ZW) / 2))
    body = (-X1, ZB, X1, ZW)

    # Soco de pedra sob o corpo (a varanda fica sobre pilaretes, com o vão de baixo aberto), com uma
    # fiada de capa de pedra lavrada
    b.box(S.STONE, (-X1 - 0.12, 0, ZB - 0.12), (X1 + 0.12, FLOOR - 0.02, ZW), faces='xXzZY')
    b.box(S.GRANITE, (-X1 - 0.16, FLOOR - 0.12, ZB - 0.16), (X1 + 0.16, FLOOR - 0.02, ZW), faces='xXzy')

    # Corpo: estrutura escura, pilares a cada vão
    bays = b.frame(body, FLOOR, PLATE, NX, 3, rail=RAIL - FLOOR, col=False, )
    front = bays['front']
    closed_bay(b, *front[0])
    for a, c in front[1:5]:
        shoji_bay(b, a, c)
        shoji_doors(b, a, c)
    closed_bay(b, *front[5])
    for i in (0, 5):
        skirt_battens(b, *front[i], (0, 0, 1))
    outs = {'left': (-1, 0, 0), 'right': (1, 0, 0), 'back': (0, 0, -1)}
    for side in ('left', 'right'):
        for a, c in bays[side]:
            closed_bay(b, a, c, window=True)
            window(b, a, c, outs[side], RAIL - 0.78, RAIL - 0.07)
            skirt_battens(b, a, c, outs[side])
    for a, c in bays['back']:
        closed_bay(b, a, c)
        skirt_battens(b, a, c, outs['back'])
    b.col_box((-X1, 0, ZB), (X1, PLATE, ZW))

    # Varanda: piso de tábuas, saia escura na borda e pilaretes de pedra sob os pilares
    dx = X1 + 0.12
    b.deck((-dx, ZW, dx, DECK_Z), y=FLOOR, thickness=0.1, along='x', supports=False)
    b.box(S.DARK, (-dx + 0.02, FLOOR - 0.28, DECK_Z - 0.1), (dx - 0.02, FLOOR - 0.1, DECK_Z - 0.02), along='x', faces='Zy')
    for sx in (1, -1):
        xa, xb = sorted((sx * (dx - 0.1), sx * (dx - 0.02)))
        b.box(S.DARK, (xa, FLOOR - 0.28, ZW), (xb, FLOOR - 0.1, DECK_Z - 0.02), along='z', faces='xX'[sx > 0] + 'y')
    with b.details():   # borda da varanda: tábua de testa chanfrada
        AD.chamfer_beam(b, S.WOOD, (-dx, FLOOR - 0.06, DECK_Z - 0.03), (dx, FLOOR - 0.06, DECK_Z - 0.03), 0.07, 0.1)
    posts_x = [-X1, -2 * K, -K, K, 2 * K, X1]      # o vão do meio (2 ken) fica livre para a entrada
    for x in posts_x:
        b.box(S.GRANITE, (x - 0.17, 0, ZF - 0.17), (x + 0.17, FLOOR - 0.1, ZF + 0.17), faces='xXzZ')

    # Pilares redondos da varanda (com anel escuro no pé), viga da frente, tirantes até a fachada com
    # as pontas recortadas (kibana) e forro de tábuas por baixo do telhado
    for x in posts_x:
        b.post(x, ZF, FLOOR, PLATE, size=VPOST, col=abs(x) < X1 - 0.1, shape='round')
        AD.lathe(b, S.DARK, x, ZF, [(0.112, FLOOR), (0.112, FLOOR + 0.1)], n=6, caps='Y', smooth=False)
    b.box(S.DARK, (-X1, PLATE - 0.24, ZF - 0.07), (X1, PLATE, ZF + 0.07), along='x', faces='zZy')
    for x in posts_x[1:-1]:
        b.box(S.DARK, (x - 0.07, PLATE - 0.2, ZW + 0.07), (x + 0.07, PLATE - 0.03, ZF - 0.07), along='z', faces='xXy')
        kib = [(ZF + 0.07, PLATE - 0.08), (ZF + 0.15, PLATE - 0.09), (ZF + 0.2, PLATE - 0.13), (ZF + 0.2, PLATE - 0.17),
               (ZF + 0.16, PLATE - 0.19), (ZF + 0.12, PLATE - 0.19), (ZF + 0.09, PLATE - 0.22), (ZF + 0.07, PLATE - 0.22)]
        AD.extrude(b, S.DARK, kib, (x, 0, 0), (0, 0, 1), (0, 1, 0), 0.12)
    cy = PLATE - 0.03
    b.quad(S.WOOD, [(-X1, cy, ZW), (X1, cy, ZW), (X1, cy, ZF), (-X1, cy, ZF)], out=(0, -1, 0))
    with b.details():
        for sx in (1, -1):   # tampas de bronze nas pontas da viga da frente
            xa, xb = sorted((sx * (X1 + 0.004), sx * (X1 - 0.06)))
            b.box(S.BRONZE, (xa, PLATE - 0.25, ZF - 0.08), (xb, PLATE + 0.005, ZF + 0.08), faces='xXyZz')

    # Pontas da varanda fechadas por um pano de parede (visto dos dois lados), que segura a Nagi
    for sx in (1, -1):
        x = sx * X1
        a, c = (x, ZW), (x, ZF)
        b.wall(a, c, FLOOR, SKIRT, S.WOOD)
        b.wall(a, c, SKIRT, PLATE, S.PLASTER)
        keep = b.center
        b.center = (sx * 40.0, 0.0)             # "fora" passa a ser o lado da varanda
        ai, ci = (x, ZW + 0.08), (x, ZF)
        b.wall(ai, ci, FLOOR, SKIRT, S.WOOD, offset=0.08)
        b.wall(ai, ci, SKIRT, PLATE - 0.03, S.PLASTER, offset=0.08)
        b.center = keep
        xa, xb = x - 0.07, x + 0.07
        b.box(S.DARK, (xa, PLATE - 0.19, ZW + 0.08), (xb, PLATE, ZF - 0.09), along='z', faces='xXy')
        b.box(S.DARK, (xa, FLOOR, ZW + 0.08), (xb, FLOOR + 0.14, ZF - 0.09), along='z', faces='xXY')
        b.col_box((x - sx * 0.2, FLOOR, ZW), (x + sx * 0.09, PLATE, ZF + 0.09))
        skirt_battens(b, (x, ZW + 0.08), (x, ZF - 0.09), (sx, 0, 0))

    # Escada central de pedra (a colisão é uma rampa)
    b.steps((0, FLOOR, DECK_Z), '+z', STAIR, rise=0.17, run=0.34, mat=S.GRANITE)

    # Telhado de telha em irimoya sobre o corpo e a varanda, com a cumeeira ao longo de x (kit 2:
    # telhas, cumeeira em camadas com as telhas de demônio, gegyo nas empenas e caibros)
    roof = b.roof((-X1, ZB, X1, ZF), PLATE, S.ROOF_TILED, hip=HIP, axis='x', gable_mat=S.PLASTER,
                  overhang=OVER, pitch=PITCH, sag=0.38, lift=0.3, corner_span=2.0, ridge=(0.44, 0.36),
                  detail=True, fascia_mat=S.DARK)
    ridge = roof['ridge_y']
    half = roof['half'][0] - (roof['half'][1]) * HIP      # meia cumeeira
    # Colisão da cumeeira: a de telha em camadas sobe até ~0,32 m acima do topo da colisão do kit
    # (quem andava por cima afundava as canelas nela). Um prisma triangular raso ao longo dela, com
    # o bico 17 cm abaixo do topo das telhas e as águas a 38,5 graus (ainda sobe andando e passa
    # para a outra água), que encontra a colisão do telhado a ~1,8 m da cumeeira: no máximo ~0,17 m
    # de diferença para o que se vê. Vai só até a empena (a colisão do kit acaba nela). 8 triângulos.
    rslope = math.tan(math.radians(38.5))
    apex, rw, rz = ridge - 0.17, 1.9, (ZB + ZF) / 2
    b.col_extrude([(rz - rw, apex - rslope * rw), (rz, apex), (rz + rw, apex - rslope * rw)], -(half - 0.02), half - 0.02)
    assert math.degrees(math.atan(rslope)) <= S.SLOPE_MAX, 'colisão da cumeeira íngreme demais'
    for sx in (1, -1):   # empena: respiro de treliça com moldura
        gx = sx * (half - 0.4)
        a, c = (gx, -0.7), (gx, 0.7)
        b.panel(a, c, ridge - 1.72, ridge - 1.14, 'lattice', panels=2)
        window(b, a, c, (sx, 0, 0), ridge - 1.72, ridge - 1.14, bars=False)
    with b.details():   # lanternas de papel nas pontas da frente do beiral
        for tip in roof['tips']:
            if tip.z > ZF:
                AD.paper_lantern(b, tip.x, tip.y - 0.12, tip.z, cord=0.3, n=5)

    gaku(b)
    kanban(b, -K)

    # Na parede da ponta direita: quadro com as plaquinhas de nome dos alunos
    nx = 2.5 * K - 0.2
    b.box(S.DARK, (nx - 0.62, 1.62, ZW + 0.01), (nx + 0.62, 2.28, ZW + 0.05), along='x', faces='xXyYZ')
    with b.details():
        b.box(S.DARK, (nx - 0.68, 2.28, ZW + 0.01), (nx + 0.68, 2.33, ZW + 0.08), along='x', faces='xXyYZ')
        o, U = Vector((0, 0, ZW + 0.05)), Vector((1, 0, 0))
        for row, ya in enumerate((1.67, 1.96)):
            for k in range(8):
                xa = nx - 0.55 + k * 0.14
                obox(b, S.WOOD, o, U, UP, (xa, ya, 0.0), (xa + 0.1, ya + 0.26, 0.012), faces='Z')
                o2 = Vector((0, 0, ZW + 0.066))
                rng = random.Random(100 + row * 9 + k)
                y = ya + 0.22
                # nome: três sinais miúdos em coluna, cada um um traço curto de jeito diferente
                for _ in range(3):
                    kind = rng.randint(0, 2)
                    cx = xa + 0.05 + rng.uniform(-0.008, 0.008)
                    if kind == 0:
                        p, q = (cx - 0.025, y - 0.02), (cx + 0.025, y - 0.03)
                    elif kind == 1:
                        p, q = (cx + 0.02, y), (cx - 0.02, y - 0.045)
                    else:
                        p, q = (cx - 0.02, y - 0.005), (cx + 0.022, y - 0.045)
                    stroke(b, S.DARK, o2, U, UP, p, q, 0.016, 0.6, 0.0)
                    y -= 0.065
    # Na parede da ponta esquerda: espadas de madeira deitadas em dois suportes
    wx = -2.5 * K
    for sx in (1, -1):
        b.box(S.DARK, (wx + sx * 0.38 - 0.03, 1.48, ZW + 0.01), (wx + sx * 0.38 + 0.03, 2.1, ZW + 0.09), faces='xXyYZ')
    with b.details():
        for ya, off in ((1.68, -0.04), (1.92, 0.05)):
            bokken(b, (wx + 0.54 + off, ya + 0.017, ZW + 0.11), (wx - 0.5 + off, ya + 0.017, ZW + 0.11), r=0.017, sori=0.025)
    # Tambor de chamada num berço, encostado no canto direito da varanda (não fecha passagem)
    tx, tz0, tz1, tr = X1 - 0.56, ZW + 0.3, ZW + 1.0, 0.36
    ty = FLOOR + 0.3 + tr
    taiko(b, tx, ty, tz0, tz1, tr)
    b.col_box((tx - 0.4, FLOOR, tz0), (tx + 0.4, ty + tr, tz1))
    return b


# =================== poste de treino ===================
def stone(b, cx, cz, rx, rz, h, rot, mat=S.GRANITE, top=0.6, lean=(0.0, 0.0)):
    """Pedra solta: tronco de pirâmide baixo, girado `rot` graus."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(u, v, k, y):
        x, z = u * rx * k + lean[0] * (k < 1), v * rz * k + lean[1] * (k < 1)
        return (cx + x * c - z * s, y, cz + x * s + z * c)

    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for (u0, v0), (u1, v1) in zip(corners, corners[1:] + corners[:1]):
        mid = at((u0 + u1) / 2, (v0 + v1) / 2, 1, 0)
        b.quad(mat, [at(u0, v0, 1, 0), at(u1, v1, 1, 0), at(u1, v1, top, h), at(u0, v0, top, h)],
               out=(mid[0] - cx, 0.4, mid[2] - cz))
    b.quad(mat, [at(u, v, top, h) for u, v in corners], out=(0, 1, 0))


def build_post():
    b = Building('training-post')
    r = 0.062
    # Poste redondo, afinando um pouco, com o topo arredondado
    AD.column(b, S.DARK, 0, 0, 0.0, 1.62, r + 0.006, r, n=10)
    AD.lathe(b, S.DARK, 0, 0, [(r, 1.62), (r * 0.92, 1.67), (r * 0.6, 1.7), (0.0, 1.715)], n=10)
    # Corda de palha enrolada em espiral na parte de cima, com uma amarra mais grossa em cada ponta
    y0, y1, pitch, per = 1.12, 1.57, 0.036, 10
    turns = (y1 - y0) / pitch
    rh = r + 0.017
    pts = [(rh * math.sin(2 * math.pi * k / per), y0 + pitch * k / per, rh * math.cos(2 * math.pi * k / per))
           for k in range(int(turns * per) + 1)]
    AD.rope(b, S.THATCH, pts, 0.019, n=5, swap_uv=True)
    for y in (y0 - 0.02, y1 + 0.02):
        ring = [(0.088 * math.sin(2 * math.pi * k / 14), y, 0.088 * math.cos(2 * math.pi * k / 14)) for k in range(15)]
        AD.rope(b, S.THATCH, ring, 0.026, n=6, swap_uv=True)
    with b.details():
        # Ponta solta da corda, caindo da amarra de baixo, e um nó
        AD.rope(b, S.THATCH, [(0.1, 1.09, 0.02), (0.115, 1.02, 0.03), (0.112, 0.94, 0.035), (0.1, 0.86, 0.03)],
                [0.022, 0.019, 0.016, 0.012], n=5, caps=True, swap_uv=True)
        AD.lathe(b, S.THATCH, 0.098, 0.02, [(0.02, 1.06), (0.034, 1.09), (0.02, 1.12)], n=6, caps='yY')
        # Cunhas de madeira batidas no pé do poste
        for a in (20, 140, 260):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            pr = [(r + 0.002, 0.0), (r + 0.05, 0.0), (r + 0.002, 0.16)]
            AD.extrude(b, S.WOOD, pr, (0, 0, 0), (s, 0, c), (0, 1, 0), 0.04)
    # Pedras calçando o pé do poste
    for cx, cz, rx, rz, hh, rot in ((0.2, 0.06, 0.15, 0.12, 0.2, 15), (-0.17, 0.14, 0.13, 0.11, 0.16, -30),
                                    (-0.1, -0.2, 0.16, 0.12, 0.22, 70), (0.14, -0.19, 0.11, 0.1, 0.14, 40),
                                    (0.02, 0.26, 0.1, 0.09, 0.12, 5)):
        stone(b, cx, cz, rx, rz, hh, rot)
    # Colisão: só o poste (as pedras ficam dentro do raio da Nagi), cortada em 1,55 m: com 1,7 m o topo
    # virava borda de pendurar e ela ficava agarrada no poste
    b.col_box((-0.13, 0, -0.13), (0.13, 1.55, 0.13))
    return b


# =================== cavalete de armas ===================
HOOKS = (0.56, 0.84, 1.1)         # altura dos três pares de ganchos do cavalete
HOOK_Z = 0.1                      # onde a arma assenta no gancho
HOOK_DIP = 0.025                  # altura do fundo do gancho sobre HOOKS


def build_rack():
    b = Building('weapon-rack')
    ux, top = 0.8, 1.3
    # Travessa de cima com as pontas levantadas (sem passar de 1,3 m nem de 0,9 m para o lado)
    kasagi = [(-0.9, 1.3), (-0.82, 1.282), (0.82, 1.282), (0.9, 1.3), (0.9, 1.268), (0.84, 1.24), (0.78, 1.225),
              (-0.78, 1.225), (-0.84, 1.24), (-0.9, 1.268)]
    AD.extrude(b, S.DARK, kasagi, (0, 0, 0), (1, 0, 0), (0, 1, 0), 0.08)
    foot = [(-0.3, 0.0), (0.3, 0.0), (0.3, 0.035), (0.24, 0.09), (-0.24, 0.09), (-0.3, 0.035)]
    hook = [(0.03, -0.035), (0.03, 0.04), (0.07, 0.03), (0.1, HOOK_DIP), (0.13, 0.034), (0.16, 0.07), (0.19, 0.088),
            (0.205, 0.07), (0.18, 0.0), (0.13, -0.03)]
    for sx in (1, -1):
        x = sx * ux
        AD.chamfer_beam(b, S.DARK, (x, 0.09, 0), (x, 1.225, 0), 0.08, 0.08)                     # montante
        AD.extrude(b, S.DARK, foot, (x, 0, 0), (0, 0, 1), (0, 1, 0), 0.1)                        # pé
        for sz in (1, -1):                                                                     # escoras
            AD.chamfer_beam(b, S.DARK, (x, 0.07, sz * 0.25), (x, 0.42, sz * 0.03), 0.05, 0.05)
        with b.details():
            for y in HOOKS:                                                                    # ganchos recortados
                AD.extrude(b, S.DARK, [(u, y + v) for u, v in hook], (x, 0, 0), (0, 0, 1), (0, 1, 0), 0.045)
            AD.lathe(b, S.BRONZE, x, 0.0, [(0.03, 1.3), (0.034, 1.31), (0.0, 1.3)], n=6)        # cravo do topo
    AD.chamfer_beam(b, S.DARK, (-ux, 0.24, 0), (ux, 0.24, 0), 0.06, 0.07)                       # travessa de baixo
    AD.chamfer_beam(b, S.DARK, (-ux, 0.93, -0.05), (ux, 0.93, -0.05), 0.04, 0.05)                # régua de trás

    with b.details():
        # Gancho de cima: naginata de madeira, com a lâmina curva, a guarda e o conto de bronze
        yc = HOOKS[2] + HOOK_DIP + 0.017
        AD.rope(b, S.WOOD, [(-0.86, yc, HOOK_Z), (0.42, yc, HOOK_Z)], 0.017, n=6)
        AD.rope(b, S.BRONZE, [(-0.9, yc, HOOK_Z), (-0.85, yc, HOOK_Z)], 0.02, n=6, caps=True)
        AD.extrude(b, S.DARK, disc(8, 0.042, 0.5), (0.425, yc, HOOK_Z), (0, 0, 1), (0, 1, 0), 0.014)
        AD.rope(b, S.DARK, [(0.3, yc, HOOK_Z), (0.418, yc, HOOK_Z)], 0.02, n=6)                  # amarra do cabo
        blade = [(0.43, -0.02), (0.6, -0.028), (0.72, -0.022), (0.81, 0.0), (0.865, 0.035), (0.89, 0.075),
                 (0.875, 0.078), (0.82, 0.045), (0.72, 0.022), (0.6, 0.017), (0.43, 0.017)]
        AD.extrude(b, S.WOOD, [(u, v) for u, v in blade], (0, yc, HOOK_Z), (1, 0, 0), (0, 1, 0), 0.016)
        # Gancho do meio: lança (yari) de madeira, ponta em folha e colar de bronze
        yc = HOOKS[1] + HOOK_DIP + 0.016
        AD.rope(b, S.WOOD, [(-0.86, yc, HOOK_Z), (0.66, yc, HOOK_Z)], 0.016, n=6)
        AD.rope(b, S.DARK, [(-0.9, yc, HOOK_Z), (-0.86, yc, HOOK_Z)], 0.018, n=6, caps=True)
        AD.rope(b, S.BRONZE, [(0.65, yc, HOOK_Z), (0.7, yc, HOOK_Z)], [0.021, 0.017], n=6, caps=True)
        leaf = [(0.69, -0.012), (0.74, -0.027), (0.8, -0.022), (0.9, 0.0), (0.8, 0.022), (0.74, 0.027), (0.69, 0.012)]
        AD.extrude(b, S.WOOD, leaf, (0, yc, HOOK_Z), (1, 0, 0), (0, 1, 0), 0.016)
        # Gancho de baixo: bastão (bō) escuro com anéis de bronze nas pontas
        yc = HOOKS[0] + HOOK_DIP + 0.018
        AD.rope(b, S.DARK, [(-0.89, yc, HOOK_Z), (0.89, yc, HOOK_Z)], 0.018, n=6, caps=True)
        for x in (-0.84, 0.84):
            AD.rope(b, S.BRONZE, [(x - 0.02, yc, HOOK_Z), (x + 0.02, yc, HOOK_Z)], 0.021, n=6)
        # Encostadas na régua de trás: duas espadas de madeira, de ponta para baixo
        for x, lean in ((-0.6, 0.03), (-0.36, -0.02)):
            bokken(b, (x, 0.012, -0.22), (x + lean, 1.03, -0.075), r=0.016, sori=0.02)
        # Encostados na travessa de cima, por trás: dois bastões de bambu com os nós
        for x, lean, yt in ((-0.05, -0.02, 1.62), (0.38, 0.04, 1.44)):
            k = (yt - 0.012) / (1.24 - 0.012)
            a, c = Vector((x, 0.012, -0.27)), Vector((x + lean, yt, -0.27 + (0.27 - 0.06) * k))
            AD.rope(b, S.BAMBOO, [a, c], 0.02, n=6, caps=True)
            for t in (0.3, 0.6, 0.88):
                p = a.lerp(c, t)
                d = (c - a).normalized()
                AD.rope(b, S.BAMBOO, [p - d * 0.008, p + d * 0.008], 0.024, n=6)
    b.col_box((-0.9, 0, -0.3), (0.9, top, 0.3))
    return b


def placed(pieces, i, gap=1.2):
    """Origem da peça `i` no espaço da primeira, como o `finish` arruma as peças lado a lado (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


if __name__ == '__main__':
    pieces = [build_dojo(), build_post(), build_rack()]
    post_at, rack_at = placed(pieces, 1), placed(pieces, 2)
    CLOSE = [
        ('entrance', dict(az=15, el=6, center=(-0.5, 1.9, ZF), size=4.2)),
        ('shoji', dict(az=-12, el=4, center=(0.0, 1.5, ZW), size=3.0)),
        ('gaku', dict(az=10, el=-8, center=(0.0, 2.45, ZF), size=2.6)),
        ('drum', dict(az=-8, el=10, center=(4.9, 1.05, 2.5), size=1.7)),
        ('gable', dict(az=70, el=14, center=(4.0, 4.6, 0.0), size=3.4)),
        ('side', dict(az=75, el=4, center=(X1, 1.8, -1.6), size=3.6)),
        ('post', dict(az=25, el=10, center=tuple(post_at + Vector((0, 0.95, 0))), size=2.0)),
        ('rack', dict(az=20, el=12, center=tuple(rack_at + Vector((0, 0.8, 0))), size=2.2)),
    ]
    finish(pieces, name='dojo', budget=max(BUDGET.values()), gap=1.2, closeups=CLOSE)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'DOJO AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
