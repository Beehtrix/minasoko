import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { legLength, poseBiped, restBipedPose } from '../characters/biped-pose';
import { createFigure, referenceFigure, type Figure } from '../characters/figure';
import type { CombatTarget, CombatTargets, Hit } from '../combat/targets';
import { Perlin } from '../core/noise';
import type { Physics } from '../core/physics';
import type { EnemyAiContext, EnemyStepResult, EnemyStrike, SenseReport } from './enemy-ai';
import { emptySense } from './enemy-ai';
import { EnemyAttacks } from './enemy-attacks';
import { EnemyBrain } from './enemy-brain';
import { EnemyCombat, createKnockMover, type CombatBody, type EnemyEvent, type KnockMover } from './enemy-combat';
import { perceive } from './enemy-senses';
import { tacticsOf, type Tactics } from './enemy-tactics';
import { KawausoBow } from './kawauso-bow';
import { ENEMY_KINDS, ENEMY_KIND_IDS, enemyModelUrl, type EnemyKind, type EnemyKindId } from './enemy-kinds';
import { EnemyGround, planEnemies, type EnemyPost, type EnemyWorld } from './enemy-plan';

/** Os .glb que carregaram (sem o modelo, o inimigo existe do mesmo jeito, só não é desenhado). */
export type EnemyModels = Partial<Record<EnemyKindId, GLTF>>;

/** walk: indo para o próximo ponto da ronda · watch: parado, olhando em volta · drift: pairando · coil: na beira d'água */
export type EnemyState = 'walk' | 'watch' | 'drift' | 'coil';

const noise = new Perlin(9241);
const TAU = Math.PI * 2;
const DEG = Math.PI / 180;
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const q = new THREE.Quaternion();
const axis = new THREE.Vector3();
/** Quanto quem paira fica acima da água (m). */
const HOVER = 0.12;
/** Além disto da câmera ninguém é desenhado nem animado (m). */
const FAR = 170;

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * Um inimigo no mundo: faz a ronda, monta guarda, paira ou espreita. Leva os golpes da Nagi
 * (`EnemyCombat`): dá o tranco, fica em guarda virado para ela, desmaia e levanta depois. Ainda
 * não vê, não ouve e não ataca; isso entra com as mecânicas de furtividade.
 */
export class Enemy implements CombatTarget, CombatBody {
  readonly figure: Figure;
  /** Só a posição; dentro, a inclinação (tranco e queda, nos eixos do mundo) e, dentro dela, o giro. */
  readonly object = new THREE.Group();
  readonly position = new THREE.Vector3();
  readonly combat: EnemyCombat;
  /** O jeito do tipo: cone, ouvido, distância de luta, ataques (enemy-tactics.ts). */
  readonly tactics: Tactics;
  /** A cabeça: ronda, suspeita, alerta, busca, volta (enemy-brain.ts). */
  readonly brain = new EnemyBrain();
  /** Os ataques (enemy-attacks.ts). */
  readonly attacks: EnemyAttacks;
  /** A reverência ao Mogu (só o kawauso a faz; kawauso-bow.ts). */
  readonly bow = new KawausoBow();
  /** O que percebeu no último passo. */
  sense: SenseReport = emptySense();
  readonly lockable = true;
  state: EnemyState;
  facing: number;
  speed = 0;
  /** Os pés da Nagi (null fora do jogo): ele espera em vez de passar por cima dela. */
  nagi: THREE.Vector3 | null = null;

  private readonly pose = restBipedPose();
  private readonly seed: number;
  private next = 0;
  /** Segundos que faltam parado, olhando em volta. */
  private wait: number;
  private glance = 0;
  /** Inclinação do chão atrás da nure-onna (graus; negativa = desce). */
  private slope = 0;
  private readonly tilt = new THREE.Group();
  private readonly turn = new THREE.Group();
  /** Pontos para voltar à ronda contornando o que houver (depois da guarda). */
  private detour: { x: number; z: number }[] = [];
  /** O quanto está em guarda (suavizado, 0 a 1). */
  private guard = 0;
  /** Os materiais dele (clonados no primeiro golpe, para o clarão acender só nele). */
  private materials: THREE.Material[] | null = null;

  constructor(
    readonly kind: EnemyKind,
    readonly post: EnemyPost,
    readonly ground: EnemyGround,
    gltf: GLTF | null,
    index: number,
    physics: Physics | null = null,
  ) {
    this.figure = gltf ? createFigure(gltf, kind.skeleton) : referenceFigure(kind.skeleton);
    this.turn.add(this.figure.object);
    this.tilt.add(this.turn);
    this.object.add(this.tilt);
    this.object.name = `enemy-${kind.id}`;
    this.object.traverse((o) => {
      o.castShadow = kind.mover !== 'floater';
    });
    this.seed = index * 7.31 + 1.7;
    this.facing = post.facing;
    const start = post.route[0];
    this.position.set(start.x, 0, start.z);
    this.state = kind.mover === 'floater' ? 'drift' : kind.mover === 'serpent' ? 'coil' : post.route.length > 1 ? 'walk' : 'watch';
    this.wait = post.route.length > 1 ? 0 : Infinity;
    this.next = post.route.length > 1 ? 1 : 0;
    this.combat = new EnemyCombat(this, physics);
    this.tactics = tacticsOf(kind.id);
    this.attacks = new EnemyAttacks(kind);
    this.update(0, 0);
    this.combat.syncCollider();
  }

  get radius(): number {
    return this.combat.radius;
  }

  get height(): number {
    return this.combat.height;
  }

  get alive(): boolean {
    return this.combat.alive;
  }

  takeHit(hit: Hit): boolean {
    if (!this.combat.alive) return false;
    this.brain.onHit(hit);
    this.bow.interrupt();
    this.attacks.cancel();
    return this.combat.takeHit(hit);
  }

  /** Para onde a cabeça vira, a mais do corpo (rad). */
  get headYaw(): number {
    return this.glance * DEG;
  }

  /**
   * Passo fixo: percebe, pensa, apanha (recuo, guarda, desmaio) e ataca. `fallen`: onde estão os
   * companheiros desmaiados. Devolve os golpes que pegaram a Nagi; `bowed` fica true no passo em
   * que a reverência ao Mogu começa.
   */
  fixedUpdate(dt: number, ctx: EnemyAiContext, fallen: readonly { x: number; y: number; z: number }[], mover: KnockMover | null): { strikes: EnemyStrike[]; bowed: boolean } {
    const alive = this.combat.alive;
    this.sense = alive ? perceive(this, this.tactics, ctx, fallen) : this.sense;
    if (alive) this.brain.fixedUpdate(dt, this.sense, ctx);
    const bowed = alive && this.kind.id === 'kawauso' && this.bow.fixedUpdate(dt, this, this.sense);
    this.combat.fixedUpdate(dt, ctx.nagi, mover);
    if (!this.combat.alive) this.attacks.cancel();
    const strikes = this.combat.alive ? this.attacks.fixedUpdate(dt, this, ctx.nagi) : [];
    return { strikes, bowed };
  }

  /** Volta para a ronda: o ponto mais perto dela, contornando o que houver no caminho. */
  resume(): void {
    const { post, position } = this;
    this.speed = 0;
    if (this.kind.mover !== 'walker') return;
    let best = 0;
    post.route.forEach((p, i) => {
      if (Math.hypot(p.x - position.x, p.z - position.z) < Math.hypot(post.route[best].x - position.x, post.route[best].z - position.z)) best = i;
    });
    this.next = best;
    this.wait = 0;
    const to = post.route[best];
    this.detour = [];
    if (!this.ground.clearLine(position, to)) {
      const from = { x: Math.round(position.x), z: Math.round(position.z) };
      const path = this.ground.path(from, { x: Math.round(to.x), z: Math.round(to.z) }, 6);
      if (path) this.detour = [from, ...path.slice(0, -1)];
    }
  }

  /** Volta para o posto de uma vez (o funayūrei que afundou sobe lá). */
  home(): void {
    const start = this.post.route[0];
    this.position.x = start.x;
    this.position.z = start.z;
    this.speed = 0;
  }

  update(dt: number, time: number): void {
    const { kind, pose, combat } = this;
    if (combat.state === 'ok') {
      if (kind.mover === 'walker') this.walk(dt);
      else if (kind.mover === 'floater') this.drift(dt, time);
      else this.coil();
    } else {
      // Apanhando, em guarda ou no chão: não segue a ronda; só acompanha o chão (ou a água)
      this.speed *= Math.exp(-dt * 10);
      this.state = 'watch';
      if (kind.mover === 'walker') this.position.y = this.ground.heightAt(this.position.x, this.position.z);
      else if (kind.mover === 'floater') this.hover(time, combat.lying ? -HOVER : 0);
      else this.coil();
    }

    // Parado, a cabeça varre devagar de um lado para o outro, com pausas; em guarda, encara a Nagi
    const idle = this.state !== 'walk' && combat.state === 'ok';
    const sweep = noise.noise2(time * 0.22 + this.seed * 3.1, this.seed) * 2.2;
    const wanted = idle ? THREE.MathUtils.clamp(sweep, -1, 1) * kind.glance : 0;
    this.glance += (wanted - this.glance) * (1 - Math.exp(-dt * 2.5));
    pose.time = time + this.seed;
    pose.headYaw = this.glance;
    pose.bow = this.bow.amount;
    pose.move += (Math.min(1, this.speed / kind.speed || 0) - pose.move) * (1 - Math.exp(-dt * 6));
    pose.phase = (pose.phase + (this.speed * dt * TAU) / kind.style.stride) % TAU;
    poseBiped(this.figure, kind.style, pose);
    this.finishPose(time);
    this.guard += ((combat.state === 'guard' || combat.state === 'hurt' ? 1 : 0) - this.guard) * (1 - Math.exp(-dt * 8));
    this.combatPose();
    this.attacks.pose(this.figure);

    this.object.position.copy(this.position);
    this.turn.rotation.y = this.facing;
    this.placeBody();
    this.glow();
  }

  /** Ronda: anda até o próximo ponto, para, olha em volta, segue. Com um ponto só, é sentinela. */
  private walk(dt: number): void {
    const { kind, post, position } = this;
    let wanted = 0;
    if (this.wait > 0) {
      this.wait -= dt;
      this.state = 'watch';
      if (post.route.length === 1) this.facing += angleDiff(this.facing, post.facing) * (1 - Math.exp(-dt * 2));
    } else {
      this.state = 'walk';
      const to = this.detour[0] ?? post.route[this.next];
      const dx = to.x - position.x;
      const dz = to.z - position.z;
      const dist = Math.hypot(dx, dz);
      const turn = angleDiff(this.facing, Math.atan2(dx, dz));
      this.facing += THREE.MathUtils.clamp(turn * (1 - Math.exp(-dt * 6)), -3.2 * dt, 3.2 * dt);
      // Nas esquinas ele gira quase no lugar antes de seguir
      wanted = kind.speed * THREE.MathUtils.clamp(1.3 - Math.abs(turn) / 0.9, 0.12, 1);
      if (dist < 0.35) {
        if (this.detour.length > 0) this.detour.shift();
        else if (post.route.length === 1) this.wait = Infinity; // o sentinela de volta ao posto
        else {
          this.next = (this.next + 1) % post.route.length;
          // De vez em quando para na esquina e olha em volta
          if (noise.noise2(this.next * 5.3 + this.seed, position.x * 0.37 + position.z * 0.11) > -0.15) this.wait = 3.5 + 4 * Math.abs(Math.sin(this.seed * 12.9 + this.next));
        }
      }
      // A Nagi no caminho, logo à frente: ele espera em vez de passar por cima dela
      if (this.blocked()) wanted = 0;
    }
    this.speed += (wanted - this.speed) * (1 - Math.exp(-dt * 5));
    position.x += Math.sin(this.facing) * this.speed * dt;
    position.z += Math.cos(this.facing) * this.speed * dt;
    position.y = this.ground.heightAt(position.x, position.z);
  }

  /** À deriva sobre a água, sem nunca chegar ao raso: o rumo muda devagar e volta para o centro. */
  private drift(dt: number, time: number): void {
    const { kind, post, position } = this;
    const home = post.route[0];
    const out = Math.hypot(position.x - home.x, position.z - home.z);
    const back = Math.atan2(home.x - position.x, home.z - position.z);
    const whim = post.facing + noise.noise2(time * 0.05 + this.seed, 4.2) * TAU * 1.5;
    // Quanto mais longe do centro, mais o rumo é o de volta
    const pull = THREE.MathUtils.smoothstep(out, (post.drift ?? 6) * 0.5, post.drift ?? 6);
    const heading = whim + angleDiff(whim, back) * pull;
    this.facing += THREE.MathUtils.clamp(angleDiff(this.facing, heading) * (1 - Math.exp(-dt * 1.5)), -0.9 * dt, 0.9 * dt);
    // Vai e para: desliza um trecho, fica um tempo parado sobre a água
    const wanted = this.blocked() ? 0 : kind.speed * THREE.MathUtils.smoothstep(noise.noise2(time * 0.09 + this.seed * 2, 8.8), -0.25, 0.2);
    this.speed += (wanted - this.speed) * (1 - Math.exp(-dt * 1.2));
    position.x += Math.sin(this.facing) * this.speed * dt;
    position.z += Math.cos(this.facing) * this.speed * dt;
    this.hover(time);
    this.state = 'drift';
  }

  /** Pairando sobre a água (ou o chão): `offset` a mais (negativo: mais baixo). */
  private hover(time: number, offset = 0): void {
    const { position } = this;
    const floor = this.ground.heightAt(position.x, position.z);
    const depth = Math.max(0, this.ground.world.waterDepth(position.x, floor, position.z));
    position.y = floor + depth + HOVER + offset + 0.05 * Math.sin(time * 1.1 + this.seed) - this.combat.sunkDepth;
  }

  /** A Nagi está logo à frente, no caminho? */
  private blocked(): boolean {
    const n = this.nagi;
    if (!n) return false;
    const dx = n.x - this.position.x;
    const dz = n.z - this.position.z;
    const ahead = dx * Math.sin(this.facing) + dz * Math.cos(this.facing);
    return ahead > 0 && Math.hypot(dx, dz) < this.radius + 0.75 && Math.abs(n.y - this.position.y) < 1.8;
  }

  /** Na beira: não sai do lugar. */
  private coil(): void {
    const { position } = this;
    position.y = this.ground.heightAt(position.x, position.z);
    // A serpente acompanha o fundo, que desce para trás dela
    const back = this.ground.heightAt(position.x - Math.sin(this.facing) * 2.5, position.z - Math.cos(this.facing) * 2.5);
    this.slope = THREE.MathUtils.clamp(Math.atan2(back - position.y, 2.5) / DEG, -22, 8);
    this.speed = 0;
    this.state = 'coil';
  }

  /** O que cada um tem de seu, por cima da pose comum. */
  private finishPose(time: number): void {
    const b = this.figure.bones;
    const t = time + this.seed;
    const set = (name: string, x: number, y = 0): void => {
      b[name].quaternion.setFromAxisAngle(Y, y * DEG).multiply(q.setFromAxisAngle(X, x * DEG));
    };
    if (this.kind.id === 'kurozumi-soldier') {
      // A lança fica em pé: o braço que a segura não balança
      set('upperArm_R', 0);
      set('forearm_R', 0);
      set('hand_R', 0);
    } else if (this.kind.id === 'funayurei') {
      // Os braços pendem à frente, a concha na mão; a barra do quimono fica para trás quando desliza
      const drag = (this.speed / this.kind.speed) * 14;
      const sway = Math.sin(t * 0.9);
      set('upperArm_L', -24 - 3 * sway);
      set('forearm_L', -22);
      set('upperArm_R', -34 + 3 * sway);
      set('forearm_R', -30);
      set('thigh_L', 3 + drag + 2.5 * sway);
      set('thigh_R', 3 + drag - 2.5 * Math.sin(t * 0.9 + 1.1));
      set('shin_L', drag * 0.8);
      set('shin_R', drag * 0.8);
      set('spine', 5 + drag * 0.3);
      set('neck', 12, this.pose.headYaw * 0.4);
    } else if (this.kind.id === 'nure-onna') {
      // O tronco balança devagar; a serpente ondula do meio para a ponta, dentro d'água
      const lean = Math.sin(t * 0.5) * 5;
      b.hips.quaternion.setFromAxisAngle(Y, lean * 1.6 * DEG);
      set('spine', 4 + 2 * Math.sin(t * 0.7), -lean);
      set('upperArm_L', -8 + 4 * Math.sin(t * 0.6));
      set('upperArm_R', -8 - 4 * Math.sin(t * 0.6 + 0.8));
      let before = 0;
      for (let i = 3; i <= 8; i++) {
        const heading = (4 + (i - 2) * 4.5) * Math.sin(t * 1.3 - i * 0.85);
        set(`tail_${i}`, i === 3 ? this.slope : 0, heading - before);
        before = heading;
      }
    }
  }

  /** Por cima da pose: o tranco, a guarda, o corpo largado no chão e o levantar. */
  private combatPose(): void {
    const b = this.figure.bones;
    const { combat, kind } = this;
    const add = (name: string, x: number, z = 0): void => {
      const bone = b[name];
      if (!bone || (x === 0 && z === 0)) return;
      bone.quaternion.multiply(q.setFromAxisAngle(X, x * DEG));
      if (z !== 0) bone.quaternion.premultiply(q.setFromAxisAngle(Z, z * DEG));
    };
    const legs = 'thigh_L' in b;
    const g = this.guard;
    const f = combat.flinch;
    const fallen = combat.fallen;
    // Os joelhos meio dobrados da guarda (e no meio do levantar, apoiado num joelho)
    const kneel = Math.sin(Math.PI * combat.rising);
    if (legs) {
      const bend = g * (1 - fallen);
      add('thigh_L', -22 * bend - 70 * kneel - 14 * fallen);
      add('shin_L', 40 * bend + 95 * kneel + 26 * fallen);
      add('foot_L', -18 * bend - 25 * kneel);
      add('thigh_R', -22 * bend - 8 * kneel - 6 * fallen);
      add('shin_R', 40 * bend + 115 * kneel + 12 * fallen);
      add('foot_R', -18 * bend);
      b.hips.position.y -= legLength(this.figure) * (0.07 * bend + 0.28 * kneel);
    }
    // O tranco: o tronco e a cabeça jogam para trás e voltam
    add('spine', 8 * g - 12 * f + 20 * kneel);
    add('chest', -10 * f);
    add('neck', -8 * f);
    add('head', -12 * f);
    // Os braços da guarda, de cada um
    if (kind.id === 'kurozumi-soldier') {
      // A lança desce para a frente, as duas mãos nela
      add('upperArm_R', -38 * g);
      add('forearm_R', -46 * g);
      add('upperArm_L', -48 * g);
      add('forearm_L', -55 * g);
    } else if (kind.id === 'kawauso') {
      add('upperArm_L', -42 * g);
      add('forearm_L', -75 * g);
      add('upperArm_R', -30 * g);
      add('forearm_R', -85 * g);
    } else if (kind.id === 'funayurei') {
      add('upperArm_R', -80 * g);
      add('forearm_R', -20 * g);
    } else if (kind.id === 'nure-onna') {
      add('upperArm_L', -40 * g);
      add('forearm_L', -40 * g);
      add('upperArm_R', -40 * g);
      add('forearm_R', -40 * g);
    }
    if (kind.mover === 'serpent') {
      // Desmaiada, a nure-onna desaba para a frente, sobre a cauda; em guarda, ergue o tronco
      add('spine', -10 * g + 40 * fallen);
      add('chest', 25 * fallen);
      add('neck', 20 * fallen);
    } else {
      // Largado no chão: os braços abertos
      add('upperArm_L', 0, 50 * fallen);
      add('upperArm_R', 0, -50 * fallen);
      add('forearm_L', -25 * fallen);
      add('forearm_R', -25 * fallen);
    }
  }

  /** O corpo inteiro: a mola do tranco e a queda para o lado do golpe (com o pé como eixo). */
  private placeBody(): void {
    const { combat } = this;
    const fall = this.kind.mover === 'serpent' ? 0 : combat.fallen * (Math.PI / 2);
    const vx = combat.leanX + combat.fallX * fall;
    const vz = combat.leanZ + combat.fallZ * fall;
    const angle = Math.hypot(vx, vz);
    // Topo indo para (vx, vz): o giro é em volta de cima × direção
    if (angle > 1e-4) this.tilt.quaternion.setFromAxisAngle(axis.set(vz / angle, 0, -vx / angle), angle);
    else this.tilt.quaternion.identity();
    // Deitado, as costas ficam sobre o chão, não meio enterradas
    this.tilt.position.y = 0.13 * combat.fallen;
  }

  /** O clarão do acerto: o material dele próprio, clonado no primeiro golpe. */
  private glow(): void {
    const flash = this.combat.flash;
    if (flash <= 0 && !this.materials) return;
    if (!this.materials) {
      const own: THREE.Material[] = [];
      this.figure.object.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        const swap = (m: THREE.Material): THREE.Material => {
          const copy = m.clone();
          own.push(copy);
          return copy;
        };
        mesh.material = Array.isArray(mesh.material) ? mesh.material.map(swap) : swap(mesh.material);
      });
      this.materials = own;
    }
    const glow = flash * flash * 0.55;
    for (const m of this.materials) {
      const e = (m as THREE.MeshLambertMaterial).emissive;
      if (e) e.setRGB(glow, glow * 0.92, glow * 0.8);
    }
  }

  dispose(): void {
    this.combat.dispose();
    for (const m of this.materials ?? []) m.dispose();
  }
}

/** Todos os inimigos de um mapa. */
export class Enemies {
  readonly object = new THREE.Group();
  readonly enemies: Enemy[] = [];
  readonly ground: EnemyGround;
  private readonly mover: KnockMover | null;

  /** `physics`: com ela, cada um tem corpo (a Nagi não atravessa) e o recuo para nas paredes. */
  constructor(
    models: EnemyModels,
    world: EnemyWorld,
    private readonly physics: Physics | null = null,
  ) {
    this.ground = new EnemyGround(world);
    this.object.name = 'enemies';
    this.mover = physics ? createKnockMover(physics) : null;
    planEnemies(world, this.ground).forEach((post, i) => {
      const enemy = new Enemy(ENEMY_KINDS[post.kind], post, this.ground, models[post.kind] ?? null, i, physics);
      this.enemies.push(enemy);
      this.object.add(enemy.object);
    });
  }

  /** Põe todos na lista de alvos dos golpes e da trava de mira. */
  addTo(targets: CombatTargets): void {
    for (const enemy of this.enemies) targets.add(enemy);
  }

  /** Passo fixo: a IA e o combate de cada um. Devolve os golpes na Nagi e as reverências ao Mogu. */
  fixedUpdate(dt: number, ctx: EnemyAiContext): EnemyStepResult {
    const fallen = this.enemies.filter((e) => !e.alive).map((e) => e.position);
    const out: EnemyStepResult = { strikes: [], bows: [] };
    for (const enemy of this.enemies) {
      const { strikes, bowed } = enemy.fixedUpdate(dt, ctx, fallen, this.mover);
      out.strikes.push(...strikes);
      if (bowed) out.bows.push(enemy.position);
    }
    return out;
  }

  /** `eye`: a câmera; quem está longe demais não é animado nem desenhado. `nagi`: os pés dela. */
  update(dt: number, time: number, eye?: THREE.Vector3, nagi: THREE.Vector3 | null = null): void {
    for (const enemy of this.enemies) {
      enemy.nagi = nagi;
      const seen = !eye || enemy.position.distanceTo(eye) < FAR;
      enemy.object.visible = seen;
      if (seen) enemy.update(dt, time);
      enemy.combat.syncCollider();
    }
  }

  /** O que aconteceu com eles desde a última vez (para o som e o efeito). */
  takeEvents(): EnemyEvent[] {
    return this.enemies.flatMap((e) => e.combat.takeEvents());
  }

  dispose(): void {
    for (const enemy of this.enemies) enemy.dispose();
    if (this.mover && this.physics) this.physics.world.removeCharacterController(this.mover);
  }
}

/** Carrega os modelos dos inimigos; o que falhar fica de fora, sem derrubar o mapa. */
export async function loadEnemyModels(load: (url: string) => Promise<GLTF>): Promise<EnemyModels> {
  const models: EnemyModels = {};
  await Promise.all(
    ENEMY_KIND_IDS.map(async (id) => {
      try {
        models[id] = await load(enemyModelUrl(id));
      } catch (err) {
        console.warn(`O modelo do inimigo "${id}" não carregou`, err);
      }
    }),
  );
  return models;
}
