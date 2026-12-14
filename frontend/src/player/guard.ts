import type { NagiDefense } from '../combat/defense';
import { defenseConfig as cfg } from '../data/config';

/** O que um golpe bloqueado fez com a guarda: segurou, ou a postura encheu e ela quebrou. */
export type AbsorbResult = 'held' | 'broken';

/**
 * A guarda da Nagi (combat/defense.ts): o aperto abre a janela do aparo, segurando ela bloqueia, e o
 * que se bloqueia enche a postura; cheia, a guarda quebra e ela fica atordoada (`guardBreakTime`).
 * Um aparo ou uma esquiva perfeita abrem a janela do contra-golpe (`counterWindow`).
 *
 * Só estado e tempo: quem pode guardar (de pé, no chão, sem atacar) é o PlayerController, que chama
 * `fixedUpdate` com `canGuard`; quem decide o que um golpe fez é o inimigo (resolveDefense).
 * Os contadores (`parries`, `blocks`, `breaks`, `perfects`) sobem a cada evento: o animador e o som
 * comparam com o último valor visto.
 */
export class Guard {
  /** A postura (0 a `postureMax`). */
  posture = 0;
  parries = 0;
  blocks = 0;
  breaks = 0;
  perfects = 0;

  /** Segundos que faltam da janela do aparo. */
  private window = 0;
  /** Segundos desde o último aperto (para o `parryCooldown`). */
  private sincePress = Infinity;
  /** Segundos desde o último golpe bloqueado (a postura só esvazia depois de `postureDelay`). */
  private sinceBlock = Infinity;
  private held = false;
  private able = false;
  private brokenTimer = 0;
  private counterTimer = 0;

  /**
   * Um passo. `held`: o botão está segurado; `pressed`: foi apertado agora (o toque do Input);
   * `canGuard`: o PlayerController deixa (de pé, no chão, sem atacar nem rolar); `still`: parada,
   * a postura esvazia mais rápido.
   */
  fixedUpdate(dt: number, held: boolean, pressed: boolean, canGuard: boolean, still = false): void {
    this.sincePress += dt;
    this.sinceBlock += dt;
    this.window = Math.max(0, this.window - dt);
    this.counterTimer = Math.max(0, this.counterTimer - dt);
    if (this.brokenTimer > 0) {
      this.brokenTimer = Math.max(0, this.brokenTimer - dt);
      if (this.brokenTimer === 0) this.posture = 0;
    }
    this.able = canGuard && this.brokenTimer === 0;
    if (!this.able) {
      this.window = 0;
      this.held = false;
      return;
    }
    if (pressed) {
      if (this.sincePress >= cfg.parryCooldown) this.window = cfg.parryWindow;
      this.sincePress = 0;
    }
    this.held = held;
    if (this.sinceBlock >= cfg.postureDelay && this.posture > 0) {
      const rate = cfg.postureRegen * (still && !this.blocking ? cfg.postureRegenStill : 1);
      this.posture = Math.max(0, this.posture - rate * dt);
    }
  }

  /** Dentro da janela do aparo. */
  get parrying(): boolean {
    return this.able && this.window > 0;
  }

  /** Segurando a guarda depois da janela. */
  get blocking(): boolean {
    return this.able && this.held && this.window === 0;
  }

  /** A guarda está levantada (aparo ou bloqueio): anda devagar, sem correr, lâmina à frente. */
  get raised(): boolean {
    return this.parrying || this.blocking;
  }

  /** Guarda quebrada: atordoada, sem agir. */
  get broken(): boolean {
    return this.brokenTimer > 0;
  }

  /** De 0 a 1, para a barra (player/ui). */
  get postureLevel(): number {
    return this.broken ? 1 : this.posture / cfg.postureMax;
  }

  /** A janela do contra-golpe está aberta. */
  get counterReady(): boolean {
    return this.counterTimer > 0;
  }

  /** O estado para os golpes dos inimigos. `rollT`: progresso do rolamento, null fora dele. */
  defense(facingX: number, facingZ: number, rollT: number | null): NagiDefense {
    return { parrying: this.parrying, blocking: this.blocking, facingX, facingZ, rollT };
  }

  /** Um golpe bloqueado: enche a postura em `damage × postureCost`. Cheia, a guarda quebra. */
  absorb(damage: number): AbsorbResult {
    this.sinceBlock = 0;
    this.blocks++;
    this.posture += damage * cfg.postureCost;
    if (this.posture < cfg.postureMax) return 'held';
    this.posture = cfg.postureMax;
    this.brokenTimer = cfg.guardBreakTime;
    this.window = 0;
    this.held = false;
    this.able = false;
    this.breaks++;
    return 'broken';
  }

  /** Um aparo deu certo: alivia a postura e abre o contra-golpe. */
  parried(): void {
    this.parries++;
    this.posture = Math.max(0, this.posture - cfg.parryRelief);
    this.counterTimer = cfg.counterWindow;
  }

  /** Uma esquiva perfeita: abre o contra-golpe (a câmera lenta é do main.ts). */
  perfectDodge(): void {
    this.perfects++;
    this.counterTimer = cfg.counterWindow;
  }

  /** Gasta a janela do contra-golpe (o ataque que sai é o `riposte`). True se estava aberta. */
  consumeCounter(): boolean {
    if (this.counterTimer <= 0) return false;
    this.counterTimer = 0;
    return true;
  }

  /** Volta ao zero (renascer, trocar de mapa). Os contadores ficam. */
  reset(): void {
    this.posture = 0;
    this.window = 0;
    this.sincePress = Infinity;
    this.sinceBlock = Infinity;
    this.held = false;
    this.able = false;
    this.brokenTimer = 0;
    this.counterTimer = 0;
  }
}
