import type * as THREE from 'three';
import { jetPushConfig as cfg } from '../data/config';
import type { EnemyCombat } from './enemy-combat';

/** O que o jato precisa de um inimigo (o `Enemy` serve). */
export interface JetPushable {
  readonly position: THREE.Vector3;
  readonly combat: Pick<EnemyCombat, 'alive' | 'height' | 'push'>;
}

/**
 * O jato do Mogu chegou em `at` (vindo de `from`, a boca dele): empurra forte, sem dano, quem
 * estiver vivo a até `reach` m do ponto (no chão, e com o ponto entre os pés e a cabeça, com folga),
 * para longe de `from`. O empurrão do jato pode levar quem anda até a água (o recuo do golpe para na
 * beira). Devolve quantos empurrou.
 */
export function jetPush(enemies: readonly JetPushable[], at: THREE.Vector3, from: THREE.Vector3): number {
  let pushed = 0;
  for (const enemy of enemies) {
    const { combat, position: p } = enemy;
    if (!combat.alive) continue;
    if (Math.hypot(p.x - at.x, p.z - at.z) > cfg.reach) continue;
    if (at.y < p.y - cfg.vertical || at.y > p.y + combat.height + cfg.vertical) continue;
    // Para longe da boca; colado nela, na direção em que o jato ia
    let dx = p.x - from.x;
    let dz = p.z - from.z;
    if (Math.hypot(dx, dz) < 0.2) {
      dx = at.x - from.x;
      dz = at.z - from.z;
    }
    if (combat.push(dx, dz, cfg.speed, { intoWater: true })) pushed++;
  }
  return pushed;
}
