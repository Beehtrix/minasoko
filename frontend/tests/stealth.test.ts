import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics, RAPIER } from '../src/core/physics';
import { stealthConfig } from '../src/data/config';
import { nagiAt, quietContext, type EnemyAiContext, type NoiseEvent } from '../src/enemies/enemy-ai';
import { perceive, type SenseBody } from '../src/enemies/enemy-senses';
import { TACTICS, type Tactics } from '../src/enemies/enemy-tactics';
import { TallGrassIndex, type GrassSpot } from '../src/world/grass';
import type { LightCircle } from '../src/world/lanterns';
import { StealthField, movementFactor, noiseOf, sightIgnored, type StealthBody, type StealthSource } from '../src/world/stealth';

/** A Nagi parada na origem, em pé. */
function body(over: Partial<StealthBody> & { speed?: number } = {}): StealthBody {
  const { speed = 0, ...rest } = over;
  return { feet: { x: 0, y: 0, z: 0 }, velocity: { x: speed, y: 0, z: 0 }, crouching: false, dodging: false, grounded: true, radius: 0.3, height: 1.6, ...rest };
}

function source(over: Partial<{ ambient: number; lights: LightCircle[]; tall: (x: number, z: number) => boolean }> = {}): StealthSource {
  return { lights: () => over.lights ?? [], ambient: () => over.ambient ?? 1, tallGrassAt: over.tall ?? (() => false) };
}

/** Um soldado em `at`, olhando para `facing` (0 = +z). */
function watcher(at: [number, number, number] = [0, 0, 0], facing = 0, headYaw = 0): SenseBody {
  return { position: new THREE.Vector3(...at), facing, headYaw, height: 1.75 };
}

const soldier: Tactics = TACTICS['kurozumi-soldier'];

describe('visibilidade da Nagi', () => {
  it('na luz mais que no escuro; a lanterna acende em volta e apaga até a borda', () => {
    const lit = new StealthField(null, source());
    const dark = new StealthField(null, source({ ambient: 0.1, lights: [{ x: 10, z: 0, radius: 5 }] }));
    expect(lit.describe(body(), 0).visibility).toBeCloseTo(stealthConfig.stillFactor);
    expect(dark.describe(body(), 0).visibility).toBeCloseTo(0.1 * stealthConfig.stillFactor);
    expect(dark.lightAt(10, 0, 0)).toBe(1);
    expect(dark.lightAt(12.9, 0, 0)).toBe(1);
    const edge = dark.lightAt(14, 0, 0);
    expect(edge).toBeGreaterThan(0.1);
    expect(edge).toBeLessThan(1);
    expect(dark.lightAt(20, 0, 0)).toBeCloseTo(0.1);
  });

  it('agachada vale menos que a metade, correndo vale mais, parada menos', () => {
    const field = new StealthField(null, source());
    const standing = field.describe(body({ speed: 2 }), 0).visibility;
    expect(standing).toBeCloseTo(1);
    expect(stealthConfig.crouchFactor).toBeLessThanOrEqual(0.5);
    expect(field.describe(body({ speed: 2, crouching: true }), 0).visibility).toBeCloseTo(stealthConfig.crouchFactor);
    expect(movementFactor(0)).toBe(stealthConfig.stillFactor);
    expect(movementFactor(6)).toBe(stealthConfig.runFactor);
    const dim = new StealthField(null, source({ ambient: 0.4 }));
    expect(dim.describe(body({ speed: 6 }), 0).visibility).toBeCloseTo(0.6);
    expect(dim.describe(body({ speed: 6 }), 0).visibility).toBeGreaterThan(dim.describe(body({ speed: 2 }), 0).visibility);
  });

  it('na água até a cintura fica mais difícil de ver', () => {
    const field = new StealthField(null, source());
    expect(field.describe(body({ speed: 2 }), 0.5).visibility).toBeLessThan(field.describe(body({ speed: 2 }), 0).visibility);
  });

  it('agachada no capim alto some; em pé no capim, não', () => {
    const field = new StealthField(null, source({ tall: (x) => x < 1 }));
    const hid = field.describe(body({ crouching: true }), 0);
    expect(hid.hidden).toBe(true);
    expect(hid.visibility).toBe(0);
    expect(field.describe(body(), 0).hidden).toBe(false);
    expect(field.describe(body({ crouching: true, feet: { x: 5, y: 0, z: 0 } }), 0).hidden).toBe(false);
  });

  it('agachada debaixo de um deque some; ao lado dele, não; e o próprio corpo não conta', async () => {
    const physics = await Physics.create();
    physics.addFixedBox(new THREE.Vector3(3, 0.2, 3), new THREE.Vector3(0, 1.8, 0));
    const own = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.4, 0.3).setTranslation(6, 0.7, 0));
    sightIgnored.add(own.handle);
    physics.step(1 / 60);
    const field = new StealthField(physics, source());
    const crouched = (x: number): StealthBody => body({ crouching: true, height: 1.1, feet: { x, y: 0, z: 0 } });
    expect(field.describe(crouched(0), 0).hidden).toBe(true);
    expect(field.describe(body({ feet: { x: 0, y: 0, z: 0 } }), 0).hidden).toBe(false);
    expect(field.describe(crouched(6), 0).hidden).toBe(false);
    sightIgnored.delete(own.handle);
  });
});

describe('o capim alto da grama', () => {
  it('acha os tufos altos perto, e só eles', () => {
    const spot = (piece: GrassSpot['piece'], x: number, z: number): GrassSpot => ({ piece, x, y: 0, z, yaw: 0, scale: 1, rank: 0 });
    const index = new TallGrassIndex([spot('tall_a', 3.9, 4.1), spot('tuft_a', 10, 10)]);
    expect(index.near(4.3, 4.2, 0.75)).toBe(true);
    expect(index.near(4, 3.9, 0.75)).toBe(true);
    expect(index.near(5.5, 4, 0.75)).toBe(false);
    expect(index.near(10, 10, 0.75)).toBe(false);
  });
});

describe('o que um inimigo vê', () => {
  it('vê no cone da frente e não por trás; a cabeça virada leva o cone junto', () => {
    const nagi = nagiAt({ x: 0, y: 0, z: 6 });
    const front = perceive(watcher(), soldier, quietContext(nagi), []);
    expect(front.sees).toBe(true);
    expect(front.sight).toBeGreaterThan(0);
    expect(front.seenAt).toEqual({ x: 0, y: 0, z: 6 });
    expect(perceive(watcher([0, 0, 0], Math.PI), soldier, quietContext(nagi), []).sees).toBe(false);
    expect(perceive(watcher([0, 0, 0], Math.PI / 2), soldier, quietContext(nagi), []).sees).toBe(false);
    expect(perceive(watcher([0, 0, 0], Math.PI / 2, -Math.PI / 2), soldier, quietContext(nagi), []).sees).toBe(true);
  });

  it('mais perto e no meio do cone, vê mais', () => {
    const near = perceive(watcher(), soldier, quietContext(nagiAt({ x: 0, y: 0, z: 3 })), []).sight;
    const far = perceive(watcher(), soldier, quietContext(nagiAt({ x: 0, y: 0, z: 11 })), []).sight;
    const side = perceive(watcher(), soldier, quietContext(nagiAt({ x: 2.6, y: 0, z: 3 })), []).sight;
    expect(near).toBeGreaterThan(far);
    expect(near).toBeGreaterThan(side);
  });

  it('o alcance encolhe com pouca visibilidade', () => {
    const at = { x: 0, y: 0, z: 10 };
    expect(perceive(watcher(), soldier, quietContext(nagiAt(at, { visibility: 1 })), []).sees).toBe(true);
    expect(perceive(watcher(), soldier, quietContext(nagiAt(at, { visibility: 0.2 })), []).sees).toBe(false);
    expect(perceive(watcher(), soldier, quietContext(nagiAt({ x: 0, y: 0, z: 4 }, { visibility: 0.2 })), []).sees).toBe(true);
  });

  it('escondida, ninguém vê, a não ser encostando', () => {
    const ctx = (z: number): EnemyAiContext => quietContext(nagiAt({ x: 0, y: 0, z }, { hidden: true, visibility: 0 }));
    expect(perceive(watcher(), soldier, ctx(2), []).sees).toBe(false);
    expect(perceive(watcher(), soldier, ctx(0.6), []).sees).toBe(true);
  });

  it('a nure-onna sente quem chega por trás; o soldado, não', () => {
    const behind = quietContext(nagiAt({ x: 0, y: 0, z: -5 }));
    expect(perceive(watcher(), TACTICS['nure-onna'], behind, []).sees).toBe(true);
    expect(perceive(watcher(), soldier, behind, []).sees).toBe(false);
    expect(perceive(watcher(), TACTICS['nure-onna'], quietContext(nagiAt({ x: 0, y: 0, z: -9 })), []).sees).toBe(false);
  });

  it('o funayūrei só vê a Nagi na água ou perto dele', () => {
    const funa = TACTICS.funayurei;
    expect(perceive(watcher(), funa, quietContext(nagiAt({ x: 0, y: 0, z: 8 })), []).sees).toBe(false);
    expect(perceive(watcher(), funa, quietContext(nagiAt({ x: 0, y: 0, z: 8 }, { water: 0.2 })), []).sees).toBe(true);
    expect(perceive(watcher(), funa, quietContext(nagiAt({ x: 0, y: 0, z: 3 })), []).sees).toBe(true);
  });

  describe('linha de visão', () => {
    let physics: Physics;
    let ghost: RAPIER.Collider;
    beforeAll(async () => {
      physics = await Physics.create();
      physics.addFixedBox(new THREE.Vector3(4, 3, 0.4), new THREE.Vector3(0, 1.5, 4));
      ghost = physics.world.createCollider(RAPIER.ColliderDesc.cuboid(2, 1.5, 0.2).setTranslation(10, 1.5, 4));
      sightIgnored.add(ghost.handle);
      physics.step(1 / 60);
    });

    it('uma parede tapa; um corpo ignorado, não', () => {
      const field = new StealthField(physics, source());
      expect(field.lineOfSight(0, 1.6, 0, 0, 1.1, 8)).toBe(false);
      expect(field.lineOfSight(10, 1.6, 0, 10, 1.1, 8)).toBe(true);
      expect(field.lineOfSight(-5, 1.6, 0, -5, 1.1, 8)).toBe(true);
      expect(perceive(watcher(), soldier, quietContext(nagiAt({ x: 0, y: 0, z: 8 }), field), []).sees).toBe(false);
      expect(perceive(watcher([10, 0, 0]), soldier, quietContext(nagiAt({ x: 10, y: 0, z: 8 }), field), []).sees).toBe(true);
    });
  });

  it('vê o Mogu perto e à frente; e o companheiro caído mais perto, sem contar a si mesmo', () => {
    const base = quietContext(null);
    const mogu = (z: number, present = true): EnemyAiContext => ({ ...base, mogu: { x: 0, y: 0, z, present } });
    expect(perceive(watcher(), soldier, mogu(5), []).seesMogu).toBe(true);
    expect(perceive(watcher(), soldier, mogu(12), []).seesMogu).toBe(false);
    expect(perceive(watcher(), soldier, mogu(-5), []).seesMogu).toBe(false);
    expect(perceive(watcher(), soldier, mogu(5, false), []).seesMogu).toBe(false);
    const fallen = [{ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: 9 }, { x: 1, y: 0, z: 5 }, { x: 0, y: 0, z: -3 }];
    expect(perceive(watcher(), soldier, base, fallen).fallenAt).toEqual({ x: 1, y: 0, z: 5 });
    expect(perceive(watcher(), soldier, base, [{ x: 0, y: 0, z: 0 }]).fallenAt).toBeNull();
  });
});

describe('o que um inimigo ouve', () => {
  const noise = (z: number, radius: number, strength = 1): NoiseEvent => ({ x: 0, y: 0, z, radius, strength, source: 'run' });
  const ctx = (...noises: NoiseEvent[]): EnemyAiContext => ({ ...quietContext(null), noises });

  it('ouve dentro do raio, mais perto mais forte, e nada além', () => {
    const kawauso = TACTICS.kawauso;
    const plain: Tactics = { ...kawauso, hearing: 1 };
    const near = perceive(watcher(), plain, ctx(noise(-1, 6)), []);
    expect(near.heard).toBeCloseTo(1);
    expect(near.heardAt).toEqual({ x: 0, y: 0, z: -1 });
    const mid = perceive(watcher(), plain, ctx(noise(-4.5, 6)), []).heard;
    expect(mid).toBeGreaterThan(0);
    expect(mid).toBeLessThan(1);
    expect(perceive(watcher(), plain, ctx(noise(-6.5, 6)), []).heard).toBe(0);
    expect(perceive(watcher(), plain, ctx(noise(-6.5, 6)), []).heardAt).toBeNull();
    // O mais forte vence
    expect(perceive(watcher(), plain, ctx(noise(-5, 6), noise(2, 6, 0.8)), []).heardAt).toEqual({ x: 0, y: 0, z: 2 });
  });

  it('o ouvido do tipo estica ou encolhe o raio', () => {
    const far = ctx(noise(-6.5, 6));
    expect(perceive(watcher(), TACTICS.kawauso, far, []).heard).toBeGreaterThan(0);
    expect(perceive(watcher(), TACTICS['kurozumi-soldier'], ctx(noise(-4.5, 6)), []).heard).toBe(0);
  });

  it('uma lanterna que apaga perto é um ruído forte no lugar dela; longe, nada', () => {
    const near = perceive(watcher(), soldier, { ...quietContext(null), doused: [{ x: 5, y: 2, z: 5 }] }, []);
    expect(near.heard).toBeGreaterThanOrEqual(0.6);
    expect(near.heardAt).toEqual({ x: 5, y: 2, z: 5 });
    expect(perceive(watcher(), soldier, { ...quietContext(null), doused: [{ x: 30, y: 0, z: 0 }] }, []).heard).toBe(0);
  });
});

describe('os sons dela como ruído', () => {
  const at = { x: 1, y: 0, z: 2 };
  it('agachada quase nada, andando ~3 m, correndo ~6 m e conta como corrida', () => {
    const crouch = noiseOf('step', 0.18 + 2.2 / 14, at)!;
    const walk = noiseOf('step', 0.3 + 2 / 14, at)!;
    const run = noiseOf('step', 0.3 + 8 / 14, at)!;
    expect(crouch.radius).toBeLessThan(1.5);
    expect(walk.radius).toBeCloseTo(3, 0);
    expect(run.radius).toBeGreaterThan(5.5);
    expect(run.radius).toBeLessThan(7.5);
    expect(walk.source).toBe('step');
    expect(run.source).toBe('run');
    expect(run).toMatchObject({ x: 1, y: 0, z: 2 });
  });

  it('água rasa mais alto, capim mais baixo; pouso, golpe e mergulho longe', () => {
    const s = 0.3 + 4.5 / 14;
    expect(noiseOf('stepWater', s, at)!.radius).toBeGreaterThan(noiseOf('step', s, at)!.radius);
    expect(noiseOf('stepWater', s, at)!.source).toBe('splash');
    expect(noiseOf('step', s, at, { grass: true })!.radius).toBeLessThan(noiseOf('step', s, at)!.radius);
    expect(noiseOf('land', 1, at)!.radius).toBeCloseTo(9);
    expect(noiseOf('land', 0, at)!.radius).toBeCloseTo(4);
    expect(noiseOf('attack', 0.6, at)!.source).toBe('attack');
    expect(noiseOf('hit', 0.6, at)!.radius).toBeGreaterThanOrEqual(10);
    expect(noiseOf('splash', 0.8, at)!.radius).toBeGreaterThanOrEqual(8);
    expect(noiseOf('jump', 0.6, at)).toBeNull();
    expect(noiseOf('flip', 0.6, at)).toBeNull();
  });
});
