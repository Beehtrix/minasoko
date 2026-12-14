import { describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * A derrota do Abade acontece na fase 3, com a água do salão funda (`water.deep`). A água tem de
 * escoar antes da rachadura do sino (`defeat.crack`, quando a luz sai dele), senão ele de joelhos
 * (`kneelHeight`) fica debaixo d'água e a luz nasce dentro dela. Mesmo mapa mínimo de abbot.test.ts.
 */
const FLOOR = 1;
const DT = 1 / 60;
/** O quanto a Nagi sobre a água (mizugumo) acompanha a superfície que desce num passo (player-controller.ts `WATER_SNAP`). */
const WATER_SNAP = 0.3;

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

const nagi: BossFoe = { x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true };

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

function setup() {
  const waters = new WaterLevels('templo', def.waters);
  const abbot = new Abbot(null, null);
  const director = new BossDirector(findArena(def)!, abbot, { waters, ledger: new PickupLedger(), groundAt: () => FLOOR, random: () => 0.5 });
  const step = () => {
    director.fixedUpdate(DT, nagi);
    waters.update(DT);
  };
  const until = (done: () => boolean, limit = 40) => {
    for (let t = 0; t < limit && !done(); t += DT) step();
    expect(done()).toBe(true);
  };
  return { waters, abbot, director, step, until };
}

describe('a derrota do Abade e a água do salão', () => {
  it('na rachadura do sino a água já baixou: ele de joelhos fica à vista e a luz nasce fora dela', () => {
    const f = setup();
    const level = () => f.waters.levelOf(HALL.water);
    // Até a fase 3 com a água funda (o caso de sempre: ele só morre na fase 3)
    f.until(() => f.director.stage === 'fight');
    f.abbot.takeHit(hit(f.abbot.maxHp));
    f.until(() => f.director.canRing(0));
    for (const i of [0, 1, 2]) expect(f.director.ringBell(i)).toBe(true);
    f.abbot.takeHit(hit(999));
    f.until(() => f.director.sealBroken && f.abbot.act === 'exposed');
    f.until(() => level() >= FLOOR + cfg.water.deep - 1e-6);
    f.director.takeAbbotEvents();

    // O golpe final, na água funda
    f.abbot.takeHit(hit(999));
    f.step();
    expect(f.director.stage).toBe('defeat');

    let cracked = false;
    let atCrack = Number.NaN;
    let worstDrop = 0;
    for (let t = 0; t < cfg.defeat.fade + 1 && f.director.stage === 'defeat'; t += DT) {
      const before = level();
      f.step();
      worstDrop = Math.max(worstDrop, before - level());
      if (!cracked && f.director.takeAbbotEvents().some((e) => e.kind === 'crack')) {
        cracked = true;
        atCrack = level();
      }
    }
    expect(cracked).toBe(true);
    // De joelhos ele tem `kneelHeight`: a água abaixo da metade dele (o tronco e o sino das costas à vista)
    expect(atCrack).toBeLessThan(FLOOR + cfg.kneelHeight * 0.5);
    // A luz (BossFx.dissolve) nasce de 0,2 m acima dele para cima: tudo fora d'água
    expect(atCrack).toBeLessThan(FLOOR + 0.2);
    // A água escoando não arranca a Nagi dos mizugumo: desce menos por passo do que ela acompanha
    expect(worstDrop).toBeLessThan(WATER_SNAP * 0.5);
    // A duração da derrota não mudou: ele some no fim de `defeat.fade`
    expect(f.director.stage).toBe('done');
  });
});
