import type * as THREE from 'three';
import type { Physics } from '../core/physics';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { ItemModels } from '../inventory/item-art';
import type { ToolUser } from './lob';
import type { CombatTarget, CombatTargets } from './targets';

/** O que aconteceu com um dardo (para o som): soprado, acertou alguém, ou caiu. */
export interface DartEvent {
  readonly kind: 'blow' | 'target' | 'miss';
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly target?: CombatTarget;
  /** No acerto: fez dormir (ou só deixou tonto). */
  readonly slept?: boolean;
}

/** O que o dardo precisa do jogo (o mesmo da kunai, sem recolher do chão). */
export interface SleepDartDeps {
  physics: Physics;
  scene: THREE.Scene;
  targets: CombatTargets;
  origin(): { from: THREE.Vector3; facing: number };
  lockTarget(): CombatTarget | null;
  ignore(): unknown;
  models?: ItemModels | null;
  onEvent?(event: DartEvent): void;
}

/**
 * O dardo de sono (docs/design/mechanics.md, Itens): soprado pela zarabatana, voa reto, rápido e sem
 * barulho; quem leva fora do alerta dorme (`CombatTarget.sleep`). (Agente "Dardo de sono": a
 * implementação.)
 */
export class SleepDartShooter implements ToolUser {
  constructor(protected readonly deps: SleepDartDeps) {}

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
