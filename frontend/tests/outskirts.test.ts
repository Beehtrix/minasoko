import { describe, expect, it } from 'vitest';
import { MINASOKO } from '../src/world/maps/minasoko';
import { MINASOKO_VILLAGERS } from '../src/world/maps/minasoko-villagers';
import { VALLEY_HALF } from '../src/world/terrain-shape';
import { OUTSKIRTS, SITES } from '../src/world/village-layout';
import { PATHS } from '../src/world/village-paths';

/** Fora do quadrado do vale antigo (o mapa cresceu em volta dele). */
const outside = (p: { x: number; z: number }): boolean => Math.max(Math.abs(p.x), Math.abs(p.z)) > VALLEY_HALF;

describe('povoados de fora do vale', () => {
  const hamlets = Object.entries(OUTSKIRTS);
  const near = (c: { x: number; z: number }, reach: number) => SITES.filter((s) => Math.hypot(s.x - c.x, s.z - c.z) < reach);

  it('ficam todos na terra nova, cada um com as suas construções', () => {
    for (const [name, c] of hamlets) {
      expect(outside(c), name).toBe(true);
      expect(near(c, 45).length, name).toBeGreaterThanOrEqual(name === 'lookout' ? 1 : 2);
    }
    expect(SITES.filter(outside).length).toBeGreaterThanOrEqual(30);
  });

  it('um caminho chega a cada povoado, e todo terreno de fora tem um por perto', () => {
    const toPath = (x: number, z: number): number => Math.min(...PATHS.flatMap((p) => p.points.map(([px, pz]) => Math.hypot(px - x, pz - z))));
    for (const [name, c] of hamlets) expect(toPath(c.x, c.z), name).toBeLessThan(30);
    // O porão afundado é da maré: chega-se a ele pelo banco de areia, não por caminho de terra
    for (const s of SITES.filter((s) => outside(s) && !s.tidal)) expect(toPath(s.x, s.z), s.name).toBeLessThan(30);
  });

  it('o alagado continua livre: só a margem seca do oeste tem construção', () => {
    // Fora o porão afundado, na ilhota do fim do banco de areia (a maré o cobre: tide-path.test.ts)
    const marsh = SITES.filter((s) => s.x > 150 && s.z > -150 && !s.tidal);
    expect(marsh.length).toBeGreaterThanOrEqual(3);
    // As cabanas ficam na beira: os terrenos param antes da areia (o píer é que avança)
    for (const s of marsh) expect(s.x + Math.max(s.halfX, s.halfZ), s.name).toBeLessThan(198);
  });

  it('cada povoado aparece com nome no mapa, menos o mirante', () => {
    const labels = (MINASOKO.places ?? []).filter(outside);
    for (const [name, c] of hamlets) {
      if (name === 'lookout') continue;
      expect(labels.some((p) => Math.hypot(p.x - c.x, p.z - c.z) < 60), name).toBe(true);
    }
  });

  it('tem gente em volta: alguns aldeões trabalham fora do vale', () => {
    const out = MINASOKO_VILLAGERS.filter((v) => {
      const at = v.at as { site?: string; x: number; z: number };
      const site = at.site ? SITES.find((s) => s.name === at.site) : undefined;
      return outside(site ?? at);
    });
    expect(out.length).toBeGreaterThanOrEqual(6);
    // Quem trabalha num terreno aponta para um que existe
    for (const v of out) {
      const at = v.at as { site?: string };
      if (at.site) expect(SITES.some((s) => s.name === at.site), at.site).toBe(true);
    }
  });
});
