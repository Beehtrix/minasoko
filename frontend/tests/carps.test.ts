import { beforeAll, describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { CARP_BONES, CARP_SKELETON, CARP_VARIANTS } from '../src/wildlife/carp-pose';
import { Carps, type Carp, type CarpWorld } from '../src/wildlife/carps';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, type WorldGround } from '../src/world/world-level';
import { glbExists, modelPath, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

// Modelo das carpas: confere o .glb se já foi gerado (tools/blender/build-carp.py)
describe('carp.glb', () => {
  const path = modelPath('carp');
  const glb = glbExists(path) ? readGlb(path) : null;

  it.skipIf(!glb)('traz as três pelagens, cada uma no orçamento de peixe (100 a 250 triângulos)', () => {
    for (const variant of CARP_VARIANTS) {
      expect(triangleCount(glb!, `carp-${variant}`), variant).toBeLessThanOrEqual(250);
      expect(triangleCount(glb!, `carp-${variant}`), variant).toBeGreaterThanOrEqual(100);
      expect(glb!.json.nodes.some((n: any) => n.name === `carp-${variant}-rig`), variant).toBe(true);
    }
    expect(glb!.bytes).toBeLessThan(100 * 1024);
  });

  it.skipIf(!glb)('usa um material só para as três, com as nadadeiras recortadas pelo alfa, e não traz animação', () => {
    expect(glb!.json.materials).toHaveLength(1);
    expect(glb!.json.materials[0].name).toBe('carp');
    expect(glb!.json.materials[0].alphaMode).toBe('MASK');
    expect(glb!.json.materials[0].doubleSided).toBe(true);
    expect(glb!.json.images).toHaveLength(1);
    expect(glb!.json.animations ?? []).toHaveLength(0);
  });

  it.skipIf(!glb)('cada pelagem tem os oito ossos, nas posições do .json, com descanso sem rotação', () => {
    expect(glb!.json.skins).toHaveLength(CARP_VARIANTS.length);
    for (const skin of glb!.json.skins) {
      const joints: any[] = skin.joints.map((j: number) => glb!.json.nodes[j]);
      expect(joints.map((n) => n.name).sort()).toEqual([...CARP_BONES].sort());
      for (const bone of CARP_SKELETON.bones) {
        const node = joints.find((n) => n.name === bone.name);
        expect(node.rotation ?? [0, 0, 0, 1], bone.name).toEqual([0, 0, 0, 1]);
        (node.translation ?? [0, 0, 0]).forEach((v: number, k: number) => expect(v, bone.name).toBeCloseTo(bone.position[k], 4));
      }
    }
  });

  it('as medidas do .json são as de uma carpa: reta, o meio do corpo na origem', () => {
    const { measures, bones, variants } = CARP_SKELETON;
    expect(bones.map((b) => b.name)).toEqual([...CARP_BONES]);
    expect(variants).toEqual(CARP_VARIANTS.map((v) => `carp-${v}`));
    expect(measures.length).toBeCloseTo(measures.snout - measures.tailTip, 3);
    expect(measures.length).toBeGreaterThan(0.4);
    expect(measures.length).toBeLessThan(0.8);
    expect(measures.snout).toBeGreaterThan(0);
    expect(measures.tailTip).toBeLessThan(0);
  });
});

describe('carpas do lago de Minasoko', () => {
  let ground: WorldGround;
  let world: CarpWorld;
  let carps: Carps;
  let time = 0;
  const lake = MINASOKO.waters.find((w) => w.name === MINASOKO.carps!.water)!;
  const make = (): Carps => new Carps(null, world);
  const bottom = (c: Carp): number => ground.terrain.heightAt(c.position.x, c.position.z);
  /** Avança as carpas; `each` roda a cada quadro. */
  const run = (seconds: number, watcher: THREE.Vector3 | null, each?: () => void): void => {
    for (let i = 0; i < seconds * 60; i++) {
      time += 1 / 60;
      carps.update(1 / 60, time, watcher);
      each?.();
    }
  };

  beforeAll(async () => {
    await PlayerSim.create({
      level: (physics) => {
        ground = buildWorldGround(physics);
        return { spawn: ground.spawn, sync: () => {} };
      },
    });
    world = { terrain: ground.terrain, level: lake.level, covers: lake.covers!, ...MINASOKO.carps! };
    carps = make();
  });

  it('são sempre as mesmas, nos mesmos lugares, e há as três pelagens (a selvagem em maioria)', () => {
    const again = make();
    expect(again.carps.map((c) => c.position.toArray())).toEqual(carps.carps.map((c) => c.position.toArray()));
    expect(carps.carps).toHaveLength(MINASOKO.carps!.count);
    const of = (v: string): number => carps.carps.filter((c) => c.variant === v).length;
    expect(of('kohaku')).toBeGreaterThanOrEqual(2);
    expect(of('yamabuki')).toBeGreaterThanOrEqual(2);
    expect(of('magoi')).toBeGreaterThan(of('kohaku') + of('yamabuki'));
    const scales = carps.carps.map((c) => c.scale);
    expect(Math.min(...scales)).toBeGreaterThanOrEqual(0.8);
    expect(Math.max(...scales)).toBeLessThanOrEqual(1.25);
  });

  it('em dois minutos, ficam no lago, entre o fundo e a superfície, sem salto nem estalo de pose', () => {
    const last = carps.carps.map((c) => ({ p: c.position.clone(), tail: c.rig.bones.tail_3.quaternion.clone(), h: c.heading }));
    let moved = 0;
    run(120, null, () => {
      carps.carps.forEach((c, i) => {
        expect(lake.covers!(c.position.x, c.position.z)).toBe(true);
        expect(c.position.y).toBeLessThan(lake.level - 0.12);
        expect(c.position.y).toBeGreaterThan(bottom(c) + 0.05);
        const step = c.position.distanceTo(last[i].p);
        expect(step).toBeLessThan(0.05);
        moved += step;
        expect(c.rig.bones.tail_3.quaternion.angleTo(last[i].tail)).toBeLessThan(0.2);
        expect(Math.abs(c.heading - last[i].h)).toBeLessThan(0.08);
        last[i].p.copy(c.position);
        last[i].tail.copy(c.rig.bones.tail_3.quaternion);
        last[i].h = c.heading;
      });
    });
    // nadam de verdade, e não se perdem do cardume
    expect(moved / carps.carps.length).toBeGreaterThan(5);
    for (const c of carps.carps) expect(Math.hypot(c.position.x - c.home.x, c.position.z - c.home.z)).toBeLessThan(14);
  });

  it('a Nagi chegando perto, a carpa dispara para longe; de longe, não liga', () => {
    const target = carps.carps[0];
    const other = carps.carps.reduce((far, c) => (c.position.distanceTo(target.position) > far.position.distanceTo(target.position) ? c : far));
    const nagi = new THREE.Vector3(target.position.x + 1.5, lake.level, target.position.z);
    const before = Math.hypot(target.position.x - nagi.x, target.position.z - nagi.z);
    let fastest = 0;
    run(1.5, nagi, () => {
      fastest = Math.max(fastest, target.speed);
      expect(target.position.y).toBeLessThan(lake.level - 0.12);
      expect(target.position.y).toBeGreaterThan(bottom(target) + 0.05);
    });
    expect(target.fleeing).toBeGreaterThan(0);
    expect(fastest).toBeGreaterThan(1);
    expect(Math.hypot(target.position.x - nagi.x, target.position.z - nagi.z)).toBeGreaterThan(before);
    expect(other.fleeing).toBe(0);
    // sem a Nagi, sossega
    run(8, null);
    expect(target.fleeing).toBe(0);
    expect(target.speed).toBeLessThan(0.6);
  });
});
