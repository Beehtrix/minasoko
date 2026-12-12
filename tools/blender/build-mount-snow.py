"""
O monte nevado de Minasoko: o pico que fecha o horizonte ao norte do vale. Rocha cinza em camadas,
neve no alto descendo em línguas pelas grotas, mato escuro nas encostas de baixo.

Rodar:  blender -b -P tools/blender/build-mount-snow.py
Gera:   assets-src/mount-snow.blend, assets-src/textures/mount-snow.png e mount-snow-normal.png,
        docs/previews/mount-snow.png, frontend/public/assets/models/mount-snow.glb

Espaço do jogo: x = direita, y = cima, z = frente (sul). Modelo unitário (raio 1, altura 1): o
mapa dá o raio e a altura (frontend/src/world/maps/minasoko.ts).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib import export, mountain  # noqa: E402
from lib.mountain import Mount  # noqa: E402

# Os mesmos valores do mapa: proporção do monte, sol e névoa do dia
ASPECT = 760 / 860
SUN = (-0.6, 0.58, 0.5)
HAZE = '#b7c6cf'


def main():
    export.reset_scene()
    # Um pico mais baixo a oeste, o cume largo (dois altos quase juntos) e um ombro a leste, ligados
    # pela cumeeira
    peaks = ((-0.44, 0.06, 0.68, 5), (-0.04, 0.0, 1.0, 5), (0.11, 0.03, 0.95, 4), (0.46, -0.05, 0.54, 4))
    mount = Mount(seed=404, aspect=ASPECT, peaks=peaks)
    color, _ = mount.paint()
    mountain.finish('mount-snow', mount, color, SUN, HAZE, budget=7000)


main()
