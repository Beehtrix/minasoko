/** Em que tela o jogo está. */
export type GameMode = 'title' | 'story' | 'playing' | 'paused' | 'travel' | 'dialogue' | 'chapter';

const ALLOWED: Record<GameMode, readonly GameMode[]> = {
  title: ['playing', 'story'],
  // Abertura: o pergaminho que conta a história antes de o jogo começar
  story: ['playing'],
  playing: ['paused', 'travel', 'dialogue', 'chapter'],
  // Pausar no meio de uma conversa volta para ela
  paused: ['playing', 'title', 'dialogue'],
  // Viagem entre mapas: a tela escurece, o outro mapa carrega e o jogo volta
  travel: ['playing'],
  // Conversa: a Nagi para e a caixa de diálogo entra; o mundo segue vivo em volta
  dialogue: ['playing', 'paused'],
  // Fim de capítulo (ui/screens/chapter-screen.ts): o pergaminho na frente; só sai de volta ao jogo
  chapter: ['playing'],
};

type Listener = (mode: GameMode, previous: GameMode) => void;

/**
 * Máquina de estados do jogo: título → (abertura) → jogando ⇄ pausado → título, e jogando ⇄
 * viajando.
 * Só o estado `playing` lê o input; `title` e `paused` mostram o menu; `story` mostra o
 * pergaminho da abertura, `travel` só o véu da viagem e `dialogue`, a caixa da conversa.
 */
export class GameState {
  private current: GameMode;
  private readonly listeners = new Set<Listener>();

  constructor(initial: GameMode = 'title') {
    this.current = initial;
  }

  get mode(): GameMode {
    return this.current;
  }

  get playing(): boolean {
    return this.current === 'playing';
  }

  /** Troca de estado. Devolve false (e não faz nada) se a transição não existe. */
  set(next: GameMode): boolean {
    if (!ALLOWED[this.current].includes(next)) return false;
    const previous = this.current;
    this.current = next;
    for (const fn of this.listeners) fn(next, previous);
    return true;
  }

  onChange(fn: Listener): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }
}
