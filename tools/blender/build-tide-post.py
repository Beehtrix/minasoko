"""
Estaca de maré: um tronco aplainado de seção quadrada com as quinas chanfradas, fincado no lodo da
beira-mar, para o jogador ler o nível da água. Uma peça só, `tide-post` (+ `tide-post_col`).

A ORIGEM É O NÍVEL MÉDIO DO MAR (y = 0), não o chão: o jogo põe a peça em y = 0 absoluto e as marcas
ficam nas alturas verdadeiras da maré (baixa -0,9 m, alta +0,8 m). A estaca vai da ponta
apontada em -2,6 m (enterrada; o terreno tapa) até o topo chanfrado em +1,88 m; por isso a peça é
`sunk`.

De baixo para cima:
  - ponta de estaca e tronco de 0,18 x 0,18 m, quinas chanfradas (oito faces);
  - riscos entalhados e caiados de gofun (branco de concha) a cada 0,25 m de -1,0 a +1,0: os de
    0,5 em 0,5 m dão a volta inteira, os do meio são curtos e só nas quatro faces largas (o de
    +0,75 não existe: ficaria colado embaixo da tira vermelha);
  - na MÁXIMA (+0,8 m), uma tira de pano vermelho desbotado amarrada em volta, com o nó e as duas
    pontas caindo no lado +x;
  - abaixo de +0,8 a madeira é molhada e escura, com a faixa de alga verde no meio da maré, o lodo
    mais carregado embaixo, manchas e cracas (no `_detail`); acima, madeira seca, cinza de sal
    (não há textura de madeira cinza: é a arch-granite esticada no comprimento, que vira veio);
  - na face da frente (+z), uma tabuinha pregada com 汐見 (shiomi, "olhar a maré") pintado a pincel.

As cores da madeira molhada, da alga, do lodo, da tinta e da caiação vão na cor de vértice
(`finish(tint=...)`): a oclusão assada, que o jogo multiplica pela textura, é multiplicada pelo tom
de cada zona. A oclusão é assada sem o chão provisório (`ao_ground={}`): o plano em y = 0
escureceria justamente a faixa da maré.

Colisão: uma caixa só, do tamanho do tronco, de -2,6 m até o topo.

Rodar:  blender -b -P tools/blender/build-tide-post.py   (ou: npm run assets:build -- tide-post)
Gera:   assets-src/tide-post.blend, frontend/public/assets/models/tide-post.glb,
        docs/previews/tide-post.png (+ -marks, -top, -distance, -far)
"""
import contextlib
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402
from lib.textures import fbm2, smoothstep  # noqa: E402

T = S.TILE_M

# ---------- maré (mundo; o mar médio é y = 0) ----------
HIGH = 0.8                       # máxima: a tira vermelha fica centrada aqui
LOW = -0.9                       # mínima (só para referência: o lodo começa a carregar daí para baixo)

# ---------- medidas da estaca ----------
H = 0.09                         # meia seção (0,18 m de face a face)
C = 0.022                        # chanfro das quinas
BOTTOM = -2.6                    # ponta enterrada
POINT_Y = -2.3                   # onde a ponta começa a afinar
SHAFT_TOP = 1.78                 # topo da seção cheia
TOP_Y = 1.88                     # topo do chanfro (o alto da peça)
TOP_K = 0.45                     # tamanho da tampa do topo em relação à seção
# A superfície pula a faixa de HIGH - GAP a HIGH + GAP, que a tira vermelha (com as beiradas) tapa:
# assim nenhum canto fica em +0,8 e a cor de vértice muda seca/molhada de uma vez, sem degradê
GAP = 0.02
WET_ROWS = np.linspace(-1.25, HIGH - GAP, 12)   # anéis na parte molhada (ruído da cor nos vértices)
DRY_ROWS = [HIGH + GAP, 1.3, SHAFT_TOP]

# Madeira seca, cinza-prateada de sal: não há textura de madeira cinza, então a parte seca usa a
# arch-granite (cinza manchado) esticada no comprimento: as manchas viram veios compridos
DRY_MAT = S.GRANITE
DRY_UV = (2.5, 0.12)             # escala do u (em volta) e do v (ao longo) da textura na parte seca

# ---------- marcas ----------
MARKS = [round(-1.0 + 0.25 * i, 2) for i in range(9)]   # -1,0 ... +1,0
MARK_LONG_H, MARK_SHORT_H, MARK_ZERO_H = 0.03, 0.022, 0.042
MARK_SHORT_W = 0.075             # largura do risco curto, no meio de cada face larga
MARK_OUT = 0.004                 # quanto a caiação sobressai da madeira
BAND_H, BAND_OUT = 0.075, 0.012  # tira vermelha: altura e espessura

# ---------- tabuinha ----------
TAB_X, TAB_Y0, TAB_Y1, TAB_T = 0.064, 1.1, 1.54, 0.02

BARNACLES = 11                   # cracas (10 triângulos cada)


# =================== planta e anéis ===================
def plan(d=0.0):
    """Os oito cantos da seção chanfrada (x, z), afastados `d` para fora. Face k vai do canto k ao k+1:
    0 = +x, 2 = +z (frente), 4 = -x, 6 = -z; as ímpares são os chanfros."""
    a, c = H, H - C
    pts = [(a, -c), (a, c), (c, a), (-c, a), (-a, c), (-a, -c), (-c, -a), (c, -a)]
    if not d:
        return pts
    n = normals()
    out = []
    for i, (x, z) in enumerate(pts):
        na, nb = n[i - 1], n[i]
        k = d / (1 + na[0] * nb[0] + na[1] * nb[1])
        out.append((x + k * (na[0] + nb[0]), z + k * (na[1] + nb[1])))
    return out


def normals():
    """Normal (x, z) para fora de cada uma das oito faces."""
    a, c = H, H - C
    pts = [(a, -c), (a, c), (c, a), (-c, a), (-a, c), (-a, -c), (-c, -a), (c, -a)]
    n = []
    for i in range(8):
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % 8]
        ex, ez = x1 - x0, z1 - z0
        L = math.hypot(ex, ez)
        n.append((ez / L, -ex / L))
    return n


def lean(y):
    """Desvio do eixo (x, z) na altura y: a estaca não é reta de máquina (empenou e foi batida torta)."""
    return 0.006 * math.sin(0.9 * y + 0.7) + 0.002 * math.sin(3.1 * y), 0.005 * math.sin(0.7 * y - 0.4)


def ring(y, d=0.0, k=1.0):
    ox, oz = lean(y)
    return [(ox + x * k, y, oz + z * k) for x, z in plan(d)]


def face_len(k):
    (x0, z0), (x1, z1) = plan()[k], plan()[(k + 1) % 8]
    return math.hypot(x1 - x0, z1 - z0)


def face_u0(k):
    """Início do u de cada face: cada uma cai no meio de uma tábua da textura, sem pegar a fresta."""
    return k * 0.125 + 0.03


@contextlib.contextmanager
def stretched(b, mat, su, sv):
    """Escala o UV de tudo o que for desenhado com `mat` dentro do `with` (veio comprido)."""
    mb = b.mb(mat)
    first = len(mb.faces)
    yield
    for i in range(first, len(mb.faces)):
        mb.uvs[i] = [(u * su, v * sv) for u, v in mb.uvs[i]]


def side(b, mat, ya, yb, d=0.0, faces=range(8), span=(0.0, 1.0)):
    """Faixa da superfície entre os anéis ya e yb, afastada `d`; `span` corta só um trecho de cada face."""
    ra, rb = ring(ya, d), ring(yb, d)
    n = normals()
    for k in faces:
        j = (k + 1) % 8
        t0, t1 = span

        def lerp(r, t, k=k, j=j):
            return tuple(r[k][i] + (r[j][i] - r[k][i]) * t for i in range(3))

        pts = [lerp(ra, t0), lerp(ra, t1), lerp(rb, t1), lerp(rb, t0)]
        L = face_len(k)
        u0 = face_u0(k) + t0 * L / T
        u1 = face_u0(k) + t1 * L / T
        b.quad(mat, pts, [(u0, ya / T), (u1, ya / T), (u1, yb / T), (u0, yb / T)], out=(n[k][0], 0, n[k][1]))


def lip(b, mat, y, d, up, faces=range(8), span=(0.0, 1.0)):
    """Beirada horizontal entre a superfície e a peça afastada `d` (em cima: up=1; embaixo: up=-1)."""
    r0, r1 = ring(y), ring(y, d)
    for k in faces:
        j = (k + 1) % 8
        t0, t1 = span

        def lerp(r, t, k=k, j=j):
            return tuple(r[k][i] + (r[j][i] - r[k][i]) * t for i in range(3))

        b.quad(mat, [lerp(r0, t0), lerp(r0, t1), lerp(r1, t1), lerp(r1, t0)], out=(0, up, 0))


# =================== partes ===================
def shaft(b):
    """Ponta e tronco: a parte molhada (arch-wood, anéis apertados para o ruído da cor) e a seca."""
    n = normals()
    # ponta de estaca: oito triângulos até o bico
    tip = (lean(BOTTOM)[0], BOTTOM, lean(BOTTOM)[1])
    r = ring(POINT_Y)
    for k in range(8):
        j = (k + 1) % 8
        L = face_len(k)
        u0 = face_u0(k)
        b.quad(S.WOOD, [r[k], r[j], tip], [(u0, POINT_Y / T), (u0 + L / T, POINT_Y / T), (u0 + L / 2 / T, BOTTOM / T)],
               out=(n[k][0], -0.4, n[k][1]))
    rows = [POINT_Y] + [float(y) for y in WET_ROWS]
    for ya, yb in zip(rows, rows[1:]):
        side(b, S.WOOD, ya, yb)
    with stretched(b, DRY_MAT, *DRY_UV):
        for ya, yb in zip(DRY_ROWS, DRY_ROWS[1:]):
            side(b, DRY_MAT, ya, yb)
        top(b)


def top(b):
    """Topo chanfrado (as quatro águas e os chanfros) e a tampa com o miolo da tora."""
    n = normals()
    ra, rb = ring(SHAFT_TOP), ring(TOP_Y, k=TOP_K)
    slope = math.hypot(H * (1 - TOP_K), TOP_Y - SHAFT_TOP)
    v0, v1 = SHAFT_TOP / T, (SHAFT_TOP + slope) / T
    for k in range(8):
        j = (k + 1) % 8
        L, u0 = face_len(k), face_u0(k)
        inset = L * (1 - TOP_K) / 2 / T
        b.quad(DRY_MAT, [ra[k], ra[j], rb[j], rb[k]], [(u0, v0), (u0 + L / T, v0), (u0 + L / T - inset, v1), (u0 + inset, v1)],
               out=(n[k][0], 1.1, n[k][1]))
    b.quad(DRY_MAT, rb, out=(0, 1, 0))


def marks(b):
    """Riscos caiados: os de 0,5 em 0,5 m dão a volta; os outros, curtos, nas quatro faces largas."""
    for y in MARKS:
        if abs(y - HIGH) < 0.1:   # o de +0,75 ficaria colado embaixo da tira vermelha: ela faz o papel dele
            continue
        long_ = abs(y * 2 - round(y * 2)) < 1e-6
        h = MARK_ZERO_H if y == 0 else (MARK_LONG_H if long_ else MARK_SHORT_H)
        if long_:
            side(b, S.PLASTER, y - h / 2, y + h / 2, MARK_OUT)
        else:
            L = face_len(0)
            span = (0.5 - MARK_SHORT_W / 2 / L, 0.5 + MARK_SHORT_W / 2 / L)
            side(b, S.PLASTER, y - h / 2, y + h / 2, MARK_OUT, faces=(0, 2, 4, 6), span=span)


def high_band(b):
    """A tira vermelha da máxima, com as beiradas, o nó e as duas pontas caindo na face +x."""
    y0, y1 = HIGH - BAND_H / 2, HIGH + BAND_H / 2
    side(b, S.LACQUER, y0, y1, BAND_OUT)
    lip(b, S.LACQUER, y1, BAND_OUT, 1)
    lip(b, S.LACQUER, y0, BAND_OUT, -1)
    ox, oz = lean(HIGH)
    x = ox + H + BAND_OUT
    # nó: um bolo de pano sobre a tira
    b.box(S.LACQUER, (x - 0.004, HIGH - 0.03, oz - 0.03), (x + 0.026, HIGH + 0.03, oz + 0.025), faces='XyYzZ')
    # pontas: tiras finas e chatas caindo do nó, abrindo um pouco
    with b.details():
        for dz, end in ((-0.012, (x + 0.03, HIGH - 0.24, oz - 0.06)), (0.012, (x + 0.02, HIGH - 0.19, oz + 0.05))):
            A_ = (x + 0.012, HIGH - 0.02, oz + dz)
            b.beam(S.LACQUER, A_, end, w=0.04, h=0.006, ends=False)


def tablet(b):
    """Tabuinha pregada na frente (+z), acima da máxima, com 汐見 pintado a pincel."""
    ox, oz = lean((TAB_Y0 + TAB_Y1) / 2)
    z0 = oz + H + 0.002
    z1 = z0 + TAB_T
    with stretched(b, DRY_MAT, *DRY_UV):
        b.box(DRY_MAT, (ox - TAB_X, TAB_Y0, z0), (ox + TAB_X, TAB_Y1, z1), faces='xXyYZ')
    zf = z1 + 0.0015

    def stroke(x0, y0, x1, y1, w0, w1=None):
        """Pincelada de (x0, y0) a (x1, y1), engrossando de w0 para w1 (afina no fim, como pincel)."""
        w1 = w0 * 0.6 if w1 is None else w1
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        px, py = -dy / L, dx / L
        pts = [(ox + x0 + px * w0 / 2, y0 + py * w0 / 2, zf), (ox + x0 - px * w0 / 2, y0 - py * w0 / 2, zf),
               (ox + x1 - px * w1 / 2, y1 - py * w1 / 2, zf), (ox + x1 + px * w1 / 2, y1 + py * w1 / 2, zf)]
        b.quad(S.DARK, pts, out=(0, 0, 1))

    # 汐見 (shiomi, "olhar a maré"), de cima para baixo, em pinceladas simples
    c = TAB_Y1 - 0.105
    stroke(-0.046, c + 0.052, -0.034, c + 0.04, 0.013)          # 氵: dois pingos e o traço que sobe
    stroke(-0.05, c + 0.014, -0.037, c + 0.002, 0.013)
    stroke(-0.048, c - 0.052, -0.03, c - 0.016, 0.012)
    stroke(0.012, c + 0.058, -0.012, c + 0.018, 0.012)          # 夕: ノ, a dobra da フ e o pingo
    stroke(0.002, c + 0.042, 0.042, c + 0.042, 0.011, 0.012)
    stroke(0.042, c + 0.042, -0.012, c - 0.058, 0.013)
    stroke(0.0, c + 0.014, 0.018, c + 0.0, 0.012)
    c -= 0.19
    stroke(-0.03, c + 0.06, -0.03, c - 0.008, 0.012, 0.011)     # 目: lados, topo, dois traços e o fundo
    stroke(0.03, c + 0.06, 0.03, c - 0.008, 0.012, 0.011)
    stroke(-0.03, c + 0.06, 0.03, c + 0.06, 0.011, 0.011)
    stroke(-0.03, c + 0.037, 0.03, c + 0.037, 0.009, 0.009)
    stroke(-0.03, c + 0.015, 0.03, c + 0.015, 0.009, 0.009)
    stroke(-0.03, c - 0.008, 0.03, c - 0.008, 0.011, 0.011)
    stroke(-0.012, c - 0.008, -0.044, c - 0.062, 0.013)         # 儿: perna da esquerda e a da direita com o gancho
    stroke(0.014, c - 0.008, 0.016, c - 0.058, 0.012, 0.012)
    stroke(0.016, c - 0.058, 0.05, c - 0.054, 0.012)


def barnacles(b):
    """
    Cracas: tronquinhos de quatro lados (um cone de boca chata, de longe) em grupos de dois ou três
    grudados nas faces, mais para baixo, onde a água fica mais tempo (no `_detail`).
    """
    rng = np.random.default_rng(7)
    n = normals()
    groups = [(-0.95, 2, 0.6), (-0.8, 6, 0.3), (-0.62, 3, 0.5), (-0.4, 0, 0.4), (-0.2, 5, 0.7)]
    count = 0
    with b.details():
        for gy, k, gt in groups:
            for _ in range(3 if count < 6 else 2):
                if count == BARNACLES:
                    return
                count += 1
                y = gy + rng.uniform(-0.05, 0.05)
                t = min(max(gt + rng.uniform(-0.25, 0.25), 0.15), 0.85)
                r = ring(y)
                p = [r[k][i] + (r[(k + 1) % 8][i] - r[k][i]) * t for i in range(3)]
                nx, nz = n[k]
                tx, tz = -nz, nx                           # tangente da face
                s = 0.013 + 0.01 * rng.random()
                h = s * 0.6
                a0 = rng.random() * math.pi / 2

                def at(rad, a, lift):
                    u, v = rad * math.cos(a), rad * math.sin(a)
                    return (p[0] + tx * u + nx * lift, p[1] + v, p[2] + tz * u + nz * lift)

                base = [at(s, a0 + i * math.pi / 2, 0.0) for i in range(4)]
                top = [at(s * 0.5, a0 + i * math.pi / 2, h) for i in range(4)]
                for i in range(4):
                    j = (i + 1) % 4
                    m = a0 + (i + 0.5) * math.pi / 2
                    out = (tx * math.cos(m) + nx * 0.6, math.sin(m), tz * math.cos(m) + nz * 0.6)
                    b.quad(S.GRANITE, [base[i], base[j], top[j], top[i]], out=out)
                b.quad(S.GRANITE, top, out=(nx, 0, nz))


# =================== cores de vértice ===================
def mix(a, b_, t):
    t = float(t)
    return np.asarray(a) * (1 - t) + np.asarray(b_) * t


# Multiplicadores lineares da textura arch-wood (a conta é em luz linear: 0,5 só escurece ~25% na tela)
DRY = (0.9, 0.97, 1.0)            # madeira seca, desbotada de sal (puxa um pouco para o cinza)
WET_TOP = (0.3, 0.28, 0.25)       # logo abaixo da máxima: molhada, escura
WET = (0.24, 0.24, 0.19)
ALGAE = (0.2, 0.42, 0.1)          # faixa de alga no meio da maré (o verde precisa vencer o vermelho da madeira)
SLIME = (0.16, 0.19, 0.08)        # lodo carregado perto da mínima
MUD = (0.12, 0.11, 0.08)          # enterrado no lodo


def tint(piece, mat, p, n, center=None):
    """
    Multiplicador RGB de cada canto (`finish(tint=...)`): o tom da zona da maré em que ele está.
    A superfície da estaca não tem anel em +0,8 (ver `shaft`), então cada canto cai de um lado só.
    """
    y = np.array([p.y])
    ang = np.array([math.atan2(p.x, p.z) / (2 * math.pi) + 0.5])
    noise = fbm2(ang * 4, y * 3.2, 4, period=(4, None), seed=3)[0]            # manchas grandes
    fine = fbm2(ang * 8, y * 9.0, 3, period=(8, None), seed=11)[0]            # manchas pequenas
    y = p.y
    wet = y < HIGH
    if mat == S.WOOD:
        if not wet:
            return tuple(np.asarray(DRY) * (1 + 0.06 * noise + 0.04 * fine))
        w = mix(WET_TOP, WET, smoothstep(0.0, 0.55, HIGH - y))
        algae = np.clip(math.exp(-((y + 0.15) / 0.38) ** 2) * 0.95 + 0.45 * noise + 0.25 * fine, 0, 1)
        w = mix(w, ALGAE, algae)
        w = mix(w, SLIME, smoothstep(-0.35, -0.95, y) * (0.75 + 0.25 * noise))
        w = mix(w, MUD, smoothstep(-1.0, -1.3, y))
        return tuple(w * (1 + 0.12 * noise + 0.1 * fine))
    if mat == S.PLASTER:   # caiação dos riscos: limpa em cima, encardida e verde embaixo
        c = mix((0.7, 0.68, 0.6), (0.5, 0.56, 0.4), smoothstep(0.3, -0.9, y)) if wet else np.array((0.88, 0.88, 0.86))
        return tuple(c * (1 + 0.07 * fine))
    if mat == S.LACQUER:   # pano vermelho desbotado
        return tuple(np.array((0.95, 0.88, 0.86)) * (1 + 0.08 * noise + 0.06 * fine))
    if mat == S.DARK:      # tinta das pinceladas
        return (0.28, 0.28, 0.28)
    if mat == DRY_MAT and not wet:   # madeira seca (e a tabuinha): cinza de sal
        return tuple(np.array((1.0, 0.97, 0.93)) * (1 + 0.07 * noise + 0.05 * fine))
    if mat == S.GRANITE:   # cracas: brancas encardidas
        return tuple(mix((1.0, 0.98, 0.92), (0.72, 0.74, 0.62), smoothstep(-0.2, -1.0, y)) * (0.9 + 0.1 * fine))
    return None


def build():
    b = Building('tide-post')
    shaft(b)
    marks(b)
    high_band(b)
    tablet(b)
    barnacles(b)
    b.col_box((-H, BOTTOM, -H), (H, TOP_Y, H))
    return b


CLOSE = [
    ('marks', dict(az=25, el=6, center=(0.0, 0.05, 0.0), size=2.6, res=(700, 900))),
    ('top', dict(az=30, el=12, center=(0.0, 1.4, 0.0), size=1.1, res=(700, 900))),
    # ~18 m de distância: o quadro de 12 m é o que uma câmera de jogo vê nessa distância
    ('distance', dict(az=20, el=4, center=(0.0, 0.0, 0.0), size=12.0, res=(640, 540))),
]
# Sem chão provisório na oclusão: o chão de verdade (o lodo) fica abaixo do 0 e muda com o lugar;
# o plano no 0 escureceria a faixa da maré, que é justamente o que o jogador lê
finish(build(), budget=600, sunk=('tide-post',), closeups=CLOSE, ao_ground={}, tint=tint)
