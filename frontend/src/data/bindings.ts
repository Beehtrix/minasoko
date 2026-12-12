/**
 * Comandos do teclado: qual tecla faz cada ação. A tabela vive nas configurações
 * (core/settings.ts) e pode ser trocada pelo jogador no menu.
 * As teclas são `KeyboardEvent.code` (posição física, independe do layout).
 */
export const BIND_ACTIONS = [
  'moveForward',
  'moveBack',
  'moveLeft',
  'moveRight',
  'sprint',
  'walk',
  'jump',
  'attack',
  'roll',
  'crouch',
  'lockOn',
  'interact',
  'command',
  'useItem',
  'dropItem',
  'inventory',
  'map',
  'pause',
  'hotbar1',
  'hotbar2',
  'hotbar3',
  'hotbar4',
  'hotbar5',
  'hotbar6',
  'hotbar7',
  'hotbar8',
  'hotbar9',
  'debug',
] as const;

export type BindAction = (typeof BIND_ACTIONS)[number];

/**
 * As ações que o jogador vê (Configurações → Teclas). A mira fica de fora até existir combate
 * (fase 5); o debug, fora das ferramentas de desenvolvimento.
 */
export function visibleActions(devTools: boolean): BindAction[] {
  return BIND_ACTIONS.filter((a) => a !== 'lockOn' && (devTools || a !== 'debug'));
}
export type Bindings = Record<BindAction, string>;

export const DEFAULT_BINDINGS: Readonly<Bindings> = {
  moveForward: 'KeyW',
  moveBack: 'KeyS',
  moveLeft: 'KeyA',
  moveRight: 'KeyD',
  sprint: 'ShiftLeft',
  walk: 'AltLeft',
  jump: 'Space',
  attack: 'KeyJ',
  roll: 'KeyK',
  crouch: 'KeyC',
  lockOn: 'KeyQ',
  interact: 'KeyE',
  command: 'KeyF',
  useItem: 'KeyR',
  dropItem: 'KeyG',
  inventory: 'KeyI',
  map: 'KeyM',
  pause: 'KeyP',
  hotbar1: 'Digit1',
  hotbar2: 'Digit2',
  hotbar3: 'Digit3',
  hotbar4: 'Digit4',
  hotbar5: 'Digit5',
  hotbar6: 'Digit6',
  hotbar7: 'Digit7',
  hotbar8: 'Digit8',
  hotbar9: 'Digit9',
  debug: 'Backquote',
};

/** Teclas que o menu e o navegador usam: não podem virar comando. */
const RESERVED = new Set(['Escape', 'Enter', 'NumpadEnter', 'Tab', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'MetaLeft', 'MetaRight', 'ContextMenu']);

export function canBind(code: string): boolean {
  return code !== '' && !RESERVED.has(code) && !/^F\d+$/.test(code);
}

/**
 * Põe `code` em `action`. Se a tecla já era de outra ação, as duas trocam de tecla,
 * então nunca sobra ação sem tecla nem tecla com duas ações.
 * Devolve a mesma tabela se a tecla não pode ser usada.
 */
export function rebind(bindings: Readonly<Bindings>, action: BindAction, code: string): Bindings {
  if (!canBind(code) || bindings[action] === code) return { ...bindings };
  const next = { ...bindings };
  const other = BIND_ACTIONS.find((a) => a !== action && bindings[a] === code);
  if (other) next[other] = bindings[action];
  next[action] = code;
  return next;
}

/** Teclas para uma ação nova cuja tecla padrão o jogador já usa em outra. */
const SPARE_KEYS = ['KeyT', 'KeyY', 'KeyU', 'KeyO', 'KeyH', 'KeyL', 'KeyN', 'KeyB', 'KeyV', 'KeyX', 'KeyZ', 'KeyG', 'Digit0', 'Minus', 'Equal'];

/**
 * Uma tabela salva antes de existir alguma ação nova: as que faltam ganham a tecla padrão ou, se o
 * jogador já a usa em outra coisa, a primeira tecla livre de SPARE_KEYS. Assim quem trocou teclas
 * não perde as suas quando o jogo ganha um comando.
 */
export function completeBindings(raw: unknown): unknown {
  if (typeof raw !== 'object' || raw === null) return raw;
  const out: Record<string, unknown> = { ...(raw as Record<string, unknown>) };
  // Faltando mais da metade, não é uma tabela antiga: é lixo (vale o padrão)
  if (BIND_ACTIONS.filter((a) => !(a in out)).length > BIND_ACTIONS.length / 2) return raw;
  const used = new Set(Object.values(out));
  for (const a of BIND_ACTIONS) {
    if (a in out) continue;
    const code = [DEFAULT_BINDINGS[a], ...SPARE_KEYS].find((k) => !used.has(k));
    if (!code) return raw;
    out[a] = code;
    used.add(code);
  }
  return out;
}

/** Uma tabela vinda de fora (save antigo, dado corrompido) só vale se estiver completa e sem repetição. */
export function validBindings(raw: unknown): raw is Bindings {
  if (typeof raw !== 'object' || raw === null) return false;
  const seen = new Set<string>();
  for (const a of BIND_ACTIONS) {
    const code = (raw as Record<string, unknown>)[a];
    if (typeof code !== 'string' || !canBind(code) || seen.has(code)) return false;
    seen.add(code);
  }
  return true;
}

const KEY_LABELS: Record<string, string> = {
  Space: 'Espaço',
  ShiftLeft: 'Shift',
  ShiftRight: 'Shift dir.',
  AltLeft: 'Alt',
  AltRight: 'Alt dir.',
  ControlLeft: 'Ctrl',
  ControlRight: 'Ctrl dir.',
  Backquote: '`',
  Minus: '-',
  Equal: '=',
  BracketLeft: '[',
  BracketRight: ']',
  Backslash: '\\',
  Semicolon: ';',
  Quote: "'",
  Comma: ',',
  Period: '.',
  Slash: '/',
  Backspace: 'Apagar',
  CapsLock: 'Caps Lock',
  Delete: 'Delete',
  Insert: 'Insert',
  Home: 'Home',
  End: 'End',
  PageUp: 'Page Up',
  PageDown: 'Page Down',
  ArrowUp: '↑',
  ArrowDown: '↓',
  ArrowLeft: '←',
  ArrowRight: '→',
  Escape: 'Esc',
  Enter: 'Enter',
};

/** Nome curto de uma tecla para mostrar ao jogador. */
export function labelFor(code: string): string {
  const known = KEY_LABELS[code];
  if (known) return known;
  if (code.startsWith('Key')) return code.slice(3);
  if (code.startsWith('Digit')) return code.slice(5);
  if (code.startsWith('Numpad')) return `Num ${code.slice(6)}`;
  return code;
}
