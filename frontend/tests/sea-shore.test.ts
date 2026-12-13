import { beforeAll, describe, expect, it } from 'vitest';
import { SEA_ALONG, seaSwell } from '../src/core/ambience';
import { Physics } from '../src/core/physics';
import { tideConfig } from '../src/data/config';
import { MINASOKO } from '../src/world/maps/minasoko';
import { nearestSpot, shoreAtTide, shoreSpots, shoreline, tideShorelines } from '../src/world/soundscape';
import { siteTideBells } from '../src/world/tide-bells';
import { SANDBAR } from '../src/world/tide-flats';
import { buildWorldGround, type WorldGround } from '../src/world/world-level';

/**
 * O som do mar (core/ambience.ts, world/soundscape.ts): vem de vários pontos ao longo da beira, e a
 * beira acompanha a linha d'água da maré.
 */
let ground: WorldGround;
let shores: ReturnType<typeof tideShorelines>;

beforeAll(async () => {
  ground = buildWorldGround(await Physics.create(), MINASOKO);
  const i = MINASOKO.waters.findIndex((w) => w.tidal);
  shores = tideShorelines(ground.terrain, ground.waterMasks[i], MINASOKO.waters[i].level, tideConfig.low, tideConfig.high);
});

describe('a beira do mar acompanha a maré', () => {
  it('em 11 níveis, da baixa à alta, a menos de 0,2 m um do outro', () => {
    expect(shores).toHaveLength(11);
    expect(shores[0].level).toBeCloseTo(tideConfig.low, 6);
    expect(shores[10].level).toBeCloseTo(tideConfig.high, 6);
    for (let i = 1; i < shores.length; i++) expect(shores[i].level - shores[i - 1].level).toBeLessThan(0.2);
    for (const s of shores) expect(s.points.length).toBeGreaterThan(40);
    expect(shoreAtTide(shores, 0.02)!.level).toBeCloseTo(tideConfig.low + ((tideConfig.high - tideConfig.low) * 6) / 10, 6);
    expect(shoreAtTide([], 0)).toBeNull();
  });

  it('do alto do sino, a água fica perto na alta e longe na baixa (o Alagado esvazia)', () => {
    const bell = siteTideBells(MINASOKO.sites, MINASOKO.siteHeight)[0];
    const at = (level: number): number => nearestSpot(shoreAtTide(shores, level)!.points, bell.stand.x, bell.stand.z)!.d;
    expect(at(tideConfig.low)).toBeGreaterThan(at(tideConfig.high) + 3);
  });

  it('no Alagado, a beira não pula de uma vez quando a maré troca de nível', () => {
    // Pontos no seco da beira oeste do Alagado, olhando a água ir e vir
    const [sx, sz] = SANDBAR.points[0];
    for (const [x, z] of [[sx - 4, sz], [sx - 4, sz - 15], [sx - 4, sz + 15]]) {
      let last: number | null = null;
      for (const s of shores) {
        const d = nearestSpot(s.points, x, z)!.d;
        if (last !== null) expect(Math.abs(d - last), `(${x}, ${z}) no nível ${s.level.toFixed(2)}`).toBeLessThan(8);
        last = d;
      }
    }
  });
});

describe('os pontos da beira', () => {
  it('duas beiras retas na mesma grade: as duas ficam com pontos de ponta a ponta', () => {
    // Uma grade de 31 × 31 vértices a cada 2 m, com água a oeste (x < 10) e a leste (x > 20)
    const cells = 30;
    const side = cells + 1;
    const terrain = { cells, coordX: (ix: number) => ix * 2, coordZ: (iz: number) => iz * 2 } as unknown as Parameters<typeof shoreline>[0];
    const mask = new Uint8Array(side * side).map((_, i) => (i % side < 10 || i % side > 20 ? 1 : 0));
    const points = shoreline(terrain, mask);
    for (const x of [18, 42]) {
      const zs = points.filter((p) => p.x === x).map((p) => p.z);
      expect(zs.length, `beira em x = ${x}`).toBeGreaterThanOrEqual(side / 2 - 1);
      for (let i = 1; i < zs.length; i++) expect(zs[i] - zs[i - 1]).toBeLessThanOrEqual(4);
    }
  });
});

describe('o mar ao longo da beira', () => {
  const beach = Array.from({ length: 60 }, (_, i) => ({ x: i * 2 - 60, z: 10 }));

  it('numa praia reta: o ponto em frente e um de cada lado, afastados', () => {
    const spots = shoreSpots(beach, 0, 0);
    expect(spots).toHaveLength(3);
    expect(spots[0].x).toBeCloseTo(0, 6);
    expect(spots[0].d).toBeCloseTo(10, 6);
    for (let i = 0; i < spots.length; i++) {
      for (let j = i + 1; j < spots.length; j++) expect(Math.hypot(spots[i].x - spots[j].x, spots[i].z - spots[j].z)).toBeGreaterThanOrEqual(16);
    }
    // Um para cada lado, do mais perto para o mais longe
    expect(Math.sign(spots[1].x) * Math.sign(spots[2].x)).toBe(-1);
    expect(spots[1].d).toBeLessThanOrEqual(spots[2].d);
  });

  it('longe do mar, nenhum; numa ponta da praia, os que couberem', () => {
    expect(shoreSpots(beach, 0, 200)).toEqual([]);
    expect(shoreSpots([], 0, 0)).toEqual([]);
    expect(shoreSpots(beach.slice(0, 8), -60, 0)).toHaveLength(1);
  });

  it('em Minasoko, do alto do sino na alta, a onda vem de três lugares do Alagado', () => {
    const bell = siteTideBells(MINASOKO.sites, MINASOKO.siteHeight)[0];
    expect(shoreSpots(shoreAtTide(shores, tideConfig.high)!.points, bell.stand.x, bell.stand.z)).toHaveLength(1 + SEA_ALONG.voices);
  });

  it('a onda dos lados vem atrasada: a quebra corre pela praia', () => {
    const peak = (voice: number): number => {
      let best = 0;
      let at = 0;
      for (let t = 0; t < 7; t += 0.01) {
        const v = seaSwell(t, voice, 0);
        if (v > best) [best, at] = [v, t];
      }
      return at;
    };
    expect(peak(1) - peak(0)).toBeCloseTo(SEA_ALONG.lag * 7, 1);
    expect(peak(2) - peak(1)).toBeCloseTo(SEA_ALONG.lag * 7, 1);
    for (let t = 0; t < 7; t += 0.3) {
      expect(seaSwell(t, 0, 0)).toBeGreaterThanOrEqual(0);
      expect(seaSwell(t, 0, 0)).toBeLessThanOrEqual(1);
    }
  });
});
