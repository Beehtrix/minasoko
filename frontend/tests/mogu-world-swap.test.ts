import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import type { Mogu, MoguWorld } from '../src/companion/mogu';
import { Ride } from '../src/companion/ride';
import type { PlayerController } from '../src/player/player-controller';

/**
 * Troca de mapa e a água `noRide` (o templo): `setWorld` troca o mundo inteiro, então quem chama
 * tem de mandar o `noRide` de novo. Antes, o main.ts o esquecia na troca e o Mogu resgatava em
 * toda água do templo.
 */
describe('mundo do Mogu na troca de mapa', () => {
  // Um lago parado (noRide) em x < 0; o resto é água comum
  const noRide = (x: number): boolean => x < 0;
  const world: MoguWorld = { waterDepth: () => 3, noRide: (x) => noRide(x) };
  const moguAt = new THREE.Vector3(0, 0, 0);
  const mogu = { feet: moguAt, dish: 1 } as unknown as Mogu;
  const player = { feet: new THREE.Vector3() } as unknown as PlayerController;

  it('a montaria segue recusando a água noRide depois de setWorld', () => {
    const ride = new Ride(player, mogu, { waterDepth: () => 0 });
    ride.setWorld(world);
    moguAt.set(-3, 0, 0);
    expect(ride.canRescue(new THREE.Vector3(-2, 0, 0))).toBe(false);
    moguAt.set(3, 0, 0);
    expect(ride.canRescue(new THREE.Vector3(2, 0, 0))).toBe(true);
  });

  it('o main.ts monta o mundo num só lugar, com o noRide, na abertura e na troca', () => {
    const src = readFileSync(new URL('../src/main.ts', import.meta.url), 'utf8');
    const helper = src.match(/const moguWorld = \(\): MoguWorld => \(\{([\s\S]*?)\}\);/);
    expect(helper, 'helper moguWorld').not.toBeNull();
    expect(helper![1]).toMatch(/noRide: moguNoRide/);
    const calls = [...src.matchAll(/\.setWorld\(([^;]*)\);/g)].map((m) => m[1]);
    expect(calls.length).toBeGreaterThanOrEqual(2);
    for (const arg of calls) expect(arg).toBe('moguWorld()');
    expect(src).toMatch(/new Mogu\(physics, moguWorld\(\)/);
    expect(src).toMatch(/new Ride\(player, mogu, moguWorld\(\)/);
  });
});
