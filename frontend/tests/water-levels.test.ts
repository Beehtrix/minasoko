import { describe, expect, it } from 'vitest';
import type { WaterBody } from '../src/world/maps/map-definition';
import { WaterLevels, sanitizeWaterLevels } from '../src/world/water-levels';

/**
 * As águas controladas das dungeons (world/water-levels.ts): os sinos de comporta, a balança e o
 * chefe pedem um nível, e a água corre até ele com a curva suave da maré.
 */
const water = (name: string, level: number, control?: WaterBody['control']): WaterBody => ({
  name,
  level,
  source: { x: 0, z: 0 },
  look: {} as WaterBody['look'],
  control,
});

const TEMPLE_WATERS: WaterBody[] = [
  water('pátio', 0, { id: 'patio', min: -1, max: 0.5, start: -1 }),
  water('salão', 1, { id: 'salao', min: 1.15, max: 2.9 }),
  // Fixa: não entra no controle
  water('lago', -0.5),
];

describe('águas controladas', () => {
  it('só as águas com controle entram, cada uma no seu começo (preso aos limites)', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    expect(w.ids).toEqual(['patio', 'salao']);
    expect(w.levelOf('patio')).toBe(-1);
    // Sem `start`, vale o `level`, preso entre min e max
    expect(w.levelOf('salao')).toBe(1.15);
    expect(w.range('salao')).toEqual({ min: 1.15, max: 2.9 });
    expect(w.levelOf('lago')).toBeNaN();
    expect(w.range('lago')).toBeNull();
    expect(w.moving('lago')).toBe(false);
  });

  it('corre suave até o pedido: devagar no começo e no fim, e avisa quando chega', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    w.target('patio', 0.5, 4);
    expect(w.targetOf('patio')).toBe(0.5);
    expect(w.moving('patio')).toBe(true);
    const seen: number[] = [w.levelOf('patio')];
    let arrived: string[] = [];
    for (let i = 0; i < 40; i++) {
      arrived = w.update(0.1);
      seen.push(w.levelOf('patio'));
      if (i < 39) expect(arrived).toEqual([]);
    }
    expect(arrived).toEqual(['patio']);
    expect(w.levelOf('patio')).toBe(0.5);
    expect(w.moving('patio')).toBe(false);
    // Sempre subindo, nunca passando do pedido
    for (let i = 1; i < seen.length; i++) expect(seen[i]).toBeGreaterThanOrEqual(seen[i - 1]);
    // A curva: o primeiro e o último décimo andam menos que o do meio
    const step = (i: number): number => seen[i + 1] - seen[i];
    expect(step(0)).toBeLessThan(step(20));
    expect(step(39)).toBeLessThan(step(20));
    // A metade do tempo é a metade do caminho
    expect(seen[20]).toBeCloseTo(-0.25, 5);
    // Parada, não muda mais
    expect(w.update(1)).toEqual([]);
  });

  it('o pedido fica preso aos limites; zero segundos põe na hora', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    w.target('salao', 99, 0);
    expect(w.levelOf('salao')).toBe(2.9);
    expect(w.moving('salao')).toBe(false);
    w.set('salao', -99);
    expect(w.levelOf('salao')).toBe(1.15);
    // Água que não existe: nada acontece
    w.target('nenhuma', 1);
    expect(w.ids).toEqual(['patio', 'salao']);
  });

  it('um pedido novo no meio do caminho parte de onde a água está', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    w.target('patio', 0.5, 2);
    w.update(1);
    const mid = w.levelOf('patio');
    w.target('patio', -1, 2);
    w.update(0.01);
    expect(Math.abs(w.levelOf('patio') - mid)).toBeLessThan(0.01);
    w.update(5);
    expect(w.levelOf('patio')).toBe(-1);
  });

  it('jogo novo volta tudo ao começo', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    w.set('patio', 0.3);
    w.target('salao', 2.5, 3);
    w.reset();
    expect(w.levelOf('patio')).toBe(-1);
    expect(w.levelOf('salao')).toBe(1.15);
    expect(w.moving('salao')).toBe(false);
  });
});

describe('águas controladas no save', () => {
  it('o retrato junta os pedidos deste mapa aos de outros mapas, e uma água correndo vai como chegada', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    w.target('salao', 2, 6);
    w.update(1);
    const saved = w.snapshot({ 'outro/poça': 0.4, 'templo/patio': 7 });
    expect(saved).toEqual({ 'outro/poça': 0.4, 'templo/patio': -1, 'templo/salao': 2 });
  });

  it('volta do save sem correr, só as deste mapa, e o que não está no save fica', () => {
    const w = new WaterLevels('templo', TEMPLE_WATERS);
    w.restore({ 'templo/salao': 2.4, 'outro/patio': 0.4 });
    expect(w.levelOf('salao')).toBe(2.4);
    expect(w.moving('salao')).toBe(false);
    expect(w.levelOf('patio')).toBe(-1);
    w.restore(null);
    w.restore(undefined);
    expect(w.levelOf('salao')).toBe(2.4);
    // Fora dos limites, preso
    w.restore({ 'templo/patio': 50 });
    expect(w.levelOf('patio')).toBe(0.5);
  });

  it('de um mapa a outro e de volta, cada um acha o seu', () => {
    const temple = new WaterLevels('templo', TEMPLE_WATERS);
    temple.set('patio', 0.5);
    let saved = temple.snapshot();
    const other = new WaterLevels('cisterna', [water('poço', 0, { id: 'poco', min: -2, max: 0 })]);
    other.restore(saved);
    other.set('poco', -2);
    saved = other.snapshot(saved);
    expect(saved).toEqual({ 'templo/patio': 0.5, 'templo/salao': 1.15, 'cisterna/poco': -2 });
    const back = new WaterLevels('templo', TEMPLE_WATERS);
    back.restore(saved);
    expect(back.levelOf('patio')).toBe(0.5);
  });

  it('o save estragado vira null ou perde só o que não presta', () => {
    expect(sanitizeWaterLevels(null)).toBeNull();
    expect(sanitizeWaterLevels('x')).toBeNull();
    expect(sanitizeWaterLevels([1, 2])).toBeNull();
    expect(sanitizeWaterLevels({})).toBeNull();
    expect(sanitizeWaterLevels({ semBarra: 1, 'a/b': Number.NaN, 'a/c': 'alto', 'a/d': 5000, 'a/e': Infinity })).toBeNull();
    expect(sanitizeWaterLevels({ 'templo/patio': 0.5, lixo: 2, 'templo/salao': -1 })).toEqual({ 'templo/patio': 0.5, 'templo/salao': -1 });
    // No máximo 64
    const many = Object.fromEntries(Array.from({ length: 100 }, (_, i) => [`m/${i}`, i]));
    expect(Object.keys(sanitizeWaterLevels(many)!)).toHaveLength(64);
  });
});
