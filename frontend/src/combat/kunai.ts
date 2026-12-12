import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import { kunaiConfig as cfg } from '../data/config';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { ItemModels } from '../inventory/item-art';
import { sightIgnored } from '../world/stealth';
import { sphereTouchesTarget, type CombatTarget, type CombatTargets, type Hit } from './targets';

/** O que aconteceu com uma kunai (para o som e o efeito): saiu da mão, acertou alguém, cravou ou caiu. */
export interface KunaiEvent {
  /** `throw`: saiu da mão; `target`: acertou um alvo; `wall`: cravou numa parede; `ground`: bateu no chão. */
  readonly kind: 'throw' | 'target' | 'wall' | 'ground';
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** No acerto: quem levou, e se o golpe contou. */
  readonly target?: CombatTarget;
  readonly counted?: boolean;
}

/** O que a kunai precisa do jogo (o main.ts monta). */
export interface KunaiDeps {
  physics: Physics;
  scene: THREE.Scene;
  targets: CombatTargets;
  /** De onde sai (a mão dela, mais ou menos) e para onde ela olha (rad). */
  origin(): { from: THREE.Vector3; facing: number };
  /** O alvo travado agora (ou null). */
  lockTarget(): CombatTarget | null;
  /** O corpo da Nagi, que a kunai ignora (o colisor ou o corpo rígido). */
  ignore(): unknown;
  /** Deixa uma kunai no chão para recolher. */
  drop(at: THREE.Vector3): void;
  /** Os modelos dos itens: a kunai em voo é o kunai.glb (sem eles, uma caixinha). */
  models?: ItemModels | null;
  /** Avisa o que aconteceu (o som de jogar, do acerto, da lâmina na madeira ou no chão). */
  onEvent?(event: KunaiEvent): void;
}

/** Uma kunai no ar. */
interface Flight {
  readonly pos: THREE.Vector3;
  readonly vel: THREE.Vector3;
  /** Para onde ela olhava ao jogar (o empurrão, se o voo for na vertical). */
  readonly facing: number;
  traveled: number;
  life: number;
  readonly mesh: THREE.Object3D;
}

/** Uma kunai cravada numa parede, esperando para cair no chão como item. */
interface Stuck {
  readonly mesh: THREE.Object3D;
  left: number;
  /** Onde ela cai (o chão debaixo do ponto onde cravou). */
  readonly dropAt: THREE.Vector3;
}

/** A ponta da lâmina, do centro do modelo (o kunai.glb: a lâmina vai em +x, 0,226 m de ponta a ponta). */
const TIP = 0.113;
const MODEL_AXIS = new THREE.Vector3(1, 0, 0);
const DOWN = { x: 0, y: -1, z: 0 };
/** Altura da mão sobre o chão, quando não há chão debaixo dela para medir. */
const HAND_HEIGHT = 1.35;

let fallbackGeometry: THREE.BoxGeometry | null = null;
let fallbackMaterial: THREE.MeshLambertMaterial | null = null;

/**
 * A kunai (docs/design/mechanics.md, Itens): R joga, no alvo travado ou reto com ajuda de mira;
 * voa reta e rápida, tira 1 de vida de quem acerta, crava no chão ou na parede (e vira item para
 * recolher), corta a corda das lanternas e faz barulho onde bate.
 *
 * A cada passo: o segmento do voo contra os alvos do registro (amostras de esfera contra a cápsula)
 * e um raio do Rapier contra o mundo, ignorando o corpo da Nagi e os corpos dos inimigos (que contam
 * como alvos, não como parede). O que vier primeiro no caminho leva.
 */
export class KunaiThrower {
  private readonly flights: Flight[] = [];
  private readonly stuckList: Stuck[] = [];
  private cool = 0;
  private readonly ray = new RAPIER.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: -1, z: 0 });

  constructor(protected readonly deps: KunaiDeps) {}

  /** Quantas kunai estão no ar (para os testes e o debug). */
  get flying(): number {
    return this.flights.length;
  }

  /** Quantas estão cravadas em paredes. */
  get stuck(): number {
    return this.stuckList.length;
  }

  /** Dá para jogar agora? */
  canThrow(): boolean {
    return this.cool <= 0;
  }

  /** Joga (o item já saiu do inventário). Devolve se saiu. */
  throw(): boolean {
    if (!this.canThrow()) return false;
    const { from, facing } = this.deps.origin();
    const vel = this.aim(from, facing);
    const mesh = this.makeMesh();
    mesh.position.copy(from);
    mesh.quaternion.setFromUnitVectors(MODEL_AXIS, vel.clone().normalize());
    this.deps.scene.add(mesh);
    this.flights.push({ pos: from.clone(), vel, facing, traveled: 0, life: 0, mesh });
    this.cool = cfg.cooldown;
    this.deps.onEvent?.({ kind: 'throw', x: from.x, y: from.y, z: from.z });
    return true;
  }

  /** Passo fixo: o voo. Devolve os ruídos de onde bateu. */
  fixedUpdate(dt: number): NoiseEvent[] {
    this.cool = Math.max(0, this.cool - dt);
    const noises: NoiseEvent[] = [];
    for (let i = this.flights.length - 1; i >= 0; i--) {
      const f = this.flights[i];
      if (this.advance(f, dt, noises)) {
        this.flights.splice(i, 1);
        // A cravada fica na parede; as outras somem (no chão, quem aparece é o item)
        if (!this.stuckList.some((s) => s.mesh === f.mesh)) f.mesh.removeFromParent();
      }
    }
    for (let i = this.stuckList.length - 1; i >= 0; i--) {
      const s = this.stuckList[i];
      s.left -= dt;
      if (s.left > 0) continue;
      this.stuckList.splice(i, 1);
      s.mesh.removeFromParent();
      this.deps.drop(s.dropAt.clone());
    }
    return noises;
  }

  /** Todo quadro: o modelo acompanha o voo, de ponta para a frente. */
  render(_frameDt: number): void {
    const dir = new THREE.Vector3();
    for (const f of this.flights) {
      f.mesh.position.copy(f.pos);
      if (f.vel.lengthSq() > 1e-6) f.mesh.quaternion.setFromUnitVectors(MODEL_AXIS, dir.copy(f.vel).normalize());
    }
  }

  /** Some com as kunai em voo e as cravadas (troca de mapa). */
  clear(): void {
    for (const f of this.flights) f.mesh.removeFromParent();
    for (const s of this.stuckList) s.mesh.removeFromParent();
    this.flights.length = 0;
    this.stuckList.length = 0;
    this.cool = 0;
  }

  /**
   * A velocidade inicial: no peito do alvo travado; sem trava, no alvo vivo mais perto dentro do
   * cone à frente; sem ninguém, reto e um pouco para baixo, até o chão a `groundAhead` m. A subida
   * compensa a gravidade leve, para cair no ponto.
   */
  private aim(from: THREE.Vector3, facing: number): THREE.Vector3 {
    const locked = this.deps.lockTarget();
    const target = locked && locked.alive ? locked : this.assist(from, facing);
    const to = new THREE.Vector3();
    if (target) {
      to.set(target.position.x, target.position.y + target.height * cfg.chest, target.position.z);
    } else {
      const ground = this.groundBelow(from.x, from.y, from.z) ?? from.y - HAND_HEIGHT;
      const drop = Math.min(from.y - ground, HAND_HEIGHT * 2);
      to.set(from.x + Math.sin(facing) * cfg.groundAhead, from.y - Math.max(0, drop), from.z + Math.cos(facing) * cfg.groundAhead);
    }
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
      const chestY = t.position.y + t.height * cfg.chest;
      if (!this.lineClear(from, t.position.x, chestY, t.position.z)) continue;
      best = t;
      bestD = d;
    }
    return best;
  }

  /**
   * Um passo do voo de `f`. Devolve true se ela parou (acertou, cravou, caiu ou se perdeu); os
   * ruídos de onde bateu vão para `noises`.
   */
  private advance(f: Flight, dt: number, noises: NoiseEvent[]): boolean {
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
      this.strike(f, struck.target, at, dir);
      noises.push(this.noise(at));
      return true;
    }
    if (wall) {
      const at = f.pos.clone().addScaledVector(dir, wallD);
      const n = wall.normal;
      noises.push(this.noise(at));
      if (n.y >= cfg.groundNormal) {
        // Bateu no chão (ou em cima de algo plano): fica ali, como item para recolher
        this.deps.drop(at.clone());
        this.deps.onEvent?.({ kind: 'ground', x: at.x, y: at.y, z: at.z });
        return true;
      }
      // Parede: crava de ponta, com a lâmina um pouco para dentro; depois de um tempo cai no chão
      f.mesh.position.copy(at).addScaledVector(dir, cfg.embed - TIP);
      f.mesh.quaternion.setFromUnitVectors(MODEL_AXIS, dir);
      const out = new THREE.Vector3(n.x, 0, n.z);
      if (out.lengthSq() > 1e-6) out.normalize().multiplyScalar(0.15);
      const bx = at.x + out.x;
      const bz = at.z + out.z;
      const ground = this.groundBelow(bx, at.y, bz) ?? at.y;
      this.stuckList.push({ mesh: f.mesh, left: cfg.stickSeconds, dropAt: new THREE.Vector3(bx, ground, bz) });
      this.deps.onEvent?.({ kind: 'wall', x: at.x, y: at.y, z: at.z });
      return true;
    }
    f.pos.add(step);
    f.traveled += len;
    // No ar demais (caiu num buraco sem fundo, saiu do mapa): perdida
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

  /** Acertou `target` em `at`: 1 de dano, empurrãozinho na direção do voo; a kunai cai aos pés dele. */
  private strike(f: Flight, target: CombatTarget, at: THREE.Vector3, dir: THREE.Vector3): void {
    let dirX = dir.x;
    let dirZ = dir.z;
    const flat = Math.hypot(dirX, dirZ);
    if (flat > 1e-4) [dirX, dirZ] = [dirX / flat, dirZ / flat];
    else [dirX, dirZ] = [Math.sin(f.facing), Math.cos(f.facing)];
    const hit: Hit = { damage: cfg.damage, dirX, dirZ, knockback: cfg.knockback, lift: 0, finisher: false, x: at.x, y: at.y, z: at.z, attack: null };
    const counted = target.takeHit(hit);
    // Cai aos pés de quem levou, do lado de quem jogou (fora do corpo dele)
    const back = target.radius + 0.15;
    const x = target.position.x - dirX * back;
    const z = target.position.z - dirZ * back;
    const y = this.groundBelow(x, Math.max(at.y, target.position.y + 0.3), z) ?? target.position.y;
    this.deps.drop(new THREE.Vector3(x, y, z));
    this.deps.onEvent?.({ kind: 'target', x: at.x, y: at.y, z: at.z, target, counted });
  }

  private noise(at: THREE.Vector3): NoiseEvent {
    return { x: at.x, y: at.y, z: at.z, radius: cfg.noiseRadius, strength: cfg.noiseStrength, source: 'kunai' };
  }

  /** O que a kunai pode atravessar: o corpo da Nagi, os sensores e os corpos que não tapam a visão (inimigos, Mogu). */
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

  /** A altura do chão (ou do que houver) debaixo de (x, z), a partir de `y`; null se não há nada. */
  private groundBelow(x: number, y: number, z: number): number | null {
    this.ray.origin = { x, y: y + 0.3, z };
    this.ray.dir = DOWN;
    const hit = this.deps.physics.world.castRay(this.ray, 80, true, RAPIER.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, undefined, this.passThrough);
    return hit ? y + 0.3 - hit.timeOfImpact : null;
  }

  /** O modelo da kunai (o centro na origem, a ponta em +x), ou uma caixinha escura se não houver. */
  private makeMesh(): THREE.Object3D {
    const model = this.deps.models?.instance('kunai', 'center');
    if (model) return model;
    fallbackGeometry ??= new THREE.BoxGeometry(TIP * 2, 0.012, 0.035);
    fallbackMaterial ??= new THREE.MeshLambertMaterial({ color: '#4a4f55' });
    const mesh = new THREE.Mesh(fallbackGeometry, fallbackMaterial);
    mesh.name = 'kunai';
    return mesh;
  }
}
