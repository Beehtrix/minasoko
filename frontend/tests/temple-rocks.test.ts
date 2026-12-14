import { beforeAll, describe, expect, it } from 'vitest';
import { trailAt as minasokoTrailAt } from '../src/world/ground-cover';
import { MapCell, buildMapData } from '../src/world/map-data';
import { TEMPLE } from '../src/world/maps/temple';
import { rockShape } from '../src/world/rocks';
import { buildWorldGround, waterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * As pedras e as trilhas do templo (world/maps/temple.ts, `trailAt`). Sem caminhos próprios, o templo
 * caía nas trilhas de ruído de Minasoko: o sorteio deixava rochedos no corredor do atalho do salão e
 * o chão e o mapa da tela ganhavam trilhas de terra (e bosques) por cima do piso de pedra.
 */
const def = TEMPLE;

/** Os corredores obrigatórios (eixo e meia largura), copiados de temple.ts: rampas e o atalho. */
const CORRIDORS: { name: string; a: [number, number]; b: [number, number]; half: number }[] = [
  { name: 'descida do átrio', a: [-10, 68.5], b: [-16.5, 59.5], half: 1.6 },
  { name: 'escada da sala do recipiente', a: [-22, 38.5], b: [-27.5, 38.5], half: 1.6 },
  { name: 'rampa do claustro', a: [13, 77], b: [19, 77], half: 2 },
  { name: 'rampa do salão', a: [35, -34.6], b: [35, -41.2], half: 2.4 },
  { name: 'atalho (saída do salão)', a: [48.5, -46.5], b: [56, -46.5], half: 1.5 },
  { name: 'atalho (corredor leste)', a: [55.5, -46.5], b: [55.5, 92], half: 1.8 },
  { name: 'atalho (até a laje)', a: [55.5, 94], b: [15, 94], half: 2.2 },
];

function segmentDistance(a: [number, number], b: [number, number], x: number, z: number): number {
  const [ax, az] = a;
  const [bx, bz] = b;
  const t = Math.min(1, Math.max(0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)));
  return Math.hypot(x - (ax + (bx - ax) * t), z - (az + (bz - az) * t));
}

let sim: PlayerSim;
let ground: WorldGround;

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics, def);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  sim.step(0.3);
});

describe('as pedras do templo', () => {
  it('nenhuma pedra que bloqueia encosta num corredor obrigatório (o atalho do salão incluído)', () => {
    const solid = ground.rocks.filter((r) => r.kind !== 'pebbles');
    expect(solid.length).toBeGreaterThan(0);
    for (const r of solid) {
      const reach = rockShape(r).radius * r.scale;
      for (const c of CORRIDORS) {
        expect(segmentDistance(c.a, c.b, r.x, r.z) - c.half, `${r.kind} em (${r.x.toFixed(1)}, ${r.z.toFixed(1)}) no ${c.name}`).toBeGreaterThan(reach);
      }
    }
  });

  it('no piso das salas e corredores só há pedrinhas: as que bloqueiam ficam em cima da rocha', () => {
    for (const r of ground.rocks) {
      if (r.kind === 'pebbles') continue;
      expect(ground.terrain.heightAt(r.x, r.z), `${r.kind} em (${r.x.toFixed(1)}, ${r.z.toFixed(1)})`).toBeGreaterThan(13);
    }
  });

  it('o atalho do salão se anda inteiro, do patamar até a laje sobre o átrio', () => {
    sim.player.waterDepthAt = (x, y, z) => waterDepth(def.waters, ground.waterMasks, ground.terrain, x, y, z);
    const route = [
      { x: 49, z: -46.5 },
      { x: 55.5, z: -46.5 },
      { x: 55.5, z: 93 },
      { x: 16, z: 94 },
    ];
    sim.placeAt(route[0].x, route[0].z, ground.terrain.heightAt(route[0].x, route[0].z));
    sim.input.sprint = true;
    for (const to of route.slice(1)) {
      for (let i = 0; i < 60 * 60; i++) {
        const dx = to.x - sim.feet.x;
        const dz = to.z - sim.feet.z;
        const d = Math.hypot(dx, dz);
        if (d < 0.5) break;
        sim.move(dx / d, -dz / d);
        sim.step(1 / 60);
      }
    }
    sim.move(0, 0);
    sim.input.sprint = false;
    expect(Math.hypot(sim.feet.x - 16, sim.feet.z - 94)).toBeLessThan(1);
    expect(sim.feet.y).toBeCloseTo(8.2, 0);
  });
});

describe('as trilhas do templo', () => {
  it('o templo tem caminhos próprios: as trilhas de ruído de Minasoko não riscam o piso', () => {
    expect(def.trailAt).toBeDefined();
    let noise = 0;
    for (let x = -120; x < 120; x += 2) {
      for (let z = -120; z < 120; z += 2) {
        if (ground.terrain.heightAt(x, z) > 13 || minasokoTrailAt(x, z) < 0.55) continue;
        noise++;
        // Onde Minasoko teria trilha, o templo só marca se for um dos corredores
        const near = CORRIDORS.some((c) => segmentDistance(c.a, c.b, x, z) < c.half + 1.2);
        if (!near) expect(def.trailAt!(x, z), `(${x}, ${z})`).toBeLessThan(0.2);
      }
    }
    expect(noise).toBeGreaterThan(0);
  });

  it('o mapa da tela: trilha só nos corredores, sem bosque (o templo não tem árvores)', () => {
    expect(def.trees?.density).toBe(0);
    const { terrain } = ground;
    // Como main.ts monta: o trailAt do mapa e, sem árvores, nenhum bosque
    const data = buildMapData(
      {
        size: terrain.size,
        center: terrain.center,
        heightAt: (x, z) => terrain.heightAt(x, z),
        waterAt: () => false,
        trailAt: def.trailAt,
        groveAt: undefined,
      },
      120,
    );
    const step = data.size / (data.res - 1);
    let trails = 0;
    for (let iz = 0; iz < data.res; iz++) {
      for (let ix = 0; ix < data.res; ix++) {
        const kind = data.cells[ix + iz * data.res];
        expect(kind).not.toBe(MapCell.grove);
        if (kind !== MapCell.trail) continue;
        trails++;
        const x = data.center.x - data.size / 2 + ix * step;
        const z = data.center.z - data.size / 2 + iz * step;
        // Corredor, passarela ou a laje do fim do atalho
        const onCorridor = CORRIDORS.some((c) => segmentDistance(c.a, c.b, x, z) < c.half + 1.2);
        const onWalkway = segmentDistance([-16.5, 59.5], [-17, 41], x, z) < 3 || segmentDistance([-17, 41], [-22, 38.5], x, z) < 3;
        const onLedge = x > 13 && x < 19 && z > 85 && z < 99;
        expect(onCorridor || onWalkway || onLedge, `trilha em (${x.toFixed(1)}, ${z.toFixed(1)})`).toBe(true);
      }
    }
    expect(trails).toBeGreaterThan(0);
  });
});
