/**
 * Entrada unificada: teclado + mouse (pointer lock) + Gamepad API.
 * Ações "de toque" (pular, atacar...) ficam num buffer curto e são consumidas
 * pelo passo fixo, então nenhum aperto se perde entre frames.
 */
export type Action = 'jump' | 'attack' | 'roll' | 'lockOn' | 'interact' | 'crouch' | 'debug';

const KEY_ACTIONS: Record<string, Action> = {
  Space: 'jump',
  KeyJ: 'attack',
  KeyK: 'roll',
  KeyQ: 'lockOn',
  KeyE: 'interact',
  KeyC: 'crouch',
  Backquote: 'debug',
};

// Layout padrão (Xbox): 0=A 1=B 2=X 3=Y 4=LB 5=RB 9=Start
const PAD_ACTIONS: Partial<Record<number, Action>> = {
  0: 'jump',
  2: 'attack',
  1: 'roll',
  4: 'lockOn',
  3: 'interact',
  11: 'crouch', // analógico direito pressionado
  8: 'debug',
};

const BUFFER_TIME = 0.15; // segundos que um aperto fica válido
const DEADZONE = 0.18;

export class Input {
  readonly move = { x: 0, y: 0 }; // x = direita, y = frente
  readonly look = { x: 0, y: 0 }; // delta acumulado desde o último consumeLook()
  sprint = false;
  usingGamepad = false;

  private keys = new Set<string>();
  private buffered = new Map<Action, number>();
  private padPrev: boolean[] = [];
  private time = 0;

  constructor(private readonly canvas: HTMLCanvasElement) {
    window.addEventListener('keydown', (e) => {
      if (e.repeat) return;
      this.keys.add(e.code);
      const a = KEY_ACTIONS[e.code];
      if (a) this.press(a);
      this.usingGamepad = false;
      if (e.code === 'Space') e.preventDefault();
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));
    window.addEventListener('blur', () => this.keys.clear());

    canvas.addEventListener('click', () => {
      if (!this.pointerLocked) canvas.requestPointerLock();
    });
    canvas.addEventListener('mousedown', (e) => {
      if (this.pointerLocked && e.button === 0) this.press('attack');
      if (this.pointerLocked && e.button === 2) this.press('lockOn');
    });
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    window.addEventListener('mousemove', (e) => {
      if (!this.pointerLocked) return;
      this.look.x += e.movementX * 0.0025;
      this.look.y += e.movementY * 0.0025;
      this.usingGamepad = false;
    });
  }

  get pointerLocked(): boolean {
    return document.pointerLockElement === this.canvas;
  }

  /** Chamar uma vez por frame de render. */
  poll(frameDt: number): void {
    this.time += frameDt;

    // Teclado
    let mx = 0;
    let my = 0;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) my += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) my -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) mx += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) mx -= 1;
    const len = Math.hypot(mx, my);
    if (len > 1) {
      mx /= len;
      my /= len;
    }
    let sprint = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');

    // Gamepad (o primeiro conectado)
    const pad = navigator.getGamepads?.().find((p) => p && p.connected);
    if (pad) {
      const lx = deadzone(pad.axes[0] ?? 0);
      const ly = deadzone(pad.axes[1] ?? 0);
      const rx = deadzone(pad.axes[2] ?? 0);
      const ry = deadzone(pad.axes[3] ?? 0);
      if (lx || ly || rx || ry) this.usingGamepad = true;
      if (this.usingGamepad) {
        mx = lx;
        my = -ly;
        this.look.x += rx * 2.6 * frameDt;
        this.look.y += ry * 2.0 * frameDt;
        sprint = sprint || !!pad.buttons[10]?.pressed || !!pad.buttons[5]?.pressed;
      }
      pad.buttons.forEach((b, i) => {
        const was = this.padPrev[i] ?? false;
        if (b.pressed && !was) {
          this.usingGamepad = true;
          const a = PAD_ACTIONS[i];
          if (a) this.press(a);
        }
        this.padPrev[i] = b.pressed;
      });
    }

    this.move.x = mx;
    this.move.y = my;
    this.sprint = sprint;
  }

  /** Retorna true (uma única vez) se a ação foi apertada há pouco. */
  consume(action: Action): boolean {
    const t = this.buffered.get(action);
    if (t === undefined) return false;
    this.buffered.delete(action);
    return this.time - t <= BUFFER_TIME;
  }

  consumeLook(): { x: number; y: number } {
    const d = { x: this.look.x, y: this.look.y };
    this.look.x = 0;
    this.look.y = 0;
    return d;
  }

  private press(a: Action): void {
    this.buffered.set(a, this.time);
  }
}

function deadzone(v: number): number {
  const a = Math.abs(v);
  if (a < DEADZONE) return 0;
  return Math.sign(v) * ((a - DEADZONE) / (1 - DEADZONE));
}
