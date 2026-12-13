import { MINASOKO_FLOATERS } from './minasoko-tide';
import * as THREE from 'three';
import { palette } from '../../data/palette';
import { MINASOKO_TREES } from '../forest';
import { LAKE, MARSH, POND, SEA_LEVEL, WEST_STREAM_CHANNEL, WORLD_BOUNDS, WORLD_CENTER, WORLD_SIZE, lakeDistance, pondDistance, siteHeight, terrainHeight } from '../terrain-shape';
import { NORTH_GATE } from '../road-north';
import { CAMP, FORT, OUTSKIRTS, SITES, VILLAGE_CENTER } from '../village-layout';
import { PATHS, villageTrailAt } from '../village-paths';
import type { MapDefinition, Mood, WaterBody } from './map-definition';
import { MINASOKO_VILLAGERS } from './minasoko-villagers';
import { MINASOKO_PICKUPS } from './minasoko-pickups';
import { TEMPLE_ISLET } from '../tide-flats';

const FOG_COLOR = '#b7c6cf';

/** Sol de fim de tarde, a sudoeste. */
const DAY: Mood = {
  fog: FOG_COLOR,
  zenith: '#4f7fb8',
  cloud: '#f1ece2',
  sunDisc: '#ffe2ae',
  reflection: '#8eaecb',
  sunDir: new THREE.Vector3(-0.6, 0.58, 0.5).normalize(),
  sunColor: '#ffe6c0',
  sunIntensity: 2.2,
  ambientSky: '#c3d3e8',
  ambientGround: '#7a735c',
  ambientIntensity: 1.45,
  backdrop: '#ffffff',
  cloudiness: 0.45,
};

/** Crepúsculo: o sol baixo a oeste, o horizonte cor de caqui e o alto do céu já índigo. */
const DUSK: Mood = {
  fog: '#c98f72',
  zenith: palette.nightSky,
  cloud: '#e9a98c',
  sunDisc: '#ffb070',
  reflection: '#b58a86',
  sunDir: new THREE.Vector3(-0.9, 0.2, 0.38).normalize(),
  sunColor: '#ff9d5c',
  sunIntensity: 1.5,
  ambientSky: '#77709f',
  ambientGround: '#4b3f3a',
  ambientIntensity: 0.85,
  backdrop: '#d9a08c',
  cloudiness: 0.55,
};

/**
 * Minasoko, a província da água: vale fechado por colinas verdes, lago numa bacia, vila entre o
 * lago e a praia, santuário e pagode no morro a leste, mar ao sul. O relevo está em
 * terrain-shape.ts e as construções em village-layout.ts.
 */
export const MINASOKO: MapDefinition = {
  id: 'minasoko',
  name: 'Minasoko',
  kanji: '水底',
  element: 'water',
  size: WORLD_SIZE,
  cells: WORLD_SIZE / 2,
  center: WORLD_CENTER,
  heightAt: terrainHeight,
  siteHeight,
  sites: SITES,
  places: [
    { name: 'Vila', x: 18, z: 29 },
    { name: 'Pescadores', x: -46, z: 49 },
    { name: 'Ponta oeste', x: -66, z: 9 },
    { name: 'Oficinas', x: 76, z: 12 },
    { name: 'Morro sagrado', x: 56, z: -22 },
    { name: 'Lago', x: LAKE.x, z: LAKE.z },
    { name: 'Acampamento', x: CAMP.fire.x - 2, z: CAMP.fire.z - 7 },
    { name: 'Pouso do norte', x: 12, z: -64 },
    { name: 'Forte', x: FORT.x, z: FORT.z - 23 },
    { name: 'Mar', x: -10, z: 100 },
    { name: 'Terras altas', x: -110, z: -380 },
    { name: 'Nascente', x: POND.x, z: POND.z },
    { name: 'Aldeia da Nascente', x: OUTSKIRTS.spring.x + 14, z: OUTSKIRTS.spring.z - 22 },
    { name: 'Pouso da Subida', x: OUTSKIRTS.rest.x + 34, z: OUTSKIRTS.rest.z },
    { name: 'Santuário da Mata', x: OUTSKIRTS.grove.x + 6, z: OUTSKIRTS.grove.z - 18 },
    { name: 'Carvoaria', x: OUTSKIRTS.charcoal.x - 26, z: OUTSKIRTS.charcoal.z + 14 },
    { name: 'Guarda do Portão', x: OUTSKIRTS.guard.x - 46, z: OUTSKIRTS.guard.z + 6 },
    { name: 'Sítio do Poente', x: OUTSKIRTS.farm.x, z: OUTSKIRTS.farm.z - 26 },
    { name: 'Enseada do Poente', x: OUTSKIRTS.cove.x, z: OUTSKIRTS.cove.z - 14 },
    { name: 'Beira do Alagado', x: OUTSKIRTS.marsh.x - 34, z: OUTSKIRTS.marsh.z + 26 },
    { name: 'Portão de Iwane', x: NORTH_GATE.x + 26, z: NORTH_GATE.z + 12 },
    { name: 'Colinas do poente', x: -200, z: -130 },
    { name: 'Alagado', x: MARSH.west + 75, z: 20 },
    { name: 'Templo afundado', x: TEMPLE_ISLET.x - 2, z: TEMPLE_ISLET.z - 14 },
  ],
  trailAt: villageTrailAt,
  paths: PATHS,
  spawnNear: VILLAGE_CENTER,
  clearings: [{ x: CAMP.fire.x, z: CAMP.fire.z, radius: CAMP.clearing }],
  seaLevel: SEA_LEVEL,
  waters: [
    // Lago: azul-esverdeado e calmo, numa bacia acima do mar
    {
      name: 'lago',
      level: LAKE.level,
      source: { x: LAKE.x, z: LAKE.z },
      muddy: true,
      covers: (x, z) => lakeDistance(x, z) < 1.2,
      look: {
        shallow: '#4d8f7f',
        deep: '#1f4a4c',
        reflect: 0.4,
        deepAt: 2.4,
        waveHeight: 0.03,
        waveLength: 10,
        waveSpeed: 0.3,
        rippleSize: 1.0,
        foam: 0.05,
        foamStrength: 0.3,
        seed: 777,
      },
    },
    // Lagoa da nascente, nas terras altas: fria e escura
    {
      name: 'nascente',
      level: POND.level,
      source: { x: POND.x, z: POND.z },
      muddy: true,
      covers: (x, z) => pondDistance(x, z) < 1.2,
      look: {
        shallow: '#4a8a86',
        deep: '#1c4450',
        reflect: 0.45,
        deepAt: 2,
        waveHeight: 0.02,
        waveLength: 8,
        waveSpeed: 0.3,
        rippleSize: 0.9,
        foam: 0.04,
        foamStrength: 0.25,
        seed: 778,
      },
    },
    // Riacho do oeste: um poço por degrau, cada um um palmo abaixo do anterior (o último é a foz,
    // onde entra o mar)
    ...WEST_STREAM_CHANNEL.pools.map(
      (pool, i): WaterBody => ({
        name: `riacho ${i + 1}`,
        level: pool.level,
        source: pool.source,
        covers: (x, z) => WEST_STREAM_CHANNEL.poolAt(x, z) === i,
        look: {
          shallow: '#5a9a86',
          deep: '#2a5a55',
          reflect: 0.35,
          deepAt: 1.2,
          waveHeight: 0.01,
          waveLength: 6,
          waveSpeed: 0.6,
          rippleSize: 0.6,
          foam: 0.03,
          foamStrength: 0.15,
          seed: 900 + i,
        },
      }),
    ),
    // Mar: índigo, com ondas que lavam a praia
    {
      name: 'mar',
      level: SEA_LEVEL,
      source: { x: 0, z: WORLD_BOUNDS.maxZ - 4 },
      open: true,
      // A maré: o alcance é o da alta, medido a partir do sul (os buracos de dentro não enchem)
      tidal: true,
      look: {
        shallow: '#3f8f93',
        deep: '#1d3558',
        reflect: 0.6,
        deepAt: 3.2,
        waveHeight: 0.14,
        waveLength: 22,
        waveSpeed: 0.4,
        foam: 0.2,
        horizon: 900,
        seed: 4242,
      },
    },
  ],
  streams: [WEST_STREAM_CHANNEL],
  fog: { near: 45, far: 330 },
  // O monte nevado, bem para lá das terras altas
  backdrop: { mount: { x: -340, z: -1750, radius: 860, height: 760, model: 'mount-snow' } },
  mood: { day: DAY, dusk: DUSK },
  trees: MINASOKO_TREES,
  gates: [
    { id: 'norte', site: 'portão do norte', to: { map: 'iwane', gate: 'sul' } },
    // O portão afundado na ilhota do fim do 2º banco de areia: trancado até a chave do porão
    { id: 'templo', site: 'portão do templo afundado', kind: 'door', lock: { item: 'temple-key', key: 'minasoko/templo/porta' }, to: { map: 'templo', gate: 'entrada' } },
  ],
  // O lago é a casa do Mogu e o fundo da tela de início: os Afogados ficam no mar
  // (o mapa é grande: mais Afogados do que o padrão, espalhados pelo mar e pelo alagado)
  enemies: { avoid: [{ x: LAKE.x, z: LAKE.z, radius: LAKE.radius + 14 }], counts: { funayurei: 4, 'nure-onna': 3 } },
  // Bichos e aves na medida do mapa: o vale continua povoado e a terra em volta não fica vazia
  animals: { herds: { deer: 8, fox: 5, tanuki: 5, boar: 6 } },
  birds: { flocks: { crow: 14, heron: 6, sparrow: 7, kite: 4 } },
  // Carpas selvagens e algumas ornamentais, fugidas dos tanques da vila
  carps: { water: 'lago', count: 14 },
  villagers: MINASOKO_VILLAGERS,
  pickups: MINASOKO_PICKUPS,
  floaters: MINASOKO_FLOATERS,
};
