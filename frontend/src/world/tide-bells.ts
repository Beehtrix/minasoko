import * as THREE from 'three';
import { fromSite, type Site, type SitePiece } from './village-layout';

/**
 * Medidas do tide-bell.glb (tools/blender/build-tide-bell.py), no espaço da peça (frente = +z):
 * onde a Nagi fica para puxar a corda e os pivôs do badalo e do sino (os dois giram em x).
 */
export const TIDE_BELL = {
  /** A Nagi fica a isto (m) à frente do meio da peça, olhando para o sino. */
  stand: 1.7,
  /** Até onde (m) do lugar de puxar o botão oferece "Tocar o sino". */
  reach: 1.6,
  striker: { node: 'tide-bell_striker', y: 2.0, z: 0.66 },
  bell: { node: 'tide-bell_bell', y: 1.735, z: 0 },
};

/** Um sino da maré no mapa. */
export interface TideBell {
  x: number;
  z: number;
  /** Altura do chão do sino (m). */
  y: number;
  yaw: number;
  /** Onde a Nagi fica para puxar a corda. */
  stand: { x: number; z: number };
  readonly piece: SitePiece;
}

/** Os sinos da maré dos terrenos. */
export function siteTideBells(sites: readonly Site[], siteHeight: (site: Site) => number): TideBell[] {
  return sites.flatMap((site) =>
    site.pieces
      .filter((p) => p.model === 'tide-bell')
      .map((p) => {
        const dx = p.dx ?? 0;
        const dz = p.dz ?? 0;
        const at = fromSite(site, dx, dz);
        const yaw = site.yaw + (p.dyaw ?? 0);
        return {
          x: at.x,
          z: at.z,
          y: siteHeight(site),
          yaw,
          stand: { x: at.x + Math.sin(yaw) * TIDE_BELL.stand, z: at.z + Math.cos(yaw) * TIDE_BELL.stand },
          piece: p,
        };
      }),
  );
}

/** O sino da maré mais perto de onde a Nagi está, se ela estiver no lugar de puxar a corda. */
export function nearestTideBell(bells: readonly TideBell[], x: number, z: number): TideBell | null {
  let best: TideBell | null = null;
  let bestD = TIDE_BELL.reach;
  for (const b of bells) {
    const d = Math.hypot(b.stand.x - x, b.stand.z - z);
    if (d <= bestD) [best, bestD] = [b, d];
  }
  return best;
}

const DEG = Math.PI / 180;
const smooth = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

/**
 * O badalo, em graus, `t` segundos depois de ela começar a puxar (mesmos tempos do gesto 'ring' de
 * player/nagi-clips.ts): vem para ela enquanto puxa, volta acelerando e bate no sino em 0,9 s
 * (o positivo leva ao sino), depois balança até parar.
 */
export function strikerAngle(t: number): number {
  if (t < 0.28) return 0;
  if (t < 0.74) return -24 * smooth((t - 0.28) / 0.46);
  if (t < 0.9) {
    const k = (t - 0.74) / 0.16;
    return -24 + 27 * k * k;
  }
  const s = t - 0.9;
  return 3 * Math.cos(4.2 * s) * Math.exp(-1.6 * s);
}

/** O sino, em graus: a pancada (de +z) o empurra para trás e ele balança um tempo. */
export function bellAngle(t: number): number {
  if (t < 0.9) return 0;
  const s = t - 0.9;
  return 6 * Math.sin(3.2 * s) * Math.exp(-0.7 * s);
}

/** Quanto dura o balanço (s) depois que ela puxa. */
const SWING = 9;

/**
 * Anima o badalo e o sino de cada sino da maré colocado: os nós do .glb (que ficam na origem da
 * peça) passam a girar nos pivôs medidos no script (TIDE_BELL).
 */
export class TideBellRig {
  private readonly rigs: { bell: TideBell; strikers: THREE.Object3D[]; bells: THREE.Object3D[]; t: number }[] = [];

  constructor(bells: readonly TideBell[], holderOf: (bell: TideBell) => THREE.Object3D | undefined) {
    for (const bell of bells) {
      const holder = holderOf(bell);
      if (!holder) continue;
      this.rigs.push({
        bell,
        strikers: pivotNodes(holder, TIDE_BELL.striker),
        bells: pivotNodes(holder, TIDE_BELL.bell),
        t: -1,
      });
    }
  }

  /** Ela começou a puxar a corda deste sino. */
  ring(bell: TideBell): void {
    const rig = this.rigs.find((r) => r.bell === bell);
    if (rig) rig.t = 0;
  }

  /** O sino está balançando (do puxão até parar)? */
  swinging(bell: TideBell): boolean {
    const rig = this.rigs.find((r) => r.bell === bell);
    return !!rig && rig.t >= 0;
  }

  update(dt: number): void {
    for (const rig of this.rigs) {
      if (rig.t < 0) continue;
      rig.t += dt;
      const done = rig.t > SWING;
      const striker = done ? 0 : strikerAngle(rig.t) * DEG;
      const bell = done ? 0 : bellAngle(rig.t) * DEG;
      for (const p of rig.strikers) p.rotation.x = striker;
      for (const p of rig.bells) p.rotation.x = bell;
      if (done) rig.t = -1;
    }
  }
}

/**
 * Põe cada cópia do nó (perto e longe) num pivô em (x, y, z) do espaço da peça (x padrão 0), para
 * girar em volta dele (o badalo e o sino daqui, a tampa do baú do porão em tide-chest.ts, as folhas
 * da porta do templo em temple-doors.ts, nas dobradiças dos lados).
 */
export function pivotNodes(holder: THREE.Object3D, at: { node: string; x?: number; y: number; z: number }): THREE.Object3D[] {
  const x = at.x ?? 0;
  return holder.getObjectsByProperty('name', at.node).map((node) => {
    const parent = node.parent!;
    const pivot = new THREE.Group();
    pivot.name = `${at.node}-pivot`;
    pivot.position.set(node.position.x + x, node.position.y + at.y, node.position.z + at.z);
    parent.add(pivot);
    pivot.add(node);
    node.position.set(-x, -at.y, -at.z);
    return pivot;
  });
}
