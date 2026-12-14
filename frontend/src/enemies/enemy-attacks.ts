import * as THREE from 'three';
import { legLength } from '../characters/biped-pose';
import type { Figure } from '../characters/figure';
import { ENEMY_GUARD_RULES, NO_DEFENSE, resolveDefense, type DefenseOutcome } from '../combat/defense';
import { enemyAttackConfig as cfg } from '../data/config';
import type { EnemyStrike, NagiStealth } from './enemy-ai';
import type { EnemyKind, EnemyKindId } from './enemy-kinds';
import { tacticsOf } from './enemy-tactics';

/** O corpo de quem ataca. */
export interface AttackBody {
  readonly kind: EnemyKind;
  readonly position: THREE.Vector3;
  facing: number;
  /** O raio do corpo (m): o avanço para antes de encostar nela. Sem ele, 0,35. */
  readonly radius?: number;
  /**
   * O caminho de (x0, z0) até (x1, z1) está livre (sem parede, sem barranco)? Sem isto, o avanço
   * só respeita a Nagi; com isto, para na parede em vez de atravessar.
   */
  clear?(x0: number, z0: number, x1: number, z1: number): boolean;
}

export type AttackId = 'thrust' | 'sweep' | 'lunge' | 'ladle' | 'tail' | 'strike';
/** preparo (o aviso) · golpe (a janela que machuca) · recuperação (a janela para bater nele) */
export type AttackPhase = 'windup' | 'strike' | 'recover';

/** O que um ataque fez, para o som e o efeito (main.ts). */
export interface AttackEvent {
  /** windup: começou o preparo · swing: soltou o golpe · hit: pegou a Nagi · splash: a água caiu sem pegar */
  readonly kind: 'windup' | 'swing' | 'hit' | 'splash';
  readonly attack: AttackId;
  readonly enemy: EnemyKindId;
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** Água jogada pelo funayūrei: o main.ts a desenha com os WaterJets (`jets.fire(from, to, ...)`). */
export interface WaterShot {
  readonly from: THREE.Vector3;
  readonly to: THREE.Vector3;
  /** Quanto tempo (s) a água leva até `to` (o mesmo JET_FLIGHT dos WaterJets). */
  readonly flight: number;
}

/** Um trecho do ataque. */
interface Step {
  phase: AttackPhase;
  /** Qual parte (pose e acerto): 'thrust', 'cut', 'hop', 'throw'... */
  tag: string;
  time: number;
  /** Quanto o corpo anda para a frente no trecho (m; negativo = para trás). */
  move: number;
  /** Machuca neste trecho? */
  hits: boolean;
}

/** O que machuca, num instante: uma cápsula (segmento com raio; um ponto é uma esfera). */
interface Shape {
  ax: number;
  ay: number;
  az: number;
  bx: number;
  by: number;
  bz: number;
  radius: number;
  /** Golpe baixo: passa por baixo dela se os pés estiverem a mais disto (m) acima do chão dele. */
  clear: number;
}

/** A água no ar. */
interface Ball {
  from: THREE.Vector3;
  to: THREE.Vector3;
  t: number;
  flight: number;
}

const DEG = Math.PI / 180;
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const UP = new THREE.Vector3(0, 1, 0);
const IDENTITY = new THREE.Quaternion();
const q = new THREE.Quaternion();
const qRel = new THREE.Quaternion();
const qWant = new THREE.Quaternion();
const dir = new THREE.Vector3();

/** Os ataques de cada tipo (a ordem é a de Tactics.attacks). */
const ATTACKS: Record<AttackId, EnemyKindId> = {
  thrust: 'kurozumi-soldier',
  sweep: 'kurozumi-soldier',
  lunge: 'kawauso',
  ladle: 'funayurei',
  tail: 'nure-onna',
  strike: 'nure-onna',
};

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

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/** A menor distância ao quadrado entre os segmentos p1–q1 e p2–q2 (Ericson, Real-Time Collision Detection). */
export function segmentDistanceSq(
  p1x: number, p1y: number, p1z: number, q1x: number, q1y: number, q1z: number,
  p2x: number, p2y: number, p2z: number, q2x: number, q2y: number, q2z: number,
): number {
  const d1x = q1x - p1x, d1y = q1y - p1y, d1z = q1z - p1z;
  const d2x = q2x - p2x, d2y = q2y - p2y, d2z = q2z - p2z;
  const rx = p1x - p2x, ry = p1y - p2y, rz = p1z - p2z;
  const a = d1x * d1x + d1y * d1y + d1z * d1z;
  const e = d2x * d2x + d2y * d2y + d2z * d2z;
  const f = d2x * rx + d2y * ry + d2z * rz;
  const EPS = 1e-9;
  let s = 0;
  let t = 0;
  if (a <= EPS && e <= EPS) return rx * rx + ry * ry + rz * rz;
  if (a <= EPS) t = clamp01(f / e);
  else {
    const c = d1x * rx + d1y * ry + d1z * rz;
    if (e <= EPS) s = clamp01(-c / a);
    else {
      const b = d1x * d2x + d1y * d2y + d1z * d2z;
      const denom = a * e - b * b;
      s = denom > EPS ? clamp01((b * f - c * e) / denom) : 0;
      t = (b * s + f) / e;
      if (t < 0) {
        t = 0;
        s = clamp01(-c / a);
      } else if (t > 1) {
        t = 1;
        s = clamp01((b - c) / a);
      }
    }
  }
  const dx = p1x + d1x * s - (p2x + d2x * t);
  const dy = p1y + d1y * s - (p2y + d2y * t);
  const dz = p1z + d1z * s - (p2z + d2z * t);
  return dx * dx + dy * dy + dz * dz;
}

/** A cápsula (segmento com raio) encosta na cápsula da Nagi? */
function touches(s: Shape, nagi: NagiStealth): boolean {
  const r = nagi.radius;
  const bottom = nagi.y + r;
  const top = Math.max(bottom, nagi.y + nagi.height - r);
  const reach = r + s.radius;
  return segmentDistanceSq(s.ax, s.ay, s.az, s.bx, s.by, s.bz, nagi.x, bottom, nagi.z, nagi.x, top, nagi.z) <= reach * reach;
}

/**
 * Os ataques de um inimigo (docs/design/mechanics.md, "A IA dos inimigos"): preparo com aviso
 * (a pose, o brilho de `telegraph` e o som), o golpe e a recuperação; o acerto na Nagi vira
 * `EnemyStrike`, no máximo um por ataque. No preparo ele vira para ela; depois o golpe vai reto,
 * e sair de lado (ou rolar) escapa.
 *
 * A defesa dela (combat/defense.ts) decide o que o toque vira: `hit` de sempre, `blocked`, `parried`
 * ou `perfect-dodge`. Só o `hit` solta o evento de acerto; os outros saem só na lista, e o som é do
 * main.ts. Aparado, o ataque para na hora (`parried` fica true até `takeParried`): quem cambaleia é
 * o Enemy.
 */
export class EnemyAttacks {
  /** O ataque em curso (id), ou null. */
  current: AttackId | null = null;
  /** O aviso do preparo, de 0 a 1 (o brilho vermelho). */
  telegraph = 0;

  private steps: Step[] = [];
  private index = 0;
  /** Segundos dentro do trecho de agora, e até onde (0 a 1) o acerto já foi conferido nele. */
  private stepTime = 0;
  private lastU = 0;
  /** Metros que o trecho de agora já andou. */
  private moved = 0;
  /** Para onde o golpe vai (rad): o giro do fim do preparo. */
  private heading = 0;
  /** Já pegou a Nagi neste ataque. */
  private struck = false;
  /** O tempo (s) da recuperação inteira. */
  private recoverTotal = 0;
  private double = false;
  private readonly balls: Ball[] = [];
  private readonly shots: WaterShot[] = [];
  private readonly events: AttackEvent[] = [];
  /** O último golpe foi aparado (o ataque parou): o Enemy lê com `takeParried` e cambaleia. */
  private parriedNow = false;
  /** Ossos que só os ataques giram ou movem (a lança, a base da cauda): voltam ao descanso no fim. */
  private touched = { weapon: false, tail: false };

  /** `random`: o sorteio (a segunda facada do kawauso, a escolha do ataque); os testes fixam. */
  constructor(
    readonly kind: EnemyKind,
    private readonly random: () => number = Math.random,
  ) {}

  get busy(): boolean {
    return this.current !== null;
  }

  /** Em que parte do ataque está (null sem ataque). */
  get phase(): AttackPhase | null {
    return this.current ? this.steps[this.index].phase : null;
  }

  /** A água do funayūrei ainda no ar (o golpe já acabou, mas pode pegar). */
  get airborne(): number {
    return this.balls.length;
  }

  /** De que distância (m, centro a centro, no plano) começar este ataque faz sentido. */
  static range(id: AttackId): [number, number] {
    return cfg[id].range;
  }

  /**
   * Qual ataque usar contra ela agora (o cérebro pede a vez e chama `start` com ele), ou null se
   * nenhum alcança. Perto, o soldado varre mais; a nure-onna chicoteia perto e dá o bote mais longe.
   * Com ela no ar, os golpes baixos ficam raros.
   */
  choose(body: AttackBody, nagi: NagiStealth): AttackId | null {
    const d = Math.hypot(nagi.x - body.position.x, nagi.z - body.position.z);
    const options = (tacticsOf(this.kind.id).attacks as readonly AttackId[]).filter((id) => {
      const [min, max] = cfg[id].range;
      return d >= min && d <= max;
    });
    if (options.length <= 1) return options[0] ?? null;
    const weight = (id: AttackId): number => {
      const low = id === 'sweep' || id === 'tail' ? (nagi.grounded ? 1 : 0.25) : 1;
      if (id === 'sweep') return (d < 1.8 ? 1 : 0.45) * low;
      if (id === 'tail') return (d < 2 ? 1.2 : 0.7) * low;
      if (id === 'strike') return d > 2 ? 1.1 : 0.6;
      return 1;
    };
    const total = options.reduce((sum, id) => sum + weight(id), 0);
    let pick = this.random() * total;
    for (const id of options) if ((pick -= weight(id)) <= 0) return id;
    return options[options.length - 1];
  }

  /** Começa um ataque (`id` de Tactics.attacks). Devolve se começou. */
  start(id: string, body: AttackBody): boolean {
    if (this.current || !(id in ATTACKS) || ATTACKS[id as AttackId] !== this.kind.id) return false;
    const attack = id as AttackId;
    const c = cfg;
    const step = (phase: AttackPhase, tag: string, time: number, move = 0, hits = false): Step => ({ phase, tag, time, move, hits });
    this.double = false;
    switch (attack) {
      case 'thrust':
        this.steps = [step('windup', 'thrust', c.thrust.windup), step('strike', 'thrust', c.thrust.strike, c.thrust.lunge, true), step('recover', 'thrust', c.thrust.recover)];
        break;
      case 'sweep':
        this.steps = [step('windup', 'sweep', c.sweep.windup), step('strike', 'sweep', c.sweep.strike, 0, true), step('recover', 'sweep', c.sweep.recover)];
        break;
      case 'lunge': {
        const l = c.lunge;
        this.double = this.random() < l.double;
        this.steps = [step('windup', 'cut', l.windup), step('strike', 'cut', l.strike, l.dash, true)];
        if (this.double) this.steps.push(step('strike', 'cut2', l.second, 0.4, true));
        this.steps.push(step('recover', 'hop', l.hopTime, -l.hop), step('recover', 'rest', l.recover));
        break;
      }
      case 'ladle':
        this.steps = [step('windup', 'throw', c.ladle.windup), step('strike', 'throw', c.ladle.strike), step('recover', 'throw', c.ladle.recover)];
        break;
      case 'tail':
        this.steps = [step('windup', 'tail', c.tail.windup), step('strike', 'tail', c.tail.strike, 0, true), step('recover', 'tail', c.tail.recover)];
        break;
      case 'strike':
        this.steps = [step('windup', 'bite', c.strike.windup), step('strike', 'bite', c.strike.strike, 0, true), step('recover', 'bite', c.strike.recover)];
        break;
    }
    this.current = attack;
    this.index = 0;
    this.stepTime = 0;
    this.lastU = 0;
    this.moved = 0;
    this.struck = false;
    this.heading = body.facing;
    this.telegraph = 0;
    this.recoverTotal = this.steps.filter((s) => s.phase === 'recover').reduce((sum, s) => sum + s.time, 0);
    this.emit('windup', body.position.x, body.position.y + 1.4, body.position.z);
    return true;
  }

  /** Para o ataque em curso (apanhou, caiu). A água já no ar segue o voo. */
  cancel(): void {
    this.current = null;
    this.telegraph = 0;
    this.steps = [];
    this.index = 0;
  }

  /** Para tudo, inclusive a água no ar (trocou de mapa, desmaiou longe). */
  reset(): void {
    this.cancel();
    this.balls.length = 0;
    this.shots.length = 0;
  }

  /** Passo fixo: avança o ataque e a água no ar; devolve os golpes que pegaram a Nagi. */
  fixedUpdate(dt: number, body: AttackBody, nagi: NagiStealth | null): EnemyStrike[] {
    const strikes: EnemyStrike[] = [];
    this.flyBalls(dt, nagi, strikes);
    if (!this.current) return strikes;
    this.stepTime += dt;
    for (;;) {
      const step = this.steps[this.index];
      const u = clamp01(this.stepTime / step.time);
      this.run(step, u, dt, body, nagi, strikes);
      // Aparado: o ataque já parou
      if (!this.current) break;
      this.lastU = u;
      if (this.stepTime < step.time) break;
      this.stepTime -= step.time;
      this.index++;
      if (this.index >= this.steps.length) {
        this.cancel();
        break;
      }
      this.enter(this.steps[this.index], step, body, nagi);
    }
    return strikes;
  }

  /** Os golpes de água jogados desde a última vez (o main.ts os desenha). */
  takeShots(): WaterShot[] {
    return this.shots.splice(0);
  }

  /** Algum golpe foi aparado desde a última vez? (esvazia) */
  takeParried(): boolean {
    const was = this.parriedNow;
    this.parriedNow = false;
    return was;
  }

  /** O que aconteceu desde a última vez (para o som e o efeito). */
  takeEvents(): AttackEvent[] {
    return this.events.splice(0);
  }

  /** Um trecho, neste passo: o giro do preparo, o avanço e o acerto. */
  private run(step: Step, u: number, dt: number, body: AttackBody, nagi: NagiStealth | null, strikes: EnemyStrike[]): void {
    if (step.phase === 'windup') {
      this.telegraph = u;
      // Só no preparo ele vira para ela (com o giro do tipo); depois o golpe vai reto
      if (nagi) {
        const want = Math.atan2(nagi.x - body.position.x, nagi.z - body.position.z);
        const turn = cfg.turn[this.kind.id] * dt;
        body.facing += THREE.MathUtils.clamp(angleDiff(body.facing, want), -turn, turn);
      }
      this.heading = body.facing;
      return;
    }
    this.telegraph = step.phase === 'strike' && this.index > 0 && this.steps[this.index - 1].phase === 'windup' ? Math.max(0, 1 - u * 3) : 0;
    body.facing = this.heading;
    if (step.move !== 0) this.advance(step, u, body, nagi);
    if (!step.hits || this.struck || !nagi) return;
    // Três amostras entre o passo anterior e este: um golpe rápido não pula por cima dela
    for (let k = 1; k <= 3; k++) {
      const shape = this.shape(step.tag, lerp(this.lastU, u, k / 3), body);
      if (!shape) continue;
      if (shape.clear < Infinity && nagi.y - body.position.y > shape.clear) continue;
      // O toque conta mesmo rolando: é ele que diz se a esquiva foi perfeita
      if (!touches(shape, nagi)) continue;
      const a = this.current!;
      const p = body.position;
      const outcome = resolveDefense(nagi.defense ?? NO_DEFENSE, ENEMY_GUARD_RULES[a], nagi.dodging, p.x - nagi.x, p.z - nagi.z);
      // Rolando fora da janela perfeita: não pega agora (pode pegar se o rolamento acabar no golpe)
      if (!outcome) return;
      strikes.push(this.strikeOn(nagi, body, cfg[a].damage, cfg[a].knock, cfg[a].lift, a, (shape.ay + shape.by) / 2, outcome));
      this.struck = true;
      if (outcome === 'parried') {
        this.parriedNow = true;
        this.cancel();
      }
      return;
    }
  }

  /** Entrou num trecho novo: o golpe solto (o som), a água jogada. */
  private enter(step: Step, before: Step, body: AttackBody, nagi: NagiStealth | null): void {
    this.lastU = 0;
    this.moved = 0;
    if (step.phase === 'strike' && before.phase !== 'strike') {
      const f = this.heading;
      this.emit('swing', body.position.x + Math.sin(f) * 0.8, body.position.y + 1, body.position.z + Math.cos(f) * 0.8);
      if (step.tag === 'throw') this.throwWater(body, nagi);
    } else if (step.phase === 'strike') this.emit('swing', body.position.x, body.position.y + 1, body.position.z);
  }

  /** Anda o que o trecho manda, aos poucos: no máximo `maxStep` por passo, sem passar por cima dela nem pela parede. */
  private advance(step: Step, u: number, body: AttackBody, nagi: NagiStealth | null): void {
    const want = step.move * (step.move > 0 ? easeOut(u) : smooth(u));
    const delta = THREE.MathUtils.clamp(want - this.moved, -cfg.maxStep, cfg.maxStep);
    if (delta === 0) return;
    const p = body.position;
    const x = p.x + Math.sin(this.heading) * delta;
    const z = p.z + Math.cos(this.heading) * delta;
    // O que não andou (parede, ela no caminho) fica perdido: nada de pular o resto depois
    this.moved += delta;
    if (nagi) {
      const gap = (body.radius ?? 0.35) + nagi.radius + cfg.bodyGap;
      const now = Math.hypot(nagi.x - p.x, nagi.z - p.z);
      const after = Math.hypot(nagi.x - x, nagi.z - z);
      if (after < gap && after < now) return;
    }
    if (body.clear && !body.clear(p.x, p.z, x, z)) return;
    p.x = x;
    p.z = z;
  }

  /** O que machuca em `u` (0 a 1) do trecho `tag`, ou null se ainda não machuca. */
  private shape(tag: string, u: number, body: AttackBody): Shape | null {
    const p = body.position;
    const fx = Math.sin(this.heading);
    const fz = Math.cos(this.heading);
    const out = (from: number, to: number, y0: number, y1: number, radius: number, clear = Infinity): Shape => ({
      ax: p.x + fx * from,
      ay: p.y + y0,
      az: p.z + fz * from,
      bx: p.x + fx * to,
      by: p.y + y1,
      bz: p.z + fz * to,
      radius,
      clear,
    });
    switch (tag) {
      case 'thrust': {
        // A ponta sai da empunhadura e chega ao alcance, descendo um pouco
        const t = cfg.thrust;
        if (u < 0.12) return null;
        const reach = lerp(t.grip + 0.6, t.reach, easeOut((u - 0.12) / 0.6));
        const y1 = lerp(t.height[0], t.height[1], (reach - t.grip) / (t.reach - t.grip));
        return out(t.grip, reach, t.height[0], y1, t.radius);
      }
      case 'sweep':
      case 'tail': {
        // A lança (ou a cauda) passa rente ao chão, num arco à frente, da direita para a esquerda dele
        const s = tag === 'sweep' ? cfg.sweep : cfg.tail;
        const a = this.heading + lerp(s.arc[0], s.arc[1], smooth(u)) * DEG;
        const ax = Math.sin(a);
        const az = Math.cos(a);
        return { ax: p.x + ax * s.inner, ay: p.y + s.height, az: p.z + az * s.inner, bx: p.x + ax * s.reach, by: p.y + s.height, bz: p.z + az * s.reach, radius: s.radius, clear: s.clear };
      }
      case 'cut':
      case 'cut2': {
        // O corte: no fim do avanço, o braço passa na frente dele
        const l = cfg.lunge;
        if (tag === 'cut' && u < 0.35) return null;
        return out(0.2, l.reach, l.height, l.height, l.radius);
      }
      case 'bite': {
        // O bote: o tronco (do quadril à cabeça) avança e desce
        const s = cfg.strike;
        if (u < 0.15) return null;
        const o = easeOut((u - 0.15) / 0.7);
        return out(0.15, lerp(0.4, s.reach, o), 1.1, lerp(s.height[0], s.height[1], o), s.radius);
      }
    }
    return null;
  }

  private strikeOn(nagi: NagiStealth, body: AttackBody, damage: number, knock: number, lift: number, attack: AttackId, y: number, outcome: DefenseOutcome): EnemyStrike {
    let dx = nagi.x - body.position.x;
    let dz = nagi.z - body.position.z;
    const len = Math.hypot(dx, dz);
    if (len > 1e-4) {
      dx /= len;
      dz /= len;
    } else {
      dx = Math.sin(this.heading);
      dz = Math.cos(this.heading);
    }
    const at = THREE.MathUtils.clamp(y, nagi.y, nagi.y + nagi.height);
    if (outcome === 'hit') {
      this.emit('hit', nagi.x, at, nagi.z, attack);
      return { damage, dirX: dx, dirZ: dz, knock, lift, attack, outcome, x: nagi.x, y: at, z: nagi.z };
    }
    // Na guarda, o encontro é na lâmina, à frente dela (a faísca do main sai ali); na esquiva, no corpo
    const front = outcome === 'perfect-dodge' ? 0 : nagi.radius * 1.3;
    return { damage, dirX: dx, dirZ: dz, knock, lift, attack, outcome, x: nagi.x - dx * front, y: at, z: nagi.z - dz * front };
  }

  /** O funayūrei joga a água da concha onde ela vai estar quando a água chegar. */
  private throwWater(body: AttackBody, nagi: NagiStealth | null): void {
    const l = cfg.ladle;
    const p = body.position;
    const f = this.heading;
    // A concha na mão direita, acima da cabeça no fim do arremesso
    const from = new THREE.Vector3(p.x + Math.sin(f) * 0.35 - Math.cos(f) * 0.15, p.y + l.hand, p.z + Math.cos(f) * 0.35 + Math.sin(f) * 0.15);
    const to = nagi
      ? new THREE.Vector3(nagi.x + nagi.vx * l.flight * l.lead, nagi.y + 0.2, nagi.z + nagi.vz * l.flight * l.lead)
      : new THREE.Vector3(p.x + Math.sin(f) * 6, p.y, p.z + Math.cos(f) * 6);
    // Não vai além do alcance
    const dx = to.x - p.x;
    const dz = to.z - p.z;
    const d = Math.hypot(dx, dz);
    if (d > l.reachMax) {
      to.x = p.x + (dx / d) * l.reachMax;
      to.z = p.z + (dz / d) * l.reachMax;
    }
    this.balls.push({ from, to, t: 0, flight: l.flight });
    this.shots.push({ from: from.clone(), to: to.clone(), flight: l.flight });
  }

  /**
   * A água no ar: quando cai, toca se ela estiver a até `splash` da cápsula; daí a defesa dela decide
   * (a água só se bloqueia; rolando, só a esquiva perfeita conta, e o resto cai sem pegar).
   */
  private flyBalls(dt: number, nagi: NagiStealth | null, strikes: EnemyStrike[]): void {
    for (let i = this.balls.length - 1; i >= 0; i--) {
      const ball = this.balls[i];
      ball.t += dt;
      if (ball.t < ball.flight) continue;
      this.balls.splice(i, 1);
      const l = cfg.ladle;
      const to = ball.to;
      const touched = nagi && touches({ ax: to.x, ay: to.y, az: to.z, bx: to.x, by: to.y, bz: to.z, radius: l.splash, clear: Infinity }, nagi);
      const outcome = touched && nagi ? resolveDefense(nagi.defense ?? NO_DEFENSE, ENEMY_GUARD_RULES.ladle, nagi.dodging, ball.from.x - nagi.x, ball.from.z - nagi.z) : null;
      if (!outcome || !nagi) {
        this.emit('splash', to.x, to.y, to.z, 'ladle');
        continue;
      }
      let dx = to.x - ball.from.x;
      let dz = to.z - ball.from.z;
      const len = Math.hypot(dx, dz) || 1;
      dx /= len;
      dz /= len;
      const y = nagi.y + nagi.height * 0.5;
      // Só o acerto de verdade solta o evento; a esquiva perfeita ainda espirra no chão, onde ela estava
      if (outcome === 'hit') this.emit('hit', nagi.x, y, nagi.z, 'ladle');
      else if (outcome === 'perfect-dodge') this.emit('splash', to.x, to.y, to.z, 'ladle');
      const front = outcome === 'blocked' ? nagi.radius * 1.3 : 0;
      strikes.push({ damage: l.damage, dirX: dx, dirZ: dz, knock: l.knock, lift: l.lift, attack: 'ladle', outcome, x: nagi.x - dx * front, y, z: nagi.z - dz * front });
    }
  }

  private emit(kind: AttackEvent['kind'], x: number, y: number, z: number, attack: AttackId | null = this.current): void {
    if (attack) this.events.push({ kind, attack, enemy: this.kind.id, x, y, z });
  }

  // ---------------------------------------------------------------- pose

  /** Quanto já foi de cada parte, para a pose. */
  private progress(): { tag: string; phase: AttackPhase; u: number; wind: number; engage: number; rest: number } {
    const step = this.steps[this.index];
    const u = clamp01(this.stepTime / step.time);
    let done = step.phase === 'recover' ? this.stepTime : 0;
    for (let i = 0; i < this.index; i++) if (this.steps[i].phase === 'recover') done += this.steps[i].time;
    const rp = this.recoverTotal > 0 ? clamp01(done / this.recoverTotal) : 1;
    const wind = step.phase === 'windup' ? smooth(u) : step.phase === 'strike' && this.steps[this.index - 1]?.phase === 'windup' ? 1 - smooth(u * 2.5) : 0;
    const engage = step.phase === 'windup' ? smooth(u * 2.5) : step.phase === 'strike' ? 1 : 1 - smooth(rp);
    return { tag: step.tag, phase: step.phase, u, wind, engage, rest: step.phase === 'recover' ? 1 - smooth(rp) : 1 };
  }

  /**
   * A pose do ataque, por cima das outras (depois do combatPose): giros locais multiplicados nos
   * ossos que a pose de base refaz a cada quadro; a lança e a base da cauda (que ninguém mais
   * gira) são postas inteiras, e voltam ao descanso quando o ataque acaba.
   */
  pose(figure: Figure): void {
    const b = figure.bones;
    if (!this.current) {
      this.restore(figure);
      return;
    }
    const p = this.progress();
    const add = (name: string, x: number, y = 0, z = 0): void => {
      const bone = b[name];
      if (!bone) return;
      if (x !== 0) bone.quaternion.multiply(q.setFromAxisAngle(X, x * DEG));
      if (y !== 0) bone.quaternion.premultiply(q.setFromAxisAngle(Y, y * DEG));
      if (z !== 0) bone.quaternion.premultiply(q.setFromAxisAngle(Z, z * DEG));
    };
    // As pernas: coxa e canela; o pé fica chapado no chão
    const leg = (side: 'L' | 'R', thigh: number, shin: number): void => {
      if (!(`thigh_${side}` in b)) return;
      add(`thigh_${side}`, thigh);
      add(`shin_${side}`, shin);
      add(`foot_${side}`, -(thigh + shin));
    };
    const drop = (amount: number): void => {
      if ('thigh_L' in b) b.hips.position.y -= legLength(figure) * amount;
    };
    // Um lado só: −1 (o preparo, puxado) até 1 (o golpe solto)
    const swing = p.phase === 'windup' ? -p.wind : p.phase === 'strike' ? lerp(-1, 1, easeOut(p.u * 1.4)) : p.rest;

    switch (this.current) {
      case 'thrust': {
        // Puxa a lança para trás com o corpo virado; depois avança a perna e estica os braços
        const e = p.engage;
        const s = swing;
        const st = Math.max(0, s);
        leg('L', -10 * e - 30 * st, 20 * e + 30 * st);
        leg('R', -10 * e + 28 * st, 20 * e + 14 * st);
        drop(0.05 * e + 0.05 * st);
        add('spine', s < 0 ? 6 * s : 14 * s);
        add('chest', 0, s < 0 ? 28 * s : 14 * s);
        add('upperArm_R', s < 0 ? -25 * s : -72 * s);
        add('forearm_R', -60 * e + (s < 0 ? 25 * s : 48 * s));
        add('upperArm_L', -50 * e - 18 * st, 0, -14 * e);
        add('forearm_L', -60 * e + 32 * st);
        this.spear(figure, 0, -0.1 - 0.1 * st, e);
        break;
      }
      case 'sweep': {
        // Agacha, gira o tronco para a direita com a lança baixa e passa a lança rente ao chão
        const e = p.engage;
        const sw = cfg.sweep;
        const a = p.phase === 'windup' ? sw.arc[0] * p.wind : p.phase === 'strike' ? lerp(sw.arc[0], sw.arc[1], smooth(p.u)) : sw.arc[1];
        leg('L', -26 * e, 48 * e);
        leg('R', -18 * e, 40 * e);
        drop(0.12 * e);
        add('spine', 16 * e);
        add('chest', 0, a * 0.4 * e);
        add('upperArm_R', -38 * e);
        add('forearm_R', -42 * e);
        add('upperArm_L', -52 * e, 0, -18 * e);
        add('forearm_L', -46 * e);
        this.spear(figure, a, -0.55, e);
        break;
      }
      case 'lunge': {
        // Agachado, o braço direito armado; avança cortando e, às vezes, corta de novo com o esquerdo;
        // salta para trás encolhendo as pernas
        const e = p.engage;
        let right = swing;
        let left = 0;
        if (p.tag === 'cut2') {
          right = 1 - easeOut(p.u);
          left = easeOut(p.u * 1.4);
        } else if (p.phase === 'recover' && this.double) {
          right = 0;
          left = p.rest;
        }
        const crouch = p.phase === 'windup' ? p.wind : p.tag === 'hop' ? Math.sin(Math.PI * p.u) : 0;
        const stance = p.phase === 'strike' ? (p.tag === 'cut' ? easeOut(p.u * 2) : 1) : p.phase === 'recover' ? p.rest : 0;
        leg('L', -38 * crouch - 40 * stance, 72 * crouch + 36 * stance);
        leg('R', -30 * crouch + 26 * stance, 64 * crouch + 18 * stance);
        drop(0.16 * crouch + 0.06 * stance);
        add('spine', 22 * crouch + 18 * stance * e - (p.tag === 'hop' ? 8 * crouch : 0));
        add('chest', 0, 26 * right - 40 * left);
        add('upperArm_R', right < 0 ? -42 * right : -100 * right, 0, Math.max(0, right) * 40);
        add('forearm_R', right < 0 ? 90 * right : -15 * right);
        add('upperArm_L', -30 * crouch - 100 * left, 0, -40 * left);
        add('forearm_L', -40 * crouch - 15 * left);
        break;
      }
      case 'ladle': {
        // O braço da concha vai para trás com o corpo inclinado; depois sobe por cima, jogando a água
        const s = swing;
        const e = p.engage;
        add('spine', s < 0 ? 12 * s : 16 * s);
        add('chest', 0, s < 0 ? 26 * s : 14 * s);
        add('upperArm_R', s < 0 ? -60 * s : -125 * s);
        add('forearm_R', s < 0 ? 45 * s : -12 * s);
        add('upperArm_L', -25 * e);
        add('neck', s < 0 ? 8 * s : 0);
        break;
      }
      case 'tail': {
        // O tronco gira para a esquerda e a cauda vem por trás, pela direita, varrendo a frente
        const tl = cfg.tail;
        const e = p.engage;
        const beta = p.phase === 'windup' ? (180 + tl.arc[0]) * p.wind : p.phase === 'strike' ? 180 + lerp(tl.arc[0], tl.arc[1], smooth(p.u)) : lerp(180 + tl.arc[1], 360, 1 - p.rest);
        const tail = b.tail_2;
        if (tail) {
          tail.quaternion.setFromAxisAngle(Y, beta * DEG);
          this.touched.tail = true;
        }
        // A cauda se curva um pouco no sentido do giro
        for (let i = 3; i <= 8; i++) add(`tail_${i}`, 0, (p.phase === 'strike' ? -6 : 4) * e);
        add('spine', 6 * e, p.phase === 'windup' ? 18 * p.wind : -20 * e);
        add('chest', 0, p.phase === 'windup' ? 12 * p.wind : -14 * e);
        add('upperArm_L', -30 * e, 0, 25 * e);
        add('upperArm_R', -30 * e, 0, -25 * e);
        break;
      }
      case 'strike': {
        // Recua o tronco, braços erguidos como garras; dá o bote, o corpo de serpente esticando
        const sb = cfg.strike;
        const s = swing;
        const e = p.engage;
        const st = Math.max(0, s);
        const back = Math.max(0, -s);
        add('spine', -22 * back + 38 * st);
        add('chest', -10 * back + 12 * st);
        add('neck', 12 * back - 18 * st);
        add('head', -10 * st);
        add('upperArm_L', -115 * back * e - 85 * st, 0, 10 * e);
        add('upperArm_R', -115 * back * e - 85 * st, 0, -10 * e);
        add('forearm_L', -55 * back - 15 * st);
        add('forearm_R', -55 * back - 15 * st);
        // O quadril vai para a frente e desce; a cauda fica no lugar (o pescoço de serpente estica)
        const fz = -0.25 * back + (sb.reach - 0.7) * st;
        const fy = 0.1 * back - 0.28 * st;
        b.hips.position.z += fz;
        b.hips.position.y += fy;
        const root = b.tail_1;
        if (root && figure.rest.tail_1) {
          root.position.copy(figure.rest.tail_1);
          root.position.z -= fz;
          root.position.y -= fy;
          this.touched.tail = true;
        }
        break;
      }
    }
  }

  /**
   * Aponta a lança (o osso `weapon`, que no descanso fica em pé na mão) para `angle` graus da
   * frente dele (+ = esquerda) e `down` de inclinação, misturando com o descanso por `amount`.
   */
  private spear(figure: Figure, angle: number, down: number, amount: number): void {
    const weapon = figure.bones.weapon;
    if (!weapon) return;
    // O giro da mão, desde a raiz da figura (frente = +z)
    qRel.identity();
    for (let node = weapon.parent; node && node !== figure.object; node = node.parent) qRel.premultiply(node.quaternion);
    dir.set(Math.sin(angle * DEG), down, Math.cos(angle * DEG)).normalize();
    qWant.setFromUnitVectors(UP, dir);
    qWant.premultiply(qRel.invert());
    weapon.quaternion.slerpQuaternions(IDENTITY, qWant, clamp01(amount));
    this.touched.weapon = true;
  }

  /** Devolve ao descanso o que só os ataques mexem. */
  private restore(figure: Figure): void {
    const b = figure.bones;
    if (this.touched.weapon && b.weapon) b.weapon.quaternion.identity();
    if (this.touched.tail) {
      b.tail_2?.quaternion.identity();
      if (b.tail_1 && figure.rest.tail_1) b.tail_1.position.copy(figure.rest.tail_1);
    }
    this.touched.weapon = false;
    this.touched.tail = false;
  }
}
