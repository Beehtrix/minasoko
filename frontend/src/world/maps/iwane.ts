import * as THREE from 'three';
import { GAME_SCORE, type Score } from '../../core/generative-music';
import { Perlin } from '../../core/noise';
import { gateSite } from '../gates';
import { carveBasin, levelSites, smoothstep, type Basin } from '../site-leveling';
import { distanceToSite, gateLanterns, paperLantern, withPieces, type Site, type SitePiece } from '../village-layout';
import { gradePaths, pathAt, type Path } from '../paths';
import type { MapDefinition, Mood } from './map-definition';
import { IWANE_PICKUPS } from './iwane-pickups';
import { IWANE_VILLAGERS } from './iwane-villagers';

/**
 * Iwane, a província da terra: um planalto em degraus, os terraços de plantio abandonados, cortado
 * de norte a sul pelo leito seco do rio. O leito é a estrada: liga o portão do sul (Minasoko) ao do
 * norte (Homura). Três núcleos: a vila, no patamar baixo da margem leste, com o moinho parado na
 * beira do leito; a pedreira dos canteiros, no pé do paredão do oeste; e os terraços dos
 * lavradores, no alto do planalto, a noroeste. A torre do cânion vigia tudo do planalto do leste.
 *
 * Eixos: x = leste, z = sul, y = cima. Metros. O leito do rio fica na altura 0.
 */
const SIZE = 640;
const HALF = SIZE / 2;
/** Os portões ficam a esta distância da borda. */
const GATE_Z = HALF - 24;
const land = new Perlin(3107);

/** Por onde o leito do rio passa: o x do meio dele em cada z. */
export function riverX(z: number): number {
  return 55 * land.noise2(z * 0.0045, 4.2) + 20 * Math.sin(z * 0.0095 + 1.3);
}

/** O que sobrou do rio: uma poça de água barrenta no leito, junto da vila. */
const POOL: Basin = { x: riverX(46) + 3.5, z: 46, radius: 8, level: -0.45, depth: 1.25 };

function poolDistance(x: number, z: number): number {
  const wobble = 1 + 0.25 * land.fbm2(x * 0.08 + 3, z * 0.08 + 8, 2);
  return Math.hypot(x - POOL.x, (z - POOL.z) * 0.8) / (POOL.radius * wobble);
}

function naturalHeight(x: number, z: number): number {
  const d = Math.abs(x - riverX(z));

  // Planalto: um relevo largo cortado em degraus de 1,5 m, com o chão de cada degrau plano
  const raw = 16 + 11 * land.fbm2(x * 0.006 + 3, z * 0.006 + 3, 4);
  const STEP = 1.5;
  const t = raw / STEP;
  const terraces = (Math.floor(t) + smoothstep(0.4, 1, t - Math.floor(t))) * STEP + 0.25 * land.fbm2(x * 0.1, z * 0.1 + 50, 2);

  // Cânion: leito plano, um patamar baixo de cada lado (onde ficam a vila e a pedreira) e a subida
  // larga ao planalto
  const edge = d + 9 * land.fbm2(x * 0.02 + 9, z * 0.02, 3);
  const rise = 0.18 * smoothstep(9, 20, edge) + 0.82 * smoothstep(55, 115, edge);
  const bed = 0.3 * land.fbm2(x * 0.07, z * 0.07 + 20, 2) + 0.4 * smoothstep(4, 10, d);
  let h = bed + (terraces - bed) * rise;

  h = carveBasin(h, poolDistance(x, z), POOL);

  // Paredão de pedra na borda: o mapa fecha sem muro invisível
  const ridge = 1 - Math.abs(land.fbm2(x * 0.019 + 5, z * 0.019 + 5, 4));
  h += (10 + 6 * ridge) * smoothstep(HALF - 9.5, HALF - 2.5, Math.max(Math.abs(x), Math.abs(z)));
  return h;
}

/** Um ponto na margem do rio: `side` metros a leste (+) ou a oeste (-) do meio do leito. */
const bank = (z: number, side: number): { x: number; z: number } => ({ x: riverX(z) + side, z });
/** Como `bank`, mas medindo da margem num ponto fixo `cz`: as fileiras de uma vila saem retas. */
const row =
  (cz: number) =>
  (z: number, side: number): { x: number; z: number } => ({ x: riverX(cz) + side, z });
const vau = row(210);
const pouso = row(-216);
const lavras = row(146);
/** Um ponto de trilha a partir de uma posição. */
const on = (p: { x: number; z: number }): readonly [number, number] => [p.x, p.z];
/** O mesmo, como ponto de trilha. */
const at = (z: number, side: number): [number, number] => [riverX(z) + side, z];

/** Para a frente olhar o leito (oeste) ou o leste. */
const WEST = -Math.PI / 2;
const EAST = Math.PI / 2;

/** Tralha da vila, assentada no relevo. */
const prop = (piece: string, dx = 0, dz = 0, dyaw = 0): SitePiece => ({ model: 'village-props', piece, dx, dz, dyaw, ground: [0, 0] });
/** Coisas sagradas de beira de caminho (oratório, jizō). */
const sacred = (piece: string, dx = 0, dz = 0, dyaw = 0): SitePiece => ({ model: 'roadside-shrine', piece, dx, dz, dyaw, ground: [0, 0] });
const stoneHouse = (name: string, p: { x: number; z: number }, yaw: number, extra: SitePiece[] = []): Site => ({
  name,
  ...p,
  yaw,
  halfX: 8,
  halfZ: 7,
  blend: 9,
  pieces: [
    { model: 'stone-house', piece: 'stone-house' },
    // O cercado de pedra encostado na empena da direita
    { model: 'stone-house', piece: 'stone-house-yard', dx: 6, dz: 0, dyaw: Math.PI / 2 },
    ...extra,
  ],
});

/** Um terreno pequeno, só com tralha ou um oratório. */
const yard = (name: string, p: { x: number; z: number }, yaw: number, pieces: SitePiece[], half = 3.5): Site => ({
  name,
  ...p,
  yaw,
  halfX: half,
  halfZ: half,
  blend: 5,
  pieces,
});
const granary = (name: string, p: { x: number; z: number }, yaw: number): Site => ({
  name,
  ...p,
  yaw,
  halfX: 6,
  halfZ: 6,
  blend: 8,
  pieces: [{ model: 'terrace-granary', piece: 'terrace-granary' }],
});
const well = (name: string, p: { x: number; z: number }): Site => ({ name, ...p, yaw: 0, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'well', piece: 'well' }] });

const SITES: Site[] = [
  // Os dois portões têm lanternas de papel junto das sentinelas
  withPieces(gateSite('portão do sul', riverX(GATE_Z), GATE_Z, Math.PI), gateLanterns()),
  withPieces(gateSite('portão do norte', riverX(-GATE_Z), -GATE_Z, 0), gateLanterns()),
  // A vila, no patamar baixo da margem leste, com as fachadas viradas para o leito
  stoneHouse('casa do sul', bank(70, 32), WEST + 0.12),
  stoneHouse('casa do meio', bank(20, 33), WEST - 0.1),
  stoneHouse('casa da beira', bank(-12, 30), WEST + 0.05),
  { name: 'celeiro', ...bank(46, 36), yaw: WEST, halfX: 6, halfZ: 6, blend: 8, pieces: [{ model: 'terrace-granary', piece: 'terrace-granary' }] },
  { name: 'poço', ...bank(44, 22), yaw: 0, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'well', piece: 'well' }] },
  // O moinho na beira do leito: a roda (lado +x da peça) virada para o rio, a porta para o norte
  { name: 'moinho', ...bank(-38, 17), yaw: Math.PI, halfX: 7, halfZ: 6, blend: 8, pieces: [{ model: 'dry-mill', piece: 'dry-mill' }] },
  // A pedreira dos canteiros, no pé do paredão do oeste, de frente para o leito
  { name: 'pedreira', ...bank(-118, -64), yaw: EAST, halfX: 7, halfZ: 6.5, blend: 9, pieces: [
      { model: 'quarry-yard', piece: 'quarry-yard' },
      { model: 'quarry-yard', piece: 'stone-sled', dx: 6, dz: 1.5, dyaw: 0.15 },
    ],
  },
  stoneHouse('casa dos canteiros', bank(-146, -60), EAST - 0.15),
  // Os terraços dos lavradores, no alto do planalto do oeste, mais ao norte
  stoneHouse('casa dos terraços', bank(-206, -100), EAST + 0.2),
  { name: 'celeiro dos terraços', ...bank(-226, -92), yaw: EAST, halfX: 6, halfZ: 6, blend: 8, pieces: [{ model: 'terrace-granary', piece: 'terrace-granary' }] },
  stoneHouse('casa do alto', bank(-184, -120), EAST + 0.3),
  stoneHouse('casa dos degraus', bank(-236, -118), EAST - 0.1),
  yard('eira dos terraços', bank(-172, -102), EAST, [prop('rice-rack', 0, 0, 0.2), prop('haystack', -0.5, -6)], 4.5),
  well('poço dos terraços', bank(-218, -136)),
  // No planalto do leste, de olho no cânion
  { name: 'torre do cânion', ...bank(-70, 84), yaw: WEST, halfX: 5.5, halfZ: 5.5, blend: 9, pieces: [{ model: 'canyon-tower', piece: 'canyon-tower' }] },

  // Aldeia do Vau: duas fileiras de casas na margem oeste, com uma viela entre elas
  stoneHouse('casa do vau', vau(180, -32), EAST, [prop('barrels', -5.5, 2, 0.3)]),
  stoneHouse('casa da curva', vau(200, -32), EAST + 0.05, [prop('haystack', -5.8, 3.5)]),
  stoneHouse('casa do salgueiro', vau(220, -32), EAST - 0.05),
  stoneHouse('casa do barqueiro', vau(240, -32), EAST, [prop('rice-bales', -5.6, 2.5, 0.5)]),
  stoneHouse('casa de trás', vau(190, -54), EAST, [prop('cart', -5.6, 1, 1.4)]),
  stoneHouse('casa do fundo', vau(230, -54), EAST + 0.1),
  well('poço do vau', vau(210, -43)),
  granary('celeiro do vau', vau(258, -40), EAST),
  yard('eira do vau', vau(164, -30), EAST, [prop('haystack', 0, 0), prop('rice-rack', 3, 0, 1.5)]),
  yard('oratório do vau', bank(276, -18), EAST, [sacred('hokora')], 2),

  // Pouso do Norte: a última vila antes do portão de Homura, na margem leste
  stoneHouse('casa do pouso', pouso(-186, 32), WEST, [prop('barrels', -5.5, 2, 0.4)]),
  stoneHouse('casa do muro', pouso(-206, 32), WEST + 0.05),
  stoneHouse('casa da subida', pouso(-226, 32), WEST - 0.05, [prop('haystack', -5.8, 3.5)]),
  stoneHouse('casa da estalagem', pouso(-196, 54), WEST, [prop('rice-bales', -5.6, 2.5, 0.3)]),
  stoneHouse('casa do arrieiro', pouso(-236, 54), WEST + 0.1, [prop('cart', -5.6, 1, 1.4)]),
  // A praça fica na ronda dos Kawauso: a lanterna de papel ilumina o poço
  yard('praça do pouso', pouso(-250, 30), WEST, [{ model: 'well', piece: 'well' }, prop('notice-board', -3.5, 2.5, 0.4), prop('barrels', 3.8, 2.8, 0.3), paperLantern(3.4, -3.4, Math.PI)], 5),
  granary('celeiro do pouso', pouso(-256, 56), WEST),
  yard('jizōs do portão', pouso(-272, 14), WEST, [sacred('jizo-row')], 2.5),

  // Lavras do Leste: casas de lavrador no alto do planalto, ao sul da torre
  stoneHouse('casa do planalto', lavras(126, 122), WEST, [prop('haystack', -5.8, 3.5)]),
  stoneHouse('casa do vento', lavras(146, 122), WEST + 0.05, [prop('barrels', -5.5, 2, 0.3)]),
  stoneHouse('casa da lavra', lavras(166, 122), WEST - 0.05),
  stoneHouse('casa do moinho de mão', lavras(136, 144), WEST, [prop('rice-bales', -5.6, 2.5, 0.4)]),
  stoneHouse('casa do arado', lavras(156, 144), WEST + 0.1, [prop('cart', -5.6, 1, 1.4)]),
  granary('celeiro do planalto', lavras(108, 136), WEST),
  yard('eira do planalto', lavras(180, 140), WEST, [prop('haystack', 0, 0), prop('rice-rack', 0, 5.5, 1.5)], 4.5),
  yard('oratório do planalto', lavras(110, 116), WEST, [sacred('hokora')], 2),

  // Pelo leito: um jizō de cada lado do caminho
  yard('jizō do leito', bank(104, -14), EAST, [sacred('jizo')], 1.6),
  yard('jizō da pedreira', bank(-92, 14), WEST, [sacred('jizo')], 1.6),
];

/** Trilhas que sobem do leito (a estrada) aos núcleos. O leito em si não precisa de trilha. */
export const IWANE_PATHS: Path[] = [
  { name: 'subida da vila', width: 2.2, points: [at(30, 6), at(30, 14), at(32, 22), at(36, 28), at(44, 30), at(62, 30), at(78, 28)] },
  { name: 'rua da vila', width: 1.5, points: [at(36, 28), at(20, 27), at(2, 26), at(-12, 24)] },
  { name: 'trilha do moinho', width: 1.5, points: [at(-12, 24), at(-24, 20), at(-30, 17)] },
  { name: 'trilha da pedreira', width: 1.5, points: [at(-96, -6), at(-104, -20), at(-110, -36), at(-116, -52), at(-118, -56)] },
  { name: 'trilha dos canteiros', width: 1.5, points: [at(-116, -52), at(-132, -54), at(-146, -54)] },
  { name: 'subida dos terraços', width: 1.5, points: [at(-150, -6), at(-164, -24), at(-176, -46), at(-188, -68), at(-198, -86), at(-206, -92)] },
  { name: 'trilha da torre', width: 1.5, points: [at(-20, 26), at(-36, 40), at(-50, 56), at(-60, 70), at(-64, 78)] },
  { name: 'subida do vau', width: 2.2, points: [on(vau(210, -6)), on(vau(210, -16)), on(vau(210, -26)), on(vau(210, -36))] },
  { name: 'rua do vau', width: 1.5, points: [on(vau(174, -43)), on(vau(196, -43)), on(vau(224, -43)), on(vau(250, -43))] },
  { name: 'subida do pouso', width: 2.2, points: [on(pouso(-216, 6)), on(pouso(-216, 16)), on(pouso(-216, 26)), on(pouso(-216, 36)), on(pouso(-216, 43))] },
  { name: 'rua do pouso', width: 1.5, points: [on(pouso(-180, 43)), on(pouso(-200, 43)), on(pouso(-230, 43)), on(pouso(-246, 43)), on(pouso(-252, 38))] },
  { name: 'subida do planalto', width: 1.5, points: [at(96, 8), at(104, 22), at(114, 36), at(126, 50), at(138, 62), at(148, 76), at(154, 92), at(156, 106), at(156, 120), at(156, 133)] },
  { name: 'trilha dos degraus', width: 1.5, points: [at(-206, -92), at(-220, -104), at(-232, -110)] },
];

// Nenhum terreno rebaixa a borda da poça
const leveled = levelSites(naturalHeight, SITES, (x, z) => smoothstep(1.15, 1.5, poolDistance(x, z)));
const ground = {
  heightAt: gradePaths(leveled.heightAt, IWANE_PATHS, {
    free: (x, z) => {
      let near = Infinity;
      for (const site of SITES) near = Math.min(near, distanceToSite(site, x, z));
      return smoothstep(1.4, 3.6, near) * smoothstep(1.15, 1.5, poolDistance(x, z));
    },
  }),
  siteHeight: leveled.siteHeight,
};

/** Sol alto e duro, poeira no ar. */
const DAY: Mood = {
  fog: '#d9c8a2',
  zenith: '#6d93b6',
  cloud: '#f4e8cf',
  sunDisc: '#fff1c4',
  reflection: '#bdb497',
  sunDir: new THREE.Vector3(-0.32, 0.86, 0.4).normalize(),
  sunColor: '#fff0d2',
  sunIntensity: 2.6,
  ambientSky: '#e2d5b6',
  ambientGround: '#8a6f48',
  ambientIntensity: 1.35,
  backdrop: '#ffffff',
  cloudiness: 0.2,
};

/** Escala "ritsu" (ré, mi, sol, lá, dó): mais seca e parada, com o koto à frente e pouca flauta. */
const SCORE: Score = {
  ...GAME_SCORE,
  seed: 3107,
  semitones: [0, 2, 5, 7, 10],
  koto: { ...GAME_SCORE.koto, center: 5, noteGap: [0.95, 0.9], phraseGap: [6, 7] },
  flute: { ...GAME_SCORE.flute, volume: 0.05, gap: [16, 9] },
};

export const IWANE: MapDefinition = {
  id: 'iwane',
  name: 'Iwane',
  kanji: '岩根',
  element: 'earth',
  size: SIZE,
  cells: SIZE / 2,
  heightAt: ground.heightAt,
  siteHeight: ground.siteHeight,
  sites: SITES,
  pickups: IWANE_PICKUPS,
  villagers: IWANE_VILLAGERS,
  places: [
    { name: 'Vila', ...bank(30, 44) },
    { name: 'Leito seco', ...bank(-180, 0) },
    { name: 'Poça do leito', x: POOL.x, z: POOL.z + 12 },
    { name: 'Pedreira', ...bank(-128, -76) },
    { name: 'Terraços', ...bank(-214, -112) },
    { name: 'Torre do cânion', ...bank(-70, 96) },
    { name: 'Aldeia do Vau', ...bank(210, -66) },
    { name: 'Pouso do Norte', ...bank(-212, 66) },
    { name: 'Lavras do Leste', ...bank(150, 132) },
  ],
  trailAt: (x, z) => pathAt(IWANE_PATHS, x, z),
  paths: IWANE_PATHS,
  spawnNear: bank(30, 10),
  clearings: [],
  // O leito do rio é a referência: areia nele, árvores só acima
  seaLevel: 0,
  waters: [
    {
      name: 'poça do leito',
      level: POOL.level,
      source: { x: POOL.x, z: POOL.z },
      muddy: true,
      covers: (x, z) => poolDistance(x, z) < 1.2,
      look: {
        shallow: '#9a8a5c',
        deep: '#5c5236',
        reflect: 0.35,
        deepAt: 1.2,
        waveHeight: 0.012,
        waveLength: 6,
        waveSpeed: 0.2,
        rippleSize: 0.8,
        foam: 0.04,
        foamStrength: 0.25,
        seed: 3108,
      },
    },
  ],
  fog: { near: 40, far: 300 },
  mood: { day: DAY, dusk: DAY },
  gates: [
    { id: 'sul', site: 'portão do sul', to: { map: 'minasoko', gate: 'norte' } },
    { id: 'norte', site: 'portão do norte', to: { map: 'homura', gate: 'sul' } },
  ],
  ground: { tint: '#e6cfa0', grassTo: 'dirt', grassKeep: 0.3 },
  rocks: { density: 1.7, salt: 1 },
  grass: { density: 0.8, tall: 1.4, salt: 1 },
  // Bichos, aves e rondas na medida do mapa (seis vezes a área do rascunho)
  birds: { flocks: { crow: 9, kite: 6, sparrow: 3 }, salt: 1 },
  animals: { herds: { deer: 5, fox: 3, tanuki: 0, boar: 5 }, salt: 1 },
  // Os Kawauso rondam a poça, que fica perto de onde a Nagi aparece: longe dela
  enemies: { counts: { kawauso: 3 }, avoid: [{ ...bank(30, 10), radius: 50 }], salt: 1 },
  trees: { density: 0.45, coastal: false, treeline: 40, salt: 1 },
  backdrop: {
    ground: '#a89263',
    near: '#a38a5e',
    far: '#9a8f86',
    closed: true,
    // Ao norte, longe, a montanha de Homura
    mount: { x: 120, z: -1250, radius: 560, height: 500, rock: '#6a5a58', cap: '#8a3f2c', model: 'mount-fire', haze: 0.45 },
  },
  score: SCORE,
  wind: 0.7,
};
