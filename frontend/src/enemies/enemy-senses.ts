import type * as THREE from 'three';
import { stealthConfig } from '../data/config';
import { emptySense, type Awareness, type EnemyAiContext, type NagiStealth, type SenseReport } from './enemy-ai';
import type { Tactics } from './enemy-tactics';
import type { EnemyKindId } from './enemy-kinds';
import { maskFactor } from './mask-sense';
import { passFactor } from './pass-sense';

/** O corpo de quem olha. */
export interface SenseBody {
  readonly position: THREE.Vector3;
  /** Para onde o corpo aponta (rad; 0 = +z). */
  readonly facing: number;
  /** Para onde a cabeça vira, a mais (rad). */
  readonly headYaw: number;
  readonly height: number;
  /** O tipo (os disfarces enganam uns e outros não); sem ele, ninguém é enganado. */
  readonly kind?: { readonly id: EnemyKindId };
  /** Como a cabeça está (o salvo-conduto não acalma quem já está em alerta ou procurando). */
  readonly awareness?: Awareness;
}

type Point = { readonly x: number; readonly y: number; readonly z: number };

/** Os olhos de quem olha neste passo. */
interface Eye {
  x: number;
  y: number;
  z: number;
  /** Para onde a cabeça aponta (rad; 0 = +z). */
  look: number;
}

/**
 * O que um inimigo percebe neste passo:
 * - a Nagi: no cone em volta da cabeça (`facing + headYaw`), até um alcance que encolhe com a
 *   visibilidade dela, com linha de visão dos olhos ao peito; quem sente em volta (`senseAround`, a
 *   nure-onna) a percebe também por trás. Escondida, só encostando. O funayūrei (`seesNearWater`) só
 *   a vê com os pés na água ou a até `seesNearWater` dele (que está sempre na água);
 * - os ruídos: o mais forte, atenuado pela distância e pelo ouvido do tipo; uma lanterna que apaga
 *   perto conta como ruído forte, para ele ir ver;
 * - o Mogu (no cone, perto e à vista) e o companheiro desmaiado mais perto à vista.
 */
export function perceive(body: SenseBody, tactics: Tactics, ctx: EnemyAiContext, fallen: readonly Point[]): SenseReport {
  const out = emptySense();
  const p = body.position;
  const eye: Eye = { x: p.x, y: p.y + body.height * stealthConfig.eyeHeight, z: p.z, look: body.facing + body.headYaw };

  if (ctx.nagi) {
    let sight = seeNagi(eye, tactics, ctx, ctx.nagi);
    // Os disfarces: a máscara engana os kawauso, o salvo-conduto acalma os soldados
    if (sight > 0 && body.kind) {
      const d = Math.hypot(ctx.nagi.x - p.x, ctx.nagi.z - p.z);
      sight *= maskFactor(body.kind.id, ctx.nagi, d) * passFactor(body.kind.id, ctx.nagi, d, body.awareness);
    }
    if (sight > 0) {
      out.sees = true;
      out.sight = sight;
      out.seenAt = { x: ctx.nagi.x, y: ctx.nagi.y, z: ctx.nagi.z };
    }
  }

  hear(out, p, tactics, ctx);

  const m = ctx.mogu;
  if (m?.present) out.seesMogu = inView(eye, m, stealthConfig.moguRange, tactics.sightHalfAngle) && ctx.world.lineOfSight(eye.x, eye.y, eye.z, m.x, m.y + 0.4, m.z);

  let nearest = Infinity;
  for (const f of fallen) {
    const d = Math.hypot(f.x - p.x, f.z - p.z);
    // O próprio corpo (quem chama pode passar todos os caídos)
    if (d < 0.05 && Math.abs(f.y - p.y) < 0.05) continue;
    if (d >= nearest || !inView(eye, f, tactics.sightRange, tactics.sightHalfAngle)) continue;
    if (!ctx.world.lineOfSight(eye.x, eye.y, eye.z, f.x, f.y + 0.3, f.z)) continue;
    nearest = d;
    out.fallenAt = { x: f.x, y: f.y, z: f.z };
  }
  return out;
}

/** Quanto vê a Nagi (0 = não vê): perto, no meio do cone e visível vale mais. */
function seeNagi(eye: Eye, tactics: Tactics, ctx: EnemyAiContext, nagi: NagiStealth): number {
  const cfg = stealthConfig;
  const dx = nagi.x - eye.x;
  const dz = nagi.z - eye.z;
  const d = Math.hypot(dx, dz);
  // Encostada: sente até escondida, e sem olhar; na fumaça, só esbarrando nela
  if (d < (nagi.smoked ? cfg.smokeTouch : cfg.touch)) return 1;
  if (nagi.hidden) return 0;
  if (Number.isFinite(tactics.seesNearWater) && nagi.water <= 0 && d > tactics.seesNearWater) return 0;

  const v = nagi.visibility;
  const range = tactics.sightRange * (cfg.rangeBase + (1 - cfg.rangeBase) * v);
  const angle = Math.abs(angleDiff(eye.look, Math.atan2(dx, dz)));
  const inCone = d <= range && angle <= tactics.sightHalfAngle;
  const around = tactics.senseAround > 0 && d <= tactics.senseAround;
  if (!inCone && !around) return 0;
  if (!ctx.world.lineOfSight(eye.x, eye.y, eye.z, nagi.x, nagi.y + nagi.height * cfg.chestHeight, nagi.z)) return 0;

  let sight = 0;
  if (inCone) {
    const closeness = 1 - d / range;
    const center = 1 - 0.5 * (angle / tactics.sightHalfAngle) ** 2;
    sight = (0.25 + 0.75 * closeness) * center * (cfg.sightFloor + (1 - cfg.sightFloor) * v);
  }
  if (around) sight = Math.max(sight, 0.5 + 0.5 * (1 - d / tactics.senseAround));
  return Math.min(1, Math.max(0.01, sight));
}

/** O ruído mais forte que chega, e as lanternas que apagaram perto. */
function hear(out: SenseReport, p: Point, tactics: Tactics, ctx: EnemyAiContext): void {
  const cfg = stealthConfig;
  for (const n of ctx.noises) {
    const reach = n.radius * tactics.hearing;
    if (reach <= 0) continue;
    const t = Math.hypot(n.x - p.x, n.y - p.y, n.z - p.z) / reach;
    if (t >= 1) continue;
    const heard = n.strength * (t <= cfg.hearCore ? 1 : 1 - (t - cfg.hearCore) / (1 - cfg.hearCore));
    if (heard > out.heard) {
      out.heard = heard;
      out.heardAt = { x: n.x, y: n.y, z: n.z };
    }
  }
  for (const l of ctx.doused) {
    if (Math.hypot(l.x - p.x, l.z - p.z) > cfg.dousedRange || out.heard >= cfg.dousedHeard) continue;
    out.heard = cfg.dousedHeard;
    out.heardAt = { x: l.x, y: l.y, z: l.z };
  }
}

/** O ponto está no cone da cabeça e a até `range` (no plano)? */
function inView(eye: Eye, at: Point, range: number, halfAngle: number): boolean {
  const dx = at.x - eye.x;
  const dz = at.z - eye.z;
  const d = Math.hypot(dx, dz);
  if (d > range) return false;
  return d < 1e-3 || Math.abs(angleDiff(eye.look, Math.atan2(dx, dz))) <= halfAngle;
}

function angleDiff(from: number, to: number): number {
  let d = (to - from) % (Math.PI * 2);
  if (d > Math.PI) d -= Math.PI * 2;
  if (d < -Math.PI) d += Math.PI * 2;
  return d;
}
