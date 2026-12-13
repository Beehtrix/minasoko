import { cellarPit, sandbarHeight } from './tide-flats';
import { Perlin } from '../core/noise';
import { levelSites } from './site-leveling';
import { gradePaths } from './paths';
import { FORT, SITES, distanceToSite } from './village-layout';
import { PATHS } from './village-paths';
import { buildStream } from './stream';
import { WEST_STREAM } from './village-stream';
import { northRoadX } from './road-north';

/**
 * Forma do recorte de mundo: uma função pura (x, z) → altura, feita de camadas de Perlin noise.
 * A malha, a colisão, a textura e a água consultam esta mesma função.
 *
 * Eixos: x = leste, z = sul, y = cima. Metros. O mar fica ao sul (z positivo).
 *
 * No meio-sul, o vale (o mapa de 256 m de antes, de -128 a 128): colinas verdes baixas em volta ·
 * centro-oeste: lago numa bacia · leste: morro do santuário · nordeste: colina do forte ·
 * centro-sul: vila · sul: praia e mar. O fundo do vale é quase plano.
 *
 * Em volta do vale, a terra nova: ao norte, as terras altas (mata fechada, a estrada num vale até o
 * portão de Iwane, a lagoa da nascente); a oeste, colinas suaves; a leste e sudeste, a terra baixa
 * alagada, aberta para o mar. Três passagens cortam as colinas do vale: norte, leste e oeste.
 * O monte nevado continua sendo pano de fundo (render/distant-backdrop.ts).
 */
export const WORLD_SIZE = 576;
/** O meio do mapa: ele cresceu para o norte, o leste e o oeste; a borda sul ficou onde estava. */
export const WORLD_CENTER = { x: 0, z: -160 };
/** Os limites do mapa (m). */
export const WORLD_BOUNDS = {
  minX: WORLD_CENTER.x - WORLD_SIZE / 2,
  maxX: WORLD_CENTER.x + WORLD_SIZE / 2,
  minZ: WORLD_CENTER.z - WORLD_SIZE / 2,
  maxZ: WORLD_CENTER.z + WORLD_SIZE / 2,
};
/** Meio-lado do vale: as colinas que o fecham ficam nesta distância do meio dele. */
export const VALLEY_HALF = 128;
export const SEA_LEVEL = 0;

/** Lagoa da nascente, nas terras altas do norte: pequena, numa bacia como a do lago. */
export const POND = { x: -96, z: -292, radius: 19, level: 21, depth: 3 };
/** A terra baixa alagada do sudeste: onde começa (m) e até onde vai para o norte. */
export const MARSH = { west: 158, north: -150 };
/** Por onde as passagens cortam as colinas do vale: a do leste e a do oeste correm em z fixo. */
export const PASSES = { east: 27, west: -30 };

export const LAKE = { x: -34, z: -16, radius: 30, level: 6.5, depth: 4 };
/** Morro do santuário: baixo, largo e de subida suave. */
export const HILL = { x: 52, z: -20, radius: 40, height: 7 };
/** Colina do forte: um esporão das colinas do nordeste, de topo chato, que domina o pouso do norte. */
export const FORT_HILL = { x: FORT.x, z: FORT.z, radius: 36, height: 6.5 };

const land = new Perlin(2026);

// A margem do lago manda: nenhum terreno rebaixa a borda da bacia (o lago vazaria para o vale)
const leveled = levelSites(naturalHeight, SITES, (x, z) => smoothstep(1.15, 1.5, lakeDistance(x, z)));

const graded = gradePaths(leveled.heightAt, PATHS, {
  free: (x, z) => {
    let near = Infinity;
    for (const site of SITES) near = Math.min(near, distanceToSite(site, x, z));
    return smoothstep(1.4, 3.6, near) * smoothstep(1.15, 1.5, lakeDistance(x, z));
  },
});

/**
 * O riacho do oeste (village-stream.ts), cavado por cima de tudo. Na saída do lago, o açude: o fundo
 * fica um palmo acima da água do lago até sair da bacia, para o lago não escoar por ele.
 */
export const WEST_STREAM_CHANNEL = buildStream(
  { ...WEST_STREAM, weir: { until: weirLength(WEST_STREAM.points), level: LAKE.level + 0.1 } },
  graded,
);

/**
 * Altura do chão em (x, z), já com os terrenos das construções nivelados, os caminhos aplainados,
 * o riacho cavado e o chão do porão afundado rebaixado. Os caminhos não mexem dentro dos terrenos
 * nem na margem do lago.
 */
export const terrainHeight = (x: number, z: number): number => cellarPit(WEST_STREAM_CHANNEL.heightAt(x, z), x, z);

/** Do começo do riacho (dentro do lago) até onde ele sai da bacia: o comprimento do açude. */
function weirLength(points: readonly (readonly [number, number])[]): number {
  let s = 0;
  for (let i = 0; i + 1 < points.length; i++) {
    const [ax, az] = points[i];
    const [bx, bz] = points[i + 1];
    const len = Math.hypot(bx - ax, bz - az);
    for (let t = 0; t < len; t += 0.25) {
      if (lakeDistance(ax + ((bx - ax) * t) / len, az + ((bz - az) * t) / len) >= 1.3) return s + t;
    }
    s += len;
  }
  return 0;
}

/**
 * Altura do chão nivelado de um terreno: a média do relevo natural no centro e nos quatro cantos,
 * para cortar de um lado mais ou menos o que aterra do outro.
 */
export const siteHeight = leveled.siteHeight;

/** O relevo sem as construções. */
function naturalHeight(x: number, z: number): number {
  const half = VALLEY_HALF;

  // Litoral: o terreno desce para o sul; a linha da costa ondula com ruído
  // (duas escalas de ruído) e as pontas avançam mais para o sul, formando uma enseada.
  // Fora do vale a costa segue reta: o mar cobre a borda sul inteira.
  const bay = Math.min(Math.abs(x), VALLEY_HALF);
  const coastZ = z + 14 * land.noise2(x * 0.011, 7.3) + 5 * land.noise2(x * 0.04, 3.1) + 14 - 0.0016 * bay * bay;
  // Dois patamares: o do norte (pouso, lago) e, 4 m abaixo, o da vila; depois a descida para a praia
  const base = flattenShore(9.5 - 4 * smoothstep(-25, 15, coastZ) - 13.5 * smoothstep(38, 108, coastZ));

  // Ondulação do terreno: some perto da praia (areia lisa) e volta fraca no fundo do mar
  const inland = smoothstep(0.2, 3.5, base);
  const seabed = smoothstep(-0.5, -3, base);
  const roll = 1.2 * land.fbm2(x * 0.018, z * 0.018, 4);
  const detail = 0.2 * land.fbm2(x * 0.11 + 40, z * 0.11, 2);
  let h = base + (roll + detail) * inland + roll * 0.3 * seabed;

  // Morro do santuário, a leste: dá para subir andando por qualquer lado
  const hd = Math.hypot(x - HILL.x, z - HILL.z) / HILL.radius;
  h += HILL.height * smoothstep(1, 0.15, hd) * (0.9 + 0.2 * land.fbm2(x * 0.03 + 9, z * 0.03, 3));

  // Colina do forte: topo chato (o forte nivela o resto) e encosta suave para o vale
  const fd = Math.hypot(x - FORT_HILL.x, z - FORT_HILL.z) / FORT_HILL.radius;
  h += FORT_HILL.height * smoothstep(1, 0.5, fd);

  // Colinas fechando o vale a oeste, leste e norte, 8 a 12 m acima do fundo do vale. O pé ondula
  // com ruído, o alto vem de ruído "dobrado" (1 - |fBm|, que faz lombadas e grotas) e as pontas
  // morrem dentro do mar.
  const south = smoothstep(114, 74, z);
  const round = Math.cbrt(Math.abs(x) ** 3 + Math.max(-z, 0) ** 3); // cantos arredondados
  const foot = 6 * land.fbm2(x * 0.014 + 20, z * 0.014 + 20, 3);
  // Do lado de fora as colinas descem de novo (eram a beira do mapa; agora têm terra atrás), e
  // três passagens as cortam: a estrada do norte, a saída do leste e a do oeste
  // (a conta só mexe fora do quadrado antigo: lá dentro as colinas são as de sempre)
  const reach = Math.max(Math.abs(x), -z);
  const squarish = (Math.abs(x) ** 6 + Math.max(-z, 0) ** 6) ** (1 / 6);
  const ragged = 20 * land.fbm2(x * 0.012 + 33, z * 0.012 + 33, 3) * smoothstep(half, half + 30, reach);
  const outside = smoothstep(half + 74, half + 23, squarish + foot + ragged);
  const pass = Math.max(
    z < -70 ? smoothstep(26, 10, Math.abs(x - northRoadX(z))) : 0,
    x > 60 ? smoothstep(24, 9, Math.abs(z - PASSES.east - 5 * land.noise2(x * 0.02, 11.7))) : 0,
    x < -60 ? smoothstep(24, 9, Math.abs(z - PASSES.west - 5 * land.noise2(x * 0.02, 23.1))) : 0,
  );
  const range = smoothstep(half - 46, half - 4, round + foot) * south * outside * (1 - 0.88 * pass);
  const ridge = 1 - Math.abs(land.fbm2(x * 0.019 + 5, z * 0.019 + 5, 4));
  const north = smoothstep(-30, -120, z); // as do norte são um pouco mais altas
  // Encosta longa e suave, de grama: dá para subir andando até o barranco da borda
  h += Math.pow(range, 1.15) * (6 + 3 * ridge * ridge + 2 * north) + range * 0.5 * land.fbm2(x * 0.06, z * 0.06 + 70, 3);

  // ---- A terra em volta do vale ----
  // Terras altas do norte: sobem aos poucos, com espigões e grotas; a estrada segue por um vale
  const upland = smoothstep(-150, -400, z + 22 * land.fbm2(x * 0.006 + 60, z * 0.006, 2));
  const spur = 1 - Math.abs(land.fbm2(x * 0.011 + 50, z * 0.011 + 50, 4));
  const roadVale = 0.22 + 0.78 * smoothstep(14, 72, Math.abs(x - northRoadX(z)));
  h += upland * (9 + 15 * spur * spur) * roadVale;
  // Colinas suaves a oeste e a nordeste: lombadas largas, de subir andando
  const rolling = Math.max(smoothstep(-150, -210, x), smoothstep(150, 210, x) * smoothstep(-70, -130, z));
  h += rolling * 4.5 * (0.5 + 0.5 * land.fbm2(x * 0.012 + 80, z * 0.012 + 80, 3)) * south;

  // Terra baixa alagada, a sudeste: um palmo acima ou abaixo do mar, com ilhotas e canais, e
  // mais funda para o sul, onde vira mar aberto
  const marsh = smoothstep(MARSH.west, MARSH.west + 42, x + 22 * land.noise2(z * 0.013, 41.3)) * smoothstep(MARSH.north, MARSH.north + 50, z + 24 * land.noise2(x * 0.014, 57.9));
  if (marsh > 0) {
    const islets = smoothstep(-0.03, 0.4, land.fbm2(x * 0.024 + 15, z * 0.024 + 15, 3));
    const flat = -0.5 + 0.95 * islets + 0.08 * land.fbm2(x * 0.15, z * 0.15 + 9, 2) - 2.2 * smoothstep(70, 124, z);
    h = lerp(h, flat, marsh);
    // O banco de areia da maré baixa, entre dois canais, até a ilhota do porão (tide-flats.ts)
    h = lerp(h, sandbarHeight(h, x, z), marsh);
  }

  // Barranco de pedra na borda: o mapa fecha sem muro invisível, mesmo no fundo de uma grota
  const b = WORLD_BOUNDS;
  const toEdge = Math.min(x - b.minX, b.maxX - x, z - b.minZ);
  h += (9 + 6 * ridge) * smoothstep(9.5, 2.5, toEdge) * south;

  // Lagoa da nascente: bacia fechada nas terras altas
  const pd = pondDistance(x, z);
  // (num patamar largo: a margem não vira um dique na encosta)
  h = lerp(h, POND.level + 1, smoothstep(2.7, 1.4, pd));
  h = lerp(h, POND.level + 1 - (POND.depth + 1) * smoothstep(1.15, 0.25, pd), smoothstep(1.5, 1.0, pd));

  // Lago: bacia fechada, com margem irregular e borda sempre acima do nível da água
  const ld = lakeDistance(x, z);
  const bowl = LAKE.level + 1 - (LAKE.depth + 1) * smoothstep(1.15, 0.25, ld);
  h = lerp(h, bowl, smoothstep(1.5, 1.0, ld));

  return h;
}

/**
 * Distância ao centro do lago, em "raios": menor que 1 = dentro da bacia. A margem ondula com
 * ruído, para o lago não ser uma elipse.
 */
export function lakeDistance(x: number, z: number): number {
  const lx = x - LAKE.x;
  const lz = z - LAKE.z;
  const wobble = 1 + 0.34 * land.fbm2(x * 0.034 + 3, z * 0.034 + 8, 3) + 0.22 * Math.sin(Math.atan2(lz, lx) * 2 + 0.6);
  return Math.hypot(lx, lz * 1.25) / (LAKE.radius * wobble);
}

/** Distância ao centro da lagoa da nascente, em "raios" (como `lakeDistance`). */
export function pondDistance(x: number, z: number): number {
  const wobble = 1 + 0.3 * land.fbm2(x * 0.04 + 13, z * 0.04 + 18, 3);
  return Math.hypot(x - POND.x, z - POND.z) / (POND.radius * wobble);
}

/** Achata o terreno perto do nível do mar: praia larga e rasa em vez de degrau. */
function flattenShore(h: number): number {
  const range = 3;
  const a = Math.abs(h);
  return a >= range ? h : Math.sign(h) * range * Math.pow(a / range, 1.7);
}

export function smoothstep(e0: number, e1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}
