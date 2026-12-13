import { RAPIER, type Physics } from '../core/physics';
import { stealthConfig } from '../data/config';
import type { NagiStealth, NoiseEvent, NoiseSource, StealthWorld } from '../enemies/enemy-ai';
import type { PlayerSoundName } from '../player/player-sound-events';
import type { LightCircle } from './lanterns';
import type { SightBlocker } from './smoke';

/**
 * Colisores que não tapam a visão (os corpos dos inimigos, o da Nagi, o do Mogu), por `handle`:
 * quem cria um corpo assim o põe aqui, e tira ao descartar.
 */
export const sightIgnored = new Set<number>();

/** De onde a furtividade lê o mundo (o main.ts monta, com o mapa de agora). */
export interface StealthSource {
  /** Os círculos de luz agora: lanternas acesas do mapa e a lanterna de papel na mão dela. */
  lights(): readonly LightCircle[];
  /** A luz de fundo do mapa (dia claro 1, noite ~0,25). */
  ambient(): number;
  /** Tem capim alto em (x, z)? */
  tallGrassAt(x: number, z: number): boolean;
  /** A fumaça (world/smoke.ts): nenhuma visão a atravessa, e quem está dentro fica escondido. */
  smoke?(): SightBlocker | null;
}

/** O que a furtividade precisa saber da Nagi (o PlayerController serve, mais a água nos pés). */
export interface StealthBody {
  readonly feet: { readonly x: number; readonly y: number; readonly z: number };
  readonly velocity: { readonly x: number; readonly y: number; readonly z: number };
  readonly crouching: boolean;
  readonly dodging: boolean;
  readonly grounded: boolean;
  readonly radius: number;
  readonly height: number;
}

const QUERY_FLAGS = RAPIER.QueryFilterFlags.EXCLUDE_SENSORS;
const seeThrough = (collider: { handle: number }): boolean => !sightIgnored.has(collider.handle);
const UP = { x: 0, y: 1, z: 0 };

/**
 * A furtividade no mundo (docs/design/mechanics.md, Furtividade): quão visível a Nagi está (luz ×
 * postura × movimento), se está escondida (capim alto, debaixo de deque) e a linha de visão dos
 * inimigos (um raio do Rapier que atravessa os corpos de `sightIgnored` e os sensores).
 */
export class StealthField implements StealthWorld {
  constructor(
    protected readonly physics: Physics | null,
    protected readonly source: StealthSource,
  ) {}

  lineOfSight(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean {
    if (this.source.smoke?.()?.blocks(ax, ay, az, bx, by, bz)) return false;
    if (!this.physics) return true;
    const dx = bx - ax;
    const dy = by - ay;
    const dz = bz - az;
    const len = Math.hypot(dx, dy, dz);
    const reach = len - stealthConfig.sightMargin;
    if (reach <= 0) return true;
    const ray = new RAPIER.Ray({ x: ax, y: ay, z: az }, { x: dx / len, y: dy / len, z: dz / len });
    return this.physics.world.castRay(ray, reach, true, QUERY_FLAGS, undefined, undefined, undefined, seeThrough) === null;
  }

  /** O fundo do mapa ou a lanterna mais forte por perto: cheia até `lightCore` do raio, apagando até a borda. */
  lightAt(x: number, _y: number, z: number): number {
    let light = this.source.ambient();
    for (const c of this.source.lights()) {
      if (light >= 1) break;
      const t = Math.hypot(x - c.x, z - c.z) / c.radius;
      if (t >= 1) continue;
      light = Math.max(light, t <= stealthConfig.lightCore ? 1 : (1 - t) / (1 - stealthConfig.lightCore));
    }
    return clamp01(light);
  }

  /** Agachada no capim alto, ou com algo sólido logo acima da cabeça (debaixo de um deque)? */
  hiddenAt(body: StealthBody): boolean {
    const f = body.feet;
    // Dentro da fumaça, em pé ou agachada
    if (this.source.smoke?.()?.inside(f.x, f.y + body.height * 0.5, f.z)) return true;
    if (!body.crouching) return false;
    if (this.source.tallGrassAt(f.x, f.z)) return true;
    if (!this.physics) return false;
    // O raio sai de dentro dela (o corpo dela está em `sightIgnored`) e sobe até um pouco acima da cabeça
    const from = Math.min(0.3, body.height * 0.5);
    const reach = body.height - from + stealthConfig.coverAbove;
    const ray = new RAPIER.Ray({ x: f.x, y: f.y + from, z: f.z }, UP);
    return this.physics.world.castRay(ray, reach, true, QUERY_FLAGS, undefined, undefined, undefined, seeThrough) !== null;
  }

  /** A Nagi vista pelos inimigos agora. `water`: água acima dos pés (m). */
  describe(body: StealthBody, water: number): NagiStealth {
    const f = body.feet;
    const speed = Math.hypot(body.velocity.x, body.velocity.z);
    const wet = Math.max(0, water);
    const hidden = this.hiddenAt(body);
    const smoked = !!this.source.smoke?.()?.inside(f.x, f.y + body.height * 0.5, f.z);
    const cfg = stealthConfig;
    let visibility = 0;
    if (!hidden) {
      const light = this.lightAt(f.x, f.y + body.height * 0.5, f.z);
      const posture = body.crouching ? cfg.crouchFactor : 1;
      const wade = 1 - (1 - cfg.waterFactor) * clamp01(wet / cfg.waistDepth);
      visibility = clamp01(light * posture * movementFactor(speed) * wade);
    }
    return {
      x: f.x,
      y: f.y,
      z: f.z,
      vx: body.velocity.x,
      vz: body.velocity.z,
      speed,
      radius: body.radius,
      height: body.height,
      crouching: body.crouching,
      dodging: body.dodging,
      grounded: body.grounded,
      water: wet,
      visibility,
      hidden,
      smoked,
      // Os disfarces vêm do main.ts (a máscara no rosto, o salvo-conduto válido)
      masked: false,
      pass: false,
    };
  }
}

/** Parada ×0,7, andando ×1, correndo ×1,5 (entre parada e andando, aos poucos). */
export function movementFactor(speed: number): number {
  const cfg = stealthConfig;
  if (speed > cfg.runSpeed) return cfg.runFactor;
  if (speed <= cfg.stillSpeed) return cfg.stillFactor;
  return cfg.stillFactor + (1 - cfg.stillFactor) * clamp01((speed - cfg.stillSpeed) / (cfg.walkSpeed - cfg.stillSpeed));
}

/** Como o ruído se ouve. `grass`: ela está no capim (abafa os passos). */
export interface NoiseOptions {
  grass?: boolean;
}

/**
 * Um som da Nagi visto como ruído para os inimigos (ou null, se ninguém ouve). O passo vale pela
 * força (player-sound-events.ts: agachada ~0,3, andando ~0,44, correndo ~0,87): agachada quase
 * nada, andando ~3 m, correndo ~6,5 m; na água rasa mais alto, no capim mais baixo.
 */
export function noiseOf(name: PlayerSoundName, strength: number, at: { x: number; y: number; z: number }, opts: NoiseOptions = {}): NoiseEvent | null {
  const cfg = stealthConfig;
  const s = clamp01(strength);
  let radius = 0;
  let source: NoiseSource = 'other';
  switch (name) {
    case 'step':
    case 'stepWater': {
      radius = stepRadius(s);
      source = name === 'stepWater' ? 'splash' : s >= cfg.runNoise ? 'run' : 'step';
      if (name === 'stepWater') radius *= cfg.wadeFactor;
      else if (opts.grass) radius *= cfg.grassFactor;
      break;
    }
    case 'land':
      radius = cfg.landRadius[0] + (cfg.landRadius[1] - cfg.landRadius[0]) * s;
      source = 'land';
      if (opts.grass) radius *= cfg.grassFactor;
      break;
    case 'attack':
      radius = cfg.attackRadius;
      source = 'attack';
      break;
    case 'hit':
      radius = cfg.hitRadius;
      source = 'hit';
      break;
    case 'splash':
      radius = cfg.splashRadius;
      source = 'splash';
      break;
    case 'roll':
      radius = cfg.rollRadius * (opts.grass ? cfg.grassFactor : 1);
      source = 'step';
      break;
    case 'grab':
    case 'climb':
      radius = cfg.handRadius;
      break;
    default:
      return null;
  }
  return { x: at.x, y: at.y, z: at.z, radius, strength: s, source };
}

/** Raio do passo pela força: agachada quase nada; de andando (3 m) a correndo (6,5 m), em linha. */
function stepRadius(s: number): number {
  const cfg = stealthConfig;
  if (s < cfg.quietStep) return cfg.quietRadius;
  const t = (s - cfg.walkStep) / (cfg.runStep - cfg.walkStep);
  return Math.max(cfg.walkRadius * 0.8, cfg.walkRadius + (cfg.runRadius - cfg.walkRadius) * t);
}

function clamp01(v: number): number {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}
