import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { Perlin } from '../core/noise';
import { cellRandom } from '../core/random';
import { applyRetroMaterials, lightBothSides } from '../render/retro-material';
import { anchoredSteps } from '../world/scatter-grid';
import type { Terrain } from '../world/terrain';
import { CARP_MODEL_URL, CARP_SKELETON, poseCarp, referenceRig, rigOf, type CarpPose, type CarpRig, type CarpVariant } from './carp-pose';

/** O que as carpas sabem do mapa: a água em que vivem e o fundo dela. */
export interface CarpWorld {
  terrain: Terrain;
  /** Nível parado da água (m). */
  level: number;
  /** A água chega a (x, z)? */
  covers: (x: number, z: number) => boolean;
  /** Quantas carpas. */
  count: number;
  salt?: number;
}

const drift = new Perlin(9127);
const TAU = Math.PI * 2;
/** Distância (m) até onde uma carpa é desenhada, com o alcance em 1. São pequenas: de longe não se vê. */
const SIGHT = 80;
/** Fora de vista, a carpa é atualizada um quadro a cada tantos. */
const UNSEEN_EVERY = 4;
/**
 * Coluna d'água (m) em que elas moram: funda o bastante para o corpo, rasa o bastante para a água
 * ainda deixar ver (a água do lago fica quase opaca com 2,4 m de fundo).
 */
const HOME_COLUMN = { min: 0.5, max: 1.4 };
/** Coluna d'água em que aceitam nadar; fugindo, vão mais fundo. */
const SWIM_COLUMN = { min: 0.38, max: 1.9, fleeing: 3.2 };
/** Até onde se afastam do ponto do cardume (m). */
const ROAM = 7;
/** A que distância (m) da Nagi se assustam, e por quanto tempo (s) fogem. */
const SCARE = 3.6;
const FLEE_TIME = 2.6;
const SPEED = { idle: 0.04, cruise: 0.32, flee: 1.7 };
/** Entre o dorso e a superfície, e entre a barriga e o fundo (m), no tamanho 1. */
const CLEAR = { top: 0.19, bottom: 0.11 };
/** De cada dez carpas, quantas são de cada pelagem: a selvagem é a mais comum. */
const MIX: readonly CarpVariant[] = ['magoi', 'kohaku', 'magoi', 'yamabuki', 'magoi', 'magoi', 'kohaku', 'magoi', 'yamabuki', 'magoi'];

const ease = (k: number, dt: number): number => 1 - Math.exp(-k * dt);
/** Menor diferença entre dois ângulos, em (-π, π]. */
const turnTo = (from: number, to: number): number => Math.atan2(Math.sin(to - from), Math.cos(to - from));

/** Coluna d'água em (x, z): do fundo à superfície. Zero fora da água. */
function column(world: CarpWorld, x: number, z: number): number {
  if (!world.terrain.contains(x, z) || !world.covers(x, z)) return 0;
  return Math.max(0, world.level - world.terrain.heightAt(x, z));
}

export class Carp {
  readonly position = new THREE.Vector3();
  /** Para onde olha (rad): 0 = +z. */
  heading: number;
  speed = SPEED.cruise;
  /** Segundos que ainda foge. */
  fleeing = 0;
  private turn = 0;
  private readonly pose: CarpPose = { phase: 0, beat: 0.4, bend: 0 };
  /** Quanto abaixo da superfície gosta de nadar (m). */
  private readonly depth: number;

  constructor(
    readonly variant: CarpVariant,
    readonly rig: CarpRig,
    readonly home: THREE.Vector3,
    readonly seed: number,
    readonly scale: number,
  ) {
    this.heading = cellRandom(seed, 1, 5) * TAU;
    this.depth = CLEAR.top * scale + 0.02 + 0.16 * cellRandom(seed, 2, 5);
    this.pose.phase = cellRandom(seed, 3, 5) * TAU;
    rig.object.scale.setScalar(scale);
    rig.object.rotation.order = 'YXZ';
  }

  /** Solta a carpa num ponto (já dentro d'água). */
  place(world: CarpWorld, x: number, z: number): void {
    this.position.set(x, this.swimHeight(world, x, z, 0), z);
    this.apply(0);
  }

  update(dt: number, time: number, world: CarpWorld, watcher: THREE.Vector3 | null): void {
    const { position: p } = this;
    // Susto: a Nagi perto, na água ou na beira dela
    if (watcher && watcher.y < world.level + 2.5 && Math.hypot(watcher.x - p.x, watcher.z - p.z) < SCARE) this.fleeing = FLEE_TIME;
    else this.fleeing = Math.max(0, this.fleeing - dt);
    const flee = this.fleeing > 0;

    // Rumo: um passeio ondulado; fugindo, para longe da Nagi
    let steer = drift.noise3(time * 0.22, this.seed * 0.37, 1.7) * 1.1;
    if (flee && watcher) steer = turnTo(this.heading, Math.atan2(p.x - watcher.x, p.z - watcher.z)) * 4;
    // De volta para o cardume, se foi longe ou se a água à frente não serve (rasa demais, ou funda)
    const ahead = 0.5 + this.speed * 1.2;
    const depthAhead = column(world, p.x + Math.sin(this.heading) * ahead, p.z + Math.cos(this.heading) * ahead);
    const tooDeep = flee ? SWIM_COLUMN.fleeing : SWIM_COLUMN.max;
    const blocked = depthAhead < SWIM_COLUMN.min + 0.08 || depthAhead > tooDeep;
    const away = Math.hypot(this.home.x - p.x, this.home.z - p.z);
    if (blocked || (!flee && away > ROAM)) {
      const back = turnTo(this.heading, Math.atan2(this.home.x - p.x, this.home.z - p.z));
      // de costas para o cardume, escolhe um lado e gira
      steer = (Math.abs(back) > 2.8 ? 2.8 * (cellRandom(this.seed, 4, 5) < 0.5 ? -1 : 1) : back) * (blocked ? 3 : 1.2);
    }
    this.turn += (THREE.MathUtils.clamp(steer, -3.2, 3.2) - this.turn) * ease(flee ? 9 : 3, dt);
    this.heading += this.turn * dt;

    // Passo: anda um pouco, para um pouco; fugindo, dispara
    const lazy = drift.noise3(time * 0.09, this.seed * 0.53, 7.3);
    const wanted = flee ? SPEED.flee : blocked ? SPEED.cruise * 0.5 : lazy > 0.25 ? SPEED.idle : SPEED.cruise * (0.75 + 0.5 * cellRandom(this.seed, 6, 5));
    this.speed += (wanted - this.speed) * ease(flee ? 7 : 1.4, dt);
    const nx = p.x + Math.sin(this.heading) * this.speed * dt;
    const nz = p.z + Math.cos(this.heading) * this.speed * dt;
    // Nunca sai da água: sem fundo à frente, fica onde está e continua virando
    if (column(world, nx, nz) >= SWIM_COLUMN.min) {
      p.x = nx;
      p.z = nz;
    } else this.speed *= 1 - ease(8, dt);
    const bob = drift.noise3(time * 0.3, this.seed * 0.71, 3.9) * 0.03;
    p.y += (this.swimHeight(world, p.x, p.z, flee ? 0.45 : bob) - p.y) * ease(flee ? 3 : 1.5, dt);
    // O alvo já respeita o fundo e a superfície; a altura suavizada, numa rampa do fundo, não pode furar
    p.y = THREE.MathUtils.clamp(p.y, this.floor(world, p.x, p.z), world.level - CLEAR.top * this.scale);

    const { pose } = this;
    pose.phase += (2.2 + 13 * this.speed) * dt;
    pose.beat += (Math.min(1, this.speed / 0.9) - pose.beat) * ease(5, dt);
    pose.bend += (THREE.MathUtils.clamp(this.turn / 3.2, -1, 1) - pose.bend) * ease(6, dt);
    this.apply(pose.bend);
  }

  /** Menor altura do meio do corpo em (x, z): a barriga não raspa no fundo. */
  private floor(world: CarpWorld, x: number, z: number): number {
    return Math.min(world.terrain.heightAt(x, z) + CLEAR.bottom * this.scale, world.level - CLEAR.top * this.scale);
  }

  /** Altura do meio do corpo: `extra` metros abaixo da profundidade de costume, sem furar a água nem o fundo. */
  private swimHeight(world: CarpWorld, x: number, z: number, extra: number): number {
    return THREE.MathUtils.clamp(world.level - this.depth - extra, this.floor(world, x, z), world.level - CLEAR.top * this.scale);
  }

  private apply(bend: number): void {
    const { object } = this.rig;
    object.position.copy(this.position);
    // inclina um pouco para dentro da curva
    object.rotation.set(0, this.heading, -bend * 0.18);
    poseCarp(this.rig, this.pose);
  }
}

/** As carpas de uma água do mapa. */
export class Carps {
  readonly object = new THREE.Group();
  readonly carps: Carp[] = [];
  /** Multiplica a distância até onde as carpas são desenhadas (nível de qualidade). */
  range = 1;
  private frame = 0;

  constructor(
    private readonly model: GLTF | null,
    private readonly world: CarpWorld,
  ) {
    this.object.name = 'carps';
    if (model && !model.scene.userData.carpReady) {
      applyRetroMaterials(model.scene);
      model.scene.traverse((obj) => {
        const mesh = obj as THREE.Mesh;
        if (!mesh.isMesh) return;
        // As nadadeiras são placas: a luz bate igual nos dois lados. Debaixo d'água, sem sombra própria
        lightBothSides(mesh.material as THREE.Material);
        mesh.castShadow = false;
      });
      model.scene.userData.carpReady = true;
    }
    const salt = (world.salt ?? 0) * 16 + 3400;
    const spots = findShoals(world, salt, Math.max(1, Math.ceil(world.count / 3)));
    if (spots.length === 0) return;
    for (let i = 0; i < world.count; i++) {
      const seed = salt + 50 + i * 10;
      // Cada uma num cardume sorteado: as pelagens se misturam
      const home = spots[Math.floor(cellRandom(seed, 9, 5) * spots.length)];
      const variant = MIX[i % MIX.length];
      const carp = new Carp(variant, this.makeRig(variant), home, seed, 0.8 + 0.45 * cellRandom(seed, 7, 5));
      // Em volta do ponto do cardume, onde ainda houver fundo
      let x = home.x;
      let z = home.z;
      for (let k = 0; k < 6; k++) {
        const angle = cellRandom(seed, 8 + k, 5) * TAU;
        const radius = 1 + 3 * cellRandom(seed, 20 + k, 5);
        const cx = home.x + Math.sin(angle) * radius;
        const cz = home.z + Math.cos(angle) * radius;
        const depth = column(world, cx, cz);
        if (depth < SWIM_COLUMN.min + 0.1 || depth > SWIM_COLUMN.max) continue;
        x = cx;
        z = cz;
        break;
      }
      carp.place(world, x, z);
      this.carps.push(carp);
      this.object.add(carp.rig.object);
    }
  }

  update(dt: number, time: number, watcher: THREE.Vector3 | null, eye?: THREE.Vector3): void {
    if (dt <= 0) return;
    const step = Math.min(dt, 0.05);
    const reach = SIGHT * this.range;
    this.frame++;
    this.carps.forEach((carp, i) => {
      // Longe da câmera a carpa continua nadando, mas não é desenhada e é atualizada menos vezes
      const seen = !eye || eye.distanceToSquared(carp.position) < reach * reach;
      if (seen) carp.update(step, time, this.world, watcher);
      else if ((this.frame + i) % UNSEEN_EVERY === 0) carp.update(Math.min(step * UNSEEN_EVERY, 0.1), time, this.world, watcher);
      if (eye) carp.rig.object.visible = seen;
    });
  }

  /** Uma carpa da pelagem: do arquivo com as três, fica só o esqueleto dela (com a malha junto). */
  private makeRig(variant: CarpVariant): CarpRig {
    if (!this.model) return referenceRig(CARP_SKELETON);
    const all = cloneSkinned(this.model.scene);
    const own = all.getObjectByName(`carp-${variant}-rig`);
    if (!own) {
      console.warn(`A pelagem "${variant}" não veio no modelo da carpa`);
      return referenceRig(CARP_SKELETON);
    }
    own.traverse((obj) => {
      // A caixa de recorte de malhas com pele não acompanha a animação
      if ((obj as THREE.SkinnedMesh).isSkinnedMesh) obj.frustumCulled = false;
    });
    const holder = new THREE.Group();
    holder.name = `carp-${variant}`;
    holder.add(own);
    return { ...rigOf(own), object: holder };
  }
}

/** Carrega o modelo das carpas. Se ainda não foi gerado, o mundo abre sem elas desenhadas. */
export async function loadCarpModel(load: (url: string) => Promise<GLTF>): Promise<GLTF | null> {
  try {
    return await load(CARP_MODEL_URL);
  } catch (err) {
    console.warn('O modelo das carpas não carregou', err);
    return null;
  }
}

/** Pontos de cardume: na faixa de fundo em que dá para vê-las, sorteados e afastados uns dos outros. */
function findShoals(world: CarpWorld, salt: number, wanted: number): THREE.Vector3[] {
  const { terrain } = world;
  const candidates: { x: number; z: number; roll: number }[] = [];
  for (const { at: x } of anchoredSteps(terrain.minX + 3, terrain.maxX - 1, -125, 3)) {
    for (const { at: z } of anchoredSteps(terrain.minZ + 3, terrain.maxZ - 1, -125, 3)) {
      const depth = column(world, x, z);
      if (depth < HOME_COLUMN.min || depth > HOME_COLUMN.max) continue;
      candidates.push({ x, z, roll: cellRandom(x, z, salt) });
    }
  }
  candidates.sort((a, b) => a.roll - b.roll);
  const out: THREE.Vector3[] = [];
  for (const apart of [16, 9, 0]) {
    for (const c of candidates) {
      if (out.length >= wanted) return out;
      if (out.some((o) => Math.hypot(o.x - c.x, o.z - c.z) < Math.max(apart, 0.1))) continue;
      out.push(new THREE.Vector3(c.x, world.level, c.z));
    }
  }
  return out;
}
