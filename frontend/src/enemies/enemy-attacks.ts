import type * as THREE from 'three';
import type { Figure } from '../characters/figure';
import type { EnemyStrike, NagiStealth } from './enemy-ai';
import type { EnemyKind } from './enemy-kinds';

/** O corpo de quem ataca. */
export interface AttackBody {
  readonly kind: EnemyKind;
  readonly position: THREE.Vector3;
  facing: number;
}

/**
 * Os ataques de um inimigo (docs/design/mechanics.md, "A IA dos inimigos"): preparo com aviso,
 * o golpe e a recuperação; o acerto na Nagi vira `EnemyStrike`. (Provisório: não ataca.)
 */
export class EnemyAttacks {
  /** O ataque em curso (id), ou null. */
  current: string | null = null;
  /** O aviso do preparo, de 0 a 1 (o brilho vermelho). */
  telegraph = 0;

  constructor(readonly kind: EnemyKind) {}

  get busy(): boolean {
    return this.current !== null;
  }

  /** Começa um ataque (`id` de Tactics.attacks). Devolve se começou. */
  start(_id: string, _body: AttackBody): boolean {
    return false;
  }

  /** Para o ataque em curso (apanhou, caiu). */
  cancel(): void {
    this.current = null;
    this.telegraph = 0;
  }

  /** Passo fixo: avança o ataque; devolve os golpes que pegaram a Nagi. */
  fixedUpdate(_dt: number, _body: AttackBody, _nagi: NagiStealth | null): EnemyStrike[] {
    return [];
  }

  /** A pose do ataque, por cima das outras. */
  pose(_figure: Figure): void {}
}
