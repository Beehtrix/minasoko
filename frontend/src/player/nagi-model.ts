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

/**
 * Itens que a mão segura fechada (`setFist`): o item fica no meio do punho (FIST_GRIP), não no ponto
 * de pegar. `turn` como em HELD_TURN; `slide`, quanto o item corre ao longo do x do modelo (antes de
 * girar) a partir do centro; `scale`, para um item miúdo se ler na mão; `trim`, só os triângulos com z
 * do modelo abaixo disto ficam (o resto é o que vem junto no chão, não na mão).
 */
const HELD_FIST: Record<string, { turn: [number, number, number]; slide?: number; scale?: number; trim?: number }> = {
  // A zarabatana: com o antebraço subindo até a boca, o polegar fica para o rosto; o tubo sai do punho
  // para a frente pelo lado do mindinho (-z da mão) e o bocal passa um dedo do lado do polegar, nos
  // lábios. Os dois dardos deitados ao lado ficam no chão
  'sleep-dart': { turn: [0, Math.PI / 2, 0], slide: 0.115, trim: -0.004 },
  // O punhado de estrepes: maior que no chão (6 cm sumiriam no punho), atravessado na mão, com as
  // pontas saindo dos dois lados
  makibishi: { turn: [0, Math.PI / 2, 0.4], scale: 2.1 },
};

/** Deixa na malha só os triângulos com z (no espaço de `root`) abaixo de `maxZ`. */
function trimBelowZ(root: THREE.Object3D, maxZ: number): void {
  root.updateMatrixWorld(true);
  const toRoot = new THREE.Matrix4();
  const v = new THREE.Vector3();
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    const source = mesh.geometry;
    const pos = source.getAttribute('position');
    toRoot.copy(root.matrixWorld).invert().multiply(mesh.matrixWorld);
    const index = source.index;
    const count = index ? index.count : pos.count;
    const at = (k: number) => (index ? index.getX(k) : k);
    const keep: number[] = [];
    for (let k = 0; k < count; k += 3) {
      const tri = [at(k), at(k + 1), at(k + 2)];
      if (tri.every((i) => v.fromBufferAttribute(pos, i).applyMatrix4(toRoot).z < maxZ)) keep.push(...tri);
    }
    const trimmed = new THREE.BufferGeometry();
    for (const name of Object.keys(source.attributes)) trimmed.setAttribute(name, source.getAttribute(name));
    trimmed.setIndex(keep);
    mesh.geometry = trimmed;
  });
}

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

// --- mão fechada (punho) ---
/**
 * Os dedos do modelo não têm ossos: vêm numa curva relaxada, feita em tools/blender/build-nagi.py.
 * Para segurar algo de verdade (a zarabatana, um punhado de estrepes), cada mão ganha um alvo de morph
 * "punho", montado aqui a partir dos mesmos dados do Blender: cada dedo vira uma cadeia de três juntas
 * (base, meio, ponta) que dobra para a palma girando em volta de z, e o polegar gira pela base até
 * fechar por cima. Os números abaixo são os do script (mão esquerda; a direita é o espelho em x).
 */
const DEG = Math.PI / 180;
const HAND_X = 0.158;
const KNUCKLE_Y = 0.75;
/** Cada dedo: z da junta da base, comprimento, raio, curva relaxada e leque (como `finger()` no script). */
const FINGER_SPECS: [number, number, number, number, number][] = [
  [0.035, 0.066, 0.0086, 0.8, 0.1],
  [0.016, 0.074, 0.009, 1.1, 0.03],
  [-0.003, 0.069, 0.0086, 1.3, -0.04],
  [-0.021, 0.054, 0.0076, 1.5, -0.12],
];
/** O polegar: da base à ponta (x relativo ao meio da mão) e o raio na base. */
const THUMB_POINTS: [number, number, number][] = [
  [-0.001, 0.816, 0.024],
  [-0.007, 0.79, 0.043],
  [-0.013, 0.763, 0.054],
  [-0.018, 0.74, 0.058],
];
/** Quanto cada junta dobra a mais no punho (graus): a da base, a do meio e a da ponta. */
const FIST_BEND = [62, 62, 34];
/** Para onde vai a ponta do polegar no punho (relativo à base; x para a palma, mão esquerda). */
const THUMB_FIST_TIP: [number, number, number] = [-0.05, -0.062, -0.012];

/** Os pontos (base, juntas, ponta) de um dedo da mão esquerda, como o script os põe. */
function fingerChain([z, length, , curl, fan]: [number, number, number, number, number]): THREE.Vector3[] {
  let p = new THREE.Vector3(HAND_X, KNUCKLE_Y, z);
  const pts = [p.clone()];
  let angle = 6 * DEG;
  for (const [part, bend] of [
    [0.44, 20],
    [0.3, 26],
    [0.26, 0],
  ]) {
    p = p.clone().addScaledVector(new THREE.Vector3(-Math.sin(angle), -Math.cos(angle), fan).normalize(), length * part);
    pts.push(p);
    angle += bend * curl * DEG;
  }
  return pts;
}

/** Ponto mais perto de `p` na poligonal: o trecho e a fração dentro dele, e a distância. */
function nearestOnChain(p: THREE.Vector3, pts: THREE.Vector3[]): { seg: number; t: number; dist: number } {
  const best = { seg: 0, t: 0, dist: Infinity };
  const ab = new THREE.Vector3();
  const ap = new THREE.Vector3();
  for (let i = 0; i < pts.length - 1; i++) {
    ab.subVectors(pts[i + 1], pts[i]);
    ap.subVectors(p, pts[i]);
    const t = THREE.MathUtils.clamp(ap.dot(ab) / ab.lengthSq(), 0, 1);
    const d = ap.addScaledVector(ab, -t).length();
    if (d < best.dist) Object.assign(best, { seg: i, t, dist: d });
  }
  return best;
}

/** Giro de `angle` em volta do eixo z que passa por `pivot`. */
function turnAboutZ(pivot: THREE.Vector3, angle: number): THREE.Matrix4 {
  return new THREE.Matrix4()
    .makeTranslation(pivot.x, pivot.y, pivot.z)
    .multiply(new THREE.Matrix4().makeRotationZ(angle))
    .multiply(new THREE.Matrix4().makeTranslation(-pivot.x, -pivot.y, -pivot.z));
}

/**
 * Monta os alvos de morph `fist_R` e `fist_L` na geometria da malha (dividida entre as cópias da
 * Nagi: só a primeira monta). Vértices de cada mão: os presos ao osso da mão, perto de um dedo ou do
 * polegar.
 */
function buildFistMorphs(mesh: THREE.SkinnedMesh): void {
  const geometry = mesh.geometry;
  if (!geometry.morphAttributes.position) {
    const pos = geometry.getAttribute('position') as THREE.BufferAttribute;
    const nor = geometry.getAttribute('normal') as THREE.BufferAttribute | undefined;
    const skinIndex = geometry.getAttribute('skinIndex') as THREE.BufferAttribute;
    const skinWeight = geometry.getAttribute('skinWeight') as THREE.BufferAttribute;
    const boneIndex = (name: string) => mesh.skeleton.bones.findIndex((b) => b.name === name);
    const targets: { positions: THREE.Float32BufferAttribute[]; normals: THREE.Float32BufferAttribute[] } = { positions: [], normals: [] };
    for (const side of ['R', 'L'] as const) {
      // Mão esquerda: palma para -x (dobrar para ela é girar em -z); a direita é o espelho
      const mx = side === 'L' ? 1 : -1;
      const turn = -mx;
      const hand = boneIndex(`hand_${side}`);
      const chains = FINGER_SPECS.map((spec) => fingerChain(spec).map((p) => new THREE.Vector3(p.x * mx, p.y, p.z)));
      // A cadeia de cada dedo: base gira o dedo todo, o meio os dois trechos de fora, a ponta o último
      const mats = chains.map((pts) => {
        const m0 = turnAboutZ(pts[0], turn * FIST_BEND[0] * DEG);
        const m1 = m0.clone().multiply(turnAboutZ(pts[1], turn * FIST_BEND[1] * DEG));
        const m2 = m1.clone().multiply(turnAboutZ(pts[2], turn * FIST_BEND[2] * DEG));
        return [new THREE.Matrix4(), m0, m1, m2];
      });
      const thumb = THUMB_POINTS.map(([x, y, z]) => new THREE.Vector3((HAND_X + x) * mx, y, z));
      const thumbFrom = thumb[3].clone().sub(thumb[0]).normalize();
      const thumbTo = new THREE.Vector3(THUMB_FIST_TIP[0] * mx, THUMB_FIST_TIP[1], THUMB_FIST_TIP[2]).normalize();
      const thumbTurn = new THREE.Quaternion().setFromUnitVectors(thumbFrom, thumbTo);
      const outPos = new Float32Array(pos.array.length);
      const outNor = new Float32Array(pos.count * 3);
      const p = new THREE.Vector3();
      const n = new THREE.Vector3();
      const a = new THREE.Vector3();
      const b = new THREE.Vector3();
      const na = new THREE.Vector3();
      const nb = new THREE.Vector3();
      const q = new THREE.Quaternion();
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i);
        if (nor) n.fromBufferAttribute(nor, i);
        else n.set(0, 1, 0);
        let weight = 0;
        for (let k = 0; k < 4; k++) if (skinIndex.getComponent(i, k) === hand) weight += skinWeight.getComponent(i, k);
        if (weight > 0.5) {
          // O dedo mais perto (ou o polegar)
          let finger = -1;
          let near = { seg: 0, t: 0, dist: Infinity };
          chains.forEach((pts, f) => {
            const c = nearestOnChain(p, pts);
            if (c.dist < near.dist) [finger, near] = [f, c];
          });
          const onFinger = near.dist < FINGER_SPECS[finger][2] + 0.005 && !(near.seg === 0 && near.t === 0 && p.y > KNUCKLE_Y);
          const nearThumb = nearestOnChain(p, thumb);
          if (nearThumb.dist < 0.017 && (!onFinger || nearThumb.dist < near.dist)) {
            // Polegar: gira pela base, mais quanto mais longe dela
            const along = (nearThumb.seg + nearThumb.t) / 3;
            q.identity().slerp(thumbTurn, THREE.MathUtils.smoothstep(along, 0, 0.45));
            p.sub(thumb[0]).applyQuaternion(q).add(thumb[0]);
            n.applyQuaternion(q);
          } else if (onFinger) {
            // Dedo: perto de cada junta, meio a meio entre os dois lados (a dobra não fica em quina)
            const m = mats[finger];
            const seg = near.seg + 1;
            let lo = seg;
            let hi = seg;
            let w = 0;
            if (near.t < 0.25) [lo, w] = [seg - 1, 0.5 + 2 * near.t];
            else if (near.t > 0.75 && seg < 3) [hi, w] = [seg + 1, (near.t - 0.75) * 2];
            if (lo === seg) {
              a.copy(p).applyMatrix4(m[seg]);
              b.copy(p).applyMatrix4(m[hi]);
              na.copy(n).transformDirection(m[seg]);
              nb.copy(n).transformDirection(m[hi]);
              p.lerpVectors(a, b, w);
              n.lerpVectors(na, nb, w).normalize();
            } else {
              a.copy(p).applyMatrix4(m[lo]);
              b.copy(p).applyMatrix4(m[seg]);
              na.copy(n).transformDirection(m[lo]);
              nb.copy(n).transformDirection(m[seg]);
              p.lerpVectors(a, b, w);
              n.lerpVectors(na, nb, w).normalize();
            }
          }
        }
        outPos[i * 3] = p.x;
        outPos[i * 3 + 1] = p.y;
        outPos[i * 3 + 2] = p.z;
        outNor[i * 3] = n.x;
        outNor[i * 3 + 1] = n.y;
        outNor[i * 3 + 2] = n.z;
      }
      const target = new THREE.Float32BufferAttribute(outPos, 3);
      target.name = `fist_${side}`;
      targets.positions.push(target);
      const normals = new THREE.Float32BufferAttribute(outNor, 3);
      normals.name = `fist_${side}`;
      targets.normals.push(normals);
    }
    geometry.morphAttributes.position = targets.positions;
    if (geometry.getAttribute('normal')) geometry.morphAttributes.normal = targets.normals;
  }
  mesh.updateMorphTargets();
}

/**
 * O meio do buraco do punho (onde fica o que ele segura), no espaço do osso da mão direita: medido nas
 * juntas do dedo médio dobradas como acima (na esquerda, x troca de sinal).
 */
const FIST_GRIP: [number, number, number] = [0.025, -0.075, 0.006];
// --- fim da mão fechada ---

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

    // O punho de cada mão (alvo de morph na malha; sem malha, nos testes, não há)
    rig.traverse((obj) => {
      if ((obj as THREE.SkinnedMesh).isSkinnedMesh && !this.skin) this.skin = obj as THREE.SkinnedMesh;
    });
    if (this.skin) buildFistMorphs(this.skin);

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

  /** A malha com pele (com os alvos do punho); null no esqueleto sem malha dos testes. */
  private skin: THREE.SkinnedMesh | null = null;

  /** Quanto cada mão está fechada (0 aberta, como no modelo; 1 o punho segurando). */
  setFist(right: number, left: number): void {
    const skin = this.skin;
    const dict = skin?.morphTargetDictionary;
    if (!skin?.morphTargetInfluences || !dict) return;
    skin.morphTargetInfluences[dict.fist_R] = right;
    skin.morphTargetInfluences[dict.fist_L] = left;
  }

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
    for (const id of ['onigiri', 'cucumber', 'grilled-fish', 'herb-tea', 'hot-spring-water', 'gourd', 'gourd-empty', 'kunai', 'pebble', 'smoke-bomb', 'sleep-dart', 'makibishi']) {
      const fist = HELD_FIST[id];
      const piece = models.instance(id, fist ? 'center' : 'grip');
      if (!piece) continue;
      if (fist) {
        // No meio do punho: o centro dele, a partir do ponto onde a peça da mão fica presa
        const model = piece.children[0];
        if (fist.trim !== undefined) trimBelowZ(model, fist.trim);
        if (fist.slide) model.position.x += fist.slide;
        piece.rotation.set(...fist.turn);
        piece.scale.setScalar(fist.scale ?? 1);
        piece.position.set(FIST_GRIP[0], FIST_GRIP[1], FIST_GRIP[2]).sub(this.held.position);
      } else {
        const turn = HELD_TURN[id];
        if (turn) piece.rotation.set(...turn);
      }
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
