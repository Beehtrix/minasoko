import { palette } from '../data/palette';
import type { Corners, MapLabel, MapMarks } from '../world/map-marks';
import { MAP_REFERENCE_SIZE, type MapWindow } from './map-view';

const FONT = '"Yuji Syuku", "Hiragino Mincho ProN", "Yu Mincho", serif';
/** Tamanho das letras (px de CSS): bairro, portão, construção. */
const TEXT_SIZE = { region: 16, gate: 14, site: 12.5 } as const;
/** Os nomes das construções aparecem a partir deste zoom (entram aos poucos). */
const SITE_LABEL_ZOOM = 1.7;
/** As miudezas (lanterna, oratório, tralha), a partir deste. */
const SMALL_ZOOM = 3.3;

/** Onde estão a janela e a moldura: lado do mundo (m), janela, lado da moldura (px) e px por px de CSS. */
export interface MarksView {
  worldSize: number;
  /** Meio do mundo (m); sem isto, a origem. */
  center?: { x: number; z: number };
  win: MapWindow;
  side: number;
  dpr: number;
}

const fadeIn = (zoom: number, from: number): number => Math.min(1, Math.max(0, (zoom - from) / 0.6));

/**
 * Pinta por cima do relevo, em pixels da moldura: chão batido dos terrenos, plantas das
 * construções, portões e nomes. `under` é chamado entre o chão e as plantas (as trilhas).
 */
export function paintMapMarks(ctx: CanvasRenderingContext2D, marks: MapMarks, view: MarksView, under?: () => void): void {
  const { worldSize, win, side, dpr } = view;
  const mid = view.center ?? { x: 0, z: 0 };
  // Em metros: os nomes entram quando a janela mostra o mesmo pedaço de chão, seja qual for o mundo
  const zoom = MAP_REFERENCE_SIZE / (worldSize * win.size);
  const toPx = (x: number, z: number): [number, number] => [(((x - mid.x) / worldSize + 0.5 - win.left) / win.size) * side, (((z - mid.z) / worldSize + 0.5 - win.top) / win.size) * side];
  const polygon = (corners: Corners): void => {
    ctx.beginPath();
    corners.forEach(([x, z], i) => {
      const [px, py] = toPx(x, z);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
  };

  ctx.save();
  ctx.lineJoin = 'round';
  // Chão batido: só uma mancha clara, para o bairro aparecer de longe
  ctx.fillStyle = palette.woodDry;
  ctx.globalAlpha = 0.13;
  for (const yard of marks.yards) {
    polygon(yard);
    ctx.fill();
  }
  ctx.restore();

  under?.();

  ctx.save();
  ctx.lineJoin = 'round';
  ctx.strokeStyle = palette.ink;
  const small = fadeIn(zoom, SMALL_ZOOM);
  for (const b of marks.buildings) {
    if (b.kind === 'small') {
      if (small <= 0) continue;
      ctx.globalAlpha = 0.55 * small;
      ctx.fillStyle = palette.ink;
      polygon(b.corners);
      ctx.fill();
      continue;
    }
    polygon(b.corners);
    if (b.kind === 'bridge') {
      // Ponte: tábua clara com borda de tinta, por cima da água
      ctx.globalAlpha = 0.9;
      ctx.fillStyle = palette.shoji;
      ctx.fill();
      ctx.lineWidth = 1.2 * dpr;
      ctx.stroke();
    } else {
      ctx.globalAlpha = 0.62;
      ctx.fillStyle = palette.ink;
      ctx.fill();
      ctx.globalAlpha = 0.85;
      ctx.lineWidth = 0.9 * dpr;
      ctx.stroke();
    }
  }
  ctx.restore();

  // Nomes: quem vem antes na fila tem preferência; um nome que encosta em outro já escrito some
  const placed: Rect[] = [];
  const inset = 12 * dpr;
  const writer = new LabelWriter(ctx, placed, { min: inset, max: side - inset }, dpr);

  // Portões: torii vermelho, seta para fora e o nome do destino. Fora da janela, presos na borda
  const margin = 22 * dpr;
  const gates = marks.gates.map((gate) => {
    const [gx, gy] = toPx(gate.x, gate.z);
    const x = Math.min(side - margin, Math.max(margin, gx));
    const y = Math.min(side - margin, Math.max(margin, gy));
    const away = x !== gx || y !== gy;
    // Na borda, a seta aponta para onde o portão está; dentro, para onde ele leva
    const dx = away ? gx - x : gate.out.x;
    const dy = away ? gy - y : gate.out.z;
    const len = Math.hypot(dx, dy) || 1;
    // O torii e a seta ficam reservados: nenhum nome passa por cima
    placed.push(rectAround(x, y, 9 * dpr, 9 * dpr), rectAround(x + (dx / len) * 17 * dpr, y + (dy / len) * 17 * dpr, 7 * dpr, 7 * dpr));
    return { gate, x, y, dx: dx / len, dy: dy / len, away };
  });
  for (const { x, y, dx, dy, away } of gates) {
    ctx.save();
    ctx.globalAlpha = away ? 0.75 : 1;
    toriiGlyph(ctx, x, y, 7 * dpr);
    arrow(ctx, x + dx * 11 * dpr, y + dy * 11 * dpr, dx, dy, 12 * dpr, dpr);
    ctx.restore();
  }

  for (const label of marks.labels) {
    if (label.rank !== 'region') continue;
    const [px, py] = toPx(label.x, label.z);
    writer.write(label.text, [[px, py]], TEXT_SIZE.region, 1, 2);
  }

  for (const { gate, x, y, dx, dy } of gates) {
    // Depois da ponta da seta (ou do lado de dentro, se não couber), sem encostar no torii
    const beyond = (sx: number, sy: number, gap: number): Spot => (hw, hh) => {
      const reach = gap + Math.abs(sx) * hw + Math.abs(sy) * hh;
      return [x + sx * reach, y + sy * reach];
    };
    writer.write(
      `${gate.name} ${gate.kanji}`,
      [beyond(dx, dy, 26 * dpr), beyond(-dx, -dy, 12 * dpr), beyond(0, 1, 12 * dpr), beyond(0, -1, 12 * dpr)],
      TEXT_SIZE.gate,
      1,
      0,
    );
  }

  const sites = fadeIn(zoom, SITE_LABEL_ZOOM);
  if (sites > 0.02) {
    const byWeight = marks.labels.filter((l: MapLabel) => l.rank === 'site').sort((a, b) => b.weight - a.weight);
    for (const label of byWeight) {
      const [px, py] = toPx(label.x, label.z);
      writer.write(label.text, [[px, py]], TEXT_SIZE.site, sites, 0);
    }
  }
}

/** Onde escrever: um ponto, ou uma conta a partir da meia largura e meia altura do texto. */
type Spot = readonly [number, number] | ((hw: number, hh: number) => readonly [number, number]);

/** O marcador do jogador: uma gota de tinta vermelha com a ponta em (x, y), como um alfinete. */
export function paintMapPin(ctx: CanvasRenderingContext2D, x: number, y: number, dpr: number): void {
  const r = 7 * dpr;
  const cy = y - r * 1.9;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.bezierCurveTo(x - r * 0.35, cy + r * 1.2, x - r, cy + r * 0.6, x - r, cy);
  ctx.arc(x, cy, r, Math.PI, 0);
  ctx.bezierCurveTo(x + r, cy + r * 0.6, x + r * 0.35, cy + r * 1.2, x, y);
  ctx.closePath();
  ctx.fillStyle = palette.danger;
  ctx.strokeStyle = palette.shoji;
  ctx.lineWidth = 2 * dpr;
  ctx.stroke();
  ctx.fill();
  ctx.beginPath();
  ctx.arc(x, cy, r * 0.38, 0, Math.PI * 2);
  ctx.fillStyle = palette.shoji;
  ctx.fill();
  ctx.restore();
}

/** O objetivo da história: um selo redondo dourado com anel, como a luz das lanternas. */
export function paintMapGoal(ctx: CanvasRenderingContext2D, x: number, y: number, dpr: number): void {
  const r = 7.5 * dpr;
  ctx.save();
  // Halo largo, para achar de longe
  ctx.globalAlpha = 0.35;
  ctx.fillStyle = palette.lanternLight;
  ctx.beginPath();
  ctx.arc(x, y, r * 2, 0, Math.PI * 2);
  ctx.fill();
  ctx.globalAlpha = 1;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fillStyle = palette.lanternLight;
  ctx.strokeStyle = palette.ink;
  ctx.lineWidth = 2 * dpr;
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x, y, r * 0.4, 0, Math.PI * 2);
  ctx.fillStyle = palette.ink;
  ctx.fill();
  ctx.restore();
}

/** A mira no meio da janela: quatro traços em volta de um vão. */
export function paintMapCrosshair(ctx: CanvasRenderingContext2D, x: number, y: number, dpr: number): void {
  const gap = 4 * dpr;
  const len = 7 * dpr;
  ctx.save();
  ctx.lineCap = 'round';
  for (const [color, width, alpha] of [
    [palette.shoji, 3.5, 0.7],
    [palette.ink, 1.5, 0.8],
  ] as const) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width * dpr;
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    for (const [dx, dy] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ]) {
      ctx.moveTo(x + dx * gap, y + dy * gap);
      ctx.lineTo(x + dx * (gap + len), y + dy * (gap + len));
    }
    ctx.stroke();
  }
  ctx.restore();
}

interface Rect {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

const rectAround = (x: number, y: number, hw: number, hh: number): Rect => ({ x0: x - hw, y0: y - hh, x1: x + hw, y1: y + hh });
const overlaps = (a: Rect, b: Rect): boolean => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;

/** Escreve nomes com halo de papel, sem sobrepor e sem sair da moldura. */
class LabelWriter {
  constructor(
    private readonly ctx: CanvasRenderingContext2D,
    private readonly placed: Rect[],
    private readonly bounds: { min: number; max: number },
    private readonly dpr: number,
  ) {}

  /** Tenta cada lugar, na ordem; escreve no primeiro que cabe. `spacing`: entre letras (px de CSS). */
  write(text: string, spots: readonly Spot[], size: number, alpha: number, spacing: number): boolean {
    const { ctx, dpr } = this;
    ctx.save();
    ctx.font = `${Math.round(size * dpr)}px ${FONT}`;
    ctx.letterSpacing = `${spacing * dpr}px`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const hw = ctx.measureText(text).width / 2 + 3 * dpr;
    const hh = size * dpr * 0.62;
    for (const spot of spots) {
      const [x, y] = typeof spot === 'function' ? spot(hw, hh) : spot;
      const rect = rectAround(x, y, hw, hh);
      if (rect.x0 < this.bounds.min || rect.y0 < this.bounds.min || rect.x1 > this.bounds.max || rect.y1 > this.bounds.max) continue;
      if (this.placed.some((r) => overlaps(r, rect))) continue;
      this.placed.push(rect);
      ctx.globalAlpha = 0.85 * alpha;
      ctx.strokeStyle = palette.shoji;
      ctx.lineWidth = 4 * dpr;
      ctx.lineJoin = 'round';
      ctx.strokeText(text, x, y);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = palette.ink;
      ctx.fillText(text, x, y);
      ctx.restore();
      return true;
    }
    ctx.restore();
    return false;
  }
}

/** Um torii a pincel, centrado em (x, y), com meia largura `r`. */
function toriiGlyph(ctx: CanvasRenderingContext2D, x: number, y: number, r: number): void {
  ctx.save();
  ctx.strokeStyle = palette.shoji;
  ctx.fillStyle = palette.danger;
  ctx.lineCap = 'round';
  // Halo de papel por baixo, para o vermelho não sumir no verde do bosque
  ctx.lineWidth = r * 0.5;
  const shape = (): void => {
    ctx.beginPath();
    // kasagi (a trave de cima, com as pontas erguidas)
    ctx.moveTo(x - r * 1.15, y - r * 0.72);
    ctx.quadraticCurveTo(x, y - r * 0.5, x + r * 1.15, y - r * 0.72);
    ctx.lineTo(x + r * 1.05, y - r * 0.42);
    ctx.quadraticCurveTo(x, y - r * 0.25, x - r * 1.05, y - r * 0.42);
    ctx.closePath();
    // nuki (a trave de baixo)
    ctx.rect(x - r * 0.85, y - r * 0.12, r * 1.7, r * 0.2);
    // os dois pilares
    ctx.rect(x - r * 0.62, y - r * 0.4, r * 0.24, r * 1.35);
    ctx.rect(x + r * 0.38, y - r * 0.4, r * 0.24, r * 1.35);
  };
  shape();
  ctx.stroke();
  shape();
  ctx.fill();
  ctx.restore();
}

/** Seta de tinta vermelha começando em (x, y), na direção (dx, dy). */
function arrow(ctx: CanvasRenderingContext2D, x: number, y: number, dx: number, dy: number, length: number, dpr: number): void {
  const ex = x + dx * length;
  const ey = y + dy * length;
  const head = 4.5 * dpr;
  ctx.save();
  ctx.strokeStyle = palette.danger;
  ctx.lineWidth = 2 * dpr;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(ex, ey);
  ctx.moveTo(ex - dx * head - dy * head * 0.8, ey - dy * head + dx * head * 0.8);
  ctx.lineTo(ex, ey);
  ctx.lineTo(ex - dx * head + dy * head * 0.8, ey - dy * head - dx * head * 0.8);
  ctx.stroke();
  ctx.restore();
}
