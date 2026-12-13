import { smokeConfig as cfg } from '../data/config';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { SmokeField } from '../world/smoke';
import type { LobLanding, Lobber, ToolUser } from './lob';
import type { CombatTarget } from './targets';

/** O que aconteceu com uma bomba de fumaça (para o som): saiu da mão, ou estourou. */
export interface SmokeBombEvent {
  readonly kind: 'throw' | 'burst';
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export interface SmokeBombDeps {
  /** O arremesso em arco, comum às ferramentas (combat/lob.ts). */
  lob: Lobber;
  /** As nuvens (world/smoke.ts). */
  smoke: SmokeField;
  /** Os pés dela (para estourar ali, quando a mira está perto demais). Sem isso, sempre voa. */
  feet?(): { readonly x: number; readonly y: number; readonly z: number };
  /** O alvo travado agora (o mesmo do arco). Sem isso, sempre voa. */
  lockTarget?(): CombatTarget | null;
  onEvent?(event: SmokeBombEvent): void;
}

/** Para fora da parede (m), quando a bomba bate de lado: a nuvem não nasce dentro dela. */
const WALL_BACK = 0.3;
/** Normal mais em pé que isto é chão (a nuvem nasce ali mesmo). */
const FLOOR_NORMAL = 0.6;

/**
 * A bomba de fumaça (docs/design/mechanics.md, Itens): jogada em arco (combat/lob.ts, mirando os
 * pés do alvo), estoura onde cai numa nuvem que corta a visão (world/smoke.ts). Com o alvo travado
 * a menos de `feetRange` m, não há voo: estoura na hora, aos pés dela (a fuga clássica). Batendo
 * numa parede ou num alvo, a nuvem nasce no chão logo abaixo. O estouro é um "puf" baixo, que só
 * quem está bem perto ouve.
 */
export class SmokeBombThrower implements ToolUser {
  private cool = 0;
  /** Os ruídos dos estouros desde o último passo (o arco pousa antes do nosso passo fixo). */
  private readonly pending: NoiseEvent[] = [];

  constructor(protected readonly deps: SmokeBombDeps) {}

  can(): boolean {
    return this.cool <= 0 && this.deps.lob.canThrow();
  }

  use(): boolean {
    if (!this.can()) return false;
    const feet = this.closeFeet();
    if (feet) {
      this.cool = cfg.cooldown;
      this.burstAt(feet.x, feet.y, feet.z);
      return true;
    }
    const thrown = this.deps.lob.throw({
      item: 'smoke-bomb',
      range: cfg.range,
      ahead: cfg.ahead,
      aimAt: 'feet',
      spin: cfg.spin,
      onLand: (landing) => this.land(landing),
    });
    if (!thrown) return false;
    this.cool = cfg.cooldown;
    // O som de sair da mão é dela (sem os pés, a origem: quem toca não mede distância)
    const from = this.deps.feet?.() ?? { x: 0, y: 0, z: 0 };
    this.deps.onEvent?.({ kind: 'throw', x: from.x, y: from.y, z: from.z });
    return true;
  }

  fixedUpdate(dt: number): NoiseEvent[] {
    this.cool = Math.max(0, this.cool - dt);
    if (this.pending.length === 0) return [];
    return this.pending.splice(0);
  }

  render(_frameDt: number): void {}

  clear(): void {
    this.cool = 0;
    this.pending.length = 0;
  }

  /** Os pés dela, se o alvo travado está perto demais para valer o voo; senão null. */
  private closeFeet(): { x: number; y: number; z: number } | null {
    const target = this.deps.lockTarget?.();
    const feet = this.deps.feet?.();
    if (!target || !target.alive || !feet) return null;
    const d = Math.hypot(target.position.x - feet.x, target.position.z - feet.z);
    return d < cfg.feetRange ? { x: feet.x, y: feet.y, z: feet.z } : null;
  }

  /** Pousou: no chão, estoura ali; numa parede ou num alvo, no chão logo abaixo (um pouco para fora). */
  private land(l: LobLanding): void {
    const floor = l.normal !== null && l.normal.y >= FLOOR_NORMAL;
    if (floor) return this.burstAt(l.at.x, l.at.y, l.at.z);
    const x = l.at.x - l.dirX * WALL_BACK;
    const z = l.at.z - l.dirZ * WALL_BACK;
    const ground = this.deps.lob.groundBelow(x, l.at.y, z);
    this.burstAt(x, ground ?? l.at.y, z);
  }

  private burstAt(x: number, y: number, z: number): void {
    this.deps.smoke.burst({ x, y, z });
    if (cfg.noiseRadius > 0) this.pending.push({ x, y, z, radius: cfg.noiseRadius, strength: cfg.noiseStrength, source: 'other' });
    this.deps.onEvent?.({ kind: 'burst', x, y, z });
  }
}
