"""
Porão de pedra meio afundado do Alagado (fase 4, a Maré): o resto de um armazém de santuário que o
mar engoliu. Fica numa ilhota de lodo (topo a ~+0,45 m) que só se alcança na maré baixa, pelo banco
de areia. Duas peças no mesmo .glb:

  sunken-cellar        a câmara de pedra. ORIGEM NO NÍVEL 0 DO MAR (o jogo põe a peça em y = 0
                       absoluto), não no chão: a ilhota passa a ~+0,45 e o piso de dentro fica em
                       -0,80. Planta de 5,0 x 6,0 m por fora; paredes grossas de pedra em fiadas
                       (0,7 m nos lados, 0,6 na frente e no fundo), cunhais de granito travados nos
                       cantos. Teto de lajes de granito de 0,38 m (de 2,38 a 2,76) apoiadas nas paredes
                       dos lados, com frestas entre elas; a laje sobre o nicho rachou ao meio e a metade
                       da direita cedeu (a fresta da rachadura deixa a luz cair no altar). Por cima:
                       musgo, telhas quebradas e os tocos dos pilares do armazém de madeira que
                       apodreceu (com uma viga caída), pedras soltas e capim. A parede da frente (+z)
                       tem capa de granito (topo em 2,86).
                       Entrada: moldura de granito (ombreiras e lintel) com vão livre de 1,0 x 1,93 m,
                       soleira de granito em +0,45 (o topo da ilhota) e, logo depois, a escada de
                       granito que desce cinco degraus (0,25 de espelho, 0,33 de piso) até o piso em
                       -0,80. Corda sagrada (shimenawa) podre com dois shide no lintel. A porta de
                       tábuas caiu e está encostada na parede de dentro, à direita da escada.
                       Na frente, um patamar de pedra maciço atravessa a vala que o terreno faz ali:
                       topo plano em +0,45 (rente à soleira), x ±1,1, de z 3,0 a 5,3, lajes no meio e
                       meio-fio de granito, faces de lado e da frente até -1,1.
                       Dentro: sala de 3,6 x 3,5 m livre (fora a escada), pé-direito de 3,18 m; no
                       fundo, um estrado de granito de 0,2 m (o altar do baú) e, na parede, o nicho com
                       a pedra sagrada amarrada. Duas seteiras altas (uma em cada lado) e as frestas do
                       teto deixam entrar a luz de fora. Entulho da laje caída no canto de trás à
                       direita, longe do caminho escada -> baú.
                       A maré: tudo o que fica abaixo de +0,80 (a maré alta) é pedra molhada, escura e
                       esverdeada, com cracas e algas; logo acima da linha, uma faixa clara de sal e,
                       mais alto, pedra seca com musgo. A mancha é cor de vértice (multiplica a
                       oclusão assada, ver `tint`), sem textura nova.
  sunken-cellar-chest  baú de madeira laqueada (vermelho escurecido pela água) com cantoneiras, cintas,
                       espelho de fechadura e alças de ferro enferrujado, ~0,8 x 0,5 x 0,5 m, origem no
                       centro da base, frente +z. A tampa é o nó `sunken-cellar-chest_lid`, na mesma
                       origem da peça: gira na dobradiça de trás, eixo x, pivô (0; 0,34; -0,25); abrir
                       = ângulo negativo em torno de +x (até ~-100 graus).
                       No porão ele fica sobre o altar: base em (0; -0,60; -2,06) da peça
                       sunken-cellar, de frente para a escada (+z).

Colisão (sólidos convexos): as quatro paredes do chão de fora até o fundo (-1,1), em pedaços em volta
da porta; o teto (com um bloco mais baixo sob a laje que cedeu); o piso em -0,80; a soleira; a rampa
debaixo dos degraus; o altar. A sala, a porta e a escada ficam livres para a cápsula da Nagi. O teto
de colisão é uma caixa plana em 2,76 (passa 0,24 por cima do vão da laje que cedeu); os tocos de
pilar do teto não têm colisão. O topo das lajes não pode baixar: ver ROOF.
A soleira e o patamar são um sólido só (x ±1,1, z 2,75 a 5,3, de -1,1 a +0,45).
Terreno do jogo (grade de 2 m): rebaixado a -1,0 nos vértices com |x| <= 2,2 e |z| <= 3,1 e em +0,45
nos outros; na frente, entre z = 3 e 5, sobe em rampa (a vala que o patamar atravessa). Junto das
paredes por fora fica uma depressão: por isso as paredes e o patamar descem até -1,1 e as cracas e
algas de fora vão do fundo dela até a linha da maré alta. A prévia mostra esse terreno (só na prévia).

Rodar:  blender -b -P tools/blender/build-sunken-cellar.py   (ou: npm run assets:build -- sunken-cellar)
Gera:   assets-src/sunken-cellar.blend, frontend/public/assets/models/sunken-cellar.glb,
        docs/previews/sunken-cellar.png e os closes sunken-cellar-*.png (entrada, interior visto da
        porta, corte da escada, teto, baú fechado e aberto)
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
from lib.architecture import ROOT, Building, _bounds, finish  # noqa: E402

UP = Vector((0, 1, 0))

# =================== medidas (metros; y = 0 é o mar médio) ===================
XO, ZO = 2.5, 3.0            # meia largura e meia profundidade por fora
XI = 1.8                     # meia largura de dentro (paredes dos lados de 0,7)
ZB, ZF = -2.4, 2.4           # face de dentro do fundo e da frente (paredes de 0,6)
BOTTOM = -1.1                # pé das paredes e do piso (abaixo do terreno escavado a -0,85)
FLOOR = -0.8                 # piso de dentro
SILL = 0.45                  # soleira = topo da ilhota
DOOR_HW = 0.5                # meia largura do vão da porta
CEIL = 2.38                  # face de baixo das lajes do teto (e do lintel)
# Topo das lajes. Não pode ser mais baixo: dentro, o teto segura a cabeça e o pé da Nagi não passa
# de CEIL - 1,8 = 0,58 num pulo; com a laje a menos de 2,1 m disso (ledgeMax) ela agarrava o topo
# da laje pulando contra a parede (o raio da borda desce 0,25 m para dentro da parede).
ROOF = 2.76
FRONT_TOP = ROOF             # topo da parede da frente (a capa de granito vai até 2,86)
CAP = 0.1
TIDE_HIGH = 0.8              # maré alta: a linha d'água
SALT = 0.9                   # topo da faixa clara de sal logo acima da linha
TIDE_LOW = -0.9
# Escada: desce de z = STAIR_TOP (a soleira) para -z, 5 degraus de 0,25 x 0,33
STAIR_TOP, STAIR_W, STAIR_RUN, STAIR_RISE = 2.75, 1.1, 0.33, 0.3
STAIR_N = math.ceil((SILL - FLOOR) / STAIR_RISE - 1e-6)
STAIR_FOOT = STAIR_TOP - STAIR_N * STAIR_RUN
# Altar (estrado) e nicho no fundo; o baú fica sobre o altar
DAIS = (-0.8, ZB, 0.8, -1.75, FLOOR + 0.2)        # x0, z0, x1, z1, topo
CHEST_AT = (0.0, DAIS[4], -2.06)                  # base do baú, relativa à origem do porão
NICHE = (-0.55, 0.55, 0.0, 1.05, 0.32)            # x0, x1, y0, y1, fundura
# Seteiras: z do centro, y de baixo e de cima, meia largura por fora e por dentro (abre para dentro)
SLIT_Z, SLIT_Y0, SLIT_Y1, SLIT_OUT, SLIT_IN = -0.55, 1.55, 2.12, 0.07, 0.22
# Laje que rachou: a de z de SAG_Z0 a SAG_Z1; a metade da direita gira em torno do topo da parede
SAG_Z0, SAG_Z1, CRACK_X, SAG_DEG = -2.0, -0.95, 0.12, 8.0
SAG_LOW = CEIL - (XI - CRACK_X) * math.tan(math.radians(SAG_DEG))   # face de baixo na ponta quebrada

# Chão provisório da oclusão: o topo da ilhota em volta, por fora das paredes (o plano no 0 apagaria
# o lado de dentro)
# Terreno do jogo (grade de 2 m): rebaixado a DIG nos vértices com |x| <= 2,2 e |z| <= 3,1 (x em 0, ±2;
# z em ±1, ±3) e em +0,45 nos outros (x = ±4, z = ±5). Na frente da porta, entre z = 3 e 5, o chão sobe
# em rampa de -1,0 a +0,45 (uma vala): o patamar de pedra atravessa a vala até a porta.
DIG = -1.0
PAD_HW, PAD_Z1 = 1.1, 5.3    # patamar: meia largura e ponta da frente (começa na parede, z = ZO)


# Chão provisório da oclusão: o topo da ilhota em volta, por fora das paredes (o plano no 0 apagaria
# o lado de dentro)
# Terreno do jogo (grade de 2 m): rebaixado a DIG nos vértices com |x| <= 2,2 e |z| <= 3,1 (x em 0, ±2;
# z em ±1, ±3) e em +0,45 nos outros (x = ±4, z = ±5). Na frente da porta, entre z = 3 e 5, o chão sobe
# em rampa de -1,0 a +0,45 (uma vala): o patamar de pedra atravessa a vala até a porta.
DIG = -1.0
PAD_HW, PAD_Z1 = 1.1, 5.3    # patamar: meia largura e ponta da frente (começa na parede, z = ZO)


def terrain_y(x, z):
    """Altura do terreno do jogo em (x, z), interpolada na grade de 2 m (só para prévia e oclusão)."""
    def h(ix, iz):
        return DIG if abs(ix) <= 2.2 and abs(iz) <= 3.1 else SILL
    x0, z0 = 2 * math.floor(x / 2), 2 * math.floor((z - 1) / 2) + 1
    fx, fz = (x - x0) / 2, (z - z0) / 2
    a = h(x0, z0) * (1 - fx) + h(x0 + 2, z0) * fx
    c = h(x0, z0 + 2) * (1 - fx) + h(x0 + 2, z0 + 2) * fx
    return a * (1 - fz) + c * fz


# Chão provisório da oclusão: o fundo da depressão encostada nas paredes por fora (o plano no 0
# apagaria o lado de dentro)
GROUND = [(-5, ZO, 5, ZO + 1.2, DIG + 0.02), (-5, -ZO - 1.2, 5, -ZO, DIG + 0.02),
          (-XO - 1.2, -ZO, -XO, ZO, -0.7), (XO, -ZO, XO + 1.2, ZO, -0.7)]

# Baú
CW, CD = 0.8, 0.5            # largura e fundura
FOOT_H = 0.04                # pezinhos
BODY_TOP = 0.34              # topo do corpo = altura da dobradiça
LID_TOP = 0.5
LID_OVER = 0.015             # beirada da tampa
WALL_T = 0.03                # espessura das tábuas do corpo
HINGE = (0.0, BODY_TOP, -CD / 2)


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


WET_DEEP = (0.27, 0.33, 0.25)      # pedra sempre molhada (abaixo da maré baixa)
WET_HIGH = (0.44, 0.5, 0.36)       # pedra molhada logo abaixo da linha da maré alta
SALT_COL = (1.0, 0.98, 0.92)       # faixa de sal
DRY = (0.8, 0.8, 0.77)             # pedra seca
MOSS = (0.5, 0.68, 0.32)


def tint(piece, mat, p, n, c):
    """Cor de vértice que multiplica a oclusão: a maré (faixa pela altura do centro da face)."""
    k = 0.9 + 0.16 * fbm(p)
    if piece == 'sunken-cellar-chest':
        wet = _mix((0.62, 0.66, 0.56), (0.8, 0.8, 0.74), p.y / LID_TOP)
        if mat == S.LACQUER:
            return _scale(_mix((0.36, 0.3, 0.28), (0.52, 0.42, 0.38), p.y / LID_TOP), k)
        if mat == S.BRONZE:
            return _scale((1.0, 0.62, 0.4), k)
        if mat == S.PLASTER:
            return (0.85, 0.82, 0.74)
        if mat == S.THATCH:
            return (0.3, 0.42, 0.22)
        return _scale(wet, k)
    if mat in (S.STONE, S.GRANITE, S.DRYSTONE):
        if c.y < TIDE_HIGH - 1e-4:
            col = _mix(WET_DEEP, WET_HIGH, (p.y - TIDE_LOW) / (TIDE_HIGH - TIDE_LOW))
            # limo nas juntas e nas faces de cima molhadas
            if n.y > 0.6:
                col = _mix(col, (0.4, 0.5, 0.32), 0.5)
            return _scale(col, k)
        if c.y < SALT - 1e-4:
            return _scale(SALT_COL, 0.96 + 0.06 * fbm(p, 4.0))
        col = DRY
        m = fbm(p, 1.3)
        if n.y > 0.6:                           # musgo nas faces de cima, em manchas
            col = _mix(col, MOSS, max(0.0, (m - 0.4) * 2.2))
        elif p.y > 1.9:                          # um pouco de verde no alto das paredes
            col = _mix(col, MOSS, max(0.0, (m - 0.45) * 1.5))
        return _scale(col, k)
    if mat == S.PLASTER:                         # cracas e a fita de sal
        if c.y < TIDE_HIGH - 0.02:
            return (0.86, 0.84, 0.76)
        outside = abs(c.x) > XO - 0.02 or abs(c.z) > ZO - 0.02
        return (0.66, 0.66, 0.6) if outside else (0.8, 0.8, 0.74)
    if mat == S.THATCH:                          # alga embaixo, palha/capim seco em cima
        if c.y < TIDE_HIGH + 0.05:
            return _scale((0.3, 0.42, 0.2), k)
        if c.y > ROOF - 0.05:
            return _scale((0.62, 0.78, 0.4), k)  # capim no teto
        return _scale((0.72, 0.68, 0.55), k)
    if mat == S.EARTH:                           # lodo embaixo, musgo em cima
        if c.y < 1.5:
            return _scale((0.36, 0.34, 0.27), k)
        return _scale(_mix((0.24, 0.4, 0.14), (0.34, 0.5, 0.2), fbm(p, 3.0)), k)
    if mat in (S.WOOD, S.DARK):
        return _scale((0.58, 0.58, 0.5) if c.y < TIDE_HIGH else (0.78, 0.76, 0.7), k)
    if mat == S.TILE:
        return _scale(_mix((0.8, 0.84, 0.76), (0.62, 0.72, 0.5), fbm(p, 3.0) - 0.2), k)
    if mat == S.PAPER:
        return (0.78, 0.74, 0.62)
    if mat == S.BRONZE:
        return _scale((1.0, 0.72, 0.5), k)
    if mat == S.BASALT:                          # rachaduras
        return (0.3, 0.3, 0.3)
    return None


# =================== auxiliares de malha ===================
SPLITS = (SILL, TIDE_HIGH, SALT)


def vface(b, mat, P, u0, u1, y0, y1, out, holes=()):
    """
    Face vertical de u0 a u1 e y0 a y1 (P(u, y) -> ponto), cortada nas alturas da maré (para a
    linha d'água sair nítida) e sem os buracos [(ua, ub, ya, yb)] (porta, seteira, nicho).
    """
    ys = sorted({y0, y1} | {s for s in SPLITS if y0 + 1e-4 < s < y1 - 1e-4}
                | {h for hole in holes for h in hole[2:] if y0 + 1e-4 < h < y1 - 1e-4})
    for ya, yb in zip(ys, ys[1:]):
        ym = (ya + yb) / 2
        u, segs = u0, []
        for ha, hb, hy0, hy1 in sorted(holes):
            if hy0 < ym < hy1:
                if ha > u:
                    segs.append((u, ha))
                u = max(u, hb)
        if u < u1:
            segs.append((u, u1))
        for ua, ub in segs:
            b.quad(mat, [P(ua, ya), P(ub, ya), P(ub, yb), P(ua, yb)], out=out)


def along_x(z):
    return lambda u, y: Vector((u, y, z))


def along_z(x):
    return lambda u, y: Vector((x, y, u))


def sbox(b, mat, lo, hi, faces='xXyYzZ', along='y'):
    """Caixa alinhada com as faces de lado cortadas na linha da maré (b.box não corta)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    if 'x' in faces:
        vface(b, mat, along_z(x0), z0, z1, y0, y1, (-1, 0, 0))
    if 'X' in faces:
        vface(b, mat, along_z(x1), z0, z1, y0, y1, (1, 0, 0))
    if 'z' in faces:
        vface(b, mat, along_x(z0), x0, x1, y0, y1, (0, 0, -1))
    if 'Z' in faces:
        vface(b, mat, along_x(z1), x0, x1, y0, y1, (0, 0, 1))
    rest = ''.join(f for f in faces if f in 'yY')
    if rest:
        b.box(mat, lo, hi, along=along, faces=rest)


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


def barnacles(b, rng, P, n, u0, u1, y0, y1, count, size=(0.018, 0.034), bias=1.5):
    """
    Cracas espalhadas numa face (P(u, y) -> ponto, normal `n`), em grupos, mais densas embaixo
    (`bias` > 1 puxa para baixo).
    """
    made = 0
    while made < count:
        cu = rng.uniform(u0, u1)
        cy = y0 + (y1 - y0) * rng.random() ** bias
        for _ in range(rng.randint(2, 5)):
            if made >= count:
                break
            u = min(max(cu + rng.uniform(-0.09, 0.09), u0 + 0.03), u1 - 0.03)
            y = min(max(cy + rng.uniform(-0.07, 0.07), y0 + 0.03), y1 - 0.03)
            barnacle(b, rng, P(u, y), n, rng.uniform(*size))
            made += 1


def weed(b, rng, top, n, length, width=0.06):
    """Fita de alga pendurada de `top`, colada na face de normal `n` (três segmentos, balançando)."""
    n = Vector(n).normalized()
    t, _ = frame_of(n)
    pts = [Vector(top) + n * 0.012]
    for i in range(3):
        sway = t * rng.uniform(-0.04, 0.04)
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
    base = [(px, y - 0.02, pz) for px, pz in (corner(sx, sz, 1.0) for sx, sz in signs)]
    y_top = y + h * rng.uniform(0.8, 1.0)
    top = [(px, y_top + rng.uniform(-0.015, 0.015), pz) for px, pz in
           (corner(sx, sz, rng.uniform(0.5, 0.7)) for sx, sz in signs)]
    for i in range(4):
        j = (i + 1) % 4
        mid = ((base[i][0] + base[j][0]) / 2 - x, 0.3, (base[i][2] + base[j][2]) / 2 - z)
        b.quad(mat, [base[i], base[j], top[j], top[i]], out=mid)
    for i in (1, 2):
        b.quad(mat, [top[0], top[i], top[i + 1]], out=(0, 1, 0))


# =================== paredes ===================
def walls(b):
    door = (-DOOR_HW, DOOR_HW, SILL, CEIL)
    slit_out = lambda zc: (zc - SLIT_OUT, zc + SLIT_OUT, SLIT_Y0, SLIT_Y1)   # noqa: E731
    # Faces de fora (descem até o pé, abaixo do terreno)
    vface(b, S.STONE, along_x(ZO), -XO, XO, BOTTOM, FRONT_TOP, (0, 0, 1), holes=[door])
    vface(b, S.STONE, along_x(-ZO), -XO, XO, BOTTOM, CEIL, (0, 0, -1))
    for sx in (-1, 1):
        P = along_z(sx * XO)
        vface(b, S.STONE, P, -ZO, ZF, BOTTOM, CEIL, (sx, 0, 0), holes=[slit_out(SLIT_Z)])
        vface(b, S.STONE, P, ZF, ZO, BOTTOM, FRONT_TOP, (sx, 0, 0))

    # Faces de dentro
    vface(b, S.STONE, along_x(ZB), -XI, XI, FLOOR, CEIL, (0, 0, 1), holes=[NICHE[:4]])
    vface(b, S.STONE, along_x(ZF), -XI, XI, FLOOR, CEIL, (0, 0, -1), holes=[(-DOOR_HW, DOOR_HW, FLOOR, CEIL)])
    for sx in (-1, 1):
        vface(b, S.STONE, along_z(sx * XI), ZB, ZF, FLOOR, CEIL, (-sx, 0, 0),
              holes=[(SLIT_Z - SLIT_IN, SLIT_Z + SLIT_IN, SLIT_Y0 - 0.06, SLIT_Y1 + 0.04)])

    # Topo das paredes debaixo das lajes (aparece pelas frestas)
    for x0, z0, x1, z1 in ((-XO, -ZO, -XI, ZF), (XI, -ZO, XO, ZF), (-XI, -ZO, XI, ZB)):
        b.quad(S.STONE, [(x0, CEIL, z0), (x1, CEIL, z0), (x1, CEIL, z1), (x0, CEIL, z1)], out=(0, 1, 0))

    # Vão da porta: as faces das ombreiras e a face de baixo do lintel
    for sx in (-1, 1):
        vface(b, S.STONE, along_z(sx * DOOR_HW), ZF, ZO + 0.07, FLOOR, CEIL, (-sx, 0, 0))
    b.quad(S.GRANITE, [(-DOOR_HW, CEIL, ZF), (DOOR_HW, CEIL, ZF), (DOOR_HW, CEIL, ZO + 0.09),
                       (-DOOR_HW, CEIL, ZO + 0.09)], out=(0, -1, 0))

    # Seteiras: abrem para dentro (o vão de fora é estreito)
    for sx in (-1, 1):
        xo, xi = sx * XO, sx * XI
        zo0, zo1 = SLIT_Z - SLIT_OUT, SLIT_Z + SLIT_OUT
        zi0, zi1 = SLIT_Z - SLIT_IN, SLIT_Z + SLIT_IN
        yi0, yi1 = SLIT_Y0 - 0.06, SLIT_Y1 + 0.04
        b.quad(S.STONE, [(xo, SLIT_Y0, zo0), (xi, yi0, zi0), (xi, yi1, zi0), (xo, SLIT_Y1, zo0)], out=(0, 0, 1))
        b.quad(S.STONE, [(xo, SLIT_Y0, zo1), (xi, yi0, zi1), (xi, yi1, zi1), (xo, SLIT_Y1, zo1)], out=(0, 0, -1))
        b.quad(S.STONE, [(xo, SLIT_Y0, zo0), (xo, SLIT_Y0, zo1), (xi, yi0, zi1), (xi, yi0, zi0)], out=(0, 1, 0))
        b.quad(S.STONE, [(xo, SLIT_Y1, zo0), (xo, SLIT_Y1, zo1), (xi, yi1, zi1), (xi, yi1, zi0)], out=(0, -1, 0))
        # Lintelzinho de granito por fora
        lo = (min(xo, xo + sx * 0.05), SLIT_Y1, zo0 - 0.14)
        hi = (max(xo, xo + sx * 0.05), SLIT_Y1 + 0.14, zo1 + 0.14)
        b.box(S.GRANITE, lo, hi, along='z', faces=('X' if sx > 0 else 'x') + 'yYzZ')

    # Nicho no fundo (atrás do altar)
    x0, x1, y0, y1, depth = NICHE
    zb = ZB - depth
    b.quad(S.STONE, [(x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb)], out=(0, 0, 1))
    b.quad(S.STONE, [(x0, y0, ZB), (x1, y0, ZB), (x1, y0, zb), (x0, y0, zb)], out=(0, 1, 0))
    b.quad(S.STONE, [(x0, y1, ZB), (x1, y1, ZB), (x1, y1, zb), (x0, y1, zb)], out=(0, -1, 0))
    for x, sx in ((x0, 1), (x1, -1)):
        vface(b, S.STONE, along_z(x), zb, ZB, y0, y1, (sx, 0, 0))
    # Moldura de granito do nicho: soleira saliente e lintel
    b.box(S.GRANITE, (x0 - 0.1, y0 - 0.08, ZB), (x1 + 0.1, y0, ZB + 0.08), along='x', faces='xXyYZ')
    b.box(S.GRANITE, (x0 - 0.14, y1, ZB), (x1 + 0.14, y1 + 0.2, ZB + 0.06), along='x', faces='xXyYZ')

    # Colisão das paredes: do pé até o teto, em blocos em volta da porta
    b.col_box((-XO, BOTTOM, -ZO), (-XI, CEIL, ZF))
    b.col_box((XI, BOTTOM, -ZO), (XO, CEIL, ZF))
    b.col_box((-XI, BOTTOM, -ZO), (XI, CEIL, ZB))
    b.col_box((-XO, BOTTOM, ZF), (-DOOR_HW, FRONT_TOP + CAP, ZO))
    b.col_box((DOOR_HW, BOTTOM, ZF), (XO, FRONT_TOP + CAP, ZO))
    b.col_box((-DOOR_HW, CEIL, ZF), (DOOR_HW, FRONT_TOP + CAP, ZO + 0.09))


def quoins(b, rng):
    """Cunhais de granito travados nos quatro cantos, salientes; fiadas que quebram na linha da maré."""
    rows = [-0.25, 0.3, TIDE_HIGH, 1.33, 1.86, CEIL]
    for sx in (-1, 1):
        for sz in (-1, 1):
            ys = rows + ([FRONT_TOP] if sz > 0 else [])
            for k, (y0, y1) in enumerate(zip(ys, ys[1:])):
                long_x = (k + (sx > 0) + (sz > 0)) % 2 == 0
                lx, lz = (rng.uniform(0.62, 0.75), rng.uniform(0.34, 0.42)) if long_x else \
                    (rng.uniform(0.34, 0.42), rng.uniform(0.62, 0.75))
                d = 0.045
                cx, cz = sx * (XO + d), sz * (ZO + d)
                lo = (min(cx, cx - sx * (lx + d)), y0 + 0.012, min(cz, cz - sz * (lz + d)))
                hi = (max(cx, cx - sx * (lx + d)), y1 - 0.012, max(cz, cz - sz * (lz + d)))
                faces = ('X' if sx > 0 else 'x') + ('Z' if sz > 0 else 'z') + ('yY' if y0 > 0 else 'Y')
                # face voltada para o outro pano só aparece na saliência: as de lado do bloco
                faces += ('z' if sz > 0 else 'Z') + ('x' if sx > 0 else 'X')
                sbox(b, S.GRANITE, lo, hi, faces=faces)


def proud_blocks(b, rng, P, n, u0, u1, y0, y1, count, holes=()):
    """
    Blocos fora do prumo: pedras de uma fiada (as fiadas da textura têm 0,5 m) que saíram 2 a 5 cm
    da parede, com as faces de lado à mostra. Fogem dos buracos [(ua, ub, ya, yb)].
    """
    n = Vector(n)
    tries = 0
    made = []
    while len(made) < count and tries < count * 20:
        tries += 1
        k = rng.randint(math.ceil(y0 / 0.5), math.floor(y1 / 0.5) - 1)
        ya, yb = k * 0.5 + 0.015, (k + 1) * 0.5 - 0.015
        w = rng.uniform(0.45, 0.75)
        ua = rng.uniform(u0, u1 - w)
        ub = ua + w
        if any(ua < hb + 0.1 and ub > ha - 0.1 and ya < hy1 + 0.1 and yb > hy0 - 0.1 for ha, hb, hy0, hy1 in holes):
            continue
        if any(ua < mb + 0.05 and ub > ma - 0.05 and abs(ya - my) < 0.1 for ma, mb, my in made):
            continue
        made.append((ua, ub, ya))
        d = rng.uniform(0.02, 0.05)
        Q = lambda u, y, d=d: P(u, y) + n * d   # noqa: E731
        vface(b, S.STONE, Q, ua, ub, ya, yb, n)
        t = (P(ub, ya) - P(ua, ya)).normalized()
        b.quad(S.STONE, [P(ua, yb), P(ub, yb), Q(ub, yb), Q(ua, yb)], out=UP)
        b.quad(S.STONE, [P(ua, ya), P(ub, ya), Q(ub, ya), Q(ua, ya)], out=-UP)
        vface(b, S.STONE, lambda dd, y: P(ua, y) + n * dd, 0.0, d, ya, yb, -t)
        vface(b, S.STONE, lambda dd, y: P(ub, y) + n * dd, 0.0, d, ya, yb, t)


def crack(b, rng, P, n, u, y_top, y_bottom):
    """Rachadura escura em zigue-zague descendo a parede (fitas finas de basalto rente à face)."""
    n = Vector(n)
    pts = [(u, y_top)]
    while pts[-1][1] > y_bottom:
        pu, py = pts[-1]
        pts.append((pu + rng.uniform(-0.12, 0.12), py - rng.uniform(0.12, 0.28)))
    for (ua, ya), (uc, yc) in zip(pts, pts[1:]):
        wa, wc = rng.uniform(0.012, 0.026), rng.uniform(0.012, 0.026)
        a, c = P(ua, ya) + n * 0.004, P(uc, yc) + n * 0.004
        t = (P(ua + 1, ya) - P(ua, ya)).normalized()
        b.quad(S.BASALT, [a - t * wa, a + t * wa, c + t * wc, c - t * wc], out=n)


def weathering(b, rng):
    """Blocos fora do prumo e rachaduras nas faces de fora e de dentro."""
    door = (-DOOR_HW - 0.3, DOOR_HW + 0.3, SILL, CEIL + 0.3)
    slit = (SLIT_Z - 0.3, SLIT_Z + 0.3, SLIT_Y0 - 0.1, SLIT_Y1 + 0.2)
    with b.details():
        q = 0.8   # longe dos cunhais
        proud_blocks(b, rng, along_x(ZO), (0, 0, 1), -XO + q, XO - q, 0.5, FRONT_TOP - 0.2, 4, holes=[door])
        proud_blocks(b, rng, along_x(-ZO), (0, 0, -1), -XO + q, XO - q, 0.5, CEIL, 5)
        for sx in (-1, 1):
            proud_blocks(b, rng, along_z(sx * XO), (sx, 0, 0), -ZO + q, ZO - q, 0.5, CEIL, 6, holes=[slit])
        proud_blocks(b, rng, along_z(-XI), (1, 0, 0), ZB + 0.2, ZF - 0.2, 0.0, CEIL, 4,
                     holes=[(SLIT_Z - SLIT_IN, SLIT_Z + SLIT_IN, SLIT_Y0, SLIT_Y1)])
        proud_blocks(b, rng, along_z(XI), (-1, 0, 0), ZB + 0.2, 0.9, 0.0, CEIL, 3,
                     holes=[(SLIT_Z - SLIT_IN, SLIT_Z + SLIT_IN, SLIT_Y0, SLIT_Y1)])
        proud_blocks(b, rng, along_x(ZB), (0, 0, 1), -XI + 0.1, XI - 0.1, 0.0, CEIL, 3,
                     holes=[(NICHE[0] - 0.2, NICHE[1] + 0.2, -0.8, NICHE[3] + 0.2)])
        crack(b, rng, along_x(ZO + 0.001), (0, 0, 1), 1.25, FRONT_TOP - 0.05, 1.0)
        crack(b, rng, along_z(-XO - 0.001), (-1, 0, 0), -1.4, CEIL - 0.02, 0.9)
        crack(b, rng, along_x(-ZO - 0.001), (0, 0, -1), 0.6, CEIL - 0.02, 1.2)
        crack(b, rng, along_z(XI - 0.001), (-1, 0, 0), -1.5, CEIL - 0.02, 0.5)   # embaixo da laje que cedeu
        crack(b, rng, along_x(ZB + 0.001), (0, 0, 1), 1.2, CEIL - 0.02, 0.4)


def door_frame(b, rng):
    """Ombreiras e lintel de granito, soleira, a corda sagrada podre e as dobradiças que ficaram."""
    zf = ZO
    for sx in (-1, 1):
        xa, xc = sorted((sx * DOOR_HW, sx * (DOOR_HW + 0.24)))
        sbox(b, S.GRANITE, (xa, SILL - 0.02, zf), (xc, CEIL, zf + 0.07), faces=('X' if sx > 0 else 'x') + 'ZY')
    b.box(S.GRANITE, (-DOOR_HW - 0.38, CEIL, zf), (DOOR_HW + 0.38, CEIL + 0.27, zf + 0.09), along='x', faces='xXYZ')
    for sx in (-1, 1):   # a face de baixo do lintel só fora do vão (no vão é a do vão da porta)
        xa, xc = sorted((sx * DOOR_HW, sx * (DOOR_HW + 0.38)))
        b.quad(S.GRANITE, [(xa, CEIL, zf), (xc, CEIL, zf), (xc, CEIL, zf + 0.09), (xa, CEIL, zf + 0.09)], out=(0, -1, 0))
    # Soleira: laje de granito do vão até um pouco fora da parede
    b.box(S.GRANITE, (-DOOR_HW - 0.2, SILL - 0.16, STAIR_TOP), (DOOR_HW + 0.2, SILL, ZO + 0.2), along='x',
          faces='Y')
    # Colisão: a soleira e o patamar são um sólido só, da soleira até a ponta do patamar
    b.col_box((-PAD_HW, BOTTOM, STAIR_TOP), (PAD_HW, SILL, PAD_Z1))
    # Capa de granito da parede da frente
    b.box(S.GRANITE, (-XO - 0.06, FRONT_TOP, ZF - 0.05), (XO + 0.06, FRONT_TOP + CAP, ZO + 0.06), along='x',
          faces='xXyYzZ')
    with b.details():
        # Shimenawa podre no lintel, com dois shide
        y = CEIL + 0.16
        pts = [(x, y - 0.06 * (1 - (x / 0.62) ** 2), ZO + 0.13) for x in [(-0.62 + 1.24 * i / 8) for i in range(9)]]
        AD.rope(b, S.THATCH, pts, 0.035, n=5, twist=3.0)
        for x in (-0.3, 0.22):
            AD.shide(b, x, y - 0.06, ZO + 0.15, length=0.3, width=0.05, steps=3)
        # Ferragens das dobradiças da porta que caiu (na ombreira de dentro)
        for yh in (SILL + 0.3, CEIL - 0.35):
            b.box(S.BRONZE, (DOOR_HW - 0.02, yh, ZF + 0.08), (DOOR_HW, yh + 0.07, ZF + 0.26), along='z', faces='xyYzZ')


def stairs(b):
    """Escada de granito do vão da porta até o piso (a colisão é a rampa embaixo dos degraus)."""
    b.steps((0, SILL, STAIR_TOP), '-z', STAIR_W, bottom_y=FLOOR, rise=STAIR_RISE, run=STAIR_RUN, mat=S.GRANITE)


def floor_and_altar(b, rng):
    # Piso de lajes (STONE: fiadas de blocos) em quatro faixas, para a mancha variar
    zs = [ZB, -1.2, 0.0, 1.2, ZF]
    for za, zc in zip(zs, zs[1:]):
        b.quad(S.STONE, [(-XI, FLOOR, za), (XI, FLOOR, za), (XI, FLOOR, zc), (-XI, FLOOR, zc)], out=(0, 1, 0))
    b.col_box((-XI, BOTTOM, ZB), (XI, FLOOR, ZF))
    # Altar: estrado de granito de dois blocos com a quina de cima chanfrada
    x0, z0, x1, z1, top = DAIS
    for xa, xc in ((x0, 0.0), (0.0, x1)):
        bev = 0.03
        b.quad(S.GRANITE, [(xa, FLOOR, z1), (xc, FLOOR, z1), (xc, top - bev, z1), (xa, top - bev, z1)], out=(0, 0, 1))
        b.quad(S.GRANITE, [(xa, top - bev, z1), (xc, top - bev, z1), (xc - 0.005, top, z1 - bev), (xa + 0.005, top, z1 - bev)],
               out=(0, 1, 1))
        b.quad(S.GRANITE, [(xa + 0.005, top, z0), (xc - 0.005, top, z0), (xc - 0.005, top, z1 - bev),
                           (xa + 0.005, top, z1 - bev)], out=(0, 1, 0))
    for x, sx in ((x0, -1), (x1, 1)):
        b.quad(S.GRANITE, [(x, FLOOR, z0), (x, FLOOR, z1), (x, top - 0.03, z1), (x, top, z1 - 0.03), (x, top, z0)],
               out=(sx, 0, 0))
    b.col_box((x0, FLOOR - 0.05, ZB), (x1, top, z1))


def niche_stone(b, rng):
    """A pedra sagrada no nicho: um seixo grande, amarrado com uma corda podre e um shide."""
    x0, x1, y0, y1, depth = NICHE
    cz = ZB - depth / 2 - 0.02
    prof = [(0.12, y0), (0.17, y0 + 0.1), (0.18, y0 + 0.22), (0.14, y0 + 0.34), (0.06, y0 + 0.42), (0.0, y0 + 0.44)]
    AD.lathe(b, S.GRANITE, 0.0, cz, prof, n=7)
    with b.details():
        ring = [(0.185 * math.sin(2 * math.pi * k / 10), y0 + 0.2, cz + 0.185 * math.cos(2 * math.pi * k / 10))
                for k in range(11)]
        AD.rope(b, S.THATCH, ring, 0.018, n=4)
        AD.shide(b, 0.05, y0 + 0.2, cz + 0.19, length=0.16, width=0.035, steps=3)
        # Pratinho de oferenda quebrado
        AD.lathe(b, S.GRANITE, -0.3, ZB - 0.12, [(0.06, y0), (0.08, y0 + 0.025), (0.07, y0 + 0.03)], n=6, caps='Y')


def fallen_door(b, rng):
    """A porta de tábuas que caiu: encostada na parede de dentro à direita da escada, sem duas tábuas."""
    foot = Vector((XI - 0.42, FLOOR, 1.6))
    top = Vector((XI - 0.03, FLOOR + 1.62, 1.6))
    up = (top - foot).normalized()
    W = Vector((0, 0, 1))
    n = up.cross(W).normalized()
    if n.x > 0:
        n = -n
    length = (top - foot).length
    planks = [(-0.42, -0.25, 1.0), (-0.24, -0.07, 0.94), (0.08, 0.25, 0.7), (0.26, 0.43, 1.0)]
    for z0, z1, frac in planks:
        L = length * frac
        c = foot + up * (L / 2) + W * ((z0 + z1) / 2) + n * 0.03
        obox(b, S.WOOD, c, (W, up, n), ((z1 - z0) / 2 - 0.005, L / 2, 0.025), faces='xXyYZz')
    for f in (0.18, 0.7):   # travessas por trás (do lado da parede) e da frente
        c = foot + up * (length * f) + n * 0.075
        obox(b, S.DARK, c, (W, up, n), (0.4, 0.05, 0.02), faces='xXyYZ')
    with b.details():
        for f in (0.12, 0.85):   # cintas de ferro
            c = foot + up * (length * f) + n * 0.059
            obox(b, S.BRONZE, c, (W, up, n), (0.42, 0.025, 0.004), faces='xXyYZ')


def rubble(b, rng):
    """Entulho da laje que cedeu: pedras e um pedaço de laje no canto de trás à direita."""
    for _ in range(9):
        x = rng.uniform(0.75, XI - 0.15)
        z = rng.uniform(SAG_Z0 - 0.2, SAG_Z1 + 0.3)
        rock(b, rng, x, z, FLOOR, size=rng.uniform(0.9, 1.6), mat=S.GRANITE)
    U, V, W = rot_axes(yaw=0.4, roll=math.radians(18))
    obox(b, S.GRANITE, (1.35, FLOOR + 0.16, -1.25), (U, V, W), (0.42, 0.11, 0.3), faces='xXYzZ')


def roof(b, rng):
    """Lajes de granito apoiadas nas paredes dos lados, com frestas; a do nicho rachou e cedeu."""
    zs = [(-ZO - 0.1, -2.03), (SAG_Z0, SAG_Z1), (-0.85, 0.12), (0.3, 1.32), (1.4, ZF)]
    for i, (z0, z1) in enumerate(zs):
        th = ROOF - CEIL + rng.uniform(-0.02, 0.02)
        x0, x1 = -XO - rng.uniform(0.06, 0.14), XO + rng.uniform(0.06, 0.14)
        if i == 1:
            # metade da esquerda inteira
            sbox(b, S.GRANITE, (x0, CEIL, z0), (CRACK_X - 0.06, CEIL + th, z1), faces='xXyYzZ', along='x')
            # metade da direita: gira em torno do topo da parede da direita
            ang = math.radians(SAG_DEG)
            U = Vector((math.cos(ang), math.sin(ang), 0))
            V = Vector((-math.sin(ang), math.cos(ang), 0))
            W = Vector((0, 0, 1))
            pivot = Vector((XI, CEIL, 0))
            a, c = CRACK_X - XI, x1 - XI      # ao longo de U, a partir do pivô
            ctr = pivot + U * ((a + c) / 2) + V * (th / 2) + W * ((z0 + z1) / 2)
            obox(b, S.GRANITE, ctr, (U, V, W), ((c - a) / 2, th / 2, (z1 - z0) / 2))
            continue
        tilt = rng.uniform(-0.02, 0.02)
        U, V, W = rot_axes(roll=tilt, pitch=rng.uniform(-0.015, 0.015))
        ctr = Vector(((x0 + x1) / 2, CEIL + th / 2 + abs(tilt) * 1.2, (z0 + z1) / 2))
        obox(b, S.GRANITE, ctr, (U, V, W), ((x1 - x0) / 2, th / 2, (z1 - z0) / 2))
    # Colisão: o teto inteiro e o bloco mais baixo sob a metade que cedeu
    b.col_box((-XO - 0.1, CEIL, -ZO - 0.1), (XO + 0.1, ROOF, ZF))
    b.col_box((CRACK_X, SAG_LOW, SAG_Z0), (XI, CEIL, SAG_Z1))

    with b.details():
        # Musgo e terra por cima das lajes
        for _ in range(16):
            x, z = rng.uniform(-XO + 0.1, XO - 0.1), rng.uniform(-ZO + 0.1, ZF - 0.1)
            if CRACK_X - 0.3 < x and SAG_Z0 - 0.05 < z < SAG_Z1 + 0.05:
                continue
            patch(b, rng, S.EARTH, (x, ROOF + 0.005, z), (0, 1, 0), rng.uniform(0.2, 0.45), k=8)
        # Telhas quebradas do telhado de madeira que apodreceu
        for _ in range(13):
            x, z = rng.uniform(-XO + 0.25, XO - 0.25), rng.uniform(-ZO + 0.2, ZF - 0.2)
            if CRACK_X - 0.3 < x and SAG_Z0 - 0.05 < z < SAG_Z1 + 0.05:
                continue
            U, V, W = rot_axes(yaw=rng.uniform(0, math.pi), roll=rng.uniform(-0.25, 0.25), pitch=rng.uniform(-0.2, 0.2))
            obox(b, S.TILE, (x, ROOF + 0.04, z), (U, V, W), (rng.uniform(0.1, 0.16), 0.012, rng.uniform(0.09, 0.13)),
                 faces='xXYzZ')
        # Pedras soltas e tufos de capim
        for _ in range(5):
            rock(b, rng, rng.uniform(-XO + 0.3, -0.3), rng.uniform(-ZO + 0.3, ZF - 0.3), ROOF, size=rng.uniform(0.6, 1.0),
                 mat=S.GRANITE)
        for _ in range(9):
            x, z = rng.uniform(-XO + 0.15, XO - 0.15), rng.uniform(-ZO + 0.15, ZF - 0.15)
            if CRACK_X - 0.3 < x and SAG_Z0 - 0.05 < z < SAG_Z1 + 0.05:
                continue
            tuft(b, rng, Vector((x, ROOF, z)))
        # Um caibro podre que sobrou do telhado de madeira, caído por cima
        b.beam(S.DARK, (-2.2, ROOF + 0.05, 0.6), (-0.4, ROOF + 0.18, 1.5), 0.11, 0.09)
    # Tocos dos pilares do armazém de madeira que ficava em cima, quebrados em bisel, e uma viga
    # caída entre eles
    for x, z, h, cut in ((-2.15, -2.65, 0.95, 0.25), (2.15, -2.6, 0.55, 0.18), (-2.15, 2.0, 0.42, 0.12)):
        s_ = 0.09
        y0, y1 = ROOF - 0.02, ROOF + h
        b.box(S.DARK, (x - s_, y0, z - s_), (x + s_, y1 - cut, z + s_), faces='xXzZ')
        top = [(x - s_, y1 - cut, z - s_), (x + s_, y1 - cut, z - s_), (x + s_, y1, z + s_), (x - s_, y1, z + s_)]
        b.quad(S.DARK, top, out=(0, 1, -0.5))
        b.quad(S.DARK, [(x - s_, y1 - cut, z + s_), (x + s_, y1 - cut, z + s_), (x + s_, y1, z + s_), (x - s_, y1, z + s_)],
               out=(0, 0, 1))
        for sx in (-1, 1):
            b.quad(S.DARK, [(x + sx * s_, y1 - cut, z - s_), (x + sx * s_, y1 - cut, z + s_), (x + sx * s_, y1, z + s_)],
                   out=(sx, 0, 0))
        with b.details():   # base de pedra do pilar
            AD.stone_base(b, x, z, ROOF - 0.02, ROOF + 0.08, 0.16, 0.12, n=6)
    b.beam(S.DARK, (-2.15, ROOF + 0.62, -2.65), (0.2, ROOF + 0.1, -2.55), 0.13, 0.12)


def tuft(b, rng, base, h=None, mat=S.THATCH):
    """Tufo de capim: três lâminas cruzadas."""
    h = h or rng.uniform(0.18, 0.32)
    for j in range(3):
        a = rng.uniform(0, math.pi) + j * math.pi / 3
        d = Vector((math.cos(a), 0, math.sin(a)))
        lean = Vector((rng.uniform(-0.06, 0.06), 0, rng.uniform(-0.06, 0.06)))
        w = 0.07
        pts = [base - d * w, base + d * w, base + lean + UP * h]
        n = d.cross(UP)
        b.quad(mat, pts, out=n)
        b.quad(mat, pts, out=-n)


def landing(b, rng):
    """
    Patamar de pedra na frente da porta, por cima da vala do terreno: maciço, topo plano em +0,45 (rente
    à soleira), de z = ZO até PAD_Z1, x ±PAD_HW; faces de lado e da frente descendo até o pé (-1,1).
    Meio de lajes (fiadas da textura de pedra), meio-fio de granito nas bordas, dois blocos fora do
    prumo nos lados, cracas, algas e lodo (está todo abaixo da maré alta).
    """
    k = 0.2                        # largura do meio-fio
    zt = ZO + 0.2                  # fim da soleira de granito
    xs = DOOR_HW + 0.2
    # Topo: lajes no meio e o meio-fio em blocos (lados e frente)
    b.quad(S.STONE, [(-PAD_HW + k, SILL, zt), (PAD_HW - k, SILL, zt), (PAD_HW - k, SILL, PAD_Z1 - k),
                     (-PAD_HW + k, SILL, PAD_Z1 - k)], out=UP)
    for sx in (-1, 1):
        xa, xc = sorted((sx * xs, sx * (PAD_HW - k)))
        b.quad(S.STONE, [(xa, SILL, ZO), (xc, SILL, ZO), (xc, SILL, zt), (xa, SILL, zt)], out=UP)
        xa, xc = sorted((sx * (PAD_HW - k), sx * PAD_HW))
        zs = [ZO, 3.65, 4.3, 4.85, PAD_Z1]
        for za, zc in zip(zs, zs[1:]):
            b.quad(S.GRANITE, [(xa, SILL, za), (xc, SILL, za), (xc, SILL, zc), (xa, SILL, zc)], out=UP)
    for xa, xc in ((-PAD_HW + k, -0.3), (-0.3, 0.35), (0.35, PAD_HW - k)):
        b.quad(S.GRANITE, [(xa, SILL, PAD_Z1 - k), (xc, SILL, PAD_Z1 - k), (xc, SILL, PAD_Z1), (xa, SILL, PAD_Z1)], out=UP)
    # Faces de lado e da frente, até o pé
    for sx in (-1, 1):
        vface(b, S.STONE, along_z(sx * PAD_HW), ZO, PAD_Z1, BOTTOM, SILL, (sx, 0, 0))
    vface(b, S.STONE, along_x(PAD_Z1), -PAD_HW, PAD_HW, BOTTOM, SILL, (0, 0, 1))
    # Lábio de granito do meio-fio, um dedo para fora no alto das faces
    for sx in (-1, 1):
        xa, xc = sorted((sx * PAD_HW, sx * (PAD_HW + 0.03)))
        b.box(S.GRANITE, (xa, SILL - 0.12, ZO), (xc, SILL, PAD_Z1 + 0.03), along='z', faces=('X' if sx > 0 else 'x') + 'yYZ')
    b.box(S.GRANITE, (-PAD_HW - 0.03, SILL - 0.12, PAD_Z1), (PAD_HW + 0.03, SILL, PAD_Z1 + 0.03), along='x', faces='xXyYZ')
    with b.details():
        # Blocos gastos e fora do prumo (só nas faces de lado; o topo fica plano)
        for sx in (-1, 1):
            proud_blocks(b, rng, along_z(sx * PAD_HW), (sx, 0, 0), ZO + 0.3, PAD_Z1 - 0.2, -1.0, 0.0, 1)
        proud_blocks(b, rng, along_x(PAD_Z1), (0, 0, 1), -PAD_HW + 0.1, PAD_HW - 0.1, -1.0, 0.0, 1)
        crack(b, rng, along_z(PAD_HW + 0.031), (1, 0, 0), 4.6, SILL - 0.13, -0.6)
        # Vida da maré: cracas, algas penduradas da borda e lodo no topo
        sides = [(along_z(-PAD_HW - 0.001), ZO + 0.1, PAD_Z1 - 0.1, (-1, 0, 0)),
                 (along_z(PAD_HW + 0.001), ZO + 0.1, PAD_Z1 - 0.1, (1, 0, 0)),
                 (along_x(PAD_Z1 + 0.001), -PAD_HW + 0.1, PAD_HW - 0.1, (0, 0, 1))]
        for P, u0, u1, n in sides:
            barnacles(b, rng, P, n, u0, u1, DIG + 0.05, SILL - 0.16, int((u1 - u0) * 7), bias=1.4)
            for _ in range(int((u1 - u0) * 2)):
                weed(b, rng, P(rng.uniform(u0 + 0.1, u1 - 0.1), SILL - 0.13), n, rng.uniform(0.2, 0.4),
                     rng.uniform(0.05, 0.08))
        for _ in range(4):
            x, z = rng.uniform(-PAD_HW + 0.3, PAD_HW - 0.3), rng.uniform(ZO + 0.5, PAD_Z1 - 0.3)
            patch(b, rng, S.EARTH, (x, SILL, z), (0, 1, 0), rng.uniform(0.15, 0.3), k=7, lift=0.006)


def salt_line(b, rng, P, n, u0, u1, step=0.35, rise=(0.035, 0.085)):
    """A marca da maré alta: fita clara de sal e calcário logo acima de +0,80, de borda de cima irregular."""
    n = Vector(n)
    k = max(1, int((u1 - u0) / step))
    us = [u0 + (u1 - u0) * i / k for i in range(k + 1)]
    tops = [TIDE_HIGH + rng.uniform(*rise) for _ in us]
    for i in range(k):
        a, c = us[i], us[i + 1]
        b.quad(S.PLASTER, [P(a, TIDE_HIGH - 0.012) + n * 0.003, P(c, TIDE_HIGH - 0.012) + n * 0.003,
                           P(c, tops[i + 1]) + n * 0.003, P(a, tops[i]) + n * 0.003], out=n)


def tidal_life(b, rng):
    """Cracas e algas da faixa da maré: por fora acima da ilhota e por dentro do piso até a linha."""
    with b.details():
        top = TIDE_HIGH - 0.02
        # Por fora: a faixa visível entre o lodo e a linha da maré alta
        outer = [(along_x(ZO + 0.001), -XO, -PAD_HW - 0.05, (0, 0, 1)), (along_x(ZO + 0.001), PAD_HW + 0.05, XO, (0, 0, 1)),
                 (along_x(-ZO - 0.001), -XO, XO, (0, 0, -1)), (along_z(-XO - 0.001), -ZO, ZO, (-1, 0, 0)),
                 (along_z(XO + 0.001), -ZO, ZO, (1, 0, 0))]
        for P, u0, u1, n in outer:
            salt_line(b, rng, P, n, u0, u1, rise=(0.02, 0.05))
            barnacles(b, rng, P, n, u0 + 0.15, u1 - 0.15, DIG + 0.1, top, int((u1 - u0) * 4.5), bias=1.3)
            for _ in range(int((u1 - u0) * 1.2)):
                weed(b, rng, P(rng.uniform(u0 + 0.2, u1 - 0.2), TIDE_HIGH - rng.uniform(0.0, 0.08)), n,
                     rng.uniform(0.18, 0.3), rng.uniform(0.05, 0.08))
        # Por dentro: do piso até a linha
        inner = [(along_x(ZB + 0.001), -XI, -DAIS[2] - 0.05, (0, 0, 1)), (along_x(ZB + 0.001), DAIS[2] + 0.05, XI, (0, 0, 1)),
                 (along_z(-XI + 0.001), ZB, ZF, (1, 0, 0)), (along_z(XI - 0.001), ZB, 1.0, (-1, 0, 0)),
                 (along_x(ZF - 0.001), -XI, -STAIR_W / 2 - 0.05, (0, 0, -1)),
                 (along_x(ZF - 0.001), STAIR_W / 2 + 0.05, XI, (0, 0, -1))]
        x0, x1, _, _, depth = NICHE
        for P, u0, u1, n in [(along_x(ZB + 0.001), -XI, x0 - 0.15, (0, 0, 1)), (along_x(ZB + 0.001), x1 + 0.15, XI, (0, 0, 1)),
                             (along_x(ZB - depth + 0.001), x0, x1, (0, 0, 1)), (along_z(XI - 0.001), 1.0, ZF, (-1, 0, 0))]:
            salt_line(b, rng, P, n, u0, u1)
        for P, u0, u1, n in inner:
            if P(0, 0).z != ZB + 0.001:
                salt_line(b, rng, P, n, u0, u1)
            barnacles(b, rng, P, n, u0 + 0.1, u1 - 0.1, FLOOR + 0.05, top, int((u1 - u0) * 5.5), bias=1.6)
            for _ in range(int((u1 - u0) * 2.4)):
                weed(b, rng, P(rng.uniform(u0 + 0.1, u1 - 0.1), TIDE_HIGH - rng.uniform(0.0, 0.1)), n,
                     rng.uniform(0.25, 0.5), rng.uniform(0.05, 0.09))
        # Nos espelhos dos degraus de baixo e na frente do altar
        for i in range(2, STAIR_N):
            z = STAIR_TOP - i * STAIR_RUN
            y = SILL - i * (SILL - FLOOR) / STAIR_N
            barnacles(b, rng, along_x(z - 0.001), (0, 0, -1), -STAIR_W / 2 + 0.06, STAIR_W / 2 - 0.06, FLOOR + 0.03,
                      y - 0.03, 4, size=(0.014, 0.024))
        barnacles(b, rng, along_x(DAIS[3] + 0.001), (0, 0, 1), DAIS[0] + 0.1, DAIS[2] - 0.1, FLOOR + 0.03, DAIS[4] - 0.04,
                  7, size=(0.014, 0.026))
        # Lodo no piso: manchas fora do caminho
        for _ in range(10):
            x = rng.choice((rng.uniform(-XI + 0.2, -0.6), rng.uniform(0.6, XI - 0.2)))
            z = rng.uniform(ZB + 0.8, ZF - 0.3)
            patch(b, rng, S.EARTH, (x, FLOOR, z), (0, 1, 0), rng.uniform(0.2, 0.42), k=8, lift=0.008)


def build_cellar():
    rng = random.Random(41)
    b = Building('sunken-cellar')
    walls(b)
    quoins(b, rng)
    weathering(b, rng)
    door_frame(b, rng)
    stairs(b)
    floor_and_altar(b, rng)
    niche_stone(b, rng)
    fallen_door(b, rng)
    rubble(b, rng)
    roof(b, rng)
    landing(b, rng)
    tidal_life(b, rng)
    return b


# =================== baú ===================
def build_chest():
    rng = random.Random(7)
    b = Building('sunken-cellar-chest')
    hx, hz = CW / 2, CD / 2
    y0, y1 = FOOT_H, BODY_TOP
    t = WALL_T
    # Pés (duas sapatas de madeira escura de lado a lado)
    for sz in (-1, 1):
        z0, z1 = sorted((sz * (hz - 0.02), sz * (hz - 0.1)))
        b.box(S.DARK, (-hx + 0.02, 0, z0), (hx - 0.02, y0, z1), along='x', faces='xXzZY')
    # Corpo laqueado: por fora, a borda de cima e por dentro (escuro)
    b.box(S.LACQUER, (-hx, y0, -hz), (hx, y1, hz), along='x', faces='xXzZy')
    rim = [((-hx, -hz), (hx, -hz + t)), ((-hx, hz - t), (hx, hz)), ((-hx, -hz + t), (-hx + t, hz - t)),
           ((hx - t, -hz + t), (hx, hz - t))]
    for (xa, za), (xc, zc) in rim:
        b.quad(S.LACQUER, [(xa, y1, za), (xc, y1, za), (xc, y1, zc), (xa, y1, zc)], out=(0, 1, 0))
    yi = y0 + 0.03
    b.box(S.DARK, (-hx + t, yi, -hz + t), (hx - t, y1, hz - t), along='x', faces='y')
    for f, out in (('x', (1, 0, 0)), ('X', (-1, 0, 0)), ('z', (0, 0, 1)), ('Z', (0, 0, -1))):
        lo, hi = (-hx + t, yi, -hz + t), (hx - t, y1, hz - t)
        pts = {'x': [(lo[0], lo[1], lo[2]), (lo[0], lo[1], hi[2]), (lo[0], hi[1], hi[2]), (lo[0], hi[1], lo[2])],
               'X': [(hi[0], lo[1], lo[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (hi[0], hi[1], lo[2])],
               'z': [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2])],
               'Z': [(lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]}[f]
        b.quad(S.DARK, pts, out=out)
    # Ferragens do corpo: cantoneiras nas quinas de pé, cinta de baixo, espelho da fechadura e alças
    e = 0.006
    for sx in (-1, 1):
        for sz in (-1, 1):
            xa, xc = sorted((sx * hx, sx * (hx - 0.09)))
            za, zc = sorted((sz * hz, sz * (hz - 0.09)))
            b.box(S.BRONZE, (xa, y0 - 0.005, sz * hz if sz < 0 else sz * hz), (xc, y1 - 0.005, sz * (hz + e)),
                  faces=('Z' if sz > 0 else 'z') + 'xXY')
            b.box(S.BRONZE, (sx * hx if sx < 0 else sx * hx, y0 - 0.005, za), (sx * (hx + e), y1 - 0.005, zc),
                  faces=('X' if sx > 0 else 'x') + 'zZY')
    yb0, yb1 = y0 + 0.03, y0 + 0.07
    b.box(S.BRONZE, (-hx - e, yb0, -hz - e), (hx + e, yb1, hz + e), along='x', faces='xXzZyY')
    # Espelho da fechadura (frente, no alto do corpo) e o furo
    lock_c = Vector((0, y1 - 0.07, hz + 0.004))
    AD.extrude(b, S.BRONZE, [(0.075 * math.cos(2 * math.pi * k / 8 + math.pi / 8), 0.065 * math.sin(2 * math.pi * k / 8 + math.pi / 8))
                             for k in range(8)], lock_c, (1, 0, 0), (0, 1, 0), 0.008)
    b.quad(S.DARK, [(-0.008, y1 - 0.1, hz + 0.0085), (0.008, y1 - 0.1, hz + 0.0085), (0.008, y1 - 0.05, hz + 0.0085),
                    (-0.008, y1 - 0.05, hz + 0.0085)], out=(0, 0, 1))
    # Alças de argola dos lados
    for sx in (-1, 1):
        xp = sx * (hx + 0.006)
        b.box(S.BRONZE, (min(xp, sx * hx), y1 - 0.13, -0.06), (max(xp, sx * hx), y1 - 0.07, 0.06), faces=('X' if sx > 0 else 'x') + 'yYzZ')
        ring = [(sx * (hx + 0.025), y1 - 0.12 - 0.07 * math.sin(math.pi * k / 8), 0.09 * math.cos(math.pi * k / 8))
                for k in range(9)]
        AD.rope(b, S.BRONZE, ring, 0.009, n=4)
    # Cracas e alga no pé do corpo
    for _ in range(5):
        u = rng.uniform(-hx + 0.08, hx - 0.08)
        barnacle(b, rng, (u, rng.uniform(y0 + 0.02, y0 + 0.1), hz + 0.001), (0, 0, 1), rng.uniform(0.01, 0.018))
    for _ in range(4):
        u = rng.uniform(-hz + 0.08, hz - 0.08)
        barnacle(b, rng, (hx + 0.001, rng.uniform(y0 + 0.02, y0 + 0.12), u), (1, 0, 0), rng.uniform(0.01, 0.018))

    # Tampa: nó à parte que gira na dobradiça de trás
    with b.node('lid'):
        lx, lz = hx + LID_OVER, hz + LID_OVER
        ya, yb = y1, LID_TOP - 0.05
        b.box(S.LACQUER, (-lx, ya, -lz), (lx, yb, lz), along='x', faces='xXzZ')
        b.box(S.DARK, (-lx, ya, -lz), (lx, yb, lz), along='x', faces='y')
        # topo abaulado: degrau chanfrado até o tampo
        k = 0.06
        top = [(-lx + k, LID_TOP, -lz + k), (lx - k, LID_TOP, -lz + k), (lx - k, LID_TOP, lz - k), (-lx + k, LID_TOP, lz - k)]
        low = [(-lx, yb, -lz), (lx, yb, -lz), (lx, yb, lz), (-lx, yb, lz)]
        outs = [(0, 1, -1), (1, 1, 0), (0, 1, 1), (-1, 1, 0)]
        for i in range(4):
            j = (i + 1) % 4
            b.quad(S.LACQUER, [low[i], low[j], top[j], top[i]], out=outs[i])
        b.quad(S.LACQUER, top, out=(0, 1, 0))
        # Ferragens da tampa: cantoneiras dobradas por cima, a cinta da frente e o ferrolho
        for sx in (-1, 1):
            for sz in (-1, 1):
                xa, xc = sorted((sx * (lx + e), sx * (lx - 0.1)))
                za, zc = sorted((sz * (lz + e), sz * (lz - 0.1)))
                b.box(S.BRONZE, (xa, ya + 0.01, za), (xc, yb + 0.004, zc), faces='xXzZY')
        b.box(S.BRONZE, (-0.05, ya - 0.002, lz), (0.05, yb, lz + 0.008), faces='xXyYZ')
        b.box(S.BRONZE, (-0.025, ya - 0.06, lz + 0.004), (0.025, ya + 0.01, lz + 0.012), faces='xXyYZ')
        # Dobradiças de trás
        for x in (-0.24, 0.24):
            b.box(S.BRONZE, (x - 0.04, ya - 0.05, -lz - e), (x + 0.04, yb, -lz), faces='xXyYz')
    b.col_box((-hx - 0.01, 0, -hz - 0.01), (hx + 0.01, LID_TOP, hz + 0.01))
    return b


# =================== prévia ===================
GAP = 4.0


def placed(pieces, i, gap=GAP):
    """Onde finish() põe a peça `i` na prévia, relativo à primeira (para os closes)."""
    lo0, hi0 = _bounds([pieces[0]], [Vector()])
    x = hi0.x + gap
    for p in pieces[1:i]:
        lo, hi = _bounds([p], [Vector()])
        x += hi.x - lo.x + gap
    lo, hi = _bounds([pieces[i]], [Vector()])
    return Vector((x - lo.x, 0, hi0.z - hi.z))


def island_in_preview():
    """
    Só na prévia (o .glb já saiu): o terreno como o jogo vai deixar (grade de 2 m, ilhota em +0,45 e
    rebaixado a -1,0 em volta da planta, com a vala na frente da porta), para ver o porão como no jogo.
    """
    import bpy
    from lib import preview
    from lib.mesh import to_bl

    setup = preview.setup_scene

    def with_island(*args, **kw):
        setup(*args, **kw)
        cellar = bpy.data.objects['sunken-cellar']
        xs, zs = list(range(-6, 7, 2)), list(range(-7, 10, 2))
        verts = [to_bl((x, DIG if abs(x) <= 2.2 and abs(z) <= 3.1 else SILL - 0.005, z)) for z in zs for x in xs]
        nx = len(xs)
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
                 for j in range(len(zs) - 1) for i in range(nx - 1)]
        mesh = bpy.data.meshes.new('preview-island')
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(preview.flat_material('preview-island', (0.2, 0.17, 0.12)))
        obj = bpy.data.objects.new('preview-island', mesh)
        obj.location = cellar.location
        bpy.context.scene.collection.objects.link(obj)

    preview.setup_scene = with_island


def extra_shots(chest_at):
    """
    Closes que finish() não faz: cortes com o plano de recorte da câmera (o interior visto da porta e
    a escada de lado, sem sombra do sol, como o jogo mostra o lado de dentro) e o baú aberto.
    """
    import bpy
    from lib import preview
    from lib.mesh import to_bl

    scene = bpy.context.scene
    cam = scene.camera
    objs = bpy.data.objects
    hide = [o for o in objs if o.name.endswith('_col')]
    fig = objs.get('scale-figure')
    cellar = objs['sunken-cellar']
    off = Vector((cellar.location.x, cellar.location.z, -cellar.location.y))   # Blender -> jogo
    lights = [o for o in objs if o.type == 'LIGHT']
    lid = objs['sunken-cellar-chest_lid']
    out = os.path.join(ROOT, 'docs', 'previews')

    def shot(name, az, el, center, size, cut=None, res=(900, 700), figure_at=None, extra_hide=()):
        c = Vector(center) + off
        cam.data.clip_start = 0.1 if cut is None else 200 - cut
        if fig and figure_at is not None:
            fig.location = to_bl(Vector(figure_at) + off)
        hidden = list(hide) + list(extra_hide) + ([fig] if fig and figure_at is None else [])
        preview.render_grid(os.path.join(out, f'sunken-cellar-{name}.png'),
                            [dict(az=az, el=el, center=to_bl(c), size=size, hide=hidden)], cols=1, res=res)
        cam.data.clip_start = 0.1

    chest = objs['sunken-cellar-chest']
    chest_home = chest.location.copy()
    island = objs.get('preview-island')
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Cortes: sem sombra do sol e sem as faces de costas (o lado de fora da parede cortada)
        for light in lights:
            light.data.use_shadow = False
        for mat in bpy.data.materials:
            mat.use_backface_culling = True
        chest.location = to_bl(Vector(CHEST_AT) + off)
        bpy.context.view_layer.update()
        # Interior visto da porta: o plano corta a parede da frente
        shot('interior', 0, 5, (0.0, 0.75, -0.5), 5.0, cut=2.85, figure_at=(-0.75, FLOOR, -1.2),
             extra_hide=[island] if island else [])
        # Corte de lado pela escada, com a Nagi no alto da escada
        shot('stairs', 90, 4, (0.0, 0.75, 0.3), 7.2, cut=0.62, figure_at=(0.0, SILL, STAIR_TOP + 0.1))
        for light in lights:
            light.data.use_shadow = True
        for mat in bpy.data.materials:
            mat.use_backface_culling = False
        chest.location = chest_home
        bpy.context.view_layer.update()
        # Baú aberto
        h = Vector(to_bl(HINGE))
        lid.matrix_basis = Matrix.Translation(h) @ Matrix.Rotation(math.radians(-100), 4, 'X') @ Matrix.Translation(-h)
        bpy.context.view_layer.update()
        shot('chest-open', 30, 22, tuple(chest_at + Vector((0, 0.3, 0))), 1.5)
        lid.matrix_basis = Matrix.Identity(4)


if __name__ == '__main__':
    pieces = [build_cellar(), build_chest()]
    chest_at = placed(pieces, 1)
    island_in_preview()
    CLOSE = [
        ('entrance', dict(az=18, el=8, center=(0.0, 1.5, 2.9), size=4.2)),
        ('waterline', dict(az=-55, el=6, center=(-2.4, 0.3, 2.0), size=3.2)),
        ('landing', dict(az=35, el=22, center=(0.0, 0.2, 4.0), size=6.0)),
        ('roof', dict(az=35, el=45, center=(0.0, 2.5, -0.3), size=7.0)),
        ('chest', dict(az=30, el=22, center=tuple(chest_at + Vector((0, 0.3, 0))), size=1.5)),
    ]
    finish(pieces, name='sunken-cellar', budget=7000, gap=GAP, sunk=['sunken-cellar'], closeups=CLOSE,
           ao_ground={'sunken-cellar': GROUND, 'sunken-cellar-chest': [(-1.2, -1.2, 1.2, 1.2, -0.01)]}, tint=tint)
    extra_shots(chest_at)
    for p in pieces:
        limit = 7000 if p.name == 'sunken-cellar' else 900
        if p.triangles > limit:
            print(f'SUNKEN_CELLAR AVISO peca={p.name} passou do orcamento: {p.triangles} > {limit} triangulos')
    print(f'SUNKEN_CELLAR medidas: soleira={SILL} piso={FLOOR} vao={2 * DOOR_HW:.2f}x{CEIL - SILL:.2f} '
          f'teto={CEIL}..{ROOF} escada={STAIR_N} degraus de {(SILL - FLOOR) / STAIR_N:.2f}x{STAIR_RUN} '
          f'pe_da_escada_z={STAIR_FOOT:.2f} lage_cedida_baixo={SAG_LOW:.2f} bau={CHEST_AT}')
