import * as THREE from 'three';
import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import type { MapDefinition } from '../src/world/maps/map-definition';
import { TEMPLE_CHEST, TempleMechanisms } from '../src/world/temple-mechanisms';
import type { Site, SitePiece } from '../src/world/village-layout';
import { fakeFeatureContext } from './support/feature-context';

/**
 * O baú do templo e o save: o item e o baú aberto vão juntos, na hora de abrir, e não na deixa do
 * gesto. Pausar no meio do gesto (que salva) não pode gravar o baú aberto sem o item (softlock).
 */
const site = (pieces: SitePiece[]): Site => ({ name: 'câmara', x: 0, z: 0, yaw: 0, halfX: 8, halfZ: 8, blend: 4, pieces });

function testMap(): MapDefinition {
  return {
    id: 'templo',
    name: 'Templo',
    sites: [site([{ model: 'temple-ruins', piece: 'temple-chest', tag: 'baú dos sapatos' }])],
    gates: [],
    waters: [],
    mechanisms: [{ kind: 'chest', tag: 'baú dos sapatos', item: 'mizugumo', line: 'Os sapatos do clã…' }],
    siteHeight: () => 0,
  } as unknown as MapDefinition;
}

let physics: Physics;
beforeAll(async () => {
  physics = await Physics.create();
});
const mounted: (() => void)[] = [];
afterEach(() => {
  for (const out of mounted.splice(0)) out();
});

function setup() {
  const def = testMap();
  const lid = new THREE.Group();
  const node = new THREE.Object3D();
  node.name = 'temple-chest_lid';
  lid.add(node);
  const objects = new Map<SitePiece, THREE.Object3D>([[def.sites[0].pieces[0], lid]]);
  const fake = fakeFeatureContext({ def, physics, objects });
  // O gesto espera a deixa, como no jogo: o efeito só roda quando o teste mandar
  const pending: (() => void)[] = [];
  fake.ctx.nagiAct = (_gesture, _target, effect) => void pending.push(effect);
  // O que cada save gravaria: o baú aberto e o item na mochila, naquele instante
  const saved: { open: boolean; item: number }[] = [];
  fake.ctx.save = () => void saved.push({ open: fake.ledger.isTaken('templo/baú dos sapatos', Date.now()), item: fake.inventory.count('mizugumo') });
  const mech = new TempleMechanisms();
  mech.load(fake.ctx);
  mounted.push(() => mech.unload(fake.ctx));
  return { ...fake, mech, pending, saved };
}

describe('o baú do templo e o save', () => {
  it('abrir já guarda o item e salva; o gesto só mostra (pausar no meio não perde nada)', () => {
    const { ctx, feet, inventory, ledger, mech, pending, saved, log } = setup();
    feet.set(0, 0, TEMPLE_CHEST.stand);
    mech.interaction(ctx)!.run();
    // Antes da deixa do gesto: o baú aberto e o item já na mochila, e o save já com os dois
    expect(ledger.isTaken('templo/baú dos sapatos', Date.now())).toBe(true);
    expect(inventory.count('mizugumo')).toBe(1);
    expect(saved).toEqual([{ open: true, item: 1 }]);
    // Pausar agora salvaria isto mesmo: nunca o baú aberto sem o item
    ctx.save();
    expect(saved.every((s) => s.open === s.item > 0)).toBe(true);
    // A deixa: só o aviso e a fala, sem dar o item de novo nem salvar outra vez
    expect(pending).toHaveLength(1);
    pending.splice(0).forEach((fx) => fx());
    expect(inventory.count('mizugumo')).toBe(1);
    expect(log.notes).toEqual(['+1 Sapatos mizugumo']);
    expect(log.lines).toEqual(['Os sapatos do clã…']);
    expect(saved).toHaveLength(2);
  });
});
