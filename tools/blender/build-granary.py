"""
Celeiro de arroz sobre estacas (takakura): o depósito da aldeia, erguido do chão em seis estacas
grossas para fugir da umidade e dos ratos. Em cima de cada estaca, o disco guarda-rato; sobre elas
as vigas, o piso com uma galeria em volta, o corpo de toras encaixadas que abre para cima e um
telhado de palha pesado, maior que o corpo. Uma escada de tronco entalhado encosta na frente e,
embaixo, ficam os fardos de arroz (tawara), dois barris e feixes de palha.

Kit 2 (detalhado): estacas roliças sobre pedras, com o disco de madeira guarda-rato (nezumi-gaeshi)
no topo; paredes de toras de seção triangular empilhadas (azekura), com as pontas cruzadas nos
cantos; porta de tábuas recuada entre batentes, verga, soleira, tranca de madeira (kannuki) em
suportes, um amuleto de papel e a corda sagrada com tiras de papel em cima; respiros com grade nas
paredes dos lados; palha com rolos no beiral, camadas e espigões; sela de palha na cumeeira com as
varas cruzadas (karasu-odori) e a vara comprida por cima; capa de palha e corda nos pendurados das
paredes; fardos com as tampas e as amarras, barris de aduelas com arcos. A colisão é a mesma da
versão anterior.

Por onde a Nagi anda:
  - passa andando por baixo, entre as estacas (1,90 m livres; o vão da direita fica desimpedido);
  - de fora, pula e se pendura na borda da galeria (topo a 2,20 m), sobe e dá a volta nela, debaixo
    do beiral de palha (1,88 m livres; o telhado vai sem caibros para nada descer mais que isso);
  - a palha escorrega de propósito; a escada de tronco é enfeite (sem colisão).

Rodar:  blender -b -P tools/blender/build-granary.py   (ou: npm run assets:build -- granary)
Gera:   assets-src/granary.blend, frontend/public/assets/models/granary.glb,
        docs/previews/granary.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

T = S.TILE_M
B = S.KEN                     # meia largura do corpo no piso (planta de 2 x 2 ken)
GALLERY = 0.88                # largura da galeria: com menos de ~0,82 m a Nagi não cabe em pé ao subir
G = B + GALLERY               # meia largura do piso
UNDER = 1.9                   # altura livre embaixo: face de baixo das tábuas guarda-rato
FLOOR = 2.2                   # topo do piso e da galeria
HEAD = 1.88                   # altura livre na galeria, do piso até a palha do beiral
STAKE = 0.3                   # lado das estacas (colisão)
SX, SZ = (-1.72, 0.0, 1.72), (-1.72, 1.72)   # eixos das seis estacas
EAVE = G + 0.12               # meia largura do telhado no beiral (cobre a galeria)
TOP = B + 0.26                # meia largura do corpo no topo das paredes (abre para cima)
PITCH = math.radians(46)
HIP = 0.82                    # quatro águas até 4/5 da subida; em cima, uma cumeeira curta

# Topo das paredes: o que falta para o beiral de palha ficar HEAD acima da galeria (a conta é a
# mesma de Building.roof: quanto o telhado desce da linha da parede até a borda)
_tw = (EAVE - TOP) / EAVE
_sag = S.ROOF_THATCH['sag']
PLATE = FLOOR + HEAD + math.tan(PITCH) * EAVE * ((1 - _sag) * _tw + _sag * _tw * _tw)

# Porta e toras das paredes
DOOR_HALF = 0.48
DOOR_Y0 = FLOOR + 0.13        # soleira
DOOR_Y1 = FLOOR + 1.5         # face de baixo da verga
DOOR_TOP = DOOR_Y1 + 0.14     # topo da verga: uma junta de toras cai aqui
LOG_D = 0.09                  # quanto a tora sai da face de dentro (a aresta fica na face antiga da parede)
COURSE = (DOOR_TOP - FLOOR) / 7   # altura de uma tora
LOG_END = 0.14                # quanto as pontas das toras passam do canto


def half_at(y):
    """Meia largura do corpo na altura y (as paredes abrem para cima)."""
    return B + (TOP - B) * (y - FLOOR) / (PLATE - FLOOR)


def lathe(b, mat, p0, p1, profile, n, phase=0.0, caps='end', smooth=True):
    """
    Sólido de revolução de `n` lados em volta do eixo p0 -> p1 (em qualquer direção).
    `profile` = [(fração do eixo, raio)]. A textura dá a volta em u e segue o eixo em v.
    `caps`: 'end', 'both' ou ''. `smooth`: sombreamento liso (o kit só gira em volta do eixo y).
    """
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    length = d.length
    d.normalize()
    ref = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, 1))
    u = d.cross(ref).normalized()
    v = d.cross(u)
    girth = 2 * math.pi * max(r for _, r in profile) / n

    def ring(f, r):
        return [p0 + d * (f * length) + (u * math.cos(a) + v * math.sin(a)) * max(r, 1e-4)
                for a in (phase + 2 * math.pi * i / n for i in range(n))]

    P = [ring(f, r) for f, r in profile]
    UV = [[(j * girth / T, f * length / T) for j in range(n + 1)] for f, _ in profile]
    AD.grid(b, mat, P, UV, smooth=smooth, closed=True, inside=p0 + d * (length / 2))
    if caps in ('end', 'both'):
        b.quad(mat, P[-1], out=d)
    if caps == 'both':
        b.quad(mat, P[0], out=-d)


# =================== estacas e piso ===================
def stake(b, x, z):
    """
    Estaca roliça sobre uma pedra de base, com o disco guarda-rato (nezumi-gaeshi) no topo.
    A colisão é a mesma caixa de antes.
    """
    s = STAKE / 2
    AD.stone_base(b, x, z, 0.0, 0.14, 0.3, 0.24, n=8)
    AD.column(b, S.DARK, x, z, 0.1, UNDER + 0.05, 0.155, 0.145, n=10)
    # Disco: chanfrado embaixo (o rato não acha onde agarrar), borda reta e tampo plano
    # (a borda de baixo fica a 1,83 m: acima da cabeça da Nagi, que passa ao lado)
    AD.lathe(b, S.WOOD, x, z, [(0.15, UNDER - 0.06), (0.4, UNDER - 0.07), (0.45, UNDER - 0.045), (0.45, UNDER + 0.04),
                               (0.42, UNDER + 0.065), (0.16, UNDER + 0.065)], n=12, sharp=(1, 2, 3, 4))
    with b.details():   # anel de ferro logo abaixo do disco
        AD.lathe(b, S.DARK, x, z, [(0.168, UNDER - 0.16), (0.168, UNDER - 0.08)], n=10)
    b.col_box((x - s, 0, z - s), (x + s, UNDER, z + s))


# =================== corpo de toras (azekura) ===================
def log(b, side, ya, yb, l0, l1):
    """
    Uma tora horizontal da parede `side` ('+z', '-z', '+x' ou '-x'), de seção em ponta para fora
    (a aresta fica na face antiga da parede, as quinas em V marcam as juntas), entre as alturas
    ya e yb e, ao longo da parede, de l0 a l1.
    """
    ym = (ya + yb) / 2
    h = half_at(ym)
    sgn = 1 if side[0] == '+' else -1
    k = LOG_D * 0.32
    prof = [(0.0, ya), (0.0, yb), (k, yb), (LOG_D, ym), (k, ya)]
    if side[1] == 'z':
        origin, out = ((l0 + l1) / 2, 0.0, sgn * (h - LOG_D)), (0, 0, sgn)
    else:
        origin, out = (sgn * (h - LOG_D), 0.0, (l0 + l1) / 2), (sgn, 0, 0)
    AD.extrude(b, S.WOOD, prof, origin, out, (0, 1, 0), l1 - l0, grain='u')


def body(b):
    """
    Corpo: quatro panos de toras empilhadas. As toras da frente e de trás e as dos lados ficam
    desencontradas meia tora e passam do canto, cruzando as pontas. Atrás delas, o pano escuro de
    antes (só aparece nas frestas). A colisão é o mesmo bloco.
    """
    for sx, sz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        def p(side, y):  # ponto do pano: `side` = -1 ou +1 ao longo dele
            h = half_at(y) - LOG_D
            return (side * h, y, sz * h) if sz else (sx * h, y, side * h)
        pts = [p(-1, FLOOR), p(1, FLOOR), p(1, PLATE), p(-1, PLATE)]
        b.quad(S.DARK, pts, out=(sx, 0, sz))

    door_open = DOOR_HALF + 0.06
    for side in ('+z', '-z', '+x', '-x'):
        shift = 0.0 if side[1] == 'z' else COURSE / 2   # os lados ficam meia tora abaixo
        k = 0
        while FLOOR + k * COURSE - shift < PLATE - 0.04:
            ya = max(FLOOR, FLOOR + k * COURSE - shift)
            yb = min(PLATE, FLOOR + (k + 1) * COURSE - shift)
            k += 1
            e = half_at((ya + yb) / 2) + LOG_END
            if side == '+z' and ya < DOOR_TOP - 1e-6:
                log(b, side, ya, yb, -e, -door_open)
                log(b, side, ya, yb, door_open, e)
            else:
                log(b, side, ya, yb, -e, e)
    # A Nagi não entra: um bloco só, na largura do piso (em cima as paredes passam um pouco dele)
    b.col_box((-B, FLOOR, -B), (B, PLATE, B))


def door(b):
    """
    Porta de tábuas recuada na frente: batentes, soleira e verga saindo das toras, travessas e a
    tranca de madeira (kannuki) atravessada em três suportes; amuleto de papel e, sobre a verga, a
    corda sagrada com tiras de papel. Tudo encostado na parede (no máximo ~0,1 m para fora).
    """
    half = DOOR_HALF

    def zw(y, off=0.0):   # face de fora das toras (a aresta) na altura y
        return half_at(y) + off

    plane = -LOG_D + 0.015   # a porta fica no fundo das toras
    y0, y1 = DOOR_Y0, DOOR_Y1
    b.quad(S.PANELS, [(-half, y0, zw(y0, plane)), (half, y0, zw(y0, plane)), (half, y1, zw(y1, plane)),
                      (-half, y1, zw(y1, plane))], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, 0, 1),
           rect=S.PANEL['door'])
    # Batentes (acompanham a parede que abre para cima), soleira e verga com as pontas para os lados
    for s in (1, -1):
        b.beam(S.DARK, (s * (half + 0.06), FLOOR, zw(FLOOR, -LOG_D / 2 + 0.02)),
               (s * (half + 0.06), y1, zw(y1, -LOG_D / 2 + 0.02)), 0.12, LOG_D + 0.04, ends=False)
    b.box(S.DARK, (-half - 0.2, FLOOR, zw(FLOOR, -LOG_D)), (half + 0.2, y0, zw(FLOOR, 0.04)), along='x', faces='xXYZ')
    b.box(S.DARK, (-half - 0.32, y1, zw(y1, -LOG_D)), (half + 0.32, DOOR_TOP, zw(DOOR_TOP, 0.05)), along='x',
          faces='xXyYZ')
    # Travessas da porta
    for ya in (y0 + 0.16, y1 - 0.2):
        z = zw(ya, plane)
        b.box(S.DARK, (-half + 0.03, ya - 0.05, z), (half - 0.03, ya + 0.05, z + 0.025), along='x', faces='xXyYZ')
    # Tranca: suportes nos batentes e no meio, e a barra por cima
    ym = (y0 + y1) / 2 + 0.05
    zb = zw(ym, -0.02)
    for x in (-(half + 0.06), 0.0, half + 0.06):
        z0 = zw(ym, plane if x == 0.0 else 0.02)
        b.box(S.DARK, (x - 0.05, ym - 0.1, z0), (x + 0.05, ym + 0.1, zb + 0.075), faces='xXyYZ')
    b.box(S.WOOD, (-half - 0.24, ym - 0.05, zb), (half + 0.24, ym + 0.05, zb + 0.065), along='x', faces='xXyYZ')
    with b.details():
        # Amuleto de papel (ofuda) acima da tranca e a argola de puxar
        za = zw(ym + 0.35, plane + 0.032)
        b.quad(S.PAPER, [(0.12, ym + 0.2, za), (0.22, ym + 0.2, za), (0.22, ym + 0.5, za), (0.12, ym + 0.5, za)],
               uvs=[(0, 0), (0.05, 0), (0.05, 0.1), (0, 0.1)], out=(0, 0, 1))
        AD.rope(b, S.BRONZE, [(-0.2 + 0.06 * math.sin(a), ym - 0.24 + 0.06 * math.cos(a), zw(ym - 0.24, plane + 0.03))
                              for a in (2 * math.pi * i / 8 for i in range(9))], 0.012, n=4)
        # Corda sagrada na frente da verga, com três tiras de papel
        zr = zw(DOOR_TOP, 0.075)
        xe = half + 0.24
        n = 10
        for phase in (0.0, math.pi):
            pts = []
            for i in range(n + 1):
                t = -1 + 2 * i / n
                a = phase + t * 4 * math.pi
                c = Vector((t * xe, DOOR_TOP - 0.05 - 0.05 * (1 - t * t), zr))
                pts.append(c + Vector((0, math.cos(a), math.sin(a) * 0.4)) * 0.018)
            AD.rope(b, S.THATCH, pts, 0.022, n=5, twist=1.5)
        for t in (-0.5, 0.0, 0.5):
            AD.shide(b, t * xe - 0.03, DOOR_TOP - 0.1 - 0.05 * (1 - t * t), zr + 0.01, length=0.26, width=0.06)


def vent(b, sx):
    """Respiro alto na parede do lado `sx`: moldura escura saindo das toras, fundo escuro e grade."""
    yc, hy, hz = FLOOR + 1.3, 0.2, 0.34   # abaixo da sombra do beiral, onde aparece
    w = 0.07
    x = sx * half_at(yc + hy + w)   # a parede abre para cima: tudo fica para fora das toras de cima
    d = Vector((sx, 0, 0))
    b.quad(S.DARK, [(x + sx * 0.005, yc - hy, -hz), (x + sx * 0.005, yc - hy, hz), (x + sx * 0.005, yc + hy, hz),
                    (x + sx * 0.005, yc + hy, -hz)], out=d)
    xs = sorted((x - sx * 0.07, x + sx * 0.04))
    for lo, hi in (((xs[0], yc - hy - w, -hz - w), (xs[1], yc - hy, hz + w)),
                   ((xs[0], yc + hy, -hz - w), (xs[1], yc + hy + w, hz + w))):
        b.box(S.DARK, lo, hi, along='z', faces='yYzZ' + ('X' if sx > 0 else 'x'))
    for s in (1, -1):
        b.box(S.DARK, (xs[0], yc - hy, s * hz), (xs[1], yc + hy, s * (hz + w)), faces='zZ' + ('X' if sx > 0 else 'x'))
    with b.details():
        for i in range(5):
            z = -hz + 2 * hz * (i + 1) / 6
            AD.column(b, S.BAMBOO, x + sx * 0.025, z, yc - hy, yc + hy, 0.02, n=5)


def hangings(b):
    """Na parede de trás: capa de palha (mino) num prego e um rolo de corda de palha."""
    with b.details():
        y = FLOOR + 1.55
        z = -half_at(y)
        # Capa: trapézio de palha franjado, encostado na parede
        mino = [(-0.2, 0.0), (0.2, 0.0), (0.3, -0.45), (0.36, -0.88), (0.18, -0.82), (0.0, -0.9), (-0.18, -0.82),
                (-0.36, -0.88), (-0.3, -0.45)]
        AD.extrude(b, S.THATCH, mino, (-0.85, y, z - 0.045), (1, 0, 0), (0, 1, 0), 0.05, grain='v')
        b.box(S.DARK, (-0.87, y + 0.0, z - 0.1), (-0.83, y + 0.06, z), faces='xXyYz')
        # Rolo de corda: duas voltas achatadas contra a parede, penduradas num prego
        for r, off in ((0.17, 0.0), (0.135, 0.01)):
            c = Vector((0.85, y - 0.25, z - 0.04 - off))
            AD.rope(b, S.THATCH, [c + Vector((r * math.sin(a), r * math.cos(a), 0))
                                  for a in (2 * math.pi * i / 12 for i in range(13))], 0.03, n=5, twist=2.0)
        b.box(S.DARK, (0.83, y - 0.06, z - 0.1), (0.87, y, z), faces='xXyYz')


# =================== cumeeira ===================
def ridge(b, roof):
    """
    Cumeeira: sela de palha amarrada por cima da caixa da cumeeira, descendo até as águas dos dois
    lados, com duas amarras, e as varas cruzadas em X (karasu-odori) com a vara comprida deitada
    nos cruzamentos.
    """
    y1 = roof['ridge_y'] - 0.2                    # topo da palha (a caixa da cumeeira tem 0,2 m)
    tp = math.tan(PITCH)
    prof = [(-0.68, -0.68 * tp - 0.03), (-0.52, -0.42), (-0.4, -0.1), (-0.32, 0.2), (-0.2, 0.29), (0.0, 0.32)]
    prof = prof + [(-z, y) for z, y in reversed(prof[:-1])]

    def x_end(y):   # ponta reta em cima (cobre a caixa da cumeeira) e caindo em água embaixo
        return 0.68 - 0.5 * max(0.0, -0.1 - y)

    P = [[Vector((sx * x_end(y), y1 + y, z)) for z, y in prof] for sx in (-1, 1)]
    run, acc = [0.0], 0.0
    for (za, ya), (zb, yb) in zip(prof, prof[1:]):
        acc += math.hypot(zb - za, yb - ya)
        run.append(acc)
    UV = [[(sx * 0.68 / T, s / T) for s in run] for sx in (-1, 1)]
    AD.grid(b, S.THATCH, P, UV, smooth=True, inside=(0, y1 - 1.0, 0))
    half_prof = prof[:len(prof) // 2 + 1]
    for sx in (1, -1):                            # pontas, em faixas simétricas (cada uma é plana)
        for (za, ya), (zb, yb) in zip(half_prof, half_prof[1:]):
            b.quad(S.THATCH, [(sx * x_end(ya), y1 + ya, za), (sx * x_end(yb), y1 + yb, zb),
                              (sx * x_end(yb), y1 + yb, -zb), (sx * x_end(ya), y1 + ya, -za)], out=(sx, 0.3, 0))
    cross = y1 + 0.66
    with b.details():
        for x in (-0.2, 0.2):                     # amarras de corda escura em volta da sela
            AD.rope(b, S.DARK, [(x, y1 + y + 0.02, z * 1.02) for z, y in prof], 0.025, n=4)
        for x in (-0.42, 0.0, 0.42):
            for s in (1, -1):
                foot = Vector((x, y1 + 0.06, s * 0.29))
                mid = Vector((x, cross, 0.0))
                tip = mid + (mid - foot).normalized() * 0.3
                AD.rope(b, S.DARK, [foot, tip], 0.045, n=5, caps=True)
        AD.rope(b, S.DARK, [(-0.78, cross + 0.08, 0), (0.78, cross + 0.08, 0)], 0.06, n=6, caps=True)


# =================== escada e coisas de baixo ===================
def log_ladder(b, x, rest, angle=math.radians(61), w=0.28, h=0.14, steps=7, above=0.32):
    """
    Escada de tronco entalhado: um tronco inclinado, encostado na quina `rest` = (y, z), com os
    degraus cortados na face de cima (dentes de serra: piso horizontal e espelho vertical).
    Só enfeite: sem colisão.
    """
    d = Vector((0, math.sin(angle), -math.cos(angle)))    # sobe para trás (-z)
    up = Vector((0, math.cos(angle), math.sin(angle)))    # normal da face dos degraus
    c = Vector((x, rest[0], rest[1])) + up * (h / 2)      # eixo do tronco na altura da quina
    foot = c - d * ((c.y - 0.05) / d.y)
    head = c + d * above
    b.beam(S.WOOD, foot, head, w, h)
    a, e = foot + up * (h / 2), head + up * (h / 2)
    side = Vector((w / 2, 0, 0))
    for i in range(steps):
        p, q = a.lerp(e, i / steps), a.lerp(e, (i + 1) / steps)
        k = Vector((x, q.y, p.z))   # quina do degrau
        b.quad(S.WOOD, [p - side, p + side, k + side, k - side], out=(0, 0, 1))    # espelho
        b.quad(S.WOOD, [k - side, k + side, q + side, q - side], out=(0, 1, 0))    # piso
        for s in (1, -1):
            b.quad(S.DARK, [p + side * s, k + side * s, q + side * s], out=(s, 0, 0))


BALE_R = 0.22
BALE_H = BALE_R          # eixo dos fardos de baixo (encostados no chão)
BALE_UP = 0.385          # os de cima ficam no vão entre dois de baixo (0,43 m entre eixos)


def bale(b, x, y, z, length=0.72):
    """
    Fardo de arroz (tawara): cilindro de palha deitado e estufado, com o eixo em z, as tampas
    redondas (sandawara) nas pontas e três amarras de corda.
    """
    R = BALE_R
    a, c = (x, y, z - length / 2), (x, y, z + length / 2)
    lathe(b, S.THATCH, a, c, [(0.0, 0.08 * R), (0.015, 0.62 * R), (0.04, 0.86 * R), (0.1, 0.97 * R), (0.5, R),
                              (0.9, 0.97 * R), (0.96, 0.86 * R), (0.985, 0.62 * R), (1.0, 0.08 * R)], 10,
          phase=math.radians(18), caps='')
    with b.details():
        for f in (0.2, 0.5, 0.8):
            r = R * (1.0 if f == 0.5 else 0.985) + 0.012
            lathe(b, S.DARK, (x, y, z - length / 2 + f * length - 0.02), (x, y, z - length / 2 + f * length + 0.02),
                  [(0, r), (1, r)], 10, phase=math.radians(18), caps='')


def barrel(b, x, z, r=0.27, h=0.64):
    """Barril de aduelas, estufado no meio, com a tampa rebaixada e três arcos de bambu."""
    ph = math.radians(15)
    lathe(b, S.WOOD, (x, 0, z), (x, h, z), [(0, r * 0.88), (0.5, r * 1.0), (1, r * 0.94)], 12, phase=ph, caps='')
    lathe(b, S.DARK, (x, h - 0.05, z), (x, h - 0.04, z), [(0, r * 0.9), (1, r * 0.9)], 12, phase=ph, caps='end')
    with b.details():
        for f in (0.12, 0.5, 0.86):
            rr = r * (1.0 - 0.12 * (2 * f - 1) ** 2 * (1 if f < 0.5 else 0.5)) + 0.012
            lathe(b, S.BAMBOO, (x, h * f - 0.025, z), (x, h * f + 0.025, z), [(0, rr), (1, rr)], 12, phase=ph,
                  caps='')


def sheaf(b, foot, top):
    """Feixe de palha de arroz em pé: largo na base, amarrado perto do topo, abrindo nas espigas."""
    lathe(b, S.THATCH, foot, top, [(0, 0.19), (0.25, 0.17), (0.66, 0.075), (0.72, 0.07), (0.85, 0.12), (1, 0.15)],
          7, caps='end')
    with b.details():
        f = Vector(foot).lerp(Vector(top), 0.66)
        g = Vector(foot).lerp(Vector(top), 0.72)
        lathe(b, S.DARK, f, g, [(0, 0.082), (1, 0.078)], 7, caps='')


def build():
    b = Building('granary')

    # --- estacas, guarda-ratos e vigas do piso ---
    for x in SX:
        for z in SZ:
            stake(b, x, z)
    e = G - 0.05                    # as pontas das vigas aparecem sob a borda da galeria
    under = FLOOR - 0.08            # face de baixo das tábuas do piso
    for x in SX:                    # vigas mestras, cada uma sobre um par de estacas
        AD.chamfer_beam(b, S.DARK, (x, (UNDER + 0.065 + under) / 2, -e), (x, (UNDER + 0.065 + under) / 2, e),
                        0.22, under - UNDER - 0.065, cut=0.2)
    for z in SZ:                    # travessas sobre as fileiras da frente e de trás
        b.box(S.DARK, (-e, UNDER + 0.075, z - 0.09), (e, under, z + 0.09), along='x', faces='zZyxX')

    # --- piso com a galeria em volta: colisão fina, para sobrar altura embaixo ---
    b.box(S.WOOD, (-G, under, -G), (G, FLOOR, G), along='x')
    b.col_box((-G, UNDER, -G), (G, FLOOR, G))
    # Tábua de borda escura embaixo do piso, recuada (a borda de cima, onde ela se pendura, não muda)
    for s in (1, -1):
        b.box(S.DARK, (-G + 0.03, under - 0.07, s * (G - 0.03) - 0.025), (G - 0.03, under, s * (G - 0.03) + 0.025),
              along='x', faces='y' + ('Z' if s > 0 else 'z'))
        b.box(S.DARK, (s * (G - 0.03) - 0.025, under - 0.07, -G + 0.03), (s * (G - 0.03) + 0.025, under, G - 0.03),
              along='z', faces='y' + ('X' if s > 0 else 'x'))

    body(b)
    door(b)
    for sx in (1, -1):
        vent(b, sx)
    hangings(b)

    # --- telhado de palha, de quatro águas com uma cumeeira curta ---
    roof = b.roof((-TOP, -TOP, TOP, TOP), PLATE, S.ROOF_THATCH, hip=HIP, pitch=PITCH, overhang=EAVE - TOP,
                  gable_mat=S.DARK, gable_inset=0.3, ridge=(0.56, 0.2), detail=True, rafters=False)
    ridge(b, roof)

    # --- escada de tronco, encostada na galeria em frente à porta ---
    log_ladder(b, 0.0, (FLOOR, G))

    # --- embaixo, no vão da esquerda: fardos de arroz e feixes de palha atrás, barris na frente ---
    for i in range(3):
        bale(b, -1.3 + 0.43 * i, BALE_H, -0.9)
    for i in range(2):
        bale(b, -1.085 + 0.43 * i, BALE_H + BALE_UP, -0.9)
    for x, lean in ((-1.3, 0.05), (-0.87, -0.04), (-0.45, 0.06)):
        sheaf(b, (x, 0.04, -1.52), (x + lean, 0.97, -1.34))
    b.col_box((-1.53, 0, -1.72), (-0.21, 0.83, -0.54))
    barrel(b, -1.2, 0.98)
    barrel(b, -0.6, 1.1)
    b.col_box((-1.47, 0, 0.71), (-0.33, 0.64, 1.37))

    # Conferência: altura livre embaixo do piso e na galeria
    eave_under = roof['eave_y'] - S.ROOF_THATCH['thickness']
    print(f'GRANARY piso={FLOOR:.2f} livre_embaixo={UNDER:.2f} galeria={GALLERY:.2f} '
          f'livre_na_galeria={eave_under - FLOOR:.2f} topo_das_paredes={PLATE:.2f} m')
    return b


CLOSE = [
    ('door', dict(az=20, el=6, center=(0.0, FLOOR + 0.9, G - 0.4), size=2.8)),
    ('stakes', dict(az=35, el=4, center=(1.3, 1.2, 1.5), size=3.2)),
    ('ridge', dict(az=30, el=14, center=(0.0, 7.3, 0.0), size=2.6)),
    ('bales', dict(az=-65, el=6, center=(-0.9, 0.6, -0.4), size=2.8)),
    ('corner', dict(az=40, el=10, center=(2.0, 3.6, 2.0), size=3.0)),
    ('side', dict(az=80, el=8, center=(G, 3.4, 0.0), size=3.2)),
]
finish(build(), budget=8000, closeups=CLOSE)
