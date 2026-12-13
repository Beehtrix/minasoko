import { passConfig, stealthConfig } from '../data/config';
import type { Awareness, NagiStealth } from './enemy-ai';
import type { EnemyKindId } from './enemy-kinds';

/**
 * Quanto o salvo-conduto (tegata) acalma quem vê (multiplica o quanto ele a vê): 1 não acalma, 0 ela
 * passa sem levantar suspeita. Os soldados Kurozumi (`passConfig.kinds`) a deixam passar à vista
 * quando ela leva o passe ainda válido (`nagi.pass`) e anda (ou está parada) com calma:
 * - correndo (acima de `stealthConfig.runSpeed`, com a folga `passConfig.runSlack`), agachada,
 *   rolando, no ar (pulando, caindo, pendurada) ou nadando (`passConfig.swimDepth`), vale a regra
 *   normal: quem anda assim tem algo a esconder;
 * - quem já está em alerta ou procurando (viu de outro jeito, ou ela bateu em alguém) não se acalma
 *   com o papel; só desconfiado (de um ruído, de um vulto) ainda se acalma ao ver o selo;
 * - os outros tipos não leem o selo.
 *
 * A distância não pesa: com o passe, até encostar nele andando é coisa de quem tem o direito de
 * estar ali. O que ela faz de barulho (passos, lanterna apagando) segue pelo ouvido, à parte.
 */
export function passFactor(kind: EnemyKindId, nagi: NagiStealth, _distance: number, awareness?: Awareness): number {
  if (!nagi.pass || !passConfig.kinds.includes(kind)) return 1;
  if (awareness === 'alert' || awareness === 'search') return 1;
  if (nagi.crouching || nagi.dodging) return 1;
  if (!nagi.grounded || nagi.water >= passConfig.swimDepth) return 1;
  if (nagi.speed > stealthConfig.runSpeed + passConfig.runSlack) return 1;
  return 0;
}

/**
 * O passe no mapa de agora: vale até a Nagi bater em algum inimigo (aí o boato corre e o selo perde o
 * valor ali); recarregar o mapa, ou ir para outro, devolve. Quem diz se ela o tem é o inventário; isto
 * só guarda se ainda vale.
 */
export class TegataPass {
  private struck = false;

  /** Ainda vale neste mapa. */
  get valid(): boolean {
    return !this.struck;
  }

  /** A Nagi acertou um inimigo. */
  onStrike(): void {
    this.struck = true;
  }

  /** Mapa novo (ou recarregado). */
  reset(): void {
    this.struck = false;
  }
}
