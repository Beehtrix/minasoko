"""
Retratos da caixa de diálogo: busto do modelo do jogo, uma imagem por expressão (o tipo `Mood` de
frontend/src/dialogue/types.ts), olhando para a DIREITA da imagem (no lado direito da tela a caixa
espelha). Fundo transparente, contorno de nanquim de 2 px, 600 × 800 em WebP.

Rodar:  blender -b -P tools/blender/build-portrait.py -- nagi        (ou mogu, tsubame, ume, shio, masu)
        npm run assets:build -- portrait     (sem id: todos os que têm .blend)
Opções: --only happy,sad        só estas expressões
        --blend caminho.blend   outro .blend (por exemplo, testar a Tsubame num aldeão qualquer)
        --preview-only          só a prévia (não grava em frontend/public)
Lê:     o .blend do personagem em assets-src/ (não roda o script do modelo nem mexe nele)
Gera:   frontend/public/assets/portraits/<id>-<mood>.webp e docs/previews/portraits-<id>.png

A expressão é pose (ossos) e cara: um remendo de textura na região dos olhos, feito na hora
(lib/portrait.py), move sobrancelhas e pálpebras e repinta o olho aberto. A Nagi usa máscara: tudo
dela está nos olhos, nas sobrancelhas e na pose. O Mogu não fala: pose, pálpebras e olhar.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

from lib import portrait  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.join(ROOT, 'frontend', 'public', 'assets', 'portraits')
MOODS = ('neutral', 'happy', 'serious', 'surprised', 'sad')


def cell(x0, y0, x1, y1):
    return (x0 / 16, y0 / 16, x1 / 16, y1 / 16)


def ellipse_lids(a):
    """Olho em amêndoa pintado como elipse (Nagi, aldeões): a borda de cima e a de baixo."""
    c = np.sqrt(np.clip(1 - a ** 2, 0, 1))
    return c, -c


def mogu_lids(a):
    """As pálpebras pintadas do Mogu (build-mogu.py, paint_head): arco caído em cima, fino embaixo."""
    return 0.66 - 0.34 * a ** 2, -(0.74 - 0.20 * a ** 2)


# ---------- gente (Nagi e aldeões: o mesmo esqueleto bípede) ----------
PERSON_BASE = {'upperArm_L': (0, 0, 12)}
PERSON_MOODS = {
    # olhar firme e calmo, a cabeça um pouco virada para quem ouve
    'neutral': dict(pose={'head': (2, 4, 0)},
                    face=dict(upper=(0.10, 0.08), smile=0.15)),
    # olhos de sorriso (a pálpebra de baixo sobe em arco), sobrancelhas soltas, cabeça inclinada
    'happy': dict(pose={'chest': (-4, 0, 0), 'neck': (-3, 0, 0), 'head': (-5, 7, -10)},
                  face=dict(upper=(0.06, 0.06), lower=(0.50, 0.55), lower_arc=1.4, cheek=1.0, brow=(0.45, 0.30), arch=0.35,
                            gaze=(0.06, 0.28), smile=1.0)),
    # sobrancelhas baixas e juntas, olhos estreitos, queixo baixo (olha por baixo das sobrancelhas)
    'serious': dict(pose={'neck': (4, 0, 0), 'head': (9, -2, 0)},
                    face=dict(upper=(0.40, 0.24), lower=(0.20, 0.14), brow=(-0.95, -0.15), knit=0.5,
                              gaze=(0.0, 0.18), smile=-0.3)),
    # sobrancelhas no alto, olhos arregalados, cabeça para trás, mãos subindo
    'surprised': dict(pose={'spine': (-3, 0, 0), 'chest': (-5, 0, 0), 'neck': (-4, 0, 0), 'head': (-9, 0, 4),
                            'upperArm_L': (-28, 0, 24), 'forearm_L': (-80, 0, 0)},
                      face=dict(upper=(-0.20, -0.20), lower=(-0.08, -0.08), brow=(0.95, 0.80), arch=0.35, iris=0.92, open=1.4)),
    # pontas de dentro das sobrancelhas para cima, pálpebras caídas, cabeça baixa, olhar de lado
    'sad': dict(pose={'chest': (8, 0, 0), 'neck': (3, 0, 0), 'head': (7, -12, 7)},
                face=dict(upper=(0.14, 0.50), lower=(0.05, 0.0), brow=(0.85, -0.35), gaze=(-0.25, -0.35), smile=-0.9)),
}

NAGI = dict(
    blend=os.path.join(ROOT, 'assets-src', 'nagi-hd.blend'),
    frame=dict(bottom=1.20, top=1.665, x=0.02, above=0.06),
    turn=30,
    base=PERSON_BASE,
    face=dict(
        rect=cell(8, 10, 14, 16),
        eye_u=0.062, eye_y=1.4885, ru=0.025, ry=0.0062, tilt=0.22,     # build-nagi.py: EYE_U, EYE_Y, paint_head
        lids=ellipse_lids, rim=None,
        skin_above=1.5, skin_below=1.5,
        brow=dict(b=3.05, slope=0.121, a_in=-1.44, a_out=1.64, width=1.1),
        crop=(0.16, 1.440, 1.536),
        eye_px=60,
        paint=dict(white='#d6cec2', white_shade=0.35, lid_shadow=0.45,
                   iris='#3a2416', iris_at=(0.0, 0.05), iris_r=(0.432, 0.903),
                   pupil='#0c0806', pupil_r=(0.15, 0.30),
                   glint=(-0.16, 0.43, 0.12, 0.26, 0.85),
                   lash='#1c1210', lash_w=0.26, lower_line=0.10, crease=0.55),
    ),
    moods=PERSON_MOODS,
)

# ---------- Mogu ----------
MOGU = dict(
    blend=os.path.join(ROOT, 'assets-src', 'mogu.blend'),
    frame=dict(bottom=0.30, top=1.045, x=0.05, above=0.08),
    turn=30,
    base={'upperArm_L': (0, 0, 10)},
    close=(560, 340),
    face=dict(
        rect=cell(8, 8, 16, 16),
        eye_u=0.098, eye_y=0.800, ru=0.040, ry=0.047, tilt=0.0,       # build-mogu.py: EYE_U, EYE_Y, EYE_RU, EYE_RY
        lids=mogu_lids, rim=0.96,
        skin_above=0.22, skin_below=0.18,
        brow=None,
        crop=(0.24, 0.70, 0.90),
        eye_px=70,
        paint=dict(white='#efe9d6', white_shade=0.20, lid_shadow=0.36,
                   iris='#6b4a1f', iris_ring=(0.75, 0.5), iris_at=(-0.12, -0.06), iris_r=(0.68, 0.70),
                   pupil='#0d0a07', pupil_r=(0.26, 0.36),
                   glint=(-0.22, 0.26, 0.17, 0.17, 1.0),
                   lash=None, lower_line=None, crease=None),
    ),
    moods={
        'neutral': dict(pose={'head': (0, 6, -3)},
                        face=dict()),
        # braços para o alto, cabeça jogada para trás e de lado, olhos de sorriso
        'happy': dict(pose={'chest': (-6, 0, 0), 'head': (-10, 4, -10), 'upperArm_L': (-20, 0, 125), 'forearm_L': (0, 0, 30)},
                      face=dict(upper=(0.12, 0.12), lower=(0.50, 0.52), lower_arc=1.0, gaze=(0.05, -0.15))),
        # inclinado para a frente, cabeça baixa, olhar por baixo e pálpebras descendo para dentro (cara fechada)
        'serious': dict(pose={'chest': (8, 0, 0), 'head': (12, 0, 0), 'upperArm_L': (0, 0, 20), 'forearm_L': (-15, 0, 0)},
                        face=dict(upper=(0.58, 0.14), lower=(0.18, 0.18), gaze=(0.0, 0.28))),
        # mãos para cima do lado da cabeça, cabeça para trás, olhos arregalados
        'surprised': dict(pose={'chest': (-6, 0, 0), 'head': (-14, 0, 0), 'upperArm_L': (-25, 0, 95), 'forearm_L': (0, 0, 55)},
                          face=dict(upper=(-0.30, -0.30), lower=(-0.15, -0.15), iris=0.75)),
        # ombros caídos, cabeça baixa e de lado, pálpebras caídas, olhar para baixo
        'sad': dict(pose={'chest': (12, 0, 0), 'neck': (6, 0, 0), 'head': (16, -10, 8), 'upperArm_L': (12, 0, 2), 'forearm_L': (-20, 0, 0)},
                    face=dict(upper=(0.15, 0.50), gaze=(-0.2, -0.3))),
    },
)


# ---------- aldeões (Tsubame): medidas de lib/villager.py, na escala do .blend ----------
def villager(name):
    """
    Um personagem feito com o kit dos aldeões (lib/villager.py). A escala `k` sai do osso `head`
    (1,50 m antes da escala); olhos, sobrancelhas e enquadramento seguem as medidas do kit.
    """
    def face(arm):
        k = arm.data.bones['head'].head_local.z / 1.50
        return dict(
            rect=cell(8, 8, 16, 16),
            eye_u=0.064, eye_y=1.552 * k, ru=0.027, ry=0.0080 * k, tilt=0.14,
            lids=ellipse_lids, rim=None,
            skin_above=1.2, skin_below=1.5,
            brow=dict(b=2.28, slope=0.0, a_in=-1.78, a_out=1.85, width=1.0),
            crop=(0.17, 1.455 * k, 1.592 * k),
            mouth=dict(y=1.486 * k, half_u=0.050, unit=0.0035 * k, sigma=0.0075 * k, open_h=0.0065 * k),
            eye_px=60,
            paint=dict(white='#d2cabb', white_shade=0.35, lid_shadow=0.45,
                       iris='#2c1a10', iris_at=(0.0, 0.0), iris_r=(0.463, 0.9),
                       pupil='#080504', pupil_r=(0.2, 0.4),
                       glint=(-0.148, 0.375, 0.119, 0.21, 0.7),
                       lash='#1a100c', lash_w=0.30, lower_line=0.10, crease=0.5),
        )

    def frame(arm):
        k = arm.data.bones['head'].head_local.z / 1.50
        return dict(bottom=1.19 * k, top=1.765 * k, x=0.025 * k, above=0.06 * k)

    return dict(
        blend=os.path.join(ROOT, 'assets-src', f'{name}.blend'),
        frame=frame, turn=30, base={'upperArm_L': (0, 0, 9)}, face=face, moods=dict(PERSON_MOODS),
    )


# Tsubame: alerta, ligeira e um pouco curiosa: mesmo parada, a cabeça pende e as sobrancelhas sobem
TSUBAME = villager('tsubame')
TSUBAME['moods']['neutral'] = dict(pose={'head': (0, 8, -7)},
                                   face=dict(upper=(0.04, 0.02), brow=(0.30, 0.15), arch=0.15, gaze=(0.08, 0.0), smile=0.3))

# Ume, a barqueira velha: calma de quem já viu muita maré; o olhar meio fechado, quase sorrindo
UME = villager('ume')
UME['moods']['neutral'] = dict(pose={'neck': (2, 0, 0), 'head': (3, 5, -3)},
                               face=dict(upper=(0.36, 0.42), lower=(0.12, 0.16), brow=(0.05, -0.10), gaze=(0.04, -0.06), smile=0.45))

# Shio, a mergulhadora (ama): direta e de bom humor; a cabeça alta, o olhar firme
SHIO = villager('shio')
SHIO['moods']['neutral'] = dict(pose={'chest': (-3, 0, 0), 'neck': (-2, 0, 0), 'head': (-5, 6, -2)},
                                face=dict(upper=(0.14, 0.10), lower=(0.12, 0.12), brow=(0.10, 0.0), gaze=(0.06, 0.06), smile=0.55))

# Masu, o carpinteiro de palafitas: rabugento e cuidadoso; mede tudo com os olhos antes de falar
MASU = villager('masu')
MASU['moods']['neutral'] = dict(pose={'neck': (3, 0, 0), 'head': (5, 3, 0)},
                                face=dict(upper=(0.30, 0.22), lower=(0.16, 0.12), brow=(-0.45, -0.10), knit=0.35,
                                          gaze=(0.0, 0.10), smile=-0.35))

CHARACTERS = {'nagi': NAGI, 'mogu': MOGU, 'tsubame': TSUBAME, 'ume': UME, 'shio': SHIO, 'masu': MASU}


def option(name):
    if name in ARGS:
        i = ARGS.index(name)
        return ARGS[i + 1] if i + 1 < len(ARGS) else None
    return None


def main():
    flags = {'--only', '--blend', '--scratch'}
    ids = [a for i, a in enumerate(ARGS) if not a.startswith('--') and (i == 0 or ARGS[i - 1] not in flags)]
    if not ids:
        ids = [c for c, spec in CHARACTERS.items() if os.path.exists(spec['blend'])]
    only = option('--only').split(',') if option('--only') else None
    for cid in ids:
        if cid not in CHARACTERS:
            raise SystemExit(f'Retrato "{cid}" não existe. Disponíveis: {", ".join(CHARACTERS)}')
        spec = dict(CHARACTERS[cid])
        if option('--blend'):
            spec['blend'] = os.path.abspath(option('--blend'))
        if not os.path.exists(spec['blend']):
            raise SystemExit(f'{cid}: falta {spec["blend"]}')
        moods = {m: spec['moods'][m] for m in MOODS}
        done = portrait.run(cid, spec, moods, OUT, os.path.join(ROOT, 'docs', 'previews', f'portraits-{cid}.png'),
                            export='--preview-only' not in ARGS, only=only, scratch=option('--scratch'))
        sizes = []
        for m in done:
            path = os.path.join(OUT, f'{cid}-{m}.webp')
            if os.path.exists(path) and '--preview-only' not in ARGS:
                sizes.append(f'{m}={os.path.getsize(path) / 1024:.0f}KB')
        print(f'PORTRAIT_OK {cid} {" ".join(sizes)}')


main()
