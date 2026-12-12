import './tips.css';
import type { SettingsStorage } from '../core/settings';
import type { BindAction } from '../data/bindings';

/**
 * As dicas dos primeiros minutos: só no tutorial (a partida que começa num jogo novo, nunca ao
 * continuar). Cada uma aparece uma vez, quando faz sentido, e some sozinha. Uma por vez, com um
 * respiro entre elas.
 */
/** (Cumprimentar, acender e subir no Mogu têm o aviso em cima do alvo: ui/interaction.ts.) */
export type TipId = 'move' | 'run' | 'jump' | 'call' | 'command' | 'map';

/** O que cada dica ensina: as teclas (do jogador) e o que acontece. */
export const TIPS: Record<TipId, { keys: BindAction[]; text: string }> = {
  move: { keys: ['moveForward', 'moveLeft', 'moveBack', 'moveRight'], text: 'andar · o mouse vira a câmera' },
  run: { keys: ['sprint'], text: 'correr' },
  jump: { keys: ['jump'], text: 'pular · de novo no ar, um mortal' },
  call: { keys: ['interact'], text: 'chamar o Mogu' },
  command: { keys: ['command'], text: 'o Mogu apaga a lanterna com um jato d’água' },
  map: { keys: ['map'], text: 'abrir o mapa' },
};

/** O que o jogo conta às dicas, a cada passo. */
export interface TipContext {
  /** Metros andados desde o começo do jogo. */
  walked: number;
  /** Segundos de jogo. */
  played: number;
  moguFar: boolean;
  lanternAhead: boolean;
}

export const tipConfig = {
  /** Quanto tempo (s) uma dica fica na tela, e o respiro entre duas. */
  show: 6,
  gap: 4,
};

const STORAGE_KEY = 'minasoko.tips.v1';

/** Quanto a dica cumprida ainda fica na tela (s), para não sumir no susto. */
export const TIP_DONE_LINGER = 0.6;

/** Qual dica vale agora, na ordem em que se aprende: a primeira cuja condição bate. */
const WHEN: [TipId, (c: TipContext) => boolean][] = [
  ['command', (c) => c.lanternAhead],
  ['move', (c) => c.played > 1.5],
  ['run', (c) => c.walked > 12],
  ['jump', (c) => c.played > 25],
  ['call', (c) => c.moguFar && c.played > 20],
  ['map', (c) => c.played > 70],
];

/**
 * Quem decide qual dica mostrar e quando, e lembra quais já apareceram. Só a conta: quem desenha é
 * `TipBox`.
 */
export class Tips {
  private readonly seen = new Set<TipId>();
  private current: TipId | null = null;
  private left = 0;
  private rest = 0;

  constructor(private readonly storage: SettingsStorage | null) {
    try {
      const raw = storage?.getItem(STORAGE_KEY);
      const list = raw ? (JSON.parse(raw) as unknown) : [];
      if (Array.isArray(list)) for (const id of list) if (typeof id === 'string' && id in TIPS) this.seen.add(id as TipId);
    } catch {
      // Dado estragado: começa do zero
    }
  }

  /** A dica na tela agora, se alguma. */
  get showing(): TipId | null {
    return this.current;
  }

  has(id: TipId): boolean {
    return this.seen.has(id);
  }

  /** A cada passo do jogo. Devolve a dica que entrou agora (para quem desenha), ou null. */
  update(dt: number, c: TipContext): TipId | null {
    if (this.current) {
      this.left -= dt;
      if (this.left <= 0) {
        this.current = null;
        this.rest = tipConfig.gap;
      }
      return null;
    }
    this.rest -= dt;
    if (this.rest > 0) return null;
    for (const [id, when] of WHEN) {
      if (this.seen.has(id) || !when(c)) continue;
      this.current = id;
      this.left = tipConfig.show;
      this.seen.add(id);
      this.save();
      return id;
    }
    return null;
  }

  /**
   * O jogador já fez o que a dica ensina: ela sai antes do tempo. True se era a dica na tela (quem
   * desenha tira ela também: `TipBox.shorten(TIP_DONE_LINGER)`).
   */
  done(id: TipId): boolean {
    const showing = this.current === id;
    if (showing) this.left = Math.min(this.left, TIP_DONE_LINGER);
    // Aprendeu sem precisar da dica: ela nem aparece
    if (!this.seen.has(id)) {
      this.seen.add(id);
      this.save();
    }
    return showing;
  }

  /** Esquece o que já mostrou (para testar, ou um "rever as dicas"). */
  reset(): void {
    this.seen.clear();
    this.current = null;
    this.save();
  }

  private save(): void {
    try {
      this.storage?.setItem(STORAGE_KEY, JSON.stringify([...this.seen]));
    } catch {
      // Sem espaço: as dicas voltam na próxima vez, sem problema
    }
  }
}

/** A dica na tela: as teclas em caixinhas e o que fazem, no alto, no meio. */
export class TipBox {
  private readonly root = document.createElement('div');
  private readonly keys = document.createElement('span');
  private readonly text = document.createElement('span');
  private left = 0;

  constructor(ui: HTMLElement) {
    this.root.className = 'tip';
    this.root.setAttribute('aria-live', 'polite');
    this.keys.className = 'tip-keys';
    this.text.className = 'tip-text';
    this.root.append(this.keys, this.text);
    ui.append(this.root);
  }

  show(keys: string[], text: string): void {
    this.keys.replaceChildren(...keys.map((k) => Object.assign(document.createElement('kbd'), { textContent: k })));
    this.text.textContent = text;
    this.left = tipConfig.show;
    this.root.classList.add('visible');
  }

  /** A dica sai em no máximo `s` segundos (o jogador já fez o que ela pedia). */
  shorten(s: number): void {
    if (this.left > 0) this.left = Math.min(this.left, s);
  }

  hide(): void {
    this.left = 0;
    this.root.classList.remove('visible');
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }

  update(dt: number): void {
    if (this.left <= 0) return;
    this.left -= dt;
    if (this.left <= 0) this.root.classList.remove('visible');
  }
}
