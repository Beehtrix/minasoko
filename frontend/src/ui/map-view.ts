/**
 * A janela do mapa: quanto dele aparece na moldura e onde. Só contas, sem DOM.
 *
 * Coordenadas do mapa (u, v) vão de 0 a 1, como em `worldToMap` (u = leste, v = sul). As da
 * moldura (x, y) também: 0 a 1 de um lado a outro dela.
 */

/** O pedaço do mapa que aparece: canto de cima à esquerda e lado (frações do mapa). */
export interface MapWindow {
  readonly left: number;
  readonly top: number;
  readonly size: number;
}

/** Ampliação de cada nível: a região inteira, um bairro, de perto. */
export const MAP_ZOOM_LEVELS = [1, 2.5, 5] as const;
/** Quanto uma seta move: uma fração da janela visível. */
const PAN_STEP = 0.25;

export class MapView {
  private levelIndex = 0;
  private cu = 0.5;
  private cv = 0.5;

  constructor(private readonly levels: readonly number[] = MAP_ZOOM_LEVELS) {}

  get level(): number {
    return this.levelIndex;
  }

  get zoom(): number {
    return this.levels[this.levelIndex];
  }

  get center(): { u: number; v: number } {
    return { u: this.cu, v: this.cv };
  }

  get window(): MapWindow {
    const size = 1 / this.zoom;
    return { left: this.cu - size / 2, top: this.cv - size / 2, size };
  }

  /** Centra num ponto do mapa (o mais perto dele que a borda deixar). */
  focus(u: number, v: number): void {
    this.cu = u;
    this.cv = v;
    this.clamp();
  }

  /**
   * Um nível para dentro (+1) ou para fora (-1). `anchor`: o ponto da moldura que fica parado
   * (o cursor do mouse); sem ele, o centro. Devolve false se já estava no fim.
   */
  zoomBy(delta: number, anchor: { x: number; y: number } = { x: 0.5, y: 0.5 }): boolean {
    const next = Math.min(this.levels.length - 1, Math.max(0, this.levelIndex + Math.sign(delta)));
    if (next === this.levelIndex) return false;
    const p = toMap(this.window, anchor.x, anchor.y);
    this.levelIndex = next;
    // O ponto sob a âncora continua sob ela
    const size = 1 / this.zoom;
    this.cu = p.u - (anchor.x - 0.5) * size;
    this.cv = p.v - (anchor.y - 0.5) * size;
    this.clamp();
    return true;
  }

  /** Move a janela em frações da moldura. Devolve false se não saiu do lugar (borda, ou mapa inteiro). */
  pan(dx: number, dy: number): boolean {
    const { u, v } = this.center;
    const size = 1 / this.zoom;
    this.cu += dx * size;
    this.cv += dy * size;
    this.clamp();
    return Math.abs(this.cu - u) > 1e-9 || Math.abs(this.cv - v) > 1e-9;
  }

  /** Um passo de seta: -1, 0 ou 1 em cada eixo. */
  step(sx: number, sy: number): boolean {
    return this.pan(sx * PAN_STEP, sy * PAN_STEP);
  }

  /** A janela nunca sai do mapa. */
  private clamp(): void {
    const half = 0.5 / this.zoom;
    this.cu = Math.min(1 - half, Math.max(half, this.cu));
    this.cv = Math.min(1 - half, Math.max(half, this.cv));
  }
}

/** Ponto do mapa → ponto da moldura (pode cair fora de 0..1, se estiver fora da janela). */
export function toView(win: MapWindow, u: number, v: number): { x: number; y: number } {
  return { x: (u - win.left) / win.size, y: (v - win.top) / win.size };
}

/** Ponto da moldura → ponto do mapa. */
export function toMap(win: MapWindow, x: number, y: number): { u: number; v: number } {
  return { u: win.left + x * win.size, v: win.top + y * win.size };
}

/**
 * Entre duas janelas, com `t` de 0 a 1. Interpolar canto e lado em linha reta mantém parado o
 * ponto que o zoom ancorou, durante todo o caminho.
 */
export function lerpWindow(a: MapWindow, b: MapWindow, t: number): MapWindow {
  return {
    left: a.left + (b.left - a.left) * t,
    top: a.top + (b.top - a.top) * t,
    size: a.size + (b.size - a.size) * t,
  };
}
