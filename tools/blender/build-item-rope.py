"""
Corda: um rolo de corda de palha de arroz torcida, de três pernas, com uns 2 cm de grossura,
enrolado em espiral achatada de três voltas (uns 25 cm de lado a lado), deitado no chão. A ponta de
dentro fica arrematada; a de fora sai do rolo, faz uma curva e acaba solta e desfiada, com os fios
de palha abertos.

A corda é um tubo só, dividido em trechos que pegam cada um seu pedaço do atlas (um tubo inteiro
num pedaço só esticaria a textura ao longo dos mais de 1,5 m de corda). Os anéis de todos os
trechos usam o mesmo referencial (a lateral e o "para cima" da corda), por isso as pernas torcidas
continuam de um trecho para o outro sem emenda. As pernas e os sulcos entre elas são relevo fino
(normal map) e pintura; os fios de palha, riscos ao longo de cada perna.

No jogo: no chão, o rolo deitado; na mão, a Nagi o segura por um lado, pela volta de fora.

Rodar:  npm run assets:build -- item-rope
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, smoothstep, srgb  # noqa: E402
from lib.mesh import ring  # noqa: E402
from lib.surface import Surface  # noqa: E402
from lib.textures import fbm2  # noqa: E402

RR = 0.0102              # raio da corda
PITCH = 0.0208           # distância entre as voltas (encostadas)
TURNS = 3.0
R_OUT = 0.125 - RR       # a volta de fora (o rolo tem ~25 cm)
R_IN = R_OUT - PITCH * TURNS
LAY = 0.066              # passo da torção: uma perna dá a volta na corda a cada 6,6 cm
TAIL_ANGLE = 0.62        # quanto a ponta de fora ainda anda (radianos) enquanto se solta do rolo
FRAY = 0.035             # os últimos centímetros, desfiados
SEGMENTS = 14

STRAW = srgb('#b29862')
STRAW_LIGHT = srgb('#d0b981')
STRAW_DARK = srgb('#7e6942')
GROOVE = srgb('#4b3d26')
DIRT = srgb('#5d5035')


# ---------------------------------------------------------------- o caminho


def _raw(phi):
    """Ponto da linha central no ângulo `phi` (0 = ponta de dentro). Espiral de Arquimedes deitada;
    depois da última volta a ponta se abre para fora."""
    phi = np.asarray(phi, float)
    r = R_IN + PITCH * phi / (2 * np.pi)
    end = 2 * np.pi * TURNS
    extra = np.maximum(phi - end, 0.0)
    r = r + 0.09 * extra ** 2
    a = phi + 0.6
    x, z = r * np.cos(a), r * np.sin(a)
    # a corda não fica perfeitamente chata: sobe e desce uns milímetros
    y = RR + 0.0012 * (1 + np.sin(phi * 2.3 + 1.0)) * np.minimum(1.0, extra * 3 + 0.4)
    return np.stack([x, y, z], axis=-1)


_ALL = _raw(np.linspace(0.0, 2 * np.pi * TURNS + TAIL_ANGLE, 4000))
SHIFT = np.array([(_ALL[:, 0].min() + _ALL[:, 0].max()) / 2, 0.0, (_ALL[:, 2].min() + _ALL[:, 2].max()) / 2 + 0.0129])
# (os 1,3 cm a mais em z: os fios da ponta desfiada passam da linha central)


def centerline(phi):
    """A espiral, com o rolo inteiro (ponta solta incluída) centrado em x e z."""
    return _raw(phi) - SHIFT


def sample_path(n=4000):
    phi = np.linspace(0.0, 2 * np.pi * TURNS + TAIL_ANGLE, n)
    pts = centerline(phi)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=-1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    return phi, pts, s


PHI, PTS, ARC = sample_path()
LENGTH = ARC[-1]


def at(s):
    """Ponto e tangente na distância `s` ao longo da corda."""
    p = np.stack([np.interp(s, ARC, PTS[:, k]) for k in range(3)], axis=-1)
    d = 0.002
    q0 = np.stack([np.interp(max(s - d, 0), ARC, PTS[:, k]) for k in range(3)], axis=-1)
    q1 = np.stack([np.interp(min(s + d, LENGTH), ARC, PTS[:, k]) for k in range(3)], axis=-1)
    t = q1 - q0
    return p, t / np.linalg.norm(t)


def frame(t):
    up = np.array([0.0, 1.0, 0.0])
    side = np.cross(t, up)
    side /= np.linalg.norm(side)
    front = np.cross(side, t)
    return side, front / np.linalg.norm(front)


def radius(s):
    """A ponta desfiada abre um pouco; a de dentro afina no arremate."""
    flare = 0.16 * smoothstep(LENGTH - FRAY, LENGTH, s)
    tuck = 0.12 * (1 - smoothstep(0.0, 0.03, s))
    return RR * (1 + flare - tuck)


# ---------------------------------------------------------------- pintura e relevo


def strands(U, s):
    """Fase das pernas (3 por volta, torcidas ao longo da corda) e o quanto estamos no alto de uma."""
    th = 2 * np.pi * U + np.pi
    a = 1.5 * th - np.pi * s / LAY * 1.5
    crown = np.abs(np.cos(a))
    return a, crown


def straw_streaks(a, s, seed=0):
    """Fios de palha: riscos ao longo de cada perna (variam muito através dela, pouco ao longo)."""
    return fbm2(a * 4.0, s * 20.0, 3, seed=seed)


def make_paint(s0, length):
    def paint(U, V, P):
        s = s0 + V * length
        a, crown = strands(U, s)
        streak = straw_streaks(a, s, seed=3)
        col = mix(STRAW_DARK, STRAW, smoothstep(-0.5, 0.3, streak))
        col = mix(col, STRAW_LIGHT, smoothstep(0.25, 0.6, streak) * 0.7)
        # tom geral variando pelo rolo (palha de lotes diferentes, sol)
        col = col * (0.9 + 0.12 * fbm3(P, 25, 2, seed=4))[..., None]
        # cada perna num tom um pouco diferente (palha torcida de feixes diferentes)
        idx = np.mod(np.floor((a + np.pi / 2) / np.pi), 3)
        col = col * np.choose(idx.astype(int), [0.97, 1.05, 0.92])[..., None]
        # sulco entre as pernas: escuro
        col = mix(GROOVE, col, smoothstep(0.02, 0.4, crown))
        # sujeira embaixo, onde a corda encosta no chão
        low = 1 - smoothstep(0.003, 0.009, P[..., 1])
        col = mix(col, DIRT, low * 0.5 * smoothstep(-0.2, 0.4, fbm3(P, 90, 2, seed=5)))
        # a ponta desfiada: palha mais clara e solta
        fray = smoothstep(LENGTH - FRAY, LENGTH, s)
        col = mix(col, STRAW_LIGHT, fray * 0.35 * smoothstep(0.0, 0.6, streak))
        return col
    return paint


def make_micro(s0, length):
    def micro(U, V, P):
        s = s0 + V * length
        a, crown = strands(U, s)
        relief = 0.0011 * np.sqrt(crown)
        streak = straw_streaks(a, s, seed=3)
        return relief + 0.00018 * streak + 0.00008 * fbm3(P, 700, 2, seed=6)
    return micro


def fiber_paint(U, V, P):
    streak = fbm2(U * 6.0, V * 2.0, 2, (6, None), seed=11)
    col = mix(STRAW, STRAW_LIGHT, smoothstep(-0.4, 0.4, streak))
    return col * (0.85 + 0.15 * V)[..., None]


# ---------------------------------------------------------------- montagem


def build():
    it = Item('rope', tex=512, grid=8)
    rows = 6
    seg_len = LENGTH / SEGMENTS
    for k in range(SEGMENTS):
        s0 = k * seg_len
        rings = []
        for j in range(rows + 1):
            s = s0 + seg_len * j / rows
            p, t = at(s)
            side, front = frame(t)
            r = radius(s)
            rings.append(ring(tuple(p), r, r, u_axis=tuple(side), f_axis=tuple(front)))
        surf = Surface(rings, it.rect((2, 2)), 8, rows, micro=make_micro(s0, seg_len),
                       cap_start=(0.004 if k == 0 else False), cap_end=(0.002 if k == SEGMENTS - 1 else False))
        it.add(surf, make_paint(s0, seg_len))

    # Fios soltos na ponta: saem de dentro da ponta, se abrem e caem até o chão
    p_end, t_end = at(LENGTH - 0.004)
    side, front = frame(t_end)
    rng = np.random.default_rng(5)
    for i in range(7):
        ang = 2 * np.pi * i / 7 + rng.uniform(-0.3, 0.3)
        spread = rng.uniform(0.5, 1.1)
        length = rng.uniform(0.022, 0.04)
        off = (side * math.sin(ang) + front * math.cos(ang)) * RR * 0.55
        out = (side * math.sin(ang) + front * math.cos(ang)) * spread
        pts = []
        for j, f in enumerate((0.0, 0.35, 0.7, 1.0)):
            q = p_end + off + t_end * length * f + out * length * f * f * 0.6
            q[1] = max(q[1] - 0.006 * f * f, 0.0012)      # a palha cai para o chão
            pts.append(tuple(q))
        it.tube(pts, [0.0032, 0.0026, 0.0018, 0.0008], fiber_paint, cols=4, rows=3, flat=0.0011,
                ref=(0, 1, 0), caps=True)

    # A mão pega o rolo pelo lado, na volta de fora (do lado oposto à ponta solta)
    phi_grip = 2 * np.pi * TURNS - np.pi
    grip = centerline(phi_grip)
    return it, grip


item, grip = build()
finish(item, grip=tuple(float(x) for x in grip), icon=dict(az=20, el=50), budget=1800)
