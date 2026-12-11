/**
 * O que o mapa do menu desenha por cima do relevo: a planta das construções, o chão batido dos
 * terrenos, os nomes dos lugares e os portões para as outras regiões. Só dados e contas, sem
 * three nem DOM; quem pinta é ui/map-painter.ts.
 */
import { fromSite, type Site } from './village-layout';
import type { MapDefinition } from './maps/map-definition';

/** Uma peça colocada no mundo (WorldLevel registra), com a caixa dela no próprio espaço. */
export interface Footprint {
  site: string;
  model: string;
  piece: string;
  x: number;
  z: number;
  /** Giro da peça (rad), como `Site.yaw`. */
  yaw: number;
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
}

/** Um nome escrito no mapa, em volta de bairros e marcos (`MapDefinition.places`). */
export interface MapPlace {
  name: string;
  x: number;
  z: number;
}

export type Corners = readonly (readonly [number, number])[];

/**
 * - building: carimbo cheio de tinta (casa, templo, muro: o muro sai fino por ser fino).
 * - bridge: só o contorno, por cima da água.
 * - small: lanterna, oratório, tralha. Só de perto.
 */
export type MarkKind = 'building' | 'bridge' | 'small';

/** Região: aparece sempre. Terreno: só com zoom. */
export type LabelRank = 'region' | 'site';

export interface MapLabel {
  text: string;
  x: number;
  z: number;
  rank: LabelRank;
  /** Entre nomes do mesmo nível, o de maior peso fica quando dois se encostam. */
  weight: number;
}

export interface MapGateMark {
  x: number;
  z: number;
  /** Para onde se sai (unitário): o lado de trás do torii. */
  out: { x: number; z: number };
  name: string;
  kanji: string;
}

export interface MapMarks {
  yards: Corners[];
  buildings: { kind: MarkKind; corners: Corners }[];
  labels: MapLabel[];
  gates: MapGateMark[];
}

/** Peças que são miudeza: no mapa, só de perto. */
const SMALL_MODELS = new Set(['village-props', 'stone-lantern', 'roadside-shrine']);
const SMALL_PIECES = new Set(['boat', 'net-rack', 'training-post', 'weapon-rack']);
/** Abaixo disto (m²), a peça também é miudeza. */
const SMALL_AREA = 3;

/** Os 4 cantos da planta de uma peça, no mundo (x, z), dando a volta. */
export function footprintCorners(f: Footprint): Corners {
  const c = Math.cos(f.yaw);
  const s = Math.sin(f.yaw);
  // Mesmo giro de `fromSite` e de `placeBuilding` (rotation.y = yaw)
  const at = (lx: number, lz: number): [number, number] => [f.x + lx * c + lz * s, f.z - lx * s + lz * c];
  return [at(f.minX, f.minZ), at(f.maxX, f.minZ), at(f.maxX, f.maxZ), at(f.minX, f.maxZ)];
}

export function markKind(f: Footprint): MarkKind {
  if (f.model === 'bridge') return 'bridge';
  if (SMALL_MODELS.has(f.model) || SMALL_PIECES.has(f.piece)) return 'small';
  return (f.maxX - f.minX) * (f.maxZ - f.minZ) < SMALL_AREA ? 'small' : 'building';
}

/** O chão nivelado de um terreno, no mundo. */
export function yardCorners(site: Site): Corners {
  return [
    [-site.halfX, -site.halfZ],
    [site.halfX, -site.halfZ],
    [site.halfX, site.halfZ],
    [-site.halfX, site.halfZ],
  ].map(([lx, lz]) => {
    const p = fromSite(site, lx, lz);
    return [p.x, p.z] as const;
  });
}

/** Nome de um terreno no mapa: o do próprio terreno com inicial maiúscula, o `mapLabel`, ou nenhum. */
export function siteLabel(site: Site): string | null {
  if (site.mapLabel === false) return null;
  const name = site.mapLabel ?? site.name;
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/**
 * Junta tudo o que o mapa desenha de um mapa. `footprints`: as peças que entraram no mundo
 * (uma construção que não carregou não aparece). `mapName`: nome e kanji de outro mapa, pelo id.
 */
export function buildMapMarks(
  def: MapDefinition,
  footprints: readonly Footprint[],
  mapName: (id: string) => { name: string; kanji: string } | undefined,
): MapMarks {
  const gateSites = new Set(def.gates.map((g) => g.site));
  const yards = def.sites.filter((s) => !s.spans && !gateSites.has(s.name)).map(yardCorners);
  const buildings = footprints.map((f) => ({ kind: markKind(f), corners: footprintCorners(f) }));

  const labels: MapLabel[] = (def.places ?? []).map((p) => ({ text: p.name, x: p.x, z: p.z, rank: 'region' as const, weight: 0 }));
  for (const site of def.sites) {
    if (gateSites.has(site.name)) continue; // o portão já tem o nome do destino
    const text = siteLabel(site);
    if (text) labels.push({ text, x: site.x, z: site.z, rank: 'site', weight: site.halfX * site.halfZ });
  }

  const gates: MapGateMark[] = [];
  for (const gate of def.gates) {
    const site = def.sites.find((s) => s.name === gate.site);
    const to = mapName(gate.to.map);
    if (!site || !to) continue;
    // A frente do terreno olha para dentro do mapa: sai-se por trás
    const behind = fromSite(site, 0, -1);
    gates.push({ x: site.x, z: site.z, out: { x: behind.x - site.x, z: behind.z - site.z }, name: to.name, kanji: to.kanji });
  }
  return { yards, buildings, labels, gates };
}
