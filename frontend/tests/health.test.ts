import { describe, expect, it } from 'vitest';
import { healthConfig } from '../src/data/config';
import { Health, strokes } from '../src/player/health';
import { healthLook, healthStrokesConfig } from '../src/ui/health-strokes';

describe('pinceladas de vida', () => {
  it('cada pincelada vale 2 pontos e se apaga pela metade', () => {
    expect(strokes(10, 10)).toEqual(['full', 'full', 'full', 'full', 'full']);
    expect(strokes(9, 10)).toEqual(['full', 'full', 'full', 'full', 'half']);
    expect(strokes(4, 10)).toEqual(['full', 'full', 'empty', 'empty', 'empty']);
    expect(strokes(1, 10)).toEqual(['half', 'empty', 'empty', 'empty', 'empty']);
    expect(strokes(0, 10)).toEqual(['empty', 'empty', 'empty', 'empty', 'empty']);
  });

  it('a vida cheia começa com 5 pinceladas', () => {
    expect(strokes(healthConfig.max, healthConfig.max)).toHaveLength(5);
  });

  it('discretas cheias e paradas; acesas ferida ou logo depois de mudar; pulsando no fim', () => {
    expect(healthLook(10, 10, 99)).toEqual({ opacity: healthStrokesConfig.calm, low: false });
    expect(healthLook(10, 10, 0.5).opacity).toBe(healthStrokesConfig.lit);
    expect(healthLook(7, 10, 99).opacity).toBe(healthStrokesConfig.lit);
    expect(healthLook(2, 10, 99)).toEqual({ opacity: healthStrokesConfig.lit, low: true });
  });
});

describe('vida da Nagi', () => {
  it('golpe tira vida e deixa um instante de invencibilidade', () => {
    const h = new Health(10);
    expect(h.damage(3, 'debug')).toBe(true);
    expect(h.current).toBe(7);
    // Colado no primeiro, o segundo não pega
    expect(h.damage(3, 'debug')).toBe(false);
    expect(h.current).toBe(7);
    h.update(healthConfig.iframes + 0.01);
    expect(h.damage(3, 'debug')).toBe(true);
    expect(h.current).toBe(4);
  });

  it('cura até o máximo; morta não se cura, só voltando', () => {
    const h = new Health(10, 6);
    h.heal(99);
    expect(h.current).toBe(10);
    h.kill('debug');
    h.heal(5);
    expect(h.current).toBe(0);
    h.fill();
    expect(h.current).toBe(10);
    expect(h.dead).toBe(false);
  });

  it('a morte avisa uma vez só, com a origem', () => {
    const h = new Health(4);
    const deaths: string[] = [];
    h.onDeath((source) => deaths.push(source));
    h.damage(3, 'fall');
    h.update(5);
    h.damage(3, 'enemy');
    h.update(5);
    h.damage(3, 'enemy');
    expect(h.current).toBe(0);
    expect(deaths).toEqual(['enemy']);
  });

  it('morrer de uma vez passa pela invencibilidade', () => {
    const h = new Health(10);
    h.damage(1, 'debug');
    h.kill('fall');
    expect(h.dead).toBe(true);
  });

  it('avisa as mudanças com o quanto mudou; voltar a um save não conta como golpe', () => {
    const h = new Health(10);
    const seen: [number, number, string | null][] = [];
    h.onChange((hp, delta, source) => seen.push([hp, delta, source]));
    h.damage(2, 'drown');
    h.heal(1);
    h.restore(3);
    h.restore(3);
    expect(seen).toEqual([
      [8, -2, 'drown'],
      [9, 1, null],
      [3, -6, null],
    ]);
    expect(h.invulnerable).toBe(0);
  });

  it('a proteção ao voltar segura os golpes pelo tempo dado', () => {
    const h = new Health(10);
    h.protect(2);
    h.update(1.5);
    expect(h.damage(1, 'enemy')).toBe(false);
    h.update(0.6);
    expect(h.damage(1, 'enemy')).toBe(true);
  });

  it('pontos são inteiros e ficam entre 0 e o máximo', () => {
    expect(new Health(10, 99).current).toBe(10);
    expect(new Health(10, -3).current).toBe(0);
    expect(new Health(10, 4.6).current).toBe(5);
    const h = new Health(10);
    expect(h.damage(0, 'debug')).toBe(false);
    expect(h.damage(-2, 'debug')).toBe(false);
    expect(h.current).toBe(10);
  });
});
