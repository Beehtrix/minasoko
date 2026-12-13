import type { FloaterSpot } from '../floaters';

/**
 * O que boia em Minasoko (world/floaters.ts): restos de barco e de carga no Alagado, perto do píer
 * da cabana e na enseada do poente. Na maré baixa, quem está no raso do Alagado assenta no lodo; nos
 * canais dos bancos e nos fossos, continua boiando (é assim que se lê, de longe, onde não dá pé).
 *
 * Fase 8: 12 → 14. O 2º banco e a ilhota do templo não tinham nada, e do alto do sino o caminho
 * terminava "no vazio". Uma tábua no fosso, ao lado do 2º banco, e um barril no fosso do templo
 * (como o do fosso do porão) boiam até na baixa e marcam o caminho estreito até a porta. Os dois
 * ficam a 6 m ou mais do banco, com corda curta: nunca encalham em cima dele.
 */
export const MINASOKO_FLOATERS: FloaterSpot[] = [
  // Alagado: dos dois lados do banco de areia (a jangada no canal sul, a tábua no norte) e mais para dentro
  { piece: 'flotsam-raft', x: 212, z: -33.5, yaw: 0.4, leash: 3 },
  // leash 4 → 3 (fase 8): com 4 m ela chegava à beira do topo do banco e podia encalhar nele na vazante
  { piece: 'flotsam-plank', x: 217, z: -21.5, yaw: 1.2, leash: 3 },
  // No fosso do porão: boia até na baixa
  { piece: 'flotsam-barrel', x: 231, z: -40, yaw: 2.1 },
  // No fosso, ao norte do 2º banco, e no fosso do templo, ao sul da ilhota (fase 8)
  { piece: 'flotsam-plank', x: 252.5, z: -23, yaw: 2.4, leash: 2 },
  { piece: 'flotsam-barrel', x: 264, z: -40, yaw: 0.3, leash: 2.5 },
  // Mais para dentro do Alagado, no raso: assentam no lodo na baixa
  { piece: 'flotsam-crate', x: 246, z: -10, yaw: 0.7 },
  { piece: 'flotsam-float', x: 252, z: 2, yaw: 0 },
  // Junto do píer da cabana do alagado
  { piece: 'flotsam-barrel', x: 206, z: 25, yaw: 0.9, leash: 4 },
  { piece: 'flotsam-float', x: 209.5, z: 34, yaw: 2.6, leash: 4 },
  // Enseada do poente e a casa de barcos
  { piece: 'flotsam-raft', x: -231, z: 90, yaw: -0.5 },
  { piece: 'flotsam-barrel', x: -214, z: 88, yaw: 1.4 },
  { piece: 'flotsam-plank', x: -238, z: 93, yaw: 0.2 },
  { piece: 'flotsam-float', x: -221, z: 97, yaw: 0 },
  { piece: 'flotsam-crate', x: -202, z: 90, yaw: 0.5 },
];
