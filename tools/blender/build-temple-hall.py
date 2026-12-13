"""
Salão dos Sinos (fase 7, o Templo dos Sinos Afundados): o hondō arruinado e meio afundado onde o
Abade espera. Arena do chefe. Uma peça, `temple-hall`, origem no centro do piso (y = 0), frente +z.

  Planta    26 x 20 m por fora (paredes de 0,5: x ±13 / ±12,5, z ±10 / ±9,5). Embasamento de pedra
            até 1,0 m, tábuas escuras entre pilares até 5,0, faixa até o forro; vigas (nageshi) em
            2,3 e 4,2. Pé-direito útil debaixo do telhado: o forro inclinado começa em ~5,8 nas
            paredes e sobe até ~9 na borda do buraco.
  Telhado   quatro águas de telha pesada (kawara), beiral fundo na frente e no fundo (2,5 m) e de
            1,5 nos lados, CORTADO no meio: o buraco do desabamento é um retângulo de 12 x 8 m
            (x ±6, z ±4) sobre o centro, céu aberto em cima da luta. A borda do buraco tem a viga
            de anel (keta) sobre quatro pilares altos, caibros quebrados para fora, telhas soltas e
            duas abas do telhado caídas para dentro. Debaixo das águas, o forro de tábuas com
            caibros aparentes e as quatro vigas de espigão.
  Pilares   cinco com colisão: três inteiros (ao fundo à esquerda, ao fundo à direita e na frente à
            direita do buraco), um quebrado a 2,6 m (frente à esquerda) e um toco de 1,4 m no leste
            (dá para subir: apoio dos mizugumo). O do oeste caiu: só sobrou a base.
  Vigas     a viga de anel da frente quebrou no meio: a metade da esquerda pende da ponta até o topo
            do pilar quebrado; a do oeste pende do pilar do fundo; uma viga de amarração pende da
            parede oeste.
  Estrado   no fundo, x ±5, de z -9,5 a -6,8, 0,6 m, de granito com tampo de tábuas; escada da
            largura inteira (três degraus de 0,2 x 0,3). No fundo dele, a base de lótus quebrada e o
            halo de bronze rachado encostado na parede: de onde o Abade se levanta.
  Nichos    três vãos emoldurados na face de dentro das paredes (3,2 m de largura, 4,2 de altura,
            0,35 de recuo, com alpendre de telha), onde o mapa põe os `sunken-bell`: oeste e leste
            (z = -1,5) e fundo à direita (x = 9). Ver NICHES e o relatório impresso.
  Passagem  vão de 2,5 x 3,0 m na parede leste (z de 4,25 a 6,75), tapado pelos escombros do nó
            `temple-hall_rubble` (o código esconde o nó e tira o colisor dele depois da luta). A
            colisão da peça deixa o vão LIVRE.
  Entrada   vão de 5 m na frente (x ±2,5), até a viga de 4,2; placa rachada em cima, por fora, e
            uma folha da porta caída no chão por dentro.
  Selo      nó `temple-hall_seal`: disco de bronze de 3 m no centro do piso, com a inscrição em
            anel e o lótus no meio (some na fase 3 do chefe), sobre a laje de granito de 4 x 4 m.
  Canto     no fundo à esquerda, um pedaço do telhado caiu e ficou escorado na parede oeste:
            rampa de telhas (colisão em rampa, ~30 graus, sobe até 2,4 m), com caibros e entulho.
  Maré      a mancha vai até 2,0 m: abaixo, pedra e madeira molhadas, verdes e escuras, com cracas,
            limo e algas penduradas; logo acima, a faixa clara de sal; mais alto, seco com musgo.
            É cor de vértice (`tint`), multiplicando a oclusão assada.

Piso: SEM colisão (o chão é o terreno nivelado do site, para a água `salao` funcionar); as lajes
são quads finos a 0,02 m, com falhas onde aparece o lodo do terreno.
Colisão (sólidos convexos, ~150 triângulos): as paredes (seis caixas: oeste, fundo, leste em dois
pedaços em volta da passagem, frente em dois em volta da entrada), o estrado com a escada (um
sólido só, perfil em rampa), os cinco pilares e a rampa do telhado caído. Os nichos não mudam a
colisão (a parede fica cheia: o recuo é só visual, o sino do mapa fica na frente dele).

Rodar:  blender -b -P tools/blender/build-temple-hall.py   (ou: npm run assets:build -- temple-hall)
Gera:   assets-src/temple-hall.blend, frontend/public/assets/models/temple-hall.glb,
        docs/previews/temple-hall.png e os closes temple-hall-*.png (planta cortada, arena vista da
        entrada e do estrado, céu pelo buraco, nichos, passagem com e sem escombros, selo)
"""
import fcntl
import math
import os
import random
import sys
import tempfile

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import ROOT, Building, finish  # noqa: E402

UP = Vector((0, 1, 0))

# =================== medidas (metros) ===================
XO, ZO = 13.0, 10.0          # meia largura e meia profundidade por fora
WT = 0.5                     # espessura das paredes
XI, ZI = XO - WT, ZO - WT    # faces de dentro
STONE_TOP = 1.0              # topo do embasamento de pedra
STONE_OUT = 0.04             # quanto a pedra sai do plano das tábuas
WALL_TOP = 5.0               # topo das tábuas (daí para cima, a faixa até o forro)
PLATE = 5.6                  # topo das paredes dos lados = linha do beiral do telhado
NAGESHI = (2.3, 2.52)        # viga de baixo
HEAD = (4.2, 4.45)           # viga de cima (verga da entrada e dos nichos)
BEAM_OUT = 0.1               # quanto as vigas saem do plano das tábuas
POST_W, POST_OUT = 0.3, 0.07  # pilares das paredes: largura e quanto saem das tábuas
TIDE = 2.0                   # a maré mais alta: a linha d'água nas paredes
SALT = 2.12                  # topo da faixa clara de sal logo acima
SPLITS = (STONE_TOP, TIDE, SALT)

# Telhado: quatro águas sobre (-13, -11, 13, 11), cortado no buraco do meio
ROOF_RECT = (-XO, -11.0, XO, 11.0)
OVER = 1.5
PITCH = math.radians(28)
SAG = 0.35
TH = 0.22                    # espessura do telhado (o forro fica TH abaixo das telhas)
EX, EZ = ROOF_RECT[2] + OVER, ROOF_RECT[3] + OVER
RISE = math.tan(PITCH) * EZ
TW = OVER / EZ
HOLE_X, HOLE_Z = 6.0, 4.0    # o buraco na média: x ±6, z ±4 (12 x 8 m)
# O telhado do kit é cortado num retângulo maior (x ±7, z ±5; EX - EZ = 2 faz o corte cair aí) e os
# "dentes" (pedaços das águas que ficaram, de comprimentos diferentes) avançam até ~2 m para dentro
KIT_X, KIT_Z = HOLE_X + 1.0, HOLE_Z + 1.0
CUT = 1 - KIT_Z / EZ
assert abs((EX - EZ * CUT) - KIT_X) < 1e-6
TEETH_REACH = (0.0, 2.1)     # quanto cada dente avança além do corte do kit (m)


def prof(t):
    return RISE * ((1 - SAG) * t + SAG * t * t)


EAVE_Y = PLATE + TH - prof(TW)


def roof_y(t):
    """Topo das telhas na fração t da subida (0 = beiral, 1 = cumeeira), como Building.roof."""
    return EAVE_Y + prof(t)


def hx(t):
    return EX - EZ * t


def hz(t):
    return EZ * (1 - t)


def t_at(x, z):
    """Fração da subida do telhado em (x, z): a água mais perto do beiral manda."""
    return min(1 - abs(z) / EZ, (EX - abs(x)) / EZ)


def under(x, z):
    """Altura do forro (debaixo das telhas) em (x, z)."""
    return roof_y(max(TW, min(0.8, t_at(x, z)))) - TH


# Entrada, passagem, nichos
ENTRY_HW = 2.5
PASS_Z = (4.25, 6.75)        # passagem leste: z de/até
PASS_H = 3.0
NICHE_W, NICHE_D = 3.2, 0.35
NICHE_STAND = 1.3            # origem do sunken-bell: tanto da face de dentro da parede
NAGI_STAND = 1.8             # a Nagi fica tanto à frente do sino
# (nome, parede, centro ao longo da parede)
NICHES = [('oeste', 'w', -1.5), ('leste', 'e', -1.5), ('fundo', 'b', 9.0)]

# Estrado (x0, x1, z0, z1, topo) e a escada
DAIS = (-5.0, 5.0, -ZI, -6.8, 0.6)
STEP_RISE, STEP_RUN = 0.2, 0.3
DAIS_FOOT = DAIS[3] + math.ceil(DAIS[4] / STEP_RISE - 1e-6) * STEP_RUN

# Pilares de dentro: (x, z, altura quebrada ou None = inteiro)
COL_R = 0.34
RING_X, RING_Z = HOLE_X + 0.2, HOLE_Z + 0.2   # eixo da viga de anel, logo fora do buraco
RING_H = 0.42
RING_TOP = under(RING_X, 0.0) - 0.02
RING_BOTTOM = RING_TOP - RING_H
CAP_H = 0.34                 # bloco (daito) no topo do pilar
COLUMNS = [(-RING_X, -RING_Z, None), (RING_X, -RING_Z, None), (RING_X, RING_Z, None),
           (-RING_X, RING_Z, 2.6), (RING_X, 0.0, 1.4)]
FALLEN_BASE = (-RING_X, 0.0)  # o pilar do oeste caiu: só a base
TIE = (5.05, 5.4)            # vigas de amarração pilar -> parede

# Pedaço do telhado caído no canto do fundo à esquerda: rampa escorada na parede oeste
HEAP_TOP_Y = 2.4
HEAP_Z = (-ZI, -5.7)
HEAP_LEN = 4.2

# Selo
SEAL_R = 1.5
SEAL_Y = 0.04                # a laje de granito do meio fica em 0,04; o selo vai de 0,04 a 0,09
SLAB_HALF = 2.0
FLOOR_Y = 0.02


# =================== ruído (fBm de valor, para manchar a cor de vértice) ===================
def _hash(ix, iy, iz):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def _value(x, y, z):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    sx, sy, sz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    acc = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (sx if dx else 1 - sx) * (sy if dy else 1 - sy) * (sz if dz else 1 - sz)
                acc += w * _hash(ix + dx, iy + dy, iz + dz)
    return acc


def fbm(p, scale=1.6, octaves=3):
    """Ruído suave de 0 a 1 (soma de oitavas de ruído de valor)."""
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        f = scale * (2 ** o)
        total += amp * _value(p.x * f + 17.3 * o, p.y * f + 5.1 * o, p.z * f - 9.7 * o)
        norm += amp
        amp *= 0.5
    return total / norm


def _mix(a, c, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, c))


def _scale(col, k):
    return tuple(min(1.0, c * k) for c in col)


# =================== cor de vértice ===================
WET_DEEP = (0.3, 0.36, 0.27)       # pedra molhada no pé
WET_HIGH = (0.46, 0.52, 0.38)      # pedra molhada logo abaixo da linha
SLIME = (0.36, 0.46, 0.27)         # limo nas faces de cima molhadas (piso, degraus)
SALT_COL = (0.74, 0.74, 0.67)
DRY = (0.78, 0.78, 0.74)
MOSS = (0.5, 0.66, 0.32)
WOOD_WET = (0.46, 0.5, 0.4)        # madeira encharcada (escura e esverdeada)
WOOD_DRY = (0.66, 0.63, 0.56)


def tint(piece, mat, p, n, c):
    """Mancha de maré (pela altura do centro da face), limo, sal, musgo e verdete."""
    k = 0.9 + 0.16 * fbm(p)
    if mat == S.GRANITE and n.y > 0.5 and c.y > PLATE:   # musgo em cima do telhado
        return _scale(_mix((0.42, 0.56, 0.3), (0.34, 0.48, 0.26), fbm(p, 2.0)), k)
    if mat in (S.STONE, S.GRANITE) and c.x > XI - 2.2 and 3.0 < c.z < 8.0 and c.y > TIDE:
        # blocos de cima do escombro: pedra suja, não lavada
        return _scale(_mix((0.58, 0.6, 0.52), (0.48, 0.54, 0.42), fbm(p, 1.2)), k)
    if mat in (S.STONE, S.GRANITE):
        if c.y < TIDE - 1e-4:
            col = _mix(WET_DEEP, WET_HIGH, p.y / TIDE)
            if n.y > 0.6:
                col = _mix(col, SLIME, 0.35 + 0.5 * fbm(p, 0.7))
                if c.y < 0.2:   # lajes do piso: cada uma com um tom (umas mais lavadas, outras com mais limo)
                    h = _hash(int(math.floor(c.x / 2)), 7, int(math.floor(c.z / 2)))
                    col = _scale(_mix(col, (0.3, 0.38, 0.24), h * 0.6), 0.88 + 0.24 * _hash(int(c.x * 3), 3, int(c.z * 3)))
            return _scale(col, k)
        if c.y < SALT - 1e-4:
            return _scale(SALT_COL, 0.96 + 0.06 * fbm(p, 4.0))
        m = fbm(p, 1.1)
        col = _mix(DRY, MOSS, max(0.0, (m - 0.42) * (2.2 if n.y > 0.6 else 1.3)))
        return _scale(col, k)
    if mat in (S.WOOD, S.DARK):
        if c.y < TIDE - 1e-4:
            return _scale(_mix(WOOD_WET, (0.4, 0.46, 0.34), fbm(p, 0.9)), k)
        if c.y < SALT - 1e-4:
            return _scale((0.74, 0.73, 0.66), k)
        col = WOOD_DRY
        if c.y < 3.2:   # a umidade sobe pela madeira acima da linha
            col = _mix(WOOD_WET, WOOD_DRY, (c.y - SALT) / (3.2 - SALT))
        return _scale(col, k)
    if mat in (S.KAWARA, S.TILE):
        if c.y < TIDE:
            return _scale(_mix((0.56, 0.62, 0.48), SLIME, fbm(p, 1.2)), k)
        m = fbm(p, 0.35)
        col = _mix((0.8, 0.8, 0.76), (0.5, 0.62, 0.38), (m - 0.36) * 2.6)
        if abs(c.x) < KIT_X + 2.5 and abs(c.z) < KIT_Z + 2.5:   # perto do buraco: molhado e com limo
            col = _mix(col, (0.48, 0.56, 0.4), 0.35)
        return _scale(col, k)
    if mat == S.BRONZE:      # verdete: verde de folha, nunca ciano
        if c.y < TIDE:
            return _scale(_mix((0.6, 0.84, 0.52), (0.5, 0.72, 0.44), fbm(p, 2.5)), k)
        return _scale(_mix((0.66, 0.86, 0.58), (0.54, 0.74, 0.48), fbm(p, 1.8)), k)
    if mat == S.PLASTER and abs(n.y) < 0.2 and (abs(abs(c.x) - (XI + NICHE_D)) < 0.01 or abs(c.z + ZI + NICHE_D) < 0.01):
        # fundo dos nichos: reboco velho, molhado embaixo, sal na linha, manchado em cima
        if c.y < TIDE - 1e-4:
            return _scale(_mix((0.42, 0.48, 0.36), (0.56, 0.6, 0.48), p.y / TIDE), k)
        if c.y < SALT - 1e-4:
            return _scale(SALT_COL, k)
        return _scale(_mix((0.74, 0.72, 0.64), (0.6, 0.62, 0.5), fbm(p, 1.4)), k)
    if mat == S.PAPER:                 # ofuda velhos
        return _scale((0.74, 0.7, 0.58), k)
    if mat == S.PLASTER:
        if c.y < TIDE - 0.02:          # cracas
            return (0.86, 0.84, 0.76)
        if c.y < SALT + 0.08:          # fita de sal
            return _scale((0.6, 0.6, 0.54), 0.92 + 0.12 * fbm(p, 3.0))
        return _scale(_mix((0.7, 0.68, 0.6), (0.6, 0.62, 0.5), fbm(p, 0.8)), k)   # faixa manchada
    if mat == S.THATCH:                # algas
        return _scale(_mix((0.28, 0.4, 0.18), (0.36, 0.44, 0.2), fbm(p, 3.0)), k)
    if mat == S.EARTH:                 # lodo (a textura de barro é ocre: puxa para o verde-oliva escuro)
        # (o barro da textura é ocre: o azul alto no tinto tira o laranja e deixa marrom-oliva escuro)
        return _scale(_mix((0.26, 0.29, 0.27), (0.21, 0.27, 0.24), fbm(p, 1.5)), k)
    if mat == S.BASALT:                # rachaduras e frestas
        return (0.32, 0.32, 0.3)
    return None


# =================== auxiliares de malha ===================
def vface(b, mat, P, u0, u1, y0, y1, out, holes=(), splits=SPLITS):
    """
    Face vertical de u0 a u1 e y0 a y1 (P(u, y) -> ponto), cortada nas alturas da maré (para a
    linha d'água sair nítida) e sem os buracos [(ua, ub, ya, yb)].
    """
    if u1 - u0 < 1e-4 or y1 - y0 < 1e-4:
        return
    ys = sorted({y0, y1} | {s for s in splits if y0 + 1e-4 < s < y1 - 1e-4}
                | {h for hole in holes for h in hole[2:] if y0 + 1e-4 < h < y1 - 1e-4})
    for ya, yb in zip(ys, ys[1:]):
        ym = (ya + yb) / 2
        u, segs = u0, []
        for ha, hb, hy0, hy1 in sorted(holes):
            if hy0 < ym < hy1:
                if ha > u:
                    segs.append((u, min(ha, u1)))
                u = max(u, hb)
        if u < u1:
            segs.append((u, u1))
        for ua, ub in segs:
            if ub - ua > 1e-4:
                b.quad(mat, [P(ua, ya), P(ub, ya), P(ub, yb), P(ua, yb)], out=out)


def obox(b, mat, c, axes, half, faces='xXyYzZ'):
    """Caixa orientada: centro `c`, eixos (U, V, W) e meias medidas (hu, hv, hw)."""
    c = Vector(c)
    U, V, W = (Vector(a) for a in axes)
    hu, hv, hw = half

    def P(i, j, k):
        return c + U * (i * hu) + V * (j * hv) + W * (k * hw)

    spec = {
        'x': ([(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)], -U),
        'X': ([(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], U),
        'y': ([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], -V),
        'Y': ([(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)], V),
        'z': ([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)], -W),
        'Z': ([(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], W),
    }
    for f in faces:
        pts, out = spec[f]
        b.quad(mat, [P(*q) for q in pts], out=out)


def rot_axes(yaw=0.0, pitch=0.0, roll=0.0):
    """Eixos (U, V, W) girados: yaw em torno de y, pitch em torno de x, roll em torno de z (radianos)."""
    m = Matrix.Rotation(yaw, 3, 'Y') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Z')
    return m @ Vector((1, 0, 0)), m @ Vector((0, 1, 0)), m @ Vector((0, 0, 1))


def frame_of(n):
    """Dois vetores tangentes a uma superfície de normal `n`."""
    n = Vector(n).normalized()
    t = n.cross(UP) if abs(n.y) < 0.9 else n.cross(Vector((1, 0, 0)))
    t.normalize()
    return t, n.cross(t).normalized()


def beam_between(b, mat, a, c, w, h, faces='bsse'):
    """
    Viga de `a` a `c` (seção w x h, o lado h fica na vertical do plano da viga), só com as faces
    pedidas: 't' topo, 'b' baixo, 's' os dois lados, 'e' as duas pontas.
    """
    a, c = Vector(a), Vector(c)
    d = (c - a)
    if d.length < 1e-4:
        return
    d.normalize()
    side = UP.cross(d)
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    up = d.cross(side).normalized()
    if up.y < 0:
        up, side = -up, -side
    hw, hh = w / 2, h / 2

    def q(p, su, sv):
        return p + side * (su * hw) + up * (sv * hh)

    if 't' in faces:
        b.quad(mat, [q(a, -1, 1), q(a, 1, 1), q(c, 1, 1), q(c, -1, 1)], out=up)
    if 'b' in faces:
        b.quad(mat, [q(a, -1, -1), q(a, 1, -1), q(c, 1, -1), q(c, -1, -1)], out=-up)
    if 's' in faces:
        for su in (-1, 1):
            b.quad(mat, [q(a, su, -1), q(a, su, 1), q(c, su, 1), q(c, su, -1)], out=side * su)
    if 'e' in faces:
        for p, out in ((a, -d), (c, d)):
            b.quad(mat, [q(p, -1, -1), q(p, 1, -1), q(p, 1, 1), q(p, -1, 1)], out=out)


def barnacle(b, rng, p, n, r):
    """Craca: cone baixo de quatro lados, achatado, com a boca no topo."""
    n = Vector(n).normalized()
    t, s = frame_of(n)
    p = Vector(p) - n * 0.004
    h = r * rng.uniform(0.7, 1.0)
    a0 = rng.uniform(0, 2 * math.pi)
    base, top = [], []
    for j in range(4):
        a = a0 + 2 * math.pi * j / 4
        d = t * math.cos(a) + s * math.sin(a)
        base.append(p + d * r * rng.uniform(0.85, 1.1))
        top.append(p + n * h + d * r * 0.42)
    for j in range(4):
        k = (j + 1) % 4
        mid = (base[j] + base[k]) / 2 - p
        b.quad(S.PLASTER, [base[j], base[k], top[k], top[j]], out=mid + n * 0.4)
    b.quad(S.PLASTER, top, out=n)


def barnacles(b, rng, P, n, u0, u1, y0, y1, count, size=(0.02, 0.04), bias=1.6):
    """Cracas em grupos numa face (P(u, y) -> ponto, normal `n`), mais densas embaixo."""
    made = 0
    while made < count:
        cu = rng.uniform(u0, u1)
        cy = y0 + (y1 - y0) * rng.random() ** bias
        for _ in range(rng.randint(2, 5)):
            if made >= count:
                break
            u = min(max(cu + rng.uniform(-0.12, 0.12), u0 + 0.03), u1 - 0.03)
            y = min(max(cy + rng.uniform(-0.08, 0.08), y0 + 0.03), y1 - 0.03)
            barnacle(b, rng, P(u, y), n, rng.uniform(*size))
            made += 1


def weed(b, rng, top, n, length, width=0.07):
    """Fita de alga pendurada de `top`, colada na face de normal `n` (três segmentos, balançando)."""
    n = Vector(n).normalized()
    t, _ = frame_of(n)
    pts = [Vector(top) + n * 0.012]
    for i in range(3):
        sway = t * rng.uniform(-0.05, 0.05)
        pts.append(pts[-1] + Vector((0, -length / 3, 0)) + sway + n * 0.008)
    for i in range(3):
        w0, w1 = width * (1 - i / 4), width * (1 - (i + 1) / 4)
        b.quad(S.THATCH, [pts[i] - t * w0 / 2, pts[i] + t * w0 / 2, pts[i + 1] + t * w1 / 2, pts[i + 1] - t * w1 / 2],
               out=n)


def patch(b, rng, mat, c, n, r, k=7, lift=0.012):
    """Mancha chata e irregular (musgo, lodo) colada numa superfície de normal `n`."""
    n = Vector(n).normalized()
    t, s = frame_of(n)
    a0 = rng.uniform(0, 2 * math.pi)
    pts = []
    for j in range(k):
        a = a0 + 2 * math.pi * j / k
        rr = r * rng.uniform(0.6, 1.15)
        pts.append(Vector(c) + n * lift + (t * math.cos(a) + s * math.sin(a) * rng.uniform(0.7, 1.0)) * rr)
    b.quad(mat, pts, out=n)


def rock(b, rng, x, z, y, size=1.0, mat=S.STONE):
    """Pedra solta: tronco de pirâmide torto assentado em y."""
    rx, rz, h = (rng.uniform(0.13, 0.19) * size, rng.uniform(0.15, 0.22) * size, rng.uniform(0.1, 0.15) * size)
    yaw = rng.uniform(-0.6, 0.6)
    c, s = math.cos(yaw), math.sin(yaw)

    def corner(sx, sz, k):
        px, pz = sx * rx * k, sz * rz * k
        return x + px * c - pz * s, z + px * s + pz * c

    signs = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    base = [(px, max(y - 0.02, 0.002), pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    y_top = y + h * rng.uniform(0.8, 1.0)
    top = [(px, y_top + rng.uniform(-0.015, 0.015) * size, pz) for px, pz in
           (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(mat, [base[i], base[j], top[j], top[i]], out=mid)
    for i in (1, 2):
        b.quad(mat, [top[0], top[i], top[i + 1]], out=(0, 1, 0))


def crack(b, rng, P, n, u, y_top, y_bottom, width=(0.014, 0.03)):
    """Rachadura escura em zigue-zague descendo a parede (fitas finas de basalto rente à face)."""
    n = Vector(n)
    pts = [(u, y_top)]
    while pts[-1][1] > y_bottom:
        pu, py = pts[-1]
        pts.append((pu + rng.uniform(-0.16, 0.16), max(y_bottom, py - rng.uniform(0.18, 0.4))))
    for (ua, ya), (uc, yc) in zip(pts, pts[1:]):
        wa, wc = rng.uniform(*width), rng.uniform(*width)
        a, c = P(ua, ya) + n * 0.005, P(uc, yc) + n * 0.005
        t = (P(ua + 1, ya) - P(ua, ya)).normalized()
        b.quad(S.BASALT, [a - t * wa, a + t * wa, c + t * wc, c - t * wc], out=n)


def tile_shard(b, rng, x, y, z, size=1.0, tilt=0.25, mat=S.KAWARA):
    """Pedaço de telha caído, achatado, meio torto."""
    U, V, W = rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-tilt, tilt), pitch=rng.uniform(-tilt, tilt))
    half = (rng.uniform(0.12, 0.2) * size, 0.016, rng.uniform(0.1, 0.16) * size)
    drop = abs(U.y) * half[0] + abs(V.y) * half[1] + abs(W.y) * half[2]   # o quanto desce abaixo do centro
    obox(b, mat, (x, max(y + 0.02, drop + 0.005), z), (U, V, W), half, faces='xXYzZ')


# =================== paredes ===================
class Wall:
    """
    Uma parede reta. `axis` 'x' = corre ao longo de x (frente e fundo), 'z' = ao longo de z (lados);
    `s` = lado (+1 / -1). u é a coordenada ao longo da parede, w a perpendicular (para fora = s).
    """

    def __init__(self, axis, s, posts, doors=(), niches=(), windows=()):
        self.axis, self.s = axis, s
        self.posts = posts
        self.windows = list(windows)  # (u0, u1, quebrada): janela de treliça entre as duas vigas
        self.doors = list(doors)     # (u0, u1, y1): vão que atravessa
        self.niches = list(niches)   # (u0, u1, y1): recuo só na face de dentro
        self.w_out = s * (ZO if axis == 'x' else XO)
        self.w_in = s * (ZI if axis == 'x' else XI)
        self.half_out = XO if axis == 'x' else ZO
        self.half_in = XI if axis == 'x' else ZI

    def Q(self, u, y, w):
        return Vector((u, y, w)) if self.axis == 'x' else Vector((w, y, u))

    def plane(self, w):
        return lambda u, y: self.Q(u, y, w)

    def normal(self, sign=1):
        n = Vector((0, 0, self.s)) if self.axis == 'x' else Vector((self.s, 0, 0))
        return n * sign

    def along(self):
        return Vector((1, 0, 0)) if self.axis == 'x' else Vector((0, 0, 1))

    def under_at(self, u, w):
        return under(u, w) if self.axis == 'x' else under(w, u)

    def top_points(self, w, u0, u1):
        """Topo da faixa (o forro) ao longo da parede no plano w: quebra onde as águas se encontram."""
        aw = abs(w)
        if self.axis == 'x':
            brk = EX - EZ * (1 - aw / EZ)
        else:
            brk = EZ * (1 - (EX - aw) / EZ)
        us = sorted({u0, u1} | {v for v in (-brk, brk) if u0 + 1e-3 < v < u1 - 1e-3})
        return [(u, self.under_at(u, w)) for u in us]


def build_wall(b, rng, wall):
    """Desenha as duas faces de uma parede: pedra, tábuas, faixa, pilares, vigas, vãos e nichos."""
    for side in ('out', 'in'):
        outside = side == 'out'
        w = wall.w_out if outside else wall.w_in
        sgn = wall.s if outside else -wall.s     # para onde esta face olha, em w
        n = wall.normal(1 if outside else -1)
        half = wall.half_out if outside else wall.half_in
        holes = [(u0, u1, -1.0, y1) for u0, u1, y1 in wall.doors]
        if not outside:
            holes += [(u0, u1, -1.0, y1) for u0, u1, y1 in wall.niches]
        P = wall.plane(w)
        # Embasamento de pedra (sai STONE_OUT das tábuas) e a capa dele
        ws = w + sgn * STONE_OUT
        ext = STONE_OUT if outside else -STONE_OUT
        vface(b, S.STONE, wall.plane(ws), -half - ext, half + ext, 0.0, STONE_TOP, n, holes)
        cuts = sorted((h[0], h[1]) for h in holes)
        segs, u = [], -half - ext
        for u0, u1 in cuts:
            if u0 > u:
                segs.append((u, u0))
            u = max(u, u1)
        segs.append((u, half + ext))
        for ua, uc in segs:
            b.quad(S.STONE, [wall.Q(ua, STONE_TOP, w), wall.Q(uc, STONE_TOP, w), wall.Q(uc, STONE_TOP, ws),
                             wall.Q(ua, STONE_TOP, ws)], out=UP)
            for uu, d in ((ua, -1), (uc, 1)):   # pontas da pedra nos vãos
                if abs(abs(uu) - (half + ext)) > 1e-3:
                    b.quad(S.STONE, [wall.Q(uu, 0, w), wall.Q(uu, 0, ws), wall.Q(uu, STONE_TOP, ws), wall.Q(uu, STONE_TOP, w)],
                           out=wall.along() * d)
        # Tábuas (escuras por dentro, gastas por fora)
        vface(b, S.DARK if not outside else S.WOOD, P, -half, half, STONE_TOP, WALL_TOP, n, holes)
        # Faixa até o forro (reboco manchado por fora, tábuas por dentro)
        pts = wall.top_points(w, -half, half)
        mat = S.PLASTER if outside else S.DARK
        for (ua, ya), (uc, yc) in zip(pts, pts[1:]):
            b.quad(mat, [P(ua, WALL_TOP), P(uc, WALL_TOP), P(uc, yc + 0.02), P(ua, ya + 0.02)], out=n)
        # Vigas nageshi (saem BEAM_OUT): cortadas pelos vãos mais altos que elas
        for y0, y1 in (NAGESHI, HEAD):
            cut = sorted((h[0], h[1]) for h in holes if h[3] > y0 + 1e-3)
            segs, u = [], -half - (BEAM_OUT if outside else -BEAM_OUT)
            for u0, u1 in cut:
                if u0 > u:
                    segs.append((u, u0))
                u = max(u, u1)
            segs.append((u, half + (BEAM_OUT if outside else -BEAM_OUT)))
            wb = w + sgn * BEAM_OUT
            for ua, uc in segs:
                vface(b, S.DARK, wall.plane(wb), ua, uc, y0, y1, n, splits=())
                b.quad(S.DARK, [wall.Q(ua, y1, w), wall.Q(uc, y1, w), wall.Q(uc, y1, wb), wall.Q(ua, y1, wb)], out=UP)
                b.quad(S.DARK, [wall.Q(ua, y0, w), wall.Q(uc, y0, w), wall.Q(uc, y0, wb), wall.Q(ua, y0, wb)], out=-UP)
                for uu, d in ((ua, -1), (uc, 1)):
                    if abs(abs(uu) - half) > BEAM_OUT + 1e-3:
                        b.quad(S.DARK, [wall.Q(uu, y0, w), wall.Q(uu, y0, wb), wall.Q(uu, y1, wb), wall.Q(uu, y1, w)],
                               out=wall.along() * d)
        # Pilares das paredes (saem POST_OUT; por fora vão até o forro, por dentro até a faixa)
        wp = w + sgn * POST_OUT
        for u in wall.posts:
            ua, uc = max(-half, u - POST_W / 2), min(half, u + POST_W / 2)
            if uc - ua < 0.05:
                continue
            if not outside and any(abs(u - e) < 0.3 for n0, n1, _y in wall.niches for e in (n0, n1)):
                continue   # por dentro, a moldura do nicho faz as vezes do pilar
            ytop = min(y for _u, y in wall.top_points(w, ua, uc)) if outside else WALL_TOP
            vface(b, S.DARK, wall.plane(wp), ua, uc, 0.0, ytop, n)
            for uu, d in ((ua, -1), (uc, 1)):
                if abs(abs(uu) - half) < 1e-3:
                    continue
                vface(b, S.DARK, lambda t, y, uu=uu: wall.Q(uu, y, w + sgn * t), 0.0, POST_OUT, 0.0, ytop,
                      wall.along() * d)
        # Janelas de treliça (renji-mado) entre as vigas, com moldura saliente
        for u0, u1, broken in wall.windows:
            ya, yb = NAGESHI[1] + 0.2, HEAD[0] - 0.2
            if broken and not outside:
                # a treliça caiu para dentro: só a moldura e o buraco escuro (tábuas de trás)
                b.quad(S.BASALT, [P(u0, ya) + n * 0.01, P(u1, ya) + n * 0.01, P(u1, yb) + n * 0.01, P(u0, yb) + n * 0.01],
                       out=n)
            else:
                b.quad(S.PANELS, [P(u0, ya) + n * 0.012, P(u1, ya) + n * 0.012, P(u1, yb) + n * 0.012,
                                  P(u0, yb) + n * 0.012], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], rect=S.PANEL['lattice'], out=n)
            f, d = 0.09, 0.06
            wf = w + sgn * d
            strips = [(u0 - f, u1 + f, ya - f, ya, 'h'), (u0 - f, u1 + f, yb, yb + f, 'h'),
                      (u0 - f, u0, ya, yb, 'v'), (u1, u1 + f, ya, yb, 'v')]
            for sa, sc, y0, y1, kind in strips:
                b.quad(S.DARK, [wall.Q(sa, y0, wf), wall.Q(sc, y0, wf), wall.Q(sc, y1, wf), wall.Q(sa, y1, wf)], out=n)
                if kind == 'h':
                    for yy, o in ((y0, -UP), (y1, UP)):
                        b.quad(S.DARK, [wall.Q(sa, yy, w), wall.Q(sc, yy, w), wall.Q(sc, yy, wf), wall.Q(sa, yy, wf)], out=o)
                else:
                    for uu, o in ((sa, -1), (sc, 1)):
                        b.quad(S.DARK, [wall.Q(uu, y0, w), wall.Q(uu, y1, w), wall.Q(uu, y1, wf), wall.Q(uu, y0, wf)],
                               out=wall.along() * o)
    # Vãos que atravessam: ombreiras e o lado de baixo da verga
    wa, wc = sorted((wall.w_in, wall.w_out))
    for u0, u1, y1 in wall.doors:
        for uu, d in ((u0, 1), (u1, -1)):
            vface(b, S.DARK, lambda t, y, uu=uu: wall.Q(uu, y, t), wa, wc, 0.0, y1, wall.along() * d)
        b.quad(S.DARK, [wall.Q(u0, y1, wa), wall.Q(u1, y1, wa), wall.Q(u1, y1, wc), wall.Q(u0, y1, wc)], out=-UP)
    # Nichos: fundo, lados e o lado de baixo da verga (o recuo é só da face de dentro)
    for u0, u1, y1 in wall.niches:
        wb = wall.w_in + wall.s * NICHE_D
        n_in = wall.normal(-1)
        vface(b, S.STONE, wall.plane(wb), u0, u1, 0.0, STONE_TOP, n_in)
        vface(b, S.PLASTER, wall.plane(wb), u0, u1, STONE_TOP, y1, n_in)   # reboco velho: o sino se destaca
        wa2, wc2 = sorted((wall.w_in, wb))
        for uu, d in ((u0, 1), (u1, -1)):
            vface(b, S.DARK, lambda t, y, uu=uu: wall.Q(uu, y, t), wa2, wc2, 0.0, y1, wall.along() * d)
        b.quad(S.DARK, [wall.Q(u0, y1, wa2), wall.Q(u1, y1, wa2), wall.Q(u1, y1, wc2), wall.Q(u0, y1, wc2)], out=-UP)


def niche_walls():
    """As paredes com os vãos e nichos, e a colisão de cada uma."""
    nw = NICHE_W / 2
    niche = {k: [] for k in 'wbe'}
    for _name, side, u in NICHES:
        niche[side].append((u - nw, u + nw, HEAD[0]))
    side_posts = [-ZO, -6.6, -1.5 - nw, -1.5 + nw, 3.4, 6.7, ZO]
    walls = [
        Wall('x', 1, [-XO, -9.5, -6.0, -ENTRY_HW, ENTRY_HW, 6.0, 9.5, XO], doors=[(-ENTRY_HW, ENTRY_HW, HEAD[0])],
             windows=[(-9.1, -6.4, False), (6.4, 9.1, True)]),
        Wall('x', -1, [-XO, -9.75, -6.5, -3.25, 0.0, 3.25, 9.0 - nw, 9.0 + nw, XO], niches=niche['b'],
             windows=[(-6.1, -3.65, True), (3.75, 6.9, False)]),
        Wall('z', -1, side_posts, niches=niche['w'], windows=[(-9.6, -7.0, False), (3.8, 6.3, False)]),
        Wall('z', 1, [-ZO, -6.6, -1.5 - nw, -1.5 + nw, PASS_Z[0], PASS_Z[1], ZO],
             doors=[(PASS_Z[0], PASS_Z[1], PASS_H)], niches=niche['e'], windows=[(-9.6, -7.0, True), (7.15, 9.6, False)]),
    ]
    return walls


def wall_collision(b):
    """Seis caixas: oeste, fundo, leste em volta da passagem e frente em volta da entrada."""
    top = PLATE + 0.4
    b.col_box((-XO, 0.0, -ZO), (-XI, top, ZO))                     # oeste
    b.col_box((-XI, 0.0, -ZO), (XI, top, -ZI))                     # fundo
    b.col_box((XI, 0.0, -ZO), (XO, top, PASS_Z[0]))                # leste, até a passagem
    b.col_box((XI, 0.0, PASS_Z[1]), (XO, top, ZO))                 # leste, depois da passagem
    b.col_box((-XI, 0.0, ZI), (-ENTRY_HW, top, ZO))                # frente, esquerda
    b.col_box((ENTRY_HW, 0.0, ZI), (XI, top, ZO))                  # frente, direita


def exterior_base(b):
    """Meio-fio de pedra em volta, por fora (0,2 m, sai 0,35), interrompido na entrada."""
    h, d = 0.2, 0.35
    runs = [
        ((-XO - d, ZO), (-ENTRY_HW, ZO), (0, 0, 1)), ((ENTRY_HW, ZO), (XO + d, ZO), (0, 0, 1)),
        ((-XO - d, -ZO), (XO + d, -ZO), (0, 0, -1)),
        ((-XO, -ZO - d), (-XO, ZO + d), (-1, 0, 0)), ((XO, -ZO - d), (XO, PASS_Z[0]), (1, 0, 0)),
        ((XO, PASS_Z[1]), (XO, ZO + d), (1, 0, 0)),
    ]
    for (ax, az), (cx, cz), n in runs:
        n = Vector(n)
        a, c = Vector((ax, 0, az)), Vector((cx, 0, cz))
        a2, c2 = a + n * d, c + n * d
        b.quad(S.GRANITE, [a + UP * h, c + UP * h, c2 + UP * h, a2 + UP * h], out=UP)
        b.quad(S.GRANITE, [a2, c2, c2 + UP * h, a2 + UP * h], out=n)
    for x, z, n in ((-ENTRY_HW, ZO, (1, 0, 0)), (ENTRY_HW, ZO, (-1, 0, 0)), (XO, PASS_Z[0], (0, 0, 1)),
                    (XO, PASS_Z[1], (0, 0, -1))):
        o = Vector((0, 0, d)) if z == ZO else Vector((d, 0, 0))
        p = Vector((x, 0, z))
        b.quad(S.GRANITE, [p, p + o, p + o + UP * h, p + UP * h], out=n)


# =================== telhado ===================
def roof(b):
    """O telhado do kit (quatro águas cortadas no buraco), o forro por baixo e a borda do buraco."""
    info = b.roof(ROOF_RECT, PLATE, S.ROOF_TILED, hip=1.0, axis='x', cut=CUT, col=False, overhang=OVER,
                  pitch=PITCH, sag=SAG, thickness=TH, lift=0.32, corner_span=2.4, detail=False)
    assert abs(info['eave_y'] - roof_y(0)) < 1e-4, (info['eave_y'], roof_y(0))
    # Forro: as águas de novo, TH abaixo, olhando para baixo, do beiral (TW) até o buraco
    ts = [TW] + [TW + (CUT - TW) * k / 5 for k in range(1, 6)]
    for t0, t1 in zip(ts, ts[1:]):
        y0, y1 = roof_y(t0) - TH, roof_y(t1) - TH
        for sg in (1, -1):
            b.quad(S.DARK, [(-hx(t0), y0, sg * hz(t0)), (hx(t0), y0, sg * hz(t0)), (hx(t1), y1, sg * hz(t1)),
                            (-hx(t1), y1, sg * hz(t1))], out=(0, -1, -sg * 0.4))
            b.quad(S.DARK, [(sg * hx(t0), y0, -hz(t0)), (sg * hx(t0), y0, hz(t0)), (sg * hx(t1), y1, hz(t1)),
                            (sg * hx(t1), y1, -hz(t1))], out=(-sg * 0.4, -1, 0))
    # Borda do buraco: a espessura das telhas, virada para dentro do buraco
    yt, yb = roof_y(CUT), roof_y(CUT) - TH
    corners = [(-KIT_X, -KIT_Z), (KIT_X, -KIT_Z), (KIT_X, KIT_Z), (-KIT_X, KIT_Z)]
    for (ax, az), (cx, cz) in zip(corners, corners[1:] + corners[:1]):
        mid = Vector(((ax + cx) / 2, 0, (az + cz) / 2))
        b.quad(S.KAWARA, [(ax, yb, az), (cx, yb, cz), (cx, yt, cz), (ax, yt, az)], out=-mid)
    return info


def rafters(b, rng):
    """
    Caibros aparentes debaixo do forro (três faces), das paredes até o espigão ou o buraco; no
    buraco eles passam da borda e quebram (pontas tortas, alguns caídos).
    """
    rw, rh = 0.13, 0.15
    step = 1.55

    def path(P, t0, t1, n=2):
        return [P(t0 + (t1 - t0) * i / n) for i in range(n + 1)]

    lines = []
    # águas da frente e do fundo: correm em z
    for sg in (1, -1):
        for i in range(-7, 8):
            x = i * step + 0.3 * sg
            t0 = 1 - ZI / EZ
            t1 = min(CUT, (EX - abs(x)) / EZ)
            if t1 - t0 < 0.03:
                continue
            P = (lambda t, x=x, sg=sg: Vector((x, roof_y(t) - TH - rh / 2, sg * hz(t))))
            lines.append((P, t0, t1, t1 >= CUT - 1e-6, Vector((0, 0, -sg))))
    # águas dos lados: correm em x
    for sg in (1, -1):
        for i in range(-6, 7):
            z = i * step + 0.4 * sg
            t0 = (EX - XI) / EZ
            t1 = min(CUT, 1 - abs(z) / EZ)
            if t1 - t0 < 0.03:
                continue
            P = (lambda t, z=z, sg=sg: Vector((sg * hx(t), roof_y(t) - TH - rh / 2, z)))
            lines.append((P, t0, t1, t1 >= CUT - 1e-6, Vector((-sg, 0, 0))))
    for P, t0, t1, to_hole, inward in lines:
        pts = path(P, t0, t1)
        for a, c in zip(pts, pts[1:]):
            beam_between(b, S.DARK, a, c, rw, rh, faces='bs')
        end = pts[-1]
        if to_hole:
            # ponta quebrada: passa da borda, às vezes caída
            r = rng.random()
            if r < 0.6:
                d = (pts[-1] - pts[-2]).normalized()
                over = rng.uniform(0.25, 1.1)
                droop = Vector((0, -rng.uniform(0.0, 0.35) * over, 0))
                tip = end + d * over + droop
                beam_between(b, S.DARK, end, tip, rw, rh, faces='tbse')
            elif r < 0.75:
                tip = end + inward * rng.uniform(0.3, 0.6) + Vector((0, -rng.uniform(0.8, 1.8), 0))
                beam_between(b, S.DARK, end, tip, rw, rh, faces='tbse')
            else:
                beam_between(b, S.DARK, pts[-2], end, rw, rh, faces='e')


def hip_beams(b):
    """As quatro vigas de espigão, do canto das paredes até o canto do buraco, logo abaixo do forro."""
    t0 = 1 - ZI / EZ
    for sx in (1, -1):
        for sz in (1, -1):
            pts = [Vector((sx * hx(t), roof_y(t) - TH - 0.17, sz * hz(t))) for t in (t0, (t0 + CUT) / 2, CUT)]
            for a, c in zip(pts, pts[1:]):
                beam_between(b, S.DARK, a, c, 0.3, 0.34, faces='bse' if c is pts[-1] else 'bs')


FLAPS = [  # (ponta a, ponta c da dobra na borda do corte, para dentro, ângulo de queda, comprimento)
    ((-3.2, -KIT_Z), (-0.6, -KIT_Z), (0, 0, 1), 58, 2.0),
    ((KIT_X, 0.8), (KIT_X, 2.6), (-1, 0, 0), 66, 1.6),
    ((-KIT_X + 0.4, KIT_Z), (-3.6, KIT_Z), (0, 0, -1), 72, 2.3),
]


def teeth(b, rng):
    """
    Borda rasgada do buraco: a partir do corte do kit, cada água continua em pedaços de 0,7 a 1,8 m
    de largura que avançam de 0 a ~2 m (pontas tortas), presos até a linha do espigão. Cada dente
    tem telha em cima, forro embaixo, a espessura nas pontas e nos lados.
    """
    def water(axis, sg):
        if axis == 'z':      # frente (+z) e fundo (-z): borda ao longo de x
            return (lambda u, t: Vector((u, roof_y(t), sg * hz(t)))), hx, KIT_X, Vector((0, 1, sg * 0.6))
        return (lambda u, t: Vector((sg * hx(t), roof_y(t), u))), hz, KIT_Z, Vector((sg * 0.6, 1, 0))

    def reserved(axis, sg, u0, u1):
        for (ax, az), (cx, cz), _in, _ang, _len in FLAPS:
            if axis == 'z' and abs(az - sg * KIT_Z) < 1e-6 and abs(cz - sg * KIT_Z) < 1e-6:
                a, c = sorted((ax, cx))
            elif axis == 'x' and abs(ax - sg * KIT_X) < 1e-6 and abs(cx - sg * KIT_X) < 1e-6:
                a, c = sorted((az, cz))
            else:
                continue
            if u0 < c + 0.1 and u1 > a - 0.1:
                return True
        return False

    down = Vector((0, -TH, 0))
    for axis, sg in (('z', 1), ('z', -1), ('x', 1), ('x', -1)):
        P, lim, L, top_n = water(axis, sg)
        u = -L
        while u < L - 0.2:
            uc = min(L, u + rng.uniform(0.7, 1.8))
            ua = u
            u = uc
            if reserved(axis, sg, ua, uc) or rng.random() < 0.18:
                continue
            ra, rc = (rng.uniform(*TEETH_REACH) for _ in range(2))
            ta, tc = CUT + ra / EZ, CUT + rc / EZ
            # o dente não passa da linha do espigão
            a0, c0 = Vector(P(ua, CUT)), Vector(P(uc, CUT))
            a1 = Vector(P(max(ua, -lim(ta)), ta))
            c1 = Vector(P(min(uc, lim(tc)), tc))
            if min(ra, rc) < 0.12 or (c1 - a1).length < 0.2:
                continue
            b.quad(S.KAWARA, [a0, c0, c1, a1], out=top_n)
            b.quad(S.DARK, [a0 + down, c0 + down, c1 + down, a1 + down], out=-top_n)
            inward = (a1 + c1) / 2 - (a0 + c0) / 2
            inward.y = 0
            b.quad(S.KAWARA, [a1, c1, c1 + down, a1 + down], out=inward)
            side = (c0 - a0).normalized()
            b.quad(S.DARK, [a0, a1, a1 + down, a0 + down], out=-side)
            b.quad(S.DARK, [c0, c1, c1 + down, c0 + down], out=side)
            with b.details():   # telha solta perto da ponta
                if rng.random() < 0.6:
                    p = a1.lerp(c1, rng.uniform(0.2, 0.8)) - inward.normalized() * rng.uniform(0.1, 0.4)
                    tile_shard(b, rng, p.x, p.y, p.z, 1.1, tilt=0.35)


def hole_dressing(b, rng):
    """Os dentes da borda e três abas do telhado penduradas para dentro do buraco."""
    teeth(b, rng)
    yt = roof_y(CUT)
    # Abas penduradas: pedaços das águas que dobraram na borda e caíram para dentro
    for (ax, az), (cx, cz), inward, ang, length in FLAPS:
        inward = Vector(inward)
        a, c = Vector((ax, yt - 0.02, az)), Vector((cx, yt - 0.02, cz))
        d = (inward * math.cos(math.radians(ang)) - UP * math.sin(math.radians(ang))) * length
        a2, c2 = a + d + UP * rng.uniform(-0.15, 0.1), c + d + UP * rng.uniform(-0.15, 0.1)
        top_n = (c - a).cross(d)
        if top_n.dot(inward + UP) < 0:
            top_n = -top_n
        th = top_n.normalized() * TH
        b.quad(S.KAWARA, [a, c, c2, a2], out=top_n)
        b.quad(S.DARK, [a - th, c - th, c2 - th, a2 - th], out=-top_n)
        b.quad(S.KAWARA, [a2, c2, c2 - th, a2 - th], out=d)
        for p, q, out in ((a, a2, a - c), (c, c2, c - a)):
            b.quad(S.KAWARA, [p, q, q - th, p - th], out=out)
        with b.details():   # caibros saindo do pé da aba e telhas despencando
            for f in (0.2, 0.55, 0.85):
                p = a2.lerp(c2, f) - th * 1.2
                beam_between(b, S.DARK, p - d.normalized() * 0.4, p + d.normalized() * rng.uniform(0.2, 0.6), 0.11, 0.13,
                             faces='bse')


# =================== pilares e vigas ===================
def column(b, rng, x, z, broken):
    top = RING_BOTTOM - CAP_H if broken is None else broken
    shaft = top if broken is None else top - 0.2
    # fuste cortado na maré (a cor de vértice decide pela face inteira)
    prof = [(COL_R, 0.0)] + [(COL_R, y) for y in (TIDE, SALT) if y < shaft - 0.05]
    prof.append((COL_R * (0.96 if broken is None else 0.99), shaft))
    AD.lathe(b, S.DARK, x, z, prof, n=12, sharp=tuple(range(1, len(prof) - 1)))
    with b.details():
        AD.stone_base(b, x, z, 0.0, 0.22, COL_R * 1.75, COL_R * 1.25, n=10)
        # anel de bronze no pé
        AD.lathe(b, S.BRONZE, x, z, [(COL_R * 1.04, 0.24), (COL_R * 1.06, 0.34), (COL_R * 1.02, 0.38)], n=12, caps='Y')
    if broken is None:
        # bloco (daito) no topo, debaixo da viga de anel
        AD.block(b, S.DARK, (x, RING_BOTTOM, z), 0.36, 0.36, CAP_H, taper_h=CAP_H * 0.5, taper=0.75)
    else:
        # topo lascado: leque de pontas irregulares e farpas
        k = 12
        rim = []
        for j in range(k):
            a = 2 * math.pi * (j + 0.5) / k
            jag = rng.uniform(-0.18, 0.12) if broken > 2 else rng.uniform(-0.05, 0.04)
            rim.append(Vector((x + COL_R * 0.99 * math.sin(a), top + jag, z + COL_R * 0.99 * math.cos(a))))
        c = Vector((x, top - (0.08 if broken > 2 else 0.0), z))
        for j in range(k):
            p, q = rim[j], rim[(j + 1) % k]
            b.quad(S.WOOD, [p, q, c], out=UP)
            # parede entre o topo do fuste e a borda lascada
            b.quad(S.DARK, [Vector((p.x, shaft, p.z)), Vector((q.x, shaft, q.z)), q, p],
                   out=Vector((p.x + q.x - 2 * x, 0, p.z + q.z - 2 * z)))
        if broken > 2:
            with b.details():
                for j in range(4):
                    a = rng.uniform(0, 2 * math.pi)
                    base = Vector((x + COL_R * 0.7 * math.sin(a), top - 0.05, z + COL_R * 0.7 * math.cos(a)))
                    tip = base + Vector((rng.uniform(-0.05, 0.05), rng.uniform(0.25, 0.5), rng.uniform(-0.05, 0.05)))
                    beam_between(b, S.WOOD, base, tip, 0.06, 0.04, faces='tbse')
    b.col_box((x - COL_R - 0.02, 0.0, z - COL_R - 0.02), (x + COL_R + 0.02, top, z + COL_R + 0.02))


def ring_beam(b, rng):
    """
    Viga de anel em volta do buraco, sobre os pilares: o fundo e o leste inteiros, a frente quebrada
    no meio (a metade da esquerda pende até o pilar quebrado) e a do oeste pende do pilar do fundo.
    """
    y = (RING_TOP + RING_BOTTOM) / 2
    w = 0.34
    # fundo e leste, inteiros (caixas sem a face de cima)
    b.box(S.DARK, (-RING_X - 0.2, RING_BOTTOM, -RING_Z - w / 2), (RING_X + 0.2, RING_TOP, -RING_Z + w / 2), along='x',
          faces='xXyYzZ')
    b.box(S.DARK, (RING_X - w / 2, RING_BOTTOM, -RING_Z - 0.2), (RING_X + w / 2, RING_TOP, RING_Z + 0.2), along='z',
          faces='xXyYzZ')
    # frente: do pilar da direita até o meio, ponta lascada
    brk = -0.6
    b.box(S.DARK, (brk, RING_BOTTOM, RING_Z - w / 2), (RING_X + 0.2, RING_TOP, RING_Z + w / 2), along='x', faces='xXyYzZ')
    # metade caída: pendurada da ponta quebrada até o topo do pilar quebrado
    a = Vector((brk - 0.1, RING_BOTTOM + 0.05, RING_Z))
    c = Vector((-RING_X + 0.15, 2.6 + 0.15, RING_Z + 0.1))
    beam_between(b, S.DARK, a, c, w, RING_H, faces='tbse')
    # oeste: pende do pilar do fundo, quebrado no meio do vão
    a = Vector((-RING_X, RING_BOTTOM + 0.1, -RING_Z + 0.25))
    c = Vector((-RING_X - 0.25, 4.6, -0.2))
    beam_between(b, S.DARK, a, c, w, RING_H, faces='tbse')
    with b.details():   # farpas nas pontas quebradas
        for p in (Vector((brk, y, RING_Z)), c):
            for _ in range(3):
                tip = p + Vector((rng.uniform(-0.3, 0.1), rng.uniform(-0.15, 0.15), rng.uniform(-0.1, 0.1)))
                beam_between(b, S.WOOD, p, tip, 0.05, 0.05, faces='tbs')


def tie_beams(b):
    """Vigas de amarração dos pilares inteiros até as paredes; a do pilar quebrado pende da parede oeste."""
    y0, y1 = TIE
    w = 0.26
    for x, z, broken in COLUMNS:
        if broken is not None:
            continue
        sx, sz = math.copysign(1, x), math.copysign(1, z)
        b.box(S.DARK, (min(x, sx * XI), y0, z - w / 2), (max(x, sx * XI), y1, z + w / 2), along='x', faces='yzZ')
        b.box(S.DARK, (x - w / 2, y0, min(z, sz * ZI)), (x + w / 2, y1, max(z, sz * ZI)), along='z', faces='yxX')
    a = Vector((-XI, (y0 + y1) / 2, RING_Z))
    c = Vector((-9.4, 3.3, RING_Z + 0.3))
    beam_between(b, S.DARK, a, c, w, y1 - y0, faces='tbse')


# =================== estrado ===================
def dais(b, rng):
    x0, x1, z0, z1, top = DAIS
    # Corpo de granito: frente acima do primeiro degrau, lados
    b.quad(S.GRANITE, [(x0, top - STEP_RISE, z1), (x1, top - STEP_RISE, z1), (x1, top - 0.08, z1), (x0, top - 0.08, z1)],
           out=(0, 0, 1))
    for x, sx in ((x0, -1), (x1, 1)):
        vface(b, S.GRANITE, lambda u, y, x=x: Vector((x, y, u)), z0, z1, 0.0, top - 0.08, (sx, 0, 0))
    # Tampo de tábuas com moldura de madeira escura (kamachi) em volta
    k = 0.18
    b.quad(S.WOOD, [(x0 + k, top, z0), (x1 - k, top, z0), (x1 - k, top, z1 - k), (x0 + k, top, z1 - k)], out=UP)
    b.box(S.DARK, (x0 - 0.04, top - 0.08, z1 - k), (x1 + 0.04, top + 0.02, z1 + 0.04), along='x', faces='xXyYZ')
    for xa, xc in ((x0 - 0.04, x0 + k), (x1 - k, x1 + 0.04)):
        b.box(S.DARK, (xa, top - 0.08, z0), (xc, top + 0.02, z1 - k), along='z', faces='xXY')
    # Escada da largura inteira (a colisão vem abaixo, junto com o estrado)
    b.steps((0.0, top, z1), '+z', x1 - x0, bottom_y=0.0, rise=STEP_RISE, run=STEP_RUN, mat=S.GRANITE, col=False)
    b.col_extrude([(z0, 0.0), (z0, top), (z1, top), (DAIS_FOOT, 0.0)], x0, x1)
    # Base de lótus quebrada (de onde a estátua sumiu) e o halo de bronze rachado na parede
    zc = z0 + 0.95
    AD.lathe(b, S.GRANITE, 0.0, zc, [(0.95, top), (1.0, top + 0.08), (0.82, top + 0.14), (0.7, top + 0.26), (0.0, top + 0.27)],
             n=12, sharp=(1, 2), caps='')
    with b.details():
        # pétalas: placas inclinadas em volta da base
        for j in range(12):
            a = 2 * math.pi * (j + 0.5) / 12
            d = Vector((math.sin(a), 0, math.cos(a)))
            if j in (3, 4, 9):
                continue   # pétalas quebradas
            p = Vector((0, top + 0.2, zc)) + d * 0.8
            U = UP.cross(d).normalized()
            V = (UP * 0.7 + d * 0.5).normalized()
            AD.extrude(b, S.GRANITE, [(-0.2, -0.12), (0.2, -0.12), (0.14, 0.08), (0.0, 0.2), (-0.14, 0.08)], p, U, V, 0.05)
    # Halo (funagata kōhai): folha em ponta de 2,7 x 3,5 m, com a borda em chamas; um pedaço do alto à
    # direita rachou e caiu no estrado
    hz_ = z0 + 0.06

    def half_w(v):
        f = v / 3.5
        return 1.35 * math.sin(math.pi * (0.2 + 0.8 * f)) ** 0.75 * (1 - 0.25 * f) + 0.05 * math.sin(v * 7.0)

    vs = [0.0, 0.45, 0.95, 1.5, 2.0, 2.5, 2.95, 3.25]
    left = [(-max(0.05, half_w(v)), v) for v in vs]
    right = [(max(0.05, half_w(v)), v) for v in vs if v < 1.9]
    crack_line = [(0.12, 3.15), (0.32, 2.85), (0.2, 2.55), (0.55, 2.3), (0.72, 2.05)]
    pts = right + list(reversed(crack_line)) + [(0.0, 3.5)] + list(reversed(left))
    pts = [(0.95, 0.0)] + [(u, v) for u, v in right[1:]] + list(reversed(crack_line)) + [(0.0, 3.5)] + \
        [(u, v) for u, v in reversed(left[1:])] + [(-0.95, 0.0)]
    AD.extrude(b, S.BRONZE, pts, (0.0, top + 0.28, hz_), (1, 0, 0), (0, 1, 0), 0.08)
    with b.details():
        # o pedaço caído, deitado no estrado
        AD.extrude(b, S.BRONZE, [(0.0, 0.0), (0.62, 0.1), (0.5, 0.55), (0.12, 0.62)], (2.2, top + 0.05, z0 + 1.1),
                   (math.cos(0.5), 0, math.sin(0.5)), (math.sin(0.5), 0, -math.cos(0.5)), 0.08)
        # disco do meio (zukō), o anel em relevo e os raios gravados
        cy = top + 0.28 + 1.6
        AD.extrude(b, S.BRONZE, [(0.46 * math.cos(2 * math.pi * j / 12), 0.46 * math.sin(2 * math.pi * j / 12))
                                 for j in range(12)], (0.0, cy, hz_ + 0.08), (1, 0, 0), (0, 1, 0), 0.06)
        zf = hz_ + 0.04 + 0.006
        for j in range(16):
            a = 2 * math.pi * (j + 0.5) / 16
            d = Vector((math.cos(a), math.sin(a), 0))
            t = Vector((-d.y, d.x, 0))
            r0, r1 = 0.55, 1.0 if d.y > -0.3 else 0.8
            if d.x > 0.3 and d.y > 0.2:
                r1 = 0.7   # a parte que caiu
            p0, p1 = Vector((0, cy, zf)) + d * r0, Vector((0, cy, zf)) + d * r1
            b.quad(S.BASALT, [p0 - t * 0.02, p1 - t * 0.012, p1 + t * 0.012, p0 + t * 0.02], out=(0, 0, 1))
        for j in range(24):   # anel gravado em volta do disco
            a0, a1 = 2 * math.pi * j / 24, 2 * math.pi * (j + 1) / 24
            pts = [Vector((r * math.cos(a), cy + r * math.sin(a), zf)) for r, a in ((0.5, a0), (0.5, a1), (0.53, a1), (0.53, a0))]
            b.quad(S.BASALT, pts, out=(0, 0, 1))


# =================== nichos ===================
def niche_spec():
    """Para cada nicho: centro da boca na face de dentro, normal para dentro do salão, eixo ao longo."""
    out = []
    for name, side, u in NICHES:
        if side == 'w':
            c, n, a = Vector((-XI, 0, u)), Vector((1, 0, 0)), Vector((0, 0, 1))
        elif side == 'e':
            c, n, a = Vector((XI, 0, u)), Vector((-1, 0, 0)), Vector((0, 0, 1))
        else:
            c, n, a = Vector((u, 0, -ZI)), Vector((0, 0, 1)), Vector((1, 0, 0))
        out.append((name, c, n, a))
    return out


def niche_dressing(b, rng):
    """Moldura dos nichos: ombreiras salientes, alpendre de telha sobre consolos e meio-fio no chão."""
    hw = NICHE_W / 2
    for name, c, n, a in niche_spec():
        # ombreiras (saem 0,14 da parede) até a viga de cima
        for sa in (-1, 1):
            p = c + a * (sa * (hw + 0.1))
            obox(b, S.DARK, p + n * 0.07 + UP * (HEAD[1] / 2), (a, UP, n), (0.11, HEAD[1] / 2, 0.07), faces='xXYZ')
        # alpendre: telhadinho de telha de 0,9 m sobre a viga de cima
        y0, y1, depth = HEAD[1] + 0.55, HEAD[1] + 0.12, 0.95
        L = hw + 0.5
        p0, p1 = c - a * L + UP * y0, c + a * L + UP * y0
        q0, q1 = p0 + n * depth + UP * (y1 - y0), p1 + n * depth + UP * (y1 - y0)
        b.quad(S.KAWARA, [p0, p1, q1, q0], out=UP + n * 0.5)
        th = UP * 0.12
        b.quad(S.DARK, [p0 - th, p1 - th, q1 - th, q0 - th], out=-UP)
        b.quad(S.DARK, [q0 - th, q1 - th, q1, q0], out=n)
        for p, q, out in ((p0, q0, -a), (p1, q1, a)):
            b.quad(S.DARK, [p - th, q - th, q, p], out=out)
        with b.details():
            for sa in (-1, 1):   # consolos
                p = c + a * (sa * (hw + 0.1)) + UP * (HEAD[1] - 0.3)
                AD.extrude(b, S.DARK, [(0.0, 0.0), (0.0, 0.42), (0.62, 0.42), (0.62, 0.3), (0.2, 0.06)], p, n, UP, 0.12)
            # meio-fio de granito no chão, na boca do nicho
            k0, k1 = c - a * (hw + 0.2), c + a * (hw + 0.2)
            obox(b, S.GRANITE, (k0 + k1) / 2 + n * 0.16 + UP * 0.03, (a, UP, n), (hw + 0.2, 0.03, 0.16), faces='xXYZ')
            # telhas soltas no alpendre e uma faltando (fresta escura)
            for _ in range(3):
                f = rng.uniform(-0.8, 0.8)
                p = c + a * (f * L) + n * rng.uniform(0.2, 0.7)
                yy = y0 + (y1 - y0) * ((p - c).dot(n) / depth) + 0.02
                tile_shard(b, rng, p.x, yy, p.z, 0.9, tilt=0.15)


def niche_report():
    """(nome, x, z, yaw) da origem do sunken-bell e (x, z) de onde a Nagi fica para tocar."""
    out = []
    for name, c, n, _a in niche_spec():
        bell = c + n * NICHE_STAND
        nagi = bell + n * NAGI_STAND
        yaw = math.atan2(n.x, n.z)
        out.append((name, bell.x, bell.z, yaw, nagi.x, nagi.z))
    return out


# =================== entrada e passagem ===================
def entrance(b, rng):
    """Soleira, a placa rachada sobre a entrada e a folha da porta caída no chão por dentro."""
    b.box(S.DARK, (-ENTRY_HW, 0.0, ZI), (ENTRY_HW, 0.12, ZO), along='x', faces='yYzZ')
    # Placa (gaku): tábua com moldura, torta (perdeu um prego)
    U, V, W = rot_axes(roll=math.radians(-6))
    c = Vector((0.0, 5.1, ZO + 0.16))
    obox(b, S.DARK, c, (U, V, W), (1.05, 0.5, 0.05), faces='xXyYZ')
    obox(b, S.WOOD, c + W * 0.06, (U, V, W), (0.88, 0.37, 0.012), faces='Z')
    with b.details():
        for j in range(3):   # caracteres em relevo (escuros, gastos)
            p = c + W * 0.075 + U * (0.5 - 0.5 * j)
            for k in range(3):
                q = p + V * (0.2 - 0.18 * k) + U * rng.uniform(-0.05, 0.05)
                obox(b, S.BASALT, q, (U, V, W), (rng.uniform(0.07, 0.14), 0.025, 0.01), faces='Z')
        crack(b, rng, lambda u, y: c + W * 0.07 + U * u + V * (y - c.y), W, 0.3, c.y + 0.35, c.y - 0.3)
    # Folha da porta (treliça) caída no chão, por dentro, à esquerda
    U, V, W = rot_axes(yaw=0.25, roll=0.04)
    p = Vector((-4.6, 0.1, 7.6))
    obox(b, S.DARK, p, (U, V, W), (0.95, 0.05, 1.6), faces='xXYzZ')
    b.quad(S.PANELS, [p + V * 0.052 + U * su + W * sw for su, sw in ((-0.85, -1.5), (0.85, -1.5), (0.85, 1.5), (-0.85, 1.5))],
           uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], rect=S.PANEL['lattice'], out=V)


def passage_frame(b, rng):
    """Moldura da passagem leste: ombreiras e a verga rachada (cedeu um pouco no meio)."""
    z0, z1 = PASS_Z
    for z, sz in ((z0, -1), (z1, 1)):
        za, zc = sorted((z, z + sz * 0.24))
        b.box(S.DARK, (XI - 0.1, 0.0, za), (XO + 0.1, PASS_H, zc), along='y', faces='xXzZ')
    zm = (z0 + z1) / 2
    for za, zc, dy in ((z0 - 0.3, zm, 0.0), (zm, z1 + 0.3, -0.05)):
        b.box(S.DARK, (XI - 0.1, PASS_H + dy, za), (XO + 0.1, PASS_H + 0.32 + dy, zc), along='z', faces='xXyY')


RUBBLE_BOX = (11.0, 14.6, 3.7, 7.3, 2.8)   # x0, x1, z0, z1, topo: o que o nó ocupa (para o colisor do código)


def rubble(b, rng):
    """
    Escombros que tapam a passagem leste (nó `temple-hall_rubble`): blocos de pedra empilhados no
    vão, um monte baixo de lodo e entulho por baixo, vigas atravessadas e telhas. Ocupa RUBBLE_BOX.
    """
    cx, cz = (XI + XO) / 2, (PASS_Z[0] + PASS_Z[1]) / 2
    with b.node('rubble'):
        # monte baixo de lodo e entulho, irregular (anéis com ruído)
        rings_ = [(1.0, 0.0), (0.7, 0.75), (0.35, 1.3), (0.0, 1.45)]
        n = 9
        P, UV = [], []
        for r, y in rings_:
            row = []
            for j in range(n):
                a = 2 * math.pi * j / n
                k = 0.75 + 0.5 * fbm(Vector((math.cos(a) * 2, y, math.sin(a) * 2)), 0.9)
                row.append(Vector((cx + 1.7 * r * k * math.cos(a), max(0.0, y + 0.25 * (k - 1)) if r < 1 else 0.0,
                                   cz + 1.6 * r * k * math.sin(a))))
            P.append(row)
            UV.append([(j / n * 3.0, y / 2) for j in range(n + 1)])
        AD.grid(b, S.EARTH, P, UV, smooth=False, closed=True, inside=(cx, 0.5, cz))
        # blocos de pedra empilhados, em camadas que estreitam para cima
        layers = [(0.0, 5, 1.5), (0.55, 4, 1.25), (1.1, 4, 1.05), (1.65, 3, 0.85), (2.15, 2, 0.6)]
        for y0, count, spread in layers:
            for j in range(count):
                z = cz + (j - (count - 1) / 2) * (2 * spread / max(1, count - 1)) * 0.95 + rng.uniform(-0.12, 0.12)
                x = cx + rng.uniform(-0.55, 0.55) * spread
                hu, hv, hw = rng.uniform(0.28, 0.45), rng.uniform(0.24, 0.32), rng.uniform(0.25, 0.4)
                U, V, W = rot_axes(yaw=rng.uniform(-0.5, 0.5), pitch=rng.uniform(-0.18, 0.18), roll=rng.uniform(-0.18, 0.18))
                drop = abs(U.y) * hu + abs(V.y) * hv + abs(W.y) * hw
                obox(b, rng.choice((S.GRANITE, S.GRANITE, S.STONE)), (x, y0 + drop + 0.01, z), (U, V, W), (hu, hv, hw),
                     faces='xXYzZ')
        # vigas atravessadas e tábuas
        beam_between(b, S.DARK, (XI - 1.3, 0.2, PASS_Z[0] - 0.3), (XO + 0.9, 2.5, PASS_Z[1] - 0.5), 0.26, 0.3, faces='tbse')
        beam_between(b, S.DARK, (XI - 0.8, 2.3, PASS_Z[1] + 0.25), (XO + 1.2, 0.35, PASS_Z[0] + 0.4), 0.22, 0.24, faces='tbse')
        for _ in range(3):
            U, V, W = rot_axes(yaw=rng.uniform(-0.6, 0.6), pitch=rng.uniform(-0.5, 0.5), roll=rng.uniform(-0.4, 0.4))
            obox(b, S.WOOD, (cx + rng.uniform(-1.0, 0.3), rng.uniform(0.5, 1.4), cz + rng.uniform(-0.8, 0.8)), (U, V, W),
                 (0.13, 0.02, rng.uniform(0.7, 1.0)), faces='xXyYzZ')
        # pedras e telhas soltas em volta do pé
        for _ in range(8):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(1.0, 1.4)
            rock(b, rng, cx + 1.7 * r * math.cos(a), cz + 1.5 * r * math.sin(a), 0.0, size=rng.uniform(0.9, 1.8),
                 mat=S.GRANITE)
        for _ in range(8):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0.9, 1.5)
            tile_shard(b, rng, cx + 1.7 * r * math.cos(a), FLOOR_Y, cz + 1.5 * r * math.sin(a), 1.2, tilt=0.4)


# =================== piso e selo ===================
def floor(b, rng):
    """
    Lajes de granito (quads finos a FLOOR_Y) em células de 2 m com junta de 5 cm (aparece o terreno),
    falhas onde a laje sumiu e algumas levantadas de um canto.
    """
    xs = [-XI] + list(range(-12, 13, 2)) + [XI]
    zs = [-ZI] + list(range(-8, 9, 2)) + [ZI]
    x0d, x1d, z0d, z1d, _top = DAIS
    for xa, xc in zip(xs, xs[1:]):
        for za, zc in zip(zs, zs[1:]):
            if xc - xa < 1e-3 or zc - za < 1e-3:
                continue
            mx, mz = (xa + xc) / 2, (za + zc) / 2
            if abs(mx) < SLAB_HALF and abs(mz) < SLAB_HALF:
                continue                              # a laje do selo
            if x0d <= mx <= x1d and mz < DAIS_FOOT:
                continue                              # debaixo do estrado e da escada
            r = rng.random()
            if r < 0.14:
                continue                              # laje que sumiu: aparece o lodo do terreno
            ys = [FLOOR_Y] * 4
            if r > 0.9:                               # laje levantada de um canto
                ys[rng.randrange(4)] += rng.uniform(0.05, 0.12)
            j = 0.025
            pts = [(xa + j, ys[0], za + j), (xc - j, ys[1], za + j), (xc - j, ys[2], zc - j), (xa + j, ys[3], zc - j)]
            b.quad(S.GRANITE, pts, out=UP)
    # Laje de granito do selo (4 x 4 m), com a beirada
    h = SLAB_HALF
    b.box(S.GRANITE, (-h, 0.0, -h), (h, SEAL_Y, h), along='x', faces='xXzZY')


def seal(b, rng):
    """Selo de bronze de 3 m no centro (nó `temple-hall_seal`): borda, anel da inscrição e lótus."""
    y0 = SEAL_Y
    with b.node('seal'):
        AD.lathe(b, S.BRONZE, 0.0, 0.0, [(SEAL_R, y0), (SEAL_R, y0 + 0.035), (SEAL_R - 0.05, y0 + 0.05)], n=32, sharp=(1,),
                 caps='Y', turn=0.0)
        top = y0 + 0.05
        lift = 0.004

        def ring_strip(r0, r1, mat, n=32, y=top + lift):
            for j in range(n):
                a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
                pts = [(r0 * math.sin(a0), y, r0 * math.cos(a0)), (r0 * math.sin(a1), y, r0 * math.cos(a1)),
                       (r1 * math.sin(a1), y, r1 * math.cos(a1)), (r1 * math.sin(a0), y, r1 * math.cos(a0))]
                b.quad(mat, pts, out=UP)

        # sulcos escuros que fecham o anel da inscrição
        ring_strip(1.2, 1.24, S.BASALT)
        ring_strip(0.8, 0.84, S.BASALT, n=24)
        # inscrição: 16 caracteres de três traços em relevo entre os sulcos
        for j in range(16):
            a = 2 * math.pi * j / 16
            d, t = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
            cpos = d * 1.02 + UP * (top + lift * 2)
            for _ in range(3):
                vertical = rng.random() < 0.5
                ln = rng.uniform(0.06, 0.13)
                off = d * rng.uniform(-0.08, 0.08) + t * rng.uniform(-0.07, 0.07)
                ax_ = d if vertical else t
                ox_ = t if vertical else d
                p = cpos + off
                b.quad(S.BASALT, [p - ax_ * ln - ox_ * 0.012, p + ax_ * ln - ox_ * 0.012, p + ax_ * ln + ox_ * 0.012,
                                  p - ax_ * ln + ox_ * 0.012], out=UP)
        # lótus de oito pétalas no meio (placas em relevo) e o botão
        for j in range(8):
            a = 2 * math.pi * j / 8
            d, t = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
            yy = top + 0.012
            pts = [d * 0.18, d * 0.42 + t * 0.14, d * 0.68, d * 0.42 - t * 0.14]
            b.quad(S.BRONZE, [p + UP * yy for p in pts], out=UP)
            for p, q in zip(pts, pts[1:] + pts[:1]):
                mid = (p + q) / 2
                b.quad(S.BRONZE, [p + UP * top, q + UP * top, q + UP * yy, p + UP * yy], out=mid - d * 0.42)
        AD.lathe(b, S.BRONZE, 0.0, 0.0, [(0.17, top), (0.15, top + 0.05), (0.08, top + 0.08), (0.0, top + 0.085)], n=10)
        # rachadura atravessando o selo (prenúncio da fase 3)
        pts = [Vector((-1.1, 0, 0.5))]
        while pts[-1].x < 1.1:
            pts.append(pts[-1] + Vector((rng.uniform(0.18, 0.32), 0, rng.uniform(-0.12, 0.1))))
        for p, q in zip(pts, pts[1:]):
            if p.length < 0.2 or q.length < 0.2:
                continue
            d = (q - p).normalized()
            s = Vector((-d.z, 0, d.x)) * 0.018
            yy = top + lift * 3
            b.quad(S.BASALT, [p - s + UP * yy, q - s + UP * yy, q + s + UP * yy, p + s + UP * yy], out=UP)


# =================== o canto do telhado caído ===================
def fallen_roof(b, rng):
    """
    Um pedaço das águas caiu no canto do fundo à esquerda e ficou escorado na parede oeste: rampa
    de telhas (a colisão é a rampa, ~30 graus) com a ponta de baixo esmigalhada, caibros e entulho.
    """
    za, zc = HEAP_Z
    xt, xb = -XI, -XI + HEAP_LEN
    yt = HEAP_TOP_Y
    lift = 0.06
    b.col_ramp((xt, yt, (za + zc) / 2), '+x', zc - za, HEAP_LEN)
    # tampo de telhas, meio empenado (quatro faixas)
    n = 4
    rows = []
    for i in range(n + 1):
        z = za + (zc - za) * i / n
        sag = 0.0 if i in (0, n) else rng.uniform(-0.05, 0.08)
        rows.append((Vector((xt + 0.05, yt + lift + sag * 0.5, z)), Vector((xb, max(0.025, lift * 0.5 + sag), z))))
    for (a0, b0), (a1, b1) in zip(rows, rows[1:]):
        b.quad(S.KAWARA, [a0, b0, b1, a1], out=(0.5, 1, 0))
    # espessura na ponta de baixo e no lado da frente (z = zc); embaixo dele, o entulho
    th = TH
    a, c = rows[-1]
    a_lo = a - UP * th
    c_lo = a_lo + (c - a) * 0.9
    c_lo.y = max(c_lo.y, 0.004)
    b.quad(S.DARK, [a, c, c_lo], out=(0, 0, 1))
    b.quad(S.STONE, [Vector((xt, 0.0, zc)), Vector((c_lo.x, 0.0, zc)), c_lo, a_lo], out=(0, 0, 1))
    with b.details():
        # caibros saindo da ponta de baixo e da beirada
        for i in range(5):
            z = za + 0.4 + (zc - za - 0.8) * i / 4
            p = Vector((xb - 0.1, 0.1, z))
            beam_between(b, S.DARK, p, p + Vector((rng.uniform(0.3, 0.8), rng.uniform(0.0, 0.08), rng.uniform(-0.2, 0.2))),
                         0.12, 0.14, faces='tsse')
        # telhas soltas por cima e pedras no pé
        for _ in range(14):
            f = rng.random()
            x = xt + 0.3 + (HEAP_LEN - 0.4) * f
            y = yt * (1 - (x - xt) / HEAP_LEN) + lift + 0.03
            tile_shard(b, rng, x, y, rng.uniform(za + 0.2, zc - 0.2), 1.1, tilt=0.3)
        for _ in range(9):
            rock(b, rng, xb + rng.uniform(0.0, 1.0), rng.uniform(za + 0.2, zc + 0.6), FLOOR_Y, size=rng.uniform(0.8, 1.6))
        for _ in range(8):
            tile_shard(b, rng, xb + rng.uniform(0.2, 1.8), FLOOR_Y, rng.uniform(za, zc + 1.0), 1.0, tilt=0.15)
    # pedaço do pilar do oeste, que caiu: deitado debaixo da rampa, a ponta saindo pelo lado
    r = COL_R * 0.9
    AD.rope(b, S.DARK, [Vector((xt + 0.9, r + 0.01, zc - 1.2)), Vector((xt + 1.0, r + 0.01, zc + 0.8))], r, n=10, caps=True)


# =================== desgaste e vida da maré ===================
def inner_faces():
    """As faces de dentro das paredes como (P(u, y), u0, u1, normal, buracos em u)."""
    nw = NICHE_W / 2
    out = []
    out.append((lambda u, y: Vector((u, y, -ZI)), -XI, XI, Vector((0, 0, 1)), [(9.0 - nw, 9.0 + nw), (-5.2, 5.2)]))
    out.append((lambda u, y: Vector((u, y, ZI)), -XI, XI, Vector((0, 0, -1)), [(-ENTRY_HW, ENTRY_HW)]))
    out.append((lambda u, y: Vector((-XI, y, u)), -ZI, ZI, Vector((1, 0, 0)), [(-1.5 - nw, -1.5 + nw), (HEAP_Z[0], HEAP_Z[1])]))
    out.append((lambda u, y: Vector((XI, y, u)), -ZI, ZI, Vector((-1, 0, 0)), [(-1.5 - nw, -1.5 + nw), (PASS_Z[0] - 1.0, PASS_Z[1] + 1.0)]))
    return out


def outer_faces():
    out = []
    out.append((lambda u, y: Vector((u, y, ZO)), -XO, XO, Vector((0, 0, 1)), [(-ENTRY_HW, ENTRY_HW)]))
    out.append((lambda u, y: Vector((u, y, -ZO)), -XO, XO, Vector((0, 0, -1)), []))
    out.append((lambda u, y: Vector((-XO, y, u)), -ZO, ZO, Vector((-1, 0, 0)), []))
    out.append((lambda u, y: Vector((XO, y, u)), -ZO, ZO, Vector((1, 0, 0)), [(PASS_Z[0] - 0.3, PASS_Z[1] + 0.3)]))
    return out


def free_spans(u0, u1, holes, margin=0.3):
    spans, u = [], u0
    for a, c in sorted(holes):
        if a - margin > u:
            spans.append((u, a - margin))
        u = max(u, c + margin)
    if u < u1:
        spans.append((u, u1))
    return [(a, c) for a, c in spans if c - a > 0.4]


def salt_line(b, rng, P, n, u0, u1, step=0.9, off=0.0):
    """A marca da maré: fita clara de sal logo acima de TIDE, de borda de cima irregular."""
    n = Vector(n)
    k = max(1, int((u1 - u0) / step))
    us = [u0 + (u1 - u0) * i / k for i in range(k + 1)]
    tops = [TIDE + rng.uniform(0.04, 0.1) for _ in us]
    for i in range(k):
        a, c = us[i], us[i + 1]
        b.quad(S.PLASTER, [P(a, TIDE - 0.015) + n * (0.006 + off), P(c, TIDE - 0.015) + n * (0.006 + off),
                           P(c, tops[i + 1]) + n * (0.006 + off), P(a, tops[i]) + n * (0.006 + off)], out=n)


def weathering(b, rng):
    """Rachaduras, a marca de sal, cracas, algas, lodo e musgo."""
    with b.details():
        # Por dentro: a linha de sal nas tábuas, cracas no embasamento, algas da linha para baixo
        for P, u0, u1, n, holes in inner_faces():
            for a, c in free_spans(u0, u1, holes, margin=0.05):
                salt_line(b, rng, P, n, a, c)
            for a, c in free_spans(u0, u1, holes):
                L = c - a
                barnacles(b, rng, lambda u, y, P=P, n=n: P(u, y) + n * STONE_OUT, n, a, c, 0.05, STONE_TOP - 0.05,
                          int(L * 0.75), bias=1.5)
                for _ in range(int(L * 0.7)):
                    weed(b, rng, P(rng.uniform(a + 0.1, c - 0.1), TIDE - rng.uniform(0.0, 0.25)) + n * 0.01, n,
                         rng.uniform(0.35, 0.8), rng.uniform(0.06, 0.1))
                for _ in range(max(1, int(L / 6))):
                    crack(b, rng, lambda u, y, P=P, n=n: P(u, y) + n * STONE_OUT, n, rng.uniform(a + 0.3, c - 0.3),
                          STONE_TOP - 0.05, 0.15)
        # Por fora: a linha de sal, cracas no pé e algumas rachaduras
        for P, u0, u1, n, holes in outer_faces():
            for a, c in free_spans(u0, u1, holes, margin=0.05):
                salt_line(b, rng, P, n, a, c, step=1.4, off=POST_OUT)
            for a, c in free_spans(u0, u1, holes):
                L = c - a
                barnacles(b, rng, lambda u, y, P=P, n=n: P(u, y) + n * STONE_OUT, n, a, c, 0.25, STONE_TOP - 0.05,
                          int(L * 0.3), bias=1.4)
                for _ in range(max(1, int(L / 7))):
                    crack(b, rng, lambda u, y, P=P, n=n: P(u, y) + n * STONE_OUT, n, rng.uniform(a + 0.3, c - 0.3),
                          STONE_TOP - 0.05, 0.25)
        # Frestas nas tábuas (rachaduras compridas, por dentro)
        for P, u0, u1, n, holes in inner_faces():
            for a, c in free_spans(u0, u1, holes, margin=0.6):
                for _ in range(max(1, int((c - a) / 5))):
                    u = rng.uniform(a + 0.2, c - 0.2)
                    crack(b, rng, P, n, u, rng.uniform(3.4, 4.1), rng.uniform(1.3, 2.0), width=(0.01, 0.02))
        # Pilares: cracas no pé, algas, linha de sal
        for x, z, broken in COLUMNS:
            top = RING_BOTTOM if broken is None else broken
            for j in range(10):
                a = 2 * math.pi * j / 10 + 0.3
                d = Vector((math.sin(a), 0, math.cos(a)))
                if j % 2 == 0:
                    barnacle(b, rng, Vector((x, rng.uniform(0.42, 1.2), z)) + d * COL_R * 1.01, d, rng.uniform(0.02, 0.035))
                if j % 3 == 0 and top > TIDE:
                    weed(b, rng, Vector((x, TIDE - rng.uniform(0.0, 0.2), z)) + d * COL_R, d, rng.uniform(0.4, 0.9))
            if top > SALT:
                k = 12
                for j in range(k):
                    a0, a1 = 2 * math.pi * (j + 0.5) / k, 2 * math.pi * (j + 1.5) / k
                    r = COL_R * 1.012
                    y0, y1 = TIDE - 0.02, TIDE + rng.uniform(0.04, 0.09)
                    p0 = Vector((x + r * math.sin(a0), 0, z + r * math.cos(a0)))
                    p1 = Vector((x + r * math.sin(a1), 0, z + r * math.cos(a1)))
                    b.quad(S.PLASTER, [p0 + UP * y0, p1 + UP * y0, p1 + UP * y1, p0 + UP * y1],
                           out=(p0 + p1) / 2 - Vector((x, 0, z)))
        # Estrado e degraus: cracas nos espelhos
        x0, x1, z0, z1, top = DAIS
        for i in range(3):
            zz = z1 + i * STEP_RUN
            yy = top - i * STEP_RISE
            barnacles(b, rng, lambda u, y, zz=zz: Vector((u, y, zz + 0.002)), (0, 0, 1), x0 + 0.2, x1 - 0.2, yy - STEP_RISE + 0.03,
                      yy - 0.03, 6, size=(0.015, 0.03))
        # Lodo e musgo no chão: manchas, mais junto das paredes
        for _ in range(26):
            if rng.random() < 0.6:
                side = rng.randrange(4)
                t = rng.uniform(-1, 1)
                x, z = [(-XI + 0.8, t * ZI), (XI - 0.8, t * ZI), (t * XI, -ZI + 0.8), (t * XI, ZI - 0.8)][side]
                x += rng.uniform(-0.5, 0.5)
                z += rng.uniform(-0.5, 0.5)
            else:
                x, z = rng.uniform(-XI + 1, XI - 1), rng.uniform(-ZI + 1, ZI - 1)
            if abs(x) < SLAB_HALF + 0.3 and abs(z) < SLAB_HALF + 0.3:
                continue
            if DAIS[0] - 0.3 < x < DAIS[1] + 0.3 and z < DAIS_FOOT + 0.2:
                continue
            patch(b, rng, S.EARTH, (x, FLOOR_Y, z), UP, rng.uniform(0.4, 1.1), k=8, lift=0.008)
        # Telhas e pedrinhas espalhadas no chão da arena (caíram do buraco)
        for _ in range(30):
            x, z = rng.uniform(-HOLE_X - 1, HOLE_X + 1), rng.uniform(-HOLE_Z - 1, HOLE_Z + 1.5)
            if abs(x) < SLAB_HALF and abs(z) < SLAB_HALF:
                continue
            tile_shard(b, rng, x, FLOOR_Y, z, 1.0, tilt=0.12)
        for _ in range(10):
            x, z = rng.uniform(-XI + 1, XI - 1), rng.uniform(-ZI + 2, ZI - 1)
            if abs(x) < SLAB_HALF + 0.2 and abs(z) < SLAB_HALF + 0.2:
                continue
            rock(b, rng, x, z, FLOOR_Y, size=rng.uniform(0.6, 1.1))
        # Musgo no alto das paredes por fora (manchas na faixa) e algas no meio-fio de fora
        for P, u0, u1, n, holes in outer_faces():
            for a, c in free_spans(u0, u1, holes):
                for _ in range(int((c - a) / 2.5)):
                    weed(b, rng, P(rng.uniform(a + 0.2, c - 0.2), TIDE - rng.uniform(0.0, 0.15)) + n * (POST_OUT + 0.01), n,
                         rng.uniform(0.3, 0.6))


OFUDA_UV = [(0.3, 0.3), (0.31, 0.3), (0.31, 0.32), (0.3, 0.32)]   # um canto liso do papel, sem as varetas


def ofuda(b, rng):
    """Talismãs de papel (ofuda) colados nos pilares e no fundo, acima da linha d'água: o templo foi selado."""
    with b.details():
        for x, z, broken in COLUMNS:
            if broken is not None and broken < 2.5:
                continue
            for j in range(4):
                a = rng.uniform(0, 2 * math.pi)
                d = Vector((math.sin(a), 0, math.cos(a)))
                t = Vector((d.z, 0, -d.x))
                y = rng.uniform(SALT + 0.1, 2.5)
                c = Vector((x, y, z)) + d * (COL_R + 0.01)
                tilt = rng.uniform(-0.15, 0.15)
                up = (UP + t * tilt).normalized()
                tt = up.cross(d).normalized()
                hw, hh = 0.045, 0.14
                b.quad(S.PAPER, [c - tt * hw - up * hh, c + tt * hw - up * hh, c + tt * hw + up * hh, c - tt * hw + up * hh],
                       uvs=OFUDA_UV, out=d)
        for j in range(8):   # na parede do fundo, dos dois lados do halo
            x = rng.choice((-1, 1)) * rng.uniform(2.0, 4.6)
            c = Vector((x, rng.uniform(SALT + 0.15, 3.4), -ZI + 0.012))
            tilt = rng.uniform(-0.2, 0.2)
            up = Vector((math.sin(tilt), math.cos(tilt), 0))
            tt = Vector((math.cos(tilt), -math.sin(tilt), 0))
            hw, hh = 0.06, 0.18
            b.quad(S.PAPER, [c - tt * hw - up * hh, c + tt * hw - up * hh, c + tt * hw + up * hh, c - tt * hw + up * hh],
                   uvs=OFUDA_UV, out=(0, 0, 1))


def roof_moss(b, rng):
    """Manchas de musgo e lodo e telhas soltas em cima do telhado (vistas de cima, pelo buraco)."""
    with b.details():
        for _ in range(22):
            t = rng.uniform(TW + 0.05, CUT - 0.03)
            sg = rng.choice((1, -1))
            if rng.random() < 0.6:   # frente/fundo
                x = rng.uniform(-hx(t) + 0.5, hx(t) - 0.5)
                p, n = Vector((x, roof_y(t), sg * hz(t))), Vector((0, 1, sg * 0.53))
            else:
                z = rng.uniform(-hz(t) + 0.5, hz(t) - 0.5)
                p, n = Vector((sg * hx(t), roof_y(t), z)), Vector((sg * 0.53, 1, 0))
            patch(b, rng, S.GRANITE, p, n, rng.uniform(0.4, 1.0), k=7, lift=0.03)


def clutter(b, rng):
    """Duas lanternas de papel velhas penduradas nas vigas de amarração perto do estrado e tábuas soltas."""
    with b.details():
        for x in (-RING_X - 1.8, RING_X + 1.8):
            AD.paper_lantern(b, x, TIE[0], -RING_Z, r=0.2, h=0.5, cord=0.9, n=8)
        # tábuas da parede que soltaram: encostadas no canto da frente à direita e caídas no chão
        for j in range(4):
            U, V, W = rot_axes(yaw=rng.uniform(-0.1, 0.1), roll=0.0, pitch=-rng.uniform(0.25, 0.4))
            c = Vector((10.2 + 0.32 * j, 0.03, ZI - 0.05))
            L = rng.uniform(1.6, 2.4)
            obox(b, S.WOOD, c + V * (L / 2) - W * 0.03, (U, V, W), (0.14, L / 2, 0.02), faces='xXYyzZ')
        for j in range(3):
            U, V, W = rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-0.02, 0.02))
            obox(b, S.WOOD, (rng.uniform(8.0, 11.0), 0.075, rng.uniform(6.5, 8.5)), (U, V, W), (0.14, 0.025, rng.uniform(0.8, 1.2)),
                 faces='xXYzZ')


def eave_brackets(b):
    """Consolos simples (bloco e braço) no alto dos pilares da fachada, debaixo do beiral."""
    with b.details():
        for u in (-XO, -9.5, -6.0, -ENTRY_HW, ENTRY_HW, 6.0, 9.5, XO):
            y = under(u, ZO) - 0.02
            b.box(S.DARK, (u - 0.17, y - 0.24, ZO), (u + 0.17, y, ZO + 0.34), along='z', faces='xXyZ')
            b.box(S.DARK, (u - 0.45, y - 0.36, ZO + POST_OUT), (u + 0.45, y - 0.24, ZO + 0.2), along='x', faces='xXyZ')


# =================== montagem ===================
def build():
    rng = random.Random(77)
    b = Building('temple-hall')
    counts = []

    def meshes():
        return list(b.parts.values()) + list(b.detail.values()) + [m for n in b.nodes.values() for m in n.values()]

    def mark(label):
        verts = sum(len(m.verts) for m in meshes())
        low = min((v.y for m in meshes() for v in m.verts), default=0.0)
        counts.append((label, b.triangles, verts, low))

    for wall in niche_walls():
        build_wall(b, rng, wall)
    wall_collision(b)
    exterior_base(b)
    mark('paredes')
    roof(b)
    mark('telhado')
    rafters(b, rng)
    hip_beams(b)
    hole_dressing(b, rng)
    mark('forro e buraco')
    for x, z, broken in COLUMNS:
        column(b, rng, x, z, broken)
    with b.details():
        AD.stone_base(b, FALLEN_BASE[0], FALLEN_BASE[1], 0.0, 0.22, COL_R * 1.75, COL_R * 1.25, n=10)
    AD.column(b, S.DARK, FALLEN_BASE[0], FALLEN_BASE[1], 0.22, 0.3, COL_R, n=12)
    ring_beam(b, rng)
    tie_beams(b)
    eave_brackets(b)
    ofuda(b, rng)
    roof_moss(b, rng)
    clutter(b, rng)
    mark('pilares e vigas')
    dais(b, rng)
    mark('estrado')
    niche_dressing(b, rng)
    mark('nichos')
    entrance(b, rng)
    passage_frame(b, rng)
    mark('entrada e passagem')
    rubble(b, rng)
    mark('escombros (nó)')
    floor(b, rng)
    seal(b, rng)
    mark('piso e selo')
    fallen_roof(b, rng)
    mark('telhado caído')
    weathering(b, rng)
    mark('maré e desgaste')
    prev, prev_v = 0, 0
    for label, total, verts, low in counts:
        print(f'TEMPLE_HALL parte {label}: {total - prev} triangulos, {verts - prev_v} vertices (y min acumulado {low:.2f})')
        prev, prev_v = total, verts
    return b


# =================== prévias extras ===================
def ground_in_preview():
    """Só na prévia (o .glb já saiu): o chão de lodo do terreno, que aparece nas juntas e nas falhas."""
    import bpy
    from lib import preview
    from lib.mesh import to_bl

    setup = preview.setup_scene

    def with_ground(*args, **kw):
        setup(*args, **kw)
        hall = bpy.data.objects['temple-hall']
        verts = [to_bl((x, -0.004, z)) for x, z in ((-16, -14), (-16, 14), (16, 14), (16, -14))]
        mesh = bpy.data.meshes.new('preview-ground')
        mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
        mesh.materials.append(preview.flat_material('preview-ground', (0.025, 0.024, 0.016)))
        obj = bpy.data.objects.new('preview-ground', mesh)
        obj.location = hall.location
        bpy.context.scene.collection.objects.link(obj)

    preview.setup_scene = with_ground


def extra_shots():
    """
    Vistas que finish() não faz: a planta cortada abaixo do telhado e vistas em perspectiva de
    dentro (sem sombra do sol e sem as faces de costas, como o jogo mostra).
    """
    import bpy
    from lib import preview
    from lib.mesh import to_bl

    scene = bpy.context.scene
    cam = scene.camera
    objs = bpy.data.objects
    hall = objs['temple-hall']
    off = Vector((hall.location.x, hall.location.z, -hall.location.y))   # Blender -> jogo
    cols = [o for o in objs if o.name.endswith('_col')]
    fig = objs.get('scale-figure')
    rubble_obj = objs.get('temple-hall_rubble')
    lights = [o for o in objs if o.type == 'LIGHT']
    out = os.path.join(ROOT, 'docs', 'previews')

    def ortho(name, az, el, center, size, cut=None, res=(1100, 860), hide=()):
        cam.data.clip_start = 0.1 if cut is None else 200 - cut
        preview.render_grid(os.path.join(out, f'temple-hall-{name}.png'),
                            [dict(az=az, el=el, center=to_bl(Vector(center) + off), size=size,
                                  hide=list(cols) + list(hide))], cols=1, res=res)
        cam.data.clip_start = 0.1

    def persp(name, eye, target, lens=16, res=(1100, 760), hide=()):
        eye, target = Vector(eye) + off, Vector(target) + off
        cam.data.type = 'PERSP'
        cam.data.lens = lens
        cam.data.clip_start = 0.1
        cam.location = to_bl(eye)
        d = Vector(to_bl(target)) - Vector(to_bl(eye))
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = res
        hidden = list(cols) + list(hide)
        for o in hidden:
            o.hide_render = True
        scene.render.filepath = os.path.join(out, f'temple-hall-{name}.png')
        bpy.ops.render.render(write_still=True)
        for o in hidden:
            o.hide_render = False
        cam.data.type = 'ORTHO'

    # Figura de escala no lugar da Nagi diante do sino oeste
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for light in lights:
            light.data.use_shadow = False
        for mat in bpy.data.materials:
            mat.use_backface_culling = True
        if fig:
            _n, _bx, _bz, _yaw, nx, nz = niche_report()[0]
            fig.location = to_bl(Vector((nx, 0, nz)) + off)
        # planta cortada a 5 m e a colisão vista de cima
        ortho('plan', 0, 89.9, (0, 0, 0), 30.0, cut=5.0)
        visuals = [o for o in objs if o.name.startswith('temple-hall') and not o.name.endswith('_col')]
        preview.render_grid(os.path.join(out, 'temple-hall-plan-col.png'),
                            [dict(az=0, el=89.9, center=to_bl(Vector((0, 0, 0)) + off), size=30.0, hide=visuals)],
                            cols=1, res=(1100, 860))
        persp('arena', (0, 4.2, 9.2), (0, 1.6, -6), lens=14)
        persp('dais', (0, 3.2, 1.5), (0, 1.2, -9.5), lens=18)
        persp('sky', (0, 1.6, 6.5), (0, 9.5, -2), lens=14)
        persp('west', (6, 3.0, -1.5), (-12.5, 2.0, -1.5), lens=16)
        persp('east', (-4, 3.0, 1.0), (12.5, 2.0, 1.5), lens=16)
        persp('back-right', (4, 3.0, 2.0), (9.5, 2.0, -9.5), lens=18)
        persp('corner', (-2, 3.4, 2.0), (-12.5, 1.5, -8.5), lens=18)
        if rubble_obj:
            persp('passage', (7.5, 2.6, 9.0), (13.0, 1.4, 5.5), lens=20)
            persp('passage-open', (7.5, 2.6, 9.0), (13.0, 1.4, 5.5), lens=20, hide=[rubble_obj])
        persp('seal', (0, 3.2, 3.6), (0, 0, 0), lens=24)
        for light in lights:
            light.data.use_shadow = True
        for mat in bpy.data.materials:
            mat.use_backface_culling = False


if __name__ == '__main__':
    hall = build()
    CLOSE = [
        ('front', dict(az=12, el=10, center=(0.0, 4.5, ZO), size=18.0)),
        ('hole', dict(az=30, el=55, center=(0.0, 7.0, 0.0), size=22.0)),
    ]
    ground_in_preview()
    finish(hall, budget=15000, closeups=CLOSE, tint=tint, color_steps=32)
    extra_shots()
    print('TEMPLE_HALL nichos (origem do sunken-bell no espaço da peça; yaw = rotação em y, frente +z girada):')
    for name, bx, bz, yaw, nx, nz in niche_report():
        print(f'TEMPLE_HALL nicho {name}: sino x={bx:.2f} z={bz:.2f} yaw={yaw:.4f} rad ({math.degrees(yaw):.0f} graus); '
              f'Nagi em x={nx:.2f} z={nz:.2f}')
    print(f'TEMPLE_HALL passagem leste: vao livre x {XI}..{XO}, z {PASS_Z[0]}..{PASS_Z[1]} '
          f'(centro x={(XI + XO) / 2:.2f} z={(PASS_Z[0] + PASS_Z[1]) / 2:.2f}), largura {PASS_Z[1] - PASS_Z[0]:.2f}, '
          f'altura {PASS_H}')
    print(f'TEMPLE_HALL buraco do telhado: x ±{HOLE_X} z ±{HOLE_Z}; borda em y={roof_y(CUT):.2f}; '
          f'forro na parede: lados {under(XI, 0):.2f}, frente/fundo {under(0, ZI):.2f}; viga de anel {RING_BOTTOM:.2f}..{RING_TOP:.2f}')
    print(f'TEMPLE_HALL escombros (no rubble): x {RUBBLE_BOX[0]}..{RUBBLE_BOX[1]}, z {RUBBLE_BOX[2]}..{RUBBLE_BOX[3]}, '
          f'ate y={RUBBLE_BOX[4]}')
    print(f'TEMPLE_HALL estrado: x {DAIS[0]}..{DAIS[1]}, z {DAIS[2]}..{DAIS[3]}, topo {DAIS[4]}; pe da escada z={DAIS_FOOT:.2f}')
