"""
Casa de banho da vila (yuya): salão alto e fechado de reboco branco, com rodapé alto de tábuas e
madeiramento escuro aparente, janelas de ripas só no alto das laterais (o vapor sai, ninguém
espia), telhado de telha de duas águas e, sobre o meio da cumeeira, um lanternim de ventilação.
Na fachada, entrada de dois vãos dividida por um pilar, com dois noren índigo na frente das portas
de correr, um degrau de pedra, um banco e uma tina. Nos fundos, um telheiro de tábuas cobre a
fornalha (bloco de pedra com boca de fogo e caldeirão), a tina grande e um balde; a lenha fica
empilhada contra a parede, ao lado.

Kit 2 (detalhado): telhas redondas modeladas com os discos no beiral, cumeeira em camadas com as
telhas de demônio, beiradas da empena e o enfeite (gegyo), caibros debaixo do beiral; o lanternim
ganha o mesmo telhado em miniatura. Pilares chanfrados sobre pedras, mata-juntas no rodapé de
tábuas, janelas de ripas recuadas na parede com moldura em relevo, respiro da empena emoldurado.
Na entrada: noren de pano com dobras e o símbolo das fontes termais (♨) em branco, preso num varão
redondo acima de 2,2 m; a tabuleta com o ♨ de bronze sobre a porta e duas lanternas de papel.
Nos fundos e na frente: tinas e baldes torneados com aros, baldes emborcados empilhados, caldeirão
de bronze com tampa e a lenha com as pontas das toras para fora. A colisão é a mesma de antes.

A Nagi não entra. Sobe pelos fundos: pendura no beiral do telheiro, dali alcança o beiral do
telhado principal e anda até a cumeeira; o lanternim é uma caixa de colisão em que ela sobe pulando.

Rodar:  blender -b -P tools/blender/build-bathhouse.py   (ou: npm run assets:build -- bathhouse)
Gera:   assets-src/bathhouse.blend, frontend/public/assets/models/bathhouse.glb,
        docs/previews/bathhouse.png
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
NX, NZ = 4, 3                      # vãos de frente e de fundo
HX, HZ = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
FOOT = 0.25                        # base de pedra baixa
PLATE = 4.3                        # topo das paredes: salão alto, para o beiral ficar ~1,95 m acima do telheiro
SKIRT = FOOT + 1.2                 # topo do rodapé de tábuas
RAIL = FOOT + 2.1                  # travessa sobre as portas
SILL = 3.3                         # régua sob a faixa de janelas
WIN_Y0, WIN_Y1 = 3.5, 3.98         # janelas de ripas das laterais (entre a régua e a viga do topo)
# Telhado principal: beiral um pouco mais curto e cantos quase retos (construção de vila)
MAIN = dict(overhang=0.8, lift=0.15, sag=0.25)
# Lanternim: meio comprimento (2 vãos ao todo), meia largura e quanto sobe acima do topo das águas
LX, LZ, L_UP = K, 0.65, 0.5
# Telheiro da fornalha, nos fundos: pilares em x = SX0 e SX1, a SHED_D da parede
SX0, SX1, SHED_D = -1.5 * K, 0.5 * K, 2.0
SHED_SIDE, SHED_EAVE = 0.35, 0.35  # beiral dos lados e de fora
SHED_TOP = 2.77                    # topo das tábuas na parede: a aba fica a ~2,37 m do chão
SHED_PITCH = math.radians(12)
# Entrada: varão dos noren (acima de 2,2 m) e a distância dele à parede
ROD_Y, ROD_Z = 2.33, HZ + 0.12


def main_y(z):
    """Altura do topo das águas do telhado principal em z (mesma conta de `Building.roof`)."""
    o = dict(S.ROOF_TILED)
    o.update(MAIN)
    ez = HZ + o['overhang']
    rise = math.tan(o['pitch']) * ez

    def prof(t):
        return rise * ((1 - o['sag']) * t + o['sag'] * t * t)

    return PLATE + o['thickness'] - prof(o['overhang'] / ez) + prof(1 - abs(z) / ez)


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

    def box(self, b, mat, u0, u1, y0, y1, d0, d1, along='y', bottom=True, top=True, back=False):
        """Caixa no vão, sem a face encostada na parede (`back` desenha essa também)."""
        p0, p1 = self.p(u0, y0, d0), self.p(u1, y1, d1)
        lo = tuple(min(p0[k], p1[k]) for k in range(3))
        hi = tuple(max(p0[k], p1[k]) for k in range(3))
        k = 0 if abs(self.n.x) > 0.5 else 2
        behind = ('X' if self.n[k] < 0 else 'x') if k == 0 else ('Z' if self.n[k] < 0 else 'z')
        faces = ''.join(f for f in 'xXyYzZ' if (back or f != behind) and (bottom or f != 'y') and (top or f != 'Y'))
        if along == 'u':
            along = 'x' if abs(self.r.x) > 0.5 else 'z'
        b.box(mat, lo, hi, along=along, faces=faces)

    def quad(self, b, mat, u0, u1, y0, y1, d):
        b.quad(mat, [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)], out=self.n)

    def wall(self, b, kind, u0, u1, y0, y1):
        """Pedaço de parede do kit (`b.wall`) entre u0 e u1."""
        pa, pc = self.p(u0, 0), self.p(u1, 0)
        b.wall((pa.x, pa.z), (pc.x, pc.z), y0, y1, kind)


def belt(b, ya, yb, door_gap=False, h=0.06):
    """Régua escura em volta do corpo, de ya a yb (na frente, pode parar nos vãos da entrada)."""
    s = S.POST / 2
    fronts = [(-HX - s, -K), (K, HX + s)] if door_gap else [(-HX - s, HX + s)]
    for xa, xb in fronts:
        b.box(S.DARK, (xa, ya, HZ - h), (xb, yb, HZ + h), along='x', faces='ZyY')
    b.box(S.DARK, (-HX - s, ya, -HZ - h), (HX + s, yb, -HZ + h), along='x', faces='zyY')
    b.box(S.DARK, (HX - h, ya, -HZ - s), (HX + h, yb, HZ + s), along='z', faces='XyY')
    b.box(S.DARK, (-HX - h, ya, -HZ - s), (-HX + h, yb, HZ + s), along='z', faces='xyY')


def battens(b, bay, y0, y1):
    """Mata-juntas de pé sobre o rodapé de tábuas."""
    with b.details():
        n = max(2, round(bay.L / 0.6))
        for k in range(1, n):
            u = bay.L * k / n
            bay.box(b, S.DARK, u - 0.025, u + 0.025, y0, y1, 0.0, 0.03, bottom=False, top=False)


def slat_window(b, bay, y0=WIN_Y0, y1=WIN_Y1, width=1.3, bars=8, depth=0.1):
    """
    Janela de ripas (renji-mado) recuada no reboco: o reboco contorna o vão, que tem fundo escuro
    `depth` para dentro, ombreiras, moldura em relevo com peitoril e as ripas de pé com uma barra
    no meio. Desenha também o reboco do vão inteiro, de SKIRT a PLATE.
    """
    L = bay.L
    u0, u1 = (L - width) / 2, (L + width) / 2
    for ua, ub, ya, yb in ((0, L, SKIRT, y0), (0, L, y1, PLATE), (0, u0, y0, y1), (u1, L, y0, y1)):
        bay.wall(b, S.PLASTER, ua, ub, ya, yb)
    bay.quad(b, S.DARK, u0, u1, y0, y1, -depth)
    r, n = bay.r, bay.n
    for pts, out in (([bay.p(u0, y0, -depth), bay.p(u0, y1, -depth), bay.p(u0, y1, 0), bay.p(u0, y0, 0)], r),
                     ([bay.p(u1, y0, 0), bay.p(u1, y1, 0), bay.p(u1, y1, -depth), bay.p(u1, y0, -depth)], -r),
                     ([bay.p(u0, y0, -depth), bay.p(u0, y0, 0), bay.p(u1, y0, 0), bay.p(u1, y0, -depth)], UP),
                     ([bay.p(u0, y1, 0), bay.p(u0, y1, -depth), bay.p(u1, y1, -depth), bay.p(u1, y1, 0)], -UP)):
        b.quad(S.WOOD if out is UP else S.DARK, pts, out=out)
    fw = 0.07
    bay.box(b, S.DARK, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.06, along='u')                  # verga
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.06, y0, 0.0, 0.09, along='u')  # peitoril
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):                                             # ombreiras
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.06, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + width * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - 0.022, u + 0.022, y0, y1, -0.05, -0.01, bottom=False, top=False)
        ym = (y0 + y1) / 2
        bay.box(b, S.DARK, u0, u1, ym - 0.02, ym + 0.02, -0.01, 0.02, along='u')


def lean_to(b, preset, x0, x1, y_top, run, **over):
    """
    Telhado de uma água (não existe no kit) encostado na parede dos fundos: ocupa de x0 a x1 e
    desce `run` metros para -z a partir de `y_top`. Colisão igual à de `roof`: aba plana no beiral
    (laje com FASCIA de altura) e uma rampa daí até a parede. Entra em `b.roofs` (relatório).
    """
    o = dict(preset)
    o.update(over)
    th, tan = o['thickness'], math.tan(o['pitch'])
    y_low = y_top - tan * run

    def P(d, x, y):
        return (x, y, -HZ - d)

    arc = math.hypot(run, tan * run)
    uvs = [(x0 / T, arc / T), (x1 / T, arc / T), (x1 / T, 0), (x0 / T, 0)]
    b.quad(o['mat'], [P(0, x0, y_top), P(0, x1, y_top), P(run, x1, y_low), P(run, x0, y_low)], uvs, (0, 1, 0))
    b.quad(o['soffit_mat'], [P(0, x0, y_top - th), P(0, x1, y_top - th), P(run, x1, y_low - th), P(run, x0, y_low - th)],
           uvs, (0, -1, 0))
    b.quad(o['mat'], [P(run, x0, y_low), P(run, x1, y_low), P(run, x1, y_low - th), P(run, x0, y_low - th)],
           [(x0 / T, th / T), (x1 / T, th / T), (x1 / T, 0), (x0 / T, 0)], (0, 0, -1))
    for x, sign in ((x0, -1), (x1, 1)):
        b.quad(o['ridge_mat'], [P(0, x, y_top), P(run, x, y_low), P(run, x, y_low - th), P(0, x, y_top - th)],
               [(0, 0), (0, arc / T), (th / T, arc / T), (th / T, 0)], (sign, 0, 0))

    lip = min(o.get('lip', 0.9), run * 0.6)
    lip_y = y_low + tan * lip / 2
    b.col_box(P(0, x0, lip_y - FASCIA), P(run, x1, lip_y))
    b.col_ramp(P(0, (x0 + x1) / 2, y_top), '-z', x1 - x0, run - lip, bottom_y=lip_y)
    info = dict(eave_y=y_low, lip_y=lip_y, ridge_y=y_top, plate_y=y_top - th - tan * SHED_D, th=th, tan=tan)
    b.roofs.append(info)
    return info


# =================== tinas, baldes e lenha ===================
def hoop(b, x, z, r, y, mat=S.DARK, n=10):
    """Aro em volta de uma tina de raio `r` na altura y (anel baixo e arredondado)."""
    AD.lathe(b, mat, x, z, [(r + 0.01, y), (r + 0.01, y + 0.035)], n=n)


def tub(b, x, z, r, y0, y1, hoops=(), n=10, flare=0.94, lid=False, mat=S.WOOD):
    """
    Tina / balde (oke) de aduelas, um pouco mais estreita embaixo, com aros escuros nas alturas
    `hoops` (relativas a y0). Aberta: borda clara e o fundo escuro aparecendo; `lid`: tampa de tábua.
    """
    rb = r * flare

    def rad(y):
        return rb + (r - rb) * (y - y0) / (y1 - y0)

    AD.lathe(b, mat, x, z, [(rb, y0), (r, y1)], n=n, caps='Y' if lid else '')
    if not lid:
        AD.lathe(b, S.DARK, x, z, [(r - 0.022, y1 - 0.03), (r - 0.022, y1 - 0.002)], n=n, caps='Y')
        AD.lathe(b, mat, x, z, [(r, y1 - 0.004), (r - 0.022, y1)], n=n, smooth=False)
    for h in hoops:
        hoop(b, x, z, rad(y0 + h), y0 + h, n=n)


def oke_down(b, x, z, y0, r=0.14, h=0.16, n=10, ring=True):
    """Balde emborcado (para empilhar): boca larga embaixo, fundo em cima, um aro."""
    AD.lathe(b, S.WOOD, x, z, [(r, y0), (r * 0.9, y0 + h)], n=n, caps='Y')
    if ring:
        hoop(b, x, z, r * 0.97, y0 + h * 0.22, n=n)


def onsen_mark(b, mat, cx, cy, z, s, rad=0.02, face=1):
    """
    Símbolo das fontes termais (♨) em relevo no plano z: a bacia aberta em cima e três fios de
    vapor ondulados subindo dela. `s` = largura da bacia; `face`: +1 olha para +z.
    """
    zc = z + face * rad * 0.4
    bowl = [Vector((cx + 0.5 * s * math.cos(math.radians(a)), cy - 0.22 * s + 0.3 * s * math.sin(math.radians(a)), zc))
            for a in range(150, 391, 30)]
    AD.rope(b, mat, bowl, rad, n=3, caps=True)
    for dx, top in ((-0.22, 0.5), (0.0, 0.62), (0.22, 0.5)):
        pts = []
        for k in range(6):
            t = k / 5
            y = cy - 0.12 * s + (top + 0.12) * s * t
            pts.append(Vector((cx + dx * s + 0.06 * s * math.sin(2 * math.pi * (1.3 * t + 0.1)), y, zc)))
        AD.rope(b, mat, pts, rad * 0.9, n=3, caps=True)


def noren_strip(b, x0, x1, y_top, y_bot, z, folds=2, amp=0.014):
    """Uma tira de noren com dobras suaves, vista de fora (o fundo cai mais ondulado)."""
    cols = folds * 2 + 1
    P, UV = [], []
    for y, k_amp in ((y_top, 0.7), ((y_top + y_bot) / 2, 1.0), (y_bot, 1.4)):
        row, uv = [], []
        for j in range(cols):
            x = x0 + (x1 - x0) * j / (cols - 1)
            row.append((x, y, z + amp * k_amp * math.cos(math.pi * j)))
            uv.append((x / T, y / T))
        P.append(row)
        UV.append(uv)
    mid = ((x0 + x1) / 2, (y_top + y_bot) / 2)
    AD.grid(b, S.CLOTH, P, UV, smooth=True, inside=(mid[0], mid[1], z - 1.0))  # o avesso fica contra a porta


LOG = 0.18        # altura de uma fiada de lenha (o diâmetro das toras)
LOG_R = LOG / 2   # raio de uma tora


def log_stack(b, x0, x1, y0, rows, z_front):
    """
    Lenha empilhada contra a parede dos fundos, com as pontas das toras para fora (-z): um bloco
    escuro atrás (o que aparece entre as toras e em cima) e as pontas sextavadas, desencontradas
    uma fiada da outra e saindo cada uma um tanto.
    """
    y1 = y0 + rows * LOG_R * 2
    b.box(S.WOOD, (x0, y0, z_front + 0.03), (x1, y1, -HZ), along='z', faces='xXzY')
    with b.details():
        for j in range(rows):
            yc = y0 + LOG_R + j * 2 * LOG_R
            off = (j % 2) * LOG_R
            n = int((x1 - x0 - off) / (2 * LOG_R))
            for i in range(n):
                xc = x0 + off + LOG_R + i * 2 * LOG_R
                rr = LOG_R * (0.86 + 0.14 * ((i * 7 + j * 3) % 5) / 4)
                rot = 0.4 * j + 0.7 * i
                hexa = [(xc + rr * math.cos(math.pi * k / 3 + rot), yc + rr * math.sin(math.pi * k / 3 + rot))
                        for k in range(6)]
                zo = z_front - 0.015 - 0.035 * ((i * 5 + j * 2) % 3) / 2
                front = [Vector((px, py, zo)) for px, py in hexa]
                b.quad(S.WOOD, front[:4], out=(0, 0, -1))
                b.quad(S.WOOD, [front[0], front[3], front[4], front[5]], out=(0, 0, -1))
                for k in range(6):
                    p, q = front[k], front[(k + 1) % 6]
                    if (p.y + q.y) / 2 < yc - rr * 0.45:
                        continue  # a face de baixo do toco ninguém vê (a pilha fica abaixo dos olhos)
                    b.quad(S.DARK, [p, q, Vector((q.x, q.y, z_front + 0.03)), Vector((p.x, p.y, z_front + 0.03))],
                           out=((p.x + q.x) / 2 - xc, (p.y + q.y) / 2 - yc, 0))


# =================== entrada ===================
def entrance(b):
    """Varão com os dois noren (♨ em branco), tabuleta com o ♨ de bronze e as duas lanternas."""
    # Varão redondo na frente da travessa das portas, preso por três ganchos nos pilares
    AD.rope(b, S.DARK, [(-K + 0.04, ROD_Y, ROD_Z), (K - 0.04, ROD_Y, ROD_Z)], 0.024, n=6, caps=True)
    with b.details():
        for x in (-K, 0.0, K):
            b.box(S.DARK, (x - 0.03, ROD_Y - 0.06, HZ + 0.07), (x + 0.03, ROD_Y - 0.02, ROD_Z + 0.04), along='z',
                  faces='xXyYZ')
            b.box(S.DARK, (x - 0.03, ROD_Y - 0.06, ROD_Z + 0.02), (x + 0.03, ROD_Y + 0.03, ROD_Z + 0.04), faces='xXyYZ')
            AD.lathe(b, S.BRONZE, x, ROD_Z, [(0.032, ROD_Y - 0.035), (0.032, ROD_Y + 0.035)], n=8)  # anel no varão
    # Noren: três tiras por porta, o ♨ na do meio
    y_top, y_bot = ROD_Y - 0.03, 1.38
    for sign in (-1, 1):
        for i in range(3):
            x0, x1 = sorted((sign * (0.17 + i * 0.5), sign * (0.17 + i * 0.5 + 0.475)))
            noren_strip(b, x0, x1, y_top, y_bot, ROD_Z - 0.01)
        with b.details():
            onsen_mark(b, S.PLASTER, sign * 0.9075, 1.84, ROD_Z + 0.022, 0.36, rad=0.019)

    # Tabuleta sobre a entrada, na frente do pilar do meio: tábua clara, moldura escura, o ♨ em laca
    # vermelha (a cor do símbolo nas placas) e os cravos de bronze
    sx, sy0, sy1, sz = 1.0, 2.55, 3.15, HZ + 0.1
    b.box(S.WOOD, (-sx + 0.06, sy0 + 0.06, sz - 0.1), (sx - 0.06, sy1 - 0.06, sz + 0.03), along='x', faces='Z')
    for lo, hi, along in (((-sx, sy0, sz - 0.1), (sx, sy0 + 0.06, sz + 0.07), 'x'),
                          ((-sx, sy1 - 0.06, sz - 0.1), (sx, sy1, sz + 0.07), 'x'),
                          ((-sx, sy0 + 0.06, sz - 0.1), (-sx + 0.06, sy1 - 0.06, sz + 0.07), 'y'),
                          ((sx - 0.06, sy0 + 0.06, sz - 0.1), (sx, sy1 - 0.06, sz + 0.07), 'y')):
        b.box(S.DARK, lo, hi, along=along, faces='xXyYZ')
    with b.details():
        onsen_mark(b, S.LACQUER, 0.0, (sy0 + sy1) / 2 - 0.02, sz + 0.03, 0.46, rad=0.026)
        for x in (-0.8, 0.8):
            for y in (sy0 + 0.14, sy1 - 0.14):
                b.box(S.BRONZE, (x - 0.025, y - 0.025, sz + 0.03), (x + 0.025, y + 0.025, sz + 0.045), faces='xXyYZ')
    # Lanternas de papel nos dois lados, penduradas em braços acima de 2,2 m
    for sign in (-1, 1):
        x = sign * 2.35
        arm_y, out = 3.12, 0.26
        b.box(S.DARK, (x - 0.025, arm_y, HZ), (x + 0.025, arm_y + 0.05, HZ + out), along='z', faces='xXyYZ')
        with b.details():
            b.beam(S.DARK, (x, arm_y - 0.25, HZ + 0.01), (x, arm_y, HZ + out - 0.04), 0.035, 0.035, ends=False)
            AD.paper_lantern(b, x, arm_y, HZ + out - 0.04, r=0.15, h=0.36, cord=0.12, n=8)


def build():
    b = Building('bathhouse')
    rect = (-HX, -HZ, HX, HZ)
    b.base((-HX - 0.2, -HZ - 0.2, HX + 0.2, HZ + 0.2), h=FOOT)
    # Capa de pedra lavrada na borda da base (só malha, rente à colisão)
    b.box(S.GRANITE, (-HX - 0.23, FOOT - 0.07, -HZ - 0.23), (HX + 0.23, FOOT + 0.01, HZ + 0.23), faces='xXzZY')
    bays = b.frame(rect, FOOT, PLATE, NX, NZ, rail=RAIL - FOOT, post_shape='chamfer')
    xs = [-HX + 2 * HX * i / NX for i in range(NX + 1)]
    zs = [-HZ + 2 * HZ * i / NZ for i in range(NZ + 1)]
    for x, z in [(x, z) for x in xs for z in (-HZ, HZ)] + [(x, z) for z in zs[1:-1] for x in (-HX, HX)]:
        AD.lathe(b, S.GRANITE, x, z, [(0.125, FOOT), (0.1, FOOT + 0.08)], n=6, caps='Y', smooth=False)  # pedra do pilar

    # ---------- paredes: rodapé de tábuas, reboco, janelas de ripas só no alto das laterais ----------
    for side in ('front', 'right', 'back', 'left'):
        for i, (a, c) in enumerate(bays[side]):
            bay = Bay(a, c)
            if side == 'front' and i in (1, 2):  # entrada: portas de correr até a travessa
                b.wall(a, c, FOOT, RAIL, 'shoji', panels=2)
                b.wall(a, c, RAIL, PLATE, S.PLASTER)
                continue
            b.wall(a, c, FOOT, SKIRT, S.WOOD)
            battens(b, bay, FOOT + S.BEAM, SKIRT - 0.04)
            if side in ('left', 'right'):
                slat_window(b, bay)
            else:
                b.wall(a, c, SKIRT, PLATE, S.PLASTER)
    belt(b, SKIRT - 0.04, SKIRT + 0.05, door_gap=True)
    belt(b, SILL - 0.06, SILL + 0.06)

    # ---------- entrada: degrau de pedra, noren, tabuleta e lanternas ----------
    b.box(S.GRANITE, (-1.6, 0, HZ + 0.2), (1.6, 0.13, HZ + 0.72), faces='xXZY', col=True)
    entrance(b)

    # ---------- banco baixo e tina pequena ao lado da entrada (direita), baldes sob o banco ----------
    bz = HZ + 0.3
    b.box(S.WOOD, (2.0, 0.34, bz), (3.0, 0.4, bz + 0.36), along='x', faces='xXzZY')
    for x in (2.1, 2.84):
        b.box(S.DARK, (x, 0, bz + 0.04), (x + 0.06, 0.34, bz + 0.32), faces='xXzZ')
    tub(b, 3.32, bz + 0.2, 0.26, 0, 0.44, hoops=(0.07, 0.3), n=12)
    with b.details():
        oke_down(b, 2.47, bz + 0.18, 0.0, r=0.13, h=0.14)
        oke_down(b, 2.5, bz + 0.17, 0.14, r=0.12, h=0.13)
    b.col_box((2.0, 0, bz - 0.06), (3.58, 0.42, bz + 0.46))

    # ---------- telhado principal: duas águas de telha, empenas de reboco ----------
    b.roof(rect, PLATE, S.ROOF_TILED, hip=0.0, detail=True, **MAIN)
    apex = main_y(0)
    for sign in (-1, 1):  # respiro da empena, emoldurado
        gb = Bay((sign * HX, -0.5), (sign * HX, 0.5))
        y0, y1 = PLATE + 0.45, PLATE + 1.1
        b.panel((sign * HX, -0.5), (sign * HX, 0.5), y0, y1, 'lattice')
        gb.box(b, S.DARK, -0.06, gb.L + 0.06, y1, y1 + 0.06, 0.0, 0.07, along='u')
        gb.box(b, S.DARK, -0.1, gb.L + 0.1, y0 - 0.06, y0, 0.0, 0.08, along='u')
        for ua, ub in ((-0.06, 0.0), (gb.L, gb.L + 0.06)):
            gb.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.07, bottom=False, top=False)

    # ---------- lanternim: telhadinho de ventilação sobre o meio da cumeeira ----------
    lp = apex + L_UP                 # topo das paredinhas
    yb = main_y(LZ) - 0.05           # elas descem até entrar nas águas do telhado
    for sign in (-1, 1):
        b.wall((-LX, sign * LZ), (LX, sign * LZ), yb, lp, S.DARK)
        b.panel((-LX + 0.1, sign * LZ), (LX - 0.1, sign * LZ), yb + 0.2, lp - 0.1, 'lattice', panels=4)
        b.wall((sign * LX, -LZ), (sign * LX, LZ), yb, lp, S.WOOD)
        for x in (-LX, -LX / 2, 0.0, LX / 2, LX):  # montantes e a travessa de cima
            b.box(S.DARK, (x - 0.05, yb, sign * LZ - 0.05), (x + 0.05, lp, sign * LZ + 0.05), faces='xXzZ')
        b.box(S.DARK, (-LX - 0.05, lp - 0.1, sign * LZ - 0.05), (LX + 0.05, lp, sign * LZ + 0.06), along='x',
              faces='xXyZz')
    b.roof((-LX, -LZ, LX, LZ), lp, S.ROOF_TILED, hip=0.0, overhang=0.3, verge=0.25, lift=0.0, sag=0.0,
           pitch=math.radians(26), thickness=0.12, ridge=(0.24, 0.16), gable_mat=S.WOOD, col=False, detail=True,
           rafters=False)
    b.col_box((-LX - 0.1, apex - 0.7, -LZ - 0.15), (LX + 0.1, lp + 0.3, LZ + 0.15))

    # ---------- fundos: telheiro de tábuas sobre a fornalha ----------
    x0, x1 = SX0 - SHED_SIDE, SX1 + SHED_SIDE
    run = SHED_D + SHED_EAVE
    shed = lean_to(b, S.ROOF_BOARD, x0, x1, SHED_TOP, run, pitch=SHED_PITCH)
    zp = -HZ - SHED_D                                   # linha dos pilares
    under = shed['plate_y']                             # forro do telheiro sobre os pilares
    for x in (SX0, SX1):
        b.post(x, zp, 0, under - 0.12, shape='chamfer')
        AD.stone_base(b, x, zp, 0.0, 0.12, 0.15, 0.11, n=8)
        b.beam(S.DARK, (x, SHED_TOP - shed['th'] - 0.06, -HZ), (x, under - 0.06, zp), 0.1, 0.12, ends=False)
    b.box(S.DARK, (x0 + 0.1, under - 0.14, zp - 0.07), (x1 - 0.1, under, zp + 0.07), along='x', faces='xXyzZ')
    b.box(S.DARK, (x0, SHED_TOP - 0.24, -HZ - 0.06), (x1, SHED_TOP + 0.07, -HZ), along='x', faces='xXyYz')  # régua na parede
    for i in range(5):  # ripas que seguram as tábuas
        x = x0 + 0.12 + (x1 - x0 - 0.24) * i / 4
        b.beam(S.DARK, (x, SHED_TOP + 0.02, -HZ - 0.06), (x, shed['eave_y'] + 0.02, -HZ - run), 0.09, 0.06, bottom=False)

    # Fornalha: bloco de pedra com a boca de fogo virada para fora e o caldeirão em cima
    fx0, fx1, fz, fh = -2.45, -1.15, -HZ - 1.0, 0.95
    mx0, mx1, my0, my1, md = -2.08, -1.52, 0.1, 0.56, 0.4   # boca: largura, altura e fundo
    b.box(S.STONE, (fx0, 0, fz), (fx1, fh, -HZ), faces='xXY')
    for pts in ([(fx0, 0, fz), (mx0, 0, fz), (mx0, fh, fz), (fx0, fh, fz)],
                [(mx1, 0, fz), (fx1, 0, fz), (fx1, fh, fz), (mx1, fh, fz)],
                [(mx0, my1, fz), (mx1, my1, fz), (mx1, fh, fz), (mx0, fh, fz)],
                [(mx0, 0, fz), (mx1, 0, fz), (mx1, my0, fz), (mx0, my0, fz)]):
        b.quad(S.STONE, pts, out=(0, 0, -1))
    zi = fz + md  # o vão, visto por dentro (faces viradas para o meio da boca)
    for pts, out in (([(mx0, my0, fz), (mx0, my0, zi), (mx0, my1, zi), (mx0, my1, fz)], (1, 0, 0)),
                     ([(mx1, my0, fz), (mx1, my0, zi), (mx1, my1, zi), (mx1, my1, fz)], (-1, 0, 0)),
                     ([(mx0, my1, fz), (mx1, my1, fz), (mx1, my1, zi), (mx0, my1, zi)], (0, -1, 0)),
                     ([(mx0, my0, fz), (mx1, my0, fz), (mx1, my0, zi), (mx0, my0, zi)], (0, 1, 0)),
                     ([(mx0, my0, zi), (mx1, my0, zi), (mx1, my1, zi), (mx0, my1, zi)], (0, 0, -1))):
        b.quad(S.DARK, pts, out=out)
    b.box(S.GRANITE, (mx0 - 0.12, my1, fz - 0.06), (mx1 + 0.12, my1 + 0.16, fz), faces='xXyYz')  # verga
    b.box(S.GRANITE, (fx0 - 0.04, fh - 0.08, fz - 0.04), (fx1 + 0.04, fh, -HZ), faces='xXzY')    # capa da fornalha
    with b.details():
        for dx, tilt in ((-0.1, 0.05), (0.12, -0.04)):  # lenha na boca
            xm = (mx0 + mx1) / 2 + dx
            AD.rope(b, S.WOOD, [(xm + tilt, my0 + 0.05, fz + 0.25), (xm - tilt, my0 + 0.05, fz - 0.3)], 0.05, n=6, caps=True)
    cx, cz = (fx0 + fx1) / 2, -HZ - 0.52
    # Caldeirão de bronze com a aba larga, a tampa de tábuas e a travessa da tampa
    AD.lathe(b, S.BRONZE, cx, cz, [(0.36, fh - 0.02), (0.42, fh + 0.1), (0.47, fh + 0.12), (0.47, fh + 0.15),
                                   (0.41, fh + 0.16)], n=12, sharp=(2, 3))
    AD.lathe(b, S.WOOD, cx, cz, [(0.41, fh + 0.14), (0.4, fh + 0.2)], n=12, caps='Y')
    b.box(S.DARK, (cx - 0.3, fh + 0.2, cz - 0.04), (cx + 0.3, fh + 0.25, cz + 0.04), along='x', faces='xXzZY')

    # Tina grande com aros (tampa de tábua), baldes emborcados empilhados, balde com alça e uma acha
    tub(b, -0.2, -HZ - 0.72, 0.5, 0, 1.0, hoops=(0.12, 0.5, 0.84), n=14, flare=0.92, lid=True)
    b.box(S.DARK, (-0.6, 1.0, -HZ - 0.77), (0.2, 1.04, -HZ - 0.67), along='x', faces='xXzZY')  # travessa da tampa
    b.col_box((fx0, 0, -HZ - 1.2), (0.3, 0.97, -HZ))
    with b.details():
        for z in (-HZ - 0.3, -HZ - 0.62):
            oke_down(b, -0.93, z, 0.0, ring=False)
        oke_down(b, -0.93, -HZ - 0.46, 0.16, r=0.13)
    tub(b, 0.62, -HZ - 1.32, 0.17, 0, 0.3, hoops=(0.05, 0.2), n=10)
    with b.details():
        for dx in (-0.14, 0.14):  # as duas aduelas altas e a alça do balde
            b.box(S.WOOD, (0.62 + dx - 0.025, 0.3, -HZ - 1.35), (0.62 + dx + 0.025, 0.44, -HZ - 1.29), faces='xXzZY')
        b.beam(S.DARK, (0.45, 0.43, -HZ - 1.32), (0.79, 0.43, -HZ - 1.32), 0.04, 0.04)
        AD.rope(b, S.WOOD, [(-1.35, 0.05, fz - 0.55), (-0.85, 0.05, fz - 0.4)], 0.05, n=6, caps=True)

    # Lenha empilhada contra a parede, ao lado do telheiro, entre duas estacas
    wx0, wx1, wz = 1.45, 3.35, -HZ - 0.62
    log_stack(b, wx0, wx1, 0.0, 4, wz)
    log_stack(b, wx0 + 0.15, wx1 - 0.3, 4 * LOG, 2, wz + 0.1)
    for x in (wx0 - 0.05, wx1 + 0.05):
        b.post(x, wz + 0.12, 0, 1.25, size=0.08, col=False, shape='round')
    b.col_box((wx0 - 0.09, 0, wz), (wx1 + 0.09, 6 * LOG - 0.03, -HZ))
    return b


CLOSE = [
    ('entrance', dict(az=20, el=6, center=(0.0, 2.2, HZ), size=5.0)),
    ('back', dict(az=200, el=14, center=(-0.6, 1.2, -HZ - 1.0), size=5.6)),
    ('side', dict(az=70, el=8, center=(HX, 3.9, 0.0), size=4.6)),
]
finish(build(), budget=8000, closeups=CLOSE)
