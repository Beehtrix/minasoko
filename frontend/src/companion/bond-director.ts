import { cellRandom } from '../core/random';
import { ARRIVAL_LINES, BOND_LINES } from './bond-lines';

/** As microinterações entre a Nagi e o Mogu. */
export type BondId =
  | 'idle'
  | 'dishDry'
  | 'dishFull'
  | 'wade'
  | 'rescued'
  | 'carried'
  | 'danger'
  | 'flinch'
  | 'reunion'
  | 'arrival'
  | 'bow'
  | 'call'
  | 'hurt'
  | 'rise'
  | 'mimic'
  | 'fan'
  | 'eat'
  | 'offer'
  | 'teeter'
  | 'stride'
  | 'hint';

/** Gestos do Mogu (companion/mogu-gestures.ts). */
export type MoguAct =
  | 'bow'
  | 'nod'
  | 'point'
  | 'coverHead'
  | 'tug'
  | 'hop'
  | 'tilt'
  | 'flinch'
  | 'lookAround'
  | 'fixDish'
  | 'peek'
  | 'jet'
  | 'sit'
  | 'taste'
  | 'snap'
  | 'yawn'
  | 'floatBack'
  | 'spout'
  | 'shake'
  | 'coverEyes'
  | 'lookUp'
  | 'stretch'
  | 'tapFoot'
  | 'fan'
  | 'beckon'
  | 'carry';
/** Sons do Mogu, um por situação (companion/mogu-voice.ts). */
export type MoguCall = 'danger' | 'happy' | 'dry' | 'worry' | 'ack' | 'curious' | 'clack' | 'found';
/** Gestos da Nagi em pé (player/nagi-animator.ts). */
export type NagiAct = 'bow' | 'call';

export interface BondPoint {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** Uma deixa: o que um dos dois faz agora. Quem executa (legenda, gesto, som) é o main. */
export type BondCue =
  | { id: BondId; kind: 'line'; text: string }
  | { id: BondId; kind: 'nagi'; act: NagiAct }
  | {
      id: BondId;
      kind: 'mogu';
      act: MoguAct | null;
      sound: MoguCall | null;
      /** Para onde ele se vira; null = para a Nagi. */
      target: BondPoint | null;
      /** Vem correndo até ela. */
      come: boolean;
      /** Vai para a água ao lado dela e oferece as costas (ela hesitou na água funda). */
      offer?: boolean;
      /** Pula para trás, para longe dela (o giro, o mergulho). */
      dodge?: boolean;
      /** Aponta para a água que ele sabe onde está (se souber). */
      pointWater?: boolean;
    };

/** O que a Nagi acabou de fazer, para ele reagir (o main junta a cada passo). */
export type NagiEvent =
  /** Levou um golpe. */
  | 'hurt'
  | 'rise'
  | 'eat'
  /** Um golpe dela que acerta em volta (o giro, o pouso do mergulho), perto ou não. */
  | 'bigStrike'
  /** Começou a andar sobre a água funda com os mizugumo (player/mizugumo.ts). */
  | 'stride'
  /** Começou um gesto à toa (ou sacudir a água): ele imita. */
  | { gesture: string };

/** O que o diretor lê do jogo a cada passo da física. */
export interface BondSnapshot {
  nagi: {
    feet: BondPoint;
    /** Velocidade no plano (m/s). */
    speed: number;
    /** Estado do controlador ('move', 'attack', ...). */
    state: string;
    grounded: boolean;
    /** Água acima dos pés dela (m). */
    waterDepth: number;
  };
  mogu: {
    feet: BondPoint;
    dish: number;
    swimming: boolean;
    goal: string;
    catchUps: number;
  };
  /** O inimigo mais perto da Nagi, se houver. */
  threat: BondPoint | null;
  /** A água funda acabou de devolvê-la à margem. */
  rescued: boolean;
  /** O Mogu acabou de tirá-la da água funda (ela vai nas costas dele). */
  carried: boolean;
  /** O jogador apertou o botão de interagir. */
  interact: boolean;
  /** O que ela acabou de fazer neste passo. */
  events?: readonly NagiEvent[];
  /** Ela hesita diante da água funda, ou se equilibra na beira de uma queda. */
  wary?: boolean;
  teeter?: boolean;
}

/** O gesto que ele faz imitando o dela. */
const MIMIC: Record<string, MoguAct> = {
  lookSky: 'lookUp',
  stretch: 'stretch',
  shakeOff: 'shake',
  tapSandal: 'tapFoot',
  fixScarf: 'peek',
};

export const bondConfig = {
  /** Silêncio (s) depois de uma interação, antes da próxima. */
  quiet: 6,
  /** Até onde (m) ele está "junto" dela: mais longe que isto, nada acontece. */
  together: 12,
  /** Distância (m) da reverência; mais longe, o botão chama por ele. */
  bowRange: 2.5,
  /** Inimigo a menos disto (m): ele aponta. Rearma quando o perigo passa de `dangerClear`. */
  danger: 14,
  dangerClear: 20,
  /** Prato abaixo disto: ele cobre a cabeça. */
  thirsty: 0.2,
  /** Água (m) acima dos pés dela, por `wadeTime` segundos. */
  wade: 0.5,
  wadeTime: 1.2,
  /** Golpe dela a menos disto (m): ele se encolhe. */
  flinch: 3,
  /** Os dois parados por este tempo (s), mais um acaso de até `idleSpread`. */
  idleWait: 8,
  idleSpread: 7,
  /** Quanto do prato a reverência derrama. */
  bowSpill: 0.25,
  /** Golpe dela que acerta em volta a menos disto (m): ele pula para trás. */
  bigFlinch: 4,
  /** Hesitando na água funda por isto (s), com prato para o resgate: ele oferece as costas. */
  offerAfter: 1.5,
  offerDish: 0.25,
  /** Ela a menos disto (m) para ele imitar, abanar ou olhar ela comer. */
  close: 6,
};
const cfg = bondConfig;

/** Tempo mínimo (s) entre duas vezes da mesma interação. */
const COOLDOWN: Record<BondId, number> = {
  idle: 0,
  dishDry: 60,
  dishFull: 30,
  wade: 90,
  rescued: 20,
  carried: 20,
  danger: 40,
  flinch: 8,
  reunion: 30,
  arrival: 0,
  bow: 2.6,
  call: 2.5,
  hurt: 10,
  rise: 0,
  mimic: 12,
  fan: 30,
  eat: 30,
  offer: 30,
  teeter: 30,
  stride: 240,
  hint: 6,
};
/** Por quanto tempo (s) um gatilho espera a vez antes de ser esquecido. */
const PATIENCE: Partial<Record<BondId, number>> = {
  rescued: 4,
  carried: 4,
  danger: 3,
  dishDry: 10,
  reunion: 5,
  dishFull: 8,
  arrival: 10,
  wade: 3,
  idle: 0.5,
  hurt: 2,
  rise: 4,
  mimic: 1,
  fan: 2,
  eat: 1.5,
  offer: 2,
  teeter: 1.5,
  stride: 2.5,
  hint: 4,
};
/**
 * As cenas que respondem a algo que ela acabou de fazer (golpe sofrido, levantar, um gesto para ele
 * imitar, sem fôlego, comer): saem mesmo no silêncio entre duas cenas, que as faria expirar.
 */
const PROMPT: ReadonlySet<BondId> = new Set<BondId>(['hurt', 'rise', 'mimic', 'fan', 'eat', 'stride']);
/** Quem passa na frente quando dois gatilhos esperam ao mesmo tempo. */
const PRIORITY: BondId[] = ['rescued', 'carried', 'hurt', 'rise', 'danger', 'offer', 'teeter', 'stride', 'hint', 'dishDry', 'reunion', 'fan', 'dishFull', 'arrival', 'mimic', 'eat', 'wade', 'idle'];
const IDLE_ACTS: MoguAct[] = ['tilt', 'fixDish', 'peek', 'taste', 'snap', 'yawn', 'sit'];
/** Os dois parados há mais que isto (s): ele prefere sentar. */
const SIT_AFTER = 20;

type Timed = [delay: number, cue: BondCue];

function away(a: BondPoint, b: BondPoint): number {
  return Math.hypot(a.x - b.x, a.z - b.z);
}

/**
 * Decide quando a Nagi e o Mogu reagem um ao outro, e como: olha o estado dos dois a cada passo
 * da física e devolve as deixas (fala dela, gesto e som dele). Só a conta: não toca som, não mexe
 * em osso nem em tela. Uma interação por vez, com um silêncio entre elas; cada uma é um pequeno
 * roteiro em que um começa e o outro responde logo depois.
 */
export class BondDirector {
  private quiet = 2;
  private readonly cooldown = new Map<BondId, number>();
  private readonly pending = new Map<BondId, number>();
  private queue: Timed[] = [];
  private clock = 0;
  private count = 0;
  private readonly lastLine = new Map<string, number>();
  private lastIdle: MoguAct | null = null;
  private primed = false;
  // O estado do passo anterior, para notar as mudanças
  private dishLow = false;
  private dishWasLow = false;
  private catchUps = 0;
  private attacking = false;
  private threatArmed = true;
  private wadeTime = 0;
  private idleTime = 0;
  /** Há quanto tempo (s) os dois estão parados juntos, sem interrupção. */
  private stillTogether = 0;
  private idleWait = cfg.idleWait;
  private arrival: string | null = null;
  private arrivalWait = 0;
  /** O gesto dela que ele vai imitar, e há quanto tempo (s) ela hesita na água funda. */
  private mimicOf: MoguAct | null = null;
  private waryTime = 0;
  private teeterArmed = true;
  /** A dica que espera a vez: o que ele aponta, e onde. */
  private hintOf: { kind: 'item' | 'lantern'; at: BondPoint } | null = null;

  constructor(private readonly seed = 11) {}

  /** Mapa novo ou volta ao título: esquece o que estava no ar. */
  reset(): void {
    this.queue = [];
    this.pending.clear();
    this.quiet = 2;
    this.primed = false;
    this.arrival = null;
    this.idleTime = 0;
    this.wadeTime = 0;
  }

  /** A Nagi chegou a uma província (`element`: água, terra, fogo): vale um comentário. */
  arrive(element: string): void {
    this.arrival = element;
    this.arrivalWait = 1.6;
  }

  /** A Nagi fez um gesto sozinha (player/nagi-idle.ts): a espera à toa dos dois recomeça. */
  restIdle(): void {
    this.idleTime = 0;
  }

  /** O Mogu tem uma dica (companion/mogu-hints.ts): um item que ela não viu, uma lanterna apagada. */
  hint(kind: 'item' | 'lantern', at: BondPoint): void {
    this.hintOf = { kind, at: { x: at.x, y: at.y, z: at.z } };
    this.wait('hint');
  }

  /** Há um roteiro em andamento. */
  get busy(): boolean {
    return this.queue.length > 0;
  }

  /** A reverência sairia agora (sem cena em andamento e fora da espera); falta só ela estar parada. */
  get bowReady(): boolean {
    return !this.busy && this.ready('bow');
  }

  /** Chamar depois de cada passo da física. Devolve as deixas que começam agora. */
  update(dt: number, s: BondSnapshot): BondCue[] {
    this.clock += dt;
    this.quiet = Math.max(0, this.quiet - dt);
    for (const [id, t] of this.cooldown) this.cooldown.set(id, t - dt);
    for (const [id, t] of this.pending) {
      if (t - dt <= 0) this.pending.delete(id);
      else this.pending.set(id, t - dt);
    }
    const out: BondCue[] = [];
    const dist = away(s.nagi.feet, s.mogu.feet);
    const together = dist < cfg.together;
    const still = s.nagi.grounded && s.nagi.state === 'move' && s.nagi.speed < 0.3;

    this.watch(dt, s, dist, together, still);

    // O golpe dela perto dele é reflexo: não espera a vez nem ocupa o silêncio. Os que acertam em
    // volta (o giro, o mergulho) assustam de mais longe, e ele pula para trás
    const attacking = s.nagi.state === 'attack';
    const big = s.events?.includes('bigStrike') ?? false;
    const reach = big ? cfg.bigFlinch : cfg.flinch;
    if (((attacking && !this.attacking) || big) && dist < reach && !s.mogu.swimming && this.ready('flinch') && !this.busy) {
      this.cooldown.set('flinch', COOLDOWN.flinch);
      out.push({ id: 'flinch', kind: 'mogu', act: 'flinch', sound: null, target: null, come: false, dodge: big });
    }
    this.attacking = attacking;

    // O botão: reverência de perto, chamado de longe. Passa na frente do silêncio
    if (s.interact && !this.busy) {
      if (dist <= cfg.bowRange && !s.mogu.swimming) {
        if (still && this.ready('bow')) this.start('bow', s);
      } else if (this.ready('call')) this.start('call', s);
    }

    if (!this.busy) {
      for (const id of PRIORITY) {
        // As respostas ao que ela acabou de fazer não esperam o silêncio: senão se perdem
        if (!this.pending.has(id) || !this.ready(id) || (this.quiet > 0 && !PROMPT.has(id))) continue;
        this.pending.delete(id);
        // Ele precisa estar junto para a cena acontecer (e fora d'água, para os gestos de terra)
        if (!together) continue;
        this.start(id, s);
        break;
      }
    }

    // As deixas do roteiro que chegaram na hora
    if (this.queue.length > 0) {
      const rest: Timed[] = [];
      for (const item of this.queue) {
        item[0] -= dt;
        if (item[0] <= 0) out.push(item[1]);
        else rest.push(item);
      }
      this.queue = rest;
      if (rest.length === 0) this.quiet = Math.max(this.quiet, cfg.quiet);
    }
    return out;
  }

  /** Nota o que mudou desde o passo anterior e põe os gatilhos na fila de espera. */
  private watch(dt: number, s: BondSnapshot, dist: number, together: boolean, still: boolean): void {
    const low = s.mogu.dish < cfg.thirsty;
    const full = s.mogu.dish >= 0.999;
    if (!this.primed) {
      // O primeiro passo só registra: carregar o mapa não é um acontecimento
      this.primed = true;
      this.dishLow = low;
      this.dishWasLow = low;
      this.catchUps = s.mogu.catchUps;
      return;
    }
    if (s.rescued) this.wait('rescued');
    if (s.carried) this.wait('carried');

    // O que ela acabou de fazer
    const close = dist < cfg.close && !s.mogu.swimming;
    for (const e of s.events ?? []) {
      if (e === 'hurt') this.wait('hurt');
      else if (e === 'rise') this.wait('rise');
      else if (e === 'eat' && close) this.wait('eat');
      else if (e === 'stride') this.wait('stride');
      else if (typeof e === 'object') {
        if (e.gesture === 'handsOnKnees' && close) this.wait('fan');
        else if (MIMIC[e.gesture] && close) {
          this.mimicOf = MIMIC[e.gesture];
          this.wait('mimic');
        }
      }
    }
    // Hesitando na água funda: ele oferece as costas (se tem água no prato para levá-la)
    this.waryTime = s.wary ? this.waryTime + dt : 0;
    if (this.waryTime > cfg.offerAfter && together && s.mogu.dish >= cfg.offerDish && s.mogu.goal === 'follow') {
      this.waryTime = 0;
      this.wait('offer');
    }
    // Na beira de uma queda: puxa a manga (rearma quando ela sai da beira)
    if (!s.teeter) this.teeterArmed = true;
    else if (this.teeterArmed && dist < cfg.close) {
      this.teeterArmed = false;
      this.wait('teeter');
    }

    const threat = s.threat ? away(s.threat, s.nagi.feet) : Infinity;
    if (threat > cfg.dangerClear) this.threatArmed = true;
    else if (threat < cfg.danger && this.threatArmed && together && !s.mogu.swimming) {
      this.threatArmed = false;
      this.wait('danger');
    }

    if (low && !this.dishLow && !s.mogu.swimming) this.wait('dishDry');
    this.dishLow = low;
    if (s.mogu.dish < 0.5) this.dishWasLow = true;
    if (full && this.dishWasLow) {
      this.dishWasLow = false;
      this.wait('dishFull');
    }

    if (s.mogu.catchUps !== this.catchUps) {
      this.catchUps = s.mogu.catchUps;
      this.wait('reunion');
    }

    if (this.arrival) {
      this.arrivalWait -= dt;
      if (this.arrivalWait <= 0) this.wait('arrival');
    }

    this.wadeTime = s.nagi.waterDepth > cfg.wade && together ? this.wadeTime + dt : 0;
    if (this.wadeTime > cfg.wadeTime && this.ready('wade')) this.wait('wade');

    // À toa: os dois parados, perto um do outro, em terra
    const idle = still && dist < 4.5 && !s.mogu.swimming && s.mogu.goal === 'follow' && !this.busy;
    this.idleTime = idle ? this.idleTime + dt : 0;
    this.stillTogether = still && dist < 4.5 && !s.mogu.swimming ? this.stillTogether + dt : 0;
    if (this.idleTime > this.idleWait) {
      this.idleTime = 0;
      this.idleWait = cfg.idleWait + cfg.idleSpread * this.random(3);
      this.wait('idle');
    }
  }

  private wait(id: BondId): void {
    this.pending.set(id, PATIENCE[id] ?? 1);
  }

  private ready(id: BondId): boolean {
    return (this.cooldown.get(id) ?? 0) <= 0;
  }

  /** Monta o roteiro da interação: quem começa, quem responde e quando. */
  private start(id: BondId, s: BondSnapshot): void {
    this.count++;
    this.cooldown.set(id, COOLDOWN[id]);
    const mogu = (act: MoguAct | null, sound: MoguCall | null, target: BondPoint | null = null, come = false): Extract<BondCue, { kind: 'mogu' }> => ({ id, kind: 'mogu', act, sound, target, come });
    const line = (key: string, pool: readonly string[]): BondCue => ({ id, kind: 'line', text: this.pick(key, pool) });
    const q: Timed[] = [];
    switch (id) {
      case 'idle': {
        const options = IDLE_ACTS.filter((a) => a !== this.lastIdle);
        // Esperando há muito tempo, senta (até ela andar)
        const act = this.stillTogether > SIT_AFTER && this.lastIdle !== 'sit' ? 'sit' : options[Math.floor(this.random(4) * options.length)];
        this.lastIdle = act;
        q.push([0, mogu(act, this.random(5) < 0.5 ? 'curious' : null)]);
        if (this.random(6) < 0.4) q.push([1, line(id, BOND_LINES.idle)]);
        break;
      }
      case 'dishDry':
        // Cobre a cabeça; depois, se sabe onde há água, aponta para lá
        q.push([0, mogu('coverHead', 'dry')], [1.2, line(id, BOND_LINES.dishDry)], [2.8, { ...mogu(null, null), pointWater: true }]);
        break;
      case 'dishFull':
        q.push([0, mogu('hop', 'happy')], [1, line(id, BOND_LINES.dishFull)]);
        break;
      case 'wade':
        q.push([0, mogu('hop', 'happy')], [0.9, line(id, BOND_LINES.wade)]);
        break;
      case 'rescued':
        q.push([0.4, mogu('tug', 'worry')], [1.8, line(id, BOND_LINES.rescued)]);
        break;
      case 'carried':
        // Nadando ele não gesticula: responde só com a voz
        q.push([0.6, mogu(null, 'happy')], [1.3, line(id, BOND_LINES.carried)]);
        break;
      case 'danger':
        q.push([0, mogu('point', 'danger', s.threat)], [1.1, line(id, BOND_LINES.danger)]);
        break;
      case 'reunion':
        q.push([0.3, mogu('nod', 'ack')], [1, line(id, BOND_LINES.reunion)]);
        break;
      case 'arrival': {
        const pool = ARRIVAL_LINES[this.arrival ?? ''];
        this.arrival = null;
        q.push([0, mogu('lookAround', 'curious')]);
        if (pool) q.push([1.2, line(`arrival:${pool[0]}`, pool)]);
        break;
      }
      case 'bow':
        q.push([0, { id, kind: 'nagi', act: 'bow' }], [0.7, mogu('bow', 'ack')]);
        // Só comenta se havia água para derramar
        if (s.mogu.dish > 0.05 && this.random(7) < 0.5) q.push([2.7, line(id, BOND_LINES.bow)]);
        break;
      case 'call':
        q.push([0, { id, kind: 'nagi', act: 'call' }], [0, line(id, BOND_LINES.call)], [0.7, mogu(null, 'ack', null, true)]);
        break;
      case 'flinch':
        break;
      case 'hurt':
        // Aflito, vem correndo; chegando, puxa a manga
        q.push([0, mogu(null, 'worry', null, true)], [1.3, mogu('tug', null)], [2.4, line(id, BOND_LINES.hurt)]);
        break;
      case 'rise':
        q.push([0.4, mogu('hop', 'happy', null, true)], [1.6, line(id, BOND_LINES.rise)]);
        break;
      case 'mimic':
        // Imita o gesto dela, meio segundo depois
        q.push([0.5, mogu(this.mimicOf ?? 'tilt', this.random(9) < 0.4 ? 'curious' : null)]);
        this.mimicOf = null;
        break;
      case 'fan':
        q.push([0, mogu(null, null, null, true)], [1.1, mogu('fan', null)], [3, line(id, BOND_LINES.fan)]);
        break;
      case 'eat':
        q.push([0.2, mogu('tilt', 'curious')]);
        if (this.random(10) < 0.5) q.push([1.4, line(id, BOND_LINES.eat)]);
        break;
      case 'offer':
        q.push([0, { ...mogu(null, 'ack'), offer: true }], [1.8, line(id, BOND_LINES.offer)]);
        break;
      case 'hint': {
        const hint = this.hintOf;
        this.hintOf = null;
        if (!hint) break;
        const item = hint.kind === 'item';
        q.push([0, mogu('point', item ? 'found' : 'curious', hint.at)]);
        if (this.random(11) < 0.45) q.push([1.4, line(`hint:${hint.kind}`, item ? BOND_LINES.found : BOND_LINES.lantern)]);
        break;
      }
      case 'teeter':
        q.push([0, mogu('tug', 'worry', null, true)], [1.4, line(id, BOND_LINES.teeter)]);
        break;
      case 'stride':
        // Ela andando na água: ele acha graça e dá pulinhos (nadando, só a voz)
        q.push([0.3, line(id, BOND_LINES.stride)], [1.1, mogu(s.mogu.swimming ? null : 'hop', 'happy')]);
        if (!s.mogu.swimming) q.push([1.9, mogu('hop', null)]);
        break;
    }
    this.queue = q;
  }

  /** Uma das variações, nunca a mesma de antes. */
  private pick(key: string, pool: readonly string[]): string {
    const last = this.lastLine.get(key) ?? -1;
    let i = Math.floor(this.random(8) * pool.length);
    if (i === last) i = (i + 1) % pool.length;
    this.lastLine.set(key, i);
    return pool[i];
  }

  private random(salt: number): number {
    return cellRandom(this.count, Math.floor(this.clock * 60) + salt * 7919, this.seed);
  }
}
