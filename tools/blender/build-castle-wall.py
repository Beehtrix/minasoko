"""
Muralha de castelo com portão: base de pedra inclinada (ishigaki), muro de reboco branco com
seteiras e capa de telha, canto em L com cunhal e portão pesado de madeira (kōraimon). São três
peças no mesmo .glb, cada uma com a própria origem; o jogo monta a muralha repetindo as peças.

Kit 2 (detalhado), no estilo da torre do castelo: capa de pedra lavrada no alto da base; rodapé de
tábuas escuras deitadas e sobrepostas, com ripas e régua por cima; seteiras com moldura de reboco
em relevo; capa de telha modelada (fiadas de telha redonda com disco na ponta, cumeeira em duas
camadas com o rolo em cima) sobre beiral e caibros rebocados. No canto, cunhal de blocos de pedra
lavrada alternados (compridos e curtos, trançados de uma face para a outra), espigão de telha na
quina da capa e telha de demônio no encontro das cumeeiras. No portão, pilares chanfrados, pontas
das vigas encapadas de bronze, cobre-pregos de flor na viga principal, folhas com cintas, cravos e
argolas, os telhados de telha do kit 2 e cantos de pedra lavrada nas pontas da base, junto da
passagem. A colisão é a mesma da versão anterior.

Encaixe: a muralha corre no eixo x, com o eixo do muro de reboco em z = 0 e o lado de FORA em +z.
  castle-wall         x de -1,82 a +1,82 (2 ken); pontas retas e abertas.
  castle-gate         x de -1,82 a +1,82 (2 ken); as pontas têm a mesma seção do módulo.
  castle-wall-corner  origem no cruzamento dos eixos dos dois muros; um braço vai até x = -1,82
                      (fora = +z) e o outro até z = -1,82 (fora = +x). O módulo vizinho fica com o
                      centro a 3,64 m (2 ken) da origem do canto.
Tudo o que se repete ao longo da muralha (fiadas, caibros, ripas) fica numa grade contada a partir
das pontas das peças, com meio passo em cada ponta: peças encostadas continuam a grade sem sobra
nem falta na emenda.
Seção (z): pé da base em +1,35, quina de cima da base em +1,05 (a 1,80 m), reboco de -0,175 a
+0,175, face de dentro da base em -0,22, passadiço de tábuas por dentro até -1,20 (a 2,95 m).

Jogo: do chão a Nagi se pendura no topo da base (1,80 m), fica em pé na saliência, dali se pendura
no topo da capa (4,12 m na colisão) e passa para dentro (cai no passadiço). A face inclinada da
base (~80 graus) é vertical na colisão: não se sobe andando. Pelo portão ela passa andando
(2,30 x 3,20 m livres).

Rodar:  blender -b -P tools/blender/build-castle-wall.py   (ou: npm run assets:build -- castle-wall)
Gera:   assets-src/castle-wall.blend, frontend/public/assets/models/castle-wall.glb,
        docs/previews/castle-wall.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
HALF = K              # meio comprimento do módulo e do portão; comprimento de cada braço do canto

# ---------- seção da muralha (igual nas três peças); d = distância ao eixo do muro, + = fora ----------
BASE_H = 1.8          # topo da base de pedra: a Nagi se pendura aqui vinda do chão
BASE_FOOT = 1.35      # pé da base, do lado de fora
BASE_TOP = 1.05       # quina de cima da base, do lado de fora
# Colisão da base: um bloco de face VERTICAL, 5 cm à frente da quina de cima (e 25 cm atrás do pé).
# Com a face inclinada na colisão o controle não funciona: ou a Nagi é levada para cima da quina
# durante o pulo, ou fica parada na rampa íngreme, alta demais para a mão achar a borda
COL_EDGE = 1.1
# quebra da face inclinada, um pouco para dentro da reta (a base "abre" embaixo, em curva)
BASE_MID = (BASE_TOP + (BASE_FOOT - BASE_TOP) * 0.55 - 0.05, BASE_H * 0.45)
BASE_IN = -0.22       # face de dentro da base (reta)
WALL_HALF = 0.175     # meia espessura do reboco (0,35 m)
SKIRT_HALF = 0.2      # rodapé de tábuas escuras, por fora
SKIRT_Y = BASE_H + 0.55
PLASTER_TOP = BASE_H + 2.1   # 2,1 m de muro sobre a base
FILLET_HALF, FILLET_Y = 0.22, PLASTER_TOP + 0.08   # filete onde a capa assenta
CAP_HALF = 0.40       # meia largura da capa de telha
EAVE_Y = PLASTER_TOP + 0.06  # topo do beiral da capa
CAP_T = 0.07
CAP_PITCH = math.radians(25)
RIDGE = (0.16, 0.09)  # largura e altura da cumeeira da capa
PEAK = EAVE_Y + math.tan(CAP_PITCH) * CAP_HALF           # onde as águas se encontrariam
RIDGE_Y = PEAK - math.tan(CAP_PITCH) * RIDGE[0] / 2      # onde a água entra na cumeeira
CAP_TOP = PEAK + RIDGE[1]
# Colisão: muro e capa são um bloco só, de 0,6 m, com topo plano na altura em que as águas se
# encontram. Sem ressalto de beiral na colisão, ela pula encostada no muro sem bater a cabeça.
# A face de fora fica a 0,85 m da quina da base: é o espaço que o controle exige para ela subir
# na saliência (menos que ~0,82 m e ela não agarra a borda)
COL_OUT, COL_IN = 0.25, -0.35
COL_TOP = PLASTER_TOP + 0.22
# Passadiço (banqueta) por dentro
DECK_Y = min(COL_TOP - 1.17, 3.0)
DECK_T = 0.08
DECK_FASCIA = 0.45    # altura da face de colisão na borda do passadiço, para ela agarrar vinda do chão
DECK_IN = -1.2        # borda de dentro do passadiço
POST_D = -1.08        # linha dos pés-direitos do passadiço
LOOP_Y = PLASTER_TOP - 0.7   # base das seteiras

# Detalhe da seção (só malha visível)
COPE, COPE_H = 0.06, 0.22    # capa de pedra lavrada no alto da base: quanto sai da face e altura
COPE_Y = BASE_H - COPE_H
CLAP = 0.03                  # quanto cada tábua do rodapé sai embaixo (sobreposição)
CLAP_ROWS = 3
RAIL_OUT, RAIL_TOP = SKIRT_HALF + 0.05, SKIRT_Y + 0.07   # régua sobre as tábuas
SKIRT_TOP = RAIL_TOP          # onde o reboco de fora começa
EAVE_BOTTOM = EAVE_Y - CAP_T
# Cumeeira da capa: duas camadas de telha chata (noshi) e o rolo em cima, até a altura de antes
NOSHI = [(0.09, RIDGE_Y - 0.02, RIDGE_Y + 0.045), (0.075, RIDGE_Y + 0.045, RIDGE_Y + 0.075)]
ROLL_R = 0.04
ROLL_Y = NOSHI[-1][2] + ROLL_R * 0.4
GRID = K / 6                  # passo das fiadas e dos caibros
TILE_R = 0.065


def base_d(y):
    """Distância da face de fora da base ao eixo, na altura y (a face inclinada, com a quebra)."""
    my = BASE_MID[1]
    if y <= my:
        return BASE_FOOT + (BASE_MID[0] - BASE_FOOT) * y / my
    return BASE_MID[0] + (BASE_TOP - BASE_MID[0]) * (y - my) / (BASE_H - my)


# ---------- portão ----------
PASS_HALF = 1.15      # meia largura livre da passagem, entre as folhas abertas
LEAF_T = 0.06
MAIN = 0.4            # lado do pilar principal
REAR = 0.24           # lado do pilar de escora
POST_X = PASS_HALF + LEAF_T + MAIN / 2
CHEEK_X = 1.5         # onde a muralha (base + muro) termina, de cada lado do portão
REAR_Z = -1.55        # linha dos pilares de escora (para dentro)
CLEAR = EAVE_Y - 0.76          # altura livre da passagem (base da viga principal)
LINTEL_TOP = CLEAR + 0.5     # viga principal (kabuki) de 0,5 m
ARM_TOP = EAVE_Y + 0.02       # vigas que avançam sobre a viga principal
PLATE = CAP_TOP + 0.015         # onde o telhado assenta: as terças passam por cima da capa do muro
GATE_ROOF = dict(S.ROOF_TILED, pitch=math.radians(28), sag=0.0, lift=0.0, overhang=0.55, verge=0.3)
SMALL_PLATE = CLEAR + 0.1    # telhadinhos sobre as folhas abertas (pilar principal -> pilar de escora)
SMALL_ROOF = dict(S.ROOF_TILED, pitch=math.radians(28), sag=0.0, lift=0.0, overhang=0.18, verge=0.1,
                  thickness=0.1, ridge=(0.16, 0.09))

# ---------- cunhal do canto ----------
QUOIN_H = 2.0                 # 0,2 m acima do resto da base: ela passa por cima andando
QUOIN_BOTTOM = (0.5, BASE_FOOT + 0.17)   # planta do cunhal no chão (em x e em z)
QUOIN_TOP = (0.6, BASE_TOP + 0.2)     # e no topo


def quoin_out(y):
    """Face de fora do cunhal na altura y (a mesma inclinação de antes: do pé ao topo, em reta)."""
    return QUOIN_BOTTOM[1] + (QUOIN_TOP[1] - QUOIN_BOTTOM[1]) * y / QUOIN_H


class Run:
    """Um trecho reto da muralha em planta: a(d) e b(d) dão as duas pontas da linha à distância d
    do eixo; n é o lado de fora; u(x, z) é a coordenada de textura ao longo do trecho (1 por ken)."""

    def __init__(self, a, b, n, u):
        self.a, self.b, self.n, self.u = a, b, n, u


def straight(x0, x1, u0):
    return Run(lambda d: (x0, d), lambda d: (x1, d), (0, 1), lambda x, z: (x - u0) / K)


def section(inside=True):
    """Perfil da muralha: lista de (nome, material, (d, y), (d, y), lado para onde olha (d, y), veio)."""
    rw = RIDGE[0] / 2
    eb = EAVE_BOTTOM
    dc = base_d(COPE_Y)
    segs = [
        ('base', S.STONE, (BASE_FOOT, 0), BASE_MID, (1, 0.3), False),
        ('base', S.STONE, BASE_MID, (dc, COPE_Y), (1, 0.15), False),
        # capa de pedra lavrada no alto da base, com o topo rente à saliência
        ('cope', S.GRANITE, (dc, COPE_Y), (BASE_TOP + COPE, COPE_Y), (0, -1), False),
        ('cope', S.GRANITE, (BASE_TOP + COPE, COPE_Y), (BASE_TOP + COPE, BASE_H), (1, 0), False),
        ('cope', S.GRANITE, (BASE_TOP + COPE, BASE_H), (BASE_TOP - 0.25, BASE_H), (0, 1), False),
        ('ledge', S.STONE, (BASE_TOP - 0.25, BASE_H), (SKIRT_HALF, BASE_H), (0, 1), False),
        # régua sobre as tábuas do rodapé
        ('skirt', S.DARK, (SKIRT_HALF, SKIRT_Y - 0.02), (RAIL_OUT, SKIRT_Y - 0.02), (0, -1), True),
        ('skirt', S.DARK, (RAIL_OUT, SKIRT_Y - 0.02), (RAIL_OUT, RAIL_TOP), (1, 0), True),
        ('skirt', S.DARK, (RAIL_OUT, RAIL_TOP), (WALL_HALF, RAIL_TOP), (0, 1), True),
        ('plaster-out', S.PLASTER, (WALL_HALF, SKIRT_TOP), (WALL_HALF, PLASTER_TOP), (1, 0), False),
        ('base-in', S.STONE, (BASE_IN, 0), (BASE_IN, BASE_H), (-1, 0), False),
        ('base-in', S.STONE, (BASE_IN, BASE_H), (-WALL_HALF, BASE_H), (0, 1), False),
        ('plaster-in', S.PLASTER, (-WALL_HALF, BASE_H), (-WALL_HALF, PLASTER_TOP), (-1, 0), False),
    ]
    # Tábuas deitadas e sobrepostas: cada fiada sai CLAP embaixo e encosta em cima
    rh = (SKIRT_Y - 0.02 - BASE_H) / CLAP_ROWS
    for i in range(CLAP_ROWS):
        ya, yb = BASE_H + i * rh, BASE_H + (i + 1) * rh
        segs.append(('skirt', S.DARK, (SKIRT_HALF + CLAP, ya), (SKIRT_HALF, yb), (1, 0.1), True))
        segs.append(('skirt', S.DARK, (SKIRT_HALF, ya), (SKIRT_HALF + CLAP, ya), (0, -1), True))
    # Capa: filete, forro e tábua do beiral rebocados (como nos castelos), águas de telha e cumeeira
    for s in (1, -1):
        segs += [
            ('cap', S.PLASTER, (s * WALL_HALF, PLASTER_TOP), (s * FILLET_HALF, PLASTER_TOP), (0, -1), True),
            ('cap', S.PLASTER, (s * FILLET_HALF, PLASTER_TOP), (s * FILLET_HALF, FILLET_Y), (s, 0), True),
            ('cap', S.PLASTER, (s * FILLET_HALF, FILLET_Y), (s * CAP_HALF, eb), (0, -1), True),
            ('cap', S.PLASTER, (s * CAP_HALF, eb), (s * CAP_HALF, EAVE_Y), (s, 0), False),
            ('cap', S.TILE, (s * CAP_HALF, EAVE_Y), (s * rw, RIDGE_Y), (s * 0.3, 1), False),
        ]
        for w, ya, yb in NOSHI:
            segs.append(('cap', S.TILE, (s * w, ya), (s * w, yb), (s, 0), True))
    for w, ya, yb in NOSHI:
        segs.append(('cap', S.TILE, (w, yb), (-w, yb), (0, 1), True))
    return segs


def sweep(b, run, skip=()):
    """Estende o perfil ao longo de um trecho. As pontas ficam abertas (o vizinho encosta)."""
    for name, mat, (da, ya), (db, yb), (od, oy), grain in section():
        if name in skip:
            continue
        a0, b0, a1, b1 = run.a(da), run.b(da), run.a(db), run.b(db)
        pts = [(a0[0], ya, a0[1]), (b0[0], ya, b0[1]), (b1[0], yb, b1[1]), (a1[0], yb, a1[1])]
        va = (ya if abs(yb - ya) > abs(db - da) else da) / T
        vb = va + math.hypot(db - da, yb - ya) / T
        uvs = [(run.u(*a0), va), (run.u(*b0), va), (run.u(*b1), vb), (run.u(*a1), vb)]
        if grain:
            uvs = [(v, u) for u, v in uvs]
        b.quad(mat, pts, uvs, out=(run.n[0] * od, oy, run.n[1] * od))


def section_end(b, x, sign):
    """Fecha a ponta da muralha no plano x (face olhando para `sign` em x): pedra, muro e capa."""
    out = (sign, 0, 0)

    def face(mat, prof, dx=0.0):
        b.quad(mat, [(x + sign * dx, y, d) for d, y in prof], out=out)

    my = BASE_MID[1]
    dc = base_d(COPE_Y)
    face(S.STONE, [(BASE_IN, 0), (BASE_FOOT, 0), BASE_MID, (BASE_IN, my)])
    face(S.STONE, [(BASE_IN, my), BASE_MID, (dc, COPE_Y), (BASE_IN, COPE_Y)])
    face(S.STONE, [(BASE_IN, COPE_Y), (BASE_TOP - 0.25, COPE_Y), (BASE_TOP - 0.25, BASE_H), (BASE_IN, BASE_H)])
    face(S.GRANITE, [(BASE_TOP - 0.25, COPE_Y), (BASE_TOP + COPE, COPE_Y), (BASE_TOP + COPE, BASE_H),
                     (BASE_TOP - 0.25, BASE_H)])
    face(S.DARK, [(WALL_HALF, BASE_H), (SKIRT_HALF + CLAP, BASE_H), (SKIRT_HALF, SKIRT_Y - 0.02), (WALL_HALF, SKIRT_Y - 0.02)])
    face(S.DARK, [(WALL_HALF, SKIRT_Y - 0.02), (RAIL_OUT, SKIRT_Y - 0.02), (RAIL_OUT, RAIL_TOP), (WALL_HALF, RAIL_TOP)])
    face(S.PLASTER, [(-WALL_HALF, BASE_H), (WALL_HALF, BASE_H), (WALL_HALF, PLASTER_TOP), (-WALL_HALF, PLASTER_TOP)])
    face(S.PLASTER, [(-FILLET_HALF, PLASTER_TOP), (FILLET_HALF, PLASTER_TOP), (FILLET_HALF, FILLET_Y),
                     (-FILLET_HALF, FILLET_Y)])
    eb = EAVE_BOTTOM
    for s in (1, -1):
        face(S.PLASTER, [(s * CAP_HALF, eb), (s * CAP_HALF, EAVE_Y), (s * FILLET_HALF, FILLET_Y)])
        face(S.TILE, [(s * CAP_HALF, EAVE_Y), (0, PEAK), (0, FILLET_Y), (s * FILLET_HALF, FILLET_Y)])
    for w, ya, yb in NOSHI:
        face(S.TILE, [(-w, ya), (w, ya), (w, yb), (-w, yb)], dx=0.004)


def ridge_roll(b, a, c, caps=True):
    """Rolo de telha em cima da cumeeira da capa, de `a` a `c` (pontos de planta)."""
    AD.rope(b, S.TILE, [(a[0], ROLL_Y, a[1]), (c[0], ROLL_Y, c[1])], ROLL_R, n=6, caps=caps)


# ---------- peças miúdas ao longo de um trecho ----------
def arm_X(s, y, d):
    """Trecho ao longo de x (fora = +z): s = x."""
    return Vector((s, y, d))


def arm_Z(s, y, d):
    """Trecho ao longo de z (fora = +x), espelho do de x pela diagonal: s = z."""
    return Vector((d, y, s))


def grid_points(s0, s1, u0, step=GRID, half=True, margin=0.0):
    """Posições da grade de `step` entre s0 e s1, contada a partir de u0 (meio passo se `half`)."""
    k0 = math.floor((s0 - u0) / step) - 1
    k1 = math.ceil((s1 - u0) / step) + 1
    out = []
    for k in range(k0, k1 + 1):
        s = u0 + step * (k + (0.5 if half else 0.0))
        if s0 + margin - 1e-6 <= s <= s1 - margin + 1e-6:
            out.append(s)
    return out


def run_details(b, M, s0, s1, u0, miter=False):
    """
    Fiadas de telha redonda da capa, caibros rebocados sob o beiral e ripas no rodapé de tábuas,
    no trecho s0..s1 de um braço (M leva (s, y, d) ao espaço da peça). Com `miter`, o braço termina
    na esquadria do canto (pontos com s > d ficam no outro braço): as fiadas de fora param no
    espigão e as de dentro começam no rincão.
    """
    tan = math.tan(CAP_PITCH)
    d_top = NOSHI[0][0] + 0.01          # as fiadas param 1 cm antes das camadas da cumeeira
    d_eave = CAP_HALF + 0.015
    m = TILE_R * 1.3

    def y_at(ad):
        return EAVE_Y + (CAP_HALF - ad) * tan

    for sd in (1, -1):
        along = (M(0, y_at(d_top), sd * d_top) - M(0, y_at(d_eave), sd * d_eave)).normalized()
        n = M(0, math.cos(CAP_PITCH), sd * math.sin(CAP_PITCH))
        across = along.cross(n)
        for s in grid_points(s0, s1, u0, margin=TILE_R):
            lo, hi = d_top, d_eave            # |d| de cima e de baixo da fiada
            if miter:
                if sd > 0:
                    lo = max(lo, s + m)
                else:
                    hi = min(hi, -(s + m))
            if hi - lo < 0.06:
                continue
            stations = [(M(s, y_at(ad), sd * ad), along, across, n) for ad in (hi, (hi + lo) / 2, lo)]
            AD.half_roll(b, S.TILE, stations, TILE_R, segs=3, raise_=0.005,
                         end_disc=TILE_R * 1.2 if hi >= d_eave - 1e-6 else None)
        # Caibros rebocados sob o beiral (o forro desce do filete até a tábua do beiral)
        da, db = FILLET_HALF - 0.01, CAP_HALF - 0.025

        def soffit_y(ad):
            return FILLET_Y + (EAVE_BOTTOM - FILLET_Y) * (ad - FILLET_HALF) / (CAP_HALF - FILLET_HALF)

        for s in grid_points(s0, s1, u0, margin=0.03):
            if miter and s + 0.03 > (da if sd > 0 else -CAP_HALF):
                continue
            b.beam(S.PLASTER, M(s, soffit_y(da) - 0.0225, sd * da), M(s, soffit_y(db) - 0.0225, sd * db), 0.045, 0.045)
    # Ripas (oshibuchi) prendendo as tábuas do rodapé, por fora
    for s in grid_points(s0, s1, u0, step=K / 2, margin=0.04):
        if miter and s + 0.04 > SKIRT_HALF:
            continue
        a, c = M(s - 0.03, BASE_H, SKIRT_HALF), M(s + 0.03, SKIRT_Y - 0.02, SKIRT_HALF + CLAP + 0.012)
        lo = (min(a.x, c.x), a.y, min(a.z, c.z))
        hi = (max(a.x, c.x), c.y, max(a.z, c.z))
        faces = 'xXZ' if M is arm_X else 'zZX'
        b.box(S.DARK, lo, hi, faces=faces)


def loophole_frame(b, prof, bar=0.06, depth=0.035):
    """
    Moldura de reboco em relevo em volta de uma seteira de perfil [(x, y), ...] (convexo), por fora,
    como na torre: a borda de fora é o perfil afastado `bar` com os cantos em esquadria.
    """
    z0, z1 = WALL_HALF, WALL_HALF + depth
    P = [Vector((x, y, 0)) for x, y in prof]
    c = sum(P, Vector()) / len(P)
    k = len(P)
    nrm = []
    for i in range(k):
        e = (P[(i + 1) % k] - P[i]).normalized()
        n = Vector((e.y, -e.x, 0))
        if n.dot((P[i] + P[(i + 1) % k]) / 2 - c) < 0:
            n = -n
        nrm.append(n)
    Q = [P[i] + (nrm[i - 1] + nrm[i]) * bar / (1 + nrm[i - 1].dot(nrm[i])) for i in range(k)]

    def at(p, z):
        return (p.x, p.y, z)

    for i in range(k):
        j = (i + 1) % k
        b.quad(S.PLASTER, [at(P[i], z1), at(P[j], z1), at(Q[j], z1), at(Q[i], z1)], out=(0, 0, 1))
        b.quad(S.PLASTER, [at(Q[i], z0), at(Q[j], z0), at(Q[j], z1), at(Q[i], z1)], out=tuple(nrm[i]))
        b.quad(S.PLASTER, [at(P[i], z0), at(P[j], z0), at(P[j], z1), at(P[i], z1)], out=tuple(-nrm[i]))


def plaster_with_loopholes(b):
    """Face de fora do reboco do módulo, com duas seteiras de verdade (recuadas): uma retangular
    e uma triangular, na altura de quem está no passadiço, com moldura em relevo."""
    z, zr = WALL_HALF, WALL_HALF - 0.11
    y0, y1 = SKIRT_TOP, PLASTER_TOP
    out = (0, 0, 1)

    def wall(x0, xa, ya, yb, x1=None):
        pts = [(x0, ya, z), (xa, ya, z), (xa, yb, z), (x0, yb, z)] if x1 is None else x1
        b.quad(S.PLASTER, pts, [((p[0] + HALF) / K, p[1] / T) for p in pts], out=out)

    def recess(prof):
        """Fundo escuro e laterais de reboco de um furo de perfil [(x, y), ...] (convexo)."""
        cx = sum(p[0] for p in prof) / len(prof)
        cy = sum(p[1] for p in prof) / len(prof)
        b.quad(S.DARK, [(x, y, zr) for x, y in prof], out=out)
        for (xa, ya), (xb, yb) in zip(prof, prof[1:] + prof[:1]):
            inward = (cx - (xa + xb) / 2, cy - (ya + yb) / 2, 0)
            b.quad(S.DARK, [(xa, ya, z), (xb, ya if ya == yb else yb, z), (xb, yb, zr), (xa, ya, zr)], out=inward)

    # Retangular (para arco) no meio do primeiro vão; triangular (para arcabuz) no meio do segundo
    rx0, rx1, ry0, ry1 = -K / 2 - 0.09, -K / 2 + 0.09, LOOP_Y, LOOP_Y + 0.46
    tx0, tx1, txm, ty0, ty1 = K / 2 - 0.19, K / 2 + 0.19, K / 2, LOOP_Y + 0.04, LOOP_Y + 0.4
    wall(-HALF, rx0, y0, y1)
    wall(rx0, rx1, y0, ry0)
    wall(rx0, rx1, ry1, y1)
    wall(rx1, tx0, y0, y1)
    wall(tx0, tx1, y0, ty0)
    wall(tx0, tx1, ty1, y1)
    wall(0, 0, 0, 0, x1=[(tx0, ty0, z), (txm, ty1, z), (tx0, ty1, z)])
    wall(0, 0, 0, 0, x1=[(tx1, ty0, z), (tx1, ty1, z), (txm, ty1, z)])
    wall(tx1, HALF, y0, y1)
    recess([(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)])
    recess([(tx0, ty0), (tx1, ty0), (txm, ty1)])
    loophole_frame(b, [(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)])
    loophole_frame(b, [(tx0, ty0), (tx1, ty0), (txm, ty1)], bar=0.05)
    # Por dentro, as mesmas seteiras como quadrinhos escuros rentes ao reboco
    zi = -WALL_HALF - 0.008
    b.quad(S.DARK, [(rx0, ry0, zi), (rx1, ry0, zi), (rx1, ry1, zi), (rx0, ry1, zi)], out=(0, 0, -1))
    b.quad(S.DARK, [(tx0, ty0, zi), (tx1, ty0, zi), (txm, ty1, zi)], out=(0, 0, -1))


def trestle(b, x):
    """Cavalete do passadiço: pé-direito, travessa presa no muro e mão-francesa."""
    under = DECK_Y - DECK_T
    b.post(x, POST_D, 0, under - 0.14, size=0.14, shape='chamfer')
    b.box(S.DARK, (x - 0.06, under - 0.14, DECK_IN + 0.03), (x + 0.06, under, -WALL_HALF), along='z', faces='xXyz')
    b.beam(S.DARK, (x, under - 0.2, POST_D + 0.07), (x, under - 0.85, -WALL_HALF - 0.02), 0.09, 0.09, ends=False)


def build_wall():
    b = Building('castle-wall')
    sweep(b, straight(-HALF, HALF, -HALF), skip=('plaster-out',))
    plaster_with_loopholes(b)
    ridge_roll(b, (-HALF, 0), (HALF, 0), caps=False)
    with b.details():
        run_details(b, arm_X, -HALF, HALF, -HALF)
    # Passadiço de tábuas por dentro, sobre dois cavaletes e uma longarina
    b.box(S.WOOD, (-HALF, DECK_Y - DECK_T, DECK_IN), (HALF, DECK_Y, -WALL_HALF), along='x', faces='xXzyY')
    b.box(S.DARK, (-HALF, DECK_Y - DECK_T - 0.14, POST_D - 0.05), (HALF, DECK_Y - DECK_T, POST_D + 0.05), along='x',
          faces='zZy')
    for x in (-K / 2, K / 2):
        trestle(b, x)

    # Colisão: base (bloco), muro com a capa de topo plano e o passadiço
    b.col_box((-HALF, 0, COL_IN), (HALF, BASE_H, COL_EDGE))
    b.col_box((-HALF, BASE_H, COL_IN), (HALF, COL_TOP, COL_OUT))
    b.col_box((-HALF, DECK_Y - DECK_FASCIA, DECK_IN), (HALF, DECK_Y, COL_IN))
    return b


def corner_stones(b, edge, dir1, dir2, n1, n2, courses, out_of, mat=S.GRANITE):
    """
    Cantos de pedra lavrada em fiadas alternadas (sangi-zumi): em cada fiada (y0, y1, l1, l2) um
    bloco corre `l1` metros pela face 1 (direção dir1, normal n1) e outro `l2` pela face 2, a
    partir da quina edge(y) = (x, z). Os blocos saem out_of(y) metros das faces. Cada fiada recua
    2 cm no alto, para as juntas aparecerem. Planta: vetores (x, z).
    """
    def P(y, along, l, side, depth):
        ex, ez = edge(y)
        return (ex + along[0] * l + side[0] * depth, y, ez + along[1] * l + side[1] * depth)

    for y0, y1, l1, l2 in courses:
        c0, c1 = out_of(y0), out_of(y1) - 0.02
        for (dv, nv, dv2, l) in ((dir1, n1, n2, l1), (dir2, n2, n1, l2)):
            # frente: da quina (já fora da outra face) até a ponta do bloco
            pts = [P(y0, dv, -c0, nv, c0), P(y0, dv, l, nv, c0), P(y1, dv, l, nv, c1), P(y1, dv, -c1, nv, c1)]
            b.quad(mat, pts, out=(nv[0], 0.1, nv[1]))
            # ponta do bloco (da face da base até a frente)
            pts = [P(y0, dv, l, nv, 0.0), P(y0, dv, l, nv, c0), P(y1, dv, l, nv, c1), P(y1, dv, l, nv, 0.0)]
            b.quad(mat, pts, out=(dv[0], 0, dv[1]))
            # topo e fundo
            for y, c, up in ((y1, c1, 1), (y0, c0, -1)):
                pts = [P(y, dv, 0.0, nv, 0.0), P(y, dv, l, nv, 0.0), P(y, dv, l, nv, c), P(y, dv, -c, nv, c)]
                b.quad(mat, pts, out=(0, up, 0))


def build_corner():
    b = Building('castle-wall-corner')
    # Dois braços em esquadria: um ao longo de x (fora = +z), outro ao longo de z (fora = +x)
    sweep(b, Run(lambda d: (-HALF, d), lambda d: (d, d), (0, 1), lambda x, z: x / K))
    sweep(b, Run(lambda d: (d, d), lambda d: (d, -HALF), (1, 0), lambda x, z: -z / K))
    ridge_roll(b, (-HALF, 0), (0, 0))
    ridge_roll(b, (0, -HALF), (0, 0))

    # Cunhal: blocos de pedra lavrada alternados na quina de fora, do chão até 0,2 m acima da base
    # (o mesmo volume de antes: sai 0,17 m da face no pé e 0,2 m no alto)
    (t0, t1) = QUOIN_TOP
    ys = [0.0, 0.48, 0.92, 1.36, BASE_H]
    courses = [(ya, yb, 1.05 if i % 2 == 0 else 0.55, 0.55 if i % 2 == 0 else 1.05) for i, (ya, yb) in enumerate(zip(ys, ys[1:]))]
    corner_stones(b, lambda y: (base_d(y), base_d(y)), (-1, 0), (0, -1), (0, 1), (1, 0), courses,
                  lambda y: quoin_out(y) - base_d(y))
    # Bloco de cima (0,2 m acima da saliência): é onde a Nagi pisa, quadrado de t0 até a face
    top = [(t0, t0), (quoin_out(QUOIN_H), t0), (quoin_out(QUOIN_H), quoin_out(QUOIN_H)), (t0, quoin_out(QUOIN_H))]
    b.quad(S.GRANITE, [(x, QUOIN_H, z) for x, z in top], out=(0, 1, 0))
    ob, ot = quoin_out(BASE_H) - 0.02, quoin_out(QUOIN_H)
    for (pa, pb, qa, qb, out) in (((t0, ob), (ob, ob), (t0, ot), (ot, ot), (0, 0, 1)),
                                  ((ob, t0), (ob, ob), (ot, t0), (ot, ot), (1, 0, 0))):
        b.quad(S.GRANITE, [(pa[0], BASE_H, pa[1]), (pb[0], BASE_H, pb[1]), (qb[0], QUOIN_H, qb[1]), (qa[0], QUOIN_H, qa[1])],
               out=out)
    b.quad(S.GRANITE, [(t0, BASE_H, t0), (t0, BASE_H, ob), (t0, QUOIN_H, ot), (t0, QUOIN_H, t0)], out=(-1, 0, 0))
    b.quad(S.GRANITE, [(t0, BASE_H, t0), (ob, BASE_H, t0), (ot, QUOIN_H, t0), (t0, QUOIN_H, t0)], out=(0, 0, -1))

    with b.details():
        run_details(b, arm_X, -HALF, CAP_HALF, -HALF, miter=True)
        run_details(b, arm_Z, -HALF, CAP_HALF, -HALF, miter=True)
        # Espigão de telha na quina de fora da capa, com a ponta virada, e caibro na diagonal
        e = CAP_HALF + 0.02
        c0 = Vector((e, EAVE_Y + 0.03, e))
        tip = c0 + Vector((0.07, 0.06, 0.07))
        top_c = Vector((NOSHI[0][0], NOSHI[0][2] - 0.01, NOSHI[0][0]))
        AD.rope(b, S.TILE, [tip, c0, top_c], [0.04, 0.055, 0.055], n=5, caps=True)
        da, db = FILLET_HALF - 0.01, CAP_HALF - 0.03
        ya = FILLET_Y - 0.03
        yb = EAVE_BOTTOM - 0.03
        b.beam(S.PLASTER, (da, ya, da), (db, yb, db), 0.05, 0.05)
        # Ripa de quina cobrindo o encontro das tábuas do rodapé
        q0, q1 = SKIRT_HALF - 0.06, SKIRT_HALF + CLAP + 0.015
        b.box(S.DARK, (q0, BASE_H, q1 - 0.075), (q1, SKIRT_Y - 0.02, q1), faces='xXZ')
        b.box(S.DARK, (q1 - 0.075, BASE_H, q0), (q1, SKIRT_Y - 0.02, q1 - 0.075), faces='zX')
    # Telha de demônio no encontro das cumeeiras, olhando para a quina
    AD.onigawara(b, S.TILE, (0.02, NOSHI[0][1], 0.02), (1, 0, 1), width=0.3, height=0.3, depth=0.1)

    # Passadiço em L por dentro, com um pé-direito na quina
    under = DECK_Y - DECK_T
    b.box(S.WOOD, (-HALF, under, DECK_IN), (-WALL_HALF, DECK_Y, -WALL_HALF), along='x', faces='xzyY')
    b.box(S.WOOD, (DECK_IN, under, -HALF), (-WALL_HALF, DECK_Y, DECK_IN), along='z', faces='xzyY')
    b.box(S.DARK, (-HALF, under - 0.14, POST_D - 0.05), (POST_D + 0.05, under, POST_D + 0.05), along='x', faces='zZy')
    b.box(S.DARK, (POST_D - 0.05, under - 0.14, -HALF), (POST_D + 0.05, under, POST_D - 0.05), along='z', faces='xXy')
    b.post(POST_D, POST_D, 0, under - 0.14, size=0.14, shape='chamfer')
    b.beam(S.DARK, (POST_D + 0.05, under - 0.2, POST_D + 0.05), (-WALL_HALF - 0.02, under - 0.85, -WALL_HALF - 0.02),
           0.09, 0.09, ends=False)

    # Colisão: cada braço com base + muro + passadiço; o cunhal é um bloco 0,2 m mais alto na quina
    ci, co, e = COL_IN, COL_OUT, COL_EDGE
    fascia = DECK_Y - DECK_FASCIA
    b.col_box((-HALF, 0, ci), (e, BASE_H, e))
    b.col_box((ci, 0, -HALF), (e, BASE_H, ci))
    b.col_box((t0, 0, t0), (e + 0.15, QUOIN_H, e + 0.15))
    b.col_box((-HALF, BASE_H, ci), (co, COL_TOP, co))
    b.col_box((ci, BASE_H, -HALF), (co, COL_TOP, ci))
    b.col_box((-HALF, fascia, DECK_IN), (ci, DECK_Y, ci))
    b.col_box((DECK_IN, fascia, -HALF), (ci, DECK_Y, DECK_IN))
    return b


# ---------- portão ----------
def stud(b, x, y, z, sign, r=0.04, h=0.03):
    """Prego de bronze de cabeça em pirâmide, numa face que olha para `sign` em x."""
    tip = (x + sign * h, y, z)
    ring = [(x, y - r, z - r), (x, y - r, z + r), (x, y + r, z + r), (x, y + r, z - r)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        mid = (sign * 0.5, (p[1] + q[1]) / 2 - y, (p[2] + q[2]) / 2 - z)
        b.quad(S.BRONZE, [p, q, tip], out=mid)


def door_leaf(b, sign):
    """Folha de tábuas aberta para dentro, encostada entre o pilar principal e o de escora. A face
    de fora da folha (com as ferragens) fica virada para a passagem."""
    x_in, x_out = sign * PASS_HALF, sign * (PASS_HALF + LEAF_T)
    z0, z1 = -MAIN / 2, -MAIN / 2 - PASS_HALF
    y0, y1 = 0.08, CLEAR - 0.1
    for x, out in ((x_in, -sign), (x_out, sign)):
        pts = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)]
        b.quad(S.WOOD, pts, [(p[2] / T, p[1] / T) for p in pts], out=(out, 0, 0))
    b.box(S.DARK, (x_in, y0, z1), (x_out, y1, z0), faces='zyY')
    # Três cintas de bronze com pregos, e uma tranca escura, na face da passagem
    hidden = 'X' if sign > 0 else 'x'
    for y in (0.5, 1.6, 2.7):
        b.box(S.BRONZE, (x_in - sign * 0.015, y - 0.07, z1 + 0.02), (x_in, y + 0.07, z0), along='z',
              faces='xXyYz'.replace(hidden, ''))
        with b.details():
            for i in range(4):
                stud(b, x_in - sign * 0.015, y, z0 - 0.16 - i * 0.28, -sign)
    with b.details():
        # Argola com espelho de flor, perto da borda solta, e cantoneiras de bronze nos cantos
        zr, yr = z1 + 0.3, 1.15
        petals = [((0.1 if k % 2 == 0 else 0.07) * math.cos(math.pi * k / 6), (0.1 if k % 2 == 0 else 0.07) * math.sin(math.pi * k / 6))
                  for k in range(12)]
        AD.extrude(b, S.BRONZE, petals, (x_in - sign * 0.01, yr, zr), (0, 0, 1), (0, 1, 0), 0.02)
        ring = [Vector((x_in - sign * 0.04, yr - 0.11 + 0.09 * math.cos(2 * math.pi * k / 10),
                        zr + 0.09 * math.sin(2 * math.pi * k / 10))) for k in range(11)]
        AD.rope(b, S.BRONZE, ring, 0.014, n=4)
        for yc, dy in ((y0, 1), (y1, -1)):
            ya, yb = sorted((yc, yc + dy * 0.3))
            b.box(S.BRONZE, (min(x_in, x_in - sign * 0.012), ya, z1), (max(x_in, x_in - sign * 0.012), yb, z1 + 0.06),
                  faces='xXyYz'.replace(hidden, ''))
    # Travessas escuras por trás (lado do muro)
    hidden = 'x' if sign > 0 else 'X'
    for y in (1.05, 2.15):
        b.box(S.DARK, (x_out, y - 0.06, z1), (x_out + sign * 0.04, y + 0.06, z0), along='z',
              faces='xXyY'.replace(hidden, ''))


def rosette(b, x, y, z, out_z, r=0.08):
    """Cobre-prego (kugi-kakushi) de bronze: flor de seis pétalas e um botão, numa face que olha para z."""
    petals = [((r if k % 2 == 0 else r * 0.68) * math.cos(math.pi * k / 6),
               (r if k % 2 == 0 else r * 0.68) * math.sin(math.pi * k / 6)) for k in range(12)]
    AD.extrude(b, S.BRONZE, petals, (x, y, z + out_z * 0.01), (1, 0, 0), (0, 1, 0), 0.02)
    knob = [(r * 0.35 * math.cos(math.pi * k / 3), r * 0.35 * math.sin(math.pi * k / 3)) for k in range(6)]
    AD.extrude(b, S.BRONZE, knob, (x, y, z + out_z * 0.03), (1, 0, 0), (0, 1, 0), 0.02)


def build_gate():
    b = Building('castle-gate')
    hm = MAIN / 2

    # Soleira de pedra lavrada no nível do chão (5 cm, sem colisão), da boca da base até os pilares de escora
    b.box(S.GRANITE, (-CHEEK_X, 0, REAR_Z - 0.3), (CHEEK_X, 0.05, BASE_FOOT), faces='zZY')

    for sign in (1, -1):
        x = sign * POST_X
        # Ponta da muralha de cada lado: mesma seção do módulo, fechada do lado da passagem
        xa, xb = sign * CHEEK_X, sign * HALF
        sweep(b, straight(min(xa, xb), max(xa, xb), xb))
        section_end(b, xa, -sign)
        ridge_roll(b, (xa, 0), (xb, 0))
        with b.details():
            run_details(b, arm_X, min(xa, xb), max(xa, xb), xb)
        # Cantos de pedra lavrada na ponta da base, junto da passagem
        ys = [0.0, 0.46, 0.9, 1.34, COPE_Y]
        courses = [(ya, yb, 0.3 if i % 2 == 0 else 0.18, 0.45 if i % 2 == 0 else 0.85)
                   for i, (ya, yb) in enumerate(zip(ys, ys[1:]))]
        corner_stones(b, lambda y: (xa, base_d(y)), (sign, 0), (0, -1), (0, 1), (-sign, 0), courses, lambda y: 0.035)

        # Pilar principal chanfrado com sapata e cinta de bronze; pilar de escora atrás, sobre pedra
        AD.chamfer_beam(b, S.DARK, (x, 0.3, 0), (x, CLEAR, 0), MAIN, MAIN, cut=0.12, ends=False)
        b.box(S.BRONZE, (x - hm - 0.02, 0, -hm - 0.02), (x + hm + 0.02, 0.32, hm + 0.02), faces='xXzZY')
        b.box(S.BRONZE, (x - hm - 0.015, CLEAR - 0.5, -hm - 0.015), (x + hm + 0.015, CLEAR - 0.34, hm + 0.015),
              faces='xXzZyY')
        AD.chamfer_beam(b, S.DARK, (x, 0.14, REAR_Z), (x, SMALL_PLATE, REAR_Z), REAR, REAR, cut=0.12, ends=False)
        rc = 0.2 * math.sqrt(2)
        AD.lathe(b, S.GRANITE, x, REAR_Z, [(rc * 1.03, 0.0), (rc, 0.09), (rc * 0.8, 0.14)], n=4, smooth=False,
                 caps='Y', turn=0.5)
        # Travessa do pilar principal ao de escora (leva o telhadinho) e viga que avança sobre a principal
        b.box(S.DARK, (x - 0.07, SMALL_PLATE - 0.16, REAR_Z - 0.3), (x + 0.07, SMALL_PLATE, -hm), along='z',
              faces='xXyz')
        ax = sign * 1.25
        b.box(S.DARK, (ax - 0.09, LINTEL_TOP, -0.85), (ax + 0.09, ARM_TOP, 0.85), along='z', faces='xXyzZ')
        for za, zb, f in ((0.73, 0.86, 'Z'), (-0.86, -0.73, 'z')):   # pontas encapadas de bronze
            b.box(S.BRONZE, (ax - 0.1, LINTEL_TOP - 0.01, za), (ax + 0.1, ARM_TOP + 0.01, zb), faces='xXyY' + f)
        door_leaf(b, sign)

        # Telhadinho de duas águas sobre a folha aberta, da viga principal até depois do pilar de escora
        b.roof((x - 0.22, REAR_Z - 0.15, x + 0.22, -hm - 0.12), SMALL_PLATE, SMALL_ROOF, axis='z',
               gable_mat=S.WOOD, col=False, detail=True, fascia_mat=S.DARK)
        b.col_box((x - 0.4, SMALL_PLATE - 0.12, REAR_Z - 0.25), (x + 0.4, SMALL_PLATE + 0.2, -hm))

        # Colisão: pilares + folha num bloco; ponta da muralha (base, muro)
        xi, xo = sign * PASS_HALF, x + sign * hm
        b.col_box((min(xi, xo), 0, REAR_Z - REAR / 2), (max(xi, xo), CLEAR, hm))
        b.col_box((min(xa, xb), 0, COL_IN), (max(xa, xb), BASE_H, COL_EDGE))
        b.col_box((min(xa, xb), BASE_H, COL_IN), (max(xa, xb), COL_TOP, COL_OUT))

    # Viga principal (kabuki) entre as pontas da muralha, com cobre-pregos de bronze
    b.box(S.DARK, (-CHEEK_X, CLEAR, -hm), (CHEEK_X, LINTEL_TOP, hm), along='x', faces='yYzZ', col=True)
    with b.details():
        for sx in (-0.9, -0.3, 0.3, 0.9):
            for z, out in ((hm, 1), (-hm, -1)):
                rosette(b, sx, (CLEAR + LINTEL_TOP) / 2, z, out)
    # Terças que levam o telhado: passam por fora da capa do muro e por cima dela
    for z in (-0.44, 0.44):
        b.box(S.DARK, (-CHEEK_X - 0.22, ARM_TOP, z - 0.07), (CHEEK_X + 0.22, PLATE, z + 0.07), along='x',
              faces='xXyzZ')
        for sign in (1, -1):   # pontas encapadas de bronze
            xe = sign * (CHEEK_X + 0.22)
            x0, x1 = sorted((xe + sign * 0.01, xe - sign * 0.12))
            b.box(S.BRONZE, (x0, ARM_TOP - 0.01, z - 0.08), (x1, PLATE, z + 0.08), faces=('X' if sign > 0 else 'x') + 'yzZ')
    # Fecho de tábuas entre a viga principal e o telhado
    for out in (1, -1):
        b.quad(S.WOOD, [(-CHEEK_X, LINTEL_TOP, out * 0.03), (CHEEK_X, LINTEL_TOP, out * 0.03),
                        (CHEEK_X, PLATE + 0.3, out * 0.03), (-CHEEK_X, PLATE + 0.3, out * 0.03)], out=(0, 0, out))

    # Telhado principal de duas águas, cumeeira ao longo da muralha
    roof = b.roof((-CHEEK_X, -0.5, CHEEK_X, 0.5), PLATE, GATE_ROOF, axis='x', gable_mat=S.WOOD, detail=True,
                  fascia_mat=S.DARK, gegyo=False)
    ridge = roof['ridge_y']
    peak = ridge - GATE_ROOF['ridge'][1] - GATE_ROOF['thickness']
    for z in (-0.5, 0.5):  # forro de tábuas por baixo das águas
        b.quad(S.WOOD, [(-CHEEK_X, PLATE, z), (CHEEK_X, PLATE, z), (CHEEK_X, peak, 0), (-CHEEK_X, peak, 0)],
               out=(0, -1, 0))
    # Enfeite de bronze (gegyo) no bico das tábuas de empena (o do kit fica escondido na empena recuada)
    with b.details():
        t, gw = math.tan(GATE_ROOF['pitch']), 0.22
        prof = [(0.0, 0.0), (gw, -t * gw), (gw * 0.8, -t * gw - 0.06), (gw * 0.4, -0.15), (0.0, -0.28),
                (-gw * 0.4, -0.15), (-gw * 0.8, -t * gw - 0.06), (-gw, -t * gw)]
        for sign in (1, -1):
            AD.extrude(b, S.BRONZE, prof, (sign * (roof['half'][0] - 0.05), peak + 0.005, 0.0), (0, 0, 1), (0, 1, 0), 0.04)
    return b


# Orçamento por peça: os módulos de muro e o canto se repetem muito no mundo
BUDGETS = {'castle-wall': 2500, 'castle-wall-corner': 2500, 'castle-gate': 8000}


def closeups(pieces, shots):
    """Closes de qualquer peça: `shots` = [(rótulo, índice da peça, dict(center=...))] -> centros
    relativos à primeira peça, como finish() espera (repete a arrumação lado a lado de finish)."""
    x, offs = 0.0, []
    for b in pieces:
        lo, hi = _bounds([b], [Vector()])
        offs.append(Vector((x - lo.x, 0, -hi.z)))
        x += hi.x - lo.x + 2.0
    return [(label, dict(shot, center=tuple(Vector(shot['center']) + offs[i] - offs[0]))) for label, i, shot in shots]


if __name__ == '__main__':
    pieces = [build_wall(), build_corner(), build_gate()]
    shots = closeups(pieces, [
        ('wall', 0, dict(az=25, el=12, center=(0.0, 2.9, 0.6), size=3.6)),
        ('cap', 0, dict(az=30, el=25, center=(0.4, 4.0, 0.3), size=1.6)),
        ('corner', 1, dict(az=45, el=14, center=(0.3, 2.2, 0.3), size=4.2)),
        ('corner-top', 1, dict(az=45, el=35, center=(0.1, 4.0, 0.1), size=1.6)),
        ('gate', 2, dict(az=20, el=8, center=(0.0, 2.4, 0.6), size=4.6)),
        ('gate-inside', 2, dict(az=200, el=10, center=(0.0, 2.5, -0.8), size=4.4)),
        ('gable', 2, dict(az=70, el=12, center=(1.6, 4.5, 0.0), size=2.2)),
    ])
    finish(pieces, name='castle-wall', budget=8000, closeups=shots)
    for piece in pieces:
        if piece.triangles > BUDGETS[piece.name]:
            print(f'CASTLE_WALL AVISO peca={piece.name} passou do orcamento da tarefa: '
                  f'{piece.triangles} > {BUDGETS[piece.name]} triangulos')
