import { describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { abbotConfig as cfg, enemyConfig } from '../src/data/config';
import { Abbot } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe, type ShadeSpawner } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * Os funayūrei do Abade que caem (golpe final, dardo de sono, afundar): saem da conta na hora (o
 * diretor chama outro no próximo sino), mas só saem do mapa depois de `shadeLinger` s, para a queda
 * aparecer. O reset (e os três sinos) tira todos na hora, de pé ou caídos. Mesmo salão mínimo de
 * abbot.test.ts, com um spawner falso.
 */
const FLOOR = 1;
const DT = 1 / 60;

const site = {
  name: HALL.site,
  x: 0,
  z: 0,
  yaw: 0,
  halfX: 12,
  halfZ: 9.5,
  blend: 1,
  height: FLOOR,
  pieces: [
    { model: 'temple-hall', piece: 'temple-hall' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: -11, dz: -1.5, dyaw: Math.PI / 2, tag: 'sino lateral 1' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 11, dz: -1.5, dyaw: -Math.PI / 2, tag: 'sino lateral 2' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 9, dz: -8, tag: 'sino lateral 3' },
  ],
} as unknown as Site;

const salao: WaterBody = {
  name: 'salão',
  level: FLOOR + cfg.water.ankle,
  source: { x: 0, z: 0 },
  look: {} as WaterBody['look'],
  control: { id: HALL.water, min: FLOOR + cfg.water.ankle, max: FLOOR + cfg.water.deep },
};

const def = { id: 'templo', sites: [site], waters: [salao], siteHeight: () => FLOOR } as unknown as MapDefinition;

type Shade = { alive: boolean };

function setup() {
  const waters = new WaterLevels('templo', def.waters);
  const abbot = new Abbot(null, null);
  /** Os que estão no mapa (postos e ainda não tirados). */
  const onMap: Shade[] = [];
  const spawner: ShadeSpawner = {
    spawn: () => {
      const s = { alive: true };
      onMap.push(s);
      return s;
    },
    remove: (s) => {
      const i = onMap.indexOf(s as Shade);
      if (i >= 0) onMap.splice(i, 1);
    },
    alive: (s) => (s as Shade).alive,
  };
  const director = new BossDirector(findArena(def)!, abbot, { waters, ledger: new PickupLedger(), groundAt: () => FLOOR, shades: spawner, random: () => 0.5 });
  return { waters, abbot, director, onMap };
}

type Fight = ReturnType<typeof setup>;

const nagi: BossFoe = { x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true };

function run(f: Fight, seconds: number): void {
  for (let t = 0; t < seconds; t += DT) {
    f.director.fixedUpdate(DT, nagi);
    f.waters.update(DT);
  }
}

const hit: Hit = { damage: 999, dirX: 0, dirZ: -1, knockback: 9, lift: 0.5, finisher: true, x: 0, y: FLOOR + 1, z: 0, attack: 'slash1' };

/** Até a fase 2 com o sino das costas tocado: os funayūrei chamados. */
function toFlood(f: Fight): void {
  run(f, cfg.intro + 0.1);
  expect(f.director.stage).toBe('fight');
  f.abbot.takeHit(hit);
  for (let t = 0; t < 30 && f.waters.targetOf(HALL.water) !== FLOOR + cfg.water.waist; t += DT) run(f, DT);
  expect(f.onMap).toHaveLength(cfg.shades);
}

describe('os funayūrei do Abade que caem', () => {
  it('o derrubado sai da conta na hora, mas fica no mapa até a queda acabar', () => {
    const f = setup();
    toFlood(f);
    const down = f.onMap[0];
    down.alive = false;
    run(f, DT);
    // Fora da conta: o diretor já não o conta de pé
    expect(f.director.shadeCount).toBe(cfg.shades - 1);
    // Mas ainda no mapa (a queda aparece)
    expect(f.onMap).toContain(down);
    run(f, cfg.shadeLinger - 0.1);
    expect(f.onMap).toContain(down);
    run(f, 0.2);
    expect(f.onMap).not.toContain(down);
    expect(f.onMap).toHaveLength(cfg.shades - 1);
  });

  it('some de vez mesmo se levantar antes do tempo (não volta para a conta)', () => {
    const f = setup();
    toFlood(f);
    const down = f.onMap[0];
    down.alive = false;
    run(f, DT);
    down.alive = true;
    run(f, cfg.shadeLinger + 0.1);
    expect(f.onMap).not.toContain(down);
    expect(f.director.shadeCount).toBe(cfg.shades - 1);
  });

  it('a queda acaba antes de o afundado voltar ao posto (sunkTime - 1,2 s)', () => {
    expect(cfg.shadeLinger).toBeLessThan(enemyConfig.sunkTime - 1.2);
    expect(cfg.shadeLinger).toBeGreaterThan(enemyConfig.fallTime);
    expect(cfg.shadeLinger).toBeLessThan(enemyConfig.wakeAfter);
  });

  it('os três sinos tiram na hora os de pé e os caídos', () => {
    const f = setup();
    toFlood(f);
    f.onMap[0].alive = false;
    run(f, DT);
    expect(f.onMap).toHaveLength(cfg.shades);
    for (let t = 0; t < 30 && !f.director.canRing(0); t += DT) run(f, DT);
    for (const i of [0, 1, 2]) expect(f.director.ringBell(i)).toBe(true);
    expect(f.onMap).toHaveLength(0);
  });

  it('o recomeço também tira os caídos na hora', () => {
    const f = setup();
    toFlood(f);
    f.onMap[0].alive = false;
    run(f, DT);
    f.director.reset();
    expect(f.onMap).toHaveLength(0);
  });
});
