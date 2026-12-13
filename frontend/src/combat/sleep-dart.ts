import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import { sleepConfig as cfg } from '../data/config';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { ItemModels } from '../inventory/item-art';
import { sightIgnored } from '../world/stealth';
import type { ToolUser } from './lob';
import { sphereTouchesTarget, type CombatTarget, type CombatTargets } from './targets';

/** O que aconteceu com um dardo (para o som): soprado, acertou alguém, ou caiu. */
export interface DartEvent {
  readonly kind: 'blow' | 'target' | 'miss';
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly target?: CombatTarget;
  /** No acerto: fez dormir (ou só deixou tonto). */
  readonly slept?: boolean;
}

/** O que o dardo precisa do jogo (o mesmo da kunai, sem recolher do chão). */
export interface SleepDartDeps {
  physics: Physics;
  scene: THREE.Scene;
  targets: CombatTargets;
  /** De onde sai (a mão dela; o dardo sobe `sleepConfig.rise` até a boca) e para onde ela olha (rad). */
  origin(): { from: THREE.Vector3; facing: number };
  /** O alvo travado agora (ou null). */
  lockTarget(): CombatTarget | null;
  /** O corpo da Nagi, que o dardo ignora (o colisor ou o corpo rígido). */
  ignore(): unknown;
  /**
   * Os modelos dos itens. O sleep-dart.glb é o jogo inteiro (a zarabatana de 35 cm e dois dardos),
   * que não serve para o voo: no ar vai o modelo só do dardo (`sleep-dart-flight`, de
   * tools/blender/build-item-sleep-dart-flight.py). Sem modelos (nos testes), um dardinho feito aqui.
   */
  models?: ItemModels | null;
  /** Avisa o que aconteceu (o sopro, a picada). */
  onEvent?(event: DartEvent): void;
}

/** Um dardo no ar. */
interface Flight {
  readonly pos: THREE.Vector3;
  readonly vel: THREE.Vector3;
  readonly from: { readonly x: number; readonly z: number };
  traveled: number;
  life: number;
  readonly mesh: THREE.Object3D;
}

/** O modelo vai de ponta em +x. */
const MODEL_AXIS = new THREE.Vector3(1, 0, 0);
/** A agulha e o cone de papel (m), como no build-item-sleep-dart.py. */
const NEEDLE = 0.064;
const CONE = 0.038;
const CONE_RADIUS = 0.0066;

let needleGeometry: THREE.CylinderGeometry | null = null;
let coneGeometry: THREE.ConeGeometry | null = null;
let needleMaterial: THREE.MeshLambertMaterial | null = null;
let paperMaterial: THREE.MeshLambertMaterial | null = null;

/**
 * O dardo de sono (docs/design/mechanics.md, Itens): soprado pela zarabatana, voa reto, rápido e sem
 * barulho nenhum (não gera ruído: nem no sopro, nem onde cai); quem leva fora do alerta dorme
 * (`CombatTarget.sleep`). Quem não dorme (os bonecos, as lanternas) não sente nada: o dardo não tira
 * vida. Errou: some (não vira item no chão).
 *
 * A mira é a da kunai: no alvo travado; sem trava, no alvo vivo mais perto do cone à frente, com a
 * linha livre; sem ninguém, reto à frente. A cada passo, o segmento do voo contra os alvos do registro
 * (amostras de esfera contra a cápsula) e um raio do Rapier contra o mundo, ignorando o corpo da Nagi
 * e os corpos que não tapam a visão (`sightIgnored`: inimigos, Mogu). O que vier primeiro leva.
 */
export class SleepDartShooter implements ToolUser {
  private readonly flights: Flight[] = [];
  private cool = 0;
  private readonly ray = new RAPIER.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: -1, z: 0 });

  constructor(protected readonly deps: SleepDartDeps) {}

  /** Quantos dardos estão no ar (para os testes e o debug). */
  get flying(): number {
    return this.flights.length;
  }

  can(): boolean {
    return this.cool <= 0;
  }

  /** Sopra (o item já saiu do inventário). Devolve se saiu. */
  use(): boolean {
    if (!this.can()) return false;
    const { from: hand, facing } = this.deps.origin();
    const from = hand.clone();
    from.y += cfg.rise;
    const vel = this.aim(from, facing);
    const mesh = this.makeMesh();
    mesh.position.copy(from);
    mesh.quaternion.setFromUnitVectors(MODEL_AXIS, vel.clone().normalize());
    this.deps.scene.add(mesh);
    this.flights.push({ pos: from.clone(), vel, from: { x: from.x, z: from.z }, traveled: 0, life: 0, mesh });
    this.cool = cfg.cooldown;
    this.deps.onEvent?.({ kind: 'blow', x: from.x, y: from.y, z: from.z });
    return true;
  }

  /** Passo fixo: o voo. O dardo não faz barulho: a lista de ruídos sai sempre vazia. */
  fixedUpdate(dt: number): NoiseEvent[] {
    this.cool = Math.max(0, this.cool - dt);
    for (let i = this.flights.length - 1; i >= 0; i--) {
      const f = this.flights[i];
      if (!this.advance(f, dt)) continue;
      this.flights.splice(i, 1);
      f.mesh.removeFromParent();
    }
    return [];
  }

  /** Todo quadro: o modelo acompanha o voo, de ponta para a frente. */
  render(_frameDt: number): void {
    const dir = new THREE.Vector3();
    for (const f of this.flights) {
      f.mesh.position.copy(f.pos);
      if (f.vel.lengthSq() > 1e-6) f.mesh.quaternion.setFromUnitVectors(MODEL_AXIS, dir.copy(f.vel).normalize());
    }
  }

  /** Some com os dardos no ar (troca de mapa). */
  clear(): void {
    for (const f of this.flights) f.mesh.removeFromParent();
    this.flights.length = 0;
    this.cool = 0;
  }

  /**
   * A velocidade inicial: no pescoço do alvo travado; sem trava, no alvo vivo mais perto dentro do
   * cone à frente; sem ninguém, reto à frente (a `ahead` m, na altura da boca). A subida compensa a
   * gravidade leve, para chegar no ponto.
   */
  private aim(from: THREE.Vector3, facing: number): THREE.Vector3 {
    const locked = this.deps.lockTarget();
    const target = locked && locked.alive ? locked : this.assist(from, facing);
    const to = new THREE.Vector3();
    if (target) to.set(target.position.x, target.position.y + target.height * cfg.chest, target.position.z);
    else to.set(from.x + Math.sin(facing) * cfg.ahead, from.y, from.z + Math.cos(facing) * cfg.ahead);
    const v = to.sub(from);
    const dist = v.length();
    if (dist < 1e-3) return new THREE.Vector3(Math.sin(facing), 0, Math.cos(facing)).multiplyScalar(cfg.speed);
    const t = dist / cfg.speed;
    v.y += 0.5 * cfg.gravity * t * t;
    return v.normalize().multiplyScalar(cfg.speed);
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
      if (!this.lineClear(from, t.position.x, t.position.y + t.height * cfg.chest, t.position.z)) continue;
      best = t;
      bestD = d;
    }
    return best;
  }

  /** Um passo do voo de `f`. Devolve true se ele parou (acertou, bateu no mundo ou se perdeu). */
  private advance(f: Flight, dt: number): boolean {
    f.life += dt;
    f.vel.y -= (f.traveled >= cfg.maxRange ? cfg.fallGravity : cfg.gravity) * dt;
    const step = f.vel.clone().multiplyScalar(dt);
    const len = step.length();
    if (len < 1e-6) return false;
    const dir = step.clone().divideScalar(len);
    const struck = this.targetAlong(f.pos, step, len);
    const wall = this.castRay(f.pos, dir, len);
    const wallD = wall ? wall.timeOfImpact : Infinity;
    if (struck && struck.d <= wallD) {
      const at = f.pos.clone().addScaledVector(dir, struck.d);
      const slept = struck.target.sleep?.(cfg.seconds, f.from) ?? false;
      this.deps.onEvent?.({ kind: 'target', x: at.x, y: at.y, z: at.z, target: struck.target, slept });
      return true;
    }
    if (wall) {
      // Bateu no mundo: a agulha se perde (sem item no chão, sem barulho)
      const at = f.pos.clone().addScaledVector(dir, wallD);
      this.deps.onEvent?.({ kind: 'miss', x: at.x, y: at.y, z: at.z });
      return true;
    }
    f.pos.add(step);
    f.traveled += len;
    // No ar demais (caiu num buraco sem fundo, saiu do mapa): perdido
    return f.life > cfg.maxLife || f.pos.y < -200;
  }

  /** O primeiro alvo vivo que o segmento (de `from`, `step`) encosta, e a que distância. */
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

  /** O que o dardo atravessa: o corpo da Nagi, os sensores e os corpos que não tapam a visão. */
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

  /** A linha de `from` até (x, y, z) passa sem bater no mundo? */
  private lineClear(from: THREE.Vector3, x: number, y: number, z: number): boolean {
    const d = new THREE.Vector3(x - from.x, y - from.y, z - from.z);
    const len = d.length();
    if (len < 1e-3) return true;
    return this.castRay(from, d.divideScalar(len), len) === null;
  }

  /**
   * O dardo em voo (o centro na origem, a ponta em +x): o modelo só do dardo, se houver; senão a
   * agulha de ferro escuro e, atrás, o cone de papel washi que veda o furo da zarabatana.
   */
  private makeMesh(): THREE.Object3D {
    const model = this.deps.models?.instance('sleep-dart-flight', 'center');
    if (model) return model;
    needleGeometry ??= new THREE.CylinderGeometry(0.0012, 0.0012, NEEDLE, 4, 1).rotateZ(-Math.PI / 2).translate(NEEDLE / 2 - (NEEDLE + CONE) / 2 + CONE, 0, 0);
    // O cone: a boca larga atrás (-x), afinando para a agulha
    coneGeometry ??= new THREE.ConeGeometry(CONE_RADIUS, CONE, 6, 1, true).rotateZ(-Math.PI / 2).translate(CONE / 2 - (NEEDLE + CONE) / 2, 0, 0);
    needleMaterial ??= new THREE.MeshLambertMaterial({ color: '#3a3b3d' });
    paperMaterial ??= new THREE.MeshLambertMaterial({ color: '#e6dcc4', side: THREE.DoubleSide });
    const group = new THREE.Group();
    group.name = 'sleep-dart';
    group.add(new THREE.Mesh(needleGeometry, needleMaterial), new THREE.Mesh(coneGeometry, paperMaterial));
    return group;
  }
}
