import type { PickupDef } from '../pickups';
import { CAMP } from '../village-layout';

/** Segundos até o pepino da horta crescer de novo, e até alguém deixar outro onigiri. */
const GROW = 300;
const LUNCH = 600;

/**
 * Os itens no chão de Minasoko (world/pickups.ts). Os pontos seguem o jeito dos aldeões: dentro do
 * terreno de uma casa (x para a direita da fachada, z para a frente) ou no mundo.
 */
export const MINASOKO_PICKUPS: PickupDef[] = [
  // A merenda da Nagi, ao lado de onde ela dormiu: o primeiro item do jogo (não volta)
  { id: 'merenda', item: 'onigiri', count: 1, at: { x: CAMP.seat.x - 0.9, z: CAMP.seat.z + 0.4 } },
  // Pepinos na horta da casa da estrada, ao lado de quem capina
  { id: 'horta-1', item: 'cucumber', count: 1, at: { site: 'casa da estrada', x: -10.6, z: 7.8 }, respawn: GROW },
  { id: 'horta-2', item: 'cucumber', count: 1, at: { site: 'casa da estrada', x: -7.2, z: 8.2 }, respawn: GROW },
  // Esquecido no banco da casa de chá
  { id: 'cha', item: 'onigiri', count: 1, at: { site: 'casa de chá', x: 1.4, z: 5 }, respawn: LUNCH },
  // Na frente do armazém de arroz
  { id: 'armazem', item: 'onigiri', count: 1, at: { site: 'armazém', x: -3.5, z: 7.5 }, respawn: LUNCH },
];
