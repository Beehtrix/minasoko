import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import type { BuildingModel } from '../src/world/buildings';
import { Floaters, type FloaterWorld } from '../src/world/floaters';

/** Um barril de mentira: caixa de 0,8 × 0,56 × 0,54 com a origem na linha d'água (calado 0,26). */
function model(): BuildingModel {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.56, 0.54).translate(0, 0.02, 0));
  mesh.name = 'flotsam-barrel';
  return {
    name: 'flotsam',
    pieces: new Map([['flotsam-barrel', { name: 'flotsam-barrel', visual: mesh, collision: null, box: new THREE.Box3().setFromObject(mesh) }]]),
  };
}

describe('o que boia', () => {
  let physics: Physics;
  beforeAll(async () => {
    physics = await Physics.create();
  });

  /** Lodo plano em −0,5, mais alto (seco) a leste de x = 6; a água no nível `level`, com onda pequena. */
  const world = (level: { v: number }): FloaterWorld => ({
    heightAt: (x) => (x > 6 ? 1 : -0.5),
    surfaceAt: (x, z, time) => {
      const ground = x > 6 ? 1 : -0.5;
      const s = level.v + 0.05 * Math.sin(x * 0.7 + time) * Math.cos(z * 0.5);
      return s > ground ? s : null;
    },
  });

  const run = (f: Floaters, seconds: number, from = 0): number => {
    let t = from;
    for (let i = 0; i < seconds * 60; i++) {
      t += 1 / 60;
      f.fixedUpdate(1 / 60, t);
      physics.step(1 / 60);
      f.sync();
    }
    return t;
  };

  it('boia na água alta, com a origem na linha d’água, e assenta no lodo quando ela baixa', () => {
    const level = { v: 0.8 };
    const f = new Floaters(model(), [{ piece: 'flotsam-barrel', x: 0, z: 0, leash: 3 }], physics, world(level));
    expect(f.count).toBe(1);
    let t = run(f, 6);
    expect(f.positions()[0].y).toBeGreaterThan(0.7);
    expect(f.positions()[0].y).toBeLessThan(0.9);
    // A maré desce devagar: ele desce junto e para no fundo (quilha no lodo: −0,5 + 0,26)
    for (let k = 0; k < 40; k++) {
      level.v -= 0.04;
      t = run(f, 0.5, t);
    }
    expect(f.positions()[0].y).toBeCloseTo(-0.5 + 0.26, 1);
    // Sobe de novo com a água
    level.v = 0.6;
    run(f, 6, t);
    expect(f.positions()[0].y).toBeGreaterThan(0.5);
    f.dispose();
  });

  it('deriva devagar, sem passar da coleira nem encalhar no seco', () => {
    const level = { v: 0.8 };
    const f = new Floaters(model(), [{ piece: 'flotsam-barrel', x: 3, z: 0, leash: 4 }], physics, world(level));
    let far = 0;
    let t = 0;
    for (let k = 0; k < 120; k++) {
      t = run(f, 1, t);
      const p = f.positions()[0];
      far = Math.max(far, Math.hypot(p.x - 3, p.z));
      expect(p.x).toBeLessThan(6);
    }
    expect(far).toBeGreaterThan(0.3); // mexeu
    expect(far).toBeLessThan(4.5);
    f.dispose();
  });

  it('sem o modelo, nada boia (e o mapa entra igual)', () => {
    const f = new Floaters(null, [{ piece: 'flotsam-barrel', x: 0, z: 0 }], physics, world({ v: 0 }));
    expect(f.count).toBe(0);
    f.dispose();
  });
});
