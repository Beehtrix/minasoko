import type { Physics } from '../core/physics';
import type { NagiStealth, NoiseEvent, NoiseSource, StealthWorld } from '../enemies/enemy-ai';
import type { PlayerSoundName } from '../player/player-sound-events';
import type { LightCircle } from './lanterns';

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

/**
 * A furtividade no mundo (docs/design/mechanics.md, Furtividade): quão visível a Nagi está (luz ×
 * postura × movimento), se está escondida (capim alto, debaixo de deque) e a linha de visão dos
 * inimigos (um raio do Rapier). (Provisório: sempre à vista e com linha livre.)
 */
export class StealthField implements StealthWorld {
  constructor(
    protected readonly physics: Physics | null,
    protected readonly source: StealthSource,
  ) {}

  lineOfSight(_ax: number, _ay: number, _az: number, _bx: number, _by: number, _bz: number): boolean {
    return true;
  }

  lightAt(_x: number, _y: number, _z: number): number {
    return 1;
  }

  /** A Nagi vista pelos inimigos agora. `water`: água acima dos pés (m). */
  describe(body: StealthBody, water: number): NagiStealth {
    const f = body.feet;
    return {
      x: f.x,
      y: f.y,
      z: f.z,
      vx: body.velocity.x,
      vz: body.velocity.z,
      speed: Math.hypot(body.velocity.x, body.velocity.z),
      radius: body.radius,
      height: body.height,
      crouching: body.crouching,
      dodging: body.dodging,
      grounded: body.grounded,
      water: Math.max(0, water),
      visibility: 1,
      hidden: false,
    };
  }
}

/** Um som da Nagi visto como ruído para os inimigos (ou null, se ninguém ouve). (Provisório: raio fixo.) */
export function noiseOf(name: PlayerSoundName, strength: number, at: { x: number; y: number; z: number }): NoiseEvent | null {
  const radius: Partial<Record<PlayerSoundName, number>> = { step: 3, stepWater: 5, land: 8, attack: 6, hit: 10, splash: 8, roll: 4 };
  const r = radius[name];
  if (!r) return null;
  const source: NoiseSource = name === 'land' ? 'land' : name === 'attack' ? 'attack' : name === 'hit' ? 'hit' : name === 'splash' || name === 'stepWater' ? 'splash' : 'step';
  return { x: at.x, y: at.y, z: at.z, radius: r * (0.5 + 0.5 * strength), strength, source };
}
