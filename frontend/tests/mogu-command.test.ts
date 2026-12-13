import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Mogu, moguConfig } from '../src/companion/mogu';
import { CommandMarker, commandConfig, pickTarget } from '../src/companion/mogu-command';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, playerConfig } from '../src/data/config';
import { lanternConfig, lightCircles, nearestLantern, siteLanterns, type Lantern } from '../src/world/lanterns';
import { LAKE, WEST_STREAM_CHANNEL, siteHeight } from '../src/world/terrain-shape';
import { SITES } from '../src/world/village-layout';
import { buildWorldGround, worldWaterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * O fim da fase 3: lanternas acesas, o comando contextual do Mogu (jato d'água e ir encher o
 * prato), ele evitando a luz, e a Nagi mais lenta na água rasa. Mundo de Minasoko, física real.
 */
let physics: Physics;
let ground: WorldGround;
let lanterns: Lantern[];
let lights: { x: number; z: number; radius: number }[] = [];
let mogu: Mogu;
const nagi = new THREE.Vector3();
const heightAt = (x: number, z: number): number => ground.terrain.heightAt(x, z);
const depthAt = (x: number, y: number, z: number): number => worldWaterDepth(ground.terrain, x, y, z);

function run(seconds: number, each?: () => void): void {
  for (let i = 0; i < Math.round(seconds / PHYSICS_STEP); i++) {
    each?.();
    mogu.fixedUpdate(PHYSICS_STEP, nagi, 0);
    physics.step(PHYSICS_STEP);
    mogu.postPhysics();
  }
}

const on = (x: number, z: number): THREE.Vector3 => new THREE.Vector3(x, heightAt(x, z) + 0.05, z);

beforeAll(async () => {
  physics = await Physics.create();
  ground = buildWorldGround(physics);
  lanterns = siteLanterns(SITES, siteHeight);
  mogu = new Mogu(physics, { waterDepth: depthAt, lights: () => lights }, ground.spawn.clone());
  nagi.copy(ground.spawn);
  physics.step(PHYSICS_STEP);
});

describe('lanternas', () => {
  it('as dos terrenos têm fogo, aceso, dentro da caixa de fogo (pedra) ou do barril de papel', () => {
    expect(lanterns.filter((l) => l.kind === 'stone').length).toBeGreaterThanOrEqual(6);
    for (const l of lanterns) {
      expect(l.lit).toBe(true);
      // Caixa de fogo da de pedra de 1,22 a 1,58 m; barril da de papel de 1,45 a 1,95 m
      const [lo, hi] = l.kind === 'stone' ? [1.22, 1.58] : [1.45, 1.95];
      expect(l.y - l.ground).toBeGreaterThan(lo);
      expect(l.y - l.ground).toBeLessThan(hi);
    }
    expect(lightCircles(lanterns)).toHaveLength(lanterns.length);
    lanterns[0].lit = false;
    expect(lightCircles(lanterns)).toHaveLength(lanterns.length - 1);
    // A mais perto, só entre as apagadas
    expect(nearestLantern(lanterns, lanterns[0].x + 1, lanterns[0].z, lanternConfig.kindleReach, (l) => !l.lit)).toBe(lanterns[0]);
    lanterns[0].lit = true;
  });
});

describe('alvo do comando', () => {
  const world = () => ({ lanterns, groundAt: heightAt, waterDepth: depthAt });

  it('escolhe a lanterna acesa à frente da câmera, e ignora as de trás e as longe demais', () => {
    const l = lanterns[0];
    const from = on(l.x, l.z + 6); // 6 m ao sul dela
    const target = pickTarget(from, { x: 0, z: -1 }, world());
    expect(target?.kind).toBe('lantern');
    expect(target?.kind === 'lantern' && target.lantern).toBe(l);
    // De costas para ela, não
    const behind = pickTarget(from, { x: 0, z: 1 }, world());
    expect(behind?.kind === 'lantern' && behind.lantern === l).toBe(false);
    // Longe demais, não
    const far = pickTarget(on(l.x, l.z + commandConfig.range + 3), { x: 0, z: -1 }, world());
    expect(far?.kind === 'lantern' && far.lantern === l).toBe(false);
    // Apagada, não
    l.lit = false;
    const dark = pickTarget(from, { x: 0, z: -1 }, world());
    expect(dark?.kind === 'lantern' && dark.lantern === l).toBe(false);
    l.lit = true;
  });

  it('olhando para o lago, o alvo é a água (na superfície); para o seco, nada', () => {
    // Da margem leste do lago, olhando para o oeste
    let x = LAKE.x;
    while (depthAt(x, heightAt(x, LAKE.z), LAKE.z) > 0 && x < LAKE.x + 80) x += 0.5;
    const shore = on(x + 2, LAKE.z);
    const water = pickTarget(shore, { x: -1, z: 0 }, { lanterns: [], groundAt: heightAt, waterDepth: depthAt });
    expect(water?.kind).toBe('water');
    expect(water!.point.y).toBeCloseTo(LAKE.level, 1);
    const dry = pickTarget(shore, { x: 1, z: 0 }, { lanterns: [], groundAt: heightAt, waterDepth: depthAt });
    expect(dry).toBeNull();
  });

  it('de longe mostra o losango; de perto ele some e dá o lugar do aviso com a tecla, sem piscar na borda', () => {
    const l = lanterns[0];
    const target = { kind: 'lantern' as const, lantern: l, point: new THREE.Vector3(l.x, l.y, l.z) };
    const marker = new CommandMarker();
    const at = (south: number) => marker.update(target, on(l.x, l.z + south), 0);
    expect(at(10)).toBeNull();
    expect(marker.object.visible).toBe(true);
    const near = at(4);
    expect(marker.object.visible).toBe(false);
    expect(near).not.toBeNull();
    expect(near!.x).toBeCloseTo(l.x);
    expect(near!.y).toBeCloseTo(l.ground + 2.5);
    // Entre o raio de entrar e o de sair, continua perto
    expect(at((commandConfig.promptReach + commandConfig.promptLeave) / 2)).not.toBeNull();
    expect(at(commandConfig.promptLeave + 0.4)).toBeNull();
    expect(marker.object.visible).toBe(true);
    // Na mesma distância do meio, vindo de longe, ainda é o losango
    expect(at((commandConfig.promptReach + commandConfig.promptLeave) / 2)).toBeNull();
    // Sem alvo, nada
    expect(marker.update(null, on(l.x, l.z + 4), 0)).toBeNull();
    expect(marker.object.visible).toBe(false);
  });
});

describe('jato d\'água', () => {
  it('mandado numa lanterna, ele vai até perto, atira, gasta 30% do prato e volta para junto dela', () => {
    const l = lanterns.find((x) => Math.hypot(x.x - ground.spawn.x, x.z - ground.spawn.z) < 60)!;
    expect(l).toBeDefined();
    mogu.place(on(l.x + 9, l.z));
    nagi.copy(on(l.x + 10, l.z + 1));
    mogu.dish = 1;
    run(0.3);
    expect(mogu.orderJet(l)).toBe('ok');
    expect(mogu.goal).toBe('jet');
    let shot: THREE.Vector3 | null = null;
    let at = 0;
    run(10, () => {
      const s = mogu.takeShots();
      if (s.length && !shot) {
        shot = s[0];
        at = Math.hypot(mogu.feet.x - l.x, mogu.feet.z - l.z);
      }
    });
    expect(shot).not.toBeNull();
    expect(shot!.distanceTo(new THREE.Vector3(l.x, l.y, l.z))).toBeLessThan(0.01);
    expect(at).toBeLessThan(moguConfig.jetReach + 0.6);
    expect(mogu.dish).toBeLessThan(1 - moguConfig.jetCost + 0.02);
    expect(mogu.goal).toBe('follow');
  });

  it('com o prato abaixo de 30%, ele não atira', () => {
    mogu.dish = moguConfig.jetCost - 0.05;
    expect(mogu.orderJet(lanterns[0])).toBe('dry');
    expect(mogu.goal).toBe('follow');
    run(2);
    expect(mogu.takeShots()).toHaveLength(0);
  });

  it('mandado encher o prato na água, ele vai até lá', () => {
    let x = LAKE.x;
    while (depthAt(x, heightAt(x, LAKE.z), LAKE.z) > 0 && x < LAKE.x + 80) x += 0.5;
    mogu.place(on(x + 4, LAKE.z));
    nagi.copy(on(x + 5, LAKE.z + 1));
    mogu.dish = 0.5;
    run(0.3);
    const point = new THREE.Vector3(x - 6, LAKE.level, LAKE.z);
    expect(mogu.orderRefill(point)).toBe('ok');
    expect(mogu.goal).toBe('refill');
    run(12);
    expect(mogu.dish).toBeGreaterThan(0.95);
  });
});

describe('a luz das lanternas', () => {
  it('seguindo a Nagi, ele contorna a luz em vez de passar por dentro', () => {
    // Num trecho aberto a leste do nascimento: ela passa bem no meio de um círculo de luz
    const a = ground.spawn.clone();
    const light = { x: a.x + 10, z: a.z, radius: lanternConfig.lightRadius };
    lights = [light];
    mogu.place(on(a.x - 1.5, a.z));
    mogu.dish = 1;
    nagi.copy(on(a.x, a.z));
    run(1);
    let closest = Infinity;
    let walked = 0;
    run(10, () => {
      walked = Math.min(walked + 2.2 * PHYSICS_STEP, 22);
      nagi.copy(on(a.x + walked, a.z));
      closest = Math.min(closest, Math.hypot(mogu.feet.x - light.x, mogu.feet.z - light.z));
    });
    run(4);
    lights = [];
    expect(closest).toBeGreaterThan(light.radius - 0.3);
    // E chega até ela do outro lado
    expect(Math.hypot(mogu.feet.x - nagi.x, mogu.feet.z - nagi.z)).toBeLessThan(moguConfig.far + 0.6);
  });

  it('dentro da luz, ele sai dela', () => {
    const a = ground.spawn.clone();
    const light = { x: a.x, z: a.z, radius: lanternConfig.lightRadius };
    lights = [light];
    mogu.place(on(a.x + 0.5, a.z));
    nagi.copy(on(a.x + 1, a.z + 0.5));
    run(4);
    lights = [];
    expect(Math.hypot(mogu.feet.x - light.x, mogu.feet.z - light.z)).toBeGreaterThan(light.radius - 0.2);
  });
});

describe('água rasa', () => {
  it('a Nagi anda mais devagar com a água pelas coxas do que no seco', async () => {
    const sim = await PlayerSim.create({
      level: (p) => {
        const g = buildWorldGround(p);
        return { spawn: g.spawn, sync: () => {} };
      },
    });
    sim.player.waterDepthAt = depthAt;
    /** Velocidade de corrida leve (a mais alta) andando de (x, z) na direção (dx, dz), enquanto a água fica como no começo. */
    const speedAt = (x: number, z: number, dx: number, dz: number): number => {
      sim.placeAt(x, z, heightAt(x, z));
      const start = Math.max(0, depthAt(x, heightAt(x, z), z));
      sim.move(dx, -dz); // câmera em yaw 0: move(x, y) anda para (x, -y)
      let best = 0;
      sim.step(0.8);
      sim.onStep = () => {
        const f = sim.player.feet;
        if (Math.abs(depthAt(f.x, f.y, f.z) - start) < 0.15) best = Math.max(best, Math.hypot(sim.player.velocity.x, sim.player.velocity.z));
      };
      sim.step(0.4);
      sim.onStep = null;
      sim.move(0, 0);
      return best;
    };
    // Num poço do riacho do oeste a água tem a mesma fundura de ponta a ponta (0,75 m)
    const pool = WEST_STREAM_CHANNEL.pools.reduce((a, b) => (b.to - b.from > a.to - a.from ? b : a));
    const a = WEST_STREAM_CHANNEL.pointAt(pool.from + 3);
    const b = WEST_STREAM_CHANNEL.pointAt(pool.to - 2.5);
    const len = Math.hypot(b.x - a.x, b.z - a.z);
    const dry = speedAt(ground.spawn.x, ground.spawn.z, 0, -1);
    const wet = speedAt(a.x, a.z, (b.x - a.x) / len, (b.z - a.z) / len);
    expect(dry).toBeGreaterThan(playerConfig.jogSpeed * 0.9);
    expect(wet).toBeLessThan(dry * 0.8);
    expect(wet).toBeGreaterThan(dry * playerConfig.wadeSlow * 0.9);
  });
});
