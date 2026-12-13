import * as THREE from 'three';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { SleepDartShooter, type DartEvent } from '../src/combat/sleep-dart';
import { CombatTargets, type CombatTarget, type Hit } from '../src/combat/targets';
import { Physics, RAPIER } from '../src/core/physics';
import { PHYSICS_STEP, enemyConfig, sleepConfig } from '../src/data/config';
import { Enemies, type Enemy, type EnemyKindId, type EnemyWorld } from '../src/enemies';
import type { NoiseEvent } from '../src/enemies/enemy-ai';
import { nagiAt, quietContext } from '../src/enemies/enemy-ai';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';

const STEP = 1 / 60;

interface FakeTarget extends CombatTarget {
  readonly hits: Hit[];
  readonly slept: { seconds: number; from: { x: number; z: number } }[];
}

/** Um alvo de mentira: cápsula de 1,7 m em pé em (x, 0, z); `sleeps`: tem o `sleep` (um inimigo) ou não (um boneco). */
function fakeTarget(x: number, z: number, opts: { sleeps?: boolean; lockable?: boolean } = {}): FakeTarget {
  const hits: Hit[] = [];
  const slept: FakeTarget['slept'] = [];
  const target: FakeTarget = {
    position: { x, y: 0, z },
    radius: 0.35,
    height: 1.7,
    lockable: opts.lockable ?? true,
    alive: true,
    hits,
    slept,
    takeHit(hit) {
      hits.push(hit);
      return true;
    },
  };
  if (opts.sleeps ?? true)
    target.sleep = (seconds, from) => {
      slept.push({ seconds, from: { x: from.x, z: from.z } });
      return true;
    };
  return target;
}

/** Um chão plano (topo em y = 0), o corpo da Nagi (em volta da mão) e quem sopra, olhando para +z. */
async function setup(opts: { walls?: { size: THREE.Vector3; at: THREE.Vector3 }[]; floor?: boolean; origin?: () => { from: THREE.Vector3; facing: number } } = {}) {
  const physics = await Physics.create();
  if (opts.floor ?? true) physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
  for (const w of opts.walls ?? []) physics.addFixedBox(w.size, w.at);
  const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
  physics.step(STEP);
  const targets = new CombatTargets();
  const scene = new THREE.Scene();
  const events: DartEvent[] = [];
  const state = { lock: null as CombatTarget | null };
  const dart = new SleepDartShooter({
    physics,
    scene,
    targets,
    origin: opts.origin ?? (() => ({ from: new THREE.Vector3(0, 1.35, 0), facing: 0 })),
    lockTarget: () => state.lock,
    ignore: () => nagi,
    onEvent: (e) => events.push(e),
  });
  const fly = (seconds: number): NoiseEvent[] => {
    const noises: NoiseEvent[] = [];
    for (let t = 0; t < seconds; t += STEP) {
      noises.push(...dart.fixedUpdate(STEP));
      dart.render(STEP);
    }
    return noises;
  };
  return { physics, targets, scene, events, state, dart, fly };
}

describe('dardo de sono: mira, voo e acerto', () => {
  it('acerta o alvo travado (mesmo fora da frente) e o faz dormir, sem dano e sem barulho', async () => {
    const { targets, scene, events, state, dart, fly } = await setup();
    const t = fakeTarget(7, 12);
    const other = fakeTarget(0, 10);
    targets.add(t);
    targets.add(other);
    state.lock = t;
    expect(dart.can()).toBe(true);
    expect(dart.use()).toBe(true);
    expect(dart.flying).toBe(1);
    expect(scene.children).toHaveLength(1);
    // Logo depois, ainda esperando a vez
    expect(dart.can()).toBe(false);
    const noises = fly(1);
    expect(t.slept).toHaveLength(1);
    expect(t.slept[0].seconds).toBe(sleepConfig.seconds);
    expect(t.slept[0].from.x).toBeCloseTo(0, 5);
    expect(t.slept[0].from.z).toBeCloseTo(0, 5);
    expect(t.hits).toHaveLength(0);
    expect(other.slept).toHaveLength(0);
    expect(noises).toEqual([]);
    expect(events.map((e) => e.kind)).toEqual(['blow', 'target']);
    expect(events[1].target).toBe(t);
    expect(events[1].slept).toBe(true);
    // Acertou: some (não fica nada na cena)
    expect(dart.flying).toBe(0);
    expect(scene.children).toHaveLength(0);
    expect(dart.can()).toBe(true);
  });

  it('voa reto e rápido: chega a 20 m em ~0,5 s, sem quase cair', async () => {
    const { targets, events, state, dart, fly } = await setup();
    const t = fakeTarget(0, 20);
    targets.add(t);
    state.lock = t;
    dart.use();
    fly(0.45);
    expect(t.slept).toHaveLength(0);
    fly(0.15);
    expect(t.slept).toHaveLength(1);
    // No pescoço (ou perto): a mira compensa a pouca queda
    expect(events[1].y).toBeGreaterThan(1);
    expect(events[1].y).toBeLessThan(1.6);
  });

  it('sem trava, a ajuda de mira pega o alvo do cone e ignora o de fora', async () => {
    const { targets, dart, fly } = await setup();
    const inCone = fakeTarget(2, 12);
    const outside = fakeTarget(6, 8);
    targets.add(inCone);
    targets.add(outside);
    dart.use();
    fly(1);
    expect(inCone.slept).toHaveLength(1);
    expect(outside.slept).toHaveLength(0);
  });

  it('quem não dorme (um boneco, uma lanterna) não sente nada: nem dano', async () => {
    const { targets, events, state, dart, fly } = await setup();
    const dummy = fakeTarget(0, 8, { sleeps: false });
    targets.add(dummy);
    state.lock = dummy;
    dart.use();
    expect(fly(1)).toEqual([]);
    expect(dummy.hits).toHaveLength(0);
    expect(events.map((e) => e.kind)).toEqual(['blow', 'target']);
    expect(events[1].slept).toBe(false);
  });

  it('errou (bateu na parede): some, sem item no chão, sem barulho', async () => {
    const { scene, events, dart, fly } = await setup({ walls: [{ size: new THREE.Vector3(6, 4, 0.5), at: new THREE.Vector3(0, 2, 10) }] });
    dart.use();
    const noises = fly(1);
    expect(noises).toEqual([]);
    expect(dart.flying).toBe(0);
    expect(scene.children).toHaveLength(0);
    expect(events.map((e) => e.kind)).toEqual(['blow', 'miss']);
    expect(events[1].z).toBeCloseTo(9.75, 1);
  });

  it('sem nada na frente, voa reto, perde a força e cai no chão; nada fica para trás', async () => {
    // Um chão maior (o dardo vai longe)
    const { scene, events, dart, fly } = await setup({ walls: [{ size: new THREE.Vector3(400, 1, 400), at: new THREE.Vector3(0, -0.5, 0) }] });
    dart.use();
    const noises = fly(sleepConfig.maxLife + 0.5);
    expect(noises).toEqual([]);
    expect(dart.flying).toBe(0);
    expect(scene.children).toHaveLength(0);
    const miss = events.find((e) => e.kind === 'miss')!;
    expect(miss).toBeDefined();
    expect(miss.z).toBeGreaterThan(sleepConfig.maxRange);
  });

  it('clear() some com o dardo no ar', async () => {
    const { scene, dart } = await setup();
    dart.use();
    dart.clear();
    expect(dart.flying).toBe(0);
    expect(scene.children).toHaveLength(0);
    expect(dart.can()).toBe(true);
  });
});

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

const hit = (over: Partial<Hit> = {}): Hit => ({ damage: 1, dirX: 0, dirZ: 1, knockback: 4.5, lift: 0.35, finisher: false, x: 0, y: 1, z: 0, attack: 'slash1', ...over });

describe('dardo de sono: os inimigos (Minasoko)', () => {
  let world: EnemyWorld;
  let enemies: Enemies;
  const fresh = (): Enemies => (enemies = new Enemies({}, world));
  const of = (id: EnemyKindId): Enemy => enemies.enemies.find((e) => e.kind.id === id)!;
  /** Um ponto atrás dele, a `d` m (de onde veio o dardo). */
  const behind = (e: Enemy, d = 6) => ({ x: e.position.x - Math.sin(e.facing) * d, z: e.position.z - Math.cos(e.facing) * d });
  /** Passos fixos de um inimigo só, com a Nagi em `nagi` (ou fora). Devolve as cabeças que ele teve. */
  const run = (e: Enemy, seconds: number, nagi: { x: number; y: number; z: number } | null = null): Set<string> => {
    const seen = new Set<string>();
    const n = Math.round(seconds / PHYSICS_STEP);
    for (let i = 0; i < n; i++) {
      e.fixedUpdate(PHYSICS_STEP, quietContext(nagi ? nagiAt(nagi) : null), [], null);
      seen.add(e.brain.awareness);
    }
    return seen;
  };

  beforeAll(async () => {
    const physics = await Physics.create();
    world = worldOf(buildWorldGround(physics, MINASOKO));
  });

  it('o soldado na ronda dorme sem alarme: cai de lado, sai da trava, avisa o corpo no chão e não perde vida', () => {
    fresh();
    const e = of('kurozumi-soldier');
    expect(e.brain.awareness).toBe('patrol');
    const hp = e.combat.hp;
    const onHit = vi.spyOn(e.brain, 'onHit');
    expect(e.sleep(sleepConfig.seconds, behind(e))).toBe(true);
    expect(onHit).not.toHaveBeenCalled();
    expect(e.combat.state).toBe('down');
    expect(e.combat.asleep).toBe(true);
    expect(e.alive).toBe(false);
    expect(e.combat.hp).toBe(hp);
    // Tomba de lado (perpendicular a para onde olhava)
    const side = e.combat.fallX * Math.sin(e.facing) + e.combat.fallZ * Math.cos(e.facing);
    expect(Math.abs(side)).toBeLessThan(1e-6);
    expect(e.combat.takeEvents().map((ev) => ev.kind)).toEqual(['down']);
    const targets = new CombatTargets();
    enemies.addTo(targets);
    expect(targets.lockable()).not.toContain(e);
    // Já dormindo: outro dardo não faz nada
    expect(e.sleep(sleepConfig.seconds, behind(e))).toBe(false);
    // Dorme o tempo todo sem nunca ficar em alerta; caído, a cabeça só larga a ronda
    const seen = run(e, sleepConfig.seconds - 1);
    expect(seen.has('alert')).toBe(false);
    expect(e.combat.state).toBe('down');
    expect(e.combat.fallen).toBeCloseTo(1, 5);
    // Passado o sono, levanta (o 'rise') e volta a ficar de pé
    run(e, 1.2);
    expect(e.combat.state).toBe('rising');
    expect(e.combat.asleep).toBe(false);
    expect(e.combat.takeEvents().map((ev) => ev.kind)).toContain('rise');
    run(e, enemyConfig.riseTime + 0.1);
    expect(e.combat.state).toBe('ok');
    expect(e.alive).toBe(true);
    expect(e.brain.awareness).not.toBe('alert');
  });

  it('o sono não cura: ferido antes, levanta com a vida que tinha', () => {
    fresh();
    const e = of('kurozumi-soldier');
    e.combat.hp = 3;
    e.sleep(5, behind(e));
    const far = { x: e.position.x + 40, y: e.position.y, z: e.position.z };
    for (let t = 0; t < 5.2 + enemyConfig.riseTime + 0.2; t += PHYSICS_STEP) e.combat.fixedUpdate(PHYSICS_STEP, far, null);
    expect(e.combat.state).toBe('ok');
    expect(e.combat.hp).toBe(3);
  });

  it('acorda pelo relógio do sono, mesmo com a Nagi do lado (o desmaio esperaria ela se afastar)', () => {
    fresh();
    const e = of('kurozumi-soldier');
    e.sleep(10, behind(e));
    const near = { x: e.position.x + 1.5, y: e.position.y, z: e.position.z };
    for (let t = 0; t < 10.2; t += PHYSICS_STEP) e.combat.fixedUpdate(PHYSICS_STEP, near, null);
    expect(e.combat.state).toBe('rising');
  });

  it('em alerta, o dardo só deixa tonto: lento por uns segundos, sem dormir', () => {
    fresh();
    const e = of('kurozumi-soldier');
    e.brain.onHit(hit({ x: e.position.x, z: e.position.z }));
    expect(e.brain.awareness).toBe('alert');
    const slow = vi.spyOn(e, 'slow');
    expect(e.sleep(sleepConfig.seconds, behind(e))).toBe(false);
    expect(slow).toHaveBeenCalledWith(sleepConfig.dazeFactor, sleepConfig.dazeSeconds);
    expect(e.combat.state).toBe('ok');
    expect(e.alive).toBe(true);
  });

  it('a nure-onna não dorme', () => {
    fresh();
    const n = of('nure-onna');
    expect(n).toBeDefined();
    const slow = vi.spyOn(n, 'slow');
    expect(n.sleep(sleepConfig.seconds, behind(n))).toBe(false);
    expect(slow).not.toHaveBeenCalled();
    expect(n.combat.state).toBe('ok');
    expect(n.alive).toBe(true);
  });

  it('o dardo de verdade, soprado por trás, põe o soldado da ronda para dormir', async () => {
    fresh();
    const e = of('kurozumi-soldier');
    const from = behind(e, 6);
    // Sem chão na física: só o dardo, a Nagi e o alvo (o soldado do mapa)
    const { targets, events, state, dart, fly } = await setup({
      floor: false,
      origin: () => ({ from: new THREE.Vector3(from.x, e.position.y + 1.35, from.z), facing: e.facing }),
    });
    targets.add(e);
    state.lock = e;
    dart.use();
    expect(fly(1)).toEqual([]);
    expect(events.map((ev) => ev.kind)).toEqual(['blow', 'target']);
    expect(events[1].slept).toBe(true);
    expect(e.combat.asleep).toBe(true);
    expect(e.brain.awareness).not.toBe('alert');
  });
});
