import type { VillagerPostDef } from '../../villagers/villager-plan';

const HALF = Math.PI / 2;

/*
 * Pontos de trabalho em volta das peças de Iwane, dados no terreno de cada uma (x para a direita da
 * fachada, z para a frente):
 *   casa de pedra   varre na frente, à esquerda da porta, fora do beiral; capina ao lado do
 *                   palheiro (-5,8; 3,5)
 *   varal de arroz  quem ajeita os feixes fica a 1,05 m da frente do varal, virado para ele
 */
const SWEEP = { x: -1.5, z: 5.1 };
const HOE = { x: -8.5, z: 6 };
/** Na frente da porta de uma casa de pedra: onde quem anda pela vila para. */
const DOOR = { x: 0, z: 7 };

/** Quem ajeita o varal de arroz posto em (dx, dz) do terreno, girado `dyaw`. */
const rack = (site: string, dx: number, dz: number, dyaw: number, model: VillagerPostDef['model']): VillagerPostDef => ({
  act: 'tend-rack',
  model,
  at: { site, x: dx + 1.05 * Math.sin(dyaw), z: dz + 1.05 * Math.cos(dyaw) },
  yaw: dyaw + Math.PI,
});
/** Quem tira água do poço, com o balde ao lado. */
const water = (site: string, model: VillagerPostDef['model']): VillagerPostDef => ({ act: 'draw-water', model, at: { site, x: 0, z: 1.6 }, yaw: Math.PI, extra: 'bucket' });

/**
 * A gente de Iwane: lavradores e canteiros. Cada vila tem quem varra, tire água e cuide da roça, e
 * alguém andando pela rua; nos Terraços e no Vau, quem cuida do varal de arroz.
 */
export const IWANE_VILLAGERS: VillagerPostDef[] = [
  // ---- Vila ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do meio', ...SWEEP }, yaw: HALF },
  water('poço', 'villager-woman'),
  // Leva fardos do celeiro até a casa do sul
  { act: 'carry', model: 'villager-man', at: { site: 'celeiro', x: 0, z: 8 }, route: [{ site: 'casa do sul', x: -5.5, z: 6.5 }] },
  // Anda de porta em porta pela rua da vila, com o balde
  { act: 'stroll', model: 'villager-woman', at: { site: 'casa da beira', ...DOOR }, route: [{ site: 'casa do meio', ...DOOR }, { site: 'casa do sul', ...DOOR }], extra: 'bucket' },
  // ---- Pedreira ----
  // Vai e volta da pedreira à casa dos canteiros
  { act: 'stroll', model: 'villager-man', at: { site: 'pedreira', x: -2, z: 9 }, route: [{ site: 'casa dos canteiros', ...DOOR }] },
  // ---- Terraços ----
  rack('eira dos terraços', 0, 0, 0.2, 'villager-woman'),
  water('poço dos terraços', 'villager-man'),
  // ---- Aldeia do Vau ----
  { act: 'hoe', model: 'villager-man', at: { site: 'casa da curva', ...HOE }, yaw: 0.4 },
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do salgueiro', ...SWEEP }, yaw: HALF },
  water('poço do vau', 'villager-woman'),
  rack('eira do vau', 3, 0, 1.5, 'villager-man'),
  // Anda pela viela, entre as duas casas de trás
  { act: 'stroll', model: 'villager-man', at: { site: 'casa de trás', ...DOOR }, route: [{ site: 'casa do fundo', ...DOOR }] },
  // ---- Pouso do Norte ----
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do muro', ...SWEEP }, yaw: HALF },
  water('praça do pouso', 'villager-man'),
  { act: 'hoe', model: 'villager-man', at: { site: 'casa da subida', ...HOE }, yaw: 0.4 },
  // Leva fardos do celeiro até a praça
  { act: 'carry', model: 'villager-man', at: { site: 'celeiro do pouso', x: 0, z: 8 }, route: [{ site: 'praça do pouso', x: 6, z: 4.5 }] },
  // Anda pela rua do pouso, da estalagem à casa do arrieiro, com o balde
  { act: 'stroll', model: 'villager-woman', at: { site: 'casa da estalagem', ...DOOR }, route: [{ site: 'casa do arrieiro', ...DOOR }], extra: 'bucket' },
  // ---- Lavras do Leste ----
  rack('eira do planalto', 0, 5.5, 1.5, 'villager-woman'),
  { act: 'hoe', model: 'villager-man', at: { site: 'casa do planalto', ...HOE }, yaw: 0.4 },
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do vento', ...SWEEP }, yaw: HALF },
];
