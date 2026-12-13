"""
Lanterna de papel vermelha (aka-chōchin) pendurada num poste de rua: o poste de madeira escura,
chanfrado, sobre um pé de pedra, um braço curto no alto com a mão-francesa por baixo, e a lanterna
em forma de barril, de papel laqueado de vermelho, com as costelas de bambu marcando anéis no
papel e aro preto em cima e embaixo. Pende de um gancho de ferro por um cordão. É a luz das ruas,
dos portões e dos postos de guarda: o Mogu apaga com o jato d'água e a Nagi acende de novo
(frontend/src/world/lanterns.ts, `paper-lantern`, chama a 1,62 m, 0,55 m para o lado).

Jogo: o poste é um obstáculo fino (colisão do poste só); a lanterna fica acima da cabeça da Nagi
quando ela passa por baixo do braço (2,30 m). O barril (papel, aros e a argola da tampa) é um nó
filho à parte, `paper-lantern_barrel`, na mesma origem da peça: quando a kunai ou o golpe corta o
cordão, o jogo esconde esse nó e deixa cair uma cópia dele (lanterns.ts, `LanternFlames`).

Rodar:  blender -b -P tools/blender/build-paper-lantern.py   (ou: npm run assets:build -- paper-lantern)
Gera:   assets-src/paper-lantern.blend, frontend/public/assets/models/paper-lantern.glb,
        docs/previews/paper-lantern.png, docs/previews/paper-lantern-close.png e
        docs/previews/paper-lantern-cut.png (o poste sem o barril, como fica depois do corte)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import arch_detail as AD  # noqa: E402
from lib import arch_style as S  # noqa: E402
from lib.architecture import Building, finish  # noqa: E402

N = 16                             # lados da lanterna (redonda de perto)

POST = 0.1                         # lado do poste (a colisão continua a caixa antiga)
POST_Y = 2.45                      # topo do poste
BASE_H = 0.14                      # pé de pedra
ARM_Y = 2.3                        # braço: altura e alcance (a lanterna pende na ponta)
ARM_X = 0.55
ARM_W, ARM_H = 0.06, 0.07
HOOK_Y = ARM_Y - ARM_H / 2         # o gancho sai de baixo do braço
# Corpo em barril, de 1,45 a 1,95 m (a chama fica um pouco abaixo do meio, na vela)
BODY_Y0, BODY_Y1 = 1.45, 1.95
BODY_R0, BODY_R1 = 0.112, 0.21     # raio nas bocas e na barriga
RIBS = 10                          # costelas de bambu: cada uma levanta um anel sutil no papel
RIB = 0.004                        # quanto a costela empurra o papel para fora
RIM_H = 0.035                      # aro preto


def body_r(t):
    """Raio do barril na fração t (0 embaixo, 1 em cima): boca estreita e barriga cheia."""
    return BODY_R0 + (BODY_R1 - BODY_R0) * math.sin(math.pi * t) ** 0.6


def lantern(b, x):
    """A lanterna inteira, no eixo (x, 0): barril de papel com as costelas e os dois aros."""
    # Papel: um anel a cada costela (para fora, em aresta viva) e um no meio do vão (para dentro).
    # A aresta na costela faz a luz mudar de uma faixa para a outra; liso, o anel não aparece
    prof = []
    rows = 2 * RIBS
    for k in range(rows + 1):
        t = k / rows
        bump = RIB if k % 2 == 0 and 0 < k < rows else 0.0
        prof.append((body_r(t) + bump, BODY_Y0 + (BODY_Y1 - BODY_Y0) * t))
    AD.lathe(b, S.LACQUER, x, 0.0, prof, n=N, sharp=range(2, rows, 2))

    # Aros pretos com espessura: a borda fica para fora do papel e a tampa fecha a boca
    r = BODY_R0 + 0.014
    y0, y1 = BODY_Y0, BODY_Y1
    AD.lathe(b, S.DARK, x, 0.0, [(0.05, y0 - RIM_H - 0.008), (r - 0.012, y0 - RIM_H), (r, y0 - RIM_H + 0.005),
                                 (r, y0 + 0.006), (BODY_R0 - 0.004, y0 + 0.012)],
             n=N, sharp=(1, 2, 3), caps='y')
    AD.lathe(b, S.DARK, x, 0.0, [(BODY_R0 - 0.004, y1 - 0.012), (r, y1 - 0.006), (r, y1 + RIM_H - 0.005),
                                 (r - 0.012, y1 + RIM_H), (0.05, y1 + RIM_H + 0.008)],
             n=N, sharp=(1, 2, 3), caps='Y')


def build():
    b = Building('paper-lantern')
    # Pé de pedra, poste chanfrado de madeira escura (afina um pouco) e o braço atravessando o poste
    AD.stone_base(b, 0.0, 0.0, 0.0, BASE_H, 0.135, 0.085, n=10)
    AD.column(b, S.DARK, 0.0, 0.0, BASE_H - 0.02, POST_Y, POST / 2, POST * 0.45, shape='chamfer')
    AD.chamfer_beam(b, S.DARK, (-0.085, ARM_Y, 0), (ARM_X + 0.06, ARM_Y, 0), ARM_W, ARM_H, cut=0.2)
    # Chapéu do poste: tampa de tábua e um bico de quatro águas, para a chuva não entrar no veio
    AD.block(b, S.DARK, (0.0, POST_Y + 0.025, 0.0), 0.06, 0.06, 0.025)
    AD.lathe(b, S.DARK, 0.0, 0.0, [(0.088, POST_Y + 0.025), (0.0, POST_Y + 0.075)], n=4, smooth=False)
    # O barril vai num nó à parte: o jogo solta só ele quando a corda é cortada
    with b.node('barrel'):
        lantern(b, ARM_X)
        # Argola da tampa, onde o cordão amarra: cai junto com o barril
        top = BODY_Y1 + RIM_H + 0.008
        AD.lathe(b, S.DARK, ARM_X, 0.0, [(0.03, top - 0.004), (0.028, top + 0.012), (0.012, top + 0.035)], n=8,
                 sharp=(1,))

    with b.details():
        # Cunha que trava o braço do outro lado do poste
        AD.block(b, S.DARK, (-0.075, ARM_Y + 0.075, 0.0), 0.012, 0.025, 0.15, taper_h=0.05, taper=0.5)
        # Mão-francesa: escora inclinada do poste até o meio do braço
        AD.chamfer_beam(b, S.DARK, (0.02, ARM_Y - 0.34, 0), (0.33, ARM_Y - 0.02, 0), 0.04, 0.045, cut=0.2)
        # Gancho de ferro embaixo da ponta do braço, em forma de J
        x = ARM_X
        hook = [(x, HOOK_Y + 0.01, 0), (x, HOOK_Y - 0.05, 0), (x + 0.004, HOOK_Y - 0.075, 0),
                (x + 0.02, HOOK_Y - 0.088, 0), (x + 0.036, HOOK_Y - 0.078, 0), (x + 0.04, HOOK_Y - 0.06, 0)]
        AD.rope(b, S.BRONZE, hook, 0.006, n=5)
        # Cordão: do fundo do gancho até a argola da tampa (a argola vai com o barril)
        top = BODY_Y1 + RIM_H + 0.008
        AD.rope(b, S.DARK, [(x + 0.012, HOOK_Y - 0.084, 0), (x + 0.004, HOOK_Y - 0.13, 0), (x, top + 0.035, 0)],
                0.006, n=5)

    # Colisão: só o poste (a lanterna fica acima da cabeça)
    b.col_box((-0.12, 0, -0.12), (0.12, POST_Y, 0.12))
    return b


CLOSE = dict(az=30, el=12, center=(0.3, 1.88, 0.0), size=1.3)

# De perto: o braço, o gancho e a lanterna (docs/previews/paper-lantern-close.png)
finish(build(), budget=1500, closeups=[('close', CLOSE)])


def cut_preview():
    """O mesmo quadro de perto, sem o barril: o poste como fica depois que a corda é cortada."""
    import fcntl
    import tempfile

    import bpy
    from lib import preview
    from lib.architecture import ROOT
    from lib.mesh import to_bl
    from mathutils import Vector

    post = bpy.data.objects['paper-lantern']
    hide = [bpy.data.objects[n] for n in ('paper-lantern_barrel', 'paper-lantern_col', 'scale-figure')]
    shot = dict(CLOSE, center=post.location + Vector(to_bl(CLOSE['center'])), hide=hide)
    with open(os.path.join(tempfile.gettempdir(), 'minasoko-blender-render.lock'), 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preview.render_grid(os.path.join(ROOT, 'docs', 'previews', 'paper-lantern-cut.png'), [shot], cols=1, res=(900, 700))
    print('PAPER_LANTERN_CUT_OK previa=docs/previews/paper-lantern-cut.png')


cut_preview()
