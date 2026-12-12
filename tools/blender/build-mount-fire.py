"""
A montanha de fogo de Homura: o vulcão que acordou. Rocha escura e cinza, a borda da cratera
queimada e a lava descendo pela brecha do lado sul. É o monte do horizonte de Homura (de perto) e
de Iwane (de longe).

Rodar:  blender -b -P tools/blender/build-mount-fire.py
Gera:   assets-src/mount-fire.blend, assets-src/textures/mount-fire.png, mount-fire-normal.png e
        mount-fire-glow.png, docs/previews/mount-fire.png, frontend/public/assets/models/mount-fire.glb

Espaço do jogo: x = direita, y = cima, z = frente (sul). Modelo unitário (raio 1, altura 1): cada
mapa dá o raio e a altura (frontend/src/world/maps/homura.ts e iwane.ts).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib import export, mountain  # noqa: E402
from lib.mountain import Mount  # noqa: E402

# Os valores de Homura: proporção do monte, sol e névoa
ASPECT = 380 / 430
SUN = (0.5, 0.36, 0.62)
HAZE = '#5d4d4b'


def main():
    export.reset_scene()
    # Um cone largo de alto arredondado, com a cratera aberta para o sul (o lado de quem olha)
    crater = (0.0, 0.0, 0.2, 0.2, -math.pi / 2 + 0.25, 0.1)
    mount = Mount(seed=909, aspect=ASPECT, peaks=((0.0, 0.0, 1.0, 10),), dome=0.75, crater=crater)
    color, glow = mount.paint_fire()
    mountain.finish('mount-fire', mount, color, SUN, HAZE, budget=7000, sky='#4a4348', glow=glow)


main()
