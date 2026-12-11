import { describe, expect, it } from 'vitest';
import { Perlin } from '../src/core/noise';

describe('Perlin noise', () => {
  const n = new Perlin(42);

  it('é determinístico para a mesma semente e muda com outra', () => {
    expect(new Perlin(42).noise3(1.3, 2.7, 0.4)).toBe(n.noise3(1.3, 2.7, 0.4));
    expect(new Perlin(43).noise3(1.3, 2.7, 0.4)).not.toBe(n.noise3(1.3, 2.7, 0.4));
  });

  it('vale zero nos pontos inteiros da grade e fica em [-1, 1]', () => {
    expect(n.noise3(3, -2, 7)).toBeCloseTo(0, 10);
    let min = Infinity;
    let max = -Infinity;
    for (let i = 0; i < 20000; i++) {
      const v = n.noise3(i * 0.137, i * 0.071 + 3, i * 0.053 - 9);
      min = Math.min(min, v);
      max = Math.max(max, v);
    }
    expect(min).toBeGreaterThanOrEqual(-1);
    expect(max).toBeLessThanOrEqual(1);
    expect(max - min).toBeGreaterThan(1); // usa boa parte da faixa
  });

  it('é contínuo: passos pequenos dão mudanças pequenas', () => {
    let worst = 0;
    for (let i = 0; i < 5000; i++) {
      const x = i * 0.01;
      worst = Math.max(worst, Math.abs(n.noise2(x + 0.01, 1.7) - n.noise2(x, 1.7)));
      worst = Math.max(worst, Math.abs(n.fbm2(x + 0.01, 1.7) - n.fbm2(x, 1.7)));
    }
    expect(worst).toBeLessThan(0.06);
  });
});
