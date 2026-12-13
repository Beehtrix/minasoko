import type { NoiseEvent } from '../enemies/enemy-ai';
import type { SmokeField } from '../world/smoke';
import type { Lobber, ToolUser } from './lob';

/** O que aconteceu com uma bomba de fumaça (para o som): saiu da mão, ou estourou. */
export interface SmokeBombEvent {
  readonly kind: 'throw' | 'burst';
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export interface SmokeBombDeps {
  /** O arremesso em arco, comum às ferramentas (combat/lob.ts). */
  lob: Lobber;
  /** As nuvens (world/smoke.ts). */
  smoke: SmokeField;
  onEvent?(event: SmokeBombEvent): void;
}

/**
 * A bomba de fumaça (docs/design/mechanics.md, Itens): jogada em arco, estoura onde cai (ou aos
 * pés dela, se a mira estiver perto demais) numa nuvem que corta a visão. (Agente "Bomba de
 * fumaça": a implementação.)
 */
export class SmokeBombThrower implements ToolUser {
  constructor(protected readonly deps: SmokeBombDeps) {}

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
