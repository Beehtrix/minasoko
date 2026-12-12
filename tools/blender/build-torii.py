"""
Torii de laca vermelha (tipo myōjin), o portal que marca o caminho do santuário: dois pilares de
seção octogonal, um pouco inclinados para dentro, sobre bases de pedra lavrada e com um anel escuro
no pé; em cima, a viga dupla (shimaki embaixo, kasagi em cima) com as pontas curvando para o alto e
uma capa escura; mais abaixo a travessa reta (nuki) que atravessa os pilares, presa com cunhas, e o
montante central (gakuzuka) com a plaquinha na frente.

Kit 2 (detalhado): pilares redondos torneados sobre a pedra arredondada, anel escuro no pé e anel
de bronze (daiwa) no alto, viga de cima com a curva fina e as pontas encapadas de bronze, cunhas e
pontas da nuki com ferragem, placa com moldura, telhadinho e o brasão, a corda sagrada (shimenawa)
de dois fios torcidos com borlas de palha e tiras de papel (shide), e duas lanternas de papel
penduradas nas pontas da nuki, por fora dos pilares. Nada disso tem colisão: os quatro sólidos são
os mesmos de antes.

Jogo: a Nagi passa por baixo (3,0 m livres entre os pilares na altura da nuki, 3,2 m no chão;
3,4 m de altura sob a nuki, que fica fora do alcance do pulo). A colisão são quatro sólidos
separados: um prisma por pilar, a nuki e a viga de cima. O vão fica livre.

Rodar:  blender -b -P tools/blender/build-torii.py   (ou: npm run assets:build -- torii)
Gera:   assets-src/torii.blend, frontend/public/assets/models/torii.glb, docs/previews/torii.png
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

# ---------- pilares ----------
POST_X = 1.80                  # eixo do pilar no chão
LEAN = 0.035                   # quanto o pilar entra por metro de altura (uns 2 graus)
R_FOOT, R_TOP = 0.21, 0.17     # apótema do pilar no chão e no topo (seção de ~0,4 m, afinando)
BASE_H = 0.44                  # pedra de base (kamebara): alta demais para ela subir andando (0,38 m)
BASE_R = 0.31                  # apótema do topo da pedra (embaixo ela abre mais 6 cm)
RING_H = 0.30                  # anel escuro no pé do pilar (nemaki)

# ---------- travessas ----------
NUKI_Y = 3.40                  # face de baixo da nuki = altura livre da passagem
NUKI_H, NUKI_HALF = 0.28, 0.09
NUKI_X = 2.30                  # meia largura da nuki (passa ~0,4 m de cada pilar)
SHIMAKI_Y = 4.20               # face de baixo da shimaki, no meio
SHIMAKI_H, SHIMAKI_HALF = 0.22, 0.18
KASAGI_H, KASAGI_HALF = 0.24, 0.215
CAP_HALF, CAP_EDGE, CAP_PEAK = 0.26, 0.05, 0.12   # capa escura: meia largura, borda e cume
TIP = 2.75                     # meia largura da kasagi no topo (5,5 m de ponta a ponta)
END_LOW = 2.55                 # meia largura na face de baixo da shimaki (a ponta é cortada em viés)
STATIONS = [0.7 + (TIP - 0.7) * k / 8 for k in range(9)]   # onde a viga dobra; entre -0,7 e +0,7 ela é reta
METAL = 0.32                   # as pontas da viga de cima (esse tanto) são encapadas de bronze
SORI = 0.26                    # quanto as pontas sobem
POST_TOP = SHIMAKI_Y + 0.10    # o pilar entra na shimaki


def ring(c, r, n, turn=0.5):
    """
    Pontos de um polígono regular horizontal de `n` lados: centro c = (x, y, z), apótema r (meia
    distância entre faces opostas). `turn`: giro em frações de lado; com 0,5 uma face olha para +z.
    """
    x, y, z = c
    rc = r / math.cos(math.pi / n)
    step = 2 * math.pi / n
    return [(x + rc * math.sin((i + turn) * step), y, z + rc * math.cos((i + turn) * step)) for i in range(n)]


def prism(b, mat, c0, c1, r0, r1=None, n=8, turn=0.5, caps=''):
    """
    Tronco de prisma de `n` lados (o kit não tem cilindro): do anel de centro c0 e apótema r0 ao de
    centro c1 e apótema r1. Os centros podem estar desalinhados (pilar inclinado) e os apótemas
    podem diferir (peça que afina ou abre). `caps`: 'y' fecha embaixo, 'Y' fecha em cima.
    A textura dá a volta na peça em metros, como no resto do kit.
    """
    r1 = r0 if r1 is None else r1
    lo, hi = ring(c0, r0, n, turn), ring(c1, r1, n, turn)
    side = (r0 + r1) * math.tan(math.pi / n)   # largura média de uma face
    dy = c1[1] - c0[1]
    v0 = c0[1] / T
    v1 = v0 + math.hypot(dy, r1 - r0) / T
    step = 2 * math.pi / n
    for i in range(n):
        j = (i + 1) % n
        a = (i + 0.5 + turn) * step            # direção para onde a face olha
        out = (math.sin(a) * dy, r0 - r1, math.cos(a) * dy)
        u0, u1 = i * side / T, (i + 1) * side / T
        b.quad(mat, [lo[i], lo[j], hi[j], hi[i]], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], out=out)
    if 'Y' in caps:
        b.quad(mat, hi, out=(0, 1, 0))
    if 'y' in caps:
        b.quad(mat, lo, out=(0, -1, 0))


def axis(y):
    """x do eixo do pilar da direita na altura y (o da esquerda é o espelho)."""
    return POST_X - LEAN * y


def radius(y):
    """Apótema do pilar na altura y."""
    return R_FOOT + (R_TOP - R_FOOT) * y / POST_TOP


def pillar(b, s):
    """Pilar do lado `s` (+1 direita, -1 esquerda): pedra de base, anel escuro e fuste de laca."""
    y0, y1 = BASE_H, BASE_H + RING_H

    def c(y):
        return (s * axis(y), y, 0.0)

    x0 = s * axis(0)
    lean = (-s * LEAN, 0.0)
    rc = 1.06   # do apótema do octógono antigo para o raio do redondo
    AD.stone_base(b, x0, 0.0, 0.0, y0, (BASE_R + 0.06) * 1.04, BASE_R * 1.04, n=10)
    with b.details():
        AD.lathe(b, S.DARK, x0, 0.0, [(radius(y0) * rc + 0.04, y0), (radius(y0) * rc + 0.045, y0 + 0.04),
                                       (radius(y1) * rc + 0.035, y1 - 0.04), (radius(y1) * rc + 0.02, y1)],
                 n=12, caps='Y', base=lean, sharp=(1, 2))
        AD.lathe(b, S.BRONZE, x0, 0.0, [(radius(y1) * rc + 0.025, y1 - 0.01), (radius(y1) * rc + 0.03, y1 + 0.05)],
                 n=12, caps='Y', base=lean)
        ya = SHIMAKI_Y - 0.34   # anel de bronze (daiwa) logo abaixo da viga
        AD.lathe(b, S.BRONZE, x0, 0.0, [(radius(ya) * rc + 0.01, ya), (radius(ya) * rc + 0.045, ya + 0.04),
                                         (radius(ya) * rc + 0.045, ya + 0.14), (radius(ya) * rc + 0.01, ya + 0.18)],
                 n=12, base=lean, sharp=(1, 2))
    AD.lathe(b, S.LACQUER, x0, 0.0, [(radius(y1) * rc, y1), (radius(POST_TOP) * rc, POST_TOP)], n=12, base=lean)

    # Colisão: um prisma de oito lados da largura do topo da pedra, do chão até a viga de cima.
    # Andando, a Nagi encosta na pedra de qualquer jeito; com o fuste da mesma largura não sobra
    # borda em volta dele para ela ficar apoiada quando pula contra o pilar. Reto, ele ainda cobre
    # o pilar inclinado lá em cima
    b.col_prism([(x, z) for x, _, z in ring(c(0), BASE_R, 8)], 0, SHIMAKI_Y)


def wedge(b, x0, x1, y):
    """Cunha (kusabi) sobre a nuki: alta em x0, rente ao pilar, e fina em x1."""
    h0, h1, z = 0.1, 0.035, NUKI_HALF
    b.quad(S.DARK, [(x0, y + h0, -z), (x0, y + h0, z), (x1, y + h1, z), (x1, y + h1, -z)], out=(0, 1, 0))
    b.quad(S.DARK, [(x1, y, -z), (x1, y, z), (x1, y + h1, z), (x1, y + h1, -z)], out=(x1 - x0, 0, 0))
    for sz in (1, -1):
        b.quad(S.DARK, [(x0, y, sz * z), (x1, y, sz * z), (x1, y + h1, sz * z), (x0, y + h0, sz * z)], out=(0, 0, sz))


def top_beams(b):
    """
    Shimaki, kasagi e capa num perfil só, dobrado nas estações para as pontas subirem. O perfil
    (meia largura, altura sobre a face de baixo) sobe pelo lado da shimaki, sai no degrau da kasagi,
    sobe pelo lado dela, abre na borda da capa e fecha no cume. As pontas são cortadas em viés:
    mais compridas em cima do que embaixo.
    """
    total = SHIMAKI_H + KASAGI_H
    prof = [(SHIMAKI_HALF, 0.0), (SHIMAKI_HALF, SHIMAKI_H), (KASAGI_HALF, SHIMAKI_H), (KASAGI_HALF, total),
            (CAP_HALF, total + CAP_EDGE), (0.0, total + CAP_PEAK)]
    dist = [0.0]
    for (za, ha), (zb, hb) in zip(prof, prof[1:]):
        dist.append(dist[-1] + math.hypot(zb - za, hb - ha))
    mats = [S.LACQUER, S.LACQUER, S.LACQUER, S.DARK, S.DARK]

    def pt(x, k, sz):
        z, h = prof[k]
        t = max(0.0, abs(x) - STATIONS[0]) / (TIP - STATIONS[0])
        if abs(x) > TIP - 1e-6:   # ponta: o corte em viés avança conforme sobe
            x = math.copysign(END_LOW + (TIP - END_LOW) * h / total, x)
        return (x, SHIMAKI_Y + SORI * t * t + h, sz * z)

    def uv(p, k, grain):
        """Laca: u ao longo da viga. Capa: o veio da madeira (v) ao longo da viga."""
        return (dist[k] / T, p[0] / T) if grain else (p[0] / T, dist[k] / T)

    xs = [-x for x in reversed(STATIONS)] + STATIONS
    xs = sorted(set(xs) | {TIP - METAL, -(TIP - METAL)})
    for xa, xb in zip(xs, xs[1:]):
        metal = min(abs(xa), abs(xb)) >= TIP - METAL - 1e-6
        for sz in (1, -1):
            for k, mat in enumerate(mats):
                mat = S.BRONZE if metal else mat
                pts = [pt(xa, k, sz), pt(xb, k, sz), pt(xb, k + 1, sz), pt(xa, k + 1, sz)]
                grain = mat == S.DARK
                out = [(0, 0, sz), (0, -1, 0), (0, 0, sz), (0, -1, sz), (0, 1, 0)][k]
                b.quad(mat, pts, [uv(pts[0], k, grain), uv(pts[1], k, grain), uv(pts[2], k + 1, grain),
                                  uv(pts[3], k + 1, grain)], out=out)
        b.quad(S.BRONZE if metal else S.LACQUER, [pt(xa, 0, 1), pt(xb, 0, 1), pt(xb, 0, -1), pt(xa, 0, -1)], out=(0, -1, 0))
    for sx in (1, -1):   # topos das pontas, de bronze
        x = sx * TIP
        b.quad(S.BRONZE, [pt(x, 0, 1), pt(x, 1, 1), pt(x, 1, -1), pt(x, 0, -1)], out=(sx, 0, 0))
        b.quad(S.BRONZE, [pt(x, 2, 1), pt(x, 3, 1), pt(x, 3, -1), pt(x, 2, -1)], out=(sx, 0, 0))
        b.quad(S.BRONZE, [pt(x, 3, 1), pt(x, 4, 1), pt(x, 5, 1), pt(x, 4, -1), pt(x, 3, -1)], out=(sx, 0, 0))
    # Colisão: uma caixa só (ninguém alcança lá em cima; o topo plano serve se ela vier de um telhado)
    b.col_box((-TIP, SHIMAKI_Y, -CAP_HALF), (TIP, SHIMAKI_Y + total + CAP_PEAK, CAP_HALF))


def build():
    b = Building('torii')
    for s in (1, -1):
        pillar(b, s)

    # Nuki: travessa reta que atravessa os pilares, com uma cunha de cada lado de cada pilar
    nuki_top = NUKI_Y + NUKI_H
    b.box(S.LACQUER, (-NUKI_X, NUKI_Y, -NUKI_HALF), (NUKI_X, nuki_top, NUKI_HALF), along='x', col=True)
    face_in, face_out = axis(nuki_top) - radius(nuki_top), axis(nuki_top) + radius(nuki_top)
    for s in (1, -1):
        wedge(b, s * (face_in + 0.02), s * (face_in - 0.2), nuki_top)
        wedge(b, s * (face_out - 0.02), s * (face_out + 0.2), nuki_top)

    # Gakuzuka: montante central entre a nuki e a shimaki, com a plaquinha na frente (moldura
    # escura e tábua clara)
    b.box(S.LACQUER, (-0.11, nuki_top, -0.07), (0.11, SHIMAKI_Y, 0.07), faces='xXzZ')
    b.box(S.DARK, (-0.21, nuki_top + 0.03, 0.07), (0.21, SHIMAKI_Y - 0.03, 0.12))
    b.quad(S.WOOD, [(-0.16, nuki_top + 0.08, 0.125), (0.16, nuki_top + 0.08, 0.125),
                    (0.16, SHIMAKI_Y - 0.08, 0.125), (-0.16, SHIMAKI_Y - 0.08, 0.125)], out=(0, 0, 1))

    # Pontas da nuki encapadas de bronze
    for s in (1, -1):
        x0, x1 = sorted((s * (NUKI_X - 0.12), s * (NUKI_X + 0.01)))
        b.box(S.BRONZE, (x0, NUKI_Y - 0.01, -NUKI_HALF - 0.01), (x1, nuki_top + 0.01, NUKI_HALF + 0.01), along='x')

    plaque(b, nuki_top)
    top_beams(b)
    with b.details():
        shimenawa(b, nuki_top)
        for s in (1, -1):   # lanternas penduradas nas pontas da nuki, por fora dos pilares
            AD.paper_lantern(b, s * (NUKI_X - 0.1), NUKI_Y, 0.0, r=0.16, h=0.4, cord=0.32, n=8)
    return b


def plaque(b, nuki_top):
    """Placa (gaku) na frente do montante: moldura escura, tábua, telhadinho e o brasão de bronze."""
    y0, y1 = nuki_top + 0.05, SHIMAKI_Y - 0.12
    with b.details():
        # telhadinho de duas águas sobre a placa
        zf, zb, yr = 0.2, 0.06, y1 + 0.16
        for sx in (1, -1):
            b.quad(S.DARK, [(0, yr, zb), (0, yr, zf + 0.04), (sx * 0.3, y1 + 0.02, zf + 0.04), (sx * 0.3, y1 + 0.02, zb)],
                   out=(sx, 1, 0))
        b.quad(S.DARK, [(-0.3, y1 + 0.02, zf + 0.04), (0.3, y1 + 0.02, zf + 0.04), (0, yr, zf + 0.04)], out=(0, 0, 1))
        # brasão: disco de bronze de três vírgulas, visto de frente (disco de 10 lados um pouco saliente)
        cy = (y0 + y1) / 2 + 0.04
        AD.extrude(b, S.BRONZE, [(0.075 * math.cos(2 * math.pi * k / 10), 0.075 * math.sin(2 * math.pi * k / 10))
                                 for k in range(10)], (0, cy, 0.14), (1, 0, 0), (0, 1, 0), 0.02)


def shimenawa(b, nuki_top):
    """
    Corda sagrada sob a nuki, de um pilar ao outro: dois fios de palha torcidos em hélice em volta
    de uma curva caída, três borlas de palha penduradas e quatro tiras de papel em zigue-zague.
    Fica na frente da nuki (z > 0) e acima de 3,1 m: a Nagi passa por baixo sem encostar.
    """
    x_end = axis(NUKI_Y) - radius(NUKI_Y) - 0.04
    z = NUKI_HALF + 0.05
    y_end, sag = NUKI_Y - 0.02, 0.3

    def center(t):   # t de -1 a 1
        return Vector((t * x_end, y_end - sag * (1 - t * t), z))

    n = 22
    for phase in (0.0, math.pi):
        pts = []
        for i in range(n + 1):
            t = -1 + 2 * i / n
            thick = 0.05 + 0.03 * (1 - t * t)   # mais grossa no meio
            a = phase + t * 7 * math.pi
            pts.append(center(t) + Vector((0, math.cos(a), math.sin(a))) * thick * 0.6)
        radii = [0.035 + 0.025 * (1 - (-1 + 2 * i / n) ** 2) for i in range(n + 1)]
        AD.rope(b, S.THATCH, pts, radii, n=5, twist=1.5)
    for t in (-0.5, 0.0, 0.5):   # borlas de palha
        c = center(t)
        AD.lathe(b, S.THATCH, c.x, c.z, [(0.03, c.y - 0.05), (0.06, c.y - 0.2), (0.07, c.y - 0.42), (0.0, c.y - 0.44)],
                 n=6)
    for t in (-0.75, -0.25, 0.25, 0.75):   # tiras de papel
        c = center(t)
        AD.shide(b, c.x - 0.035, c.y - 0.03, c.z + 0.02, length=0.36, width=0.07)


CLOSE = [
    ('top', dict(az=-25, el=10, center=(1.6, 3.9, 0.0), size=3.2)),
    ('base', dict(az=30, el=12, center=(1.8, 0.6, 0.0), size=1.8)),
]
finish(build(), budget=3000, closeups=CLOSE)
