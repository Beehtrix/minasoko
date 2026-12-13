import * as THREE from 'three';
import { GAME_SCORE, type Score } from '../../core/generative-music';
import { Perlin } from '../../core/noise';
import { gateSite } from '../gates';
import { carveBasin, levelSites, smoothstep, type Basin } from '../site-leveling';
import { distanceToSite, gateLanterns, paperLantern, withPieces, type Site, type SitePiece } from '../village-layout';
import { gradePaths, pathAt, type Path } from '../paths';
import type { MapDefinition, Mood } from './map-definition';
import { HOMURA_PICKUPS } from './homura-pickups';
import { HOMURA_VILLAGERS } from './homura-villagers';

/**
 * Homura, a província do fogo: a encosta sul de um vulcão. O cume fica fora do mapa, ao norte; o
 * chão sobe para ele, de rocha escura e cinza. A vila dos ferreiros fica no patamar do sul, perto
 * do portão que leva a Iwane; acima dela, a meia encosta, a grande fornalha tatara. A oeste, mais
 * embaixo, a fonte termal com o banho; a leste, no alto, o campo de lava, vigiado por uma torre. O
 * santuário da montanha fica bem acima de tudo, com a torre do sino. Lanternas de pedra marcam o
 * caminho seguro.
 *
 * Eixos: x = leste, z = sul, y = cima. Metros.
 */
const SIZE = 640;
const HALF = SIZE / 2;
/** Os portões ficam a esta distância da borda. */
const GATE_Z = HALF - 24;
const land = new Perlin(9041);
/** O cume, fora do mapa. */
const PEAK = { x: 40, z: -430 };

/** A encosta sem as bacias. */
function slopeHeight(x: number, z: number): number {
  const r = Math.hypot(x - PEAK.x, z - PEAK.z);
  const cone = 110 * Math.exp(-r / 240);
  const roll = 3.2 * land.fbm2(x * 0.012, z * 0.012, 4);
  // Derrames antigos: lombadas de ruído "dobrado", mais fortes no alto
  const ridge = 1 - Math.abs(land.fbm2(x * 0.018 + 5, z * 0.018 + 5, 3));
  const flows = 3.2 * ridge * ridge * smoothstep(5, 40, cone);
  return cone + roll + flows + 0.3 * land.fbm2(x * 0.12 + 40, z * 0.12, 2);
}

const LAVA: Basin = { x: 150, z: -120, radius: 42, level: slopeHeight(150, -120) - 2.5, depth: 3 };
const SPRING: Basin = { x: -150, z: 90, radius: 16, level: slopeHeight(-150, 90) - 1.2, depth: 1.5 };

function basinDistance(basin: Basin, x: number, z: number, salt: number): number {
  const wobble = 1 + 0.3 * land.fbm2(x * 0.03 + salt, z * 0.03 + salt * 2, 3);
  return Math.hypot(x - basin.x, z - basin.z) / (basin.radius * wobble);
}
const lavaDistance = (x: number, z: number): number => basinDistance(LAVA, x, z, 3);
const springDistance = (x: number, z: number): number => basinDistance(SPRING, x, z, 17);

function naturalHeight(x: number, z: number): number {
  let h = slopeHeight(x, z);
  h = carveBasin(h, lavaDistance(x, z), LAVA);
  h = carveBasin(h, springDistance(x, z), SPRING);
  // Paredão de pedra na borda: o mapa fecha sem muro invisível
  const ridge = 1 - Math.abs(land.fbm2(x * 0.019 + 5, z * 0.019 + 5, 4));
  h += (9 + 6 * ridge) * smoothstep(HALF - 9.5, HALF - 2.5, Math.max(Math.abs(x), Math.abs(z)));
  return h;
}

/** Tralha da vila, assentada no relevo. */
const prop = (piece: string, dx = 0, dz = 0, dyaw = 0): SitePiece => ({ model: 'village-props', piece, dx, dz, dyaw, ground: [0, 0] });
/** Coisas sagradas de beira de caminho (oratório, jizō). */
const sacred = (piece: string, dx = 0, dz = 0, dyaw = 0): SitePiece => ({ model: 'roadside-shrine', piece, dx, dz, dyaw, ground: [0, 0] });
const smithy = (name: string, x: number, z: number, yaw: number): Site => ({
  name,
  x,
  z,
  yaw,
  halfX: 7,
  halfZ: 6,
  blend: 9,
  pieces: [
    { model: 'smithy', piece: 'smithy' },
    { model: 'smithy', piece: 'quench-trough', dx: 5.9, dz: 2.2, dyaw: Math.PI / 2 },
  ],
});
const smithHouse = (name: string, x: number, z: number, yaw: number, extra: SitePiece[] = []): Site => ({
  name,
  x,
  z,
  yaw,
  halfX: 8,
  halfZ: 7,
  blend: 10,
  pieces: [{ model: 'smith-house', piece: 'smith-house' }, ...extra],
});
/** Um terreno pequeno, só com tralha ou um oratório. */
const yard = (name: string, x: number, z: number, yaw: number, pieces: SitePiece[], half = 3.5): Site => ({
  name,
  x,
  z,
  yaw,
  halfX: half,
  halfZ: half,
  blend: 5,
  pieces,
});
const well = (name: string, x: number, z: number): Site => ({ name, x, z, yaw: 0, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'well', piece: 'well' }] });

/** Uma lanterna de pedra sozinha, marcando o caminho seguro. */
const marker = (name: string, x: number, z: number): Site => ({
  name,
  x,
  z,
  yaw: 0,
  halfX: 1.2,
  halfZ: 1.2,
  blend: 3,
  pieces: [{ model: 'stone-lantern', piece: 'stone-lantern' }],
});

const SITES: Site[] = [
  // A chegada de Iwane: lanternas de papel junto das sentinelas
  withPieces(gateSite('portão do sul', 2, GATE_Z, Math.PI), gateLanterns()),
  // Vila dos ferreiros, no patamar do sul
  smithy('forja de baixo', 44, 196, 2.7),
  smithy('forja de cima', 78, 166, -2.3),
  // Na ronda dos Kawauso da vila: a lanterna de papel na quina da frente
  smithHouse('casa do ferreiro', -12, 204, 2.8, [paperLantern(-5.6, 5.2)]),
  smithHouse('casa da estrada', 58, 230, -2.8),
  smithHouse('casa do mestre', -24, 168, 2.2),
  { name: 'poço', x: 22, z: 178, yaw: 0, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'well', piece: 'well' }] },
  // A meia encosta, de frente para a vila: a grande fornalha
  { name: 'fornalha', x: 18, z: 64, yaw: 0, halfX: 11, halfZ: 9, blend: 12, pieces: [{ model: 'tatara-furnace', piece: 'tatara-furnace' }] },
  // O banho, na beira da fonte termal, virado para ela
  { name: 'banho', x: -116, z: 106, yaw: -1.98, halfX: 8, halfZ: 7, blend: 9, pieces: [{ model: 'spring-bath', piece: 'spring-bath' }] },
  // No alto: o santuário da montanha, com o torii virado para a vila, e a torre do sino
  {
    name: 'santuário da montanha',
    x: -30,
    z: -112,
    yaw: 0,
    halfX: 11,
    halfZ: 11,
    blend: 12,
    pieces: [
      { model: 'fire-shrine', piece: 'fire-shrine' },
      { model: 'torii', piece: 'torii', dz: 9.7 },
      { model: 'stone-lantern', piece: 'stone-lantern', dx: -2.7, dz: 7.3 },
      { model: 'stone-lantern', piece: 'stone-lantern', dx: 2.7, dz: 7.3 },
    ],
  },
  { name: 'torre do sino', x: -64, z: -122, yaw: 0, halfX: 4.5, halfZ: 4.5, blend: 8, pieces: [{ model: 'bell-tower', piece: 'bell-tower' }] },
  // De olho na lava
  { name: 'torre de vigia', x: 104, z: -52, yaw: -0.8, halfX: 4.5, halfZ: 4.5, blend: 8, pieces: [{ model: 'watchtower', piece: 'watchtower' }] },
  // As lanternas do caminho seguro, da fornalha ao santuário
  marker('lanterna da fornalha', 28, 44),
  marker('lanterna da encosta', 6, 0),
  marker('lanterna da cinza', -12, -44),
  marker('lanterna do alto', -24, -82),

  // Aldeia da Cinza: carvoeiros e ferreiros no patamar do sudoeste, dos dois lados da trilha
  smithHouse('casa da cinza', -140, 236, Math.PI, [prop('barrels', 5.4, 1.5, 0.3)]),
  smithHouse('casa do carvão', -160, 236, Math.PI),
  smithHouse('casa do portal', -180, 236, Math.PI, [prop('cart', 5.6, 1, 1.5)]),
  smithHouse('casa do fole velho', -200, 236, Math.PI),
  smithHouse('casa da encruzilhada', -150, 204, 0, [prop('rice-bales', -5.4, 1.5, 0.4)]),
  smithy('forja da cinza', -172, 205, 0),
  smithHouse('casa do martelo', -194, 204, 0, [prop('barrels', 5.4, 1.5, 0.2)]),
  well('poço da cinza', -218, 220),
  yard('pátio da cinza', -124, 204, 0, [prop('barrels', 0, -1.5, 0.3), prop('cart', 0, 2.5, 1.2)]),
  yard('jizōs da cinza', -112, 238, Math.PI, [sacred('jizo-row')], 2.5),

  // Vila da Fonte: duas fileiras de casas a oeste da fonte termal
  smithHouse('casa da fonte', -214, 96, Math.PI / 2, [prop('barrels', -5.4, 1.5, 0.3)]),
  smithHouse('casa do vapor', -214, 116, Math.PI / 2),
  smithHouse('casa da banheira', -214, 156, Math.PI / 2, [prop('rice-bales', -5.4, 1.5, 0.4)]),
  smithHouse('casa da lenha', -176, 106, -Math.PI / 2, [prop('cart', 5.6, 1, 1.5)]),
  smithHouse('casa do balde', -176, 126, -Math.PI / 2),
  smithHouse('casa das toalhas', -176, 146, -Math.PI / 2, [prop('barrels', 5.4, 1.5, 0.2)]),
  well('poço da fonte', -195, 136),
  yard('oratório da fonte', -128, 62, -2.4, [sacred('hokora'), { model: 'stone-lantern', piece: 'stone-lantern', dx: 1.6 }], 2.5),

  // Forjas do Leste: a rua das forjas, a leste da vila
  smithy('forja do leste', 150, 156, 0),
  smithHouse('casa do leste', 172, 156, 0, [prop('barrels', -5.4, 1.5, 0.3)]),
  smithy('forja do rio', 194, 156, 0),
  smithHouse('casa do fole', 160, 184, Math.PI),
  smithy('forja do aço', 182, 185, Math.PI),
  smithHouse('casa da bigorna', 204, 184, Math.PI, [prop('rice-bales', 5.4, 1.5, 0.3)]),
  well('poço do leste', 226, 170),
  yard('pátio do leste', 222, 198, 0, [prop('barrels', 0, -2), prop('cart', 0, 2.2, 1.4)]),

  // Pouso do Alto: as últimas casas antes do santuário, à beira do caminho
  smithHouse('casa do alto', 40, -152, 0.3, [prop('barrels', 5.4, 1.5, 0.3)]),
  smithHouse('casa da encosta', 76, -172, -0.4),
  smithHouse('casa do peregrino', 8, -150, 0.6, [prop('rice-bales', -5.4, 1.5, 0.4)]),
  smithy('forja do alto', 60, -186, -0.1),
  well('poço do alto', 58, -134),
  yard('jizōs do alto', 18, -128, 0.8, [sacred('jizo-row')], 2.5),
  yard('oratório da lava', 84, -84, -0.9, [sacred('hokora'), { model: 'stone-lantern', piece: 'stone-lantern', dx: 1.6 }], 2.5),
];

/** O caminho seguro: da vila à fornalha e ao santuário, e as trilhas para a fonte e a lava. */
export const HOMURA_PATHS: Path[] = [
  { name: 'estrada da vila', width: 2.6, points: [[2, 288], [8, 262], [18, 236], [26, 212], [30, 190]] },
  { name: 'rua dos ferreiros', width: 2.2, points: [[-12, 194], [8, 190], [30, 190], [52, 184], [70, 172]] },
  { name: 'subida da fornalha', width: 2.2, points: [[30, 190], [28, 160], [24, 130], [20, 100], [18, 76]] },
  { name: 'subida do santuário', width: 1.8, points: [[18, 52], [24, 40], [12, 14], [4, -6], [-6, -28], [-16, -54], [-22, -74], [-28, -96]] },
  { name: 'trilha do sino', width: 1.5, points: [[-22, -74], [-44, -96], [-60, -114]] },
  { name: 'trilha da fonte', width: 1.5, points: [[28, 160], [-10, 150], [-50, 136], [-84, 122], [-106, 114]] },
  { name: 'trilha da vigia', width: 1.5, points: [[24, 40], [52, 18], [76, -10], [96, -40], [102, -44]] },
  { name: 'trilha da cinza', width: 1.8, points: [[-12, 194], [-50, 204], [-90, 216], [-120, 220], [-160, 220], [-208, 220]] },
  { name: 'trilha do vapor', width: 1.5, points: [[-106, 114], [-140, 128], [-166, 136], [-195, 136], [-195, 100]] },
  { name: 'rua das forjas do leste', width: 2.2, points: [[70, 172], [110, 170], [140, 170], [180, 170], [216, 170]] },
  { name: 'trilha do pouso do alto', width: 1.5, points: [[-16, -54], [4, -90], [22, -116], [44, -138], [60, -146]] },
];

// Nenhum terreno nem trilha rebaixa a borda das bacias
const keep = (x: number, z: number): number => smoothstep(1.15, 1.5, Math.min(lavaDistance(x, z), springDistance(x, z)));
const leveled = levelSites(naturalHeight, SITES, keep);
const ground = {
  heightAt: gradePaths(leveled.heightAt, HOMURA_PATHS, {
    free: (x, z) => {
      let near = Infinity;
      for (const site of SITES) near = Math.min(near, distanceToSite(site, x, z));
      return smoothstep(1.4, 3.6, near) * keep(x, z);
    },
  }),
  siteHeight: leveled.siteHeight,
};

/** Céu encoberto de cinza, o sol um disco alaranjado baixo, a luz quente e fraca. */
const DAY: Mood = {
  fog: '#5d4d4b',
  zenith: '#2f2b31',
  cloud: '#7d5d52',
  sunDisc: '#ff8f55',
  reflection: '#6d5550',
  sunDir: new THREE.Vector3(0.5, 0.36, 0.62).normalize(),
  sunColor: '#ffb488',
  sunIntensity: 1.7,
  ambientSky: '#8d7d84',
  ambientGround: '#5e3324',
  ambientIntensity: 1.4,
  backdrop: '#ffffff',
  cloudiness: 0.85,
};

/** Escala "in" (ré, mi bemol, sol, lá, si bemol), a mais escura: bordão forte, notas raras. */
const SCORE: Score = {
  ...GAME_SCORE,
  seed: 9041,
  semitones: [0, 1, 5, 7, 8],
  drones: [
    [73.42, 0.05],
    [110, 0.03],
  ],
  koto: { ...GAME_SCORE.koto, center: 4, range: 9, noteGap: [1.1, 1], phraseGap: [7, 8] },
  flute: { ...GAME_SCORE.flute, notes: [3, 5, 7, 8], gap: [13, 8] },
};

export const HOMURA: MapDefinition = {
  id: 'homura',
  name: 'Homura',
  kanji: '焔',
  element: 'fire',
  size: SIZE,
  cells: SIZE / 2,
  heightAt: ground.heightAt,
  siteHeight: ground.siteHeight,
  sites: SITES,
  pickups: HOMURA_PICKUPS,
  villagers: HOMURA_VILLAGERS,
  places: [
    { name: 'Vila dos ferreiros', x: 30, z: 210 },
    { name: 'Fornalha', x: 18, z: 44 },
    { name: 'Lava', x: LAVA.x, z: LAVA.z },
    { name: 'Fonte termal', x: SPRING.x, z: SPRING.z },
    { name: 'Santuário', x: -30, z: -136 },
    { name: 'Aldeia da Cinza', x: -176, z: 216 },
    { name: 'Vila da Fonte', x: -200, z: 120 },
    { name: 'Forjas do Leste', x: 176, z: 170 },
    { name: 'Pouso do Alto', x: 56, z: -160 },
  ],
  trailAt: (x, z) => pathAt(HOMURA_PATHS, x, z),
  paths: HOMURA_PATHS,
  spawnNear: { x: 28, z: 176 },
  clearings: [],
  // Não há mar nem praia: a referência fica abaixo de todo o chão
  seaLevel: 0,
  waters: [
    // Lava: brilha por conta própria, com uma crosta escura onde encosta na pedra
    {
      name: 'lava',
      level: LAVA.level,
      source: { x: LAVA.x, z: LAVA.z },
      covers: (x, z) => lavaDistance(x, z) < 1.2,
      glow: '#ffd27a',
      look: {
        shallow: '#ff8a2a',
        deep: '#d8320e',
        reflect: 0.25,
        deepAt: 1.6,
        waveHeight: 0.05,
        waveLength: 9,
        waveSpeed: 0.12,
        rippleSize: 2.2,
        foam: 0.5,
        foamStrength: 0.95,
        foamColor: '#26130f',
        seed: 9042,
      },
    },
    // Fonte termal: água leitosa, quase parada
    {
      name: 'fonte termal',
      level: SPRING.level,
      source: { x: SPRING.x, z: SPRING.z },
      muddy: true,
      covers: (x, z) => springDistance(x, z) < 1.2,
      look: {
        shallow: '#9fc7bd',
        deep: '#5f9a96',
        reflect: 0.3,
        deepAt: 1.3,
        waveHeight: 0.015,
        waveLength: 7,
        waveSpeed: 0.25,
        rippleSize: 0.9,
        foam: 0.1,
        foamStrength: 0.5,
        seed: 9043,
      },
    },
  ],
  fog: { near: 28, far: 240 },
  mood: { day: DAY, dusk: DAY },
  gates: [{ id: 'sul', site: 'portão do sul', to: { map: 'iwane', gate: 'norte' } }],
  ground: { tint: '#8c8078', grassTo: 'rock', grassKeep: 0.08 },
  rocks: { density: 1.4, salt: 2 },
  grass: { density: 0.6, tall: 0, salt: 2 },
  // Bichos e aves na medida do mapa (seis vezes a área do rascunho)
  birds: { flocks: { crow: 10, kite: 3, sparrow: 0, heron: 0 }, salt: 2 },
  animals: { herds: { deer: 0, fox: 3, tanuki: 0, boar: 4 }, salt: 2 },
  // Lava e fonte termal: os Afogados não nascem aqui
  enemies: { counts: { funayurei: 0, 'nure-onna': 0 }, salt: 2 },
  trees: { density: 0.12, coastal: false, treeline: 30, salt: 2 },
  backdrop: {
    ground: '#4a4040',
    near: '#463c3c',
    far: '#3f383c',
    closed: true,
    // O vulcão, logo ao norte: o cume em brasa
    mount: { x: 40, z: -760, radius: 440, height: 470, rock: '#3b3236', cap: '#e0562a', model: 'mount-fire' },
  },
  score: SCORE,
  wind: 0.35,
};
