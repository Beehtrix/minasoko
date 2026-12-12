import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { Physics, RAPIER } from '../src/core/physics';
import { cameraConfig, playerConfig } from '../src/data/config';
import { CameraRig, LAND_KICK, cameraMotion, stepLandSpring } from '../src/player/camera-rig';

describe('câmera em movimento', () => {
  it('o campo de visão abre só acima do trote e chega ao máximo correndo', () => {
    expect(cameraMotion(0, 0, false).fov).toBe(0);
    expect(cameraMotion(playerConfig.jogSpeed, 0, false).fov).toBe(0);
    expect(cameraMotion(playerConfig.runSpeed, 0, false).fov).toBeCloseTo(cameraConfig.fovKick);
    const mid = cameraMotion((playerConfig.jogSpeed + playerConfig.runSpeed) / 2, 0, false).fov;
    expect(mid).toBeGreaterThan(0);
    expect(mid).toBeLessThan(cameraConfig.fovKick);
  });

  it('inclina para dentro da curva, com teto, e parada não inclina', () => {
    const left = cameraMotion(6, 2, false).roll;
    expect(left).toBeGreaterThan(0);
    expect(cameraMotion(6, -2, false).roll).toBeCloseTo(-left);
    expect(cameraMotion(0, 5, false).roll).toBe(0);
    expect(cameraMotion(8, 50, false).roll).toBeCloseTo(cameraConfig.rollMax * (Math.PI / 180));
  });

  it('com reduzir movimento, nada', () => {
    expect(cameraMotion(8, 3, true)).toEqual({ fov: 0, roll: 0 });
  });

  it('a mola do pouso desce, volta e assenta sem balançar muito', () => {
    let [dip, vel] = [0, -cameraConfig.landDip * LAND_KICK];
    let low = 0;
    let high = 0;
    for (let t = 0; t < 1.5; t += 1 / 60) {
      [dip, vel] = stepLandSpring(dip, vel, 1 / 60);
      low = Math.min(low, dip);
      high = Math.max(high, dip);
    }
    expect(low).toBeLessThan(-cameraConfig.landDip * 0.5);
    expect(low).toBeGreaterThan(-cameraConfig.landDip * 1.2);
    expect(high).toBeLessThan(cameraConfig.landDip * 0.15);
    expect(Math.abs(dip)).toBeLessThan(0.002);
  });
});

describe('câmera e o que tapa o corpo dela', () => {
  /** Câmera atrás dela (+z), quase na horizontal, com uma pedra de `rock` m de altura no meio do caminho. */
  async function frame(rock: number | null): Promise<THREE.Vector3> {
    const physics = await Physics.create();
    physics.addFixedBox(new THREE.Vector3(40, 1, 40), new THREE.Vector3(0, -0.5, 0));
    if (rock !== null) physics.addFixedBox(new THREE.Vector3(1.2, rock, 0.6), new THREE.Vector3(0, rock / 2, 2.5));
    const body = physics.world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
    physics.step(1 / 60);
    const rig = new CameraRig(new THREE.PerspectiveCamera(), physics, body);
    rig.yaw = 0;
    rig.pitch = 0;
    for (let i = 0; i < 120; i++) rig.update(new THREE.Vector3(0, 0, 0), 1 / 60);
    return rig.camera.position.clone();
  }

  it('uma pedra baixa que tapa as pernas faz a câmera subir por cima, sem chegar perto', async () => {
    const open = await frame(null);
    const blocked = await frame(1.2);
    expect(blocked.y).toBeGreaterThan(open.y + 0.3);
    // Continua longe (não foi a câmera que chegou perto para desviar)
    expect(Math.hypot(blocked.z, blocked.y - 1.5)).toBeGreaterThan(4.5);
    // E de lá o quadril aparece por cima da pedra: a linha passa acima dela em z = 2,2 a 2,8
    const at = (z: number) => 0.7 + (blocked.y - 0.7) * (z / blocked.z);
    expect(at(2.2)).toBeGreaterThan(1.2);
  });

  it('uma parede que tapa até o peito continua sendo resolvida chegando perto', async () => {
    const open = await frame(null);
    const wall = await frame(3);
    expect(wall.y).toBeCloseTo(open.y, 1);
    expect(wall.z).toBeLessThan(2.3);
  });
});
