import { describe, expect, it } from 'vitest';
import { OBJECTIVES } from '../src/story/objectives';
import { objectiveTarget, routeTo } from '../src/ui/waypoint';
import { gateSiteOf } from '../src/world/gates';
import { MAPS } from '../src/world/maps';

const mapOf = (id: string) => MAPS[id];
const name = (id: string): string | undefined => MAPS[id]?.name;
const gateTo = (from: string, to: string) => {
  const def = MAPS[from];
  return gateSiteOf(def, def.gates.find((g) => g.to.map === to)!);
};

describe('rumo entre mapas sem portão direto', () => {
  const toIwane = OBJECTIVES.find((o) => o.id === 'iwane')!;

  it('do templo, depois do Abade, o rumo para Iwane é a porta de saída para Minasoko', () => {
    const door = gateTo('templo', 'minasoko');
    expect(objectiveTarget(MAPS.templo, toIwane, mapOf)).toEqual({ x: door.x, z: door.z, via: MAPS.minasoko.name });
  });

  it('de Minasoko, o mesmo objetivo aponta para o portão de Iwane', () => {
    const gate = gateTo('minasoko', 'iwane');
    expect(objectiveTarget(MAPS.minasoko, toIwane, mapOf)).toEqual({ x: gate.x, z: gate.z, via: 'Iwane' });
  });

  it('com portão direto, vale ele; de longe, o primeiro do caminho mais curto', () => {
    const toMinasoko = gateTo('iwane', 'minasoko');
    expect(routeTo(MAPS.iwane, 'minasoko', { x: 0, z: 0 }, name)).toMatchObject({ x: toMinasoko.x, z: toMinasoko.z });
    // Homura → templo: Homura → Iwane → Minasoko → templo
    const south = gateTo('homura', 'iwane');
    expect(routeTo(MAPS.homura, 'templo', { x: 0, z: 0 }, name)).toEqual({ x: south.x, z: south.z, via: 'Iwane' });
    // Templo → Homura: sai pela porta
    const door = gateTo('templo', 'minasoko');
    expect(routeTo(MAPS.templo, 'homura', null, name)).toMatchObject({ x: door.x, z: door.z });
    expect(routeTo(MAPS.templo, 'nenhum', { x: 0, z: 0 }, name)).toBeNull();
  });
});
