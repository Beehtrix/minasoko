import { worldToMap, type MapData } from '../../world/map-data';
import type { MapMarks } from '../../world/map-marks';
import { paintMapMarks } from '../map-marks-painter';
import { MAP_PAINT_SIZE, paintMap, paintMapFrame, paintMapLater, paintMapPaths } from '../map-painter';
import { MapView, lerpWindow, toView, type MapWindow } from '../map-view';
import type { NavCommand } from '../menu-nav';
import type { MenuSound } from '../menu-sounds';
import { text } from '../strings';
import { el, type MenuScreen } from './screen';

const t = text.map;
/** Duração da troca de janela (zoom ou seta), em ms. */
const GLIDE_MS = 200;
/** A roda do mouse troca no máximo um nível a cada tanto (o touchpad manda dezenas de eventos). */
const WHEEL_COOLDOWN_MS = 160;

/** O que a tela precisa do jogo: os dados do mapa (se a fase tiver) e onde a Nagi está. */
export interface MapProvider {
  /** null = fase sem mapa. Pode ser caro na primeira chamada; a tela só chama ao abrir. */
  data(): MapData | null;
  /** Construções, nomes e portões da fase. Sem isto, só o relevo. */
  marks?(): MapMarks | null;
  /** Posição no mundo e direção (radianos, 0 = +z/sul, como `PlayerController.facing`). */
  player(): { x: number; z: number; facing: number };
}

/**
 * Mapa pintado da região, com o marcador da Nagi. O norte fica em cima. Tem três níveis de
 * zoom (Q/E, LB/RB ou a roda do mouse) e abre centrado na Nagi; setas, analógico ou arrastar
 * com o mouse movem a janela.
 */
export class MapScreen implements MenuScreen {
  readonly title = t.title;
  readonly kanji = t.kanji;
  readonly hint = text.hints.map;
  readonly el = el('div', 'map');
  private readonly marker = el('div', 'map-marker');
  private readonly view = new MapView();
  private painted: MapData | null = null;
  private marks: MapMarks | null = null;
  private frame: HTMLDivElement | null = null;
  /** O relevo do mapa inteiro e o de zoom (traço mais fino), que entra por cima ao ampliar. */
  private terrain: HTMLCanvasElement | null = null;
  private detail: HTMLCanvasElement | null = null;
  /** O de zoom é pintado aos pedaços; até ficar pronto, o ampliado é o do mapa inteiro. */
  private detailReady = false;
  private cancelDetail: (() => void) | null = null;
  private overlay: HTMLCanvasElement | null = null;
  private resize: ResizeObserver | null = null;
  /** Onde a Nagi está no mapa (u, v), lido ao abrir. */
  private nagi = { u: 0.5, v: 0.5 };
  /** A janela na tela agora; desliza até `view.window`. */
  private shown: MapWindow = { left: 0, top: 0, size: 1 };
  private glide: { from: MapWindow; start: number } | null = null;
  private frameId = 0;
  private lastWheel = 0;
  private readonly reducedMotion = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

  constructor(
    private readonly provider: MapProvider,
    private readonly sound: (s: MenuSound) => void = () => {},
  ) {}

  open(): void {
    const data = this.provider.data();
    if (!data) {
      this.painted = null;
      this.frame = null;
      this.el.replaceChildren(el('p', 'menu-message', t.none));
      return;
    }
    if (data !== this.painted || !this.frame) this.build(data);
    this.marks = this.provider.marks?.() ?? null;
    const p = this.provider.player();
    this.nagi = worldToMap(data.size, p.x, p.z);
    // A ponta do marcador nasce apontando para cima (norte, -z)
    this.marker.style.setProperty('--turn', `${Math.PI - p.facing}rad`);
    this.view.focus(this.nagi.u, this.nagi.v);
    this.snap();
  }

  close(): void {
    cancelAnimationFrame(this.frameId);
    this.frameId = 0;
    this.glide = null;
  }

  command(cmd: NavCommand): boolean {
    if (!this.frame) return false;
    switch (cmd) {
      case 'next':
        return this.changed(this.view.zoomBy(1));
      case 'prev':
        return this.changed(this.view.zoomBy(-1));
      case 'up':
        return this.changed(this.view.step(0, -1));
      case 'down':
        return this.changed(this.view.step(0, 1));
      case 'left':
        return this.changed(this.view.step(-1, 0));
      case 'right':
        return this.changed(this.view.step(1, 0));
    }
    return false;
  }

  private build(data: MapData): void {
    this.painted = data;
    const frame = el('div', 'map-frame');
    const clip = el('div', 'map-clip');
    const terrain = paintMap(data, MAP_PAINT_SIZE.overview);
    this.cancelDetail?.();
    this.detailReady = false;
    const later = paintMapLater(data, MAP_PAINT_SIZE.detail, () => {
      this.cancelDetail = null;
      this.detailReady = true;
      this.render();
    });
    this.cancelDetail = later.cancel;
    const detail = later.canvas;
    terrain.className = detail.className = 'map-canvas';
    clip.append(terrain, detail);
    const overlay = el('canvas', 'map-overlay');
    frame.append(clip, overlay, this.marker);
    const legend = el('ul', 'map-legend');
    for (const [key, label] of Object.entries(t.legend)) {
      const item = el('li');
      item.append(el('span', `map-key map-key-${key}`), label);
      legend.append(item);
    }
    this.el.replaceChildren(frame, legend);
    this.frame = frame;
    this.terrain = terrain;
    this.detail = detail;
    this.overlay = overlay;
    this.listen(frame);
    this.resize?.disconnect();
    this.resize = typeof ResizeObserver === 'function' ? new ResizeObserver(() => this.drawOverlay()) : null;
    this.resize?.observe(frame);
  }

  /** Mouse: roda dá zoom no ponto do cursor; arrastar move a janela. */
  private listen(frame: HTMLDivElement): void {
    const at = (e: MouseEvent): { x: number; y: number } => {
      const r = frame.getBoundingClientRect();
      return { x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height };
    };
    frame.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        if (e.timeStamp - this.lastWheel < WHEEL_COOLDOWN_MS || e.deltaY === 0) return;
        this.lastWheel = e.timeStamp;
        if (this.changed(this.view.zoomBy(-Math.sign(e.deltaY), at(e)))) this.sound('move');
      },
      { passive: false },
    );
    let drag: { id: number; x: number; y: number } | null = null;
    frame.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY };
      frame.setPointerCapture(e.pointerId);
      frame.classList.add('dragging');
    });
    frame.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const r = frame.getBoundingClientRect();
      // Arrastar leva o papel junto com o mouse: a janela anda para o lado oposto
      const moved = this.view.pan(-(e.clientX - drag.x) / r.width, -(e.clientY - drag.y) / r.height);
      drag.x = e.clientX;
      drag.y = e.clientY;
      if (moved) this.snap();
    });
    const release = (e: PointerEvent): void => {
      if (!drag || e.pointerId !== drag.id) return;
      drag = null;
      frame.classList.remove('dragging');
    };
    frame.addEventListener('pointerup', release);
    frame.addEventListener('pointercancel', release);
  }

  /** A janela mudou: desliza até ela. */
  private changed(moved: boolean): boolean {
    if (!moved) return false;
    if (this.reducedMotion) {
      this.snap();
      return true;
    }
    this.glide = { from: this.shown, start: performance.now() };
    if (!this.frameId) this.frameId = requestAnimationFrame(this.tick);
    return true;
  }

  /** Vai direto para a janela pedida, sem deslizar. */
  private snap(): void {
    this.glide = null;
    this.shown = this.view.window;
    this.render();
  }

  private readonly tick = (now: number): void => {
    this.frameId = 0;
    if (!this.glide) return;
    const k = Math.min(1, (now - this.glide.start) / GLIDE_MS);
    const ease = 1 - (1 - k) ** 3;
    this.shown = lerpWindow(this.glide.from, this.view.window, ease);
    if (k >= 1) this.glide = null;
    else this.frameId = requestAnimationFrame(this.tick);
    this.render();
  };

  private render(): void {
    if (!this.terrain || !this.detail) return;
    const w = this.shown;
    const transform = `scale(${1 / w.size}) translate(${-w.left * 100}%, ${-w.top * 100}%)`;
    this.terrain.style.transform = this.detail.style.transform = transform;
    // De 1× a 1,6× o papel de zoom aparece aos poucos por cima do outro
    const fade = Math.min(1, Math.max(0, (1 / w.size - 1) / 0.6));
    this.detail.style.opacity = String(this.detailReady ? fade : 0);
    const m = toView(w, this.nagi.u, this.nagi.v);
    const inside = m.x >= -0.01 && m.x <= 1.01 && m.y >= -0.01 && m.y <= 1.01;
    this.marker.hidden = !inside;
    this.marker.style.left = `${m.x * 100}%`;
    this.marker.style.top = `${m.y * 100}%`;
    this.drawOverlay();
  }

  /** O que vai por cima do relevo: as trilhas e, parados, a moldura e o norte. */
  private drawOverlay(): void {
    const canvas = this.overlay;
    if (!canvas || !this.frame) return;
    const side = Math.round(this.frame.clientWidth * (window.devicePixelRatio || 1));
    if (side <= 0) return;
    if (canvas.width !== side) canvas.width = canvas.height = side;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, side, side);
    const data = this.painted;
    if (data) {
      const trails = (): void => paintMapPaths(ctx, data, this.shown, side);
      if (this.marks) {
        const dpr = side / this.frame.clientWidth;
        paintMapMarks(ctx, this.marks, { worldSize: data.size, win: this.shown, side, dpr }, trails);
      } else {
        trails();
      }
    }
    paintMapFrame(ctx, side);
  }
}
