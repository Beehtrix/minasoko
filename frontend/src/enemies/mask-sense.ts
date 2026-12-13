import type { NagiStealth } from './enemy-ai';
import type { EnemyKindId } from './enemy-kinds';

/**
 * Quanto a máscara kawauso engana quem vê (multiplica o quanto ele a vê): 1 não engana. De longe, os
 * kawauso não desconfiam; de perto, pouco; os outros tipos não são enganados. (Agente "Máscara
 * kawauso": a implementação.)
 */
export function maskFactor(_kind: EnemyKindId, _nagi: NagiStealth, _distance: number): number {
  return 1;
}
