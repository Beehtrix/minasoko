import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { CaltropField, MakibishiThrower, type CaltropWalker } from '../src/combat/caltrops';
import { Lobber } from '../src/combat/lob';
import { CombatTargets, type Hit } from '../src/combat/targets';
import { Physics, RAPIER } from '../src/core/physics';
import { PHYSICS_STEP, caltropConfig as cfg } from '../src/data/config';
import { Enemies, type Enemy, type EnemyWorld } from '../src/enemies';
import { OPEN_WORLD, emptySense, nagiAt, quietContext, type EnemyAiContext, type SenseReport } from '../src/enemies/enemy-ai';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth } from '../src/world/world-level';

const dt = PHYSICS_STEP;

/** Quem anda (ou não) por cima: guarda os golpes e as lentidões que levou. */
function fakeWalker(x: number, z: number, mover = 'walker') {
  const hits: Hit[] = [];
  const slows: [number, number][] = [];
  const w = {
    kind: { id: 'kurozumi-soldier', mover },
    position: { x, y: 0, z },
    radius: 0.35,
    alive: true,
    takeHit: (hit: Hit) => (hits.push(hit), true),
    slow: (factor: number, seconds: number) => void slows.push([factor, seconds]),
  } satisfies CaltropWalker;
  return { w, hits, slows };
}

const run = (field: CaltropField, walkers: CaltropWalker[], seconds: number) => {
  const noises = [];
  for (let t = 0; t < seconds; t += dt) noises.push(...field.fixedUpdate(dt, walkers));
  return noises;
};

describe('makibishi: as manchas de estrepes', () => {
  it('jogados sem alvo, caem uns 2 m à frente dela e viram uma mancha com 9 a 12 estrepes', async () => {
    const physics = await Physics.create();
    physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
    const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
    physics.step(dt);
    const scene = new THREE.Scene();
    const lob = new Lobber({
      physics,
      scene,
      targets: new CombatTargets(),
      origin: () => ({ from: new THREE.Vector3(0, 1.35, 0.35), facing: 0 }),
      lockTarget: () => null,
      ignore: () => nagi,
    });
    const field = new CaltropField(scene);
    const thrower = new MakibishiThrower({ lob, field });
    expect(thrower.can()).toBe(true);
    expect(thrower.use()).toBe(true);
    // Logo depois, o arco ainda espera
    expect(thrower.can()).toBe(false);
    for (let t = 0; t < 2; t += dt) lob.fixedUpdate(dt);
    expect(field.patches).toHaveLength(1);
    const p = field.patches[0];
    expect(p.z).toBeGreaterThan(1.8);
    expect(p.z).toBeLessThan(3.2);
    expect(Math.abs(p.x)).toBeLessThan(0.2);
    expect(p.y).toBeCloseTo(0, 1);
    expect(p.dirZ).toBeGreaterThan(0.99);
    const group = scene.getObjectByName('caltrops')!;
    expect(group.children.length).toBeGreaterThanOrEqual(9);
    expect(group.children.length).toBeLessThanOrEqual(12);
    // Todos dentro do círculo, deitados no chão
    for (const c of group.children) {
      expect(Math.hypot(c.position.x, c.position.z)).toBeLessThan(cfg.radius * cfg.stretch);
      expect(c.position.y).toBeLessThan(0.05);
    }
    expect(field.takeEvents().map((e) => e.kind)).toEqual(['scatter']);
    expect(field.takeEvents()).toEqual([]);
  });

  it('com um alvo travado, caem à frente dela do mesmo jeito (no caminho dele, não em cima dele)', async () => {
    const physics = await Physics.create();
    physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
    const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
    physics.step(dt);
    const scene = new THREE.Scene();
    const foe = { position: { x: 3, y: 0, z: 7 }, radius: 0.4, height: 1.7, alive: true, lockable: true, takeHit: () => true };
    const targets = new CombatTargets();
    targets.add(foe);
    const lob = new Lobber({
      physics,
      scene,
      targets,
      origin: () => ({ from: new THREE.Vector3(0, 1.35, 0.35), facing: 0 }),
      lockTarget: () => foe,
      ignore: () => nagi,
    });
    const field = new CaltropField(scene);
    expect(new MakibishiThrower({ lob, field }).use()).toBe(true);
    for (let t = 0; t < 2; t += dt) lob.fixedUpdate(dt);
    expect(field.patches).toHaveLength(1);
    expect(field.patches[0].z).toBeLessThan(3.2);
    expect(Math.abs(field.patches[0].x)).toBeLessThan(0.2);
  });

  it('quem anda a pé e pisa leva 1 de dano uma vez só, fica lento e solta um ruído de dor', () => {
    const field = new CaltropField(new THREE.Scene());
    field.scatter({ x: 0, y: 0, z: 5 }, 0, 1);
    field.takeEvents();
    const near = fakeWalker(0, 2.5);
    const far = fakeWalker(4, 5);
    expect(run(field, [near.w, far.w], 0.5)).toEqual([]);
    expect(near.hits).toHaveLength(0);
    // Entra na mancha e fica parado nela
    near.w.position.z = 4;
    const noises = run(field, [near.w, far.w], 2);
    expect(near.hits).toHaveLength(1);
    expect(near.hits[0].damage).toBe(1);
    expect(near.hits[0].attack).toBeNull();
    expect(near.hits[0].knockback).toBe(0);
    expect(near.slows).toEqual([[0.35, 4]]);
    expect(noises).toHaveLength(1);
    expect(noises[0]).toMatchObject({ source: 'caltrops', radius: 8 });
    expect(far.hits).toHaveLength(0);
    expect(field.takeEvents().map((e) => e.kind)).toEqual(['step']);
    // Outra mancha dói de novo
    field.scatter({ x: 0, y: 0, z: 12 }, 0, 1);
    near.w.position.z = 12;
    run(field, [near.w], 0.5);
    expect(near.hits).toHaveLength(2);
  });

  it('a nure-onna e o funayūrei não pisam; quem está no chão (ou em outro andar) também não', () => {
    const field = new CaltropField(new THREE.Scene());
    field.scatter({ x: 0, y: 0, z: 0 }, 1, 0);
    const serpent = fakeWalker(0, 0, 'serpent');
    const floater = fakeWalker(0.3, 0, 'floater');
    const down = fakeWalker(0, 0.3);
    (down.w as { alive: boolean }).alive = false;
    const above = fakeWalker(-0.3, 0);
    above.w.position.y = 2;
    expect(run(field, [serpent.w, floater.w, down.w, above.w], 1)).toEqual([]);
    for (const x of [serpent, floater, down, above]) {
      expect(x.hits).toHaveLength(0);
      expect(x.slows).toHaveLength(0);
    }
  });

  it('as manchas afundam e somem depois de um minuto (e a troca de mapa limpa tudo)', () => {
    const scene = new THREE.Scene();
    const field = new CaltropField(scene);
    field.scatter({ x: 0, y: 0, z: 0 }, 0, 1);
    const group = scene.getObjectByName('caltrops')!;
    const y0 = group.children[0].position.y;
    run(field, [], cfg.life - 1);
    expect(field.patches).toHaveLength(1);
    expect(group.children[0].position.y).toBeLessThan(y0);
    run(field, [], 1.5);
    expect(field.patches).toHaveLength(0);
    expect(scene.getObjectByName('caltrops')).toBeUndefined();
    // Depois de sumir, não pica mais
    const late = fakeWalker(0, 0);
    run(field, [late.w], 0.5);
    expect(late.hits).toHaveLength(0);
    field.scatter({ x: 0, y: 0, z: 0 }, 0, 1);
    field.clear();
    expect(field.patches).toHaveLength(0);
    expect(scene.children).toHaveLength(0);
    expect(field.takeEvents()).toEqual([]);
  });
});

describe('makibishi: o inimigo lento (Minasoko)', () => {
  let world: EnemyWorld;
  let enemies: Enemies;
  let time = 0;
  let open: { x: number; z: number };
  const ground = () => enemies.ground;
  const soldier = (): Enemy => {
    enemies = new Enemies({}, world);
    return enemies.enemies.find((e) => e.kind.id === 'kurozumi-soldier')!;
  };

  /** Passos como no jogo (a cabeça, o combate e o andar); devolve a maior velocidade vista. */
  const step = (e: Enemy, seconds: number, sense: SenseReport, nagi: { x: number; z: number } | null, field?: CaltropField): number => {
    let top = 0;
    for (let i = 0; i < Math.round(seconds / dt); i++) {
      time += dt;
      const feet = nagi ? { x: nagi.x, y: ground().heightAt(nagi.x, nagi.z), z: nagi.z } : null;
      const ctx: EnemyAiContext = quietContext(feet ? nagiAt(feet) : null, OPEN_WORLD);
      field?.fixedUpdate(dt, [e]);
      if (e.combat.canAct) e.brain.fixedUpdate(dt, sense, ctx);
      e.combat.fixedUpdate(dt, feet, null);
      e.nagi = null;
      e.update(dt, time);
      top = Math.max(top, e.speed);
    }
    return top;
  };

  /** Ronda de dois pontos ao longo de z, com ele a 5 m do ponto de chegada. */
  const patrol = (e: Enemy): void => {
    e.post.route.splice(0, e.post.route.length, { x: open.x, z: open.z - 6 }, { x: open.x, z: open.z + 6 });
    e.position.set(open.x, ground().heightAt(open.x, open.z + 1), open.z + 1);
    e.facing = 0;
    e.resume();
  };

  beforeAll(async () => {
    const physics = await Physics.create();
    const g = buildWorldGround(physics, MINASOKO);
    world = {
      terrain: g.terrain,
      waterDepth: (x, y, z) => waterDepth(MINASOKO.waters, g.waterMasks, g.terrain, x, y, z),
      sites: MINASOKO.sites,
      gates: MINASOKO.gates.map((gate) => gateSiteOf(MINASOKO, gate)),
      ...groundObstacles(g),
      spawn: g.spawn,
      ...MINASOKO.enemies,
    };
    enemies = new Enemies({}, world);
    // Um descampado: 8 m livres em volta toda
    for (let r = 20; r < 400 && !open; r += 6) {
      for (let a = 0; a < Math.PI * 2 && !open; a += 0.3) {
        const c = { x: world.spawn.x + Math.sin(a) * r, z: world.spawn.z + Math.cos(a) * r };
        let ok = true;
        for (let dz = -8; dz <= 8 && ok; dz += 1) for (let dx = -8; dx <= 8 && ok; dx += 1) ok = ground().clear(c.x + dx, c.z + dz);
        if (ok) open = { x: Math.round(c.x), z: Math.round(c.z) };
      }
    }
    expect(open).toBeDefined();
  });

  it('na ronda, lento anda a 35% da velocidade, e volta ao normal depois', () => {
    const a = soldier();
    patrol(a);
    const free = step(a, 2, emptySense(), null);
    expect(free).toBeGreaterThan(a.kind.speed * 0.8);
    const b = soldier();
    patrol(b);
    b.slow(0.35, 4);
    // Um dardo por cima, mais fraco e mais curto, não alivia
    b.slow(0.6, 1);
    const slowTop = step(b, 2, emptySense(), null);
    expect(b.slowed).toBe(true);
    expect(slowTop).toBeLessThan(b.kind.speed * 0.36);
    expect(slowTop).toBeGreaterThan(b.kind.speed * 0.2);
    step(b, 2.2, emptySense(), null);
    expect(b.slowed).toBe(false);
  });

  it('perseguindo, lento corre bem menos', () => {
    const nagi = { x: open.x, z: open.z + 7 };
    const sees: SenseReport = { ...emptySense(), sees: true, sight: 1, seenAt: { x: nagi.x, y: 0, z: nagi.z } };
    const a = soldier();
    patrol(a);
    a.position.set(open.x, ground().heightAt(open.x, open.z - 4), open.z - 4);
    const free = step(a, 2.5, sees, nagi);
    const b = soldier();
    patrol(b);
    b.position.set(open.x, ground().heightAt(open.x, open.z - 4), open.z - 4);
    b.slow(0.35, 4);
    const slowTop = step(b, 2.5, sees, nagi);
    expect(a.brain.awareness).toBe('alert');
    expect(b.brain.awareness).toBe('alert');
    expect(free).toBeGreaterThan(1);
    expect(slowTop).toBeLessThan(free * 0.4);
  });

  it('o soldado da ronda pisa na mancha: perde 1 de vida, uma vez, e fica lento', () => {
    const e = soldier();
    patrol(e);
    const field = new CaltropField(new THREE.Scene());
    field.scatter({ x: open.x, y: ground().heightAt(open.x, open.z + 3.5), z: open.z + 3.5 }, 0, -1);
    const hp = e.combat.hp;
    for (let t = 0; t < 6 && e.combat.hp === hp; t += 0.1) step(e, 0.1, emptySense(), null, field);
    expect(e.combat.hp).toBe(hp - 1);
    expect(e.slowed).toBe(true);
    step(e, 3, emptySense(), null, field);
    expect(e.combat.hp).toBe(hp - 1);
    expect(field.takeEvents().map((ev) => ev.kind)).toEqual(['scatter', 'step']);
    // Foi como um golpe de longe: ficou em alerta, procurando
    expect(e.brain.awareness).not.toBe('patrol');
  });
});
