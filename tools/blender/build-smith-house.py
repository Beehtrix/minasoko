"""
Casa de ferreiro de Homura: a casa de uma família de ferreiros na encosta do vulcão (no mapa de
Homura ela entra no lugar das casas de palha de Minasoko). Sobrado baixo (zushi-nikai) de 4 x 3 vãos
(7,3 x 5,5 m de paredes), cumeeira ao longo de x e a fachada olhando para +z:

  térreo      pé-direito normal (forro a 2,75 m). Base de pedra de lava (basalto) até 0,7 m em volta
              da casa; na fachada, tábuas escuras com duas janelas de grade de madeira (kyō-gōshi,
              barras grossas de alto a baixo e as finas só em cima, com o shoji por trás) e a porta de
              entrada (1,2 x 2,3 m) com a folha de tábuas aberta, encostada no vão do lado; nos lados
              e nos fundos, reboco escurecido pela fuligem, com janelas de ripas e, no lado esquerdo,
              o respiro de fumaça da cozinha com a mancha de fuligem subindo pela parede.
  meio andar  baixo (1,9 m de parede), de reboco com fuligem, com as duas janelas compridas de grade
              de reboco (mushiko-mado) na fachada e a faixa preta debaixo do beiral.
  telhados    o principal, de duas águas (kirizuma) de telha pesada, reto, com beiral de 0,9 m e a
              empena de reboco; na frente, o beiral baixo (hisashi), uma aba de telha de uma água só
              sobre a porta e as janelas, apoiada em braços que saem dos pilares, com uma parede
              corta-fogo (udatsu) de reboco em cada ponta. Cinza do vulcão assentada nas calhas entre
              as telhas dos dois telhados.

Na frente, debaixo da aba: a cortina (noren) de três panos índigo sobre a porta, com o desenho da casa
em branco (uma chama de três línguas cruzada por um martelo de forja; desenho próprio, de nenhum clã
ou marca), o tonel d'água contra incêndio com a pirâmide de baldes em cima e um barril menor ao lado,
o balde de cinzas com a pá e as tenazes, e as persianas de bambu (sudare) enroladas pela metade sobre
as duas janelas de grade.

Dentro (dá para entrar): chão de terra batida, paredes de barro, forro de tábua com as vigas, o fogão
de barro (kamado) com dois caldeirões no canto do fundo à esquerda, o pote d'água ao lado, uma
prateleira com potes e as ferramentas do ferreiro penduradas na parede da direita (acima da cabeça).

Jogo: a Nagi entra pela porta (vão livre de 1,2 x 2,35 m na colisão) e anda no térreo; as quatro
paredes seguram (a colisão é oca: quatro paredes, a porta aberta e um bloco do forro para cima). Do
chão ela se pendura na aba baixa da frente (aba de colisão a 2,8 m; quem passa por baixo dela tem
2,35 m livres), sobe e, de cima dela, se pendura no beiral do telhado principal (aba a ~4,6 m, 1,8 m
acima), sobe e anda pelas águas até a cumeeira. As paredes corta-fogo, o tonel, o balde de cinzas e o
fogão são sólidos. A cortina, as persianas e as ferramentas ficam acima da cabeça ou dentro da colisão
da parede da frente (que sai 0,2 m da parede).

Rodar:  blender -b -P tools/blender/build-smith-house.py   (ou: npm run assets:build -- smith-house)
Gera:   assets-src/smith-house.blend, frontend/public/assets/models/smith-house.glb,
        docs/previews/smith-house.png (e os closes smith-house-*.png, com o de dentro)
"""
import fcntl
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import ROOT, Building, finish, spaced  # noqa: E402
from lib.mesh import to_bl  # noqa: E402
from lib.textures import fbm2  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
NAME = 'smith-house'
BUDGET = 8000

# ---------- corpo ----------
NX, NZ = 4, 3                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
XS = [-X1 + K * i for i in range(NX + 1)]
ZS = [-Z1 + K * i for i in range(NZ + 1)]
SOCLE = 0.7                        # topo da base de basalto
SOCLE_OUT = 0.07                   # quanto a base sai da parede
CEIL = 2.75                        # forro do térreo (viga do meio andar)
PLATE = 4.65                       # topo das paredes do meio andar (a aba do beiral principal fica a ~4,6 m)
POST = 0.2                         # pilar chanfrado (só visual)
INNER = 0.12                       # face de dentro das paredes (malha)
COL_IN = 0.15                      # face de dentro das paredes (colisão)
COL_OUT = 0.1                      # quanto a colisão sai da parede (base e pilares)
COL_FRONT = 0.2                    # na fachada a colisão sai mais: cobre janelas, persianas e a folha aberta
DOOR = (-1.51, -0.31)              # vão da porta (x), no 2º vão da fachada
DOOR_C = (DOOR[0] + DOOR[1]) / 2
DOOR_H = 2.3                       # altura do vão
LINTEL = 0.12                      # verga (kamoi) por cima

# ---------- telhado principal: duas águas, reto, de telha ----------
OVER, VERGE = 0.9, 0.55
MAIN = dict(pitch=math.radians(26), sag=0.0, lift=0.0, overhang=OVER, verge=VERGE, thickness=0.18,
            ridge=(0.34, 0.28))

# ---------- aba baixa da frente (hisashi): uma água só ----------
HE = 1.8                           # quanto ela avança da parede
HX = X1 + 0.15                     # meia largura (até a face de fora das paredes corta-fogo)
HZ = Z1 + HE                       # borda da aba
H_EDGE = 2.72                      # topo da telha na borda
H_SLOPE = 0.27                     # caimento (~15 graus)
H_TH = 0.12                        # espessura vista na borda
LIP_Y = 2.8                        # topo da aba de colisão (por baixo dela sobram 2,35 m)
PURLIN_Z = Z1 + 1.38               # terça (dashigeta) que segura a aba, nas pontas dos braços
UDATSU_Z = Z1 + 0.95               # paredes corta-fogo: até onde avançam
UDATSU_TOP = 3.98


def hy(z):
    """Topo da telha da aba baixa em z."""
    return H_EDGE + (HZ - z) * H_SLOPE


def noise(x, y, seed=0, octaves=3):
    """fBm de Perlin (o mesmo de lib/textures.py), em [-1, 1] aproximadamente."""
    return float(fbm2(np.array([float(x)]), np.array([float(y)]), octaves=octaves, seed=seed)[0])


# =================== paredes: coordenadas do vão ===================
class Bay:
    """
    Um vão de parede visto de fora: `u` corre da esquerda para a direita de quem olha (0 a L),
    `d` sai da parede para fora (metros) e `y` é a altura.
    """

    def __init__(self, a, c):
        a3, c3 = Vector((a[0], 0, a[1])), Vector((c[0], 0, c[1]))
        n = UP.cross(c3 - a3).normalized()
        if n.dot((a3 + c3) / 2) < 0:
            n = -n
        right = UP.cross(n)
        if (c3 - a3).dot(right) < 0:
            a3, c3 = c3, a3
        self.o, self.r, self.n, self.L = a3, right, n, (c3 - a3).length

    def p(self, u, y, d=0.0):
        return self.o + self.r * u + self.n * d + UP * y

    def ends(self):
        q = self.p(self.L, 0)
        return (self.o.x, self.o.z), (q.x, q.z)

    def box(self, b, mat, u0, u1, y0, y1, d0, d1, along='y', bottom=True, top=True):
        """Caixa no vão, sem a face encostada na parede. `along`: 'y' (veio de pé) ou 'u' (deitado)."""
        p0, p1 = self.p(u0, y0, d0), self.p(u1, y1, d1)
        lo = tuple(min(p0[k], p1[k]) for k in range(3))
        hi = tuple(max(p0[k], p1[k]) for k in range(3))
        k = 0 if abs(self.n.x) > 0.5 else 2
        back = ('X' if self.n[k] < 0 else 'x') if k == 0 else ('Z' if self.n[k] < 0 else 'z')
        faces = ''.join(f for f in 'xXyYzZ' if f != back and (bottom or f != 'y') and (top or f != 'Y'))
        if along == 'u':
            along = 'x' if abs(self.r.x) > 0.5 else 'z'
        b.box(mat, lo, hi, along=along, faces=faces)

    def quad(self, b, mat, u0, u1, y0, y1, d, rect=None):
        pts = [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)]
        if rect is not None:
            b.quad(S.PANELS, pts, [(0, 0), (1, 0), (1, 1), (0, 1)], out=self.n, rect=S.PANEL[rect])
        else:
            b.quad(mat, pts, out=self.n)


# =================== fuligem e cinza ===================
def soot(b, pts, out):
    """Mancha de fuligem: madeira escura com a textura encolhida num ponto (um preto chapado)."""
    pts = [Vector(p) for p in pts]
    AD._emit(b.mb(S.DARK), pts, [(0.31 + p.x * 0.004, 0.47 + p.z * 0.004) for p in pts], out)


def soot_band(b, bay, u0, u1, y, body, tip, step, seed, up=True, d=0.006, halo=1.8):
    """
    Faixa de fuligem num vão, de `u0` a `u1`, presa na linha `y` e subindo (`up`) ou escorrendo para
    baixo: a borda solta é uma linha quebrada a cada `step` metros, com a altura tirada do fBm (o
    corpo de ~`body` e, onde o ruído sobe, as manchas compridas de até `tip`). Por trás do preto, um
    halo cinza (pedra lavrada) `halo` vezes maior faz a passagem para o reboco limpo.
    """
    s = 1 if up else -1
    n = max(2, round((u1 - u0) / step))
    us = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
    hs = []
    for k, u in enumerate(us):
        drip = min(1.0, max(0.0, (noise(u * 0.9 + seed * 3.1, seed * 0.37, seed) + 0.12) * 2.4))
        h = body * (0.55 + 0.45 * abs(noise(u * 4.1, seed + 2.2, seed + 5) * 2)) + tip * drip
        hs.append(body * 0.3 if k in (0, n) else h)
    for k in range(n):
        if halo:
            ha, hb = hs[k] * halo + 0.04, hs[k + 1] * halo + 0.04
            pts = [bay.p(us[k], y, d * 0.6), bay.p(us[k + 1], y, d * 0.6), bay.p(us[k + 1], y + s * hb, d * 0.6),
                   bay.p(us[k], y + s * ha, d * 0.6)]
            b.quad(S.GRANITE, pts, out=bay.n)
        soot(b, [bay.p(us[k], y, d), bay.p(us[k + 1], y, d), bay.p(us[k + 1], y + s * hs[k + 1], d),
                 bay.p(us[k], y + s * hs[k], d)], bay.n)


def ash_strips(b, P, xs, w, t0, t1, ez, seed, thr=0.0, lift=0.022):
    """
    Cinza do vulcão assentada nas calhas entre as fiadas de telha: em cada calha `x` de `xs`, trechos
    de cinza onde o fBm passa de `thr`, com as pontas afinando. `P(x, t, lift)` dá o ponto do telhado
    (t = 0 no beiral, 1 em cima); `ez` = comprimento da água (metros), para a escala do ruído.
    """
    n = max(4, int(ez * (t1 - t0) / 0.25))
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    for k, x in enumerate(xs):
        on = [noise(k * 0.22 + 3.3, t * ez * 0.7, seed) > thr for t in ts]
        i = 0
        while i < len(ts):
            if not on[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(ts) and on[j + 1]:
                j += 1
            if j == i:   # um ponto só: vira um grão solto; fica de fora
                i += 1
                continue
            ta, tb = ts[i], ts[j]
            ww = w * (0.5 + 0.25 * abs(noise(k * 0.9, ta * 5.0, seed + 7)))
            e = min((tb - ta) / 4, 0.1 / ez)
            pts = [P(x, ta, lift), P(x + ww, ta + e, lift), P(x + ww, tb - e, lift), P(x, tb, lift),
                   P(x - ww, tb - e, lift), P(x - ww, ta + e, lift)]
            nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if nrm.y < 0:
                nrm = -nrm
            AD._emit(b.mb(S.GRANITE), pts, [(p.x / T, p.z / T) for p in pts], nrm)
            i = j + 1


# =================== janelas e porta ===================
def koshi(b, bay, u0, u1, y0, y1, out=0.14):
    """
    Janela de grade do térreo (kyō-gōshi): caixa de madeira escura que sai da parede, com peitoril,
    verga e ombreiras; barras grossas de alto a baixo e, entre elas, as finas só no terço de cima; por
    trás, o shoji de papel.
    """
    fw = 0.08
    bay.quad(b, None, u0, u1, y0, y1, 0.01, rect='shoji')
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.08, y0, 0.0, out + 0.04, along='u')   # peitoril
    bay.box(b, S.DARK, u0 - fw - 0.03, u1 + fw + 0.03, y1, y1 + fw, 0.0, out + 0.02, along='u')     # verga
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):                                                   # ombreiras
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, out, bottom=False, top=False)
    n = max(4, round((u1 - u0) / 0.15))
    step = (u1 - u0) / n
    for k in range(n + 1):
        if k in (0, n):
            continue
        u = u0 + step * k
        bay.box(b, S.DARK, u - 0.03, u + 0.03, y0, y1, out - 0.07, out - 0.01, bottom=False, top=False)
    with b.details():
        short = y1 - (y1 - y0) * 0.32
        for k in range(n):
            u = u0 + step * (k + 0.5)
            bay.box(b, S.DARK, u - 0.014, u + 0.014, short, y1, out - 0.06, out - 0.02, bottom=False, top=False)
        bay.box(b, S.DARK, u0, u1, short - 0.025, short + 0.01, out - 0.1, out - 0.03, along='u')       # travessa
        bay.box(b, S.DARK, u0, u1, y0 + 0.12, y0 + 0.15, out - 0.1, out - 0.03, along='u')


def mushiko(b, bay, u0, u1, y0, y1, pitch=0.17, bar=0.075):
    """
    Janela comprida do meio andar (mushiko-mado): barras grossas de reboco de pé, num caixilho de
    reboco, com o escuro do sótão por trás.
    """
    soot(b, [bay.p(u0, y0, 0.006), bay.p(u1, y0, 0.006), bay.p(u1, y1, 0.006), bay.p(u0, y1, 0.006)], bay.n)
    fw = 0.08
    bay.box(b, S.PLASTER, u0 - fw - 0.06, u1 + fw + 0.06, y0 - 0.09, y0, 0.0, 0.11, along='u')     # peitoril
    bay.box(b, S.PLASTER, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.08, along='u', bottom=True)          # verga
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):
        bay.box(b, S.PLASTER, ua, ub, y0, y1, 0.0, 0.08, bottom=False, top=False)
    n = max(3, round((u1 - u0) / pitch))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n
        bay.box(b, S.PLASTER, u - bar / 2, u + bar / 2, y0, y1, 0.012, 0.07, bottom=False, top=False)


def renji(b, bay, u_mid, y0, y1, width=0.9, bars=6):
    """Janela de ripas (renji-mado) dos lados e dos fundos: moldura escura, peitoril e ripas de pé."""
    u0, u1 = u_mid - width / 2, u_mid + width / 2
    fw = 0.07
    soot(b, [bay.p(u0, y0, 0.006), bay.p(u1, y0, 0.006), bay.p(u1, y1, 0.006), bay.p(u0, y1, 0.006)], bay.n)
    bay.box(b, S.DARK, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.07, along='u')
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.06, y0, 0.0, 0.1, along='u')
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.07, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + width * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - 0.024, u + 0.024, y0, y1, 0.01, 0.048, bottom=False, top=False)


def door(b):
    """
    Porta de entrada: ombreiras e verga (kamoi) com o trilho de cima, soleira de basalto rente ao
    chão e a folha de tábuas aberta, encostada por fora no vão da direita, com o puxador de ferro.
    """
    x0, x1 = DOOR
    zi, zo = Z1 - INNER, Z1 + 0.08
    for xa, xb in ((x0 - 0.1, x0), (x1, x1 + 0.1)):
        b.box(S.DARK, (xa, 0, zi), (xb, DOOR_H, zo), faces='xXzZ')
    leaf0, leaf1 = x1 + 0.1, x1 + 1.32
    b.box(S.DARK, (x0 - 0.14, DOOR_H, zi), (leaf1 + 0.06, DOOR_H + LINTEL, Z1 + 0.17), along='x', faces='xXyzZ')
    b.box(S.BASALT, (x0, 0, zi), (x1, 0.035, Z1 + 0.12), along='x', faces='zZY')
    # trilho de baixo, no pé da base, e a folha aberta
    b.box(S.DARK, (leaf1 - 1.3, 0.0, Z1 + SOCLE_OUT), (leaf1 + 0.06, 0.05, Z1 + 0.17), along='x', faces='xXZY')
    zl0, zl1 = Z1 + 0.11, Z1 + 0.15
    ya, yb = 0.05, DOOR_H - 0.01
    b.box(S.WOOD, (leaf0, ya, zl0), (leaf1, yb, zl1), faces='xXZ')
    with b.details():
        for u in (leaf0, leaf1 - 0.07):   # montantes
            b.box(S.DARK, (u, ya, zl1), (u + 0.07, yb, zl1 + 0.02), faces='xXZ')
        for yy in (ya + 0.05, ya + (yb - ya) * 0.36, ya + (yb - ya) * 0.7, yb - 0.08):   # travessas
            b.box(S.DARK, (leaf0 + 0.07, yy, zl1), (leaf1 - 0.07, yy + 0.07, zl1 + 0.02), along='x', faces='yYZ')
        b.box(S.BRONZE, (leaf0 + 0.12, 0.9, zl1 + 0.02), (leaf0 + 0.17, 1.08, zl1 + 0.035), faces='xXyYZ')


# =================== a cortina (noren) com o desenho da casa ===================
def crest(b, c, r, lift=0.004):
    """
    Desenho da casa, olhando para +z, centro `c` e raio `r`: uma chama de três línguas, em branco,
    cruzada na diagonal por um martelo de forja (cabo e cabeça), também branco, recortado da chama
    por um filete da cor do pano. Desenho próprio (de nenhum clã nem marca).
    """
    c = Vector(c)
    out = (0, 0, 1)

    def P(u, v, k=1):
        return c + Vector((u * r, v * r, lift * k))

    flame = [
        [(-0.42, -0.42), (-0.24, -0.66), (0.0, -0.74), (0.24, -0.66), (0.42, -0.42), (0.3, -0.26), (-0.3, -0.26)],  # pé
        [(-0.3, -0.5), (0.3, -0.5), (0.36, -0.16), (0.24, 0.3), (0.02, 0.9), (-0.2, 0.32), (-0.34, -0.12)],         # língua do meio
        [(-0.4, -0.46), (-0.16, -0.3), (-0.3, 0.12), (-0.6, 0.6), (-0.54, 0.02)],                                  # da esquerda
        [(0.4, -0.46), (0.56, -0.02), (0.54, 0.42), (0.3, 0.06), (0.16, -0.3)],                                    # da direita
    ]
    for pts in flame:
        b.quad(S.PLASTER, [P(u, v) for u, v in pts], out=out)
    # coração da chama, vazado (cor do pano)
    heart = [(0.0, -0.58), (0.14, -0.44), (0.12, -0.2), (0.0, 0.06), (-0.12, -0.2), (-0.14, -0.44)]
    b.quad(S.CLOTH, [P(u, v, 2) for u, v in heart], out=out)
    # martelo: cabo na diagonal, de baixo à esquerda, e a cabeça atravessada em cima à direita
    a, e = Vector((-0.8, -0.86)), Vector((0.44, 0.5))
    d = (e - a).normalized()
    p = Vector((-d.y, d.x))

    def rect(c0, c1, half):   # retângulo de c0 a c1 (u, v), meia largura `half`
        q = (c1 - c0).normalized()
        q = Vector((-q.y, q.x)) * half
        return [c0 + q, c1 + q, c1 - q, c0 - q]

    head = e + d * 0.02
    shapes = [rect(a, e, 0.075), rect(head - p * 0.4, head + p * 0.3, 0.13)]
    for k, mat, grow in ((3, S.CLOTH, 0.07), (4, S.PLASTER, 0.0)):
        for pts in shapes:
            mid = sum(pts, Vector((0, 0))) / 4
            q = [m + (m - mid).normalized() * grow * 1.4 for m in pts]
            b.quad(mat, [P(v.x, v.y, k) for v in q], out=out)


def noren(b, cx, half, y_top, drop, z):
    """
    Cortina curta (han-noren) sobre a porta: vara de madeira em dois ganchos, a barra de cima e três
    panos separados por fendas; o do meio, reto, leva o desenho da casa. Fica acima da cabeça.
    """
    y_bar = y_top - 0.1
    AD.rope(b, S.WOOD, [(cx - half - 0.1, y_top + 0.025, z), (cx + half + 0.1, y_top + 0.025, z)], 0.022, n=5, caps=True)
    for sgn in (1, -1):
        x = cx + sgn * (half + 0.05)
        b.box(S.BRONZE, (x - 0.012, y_top + 0.01, Z1 + 0.1), (x + 0.012, y_top + 0.035, z + 0.03), along='z',
              faces='xXyYZ')
    for face in (1, -1):
        b.quad(S.CLOTH, [(cx - half, y_bar, z), (cx + half, y_bar, z), (cx + half, y_top, z), (cx - half, y_top, z)],
               out=(0, 0, face))
    w = 2 * half / 3
    for i in range(3):
        xa, xb = cx - half + w * i + 0.012, cx - half + w * (i + 1) - 0.012
        sway = 0.0 if i == 1 else 0.035 * (1 if i else -1)
        pts = [(xa, y_top - drop, z + sway), (xb, y_top - drop, z + sway * 0.5), (xb, y_bar, z), (xa, y_bar, z)]
        for face in (1, -1):
            b.quad(S.CLOTH, pts, out=(0, 0, face))
    with b.details():
        crest(b, (cx, y_bar - (drop - 0.1) / 2 - 0.01, z), min(w * 0.4, (drop - 0.1) * 0.46))


# =================== coisas da frente ===================
def bucket(b, x, y, z, r=0.14, h=0.24, turn=0.0):
    """Balde de incêndio de aduelas, com aro de bambu, as orelhas e a alça de corda."""
    AD.lathe(b, S.WOOD, x, z, [(r * 0.82, y), (r, y + h)], n=8)
    AD.lathe(b, S.DARK, x, z, [(r, y + h), (r * 0.86, y + h), (r * 0.82, y + h * 0.4)], n=8, sharp=(1,), caps='y')
    with b.details():
        AD.lathe(b, S.BAMBOO, x, z, [(r * 0.92 + 0.007, y + h * 0.45), (r * 0.93 + 0.008, y + h * 0.6)], n=8)
        cs, sn = math.cos(turn), math.sin(turn)
        ears = []
        for s in (1, -1):
            ex, ez = x + s * cs * r * 0.94, z + s * sn * r * 0.94
            b.box(S.WOOD, (ex - 0.018, y + h, ez - 0.018), (ex + 0.018, y + h + 0.06, ez + 0.018), faces='xXzZY')
            ears.append(Vector((ex, y + h + 0.04, ez)))
        AD.rope(b, S.THATCH, [ears[0], (ears[0] + ears[1]) / 2 + Vector((0, -0.02, -r * 1.05)), ears[1]], 0.01, n=3)


def barrel(b, x, z, r, h, y0=0.0, n=10, hoops=(0.15, 0.85)):
    """Barril de aduelas, bojudo, com a tampa escura e os aros de bambu."""
    AD.lathe(b, S.WOOD, x, z, [(r * 0.9, y0), (r, y0 + h * 0.5), (r * 0.93, y0 + h)], n=n)
    AD.lathe(b, S.DARK, x, z, [(r * 0.93, y0 + h), (r * 0.97, y0 + h + 0.03)], n=n, caps='Y')
    with b.details():
        for f in hoops:
            rr = r * (0.9 + 0.1 * math.sin(math.pi * f)) + 0.009
            AD.lathe(b, S.BAMBOO, x, z, [(rr, y0 + h * f - 0.03), (rr + 0.004, y0 + h * f + 0.03)], n=n)


def fire_water(b, cx, z):
    """
    Tonel d'água contra incêndio (tensui-oke) sobre um bloco de basalto, com a pirâmide de baldes
    em cima (3, 2, 1) e um barril menor ao lado, encostados na fachada, debaixo da aba.
    """
    b.box(S.BASALT, (cx - 0.46, 0, z - 0.42), (cx + 0.46, 0.16, z + 0.42), faces='xXzZY')
    r, h = 0.41, 0.74
    barrel(b, cx, z, r, h, y0=0.16, n=12, hoops=(0.12, 0.5, 0.88))
    y = 0.16 + h + 0.03
    br, bh, pitch = 0.135, 0.24, 0.28
    for row, n in enumerate((3, 2, 1)):
        for i in range(n):
            x = cx + pitch * (i - (n - 1) / 2)
            bucket(b, x, y + row * bh, z, r=br, h=bh - 0.01, turn=0.25 * (i - row))
    barrel(b, cx - 0.75, z + 0.02, 0.25, 0.56)
    b.col_box((cx - 1.02, 0, Z1 + COL_FRONT), (cx + 0.46, y + 3 * bh, z + 0.44))


def ash_bucket(b, x, z):
    """
    Balde de cinzas de aduelas com aros de ferro, a cinza em monte, a pá de ferro enfiada e as
    tenazes encostadas na borda. Colisão: um prisma de três lados.
    """
    r, h = 0.2, 0.38
    AD.lathe(b, S.WOOD, x, z, [(r * 0.85, 0), (r, h)], n=8)
    AD.lathe(b, S.DARK, x, z, [(r, h), (r * 0.9, h)], n=8)
    AD.lathe(b, S.GRANITE, x, z, [(r * 0.9, h - 0.01), (r * 0.62, h + 0.06), (0.0, h + 0.1)], n=8)
    with b.details():
        for f in (0.2, 0.75):
            rr = r * (0.85 + 0.15 * f) + 0.007
            AD.lathe(b, S.BRONZE, x, z, [(rr, h * f - 0.02), (rr, h * f + 0.02)], n=8)
        # pá: lâmina na cinza e o cabo saindo para trás
        b.box(S.BRONZE, (x - 0.07, h + 0.02, z - 0.02), (x + 0.07, h + 0.03, z + 0.12), along='z', faces='xXzZyY')
        AD.rope(b, S.WOOD, [(x, h + 0.04, z - 0.02), (x - 0.05, h + 0.42, z - 0.24)], 0.016, n=5, caps=True)
        # tenazes (hibashi)
        for dx in (0.1, 0.13):
            AD.rope(b, S.BRONZE, [(x + dx, h + 0.06, z + 0.02), (x + dx + 0.06, h + 0.5, z - 0.12)], 0.008, n=4, caps=True)
    b.col_prism([(x - 0.33, z + 0.2), (x + 0.33, z + 0.2), (x, z - 0.38)], 0, h + 0.1)


def sudare(b, x0, x1, y_top, y_bot, z):
    """
    Persiana de bambu (sudare) pendurada em dois ganchos e enrolada pela metade: a tela de ripas
    deitadas, a vara de cima, o rolo embaixo e os dois cordões que seguram o rolo.
    """
    for face in (1, -1):
        pts = [(x0, y_bot, z), (x1, y_bot, z), (x1, y_top, z), (x0, y_top, z)]
        b.quad(S.BAMBOO, pts, [(p[1] / T * 5, p[0] / T * 0.5) for p in pts], out=(0, 0, face))
    AD.rope(b, S.BAMBOO, [(x0 - 0.04, y_top, z), (x1 + 0.04, y_top, z)], 0.018, n=5, caps=True)
    AD.rope(b, S.BAMBOO, [(x0 + 0.01, y_bot, z + 0.01), (x1 - 0.01, y_bot, z + 0.01)], 0.05, n=6, caps=True)
    with b.details():
        for x in (x0 + 0.22, x1 - 0.22):
            AD.rope(b, S.THATCH, [(x, y_top, z + 0.02), (x, y_bot + 0.02, z + 0.065), (x, y_bot - 0.06, z + 0.01),
                                  (x, y_bot, z - 0.05), (x, y_top, z - 0.015)], 0.008, n=3)
            b.box(S.BRONZE, (x - 0.012, y_top + 0.01, Z1), (x + 0.012, y_top + 0.03, z + 0.01), along='z', faces='xXyYZ')


# =================== aba baixa da frente (hisashi) e paredes corta-fogo ===================
def hisashi(b):
    """
    Aba de telha de uma água sobre a fachada, apoiada na terça (dashigeta) que corre nas pontas dos
    braços (udegi) saídos de cada pilar. Colisão: um bloco plano (a aba) da parede até a borda.
    """
    zw, ze = Z1, HZ
    yw, ye = hy(zw), hy(ze)
    L = math.hypot(ze - zw, yw - ye)
    b.quad(S.TILE, [(-HX, ye, ze), (HX, ye, ze), (HX, yw, zw), (-HX, yw, zw)],
           [(-HX / T, 0), (HX / T, 0), (HX / T, L / T), (-HX / T, L / T)], out=(0, 1, 0.3))
    b.quad(S.DARK, [(-HX, ye - H_TH, ze), (HX, ye - H_TH, ze), (HX, yw - H_TH, zw), (-HX, yw - H_TH, zw)],
           out=(0, -1, 0))
    b.box(S.DARK, (-HX - 0.02, ye - H_TH - 0.03, ze - 0.04), (HX + 0.02, ye + 0.01, ze + 0.02), along='x', faces='xXyZ')
    for s in (1, -1):
        x = s * HX
        b.quad(S.DARK, [(x, ye - H_TH, ze), (x, ye, ze), (x, yw, zw), (x, yw - H_TH, zw)], out=(s, 0, 0))
    # rufo de telha onde a aba encontra a parede
    b.box(S.TILE, (-HX, yw - 0.05, zw), (HX, yw + 0.1, zw + 0.17), along='x', faces='xXYZ')

    # terça e braços (acima de 2,39 m: quem passa por baixo não bate a cabeça)
    top = hy(PURLIN_Z) - H_TH - 0.08
    b.box(S.DARK, (-HX + 0.06, top - 0.12, PURLIN_Z - 0.06), (HX - 0.06, top, PURLIN_Z + 0.06), along='x')
    for x in XS:
        b.box(S.DARK, (x - 0.06, top - 0.24, Z1), (x + 0.06, top - 0.12, PURLIN_Z + 0.16), along='z', faces='xXyYZ')

    along = Vector((0, yw - ye, zw - ze)).normalized()
    across = Vector((1, 0, 0))
    nrm = across.cross(along)
    pitch, r = S.TILE_PITCH, S.TILE_R
    with b.details():
        n_side = int((HX - 0.22) / pitch + 0.5)
        for k in range(-n_side, n_side):
            x = pitch * (k + 0.5)
            st = [(Vector((x, ye, ze)), along, across, nrm), (Vector((x, yw - 0.01, zw + 0.17)), along, across, nrm)]
            AD.half_roll(b, S.TILE, st, r, end_disc=r * 1.25)
        for s in (1, -1):   # telha de beirada (sode) nas duas pontas
            x = s * (HX - 0.07)
            AD.rope(b, S.TILE, [(x, ye + 0.04, ze + 0.02), (x, yw + 0.04, zw + 0.17)], 0.075, n=5, caps=True)
        for x in spaced(-HX + 0.12, HX - 0.12, 0.62):   # caibros
            b.beam(S.DARK, (x, yw - H_TH - 0.04, zw), (x, ye - H_TH - 0.04, ze - 0.05), 0.07, 0.08)
        xs = [pitch * k for k in range(-n_side + 1, n_side)]

        def P(x, t, lift):
            z = ze + (zw + 0.17 - ze) * t
            return Vector((x, hy(z), z)) + nrm * lift
        ash_strips(b, P, xs, pitch / 2 - r * 1.05, 0.04, 0.97, HE, seed=11, thr=-0.1)
    b.col_box((-HX, LIP_Y - 0.45, Z1), (HX, LIP_Y, HZ))


def udatsu(b):
    """
    Paredes corta-fogo (udatsu) nas duas pontas da aba baixa: placas de reboco de pé sobre a aba,
    encostadas na fachada do meio andar, com o telhadinho de telha em cima. Colisão: prismas de três
    lados (face de dentro inteira, para quem anda na aba).
    """
    y0, y1 = 2.9, UDATSU_TOP
    z0, z1 = Z1, UDATSU_Z
    for s in (1, -1):
        xc = s * (X1 + 0.05)
        b.box(S.PLASTER, (xc - 0.08, y0, z0), (xc + 0.08, y1, z1), along='z', faces='xXZ')
        b.box(S.DARK, (xc - 0.09, y1 - 0.08, z0), (xc + 0.09, y1, z1 + 0.02), along='z', faces='xXZ')
        ya, yr = y1 - 0.02, y1 + 0.13
        for sx in (1, -1):
            pts = [(xc + sx * 0.16, ya, z0), (xc + sx * 0.16, ya, z1 + 0.08), (xc, yr, z1 + 0.08), (xc, yr, z0)]
            b.quad(S.TILE, pts, out=(sx, 1, 0))
            b.quad(S.DARK, [(xc + sx * 0.16, ya, z0), (xc + sx * 0.16, ya, z1 + 0.08), (xc, ya, z1 + 0.08), (xc, ya, z0)],
                   out=(0, -1, 0))
        b.quad(S.DARK, [(xc - 0.16, ya, z1 + 0.08), (xc + 0.16, ya, z1 + 0.08), (xc, yr, z1 + 0.08)], out=(0, 0, 1))
        AD.rope(b, S.TILE, [(xc, yr + 0.01, z0), (xc, yr + 0.01, z1 + 0.12)], 0.045, n=5, caps=True)
        with b.details():
            AD.lathe(b, S.TILE, xc, z1 + 0.12, [(0.06, yr - 0.05), (0.07, yr + 0.02), (0.0, yr + 0.08)], n=6)
            bay = Bay((xc + 0.08 * s, z0), (xc + 0.08 * s, z1))
            soot_band(b, bay, 0.05, bay.L - 0.05, y1 - 0.08, 0.04, 0.22, 0.2, seed=20 + s, up=False)
        xi, xo = (X1 - 0.03, X1 + 0.13) if s > 0 else (-X1 + 0.03, -X1 - 0.13)
        b.col_prism([(xi, z0), (xi, z1), (xo, z0)], LIP_Y, y1 + 0.1)


# =================== corpo e dentro ===================
def body(b):
    """Base de basalto, estrutura, paredes de fora, janelas e a fuligem."""
    so = SOCLE_OUT
    # base de basalto (cortada na porta)
    b.box(S.BASALT, (-X1 - so, 0, -Z1 - so), (X1 + so, SOCLE, -Z1 + 0.02), along='x', faces='xXzY')
    for s in (1, -1):
        xa, xb = sorted((s * (X1 + so), s * (X1 - 0.02)))
        b.box(S.BASALT, (xa, 0, -Z1), (xb, SOCLE, Z1), along='z', faces='XY' if s > 0 else 'xY')
    for xa, xb in ((-X1 - so, DOOR[0] - 0.1), (DOOR[1] + 0.1, X1 + so)):
        b.box(S.BASALT, (xa, 0, Z1 - 0.02), (xb, SOCLE, Z1 + so), along='x', faces='xXZY')
    # pedra de beirada em cima da base (só a borda, um pouco saliente)
    with b.details():
        for (a, c) in (((-X1 - so, -Z1 - so), (X1 + so, -Z1 - so)), ((X1 + so, -Z1 - so), (X1 + so, Z1 + so)),
                       ((-X1 - so, Z1 + so), (-X1 - so, -Z1 - so))):
            bay = Bay(a, c)
            bay.box(b, S.BASALT, -0.02, bay.L + 0.02, SOCLE - 0.06, SOCLE + 0.01, -0.01, 0.025, along='u')

    b.frame((-X1, -Z1, X1, Z1), SOCLE, PLATE, NX, NZ, sill=False, rail=CEIL - SOCLE, post=POST, post_shape='chamfer',
            col=False)
    # soleiras de madeira em cima da base (menos na porta)
    h = 0.06
    b.box(S.DARK, (-X1, SOCLE, -Z1 - h), (X1, SOCLE + 0.13, -Z1 + h), along='x', faces='zY')
    for s in (1, -1):
        xa, xb = sorted((s * (X1 + h), s * (X1 - h)))
        b.box(S.DARK, (xa, SOCLE, -Z1), (xb, SOCLE + 0.13, Z1), along='z', faces='X' if s > 0 else 'x')
    for xa, xb in ((-X1, DOOR[0] - 0.1), (DOOR[1] + 0.1, X1)):
        b.box(S.DARK, (xa, SOCLE, Z1 - h), (xb, SOCLE + 0.13, Z1 + h), along='x', faces='ZY')

    # ---------- fachada ----------
    b.wall((XS[0], Z1), (DOOR[0] - 0.1, Z1), SOCLE, CEIL, S.DARK)
    b.wall((DOOR[0] - 0.1, Z1), (DOOR[1] + 0.1, Z1), DOOR_H + LINTEL, CEIL, S.DARK)
    b.wall((DOOR[1] + 0.1, Z1), (XS[4], Z1), SOCLE, CEIL, S.DARK)
    b.wall((XS[0], Z1), (XS[4], Z1), CEIL, PLATE, S.PLASTER)
    front = [Bay((XS[i], Z1), (XS[i + 1], Z1)) for i in range(NX)]
    for i in (0, 3):
        koshi(b, front[i], 0.26, K - 0.26, 0.98, 2.08)
    upper = Bay((XS[0], Z1), (XS[4], Z1))
    for u0, u1 in ((0.5, 3.05), (4.23, 6.78)):
        mushiko(b, upper, u0, u1, 3.5, 4.12)
    top = PLATE - S.BEAM * 1.3
    soot_band(b, upper, 0.1, upper.L - 0.1, top, 0.05, 0.22, 0.3, seed=1, up=False)
    with b.details():
        for u0, u1 in ((0.5, 3.05), (4.23, 6.78)):
            soot_band(b, upper, u0 - 0.05, u1 + 0.05, 4.2, 0.04, 0.18, 0.25, seed=int(u0 * 3) + 2)
        door_bay = Bay((DOOR[0] - 0.1, Z1), (DOOR[1] + 0.1, Z1))
        soot_band(b, door_bay, 0.05, door_bay.L - 0.05, DOOR_H + LINTEL, 0.04, 0.22, 0.2, seed=5)

    # ---------- lados e fundos ----------
    sides = {
        'right': [Bay((X1, ZS[i]), (X1, ZS[i + 1])) for i in range(NZ)],
        'left': [Bay((-X1, ZS[i]), (-X1, ZS[i + 1])) for i in range(NZ)],
        'back': [Bay((XS[i], -Z1), (XS[i + 1], -Z1)) for i in range(NX)],
    }
    walls = {'right': ((X1, -Z1), (X1, Z1)), 'left': ((-X1, -Z1), (-X1, Z1)), 'back': ((-X1, -Z1), (X1, -Z1))}
    for name, (a, c) in walls.items():
        b.wall(a, c, SOCLE, PLATE, S.PLASTER)
        whole = Bay(a, c)
        soot_band(b, whole, 0.12, whole.L - 0.12, PLATE - S.BEAM * 1.3, 0.14, 0.65, 0.3,
                  seed={'right': 31, 'left': 37, 'back': 41}[name], up=False)
    renji(b, sides['right'][1], K / 2, 1.25, 2.05)
    renji(b, sides['back'][1], K / 2, 1.25, 2.05)
    renji(b, sides['back'][2], K / 2, 3.35, 3.95, width=1.1, bars=7)
    # respiro de fumaça da cozinha (lado esquerdo, perto dos fundos) e a fuligem subindo
    smoke = sides['left'][0]
    renji(b, smoke, K / 2 + 0.2, 2.02, 2.45, width=0.7, bars=5)
    soot_band(b, smoke, K / 2 - 0.25, K / 2 + 0.65, 2.52, 0.1, 0.2, 0.15, seed=59)
    soot_band(b, smoke, K / 2 - 0.2, K / 2 + 0.6, CEIL + S.BEAM / 2, 0.25, 0.7, 0.15, seed=61)


def interior(b):
    """
    Dentro: chão de terra batida, paredes de barro, forro de tábua com as vigas, o shoji das janelas da
    fachada visto por dentro, o fogão de barro (kamado) com dois caldeirões e o pote d'água no canto do
    fundo, a prateleira de potes e as ferramentas do ferreiro na parede (acima da cabeça).
    """
    xi, zi = X1 - INNER, Z1 - INNER
    y = 0.004
    b.quad(S.EARTH, [(-xi, y, -zi), (xi, y, -zi), (xi, y, zi), (-xi, y, zi)], out=(0, 1, 0))
    b.quad(S.WOOD, [(-xi, CEIL, -zi), (xi, CEIL, -zi), (xi, CEIL, zi), (-xi, CEIL, zi)], out=(0, -1, 0))
    walls = [((-xi, -zi), (xi, -zi), (0, 0, 1)), ((xi, -zi), (xi, zi), (-1, 0, 0)), ((-xi, zi), (-xi, -zi), (1, 0, 0))]
    for (ax, az), (cx, cz), out in walls:
        b.quad(S.EARTH, [(ax, 0, az), (cx, 0, cz), (cx, CEIL, cz), (ax, CEIL, az)], out=out)
    for xa, xb, y0 in ((-xi, DOOR[0] - 0.1, 0.0), (DOOR[1] + 0.1, xi, 0.0), (DOOR[0] - 0.1, DOOR[1] + 0.1, DOOR_H + LINTEL)):
        b.quad(S.EARTH, [(xa, y0, zi), (xb, y0, zi), (xb, CEIL, zi), (xa, CEIL, zi)], out=(0, 0, -1))
    for i in (0, 3):   # o shoji das janelas de grade, por dentro
        xa, xb = XS[i] + 0.26, XS[i + 1] - 0.26
        b.quad(S.PANELS, [(xb, 0.98, zi - 0.005), (xa, 0.98, zi - 0.005), (xa, 2.08, zi - 0.005), (xb, 2.08, zi - 0.005)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, 0, -1), rect=S.PANEL['shoji'])
    # vigas do forro e a viga-mestra
    for x in (-K, 0.0, K):
        b.box(S.DARK, (x - 0.07, CEIL - 0.17, -zi), (x + 0.07, CEIL, zi), along='z', faces='xXy')
    b.box(S.DARK, (-xi, CEIL - 0.3, -0.12), (xi, CEIL - 0.17, 0.12), along='x', faces='yzZ')

    # fogão de barro (kamado) e pote d'água no canto do fundo à esquerda
    x0, x1, z0, z1, h = -xi, -xi + 1.4, -zi, -zi + 0.78, 0.72
    b.box(S.EARTH, (x0, 0, z0), (x1, h, z1), faces='XZY')
    b.box(S.BASALT, (x0, 0, z0), (x1 + 0.04, 0.16, z1 + 0.04), faces='XZY')
    b.box(S.BASALT, (x0, h, z0), (x1 + 0.03, h + 0.05, z1 + 0.03), along='x', faces='XZYy')
    zc = (z0 + z1) / 2
    for xc, lid in ((x0 + 0.4, True), (x0 + 1.0, False)):
        AD.lathe(b, S.BRONZE, xc, zc, [(0.2, h + 0.02), (0.28, h + 0.08), (0.27, h + 0.11), (0.22, h + 0.2)], n=10,
                 sharp=(2,), caps='Y' if not lid else '')
        if lid:
            AD.lathe(b, S.WOOD, xc, zc, [(0.25, h + 0.2), (0.25, h + 0.24)], n=10, caps='Y')
        soot(b, [(xc - 0.17, 0.18, z1 + 0.005), (xc + 0.17, 0.18, z1 + 0.005), (xc + 0.12, 0.46, z1 + 0.005),
                 (xc, 0.52, z1 + 0.005), (xc - 0.12, 0.46, z1 + 0.005)], (0, 0, 1))
    # fuligem do fogão na parede do fundo: abre em leque para cima, até o forro, com a borda recortada
    zw = -zi + 0.004
    xs_ = [x0 + 0.02 + (x1 + 0.5 - x0) * k / 7 for k in range(8)]
    tops = [CEIL - 0.17 - 0.5 * max(0.0, noise(k * 0.8, 9.1, 71)) * 2 - (0.35 if k == 7 else 0.0) for k in range(8)]
    for k in range(7):
        xa, xb = xs_[k], xs_[k + 1]
        fa, fb = min(xa, x1 - 0.06), min(xb, x1 - 0.06)   # o pé da mancha fica na largura do fogão
        soot(b, [(fa, h + 0.05, zw), (fb, h + 0.05, zw), (xb, tops[k + 1], zw), (xa, tops[k], zw)], (0, 0, 1))
    b.quad(S.THATCH, [(1.2, 0.012, -0.35), (3.0, 0.012, -0.35), (3.0, 0.012, 0.55), (1.2, 0.012, 0.55)], out=(0, 1, 0))
    jx, jz = x1 + 0.4, z0 + 0.36
    AD.lathe(b, S.EARTH, jx, jz, [(0.2, 0.0), (0.31, 0.3), (0.27, 0.62), (0.2, 0.7)], n=10)
    AD.lathe(b, S.WOOD, jx, jz, [(0.23, 0.7), (0.23, 0.74)], n=10, caps='Y')
    with b.details():
        AD.rope(b, S.BAMBOO, [(jx - 0.1, 0.78, jz - 0.04), (jx + 0.18, 0.76, jz + 0.3)], 0.012, n=4, caps=True)
    b.col_box((x0 - 0.1, 0, z0 - 0.1), (jx + 0.33, h + 0.1, z1 + 0.05))

    # prateleira de potes na parede do fundo (acima da cabeça)
    sx0, sx1, sy = 0.7, 2.9, 1.95
    b.box(S.WOOD, (sx0, sy - 0.04, -zi), (sx1, sy, -zi + 0.3), along='x', faces='xXyYZ')
    with b.details():
        for x in (sx0 + 0.15, sx1 - 0.15):
            b.box(S.DARK, (x - 0.025, sy - 0.24, -zi), (x + 0.025, sy - 0.04, -zi + 0.25), faces='xXyZ')
        for k, (x, r, hh) in enumerate(((sx0 + 0.35, 0.12, 0.24), (sx0 + 0.75, 0.1, 0.3), (sx0 + 1.2, 0.13, 0.2),
                                        (sx0 + 1.65, 0.09, 0.26))):
            AD.lathe(b, S.EARTH if k % 2 else S.DARK, x, -zi + 0.15, [(r * 0.7, sy), (r, sy + hh * 0.5), (r * 0.6, sy + hh)],
                     n=7, caps='Y')
    # ferramentas do ferreiro penduradas na parede da direita: tenazes e martelos em cavilhas
    with b.details():
        xw = xi - 0.005
        for k, z in enumerate((-1.3, -0.95, -0.6, -0.2, 0.2)):
            b.box(S.DARK, (xw - 0.08, 2.42, z - 0.02), (xw, 2.46, z + 0.02), along='x', faces='xyYzZ')
            if k < 3:   # tenazes: dois braços abertos
                for dz in (-0.035, 0.035):
                    AD.rope(b, S.BRONZE, [(xw - 0.05, 2.42, z), (xw - 0.03, 1.95, z + dz * 2.2)], 0.012, n=4, caps=True)
            else:       # martelo pendurado pela cabeça
                AD.rope(b, S.WOOD, [(xw - 0.05, 2.38, z), (xw - 0.04, 1.92, z)], 0.017, n=5, caps=True)
                b.box(S.BRONZE, (xw - 0.1, 2.38, z - 0.11), (xw - 0.02, 2.46, z + 0.11), along='z')


def collision(b):
    """
    Corpo oco: as quatro paredes (a da frente em dois pedaços, com a porta) do chão até o forro e
    um bloco do forro até o topo das paredes. As paredes saem COL_OUT para fora (base e pilares) e,
    na fachada, COL_FRONT (janelas de grade, persianas e a folha aberta).
    """
    o, i, f = COL_OUT, COL_IN, COL_FRONT
    b.col_box((-X1 - o, 0, -Z1 - o), (X1 + o, CEIL, -Z1 + i))
    b.col_box((-X1 - o, 0, -Z1 + i), (-X1 + i, CEIL, Z1 - i))
    b.col_box((X1 - i, 0, -Z1 + i), (X1 + o, CEIL, Z1 - i))
    b.col_box((-X1 - o, 0, Z1 - i), (DOOR[0], CEIL, Z1 + f))
    b.col_box((DOOR[1], 0, Z1 - i), (X1 + o, CEIL, Z1 + f))
    b.col_box((-X1 - o, CEIL, -Z1 - o), (X1 + o, PLATE, Z1 + o))


def build():
    b = Building(NAME)
    body(b)
    door(b)
    interior(b)
    hisashi(b)
    udatsu(b)
    roof = b.roof((-X1, -Z1, X1, Z1), PLATE, S.ROOF_TILED, hip=0.0, axis='x', gable_mat=S.PLASTER, detail=True,
                  fascia_mat=S.DARK, **MAIN)
    # cinza nas calhas das duas águas do telhado principal
    ez, ex = Z1 + OVER, X1 + VERGE
    rise = math.tan(MAIN['pitch']) * ez
    pitch, r = S.TILE_PITCH, S.TILE_R
    n_side = int((ex - r * 1.2) / pitch + 0.5)
    xs = [pitch * k for k in range(-n_side + 1, n_side)]
    with b.details():
        for sgn in (1, -1):
            nrm = Vector((0, ez, sgn * rise)).normalized()

            def P(x, t, lift, sgn=sgn, nrm=nrm):
                return Vector((x, roof['eave_y'] + rise * t, sgn * ez * (1 - t))) + nrm * lift
            ash_strips(b, P, xs, pitch / 2 - r * 1.05, 0.08, 0.9, ez, seed=3 if sgn > 0 else 7, thr=0.0)
    noren(b, DOOR_C, 0.7, DOOR_H + 0.17, 0.55, Z1 + 0.19)
    fire_water(b, -2.62, Z1 + 0.62)
    ash_bucket(b, -1.86, Z1 + 0.52)
    for i in (0, 3):
        sudare(b, XS[i] + 0.16, XS[i + 1] - 0.16, 2.28, 1.62, Z1 + 0.19)
    collision(b)
    return b


def interior_shot(path):
    """Um quadro de dentro da casa (câmera em perspectiva, uma luz no meio), para conferir o térreo."""
    scene = bpy.context.scene
    house = bpy.data.objects[NAME]
    off = house.location.copy()

    def W(p):
        return Vector(to_bl(p)) + off

    cam_data = bpy.data.cameras.new('interior-camera')
    cam_data.lens = 13
    cam = bpy.data.objects.new('interior-camera', cam_data)
    scene.collection.objects.link(cam)
    cam.location = W((2.9, 1.55, 1.9))
    cam.rotation_euler = (W((-2.2, 1.0, -2.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    lamp = bpy.data.lights.new('interior-lamp', 'POINT')
    lamp.energy = 900
    lamp_obj = bpy.data.objects.new('interior-lamp', lamp)
    lamp_obj.location = W((0.0, 2.2, 0.3))
    scene.collection.objects.link(lamp_obj)
    hidden = [o for o in bpy.data.objects if o.name.endswith('_col') or o.name.startswith('scale-figure')]
    for o in hidden:
        o.hide_render = True
    old_cam = scene.camera
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = 900, 700
    scene.render.filepath = path
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        bpy.ops.render.render(write_still=True)
    scene.camera = old_cam
    for o in hidden:
        o.hide_render = False


if __name__ == '__main__':
    house = build()
    CLOSE = [
        ('entrance', dict(az=12, el=6, center=(-1.4, 1.6, Z1 + 0.8), size=4.4)),
        ('hisashi', dict(az=-30, el=22, center=(-2.4, 3.2, Z1 + 0.7), size=4.4)),
        ('noren', dict(az=0, el=4, center=(DOOR_C, 2.15, Z1 + 0.2), size=1.7)),
        ('water', dict(az=35, el=10, center=(-2.4, 0.9, Z1 + 0.6), size=2.8)),
        ('left', dict(az=-90, el=8, center=(-X1, 2.4, -0.5), size=6.5)),
        ('back', dict(az=200, el=12, center=(0.0, 2.4, -Z1), size=8.5)),
        ('roof', dict(az=25, el=38, center=(1.5, 5.4, 0.0), size=6.0)),
    ]
    finish(house, name=NAME, budget=BUDGET, closeups=CLOSE)
    interior_shot(os.path.join(ROOT, 'docs', 'previews', f'{NAME}-interior.png'))
