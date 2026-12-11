import { Perlin } from '../core/noise';

/** Ruído da cobertura do chão: manchas, trilhas, bosques. Compartilhado entre textura e vegetação. */
export const cover = new Perlin(77);

/** Trilhas de terra: linhas finas onde um ruído largo cruza o zero. 1 = no meio da trilha. */
export function trailAt(x: number, z: number): number {
  const d = Math.abs(cover.fbm2(x * 0.016 + 90, z * 0.016 + 90, 2));
  const t = Math.min(1, Math.max(0, (d - 0.012) / (0.05 - 0.012)));
  return 1 - t * t * (3 - 2 * t);
}

/** Bosques: onde as árvores se juntam (perto de 1) e onde rareiam (perto de 0). */
export function groveAt(x: number, z: number): number {
  const n = cover.fbm2(x * 0.025 + 7, z * 0.025 + 7, 3);
  const t = Math.min(1, Math.max(0, (n + 0.15) / 0.45));
  return t * t * (3 - 2 * t);
}
