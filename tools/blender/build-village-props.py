"""
Tralha da vila: seis objetos leves, espalhados às dezenas pelo mapa. Vão no mesmo .glb, cada um com a
origem no centro da própria base e a frente para +z.

  cart          carroça de mão de duas rodas (daihachi-guruma), inclinada, com os varais no chão e
                uma carga amarrada (dois fardos de arroz e uma caixa)
  barrels       três barris de saquê/missô (taru): dois em pé, um deles embrulhado em esteira de
                palha com corda e rótulo (komodaru), e um deitado na frente, calçado
  rice-bales    pilha de seis fardos de arroz (tawara), 3 + 2 + 1
  rice-rack     varal de secar arroz (hazakake): dois cavaletes de varas roliças amarradas e uma vara
                comprida com os feixes pendurados a cavalo
  haystack      monte de palha (nio) em volta de um mastro, com o chapéu de palha no alto e corda
  notice-board  quadro de avisos oficial (kōsatsu): dois postes sobre base de pedra, telhadinho de
                tábuas, tábuas e papéis de aviso com uma escrita inventada

Kit 2 (detalhado): rodas com aro de madeira e aro de ferro, raios afinando e cubo torneado; estrado
de tábuas com cintas de ferro, varais chanfrados com ponteira; barris de aduelas com aros de bambu
trançado e a boca com a tampa rebaixada; fardos estufados com as tampas de palha (sandawara) e
três amarras; feixes de arroz em volume; monte de palha arredondado em duas camadas; molduras,
consolos e papéis no quadro de avisos. As colisões são as mesmas de antes.

Jogo: a Nagi esbarra em todos. Sobe pulando na carroça (estrado em rampa e carga), nos barris e nos
fardos (em dois degraus); o varal tem uma placa fina mais baixa que os feixes, que ela pula correndo como a
cerca; o monte de feno é um prisma a prumo mais alto que o pulo, fechado em ponta, e o telhadinho do
quadro de avisos é um sólido de quatro águas fora do alcance dos pés: nenhum tem topo plano onde se
pendurar.

Rodar:  blender -b -P tools/blender/build-village-props.py   (ou: npm run assets:build -- village-props)
Gera:   assets-src/village-props.blend, frontend/public/assets/models/village-props.glb,
        docs/previews/village-props.png (e os closes village-props-<peça>.png)
"""
import contextlib
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

T = S.TILE_M
CANE = 1 / 16             # largura de uma vara na textura de bambu
BUDGET = {'cart': 2400, 'barrels': 1400, 'rice-bales': 1700, 'rice-rack': 1600, 'haystack': 1000, 'notice-board': 1400}

# ---------- carroça ----------
WHEEL_R = 0.55            # roda de 1,10 m
WHEEL_X = 0.66            # eixo da roda (o estrado tem 1,10 m de largura)
WHEEL_HALF = 0.035        # meia espessura do aro
DECK_Z = (-1.0, 1.2)      # estrado de 2,20 m (antes de inclinar; z = 0 é o eixo das rodas)
DECK_Y = (0.70, 0.74)     # tábuas do estrado
RAIL_Y = (0.60, 0.70)     # longarinas, que continuam para a frente como varais
SHAFT_Z = 2.6             # ponta dos varais
LOAD_TOP = 1.15           # topo da colisão da carga

# ---------- barris ----------
BARREL_COL = (0.66, 0.58)  # topo das colisões: os dois em pé, o deitado

# ---------- fardos ----------
BALE_A = 0.2              # apótema do fardo (0,40 m de face a face)
BALE_L = 0.78             # comprimento
BALE_DX = 0.41            # distância entre fardos vizinhos
BALE_DY = 0.36            # subida de uma fiada para a outra

# ---------- varal de arroz ----------
RACK_Y = 1.32             # eixo da vara comprida (com os feixes, 1,42 m: o pulo dela chega a 1,40 m)
RACK_HALF = 1.8           # meia vara (3,60 m)
TRESTLE_X = 1.45          # onde ficam os cavaletes
RACK_COL = (1.5, 0.08, 1.2)   # colisão: meio comprimento, meia espessura, topo (ela pula 1,40 m)

# ---------- monte de feno ----------
HAY_PROFILE = [(1.0, 0.0), (1.02, 0.36), (0.9, 0.95), (0.64, 1.45), (0.2, 1.8)]   # (raio, altura)
HAY_SIDES = 10
HAY_MAST = 2.5            # topo do mastro
# Colisão: um prisma de oito lados a prumo e, por cima, uma ponta de quatro águas até o topo do mastro.
# Medido com o controle dela: num tronco afunilado desde o chão ela encostava no ar e ficava parada na
# face inclinada (o controle a dá por apoiada em qualquer rampa, até a 78 graus); com o prisma até
# 1,60 m a cápsula pegava na quina e ela subia andando pela ponta de 44 graus. Por isso o prisma vai a
# 1,85 m (o pulo leva os pés a 1,45 m e a cápsula tem 0,35 m de raio) e a ponta tem 51 graus: não há
# topo plano onde se pendurar nem rampa que os pés alcancem.
# O raio acompanha o feno (1,0 a 1,05 m embaixo, ~0,9 m na altura do peito): com 0,52 m a cápsula
# entrava meio metro na palha. Com 0,9 m o corpo para encostado no feno. A ponta de 51 graus sobe
# então até ~2,95 m, acima do mastro: ninguém a vê (é preciso cair de cima para tocá-la).
HAY_COL_R = 0.9           # apótema do prisma e meio lado da ponta
HAY_COL_Y = (1.85, 1.85 + HAY_COL_R * math.tan(math.radians(51)))

# ---------- quadro de avisos ----------
NB_PLINTH = (1.0, 0.38, 0.22)   # base de pedra: meia largura, meia profundidade, altura
NB_POST_X = 0.75
NB_PLATE = 2.28
NB_ROOF = dict(S.ROOF_BOARD, pitch=math.radians(42), overhang=0.3, verge=0.15, ridge=(0.14, 0.09))


# =================== auxiliares (peças redondas que o kit não tem) ===================
def basis(d):
    """Dois eixos perpendiculares a `d` (o mesmo critério das vigas do kit)."""
    side = Vector((0, 1, 0)).cross(d)
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    return side, d.cross(side)


def ring(c, d, r, sides, phase=0.5):
    side, up = basis(d)
    return [c + side * (r * math.cos(2 * math.pi * (i + phase) / sides)) + up * (r * math.sin(2 * math.pi * (i + phase) / sides))
            for i in range(sides)]


def tube(b, mat, p0, p1, r0, r1=None, sides=8, u=None, v=None, swap=False, cap0=None, cap1=None, tip=0.0,
         only=None, skip=(), phase=0.5):
    """
    Tronco de `sides` lados do ponto `p0` ao `p1`, com raio r0 e r1 (do centro aos vértices).
      u      (início, passo por face) da textura em volta; padrão: em metros
      v      (início, fim) da textura ao longo do comprimento; padrão: em metros
      swap   troca u e v (a textura deita: aros de bambu, voltas de corda)
      cap0/cap1  material da tampa em cada ponta; `tip` = quanto o centro da tampa avança (ponta
                 amarrada de fardo), com a palha em raios
      only/skip  quais faces do corpo desenhar (0 = a primeira a partir do eixo lateral)
      phase  0,5 = uma face virada para o eixo lateral; 0 = um vértice
    """
    p0, p1 = Vector(p0), Vector(p1)
    r1 = r0 if r1 is None else r1
    d = (p1 - p0).normalized()
    length = (p1 - p0).length
    A, B = ring(p0, d, r0, sides, phase), ring(p1, d, r1, sides, phase)
    chord = 2 * max(r0, r1) * math.sin(math.pi / sides)
    ua, du = u if u else (0.0, chord / T)
    v0, v1 = v if v else (0.0, length / T)
    mid = (p0 + p1) / 2
    for i in range(sides):
        if i in skip or (only is not None and i not in only):
            continue
        j = (i + 1) % sides
        uvs = [(ua + i * du, v0), (ua + (i + 1) * du, v0), (ua + (i + 1) * du, v1), (ua + i * du, v1)]
        if swap:
            uvs = [(q, p) for p, q in uvs]
        b.quad(mat, [A[i], A[j], B[j], B[i]], uvs, out=(A[i] + A[j]) / 2 - mid + (B[i] + B[j]) / 2 - mid)
    side, up = basis(d)
    for cap, pts, c, out in ((cap0, A, p0, -d), (cap1, B, p1, d)):
        if not cap:
            continue
        if tip:
            for i in range(sides):  # palha em raios, fechando no nó do centro
                j = (i + 1) % sides
                b.quad(cap, [pts[i], pts[j], c + out * tip], [(i * du, 0.02), ((i + 1) * du, 0.02), ((i + 0.5) * du, 0.115)],
                       out=out)
        else:
            b.quad(cap, pts, [((p - c).dot(side) / T + 0.25, (p - c).dot(up) / T + 0.25) for p in pts], out=out)


def col_frustum(b, half0, y0, half1, y1, half_x=None):
    """
    Colisão em tronco de pirâmide: meio lado half0 em y0 e half1 em y1 (half1 = 0 fecha em ponta).
    A planta é quadrada ou, com `half_x` (maior que half0), um retângulo comprido em x, que fecha numa
    aresta com as pontas também inclinadas (quatro águas). O kit só tem sólido inclinado no telhado,
    então isto pede a colisão de um telhado de quatro águas a `roof` e joga fora a malha visível
    dele. Chame ANTES de desenhar a peça (apaga tudo o que já foi desenhado).
    """
    assert not b.parts, 'col_frustum vem antes da malha visível'
    th, tw = 0.02, 0.1
    t_end = 1 - half1 / half0
    rise = (y1 - y0 - th) / t_end
    preset = dict(mat=S.THATCH, pitch=math.atan(rise / half0), sag=0.0, lift=0.0, overhang=half0 * tw, thickness=th,
                  lip=0.0, ridge=(0.1, 0.0), ridge_mat=S.THATCH, soffit_mat=S.THATCH, hip_ridges=False)
    w = half0 * (1 - tw)
    wx = w if half_x is None else half_x - half0 * tw
    b.roof((-wx, -w, wx, w), y0 + rise * tw, preset, hip=1.0, axis='x', cut=None if half1 < 1e-6 else t_end)
    b.roofs.pop()      # não é telhado: fica fora do relatório
    b.parts.clear()


# =================== auxiliares do kit 2 ===================
@contextlib.contextmanager
def moved(b, fn):
    """Aplica `fn` aos vértices desenhados dentro do `with` (malha e `_detail`)."""
    before = {id(mb): len(mb.verts) for mb in list(b.parts.values()) + list(b.detail.values())}
    yield
    for mb in list(b.parts.values()) + list(b.detail.values()):
        start = before.get(id(mb), 0)
        mb.verts[start:] = [fn(Vector(v)) for v in mb.verts[start:]]


def along(a, c):
    """Movimento rígido que leva a origem para `a` e o eixo y para a direção de `a` a `c`."""
    a, c = Vector(a), Vector(c)
    rot = Vector((0, 1, 0)).rotation_difference((c - a).normalized()).to_matrix()
    return lambda v: rot @ v + a


def revolve(b, mat, prof, n=10, hints=None, sharp=(), smooth=True, swap=False, turn=0.0):
    """
    Sólido de revolução em volta do eixo y local: `prof` = [(raio, y), ...] numa ordem qualquer (o
    perfil pode voltar para dentro: borda, boca rebaixada, aba de baixo). `hints`: para cada trecho,
    para onde a face olha no plano do perfil, (radial, y); padrão (1, 0), para fora. `sharp`: índices
    do perfil com aresta viva. `swap`: a textura deita (o v dá a volta). Para deitar a peça, desenhe
    dentro de `moved(b, along(a, c))`.
    """
    segs = len(prof) - 1
    hints = hints or [(1.0, 0.0)] * segs
    step = 2 * math.pi / n
    rmax = max(r for r, _ in prof)
    circ = 2 * math.pi * rmax / n / T
    dist = [0.0]
    for (ra, ya), (rb, yb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(rb - ra, yb - ya))

    def P(k, j):
        r, y = prof[k]
        r = max(r, 1e-3)
        a = (j + turn) * step
        return Vector((r * math.sin(a), y, r * math.cos(a)))

    def uv(k, j):
        u, v = j * circ, dist[k] / T
        return (v, u) if swap else (u, v)

    def out_of(k, j):
        hr, hy = hints[k]
        mid = (P(k, j) + P(k, j + 1) + P(k + 1, j) + P(k + 1, j + 1)) / 4
        radial = Vector((mid.x, 0, mid.z))
        radial = radial.normalized() if radial.length > 1e-6 else Vector((0, 0, 1))
        return radial * hr + Vector((0, hy, 0)), mid

    cuts = [0] + sorted(k for k in sharp if 0 < k < segs) + [segs]
    for a0, a1 in zip(cuts, cuts[1:]):
        if smooth:
            rows = [[P(k, j) for j in range(n)] for k in range(a0, a1 + 1)]
            UV = [[uv(k, j) for j in range(n + 1)] for k in range(a0, a1 + 1)]
            out, mid = out_of(a0, 0)
            AD.grid(b, mat, rows, UV, smooth=True, closed=True, inside=mid - out * 0.05)
        else:
            for k in range(a0, a1):
                for j in range(n):
                    out, _ = out_of(k, j)
                    b.quad(mat, [P(k, j), P(k, j + 1), P(k + 1, j + 1), P(k + 1, j)],
                           [uv(k, j), uv(k, j + 1), uv(k + 1, j + 1), uv(k + 1, j)], out=out)


def disc(b, mat, r, y, n, up=1, turn=0.0):
    """Tampa plana de `n` lados no eixo y local, olhando para +y (`up` = 1) ou -y."""
    pts = [(r * math.sin((j + turn) * 2 * math.pi / n), y, r * math.cos((j + turn) * 2 * math.pi / n)) for j in range(n)]
    b.quad(mat, pts, [(0.5 + p[0] / T, 0.5 + p[2] / T) for p in pts], out=(0, up, 0))


def radius_at(prof, y):
    """Raio de um perfil (r, y) crescente em y, interpolado na altura y."""
    for (ra, ya), (rb, yb) in zip(prof, prof[1:]):
        if ya <= y <= yb:
            return ra + (rb - ra) * (y - ya) / (yb - ya)
    return prof[0][0] if y < prof[0][1] else prof[-1][0]


def band(b, mat, prof, y, w=0.02, d=0.016, n=10, swap=True):
    """Aro/amarra em volta de um perfil de revolução, na altura y: um rolo baixo e liso."""
    r = radius_at(prof, y)
    revolve(b, mat, [(r - 0.003, y - w), (r + d, y), (r - 0.003, y + w)], n=n, swap=swap)


# Escrita inventada dos avisos: traços soltos dentro de um quadrado unitário (nada de texto real)
STROKES = [((-0.4, 0.3), (0.4, 0.3)), ((-0.35, 0.0), (0.35, 0.0)), ((-0.45, -0.35), (0.45, -0.35)),
           ((0.0, 0.45), (0.0, -0.45)), ((-0.25, 0.4), (-0.25, -0.2)), ((0.25, 0.35), (0.25, -0.4)),
           ((0.05, 0.1), (-0.4, -0.45)), ((0.05, 0.1), (0.45, -0.45)), ((-0.1, 0.45), (0.1, 0.32)),
           ((-0.3, 0.2), (0.3, 0.2))]


def glyphs(b, x0, x1, y0, y1, z, cols, rng, size=0.07, mat=S.DARK):
    """
    Colunas de escrita vertical, da direita para a esquerda, com "ideogramas" inventados: cada um
    junta de dois a quatro traços do repertório. A última coluna é mais curta (a assinatura).
    """
    step = (x1 - x0) / cols
    for c in range(cols):
        cx = x1 - step * (c + 0.5)
        rows = int((y1 - y0) / (size * 1.25))
        if c == cols - 1:
            rows = max(1, rows // 2)
        for r in range(rows):
            cy = y1 - size * 0.6 - r * size * 1.25
            for k in rng.sample(range(len(STROKES)), rng.randint(2, 4)):
                (ax, ay), (bx, by) = STROKES[k]
                p, q = Vector((cx + ax * size, cy + ay * size, z)), Vector((cx + bx * size, cy + by * size, z))
                d = (q - p)
                if d.length < 1e-4:
                    continue
                side = Vector((-d.y, d.x, 0)).normalized() * size * 0.07
                b.quad(mat, [p - side, q - side, q + side, p + side], out=(0, 0, 1))


# =================== fardo de arroz (tawara), usado na pilha e na carroça ===================
def bale(b, a, c, r, n=10, ropes=(0.18, 0.5, 0.82)):
    """
    Fardo de palha estufado de `a` a `c`: corpo liso mais gordo no meio, uma tampa de palha
    (sandawara) abaulada em cada ponta com a borda enrolada e três amarras de corda.
    """
    L = (Vector(c) - Vector(a)).length
    prof = [(0.8 * r, 0.0), (0.94 * r, 0.1 * L), (0.99 * r, 0.5 * L), (0.94 * r, 0.9 * L), (0.8 * r, L)]
    with moved(b, along(a, c)):
        revolve(b, S.THATCH, prof, n=n)
        for y, s in ((0.0, -1), (L, 1)):
            rim = 0.84 * r
            revolve(b, S.THATCH, [(rim, y - s * 0.012), (rim + 0.022, y + s * 0.004), (rim - 0.01, y + s * 0.02)][::s],
                    n=n, swap=True)
            tip = Vector((0, y + s * 0.035, 0))
            for j in range(n):
                p = Vector((rim * math.sin(2 * math.pi * j / n), y + s * 0.012, rim * math.cos(2 * math.pi * j / n)))
                q = Vector((rim * math.sin(2 * math.pi * (j + 1) / n), y + s * 0.012, rim * math.cos(2 * math.pi * (j + 1) / n)))
                b.quad(S.THATCH, [p, q, tip], [(j * 0.03, 0.02), ((j + 1) * 0.03, 0.02), ((j + 0.5) * 0.03, 0.115)],
                       out=(0, s, 0))
        with b.details():
            for f in ropes:
                band(b, S.DARK, prof, f * L, w=0.022, d=0.009, n=8)


# =================== carroça ===================
# A colisão da carroça é posta no lugar com o mesmo deslocamento em z da versão antiga (que centrava a
# malha inclinada pela extensão dela). A malha nova tem outra extensão: o valor fica fixo aqui para a
# colisão (e o encaixe da malha nela) não mudar.
CART_SHIFT = 0.7723361253738403


def wheel(b, x, sign):
    """
    Roda de madeira: aro de madeira com espessura, aro de ferro por fora, dez raios que afinam
    para fora e o cubo torneado com duas cintas e a tampa de ferro.
    """
    c = Vector((x, WHEEL_R, 0.0))
    with moved(b, along(c, c + Vector((1, 0, 0)))):
        h, r_in, r_w, R = WHEEL_HALF, WHEEL_R - 0.09, WHEEL_R - 0.022, WHEEL_R
        revolve(b, S.WOOD, [(r_in, -h), (r_w, -h), (r_w, h), (r_in, h), (r_in, -h)], n=14,
                hints=[(0, -1), (1, 0), (0, 1), (-1, 0)], sharp=(1, 2, 3), swap=True)
        revolve(b, S.BRONZE, [(r_w - 0.005, -h + 0.004), (R, -h + 0.004), (R, h - 0.004), (r_w - 0.005, h - 0.004)],
                n=14, hints=[(0, -1), (1, 0), (0, 1)], sharp=(1, 2), swap=True)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        d = Vector((0, math.sin(a), math.cos(a)))
        tube(b, S.WOOD, c + d * 0.09, c + d * (WHEEL_R - 0.08), 0.03, 0.021, sides=6)
    hub = [(0.06, 0.0), (0.09, 0.03), (0.112, 0.08), (0.116, 0.13), (0.105, 0.19), (0.085, 0.23), (0.06, 0.25)]
    a = c - Vector((sign * 0.12, 0, 0))
    with moved(b, along(a, a + Vector((sign, 0, 0)))):
        revolve(b, S.DARK, hub, n=10)
        with b.details():
            for y in (0.07, 0.2):
                band(b, S.BRONZE, hub, y, w=0.018, d=0.008, n=10, swap=False)
            revolve(b, S.BRONZE, [(0.064, 0.24), (0.066, 0.29), (0.04, 0.3)], n=10)
            disc(b, S.BRONZE, 0.04, 0.3, 10)


def shaft(b, sx):
    """Longarina sob o estrado que continua para a frente como varal, chanfrada e com ponteira."""
    x = sx * 0.46
    y = (RAIL_Y[0] + RAIL_Y[1]) / 2
    b.box(S.DARK, (x - 0.04, RAIL_Y[0], DECK_Z[0] - 0.06), (x + 0.04, RAIL_Y[1], DECK_Z[1] + 0.02), along='z',
          faces='xXyzZ')
    AD.chamfer_beam(b, S.DARK, (x, y, DECK_Z[1]), (x, y, SHAFT_Z - 0.24), 0.08, 0.1, cut=0.3, ends=False)
    tube(b, S.DARK, (x, y, SHAFT_Z - 0.24), (x, y - 0.005, SHAFT_Z - 0.06), 0.06, 0.045, sides=8, phase=0.5)
    with b.details():
        tube(b, S.BRONZE, (x, y - 0.005, SHAFT_Z - 0.07), (x, y - 0.01, SHAFT_Z), 0.05, 0.045, sides=8, cap1=S.BRONZE)


def build_cart():
    b = Building('cart')
    for sign in (1, -1):
        wheel(b, sign * WHEEL_X, sign)
        shaft(b, sign)
    with moved(b, along((-WHEEL_X, WHEEL_R, 0), (WHEEL_X, WHEEL_R, 0))):   # eixo
        revolve(b, S.DARK, [(0.045, 0.0), (0.045, 2 * WHEEL_X)], n=8)
    for z in (-0.12, 0.12):   # mancais que prendem o eixo nas longarinas
        b.box(S.DARK, (-0.56, WHEEL_R - 0.03, z - 0.05), (0.56, RAIL_Y[0], z + 0.05), along='x', faces='xXyzZ')
    for z in (DECK_Z[0] + 0.12, 0.5, DECK_Z[1] - 0.12):   # travessas sob o estrado
        b.box(S.DARK, (-0.5, RAIL_Y[0] + 0.02, z - 0.04), (0.5, DECK_Y[0], z + 0.04), along='x', faces='yzZ')

    # Estrado de cinco tábuas com frestas, cintas de ferro atravessadas nas pontas e no meio
    w = 1.1 / 5
    for k in range(5):
        x0 = -0.55 + k * w + 0.005
        top = DECK_Y[1] + (0.004, -0.003, 0.002, 0.0, -0.004)[k]
        b.box(S.WOOD, (x0, DECK_Y[0], DECK_Z[0] + 0.01 * (k % 2)), (x0 + w - 0.01, top, DECK_Z[1] - 0.012 * (k % 3)),
              along='z', faces='xXYzZ')
    with b.details():
        for z in (DECK_Z[0] + 0.08, DECK_Z[1] - 0.1):
            b.box(S.BRONZE, (-0.556, DECK_Y[0] - 0.01, z - 0.035), (0.556, DECK_Y[1] + 0.008, z + 0.035), along='x',
                  faces='xXYzZ')
            for x in (-0.44, -0.22, 0.0, 0.22, 0.44):   # cravos
                revolve_at = Vector((x, DECK_Y[1] + 0.008, z))
                with moved(b, lambda v, o=revolve_at: v + o):
                    revolve(b, S.BRONZE, [(0.014, 0.0), (0.0, 0.01)], n=5, smooth=False, hints=[(1, 1)])
    # Travessa de puxar entre os varais, torneada, com as pontas de ferro
    yb = (RAIL_Y[0] + RAIL_Y[1]) / 2
    zb = SHAFT_Z - 0.3
    with moved(b, along((-0.5, yb, zb), (0.5, yb, zb))):
        revolve(b, S.WOOD, [(0.03, 0.0), (0.036, 0.15), (0.038, 0.5), (0.036, 0.85), (0.03, 1.0)], n=8)

    # Carga: dois fardos de arroz atravessados, uma caixa na frente e duas cordas por cima
    top = DECK_Y[1]
    for z in (0.12, 0.54):
        bale(b, (-0.43, top + 0.2, z), (0.43, top + 0.2, z), 0.2)
    b.box(S.WOOD, (-0.32, top, 0.78), (0.2, top + 0.36, 1.16), along='x', faces='xXzZ')
    b.box(S.DARK, (-0.34, top + 0.36, 0.76), (0.22, top + 0.4, 1.18), along='x', faces='xXzZY')   # tampa da caixa
    with b.details():
        for x in (-0.33, 0.21):   # cantoneiras de ferro da caixa
            for z in (0.77, 1.17):
                b.box(S.BRONZE, (x - 0.014, top, z - 0.014), (x + 0.014, top + 0.36, z + 0.014), faces='xXzZ')
        for x in (-0.24, 0.24):
            AD.rope(b, S.DARK, [(x, top + 0.01, -0.18), (x, top + 0.3, -0.12), (x, top + 0.43, 0.06), (x, top + 0.44, 0.33),
                                (x, top + 0.43, 0.6), (x, top + 0.3, 0.75), (x, top + 0.01, 0.8)], 0.014, n=4, twist=2.0)

    # Inclina tudo em volta do eixo das rodas até a ponta dos varais encostar no chão
    dy = WHEEL_R - RAIL_Y[0]
    tilt = math.asin(WHEEL_R / math.hypot(dy, SHAFT_Z)) - math.atan2(dy, SHAFT_Z)
    c, s = math.cos(tilt), math.sin(tilt)

    def tilted(p):
        y, z = p[1] - WHEEL_R, p[2]
        return Vector((p[0], WHEEL_R + y * c - z * s, y * s + z * c))

    shift = CART_SHIFT

    def W(p):
        q = tilted(p)
        q.z -= shift
        return q

    for mb in list(b.parts.values()) + list(b.detail.values()):
        mb.verts = [W(v) for v in mb.verts]

    # Colisão: caixa sob o estrado, uma rampa que acompanha o estrado inclinado e a caixa da carga
    rear, front = W((0, top, DECK_Z[0])), W((0, top, DECK_Z[1]))
    half = WHEEL_X + WHEEL_HALF
    b.col_box((-half, 0, rear.z), (half, front.y, front.z))
    b.col_ramp((0, rear.y, rear.z), '+z', 2 * half, front.z - rear.z, bottom_y=front.y)
    b.col_box((-0.45, 0, W((0, top, -0.1)).z), (0.45, LOAD_TOP, W((0, top, 1.18)).z))
    return b


# =================== barris ===================
def barrel(b, base, axis, r0, r1, h, hoops, lid0=False, straw=False, rng=None):
    """
    Barril de aduelas de `base` (centro do fundo) na direção `axis`: aduelas em faces vivas, boca com
    a tampa rebaixada e aros de bambu trançado. `straw`: embrulhado em esteira de palha (komodaru),
    com a trama de corda e o rótulo de papel na frente.
    """
    base, axis = Vector(base), Vector(axis)
    rm = (r0 + r1) / 2 + 0.012
    body = [(r0, 0.0), (rm, 0.5 * h), (r1, h)]
    lip, sink = 0.022, 0.03
    with moved(b, along(base, base + axis)):
        if straw:
            mat_prof = [(r0 + 0.02, 0.0), (rm + 0.03, 0.5 * h), (r1 + 0.03, h - 0.02), (r1 * 0.72, h + 0.035), (0.04, h + 0.05)]
            revolve(b, S.THATCH, mat_prof, n=12, hints=[(1, 0), (1, 0), (0.3, 1), (0, 1)], sharp=(2,))
            with b.details():
                for y in (0.2 * h, 0.8 * h):
                    band(b, S.DARK, mat_prof, y, w=0.018, d=0.014, n=12)
                for j in range(6):   # cordas que descem em zigue-zague de uma volta à outra
                    a0, a1 = 2 * math.pi * j / 6, 2 * math.pi * (j + 0.5) / 6
                    pts = []
                    for t in range(4):
                        y = (0.2 + 0.6 * t / 3) * h
                        a = a0 + (a1 - a0) * t / 3
                        r = radius_at(mat_prof, y) + 0.008
                        pts.append((r * math.sin(a), y, r * math.cos(a)))
                    AD.rope(b, S.DARK, pts, 0.008, n=3)
                # Rótulo de papel na frente, com a marca inventada da casa e o carimbo, curvado na esteira
                def wrap(v):
                    r = radius_at(mat_prof, v.y) + v.z
                    return Vector((r * math.sin(v.x / r), v.y, r * math.cos(v.x / r)))

                ya, yb = 0.3 * h, 0.72 * h
                with moved(b, wrap):
                    for k in range(3):
                        xa, xb = -0.08 + 0.16 * k / 3, -0.08 + 0.16 * (k + 1) / 3
                        b.quad(S.PAPER, [(xa, ya, 0.004), (xb, ya, 0.004), (xb, yb, 0.004), (xa, yb, 0.004)],
                               [(0.1 + k * 0.1, 0.1), (0.2 + k * 0.1, 0.1), (0.2 + k * 0.1, 0.5), (0.1 + k * 0.1, 0.5)],
                               out=(0, 0, 1))
                    glyphs(b, -0.07, 0.035, ya + 0.05, yb - 0.02, 0.008, 2, rng, size=0.07)
                    b.quad(S.LACQUER, [(0.035, ya + 0.02, 0.008), (0.068, ya + 0.02, 0.008), (0.068, ya + 0.053, 0.008),
                                       (0.035, ya + 0.053, 0.008)], out=(0, 0, 1))
        else:
            prof = body + [(r1 - lip, h), (r1 - lip, h - sink)]
            hints = [(1, 0), (1, 0), (0, 1), (-1, 0)]
            sharp = (2, 3)
            if lid0:   # o fundo aparece (barril deitado): borda e fundo rebaixado também embaixo
                prof = [(r0 - lip, sink), (r0 - lip, 0.0)] + prof
                hints = [(-1, 0), (0, -1)] + hints
                sharp = (1, 2, 4, 5)
                disc(b, S.WOOD, r0 - lip, sink, 14, up=-1)
            revolve(b, S.WOOD, prof, n=14, hints=hints, sharp=sharp, smooth=False)
            disc(b, S.WOOD, r1 - lip, h - sink, 14)
            with b.details():
                for f in hoops:
                    band(b, S.BAMBOO, body, f * h, w=0.024, d=0.016, n=14)
                b.box(S.DARK, (-0.02, h - sink, -(r1 - lip) * 0.8), (0.02, h - sink + 0.012, (r1 - lip) * 0.8), faces='xXzZY')


def build_barrels():
    b = Building('barrels')
    rng = random.Random(5)
    barrel(b, (-0.36, 0, -0.2), (0, 1, 0), 0.27, 0.31, 0.62, (0.1, 0.45, 0.82))
    barrel(b, (0.34, 0, -0.24), (0, 1, 0), 0.29, 0.33, 0.7, (), straw=True, rng=rng)
    # O deitado, na frente, encostado nos outros dois e calçado com duas cunhas
    r1, z = 0.3, 0.42
    y = (0.26 + r1) / 2 + 0.012 + 0.016
    barrel(b, (-0.36, y, z), (1, 0, 0), 0.26, r1, 0.6, (0.1, 0.45, 0.82), lid0=True)
    for x in (-0.22, 0.12):
        b.quad(S.DARK, [(x, 0, z + 0.34), (x + 0.1, 0, z + 0.34), (x + 0.1, 0.1, z + 0.2), (x, 0.1, z + 0.2)], out=(0, 1, 1))
        for sx, xx in ((-1, x), (1, x + 0.1)):
            b.quad(S.DARK, [(xx, 0, z + 0.34), (xx, 0.1, z + 0.2), (xx, 0, z + 0.2)], out=(sx, 0, 0))
    b.col_box((-0.68, 0, -0.56), (0.68, BARREL_COL[0], 0.12))
    b.col_box((-0.36, 0, 0.12), (0.24, BARREL_COL[1], 0.72))
    return b


# =================== fardos de arroz ===================
def build_bales():
    b = Building('rice-bales')
    rows = [
        [(-BALE_DX, 0.02), (0.0, -0.03), (BALE_DX, 0.01)],
        [(-BALE_DX / 2, -0.02), (BALE_DX / 2, 0.03)],
        [(0.0, 0.0)],
    ]
    for level, row in enumerate(rows):
        y = BALE_A + level * BALE_DY
        for x, dz in row:
            bale(b, (x, y, dz - BALE_L / 2), (x, y, dz + BALE_L / 2), BALE_A)
    # Colisão em dois degraus: a fiada de baixo (0,40 m) e o miolo até o topo (1,12 m). Três degraus de
    # 0,20 m de largura eram estreitos para a cápsula: ela ficava equilibrada nas quinas
    half = BALE_L / 2
    b.col_box((-1.5 * BALE_DX, 0, -half), (1.5 * BALE_DX, 2 * BALE_A, half))
    b.col_box((-0.3, 0, -half), (0.3, 2 * BALE_A + 2 * BALE_DY, half))
    return b


# =================== varal de arroz ===================
def cane(b, pts, radii, n=5, cap=True):
    """Vara de bambu roliça por uma polilinha (com os nós nos raios maiores) e a boca oca no fim."""
    P = AD.rope(b, S.BAMBOO, pts, radii, n=n)
    if cap:
        p, q = Vector(pts[-1]), Vector(pts[-2])
        b.quad(S.DARK, P[-1], out=p - q)


def node_pts(a, c, ts, r, bulge=1.18, dt=0.02):
    """Pontos e raios de uma vara reta de `a` a `c` com nós nas frações `ts`."""
    a, c = Vector(a), Vector(c)
    L = (c - a).length
    pts, radii = [a], [r]
    for t in ts:
        for dtt, rr in ((-dt / L, r), (0.0, r * bulge), (dt / L, r)):
            pts.append(a.lerp(c, t + dtt))
            radii.append(rr)
    pts.append(c)
    radii.append(r)
    return pts, radii


def sheaf_half(b, x, s, length, rng):
    """
    Meio feixe de arroz pendurado de um lado da vara: um maço achatado, apertado logo abaixo da vara
    (onde o feixe é amarrado) e que abre para baixo. A textura de palha estica ao longo dos talos.
    """
    n = 5
    y0 = RACK_Y + 0.045
    top_c = Vector((x, y0, s * 0.015))
    waist_c = Vector((x, y0 - 0.11, s * 0.05))
    bot_c = Vector((x + rng.uniform(-0.02, 0.02), y0 - length, s * (0.1 + length * 0.12)))
    rings = []
    for c, rx, rz, jit in ((top_c, 0.045, 0.02, 0.0), (waist_c, 0.032, 0.026, 0.0), (bot_c, 0.085, 0.05, 1.0)):
        rings.append([c + Vector((rx * math.cos(2 * math.pi * j / n) * (1 + jit * rng.uniform(-0.1, 0.1)),
                                  jit * rng.uniform(-0.04, 0.03), rz * math.sin(2 * math.pi * j / n))) for j in range(n)])
    vs = (0.495, 0.495 - 0.11 / length * 0.24, 0.255)
    u0 = rng.uniform(0, 1)
    axis_pt = top_c.lerp(bot_c, 0.5)
    for A, B, va, vb in zip(rings, rings[1:], vs, vs[1:]):
        for j in range(n):
            k = (j + 1) % n
            mid = (A[j] + A[k] + B[j] + B[k]) / 4
            b.quad(S.THATCH, [A[j], A[k], B[k], B[j]],
                   [(u0 + j * 0.06, va), (u0 + (j + 1) * 0.06, va), (u0 + (j + 1) * 0.06, vb), (u0 + j * 0.06, vb)],
                   out=mid - Vector((axis_pt.x, mid.y, axis_pt.z)) if A is rings[0] else mid - axis_pt)
    B = rings[-1]
    b.quad(S.THATCH, B, [(0.3 + p.x / T, 0.3 + p.z / T) for p in B], out=(0, -1, 0))


def build_rack():
    b = Building('rice-rack')
    rng = random.Random(7)
    cross = RACK_Y - 0.12     # onde as varas do cavalete se cruzam
    for sign in (1, -1):
        x = sign * TRESTLE_X
        for k, s in enumerate((1, -1)):  # duas varas cruzadas, uma na frente da outra
            xo = x + (0.04 if k else -0.04)
            foot, top = Vector((xo, 0.03, s * 0.5)), Vector((xo, cross + 0.34, -s * 0.5 * 0.34 / cross))
            pts, radii = node_pts(foot, top, (0.38, 0.78), 0.034)
            cane(b, pts, radii)
        # terceira vara, de escora, para fora
        pts, radii = node_pts((x + sign * 0.5, 0.03, 0.03), (x - sign * 0.06, cross + 0.2, -0.02), (0.45,), 0.031)
        cane(b, pts, radii)
        with b.details():
            # Amarração do cruzamento: duas voltas em X e uma volta que prende a vara comprida
            for sz in (1, -1):
                AD.rope(b, S.DARK, [(x - 0.07, cross - 0.08, sz * 0.05), (x, cross + 0.01, sz * 0.06),
                                    (x + 0.07, cross + 0.1, sz * 0.05)], 0.012, n=3)
                AD.rope(b, S.DARK, [(x + 0.07, cross - 0.08, sz * 0.05), (x, cross + 0.01, sz * 0.06),
                                    (x - 0.07, cross + 0.1, sz * 0.05)], 0.012, n=3)
            loop = [(x + 0.03 * math.sin(2 * math.pi * j / 6), RACK_Y + 0.055 * math.cos(2 * math.pi * j / 6) - 0.02,
                     0.07 * math.sin(2 * math.pi * j / 6 + math.pi / 2)) for j in range(7)]
            AD.rope(b, S.DARK, loop, 0.011, n=3)
    pts, radii = node_pts((-RACK_HALF, RACK_Y, 0), (RACK_HALF, RACK_Y, 0), (0.05, 0.94), 0.04)
    cap = Vector(pts[0])
    cane(b, pts, radii, n=6)
    P0 = [cap + Vector((0, 0.04 * math.cos(2 * math.pi * j / 6), 0.04 * math.sin(2 * math.pi * j / 6))) for j in range(6)]
    b.quad(S.DARK, P0, out=(-1, 0, 0))

    # Feixes pendurados a cavalo na vara: cada um aberto em dois maços, um de cada lado
    xs = [-1.3 + 2.6 * i / 16 for i in range(17)]
    for x in xs:
        for s in (1, -1):
            sheaf_half(b, x + rng.uniform(-0.015, 0.015), s, rng.uniform(0.58, 0.8), rng)

    half, thick, top = RACK_COL
    b.col_box((-half, 0, -thick), (half, top, thick))
    return b


# =================== monte de feno ===================
def hay_wobble(v):
    """Ondulação do monte (radial, suave, sem emenda na volta): tira a cara de torno."""
    a = math.atan2(v.z, v.x)
    f = 1 + 0.035 * math.sin(3 * a + 0.7 + 1.3 * v.y) + 0.025 * math.sin(5 * a + 2.1 - 0.8 * v.y) + 0.02 * math.sin(2 * a + 4.0)
    return Vector((v.x * f, v.y, v.z * f))


HAY_BODY = [(1.0, 0.0), (1.05, 0.22), (1.03, 0.55), (0.95, 0.92)]
HAY_TOP = [(0.99, 0.8), (0.97, 0.9), (0.88, 1.12), (0.7, 1.38), (0.47, 1.6), (0.24, 1.75), (0.05, 1.81)]


def build_haystack():
    b = Building('haystack')
    col_frustum(b, HAY_COL_R, HAY_COL_Y[0], 0.0, HAY_COL_Y[1])
    r = HAY_COL_R / math.cos(math.pi / 8)
    b.col_prism([(r * math.cos(math.pi * (i + 0.5) / 4), r * math.sin(math.pi * (i + 0.5) / 4)) for i in range(8)], 0, HAY_COL_Y[0])

    n = 16
    with moved(b, hay_wobble):
        revolve(b, S.THATCH, HAY_BODY, n=n)
        # Camada de cima: a palha de cima cobre a de baixo, com a borda pendendo para fora
        revolve(b, S.THATCH, [(0.82, 0.86)] + HAY_TOP, n=n, hints=[(0, -1)] + [(1, 0)] * (len(HAY_TOP) - 1), sharp=(1,))
        with b.details():
            band(b, S.DARK, HAY_BODY, 0.5, w=0.025, d=0.022, n=n)
            band(b, S.DARK, HAY_TOP, 1.25, w=0.025, d=0.022, n=n)
            # Cordas que descem do chapéu até a volta de baixo
            for j in range(4):
                a = 2 * math.pi * (j + 0.3) / 4
                pts = []
                for y in (1.66, 1.45, 1.25, 1.0, 0.9, 0.7, 0.5):
                    rr = (radius_at(HAY_TOP, y) if y >= 0.92 else radius_at(HAY_BODY, y)) + 0.015
                    if 0.86 <= y < 0.92:
                        rr = 1.0
                    pts.append((rr * math.cos(a), y, rr * math.sin(a)))
                AD.rope(b, S.DARK, pts, 0.012, n=3)

    # Chapéu de palha (bōshi) no alto, preso no mastro
    revolve(b, S.THATCH, [(0.2, 1.75), (0.38, 1.68), (0.32, 1.82), (0.15, 1.98), (0.045, 2.08)], n=12,
            hints=[(0, -1), (1, 0.4), (1, 0.4), (1, 0.4)], sharp=(1,))
    tube(b, S.DARK, (0, 1.9, 0), (0.02, HAY_MAST, -0.015), 0.05, 0.04, sides=6, cap1=S.DARK)     # mastro
    with b.details():
        loop = [(0.13 * math.cos(2 * math.pi * j / 8), 1.99 + 0.01 * math.sin(4 * math.pi * j / 8),
                 0.13 * math.sin(2 * math.pi * j / 8)) for j in range(9)]
        AD.rope(b, S.DARK, loop, 0.016, n=3)
    return b


# =================== quadro de avisos ===================
def plaque(b, x0, x1, y0, y1, z, columns, rng):
    """Tábua de aviso com o topo em bico, a escrita inventada e a alça que a pendura."""
    xm, peak, t = (x0 + x1) / 2, y1 + 0.07, 0.03
    outline = [(x0, y0), (x1, y0), (x1, y1), (xm, peak), (x0, y1)]
    b.quad(S.WOOD, [(x, y, z + t) for x, y in outline], out=(0, 0, 1))
    b.quad(S.WOOD, [(x, y, z) for x, y in outline], out=(0, 0, -1))
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        b.quad(S.DARK, [(ax, ay, z), (bx, by, z), (bx, by, z + t), (ax, ay, z + t)], out=(ax + bx - 2 * xm, ay + by - y0 - y1, 0))
    with b.details():
        glyphs(b, x0 + 0.04, x1 - 0.04, y0 + 0.05, y1 - 0.02, z + t + 0.003, columns, rng, size=0.075)
    b.box(S.DARK, (xm - 0.02, peak - 0.03, z + 0.005), (xm + 0.02, NB_PLATE - 0.13, z + 0.025), faces='xXZ')


def paper(b, x0, x1, y0, y1, z, columns, rng, tilt=0.0):
    """Folha de papel colada na tábua de fundo, um pouco torta, com a escrita inventada e o carimbo."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def turn(v):
        dx, dy = v.x - cx, v.y - cy
        return Vector((cx + dx * math.cos(tilt) - dy * math.sin(tilt), cy + dx * math.sin(tilt) + dy * math.cos(tilt), v.z))

    with moved(b, turn):
        b.quad(S.PAPER, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
               [(0.05, 0.05), (0.45, 0.05), (0.45, 0.45), (0.05, 0.45)], out=(0, 0, 1))
        glyphs(b, x0 + 0.03, x1 - 0.03, y0 + 0.08, y1 - 0.02, z + 0.003, columns, rng, size=0.06)
        b.quad(S.LACQUER, [(x0 + 0.03, y0 + 0.03, z + 0.003), (x0 + 0.07, y0 + 0.03, z + 0.003),
                           (x0 + 0.07, y0 + 0.07, z + 0.003), (x0 + 0.03, y0 + 0.07, z + 0.003)], out=(0, 0, 1))


def build_notice_board():
    b = Building('notice-board')
    rng = random.Random(11)
    px, pz, ph = NB_PLINTH
    rect = (-NB_POST_X - 0.07, -0.1, NB_POST_X + 0.07, 0.1)

    # Colisão do telhadinho: um sólido de quatro águas, íngreme, com as pontas inclinadas e mais curto
    # que o telhado. Não há topo plano nem aresta ao alcance de quem vem pela ponta: os pés não chegam
    # lá e ela não se pendura. (Vem antes da malha: ver col_frustum.)
    slope = math.tan(NB_ROOF['pitch'])
    half_z = rect[3] + NB_ROOF['overhang']
    eave = NB_PLATE + NB_ROOF['thickness'] - slope * NB_ROOF['overhang']
    low = eave - NB_ROOF['thickness']
    ridge = eave + slope * half_z + NB_ROOF['ridge'][1]
    col_frustum(b, half_z, low, 0.0, ridge, half_x=rect[2])

    b.box(S.STONE, (-px, 0, -pz), (px, ph, pz), faces='xXzZY', col=True)
    for sign in (1, -1):
        b.post(sign * NB_POST_X, 0, ph, NB_PLATE, size=0.14, col=False, shape='chamfer')
    with b.details():
        for sign in (1, -1):   # pedra de assento de cada poste, com a ferragem do pé
            AD.stone_base(b, sign * NB_POST_X, 0.0, ph, ph + 0.07, 0.13, 0.105, n=8)
            AD.lathe(b, S.BRONZE, sign * NB_POST_X, 0.0, [(0.08, ph + 0.07), (0.08, ph + 0.16), (0.076, ph + 0.17)], n=8,
                     smooth=False)
    x = NB_POST_X + 0.16
    b.box(S.DARK, (-x, NB_PLATE - 0.13, -0.06), (x, NB_PLATE, 0.06), along='x')                 # viga de cima
    b.box(S.DARK, (-NB_POST_X, 0.86, -0.04), (NB_POST_X, 0.96, 0.04), along='x', faces='yYzZ')   # travessa de baixo
    b.box(S.WOOD, (-NB_POST_X, 0.96, -0.012), (NB_POST_X, NB_PLATE - 0.13, 0.0), along='x', faces='zZ')  # fundo de tábuas
    with b.details():
        for sign in (1, -1):
            # Ponteiras de bronze na viga de cima e consolo recortado debaixo da ponta
            x0, x1 = sorted((sign * (x - 0.05), sign * (x + 0.006)))
            b.box(S.BRONZE, (x0, NB_PLATE - 0.136, -0.066), (x1, NB_PLATE + 0.004, 0.066), along='x', faces='xXyYzZ')
            AD.extrude(b, S.DARK, [(0.0, 0.0), (0.12, 0.0), (0.12, -0.03), (0.075, -0.045), (0.035, -0.08), (0.015, -0.13),
                                   (0.0, -0.15)], (sign * (NB_POST_X + 0.07), NB_PLATE - 0.13, 0.0), (sign, 0, 0), (0, 1, 0),
                       0.07)
        # Moldura em volta das tábuas: ripas escuras que saltam da tábua de fundo
        ya, yb, xa = 0.96, NB_PLATE - 0.13, NB_POST_X - 0.07
        for (lo, hi) in (((-xa, ya), (xa, ya + 0.035)), ((-xa, yb - 0.035), (xa, yb)),
                         ((-xa, ya), (-xa + 0.035, yb)), ((xa - 0.035, ya), (xa, yb))):
            b.box(S.DARK, (lo[0], lo[1], 0.0), (hi[0], hi[1], 0.025), along='x', faces='xXyYZ')

    roof = b.roof(rect, NB_PLATE, NB_ROOF, axis='x', gable_mat=S.WOOD, col=False, detail=True)
    b.roofs.pop()   # sem aba de colisão: ninguém se pendura aqui
    assert abs(roof['ridge_y'] - ridge) < 0.01 and abs(roof['eave_y'] - eave) < 0.01
    peak = roof['ridge_y'] - NB_ROOF['ridge'][1] - NB_ROOF['thickness']
    for z in (rect[1], rect[3]):  # forro por dentro
        b.quad(S.WOOD, [(rect[0], NB_PLATE, z), (rect[2], NB_PLATE, z), (rect[2], peak, 0), (rect[0], peak, 0)], out=(0, -1, 0))

    plaque(b, -0.26, 0.3, 1.42, 1.98, 0.07, 4, rng)
    plaque(b, 0.3, 0.6, 1.16, 1.62, 0.03, 2, rng)
    with b.details():
        paper(b, -0.64, -0.3, 1.3, 1.82, 0.004, 3, rng, tilt=0.03)
        paper(b, -0.6, -0.3, 1.02, 1.26, 0.004, 2, rng, tilt=-0.05)
        paper(b, 0.33, 0.6, 1.66, 2.06, 0.004, 2, rng, tilt=0.04)

    # Colisão: os dois postes e as tábuas numa placa fina (a base de pedra já tem a dela)
    b.col_box((rect[0], ph, -0.1), (rect[2], low, 0.1))
    return b


def layout_offsets(pieces, cols=3, gap=2.0):
    """Onde o finish põe cada peça na prévia, relativo à primeira (o mesmo cálculo dele)."""
    offs, x, z, row_depth = [], 0.0, 0.0, 0.0
    for i, b in enumerate(pieces):
        lo, hi = _bounds([b], [Vector()])
        if i and i % cols == 0:
            x, z, row_depth = 0.0, z - row_depth - gap, 0.0
        offs.append(Vector((x - lo.x, 0, z - hi.z)))
        x += hi.x - lo.x + gap
        row_depth = max(row_depth, hi.z - lo.z)
    return [o - offs[0] for o in offs]


# Closes: (peça, rótulo, quadro com o centro no espaço da peça)
CLOSE = [
    ('cart', 'cart', dict(az=40, el=20, center=(0.0, 0.6, 0.0), size=3.4)),
    ('cart', 'wheel', dict(az=75, el=8, center=(0.7, 0.55, -0.77), size=1.5)),
    ('barrels', 'barrels', dict(az=30, el=22, center=(0.0, 0.4, 0.0), size=1.8)),
    ('rice-bales', 'bales', dict(az=30, el=18, center=(0.0, 0.55, 0.0), size=1.8)),
    ('rice-rack', 'rack', dict(az=30, el=14, center=(0.0, 0.9, 0.0), size=4.2)),
    ('haystack', 'haystack', dict(az=30, el=14, center=(0.0, 1.2, 0.0), size=3.0)),
    ('notice-board', 'notice', dict(az=20, el=10, center=(0.0, 1.3, 0.0), size=3.0)),
]

if __name__ == '__main__':
    pieces = [build_cart(), build_barrels(), build_bales(), build_rack(), build_haystack(), build_notice_board()]
    rel = dict(zip([p.name for p in pieces], layout_offsets(pieces)))
    closeups = [(label, dict(shot, center=tuple(rel[name] + Vector(shot['center'])))) for name, label, shot in CLOSE]
    finish(pieces, name='village-props', budget=max(BUDGET.values()), cols=3, closeups=closeups)
    for piece in pieces:  # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'VILLAGE_PROPS AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
