import type { PickupDef } from '../pickups';
import { CAMP } from '../village-layout';

/** Segundos até o pepino da horta crescer de novo, e até alguém deixar outro onigiri. */
const GROW = 300;
const LUNCH = 600;
/** Até o pescador deixar outra corda, e até o rio trazer outra pérola. */
const ROPE = 600;
const PEARL = 900;
/** Pedrinhas: a margem e o caminho sempre têm mais, logo. */
const PEBBLES = 300;
/** Ferramentas ninja (fumaça, estrepes, kunai): alguém torna a deixar, mas demora. */
const TOOLS = 1200;
const KUNAI = 900;
/** Os dardos de sono são raros: o esconderijo só se enche de novo depois de uma hora. */
const DARTS = 3600;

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

  // --- Ferramentas ninja (fase 6) ---
  // Pedrinhas, em montes nas margens pedregosas e nos caminhos: a primeira ao lado do acampamento,
  // na beira do lago; a última na estrada do norte, antes da guarda, para distrair os soldados
  { id: 'pedras-acampamento', item: 'pebble', count: 4, at: { x: CAMP.fire.x + 2.6, z: CAMP.fire.z - 1.9 }, respawn: PEBBLES },
  { id: 'pedras-riacho', item: 'pebble', count: 3, at: { site: 'ponte arqueada', x: 2.5, z: 6.5 }, respawn: PEBBLES },
  { id: 'pedras-praia', item: 'pebble', count: 5, at: { site: 'pescadores', x: -8.5, z: 6.5 }, respawn: PEBBLES },
  { id: 'pedras-torii', item: 'pebble', count: 3, at: { site: 'torii do caminho', x: -2, z: 3.2 }, respawn: PEBBLES },
  { id: 'pedras-pouso', item: 'pebble', count: 3, at: { site: 'estábulo', x: 4, z: 8 }, respawn: PEBBLES },
  { id: 'pedras-enseada', item: 'pebble', count: 4, at: { site: 'cabana da enseada', x: -8, z: 6 }, respawn: PEBBLES },
  { id: 'pedras-alagado', item: 'pebble', count: 3, at: { site: 'cabana do alagado', x: -8, z: 2.5 }, respawn: PEBBLES },
  { id: 'pedras-subida', item: 'pebble', count: 4, at: { site: 'torii da subida', x: -3, z: 3.5 }, respawn: PEBBLES },
  { id: 'pedras-guarda', item: 'pebble', count: 3, at: { site: 'armazém da guarda', x: -6, z: 7.5 }, respawn: PEBBLES },
  // Bombas de fumaça no caminho da guarda e do forte: no pouso da subida, entre o armazém da guarda
  // e o muro, e na loja do pouso do norte, logo abaixo do portão do forte
  { id: 'fumaca-subida', item: 'smoke-bomb', count: 1, at: { site: 'estábulo da subida', x: -4, z: 7.5 }, respawn: TOOLS },
  { id: 'fumaca-guarda', item: 'smoke-bomb', count: 1, at: { site: 'armazém da guarda', x: 10, z: 5 }, respawn: TOOLS },
  { id: 'fumaca-forte', item: 'smoke-bomb', count: 2, at: { site: 'loja do comerciante', x: 5, z: 7 }, respawn: TOOLS },
  // Makibishi: estrepes de ferro, na frente das oficinas (a da vila e a da mata)
  { id: 'estrepes-oficina', item: 'makibishi', count: 3, at: { site: 'oficina', x: -4, z: 6.5 }, respawn: TOOLS },
  { id: 'estrepes-mata', item: 'makibishi', count: 3, at: { site: 'oficina da mata', x: -3, z: 6.5 }, respawn: TOOLS },
  // Kunai de treino esquecidas na frente do salão, ao lado do suporte de armas
  { id: 'kunai-salao', item: 'kunai', count: 4, at: { site: 'salão de treino', x: 4, z: 7.5 }, respawn: KUNAI },
  // O esconderijo de um vigia: dardos de sono debaixo da torre da enseada, no fim do mundo a oeste
  { id: 'dardos-enseada', item: 'sleep-dart', count: 3, at: { site: 'torre da enseada', x: 0, z: 0 }, respawn: DARTS },
  // O salvo-conduto, no pátio do quartel da guarda, na frente da porta: à vista dos sentinelas do
  // portão de Iwane, a uns 10 m (não volta)
  { id: 'tegata-quartel', item: 'tegata', count: 1, at: { site: 'quartel da guarda', x: 0, z: 4.8 } },
];
