import type { NagiStealth } from './enemy-ai';
import type { EnemyKindId } from './enemy-kinds';

/**
 * Quanto o salvo-conduto (tegata) acalma quem vê (multiplica o quanto ele a vê): 1 não acalma. Os
 * soldados Kurozumi a deixam passar andando à vista. (Agente "Salvo-conduto": a implementação.)
 */
export function passFactor(_kind: EnemyKindId, _nagi: NagiStealth, _distance: number): number {
  return 1;
}

/** O passe no mapa de agora: vale até a Nagi bater em alguém; recarregar o mapa devolve. */
export class TegataPass {
  get valid(): boolean {
    return true;
  }

  /** A Nagi acertou um inimigo. */
  onStrike(): void {}

  /** Mapa novo (ou recarregado). */
  reset(): void {}
}
