import { beforeAll, describe, expect, it } from 'vitest';
import * as THREE from 'three';
import type { NagiDefense } from '../src/combat/defense';
import type { Hit } from '../src/combat/targets';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, defenseConfig, enemyAiConfig, enemyAttackConfig as cfg, enemyConfig } from '../src/data/config';
import { Enemies, type Enemy, type EnemyKindId, type EnemyWorld } from '../src/enemies';
import { nagiAt, quietContext, type EnemyStrike, type NagiStealth } from '../src/enemies/enemy-ai';
import { EnemyAttacks, type AttackBody, type AttackId } from '../src/enemies/enemy-attacks';
import { ENEMY_KINDS } from '../src/enemies/enemy-kinds';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';

const DT = PHYSICS_STEP;
const KIND_OF: Record<AttackId, EnemyKindId> = {
  thrust: 'kurozumi-soldier',
  sweep: 'kurozumi-soldier',
  lunge: 'kawauso',
  ladle: 'funayurei',
  tail: 'nure-onna',
  strike: 'nure-onna',
};
const ALL: AttackId[] = ['thrust', 'sweep', 'lunge', 'ladle', 'tail', 'strike'];
/** Onde ela fica (à frente dele, em +z) para cada ataque pegar. */
const SPOT: Record<AttackId, [number, number]> = { thrust: [0, 2.5], sweep: [0.5, 1.5], lunge: [0, 3], ladle: [0, 7], tail: [0.5, 3], strike: [0, 1.9] };

/** A guarda dela: virada para -z (para ele, na origem), ou para +z (de costas para ele). */
const guard = (over: Partial<NagiDefense>): NagiDefense => ({ parrying: false, blocking: false, facingX: 0, facingZ: -1, rollT: null, ...over });
const PARRY = guard({ parrying: true });
const BLOCK = guard({ blocking: true });
const roll = (rollT: number): NagiDefense => guard({ rollT });

type NagiAt = (t: number) => NagiStealth | null;
const at = (id: AttackId, over: Partial<NagiStealth> = {}): NagiAt => () => nagiAt({ x: SPOT[id][0], y: 0, z: SPOT[id][1] }, over);

/** Roda o ataque `id` do começo ao fim (e a água no ar até cair), com quem ataca na origem virado para +z. */
function play(id: AttackId, nagi: NagiAt) {
  const kind = KIND_OF[id];
  const body: AttackBody = { kind: ENEMY_KINDS[kind], position: new THREE.Vector3(), facing: 0, radius: 0.36 };
  const attacks = new EnemyAttacks(ENEMY_KINDS[kind], () => 0.99);
  expect(attacks.start(id, body)).toBe(true);
  const strikes: EnemyStrike[] = [];
  const phases: (string | null)[] = [];
  let parried = false;
  let t = 0;
  let firstAt = -1;
  while ((attacks.busy || attacks.airborne > 0) && t < 10) {
    const got = attacks.fixedUpdate(DT, body, nagi(t));
    if (got.length > 0 && firstAt < 0) firstAt = t;
    strikes.push(...got);
    parried ||= attacks.takeParried();
    t += DT;
    phases.push(attacks.phase);
  }
  return { strikes, phases, parried, time: t, firstAt, attacks, events: attacks.takeEvents() };
}

const total = (id: Exclude<AttackId, 'lunge'>): number => cfg[id].windup + cfg[id].strike + cfg[id].recover;

describe('defesa contra os inimigos comuns: o golpe', () => {
  it('aparo de frente: golpe marcado, sem evento de acerto, dano e empurrão originais, e o ataque para na hora', () => {
    for (const id of ['thrust', 'lunge', 'strike'] as const) {
      const run = play(id, at(id, { defense: PARRY }));
      expect(run.strikes, id).toHaveLength(1);
      const s = run.strikes[0];
      expect(s.outcome, id).toBe('parried');
      expect(s.damage, id).toBe(cfg[id].damage);
      expect(s.knock, id).toBe(cfg[id].knock);
      expect(s.lift, id).toBe(cfg[id].lift);
      expect(run.events.some((e) => e.kind === 'hit'), id).toBe(false);
      expect(run.parried, id).toBe(true);
      // Nada de recuperação: o ataque acabou no passo do aparo
      expect(run.phases.includes('recover'), id).toBe(false);
      expect(run.attacks.busy, id).toBe(false);
      expect(run.attacks.telegraph, id).toBe(0);
      // A faísca sai à frente dela, para o lado dele
      expect(s.z, id).toBeLessThan(SPOT[id][1]);
    }
    expect(play('thrust', at('thrust', { defense: PARRY })).time).toBeLessThan(total('thrust') - cfg.thrust.recover);
  });

  it('bloqueio de frente: marcado, sem evento de acerto, e o ataque segue até o fim', () => {
    for (const id of ['thrust', 'lunge', 'strike'] as const) {
      const run = play(id, at(id, { defense: BLOCK }));
      expect(run.strikes, id).toHaveLength(1);
      expect(run.strikes[0].outcome, id).toBe('blocked');
      expect(run.strikes[0].damage, id).toBe(cfg[id].damage);
      expect(run.events.some((e) => e.kind === 'hit'), id).toBe(false);
      expect(run.parried, id).toBe(false);
      expect(run.phases.includes('recover'), id).toBe(true);
    }
  });

  it('de costas para ele, a guarda não vale: pega como sempre', () => {
    for (const defense of [guard({ parrying: true, facingZ: 1 }), guard({ blocking: true, facingZ: 1 }), guard({ parrying: true, facingX: 1, facingZ: 0 })]) {
      const run = play('thrust', at('thrust', { defense }));
      expect(run.strikes).toHaveLength(1);
      expect(run.strikes[0].outcome).toBe('hit');
      expect(run.events.some((e) => e.kind === 'hit')).toBe(true);
      expect(run.parried).toBe(false);
    }
  });

  it('golpes baixos (varredura, cauda) não se aparam nem se bloqueiam: pula-se', () => {
    for (const id of ['sweep', 'tail'] as const) {
      for (const defense of [PARRY, BLOCK]) {
        const run = play(id, at(id, { defense }));
        expect(run.strikes, id).toHaveLength(1);
        expect(run.strikes[0].outcome, id).toBe('hit');
        expect(run.parried, id).toBe(false);
      }
    }
  });

  it('a água da concha só se bloqueia: na janela do aparo também vira bloqueio; de costas, pega', () => {
    for (const defense of [BLOCK, PARRY]) {
      const run = play('ladle', at('ladle', { defense }));
      expect(run.strikes).toHaveLength(1);
      expect(run.strikes[0].outcome).toBe('blocked');
      expect(run.strikes[0].damage).toBe(cfg.ladle.damage);
      expect(run.events.some((e) => e.kind === 'hit')).toBe(false);
      expect(run.parried).toBe(false);
    }
    const back = play('ladle', at('ladle', { defense: guard({ blocking: true, facingZ: 1 }) }));
    expect(back.strikes[0].outcome).toBe('hit');
    expect(back.events.some((e) => e.kind === 'hit')).toBe(true);
  });

  it('esquiva perfeita: rolando no começo do rolamento, todo golpe que teria tocado sai marcado, sem acerto', () => {
    const early = roll(defenseConfig.perfectWindow * 0.5);
    for (const id of ALL) {
      const run = play(id, at(id, { dodging: true, defense: early }));
      expect(run.strikes, id).toHaveLength(1);
      expect(run.strikes[0].outcome, id).toBe('perfect-dodge');
      expect(run.events.some((e) => e.kind === 'hit'), id).toBe(false);
      expect(run.parried, id).toBe(false);
    }
    // A água, na esquiva, ainda espirra no chão
    expect(play('ladle', at('ladle', { dodging: true, defense: early })).events.some((e) => e.kind === 'splash')).toBe(true);
    // Fora do alcance, nem a esquiva conta: o golpe não teria tocado
    expect(play('thrust', () => nagiAt({ x: 0, y: 0, z: 6 }, { dodging: true, defense: early })).strikes).toHaveLength(0);
  });

  it('rolando depois da janela perfeita, o golpe só não pega; se o rolamento acaba no golpe, pega', () => {
    const late = roll(Math.min(0.95, defenseConfig.perfectWindow + 0.3));
    for (const id of ALL) expect(play(id, at(id, { dodging: true, defense: late })).strikes, id).toHaveLength(0);
    // Sem `defense`, rolando: também não pega (como antes da guarda)
    for (const id of ALL) expect(play(id, at(id, { dodging: true })).strikes, id).toHaveLength(0);
    // A estocada toca em `firstAt`; rolando até um pouco depois, ela ainda pega quando o rolamento acaba
    const plain = play('thrust', at('thrust'));
    const end = plain.firstAt + 2 * DT;
    const run = play('thrust', (t) => nagiAt({ x: 0, y: 0, z: 2.5 }, t < end ? { dodging: true, defense: late } : {}));
    expect(run.strikes).toHaveLength(1);
    expect(run.strikes[0].outcome).toBe('hit');
  });
});

const hit = (over: Partial<Hit> = {}): Hit => ({ damage: 1, dirX: 0, dirZ: 1, knockback: 4.5, lift: 0.35, finisher: false, x: 0, y: 1, z: 0, attack: 'slash1', ...over });

function worldOf(ground: WorldGround): EnemyWorld {
  const def = MINASOKO;
  return {
    terrain: ground.terrain,
    waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, ground.terrain, x, y, z),
    sites: def.sites,
    gates: def.gates.map((g) => gateSiteOf(def, g)),
    ...groundObstacles(ground),
    spawn: ground.spawn,
    ...def.enemies,
  };
}

describe('defesa contra os inimigos comuns: o cambaleio (Minasoko, com física)', () => {
  let physics: Physics;
  let enemies: Enemies;
  const of = (id: EnemyKindId): Enemy => enemies.enemies.find((e) => e.kind.id === id)!;

  beforeAll(async () => {
    physics = await Physics.create();
    enemies = new Enemies({}, worldOf(buildWorldGround(physics, MINASOKO)), physics);
    physics.step(PHYSICS_STEP);
  });

  /** A Nagi a `d` m à frente dele, virada para ele, com a guarda `defense`. */
  const facing = (e: Enemy, d: number, defense: NagiDefense): NagiStealth => {
    const fx = Math.sin(e.facing);
    const fz = Math.cos(e.facing);
    return nagiAt({ x: e.position.x + fx * d, y: e.position.y, z: e.position.z + fz * d }, { defense: { ...defense, facingX: -fx, facingZ: -fz } });
  };

  /** Onde a cabeça está, na direção da frente dele (m, a partir dos pés), depois de posar. */
  const headAhead = (e: Enemy, time: number): number => {
    e.update(DT, time);
    e.object.updateMatrixWorld(true);
    const head = e.figure.bones.head.getWorldPosition(new THREE.Vector3());
    return (head.x - e.position.x) * Math.sin(e.facing) + (head.z - e.position.z) * Math.cos(e.facing);
  };

  it('aparada, a estocada do soldado o faz cambalear: não ataca, não se vira, leva o castigo de qualquer lado, e volta à luta', () => {
    const e = of('kurozumi-soldier');
    const nagi = facing(e, 2.5, PARRY);
    const rest = headAhead(e, 0);
    expect(e.attacks.start('thrust', e)).toBe(true);
    const strikes: EnemyStrike[] = [];
    for (let i = 0; i < Math.round(2 / DT) && e.combat.state !== 'stagger'; i++) {
      strikes.push(...enemies.fixedUpdate(DT, quietContext(nagi)).strikes);
      physics.step(DT);
    }
    expect(strikes.map((s) => s.outcome)).toEqual(['parried']);
    expect(e.combat.state).toBe('stagger');
    expect(e.combat.staggered).toBe(true);
    expect(e.combat.canAct).toBe(false);
    expect(e.alive).toBe(true);
    expect(e.attacks.busy).toBe(false);
    const facingThen = e.facing;
    const from = e.position.clone();

    // Cambaleando: a pose joga a cabeça para trás, e ele recua um passo
    for (let i = 0; i < Math.round(0.3 / DT); i++) {
      enemies.fixedUpdate(DT, quietContext(facing(e, 2.5, BLOCK)));
      physics.step(DT);
    }
    expect(e.combat.staggerAmount).toBeGreaterThan(0.9);
    expect(headAhead(e, 0.3)).toBeLessThan(rest - 0.05);
    const back = (from.x - e.position.x) * Math.sin(facingThen) + (from.z - e.position.z) * Math.cos(facingThen);
    expect(back).toBeGreaterThan(0.1);
    expect(back).toBeLessThan(0.6);

    // Golpe pela frente dele: vale o castigo, e ele segue cambaleando
    const hp = e.combat.hp;
    expect(e.takeHit(hit({ damage: 1, dirX: -Math.sin(e.facing), dirZ: -Math.cos(e.facing) }))).toBe(true);
    expect(e.combat.hp).toBe(hp - enemyAiConfig.punishScale);
    expect(e.lastPunish).toBe(true);
    expect(e.lastSneak).toBe(false);
    expect(e.combat.state).toBe('stagger');

    // Não ataca nem se vira, com ela bem na frente e de lado
    let attacked = false;
    for (let t = 0.3; t < defenseConfig.staggerTime - 0.05; t += DT) {
      enemies.fixedUpdate(DT, quietContext(nagiAt({ x: e.position.x + 1.5 * Math.cos(e.facing), y: e.position.y, z: e.position.z - 1.5 * Math.sin(e.facing) })));
      physics.step(DT);
      attacked ||= e.attacks.busy;
    }
    expect(attacked).toBe(false);
    expect(e.facing).toBeCloseTo(facingThen, 5);

    // Passado o cambaleio, em guarda e de volta à luta; o golpe pela frente volta a valer o normal
    for (let i = 0; i < 10; i++) {
      enemies.fixedUpdate(DT, quietContext(nagi));
      physics.step(DT);
    }
    expect(e.combat.state).not.toBe('stagger');
    expect(e.combat.canAct).toBe(true);
    expect(e.combat.staggerAmount).toBe(0);
    const hp2 = e.combat.hp;
    e.takeHit(hit({ damage: 1, dirX: -Math.sin(e.facing), dirZ: -Math.cos(e.facing) }));
    expect(e.combat.hp).toBe(hp2 - 1);
    expect(e.lastPunish).toBe(false);
  });

  it('bloqueado, o soldado não cambaleia', () => {
    const e = enemies.enemies.filter((x) => x.kind.id === 'kurozumi-soldier')[1] ?? of('kawauso');
    const id = e.kind.id === 'kawauso' ? 'lunge' : 'thrust';
    const nagi = facing(e, 2.5, BLOCK);
    expect(e.attacks.start(id, e)).toBe(true);
    const outcomes: string[] = [];
    for (let i = 0; i < Math.round(2.5 / DT) && e.attacks.busy; i++) {
      outcomes.push(...enemies.fixedUpdate(DT, quietContext(nagi)).strikes.map((s) => s.outcome));
      physics.step(DT);
      expect(e.combat.state).not.toBe('stagger');
    }
    expect(outcomes).toEqual(['blocked']);
  });

  it('a nure-onna aparada cambaleia sem sair do lugar; desmaiado ou se debatendo não cambaleia', () => {
    const n = of('nure-onna');
    const where = n.position.clone();
    expect(n.combat.stagger(0, 1)).toBe(true);
    expect(n.combat.state).toBe('stagger');
    for (let i = 0; i < 20; i++) {
      enemies.fixedUpdate(DT, quietContext(null));
      physics.step(DT);
    }
    expect(n.position.distanceTo(where)).toBeLessThan(1e-6);
    // A pose do cambaleio roda em todos os tipos (o tronco dela recua sobre a cauda)
    expect(() => n.update(DT, 0.3)).not.toThrow();
    const k = of('kawauso');
    for (let i = 0; i < enemyConfig.hp.kawauso; i++) k.takeHit(hit({ damage: 1 }));
    expect(k.combat.state).toBe('down');
    expect(k.combat.stagger(0, 1)).toBe(false);
    expect(k.combat.state).toBe('down');
  });
});
