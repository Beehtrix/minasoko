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
 * A guarda do Abade só apara pela frente: o golpe pelas costas pega, e a kunai de longe (aparada
 * pela frente) não solta o contra-ataque no vazio: ele sai da guarda e volta a andar. Mesmo salão
 * mínimo de tests/abbot.test.ts.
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
  const director = new BossDirector(findArena(def)!, abbot, { waters, ledger: new PickupLedger(), groundAt: () => FLOOR, shades: null, random: () => 0.5 });
  return { waters, abbot, director };
}
type Fight = ReturnType<typeof setup>;

const nagi = (over: Partial<BossFoe> = {}): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true, ...over });

function run(f: Fight, seconds: number, foe: BossFoe | null = nagi()): string[] {
  const strikes: string[] = [];
  for (let t = 0; t < seconds; t += DT) {
    strikes.push(...f.director.fixedUpdate(DT, foe).map((s) => s.attack));
    f.waters.update(DT);
  }
  return strikes;
}

/** Um golpe vindo de `side` (1: de frente para ele; -1: das costas). `dir` aponta de quem bate para ele. */
function hitFrom(f: Fight, side: 1 | -1, over: Partial<Hit> = {}): Hit {
  const fx = Math.sin(f.abbot.facing);
  const fz = Math.cos(f.abbot.facing);
  const p = f.abbot.position;
  return { damage: 1, dirX: -side * fx, dirZ: -side * fz, knockback: 9, lift: 0.5, finisher: false, x: p.x + side * fx * 0.5, y: FLOOR + 1, z: p.z + side * fz * 0.5, attack: 'slash1', ...over };
}

/** A luta valendo e ele em guarda (o combo martelado pela frente). */
function toGuard(f: Fight): void {
  run(f, cfg.intro + 0.1);
  expect(f.director.stage).toBe('fight');
  for (let i = 0; i < f.abbot.guardAfter; i++) {
    expect(f.abbot.takeHit(hitFrom(f, 1))).toBe(true);
    run(f, 0.2);
  }
  expect(f.abbot.act).toBe('guard');
}

describe('a guarda do Abade só apara pela frente', () => {
  it('golpe pelas costas durante a guarda tira vida; pela frente, apara', () => {
    const f = setup();
    toGuard(f);
    const hp = f.abbot.hp;
    expect(f.abbot.takeHit(hitFrom(f, -1))).toBe(true);
    expect(f.abbot.hp).toBe(hp - 1);
    expect(f.abbot.parried).toBe(false);
    // De lado, fora do arco: pega também
    const fx = Math.sin(f.abbot.facing + Math.PI / 2);
    const fz = Math.cos(f.abbot.facing + Math.PI / 2);
    expect(f.abbot.takeHit(hitFrom(f, 1, { dirX: -fx, dirZ: -fz }))).toBe(true);
    // Pela frente: apara
    expect(f.abbot.takeHit(hitFrom(f, 1))).toBe(false);
    expect(f.abbot.hp).toBe(hp - 2);
    expect(f.abbot.parried).toBe(true);
  });

  it('kunai de longe aparada pela frente não solta o contra-ataque: ele sai da guarda', () => {
    const f = setup();
    toGuard(f);
    const p = f.abbot.position;
    // Ela a 10 m, na frente dele, atirando
    const far = nagi({ x: p.x + Math.sin(f.abbot.facing) * 10, z: p.z + Math.cos(f.abbot.facing) * 10 });
    const hp = f.abbot.hp;
    expect(f.abbot.takeHit(hitFrom(f, 1, { attack: null }))).toBe(false);
    expect(f.abbot.hp).toBe(hp);
    const strikes = run(f, cfg.guard.riposte + DT * 2, far);
    expect(f.abbot.act).not.toBe('counter');
    expect(f.abbot.act).not.toBe('guard');
    strikes.push(...run(f, cfg.guard.counter.windup + cfg.guard.counter.strike, far));
    expect(strikes).not.toContain('counter');
    // A guarda acabou de verdade: a próxima vem com outro sorteio
    expect(f.abbot.streak).toBe(0);
    expect(cfg.guard.after).toContain(f.abbot.guardAfter);
  });
});
