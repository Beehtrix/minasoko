"""
Armazém (kura): bloco alto de reboco branco sobre base de pedra, com a parede de baixo em namako,
porta pesada entre folhas grossas de reboco abertas, alpendre de telha na entrada, janelinhas no
alto e telhado de telha de duas águas com a empena para a frente. Um telheiro de tábuas encostado
na lateral direita é o caminho da Nagi para o telhado principal.

Kit 2 (detalhado): parede de baixo em namako (placas de telha cinza com as juntas brancas em
relevo, na diagonal, dentro de uma moldura de reboco) com a pingadeira de reboco e telha por cima;
cantos de reboco grosso e a cornija de reboco em três degraus no topo das paredes; porta com o
batente em três quadros recuados, as folhas grossas de reboco em degraus e as ferragens de ferro
(cintas, cravos, fechadura com argola); janelinhas com moldura em degraus, barras de ferro,
portinholas grossas de reboco e, onde ninguém anda por baixo, um telhadinho de telha; fileiras de
ganchos de ferro (orekugi) nas paredes; o brasão da família (flor de ameixa de cinco pétalas) em
relevo na empena da frente; telhado com as telhas redondas modeladas, os discos do beiral, a
cumeeira em camadas com as telhas de demônio, o gegyo e o beiral de reboco (tábua, forro e caibros
rebocados, como no kura); alpendre com telhas redondas, caibros e pilares redondos sobre pedras;
barris torneados com aros. A colisão é a mesma de antes.

Planta: 2 vãos de frente por 3 de fundo (a cumeeira corre para o fundo), para o beiral do telhado
principal ficar sobre a lateral onde o telheiro encosta.

Por onde a Nagi anda: na borda da base de pedra, na escada, no alpendre e no telheiro (telhados com
colisão). O que fica nas paredes ao alcance dela (folhas da porta, portinholas, ganchos) sai no
máximo ~0,17 m da parede, como as folhas da versão anterior; os telhadinhos das janelas ficam só
nas paredes sem telhado embaixo (fundos e esquerda).

Rodar:  blender -b -P tools/blender/build-storehouse-kura.py   (ou: npm run assets:build -- storehouse-kura)
Gera:   assets-src/storehouse-kura.blend, frontend/public/assets/models/storehouse-kura.glb,
        docs/previews/storehouse-kura.png (e os closes storehouse-kura-*.png)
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
HX, HZ = K, 1.5 * K                # meia largura (2 vãos) e meia profundidade (3 vãos) das paredes
FOOT = 0.5                         # altura da base de pedra
PLATE = 4.9                        # topo das paredes (dois andares)
BAND = FOOT + 1.2                  # topo da parede de namako
DOOR_W, DOOR_H = 1.3, 2.0          # porta
PORCH_TOP, PORCH_RUN = 3.25, 1.35  # alpendre: topo na parede e quanto avança (aba a ~2,9 m do chão)
# Telheiro lateral (direita): corpo de x = HX até HX + SHED_W, de SHED_Z0 a SHED_Z1
SHED_W, SHED_Z0, SHED_Z1 = 2.3, -2.2, 0.4
# Topo do telhado do telheiro na parede e caimento (raso): a aba dele fica a ~2,35 m do chão e a aba
# do telhado principal de 2,4 a 2,65 m acima das tábuas, as duas na faixa em que a Nagi se pendura
SHED_TOP = 2.77
SHED_PITCH = math.radians(10)

CORNER = 0.22                      # cantos de reboco grosso (os pilares do frame, rebocados)
C_IN = CORNER / 2                  # quanto o canto sai de cada parede
CORNICE = ((0.05, 0.36), (0.1, 0.24), (0.15, 0.12))   # cornija: (quanto sai, altura) de cada degrau
WIN_Y = 3.45                       # pé das janelinhas das laterais e dos fundos
WIN_FRONT_Y = 3.62
LEAF_W = 0.8                       # folhas da porta: metade da abertura mais os degraus do batente                 # pé da janelinha da frente (acima do arremate do alpendre)

# Lado de fora de cada parede e o eixo que corre ao longo dela
OUT = {'front': Vector((0, 0, 1)), 'back': Vector((0, 0, -1)), 'right': Vector((1, 0, 0)), 'left': Vector((-1, 0, 0))}
ALONG = {'front': Vector((1, 0, 0)), 'back': Vector((1, 0, 0)), 'right': Vector((0, 0, 1)), 'left': Vector((0, 0, 1))}


def wp(side, u, y, d=0.0):
    """Ponto na parede `side`: `u` ao longo dela (x na frente e nos fundos, z nas laterais), altura y, `d` para fora."""
    return {'front': Vector((u, y, HZ + d)), 'back': Vector((u, y, -HZ - d)),
            'right': Vector((HX + d, y, u)), 'left': Vector((-HX - d, y, u))}[side]


def wall_box(b, mat, side, u0, u1, y0, y1, d0, d1, along=None, faces=None):
    """Caixa encostada numa parede do corpo principal, de d0 a d1 para fora (sem a face de trás)."""
    p, q = wp(side, u0, y0, d0), wp(side, u1, y1, d1)
    lo = tuple(min(a, c) for a, c in zip(p, q))
    hi = tuple(max(a, c) for a, c in zip(p, q))
    hidden = {'front': 'z', 'back': 'Z', 'right': 'x', 'left': 'X'}[side]
    if along is None:
        along = 'x' if side in ('front', 'back') else 'z'
    b.box(mat, lo, hi, along=along, faces=faces or 'xXyYzZ'.replace(hidden, ''))


def side_box(b, mat, side, u0, u1, y0, y1, depth, along=None):
    """Caixa encostada numa parede, saindo `depth` para fora."""
    wall_box(b, mat, side, u0, u1, y0, y1, 0.0, depth, along=along)


# =================== parede de namako ===================
def joint(b, side, a, c, w0=0.03, w1=0.012, h=0.02):
    """Junta de reboco em relevo (namako) de a = (u, y) a c na parede: dois chanfros e o topo."""
    (ua, ya), (uc, yc) = a, c
    L = math.hypot(uc - ua, yc - ya)
    nu, ny = -(yc - ya) / L, (uc - ua) / L

    def P(t, off, d):
        return wp(side, ua + (uc - ua) * t + nu * off, ya + (yc - ya) * t + ny * off, d)

    across = P(0, 1, 0) - P(0, 0, 0)
    o = OUT[side]
    for (o0, d0), (o1, d1), hint in (((-w0, 0.003), (-w1, h), o - across), ((-w1, h), (w1, h), o),
                                     ((w1, h), (w0, 0.003), o + across)):
        b.quad(S.PLASTER, [P(0, o0, d0), P(1, o0, d0), P(1, o1, d1), P(0, o1, d1)], out=hint)


def namako(b, side, u0, u1, y0, y1, s=0.3, fw=0.05):
    """
    Painel de namako de u0 a u1 e y0 a y1 (a parede embaixo é de telha lisa cinza): moldura de
    reboco e as juntas brancas em relevo nas duas diagonais, a cada `s` metros.
    """
    if u1 - u0 < 2 * fw + 0.05:
        return
    with b.details():
        wall_box(b, S.PLASTER, side, u0, u1, y1 - fw, y1, 0, 0.028)
        wall_box(b, S.PLASTER, side, u0, u1, y0, y0 + fw, 0, 0.028)
        for ua, ub in ((u0, u0 + fw), (u1 - fw, u1)):
            wall_box(b, S.PLASTER, side, ua, ub, y0 + fw, y1 - fw, 0, 0.028, along='y')
        ya, yb, ua, ub = y0 + fw, y1 - fw, u0 + fw, u1 - fw
        H, mid = yb - ya, (ua + ub) / 2
        for dsg in (1, -1):
            cmin, cmax = (ua - H, ub) if dsg > 0 else (ua, ub + H)
            for k in range(math.ceil((cmin - mid) / s), math.floor((cmax - mid) / s) + 1):
                c = mid + k * s
                lo, hi = (ya + (ua - c), ya + (ub - c)) if dsg > 0 else (ya + (c - ub), ya + (c - ua))
                lo, hi = max(lo, ya), min(hi, yb)
                if hi - lo < 0.03:
                    continue
                joint(b, side, (c + dsg * (lo - ya), lo), (c + dsg * (hi - ya), hi))


# =================== telhadinhos ===================
def tile_hood(b, side, u0, u1, y_wall, run, tan, th, rafters=0, cap=True):
    """
    Telhadinho de uma água encostado na parede `side`, de u0 a u1, com o topo em `y_wall` na parede
    e descendo `run` para fora: telha lisa, forro e tábua escuros, arremate na parede e, no detalhe,
    as telhas redondas com os discos, o rolo nas pontas e `rafters` caibros debaixo do forro.
    """
    y_low = y_wall - tan * run
    o = OUT[side]
    corners = [wp(side, u0, y_low, run), wp(side, u1, y_low, run), wp(side, u1, y_wall, 0), wp(side, u0, y_wall, 0)]
    b.quad(S.TILE, corners, out=o + Vector((0, 3, 0)))
    b.quad(S.DARK, [p - Vector((0, th, 0)) for p in corners], out=(0, -1, 0))
    b.quad(S.DARK, [corners[0], corners[1], corners[1] - Vector((0, th, 0)), corners[0] - Vector((0, th, 0))], out=o)
    for u, sgn in ((u0, -1), (u1, 1)):
        side_dir = ALONG[side] * sgn
        b.quad(S.DARK, [wp(side, u, y_low, run), wp(side, u, y_wall, 0), wp(side, u, y_wall - th, 0),
                        wp(side, u, y_low - th, run)], out=side_dir)
    if cap:   # arremate na parede: telha lisa e o rolo por cima
        wall_box(b, S.TILE, side, u0, u1, y_wall - 0.05, y_wall + 0.05, 0, 0.17)
        AD.rope(b, S.TILE, [wp(side, u0 + 0.02, y_wall + 0.05, 0.08), wp(side, u1 - 0.02, y_wall + 0.05, 0.08)],
                0.05, n=5, caps=True)

    with b.details():
        along = (wp(side, 0, y_wall, 0) - wp(side, 0, y_low, run)).normalized()
        across = ALONG[side].copy()
        nrm = across.cross(along).normalized()
        if nrm.y < 0:
            across, nrm = -across, -nrm
        r, pitch = S.TILE_R * 0.9, S.TILE_PITCH * 0.9
        mid = (u0 + u1) / 2
        n_side = int(((u1 - u0) / 2 - r * 1.8) / pitch + 0.5)
        d_in = 0.15 if cap else 0.06
        for k in range(-n_side, n_side):
            u = mid + pitch * (k + 0.5)
            stations = [(wp(side, u, y_wall - tan * d, d), along, across, nrm) for d in (run, d_in)]
            AD.half_roll(b, S.TILE, stations, r, end_disc=r * 1.25)
        for u, sgn in ((u0, 1), (u1, -1)):   # rolo de telha nas duas pontas
            ue = u + sgn * 0.06
            AD.rope(b, S.TILE, [wp(side, ue, y_low + 0.04, run + 0.02), wp(side, ue, y_wall + 0.03, d_in)], 0.065,
                    n=5, caps=True)
        w, h = 0.06, 0.07
        down = Vector((0, h / 2 + 0.005, 0))
        for i in range(rafters):
            u = u0 + 0.12 + i * (u1 - u0 - 0.24) / max(1, rafters - 1)
            a = wp(side, u, y_wall - th - tan * 0.02, 0.02) - down
            c = wp(side, u, y_low - th + tan * 0.04, run - 0.04) - down
            b.beam(S.DARK, a, c, w, h)


def shed_roof(b, preset, wall, span, y_top, run, direction, plate_y, tiled=False, **over):
    """
    Telhado de uma água (não existe no kit): encosta numa parede na coordenada `wall`, ocupa `span`
    = (s0, s1) ao longo dela e desce `run` metros na direção '+x' ou '+z' a partir de `y_top`.
    Colisão igual à de `roof`: aba plana no beiral (laje com FASCIA de altura) e uma rampa daí até
    a parede. Entra em `b.roofs` para sair no relatório. `tiled`: a malha é a do telhadinho de telha
    (tile_hood, na parede da frente); a colisão não muda.
    """
    o = dict(preset)
    o.update(over)
    th, tan = o['thickness'], math.tan(o['pitch'])
    s0, s1 = span
    y_low = y_top - tan * run

    def P(d, s, y):
        return (wall + d, y, s) if direction == '+x' else (s, y, wall + d)

    out = (1, 0, 0) if direction == '+x' else (0, 0, 1)
    side = (0, 0, 1) if direction == '+x' else (1, 0, 0)
    arc = math.hypot(run, tan * run)
    if tiled:
        tile_hood(b, 'front', s0, s1, y_top, run, tan, th, rafters=9)
    else:
        uvs = [(s0 / T, arc / T), (s1 / T, arc / T), (s1 / T, 0), (s0 / T, 0)]
        b.quad(o['mat'], [P(0, s0, y_top), P(0, s1, y_top), P(run, s1, y_low), P(run, s0, y_low)], uvs, (0, 1, 0))
        b.quad(o['soffit_mat'], [P(0, s0, y_top - th), P(0, s1, y_top - th), P(run, s1, y_low - th),
                                 P(run, s0, y_low - th)], uvs, (0, -1, 0))
        b.quad(o.get('edge_mat', o['mat']), [P(run, s0, y_low), P(run, s1, y_low), P(run, s1, y_low - th),
                                             P(run, s0, y_low - th)],
               [(s0 / T, th / T), (s1 / T, th / T), (s1 / T, 0), (s0 / T, 0)], out)
        for s, sign in ((s0, -1), (s1, 1)):
            b.quad(o['ridge_mat'], [P(0, s, y_top), P(run, s, y_low), P(run, s, y_low - th), P(0, s, y_top - th)],
                   [(0, 0), (0, arc / T), (th / T, arc / T), (th / T, 0)], tuple(c * sign for c in side))

    lip = min(o.get('lip', 0.9), run * 0.6)
    lip_y = y_low + tan * lip / 2
    b.col_box(P(0, s0, lip_y - FASCIA), P(run, s1, lip_y))
    b.col_ramp(P(0, (s0 + s1) / 2, y_top), direction, s1 - s0, run - lip, bottom_y=lip_y)
    info = dict(eave_y=y_low, lip_y=lip_y, ridge_y=y_top, plate_y=plate_y, th=th, tan=tan)
    b.roofs.append(info)
    return info


# =================== janelas, porta, brasão, ganchos ===================
def stepped_frame(b, side, u0, u1, y0, y1, steps, bottom=True):
    """
    Moldura de reboco em degraus em volta da abertura (u0..u1, y0..y1): cada degrau = (recuo da
    abertura, largura, quanto sai da parede); o de fora sai mais.
    """
    for e, f, d in steps:
        a0, a1 = u0 - e - f, u1 + e + f
        wall_box(b, S.PLASTER, side, a0, a1, y1 + e, y1 + e + f, 0, d)
        if bottom:
            wall_box(b, S.PLASTER, side, a0, a1, y0 - e - f, y0 - e, 0, d)
        yb = y0 - e if bottom else y0
        wall_box(b, S.PLASTER, side, a0, u0 - e, yb, y1 + e, 0, d, along='y')
        wall_box(b, S.PLASTER, side, u1 + e, a1, yb, y1 + e, 0, d, along='y')


def thick_leaf(b, side, u0, u1, y0, y1, layers=((0.0, 0.07), (0.035, 0.11), (0.07, 0.15))):
    """Folha grossa de reboco aberta contra a parede, com as bordas em degraus: (recuo, quanto sai)."""
    for e, d in layers:
        wall_box(b, S.PLASTER, side, u0 + e, u1 - e, y0 + e, y1 - e, 0, d)


def kura_window(b, side, u, y0, w=0.62, h=0.62, shutters=True, hood=False, bars=4):
    """
    Janelinha de kura: fundo escuro, moldura de reboco em dois degraus, barras de ferro, as duas
    portinholas grossas de reboco abertas e, se `hood`, um telhadinho de telha por cima.
    """
    u0, u1, y1 = u - w / 2, u + w / 2, y0 + h
    b.quad(S.DARK, [wp(side, u0, y0, 0.01), wp(side, u1, y0, 0.01), wp(side, u1, y1, 0.01), wp(side, u0, y1, 0.01)],
           out=OUT[side])
    stepped_frame(b, side, u0, u1, y0, y1, ((0.0, 0.07, 0.06), (0.07, 0.07, 0.1)))
    with b.details():
        for i in range(bars):
            p = wp(side, u0 + w * (i + 0.5) / bars, 0, 0.035)
            AD.column(b, S.BRONZE, p.x, p.z, y0, y1, 0.016, n=6)
        wall_box(b, S.BRONZE, side, u0, u1, y0 + h * 0.5 - 0.015, y0 + h * 0.5 + 0.015, 0.02, 0.05)
    if shutters:
        lw = w / 2 + 0.05
        for a in (u0 - 0.15 - lw, u1 + 0.15):
            thick_leaf(b, side, a, a + lw, y0 - 0.1, y1 + 0.1, layers=((0.0, 0.06), (0.03, 0.09), (0.06, 0.12)))
        with b.details():   # dobradiças de ferro na borda de dentro de cada portinhola
            for a, c in ((u0 - 0.15 - 0.05, u0 - 0.15), (u1 + 0.15, u1 + 0.2)):
                for yh in (y0 + 0.02, y1 - 0.08):
                    wall_box(b, S.BRONZE, side, a - 0.06, c + 0.06, yh, yh + 0.06, 0.0, 0.125)
    if hood:
        tile_hood(b, side, u0 - 0.32, u1 + 0.32, y1 + 0.14 + 0.24, 0.32, math.tan(math.radians(26)), 0.06)


def vent(b, side, u, y0, w=0.36, h=0.36):
    """Respiro da empena: fundo escuro, moldura em degraus e três barras de ferro."""
    u0, u1, y1 = u - w / 2, u + w / 2, y0 + h
    b.quad(S.DARK, [wp(side, u0, y0, 0.01), wp(side, u1, y0, 0.01), wp(side, u1, y1, 0.01), wp(side, u0, y1, 0.01)],
           out=OUT[side])
    stepped_frame(b, side, u0, u1, y0, y1, ((0.0, 0.05, 0.05), (0.05, 0.05, 0.09)))
    with b.details():
        for i in range(3):
            p = wp(side, u0 + w * (i + 0.5) / 3, 0, 0.03)
            AD.column(b, S.BRONZE, p.x, p.z, y0, y1, 0.014, n=6)


def disc(r, n, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * (k + 0.5) / n), cy + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]


def mon(b, side, y):
    """
    Brasão da família em relevo na empena: aro de reboco, disco escuro e a flor de ameixa (ume) de
    cinco pétalas redondas em reboco branco, sobre o disco de telha cinza.
    """
    o = OUT[side]
    U = ALONG[side] if side in ('front', 'right') else -ALONG[side]
    for mat, prof, d0, d1 in ((S.PLASTER, disc(0.31, 16), 0.0, 0.025), (S.TILE, disc(0.26, 16), 0.0, 0.045)):
        AD.extrude(b, mat, prof, wp(side, 0, y, (d0 + d1) / 2), U, (0, 1, 0), d1 - d0)
    for k in range(5):
        a = math.pi / 2 + 2 * math.pi * k / 5
        AD.extrude(b, S.PLASTER, disc(0.077, 10, 0.118 * math.cos(a), 0.118 * math.sin(a)),
                   wp(side, 0, y, 0.06), U, (0, 1, 0), 0.03)
    AD.extrude(b, S.TILE, disc(0.04, 8), wp(side, 0, y, 0.08), U, (0, 1, 0), 0.02)
    with b.details():   # estames: cinco pontinhos de reboco em volta do miolo
        for k in range(5):
            a = math.pi / 2 + math.pi / 5 + 2 * math.pi * k / 5
            AD.extrude(b, S.PLASTER, disc(0.014, 5, 0.062 * math.cos(a), 0.062 * math.sin(a)),
                       wp(side, 0, y, 0.085), U, (0, 1, 0), 0.015, caps=True)
    return o


def hook(b, side, u, y):
    """Gancho de ferro (orekugi) cravado na parede: haste para fora e a ponta virada para cima."""
    wall_box(b, S.BRONZE, side, u - 0.014, u + 0.014, y - 0.014, y + 0.014, 0.0, 0.1, faces=None)
    wall_box(b, S.BRONZE, side, u - 0.013, u + 0.013, y + 0.014, y + 0.075, 0.072, 0.098, along='y')


def heavy_door(b):
    """
    Porta do kura: batente de reboco em três quadros recuados, porta de tábuas com cintas, cravos e a
    fechadura de ferro, e as duas folhas grossas de reboco abertas contra a parede.
    """
    top = FOOT + DOOR_H
    e0 = DOOR_W / 2
    b.panel((-e0, HZ), (e0, HZ), FOOT, top, 'door')
    steps = ((0.0, 0.07, 0.06), (0.07, 0.07, 0.11), (0.14, 0.08, 0.16))
    stepped_frame(b, 'front', -e0, e0, FOOT, top, steps, bottom=False)
    # Soleira de pedra lavrada
    b.box(S.GRANITE, (-e0 - 0.05, FOOT - 0.03, HZ), (e0 + 0.05, FOOT + 0.04, HZ + 0.12), along='x', faces='xXzZY')
    # Folhas abertas, uma de cada lado
    x_out = e0 + 0.22 + 0.02
    for sign in (-1, 1):
        a, c = sorted((sign * x_out, sign * (x_out + LEAF_W)))
        thick_leaf(b, 'front', a, c, FOOT + 0.02, top + 0.12)
    with b.details():
        for yc in (FOOT + 0.42, FOOT + 1.62):   # cintas de ferro com cravos
            wall_box(b, S.BRONZE, 'front', -e0 + 0.03, e0 - 0.03, yc - 0.035, yc + 0.035, 0.03, 0.045)
            for i in range(6):
                x = -e0 + 0.12 + i * (DOOR_W - 0.24) / 5
                wall_box(b, S.BRONZE, 'front', x - 0.018, x + 0.018, yc - 0.018, yc + 0.018, 0.045, 0.062)
        # Fechadura: chapa, ferrolho e a argola pendurada
        y_lock = FOOT + 1.0
        wall_box(b, S.BRONZE, 'front', -0.11, 0.11, y_lock - 0.1, y_lock + 0.1, 0.03, 0.05)
        wall_box(b, S.DARK, 'front', -0.3, 0.3, y_lock + 0.015, y_lock + 0.055, 0.05, 0.08)
        ring = [(0.065 * math.sin(2 * math.pi * k / 10), y_lock - 0.03 - 0.065 + 0.065 * math.cos(2 * math.pi * k / 10),
                 HZ + 0.07) for k in range(11)]
        AD.rope(b, S.BRONZE, ring, 0.01, n=4)
        # Dobradiças nas folhas de reboco (borda de dentro)
        for sign in (-1, 1):
            a = sign * x_out
            for yh in (FOOT + 0.3, top - 0.3):
                x0, x1 = sorted((a - sign * 0.08, a + sign * 0.16))
                wall_box(b, S.BRONZE, 'front', x0, x1, yh - 0.04, yh + 0.04, 0.0, 0.165)
            # puxador de argola no meio de cada folha
            xr = sign * (x_out + LEAF_W / 2)
            wall_box(b, S.BRONZE, 'front', xr - 0.05, xr + 0.05, FOOT + 1.05, FOOT + 1.15, 0.15, 0.162)


def barrel(b, x, z, r, h):
    """Barril torneado de aduelas com dois aros de bambu e a tampa escura."""
    AD.lathe(b, S.WOOD, x, z, [(r * 0.86, 0.0), (r * 0.97, h * 0.25), (r, h * 0.5), (r * 0.97, h * 0.75),
                               (r * 0.86, h)], n=10)
    AD.lathe(b, S.DARK, x, z, [(r * 0.86, h - 0.005), (r * 0.8, h + 0.015)], n=10, caps='Y')
    with b.details():
        for f in (0.16, 0.84):
            rr = r * (0.9 if f < 0.5 else 0.9) + 0.012
            AD.lathe(b, S.BAMBOO, x, z, [(rr, h * f - 0.03), (rr + 0.005, h * f), (rr, h * f + 0.03)], n=10)


def crate(b, x0, x1, y0, y1, z0, z1):
    """Caixote de tábuas com as ripas escuras nas quinas."""
    b.box(S.WOOD, (x0, y0, z0), (x1, y1, z1), along='x', faces='xXzZY')
    with b.details():
        s = 0.035
        for xa, za in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            b.box(S.DARK, (xa - s, y0, za - s), (xa + s, y1 + 0.01, za + s), faces='xXzZY')
        for ya in (y0 + 0.08, y1 - 0.08):
            b.box(S.DARK, (x0 - 0.02, ya - 0.03, z0 - 0.02), (x1 + 0.02, ya + 0.03, z1 + 0.02), along='x', faces='xXzZ')


def build():
    b = Building('storehouse-kura')
    rect = (-HX, -HZ, HX, HZ)
    b.base((-HX - 0.25, -HZ - 0.25, HX + 0.25, HZ + 0.25), h=FOOT)
    # Capa de pedra lavrada em volta da base (só malha)
    b.box(S.GRANITE, (-HX - 0.29, FOOT - 0.1, -HZ - 0.29), (HX + 0.29, FOOT + 0.01, HZ + 0.29), faces='xXzZY')
    # Só os cantos e a viga do topo: o kura é um bloco de reboco (os cantos são de reboco grosso)
    bays = b.frame(rect, FOOT, PLATE, 1, 1, sill=False, mat=S.PLASTER, post=CORNER)
    for side in ('front', 'right', 'back', 'left'):
        a, c = bays[side][0]
        b.wall(a, c, FOOT, BAND, S.PLASTER if side == 'front' else S.TILE)   # na frente, as folhas cobrem
        b.wall(a, c, BAND, PLATE - S.BEAM * 1.3, S.PLASTER)

    # Namako nas paredes de baixo (no lado direito, só fora do telheiro) e a pingadeira por cima
    spans = [('back', -HX + C_IN, HX - C_IN), ('left', -HZ + C_IN, HZ - C_IN),
             ('right', -HZ + C_IN, SHED_Z0 - 0.02), ('right', SHED_Z1 + 0.02, HZ - C_IN)]
    for side, u0, u1 in spans:
        namako(b, side, u0, u1, FOOT + 0.06, BAND - 0.06)
    for side, u0, u1 in (('back', -HX + C_IN, HX - C_IN), ('left', -HZ + C_IN, HZ - C_IN),
                         ('right', -HZ + C_IN, HZ - C_IN)):
        wall_box(b, S.PLASTER, side, u0, u1, BAND - 0.06, BAND + 0.04, 0, 0.07)
        wall_box(b, S.TILE, side, u0, u1, BAND + 0.04, BAND + 0.09, 0, 0.1)

    # Cornija de reboco em degraus no topo das paredes (a da frente e a dos fundos cobrem os cantos)
    for d, hgt in CORNICE:
        for side, faces in (('front', 'xXyZ'), ('back', 'xXyz')):
            wall_box(b, S.PLASTER, side, -HX - d, HX + d, PLATE - hgt, PLATE, 0, d, faces=faces)
        for side, faces in (('left', 'xy'), ('right', 'Xy')):
            wall_box(b, S.PLASTER, side, -HZ, HZ, PLATE - hgt, PLATE, 0, d, faces=faces)

    # Porta pesada e a escada de pedra
    heavy_door(b)
    top = FOOT + DOOR_H
    b.steps((0, FOOT, HZ + 0.25), '+z', 1.6, mat=S.STONE)

    # Alpendre de telha sobre a porta, em dois pilares com caibros até a parede
    porch = shed_roof(b, S.ROOF_TILED, HZ, (-1.3, 1.3), PORCH_TOP, PORCH_RUN, '+z', top + 0.16,
                      tiled=True, pitch=math.radians(22), thickness=0.14)
    pz = HZ + PORCH_RUN - 0.25                                   # linha dos pilares
    under = PORCH_TOP - porch['th'] - porch['tan'] * (pz - HZ)   # forro do alpendre sobre os pilares
    for x in (-1.15, 1.15):
        b.post(x, pz, 0, under - 0.12, shape='round')
        b.beam(S.DARK, (x, PORCH_TOP - porch['th'] - 0.06, HZ), (x, under - 0.06, pz), 0.1, 0.12, ends=False)
    b.box(S.DARK, (-1.27, under - 0.14, pz - 0.07), (1.27, under, pz + 0.07), along='x', faces='xXyzZ')
    with b.details():
        for x in (-1.15, 1.15):
            AD.stone_base(b, x, pz, 0.0, 0.14, 0.13, 0.1)
            AD.block(b, S.DARK, (x, under - 0.14, pz), 0.09, 0.09, 0.1, taper_h=0.04, top=False)
        for sign in (-1, 1):   # ponteiras de ferro na travessa
            xa, xb = sorted((sign * 1.27, sign * 1.19))
            b.box(S.BRONZE, (xa - 0.005, under - 0.145, pz - 0.075), (xb + 0.005, under + 0.005, pz + 0.075), along='x',
                  faces='xXyzZ')

    # Janelinhas no alto e o respiro da empena dos fundos
    kura_window(b, 'front', 0.0, WIN_FRONT_Y)
    kura_window(b, 'back', 0.0, WIN_Y, hood=True)
    vent(b, 'back', 0.0, 5.15)
    for z in (-1.37, 1.37):
        kura_window(b, 'left', z, WIN_Y, hood=True)
        kura_window(b, 'right', z, WIN_Y)

    # Brasão da família na empena da frente
    mon(b, 'front', 5.22)

    # Ganchos de ferro (orekugi) em fileiras, longe das janelas e dos telhados
    with b.details():
        rows = [('left', 4.42, (-2.45, 0.0, 2.45)), ('right', 4.42, (-2.45, 0.0, 2.45)), ('back', 4.42, (-1.3, 1.3)),
                ('front', 4.42, (-1.38, 1.38)),
                ('left', 2.3, (-2.35, -1.2, 0.0, 1.2, 2.35)), ('back', 2.3, (-1.2, 0.0, 1.2)),
                ('right', 2.3, (1.35, 2.35))]
        for side, y, us in rows:
            for u in us:
                hook(b, side, u, y)

    # Telhado principal: duas águas, beiral curto, empena de reboco para a frente; beiral rebocado
    b.roof(rect, PLATE, S.ROOF_TILED, hip=0.0, overhang=0.6, lift=0.06, sag=0.15, detail=True,
           fascia_mat=S.PLASTER, rafter_mat=S.PLASTER, soffit_mat=S.PLASTER)

    # Telheiro de tábuas encostado na lateral direita
    x1, run = HX + SHED_W, SHED_W + 0.45
    shed = shed_roof(b, S.ROOF_BOARD, HX, (SHED_Z0 - 0.3, SHED_Z1 + 0.3), SHED_TOP, run, '+x', 0.0, pitch=SHED_PITCH)
    y_in = SHED_TOP - shed['th']
    y_out = y_in - shed['tan'] * SHED_W
    shed['plate_y'] = y_out  # só para o relatório: topo da parede de fora
    for z, sign in ((SHED_Z0, -1), (SHED_Z1, 1)):
        b.quad(S.WOOD, [(HX, 0, z), (x1, 0, z), (x1, y_out, z), (HX, y_in, z)], out=(0, 0, sign))
        b.post(x1, z, 0, y_out, col=False, shape='round')
    b.center = (HX, (SHED_Z0 + SHED_Z1) / 2)
    b.wall((x1, SHED_Z0), (x1, SHED_Z1), 0, y_out, S.WOOD)
    b.panel((x1, -1.35), (x1, -0.45), 1.05, 1.85, 'lattice')
    b.panel((HX + 0.85, SHED_Z1), (HX + 1.75, SHED_Z1), 0, 1.8, 'door')
    b.center = (0.0, 0.0)
    b.col_box((HX, 0, SHED_Z0), (x1, y_out, SHED_Z1))
    b.box(S.STONE, (HX + 0.25, 0, SHED_Z0 - 0.08), (x1 + 0.08, 0.16, SHED_Z1 + 0.08), faces='XzZY')
    # Ripas que seguram as tábuas do telhado
    for i in range(4):
        z = SHED_Z0 - 0.1 + (SHED_Z1 - SHED_Z0 + 0.2) * i / 3
        b.beam(S.DARK, (HX, SHED_TOP + 0.02, z), (HX + run, shed['eave_y'] + 0.02, z), 0.09, 0.06, bottom=False)
    with b.details():
        # Moldura e ferragens da janela e da porta do telheiro
        b.box(S.DARK, (x1, 0.98, -1.42), (x1 + 0.06, 1.92, -0.38), faces='XyYzZ')
        for zh in (SHED_Z1 + 0.02,):
            for yh in (0.35, 1.45):
                b.box(S.BRONZE, (HX + 0.9, yh, zh), (HX + 1.4, yh + 0.05, zh + 0.015), along='x', faces='xXyYZ')
        b.box(S.DARK, (HX + 0.8, 1.8, SHED_Z1), (HX + 1.8, 1.9, SHED_Z1 + 0.06), along='x', faces='xXyYZ')

    # Barris e um caixote encostados na lateral esquerda (longe do telheiro e do alpendre)
    barrel(b, -2.43, 1.0, 0.33, 0.86)
    barrel(b, -2.4, 1.68, 0.3, 0.8)
    crate(b, -2.74, -2.12, 0, 0.62, 2.08, 2.7)
    b.col_box((-2.76, 0, 0.67), (-2.07, 0.8, 2.7))
    return b


CLOSE = [
    ('entrance', dict(az=20, el=8, center=(0.0, 1.9, 3.2), size=4.2)),
    ('namako', dict(az=-60, el=6, center=(-1.9, 1.3, 0.8), size=3.4)),
    ('gable', dict(az=15, el=10, center=(0.0, 5.2, 2.8), size=3.0)),
    ('window', dict(az=-70, el=8, center=(-1.9, 3.9, 1.37), size=2.0)),
]
finish(build(), budget=8000, closeups=CLOSE)
