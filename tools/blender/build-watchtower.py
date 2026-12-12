"""
Torre de vigia de madeira (yagura de aldeia): quatro pernas grossas inclinadas para dentro, três
anéis de travessas, contraventamento em X, plataforma em balanço com guarda-corpo e um telhadinho
de palha em quatro águas. Uma escada de mão (só enfeite) encosta na frente.

Kit 2 (detalhado): pernas roliças de tronco sobre pedras arredondadas, amarras de corda nos
cruzamentos do contraventamento, plataforma com tábua de borda e saia de tábuas no guarda-corpo,
pilaretes redondos com tampa, telhado de palha com os rolos do beiral e caibros, arremate da
ponta amarrado, mastro de bambu com uma bandeirinha (círculo com traços de ideograma inventado), sino de alarme (hanshō)
com o malho, pendurado num braço por fora do guarda-corpo, e a escada de mão com degraus roliços.
Nada disso tem colisão: os sólidos são os mesmos de antes.

Subida da Nagi, por dentro, pendurando-se em bordas (os patamares alternam de lado):
  chão (metade leste) -> patamar 1 a 2,70 m (metade oeste, borda em x = 0, olhando para -x)
  patamar 1 -> patamar 2 a 4,45 m (canto da frente à direita, borda em x = 0, olhando para +x)
  patamar 2 -> plataforma a 6,20 m, pelo vão do piso (borda em x = 0 ou em z = NOTCH_Z)
A colisão é só de sólidos convexos do kit: pernas (beam), patamares, piso em L, guarda-corpo e
uma tampa no telhado. Travessas, contraventamento, escoras e a escada de mão não têm colisão.

Rodar:  blender -b -P tools/blender/build-watchtower.py   (ou: npm run assets:build -- watchtower)
Gera:   assets-src/watchtower.blend, frontend/public/assets/models/watchtower.glb,
        docs/previews/watchtower.png
"""
import contextlib
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

BASE = 1.5                    # do centro ao eixo de cada perna, no chão (base de 3,0 x 3,0 m)
LEAN = 0.05                   # quanto a perna entra por metro de altura (2,4 x 2,4 m na plataforma)
L1, L2, DECK = 2.7, 4.45, 6.2  # topo dos dois patamares e da plataforma (degraus de 2,7 e 1,75 m)
PLATE = 8.1                   # topo das pernas, onde o telhado apoia (1,9 m livres sobre a plataforma)
HALF = 1.6                    # meia largura da plataforma (0,4 m em balanço)
NOTCH_Z = -0.4                # o vão do piso vai de x = 0 a +HALF e de NOTCH_Z até a frente
GRAB = 0.55                   # face vertical de colisão sob cada borda agarrável
GIRT = 0.14                   # altura das travessas
RAIL_H = 0.85                 # guarda-corpo
LEG_R0, LEG_R1 = 0.135, 0.115  # raio da perna roliça no pé e no topo (a colisão é a viga de 0,24)
STONE_H = 0.14                # pedra de apoio de cada perna
BELL_X = -0.75                # sino de alarme: braço por fora do guarda-corpo da frente, à esquerda
BELL_Z = 2.02


@contextlib.contextmanager
def col_only(b):
    """
    Só a colisão: a malha desenhada dentro do `with` é jogada fora. Serve para manter, com os
    mesmos números, uma chamada do kit que gera colisão e trocar o visual dela por outro.
    """
    saved = b.parts, b.detail
    b.parts, b.detail = {}, {}
    try:
        yield b
    finally:
        b.parts, b.detail = saved


def off(y):
    """Distância do centro ao eixo das pernas na altura y."""
    return BASE - LEAN * y


def leg(b, sx, sz, size=0.24):
    """
    Perna inteiriça do chão ao telhado, sobre uma pedra de apoio arredondada. A colisão continua a
    viga quadrada inclinada; a malha é um tronco roliço que afina um pouco para cima.
    """
    x, z, p = sx * BASE, sz * BASE, off(PLATE)
    with col_only(b):
        b.beam(S.DARK, (x, 0.01, z), (sx * p, PLATE, sz * p), size, size, ends=False, col=True)
    lean = (-sx * LEAN, -sz * LEAN)
    AD.stone_base(b, x, z, 0.0, STONE_H, 0.3, 0.21, n=8)
    AD.column(b, S.DARK, x, z, STONE_H - 0.04, PLATE + 0.02, LEG_R0, LEG_R1, n=10, lean=lean)
    with b.details():
        # Anel de corda no pé da perna, logo acima da pedra
        y = STONE_H + 0.08
        ring = [(x - sx * LEAN * y + (LEG_R0 + 0.012) * math.cos(a), y,
                 z - sz * LEAN * y + (LEG_R0 + 0.012) * math.sin(a))
                for a in (2 * math.pi * k / 8 for k in range(9))]
        for dy in (0.0, 0.035):
            AD.rope(b, S.THATCH, [(px, py + dy, pz) for px, py, pz in ring], 0.016, n=4)


def girts(b, top, reach=None, w=0.12):
    """Anel de travessas com o topo em `top`. `reach`: pontas passando das pernas (balanço)."""
    o = off(top - GIRT / 2)
    r = reach or o
    ends = 'xX' if reach else ''
    for s in (1, -1):
        b.box(S.DARK, (-r, top - GIRT, s * o - w / 2), (r, top, s * o + w / 2), along='x', faces='zZyY' + ends)
        b.box(S.DARK, (s * o - w / 2, top - GIRT, -r), (s * o + w / 2, top, r), along='z',
              faces='xXyY' + ends.replace('x', 'z').replace('X', 'Z'))


def lash(b, c, da, db, turns=2, r=0.014):
    """
    Amarra de corda no cruzamento de duas tábuas (direções `da` e `db`, centro `c` entre as duas):
    voltas que passam na diagonal em volta das duas, nos dois sentidos, como na amarração em X.
    """
    c, da, db = Vector(c), Vector(da).normalized(), Vector(db).normalized()
    n = da.cross(db).normalized()
    cos_t = max(-0.99, min(0.99, da.dot(db)))
    side = 0.1 / math.sqrt(1 - cos_t * cos_t)          # lado do losango onde as tábuas se cruzam
    half_a = side * math.cos(math.acos(cos_t) / 2)      # meia diagonal pelo ângulo agudo
    half_b = side * math.sin(math.acos(cos_t) / 2)
    bis_a, bis_b = (da + db).normalized(), (da - db).normalized()
    for e, f, reach in ((bis_a, bis_b, half_a), (bis_b, bis_a, half_b)):
        for k in range(turns):
            shift = f * (k - (turns - 1) / 2) * 0.026
            pts = []
            for i in range(9):
                t = 2 * math.pi * i / 8 + math.pi / 8
                cu, sn = math.cos(t), math.sin(t)
                pts.append(c + shift + e * ((reach + 0.02) * math.copysign(abs(cu) ** 0.5, cu))
                           + n * (0.08 * math.copysign(abs(sn) ** 0.5, sn)))
            AD.rope(b, S.THATCH, pts, r, n=4)


def x_braces(b, y0, y1):
    """Contraventamento em X nas quatro faces, entre dois anéis de travessas, amarrado no meio."""
    o0, o1 = off(y0), off(y1)
    t = o0 / (o0 + o1)              # o cruzamento fica no meio da face (u = 0)
    ym, om = y0 + t * (y1 - y0), o0 + t * (o1 - o0)
    for s in (1, -1):
        for k, (ua, ub) in enumerate(((-1, 1), (1, -1))):
            p0, p1 = s * (o0 + 0.07 * k - 0.035), s * (o1 + 0.07 * k - 0.035)  # uma tábua por fora da outra
            b.beam(S.DARK, (ua * o0, y0, p0), (ub * o1, y1, p1), 0.06, 0.1, ends=False)
            b.beam(S.DARK, (p0, y0, ua * o0), (p1, y1, ub * o1), 0.06, 0.1, ends=False)
        with b.details():
            dy, dn = y1 - y0, s * (o1 - o0)
            lash(b, (0, ym, s * om), (o0 + o1, dy, dn), (-(o0 + o1), dy, dn))
            lash(b, (s * om, ym, 0), (dn, dy, o0 + o1), (dn, dy, -(o0 + o1)))


def knee_braces(b, y0, y1, run=0.7):
    """Mãos-francesas nos cantos do vão do chão (deixam a passagem livre)."""
    o0, o1 = off(y0), off(y1)
    for s in (1, -1):
        for u in (1, -1):
            b.beam(S.DARK, (u * o0, y0, s * o0), (u * (o1 - run), y1, s * o1), 0.07, 0.1, ends=False)
            b.beam(S.DARK, (s * o0, y0, u * o0), (s * o1, y1, u * (o1 - run)), 0.07, 0.1, ends=False)


def deck_struts(b, y0, y1, reach):
    """Escoras das pernas até as pontas das travessas que seguram o balanço da plataforma."""
    o0, o1 = off(y0), off(y1)
    for s in (1, -1):
        for u in (1, -1):
            b.beam(S.DARK, (u * o0, y0, s * o0), (u * reach, y1, s * o1), 0.07, 0.09, ends=False)
            b.beam(S.DARK, (s * o0, y0, u * o0), (s * o1, y1, u * reach), 0.07, 0.09, ends=False)


def railing(b, runs, posts, y):
    """
    Guarda-corpo: pilaretes redondos com tampa, corrimão chanfrado, uma vara no meio e uma saia de
    tábuas por fora, embaixo; colisão fina por trecho (a mesma de antes).
    """
    for x, z in posts:
        AD.column(b, S.DARK, x, z, y, y + RAIL_H + 0.05, 0.055, n=8)
        with b.details():
            AD.lathe(b, S.DARK, x, z, [(0.07, y + RAIL_H + 0.05), (0.075, y + RAIL_H + 0.08), (0.0, y + RAIL_H + 0.15)],
                     n=8, caps='y', sharp=(1,))
    for (ax, az), (bx, bz) in runs:
        AD.chamfer_beam(b, S.DARK, (ax, y + RAIL_H, az), (bx, y + RAIL_H, bz), 0.09, 0.07)
        AD.rope(b, S.WOOD, [(ax, y + RAIL_H * 0.5, az), (bx, y + RAIL_H * 0.5, bz)], 0.028, n=6)
        # Saia de tábuas, do lado de fora dos pilaretes (fora de onde a Nagi anda)
        d = Vector((bx - ax, 0, bz - az)).normalized()
        nrm = Vector((d.z, 0, -d.x))
        if nrm.dot(Vector(((ax + bx) / 2, 0, (az + bz) / 2))) < 0:
            nrm = -nrm
        a = Vector((ax, 0, az)) + nrm * 0.075 - d * 0.04
        c = Vector((bx, 0, bz)) + nrm * 0.075 + d * 0.04
        lo, hi = a - nrm * 0.012, c + nrm * 0.012
        b.box(S.WOOD, (min(lo.x, hi.x), y - 0.1, min(lo.z, hi.z)), (max(lo.x, hi.x), y + 0.36, max(lo.z, hi.z)),
              along='x' if abs(d.x) > 0.5 else 'z', faces='xXzZY')
        # Colisão: prisma de planta triangular (8 triângulos), com a face plana para dentro
        nx, nz = (bz - az), -(bx - ax)
        k = 0.06 / math.hypot(nx, nz) * (1 if nx * (ax + bx) + nz * (az + bz) > 0 else -1)
        nx, nz = nx * k, nz * k   # 6 cm para fora da plataforma
        b.col_prism([(ax - nx, az - nz), (bx - nx, bz - nz), ((ax + bx) / 2 + nx, (az + bz) / 2 + nz)], y, y + RAIL_H)


def ladder(b, x, foot_z, rest, top_y, half=0.22, step=0.45):
    """Escada de mão de varas roliças encostada no ponto `rest` = (y, z). Só enfeite: sem colisão."""
    slope = (foot_z - rest[1]) / rest[0]

    def z(y):
        return foot_z - slope * y

    for s in (1, -1):
        AD.rope(b, S.WOOD, [(x + s * half, 0.0, z(0.0)), (x + s * half, top_y, z(top_y))], 0.04, n=6, caps=True)
    y = 0.4
    while y < top_y - 0.2:   # degraus fora do `_detail`: de longe a escada ainda é escada
        AD.rope(b, S.WOOD, [(x - half - 0.05, y, z(y)), (x + half + 0.05, y, z(y))], 0.024, n=5, caps=True)
        y += step
    with b.details():
        # Amarra da escada na travessa onde ela encosta
        for s in (1, -1):
            yy = rest[0]
            c = Vector((x + s * half, yy, z(yy)))
            for dy in (-0.03, 0.03):
                AD.rope(b, S.THATCH, [c + Vector((0.052 * math.cos(a), dy, 0.052 * math.sin(a)))
                                      for a in (2 * math.pi * k / 8 for k in range(9))], 0.012, n=4)


def alarm_bell(b, y_arm):
    """
    Sino de alarme (hanshō) num braço preso por fora da borda da frente da plataforma, à esquerda:
    um montante encostado na borda, o braço saindo para a frente com a mão-francesa, o sino e o
    malho pendurados. Tudo fica por fora do guarda-corpo, fora de onde a Nagi anda.
    """
    zp = HALF + 0.1                       # montante encostado na saia do guarda-corpo
    y0 = DECK - 0.45
    AD.chamfer_beam(b, S.DARK, (BELL_X, y0, zp), (BELL_X, y_arm + 0.06, zp), 0.08, 0.08)
    AD.chamfer_beam(b, S.DARK, (BELL_X, y_arm, zp - 0.04), (BELL_X, y_arm, BELL_Z + 0.12), 0.07, 0.09)
    yb = y_arm - 0.125                    # o corpo do sino fica fora do `_detail` (aparece de longe)
    AD.lathe(b, S.BRONZE, BELL_X, BELL_Z,
             [(0.0, yb), (0.035, yb - 0.005), (0.06, yb - 0.03), (0.1, yb - 0.06), (0.115, yb - 0.16),
              (0.12, yb - 0.26), (0.135, yb - 0.3), (0.135, yb - 0.32), (0.11, yb - 0.32)],
             n=12, sharp=(3, 6, 7))
    with b.details():
        b.beam(S.DARK, (BELL_X, y_arm - 0.42, zp), (BELL_X, y_arm - 0.02, zp + 0.3), 0.05, 0.06)
        for yy in (DECK - 0.05, DECK + RAIL_H - 0.05):   # amarras do montante na borda e no corrimão
            ring = [(BELL_X + 0.06 * math.cos(a), yy, zp + 0.06 * math.sin(a))
                    for a in (2 * math.pi * k / 8 for k in range(9))]
            AD.rope(b, S.THATCH, ring, 0.013, n=4)
        # Gancho, alça e o corpo de bronze do sino
        top = y_arm - 0.045
        b.box(S.BRONZE, (BELL_X - 0.01, top - 0.08, BELL_Z - 0.01), (BELL_X + 0.01, top, BELL_Z + 0.01), faces='xXzZ')
        for yy in (yb - 0.11, yb - 0.21):                # cintas em relevo
            AD.lathe(b, S.BRONZE, BELL_X, BELL_Z, [(0.112, yy), (0.126, yy + 0.008), (0.126, yy + 0.022), (0.112, yy + 0.03)],
                     n=12, sharp=(1, 2))
        # Malho de madeira pendurado na ponta do braço, ao lado do sino
        mx, mz = BELL_X + 0.17, BELL_Z + 0.08
        b.box(S.THATCH, (mx - 0.006, y_arm - 0.3, mz - 0.006), (mx + 0.006, y_arm - 0.04, mz + 0.006), faces='xXzZ')
        AD.rope(b, S.WOOD, [(mx, y_arm - 0.3, mz), (mx, y_arm - 0.62, mz)], 0.018, n=5, caps=True)
        AD.rope(b, S.DARK, [(mx - 0.08, y_arm - 0.66, mz), (mx + 0.08, y_arm - 0.66, mz)], 0.045, n=6, caps=True)


def flag(b, x, y_top, z, w=0.78, h=0.5):
    """
    Bandeirinha de pano índigo no mastro de bambu, ondulando para +x, dos dois lados, com o
    sinal da vigia (círculo branco com traços escuros de um ideograma inventado) nas duas faces.
    """
    nu, nv = 6, 2

    def P(i, j, side):
        u, v = w * i / nu, h * j / nv
        wave = 0.06 * math.sin(math.pi * 1.6 * u / w) * (u / w)
        return (x + 0.03 + u, y_top - h + v - 0.04 * (u / w), z + wave + side * 0.003)

    # Fora do `_detail`: a bandeira é parte da silhueta
    for side in (1, -1):
        Pm = [[P(i, j, side) for j in range(nv + 1)] for i in range(nu + 1)]
        UV = [[(w * i / nu / S.TILE_M, h * j / nv / S.TILE_M) for j in range(nv + 1)] for i in range(nu + 1)]
        AD.grid(b, S.CLOTH, Pm, UV, inside=(x + w / 2, y_top - h / 2, z - side * 2))
        # sinal: disco de papel e um traço escuro, rente ao pano
        cu, cv, rr = w * 0.45, h * 0.5, h * 0.27
        wave = 0.06 * math.sin(math.pi * 1.6 * cu / w) * (cu / w)
        cz = z + wave + side * 0.008
        cy = y_top - h + cv - 0.04 * (cu / w)
        disc = [(x + 0.03 + cu + rr * math.cos(2 * math.pi * k / 10), cy + rr * math.sin(2 * math.pi * k / 10), cz)
                for k in range(10)]
        for k in range(10):   # leque de triângulos (b.quad aceita 3 ou 4 pontos)
            b.quad(S.PAPER, [(x + 0.03 + cu, cy, cz), disc[k], disc[(k + 1) % 10]], out=(0, 0, side))
        sz = cz + side * 0.003
        # Traços de "ideograma" inventado, pintados no círculo: uma haste com a barra no alto e
        # dois pingos soltos embaixo, um de cada lado
        ox = x + 0.03 + cu

        def stroke(x0, y0, x1, y1, w0, w1):
            ux, uy = x1 - x0, y1 - y0
            ln = math.hypot(ux, uy)
            px, py = -uy / ln, ux / ln
            b.quad(S.DARK, [(ox + x0 - px * w0, cy + y0 - py * w0, sz), (ox + x1 - px * w1, cy + y1 - py * w1, sz),
                            (ox + x1 + px * w1, cy + y1 + py * w1, sz), (ox + x0 + px * w0, cy + y0 + py * w0, sz)],
                   out=(0, 0, side))

        stroke(0.0, -rr * 0.72, -0.01, rr * 0.74, 0.019, 0.012)
        stroke(-rr * 0.5, rr * 0.3, rr * 0.5, rr * 0.4, 0.014, 0.012)
        stroke(-rr * 0.38, -rr * 0.05, -rr * 0.5, -rr * 0.32, 0.017, 0.009)
        stroke(rr * 0.36, -rr * 0.02, rr * 0.5, -rr * 0.3, 0.017, 0.009)


def finial(b, top):
    """Arremate da ponta do telhado de palha: tampa de casca amarrada e o mastro de bambu."""
    AD.lathe(b, S.DARK, 0, 0, [(0.2, top - 0.16), (0.17, top + 0.04), (0.1, top + 0.14), (0.0, top + 0.18)], n=8,
             caps='y')
    mast = top + 1.6
    AD.column(b, S.BAMBOO, 0, 0, top + 0.1, mast, 0.03, 0.022, n=6)
    with b.details():
        for yy in (top - 0.08, top + 0.0):   # amarras de corda na tampa
            AD.lathe(b, S.THATCH, 0, 0, [(0.205 - (yy - top + 0.16) * 0.15, yy), (0.215 - (yy - top + 0.16) * 0.15, yy + 0.02),
                                         (0.205 - (yy - top + 0.18) * 0.15, yy + 0.04)], n=8)
        for k in range(4):                   # nós do bambu
            yy = top + 0.4 + 0.3 * k
            AD.lathe(b, S.BAMBOO, 0, 0, [(0.03, yy - 0.01), (0.034, yy), (0.03, yy + 0.01)], n=6)
        AD.lathe(b, S.DARK, 0, 0, [(0.03, mast), (0.04, mast + 0.03), (0.0, mast + 0.08)], n=6, caps='y')
    flag(b, 0.0, mast - 0.05, 0.0)


def build():
    b = Building('watchtower')

    # --- estrutura: pernas, travessas, contraventamento ---
    for sx in (1, -1):
        for sz in (1, -1):
            leg(b, sx, sz)
    floor1, floor2, floor3 = L1 - 0.08, L2 - 0.08, DECK - 0.1   # face de baixo das tábuas
    girts(b, floor1)
    girts(b, floor2)
    girts(b, floor3, reach=HALF)
    knee_braces(b, 1.7, floor1 - GIRT)
    x_braces(b, floor1, floor2 - GIRT)
    x_braces(b, floor2, floor3 - GIRT)
    deck_struts(b, floor3 - 0.75, floor3 - GIRT / 2, HALF - 0.08)

    # --- patamar 1: metade oeste; borda agarrável em x = 0 ---
    o = off(L1) + 0.06
    b.box(S.WOOD, (-o, floor1, -o), (0, L1, o), along='x')
    b.box(S.DARK, (-0.06, floor1 - 0.22, -o), (0.06, floor1, o), along='z', faces='xXy')
    b.col_box((-o, L1 - 0.45, -o), (0, L1, o))   # 0,45: sobram 2,25 m para passar por baixo

    # --- patamar 2: frente à direita, debaixo do vão da plataforma; bordas em x = 0 e z = NOTCH_Z ---
    o = off(L2) + 0.06
    b.box(S.WOOD, (0, floor2, NOTCH_Z), (o, L2, o), along='x')
    b.box(S.DARK, (-0.06, floor2 - 0.22, -o), (0.06, floor2, o), along='z', faces='xXyY')
    b.box(S.DARK, (0.06, floor2 - 0.22, NOTCH_Z - 0.06), (o, floor2, NOTCH_Z + 0.06), along='x', faces='zZyY')
    b.col_box((0, L2 - GRAB, NOTCH_Z), (o, L2, o))

    # --- plataforma em L (o canto da frente à direita é o vão por onde se sobe) ---
    b.box(S.WOOD, (-HALF, floor3, -HALF), (0, DECK, HALF), along='x')
    b.box(S.WOOD, (0, floor3, -HALF), (HALF, DECK, NOTCH_Z), along='x', faces='XyYzZ')
    b.box(S.DARK, (-0.06, floor3 - 0.22, -HALF), (0.06, floor3, HALF), along='z', faces='xXyzZ')
    b.box(S.DARK, (0.06, floor3 - 0.22, NOTCH_Z - 0.06), (HALF, floor3, NOTCH_Z + 0.06), along='x', faces='zZyX')
    # Tábua de borda escura em volta do piso (rente ao topo, 3 cm para fora)
    e = HALF + 0.03
    for lo, hi, along in (((-e, floor3 - 0.04, -e), (-HALF, DECK, e), 'z'),
                          ((-e, floor3 - 0.04, -e), (e, DECK, -HALF), 'x'),
                          ((-e, floor3 - 0.04, HALF), (0, DECK, e), 'x'),
                          ((HALF, floor3 - 0.04, -e), (e, DECK, NOTCH_Z), 'z')):
        b.box(S.DARK, lo, hi, along=along, faces='xXzZyY')
    # Colisão em dois sólidos, ambos com a face de GRAB: as duas bordas do vão são agarráveis
    b.col_box((-HALF, DECK - GRAB, -HALF), (0, DECK, HALF))
    b.col_box((0, DECK - GRAB, -HALF), (HALF, DECK, NOTCH_Z))

    r = HALF - 0.06
    railing(b, y=DECK,
            runs=[((-r, -r), (-r, r)), ((-r, r), (-0.05, r)), ((-r, -r), (r, -r)), ((r, -r), (r, NOTCH_Z - 0.05))],
            posts=[(-r, -r), (-r, 0), (-r, r), (-0.05, r), (0, -r), (r, -r), (r, NOTCH_Z - 0.05)])

    # --- telhado de palha em quatro águas sobre as pernas ---
    p = off(PLATE)
    for s in (1, -1):
        b.box(S.DARK, (-p, PLATE - GIRT, s * p - 0.06), (p, PLATE, s * p + 0.06), along='x', faces='zZy')
        b.box(S.DARK, (s * p - 0.06, PLATE - GIRT, -p), (s * p + 0.06, PLATE, p), along='z', faces='xXy')
    b.quad(S.WOOD, [(-p, PLATE - 0.01, -p), (p, PLATE - 0.01, -p), (p, PLATE - 0.01, p), (-p, PLATE - 0.01, p)],
           out=(0, -1, 0))   # forro: de baixo não se vê o céu
    roof = b.roof((-p, -p, p, p), PLATE, S.ROOF_THATCH, hip=1.0, pitch=math.radians(33), overhang=0.5,
                  thickness=0.26, col=False, detail=True)
    # Colisão do telhado: uma tampa na altura do topo das pernas (o kit poria uma laje no beiral,
    # mais baixa que a cabeça de quem está na plataforma)
    e = roof['half'][0]
    b.col_box((-e, PLATE, -e), (e, PLATE + 0.4, e))
    finial(b, roof['ridge_y'])

    # --- sino de alarme por fora do guarda-corpo da frente ---
    alarm_bell(b, roof['eave_y'] - 0.32)

    # --- escada de mão encostada na travessa da frente, subindo pelo vão ---
    rest_y = floor3 - GIRT / 2
    ladder(b, 0.62, 2.75, (rest_y, off(rest_y) + 0.12), DECK + 0.8)
    return b


CLOSE = [
    ('top', dict(az=-30, el=8, center=(-0.3, 7.3, 1.2), size=3.4)),
    ('brace', dict(az=0, el=4, center=(0.0, 3.5, 1.4), size=1.8)),
    ('base', dict(az=35, el=12, center=(1.4, 0.7, 1.4), size=2.0)),
    ('flag', dict(az=-20, el=6, center=(0.35, 10.2, 0.0), size=1.6)),
]
finish(build(), budget=8000, closeups=CLOSE)
