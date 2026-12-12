"""
Coisas sagradas de beira de caminho: quatro peças pequenas no mesmo .glb, cada uma com a origem no
centro da própria base e a fachada para +z.

  hokora     oratório de madeira (1,9 m): pedestal de pedras aparelhadas em fiadas sobre um soco
             lavrado, casinha com portinhas de treliça, escadinha, alpendre em dois pilaretes
             redondos, telhado de casca de cipreste com fiadas em degrau, beiral grosso em camadas,
             caibros, tábuas cruzadas (chigi) nas empenas e dois roletes (katsuogi) na cumeeira,
             enfeite de bronze nas empenas, corda sagrada com tiras de papel, o sino com a corda
             vermelha e branca e, no chão, a laje de oferendas com vasos de ramos, garrafinhas e a
             bandejinha com o montinho de arroz.
  jizo       estátua de pedra (1,0 m com a base): corpo torneado de manto com barra e pés à mostra,
             cabeça raspada de rosto sereno (olhos fechados, nariz, orelhas compridas), a joia na mão
             esquerda e o cajado de argolas (shakujō) na direita, babador vermelho com dobras e a
             fita na nuca; base de pedra bruta com flor de lótus, musgo, pedrinhas empilhadas,
             copinho de oferenda e um cata-vento.
  jizo-row   cinco jizō menores e desiguais (0,50 a 0,75 m), de mãos postas ou com a joia, babadores
             de cores e comprimentos variados e touquinhas, numa laje lavrada debaixo de um abrigo
             de madeira (pilaretes chanfrados, tábuas com mata-juntas, caibros e telhadinho de uma
             água em fiadas), com copinhos, vaso de flores, pedrinhas e cata-ventos.
  komainu    cão-leão guardião sentado sobre uma pedra bruta num pedestal lavrado em degraus
             (1,6 m): corpo torneado, coxas, patas com dedos (a direita sobre a bola), cabeça grande
             de boca aberta com presas, olhos saltados e sobrancelhas grossas, juba em volutas em
             volta da cara e pelas costas, cauda em chama de volutas. Serve dos dois lados do
             caminho (a mesma peça, girada).

Kit 2 (detalhado): só a malha visível mudou; a colisão é a mesma da versão anterior, chamada a
chamada (ver o fim de cada `build_*`). O miúdo (rostos, dedos, volutas, treliças, cordas, oferendas)
fica no nó `_detail`.

Jogo: são obstáculos; a Nagi esbarra e contorna, e não se pendura em nenhum (ver NO_HANG). Pulando
ela sobe na cabeça do jizō, no telhadinho da fileira, na mesa do pedestal do komainu e no telhado
do oratório (cunhas de 42°, anda nelas). Na cabeça do komainu (cunhas de 53°) ela escorrega.

Rodar:  blender -b -P tools/blender/build-roadside-shrine.py   (ou: npm run assets:build -- roadside-shrine)
Gera:   assets-src/roadside-shrine.blend, frontend/public/assets/models/roadside-shrine.glb,
        docs/previews/roadside-shrine.png (+ closes e -far)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Euler, Vector  # noqa: E402

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

# NO_LOW_STEP: nenhuma colisão tem degrau baixo (laje, base, soco) com outra parede logo atrás. Num
# degrau de menos de 0,38 m sem lugar para ficar em pé em cima, o controle tenta subir, não cabe e
# a Nagi afunda alguns centímetros no chão enquanto desliza (medido na simulação; o poço tem o
# mesmo defeito). Por isso cada peça tem um bloco só do chão para cima, do tamanho do degrau.
# NO_HANG: a Nagi se pendura em qualquer topo plano que fique de 1,3 a 2,1 m acima dos pés dela
# durante o pulo (no pulo curto, até num topo a 1,58 m do chão). Por isso o que passa de 1,3 m
# termina em duas cunhas de mais de 37° (o controle só agarra topo com normal quase vertical; ela
# fica em pé nas de até 45° e escorrega nas de mais de 50°). Sobra a aresta de cima das cunhas: vindo pela ponta, alinhada com a
# aresta (a menos de 2 cm), o raio do controle cai em cima dela, lê um topo plano e ela se
# pendurava ali. `ridge_block` fecha isso: um calço pequeno logo acima do meio da aresta, no
# lugar onde ela ficaria de pé depois de subir (o controle só agarra se esse lugar estiver livre).
# O calço tem menos de 0,25 m em planta e fica 7 cm acima da aresta, para não virar borda também.
BUDGET = 3000     # triângulos por peça (malha + _detail)
MOSS = S.BRONZE   # o kit não tem musgo: a pátina verde-parda do bronze faz as manchas
LEAF = S.BRONZE   # nem folha: a mesma pátina faz os ramos de sakaki
T = S.TILE_M
UP = Vector((0, 1, 0))


# =================== auxiliares de forma ===================
def ngon(c, rx, rz=None, n=8, turn=0.5):
    """
    Anel horizontal de `n` cantos em volta de c = (x, y, z): raio rx para os lados e rz para a
    frente (medidos até o canto). Com turn = 0,5 uma face olha para +z.
    """
    x, y, z = c
    rz = rx if rz is None else rz
    step = 2 * math.pi / n
    return [(x + rx * math.sin((i + turn) * step), y, z + rz * math.cos((i + turn) * step)) for i in range(n)]


def rect_ring(y, x0, x1, z0, z1):
    """Anel retangular horizontal na altura y."""
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]


def chamfer_ring(y, x0, x1, z0, z1, c):
    """Anel retangular de cantos chanfrados (`c`), oito pontos."""
    return [(x0 + c, y, z0), (x1 - c, y, z0), (x1, y, z0 + c), (x1, y, z1 - c),
            (x1 - c, y, z1), (x0 + c, y, z1), (x0, y, z1 - c), (x0, y, z0 + c)]


def _mean(pts):
    c = Vector()
    for p in pts:
        c += Vector(p)
    return c / len(pts)


def loft(b, mat, rings, caps=''):
    """
    Liga anéis com o mesmo número de pontos, de baixo para cima, por faces planas voltadas para
    fora. `caps`: 'y' fecha o primeiro anel, 'Y' fecha o último.
    """
    cents = [_mean(r) for r in rings]
    for k in range(len(rings) - 1):
        lo, hi = rings[k], rings[k + 1]
        mid = (cents[k] + cents[k + 1]) / 2
        n = len(lo)
        for i in range(n):
            j = (i + 1) % n
            pts = [lo[i], lo[j], hi[j], hi[i]]
            b.quad(mat, pts, out=_mean(pts) - mid)
    if 'Y' in caps:
        b.quad(mat, rings[-1], out=cents[-1] - cents[-2])
    if 'y' in caps:
        b.quad(mat, rings[0], out=cents[0] - cents[1])


def stone_block(b, mat, lo, hi, bev, top=True, jit=0.0):
    """
    Bloco de pedra lavrada com todas as arestas chanfradas (`bev`): o chanfro das juntas faz as
    fiadas aparecerem. `jit` entorta um pouco o topo (pedra aparelhada à mão).
    """
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    c = bev * 0.8
    rings = [chamfer_ring(y0, x0 + bev * 0.6, x1 - bev * 0.6, z0 + bev * 0.6, z1 - bev * 0.6, c),
             chamfer_ring(y0 + bev, x0, x1, z0, z1, c + bev * 0.4),
             chamfer_ring(y1 - bev, x0, x1, z0, z1, c + bev * 0.4),
             chamfer_ring(y1 + jit, x0 + bev * 0.6, x1 - bev * 0.6, z0 + bev * 0.6, z1 - bev * 0.6, c)]
    loft(b, mat, rings, caps='Y' if top else '')


def facet(b, mat, profile, cx=0.0, skip=(), sides=True):
    """
    Bloco facetado: um polígono convexo desenhado de lado, pontos (z, y, meia largura), estendido
    em x em volta de `cx`. A largura muda de ponto para ponto, e é isso que dá as facetas.
    `skip`: arestas (pelo índice do primeiro ponto) cuja face fica escondida.
    """
    n = len(profile)
    cz = sum(p[0] for p in profile) / n
    cy = sum(p[1] for p in profile) / n
    for i in range(n):
        if i in skip:
            continue
        (z0, y0, w0), (z1, y1, w1) = profile[i], profile[(i + 1) % n]
        out = ((0, (y0 + y1) / 2 - cy, (z0 + z1) / 2 - cz))
        b.quad(mat, [(cx - w0, y0, z0), (cx + w0, y0, z0), (cx + w1, y1, z1), (cx - w1, y1, z1)], out=out)
    if sides:
        for s in (1, -1):
            b.quad(mat, [(cx + s * w, y, z) for z, y, w in profile], out=(s, 0, 0))


def surf(b, mat, P, closed=True, inside=None, smooth=True):
    """
    Superfície lisa em grade (AD.grid) com a textura em metros: P[i][j], i de baixo para cima (ou
    ao longo), j em volta. Vira as faces para fora: do centro de cada anel, ou de `inside`.
    """
    P = [[Vector(p) for p in row] for row in P]
    rows, cols = len(P), len(P[0])
    cents = [_mean(row) for row in P]
    if closed:   # a costura da textura vai para trás (-z), longe de quem olha a peça de frente
        m = rows // 2
        j0 = min(range(cols), key=lambda j: P[m][j].z - cents[m].z)
        P = [row[j0:] + row[:j0] for row in P]
    dist = [0.0]
    for i in range(1, rows):
        step = sum((P[i][j] - P[i - 1][j]).length for j in range(cols)) / cols
        dist.append(dist[-1] + step)
    span = cols if closed else cols - 1
    # u fixo por coluna (pela volta maior), como AD.lathe: a textura não torce perto dos polos
    per = max(sum((row[(j + 1) % cols] - row[j]).length for j in range(span)) for row in P)
    UV = [[(per * j / span / T, dist[i] / T) for j in range(span + 1)] for i in range(rows)]
    first = AD.grid(b, mat, P, UV, smooth=smooth, closed=closed)
    mb = b.mb(mat)
    i = max(0, (rows - 2) // 2)
    k = first + i * span
    f = mb.faces[k]
    a, c, d = (mb.verts[f[0]], mb.verts[f[1]], mb.verts[f[3]])
    n = (c - a).cross(d - a)
    ref = Vector(inside) if inside is not None else (cents[i] + cents[i + 1]) / 2
    if n.dot(_mean([mb.verts[q] for q in f]) - ref) < 0:
        for q in range(first, len(mb.faces)):
            mb.faces[q] = tuple(reversed(mb.faces[q]))
            mb.uvs[q] = list(reversed(mb.uvs[q]))
    return P


def blob(b, mat, c, r, n=8, rings=5, rot=(0, 0, 0), lat=(-90, 90)):
    """
    Elipsoide liso de centro c e raios r = (rx, ry, rz), girado por `rot` (graus em x, y, z).
    `lat`: faixa de latitudes (de -90 a 90 fecha tudo; menos que isso deixa a boca aberta).
    """
    c, M = Vector(c), Euler([math.radians(a) for a in rot]).to_matrix()
    P = []
    for i in range(rings + 1):
        a = math.radians(lat[0] + (lat[1] - lat[0]) * i / rings)
        ca = max(math.cos(a), 1e-3)
        P.append([c + M @ Vector((r[0] * ca * math.sin((j + 0.5) * 2 * math.pi / n), r[1] * math.sin(a),
                                  r[2] * ca * math.cos((j + 0.5) * 2 * math.pi / n))) for j in range(n)])
    surf(b, mat, P, inside=c)


def stack(b, mat, rings, n=10, x=0.0, off=(0.0, 0.0)):
    """Tronco liso de anéis elípticos horizontais (y, z do centro, raio x, raio z), de baixo para cima."""
    P = [ngon((x + off[0], y, zc + off[1]), rx, rz, n=n) for y, zc, rx, rz in rings]
    surf(b, mat, P)


def volute(b, mat, c, nrm, up, r0, turns=1.2, th=(0.026, 0.01), k=8, n=5, rise=0.02, start=0.0, begin=False):
    """
    Voluta (cacho de juba, ponta de cauda): tubo que enrola em espiral no plano de normal `nrm`,
    do raio r0 até o miolo, afinando de th[0] a th[1] e subindo `rise` para fora no miolo.
    `up` dá o ângulo zero; `start` gira o começo (radianos). Com `begin`, `c` é onde a espiral
    começa (a ponta de fora), para ela sair de outra peça (a cauda sai do tronco dela).
    """
    c, N = Vector(c), Vector(nrm).normalized()
    U = Vector(up)
    U = (U - N * U.dot(N)).normalized()
    V = N.cross(U)
    if begin:
        c = c - (U * math.cos(start) + V * math.sin(start)) * r0
    pts, rad = [], []
    for i in range(k + 1):
        t = i / k
        a = start + t * turns * 2 * math.pi
        rr = r0 * (1 - 0.78 * t)
        pts.append(c + (U * math.cos(a) + V * math.sin(a)) * rr + N * (rise * t))
        rad.append(th[0] + (th[1] - th[0]) * t)
    AD.rope(b, mat, pts, rad, n=n, caps=True)


def leaf(b, mat, base, d, side, length=0.045, width=0.018):
    """Folha em losango, dos dois lados: nasce em `base` e aponta para `d`."""
    base, d = Vector(base), Vector(d).normalized()
    s = Vector(side).normalized() * (width / 2)
    pts = [base, base + d * (length * 0.4) + s, base + d * length, base + d * (length * 0.4) - s]
    nrm = s.cross(d)
    for k in (1, -1):
        b.quad(mat, pts, out=nrm * k)


def pinwheel(b, x, y0, z, h=0.3, r=0.055, spin=0.0):
    """Cata-vento de papel (kazaguruma) espetado no chão: vareta e quatro pás de papel e laca."""
    b.box(S.BAMBOO, (x - 0.006, y0, z - 0.006), (x + 0.006, y0 + h, z + 0.006), faces='xXzZ')
    hub = Vector((x, y0 + h, z + 0.012))
    for k in range(4):
        a = spin + k * math.pi / 2
        p1 = hub + Vector((math.cos(a), math.sin(a), 0)) * r
        p2 = hub + Vector((math.cos(a + 0.9), math.sin(a + 0.9), 0)) * (r * 0.55) + Vector((0, 0, 0.012))
        for s in (1, -1):
            b.quad(S.LACQUER if k % 2 else S.PAPER, [hub, p1, p2], out=(0, 0, s))
    AD.lathe(b, S.DARK, x, hub.z, [(0.0, hub.y - 0.01), (0.01, hub.y), (0.0, hub.y + 0.01)], n=4)


def ridge_block(b, x, y, z):
    """Calço de colisão sobre o meio de uma aresta de cunhas na altura y (ver NO_HANG)."""
    b.col_box((x - 0.11, y + 0.07, z - 0.11), (x + 0.11, y + 0.15, z + 0.11))


def pebbles(b, x, z, y, sizes):
    """Pedrinhas empilhadas: cada uma é um prisma torto de cinco lados, (raio, altura)."""
    for k, (r, h) in enumerate(sizes):
        dx, dz = 0.012 * math.sin(k * 2.1), 0.012 * math.cos(k * 1.7)
        lo = ngon((x + dx, y, z + dz), r, r * 0.85, n=5, turn=0.3 * k)
        mid = ngon((x + dx, y + h * 0.5, z + dz), r * 1.02, r * 0.88, n=5, turn=0.3 * k + 0.07)
        hi = ngon((x + dx, y + h, z + dz), r * 0.7, r * 0.62, n=5, turn=0.3 * k + 0.15)
        loft(b, S.GRANITE, [lo, mid, hi], caps='Y')
        y += h


def cup(b, x, y, z, r=0.032, h=0.03, mat=S.PLASTER, n=6):
    """Copinho de oferenda (de saquê ou de água)."""
    AD.lathe(b, mat, x, z, [(r * 0.55, y), (r * 0.6, y + h * 0.2), (r, y + h)], n=n, caps='Y', sharp=(1,))


def vase_with_branch(b, x, y, z, h=0.12, seed=0):
    """Vaso de cerâmica branca (sakaki-tate) com um ramo de folhas."""
    AD.lathe(b, S.PLASTER, x, z, [(0.025, y), (0.035, y + h * 0.3), (0.028, y + h * 0.75), (0.018, y + h * 0.85),
                                  (0.026, y + h)], n=6, caps='y')
    top = Vector((x, y + h, z))
    for k, (dx, dy, dz) in enumerate(((0.0, 0.17, 0.0), (0.06, 0.11, 0.02), (-0.05, 0.12, -0.02))):
        tip = top + Vector((dx, dy, dz))
        AD.rope(b, S.DARK, [top - Vector((0, 0.03, 0)), tip], 0.004, n=3)
        for j in range(3):
            p = top.lerp(tip, 0.45 + 0.27 * j)
            a = seed + k * 2.1 + j * 2.4
            d = Vector((math.cos(a), 0.7, math.sin(a)))
            leaf(b, LEAF, p, d, Vector((-math.sin(a), 0, math.cos(a))))
        leaf(b, LEAF, tip, tip - top, Vector((1, 0, 0.3)))


# =================== jizō (o grande e os da fileira) ===================
# Perfil do corpo, em frações da altura: (raio, altura). Sai um manto com barra na ponta, que
# afina nas pernas, abre nas mangas e fecha nos ombros e no pescoço.
JIZO_BODY = [(0.205, 0.0), (0.224, 0.03), (0.2, 0.075), (0.186, 0.3), (0.198, 0.46), (0.19, 0.555),
             (0.165, 0.615), (0.115, 0.66), (0.066, 0.69), (0.058, 0.73)]
JIZO_SMALL = [0, 1, 3, 5, 6, 7, 8, 9]              # os pequenos pulam a barra de dentro e o anel das mangas
BODY_SZ = 0.82                                     # o corpo é mais fundo dos lados que na frente
HEAD_Y, HEAD_R = 0.825, (0.132, 0.142, 0.122)      # centro e raios da cabeça (frações da altura)
BIB_PAD = 0.01


def body_r(fy):
    """Raio do corpo (fração da altura) na altura fy."""
    for (ra, ya), (rc, yc) in zip(JIZO_BODY, JIZO_BODY[1:]):
        if ya <= fy <= yc:
            return ra + (rc - ra) * (fy - ya) / (yc - ya)
    return JIZO_BODY[-1][0]


def jizo_figure(b, x, y0, z, h, n=8, wide=1.0, big=False, bib=S.LACQUER, bib_len=1.0, cap=None, pose='gassho'):
    """
    Um jizō de altura `h`, de pé em (x, y0, z), olhando para +z. `n` lados; `wide` engorda ou
    afina; `big` dá as mangas caídas, os pés, a joia e o cajado (pose 'staff'); `pose` 'gassho'
    (mãos postas) ou 'jewel' (a joia nas mãos). `bib`: material do babador; `bib_len` o
    comprimento; `cap`: material da touquinha (None = cabeça raspada).
    """
    sx = h * wide

    def front(fy):
        return z + body_r(fy) * sx * BODY_SZ

    def Y(fy):
        return y0 + fy * h

    table = JIZO_BODY if big else [JIZO_BODY[i] for i in JIZO_SMALL]
    surf(b, S.GRANITE, [ngon((x, Y(fy), z), r * sx, r * sx * BODY_SZ, n=n) for r, fy in table])
    hc = Vector((x, Y(HEAD_Y), z + 0.012 * h))
    hr = (HEAD_R[0] * sx, HEAD_R[1] * h, HEAD_R[2] * sx)
    blob(b, S.GRANITE, hc, hr, n=n, rings=6 if big else 4)

    # Braços: do ombro (por baixo do babador) ao cotovelo e às mãos diante do peito
    arm_r = [0.05 * sx, 0.046 * sx, 0.036 * sx]
    for s in (1, -1):
        sh = Vector((x + s * 0.125 * sx, Y(0.56), z))
        el = Vector((x + s * 0.2 * sx, Y(0.4), z + 0.03 * sx))
        if pose == 'staff' and s > 0:
            hand = Vector((x + 0.27 * sx, Y(0.5), z + 0.1 * sx))
        elif pose == 'gassho':
            hand = Vector((x + s * 0.035 * sx, Y(0.49), front(0.49) + 0.035 * h))
        else:
            hand = Vector((x + s * 0.04 * sx, Y(0.45), front(0.45) + 0.03 * h))
        AD.rope(b, S.GRANITE, [sh, el, hand], arm_r, n=6 if big else 4)
        if big:  # manga caída por baixo do antebraço, rente ao lado do corpo
            blob(b, S.GRANITE, (x + s * 0.19 * sx, Y(0.33), z + 0.035 * sx), (0.045 * sx, 0.12 * h, 0.085 * sx), n=8,
                 rings=4, rot=(0, 0, s * 6))
    with b.details():
        if pose == 'gassho':   # mãos postas, de pé diante do peito
            blob(b, S.GRANITE, (x, Y(0.53), front(0.5) + 0.045 * h), (0.035 * sx, 0.07 * h, 0.03 * sx), n=5, rings=3)
        else:                  # mãos em concha com a joia (hōju)
            hy, hz = Y(0.45), front(0.45) + 0.045 * h
            hx = x - 0.03 * sx if pose == 'staff' else x
            blob(b, S.GRANITE, (hx, hy, hz), (0.055 * sx, 0.028 * h, 0.042 * sx), n=6 if big else 5, rings=3)
            jy = hy + 0.015 * h
            AD.lathe(b, S.GRANITE, hx, hz, [(0.0, jy), (0.032 * h, jy + 0.02 * h), (0.035 * h, jy + 0.045 * h),
                                            (0.018 * h, jy + 0.075 * h), (0.0, jy + 0.1 * h)], n=6 if big else 5)
        if pose == 'staff':
            blob(b, S.GRANITE, (x + 0.27 * sx, Y(0.5), z + 0.1 * sx), (0.032 * sx, 0.045 * h, 0.034 * sx), n=6, rings=3)
        if big:   # dobras do manto descendo do cotovelo para a barra, na frente e nos lados
            for a_deg, fy0 in ((-28, 0.36), (0, 0.42), (28, 0.36), (-62, 0.3), (62, 0.3)):
                a = math.radians(a_deg)
                pts = []
                for fy in (fy0, fy0 * 0.6, 0.12, 0.03):
                    r = body_r(fy) * sx + 0.004
                    pts.append((x + r * math.sin(a), Y(fy), z + r * BODY_SZ * math.cos(a)))
                AD.rope(b, S.GRANITE, pts, [0.004, 0.008, 0.01, 0.011], n=4)
        if big:   # pés à mostra na barra do manto
            for s in (1, -1):
                blob(b, S.GRANITE, (x + s * 0.06 * h, y0 + 0.012 * h, front(0.0) - 0.01 * h),
                     (0.045 * h, 0.022 * h, 0.06 * h), n=6, rings=3, lat=(0, 90))
        face(b, hc, hr, h, big)

    # Babador: um pano que veste o peito e os ombros, com dobras que abrem para a barra
    a_max = 125.0
    rows = [0.0, 0.3, 0.65, 1.0] if big else [0.0, 0.5, 1.0]
    fy_top = 0.688
    P = []
    for si, s in enumerate(rows):
        row = []
        for j in range(13 if big else 9):
            a = -a_max + 2 * a_max * j / (12 if big else 8)
            k = abs(a) / a_max
            hem = 0.688 - (0.688 - (0.47 + 0.13 * k ** 1.5)) * bib_len
            fy = fy_top + (hem - fy_top) * s
            ar = math.radians(a)
            # dobras que abrem para a barra e o pano que cai por cima dos braços, nos lados
            fold = 0.012 * h * s * abs(math.sin(ar * 3.5)) + 0.045 * sx * math.sin(ar) ** 2 * min(1.0, s * 1.6)
            r = body_r(fy) * sx
            row.append((x + (r + BIB_PAD + fold) * math.sin(ar), Y(fy) - 0.003 * h * s,
                        z + (r * BODY_SZ + BIB_PAD + fold) * math.cos(ar)))
        P.append(row)
    surf(b, bib, P, closed=False, inside=(x, Y(0.6), z))
    # Barra do babador: a borda dobrada para dentro (dá a espessura do pano)
    lip = [(p[0] - (p[0] - x) * 0.06, p[1] + 0.006, z + (p[2] - z) * 0.94) for p in P[-1]]
    surf(b, bib, [lip, P[-1]], closed=False, inside=(x, Y(0.4), z))
    if big:   # fita amarrada na nuca (os da fileira ficam de costas para as tábuas)
        with b.details():
            tie = []
            for k in range(6):
                a = math.radians(a_max + (360 - 2 * a_max) * k / 5)
                r = body_r(fy_top) * sx + BIB_PAD
                tie.append((x + r * math.sin(a), Y(fy_top) - 0.004, z + r * BODY_SZ * math.cos(a)))
            AD.rope(b, bib, tie, 0.006, n=4)
    if cap:   # touquinha de tricô, com o pompom
        blob(b, cap, hc + Vector((0, 0.02 * h, -0.004 * h)), (hr[0] * 1.07, hr[1] * 1.0, hr[2] * 1.08), n=n, rings=3 if big else 2,
             lat=(-5, 90))
        blob(b, cap, hc + Vector((0, hr[1] + 0.03 * h, -0.01 * h)), (0.03 * h, 0.025 * h, 0.03 * h), n=5, rings=2)


def face(b, hc, hr, h, big):
    """Rosto sereno: olhos fechados em arco, sobrancelhas, nariz, boca e orelhas compridas."""
    def on(u, v, out=0.0):
        w = math.sqrt(max(0.0, 1 - u * u - v * v))
        return hc + Vector((u * hr[0], v * hr[1], hr[2] * w + out))

    for s in (1, -1):
        # olhos fechados: arco caído, mais grosso no meio
        eye = [(0.15, -0.03), (0.25, -0.085), (0.36, -0.1), (0.47, -0.07)] if big else [(0.17, -0.03), (0.33, -0.1), (0.48, -0.05)]
        AD.rope(b, S.DARK, [on(s * u, v, 0.002) for u, v in eye], max(0.0035, 0.006 * h), n=3)
        if big:   # sobrancelha em arco suave, entalhada em relevo
            AD.rope(b, S.GRANITE, [on(s * u, v, -0.002) for u, v in ((0.1, 0.15), (0.22, 0.22), (0.36, 0.24), (0.5, 0.19),
                                                                   (0.6, 0.11))],
                    0.007 * h, n=4)
        # orelha de lóbulo comprido, colada ao lado da cabeça
        ear = ([(-0.025, 0.035), (0.01, 0.045), (0.03, 0.02), (0.03, -0.05), (0.015, -0.095), (-0.005, -0.105), (-0.02, -0.07)]
               if big else [(-0.025, 0.035), (0.025, 0.04), (0.03, -0.05), (0.005, -0.1), (-0.02, -0.07)])
        AD.extrude(b, S.GRANITE, [(u * h, v * h) for u, v in ear],
                   (hc.x + s * hr[0] * 0.93, hc.y - 0.01 * h, hc.z - 0.012 * h), (0, 0, 1), (0, 1, 0), 0.022 * h)
    blob(b, S.GRANITE, on(0, -0.2, -0.018 * h), (0.022 * h, 0.034 * h, 0.03 * h), n=6 if big else 5, rings=3 if big else 2)
    AD.rope(b, S.DARK, [on(-0.14, -0.48, 0.001), on(0, -0.52, 0.001), on(0.14, -0.48, 0.001)], max(0.003, 0.005 * h), n=3)
    if big:   # a pinta da testa (byakugō)
        blob(b, S.GRANITE, on(0, 0.28, -0.004), (0.01, 0.01, 0.01), n=5, rings=3)


def lotus(b, x, y0, y1, z, r, rz, n=10):
    """Assento de lótus: tambor e uma volta de pétalas abertas para fora."""
    AD.lathe(b, S.GRANITE, x, z, [(r * 0.9, y0), (r * 0.95, y0 + 0.02), (r * 0.98, y1)], n=n, caps='Y')
    tilt = math.radians(36)
    h = (y1 - y0) * 1.35
    w = 2 * math.pi * r / n * 0.62
    petal = [(-w * 0.7, 0), (w * 0.7, 0), (w * 1.05, h * 0.38), (w * 0.8, h * 0.72), (0, h), (-w * 0.8, h * 0.72),
             (-w * 1.05, h * 0.38)]
    for k in range(n):
        a = (k + 0.5) * 2 * math.pi / n
        o = (x + r * 0.9 * math.sin(a), y0 + 0.006, z + rz * 0.9 * math.cos(a))
        U = (math.cos(a), 0, -math.sin(a))
        V = (math.sin(a) * math.sin(tilt), math.cos(tilt), math.cos(a) * math.sin(tilt) * rz / r)
        AD.extrude(b, S.GRANITE, petal, o, U, V, 0.02)
        # a nervura do meio da pétala, em relevo
        Vn = Vector(V).normalized()
        N = Vector(U).cross(Vn)
        base = Vector(o) + N * 0.011
        AD.rope(b, S.GRANITE, [base + Vn * (h * 0.15), base + Vn * (h * 0.8)], 0.006, n=3)


def shakujo(b, x, y0, y1, z):
    """Cajado de argolas: vara escura com ponteira e, no alto, a alça pontuda de bronze com quatro argolas."""
    AD.column(b, S.DARK, x, z, y0, y1, 0.011, n=6)
    AD.lathe(b, S.BRONZE, x, z, [(0.014, y0), (0.013, y0 + 0.05)], n=6)
    AD.lathe(b, S.BRONZE, x, z, [(0.012, y1 - 0.02), (0.018, y1), (0.012, y1 + 0.02)], n=6)
    c = Vector((x, y1 + 0.07, z))
    loop = []
    for k in range(11):
        a = math.pi * 2 * k / 10
        ry = 0.075 if math.sin(a) > 0 else 0.05
        loop.append(c + Vector((0.05 * math.cos(a) * (1 - 0.35 * max(0, math.sin(a))), ry * math.sin(a), 0)))
    AD.rope(b, S.BRONZE, loop, 0.006, n=4)
    AD.lathe(b, S.BRONZE, x, z, [(0.0, y1 + 0.135), (0.012, y1 + 0.155), (0.0, y1 + 0.185)], n=5)
    for s in (1, -1):
        for dy in (0.0, -0.035):
            rc = c + Vector((s * 0.052, dy - 0.005, 0))
            ring = [rc + Vector((0.018 * math.cos(2 * math.pi * k / 6), 0.018 * math.sin(2 * math.pi * k / 6), 0)) for k in range(7)]
            AD.rope(b, S.BRONZE, ring, 0.004, n=3)


def build_jizo():
    b = Building('jizo')
    base_h = 0.2
    # Base: bloco bruto de seis lados, mais largo embaixo, e o assento de lótus em cima
    loft(b, S.STONE, [ngon((0, 0, 0), 0.36, 0.31, n=6), ngon((0.01, 0.07, 0), 0.355, 0.305, n=6, turn=0.52),
                      ngon((0.01, 0.12, 0), 0.32, 0.27, n=6, turn=0.53)], caps='Y')
    lotus(b, 0, 0.12, base_h, 0.0, 0.2, 0.17, n=12)
    # Musgo: almofadas baixas que transbordam da borda da base e uma no chão, ao pé dela
    for (x, y, z), r, h, n in (((-0.22, 0.07, -0.17), 0.1, 0.055, 6), ((0.25, 0.06, 0.1), 0.085, 0.06, 6),
                               ((-0.27, 0.0, 0.22), 0.12, 0.045, 6)):
        blob(b, MOSS, (x, y, z), (r, h, r * 0.8), n=n, rings=3, lat=(0, 90))

    jizo_figure(b, 0, base_h, 0, 0.8, n=12, big=True, pose='staff')
    with b.details():
        shakujo(b, 0.27 * 0.8, 0.12, 0.98, 0.1 * 0.8)
        pebbles(b, 0.47, 0.12, 0.0, [(0.1, 0.075), (0.075, 0.055), (0.05, 0.045)])
        pebbles(b, -0.46, -0.05, 0.0, [(0.07, 0.05)])
        cup(b, -0.12, 0.12, 0.22)
        cup(b, 0.1, 0.12, 0.23, r=0.026)
        pinwheel(b, 0.42, 0.0, 0.3, spin=0.3)

    # Colisão: um prisma só, do chão ao topo da cabeça, entre a base e o corpo (as pedrinhas não
    # seguram ninguém). Sem o degrau baixo da base: ver NO_LOW_STEP
    b.col_prism([(p[0], p[2]) for p in ngon((0, 0, 0), 0.3, 0.26, n=6)], 0, base_h + 0.8)
    return b


# =================== fileira de jizō ===================
ROW = [(-0.86, 0.62, 1.0), (-0.44, 0.5, 1.12), (0.0, 0.75, 0.95), (0.43, 0.56, 1.05), (0.85, 0.68, 1.0)]  # (x, altura, largura)
ROW_LOOK = [dict(cap=S.LACQUER, pose='gassho'), dict(bib_len=0.8, pose='gassho'),
            dict(bib_len=1.05, pose='jewel'), dict(bib=S.CLOTH, cap=S.CLOTH, pose='jewel'),
            dict(bib_len=0.9, cap=S.LACQUER, pose='gassho')]
SLAB = (1.3, 0.18, -0.46, 0.46)    # meia largura, altura, fundo e frente da laje
SHED_X, SHED_Z0, SHED_Z1 = 1.1, -0.33, 0.2   # eixo dos pilaretes do abrigo
SHED_ROOF = (-0.45, 1.32, 0.35, 1.08)        # telhadinho: (z, y) do fundo e da frente (face de cima)
ROW_STONE = 0.035                            # pedrinha sob cada jizō


def build_jizo_row():
    b = Building('jizo-row')
    sx, sh, sz0, sz1 = SLAB
    stone_block(b, S.GRANITE, (-sx, 0, sz0), (sx, sh, sz1), 0.03)
    for i, ((x, h, wide), look) in enumerate(zip(ROW, ROW_LOOK)):
        z = -0.02 + 0.02 * (i % 2)
        loft(b, S.STONE, [ngon((x, sh - 0.01, z), 0.17 * wide * h / 0.6, 0.14 * wide * h / 0.6, n=6, turn=0.2 * i),
                          ngon((x, sh + ROW_STONE, z), 0.15 * wide * h / 0.6, 0.12 * wide * h / 0.6, n=6, turn=0.2 * i + 0.1)],
             caps='Y')
        jizo_figure(b, x, sh + ROW_STONE, z, h - ROW_STONE, n=7, wide=wide, **look)

    # Abrigo: tábuas no fundo, quatro pilaretes, duas travessas inclinadas e o telhadinho de uma água
    zb, yb, zf, yf = SHED_ROOF
    slope = (yf - yb) / (zf - zb)

    def under(z):                     # altura da face de baixo do telhado em z
        return yb + slope * (z - zb) - 0.05

    def top(z):                       # altura da face de cima do telhado em z
        return yb + slope * (z - zb)

    b.box(S.WOOD, (-SHED_X, sh, SHED_Z0 - 0.02), (SHED_X, 1.02, SHED_Z0 + 0.02), faces='zZY')
    for s in (1, -1):
        for z in (SHED_Z0, SHED_Z1):
            b.post(s * SHED_X, z, sh, under(z) + 0.01, size=0.08, col=False, shape='chamfer')
        b.beam(S.DARK, (s * SHED_X, under(zb + 0.06) - 0.03, zb + 0.06), (s * SHED_X, under(zf - 0.06) - 0.03, zf - 0.06), 0.06, 0.06, bottom=False)
    # Travessa de cima do fundo e a da frente, que levam os caibros
    b.box(S.DARK, (-SHED_X - 0.05, 0.98, SHED_Z0 - 0.04), (SHED_X + 0.05, 1.05, SHED_Z0 + 0.04), along='x', faces='xXyzZ')
    zf_b = SHED_Z1
    b.box(S.DARK, (-SHED_X - 0.05, under(zf_b) - 0.07, zf_b - 0.04), (SHED_X + 0.05, under(zf_b) + 0.005, zf_b + 0.04),
          along='x', faces='xXyzZ')
    rx = SHED_X + 0.16
    facet(b, S.SHINGLE, [(zb, yb, rx), (zf, yf, rx), (zf, yf - 0.05, rx), (zb, yb - 0.05, rx)], skip=(2,))
    b.quad(S.DARK, [(-rx, yb - 0.05, zb), (rx, yb - 0.05, zb), (rx, yf - 0.05, zf), (-rx, yf - 0.05, zf)], out=(0, -1, 0))
    # Tábua do beiral na frente e capa na borda de trás
    b.box(S.DARK, (-rx - 0.01, yf - 0.075, zf - 0.005), (rx + 0.01, yf + 0.008, zf + 0.025), along='x', faces='xXyYZ')
    b.box(S.DARK, (-rx - 0.01, yb - 0.06, zb - 0.03), (rx + 0.01, yb + 0.025, zb + 0.04), along='x', faces='xXyYz')
    with b.details():
        # Mata-juntas nas tábuas do fundo
        for k in range(7):
            xk = -SHED_X + 0.11 + k * (2 * SHED_X - 0.22) / 6
            b.box(S.DARK, (xk - 0.018, sh, SHED_Z0 + 0.02), (xk + 0.018, 0.98, SHED_Z0 + 0.04), faces='xXZ')
        # Fiadas de lasca em degrau na água do telhadinho
        for k in range(1, 5):
            z = zb + (zf - zb) * k / 5
            y = top(z)
            b.quad(S.SHINGLE, [(-rx, y, z), (rx, y, z), (rx, y + 0.018, z - 0.004), (-rx, y + 0.018, z - 0.004)], out=(0, 0.3, 1))
            b.quad(S.SHINGLE, [(-rx, y + 0.018, z - 0.004), (rx, y + 0.018, z - 0.004), (rx, top(z - 0.06), z - 0.06),
                               (-rx, top(z - 0.06), z - 0.06)], out=(0, 1, 0.3))
        # Caibros por baixo
        for k in range(8):
            xk = -rx + 0.1 + k * (2 * rx - 0.2) / 7
            b.beam(S.DARK, (xk, under(SHED_Z0) - 0.02, SHED_Z0), (xk, under(zf - 0.02) - 0.02, zf - 0.02), 0.035, 0.04,
                   ends=False)
        # Corda com tiras de papel sob o beiral, entre os pilaretes da frente
        ry = under(SHED_Z1) - 0.09
        rz = SHED_Z1 + 0.06
        pts = [(-SHED_X + 0.05 + (2 * SHED_X - 0.1) * k / 8, 0.0, rz) for k in range(9)]
        pts = [(px, ry - 0.06 * (1 - (px / SHED_X) ** 2), pz) for px, _, pz in pts]
        AD.rope(b, S.THATCH, pts, 0.018, n=4, twist=2.0)
        for px in (-0.66, -0.22, 0.22, 0.66):
            py = ry - 0.06 * (1 - (px / SHED_X) ** 2)
            AD.shide(b, px - 0.015, py - 0.012, rz + 0.012, length=0.13, width=0.03)
        # Oferendas na beira da laje: copinhos, vaso de flores, pedrinhas e cata-ventos
        for i, (x, h, wide) in enumerate(ROW):
            cup(b, x + 0.05 * (1 if i % 2 else -1), sh, 0.3, r=0.026, h=0.026, n=5)
        vase_with_branch(b, 1.12, sh, 0.32, h=0.1, seed=1.3)
        vase_with_branch(b, -1.12, sh, 0.32, h=0.1, seed=0.4)
        pebbles(b, -0.22, 0.25, sh, [(0.05, 0.04), (0.035, 0.03), (0.025, 0.025)])
        pinwheel(b, -0.64, sh, 0.22, h=0.26, r=0.045, spin=0.5)
        pinwheel(b, 0.22, sh, 0.25, h=0.24, r=0.045, spin=1.1)

    # Colisão: um bloco do tamanho da laje, do chão ao beiral, e a cunha do telhadinho em cima
    # (ela sobe pulando no telhado, a 1,1 m). Sem o degrau baixo da laje: ver NO_LOW_STEP
    b.col_box((-sx, 0, sz0), (sx, yf, sz1))
    b.col_ramp((0, yb, sz0), '+z', 2 * sx, zf - sz0, bottom_y=yf)
    return b


# =================== hokora ===================
PED_H = 0.5                      # pedestal de pedra
FLOOR_Y = 0.57                   # topo do estrado de madeira
BODY = (-0.3, -0.27, 0.3, 0.13)  # casinha (x0, z0, x1, z1)
PORCH_Z = 0.34                   # eixo dos pilaretes da frente
PLATE_Y = 1.45                   # topo das paredes
ROOF_PITCH = 38
OFFER_Z = 0.64                   # frente da laje de oferendas
# Telhado do oratório: os mesmos números de antes (a colisão sai das medidas que ele devolve)
ROOF_KW = dict(axis='x', pitch=math.radians(ROOF_PITCH), sag=0.22, lift=0.05, overhang=0.22, verge=0.17,
               thickness=0.07, ridge=(0.12, 0.08), gable_mat=S.DARK, lip=0.0, col=False)
DOOR_X, DOOR_Y0, DOOR_Y1 = 0.22, FLOOR_Y + 0.12, PLATE_Y - 0.13


class RoofShape:
    """
    A forma do telhado de duas águas (cumeeira em x) como Building.roof a calcula, para desenhar
    por cima dele (fiadas, beiral em camadas, chigi). Só leitura: não mexe no telhado.
    """

    def __init__(self, rect, plate_y, preset, kw):
        o = dict(preset)
        o.update(kw)
        x0, z0, x1, z1 = rect
        self.cx, self.cz = (x0 + x1) / 2, (z0 + z1) / 2
        wx, wz = (x1 - x0) / 2, (z1 - z0) / 2
        self.th, ov = o['thickness'], o['overhang']
        self.sag, self.lift = o['sag'], o['lift']
        self.ez, self.ex = wz + ov, wx + o['verge']
        self.rise = math.tan(o['pitch']) * self.ez
        self.tw = ov / self.ez
        self.eave_y = plate_y + self.th - self.prof(self.tw)
        self.k = min(o.get('corner_span', 1.6), self.ex * 0.8) / self.ex
        self.xg = self.ex - o['verge']

    def prof(self, t):
        return self.rise * ((1 - self.sag) * t + self.sag * t * t)

    def y(self, t):
        return self.eave_y + self.prof(t)

    def pt(self, sgn, f, t, drop=0.0):
        curl = 0.0
        if self.lift > 0 and t < self.tw:
            c = max(0.0, (abs(f) - (1 - self.k)) / self.k)
            curl = self.lift * c * c * (1 - t / self.tw) ** 2
        return Vector((self.cx + f * self.ex, self.y(t) + curl - drop, self.cz + sgn * self.ez * (1 - t)))


def shingle_courses(b, R, ts, h=0.016, depth=0.05):
    """Fiadas de casca de cipreste em degrau nas duas águas, nas alturas `ts` da subida."""
    fs_eave = [-1, -0.8, -0.6, -0.2, 0.2, 0.6, 0.8, 1]
    for sgn in (1, -1):
        for t in ts:
            fs = fs_eave if t < R.tw else [-1, 1]
            for f0, f1 in zip(fs, fs[1:]):
                pa, pc = R.pt(sgn, f0, t), R.pt(sgn, f1, t)
                fm = (f0 + f1) / 2
                along = (R.pt(sgn, fm, t + 0.02) - R.pt(sgn, fm, t)).normalized()
                nrm = along.cross(Vector((1, 0, 0)))
                if nrm.y < 0:
                    nrm = -nrm
                up = nrm * h
                b.quad(S.SHINGLE, [pa, pc, pc + up, pa + up], out=-along)
                b.quad(S.SHINGLE, [pa + up, pc + up, R.pt(sgn, f1, t + depth / R.ez) + up * 0.2,
                                   R.pt(sgn, f0, t + depth / R.ez) + up * 0.2], out=nrm)


def thick_eave(b, R, extra=0.03, inset=0.014):
    """Beiral grosso em camadas: uma segunda fiada de casca por baixo da borda, um pouco recuada."""
    fs = [-1, -0.8, -0.6, -0.2, 0.2, 0.6, 0.8, 1]
    for sgn in (1, -1):
        for f0, f1 in zip(fs, fs[1:]):
            a0, a1 = R.pt(sgn, f0, 0, R.th), R.pt(sgn, f1, 0, R.th)
            back = Vector((0, 0, -sgn * inset))
            b0, b1 = a0 + back - Vector((0, extra, 0)), a1 + back - Vector((0, extra, 0))
            b.quad(S.SHINGLE, [a0 + back, a1 + back, b1, b0], out=(0, 0, sgn))
            deep = Vector((0, 0, -sgn * 0.05))
            b.quad(S.SHINGLE, [b0, b1, b1 + deep, b0 + deep], out=(0, -1, 0))
        for s in (1, -1):   # pontas do beiral grosso
            f = s
            a = R.pt(sgn, f, 0, R.th) + Vector((0, 0, -sgn * inset))
            bb = a - Vector((0, extra, 0))
            b.quad(S.SHINGLE, [a, bb, bb + Vector((0, 0, -sgn * 0.05)), a + Vector((0, 0, -sgn * 0.05))], out=(s, 0, 0))


def chigi(b, R, s, w=0.05, ext=0.24, depth=0.026):
    """
    Tábuas cruzadas (chigi) na empena do lado `s`: as tábuas das beiradas continuam acima da
    cumeeira e se cruzam, com a ponta cortada a prumo.
    """
    x = s * (R.ex - 0.004)
    for sgn in (1, -1):
        p0 = R.pt(sgn, s, 0.5)
        p1 = R.pt(sgn, s, 1.0)
        d = (p1 - p0).normalized()
        tip = p1 + d * ext
        n = Vector((0, -d.z, d.y))
        if n.y < 0:
            n = -n
        lo0, hi0 = p0 - n * (w * 0.5), p0 + n * (w * 0.5)
        lo1 = tip - n * (w * 0.5)
        # corte a prumo: a ponta de cima fica no mesmo z da de baixo
        k = (lo1.z - hi0.z) / d.z
        hi1 = hi0 + d * k
        pts = [lo0, lo1, hi1, hi0]
        AD.extrude(b, S.DARK, [(p.z, p.y) for p in pts], (x, 0, 0), (0, 0, 1), (0, 1, 0), depth)
        # ponteira de bronze
        AD.extrude(b, S.BRONZE, [(p.z, p.y) for p in (lo1 - d * 0.03, lo1, hi1, hi1 - d * 0.03)], (x, 0, 0), (0, 0, 1),
                   (0, 1, 0), depth + 0.006)


def suzu(b, x, z, top, low):
    """Sino (suzu) de bronze pendurado, com a corda trançada vermelha e branca descendo dele."""
    b.box(S.DARK, (x - 0.005, top - 0.05, z - 0.005), (x + 0.005, top, z + 0.005), faces='xXzZ')
    yc = top - 0.05 - 0.04
    blob(b, S.BRONZE, (x, yc, z), (0.042, 0.04, 0.042), n=6, rings=4)
    AD.lathe(b, S.BRONZE, x, z, [(0.0, yc + 0.035), (0.012, yc + 0.045), (0.0, yc + 0.055)], n=5)
    b.quad(S.DARK, [(x - 0.03, yc - 0.012, z + 0.041), (x + 0.03, yc - 0.012, z + 0.041),
                    (x + 0.03, yc - 0.004, z + 0.041), (x - 0.03, yc - 0.004, z + 0.041)], out=(0, 0, 1))
    y0 = yc - 0.045
    for k, mat in enumerate((S.LACQUER, S.PAPER)):
        pts = []
        for i in range(13):
            t = i / 12
            a = k * math.pi + t * 7 * math.pi
            pts.append((x + 0.007 * math.cos(a), y0 - (y0 - low) * t, z + 0.007 * math.sin(a)))
        AD.rope(b, mat, pts, 0.0085, n=3, twist=3.0)
    AD.lathe(b, S.LACQUER, x, z, [(0.012, low), (0.022, low - 0.05), (0.0, low - 0.07)], n=5)


def build_hokora():
    b = Building('hokora')
    x0, z0, x1, z1 = BODY
    # Pedestal: soco lavrado, duas fiadas de pedras aparelhadas (juntas desencontradas) e a laje de cima
    stone_block(b, S.GRANITE, (-0.5, 0, -0.46), (0.5, 0.09, 0.47), 0.025)
    for (ya, yc), xs in (((0.09, 0.27), (-0.47, -0.14, 0.18, 0.47)), ((0.27, 0.44), (-0.46, 0.02, 0.46))):
        for i, (xa, xc) in enumerate(zip(xs, xs[1:])):
            j = math.sin(7.3 * xa + 3.1 * ya)
            stone_block(b, S.STONE, (xa, ya, -0.43 + 0.01 * j), (xc, yc, 0.44 - 0.008 * j), 0.022, jit=0.006 * j)
    stone_block(b, S.GRANITE, (-0.47, 0.44, -0.44), (0.47, PED_H, 0.46), 0.018)
    # Estrado, casinha e cunhais
    b.box(S.DARK, (-0.44, PED_H, -0.4), (0.44, FLOOR_Y, 0.43), along='x', faces='xXzZY')
    b.box(S.WOOD, (x0, FLOOR_Y, z0), (x1, PLATE_Y, z1), faces='xXzZ')
    for x in (x0, x1):
        for z in (z0, z1):
            b.post(x, z, FLOOR_Y, PLATE_Y, size=0.06, col=False, shape='chamfer')
        # Pilarete do alpendre, redondo, com o pé de bronze e o bloco de apoio em cima
        b.post(x, PORCH_Z, FLOOR_Y, PLATE_Y - 0.06, size=0.05, col=False, shape='round')
        # Viga lateral que leva o telhado até os pilaretes da frente
        b.box(S.DARK, (x - 0.03, PLATE_Y - 0.07, z0 - 0.04), (x + 0.03, PLATE_Y, PORCH_Z + 0.04), along='z', faces='xXyzZ')
        b.panel((x, z0 + 0.1), (x, z1 - 0.1), FLOOR_Y + 0.3, PLATE_Y - 0.2, 'lattice', offset=0.012)
    # Lintel do alpendre, com as pontas passando dos pilaretes (encapadas de bronze)
    b.box(S.DARK, (x0 - 0.07, PLATE_Y - 0.07, PORCH_Z - 0.025), (x1 + 0.07, PLATE_Y, PORCH_Z + 0.025), along='x', faces='xXyzZ')
    b.quad(S.DARK, [(x0, PLATE_Y - 0.005, z1), (x1, PLATE_Y - 0.005, z1), (x1, PLATE_Y - 0.005, PORCH_Z),
                    (x0, PLATE_Y - 0.005, PORCH_Z)], out=(0, -1, 0))   # forro do alpendre
    # Faixas (nageshi) em volta da casinha, no pé e no alto das paredes
    for ya, yc in ((FLOOR_Y, FLOOR_Y + 0.06), (PLATE_Y - 0.12, PLATE_Y - 0.07)):
        b.box(S.DARK, (x0 - 0.012, ya, z0 - 0.012), (x1 + 0.012, yc, z1 + 0.012), along='x', faces='xXzZY')
    # Escadinha com as pernas laterais
    b.box(S.WOOD, (-0.18, FLOOR_Y, z1), (0.18, FLOOR_Y + 0.06, z1 + 0.17), along='x', faces='xXYZ')
    b.box(S.WOOD, (-0.18, FLOOR_Y + 0.06, z1), (0.18, FLOOR_Y + 0.12, z1 + 0.085), along='x', faces='xXYZ')
    for s in (1, -1):
        AD.extrude(b, S.DARK, [(0.0, 0.0), (0.18, 0.0), (0.18, 0.075), (0.09, 0.075), (0.09, 0.135), (0.0, 0.135)],
                   (s * 0.195, FLOOR_Y, z1), (0, 0, 1), (0, 1, 0), 0.025)

    # Portinhas de treliça: fundo escuro, batente, duas folhas com almofada embaixo e treliça em cima
    zd = z1 + 0.003
    b.quad(S.DARK, [(-DOOR_X, DOOR_Y0, zd), (DOOR_X, DOOR_Y0, zd), (DOOR_X, DOOR_Y1, zd), (-DOOR_X, DOOR_Y1, zd)], out=(0, 0, 1))
    for s in (1, -1):
        xa, xc = sorted((s * DOOR_X, s * (DOOR_X + 0.03)))
        b.box(S.DARK, (xa, DOOR_Y0 - 0.02, z1), (xc, DOOR_Y1 + 0.03, z1 + 0.035), faces='xXyYZ')
    b.box(S.DARK, (-DOOR_X - 0.02, DOOR_Y1, z1), (DOOR_X + 0.02, DOOR_Y1 + 0.04, z1 + 0.04), along='x', faces='xXyYZ')
    b.box(S.DARK, (-DOOR_X - 0.02, DOOR_Y0 - 0.03, z1), (DOOR_X + 0.02, DOOR_Y0, z1 + 0.04), along='x', faces='xXYZ')
    mid_y = DOOR_Y0 + (DOOR_Y1 - DOOR_Y0) * 0.32
    with b.details():
        for s in (1, -1):
            xa, xc = sorted((0.0, s * (DOOR_X - 0.012)))
            zf = z1 + 0.008
            for ya, yc in ((DOOR_Y0, DOOR_Y0 + 0.03), (mid_y - 0.015, mid_y + 0.015), (DOOR_Y1 - 0.03, DOOR_Y1)):
                b.box(S.WOOD, (xa, ya, zf), (xc, yc, zf + 0.022), along='x', faces='xXyYZ')
            for xs_ in (xa, xc - 0.025):
                b.box(S.WOOD, (xs_, DOOR_Y0, zf), (xs_ + 0.025, DOOR_Y1, zf + 0.024), faces='xXyYZ')
            b.quad(S.WOOD, [(xa, DOOR_Y0 + 0.03, zf + 0.01), (xc, DOOR_Y0 + 0.03, zf + 0.01), (xc, mid_y - 0.015, zf + 0.01),
                            (xa, mid_y - 0.015, zf + 0.01)], out=(0, 0, 1))
            for k in range(1, 4):   # treliça: três montantes e quatro travessas finas
                xk = xa + 0.025 + (xc - xa - 0.05) * k / 4
                b.box(S.WOOD, (xk - 0.006, mid_y + 0.015, zf + 0.004), (xk + 0.006, DOOR_Y1 - 0.03, zf + 0.016), faces='xXZ')
            for k in range(1, 5):
                yk = mid_y + 0.015 + (DOOR_Y1 - 0.03 - mid_y - 0.015) * k / 5
                b.box(S.WOOD, (xa + 0.025, yk - 0.006, zf + 0.004), (xc - 0.025, yk + 0.006, zf + 0.016), along='x', faces='yYZ')
            # Ferragens: dobradiças de ferro na folha de fora e o puxador de bronze no encontro das folhas
            xo = s * (DOOR_X - 0.012)
            for yh in (DOOR_Y0 + 0.08, DOOR_Y1 - 0.08):
                b.box(S.DARK, (min(xo, xo - s * 0.07), yh - 0.012, zf + 0.024), (max(xo, xo - s * 0.07), yh + 0.012, zf + 0.03),
                      along='x', faces='xXyYZ')
            AD.extrude(b, S.BRONZE, [(0.018 * math.cos(2 * math.pi * k / 6), 0.018 * math.sin(2 * math.pi * k / 6)) for k in range(6)],
                       (s * 0.03, mid_y, zf + 0.03), (1, 0, 0), (0, 1, 0), 0.008)
        # Pé de bronze e bloco de apoio dos pilaretes, ponteiras do lintel
        for x in (x0, x1):
            AD.lathe(b, S.BRONZE, x, PORCH_Z, [(0.036, FLOOR_Y), (0.034, FLOOR_Y + 0.05), (0.028, FLOOR_Y + 0.06)], n=6, caps='Y')
            AD.block(b, S.DARK, (x, PLATE_Y - 0.07, PORCH_Z), 0.045, 0.045, 0.04, taper_h=0.02, top=False)
            sx_ = 1 if x > 0 else -1
            b.box(S.BRONZE, (min(x + sx_ * 0.045, x + sx_ * 0.075), PLATE_Y - 0.075, PORCH_Z - 0.03),
                  (max(x + sx_ * 0.045, x + sx_ * 0.075), PLATE_Y + 0.005, PORCH_Z + 0.03), along='x', faces='xXyYzZ')
        # Mata-juntas no fundo
        for xk in (-0.15, 0.0, 0.15):
            b.box(S.DARK, (xk - 0.015, FLOOR_Y + 0.06, z0 - 0.014), (xk + 0.015, PLATE_Y - 0.12, z0), faces='xXz')
        # Moldura escura das janelas de treliça dos lados
        for x in (x0, x1):
            s = 1 if x > 0 else -1
            xo = x + s * 0.02
            for (za, ya), (zc, yc) in ((((z0 + 0.1, FLOOR_Y + 0.3), (z1 - 0.1, FLOOR_Y + 0.3))),
                                       (((z0 + 0.1, PLATE_Y - 0.2), (z1 - 0.1, PLATE_Y - 0.2))),
                                       (((z0 + 0.1, FLOOR_Y + 0.3), (z0 + 0.1, PLATE_Y - 0.2))),
                                       (((z1 - 0.1, FLOOR_Y + 0.3), (z1 - 0.1, PLATE_Y - 0.2)))):
                b.beam(S.DARK, (xo, ya, za), (xo, yc, zc), 0.03, 0.03)

    R = RoofShape((x0, z0, x1, PORCH_Z), PLATE_Y, S.ROOF_SHINGLE, ROOF_KW)
    roof = b.roof((x0, z0, x1, PORCH_Z), PLATE_Y, S.ROOF_SHINGLE, detail=True, rafter=(0.026, 0.032, 0.11),
                  **ROOF_KW)
    if abs(R.y(0) - roof['eave_y']) > 1e-6:
        print(f'ROADSIDE_SHRINE AVISO peca=hokora a forma do telhado desenhada por cima não bate com a do kit '
              f'({R.y(0):.3f} != {roof["eave_y"]:.3f})')
    ry = roof['ridge_y']
    # Roletes (katsuogi) deitados sobre a cumeeira, com as pontas de bronze, e as tábuas cruzadas
    for x in (-0.17, 0.17):
        a, c = Vector((x, ry + 0.022, R.cz - 0.11)), Vector((x, ry + 0.022, R.cz + 0.11))
        AD.rope(b, S.DARK, [a, c], 0.03, n=7, caps=True)
        with b.details():
            for e in (a, c):
                d = (c - a).normalized() * (0.025 if e is a else -0.025)
                AD.rope(b, S.BRONZE, [e - d * 0.1, e + d], 0.032, n=7, caps=True)
    for s in (1, -1):
        chigi(b, R, s)
    with b.details():
        shingle_courses(b, R, [0.12, 0.32, 0.52, 0.72])
        thick_eave(b, R)
        for s in (1, -1):
            # Montante da empena e o enfeite de bronze (gegyo) pendurado sob a cumeeira
            xg = s * (R.xg + 0.006)
            b.box(S.DARK, (xg - 0.012, PLATE_Y, R.cz - 0.025), (xg + 0.012, R.y(1) - 0.04, R.cz + 0.025), faces='xXzZ')
            w, d = 0.075, 0.075
            prof = [(-w, 0.0), (-w * 0.7, -d * 0.35), (-w * 0.35, -d * 0.47), (0.0, -d), (w * 0.35, -d * 0.47),
                    (w * 0.7, -d * 0.35), (w, 0.0)]
            AD.extrude(b, S.BRONZE, prof, (s * (R.xg + 0.025), R.y(1) - 0.035, R.cz), (0, 0, 1), (0, 1, 0), 0.016)

        # Corda de palha entre os pilaretes, dois fios torcidos, com três tiras de papel
        cy, rz = PLATE_Y - 0.12, PORCH_Z + 0.05
        xe = x1 - 0.03

        def rope_c(t):
            return Vector((t * xe, cy - 0.07 * (1 - t * t), rz))
        for ph in (0.0, math.pi):
            pts = []
            for i in range(13):
                t = -1 + 2 * i / 12
                a = ph + t * 5 * math.pi
                pts.append(rope_c(t) + Vector((0, math.cos(a), math.sin(a))) * 0.011)
            AD.rope(b, S.THATCH, pts, [0.013 + 0.007 * (1 - (-1 + 2 * i / 12) ** 2) for i in range(13)], n=5, twist=1.5)
        for t in (-0.55, 0.0, 0.55):
            c = rope_c(t)
            AD.shide(b, c.x - 0.014, c.y - 0.012, c.z + 0.012, length=0.16, width=0.028)
        suzu(b, 0.0, PORCH_Z - 0.06, PLATE_Y - 0.005, FLOOR_Y + 0.33)

    # Laje de oferendas no chão: vasos de ramos, garrafinhas e a bandejinha com arroz e o copinho
    stone_block(b, S.GRANITE, (-0.32, 0, 0.44), (0.32, 0.13, OFFER_Z), 0.018)
    with b.details():
        top = 0.13
        for s in (1, -1):
            vase_with_branch(b, s * 0.24, top, 0.55, seed=1.7 if s > 0 else 0.2)
            AD.lathe(b, S.PLASTER, s * 0.13, 0.57, [(0.022, top), (0.034, top + 0.035), (0.03, top + 0.06), (0.012, top + 0.085),
                                                    (0.01, top + 0.1), (0.014, top + 0.11)], n=5, caps='Y')
        b.box(S.WOOD, (-0.07, top, 0.49), (0.07, top + 0.04, 0.6), faces='xXzZY')
        blob(b, S.PLASTER, (-0.02, top + 0.04, 0.545), (0.035, 0.03, 0.035), n=6, rings=3, lat=(0, 90))
        cup(b, 0.035, top + 0.04, 0.545, r=0.024, h=0.022)

    # Colisão: um bloco do chão ao beiral, que na frente cobre a laje de oferendas (sem degrau
    # baixo: NO_LOW_STEP), duas cunhas de 42° no lugar do telhado, cobrindo o bloco todo, e o
    # calço sobre a cumeeira (ver NO_HANG)
    eave, ridge = roof['eave_y'], roof['ridge_y']
    back = (z0 + PORCH_Z) / 2 - roof['half'][1] + 0.03
    cz = (back + OFFER_Z) / 2
    b.col_box((-0.5, 0, back), (0.5, eave, OFFER_Z))
    for d in ('+z', '-z'):
        b.col_ramp((0, ridge, cz), d, 1.0, OFFER_Z - cz, bottom_y=eave)
    ridge_block(b, 0, ridge, cz)
    return b


# =================== komainu ===================
PED = 0.66      # topo do pedestal
DOG_HALF = 0.27       # colisão do cão: meia largura
DOG_SHOULDER = 1.2    # colisão do cão: até onde vai o bloco (acima disso, cunhas)
DOG_RIDGE = 1.56      # colisão do cão: aresta das cunhas, pouco abaixo do topo da juba (1,60)
DOG_Z = 0.035   # o cão fica um pouco à frente do centro (a cauda sobra para trás)
ROCK = 0.045    # pedra bruta sob o cão, em cima da mesa do pedestal


def shaft_z(y, front=True):
    """z da face da frente (ou de trás) do fuste do pedestal na altura y (ele afina para cima)."""
    z = 0.54 - 0.03 * (y - 0.22) / 0.28
    return z if front else -z


def shaft_x(y):
    return 0.36 - 0.03 * (y - 0.22) / 0.28


def build_komainu():
    b = Building('komainu')
    # Pedestal: degrau, rodapé, fuste afunilado com quadros em relevo, cornija e mesa
    stone_block(b, S.GRANITE, (-0.5, 0, -0.68), (0.5, 0.16, 0.68), 0.03)
    stone_block(b, S.GRANITE, (-0.4, 0.16, -0.58), (0.4, 0.22, 0.58), 0.02)
    loft(b, S.GRANITE, [rect_ring(0.22, -0.36, 0.36, -0.54, 0.54), rect_ring(0.5, -0.33, 0.33, -0.51, 0.51)])
    stone_block(b, S.GRANITE, (-0.37, 0.5, -0.55), (0.37, 0.56, 0.55), 0.015)
    stone_block(b, S.GRANITE, (-0.39, 0.56, -0.58), (0.39, PED, 0.58), 0.025)
    # Pedra bruta sob o cão
    loft(b, S.STONE, [ngon((0, PED - 0.005, DOG_Z - 0.02), 0.31, 0.48, n=9, turn=0.3),
                      ngon((0.01, PED + ROCK, DOG_Z - 0.02), 0.27, 0.44, n=9, turn=0.42)], caps='Y')
    with b.details():
        # Quadros em relevo nas quatro faces do fuste, com uma flor de ameixa na frente
        ya, yc = 0.27, 0.45
        for front in (True, False):
            s = 1 if front else -1
            pts = [(-0.26, ya), (0.26, ya), (0.25, yc), (-0.25, yc)]
            P = [Vector((px, py, shaft_z(py, front) + s * 0.012)) for px, py in pts]
            for p, q in zip(P, P[1:] + P[:1]):
                b.beam(S.GRANITE, p, q, 0.028, 0.024, ends=False)
        for s in (1, -1):
            pts = [(-0.44, ya), (0.44, ya), (0.43, yc), (-0.43, yc)]
            P = [Vector((s * (shaft_x(py) + 0.012), py, pz)) for pz, py in pts]
            for p, q in zip(P, P[1:] + P[:1]):
                b.beam(S.GRANITE, p, q, 0.028, 0.024, ends=False)
        nrm = Vector((0, 0.03 / 0.28, 1)).normalized()
        V = Vector((0, 1, -0.03 / 0.28)).normalized()
        yc_ = (ya + yc) / 2
        center = Vector((0, yc_, shaft_z(yc_))) + nrm * 0.008
        petal = [(0.025 * math.cos(2 * math.pi * k / 7), 0.025 * math.sin(2 * math.pi * k / 7)) for k in range(7)]
        for k in range(5):
            a = math.pi / 2 + 2 * math.pi * k / 5
            AD.extrude(b, S.GRANITE, petal, center + Vector((math.cos(a) * 0.046, 0, 0)) + V * (math.sin(a) * 0.046),
                       (1, 0, 0), V, 0.016)
        AD.extrude(b, S.GRANITE, [(0.015 * math.cos(2 * math.pi * k / 6), 0.015 * math.sin(2 * math.pi * k / 6)) for k in range(6)],
                   center + nrm * 0.012, (1, 0, 0), V, 0.016)

    y0 = PED + ROCK

    def P(x, y, z):
        return Vector((x, y0 + y, DOG_Z + z))

    # Tronco sentado: garupa larga atrás, peito alto na frente
    stack(b, S.GRANITE, [(y0 + y, DOG_Z + zc, rx, rz) for y, zc, rx, rz in
                         ((0.0, -0.13, 0.17, 0.22), (0.1, -0.12, 0.2, 0.25), (0.26, -0.06, 0.2, 0.22), (0.42, 0.0, 0.18, 0.18),
                          (0.54, 0.04, 0.15, 0.14), (0.6, 0.05, 0.1, 0.09))], n=10)
    # Coxas dobradas e patas de trás
    for s in (1, -1):
        blob(b, S.GRANITE, P(s * 0.15, 0.15, -0.12), (0.1, 0.15, 0.19), n=8, rings=5, rot=(-20, 0, s * -8))
        blob(b, S.GRANITE, P(s * 0.19, 0.035, 0.07), (0.06, 0.04, 0.1), n=6, rings=3)
    # Patas da frente: a esquerda reta no chão, a direita sobre a bola (tama)
    AD.rope(b, S.GRANITE, [P(-0.13, 0.46, 0.12), P(-0.135, 0.26, 0.18), P(-0.14, 0.07, 0.22)], [0.075, 0.06, 0.055], n=8)
    AD.rope(b, S.GRANITE, [P(0.13, 0.46, 0.12), P(0.155, 0.32, 0.22), P(0.17, 0.2, 0.29)], [0.075, 0.06, 0.055], n=8)
    paws = [(P(-0.14, 0.04, 0.27), 0.0), (P(0.17, 0.2, 0.31), -10.0)]
    for c, pitch in paws:
        blob(b, S.GRANITE, c, (0.065, 0.045, 0.09), n=8, rings=3, rot=(pitch, 0, 0))
    blob(b, S.GRANITE, P(0.17, 0.09, 0.3), (0.09, 0.09, 0.09), n=8, rings=5)
    # Barba no peito, massa da juba (nuca e ombros), cabeça, focinho, nariz, queixo e a boca aberta
    blob(b, S.GRANITE, P(0, 0.47, 0.2), (0.15, 0.13, 0.08), n=8, rings=4)
    blob(b, S.GRANITE, P(0, 0.66, 0.02), (0.25, 0.25, 0.2), n=10, rings=5)
    blob(b, S.GRANITE, P(0, 0.7, 0.2), (0.165, 0.15, 0.15), n=10, rings=5)
    blob(b, S.GRANITE, P(0, 0.645, 0.34), (0.115, 0.07, 0.09), n=8, rings=4)
    blob(b, S.GRANITE, P(0, 0.69, 0.42), (0.055, 0.035, 0.035), n=6, rings=3)
    blob(b, S.GRANITE, P(0, 0.55, 0.31), (0.09, 0.035, 0.08), n=6, rings=3, rot=(12, 0, 0))
    blob(b, S.DARK, P(0, 0.59, 0.33), (0.08, 0.04, 0.07), n=6, rings=3)
    # Orelhas caídas
    for s in (1, -1):
        AD.extrude(b, S.GRANITE, [(0.0, 0.0), (0.06, -0.03), (0.07, -0.11), (0.02, -0.14), (-0.03, -0.06)],
                   P(s * 0.165, 0.79, 0.16), (0, 0, 1), (s * 0.45, 1, 0), 0.03)
    # Cauda: o tronco que sobe da garupa colado às costas e abre em chama de volutas
    stalk = [P(0, 0.08, -0.34), P(0, 0.26, -0.42), P(0, 0.44, -0.43)]
    AD.rope(b, S.GRANITE, stalk, [0.075, 0.065, 0.05], n=8)
    fan_c, fan_r, fan_rot = P(0, 0.47, -0.46), (0.06, 0.24, 0.1), (-15, 0, 0)
    blob(b, S.GRANITE, fan_c, fan_r, n=8, rings=5, rot=fan_rot)
    tip = fan_c + Euler([math.radians(a) for a in fan_rot]).to_matrix() @ Vector((0, fan_r[1] * 0.92, 0))
    volute(b, S.GRANITE, tip, (1, 0, 0), (0, 1, 0), 0.075, turns=1.25, th=(0.05, 0.014), k=8, n=6,
           rise=0.0, start=math.pi * 0.15, begin=True)

    with b.details():
        # Dedos das patas da frente
        for c, pitch in paws:
            for dx in (-0.035, 0.0, 0.035):
                blob(b, S.GRANITE, c + Vector((dx, -0.008, 0.075)), (0.024, 0.024, 0.026), n=5, rings=2)
        # Olhos saltados com a pupila, sobrancelhas grossas, presas, língua e bigode em voluta
        for s in (1, -1):
            blob(b, S.GRANITE, P(s * 0.072, 0.75, 0.33), (0.04, 0.036, 0.03), n=6, rings=3)
            blob(b, S.DARK, P(s * 0.072, 0.752, 0.358), (0.016, 0.016, 0.008), n=5, rings=2)
            AD.rope(b, S.GRANITE, [P(s * 0.02, 0.785, 0.36), P(s * 0.075, 0.805, 0.36), P(s * 0.13, 0.79, 0.31)],
                    [0.022, 0.026, 0.018], n=5, caps=True)
            AD.lathe(b, S.GRANITE, s * 0.06, DOG_Z + 0.405, [(0.013, y0 + 0.615), (0.0, y0 + 0.575)], n=4)
            AD.lathe(b, S.GRANITE, s * 0.055, DOG_Z + 0.37, [(0.0, y0 + 0.605), (0.012, y0 + 0.57)], n=4)
            volute(b, S.GRANITE, P(s * 0.11, 0.66, 0.37), (s * 0.7, 0, 1), (0, 1, 0), 0.035, turns=1.0,
                   th=(0.016, 0.008), k=5, n=4, start=math.pi / 2)
        blob(b, S.GRANITE, P(0, 0.575, 0.36), (0.045, 0.015, 0.04), n=5, rings=2)
        # Juba em volutas em volta da cara
        for th_ in (-110, -74, -38, 0, 38, 74, 110):
            a = math.radians(th_)
            c = P(0.215 * math.sin(a), 0.69 + 0.2 * math.cos(a), 0.15 - 0.03 * abs(math.sin(a)))
            nrm = (0.5 * math.sin(a), 0.35 * math.cos(a), 1)
            volute(b, S.GRANITE, c, nrm, (math.sin(a), math.cos(a), 0), 0.064, turns=1.2,
                   th=(0.03, 0.012), k=7, n=4, rise=0.02, start=math.pi * (0 if th_ >= 0 else 1) + 0.6)
        # Volutas pela nuca e pelos ombros (de trás), assentadas na massa da juba
        mc, mr = P(0, 0.66, 0.02), Vector((0.25, 0.25, 0.2))
        for d in ((0, 0.55, -0.8), (-0.55, 0.15, -0.8), (0.55, 0.15, -0.8)):
            d = Vector(d)
            k_ = 1 / math.sqrt((d.x / mr.x) ** 2 + (d.y / mr.y) ** 2 + (d.z / mr.z) ** 2)
            c = mc + d * k_
            nrm = Vector((d.x / mr.x ** 2, d.y / mr.y ** 2, d.z / mr.z ** 2))
            volute(b, S.GRANITE, c, nrm, (0, 1, 0), 0.06, turns=1.2, th=(0.028, 0.012), k=6, n=4, rise=0.012)
        # Labaredas da cauda: volutas em relevo dos dois lados do leque
        for s in (1, -1):
            for c, r0, st in ((P(s * 0.05, 0.52, -0.48), 0.065, 0.4), (P(s * 0.045, 0.33, -0.44), 0.05, 2.0)):
                volute(b, S.GRANITE, c, (s, 0, 0), (0, 1, 0), r0, turns=1.2, th=(0.026, 0.01), k=6, n=4, rise=0.012,
                       start=st)

    # Colisão: o pedestal num bloco só, entre o degrau e a mesa (ela sobe pulando; sem o degrau
    # baixo: NO_LOW_STEP), o corpo do cão até os ombros e, daí para cima, duas cunhas de 53° com
    # a aresta ao comprido (ela escorrega: não fica em pé na cabeça) e o calço sobre ela (NO_HANG)
    b.col_box((-0.45, 0, -0.63), (0.45, PED, 0.63))
    z_back, z_front = -0.5 + DOG_Z, 0.44 + DOG_Z
    cz = (z_back + z_front) / 2
    b.col_box((-DOG_HALF, PED, z_back), (DOG_HALF, DOG_SHOULDER, z_front))
    for d in ('+x', '-x'):
        b.col_ramp((0, DOG_RIDGE, cz), d, z_front - z_back, DOG_HALF, bottom_y=DOG_SHOULDER)
    ridge_block(b, 0, DOG_RIDGE, cz)
    return b


# =================== prévias ===================
COLS, GAP = 4, 0.9   # na prévia as quatro peças ficam lado a lado (no .glb cada uma fica na própria origem)


def offsets_of(pieces):
    """Onde finish põe cada peça na prévia (a mesma conta dele), para os closes mirarem a peça certa."""
    offs, x = [], 0.0
    for b in pieces:
        lo, hi = _bounds([b], [Vector()])
        offs.append(Vector((x - lo.x, 0, -hi.z)))
        x += hi.x - lo.x + GAP
    return offs


def closeups(pieces):
    offs = offsets_of(pieces)
    names = [b.name for b in pieces]

    def at(name, p):
        o = offs[names.index(name)] - offs[0]
        return tuple(Vector(p) + o)

    return [
        ('hokora', dict(az=32, el=14, center=at('hokora', (0, 1.0, 0.15)), size=2.3)),
        ('hokora-door', dict(az=12, el=6, center=at('hokora', (0, 1.15, 0.35)), size=1.1)),
        ('hokora-roof', dict(az=60, el=25, center=at('hokora', (0, 1.75, 0.0)), size=1.3)),
        ('jizo', dict(az=28, el=8, center=at('jizo', (0, 0.55, 0)), size=1.3)),
        ('jizo-face', dict(az=12, el=4, center=at('jizo', (0, 0.82, 0.05)), size=0.5)),
        ('jizo-row', dict(az=18, el=10, center=at('jizo-row', (0, 0.66, 0)), size=2.9)),
        ('komainu', dict(az=35, el=10, center=at('komainu', (0, 0.85, 0)), size=1.9)),
        ('komainu-head', dict(az=18, el=6, center=at('komainu', (0, 1.38, 0.3)), size=0.75)),
        ('komainu-back', dict(az=215, el=16, center=at('komainu', (0, 1.05, 0)), size=1.4)),
    ]


if __name__ == '__main__':
    pieces = [build_hokora(), build_jizo(), build_jizo_row(), build_komainu()]
    finish(pieces, name='roadside-shrine', budget=BUDGET, cols=COLS, gap=GAP, closeups=closeups(pieces))
