import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { legLength, poseBiped, restBipedPose } from '../characters/biped-pose';
import { createFigure, referenceFigure, type Figure } from '../characters/figure';
import type { CombatTarget, CombatTargets, Hit } from '../combat/targets';
import { Perlin } from '../core/noise';
import type { Physics } from '../core/physics';
import { enemyAiConfig as ai, defenseConfig } from '../data/config';
import { sleepConfig as sleepCfg } from '../data/config'; // o dardo de sono (bloco do dardo de sono)
import { distanceToSite, type Site } from '../world/village-layout';
import type { Awareness, EnemyAiContext, EnemyStepResult, EnemyStrike, SenseReport } from './enemy-ai';
import { emptySense } from './enemy-ai';
import { EnemyAttacks } from './enemy-attacks';
import { EnemyBrain, EnemySquad, type BrainBody } from './enemy-brain';
import { EnemyCombat, createKnockMover, type CombatBody, type EnemyCombatState, type EnemyEvent, type KnockMover } from './enemy-combat';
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
const aim = new THREE.Vector3();
const rel = new THREE.Quaternion();
const want = new THREE.Quaternion();
/** Quanto quem paira fica acima da água (m). */
const HOVER = 0.12;
/** Deitado de lado, quanto o corpo sobe (m): o ombro é mais largo que as costas (0,13). */
const SIDE_LIFT = 0.17;
/**
 * A arma de cada um, nos eixos do osso `weapon`: para onde ela comprida aponta e quanto vai da mão
 * até a ponta (m). Caído, ela deita ao longo do corpo e desce da mão até a ponta encostar no chão.
 */
const WEAPON_LAY: Partial<Record<EnemyKindId, { axis: THREE.Vector3; reach: number; clear?: number }>> = {
  'kurozumi-soldier': { axis: Y, reach: 1.45 }, // a lança, em pé na mão
  // O cabo da concha, para a frente; o copo pende abaixo do cabo: a ponta fica `clear` m acima do
  // chão, para o copo assentar nele em vez de entrar
  funayurei: { axis: Z, reach: 0.46, clear: 0.32 },
};
const grip = new THREE.Vector3();

/** Para que lado o corpo caído assentou (`Enemy.fallSides`). */
interface FallSides {
  back: number;
  front: number;
  side: number;
  sign: number;
  twist: number;
  dirX: number;
  dirZ: number;
}
/** Além disto da câmera ninguém é desenhado nem animado (m). */
const FAR = 170;

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * Um inimigo no mundo: faz a ronda, monta guarda, paira ou espreita. Percebe a Nagi
 * (`perceive`), desconfia, persegue, procura e volta (`EnemyBrain`, no passo fixo; o andar fica
 * aqui, no quadro), ataca (`EnemyAttacks`) e leva os golpes dela (`EnemyCombat`): o tranco, a
 * guarda, o desmaio e o levantar. Golpe por trás com ele fora do alerta derruba de uma vez.
 */
export class Enemy implements CombatTarget, CombatBody, BrainBody {
  readonly figure: Figure;
  /** Só a posição; dentro, a inclinação (tranco e queda, nos eixos do mundo) e, dentro dela, o giro. */
  readonly object = new THREE.Group();
  readonly position = new THREE.Vector3();
  readonly combat: EnemyCombat;
  /** O jeito do tipo: cone, ouvido, distância de luta, ataques (enemy-tactics.ts). */
  readonly tactics: Tactics;
  /** A cabeça: ronda, suspeita, alerta, busca, volta (enemy-brain.ts). */
  readonly brain: EnemyBrain;
  /** O terreno do posto (o portão do sentinela): ele pode pisar nele, os outros não. */
  readonly homeSite: Site | undefined;
  /** O último golpe que levou foi um ataque furtivo (por trás, fora do alerta: desmaiou de uma vez). */
  lastSneak = false;
  /** Ataques furtivos ainda não lidos (`Enemies.takeSneaks`). */
  sneakPending = false;
  /** O último golpe pegou na recuperação de um ataque, por trás, ou com ele cambaleando (dano dobrado). */
  lastPunish = false;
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
  /** Para onde está andando, perseguindo ou procurando (rad; pode ser de lado, rodeando). */
  private heading = 0;
  /** O estado do combate e os golpes no fim do último passo (para notar o empurrão do jato). */
  private lastCombat: EnemyCombatState = 'ok';
  private lastHits = 0;
  /** A lança está apontada pela guarda (para devolver ao descanso quando ela acaba). */
  private weaponAimed = false;
  /** A arma foi deitada no chão com ele (para devolver ao descanso quando ele levanta). */
  private weaponLaid = false;
  /** Os pesos de para que lado tomba (`fallSides`), sem alocar a cada quadro. */
  private readonly sides: FallSides = { back: 1, front: 0, side: 0, sign: 1, twist: 0, dirX: 0, dirZ: -1 };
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
    this.homeSite = ground.world.sites.find((site) => distanceToSite(site, start.x, start.z) < 1);
    this.brain = new EnemyBrain(this);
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

  /** Como a cabeça está (os sentidos usam: o salvo-conduto não acalma quem já está em alerta). */
  get awareness(): Awareness {
    return this.brain.awareness;
  }

  takeHit(hit: Hit): boolean {
    if (!this.combat.alive) return false;
    // Ataque furtivo: um golpe de verdade, por trás, com ele fora do alerta, derruba de uma vez
    const sneak = this.sneakable(hit);
    this.lastSneak = sneak;
    if (sneak) this.sneakPending = true;
    // Na recuperação de um ataque (a janela para bater nele), por trás dói o dobro; cambaleando
    // (ela aparou), de qualquer lado
    const opening = this.combat.staggered || (this.attacks.phase === 'recover' && this.fromBehind(hit));
    const punish = !sneak && hit.damage > 0 && opening;
    this.lastPunish = punish;
    this.brain.onHit(hit);
    this.bow.interrupt();
    this.attacks.cancel();
    const damage = sneak ? Math.max(hit.damage, this.combat.hp) : punish ? hit.damage * ai.punishScale : hit.damage;
    return this.combat.takeHit(damage === hit.damage ? hit : { ...hit, damage, finisher: hit.finisher || sneak });
  }

  // --- dardo de sono (agente "Dardo de sono") ---
  /**
   * O dardo de sono (`from`: de onde veio). Fora do alerta, dorme `seconds` sem alarme: a cabeça não
   * fica sabendo de nada (sem `brain.onHit`; no chão, ela só larga a luta, como no desmaio), o ataque
   * e a reverência param, e ele cai de lado (`EnemyCombat.sleep`). Em alerta, só fica tonto: lento
   * por um tempo (`sleepConfig.dazeSeconds`), e devolve false. A nure-onna não dorme. Devolve se dormiu.
   */
  sleep(seconds: number, from: { readonly x: number; readonly z: number }): boolean {
    if (this.kind.id === 'nure-onna' || !this.combat.canAct) return false;
    if (this.brain.awareness === 'alert') {
      this.slow(sleepCfg.dazeFactor, sleepCfg.dazeSeconds);
      return false;
    }
    this.bow.interrupt();
    this.attacks.cancel();
    return this.combat.sleep(seconds, from);
  }
  // --- fim do dardo de sono ---

  // --- makibishi (agente "Makibishi") ---
  /** A lentidão: a fração da velocidade e os segundos que faltam (0: anda normal). */
  private slowBy = 1;
  private slowLeft = 0;

  /**
   * Anda a `factor` da velocidade por `seconds` (os estrepes; o dardo em alerta). Uma lentidão por
   * cima da outra fica com a mais forte e a mais comprida. O tempo corre enquanto ele anda (na ronda
   * ou pela cabeça): apanhando ou atacando, a lentidão espera.
   */
  slow(factor: number, seconds: number): void {
    if (!(seconds > 0)) return;
    const f = THREE.MathUtils.clamp(factor, 0, 1);
    this.slowBy = this.slowLeft > 0 ? Math.min(this.slowBy, f) : f;
    this.slowLeft = Math.max(this.slowLeft, seconds);
  }

  /** Está lento agora? */
  get slowed(): boolean {
    return this.slowLeft > 0;
  }

  /** A fração da velocidade que ele usa neste quadro (1 sem lentidão); conta o tempo dela. */
  private slowness(dt: number): number {
    if (this.slowLeft <= 0) return 1;
    const f = this.slowBy;
    this.slowLeft = Math.max(0, this.slowLeft - dt);
    if (this.slowLeft === 0) this.slowBy = 1;
    return f;
  }
  // --- fim da makibishi ---

  /** O golpe veio de mais de `sneakAngle` da frente dele? (quem bateu está do lado contrário ao empurrão) */
  fromBehind(hit: Hit): boolean {
    const ax = -hit.dirX;
    const az = -hit.dirZ;
    const len = Math.hypot(ax, az);
    if (len < 1e-6) return false;
    const cos = (Math.sin(this.facing) * ax + Math.cos(this.facing) * az) / len;
    return Math.acos(THREE.MathUtils.clamp(cos, -1, 1)) > ai.sneakAngle * DEG;
  }

  /**
   * O caminho reto de (x0, z0) a (x1, z1) está livre? (o avanço e o salto dos ataques param na
   * parede e na beira). Quem já está fora do chão livre só precisa de um destino livre.
   */
  clear(x0: number, z0: number, x1: number, z1: number): boolean {
    if (this.kind.mover !== 'walker') return true;
    if (!this.ground.clear(x0, z0, this.homeSite)) return this.ground.clear(x1, z1, this.homeSite);
    return this.ground.clearLine({ x: x0, z: z0 }, { x: x1, z: z1 }, this.homeSite);
  }

  /**
   * O golpe é um ataque furtivo? Da lâmina da Nagi (não kunai nem jato), com dano, passando junto
   * do corpo, vindo de mais de `sneakAngle` da frente dele, e ele fora do alerta.
   */
  sneakable(hit: Hit): boolean {
    if (hit.attack === null || hit.damage <= 0 || this.brain.awareness === 'alert' || !this.combat.canAct) return false;
    const { position: p } = this;
    if (Math.hypot(hit.x - p.x, hit.z - p.z) > this.radius + ai.sneakReach) return false;
    return this.fromBehind(hit);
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
    const { combat } = this;
    // Empurrado sem golpe (o jato do Mogu): o tranco veio sem dano; desconfia de onde veio
    if (combat.state === 'hurt' && this.lastCombat !== 'hurt' && combat.hits === this.lastHits && combat.canAct) this.brain.onPush(ctx.mogu);
    // De pé (fora da água funda e do chão): percebe e pensa; se debatendo, a cabeça fica onde estava
    const able = combat.canAct;
    this.sense = able ? perceive(this, this.tactics, ctx, fallen) : this.sense;
    if (able) this.brain.fixedUpdate(dt, this.sense, ctx);
    else if (combat.lying) this.brain.knockOut();
    const bowed = able && this.kind.id === 'kawauso' && this.bow.fixedUpdate(dt, this, this.sense, ctx.mogu);
    combat.fixedUpdate(dt, ctx.nagi, mover);
    if (!combat.canAct) this.attacks.cancel();
    // Desmaiado (ou afundado) há um tempo: some também a água que ele jogou
    if (combat.lying && combat.time > 2) this.attacks.reset();
    // Sem poder agir, o ataque já parou: só a água no ar segue o voo
    const strikes = this.attacks.fixedUpdate(dt, this, ctx.nagi);
    // Ela aparou: cambaleia para longe dela (o cérebro, parado enquanto isso, volta depois)
    if (this.attacks.takeParried()) {
      const n = ctx.nagi;
      const p = this.position;
      combat.stagger(n ? n.x - p.x : Math.sin(this.facing), n ? n.z - p.z : Math.cos(this.facing));
    }
    this.lastCombat = combat.state;
    this.lastHits = combat.hits;
    return { strikes, bowed };
  }

  /**
   * Volta para a ronda: o ponto mais perto dela, contornando o que houver no caminho. Com a cabeça
   * em alerta ou procurando, não faz nada (o combate chama isto no fim da guarda; quem decide a
   * volta é a cabeça, que chama de novo quando for a hora).
   */
  resume(): void {
    const { post, position } = this;
    if (!this.brain.patrolling) return;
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
      const path = this.ground.path(from, { x: Math.round(to.x), z: Math.round(to.z) }, 6, this.homeSite);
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
    const { kind, pose, combat, brain } = this;
    // Atacando ou curvado, quem mexe nele é o ataque (ou ninguém)
    const busy = this.attacks.busy || this.bow.active;
    // A cabeça manda (perseguindo, procurando, indo olhar; o funayūrei voltando pela água funda)
    const steered = !brain.patrolling || brain.goal !== null;
    if (combat.state === 'flounder') this.flounder(dt);
    else if ((combat.state === 'ok' || combat.state === 'guard') && !busy && steered) this.pursue(dt, time);
    else if (combat.state === 'ok' && !busy) {
      if (kind.mover === 'walker') this.walk(dt);
      else if (kind.mover === 'floater') this.drift(dt, time);
      else this.coil();
    } else {
      // Apanhando, em guarda, atacando ou no chão: não segue a ronda; só acompanha o chão (ou a água).
      // Atacando, quem mexe x/z é o ataque (o avanço, o salto para trás)
      this.speed = this.attacks.busy ? 0 : this.speed * Math.exp(-dt * 10);
      this.state = 'watch';
      if (kind.mover === 'walker') {
        // Boiando (desmaiado na água funda), a altura é a da água, e quem a põe é o combate
        if (!combat.afloat) this.position.y = this.ground.heightAt(this.position.x, this.position.z);
      } else if (kind.mover === 'floater') this.hover(time, combat.lying ? -HOVER : 0);
      else this.coil();
    }

    // Parado, a cabeça varre devagar de um lado para o outro, com pausas; em guarda, encara a Nagi.
    // Desconfiado ou em alerta, olha para onde vira; procurando, olha em volta mais depressa.
    const idle = this.state !== 'walk' && combat.state === 'ok';
    let wanted: number;
    if (brain.patrolling) {
      const sweep = noise.noise2(time * 0.22 + this.seed * 3.1, this.seed) * 2.2;
      wanted = idle ? THREE.MathUtils.clamp(sweep, -1, 1) * kind.glance : 0;
    } else if (brain.lookAround && combat.state === 'ok') {
      wanted = THREE.MathUtils.clamp(noise.noise2(time * 0.6 + this.seed * 3.1, this.seed) * 2.4, -1, 1) * kind.glance;
    } else wanted = 0;
    this.glance += (wanted - this.glance) * (1 - Math.exp(-dt * 2.5));
    pose.time = time + this.seed;
    pose.headYaw = this.glance;
    pose.bow = this.bow.amount;
    // Se debatendo na água funda: as braçadas
    const swim = combat.state === 'flounder' ? 1 : 0;
    if (swim > 0 || pose.swim > 0) {
      pose.swim += (swim - pose.swim) * (1 - Math.exp(-dt * 6));
      if (pose.swim < 0.001) pose.swim = 0;
      pose.stroke = (pose.stroke + dt * ai.flounderStroke * pose.swim) % TAU;
    }
    pose.move += (Math.min(1, this.speed / kind.speed || 0) - pose.move) * (1 - Math.exp(-dt * 6));
    pose.phase = (pose.phase + (this.speed * dt * TAU) / kind.style.stride) % TAU;
    poseBiped(this.figure, kind.style, pose);
    this.finishPose(time);
    this.guard += ((combat.state === 'guard' || combat.state === 'hurt' ? 1 : 0) - this.guard) * (1 - Math.exp(-dt * 8));
    this.combatPose();
    this.attacks.pose(this.figure);

    this.object.position.copy(this.position);
    // Caindo, o corpo rola no próprio eixo até assentar de costas, de bruços ou de lado (`fallSides`);
    // a nure-onna não tomba (desaba sobre a cauda), então não rola
    const roll = kind.mover === 'serpent' ? 0 : this.sides.twist * combat.fallen;
    this.turn.rotation.y = this.facing + roll;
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
    wanted *= this.slowness(dt); // makibishi: lento (os estrepes, o dardo)
    this.speed += (wanted - this.speed) * (1 - Math.exp(-dt * 5));
    position.x += Math.sin(this.facing) * this.speed * dt;
    position.z += Math.cos(this.facing) * this.speed * dt;
    position.y = this.ground.heightAt(position.x, position.z);
  }

  /**
   * Andando pela cabeça (perseguindo, rodeando, indo olhar, procurando): até o `goal` dela, na
   * velocidade `pace`, virando para o `look` (rodeando, anda de lado). Quem anda não atravessa nada
   * nem entra na água; o funayūrei só vai pela água funda, deslizando pela beira de dentro; a
   * nure-onna não sai do lugar.
   */
  private pursue(dt: number, time: number): void {
    const { kind, position, brain } = this;
    const goal = brain.goal;
    let wanted = 0;
    let moveYaw = this.heading;
    if (goal && kind.mover !== 'serpent') {
      const dx = goal.x - position.x;
      const dz = goal.z - position.z;
      const dist = Math.hypot(dx, dz);
      if (dist > 0.05) {
        moveYaw = Math.atan2(dx, dz);
        // Chegando, desacelera (não passa do ponto)
        wanted = brain.pace * Math.min(1, dist / 0.6);
        // Sem para onde olhar, anda para a frente: nas esquinas gira antes de seguir
        if (!brain.look) wanted *= THREE.MathUtils.clamp(1.3 - Math.abs(angleDiff(this.facing, moveYaw)) / 0.9, 0.12, 1);
        if (this.inTheWay(moveYaw)) wanted = 0;
      }
    }
    this.heading = moveYaw;
    // O corpo vira para onde olha (ou para onde anda), no giro do tipo
    if (kind.mover !== 'serpent') {
      const look = brain.look;
      const face = look && Math.hypot(look.x - position.x, look.z - position.z) > 0.2 ? Math.atan2(look.x - position.x, look.z - position.z) : wanted > 0.05 ? moveYaw : this.facing;
      const rate = this.tactics.turnRate;
      this.facing += THREE.MathUtils.clamp(angleDiff(this.facing, face) * (1 - Math.exp(-dt * 8)), -rate * dt, rate * dt);
    }
    wanted *= this.slowness(dt); // makibishi: lento (os estrepes, o dardo)
    this.speed += (wanted - this.speed) * (1 - Math.exp(-dt * 5));
    if (this.speed < 1e-3 && wanted === 0) this.speed = 0;
    const step = this.speed * dt;
    if (step > 0) this.stepTo(Math.sin(this.heading) * step, Math.cos(this.heading) * step);
    this.state = this.speed > 0.15 ? 'walk' : 'watch';
    if (kind.mover === 'walker') position.y = this.ground.heightAt(position.x, position.z);
    else if (kind.mover === 'floater') this.hover(time);
    else this.coil();
  }

  /** Dá o passo (dx, dz) se dá para ficar lá; senão escorrega ao longo do que bloqueia, ou para. */
  private stepTo(dx: number, dz: number): void {
    const { position } = this;
    const ok = (x: number, z: number): boolean => this.standable(x, z);
    const x = position.x;
    const z = position.z;
    // Já fora do chão livre (empurrado para um canto): deixa sair, sem ir para a água
    const stuckHere = !ok(x, z);
    const fine = (nx: number, nz: number): boolean => (stuckHere ? this.kind.mover !== 'walker' || this.ground.depthAt(nx, nz) <= ai.shallowMax : ok(nx, nz));
    if (fine(x + dx, z + dz)) {
      position.x += dx;
      position.z += dz;
      return;
    }
    const len = Math.hypot(dx, dz);
    if (this.kind.mover === 'floater') {
      // Pela beira de dentro: o primeiro rumo, perto do pedido, que ainda é água funda
      const yaw = Math.atan2(dx, dz);
      for (const turn of [0.5, -0.5, 1, -1, 1.5, -1.5]) {
        const nx = x + Math.sin(yaw + turn) * len;
        const nz = z + Math.cos(yaw + turn) * len;
        if (fine(nx, nz)) {
          position.x = nx;
          position.z = nz;
          this.brain.blocked = Math.abs(turn) >= 1;
          return;
        }
      }
    } else if (fine(x + dx, z)) {
      position.x += dx;
      this.brain.blocked = Math.abs(dx) < len * 0.3;
      return;
    } else if (fine(x, z + dz)) {
      position.z += dz;
      this.brain.blocked = Math.abs(dz) < len * 0.3;
      return;
    }
    this.speed = 0;
    this.brain.blocked = true;
  }

  /** Dá para ficar de pé (ou pairar) em (x, z), andando pela cabeça? */
  private standable(x: number, z: number): boolean {
    if (this.kind.mover === 'floater') {
      const home = this.post.route[0];
      return this.ground.depthAt(x, z) > ai.deepWater && Math.hypot(x - home.x, z - home.z) < ai.deepLeash;
    }
    return this.ground.clear(x, z, this.homeSite);
  }

  /** A Nagi logo à frente, no rumo `yaw`? (para não passar por cima dela) */
  private inTheWay(yaw: number): boolean {
    const n = this.nagi;
    if (!n) return false;
    const dx = n.x - this.position.x;
    const dz = n.z - this.position.z;
    const ahead = dx * Math.sin(yaw) + dz * Math.cos(yaw);
    return ahead > 0 && Math.hypot(dx, dz) < this.radius + 0.6 && Math.abs(n.y - this.position.y) < 1.8;
  }

  /** Se debatendo na água funda: quem o leva para a margem (e põe a altura) é o combate. */
  private flounder(dt: number): void {
    this.speed *= Math.exp(-dt * 4);
    this.state = 'watch';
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
    // x: no eixo do próprio osso (dobrar); z: de lado, nos eixos do pai; y: girar no próprio eixo
    const add = (name: string, x: number, z = 0, y = 0): void => {
      const bone = b[name];
      if (!bone || (x === 0 && z === 0 && y === 0)) return;
      if (y !== 0) bone.quaternion.multiply(q.setFromAxisAngle(Y, y * DEG));
      bone.quaternion.multiply(q.setFromAxisAngle(X, x * DEG));
      if (z !== 0) bone.quaternion.premultiply(q.setFromAxisAngle(Z, z * DEG));
    };
    const legs = 'thigh_L' in b;
    const g = this.guard;
    const f = combat.flinch;
    const fallen = combat.fallen;
    // Para que lado tomba, nos eixos dele: de costas, de bruços ou de lado (um deles é 1, os outros 0)
    const { back, front, side, sign } = this.fallSides();
    const flat = 1 - side;
    // Os joelhos meio dobrados da guarda (e no meio do levantar, apoiado num joelho)
    const kneel = Math.sin(Math.PI * combat.rising);
    if (legs) {
      const bend = g * (1 - fallen);
      add('thigh_L', -22 * bend - 70 * kneel - 14 * fallen * flat);
      add('shin_L', 40 * bend + 95 * kneel + 26 * fallen * flat);
      add('foot_L', -18 * bend - 25 * kneel);
      add('thigh_R', -22 * bend - 8 * kneel - 6 * fallen * flat);
      add('shin_R', 40 * bend + 115 * kneel + 12 * fallen * flat);
      add('foot_R', -18 * bend);
      b.hips.position.y -= legLength(this.figure) * (0.07 * bend + 0.28 * kneel);
    }
    // O tranco: o tronco e a cabeça jogam para trás e voltam
    add('spine', 8 * g - 12 * f + 20 * kneel);
    add('chest', -10 * f);
    add('neck', -8 * f);
    add('head', -12 * f);
    // Aparado: cambaleia para trás
    const st = combat.staggerAmount;
    if (st > 0) this.staggerPose(add, st, combat.time, legs);
    // Os braços da guarda, de cada um
    if (kind.id === 'kurozumi-soldier') {
      // A lança desce para a frente, as duas mãos nela, com a ponta para ela
      add('upperArm_R', -38 * g);
      add('forearm_R', -46 * g);
      add('upperArm_L', -48 * g);
      add('forearm_L', -55 * g);
      this.aimWeapon(g);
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
      // O funayūrei caído larga os braços que pendiam à frente (`finishPose`): eles se desfazem
      if (kind.id === 'funayurei') {
        add('upperArm_L', 24 * fallen);
        add('forearm_L', 22 * fallen);
        add('upperArm_R', 34 * fallen);
        add('forearm_R', 30 * fallen);
      }
      // Largado de costas: os braços abertos, os cotovelos meio dobrados (para cima)
      const up = fallen * back;
      add('upperArm_L', 0, 50 * up);
      add('upperArm_R', 0, -50 * up);
      add('forearm_L', -25 * up);
      add('forearm_R', -25 * up);
      // De bruços: abertos também, mas um pouco para trás (para cima), sem o cotovelo enfiar a mão
      // no chão, e a cabeça virada de lado
      const down = fallen * front;
      add('upperArm_L', 14 * down, 55 * down);
      add('upperArm_R', 14 * down, -55 * down);
      add('forearm_L', -8 * down);
      add('forearm_R', -8 * down);
      add('neck', 0, 0, 35 * down);
      add('head', 0, 0, 40 * down);
      if (side > 0) this.sidePose(add, fallen * side, sign, legs);
    }
    this.layWeapon(fallen);
  }

  /**
   * O cambaleio do aparo, por `w` (0 a 1), `time` s depois dele: o tronco e a cabeça jogados para
   * trás, os braços abertos (a arma desviada para fora) e, em quem tem pernas, um passo de recuo
   * com a perna direita, a esquerda meio dobrada. O corpo balança de um lado para o outro, cada vez
   * menos. A nure-onna, sem pernas, recua o tronco inteiro sobre a cauda.
   */
  private staggerPose(add: (name: string, x: number, z?: number, y?: number) => void, w: number, time: number, legs: boolean): void {
    const b = this.figure.bones;
    const sway = Math.sin(time * 11) * Math.max(0, 1 - time / defenseConfig.staggerTime) * w;
    add('spine', -16 * w, 7 * sway);
    add('chest', -10 * w, 5 * sway);
    add('neck', -8 * w);
    add('head', -14 * w, -6 * sway);
    // Os braços se abrem para os lados, um pouco erguidos, os cotovelos meio dobrados
    add('upperArm_L', -18 * w, 58 * w);
    add('upperArm_R', -18 * w, -58 * w);
    add('forearm_L', -28 * w);
    add('forearm_R', -28 * w);
    if (legs) {
      // A perna direita vai para trás (o passo de recuo), a esquerda dobra um pouco; os pés chapados
      add('thigh_R', 26 * w);
      add('shin_R', 22 * w);
      add('foot_R', -48 * w);
      add('thigh_L', -12 * w);
      add('shin_L', 20 * w);
      add('foot_L', -8 * w);
      b.hips.position.y -= legLength(this.figure) * 0.05 * w;
    } else if (this.kind.mover === 'serpent') {
      // O tronco recua e sobe sobre a cauda, como quem leva um susto
      b.hips.position.z -= 0.2 * w;
      b.hips.position.y += 0.06 * w;
      add('spine', -12 * w);
    }
  }

  /**
   * Para que lado ele tomba, nos eixos dele (`combat.fallX/Z` são do mundo). Ninguém fica deitado
   * meio de lado: a queda assenta no mais perto entre de costas, de bruços e de lado, e `twist` é
   * quanto o corpo gira no próprio eixo para isso (rad, somado ao `facing` conforme cai). `back`,
   * `front` e `side` são 0 ou 1; `sign` é +1 se tomba para a esquerda dele (+x da figura), -1 para
   * a direita; (`dirX`, `dirZ`) é o lado do chão nos eixos da figura, depois do giro.
   */
  private fallSides(): FallSides {
    const { fallX, fallZ } = this.combat;
    const s = Math.sin(this.facing);
    const c = Math.cos(this.facing);
    const angle = Math.atan2(fallX * c - fallZ * s, fallX * s + fallZ * c);
    const settled = Math.round(angle / (Math.PI / 2)) * (Math.PI / 2);
    const out = this.sides;
    out.twist = angle - settled;
    out.dirX = Math.round(Math.sin(settled));
    out.dirZ = Math.round(Math.cos(settled));
    out.back = out.dirZ < 0 ? 1 : 0;
    out.front = out.dirZ > 0 ? 1 : 0;
    out.side = out.dirX !== 0 ? 1 : 0;
    out.sign = out.dirX < 0 ? -1 : 1;
    return out;
  }

  /**
   * Deitado de lado (o dardo de sono, ou o golpe que vem de lado), por `w` (0 a 1). `sign`: +1 se o
   * chão está à esquerda dele (+x da figura). O tronco curva um pouco para o lado de cima (os ombros
   * são mais largos que o quadril); o braço de baixo vai para a frente, com o cotovelo dobrado, o
   * antebraço no chão diante do rosto; o de cima cai por cima do corpo, a mão no chão à frente do
   * peito; a perna de cima dobra para a frente e o joelho desce até o chão, a de baixo quase reta.
   */
  private sidePose(add: (name: string, x: number, z?: number, y?: number) => void, w: number, sign: number, legs: boolean): void {
    // Nos braços e nas pernas (que apontam para baixo), z positivo leva para +x
    const low = sign > 0 ? 'L' : 'R';
    const high = sign > 0 ? 'R' : 'L';
    // `toGround` em z: para o lado do chão; `-toGround`: para cima
    const toGround = sign * w;
    // A coluna aponta para cima: nela, z positivo leva para -x (para longe do chão)
    add('spine', 0, 7 * toGround);
    add('chest', 0, 7 * toGround);
    add('neck', 0, -12 * toGround);
    add(`upperArm_${low}`, -80 * w, -12 * toGround);
    add(`forearm_${low}`, -75 * w);
    add(`upperArm_${high}`, -40 * w, 80 * toGround);
    add(`forearm_${high}`, -20 * w);
    if (legs) {
      add(`thigh_${high}`, -48 * w, 14 * toGround);
      add(`shin_${high}`, 62 * w);
      add(`foot_${high}`, 12 * w);
      add(`thigh_${low}`, -14 * w);
      add(`shin_${low}`, 26 * w);
    }
  }

  /**
   * Caído, a arma (o osso `weapon`) deita junto do corpo: ao longo dele, da mão para o lado da
   * cabeça, descendo da altura da mão até a ponta (a `reach` dela) encostar no chão, misturando com o
   * descanso (ou com a guarda) por `amount`. Deitado, o chão fica para o lado da queda (`sides`), e a
   * altura de um ponto da figura é a do corpo deitado menos o quanto ele avança para esse lado.
   */
  private layWeapon(amount: number): void {
    const weapon = this.figure.bones.weapon;
    if (!weapon) return;
    if (amount < 1e-3) {
      if (this.weaponLaid) weapon.quaternion.identity();
      this.weaponLaid = false;
      return;
    }
    const { dirX, dirZ } = this.sides;
    // Onde a arma está presa (a mão), nos eixos da figura, e a altura dela com ele deitado
    grip.set(0, 0, 0);
    rel.identity();
    for (let node: THREE.Object3D | null = weapon; node && node !== this.figure.object; node = node.parent) {
      node.updateMatrix();
      grip.applyMatrix4(node.matrix);
      if (node !== weapon) rel.premultiply(node.quaternion);
    }
    const height = this.lift() - (grip.x * dirX + grip.z * dirZ);
    const lay = WEAPON_LAY[this.kind.id] ?? { axis: Y, reach: 0 };
    const dip = lay.reach > 0 ? Math.asin(THREE.MathUtils.clamp((height - (lay.clear ?? 0)) / lay.reach, lay.clear ? -0.6 : 0, 0.6)) : 0;
    aim.set(dirX * Math.sin(dip), Math.cos(dip), dirZ * Math.sin(dip));
    want.setFromUnitVectors(lay.axis, aim).premultiply(rel.invert());
    // Parte do descanso (ou da lança apontada pela guarda neste quadro): levantando, volta aos poucos
    if (!this.weaponAimed) weapon.quaternion.identity();
    weapon.quaternion.slerp(want, Math.min(1, amount));
    this.weaponLaid = true;
  }

  /** Quanto o corpo deitado sobe do chão (m): as costas; de lado, o ombro, mais largo. */
  private lift(): number {
    return this.kind.mover !== 'serpent' && this.sides.side > 0 ? SIDE_LIFT : 0.13;
  }

  /**
   * Aponta a lança (o osso `weapon`, em pé na mão no descanso) para a frente e um pouco para baixo,
   * nos eixos da raiz da figura, misturando com o descanso por `amount` (o ataque, depois, manda nela).
   */
  private aimWeapon(amount: number): void {
    const weapon = this.figure.bones.weapon;
    if (!weapon) return;
    if (amount < 1e-3) {
      if (this.weaponAimed) weapon.quaternion.identity();
      this.weaponAimed = false;
      return;
    }
    rel.identity();
    for (let node = weapon.parent; node && node !== this.figure.object; node = node.parent) rel.premultiply(node.quaternion);
    want.setFromUnitVectors(Y, aim.set(0, -0.3, 1).normalize()).premultiply(rel.invert());
    weapon.quaternion.identity().slerp(want, Math.min(1, amount));
    this.weaponAimed = true;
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
    // Deitado, as costas ficam sobre o chão, não meio enterradas; de lado, o ombro é mais largo
    this.tilt.position.y = this.lift() * combat.fallen;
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
  /** O turno de ataque (no máximo dois atacando no mapa todo) e os avisos entre vizinhos. */
  readonly squad = new EnemySquad();
  private readonly mover: KnockMover | null;

  /** Quantos já entraram no mapa (a semente de cada um, também dos postos em tempo de jogo). */
  private made = 0;

  /** `physics`: com ela, cada um tem corpo (a Nagi não atravessa) e o recuo para nas paredes. */
  constructor(
    private readonly models: EnemyModels,
    world: EnemyWorld,
    private readonly physics: Physics | null = null,
  ) {
    this.ground = new EnemyGround(world);
    this.object.name = 'enemies';
    this.mover = physics ? createKnockMover(physics) : null;
    for (const post of planEnemies(world, this.ground)) this.spawn(post);
  }

  /**
   * Põe um inimigo no mapa em tempo de jogo, num posto feito na hora (o chefe chamando reforços:
   * os funayūrei do Abade, enemies/boss-director.ts). Ele entra na turma (o turno de ataque) e na
   * cena; quem chama o põe na lista de alvos (`CombatTargets.add`) se quiser que leve golpe.
   */
  spawn(post: EnemyPost): Enemy {
    const enemy = new Enemy(ENEMY_KINDS[post.kind], post, this.ground, this.models[post.kind] ?? null, this.made++, this.physics);
    this.enemies.push(enemy);
    this.squad.join(enemy.brain);
    this.object.add(enemy.object);
    return enemy;
  }

  /**
   * Tira do mapa um inimigo (posto com `spawn` ou não): sai da cena, da turma e da física. Quem o
   * pôs nos alvos tira de lá também (`CombatTargets.remove`). Devolve se ele estava no mapa.
   */
  despawn(enemy: Enemy): boolean {
    const i = this.enemies.indexOf(enemy);
    if (i < 0) return false;
    this.enemies.splice(i, 1);
    const b = this.squad.brains.indexOf(enemy.brain);
    if (b >= 0) this.squad.brains.splice(b, 1);
    this.squad.release(enemy.brain);
    enemy.object.removeFromParent();
    enemy.dispose();
    return true;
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
    }
    this.separate();
    for (const enemy of this.enemies) enemy.combat.syncCollider();
  }

  /**
   * Quem anda pela cabeça (perseguindo, procurando) não entra um no outro: dois perto demais se
   * afastam, cada um metade, se o chão de lá deixa. A ronda já não se cruza; o ataque mexe sozinho.
   */
  private separate(): void {
    const free = this.enemies.filter((e) => e.kind.mover === 'walker' && !e.brain.patrolling && e.combat.canAct && !e.attacks.busy);
    for (let i = 0; i < free.length; i++) {
      for (let j = i + 1; j < free.length; j++) {
        const a = free[i].position;
        const b = free[j].position;
        const dx = b.x - a.x;
        const dz = b.z - a.z;
        const d = Math.hypot(dx, dz);
        const want = free[i].radius + free[j].radius + 0.5;
        if (d >= want || d < 1e-4) continue;
        const push = (want - d) * 0.5;
        const ux = (dx / d) * push;
        const uz = (dz / d) * push;
        if (free[i].clear(a.x, a.z, a.x - ux, a.z - uz)) {
          a.x -= ux;
          a.z -= uz;
        }
        if (free[j].clear(b.x, b.z, b.x + ux, b.z + uz)) {
          b.x += ux;
          b.z += uz;
        }
      }
    }
  }

  /** Quem caiu num ataque furtivo desde a última vez (para o som e o efeito). */
  takeSneaks(): Enemy[] {
    const out = this.enemies.filter((e) => e.sneakPending);
    for (const e of out) e.sneakPending = false;
    return out;
  }

  /** O que aconteceu com eles desde a última vez (para o som e o efeito). */
  takeEvents(): EnemyEvent[] {
    return this.enemies.flatMap((e) => e.combat.takeEvents().map((ev) => ({ ...ev, enemy: e.kind.id })));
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
