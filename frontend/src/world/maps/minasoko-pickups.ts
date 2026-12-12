import type { PickupDef } from '../pickups';
import { CAMP } from '../village-layout';

/** Segundos até o pepino da horta crescer de novo, e até alguém deixar outro onigiri. */
const GROW = 300;
const LUNCH = 600;
/** Até o pescador deixar outra corda, e até o rio trazer outra pérola. */
const ROPE = 600;
const PEARL = 900;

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
  // Um chá de ervas deixado do outro lado do banco da casa de chá
  { id: 'cha-ervas', item: 'herb-tea', count: 1, at: { site: 'casa de chá', x: -1.6, z: 5 }, respawn: LUNCH },
  // Corda de sobra na frente da cabana dos pescadores
  { id: 'corda', item: 'rope', count: 2, at: { site: 'pescadores', x: 1, z: 4.5 }, respawn: ROPE },
  // Pérolas tortas: na areia dos pescadores e na beira do lago, perto do quiosque
  { id: 'perola-praia', item: 'river-pearl', count: 1, at: { site: 'pescadores', x: -5, z: 4.5 }, respawn: PEARL },
  { id: 'perola-lago', item: 'river-pearl', count: 1, at: { site: 'quiosque', x: 2.5, z: 3.5 }, respawn: PEARL },
  // Moedas perdidas (não voltam): na frente da loja, no portão da vila e no armazém
  { id: 'mon-loja', item: 'mon', count: 3, at: { site: 'loja do comerciante', x: -3, z: 7.5 } },
  { id: 'mon-portao', item: 'mon', count: 2, at: { site: 'portão', x: 2, z: 4.5 } },
  { id: 'mon-armazem', item: 'mon', count: 1, at: { site: 'armazém', x: 3, z: 7.5 } },
  // O segredo: um selo de tinta atrás do pagode, onde ninguém passa (não volta)
  { id: 'selo-pagode', item: 'ink-seal', count: 1, at: { site: 'pagode', x: 1.5, z: -8.5 } },
];
