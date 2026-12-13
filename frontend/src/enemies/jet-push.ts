import type * as THREE from 'three';
import { jetPushConfig as cfg } from '../data/config';
import type { EnemyCombat } from './enemy-combat';

/** O chão em volta de quem é empurrado (o `EnemyGround` serve): a água e o que dá para atravessar. */
export interface JetGround {
  depthAt(x: number, z: number): number;
  clear(x: number, z: number): boolean;
}

/** O que o jato precisa de um inimigo (o `Enemy` serve). */
export interface JetPushable {
  readonly position: THREE.Vector3;
  readonly combat: Pick<EnemyCombat, 'alive' | 'height' | 'push'>;
  /** Sem o chão, o empurrão vai sempre reto e com a força de terra. */
  readonly ground?: JetGround;
}

/** As direções conferidas em volta do rumo do jato, em frações do `waterCone` (a reta primeiro). */
const FAN = [0, -0.5, 0.5, -1, 1];
/** De quanto em quanto (m) a reta até a água é conferida. */
const PROBE = 0.5;

/**
 * O jato do Mogu chegou em `at` (vindo de `from`, a boca dele): empurra forte, sem dano, quem
 * estiver vivo a até `reach` m do ponto (no chão, e com o ponto entre os pés e a cabeça, com folga),
 * para longe de `from`. Em terra ele escorrega ~`speed / drag` m; com água funda logo adiante (a até
 * `waterReach` m, num leque de `waterCone` graus em volta do rumo, sem nada no caminho), o empurrão
 * ganha a força de levá-lo até ela (`waterInto` m para dentro) e o rumo se acerta para lá: o jato
 * existe para jogar o kawauso na água, e as margens descem devagar (a água funda fica de 3 a 9 m do
 * seco). O recuo do golpe para na beira; o do jato, não. Devolve quantos empurrou.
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
    let speed = cfg.speed;
    const water = enemy.ground ? waterAhead(enemy.ground, p.x, p.z, Math.atan2(dx, dz)) : null;
    if (water && water.distance + cfg.waterInto > cfg.speed / cfg.drag) {
      dx = Math.sin(water.yaw);
      dz = Math.cos(water.yaw);
      speed = (water.distance + cfg.waterInto) * cfg.drag;
    }
    if (combat.push(dx, dz, speed, { intoWater: true })) pushed++;
  }
  return pushed;
}

/**
 * A água funda mais perto à frente de (x, z), no leque em volta de `yaw` (rad; 0 = +z): a distância
 * (m) e o rumo. O caminho até lá tem de ser água ou chão livre (sem casa, tronco, pedra, paredão).
 */
export function waterAhead(ground: JetGround, x: number, z: number, yaw: number): { distance: number; yaw: number } | null {
  const deep = cfg.flounderDepth + 0.1;
  const cone = (cfg.waterCone * Math.PI) / 180;
  let best: { distance: number; yaw: number } | null = null;
  for (const k of FAN) {
    const a = yaw + k * cone;
    const sx = Math.sin(a);
    const sz = Math.cos(a);
    for (let d = PROBE; d <= cfg.waterReach && (!best || d < best.distance); d += PROBE) {
      const px = x + sx * d;
      const pz = z + sz * d;
      const depth = ground.depthAt(px, pz);
      if (depth > deep) {
        best = { distance: d, yaw: a };
        break;
      }
      // Seco e não dá para passar (parede, tronco): por aqui não chega
      if (depth <= 0.05 && !ground.clear(px, pz)) break;
    }
  }
  return best;
}
