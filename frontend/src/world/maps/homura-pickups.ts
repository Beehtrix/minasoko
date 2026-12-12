import type { PickupDef } from '../pickups';

/** Segundos até a fonte encher outro copo. */
const SPRING_WATER = 600;

/**
 * Os itens no chão de Homura (world/pickups.ts): copos d'água da fonte termal deixados na beira dela
 * (a fonte fica em x -50, z 34, com uns 12 m de raio).
 */
export const HOMURA_PICKUPS: PickupDef[] = [
  { id: 'fonte-leste', item: 'hot-spring-water', count: 1, at: { x: -34, z: 36 }, respawn: SPRING_WATER },
  { id: 'fonte-sul', item: 'hot-spring-water', count: 1, at: { x: -48, z: 50 }, respawn: SPRING_WATER },
];
