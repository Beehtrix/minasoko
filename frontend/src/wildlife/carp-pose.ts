import * as THREE from 'three';
import skeletonData from '../data/carp-skeleton.json';

const DEG = Math.PI / 180;

export const CARP_BONES = ['root', 'body', 'head', 'tail_1', 'tail_2', 'tail_3', 'fin_L', 'fin_R'] as const;
export type CarpBone = (typeof CARP_BONES)[number];

/** As pelagens, que vêm as três no mesmo carp.glb (malha `carp-<pelagem>`, esqueleto `carp-<pelagem>-rig`). */
export const CARP_VARIANTS = ['magoi', 'kohaku', 'yamabuki'] as const;
export type CarpVariant = (typeof CARP_VARIANTS)[number];

/** O que tools/blender/build-carp.py grava em src/data/carp-skeleton.json. */
export interface CarpSkeleton {
  variants: string[];
  measures: { length: number; height: number; width: number; snout: number; tailTip: number };
  bones: { name: string; parent: string | null; position: number[] }[];
}

export const CARP_SKELETON = skeletonData as CarpSkeleton;
export const CARP_MODEL_URL = '/assets/models/carp.glb';

/** O esqueleto de uma carpa na cena: os ossos pelo nome. */
export interface CarpRig {
  /** O que vai na cena (o modelo, ou só os ossos nos testes). */
  object: THREE.Object3D;
  bones: Record<CarpBone, THREE.Object3D>;
}

/**
 * Acha os ossos de uma pelagem. As três têm ossos de mesmo nome no mesmo arquivo, e o carregador
 * do three numera os repetidos (`tail_1`, `tail_1_1`, `tail_1_2`): a busca é só dentro de `object`
 * e aceita o número no fim.
 */
export function rigOf(object: THREE.Object3D): CarpRig {
  const bones = {} as Record<CarpBone, THREE.Object3D>;
  for (const name of CARP_BONES) {
    const match = new RegExp(`^${name}(_\\d+)?$`);
    let found: THREE.Object3D | null = null;
    object.traverse((o) => {
      if (!found && match.test(o.name)) found = o;
    });
    if (!found) throw new Error(`Osso "${name}" não encontrado no modelo da carpa`);
    bones[name] = found;
  }
  return { object, bones };
}

/** Só o esqueleto, sem malha, a partir dos dados do Blender: para os testes e para quando o modelo falta. */
export function referenceRig(skeleton: CarpSkeleton = CARP_SKELETON): CarpRig {
  const object = new THREE.Group();
  const made = new Map<string, THREE.Object3D>();
  for (const b of skeleton.bones) {
    const bone = new THREE.Bone();
    bone.name = b.name;
    bone.position.fromArray(b.position);
    (b.parent ? made.get(b.parent)! : object).add(bone);
    made.set(b.name, bone);
  }
  return rigOf(object);
}

/** O que muda de um instante para outro na pose. Tudo contínuo: quem chama suaviza. */
export interface CarpPose {
  /** Fase da batida da cauda (rad). */
  phase: number;
  /** Quanto a cauda bate: 0 = parada, 1 = nadando forte. */
  beat: number;
  /** Curva do corpo: -1 = dobrado para a direita (-x), 1 = para a esquerda (+x). */
  bend: number;
}

const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
/** Graus de cada osso da cauda com a batida inteira, e o atraso (rad) da onda de um para o outro. */
const TAIL: readonly [CarpBone, number][] = [
  ['tail_1', 9],
  ['tail_2', 14],
  ['tail_3', 20],
];
const LAG = 0.9;

/** Põe os ossos na pose. Os eixos são os do mundo: o descanso de todos os ossos é a identidade. */
export function poseCarp(rig: CarpRig, pose: CarpPose): void {
  const { bones } = rig;
  const beat = 0.15 + 0.85 * pose.beat; // parada, a cauda ainda abana um pouco
  TAIL.forEach(([name, degrees], k) => {
    const wave = Math.sin(pose.phase - k * LAG) * degrees * beat;
    bones[name].quaternion.setFromAxisAngle(Y, (wave + pose.bend * degrees * 0.9) * DEG);
  });
  // A cabeça vai ao contrário da cauda, bem menos, e o corpo balança junto
  bones.head.quaternion.setFromAxisAngle(Y, (-Math.sin(pose.phase + 0.5) * 4 * beat - pose.bend * 7) * DEG);
  bones.body.quaternion.setFromAxisAngle(Y, Math.sin(pose.phase + 1.4) * 2.5 * beat * DEG);
  // Peitorais: abertas e remando devagar quando parada, mais junto do corpo quando nada
  const open = 26 - 14 * pose.beat + Math.sin(pose.phase * 0.5) * 8 * (1 - 0.6 * pose.beat);
  bones.fin_L.quaternion.setFromAxisAngle(Z, open * DEG);
  bones.fin_R.quaternion.setFromAxisAngle(Z, -open * DEG);
}
