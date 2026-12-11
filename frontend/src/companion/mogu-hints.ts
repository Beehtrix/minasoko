/** Um ponto no mundo. */
export interface HintPoint {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** O que o Mogu sabe que pode mostrar a ela. */
export interface HintInput {
  /** Os pés dela e para onde ela olha (yaw). */
  nagi: HintPoint & { readonly facing: number };
  /** Os itens no chão à vista (com a chave de cada um). */
  items: readonly (HintPoint & { readonly key: string })[];
  /** As lanternas do mapa. */
  lanterns: readonly (HintPoint & { readonly lit: boolean })[];
}

/** O que ele aponta agora. */
export interface Hint {
  kind: 'item' | 'lantern';
  at: HintPoint;
}

export const hintConfig = {
  /** Itens: até onde (m) dela ele aponta; ela "vê" o que está a menos de `sees` m e dentro de `view` graus do rumo dela. */
  itemReach: 9,
  sees: 5,
  view: 60,
  itemWait: 25,
  /** Lanternas apagadas: até onde (m) dela, e o intervalo (s) entre duas. */
  lanternReach: 10,
  lanternWait: 60,
};
const cfg = hintConfig;

/**
 * As dicas do Mogu: um item no chão que ela ainda não viu, uma lanterna apagada que ela pode
 * acender. Cada coisa é mostrada uma vez por visita ao mapa; o que ela já viu sozinha, ele não
 * aponta. Só a conta: a cena (apontar, o som) é do BondDirector.
 */
export class HintScout {
  private readonly done = new Set<string>();
  private itemWait = 3;
  private lanternWait = 8;

  /** Mapa novo: tudo pode ser mostrado de novo. */
  reset(): void {
    this.done.clear();
    this.itemWait = 3;
    this.lanternWait = 8;
  }

  /** A cada passo. Devolve o que ele aponta agora, ou null. */
  update(dt: number, s: HintInput): Hint | null {
    this.itemWait = Math.max(0, this.itemWait - dt);
    this.lanternWait = Math.max(0, this.lanternWait - dt);
    const n = s.nagi;
    let best: (HintPoint & { key: string }) | null = null;
    let bestDist = Infinity;
    for (const item of s.items) {
      if (this.done.has(item.key)) continue;
      const dist = Math.hypot(item.x - n.x, item.z - n.z);
      if (dist > cfg.itemReach) continue;
      // Ela está de frente para ele e perto: já viu, não precisa de dica
      const off = Math.abs(angleDiff(n.facing, Math.atan2(item.x - n.x, item.z - n.z))) * (180 / Math.PI);
      if (dist <= cfg.sees && off <= cfg.view) {
        this.done.add(item.key);
        continue;
      }
      if (dist < bestDist) [best, bestDist] = [item, dist];
    }
    if (best && this.itemWait <= 0) {
      this.done.add(best.key);
      this.itemWait = cfg.itemWait;
      return { kind: 'item', at: best };
    }
    if (this.lanternWait > 0) return null;
    for (const l of s.lanterns) {
      const key = `lantern:${l.x.toFixed(1)},${l.z.toFixed(1)}`;
      if (l.lit || this.done.has(key) || Math.hypot(l.x - n.x, l.z - n.z) > cfg.lanternReach) continue;
      this.done.add(key);
      this.lanternWait = cfg.lanternWait;
      return { kind: 'lantern', at: l };
    }
    return null;
  }
}

function angleDiff(a: number, b: number): number {
  return Math.atan2(Math.sin(b - a), Math.cos(b - a));
}
