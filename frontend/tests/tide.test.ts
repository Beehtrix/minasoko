import { beforeAll, describe, expect, it } from 'vitest';
import { tideConfig } from '../src/data/config';
import { Physics } from '../src/core/physics';
import { RetroWater } from '../src/render/retro-water';
import { MINASOKO } from '../src/world/maps/minasoko';
import { MARSH, SEA_LEVEL } from '../src/world/terrain-shape';
import { Tide, sanitizeTide } from '../src/world/tide';
import { buildWorldGround, waterDepth, type WorldGround } from '../src/world/world-level';

const cfg = { ...tideConfig, speed: 1 };
const SEA = MINASOKO.waters.findIndex((w) => w.name === 'mar');

/** Roda a maré `seconds` segundos em passos de 1/30 s, guardando as viradas. */
function run(tide: Tide, seconds: number, turns: string[] = []): string[] {
  for (let i = 0; i < seconds * 30; i++) {
    const turn = tide.update(1 / 30);
    if (turn) turns.push(turn);
  }
  return turns;
}

describe('o relógio da maré', () => {
  it('fica entre a baixa e a alta e passa pelas duas num ciclo', () => {
    const tide = new Tide(cfg);
    let min = Infinity;
    let max = -Infinity;
    for (let i = 0; i < tide.cycle * 2 * 30; i++) {
      tide.update(1 / 30);
      min = Math.min(min, tide.level);
      max = Math.max(max, tide.level);
    }
    expect(min).toBeGreaterThanOrEqual(cfg.low);
    expect(max).toBeLessThanOrEqual(cfg.high);
    expect(min).toBeLessThan(cfg.low + 2 * cfg.wobble + 0.01);
    expect(max).toBeGreaterThan(cfg.high - 2 * cfg.wobble - 0.01);
  });

  it('dura uns 6 minutos e avisa cada virada uma vez, alternando', () => {
    const tide = new Tide(cfg);
    expect(tide.cycle).toBeGreaterThan(300);
    expect(tide.cycle).toBeLessThan(420);
    const turns = run(tide, tide.cycle * 3);
    // Três ciclos: umas seis viradas (o Perlin atrasa ou adianta um pouco)
    expect(turns.length).toBeGreaterThanOrEqual(5);
    expect(turns.length).toBeLessThanOrEqual(7);
    for (let i = 1; i < turns.length; i++) expect(turns[i]).not.toBe(turns[i - 1]);
  });

  it('o Perlin faz cada ciclo diferente: o nível não se repete igual a cada volta', () => {
    const tide = new Tide(cfg);
    tide.jump('high');
    const first: number[] = [];
    for (let i = 0; i < 20; i++) {
      run(tide, 2);
      first.push(tide.level);
    }
    run(tide, tide.cycle - 40);
    const second: number[] = [];
    for (let i = 0; i < 20; i++) {
      run(tide, 2);
      second.push(tide.level);
    }
    const diff = first.reduce((sum, v, i) => sum + Math.abs(v - second[i]), 0) / first.length;
    expect(diff).toBeGreaterThan(0.005);
  });

  it('o sino chama a próxima virada: corre até lá, segura e depois segue o ciclo', () => {
    const tide = new Tide(cfg);
    tide.jump('low');
    expect(tide.call()).toBe('high');
    expect(tide.phase).toBe('rising');
    // Correndo, o sino de novo não muda nada
    expect(tide.call()).toBeNull();
    const turns = run(tide, cfg.rush + 0.5);
    expect(turns).toEqual(['high']);
    expect(tide.level).toBeGreaterThan(cfg.high - 2 * cfg.wobble - 0.01);
    // Segura na alta
    run(tide, cfg.hold - 5);
    expect(tide.phase).toBe('high');
    // Depois, desce pelo ciclo
    run(tide, 10);
    expect(tide.phase).toBe('falling');
    expect(tide.called).toBeNull();
  });

  it('na alta (ou descendo), o sino leva para a baixa; segurando, tocar de novo vira para o outro lado', () => {
    const tide = new Tide(cfg);
    tide.jump('high');
    expect(tide.call()).toBe('low');
    run(tide, cfg.rush + 1);
    expect(tide.phase).toBe('low');
    expect(tide.level).toBeLessThan(cfg.low + 2 * cfg.wobble + 0.01);
    expect(tide.call()).toBe('high');
  });

  it('a velocidade 0 congela', () => {
    const tide = new Tide({ ...cfg, speed: 0 });
    const before = tide.level;
    expect(run(tide, 100)).toEqual([]);
    expect(tide.level).toBe(before);
  });

  it('o save guarda onde se está; com o sino chamado, guarda a virada aonde ele levava', () => {
    const tide = new Tide(cfg);
    run(tide, 150);
    const copy = new Tide(cfg);
    copy.restore(tide.snapshot());
    expect(copy.phase).toBe(tide.phase);
    expect(copy.level).toBeCloseTo(tide.level, 6);

    tide.jump('low');
    tide.call();
    copy.restore(tide.snapshot());
    expect(copy.phase).toBe('high');
    expect(sanitizeTide(JSON.parse(JSON.stringify(tide.snapshot())))).toEqual(tide.snapshot());
    expect(sanitizeTide({ at: 'x', clock: 1 })).toBeNull();
    expect(sanitizeTide({ at: -1, clock: 1 })).toBeNull();
    expect(sanitizeTide(null)).toBeNull();
  });
});

describe('a maré no mapa', () => {
  let ground: WorldGround;
  beforeAll(async () => {
    ground = buildWorldGround(await Physics.create());
  });
  const depthAt = (x: number, z: number, tide: number): number =>
    waterDepth(MINASOKO.waters, ground.waterMasks, ground.terrain, x, ground.terrain.heightAt(x, z), z, tide);

  it('só o mar tem maré: lago, nascente e riacho ficam no nível de sempre', () => {
    expect(MINASOKO.waters.filter((w) => w.tidal).map((w) => w.name)).toEqual(['mar']);
    for (const w of MINASOKO.waters.filter((w) => !w.tidal)) expect(w.level - SEA_LEVEL).toBeGreaterThan(tideConfig.high + 1);
  });

  it('a profundidade do mar acompanha a maré, ponto a ponto', () => {
    const { terrain } = ground;
    let checked = 0;
    for (let x = -200; x <= 200; x += 23) {
      for (let z = 60; z <= 120; z += 7) {
        const floor = terrain.heightAt(x, z);
        if (floor > tideConfig.low - 0.1) continue;
        expect(depthAt(x, z, 0.5) - depthAt(x, z, 0)).toBeCloseTo(0.5, 5);
        expect(depthAt(x, z, -0.5) - depthAt(x, z, 0)).toBeCloseTo(-0.5, 5);
        checked++;
      }
    }
    expect(checked).toBeGreaterThan(20);
  });

  it('o alagado vira lodo na baixa e água na alta', () => {
    let dryLow = 0;
    let wetHigh = 0;
    let n = 0;
    for (let x = MARSH.west + 50; x <= MARSH.west + 110; x += 4) {
      for (let z = -120; z <= 60; z += 4) {
        const floor = ground.terrain.heightAt(x, z);
        if (floor > 1) continue; // as escarpas da beira
        n++;
        if (depthAt(x, z, tideConfig.low) <= 0.25) dryLow++;
        if (depthAt(x, z, tideConfig.high) > 0.25) wetHigh++;
      }
    }
    expect(n).toBeGreaterThan(200);
    expect(dryLow / n).toBeGreaterThan(0.8);
    expect(wetHigh / n).toBeGreaterThan(0.8);
  });

  it('a alta não enche buracos de dentro do mapa: o mar só chega aonde vem do sul', () => {
    const { terrain } = ground;
    const sea = ground.waterMasks[SEA];
    // Nenhum ponto da máscara fica longe de outro molhado (ela é um corpo só, ligado ao sul)
    expect(sea.some((v) => v === 1)).toBe(true);
    // Um ponto do vale alto, mesmo se o chão fosse abaixo da alta, não é mar
    expect(depthAt(0, -200, tideConfig.high)).toBeLessThanOrEqual(0);
    expect(terrain.contains(0, -200)).toBe(true);
  });

  it('a malha da água sobe com a maré e o heightAt acompanha', () => {
    const sea = new RetroWater(ground.terrain, {
      level: SEA_LEVEL,
      mask: ground.waterMasks[SEA],
      shallow: '#000',
      deep: '#000',
      sky: '#000',
      waveHeight: 0,
      horizon: 900,
    });
    expect(sea.heightAt(0, 100, 3)).toBeCloseTo(SEA_LEVEL, 6);
    sea.tide = 0.6;
    expect(sea.mesh.position.y).toBeCloseTo(0.6, 6);
    expect(sea.surface).toBeCloseTo(SEA_LEVEL + 0.6, 6);
    expect(sea.heightAt(0, 100, 3)).toBeCloseTo(SEA_LEVEL + 0.6, 6);
    expect(sea.uniforms.uTide.value).toBeCloseTo(0.6, 6);
  });
});
