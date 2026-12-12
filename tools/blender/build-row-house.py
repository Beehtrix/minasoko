"""
Casa geminada de aluguel (nagaya): a moradia da gente simples do pouso. Um casarão comprido e baixo
de 6 x 2 vãos, dividido em três moradas iguais de 2 vãos; cada uma tem a sua porta de correr e a sua
janela de ripas, e as divisas são marcadas por pilares mais grossos. Paredes de barro com rodapé de
tábuas, madeiramento escuro, soleira de pedra baixa e telhado de tábuas em duas águas, com varas de
bambu e fileiras de pedras segurando as tábuas. O beiral da frente é mais comprido (1,1 m) e faz de
alpendre: a cumeeira fica um pouco à frente do meio.

Kit 2 (detalhado): pilares chanfrados sobre pedras de apoio, os das divisas mais grossos e com a
plaquinha do morador; portas de correr de duas folhas no trilho (tábuas com travessas e puxador de
ferro na do meio, meio-shoji com rodapé de tábua nas das pontas, a da direita entreaberta com a
cortina noren); janelas de ripas (renji) com moldura, peitoril e as ripas modeladas; rodapé de
tábuas com mata-juntas; ripas e caibros do telhado de tábua (roof detail), varas de bambu redondas;
canaleta de pedra no pé do beiral da frente, com uma laje de passagem em cada porta. Coisas de vida
diferentes em cada morada: tamancos na pedra de pisar e chapéu e capa de palha na parede da ponta
(morada 1), sino de vento pendurado no alpendre e amuletos de papel sobre a porta (morada 2), vasos
com folhagem, barril de chuva com aros e a noren (morada 3). Na ponta direita, o varal de bambu com
panos índigo; na ponta esquerda, nos fundos, o puxadinho de tábuas (despensa/latrina comum).

Jogo: a Nagi não entra. Do chão ela se pendura no beiral da frente (ou no de trás) e sobe no
telhado; ou se pendura na aba do puxadinho, sobe nele e dali pula para a água de trás do telhado
principal. A tralha fica encostada na parede (até 0,6 m dela) e não fecha a passagem da frente; o
que pende do alpendre fica acima de 2,2 m e o que pende das paredes sai no máximo ~0,12 m delas.
A colisão é a mesma da versão anterior (10 sólidos).

Rodar:  blender -b -P tools/blender/build-row-house.py   (ou: npm run assets:build -- row-house)
Gera:   assets-src/row-house.blend, frontend/public/assets/models/row-house.glb,
        docs/previews/row-house.png
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
UP = Vector((0, 1, 0))
NX, NZ = 6, 2                       # vãos de frente e de fundo
X1, Z1 = NX * K / 2, NZ * K / 2     # meia largura e meia profundidade das paredes
FOOT = 0.12                         # soleira de pedra baixa
PLATE = 2.7                         # topo das paredes: a aba de colisão do beiral fica a ~2,74 m
RAIL = 2.05                         # travessa acima das portas
SKIRT = 0.8                         # topo do rodapé de tábuas
POST = 0.17                         # pilar chanfrado (só visual: a colisão do corpo é o bloco do retângulo)
PORCH = 0.5                         # quanto o beiral da frente é mais comprido que o de trás
ROOF = dict(S.ROOF_BOARD, overhang=0.6, verge=0.4)
ROOF_RECT = (-X1, -Z1, X1, Z1 + PORCH)   # o telhado é simétrico em volta deste retângulo
DIVS = [-X1 + 2 * K * i for i in range(4)]   # x das divisas entre as moradas (e das duas pontas)
DIV_W, DIV_D = 0.24, 0.2            # seção dos pilares das divisas (o da frente fica rente a Z1 + 0,13)

# Puxadinho na ponta esquerda, metade dos fundos: (largura para fora, z0, z1), topo e caimento
SHED_W, SHED_Z0, SHED_Z1 = 1.5, -Z1, 0.0
SHED_TOP, SHED_PITCH, SHED_EAVE, SHED_SIDE = 2.45, math.radians(12), 0.35, 0.25
PROP_Z = Z1 + 0.6                   # a tralha da frente não passa desta linha
EAVE_Z = Z1 + PORCH + ROOF['overhang']   # borda do beiral da frente: a canaleta fica embaixo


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
        c = self.p(self.L, 0)
        return (self.o.x, self.o.z), (c.x, c.z)

    def box(self, b, mat, u0, u1, y0, y1, d0, d1, along='y', bottom=True, top=True, back=False):
        """Caixa no vão, sem a face encostada na parede (`back` desenha também essa). `along`: 'y' ou 'u'."""
        p0, p1 = self.p(u0, y0, d0), self.p(u1, y1, d1)
        lo = tuple(min(p0[k], p1[k]) for k in range(3))
        hi = tuple(max(p0[k], p1[k]) for k in range(3))
        k = 0 if abs(self.n.x) > 0.5 else 2
        wall = ('X' if self.n[k] < 0 else 'x') if k == 0 else ('Z' if self.n[k] < 0 else 'z')
        faces = ''.join(f for f in 'xXyYzZ' if (back or f != wall) and (bottom or f != 'y') and (top or f != 'Y'))
        if along == 'u':
            along = 'x' if abs(self.r.x) > 0.5 else 'z'
        b.box(mat, lo, hi, along=along, faces=faces)

    def quad(self, b, mat, u0, u1, y0, y1, d, out=1):
        b.quad(mat, [self.p(u0, y0, d), self.p(u1, y0, d), self.p(u1, y1, d), self.p(u0, y1, d)], out=self.n * out)


def skirt(b, bay, top=SKIRT):
    """Rodapé de tábuas: mata-juntas de pé (detalhe) e a régua de arremate em cima."""
    with b.details():
        n = max(2, round(bay.L / 0.46))
        for k in range(1, n):
            u = bay.L * k / n
            bay.box(b, S.DARK, u - 0.025, u + 0.025, FOOT + S.BEAM, top - 0.03, 0.0, 0.03, bottom=False, top=False)
    bay.box(b, S.DARK, 0.0, bay.L, top - 0.04, top + 0.05, 0.0, 0.055, along='u')


def earth_bay(b, bay):
    """Vão fechado: rodapé de tábuas e barro até a viga do topo."""
    a, c = bay.ends()
    b.wall(a, c, FOOT, SKIRT, S.WOOD)
    b.wall(a, c, SKIRT, PLATE, S.EARTH)
    skirt(b, bay)


def renji_window(b, bay, y0, y1, width=1.1, bars=8):
    """Janela de ripas (renji-mado): fundo escuro, moldura em relevo, ripas de pé, travessa e peitoril."""
    u0, u1 = (bay.L - width) / 2, (bay.L + width) / 2
    fw = 0.07
    bay.quad(b, S.DARK, u0, u1, y0, y1, 0.008)
    bay.box(b, S.DARK, u0 - fw, u1 + fw, y1, y1 + fw, 0.0, 0.07, along='u')                   # verga
    bay.box(b, S.DARK, u0 - fw - 0.05, u1 + fw + 0.05, y0 - 0.06, y0, 0.0, 0.1, along='u')    # peitoril
    for ua, ub in ((u0 - fw, u0), (u1, u1 + fw)):                                              # ombreiras
        bay.box(b, S.DARK, ua, ub, y0, y1, 0.0, 0.07, bottom=False, top=False)
    with b.details():
        for k in range(bars):
            u = u0 + width * (k + 0.5) / bars
            bay.box(b, S.WOOD, u - 0.022, u + 0.022, y0, y1, 0.01, 0.045, bottom=False, top=False)
        bay.box(b, S.DARK, u0, u1, (y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, 0.01, 0.05, along='u')


def sliding_door(b, bay, kind, open_=0.0):
    """
    Porta de correr de duas folhas desencontradas no trilho de baixo. `kind`: 'board' (tábuas com
    montantes, travessas e puxador de ferro) ou 'paper' (meio-shoji: rodapé de tábua e papel em
    cima, com a moldura escura). `open_`: quanto a folha da frente está corrida para a esquerda
    (mostra o escuro de dentro).
    """
    L = bay.L
    ya, y1 = FOOT + S.BEAM, RAIL - S.BEAM / 2
    bay.quad(b, S.DARK, 0.0, L, FOOT, RAIL, 0.004)                         # vão escuro atrás das folhas
    bay.box(b, S.DARK, 0.0, L, ya, ya + 0.03, 0.0, 0.13, along='u')        # trilho (shikii)
    ya += 0.03
    mid = L / 2
    leaves = ((0.07, mid + 0.05, 0.02), (mid - 0.05 - open_, L - 0.07 - open_, 0.065))
    for k, (ua, ub, d) in enumerate(leaves):
        dd = d + 0.035
        if kind == 'board':
            bay.box(b, S.WOOD, ua, ub, ya, y1, d, dd, bottom=False)
            with b.details():
                for u in (ua, ub - 0.065):                                     # montantes
                    bay.box(b, S.DARK, u, u + 0.065, ya, y1, dd, dd + 0.02, bottom=False, top=False)
                for yy in (ya, ya + (y1 - ya) * 0.36, ya + (y1 - ya) * 0.7, y1 - 0.07):   # travessas
                    bay.box(b, S.DARK, ua + 0.065, ub - 0.065, yy, yy + 0.07, dd, dd + 0.02, along='u')
                if k == 1:                                                     # puxador de ferro
                    bay.box(b, S.BRONZE, ua + 0.085, ua + 0.125, 1.0, 1.18, dd + 0.02, dd + 0.04)
        else:
            koshi = ya + 0.55
            fw = 0.05
            for u0, u1 in ((ua, ua + fw), (ub - fw, ub)):                      # montantes
                bay.box(b, S.DARK, u0, u1, ya, y1, d, dd, bottom=False)
            for y_a, y_b in ((y1 - 0.05, y1), (koshi, koshi + 0.05)):           # travessa de cima e do meio
                bay.box(b, S.DARK, ua + fw, ub - fw, y_a, y_b, d, dd, along='u', bottom=y_a == koshi)
            bay.quad(b, S.WOOD, ua + fw, ub - fw, ya, koshi, dd - 0.008)       # rodapé de tábua
            pts = [bay.p(ua + fw, koshi + 0.05, d + 0.012), bay.p(ub - fw, koshi + 0.05, d + 0.012),
                   bay.p(ub - fw, y1 - 0.05, d + 0.012), bay.p(ua + fw, y1 - 0.05, d + 0.012)]
            b.quad(S.PANELS, pts, [(0, 0), (1, 0), (1, 1), (0, 1)], out=bay.n, rect=S.PANEL['shoji'])
            with b.details():
                for u in (ua + (ub - ua) / 3, ua + 2 * (ub - ua) / 3):         # mata-juntas do rodapé
                    bay.box(b, S.DARK, u - 0.02, u + 0.02, ya, koshi, dd - 0.008, dd + 0.008, bottom=False, top=False)
                if k == 1:                                                     # puxador embutido
                    bay.quad(b, S.BRONZE, ua + 0.06, ua + 0.1, 1.0, 1.1, dd + 0.002)


def noren(b, bay, u0, u1, y_top, drop, panels=3):
    """Cortina noren pendurada numa vara de bambu em dois ganchos, a ~0,11 m da parede."""
    d = 0.11
    with b.details():
        AD.rope(b, S.BAMBOO, [bay.p(u0 - 0.06, y_top + 0.02, d), bay.p(u1 + 0.06, y_top + 0.02, d)], 0.016, n=5, caps=True)
        for u in (u0 + 0.05, u1 - 0.05):
            bay.box(b, S.DARK, u - 0.012, u + 0.012, y_top + 0.04, y_top + 0.07, 0.0, d + 0.02)
    gap = 0.02
    w = (u1 - u0 - gap * (panels - 1)) / panels
    for i in range(panels):
        ua = u0 + i * (w + gap)
        sway = 0.012 * (i - 1)
        pts = [bay.p(ua, y_top - drop, d + 0.01 + sway), bay.p(ua + w, y_top - drop, d + 0.01 + sway),
               bay.p(ua + w, y_top, d), bay.p(ua, y_top, d)]
        b.quad(S.CLOTH, pts, out=bay.n)
        b.quad(S.CLOTH, pts, out=-bay.n)


def name_plate(b, x, z, seed):
    """Plaquinha do morador no pilar da divisa, com três 'letras' escuras."""
    rng = random.Random(seed)
    y0, y1 = 1.42, 1.74
    with b.details():
        b.box(S.WOOD, (x - 0.045, y0, z), (x + 0.045, y1, z + 0.015), faces='xXyYZ')
        for k in range(3):
            yc = y1 - 0.06 - k * 0.09
            hw, hh = 0.018 + rng.uniform(0, 0.008), 0.025 + rng.uniform(0, 0.01)
            b.quad(S.DARK, [(x - hw, yc - hh, z + 0.016), (x + hw, yc - hh, z + 0.016), (x + hw, yc + hh, z + 0.016),
                            (x - hw, yc + hh, z + 0.016)], out=(0, 0, 1))


def div_pillar(b, x, sign):
    """Pilar grosso de divisa (chanfrado), por fora da parede da frente (+1) ou dos fundos (-1)."""
    zc = sign * (Z1 + DIV_D / 2 - 0.07)
    AD.stone_base(b, x, zc, 0.0, FOOT + 0.08, 0.19, 0.15, n=8)
    AD.chamfer_beam(b, S.DARK, (x, FOOT + 0.07, zc), (x, PLATE, zc), DIV_W, DIV_D, cut=0.2, ends=False)


def walls(b, bays):
    """Três moradas na frente, fundo fechado com janelinhas altas, pontas de barro, pilares das divisas."""
    front = [Bay(a, c) for a, c in bays['front']]
    kinds, opens = ('paper', 'board', 'paper'), (0.0, 0.0, 0.42)
    for i in range(3):
        door, win = front[2 * i], front[2 * i + 1]
        sliding_door(b, door, kinds[i], opens[i])
        b.wall(*door.ends(), RAIL, PLATE, S.EARTH)
        mx = door.p(door.L / 2, 0).x
        b.box(S.GRANITE, (mx - 0.55, 0, Z1 + 0.15), (mx + 0.55, 0.07, Z1 + 0.5), faces='xXZY')  # pedra de pisar
        earth_bay(b, win)
        renji_window(b, win, 1.08, 1.86)
    for i, (a, c) in enumerate(bays['back']):
        bay = Bay(a, c)
        earth_bay(b, bay)
        if i % 2 == 0:   # uma janelinha alta por morada
            renji_window(b, bay, 1.42, 1.9, width=0.6, bars=5)
    for a, c in bays['right']:
        earth_bay(b, Bay(a, c))
    earth_bay(b, Bay(*bays['left'][1]))
    a, c = bays['left'][0]     # atrás do puxadinho: só o que aparece acima do telhado dele
    b.wall(a, c, SHED_TOP - 0.25, PLATE, S.EARTH)

    # Pilares mais grossos nas divisas das moradas, na frente e nos fundos, com a plaquinha na frente
    for i, x in enumerate(DIVS):
        for sign in (1, -1):
            div_pillar(b, x, sign)
        if i < 3:
            name_plate(b, x + 0.03 if i else x + 0.06, Z1 + 0.13, i)

    # Pedras de apoio sob os outros pilares (os das divisas já têm a sua)
    xs = [-X1 + K * i for i in range(NX + 1)]
    ring = [(x, z) for x in xs for z in (-Z1, Z1) if min(abs(x - d) for d in DIVS) > 0.01]
    ring += [(x, 0.0) for x in (-X1, X1)]
    with b.details():
        for x, z in ring:
            AD.stone_base(b, x, z, FOOT - 0.01, FOOT + 0.08, POST * 0.8, POST * 0.62, n=6)
    return front


def roof_and_porch(b):
    """Telhado de tábuas com ripas, varas de bambu e pedras; na frente, a terça do alpendre sobre mãos-francesas."""
    roof = b.roof(ROOF_RECT, PLATE, ROOF, gable_mat=S.WOOD, detail=True)
    ex, ez = roof['half']
    cz = (ROOF_RECT[1] + ROOF_RECT[3]) / 2
    th, tan = ROOF['thickness'], math.tan(ROOF['pitch'])

    def roof_y(_x, z):
        return roof['eave_y'] + tan * (ez - abs(z - cz))

    # A parede da frente fica atrás da linha do telhado: fecho de tábuas até o forro e o forro do alpendre
    top = PLATE + tan * PORCH
    b.wall((-X1, Z1), (X1, Z1), PLATE, top, S.WOOD)
    b.quad(S.DARK, [(-X1, top, Z1), (X1, top, Z1), (X1, PLATE, Z1 + PORCH), (-X1, PLATE, Z1 + PORCH)], out=(0, -1, 0))
    # Terça do alpendre, apoiada em mãos-francesas que saem dos pilares das divisas
    zp = Z1 + PORCH
    AD.chamfer_beam(b, S.DARK, (-ex + 0.05, PLATE - 0.065, zp), (ex - 0.05, PLATE - 0.065, zp), 0.14, 0.13, cut=0.2)
    for x in DIVS:
        end = abs(x) > X1 - 0.01
        b.box(S.DARK, (x - 0.07, PLATE - (0.2 if end else 0.25), Z1 + 0.13), (x + 0.07, PLATE if end else PLATE - 0.13, zp + 0.16),
              along='z', faces='xXyZ' + ('' if end else 'Y'))
        b.beam(S.DARK, (x, PLATE - 0.75, Z1 + 0.13), (x, PLATE - 0.24, zp + 0.02), 0.08, 0.08, ends=False)
        with b.details():   # cunha de ferro na ponta da viga e cavilha da mão-francesa
            b.box(S.BRONZE, (x - 0.075, PLATE - 0.17, zp + 0.16), (x + 0.075, PLATE - 0.05, zp + 0.175), faces='xXyYZ')
    # Pontas da terça da cumeeira e da viga dos fundos, sob o beiral das empenas
    peak = roof['ridge_y'] - ROOF['ridge'][1] - th
    for sign in (-1, 1):
        xa, xb = sorted((sign * X1, sign * (ex - 0.05)))
        face = 'X' if sign > 0 else 'x'
        b.box(S.DARK, (xa, peak - 0.2, cz - 0.07), (xb, peak - 0.04, cz + 0.07), along='x', faces=face + 'yzZ')
        b.box(S.DARK, (xa, PLATE - 0.16, -Z1 - 0.07), (xb, PLATE, -Z1 + 0.07), along='x', faces=face + 'yzZ')
        # Respiro de treliça no alto da empena, com moldura
        b.panel((sign * X1, cz - 0.4), (sign * X1, cz + 0.4), PLATE + 0.2, PLATE + 0.62, 'lattice')
        bay = Bay((sign * X1, cz - 0.4), (sign * X1, cz + 0.4))
        with b.details():
            for u0, u1, y0, y1 in ((-0.06, bay.L + 0.06, PLATE + 0.62, PLATE + 0.68), (-0.06, bay.L + 0.06, PLATE + 0.14, PLATE + 0.2),
                                   (-0.06, 0.0, PLATE + 0.2, PLATE + 0.62), (bay.L, bay.L + 0.06, PLATE + 0.2, PLATE + 0.62)):
                bay.box(b, S.DARK, u0, u1, y0, y1, 0.0, 0.06, along='u' if y1 - y0 < 0.1 else 'y')
        # Mata-juntas nas tábuas da empena, dos dois lados do respiro
        with b.details():
            for dz in (-0.75, -0.55, 0.55, 0.75):
                z = cz + dz
                y_top = roof_y(0, z) - th - 0.06
                b.box(S.DARK, (sign * X1, PLATE + 0.02, z - 0.025), (sign * (X1 + 0.03), y_top, z + 0.025),
                      faces=('X' if sign > 0 else 'x') + 'zZ')

    # Varas de bambu ao comprido do telhado (sobre as ripas) e pedras em cima (enfeite: sem colisão)
    rng = random.Random(23)
    for sign in (-1, 1):
        for row, d in enumerate((0.85, 1.95)):
            z = cz + sign * d
            y = roof_y(0, z) + 0.07
            AD.rope(b, S.BAMBOO, [(-ex + 0.1, y, z), (0.0, y, z), (ex - 0.1, y, z)], 0.04, n=6, caps=True)
            with b.details():   # amarras de corda nas pontas e no meio
                for x in (-ex + 0.3, 0.0, ex - 0.3):
                    AD.rope(b, S.THATCH, [(x - 0.04, y, z), (x + 0.04, y, z)], 0.052, n=6, caps=True)
            n = 5 if (row == 0 or sign < 0) else 6
            for k in range(n):
                x = ((k + 0.5) / n * 2 - 1) * (ex - 0.7) + rng.uniform(-0.4, 0.4)
                rock(b, rng, x, z + rng.uniform(-0.03, 0.03), roof_y)
    return roof


def rock(b, rng, x, z, roof_y):
    """
    Pedra de rio sobre o telhado: três anéis tortos de seis lados (pé, bojo e ombro) e o topo,
    com o pé acompanhando a água.
    """
    rx, rz, h = rng.uniform(0.17, 0.24), rng.uniform(0.13, 0.18), rng.uniform(0.13, 0.18)
    yaw = rng.uniform(0, math.pi)
    c, s = math.cos(yaw), math.sin(yaw)
    jit = [rng.uniform(0.85, 1.12) for _ in range(6)]
    ox, oz = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
    y0 = roof_y(x, z)

    def ring(k, dy, dx=0.0, dz=0.0, foot=False):
        pts = []
        for i in range(6):
            a = 2 * math.pi * (i + 0.5) / 6
            px, pz = math.cos(a) * rx * k * jit[i] + dx, math.sin(a) * rz * k * jit[i] + dz
            wx, wz = x + px * c - pz * s, z + px * s + pz * c
            pts.append(Vector((wx, (roof_y(wx, wz) - 0.02) if foot else y0 + dy, wz)))
        return pts

    rings = [ring(0.92, 0, foot=True), ring(1.0, h * 0.4, ox * 0.5, oz * 0.5), ring(0.7, h * 0.85, ox, oz)]
    center = Vector((x, y0 + h * 0.4, z))
    for lo, hi in zip(rings, rings[1:]):
        for i in range(6):
            j = (i + 1) % 6
            mid = (lo[i] + lo[j] + hi[i] + hi[j]) / 4 - center
            b.quad(S.STONE, [lo[i], lo[j], hi[j], hi[i]], out=mid)
    top = rings[-1]
    apex = sum(top, Vector()) / 6 + Vector((0, h * 0.15, 0))
    for i in range(6):
        j = (i + 1) % 6
        b.quad(S.STONE, [top[i], top[j], apex], out=(top[i] + top[j]) / 2 - center + Vector((0, 0.2, 0)))


def lean_to(b, preset, wall, span, y_top, run, **over):
    """
    Telhado de uma água (não existe no kit) encostado na parede x = `wall`: ocupa `span` = (z0, z1)
    e desce `run` metros para -x a partir de `y_top`. Colisão igual à de `roof`: aba plana no beiral
    (laje com FASCIA de altura) e uma rampa daí até a parede. Entra em `b.roofs` (relatório).
    """
    o = dict(preset)
    o.update(over)
    th, tan = o['thickness'], math.tan(o['pitch'])
    z0, z1 = span
    y_low = y_top - tan * run

    def P(d, z, y):
        return (wall - d, y, z)

    arc = math.hypot(run, tan * run)
    uvs = [(z0 / T, arc / T), (z1 / T, arc / T), (z1 / T, 0), (z0 / T, 0)]
    b.quad(o['mat'], [P(0, z0, y_top), P(0, z1, y_top), P(run, z1, y_low), P(run, z0, y_low)], uvs, (0, 1, 0))
    b.quad(o['soffit_mat'], [P(0, z0, y_top - th), P(0, z1, y_top - th), P(run, z1, y_low - th), P(run, z0, y_low - th)],
           uvs, (0, -1, 0))
    b.quad(o['mat'], [P(run, z0, y_low), P(run, z1, y_low), P(run, z1, y_low - th), P(run, z0, y_low - th)],
           [(z0 / T, th / T), (z1 / T, th / T), (z1 / T, 0), (z0 / T, 0)], (-1, 0, 0))
    for z, sign in ((z0, -1), (z1, 1)):
        b.quad(o['ridge_mat'], [P(0, z, y_top), P(run, z, y_low), P(run, z, y_low - th), P(0, z, y_top - th)],
               [(0, 0), (0, arc / T), (th / T, arc / T), (th / T, 0)], (0, 0, sign))

    lip = min(o.get('lip', 0.9), run * 0.6)
    lip_y = y_low + tan * lip / 2
    b.col_box(P(run, z0, lip_y - FASCIA), P(0, z1, lip_y))
    b.col_ramp(P(0, (z0 + z1) / 2, y_top), '-x', z1 - z0, run - lip, bottom_y=lip_y)
    info = dict(eave_y=y_low, lip_y=lip_y, ridge_y=y_top, plate_y=y_top - th - tan * SHED_W, th=th, tan=tan)
    b.roofs.append(info)
    return info


def shed(b):
    """Puxadinho de tábuas na ponta esquerda (despensa/latrina comum), com telhado de uma água."""
    xw, xo = -X1, -X1 - SHED_W
    info = lean_to(b, S.ROOF_BOARD, xw, (SHED_Z0 - SHED_SIDE, SHED_Z1 + SHED_SIDE), SHED_TOP, SHED_W + SHED_EAVE,
                   pitch=SHED_PITCH)
    y_in, y_out = SHED_TOP - info['th'], info['plate_y']
    for z, sign in ((SHED_Z0, -1), (SHED_Z1, 1)):
        b.quad(S.WOOD, [(xw, 0, z), (xo, 0, z), (xo, y_out, z), (xw, y_in, z)], out=(0, 0, sign))
        b.post(xo, z, 0.06, y_out, size=0.12, col=False, shape='chamfer')
        with b.details():
            AD.stone_base(b, xo, z, 0.0, 0.08, 0.11, 0.08, n=6)
    b.quad(S.WOOD, [(xo, 0, SHED_Z0), (xo, 0, SHED_Z1), (xo, y_out, SHED_Z1), (xo, y_out, SHED_Z0)], out=(-1, 0, 0))
    b.box(S.DARK, (xo - 0.04, y_out - 0.12, SHED_Z0), (xo, y_out, SHED_Z1), along='z', faces='xy')
    # Porta de tábuas virada para a frente e um respiro de treliça no lado de fora
    b.center = (xw, SHED_Z0)
    b.panel((xo + 0.35, SHED_Z1), (xo + 1.15, SHED_Z1), 0, 1.78, 'door')
    b.panel((xo, SHED_Z0 + 0.55), (xo, SHED_Z1 - 0.55), 1.3, 1.7, 'lattice')
    b.center = (0.0, 0.0)
    with b.details():
        # moldura da porta e do respiro, e mata-juntas nas tábuas do lado de fora
        for x0, x1, y0, y1 in ((xo + 0.29, xo + 0.35, 0, 1.84), (xo + 1.15, xo + 1.21, 0, 1.84), (xo + 0.29, xo + 1.21, 1.78, 1.84)):
            b.box(S.DARK, (x0, y0, SHED_Z1), (x1, y1, SHED_Z1 + 0.05), faces='xXZY')
        for z0, z1, y0, y1 in ((SHED_Z0 + 0.49, SHED_Z1 - 0.49, 1.7, 1.75), (SHED_Z0 + 0.49, SHED_Z1 - 0.49, 1.25, 1.3)):
            b.box(S.DARK, (xo - 0.05, y0, z0), (xo, y1, z1), along='z', faces='xyYzZ')
        for z in (SHED_Z0 + 0.3, SHED_Z1 - 0.3):
            b.box(S.DARK, (xo - 0.03, 0.06, z - 0.025), (xo, y_out - 0.12, z + 0.025), faces='xzZ')
    b.box(S.GRANITE, (xo + 0.3, 0, SHED_Z1), (xo + 1.2, 0.06, SHED_Z1 + 0.32), faces='xXZY')
    # Ripas que seguram as tábuas e duas pedras
    run = SHED_W + SHED_EAVE
    for z in (SHED_Z0 + 0.1, (SHED_Z0 + SHED_Z1) / 2, SHED_Z1 - 0.1):
        b.beam(S.DARK, (xw - 0.42, SHED_TOP - info['tan'] * 0.42 + 0.02, z), (xw - run, info['eave_y'] + 0.02, z), 0.08, 0.05,
               bottom=False)
    rng = random.Random(4)
    for x, z in ((xw - 0.85, SHED_Z0 + 0.5), (xw - 1.45, SHED_Z1 - 0.45)):
        rock(b, rng, x, z, lambda px, _pz: SHED_TOP - info['tan'] * (xw - px))
    b.col_box((xo, 0, SHED_Z0), (xw, y_out, SHED_Z1))
    return info


# =================== coisas de vida ===================
def drum(b, mat, x, z, r, y0, y1, sides=8, top=None, inner=None, r_top=None):
    """
    Prisma de `sides` lados (tina, vaso). `top`: material da tampa, em y1 - (`inner` ou 0).
    `inner`: desenha também a parede de dentro, da borda até essa profundidade. `r_top`: raio em cima.
    """
    def ring(rad):
        return [(x + rad * math.cos(2 * math.pi * (i + 0.5) / sides), z + rad * math.sin(2 * math.pi * (i + 0.5) / sides))
                for i in range(sides)]

    lo, hi = ring(r), ring(r_top or r)
    for i in range(sides):
        j = (i + 1) % sides
        w = math.hypot(lo[j][0] - lo[i][0], lo[j][1] - lo[i][1]) / T
        out = ((lo[i][0] + lo[j][0]) / 2 - x, 0, (lo[i][1] + lo[j][1]) / 2 - z)
        uvs = [(i * w, y0 / T), ((i + 1) * w, y0 / T), ((i + 1) * w, y1 / T), (i * w, y1 / T)]
        b.quad(mat, [(lo[i][0], y0, lo[i][1]), (lo[j][0], y0, lo[j][1]), (hi[j][0], y1, hi[j][1]), (hi[i][0], y1, hi[i][1])],
               uvs, out)
        if inner:
            b.quad(mat, [(hi[i][0], y1 - inner, hi[i][1]), (hi[j][0], y1 - inner, hi[j][1]), (hi[j][0], y1, hi[j][1]),
                         (hi[i][0], y1, hi[i][1])], uvs, tuple(-c for c in out))
    if top:
        y = y1 - (inner or 0.0)
        b.quad(top, [(px, y, pz) for px, pz in hi], [(px / T, pz / T) for px, pz in hi], (0, 1, 0))


def hoops(b, mat, x, z, prof_r, ys, w=0.022, n=10):
    """Aros (de bambu ou ferro) em volta de uma peça redonda: `prof_r(y)` dá o raio na altura y."""
    for y in ys:
        r = prof_r(y) + 0.008
        AD.lathe(b, mat, x, z, [(r, y - w), (r + 0.006, y), (r, y + w)], n=n)


def geta(b, x, y, z, yaw):
    """Um par de tamancos (geta) no chão (ou na pedra de pisar, em y)."""
    cs, sn = math.cos(yaw), math.sin(yaw)

    def P(u, h, v):  # u de lado, v para a frente do pé
        return (x + u * cs + v * sn, y + h, z - u * sn + v * cs)

    for side in (-0.065, 0.065):
        for v in (-0.06, 0.06):
            b.beam(S.DARK, P(side - 0.04, 0.02, v), P(side + 0.04, 0.02, v), 0.02, 0.04, bottom=False)
        b.beam(S.WOOD, P(side, 0.05, -0.11), P(side, 0.05, 0.11), 0.085, 0.02, bottom=False)
        AD.rope(b, S.CLOTH, [P(side - 0.03, 0.06, -0.03), P(side, 0.08, 0.06), P(side + 0.03, 0.06, -0.03)], 0.008, n=3)


def hung_on_wall(b, bay, u, y):
    """
    Chapéu de palha (sugegasa) e capa de palha (mino) pendurados em cavilhas na parede, a no máximo
    ~0,12 m dela (fora do alcance da cápsula da Nagi).
    """
    with b.details():
        n = 10
        c = bay.p(u, y, 0.0)

        def ring(r, d):
            return [bay.p(u + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), d)
                    for k in range(n)]

        rim, mid, apex = ring(0.23, 0.02), ring(0.12, 0.08), bay.p(u, y, 0.12)
        for k in range(n):
            j = (k + 1) % n
            radial = (rim[k] + rim[j]) / 2 - c
            radial -= bay.n * radial.dot(bay.n)
            b.quad(S.THATCH, [rim[k], rim[j], mid[j], mid[k]], out=bay.n * 0.6 + radial.normalized())
            b.quad(S.THATCH, [mid[k], mid[j], apex], out=bay.n + radial.normalized() * 0.4)
        bay.box(b, S.DARK, u - 0.02, u + 0.02, y + 0.03, y + 0.07, 0.0, 0.13)              # cavilha do chapéu
        # capa: três camadas de palha, mais largas embaixo, cada uma com a franja recortada
        u2 = u + 0.6
        for k, (w, ya, yb) in enumerate(((0.15, y + 0.2, y - 0.2), (0.23, y - 0.1, y - 0.52), (0.3, y - 0.42, y - 0.86))):
            d0, d1 = 0.015 + 0.025 * k, 0.045 + 0.025 * k
            pts = [bay.p(u2 - w * 0.7, ya, d0), bay.p(u2 + w * 0.7, ya, d0), bay.p(u2 + w, yb, d1), bay.p(u2 - w, yb, d1)]
            b.quad(S.THATCH, pts, out=bay.n)
            b.quad(S.THATCH, [pts[3], pts[2], bay.p(u2 + w, yb, 0.0), bay.p(u2 - w, yb, 0.0)], out=-UP)
            teeth = 6
            for t in range(teeth):
                ua = u2 - w + 2 * w * t / teeth
                ub = u2 - w + 2 * w * (t + 1) / teeth
                b.quad(S.THATCH, [bay.p(ua, yb, d1), bay.p(ub, yb, d1), bay.p((ua + ub) / 2, yb - 0.07, d1 + 0.005)],
                       out=bay.n)
        bay.box(b, S.DARK, u2 - 0.02, u2 + 0.02, y + 0.22, y + 0.26, 0.0, 0.05)            # cavilha da capa


def wind_chime(b, x, top_y, z):
    """Sino de vento de ferro (fūrin) com a tira de papel, curto: termina acima de 2,2 m."""
    with b.details():
        b.box(S.DARK, (x - 0.005, top_y - 0.05, z - 0.005), (x + 0.005, top_y, z + 0.005), faces='xXzZ')
        y = top_y - 0.05
        AD.lathe(b, S.BRONZE, x, z, [(0.012, y), (0.04, y - 0.02), (0.058, y - 0.07), (0.064, y - 0.11)], n=8, caps='Y')
        b.box(S.DARK, (x - 0.004, y - 0.16, z - 0.004), (x + 0.004, y - 0.1, z + 0.004), faces='xXzZ')
        pts = [(x - 0.028, y - 0.32, z), (x + 0.028, y - 0.32, z), (x + 0.028, y - 0.16, z), (x - 0.028, y - 0.16, z)]
        b.quad(S.PAPER, pts, [(0, 0), (0.03, 0), (0.03, 0.08), (0, 0.08)], out=(0, 0, 1))
        b.quad(S.PAPER, pts, [(0, 0), (0.03, 0), (0.03, 0.08), (0, 0.08)], out=(0, 0, -1))
    return y - 0.32


def amulets(b, bay):
    """Dois amuletos de papel (ofuda) colados no barro sobre a porta."""
    with b.details():
        for u, h in ((bay.L / 2 - 0.12, 0.26), (bay.L / 2 + 0.1, 0.22)):
            bay.quad(b, S.PAPER, u - 0.045, u + 0.045, RAIL + 0.1, RAIL + 0.1 + h, 0.012)
            bay.quad(b, S.DARK, u - 0.012, u + 0.012, RAIL + 0.14, RAIL + 0.06 + h, 0.014)


def leaves(b, x, y, z, rng, n=6, length=0.32):
    """Folhagem de vaso (tipo omoto): folhas compridas em leque, de dois lados."""
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.3, 0.3)
        lean = rng.uniform(0.35, 0.7)
        d = Vector((math.cos(a) * math.sin(lean), math.cos(lean), math.sin(a) * math.sin(lean)))
        side = UP.cross(d)
        if side.length < 1e-4:
            side = Vector((1, 0, 0))
        side = side.normalized() * 0.03
        base = Vector((x, y, z))
        mid = base + d * length * 0.55 + Vector((0, -0.02, 0))
        tip = base + d * length + Vector((0, -0.08, 0))
        pts = [base, mid + side, tip, mid - side]
        uvs = [(0.0, 0.0), (0.02, 0.1), (0.0, 0.16), (-0.02, 0.1)]
        nrm = side.cross(tip - base)
        b.quad(S.BAMBOO, pts, uvs, out=nrm)
        b.quad(S.BAMBOO, pts, uvs, out=-nrm)


def props(b, front):
    """Tralha da frente, encostada na parede sob o beiral: uma coisa diferente em cada morada."""
    z0 = Z1 + 0.2
    # Morada 1: banco com tina de aros, vassoura encostada; tamancos na pedra de pisar
    x0, x1 = -3.42, -2.3
    b.box(S.WOOD, (x0, 0.34, z0), (x1, 0.4, z0 + 0.38), along='x', faces='xXyzZY')
    for x in (x0 + 0.1, x1 - 0.16):
        b.box(S.DARK, (x, 0, z0 + 0.04), (x + 0.06, 0.34, z0 + 0.34), faces='xXzZ')
    tx, tz = x0 + 0.36, z0 + 0.19
    drum(b, S.WOOD, tx, tz, 0.17, 0.4, 0.64, sides=10, top=S.DARK, inner=0.06, r_top=0.2)
    with b.details():
        hoops(b, S.BAMBOO, tx, tz, lambda y: 0.17 + 0.03 * (y - 0.4) / 0.24, (0.46, 0.58), w=0.015)
        # cuia de cabo comprido apoiada na tina
        AD.lathe(b, S.WOOD, x0 + 0.78, z0 + 0.2, [(0.0, 0.4), (0.06, 0.41), (0.07, 0.47)], n=8)
        b.beam(S.WOOD, (x0 + 0.78, 0.46, z0 + 0.2), (tx + 0.1, 0.66, tz), 0.025, 0.025)
    b.col_box((x0, 0, z0), (x1, 0.4, z0 + 0.38))
    bx = -2.02
    AD.rope(b, S.BAMBOO, [(bx, 0.22, z0 + 0.3), (bx + 0.03, 1.5, Z1 + 0.04)], 0.018, n=5, caps=True)
    b.quad(S.THATCH, [(bx - 0.13, 0, z0 + 0.36), (bx + 0.13, 0, z0 + 0.36), (bx + 0.05, 0.34, z0 + 0.27), (bx - 0.05, 0.34, z0 + 0.27)],
           out=(0, 0.2, 1))
    b.quad(S.THATCH, [(bx - 0.13, 0, z0 + 0.36), (bx + 0.13, 0, z0 + 0.36), (bx + 0.05, 0.34, z0 + 0.27), (bx - 0.05, 0.34, z0 + 0.27)],
           out=(0, -0.2, -1))
    door0 = front[0]
    mx = door0.p(door0.L / 2, 0).x
    with b.details():
        geta(b, mx - 0.2, 0.07, Z1 + 0.32, 0.15)
        geta(b, mx + 0.22, 0.07, Z1 + 0.34, -0.25)

    # Morada 2: pilha de lenha entre duas estacas, sino de vento no alpendre, amuletos sobre a porta
    x0, x1 = 0.3, 1.55
    b.box(S.DARK, (x0, 0, z0), (x1, 0.24, z0 + 0.38), along='x', faces='xXZY')
    b.box(S.WOOD, (x0 + 0.06, 0.24, z0 + 0.02), (x1 - 0.03, 0.47, z0 + 0.36), along='x', faces='xXZY')
    for i, (xa, xb, z) in enumerate(((x0 + 0.02, x1 - 0.12, z0 + 0.09), (x0 + 0.12, x1 - 0.04, z0 + 0.27), (x0 + 0.2, x1 - 0.2, z0 + 0.18))):
        y = 0.53 if i < 2 else 0.64
        AD.rope(b, S.WOOD, [(xa, y, z), (xb, y, z)], 0.065, n=6, caps=True)
    with b.details():   # pontas das achas na frente da pilha: sextavadas, em fiadas desencontradas
        for row, yy in enumerate((0.07, 0.185, 0.3, 0.41)):
            n = 8 if row % 2 == 0 else 7
            for k in range(n):
                x = x0 + 0.1 + (k + 0.5 * (row % 2)) * (x1 - x0 - 0.2) / 7
                r = 0.05 + 0.008 * ((k * 3 + row) % 3)
                rot = 0.4 * ((k + row) % 3)
                hexa = [(x + r * math.cos(rot + math.pi * i / 3), yy + r * math.sin(rot + math.pi * i / 3), z0 + 0.385)
                        for i in range(6)]
                b.quad(S.WOOD, hexa, [(0.3 + (p[0] - x) / T, 0.3 + (p[1] - yy) / T) for p in hexa], out=(0, 0, 1))
    for x in (x0 - 0.04, x1 + 0.04):
        b.post(x, z0 + 0.36, 0, 0.8, size=0.06, mat=S.WOOD, col=False, shape='round')
    b.col_box((x0 - 0.05, 0, z0), (x1 + 0.05, 0.6, z0 + 0.38))
    door1 = front[2]
    low = wind_chime(b, door1.p(door1.L / 2, 0).x, PLATE - 0.13, Z1 + PORCH)
    assert low > S.OPENING_MIN[1], f'sino de vento baixo demais: {low:.2f}'
    amulets(b, door1)

    # Morada 3: vasos com folhagem, barril de chuva com aros e tampa, noren na porta entreaberta
    rng = random.Random(7)
    for x, r, h in ((3.95, 0.15, 0.3), (4.3, 0.12, 0.22), (4.57, 0.14, 0.36)):
        z = z0 + 0.14
        AD.lathe(b, S.EARTH, x, z, [(r * 0.62, 0.0), (r * 0.95, h * 0.55), (r, h * 0.9), (r * 1.08, h), (r * 0.95, h)],
                 n=8, sharp=(3,), caps='y')
        _disc(b, S.DARK, x, h - 0.03, z, r * 0.95, 8)   # terra
        with b.details():
            if x != 4.3:
                leaves(b, x, h - 0.03, z, rng, n=6 if x < 4 else 7, length=0.3 + h * 0.4)
    bx, bz, r, h = 5.02, Z1 + 0.33, 0.27, 0.86
    AD.lathe(b, S.WOOD, bx, bz, [(r * 0.93, 0.0), (r, h * 0.5), (r * 0.95, h)], n=10, caps='')
    AD.lathe(b, S.WOOD, bx, bz, [(r * 0.95 + 0.035, h), (r * 0.95 + 0.035, h + 0.04)], n=10, caps='Y')   # tampa
    with b.details():
        hoops(b, S.BAMBOO, bx, bz, lambda y: r * (0.93 + 0.07 * math.sin(math.pi * y / h)), (0.12, 0.45, 0.74), w=0.025)
        b.box(S.DARK, (bx - 0.2, h + 0.04, bz - 0.035), (bx + 0.2, h + 0.08, bz + 0.035), along='x', faces='xXzZY')
        # concha de bambu sobre a tampa
        b.beam(S.BAMBOO, (bx - 0.05, h + 0.06, bz + 0.12), (bx + 0.25, h + 0.06, bz + 0.18), 0.022, 0.022)
        AD.lathe(b, S.BAMBOO, bx - 0.09, bz + 0.11, [(0.0, h + 0.04), (0.045, h + 0.045), (0.045, h + 0.11)], n=6)
    b.col_box((bx - r, 0, bz - r), (bx + r, h + 0.04, bz + r))
    door2 = front[4]
    noren(b, door2, 0.2, door2.L - 0.2, RAIL - 0.04, 0.55)


def _disc(b, mat, x, y, z, r, n):
    """Tampa redonda horizontal (terra do vaso)."""
    rim = [(x + r * math.sin((k + 0.5) * 2 * math.pi / n), y, z + r * math.cos((k + 0.5) * 2 * math.pi / n)) for k in range(n)]
    b.quad(mat, rim, [(p[0] / T, p[2] / T) for p in rim], (0, 1, 0))


def drain(b):
    """
    Canaleta de pedra no pé do beiral da frente (onde a chuva pinga): fundo de pedra, meio-fio de
    blocos baixos dos dois lados e uma laje de passagem em frente a cada porta. Rente ao chão (até
    5 cm): a Nagi anda por cima.
    """
    za, zb, w = EAVE_Z - 0.14, EAVE_Z + 0.14, 0.08
    xa, xb = -X1 - 0.3, X1 + 0.3
    b.quad(S.STONE, [(xa, 0.006, za), (xb, 0.006, za), (xb, 0.006, zb), (xa, 0.006, zb)], out=(0, 1, 0))
    doors = [-X1 + K * (2 * i + 0.5) for i in range(3)]
    for x in doors:
        b.box(S.GRANITE, (x - 0.32, 0, za - w - 0.02), (x + 0.32, 0.05, zb + w + 0.02), faces='xXzZY')
    rng = random.Random(11)
    with b.details():
        for z0, z1 in ((za - w, za), (zb, zb + w)):
            x = xa
            while x < xb - 0.05:
                seg = min(rng.uniform(0.45, 0.7), xb - x)
                x1 = x + seg
                if not any(x1 > d - 0.32 and x < d + 0.32 for d in doors):
                    b.box(S.GRANITE, (x + 0.01, 0, z0), (x1 - 0.01, rng.uniform(0.03, 0.045), z1), faces='xXzZY')
                x = x1
        for x in (xa, xb):   # tampas das pontas
            b.box(S.GRANITE, (x - 0.04, 0, za - w), (x + 0.04, 0.04, zb + w), faces='xXzZY')


def clothesline(b):
    """Varal na ponta direita: duas varas de bambu em pé, uma atravessada e três panos (sem colisão)."""
    x = X1 + 1.25
    za, zb, y = -1.0, 1.4, 1.82
    for z in (za, zb):
        AD.column(b, S.BAMBOO, x, z, 0.0, 2.02, 0.032, 0.026, n=6)
        with b.details():   # nós do bambu e a amarra da vara de cima
            for yy in (0.55, 1.15):
                AD.lathe(b, S.BAMBOO, x, z, [(0.03, yy - 0.012), (0.037, yy), (0.03, yy + 0.012)], n=6)
            AD.lathe(b, S.THATCH, x, z, [(0.03, y - 0.06), (0.042, y - 0.04), (0.042, y + 0.04), (0.03, y + 0.06)], n=6)
    AD.rope(b, S.BAMBOO, [(x, y, za - 0.22), (x, y, zb + 0.22)], 0.024, n=6, caps=True)
    for z, w, low, sag in ((za + 0.18, 0.62, 0.78, 0.04), (za + 0.98, 0.5, 1.02, 0.0), (za + 1.62, 0.6, 0.66, 0.05)):
        # pano dobrado sobre a vara: as duas metades caem com um pouco de folga para os lados
        for sx in (1, -1):
            pts = [(x + sx * (0.03 + sag), low, z), (x + sx * (0.03 + sag), low, z + w), (x + sx * 0.026, y + 0.02, z + w),
                   (x + sx * 0.026, y + 0.02, z)]
            b.quad(S.CLOTH, pts, out=(sx, 0, 0))
            b.quad(S.CLOTH, pts, out=(-sx, 0, 0))
        with b.details():   # prendedores
            for zz in (z + 0.08, z + w - 0.08):
                b.box(S.WOOD, (x - 0.035, y - 0.02, zz - 0.012), (x + 0.035, y + 0.06, zz + 0.012))


def build():
    b = Building('row-house')
    rect = (-X1, -Z1, X1, Z1)
    b.base((-X1 - 0.15, -Z1 - 0.15, X1 + 0.15, Z1 + 0.15), h=FOOT)
    bays = b.frame(rect, FOOT, PLATE, NX, NZ, rail=RAIL - FOOT, post=POST, post_shape='chamfer')
    front = walls(b, bays)
    roof = roof_and_porch(b)
    info = shed(b)
    props(b, front)
    hung_on_wall(b, Bay(*bays['left'][1]), 0.75, 1.7)
    drain(b)
    clothesline(b)

    # Conferência das medidas de jogo
    under = roof['lip_y'] - FASCIA
    assert 2.3 <= roof['lip_y'] <= 2.8, f'aba do beiral da frente: {roof["lip_y"]:.2f}'
    assert 1.8 <= info['lip_y'] <= 2.2, f'aba do puxadinho: {info["lip_y"]:.2f}'
    assert under >= S.OPENING_MIN[1], f'altura livre sob o beiral: {under:.2f}'
    print(f'ROW_HOUSE passagem: altura_livre_sob_beiral={under:.2f} beiral_da_frente={PORCH + ROOF["overhang"]:.2f} '
          f'tralha_ate={PROP_Z - Z1:.2f} m da parede')
    return b


CLOSE = [
    ('entrance', dict(az=20, el=8, center=(-3.9, 1.2, Z1 + 0.4), size=4.2)),
    ('doors', dict(az=-25, el=8, center=(2.2, 1.3, Z1 + 0.4), size=4.6)),
    ('porch', dict(az=12, el=4, center=(-0.6, 1.7, Z1 + 0.5), size=3.8)),
    ('roof', dict(az=30, el=28, center=(1.5, 3.4, 0.5), size=6.0)),
    ('left', dict(az=-65, el=10, center=(-X1 - 0.8, 1.4, 0.4), size=4.4)),
    ('right', dict(az=70, el=8, center=(X1 + 0.9, 1.3, 0.6), size=4.4)),
    ('back', dict(az=200, el=10, center=(-1.0, 1.4, -Z1), size=5.0)),
]
finish(build(), budget=8000, closeups=CLOSE)
