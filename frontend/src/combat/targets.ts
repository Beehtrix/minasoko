import type { AttackId } from '../player/attacks';

/** Um golpe que acertou alguém: quanto tira, para onde empurra e de qual golpe veio. */
export interface Hit {
  /** Pontos de dano. */
  damage: number;
  /** Para onde o golpe empurra, no plano (unitário). */
  dirX: number;
  dirZ: number;
  /** O empurrão (m/s) e quanto dele vai para cima (fração), os mesmos da tabela dos golpes. */
  knockback: number;
  lift: number;
  /** O último golpe do combo (ou o giro, o mergulho): reação maior. */
  finisher: boolean;
  /** Onde a lâmina passou (o centro da esfera do acerto). */
  x: number;
  y: number;
  z: number;
  /** O golpe da Nagi que deu origem (null: outra coisa, uma kunai, o jato). */
  attack: AttackId | null;
}

/**
 * Quem pode levar golpe: os bonecos de treino hoje, os inimigos depois. O corpo é uma cápsula em
 * pé: do chão (`position`) até `height`, com raio `radius`.
 */
export interface CombatTarget {
  /** A base do corpo (os pés), no mundo. */
  readonly position: { readonly x: number; readonly y: number; readonly z: number };
  readonly radius: number;
  readonly height: number;
  /** A trava de mira pode escolher este alvo. */
  readonly lockable: boolean;
  /** Ainda leva golpe (o boneco desmontado não leva, até voltar). */
  readonly alive: boolean;
  /**
   * A trava já posta segue nele mesmo sem levar golpe (o Abade debaixo d'água: some e volta). Sem
   * isto, a trava solta junto com `alive`. Não serve para travar de novo: escolher pede `alive`.
   */
  readonly holdsLock?: boolean;
  /** Recebe o golpe. Devolve se contou (para a pausa, o tranco e o som do acerto). */
  takeHit(hit: Hit): boolean;
  /**
   * O dardo de sono (combat/sleep-dart.ts): dorme por `seconds`, sem alarme, se der (fora do alerta;
   * quem não dorme ignora). `from`: de onde veio o dardo. Devolve se fez efeito.
   */
  sleep?(seconds: number, from: { readonly x: number; readonly z: number }): boolean;
}

/** A esfera (centro, raio) encosta na cápsula em pé de `target`? */
export function sphereTouchesTarget(x: number, y: number, z: number, r: number, target: CombatTarget): boolean {
  const p = target.position;
  const reach = r + target.radius;
  // O eixo da cápsula vai do centro da semiesfera de baixo ao da de cima
  const bottom = p.y + target.radius;
  const top = Math.max(bottom, p.y + target.height - target.radius);
  const cy = Math.min(top, Math.max(bottom, y));
  const dx = x - p.x;
  const dy = y - cy;
  const dz = z - p.z;
  return dx * dx + dy * dy + dz * dz <= reach * reach;
}

/** Todos os alvos de agora (do mapa ou da fase). */
export class CombatTargets {
  private readonly list: CombatTarget[] = [];

  get all(): readonly CombatTarget[] {
    return this.list;
  }

  add(target: CombatTarget): void {
    if (!this.list.includes(target)) this.list.push(target);
  }

  remove(target: CombatTarget): void {
    const i = this.list.indexOf(target);
    if (i >= 0) this.list.splice(i, 1);
  }

  clear(): void {
    this.list.length = 0;
  }

  /** Os alvos vivos que a esfera encosta. */
  overlapSphere(x: number, y: number, z: number, r: number): CombatTarget[] {
    return this.list.filter((t) => t.alive && sphereTouchesTarget(x, y, z, r, t));
  }

  /** Os alvos que a trava de mira pode escolher. */
  lockable(): CombatTarget[] {
    return this.list.filter((t) => t.alive && t.lockable);
  }
}
