import { beforeAll, describe, expect, it } from 'vitest';
import { Physics, RAPIER } from '../src/core/physics';
import { GAME_ITEMS, type ItemDef } from '../src/data/items';
import { MAPS } from '../src/world/maps';
import { HOMURA } from '../src/world/maps/homura';
import { IWANE } from '../src/world/maps/iwane';
import { MINASOKO } from '../src/world/maps/minasoko';
import { PickupField, PickupLedger, pickupConfig, placePickups, sanitizePickups, type Pickup, type PickupDef } from '../src/world/pickups';
import { fromSite, type Site } from '../src/world/village-layout';
import { buildWorldGround, pieceHeight, waterDepth } from '../src/world/world-level';
import { addCollisionAt, glbExists, modelPath, nodeNames, readGlb, type Glb } from './support/glb';

const SITE: Site = { name: 'casa', x: 10, z: 20, yaw: 0, halfX: 4, halfZ: 4, blend: 4, pieces: [] } as unknown as Site;
const flat = (): number => 0;
const DEFS: PickupDef[] = [
  { id: 'a', item: 'onigiri', count: 1, at: { x: 0, z: 0 } },
  { id: 'b', item: 'cucumber', count: 2, at: { site: 'casa', x: 1, z: 2 }, respawn: 60 },
  { id: 'c', item: 'onigiri', count: 1, at: { site: 'sumiu', x: 0, z: 0 } },
];
const feetAt = (p: { x: number; z: number }) => ({ x: p.x, y: 0, z: p.z });
const far = { x: 500, y: 0, z: 500 };

/** Um inventário de mentira: guarda até `room` unidades no total. */
function bag(room = 99): { take: (item: string, n: number) => number; got: Record<string, number> } {
  const got: Record<string, number> = {};
  return {
    got,
    take: (item, n) => {
      const fit = Math.min(n, room);
      room -= fit;
      if (fit) got[item] = (got[item] ?? 0) + fit;
      return n - fit;
    },
  };
}

describe('itens no chão', () => {
  it('cada um vai para o seu lugar; ponto num terreno que não existe fica de fora', () => {
    const placed = placePickups('m', DEFS, [SITE], flat);
    expect(placed.map((p) => p.key)).toEqual(['m/a', 'm/b']);
    expect(placed[1]).toMatchObject({ x: 11, z: 22, count: 2, respawn: 60 });
  });

  it('passar por cima pega; longe, não', () => {
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), new PickupLedger());
    const inv = bag();
    expect(field.update(0.1, far, 0, inv.take)).toEqual([]);
    const events = field.update(0.1, { x: pickupConfig.reach - 0.1, y: 0, z: 0 }, 0, inv.take);
    expect(events).toMatchObject([{ kind: 'taken', got: 1 }]);
    expect(inv.got).toEqual({ onigiri: 1 });
    expect(field.visible(0).map((p) => p.key)).toEqual(['m/b']);
  });

  it('muito acima ou abaixo (outro andar) não pega', () => {
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), new PickupLedger());
    expect(field.update(0.1, { x: 0, y: pickupConfig.reachUp + 0.5, z: 0 }, 0, bag().take)).toEqual([]);
  });

  it('o que volta, volta inteiro depois do tempo; o que não volta, nunca mais', () => {
    const ledger = new PickupLedger();
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), ledger);
    const b = field.visible(0).find((p) => p.key === 'm/b')!;
    field.update(0.1, feetAt(b), 1000, bag().take);
    field.update(0.1, feetAt({ x: 0, z: 0 }), 1000, bag().take);
    expect(field.visible(1000 + 59_000)).toEqual([]);
    const back = field.visible(1000 + 60_000);
    expect(back.map((p) => `${p.key}:${p.count}`)).toEqual(['m/b:2']);
    expect(field.visible(1e12).map((p) => p.key)).toEqual(['m/b']); // a merenda não volta
  });

  it('mochila cheia: fica no chão e avisa, sem repetir o aviso a cada passo', () => {
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), new PickupLedger());
    const full = bag(0);
    expect(field.update(0.1, feetAt({ x: 0, z: 0 }), 0, full.take)).toMatchObject([{ kind: 'full' }]);
    expect(field.update(0.1, feetAt({ x: 0, z: 0 }), 0, full.take)).toEqual([]);
    expect(field.update(pickupConfig.fullWait, feetAt({ x: 0, z: 0 }), 0, full.take)).toMatchObject([{ kind: 'full' }]);
    expect(field.visible(0)).toHaveLength(2);
  });

  it('coube só parte: o resto continua no chão', () => {
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), new PickupLedger());
    const b = field.visible(0).find((p) => p.key === 'm/b')!;
    expect(field.update(0.1, feetAt(b), 0, bag(1).take)).toMatchObject([{ kind: 'taken', got: 1 }]);
    expect(field.visible(0).find((p) => p.key === 'm/b')?.count).toBe(1);
  });

  it('o que sobrou de uma pilha pega em parte continua sobrando depois de recarregar', () => {
    const ledger = new PickupLedger();
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), ledger);
    const b = field.visible(0).find((p) => p.key === 'm/b')!;
    field.update(0.1, feetAt(b), 0, bag(1).take);
    // Salvou e carregou: o mapa monta de novo, com o save
    const again = new PickupLedger();
    again.restore(sanitizePickups(JSON.parse(JSON.stringify(ledger.serialize()))));
    const reloaded = new PickupField('m', placePickups('m', DEFS, [SITE], flat), again);
    expect(reloaded.visible(0).find((p) => p.key === 'm/b')?.count).toBe(1);
    // Pegando o resto, o ponto some (e volta inteiro quando renascer)
    const inv = bag();
    reloaded.update(0.1, feetAt(b), 0, inv.take);
    expect(inv.got).toEqual({ cucumber: 1 });
    expect(again.leftOf('m/b')).toBeNull();
    expect(reloaded.visible(0).find((p) => p.key === 'm/b')).toBeUndefined();
  });

  it('largado no chão aparece, é pego e não vai para o save', () => {
    const ledger = new PickupLedger();
    const field = new PickupField('m', [], ledger);
    const drop = field.drop('onigiri', 3, { x: 5, y: 0, z: 5 });
    expect(field.visible(0)).toEqual([drop]);
    const inv = bag();
    field.update(pickupConfig.dropDelay, feetAt(drop), 0, inv.take);
    expect(inv.got).toEqual({ onigiri: 3 });
    expect(field.visible(0)).toEqual([]);
    expect(ledger.serialize()).toEqual({});
  });

  it('jogo novo ou continuado: o que estava largado some do chão', () => {
    const field = new PickupField('m', [], new PickupLedger());
    field.drop('onigiri', 3, { x: 5, y: 0, z: 5 });
    field.drop('cucumber', 1, { x: 9, y: 0, z: 5 });
    field.clearDropped();
    expect(field.visible(0)).toEqual([]);
  });

  it('largado em cima de outro igual vira uma pilha só', () => {
    const field = new PickupField('m', [], new PickupLedger());
    const first = field.drop('onigiri', 1, { x: 5, y: 0, z: 5 });
    const second = field.drop('onigiri', 1, { x: 5.1, y: 0, z: 5 });
    expect(second).toBe(first);
    expect(first.count).toBe(2);
  });

  it('o save guarda o que foi pego, e volta igual', () => {
    const ledger = new PickupLedger();
    const field = new PickupField('m', placePickups('m', DEFS, [SITE], flat), ledger);
    field.update(0.1, feetAt({ x: 0, z: 0 }), 500, bag().take);
    const saved = sanitizePickups(JSON.parse(JSON.stringify(ledger.serialize())))!;
    const again = new PickupLedger();
    again.restore(saved);
    expect(new PickupField('m', placePickups('m', DEFS, [SITE], flat), again).visible(500).map((p: Pickup) => p.key)).toEqual(['m/b']);
    expect(sanitizePickups({ 'm/a': -1, 'm/b': 'ontem', 'm/c': -7, 'm/d': 1e12 })).toEqual({ 'm/a': -1, 'm/d': 1e12 });
    expect(sanitizePickups([1, 2])).toBeNull();
  });
});

describe.each([MINASOKO, IWANE, HOMURA])('itens no chão de $name', (map) => {
  let placed: Pickup[];
  let depth: (x: number, y: number, z: number) => number;

  /** Quanto o que houver em (x, z) passa do chão (m), olhando de cima até a altura do alcance dela. */
  let solidAbove: (x: number, z: number) => number;
  let slopeAt: (x: number, z: number) => number;

  beforeAll(async () => {
    const physics = await Physics.create();
    const ground = buildWorldGround(physics, map);
    // As construções com a colisão de verdade (os .glb), como o world-level.ts as põe: nada no chão
    // pode ficar dentro de uma parede, de um móvel ou embaixo de uma escada
    const glbs = new Map<string, Glb | null>();
    for (const site of map.sites) {
      for (const p of site.pieces) {
        if (!glbs.has(p.model)) glbs.set(p.model, glbExists(modelPath(p.model)) ? readGlb(modelPath(p.model)) : null);
        const glb = glbs.get(p.model);
        if (!glb || !nodeNames(glb).includes(`${p.piece}_col`)) continue;
        const at = fromSite(site, p.dx ?? 0, p.dz ?? 0);
        addCollisionAt(physics, glb, p.piece, at.x, pieceHeight(ground.terrain, site, p) ?? map.siteHeight(site), at.z, site.yaw + (p.dyaw ?? 0));
      }
    }
    physics.step(1 / 60);
    const reach = pickupConfig.reachUp;
    solidAbove = (x, z) => {
      const h = ground.terrain.heightAt(x, z);
      const hit = physics.world.castRay(new RAPIER.Ray({ x, y: h + reach, z }, { x: 0, y: -1, z: 0 }), reach + 1, true);
      return hit ? reach - hit.timeOfImpact : -Infinity;
    };
    slopeAt = (x, z) => ground.terrain.slopeAt(x, z);
    depth = (x, y, z) => waterDepth(map.waters, ground.waterMasks, ground.terrain, x, y, z);
    placed = placePickups(map.id, map.pickups ?? [], map.sites, (x, z) => ground.terrain.heightAt(x, z));
  });

  it('todos têm lugar (o terreno existe), ids únicos e itens que o jogo conhece', () => {
    const defs = map.pickups ?? [];
    expect(defs.length).toBeGreaterThan(0);
    expect(placed).toHaveLength(defs.length);
    expect(new Set(defs.map((d) => d.id)).size).toBe(defs.length);
    const known = new Set(GAME_ITEMS.map((d) => d.id));
    for (const d of defs) expect(known.has(d.item)).toBe(true);
  });

  it('todos ficam no seco', () => {
    for (const p of placed) expect(depth(p.x, p.y, p.z), p.key).toBe(0);
  });

  it('todos ficam em chão livre e dá para chegar perto: fora de paredes, troncos e pedras, sem ladeira forte', () => {
    for (const p of placed) {
      expect(slopeAt(p.x, p.z), p.key).toBeLessThan(30);
      // O ponto e a volta dele (do tamanho dos pés dela): nada mais alto que um degrau
      for (const [dx, dz] of [[0, 0], [0.4, 0], [-0.4, 0], [0, 0.4], [0, -0.4]]) expect(solidAbove(p.x + dx, p.z + dz), `${p.key} ${dx} ${dz}`).toBeLessThan(0.25);
    }
  });
});

/** Todos os itens no chão de todos os mapas, com o mapa de cada um. */
const ALL = Object.values(MAPS).flatMap((map) => (map.pickups ?? []).map((def) => ({ map: map.id, def })));
const lotsOf = (item: string, map?: string) => ALL.filter((l) => l.def.item === item && (!map || l.map === map));
const itemOf = (id: string): ItemDef => GAME_ITEMS.find((d) => d.id === id)!;
/** Os mapas que não são dungeon. */
const PROVINCES = Object.values(MAPS).filter((m) => !m.dungeon).map((m) => m.id);

describe('onde as ferramentas ninja aparecem', () => {
  it('cada ponto traz de 1 até uma pilha cheia (o que vale na hora, quantos for); itens-chave vêm um só e não voltam', () => {
    for (const { map, def } of ALL) {
      const item = itemOf(def.item);
      expect(def.count, `${map}/${def.id}`).toBeGreaterThanOrEqual(1);
      // As moedas e o selo valem na hora: não ocupam pilha
      if (!item.instant) expect(def.count, `${map}/${def.id}`).toBeLessThanOrEqual(item.maxStack);
      if (item.kind === 'key') {
        expect(def.count, `${map}/${def.id}`).toBe(1);
        expect(def.respawn, `${map}/${def.id}`).toBeUndefined();
      }
    }
  });

  it('pedrinhas em montes de 3 a 5 que voltam, em todo mapa (as dungeons têm só comida)', () => {
    for (const map of PROVINCES) expect(lotsOf('pebble', map).length, map).toBeGreaterThanOrEqual(3);
    for (const { def } of lotsOf('pebble')) {
      expect(def.count).toBeGreaterThanOrEqual(3);
      expect(def.count).toBeLessThanOrEqual(5);
      expect(def.respawn).toBeGreaterThan(0);
    }
  });

  it('fumaça perto da guarda e dos portões, e estrepes em todo mapa (fora as dungeons)', () => {
    expect(lotsOf('smoke-bomb', 'minasoko').length).toBeGreaterThanOrEqual(2);
    for (const map of PROVINCES) {
      expect(lotsOf('smoke-bomb', map).length, map).toBeGreaterThanOrEqual(1);
      expect(lotsOf('makibishi', map).length, map).toBeGreaterThanOrEqual(2);
    }
    expect(lotsOf('kunai').length).toBeGreaterThanOrEqual(2);
  });

  it('os dardos de sono são raros: um lote só, de 3', () => {
    expect(lotsOf('sleep-dart').map((l) => l.def.count)).toEqual([3]);
  });

  it('o salvo-conduto aparece uma vez só, no pátio do quartel da guarda de Minasoko', () => {
    const tegata = lotsOf('tegata');
    expect(tegata).toHaveLength(1);
    expect(tegata[0].map).toBe('minasoko');
    expect(tegata[0].def.at.site).toBe('quartel da guarda');
  });

  it('a máscara Kawauso não fica no chão: cai do primeiro Kawauso derrubado', () => {
    expect(lotsOf('kawauso-mask')).toEqual([]);
  });
});
