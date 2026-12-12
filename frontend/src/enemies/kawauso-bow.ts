import type { Enemy } from './enemies';
import type { SenseReport } from './enemy-ai';

/**
 * A reverência do kawauso ao Mogu (docs/design/mechanics.md): vendo o Mogu de perto, sem estar em
 * alerta contra a Nagi, ele se curva; o Mogu se curva de volta e derrama o prato. Bater nele
 * durante a reverência interrompe. (Provisório: não se curva.)
 */
export class KawausoBow {
  /** Curvado agora (0 a 1, para a pose). */
  amount = 0;

  /** Passo fixo. Devolve true no passo em que a reverência começa (o Mogu responde). */
  fixedUpdate(_dt: number, _enemy: Enemy, _sense: SenseReport): boolean {
    return false;
  }

  /** Apanhou: interrompe. */
  interrupt(): void {
    this.amount = 0;
  }

  get bowing(): boolean {
    return this.amount > 0;
  }
}
