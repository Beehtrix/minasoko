"""
Torre do sino (shoro): pavilhão aberto ao lado do santuário. Pódio de pedra com patamar e escada na
frente, quatro pilares grossos de laca vermelha levemente inclinados para dentro, um anel de
travessas (nuki) com as pontas passando dos pilares, e um telhado pesado de telha em irimoya, curvo
e de beiral largo. No meio pende o sino de bronze; ao lado, o tronco de bater (shumoku), pendurado
por duas cordas na ponta em balanço da viga do sino.

Kit 2 (detalhado): pilares redondos inclinados sobre bases de pedra arredondadas, com anel de bronze
no pé; faixa de reboco branco entre a nuki e a viga do topo, com consolos de laca (daito, braços e
blocos) na cabeça de cada pilar; telhado com telhas redondas modeladas, caibros em duas camadas,
cumeeira em camadas com as telhas de demônio, enfeite na empena e sinos de vento nos cantos. O sino
é torneado (bonshō): aba da boca, faixas em relevo, faixas verticais (kesa-dasuki), a grade de
"tetas" (chichi) nos quatro painéis de cima, os assentos de bater em lótus, o ombro e a alça de dois
dragões (ryūzu) presa à viga por um estribo de ferro. O tronco de bater é roliço, com cintas de
ferro, laçado por duas cordas, com a corda de puxar e a borla. O pódio ganhou rodapé e moldura de
pedra lavrada. A colisão é a mesma da versão anterior.

Por onde a Nagi anda:
  - sobe a escada (rampa de colisão), anda no pódio por baixo do telhado, entre os pilares e em
    volta do sino (o sino e o tronco seguram; por baixo do tronco ela só passa agachada);
  - o patamar da frente passa 0,63 m da linha do beiral: dali ela pula, se pendura na aba do beiral
    (2,87 m acima do patamar) e sobe no telhado; pela frente e pelos fundos anda até a cumeeira.
    Parada, agarra de qualquer ponto do patamar; subindo a escada sem parar, o pulo tem de sair do
    topo da escada (0,7 a 1,1 m antes do beiral) ou ser duplo. Do chão a aba fica alta demais (3,77 m).
  - Nada de enfeite no pódio nem no patamar (sem guarda-corpo): por ali ela anda e pula, e uma grade
    sem colisão seria atravessada.

Rodar:  blender -b -P tools/blender/build-bell-tower.py   (ou: npm run assets:build -- bell-tower)
Gera:   assets-src/bell-tower.blend, frontend/public/assets/models/bell-tower.glb,
        docs/previews/bell-tower.png (e os closes -bell, -eave, -striker, -far)
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, _emit, finish  # noqa: E402

T = S.TILE_M
UP = Vector((0, 1, 0))
POD = 0.9                      # altura do pódio
POD_HALF = 2.25                # pódio de 4,5 x 4,5 m
LAND_HALF, LAND_Z = 1.3, 3.25  # patamar da frente: meia largura e até onde vai (0,63 m além do beiral)
STAIR_W = 2.0
BASE, TOP = 1.5, 1.32          # do centro ao eixo dos pilares: no pódio e no topo (inclinação para dentro)
PILLAR = 0.3                   # lado do pilar (da colisão; o redondo tem esse diâmetro)
PLATE = POD + 3.1              # topo da estrutura, onde o telhado apoia
OVER = 1.3                     # beiral além dos pilares
LIP = 0.9                      # aba plana de colisão no beiral (onde ela se pendura)
EZ = TOP + OVER                # meia largura do telhado
# Quebra do irimoya na mesma fiada em que o kit divide a colisão: dois troncos só, e nenhum trecho
# da colisão passa de 40 graus (com a quebra em 0,5 o primeiro trecho depois da aba ficava com 48)
HIP = (LIP / EZ + 1.0) / 2
NUKI = POD + 2.3               # face de baixo das travessas (passagem livre de 2,3 m)
BEAM_Y0, BEAM_Y1 = NUKI + 0.23, NUKI + 0.45   # viga do sino, apoiada nas travessas
MOUTH = POD + 1.12             # boca do sino
BELL_H = 1.2                   # corpo do sino (com a alça e o estribo: 1,41 m até a viga)
LOG_Y = MOUTH + 0.41           # eixo do tronco, na faixa de bater

# ---------- só malha (nada disso mexe na colisão) ----------
STONE_H = 0.14                 # base de pedra dos pilares
HEAD = PLATE - 0.34            # cabeça dos pilares: daí até a viga do topo, os consolos
KETA = PLATE - 0.09            # face de baixo da viga do topo (keta), que recebe o telhado
BRACKET_S = 0.8                # escala dos consolos (0,28 m de altura: da cabeça do pilar à keta)

# Perfil do sino (raio, altura sobre a boca), de baixo para cima, e as quebras em aresta viva
BELL_PROFILE = [
    (0.455, 0.0), (0.462, 0.05), (0.452, 0.10),        # aba da boca (koma-no-tsume)
    (0.418, 0.115), (0.412, 0.52),                      # zona de baixo, com os assentos de bater
    (0.428, 0.53), (0.428, 0.60),                       # faixa do meio, em relevo
    (0.405, 0.61), (0.392, 0.96),                       # zona das tetas (chichi-no-ma)
    (0.405, 0.97), (0.405, 1.02),                       # faixa de cima
    (0.385, 1.03), (0.36, 1.10), (0.29, 1.16), (0.15, BELL_H), (0.0, BELL_H + 0.012),   # ombro e coroa
]
BELL_SHARP = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11)


def off(y):
    """Distância do centro ao eixo dos pilares na altura y."""
    return BASE + (TOP - BASE) * (y - POD) / (PLATE - POD)


def bell_r(h):
    """Raio de fora do sino a `h` metros acima da boca (interpolado no perfil)."""
    for (r0, h0), (r1, h1) in zip(BELL_PROFILE, BELL_PROFILE[1:]):
        if h0 <= h <= h1 and h1 > h0:
            return r0 + (r1 - r0) * (h - h0) / (h1 - h0)
    return BELL_PROFILE[-1][0]


def octagon_rim(y, apothem, n=8):
    """
    Anel de oito lados do sino antigo (faces viradas para os eixos), do qual sai a colisão do sino:
    as contas são as mesmas de antes, para o sólido sair idêntico.
    """
    r = apothem / math.cos(math.pi / n)
    origin = Vector((0.0, y, 0.0))
    out = []
    for k in range(n):
        angle = 2 * math.pi * (k + 0.5) / n
        out.append(origin + Vector((r * math.cos(angle), 0, r * math.sin(angle))))
    return out


def revolve_inside(b, mat, prof, n=16):
    """
    Superfície de revolução vista por dentro (o oco do sino): `prof` = [(raio, y), ...]. As faces
    olham para baixo e para o eixo (o kit só faz o lado de fora).
    """
    step = 2 * math.pi / n

    def ring(r, y):
        return [Vector((max(r, 1e-4) * math.sin((j + 0.5) * step), y, max(r, 1e-4) * math.cos((j + 0.5) * step)))
                for j in range(n)]

    for (ra, ya), (rc, yc) in zip(prof, prof[1:]):
        P = [ring(ra, ya), ring(rc, yc)]
        UV = [[(j * 2 * math.pi * ra / n / T, ya / T) for j in range(n + 1)],
              [(j * 2 * math.pi * rc / n / T, yc / T) for j in range(n + 1)]]
        # Lado certo: o perfil segue para dentro/para cima; a face olha para o lado de baixo/de dentro
        tr, ty = rc - ra, yc - ya
        nr, ny = -ty, tr   # tangente girada: entrando, olha para baixo; subindo, para o eixo
        a = P[0][0]
        radial = Vector((a.x, 0, a.z)).normalized()
        face = (P[0][0] + P[0][1] + P[1][0]) / 3
        want = radial * nr + UP * ny
        AD.grid(b, mat, P, UV, smooth=True, closed=True, inside=face - want * 0.5)


def teat(b, ang, y, r_body, size=0.032):
    """Teta (chichi) do sino: botão de bronze saindo da superfície, na direção `ang` (de +z para +x)."""
    d = Vector((math.sin(ang), 0, math.cos(ang)))
    side = UP.cross(d).normalized()
    c = Vector((0, y, 0)) + d * (r_body - 0.004)
    k = 6

    def ring(rad, lift):
        return [c + d * lift + (side * math.cos(2 * math.pi * j / k) + UP * math.sin(2 * math.pi * j / k)) * rad
                for j in range(k)]

    P = [ring(size, 0.0), ring(size * 0.8, size * 0.85)]
    UV = [[(j / k * 0.1, 0.0) for j in range(k + 1)], [(j / k * 0.1, 0.03) for j in range(k + 1)]]
    AD.grid(b, S.BRONZE, P, UV, smooth=True, closed=True, inside=c - d * 0.1)
    apex = c + d * (size * 1.35)
    rim = P[1]
    mb = b.mb(S.BRONZE)
    for j in range(k):
        p, q = rim[j], rim[(j + 1) % k]
        _emit(mb, [p, q, apex], [(0, 0), (0.02, 0), (0.01, 0.02)], (p + q) / 2 - c, smooth=True)


def pillar(b, sx, sz):
    """
    Pilar redondo de laca, inclinado para o centro, sobre a base de pedra arredondada, com o anel de
    bronze no pé. Colisão: caixa em pé, na posição do pilar a 1 m do pódio (erra menos de 6 cm até a
    cabeça dela).
    """
    s = PILLAR / 2
    k = (TOP - BASE) / (PLATE - POD)          # quanto o eixo entra por metro de altura
    x0, z0 = sx * (BASE - k * POD), sz * (BASE - k * POD)   # eixo do pilar estendido até y = 0
    lean = (sx * k, sz * k)
    bx, bz = sx * BASE, sz * BASE
    AD.stone_base(b, bx, bz, POD - 0.01, POD + STONE_H, 0.27, 0.21, n=10)
    AD.lathe(b, S.LACQUER, x0, z0, [(s * 1.04, POD + STONE_H - 0.03), (s * 0.97, HEAD)], n=12, base=lean)
    with b.details():
        y0, y1 = POD + STONE_H - 0.01, POD + STONE_H + 0.13
        AD.lathe(b, S.BRONZE, x0, z0, [(s * 1.04 + 0.015, y0), (s * 1.04 + 0.025, y0 + 0.03),
                                       (s * 1.04 + 0.022, y1 - 0.03), (s * 1.04 + 0.008, y1)],
                 n=12, base=lean, sharp=(1, 2), caps='Y')
    cx, cz = sx * off(POD + 1.0), sz * off(POD + 1.0)
    b.col_box((cx - s, POD, cz - s), (cx + s, PLATE, cz + s))


def tie_ring(b, y0, y1, w, ext, mat=S.LACQUER, top=True, step=0.03, caps=False):
    """
    Anel de travessas entre os pilares, com as pontas passando `ext` do eixo deles. As que correm em
    z ficam `step` acima das que correm em x (como nuki de verdade, e as faces não coincidem).
    `caps`: pontas encapadas de bronze.
    """
    o = off((y0 + y1) / 2)
    r = o + ext
    lid = 'Y' if top else ''
    for s in (1, -1):
        b.box(mat, (-r, y0, s * o - w / 2), (r, y1, s * o + w / 2), along='x', faces='xXzZy' + lid)
        b.box(mat, (s * o - w / 2, y0 + step, -r), (s * o + w / 2, y1 + step, r), along='z', faces='xXzZy' + lid)
    if caps:
        with b.details():
            e, g = 0.1, 0.012
            for s in (1, -1):
                for t in (1, -1):
                    xa, xb = sorted((t * (r - e), t * (r + g)))
                    b.box(S.BRONZE, (xa, y0 - g, s * o - w / 2 - g), (xb, y1 + g, s * o + w / 2 + g), along='x')
                    b.box(S.BRONZE, (s * o - w / 2 - g, y0 + step - g, xa), (s * o + w / 2 + g, y1 + step + g, xb),
                          along='z')


def frieze(b):
    """
    Faixa de reboco branco entre a nuki e a keta, de pilar a pilar (o vermelho dos consolos aparece
    contra ela), e os consolos de laca na cabeça de cada pilar, saindo na diagonal do canto.
    """
    y0, y1 = NUKI + 0.2, KETA + 0.01
    o = off((y0 + y1) / 2)
    t = 0.05
    for s in (1, -1):
        b.box(S.PLASTER, (-o, y0, s * o - t), (o, y1, s * o + t), along='x', faces='zZ')
        b.box(S.PLASTER, (s * o - t, y0, -o), (s * o + t, y1, o), along='z', faces='xX')
    with b.details():
        for sx in (1, -1):
            for sz in (1, -1):
                AD.bracket_set(b, sx * off(HEAD), sz * off(HEAD), HEAD, (sx, 0, sz), steps=1, scale=BRACKET_S,
                               reach=0.3, corner=True, arms=True)
        # No meio de cada vão, um consolo simples: na frente e nos fundos sobre um montante em cima
        # da nuki; dos lados, sobre a ponta da viga do sino, que atravessa a faixa ali
        for s in (1, -1):
            AD.column(b, S.LACQUER, 0.0, s * o, NUKI + 0.2, HEAD + 0.02, 0.06, n=8, shape='chamfer')
            AD.bracket_set(b, 0.0, s * o, HEAD, (0, 0, s), steps=1, scale=BRACKET_S, reach=0.3, arms=False)
            AD.bracket_set(b, s * o, 0.0, HEAD, (s, 0, 0), steps=1, scale=BRACKET_S, reach=0.3, arms=False)


def bell(b):
    """
    Sino de bronze torneado (bonshō): aba da boca, faixas em relevo, as faixas verticais, as tetas
    nos quatro painéis de cima, os assentos de bater em lótus, o ombro, a coroa e a alça de dois
    dragões, presa à viga pelo estribo de ferro. Por dentro é oco (de baixo se vê a boca).
    """
    m = MOUTH
    AD.lathe(b, S.BRONZE, 0.0, 0.0, [(r, m + h) for r, h in BELL_PROFILE], n=16, sharp=BELL_SHARP)
    revolve_inside(b, S.BRONZE, [(0.455, m), (0.395, m), (0.375, m + 0.55), (0.0, m + 0.6)])
    top = m + BELL_H

    with b.details():
        # Faixas verticais (kesa-dasuki): nas quatro direções dos eixos, da aba até a faixa de cima
        hs = [0.115, 0.3, 0.52, 0.61, 0.8, 0.97]
        outer = [(bell_r(h) + 0.012, m + h) for h in hs]
        inner = [(bell_r(h) - 0.03, m + h) for h in reversed(hs)]
        for ang in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi):
            d = (math.sin(ang), 0, math.cos(ang))
            AD.extrude(b, S.BRONZE, outer + inner, (0, 0, 0), d, (0, 1, 0), 0.05)
        # Tetas: grade de 3 x 3 em cada um dos quatro painéis de cima
        for panel in range(4):
            mid = math.pi / 4 + panel * math.pi / 2
            for da in (-0.36, 0.0, 0.36):
                for h in (0.69, 0.79, 0.89):
                    teat(b, mid + da, m + h, bell_r(h))
        # Assentos de bater (tsukiza): flor de lótus nos dois lados em x, onde o tronco bate
        h = LOG_Y - m
        lotus = [((0.085 if j % 2 == 0 else 0.066) * math.cos(math.pi * j / 8),
                  (0.085 if j % 2 == 0 else 0.066) * math.sin(math.pi * j / 8)) for j in range(16)]
        boss = [(0.035 * math.cos(math.pi * j / 3), 0.035 * math.sin(math.pi * j / 3)) for j in range(6)]
        for s in (1, -1):
            r = bell_r(h)
            AD.extrude(b, S.BRONZE, lotus, (s * (r + 0.004), LOG_Y, 0), (0, 0, 1), (0, 1, 0), 0.03)
            AD.extrude(b, S.BRONZE, boss, (s * (r + 0.02), LOG_Y, 0), (0, 0, 1), (0, 1, 0), 0.03)

    # Alça de dois dragões (ryūzu), costas com costas, formando o arco por onde passa o estribo
    dragon = [(0.17, 0.0), (0.17, 0.1), (0.205, 0.105), (0.245, 0.125), (0.235, 0.145), (0.19, 0.15),
              (0.17, 0.175), (0.13, 0.195), (0.1, 0.18), (0.06, 0.2), (0.0, 0.185),
              (-0.06, 0.2), (-0.1, 0.18), (-0.13, 0.195), (-0.17, 0.175), (-0.19, 0.15), (-0.235, 0.145),
              (-0.245, 0.125), (-0.205, 0.105), (-0.17, 0.1), (-0.17, 0.0),
              (-0.09, 0.0), (-0.09, 0.09), (-0.05, 0.125), (0.05, 0.125), (0.09, 0.09), (0.09, 0.0)]
    AD.extrude(b, S.BRONZE, dragon, (0, top - 0.02, 0), (1, 0, 0), (0, 1, 0), 0.08)
    # Estribo de ferro: barra que passa no arco e duas chapas que sobem e abraçam a viga
    yb = top + 0.035
    b.box(S.DARK, (-0.03, yb, -0.125), (0.03, yb + 0.04, 0.125), along='z', faces='xXyYzZ')
    for s in (1, -1):
        b.box(S.DARK, (-0.035, yb, s * 0.105), (0.035, BEAM_Y1 + 0.02, s * 0.125), faces='xXzZ')
    b.box(S.DARK, (-0.035, BEAM_Y1, -0.125), (0.035, BEAM_Y1 + 0.02, 0.125), faces='xXzZY')

    # Colisão: prisma de oito lados do tamanho da boca (ela dá a volta, não atravessa). Desce 0,3 m
    # abaixo da boca: senão, agachada (1,1 m), ela entalava a cabeça debaixo da aba do sino
    rim = octagon_rim(m, 0.455)
    b.col_prism([(p.x, p.z) for p in rim], m - 0.3, top)


def striker(b, x0, x1, ropes):
    """
    Tronco de bater (shumoku): roliço, deitado em x, apontando para o sino, com cintas de ferro nas
    pontas, laçado por duas cordas que descem da viga; a corda de puxar solta na ponta de fora.
    """
    r = 0.085
    AD.rope(b, S.WOOD, [(x0, LOG_Y, 0), (x0 + 0.5, LOG_Y, 0), (x1 - 0.5, LOG_Y, 0), (x1, LOG_Y, 0)],
            [r * 0.95, r, r, r * 0.97], n=10, caps=True)
    with b.details():
        for xa in (x0 + 0.06, x1 - 0.1):
            AD.rope(b, S.DARK, [(xa, LOG_Y, 0), (xa + 0.05, LOG_Y, 0)], r + 0.008, n=10, caps=True)
        for x in ropes:
            for dz in (-0.03, 0.03):   # dois fios da viga até o laço
                AD.rope(b, S.THATCH, [(x, BEAM_Y0, dz), (x, (BEAM_Y0 + LOG_Y) / 2, dz * 0.7), (x, LOG_Y + r, dz * 0.4)],
                        0.016, n=5, twist=1.5)
            loop = [(x, LOG_Y + (r + 0.014) * math.cos(2 * math.pi * k / 10), (r + 0.014) * math.sin(2 * math.pi * k / 10))
                    for k in range(11)]
            AD.rope(b, S.THATCH, loop, 0.018, n=5, twist=1.5)
        # Corda de puxar, solta na ponta de fora, com a borla de palha
        xp = x0 + 0.12
        y_end = LOG_Y - 0.75
        AD.rope(b, S.THATCH, [(xp, LOG_Y - r, 0), (xp - 0.01, LOG_Y - 0.4, 0.01), (xp, y_end, 0)], 0.02, n=5, twist=1.5)
        AD.lathe(b, S.THATCH, xp, 0.0, [(0.025, y_end + 0.02), (0.045, y_end - 0.05), (0.05, y_end - 0.2), (0.0, y_end - 0.22)],
                 n=6)
    # Colisão: ela não atravessa o tronco (passa agachada por baixo, ou dá a volta pelo outro lado)
    b.col_box((x0, LOG_Y - r, -r), (x1, LOG_Y + r, r))


def build():
    b = Building('bell-tower')
    h = POD_HALF

    # --- pódio de blocos com capa de pedra lavrada; patamar e escada na frente ---
    cap = 0.12
    b.box(S.STONE, (-h + 0.06, 0, -h + 0.06), (h - 0.06, POD - cap, h - 0.06), faces='xXzZ')
    b.box(S.GRANITE, (-h, POD - cap, -h), (h, POD, h), along='x')
    b.col_box((-h, 0, -h), (h, POD, h))
    b.box(S.STONE, (-LAND_HALF + 0.06, 0, h - 0.06), (LAND_HALF - 0.06, POD - cap, LAND_Z - 0.06), faces='xXZ')
    b.box(S.GRANITE, (-LAND_HALF, POD - cap, h), (LAND_HALF, POD, LAND_Z), along='x', faces='xXZYy')
    b.col_box((-LAND_HALF, 0, h), (LAND_HALF, POD, LAND_Z))
    b.steps((0, POD, LAND_Z), '+z', STAIR_W, rise=0.18, run=0.25, mat=S.GRANITE)
    # Moldura de pedra lavrada (rodapé e friso sob a capa), só malha: passa 3 cm do pódio
    g = 0.03
    b.box(S.GRANITE, (-h - g, 0, -h - g), (h + g, 0.16, h + g), along='x', faces='xXzZY')
    b.box(S.GRANITE, (-h - g, POD - cap - 0.07, -h - g), (h + g, POD - cap, h + g), along='x', faces='xXzZy')
    b.box(S.GRANITE, (-LAND_HALF - g, 0, h), (LAND_HALF + g, 0.16, LAND_Z + g), along='x', faces='xXZY')
    b.box(S.GRANITE, (-LAND_HALF - g, POD - cap - 0.07, h + g), (LAND_HALF + g, POD - cap, LAND_Z + g), along='x',
          faces='xXZy')

    # --- estrutura: pilares, travessas (nuki), faixa com os consolos e a viga do topo (keta) ---
    for sx in (1, -1):
        for sz in (1, -1):
            pillar(b, sx, sz)
    tie_ring(b, NUKI, NUKI + 0.2, 0.14, 0.34, caps=True)
    frieze(b)
    tie_ring(b, KETA, PLATE - 0.01, 0.22, 0.24, top=False, step=0.02)
    p = TOP
    b.quad(S.WOOD, [(-p, PLATE - 0.01, -p), (p, PLATE - 0.01, -p), (p, PLATE - 0.01, p), (-p, PLATE - 0.01, p)],
           out=(0, -1, 0))   # forro: de baixo não se vê o céu

    # --- viga do sino, apoiada nas travessas; a ponta em balanço (-x) segura o tronco de bater ---
    o = off(NUKI)
    b.box(S.DARK, (-2.0, BEAM_Y0, -0.1), (o + 0.3, BEAM_Y1, 0.1), along='x')
    with b.details():   # pontas da viga encapadas de bronze
        for xa, xb in ((-2.012, -1.9), (o + 0.2, o + 0.312)):
            b.box(S.BRONZE, (xa, BEAM_Y0 - 0.012, -0.112), (xb, BEAM_Y1 + 0.012, 0.112), along='x')
    bell(b)
    striker(b, -2.06, -0.56, ropes=(-1.85, -0.9))

    # --- telhado de telha em irimoya, curvo, de beiral largo ---
    b.roof((-p, -p, p, p), PLATE, S.ROOF_TILED, hip=HIP, axis='x', gable_mat=S.PLASTER, overhang=OVER,
           pitch=math.radians(30), sag=0.5, lift=0.4, lip=LIP, gable_inset=0.22, ridge=(0.34, 0.32),
           detail=True, fascia_mat=S.LACQUER, rafter_mat=S.LACQUER, double_rafters=True, bells=True)
    return b


CLOSE = [
    ('bell', dict(az=25, el=-8, center=(0.0, MOUTH + 0.8, 0.0), size=2.0)),
    ('eave', dict(az=35, el=8, center=(1.7, PLATE - 0.2, 1.7), size=3.0)),
    ('striker', dict(az=-15, el=6, center=(-1.3, LOG_Y + 0.4, 0.0), size=2.6)),
    ('under', dict(az=20, el=-14, center=(0.6, PLATE - 0.45, 1.0), size=3.2)),
]
finish(build(), budget=8000, closeups=CLOSE)
