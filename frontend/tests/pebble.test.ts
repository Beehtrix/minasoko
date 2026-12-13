import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Lobber } from '../src/combat/lob';
import { PebbleThrower, type PebbleEvent } from '../src/combat/pebble';
import { CombatTargets, type CombatTarget } from '../src/combat/targets';
import { Physics, RAPIER } from '../src/core/physics';
import { PHYSICS_STEP, lobConfig, pebbleConfig } from '../src/data/config';
import { Enemies, type Enemy, type EnemyWorld } from '../src/enemies';
import { quietContext, type EnemyAiContext, type NoiseEvent } from '../src/enemies/enemy-ai';
import { perceive } from '../src/enemies/enemy-senses';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';

const STEP = 1 / 60;
type P = { x: number; z: number };

/** A pedrinha num mundo de física: a mão em `hand()`, olhando para `facing()`; o alvo travado em `state.lock`. */
function rig(physics: Physics, nagi: unknown, hand: () => THREE.Vector3, facing: () => number) {
  const targets = new CombatTargets();
  const state = { lock: null as CombatTarget | null };
  const lob = new Lobber({ physics, scene: new THREE.Scene(), targets, origin: () => ({ from: hand(), facing: facing() }), lockTarget: () => state.lock, ignore: () => nagi });
  const events: PebbleEvent[] = [];
  const pebble = new PebbleThrower({ lob, origin: () => ({ from: hand() }), onEvent: (e) => events.push(e) });
  const noises: NoiseEvent[] = [];
  /** Passos fixos na ordem do main.ts: o arco, depois a pedrinha (que devolve os ruídos). */
  const fly = (seconds: number) => {
    for (let t = 0; t < seconds; t += STEP) {
      lob.fixedUpdate(STEP);
      noises.push(...pebble.fixedUpdate(STEP));
    }
  };
  return { lob, targets, state, pebble, events, noises, fly };
}

/** Chão plano (topo em y = 0), o corpo da Nagi em volta da mão, ela olhando para +z. */
async function flat() {
  const physics = await Physics.create();
  physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
  const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
  physics.step(STEP);
  return rig(physics, nagi, () => new THREE.Vector3(0, 1.35, 0), () => 0);
}

describe('a pedrinha', () => {
  it('sem alvo, cai a uns 12 m à frente e faz um só barulho forte ali, com o raio da config', async () => {
    const { pebble, events, noises, fly } = await flat();
    expect(pebble.can()).toBe(true);
    expect(pebble.use()).toBe(true);
    expect(events).toEqual([{ kind: 'throw', x: 0, y: 1.35, z: 0, struck: false }]);
    fly(3);
    expect(noises).toHaveLength(1);
    const n = noises[0];
    expect(n.source).toBe('pebble');
    expect(n.radius).toBe(pebbleConfig.noiseRadius);
    expect(n.radius).toBeGreaterThanOrEqual(12);
    expect(n.strength).toBe(pebbleConfig.noiseStrength);
    expect(n.z).toBeGreaterThan(pebbleConfig.ahead - 0.8);
    expect(n.z).toBeLessThan(pebbleConfig.ahead + 0.8);
    expect(Math.abs(n.x)).toBeLessThan(0.2);
    expect(n.y).toBeCloseTo(0, 1);
    // O som do pouso, no mesmo lugar; e nada mais depois
    expect(events[1]).toMatchObject({ kind: 'land', struck: false });
    expect(events[1].z).toBeCloseTo(n.z, 5);
    fly(1);
    expect(noises).toHaveLength(1);
    expect(events).toHaveLength(2);
  });

  it('não dá para jogar de novo enquanto o arremesso espera', async () => {
    const { pebble, fly } = await flat();
    expect(pebble.use()).toBe(true);
    expect(pebble.can()).toBe(false);
    expect(pebble.use()).toBe(false);
    fly(lobConfig.cooldown + 0.05);
    expect(pebble.can()).toBe(true);
  });

  it('acertando um guarda: não machuca; o barulho é aos pés dele, do lado de quem jogou', async () => {
    const { pebble, targets, state, events, noises, fly } = await flat();
    let hits = 0;
    const guard: CombatTarget = { position: { x: 0, y: 0, z: 9 }, radius: 0.35, height: 1.7, lockable: true, alive: true, takeHit: () => (hits++, true) };
    targets.add(guard);
    state.lock = guard;
    pebble.use();
    fly(3);
    expect(hits).toBe(0);
    expect(noises).toHaveLength(1);
    const n = noises[0];
    expect(n.z).toBeCloseTo(9 - guard.radius - pebbleConfig.bounceBack, 1);
    expect(Math.abs(n.x)).toBeLessThan(0.2);
    expect(n.y).toBeCloseTo(0, 1);
    expect(events.at(-1)).toMatchObject({ kind: 'land', struck: true });
  });

  it('não passa do alcance, e a troca de mapa joga fora o barulho que ainda não saiu', async () => {
    const { lob, pebble, state, noises, fly } = await flat();
    state.lock = { position: { x: 0, y: 0, z: 40 }, radius: 0.35, height: 1.7, lockable: true, alive: true, takeHit: () => true };
    pebble.use();
    fly(3);
    expect(noises[0].z).toBeLessThan(pebbleConfig.range + 0.6);
    // Pousa no passo do arco; a troca de mapa vem antes do passo da pedrinha
    fly(1);
    pebble.use();
    for (let t = 0; t < 3 && lob.flying > 0; t += STEP) lob.fixedUpdate(STEP);
    pebble.clear();
    expect(pebble.fixedUpdate(STEP)).toEqual([]);
  });
});

describe('a pedrinha atrai o guarda (Minasoko)', () => {
  let physics: Physics;
  let world: EnemyWorld;
  let ground: WorldGround;
  let open: P;

  beforeAll(async () => {
    physics = await Physics.create();
    ground = buildWorldGround(physics, MINASOKO);
    const def = MINASOKO;
    world = {
      terrain: ground.terrain,
      waterDepth: (x, y, z) => waterDepth(def.waters, ground.waterMasks, ground.terrain, x, y, z),
      sites: def.sites,
      gates: def.gates.map((g) => gateSiteOf(def, g)),
      ...groundObstacles(ground),
      spawn: ground.spawn,
      ...def.enemies,
    };
    physics.step(STEP);
    // Um descampado seco: 7 m livres em volta toda (como em enemy-brain.test.ts)
    const g = new Enemies({}, world).ground;
    for (let r = 20; r < 400 && !open; r += 6) {
      for (let a = 0; a < Math.PI * 2 && !open; a += 0.3) {
        const c = { x: world.spawn.x + Math.sin(a) * r, z: world.spawn.z + Math.cos(a) * r };
        let ok = true;
        for (let dz = -7; dz <= 7 && ok; dz += 1) for (let dx = -7; dx <= 7 && ok; dx += 1) ok = g.clear(c.x + dx, c.z + dz);
        if (ok) open = { x: Math.round(c.x), z: Math.round(c.z) };
      }
    }
    expect(open).toBeDefined();
  });

  it('o soldado que ouve desconfia (sem alerta) e vai até onde a pedra caiu; longe demais, nem liga', () => {
    const enemies = new Enemies({}, world);
    const g = enemies.ground;
    const soldiers = enemies.enemies.filter((e) => e.kind.id === 'kurozumi-soldier');
    const place = (e: Enemy, at: P): void => {
      e.post.route.splice(0, e.post.route.length, { x: at.x, z: at.z });
      e.post.facing = 0;
      e.position.set(at.x, g.heightAt(at.x, at.z), at.z);
      e.facing = 0;
      e.resume();
    };
    const [near, far] = soldiers;
    place(near, open);

    // Onde a pedra deve cair: a 4 m dele, no descampado; ela joga de 12 m dali, com a linha livre
    let spot: P | null = null;
    let from: P | null = null;
    for (let a = 0; a < Math.PI * 2 && !from; a += 0.3) {
      const s = { x: open.x + Math.sin(a) * 4, z: open.z + Math.cos(a) * 4 };
      for (let b = 0; b < Math.PI * 2 && !from; b += 0.2) {
        const n = { x: s.x + Math.sin(b) * pebbleConfig.ahead, z: s.z + Math.cos(b) * pebbleConfig.ahead };
        if (Math.hypot(n.x - open.x, n.z - open.z) < 10 || !g.clear(n.x, n.z) || !g.clearLine(n, s)) continue;
        spot = s;
        from = n;
      }
    }
    expect(from).not.toBeNull();
    const facing = Math.atan2(spot!.x - from!.x, spot!.z - from!.z);
    const hand = new THREE.Vector3(from!.x, g.heightAt(from!.x, from!.z) + 1.35, from!.z);
    const { pebble, noises, fly } = rig(physics, null, () => hand, () => facing);
    expect(pebble.use()).toBe(true);
    fly(3);
    expect(noises).toHaveLength(1);
    const n = noises[0];
    expect(Math.hypot(n.x - spot!.x, n.z - spot!.z)).toBeLessThan(1.5);

    // Um soldado do outro lado, longe do barulho (além do ouvido dele): não ouve nada
    place(far, { x: n.x + (n.x - open.x) * 3, z: n.z + (n.z - open.z) * 3 });
    const heard: EnemyAiContext = { ...quietContext(null), noises: [n] };
    expect(perceive(far, far.tactics, heard, []).heard).toBe(0);

    // O passo com o barulho (como no main.ts: o ruído vale um passo), e depois nada
    let time = 0;
    const step = (ctx: EnemyAiContext): void => {
      time += PHYSICS_STEP;
      near.fixedUpdate(PHYSICS_STEP, ctx, [], null);
      near.update(PHYSICS_STEP, time);
    };
    step(heard);
    expect(near.brain.awareness).toBe('suspicious');
    expect(near.brain.target).toMatchObject({ x: n.x, z: n.z });
    const start = Math.hypot(near.position.x - n.x, near.position.z - n.z);
    for (let t = 0; t < 6; t += PHYSICS_STEP) step(quietContext(null));
    expect(Math.hypot(near.position.x - n.x, near.position.z - n.z)).toBeLessThan(start - 2);
    // Barulho não põe em alerta
    expect(near.brain.awareness).not.toBe('alert');
  });
});
