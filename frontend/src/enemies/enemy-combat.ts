import * as THREE from 'three';
import type { Hit } from '../combat/targets';
import { RAPIER, type Physics } from '../core/physics';
import { enemyConfig as cfg } from '../data/config';
import { sightIgnored } from '../world/stealth';
import type { EnemyKind } from './enemy-kinds';
import type { EnemyGround } from './enemy-plan';

/**
 * ok: a ronda de sempre · hurt: o tranco logo depois do golpe · guard: virado para a Nagi, em guarda
 * (sem atacar ainda) · down: desmaiado no chão · rising: levantando · sunk: o funayūrei afundado,
 * se refazendo debaixo d'água.
 */
export type EnemyCombatState = 'ok' | 'hurt' | 'guard' | 'down' | 'rising' | 'sunk' | 'flounder';

/** O que aconteceu com um inimigo, para o som e o efeito. `water`: aconteceu dentro d'água. */
export interface EnemyEvent {
  kind: 'hit' | 'down' | 'rise' | 'sink' | 'surface';
  x: number;
  y: number;
  z: number;
  dirX: number;
  dirZ: number;
  strength: number;
  water: boolean;
}

/** O lado do inimigo de que o combate precisa. */
export interface CombatBody {
  readonly kind: EnemyKind;
  readonly position: THREE.Vector3;
  readonly ground: EnemyGround;
  facing: number;
  /** Volta para a ronda pelo caminho livre (depois da guarda, ou de levantar). */
  resume(): void;
  /** Volta para o posto de uma vez (o funayūrei que afundou sobe lá). */
  home(): void;
}

/** O que mexe o corpo de quem leva o empurrão: um controlador de personagem do Rapier, só para consultas. */
export type KnockMover = RAPIER.KinematicCharacterController;

/** Folga entre o pé da cápsula e o chão (m): desnível pequeno não segura o recuo. */
const LIFT = 0.12;
const QUERY = RAPIER.QueryFilterFlags.EXCLUDE_SENSORS;

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * A parte de combate de um inimigo: a vida, o tranco e o recuo, a guarda virado para a Nagi, o
 * desmaio e o levantar, e (só o funayūrei) o refazer-se na água funda. O corpo é uma cápsula fixa
 * no Rapier que segue o inimigo: a Nagi não o atravessa.
 */
export class EnemyCombat {
  hp: number;
  state: EnemyCombatState = 'ok';
  /** Segundos no estado de agora. */
  time = 0;
  /** O clarão do acerto (1 → 0). */
  flash = 0;
  /** O tranco do tronco (1 no golpe; mais no finalizador), que se desfaz sozinho. */
  flinch = 0;
  /** Para onde caiu (unitário, no plano). */
  fallX = 0;
  fallZ = 1;
  /** A inclinação do corpo inteiro (rad, para cada lado do mundo): a mola do tranco. */
  leanX = 0;
  leanZ = 0;
  /** Golpes que contaram (para os testes e o painel). */
  hits = 0;
  /** Quantas vezes desmaiou (ou afundou). */
  downs = 0;
  private leanVX = 0;
  private leanVZ = 0;
  private knockX = 0;
  private knockZ = 0;
  private sinceHit = Infinity;
  private readonly events: EnemyEvent[] = [];
  private readonly collider: RAPIER.Collider | null;

  constructor(
    private readonly body: CombatBody,
    private readonly physics: Physics | null,
  ) {
    this.hp = this.maxHp;
    if (physics) {
      const half = Math.max(0.05, (this.height - 2 * this.radius) / 2);
      const p = body.position;
      this.collider = physics.world.createCollider(RAPIER.ColliderDesc.capsule(half, this.radius).setTranslation(p.x, p.y + LIFT + this.radius + half, p.z));
      sightIgnored.add(this.collider.handle);
    } else this.collider = null;
  }

  get maxHp(): number {
    return cfg.hp[this.body.kind.id];
  }

  get radius(): number {
    return cfg.radius[this.body.kind.id];
  }

  get height(): number {
    return cfg.height[this.body.kind.id];
  }

  /** Leva golpe e pode ser escolhido pela trava de mira. */
  get alive(): boolean {
    return this.state === 'ok' || this.state === 'hurt' || this.state === 'guard';
  }

  /** No chão ou afundado: não faz a ronda, não se vira, não tem corpo na física. */
  get lying(): boolean {
    return !this.alive;
  }

  /** De 0 (em pé) a 1 (deitado): a queda e o levantar. */
  get fallen(): number {
    if (this.state === 'down') return THREE.MathUtils.smoothstep(this.time, 0, cfg.fallTime);
    if (this.state === 'rising') return 1 - THREE.MathUtils.smoothstep(this.time, 0, cfg.riseTime);
    return 0;
  }

  /** No meio do levantar: de 0 a 1. */
  get rising(): number {
    return this.state === 'rising' ? Math.min(1, this.time / cfg.riseTime) : 0;
  }

  /** O funayūrei afundado: quantos metros abaixo da água ele está. */
  get sunkDepth(): number {
    if (this.state !== 'sunk') return 0;
    const down = THREE.MathUtils.smoothstep(this.time, 0, 0.8);
    const up = THREE.MathUtils.smoothstep(this.time, cfg.sunkTime - 1.2, cfg.sunkTime);
    return 2.2 * down * (1 - up);
  }

  /** Está sobre a água funda (onde o funayūrei se refaz). */
  get inDeepWater(): boolean {
    const p = this.body.position;
    return this.body.ground.depthAt(p.x, p.z) > cfg.deepWater;
  }

  /** Segundos desde o último golpe que contou (Infinity: nunca apanhou). */
  get lastHit(): number {
    return this.sinceHit;
  }

  get collisionEnabled(): boolean {
    return this.collider?.isEnabled() ?? false;
  }

  takeHit(hit: Hit): boolean {
    if (!this.alive) return false;
    const { body } = this;
    const p = body.position;
    this.hits++;
    this.hp -= hit.damage;
    this.sinceHit = 0;
    this.flash = 1;
    this.flinch = hit.finisher ? 1.6 : 1;
    // O recuo: o inimigo de pé escorrega para trás; a nure-onna, enrolada na beira, não sai do lugar
    const scale = body.kind.mover === 'serpent' ? 0 : cfg.knockScale;
    this.knockX += hit.dirX * hit.knockback * scale;
    this.knockZ += hit.dirZ * hit.knockback * scale;
    // E a mola: o corpo inteiro tomba um pouco para o lado do golpe e volta
    const push = hit.knockback * (1 + hit.lift * 0.4) * cfg.tiltPerKnock * (hit.finisher ? 1.35 : 1);
    this.leanVX += hit.dirX * push * cfg.stiffness ** 0.5;
    this.leanVZ += hit.dirZ * push * cfg.stiffness ** 0.5;
    const water = body.ground.depthAt(p.x, p.z) > 0.05;
    const strength = Math.min(1, hit.damage / 2 + (hit.finisher ? 0.3 : 0));
    const y = Math.max(p.y + 0.5, Math.min(hit.y, p.y + this.height - 0.2));
    this.events.push({ kind: 'hit', x: hit.x, y, z: hit.z, dirX: hit.dirX, dirZ: hit.dirZ, strength, water });
    if (this.hp <= 0) {
      this.hp = 0;
      this.downs++;
      this.fallX = hit.dirX;
      this.fallZ = hit.dirZ;
      // O funayūrei sobre a água funda não desmaia: afunda e volta inteiro
      const sink = body.kind.mover === 'floater' && this.inDeepWater;
      this.enter(sink ? 'sunk' : 'down');
      this.events.push({ kind: sink ? 'sink' : 'down', x: p.x, y: p.y, z: p.z, dirX: hit.dirX, dirZ: hit.dirZ, strength: 1, water });
    } else this.enter('hurt');
    return true;
  }

  /**
   * Passo fixo: o recuo (contra paredes e troncos pelo `mover`), a mola, a guarda virado para a
   * Nagi (`nagi`: os pés dela; null fora do jogo), o desmaio e o refazer-se. Atualiza o colisor.
   */
  fixedUpdate(dt: number, nagi: Point | null, mover: KnockMover | null): void {
    const { body } = this;
    const p = body.position;
    this.time += dt;
    this.sinceHit += dt;
    this.flinch *= Math.exp(-dt * 7);
    this.spring(dt);
    this.knock(dt, mover);
    const away = nagi ? Math.hypot(nagi.x - p.x, nagi.z - p.z) : Infinity;

    switch (this.state) {
      case 'hurt':
        if (this.time >= cfg.hurtTime) this.enter('guard');
        this.face(nagi, dt);
        break;
      case 'guard':
        this.face(nagi, dt);
        if (this.sinceHit >= cfg.guardTime || away > cfg.guardDrop) {
          this.enter('ok');
          body.resume();
        }
        break;
      case 'down':
        if (this.time >= cfg.wakeAfter && away > cfg.wakeDistance) {
          this.enter('rising');
          this.events.push({ kind: 'rise', x: p.x, y: p.y, z: p.z, dirX: 0, dirZ: 0, strength: 0.5, water: body.ground.depthAt(p.x, p.z) > 0.05 });
        }
        break;
      case 'rising':
        if (this.time >= cfg.riseTime) {
          this.hp = this.maxHp;
          this.enter('ok');
          body.resume();
        }
        break;
      case 'sunk':
        if (this.time >= cfg.sunkTime - 1.2 && this.time - dt < cfg.sunkTime - 1.2) {
          // Ainda debaixo d'água, volta para o posto; daí sobe
          body.home();
          this.hp = this.maxHp;
        }
        if (this.time >= cfg.sunkTime) {
          this.enter('ok');
          this.events.push({ kind: 'surface', x: p.x, y: p.y, z: p.z, dirX: 0, dirZ: 0, strength: 0.6, water: true });
        }
        break;
    }
    // O funayūrei sobre a água funda se refaz, um tempo depois do último golpe
    if (body.kind.mover === 'floater' && this.alive && this.sinceHit >= cfg.regenDelay && this.hp < this.maxHp && this.inDeepWater) {
      this.hp = Math.min(this.maxHp, this.hp + cfg.regen * dt);
    }
    this.syncCollider();
  }

  /** O que aconteceu desde a última vez (esvazia a lista). */
  takeEvents(): EnemyEvent[] {
    return this.events.splice(0);
  }

  /** Põe o colisor onde o inimigo está (depois de ele andar). */
  syncCollider(): void {
    const c = this.collider;
    if (!c) return;
    const solid = this.alive;
    if (c.isEnabled() !== solid) c.setEnabled(solid);
    const half = Math.max(0.05, (this.height - 2 * this.radius) / 2);
    const p = this.body.position;
    c.setTranslation({ x: p.x, y: p.y + LIFT + this.radius + half, z: p.z });
  }

  dispose(): void {
    if (this.collider && this.physics) {
      sightIgnored.delete(this.collider.handle);
      this.physics.world.removeCollider(this.collider, false);
    }
  }

  private enter(state: EnemyCombatState): void {
    this.state = state;
    this.time = 0;
    if (state === 'down' || state === 'sunk') {
      this.knockX *= 0.5;
      this.knockZ *= 0.5;
    }
    this.syncCollider();
  }

  /** Vira para a Nagi (a nure-onna, enrolada na beira, não sai da posição). */
  private face(nagi: Point | null, dt: number): void {
    if (!nagi || this.body.kind.mover === 'serpent') return;
    const p = this.body.position;
    if (Math.hypot(nagi.x - p.x, nagi.z - p.z) < 0.2) return;
    const want = Math.atan2(nagi.x - p.x, nagi.z - p.z);
    this.body.facing += angleDiff(this.body.facing, want) * (1 - Math.exp(-dt * cfg.guardTurn));
  }

  private spring(dt: number): void {
    const k = cfg.stiffness;
    const c = cfg.damping;
    this.leanVX += (-k * this.leanX - c * this.leanVX) * dt;
    this.leanVZ += (-k * this.leanZ - c * this.leanVZ) * dt;
    this.leanX += this.leanVX * dt;
    this.leanZ += this.leanVZ * dt;
    const lean = Math.hypot(this.leanX, this.leanZ);
    if (lean > cfg.maxTilt) {
      const s = cfg.maxTilt / lean;
      this.leanX *= s;
      this.leanZ *= s;
    }
    if (this.flash > 0) this.flash = Math.max(0, this.flash - dt / 0.14);
  }

  /** O recuo: anda o que o empurrão manda, parando em parede, tronco, pedra e (quem anda) na água. */
  private knock(dt: number, mover: KnockMover | null): void {
    const speed = Math.hypot(this.knockX, this.knockZ);
    if (speed < 0.02) {
      this.knockX = this.knockZ = 0;
      return;
    }
    const { body } = this;
    const p = body.position;
    let dx = this.knockX * dt;
    let dz = this.knockZ * dt;
    const drag = Math.exp(-dt * cfg.knockDrag);
    this.knockX *= drag;
    this.knockZ *= drag;
    if (mover && this.collider) {
      // O colisor precisa estar ligado para a consulta (desmaiado ele está desligado)
      const was = this.collider.isEnabled();
      if (!was) this.collider.setEnabled(true);
      mover.computeColliderMovement(this.collider, { x: dx, y: 0, z: dz }, QUERY);
      const moved = mover.computedMovement();
      if (!was) this.collider.setEnabled(false);
      dx = moved.x;
      dz = moved.z;
    }
    // Quem anda não entra na água: para na beira
    if (body.kind.mover === 'walker' && body.ground.depthAt(p.x + dx, p.z + dz) > 0.25) {
      this.knockX = this.knockZ = 0;
      return;
    }
    p.x += dx;
    p.z += dz;
    if (body.kind.mover === 'walker') p.y = body.ground.heightAt(p.x, p.z);
  }
}

/** Um ponto no mundo (os pés da Nagi, por exemplo). */
export type Point = { readonly x: number; readonly y: number; readonly z: number };

/** O controlador que empurra os inimigos (um só por mapa, só para consultas). */
export function createKnockMover(physics: Physics): KnockMover {
  const mover = physics.world.createCharacterController(0.02);
  mover.setSlideEnabled(true);
  mover.setMaxSlopeClimbAngle(THREE.MathUtils.degToRad(40));
  return mover;
}
