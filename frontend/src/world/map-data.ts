/**
 * Dados do mapa do menu: uma grade com altura, água, bosque e trilha, amostrada do mundo.
 * Não depende de three nem de DOM; quem pinta é ui/map-painter.ts.
 */
import type { Path } from './paths';

/** O quadrado do mundo que o mapa mostra: lado (m) e meio (a origem, se não for dito). */
export interface MapFrame {
  readonly size: number;
  readonly center?: { readonly x: number; readonly z: number };
}

/** De onde o mapa lê o mundo. Mundo quadrado de lado `size` (m), centrado em `center`. */
export interface MapSource extends MapFrame {
  heightAt(x: number, z: number): number;
  /** Tem água cobrindo o chão neste ponto? */
  waterAt(x: number, z: number): boolean;
  /** Lodo da maré: seco no mar médio, coberto na alta (vira margem no mapa). Opcional. */
  flatsAt?(x: number, z: number): boolean;
  /** 0 a 1; opcionais. */
  trailAt?(x: number, z: number): number;
  groveAt?(x: number, z: number): number;
  /** Os traçados das trilhas, se o mapa tiver: aí o mapa as desenha como linha, nítidas em qualquer zoom. */
  paths?: readonly Path[];
}

export const MapCell = { water: 0, shore: 1, field: 2, grove: 3, trail: 4, slope: 5 } as const;
export type MapCellKind = (typeof MapCell)[keyof typeof MapCell];

export interface MapData extends MapFrame {
  /** Amostras por lado. */
  readonly res: number;
  /** Lado do mundo (m). */
  readonly size: number;
  /** Meio do mundo (m). */
  readonly center: { readonly x: number; readonly z: number };
  /** Índice = ix + iz * res. Linha 0 é o norte (z mínimo), coluna 0 é o oeste. */
  readonly heights: Float32Array;
  readonly cells: Uint8Array;
  readonly minHeight: number;
  readonly maxHeight: number;
  readonly paths: readonly Path[];
}

const SLOPE_LIMIT = 0.55; // subida (m por m) a partir da qual o chão vira "encosta"
const SHORE_REACH = 2; // células de terra coladas na água que viram "margem"

export function buildMapData(src: MapSource, res = 160): MapData {
  const n = res * res;
  const heights = new Float32Array(n);
  const cells = new Uint8Array(n);
  const step = src.size / (res - 1);
  const center = src.center ?? { x: 0, z: 0 };
  const coordX = (i: number): number => center.x - src.size / 2 + i * step;
  const coordZ = (i: number): number => center.z - src.size / 2 + i * step;
  let minHeight = Infinity;
  let maxHeight = -Infinity;

  for (let iz = 0; iz < res; iz++) {
    for (let ix = 0; ix < res; ix++) {
      const h = src.heightAt(coordX(ix), coordZ(iz));
      heights[ix + iz * res] = h;
      minHeight = Math.min(minHeight, h);
      maxHeight = Math.max(maxHeight, h);
    }
  }

  const at = (ix: number, iz: number): number =>
    heights[Math.min(res - 1, Math.max(0, ix)) + Math.min(res - 1, Math.max(0, iz)) * res];
  for (let iz = 0; iz < res; iz++) {
    for (let ix = 0; ix < res; ix++) {
      const x = coordX(ix);
      const z = coordZ(iz);
      let kind: MapCellKind = MapCell.field;
      if (src.waterAt(x, z)) kind = MapCell.water;
      else if (src.flatsAt?.(x, z)) kind = MapCell.shore;
      else {
        const dx = (at(ix + 1, iz) - at(ix - 1, iz)) / (2 * step);
        const dz = (at(ix, iz + 1) - at(ix, iz - 1)) / (2 * step);
        if (Math.hypot(dx, dz) > SLOPE_LIMIT) kind = MapCell.slope;
        else if ((src.trailAt?.(x, z) ?? 0) > 0.55) kind = MapCell.trail;
        else if ((src.groveAt?.(x, z) ?? 0) > 0.6) kind = MapCell.grove;
      }
      cells[ix + iz * res] = kind;
    }
  }

  // Margem: terra plana encostada na água
  const shore: number[] = [];
  for (let iz = 0; iz < res; iz++) {
    for (let ix = 0; ix < res; ix++) {
      const i = ix + iz * res;
      if (cells[i] === MapCell.water || cells[i] === MapCell.slope) continue;
      search: for (let oz = -SHORE_REACH; oz <= SHORE_REACH; oz++) {
        for (let ox = -SHORE_REACH; ox <= SHORE_REACH; ox++) {
          const jx = ix + ox;
          const jz = iz + oz;
          if (jx < 0 || jz < 0 || jx >= res || jz >= res) continue;
          if (cells[jx + jz * res] === MapCell.water) {
            shore.push(i);
            break search;
          }
        }
      }
    }
  }
  for (const i of shore) cells[i] = MapCell.shore;

  return { res, size: src.size, center, heights, cells, minHeight, maxHeight, paths: src.paths ?? [] };
}

/**
 * Posição no mundo → posição no mapa, de 0 a 1. `u` cresce para o leste (direita) e `v`
 * para o sul (baixo), então o norte fica em cima. Pontos fora do mundo ficam presos na borda.
 */
export function worldToMap(frame: MapFrame, x: number, z: number): { u: number; v: number } {
  const clamp01 = (t: number): number => Math.min(1, Math.max(0, t));
  const { u, v } = mapPoint(frame, x, z);
  return { u: clamp01(u), v: clamp01(v) };
}

/** O mesmo, sem prender na borda: um ponto fora do mundo sai fora de 0 a 1. */
export function mapPoint(frame: MapFrame, x: number, z: number): { u: number; v: number } {
  return { u: (x - (frame.center?.x ?? 0)) / frame.size + 0.5, v: (z - (frame.center?.z ?? 0)) / frame.size + 0.5 };
}

/** Posição no mapa (0 a 1) → posição no mundo. */
export function mapToWorld(frame: MapFrame, u: number, v: number): { x: number; z: number } {
  return { x: (frame.center?.x ?? 0) + (u - 0.5) * frame.size, z: (frame.center?.z ?? 0) + (v - 0.5) * frame.size };
}

/** Célula mais próxima de um ponto do mundo. */
export function cellAt(data: MapData, x: number, z: number): MapCellKind {
  const { u, v } = worldToMap(data, x, z);
  const ix = Math.round(u * (data.res - 1));
  const iz = Math.round(v * (data.res - 1));
  return data.cells[ix + iz * data.res] as MapCellKind;
}
