import type { MoguAct, MoguCall } from '../companion/bond-director';
import type { StandGesture } from '../player/nagi-clips';
import type { SpeakerId } from './speakers';

/** A cara de quem fala: escolhe o retrato (dialogue/portraits.ts). */
export type Mood = 'neutral' | 'happy' | 'serious' | 'surprised' | 'sad';
export const MOODS: readonly Mood[] = ['neutral', 'happy', 'serious', 'surprised', 'sad'];

/**
 * Uma fala. `text` é o que se lê na caixa; `act` é o que a pessoa faz, entre colchetes ao lado do
 * retrato ("[acena]"). O Mogu não fala: as falas dele só têm `act` (e o som dele, `call`).
 * `gesture`: o gesto de verdade no mundo (um gesto em pé da Nagi ou um do Mogu).
 */
export interface LineStep {
  who: SpeakerId;
  text?: string;
  act?: string;
  mood?: Mood;
  call?: MoguCall;
  gesture?: StandGesture | MoguAct;
}

/** Uma opção da escolha: `goto` leva a um rótulo (sem ele, segue depois da escolha); `set` marca. */
export interface Choice {
  text: string;
  goto?: string;
  set?: string;
  /** Só aparece com esta marca (ou sem ela, com `!` na frente). */
  if?: string;
}

/**
 * Os passos de uma conversa, em ordem, como um roteiro: falas, escolhas, rótulos e saltos.
 * `{ if: 'marca', goto }` salta só com a marca; `'!marca'`, só sem ela.
 */
export type Step =
  | LineStep
  | { choose: readonly Choice[] }
  | { label: string }
  | { goto: string }
  | { if: string; goto: string }
  | { set: string }
  | { end: true };

/** Uma conversa: quem aparece (à esquerda e à direita) e o roteiro. */
export interface Conversation {
  id: string;
  cast: readonly [SpeakerId, SpeakerId];
  steps: readonly Step[];
}
