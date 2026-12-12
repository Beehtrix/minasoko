import type { EnemyKindId } from './enemy-kinds';

/**
 * O jeito de cada tipo de inimigo (docs/design/mechanics.md, "A IA dos inimigos"): o que ele
 * percebe, onde fica numa luta e com o que ataca. A percepção (enemy-senses.ts) lê o cone e o
 * ouvido daqui; o cérebro (enemy-brain.ts), a distância de luta, o rodear e os ataques.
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

  /**
   * Quanto o corpo gira para encará-la em alerta (rad/s). O soldado é lento (a fraqueza dele:
   * rodear e bater por trás funciona); o kawauso vira na hora. Os ataques usam o mesmo giro no
   * preparo (enemyAttackConfig.turn).
   */
  turnRate: number;
  /** Esperando a vez de atacar (já há dois atacando): rodeia a esta distância (m). */
  waitRange: [number, number];
  /**
   * Rodear (andando de lado em volta dela, na distância de luta ou na de espera): a velocidade
   * (m/s; 0 = não rodeia) e o lado preferido (+1 = para a esquerda dele, −1 = direita, 0 = sorteia
   * e troca de vez em quando).
   */
  circleSpeed: number;
  circleSide: -1 | 0 | 1;
  /**
   * Cercar em dupla: com outro do mesmo tipo em alerta perto dela, cada um busca um lado oposto
   * (o ângulo em volta dela, rad, entre os dois). 0 = não cerca.
   */
  flankAngle: number;
  /**
   * Depois do golpe, recua isto (m) antes de voltar à distância de luta. O kawauso já salta para
   * trás dentro do próprio ataque; aqui é o passo a mais que o cérebro dá.
   */
  retreatAfterAttack: number;
  /** Tempo (s) entre o fim de um ataque e o pedido do próximo, sorteado entre os dois. */
  attackRest: [number, number];
  /** Só pede a vez de atacar quando ela está a até isto (m) (o alcance do ataque mais longo). */
  attackReach: number;
  /** Ao entrar em alerta, avisa quem estiver a até isto (m), com linha de visão (o soldado grita longe). */
  callRadius: number;
}

const DEG = Math.PI / 180;

export const TACTICS: Record<EnemyKindId, Tactics> = {
  // Avança firme, mantém o alcance da lança, não corre muito; lento para virar; grita longe
  'kurozumi-soldier': {
    sightRange: 14,
    sightHalfAngle: 45 * DEG,
    hearing: 0.7,
    senseAround: 0,
    seesNearWater: Infinity,
    roams: 'land',
    chaseSpeed: 2.6,
    fightRange: [1.7, 2.4],
    attacks: ['thrust', 'sweep'],
    turnRate: 1.8,
    waitRange: [3, 4],
    circleSpeed: 0.6,
    circleSide: 0,
    flankAngle: 0,
    retreatAfterAttack: 0.4,
    attackRest: [1.2, 2.2],
    attackReach: 3.4,
    callRadius: 18,
  },
  // Corre, rodeia pelo lado, ataca e salta para trás; dois cercam por lados opostos
  kawauso: {
    sightRange: 16,
    sightHalfAngle: 60 * DEG,
    hearing: 1.3,
    senseAround: 0,
    seesNearWater: Infinity,
    roams: 'land',
    chaseSpeed: 4.2,
    fightRange: [2.2, 3.2],
    attacks: ['lunge'],
    turnRate: 7,
    waitRange: [3, 4],
    circleSpeed: 1.8,
    circleSide: 0,
    flankAngle: 150 * DEG,
    retreatAfterAttack: 0.6,
    attackRest: [0.8, 1.6],
    attackReach: 3.3,
    callRadius: 12,
  },
  // Não sai da água funda: segue pela beira de dentro e joga água de longe
  funayurei: {
    sightRange: 12,
    sightHalfAngle: 50 * DEG,
    hearing: 1,
    senseAround: 0,
    seesNearWater: 4,
    roams: 'deep',
    chaseSpeed: 1.4,
    fightRange: [4, 9],
    attacks: ['ladle'],
    turnRate: 2.5,
    waitRange: [5, 9],
    circleSpeed: 0.5,
    circleSide: 0,
    flankAngle: 0,
    retreatAfterAttack: 0,
    attackRest: [1.6, 2.8],
    attackReach: 10,
    callRadius: 12,
  },
  // Não sai do lugar: vira o tronco para a Nagi; chicote com ela perto, bote um pouco mais longe
  'nure-onna': {
    sightRange: 10,
    sightHalfAngle: 70 * DEG,
    hearing: 1,
    senseAround: 8,
    seesNearWater: Infinity,
    roams: 'fixed',
    chaseSpeed: 0,
    fightRange: [0, 3.5],
    attacks: ['tail', 'strike'],
    turnRate: 3,
    waitRange: [0, 3.5],
    circleSpeed: 0,
    circleSide: 0,
    flankAngle: 0,
    retreatAfterAttack: 0,
    attackRest: [1, 2],
    attackReach: 3.5,
    callRadius: 0,
  },
};

export function tacticsOf(id: EnemyKindId): Tactics {
  return TACTICS[id];
}
