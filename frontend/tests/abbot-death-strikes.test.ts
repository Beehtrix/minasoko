import { describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe, type ShadeSpawner } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O passo em que o Abade morre: os golpes calculados nesse mesmo passo (a onda em anel, o do
 * emergir) não podem mais ferir a Nagi. Mesmo salão mínimo de tests/abbot.test.ts.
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

function setup() {
  const waters = new WaterLevels('templo', def.waters);
  const abbot = new Abbot(null, null);
  const spawner: ShadeSpawner = { spawn: () => ({}), remove: () => {}, alive: () => false };
  const director = new BossDirector(findArena(def)!, abbot, {
    waters,
    ledger: new PickupLedger(),
    groundAt: () => FLOOR,
    shades: spawner,
    random: () => 0.5,
  });
  return { waters, abbot, director };
}

type Fight = ReturnType<typeof setup>;

const nagi = (over: Partial<BossFoe> = {}): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true, ...over });

function until(f: Fight, done: () => boolean, limit = 40): void {
  for (let t = 0; t < limit && !done(); t += DT) {
    f.director.fixedUpdate(DT, nagi());
    f.waters.update(DT);
  }
  expect(done()).toBe(true);
}

const hit = (damage: number): Hit => ({
  damage,
  dirX: 0,
  dirZ: -1,
  knockback: 9,
  lift: 0.5,
  finisher: true,
  x: 0,
  y: FLOOR + 1,
  z: 0,
  attack: 'slash1',
});

/** Fase 3 com ele exposto (a vida no último terço, o golpe que mata conta). */
function toExposed(f: Fight): void {
  until(f, () => f.director.stage === 'fight', 10);
  f.abbot.takeHit(hit(999));
  until(f, () => f.director.phase === 2);
  until(f, () => f.director.canRing(0));
  for (const i of [0, 1, 2]) expect(f.director.ringBell(i)).toBe(true);
  f.abbot.takeHit(hit(999));
  until(f, () => f.director.sealBroken && f.abbot.act === 'exposed');
}

/** Uma onda em anel que chega na Nagi exatamente no próximo passo. */
function waveOnto(f: Fight, foe: BossFoe): void {
  const back = 2;
  f.abbot.wave = { x: foe.x, y: FLOOR, z: foe.z - back, radius: back - cfg.slam.waveSpeed * DT, struck: false };
}

describe('o Abade morrendo', () => {
  it('golpe e morte no mesmo passo: o diretor não devolve os golpes dele', () => {
    const f = setup();
    toExposed(f);
    const foe = nagi({ dodging: false });
    // Sem morrer, essa onda pega a Nagi (a prova de que o teste mede algo)
    waveOnto(f, foe);
    expect(f.director.fixedUpdate(DT, foe).length).toBeGreaterThan(0);
    // A mesma onda, com o golpe que mata antes do passo: nada a fere
    waveOnto(f, foe);
    expect(f.abbot.takeHit(hit(999))).toBe(true);
    expect(f.abbot.hp).toBe(0);
    expect(f.director.fixedUpdate(DT, foe)).toEqual([]);
    expect(f.director.stage).toBe('defeat');
    expect(f.abbot.wave).toBeNull();
    // E na derrota, até sumir, nada mais pega
    for (let t = 0; t < cfg.defeat.fade + 1; t += DT) expect(f.director.fixedUpdate(DT, foe)).toEqual([]);
  });
});
