/** Um ponto para os olhos dela (no mundo, na altura do que se olha). */
export interface LookPoint {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** O que há em volta da Nagi para ela olhar, cada um se houver. */
export interface LookAround {
  /** O alvo do botão de interagir agora (o aldeão, a lanterna, o Mogu para subir). */
  interact: LookPoint | null;
  /** O inimigo mais perto. */
  threat: LookPoint | null;
  /** O item no chão mais perto. */
  item: LookPoint | null;
  /** O Mogu, se estiver em cena. */
  mogu: LookPoint | null;
  /** Algo acabou de acontecer entre os dois: ela não tira os olhos dele (e o vê de mais longe). */
  moguAttention: boolean;
}

export const lookConfig = {
  /** Até onde (m) ela olha um inimigo, um item no chão e o Mogu (com e sem atenção). */
  threat: 14,
  item: 4,
  mogu: 6,
  moguAttentive: 14,
};
const cfg = lookConfig;

/**
 * Para onde a cabeça dela vai, em ordem: o que o botão de interagir vai fazer, um inimigo perto, um
 * item no chão perto e, por fim, o Mogu. `attentive`: sem desviar o olhar. O animador ainda só
 * vira a cabeça se o alvo estiver no campo de visão dela.
 */
export function chooseLook(feet: LookPoint, around: LookAround): { at: LookPoint; attentive: boolean } | null {
  const within = (p: LookPoint | null, reach: number): p is LookPoint => !!p && Math.hypot(p.x - feet.x, p.z - feet.z) <= reach;
  if (around.interact) return { at: around.interact, attentive: true };
  if (within(around.threat, cfg.threat)) return { at: around.threat, attentive: true };
  if (within(around.item, cfg.item)) return { at: around.item, attentive: true };
  if (within(around.mogu, around.moguAttention ? cfg.moguAttentive : cfg.mogu)) return { at: around.mogu, attentive: around.moguAttention };
  return null;
}
