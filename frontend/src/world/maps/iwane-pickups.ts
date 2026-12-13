import type { PickupDef } from '../pickups';

/** Segundos até os canteiros deixarem mais minério de lado. */
const ORE = 600;
/** Pedrinhas: o leito seco e a pedreira sempre têm mais, logo. */
const PEBBLES = 300;
/** Ferramentas ninja (fumaça, estrepes, kunai): alguém torna a deixar, mas demora. */
const TOOLS = 1200;
const KUNAI = 900;

/** Os itens no chão de Iwane (world/pickups.ts): o minério de ferro que os canteiros separam. */
export const IWANE_PICKUPS: PickupDef[] = [
  { id: 'minerio-canteiros', item: 'iron-ore', count: 2, at: { site: 'casa dos canteiros', x: -4, z: 8.5 }, respawn: ORE },
  { id: 'minerio-pedreira', item: 'iron-ore', count: 1, at: { site: 'pedreira', x: -3, z: 8 }, respawn: ORE },

  // --- Ferramentas ninja (fase 6) ---
  // Pedrinhas: lascas da pedreira, cascalho do leito seco, na eira do vau e no poço dos terraços
  { id: 'pedras-pedreira', item: 'pebble', count: 5, at: { site: 'pedreira', x: 2, z: 8.5 }, respawn: PEBBLES },
  { id: 'pedras-leito', item: 'pebble', count: 4, at: { site: 'jizō do leito', x: 2.5, z: 1.5 }, respawn: PEBBLES },
  { id: 'pedras-vau', item: 'pebble', count: 3, at: { site: 'eira do vau', x: 0, z: 5 }, respawn: PEBBLES },
  { id: 'pedras-terracos', item: 'pebble', count: 3, at: { site: 'poço dos terraços', x: 3.5, z: 2 }, respawn: PEBBLES },
  // Bombas de fumaça perto dos dois portões, onde ficam os sentinelas
  { id: 'fumaca-portao-sul', item: 'smoke-bomb', count: 1, at: { site: 'oratório do vau', x: 0, z: 3.5 }, respawn: TOOLS },
  { id: 'fumaca-portao-norte', item: 'smoke-bomb', count: 1, at: { site: 'jizōs do portão', x: 2.5, z: 3 }, respawn: TOOLS },
  // Makibishi: na praça do pouso, onde os arrieiros param, e na frente da casa do vau
  { id: 'estrepes-praca', item: 'makibishi', count: 2, at: { site: 'praça do pouso', x: -3, z: 4.5 }, respawn: TOOLS },
  { id: 'estrepes-vau', item: 'makibishi', count: 2, at: { site: 'casa do vau', x: -3, z: 8.5 }, respawn: TOOLS },
  // Kunai deixadas ao pé da torre do cânion, a vigia do clã
  { id: 'kunai-torre', item: 'kunai', count: 4, at: { site: 'torre do cânion', x: 3, z: 7 }, respawn: KUNAI },
];
