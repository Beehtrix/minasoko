import type * as THREE from 'three';
import type { CombatTarget } from '../combat/targets';
import type { Enemy } from '../enemies/enemies';

/**
 * As marcas acima dos inimigos (docs/design/mechanics.md, Combate e Furtividade): a vida em traços
 * de pincel vermelhos (aparecem ao apanhar ou na trava, somem depois) e a marca da suspeita
 * (laranja enchendo, vermelha no alerta). Projetadas na tela, como o InteractPrompt.
 * (Provisório: não desenha nada.)
 */
export class EnemyMarks {
  constructor(protected readonly root: HTMLElement) {}

  update(_dt: number, _enemies: readonly Enemy[], _camera: THREE.Camera, _lockTarget: CombatTarget | null): void {}

  /** Some com tudo (troca de mapa, menu). */
  clear(): void {}

  dispose(): void {}
}
