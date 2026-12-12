"""
Guarda do Portão: o posto dos soldados na estrada, antes do portão da província vizinha. Duas peças
no mesmo .glb, cada uma com a origem no centro da própria base:

  guardhouse  quartel da guarda (bansho): casa térrea baixa e comprida, de 6 x 3 vãos (10,9 x 5,5 m),
              com a cumeeira ao longo de x. Paredes de reboco branco com rodapé de tábua queimada e
              mata-juntas; na fachada (+z), uma varanda corrida (engawa) sobre pedras, debaixo do
              beiral fundo, com a porta larga de correr no meio (duas folhas de tábua) e janelas de
              grade grossa de madeira (os guardas olham a estrada por elas). Telhado de telha cinza
              de quatro águas (yosemune) com beiral de 1,5 m.
  alarm-drum  tambor de alarme (taiko) deitado num cavalete de madeira com telhadinho de lascas,
              1,6 m de largura, 1 m de fundo e 2,2 m de altura, com as baquetas penduradas num
              pilar.

Kit 2 (detalhado): pilares chanfrados, telhas redondas com os discos do beiral,
cumeeira em camadas com as telhas de demônio, espigões, caibros, braços (udegi) saindo de cada pilar
com a terça do beiral (dashigeta) por cima, janelas salientes de grade grossa com peitoril, porta de
tábuas no trilho com puxadores, o pano da guarda sobre a porta com o brasão (um aro com a montanha
em divisa sobre os dois pilares de um portão: desenho próprio, de nenhum clã), o suporte de armas na
varanda (duas lanças e os três bastões de captura: sasumata, sodegarami e tsukubo), duas lanternas
de poste ladeando o degrau de pedra, um banco encostado na parede da direita e os baldes de incêndio
empilhados em pirâmide na ponta esquerda.

Jogo: a Nagi sobe na varanda pelo degrau de pedra do meio (a colisão é uma rampa) e anda nela de
ponta a ponta sem bater a cabeça (a aba de colisão do beiral começa a ~2,4 m do chão; ela em pé na
varanda chega a 2,16 m). As quatro paredes seguram. Do chão ela se pendura no beiral em qualquer dos
quatro lados (aba de colisão a ~2,9 m), sobe e anda até a cumeeira. O suporte de armas fica colado
na parede, com 0,25 m de fundo e colisão própria: sobra 1,05 m de varanda livre na frente dele.
Banco, baldes e lanternas ficam no chão, fora da varanda, cada um com a sua caixa de colisão.
O tambor é sólido (as duas laterais do cavalete, o corpo do tambor e o telhadinho).

Rodar:  blender -b -P tools/blender/build-guardhouse.py   (ou: npm run assets:build -- guardhouse)
Gera:   assets-src/guardhouse.blend, frontend/public/assets/models/guardhouse.glb,
        docs/previews/guardhouse.png (e os closes guardhouse-*.png)
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish, spaced  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
NX, NZ = 6, 3                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
FOOT = 0.2                         # altura da base de pedra
FLOOR = S.FLOOR_H                  # piso da varanda
PLATE = 3.15                       # topo das paredes: a aba de colisão do beiral fica a ~2,9 m do chão
RAIL = 2.3                         # travessa acima da porta e das janelas
SKIRT = 1.15                       # topo do rodapé de tábua queimada
POST = 0.2                         # pilar chanfrado (só visual: a colisão do corpo é um bloco)
OVER = 1.5                         # beiral: cobre a varanda inteira
DECK_Z = Z1 + 1.3                  # borda da varanda
DOOR_X = 1.3                       # meia largura da porta do meio
# Pilares da fachada: porta larga no meio e dois vãos de cada lado
FRONT_X = [-X1, -(X1 + DOOR_X) / 2, -DOOR_X, DOOR_X, (X1 + DOOR_X) / 2, X1]
RACK_D = 0.25                      # quanto o suporte de armas sai da parede (colisão)
ARM_D = 0.85                       # a terça do beiral corre a esta distância das paredes
# O telhado tem 14 x 8,5 m: com a telha normal do kit (fiada de 1/3 m) passa de 8 mil triângulos.
# Fiadas de meio metro com a telha um pouco mais grossa, e caibros a cada 0,7 m.
TILES = dict(tile_pitch=0.5, tile_r=0.085, rafter=(0.09, 0.1, 0.7))
BUDGET = {'guardhouse': 8000, 'alarm-drum': 3000}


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

    def quad(self, b, mat, u0, u1, y0, y1, d):
        b.quad(mat, [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)], out=self.n)


def skirt(b, bay, y0=FOOT + S.BEAM):
    """Rodapé de tábua queimada: mata-juntas de pé e a travessa de arremate em cima (o reboco começa aí)."""
    with b.details():
        n = max(2, round(bay.L / 0.6))
        for k in range(1, n):
            u = bay.L * k / n
            bay.box(b, S.DARK, u - 0.028, u + 0.028, y0, SKIRT - 0.03, 0.0, 0.03, bottom=False, top=False)
    bay.box(b, S.DARK, 0.0, bay.L, SKIRT - 0.05, SKIRT + 0.05, 0.0, 0.06, along='u')


def plain_bay(b, bay, y0=FOOT):
    """Vão fechado: rodapé de tábua escura, reboco branco e a faixa de reboco acima da travessa."""
    a, c = bay.ends()
    b.wall(a, c, y0, SKIRT, S.DARK)
    b.wall(a, c, SKIRT, PLATE, S.PLASTER)
    skirt(b, bay, max(y0, FOOT + S.BEAM))


def grille_window(b, bay, y0, y1, margin=0.42, bars=8, bar=0.065, out=0.13):
    """
    Janela saliente de grade grossa (a janela de vigia do quartel): caixa de madeira que avança da
    parede, com o peitoril, a verga e as barras grossas de pé; por trás, o escuro da sala.
    """
    u0, u1 = margin, bay.L - margin
    fw = 0.09
    bay.quad(b, S.DARK, u0, u1, y0, y1, 0.01)
    bay.box(b, S.DARK, u0 - fw - 0.06, u1 + fw + 0.06, y0 - 0.08, y0, 0.0, out + 0.05, along='u')   # peitoril
    bay.box(b, S.DARK, u0 - fw - 0.03, u1 + fw + 0.03, y1, y1 + fw, 0.0, out + 0.03, along='u')     # verga
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):                                                   # ombreiras
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, out, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + (u1 - u0) * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - bar / 2, u + bar / 2, y0, y1, out - bar - 0.02, out - 0.02, bottom=False, top=False)
        for yy in (y0 + (y1 - y0) * 0.33, y0 + (y1 - y0) * 0.67):                                    # travessas
            bay.box(b, S.DARK, u0, u1, yy - 0.025, yy + 0.025, 0.02, out - bar - 0.02, along='u')


def renji_window(b, bay, y0, y1, width=1.0, bars=6):
    """Janela de ripas (renji-mado) das paredes de trás e dos lados: moldura, peitoril e ripas de pé."""
    u0, u1 = (bay.L - width) / 2, (bay.L + width) / 2
    fw = 0.07
    bay.quad(b, S.DARK, u0, u1, y0, y1, 0.008)
    bay.box(b, S.DARK, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.07, along='u')
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.06, y0, 0.0, 0.1, along='u')
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.07, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + width * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - 0.024, u + 0.024, y0, y1, 0.01, 0.048, bottom=False, top=False)
        bay.box(b, S.DARK, u0, u1, (y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, 0.01, 0.05, along='u')


def plank_door(b, bay, floor, inset=0.06):
    """
    Porta de correr de tábuas em duas folhas desencontradas, no trilho rente ao piso `floor`, com os
    montantes, as travessas e um puxador de ferro em cada folha.
    """
    L = bay.L
    y0, y1 = floor, RAIL - S.BEAM / 2
    bay.quad(b, S.DARK, 0.0, L, y0, RAIL, 0.004)                           # vão escuro atrás das folhas
    bay.box(b, S.DARK, 0.0, L, y0, y0 + 0.04, 0.0, 0.14, along='u')         # trilho (shikii)
    mid = L / 2
    for k, (ua, ub, d) in enumerate(((inset, mid + 0.05, 0.02), (mid - 0.05, L - inset, 0.065))):
        ya = y0 + 0.04
        bay.box(b, S.WOOD, ua, ub, ya, y1, d, d + 0.035, bottom=False)
        dd = d + 0.035
        with b.details():
            for u in (ua, ub - 0.07):
                bay.box(b, S.DARK, u, u + 0.07, ya, y1, dd, dd + 0.02, bottom=False, top=False)
            for yy in (ya, ya + (y1 - ya) * 0.36, ya + (y1 - ya) * 0.7, y1 - 0.07):
                bay.box(b, S.DARK, ua + 0.07, ub - 0.07, yy, yy + 0.07, dd, dd + 0.02, along='u')
            hu = ub - 0.16 if k == 0 else ua + 0.16
            bay.box(b, S.BRONZE, hu - 0.025, hu + 0.025, floor + 0.85, floor + 1.03, dd + 0.02, dd + 0.035)


# =================== o pano da guarda e o brasão ===================
def crest(b, c, r, mat=S.PLASTER, lift=0.006):
    """
    Brasão da Guarda do Portão, chapado e olhando para +z, com o centro em `c` e raio `r`: um aro, a
    montanha em divisa e, embaixo dela, os dois pilares do portão. Desenho próprio (de nenhum clã).
    """
    c = Vector(c) + Vector((0, 0, lift))
    out = (0, 0, 1)

    def P(u, v):
        return c + Vector((u * r, v * r, 0))

    n = 14
    for k in range(n):                                    # aro
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        b.quad(mat, [P(math.cos(a0), math.sin(a0)), P(math.cos(a1), math.sin(a1)),
                     P(0.8 * math.cos(a1), 0.8 * math.sin(a1)), P(0.8 * math.cos(a0), 0.8 * math.sin(a0))], out=out)
    # montanha em divisa (duas barras que se encontram no alto)
    for s in (1, -1):
        b.quad(mat, [P(0, 0.58), P(s * 0.62, 0.0), P(s * 0.62, -0.2), P(0, 0.34)], out=out)
    # os dois pilares do portão, debaixo da montanha
    for s in (1, -1):
        b.quad(mat, [P(s * 0.14, -0.58), P(s * 0.32, -0.58), P(s * 0.32, -0.02), P(s * 0.14, 0.14)], out=out)


def guard_cloth(b, y_top, drop, half, z):
    """
    Pano da guarda sobre a porta: vara de bambu em dois ganchos, a barra de cima e três panos
    separados por fendas, o do meio com o brasão em branco.
    """
    y_bar = y_top - 0.14
    AD.rope(b, S.BAMBOO, [(-half - 0.12, y_top + 0.02, z), (half + 0.12, y_top + 0.02, z)], 0.022, n=5, caps=True)
    for sgn in (1, -1):   # ganchos de ferro na parede
        b.box(S.BRONZE, (sgn * (half + 0.05) - 0.012, y_top - 0.02, Z1), (sgn * (half + 0.05) + 0.012, y_top, z + 0.03),
              along='z', faces='xXyYZ')
    for face in (1, -1):
        b.quad(S.CLOTH, [(-half, y_bar, z), (half, y_bar, z), (half, y_top, z), (-half, y_top, z)], out=(0, 0, face))
    w = 2 * half / 3
    for i in range(3):
        xa, xb = -half + w * i + 0.015, -half + w * (i + 1) - 0.015
        sway = 0.0 if i == 1 else 0.04 * (1 if i else -1)   # o pano do meio fica reto: leva o brasão
        pts = [(xa, y_top - drop, z + sway), (xb, y_top - drop, z + sway * 0.4), (xb, y_bar, z), (xa, y_bar, z)]
        for face in (1, -1):
            b.quad(S.CLOTH, pts, out=(0, 0, face))
    crest(b, (0, y_top - 0.14 - (drop - 0.14) / 2, z), min(w * 0.36, (drop - 0.14) * 0.42))


# =================== suporte de armas ===================
def spiked_sleeve(b, x, z, y0, y1):
    """Luva de ferro com espinhos na ponta do bastão de captura (para ninguém agarrar o cabo)."""
    AD.lathe(b, S.BRONZE, x, z, [(0.026, y0), (0.026, y1)], n=5)
    n = 4
    for k in range(n):
        y = y0 + (y1 - y0) * (k + 0.5) / n
        s = 1 if k % 2 else -1
        xa, xb = sorted((x + s * 0.02, x + s * 0.065))
        b.box(S.BRONZE, (xa, y - 0.01, z - 0.008), (xb, y + 0.01, z + 0.008), along='x', faces='yYzZ' + ('X' if s > 0 else 'x'))


def weapon_rack(b, x0, x1):
    """
    Suporte de armas colado na parede da frente, sobre a varanda: dois montantes, duas travessas
    com encaixes e a tábua de baixo; nele, duas lanças (yari) e os três bastões de captura:
    sasumata (forquilha), sodegarami (farpas que enroscam na manga) e tsukubo (travessa com dentes).
    Tudo dentro de RACK_D da parede, com uma caixa de colisão.
    """
    zw = Z1
    y0 = FLOOR
    for x in (x0, x1):   # montantes
        b.box(S.DARK, (x - 0.04, y0, zw), (x + 0.04, y0 + 1.75, zw + 0.2), faces='xXZY')
    for y in (y0 + 0.55, y0 + 1.55):   # travessas
        b.box(S.DARK, (x0 - 0.08, y - 0.035, zw + 0.14), (x1 + 0.08, y + 0.035, zw + 0.21), along='x')
    b.box(S.WOOD, (x0 - 0.08, y0, zw + 0.02), (x1 + 0.08, y0 + 0.06, zw + RACK_D - 0.01), along='x', faces='xXZY')
    b.col_box((x0 - 0.08, y0, zw), (x1 + 0.08, y0 + 1.9, zw + RACK_D))

    zp = zw + 0.105            # os cabos ficam entre a parede e as travessas
    xs = [x0 + (x1 - x0) * (i + 0.5) / 5 for i in range(5)]
    tops = [2.52, 2.2, 2.3, 2.24, 2.56]
    with b.details():
        for x, top in zip(xs, tops):
            AD.rope(b, S.WOOD, [(x, y0 + 0.06, zp), (x, top, zp)], 0.019, n=5)
            for y in (y0 + 0.55, y0 + 1.55):   # encaixe: o toco que separa um cabo do outro
                b.box(S.DARK, (x + 0.03, y - 0.035, zw + 0.06), (x + 0.055, y + 0.035, zw + 0.14), along='z', faces='xXyY')
        # lanças (yari): virola e a lâmina reta
        for x, top in ((xs[0], tops[0]), (xs[4], tops[4])):
            AD.lathe(b, S.BRONZE, x, zp, [(0.024, top - 0.1), (0.024, top), (0.012, top + 0.02)], n=5)
            AD.lathe(b, S.BRONZE, x, zp, [(0.012, top + 0.02), (0.032, top + 0.07), (0.0, top + 0.34)], n=4, smooth=False)
        # sasumata: forquilha em U
        x, top = xs[1], tops[1]
        spiked_sleeve(b, x, zp, top - 0.4, top)
        u = [(-0.17, 0.3), (-0.165, 0.14), (-0.1, 0.03), (0.0, 0.0), (0.1, 0.03), (0.165, 0.14), (0.17, 0.3)]
        AD.rope(b, S.BRONZE, [(x + a, top + c, zp) for a, c in u], 0.014, n=4, caps=True)
        # sodegarami: haste com fileiras de farpas viradas para cima e para baixo
        x, top = xs[2], tops[2]
        spiked_sleeve(b, x, zp, top - 0.4, top)
        AD.rope(b, S.BRONZE, [(x, top, zp), (x, top + 0.3, zp)], 0.013, n=4, caps=True)
        for k, yy in enumerate((0.06, 0.15, 0.24)):
            for s in (1, -1):
                tip = 0.07 if k % 2 == 0 else -0.07
                AD.rope(b, S.BRONZE, [(x, top + yy, zp), (x + s * 0.07, top + yy + tip * 0.3, zp),
                                      (x + s * 0.11, top + yy + tip, zp)], [0.011, 0.01, 0.003], n=4)
        # tsukubo: travessa em T com dentes
        x, top = xs[3], tops[3]
        spiked_sleeve(b, x, zp, top - 0.4, top)
        b.box(S.BRONZE, (x - 0.17, top, zp - 0.02), (x + 0.17, top + 0.045, zp + 0.02), along='x')
        for k in range(6):
            xt = x - 0.145 + 0.058 * k
            AD.lathe(b, S.BRONZE, xt, zp, [(0.014, top + 0.045), (0.0, top + 0.1)], n=4, smooth=False)


# =================== coisas do posto ===================
def post_lantern(b, x, z):
    """Lanterna de poste (tsuji-andon): pedra de apoio, poste, caixa de papel com moldura e telhadinho."""
    AD.stone_base(b, x, z, 0.0, 0.12, 0.2, 0.15, n=6)
    b.box(S.DARK, (x - 0.06, 0.1, z - 0.06), (x + 0.06, 1.16, z + 0.06), faces='xXzZ')
    b.box(S.DARK, (x - 0.19, 1.16, z - 0.19), (x + 0.19, 1.2, z + 0.19), along='x')
    b.box(S.PAPER, (x - 0.15, 1.2, z - 0.15), (x + 0.15, 1.58, z + 0.15), faces='xXzZ')
    with b.details():
        for sx in (1, -1):
            for sz in (1, -1):
                b.box(S.DARK, (x + sx * 0.15 - 0.018, 1.2, z + sz * 0.15 - 0.018),
                      (x + sx * 0.15 + 0.018, 1.58, z + sz * 0.15 + 0.018), faces='xXzZ')
        for sx in (1, -1):   # travessa do meio em cada face
            b.box(S.DARK, (x + sx * 0.155 - 0.006, 1.38, z - 0.15), (x + sx * 0.155 + 0.006, 1.4, z + 0.15), along='z',
                  faces='xXyY')
            b.box(S.DARK, (x - 0.15, 1.38, z + sx * 0.155 - 0.006), (x + 0.15, 1.4, z + sx * 0.155 + 0.006), along='x',
                  faces='zZyY')
    # telhadinho em pirâmide, com a aba
    r, y0, y1 = 0.3, 1.58, 1.8
    corners = [Vector((x - r, y0, z - r)), Vector((x + r, y0, z - r)), Vector((x + r, y0, z + r)), Vector((x - r, y0, z + r))]
    apex = Vector((x, y1, z))
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        mid = (p + q) / 2 - Vector((x, y0, z))
        b.quad(S.WOOD, [p, q, apex], out=mid + UP * 0.3)
    b.quad(S.DARK, corners, out=(0, -1, 0))
    AD.lathe(b, S.DARK, x, z, [(0.045, y1 - 0.04), (0.05, y1 + 0.01), (0.0, y1 + 0.07)], n=5)
    b.col_box((x - 0.16, 0, z - 0.16), (x + 0.16, 1.7, z + 0.16))


def bench(b, x0, x1, z0, z1, seat=0.43):
    """Banco de tábua grossa, com os pés de tábua e a travessa, encostado na parede da direita."""
    b.box(S.WOOD, (x0, seat - 0.055, z0), (x1, seat, z1), along='z')
    for z in (z0 + 0.18, z1 - 0.18):
        b.box(S.DARK, (x0 + 0.04, 0, z - 0.03), (x1 - 0.04, seat - 0.055, z + 0.03), faces='xXzZ')
    b.box(S.DARK, ((x0 + x1) / 2 - 0.025, 0.14, z0 + 0.21), ((x0 + x1) / 2 + 0.025, 0.22, z1 - 0.21), along='z', faces='xXyY')
    b.col_box((x0, 0, z0), (x1, seat, z1))


def bucket(b, x, y, z, r=0.165, h=0.29, turn=0.0, up=True):
    """Balde de incêndio de aduelas, com o aro de bambu, as duas orelhas e a alça de corda."""
    AD.lathe(b, S.WOOD, x, z, [(r * 0.8, y), (r, y + h)], n=8)
    AD.lathe(b, S.DARK, x, z, [(r, y + h), (r * 0.86, y + h), (r * 0.82, y + h * 0.45)], n=8, sharp=(1,), caps='y')
    with b.details():
        for f in (0.5,):
            rr = r * (0.8 + 0.2 * f) + 0.007
            AD.lathe(b, S.BAMBOO, x, z, [(rr, y + h * f - 0.03), (rr + 0.004, y + h * f + 0.03)], n=8)
        cs, sn = math.cos(turn), math.sin(turn)
        ears = []
        for s in (1, -1):
            ex, ez = x + s * cs * r * 0.94, z + s * sn * r * 0.94
            b.box(S.WOOD, (ex - 0.02, y + h, ez - 0.02), (ex + 0.02, y + h + 0.07, ez + 0.02), faces='xXzZY')
            ears.append(Vector((ex, y + h + 0.045, ez)))
        mid = (ears[0] + ears[1]) / 2 + UP * 0.1
        if not up:   # com outro balde em cima, a alça fica caída para fora, na borda
            mid = (ears[0] + ears[1]) / 2 + Vector((-r * 1.02, -0.03, 0))
        AD.rope(b, S.THATCH, [ears[0], mid, ears[1]], 0.011, n=3)


def fire_buckets(b, x, z0):
    """
    Baldes de incêndio empilhados em pirâmide (3, 2, 1) sobre um estrado, encostados na parede da
    esquerda perto do canto da frente, com o tonel d'água ao lado.
    """
    r, pitch, h = 0.165, 0.36, 0.3
    z1 = z0 + 2 * pitch
    for z in (z0 - 0.1, z1 + 0.1):
        b.box(S.DARK, (x - 0.22, 0, z - 0.04), (x + 0.22, 0.08, z + 0.04), along='x', faces='xXzZ')
    b.box(S.WOOD, (x - 0.24, 0.08, z0 - r - 0.08), (x + 0.24, 0.12, z1 + r + 0.08), along='z')
    y = 0.12
    for row, n in enumerate((3, 2, 1)):
        for i in range(n):
            z = z0 + pitch * (i + row * 0.5)
            bucket(b, x, y + row * h, z, r=r, h=h - 0.01, turn=math.pi / 2 + 0.3 * (i - row), up=(row == 2))
    b.col_box((x - 0.24, 0, z0 - r - 0.08), (x + 0.24, 0.12 + 2 * h, z1 + r + 0.08))
    # Tonel d'água (tensui-oke) com a tampa e a concha em cima
    zt, rt, ht = z0 - 0.75, 0.3, 0.72
    AD.lathe(b, S.WOOD, x, zt, [(rt * 0.86, 0.0), (rt * 0.97, ht * 0.3), (rt, ht * 0.6), (rt * 0.95, ht)], n=10)
    AD.lathe(b, S.DARK, x, zt, [(rt * 0.95, ht), (rt * 1.0, ht + 0.03)], n=10, caps='Y')
    with b.details():
        for f in (0.15, 0.5, 0.86):
            rr = rt * (0.86 + 0.14 * math.sin(math.pi * 0.5 * min(1.0, f / 0.6))) + 0.01
            AD.lathe(b, S.BAMBOO, x, zt, [(rr, ht * f - 0.025), (rr + 0.004, ht * f + 0.025)], n=10)
        # concha (hishaku): copo e cabo, deitada na tampa
        AD.lathe(b, S.BAMBOO, x - 0.05, zt + 0.08, [(0.05, ht + 0.03), (0.055, ht + 0.12)], n=6, caps='y')
        AD.rope(b, S.BAMBOO, [(x - 0.05, ht + 0.09, zt + 0.08), (x + 0.12, ht + 0.06, zt - 0.32)], 0.011, n=4, caps=True)
    b.col_box((x - rt, 0, zt - rt), (x + rt, ht, zt + rt))


# =================== o quartel ===================
def eave_under(d):
    """Altura da face de baixo do telhado a `d` metros da parede (a mesma conta de Building.roof)."""
    o = S.ROOF_TILED
    ez = Z1 + OVER
    rise = math.tan(o['pitch']) * ez

    def prof(t):
        return rise * ((1 - o['sag']) * t + o['sag'] * t * t)
    return PLATE - prof(OVER / ez) + prof((OVER - d) / ez)


def eave_arms(b):
    """
    Braços (udegi) saindo de cada pilar e a terça do beiral (dashigeta) apoiada nas pontas deles,
    em volta da casa: é o que segura o beiral fundo sem pilares na varanda. Ficam acima da cabeça
    de quem anda na varanda (a face de baixo do braço a ~2,4 m do chão).
    """
    top = eave_under(ARM_D) - S.RAFTER[1] - 0.015      # debaixo dos caibros
    pur, arm = 0.13, 0.12
    ya = top - pur - arm
    gx, gz = X1 + ARM_D, Z1 + ARM_D
    h = pur / 2
    b.box(S.DARK, (-gx - 0.25, top - pur, gz - h), (gx + 0.25, top, gz + h), along='x')
    b.box(S.DARK, (-gx - 0.25, top - pur, -gz - h), (gx + 0.25, top, -gz + h), along='x')
    b.box(S.DARK, (gx - h, top - pur, -gz - 0.25), (gx + h, top, gz + 0.25), along='z')
    b.box(S.DARK, (-gx - h, top - pur, -gz - 0.25), (-gx + h, top, gz + 0.25), along='z')
    back_x = [-X1 + 2 * X1 * i / NX for i in range(NX + 1)]
    side_z = [-Z1 + 2 * Z1 * i / NZ for i in range(NZ + 1)]
    with b.details():
        for xs, sz in ((FRONT_X, 1), (back_x, -1)):
            for x in xs:
                za, zb = sorted((sz * Z1, sz * (gz + 0.16)))
                b.box(S.DARK, (x - 0.055, ya, za), (x + 0.055, ya + arm, zb), along='z', faces='xXyY' + ('Z' if sz > 0 else 'z'))
                if sz > 0:   # mão-francesa curta debaixo do braço, só na fachada
                    b.beam(S.DARK, (x, ya - 0.36, Z1 + 0.06), (x, ya + 0.02, Z1 + 0.48), 0.07, 0.07, ends=False)
        for sx in (1, -1):
            for z in side_z:
                xa, xb = sorted((sx * X1, sx * (gx + 0.16)))
                b.box(S.DARK, (xa, ya, z - 0.055), (xb, ya + arm, z + 0.055), along='x', faces='zZyY' + ('X' if sx > 0 else 'x'))
    return ya


def build_guardhouse():
    b = Building('guardhouse')
    rect = (-X1, -Z1, X1, Z1)
    b.base((-X1 - 0.2, -Z1 - 0.2, X1 + 0.2, Z1 + 0.2), h=FOOT)
    # Cantos, vigas e a colisão do corpo; os pilares do meio vão à mão (a fachada tem a porta larga)
    b.frame(rect, FOOT, PLATE, 1, 1, rail=RAIL - FOOT, post=POST, post_shape='chamfer')
    back_x = [-X1 + 2 * X1 * i / NX for i in range(NX + 1)]
    side_z = [-Z1 + 2 * Z1 * i / NZ for i in range(NZ + 1)]
    inner = [(x, Z1) for x in FRONT_X[1:-1]] + [(x, -Z1) for x in back_x[1:-1]] + \
            [(sx * X1, z) for sx in (1, -1) for z in side_z[1:-1]]
    for x, z in inner:
        b.post(x, z, FOOT, PLATE, size=POST, col=False, shape='chamfer')

    # ---------- fachada: suporte de armas, janela, porta larga, duas janelas ----------
    front = [Bay((FRONT_X[i], Z1), (FRONT_X[i + 1], Z1)) for i in range(5)]
    win_y0, win_y1 = SKIRT + 0.2, RAIL - 0.22
    for i, bay in enumerate(front):
        if i == 2:
            plank_door(b, bay, FLOOR)
            b.wall(*bay.ends(), RAIL, PLATE, S.PLASTER)
            continue
        plain_bay(b, bay, y0=FLOOR)
        if i != 0:
            grille_window(b, bay, win_y0, win_y1)
    # ---------- lados e fundos ----------
    right = [Bay((X1, side_z[i]), (X1, side_z[i + 1])) for i in range(NZ)]
    left = [Bay((-X1, side_z[i]), (-X1, side_z[i + 1])) for i in range(NZ)]
    back = [Bay((back_x[i], -Z1), (back_x[i + 1], -Z1)) for i in range(NX)]
    for i, bay in enumerate(right):
        plain_bay(b, bay)
        if i == 0:
            renji_window(b, bay, SKIRT + 0.3, RAIL - 0.25)
    for i, bay in enumerate(left):
        plain_bay(b, bay)
        if i == 1:
            renji_window(b, bay, SKIRT + 0.3, RAIL - 0.25)
    for i, bay in enumerate(back):
        if i == 1:   # porta dos fundos (visto de trás, o segundo vão a contar da esquerda)
            plank_door(b, bay, FOOT + 0.02, inset=0.08)
            b.wall(*bay.ends(), RAIL, PLATE, S.PLASTER)
            q = bay.p(bay.L / 2, 0)
            b.box(S.STONE, (q.x - 0.7, 0, -Z1 - 0.62), (q.x + 0.7, 0.13, -Z1 - 0.2), faces='xXzY')
            continue
        plain_bay(b, bay)
        if i in (0, 3, 4):
            renji_window(b, bay, SKIRT + 0.3, RAIL - 0.25)

    # ---------- varanda corrida sobre pedras, com o degrau de pedra no meio ----------
    dx = X1 + 0.12
    b.deck((-dx, Z1, dx, DECK_Z), y=FLOOR, along='x')
    b.steps((0, FLOOR, DECK_Z), '+z', 1.7, run=0.44, mat=S.STONE)
    b.box(S.DARK, (-dx - 0.02, FLOOR - 0.11, DECK_Z), (dx + 0.02, FLOOR - 0.005, DECK_Z + 0.035), along='x', faces='xXZY')
    with b.details():
        for x in spaced(-dx + 0.12, dx - 0.12, K / 2):   # pontas das vigas do piso
            if abs(x) < 0.95:
                continue
            b.box(S.DARK, (x - 0.045, FLOOR - 0.21, Z1 + 0.2), (x + 0.045, FLOOR - 0.1, DECK_Z + 0.09), along='z', faces='xXyZ')
        for x in spaced(-dx + 0.12, dx - 0.12, K):       # pedras sob os esteios da varanda
            AD.stone_base(b, x, DECK_Z - 0.12, 0.0, 0.09, 0.17, 0.13, n=5)

    # ---------- o pano da guarda sobre a porta ----------
    guard_cloth(b, RAIL - 0.1, 0.62, DOOR_X - 0.12, Z1 + 0.15)

    # ---------- beiral: braços e terça; telhado de telha de quatro águas ----------
    eave_arms(b)
    b.roof(rect, PLATE, S.ROOF_TILED, hip=1.0, axis='x', overhang=OVER, corner_span=1.8, ridge=(0.4, 0.32),
           detail=True, fascia_mat=S.DARK, **TILES)

    # ---------- coisas do posto ----------
    weapon_rack(b, FRONT_X[0] + 0.42, FRONT_X[1] - 0.34)
    for sx in (1, -1):
        post_lantern(b, sx * 1.55, DECK_Z + 0.42)
    bench(b, X1 + 0.22, X1 + 0.62, 0.15, 1.75)
    fire_buckets(b, -X1 - 0.46, 0.95)
    return b


# =================== o tambor de alarme ===================
DRUM_Y = 1.2                       # eixo do tambor
DRUM_PX, DRUM_PZ = 0.6, 0.3        # pilares do cavalete
DRUM_PLATE = 1.82


def drum_ring(z, r, n, cy=DRUM_Y):
    return [Vector((r * math.sin(2 * math.pi * j / n), cy + r * math.cos(2 * math.pi * j / n), z)) for j in range(n)]


def taiko(b):
    """Tambor deitado (eixo ao longo de z): corpo bojudo de madeira escura, as duas peles e os cravos."""
    n = 14
    prof = [(-0.34, 0.36), (-0.2, 0.415), (0.0, 0.435), (0.2, 0.415), (0.34, 0.36)]
    P = [drum_ring(z, r, n) for z, r in prof]
    circ = 2 * math.pi * 0.43 / T
    UV = [[(z / T, circ * j / n) for j in range(n + 1)] for z, _ in prof]
    AD.grid(b, S.DARK, P, UV, smooth=True, closed=True, inside=(0, DRUM_Y, prof[0][0]))
    for sz in (1, -1):
        z_skin, r_skin = sz * 0.365, 0.372
        # aba da pele dobrada sobre o corpo e a pele (um pouco abaulada)
        band = [drum_ring(sz * 0.27, 0.397, n), drum_ring(z_skin, r_skin, n)]
        UVb = [[(0.02 * i, 0.1 * j) for j in range(n + 1)] for i in range(2)]
        AD.grid(b, S.PAPER, band, UVb, smooth=True, closed=True, inside=(0, DRUM_Y, sz * 0.3))
        rim, mid = drum_ring(z_skin, r_skin, n), drum_ring(z_skin + sz * 0.012, r_skin * 0.5, n)
        c = Vector((0, DRUM_Y, z_skin + sz * 0.016))
        for j in range(n):
            j2 = (j + 1) % n
            b.quad(S.PAPER, [rim[j], rim[j2], mid[j2], mid[j]], [(0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)], out=(0, 0, sz))
            b.quad(S.PAPER, [mid[j], mid[j2], c], [(0.1, 0.3), (0.2, 0.3), (0.15, 0.45)], out=(0, 0, sz))
        with b.details():   # duas fileiras de cravos de ferro na aba da pele
            for row, (zz, rr, m, ph) in enumerate(((sz * 0.335, 0.384, 18, 0.0), (sz * 0.295, 0.396, 18, 0.5))):
                for k in range(m):
                    a = 2 * math.pi * (k + ph) / m
                    p = Vector((rr * math.sin(a), DRUM_Y + rr * math.cos(a), zz))
                    radial = Vector((math.sin(a), math.cos(a), 0))
                    tang = Vector((math.cos(a), -math.sin(a), 0))
                    s = 0.016
                    q = [p + tang * s, p + Vector((0, 0, s)), p - tang * s, p - Vector((0, 0, s))]
                    tip = p + radial * 0.016
                    for i in range(4):
                        b.quad(S.BRONZE, [q[i], q[(i + 1) % 4], tip], out=radial + (q[i] + q[(i + 1) % 4]) / 2 - p)
    with b.details():   # argolas de ferro nos lados do corpo
        for sx in (1, -1):
            cx = sx * 0.44
            b.box(S.BRONZE, (cx - 0.02, DRUM_Y - 0.02, -0.03), (cx + 0.02, DRUM_Y + 0.02, 0.03), along='z')
            ring = [(cx + sx * 0.03, DRUM_Y - 0.06 + 0.06 * math.cos(2 * math.pi * k / 8), 0.06 * math.sin(2 * math.pi * k / 8))
                    for k in range(9)]
            AD.rope(b, S.BRONZE, ring, 0.009, n=4)


def build_alarm_drum():
    b = Building('alarm-drum')
    px, pz = DRUM_PX, DRUM_PZ
    # Laterais do cavalete: sapata no chão, dois pilares chanfrados e as travessas
    for sx in (1, -1):
        x = sx * px
        b.box(S.DARK, (x - 0.07, 0, -0.47), (x + 0.07, 0.12, 0.47), along='z', faces='xXzZY')
        with b.details():   # pontas da sapata chanfradas e as cunhas dos encaixes
            for sz in (1, -1):
                b.box(S.WOOD, (x - 0.02, 0.3, sz * (pz + 0.055) - 0.02), (x + 0.02, 0.38, sz * (pz + 0.055) + 0.02),
                      faces='xXzZyY')
        for sz in (1, -1):
            b.post(x, sz * pz, 0.12, DRUM_PLATE, size=0.11, col=False, shape='chamfer')
        b.box(S.DARK, (x - 0.035, 0.28, -pz), (x + 0.035, 0.36, pz), along='z', faces='xXyY')
        b.box(S.DARK, (x - 0.04, DRUM_PLATE - 0.34, -pz), (x + 0.04, DRUM_PLATE - 0.26, pz), along='z', faces='xXyY')
        b.box(S.DARK, (x - 0.06, DRUM_PLATE - 0.1, -pz - 0.12), (x + 0.06, DRUM_PLATE, pz + 0.12), along='z')
        b.col_box((x - 0.07, 0, -0.47), (x + 0.07, DRUM_PLATE, 0.47))
    # Travessas de um lado ao outro: as duas do berço do tambor, as de cima e o tirante de baixo
    cradle = DRUM_Y - 0.385
    for sz in (1, -1):
        z = sz * pz
        b.box(S.DARK, (-px - 0.12, cradle - 0.1, z - 0.045), (px + 0.12, cradle, z + 0.045), along='x')
        b.box(S.DARK, (-px - 0.16, DRUM_PLATE - 0.2, z - 0.045), (px + 0.16, DRUM_PLATE - 0.1, z + 0.045), along='x')
        with b.details():   # calços que não deixam o tambor rolar
            for sx in (1, -1):
                prof = [(0.0, 0.0), (0.16, 0.0), (0.16, 0.1)]
                AD.extrude(b, S.WOOD, [(sx * (0.2 + u), v) for u, v in prof], (0, cradle, z), (1, 0, 0), (0, 1, 0), 0.08)
    b.box(S.DARK, (-px, 0.2, -0.035), (px, 0.28, 0.035), along='x', faces='yYzZ')
    taiko(b)
    b.col_box((-px, cradle - 0.1, -0.37), (px, DRUM_Y + 0.44, 0.37))

    # Telhadinho de lascas de duas águas (sem colisão do kit: uma caixa basta)
    roof = b.roof((-px, -pz, px, pz), DRUM_PLATE, S.ROOF_SHINGLE, hip=0.0, axis='x', overhang=0.2, verge=0.2, lift=0.0,
                  sag=0.0, thickness=0.06, ridge=(0.12, 0.07), gable_mat=S.WOOD, col=False, detail=True, rafters=False,
                  gegyo=False)
    b.roofs.clear()   # não é telhado de subir: fica fora do relatório
    b.col_box((-px - 0.2, roof['eave_y'] - 0.06, -pz - 0.2), (px + 0.2, roof['ridge_y'], pz + 0.2))

    # Baquetas (bachi) penduradas por um cordão numa cavilha do pilar da frente, à direita
    with b.details():
        zf = pz + 0.075
        peg = Vector((px, 1.42, zf))
        b.box(S.WOOD, (px - 0.015, 1.405, pz + 0.05), (px + 0.015, 1.435, zf + 0.04), along='z', faces='xXyYZ')
        for dxk, lean in ((-0.035, -0.02), (0.035, 0.03)):
            top = Vector((px + dxk, 1.24, zf + 0.01))
            bot = Vector((px + dxk + lean, 0.86, zf + 0.012))
            AD.rope(b, S.WOOD, [top, bot], [0.017, 0.02], n=5, caps=True)
            AD.rope(b, S.THATCH, [peg + Vector((0, 0, 0.02)), top + UP * 0.02], 0.006, n=3)
    return b


if __name__ == '__main__':
    pieces = [build_guardhouse(), build_alarm_drum()]
    # Onde `finish` põe o tambor na prévia (ao lado do quartel), para os closes
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    lo1, hi1 = _bounds([pieces[1]], [Vector()])
    drum_at = Vector((hi0.x + 2.0 - lo1.x, 0, hi0.z - hi1.z))

    def at(o, x, y, z):
        return tuple(o + Vector((x, y, z)))

    CLOSE = [
        ('entrance', dict(az=18, el=8, center=(0.0, 1.5, DECK_Z), size=5.2)),
        ('rack', dict(az=-25, el=8, center=(-4.3, 1.5, Z1 + 0.4), size=3.6)),
        ('engawa', dict(az=55, el=10, center=(3.6, 1.4, Z1 + 0.7), size=4.6)),
        ('buckets', dict(az=-70, el=10, center=(-X1 - 0.4, 0.8, 1.0), size=3.4)),
        ('back', dict(az=200, el=10, center=(0.0, 1.6, -Z1), size=8.0)),
        ('roof', dict(az=35, el=30, center=(2.5, 4.0, 0.0), size=9.0)),
        ('drum', dict(az=25, el=8, center=at(drum_at, 0.0, 1.15, 0.0), size=3.0)),
        ('drum-back', dict(az=205, el=14, center=at(drum_at, 0.0, 1.15, 0.0), size=3.0)),
    ]
    finish(pieces, name='guardhouse', budget=max(BUDGET.values()), closeups=CLOSE)
    for piece in pieces:   # cada peça tem o seu orçamento (finish só confere o maior)
        if piece.triangles > BUDGET[piece.name]:
            print(f'GUARDHOUSE AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
