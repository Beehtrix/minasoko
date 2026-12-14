import { defenseConfig } from '../data/config';
import type { AttackId as EnemyAttackId } from '../enemies/enemy-attacks';
import type { AbbotAct } from '../enemies/abbot';

/**
 * A defesa da Nagi contra os golpes dos inimigos (docs/design/mechanics.md, Combate → Defesa).
 *
 * Um botão só, Guarda: o aperto abre a janela do aparo (`parryWindow`); segurando depois dela, bloqueia.
 * Quem decide o que aconteceu com um golpe é o próprio teste de acerto do inimigo (enemy-attacks.ts,
 * abbot.ts, training-spinner.ts): ele sabe de onde veio o golpe e cambaleia sozinho no aparo. A Nagi
 * só conta o estado dela (`NagiDefense`), e o golpe sai marcado com o resultado (`DefenseOutcome`).
 *
 *   hit            pegou: vida e empurrão, como sempre
 *   blocked        bloqueado de frente: sem vida, empurrão menor, enche a postura (player/guard.ts)
 *   parried        aparado: sem vida nem empurrão; quem bateu cambaleia, abre o contra-golpe
 *   perfect-dodge  rolou no último instante (o golpe teria pegado): câmera lenta e contra-golpe
 */
export type DefenseOutcome = 'hit' | 'blocked' | 'parried' | 'perfect-dodge';

/**
 * Um golpe que chegou à Nagi, de qualquer lado (inimigos comuns, abade, giratório de treino): quem
 * aplica é um só, o `receiveStrike` do main.ts (vida, postura, empurrão, som, efeito, câmera lenta).
 * `EnemyStrike` e `AbbotStrike` já têm este formato.
 */
export interface IncomingStrike {
  readonly damage: number;
  /** Para onde empurra (unitário, no plano): de quem bateu para ela. */
  readonly dirX: number;
  readonly dirZ: number;
  readonly knock: number;
  readonly lift: number;
  readonly attack: string;
  readonly outcome: DefenseOutcome;
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** Aplica um golpe que chegou. Devolve se tirou vida (para quem precisa saber, ex. o tranco da câmera). */
export type StrikeReceiver = (strike: IncomingStrike) => boolean;

/** O estado da guarda da Nagi, visto pelos golpes. */
export interface NagiDefense {
  /** Dentro da janela do aparo (logo depois de apertar Guarda). */
  readonly parrying: boolean;
  /** Segurando a guarda depois da janela (e a guarda não está quebrada). */
  readonly blocking: boolean;
  /** Para onde ela olha (unitário, no plano): só o que vem de frente se apara ou bloqueia. */
  readonly facingX: number;
  readonly facingZ: number;
  /** O progresso do rolamento (0 a 1) enquanto rola; null fora dele. */
  readonly rollT: number | null;
}

/** O que um golpe aceita: aparar e bloquear (a esquiva perfeita vale para todos). */
export interface AttackGuardRules {
  readonly parry: boolean;
  readonly block: boolean;
}

/** Sem guarda e sem rolar (testes, e quem não passa defesa). */
export const NO_DEFENSE: NagiDefense = { parrying: false, blocking: false, facingX: 0, facingZ: 1, rollT: null };

/** Corpo a corpo alto: apara e bloqueia. */
export const MELEE: AttackGuardRules = { parry: true, block: true };
/** Golpe baixo (se pula), golpe de área: nem um nem outro. */
export const UNGUARDABLE: AttackGuardRules = { parry: false, block: false };
/** Projétil (a água da concha): só se bloqueia. */
export const BLOCK_ONLY: AttackGuardRules = { parry: false, block: true };

/** O que cada ataque dos inimigos comuns aceita. Baixos (varredura, cauda) se pulam; a concha só se bloqueia. */
export const ENEMY_GUARD_RULES: Readonly<Record<EnemyAttackId, AttackGuardRules>> = {
  thrust: MELEE,
  sweep: UNGUARDABLE,
  lunge: MELEE,
  ladle: BLOCK_ONLY,
  tail: UNGUARDABLE,
  strike: MELEE,
};

/** O que cada golpe do abade aceita; o que não está aqui (salto, onda, emergir) é área: nem um nem outro. */
export const ABBOT_GUARD_RULES: Readonly<Partial<Record<AbbotAct, AttackGuardRules>>> = {
  sweep: MELEE,
  thrust: MELEE,
  counter: MELEE,
};

/** As regras de um golpe do abade (área, se não estiver na tabela). */
export function abbotGuardRules(act: AbbotAct): AttackGuardRules {
  return ABBOT_GUARD_RULES[act] ?? UNGUARDABLE;
}

/**
 * O golpe que vem de `fromX, fromZ` (direção do atacante a partir dela, não precisa ser unitária)
 * está dentro do cone da frente dela (`defenseConfig.guardCone`, graus no total)?
 */
export function facesAttack(def: NagiDefense, fromX: number, fromZ: number): boolean {
  const len = Math.hypot(fromX, fromZ);
  if (len < 1e-6) return true; // em cima dela: vale como de frente
  const cos = (def.facingX * fromX + def.facingZ * fromZ) / len;
  return cos >= Math.cos(((defenseConfig.guardCone / 2) * Math.PI) / 180);
}

/** Rolando, com o rolamento começado há pouco (`perfectWindow`, em fração do rolamento)? */
export function isPerfectDodge(rollT: number | null): boolean {
  return rollT !== null && rollT <= defenseConfig.perfectWindow;
}

/**
 * O que acontece com um golpe que *tocou* a Nagi (chamar só depois do teste de toque, inclusive
 * rolando). `dodging`: está nos iframes do rolamento (aí ou é esquiva perfeita, ou o golpe só não pega:
 * devolve null). `fromX, fromZ`: do corpo dela para quem bateu (ou de onde veio o projétil).
 */
export function resolveDefense(
  def: NagiDefense,
  rules: AttackGuardRules,
  dodging: boolean,
  fromX: number,
  fromZ: number,
): DefenseOutcome | null {
  if (dodging) return isPerfectDodge(def.rollT) ? 'perfect-dodge' : null;
  const front = facesAttack(def, fromX, fromZ);
  if (rules.parry && def.parrying && front) return 'parried';
  // A janela do aparo também segura o que não se apara (bloqueio), se vier de frente
  if (rules.block && (def.blocking || def.parrying) && front) return 'blocked';
  return 'hit';
}
