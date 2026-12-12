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
/** O lado de mundo (m) para o qual os níveis acima foram pensados. */
export const MAP_REFERENCE_SIZE = 256;

/**
 * Os níveis de zoom de um mundo de lado `size`: de perto mostram sempre os mesmos metros. Um mundo
 * maior ganha um nível a mais no começo (ele inteiro).
 */
export function zoomLevelsFor(size: number): readonly number[] {
  const grow = size / MAP_REFERENCE_SIZE;
  return grow <= 1.2 ? MAP_ZOOM_LEVELS : [1, ...MAP_ZOOM_LEVELS.map((z) => z * grow)];
}
/** Quanto uma seta move: uma fração da janela visível. */
const PAN_STEP = 0.25;

export class MapView {
  private levelIndex = 0;
  /**
   * O ponto pedido para o centro (a Nagi, ao abrir). Pode estar além do que a borda deixa: no
   * mapa inteiro tudo fica no meio, mas ao ampliar pelo teclado a janela vai até ele.
   */
  private cu = 0.5;
  private cv = 0.5;

  constructor(private readonly levels: readonly number[] = MAP_ZOOM_LEVELS) {}

  get level(): number {
    return this.levelIndex;
  }

  get zoom(): number {
    return this.levels[this.levelIndex];
  }

  /** O centro de fato, já preso pela borda. */
  get center(): { u: number; v: number } {
    const half = 0.5 / this.zoom;
    const clamp = (t: number): number => Math.min(1 - half, Math.max(half, t));
    return { u: clamp(this.cu), v: clamp(this.cv) };
  }

  get window(): MapWindow {
    const size = 1 / this.zoom;
    const { u, v } = this.center;
    return { left: u - size / 2, top: v - size / 2, size };
  }

  /** Centra num ponto do mapa (o mais perto dele que a borda deixar). */
  focus(u: number, v: number): void {
    this.cu = Math.min(1, Math.max(0, u));
    this.cv = Math.min(1, Math.max(0, v));
  }

  /**
   * Um nível para dentro (+1) ou para fora (-1). `anchor`: o ponto da moldura que fica parado
   * (o cursor do mouse); sem ele, o zoom vai em direção ao centro pedido. Devolve false se já
   * estava no fim.
   */
  zoomBy(delta: number, anchor?: { x: number; y: number }): boolean {
    const next = Math.min(this.levels.length - 1, Math.max(0, this.levelIndex + Math.sign(delta)));
    if (next === this.levelIndex) return false;
    if (!anchor) {
      this.levelIndex = next;
      return true;
    }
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
    const half = size / 2;
    const nu = Math.min(1 - half, Math.max(half, u + dx * size));
    const nv = Math.min(1 - half, Math.max(half, v + dy * size));
    // Preso na borda (ou no mapa inteiro): não mexe, nem esquece o centro pedido
    if (Math.abs(nu - u) < 1e-9 && Math.abs(nv - v) < 1e-9) return false;
    // Mexeu: o centro pedido passa a ser o que se vê
    this.cu = nu;
    this.cv = nv;
    return true;
  }

  /** Um passo de seta: -1, 0 ou 1 em cada eixo. */
  step(sx: number, sy: number): boolean {
    return this.pan(sx * PAN_STEP, sy * PAN_STEP);
  }

  /** Prende o centro pedido no que a borda deixa. */
  private clamp(): void {
    const { u, v } = this.center;
    this.cu = u;
    this.cv = v;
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
