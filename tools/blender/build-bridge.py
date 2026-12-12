"""
Pontes de madeira: duas peças no mesmo .glb, cada uma com a origem no centro, no nível das margens
(y = 0). O comprimento corre em z: atravessa-se andando de -z para +z (ou o contrário).

  bridge-arched  ponte arqueada de santuário (taiko-bashi suave): vão de 8 m, 2,2 m de largura,
                 tabuleiro de tábuas em arco de círculo que sobe até 1,0 m acima das margens,
                 guarda-corpos de laca vermelha com pilaretes a cada 1,33 m e remates de bronze em
                 cebola (giboshi) nos quatro pilares das pontas, duas vigas-arco e dois cavaletes
                 de pilares redondos que descem até 2,0 m abaixo das margens. Em cada ponta, uma
                 soleira de pedra lavrada de 0,6 m (a peça inteira vai de z = -4,6 a +4,6).
  bridge-flat    pinguela reta de tábuas desencontradas: 6 m x 1,5 m, tabuleiro a 0,25 m das
                 margens, uma tábua-rampa em cada ponta (até z = +-3,6), dois cavaletes de troncos
                 descendo até 2,0 m abaixo das margens e uma corda-corrimão baixa só do lado +x.

Kit 2 (detalhado):
  arqueada  tábua por tábua seguindo a curva, com fresta entre elas e as travessas aparentes por
            baixo; meio-fio e testeira de laca correndo na curva por fora das vigas, com chapas
            de bronze nas pontas e flores de bronze (rokuyō) ao longo; pilares das pontas e do
            meio redondos, com giboshi de bronze torneado, anel de bronze no pé e nas travessas;
            corrimão e travessa do meio roliços, acompanhando o arco; pilaretes chanfrados com
            capinha de bronze; cavaletes de pilares redondos com mãos-francesas em X, cintas de
            ferro na linha d'água e amarras de corda no travessão de baixo; soleira com a borda
            chanfrada.
  pinguela  tábuas de borda irregular, cada uma com a sua largura, o seu corte nas pontas e um
            leve empeno (nenhuma passa do topo da colisão); longarinas e cavaletes de troncos
            roliços; amarras de corda em espiral onde as peças se cruzam e onde a corda-corrimão
            se prende; corda torcida fazendo barriga entre os troncos.
Nada disso tem colisão: os sólidos são os mesmos de antes.

Encaixe no mapa: as margens ficam em y = 0. Na arqueada o riacho cabe entre z = -4 e +4 (as
soleiras assentam na margem, de |z| = 4,0 a 4,6). Na pinguela o tabuleiro vai até |z| = 3,0 e as
rampas pousam na margem em |z| = 3,6: o riacho tem de caber em |z| < 3,0.

Jogo: a Nagi atravessa andando, correndo e em disparada. A colisão do arco são seis rampas
encadeadas (cordas do arco; a mais inclinada tem ~22 graus, a tangente na ponta ~26 graus) mais uma
rampinha sobre cada soleira; os guarda-corpos são três caixas finas por lado. Na pinguela, o
tabuleiro e as duas rampas. Pilares dos cavaletes, corda e estacas não têm colisão.

Rodar:  blender -b -P tools/blender/build-bridge.py   (ou: npm run assets:build -- bridge)
Gera:   assets-src/bridge.blend, frontend/public/assets/models/bridge.glb, docs/previews/bridge.png
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _bounds, finish  # noqa: E402

T = S.TILE_M
DEPTH = 2.0                  # quanto os cavaletes descem abaixo das margens (leito do riacho)
BUDGET = {'bridge-arched': 8000, 'bridge-flat': 3000}

# ---------- ponte arqueada ----------
SPAN = 4.0                   # meio vão (o arco vai de z = -4 a +4)
SILL = 0.06                  # topo da soleira de pedra sobre a margem
SILL_L = 0.6                 # comprimento da soleira
RISE = 0.94                  # flecha do arco sobre a soleira: o meio fica a 1,00 m das margens
RADIUS = (SPAN * SPAN + RISE * RISE) / (2 * RISE)
HALF_W = 1.1                 # meia largura do tabuleiro
DECK_T = 0.07                # espessura das tábuas
GIRDER_X, GIRDER_W, GIRDER_H = 0.96, 0.2, 0.26    # vigas-arco, sob as bordas do tabuleiro
SEGS = 20                    # trechos retos das peças que correm no arco (vigas, meio-fio, testeira)
COL_SEGS = 6                 # rampas de colisão
PLANK = 0.2                  # largura (ao longo do arco) de cada tábua do tabuleiro
RAIL_X = 1.01                # eixo dos guarda-corpos
BALUSTER, BALUSTER_H = 0.11, 0.96
RAIL_TOP, RAIL_MID = 0.82, 0.42       # eixo das duas travessas, acima do tabuleiro
NEWEL_Z = SPAN + 0.1         # pilares das pontas, em cima da soleira
NEWEL, NEWEL_H = 0.19, 1.14
POSTS_Z = [-NEWEL_Z, -SPAN * 2 / 3, -SPAN / 3, 0.0, SPAN / 3, SPAN * 2 / 3, NEWEL_Z]
RAIL_COL_H = 0.85            # altura da colisão do guarda-corpo acima do tabuleiro
BENT_Z = 1.55                # cavaletes
BENT_X = 0.86
CURB_IN, CURB_H = 0.96, 0.07          # meio-fio de laca na borda do tabuleiro (dentro da colisão do guarda-corpo)
FASCIA_OUT = 1.12                     # face de fora da testeira de laca
FASCIA_LOW = DECK_T + GIRDER_H + 0.02  # quanto a testeira desce abaixo do topo das tábuas

# ---------- pinguela ----------
F_HALF = 3.0                 # meio comprimento do tabuleiro
F_W = 0.75                   # meia largura
F_Y = 0.25                   # topo do tabuleiro
F_T = 0.06                   # espessura das tábuas
F_RAMP = 0.6                 # comprimento (em planta) de cada tábua-rampa
F_BENT_Z = 1.6
F_POST_X = 0.9               # troncos dos cavaletes, por fora do tabuleiro
ROPE_Y = 0.62                # altura da corda acima do tabuleiro, nos troncos


def deck_y(z):
    """Altura do topo do tabuleiro da ponte arqueada em z (arco de círculo; plano sobre as soleiras)."""
    if abs(z) >= SPAN:
        return SILL
    return SILL + math.sqrt(RADIUS * RADIUS - z * z) - (RADIUS - RISE)


def arc_len(z):
    """Comprimento do arco do tabuleiro de -SPAN até z (fechado: ângulo vezes raio)."""
    return RADIUS * (math.asin(z / RADIUS) + math.asin(SPAN / RADIUS))


def arc_z(s):
    """z do ponto a `s` metros (ao longo do arco) do começo da ponte (z = -SPAN)."""
    return RADIUS * math.sin(s / RADIUS - math.asin(SPAN / RADIUS))


def arc_frame(z):
    """Tangente (subindo para +z) e normal (para cima) do tabuleiro em z, no plano yz."""
    if abs(z) >= SPAN:
        return Vector((0, 0, 1)), Vector((0, 1, 0))
    t = Vector((0, -z, math.sqrt(RADIUS * RADIUS - z * z))).normalized()
    return t, Vector((0, t.z, -t.y))


def coil(b, x, z, y, r, turns=2.2, h=0.12, rr=0.016, pts=16, lean=(0.0, 0.0)):
    """Amarra de corda: espiral de `turns` voltas em volta de um pilar (eixo em x, z; raio r), de y a y + h."""
    P = []
    for k in range(pts + 1):
        a = 2 * math.pi * turns * k / pts
        yy = y + h * k / pts
        P.append((x + lean[0] * yy + (r + rr) * math.cos(a), yy, z + lean[1] * yy + (r + rr) * math.sin(a)))
    AD.rope(b, S.THATCH, P, rr, n=4, twist=2.0)


def ring_band(b, mat, x, z, y, r, h, lean=(0.0, 0.0), n=12, out=0.012):
    """Cinta (anel de metal) em volta de um pilar redondo de raio r, centrada na altura y."""
    AD.lathe(b, mat, x, z, [(r, y - h / 2 - 0.005), (r + out, y - h / 2), (r + out, y + h / 2), (r, y + h / 2 + 0.005)],
             n=n, sharp=(1, 2), base=lean)


# =================== ponte arqueada ===================
def arch_deck(b):
    """
    Tabuleiro tábua por tábua, cada uma reta entre dois pontos do arco, com 1,5 cm de fresta;
    por baixo, o forro escuro (fecha as frestas) e as travessas aparentes entre as vigas.
    """
    total = arc_len(SPAN)
    n = round(total / PLANK)
    w = CURB_IN + 0.04                     # as pontas das tábuas entram debaixo do meio-fio
    rng = random.Random(7)
    for i in range(n):
        za, zb = arc_z(i * total / n + 0.0075), arc_z((i + 1) * total / n - 0.0075)
        dy = rng.uniform(-0.006, 0.0)       # uma ou outra tábua um pouco mais baixa
        pa, pc = Vector((0, deck_y(za) + dy, za)), Vector((0, deck_y(zb) + dy, zb))
        along = (pc - pa).normalized()
        nrm = Vector((0, along.z, -along.y))
        s0, s1 = i * total / n / T, (i + 1) * total / n / T
        top = [pa + Vector((-w, 0, 0)), pa + Vector((w, 0, 0)), pc + Vector((w, 0, 0)), pc + Vector((-w, 0, 0))]
        b.quad(S.WOOD, top, [(s0, -w / T), (s0, w / T), (s1, w / T), (s1, -w / T)], out=nrm)   # veio em x
        down = nrm * -DECK_T
        for p, o in ((pa, -along), (pc, along)):
            pts = [p + Vector((-w, 0, 0)), p + Vector((w, 0, 0)), p + Vector((w, 0, 0)) + down, p + Vector((-w, 0, 0)) + down]
            b.quad(S.WOOD, pts, [(0, -w / T), (0, w / T), (DECK_T / T, w / T), (DECK_T / T, -w / T)], out=o)

    zs = [-SPAN + 2 * SPAN * i / SEGS for i in range(SEGS + 1)]
    gi = GIRDER_X - GIRDER_W / 2
    for za, zb in zip(zs, zs[1:]):
        ya, yb = deck_y(za) - DECK_T, deck_y(zb) - DECK_T
        ua, ub = arc_len(za) / T, arc_len(zb) / T
        # Forro escuro logo abaixo das tábuas (olhando para cima, pelas frestas, e para baixo)
        for yy, o in ((0.004, (0, 1, 0)), (0.0, (0, -1, 0))):
            b.quad(S.DARK, [(-gi, ya + yy, za), (gi, ya + yy, za), (gi, yb + yy, zb), (-gi, yb + yy, zb)],
                   [(ua, -gi / T), (ua, gi / T), (ub, gi / T), (ub, -gi / T)], out=o)

    # Travessas por baixo do tabuleiro, de viga a viga
    for k in range(13):
        z = -SPAN + 0.35 + (2 * SPAN - 0.7) * k / 12
        y = deck_y(z) - DECK_T
        b.box(S.DARK, (-gi, y - 0.12, z - 0.05), (gi, y, z + 0.05), along='x', faces='yzZ')


def arch_sides(b):
    """
    Vigas-arco (escuras, aparecem por baixo), meio-fio e testeira de laca correndo na curva por
    fora delas, chapas de bronze nas pontas e flores de bronze ao longo da testeira.
    """
    zs = [-SPAN + 2 * SPAN * i / SEGS for i in range(SEGS + 1)]
    for sx in (1, -1):
        xi, xg, xc, xo = sx * (GIRDER_X - GIRDER_W / 2), sx * (GIRDER_X + GIRDER_W / 2), sx * CURB_IN, sx * FASCIA_OUT
        for za, zb in zip(zs, zs[1:]):
            ya, yb = deck_y(za), deck_y(zb)
            ua, ub = arc_len(za) / T, arc_len(zb) / T

            def strip(mat, x0, y0a, y0b, x1, y1a, y1b, out):
                b.quad(mat, [(x0, y0a, za), (x1, y1a, za), (x1, y1b, zb), (x0, y0b, zb)],
                       [(ua, 0), (ua, abs(x1 - x0 + y1a - y0a) / T), (ub, abs(x1 - x0 + y1b - y0b) / T), (ub, 0)], out=out)

            gl = DECK_T + GIRDER_H
            # Viga: face de dentro e fundo
            strip(S.DARK, xi, ya - gl, yb - gl, xi, ya - DECK_T, yb - DECK_T, (-sx, 0, 0))
            strip(S.DARK, xi, ya - gl, yb - gl, xg, ya - gl, yb - gl, (0, -1, 0))
            # Testeira (face de fora e fundo) e meio-fio (topo e face de dentro)
            strip(S.LACQUER, xo, ya - FASCIA_LOW, yb - FASCIA_LOW, xo, ya + CURB_H, yb + CURB_H, (sx, 0, 0))
            strip(S.LACQUER, xg, ya - FASCIA_LOW, yb - FASCIA_LOW, xo, ya - FASCIA_LOW, yb - FASCIA_LOW, (0, -1, 0))
            strip(S.LACQUER, xc, ya + CURB_H, yb + CURB_H, xo, ya + CURB_H, yb + CURB_H, (0, 1, 0))
            strip(S.LACQUER, xc, ya, yb, xc, ya + CURB_H, yb + CURB_H, (-sx, 0, 0))
            # O trecho de testeira entre a viga e a face de fora, por baixo
            strip(S.DARK, xg, ya - gl, yb - gl, xg, ya - FASCIA_LOW, yb - FASCIA_LOW, (-sx, 0, 0))

        with b.details():
            # Chapas de bronze nas pontas da testeira: cobrem a face de fora, o topo e o topo da ponta
            for sz in (1, -1):
                ends = [sz * (SPAN - 0.3), sz * (SPAN - 0.15), sz * SPAN]
                e, xo2, xc2 = 0.012, sx * (FASCIA_OUT + 0.012), sx * (CURB_IN - 0.012)
                for za, zb in zip(ends, ends[1:]):
                    ya, yb = deck_y(za), deck_y(zb)
                    b.quad(S.BRONZE, [(xo2, ya - FASCIA_LOW - e, za), (xo2, ya + CURB_H + e, za),
                                      (xo2, yb + CURB_H + e, zb), (xo2, yb - FASCIA_LOW - e, zb)], out=(sx, 0, 0))
                    b.quad(S.BRONZE, [(xc2, ya + CURB_H + e, za), (xo2, ya + CURB_H + e, za),
                                      (xo2, yb + CURB_H + e, zb), (xc2, yb + CURB_H + e, zb)], out=(0, 1, 0))
                y = deck_y(sz * SPAN)
                b.quad(S.BRONZE, [(xc2, y + CURB_H + e, sz * SPAN), (xo2, y + CURB_H + e, sz * SPAN),
                                  (xo2, SILL, sz * SPAN), (xc2, SILL, sz * SPAN)], out=(0, 0, sz))
                # Faixa de bronze de baixo da chapa (a borda dobrada)
                za = sz * (SPAN - 0.3)
                ya = deck_y(za)
                t, _ = arc_frame(za)
                b.quad(S.BRONZE, [(xo2, ya - FASCIA_LOW - e, za), (xo2, ya + CURB_H + e, za),
                                  (sx * FASCIA_OUT, ya + CURB_H + e, za), (sx * FASCIA_OUT, ya - FASCIA_LOW - e, za)],
                       out=t * -sz)
            # Flores de bronze (rokuyō) na testeira, entre os pilaretes, e uma maior no meio
            for z in (-3.33, -2.0, -0.67, 0.0, 0.67, 2.0, 3.33):
                t, nrm = arc_frame(z)
                big = 1.35 if z == 0.0 else 1.0
                y = deck_y(z) - (FASCIA_LOW - CURB_H) / 2
                petals = [(0.06 * big * (1.0 if k % 2 == 0 else 0.72) * math.cos(math.pi * k / 6),
                           0.06 * big * (1.0 if k % 2 == 0 else 0.72) * math.sin(math.pi * k / 6)) for k in range(12)]
                AD.extrude(b, S.BRONZE, petals, (sx * (FASCIA_OUT + 0.006), y, z), t, nrm, 0.012)
                # botão do meio
                c = Vector((sx * (FASCIA_OUT + 0.012), y, z))
                knob = [c + t * (0.02 * math.cos(2 * math.pi * k / 6)) + nrm * (0.02 * math.sin(2 * math.pi * k / 6))
                        for k in range(6)]
                tip = c + Vector((sx * 0.02, 0, 0))
                for p, q in zip(knob, knob[1:] + knob[:1]):
                    b.quad(S.BRONZE, [p, q, tip], out=(sx, 0, 0))


def giboshi(b, x, z, y, r, k=1.0):
    """
    Remate de bronze em cebola (giboshi) no topo de um pilar redondo de raio r cujo topo está em y:
    cinta, gola, anel, bojo e bico. `k` escala o desenho (pilares do meio são menores).
    """
    AD.lathe(b, S.BRONZE, x, z, [(r, y - 0.13 * k), (r + 0.014, y - 0.12 * k), (r + 0.014, y - 0.005),
                                 (0.07 * k, y)], n=10, sharp=(1, 2, 3))
    prof = [(0.07 * k, y), (0.062 * k, y + 0.04 * k), (0.086 * k, y + 0.055 * k), (0.086 * k, y + 0.07 * k),
            (0.066 * k, y + 0.08 * k), (0.1 * k, y + 0.125 * k), (0.113 * k, y + 0.17 * k), (0.096 * k, y + 0.22 * k),
            (0.056 * k, y + 0.265 * k), (0.022 * k, y + 0.315 * k), (0.0, y + 0.36 * k)]
    AD.lathe(b, S.BRONZE, x, z, prof, n=10, sharp=(2, 3, 4))


def arch_railings(b):
    """
    Guarda-corpos de laca, todos dentro das caixas de colisão de antes: pilares das pontas e do meio
    redondos com giboshi, pilaretes chanfrados com capinha de bronze e as duas travessas roliças
    acompanhando o arco.
    """
    rail_z = [-NEWEL_Z, -SPAN] + [-SPAN + 2 * SPAN * i / 28 for i in range(1, 28)] + [SPAN, NEWEL_Z]
    for sx in (1, -1):
        x = sx * RAIL_X
        for z in POSTS_Z:
            if abs(z) > SPAN:   # pilar da ponta, em cima da soleira
                r = NEWEL / 2 + 0.005
                top = SILL + NEWEL_H
                AD.column(b, S.LACQUER, x, z, SILL, top, r, n=12)
                with b.details():
                    AD.lathe(b, S.BRONZE, x, z, [(r + 0.014, SILL), (r + 0.014, SILL + 0.12), (r, SILL + 0.125)],
                             n=12, sharp=(1,))
                    for up in (RAIL_TOP, RAIL_MID):
                        ring_band(b, S.BRONZE, x, z, SILL + up, r, 0.07)
                    giboshi(b, x, z, top, r)
            elif abs(z) < 1e-6:   # pilar do meio, redondo e com giboshi menor
                r = BALUSTER / 2 + 0.005
                y = deck_y(z)
                top = y + BALUSTER_H
                AD.column(b, S.LACQUER, x, z, y - 0.02, top, r, n=10)
                with b.details():
                    giboshi(b, x, z, top, r, k=0.68)
            else:
                h = BALUSTER / 2
                y = deck_y(z)
                top = y + BALUSTER_H
                AD.column(b, S.LACQUER, x, z, y - 0.02, top, h, shape='chamfer')
                with b.details():
                    AD.lathe(b, S.BRONZE, x, z, [(h + 0.012, top - 0.06), (h + 0.012, top), (0.035, top + 0.035),
                                                 (0.0, top + 0.05)], n=8, sharp=(1,))
        # Travessas roliças: corrimão e a do meio, de pilar da ponta a pilar da ponta
        for up, r in ((RAIL_TOP, 0.045), (RAIL_MID, 0.03)):
            AD.rope(b, S.LACQUER, [(x, deck_y(z) + up, z) for z in rail_z], r, n=8 if up == RAIL_TOP else 6)


def arch_bent(b, z):
    """
    Cavalete: dois pilares redondos um pouco abertos (cinta de ferro na linha d'água), travessão sob
    as vigas-arco com as pontas de bronze, travessa de baixo amarrada com corda e mãos-francesas em X.
    """
    cap_top = deck_y(abs(z) + 0.1) - DECK_T - GIRDER_H
    cap_h = 0.2
    y0, y1 = -DEPTH, cap_top - cap_h
    for sx in (1, -1):
        lean = (-sx * 0.16 / (y1 - y0), 0.0)
        x0 = sx * (BENT_X + 0.16) - lean[0] * y0
        AD.lathe(b, S.DARK, x0, z, [(0.135, y0), (0.12, y1 + 0.02)], n=10, base=lean, caps='Y')
        with b.details():
            for yy in (-0.32, -0.08):
                r = 0.135 + (0.12 - 0.135) * (yy - y0) / (y1 - y0)
                ring_band(b, S.DARK, x0, z, yy, r, 0.06, lean=lean, n=10, out=0.015)
            yy = -0.72 - 0.07
            r = 0.135 + (0.12 - 0.135) * (yy - y0) / (y1 - y0)
            coil(b, x0, z, yy, r, h=0.15, lean=lean)
    AD.chamfer_beam(b, S.DARK, (-1.28, cap_top - cap_h / 2, z), (1.28, cap_top - cap_h / 2, z), 0.2, cap_h, cut=0.12)
    with b.details():
        for sx in (1, -1):   # pontas do travessão encapadas de bronze
            x0, x1 = sorted((sx * 1.2, sx * 1.295))
            b.box(S.BRONZE, (x0, cap_top - cap_h - 0.012, z - 0.112), (x1, cap_top + 0.008, z + 0.112), along='x',
                  faces='yYzZ' + ('X' if sx > 0 else 'x'))
    y = -0.72
    AD.chamfer_beam(b, S.DARK, (-1.24, y, z + 0.0), (1.24, y, z + 0.0), 0.1, 0.16, cut=0.18)
    # Mãos-francesas em X entre os pilares, pela frente do cavalete (lado de -z)
    for sx in (1, -1):
        a = (sx * 0.95, y + 0.1, z - 0.13)
        c = (-sx * 0.9, cap_top - cap_h - 0.05, z - 0.13)
        AD.chamfer_beam(b, S.DARK, a, c, 0.08, 0.1, cut=0.2)


def arch_sills(b):
    """Soleiras de pedra lavrada, assentadas na margem, com a borda de fora chanfrada."""
    c = 0.05
    for sz in (1, -1):
        zi, zo = sz * SPAN, sz * (SPAN + SILL_L)
        prof = [(zi, -0.55), (zo, -0.55), (zo, SILL - c), (zo - sz * c, SILL), (zi, SILL)]
        AD.extrude(b, S.GRANITE, prof, (0, 0, 0), (0, 0, 1), (0, 1, 0), 2.6)


def build_arched():
    b = Building('bridge-arched')
    arch_deck(b)
    arch_sides(b)
    arch_railings(b)
    for z in (-BENT_Z, BENT_Z):
        arch_bent(b, z)
    arch_sills(b)

    # Colisão do piso: rampinha sobre cada soleira + seis rampas (cordas do arco), cada uma começando
    # exatamente onde a outra acaba
    zs = [-SPAN + 2 * SPAN * i / COL_SEGS for i in range(COL_SEGS + 1)]
    for za, zb in zip(zs, zs[1:]):
        ya, yb = deck_y(za), deck_y(zb)
        if ya < yb:
            b.col_ramp((0, yb, zb), '-z', 2 * HALF_W, zb - za, bottom_y=ya)
        else:
            b.col_ramp((0, ya, za), '+z', 2 * HALF_W, zb - za, bottom_y=yb)
    for sz, d in ((1, '+z'), (-1, '-z')):
        b.col_ramp((0, SILL, sz * SPAN), d, 2.6, SILL_L, bottom_y=0.0)

    # Colisão dos guarda-corpos: três caixas finas por lado, até 0,85 m acima do meio de cada trecho
    cuts = [-NEWEL_Z - NEWEL / 2, -SPAN / 3, SPAN / 3, NEWEL_Z + NEWEL / 2]
    for sx in (1, -1):
        for za, zb in zip(cuts, cuts[1:]):
            lo = min(deck_y(za), deck_y(zb))
            top = deck_y((za + zb) / 2) + RAIL_COL_H
            b.col_box((sx * RAIL_X - 0.06, lo - 0.05 if lo > 0.1 else 0.0, za), (sx * RAIL_X + 0.06, top, zb))
    return b


# =================== pinguela ===================
def plank(b, mat, origin, u, v, length, x0, x1, thick, rng, step=0.45, warp=0.0, cut=0.05, wobble=0.014):
    """
    Tábua de borda irregular: comprida ao longo de `u` (de 0 a `length`), de x0 a x1 ao longo de `v`,
    com o topo no plano de `origin` e a espessura para baixo (normal = v x u para cima). As bordas
    ondulam `wobble`, as pontas são cortadas tortas (até `cut`) e a tábua empena `warp` para baixo
    nas pontas (nunca sobe acima do topo).
    """
    o, u, v = Vector(origin), Vector(u).normalized(), Vector(v).normalized()
    n = v.cross(u).normalized()
    if n.y < 0:
        n = -n
    k = max(2, math.ceil(length / step))
    ca, cb = rng.uniform(0, cut), rng.uniform(0, cut)       # corte torto: uma quina mais curta
    da, db = rng.uniform(0, cut), rng.uniform(0, cut)
    L, R = [], []
    for i in range(k + 1):
        f = i / k
        edge = i in (0, k)
        dl = 0.0 if edge else rng.uniform(-wobble, wobble)
        dr = 0.0 if edge else rng.uniform(-wobble, wobble)
        sl = (ca + (length - cb - ca) * f)
        sr = (da + (length - db - da) * f)
        sag = -warp * (2 * f - 1) ** 2
        L.append(o + u * sl + v * (x0 + dl) + n * sag)
        R.append(o + u * sr + v * (x1 + dr) + n * sag)
    down = n * -thick
    uv = lambda p: ((p - o).dot(v) / T, (p - o).dot(u) / T)  # noqa: E731
    for i in range(k):
        top = [L[i], R[i], R[i + 1], L[i + 1]]
        b.quad(mat, top, [uv(p) for p in top], out=n)
        bot = [p + down for p in top]
        b.quad(mat, bot, [uv(p) for p in bot], out=-n)
        for A, side in ((L, -v), (R, v)):
            pts = [A[i], A[i + 1], A[i + 1] + down, A[i] + down]
            b.quad(mat, pts, [((p - o).dot(u) / T, (p - o).dot(n) / T) for p in pts], out=side)
    for i, side in ((0, -u), (k, u)):
        pts = [L[i], R[i], R[i] + down, L[i] + down]
        b.quad(mat, pts, [((p - o).dot(v) / T, (p - o).dot(n) / T) for p in pts], out=side)


def log(b, mat, a, c, r, n=7, bend=0.0, caps=True):
    """Tronco roliço de `a` a `c`, um pouco torto (`bend` metros no meio, para o lado)."""
    a, c = Vector(a), Vector(c)
    d = (c - a)
    side = d.cross(Vector((0, 1, 0)))
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    pts = [a + d * f + side * (bend * 4 * f * (1 - f)) for f in (0.0, 0.5, 1.0)]
    AD.rope(b, mat, pts, [r, r * 0.95, r * 0.9], n=n, caps=caps)


def stake(b, x, z, y0, y1, r, lean=(0.0, 0.0), n=7):
    """Estaca ou tronco em pé, roliço, com a ponta de cima aparada em bisel arredondado."""
    AD.lathe(b, S.DARK, x, z,
             [(r, y0), (r * 0.92, y1 - 0.03), (r * 0.7, y1), (0.0, y1 + 0.01)], n=n, sharp=(1,), base=lean)


def flat_bent(b, z):
    """Cavalete de troncos: dois troncos em pé por fora do tabuleiro, um deitado sob ele e uma escora."""
    under = F_Y - F_T - 0.1            # topo das longarinas = fundo das tábuas; o tronco deitado fica sob elas
    for sx in (1, -1):
        top = F_Y + (ROPE_Y + 0.1 if sx > 0 else 0.16)   # os do lado +x seguram a corda
        lean = (-sx * 0.12 / (top + DEPTH), 0.0)
        x_at = lambda y, sx=sx, lean=lean: sx * (F_POST_X + 0.12) + lean[0] * (y + DEPTH)  # noqa: E731
        AD.lathe(b, S.DARK, x_at(0.0), z, [(0.1, -DEPTH), (0.085, top - 0.04), (0.06, top), (0.0, top + 0.012)],
                 n=8, sharp=(1,), base=lean)
        with b.details():
            y = under - 0.09
            coil(b, x_at(y - 0.08), z, y - 0.08, 0.087, h=0.16, pts=14, lean=(0.0, 0.0))
    log(b, S.DARK, (-F_POST_X - 0.22, under - 0.09, z + 0.17), (F_POST_X + 0.22, under - 0.09, z + 0.17), 0.09,
        bend=0.025)
    log(b, S.DARK, (-F_POST_X - 0.08, -1.15, z - 0.13), (F_POST_X + 0.05, -0.45, z - 0.13), 0.055, n=6, bend=0.02)


def build_flat():
    b = Building('bridge-flat')
    top, bot = F_Y, F_Y - F_T
    rng = random.Random(11)
    # Tábuas ao comprido, cada uma com a sua largura, o seu corte e o seu empeno; algumas emendadas
    # em pontos diferentes. O topo nunca passa de F_Y (o plano da colisão)
    rows = [(-F_W, -0.46, -0.14, 0.9, 0.0), (-0.44, -0.16, 0.06, None, -0.08), (-0.145, 0.15, 0.0, -1.2, 0.1),
            (0.165, 0.47, -0.1, None, 0.05), (0.485, F_W, -0.08, 0.4, -0.12)]
    for x0, x1, end_a, joint, end_b in rows:
        za, zb = -F_HALF + end_a, F_HALF + end_b
        pieces = [(za, zb)] if joint is None else [(za, joint - 0.01), (joint + 0.01, zb)]
        for p0, p1 in pieces:
            drop = rng.uniform(0.0, 0.008)
            plank(b, S.WOOD, (0, top - drop, p0), (0, 0, 1), (1, 0, 0), p1 - p0, x0, x1, F_T, rng,
                  warp=rng.uniform(0.004, 0.012))
    # Duas longarinas roliças sob as tábuas, de cavalete a cavalete e um pouco além
    for sx in (1, -1):
        log(b, S.DARK, (sx * 0.5, bot - 0.065, -F_HALF + 0.25), (sx * 0.5, bot - 0.065, F_HALF - 0.25), 0.065,
            bend=0.02 * sx)
    for z in (-F_BENT_Z, F_BENT_Z):
        flat_bent(b, z)

    # Tábua-rampa em cada ponta: duas tábuas largas, uma mais comprida que a outra
    for sz in (1, -1):
        for x0, x1, extra in ((-0.7, -0.02, 0.0), (0.02, 0.66, 0.07)):
            a = Vector((0, top - 0.022 + 0.025, sz * (F_HALF - 0.1)))
            c = Vector((0, -0.01 + 0.025, sz * (F_HALF + F_RAMP + extra)))
            u = (c - a).normalized()
            plank(b, S.WOOD, a, u, (1, 0, 0), (c - a).length, x0, x1, 0.05, rng, step=0.4, cut=0.04, warp=0.0)

    # Corda-corrimão baixa do lado +x: dos troncos dos cavaletes a duas estacas nas pontas
    x = F_POST_X
    stakes = [-F_HALF + 0.12, F_HALF - 0.12]
    for z in stakes:
        stake(b, x, z, -0.3, F_Y + 0.5, 0.06, lean=(-0.03 / 0.75, 0.0), n=7)
    knots = [(stakes[0], F_Y + 0.42), (-F_BENT_Z, F_Y + ROPE_Y), (F_BENT_Z, F_Y + ROPE_Y), (stakes[1], F_Y + 0.42)]
    with b.details():
        for (za, ya), (zb, yb) in zip(knots, knots[1:]):
            pts = []
            for k in range(9):
                f = k / 8
                zz, yy = za + (zb - za) * f, ya + (yb - ya) * f - 0.14 * (zb - za) / 3.2 * 4 * f * (1 - f)
                pts.append((x - 0.03, yy, zz))
            AD.rope(b, S.THATCH, pts, 0.02, n=5, twist=3.0)
        for z, y in knots:   # amarra onde a corda se prende (eixo do tronco ou da estaca nessa altura)
            if abs(z) > 2:
                px, r = x - 0.04 * y, 0.057
            else:
                px, r = x + 0.12 - 0.12 * (y + DEPTH) / (F_Y + ROPE_Y + 0.1 + DEPTH), 0.088
            coil(b, px, z, y - 0.07, r, turns=2.0, h=0.12, pts=14)

    # Colisão: o tabuleiro e uma rampa em cada ponta
    b.col_box((-F_W, 0.0, -F_HALF), (F_W, F_Y, F_HALF))
    for sz, d in ((1, '+z'), (-1, '-z')):
        b.col_ramp((0, F_Y, sz * F_HALF), d, 2 * F_W, F_RAMP, bottom_y=0.0)
    return b


def flat_offset(pieces, gap=1.5):
    """Onde a pinguela fica em relação à arqueada na prévia (a mesma conta do `finish`)."""
    los = [_bounds([p], [Vector()]) for p in pieces]
    x, offs = 0.0, []
    for lo, hi in los:
        offs.append(Vector((x - lo.x, 0, -hi.z)))
        x += hi.x - lo.x + gap
    return offs[1] - offs[0]


if __name__ == '__main__':
    pieces = [build_arched(), build_flat()]
    f = flat_offset(pieces)
    CLOSE = [
        ('rail', dict(az=30, el=12, center=(1.0, 1.0, -3.4), size=2.6)),
        ('arch', dict(az=80, el=6, center=(0.6, 0.4, 0.0), size=6.0)),
        ('under', dict(az=55, el=-14, center=(0.0, -0.3, -1.5), size=3.6)),
        ('flat', dict(az=40, el=22, center=(f.x + 0.3, 0.2, f.z - 2.0), size=2.8)),
    ]
    finish(pieces, name='bridge', budget=max(BUDGET.values()), gap=1.5, sunk=('bridge-arched', 'bridge-flat'),
           closeups=CLOSE)
    for piece in pieces:   # cada peça tem o seu orçamento (finish só confere o maior)
        print(f'BRIDGE peca={piece.name} malha={piece.base_triangles} detalhe={piece.detail_triangles}')
        if piece.triangles > BUDGET[piece.name]:
            print(f'BRIDGE AVISO peca={piece.name} passou do orcamento: {piece.triangles} > {BUDGET[piece.name]} triangulos')
