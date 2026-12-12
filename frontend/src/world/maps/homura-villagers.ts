import type { VillagerPostDef } from '../../villagers/villager-plan';

const HALF = Math.PI / 2;

/*
 * Pontos de trabalho em volta das peças de Homura, dados no terreno de cada uma (x para a direita da
 * fachada, z para a frente):
 *   casa do ferreiro  varre na frente, à direita da porta, fora do beiral
 *   forja             a boca da oficina, onde se descarrega o carvão
 */
const SWEEP = { x: 2, z: 5.1 };
const FORGE = { x: 0, z: 7 };

/** Quem tira água do poço, com o balde ao lado. */
const water = (site: string, model: VillagerPostDef['model']): VillagerPostDef => ({ act: 'draw-water', model, at: { site, x: 0, z: 1.6 }, yaw: Math.PI, extra: 'bucket' });

/**
 * A gente de Homura: ferreiros e carvoeiros. Cada vila tem quem varra a cinza da porta e tire água,
 * e alguém andando pela rua; nas maiores, quem leva o carvão até a forja.
 */
export const HOMURA_VILLAGERS: VillagerPostDef[] = [
  // ---- Vila dos ferreiros ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do ferreiro', ...SWEEP }, yaw: HALF },
  water('poço', 'villager-woman'),
  // Leva carvão de uma forja à outra
  { act: 'carry', model: 'villager-man', at: { site: 'forja de baixo', ...FORGE }, route: [{ site: 'forja de cima', ...FORGE }] },
  // Anda pela rua dos ferreiros, de uma ponta à outra
  { act: 'stroll', model: 'villager-man', at: { x: -8, z: 193 }, route: [{ x: 30, z: 189 }, { x: 66, z: 175 }] },
  // ---- Aldeia da Cinza ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do carvão', ...SWEEP }, yaw: HALF },
  water('poço da cinza', 'villager-man'),
  // Leva carvão do pátio até a forja
  { act: 'carry', model: 'villager-man', at: { site: 'pátio da cinza', x: 3, z: 2.5 }, route: [{ site: 'forja da cinza', ...FORGE }] },
  // Anda pela trilha, entre as duas fileiras de casas, com o balde
  { act: 'stroll', model: 'villager-woman', at: { x: -126, z: 220 }, route: [{ x: -164, z: 220 }, { x: -204, z: 220 }], extra: 'bucket' },
  // ---- Vila da Fonte ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do vapor', ...SWEEP }, yaw: HALF },
  water('poço da fonte', 'villager-woman'),
  // Anda pela viela, entre as duas fileiras de casas
  { act: 'stroll', model: 'villager-man', at: { x: -195, z: 100 }, route: [{ x: -195, z: 152 }] },
  // ---- Forjas do Leste ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do leste', ...SWEEP }, yaw: HALF },
  water('poço do leste', 'villager-man'),
  // Anda pela rua das forjas, de uma ponta à outra
  { act: 'stroll', model: 'villager-man', at: { x: 142, z: 170 }, route: [{ x: 178, z: 170 }, { x: 212, z: 170 }] },
  // ---- Pouso do Alto ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do alto', ...SWEEP }, yaw: HALF },
  water('poço do alto', 'villager-man'),
];
