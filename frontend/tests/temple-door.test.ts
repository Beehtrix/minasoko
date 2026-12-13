import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics, RAPIER } from '../src/core/physics';
import { gateSite } from '../src/world/gates';
import type { Gate, MapDefinition } from '../src/world/maps/map-definition';
import { TEMPLE_DOOR, TempleDoors, doorOpen, templeDoors } from '../src/world/temple-doors';
import type { SitePiece } from '../src/world/village-layout';
import { fakeFeatureContext } from './support/feature-context';

/**
 * A porta do templo como portão (world/temple-doors.ts): trancada, um colisor no vão barra a
 * passagem e o portão não deixa atravessar; com a chave as folhas giram para dentro e ela fica
 * aberta pelo registro de itens pegos (que vai no save).
 */
const LOCKED: Gate = { id: 'templo', site: 'porta', to: { map: 'templo', gate: 'entrada' }, kind: 'door', lock: { item: 'temple-key', key: 'teste/templo/porta' } };
const FREE: Gate = { id: 'saida', site: 'saída', to: { map: 'minasoko', gate: 'templo' }, kind: 'door' };

function testMap(): MapDefinition {
  return {
    id: 'teste',
    name: 'Teste',
    sites: [gateSite('porta', 0, 0, 0, 'door'), gateSite('saída', 40, 0, Math.PI / 2, 'door')],
    gates: [LOCKED, FREE],
    waters: [],
    siteHeight: () => 0.5,
  } as unknown as MapDefinition;
}

let physics: Physics;
beforeAll(async () => {
  physics = await Physics.create();
});

/** Uma porta "do .glb": as duas folhas e a fechadura, na origem da peça como o kit exporta. */
function doorModel(): THREE.Object3D {
  const holder = new THREE.Group();
  for (const name of ['temple-door_leaf_l', 'temple-door_leaf_r', 'temple-door_lock']) {
    const node = new THREE.Object3D();
    node.name = name;
    holder.add(node);
  }
  return holder;
}

/** Algo sólido atravessando o vão da porta em (0, 0), a 1 m do chão? */
function barred(): boolean {
  physics.step(1 / 60);
  return physics.world.castRay(new RAPIER.Ray({ x: 0.3, y: 1.5, z: 3 }, { x: 0, y: 0, z: -1 }), 6, true) !== null;
}

function setup() {
  const def = testMap();
  const holder = doorModel();
  const piece = def.sites[0].pieces.find((p) => p.model === 'temple-door') as SitePiece;
  const fake = fakeFeatureContext({ def, physics, objects: new Map([[piece, holder]]) });
  const doors = new TempleDoors();
  return { ...fake, def, holder, doors };
}

describe('a porta do templo no terreno do portão', () => {
  it('no lugar do torii e das lanternas, a peça temple-door; o torii continua o padrão', () => {
    expect(gateSite('a', 0, 0, 0, 'door').pieces.map((p) => p.model)).toEqual(['temple-door']);
    expect(gateSite('a', 0, 0, 0).pieces.map((p) => p.model)).toEqual(['torii', 'stone-lantern', 'stone-lantern']);
  });

  it('acha as portas do mapa, com o lugar de abrir à frente (do lado de dentro)', () => {
    const [door, free] = templeDoors(testMap());
    expect(door.gate).toBe(LOCKED);
    expect(door.y).toBe(0.5);
    expect(door.stand.x).toBeCloseTo(0, 6);
    expect(door.stand.z).toBeCloseTo(TEMPLE_DOOR.stand, 6);
    // Girado 90°: a frente olha para +x
    expect(free.stand.x).toBeCloseTo(40 + TEMPLE_DOOR.stand, 6);
  });
});

describe('a porta trancada', () => {
  it('fechada, barra o vão e o portão; sem a chave, só "Está trancada."', () => {
    const { ctx, log, feet, doors } = setup();
    doors.load(ctx);
    doors.update(ctx, 0.016);
    expect(barred()).toBe(true);
    expect(doors.gateOpen(ctx, LOCKED)).toBe(false);
    feet.set(0, 0.5, TEMPLE_DOOR.stand);
    const offer = doors.interaction(ctx)!;
    expect(offer.label).toBe('Abrir a porta');
    offer.run();
    expect(log.notes).toEqual(['Está trancada.']);
    expect(log.sounds.length).toBe(1);
    expect(log.acts).toEqual([]);
    doors.update(ctx, 0.5);
    expect(barred()).toBe(true);
    expect(doors.gateOpen(ctx, LOCKED)).toBe(false);
    doors.unload(ctx);
  });

  it('com a chave, as folhas giram para dentro, a fechadura some, o colisor sai e salva; a chave fica', () => {
    const { ctx, log, feet, ledger, inventory, doors, holder } = setup();
    doors.load(ctx);
    expect(inventory.add('temple-key', 1)).toBe(0);
    expect(inventory.has('temple-key')).toBe(true);
    feet.set(0.2, 0.5, TEMPLE_DOOR.stand + 0.3);
    doors.interaction(ctx)!.run();
    expect(log.acts).toEqual([{ gesture: 'give', held: 'temple-key' }]);
    expect(ledger.isTaken(LOCKED.lock!.key, Date.now())).toBe(true);
    expect(log.saves).toBe(1);
    expect(inventory.has('temple-key')).toBe(true);
    expect(barred()).toBe(false);
    expect(doors.gateOpen(ctx, LOCKED)).toBe(true);
    // Aberta, não oferece mais
    expect(doors.interaction(ctx)).toBeNull();

    // O tranco: no começo quase não sai do lugar
    doors.update(ctx, 0.1);
    const pivotL = holder.getObjectByName('temple-door_leaf_l-pivot')!;
    expect(Math.abs(pivotL.rotation.y)).toBeLessThan(0.1);
    for (let i = 0; i < 20; i++) doors.update(ctx, 0.1);
    expect(THREE.MathUtils.radToDeg(pivotL.rotation.y)).toBeCloseTo(TEMPLE_DOOR.open, 3);
    // As pontas das folhas (perto do meio do vão) foram para dentro: −z
    holder.updateMatrixWorld(true);
    const tipL = holder.getObjectByName('temple-door_leaf_l')!.localToWorld(new THREE.Vector3(-0.1, 1, 0));
    const tipR = holder.getObjectByName('temple-door_leaf_r')!.localToWorld(new THREE.Vector3(0.1, 1, 0));
    expect(tipL.z).toBeLessThan(-1.3);
    expect(tipR.z).toBeLessThan(-1.3);
    expect(holder.getObjectByName('temple-door_lock')!.visible).toBe(false);
    doors.unload(ctx);
  });

  it('aberta no save, continua aberta: sem colisor e sem animar', () => {
    const { ctx, ledger, doors, holder } = setup();
    doors.load(ctx);
    // O save chega depois do load, como no jogo
    ledger.claim(LOCKED.lock!.key);
    doors.update(ctx, 0.016);
    expect(barred()).toBe(false);
    expect(THREE.MathUtils.radToDeg(holder.getObjectByName('temple-door_leaf_r-pivot')!.rotation.y)).toBeCloseTo(-TEMPLE_DOOR.open, 3);
    expect(doorOpen(LOCKED, ledger)).toBe(true);
    doors.unload(ctx);
  });

  it('sem o .glb, a lógica e o colisor funcionam igual', () => {
    const def = testMap();
    const { ctx, inventory, feet } = fakeFeatureContext({ def, physics });
    const doors = new TempleDoors();
    doors.load(ctx);
    expect(barred()).toBe(true);
    inventory.add('temple-key', 1);
    feet.set(0, 0.5, TEMPLE_DOOR.stand);
    doors.interaction(ctx)!.run();
    doors.update(ctx, 2);
    expect(barred()).toBe(false);
    doors.unload(ctx);
  });

  it('fechada de novo (jogo novo, debug), o colisor volta; descarregada, ele sai do mundo', () => {
    const { ctx, ledger, doors } = setup();
    const before = physics.mark().size;
    doors.load(ctx);
    expect(physics.mark().size).toBe(before + 1);
    ledger.claim(LOCKED.lock!.key);
    doors.update(ctx, 0.016);
    expect(physics.mark().size).toBe(before);
    ledger.clear();
    doors.update(ctx, 0.016);
    expect(barred()).toBe(true);
    doors.unload(ctx);
    expect(physics.mark().size).toBe(before);
    expect(barred()).toBe(false);
  });
});

describe('a porta sem fechadura', () => {
  it('já está aberta: sem colisor, sem botão, o portão deixa passar', () => {
    const { ctx, feet, doors } = setup();
    const before = physics.mark().size;
    doors.load(ctx);
    // Só a trancada pôs colisor
    expect(physics.mark().size).toBe(before + 1);
    expect(doors.gateOpen(ctx, FREE)).toBe(true);
    const [, free] = templeDoors(testMap());
    feet.set(free.stand.x, 0.5, free.stand.z);
    expect(doors.interaction(ctx)).toBeNull();
    // Um torii (sem `kind`) também deixa
    expect(doors.gateOpen(ctx, { id: 't', site: 'x', to: { map: 'a', gate: 'b' } })).toBe(true);
    doors.unload(ctx);
  });
});
