import type { Hit } from '../combat/targets';
import type { Awareness, EnemyAiContext, SenseReport } from './enemy-ai';

/**
 * A cabeça de um inimigo: o ciclo ronda → suspeita → alerta → busca → volta, a perseguição e o
 * turno de ataque (docs/design/mechanics.md, "A IA dos inimigos"). (Provisório: fica na ronda.)
 */
export class EnemyBrain {
  awareness: Awareness = 'patrol';
  /** 0 a 1: em 0,5 desconfia, em 1 entra em alerta. */
  suspicion = 0;

  /** Passo fixo: lê o que ele percebeu e decide. */
  fixedUpdate(_dt: number, _sense: SenseReport, _ctx: EnemyAiContext): void {}

  /** Apanhou (antes do dano). */
  onHit(_hit: Hit): void {}

  /** Seguindo a ronda de sempre (sem perseguir nem procurar). */
  get patrolling(): boolean {
    return this.awareness === 'patrol' || this.awareness === 'return';
  }
}
