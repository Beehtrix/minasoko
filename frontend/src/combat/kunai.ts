import type * as THREE from 'three';
import type { Physics } from '../core/physics';
import type { NoiseEvent } from '../enemies/enemy-ai';
import type { CombatTarget, CombatTargets } from './targets';

/** O que a kunai precisa do jogo (o main.ts monta). */
export interface KunaiDeps {
  physics: Physics;
  scene: THREE.Scene;
  targets: CombatTargets;
  /** De onde sai (a mão dela, mais ou menos) e para onde ela olha (rad). */
  origin(): { from: THREE.Vector3; facing: number };
  /** O alvo travado agora (ou null). */
  lockTarget(): CombatTarget | null;
  /** O corpo da Nagi, que a kunai ignora. */
  ignore(): unknown;
  /** Deixa uma kunai no chão para recolher. */
  drop(at: THREE.Vector3): void;
}

/**
 * A kunai (docs/design/mechanics.md, Itens): R joga, no alvo travado ou reto com ajuda de mira;
 * voa reta e rápida, tira 1 de vida de quem acerta, crava no chão ou na parede (e vira item para
 * recolher), corta a corda das lanternas e faz barulho onde bate. (Provisório: não joga.)
 */
export class KunaiThrower {
  constructor(protected readonly deps: KunaiDeps) {}

  /** Dá para jogar agora? */
  canThrow(): boolean {
    return false;
  }

  /** Joga (o item já saiu do inventário). Devolve se saiu. */
  throw(): boolean {
    return false;
  }

  /** Passo fixo: o voo. Devolve os ruídos de onde bateu. */
  fixedUpdate(_dt: number): NoiseEvent[] {
    return [];
  }

  render(_frameDt: number): void {}

  /** Some com as kunai em voo (troca de mapa). */
  clear(): void {}
}
