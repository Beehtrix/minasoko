"""
Casa de fazenda (minka): estrutura de madeira escura, paredes de barro com saia de tábuas, shoji na
frente com varanda (engawa), entrada de chão batido com porta de tábuas e telhado alto de palha em
irimoya, com respiro de fumaça nas empenas.

Kit 2 (detalhado): pilares chanfrados sobre pedras de apoio, saia de tábuas com mata-juntas e
travessa de arremate, janelas de ripas (renji-mado) modeladas com moldura e peitoril, portas de
correr de tábua (a da entrada com a portinhola kuguri-do) no trilho e com puxador, shoji em duas
folhas desencontradas, varanda com as pontas das vigas aparentes e pedras sob os apoios, telhado de
palha com rolos no beiral, nas beiradas e nos espigões, cumeeira em sela de palha amarrada com as
varas cruzadas (karasu-odori) e a vara de cima, empenas de tábua com mata-juntas e o respiro de
ripas, e as coisas de casa encostadas nas paredes: lenha empilhada, barril e cesto na porta dos
fundos, tamancos na entrada, chapéu e capa de palha pendurados na parede do lado.
A colisão é a da versão anterior (só a malha visível mudou), mais a cumeeira: sela de palha como piso
e as varas em X como cerca que se pula.

Rodar:  blender -b -P tools/blender/build-house-minka.py   (ou: npm run assets:build -- house-minka)
Gera:   assets-src/house-minka.blend, frontend/public/assets/models/house-minka.glb,
        docs/previews/house-minka.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish, spaced  # noqa: E402

K = S.KEN
NX, NZ = 5, 3                      # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2    # meia largura e meia profundidade das paredes
FOOT = 0.2                         # altura da base de pedra
PLATE = 3.05                       # topo das paredes: alto para o beiral grosso de palha deixar passar
RAIL = 2.2                         # travessa acima das portas
SKIRT = 1.0                        # topo da saia de tábuas
POST = 0.2                         # pilar chanfrado (só visual: a colisão do corpo é o bloco do retângulo)
HIP = 0.55                         # irimoya: fração da subida com quatro águas
DECK_Z = Z1 + 0.95                 # borda da varanda
UP = Vector((0, 1, 0))
T = S.TILE_M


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


def skirt(b, bay, top=SKIRT, cap=True):
    """Saia de tábuas: mata-juntas de pé e a travessa de arremate em cima (o reboco/barro começa aí)."""
    with b.details():
        n = max(2, round(bay.L / 0.46))
        for k in range(1, n):
            u = bay.L * k / n
            bay.box(b, S.DARK, u - 0.025, u + 0.025, FOOT + S.BEAM, top - 0.03, 0.0, 0.03, bottom=False, top=False)
    if cap:
        bay.box(b, S.DARK, 0.0, bay.L, top - 0.04, top + 0.04, 0.0, 0.055, along='u')


def renji_window(b, bay, y0, y1, width=1.0, bars=7):
    """Janela de ripas (renji-mado): fundo escuro, moldura em relevo, ripas de pé e peitoril."""
    u0, u1 = (bay.L - width) / 2, (bay.L + width) / 2
    fw = 0.07
    bay.quad(b, S.DARK, u0, u1, y0, y1, 0.008)
    bay.box(b, S.DARK, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.07, along='u')           # verga
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.06, y0, 0.0, 0.1, along='u')   # peitoril
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):                                          # ombreiras
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.07, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + width * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - 0.022, u + 0.022, y0, y1, 0.01, 0.045, bottom=False, top=False)
        bay.box(b, S.DARK, u0, u1, (y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, 0.01, 0.05, along='u')


def plank_door(b, bay, wicket=False):
    """
    Porta de correr de tábuas (itado) em duas folhas desencontradas, no trilho de baixo, com as
    travessas e o puxador; a da entrada tem a portinhola (kuguri-do) na folha da frente.
    """
    L = bay.L
    y0, y1 = FOOT + S.BEAM, RAIL - S.BEAM / 2
    bay.quad(b, S.DARK, 0.0, L, FOOT, RAIL, 0.004)                         # vão escuro atrás das folhas
    bay.box(b, S.DARK, 0.0, L, y0, y0 + 0.035, 0.0, 0.13, along='u')        # trilho (shikii)
    mid = L / 2
    for k, (ua, ub, d) in enumerate(((0.06, mid + 0.05, 0.02), (mid - 0.05, L - 0.06, 0.065))):
        ya = y0 + 0.035
        bay.box(b, S.WOOD, ua, ub, ya, y1, d, d + 0.035, bottom=False)       # tábuas
        dd = d + 0.035
        with b.details():
            for u in (ua, ub - 0.065):                                         # montantes
                bay.box(b, S.DARK, u, u + 0.065, ya, y1, dd, dd + 0.02, bottom=False, top=False)
            for yy in (ya, ya + (y1 - ya) * 0.36, ya + (y1 - ya) * 0.7, y1 - 0.07):   # travessas
                bay.box(b, S.DARK, ua + 0.065, ub - 0.065, yy, yy + 0.07, dd, dd + 0.02, along='u')
            if k == 1:
                hu = ua + 0.1                                                  # puxador de ferro
                bay.box(b, S.BRONZE, hu - 0.025, hu + 0.025, 1.0, 1.16, dd + 0.02, dd + 0.035)
                if wicket:                                                     # portinhola, com a sua borda
                    w0, w1, wy = ua + 0.2, ub - 0.16, ya + (y1 - ya) * 0.36 + 0.07
                    top = wy + 0.95
                    for a_, b_ in ((w0, w0 + 0.04), (w1 - 0.04, w1)):
                        bay.box(b, S.DARK, a_, b_, wy, top, dd, dd + 0.025, bottom=False, top=False)
                    bay.box(b, S.DARK, w0, w1, top, top + 0.04, dd, dd + 0.025, along='u')
                    bay.box(b, S.BRONZE, w1 - 0.12, w1 - 0.08, wy + 0.45, wy + 0.53, dd, dd + 0.04)


def shoji_bay(b, bay):
    """Shoji em duas folhas desencontradas, com o trilho rente ao piso da varanda."""
    m = bay.L / 2
    a3, c3 = bay.p(0.0, 0), bay.p(bay.L, 0)
    mid0, mid1 = bay.p(m + 0.03, 0), bay.p(m - 0.03, 0)
    b.wall((a3.x, a3.z), (mid0.x, mid0.z), FOOT, RAIL, 'shoji')
    b.wall((mid1.x, mid1.z), (c3.x, c3.z), FOOT, RAIL, 'shoji', offset=0.035)
    with b.details():
        bay.box(b, S.DARK, m - 0.03, m + 0.03, S.FLOOR_H, RAIL - S.BEAM / 2, 0.035, 0.05, bottom=False, top=False)
    bay.box(b, S.DARK, 0.0, bay.L, S.FLOOR_H, S.FLOOR_H + 0.035, 0.0, 0.06, along='u')


def earth_bay(b, bay, window=False):
    """Vão fechado: saia de tábuas, barro e uma faixa de reboco em cima."""
    a, c = (bay.o.x, bay.o.z), (bay.p(bay.L, 0).x, bay.p(bay.L, 0).z)
    b.wall(a, c, FOOT, SKIRT, S.WOOD)
    b.wall(a, c, SKIRT, RAIL, S.EARTH)
    b.wall(a, c, RAIL, PLATE, S.PLASTER)
    skirt(b, bay)
    if window:
        renji_window(b, bay, SKIRT + 0.28, RAIL - 0.2)


def ends(bay):
    return (bay.o.x, bay.o.z), (bay.p(bay.L, 0).x, bay.p(bay.L, 0).z)


# =================== telhado ===================
def thatch_y(t):
    """Altura do topo do telhado de palha na fração t da subida (a mesma conta de Building.roof)."""
    o = S.ROOF_THATCH
    ez = Z1 + o['overhang']
    rise = math.tan(o['pitch']) * ez
    tw = o['overhang'] / ez

    def prof(t_):
        return rise * ((1 - o['sag']) * t_ + o['sag'] * t_ * t_)
    return PLATE + o['thickness'] - prof(tw) + prof(t)


def ridge(b, roof):
    """
    Cumeeira: sela de palha amarrada em cima da caixa da cumeeira, descendo até as águas dos dois
    lados, com as varas cruzadas em X (karasu-odori) apoiadas nos ombros da sela e a vara comprida
    deitada nos cruzamentos.
    """
    o = S.ROOF_THATCH
    ez = Z1 + o['overhang']
    y1 = thatch_y(1.0)                            # topo da palha; a caixa da cumeeira vai até y1 + 0,3
    half = roof['half'][0] - ez * HIP + 0.16      # passa um pouco da caixa da cumeeira
    prof = [(-0.62, -0.54), (-0.5, -0.12), (-0.42, 0.26), (-0.25, 0.4), (-0.1, 0.44), (0.0, 0.45)]
    prof = prof + [(-z, y) for z, y in reversed(prof[:-1])]
    P = [[Vector((x, y1 + y, z)) for z, y in prof] for x in (-half, half)]
    run, acc = [0.0], 0.0
    for (za, ya), (zb, yb) in zip(prof, prof[1:]):
        acc += math.hypot(zb - za, yb - ya)
        run.append(acc)
    UV = [[(x / T, s / T) for s in run] for x in (-half, half)]
    AD.grid(b, S.THATCH, P, UV, smooth=True, inside=(0, y1 - 1.0, 0))
    for sx in (1, -1):                            # tampas das pontas
        pts = [Vector((sx * half, y1 + y, z)) for z, y in prof]
        b.quad(S.THATCH, pts, out=(sx, 0, 0))
    cross = y1 + 0.85
    with b.details():
        n = 7
        for i in range(n):
            x = -half + 0.4 + (2 * half - 0.8) * i / (n - 1)
            for s in (1, -1):
                foot = Vector((x, y1 + 0.05, s * 0.5))
                mid = Vector((x, cross, 0.0))
                tip = mid + (mid - foot).normalized() * 0.55
                AD.rope(b, S.DARK, [foot, tip], 0.055, n=5, caps=True)
        AD.rope(b, S.DARK, [(-half - 0.3, cross + 0.12, 0), (half + 0.3, cross + 0.12, 0)], 0.075, n=6, caps=True)
    # Colisão: a sela é piso (os pés ficam em cima da palha, não 0,45 m dentro dela) e as varas em X
    # com a vara de cima viram uma cerca fina ao longo da cumeeira, 0,6 m acima da sela (mais que o
    # degrau que ela sobe sozinha): para passar para a outra água, ela pula por cima.
    b.col_extrude([(z, y1 + y) for z, y in prof], -half, half)
    b.col_box((-half - 0.3, y1 + 0.3, -0.1), (half + 0.3, cross + 0.12 + 0.075, 0.1))


def gable(b, roof):
    """
    Empenas (a parte de tábua do irimoya): base de madeira, mata-juntas, respiro de fumaça de ripas
    com moldura.
    """
    o = S.ROOF_THATCH
    ez = Z1 + o['overhang']
    xg = roof['half'][0] - ez * HIP - o.get('gable_inset', 0.4)
    y_low = thatch_y(HIP) - 0.03
    hz_low = ez * (1 - HIP)
    # Respiro entre a viga da base e a beirada (a moldura fica ~15 cm abaixo da palha que passa por cima)
    y1 = thatch_y(1.0)
    v0, v1, hw = y1 - 1.22, y1 - 0.7, 0.45

    def y_at(z):  # topo da empena a |z| do meio
        t = 1 - abs(z) / ez
        return thatch_y(t) - 0.06

    for sx in (1, -1):
        x = sx * xg
        # viga da base da empena
        b.box(S.DARK, (x - 0.08 * sx, y_low - 0.02, -hz_low + 0.1), (x + 0.06 * sx, y_low + 0.12, hz_low - 0.1),
              along='z', faces='xXYzZ')
        # respiro: fundo escuro, moldura e ripas
        d = Vector((sx, 0, 0))
        b.quad(S.DARK, [(x + sx * 0.006, v0, -hw), (x + sx * 0.006, v0, hw), (x + sx * 0.006, v1, hw),
                        (x + sx * 0.006, v1, -hw)], out=d)
        fw = 0.08
        for (za, zb, ya, yb) in ((-hw - fw, hw + fw, v1, v1 + fw), (-hw - fw, hw + fw, v0 - fw, v0),
                                 (-hw - fw, -hw, v0, v1), (hw, hw + fw, v0, v1)):
            b.box(S.DARK, (x, ya, za), (x + sx * 0.07, yb, zb), along='z' if yb - ya < 0.1 else 'y',
                  faces='XYyzZ' if sx > 0 else 'xYyzZ')
        with b.details():
            for k in range(6):
                z = -hw + 2 * hw * (k + 0.5) / 6
                b.box(S.WOOD, (x + sx * 0.01, v0, z - 0.025), (x + sx * 0.05, v1, z + 0.025), faces='XzZ' if sx > 0 else 'xzZ')
            # mata-juntas das tábuas da empena, de fora do respiro até a beirada
            for z in (-1.15, -0.85, 0.85, 1.15):
                top = y_at(z + math.copysign(0.03, z))
                if top - y_low < 0.25:
                    continue
                b.box(S.DARK, (x, y_low + 0.12, z - 0.025), (x + sx * 0.03, top, z + 0.025),
                      faces='XzZ' if sx > 0 else 'xzZ')


# =================== coisas de casa ===================
def log_end(b, x_out, x_in, yc, zc, hexa):
    """Ponta de tora saindo para -x: tampa sextavada e os lados (o fundo fica na pilha)."""
    front = [Vector((x_out, yc + v, zc + u)) for u, v in hexa]
    b.quad(S.WOOD, front[:4], out=(-1, 0, 0))
    b.quad(S.WOOD, [front[0], front[3], front[4], front[5]], out=(-1, 0, 0))
    for k in range(6):
        p, q = front[k], front[(k + 1) % 6]
        mid = (p + q) / 2
        b.quad(S.DARK, [p, q, Vector((x_in, q.y, q.z)), Vector((x_in, p.y, p.z))],
               out=(0, mid.y - yc, mid.z - zc))


def firewood(b, z0, z1, y0, y1):
    """Lenha empilhada contra a parede da esquerda (pontas das toras para fora), com a tábua por cima."""
    x = -X1
    depth = 0.3
    b.box(S.DARK, (x - depth, y0, z0), (x, y1, z1), along='z', faces='xzZ')      # fundo, entre as toras
    with b.details():
        r = 0.09
        rows = int((y1 - y0) / (r * 1.75))
        for j in range(rows):
            yc = y0 + r + j * (y1 - y0 - 2 * r) / max(1, rows - 1)
            off = (j % 2) * r
            nz = int((z1 - z0 - 2 * r - off) / (2 * r)) + 1
            for i in range(nz):
                zc = z0 + r + off + i * (z1 - z0 - 2 * r - off) / max(1, nz - 1)
                rr = r * (0.85 + 0.15 * ((i * 7 + j * 3) % 5) / 4)
                hexa = [(rr * math.cos(math.pi * k / 3 + 0.3 * j), rr * math.sin(math.pi * k / 3 + 0.3 * j))
                        for k in range(6)]
                stick = 0.015 + 0.025 * ((i * 5 + j * 2) % 3) / 2
                log_end(b, x - depth - stick, x - depth + 0.02, yc, zc, hexa)
        # tábua de cobrir, com duas pedras em cima, e as estacas das pontas
        b.box(S.WOOD, (x - depth - 0.06, y1, z0 - 0.08), (x, y1 + 0.03, z1 + 0.08), along='z', faces='xzZY')
        for z in (z0 + 0.3, z1 - 0.3):
            AD.lathe(b, S.STONE, x - 0.16, z, [(0.09, y1 + 0.03), (0.1, y1 + 0.07), (0.0, y1 + 0.12)], n=6)
        for z in (z0 - 0.04, z1 + 0.04):
            b.box(S.DARK, (x - depth, y0, z - 0.03), (x - depth + 0.06, y1, z + 0.03), faces='xzZ')


def back_corner(b):
    """Barril com aros e cesto de vime ao lado da porta dos fundos, encostados na parede."""
    z = -Z1 - 0.19
    with b.details():
        for xc, r, h in ((2.05, 0.17, 0.52),):
            prof = [(r * 0.86, FOOT), (r, FOOT + h * 0.5), (r * 0.86, FOOT + h)]
            AD.lathe(b, S.WOOD, xc, z, prof, n=10, caps='Y')
            for f in (0.18, 0.82):
                yy = FOOT + h * f
                rr = r * (0.86 + 0.14 * math.sin(math.pi * f)) + 0.008
                AD.lathe(b, S.BAMBOO, xc, z, [(rr, yy - 0.025), (rr, yy + 0.025)], n=10)
            b.box(S.WOOD, (xc - r * 0.9, FOOT + h, z - 0.06), (xc + r * 0.9, FOOT + h + 0.03, z + 0.06), faces='xXzZY')
        xc = 2.47
        AD.lathe(b, S.BAMBOO, xc, -Z1 - 0.15, [(0.1, FOOT), (0.15, FOOT + 0.1), (0.16, FOOT + 0.26), (0.17, FOOT + 0.29),
                                               (0.14, FOOT + 0.29)], n=8, caps='y', sharp=(3,))


def geta(b, x, z, yaw):
    """Um par de tamancos (geta) no chão."""
    cs, sn = math.cos(yaw), math.sin(yaw)

    def P(u, y, v):  # u de lado, v para a frente do pé
        return (x + u * cs + v * sn, y, z - u * sn + v * cs)

    for side in (-0.065, 0.065):
        y = FOOT
        # dentes e sola como caixas giradas: usa beam (orientada), que aceita qualquer direção
        for v in (-0.06, 0.06):
            b.beam(S.DARK, P(side - 0.04, y + 0.02, v), P(side + 0.04, y + 0.02, v), 0.02, 0.04, bottom=False)
        b.beam(S.WOOD, P(side, y + 0.05, -0.11), P(side, y + 0.05, 0.11), 0.085, 0.02, bottom=False)
        AD.rope(b, S.CLOTH, [P(side - 0.03, y + 0.06, -0.03), P(side, y + 0.08, 0.06), P(side + 0.03, y + 0.06, -0.03)],
                0.008, n=3)


def hung_on_wall(b, bay, u, y):
    """
    Chapéu de palha (sugegasa) e capa de palha (mino) pendurados em cavilhas na parede, a poucos
    centímetros dela (fora do alcance da cápsula da Nagi).
    """
    with b.details():
        n = 10
        c = bay.p(u, y, 0.0)

        def ring(r, d):
            return [bay.p(u + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), d)
                    for k in range(n)]

        rim, mid, apex = ring(0.25, 0.02), ring(0.13, 0.1), bay.p(u, y, 0.15)
        for k in range(n):
            j = (k + 1) % n
            radial = (rim[k] + rim[j]) / 2 - c
            radial -= bay.n * radial.dot(bay.n)
            b.quad(S.THATCH, [rim[k], rim[j], mid[j], mid[k]], out=bay.n * 0.6 + radial.normalized())
            b.quad(S.THATCH, [mid[k], mid[j], apex], out=bay.n + radial.normalized() * 0.4)
        bay.box(b, S.DARK, u - 0.02, u + 0.02, y + 0.03, y + 0.07, 0.0, 0.17)              # cavilha do chapéu
        # capa: três camadas de palha, mais largas embaixo, cada uma com a franja recortada
        u2 = u + 0.6 if u + 0.6 < bay.L - 0.3 else u - 0.6
        for k, (w, ya, yb) in enumerate(((0.15, y + 0.2, y - 0.2), (0.23, y - 0.1, y - 0.52), (0.3, y - 0.42, y - 0.86))):
            d0, d1 = 0.015 + 0.03 * k, 0.05 + 0.03 * k
            pts = [bay.p(u2 - w * 0.7, ya, d0), bay.p(u2 + w * 0.7, ya, d0), bay.p(u2 + w, yb, d1),
                   bay.p(u2 - w, yb, d1)]
            b.quad(S.THATCH, pts, out=bay.n)
            b.quad(S.THATCH, [pts[3], pts[2], bay.p(u2 + w, yb, 0.0), bay.p(u2 - w, yb, 0.0)], out=-UP)
            teeth = 6
            for t in range(teeth):
                ua = u2 - w + 2 * w * t / teeth
                ub = u2 - w + 2 * w * (t + 1) / teeth
                b.quad(S.THATCH, [bay.p(ua, yb, d1), bay.p(ub, yb, d1), bay.p((ua + ub) / 2, yb - 0.07, d1 + 0.005)],
                       out=bay.n)
        bay.box(b, S.DARK, u2 - 0.02, u2 + 0.02, y + 0.22, y + 0.26, 0.0, 0.06)            # cavilha da capa


# =================== a casa ===================
def build():
    b = Building('house-minka')
    rect = (-X1, -Z1, X1, Z1)
    b.base((-X1 - 0.2, -Z1 - 0.2, X1 + 0.2, Z1 + 0.2), h=FOOT)
    bays = b.frame(rect, FOOT, PLATE, NX, NZ, rail=RAIL - FOOT, post=POST, post_shape='chamfer')
    # Pedras de apoio sob os pilares (soseki), rentes à base
    xs = [-X1 + 2 * X1 * i / NX for i in range(NX + 1)]
    zs = [-Z1 + 2 * Z1 * i / NZ for i in range(NZ + 1)]
    ring = [(x, z) for x in xs for z in (-Z1, Z1)] + [(x, z) for z in zs[1:-1] for x in (-X1, X1)]
    with b.details():
        for x, z in ring:
            AD.stone_base(b, x, z, FOOT - 0.01, FOOT + 0.09, POST * 0.8, POST * 0.62, n=6)

    # Frente: entrada de chão batido à esquerda, uma janela e três vãos de shoji para a varanda
    front = [Bay(a, c) for a, c in bays['front']]
    plank_door(b, front[0], wicket=True)
    b.wall(*ends(front[0]), RAIL, PLATE, S.PLASTER)
    earth_bay(b, front[1], window=True)
    for bay in front[2:]:
        shoji_bay(b, bay)
        b.wall(*ends(bay), RAIL, PLATE, S.PLASTER)
    for i, (a, c) in enumerate(bays['right']):
        earth_bay(b, Bay(a, c), window=(i == 1))
    for i, (a, c) in enumerate(bays['back']):
        bay = Bay(a, c)
        if i == 3:
            plank_door(b, bay)
            b.wall(a, c, RAIL, PLATE, S.PLASTER)
        else:
            earth_bay(b, bay, window=(i == 1))
    for a, c in bays['left']:
        bay = Bay(a, c)
        b.wall(a, c, FOOT, RAIL, S.WOOD)
        b.wall(a, c, RAIL, PLATE, S.PLASTER)
        skirt(b, bay, top=RAIL - S.BEAM / 2, cap=False)

    # Varanda na frente dos shoji, com um degrau de pedra (steps dá a rampa de colisão)
    vx0 = bays['front'][2][0][0]
    b.deck((vx0, Z1, X1 + 0.15, DECK_Z), along='x')
    b.steps(((vx0 + X1) / 2, S.FLOOR_H, DECK_Z), '+z', 1.3, run=0.42, mat=S.STONE)
    # Tábua de borda da varanda e as pontas das vigas aparentes; pedras sob os apoios
    deck_x1 = X1 + 0.15
    b.box(S.DARK, (vx0, S.FLOOR_H - 0.1, DECK_Z), (deck_x1 + 0.02, S.FLOOR_H - 0.005, DECK_Z + 0.03), along='x',
          faces='xXZY')
    with b.details():
        for x in spaced(vx0 + 0.12, deck_x1 - 0.12, K / 2):
            b.box(S.DARK, (x - 0.045, S.FLOOR_H - 0.2, Z1 + 0.2), (x + 0.045, S.FLOOR_H - 0.1, DECK_Z + 0.08),
                  along='z', faces='xXyZ')
        for x in spaced(vx0 + 0.12, deck_x1 - 0.12, K):
            AD.stone_base(b, x, DECK_Z - 0.12, 0.0, 0.08, 0.13, 0.1, n=6)
    # Soleira de pedra na porta de entrada
    dx0, dx1 = bays['front'][0][0][0], bays['front'][0][1][0]
    b.box(S.STONE, (dx0 + 0.15, 0, Z1), (dx1 - 0.15, 0.12, Z1 + 0.5), faces='xXzZY')

    # Telhado de palha em irimoya, com empena de tábuas e respiro
    roof = b.roof(rect, PLATE, S.ROOF_THATCH, hip=HIP, gable_mat=S.WOOD, detail=True)
    gable(b, roof)
    ridge(b, roof)

    # Coisas de casa encostadas nas paredes, sem sair mais que a cápsula da Nagi
    firewood(b, -1.5, 0.3, FOOT, 1.1)
    back_corner(b)
    with b.details():
        geta(b, dx0 + 0.25, Z1 + 0.16, 0.0)
        geta(b, dx0 + 0.5, Z1 + 0.15, 0.25)
    hung_on_wall(b, Bay(*bays['right'][0]), 0.5, 1.85)
    return b


CLOSE = [
    ('entrance', dict(az=20, el=8, center=(-2.6, 1.4, Z1), size=4.2)),
    ('ridge', dict(az=35, el=14, center=(2.4, 6.2, 0.0), size=5.0)),
    ('side', dict(az=75, el=8, center=(X1, 1.5, 1.6), size=3.6)),
    ('back', dict(az=200, el=10, center=(2.0, 1.2, -Z1), size=4.0)),
    ('engawa', dict(az=-30, el=10, center=(2.0, 1.2, Z1 + 0.5), size=4.0)),
]
finish(build(), budget=8000, closeups=CLOSE)
