import { beforeAll, describe, expect, it } from 'vitest';
import { playerConfig } from '../src/data/config';
import { EdgeSense, edgeConfig, edgeReaction, type EdgeInput } from '../src/player/edge-sense';
import { PlayerSim } from './support/player-sim';

const flat = { drop: 0, water: 0 };
const deep = { drop: 1, water: playerConfig.wadeDepth };
const still = (over: Partial<EdgeInput>): EdgeInput => ({ state: 'move', grounded: true, speed: 0, depth: 0, near: flat, far: flat, ...over });

describe('a beira, à frente dos pés', () => {
  it('água funda à frente dá cautela, perto ou um pouco mais longe', () => {
    expect(edgeReaction(still({}))).toEqual({ wary: false, teeter: false });
    expect(edgeReaction(still({ near: deep })).wary).toBe(true);
    expect(edgeReaction(still({ far: deep })).wary).toBe(true);
    // Água rasa à frente não assusta
    expect(edgeReaction(still({ far: { drop: 0.2, water: 0.4 } })).wary).toBe(false);
  });

  it('correndo, no ar, pendurada ou já funda na água, ela não hesita', () => {
    expect(edgeReaction(still({ near: deep, speed: edgeConfig.waryUnder + 1 })).wary).toBe(false);
    expect(edgeReaction(still({ near: deep, grounded: false })).wary).toBe(false);
    expect(edgeReaction(still({ near: deep, state: 'hang' })).wary).toBe(false);
    expect(edgeReaction(still({ near: deep, depth: playerConfig.wadeDepth })).wary).toBe(false);
  });

  it('queda alta logo à frente, parada: equilíbrio; andando, não; água vence a queda', () => {
    const cliff = { drop: 3, water: 0 };
    expect(edgeReaction(still({ near: cliff })).teeter).toBe(true);
    expect(edgeReaction(still({ near: { drop: Infinity, water: 0 } })).teeter).toBe(true);
    expect(edgeReaction(still({ near: { drop: 1, water: 0 } })).teeter).toBe(false);
    expect(edgeReaction(still({ near: cliff, speed: 2 })).teeter).toBe(false);
    expect(edgeReaction(still({ near: { drop: 3, water: 2 } }))).toEqual({ wary: true, teeter: false });
  });
});

describe('a sonda do chão, com a física', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await PlayerSim.create();
  });

  it('no chão plano não há queda; em cima do muro de 3 m, olhando para fora, há', () => {
    const sense = new EdgeSense(sim.physics, sim.player.body);
    const dry = () => 0;
    sim.placeAt(-5, 4);
    expect(sense.probe(sim.player.feet, 0, edgeConfig.near, dry).drop).toBeCloseTo(0, 1);
    sim.placeAt(-17.4, 0, 3);
    expect(sim.player.feet.y).toBeGreaterThan(2.9);
    expect(sense.probe(sim.player.feet, Math.PI / 2, edgeConfig.near, dry).drop).toBeGreaterThan(2.9);
    // Para dentro do muro, chão firme
    expect(sense.probe(sim.player.feet, -Math.PI / 2, edgeConfig.near, dry).drop).toBeCloseTo(0, 1);
  });
});
