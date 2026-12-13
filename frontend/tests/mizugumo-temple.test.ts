import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { PHYSICS_STEP, playerConfig } from '../src/data/config';
import { WaterStride, mizugumoConfig } from '../src/player/mizugumo';
import { LAKE_STUMPS, TEMPLE } from '../src/world/maps/temple';
import { buildWorldGround, waterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * O fôlego dos mizugumo contra o lago do claustro de verdade (world/maps/temple.ts): a Nagi, no trote
 * de sempre (sem correr), atravessa o lago da praia da câmara até o patamar do salão passando pelas
 * colunas, e cada trecho de água funda (mais funda que `wadeDepth`: onde o fôlego gasta) é medido.
 * O fôlego tem que sobrar ~1 s no trecho mais longo (fase 8): quem para um instante para mirar a
 * coluna, ou desvia de um funayūrei, ainda chega.
 *
 * Só o chão do mapa (sem os tocos de coluna, que são peças): sobre o montinho de cada coluna a água
 * fica rasa (não gasta nem enche), então os trechos fundos aparecem separados.
 */
let sim: PlayerSim;
let ground: WorldGround;
let stride: WaterStride;

const levels = TEMPLE.waters.map((w) => w.control?.start ?? w.level);
const depthAt = (x: number, y: number, z: number): number => waterDepth(TEMPLE.waters, ground.waterMasks, ground.terrain, x, y, z, 0, levels);

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics, TEMPLE);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  sim.player.waterDepthAt = depthAt;
  stride = new WaterStride(sim.physics, sim.player, depthAt, () => true);
  sim.step(0.3);
});

/** Um trecho de água funda andado: quanto tempo (s), quantos metros e o fôlego que sobrou. */
interface Stretch {
  time: number;
  meters: number;
  breathLeft: number;
}

/**
 * Trota pelos pontos (o fôlego sem fim, para medir trechos longos sem afundar) e devolve os trechos
 * fundos, na ordem.
 */
function trot(route: readonly { x: number; z: number }[]): { stretches: Stretch[]; arrived: boolean } {
  mizugumoConfig.endless = true;
  const start = route[0];
  sim.placeAt(start.x, start.z, ground.terrain.heightAt(start.x, start.z));
  stride.reset();
  sim.step(0.3);
  const stretches: Stretch[] = [];
  let current: { time: number; from: THREE.Vector3 } | null = null;
  let next = 1;
  let arrived = false;
  sim.onStep = () => {
    if (arrived) return;
    stride.fixedUpdate(PHYSICS_STEP);
    const f = sim.feet;
    const close = (): void => {
      if (current) stretches.push({ time: current.time, meters: Math.hypot(f.x - current.from.x, f.z - current.from.z), breathLeft: mizugumoConfig.seconds - current.time });
      current = null;
    };
    if (stride.deep) {
      current ??= { time: 0, from: new THREE.Vector3(f.x, 0, f.z) };
      current.time += PHYSICS_STEP;
    } else close();
    while (next < route.length - 1 && Math.hypot(route[next].x - f.x, route[next].z - f.z) < 0.6) next++;
    const to = route[next];
    const d = Math.hypot(to.x - f.x, to.z - f.z);
    if (next === route.length - 1 && d < 0.4) {
      // Chegou à beira do patamar: o trecho fundo acaba aqui (dali ela pula para o seco)
      arrived = true;
      close();
      sim.move(0, 0);
      return;
    }
    sim.move((to.x - f.x) / d, -(to.z - f.z) / d);
  };
  sim.step(30);
  sim.onStep = null;
  sim.move(0, 0);
  mizugumoConfig.endless = false;
  return { stretches, arrived };
}

describe('o fôlego dos mizugumo no lago do claustro', () => {
  it('no trote, o trecho fundo mais longo deixa ~1 s de fôlego', () => {
    // Da praia da câmara (a descida natural, de frente para o baú) pelas três colunas até a beira do
    // patamar (um degrau de terra íngreme: dali ela sobe pulando)
    const route = [{ x: 31, z: 29.5 }, ...LAKE_STUMPS, { x: 31, z: -32.6 }];
    const { stretches, arrived } = trot(route);
    expect(arrived).toBe(true);
    console.log('lago, trechos fundos (trote):', stretches.map((s) => `${s.meters.toFixed(1)} m em ${s.time.toFixed(2)} s`).join(' · '));
    expect(stretches).toHaveLength(LAKE_STUMPS.length + 1);
    const longest = Math.max(...stretches.map((s) => s.time));
    expect(mizugumoConfig.seconds - longest).toBeGreaterThan(0.8);
    expect(mizugumoConfig.seconds - longest).toBeLessThan(1.6);
    // E sem o fôlego sem fim: ela chega à primeira coluna de pé
    expect(playerConfig.jogSpeed * mizugumoConfig.seconds).toBeGreaterThan(stretches[0].meters + 0.8 * playerConfig.jogSpeed);
  });
});
