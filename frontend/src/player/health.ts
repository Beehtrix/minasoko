import { healthConfig } from '../data/config';

/** De onde veio o dano (para som, tela e, mais tarde, reação dos inimigos). */
export type DamageSource = 'fall' | 'drown' | 'enemy' | 'debug';

/** Cada pincelada da tela: inteira, pela metade ou apagada. */
export type StrokeState = 'full' | 'half' | 'empty';

/** Quanto vale cada pincelada, em pontos. */
export const POINTS_PER_STROKE = 2;

/** As pinceladas que a tela mostra para `hp` pontos de `max`. */
export function strokes(hp: number, max: number): StrokeState[] {
  const out: StrokeState[] = [];
  for (let i = 0; i < Math.ceil(max / POINTS_PER_STROKE); i++) {
    const left = hp - i * POINTS_PER_STROKE;
    out.push(left >= POINTS_PER_STROKE ? 'full' : left > 0 ? 'half' : 'empty');
  }
  return out;
}

/**
 * A vida da Nagi, em pontos inteiros. Depois de um golpe ela fica invencível por um instante, então
 * dois golpes colados contam como um. Zerar avisa a morte uma vez; só `fill` (o retorno) a desfaz.
 */
export class Health {
  private value: number;
  private iframes = 0;
  private readonly changeListeners: ((hp: number, delta: number, source: DamageSource | null) => void)[] = [];
  private readonly deathListeners: ((source: DamageSource) => void)[] = [];

  constructor(
    readonly max = healthConfig.max,
    current = max,
  ) {
    this.value = clampPoints(current, max);
  }

  get current(): number {
    return this.value;
  }

  get dead(): boolean {
    return this.value <= 0;
  }

  /** Segundos que faltam de invencibilidade. */
  get invulnerable(): number {
    return this.iframes;
  }

  /** Tira `n` pontos. Devolve se pegou (morta ou invencível, não pega). */
  damage(n: number, source: DamageSource): boolean {
    if (n <= 0 || this.dead || this.iframes > 0) return false;
    const before = this.value;
    this.value = clampPoints(before - n, this.max);
    this.iframes = healthConfig.iframes;
    this.emit(this.value - before, source);
    if (this.dead) for (const fn of this.deathListeners) fn(source);
    return true;
  }

  /** Zera a vida de uma vez, mesmo invencível (o vazio, o debug). */
  kill(source: DamageSource): void {
    if (this.dead) return;
    this.iframes = 0;
    this.damage(this.value, source);
  }

  /** Devolve `n` pontos, até o máximo. Morta não se cura: só voltando (`fill`). */
  heal(n: number): void {
    if (n <= 0 || this.dead) return;
    this.set(this.value + n);
  }

  /** Vida cheia (o retorno à lanterna, um jogo novo). */
  fill(): void {
    this.iframes = 0;
    this.set(this.max);
  }

  /** Volta a um valor salvo, sem avisar dano nem morte. */
  restore(hp: number): void {
    this.iframes = 0;
    this.set(hp);
  }

  /** Invencível por `seconds` (ao reaparecer, por exemplo). */
  protect(seconds: number): void {
    this.iframes = Math.max(this.iframes, seconds);
  }

  update(dt: number): void {
    this.iframes = Math.max(0, this.iframes - dt);
  }

  onChange(fn: (hp: number, delta: number, source: DamageSource | null) => void): void {
    this.changeListeners.push(fn);
  }

  onDeath(fn: (source: DamageSource) => void): void {
    this.deathListeners.push(fn);
  }

  private set(hp: number): void {
    const before = this.value;
    this.value = clampPoints(hp, this.max);
    if (this.value !== before) this.emit(this.value - before, null);
  }

  private emit(delta: number, source: DamageSource | null): void {
    for (const fn of this.changeListeners) fn(this.value, delta, source);
  }
}

function clampPoints(hp: number, max: number): number {
  return Math.min(max, Math.max(0, Math.round(hp)));
}
