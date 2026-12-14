/**
 * Entrada unificada: teclado + mouse (pointer lock) + Gamepad API.
 * Ações "de toque" (pular, atacar...) ficam num buffer curto e são consumidas
 * pelo passo fixo, então nenhum aperto se perde entre frames.
 */
import type { BindAction, Bindings } from '../data/bindings';
import type { SettingsStore } from './settings';

/** Um espaço da barra de atalhos, pela tecla (1 a 9). */
export type HotbarAction = `hotbar${1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9}`;
const HOTBAR_ACTIONS: readonly HotbarAction[] = ['hotbar1', 'hotbar2', 'hotbar3', 'hotbar4', 'hotbar5', 'hotbar6', 'hotbar7', 'hotbar8', 'hotbar9'];

export type Action =
  | 'jump'
  | 'attack'
  | 'roll'
  | 'guard'
  | 'lockOn'
  | 'interact'
  | 'command'
  | 'crouch'
  | 'pause'
  | 'map'
  | 'debug'
  | 'useItem'
  | 'dropItem'
  | 'inventory'
  | 'hotbarPrev'
  | 'hotbarNext'
  | HotbarAction;

/** Ações de toque; as outras da tabela de comandos (mover, correr, andar) valem enquanto seguradas. */
const TAP_ACTIONS: ReadonlySet<string> = new Set<Action>(['jump', 'attack', 'roll', 'guard', 'lockOn', 'interact', 'command', 'crouch', 'pause', 'map', 'debug', 'useItem', 'dropItem', 'inventory', ...HOTBAR_ACTIONS]);

// Layout padrão (Xbox): 0=A 1=B 2=X 3=Y 4=LB 5=RB 8=Back 9=Start
const PAD_ACTIONS: Partial<Record<number, Action>> = {
  0: 'jump',
  2: 'attack',
  1: 'roll',
  4: 'lockOn',
  5: 'guard', // RB (correr fica no L3)
  3: 'interact',
  6: 'useItem', // gatilho esquerdo
  7: 'command', // gatilho direito
  11: 'crouch', // analógico direito pressionado
  8: 'map',
  9: 'pause',
  12: 'dropItem', // d-pad cima
  13: 'inventory', // d-pad baixo
  14: 'hotbarPrev', // d-pad esquerda
  15: 'hotbarNext', // d-pad direita
};

const MOUSE_LOOK = 0.0025; // radianos por pixel, antes da sensibilidade
const BUFFER_TIME = 0.15; // segundos que um aperto fica válido
const DEADZONE = 0.18;
/** A roda anda no máximo uma casa a cada tanto (o touchpad manda dezenas de eventos por rolada). */
const WHEEL_COOLDOWN_MS = 120;

export class Input {
  readonly move = { x: 0, y: 0 }; // x = direita, y = frente
  readonly look = { x: 0, y: 0 }; // delta acumulado desde o último consumeLook()
  sprint = false;
  /** Andar devagar (Alt segurado). No controle, é a inclinação do analógico que decide. */
  walk = false;
  /** Botão de pulo segurado: soltar cedo dá um pulo mais baixo. */
  jumpHeld = false;
  /**
   * Guarda segurada (bloqueio; player/guard.ts). O aperto também entra como toque (`consume('guard')`),
   * que abre a janela do aparo.
   */
  guardHeld = false;
  /** Botão do meio do mouse segurado (também é Guarda). */
  private mouseGuard = false;
  usingGamepad = false;

  private keys = new Set<string>();
  /** O último "largar" foi com Ctrl (a pilha toda). */
  private dropStack = false;
  /** Passos da roda do mouse desde o último consumeWheel() (para baixo é positivo). */
  private wheel = 0;
  private lastWheel = -Infinity;
  private buffered = new Map<Action, number>();
  private padPrev: boolean[] = [];
  private time = 0;
  private enabled = true;
  private bindings: Bindings;
  private keyActions = new Map<string, BindAction>();

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly settings: SettingsStore,
  ) {
    this.bindings = settings.value.bindings;
    this.readBindings();
    settings.subscribe(() => this.readBindings());

    window.addEventListener('keydown', (e) => {
      if (!this.enabled) return;
      if (e.repeat) {
        // Tecla segurada desde antes de o jogo voltar (viagem, renascer): continua valendo como
        // segurada, mas não vira um toque
        this.keys.add(e.code);
        return;
      }
      this.keys.add(e.code);
      const a = this.keyActions.get(e.code);
      if (a && TAP_ACTIONS.has(a)) this.press(a as Action);
      if (a === 'dropItem') {
        // Ctrl larga a pilha toda (Shift é de correr); o Ctrl+G do navegador fica de fora
        this.dropStack = e.ctrlKey;
        if (e.ctrlKey) e.preventDefault();
      }
      this.usingGamepad = false;
      // Alt sozinho abriria o menu do navegador em alguns sistemas
      if (e.code === 'Space' || e.code === 'AltLeft' || e.code === 'AltRight') e.preventDefault();
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));
    window.addEventListener('blur', () => {
      this.keys.clear();
      this.mouseGuard = false;
    });

    canvas.addEventListener('click', () => {
      if (this.enabled && !this.pointerLocked) this.lockPointer();
    });
    canvas.addEventListener('mousedown', (e) => {
      if (!this.enabled || !this.pointerLocked) return;
      if (e.button === 0) this.press('attack');
      if (e.button === 2) this.press('lockOn');
      if (e.button === 1) {
        this.mouseGuard = true;
        this.press('guard');
        e.preventDefault();
      }
    });
    window.addEventListener('mouseup', (e) => {
      if (e.button === 1) this.mouseGuard = false;
    });
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    // A roda anda na barra de atalhos (com o mouse preso no jogo; no mapa ela é do zoom)
    window.addEventListener('wheel', (e) => {
      if (!this.enabled || !this.pointerLocked || e.deltaY === 0) return;
      if (e.timeStamp - this.lastWheel < WHEEL_COOLDOWN_MS) return;
      this.lastWheel = e.timeStamp;
      this.wheel += Math.sign(e.deltaY);
    });
    window.addEventListener('mousemove', (e) => {
      if (!this.enabled || !this.pointerLocked) return;
      const k = MOUSE_LOOK * this.settings.value.camera.mouseSensitivity;
      this.look.x += e.movementX * k;
      this.look.y += e.movementY * k;
      this.usingGamepad = false;
    });
  }

  /**
   * Com o menu aberto o jogo não lê nada: teclas, toques guardados e câmera são zerados,
   * para nada "vazar" para a Nagi quando o jogo voltar.
   */
  setEnabled(enabled: boolean): void {
    if (this.enabled === enabled) return;
    this.enabled = enabled;
    this.keys.clear();
    this.buffered.clear();
    this.wheel = 0;
    this.look.x = 0;
    this.look.y = 0;
    this.move.x = 0;
    this.move.y = 0;
    this.sprint = false;
    this.walk = false;
    this.jumpHeld = false;
    this.guardHeld = false;
    this.mouseGuard = false;
  }

  /** Pede o mouse para a câmera. O navegador pode recusar (ex.: logo depois de um Esc); aí vale o próximo clique. */
  lockPointer(): void {
    try {
      const request = this.canvas.requestPointerLock() as Promise<void> | undefined;
      request?.catch?.(() => {});
    } catch {
      // Navegadores antigos lançam em vez de rejeitar
    }
  }

  get pointerLocked(): boolean {
    return document.pointerLockElement === this.canvas;
  }

  /** Chamar uma vez por frame de render. */
  poll(frameDt: number): void {
    this.time += frameDt;
    const pad = navigator.getGamepads?.().find((p) => p && p.connected);
    if (!this.enabled) {
      // Só acompanha os botões, para um botão segurado no menu não virar um toque ao voltar
      pad?.buttons.forEach((b, i) => (this.padPrev[i] = b.pressed));
      return;
    }

    // Teclado (as setas sempre movem, além das teclas escolhidas)
    const b = this.bindings;
    let mx = 0;
    let my = 0;
    if (this.keys.has(b.moveForward) || this.keys.has('ArrowUp')) my += 1;
    if (this.keys.has(b.moveBack) || this.keys.has('ArrowDown')) my -= 1;
    if (this.keys.has(b.moveRight) || this.keys.has('ArrowRight')) mx += 1;
    if (this.keys.has(b.moveLeft) || this.keys.has('ArrowLeft')) mx -= 1;
    const len = Math.hypot(mx, my);
    if (len > 1) {
      mx /= len;
      my /= len;
    }
    let sprint = this.keys.has(b.sprint);
    let jumpHeld = this.keys.has(b.jump);
    let guardHeld = this.keys.has(b.guard) || this.mouseGuard;
    const walk = this.keys.has(b.walk);

    // Gamepad (o primeiro conectado)
    if (pad) {
      const stick = this.settings.value.camera.stickSensitivity;
      const [lx, ly] = radialDeadzone(pad.axes[0] ?? 0, pad.axes[1] ?? 0);
      const [rx, ry] = radialDeadzone(pad.axes[2] ?? 0, pad.axes[3] ?? 0);
      if (lx || ly || rx || ry) this.usingGamepad = true;
      if (this.usingGamepad) {
        mx = lx;
        my = -ly;
        this.look.x += rx * 2.6 * stick * frameDt;
        this.look.y += ry * 2.0 * stick * frameDt;
        sprint = sprint || !!pad.buttons[10]?.pressed;
        jumpHeld = jumpHeld || !!pad.buttons[0]?.pressed;
        guardHeld = guardHeld || !!pad.buttons[5]?.pressed;
      }
      pad.buttons.forEach((button, i) => {
        const was = this.padPrev[i] ?? false;
        if (button.pressed && !was) {
          this.usingGamepad = true;
          const a = PAD_ACTIONS[i];
          if (a) this.press(a);
          // No controle, largar é sempre um por vez
          if (a === 'dropItem') this.dropStack = false;
        }
        this.padPrev[i] = button.pressed;
      });
    }

    this.move.x = mx;
    this.move.y = my;
    this.sprint = sprint;
    this.walk = walk;
    this.jumpHeld = jumpHeld;
    this.guardHeld = guardHeld;
  }

  /** Retorna true (uma única vez) se a ação foi apertada há pouco. */
  consume(action: Action): boolean {
    const t = this.buffered.get(action);
    if (t === undefined) return false;
    this.buffered.delete(action);
    return this.time - t <= BUFFER_TIME;
  }

  /** Largar foi apertado há pouco? 'all' com Ctrl (a pilha toda), 'one' sem; null se não. */
  consumeDrop(): 'one' | 'all' | null {
    if (!this.consume('dropItem')) return null;
    const all = this.dropStack;
    this.dropStack = false;
    return all ? 'all' : 'one';
  }

  /** O espaço da barra (0 a 8) cuja tecla foi apertada há pouco, ou null. */
  consumeHotbar(): number | null {
    let picked: number | null = null;
    HOTBAR_ACTIONS.forEach((a, i) => {
      if (this.consume(a)) picked = i;
    });
    return picked;
  }

  /** Quantos espaços andar na barra: roda do mouse e d-pad (positivo = para a direita). */
  consumeCycle(): number {
    const steps = this.wheel + (this.consume('hotbarNext') ? 1 : 0) - (this.consume('hotbarPrev') ? 1 : 0);
    this.wheel = 0;
    return steps;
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

  private readBindings(): void {
    this.bindings = this.settings.value.bindings;
    this.keyActions = new Map((Object.entries(this.bindings) as [BindAction, string][]).map(([action, code]) => [code, action]));
  }
}

/**
 * Zona morta radial: age sobre o comprimento do vetor, não sobre cada eixo, então a direção
 * não "gruda" nos eixos. A magnitude resultante vai de 0 a 1.
 */
function radialDeadzone(x: number, y: number): [number, number] {
  const len = Math.hypot(x, y);
  if (len < DEADZONE) return [0, 0];
  const scaled = Math.min(1, (len - DEADZONE) / (1 - DEADZONE));
  return [(x / len) * scaled, (y / len) * scaled];
}
