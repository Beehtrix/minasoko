import { cellRandom } from '../core/random';
import { IDLE_GESTURES, type IdleGesture } from './nagi-clips';

/** O que o diretor da espera lê a cada passo. */
export interface IdleSnapshot {
  /**
   * Parada de verdade: no chão, de pé (sem agachar), fora d'água, sem gesto nem queda em curso,
   * sem ninguém no comando dela além do jogador (nem montada).
   */
  still: boolean;
  /** Há uma cena entre ela e o Mogu acontecendo (bond-director): a espera não se mete. */
  bondBusy: boolean;
  /** Fôlego gasto (0 a 1, NagiAnimator.breath). */
  breath: number;
}

export const idleConfig = {
  /** Espera parada (s) antes de um gesto, mais um acaso de até `spread`. */
  wait: 7,
  spread: 7,
  /** Com o fôlego acima disto, ao parar ela põe as mãos nos joelhos (uma vez até recuperar). */
  tired: 0.75,
  /** Recuperou: o cansaço volta a valer quando o fôlego passar de novo de `tired`. */
  rested: 0.3,
  /** Quanto tempo (s) parada antes das mãos nos joelhos (o corpo assenta primeiro). */
  tiredAfter: 0.4,
};
const cfg = idleConfig;

/**
 * Quando a Nagi, parada à toa, faz um gesto sozinha (ajeitar o lenço, olhar o céu, alongar,
 * conferir a katana, bater a sandália) e qual. Nunca o mesmo duas vezes seguidas. Cansada de
 * correr, ao parar, mãos nos joelhos. Só a conta: quem toca o gesto é o main.
 */
export class IdleDirector {
  private still = 0;
  private wait = cfg.wait;
  private last: IdleGesture | null = null;
  private count = 0;
  private tiredArmed = true;

  constructor(private readonly seed = 23) {}

  /** Alguma coisa aconteceu com ela (um gesto, uma cena com o Mogu): a espera recomeça. */
  reset(): void {
    this.still = 0;
  }

  /** Chamar a cada passo. Devolve o gesto que começa agora, ou null. */
  update(dt: number, s: IdleSnapshot): IdleGesture | 'handsOnKnees' | null {
    if (s.breath < cfg.rested) this.tiredArmed = true;
    if (!s.still || s.bondBusy) {
      this.still = 0;
      return null;
    }
    this.still += dt;
    if (this.tiredArmed && s.breath > cfg.tired && this.still >= cfg.tiredAfter) {
      this.tiredArmed = false;
      this.restart();
      return 'handsOnKnees';
    }
    if (this.still < this.wait) return null;
    const options = IDLE_GESTURES.filter((g) => g !== this.last);
    const pick = options[Math.floor(this.random(1) * options.length)];
    this.last = pick;
    this.restart();
    return pick;
  }

  private restart(): void {
    this.count++;
    this.still = 0;
    this.wait = cfg.wait + cfg.spread * this.random(2);
  }

  private random(salt: number): number {
    return cellRandom(this.count, salt * 7919, this.seed);
  }
}
