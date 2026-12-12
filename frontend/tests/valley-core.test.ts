import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import { buildWorldGround, type WorldGround } from '../src/world/world-level';

/**
 * O miolo do vale de Minasoko, como era quando o mapa tinha 256 m de lado. O mapa cresceu em volta,
 * mas o que já existia fica onde estava: mesmo chão, mesmas árvores, mesmas pedras.
 *
 * O retrato fica em fixtures/valley-core.json. Para refazer (só quando o vale mudar de propósito):
 * apagar o arquivo e rodar este teste.
 */
const FIXTURE = fileURLToPath(new URL('./fixtures/valley-core.json', import.meta.url));
/** O miolo: longe das colinas da borda antiga, onde abrimos passagens. */
const CORE = { x: 100, north: -100, south: 128 };

interface Portrait {
  heights: [number, number, number][];
  trees: [string, number, number][];
  rocks: [string, number, number][];
}

const round = (v: number): number => Math.round(v * 1000) / 1000;
const inCore = (p: { x: number; z: number }): boolean => Math.abs(p.x) < CORE.x && p.z > CORE.north && p.z < CORE.south;

function portrait(ground: WorldGround): Portrait {
  const heights: [number, number, number][] = [];
  for (let z = CORE.north + 4; z < CORE.south; z += 8) {
    for (let x = -CORE.x + 4; x < CORE.x; x += 8) heights.push([x, z, round(ground.terrain.heightAt(x, z))]);
  }
  return {
    heights,
    trees: ground.trees.filter(inCore).map((t): [string, number, number] => [t.species, round(t.x), round(t.z)]).sort(),
    rocks: ground.rocks.filter(inCore).map((r): [string, number, number] => [r.kind, round(r.x), round(r.z)]).sort(),
  };
}

describe('miolo do vale', () => {
  let now: Portrait;
  let then: Portrait;

  beforeAll(async () => {
    now = portrait(buildWorldGround(await Physics.create()));
    if (!existsSync(FIXTURE)) writeFileSync(FIXTURE, JSON.stringify(now));
    then = JSON.parse(readFileSync(FIXTURE, 'utf8')) as Portrait;
  });

  it('o chão é o mesmo', () => {
    expect(now.heights).toEqual(then.heights);
  });

  it('as árvores são as mesmas', () => {
    expect(then.trees.length).toBeGreaterThan(200);
    expect(now.trees).toEqual(then.trees);
  });

  it('as pedras são as mesmas', () => {
    expect(then.rocks.length).toBeGreaterThan(200);
    expect(now.rocks).toEqual(then.rocks);
  });
});
