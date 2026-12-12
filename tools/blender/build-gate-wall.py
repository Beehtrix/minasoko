"""
Portão e muro modular: portão de madeira de quatro pilares com telhadinho de telha, módulo de muro
de reboco com base de pedra e capa de telha, e pilar de canto. São três peças no mesmo .glb, cada uma
com a própria origem; o jogo monta os muros repetindo as peças.

Kit 2 (detalhado): o muro ganha base de pedra com capa de pedra lavrada, rodapé de tábuas escuras
com mata-juntas e régua por cima, montantes salientes a cada vão, caibros sob a capa e a capa de
telha modelada (fiadas de telha redonda com disco na ponta, cumeeira em duas camadas com o rolo em
cima). O pilar de canto tem o mesmo rodapé, cantoneiras escuras e um chapéu de quatro águas com
fiadas, espigões finos e a joia de telha no topo. O portão tem pilares chanfrados sobre sapatas de
pedra lavrada com anel de bronze, pontas das vigas encapadas de bronze, cobre-pregos na viga
principal, folhas de tábuas com cintas, cravos e argolas de bronze, placa com moldura na frente,
lanternas de papel penduradas nas vigas que avançam e o telhado de telha do kit 2 (fiadas, caibros,
cumeeira em camadas, telha de demônio e enfeite na empena). A colisão é a mesma da versão anterior.

Encaixe: o muro corre no eixo x, centrado em z = 0. O módulo vai de x = -1,82 a +1,82 (2 vãos) e o
portão de -2,73 a +2,73 (3 vãos); as pontas são retas e abertas, para encostar uma na outra. O pilar
de canto fica na origem e os módulos entram nele por qualquer lado (é ele que fecha a ponta de um muro).
Tudo o que se repete ao longo do muro (fiadas, caibros, mata-juntas) fica numa grade de 1/6 de vão
contada a partir das pontas dos módulos, com meio passo em cada ponta: duas peças encostadas
continuam a grade sem sobra nem falta na emenda.

Jogo: o topo do muro é plano na colisão (2,30 m, 0,9 m de largura): a Nagi se pendura nele vinda do
chão, anda em cima e passa sobre o pilar de canto (degrau de 0,32 m). Do topo do muro ela alcança o
telhado do portão pela empena (aba 1,8 m acima); do chão, não.

Rodar:  blender -b -P tools/blender/build-gate-wall.py   (ou: npm run assets:build -- gate-wall)
Gera:   assets-src/gate-wall.blend, frontend/public/assets/models/gate-wall.glb,
        docs/previews/gate-wall.png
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

# ---------- seção do muro (igual nas três peças) ----------
FOOT = 0.4            # topo da base de pedra
PLASTER_TOP = 2.0     # topo do reboco
CAP_Y = 2.1           # topo do filete de madeira, onde a capa de telha assenta
EAVE_Y = 2.08         # topo do beiral da capa
CAP_PITCH = math.radians(30)
CAP_T = 0.08          # espessura da capa na borda
RIDGE = (0.16, 0.1)   # largura e altura da cumeeira da capa
BASE_HALF = 0.32      # meia espessura da base de pedra (no topo; embaixo ela abre 2 cm)
WALL_HALF = 0.25      # meia espessura do reboco
FILLET_HALF = 0.28    # meia espessura do filete
CAP_HALF = 0.42       # meia largura da capa de telha
COL_HALF = 0.45       # meia largura da colisão: 0,9 m de topo plano para a Nagi se pendurar e andar
COL_TOP = 2.3         # topo plano da colisão, na altura em que as águas da capa se encontram
STUD = 0.07           # meia largura dos montantes de madeira aparentes no reboco
T = S.TILE_M

# Detalhe do muro (só malha visível)
COPE_H, COPE_OUT = 0.08, 0.02      # capa de pedra lavrada no topo da base
BATTER = 0.02                      # quanto a base abre no pé
KOSHI_Y = 0.95                     # topo do rodapé de tábuas (koshi-ita)
BOARD = 0.02                       # quanto as tábuas saem do reboco
RAIL_OUT, RAIL_H = 0.045, 0.05     # régua sobre as tábuas
STUD_OUT = 0.04                    # quanto os montantes saem do reboco
GRID = K / 6                       # passo das fiadas, dos caibros e das mata-juntas
TILE_R = 0.065                     # raio da telha redonda da capa
PEAK = EAVE_Y + math.tan(CAP_PITCH) * CAP_HALF            # onde as águas se encontrariam
RIDGE_Y = PEAK - math.tan(CAP_PITCH) * RIDGE[0] / 2       # onde a água entra na cumeeira
# Cumeeira da capa: duas camadas de telha chata (noshi) e o rolo em cima
NOSHI = [(0.09, RIDGE_Y - 0.02, RIDGE_Y + 0.05), (0.075, RIDGE_Y + 0.05, RIDGE_Y + 0.09)]
ROLL_R = 0.045
ROLL_Y = RIDGE_Y + 0.09 + ROLL_R * 0.4

# ---------- portão ----------
GATE_HALF = 1.5 * K   # 3 vãos
WALL_LEN = K          # meio comprimento do módulo de muro (2 vãos)
PASS_HALF = 1.3       # meia largura livre da passagem, entre as folhas abertas
LEAF_T = 0.06         # espessura da folha
MAIN = 0.3            # lado do pilar principal
REAR = 0.2            # lado do pilar de apoio
POST_X = PASS_HALF + LEAF_T + MAIN / 2   # eixo dos pilares
REAR_Z = -1.6         # linha dos pilares de apoio (para dentro): a folha aberta chega até eles
LINTEL_Y = 3.25       # altura livre da passagem (base da viga principal)
LINTEL_H, ARM_H, PURLIN_H = 0.33, 0.22, 0.25   # viga principal, vigas que avançam e terças
# Onde o telhado assenta. A aba de colisão fica ~1,8 m acima do topo do muro (S.LEDGE_STEP): a Nagi
# se pendura nela vinda de cima do muro, e do chão não alcança
PLATE = LINTEL_Y + LINTEL_H + ARM_H + PURLIN_H
ROOF_X = 1.85         # empenas
# O telhado assenta do pilar de apoio até o eixo do muro. Assim a aba plana da frente (0,9 m a partir
# do beiral) cobre a linha do muro, e a Nagi alcança o telhado pela empena, vinda do topo do muro
ROOF_Z = (REAR_Z - 0.15, 0.0)
GATE_ROOF = dict(S.ROOF_TILED, pitch=math.radians(25), sag=0.0, overhang=0.7, verge=0.6)

# ---------- pilar de canto ----------
PILLAR_HALF = 0.43
PILLAR_PLASTER = 2.32
PILLAR_CAP_Y = 2.43
PILLAR_COL_TOP = 2.62  # degrau de 0,32 m a partir do topo do muro: a Nagi passa por cima andando
HAT_OVER = 0.12        # beiral do chapéu do pilar
HAT_PITCH = math.radians(24)


def wall_section(b, x0, x1, u0, ends=''):
    """
    Trecho de muro de x0 a x1: base de pedra com capa lavrada, rodapé de tábuas com régua, reboco,
    filete e capa de telha, vistos dos dois lados. As texturas dão uma volta por vão a partir de
    `u0` (uma ponta de módulo), e as peças miúdas seguem a grade de GRID a partir dela, então os
    módulos encostam sem emenda. As pontas ficam abertas; `ends` ('x', 'X') fecha a ponta pedida.
    (roof() do kit não serve aqui: fecha as duas pontas e não deixa escolher a repetição da telha.)
    """
    ua, ub = (x0 - u0) / K, (x1 - u0) / K

    def strip(mat, p, q, out, t=(0.0, 0.0), grain=False):
        """Faixa ao longo de x entre dois pontos (z, y) da seção; `grain`: veio ao longo de x."""
        (za, ya), (zb, yb) = p, q
        pts = [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]
        uvs = [(ua, t[0]), (ub, t[0]), (ub, t[1]), (ua, t[1])]
        b.quad(mat, pts, [(v, u) for u, v in uvs] if grain else uvs, out=out)

    rw = RIDGE[0]
    slope = math.hypot(CAP_HALF - rw / 2, RIDGE_Y - EAVE_Y)
    eb = EAVE_Y - CAP_T
    bh, bf = BASE_HALF, BASE_HALF + BATTER
    ch = BASE_HALF + COPE_OUT
    wb, wr = WALL_HALF + BOARD, WALL_HALF + RAIL_OUT
    cope_y, rail_y = FOOT - COPE_H, KOSHI_Y + RAIL_H
    for s in (1, -1):
        side, up, down = (0, 0.1, s), (0, 1, 0), (0, -1, 0)
        strip(S.STONE, (s * bf, 0), (s * bh, cope_y), side, (0, cope_y / T))
        strip(S.GRANITE, (s * bh, cope_y), (s * ch, cope_y), down, (0, 0.02))
        strip(S.GRANITE, (s * ch, cope_y), (s * ch, FOOT), (0, 0, s), (0.02, (COPE_H + 0.02) / T))
        strip(S.GRANITE, (s * ch, FOOT), (s * wb, FOOT), up, (0.06, 0.11))
        strip(S.DARK, (s * wb, FOOT), (s * wb, KOSHI_Y), (0, 0, s), (FOOT / T, KOSHI_Y / T))
        strip(S.DARK, (s * wb, KOSHI_Y), (s * wr, KOSHI_Y), down, (0, 0.02), grain=True)
        strip(S.DARK, (s * wr, KOSHI_Y), (s * wr, rail_y), (0, 0, s), (0.02, 0.05), grain=True)
        strip(S.DARK, (s * wr, rail_y), (s * WALL_HALF, rail_y), up, (0.05, 0.08), grain=True)
        strip(S.PLASTER, (s * WALL_HALF, rail_y), (s * WALL_HALF, PLASTER_TOP), (0, 0, s), (rail_y / T, PLASTER_TOP / T))
        strip(S.DARK, (s * WALL_HALF, PLASTER_TOP), (s * FILLET_HALF, PLASTER_TOP), down, (0, 0.02), grain=True)
        strip(S.DARK, (s * FILLET_HALF, PLASTER_TOP), (s * FILLET_HALF, CAP_Y), (0, 0, s), (0.02, 0.07), grain=True)
        strip(S.DARK, (s * FILLET_HALF, CAP_Y), (s * CAP_HALF, eb), down, (0.07, 0.15), grain=True)
        strip(S.DARK, (s * CAP_HALF, eb), (s * CAP_HALF, EAVE_Y), (0, 0, s), (0, CAP_T / T), grain=True)
        strip(S.TILE, (s * CAP_HALF, EAVE_Y), (s * rw / 2, RIDGE_Y), (0, 1, s * 0.3), (0, slope / T))
        # Cumeeira: duas camadas de telha chata (noshi), mais estreitas para cima
        for w, ya, yb in NOSHI:
            strip(S.TILE, (s * w, ya), (s * w, yb), (0, 0, s), (ya / T, yb / T), grain=True)
    for w, ya, yb in NOSHI:
        strip(S.TILE, (w, yb), (-w, yb), up, (0, 2 * w / T), grain=True)
    # Rolo da cumeeira (silhueta: fica na malha principal)
    AD.rope(b, S.TILE, [(x0, ROLL_Y, 0), (x1, ROLL_Y, 0)], ROLL_R, n=6, caps=bool(ends))

    with b.details():
        cap_details(b, x0, x1, u0)

    for key in ends:
        x, out = (x0, (-1, 0, 0)) if key == 'x' else (x1, (1, 0, 0))

        def face(mat, prof, dx=0.0):
            b.quad(mat, [(x + out[0] * dx, y, z) for z, y in prof], out=out)

        face(S.STONE, [(-bf, 0), (bf, 0), (bh, cope_y), (-bh, cope_y)])
        face(S.GRANITE, [(-ch, cope_y), (ch, cope_y), (ch, FOOT), (-ch, FOOT)])
        face(S.DARK, [(-wb, FOOT), (wb, FOOT), (wb, KOSHI_Y), (-wb, KOSHI_Y)])
        face(S.DARK, [(-wr, KOSHI_Y), (wr, KOSHI_Y), (wr, rail_y), (-wr, rail_y)])
        face(S.PLASTER, [(-WALL_HALF, rail_y), (WALL_HALF, rail_y), (WALL_HALF, PLASTER_TOP), (-WALL_HALF, PLASTER_TOP)])
        face(S.DARK, [(-FILLET_HALF, PLASTER_TOP), (FILLET_HALF, PLASTER_TOP), (FILLET_HALF, CAP_Y), (-FILLET_HALF, CAP_Y)])
        # Ponta da capa: perfil de telha, camadas da cumeeira e um triângulo de reboco por cima
        for s in (1, -1):
            face(S.TILE, [(s * CAP_HALF, eb), (s * CAP_HALF, EAVE_Y), (0, PEAK), (0, CAP_Y)])
        for w, ya, yb in NOSHI:
            face(S.TILE, [(-w, ya), (w, ya), (w, yb), (-w, yb)])
        face(S.PLASTER, [(-FILLET_HALF, CAP_Y), (FILLET_HALF, CAP_Y), (0, PEAK - 0.06)], dx=0.005)


def grid_points(x0, x1, u0, half=True, margin=0.0):
    """Posições da grade de GRID entre x0 e x1, contada a partir de u0 (meio passo se `half`)."""
    k0 = math.floor((x0 - u0) / GRID) - 1
    k1 = math.ceil((x1 - u0) / GRID) + 1
    out = []
    for k in range(k0, k1 + 1):
        x = u0 + GRID * (k + (0.5 if half else 0.0))
        if x0 + margin - 1e-6 <= x <= x1 - margin + 1e-6:
            out.append((k, x))
    return out


def cap_details(b, x0, x1, u0):
    """
    Peças miúdas do trecho de muro (vão no nó _detail): fiadas de telha redonda com o disco na ponta,
    caibros sob o beiral da capa e mata-juntas no rodapé de tábuas, todos na grade a partir de u0.
    """
    rw = RIDGE[0]
    up_len = math.hypot(CAP_HALF - rw / 2, RIDGE_Y - EAVE_Y)
    for s in (1, -1):
        along = Vector((0, RIDGE_Y - EAVE_Y, -s * (CAP_HALF - rw / 2))) / up_len   # subindo a água
        n = Vector((0, math.cos(CAP_PITCH), s * math.sin(CAP_PITCH)))
        across = along.cross(n)
        for _k, x in grid_points(x0, x1, u0, margin=TILE_R):
            stations = []
            # da borda do beiral até 1 cm antes das camadas da cumeeira (por baixo delas a fiada
            # furaria o topo)
            for d in (CAP_HALF + 0.015, (CAP_HALF + NOSHI[0][0]) / 2, NOSHI[0][0] + 0.01):
                y = EAVE_Y + (CAP_HALF - d) * math.tan(CAP_PITCH)
                stations.append((Vector((x, y, s * d)), along, across, n))
            AD.half_roll(b, S.TILE, stations, TILE_R, segs=3, raise_=0.005, end_disc=TILE_R * 1.2)
        # Caibros sob o beiral da capa, um debaixo de cada fiada
        eb = EAVE_Y - CAP_T

        def soffit_y(d):
            return CAP_Y + (eb - CAP_Y) * (d - FILLET_HALF) / (CAP_HALF - FILLET_HALF)

        da, db = FILLET_HALF - 0.01, CAP_HALF - 0.025
        for _k, x in grid_points(x0, x1, u0, margin=0.03):
            b.beam(S.DARK, (x, soffit_y(da) - 0.0225, s * da), (x, soffit_y(db) - 0.0225, s * db), 0.045, 0.045)
        # Mata-juntas no rodapé, entre os montantes (um montante a cada vão: k múltiplo de 6)
        z0, z1 = s * (WALL_HALF + BOARD), s * (WALL_HALF + BOARD + 0.014)
        for k, x in grid_points(x0, x1, u0, half=False, margin=0.03):
            if k % 6:
                b.box(S.DARK, (x - 0.018, FOOT, z0), (x + 0.018, KOSHI_Y, z1), faces='xX' + ('Z' if s > 0 else 'z'))


def stud(b, x0, x1, faces):
    """Montante de madeira que aparece dos dois lados do reboco e do rodapé."""
    z = WALL_HALF + STUD_OUT
    b.box(S.DARK, (x0, FOOT, -z), (x1, PLASTER_TOP, z), faces=faces)


def build_wall():
    b = Building('wall')
    wall_section(b, -WALL_LEN, WALL_LEN, -WALL_LEN)
    # Um montante a cada vão; os das pontas são metades que fecham com o módulo vizinho
    stud(b, -STUD, STUD, 'xXzZ')
    stud(b, -WALL_LEN, -WALL_LEN + STUD, 'XzZ')
    stud(b, WALL_LEN - STUD, WALL_LEN, 'xzZ')
    b.col_box((-WALL_LEN, 0, -COL_HALF), (WALL_LEN, COL_TOP, COL_HALF))
    return b


def build_corner():
    b = Building('wall-corner')
    h = PILLAR_HALF
    hb = h + BOARD
    # Base de pedra com capa lavrada, rodapé de tábuas com régua, reboco e cinta escura no alto
    b.box(S.STONE, (-h - 0.045, 0, -h - 0.045), (h + 0.045, FOOT - COPE_H, h + 0.045), faces='xXzZ')
    b.box(S.GRANITE, (-h - 0.06, FOOT - COPE_H, -h - 0.06), (h + 0.06, FOOT, h + 0.06), faces='xXzZyY')
    b.box(S.DARK, (-hb, FOOT, -hb), (hb, KOSHI_Y, hb), faces='xXzZ')
    b.box(S.DARK, (-h - RAIL_OUT, KOSHI_Y, -h - RAIL_OUT), (h + RAIL_OUT, KOSHI_Y + RAIL_H, h + RAIL_OUT), along='x',
          faces='xXzZyY')
    b.box(S.PLASTER, (-h, KOSHI_Y + RAIL_H, -h), (h, PILLAR_PLASTER, h), faces='xXzZ')
    b.box(S.DARK, (-h - 0.03, PILLAR_PLASTER, -h - 0.03), (h + 0.03, PILLAR_CAP_Y, h + 0.03), along='x',
          faces='xXzZy')
    # Cantoneiras escuras nas quatro quinas do reboco
    for sx in (1, -1):
        for sz in (1, -1):
            xa, xb = sorted((sx * (h - 0.07), sx * (h + 0.015)))
            za, zb = sorted((sz * (h - 0.07), sz * (h + 0.015)))
            b.box(S.DARK, (xa, KOSHI_Y + RAIL_H, za), (xb, PILLAR_PLASTER, zb),
                  faces=('X' if sx > 0 else 'x') + ('Z' if sz > 0 else 'z'))
    with b.details():
        for nx, nz in ((0, 1), (1, 0), (0, -1), (-1, 0)):   # mata-juntas no rodapé, três por face
            for t in (-0.22, 0.0, 0.22):
                if nz:
                    za, zb = sorted((nz * hb, nz * (hb + 0.014)))
                    b.box(S.DARK, (t - 0.018, FOOT, za), (t + 0.018, KOSHI_Y, zb), faces='xX' + ('Z' if nz > 0 else 'z'))
                else:
                    xa, xb = sorted((nx * hb, nx * (hb + 0.014)))
                    b.box(S.DARK, (xa, FOOT, t - 0.018), (xb, KOSHI_Y, t + 0.018), faces='zZ' + ('X' if nx > 0 else 'x'))
    pillar_hat(b, h)
    b.col_box((-COL_HALF, 0, -COL_HALF), (COL_HALF, PILLAR_COL_TOP, COL_HALF))
    return b


def pillar_hat(b, h):
    """
    Chapéu de quatro águas do pilar de canto (sem colisão; a do pilar é a caixa): águas de telha,
    tábua de beiral, forro escuro, fiadas de telha redonda cortadas nos espigões, espigões finos de
    ponta virada e a joia de telha no topo. O beiral fica acima da cumeeira do muro, que entra
    por baixo dele.
    """
    e = h + HAT_OVER
    plate = PILLAR_CAP_Y
    eave = plate + CAP_T - math.tan(HAT_PITCH) * HAT_OVER    # topo do beiral (o mesmo de antes)
    apex = eave + math.tan(HAT_PITCH) * e
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    for i in range(4):
        (ax, az), (cx, cz) = corners[i], corners[(i + 1) % 4]
        mx, mz = (ax + cx) / 2, (az + cz) / 2
        b.quad(S.TILE, [(ax * e, eave, az * e), (cx * e, eave, cz * e), (0, apex, 0)], out=(mx, 1.2, mz))
        b.quad(S.DARK, [(ax * e, eave, az * e), (cx * e, eave, cz * e), (cx * e, eave - CAP_T, cz * e),
                        (ax * e, eave - CAP_T, az * e)], out=(mx, 0, mz))
        b.quad(S.DARK, [(ax * e, eave - CAP_T, az * e), (cx * e, eave - CAP_T, cz * e), (cx * (h + 0.03), plate, cz * (h + 0.03)),
                        (ax * (h + 0.03), plate, az * (h + 0.03))], out=(0, -1, 0))
    with b.details():
        r = 0.055
        for i in range(4):   # fiadas: cada água tem o beiral ao longo de `side` e sobe para o centro
            (ax, az), (cx, cz) = corners[i], corners[(i + 1) % 4]
            out = Vector(((ax + cx) / 2, 0, (az + cz) / 2))
            side = Vector((cx - ax, 0, cz - az)).normalized()
            up_v = Vector((0, apex - eave, 0)) - out * e
            along = up_v.normalized()
            n = side.cross(along)
            if n.y < 0:
                n = -n
            for l in (-0.2, 0.0, 0.2):
                t_max = 1 - (abs(l) + r * 1.4) / e   # até onde a fiada chega antes do espigão
                if t_max < 0.12:
                    continue
                p0 = out * (e + 0.015) + side * l + Vector((0, eave, 0))
                stations = [(p0 + up_v * t, along, side, n) for t in (0.0, t_max)]
                AD.half_roll(b, S.TILE, stations, r, segs=3, raise_=0.004, end_disc=r * 1.2)
        for sx, sz in corners:   # espigões finos, com a ponta virada para cima
            c0 = Vector((sx * e, eave + 0.03, sz * e))
            tip = c0 + Vector((sx * 0.07, 0.07, sz * 0.07))
            AD.rope(b, S.TILE, [tip, c0, Vector((0, apex + 0.03, 0))], [0.035, 0.045, 0.05], n=5, caps=True)
    # Joia de telha no topo
    AD.lathe(b, S.TILE, 0, 0, [(0.1, apex - 0.05), (0.1, apex + 0.03), (0.06, apex + 0.08), (0.085, apex + 0.13),
                               (0.06, apex + 0.19), (0.0, apex + 0.24)], n=8, caps='y', sharp=(1, 2))


# ---------- portão ----------
def chamfer_post(b, mat, x, z, y0, y1, size):
    """Pilar quadrado de quinas chanfradas (só malha; a colisão do portão é o bloco do pilar + folha)."""
    AD.chamfer_beam(b, mat, (x, y0, z), (x, y1, z), size, size, cut=0.12, ends=False)


def plinth(b, x, z, half, h):
    """Sapata de pedra lavrada quadrada com a borda de cima chanfrada."""
    rc = half * math.sqrt(2)
    AD.lathe(b, S.GRANITE, x, z, [(rc * 1.03, 0.0), (rc, h - 0.05), (rc * 0.82, h)], n=4, smooth=False, caps='Y',
             turn=0.5)


def bronze_cap(b, lo, hi, faces):
    """Capa de bronze na ponta de uma viga (caixa um pouco maior que a viga)."""
    b.box(S.BRONZE, lo, hi, faces=faces)


def rosette(b, x, y, z, out_z, r=0.07):
    """Cobre-prego (kugi-kakushi) de bronze: flor de oito pétalas e um botão, numa face que olha para z."""
    petals = []
    for k in range(16):
        a = math.pi * k / 8
        rr = r if k % 2 == 0 else r * 0.72
        petals.append((rr * math.cos(a), rr * math.sin(a)))
    AD.extrude(b, S.BRONZE, petals, (x, y, z + out_z * 0.01), (1, 0, 0), (0, 1, 0), 0.02)
    knob = [(r * 0.35 * math.cos(math.pi * k / 3), r * 0.35 * math.sin(math.pi * k / 3)) for k in range(6)]
    AD.extrude(b, S.BRONZE, knob, (x, y, z + out_z * 0.03), (1, 0, 0), (0, 1, 0), 0.02)


def door_leaf(b, sign):
    """
    Folha de tábuas aberta para dentro, encostada entre o pilar principal e o de apoio. Na face da
    passagem: três cintas de bronze com cravos e a argola; do lado do muro, duas travessas escuras.
    Tudo rente à folha (até 4 cm), dentro do bloco de colisão do pilar ou encostado nele.
    """
    x_in, x_out = sign * PASS_HALF, sign * (PASS_HALF + LEAF_T)
    z0, z1 = -MAIN / 2, -MAIN / 2 - (PASS_HALF + LEAF_T)
    y0, y1 = 0.1, LINTEL_Y - 0.1
    for x, out in ((x_in, -sign), (x_out, sign)):
        pts = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)]
        b.quad(S.WOOD, pts, [(p[2] / T, p[1] / T) for p in pts], out=(out, 0, 0))
    b.box(S.DARK, (x_in, y0, z1), (x_out, y1, z0), faces='zyY')
    # Moldura escura em volta da folha, na face da passagem
    xf = x_in - sign * 0.02
    for ya, yb in ((y0, y0 + 0.1), (y1 - 0.1, y1)):
        b.box(S.DARK, (min(xf, x_in), ya, z1), (max(xf, x_in), yb, z0), along='z',
              faces=('x' if sign > 0 else 'X') + 'yYzZ')
    b.box(S.DARK, (min(xf, x_in), y0 + 0.1, z1), (max(xf, x_in), y1 - 0.1, z1 + 0.1),
          faces=('x' if sign > 0 else 'X') + 'zZ')
    hidden = 'x' if sign > 0 else 'X'
    with b.details():
        xs = x_in - sign * 0.03
        for y in (0.6, 1.65, 2.7):   # cintas de bronze com cravos
            b.box(S.BRONZE, (min(xs, x_in), y - 0.06, z1 + 0.1), (max(xs, x_in), y + 0.06, z0 - 0.02), along='z',
                  faces='xXyYz'.replace('X' if sign > 0 else 'x', ''))
            for i in range(5):
                stud_pyramid(b, xs, y, z0 - 0.12 - i * 0.25, -sign)
        # Argola: espelho de bronze e o anel, perto da borda solta
        zr, yr = z1 + 0.32, 1.15
        AD.extrude(b, S.BRONZE, [(0.09 * math.cos(math.pi * k / 4), 0.09 * math.sin(math.pi * k / 4)) for k in range(8)],
                   (xf - sign * 0.008, yr, zr), (0, 0, 1), (0, 1, 0), 0.016)
        ring = [Vector((xf - sign * 0.035, yr - 0.1 + 0.08 * math.cos(2 * math.pi * k / 10),
                        zr + 0.08 * math.sin(2 * math.pi * k / 10))) for k in range(11)]
        AD.rope(b, S.BRONZE, ring, 0.012, n=4)
        # Travessas escuras do lado do muro
        for y in (0.9, 2.3):
            b.box(S.DARK, (x_out, y - 0.07, z1 + 0.05), (x_out + sign * 0.035, y + 0.07, z0 - 0.02), along='z',
                  faces='xXyYzZ'.replace(hidden, ''))


def stud_pyramid(b, x, y, z, sign, r=0.03, h=0.025):
    """Cravo de bronze de cabeça em pirâmide, numa face que olha para `sign` em x."""
    tip = (x + sign * h, y, z)
    ring = [(x, y - r, z - r), (x, y - r, z + r), (x, y + r, z + r), (x, y + r, z - r)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        mid = (sign * 0.5, (p[1] + q[1]) / 2 - y, (p[2] + q[2]) / 2 - z)
        b.quad(S.BRONZE, [p, q, tip], out=mid)


def plaque(b, x, y0, y1, z):
    """Placa (gaku) de pé sobre a viga principal: moldura escura, tábua e o brasão de bronze (onda num círculo)."""
    w = 0.3
    b.box(S.DARK, (x - w, y0, z), (x + w, y1, z + 0.05), along='x', faces='xXyYZ')
    b.quad(S.WOOD, [(x - w + 0.05, y0 + 0.05, z + 0.055), (x + w - 0.05, y0 + 0.05, z + 0.055),
                    (x + w - 0.05, y1 - 0.05, z + 0.055), (x - w + 0.05, y1 - 0.05, z + 0.055)], out=(0, 0, 1))
    with b.details():
        cy, r = (y0 + y1) / 2, 0.1
        ring = [Vector((x + r * math.cos(2 * math.pi * k / 12), cy + r * math.sin(2 * math.pi * k / 12), z + 0.065))
                for k in range(13)]
        AD.rope(b, S.BRONZE, ring, 0.011, n=4)
        wave = [Vector((x - 0.07 + 0.14 * k / 8, cy + 0.025 * math.sin(math.pi * k / 2.67), z + 0.065)) for k in range(9)]
        AD.rope(b, S.BRONZE, wave, 0.011, n=4, caps=True)


def build_gate():
    b = Building('gate')
    z0, z1 = ROOF_Z
    arm_y = LINTEL_Y + LINTEL_H   # topo da viga principal
    purlin_y = arm_y + ARM_H      # base das terças

    # Chão de pedra na passagem (sem colisão: 4 cm)
    b.box(S.STONE, (-PASS_HALF, 0, z0 - 0.1), (PASS_HALF, 0.04, MAIN / 2 + 0.2), faces='zZY')

    for sign in (1, -1):
        x = sign * POST_X
        # Pilares principais (na linha do muro) e de apoio (atrás), chanfrados, sobre sapatas de pedra
        # lavrada, com anel de bronze no pé do principal
        chamfer_post(b, S.DARK, x, 0, 0.16, LINTEL_Y, MAIN)
        chamfer_post(b, S.DARK, x, REAR_Z, 0.14, arm_y, REAR)
        plinth(b, x, 0, 0.2, 0.16)
        plinth(b, x, REAR_Z, 0.16, 0.14)
        AD.lathe(b, S.BRONZE, x, 0, [(0.17 * math.sqrt(2), 0.16), (0.17 * math.sqrt(2), 0.42),
                                     (0.155 * math.sqrt(2), 0.46)], n=4, smooth=False, caps='Y', turn=0.5)
        # Travessa entre os dois pilares e viga que avança sob os beirais
        b.box(S.DARK, (x - 0.05, 2.4, REAR_Z + REAR / 2), (x + 0.05, 2.56, -MAIN / 2), along='z', faces='xXyY')
        b.box(S.DARK, (x - 0.1, arm_y, z0 - 0.3), (x + 0.1, purlin_y, z1 + 0.35), along='z',
              faces='xXyzZ')
        # pontas encapadas de bronze
        bronze_cap(b, (x - 0.11, arm_y - 0.01, z1 + 0.22), (x + 0.11, purlin_y + 0.01, z1 + 0.36), 'xXyYZ')
        bronze_cap(b, (x - 0.11, arm_y - 0.01, z0 - 0.31), (x + 0.11, purlin_y + 0.01, z0 - 0.17), 'xXyYz')
        # Viga sob a empena
        gx = sign * (ROOF_X - 0.08)
        b.box(S.DARK, (gx - 0.08, purlin_y, z0 + 0.16), (gx + 0.08, PLATE, z1 - 0.16), along='z', faces='xXy')
        door_leaf(b, sign)

        # Trecho de muro até a ponta do portão (fechado só do lado do pilar)
        xa, xb = sign * (POST_X + MAIN / 2), sign * GATE_HALF
        wall_section(b, min(xa, xb), max(xa, xb), xb, ends='x' if sign > 0 else 'X')
        stud(b, min(xb, xb - sign * STUD), max(xb, xb - sign * STUD), 'xzZ' if sign > 0 else 'XzZ')

        # Colisão: pilares + folha num bloco, e o trecho de muro
        xi = sign * PASS_HALF
        b.col_box((min(xi, xa), 0, REAR_Z - REAR / 2), (max(xi, xa), LINTEL_Y, MAIN / 2))
        b.col_box((min(xa, xb), 0, -COL_HALF), (max(xa, xb), COL_TOP, COL_HALF))

        # Pontas da viga principal encapadas de bronze
        xe = sign * (ROOF_X + 0.1)
        bronze_cap(b, (min(xe, xe - sign * 0.14) - (0.01 if sign < 0 else 0), LINTEL_Y - 0.01, -MAIN / 2 - 0.01),
                   (max(xe, xe - sign * 0.14) + (0.01 if sign > 0 else 0), arm_y + 0.01, MAIN / 2 + 0.01),
                   ('X' if sign > 0 else 'x') + 'yYzZ')
        # Cobre-pregos na viga principal, na frente e atrás, sobre os pilares
        with b.details():
            for zf in (MAIN / 2, -MAIN / 2):
                rosette(b, x, (LINTEL_Y + arm_y) / 2, zf, 1 if zf > 0 else -1)
            # Lanterna de papel pendurada na ponta da viga que avança (acima de 2,2 m, fora da passagem)
            AD.paper_lantern(b, x, arm_y, z1 + 0.27, r=0.15, h=0.38, cord=0.3, n=8)

    # Viga principal sobre os pilares, viga de trás e as terças que levam o telhado
    b.box(S.DARK, (-ROOF_X - 0.1, LINTEL_Y, -MAIN / 2), (ROOF_X + 0.1, arm_y, MAIN / 2), along='x',
          faces='xXyzZ', col=True)
    b.box(S.DARK, (-POST_X, LINTEL_Y + 0.1, REAR_Z - 0.07), (POST_X, arm_y, REAR_Z + 0.07), along='x',
          faces='yzZ')
    for z in (z1 - 0.08, z0 + 0.08):
        b.box(S.DARK, (-ROOF_X - 0.4, purlin_y, z - 0.08), (ROOF_X + 0.4, PLATE, z + 0.08), along='x',
              faces='xXyzZ')
        for sign in (1, -1):   # pontas das terças encapadas de bronze
            xe = sign * (ROOF_X + 0.4)
            xa, xb = sorted((xe + sign * 0.01, xe - sign * 0.12))
            bronze_cap(b, (xa, purlin_y - 0.01, z - 0.09), (xb, PLATE, z + 0.09), ('X' if sign > 0 else 'x') + 'yzZ')
    # Calço no meio da viga principal, sob a terça da frente
    b.box(S.DARK, (-0.3, arm_y, z1 - 0.14), (0.3, purlin_y, z1 - 0.02), along='x', faces='xXzZ')
    # Placa de pé sobre a viga principal, na frente da terça
    plaque(b, 0.0, arm_y, PLATE - 0.1, z1 + 0.005)

    # Telhado de duas águas com empena de tábuas. Águas retas: num telhado deste tamanho a curva
    # deixaria a colisão íngreme demais para a Nagi andar da aba até a cumeeira
    roof = b.roof((-ROOF_X, z0, ROOF_X, z1), PLATE, GATE_ROOF, axis='x', gable_mat=S.WOOD, detail=True,
                  fascia_mat=S.DARK, double_rafters=True, gegyo=False)
    zc = (z0 + z1) / 2
    ridge = roof['ridge_y']
    # Forro de tábuas por baixo das águas e a empena vista por dentro (o kit só fecha os beirais)
    peak = ridge - GATE_ROOF['ridge'][1] - GATE_ROOF['thickness']
    for z in (z0, z1):
        b.quad(S.WOOD, [(-ROOF_X, PLATE, z), (ROOF_X, PLATE, z), (ROOF_X, peak, zc), (-ROOF_X, peak, zc)],
               out=(0, -1, 0))
    for sign in (1, -1):
        x = sign * (ROOF_X - 0.01)
        b.quad(S.WOOD, [(x, PLATE, z0), (x, PLATE, z1), (x, peak, zc)], out=(-sign, 0, 0))
    # Enfeite de bronze (gegyo) pendurado no bico das tábuas de empena. O do kit fica na parede da
    # empena, 0,6 m para dentro, escuro na sombra do beiral; este fica na borda, onde aparece
    with b.details():
        t, gw = math.tan(GATE_ROOF['pitch']), 0.26
        prof = [(0.0, 0.0), (gw, -t * gw), (gw * 0.8, -t * gw - 0.07), (gw * 0.4, -0.17), (0.0, -0.33),
                (-gw * 0.4, -0.17), (-gw * 0.8, -t * gw - 0.07), (-gw, -t * gw)]
        for sign in (1, -1):
            ex = roof['half'][0]
            AD.extrude(b, S.BRONZE, prof, (sign * (ex - 0.05), peak + 0.005, zc), (0, 0, 1), (0, 1, 0), 0.04)
    return b


# Orçamento por peça: os módulos de muro e o canto se repetem muito no mundo
BUDGETS = {'gate': 8000, 'wall': 2500, 'wall-corner': 2500}


def closeups(pieces, shots):
    """Closes de qualquer peça: `shots` = [(rótulo, índice da peça, dict(center=...))] -> centros
    relativos à primeira peça, como finish() espera (repete a arrumação lado a lado de finish)."""
    x, offs = 0.0, []
    for b in pieces:
        lo, hi = _bounds([b], [Vector()])
        offs.append(Vector((x - lo.x, 0, -hi.z)))
        x += hi.x - lo.x + 2.0
    out = []
    for label, i, shot in shots:
        c = Vector(shot['center']) + offs[i] - offs[0]
        out.append((label, dict(shot, center=tuple(c))))
    return out


if __name__ == '__main__':
    pieces = [build_gate(), build_wall(), build_corner()]
    shots = closeups(pieces, [
        ('gate', 0, dict(az=25, el=10, center=(0.6, 2.6, 0.5), size=5.4)),
        ('eave', 0, dict(az=40, el=14, center=(1.9, 3.9, 0.4), size=2.6)),
        ('gable', 0, dict(az=80, el=12, center=(2.2, 4.3, -0.9), size=3.0)),
        ('leaf', 0, dict(az=-35, el=6, center=(1.25, 1.6, -0.7), size=2.8)),
        ('wall', 1, dict(az=30, el=12, center=(0.8, 1.4, 0.3), size=3.0)),
        ('corner', 2, dict(az=35, el=20, center=(0.0, 1.6, 0.0), size=3.0)),
    ])
    finish(pieces, name='gate-wall', budget=8000, closeups=shots)
    for piece in pieces:
        if piece.triangles > BUDGETS[piece.name]:
            print(f'GATE_WALL AVISO peca={piece.name} passou do orcamento da tarefa: '
                  f'{piece.triangles} > {BUDGETS[piece.name]} triangulos')
