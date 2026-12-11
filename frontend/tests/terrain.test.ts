import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { RAPIER } from '../src/core/physics';
import { playerConfig } from '../src/data/config';
import { DeepWaterGuard } from '../src/player/deep-water-guard';
import { RetroWater } from '../src/render/retro-water';
import { LAKE, SEA_LEVEL, WORLD_SIZE } from '../src/world/terrain-shape';
import { buildWorldGround, worldWaterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * Recorte de mundo (world/world-level.ts) com a física real: montanhas ao norte, lago a noroeste,
 * praia e mar ao sul. Câmera da simulação em yaw 0: move(0, 1) anda para o norte (-Z).
 */
let sim: PlayerSim;
let ground: WorldGround;

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  sim.step(0.3);
});

function place(x: number, z: number): void {
  sim.placeAt(x, z, ground.terrain.heightAt(x, z));
}

function count(mask: Uint8Array): number {
  return mask.reduce((n, v) => n + v, 0);
}

function touchesBorder(mask: Uint8Array): boolean {
  const { side, cells } = ground.terrain;
  return mask.some((v, i) => v === 1 && (i % side === 0 || i % side === cells || i < side || i >= side * cells));
}

describe('terreno', () => {
  it('a colisão bate com a grade, inclusive no meio das células', () => {
    let worst = 0;
    for (let i = 0; i < 400; i++) {
      const x = -120 + ((i * 37.31) % 240);
      const z = -120 + ((i * 91.77) % 240);
      const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: 200, z }, { x: 0, y: -1, z: 0 }), 400, true, undefined, undefined, sim.player.collider);
      worst = Math.max(worst, Math.abs(200 - hit!.timeOfImpact - ground.terrain.heightAt(x, z)));
    }
    expect(worst).toBeLessThan(0.01);
  });

  it('a Nagi nasce em chão seco e quase plano', () => {
    const { spawn, terrain } = ground;
    expect(worldWaterDepth(terrain, spawn.x, spawn.y, spawn.z)).toBeLessThanOrEqual(0);
    expect(terrain.slopeAt(spawn.x, spawn.z)).toBeLessThan(12);
    expect(sim.player.grounded).toBe(true);
  });

  it('correndo, os pés acompanham o relevo', () => {
    place(ground.spawn.x, ground.spawn.z);
    const startZ = sim.feet.z;
    sim.move(0, 1);
    sim.input.sprint = true;
    let worstGap = 0;
    sim.onStep = () => {
      const f = sim.feet;
      if (sim.player.grounded) worstGap = Math.max(worstGap, Math.abs(f.y - ground.terrain.heightAt(f.x, f.z)));
    };
    sim.step(4);
    sim.onStep = null;
    expect(startZ - sim.feet.z).toBeGreaterThan(20);
    expect(worstGap).toBeLessThan(0.12);
  });

  it('os paredões das bordas seguram a Nagi dentro do mapa', () => {
    const half = WORLD_SIZE / 2;
    for (const [x, z, mx, my] of [
      [-80, 30, -1, 0], // oeste
      [80, 30, 1, 0], // leste
      [0, -70, 0, 1], // norte
    ]) {
      place(x, z);
      sim.move(mx, my);
      sim.input.sprint = true;
      sim.step(25);
      const f = sim.feet;
      expect(Math.max(Math.abs(f.x), Math.abs(f.z))).toBeLessThan(half - 4);
    }
  });
});

describe('água', () => {
  it('o lago é uma bacia fechada acima do mar; o mar chega até a borda sul', () => {
    const area = count(ground.lakeMask) * ground.terrain.step ** 2;
    expect(area).toBeGreaterThan(1200);
    expect(area).toBeLessThan(4500);
    expect(touchesBorder(ground.lakeMask)).toBe(false);
    expect(LAKE.level).toBeGreaterThan(SEA_LEVEL + 3);
    expect(touchesBorder(ground.seaMask)).toBe(true);
    expect(ground.lakeMask.some((v, i) => v === 1 && ground.seaMask[i] === 1)).toBe(false);
  });

  it('a praia desce devagar até o mar', () => {
    const { terrain } = ground;
    // Segue para o sul a partir do spawn até molhar os pés e mede a inclinação ali
    let z = ground.spawn.z;
    while (terrain.heightAt(ground.spawn.x, z) > SEA_LEVEL && z < WORLD_SIZE / 2) z += 0.5;
    expect(z).toBeLessThan(WORLD_SIZE / 2 - 20);
    expect(terrain.slopeAt(ground.spawn.x, z)).toBeLessThan(12);
  });

  it('entrando no mar, a Nagi anda no raso e volta para a margem quando fica fundo', () => {
    const { terrain } = ground;
    place(ground.spawn.x, 50);
    const guard = new DeepWaterGuard(
      { spawn: ground.spawn, waterDepthAt: (x, y, z) => worldWaterDepth(terrain, x, y, z) },
      sim.player,
    );
    let deepest = 0;
    let rescues = 0;
    let rescuedTo: THREE.Vector3 | null = null;
    sim.move(0, -1);
    sim.onStep = () => {
      const before = sim.feet;
      deepest = Math.max(deepest, worldWaterDepth(terrain, before.x, before.y, before.z));
      if (guard.fixedUpdate()) {
        rescues++;
        rescuedTo ??= sim.feet;
      }
    };
    sim.step(12);
    sim.onStep = null;
    expect(deepest).toBeGreaterThan(0.6); // chegou a andar dentro d'água
    expect(deepest).toBeLessThan(playerConfig.wadeDepth + 0.25);
    expect(rescues).toBeGreaterThan(0);
    const spot = rescuedTo!;
    expect(worldWaterDepth(terrain, spot.x, spot.y, spot.z)).toBeLessThan(0.3);
  });

  it('a onda calculada no jogo fica dentro da altura configurada e some na borda do mapa', () => {
    const sea = new RetroWater(ground.terrain, {
      level: SEA_LEVEL,
      mask: ground.seaMask,
      shallow: '#000',
      deep: '#000',
      sky: '#000',
      waveHeight: 0.14,
      horizon: 900,
    });
    let min = Infinity;
    let max = -Infinity;
    for (let i = 0; i < 500; i++) {
      const h = sea.heightAt(-100 + ((i * 13.7) % 200), 70 + ((i * 3.1) % 30), i * 0.37);
      min = Math.min(min, h);
      max = Math.max(max, h);
    }
    expect(max).toBeLessThanOrEqual(SEA_LEVEL + 0.14);
    expect(min).toBeGreaterThanOrEqual(SEA_LEVEL - 0.14);
    expect(max - min).toBeGreaterThan(0.08); // tem onda de verdade
    expect(sea.heightAt(0, WORLD_SIZE / 2, 5)).toBe(SEA_LEVEL);

    // Cada vértice da água sabe a profundidade: nível menos a altura do terreno ali
    const pos = sea.mesh.geometry.getAttribute('position');
    const depth = sea.mesh.geometry.getAttribute('aDepth');
    for (let i = 0; i < 200; i++) {
      expect(depth.getX(i)).toBeCloseTo(SEA_LEVEL - ground.terrain.heightAt(pos.getX(i), pos.getZ(i)), 3);
    }
  });
});
