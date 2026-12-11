import * as THREE from 'three';
import type { Assets } from '../core/assets';
import skeleton from '../data/nagi-skeleton.json';
import { applyRetroMaterials } from '../render/retro-material';
import { Scarf } from './scarf';

/**
 * Nagi. O modelo (malha com pele, textura e esqueleto) é gerado por `tools/blender/build-nagi.py`
 * e chega como `nagi.glb`. Os ossos têm rotação de descanso nula, alinhados com o mundo, então as
 * animações em código valem direto.
 *
 * Pose de descanso: em pé, virada para +Z, braços ao lado do corpo. Altura 1,60 m.
 * Convenções de rotação (graus, nos clipes):
 *   coxa/braço: x negativo = para frente, x positivo = para trás
 *   canela: x positivo = dobra o joelho · antebraço: x negativo = dobra o cotovelo
 *   braço/coxa esquerdos (+X): z positivo = abre para fora; direitos: z negativo = abre para fora
 */
export const NAGI_BONES = [
  'hips',
  'spine',
  'chest',
  'neck',
  'head',
  'upperArm_L',
  'forearm_L',
  'hand_L',
  'upperArm_R',
  'forearm_R',
  'hand_R',
  'thigh_L',
  'shin_L',
  'foot_L',
  'thigh_R',
  'shin_R',
  'foot_R',
] as const;
export type NagiBone = (typeof NAGI_BONES)[number];

export const NAGI_MODEL_URL = '/assets/models/nagi.glb';

interface SkeletonBone {
  name: string;
  parent: string | null;
  position: number[];
}
const SKELETON = skeleton.bones as SkeletonBone[];

/** Altura dos quadris na pose de descanso. */
export const HIPS_HEIGHT = SKELETON.find((b) => b.name === 'hips')!.position[1];
/** Altura do tornozelo (osso do pé) com a Nagi em pé. */
export const ANKLE_HEIGHT = 0.07;

/**
 * Pontos da sola (calcanhar e ponta), no espaço do osso do pé. Servem para apoiar o pé no chão
 * nos ciclos de andar/correr e para medir se ele desliza.
 */
export const SOLE_POINTS: readonly [number, number, number][] = [
  [0, -ANKLE_HEIGHT, -0.07],
  [0, -ANKLE_HEIGHT, 0.15],
];

/** Monta só a hierarquia de ossos (sem malha), a partir dos dados exportados pelo Blender. */
export function buildSkeletonRig(): THREE.Group {
  const rig = new THREE.Group();
  const byName = new Map<string, THREE.Object3D>();
  for (const b of SKELETON) {
    const bone = new THREE.Object3D();
    bone.name = b.name;
    bone.position.fromArray(b.position);
    (b.parent ? byName.get(b.parent)! : rig).add(bone);
    byName.set(b.name, bone);
  }
  return rig;
}

/** Onde a fita do lenço sai: o nó na nuca, relativo ao osso do peito. */
const SCARF_ANCHOR = new THREE.Vector3(0, 0.25, -0.125);

/** Lâmina curta: sai do punho para a frente da mão (+Z do osso), com o cabo dentro do punho. */
function makeBlade(): THREE.Object3D {
  const group = new THREE.Group();
  group.position.set(0, -0.07, 0);
  const steel = new THREE.Mesh(
    new THREE.BoxGeometry(0.016, 0.04, 0.5),
    new THREE.MeshLambertMaterial({ color: 0xc9d2d6 }),
  );
  steel.position.z = 0.31;
  const handle = new THREE.Mesh(
    new THREE.BoxGeometry(0.024, 0.03, 0.15),
    new THREE.MeshLambertMaterial({ color: 0x2a2326 }),
  );
  handle.position.z = -0.01;
  const guard = new THREE.Mesh(
    new THREE.BoxGeometry(0.05, 0.06, 0.012),
    new THREE.MeshLambertMaterial({ color: 0x4a4038 }),
  );
  guard.position.z = 0.06;
  group.add(steel, handle, guard);
  return group;
}

/** Pedra de amolar: um bloco pequeno que cabe na palma, segurado de lado. */
function makeWhetstone(): THREE.Object3D {
  const stone = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.05, 0.11), new THREE.MeshLambertMaterial({ color: 0x8d8a82 }));
  stone.position.set(0, -0.085, 0.035);
  return stone;
}

/**
 * O que ela leva na mão direita num gesto (comer, dar ao Mogu, pegar do chão): uma peça pequena por
 * item, presa no punho como a lâmina. Item sem peça própria vira uma trouxinha de pano.
 */
function makeHeld(): { root: THREE.Group; pieces: Map<string, THREE.Object3D>; bundle: THREE.Object3D } {
  const root = new THREE.Group();
  root.position.set(0, -0.08, 0.02);
  const mat = (color: number) => new THREE.MeshLambertMaterial({ color });
  // Onigiri: triângulo de arroz com a faixa de alga embaixo
  const onigiri = new THREE.Group();
  const rice = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.03, 3), mat(0xf1ece0));
  rice.rotation.set(Math.PI / 2, 0, Math.PI / 2);
  const nori = new THREE.Mesh(new THREE.BoxGeometry(0.034, 0.032, 0.04), mat(0x1f2a22));
  nori.position.y = -0.026;
  onigiri.add(rice, nori);
  // Pepino: comprido, saindo da mão para a frente
  const cucumber = new THREE.Mesh(new THREE.CapsuleGeometry(0.018, 0.13, 3, 6), mat(0x4d7a35));
  cucumber.rotation.x = Math.PI / 2;
  cucumber.position.z = 0.05;
  const bundle = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.06), mat(0x8a5a3c));
  const pieces = new Map<string, THREE.Object3D>([
    ['onigiri', onigiri],
    ['cucumber', cucumber],
  ]);
  for (const piece of [...pieces.values(), bundle]) {
    piece.visible = false;
    root.add(piece);
  }
  root.visible = false;
  return { root, pieces, bundle };
}

export class NagiModel {
  /** Raiz do visual (vai dentro do PlayerController). */
  readonly object = new THREE.Group();
  /** Pivô para inclinações procedurais (não é animado pelo mixer). */
  readonly lean = new THREE.Group();
  readonly bones = {} as Record<NagiBone, THREE.Object3D>;
  /** Osso extra, filho de `head`, para o olhar procedural: o mixer não o anima. */
  readonly headLook: THREE.Object3D;
  readonly scarf: Scarf;
  /**
   * Lâmina na mão direita, só visível durante os golpes. Provisória: a katana do modelo é parte
   * da malha das costas e não sai da bainha.
   */
  readonly blade: THREE.Object3D;
  /** Pedra de amolar na mão esquerda, só visível quando ela amola a lâmina (tela de início). */
  readonly whetstone: THREE.Object3D;
  /** O item na mão direita durante um gesto: `setHeld` escolhe qual; o animador mostra e esconde. */
  readonly held: THREE.Object3D;
  private readonly heldPieces: Map<string, THREE.Object3D>;
  private readonly heldBundle: THREE.Object3D;

  /** `rig` é a raiz do esqueleto (alvo do AnimationMixer). */
  private constructor(readonly rig: THREE.Object3D) {
    this.object.add(this.lean);
    this.lean.add(rig);
    for (const name of NAGI_BONES) {
      const bone = rig.getObjectByName(name);
      if (!bone) throw new Error(`Osso "${name}" não encontrado no modelo da Nagi`);
      this.bones[name] = bone;
    }
    const look = rig.getObjectByName('headLook');
    if (!look) throw new Error('Osso "headLook" não encontrado no modelo da Nagi');
    this.headLook = look;

    this.blade = makeBlade();
    this.blade.visible = false;
    this.bones.hand_R.add(this.blade);
    this.whetstone = makeWhetstone();
    this.whetstone.visible = false;
    this.bones.hand_L.add(this.whetstone);
    const held = makeHeld();
    this.held = held.root;
    this.heldPieces = held.pieces;
    this.heldBundle = held.bundle;
    this.bones.hand_R.add(this.held);

    const anchor = new THREE.Object3D();
    anchor.position.copy(SCARF_ANCHOR);
    this.bones.chest.add(anchor);
    this.scarf = new Scarf(anchor);
  }

  /** Clarão do golpe (0 a 1): a roupa acende num vermelho quente e apaga. */
  setFlash(amount: number): void {
    if (amount === this.flashAmount) return;
    this.flashAmount = amount;
    if (!this.materials) {
      const set = new Set<THREE.MeshLambertMaterial>();
      this.rig.traverse((obj) => {
        const mesh = obj as THREE.Mesh;
        if (!mesh.isMesh) return;
        for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) if ((m as THREE.MeshLambertMaterial).emissive) set.add(m as THREE.MeshLambertMaterial);
      });
      this.materials = [...set];
    }
    for (const m of this.materials) m.emissive.setRGB(0.75 * amount, 0.18 * amount, 0.1 * amount);
  }
  private flashAmount = 0;
  private materials: THREE.MeshLambertMaterial[] | null = null;

  /** Qual item vai na mão no próximo gesto (o id do catálogo); null, nenhum. */
  setHeld(item: string | null): void {
    const piece = item === null ? null : (this.heldPieces.get(item) ?? this.heldBundle);
    for (const p of [...this.heldPieces.values(), this.heldBundle]) p.visible = p === piece;
  }

  /** Carrega o modelo do Blender. */
  static async load(assets: Assets): Promise<NagiModel> {
    const gltf = await assets.loadGLTF(NAGI_MODEL_URL);
    const rig = gltf.scene;
    applyRetroMaterials(rig);
    rig.traverse((obj) => {
      // A caixa de recorte de malhas com pele não acompanha a animação
      if ((obj as THREE.SkinnedMesh).isSkinnedMesh) obj.frustumCulled = false;
    });
    return new NagiModel(rig);
  }

  /** Só o esqueleto, sem malha, a partir dos mesmos dados do Blender. Para os testes sem tela. */
  static createReference(): NagiModel {
    return new NagiModel(buildSkeletonRig());
  }
}
