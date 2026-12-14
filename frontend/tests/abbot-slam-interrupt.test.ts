import { describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot, actPhase } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O salto ("sino no chão") interrompido no ar: a troca de fase (golpe que leva ao limite da fase 1,
 * ou o pulo de fase do debug) começa outra ação onde ele está, e o pé dele volta ao chão; não fica
 * parado no ar durante o toque do sino das costas.
 */
const FLOOR = 1;
const DT = 1 / 60;

const site: Site = {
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
  const arena = findArena(def)!;
  const waters = new WaterLevels('templo', def.waters);
  const abbot = new Abbot(null, null);
  const director = new BossDirector(arena, abbot, { waters, ledger: new PickupLedger(), groundAt: () => FLOOR, shades: null, random: () => 0.5 });
  return { waters, abbot, director };
}

type Fight = ReturnType<typeof setup>;

const nagi = (over: Partial<BossFoe> = {}): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true, ...over });

function tick(f: Fight, foe: BossFoe | null = nagi()): void {
  f.director.fixedUpdate(DT, foe);
  f.waters.update(DT);
}

const hit = (damage: number): Hit => ({ damage, dirX: 0, dirZ: -1, knockback: 9, lift: 0.5, finisher: true, x: 0, y: FLOOR + 1, z: 0, attack: 'slash1' });

/** A luta valendo e ele no meio do salto, bem no alto da parábola. */
function midLeap(): Fight {
  const f = setup();
  for (let t = 0; t < cfg.intro + 0.1; t += DT) tick(f);
  expect(f.director.stage).toBe('fight');
  f.abbot.start('slam', nagi());
  for (let t = 0; t < cfg.slam.windup + cfg.slam.air * 0.5; t += DT) tick(f);
  expect(f.abbot.act).toBe('slam');
  expect(actPhase('slam', f.abbot.t)).toBe('strike');
  expect(f.abbot.position.y).toBeGreaterThan(FLOOR + 1);
  return f;
}

describe('o salto do Abade interrompido no ar', () => {
  it('o golpe que leva ao limite da fase 1 no ar: o toque do sino das costas é no chão', () => {
    const f = midLeap();
    expect(f.abbot.takeHit(hit(f.abbot.maxHp))).toBe(true);
    tick(f);
    expect(f.director.phase).toBe(2);
    expect(f.abbot.act).toBe('ringBack');
    // O toque inteiro com o pé no chão
    while (f.abbot.act === 'ringBack') {
      expect(f.abbot.position.y).toBeCloseTo(FLOOR);
      tick(f);
    }
  });

  it('o pulo de fase do debug no meio do salto também o põe no chão', () => {
    const f = midLeap();
    f.director.jumpTo(3);
    tick(f);
    expect(f.director.phase).toBe(3);
    expect(f.abbot.act).toBe('rise');
    expect(f.abbot.position.y).toBeCloseTo(FLOOR);
  });
});
