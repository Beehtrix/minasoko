import * as THREE from 'three';
import { beforeAll, beforeEach, describe, expect, it } from 'vitest';
import { BondDirector, type BondCue, type BondSnapshot, type NagiEvent } from '../src/companion/bond-director';
import { BOND_LINES } from '../src/companion/bond-lines';
import { RAPIER, type Physics } from '../src/core/physics';
import { PHYSICS_STEP, playerConfig } from '../src/data/config';
import { DeepWaterGuard, type WaterOutcome } from '../src/player/deep-water-guard';
import { edgeReaction } from '../src/player/edge-sense';
import { WaterStride, mizugumoConfig, type StrideEvent } from '../src/player/mizugumo';
import { PlayerSim } from './support/player-sim';

/**
 * Um lago de teste, ao longo de +X (a câmera da simulação em yaw 0: move(1, 0) anda para +X):
 * margem seca até x = 0 (chão em y = 0,2), depois um banco raso (fundo em −0,6) até x = 6 e a água
 * funda (fundo em −3) daí em diante. A água fica em y = 0.
 */
const LAND_TOP = 0.2;
const SHALLOW = -0.6;
const DEEP = -3;
const SHELF_END = 6;
const waterDepthAt = (x: number, y: number): number => (x > 0 ? 0 - y : 0);

function block(physics: Physics, x0: number, x1: number, top: number): void {
  physics.world.createCollider(RAPIER.ColliderDesc.cuboid((x1 - x0) / 2, 2, 30).setTranslation((x0 + x1) / 2, top - 2, 0));
}

let sim: PlayerSim;
let stride: WaterStride;
let guard: DeepWaterGuard;
let owned = true;
/** O que aconteceu em cada passo (depois da física), na ordem do main: os sapatos, depois a guarda. */
let log: { t: number; event: StrideEvent | null; water: WaterOutcome; onWater: boolean; y: number; x: number; breath: number }[] = [];
let clock = 0;

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      block(physics, -30, 0, LAND_TOP);
      block(physics, 0, SHELF_END, SHALLOW);
      block(physics, SHELF_END, 80, DEEP);
      return { spawn: new THREE.Vector3(-3, LAND_TOP, 0), sync: () => {} };
    },
  });
  sim.player.waterDepthAt = (x, y) => waterDepthAt(x, y);
  stride = new WaterStride(sim.physics, sim.player, (x, y) => waterDepthAt(x, y), () => owned);
  guard = new DeepWaterGuard({ spawn: new THREE.Vector3(-3, LAND_TOP, 0), waterDepthAt: (x, y) => waterDepthAt(x, y) }, sim.player);
  sim.onStep = () => {
    clock += PHYSICS_STEP;
    const event = stride.fixedUpdate(PHYSICS_STEP);
    const water = guard.fixedUpdate();
    const f = sim.player.feet;
    log.push({ t: clock, event, water, onWater: sim.player.onWater, y: f.y, x: f.x, breath: stride.breath });
  };
});

beforeEach(() => {
  owned = true;
  mizugumoConfig.endless = false;
  sim.placeAt(-3, 0, LAND_TOP);
  stride.reset();
  sim.step(0.2);
  log = [];
  clock = 0;
});

describe('os sapatos mizugumo', () => {
  it('com eles, ela anda uns 4 s sobre a água funda e depois afunda (e volta à margem)', () => {
    sim.move(1, 0);
    sim.step(9);
    sim.move(0, 0);
    const deepFrom = log.find((s) => s.event === 'deep');
    const sink = log.find((s) => s.event === 'sink');
    expect(deepFrom, 'chegou à água funda de pé').toBeDefined();
    expect(sink, 'o fôlego acabou').toBeDefined();
    // O fôlego dura o configurado (passou um pouco antes do anúncio: a água fica funda aos poucos)
    expect(sink!.t - deepFrom!.t).toBeGreaterThan(mizugumoConfig.seconds - 0.2);
    expect(sink!.t - deepFrom!.t).toBeLessThan(mizugumoConfig.seconds + 0.2);
    // Até lá, os pés na superfície (as boias afundam só um pouco), bem longe do fundo
    const over = log.filter((s) => s.t >= deepFrom!.t && s.t < sink!.t);
    expect(over.every((s) => s.onWater)).toBe(true);
    for (const s of over) expect(Math.abs(s.y + mizugumoConfig.sinkIn)).toBeLessThan(0.05);
    expect(sink!.x).toBeGreaterThan(SHELF_END + 10);
    // Afundou: a água funda a devolve ao último lugar seco (sem o Mogu, aqui)
    const back = log.find((s) => s.t > sink!.t && s.water === 'returned');
    expect(back).toBeDefined();
    expect(back!.t - sink!.t).toBeLessThan(1);
    expect(back!.x).toBeLessThan(1);
    expect(waterDepthAt(back!.x, back!.y)).toBeLessThan(mizugumoConfig.minDepth);
  });

  it('sem eles, ela chapinha no raso e a água funda a devolve logo', () => {
    owned = false;
    sim.move(1, 0);
    sim.step(4);
    sim.move(0, 0);
    expect(log.some((s) => s.onWater)).toBe(false);
    const back = log.find((s) => s.water === 'returned');
    expect(back).toBeDefined();
    // Devolvida assim que passou da beira do banco raso
    expect(back!.x).toBeLessThan(SHELF_END + 1.5);
  });

  it('no raso ela fica por cima da água e o fôlego não gasta', () => {
    sim.move(1, 0);
    sim.step(0.9); // chega ao banco raso (x ≈ 1)
    sim.move(0, 0);
    sim.step(5);
    expect(sim.player.onWater).toBe(true);
    expect(sim.player.feet.x).toBeGreaterThan(0.5);
    expect(sim.player.feet.x).toBeLessThan(SHELF_END - 1);
    expect(sim.player.feet.y).toBeCloseTo(-mizugumoConfig.sinkIn, 1);
    expect(stride.breath).toBe(1);
    expect(stride.deep).toBe(false);
  });

  it('o fôlego volta em ~2 s pisando em terra firme', () => {
    stride.breath = 0;
    sim.step(1);
    expect(stride.breath).toBeGreaterThan(0.4);
    expect(stride.breath).toBeLessThan(0.6);
    sim.step(1.1);
    expect(stride.breath).toBe(1);
  });

  it('pula da água e, caindo nela com fôlego, ela segura de novo', () => {
    mizugumoConfig.endless = true;
    sim.move(1, 0);
    sim.step(2.5); // já na água funda
    expect(sim.player.onWater).toBe(true);
    sim.press('jump');
    sim.step(0.3);
    expect(sim.player.onWater).toBe(false);
    expect(sim.player.feet.y).toBeGreaterThan(0.3);
    sim.step(1.2);
    sim.move(0, 0);
    expect(sim.player.onWater).toBe(true);
    expect(sim.player.feet.y).toBeCloseTo(-mizugumoConfig.sinkIn, 1);
    expect(log.some((s) => s.water !== 'safe')).toBe(false);
  });

  it('com os sapatos e fôlego, a beira da água funda não dá cautela', () => {
    const deep = { drop: 1, water: playerConfig.wadeDepth };
    const input = { state: 'move' as const, grounded: true, speed: 0, depth: 0, near: deep, far: deep };
    expect(edgeReaction(input).wary).toBe(true);
    expect(edgeReaction({ ...input, striding: true }).wary).toBe(false);
  });
});

describe('a Nagi e o Mogu, com ela andando na água', () => {
  it('a primeira vez sobre a água funda ela comenta e ele dá pulinhos; logo depois, não de novo', () => {
    const s = {
      nagi: { feet: { x: 0, y: 0, z: 0 }, speed: 3, state: 'move', grounded: true, waterDepth: 0 },
      mogu: { feet: { x: 1.5, y: 0, z: 0 }, dish: 1, swimming: false, goal: 'follow', catchUps: 0 },
      threat: null,
      rescued: false,
      carried: false,
      interact: false,
      events: [] as NagiEvent[],
    } satisfies BondSnapshot;
    const director = new BondDirector();
    const run = (seconds: number, events: NagiEvent[] = []): BondCue[] => {
      const out: BondCue[] = [];
      for (let i = 0; i < Math.round(seconds / PHYSICS_STEP); i++) {
        s.events = i === 0 ? events : [];
        out.push(...director.update(PHYSICS_STEP, s));
      }
      return out;
    };
    run(3);
    const cues = run(4, ['stride']);
    const line = cues.find((c) => c.kind === 'line');
    expect(line && line.kind === 'line' && (BOND_LINES.stride as readonly string[]).includes(line.text)).toBe(true);
    expect(cues.some((c) => c.kind === 'mogu' && c.act === 'hop' && c.sound === 'happy')).toBe(true);
    run(10);
    expect(run(4, ['stride']).some((c) => c.id === 'stride')).toBe(false);
  });
});
