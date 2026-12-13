import { Perlin } from '../core/noise';
import { tideConfig } from '../data/config';

/** Em que ponto da maré se está. */
export type TidePhase = 'low' | 'rising' | 'high' | 'falling';

/** As duas viradas: onde a maré para. */
export type TideTurn = 'low' | 'high';

/** O que vai no save: onde se está no ciclo e o relógio do Perlin. */
export interface TideState {
  at: number;
  clock: number;
}

type TideConfig = typeof tideConfig;

/** A chamada do sino: a água correndo até a virada e, depois, parada lá. */
interface TideCall {
  to: TideTurn;
  from: number;
  /** Segundos desde que o sino tocou. */
  t: number;
}

const smooth = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

/**
 * A maré do mar: um ciclo de baixa, subindo, alta e descendo (~6 min), com o nível e o ritmo
 * tremidos por Perlin 1D para não parecer relógio. O nível é a altura da água em relação ao mar
 * médio (0): somado ao `level` das águas `tidal` (world/world-level.ts).
 *
 * O sino da maré chama a próxima virada (`call`): a água corre até lá em `rush` segundos, segura
 * `hold` segundos e o ciclo segue dali. Não toca na cena nem na física: só conta.
 */
export class Tide {
  /** O nível agora (m, relativo ao mar médio). */
  level: number;
  phase: TidePhase = 'low';
  /** Onde se está no ciclo (s): 0 = começo da parada na baixa. */
  private at = 0;
  /** O tempo corrido (s), para o Perlin. */
  private clock = 0;
  private calling: TideCall | null = null;
  private readonly perlin: Perlin;

  constructor(
    private readonly cfg: TideConfig = tideConfig,
    seed = 2027,
  ) {
    this.perlin = new Perlin(seed);
    this.level = this.cycleLevel();
  }

  /** Duração do ciclo inteiro (s). */
  get cycle(): number {
    const c = this.cfg;
    return c.lowHold + c.rising + c.highHold + c.falling;
  }

  /** O sino está com a maré na mão (correndo ou segurando)? */
  get called(): TideTurn | null {
    return this.calling?.to ?? null;
  }

  /**
   * Avança `dt` segundos. Devolve a virada (`low` ou `high`) se a maré acabou de chegar nela, para o
   * sino do templo tocar; senão, null.
   */
  update(dt: number): TideTurn | null {
    const c = this.cfg;
    const step = dt * c.speed;
    if (step <= 0) return null;
    this.clock += step;
    const before = this.phase;
    if (this.calling) {
      const call = this.calling;
      call.t += step;
      if (call.t >= c.rush + c.hold) {
        // Acabou a espera: o ciclo segue a partir do fim da parada nesta virada
        this.at = call.to === 'high' ? c.lowHold + c.rising + c.highHold : c.lowHold;
        this.calling = null;
        this.phase = this.cyclePhase();
        this.level = this.cycleLevel();
      } else {
        const target = this.turnLevel(call.to);
        this.level = call.from + (target - call.from) * smooth(call.t / c.rush);
        this.phase = call.t >= c.rush ? call.to : call.to === 'high' ? 'rising' : 'falling';
      }
    } else {
      // O ritmo também treme: umas marés demoram, outras correm
      const pace = 1 + c.pace * this.wobble(this.clock / 40 + 100);
      this.at = (this.at + step * pace) % this.cycle;
      this.phase = this.cyclePhase();
      this.level = this.cycleLevel();
    }
    return this.phase !== before && (this.phase === 'low' || this.phase === 'high') ? this.phase : null;
  }

  /**
   * O sino tocou: a maré vai para a próxima virada (subindo ou na baixa → alta; descendo ou na
   * alta → baixa). Correndo para uma virada, o sino não muda nada. Devolve para onde ela vai.
   */
  call(): TideTurn | null {
    if (this.calling && this.calling.t < this.cfg.rush) return null;
    const to: TideTurn = this.phase === 'low' || this.phase === 'rising' ? 'high' : 'low';
    this.calling = { to, from: this.level, t: 0 };
    this.phase = to === 'high' ? 'rising' : 'falling';
    return to;
  }

  /** Pula para o meio da parada numa virada (debug, `?tide=` na URL). */
  jump(turn: TideTurn): void {
    const c = this.cfg;
    this.calling = null;
    this.at = turn === 'low' ? c.lowHold / 2 : c.lowHold + c.rising + c.highHold / 2;
    this.phase = turn;
    this.level = this.cycleLevel();
  }

  /** Onde se está no ciclo, de 0 a 1 (debug). */
  get progress(): number {
    return this.at / this.cycle;
  }

  set progress(t: number) {
    this.calling = null;
    this.at = (((t % 1) + 1) % 1) * this.cycle;
    this.phase = this.cyclePhase();
    this.level = this.cycleLevel();
  }

  snapshot(): TideState {
    // A chamada do sino não vai para o save: guarda-se a virada aonde ela levava
    if (this.calling) {
      const c = this.cfg;
      const at = this.calling.to === 'high' ? c.lowHold + c.rising + c.highHold / 2 : c.lowHold / 2;
      return { at, clock: this.clock };
    }
    return { at: this.at, clock: this.clock };
  }

  restore(state: TideState): void {
    this.calling = null;
    this.at = ((state.at % this.cycle) + this.cycle) % this.cycle;
    this.clock = state.clock;
    this.phase = this.cyclePhase();
    this.level = this.cycleLevel();
  }

  private cyclePhase(): TidePhase {
    const c = this.cfg;
    let t = this.at;
    if (t < c.lowHold) return 'low';
    t -= c.lowHold;
    if (t < c.rising) return 'rising';
    t -= c.rising;
    if (t < c.highHold) return 'high';
    return 'falling';
  }

  /** De 0 (baixa) a 1 (alta), na curva do ciclo. */
  private cycleRise(): number {
    const c = this.cfg;
    let t = this.at;
    if (t < c.lowHold) return 0;
    t -= c.lowHold;
    if (t < c.rising) return smooth(t / c.rising);
    t -= c.rising;
    if (t < c.highHold) return 1;
    t -= c.highHold;
    return 1 - smooth(t / c.falling);
  }

  private cycleLevel(): number {
    const c = this.cfg;
    const lo = c.low + c.wobble;
    const hi = c.high - c.wobble;
    return this.clamp(lo + (hi - lo) * this.cycleRise() + c.wobble * this.wobble(this.clock / 23));
  }

  private turnLevel(turn: TideTurn): number {
    const c = this.cfg;
    const base = turn === 'high' ? c.high - c.wobble : c.low + c.wobble;
    return this.clamp(base + c.wobble * this.wobble(this.clock / 23));
  }

  private wobble(x: number): number {
    return Math.min(1, Math.max(-1, this.perlin.noise1(x) * 1.6));
  }

  private clamp(level: number): number {
    return Math.min(this.cfg.high, Math.max(this.cfg.low, level));
  }
}

/** Lê a maré do save: null se não servir (o jogo começa do começo do ciclo). */
export function sanitizeTide(raw: unknown): TideState | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const r = raw as Record<string, unknown>;
  const ok = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v < 1e9;
  return ok(r.at) && ok(r.clock) ? { at: r.at, clock: r.clock } : null;
}
