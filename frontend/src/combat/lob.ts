import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import { lobConfig as cfg } from '../data/config';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { ItemModels } from '../inventory/item-art';
import { sightIgnored } from '../world/stealth';
import { sphereTouchesTarget, type CombatTarget, type CombatTargets } from './targets';

/**
 * O que cada ferramenta da barra oferece ao main.ts (a pedrinha, a bomba de fumaça, os estrepes, o
 * dardo de sono): dá para usar agora, usar (na deixa do gesto), o passo fixo (os ruídos que fez), o
 * quadro e a limpeza na troca de mapa.
 */
export interface ToolUser {
  can(): boolean;
  use(): boolean;
  fixedUpdate(dt: number): NoiseEvent[];
  render(frameDt: number): void;
  clear(): void;
}

/** O que o arremesso em arco precisa do jogo (o main.ts monta; é o mesmo para todas as ferramentas). */
export interface LobDeps {
  physics: Physics;
  scene: THREE.Scene;
  targets: CombatTargets;
  /** De onde sai (a mão dela) e para onde ela olha (rad). */
  origin(): { from: THREE.Vector3; facing: number };
  /** O alvo travado agora (ou null). */
  lockTarget(): CombatTarget | null;
  /** O corpo da Nagi, que o objeto ignora (o colisor ou o corpo rígido). */
  ignore(): unknown;
  /** Os modelos dos itens: o objeto em voo é o .glb do item (sem eles, uma bolinha). */
  models?: ItemModels | null;
}

/** Onde o objeto pousou (ou bateu). */
export interface LobLanding {
  readonly item: string;
  /** O ponto do impacto. */
  readonly at: THREE.Vector3;
  /** A normal da superfície onde bateu (null quando bateu num alvo). */
  readonly normal: { readonly x: number; readonly y: number; readonly z: number } | null;
  /** O alvo em que bateu (só com `hitsTargets`). */
  readonly target: CombatTarget | null;
  /** De onde foi jogado. */
  readonly from: THREE.Vector3;
  /** O rumo do voo no chão, unitário (para espalhar à frente, empurrar). */
  readonly dirX: number;
  readonly dirZ: number;
}

/** Um arremesso: qual item voa, até onde e o que fazer quando pousar. */
export interface LobShot {
  /** O modelo do item (ItemModels) que voa. */
  readonly item: string;
  /** Até onde vai (m), no alvo ou não: mais longe que isso, o ponto vem para perto. */
  readonly range: number;
  /** Sem alvo, cai a esta distância à frente dela (m). */
  readonly ahead: number;
  /** Bate nos alvos no caminho (senão os atravessa e só para no mundo). */
  readonly hitsTargets?: boolean;
  /** Mira o peito do alvo (a pedrinha) ou os pés (a bomba). */
  readonly aimAt?: 'chest' | 'feet';
  /**
   * Ignora o alvo travado e a ajuda de mira: cai sempre a `ahead` m à frente (os estrepes, que são
   * para o caminho dele, não para cima dele: no alvo, viravam um golpe de 1 de dano à distância).
   */
  readonly aheadOnly?: boolean;
  /** Gira no ar (graus por segundo; 0 voa de pé, como a bomba). */
  readonly spin?: number;
  onLand(landing: LobLanding): void;
}

/** Um objeto no ar. */
interface Flight {
  readonly shot: LobShot;
  readonly from: THREE.Vector3;
  readonly pos: THREE.Vector3;
  readonly vel: THREE.Vector3;
  readonly facing: number;
  life: number;
  readonly mesh: THREE.Object3D;
}

const DOWN = { x: 0, y: -1, z: 0 };
/** Altura da mão sobre o chão, quando não há chão debaixo para medir. */
const HAND_HEIGHT = 1.35;
/** O peito do alvo, em fração da altura. */
const CHEST = 0.6;

let fallbackGeometry: THREE.SphereGeometry | null = null;
let fallbackMaterial: THREE.MeshLambertMaterial | null = null;

/**
 * O arremesso em arco, comum às ferramentas que caem no chão (a pedrinha, a bomba de fumaça, os
 * estrepes): mira no alvo travado; sem trava, no alvo mais perto no cone à frente (a mesma ajuda da
 * kunai); sem ninguém, no chão a `ahead` m. O voo é uma parábola (gravidade `lobConfig.gravity`),
 * com o tempo de voo pela distância, e a cada passo um raio do Rapier contra o mundo (ignorando o
 * corpo dela e os corpos de `sightIgnored`) e, se pedido, esferas contra os alvos. Pousou ou bateu:
 * `onLand`, uma vez, e o objeto some (quem quiser deixa algo no lugar).
 */
export class Lobber {
  private readonly flights: Flight[] = [];
  private cool = 0;
  private readonly ray = new RAPIER.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: -1, z: 0 });

  constructor(protected readonly deps: LobDeps) {}

  /** Quantos objetos estão no ar. */
  get flying(): number {
    return this.flights.length;
  }

  canThrow(): boolean {
    return this.cool <= 0;
  }

  /** Joga (o item já saiu do inventário, ou sai na volta). Devolve se saiu. */
  throw(shot: LobShot): boolean {
    if (!this.canThrow()) return false;
    const { from, facing } = this.deps.origin();
    const vel = this.aim(shot, from, facing);
    const mesh = this.makeMesh(shot.item);
    mesh.position.copy(from);
    this.deps.scene.add(mesh);
    this.flights.push({ shot, from: from.clone(), pos: from.clone(), vel, facing, life: 0, mesh });
    this.cool = cfg.cooldown;
    return true;
  }

  /** Passo fixo: o voo; quem pousa chama o `onLand` do arremesso. */
  fixedUpdate(dt: number): void {
    this.cool = Math.max(0, this.cool - dt);
    for (let i = this.flights.length - 1; i >= 0; i--) {
      const f = this.flights[i];
      if (!this.advance(f, dt)) continue;
      this.flights.splice(i, 1);
      f.mesh.removeFromParent();
    }
  }

  /** Todo quadro: o modelo acompanha o voo, girando. */
  render(frameDt: number): void {
    for (const f of this.flights) {
      f.mesh.position.copy(f.pos);
      const spin = f.shot.spin ?? 360;
      if (spin) f.mesh.rotateX(THREE.MathUtils.degToRad(spin) * frameDt);
    }
  }

  /** Some com o que está no ar (troca de mapa). */
  clear(): void {
    for (const f of this.flights) f.mesh.removeFromParent();
    this.flights.length = 0;
    this.cool = 0;
  }

  /**
   * O ponto de chegada e a velocidade inicial: no alvo (peito ou pés), ou no chão à frente; mais
   * longe que `range`, o ponto vem para `range`. O tempo de voo é a distância no ritmo `pace`.
   */
  private aim(shot: LobShot, from: THREE.Vector3, facing: number): THREE.Vector3 {
    const locked = shot.aheadOnly ? null : this.deps.lockTarget();
    const target = shot.aheadOnly ? null : locked && locked.alive ? locked : this.assist(from, facing);
    const to = new THREE.Vector3();
    if (target) {
      const up = shot.aimAt === 'chest' ? target.height * CHEST : 0;
      to.set(target.position.x, target.position.y + up, target.position.z);
    } else {
      const x = from.x + Math.sin(facing) * shot.ahead;
      const z = from.z + Math.cos(facing) * shot.ahead;
      to.set(x, this.groundBelow(x, from.y + 1, z) ?? from.y - HAND_HEIGHT, z);
    }
    const flat = Math.hypot(to.x - from.x, to.z - from.z);
    if (flat > shot.range) {
      const k = shot.range / flat;
      to.x = from.x + (to.x - from.x) * k;
      to.z = from.z + (to.z - from.z) * k;
      to.y = this.groundBelow(to.x, from.y + 1, to.z) ?? to.y;
    }
    const t = THREE.MathUtils.clamp(from.distanceTo(to) / cfg.pace, cfg.minFlight, cfg.maxFlight);
    const v = to.sub(from).divideScalar(t);
    v.y += 0.5 * cfg.gravity * t;
    return v;
  }

  /** A ajuda de mira: o alvo travável e vivo mais perto, no cone à frente, com a linha livre. */
  private assist(from: THREE.Vector3, facing: number): CombatTarget | null {
    const cone = THREE.MathUtils.degToRad(cfg.assistCone);
    let best: CombatTarget | null = null;
    let bestD = cfg.assistRange;
    for (const t of this.deps.targets.lockable()) {
      const dx = t.position.x - from.x;
      const dz = t.position.z - from.z;
      const d = Math.hypot(dx, dz);
      if (d > bestD || d < 0.2) continue;
      const off = Math.abs(THREE.MathUtils.euclideanModulo(Math.atan2(dx, dz) - facing + Math.PI, Math.PI * 2) - Math.PI);
      if (off > cone) continue;
      if (!this.lineClear(from, t.position.x, t.position.y + t.height * CHEST, t.position.z)) continue;
      best = t;
      bestD = d;
    }
    return best;
  }

  /** Um passo do voo. Devolve true se pousou (ou se perdeu). */
  private advance(f: Flight, dt: number): boolean {
    f.life += dt;
    f.vel.y -= cfg.gravity * dt;
    const step = f.vel.clone().multiplyScalar(dt);
    const len = step.length();
    if (len < 1e-6) return false;
    const dir = step.clone().divideScalar(len);
    const struck = f.shot.hitsTargets ? this.targetAlong(f.pos, step, len) : null;
    const wall = this.castRay(f.pos, dir, len);
    const wallD = wall ? wall.timeOfImpact : Infinity;
    if (struck && struck.d <= wallD) {
      this.land(f, f.pos.clone().addScaledVector(dir, struck.d), null, struck.target, dir);
      return true;
    }
    if (wall) {
      this.land(f, f.pos.clone().addScaledVector(dir, wallD), wall.normal, null, dir);
      return true;
    }
    f.pos.add(step);
    return f.life > cfg.maxLife || f.pos.y < -200;
  }

  private land(f: Flight, at: THREE.Vector3, normal: LobLanding['normal'], target: CombatTarget | null, dir: THREE.Vector3): void {
    let dirX = dir.x;
    let dirZ = dir.z;
    const flat = Math.hypot(dirX, dirZ);
    if (flat > 1e-4) [dirX, dirZ] = [dirX / flat, dirZ / flat];
    else [dirX, dirZ] = [Math.sin(f.facing), Math.cos(f.facing)];
    const n = normal ? { x: normal.x, y: normal.y, z: normal.z } : null;
    f.shot.onLand({ item: f.shot.item, at, normal: n, target, from: f.from.clone(), dirX, dirZ });
  }

  /** O primeiro alvo vivo que o segmento encosta, e a que distância. */
  private targetAlong(from: THREE.Vector3, step: THREE.Vector3, len: number): { target: CombatTarget; d: number } | null {
    const alive = this.deps.targets.all.filter((t) => t.alive);
    if (alive.length === 0) return null;
    const n = Math.max(1, Math.ceil(len / cfg.sampleStep));
    for (let i = 0; i <= n; i++) {
      const k = i / n;
      const x = from.x + step.x * k;
      const y = from.y + step.y * k;
      const z = from.z + step.z * k;
      for (const t of alive) if (sphereTouchesTarget(x, y, z, cfg.hitRadius, t)) return { target: t, d: len * k };
    }
    return null;
  }

  /** O que o objeto atravessa: o corpo da Nagi, os sensores e os corpos que não tapam a visão. */
  private readonly passThrough = (c: RAPIER.Collider): boolean => {
    const ignored = this.deps.ignore();
    if (c === ignored || (ignored && c.parent() === ignored)) return false;
    return !sightIgnored.has(c.handle);
  };

  private castRay(from: THREE.Vector3, dir: THREE.Vector3, len: number): RAPIER.RayColliderIntersection | null {
    this.ray.origin = { x: from.x, y: from.y, z: from.z };
    this.ray.dir = { x: dir.x, y: dir.y, z: dir.z };
    return this.deps.physics.world.castRayAndGetNormal(this.ray, len, true, RAPIER.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, this.passThrough);
  }

  private lineClear(from: THREE.Vector3, x: number, y: number, z: number): boolean {
    const d = new THREE.Vector3(x - from.x, y - from.y, z - from.z);
    const len = d.length();
    if (len < 1e-3) return true;
    return this.castRay(from, d.divideScalar(len), len) === null;
  }

  /** A altura do chão debaixo de (x, z), a partir de `y`; null se não há nada. */
  groundBelow(x: number, y: number, z: number): number | null {
    this.ray.origin = { x, y: y + 0.3, z };
    this.ray.dir = DOWN;
    const hit = this.deps.physics.world.castRay(this.ray, 80, true, RAPIER.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, this.passThrough);
    return hit ? y + 0.3 - hit.timeOfImpact : null;
  }

  private makeMesh(item: string): THREE.Object3D {
    const model = this.deps.models?.instance(item, 'center');
    if (model) return model;
    fallbackGeometry ??= new THREE.SphereGeometry(0.05, 8, 6);
    fallbackMaterial ??= new THREE.MeshLambertMaterial({ color: '#5a5650' });
    const mesh = new THREE.Mesh(fallbackGeometry, fallbackMaterial);
    mesh.name = item;
    return mesh;
  }
}
