import * as THREE from 'three';
import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { Physics, RAPIER } from '../src/core/physics';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import type { MechanismDef } from '../src/world/mechanism-defs';
import { SLUICE_BALANCE, SLUICE_GATE, SUNKEN_BELL, TEMPLE_CHEST, TempleMechanisms, forgetKey, nextBellLevel, placeMechanisms } from '../src/world/temple-mechanisms';
import { PickupLedger } from '../src/world/pickups';
import type { Site, SitePiece } from '../src/world/village-layout';
import { fakeFeatureContext } from './support/feature-context';

/**
 * Os mecanismos do templo (world/temple-mechanisms.ts): o sino de comporta cicla a água, a
 * balança junta os despejos do Mogu e abre a comporta, e o baú dá o item uma vez.
 */
const water = (name: string, control: WaterBody['control']): WaterBody => ({ name, level: 0, source: { x: 0, z: 0 }, look: {} as WaterBody['look'], control });

const site = (name: string, x: number, pieces: SitePiece[]): Site => ({ name, x, z: 0, yaw: 0, halfX: 8, halfZ: 8, blend: 4, pieces });

const MECHANISMS: MechanismDef[] = [
  { kind: 'sluice-bell', tag: 'sino do átrio', water: 'patio', levels: [-1, 0.5], rush: 4 },
  { kind: 'balance', tag: 'balança', needs: 1, opens: 'comporta', water: 'claustro-baixo', to: -2, rush: 3 },
  { kind: 'sluice-gate', tag: 'comporta' },
  { kind: 'chest', tag: 'baú dos sapatos', item: 'mizugumo', line: 'Os sapatos do clã…' },
  { kind: 'chest', tag: 'baú do fundo', item: 'temple-key', dry: 0.2 },
];

function testMap(): MapDefinition {
  return {
    id: 'templo',
    name: 'Templo',
    sites: [
      site('átrio', 0, [{ model: 'sunken-bell', piece: 'sunken-bell', tag: 'sino do átrio' }]),
      site('sala', 30, [
        { model: 'sluice-balance', piece: 'sluice-balance', dx: -3, tag: 'balança' },
        { model: 'sluice-balance', piece: 'sluice-gate', dx: 3, tag: 'comporta' },
      ]),
      site('câmara', 60, [
        { model: 'temple-ruins', piece: 'temple-chest', tag: 'baú dos sapatos' },
        { model: 'temple-ruins', piece: 'temple-chest', dx: 5, tag: 'baú do fundo' },
      ]),
    ],
    gates: [],
    waters: [water('pátio', { id: 'patio', min: -1, max: 0.5, start: -1 }), water('claustro', { id: 'claustro-baixo', min: -2, max: 0, start: 0 })],
    mechanisms: MECHANISMS,
    siteHeight: () => 0,
  } as unknown as MapDefinition;
}

let physics: Physics;
beforeAll(async () => {
  physics = await Physics.create();
});
/** O que cada teste montou sai da física no fim (um colisor esquecido barraria o teste seguinte). */
const mounted: (() => void)[] = [];
afterEach(() => {
  for (const out of mounted.splice(0)) out();
});

/** Uma peça "do .glb" com estes nós soltos na origem. */
function model(...names: string[]): THREE.Object3D {
  const holder = new THREE.Group();
  for (const name of names) {
    const node = new THREE.Object3D();
    node.name = name;
    holder.add(node);
  }
  return holder;
}

function setup(opts: { ledger?: PickupLedger; depth?: number } = {}) {
  const def = testMap();
  const pieceOf = (tag: string): SitePiece => def.sites.flatMap((s) => s.pieces).find((p) => p.tag === tag)!;
  const holders = {
    bell: model('sunken-bell_striker', 'sunken-bell_bell'),
    balance: model('sluice-balance_beam'),
    gate: model('sluice-gate_panel'),
    chest: model('temple-chest_lid'),
  };
  const objects = new Map<SitePiece, THREE.Object3D>([
    [pieceOf('sino do átrio'), holders.bell],
    [pieceOf('balança'), holders.balance],
    [pieceOf('comporta'), holders.gate],
    [pieceOf('baú dos sapatos'), holders.chest],
  ]);
  const fake = fakeFeatureContext({ def, physics, objects, depthAt: () => opts.depth ?? 0 });
  if (opts.ledger) fake.ledger.restore(opts.ledger.serialize());
  const mech = new TempleMechanisms();
  mech.load(fake.ctx);
  mounted.push(() => mech.unload(fake.ctx));
  return { ...fake, def, holders, mech };
}

/** A comporta (em x = 33) barra o vão? */
function gateBarred(): boolean {
  physics.step(1 / 60);
  return physics.world.castRay(new RAPIER.Ray({ x: 33.4, y: 1.2, z: 3 }, { x: 0, y: 0, z: -1 }), 6, true) !== null;
}

describe('os mecanismos no mapa', () => {
  it('cada um acha a sua peça pelo tag, com a chave mapa/tag', () => {
    const placed = placeMechanisms(testMap());
    expect(placed.map((m) => m.key)).toEqual(['templo/sino do átrio', 'templo/balança', 'templo/comporta', 'templo/baú dos sapatos', 'templo/baú do fundo']);
    expect(placed[1].x).toBe(27);
    expect(placed[2].x).toBe(33);
  });

  it('um tag sem peça fica de fora, sem derrubar o resto', () => {
    const def: MapDefinition = { ...testMap(), mechanisms: [...MECHANISMS, { kind: 'sluice-gate', tag: 'sumiu' }] };
    const warn = console.warn;
    console.warn = () => {};
    try {
      expect(placeMechanisms(def)).toHaveLength(MECHANISMS.length);
    } finally {
      console.warn = warn;
    }
  });
});

describe('o sino de comporta', () => {
  it('o ciclo dos níveis: o próximo depois do mais perto, dando a volta', () => {
    expect(nextBellLevel([-1, 0.5], -1)).toBe(0.5);
    expect(nextBellLevel([-1, 0.5], 0.5)).toBe(-1);
    expect(nextBellLevel([-1, 0, 0.5], 0.1)).toBe(0.5);
    expect(nextBellLevel([-1, 0, 0.5], 0.45)).toBe(-1);
    expect(nextBellLevel([], 3)).toBe(3);
  });

  it('tocar faz a água ir ao próximo nível; não toca de novo com a água correndo ou o sino balançando', () => {
    const { ctx, log, feet, waters, mech, holders } = setup();
    feet.set(0, 0, SUNKEN_BELL.stand);
    const offer = mech.interaction(ctx)!;
    expect(offer.label).toBe('Tocar o sino');
    offer.run();
    expect(log.acts[0].gesture).toBe('ring');
    expect(log.shots).toHaveLength(1);
    expect(waters.targetOf('patio')).toBe(0.5);
    expect(waters.moving('patio')).toBe(true);
    expect(mech.interaction(ctx)).toBeNull();
    // O tronco e o sino balançam
    mech.update(ctx, 1.0);
    expect(holders.bell.getObjectByName('sunken-bell_bell-pivot')!.rotation.x).not.toBe(0);
    // A água chega, mas o sino ainda balança
    waters.update(5);
    expect(waters.levelOf('patio')).toBe(0.5);
    expect(mech.interaction(ctx)).toBeNull();
    for (let t = 0; t < SUNKEN_BELL.swing + 0.5; t += 0.5) mech.update(ctx, 0.5);
    expect(holders.bell.getObjectByName('sunken-bell_striker-pivot')!.rotation.x).toBe(0);
    // De novo: volta ao primeiro
    mech.interaction(ctx)!.run();
    expect(waters.targetOf('patio')).toBe(-1);
  });

  it('longe do lugar de bater, não oferece', () => {
    const { ctx, feet, mech } = setup();
    feet.set(0, 0, SUNKEN_BELL.stand + SUNKEN_BELL.reach + 0.5);
    expect(mech.interaction(ctx)).toBeNull();
  });
});

describe('a balança do recipiente', () => {
  const near = new THREE.Vector3(27, 0, SLUICE_BALANCE.basin.z + 0.8);

  it('longe do recipiente, o despejo não conta', () => {
    const { ctx, mech } = setup();
    mech.moguSpill(ctx, new THREE.Vector3(27, 0, SLUICE_BALANCE.basin.z + SLUICE_BALANCE.reach + 0.5), 1);
    expect(mech.fillOf(ctx, 'balança')).toBe(0);
  });

  it('junta os despejos (o recipiente desce um pouco a cada um) e, cheia, abre a comporta e escoa a água', () => {
    const { ctx, log, ledger, waters, mech, holders } = setup();
    mech.update(ctx, 0.016);
    expect(gateBarred()).toBe(true);
    const beam = holders.balance.getObjectByName('sluice-balance_beam-pivot')!;
    let last = beam.rotation.x;
    for (let i = 0; i < 3; i++) {
      mech.moguSpill(ctx, near, 0.25);
      for (let k = 0; k < 30; k++) mech.update(ctx, 0.1);
      expect(beam.rotation.x).toBeGreaterThan(last + 0.01);
      last = beam.rotation.x;
    }
    expect(mech.fillOf(ctx, 'balança')).toBeCloseTo(0.75, 9);
    expect(log.lines).toEqual([SLUICE_BALANCE.partialLine, SLUICE_BALANCE.partialLine, SLUICE_BALANCE.partialLine]);
    // Ainda não abriu
    expect(ledger.isTaken('templo/comporta', Date.now())).toBe(false);
    expect(gateBarred()).toBe(true);
    expect(THREE.MathUtils.radToDeg(last)).toBeLessThan(SLUICE_BALANCE.tilt * SLUICE_BALANCE.partial + 0.01);

    // O último despejo enche
    mech.moguSpill(ctx, near, 0.25);
    expect(log.lines.at(-1)).toBe(SLUICE_BALANCE.fullLine);
    expect(ledger.isTaken('templo/balança', Date.now())).toBe(true);
    expect(ledger.isTaken('templo/comporta', Date.now())).toBe(true);
    expect(waters.targetOf('claustro-baixo')).toBe(-2);
    expect(log.saves).toBe(1);
    expect(log.shots).toEqual(['pulley']);
    // A tábua sobe em 2 s; no começo o vão ainda está fechado
    mech.update(ctx, 0.1);
    const panel = holders.gate.getObjectByName('sluice-gate_panel')!;
    expect(panel.position.y).toBeLessThan(0.1);
    expect(gateBarred()).toBe(true);
    for (let k = 0; k < 30; k++) mech.update(ctx, 0.1);
    expect(panel.position.y).toBeCloseTo(SLUICE_GATE.rise, 6);
    expect(gateBarred()).toBe(false);
    expect(THREE.MathUtils.radToDeg(beam.rotation.x)).toBeCloseTo(SLUICE_BALANCE.tilt, 1);
    // Cheia, despejar mais não faz nada
    mech.moguSpill(ctx, near, 1);
    expect(log.saves).toBe(1);
    mech.unload(ctx);
  });

  it('um prato inteiro (a reverência funda) enche de uma vez', () => {
    const { ctx, ledger, mech } = setup();
    mech.moguSpill(ctx, near, 1);
    expect(ledger.isTaken('templo/comporta', Date.now())).toBe(true);
    mech.unload(ctx);
  });

  it('jogo novo esquece o despejado; cheia no save, a comporta já aparece aberta e sem colisor', () => {
    const first = setup();
    first.mech.moguSpill(first.ctx, near, 0.5);
    expect(first.mech.fillOf(first.ctx, 'balança')).toBe(0.5);
    first.mech.reset();
    expect(first.mech.fillOf(first.ctx, 'balança')).toBe(0);
    first.mech.unload(first.ctx);

    const saved = new PickupLedger();
    saved.claim('templo/balança');
    saved.claim('templo/comporta');
    const { ctx, mech, holders } = setup({ ledger: saved });
    mech.update(ctx, 0.016);
    expect(holders.gate.getObjectByName('sluice-gate_panel')!.position.y).toBeCloseTo(SLUICE_GATE.rise, 6);
    expect(gateBarred()).toBe(false);
    expect(mech.fillOf(ctx, 'balança')).toBe(1);
    mech.unload(ctx);
  });

  it('resetar o mapa (debug) fecha a comporta de novo e devolve as águas ao começo', () => {
    const { ctx, ledger, waters, mech } = setup();
    mech.moguSpill(ctx, near, 1);
    mech.update(ctx, 5);
    expect(gateBarred()).toBe(false);
    mech.resetMap(ctx);
    mech.update(ctx, 0.016);
    expect(ledger.isTaken('templo/comporta', Date.now())).toBe(false);
    expect(gateBarred()).toBe(true);
    expect(waters.levelOf('claustro-baixo')).toBe(0);
    mech.unload(ctx);
    expect(gateBarred()).toBe(false);
  });
});

describe('o baú', () => {
  it('dá o item uma vez, com a fala, e fica aberto', () => {
    const { ctx, log, feet, inventory, ledger, mech, holders } = setup();
    feet.set(60, 0, TEMPLE_CHEST.stand);
    const offer = mech.interaction(ctx)!;
    expect(offer.label).toBe('Abrir o baú');
    offer.run();
    expect(log.acts).toEqual([{ gesture: 'pickup', held: 'mizugumo' }]);
    expect(inventory.count('mizugumo')).toBe(1);
    expect(log.notes).toEqual(['+1 Sapatos mizugumo']);
    expect(log.lines).toEqual(['Os sapatos do clã…']);
    expect(ledger.isTaken('templo/baú dos sapatos', Date.now())).toBe(true);
    expect(log.saves).toBe(1);
    expect(mech.interaction(ctx)).toBeNull();
    for (let k = 0; k < 20; k++) mech.update(ctx, 0.1);
    expect(THREE.MathUtils.radToDeg(holders.chest.getObjectByName('temple-chest_lid-pivot')!.rotation.x)).toBeCloseTo(TEMPLE_CHEST.open, 3);
    // Montado de novo com o save: aberto, sem oferecer
    mech.unload(ctx);
    mech.load(ctx);
    mech.update(ctx, 0.016);
    expect(mech.interaction(ctx)).toBeNull();
    expect(inventory.count('mizugumo')).toBe(1);
    mech.unload(ctx);
  });

  it('com `dry`, debaixo d\'água a tampa não cede; seco, abre', () => {
    const wet = setup({ depth: 0.6 });
    wet.feet.set(65, 0, TEMPLE_CHEST.stand);
    wet.mech.interaction(wet.ctx)!.run();
    expect(wet.log.notes).toEqual(["A tampa não cede debaixo d'água."]);
    expect(wet.ledger.isTaken('templo/baú do fundo', Date.now())).toBe(false);
    expect(wet.inventory.has('temple-key')).toBe(false);
    wet.mech.unload(wet.ctx);

    const dry = setup({ depth: 0.1 });
    dry.feet.set(65, 0, TEMPLE_CHEST.stand);
    dry.mech.interaction(dry.ctx)!.run();
    expect(dry.inventory.has('temple-key')).toBe(true);
    dry.mech.unload(dry.ctx);
  });
});

describe('o registro', () => {
  it('esquecer uma chave tira só ela', () => {
    const ledger = new PickupLedger();
    ledger.claim('a/b');
    ledger.claim('a/c');
    forgetKey(ledger, 'a/b');
    forgetKey(ledger, 'nada');
    expect(ledger.isTaken('a/b', 0)).toBe(false);
    expect(ledger.isTaken('a/c', 0)).toBe(true);
  });
});
