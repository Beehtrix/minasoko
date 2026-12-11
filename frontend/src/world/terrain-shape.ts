import { Perlin } from '../core/noise';

/**
 * Forma do recorte de mundo: uma função pura (x, z) → altura, feita de camadas de Perlin noise.
 * A malha, a colisão, a textura e a água consultam esta mesma função.
 *
 * Eixos: x = leste, z = sul, y = cima. Metros. O mar fica ao sul (z positivo).
 *   norte, oeste e leste: serra que fecha o vale · centro-oeste: lago numa bacia · leste: morro ·
 *   sul: praia e mar
 */
export const WORLD_SIZE = 256;
export const SEA_LEVEL = 0;

export const LAKE = { x: -34, z: -16, radius: 30, level: 6.5, depth: 4 };
export const HILL = { x: 46, z: -4, radius: 42, height: 15 };

const land = new Perlin(2026);

export function terrainHeight(x: number, z: number): number {
  const half = WORLD_SIZE / 2;

  // Litoral: o terreno desce para o sul; a linha da costa ondula com ruído
  // (duas escalas de ruído) e as pontas avançam mais para o sul, formando uma enseada
  const coastZ = z + 14 * land.noise2(x * 0.011, 7.3) + 5 * land.noise2(x * 0.04, 3.1) + 14 - 0.0016 * x * x;
  const base = flattenShore(9.5 - 16.5 * smoothstep(8, 112, coastZ));

  // Ondulação do terreno: some perto da praia (areia lisa) e volta fraca no fundo do mar
  const inland = smoothstep(0.2, 3.5, base);
  const seabed = smoothstep(-0.5, -3, base);
  const roll = 3.2 * land.fbm2(x * 0.018, z * 0.018, 4);
  const detail = 0.35 * land.fbm2(x * 0.11 + 40, z * 0.11, 2);
  let h = base + (roll + detail) * inland + roll * 0.3 * seabed;

  // Morro a leste: dá para subir andando
  const hd = Math.hypot(x - HILL.x, z - HILL.z) / HILL.radius;
  h += HILL.height * smoothstep(1, 0, hd) * (0.85 + 0.3 * land.fbm2(x * 0.03 + 9, z * 0.03, 3));

  // Serra fechando o vale a oeste, leste e norte. O pé da serra ondula com ruído, as cristas vêm de
  // ruído "dobrado" (1 - |fBm|, que faz espigões e grotas) e as pontas morrem dentro do mar.
  const south = smoothstep(114, 74, z);
  const round = Math.cbrt(Math.abs(x) ** 3 + Math.max(-z, 0) ** 3); // cantos arredondados
  const foot = 14 * land.fbm2(x * 0.014 + 20, z * 0.014 + 20, 3);
  const range = smoothstep(half - 56, half + 6, round + foot) * south;
  const ridge = 1 - Math.abs(land.fbm2(x * 0.019 + 5, z * 0.019 + 5, 4));
  const north = smoothstep(-30, -120, z); // a serra do norte é a mais alta
  // Elevado ao quadrado: o pé da serra sobe devagar (encosta de grama) e só depois empina
  h += range * range * (24 + 34 * ridge * ridge + 24 * north) + range * 4 * land.fbm2(x * 0.06, z * 0.06 + 70, 3);
  // Paredão na borda: garante que o mapa fecha, mesmo no fundo de uma grota
  h += (22 + 14 * ridge) * smoothstep(half - 13, half - 2, Math.max(Math.abs(x), -z)) * south;

  // Lago: bacia fechada, com margem irregular e borda sempre acima do nível da água
  const lx = x - LAKE.x;
  const lz = z - LAKE.z;
  const wobble = 1 + 0.34 * land.fbm2(x * 0.034 + 3, z * 0.034 + 8, 3) + 0.22 * Math.sin(Math.atan2(lz, lx) * 2 + 0.6);
  const ld = Math.hypot(lx, lz * 1.25) / (LAKE.radius * wobble);
  const bowl = LAKE.level + 1 - (LAKE.depth + 1) * smoothstep(1.15, 0.25, ld);
  h = lerp(h, bowl, smoothstep(1.5, 1.0, ld));

  return h;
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
