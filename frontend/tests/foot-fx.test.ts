import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { FootFx, footFxConfig, type FootContext } from '../src/render/foot-fx';
import type { PlayerSoundEvent } from '../src/player/player-sound-events';

const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 100);
const dry: FootContext = { feet: { x: 0, y: 0, z: 0 }, facing: 0, vx: 0, vz: 0, water: 0 };
const wet: FootContext = { ...dry, water: 0.4 };
const ev = (name: PlayerSoundEvent['name'], strength = 0.6, variant = 0): PlayerSoundEvent => ({ name, strength, variant });

/** Avança `seconds` em quadros de 1/60. */
function run(fx: FootFx, seconds: number, step?: () => void): void {
  for (let t = 0; t < seconds; t += 1 / 60) {
    step?.();
    fx.update(1 / 60, camera, 720);
  }
}

describe('toques de impacto', () => {
  it('pouso no seco levanta poeira, mais com o pouso mais forte, e ela some', () => {
    const fx = new FootFx();
    fx.play(ev('land', 0.2), dry);
    const soft = fx.alive;
    fx.clear();
    fx.play(ev('land', 1), dry);
    expect(fx.alive).toBeGreaterThan(soft);
    expect(fx.ringsAlive).toBe(0);
    run(fx, 1.5);
    expect(fx.alive).toBe(0);
  });

  it('na água, passo e pouso respingam e abrem anel; as gotas voltam à água', () => {
    const fx = new FootFx();
    fx.play(ev('stepWater', 0.5), wet);
    expect(fx.alive).toBeGreaterThan(0);
    expect(fx.ringsAlive).toBe(1);
    fx.play(ev('land', 0.8), wet);
    expect(fx.ringsAlive).toBe(2);
    run(fx, 1.5);
    expect(fx.alive).toBe(0);
    expect(fx.ringsAlive).toBe(0);
  });

  it('passo comum não faz nada; correndo forte, um pouco de poeira', () => {
    const fx = new FootFx();
    fx.play(ev('step', 0.5), dry);
    expect(fx.alive).toBe(0);
    fx.play(ev('step', 0.9), dry);
    expect(fx.alive).toBeGreaterThan(0);
  });

  it('derrapando, rastro contínuo; no raso, ondinhas no ritmo (mais depressa andando)', () => {
    const fx = new FootFx();
    run(fx, 0.5, () => fx.step(1 / 60, { ...dry, vx: 6 }, 1));
    expect(fx.alive).toBeGreaterThan(footFxConfig.trailRate * 0.5 * 0.8);
    fx.clear();
    let rings = 0;
    const count = (ctx: FootContext) => {
      const before = fx.ringsAlive;
      fx.step(1 / 60, ctx, 0);
      if (fx.ringsAlive > before) rings++;
    };
    run(fx, 2.2, () => count(wet));
    const still = rings;
    rings = 0;
    run(fx, 2.2, () => count({ ...wet, vx: 1 }));
    expect(still).toBeGreaterThanOrEqual(3);
    expect(rings).toBeGreaterThan(still);
  });

  it('o pool não cresce: muitos eventos reaproveitam as mesmas partículas', () => {
    const fx = new FootFx();
    for (let i = 0; i < 200; i++) fx.play(ev('land', 1), dry);
    expect(fx.alive).toBeLessThanOrEqual(footFxConfig.particles);
    for (let i = 0; i < 50; i++) fx.play(ev('splash', 1), wet);
    expect(fx.ringsAlive).toBeLessThanOrEqual(footFxConfig.rings);
  });

  it('qualidade baixa solta menos', () => {
    const full = new FootFx();
    full.play(ev('land', 1), dry);
    const half = new FootFx();
    half.amount = 0.5;
    half.play(ev('land', 1), dry);
    expect(half.alive).toBeLessThan(full.alive * 0.7);
  });
});
