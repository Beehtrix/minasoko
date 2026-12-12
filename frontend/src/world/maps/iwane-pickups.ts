import type { PickupDef } from '../pickups';

/** Segundos até os canteiros deixarem mais minério de lado. */
const ORE = 600;

/** Os itens no chão de Iwane (world/pickups.ts): o minério de ferro que os canteiros separam. */
export const IWANE_PICKUPS: PickupDef[] = [
  { id: 'minerio-canteiros', item: 'iron-ore', count: 2, at: { site: 'casa dos canteiros', x: -4, z: 8.5 }, respawn: ORE },
  { id: 'minerio-pedreira', item: 'iron-ore', count: 1, at: { site: 'pedreira', x: -3, z: 8 }, respawn: ORE },
];
