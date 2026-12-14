import * as THREE from 'three';
import { GAME_SCORE, type Score } from '../../core/generative-music';
import { Perlin } from '../../core/noise';
import type { FloaterSpot } from '../floaters';
import type { MechanismDef } from '../mechanism-defs';
import { smoothstep } from '../site-leveling';
import type { Site, SitePiece } from '../village-layout';
import type { MapDefinition, Mood, WaterBody } from './map-definition';
import { TEMPLE_PICKUPS } from './temple-pickups';

/**
 * O Templo dos Sinos Afundados (fase 7): uma dungeon pequena e fechada, cavada numa bacia de rocha.
 * Não há relevo natural: o chão é rocha alta (paredões de 15 m) e cada sala é um recorte com piso
 * próprio, ligadas por rampas e passagens. Do sul para o norte:
 *
 *   porta (gate `entrada`, para Minasoko) → átrio (lanterna e o sino que manda na água do pátio)
 *   → pátio alagado (a passarela submersa a oeste, até a sala do recipiente; o cais e os destroços a
 *   leste, até a sacada da câmara dos sapatos) → lago do claustro (só com os mizugumo) → salão dos
 *   sinos (o Abade). O claustro de baixo é o corredor que liga o leste do átrio ao cais, cheio até a
 *   balança da sala do recipiente abrir a comporta.
 *
 * O quebra-cabeça (testes em tests/temple-map.test.ts):
 *   1. Começa com o pátio na baixa: a passarela fica um palmo debaixo d'água e leva à sala do
 *      recipiente. O resto do pátio é fundo, e a água do templo não é do Mogu (`noRide`).
 *   2. Na sala, o Mogu se curva na balança: ela desce, a comporta sobe e o claustro de baixo escoa.
 *   3. De volta ao átrio pela passarela: o claustro seco leva ao cais. O sino do átrio sobe o pátio.
 *   4. Na alta, os destroços boiam na altura do cais e fazem a ponte até a sacada; a borda dela fica
 *      a um pulo da jangada da alta (na baixa, longe demais: `PLINTH` − jangada > alcance).
 *   5. A câmara (Afogados postos à mão) tem o baú dos mizugumo; com eles, o lago se atravessa
 *      correndo de coluna em coluna.
 *
 * Eixos: x = leste, z = sul, y = cima. Metros.
 */
const SIZE = 240;
const land = new Perlin(7707);

/** A rocha em volta de tudo: alta o bastante para nenhum pulo (duplo, agarrando a borda) chegar no topo. */
const ROCK = 15;
/** Largura (m) do paredão entre o piso de uma sala e a rocha: quase vertical. */
const WALL = 1;

/** Os pisos, as águas e os degraus do quebra-cabeça (m, absolutos). */
export const TEMPLE_LEVELS = {
  /** Átrio e porta. */
  atrium: 3,
  /**
   * Pátio: o fundo e os dois níveis da água (o sino alterna). A alta (fase 8: era 0,6) põe o topo das
   * jangadas (0,08 acima d'água) rente ao cais (0,9): a ponte continua o piso do cais, como o desenho
   * pede, em vez de um degrau de 0,22 para baixo. A borda da câmara fica a 2,7 m da jangada (um pulo e
   * agarrar: o alcance é 1,4 + 2,1); na baixa, a 5 m (fora do pulo duplo, 4,6).
   */
  patioFloor: -3,
  patioLow: -1.5,
  patioHigh: 0.82,
  /** Topo da passarela submersa: na baixa, um palmo d'água; na alta, fundo. */
  walkway: -1.6,
  /** A sala do recipiente e o cais: secos até na alta. */
  westWing: 0.9,
  quay: 0.9,
  /** O claustro de baixo: piso, cheio e escoado (abaixo do piso: só o poço do ralo guarda água). */
  cloisterFloor: 0.9,
  cloisterFull: 2.6,
  cloisterDrained: 0.3,
  /** O chão da câmara dos sapatos, onde fica a borda da sacada. */
  chamber: 3.6,
  /** O lago do claustro: o nível (fixo) e o fundo. */
  lake: 2.6,
  lakeFloor: 0.1,
  /** O patamar do salão e o embasamento em volta dele: acima da água funda do salão. */
  landing: 2.9,
};
const L = TEMPLE_LEVELS;

/** O piso do Salão dos Sinos (o chão do terreno, nivelado; a peça `temple-hall` não tem piso). */
export const HALL_FLOOR = 0.8;
/** Os níveis da água `salao`: tornozelo (começo), cintura e funda. */
export const HALL_WATER = { ankle: HALL_FLOOR + 0.15, waist: HALL_FLOOR + 0.9, deep: HALL_FLOOR + 1.9 };

/** As salas, em retângulos alinhados aos eixos (m). */
const ROOMS = {
  vestibule: { minX: -6, maxX: 6, minZ: 93, maxZ: 108 },
  atrium: { minX: -13, maxX: 13, minZ: 67, maxZ: 93 },
  patio: { minX: -22, maxX: 21, minZ: 24, maxZ: 67 },
  quay: { minX: 12, maxX: 21, minZ: 45, maxZ: 54 },
  westWing: { minX: -40, maxX: -27, minZ: 30, maxZ: 46 },
  chamber: { minX: 21, maxX: 39, minZ: 20, maxZ: 34 },
  lake: { minX: 26, maxX: 36, minZ: -33, maxZ: 20 },
  pool: { minX: 26, maxX: 36, minZ: 20, maxZ: 30.5 },
  landing: { minX: 24, maxX: 46, minZ: -41, maxZ: -33 },
  hall: { minX: 22.5, maxX: 47.5, minZ: -61.5, maxZ: -42.5 },
  /** Em volta do salão, no nível do patamar: os beirais do telhado cabem sem bater na rocha. */
  stylobate: { minX: 19, maxX: 51, minZ: -66, maxZ: -41 },
  /** O claustro de baixo: a perna leste (do átrio) e a perna norte (até a comporta). */
  cloisterEast: { minX: 19, maxX: 27.6, minZ: 75, maxZ: 79 },
  cloisterNorth: { minX: 24, maxX: 27.6, minZ: 45.5, maxZ: 79 },
  /** A passagem da comporta, do claustro ao cais (a tábua fica em x = 22). */
  sluice: { minX: 20, maxX: 24, minZ: 48, maxZ: 51.6 },
  /** O fim do atalho do salão: uma laje alta sobre o átrio, de onde só se desce. */
  ledge: { minX: 14, maxX: 18, minZ: 86, maxZ: 98 },
};
type Rect = (typeof ROOMS)[keyof typeof ROOMS];

/** O x da comporta (a tábua), na passagem entre o claustro de baixo e o cais. */
const SLUICE_X = 22;

/** Uma rampa ou corredor: de `a` a `b`, com meia largura `half`, o piso indo de `ha` a `hb`. */
interface Ramp {
  a: readonly [number, number];
  b: readonly [number, number];
  half: number;
  ha: number;
  hb: number;
}

/** A descida do átrio ao pátio (a noroeste) e a passarela até a escada da sala do recipiente. */
const WALK_RAMP: Ramp = { a: [-10, 68.5], b: [-16.5, 59.5], half: 1.6, ha: L.atrium, hb: L.walkway };
export const WALKWAY: readonly (readonly [number, number])[] = [
  [-16.5, 59.5],
  [-17, 41],
  [-22, 38.5],
];
const WEST_STAIRS: Ramp = { a: [-22, 38.5], b: [-27.5, 38.5], half: 1.6, ha: L.walkway, hb: L.westWing };
/** A descida do átrio para dentro do claustro de baixo (cheio, a água bate no meio dela). */
const CLOISTER_RAMP: Ramp = { a: [13, 77], b: [19, 77], half: 2, ha: L.atrium, hb: L.cloisterFloor };
/** A rampa do patamar para o adro afundado do salão (a água do salão sobe por ela). */
const HALL_RAMP: Ramp = { a: [35, -34.6], b: [35, -41.2], half: 2.4, ha: L.landing, hb: HALL_FLOOR };
const HALL_FORECOURT = { minX: 32.4, maxX: 37.6, minZ: -42.6, maxZ: -41.2 };
/** O atalho do salão (passagem leste, atrás dos escombros) de volta ao átrio: sobe aos poucos até a laje. */
const SHORTCUT: Ramp[] = [
  { a: [48.5, -46.5], b: [56, -46.5], half: 1.5, ha: L.landing, hb: L.landing },
  { a: [55.5, -46.5], b: [55.5, 92], half: 1.8, ha: L.landing, hb: 8.2 },
  { a: [55.5, 94], b: [15, 94], half: 2.2, ha: 8.2, hb: 8.2 },
];
const LEDGE_TOP = 8.2;

/** As colunas tombadas do lago (topo plano 0,2 m acima d'água): cada uma num montinho do fundo. */
export const LAKE_STUMPS: readonly { x: number; z: number }[] = [
  { x: 31, z: 9 },
  { x: 30.5, z: -5 },
  { x: 31.5, z: -19 },
];
/** As colunas do salão (em volta do selo): dois tocos empilhados, o topo acima da água funda. */
const HALL_STUMPS: readonly [number, number][] = [
  [-9.6, 6.2],
  [9.4, 8.2],
  [-3.4, 2.6],
  [3.4, -2.6],
];
const HALL = { x: 35, z: -52 };
/** O toco de coluna (temple-ruins.glb): 1,2 m do pé ao topo plano. */
const STUMP_HEIGHT = 1.2;
/**
 * O topo dos tocos acima d'água (m). Com os mizugumo os pés ficam `sinkIn` (0,12) abaixo da
 * superfície: o degrau da água ao topo (0,32) cabe no autostep (`stepHeight` 0,4) com folga, e ela
 * sobe andando, sem pulo (tests/temple-stump-step.test.ts). Com 0,3 o degrau era 0,42.
 */
const STUMP_RISE = 0.2;
const LAKE_STUMP_BASE = L.lake + STUMP_RISE - STUMP_HEIGHT;
/**
 * O pé do toco de cima no salão: o topo `STUMP_RISE` acima da água funda (fase 3 do Abade, onde ela
 * sobe da água para recarregar o fôlego); o de baixo o segura, enterrado no piso o que sobrar (0,3 m:
 * some o plinto). Com o de baixo no piso o topo ficava 0,5 acima d'água, um degrau de 0,62.
 */
const HALL_STUMP_BASE = HALL_WATER.deep + STUMP_RISE - STUMP_HEIGHT;
const HALL_STUMP_LOW = HALL_STUMP_BASE - STUMP_HEIGHT;

/** Distância (m) de (x, z) a um retângulo; 0 dentro. */
function rectDistance(r: { minX: number; maxX: number; minZ: number; maxZ: number }, x: number, z: number): number {
  return Math.hypot(Math.max(r.minX - x, 0, x - r.maxX), Math.max(r.minZ - z, 0, z - r.maxZ));
}

/** Distância (m) de (x, z) ao eixo de uma rampa, e quanto dela já se andou (0 a 1). */
function rampDistance(r: Ramp, x: number, z: number): { d: number; t: number } {
  const [ax, az] = r.a;
  const [bx, bz] = r.b;
  const len2 = (bx - ax) ** 2 + (bz - az) ** 2;
  const t = Math.min(1, Math.max(0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / len2));
  return { d: Math.hypot(x - (ax + (bx - ax) * t), z - (az + (bz - az) * t)), t };
}

/** A passarela: distância (m) ao traçado. */
function walkwayDistance(x: number, z: number): number {
  let best = Infinity;
  for (let i = 0; i + 1 < WALKWAY.length; i++) {
    best = Math.min(best, rampDistance({ a: WALKWAY[i], b: WALKWAY[i + 1], half: 0, ha: 0, hb: 0 }, x, z).d);
  }
  return best;
}

/**
 * Os caminhos do templo (0 a 1): as rampas, a passarela, o atalho do salão e a laje. Pedra que
 * bloqueia não nasce neles, e o chão pinta pedra batida; sem isto, valeriam as trilhas de ruído de
 * Minasoko, que riscam o piso de pedra e deixam rochedos no corredor do atalho.
 */
function templeTrailAt(x: number, z: number): number {
  let d = Math.min(Math.max(0, walkwayDistance(x, z) - 1.5), rectDistance(ROOMS.ledge, x, z));
  for (const r of [WALK_RAMP, WEST_STAIRS, CLOISTER_RAMP, HALL_RAMP, ...SHORTCUT]) d = Math.min(d, Math.max(0, rampDistance(r, x, z).d - r.half));
  // 1 no piso do caminho, sumindo na largura do paredão
  return 1 - smoothstep(0, WALL, d);
}

/** A rocha: alta, com lombadas de ruído "dobrado" (nunca abaixo de ROCK). */
function rockHeight(x: number, z: number): number {
  return ROCK + 3 * (1 - Math.abs(land.fbm2(x * 0.05 + 3, z * 0.05 + 7, 3)));
}

/** O fundo do lago e do poço da câmara: na câmara, a margem do sul sobe em praia até o piso. */
function lakeFloor(x: number, z: number): number {
  const mud = L.lakeFloor + 0.15 * land.fbm2(x * 0.2 + 40, z * 0.2, 2);
  const beach = THREE.MathUtils.lerp(L.lakeFloor, 2.2, smoothstep(25, 28, z)) + (L.chamber - 2.2) * smoothstep(28, 30.2, z);
  return z > 25 ? Math.max(mud, beach) : mud;
}

/** O piso do pátio: lodo, uns centímetros de ondulação (sempre fundo na baixa). */
function patioFloor(x: number, z: number): number {
  return L.patioFloor + 0.12 * land.fbm2(x * 0.15 + 11, z * 0.15 + 5, 2);
}

/** Uma sala: o piso dentro, subindo reto até a rocha em `WALL` m. */
function carve(h: number, rock: number, d: number, floor: number): number {
  if (d >= WALL) return h;
  return Math.min(h, floor + (rock - floor) * (d / WALL));
}

/** Um aterro dentro de uma sala (passarela, cais, montinho): o topo, com o lado caindo `steep` m por m. */
function raise(h: number, d: number, top: number, steep: number): number {
  return Math.max(h, top - d * steep);
}

/** O chão do templo em (x, z). */
function templeHeight(x: number, z: number): number {
  const rock = rockHeight(x, z);
  let h = rock;
  const cut = (r: Rect | typeof HALL_FORECOURT, floor: number): void => {
    h = carve(h, rock, rectDistance(r, x, z), floor);
  };
  const ramp = (r: Ramp): void => {
    const { d, t } = rampDistance(r, x, z);
    h = carve(h, rock, Math.max(0, d - r.half), r.ha + (r.hb - r.ha) * t);
  };

  cut(ROOMS.vestibule, L.atrium);
  cut(ROOMS.atrium, L.atrium);
  cut(ROOMS.patio, patioFloor(x, z));
  cut(ROOMS.westWing, L.westWing);
  ramp(WEST_STAIRS);
  cut(ROOMS.cloisterEast, L.cloisterFloor);
  cut(ROOMS.cloisterNorth, L.cloisterFloor);
  cut(ROOMS.sluice, L.cloisterFloor);
  ramp(CLOISTER_RAMP);
  cut(ROOMS.chamber, L.chamber);
  cut(ROOMS.lake, lakeFloor(x, z));
  cut(ROOMS.pool, lakeFloor(x, z));
  cut(ROOMS.landing, L.landing);
  cut(ROOMS.stylobate, L.landing);
  cut(ROOMS.hall, HALL_FLOOR);
  cut(HALL_FORECOURT, HALL_FLOOR);
  ramp(HALL_RAMP);
  for (const r of SHORTCUT) ramp(r);
  cut(ROOMS.ledge, LEDGE_TOP);

  // O poço do ralo do claustro de baixo, no fundo sem saída depois da comporta: escoado, a água fica nele
  const sump = Math.hypot(x - 25.8, z - 46.8);
  if (sump < 1.4) h = Math.min(h, -0.2 + Math.max(0, sump - 1) * 3);

  // Os aterros dentro do pátio: a descida do átrio, a passarela e o cais (lados quase a prumo)
  const down = rampDistance(WALK_RAMP, x, z);
  h = raise(h, Math.max(0, down.d - WALK_RAMP.half), WALK_RAMP.ha + (WALK_RAMP.hb - WALK_RAMP.ha) * down.t, 3);
  h = raise(h, Math.max(0, walkwayDistance(x, z) - 1.5), L.walkway, 3);
  h = raise(h, rectDistance(ROOMS.quay, x, z), L.quay, 6);

  // Os montinhos das colunas do lago e os pedestais das do salão
  for (const s of LAKE_STUMPS) h = raise(h, Math.max(0, Math.hypot(x - s.x, z - s.z) - 1.1), LAKE_STUMP_BASE, 3);
  return h;
}

/** O lado de dentro de um retângulo (com folga `pad`, m). */
const inside = (r: { minX: number; maxX: number; minZ: number; maxZ: number }, x: number, z: number, pad = 0.5): boolean =>
  x >= r.minX - pad && x <= r.maxX + pad && z >= r.minZ - pad && z <= r.maxZ + pad;

// ---------- os terrenos ----------

const ruins = (piece: string, dx = 0, dz = 0, dyaw = 0, extra: Partial<SitePiece> = {}): SitePiece => ({ model: 'temple-ruins', piece, dx, dz, dyaw, ...extra });
const sacred = (piece: string, dx = 0, dz = 0, dyaw = 0): SitePiece => ({ model: 'roadside-shrine', piece, dx, dz, dyaw });
const lantern = (dx: number, dz: number, dyaw = 0): SitePiece => ({ model: 'stone-lantern', piece: 'stone-lantern', dx, dz, dyaw });

/** Um terreno feito à mão, com o piso já cavado (`height` = o piso, sem nivelar nada). */
function room(name: string, x: number, z: number, yaw: number, halfX: number, halfZ: number, height: number, pieces: SitePiece[], extra: Partial<Site> = {}): Site {
  return { name, x, z, yaw, halfX, halfZ, blend: 1, height, pieces, mapLabel: false, ...extra };
}

const NORTH = Math.PI;
const EAST = Math.PI / 2;
const WEST = -Math.PI / 2;

const SITES: Site[] = [
  // A porta de volta a Minasoko (a mesma do lado de lá, sem fechadura): a frente olha o átrio
  room('porta do templo', 0, 100, NORTH, 5.5, 6.5, L.atrium, [{ model: 'temple-door', piece: 'temple-door' }]),
  // O átrio: a lanterna de descanso logo na entrada, o par de komainu afogados e, na beira do pátio,
  // o sino de comporta (a Nagi bate o tronco olhando o pátio lá embaixo)
  room('átrio', 0, 80, 0, 13, 13, L.atrium, [
    lantern(-3, 9.5),
    sacred('komainu', -5.2, 11.6, NORTH),
    sacred('komainu', 5.2, 11.6, NORTH),
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 7, dz: -11.6, tag: 'sino do átrio' },
    ruins('temple-pillar-fallen', 8.5, 4, 0.4),
    ruins('temple-pillar-stump', -10.5, -3.5),
    ruins('temple-beam-fallen', -9, 8, -0.7),
    sacred('jizo-row', -11.8, 2, EAST),
  ]),
  // O pátio: no fundo, o que se vê na baixa (a fileira de jizō e uma coluna tombada, longe da
  // passarela e do cais: nenhum vira degrau entre os dois)
  room('pátio', 0, 45.5, 0, 21.5, 21.5, L.patioFloor, [sacred('jizo-row', -6, -15.5, 0.3), ruins('temple-pillar-fallen', 0, 1.5, 1.1)], { flooded: true }),
  // O cais: a saída do claustro de baixo para o pátio, na altura da jangada da maré alta
  room('cais', 16.5, 49.5, 0, 4.5, 4.5, L.quay, [ruins('temple-beam-fallen', 2.6, 2.4, 1.4), sacred('jizo', -3, 3, 0.4)]),
  // A sala do recipiente: a balança de frente para a escada da passarela (leste), o recipiente na
  // ponta da frente; o Mogu se curva ali
  room('sala do recipiente', -33.5, 38, EAST, 8, 6.5, L.westWing, [
    { model: 'sluice-balance', piece: 'sluice-balance', dx: 0, dz: -1, tag: 'balança' },
    sacred('komainu', 5.5, -4.5, -0.3),
    ruins('temple-altar', -5.2, -4.8, 0),
    ruins('temple-pillar-fallen', -5.5, 2, 1.3),
  ]),
  // O claustro de baixo: cheio, a água bate no meio da rampa do átrio; a comporta segura do lado do cais
  room('claustro de baixo', 25.8, 63.5, 0, 1.8, 15.5, L.cloisterFloor, [sacred('jizo', 0.8, 12, NORTH)], { flooded: true }),
  room('comporta', SLUICE_X, 49.8, WEST, 1.8, 2, L.cloisterFloor, [{ model: 'sluice-balance', piece: 'sluice-gate', tag: 'comporta' }], { flooded: true }),
  // A câmara dos sapatos: de frente para o pátio (oeste), a sacada na borda (piso a 2,2 m da base, no
  // nível da câmara; a frente rente ao pé do paredão, em x = 21, para a jangada não entrar debaixo
  // dela; o vão do guarda-corpo, z 28,65..30,95, de frente para a última jangada); o baú no altar do fundo, do outro
  // lado do poço do lago; os Afogados de guarda (enemies.posts)
  room('câmara dos sapatos', 30, 27, WEST, 7, 9, L.chamber, [
    // (no espaço do terreno, virado para oeste: x local = z do mundo − 27, z local = 30 − x do mundo)
    { model: 'temple-cloister', piece: 'temple-cloister-balcony', dx: 2.8, dz: 7.55, y: L.chamber - 2.2 },
    ruins('temple-altar', 6.2, -1, WEST),
    ruins('temple-chest', 5, -1, WEST, { tag: 'baú dos sapatos' }),
    sacred('jizo', 6.3, 1.2, WEST),
    sacred('jizo', 6.3, -3.2, WEST),
    ruins('temple-pillar-fallen', 6, 6, 0.2),
  ]),
  // O lago do claustro: as colunas tombadas, de topo plano um palmo acima d'água (o fôlego dos
  // mizugumo volta nelas)
  room(
    'lago do claustro',
    31,
    -6.5,
    0,
    5,
    26.5,
    L.lake,
    LAKE_STUMPS.map((s) => ruins('temple-pillar-stump', s.x - 31, s.z + 6.5, s.x * 0.7, { y: LAKE_STUMP_BASE })),
  ),
  // O patamar antes do salão: as lanternas de descanso (a Nagi volta aqui se cair na luta), um par
  // ladeando a boca da rampa (z = −34,6, x 32,6..37,4), no seco do patamar (a margem do lago só fica
  // plana de z = −34 para o sul): quem desce ao salão passa a menos de `checkpointConfig.touchReach`
  // de uma delas, venha de que ponto da margem vier
  room('patamar do salão', 35, -37, 0, 11, 4, L.landing, [lantern(-2.8, 2.4), lantern(2.8, 2.4), sacred('jizo', 7.5, 1.5, NORTH)]),
  // O Salão dos Sinos: a peça do salão, os três sinos dos nichos (do chefe: não são mecanismos) e as
  // colunas em pedestais; o Abade nasce no centro, olhando a entrada
  room(
    'salão dos sinos',
    HALL.x,
    HALL.z,
    0,
    12.5,
    9.5,
    HALL_FLOOR,
    [
      { model: 'temple-hall', piece: 'temple-hall' },
      // Os nichos da peça (build-temple-hall.py, NICHES): oeste e leste em z = −1,5, fundo em x = 9; o
      // sino 1,3 m para dentro da face da parede, de frente para o salão
      { model: 'sunken-bell', piece: 'sunken-bell', dx: -11.2, dz: -1.5, dyaw: EAST, tag: 'sino lateral 1' },
      { model: 'sunken-bell', piece: 'sunken-bell', dx: 11.2, dz: -1.5, dyaw: WEST, tag: 'sino lateral 2' },
      { model: 'sunken-bell', piece: 'sunken-bell', dx: 9, dz: -8.2, dyaw: 0, tag: 'sino lateral 3' },
      // As colunas: um toco no piso e outro em cima dele (o de cima é o que o chefe procura pela tag)
      ...HALL_STUMPS.flatMap(([dx, dz], i): SitePiece[] => [
        ruins('temple-pillar-stump', dx, dz, i * 1.3, { y: HALL_STUMP_LOW }),
        ruins('temple-pillar-stump', dx, dz, i * 1.3 + 0.4, { y: HALL_STUMP_BASE, tag: `coluna do salão ${i + 1}` }),
      ]),
    ],
    { flooded: true },
  ),
];

// ---------- águas ----------

/** Água parada, verde-escura, quase sem onda. */
const STILL = {
  shallow: '#3f6f66',
  deep: '#132c30',
  reflect: 0.3,
  deepAt: 1.8,
  waveHeight: 0.008,
  waveLength: 7,
  waveSpeed: 0.12,
  rippleSize: 0.7,
  foam: 0.02,
  foamStrength: 0.15,
};

const WATERS: WaterBody[] = [
  // O salão: a água que o Abade e os três sinos sobem e descem
  {
    name: 'água do salão',
    level: HALL_WATER.ankle,
    source: { x: HALL.x, z: HALL.z },
    covers: (x, z) => inside(ROOMS.hall, x, z, 0.6) || inside({ minX: 32, maxX: 38, minZ: -43, maxZ: -34.5 }, x, z, 0.2),
    // Fora do save: continuar no meio da luta não pode encher o salão antes de o Abade recomeçar
    control: { id: 'salao', min: HALL_WATER.ankle, max: HALL_WATER.deep, start: HALL_WATER.ankle, transient: true },
    look: { ...STILL, seed: 7711 },
  },
  // O lago do claustro, fixo e fundo, que entra na câmara como um poço
  {
    name: 'lago',
    level: L.lake,
    source: { x: 31, z: 0 },
    muddy: true,
    noRide: true,
    covers: (x, z) => inside(ROOMS.lake, x, z) || inside(ROOMS.pool, x, z),
    look: { ...STILL, deep: '#0e2428', deepAt: 2.4, seed: 7712 },
  },
  // O claustro de baixo: cheio até a balança abrir a comporta (só do lado de dentro da tábua)
  {
    name: 'claustro de baixo',
    level: L.cloisterFull,
    source: { x: 25.8, z: 66 },
    noRide: true,
    covers: (x, z) => (x > SLUICE_X + 0.3 && (inside(ROOMS.cloisterNorth, x, z) || inside(ROOMS.sluice, x, z))) || inside({ minX: 12, maxX: 27.6, minZ: 75, maxZ: 79 }, x, z),
    control: { id: 'claustro-baixo', min: L.cloisterDrained, max: L.cloisterFull, start: L.cloisterFull },
    look: { ...STILL, seed: 7713 },
  },
  // O pátio: baixa (a passarela aparece) ou alta (os destroços sobem até o cais)
  {
    name: 'pátio',
    level: L.patioLow,
    source: { x: 0, z: 45 },
    noRide: true,
    covers: (x, z) => inside(ROOMS.patio, x, z, 0.8) || inside({ minX: -28, maxX: -21, minZ: 36, maxZ: 41 }, x, z),
    control: { id: 'patio', min: L.patioLow, max: L.patioHigh, start: L.patioLow },
    look: { ...STILL, seed: 7714 },
  },
];

/**
 * Os destroços do pátio (world/floaters.ts): a ponte da maré alta, do cais à sacada. Jangadas (2 ×
 * 1,1 m, o topo 0,08 m acima d'água), presas perto de casa: na alta o topo fica rente ao cais
 * (`patioHigh`); a última encosta no paredão debaixo da sacada.
 */
export const TEMPLE_FLOATERS: FloaterSpot[] = [
  { piece: 'flotsam-raft', x: 16.5, z: 42.6, yaw: 0.3, leash: 0.8 },
  { piece: 'flotsam-raft', x: 17.8, z: 39.4, yaw: 1.2, leash: 0.8 },
  { piece: 'flotsam-raft', x: 18.8, z: 36.2, yaw: 0.4, leash: 0.8 },
  { piece: 'flotsam-raft', x: 19.4, z: 33, yaw: 1.4, leash: 0.7 },
  { piece: 'flotsam-raft', x: 19.1, z: 29.8, yaw: Math.PI / 2, leash: 0.5 },
];

/** O quebra-cabeça (world/temple-mechanisms.ts dá vida a ele). */
const MECHANISMS: MechanismDef[] = [
  { kind: 'sluice-bell', tag: 'sino do átrio', water: 'patio', levels: [L.patioLow, L.patioHigh], rush: 6 },
  { kind: 'balance', tag: 'balança', needs: 0.5, opens: 'comporta', water: 'claustro-baixo', to: L.cloisterDrained, rush: 8 },
  { kind: 'sluice-gate', tag: 'comporta' },
  { kind: 'chest', tag: 'baú dos sapatos', item: 'mizugumo', line: 'Os sapatos do clã… depois de sete anos.' },
];

// ---------- luz, som ----------

/** Penumbra azul-esverdeada: a luz chega filtrada pela água parada e pelo telhado que sobrou. */
const GLOOM: Mood = {
  fog: '#24403f',
  zenith: '#1d3a42',
  cloud: '#5d7a78',
  sunDisc: '#bfe0d6',
  reflection: '#355a5a',
  sunDir: new THREE.Vector3(-0.25, 0.9, 0.35).normalize(),
  sunColor: '#a9d4cc',
  sunIntensity: 0.9,
  ambientSky: '#6f9a98',
  ambientGround: '#2a3a36',
  ambientIntensity: 1.05,
  backdrop: '#6b8a88',
  cloudiness: 0.7,
};

/** No crepúsculo, quase a mesma: um pouco mais escura e mais azul. */
const GLOOM_DUSK: Mood = {
  ...GLOOM,
  fog: '#1f3640',
  zenith: '#162d3a',
  sunColor: '#93bccb',
  sunIntensity: 0.75,
  ambientIntensity: 0.95,
};

/** Escala "in" (ré, mi bemol, sol, lá, si bemol), grave e espaçada: koto raro, bordão fundo, quase sem flauta. */
const SCORE: Score = {
  ...GAME_SCORE,
  seed: 7707,
  semitones: [0, 1, 5, 7, 8],
  level: 0.55,
  drones: [
    [55, 0.04],
    [73.42, 0.025],
  ],
  koto: { ...GAME_SCORE.koto, center: 4, range: 8, volume: 0.06, decay: 3.6, noteGap: [1.3, 1.1], phraseGap: [8, 8], phraseLength: -0.2 },
  flute: { ...GAME_SCORE.flute, notes: [3, 5, 7], volume: 0.04, gap: [20, 10] },
  echo: { time: 0.7, feedback: 0.5, wet: 0.55 },
};

export const TEMPLE: MapDefinition = {
  id: 'templo',
  name: 'Templo dos Sinos Afundados',
  kanji: '沈鐘寺',
  element: 'water',
  dungeon: true,
  size: SIZE,
  cells: SIZE,
  heightAt: templeHeight,
  siteHeight: (site) => site.height ?? templeHeight(site.x, site.z),
  sites: SITES,
  places: [
    { name: 'Átrio', x: 0, z: 84 },
    { name: 'Pátio alagado', x: 0, z: 46 },
    { name: 'Sala do recipiente', x: -33.5, z: 38 },
    { name: 'Claustro de baixo', x: 25.8, z: 66 },
    { name: 'Câmara dos sapatos', x: 30, z: 27 },
    { name: 'Lago do claustro', x: 31, z: -6 },
    { name: 'Salão dos Sinos', x: HALL.x, z: HALL.z },
  ],
  spawnNear: { x: 0, z: 94 },
  trailAt: templeTrailAt,
  clearings: [],
  // Sem mar: a referência fica no fundo do pátio (nada de praia nem linha de árvores)
  seaLevel: L.patioFloor - 1,
  waters: WATERS,
  fog: { near: 14, far: 110 },
  mood: { day: GLOOM, dusk: GLOOM_DUSK },
  gates: [{ id: 'entrada', site: 'porta do templo', kind: 'door', to: { map: 'minasoko', gate: 'templo' } }],
  ground: { tint: '#7d8a80', grassTo: 'rock', grassKeep: 0.05 },
  trees: { density: 0, coastal: false, treeline: 0, salt: 7 },
  rocks: { density: 0.5, salt: 7 },
  grass: { density: 0.25, tall: 0, salt: 7 },
  // Nada vivo além dos Afogados
  birds: { flocks: { crow: 0, heron: 0, sparrow: 0, kite: 0 }, salt: 7 },
  animals: { herds: { deer: 0, fox: 0, tanuki: 0, boar: 0 }, salt: 7 },
  enemies: {
    counts: { kawauso: 0, 'kurozumi-soldier': 0, funayurei: 0, 'nure-onna': 0 },
    posts: [
      // O pátio: dois à deriva sobre o fundo, um perto da passarela e um entre o cais e o átrio
      { kind: 'funayurei', route: [{ x: -5, z: 40 }], facing: 0.6, drift: 5 },
      { kind: 'funayurei', route: [{ x: 6, z: 58 }], facing: 2.4, drift: 3 },
      // A câmara dos sapatos: dois sobre o poço do lago e a nure-onna na praia, de frente para o baú
      { kind: 'funayurei', route: [{ x: 31, z: 22.5 }], facing: 0, drift: 2 },
      { kind: 'funayurei', route: [{ x: 31, z: 13 }], facing: 0, drift: 3 },
      { kind: 'nure-onna', route: [{ x: 30.5, z: 28.3 }], facing: 0 },
    ],
    salt: 7,
  },
  floaters: TEMPLE_FLOATERS,
  pickups: TEMPLE_PICKUPS,
  mechanisms: MECHANISMS,
  backdrop: { ground: '#2c3b3a', near: '#2a3938', far: '#26333a', closed: true, mount: null },
  score: SCORE,
  wind: 0.12,
};
