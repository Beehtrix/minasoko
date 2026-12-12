/**
 * Grades de sorteio ancoradas. Tudo o que é espalhado pelo mapa (árvores, pedras, grama, tocas,
 * postos) sorteia por célula de uma grade; a célula 0 começa sempre em `SCATTER_ANCHOR`, e não na
 * borda do mapa. Assim, quando o mapa cresce, as células que já existiam continuam com o mesmo
 * índice e o mesmo sorteio: o que já estava plantado não muda de lugar.
 */
export const SCATTER_ANCHOR = -128;

/** Os índices [from, to) das células de lado `cell` que cabem inteiras entre `lo` e `hi`. */
export function anchoredCells(lo: number, hi: number, cell: number): { from: number; to: number } {
  return { from: Math.ceil((lo - SCATTER_ANCHOR) / cell), to: Math.floor((hi - SCATTER_ANCHOR) / cell) };
}

/** Onde começa a célula `c` de uma grade de lado `cell`. */
export function cellStart(c: number, cell: number): number {
  return SCATTER_ANCHOR + c * cell;
}

/**
 * Os pontos `origin + i * step` que caem entre `lo` e `hi`, com o seu índice. `origin` é onde a
 * varredura começava quando o mapa ia de -128 a 128: os pontos de então continuam os mesmos.
 */
export function anchoredSteps(lo: number, hi: number, origin: number, step: number): { at: number; i: number }[] {
  const out: { at: number; i: number }[] = [];
  for (let i = Math.ceil((lo - origin) / step - 1e-9); origin + i * step <= hi + 1e-9; i++) out.push({ at: origin + i * step, i });
  return out;
}

/** Pontos guardados por célula, para achar os vizinhos de um lugar sem varrer a lista inteira. */
export class SpotGrid<T extends { x: number; z: number }> {
  private readonly cells = new Map<number, T[]>();

  constructor(
    private readonly cell: number,
    items: Iterable<T> = [],
  ) {
    for (const item of items) this.add(item);
  }

  add(item: T): void {
    const k = key(Math.floor(item.x / this.cell), Math.floor(item.z / this.cell));
    const list = this.cells.get(k);
    if (list) list.push(item);
    else this.cells.set(k, [item]);
  }

  /** Algum ponto a até `reach` de (x, z) passa em `test`? */
  some(x: number, z: number, reach: number, test: (item: T) => boolean): boolean {
    const x0 = Math.floor((x - reach) / this.cell);
    const x1 = Math.floor((x + reach) / this.cell);
    const z0 = Math.floor((z - reach) / this.cell);
    const z1 = Math.floor((z + reach) / this.cell);
    for (let cz = z0; cz <= z1; cz++) {
      for (let cx = x0; cx <= x1; cx++) {
        const list = this.cells.get(key(cx, cz));
        if (list?.some(test)) return true;
      }
    }
    return false;
  }
}

function key(cx: number, cz: number): number {
  return (cx + 4096) * 8192 + (cz + 4096);
}
