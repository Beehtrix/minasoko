import { describe, expect, it } from 'vitest';
import { playerConfig } from '../src/data/config';
import { continueSpot, type Checkpoint } from '../src/player/checkpoint';
import type { WaterBody } from '../src/world/maps/map-definition';
import { MAPS } from '../src/world/maps';
import { WaterLevels } from '../src/world/water-levels';

/**
 * Continuar não põe a Nagi na água funda: o salão do chefe não vai no save (a luta recomeça no
 * tornozelo), e o lugar salvo que ficou fundo com as águas do save cede à lanterna ou à partida.
 */
const water = (name: string, level: number, control?: WaterBody['control']): WaterBody => ({
  name,
  level,
  source: { x: 0, z: 0 },
  look: {} as WaterBody['look'],
  control,
});

const WATERS: WaterBody[] = [
  water('pátio', 0, { id: 'patio', min: -1, max: 0.5, start: -1 }),
  water('salão', 1, { id: 'salao', min: 1.15, max: 2.9, start: 1.15, transient: true }),
];

describe('águas fora do save', () => {
  it('o salão do templo é marcado como transient (e só ele)', () => {
    const def = MAPS.templo;
    expect(def).toBeDefined();
    const marked = def.waters.filter((w) => w.control?.transient).map((w) => w.control!.id);
    expect(marked).toEqual(['salao']);
  });

  it('o snapshot não leva a água transient, nem a que um save antigo trazia', () => {
    const w = new WaterLevels('templo', WATERS);
    w.target('patio', 0.5, 6);
    w.target('salao', 2.9, 6);
    const snap = w.snapshot({ 'templo/salao': 2.9, 'vila/comporta': 0.2 });
    expect(snap).toEqual({ 'templo/patio': 0.5, 'vila/comporta': 0.2 });
  });

  it('restaurar ignora a água transient: ela fica no começo', () => {
    const w = new WaterLevels('templo', WATERS);
    w.restore({ 'templo/salao': 2.9, 'templo/patio': 0.5 });
    expect(w.levelOf('salao')).toBe(1.15);
    expect(w.levelOf('patio')).toBe(0.5);
  });
});

describe('onde ela aparece ao continuar', () => {
  // Um chão plano em 0 com água de 1,8 m para x < 0 e seco para x >= 0
  const world = {
    floorAt: () => 0,
    depthAt: (x: number, y: number) => (x < 0 ? Math.max(0, 1.8 - y) : 0),
  };
  const wade = playerConfig.wadeDepth;
  const spawn = { x: 50, y: 0.05, z: 50 };
  const point = (x: number, map = 'templo'): Checkpoint => ({ map, x, y: 0.05, z: 0, facing: 1 });

  it('no seco: fica onde salvou, erguida até o chão', () => {
    expect(continueSpot('templo', { x: 3, y: -2, z: 4, facing: 0.5 }, point(10), spawn, world, wade)).toEqual({ x: 3, y: 0.05, z: 4, facing: 0.5 });
  });

  it('o lugar salvo ficou fundo: vai para a lanterna do ponto de retorno', () => {
    expect(continueSpot('templo', { x: -3, y: 0.05, z: 4, facing: 0.5 }, point(10), spawn, world, wade)).toEqual({ x: 10, y: 0.05, z: 0, facing: 1 });
  });

  it('sem lanterna, de outro mapa ou também funda: vai para a partida do mapa', () => {
    const saved = { x: -3, y: 0.05, z: 4, facing: 0.5 };
    const back = { ...spawn, facing: 0.5 };
    expect(continueSpot('templo', saved, null, spawn, world, wade)).toEqual(back);
    expect(continueSpot('templo', saved, point(10, 'vila'), spawn, world, wade)).toEqual(back);
    expect(continueSpot('templo', saved, point(-10), spawn, world, wade)).toEqual(back);
  });

  it('água até o peito (wadeDepth) ainda serve', () => {
    const shallow = { floorAt: () => 0, depthAt: () => wade };
    expect(continueSpot('templo', { x: 1, y: 0, z: 1, facing: 0 }, null, spawn, shallow, wade)).toEqual({ x: 1, y: 0.05, z: 1, facing: 0 });
  });
});
