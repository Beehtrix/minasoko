import { noise } from '../core/noise';
import { hexToRgb } from '../ui/paper';
import { palette } from '../data/palette';
import { SPEAKERS, type SpeakerId } from './speakers';
import { MOODS, type Mood } from './types';

/**
 * Os retratos já renderizados (tools/blender/build-portrait.py, WebP 600 × 800 com alfa), por quem e
 * por expressão. Quem não está aqui aparece como silhueta de nanquim, pintada na hora. Todos olham
 * para a direita (feitos para o lado esquerdo da tela); no lado direito a caixa espelha a imagem.
 */
export const PORTRAIT_ART: Partial<Record<SpeakerId, readonly Mood[]>> = {
  nagi: MOODS,
  mogu: MOODS,
  tsubame: MOODS,
  ume: MOODS,
  shio: MOODS,
  masu: MOODS,
};

/** Tamanho da silhueta provisória (px): a proporção do retrato, 3 por 4. */
const W = 360;
const H = 480;

const placeholders = new Map<string, string>();

/**
 * O retrato de `who` com a cara `mood` (sem ela, a neutra; sem retrato, a silhueta) para o lado
 * `side` da tela, e se a caixa deve espelhar a imagem (a silhueta já sai virada, com o kanji certo).
 */
export function portrait(who: SpeakerId, mood: Mood = 'neutral', side: 'left' | 'right' = 'left'): { src: string; flip: boolean } {
  const art = PORTRAIT_ART[who];
  const pick = art?.includes(mood) ? mood : art?.includes('neutral') ? 'neutral' : null;
  if (pick) return { src: `/assets/portraits/${who}-${pick}.webp`, flip: side === 'right' };
  const key = `${who}:${side}`;
  let src = placeholders.get(key);
  if (!src) {
    src = paintSilhouette(who, side === 'right').toDataURL();
    placeholders.set(key, src);
  }
  return { src, flip: false };
}

type Shape = (x: number, y: number) => number;

/** Distância (aproximada, em px) até a borda de uma elipse: negativa dentro. */
const ellipse =
  (cx: number, cy: number, rx: number, ry: number): Shape =>
  (x, y) =>
    (Math.hypot((x - cx) / rx, (y - cy) / ry) - 1) * Math.min(rx, ry);

const box =
  (x0: number, y0: number, x1: number, y1: number): Shape =>
  (x, y) => {
    const dx = Math.max(x0 - x, x - x1);
    const dy = Math.max(y0 - y, y - y1);
    return Math.hypot(Math.max(dx, 0), Math.max(dy, 0)) + Math.min(Math.max(dx, dy), 0);
  };

const union =
  (...shapes: Shape[]): Shape =>
  (x, y) =>
    Math.min(...shapes.map((s) => s(x, y)));

/** O busto de cada forma: gente (cabeça, pescoço, ombros) ou kappa (cabeção, bico, casco). */
const BUSTS: Record<'person' | 'kappa', Shape> = {
  person: union(ellipse(180, 172, 64, 78), ellipse(172, 150, 72, 70), box(152, 220, 208, 310), ellipse(180, 478, 172, 150)),
  kappa: union(ellipse(180, 205, 96, 92), ellipse(270, 232, 40, 15), ellipse(150, 430, 175, 140), ellipse(186, 485, 150, 150)),
};

/**
 * A silhueta provisória: o busto em aguada de nanquim (borda irregular de pincel, tom variando
 * com ruído), o kanji do nome em papel no peito e, no kappa, o prato claro no alto da cabeça.
 */
export function paintSilhouette(who: SpeakerId, mirror = false): HTMLCanvasElement {
  const speaker = SPEAKERS[who];
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d')!;
  const img = ctx.createImageData(W, H);
  const shape = BUSTS[speaker.shape];
  const ink = hexToRgb(palette.ink);
  const wash = hexToRgb(palette.nagiSuit);
  const seed = who.length * 17.3;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      // A borda treme como pincel; o tom, como aguada
      const d = shape(mirror ? W - 1 - x : x, y) + noise.fbm2(x * 0.035 + seed, y * 0.035, 3) * 9;
      const a = Math.min(1, Math.max(0, -d / 2.5));
      if (a <= 0) continue;
      const t = 0.5 + 0.5 * noise.fbm2(x * 0.012 - seed, y * 0.012, 4);
      const i = (y * W + x) * 4;
      for (let c = 0; c < 3; c++) img.data[i + c] = ink[c] + (wash[c] - ink[c]) * t * 0.6;
      img.data[i + 3] = 255 * a * 0.94;
    }
  }
  ctx.putImageData(img, 0, 0);
  ctx.fillStyle = palette.shoji;
  if (speaker.shape === 'kappa') {
    ctx.globalAlpha = 0.5;
    ctx.beginPath();
    ctx.ellipse(180, 116, 74, 20, 0, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 0.45;
  ctx.font = '86px "Yuji Syuku", "Hiragino Mincho ProN", serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(speaker.kanji, 180, 400);
  ctx.globalAlpha = 1;
  return canvas;
}
