import * as THREE from 'three';
import type { Hit } from '../combat/targets';
import { RAPIER, type Physics } from '../core/physics';
import { enemyConfig as cfg, defenseConfig as defense, jetPushConfig as wet } from '../data/config';
import { sightIgnored } from '../world/stealth';
import type { EnemyKind, EnemyKindId } from './enemy-kinds';
import type { EnemyGround } from './enemy-plan';

/**
 * ok: a ronda de sempre · hurt: o tranco logo depois do golpe · guard: virado para a Nagi, em guarda
 * (sem atacar ainda) · down: desmaiado no chão · rising: levantando · sunk: o funayūrei afundado,
 * se refazendo debaixo d'água · flounder: quem anda (kawauso, soldado) caiu na água funda e se debate:
 * leva golpe (o dobro), não ataca, e nada para a margem mais perto · stagger: a Nagi aparou o golpe
 * dele, e ele cambaleia (`defenseConfig.staggerTime`): leva golpe (o castigo, no Enemy), não ataca
 * nem se vira; apanhar não o tira do cambaleio.
 */
export type EnemyCombatState = 'ok' | 'hurt' | 'guard' | 'down' | 'rising' | 'sunk' | 'flounder' | 'stagger';

/**
 * O que aconteceu com um inimigo, para o som e o efeito. `water`: aconteceu dentro d'água.
 * push: o jato do Mogu o empurrou · splash: caiu na água funda (começa a se debater) · ashore: saiu
 * dela pela margem.
 */
export interface EnemyEvent {
  kind: 'hit' | 'down' | 'rise' | 'sink' | 'surface' | 'push' | 'splash' | 'ashore';
  x: number;
  y: number;
  z: number;
  dirX: number;
  dirZ: number;
  strength: number;
  water: boolean;
  /** Quem (o tipo): o `Enemies.takeEvents` preenche. */
  enemy?: EnemyKindId;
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
/** O recuo do aparo (m/s, antes do `knockScale`): um passo para trás, não um empurrão. */
const STAGGER_KNOCK = 4;
/** E o tombo da mola para trás, em empurrão equivalente (m/s). */
const STAGGER_TILT = 7;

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
  /** O recuo de agora veio do jato: pode levar quem anda para dentro d'água. */
  private intoWater = false;
  /** A margem para onde nada (quem anda, na água funda), e quando reconferir. */
  private shore: { x: number; z: number } | null = null;
  private shoreClock = 0;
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

  /** Leva golpe e pode ser escolhido pela trava de mira (se debatendo na água também). */
  get alive(): boolean {
    return this.state === 'ok' || this.state === 'hurt' || this.state === 'guard' || this.state === 'flounder' || this.state === 'stagger';
  }

  /** Cambaleando (aparado): o golpe dela vale o castigo. */
  get staggered(): boolean {
    return this.state === 'stagger';
  }

  /**
   * O cambaleio, para a pose: de 0 a 1, sobe rápido no aparo, fica e se desfaz no fim. 0 fora dele.
   */
  get staggerAmount(): number {
    if (this.state !== 'stagger') return 0;
    const total = defense.staggerTime;
    return THREE.MathUtils.smoothstep(this.time, 0, 0.12) * (1 - THREE.MathUtils.smoothstep(this.time, total - 0.35, total));
  }

  /** Pode atacar, se virar para a luta e se curvar: de pé e fora da água funda. */
  get canAct(): boolean {
    return this.state === 'ok' || this.state === 'hurt' || this.state === 'guard';
  }

  /** Se debatendo na água funda. */
  get floundering(): boolean {
    return this.state === 'flounder';
  }

  /**
   * Quem anda e está boiando (se debatendo, ou desmaiado na água): a altura (`position.y`) é a da
   * água, não a do fundo, e quem a põe é o combate (os pés `floatDepth` abaixo da superfície).
   */
  get afloat(): boolean {
    if (this.body.kind.mover !== 'walker') return false;
    if (this.state === 'flounder') return true;
    const p = this.body.position;
    return this.lying && this.body.ground.depthAt(p.x, p.z) > wet.shoreDepth;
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

  // --- dardo de sono (agente "Dardo de sono") ---
  /** Quanto dura o sono de agora (s, contado da queda); 0: o desmaio de sempre (ou de pé). */
  private sleepFor = 0;
  /** Acordou do sono (não do desmaio): levanta com a vida que tinha, sem encher. */
  private slept = false;

  /** No chão dormindo (o dardo de sono), não desmaiado. */
  get asleep(): boolean {
    return this.state === 'down' && this.sleepFor > 0;
  }

  /**
   * Dorme por `seconds` (o dardo de sono), sem alarme e sem perder vida. Cai de lado como no
   * desmaio (`down`: sem corpo na física, fora da trava e dos golpes, e o evento 'down', para quem
   * vir o corpo desconfiar), mas quem acorda é o relógio do sono, com a Nagi perto ou longe; daí
   * levanta como sempre (`rising`), mas com a vida que tinha: o sono não cura. `from`: de
   * onde veio o dardo (ele tomba para o lado contrário). Só dorme quem está de pé e fora da água
   * funda (`canAct`). O funayūrei sobre a água funda não fica boiando dormindo: afunda e volta no
   * posto, como no desmaio. Devolve se dormiu.
   */
  sleep(seconds: number, from?: { readonly x: number; readonly z: number }): boolean {
    if (!this.canAct || !(seconds > 0)) return false;
    const { body } = this;
    const p = body.position;
    // De lado: a direita ou a esquerda dele, a que fica longe de onde veio o dardo
    let sx = Math.cos(body.facing);
    let sz = -Math.sin(body.facing);
    if (from && (from.x - p.x) * sx + (from.z - p.z) * sz > 0) [sx, sz] = [-sx, -sz];
    this.fallX = sx;
    this.fallZ = sz;
    this.flinch = Math.max(this.flinch, 0.4);
    const water = body.ground.depthAt(p.x, p.z) > 0.05;
    if (body.kind.mover === 'floater' && this.inDeepWater) {
      this.sleepFor = 0;
      this.enter('sunk');
      this.events.push({ kind: 'sink', x: p.x, y: p.y, z: p.z, dirX: sx, dirZ: sz, strength: 0.6, water });
      return true;
    }
    this.sleepFor = seconds;
    this.enter('down');
    this.events.push({ kind: 'down', x: p.x, y: p.y, z: p.z, dirX: sx, dirZ: sz, strength: 0.6, water });
    return true;
  }

  /** Já levanta? O sono acaba pelo relógio; o desmaio, passado `wakeAfter` e com a Nagi longe. */
  private wakes(away: number): boolean {
    if (this.sleepFor <= 0) return this.time >= cfg.wakeAfter && away > cfg.wakeDistance;
    if (this.time < this.sleepFor) return false;
    this.sleepFor = 0;
    this.slept = true;
    return true;
  }
  // --- fim do dardo de sono ---

  takeHit(hit: Hit): boolean {
    if (!this.alive) return false;
    const { body } = this;
    const p = body.position;
    this.hits++;
    // Na água funda, se debatendo, cada golpe vale o dobro
    const floundering = this.state === 'flounder';
    this.hp -= hit.damage * (floundering ? wet.damageScale : 1);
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
    } else if (!floundering && this.state !== 'stagger') this.enter('hurt');
    return true;
  }

  /**
   * A Nagi aparou o golpe dele (vinda de `fromX, fromZ`: a direção dele para ela): cambaleia por
   * `defenseConfig.staggerTime`, um passo para trás, sem atacar nem se virar. Só quem está de pé e
   * fora da água funda (`canAct`). Devolve se cambaleou.
   */
  stagger(fromX: number, fromZ: number): boolean {
    if (!this.canAct) return false;
    const { body } = this;
    let x = -fromX;
    let z = -fromZ;
    const len = Math.hypot(x, z);
    if (len > 1e-6) {
      x /= len;
      z /= len;
    } else {
      // Em cima dela: para trás dele
      x = -Math.sin(body.facing);
      z = -Math.cos(body.facing);
    }
    // O passo para trás; a nure-onna, enrolada na beira, não sai do lugar (só o tronco recua, na pose)
    if (body.kind.mover !== 'serpent') {
      this.knockX += x * STAGGER_KNOCK * cfg.knockScale;
      this.knockZ += z * STAGGER_KNOCK * cfg.knockScale;
    }
    const tilt = STAGGER_TILT * cfg.tiltPerKnock * cfg.stiffness ** 0.5;
    this.leanVX += x * tilt;
    this.leanVZ += z * tilt;
    this.flinch = Math.max(this.flinch, 0.6);
    this.enter('stagger');
    return true;
  }

  /**
   * Um empurrão sem dano (o jato do Mogu): para (dirX, dirZ), a `speed` m/s, freando como o recuo.
   * `intoWater`: pode levar quem anda para dentro d'água (o recuo do golpe para na beira). De pé, dá
   * o tranco (sem perder vida). Devolve false se não deu (no chão, afundado, ou a nure-onna, que
   * não sai do lugar).
   */
  push(dirX: number, dirZ: number, speed: number, opts: { intoWater?: boolean } = {}): boolean {
    if (!this.alive || this.body.kind.mover === 'serpent') return false;
    const len = Math.hypot(dirX, dirZ);
    if (len < 1e-6) return false;
    const x = dirX / len;
    const z = dirZ / len;
    this.knockX += x * speed;
    this.knockZ += z * speed;
    if (opts.intoWater) this.intoWater = true;
    this.flinch = Math.max(this.flinch, 0.8);
    const tilt = speed * cfg.knockScale * cfg.tiltPerKnock * cfg.stiffness ** 0.5;
    this.leanVX += x * tilt;
    this.leanVZ += z * tilt;
    if (this.canAct) this.enter('hurt');
    const p = this.body.position;
    const water = this.body.ground.depthAt(p.x, p.z) > 0.05;
    this.events.push({ kind: 'push', x: p.x, y: p.y + this.height * 0.6, z: p.z, dirX: x, dirZ: z, strength: Math.min(1, speed / wet.speed), water });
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
      case 'stagger':
        // Não se vira; no fim, em guarda, de frente para a luta
        if (this.time >= defense.staggerTime) this.enter('guard');
        break;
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
        if (this.wakes(away)) { // o desmaio, ou o sono do dardo pelo relógio (bloco do dardo de sono)
          this.enter('rising');
          this.events.push({ kind: 'rise', x: p.x, y: p.y, z: p.z, dirX: 0, dirZ: 0, strength: 0.5, water: body.ground.depthAt(p.x, p.z) > 0.05 });
        }
        break;
      case 'rising':
        if (this.time >= cfg.riseTime) {
          // Do desmaio volta inteiro; do sono, com a vida que tinha
          if (!this.slept) this.hp = this.maxHp;
          this.slept = false;
          this.enter('ok');
          body.resume();
        }
        break;
      case 'flounder':
        this.swim(dt, this.time >= (wet.flounderTime[body.kind.id] ?? wet.flounderTime.kawauso) ? wet.swimSpeed : wet.thrashSpeed);
        if (body.ground.depthAt(p.x, p.z) < wet.shoreDepth) {
          // Saiu pela margem: em guarda (que desiste sozinha e volta para a ronda)
          this.enter('guard');
          this.events.push({ kind: 'ashore', x: p.x, y: p.y, z: p.z, dirX: 0, dirZ: 0, strength: 0.5, water: true });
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
    // Quem anda e caiu na água funda se debate (e, desmaiado nela, a água o leva para a margem)
    if (body.kind.mover === 'walker') {
      const depth = body.ground.depthAt(p.x, p.z);
      if (this.canAct && depth > wet.flounderDepth) {
        this.enter('flounder');
        this.events.push({ kind: 'splash', x: p.x, y: p.y + depth, z: p.z, dirX: this.fallX, dirZ: this.fallZ, strength: 1, water: true });
      } else if (this.state === 'down' && depth > wet.shoreDepth) this.swim(dt, wet.thrashSpeed);
      if (this.afloat) p.y = this.restY(p.x, p.z);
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
    if (state === 'down' || state === 'sunk' || state === 'flounder') {
      this.knockX *= 0.5;
      this.knockZ *= 0.5;
    }
    if (state === 'flounder') this.shore = null;
    this.syncCollider();
  }

  /** Onde ficam os pés de quem anda em (x, z): no fundo, ou boiando onde a água é funda. */
  private restY(x: number, z: number): number {
    const { ground } = this.body;
    const floor = ground.heightAt(x, z);
    return Math.max(floor, floor + ground.depthAt(x, z) - wet.floatDepth);
  }

  /**
   * Nada (ou é levado) para a margem mais perto, a `speed` m/s, virando para lá. A margem é o
   * ponto livre (de pé, fora d'água) mais perto, procurado em anéis e reconferido de tempos em tempos.
   */
  private swim(dt: number, speed: number): void {
    const { body } = this;
    const p = body.position;
    this.shoreClock -= dt;
    if (!this.shore || this.shoreClock <= 0) {
      this.shore = findShore(body.ground, p.x, p.z) ?? this.shore;
      this.shoreClock = wet.shoreRecheck;
    }
    const to = this.shore;
    if (!to) return;
    const dx = to.x - p.x;
    const dz = to.z - p.z;
    const d = Math.hypot(dx, dz);
    if (d < 1e-3) return;
    const step = Math.min(d, speed * dt);
    p.x += (dx / d) * step;
    p.z += (dz / d) * step;
    if (this.state === 'flounder') this.body.facing += angleDiff(this.body.facing, Math.atan2(dx, dz)) * (1 - Math.exp(-dt * 3));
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
      this.intoWater = false;
      return;
    }
    const { body } = this;
    const p = body.position;
    let dx = this.knockX * dt;
    let dz = this.knockZ * dt;
    // O jato tem freio próprio, mais macio: ele escorrega levado pela água, não tranca como no golpe
    const drag = Math.exp(-dt * (this.intoWater ? wet.drag : cfg.knockDrag));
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
    // Quem anda não entra na água com o golpe: para na beira (o jato leva; e quem já está nela segue)
    const walker = body.kind.mover === 'walker';
    if (walker && !this.intoWater && body.ground.depthAt(p.x, p.z) <= wet.shoreDepth && body.ground.depthAt(p.x + dx, p.z + dz) > wet.shoreDepth) {
      this.knockX = this.knockZ = 0;
      return;
    }
    p.x += dx;
    p.z += dz;
    if (walker) p.y = this.restY(p.x, p.z);
  }
}

/** Um ponto no mundo (os pés da Nagi, por exemplo). */
export type Point = { readonly x: number; readonly y: number; readonly z: number };

/**
 * A margem mais perto de (x, z): o primeiro ponto, em anéis de 1 m até `jetPushConfig.shoreSearch`,
 * em que dá para ficar de pé fora d'água (`EnemyGround.clear`; no anel, o mais seco); se nenhum, o
 * primeiro ponto mais raso que `shoreDepth`. Null se não há margem por perto (no meio de um lago grande).
 */
export function findShore(ground: EnemyGround, x: number, z: number): { x: number; z: number } | null {
  let shallow: { x: number; z: number } | null = null;
  for (let r = 1; r <= wet.shoreSearch; r++) {
    const n = Math.max(12, Math.round(r * 6));
    let best: { x: number; z: number } | null = null;
    let bestDepth = Infinity;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const px = x + Math.sin(a) * r;
      const pz = z + Math.cos(a) * r;
      const depth = ground.depthAt(px, pz);
      if (depth >= wet.shoreDepth) continue;
      if (ground.clear(px, pz) && depth < bestDepth) [best, bestDepth] = [{ x: px, z: pz }, depth];
      else if (!shallow) shallow = { x: px, z: pz };
    }
    if (best) return best;
  }
  return shallow;
}

/** O controlador que empurra os inimigos (um só por mapa, só para consultas). */
export function createKnockMover(physics: Physics): KnockMover {
  const mover = physics.world.createCharacterController(0.02);
  mover.setSlideEnabled(true);
  mover.setMaxSlopeClimbAngle(THREE.MathUtils.degToRad(40));
  return mover;
}
