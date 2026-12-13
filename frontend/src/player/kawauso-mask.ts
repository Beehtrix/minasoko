/** O que pode derrubar a máscara, a cada passo (o main.ts monta). */
export interface MaskWatch {
  /** Correndo (acima da corrida da furtividade). */
  readonly running: boolean;
  readonly rolling: boolean;
  readonly attacking: boolean;
  /** Levou golpe neste passo. */
  readonly hurt: boolean;
  /** A distância (m) do kawauso de pé mais perto que a vê agora (Infinity: nenhum). */
  readonly seenBy: number;
}

/** Pôs, tirou, ou caiu sozinha. */
export type MaskEvent = 'on' | 'off' | 'fell';

/**
 * A máscara kawauso (docs/design/mechanics.md, Itens-chave): a Nagi põe e tira pelo inventário; de
 * longe os kawauso não desconfiam dela; cai ao correr, rolar, atacar, apanhar ou ser encarada de
 * perto. (Agente "Máscara kawauso": a implementação.)
 */
export class KawausoMask {
  /** No rosto agora. */
  on = false;

  /** Dá para pôr (ou tirar) agora? */
  canToggle(): boolean {
    return false;
  }

  /** Põe ou tira. Devolve se mudou. */
  toggle(): boolean {
    return false;
  }

  /** Passo fixo: devolve o que aconteceu (ou null). */
  fixedUpdate(_dt: number, _watch: MaskWatch): MaskEvent | null {
    return null;
  }

  /** Um inimigo de `kind` caiu: ele deixa a máscara no chão? (`has`: a Nagi já tem uma) */
  dropsFrom(_kind: string, _has: boolean): boolean {
    return false;
  }

  /** Volta ao começo (recarregar o jogo). */
  reset(): void {
    this.on = false;
  }
}
