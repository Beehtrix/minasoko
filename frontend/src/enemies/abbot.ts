import * as THREE from 'three';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { legLength, poseBiped, restBipedPose } from '../characters/biped-pose';
import { createFigure, referenceFigure, type Figure } from '../characters/figure';
import { abbotGuardRules, NO_DEFENSE, resolveDefense, type DefenseOutcome, type NagiDefense } from '../combat/defense';
import type { CombatTarget, Hit } from '../combat/targets';
import { Perlin } from '../core/noise';
import { RAPIER, type Physics } from '../core/physics';
import { abbotConfig as cfg } from '../data/config';
import { sightIgnored } from '../world/stealth';
import { segmentDistanceSq } from './enemy-attacks';
import { ABADE } from './enemy-kinds';

/**
 * O Abade do Templo Afundado (o chefe da fase 7): o corpo, os golpes e a pose. Quem decide o que ele
 * faz e quando (as fases, a água, os sinos, o véu) é o `BossDirector` (boss-director.ts); aqui fica
 * o que ele sabe fazer, no molde dos ataques dos inimigos (enemy-attacks.ts): cada ação tem preparo
 * com aviso (`telegraph`), golpe em cápsula e recuperação.
 *
 * Imune ao que derruba os inimigos comuns: não tem ataque furtivo (golpe por trás é um golpe), não
 * dorme com o dardo, não desmaia nem recua com o empurrão do golpe. Leva dano só quando a luta está
 * valendo (`engaged`), fora d'água e sem o véu; nas janelas (`punish`), dói mais.
 */

/** Os pés da Nagi e o que importa para os golpes dele. */
export interface AbbotFoe {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly radius: number;
  readonly height: number;
  /** Nos iframes do rolamento: nenhum golpe a acerta (a não ser que seja a esquiva perfeita, que vale como um). */
  readonly dodging: boolean;
  /** A guarda dela e o rolamento (combat/defense.ts); sem isto, nenhuma defesa além do `dodging`. */
  readonly defense?: NagiDefense;
}

/** Um golpe que pegou a Nagi: quanto tira, para onde empurra e o pulinho. */
export interface AbbotStrike {
  readonly damage: number;
  readonly dirX: number;
  readonly dirZ: number;
  readonly knock: number;
  readonly lift: number;
  readonly attack: AbbotAct;
  /** O que a defesa dela fez (combat/defense.ts; regras em `ABBOT_GUARD_RULES`). */
  readonly outcome: DefenseOutcome;
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/**
 * O que ele está fazendo:
 *   meditate  ajoelhado no meio do salão, antes da luta (ou vencido, sem corpo)
 *   rise      levantando (o começo da luta, o fim da janela de joelhos)
 *   stand     de pé, em guarda: anda atrás dela e escolhe o golpe
 *   sweep · thrust · slam   os golpes da fase 1 (a varrida e a estocada valem nas outras também)
 *   guard     em guarda, o cajado atravessado à frente: apara os golpes dela (fase 1, depois de uns
 *             golpes seguidos)
 *   counter   o contra-ataque de quem aparou: uma varrida curta, de aviso mais rápido
 *   ringBack  toca o sino das costas com o cajado (a água sobe)
 *   kneel     de joelhos, sem o véu (a janela grande da fase 2)
 *   seal      bate o cajado no selo do piso (começo da fase 3)
 *   sink · under · emerge · exposed   o mergulho da fase 3
 *   stagger   cambaleando (o jato do Mogu, ou um golpe dele que ela aparou)
 *   defeat    ajoelha, o sino racha, desfaz-se em luz
 */
export type AbbotAct =
  | 'meditate'
  | 'rise'
  | 'stand'
  | 'sweep'
  | 'thrust'
  | 'slam'
  | 'guard'
  | 'counter'
  | 'ringBack'
  | 'kneel'
  | 'seal'
  | 'sink'
  | 'under'
  | 'emerge'
  | 'exposed'
  | 'stagger'
  | 'defeat';

/** O que aconteceu, para o som e o efeito (o diretor lê com `takeEvents`). */
export interface AbbotEvent {
  readonly kind:
    | 'windup' // começou o preparo de um golpe
    | 'swing' // soltou o golpe (as argolas do cajado)
    | 'leap' // saltou
    | 'land' // caiu batendo no chão: sai a onda
    | 'hit' // pegou a Nagi
    | 'hurt' // levou golpe
    | 'veil' // o golpe bateu no véu d'água
    | 'guard' // pôs o cajado atravessado: vai aparar
    | 'parry' // aparou um golpe dela
    | 'shrug' // o dardo ou o empurrão não fizeram nada
    | 'bell' // o cajado bateu no sino das costas
    | 'seal' // o cajado quebrou o selo do piso
    | 'sink' // afundou
    | 'emerge' // emergiu
    | 'crack' // o sino das costas rachou (derrota)
    | 'gone'; // desfez-se de vez
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Força (0 a 1), para o volume e o tamanho do efeito. */
  readonly strength: number;
}

/** A onda em anel do "sino no chão": de onde sai, o raio agora e quem já levou. */
export interface AbbotWave {
  x: number;
  y: number;
  z: number;
  radius: number;
  struck: boolean;
}

const noise = new Perlin(7719);
const DEG = Math.PI / 180;
const TAU = Math.PI * 2;
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const q = new THREE.Quaternion();
const qRel = new THREE.Quaternion();
const qWant = new THREE.Quaternion();
const dir = new THREE.Vector3();
/** O colisor fica um pouco acima do chão (como o dos inimigos): degraus baixos não o prendem. */
const LIFT = 0.12;
/** O recuo (m) do cambaleio do aparo, e em quanto tempo (s) ele o dá. */
const PARRY_RECOIL = 0.6;
const RECOIL_TIME = 0.3;

function clamp01(v: number): number {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}

function smooth(u: number): number {
  const t = clamp01(u);
  return t * t * (3 - 2 * t);
}

function easeOut(u: number): number {
  const t = clamp01(u);
  return 1 - (1 - t) * (1 - t);
}

/** O formato de uma varrida (a de sempre e a do contra-ataque). */
interface SweepShape {
  readonly windup: number;
  readonly strike: number;
  readonly recover: number;
  readonly arc: readonly [number, number];
  readonly inner: number;
  readonly reach: number;
  readonly height: number;
  readonly radius: number;
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

export function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/** Quanto dura cada ação (s); `Infinity` = até o diretor mandar outra. */
export function actTime(act: AbbotAct): number {
  switch (act) {
    case 'rise':
      return cfg.rise;
    case 'sweep':
      return cfg.sweep.windup + cfg.sweep.strike + cfg.sweep.recover;
    case 'thrust':
      return cfg.thrust.windup + cfg.thrust.strike + cfg.thrust.recover;
    case 'slam':
      return cfg.slam.windup + cfg.slam.air + cfg.slam.recover;
    case 'guard':
      return cfg.guard.time;
    case 'counter':
      return cfg.guard.counter.windup + cfg.guard.counter.strike + cfg.guard.counter.recover;
    case 'ringBack':
      return cfg.ring.time;
    case 'kneel':
      return cfg.kneel;
    case 'seal':
      return cfg.seal.time;
    case 'sink':
      return cfg.dive.sink;
    case 'under':
      return cfg.dive.under;
    case 'emerge':
      return cfg.dive.emerge;
    case 'exposed':
      return cfg.dive.exposed;
    case 'stagger':
      return cfg.stagger;
    case 'defeat':
      return cfg.defeat.fade;
    default:
      return Infinity;
  }
}

/** Em que parte do golpe ele está: preparo (o aviso), golpe ou recuperação (a janela). */
export function actPhase(act: AbbotAct, t: number): 'windup' | 'strike' | 'recover' | null {
  const parts = act === 'sweep' ? cfg.sweep : act === 'thrust' ? cfg.thrust : act === 'counter' ? cfg.guard.counter : null;
  if (parts) return t < parts.windup ? 'windup' : t < parts.windup + parts.strike ? 'strike' : 'recover';
  if (act === 'slam') return t < cfg.slam.windup ? 'windup' : t < cfg.slam.windup + cfg.slam.air ? 'strike' : 'recover';
  return null;
}

export class Abbot implements CombatTarget {
  readonly figure: Figure;
  /** Só a posição e o giro; dentro, a figura (que mergulha e cambaleia). */
  readonly object = new THREE.Group();
  readonly position = new THREE.Vector3();
  facing = 0;
  /** Vida (pontos). */
  hp: number = cfg.hp;
  readonly maxHp: number = cfg.hp;
  /** A vida não passa disto (o limite da fase, até o diretor trocar). */
  hpFloor = 0;
  /** A luta está valendo (antes dela e depois da derrota, não leva golpe nem trava a mira). */
  engaged = false;
  /** O véu d'água da fase 2: os golpes batem nele e não tiram vida. */
  veil = false;
  /** Debug: nada tira vida. */
  invincible = false;
  /** O aviso do golpe, de 0 a 1 (o brilho). */
  telegraph = 0;
  /** O clarão do acerto (1 → 0). */
  flash = 0;
  /** Desfazendo-se em luz (derrota): 0 inteiro, 1 sumiu. */
  fade = 0;
  act: AbbotAct = 'meditate';
  /** Segundos dentro da ação de agora. */
  t = 0;
  /** Onde o salto vai cair / onde ele vai emergir. */
  readonly aim = new THREE.Vector3();
  /** A onda do "sino no chão" que está correndo (null: nenhuma). */
  wave: AbbotWave | null = null;
  /** Andando agora (m/s), para a passada. */
  speed = 0;
  /**
   * A guarda da fase 1: depois de quantos golpes seguidos dela ele apara (0: não apara; o diretor
   * sorteia a cada guarda), quantos já vieram em fila e há quanto tempo (s) veio o último.
   */
  guardAfter = 0;
  streak = 0;
  sinceHit = Infinity;
  /** Aparou algum golpe nesta guarda (o diretor solta o contra-ataque). */
  parried = false;
  /**
   * A altura (y do mundo) abaixo da qual a varrida não passa: na fase 3 o diretor a põe rente à
   * água funda (quem está sobre ela ou num toco leva); -Infinity: a meia altura de sempre.
   */
  sweepLevel = -Infinity;

  private readonly pose = restBipedPose();
  private readonly turn = new THREE.Group();
  /** O quanto está de joelhos e em guarda (suavizados, 0 a 1). */
  private kneelAmount = 1;
  private guardAmount = 0;
  /** Para onde o golpe vai (rad): o giro do fim do preparo. */
  private heading = 0;
  /** Metros que o avanço do golpe de agora já andou; de onde o salto saiu. */
  private moved = 0;
  private readonly leapFrom = new THREE.Vector3();
  private struck = false;
  private lastT = 0;
  /** Quando (o `t` da guarda) aparou o último golpe. */
  private parryAt = -1;
  /** Quanto dura a ação de agora (s): a de `actTime`, menos o cambaleio do aparo dela (`parryStagger`). */
  private length = Infinity;
  /** O recuo do cambaleio do aparo (m): o tranco que a lâmina dela dá no cajado; 0 no do jato. */
  private recoil = 0;
  private readonly events: AbbotEvent[] = [];
  private materials: THREE.Material[] | null = null;
  private readonly collider: RAPIER.Collider | null;

  constructor(
    gltf: GLTF | null,
    private readonly physics: Physics | null = null,
  ) {
    this.figure = gltf ? createFigure(gltf, ABADE.skeleton) : referenceFigure(ABADE.skeleton);
    this.turn.add(this.figure.object);
    this.object.add(this.turn);
    this.object.name = 'abade';
    this.object.traverse((o) => (o.castShadow = true));
    if (physics) {
      const half = (cfg.height - 2 * cfg.radius) / 2;
      this.collider = physics.world.createCollider(RAPIER.ColliderDesc.capsule(half, cfg.radius).setTranslation(0, LIFT + cfg.radius + half, 0));
      sightIgnored.add(this.collider.handle);
    } else this.collider = null;
  }

  // ---------------------------------------------------------------- alvo dos golpes dela

  get radius(): number {
    return cfg.radius;
  }

  /** De joelhos, o corpo é mais baixo (o golpe por cima passa). */
  get height(): number {
    return lerp(cfg.height, cfg.kneelHeight, this.kneelAmount);
  }

  /** Leva golpe agora? (debaixo d'água, desfazendo-se ou fora da luta, não) */
  get alive(): boolean {
    return this.engaged && this.hp > 0 && this.act !== 'under' && this.act !== 'sink' && this.act !== 'defeat';
  }

  get lockable(): boolean {
    return this.alive;
  }

  /**
   * A trava já posta segue nele enquanto a luta vale, mesmo debaixo d'água (o mergulho da fase 3 não
   * a derruba); na derrota, solta. Golpe continua não pegando (`alive`).
   */
  get holdsLock(): boolean {
    return this.engaged && this.hp > 0 && this.act !== 'defeat';
  }

  /** Está no meio de uma ação (golpe, sino, joelhos, mergulho)? */
  get busy(): boolean {
    return this.act !== 'stand' && this.act !== 'meditate';
  }

  /** Quanto o golpe dela vale agora (0: não pega). */
  damageScale(): number {
    if (this.act === 'kneel' || this.act === 'stagger') return cfg.punish;
    if (this.act === 'slam' && actPhase('slam', this.t) === 'recover') return cfg.punish;
    return 1;
  }

  takeHit(hit: Hit): boolean {
    if (!this.alive || hit.damage <= 0) return false;
    const { x, y, z } = this.position;
    // O véu d'água: o golpe bate na água em volta dele e escorre
    if (this.veil) {
      this.emit('veil', hit.x, hit.y, hit.z, 0.6);
      return false;
    }
    // Na virada de fase (levantar, tocar o sino das costas, quebrar o selo) o golpe não pega: senão a
    // fase seguinte acaba antes de a água chegar
    if (this.act === 'rise' || this.act === 'ringBack' || this.act === 'seal') {
      this.shrug();
      return false;
    }
    // Em guarda (e no preparo do contra-ataque, com o cajado ainda atravessado): apara o que vem pela
    // frente; pelas costas, pega
    if ((this.act === 'guard' || (this.act === 'counter' && actPhase('counter', this.t) === 'windup')) && this.fromFront(hit)) {
      this.parried = true;
      this.parryAt = this.t;
      this.telegraph = 1;
      this.emit('parry', hit.x, hit.y, hit.z, 1);
      return false;
    }
    // Sem ataque furtivo, sem recuo, sem desmaio: só a vida (até o limite da fase)
    const scale = this.damageScale();
    const damage = this.invincible ? 0 : hit.damage * scale;
    this.hp = Math.max(this.hpFloor, this.hp - damage);
    this.flash = 1;
    this.emit('hurt', x, y + this.height * 0.6, z, Math.min(1, damage / 4));
    this.countStreak(scale);
    return true;
  }

  /**
   * Os golpes seguidos (fase 1): cada um que pegou a menos de `guard.chain` s do anterior entra na
   * fila; com `guardAfter` na fila, ele para o que estava fazendo (se dá: de pé ou se recuperando de um
   * golpe) e entra em guarda. Nas janelas de castigo (preso depois do salto) não conta: a janela é
   * dela.
   */
  private countStreak(scale: number): void {
    if (this.guardAfter <= 0 || scale !== 1) return;
    this.streak = this.sinceHit <= cfg.guard.chain ? this.streak + 1 : 1;
    this.sinceHit = 0;
    if (this.streak < this.guardAfter || !this.canGuard()) return;
    this.start('guard');
  }

  /** Dá para entrar em guarda agora? De pé, ou na recuperação da varrida ou da estocada. */
  private canGuard(): boolean {
    if (this.act === 'stand') return true;
    return (this.act === 'sweep' || this.act === 'thrust') && actPhase(this.act, this.t) === 'recover';
  }

  /**
   * O golpe vem pela frente (dentro de `guard.front` graus de onde ele olha)? `dirX/dirZ` aponta de
   * quem bateu para ele (o empurrão; a direção da kunai): quem bateu está do lado oposto.
   */
  private fromFront(hit: Hit): boolean {
    const len = Math.hypot(hit.dirX, hit.dirZ);
    if (len < 1e-4) return true;
    const from = Math.atan2(-hit.dirX / len, -hit.dirZ / len);
    return Math.abs(angleDiff(this.facing, from)) <= cfg.guard.front * DEG;
  }

  /** Segundos desde o último golpe aparado nesta ação. */
  private sinceParry(): number {
    return this.parryAt < 0 ? Infinity : Math.max(0, this.t - this.parryAt);
  }

  /** O dardo de sono não faz efeito (e quem atirou vê que não fez). */
  sleep(): boolean {
    this.shrug();
    return false;
  }

  /** O dardo ou o empurrão não fizeram nada: ele só sacode a água (o som e o respingo). */
  shrug(): void {
    if (this.alive) this.emit('shrug', this.position.x, this.position.y + this.height, this.position.z, 0.4);
  }

  // ---------------------------------------------------------------- ações

  /** Começa uma ação (o diretor manda). */
  start(act: AbbotAct, aim?: { x: number; z: number }): void {
    this.act = act;
    this.t = 0;
    this.lastT = 0;
    this.length = actTime(act);
    this.recoil = 0;
    this.moved = 0;
    this.struck = false;
    this.heading = this.facing;
    this.telegraph = 0;
    if (aim) this.aim.set(aim.x, this.position.y, aim.z);
    if (act === 'slam') this.leapFrom.copy(this.position);
    const p = this.position;
    if (act === 'sweep' || act === 'thrust' || act === 'slam' || act === 'counter') this.emit('windup', p.x, p.y + 2, p.z, 1);
    if (act === 'sink') this.emit('sink', p.x, p.y, p.z, 1);
    this.parryAt = -1;
    if (act === 'guard') {
      // A fila zera; o aviso acende de uma vez (o brilho frio): ele vai aparar
      this.streak = 0;
      this.parried = false;
      this.telegraph = 1;
      this.speed = 0;
      this.emit('guard', p.x, p.y + 1.6, p.z, 1);
    }
  }

  /** A ação de agora acabou (o tempo dela passou)? */
  get done(): boolean {
    return this.t >= this.length;
  }

  /**
   * Ela aparou o golpe: cambaleia `parryStagger` s (menos que o jato do Mogu), com um passo de recuo;
   * o golpe dela nele já vale `punish` (`damageScale`). Quem decide o que vem depois é o diretor.
   */
  private parriedByHer(): void {
    this.start('stagger');
    this.length = cfg.parryStagger;
    this.recoil = PARRY_RECOIL;
  }

  /** Vira para (x, z) no giro dele (no máximo `rate` rad/s). */
  faceToward(x: number, z: number, dt: number, rate = cfg.turn): void {
    const want = Math.atan2(x - this.position.x, z - this.position.z);
    this.facing += THREE.MathUtils.clamp(angleDiff(this.facing, want), -rate * dt, rate * dt);
  }

  /**
   * Passo fixo: avança a ação de agora (o preparo vira para ela; o golpe vai reto), o avanço, o
   * salto, a onda e o acerto. `foe`: a Nagi (null fora do jogo). Devolve os golpes que a pegaram.
   */
  fixedUpdate(dt: number, foe: AbbotFoe | null, groundAt: (x: number, z: number) => number): AbbotStrike[] {
    const strikes: AbbotStrike[] = [];
    this.t += dt;
    this.sinceHit += dt;
    const p = this.position;
    const phase = actPhase(this.act, this.t);
    // O aviso: sobe no preparo, some no começo do golpe; em guarda, aceso (o contra-ataque sai dela)
    if (this.act === 'guard') {
      this.telegraph = Math.max(0.6, this.telegraph - dt * 2);
      if (foe) this.faceToward(foe.x, foe.z, dt, cfg.turn * 1.4);
      this.heading = this.facing;
    } else if (phase === 'windup') {
      const w = this.act === 'sweep' ? cfg.sweep.windup : this.act === 'thrust' ? cfg.thrust.windup : this.act === 'counter' ? cfg.guard.counter.windup : cfg.slam.windup;
      this.telegraph = this.act === 'counter' ? Math.max(this.telegraph, 0.6 + 0.4 * smooth(this.t / w)) : smooth(this.t / w);
      if (foe) this.faceToward(foe.x, foe.z, dt, cfg.turn * 1.4);
      this.heading = this.facing;
      // O alvo do salto segue ela até o pulo
      if (this.act === 'slam' && foe) this.aimLeap(foe);
    } else if (phase === 'strike' || phase === 'recover') {
      this.telegraph = Math.max(0, this.telegraph - dt * 4);
      this.facing = this.heading;
    } else this.telegraph = Math.max(0, this.telegraph - dt * 4);
    if (this.lastT < this.strikeStart() && this.t >= this.strikeStart()) this.emit(this.act === 'slam' ? 'leap' : 'swing', p.x, p.y + 1.6, p.z, 1);

    switch (this.act) {
      case 'thrust': {
        const c = cfg.thrust;
        if (phase === 'strike') {
          const want = c.lunge * easeOut((this.t - c.windup) / c.strike);
          this.advance(want - this.moved, foe);
          this.moved = want;
        }
        if (phase === 'strike' && foe) this.check(foe, strikes, c.damage, c.knock, c.lift, (u) => this.thrustShape(u), (this.t - c.windup) / c.strike);
        break;
      }
      case 'sweep': {
        const c = cfg.sweep;
        if (phase === 'strike' && foe) this.check(foe, strikes, c.damage, c.knock, c.lift, (u) => this.sweepShape(u), (this.t - c.windup) / c.strike);
        break;
      }
      case 'counter': {
        const c = cfg.guard.counter;
        if (phase === 'strike' && foe) this.check(foe, strikes, c.damage, c.knock, c.lift, (u) => this.sweepShape(u, c), (this.t - c.windup) / c.strike);
        break;
      }
      case 'slam': {
        const c = cfg.slam;
        if (phase === 'strike') {
          // No ar: uma parábola de onde saiu até o alvo
          const u = clamp01((this.t - c.windup) / c.air);
          p.x = lerp(this.leapFrom.x, this.aim.x, u);
          p.z = lerp(this.leapFrom.z, this.aim.z, u);
          p.y = lerp(this.leapFrom.y, groundAt(p.x, p.z), u) + 4 * 1.6 * u * (1 - u);
        } else if (phase === 'recover' && this.lastT < c.windup + c.air) {
          // Caiu: o cajado e o sino batem no chão; quem estiver perto leva, e sai a onda
          if (foe) this.standOff(foe);
          p.y = groundAt(p.x, p.z);
          this.emit('land', p.x, p.y, p.z, 1);
          this.wave = { x: p.x, y: p.y, z: p.z, radius: c.impact * 0.6, struck: false };
          if (foe && Math.hypot(foe.x - p.x, foe.z - p.z) < c.impact + foe.radius && foe.y - p.y < 1.4) {
            const strike = this.land(foe, c.damage, c.knock, c.lift, 'slam', p.x, p.z);
            if (strike) {
              strikes.push(strike);
              if (this.wave) this.wave.struck = true;
            }
          }
        }
        break;
      }
      case 'emerge': {
        // Emerge onde mirou: quem estiver a até `radius` leva (uma vez), no começo da subida
        const c = cfg.dive;
        if (this.lastT === 0) {
          p.x = this.aim.x;
          p.z = this.aim.z;
          if (foe) this.standOff(foe);
          this.emit('emerge', p.x, p.y, p.z, 1);
        }
        if (!this.struck && this.t < c.emerge * 0.6 && foe && Math.hypot(foe.x - p.x, foe.z - p.z) < c.radius + foe.radius && foe.y - p.y < 3.2) {
          const strike = this.land(foe, c.damage, c.knock, c.lift, 'emerge', p.x, p.z);
          if (strike) {
            strikes.push(strike);
            this.struck = true;
          }
        }
        break;
      }
      case 'stagger': {
        // O passo de recuo do aparo: para trás de onde ele olhava, desacelerando
        if (this.recoil > 0) {
          const want = this.recoil * easeOut(this.t / RECOIL_TIME);
          this.advance(-(want - this.moved), foe);
          this.moved = want;
        }
        break;
      }
      case 'ringBack':
        if (this.lastT < cfg.ring.strikeAt && this.t >= cfg.ring.strikeAt) this.emit('bell', p.x, p.y + 1.7, p.z, 1);
        break;
      case 'seal':
        if (this.lastT < cfg.seal.strikeAt && this.t >= cfg.seal.strikeAt) this.emit('seal', p.x + Math.sin(this.facing) * 1.2, p.y, p.z + Math.cos(this.facing) * 1.2, 1);
        break;
      case 'defeat':
        if (this.lastT < cfg.defeat.crack && this.t >= cfg.defeat.crack) this.emit('crack', p.x, p.y + 1.5, p.z, 1);
        this.fade = smooth((this.t - cfg.defeat.crack) / (cfg.defeat.fade - cfg.defeat.crack));
        if (this.lastT < cfg.defeat.fade && this.t >= cfg.defeat.fade) this.emit('gone', p.x, p.y + 1.2, p.z, 1);
        break;
    }
    this.flyWave(dt, foe, strikes);
    this.lastT = this.t;
    this.flash = Math.max(0, this.flash - dt * 5);
    return strikes;
  }

  /** O que aconteceu desde a última vez (para o som e o efeito). */
  takeEvents(): AbbotEvent[] {
    return this.events.splice(0);
  }

  /** Volta ao começo da luta: vida cheia, ajoelhado em (x, z), olhando para `facing`. */
  reset(x: number, y: number, z: number, facing: number): void {
    this.hp = this.maxHp;
    this.hpFloor = 0;
    this.engaged = false;
    this.veil = false;
    this.telegraph = 0;
    this.flash = 0;
    this.fade = 0;
    this.wave = null;
    this.speed = 0;
    this.guardAfter = 0;
    this.streak = 0;
    this.sinceHit = Infinity;
    this.parried = false;
    this.sweepLevel = -Infinity;
    this.position.set(x, y, z);
    this.facing = facing;
    this.start('meditate');
    this.kneelAmount = 1;
    this.events.length = 0;
  }

  /** Põe o colisor onde ele está (sólido só de pé, fora d'água, e enquanto existe). */
  syncCollider(): void {
    const c = this.collider;
    if (!c) return;
    const solid = this.act !== 'under' && this.act !== 'sink' && this.fade < 0.5 && this.object.visible;
    if (c.isEnabled() !== solid) c.setEnabled(solid);
    const half = (cfg.height - 2 * cfg.radius) / 2;
    const p = this.position;
    c.setTranslation({ x: p.x, y: p.y + LIFT + cfg.radius + half, z: p.z });
  }

  dispose(): void {
    if (this.collider && this.physics) {
      sightIgnored.delete(this.collider.handle);
      this.physics.world.removeCollider(this.collider, false);
    }
    for (const m of this.materials ?? []) m.dispose();
  }

  // ---------------------------------------------------------------- golpes

  /** Quando o golpe solta (s desde o começo da ação); Infinity para quem não tem golpe. */
  private strikeStart(): number {
    if (this.act === 'sweep') return cfg.sweep.windup;
    if (this.act === 'thrust') return cfg.thrust.windup;
    if (this.act === 'slam') return cfg.slam.windup;
    if (this.act === 'counter') return cfg.guard.counter.windup;
    return Infinity;
  }

  /** O salto mira onde ela está, sem passar de `leap` m nem cair em cima dela (para a `gap` dela, como o avanço). */
  private aimLeap(foe: AbbotFoe): void {
    const p = this.position;
    let dx = foe.x - p.x;
    let dz = foe.z - p.z;
    const d = Math.hypot(dx, dz);
    const reach = Math.min(cfg.slam.leap, Math.max(0, d - (cfg.radius + foe.radius + 0.05)));
    if (d > reach && d > 1e-4) {
      dx *= reach / d;
      dz *= reach / d;
    }
    this.aim.set(p.x + dx, p.y, p.z + dz);
  }

  /** Sai de dentro dela (emergiu ou caiu em cima de quem rolou): as cápsulas não se sobrepõem. O golpe não muda. */
  private standOff(foe: AbbotFoe): void {
    const p = this.position;
    const gap = cfg.radius + foe.radius + 0.05;
    let dx = p.x - foe.x;
    let dz = p.z - foe.z;
    let d = Math.hypot(dx, dz);
    if (d >= gap) return;
    if (d < 1e-4) {
      // Bem em cima: recua para as costas dele
      dx = -Math.sin(this.facing);
      dz = -Math.cos(this.facing);
      d = 1;
    }
    p.x = foe.x + (dx / d) * gap;
    p.z = foe.z + (dz / d) * gap;
  }

  /** Anda `delta` m para a frente do golpe, sem passar por cima dela. */
  private advance(delta: number, foe: AbbotFoe | null): void {
    const p = this.position;
    const x = p.x + Math.sin(this.heading) * delta;
    const z = p.z + Math.cos(this.heading) * delta;
    if (foe) {
      const gap = cfg.radius + foe.radius + 0.05;
      if (Math.hypot(foe.x - x, foe.z - z) < gap && Math.hypot(foe.x - x, foe.z - z) < Math.hypot(foe.x - p.x, foe.z - p.z)) return;
    }
    p.x = x;
    p.z = z;
  }

  /**
   * Três amostras entre o passo anterior e este: o golpe rápido não pula por cima dela. Testa o toque
   * mesmo com ela rolando (a esquiva perfeita é um golpe que teria pegado); a defesa dela decide.
   */
  private check(
    foe: AbbotFoe,
    strikes: AbbotStrike[],
    damage: number,
    knock: number,
    lift: number,
    shape: (u: number) => [number, number, number, number, number, number, number] | null,
    u: number,
  ): void {
    if (this.struck) return;
    const w = this.act === 'sweep' ? cfg.sweep : this.act === 'counter' ? cfg.guard.counter : cfg.thrust;
    const before = (this.lastT - w.windup) / w.strike;
    const r = foe.radius;
    const bottom = foe.y + r;
    const top = Math.max(bottom, foe.y + foe.height - r);
    for (let k = 1; k <= 3; k++) {
      const s = shape(lerp(Math.max(0, before), u, k / 3));
      if (!s) continue;
      const [ax, ay, az, bx, by, bz, radius] = s;
      const reach = r + radius;
      if (segmentDistanceSq(ax, ay, az, bx, by, bz, foe.x, bottom, foe.z, foe.x, top, foe.z) > reach * reach) continue;
      // Nos iframes sem ser a esquiva perfeita, não pega (ainda: o rolamento pode acabar no meio do golpe)
      const strike = this.land(foe, damage, knock, lift, this.act, this.position.x, this.position.z);
      if (!strike) return;
      strikes.push(strike);
      this.struck = true;
      return;
    }
  }

  /** A varrida em `u` (0 a 1): o cajado passa à meia altura, da direita para a esquerda dele (`c`: a varrida ou o contra-ataque). */
  sweepShape(u: number, c: SweepShape = cfg.sweep): [number, number, number, number, number, number, number] {
    const p = this.position;
    const a = this.heading + lerp(c.arc[0], c.arc[1], smooth(u)) * DEG;
    const sx = Math.sin(a);
    const sz = Math.cos(a);
    // Na água funda (fase 3), rente à superfície em vez da meia altura (só a varrida, não o contra-ataque)
    const y = c === cfg.sweep ? Math.max(p.y + c.height, this.sweepLevel) : p.y + c.height;
    return [p.x + sx * c.inner, y, p.z + sz * c.inner, p.x + sx * c.reach, y, p.z + sz * c.reach, c.radius];
  }

  /** A estocada em `u`: a ponta sai do punho e vai até o alcance, na altura do peito dela. */
  thrustShape(u: number): [number, number, number, number, number, number, number] | null {
    const c = cfg.thrust;
    if (u < 0.1) return null;
    const p = this.position;
    const fx = Math.sin(this.heading);
    const fz = Math.cos(this.heading);
    const reach = lerp(0.8, c.reach, easeOut((u - 0.1) / 0.6));
    return [p.x + fx * 0.5, p.y + c.height, p.z + fz * 0.5, p.x + fx * reach, p.y + c.height - 0.2, p.z + fz * reach, c.radius];
  }

  /** A onda em anel: cresce até `waveReach`; pega quem estiver na faixa e no chão (rolando, só a esquiva perfeita conta). */
  private flyWave(dt: number, foe: AbbotFoe | null, strikes: AbbotStrike[]): void {
    const w = this.wave;
    if (!w) return;
    const c = cfg.slam;
    w.radius += c.waveSpeed * dt;
    if (w.radius > c.waveReach) {
      this.wave = null;
      return;
    }
    if (w.struck || !foe) return;
    const d = Math.hypot(foe.x - w.x, foe.z - w.z);
    if (Math.abs(d - w.radius) > c.waveWidth / 2 + foe.radius) return;
    // Baixa: pulando por cima, passa
    if (foe.y - w.y > c.waveHeight) return;
    const strike = this.land(foe, c.waveDamage, c.waveKnock, c.waveLift, 'slam', w.x, w.z);
    if (!strike) return;
    strikes.push(strike);
    w.struck = true;
  }

  /**
   * Um golpe tocou a Nagi (vindo de `fromX, fromZ`): a defesa dela decide o que acontece
   * (combat/defense.ts; a varrida, a estocada e o contra-ataque se aparam e bloqueiam, o salto, a
   * onda e o emergir são área). Null: rolando nos iframes sem ser a esquiva perfeita, não pegou.
   * Aparado, ele cambaleia. O golpe sai com o dano e o empurrão de sempre: o main escala.
   */
  private land(foe: AbbotFoe, damage: number, knock: number, lift: number, attack: AbbotAct, fromX: number, fromZ: number): AbbotStrike | null {
    const outcome = resolveDefense(foe.defense ?? NO_DEFENSE, abbotGuardRules(attack), foe.dodging, fromX - foe.x, fromZ - foe.z);
    if (!outcome) return null;
    const strike = this.strikeOn(foe, damage, knock, lift, attack, fromX, fromZ, outcome);
    if (outcome === 'parried') this.parriedByHer();
    return strike;
  }

  /** O golpe na Nagi; só o que pegou de verdade (`hit`) solta o som da pancada (o resto é do main). */
  private strikeOn(foe: AbbotFoe, damage: number, knock: number, lift: number, attack: AbbotAct, fromX: number, fromZ: number, outcome: DefenseOutcome): AbbotStrike {
    let dx = foe.x - fromX;
    let dz = foe.z - fromZ;
    const len = Math.hypot(dx, dz);
    if (len > 1e-4) {
      dx /= len;
      dz /= len;
    } else {
      dx = Math.sin(this.heading);
      dz = Math.cos(this.heading);
    }
    const y = foe.y + foe.height * 0.5;
    if (outcome === 'hit') this.emit('hit', foe.x, y, foe.z, damage / 3);
    return { damage, dirX: dx, dirZ: dz, knock, lift, attack, outcome, x: foe.x, y, z: foe.z };
  }

  private emit(kind: AbbotEvent['kind'], x: number, y: number, z: number, strength: number): void {
    this.events.push({ kind, x, y, z, strength });
  }

  // ---------------------------------------------------------------- pose

  /**
   * A cada quadro: a passada pesada, a curvatura, o cajado na mão e a pose da ação por cima
   * (convenções de characters/biped-pose.ts). `sink`: quanto (m) ele está abaixo do chão (o mergulho).
   */
  update(dt: number, time: number): void {
    const { pose, figure } = this;
    const b = figure.bones;
    const act = this.act;
    const t = this.t;
    const kneeling = act === 'meditate' || act === 'kneel' || act === 'defeat' ? 1 : act === 'rise' ? 1 - smooth(t / cfg.rise) : 0;
    this.kneelAmount += (kneeling - this.kneelAmount) * (1 - Math.exp(-dt * (act === 'rise' ? 30 : 5)));
    const guarding = act === 'stand' && this.engaged ? 1 : 0;
    this.guardAmount += (guarding - this.guardAmount) * (1 - Math.exp(-dt * 4));
    const moving = act === 'stand' ? this.speed : 0;
    pose.time = time;
    pose.move += (Math.min(1, moving / ABADE.speed) - pose.move) * (1 - Math.exp(-dt * 6));
    pose.phase = (pose.phase + (moving * dt * TAU) / ABADE.style.stride) % TAU;
    pose.headYaw = 0;
    pose.headPitch = 0;
    pose.swim = 0;
    poseBiped(figure, ABADE.style, pose);

    // x: no eixo do próprio osso (dobrar); z: de lado, nos eixos do pai; y: girar no próprio eixo
    const add = (name: string, x: number, z = 0, y = 0): void => {
      const bone = b[name];
      if (!bone || (x === 0 && z === 0 && y === 0)) return;
      if (y !== 0) bone.quaternion.premultiply(q.setFromAxisAngle(Y, y * DEG));
      if (x !== 0) bone.quaternion.multiply(q.setFromAxisAngle(X, x * DEG));
      if (z !== 0) bone.quaternion.premultiply(q.setFromAxisAngle(Z, z * DEG));
    };
    const leg = (side: 'L' | 'R', thigh: number, shin: number, foot = -(thigh + shin)): void => {
      add(`thigh_${side}`, thigh);
      add(`shin_${side}`, shin);
      add(`foot_${side}`, foot);
    };
    const L = legLength(figure);
    const drop = (amount: number): void => {
      b.hips.position.y -= L * amount;
    };
    // O tronco curvado do afogado, a cabeça erguida para olhar à frente; respira devagar, com um tremor
    const shiver = noise.noise2(time * 0.7, 3.3) * 2;
    add('spine', 15 + shiver);
    add('chest', 9);
    add('neck', -11);
    add('head', -8 + shiver * 0.5);
    // O cajado na mão direita, o braço esquerdo largado à frente
    add('upperArm_R', -12);
    add('forearm_R', -34);
    add('upperArm_L', -8);
    add('forearm_L', -10);
    let staff = dir.set(0.05, 1, 0.12);
    let staffWeight = 1;

    // Em guarda: joelhos meio dobrados, o cajado inclinado para ela
    const g = this.guardAmount * (1 - this.kneelAmount);
    if (g > 0.01) {
      leg('L', -14 * g, 28 * g);
      leg('R', -14 * g, 28 * g);
      drop(0.05 * g);
      add('upperArm_R', -18 * g);
      add('upperArm_L', -22 * g, 10 * g);
      add('forearm_L', -30 * g);
      staff = staff.lerp(new THREE.Vector3(-0.15, 0.75, 0.65), g);
    }

    // Ajoelhado (as duas pernas, sentado nos calcanhares), cabeça baixa, o cajado fincado ao lado
    const k = this.kneelAmount;
    if (k > 0.01) {
      leg('L', -82 * k, 138 * k, -56 * k);
      leg('R', -82 * k, 138 * k, -56 * k);
      drop(0.56 * k);
      add('spine', 10 * k);
      add('head', (act === 'meditate' ? 22 : 12) * k);
      add('upperArm_L', -18 * k);
      add('forearm_L', -40 * k);
    }

    const p = actPhase(act, t);
    switch (act) {
      case 'guard': {
        // O cajado atravessado à frente do peito, as duas mãos nele, os joelhos dobrados: a guarda
        // que se lê de longe (e o brilho frio do aviso por cima); cada golpe aparado dá um tranco
        const e = smooth(t / 0.12);
        const jolt = this.parried ? Math.exp(-this.sinceParry() * 9) : 0;
        leg('L', -26 * e, 48 * e);
        leg('R', -18 * e, 40 * e);
        drop(0.1 * e);
        add('spine', -6 * e - 8 * jolt);
        add('upperArm_R', -70 * e, -18 * e);
        add('forearm_R', -50 * e + 12 * jolt);
        add('upperArm_L', -72 * e, 22 * e);
        add('forearm_L', -56 * e + 12 * jolt);
        staff = staff.lerp(new THREE.Vector3(1, 0.22, 0.32).normalize(), e);
        break;
      }
      case 'sweep':
      case 'counter': {
        // Puxa o cajado para a direita, baixo; depois passa à meia altura até a esquerda (o
        // contra-ataque sai da guarda, mais curto)
        const c = act === 'counter' ? cfg.guard.counter : cfg.sweep;
        const wind = p === 'windup' ? smooth(t / c.windup) : 0;
        const u = p === 'strike' ? smooth((t - c.windup) / c.strike) : p === 'recover' ? 1 : 0;
        const rest = p === 'recover' ? 1 - smooth((t - c.windup - c.strike) / c.recover) : 1;
        const e = (p === 'windup' ? wind : 1) * rest;
        const a = p === 'windup' ? c.arc[0] * wind : lerp(c.arc[0], c.arc[1], u);
        leg('L', -24 * e, 44 * e);
        leg('R', -16 * e, 36 * e);
        drop(0.1 * e);
        add('chest', 0, 0, a * 0.35 * e);
        add('spine', 0, 0, a * 0.2 * e);
        add('upperArm_R', -62 * e, -30 * e);
        add('forearm_R', 20 * e);
        add('upperArm_L', -50 * e, 18 * e);
        // Na água funda o cajado sobe inclinado: a ponta varre a superfície (onde o golpe pega)
        const rise = act === 'sweep' ? Math.max(0, this.sweepLevel - this.position.y - c.height) : 0;
        const tilt = -0.12 + Math.min(0.5, rise / (c.reach - c.inner));
        staff = staff.lerp(new THREE.Vector3(Math.sin(a * DEG), tilt, Math.cos(a * DEG)).normalize(), e);
        break;
      }
      case 'thrust': {
        // Recolhe o cajado para trás com o corpo virado; depois avança a perna e estica o braço
        const c = cfg.thrust;
        const wind = p === 'windup' ? smooth(t / c.windup) : 0;
        const out = p === 'strike' ? easeOut((t - c.windup) / c.strike) : p === 'recover' ? 1 - smooth((t - c.windup - c.strike) / c.recover) : 0;
        const e = Math.max(wind, out);
        leg('L', -10 * wind - 34 * out, 22 * wind + 32 * out);
        leg('R', -10 * wind + 26 * out, 22 * wind + 12 * out);
        drop(0.05 * e);
        add('chest', 0, 0, -30 * wind + 10 * out);
        add('spine', 14 * out);
        add('upperArm_R', 30 * wind - 78 * out);
        add('forearm_R', -60 * wind + 30 * out);
        add('upperArm_L', -40 * e, 12 * e);
        staff = staff.lerp(new THREE.Vector3(0, -0.06, 1).normalize(), e);
        break;
      }
      case 'slam': {
        // Agacha erguendo o cajado sobre a cabeça; no ar, encolhe; caído, o cajado fincado à frente
        const c = cfg.slam;
        const wind = p === 'windup' ? smooth(t / c.windup) : 0;
        const air = p === 'strike' ? 1 : 0;
        const u = p === 'strike' ? (t - c.windup) / c.air : 0;
        const stuck = p === 'recover' ? 1 - smooth((t - c.windup - c.air - c.recover * 0.6) / (c.recover * 0.4)) : 0;
        const crouch = wind + stuck * 0.9;
        leg('L', -40 * crouch - 50 * air, 70 * crouch + 80 * air);
        leg('R', -30 * crouch - 30 * air, 64 * crouch + 90 * air);
        drop(0.18 * crouch);
        const up = Math.max(wind, air * (1 - smooth((u - 0.7) / 0.3)));
        add('upperArm_R', -150 * up - 55 * stuck, -10 * up);
        add('forearm_R', -20 * up);
        add('upperArm_L', -140 * up - 50 * stuck, 10 * up);
        add('forearm_L', -30 * up);
        add('spine', -10 * up + 30 * stuck);
        staff = staff.lerp(new THREE.Vector3(0, 0.6, -0.8).normalize(), up).lerp(new THREE.Vector3(0, -0.85, 0.5).normalize(), stuck);
        break;
      }
      case 'ringBack': {
        // O cajado sobe por cima do ombro e bate no sino das costas; o corpo arqueia para trás
        const c = cfg.ring;
        const up = smooth(t / (c.strikeAt * 0.8)) * (1 - smooth((t - c.strikeAt - 0.5) / (c.time - c.strikeAt - 0.5)));
        const jolt = Math.exp(-Math.max(0, t - c.strikeAt) * 6) * (t >= c.strikeAt ? 1 : 0);
        add('spine', -14 * up - 6 * jolt);
        add('chest', -8 * up);
        add('head', -14 * up);
        add('upperArm_R', -160 * up, -20 * up);
        add('forearm_R', -70 * up + 20 * jolt);
        add('upperArm_L', -30 * up, 25 * up);
        staff = staff.lerp(new THREE.Vector3(-0.1, 0.55, -0.83).normalize(), up);
        break;
      }
      case 'seal': {
        // Ergue o cajado com as duas mãos e crava no selo, à frente
        const c = cfg.seal;
        const up = smooth(t / (c.strikeAt * 0.75)) * (t < c.strikeAt ? 1 : 0);
        const down = t >= c.strikeAt ? 1 - smooth((t - c.strikeAt - 0.4) / (c.time - c.strikeAt - 0.4)) : 0;
        add('upperArm_R', -165 * up - 60 * down);
        add('upperArm_L', -155 * up - 55 * down);
        add('spine', -12 * up + 32 * down);
        leg('L', -30 * down, 50 * down);
        leg('R', -20 * down, 40 * down);
        drop(0.12 * down);
        staff = staff.lerp(new THREE.Vector3(0, 0.7, -0.7).normalize(), up).lerp(new THREE.Vector3(0, -0.9, 0.42).normalize(), down);
        break;
      }
      case 'sink':
      case 'under': {
        // Os braços sobem e ele afunda de pé
        const up = act === 'under' ? 1 : smooth(t / (cfg.dive.sink * 0.6));
        add('upperArm_R', -165 * up, -12 * up);
        add('upperArm_L', -165 * up, 12 * up);
        add('head', -20 * up);
        staffWeight = 1;
        staff = staff.lerp(new THREE.Vector3(0, 1, 0), up);
        break;
      }
      case 'emerge':
      case 'exposed': {
        // Sai da água de braços abertos; exposto, ofega curvado
        const open = act === 'emerge' ? 1 : 1 - smooth(t / 0.6);
        const pant = act === 'exposed' ? smooth(t / 0.6) : 0;
        const heave = Math.sin(time * 5) * pant;
        add('upperArm_R', -140 * open, -35 * open);
        add('upperArm_L', -140 * open, 35 * open);
        add('spine', 18 * pant + 3 * heave);
        add('chest', 8 * pant);
        add('head', -14 * open);
        leg('L', -16 * pant, 30 * pant);
        leg('R', -16 * pant, 30 * pant);
        drop(0.05 * pant);
        break;
      }
      case 'stagger': {
        // Cambaleia para trás, os braços abertos, a cabeça jogada (no tempo do cambaleio: jato ou aparo)
        const s = Math.sin(Math.min(1, t / this.length) * Math.PI);
        const wob = noise.noise2(time * 3, 9.1) * 16 * s;
        add('spine', -18 * s, wob * 0.4);
        add('chest', -10 * s);
        add('head', -16 * s, wob * 0.5);
        add('upperArm_L', -50 * s, 50 * s);
        add('upperArm_R', -30 * s, -40 * s);
        leg('L', -30 * s, 40 * s);
        leg('R', 20 * s, 20 * s);
        staff = staff.lerp(new THREE.Vector3(-0.6, 0.6, -0.4).normalize(), s);
        break;
      }
      case 'kneel':
      case 'defeat': {
        // De joelhos, ofegando; vencido, larga o cajado de lado e desaba para a frente
        const slump = act === 'defeat' ? smooth(t / cfg.defeat.kneel) : 0;
        add('spine', 14 * k + 22 * slump + Math.sin(time * 4) * 2 * k);
        add('head', 18 * slump);
        add('upperArm_R', 20 * slump, -10 * slump);
        add('forearm_R', 30 * slump);
        staff = staff.lerp(new THREE.Vector3(-0.85, 0.35, 0.4).normalize(), slump);
        break;
      }
    }
    this.aimStaff(staff, staffWeight);

    // O corpo: posição, giro e o mergulho (afunda e emerge de pé)
    this.object.position.copy(this.position);
    this.turn.rotation.y = this.facing;
    const c = cfg.dive;
    const under = act === 'sink' ? smooth(t / c.sink) : act === 'under' ? 1 : act === 'emerge' ? 1 - easeOut(t / c.emerge) : 0;
    this.figure.object.position.y = -c.depth * under;
    this.object.visible = act !== 'under' && this.fade < 1;
    this.glow();
  }

  /**
   * Aponta o cajado (o osso `staff`, em pé na mão no descanso) para `to`, nos eixos da raiz da
   * figura (frente = +z), misturando com o descanso por `amount`.
   */
  private aimStaff(to: THREE.Vector3, amount: number): void {
    const staff = this.figure.bones.staff;
    if (!staff) return;
    qRel.identity();
    for (let node = staff.parent; node && node !== this.figure.object; node = node.parent) qRel.premultiply(node.quaternion);
    qWant.setFromUnitVectors(Y, to.clone().normalize());
    qWant.premultiply(qRel.invert());
    staff.quaternion.identity().slerp(qWant, clamp01(amount));
  }

  /** O aviso (um brilho frio) e o clarão do acerto; desfazendo-se, o corpo some em transparência. */
  private glow(): void {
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
    const f = this.flash * this.flash * 0.55;
    const w = this.telegraph * 0.22;
    const fade = this.fade;
    for (const m of this.materials) {
      const e = (m as THREE.MeshLambertMaterial).emissive;
      // O ciano do rio só aparece na derrota (a luz que o leva)
      if (e) e.setRGB(f + w + 0.05 * fade, f * 0.92 + w * 0.35 + 0.55 * fade, f * 0.8 + w * 0.3 + 0.55 * fade);
      const transparent = fade > 0.01;
      if (m.transparent !== transparent) {
        m.transparent = transparent;
        m.needsUpdate = true;
      }
      m.opacity = 1 - fade;
    }
  }
}
