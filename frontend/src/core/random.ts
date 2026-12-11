/**
 * Sorteio que depende só da posição: o mesmo (x, z, salt) dá sempre o mesmo número em [0, 1).
 * Serve para espalhar coisas pelo mundo (árvores, pedras) de forma repetível, sem guardar lista.
 */
export function cellRandom(x: number, z: number, salt = 0): number {
  let h = Math.imul(x | 0, 0x27d4eb2d) ^ Math.imul(z | 0, 0x165667b1) ^ Math.imul(salt | 0, 0x1b873593);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  h ^= h >>> 15;
  return (h >>> 0) / 4294967296;
}
