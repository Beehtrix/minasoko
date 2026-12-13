import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { Lobber, type LobLanding, type LobShot } from '../src/combat/lob';
import { CombatTargets, type CombatTarget } from '../src/combat/targets';
import { Physics, RAPIER } from '../src/core/physics';

const STEP = 1 / 60;

function fakeTarget(x: number, z: number): CombatTarget {
  return { position: { x, y: 0, z }, radius: 0.35, height: 1.7, lockable: true, alive: true, takeHit: () => true };
}

/** Chão plano (topo em y = 0), o corpo da Nagi em volta da mão, ela olhando para +z. */
async function setup(walls: { size: THREE.Vector3; at: THREE.Vector3 }[] = []) {
  const physics = await Physics.create();
  physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
  for (const w of walls) physics.addFixedBox(w.size, w.at);
  const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
  physics.step(STEP);
  const targets = new CombatTargets();
  const state = { lock: null as CombatTarget | null };
  const lob = new Lobber({
    physics,
    scene: new THREE.Scene(),
    targets,
    origin: () => ({ from: new THREE.Vector3(0, 1.35, 0), facing: 0 }),
    lockTarget: () => state.lock,
    ignore: () => nagi,
  });
  const landings: LobLanding[] = [];
  const shot = (over: Partial<LobShot> = {}): LobShot => ({ item: 'pebble', range: 15, ahead: 8, onLand: (l) => landings.push(l), ...over });
  const fly = (seconds: number) => {
    for (let t = 0; t < seconds; t += STEP) lob.fixedUpdate(STEP);
  };
  return { lob, targets, state, landings, shot, fly };
}

describe('arremesso em arco', () => {
  it('sem alvo, cai no chão à frente, perto de `ahead`, e avisa uma vez', async () => {
    const { lob, landings, shot, fly } = await setup();
    expect(lob.throw(shot())).toBe(true);
    fly(3);
    expect(landings).toHaveLength(1);
    const l = landings[0];
    expect(l.at.z).toBeGreaterThan(7.3);
    expect(l.at.z).toBeLessThan(8.7);
    expect(Math.abs(l.at.x)).toBeLessThan(0.2);
    expect(l.at.y).toBeCloseTo(0, 1);
    expect(l.normal!.y).toBeGreaterThan(0.9);
    expect(l.dirZ).toBeGreaterThan(0.99);
    expect(lob.flying).toBe(0);
  });

  it('vai nos pés do alvo travado, e não passa do alcance', async () => {
    const { lob, state, landings, shot, fly } = await setup();
    state.lock = fakeTarget(4, 6);
    lob.throw(shot({ aimAt: 'feet' }));
    fly(3);
    expect(Math.hypot(landings[0].at.x - 4, landings[0].at.z - 6)).toBeLessThan(0.6);
    state.lock = fakeTarget(0, 30);
    fly(1);
    lob.throw(shot({ range: 10 }));
    fly(3);
    expect(landings[1].at.z).toBeLessThan(10.6);
  });

  it('bate no alvo no caminho só com hitsTargets', async () => {
    const { lob, targets, landings, shot, fly } = await setup();
    const t = fakeTarget(0, 4);
    targets.add(t);
    lob.throw(shot({ ahead: 8 }));
    fly(3);
    // Sem hitsTargets passa por cima/através e cai no chão
    expect(landings[0].target).toBeNull();
    fly(1);
    lob.throw(shot({ ahead: 8, hitsTargets: true, aimAt: 'chest' }));
    fly(3);
    expect(landings[1].target).toBe(t);
  });

  it('para na parede, e espera antes do próximo', async () => {
    const { lob, landings, shot, fly } = await setup([{ size: new THREE.Vector3(6, 4, 0.4), at: new THREE.Vector3(0, 2, 4) }]);
    expect(lob.throw(shot())).toBe(true);
    expect(lob.throw(shot())).toBe(false);
    fly(3);
    expect(landings).toHaveLength(1);
    expect(landings[0].at.z).toBeLessThan(4);
    expect(landings[0].normal!.z).toBeLessThan(-0.9);
  });
});
