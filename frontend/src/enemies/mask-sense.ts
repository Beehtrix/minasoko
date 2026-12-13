import { maskConfig } from '../data/config';
import type { NagiStealth } from './enemy-ai';
import type { EnemyKindId } from './enemy-kinds';

/**
 * Quanto a máscara kawauso engana quem vê (multiplica o quanto ele a vê): 1 não engana. Só os kawauso
 * se enganam, e só com a máscara no rosto (`nagi.masked`): além de `maskConfig.farRange` m não a veem
 * (nem desconfiam: 0); mais perto, a veem pouco (`nearSight`: a suspeita sobe devagar). Os soldados, o
 * funayūrei e a nure-onna não são enganados (1).
 */
export function maskFactor(kind: EnemyKindId, nagi: NagiStealth, distance: number): number {
  if (kind !== 'kawauso' || !nagi.masked) return 1;
  return distance > maskConfig.farRange ? 0 : maskConfig.nearSight;
}
