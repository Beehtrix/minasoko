import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, passConfig, stealthConfig } from '../src/data/config';
import { GAME_ITEMS } from '../src/data/items';
import { Enemies, type Enemy, type EnemyWorld } from '../src/enemies';
import { OPEN_WORLD, nagiAt, quietContext, type Awareness, type NagiStealth } from '../src/enemies/enemy-ai';
import { ENEMY_KIND_IDS } from '../src/enemies/enemy-kinds';
import { perceive, type SenseBody } from '../src/enemies/enemy-senses';
import { TACTICS } from '../src/enemies/enemy-tactics';
import { TegataPass, passFactor } from '../src/enemies/pass-sense';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';

type P = { x: number; z: number };
const dt = PHYSICS_STEP;

/** A Nagi em pé na origem, com o passe, andando devagar (sobrescreva o que quiser). */
const walker = (over: Partial<NagiStealth> = {}): NagiStealth => nagiAt({ x: 0, y: 0, z: 5 }, { pass: true, speed: 2, vx: 2, ...over });

describe('o fator do salvo-conduto', () => {
  it('o soldado não desconfia dela andando ou parada com o passe', () => {
    expect(passFactor('kurozumi-soldier', walker(), 5)).toBe(0);
    expect(passFactor('kurozumi-soldier', walker({ speed: 0, vx: 0 }), 5)).toBe(0);
    // O trote padrão fica em cima do limite de corrida: ainda conta como andar
    expect(passFactor('kurozumi-soldier', walker({ speed: stealthConfig.runSpeed }), 5)).toBe(0);
    expect(passFactor('kurozumi-soldier', walker({ speed: stealthConfig.runSpeed + passConfig.runSlack * 0.5 }), 5)).toBe(0);
    // A distância não pesa
    expect(passFactor('kurozumi-soldier', walker(), 0.5)).toBe(0);
    expect(passFactor('kurozumi-soldier', walker(), 30)).toBe(0);
  });

  it('correndo, agachada ou rolando, vale a regra normal', () => {
    expect(passFactor('kurozumi-soldier', walker({ speed: 8 }), 5)).toBe(1);
    expect(passFactor('kurozumi-soldier', walker({ speed: stealthConfig.runSpeed + passConfig.runSlack + 0.01 }), 5)).toBe(1);
    expect(passFactor('kurozumi-soldier', walker({ crouching: true }), 5)).toBe(1);
    expect(passFactor('kurozumi-soldier', walker({ crouching: true, speed: 0 }), 5)).toBe(1);
    expect(passFactor('kurozumi-soldier', walker({ dodging: true }), 5)).toBe(1);
  });

  it('no ar ou nadando, vale a regra normal; com água pelas canelas, o passe ainda vale', () => {
    expect(passFactor('kurozumi-soldier', walker({ grounded: false }), 5)).toBe(1);
    expect(passFactor('kurozumi-soldier', walker({ water: passConfig.swimDepth }), 5)).toBe(1);
    expect(passFactor('kurozumi-soldier', walker({ water: 0.3 }), 5)).toBe(0);
  });

  it('sem o passe (ou já sem valor), nada muda', () => {
    expect(passFactor('kurozumi-soldier', walker({ pass: false }), 5)).toBe(1);
  });

  it('só os soldados leem o selo', () => {
    for (const id of ENEMY_KIND_IDS) expect(passFactor(id, walker(), 5), id).toBe(id === 'kurozumi-soldier' ? 0 : 1);
  });

  it('quem já está em alerta ou procurando não se acalma; desconfiado ou de ronda, sim', () => {
    const calm: Record<Awareness, number> = { patrol: 0, suspicious: 0, return: 0, alert: 1, search: 1 };
    for (const [a, f] of Object.entries(calm) as [Awareness, number][]) expect(passFactor('kurozumi-soldier', walker(), 5, a), a).toBe(f);
  });
});

describe('o passe no mapa', () => {
  it('vale até ela bater em alguém; o mapa novo devolve', () => {
    const pass = new TegataPass();
    expect(pass.valid).toBe(true);
    pass.onStrike();
    expect(pass.valid).toBe(false);
    pass.onStrike();
    expect(pass.valid).toBe(false);
    pass.reset();
    expect(pass.valid).toBe(true);
  });

  it('o tegata é um item-chave de verdade (não mais pendente)', () => {
    const def = GAME_ITEMS.find((d) => d.id === 'tegata');
    expect(def?.kind).toBe('key');
    expect(def?.pending).toBeUndefined();
  });
});

describe('os sentidos com o salvo-conduto', () => {
  /** Um soldado na origem olhando para +z, com a cabeça em `awareness`. */
  const soldierBody = (awareness?: Awareness): SenseBody => ({ position: new THREE.Vector3(0, 0, 0), facing: 0, headYaw: 0, height: 1.75, kind: { id: 'kurozumi-soldier' }, awareness });
  const see = (b: SenseBody, nagi: NagiStealth) => perceive(b, TACTICS['kurozumi-soldier'], quietContext(nagi), []).sees;

  it('de frente e de dia, o soldado não a vê como suspeita andando com o passe', () => {
    expect(see(soldierBody(), walker({ pass: false }))).toBe(true);
    expect(see(soldierBody(), walker())).toBe(false);
    expect(see(soldierBody('patrol'), walker())).toBe(false);
    expect(see(soldierBody(), walker({ speed: 8 }))).toBe(true);
    expect(see(soldierBody('alert'), walker())).toBe(true);
  });

  it('sem o tipo, ninguém é enganado', () => {
    const anon: SenseBody = { position: new THREE.Vector3(0, 0, 0), facing: 0, headYaw: 0, height: 1.75 };
    expect(see(anon, walker())).toBe(true);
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

describe('um soldado de verdade vendo a Nagi passar (Minasoko, de dia)', () => {
  let world: EnemyWorld;
  let enemies: Enemies;
  let open: P;
  let time = 0;

  const soldier = (): Enemy => {
    enemies = new Enemies({}, world);
    const e = enemies.enemies.find((x) => x.kind.id === 'kurozumi-soldier')!;
    // De sentinela no descampado, olhando para +z
    e.post.route.splice(0, e.post.route.length, { x: open.x, z: open.z });
    e.post.facing = 0;
    e.position.set(open.x, enemies.ground.heightAt(open.x, open.z), open.z);
    e.facing = 0;
    e.resume();
    return e;
  };

  /**
   * Ela passa na frente dele, a 5 m, de um lado ao outro (−6 → +6 m) a `speed`, ida e volta, e ele
   * percebe e pensa de verdade (perceive + cabeça). Devolve as cabeças por onde ele passou.
   */
  const walkPast = (e: Enemy, speed: number, over: Partial<NagiStealth>, seconds: number): Set<Awareness> => {
    const seen = new Set<Awareness>([e.brain.awareness]);
    const n = Math.round(seconds / dt);
    let x = -6;
    let dir = 1;
    for (let i = 0; i < n; i++) {
      time += dt;
      x += dir * speed * dt;
      if (Math.abs(x) > 6) dir = -dir;
      const at = { x: open.x + x, z: open.z + 5 };
      const nagi = nagiAt({ x: at.x, y: enemies.ground.heightAt(at.x, at.z), z: at.z }, { speed, vx: dir * speed, ...over });
      e.fixedUpdate(dt, quietContext(nagi, OPEN_WORLD), [], null);
      e.update(dt, time);
      seen.add(e.brain.awareness);
    }
    return seen;
  };

  beforeAll(async () => {
    const physics = await Physics.create();
    world = worldOf(buildWorldGround(physics, MINASOKO));
    enemies = new Enemies({}, world);
    // Um descampado: 7 m livres em volta toda
    const g = enemies.ground;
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

  it('andando com o passe, ele segue de ronda, sem desconfiar', () => {
    const e = soldier();
    const seen = walkPast(e, 2, { pass: true }, 8);
    expect([...seen]).toEqual(['patrol']);
    expect(e.brain.suspicion).toBe(0);
  });

  it('sem o passe, a mesma passada o deixa desconfiado (ou em alerta)', () => {
    const e = soldier();
    const seen = walkPast(e, 2, { pass: false }, 8);
    expect(seen.has('suspicious') || seen.has('alert')).toBe(true);
  });

  it('correndo com o passe, ele desconfia', () => {
    const e = soldier();
    const seen = walkPast(e, 8, { pass: true }, 4);
    expect(seen.has('suspicious') || seen.has('alert')).toBe(true);
  });

  it('agachada com o passe, ele desconfia', () => {
    const e = soldier();
    const seen = walkPast(e, 1, { pass: true, crouching: true, visibility: 0.5 }, 8);
    expect(seen.has('suspicious') || seen.has('alert')).toBe(true);
  });
});
