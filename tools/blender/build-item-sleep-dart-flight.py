"""
Dardo de sono em voo: um dardo só (fukiya, uns 10 cm), o mesmo que vai deitado ao lado da zarabatana no
item sleep-dart (build-item-sleep-dart.py, de onde vêm as medidas, as cores e a pintura): agulha fina de
ferro, a ponta escurecida do sonífero, e atrás o cone de papel washi enrolado em espiral, amarrado na
agulha com linha vermelha, que veda o furo no sopro.
Não é item do catálogo (não vai para o inventário nem tem ícone usado): é o modelo que o jogo põe no ar
quando ela sopra (frontend/src/combat/sleep-dart.ts, `sleep-dart-flight`). Fica deitado ao longo de x,
com a ponta da agulha em +x (o `MODEL_AXIS` do jogo) e o centro da caixa em x = 0, z = 0.

Rodar:  npm run assets:build -- item-sleep-dart-flight
Gera:   o modelo, as medidas e a prévia (ver tools/blender/lib/item.py); o ícone sai também, sem uso
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib.item import Item, finish, mix, noise3, smoothstep, srgb  # noqa: E402

# Dardo (as mesmas medidas do build-item-sleep-dart.py)
NEEDLE = 0.064       # comprimento da agulha à mostra
CONE = 0.038         # comprimento do cone de papel
RN = 0.0010          # raio da agulha
RC = 0.0066          # raio da boca do cone
LENGTH = NEEDLE + CONE

IRON = srgb('#4e4c48')
IRON_LIGHT = srgb('#8f8c84')
POISON = srgb('#1d2318')
WASHI = srgb('#f2ead6')
WASHI_SHADE = srgb('#cbbe9f')
THREAD = srgb('#8c3b22')
BORE = srgb('#1c1712')

# O eixo: da boca do cone (atrás, -x) para a ponta (+x), na altura do raio do cone (deitado no chão)
BACK = np.array([-LENGTH / 2, RC, 0.0])
D = np.array([1.0, 0.0, 0.0])


def rows_for(profile, per_segment):
    """Fileiras da malha (v de 0 a 1) caindo em cada ponto do perfil, com `per_segment` no meio de cada trecho."""
    arc = [0.0]
    for a, b in zip(profile, profile[1:]):
        arc.append(arc[-1] + max(abs(b - a), 1e-6))
    ts = np.array(arc) / arc[-1]
    out = [0.0]
    for t0, t1, n in zip(ts, ts[1:], per_segment):
        out += list(np.linspace(t0, t1, n + 1)[1:])
    return out


def along(P):
    """Distância ao longo do dardo, a partir da boca do cone."""
    return np.sum((P - BACK) * D, axis=-1)


def paint(U, V, P):
    s = along(P)
    # Ferro: manchado, com reflexos claros, e a ponta escura do sonífero (borda irregular)
    iron = mix(IRON, IRON_LIGHT, smoothstep(0.3, 1.0, noise3(P, 2000, seed=3)) * 0.5)
    tip = smoothstep(CONE + NEEDLE * 0.62, CONE + NEEDLE * 0.7, s + 0.002 * noise3(P, 900, seed=8))
    iron = mix(iron, POISON, tip)
    # Papel enrolado em espiral (as voltas aparecem como faixas mais escuras)
    turn = np.mod(U + s / 0.009, 1.0)
    paper = mix(WASHI_SHADE, WASHI, smoothstep(0.0, 0.18, turn))
    paper = paper * (0.95 + 0.06 * noise3(P, 1500, seed=11))[..., None]
    # Linha vermelha que amarra o cone na agulha
    thread = smoothstep(CONE - 0.0045, CONE - 0.004, s) * (1 - smoothstep(CONE - 0.0012, CONE - 0.0007, s))
    paper = mix(paper, THREAD, thread)
    # A boca do cone, oca
    mouth = 1 - smoothstep(0.0003, 0.0012, s)
    paper = mix(paper, BORE * 2.0, mouth)
    return mix(paper, iron, smoothstep(CONE - 0.0004, CONE + 0.0004, s))


def micro(U, V, P):
    """O degrau de cada volta do papel, no normal map."""
    s = along(P)
    turn = np.mod(U + s / 0.009, 1.0)
    return 0.00012 * smoothstep(0.0, 0.18, turn) * (1 - smoothstep(CONE - 0.001, CONE, s))


def build():
    it = Item('sleep-dart-flight', tex=256, grid=1)
    # (distância a partir da boca do cone, raio): a boca com a borda virada para dentro, o cone que
    # afina até a amarração, a agulha reta e a ponta afiada
    prof = [(-0.0004, RC * 0.80), (0.0, RC), (0.006, RC * 0.86), (CONE * 0.5, RC * 0.5), (CONE - 0.004, RN * 2.2),
            (CONE, RN * 1.4), (CONE + 0.001, RN), (CONE + NEEDLE - 0.012, RN), (CONE + NEEDLE - 0.003, RN * 0.6),
            (LENGTH, RN * 0.12)]
    pts = [tuple(BACK + D * s) for s, _ in prof]
    radii = [r for _, r in prof]
    v_rows = rows_for([s for s, _ in prof], [1, 2, 2, 2, 1, 1, 2, 1, 1])
    it.tube(pts, radii, paint, cols=8, v_rows=v_rows, cells=(1, 1), ref=(0, 1, 0), linear=True, caps=0.0002,
            micro=micro)
    return it


finish(build(), grip=tuple(BACK + D * (LENGTH / 2)), icon=dict(az=0, el=65, rot=(0, 38, 0)), budget=400)
