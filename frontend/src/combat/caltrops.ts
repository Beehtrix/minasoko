import type * as THREE from 'three';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { ItemModels } from '../inventory/item-art';
import type { Hit } from './targets';
import type { Lobber, ToolUser } from './lob';

/** Quem pode pisar nos estrepes (o Enemy serve). */
export interface CaltropWalker {
  readonly kind: { readonly id: string; readonly mover: string };
  readonly position: { readonly x: number; readonly y: number; readonly z: number };
  readonly radius: number;
  readonly alive: boolean;
  takeHit(hit: Hit): boolean;
  /** Anda a `factor` da velocidade por `seconds`. */
  slow(factor: number, seconds: number): void;
}

/** O que aconteceu com os estrepes (para o som): espalhados, ou alguém pisou. */
export interface CaltropEvent {
  readonly kind: 'scatter' | 'step';
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/**
 * As manchas de estrepes no chão (docs/design/mechanics.md, Itens): quem anda por cima leva dano
 * uma vez por mancha, fica lento e solta um ruído de dor; somem com o tempo. (Agente "Makibishi":
 * a implementação.)
 */
export class CaltropField {
  constructor(
    protected readonly scene: THREE.Scene,
    protected readonly models: ItemModels | null = null,
  ) {}

  /** Espalha uma mancha centrada em `at`, com o rumo (dirX, dirZ) de quem jogou. */
  scatter(_at: { readonly x: number; readonly y: number; readonly z: number }, _dirX: number, _dirZ: number): void {}

  /** Passo fixo: quem pisou; devolve os ruídos (a dor de quem pisou). */
  fixedUpdate(_dt: number, _walkers: readonly CaltropWalker[]): NoiseEvent[] {
    return [];
  }

  takeEvents(): CaltropEvent[] {
    return [];
  }

  clear(): void {}
}

export interface MakibishiDeps {
  /** O arremesso em arco, comum às ferramentas (combat/lob.ts). */
  lob: Lobber;
  field: CaltropField;
}

/** Joga os estrepes (o gesto de espalhar, por baixo): caem à frente e viram uma mancha. */
export class MakibishiThrower implements ToolUser {
  constructor(protected readonly deps: MakibishiDeps) {}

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
