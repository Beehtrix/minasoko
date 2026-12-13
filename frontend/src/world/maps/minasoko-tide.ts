import type { FloaterSpot } from '../floaters';

/**
 * O que boia em Minasoko (world/floaters.ts): restos de barco e de carga no Alagado, perto do píer
 * da cabana e na enseada do poente. Na maré baixa, quem está no Alagado assenta no lodo.
 */
export const MINASOKO_FLOATERS: FloaterSpot[] = [
  // Alagado: dos dois lados do banco de areia e mais para dentro
  { piece: 'flotsam-raft', x: 212, z: -33.5, yaw: 0.4, leash: 3 },
  { piece: 'flotsam-plank', x: 217, z: -21.5, yaw: 1.2, leash: 4 },
  { piece: 'flotsam-barrel', x: 231, z: -40, yaw: 2.1 },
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
