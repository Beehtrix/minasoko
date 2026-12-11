import { describe, expect, it } from 'vitest';
import { cameraConfig, playerConfig } from '../src/data/config';
import { LAND_KICK, cameraMotion, stepLandSpring } from '../src/player/camera-rig';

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
