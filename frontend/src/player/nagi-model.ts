import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import type { Assets } from '../core/assets';
import skeleton from '../data/nagi-skeleton.json';
import { itemArt, type ItemModels } from '../inventory/item-art';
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
/** A Nagi do inventário: o mesmo esqueleto, ~90 mil triângulos (anatomia, vincos, mãos e pés) e atlas de 8192 px (`-- --hd`). */
export const NAGI_HD_MODEL_URL = '/assets/models/nagi-hd.glb';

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
  // Peixe assado: o peixe no espeto, o espeto saindo da mão para cima
  const fish = new THREE.Group();
  const skewer = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.24, 4), mat(0xc9a66b));
  skewer.position.y = 0.06;
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.022, 0.1, 3, 6), mat(0x8a6a3a));
  body.position.y = 0.1;
  const tail = new THREE.Mesh(new THREE.ConeGeometry(0.025, 0.04, 3), mat(0x5c4426));
  tail.position.y = 0.035;
  tail.rotation.x = Math.PI;
  fish.add(skewer, body, tail);
  // Chá: a xícara sem alça (yunomi)
  const tea = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.025, 0.06, 8), mat(0x6f7c6a));
  // Água da fonte termal: o copo de gomo de bambu
  const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.08, 8), mat(0x8fa05a));
  // Cabaça: duas bolas, a de baixo maior, e a tampa
  const gourd = new THREE.Group();
  const low = new THREE.Mesh(new THREE.SphereGeometry(0.045, 8, 6), mat(0xb08a4a));
  const high = new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), mat(0xb08a4a));
  high.position.y = 0.06;
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.012, 0.025, 6), mat(0x5a3a22));
  cap.position.y = 0.095;
  gourd.add(low, high, cap);
  gourd.position.y = 0.02;
  const emptyGourd = gourd.clone();
  emptyGourd.remove(emptyGourd.children[2]);
  const bundle = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.05, 0.06), mat(0x8a5a3c));
  const pieces = new Map<string, THREE.Object3D>([
    ['onigiri', onigiri],
    ['cucumber', cucumber],
    ['grilled-fish', fish],
    ['herb-tea', tea],
    ['hot-spring-water', cup],
    ['gourd', gourd],
    ['gourd-empty', emptyGourd],
  ]);
  for (const piece of [...pieces.values(), bundle]) {
    piece.visible = false;
    root.add(piece);
  }
  root.visible = false;
  return { root, pieces, bundle };
}

/**
 * A lanterna de papel (chōchin) presa à faixa, do lado esquerdo do quadril: aparece quando ela tem
 * uma, e acesa ilumina em volta (uma luz pontual, sempre na cena para não recompilar os materiais).
 */
function makeHipLantern(): { root: THREE.Group; paper: THREE.MeshLambertMaterial; light: THREE.PointLight } {
  const root = new THREE.Group();
  root.position.set(0.17, -0.12, 0.06);
  const paper = new THREE.MeshLambertMaterial({ color: 0xd9c9a3, emissive: 0x000000 });
  const wood = new THREE.MeshLambertMaterial({ color: 0x2b211b });
  const lantern = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.15, 10), paper);
  const top = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.018, 10), wood);
  top.position.y = 0.083;
  const bottom = top.clone();
  bottom.position.y = -0.083;
  const cord = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.09, 4), wood);
  cord.position.y = 0.13;
  lantern.add(body, top, bottom, cord);
  lantern.position.y = -0.14;
  root.add(lantern);
  const light = new THREE.PointLight(0xffc27a, 0, 7, 1.8);
  light.position.y = -0.14;
  root.add(light);
  root.visible = false;
  return { root, paper, light };
}

/**
 * Como cada item com modelo fica na mão (rotação em radianos, eixos do osso da mão: y sobe pelo
 * antebraço, z sai do punho). Os modelos vêm deitados como no chão; os compridos (ao longo de x)
 * giram para z, para sair do punho: ao longo de y ficariam escondidos dentro do braço.
 */
const HELD_TURN: Record<string, [number, number, number]> = {
  cucumber: [0, Math.PI / 2, 0],
  // O espeto sai do punho com o peixe na ponta (a pega é a ponta de baixo do espeto, em -x)
  'grilled-fish': [0, -Math.PI / 2, 0],
};

// --- máscara kawauso (agente "Máscara kawauso") ---
/**
 * A máscara kawauso no rosto (`setMask`), presa ao osso do olhar (`headLook`: a malha da cabeça segue
 * ele). O modelo do item (tools/blender/build-item-kawauso-mask.py) vem deitado como no chão: o fundo
 * em y = 0, o rosto para cima (+y) e o alto da cabeça para -z, com a origem no meio do fundo, na
 * altura do centro da máscara. Aqui ele gira 90° em x (o rosto para a frente, +z, e o alto para cima)
 * e encolhe um pouco (a do item tem 18 cm; o rosto dela, ~15). Os buracos dos olhos (2,8 cm × 1,1
 * acima do centro, no item) ficam na altura dos olhos dela (y 1,4885 no Blender, o osso em 1,43), e o
 * fundo encosta na frente do capuz (z ~0,10), com o nariz escondido dentro.
 */
const FACE_MASK = {
  position: [0, 0.034, 0.093] as [number, number, number],
  turnX: Math.PI / 2,
  scale: 0.82,
};

/** Sem o modelo do item (testes, falha ao carregar): uma placa cor de marfim no lugar do rosto. */
function makeFaceMask(): THREE.Group {
  const root = new THREE.Group();
  root.name = 'face-mask';
  root.position.fromArray(FACE_MASK.position);
  root.rotation.x = FACE_MASK.turnX;
  root.scale.setScalar(FACE_MASK.scale);
  const plate = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 6), new THREE.MeshLambertMaterial({ color: 0xdccfae }));
  // No espaço do item: largo em x, raso em y (o rosto para cima), alto em z
  plate.scale.set(1, 0.3, 0.92);
  plate.position.y = 0.012;
  root.add(plate);
  root.visible = false;
  return root;
}
// --- fim da máscara ---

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
  /** A lanterna de papel na faixa (`setLantern`). */
  readonly hipLantern: THREE.Object3D;
  /** Os materiais que acendem com a lanterna (o papel; com o modelo, uma cópia dos dele). */
  private lanternGlow: THREE.MeshLambertMaterial[];
  /** A luz da lanterna de papel: fica sempre na cena (apagada, intensidade zero). */
  readonly lanternLight: THREE.PointLight;
  /** A máscara kawauso no rosto (`setMask`). */
  readonly faceMask: THREE.Group;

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
    const hip = makeHipLantern();
    this.hipLantern = hip.root;
    this.lanternGlow = [hip.paper];
    this.lanternLight = hip.light;
    this.bones.hips.add(this.hipLantern);
    this.faceMask = makeFaceMask();
    this.headLook.add(this.faceMask);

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
        for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) if ((m as THREE.MeshLambertMaterial).emissive && !this.lanternGlow.includes(m as THREE.MeshLambertMaterial)) set.add(m as THREE.MeshLambertMaterial);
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

  /**
   * A lanterna de papel na faixa: `carried`, ela tem uma; `glow` (0 a 1), quanto está acesa, já com a
   * tremulação da chama.
   */
  setLantern(carried: boolean, glow: number): void {
    this.hipLantern.visible = carried;
    const g = carried ? glow : 0;
    this.lanternLight.intensity = 6 * g;
    for (const m of this.lanternGlow) m.emissive.setRGB(0.95 * g, 0.55 * g, 0.22 * g);
  }

  /** A máscara kawauso no rosto, ou não (player/kawauso-mask.ts). */
  setMask(on: boolean): void {
    this.faceMask.visible = on;
  }

  /**
   * Troca as peças feitas em código pelos modelos dos itens (inventory/item-art.ts): na mão, cada
   * item com modelo, segurado pelo ponto de pegar; na faixa, a lanterna de papel, que acende pela
   * própria textura.
   */
  useItemModels(models: ItemModels): void {
    for (const [id, old] of [...this.heldPieces]) {
      if (!models.has(id)) continue;
      old.removeFromParent();
      this.heldPieces.delete(id);
    }
    for (const id of ['onigiri', 'cucumber', 'grilled-fish', 'herb-tea', 'hot-spring-water', 'gourd', 'gourd-empty', 'kunai', 'pebble', 'smoke-bomb']) {
      const piece = models.instance(id, 'grip');
      if (!piece) continue;
      const turn = HELD_TURN[id];
      if (turn) piece.rotation.set(...turn);
      piece.visible = false;
      this.held.add(piece);
      this.heldPieces.set(id, piece);
    }
    // A máscara kawauso: o modelo do item no lugar da placa (a origem dele no meio do fundo)
    const mask = models.instance('kawauso-mask', 'center');
    const maskArt = itemArt('kawauso-mask');
    if (mask && maskArt) {
      for (const child of [...this.faceMask.children]) child.removeFromParent();
      mask.position.fromArray(maskArt.center);
      this.faceMask.add(mask);
    }
    const lantern = models.instance('paper-lantern', 'grip');
    if (lantern) {
      // A lanterna pendurada pela alça: some a feita em código, fica a luz
      for (const child of [...this.hipLantern.children]) if (child !== this.lanternLight) child.visible = false;
      const glow: THREE.MeshLambertMaterial[] = [];
      lantern.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        const m = (mesh.material as THREE.MeshLambertMaterial).clone();
        m.emissiveMap = m.map;
        mesh.material = m;
        glow.push(m);
      });
      this.hipLantern.add(lantern);
      this.lanternGlow = glow;
      // A luz no meio do corpo da lanterna (o centro dela, a partir da alça)
      const art = itemArt('paper-lantern');
      if (art) this.lanternLight.position.y = art.center[1] - art.grip[1];
    }
  }

  /**
   * Carrega o modelo do Blender. Cada chamada dá uma Nagi própria (cópia do esqueleto e das malhas):
   * o GLTF do cache fica intacto, e a do mundo e a do inventário não se misturam. `url`: qual versão
   * (a do jogo ou a HD do inventário).
   */
  static async load(assets: Assets, url = NAGI_MODEL_URL): Promise<NagiModel> {
    const gltf = await assets.loadGLTF(url);
    const rig = cloneSkinned(gltf.scene);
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
