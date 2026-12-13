/** Uma nuvem de fumaça: o centro, o raio de agora (m), quanto já durou e quanto dura (s). */
export interface SmokeCloud {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly radius: number;
  readonly age: number;
  readonly life: number;
}

/** Quem corta a visão (a furtividade pergunta; world/stealth.ts). */
export interface SightBlocker {
  /** O segmento de (ax, ay, az) até (bx, by, bz) passa por dentro de alguma nuvem? */
  blocks(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean;
  /** O ponto está dentro de alguma nuvem (quem está lá dentro fica escondido)? */
  inside(x: number, y: number, z: number): boolean;
}

/**
 * As nuvens da bomba de fumaça (docs/design/mechanics.md, Itens): estoura, cresce, dura e se
 * desfaz; nenhuma visão a atravessa e quem está dentro fica escondido. (Agente "Bomba de fumaça":
 * a implementação.)
 */
export class SmokeField implements SightBlocker {
  get clouds(): readonly SmokeCloud[] {
    return [];
  }

  /** Estoura uma nuvem em `at`. */
  burst(_at: { readonly x: number; readonly y: number; readonly z: number }): void {}

  /** As nuvens que estouraram desde a última leitura (para as testemunhas e o som). */
  takeBursts(): { x: number; y: number; z: number }[] {
    return [];
  }

  fixedUpdate(_dt: number): void {}

  blocks(_ax: number, _ay: number, _az: number, _bx: number, _by: number, _bz: number): boolean {
    return false;
  }

  inside(_x: number, _y: number, _z: number): boolean {
    return false;
  }

  clear(): void {}
}
