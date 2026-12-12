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
  private top: number;
  private iframes = 0;
  /** A cura aos poucos (o chá): pontos que faltam e segundos até o próximo. */
  private soothePoints = 0;
  private sootheEvery = 0;
  private sootheClock = 0;
  private readonly changeListeners: ((hp: number, delta: number, source: DamageSource | null) => void)[] = [];
  private readonly deathListeners: ((source: DamageSource) => void)[] = [];

  constructor(max: number = healthConfig.max, current = max) {
    this.top = clampMax(max);
    this.value = clampPoints(current, this.top);
  }

  /** O máximo de pontos: começa em `healthConfig.max` e cresce com os selos de tinta. */
  get max(): number {
    return this.top;
  }

  /**
   * Aumenta o máximo em `points` (até `healthConfig.maxCap`) e cura o que entrou. Devolve quanto
   * aumentou (0 já no teto).
   */
  raiseMax(points: number): number {
    const before = this.top;
    this.top = clampMax(before + Math.max(0, points));
    const grew = this.top - before;
    if (grew > 0) {
      if (this.dead) this.emit(0, null);
      else this.set(this.value + grew);
    }
    return grew;
  }

  /** Volta a um máximo salvo (antes de `restore`), sem curar. */
  restoreMax(max: number): void {
    this.top = clampMax(max);
    this.value = clampPoints(this.value, this.top);
  }

  /** Curando aos poucos agora (um chá por vez). */
  get soothing(): boolean {
    return this.soothePoints > 0;
  }

  /** Cura `points` aos poucos, um ponto a cada `seconds / points`. Morta ou já curando, não. */
  soothe(points: number, seconds: number): boolean {
    if (points <= 0 || this.dead || this.soothing) return false;
    this.soothePoints = Math.floor(points);
    this.sootheEvery = seconds / this.soothePoints;
    this.sootheClock = this.sootheEvery;
    return true;
  }

  get current(): number {
    return this.value;
  }

  /** A vida contando o que o chá ainda vai curar (é o que o jogo salva: o chá bebido não se perde). */
  get promised(): number {
    if (this.dead) return this.value;
    return Math.min(this.top, this.value + this.soothePoints);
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
    this.value = clampPoints(before - n, this.top);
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
    this.soothePoints = 0;
    this.set(this.max);
  }

  /** Volta a um valor salvo, sem avisar dano nem morte. */
  restore(hp: number): void {
    this.iframes = 0;
    this.soothePoints = 0;
    this.set(hp);
  }

  /** Invencível por `seconds` (ao reaparecer, por exemplo). */
  protect(seconds: number): void {
    this.iframes = Math.max(this.iframes, seconds);
  }

  update(dt: number): void {
    this.iframes = Math.max(0, this.iframes - dt);
    if (this.soothePoints <= 0) return;
    // Morrer, ou encher a vida, acaba com o chá
    if (this.dead || this.value >= this.top) {
      this.soothePoints = 0;
      return;
    }
    this.sootheClock -= dt;
    while (this.sootheClock <= 0 && this.soothePoints > 0) {
      this.sootheClock += this.sootheEvery;
      this.soothePoints--;
      this.heal(1);
    }
  }

  onChange(fn: (hp: number, delta: number, source: DamageSource | null) => void): void {
    this.changeListeners.push(fn);
  }

  onDeath(fn: (source: DamageSource) => void): void {
    this.deathListeners.push(fn);
  }

  private set(hp: number): void {
    const before = this.value;
    this.value = clampPoints(hp, this.top);
    if (this.value !== before) this.emit(this.value - before, null);
  }

  private emit(delta: number, source: DamageSource | null): void {
    for (const fn of this.changeListeners) fn(this.value, delta, source);
  }
}

function clampMax(max: number): number {
  return Math.min(healthConfig.maxCap, Math.max(1, Math.round(max)));
}

function clampPoints(hp: number, max: number): number {
  return Math.min(max, Math.max(0, Math.round(hp)));
}
