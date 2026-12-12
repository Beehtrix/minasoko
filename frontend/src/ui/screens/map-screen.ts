import { mapPoint, mapToWorld, worldToMap, type MapData } from '../../world/map-data';
import type { MapMarks } from '../../world/map-marks';
import { paintMapCrosshair, paintMapGoal, paintMapMarks, paintMapPin } from '../map-marks-painter';
import { MAP_PAINT_SIZE, detailPaintSize, paintMap, paintMapFrame, paintMapLater, paintMapPaths } from '../map-painter';
import { MapView, zoomLevelsFor, lerpWindow, toMap, toView, type MapWindow } from '../map-view';
import type { NavCommand } from '../menu-nav';
import type { MenuSound } from '../menu-sounds';
import { text } from '../strings';
import { el, type MenuScreen } from './screen';

const t = text.map;
/** Duração da troca de janela (zoom ou seta), em ms. */
const GLIDE_MS = 200;
/** A roda do mouse troca no máximo um nível a cada tanto (o touchpad manda dezenas de eventos). */
const WHEEL_COOLDOWN_MS = 160;
/** Até onde o mouse anda (px) e ainda conta como clique, não como arrastar. */
const CLICK_SLOP = 5;
/** Marcar perto do marcador (m, ou px da moldura, o que for maior) tira ele. */
const PIN_REACH_M = 6;
const PIN_REACH_PX = 14;

/** O objetivo da história: o que fazer, e onde (aqui, ou o nome do outro mapa). */
export interface MapGoalState {
  text: string;
  here: { x: number; z: number } | null;
  elsewhere: string | null;
}

/** O marcador, do ponto de vista do mapa aberto: aqui (onde) ou em outro mapa (o nome dele). */
export interface MapPinState {
  here: { x: number; z: number } | null;
  elsewhere: string | null;
}

/** O que a tela precisa do jogo: os dados do mapa (se a fase tiver) e onde a Nagi está. */
export interface MapProvider {
  /** null = fase sem mapa. Pode ser caro na primeira chamada; a tela só chama ao abrir. */
  data(): MapData | null;
  /** Construções, nomes e portões da fase. Sem isto, só o relevo. */
  marks?(): MapMarks | null;
  /** Posição no mundo e direção (radianos, 0 = +z/sul, como `PlayerController.facing`). */
  player(): { x: number; z: number; facing: number };
  /** O marcador do jogador. Sem isto, o mapa não marca. */
  pin?(): MapPinState;
  /** Põe o marcador neste mapa (um só: o de antes sai), ou tira (null). */
  setPin?(at: { x: number; z: number } | null): void;
  /** O objetivo atual da história; null quando não há (ou já se cumpriram todos). */
  goal?(): MapGoalState | null;
}

/**
 * Mapa pintado da região, com o marcador da Nagi. O norte fica em cima. Ocupa a janela de borda a
 * borda, no mesmo biombo de papel do inventário: o mapa grande à esquerda, o rumo e a legenda ao lado. Tem três níveis de
 * zoom (Q/E, LB/RB ou a roda do mouse) e abre centrado na Nagi; setas, analógico ou arrastar
 * com o mouse movem a janela. Enter (ou um clique) põe o marcador do jogador; de novo em cima
 * dele, tira.
 */
export class MapScreen implements MenuScreen {
  readonly title = t.title;
  readonly kanji = t.kanji;
  readonly hint = text.hints.map;
  readonly layout = 'full' as const;
  readonly el = el('div', 'map');
  private readonly marker = el('div', 'map-marker');
  private view = new MapView();
  private painted: MapData | null = null;
  private marks: MapMarks | null = null;
  private pin: MapPinState = { here: null, elsewhere: null };
  private readonly pinNote = el('p', 'map-pin-note');
  private goal: MapGoalState | null = null;
  private readonly goalNote = el('p', 'map-goal-note');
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
    this.readPin();
    this.goal = this.provider.goal?.() ?? null;
    this.goalNote.hidden = !this.goal;
    if (this.goal) this.goalNote.textContent = `${t.goal}: ${this.goal.text}${this.goal.elsewhere ? ` (${this.goal.elsewhere})` : ''}`;
    const p = this.provider.player();
    this.nagi = worldToMap(data, p.x, p.z);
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
      case 'confirm':
        // No mapa inteiro não há mira: Enter primeiro aproxima (até a Nagi)
        if (this.view.level === 0) return this.changed(this.view.zoomBy(1));
        return this.togglePin(this.view.center.u, this.view.center.v) !== null;
    }
    return false;
  }

  private readPin(): void {
    this.pin = this.provider.pin?.() ?? { here: null, elsewhere: null };
    this.pinNote.hidden = !this.pin.elsewhere;
    this.pinNote.textContent = this.pin.elsewhere ? `${t.pinElsewhere} ${this.pin.elsewhere}` : '';
  }

  /** Marca no ponto (u, v) do mapa, ou tira o marcador se ele já estiver ali. */
  private togglePin(u: number, v: number): 'placed' | 'removed' | null {
    const data = this.painted;
    if (!data || !this.provider.setPin || !this.frame) return null;
    const { x, z } = mapToWorld(data, u, v);
    const here = this.pin.here;
    const metersPerPx = (data.size * this.shown.size) / this.frame.clientWidth;
    const reach = Math.max(PIN_REACH_M, PIN_REACH_PX * metersPerPx);
    const removing = !!here && Math.hypot(here.x - x, here.z - z) <= reach;
    this.provider.setPin(removing ? null : { x, z });
    this.readPin();
    this.drawOverlay();
    return removing ? 'removed' : 'placed';
  }

  private build(data: MapData): void {
    this.painted = data;
    this.view = new MapView(zoomLevelsFor(data.size));
    const frame = el('div', 'map-frame');
    const clip = el('div', 'map-clip');
    const terrain = paintMap(data, MAP_PAINT_SIZE.overview);
    this.cancelDetail?.();
    this.detailReady = false;
    const later = paintMapLater(data, detailPaintSize(data.size), () => {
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
    const side = el('div', 'map-side');
    side.append(this.goalNote, legend, this.pinNote);
    this.el.replaceChildren(frame, side);
    this.frame = frame;
    this.terrain = terrain;
    this.detail = detail;
    this.overlay = overlay;
    this.listen(frame);
    this.resize?.disconnect();
    this.resize = typeof ResizeObserver === 'function' ? new ResizeObserver(() => this.drawOverlay()) : null;
    this.resize?.observe(frame);
  }

  /** Mouse: roda dá zoom no ponto do cursor; arrastar move a janela; clicar marca. */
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
    let drag: { id: number; x: number; y: number; travel: number } | null = null;
    frame.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY, travel: 0 };
      frame.setPointerCapture(e.pointerId);
      frame.classList.add('dragging');
    });
    frame.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const r = frame.getBoundingClientRect();
      // Arrastar leva o papel junto com o mouse: a janela anda para o lado oposto
      const moved = this.view.pan(-(e.clientX - drag.x) / r.width, -(e.clientY - drag.y) / r.height);
      drag.travel += Math.hypot(e.clientX - drag.x, e.clientY - drag.y);
      drag.x = e.clientX;
      drag.y = e.clientY;
      if (moved) this.snap();
    });
    const release = (e: PointerEvent, click: boolean): void => {
      if (!drag || e.pointerId !== drag.id) return;
      const clicked = click && drag.travel <= CLICK_SLOP;
      drag = null;
      frame.classList.remove('dragging');
      if (!clicked) return;
      const p = at(e);
      const m = toMap(this.shown, p.x, p.y);
      const done = this.togglePin(m.u, m.v);
      if (done) this.sound(done === 'placed' ? 'confirm' : 'back');
    };
    frame.addEventListener('pointerup', (e) => release(e, true));
    frame.addEventListener('pointercancel', (e) => release(e, false));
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
      const dpr = side / this.frame.clientWidth;
      if (this.marks) paintMapMarks(ctx, this.marks, { worldSize: data.size, center: data.center, win: this.shown, side, dpr }, trails);
      else trails();
      // Com zoom, a mira no meio mostra onde o Enter marca
      if (this.provider.setPin && this.shown.size < 0.95) paintMapCrosshair(ctx, side / 2, side / 2, dpr);
      const goal = this.goal?.here;
      if (goal) {
        const at = mapPoint(data, goal.x, goal.z);
        const g = toView(this.shown, at.u, at.v);
        if (g.x > -0.05 && g.x < 1.05 && g.y > -0.05 && g.y < 1.05) paintMapGoal(ctx, g.x * side, g.y * side, dpr);
      }
      const pin = this.pin.here;
      if (pin) {
        const at = mapPoint(data, pin.x, pin.z);
        const p = toView(this.shown, at.u, at.v);
        if (p.x > -0.05 && p.x < 1.05 && p.y > -0.05 && p.y < 1.05) paintMapPin(ctx, p.x * side, p.y * side, dpr);
      }
    }
    paintMapFrame(ctx, side);
  }
}
