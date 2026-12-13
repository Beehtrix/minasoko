/** Um ponto no mundo. */
export interface WitnessPoint {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** O que os aldeões podem ver a cada passo (o main.ts monta). */
export interface WitnessInput {
  /** Os pés da Nagi. */
  readonly nagi: WitnessPoint;
  /** Golpes neste passo: dela num inimigo, ou de um inimigo nela (onde). */
  readonly strikes: readonly WitnessPoint[];
  /** Inimigos caídos ou dormindo. */
  readonly fallen: readonly WitnessPoint[];
  /** Nuvens de fumaça que estouraram neste passo. */
  readonly smoke: readonly WitnessPoint[];
  /** A linha de visão (a da furtividade). */
  lineOfSight(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean;
}

/**
 * Os aldeões como testemunhas (docs/design/mechanics.md, Furtividade): quem vê a Nagi lutando, um
 * guarda caído ou a fumaça estourar grita (um ruído que os guardas ouvem) e foge para longe dela;
 * fica escondido um tempo e volta. (Agente "Testemunhas": a implementação; o VillageDirector usa.)
 */
export class Witnesses {}
