import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Loop, TimeWarp } from '../src/core/loop';
import { defenseConfig } from '../src/data/config';
import { ClashFx } from '../src/render/clash-fx';
import { postureBarConfig, postureLook } from '../src/ui/posture-bar';

const { slowScale, slowTime, slowEase } = defenseConfig;

describe('a câmera lenta da esquiva perfeita', () => {
  it('fica lenta por slowTime s reais e volta a 1 suave em slowEase', () => {
    const w = new TimeWarp();
    expect(w.scale).toBe(1);
    w.slow(slowScale, slowTime, slowEase);
    expect(w.scale).toBe(slowScale);
    expect(w.active).toBe(true);
    // Ainda lenta logo antes do fim
    w.update(slowTime - 0.01);
    expect(w.scale).toBe(slowScale);
    // Voltando: sempre subindo, sem passar de 1
    let last = w.scale;
    for (let t = 0; t < slowEase + 0.05; t += 0.01) {
      w.update(0.01);
      expect(w.scale).toBeGreaterThanOrEqual(last - 1e-9);
      expect(w.scale).toBeLessThanOrEqual(1);
      last = w.scale;
    }
    expect(w.scale).toBe(1);
    expect(w.active).toBe(false);
  });

  it('uma nova por cima recomeça e fica com a mais lenta', () => {
    const w = new TimeWarp();
    w.slow(0.3, 0.5, 0.2);
    w.update(0.4);
    w.slow(0.6, 0.5, 0.2);
    expect(w.scale).toBeCloseTo(0.3);
    w.update(0.4);
    expect(w.scale).toBeCloseTo(0.3);
    w.reset();
    expect(w.scale).toBe(1);
  });
});

describe('o Loop com a câmera lenta', () => {
  const STEP = 1 / 60;
  let steps = 0;
  let rendered: { frameDt: number; realDt: number }[] = [];
  let paused = false;
  const make = (): Loop =>
    new Loop(
      STEP,
      () => steps++,
      (_alpha, frameDt, realDt) => rendered.push({ frameDt, realDt }),
      () => {},
      { frozen: () => paused },
    );
  beforeEach(() => {
    steps = 0;
    rendered = [];
    paused = false;
  });
  afterEach(() => vi.restoreAllMocks());

  it('a física e o render andam no tempo escalado; o tempo real segue inteiro', () => {
    const loop = make();
    for (let i = 0; i < 60; i++) loop.frame(STEP);
    expect(steps).toBeGreaterThanOrEqual(59);
    expect(steps).toBeLessThanOrEqual(60);
    steps = 0;
    loop.warp.slow(0.5, 10, 0);
    for (let i = 0; i < 60; i++) loop.frame(STEP);
    // Meio segundo de mundo num segundo de verdade
    expect(steps).toBeGreaterThanOrEqual(29);
    expect(steps).toBeLessThanOrEqual(31);
    const r = rendered[rendered.length - 1];
    expect(r.frameDt).toBeCloseTo(STEP * 0.5);
    expect(r.realDt).toBeCloseTo(STEP);
  });

  it('pausado, a câmera lenta não gasta o tempo dela', () => {
    const loop = make();
    loop.warp.slow(slowScale, slowTime, slowEase);
    paused = true;
    for (let i = 0; i < 120; i++) loop.frame(STEP);
    expect(loop.warp.scale).toBe(slowScale);
    paused = false;
    for (let i = 0; i < Math.ceil(((slowTime + slowEase) / STEP) * 1.05) + 2; i++) loop.frame(STEP);
    expect(loop.warp.scale).toBe(1);
  });
});

describe('o traço da postura', () => {
  it('some vazio, aparece com postura, vermelho perto de quebrar, cheio quebrada', () => {
    expect(postureLook(0, false).visible).toBe(false);
    expect(postureLook(0.3, false)).toEqual({ visible: true, danger: false, broken: false, fill: 0.3 });
    expect(postureLook(postureBarConfig.danger, false).danger).toBe(true);
    expect(postureLook(0.2, true)).toEqual({ visible: true, danger: false, broken: true, fill: 1 });
    expect(postureLook(1.4, false).fill).toBe(1);
  });
});

describe('as faíscas do aço', () => {
  it('o aparo solta mais faíscas e o clarão; o bloqueio, poucas e sem clarão; tudo apaga', () => {
    const fx = new ClashFx();
    fx.clash(0, 1, 0, 1, 0, false);
    const block = fx.alive;
    expect(block).toBeGreaterThan(0);
    expect(fx.flashing).toBe(false);
    fx.clear();
    fx.clash(0, 1, 0, 1, 0, true);
    expect(fx.alive).toBeGreaterThan(block);
    expect(fx.flashing).toBe(true);
    const camera = { fov: 60 } as unknown as import('three').PerspectiveCamera;
    for (let i = 0; i < 60; i++) fx.update(1 / 60, camera, 720);
    expect(fx.alive).toBe(0);
    expect(fx.flashing).toBe(false);
  });
});
