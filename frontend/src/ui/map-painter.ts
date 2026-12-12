import { Perlin } from '../core/noise';
import { palette } from '../data/palette';
import { MapCell, worldToMap, type MapData } from '../world/map-data';
import { MAP_REFERENCE_SIZE } from './map-view';
import type { MapWindow } from './map-view';
import { hexToRgb } from './paper';
import { text } from './strings';

const CONTOUR_STEP = 3; // metros entre curvas de nível

/** "Por cima": mistura uma camada de tinta sobre o que já está no pixel (r, g, b, alfa). */
function over(px: Float32Array, c: readonly number[], alpha: number): void {
  if (alpha <= 0) return;
  const a = px[3];
  const na = alpha + a * (1 - alpha);
  px[0] = (c[0] * alpha + px[0] * a * (1 - alpha)) / na;
  px[1] = (c[1] * alpha + px[1] * a * (1 - alpha)) / na;
  px[2] = (c[2] * alpha + px[2] * a * (1 - alpha)) / na;
  px[3] = na;
}

/**
 * Lados do relevo pintado (px): um para o mapa inteiro, com o traço de sempre, e um maior para o
 * zoom, com hachura, tracejado e curvas mais finas (vistos ampliados, voltam ao tamanho de sempre).
 */
export const MAP_PAINT_SIZE = { overview: 640, detail: 1280 } as const;

/** O papel de zoom de um mundo: cresce com ele, para o traço de perto não borrar. */
export function detailPaintSize(worldSize: number): number {
  return Math.round(MAP_PAINT_SIZE.detail * Math.min(2.25, Math.max(1, worldSize / MAP_REFERENCE_SIZE)));
}

/**
 * Pinta o mapa como tinta sobre papel: aguada azul na água, verde nos bosques, curvas de
 * nível tremidas, trilhas tracejadas, pinheirinhos e ondas. O fundo fica transparente, então
 * o papel do rolo aparece por baixo. Pinta uma vez; a moldura, o norte e os marcadores ficam
 * por cima, desenhados à parte (map-screen.ts), porque com zoom só um pedaço do mapa aparece.
 */
export function paintMap(data: MapData, size: number = MAP_PAINT_SIZE.overview): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  for (const _ of paintSteps(canvas, data, size)) {
    // tudo de uma vez
  }
  return canvas;
}

/**
 * O mesmo, aos pedaços, no tempo livre do navegador: o canvas sai na hora (vazio) e `done`
 * avisa quando a pintura acabou. Devolve uma função que desiste da pintura.
 */
export function paintMapLater(data: MapData, size: number, done: (canvas: HTMLCanvasElement) => void): { canvas: HTMLCanvasElement; cancel: () => void } {
  const canvas = document.createElement('canvas');
  const steps = paintSteps(canvas, data, size);
  let handle = 0;
  const idle = typeof requestIdleCallback === 'function';
  const schedule = (): void => {
    handle = idle ? requestIdleCallback(work, { timeout: 200 }) : window.setTimeout(work, 0);
  };
  const work = (): void => {
    const until = performance.now() + 8;
    while (performance.now() < until) {
      if (steps.next().done) return done(canvas);
    }
    schedule();
  };
  schedule();
  return { canvas, cancel: () => (idle ? cancelIdleCallback(handle) : clearTimeout(handle)) };
}

/** A pintura, parando a cada punhado de linhas (`yield`). */
function* paintSteps(canvas: HTMLCanvasElement, data: MapData, size: number): Generator<void, void, void> {
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  const noise = new Perlin(404);
  const { res } = data;
  const scale = (res - 1) / (size - 1);
  // Os sinais à mão (pinheiros, ondas) crescem com o papel; hachura, tracejado e linhas ficam
  // com o mesmo passo em pixels, então no papel maior saem mais finos
  const k = size / 640;
  // Com os traçados, as trilhas vão por cima como linha (paintMapPaths); sem eles, tracejado aqui
  const rasterTrails = data.paths.length === 0;

  // Campos da grade (0 ou 1 por célula), para interpolar sem função no meio do laço
  const n = res * res;
  const isWaterF = new Float32Array(n);
  const isGroveF = new Float32Array(n);
  const isTrailF = new Float32Array(n);
  const isSlopeF = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const c = data.cells[i];
    isWaterF[i] = c === MapCell.water ? 1 : 0;
    isGroveF[i] = c === MapCell.grove ? 1 : 0;
    isTrailF[i] = c === MapCell.trail ? 1 : 0;
    isSlopeF[i] = c === MapCell.slope ? 1 : 0;
  }
  // Onde cada coluna e linha de pixels cai na grade: célula e fração
  const cellOf = new Int32Array(size);
  const fracOf = new Float32Array(size);
  for (let p = 0; p < size; p++) {
    const g = p * scale;
    cellOf[p] = Math.min(res - 2, Math.floor(g));
    fracOf[p] = g - cellOf[p];
  }
  // Pesos da célula do pixel atual (o laço preenche antes de interpolar)
  let i00 = 0;
  let w00 = 0;
  let w10 = 0;
  let w01 = 0;
  let w11 = 0;
  const at = (x: number, y: number): void => {
    const tx = fracOf[x];
    const tz = fracOf[y];
    i00 = cellOf[x] + cellOf[y] * res;
    w00 = (1 - tx) * (1 - tz);
    w10 = tx * (1 - tz);
    w01 = (1 - tx) * tz;
    w11 = tx * tz;
  };
  const lerp = (f: ArrayLike<number>): number => f[i00] * w00 + f[i00 + 1] * w10 + f[i00 + res] * w01 + f[i00 + res + 1] * w11;

  // O ruído é de onda larga: amostrado numa grade de 1/4 e interpolado, sai igual e bem mais barato
  const NOISE_STEP = 4;
  const nres = Math.ceil(size / NOISE_STEP) + 2;
  const wobbleGrid = new Float32Array(nres * nres);
  const mottleGrid = new Float32Array(nres * nres);
  for (let j = 0; j < nres; j++) {
    for (let i = 0; i < nres; i++) {
      // Em frações do mapa, as mesmas frequências do mapa de 640 px
      const u = (i * NOISE_STEP) / size;
      const v = (j * NOISE_STEP) / size;
      wobbleGrid[i + j * nres] = noise.fbm2(u * 19.2, v * 19.2, 3);
      mottleGrid[i + j * nres] = noise.fbm2(u * 7.68 + 9, v * 7.68 + 9, 4);
    }
    if (j % 16 === 15) yield;
  }
  const sampleNoise = (grid: Float32Array, x: number, y: number): number => {
    const gx = x / NOISE_STEP;
    const gy = y / NOISE_STEP;
    const x0 = Math.floor(gx);
    const y0 = Math.floor(gy);
    const tx = gx - x0;
    const ty = gy - y0;
    const i = x0 + y0 * nres;
    return (grid[i] * (1 - tx) + grid[i + 1] * tx) * (1 - ty) + (grid[i + nres] * (1 - tx) + grid[i + nres + 1] * tx) * ty;
  };

  // Primeira passada: o que cada pixel é. O ruído treme as bordas, como tinta que escorre.
  const water = new Float32Array(size * size);
  const band = new Int16Array(size * size);
  const grove = new Float32Array(size * size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      at(x, y);
      const wobble = sampleNoise(wobbleGrid, x, y);
      const i = x + y * size;
      water[i] = lerp(isWaterF) + wobble * 0.12;
      grove[i] = lerp(isGroveF) + wobble * 0.25;
      band[i] = Math.floor((lerp(data.heights) + wobble * 0.5) / CONTOUR_STEP);
    }
    if (y % 32 === 31) yield;
  }

  const ink = hexToRgb(palette.ink);
  const blue = hexToRgb(palette.waterShallow);
  const green = hexToRgb(palette.moss);
  const brown = hexToRgb(palette.woodDry);
  const span = Math.max(1, data.maxHeight - data.minHeight);
  const img = ctx.createImageData(size, size);
  // O pixel sendo pintado: r, g, b e alfa
  const px = new Float32Array(4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = x + y * size;
      px.fill(0);
      at(x, y);
      const right = x + 1 < size ? i + 1 : i;
      const down = y + 1 < size ? i + size : i;
      const wet = water[i] > 0.5;
      const mottle = sampleNoise(mottleGrid, x, y);

      if (wet) {
        over(px, blue, 0.4 + mottle * 0.16);
      } else {
        const h = (lerp(data.heights) - data.minHeight) / span;
        over(px, green, 0.07 + mottle * 0.04);
        over(px, ink, h * 0.16);
        if (grove[i] > 0.5) over(px, green, 0.3 + mottle * 0.12);
        const slope = lerp(isSlopeF);
        // Encosta: hachuras finas na diagonal
        if (slope > 0.4 && (x + y * 2 + Math.round(mottle * 8)) % 7 < 2) over(px, ink, 0.3 * slope);
        if (band[i] !== band[right] || band[i] !== band[down]) over(px, ink, 0.3);
        if (rasterTrails && lerp(isTrailF) > 0.45 && Math.floor((x + y) / 7) % 2 === 0) over(px, brown, 0.6);
      }
      // Linha da costa: onde a água vira terra
      if (wet !== water[right] > 0.5 || wet !== water[down] > 0.5) over(px, ink, 0.8);

      const o = i * 4;
      img.data[o] = px[0];
      img.data[o + 1] = px[1];
      img.data[o + 2] = px[2];
      img.data[o + 3] = px[3] * 255;
    }
    if (y % 16 === 15) yield;
  }
  ctx.putImageData(img, 0, 0);

  // Sinais desenhados à mão: pinheiros nos bosques, ondas na água
  let seed = 9001;
  const rand = (): number => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = palette.ink;
  // Num mundo maior cabem mais sinais, mas não tantos que virem pontinhos
  const signs = Math.round(30 * Math.sqrt(data.size / MAP_REFERENCE_SIZE));
  const cell = size / signs;
  for (let cy = 0; cy < signs; cy++) {
    for (let cx = 0; cx < signs; cx++) {
      const x = (cx + 0.2 + rand() * 0.6) * cell;
      const y = (cy + 0.2 + rand() * 0.6) * cell;
      const i = Math.floor(x) + Math.floor(y) * size;
      const roll = rand();
      if (grove[i] > 0.62 && water[i] < 0.3) {
        const s = cell * (0.22 + rand() * 0.1);
        ctx.globalAlpha = 0.7;
        ctx.lineWidth = 1.3 * k;
        ctx.beginPath();
        ctx.moveTo(x - s, y);
        ctx.lineTo(x, y - s * 1.5);
        ctx.lineTo(x + s, y);
        ctx.moveTo(x - s * 0.8, y + s * 0.8);
        ctx.lineTo(x, y - s * 0.5);
        ctx.lineTo(x + s * 0.8, y + s * 0.8);
        ctx.moveTo(x, y + s * 0.8);
        ctx.lineTo(x, y + s * 1.5);
        ctx.stroke();
      } else if (water[i] > 0.85 && roll < 0.28) {
        const s = cell * 0.3;
        ctx.globalAlpha = 0.38;
        ctx.lineWidth = 1.1 * k;
        ctx.beginPath();
        ctx.moveTo(x - s, y);
        ctx.quadraticCurveTo(x - s / 2, y - s * 0.7, x, y);
        ctx.quadraticCurveTo(x + s / 2, y + s * 0.7, x + s, y);
        ctx.stroke();
      }
    }
  }

  ctx.globalAlpha = 1;
}

/**
 * Moldura dupla e o norte, por cima da janela do mapa (não andam com o zoom). `ctx` já em pixels
 * da tela; `side` é o lado da moldura nesses pixels.
 */
export function paintMapFrame(ctx: CanvasRenderingContext2D, side: number): void {
  const k = side / 640;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = palette.ink;
  ctx.globalAlpha = 0.75;
  ctx.lineWidth = 2.5 * k;
  ctx.strokeRect(2 * k, 2 * k, side - 4 * k, side - 4 * k);
  ctx.lineWidth = 1 * k;
  ctx.strokeRect(8 * k, 8 * k, side - 16 * k, side - 16 * k);
  ctx.globalAlpha = 0.85;
  ctx.fillStyle = palette.ink;
  ctx.font = `${Math.round(side * 0.042)}px "Yuji Syuku", "Hiragino Mincho ProN", "Yu Mincho", serif`;
  ctx.textAlign = 'center';
  const nx = side - side * 0.07;
  const ny = side * 0.13;
  ctx.fillText(text.map.north, nx, ny);
  ctx.lineWidth = 1.6 * k;
  ctx.beginPath();
  ctx.moveTo(nx, ny - side * 0.045);
  ctx.lineTo(nx, ny - side * 0.095);
  ctx.moveTo(nx - side * 0.012, ny - side * 0.078);
  ctx.lineTo(nx, ny - side * 0.097);
  ctx.lineTo(nx + side * 0.012, ny - side * 0.078);
  ctx.stroke();
  ctx.restore();
}

/**
 * As trilhas como linha tracejada, por cima da janela do mapa: a espessura acompanha a largura
 * do caminho, mas nunca some de longe nem engorda demais de perto. `side`: lado da moldura (px).
 */
export function paintMapPaths(ctx: CanvasRenderingContext2D, data: MapData, win: MapWindow, side: number): void {
  if (data.paths.length === 0) return;
  const pxPerMeter = side / (data.size * win.size);
  const unit = side / 640;
  ctx.save();
  ctx.strokeStyle = palette.woodDry;
  ctx.globalAlpha = 0.75;
  ctx.lineCap = 'butt';
  ctx.lineJoin = 'round';
  ctx.setLineDash([7 * unit, 6 * unit]);
  for (const path of data.paths) {
    ctx.lineWidth = Math.min(7 * unit, Math.max(2.2 * unit, path.width * pxPerMeter * 0.45));
    ctx.beginPath();
    path.points.forEach(([x, z], i) => {
      const { u, v } = worldToMap(data, x, z);
      const px = ((u - win.left) / win.size) * side;
      const py = ((v - win.top) / win.size) * side;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
  }
  ctx.restore();
}
