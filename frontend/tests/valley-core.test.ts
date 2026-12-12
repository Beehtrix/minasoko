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
/** O miolo: o quadrado do mapa antigo, sem a faixa das colinas da borda. */
const CORE = { x: 100, north: -100, south: 128 };
/**
 * Onde o vale mudou de propósito quando o mapa cresceu: as três passagens abertas nas colinas (com
 * a trilha de cada uma) e a saída do pouso do norte, de onde o portão foi para o fim da estrada.
 */
const REWORKED = [
  { name: 'estrada do norte', minX: -32, maxX: 48, minZ: -100, maxZ: -52 },
  { name: 'passagem do leste', minX: 68, maxX: 100, minZ: 0, maxZ: 54 },
  { name: 'passagem do oeste', minX: -100, maxX: -76, minZ: -56, maxZ: -4 },
];

interface Portrait {
  heights: [number, number, number][];
  trees: [string, number, number][];
  rocks: [string, number, number][];
}

const round = (v: number): number => Math.round(v * 1000) / 1000;
const inCore = (p: { x: number; z: number }): boolean => Math.abs(p.x) < CORE.x && p.z > CORE.north && p.z < CORE.south;
const untouched = (x: number, z: number): boolean => !REWORKED.some((r) => x >= r.minX && x <= r.maxX && z >= r.minZ && z <= r.maxZ);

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
    const all = JSON.parse(readFileSync(FIXTURE, 'utf8')) as Portrait;
    const keep = (p: Portrait): Portrait => ({
      heights: p.heights.filter(([x, z]) => untouched(x, z)),
      trees: p.trees.filter(([, x, z]) => untouched(x, z)),
      rocks: p.rocks.filter(([, x, z]) => untouched(x, z)),
    });
    then = keep(all);
    now = keep(now);
  });

  it('o chão é o mesmo', () => {
    expect(then.heights.length).toBeGreaterThan(550);
    expect(now.heights.length).toBe(then.heights.length);
    now.heights.forEach(([x, z, h], i) => expect(h, `(${x}, ${z})`).toBeCloseTo(then.heights[i][2], 2));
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
