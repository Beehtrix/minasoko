import { maskConfig } from '../data/config';

/** O que pode derrubar a máscara, a cada passo (o main.ts monta). */
export interface MaskWatch {
  /** Correndo (acima da corrida da furtividade). */
  readonly running: boolean;
  readonly rolling: boolean;
  readonly attacking: boolean;
  /** Levou golpe neste passo. */
  readonly hurt: boolean;
  /** A distância (m) do kawauso de pé mais perto que a vê agora (Infinity: nenhum). */
  readonly seenBy: number;
}

/** O que vai no save: se está no rosto e se o primeiro kawauso já deixou a dele. */
export interface MaskState {
  on: boolean;
  dropped: boolean;
}

/** Pôs, tirou, ou caiu sozinha. */
export type MaskEvent = 'on' | 'off' | 'fell';

/** Por que a máscara caiu: correndo, rolando, atacando, apanhando ou encarada de perto. */
export type MaskFall = 'run' | 'roll' | 'attack' | 'hurt' | 'stare';

/**
 * A máscara kawauso (docs/design/mechanics.md, Itens-chave): a Nagi põe e tira pelo inventário (aba
 * de itens-chave, Usar); de longe os kawauso não desconfiam dela (enemies/mask-sense.ts).
 *
 * - Cai ao correr, rolar, atacar ou apanhar, ou quando um kawauso a encara de perto (a até
 *   `maskConfig.stareRange`) por `stareTime` segundos somados. O tempo encarada não zera quando ele
 *   desvia os olhos: vai sendo esquecido devagar (`stareForget`), então passar perto de novo soma.
 * - Caída, volta para a mochila (é item-chave, não se perde) e só dá para pôr de novo depois de
 *   `cooldown` segundos. Tirar por vontade própria não tem espera.
 * - O primeiro kawauso derrubado, se ela ainda não tem uma, deixa a máscara no chão (`dropsFrom`).
 *
 * Pôr e tirar acontecem com o jogo pausado (no inventário): o evento fica guardado e sai no próximo
 * passo fixo, junto com o som, quando o jogo volta.
 */
export class KawausoMask {
  /** No rosto agora. */
  on = false;
  /** Por que caiu da última vez (null: ainda não caiu). */
  lastFall: MaskFall | null = null;
  /** Quanto falta (s) para dar para pôr de novo, depois de cair. */
  private wait = 0;
  /** Quanto tempo (s) um kawauso já a encarou de perto, com esta máscara no rosto. */
  private stared = 0;
  /** Pôs ou tirou no inventário: sai no próximo passo. */
  private pending: MaskEvent | null = null;
  /** Já caiu uma do primeiro kawauso derrubado (uma vez por partida). */
  private dropped = false;

  /** Quanto falta (s) para dar para pôr de novo (0: já dá). */
  get cooldown(): number {
    return this.wait;
  }

  /** Quanto tempo (s) já foi encarada de perto com a máscara no rosto. */
  get stare(): number {
    return this.stared;
  }

  /** Dá para pôr (ou tirar) agora? Tirar sempre dá; pôr, só passada a espera depois da queda. */
  canToggle(): boolean {
    return this.on || this.wait <= 0;
  }

  /** Põe ou tira. Devolve se mudou. */
  toggle(): boolean {
    if (!this.canToggle()) return false;
    this.on = !this.on;
    this.stared = 0;
    // Pôs e tirou de novo antes de voltar ao jogo: só o último conta (o som é do que ficou)
    this.pending = this.on ? 'on' : 'off';
    return true;
  }

  /** Com o jogo pausado (inventário, menu): só a espera para pôr de novo corre, no tempo do quadro. */
  tickWait(dt: number): void {
    this.wait = Math.max(0, this.wait - dt);
  }

  /** Passo fixo: devolve o que aconteceu (ou null). */
  fixedUpdate(dt: number, watch: MaskWatch): MaskEvent | null {
    this.wait = Math.max(0, this.wait - dt);
    const pending = this.pending;
    this.pending = null;
    if (!this.on) return pending;

    const fall = this.fallReason(dt, watch);
    if (!fall) return pending;
    this.on = false;
    this.lastFall = fall;
    this.stared = 0;
    this.wait = maskConfig.cooldown;
    return 'fell';
  }

  /** Um inimigo de `kind` caiu: ele deixa a máscara no chão? (`has`: a Nagi já tem uma) */
  dropsFrom(kind: string, has: boolean): boolean {
    if (kind !== 'kawauso' || has || this.dropped) return false;
    this.dropped = true;
    return true;
  }

  /** Volta ao começo (jogo novo, carregar o save): sem máscara no rosto, sem espera, e o primeiro kawauso volta a deixar uma. */
  reset(): void {
    this.on = false;
    this.lastFall = null;
    this.wait = 0;
    this.stared = 0;
    this.pending = null;
    this.dropped = false;
  }

  /** Para o save: no rosto, e se o primeiro kawauso já deixou a máscara. */
  snapshot(): MaskState {
    return { on: this.on, dropped: this.dropped };
  }

  /**
   * Continuar o jogo salvo: volta como estava, sem a espera nem o olhar acumulado (que não vão no
   * save) e sem som de pôr. `has`: a Nagi tem a máscara na mochila. Sem ela, nada fica no rosto e
   * o primeiro kawauso volta a deixar uma: a que ele largou no chão não vai no save (é item largado,
   * world/pickups.ts), e sem isto um save feito antes de pegá-la a perderia para sempre.
   */
  restore(state: MaskState | null | undefined, has: boolean): void {
    this.reset();
    this.on = !!state?.on && has;
    this.dropped = !!state?.dropped && has;
  }

  /** O que a derruba neste passo, na ordem de quem pesa mais; o olhar do kawauso soma (ou esquece) tempo. */
  private fallReason(dt: number, w: MaskWatch): MaskFall | null {
    if (w.hurt) return 'hurt';
    if (w.attacking) return 'attack';
    if (w.rolling) return 'roll';
    if (w.running) return 'run';
    if (w.seenBy <= maskConfig.stareRange) this.stared += dt;
    else this.stared = Math.max(0, this.stared - maskConfig.stareForget * dt);
    return this.stared >= maskConfig.stareTime - 1e-9 ? 'stare' : null;
  }
}
