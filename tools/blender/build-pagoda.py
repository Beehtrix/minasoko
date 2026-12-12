"""
Pagode de três andares (sanju-no-to): pódio de pedra com escada na frente, três corpos quadrados de
laca vermelha e reboco que encolhem para cima, um telhado de telha curvo por andar (os dois de baixo
em saia, o de cima em pirâmide), balcões com guarda-corpo nos andares de cima e o pináculo (sorin).

Kit 2 (detalhado): pilares redondos sobre bases de pedra, consolos (tokyō) em degraus no topo de cada
pilar com a faixa de reboco atrás, telhas redondas modeladas com os discos no beiral, caibros em
duas camadas, espigões arredondados com sinos de vento, lanternas de papel nos cantos do primeiro
beiral, guarda-corpo com pilaretes de cebola (giboshi) e o pináculo de bronze torneado. A colisão e
as alturas dos beirais são as mesmas da versão anterior.

Os beirais formam uma escada para a Nagi: a primeira aba de colisão fica a ~2,95 m do chão e cada
uma das outras ~2,45 m acima da anterior e 0,9 m para dentro. De pé numa aba, do lado de fora do
beiral de cima, ela pula, agarra e sobe, como faz do chão. (Abas mais juntas, de 1,3 a 2,0 m, não
servem: encostada na borda de cima, a cápsula fica presa no meio do pulo.)

Rodar:  blender -b -P tools/blender/build-pagoda.py   (ou: npm run assets:build -- pagoda)
Gera:   assets-src/pagoda.blend, frontend/public/assets/models/pagoda.glb,
        docs/previews/pagoda.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

K = S.KEN
POD_H = 0.6      # altura do pódio de pedra
POD_OUT = 0.9    # quanto o pódio passa das paredes (fica debaixo do beiral)
BRACKET = 0.3    # faixa de mísulas entre o topo da parede e o telhado
DOOR_H = 1.95    # travessa acima das portas do 1º andar
SILL_H = 0.7     # travessa sob as janelas dos andares de cima (aparece logo acima do guarda-corpo)
SAG = 0.45       # curva dos telhados
BAND = 0.26      # a parede termina esse tanto abaixo de onde terminava: a faixa de reboco dos consolos
POST = 0.26      # pilares redondos (a colisão do corpo é uma caixa só, então eles não mudam nada no jogo)
# Inclinação média dos três telhados. Com mais que ~29 graus a colisão do telhado de cima passa
# dos 40 graus logo depois da aba e a Nagi não chega à ponta.
PITCH = math.radians(28)

# Um andar por linha. half: meia largura das paredes · wall: altura da parede · overhang: beiral ·
# lift: quanto os cantos levantam.
# half + overhang diminui 0,9 m por andar: de pé na aba de baixo, a Nagi precisa ficar do lado de
# fora do beiral de cima para pular e agarrar (com 0,7 m já não dá). As alturas das paredes saem
# da distância entre as abas (~2,45 m; o pulo alcança de 2,2 a 3,0 m).
TIERS = [
    dict(half=1.5 * K, wall=2.25, overhang=1.45, lift=0.45),
    dict(half=2.10, wall=1.55, overhang=1.18, lift=0.42),
    dict(half=1.45, wall=1.55, overhang=0.93, lift=0.38),
]


def ring(b, mat, half, y0, y1, faces='xXzZy'):
    """Caixa quadrada centrada na origem (laje do balcão)."""
    b.box(mat, (-half, y0, -half), (half, y1, half), along='x', faces=faces)


def ring_posts(half, n=3):
    """Pilares da volta de um corpo quadrado de `n` vãos: (x, z, é canto)."""
    xs = [-half + 2 * half * i / n for i in range(n + 1)]
    out = []
    for x in xs:
        for z in (-half, half):
            out.append((x, z, abs(x) > half - 1e-6))
    for z in xs[1:-1]:
        for x in (-half, half):
            out.append((x, z, False))
    return out


def brackets(b, half, y1, plate, steps):
    """
    Faixa de consolos entre o topo da parede e o forro do beiral: reboco branco atrás e um conjunto
    de consolos (blocos e braços de laca) em cima de cada pilar, saindo para fora; nos cantos, na
    diagonal também.
    """
    for (a, c) in (((-half, half), (half, half)), ((half, -half), (-half, -half)),
                   ((half, half), (half, -half)), ((-half, -half), (-half, half))):
        b.wall(a, c, y1 - 0.02, plate + 0.02, S.PLASTER)
    with b.details():
        for x, z, corner in ring_posts(half):
            if corner:
                out = (x, 0, z)
            elif abs(abs(z) - half) < 1e-6:
                out = (0, 0, z)
            else:
                out = (x, 0, 0)
            AD.bracket_set(b, x, z, y1, out, steps=steps if corner else 1, scale=0.8, reach=0.26,
                           corner=corner, arms=corner or steps > 1)


def balcony(b, half, y):
    """Balcão dos andares de cima: laje fina e guarda-corpo de laca, sem colisão (é enfeite)."""
    ring(b, S.LACQUER, half + 0.5, y - 0.08, y + 0.12, faces='xXzZyY')  # cobre o fim dos espigões de baixo
    r, top = half + 0.43, y + 0.12
    with b.details():
        for sign in (-1, 1):
            for sz in (-1, 1):   # cantos: pilarete com a cebola de bronze (giboshi)
                AD.column(b, S.LACQUER, sign * r, sz * r, top, top + 0.56, 0.05, n=8)
                AD.lathe(b, S.BRONZE, sign * r, sz * r,
                         [(0.055, top + 0.56), (0.075, top + 0.62), (0.05, top + 0.69), (0.0, top + 0.78)],
                         n=8, caps='y')
            for t in (-half / 3, half / 3):   # balaústres na linha dos pilares
                AD.column(b, S.LACQUER, t, sign * r, top, top + 0.5, 0.035, n=6, shape='chamfer')
                AD.column(b, S.LACQUER, sign * r, t, top, top + 0.5, 0.035, n=6, shape='chamfer')
        for h, sec in ((0.24, 0.05), (0.5, 0.07)):  # travessa do meio e corrimão
            ya = top + h
            for sign in (-1, 1):
                AD.chamfer_beam(b, S.LACQUER, (-r, ya, sign * r), (r, ya, sign * r), sec, sec)
                AD.chamfer_beam(b, S.LACQUER, (sign * r, ya, -r), (sign * r, ya, r), sec, sec)


def spire(b, y):
    """
    Pináculo (sorin) de bronze torneado: base quadrada, tigela emborcada (fukubachi), flor de lótus
    (ukebana), mastro com nove anéis, a chama recortada (suien) e a joia (hōju). `y` = ponta do telhado.
    """
    b.box(S.DARK, (-0.34, y - 0.3, -0.34), (0.34, y + 0.16, 0.34), faces='xXzZY')        # base (roban)
    AD.lathe(b, S.BRONZE, 0, 0, [(0.3, y + 0.16), (0.3, y + 0.2), (0.27, y + 0.3), (0.18, y + 0.4), (0.06, y + 0.44)],
             n=8, sharp=(1,))                                                            # tigela
    AD.lathe(b, S.BRONZE, 0, 0, [(0.06, y + 0.44), (0.2, y + 0.5), (0.28, y + 0.6), (0.24, y + 0.64), (0.05, y + 0.62)],
             n=8, sharp=(3,))                                                            # lótus
    rings_y, gap, n = y + 0.75, 0.26, 9
    top = rings_y + n * gap + 0.75
    AD.column(b, S.BRONZE, 0, 0, y + 0.6, top, 0.05, n=6)                                 # mastro
    with b.details():
        for i in range(n):
            ya, r = rings_y + i * gap, 0.36 - 0.02 * i
            AD.lathe(b, S.BRONZE, 0, 0, [(0.05, ya), (r, ya + 0.04), (0.05, ya + 0.08)], n=8, sharp=(1,))
        f0 = rings_y + n * gap + 0.02
        flame = [(0, 0), (0.12, 0.05), (0.27, 0.22), (0.2, 0.3), (0.24, 0.46), (0.1, 0.5), (0.06, 0.68),
                 (-0.06, 0.68), (-0.1, 0.5), (-0.24, 0.46), (-0.2, 0.3), (-0.27, 0.22), (-0.12, 0.05)]
        for ax in ((1, 0, 0), (0, 0, 1)):
            AD.extrude(b, S.BRONZE, flame, (0, f0, 0), ax, (0, 1, 0), 0.025)
    AD.lathe(b, S.BRONZE, 0, 0, [(0.0, top - 0.02), (0.08, top + 0.04), (0.09, top + 0.1), (0.05, top + 0.17),
                                 (0.0, top + 0.24)], n=8)                                 # joia
    b.col_prism([(-0.14, -0.1), (0.14, -0.1), (0.0, 0.16)], y, top)  # bloco fino, de três lados
    return top + 0.18


def build():
    b = Building('pagoda')
    pod = TIERS[0]['half'] + POD_OUT
    b.base((-pod, -pod, pod, pod), h=POD_H)
    # Capa de pedra lavrada em volta do pódio (só malha: passa 4 cm da colisão)
    b.box(S.GRANITE, (-pod - 0.04, POD_H - 0.1, -pod - 0.04), (pod + 0.04, POD_H + 0.01, pod + 0.04), faces='xXzZY')
    b.steps((0, POD_H, pod), '+z', 2.0, rise=0.15, run=0.32, mat=S.STONE)

    y = POD_H
    for i, tier in enumerate(TIERS):
        half, first, last = tier['half'], i == 0, i == len(TIERS) - 1
        rect = (-half, -half, half, half)
        y1 = y + tier['wall']
        plate = y1 + BRACKET
        top = y1 - BAND   # topo dos pilares e das paredes; daí até a placa, reboco com os consolos na frente
        bays = b.frame(rect, y, top, 3, 3, mat=S.LACQUER, post=POST, sill=first, rail=DOOR_H if first else SILL_H,
                       col=False, post_shape='round')
        if first:
            for x, z, _ in ring_posts(half):
                AD.stone_base(b, x, z, y - 0.02, y + 0.12, POST * 0.85, POST * 0.7)
        b.col_box((-half, y, -half), (half, plate, half))

        for side in bays.values():
            for j, (a, c) in enumerate(side):
                middle = j == 1
                if first and middle:    # porta de santuário, com reboco por cima da travessa
                    b.wall(a, c, y + S.BEAM, y + DOOR_H, 'shrine-door')
                    b.wall(a, c, y + DOOR_H, top, S.PLASTER)
                elif first:             # reboco com janela de treliça
                    b.wall(a, c, y, top, S.PLASTER)
                    inset = (c[0] - a[0]) * 0.2, (c[1] - a[1]) * 0.2
                    b.panel((a[0] + inset[0], a[1] + inset[1]), (c[0] - inset[0], c[1] - inset[1]),
                            y + 0.75, y + DOOR_H - 0.2, 'lattice')
                else:                   # andares de cima: reboco, com treliça no vão do meio
                    b.wall(a, c, y, top, S.PLASTER)
                    if middle:
                        b.panel(a, c, y + SILL_H + S.BEAM / 2, top - S.BEAM * 1.3, 'lattice')

        brackets(b, half, top, plate, steps=2 if first else 1)
        if not first:
            balcony(b, half, y)

        # Saia cortada onde nasce o andar de cima; o último telhado fecha em ponta
        eave = half + tier['overhang']
        cut = None if last else 1 - TIERS[i + 1]['half'] / eave
        roof = b.roof(rect, plate, S.ROOF_TILED, hip=1.0, cut=cut, overhang=tier['overhang'],
                      pitch=PITCH, sag=SAG, lift=tier['lift'], corner_span=eave * 0.42, detail=True,
                      fascia_mat=S.LACQUER, rafter_mat=S.LACQUER, bells=(i == 1))
        if first:   # lanternas de papel penduradas nos cantos do primeiro beiral
            with b.details():
                for tip in roof['tips']:
                    AD.paper_lantern(b, tip.x, tip.y - 0.12, tip.z, cord=0.3, n=6)
        y = roof['ridge_y']

    spire(b, y)
    return b


CLOSE = [
    ('eave', dict(az=35, el=12, center=(2.7, 3.1, 2.7), size=3.6)),
    ('spire', dict(az=20, el=8, center=(0, 11.2, 0), size=4.2)),
    ('brackets', dict(az=20, el=-12, center=(1.6, 2.75, 3.4), size=3.4)),
]
finish(build(), budget=15000, closeups=CLOSE)
