import { beforeAll, describe, expect, it } from 'vitest';
import { abbotConfig } from '../src/data/config';
import { CheckpointTracker, checkpointConfig } from '../src/player/checkpoint';
import { siteLanterns, type Lantern } from '../src/world/lanterns';
import { HALL_WATER, LAKE_STUMPS, TEMPLE, TEMPLE_LEVELS as L } from '../src/world/maps/temple';
import { buildWorldGround, waterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * O ponto de retorno antes do Salão dos Sinos (world/maps/temple.ts, terreno `patamar do salão`):
 * quem atravessa o lago e desce a rampa ao salão tem que passar perto de uma lanterna de pedra, em
 * chão seco; senão, morrendo no Abade, volta ao átrio e refaz jangadas e lago.
 */
const def = TEMPLE;
let ground: WorldGround;
let landing: Lantern[];

beforeAll(async () => {
  await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics, def);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  landing = siteLanterns(
    def.sites.filter((s) => s.name === 'patamar do salão'),
    (s) => s.height ?? 0,
  ).filter((l) => l.kind === 'stone');
});

const floor = (x: number, z: number): number => ground.terrain.heightAt(x, z);
/** Os níveis das águas, com a do salão como pedido (as outras no começo). */
const levels = (salao: number): number[] => def.waters.map((w) => (w.control?.id === 'salao' ? salao : (w.control?.start ?? w.level)));
const depth = (x: number, z: number, salao: number): number =>
  waterDepth(def.waters, ground.waterMasks, ground.terrain, x, floor(x, z), z, 0, levels(salao));
const nearest = (x: number, z: number): number => Math.min(...landing.map((l) => Math.hypot(l.x - x, l.z - z)));

describe('o ponto de retorno antes do salão', () => {
  it('o caminho obrigatório (do último toco do lago à rampa) passa ao alcance de uma lanterna', () => {
    expect(landing.length).toBeGreaterThan(0);
    const last = LAKE_STUMPS[LAKE_STUMPS.length - 1];
    // A boca da rampa (z = −34,6, a rampa tem 2,4 m de meia largura em x = 35): toda descida ao
    // salão cruza essa linha, em qualquer ponto dela
    // (e a beira da margem logo antes, em z = −34, onde ela sai d'água direto para a rampa)
    for (let x = 32.6; x <= 37.4 + 1e-9; x += 0.2) {
      for (const z of [-34, -34.6]) expect(nearest(x, z), `boca da rampa em ${x.toFixed(1)}, ${z}`).toBeLessThan(checkpointConfig.touchReach);
    }
    // E os caminhos naturais: do último toco reto à rampa, ou à margem mais perto e dali à rampa
    const routes = [
      [last, { x: 35, z: -34.6 }],
      [{ x: last.x, z: -33.3 }, { x: 35, z: -34.6 }],
    ];
    for (const [a, b] of routes) {
      let best = Infinity;
      for (let t = 0; t <= 1; t += 0.02) best = Math.min(best, nearest(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t));
      expect(best).toBeLessThan(checkpointConfig.touchReach);
    }
  });

  it('as lanternas ficam no seco do patamar, em qualquer nível da água do salão, longe do Abade', () => {
    const hall = def.sites.find((s) => s.name === 'salão dos sinos')!;
    for (const l of landing) {
      // O pé no piso do patamar, e a base inteira (0,44 m de apótema) rente a ele: nem pendurada na
      // margem do lago, nem dentro da rampa (o chão é uma grade de 1 m: na beira da rampa, uns cm abaixo)
      expect(floor(l.x, l.z)).toBeCloseTo(L.landing, 1);
      for (let a = 0; a < Math.PI * 2; a += Math.PI / 6) {
        for (const r of [0.25, 0.45]) {
          const x = l.x + r * Math.cos(a);
          const z = l.z + r * Math.sin(a);
          expect(floor(x, z), `${x.toFixed(2)}, ${z.toFixed(2)}`).toBeGreaterThan(L.landing - 0.1);
          expect(floor(x, z), `${x.toFixed(2)}, ${z.toFixed(2)}`).toBeLessThan(L.landing + 0.05);
          for (const salao of [HALL_WATER.ankle, HALL_WATER.waist, HALL_WATER.deep]) expect(depth(x, z, salao)).toBeLessThanOrEqual(0);
        }
      }
      // Fora do alcance que acorda o Abade (e longe da arena)
      expect(Math.hypot(l.x - hall.x, l.z - hall.z)).toBeGreaterThan(abbotConfig.wake + 3);
    }
  });

  it('andando na água perto da lanterna (o último seco longe, num toco) não marca; ao pisar a margem, marca', () => {
    const t = new CheckpointTracker();
    const l = landing[0];
    const stump = LAKE_STUMPS[LAKE_STUMPS.length - 1];
    // Nos mizugumo, a 2 m da lanterna: o seco guardado ainda é o topo do toco
    expect(t.update('templo', landing, { x: l.x, z: l.z + 2 }, { x: stump.x, y: L.lake + 0.3, z: stump.z }, 0)).toBe(false);
    expect(t.current).toBeNull();
    // Pisou a margem: o seco é ali
    expect(t.update('templo', landing, { x: l.x, z: l.z + 1 }, { x: l.x, y: L.landing, z: l.z + 1 }, 0)).toBe(true);
    expect(t.current).toMatchObject({ x: l.x, z: l.z + 1, y: L.landing });
  });
});
