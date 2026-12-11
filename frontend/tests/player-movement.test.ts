import { beforeAll, describe, expect, it } from 'vitest';
import { PlayerSim } from './support/player-sim';

/**
 * Movimento da Nagi com a física real, na fase de teste (world/test-level.ts):
 * muros de escalada em x = -18, muro comprido em x = -25, túnel baixo em z = 10..16.
 */
let sim: PlayerSim;

beforeAll(async () => {
  sim = await PlayerSim.create();
});

/** Anda até o muro (vindo de +X) e pula contra ele. */
function jumpAtWall(x: number, z: number): void {
  sim.placeAt(x, z);
  sim.move(-1, 0);
  sim.step(0.25);
  sim.press('jump');
  sim.step(1.2);
}

describe('pulo', () => {
  it('alcança cerca de 1,4 m', () => {
    sim.placeAt(-5, 4);
    sim.press('jump');
    let maxY = 0;
    for (let i = 0; i < 60; i++) {
      sim.step(1 / 60);
      maxY = Math.max(maxY, sim.feet.y);
    }
    expect(maxY).toBeCloseTo(1.4, 0);
    expect(maxY).toBeGreaterThan(1.25);
  });
});

describe('bordas', () => {
  it.each([
    [2.4, -4.5],
    [3.0, 0],
  ])('pendura e sobe no muro de %s m', (height, z) => {
    jumpAtWall(-15.5, z);
    expect(sim.player.state).toBe('hang');

    sim.press('jump');
    sim.step(0.8);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeCloseTo(height, 1);
  });

  it('não alcança o muro de 3,6 m', () => {
    jumpAtWall(-15.5, 4.5);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('anda de lado pendurada e solta com C', () => {
    jumpAtWall(-22, 0);
    expect(sim.player.state).toBe('hang');
    const z0 = sim.feet.z;

    sim.move(0, 1);
    sim.step(1);
    expect(sim.player.state).toBe('hang');
    expect(sim.feet.z).toBeLessThan(z0 - 0.8);

    sim.move(0, 0);
    sim.press('crouch');
    sim.step(1);
    expect(sim.player.state).toBe('move');
    expect(sim.player.grounded).toBe(true);
    expect(sim.feet.y).toBeLessThan(0.1);
  });
});

describe('agachar', () => {
  it('em pé é barrada pelo túnel baixo; agachada atravessa', () => {
    sim.placeAt(-18, 7);
    sim.move(0, -1);
    sim.step(2);
    expect(sim.feet.z).toBeLessThan(9.8);

    sim.press('crouch');
    sim.step(3.5);
    expect(sim.player.crouching).toBe(true);
    expect(sim.player.state).toBe('move'); // não se pendura no teto do túnel
    expect(sim.feet.z).toBeGreaterThan(16.2);
  });

  it('não levanta sem espaço acima e levanta fora do túnel', () => {
    sim.placeAt(-18, 13);
    sim.press('crouch');
    sim.step(0.2);
    expect(sim.player.crouching).toBe(true);

    sim.press('crouch');
    sim.step(0.2);
    expect(sim.player.crouching).toBe(true);

    sim.move(0, -1);
    sim.step(3);
    sim.move(0, 0);
    sim.press('crouch');
    sim.step(0.2);
    expect(sim.player.crouching).toBe(false);
  });
});
