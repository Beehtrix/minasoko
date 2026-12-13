import type { PickupDef } from '../pickups';

/** Segundos até a fonte encher outro copo. */
const SPRING_WATER = 600;
/** Pedrinhas: cascalho de cinza sempre há mais, logo. */
const PEBBLES = 300;
/** Ferramentas ninja (fumaça, estrepes, kunai): alguém torna a deixar, mas demora. */
const TOOLS = 1200;
const KUNAI = 900;

/**
 * Os itens no chão de Homura (world/pickups.ts): copos d'água da fonte termal deixados na beira dela
 * (a fonte fica em x -150, z 90, com uns 16 m de raio).
 */
export const HOMURA_PICKUPS: PickupDef[] = [
  { id: 'fonte-leste', item: 'hot-spring-water', count: 1, at: { x: -124, z: 76 }, respawn: SPRING_WATER },
  { id: 'fonte-sul', item: 'hot-spring-water', count: 1, at: { x: -166, z: 118 }, respawn: SPRING_WATER },

  // --- Ferramentas ninja (fase 6) ---
  // Pedrinhas: cascalho na subida do santuário, ao lado do poço da vila, na beira do banho e no
  // poço das forjas do leste
  { id: 'pedras-cinza', item: 'pebble', count: 4, at: { site: 'lanterna da cinza', x: 1.8, z: 1.5 }, respawn: PEBBLES },
  { id: 'pedras-poco', item: 'pebble', count: 3, at: { site: 'poço', x: 3.5, z: 3 }, respawn: PEBBLES },
  { id: 'pedras-banho', item: 'pebble', count: 3, at: { site: 'banho', x: -6, z: 9 }, respawn: PEBBLES },
  { id: 'pedras-leste', item: 'pebble', count: 3, at: { site: 'poço do leste', x: 3.5, z: -2 }, respawn: PEBBLES },
  // Bombas de fumaça ao pé da torre de vigia, no caminho da lava
  { id: 'fumaca-vigia', item: 'smoke-bomb', count: 2, at: { site: 'torre de vigia', x: 3, z: 6 }, respawn: TOOLS },
  // Makibishi: os ferreiros forjam os estrepes; sobram na frente da forja de cima e da forja da cinza
  { id: 'estrepes-forja-cima', item: 'makibishi', count: 2, at: { site: 'forja de cima', x: -4, z: 7 }, respawn: TOOLS },
  { id: 'estrepes-forja-cinza', item: 'makibishi', count: 2, at: { site: 'forja da cinza', x: -4, z: 7 }, respawn: TOOLS },
  // Kunai recém-forjadas na frente da forja de baixo
  { id: 'kunai-forja', item: 'kunai', count: 4, at: { site: 'forja de baixo', x: 3, z: 7.5 }, respawn: KUNAI },
];
