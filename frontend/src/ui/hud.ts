/**
 * HUD em HTML/CSS por cima do canvas: a linha de estado num canto (só com o debug ligado) e, se
 * pedido, o contador de FPS no outro.
 */
export class Hud {
  private readonly status: HTMLDivElement;
  private readonly fps: HTMLDivElement;

  constructor(root: HTMLElement) {
    this.status = document.createElement('div');
    this.status.className = 'hud-status';
    this.fps = document.createElement('div');
    this.fps.className = 'hud-fps';
    this.fps.hidden = true;
    root.append(this.status, this.fps);
  }

  private visible = true;
  private debug = false;

  setVisible(visible: boolean): void {
    this.visible = visible;
    this.status.hidden = !(this.visible && this.debug);
  }

  /** A linha de estado ("no chão · 3,2 m/s") é ferramenta de debug: aparece só com ele ligado. */
  setDebug(on: boolean): void {
    this.debug = on;
    this.status.hidden = !(this.visible && this.debug);
  }

  /** Contador de FPS (opção "Mostrar FPS"); null esconde. Fica à vista também nos menus. */
  setFps(text: string | null): void {
    this.fps.hidden = text === null;
    if (text !== null && this.fps.textContent !== text) this.fps.textContent = text;
  }

  setStatus(text: string): void {
    if (this.status.textContent !== text) this.status.textContent = text;
  }
}
