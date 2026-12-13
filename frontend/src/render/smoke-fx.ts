import type * as THREE from 'three';
import type { SmokeField } from '../world/smoke';

/**
 * O desenho das nuvens de fumaça (world/smoke.ts): partículas grandes e lentas, num pool próprio
 * (o da poeira dos passos é pequeno demais). (Agente "Bomba de fumaça": a implementação.)
 */
export class SmokeFx {
  constructor(protected readonly scene: THREE.Scene) {}

  /** Todo quadro: segue as nuvens de `field`. */
  update(_frameDt: number, _field: SmokeField): void {}

  dispose(): void {}
}
