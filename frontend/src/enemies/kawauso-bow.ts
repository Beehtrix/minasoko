import type * as THREE from 'three';
import { bowConfig as cfg } from '../data/config';
import type { Awareness, SenseReport } from './enemy-ai';
import type { EnemyKindId } from './enemy-kinds';

/** O que a reverência precisa de um inimigo (o `Enemy` serve). */
export interface BowBody {
  readonly kind: { readonly id: EnemyKindId };
  readonly brain: { readonly awareness: Awareness };
  readonly combat: { readonly canAct: boolean };
  readonly position: THREE.Vector3;
  facing: number;
}

/** Onde está o Mogu (o `MoguPresence` do contexto serve). */
export type BowMogu = { readonly x: number; readonly y: number; readonly z: number; readonly present?: boolean };

type Phase = 'idle' | 'down' | 'hold' | 'up';

function angleDiff(from: number, to: number): number {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * A reverência do kawauso ao Mogu (docs/design/mechanics.md): vendo o Mogu de perto (até
 * `bowConfig.reach`), sem estar em alerta contra a Nagi, ele se vira para o Mogu e se curva (desce
 * em `down` s, fica `hold` s, volta em `up` s); o Mogu se curva de volta e derrama o prato. Bater
 * nele durante a reverência interrompe. Cada um se curva no máximo uma vez a cada `cooldown` s.
 */
export class KawausoBow {
  /** Curvado agora (0 a 1, para a pose). */
  amount = 0;
  /** Quantas reverências começou (testes e painel). */
  count = 0;
  private phase: Phase = 'idle';
  private time = 0;
  /** Segundos até poder se curvar de novo. */
  private wait = 0;
  /** Para onde se curva (o Mogu, quando a reverência começou ou no último passo em que se sabia). */
  private toX = 0;
  private toZ = 0;
  private hasTo = false;

  /**
   * Passo fixo. Devolve true no passo em que a reverência começa (o Mogu responde). `mogu`: onde
   * ele está (o `ctx.mogu`); null = fora de cena (não se curva); sem o argumento, vale só o
   * `sense.seesMogu` (sem conferir a distância nem virar para ele).
   */
  fixedUpdate(dt: number, enemy: BowBody, sense: SenseReport, mogu?: BowMogu | null): boolean {
    this.wait = Math.max(0, this.wait - dt);
    if (mogu) [this.toX, this.toZ, this.hasTo] = [mogu.x, mogu.z, true];
    if (this.phase === 'idle') {
      if (this.amount > 0) this.amount = Math.max(0, this.amount - dt / cfg.snap);
      if (!this.wants(enemy, sense, mogu)) return false;
      this.phase = 'down';
      this.time = 0;
      this.count++;
      this.wait = cfg.cooldown;
      if (!mogu) this.hasTo = false;
      this.step(dt, enemy);
      return true;
    }
    // Em alerta, apanhando, ou na água: larga a reverência
    if (!enemy.combat.canAct || enemy.brain.awareness === 'alert') {
      this.interrupt();
      return false;
    }
    this.step(dt, enemy);
    return false;
  }

  /** Apanhou (ou entrou em alerta): endireita depressa, e a vez de se curvar fica para depois. */
  interrupt(): void {
    if (this.phase !== 'idle') this.wait = Math.max(this.wait, cfg.cooldown);
    this.phase = 'idle';
    this.time = 0;
  }

  get bowing(): boolean {
    return this.amount > 0;
  }

  /** No meio da reverência (descendo, curvado ou voltando; interrompida não conta). */
  get active(): boolean {
    return this.phase !== 'idle';
  }

  private wants(enemy: BowBody, sense: SenseReport, mogu: BowMogu | null | undefined): boolean {
    if (enemy.kind.id !== 'kawauso' || this.wait > 0 || !sense.seesMogu) return false;
    if (enemy.brain.awareness === 'alert' || !enemy.combat.canAct) return false;
    if (mogu === null) return false;
    if (mogu) {
      if (mogu.present === false) return false;
      if (Math.hypot(mogu.x - enemy.position.x, mogu.z - enemy.position.z) > cfg.reach) return false;
    }
    return true;
  }

  /** Anda a reverência: a curva e o giro para o Mogu. */
  private step(dt: number, enemy: BowBody): void {
    this.time += dt;
    if (this.phase === 'down') {
      this.amount = Math.min(1, this.time / cfg.down);
      if (this.time >= cfg.down) [this.phase, this.time] = ['hold', 0];
    } else if (this.phase === 'hold') {
      this.amount = 1;
      if (this.time >= cfg.hold) [this.phase, this.time] = ['up', 0];
    } else if (this.phase === 'up') {
      this.amount = Math.max(0, 1 - this.time / cfg.up);
      if (this.time >= cfg.up) [this.phase, this.time, this.amount] = ['idle', 0, 0];
    }
    if (this.hasTo && this.phase !== 'up') {
      const p = enemy.position;
      if (Math.hypot(this.toX - p.x, this.toZ - p.z) > 0.2) {
        enemy.facing += angleDiff(enemy.facing, Math.atan2(this.toX - p.x, this.toZ - p.z)) * (1 - Math.exp(-dt * cfg.turn));
      }
    }
  }
}
