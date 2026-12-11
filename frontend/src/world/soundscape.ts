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
 * `every`: guarda um a cada tantos, para a lista não ficar comprida.
 */
export function shoreline(terrain: Terrain, mask: Uint8Array, every = 2): { x: number; z: number }[] {
  const out: { x: number; z: number }[] = [];
  const side = terrain.cells + 1;
  let n = 0;
  for (let iz = 0; iz < side; iz++) {
    for (let ix = 0; ix < side; ix++) {
      const i = iz * side + ix;
      if (!mask[i]) continue;
      const edge = [[ix - 1, iz], [ix + 1, iz], [ix, iz - 1], [ix, iz + 1]].some(
        ([x, z]) => x >= 0 && z >= 0 && x < side && z < side && !mask[z * side + x],
      );
      if (edge && n++ % every === 0) out.push({ x: ix * terrain.step - terrain.size / 2, z: iz * terrain.step - terrain.size / 2 });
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
