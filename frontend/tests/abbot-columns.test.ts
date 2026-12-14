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
 * O Abade não atravessa as colunas nem cai em cima da Nagi: debaixo d'água ele contorna os tocos
 * (ela recupera o fôlego em cima de um na fase 3 e ele emerge na borda, não dentro da pedra), o alvo
 * do salto fica fora deles, e ao emergir ou aterrissar o corpo dele não entra no dela.
 */
const FLOOR = 1;
const DT = 1 / 60;
/** O raio em volta de um toco que ele contorna (`COLUMN_GAP` do diretor). */
const COLUMN_GAP = 1.2;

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
    ...[
      [-3.4, 2.6],
      [3.4, -2.6],
    ].map(([dx, dz], i) => ({ model: 'temple-ruins', piece: 'temple-pillar-stump', dx, dz, tag: `coluna do salão ${i + 1}` })),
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
  return { arena, waters, abbot, director };
}

type Fight = ReturnType<typeof setup>;

const nagi = (over: Partial<BossFoe> = {}): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true, ...over });

function until(f: Fight, done: () => boolean, foe: BossFoe | (() => BossFoe) = nagi(), limit = 40): void {
  for (let t = 0; t < limit && !done(); t += DT) {
    f.director.fixedUpdate(DT, typeof foe === 'function' ? foe() : foe);
    f.waters.update(DT);
  }
  expect(done()).toBe(true);
}

const hit = (damage: number): Hit => ({ damage, dirX: 0, dirZ: -1, knockback: 9, lift: 0.5, finisher: true, x: 0, y: FLOOR + 1, z: 0, attack: 'slash1' });

const flat = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);

/** Até a fase 3 (os três sinos tocados, ele de joelhos e derrubado ao limite). */
function toPhase3(f: Fight): void {
  until(f, () => f.director.stage === 'fight');
  f.abbot.takeHit(hit(f.abbot.maxHp));
  until(f, () => f.director.canRing(0));
  for (const i of [0, 1, 2]) expect(f.director.ringBell(i)).toBe(true);
  until(f, () => f.abbot.act === 'kneel');
  f.abbot.takeHit(hit(999));
  until(f, () => f.director.phase === 3);
}

describe('o Abade e as colunas', () => {
  it('ela parada em cima de um toco na fase 3: ele emerge na borda, fora do raio do toco (e fora dela)', () => {
    const f = setup();
    toPhase3(f);
    for (const stump of f.arena.columns.slice(0, 2)) {
      const foe = nagi({ x: stump.x, y: FLOOR + 1.4, z: stump.z, dodging: false });
      until(f, () => f.abbot.act === 'under', foe);
      until(f, () => f.abbot.act === 'emerge', foe);
      // O primeiro passo do emergir já o põe no lugar
      f.director.fixedUpdate(DT, foe);
      const p = f.abbot.position;
      for (const c of f.arena.columns) expect(flat(p, c)).toBeGreaterThanOrEqual(COLUMN_GAP - 1e-6);
      expect(flat(p, foe)).toBeGreaterThanOrEqual(cfg.radius + foe.radius);
      // Exposto, continua fora da pedra
      until(f, () => f.abbot.act === 'exposed', foe);
      for (const c of f.arena.columns) expect(flat(f.abbot.position, c)).toBeGreaterThanOrEqual(COLUMN_GAP - 1e-6);
    }
  });

  it('o emergir não fica dentro dela, mesmo quando ela correu para cima do ponto (e o golpe ainda pega)', () => {
    const f = setup();
    toPhase3(f);
    const start = nagi({ x: -6, z: 7, dodging: false });
    until(f, () => f.abbot.act === 'under', start);
    // Nos últimos instantes ele para de segui-la: ela corre para o ponto onde ele vai sair
    let foe = start;
    until(f, () => f.abbot.act === 'emerge', () => (foe = nagi({ x: f.abbot.aim.x, z: f.abbot.aim.z, dodging: false })));
    const strikes = f.director.fixedUpdate(DT, foe);
    expect(flat(f.abbot.position, foe)).toBeGreaterThanOrEqual(cfg.radius + foe.radius);
    expect(strikes.length).toBe(1);
  });

  it('o salto não aterrissa a menos do raio dele + o dela, parada ou rolando para debaixo do pouso', () => {
    for (const roll of [false, true]) {
      const f = setup();
      let foe = nagi({ x: 0, z: 7, dodging: false });
      until(f, () => f.director.stage === 'fight', foe);
      until(f, () => f.abbot.act === 'slam', foe);
      until(
        f,
        () => actPhase('slam', f.abbot.t) === 'recover',
        () => {
          // Rolando: no ar, ela vai bem para onde ele vai cair
          if (roll && actPhase('slam', f.abbot.t) === 'strike') foe = nagi({ x: f.abbot.aim.x, z: f.abbot.aim.z, dodging: true });
          return foe;
        },
      );
      expect(flat(f.abbot.position, foe)).toBeGreaterThanOrEqual(cfg.radius + foe.radius);
    }
  });

  it('o alvo do salto fica fora dos tocos', () => {
    const f = setup();
    // Um pilar do salão longe do meio (fora do alcance da estocada: ele salta)
    const stump = f.arena.columns.reduce((a, b) => (Math.hypot(b.x, b.z) > Math.hypot(a.x, a.z) ? b : a));
    // Ela logo atrás dele, na linha do salto: parando a um corpo dela, o alvo cairia na pedra
    const k = 1 + 0.4 / Math.hypot(stump.x, stump.z);
    const foe = nagi({ x: stump.x * k, z: stump.z * k, dodging: true });
    until(f, () => f.director.stage === 'fight', nagi());
    until(f, () => f.abbot.act === 'slam' && actPhase('slam', f.abbot.t) === 'strike', foe);
    for (const c of f.arena.columns) expect(flat(f.abbot.aim, c)).toBeGreaterThanOrEqual(COLUMN_GAP - 1e-6);
  });
});
