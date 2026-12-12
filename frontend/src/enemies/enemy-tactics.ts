import type { EnemyKindId } from './enemy-kinds';

/**
 * O jeito de cada tipo de inimigo (docs/design/mechanics.md, "A IA dos inimigos"): o que ele
 * percebe, onde fica numa luta e com o que ataca. A percepção (enemy-senses.ts) lê o cone e o
 * ouvido daqui; o cérebro (enemy-brain.ts), a distância de luta e os ataques.
 */
export interface Tactics {
  /** Até onde vê (m) e o meio-ângulo do cone (rad), em volta de para onde a cabeça aponta. */
  sightRange: number;
  sightHalfAngle: number;
  /** Quanto ouve (multiplica o raio dos ruídos; 1 = normal). */
  hearing: number;
  /** Sente quem chega a esta distância (m) mesmo por trás (a nure-onna); 0 = não. */
  senseAround: number;
  /** Só vê a Nagi quando ela está a até isto (m) da água (o funayūrei); Infinity = sempre. */
  seesNearWater: number;
  /** Onde pode ir em alerta: 'land' (anda no seco), 'deep' (só na água funda), 'fixed' (não sai do lugar). */
  roams: 'land' | 'deep' | 'fixed';
  /** Velocidade correndo em alerta (m/s). */
  chaseSpeed: number;
  /** Distância de luta (m): fica entre a menor e a maior, de frente para ela. */
  fightRange: [number, number];
  /** Os ataques dele (ids em enemy-attacks.ts). */
  attacks: readonly string[];
}

const DEG = Math.PI / 180;

export const TACTICS: Record<EnemyKindId, Tactics> = {
  'kurozumi-soldier': { sightRange: 14, sightHalfAngle: 45 * DEG, hearing: 0.7, senseAround: 0, seesNearWater: Infinity, roams: 'land', chaseSpeed: 2.6, fightRange: [1.6, 2.3], attacks: ['thrust', 'sweep'] },
  kawauso: { sightRange: 16, sightHalfAngle: 60 * DEG, hearing: 1.3, senseAround: 0, seesNearWater: Infinity, roams: 'land', chaseSpeed: 4.2, fightRange: [1.2, 3], attacks: ['lunge'] },
  funayurei: { sightRange: 12, sightHalfAngle: 50 * DEG, hearing: 1, senseAround: 0, seesNearWater: 4, roams: 'deep', chaseSpeed: 1.4, fightRange: [4, 9], attacks: ['ladle'] },
  'nure-onna': { sightRange: 10, sightHalfAngle: 70 * DEG, hearing: 1, senseAround: 8, seesNearWater: Infinity, roams: 'fixed', chaseSpeed: 0, fightRange: [0, 3.5], attacks: ['tail', 'strike'] },
};

export function tacticsOf(id: EnemyKindId): Tactics {
  return TACTICS[id];
}
