import type { Spot } from '../core/ambience';
import type { Stream } from './stream';
import type { Terrain } from './terrain';
import { fromSite, type Site } from './village-layout';

/** Onde ficam as fontes de som contínuas e o sino de um mapa (core/ambience.ts toca). */
export interface SoundMap {
  /** Os riachos, e os pontos das soleiras, onde a água cai de um poço para o outro. */
  streams: readonly Stream[];
  cascades: { x: number; z: number }[];
  /** Pontos da beira do mar e dos lagos (a cada célula da grade), onde a água encosta na terra. */
  seaShore: { x: number; z: number }[];
  lakeShore: { x: number; z: number }[];
  /** As torres do sino. */
  bells: { x: number; z: number }[];
}

/**
 * A beira de uma água: os vértices molhados da máscara (Terrain.flood) com algum vizinho seco.
 * `every`: guarda só os vértices com x ou z da grade múltiplo dele, para a lista não ficar comprida.
 * (Fase 8: antes guardava um a cada tantos na ordem da varredura, e uma beira que corria no sentido
 * norte–sul podia perder todos os pontos de um trecho de uma vez: ~30 m de praia sem som de mar.)
 */
export function shoreline(terrain: Terrain, mask: Uint8Array, every = 2): { x: number; z: number }[] {
  const out: { x: number; z: number }[] = [];
  const side = terrain.cells + 1;
  for (let iz = 0; iz < side; iz++) {
    for (let ix = 0; ix < side; ix++) {
      const i = iz * side + ix;
      if (!mask[i]) continue;
      const edge = [[ix - 1, iz], [ix + 1, iz], [ix, iz - 1], [ix, iz + 1]].some(
        ([x, z]) => x >= 0 && z >= 0 && x < side && z < side && !mask[z * side + x],
      );
      if (edge && (ix % every === 0 || iz % every === 0)) out.push({ x: terrain.coordX(ix), z: terrain.coordZ(iz) });
    }
  }
  return out;
}

/** O ponto da lista mais perto de (x, z), com a distância; null com a lista vazia. */
export function nearestSpot(points: readonly { x: number; z: number }[], x: number, z: number): Spot | null {
  let best: Spot | null = null;
  for (const p of points) {
    const d = Math.hypot(p.x - x, p.z - z);
    if (!best || d < best.d) best = { x: p.x, z: p.z, d };
  }
  return best;
}

/** O ponto de riacho mais perto de (x, z), entre o começo dos poços e a foz. */
export function streamSpot(streams: readonly Stream[], x: number, z: number): Spot | null {
  let best: Spot | null = null;
  for (const s of streams) {
    if (!s.pools.length) continue;
    const near = s.nearest(x, z);
    const at = Math.min(Math.max(near.s, s.pools[0].from), s.mouthFrom);
    const p = s.pointAt(at);
    const d = Math.hypot(p.x - x, p.z - z);
    if (!best || d < best.d) best = { x: p.x, z: p.z, d };
  }
  return best;
}

/** Os pontos onde a água de um poço cai no seguinte (o fim de cada poço). */
export function cascadesOf(streams: readonly Stream[]): { x: number; z: number }[] {
  return streams.flatMap((s) => s.pools.map((p) => s.pointAt(p.to)));
}

/** As torres do sino dos terrenos. */
export function bellsOf(sites: readonly Site[]): { x: number; z: number }[] {
  return sites.flatMap((site) => site.pieces.filter((p) => p.model === 'bell-tower').map((p) => fromSite(site, p.dx ?? 0, p.dz ?? 0)));
}

/**
 * O mar com maré (Parte F, fase 8): a beira em `steps` níveis da baixa à alta, para o som acompanhar
 * a linha d'água. `high`: a máscara do mar na alta (Terrain.flood); `sea`: o nível médio do mar. Com
 * 5 níveis (0,46 m entre um e outro, na maré nova) a beira pulava ~20 m de uma vez no Alagado, que é
 * quase plano; com 11 (0,185 m) o pulo fica em poucos metros.
 */
export function tideShorelines(terrain: Terrain, high: Uint8Array, sea: number, low: number, top: number, steps = 11): { level: number; points: { x: number; z: number }[] }[] {
  return Array.from({ length: steps }, (_, i) => {
    const level = low + ((top - low) * i) / (steps - 1);
    const mask = high.map((v, j) => (v && terrain.heights[j] < sea + level ? 1 : 0));
    return { level, points: shoreline(terrain, mask) };
  });
}

/** A beira do nível mais perto de `level` (null sem níveis). */
export function shoreAtTide<T extends { level: number }>(shores: readonly T[], level: number): T | null {
  let best: T | null = null;
  for (const shore of shores) if (!best || Math.abs(shore.level - level) < Math.abs(best.level - level)) best = shore;
  return best;
}

/**
 * Os pontos da beira que tocam o mar para quem está em (x, z): o mais perto e, depois, até
 * `count − 1` outros, cada um a pelo menos `spacing` m dos já escolhidos e a menos de `max` m de
 * quem ouve. Numa praia, saem o ponto em frente e um de cada lado: a onda quebra ao longo da beira,
 * não num ponto só. Do mais perto para o mais longe.
 */
export function shoreSpots(points: readonly { x: number; z: number }[], x: number, z: number, count = 3, spacing = 16, max = 70): Spot[] {
  const out: Spot[] = [];
  // Só os que se ouvem entram na fila (a beira inteira tem milhares de pontos; isto roda a cada quadro)
  const near: Spot[] = [];
  for (const p of points) {
    const dx = p.x - x;
    const dz = p.z - z;
    if (Math.abs(dx) > max || Math.abs(dz) > max) continue;
    const d = Math.hypot(dx, dz);
    if (d <= max) near.push({ x: p.x, z: p.z, d });
  }
  near.sort((a, b) => a.d - b.d);
  for (const p of near) {
    if (out.length >= count) break;
    if (out.every((o) => Math.hypot(o.x - p.x, o.z - p.z) >= spacing)) out.push(p);
  }
  return out;
}
