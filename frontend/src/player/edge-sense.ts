import { RAPIER, type Physics } from '../core/physics';
import { playerConfig } from '../data/config';
import type { PlayerState } from './player-controller';

/** O chão à frente dela: quanto desce (m; Infinity se não há chão) e quanta água há nele. */
export interface GroundAhead {
  drop: number;
  water: number;
}

/** O que a Nagi está fazendo, para saber se ela pode hesitar. */
export interface EdgeInput {
  state: PlayerState;
  grounded: boolean;
  /** Velocidade no plano (m/s). */
  speed: number;
  /** Água acima dos pés dela (m). */
  depth: number;
  /** O chão perto (logo à frente) e um pouco mais longe. */
  near: GroundAhead;
  far: GroundAhead;
  /** Com os mizugumo e fôlego (player/mizugumo.ts): a água funda não dá medo, ela anda por cima. */
  striding?: boolean;
}

export const edgeConfig = {
  /** Distâncias (m) à frente dos pés em que o chão é sondado. */
  near: 0.55,
  far: 1.1,
  /** Água a partir desta fração da que a afoga (`wadeDepth`) dá medo. */
  deepFraction: 0.85,
  /** Andando mais rápido que isto (m/s), ela passa sem hesitar. */
  waryUnder: 3,
  /** Queda (m) que já dá vertigem, e a velocidade (m/s) abaixo da qual ela se equilibra. */
  drop: 2,
  teeterUnder: 0.5,
};
const cfg = edgeConfig;

/**
 * Como a Nagi reage ao que está à frente dos pés: `wary`, cautela diante da água funda (ela não
 * nada); `teeter`, equilíbrio na beira de uma queda. Só a conta, para testar sem física.
 */
export function edgeReaction(e: EdgeInput): { wary: boolean; teeter: boolean } {
  if (e.state !== 'move' || !e.grounded) return { wary: false, teeter: false };
  const deep = playerConfig.wadeDepth * cfg.deepFraction;
  const wary = !e.striding && e.depth < deep && e.speed < cfg.waryUnder && (e.near.water >= deep || e.far.water >= deep);
  const teeter = !wary && e.speed < cfg.teeterUnder && e.near.drop > cfg.drop && e.near.water < 0.3;
  return { wary, teeter };
}

const DOWN = { x: 0, y: -1, z: 0 };
/** De quanto acima dos pés sai a sonda, e até onde ela desce. */
const PROBE_UP = 1.2;
const PROBE_REACH = 10;

/** Sonda o chão à frente da Nagi com raios para baixo (ignorando o corpo dela). */
export class EdgeSense {
  constructor(
    private readonly physics: Physics,
    private readonly self: RAPIER.RigidBody,
  ) {}

  /** O chão a `ahead` m dos pés, na direção `facing`. `waterDepthAt`: água acima de um ponto. */
  probe(feet: { x: number; y: number; z: number }, facing: number, ahead: number, waterDepthAt: (x: number, y: number, z: number) => number): GroundAhead {
    const x = feet.x + Math.sin(facing) * ahead;
    const z = feet.z + Math.cos(facing) * ahead;
    const from = feet.y + PROBE_UP;
    const hit = this.physics.world.castRay(
      new RAPIER.Ray({ x, y: from, z }, DOWN),
      PROBE_REACH,
      true,
      RAPIER.QueryFilterFlags.EXCLUDE_SENSORS,
      undefined,
      undefined,
      this.self,
    );
    if (!hit) return { drop: Infinity, water: 0 };
    const floor = from - hit.timeOfImpact;
    return { drop: feet.y - floor, water: Math.max(0, waterDepthAt(x, floor, z)) };
  }
}
