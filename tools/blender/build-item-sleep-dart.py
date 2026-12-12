"""
Dardo de sono: uma zarabatana curta de bambu seco (fukidake, uns 35 cm, três nós à mostra, as duas
pontas cortadas mostrando o furo, e o bocal enrolado com cordão) e, ao lado, dois dardos (fukiya, uns
10 cm): agulha de ferro e um cone de papel washi enrolado na traseira, que veda o furo no sopro. Um dos
dardos tem a ponta escurecida de veneno.
No chão tudo fica deitado ao longo de x, os dardos com o cone no chão e a agulha pousada na ponta; no
ícone, na diagonal. A mão segura a zarabatana pelo meio.

Rodar:  npm run assets:build -- item-sleep-dart
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, fbm3, finish, mix, noise3, smoothstep, srgb  # noqa: E402

# Zarabatana
HALF = 0.175         # meio comprimento
RO = 0.0105          # raio de fora
RI = 0.0060          # raio do furo
GZ = -0.0206          # posição em z (os dardos ficam na frente)
NODES = (-0.112, -0.004, 0.104)
WRAP = (-HALF + 0.008, -HALF + 0.034)   # cordão do bocal

# Dardo
NEEDLE = 0.064       # comprimento da agulha à mostra
CONE = 0.038         # comprimento do cone de papel
RN = 0.0010          # raio da agulha
RC = 0.0066          # raio da boca do cone

BAMBOO = srgb('#b8a066')
BAMBOO_LIGHT = srgb('#cfba82')
BAMBOO_DARK = srgb('#7e6a3e')
NODE = srgb('#6a5530')
BORE = srgb('#1c1712')
CUT = srgb('#d3bf8c')
CORD = srgb('#3a2c22')
CORD_LIGHT = srgb('#64503c')
IRON = srgb('#4e4c48')
IRON_LIGHT = srgb('#8f8c84')
POISON = srgb('#1d2318')
WASHI = srgb('#f2ead6')
WASHI_SHADE = srgb('#cbbe9f')
THREAD = srgb('#8c3b22')


def rows_for(profile, axis_index, per_segment):
    """Fileiras da malha (v de 0 a 1) caindo em cada ponto do perfil, com `per_segment` no meio de cada trecho."""
    arc = [0.0]
    for a, b in zip(profile, profile[1:]):
        arc.append(arc[-1] + max(math.hypot(b[axis_index] - a[axis_index], b[0] - a[0]), 1e-6))
    ts = np.array(arc) / arc[-1]
    out = [0.0]
    for t0, t1, n in zip(ts, ts[1:], per_segment):
        out += list(np.linspace(t0, t1, n + 1)[1:])
    return out


# ---------------------------------------------------------------- zarabatana


def node_mask(x, width=0.0024):
    m = np.zeros_like(x)
    for n in NODES:
        m = np.maximum(m, 1 - smoothstep(width * 0.4, width, np.abs(x - n)))
    return m


def blowgun_disp(U, V, P):
    """Leve ovalização e torção do colmo, para ele não parecer torneado."""
    return 0.00025 * noise3(P * np.array([0.15, 1.0, 1.0]), 60, seed=4)


def blowgun_micro(U, V, P):
    x = P[..., 0]
    fiber = 0.00004 * noise3(P * np.array([0.04, 1.0, 1.0]), 2500, seed=5)
    wrap = np.mod(U + x / 0.0026, 1.0)
    on_wrap = smoothstep(WRAP[0] - 0.0005, WRAP[0], x) * (1 - smoothstep(WRAP[1], WRAP[1] + 0.0005, x))
    return fiber * (1 - on_wrap) + 0.00045 * np.sin(np.pi * wrap) * on_wrap


def blowgun_paint(U, V, P):
    x = P[..., 0]
    r = np.hypot(P[..., 1] - RO, P[..., 2] - GZ)
    # Casca: fibras ao longo do colmo (ruído esticado em x), manchas de idade, mais escura perto dos nós
    fiber = noise3(P * np.array([0.04, 1.0, 1.0]), 2500, seed=5)
    col = mix(BAMBOO, BAMBOO_LIGHT, smoothstep(-0.2, 0.7, fbm3(P * np.array([0.25, 1.0, 1.0]), 300, 3, seed=1)))
    col = col * (0.94 + 0.07 * fiber)[..., None]
    age = smoothstep(0.25, 0.7, fbm3(P, 120, 3, seed=2))
    col = mix(col, BAMBOO_DARK, age * 0.45)
    near_node = np.zeros_like(x)
    for n in NODES:
        near_node = np.maximum(near_node, 1 - smoothstep(0.003, 0.016, np.abs(x - n)))
    col = mix(col, BAMBOO_DARK, near_node * 0.35)
    ring = node_mask(x)
    col = mix(col, NODE, ring * 0.85)
    col = mix(col, BAMBOO_LIGHT, (1 - smoothstep(0.0, 0.0005, np.abs(np.abs(x - np.array(NODES)[:, None, None]).min(axis=0) - 0.0024))) * 0.5)
    # Cordão do bocal
    wrap = np.mod(U + x / 0.0026, 1.0)
    crown = np.sin(np.pi * wrap)
    cord = mix(CORD * 0.5, CORD, smoothstep(0.0, 0.5, crown))
    cord = mix(cord, CORD_LIGHT, smoothstep(0.6, 1.0, crown) * 0.6)
    on_wrap = smoothstep(WRAP[0] - 0.0004, WRAP[0], x) * (1 - smoothstep(WRAP[1], WRAP[1] + 0.0004, x))
    col = mix(col, cord, on_wrap)
    # As pontas cortadas: a parede (anel claro) e o furo escuro
    end = smoothstep(HALF - 0.0004, HALF, np.abs(x))
    col = mix(col, CUT * (0.9 + 0.1 * noise3(P, 3000, seed=9))[..., None], end)
    bore = 1 - smoothstep(RI + 0.0003, RI + 0.0008, r)
    return mix(col, BORE, bore)


# ---------------------------------------------------------------- dardos


def dart_axis(back, yaw):
    """Base do dardo: ponto da boca do cone (no chão) e direção para a ponta, que desce até encostar."""
    length = NEEDLE + CONE
    tilt = math.asin((RC - RN) / length)
    d = np.array([math.cos(yaw) * math.cos(tilt), -math.sin(tilt), math.sin(yaw) * math.cos(tilt)])
    return np.array(back), d


def dart_paint(back, d, poisoned):
    back = np.asarray(back)

    def paint(U, V, P):
        s = np.sum((P - back) * d, axis=-1)          # distância ao longo do dardo, a partir da boca do cone
        iron = mix(IRON, IRON_LIGHT, smoothstep(0.3, 1.0, noise3(P, 2000, seed=3)) * 0.5)
        if poisoned:
            tip = smoothstep(CONE + NEEDLE * 0.62, CONE + NEEDLE * 0.7, s + 0.002 * noise3(P, 900, seed=8))
            iron = mix(iron, POISON, tip)
        # Papel enrolado em espiral (as voltas aparecem como faixas mais escuras)
        turn = np.mod(U * 1.0 + s / 0.009, 1.0)
        paper = mix(WASHI_SHADE, WASHI, smoothstep(0.0, 0.18, turn))
        paper = paper * (0.95 + 0.06 * noise3(P, 1500, seed=11))[..., None]
        # Linha vermelha que amarra o cone na agulha
        thread = smoothstep(CONE - 0.0045, CONE - 0.004, s) * (1 - smoothstep(CONE - 0.0012, CONE - 0.0007, s))
        paper = mix(paper, THREAD, thread)
        # A boca do cone, oca
        mouth = 1 - smoothstep(0.0003, 0.0012, s)
        paper = mix(paper, BORE * 2.0, mouth)
        return mix(paper, iron, smoothstep(CONE - 0.0004, CONE + 0.0004, s))

    return paint


def dart_micro(back, d):
    back = np.asarray(back)

    def micro(U, V, P):
        s = np.sum((P - back) * d, axis=-1)
        turn = np.mod(U + s / 0.009, 1.0)
        return 0.00012 * smoothstep(0.0, 0.18, turn) * (1 - smoothstep(CONE - 0.001, CONE, s))

    return micro


def dart(it, back, yaw, poisoned):
    back, d = dart_axis(back, yaw)
    # (distância a partir da boca do cone, raio)
    prof = [(-0.0004, RC * 0.80), (0.0, RC), (0.006, RC * 0.86), (CONE * 0.5, RC * 0.5), (CONE - 0.004, RN * 2.2),
            (CONE, RN * 1.4), (CONE + 0.001, RN), (CONE + NEEDLE - 0.012, RN), (CONE + NEEDLE - 0.003, RN * 0.6),
            (CONE + NEEDLE, RN * 0.12)]
    pts = [tuple(back + d * s) for s, _ in prof]
    radii = [r for _, r in prof]
    v_rows = rows_for([(0.0, s) for s, _ in prof], 1, [1, 2, 2, 2, 1, 1, 2, 1, 1])   # o tubo mede v só pelo eixo
    it.tube(pts, radii, dart_paint(back, d, poisoned), cols=8, v_rows=v_rows, cells=(4, 1), ref=(0, 1, 0),
            linear=True, caps=0.0002, micro=dart_micro(back, d))


# ---------------------------------------------------------------- montagem


def build():
    it = Item('sleep-dart', tex=512, grid=4)

    # Zarabatana: entra pelo furo de um lado, sai pela boca, corre por fora (nós e leve afinamento)
    # e volta para dentro pelo furo do outro lado
    prof = [(RI, -HALF + 0.010), (RI, -HALF), (RO * 0.98, -HALF), (RO, -HALF + 0.002)]
    for n in NODES:
        prof += [(RO * 1.0 - 0.0002 * (n + HALF) / HALF, n - 0.0035), (RO * 1.085, n),
                 (RO * 1.0 - 0.0002 * (n + HALF) / HALF, n + 0.0035)]
    prof += [(RO * 0.96, HALF - 0.002), (RO * 0.94, HALF), (RI, HALF), (RI, HALF - 0.010)]
    per = [1, 1, 1]
    for _ in NODES:
        per += [6, 1, 1]
    per[-1] = 1
    per += [6, 1, 1, 1]
    v_rows = rows_for(prof, 1, per[:len(prof) - 1])
    it.lathe(prof, blowgun_paint, cols=12, v_rows=v_rows, cells=(4, 2), center=(RO, GZ), axis='x', linear=True,
             disp=blowgun_disp, micro=blowgun_micro)

    # Dois dardos na frente, o de veneno um pouco torto
    dart(it, (-0.090, RC, 0.0054), math.radians(3.0), poisoned=False)
    dart(it, (-0.030, RC, 0.0254), math.radians(-6.0), poisoned=True)
    return it


finish(build(), grip=(0.0, RO, GZ), icon=dict(az=0, el=65, rot=(0, 38, 0)), budget=1800)
