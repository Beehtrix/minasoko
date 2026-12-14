import { describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot, type AbbotStrike } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import { mizugumoConfig } from '../src/player/mizugumo';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * A varrida da fase 3 (boss-director.ts `afterAct`, caso 'exposed'): ele fica no piso e a água do
 * salão está funda; a Nagi luta sobre ela com os mizugumo (ou num toco de coluna). À meia altura
 * dele o cajado passava ~1,2 m abaixo dos pés dela e nunca pegava: 2 s de janela grátis. Agora a
 * varrida sobe rente à superfície (`sweep.skim`); rolando, continua passando. Nas fases 1 e 2, igual.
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

/** A Nagi (de pé no piso e rolando, longe dos golpes, por padrão). */
const nagi = (over: Partial<BossFoe> = {}): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true, ...over });

/** Roda até `done` (ou estoura `limit` s); devolve os golpes que a pegaram. */
function until(f: Fight, done: () => boolean, limit: number, foe: () => BossFoe): AbbotStrike[] {
  const strikes: AbbotStrike[] = [];
  for (let t = 0; t < limit && !done(); t += DT) {
    strikes.push(...f.director.fixedUpdate(DT, foe()));
    f.waters.update(DT);
  }
  expect(done()).toBe(true);
  return strikes;
}

const hit = (damage: number): Hit => ({ damage, dirX: 0, dirZ: -1, knockback: 9, lift: 0.5, finisher: true, x: 0, y: FLOOR + 1, z: 0, attack: 'slash1' });

/** Até a fase 3, com a água funda e ele exposto (ela longe e rolando, para o mergulho não pegar). */
function toExposed(f: Fight): void {
  until(f, () => f.director.stage === 'fight', cfg.intro + 1, () => nagi());
  f.abbot.takeHit(hit(f.abbot.maxHp));
  until(f, () => f.waters.targetOf(HALL.water) === FLOOR + cfg.water.waist, 30, () => nagi());
  until(f, () => f.director.canRing(0), 30, () => nagi());
  for (const i of [0, 1, 2]) expect(f.director.ringBell(i)).toBe(true);
  f.abbot.takeHit(hit(999));
  until(f, () => f.director.phase === 3 && f.abbot.act === 'exposed' && f.waters.levelOf(HALL.water) === FLOOR + cfg.water.deep, 40, () => nagi());
}

/** A 2 m dele, com os pés em `feet` (sobre a água funda: a superfície menos o que o sapato afunda). */
function near(f: Fight, feet: number, dodging: boolean): () => BossFoe {
  return () => {
    const p = f.abbot.position;
    return nagi({ x: p.x, z: p.z + 2, y: feet, dodging });
  };
}

/** O fim da exposição e a varrida toda; devolve os golpes que a pegaram. */
function sweepOn(f: Fight, foe: () => BossFoe): AbbotStrike[] {
  const strikes = until(f, () => f.abbot.act === 'sweep', cfg.dive.exposed + 1, foe);
  strikes.push(...until(f, () => f.abbot.act !== 'sweep', cfg.sweep.windup + cfg.sweep.strike + cfg.sweep.recover + 0.5, foe));
  return strikes;
}

describe('a varrida da fase 3 (o Abade no piso, a Nagi sobre a água funda)', () => {
  it('pega quem está sobre a água a 2 m dele, no fim da exposição', () => {
    const f = setup();
    toExposed(f);
    const surface = f.waters.levelOf(HALL.water);
    const strikes = sweepOn(f, near(f, surface - mizugumoConfig.sinkIn, false));
    expect(strikes.map((s) => s.attack)).toEqual(['sweep']);
    expect(strikes[0].damage).toBe(cfg.sweep.damage);
    // E ele afunda de novo
    expect(f.abbot.act).toBe('sink');
  });

  it('pega quem está num toco de coluna (~1,4 m acima do piso)', () => {
    const f = setup();
    toExposed(f);
    const strikes = sweepOn(f, near(f, FLOOR + 1.4, false));
    expect(strikes.map((s) => s.attack)).toEqual(['sweep']);
  });

  it('rolando, o cajado passa', () => {
    const f = setup();
    toExposed(f);
    const surface = f.waters.levelOf(HALL.water);
    expect(sweepOn(f, near(f, surface - mizugumoConfig.sinkIn, true))).toEqual([]);
  });

  it('nas fases 1 e 2 a varrida segue à meia altura dele', () => {
    const f = setup();
    until(f, () => f.director.stage === 'fight', cfg.intro + 1, () => nagi());
    const y = f.abbot.position.y;
    for (const u of [0, 0.5, 1]) {
      const s = f.abbot.sweepShape(u);
      expect(s[1]).toBeCloseTo(y + cfg.sweep.height);
      expect(s[4]).toBeCloseTo(y + cfg.sweep.height);
    }
  });
});
