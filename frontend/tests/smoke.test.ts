import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { Lobber } from '../src/combat/lob';
import { SmokeBombThrower, type SmokeBombEvent } from '../src/combat/smoke-bomb';
import { CombatTargets, type CombatTarget } from '../src/combat/targets';
import { Physics, RAPIER } from '../src/core/physics';
import { PHYSICS_STEP, enemyAiConfig, smokeConfig } from '../src/data/config';
import { nagiAt, quietContext } from '../src/enemies/enemy-ai';
import { EnemyBrain } from '../src/enemies/enemy-brain';
import { perceive, type SenseBody } from '../src/enemies/enemy-senses';
import { TACTICS } from '../src/enemies/enemy-tactics';
import { SmokeFx } from '../src/render/smoke-fx';
import { SmokeField, segmentHitsCylinder } from '../src/world/smoke';
import { StealthField, type StealthBody, type StealthSource } from '../src/world/stealth';

const STEP = PHYSICS_STEP;

/** Anda o campo `seconds` segundos, em passos fixos. */
function age(field: SmokeField, seconds: number): void {
  for (let t = 0; t < seconds - 1e-9; t += STEP) field.fixedUpdate(STEP);
}

/** Uma nuvem cheia em (0, 0, 0). */
function fullCloud(): SmokeField {
  const field = new SmokeField();
  field.burst({ x: 0, y: 0, z: 0 });
  age(field, 2);
  return field;
}

function source(smoke: SmokeField | null): StealthSource {
  return { lights: () => [], ambient: () => 1, tallGrassAt: () => false, smoke: () => smoke };
}

function body(x: number, z: number, over: Partial<StealthBody> = {}): StealthBody {
  return { feet: { x, y: 0, z }, velocity: { x: 0, y: 0, z: 0 }, crouching: false, dodging: false, grounded: true, radius: 0.3, height: 1.6, ...over };
}

describe('a nuvem de fumaça', () => {
  it('segmento contra o cilindro: atravessa, entra, sai, passa por cima e ao lado', () => {
    const hit = (ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean => segmentHitsCylinder(ax, ay, az, bx, by, bz, 0, 0, 2, 0, 2.5);
    expect(hit(-5, 1, 0, 5, 1, 0)).toBe(true); // de um lado ao outro
    expect(hit(0, 1, 0, 8, 1, 0)).toBe(true); // de dentro para fora
    expect(hit(-1, 1, -1, 1, 1, 1)).toBe(true); // todo dentro
    expect(hit(-5, 1, 3, 5, 1, 3)).toBe(false); // ao lado
    expect(hit(-5, 3, 0, 5, 3, 0)).toBe(false); // por cima
    expect(hit(-5, 4, 0, 5, -1, 0)).toBe(true); // descendo, atravessa
    expect(hit(-5, 1, 0, -2.5, 1, 0)).toBe(false); // para antes
    expect(hit(1, -3, 0, 1, 5, 0)).toBe(true); // em pé, dentro do círculo
    expect(hit(3, -3, 0, 3, 5, 0)).toBe(false); // em pé, fora
  });

  it('cresce depressa até ~4 m, dura ~8 s, afina no fim e some', () => {
    const field = new SmokeField();
    field.burst({ x: 0, y: 0, z: 0 });
    const c = field.clouds[0];
    expect(c.radius).toBeLessThan(smokeConfig.radius * 0.5);
    age(field, smokeConfig.grow + 0.05);
    expect(c.radius).toBeCloseTo(smokeConfig.radius, 1);
    expect(c.density).toBe(1);
    age(field, smokeConfig.life - smokeConfig.fade - smokeConfig.grow + 1);
    expect(c.radius).toBeLessThan(smokeConfig.radius);
    expect(c.density).toBeLessThan(1);
    age(field, smokeConfig.fade);
    expect(field.clouds).toHaveLength(0);
  });

  it('blocks e inside: um volume baixo e largo, do chão a ~2,5 m', () => {
    const field = fullCloud();
    expect(field.inside(0, 1, 0)).toBe(true);
    expect(field.inside(3.5, 0.2, 0)).toBe(true);
    expect(field.inside(4.5, 1, 0)).toBe(false);
    expect(field.inside(0, smokeConfig.height + 0.3, 0)).toBe(false);
    expect(field.blocks(-10, 1.6, 0, 10, 1.6, 0)).toBe(true);
    expect(field.blocks(-10, 1.6, 6, 10, 1.6, 6)).toBe(false);
    // De cima de uma torre, por sobre a nuvem
    expect(field.blocks(-10, 8, 0, 10, 8, 0)).toBe(false);
    // Quem está dentro não vê fora
    expect(field.blocks(0, 1.6, 0, 10, 1.6, 0)).toBe(true);
  });

  it('no estouro ainda não tapa nada (quem olha vê estourar); acabou, não tapa mais', () => {
    const field = new SmokeField();
    field.burst({ x: 0, y: 0, z: 0 });
    field.fixedUpdate(STEP);
    expect(field.blocks(-10, 1, 0, 10, 1, 0)).toBe(false);
    expect(field.takeBursts()).toEqual([{ x: 0, y: 0, z: 0 }]);
    expect(field.takeBursts()).toEqual([]);
    age(field, smokeConfig.thicken + 0.05);
    expect(field.blocks(-10, 1, 0, 10, 1, 0)).toBe(true);
    age(field, smokeConfig.life);
    expect(field.blocks(-10, 1, 0, 10, 1, 0)).toBe(false);
    expect(field.inside(0, 1, 0)).toBe(false);
  });

  it('com nuvens demais some a mais velha; clear limpa tudo', () => {
    const field = new SmokeField();
    for (let i = 0; i <= smokeConfig.maxClouds; i++) field.burst({ x: i * 20, y: 0, z: 0 });
    expect(field.clouds).toHaveLength(smokeConfig.maxClouds);
    expect(field.clouds[0].x).toBe(20);
    field.clear();
    expect(field.clouds).toHaveLength(0);
    expect(field.takeBursts()).toEqual([]);
  });
});

describe('a fumaça na furtividade', () => {
  it('a linha de visão não atravessa a nuvem (sem física, a fumaça ainda conta)', () => {
    const smoke = fullCloud();
    const stealth = new StealthField(null, source(smoke));
    expect(stealth.lineOfSight(-10, 1.6, 0, 10, 1, 0)).toBe(false);
    expect(stealth.lineOfSight(-10, 1.6, 8, 10, 1, 8)).toBe(true);
    smoke.clear();
    expect(stealth.lineOfSight(-10, 1.6, 0, 10, 1, 0)).toBe(true);
  });

  it('dentro da nuvem ela fica escondida, em pé ou agachada; fora, não', () => {
    const stealth = new StealthField(null, source(fullCloud()));
    const inside = stealth.describe(body(1, 1), 0);
    expect(inside.hidden).toBe(true);
    expect(inside.visibility).toBe(0);
    expect(stealth.describe(body(1, 1, { crouching: true, height: 1.1 }), 0).hidden).toBe(true);
    expect(stealth.describe(body(9, 0), 0).hidden).toBe(false);
  });

  it('o soldado em alerta que a perde atrás da fumaça passa à busca', () => {
    const smoke = new SmokeField();
    const world = new StealthField(null, source(smoke));
    const soldier: SenseBody = { position: new THREE.Vector3(0, 0, 0), facing: 0, headYaw: 0, height: 1.75 };
    const tactics = TACTICS['kurozumi-soldier'];
    const her = { x: 0, y: 0, z: 9 };
    const brain = new EnemyBrain(null);
    brain.hearAlarm(her);
    expect(brain.awareness).toBe('alert');
    const run = (seconds: number): void => {
      for (let t = 0; t < seconds; t += STEP) {
        smoke.fixedUpdate(STEP);
        const ctx = quietContext(nagiAt(her), world);
        brain.fixedUpdate(STEP, perceive(soldier, tactics, ctx, []), ctx);
      }
    };
    // À vista, fica em alerta
    run(1);
    expect(perceive(soldier, tactics, quietContext(nagiAt(her), world), []).sees).toBe(true);
    expect(brain.awareness).toBe('alert');
    // A fumaça entre os dois: não a vê mais e, passado o tempo de perder, procura
    smoke.burst({ x: 0, y: 0, z: 4.5 });
    run(0.5);
    expect(perceive(soldier, tactics, quietContext(nagiAt(her), world), []).sees).toBe(false);
    expect(brain.awareness).toBe('alert');
    run(enemyAiConfig.loseTime);
    expect(brain.awareness).toBe('search');
  });
});

describe('a bomba de fumaça', () => {
  /** Chão plano (topo em y = 0), ela na origem olhando para +z, a mão a 1,35 m. */
  async function setup(walls: { size: THREE.Vector3; at: THREE.Vector3 }[] = []) {
    const physics = await Physics.create();
    physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
    for (const w of walls) physics.addFixedBox(w.size, w.at);
    const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
    physics.step(STEP);
    const state = { lock: null as CombatTarget | null };
    const lob = new Lobber({
      physics,
      scene: new THREE.Scene(),
      targets: new CombatTargets(),
      origin: () => ({ from: new THREE.Vector3(0, 1.35, 0), facing: 0 }),
      lockTarget: () => state.lock,
      ignore: () => nagi,
    });
    const smoke = new SmokeField();
    const events: SmokeBombEvent[] = [];
    const bomb = new SmokeBombThrower({ lob, smoke, feet: () => ({ x: 0, y: 0, z: 0 }), lockTarget: () => state.lock, onEvent: (e) => events.push(e) });
    const fly = (seconds: number) => {
      const noises = [];
      for (let t = 0; t < seconds; t += STEP) {
        lob.fixedUpdate(STEP);
        noises.push(...bomb.fixedUpdate(STEP));
        smoke.fixedUpdate(STEP);
      }
      return noises;
    };
    return { lob, smoke, bomb, events, state, fly };
  }

  const target = (x: number, z: number): CombatTarget => ({ position: { x, y: 0, z }, radius: 0.35, height: 1.7, lockable: true, alive: true, takeHit: () => true });

  it('voa em arco e estoura onde cai, com um "puf" baixinho', async () => {
    const { bomb, smoke, events, fly, lob } = await setup();
    expect(bomb.can()).toBe(true);
    expect(bomb.use()).toBe(true);
    expect(lob.flying).toBe(1);
    expect(smoke.clouds).toHaveLength(0);
    expect(bomb.can()).toBe(false);
    const noises = fly(3);
    expect(smoke.clouds).toHaveLength(1);
    const c = smoke.clouds[0];
    expect(c.z).toBeGreaterThan(smokeConfig.ahead - 0.8);
    expect(c.z).toBeLessThan(smokeConfig.ahead + 0.8);
    expect(c.y).toBeCloseTo(0, 1);
    expect(events.map((e) => e.kind)).toEqual(['throw', 'burst']);
    expect(noises).toHaveLength(1);
    expect(noises[0].radius).toBe(smokeConfig.noiseRadius);
    expect(smoke.takeBursts()).toHaveLength(1);
    expect(bomb.can()).toBe(true);
  });

  it('com o alvo travado logo ao lado, estoura aos pés dela na hora, sem voo', async () => {
    const { bomb, smoke, events, state, lob } = await setup();
    state.lock = target(1, 1);
    expect(bomb.use()).toBe(true);
    expect(lob.flying).toBe(0);
    expect(smoke.clouds).toHaveLength(1);
    expect(smoke.clouds[0].x).toBe(0);
    expect(smoke.clouds[0].z).toBe(0);
    expect(events.map((e) => e.kind)).toEqual(['burst']);
    expect(bomb.can()).toBe(false);
  });

  it('com o alvo travado longe, voa até os pés dele', async () => {
    const { bomb, smoke, state, fly } = await setup();
    state.lock = target(3, 6);
    bomb.use();
    fly(3);
    expect(Math.hypot(smoke.clouds[0].x - 3, smoke.clouds[0].z - 6)).toBeLessThan(0.8);
  });

  it('batendo numa parede, a nuvem nasce no chão, do lado de cá', async () => {
    const { bomb, smoke, fly } = await setup([{ size: new THREE.Vector3(6, 4, 0.4), at: new THREE.Vector3(0, 2, 4) }]);
    bomb.use();
    fly(3);
    const c = smoke.clouds[0];
    expect(c.z).toBeLessThan(3.8);
    expect(c.y).toBeCloseTo(0, 1);
  });
});

describe('o desenho da fumaça', () => {
  it('cada nuvem pega seus fumos do pool e devolve quando some', () => {
    const scene = new THREE.Scene();
    const fx = new SmokeFx(scene);
    const field = new SmokeField();
    fx.update(1 / 60, field);
    expect(fx.active).toBe(0);
    field.burst({ x: 0, y: 0, z: 0 });
    field.burst({ x: 10, y: 0, z: 0 });
    fx.update(1 / 60, field);
    expect(fx.active).toBe(2 * smokeConfig.puffs);
    expect(fx.active).toBeLessThanOrEqual(400);
    age(field, smokeConfig.life + 0.1);
    fx.update(1 / 60, field);
    expect(fx.active).toBe(0);
    fx.dispose();
    expect(scene.children).toHaveLength(0);
  });
});
