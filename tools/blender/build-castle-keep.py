"""
Torre principal de castelo (tenshu pequeno): base alta de pedra com as faces inclinadas (ishigaki)
e cantos de pedra lavrada; três andares brancos que diminuem para cima (6 x 5, 4 x 3 e 2 x 2 ken),
com saia de tábuas escuras deitadas, seteiras e janelas de treliça com tampa; um telhado de telha
em saia, de cantos levantados, em volta do 1º e do 2º andar (o do 1º com um frontão triangular,
chidori-hafu, no meio de cada face comprida); o 3º andar é um mirante com sacada e guarda-corpo a
toda a volta, erguido num tambor de tábuas, sob um irimoya de cumeeira marcada e telhões nas
pontas. Na face da frente (+z) uma escadaria larga de pedra sobe até a porta dupla de tábuas com
ferragens de bronze, no nível do topo da base (fechada: a Nagi não entra).

Kit 2 (detalhado): telhados de telha redonda modelada, com discos no beiral, espigões arredondados,
cumeeira em camadas e beiral de reboco branco sobre caibros rebocados, como nos castelos; frontões
com aguinhas de telha que descem até o vale da saia, tábuas de empena rebocadas, telha de demônio e
enfeite (gegyo) de bronze; dois peixes de bronze (shachihoko) em pé nas pontas da cumeeira de cima;
janelas de grade com moldura de reboco em relevo e barras modeladas, tampas de tábuas nas do 1º
andar e folhas de correr recolhidas nas do 2º; ripas sobre as tábuas escuras; base com capa de pedra
lavrada no topo e cantos de blocos alternados salientes; porta com chapas e argolas de bronze;
pilaretes chanfrados com cebolas de bronze na sacada. A colisão é a mesma da versão anterior.

Caminho da Nagi (cada patamar de 2,3 a 2,9 m acima do anterior):
  escadaria -> patamar da porta (3,6 m) -> aba da 1ª saia -> aba da 2ª saia -> sacada do mirante
  -> aba do telhado de cima -> cumeeira.
Em cada patamar ela fica do lado de fora da borda de cima, pula, agarra e sobe (da 1ª aba para
cima, por qualquer um dos quatro lados). A base (3,6 m, faces a 80 graus) não se sobe; do patamar
ela anda pela saliência de pedra em volta do 1º andar, debaixo do beiral.

Colisão (limite de 160 triângulos): a base é um prisma reto e cada andar uma caixa; os
telhados usam os sólidos do kit, mas pela função `tiled` daqui, que desenha o telhado curvo sem
colisão e pede ao kit só a colisão de um telhado reto equivalente (aba + um tronco nas saias, dois
no irimoya), que gasta menos. Frontões, guarda-corpo e enfeites não têm colisão. Patamar e
escadaria são um sólido só, largo até a face de fora das guias de pedra, e os pilares do pé das
guias têm bloco próprio.

Rodar:  blender -b -P tools/blender/build-castle-keep.py   (ou: npm run assets:build -- castle-keep)
Gera:   assets-src/castle-keep.blend, frontend/public/assets/models/castle-keep.glb,
        docs/previews/castle-keep.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

K = S.KEN
T = S.TILE_M
TH = S.ROOF_TILED['thickness']

BASE_H = 3.6                          # altura da base de pedra (e nível da porta)
LEDGE = 0.3                           # saliência plana de pedra lavrada em volta do 1º andar, no topo da base
BATTER = 0.6                          # quanto cada face da base recua do pé ao topo (80 graus)
# Colisão da base: prisma de faces VERTICAIS, 0,2 m além da quina de cima (e 0,4 m atrás do pé). Com a
# face inclinada na colisão, o controle dá a Nagi por "no chão" encostada nela: pulando contra a base
# ela ficava parada no meio da parede e subia aos pulos (simulado).
COL_OUT = 0.5
BODY1 = (3 * K, 2.5 * K)              # 1º andar, 6 x 5 ken, alinhado ao topo da base
BODY2 = (2 * K, 1.5 * K)              # 2º andar, 4 x 3 ken
BODY3 = (K, K)                        # mirante, 2 x 2 ken
CROWN = (BODY1[0] + LEDGE, BODY1[1] + LEDGE)                      # base no topo: 11,5 x 9,7 m
FOOT = (CROWN[0] + BATTER, CROWN[1] + BATTER)                     # base no pé: 12,7 x 10,9 m
COPE, COPE_H = 0.1, 0.24             # capa de pedra lavrada no topo da base: quanto sai da face e altura
CORNER = 0.08                         # quanto as pedras dos cantos saem da face
BOARDS1 = 1.1                         # altura da saia de tábuas do 1º andar
BOARDS2 = 0.62                        # idem, 2º andar

# Beirais. De pé numa aba (0,9 m de largura) a Nagi precisa estar do lado de fora da borda de cima.
OV1, OV2, OV3 = 1.0, 1.3, 0.8
BALCONY = 1.4                         # largura da sacada: 0,6 m além do beiral de cima (ela pula dali)
LIP3 = 0.5                            # aba do telhado de cima (mais curta: o telhado é pequeno)
# Degraus da subida: patamar -> aba 1 -> aba 2 -> sacada -> aba 3
STEP1, STEP2, STEP3, STEP4 = 2.75, 2.9, 2.3, 2.75
PITCH = math.radians(28)              # saias
PITCH3 = math.radians(28)             # telhado de cima (mais que isso e a colisão passa de 40 graus depois da aba)
SAG, SAG3 = 0.35, 0.3
HIP3 = 0.5                            # irimoya: quatro águas até metade da subida, empena daí para cima

# Entrada
DOOR_W, DOOR_H = 2.4, 2.1
LAND_W = 3.6                          # largura do patamar e da escadaria
LAND_Z = BODY1[1] + OV1 + 0.95        # o patamar passa do beiral: é dali que ela pula para a 1ª aba
RISE, RUN, NSTEPS = 0.2, 0.28, 18     # 35,5 graus

# Telhados do kit 2: beiral de reboco branco (como nos castelos) sobre caibros também rebocados
EAVES = dict(detail=True, fascia_mat=S.PLASTER, rafter_mat=S.PLASTER)

AXES = {  # lado -> (eixo ao longo da parede, sinal para fora, face escondida de uma caixa encostada)
    'front': ('x', 1, 'z'), 'back': ('x', -1, 'Z'), 'right': ('z', 1, 'x'), 'left': ('z', -1, 'X'),
}


def P(side, body, s, y, d=0.0):
    """Ponto na parede `side` de um corpo de meias medidas `body` = (hx, hz): `s` ao longo, `d` para fora."""
    axis, sign, _ = AXES[side]
    return (s, y, sign * (body[1] + d)) if axis == 'x' else (sign * (body[0] + d), y, s)


def length(side, body):
    """Meio comprimento da parede `side`."""
    return body[0] if AXES[side][0] == 'x' else body[1]


def normal(side):
    axis, sign, _ = AXES[side]
    return (0, 0, sign) if axis == 'x' else (sign, 0, 0)


def side_box(b, mat, side, body, s0, s1, y0, y1, depth, along=None, back=0.0, faces=None):
    """Caixa encostada na parede, saindo `depth` para fora (sem a face de trás)."""
    axis, _, hidden = AXES[side]
    b.box(mat, P(side, body, s0, y0, back), P(side, body, s1, y1, depth), along=along or axis,
          faces=(faces or 'xXyYzZ').replace(hidden, ''))


def faces_of(side, ends=True, top=True, bottom=True):
    """Faces de uma caixa encostada na parede `side`: a da frente, as pontas e o topo e o fundo pedidos."""
    axis, sign, _ = AXES[side]
    out = AXES[side][2].swapcase()   # a face da frente é a oposta à escondida
    f = out + (axis + axis.upper() if ends else '')
    return f + ('Y' if top else '') + ('y' if bottom else '')


def molding(b, mat, side, body, s0, s1, y0, y1, bar, depth, back=0.0):
    """
    Moldura em relevo (verga, peitoril e duas ombreiras) em volta do vão s0..s1 x y0..y1, com
    réguas de largura `bar` saindo de `back` a `depth` da parede.
    """
    side_box(b, mat, side, body, s0 - bar, s1 + bar, y1, y1 + bar, depth, back=back)
    side_box(b, mat, side, body, s0 - bar, s1 + bar, y0 - bar, y0, depth, back=back)
    for a, c in ((s0 - bar, s0), (s1, s1 + bar)):
        side_box(b, mat, side, body, a, c, y0, y1, depth, back=back, faces=faces_of(side, top=False, bottom=False))


def span(side, body, s0, s1):
    """Dois pontos de planta sobre a parede (para b.panel)."""
    a, c = P(side, body, s0, 0), P(side, body, s1, 0)
    return (a[0], a[2]), (c[0], c[2])


def plaster(b, side, body, y0, y1):
    """Pano de reboco da parede inteira."""
    h = length(side, body)
    b.quad(S.PLASTER, [P(side, body, -h, y0), P(side, body, h, y0), P(side, body, h, y1), P(side, body, -h, y1)],
           out=normal(side))


def clapboards(b, side, body, y0, y1, rows, s0=None, s1=None, cap=True):
    """Tábuas escuras deitadas e sobrepostas (shitami-ita), de s0 a s1; cada uma sai 4 cm em baixo."""
    h = length(side, body)
    s0, s1 = -h if s0 is None else s0, h if s1 is None else s1
    axis = AXES[side][0]
    n = normal(side)
    rh = (y1 - y0) / rows
    for i in range(rows):
        ya, yb = y0 + i * rh, y0 + (i + 1) * rh
        pts = [P(side, body, s0, ya, 0.05), P(side, body, s1, ya, 0.05), P(side, body, s1, yb, 0.01), P(side, body, s0, yb, 0.01)]
        uvs = [(ya / T, s0 / T), (ya / T, s1 / T), (yb / T, s1 / T), (yb / T, s0 / T)]  # veio deitado
        b.quad(S.DARK, pts, uvs, out=n)
    for s, e in ((s0, -1), (s1, 1)):  # fecha as pontas
        b.quad(S.DARK, [P(side, body, s, y0, 0.0), P(side, body, s, y0, 0.05), P(side, body, s, y1, 0.05), P(side, body, s, y1, 0.0)],
               out=(e, 0, 0) if axis == 'x' else (0, 0, e))
    if cap:  # régua sobre as tábuas
        side_box(b, S.DARK, side, body, s0 - 0.06, s1 + 0.06, y1 - 0.02, y1 + 0.1, 0.07)
    # ripas verticais (oshibuchi) prendendo as tábuas, a cada ~1,2 m
    n = max(1, round((s1 - s0) / 1.2))
    with b.details():
        for k in range(n + 1):
            s = s0 + 0.05 + (s1 - s0 - 0.1) * k / n
            side_box(b, S.DARK, side, body, s - 0.035, s + 0.035, y0, y1 - 0.02, 0.085,
                     faces=faces_of(side, top=False, bottom=False))


def loophole(b, side, body, s, y, w=0.2, h=0.34):
    """Seteira: moldura grossa de reboco com o vão escuro recuado."""
    side_box(b, S.PLASTER, side, body, s - w / 2 - 0.1, s + w / 2 + 0.1, y - 0.1, y + h + 0.1, 0.07)
    b.quad(S.DARK, [P(side, body, s - w / 2, y, 0.082), P(side, body, s + w / 2, y, 0.082),
                    P(side, body, s + w / 2, y + h, 0.082), P(side, body, s - w / 2, y + h, 0.082)], out=normal(side))


def window(b, side, body, s, y0, w, h, flap=True, shutters=False):
    """
    Janela de grade (renji-mado): fundo de treliça escura, moldura de
    reboco em relevo por fora (o vão parece fundo) e grade de barras rebocadas na frente.
    `flap`: tampa de tábuas aberta para cima em duas escoras.
    `shutters`: duas folhas de tábuas de correr, recolhidas dos dois lados.
    """
    s0, s1, y1 = s - w / 2, s + w / 2, y0 + h
    b.panel(*span(side, body, s0, s1), y0, y1, 'lattice', offset=0.012)
    molding(b, S.PLASTER, side, body, s0 - 0.05, s1 + 0.05, y0 - 0.05, y1 + 0.05, 0.1, 0.13)   # reboco
    with b.details():
        n = max(3, round(w / 0.2))
        for k in range(1, n):   # barras
            sb = s0 + w * k / n
            side_box(b, S.PLASTER, side, body, sb - 0.025, sb + 0.025, y0, y1, 0.065, back=0.015,
                     faces=faces_of(side, top=False, bottom=False))
    if shutters:
        half = w / 2 * 0.82
        with b.details():
            for a in (s0 - 0.17 - half, s1 + 0.17):
                side_box(b, S.DARK, side, body, a, a + half, y0 - 0.06, y1 + 0.06, 0.05)
            side_box(b, S.DARK, side, body, s0 - 0.2 - half, s1 + 0.2 + half, y1 + 0.18, y1 + 0.24, 0.08)  # trilho
    if not flap:
        return
    reach = min(0.8, h + 0.1)
    top, low = P(side, body, s, y1 + 0.18, 0.14), P(side, body, s, y1 - 0.2, 0.14 + reach)
    b.beam(S.WOOD, top, low, w + 0.34, 0.045)
    for e in (-1, 1):
        sp = s + e * (w / 2 + 0.08)
        b.beam(S.DARK, P(side, body, sp, y0 - 0.05, 0.13), P(side, body, sp, y1 - 0.24, 0.14 + reach - 0.06), 0.04, 0.04,
               ends=False, bottom=False)


def roof_collision(b, rect, plate_y, **over):
    """
    Só a colisão de um telhado do kit (aba + troncos convexos): chama `b.roof` com a malha desviada
    para fora da construção. Nada é escrito direto em `b.col`, e o telhado não entra no relatório.
    """
    parts, roofs = b.parts, b.roofs
    b.parts, b.roofs = {}, []
    try:
        return b.roof(rect, plate_y, S.ROOF_TILED, sag=0.0, lift=0.0, **over)
    finally:
        b.parts, b.roofs = parts, roofs


def tiled(b, rect, lip_y, overhang, pitch, sag, hip=1.0, cut=None, lip=0.9, hip_col=1.0, **over):
    """
    Telhado de telha do kit com a aba de colisão na altura `lip_y` (o topo da parede sai daí).
    A malha é a do kit, curva (`sag`), sem colisão. A colisão também é a do kit (`roof`), mas a de
    um telhado RETO e sem corte que passa pela aba e pelo fim do telhado curvo (`roof_collision`):
    aba + um tronco só nas saias (18 triângulos em vez de 30) e dois no irimoya.
    `hip_col`: hip do telhado de colisão (1 = quatro águas, um tronco só; num irimoya, o mesmo
    `hip` do desenho dá dois troncos, com as águas das pontas e a cumeeira no lugar).
    Devolve o dict de `roof` com lip_y = aba de colisão, mais `y(t)` (perfil desenhado) e `slope`.
    """
    x0, z0, x1, z1 = rect
    ez = min(x1 - x0, z1 - z0) / 2 + overhang
    rise = math.tan(pitch) * ez
    tw = overhang / ez
    tl = min(lip, ez * 0.6) / ez

    def prof(t):
        return rise * ((1 - sag) * t + sag * t * t)

    plate = lip_y - TH + prof(tw) - prof(tl / 2)
    info = b.roof(rect, plate, S.ROOF_TILED, hip=hip, cut=cut, overhang=overhang, pitch=pitch, sag=sag, lip=lip,
                  col=False, **over)

    # Telhado reto de colisão: mesma aba, e a água chega à altura do telhado desenhado em t_fit
    t_fit = 1.0 if cut is None else cut
    if tl + 0.08 < hip_col < 0.92:     # irimoya: dois troncos, que seguem a reta do telhado de colisão
        rise_col = (info['eave_y'] + prof(t_fit) - lip_y) / (t_fit - tl / 2)
        grade = rise_col * (hip_col - tl / 2) / (hip_col - tl)   # o 1º tronco nasce na aba, mais baixa
    else:                              # um tronco só, da aba ao fim
        grade = (info['eave_y'] + prof(t_fit) - lip_y) / (t_fit - tl)
        rise_col = grade * (1 - tl) / (1 - tl / 2)
    plate_col = lip_y - rise_col * tl / 2 - TH + rise_col * tw
    col = roof_collision(b, rect, plate_col, hip=hip_col, overhang=overhang, pitch=math.atan(rise_col / ez), lip=lip,
                         axis=info['axis'])
    info['lip_y'] = col['lip_y']
    info['y'] = lambda t: info['eave_y'] + prof(t)
    info['ez'] = ez
    info['slope'] = math.degrees(math.atan(grade / ez))
    return info


def stone_base(b):
    """Base em tronco de pirâmide, com fiadas alternadas de pedra lavrada nos cantos (sangi-zumi)."""
    def body(y):
        f = y / BASE_H
        return (FOOT[0] + (CROWN[0] - FOOT[0]) * f, FOOT[1] + (CROWN[1] - FOOT[1]) * f)

    courses = 5
    ch = BASE_H / courses
    for side in AXES:
        n = normal(side)
        lf, lt, lb = length(side, FOOT), length(side, CROWN), length(side, BODY1)
        b.quad(S.STONE, [P(side, FOOT, -lf, 0), P(side, FOOT, lf, 0), P(side, CROWN, lt, BASE_H), P(side, CROWN, -lt, BASE_H)],
               out=n)
        # capa de pedra lavrada: a saliência plana em volta do 1º andar
        b.quad(S.GRANITE, [P(side, CROWN, -lt, BASE_H), P(side, CROWN, lt, BASE_H), P(side, BODY1, lb, BASE_H), P(side, BODY1, -lb, BASE_H)],
               out=(0, 1, 0))
        # capa de pedra lavrada no topo: faixa reta saindo COPE da face, topo rente à saliência
        ya = BASE_H - COPE_H
        la = length(side, body(ya))
        b.quad(S.GRANITE, [P(side, CROWN, -lt - COPE, ya, COPE), P(side, CROWN, lt + COPE, ya, COPE),
                           P(side, CROWN, lt + COPE, BASE_H, COPE), P(side, CROWN, -lt - COPE, BASE_H, COPE)], out=n)
        b.quad(S.GRANITE, [P(side, CROWN, -lt - COPE, BASE_H, COPE), P(side, CROWN, lt + COPE, BASE_H, COPE),
                           P(side, CROWN, lt, BASE_H), P(side, CROWN, -lt, BASE_H)], out=(0, 1, 0))
        b.quad(S.GRANITE, [P(side, body(ya), -la, ya), P(side, body(ya), la, ya),
                           P(side, CROWN, lt + COPE, ya, COPE), P(side, CROWN, -lt - COPE, ya, COPE)], out=(0, -1, 0))
        # cantos de pedra lavrada em fiadas alternadas (sangi-zumi): blocos compridos e curtos
        # trançados de um lado e do outro, saindo CORNER da face, até a capa
        parity = 0 if AXES[side][0] == 'x' else 1
        d = CORNER
        for i in range(courses):
            y0, y1 = i * ch, min((i + 1) * ch, ya)
            w = 1.15 if (i + parity) % 2 == 0 else 0.6
            b0, b1 = body(y0), body(y1)
            l0, l1 = length(side, b0), length(side, b1)
            for e in (1, -1):
                f0, f1 = P(side, b0, e * (l0 + d), y0, d), P(side, b1, e * (l1 + d), y1, d)       # quina (na diagonal)
                i0, i1 = P(side, b0, e * (l0 - w), y0, d), P(side, b1, e * (l1 - w), y1, d)       # ponta de dentro
                b.quad(S.GRANITE, [f0, i0, i1, f1], out=n)
                b.quad(S.GRANITE, [P(side, b0, e * (l0 - w), y0), i0, i1, P(side, b1, e * (l1 - w), y1)],
                       out=(-e, 0, 0) if AXES[side][0] == 'x' else (0, 0, -e))
                b.quad(S.GRANITE, [P(side, b1, e * l1, y1), P(side, b1, e * (l1 - w), y1), i1, f1], out=(0, 1, 0))
                if i:
                    b.quad(S.GRANITE, [P(side, b0, e * l0, y0), P(side, b0, e * (l0 - w), y0), i0, f0], out=(0, -1, 0))
    hx, hz = BODY1[0] + COL_OUT, BODY1[1] + COL_OUT
    b.col_prism([(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)], 0.0, BASE_H)


def entrance(b):
    """Escadaria de pedra com patamar, e a porta dupla de tábuas com ferragens de bronze."""
    hz, y = BODY1[1], BASE_H
    w = LAND_W / 2
    # patamar (as laterais nascem dentro da face inclinada da base) e escadaria
    z0 = CROWN[1]
    b.box(S.STONE, (-w, 0, z0), (w, y - 0.14, LAND_Z), faces='xXZ')
    b.box(S.GRANITE, (-w - 0.06, y - 0.14, z0), (w + 0.06, y, LAND_Z + 0.04), along='x', faces='xXyYZ')
    b.steps((0, y - 0.0, LAND_Z), '+z', LAND_W, rise=RISE, run=RUN, mat=S.STONE, col=False)
    run = NSTEPS * RUN
    for e in (-1, 1):   # guias de pedra lavrada ao longo da escadaria
        x = e * (w + 0.08)
        b.beam(S.GRANITE, (x, y - 0.02, LAND_Z), (x, RISE - 0.02, LAND_Z + run - RUN), 0.3, 0.36, bottom=False)
        b.box(S.GRANITE, (x - 0.2, 0, LAND_Z + run - RUN - 0.1), (x + 0.2, 0.55, LAND_Z + run + 0.3), faces='xXzZY')
        # pilar de pedra no pé da guia: bloco próprio (0,55 m, não se sobe andando; a passagem fica com 3,36 m)
        b.col_box((x - 0.2, 0, LAND_Z + run - RUN - 0.1), (x + 0.2, 0.55, LAND_Z + run + 0.3))
    # Colisão do patamar e da escadaria num sólido só (perfil em z/y estendido em x), largo até a
    # face de fora das guias de pedra: sem isso ela andava pelas guias e, do chão ao lado da escada,
    # entrava nelas. A rampa é a mesma da escada do kit (passa pela quina de cada degrau).
    gx = w + 0.08 + 0.15 + 0.02
    n = max(1, math.ceil(y / RISE - 1e-6))   # degraus, como em b.steps
    b.col_extrude([(z0, 0.0), (z0, y), (LAND_Z, y), (LAND_Z + n * RUN, 0.0)], -gx, gx)

    # porta: duas folhas de tábuas, batente escuro, verga com ponteiras de bronze, soleira de pedra
    d, top = DOOR_W / 2, y + DOOR_H
    b.panel((-d, hz), (d, hz), y + 0.06, top, 'door', panels=2, offset=0.06)
    for e in (-1, 1):
        x0, x1 = sorted((e * d, e * (d + 0.2)))
        b.box(S.DARK, (x0, y, hz), (x1, top, hz + 0.14), faces='xXZ')
    b.box(S.DARK, (-d - 0.34, top, hz), (d + 0.34, top + 0.22, hz + 0.18), along='x', faces='xXyYZ')
    for e in (-1, 1):
        x0, x1 = sorted((e * (d + 0.3), e * (d + 0.42)))
        b.box(S.BRONZE, (x0, top - 0.03, hz), (x1, top + 0.25, hz + 0.21), faces='xXyYZ')     # ponteira da verga
        x0, x1 = sorted((e * 0.07, e * 0.25))
        b.box(S.BRONZE, (x0, y + 0.95, hz + 0.06), (x1, y + 1.17, hz + 0.11), faces='xXyYZ')  # espelho da argola
        with b.details():
            for yy in (y + 0.3, y + 1.0, y + 1.75):   # chapas de bronze atravessando a folha
                x0, x1 = sorted((e * 0.06, e * (d - 0.04)))
                if yy == y + 1.0:
                    x0, x1 = sorted((e * 0.3, e * (d - 0.04)))   # a do meio para antes da argola
                b.box(S.BRONZE, (x0, yy, hz + 0.06), (x1, yy + 0.1, hz + 0.085), along='x', faces='xXyYZ')
            ring = [Vector((e * 0.16 + 0.09 * math.sin(2 * math.pi * k / 8), y + 0.97 - 0.09 + 0.09 * math.cos(2 * math.pi * k / 8),
                            hz + 0.14)) for k in range(9)]
            AD.rope(b, S.BRONZE, ring, 0.014, n=4)   # argola
            for yy in (y + 0.06, top - 0.06):            # cantoneiras nos cantos de fora
                x0, x1 = sorted((e * (d - 0.3), e * (d - 0.02)))
                b.box(S.BRONZE, (x0, min(yy, yy + (0.24 if yy < top - 1 else -0.24)), hz + 0.06),
                      (x1, max(yy, yy + (0.24 if yy < top - 1 else -0.24)), hz + 0.08), faces='xXyYZ')
    b.box(S.BRONZE, (-0.035, y + 0.06, hz + 0.06), (0.035, top, hz + 0.095), faces='xXZ')     # batedor central
    b.box(S.GRANITE, (-d - 0.2, y, hz), (d + 0.2, y + 0.06, hz + 0.3), along='x', faces='xXYZ')


def chidori_hafu(b, roof, sign):
    """
    Frontão triangular (chidori-hafu) no meio da água `sign` (+1 frente, -1 fundos) da 1ª saia:
    duas aguinhas de telha redonda que descem até encontrar a saia (o vale segue a curva dela), a
    empena de reboco com respiro, tábuas de empena rebocadas e o enfeite (gegyo) de
    bronze, e a cumeeirinha com a telha de demônio na frente, que morre na parede do 2º andar.
    Sem colisão (a Nagi atravessa andando pela saia). Fica atrás da aba, que continua livre.
    """
    ez, y, cut = roof['ez'], roof['y'], roof['cut']
    tf, w, height, out, th = 0.2, 1.7, 1.0, 0.2, 0.12
    zf = ez * (1 - tf)            # empena
    zo = zf + out                 # frente das tábuas de empena
    yb = y(tf) + 0.2              # beiral das aguinhas, acima das telhas da saia
    ya = yb + height
    front = (0, 0, sign)

    def Q(x, yy, z):
        return (x, yy, sign * z)

    def z_at(yy):
        """z da água da saia na altura yy (a parede do 2º andar, se passar do corte), 5 cm para dentro."""
        if yy >= y(cut):
            return ez * (1 - cut)
        lo, hi = 0.0, cut
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if y(mid) < yy else (lo, mid)
        return ez * (1 - lo) - 0.05

    def yc(x):                    # altura da aguinha a x do meio
        return ya - (ya - yb) * abs(x) / w

    def reach(z):                 # até onde (x) a aguinha chega na fiada z, antes do vale
        lo, hi = 0.0, w
        for _ in range(25):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if z_at(yc(mid)) <= z else (lo, mid)
        return lo

    xs = [w * k / 4 for k in range(5)]
    for e in (1, -1):
        for xa, xb in zip(xs, xs[1:]):   # água, em faixas que terminam no vale
            b.quad(S.TILE, [Q(e * xa, yc(xa), zo), Q(e * xb, yc(xb), zo), Q(e * xb, yc(xb), z_at(yc(xb))),
                            Q(e * xa, yc(xa), z_at(yc(xa)))], out=(e * 0.6, 1, 0))
        b.quad(S.DARK, [Q(0, ya - th, zo), Q(e * w, yb - th, zo), Q(e * w, yb - th, zf), Q(0, ya - th, zf)],
               out=(-e * 0.5, -1, 0))                                                   # forro
        b.quad(S.PLASTER, [Q(0, ya, zo), Q(e * w, yb, zo), Q(e * w, yb - th, zo), Q(0, ya - th, zo)], out=front)
        b.quad(S.PLASTER, [Q(e * w, yb, zo), Q(e * w, yb, zf), Q(e * w, yb - th, zf), Q(e * w, yb - th, zo)],
               out=(e, 0, 0))
    gb = y(tf) - 0.08             # a empena desce até dentro da saia
    b.quad(S.PLASTER, [Q(-w, gb, zf), Q(w, gb, zf), Q(w, yb - th, zf), Q(-w, yb - th, zf)], out=front)
    b.quad(S.PLASTER, [Q(-w, yb - th, zf), Q(w, yb - th, zf), Q(0, ya - th, zf)], out=front)
    z0, z1 = sorted((sign * zf, sign * (zf + 0.03)))
    b.box(S.DARK, (-0.22, yb + 0.12, z0), (0.22, yb + 0.46, z1), faces='xXyYzZ')            # respiro da empena
    zr = z_at(ya)
    b.box(S.TILE, (-0.13, ya - 0.04, min(sign * zr, sign * (zo + 0.04))), (0.13, ya + 0.08, max(sign * zr, sign * (zo + 0.04))),
          along='z', faces='xXYzZ')                                                      # cumeeirinha
    with b.details():
        AD.rope(b, S.TILE, [Q(0, ya + 0.1, zr), Q(0, ya + 0.1, zo + 0.06)], 0.08, n=6, caps=True)
        AD.onigawara(b, S.TILE, Q(0, ya - 0.06, zo + 0.08), front, width=0.46, height=0.42, depth=0.1)
        # telhas redondas descendo as aguinhas (até o beiral, ou até o vale com a saia)
        up_n = [Vector((e * (ya - yb), w, 0)).normalized() for e in (1, -1)]
        z = zo - 0.12
        while z > zr + 0.1:
            for e, nrm in zip((1, -1), up_n):
                along = Vector((-e * w, ya - yb, 0)).normalized()
                lim = w if z_at(yb) <= z else reach(z)
                if lim < 0.3:
                    continue
                low, high = Vector(Q(e * (lim + (0.02 if lim >= w else 0.0)), yc(lim) + 0.01, z)), Vector(Q(e * 0.12, yc(0.12) + 0.01, z))
                stations = [(low, along, Vector((0, 0, 1)), nrm), (high, along, Vector((0, 0, 1)), nrm)]
                AD.half_roll(b, S.TILE, stations, S.TILE_R, end_disc=S.TILE_R * 1.25 if lim >= w else None)
            z -= S.TILE_PITCH
        for e in (1, -1):   # beiradas: rolo sobre a tábua de empena
            AD.rope(b, S.TILE, [Q(0, ya + 0.04, zo - 0.04), Q(e * (w + 0.03), yb + 0.04, zo - 0.04)], 0.075, n=5, caps=True)
        gw = 0.22   # enfeite de bronze (gegyo) pendurado no vértice
        prof = [(-gw, 0.0), (-gw * 0.75, -0.1), (-gw * 0.35, -0.14), (0.0, -0.3), (gw * 0.35, -0.14), (gw * 0.75, -0.1),
                (gw, 0.0), (0.0, 0.06)]
        AD.extrude(b, S.BRONZE, prof, Q(0, ya - th + 0.02, zo + 0.025), (1, 0, 0), (0, 1, 0), 0.05)


def fish_profile(body=False):
    """
    Peixe da cumeeira (shachihoko) de perfil: [(u, v)] com u para fora da cumeeira e v para cima, em
    unidades da altura. Corpo gordo em arco ao longo de uma curva (cabeça embaixo, de boca aberta e
    focinho para o meio da cumeeira; costas arqueadas para fora, com a nadadeira em dentes), o
    pedúnculo fino e o rabo aberto em dois lobos, virado para dentro, lá em cima.
    `body`: só o miolo do corpo e da cabeça, mais estreito (a camada grossa do meio).
    """
    p0, p1, p2, p3 = (-0.10, 0.14), (0.30, 0.30), (0.22, 0.70), (0.0, 0.82)

    def curve(t):
        k = 1 - t
        c = [k ** 3, 3 * k * k * t, 3 * k * t * t, t ** 3]
        pt = [sum(w * q[i] for w, q in zip(c, (p0, p1, p2, p3))) for i in (0, 1)]
        d = [3 * k * k * (p1[i] - p0[i]) + 6 * k * t * (p2[i] - p1[i]) + 3 * t * t * (p3[i] - p2[i]) for i in (0, 1)]
        n = math.hypot(*d)
        return pt, (d[1] / n, -d[0] / n)   # normal para o lado das costas

    def radius(t):
        return (0.17 - 0.03 * t - 0.105 * t * t) * (0.78 if body else 1.0)

    steps = 4 if body else 6
    fin = {} if body else {2: 0.08, 3: 0.09, 4: 0.06}   # dentes da nadadeira das costas
    back, belly = [], []
    for k in range(steps + 1):
        t = k / steps * (0.85 if body else 1.0)
        (u, v), (nu, nv) = curve(t)
        r = radius(t)
        rb = r + fin.get(k, 0.0)
        back.append((u + nu * rb, v + nv * rb))
        belly.append((u - nu * r, v - nv * r))
    if body:
        return back + list(reversed(belly)) + [(-0.25, 0.24), (-0.33, 0.15), (-0.2, 0.02)]
    (tu, tv), _ = curve(1.0)
    tail = [(tu + 0.06, tv + 0.25), (tu - 0.06, tv + 0.1), (tu - 0.26, tv + 0.13)]
    face = [(-0.29, 0.27), (-0.41, 0.17), (-0.24, 0.115), (-0.36, 0.05), (-0.2, -0.02)]
    return back + tail + list(reversed(belly)) + face


def shachihoko(b, x, y, e, size=0.85):
    """
    Peixe de bronze em pé na ponta da cumeeira, em (x, y); `e` = +1 ponta da direita, -1 da esquerda.
    Duas camadas do perfil (a inteira, fina, com nadadeiras e rabo; e o miolo, grosso), olhos e as
    nadadeiras do peito abertas para os lados.
    """
    def scaled(prof):
        return [(u * size, v * size) for u, v in prof]

    AD.extrude(b, S.BRONZE, scaled(fish_profile()), (x, y, 0.0), (e, 0, 0), (0, 1, 0), 0.1 * size)
    AD.extrude(b, S.BRONZE, scaled(fish_profile(body=True)), (x, y, 0.0), (e, 0, 0), (0, 1, 0), 0.24 * size)
    eye = [(0.035 * math.cos(math.pi * k / 3), 0.035 * math.sin(math.pi * k / 3)) for k in range(6)]
    fin = scaled([(0.0, 0.0), (0.12, 0.06), (0.2, -0.05), (0.05, -0.07)])
    for sz in (1, -1):
        AD.extrude(b, S.DARK, eye, (x - e * 0.2 * size, y + 0.2 * size, sz * (0.12 * size + 0.01)), (1, 0, 0), (0, 1, 0), 0.03)
        AD.extrude(b, S.BRONZE, fin, (x - e * 0.02 * size, y + 0.36 * size, sz * 0.1 * size), (-e * 0.4, 0, sz), (0, 1, 0), 0.025)


def balcony(b, y):
    """Sacada do mirante: mísulas em degrau, laje de tábuas e guarda-corpo (enfeite, sem colisão)."""
    h = BODY3[0]
    r = h + BALCONY
    for half, y0, y1 in ((h + 0.3, y - 0.56, y - 0.34), (h + 0.75, y - 0.34, y - 0.12)):
        b.box(S.DARK, (-half, y0, -half), (half, y1, half), along='x', faces='xXzZy')
    b.box(S.WOOD, (-r, y - 0.12, -r), (r, y, r), along='x', faces='xXzZyY')
    b.col_box((-r, y - 0.34, -r), (r, y, r))
    # guarda-corpo: pilaretes nos cantos e a cada ~2 m, corrimão e travessa que passam dos cantos
    e, top = r - 0.07, 0.85
    mids = [e * f for f in (-0.34, 0.34)]
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.post(sx * e, sz * e, y, y + top + 0.08, size=0.1, col=False, shape='chamfer')
            with b.details():   # cebola de bronze (giboshi) no pilarete do canto
                yt = y + top + 0.08
                AD.lathe(b, S.BRONZE, sx * e, sz * e, [(0.07, yt), (0.075, yt + 0.09), (0.0, yt + 0.2)],
                         n=6, caps='y')
        for m in mids:
            b.post(m, sx * e, y, y + top, size=0.07, col=False, shape='chamfer')
            b.post(sx * e, m, y, y + top, size=0.07, col=False, shape='chamfer')
        for hgt, sec in ((top, 0.08), (top * 0.45, 0.05)):
            b.beam(S.DARK, (-e - 0.14, y + hgt, sx * e), (e + 0.14, y + hgt, sx * e), sec, sec)
            b.beam(S.DARK, (sx * e, y + hgt, -e - 0.14), (sx * e, y + hgt, e + 0.14), sec, sec)


def build():
    b = Building('castle-keep')
    stone_base(b)
    entrance(b)

    # ---------- alturas: cada aba fica um degrau de subida acima do patamar anterior ----------
    lip1 = BASE_H + STEP1
    lip2 = lip1 + STEP2
    deck = lip2 + STEP3
    lip3 = deck + STEP4

    # ---------- 1ª saia (com os frontões) e 1º andar ----------
    rect1 = (-BODY1[0], -BODY1[1], BODY1[0], BODY1[1])
    ez1 = BODY1[1] + OV1
    cut1 = 1 - BODY2[1] / ez1
    roof1 = tiled(b, rect1, lip1, OV1, PITCH, SAG, cut=cut1, lift=0.45, corner_span=2.2, **EAVES)
    roof1['cut'] = cut1
    plate1, y2 = roof1['plate_y'], roof1['ridge_y']
    for sign in (1, -1):
        chidori_hafu(b, roof1, sign)

    boards = BASE_H + BOARDS1
    door = DOOR_W / 2 + 0.2
    for side in AXES:
        if side == 'front':   # as tábuas param no batente da porta
            clapboards(b, side, BODY1, BASE_H, boards, 4, s1=-door)
            clapboards(b, side, BODY1, BASE_H, boards, 4, s0=door)
        else:
            clapboards(b, side, BODY1, BASE_H, boards, 4)
        plaster(b, side, BODY1, boards, plate1)
    b.col_box((-BODY1[0], BASE_H, -BODY1[1]), (BODY1[0], plate1, BODY1[1]))
    slit = boards + 0.42
    win = boards + 0.34
    for side, slits, wins in (('front', (-4.55, -2.2, 2.2, 4.55), (-3.4, 3.4)),
                              ('back', (-4.55, -1.82, 1.82, 4.55), (-3.2, 0.0, 3.2)),
                              ('right', (-3.64, 3.64), (-1.82, 1.82)),
                              ('left', (-3.64, 3.64), (-1.82, 1.82))):
        for s in slits:
            loophole(b, side, BODY1, s, slit)
        for s in wins:
            window(b, side, BODY1, s, win, 1.3, 0.72)

    # ---------- 2ª saia e 2º andar ----------
    rect2 = (-BODY2[0], -BODY2[1], BODY2[0], BODY2[1])
    ez2 = BODY2[1] + OV2
    cut2 = 1 - BODY3[1] / ez2
    roof2 = tiled(b, rect2, lip2, OV2, PITCH, SAG, cut=cut2, lift=0.45, corner_span=1.9, **EAVES)
    plate2, y3 = roof2['plate_y'], roof2['ridge_y']
    boards = y2 + BOARDS2
    for side in AXES:
        clapboards(b, side, BODY2, y2 - 0.08, boards, 3)
        plaster(b, side, BODY2, boards, plate2)
        long = AXES[side][0] == 'x'
        for s in ((-2.6, 2.6) if long else (-1.9, 1.9)):
            loophole(b, side, BODY2, s, boards + 0.3)
        for s in ((-1.2, 1.2) if long else (0.0,)):
            window(b, side, BODY2, s, boards + 0.26, 1.1, 0.56, flap=False, shutters=True)
    b.col_box((-BODY2[0], y2, -BODY2[1]), (BODY2[0], plate2, BODY2[1]))

    # ---------- tambor de tábuas sob a sacada ----------
    h3 = BODY3[0]
    for side in AXES:
        clapboards(b, side, BODY3, y3 - 0.08, deck - 0.5, 3, cap=False)
    # a saia de 4 x 3 ken acaba mais larga (em x) que o tambor: duas aguinhas fecham a sobra
    hx_cut = BODY2[0] + OV2 - ez2 * cut2
    for e in (1, -1):
        b.quad(S.KAWARA, [(e * hx_cut, y3, -h3), (e * hx_cut, y3, h3), (e * h3, y3 + 0.5, h3), (e * h3, y3 + 0.5, -h3)],
               out=(e * 0.5, 1, 0))
        for zs in (1, -1):
            b.quad(S.DARK, [(e * hx_cut, y3, zs * h3), (e * h3, y3, zs * h3), (e * h3, y3 + 0.5, zs * h3)], out=(0, 0, zs))

    # ---------- mirante: sacada, estrutura aparente, treliças ----------
    balcony(b, deck)
    rect3 = (-h3, -h3, h3, h3)
    roof3 = tiled(b, rect3, lip3, OV3, PITCH3, SAG3, hip=HIP3, lip=LIP3, hip_col=HIP3,
                  axis='x', lift=0.4, corner_span=(h3 + OV3) * 0.42, ridge=(0.36, 0.36), gable_inset=0.35, gegyo=False, **EAVES)
    plate3 = roof3['plate_y']
    bays = b.frame(rect3, deck, plate3, 2, 2, col=False, post_shape='chamfer')
    b.col_box((-h3, y3, -h3), (h3, plate3, h3))   # tambor + mirante
    for side in bays.values():
        for a, c in side:
            b.wall(a, c, deck + S.BEAM, plate3 - S.BEAM * 1.3, S.PLASTER)
            inset = (c[0] - a[0]) * 0.16, (c[1] - a[1]) * 0.16
            b.panel((a[0] + inset[0], a[1] + inset[1]), (c[0] - inset[0], c[1] - inset[1]), deck + 0.85, deck + 1.95, 'lattice')

    # ---------- cumeeira: o kit faz as camadas e as telhas de demônio; aqui, os peixes e os respiros ----------
    ry = roof3['ridge_y']
    rx = (h3 + OV3) * (1 - HIP3) + 0.12
    for e in (1, -1):
        gx = e * (rx - 0.12 - 0.35)   # respiro de treliça na empena
        b.panel((gx, -0.25), (gx, 0.25), ry - 1.08, ry - 0.72, 'lattice')
        shachihoko(b, e * (rx - 0.44), ry - 0.1, e)
        with b.details():   # enfeite de bronze (gegyo) no vértice das tábuas de empena (o do kit fica no recuo)
            gw = 0.17
            prof = [(-gw, 0.0), (-gw * 0.75, -0.08), (-gw * 0.35, -0.11), (0.0, -0.24), (gw * 0.35, -0.11),
                    (gw * 0.75, -0.08), (gw, 0.0), (0.0, 0.05)]
            AD.extrude(b, S.BRONZE, prof, (e * (rx - 0.12 + 0.03), ry - 0.52, 0.0), (0, 0, 1), (0, 1, 0), 0.04)

    print(f'CASTLE_KEEP patamares: porta={BASE_H:.2f} aba1={roof1["lip_y"]:.2f} aba2={roof2["lip_y"]:.2f} '
          f'sacada={deck:.2f} aba3={roof3["lip_y"]:.2f} cumeeira={ry:.2f} m | topo das paredes: {plate1:.2f} {plate2:.2f} '
          f'{plate3:.2f} | pisos: {y2:.2f} {y3:.2f} | colisao dos telhados: {roof1["slope"]:.1f} {roof2["slope"]:.1f} '
          f'{roof3["slope"]:.1f} graus')
    return b


CLOSE = [
    ('eave', dict(az=35, el=12, center=(4.6, 6.6, 4.2), size=4.2)),
    ('top', dict(az=25, el=8, center=(0, 15.4, 0), size=4.6)),
    ('door', dict(az=15, el=6, center=(0, 4.9, 4.6), size=4.4)),
    ('base', dict(az=40, el=10, center=(5.6, 2.2, 4.6), size=4.4)),
    ('fish', dict(az=10, el=6, center=(0.6, 16.3, 0), size=1.8)),
    ('gable', dict(az=25, el=14, center=(0, 7.2, 4.5), size=4.2)),
    ('windows', dict(az=20, el=4, center=(1.6, 9.0, 2.8), size=3.6)),
    ('balcony', dict(az=40, el=10, center=(2.4, 12.6, 2.4), size=4.0)),
]
finish(build(), budget=15000, closeups=CLOSE)
