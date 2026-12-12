import { describe, expect, it } from 'vitest';
import { CheckpointTracker, checkpointConfig, lanternKey, sanitizeCheckpoint } from '../src/player/checkpoint';
import type { Lantern } from '../src/world/lanterns';
import { MAPS } from '../src/world/maps';

const known = (id: string): boolean => id in MAPS;

function lantern(x: number, z: number, over: Partial<Lantern> = {}): Lantern {
  return { kind: 'stone', yaw: 0, x, y: 1.3, z, ground: 0, lit: true, ...over };
}

const stand = (x: number, z: number) => ({ x, y: 0.05, z });

describe('ponto de retorno nas lanternas', () => {
  it('sem lanterna nenhuma, não há ponto (vale a partida do mapa)', () => {
    expect(new CheckpointTracker().current).toBeNull();
  });

  it('passar perto de uma lanterna de pedra acesa guarda onde a Nagi pisava', () => {
    const t = new CheckpointTracker();
    const list = [lantern(10, 10)];
    expect(t.update('minasoko', list, { x: 0, z: 0 }, stand(0, 0), 0)).toBe(false);
    expect(t.update('minasoko', list, { x: 10 + checkpointConfig.touchReach - 0.1, z: 10 }, stand(12, 10), 1.5)).toBe(true);
    expect(t.current).toEqual({ map: 'minasoko', x: 12, y: 0.05, z: 10, facing: 1.5 });
  });

  it('a mesma lanterna não avisa de novo; outra lanterna troca o ponto', () => {
    const t = new CheckpointTracker();
    const list = [lantern(0, 0), lantern(40, 0)];
    expect(t.update('minasoko', list, { x: 1, z: 0 }, stand(1, 0), 0)).toBe(true);
    expect(t.update('minasoko', list, { x: 2, z: 0 }, stand(2, 0), 0)).toBe(false);
    expect(t.current?.x).toBe(1);
    expect(t.update('minasoko', list, { x: 39, z: 0 }, stand(39, 0), 0)).toBe(true);
    expect(t.current?.x).toBe(39);
  });

  it('lanterna apagada ou de papel não vale só de passar perto', () => {
    const t = new CheckpointTracker();
    expect(t.update('minasoko', [lantern(0, 0, { lit: false }), lantern(1, 0, { kind: 'paper' })], { x: 0, z: 0 }, stand(0, 0), 0)).toBe(false);
    expect(t.current).toBeNull();
  });

  it('acender uma lanterna faz dela o ponto de retorno', () => {
    const t = new CheckpointTracker();
    expect(t.kindled('iwane', lantern(5, 5), stand(4, 5), 2)).toBe(true);
    expect(t.current).toEqual({ map: 'iwane', x: 4, y: 0.05, z: 5, facing: 2 });
  });

  it('a mesma posição em mapas diferentes é outra lanterna', () => {
    expect(lanternKey('minasoko', lantern(3, 4))).not.toBe(lanternKey('iwane', lantern(3, 4)));
  });

  it('jogo novo apaga o ponto; continuar volta ao salvo', () => {
    const t = new CheckpointTracker();
    t.kindled('minasoko', lantern(0, 0), stand(0, 0), 0);
    t.reset();
    expect(t.current).toBeNull();
    const saved = { map: 'iwane', x: 1, y: 2, z: 3, facing: 0.5 };
    t.restore(saved);
    expect(t.current).toEqual(saved);
  });

  it('continuando o jogo ao lado da lanterna salva, ela não avisa de novo; outra lanterna avisa', () => {
    const t = new CheckpointTracker();
    const list = [lantern(10, 10), lantern(60, 10)];
    t.restore({ map: 'minasoko', x: 12, y: 0.05, z: 10, facing: 0 });
    expect(t.update('minasoko', list, { x: 11, z: 10 }, stand(11, 10), 0)).toBe(false);
    expect(t.current?.x).toBe(12);
    expect(t.update('minasoko', list, { x: 59, z: 10 }, stand(59, 10), 0)).toBe(true);
    expect(t.current?.x).toBe(59);
  });

  it('do save: mapa desconhecido, coordenada absurda ou lixo viram nada', () => {
    const ok = { map: 'minasoko', x: 1, y: 2, z: 3, facing: 0.4 };
    expect(sanitizeCheckpoint(ok, known)).toEqual(ok);
    expect(sanitizeCheckpoint({ ...ok, facing: 'norte' }, known)?.facing).toBe(0);
    for (const bad of [{ ...ok, map: 'atlantida' }, { ...ok, y: Number.NaN }, { ...ok, x: 1e9 }, 'lanterna', null]) {
      expect(sanitizeCheckpoint(bad, known)).toBeNull();
    }
  });
});
