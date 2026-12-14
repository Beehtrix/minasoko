import { beforeAll, describe, expect, it } from 'vitest';
import { RAPIER } from '../src/core/physics';
import { PHYSICS_STEP, playerConfig } from '../src/data/config';
import { findArena } from '../src/enemies/boss-director';
import { WaterStride, mizugumoConfig } from '../src/player/mizugumo';
import { HALL_WATER, TEMPLE, TEMPLE_LEVELS as L } from '../src/world/maps/temple';
import type { SitePiece } from '../src/world/village-layout';
import { fromSite } from '../src/world/village-layout';
import { buildWorldGround, waterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * Os tocos de coluna do templo são o apoio dos mizugumo: andando sobre a água (os pés `sinkIn` abaixo
 * da superfície), ela sobe no toco sem pular (o degrau da água do PlayerController, até `stepHeight`:
 * o autostep do Rapier não age sobre a água), e lá em cima, em chão de verdade, o fôlego volta. Vale para o lago do claustro (água em `L.lake`) e para as colunas
 * do Salão dos Sinos na fase 3 do Abade (água funda, `HALL_WATER.deep`).
 *
 * O colisor do toco é o do temple-ruins.glb (build-temple-ruins.py, build_stump): plinto de 0,68 m de
 * meia largura e 0,15 de altura, e o tambor de 12 lados, raio 0,5, até 1,2 m. O toco de 1,4 m do leste
 * da peça do salão (build-temple-hall.py, COLUMNS): caixa de meia largura 0,36.
 */
const STUMP_HEIGHT = 1.2;
/** Folga (m) que o degrau da água ao topo deixa abaixo do `stepHeight`. */
const STEP_SLACK = 0.05;

let sim: PlayerSim;
let ground: WorldGround;
let stride: WaterStride;
/** O nível de cada água agora (na ordem de `TEMPLE.waters`). */
let levels: number[];

const startLevels = (): number[] => TEMPLE.waters.map((w) => w.control?.start ?? w.level);
const depthAt = (x: number, y: number, z: number): number => waterDepth(TEMPLE.waters, ground.waterMasks, ground.terrain, x, y, z, 0, levels);
const site = (name: string) => TEMPLE.sites.find((s) => s.name === name)!;

/** Um toco de coluna (o colisor do .glb) com o pé em y. */
function addStump(x: number, y: number, z: number): void {
  const world = sim.physics.world;
  world.createCollider(RAPIER.ColliderDesc.cuboid(0.68, 0.075, 0.68).setTranslation(x, y + 0.075, z));
  const rim: number[] = [];
  for (let k = 0; k < 12; k++) {
    const a = (Math.PI * (k + 0.5)) / 6;
    for (const h of [0.15, STUMP_HEIGHT]) rim.push(x + 0.5 * Math.cos(a), y + h, z + 0.5 * Math.sin(a));
  }
  world.createCollider(RAPIER.ColliderDesc.convexHull(new Float32Array(rim))!);
}

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics, TEMPLE);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  levels = startLevels();
  sim.player.waterDepthAt = depthAt;
  stride = new WaterStride(sim.physics, sim.player, depthAt, () => true);
  sim.step(0.3);
});

/**
 * De pé sobre a água em `from`, anda (trote) até o meio do toco em `to` e para lá. Depois, com meio
 * fôlego, espera um pouco. Devolve onde ela ficou e o fôlego.
 */
function stepOnto(from: { x: number; z: number }, to: { x: number; z: number }, surface: number) {
  stride.reset();
  sim.placeAt(from.x, from.z, surface - mizugumoConfig.sinkIn);
  expect(sim.player.onWater, 'começa de pé na água').toBe(true);
  sim.onStep = () => {
    stride.fixedUpdate(PHYSICS_STEP);
    const f = sim.feet;
    const d = Math.hypot(to.x - f.x, to.z - f.z);
    if (d < 0.1) {
      sim.move(0, 0);
      return;
    }
    // Perto do meio, o direcional pela metade: ela freia em cima do toco, sem passar dele
    const k = d < 0.8 ? 0.4 : 1;
    sim.move((k * (to.x - f.x)) / d, (-k * (to.z - f.z)) / d);
  };
  sim.step(3);
  const reached = Math.hypot(to.x - sim.feet.x, to.z - sim.feet.z) < 0.3;
  const feetY = sim.feet.y;
  const onWater = sim.player.onWater;
  stride.breath = 0.5;
  sim.step(0.5);
  const breath = stride.breath;
  sim.onStep = null;
  sim.move(0, 0);
  return { reached, feetY, onWater, breath };
}

/** Um ponto `dist` m antes de `to`, vindo de `from`. */
function before(to: { x: number; z: number }, from: { x: number; z: number }, dist: number) {
  const d = Math.hypot(from.x - to.x, from.z - to.z);
  return { x: to.x + ((from.x - to.x) / d) * dist, z: to.z + ((from.z - to.z) / d) * dist };
}

describe('os tocos de coluna do templo: da água para cima sem pular', () => {
  it('o lago do claustro: o degrau da água (com o sinkIn) ao topo cabe no autostep, e lá o fôlego volta', () => {
    levels = startLevels();
    const lake = site('lago do claustro');
    const stumps = lake.pieces.filter((p: SitePiece) => p.piece === 'temple-pillar-stump');
    expect(stumps.length).toBeGreaterThan(0);
    for (const s of stumps) {
      const at = fromSite(lake, s.dx ?? 0, s.dz ?? 0);
      const top = s.y! + STUMP_HEIGHT;
      const rise = top - (L.lake - mizugumoConfig.sinkIn);
      expect(rise).toBeLessThan(playerConfig.stepHeight - STEP_SLACK);
      expect(top - L.lake, 'o topo acima d\'água').toBeGreaterThan(0.15);
      addStump(at.x, s.y!, at.z);
    }
    // Na física: da água, vindo do meio do lago, ela sobe no primeiro toco andando
    const s = stumps[0];
    const at = fromSite(lake, s.dx ?? 0, s.dz ?? 0);
    const r = stepOnto(before(at, { x: at.x, z: at.z - 10 }, 2.2), at, L.lake);
    expect(r.reached).toBe(true);
    expect(r.feetY).toBeCloseTo(s.y! + STUMP_HEIGHT, 1);
    expect(r.onWater).toBe(false);
    expect(r.breath).toBeGreaterThan(0.6);
  });

  it('o salão na fase 3 (água funda): sobe-se nas colunas andando, e lá o fôlego volta', () => {
    levels = TEMPLE.waters.map((w) => (w.control?.id === 'salao' ? HALL_WATER.deep : (w.control?.start ?? w.level)));
    const hall = site('salão dos sinos');
    const columns = hall.pieces.filter((p) => p.tag?.startsWith('coluna do salão '));
    expect(columns.length).toBeGreaterThan(0);
    for (const c of columns) {
      const at = fromSite(hall, c.dx ?? 0, c.dz ?? 0);
      const top = c.y! + STUMP_HEIGHT;
      expect(top - (HALL_WATER.deep - mizugumoConfig.sinkIn), c.tag).toBeLessThan(playerConfig.stepHeight - STEP_SLACK);
      expect(top - HALL_WATER.deep, c.tag).toBeGreaterThan(0.15);
      // Os dois tocos empilhados: o de baixo segura o de cima
      const below = hall.pieces.find((x) => x !== c && x.piece === c.piece && x.dx === c.dx && x.dz === c.dz)!;
      addStump(at.x, below.y!, at.z);
      addStump(at.x, c.y!, at.z);
    }
    // Na física: vindo do meio do salão, pela água funda, ela sobe numa coluna andando
    const c = columns[2];
    const at = fromSite(hall, c.dx ?? 0, c.dz ?? 0);
    const r = stepOnto(before(at, { x: hall.x, z: hall.z }, 2.2), at, HALL_WATER.deep);
    expect(r.reached).toBe(true);
    expect(r.feetY).toBeCloseTo(c.y! + STUMP_HEIGHT, 1);
    expect(r.onWater).toBe(false);
    expect(r.breath).toBeGreaterThan(0.6);
  });

  it('o toco de 1,4 m do leste da peça do salão fica debaixo da água funda: ali o fôlego não gasta nem volta', () => {
    levels = TEMPLE.waters.map((w) => (w.control?.id === 'salao' ? HALL_WATER.deep : (w.control?.start ?? w.level)));
    const arena = findArena(TEMPLE)!;
    const east = arena.columns[arena.columns.length - 1];
    const floor = arena.hall!.y;
    sim.physics.world.createCollider(RAPIER.ColliderDesc.cuboid(0.36, 0.7, 0.36).setTranslation(east.x, floor + 0.7, east.z));
    // O topo 0,5 m debaixo d'água: menos que `wadeDepth` (não gasta), mas a água ainda a segura
    expect(HALL_WATER.deep - (floor + 1.4)).toBeLessThan(playerConfig.wadeDepth);
    expect(HALL_WATER.deep - (floor + 1.4)).toBeGreaterThan(mizugumoConfig.minDepth);
    const r = stepOnto(before(east, arena.center, 2.2), east, HALL_WATER.deep);
    expect(r.reached).toBe(true);
    expect(r.onWater).toBe(true);
    expect(r.breath).toBeCloseTo(0.5, 5);
  });

  it('da água, uma beira mais alta que `stepHeight` continua parede (sobe-se pulando)', () => {
    levels = startLevels();
    // No lago, longe das colunas: um bloco com o topo 0,5 m acima dos pés
    const feet = L.lake - mizugumoConfig.sinkIn;
    const at = { x: 33.5, z: 2 };
    sim.physics.world.createCollider(RAPIER.ColliderDesc.cuboid(0.5, (feet + 0.5) / 2, 0.5).setTranslation(at.x, (feet + 0.5) / 2, at.z));
    const r = stepOnto(before(at, { x: at.x, z: at.z - 10 }, 2.2), at, L.lake);
    expect(r.reached).toBe(false);
    expect(r.feetY).toBeCloseTo(feet, 2);
    expect(r.onWater).toBe(true);
  });
});
