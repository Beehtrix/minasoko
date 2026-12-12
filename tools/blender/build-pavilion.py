"""
Quiosque à beira do lago (azumaya): abrigo aberto de descanso, de 2 x 2 ken. Piso de tábuas sobre
uma base de pedra, quatro pilares de madeira escura, vigas cruzadas com mísulas nos cantos, banco
corrido com encosto de ripas em três faces (a da frente, +z, é a entrada) e um telhado em pirâmide
de lascas de madeira, de beiral largo e cantos levantados, com um remate de bronze no topo.
Detalhes: lanterna de papel pendurada no centro, bem no alto, mesinha baixa com tabuleiro de jogo e
duas tigelas de pedras, pedra de degrau na entrada.

Kit 2 (detalhado): telhado de lascas com as fiadas em degrau e os caibros aparentes no beiral,
espigões arredondados com ponteira de bronze e remate de bronze torneado (flor de lótus e joia) no
topo; pilares redondos de laca sobre pedrinhas de base, com anel de bronze no pé, na altura do
encosto e no alto; mísulas recortadas em curva debaixo das vigas e pontas das vigas encapadas de
bronze; assento de tábuas com fresta, encosto com corrimão de laca e um pilarete com giboshi no meio
de cada face (na mesma linha e quase na mesma altura do encosto); viga de borda escura sob o piso.
A colisão é a mesma de antes.

Por onde a Nagi anda:
  - entra andando pela frente (a pedra de degrau tem colisão em rampa, porque fica debaixo do
    beiral), anda no piso e passa por cima da mesinha (0,25 m);
  - sobe nos bancos pulando (0,45 m): dá para ficar em pé neles porque a colisão do telhado é oca
    (ver `roof_collision`); o encosto e o beiral seguram quem está em pé no banco;
  - de fora, por qualquer lado, pula, se pendura na aba do beiral, sobe e anda até o remate.

Rodar:  blender -b -P tools/blender/build-pavilion.py   (ou: npm run assets:build -- pavilion)
Gera:   assets-src/pavilion.blend, frontend/public/assets/models/pavilion.glb,
        docs/previews/pavilion.png
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import FASCIA, Building, finish  # noqa: E402

T = S.TILE_M
K = S.KEN                    # do centro ao eixo dos pilares (planta de 2 x 2 ken)
FLOOR = S.FLOOR_H            # topo do piso
DECK = K + 0.13              # meia largura do piso (passa um pouco dos pilares)
POST = 0.18
PLATE = 3.01                 # topo das vigas: a aba do beiral fica a 2,95 m (ela alcança até 3,0 m) e,
                             # por dentro, sobra altura para pular para cima do banco
BEAM_H = 0.2                 # altura das vigas do topo
BEAM_EXT = 0.34              # quanto as pontas das vigas passam do eixo dos pilares
LIP = 0.9                    # largura da aba plana de colisão no beiral: vem até a linha dos pilares, e é
                             # ela que segura quem está em pé no banco (o encosto não tem colisão própria)
ROOF = dict(S.ROOF_SHINGLE, pitch=math.radians(28), overhang=0.9, lift=0.42, lip=LIP)

SEAT = FLOOR + 0.45          # topo do assento
SEAT_IN = K - 0.56           # frente do assento (distância do centro)
SEAT_OUT = K - 0.04          # fundo do assento, encostado nas ripas
RAIL = FLOOR + 0.88          # topo do encosto
STEP_W, STEP_D, STEP_H = 2.6, 0.45, 0.18   # pedra de degrau da entrada
TABLE = (0.24, 0.38, 0.25)   # mesinha: meia largura (x), meio comprimento (z) e altura



def col_only(b, make):
    """
    Roda `make()` (uma peça do kit que emite malha visível e colisão) e fica só com a colisão:
    a malha visível criada por ela é descartada. (O kit não tem um sólido de colisão em pirâmide.)
    """
    before = {mat: (len(mb.verts), len(mb.faces)) for mat, mb in b.parts.items()}
    roofs = len(b.roofs)
    make()
    for mat in list(b.parts):
        if mat not in before:
            del b.parts[mat]
            continue
        mb = b.parts[mat]
        nv, nf = before[mat]
        del mb.verts[nv:], mb.weights[nv:], mb.faces[nf:], mb.uvs[nf:], mb.smooth[nf:]
    del b.roofs[roofs:]


def base_and_floor(b):
    """Base de pedra recuada, piso de tábuas e a pedra de degrau da entrada (colisão em rampa)."""
    r = K + 0.02
    b.box(S.STONE, (-r, 0, -r), (r, FLOOR - 0.1, r), faces='xXzZ')
    b.deck((-DECK, -DECK, DECK, DECK), y=FLOOR, along='z', supports=False)
    b.box(S.GRANITE, (-STEP_W / 2, 0, DECK), (STEP_W / 2, STEP_H, DECK + STEP_D), along='x', faces='xXZY')
    # Viga de borda escura logo abaixo do piso, por cima da pedra (1 cm para dentro da borda)
    e, h0, h1 = DECK - 0.01, FLOOR - 0.24, FLOOR - 0.1
    for sgn in (1, -1):
        za, zb = sorted((sgn * e, sgn * (e - 0.09)))
        b.box(S.DARK, (-e, h0, za), (e, h1, zb), along='x', faces='y' + ('Z' if sgn > 0 else 'z'))
        b.box(S.DARK, (za, h0, -e), (zb, h1, e), along='z', faces='y' + ('X' if sgn > 0 else 'x'))
    # Debaixo do beiral ela não sobe degrau sozinha: rampa em toda a largura da entrada
    b.col_ramp((0, FLOOR, DECK), '+z', STEP_W + 0.4, 0.75)

def structure(b):
    """
    Pilares redondos de laca nos cantos (pedrinha de base e anéis de bronze), vigas cruzadas no topo
    com as pontas encapadas de bronze (passam dos pilares) e mísulas recortadas em curva.
    """
    s = POST / 2
    r = s * 1.08                      # raio do pilar redondo do kit
    y0, e, w, drop = PLATE - BEAM_H, K + BEAM_EXT, 0.07, 0.03
    for sx in (1, -1):
        for sz in (1, -1):
            x, z = sx * K, sz * K
            b.post(x, z, FLOOR, y0, size=POST, mat=S.LACQUER, col=False, shape='round')
            AD.stone_base(b, x, z, FLOOR, FLOOR + 0.07, 0.125, 0.112, n=10)
            with b.details():
                AD.lathe(b, S.BRONZE, x, z, [(r + 0.013, FLOOR + 0.07), (r + 0.013, FLOOR + 0.19), (r, FLOOR + 0.2)],
                         n=10, sharp=(1,))
                for yc, hh in ((RAIL - 0.04, 0.08), (y0 - 0.1, 0.1)):
                    AD.lathe(b, S.BRONZE, x, z, [(r, yc - hh / 2 - 0.005), (r + 0.013, yc - hh / 2),
                                                 (r + 0.013, yc + hh / 2), (r, yc + hh / 2 + 0.005)], n=10, sharp=(1, 2))
    # Colisão só nos pilares da frente: os de trás ficam atrás do banco e debaixo da aba do beiral
    for sx in (1, -1):
        b.col_box((sx * K - s, 0, K - s), (sx * K + s, PLATE, K + s))
    for sgn in (1, -1):
        # as que correm em z ficam 3 cm abaixo das que correm em x (encaixe; as faces não coincidem)
        b.box(S.DARK, (-e, y0, sgn * K - w), (e, PLATE, sgn * K + w), along='x', faces='xXzZy')
        b.box(S.DARK, (sgn * K - w, y0 - drop, -e), (sgn * K + w, PLATE - drop, e), along='z', faces='xXzZy')
    with b.details():
        # Pontas das vigas encapadas de bronze
        c, L = 0.012, 0.07
        for sgn in (1, -1):
            for end in (1, -1):
                xa, xb = sorted((end * (e + c), end * (e - L)))
                b.box(S.BRONZE, (xa, y0 - c, sgn * K - w - c), (xb, PLATE + c, sgn * K + w + c), along='x',
                      faces='yYzZ' + ('X' if end > 0 else 'x'))
                za, zb = sorted((end * (e + c), end * (e - L)))
                b.box(S.BRONZE, (sgn * K - w - c, y0 - drop - c, za), (sgn * K + w + c, PLATE - drop + c, zb), along='z',
                      faces='xXyY' + ('Z' if end > 0 else 'z'))
        # Mísulas: um braço recortado em curva debaixo de cada viga, de cada lado do canto
        arm = [(0.0, 0.0), (0.5, 0.0), (0.5, -0.045), (0.42, -0.056), (0.31, -0.083), (0.19, -0.122),
               (0.08, -0.158), (0.0, -0.175)]
        for sx in (1, -1):
            for sz in (1, -1):
                AD.extrude(b, S.DARK, arm, (sx * (K - s), y0, sz * K), (-sx, 0, 0), (0, 1, 0), 2 * 0.05)
                AD.extrude(b, S.DARK, arm, (sx * K, y0 - drop, sz * (K - s)), (0, 0, -sz), (0, 1, 0), 2 * 0.05)

def benches(b):
    """
    Banco corrido em três faces (trás e lados): assento de três tábuas com fresta, pés em tábua,
    encosto de ripas com corrimão de laca e, no meio de cada face, um pilarete com giboshi.
    """
    th = 0.06
    a, o, front = SEAT_IN, SEAT_OUT, K - POST / 2
    gap = 0.012
    # Assentos: o de trás vai de lado a lado; os dos lados vêm dele até os pilares da frente
    for i in range(3):
        z0 = -o + (o - a) * i / 3 + gap / 2
        z1 = -o + (o - a) * (i + 1) / 3 - gap / 2
        b.box(S.WOOD, (-o, SEAT - th, z0), (o, SEAT, z1), along='x', faces='xXyYzZ')
    for sx in (1, -1):
        for i in range(3):
            xa, xb = sorted((sx * (a + (o - a) * i / 3 + gap / 2), sx * (a + (o - a) * (i + 1) / 3 - gap / 2)))
            b.box(S.WOOD, (xa, SEAT - th, -a), (xb, SEAT, front), along='z', faces='xXyYZ')
    # Pés em tábua e uma travessa sob o assento (as frestas mostram escuro, não o piso)
    for x in (-0.95, 0.95):
        b.box(S.DARK, (x - 0.03, FLOOR, -o + 0.04), (x + 0.03, SEAT - th, -a - 0.05), faces='xXZ')
    b.box(S.DARK, (-o, SEAT - th - 0.04, -o + 0.02), (o, SEAT - th, -a - 0.02), along='x', faces='Y')
    for sx in (1, -1):
        xa, xb = sorted((sx * (a + 0.05), sx * (o - 0.04)))
        for z in (-0.55, 0.55, front - 0.1):
            b.box(S.DARK, (xa, FLOOR, z - 0.03), (xb, SEAT - th, z + 0.03), faces='zZ' + ('x' if sx > 0 else 'X'))
        xa, xb = sorted((sx * (a + 0.02), sx * (o - 0.02)))
        b.box(S.DARK, (xa, SEAT - th - 0.04, -a), (xb, SEAT - th, front), along='z', faces='Y')
    # Encosto: corrimão de laca e ripas em pé (vistas dos dois lados), do assento para cima
    r = K - POST / 2
    slats = [-r + (2 * r) * (i + 0.5) / 9 for i in range(9)]
    y_low = SEAT - th
    for axis, sgn in (('z', -1), ('x', 1), ('x', -1)):
        def P(u, y, d):
            """Ponto na face: u ao longo dela, d para fora do eixo dos pilares."""
            return (u, y, sgn * (K + d)) if axis == 'z' else (sgn * (K + d), y, u)

        def bar(u0, u1, y0, y1, half, faces, mat=S.DARK):
            lo, hi = P(u0, y0, -half), P(u1, y1, half)
            b.box(mat, lo, hi, along='x' if axis == 'z' else 'z', faces=faces)

        side = 'zZ' if axis == 'z' else 'xX'
        AD.chamfer_beam(b, S.LACQUER, P(-r, RAIL - 0.035, 0), P(r, RAIL - 0.035, 0), 0.08, 0.07, cut=0.22, ends=False)
        bar(-r, r, y_low - 0.0, y_low + 0.05, 0.025, side + 'Y')          # travessa de baixo das ripas
        for u in slats:
            if abs(u) < 1e-6:
                continue
            bar(u - 0.035, u + 0.035, y_low + 0.05, RAIL - 0.07, 0.012, side)
        # Pilarete do meio, redondo, com giboshi de bronze pouco acima do corrimão
        x, _, z = P(0, 0, 0)
        AD.column(b, S.LACQUER, x, z, FLOOR, RAIL + 0.02, 0.045, n=8)
        with b.details():
            y = RAIL + 0.02
            AD.lathe(b, S.BRONZE, x, z, [(0.045, y - 0.07), (0.056, y - 0.065), (0.056, y - 0.005), (0.032, y),
                                         (0.03, y + 0.02), (0.045, y + 0.03), (0.052, y + 0.06), (0.043, y + 0.09),
                                         (0.018, y + 0.12), (0.0, y + 0.145)], n=8, sharp=(1, 2, 3))
    # Colisão: um bloco por banco, do piso ao assento, até a face de fora do encosto
    b.col_box((-K - 0.04, FLOOR - 0.1, -K - 0.04), (K + 0.04, SEAT, -a))
    for sx in (1, -1):
        xa, xb = sorted((sx * a, sx * (K + 0.04)))
        b.col_box((xa, FLOOR - 0.1, -a), (xb, SEAT, front))

def roof_collision(b, roof):
    """
    Colisão oca do telhado. A do kit é uma laje do tamanho da planta inteira, com 0,45 m de altura:
    debaixo dela a Nagi não caberia em pé em cima do banco. Aqui a aba plana do beiral é um anel de
    quatro caixas (mesma altura e mesmo topo da aba do kit) e, do anel para cima, uma pirâmide.
    """
    ex = roof['half'][0]
    lip, inner = roof['lip_y'], roof['half'][0] - LIP
    b.col_box((-ex, lip - FASCIA, inner), (ex, lip, ex))
    b.col_box((-ex, lip - FASCIA, -ex), (ex, lip, -inner))
    b.col_box((inner, lip - FASCIA, -inner), (ex, lip, inner))
    b.col_box((-ex, lip - FASCIA, -inner), (-inner, lip, inner))
    # Pirâmide: um roof() reto, sem aba, com a borda na altura do anel e o bico no topo das lascas;
    # só a colisão dele fica (pirâmide + uma laje fina por baixo). A laje é fina de propósito: com o
    # teto de colisão 6 cm mais baixo ela já não subia andando na mesinha (falta folga sobre a cabeça)
    over, th = 0.5, 0.04
    tan = (roof['ridge_y'] - lip) / inner
    plate = lip - th + tan * over
    side = inner - over
    col_only(b, lambda: b.roof((-side, -side, side, side), plate, S.ROOF_BOARD, hip=1.0, pitch=math.atan(tan),
                               sag=0.0, lift=0.0, overhang=over, thickness=th, lip=0.0, hip_ridges=False))
    return lip - th, math.degrees(math.atan(tan))


def hip_line(roof, sx, sz, t):
    """Ponto da quina (espigão) do telhado em pirâmide na fração t da subida (0 = beiral, 1 = bico)."""
    ez = roof['half'][0]
    rise = math.tan(ROOF['pitch']) * ez
    sag, tw = ROOF['sag'], ROOF['overhang'] / ez
    y = roof['eave_y'] + rise * ((1 - sag) * t + sag * t * t)
    if t < tw:
        y += ROOF['lift'] * (1 - t / tw) ** 2
    return (sx * ez * (1 - t), y, sz * ez * (1 - t))


def roof_and_ceiling(b):
    """
    Telhado em pirâmide de lascas (kit 2: fiadas em degrau e caibros), espigões arredondados com
    ponteira de bronze, forro escuro por baixo, caibros de canto e o remate de bronze torneado.
    """
    roof = b.roof((-K, -K, K, K), PLATE, ROOF, hip=1.0, col=False, detail=True, double_rafters=True)
    top = roof['ridge_y']                      # bico das lascas
    peak = top - ROOF['thickness']             # face de baixo das lascas no bico
    # Forro: quatro panos da linha das vigas até o bico (o kit só fecha os beirais)
    corners = [(-K, PLATE, K), (K, PLATE, K), (K, PLATE, -K), (-K, PLATE, -K)]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        b.quad(S.DARK, [p, q, (0, peak, 0)], out=(0, -1, 0))
    # Caibros de canto, por baixo do forro, e o pendural do meio (segura a lanterna)
    for sx in (1, -1):
        for sz in (1, -1):
            b.beam(S.WOOD, (sx * (K - 0.05), PLATE - 0.07, sz * (K - 0.05)), (sx * 0.05, peak - 0.1, sz * 0.05),
                   0.09, 0.1, ends=False)
    b.box(S.DARK, (-0.07, peak - 0.42, -0.07), (0.07, peak - 0.02, 0.07), faces='xXzZy')

    # Espigões: rolo de madeira escura em cada quina, do beiral até o remate, com a ponteira de bronze
    ez = roof['half'][0]
    t_end = 1 - 0.24 / ez
    ts = [0.0, 0.05, 0.11, 0.18, 0.25, 0.33, 0.45, 0.6, 0.75, t_end]
    lift = Vector((0, 0.035, 0))
    for sx in (1, -1):
        for sz in (1, -1):
            pts = [Vector(hip_line(roof, sx, sz, t)) + lift for t in ts]
            AD.rope(b, S.DARK, pts, 0.055, n=6, caps=True)
            with b.details():
                tip = [Vector(hip_line(roof, sx, sz, t)) + lift for t in (-0.012, 0.03)]
                AD.rope(b, S.BRONZE, tip, 0.064, n=6, caps=True)

    # Remate: base de madeira sobre o bico, gola, flor de lótus e a joia de bronze
    b.box(S.DARK, (-0.27, top - 0.2, -0.27), (0.27, top + 0.05, 0.27), along='x', faces='xXzZY')
    b.box(S.WOOD, (-0.17, top + 0.05, -0.17), (0.17, top + 0.13, 0.17), along='x', faces='xXzZY')
    y = top + 0.13
    AD.lathe(b, S.BRONZE, 0, 0, [(0.1, y), (0.19, y + 0.05), (0.23, y + 0.11), (0.2, y + 0.125), (0.07, y + 0.125)],
             n=12, sharp=(2, 3))
    AD.column(b, S.BRONZE, 0, 0, y + 0.12, y + 0.27, 0.045, n=8)
    AD.lathe(b, S.BRONZE, 0, 0, [(0.03, y + 0.26), (0.1, y + 0.31), (0.12, y + 0.38), (0.095, y + 0.46), (0.045, y + 0.53),
                                 (0.0, y + 0.6)], n=12)
    with b.details():
        AD.lathe(b, S.BRONZE, 0, 0, [(0.045, y + 0.19), (0.1, y + 0.21), (0.045, y + 0.23)], n=12, sharp=(1,))
    return roof

def lantern(b, roof):
    """Lanterna de papel pendurada no pendural, no centro e bem no alto (o fundo fica a mais de 2,2 m do piso)."""
    peak = roof['ridge_y'] - ROOF['thickness']
    hang = peak - 0.42
    with b.details():
        AD.paper_lantern(b, 0.0, hang, 0.0, r=0.19, h=0.44, cord=0.3, n=10)
    bottom = hang - 0.3 - 0.06 - 0.44 - 0.05
    assert bottom - FLOOR >= 2.2, f'lanterna baixa demais: {bottom - FLOOR:.2f} m acima do piso'

def table(b):
    """Mesinha baixa no centro, com um tabuleiro de jogo e duas tigelas de pedras."""
    hx, hz, h = TABLE
    top = FLOOR + h
    b.box(S.DARK, (-hx, top - 0.04, -hz), (hx, top, hz), along='z')
    for z in (-hz + 0.08, hz - 0.08):
        b.box(S.DARK, (-hx + 0.04, FLOOR, z - 0.025), (hx - 0.04, top - 0.04, z + 0.025), faces='xXzZ')
    # Tabuleiro (as tábuas claras dão as linhas) e as tigelas
    b.box(S.WOOD, (-0.17, top, -0.19), (0.17, top + 0.07, 0.15), along='z', faces='xXzZY')
    for cx, cz, mat in ((-0.12, 0.28, S.GRANITE), (0.13, -0.3, S.DARK)):
        b.box(mat, (cx - 0.05, top, cz - 0.05), (cx + 0.05, top + 0.06, cz + 0.05), faces='xXzZY')
    b.col_box((-hx, FLOOR - 0.1, -hz), (hx, top, hz))


def build():
    b = Building('pavilion')
    base_and_floor(b)
    structure(b)
    benches(b)
    roof = roof_and_ceiling(b)
    ceiling, slope = roof_collision(b, roof)
    lantern(b, roof)
    table(b)

    # Conferência das medidas de jogo
    lip = roof['lip_y']
    assert S.EAVE_GRAB[0] <= lip <= S.EAVE_GRAB[1], f'aba de colisão fora do alcance: {lip:.2f}'
    assert lip - FASCIA - FLOOR >= 1.85, 'bate a cabeça no beiral ao andar no piso'
    assert ceiling - SEAT >= 1.9, 'não cabe em pé em cima do banco'
    assert ceiling - FLOOR - TABLE[2] >= 2.18, 'sem folga sobre a cabeça para subir andando na mesinha'
    assert slope <= S.SLOPE_MAX - 3, f'pirâmide de colisão íngreme demais: {slope:.1f} graus'
    print(f'PAVILION jogo: aba={lip:.2f} livre_sob_a_aba_no_piso={lip - FASCIA - FLOOR:.2f} '
          f'livre_em_cima_do_banco={ceiling - SEAT:.2f} inclinacao_da_colisao={slope:.1f} graus '
          f'bico={roof["ridge_y"]:.2f} m')
    return b


CLOSE = [
    ('eave', dict(az=35, el=8, center=(2.2, 2.9, 2.2), size=2.6)),
    ('inside', dict(az=10, el=6, center=(0.0, 1.7, 0.6), size=4.2)),
    ('top', dict(az=25, el=12, center=(0.0, 4.35, 0.0), size=1.6)),
    ('lantern', dict(az=15, el=-22, center=(0.0, 3.0, 0.0), size=2.4)),
]
finish(build(), budget=8000, closeups=CLOSE)
