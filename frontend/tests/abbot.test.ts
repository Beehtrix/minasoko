import { describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot } from '../src/enemies/abbot';
import { ABBOT_KEY, BossDirector, HALL, findArena, type BossFoe, type ShadeSpawner } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O Abade (enemies/abbot.ts + boss-director.ts): as fases pela vida, o véu que só cai com os três
 * sinos, as imunidades, a água do salão seguindo a luta, a derrota no registro e o recomeço quando a
 * Nagi morre. Mapa de teste mínimo: só o salão, com a água `salao` do contrato.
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

/** A luta montada: o diretor de verdade, a água de verdade, o registro de verdade. */
function setup(opts: { shades?: boolean } = {}) {
  const arena = findArena(def)!;
  const waters = new WaterLevels('templo', def.waters);
  const ledger = new PickupLedger();
  const abbot = new Abbot(null, null);
  const shades: { alive: boolean }[] = [];
  const spawner: ShadeSpawner = {
    spawn: () => {
      const s = { alive: true };
      shades.push(s);
      return s;
    },
    remove: (s) => {
      const i = shades.indexOf(s as { alive: boolean });
      if (i >= 0) shades.splice(i, 1);
    },
    alive: (s) => (s as { alive: boolean }).alive,
  };
  const director = new BossDirector(arena, abbot, {
    waters,
    ledger,
    groundAt: () => FLOOR,
    shades: opts.shades === false ? null : spawner,
    random: () => 0.5,
  });
  return { arena, waters, ledger, abbot, director, shades };
}

type Fight = ReturnType<typeof setup>;

/** A Nagi parada na entrada do salão (longe dos golpes de perto dele). */
const nagi = (over: Partial<BossFoe> = {}): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true, ...over });

/** Roda `seconds` de jogo: o diretor e a água. */
function run(f: Fight, seconds: number, foe: BossFoe | null = nagi()): void {
  for (let t = 0; t < seconds; t += DT) {
    f.director.fixedUpdate(DT, foe);
    f.waters.update(DT);
  }
}

/** Roda até `done` (ou estoura `limit` segundos). */
function until(f: Fight, done: () => boolean, limit = 30, foe: BossFoe | null = nagi()): void {
  for (let t = 0; t < limit && !done(); t += DT) {
    f.director.fixedUpdate(DT, foe);
    f.waters.update(DT);
  }
  expect(done()).toBe(true);
}

/** A Nagi entra e a pausa do começo passa: a luta valendo. */
function engage(f: Fight): void {
  run(f, cfg.intro + 0.1);
  expect(f.director.stage).toBe('fight');
}

const hit = (damage: number, over: Partial<Hit> = {}): Hit => ({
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
  ...over,
});

/** Leva a luta até a fase 2 com a água já à cintura (o sino das costas tocou). */
function toFlood(f: Fight): void {
  engage(f);
  f.abbot.takeHit(hit(f.abbot.maxHp));
  run(f, DT * 2);
  expect(f.director.phase).toBe(2);
  until(f, () => f.waters.targetOf(HALL.water) === FLOOR + cfg.water.waist);
}

/** Os três sinos laterais: a água escoa, o véu cai e ele ajoelha. */
function ringAll(f: Fight): void {
  until(f, () => f.director.canRing(0));
  for (const i of [0, 1, 2]) expect(f.director.ringBell(i)).toBe(true);
}

describe('o Abade', () => {
  it('acha o salão no mapa: o piso pela água do tornozelo, os três sinos e a peça', () => {
    const arena = findArena(def)!;
    expect(arena.floor).toBeCloseTo(FLOOR);
    expect(arena.bells).toHaveLength(3);
    expect(arena.hall?.piece.model).toBe('temple-hall');
    // Outro mapa: nada de chefe
    expect(findArena({ ...def, sites: [] } as unknown as MapDefinition)).toBeNull();
  });

  it('espera ajoelhado até a Nagi entrar no salão, levanta (a pausa) e a luta começa', () => {
    const f = setup();
    run(f, 2, nagi({ inside: false }));
    expect(f.director.stage).toBe('idle');
    expect(f.abbot.alive).toBe(false);
    run(f, DT);
    expect(f.director.stage).toBe('intro');
    expect(f.director.takeNews()).toContain('intro');
    expect(f.director.barVisible).toBe(true);
    // Na pausa não leva golpe
    expect(f.abbot.takeHit(hit(5))).toBe(false);
    run(f, cfg.intro);
    expect(f.director.stage).toBe('fight');
    expect(f.abbot.alive).toBe(true);
  });

  it('as fases trocam pela vida: 2/3 e 1/3, e cada fase segura o dano no limite dela', () => {
    const f = setup();
    engage(f);
    expect(f.abbot.hp).toBe(cfg.hp);
    // Um golpe enorme não pula a fase: para no limite de 2/3
    expect(f.abbot.takeHit(hit(999))).toBe(true);
    expect(f.abbot.hp).toBe(f.director.floorOf(1));
    expect(f.director.floorOf(1)).toBe(Math.round(cfg.hp * (2 / 3)));
    run(f, DT * 2);
    expect(f.director.phase).toBe(2);
    expect(f.abbot.veil).toBe(true);
    ringAll(f);
    expect(f.abbot.takeHit(hit(999))).toBe(true);
    expect(f.abbot.hp).toBe(f.director.floorOf(2));
    run(f, DT * 2);
    expect(f.director.phase).toBe(3);
  });

  it('o véu da fase 2 bloqueia todo dano até os três sinos; ajoelhado, o dano dobra', () => {
    const f = setup();
    toFlood(f);
    const hp = f.abbot.hp;
    expect(f.abbot.takeHit(hit(4))).toBe(false);
    expect(f.abbot.hp).toBe(hp);
    expect(f.abbot.takeEvents().some((e) => e.kind === 'veil')).toBe(true);
    // Dois sinos ainda não bastam
    until(f, () => f.director.canRing(0));
    f.director.ringBell(0);
    f.director.ringBell(1);
    expect(f.director.ringBell(1)).toBe(false);
    expect(f.abbot.takeHit(hit(4))).toBe(false);
    f.director.ringBell(2);
    expect(f.abbot.veil).toBe(false);
    expect(f.abbot.act).toBe('kneel');
    expect(f.abbot.takeHit(hit(2))).toBe(true);
    expect(f.abbot.hp).toBe(hp - 4);
  });

  it('a água do salão segue as fases: tornozelo, cintura, um degrau por sino, escoa e fica funda de vez', () => {
    const f = setup();
    const level = () => f.waters.levelOf(HALL.water);
    const target = () => f.waters.targetOf(HALL.water);
    expect(level()).toBeCloseTo(FLOOR + cfg.water.ankle);
    toFlood(f);
    run(f, cfg.water.rise + 0.5);
    expect(level()).toBeCloseTo(FLOOR + cfg.water.waist);
    until(f, () => f.director.canRing(0));
    f.director.ringBell(0);
    expect(target()).toBeCloseTo(FLOOR + cfg.water.steps[0]);
    f.director.ringBell(1);
    expect(target()).toBeCloseTo(FLOOR + cfg.water.steps[1]);
    f.director.ringBell(2);
    expect(target()).toBeCloseTo(FLOOR + cfg.water.ankle);
    run(f, cfg.water.drain + 0.2);
    expect(level()).toBeCloseTo(FLOOR + cfg.water.ankle);
    // Fase 3: ele quebra o selo e a água sobe até o fundo
    f.abbot.takeHit(hit(999));
    run(f, DT * 2);
    expect(f.director.phase).toBe(3);
    until(f, () => f.director.sealBroken);
    expect(target()).toBeCloseTo(FLOOR + cfg.water.deep);
    run(f, cfg.water.flood + 0.5);
    expect(level()).toBeCloseTo(FLOOR + cfg.water.deep);
  });

  it('a fase 2 chama dois funayūrei, e os três sinos os mandam embora', () => {
    const f = setup();
    toFlood(f);
    expect(f.shades).toHaveLength(cfg.shades);
    ringAll(f);
    expect(f.shades).toHaveLength(0);
  });

  it('imune ao ataque furtivo, ao dardo de sono e aos empurrões', () => {
    const f = setup();
    engage(f);
    const { x, z } = f.abbot.position;
    // Por trás e sem aviso, o golpe vale só o dano dele (sem o golpe seco do furtivo)
    expect(f.abbot.takeHit(hit(3, { dirX: Math.sin(f.abbot.facing), dirZ: Math.cos(f.abbot.facing), knockback: 30, lift: 1 }))).toBe(true);
    expect(f.abbot.hp).toBe(cfg.hp - 3);
    // O empurrão do golpe (30 m/s) não o move: só o passo dele, que vai parando sem ela
    run(f, 0.5, null);
    expect(Math.hypot(f.abbot.position.x - x, f.abbot.position.z - z)).toBeLessThan(0.35);
    // O dardo de sono não faz efeito
    expect(f.abbot.sleep()).toBe(false);
    // O jato do Mogu fora da fase 3 só sacode a água
    const act = f.abbot.act;
    expect(f.director.jet({ x, y: FLOOR + 1, z })).toBe(false);
    expect(f.abbot.act).toBe(act);
  });

  it('na fase 3, o jato do Mogu nele exposto o faz cambalear (a janela)', () => {
    const f = setup();
    toFlood(f);
    ringAll(f);
    f.abbot.takeHit(hit(999));
    until(f, () => f.abbot.act === 'exposed', 40);
    const p = f.abbot.position;
    expect(f.director.jet({ x: p.x, y: p.y + 1, z: p.z })).toBe(true);
    expect(f.abbot.act).toBe('stagger');
  });

  it('a derrota grava o registro na hora, abre o atalho e a luta não recomeça', () => {
    const f = setup();
    toFlood(f);
    ringAll(f);
    f.abbot.takeHit(hit(999));
    run(f, DT * 2);
    // Levantando e quebrando o selo, o golpe não pega: a fase 3 é na água funda
    expect(f.abbot.act).toBe('rise');
    const hp = f.abbot.hp;
    expect(f.abbot.takeHit(hit(999))).toBe(false);
    expect(f.abbot.hp).toBe(hp);
    until(f, () => f.director.sealBroken && f.abbot.act === 'exposed', 40);
    f.abbot.takeHit(hit(999));
    run(f, DT);
    expect(f.director.stage).toBe('defeat');
    expect(f.ledger.isTaken(ABBOT_KEY, Date.now())).toBe(true);
    expect(f.director.takeNews()).toContain('defeated');
    // Ele se desfaz; a água volta ao tornozelo
    until(f, () => f.director.stage === 'done', cfg.defeat.fade + 2);
    expect(f.director.shortcut).toBe(true);
    expect(f.director.takeNews()).toContain('gone');
    run(f, cfg.water.calm + 0.5);
    expect(f.waters.levelOf(HALL.water)).toBeCloseTo(FLOOR + cfg.water.ankle);
    // Morrer, recomeçar ou voltar ao mapa não o traz de volta
    f.director.watchNagi(true);
    f.director.watchNagi(false);
    f.director.reset();
    run(f, 5);
    expect(f.director.stage).toBe('done');
    expect(f.abbot.alive).toBe(false);
    expect(f.abbot.object.visible).toBe(false);
  });

  it('vencido no save: o salão já monta calmo, com o selo quebrado e o atalho aberto', () => {
    const f = setup();
    f.ledger.claim(ABBOT_KEY);
    // O registro chega depois do load (continuar): o passo seguinte acerta
    run(f, DT);
    expect(f.director.stage).toBe('done');
    expect(f.director.sealBroken).toBe(true);
    expect(f.director.shortcut).toBe(true);
    expect(f.director.barVisible).toBe(false);
  });

  it('a morte da Nagi recomeça tudo: vida cheia, água no tornozelo, sinos e selo de volta, sem funayūrei', () => {
    const f = setup();
    toFlood(f);
    until(f, () => f.director.canRing(0));
    f.director.ringBell(0);
    f.director.watchNagi(true);
    run(f, 1, null);
    // Morta, a luta espera; ela volta (vida cheia) e tudo recomeça
    f.director.watchNagi(false);
    expect(f.director.stage).toBe('idle');
    expect(f.director.phase).toBe(1);
    expect(f.abbot.hp).toBe(cfg.hp);
    expect(f.abbot.veil).toBe(false);
    expect(f.director.rung).toEqual([false, false, false]);
    expect(f.director.sealBroken).toBe(false);
    expect(f.shades).toHaveLength(0);
    expect(f.waters.levelOf(HALL.water)).toBeCloseTo(FLOOR + cfg.water.ankle);
    expect(f.waters.moving(HALL.water)).toBe(false);
    expect(f.ledger.isTaken(ABBOT_KEY, Date.now())).toBe(false);
    // E começa de novo quando ela entra
    engage(f);
  });
});
