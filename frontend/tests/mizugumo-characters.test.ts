import * as THREE from 'three';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { RAPIER, type Physics } from '../src/core/physics';
import { PHYSICS_STEP } from '../src/data/config';
import { WaterStride, mizugumoConfig } from '../src/player/mizugumo';
import { sightIgnored } from '../src/world/stealth';
import { PlayerSim } from './support/player-sim';

/**
 * A sonda do fundo dos mizugumo não pega corpos de personagem: a cápsula sólida de um inimigo (um
 * funayūrei afundado no lago, o Abade) embaixo dos pés não é o fundo. Um sólido qualquer (uma
 * jangada, um destroço) continua sendo.
 *
 * Lago ao longo de +X: margem seca até x = 0 (chão em 0,2), água funda (fundo em −3) daí em diante,
 * superfície em y = 0. Em x = 6, a cápsula de um inimigo com o topo a 0,15 m da superfície; em
 * x = 12, um bloco comum na mesma altura.
 */
const LAND_TOP = 0.2;
const DEEP = -3;
const TOP = -0.15;
const ENEMY_X = 6;
const BLOCK_X = 12;
const waterDepthAt = (x: number, y: number): number => (x > 0 ? 0 - y : 0);

function block(physics: Physics, x0: number, x1: number, top: number): void {
  physics.world.createCollider(RAPIER.ColliderDesc.cuboid((x1 - x0) / 2, 2, 30).setTranslation((x0 + x1) / 2, top - 2, 0));
}

let sim: PlayerSim;
let stride: WaterStride;
let enemyHandle = -1;

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      block(physics, -30, 0, LAND_TOP);
      block(physics, 0, 80, DEEP);
      // A cápsula de um inimigo, como em enemies/enemy-combat.ts: colisor sólido sem corpo, em `sightIgnored`
      const half = 0.5;
      const radius = 0.4;
      const enemy = physics.world.createCollider(RAPIER.ColliderDesc.capsule(half, radius).setTranslation(ENEMY_X, TOP - radius - half, 0));
      enemyHandle = enemy.handle;
      sightIgnored.add(enemy.handle);
      // Um sólido qualquer (jangada, destroço) na mesma altura
      physics.world.createCollider(RAPIER.ColliderDesc.cuboid(0.6, 0.5, 0.6).setTranslation(BLOCK_X, TOP - 0.5, 0));
      return { spawn: new THREE.Vector3(-3, LAND_TOP, 0), sync: () => {} };
    },
  });
  sim.player.waterDepthAt = (x, y) => waterDepthAt(x, y);
  stride = new WaterStride(sim.physics, sim.player, (x, y) => waterDepthAt(x, y), () => true);
  sim.onStep = () => stride.fixedUpdate(PHYSICS_STEP);
  mizugumoConfig.endless = true;
  sim.placeAt(-3, 0, LAND_TOP);
});

afterAll(() => {
  sightIgnored.delete(enemyHandle);
  mizugumoConfig.endless = false;
});

describe('a sonda dos mizugumo e os corpos de personagem', () => {
  it('a cápsula de um inimigo embaixo dela não é o fundo; um sólido comum é', () => {
    // Da margem: sobre o inimigo a água segue funda (3 m) e segura; sobre o bloco, 0,15 m é raso demais
    expect(stride.floorAt(ENEMY_X, 0)).toBeCloseTo(-mizugumoConfig.sinkIn, 5);
    expect(stride.floorAt(BLOCK_X, 0)).toBeNull();
  });

  it('andando por cima de um inimigo afundado, a água segue funda (o fôlego segue gastando)', () => {
    sim.placeAt(-3, 0, LAND_TOP);
    stride.reset();
    const over: { deep: boolean; onWater: boolean; y: number }[] = [];
    sim.onStep = () => {
      stride.fixedUpdate(PHYSICS_STEP);
      const f = sim.player.feet;
      if (Math.abs(f.x - ENEMY_X) < 0.3) over.push({ deep: stride.deep, onWater: sim.player.onWater, y: f.y });
    };
    sim.move(1, 0);
    sim.step(3);
    sim.move(0, 0);
    sim.onStep = () => stride.fixedUpdate(PHYSICS_STEP);
    expect(over.length).toBeGreaterThan(0);
    expect(over.every((s) => s.deep && s.onWater)).toBe(true);
    for (const s of over) expect(Math.abs(s.y + mizugumoConfig.sinkIn)).toBeLessThan(0.05);
  });
});
