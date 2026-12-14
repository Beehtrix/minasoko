import { describe, expect, it } from 'vitest';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot, actPhase, type AbbotAct } from '../src/enemies/abbot';
import { BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O "sino no chão" de perto: na fase 1 o salto vem a cada `slamEvery` golpes mesmo com a Nagi colada
 * nele (antes só valia a 4–12 m, e quem lutava de perto nunca via o salto nem a janela de castigo).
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

describe('o salto do Abade de perto', () => {
  it('com ela a 1,5 m, depois de `slamEvery` golpes vem o salto, e depois dele a janela de castigo', () => {
    const waters = new WaterLevels('templo', def.waters);
    const abbot = new Abbot(null, null);
    const director = new BossDirector(findArena(def)!, abbot, {
      waters,
      ledger: new PickupLedger(),
      groundAt: () => FLOOR,
      shades: null,
      random: () => 0.5,
    });
    // Ela parada na entrada até a luta valer; depois, colada nele (1,5 m à frente), sem bater
    const foe: { -readonly [K in keyof BossFoe]: BossFoe[K] } = { x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true };
    for (let t = 0; t < cfg.intro + 0.1; t += DT) {
      director.fixedUpdate(DT, foe);
      waters.update(DT);
    }
    expect(director.stage).toBe('fight');

    const attacks: AbbotAct[] = [];
    let last: AbbotAct = abbot.act;
    let punished = false;
    for (let t = 0; t < 40 && !punished; t += DT) {
      const p = abbot.position;
      foe.x = p.x + Math.sin(abbot.facing) * 1.5;
      foe.z = p.z + Math.cos(abbot.facing) * 1.5;
      director.fixedUpdate(DT, foe);
      waters.update(DT);
      if (abbot.act !== last && (abbot.act === 'sweep' || abbot.act === 'thrust' || abbot.act === 'slam')) attacks.push(abbot.act);
      last = abbot.act;
      if (abbot.act === 'slam' && actPhase('slam', abbot.t) === 'recover') punished = abbot.damageScale() === cfg.punish;
    }
    expect(director.phase).toBe(1);
    expect(attacks.indexOf('slam')).toBe(cfg.slamEvery);
    expect(punished).toBe(true);
  });
});
