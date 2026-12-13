import type { NoiseEvent } from '../enemies/enemy-ai';
import type { Lobber, ToolUser } from './lob';

/** O que aconteceu com uma pedrinha (para o som): saiu da mão, ou bateu em algo. */
export interface PebbleEvent {
  readonly kind: 'throw' | 'land';
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export interface PebbleDeps {
  /** O arremesso em arco, comum às ferramentas (combat/lob.ts). */
  lob: Lobber;
  onEvent?(event: PebbleEvent): void;
}

/**
 * A pedrinha (docs/design/mechanics.md, Itens): jogada em arco, faz um barulho forte onde bate e
 * atrai o guarda para lá; não machuca e some. (Agente "Pedrinha": a implementação.)
 */
export class PebbleThrower implements ToolUser {
  constructor(protected readonly deps: PebbleDeps) {}

  can(): boolean {
    return false;
  }

  use(): boolean {
    return false;
  }

  fixedUpdate(_dt: number): NoiseEvent[] {
    return [];
  }

  render(_frameDt: number): void {}

  clear(): void {}
}
