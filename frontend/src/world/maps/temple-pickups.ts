import type { PickupDef } from '../pickups';

/**
 * Os itens no chão do Templo dos Sinos Afundados (world/pickups.ts): pouca coisa, e só antes do
 * chefe. O selo de tinta é a recompensa do Abade (enemies/boss-director.ts), não fica aqui.
 */
export const TEMPLE_PICKUPS: PickupDef[] = [
  // Uma oferenda esquecida no altar da sala do recipiente
  { id: 'onigiri-recipiente', item: 'onigiri', count: 1, at: { site: 'sala do recipiente', x: -3.5, z: -4.6 } },
  // Chá de ervas e um onigiri junto da lanterna do patamar, antes do salão
  { id: 'cha-patamar', item: 'herb-tea', count: 1, at: { site: 'patamar do salão', x: -4.5, z: 2 } },
  { id: 'onigiri-patamar', item: 'onigiri', count: 1, at: { site: 'patamar do salão', x: 5, z: -1.5 } },
];
