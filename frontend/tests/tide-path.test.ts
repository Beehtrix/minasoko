import { beforeAll, describe, expect, it } from 'vitest';
import { playerConfig, tideConfig } from '../src/data/config';
import { DeepWaterGuard } from '../src/player/deep-water-guard';
import { MINASOKO } from '../src/world/maps/minasoko';
import { CELLAR, ISLET, SANDBAR, TEMPLE_BAR, TEMPLE_ISLET, isletDistance, sandbarDistance } from '../src/world/tide-flats';
import { MINASOKO_FLOATERS } from '../src/world/maps/minasoko-tide';
import { gateArrival } from '../src/world/gates';
import { TIDE_CHEST, lidAngle, nearestTideChest, siteTideChests } from '../src/world/tide-chest';
import { fromSite, toSite } from '../src/world/village-layout';
import { addCollisionAt, modelPath, readGlb } from './support/glb';
import { TIDE_BELL, bellAngle, nearestTideBell, siteTideBells, strikerAngle } from '../src/world/tide-bells';
import { buildWorldGround, worldWaterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * O caminho da maré baixa (world/tide-flats.ts): o banco de areia do Alagado, da beira até a
 * ilhota do porão. Seco na baixa, na cintura no mar médio, fundo demais a partir de ~+0,2 m.
 */
const CELLAR_SITE = MINASOKO.sites.find((s) => s.name === 'porão afundado')!;
let sim: PlayerSim;
let ground: WorldGround;

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics);
      // O porão e o baú com a colisão do .glb, como o jogo põe (world-level.ts)
      const glb = readGlb(modelPath('sunken-cellar'));
      for (const p of CELLAR_SITE.pieces.filter((p) => p.model === 'sunken-cellar')) {
        const at = fromSite(CELLAR_SITE, p.dx ?? 0, p.dz ?? 0);
        addCollisionAt(physics, glb, p.piece, at.x, p.y ?? 0, at.z, CELLAR_SITE.yaw);
      }
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  sim.step(0.3);
});

/** Pontos do topo do banco, longe das pontas (a beira e a ilhota são mais altas). */
function crest(): { x: number; z: number }[] {
  const out: { x: number; z: number }[] = [];
  const pts = SANDBAR.points;
  for (let i = 0; i + 1 < pts.length; i++) {
    for (let t = 0; t < 1; t += 0.2) {
      const x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t;
      const z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t;
      const { s, length } = sandbarDistance(x, z);
      if (s > 9 && s < length - 4) out.push({ x, z });
    }
  }
  return out;
}

const depth = (x: number, z: number, tide: number): number => worldWaterDepth(ground.terrain, x, ground.terrain.heightAt(x, z), z, tide);

describe('o banco de areia da maré baixa', () => {
  it('fica seco na baixa, dá pé no mar médio e passa do peito dela a partir de ~+0,2 m', () => {
    const points = crest();
    expect(points.length).toBeGreaterThan(10);
    // A parada na baixa fica entre `low` e `low + 2 × wobble` (o Perlin): o banco seco em toda ela
    const lowTop = tideConfig.low + 2 * tideConfig.wobble;
    for (const p of points) {
      expect(depth(p.x, p.z, lowTop), `baixa em (${p.x}, ${p.z})`).toBeLessThanOrEqual(0);
      expect(depth(p.x, p.z, 0), `médio em (${p.x}, ${p.z})`).toBeLessThan(playerConfig.wadeDepth);
      expect(depth(p.x, p.z, 0.3), `+0,3 em (${p.x}, ${p.z})`).toBeGreaterThan(playerConfig.wadeDepth);
      expect(depth(p.x, p.z, tideConfig.high), `alta em (${p.x}, ${p.z})`).toBeGreaterThan(playerConfig.wadeDepth);
    }
  });

  it('na baixa, os canais dos lados ainda têm água: o caminho se lê de longe', () => {
    let wet = 0;
    const points = crest();
    for (const p of points) {
      const side = SANDBAR.half + SANDBAR.wobble + 2.5;
      if (depth(p.x, p.z + side, tideConfig.low) > 0.1 || depth(p.x, p.z - side, tideConfig.low) > 0.1) wet++;
    }
    expect(wet / points.length).toBeGreaterThan(0.7);
  });

  /**
   * Anda pelo banco da beira até a ilhota com a maré `tide` (ou por outro traçado: `route`, que
   * começa no seco). Devolve se chegou e quantas vezes voltou.
   */
  function cross(tide: number, route?: readonly (readonly [number, number])[]): { arrived: boolean; returns: number } {
    const depthAt = (x: number, y: number, z: number): number => worldWaterDepth(ground.terrain, x, y, z, tide);
    sim.player.waterDepthAt = depthAt;
    const [sx, sz] = SANDBAR.points[0];
    const path = route ?? [[sx - 2, sz + 1], ...SANDBAR.points.slice(1)];
    sim.placeAt(path[0][0], path[0][1], ground.terrain.heightAt(path[0][0], path[0][1]));
    sim.step(0.3);
    const guard = new DeepWaterGuard({ spawn: sim.feet, waterDepthAt: depthAt }, sim.player);
    let returns = 0;
    for (const [x, z] of path.slice(1)) {
      for (let i = 0; i < 8 * 60; i++) {
        const f = sim.feet;
        const dx = x - f.x;
        const dz = z - f.z;
        if (Math.hypot(dx, dz) < 0.6) break;
        const d = Math.hypot(dx, dz);
        sim.move(dx / d, -dz / d);
        sim.step(1 / 60);
        if (guard.fixedUpdate() === 'returned') returns++;
        if (returns > 0) break;
      }
      if (returns > 0) break;
    }
    sim.move(0, 0);
    const [ex, ez] = path[path.length - 1];
    return { arrived: Math.hypot(sim.feet.x - ex, sim.feet.z - ez) < 1.5, returns };
  }

  it('na baixa, a Nagi atravessa andando até a ilhota', () => {
    const r = cross(tideConfig.low);
    expect(r.returns).toBe(0);
    expect(r.arrived).toBe(true);
  });

  it('na alta, a água a devolve à beira antes da ilhota', () => {
    const r = cross(tideConfig.high);
    expect(r.returns).toBeGreaterThan(0);
    expect(r.arrived).toBe(false);
  });

  it('só dá pé perto da baixa: com a maré em +0,15 ela ainda passa; em +0,3, volta', () => {
    expect(cross(0.15)).toEqual({ arrived: true, returns: 0 });
    const r = cross(0.3);
    expect(r.returns).toBeGreaterThan(0);
    expect(r.arrived).toBe(false);
  });

  it('o 2º banco, da ilhota do porão à porta do templo, tem o mesmo limite', () => {
    const gate = MINASOKO.sites.find((s) => s.name === 'portão do templo afundado')!;
    const door = gateArrival(gate);
    const route = [...TEMPLE_BAR.points, [door.x, door.z] as const];
    expect(cross(tideConfig.low, route)).toEqual({ arrived: true, returns: 0 });
    expect(cross(0.15, route)).toEqual({ arrived: true, returns: 0 });
    expect(cross(0.3, route).arrived).toBe(false);
  });
});

describe('os destroços do Alagado', () => {
  const near = (x: number, z: number): number => Math.min(sandbarDistance(x, z, SANDBAR).d, sandbarDistance(x, z, TEMPLE_BAR).d);
  const marsh = MINASOKO_FLOATERS.filter((f) => near(f.x, f.z) < 15);

  it('os perto dos bancos nunca chegam ao topo deles (a corda é curta)', () => {
    expect(marsh.length).toBeGreaterThanOrEqual(5);
    for (const f of marsh) {
      const reach = f.leash ?? 6;
      expect(near(f.x, f.z) - reach, `${f.piece} (${f.x}, ${f.z})`).toBeGreaterThan(Math.max(SANDBAR.half + SANDBAR.wobble, TEMPLE_BAR.half + TEMPLE_BAR.wobble) + 0.5);
    }
  });

  it('nos fossos, boiam até na baixa: dá para ler de longe onde não dá pé', () => {
    const inMoat = (r: number): boolean => r > 1.1 && r < 1.6;
    const moat = marsh.filter((f) => inMoat(isletDistance(f.x, f.z, ISLET)) || inMoat(isletDistance(f.x, f.z, TEMPLE_ISLET)));
    const deep = moat.filter((f) => ground.terrain.heightAt(f.x, f.z) < tideConfig.low - 1);
    // O do fosso do porão, a tábua ao lado do 2º banco e o barril do fosso do templo
    expect(deep.length).toBeGreaterThanOrEqual(3);
    expect(deep.some((f) => isletDistance(f.x, f.z, TEMPLE_ISLET) < 1.6)).toBe(true);
  });
});

describe('o sino da maré', () => {
  it('fica na beira do Alagado, perto do começo do banco, e o lugar de puxar a corda é seco', () => {
    const bells = siteTideBells(MINASOKO.sites, MINASOKO.siteHeight);
    expect(bells).toHaveLength(1);
    const b = bells[0];
    const [sx, sz] = SANDBAR.points[0];
    expect(Math.hypot(b.x - sx, b.z - sz)).toBeLessThan(12);
    expect(depth(b.stand.x, b.stand.z, tideConfig.high)).toBeLessThanOrEqual(0);
    // Ela olha para o sino e, além dele, para o Alagado (leste)
    expect(b.stand.x).toBeLessThan(b.x);
    expect(nearestTideBell(bells, b.stand.x + 0.5, b.stand.z)).toBe(b);
    expect(nearestTideBell(bells, b.stand.x - TIDE_BELL.reach - 0.5, b.stand.z)).toBeNull();
  });

  it('o badalo vem para ela, bate no sino quando ela solta a corda (0,9 s) e para', () => {
    expect(strikerAngle(0)).toBe(0);
    expect(strikerAngle(0.7)).toBeLessThan(-20);
    expect(strikerAngle(0.9)).toBeCloseTo(3, 3);
    expect(Math.abs(strikerAngle(8))).toBeLessThan(0.05);
    expect(bellAngle(0.8)).toBe(0);
    expect(bellAngle(1.3)).toBeGreaterThan(2);
    expect(Math.abs(bellAngle(9))).toBeLessThan(0.2);
  });
});

describe('o porão afundado e o baú', () => {
  it('fica na ilhota do fim do banco, de porta para ele, com o chão cavado debaixo da planta', () => {
    expect(CELLAR_SITE.tidal).toBe(true);
    const [ex, ez] = SANDBAR.points[SANDBAR.points.length - 1];
    const door = fromSite(CELLAR_SITE, 0, 5.3);
    expect(Math.hypot(door.x - ex, door.z - ez)).toBeLessThan(7);
    // A porta olha para o banco (oeste)
    expect(toSite(CELLAR_SITE, ex, ez).z).toBeGreaterThan(5);
    // Na grade de 2 m: debaixo da sala, abaixo do piso de dentro (−0,8); na ponta do patamar, no chão da ilhota
    const { terrain } = ground;
    for (let lx = -1.8; lx <= 1.8; lx += 0.45) {
      for (let lz = -2.4; lz <= 2.4; lz += 0.6) {
        const p = fromSite(CELLAR_SITE, lx, lz);
        expect(terrain.heightAt(p.x, p.z), `(${lx}, ${lz})`).toBeLessThan(-0.85);
      }
    }
    for (const lx of [-1, 0, 1]) {
      const p = fromSite(CELLAR_SITE, lx, 5.3);
      expect(terrain.heightAt(p.x, p.z)).toBeGreaterThan(0.3);
    }
    expect(CELLAR.x).toBe(CELLAR_SITE.x);
  });

  it('o baú fica no fundo, de frente para a porta, e só se oferece na frente dele', () => {
    const chests = siteTideChests('minasoko', MINASOKO.sites, MINASOKO.siteHeight);
    expect(chests).toHaveLength(1);
    const c = chests[0];
    expect(c.key).toBe('minasoko/porão afundado/baú');
    expect(c.y).toBeCloseTo(-0.6, 5);
    const stand = toSite(CELLAR_SITE, c.stand.x, c.stand.z);
    expect(stand.z).toBeGreaterThan(-2.06);
    expect(stand.z).toBeLessThan(0);
    expect(nearestTideChest(chests, c.stand.x, c.stand.z)).toBe(c);
    expect(nearestTideChest(chests, c.stand.x - 3, c.stand.z)).toBeNull();
    expect(TIDE_CHEST.item).toBe('temple-key');
  });

  /** Água acima da base do baú com a maré `tide`. */
  const overChest = (tide: number): number => {
    const c = siteTideChests('minasoko', MINASOKO.sites, MINASOKO.siteHeight)[0];
    return worldWaterDepth(ground.terrain, c.x, c.y, c.z, tide);
  };

  it('abre na baixa; do mar médio para cima a água pesa na tampa, e na alta o porão fica fundo', () => {
    expect(overChest(tideConfig.low)).toBeLessThan(TIDE_CHEST.dryDepth);
    expect(overChest(-0.45)).toBeLessThan(TIDE_CHEST.dryDepth);
    expect(overChest(0)).toBeGreaterThan(TIDE_CHEST.dryDepth);
    const floor = fromSite(CELLAR_SITE, 0, 0);
    expect(worldWaterDepth(ground.terrain, floor.x, -0.8, floor.z, tideConfig.high)).toBeGreaterThan(playerConfig.wadeDepth);
  });

  it('na baixa, ela vem do banco, sobe no patamar, desce a escada e chega na frente do baú', () => {
    const depthAt = (x: number, y: number, z: number): number => worldWaterDepth(ground.terrain, x, y, z, tideConfig.low);
    sim.player.waterDepthAt = depthAt;
    const [ex, ez] = SANDBAR.points[SANDBAR.points.length - 1];
    sim.placeAt(ex, ez, ground.terrain.heightAt(ex, ez));
    sim.step(0.3);
    const guard = new DeepWaterGuard({ spawn: sim.feet, waterDepthAt: depthAt }, sim.player);
    const c = siteTideChests('minasoko', MINASOKO.sites, MINASOKO.siteHeight)[0];
    const route = [fromSite(CELLAR_SITE, 0, 7), fromSite(CELLAR_SITE, 0, 4), fromSite(CELLAR_SITE, 0, 0.5), c.stand];
    let returns = 0;
    for (const to of route) {
      for (let i = 0; i < 8 * 60; i++) {
        const dx = to.x - sim.feet.x;
        const dz = to.z - sim.feet.z;
        const d = Math.hypot(dx, dz);
        if (d < 0.3) break;
        sim.move(dx / d, -dz / d);
        sim.step(1 / 60);
        if (guard.fixedUpdate() === 'returned') returns++;
      }
    }
    sim.move(0, 0);
    sim.step(0.3);
    expect(returns).toBe(0);
    expect(Math.hypot(sim.feet.x - c.stand.x, sim.feet.z - c.stand.z)).toBeLessThan(0.5);
    expect(sim.feet.y).toBeCloseTo(-0.8, 1);
    expect(nearestTideChest([c], sim.feet.x, sim.feet.z)).toBe(c);
  });

  it('a tampa fica presa um instante, sobe e assenta aberta', () => {
    expect(lidAngle(0)).toBeCloseTo(0, 9);
    expect(Math.abs(lidAngle(0.1))).toBeLessThan(4);
    expect(lidAngle(0.7)).toBeLessThan(-50);
    expect(lidAngle(TIDE_CHEST.openTime)).toBeCloseTo(TIDE_CHEST.open, 5);
    expect(lidAngle(10)).toBeCloseTo(TIDE_CHEST.open, 5);
  });
});
