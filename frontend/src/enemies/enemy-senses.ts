import type * as THREE from 'three';
import { emptySense, type EnemyAiContext, type SenseReport } from './enemy-ai';
import type { Tactics } from './enemy-tactics';

/** O corpo de quem olha. */
export interface SenseBody {
  readonly position: THREE.Vector3;
  /** Para onde o corpo aponta (rad; 0 = +z). */
  readonly facing: number;
  /** Para onde a cabeça vira, a mais (rad). */
  readonly headYaw: number;
  readonly height: number;
}

/**
 * O que um inimigo percebe neste passo: a Nagi (cone, alcance, luz, postura, linha de visão), os
 * ruídos, o Mogu e os companheiros caídos à vista. (Provisório: não percebe nada.)
 */
export function perceive(_body: SenseBody, _tactics: Tactics, _ctx: EnemyAiContext, _fallen: readonly { x: number; y: number; z: number }[]): SenseReport {
  return emptySense();
}
