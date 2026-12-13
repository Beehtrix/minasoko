import { beforeAll, describe, expect, it } from 'vitest';
import type { Hit } from '../src/combat/targets';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, enemyAiConfig } from '../src/data/config';
import { Enemies, type Enemy, type EnemyKindId, type EnemyWorld } from '../src/enemies';
import { OPEN_WORLD, emptySense, nagiAt, quietContext, type EnemyAiContext, type SenseReport, type StealthWorld } from '../src/enemies/enemy-ai';
import { EnemySquad } from '../src/enemies/enemy-brain';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';

type P = { x: number; z: number };
const dt = PHYSICS_STEP;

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

/** O que ele percebe: a Nagi vista em `at` (com `sight`), um ruído, um corpo. */
const sees = (at: P, sight = 1): SenseReport => ({ ...emptySense(), sees: true, sight, seenAt: { x: at.x, y: 0, z: at.z } });
const hears = (at: P, heard: number): SenseReport => ({ ...emptySense(), heard, heardAt: { x: at.x, y: 0, z: at.z } });
const fallenAt = (at: P): SenseReport => ({ ...emptySense(), fallenAt: { x: at.x, y: 0, z: at.z } });
const nothing = (): SenseReport => emptySense();

const hit = (over: Partial<Hit> = {}): Hit => ({ damage: 1, dirX: 0, dirZ: 1, knockback: 4.5, lift: 0.35, finisher: false, x: 0, y: 1, z: 0, attack: 'slash1', ...over });

describe('a cabeça dos inimigos (Minasoko)', () => {
  let world: EnemyWorld;
  let enemies: Enemies;
  let time = 0;
  const fresh = (): Enemies => {
    enemies = new Enemies({}, world);
    return enemies;
  };
  const of = (id: EnemyKindId, i = 0): Enemy => enemies.enemies.filter((e) => e.kind.id === id)[i];
  const ground = () => enemies.ground;

  /** Muda o posto (e o inimigo) para (x, z): fica de sentinela ali, de frente para `facing`. */
  const placeAt = (e: Enemy, at: P, facing = 0): void => {
    e.post.route.splice(0, e.post.route.length, { x: at.x, z: at.z });
    e.post.facing = facing;
    e.position.set(at.x, ground().heightAt(at.x, at.z), at.z);
    e.facing = facing;
    e.resume();
  };

  /**
   * Passos: a cabeça com o que `sense` diz, o combate, os ataques e o andar no quadro. `nagi`: onde
   * ela está (para o contexto). `each`: conferência a cada passo.
   */
  const run = (list: Enemy[], seconds: number, sense: (e: Enemy) => SenseReport, nagi: P | null, opts: { world?: StealthWorld; each?: () => void } = {}): void => {
    const n = Math.round(seconds / dt);
    for (let i = 0; i < n; i++) {
      time += dt;
      const feet = nagi ? { x: nagi.x, y: ground().heightAt(nagi.x, nagi.z), z: nagi.z } : null;
      const ctx: EnemyAiContext = quietContext(feet ? nagiAt(feet) : null, opts.world ?? OPEN_WORLD);
      for (const e of list) {
        if (e.combat.canAct) e.brain.fixedUpdate(dt, sense(e), ctx);
        e.combat.fixedUpdate(dt, feet, null);
        if (e.combat.canAct) e.attacks.fixedUpdate(dt, e, ctx.nagi);
        e.nagi = null;
        e.update(dt, time);
      }
      opts.each?.();
    }
  };

  /** Um ponto livre a `d` m de `from`, no rumo `yaw`, procurando em volta se precisar. */
  const clearAround = (from: P, d: number, yaw = 0): P => {
    for (let k = 0; k < 16; k++) {
      const a = yaw + k * 0.4;
      const p = { x: from.x + Math.sin(a) * d, z: from.z + Math.cos(a) * d };
      if (ground().clear(p.x, p.z) && ground().clearLine(from, p)) return p;
    }
    throw new Error('sem ponto livre');
  };

  /** Um lugar aberto, plano e seco, longe de tudo (para montar as cenas). */
  let open: P;

  beforeAll(async () => {
    const physics = await Physics.create();
    world = worldOf(buildWorldGround(physics, MINASOKO));
    fresh();
    // Um descampado: 7 m livres em volta toda
    const g = ground();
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

  it('a suspeita sobe vendo a Nagi (mais depressa de perto) e desce devagar sem nada', () => {
    fresh();
    const a = of('kurozumi-soldier', 0);
    const b = of('kurozumi-soldier', 1);
    placeAt(a, open);
    placeAt(b, { x: open.x + 0.01, z: open.z + 0.01 });
    const near = { x: open.x, z: open.z + 3 };
    const far = { x: open.x, z: open.z + 12 };
    run([a], 0.2, () => sees(near, 0.5), near);
    run([b], 0.2, () => sees(far, 0.5), far);
    expect(a.brain.suspicion).toBeGreaterThan(0);
    expect(a.brain.suspicion).toBeGreaterThan(b.brain.suspicion * 1.5);
    expect(a.brain.awareness).toBe('patrol');
    const peak = a.brain.suspicion;
    // Logo depois ainda segura; com o tempo desce
    run([a], 1, nothing, null);
    expect(a.brain.suspicion).toBeCloseTo(peak, 5);
    run([a], 3, nothing, null);
    expect(a.brain.suspicion).toBeLessThan(peak);
    expect(a.brain.suspicion).toBeGreaterThanOrEqual(0);
  });

  it('o ciclo inteiro: ronda → suspeita → alerta → busca → volta → ronda', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open);
    const nagi = { x: open.x + 1, z: open.z + 6 };
    const seen: string[] = [s.brain.awareness];
    const log = () => {
      if (seen[seen.length - 1] !== s.brain.awareness) seen.push(s.brain.awareness);
    };
    // Vê de leve: desconfia, para, vira para ela (a 6 m, vendo pouco: uns 3 s)
    run([s], 3.5, () => sees(nagi, 0.25), nagi, { each: log });
    expect(s.brain.awareness).toBe('suspicious');
    expect(s.brain.target).not.toBeNull();
    // Vê bem: alerta
    run([s], 2, () => sees(nagi, 1), nagi, { each: log });
    expect(s.brain.awareness).toBe('alert');
    expect(s.brain.suspicion).toBe(1);
    // Ela some: ~3 s depois, busca no último ponto
    run([s], enemyAiConfig.loseTime + 0.3, nothing, null, { each: log });
    expect(s.brain.awareness).toBe('search');
    expect(s.brain.lastKnown).toMatchObject({ x: nagi.x, z: nagi.z });
    // ~10 s procurando: volta, mais atento
    run([s], enemyAiConfig.searchTime + 0.5, nothing, null, { each: log });
    expect(s.brain.awareness).toBe('return');
    expect(s.brain.vigilance).toBeGreaterThan(50);
    // E chega ao posto: ronda
    run([s], 25, nothing, null, { each: log });
    expect(s.brain.awareness).toBe('patrol');
    expect(Math.hypot(s.position.x - open.x, s.position.z - open.z)).toBeLessThan(0.8);
    expect(seen).toEqual(['patrol', 'suspicious', 'alert', 'search', 'return', 'patrol']);
  });

  it('desconfiado, vai olhar o ponto devagar e, sem nada por uns segundos, volta', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open);
    const spot = { x: open.x + 5, z: open.z };
    run([s], 0.5, () => sees(spot, 0.8), null);
    run([s], 0.5, () => sees(spot, 0.8), null);
    expect(s.brain.awareness).toBe('suspicious');
    let fastest = 0;
    run([s], 8, nothing, null, { each: () => (fastest = Math.max(fastest, s.speed)) });
    // Foi até perto do ponto, mais devagar que o passo de ronda
    expect(Math.hypot(s.position.x - spot.x, s.position.z - spot.z)).toBeLessThan(enemyAiConfig.lookReach + 0.3);
    expect(fastest).toBeLessThan(s.kind.speed);
    const states = new Set<string>();
    run([s], enemyAiConfig.calmTime + 1, nothing, null, { each: () => states.add(s.brain.awareness) });
    expect(states).toContain('return');
    expect(s.brain.awareness).not.toBe('suspicious');
  });

  it('em alerta, persegue pelo caminho livre em volta de uma árvore, sem atravessá-la', () => {
    fresh();
    const k = of('kawauso');
    const g = ground();
    // Uma árvore com chão livre dos dois lados, e a linha reta entre eles passando por ela
    let scene: { from: P; to: P } | null = null;
    for (const t of world.trees) {
      for (const yaw of [0, Math.PI / 2, Math.PI / 4, -Math.PI / 4]) {
        const from = { x: t.x - Math.sin(yaw) * 5, z: t.z - Math.cos(yaw) * 5 };
        const to = { x: t.x + Math.sin(yaw) * 5, z: t.z + Math.cos(yaw) * 5 };
        if (!g.clear(from.x, from.z) || !g.clear(to.x, to.z) || g.clearLine(from, to)) continue;
        if (!g.path({ x: Math.round(from.x), z: Math.round(from.z) }, { x: Math.round(to.x), z: Math.round(to.z) }, 6)) continue;
        scene = { from, to };
        break;
      }
      if (scene) break;
    }
    expect(scene).not.toBeNull();
    const { from, to } = scene!;
    placeAt(k, from, Math.atan2(to.x - from.x, to.z - from.z));
    run([k], 0.05, () => sees(to, 1), to);
    k.brain.onHit(hit({ damage: 0, dirX: from.x - to.x, dirZ: from.z - to.z, x: k.position.x, z: k.position.z }));
    let inside = 0;
    run([k], 8, () => sees(to, 1), to, {
      each: () => {
        if (!g.clear(k.position.x, k.position.z)) inside++;
      },
    });
    expect(inside).toBe(0);
    expect(k.brain.awareness).toBe('alert');
    expect(Math.hypot(k.position.x - to.x, k.position.z - to.z)).toBeLessThan(k.tactics.waitRange[1] + 0.8);
  });

  it('desiste quando a Nagi foge para longe do posto', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open);
    const near = { x: open.x + 4, z: open.z };
    // Em alerta, corre um pouco atrás dela (sai da ronda)
    run([s], 2.5, () => sees(near, 1), near);
    expect(s.brain.awareness).toBe('alert');
    const gone = { x: open.x + enemyAiConfig.giveUp + 5, z: open.z };
    run([s], 0.2, () => sees(gone, 1), gone);
    expect(s.brain.awareness).toBe('return');
    // Vendo-a lá longe, não volta a correr atrás dela
    run([s], 3, () => sees(gone, 1), gone);
    expect(s.brain.awareness).not.toBe('alert');
  });

  it('um companheiro desmaiado à vista: vai olhar o corpo e, de lá, procura', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open);
    const body = clearAround(open, 5, 1);
    run([s], 0.1, () => fallenAt(body), null);
    expect(s.brain.awareness).toBe('suspicious');
    run([s], 12, () => fallenAt(body), null);
    expect(s.brain.awareness).toBe('search');
    expect(Math.hypot(s.position.x - body.x, s.position.z - body.z)).toBeLessThan(3);
  });

  it('uma lanterna que se apaga perto (ouvida) dá suspeita: ele vai ver a lanterna', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open);
    const lantern = clearAround(open, 6, 2);
    const start = Math.hypot(s.position.x - lantern.x, s.position.z - lantern.z);
    run([s], dt, () => hears(lantern, 0.9), null);
    expect(s.brain.awareness).toBe('suspicious');
    expect(s.brain.target).toMatchObject({ x: lantern.x, z: lantern.z });
    run([s], 6, nothing, null);
    expect(Math.hypot(s.position.x - lantern.x, s.position.z - lantern.z)).toBeLessThan(start - 2);
  });

  it('ruídos dão suspeita proporcional à força; ruído sozinho não põe em alerta', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open);
    const at = { x: open.x + 3, z: open.z };
    run([s], dt, () => hears(at, 0.2), null);
    const weak = s.brain.suspicion;
    expect(weak).toBeGreaterThan(0);
    expect(s.brain.awareness).toBe('patrol');
    run([s], dt, () => hears(at, 0.6), null);
    expect(s.brain.suspicion - weak).toBeGreaterThan(weak * 2);
    for (let i = 0; i < 10; i++) run([s], 0.2, () => hears(at, 1), null);
    expect(s.brain.awareness).toBe('suspicious');
    expect(s.brain.suspicion).toBeLessThan(1);
  });

  it('apanhar põe em alerta, virado para quem bateu; kunai do escuro vira busca na direção dela', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open, 0);
    // Golpe de frente (empurra para trás): alerta, ela logo à frente
    s.takeHit(hit({ dirX: 0, dirZ: -1, x: s.position.x, z: s.position.z + 0.6 }));
    expect(s.brain.awareness).toBe('alert');
    expect(s.brain.lastKnown!.z).toBeGreaterThan(s.position.z);
    // Outro, de kunai, vindo de longe (de -x), sem ninguém à vista
    fresh();
    const t = of('kurozumi-soldier');
    placeAt(t, open, 0);
    t.takeHit(hit({ attack: null, dirX: 1, dirZ: 0, x: t.position.x, z: t.position.z }));
    run([t], dt, nothing, null);
    expect(t.brain.awareness).toBe('search');
    expect(t.brain.lastKnown!.x).toBeLessThan(t.position.x - 5);
  });

  it('em alerta, avisa os vizinhos a até o raio do grito com linha de visão', () => {
    const blind: StealthWorld = { lineOfSight: () => false, lightAt: () => 1 };
    for (const [w, expected] of [
      [OPEN_WORLD, 'alert'],
      [blind, 'patrol'],
    ] as const) {
      fresh();
      const a = of('kurozumi-soldier', 0);
      const b = of('kurozumi-soldier', 1);
      const c = of('kurozumi-soldier', 2);
      placeAt(a, open);
      placeAt(b, { x: open.x + 6, z: open.z });
      // Longe demais para ouvir
      placeAt(c, clearAround(open, a.tactics.callRadius + 8));
      const nagi = { x: open.x, z: open.z + 5 };
      run([a, b, c], 1.5, (e) => (e === a ? sees(nagi, 1) : nothing()), nagi, { world: w });
      expect(a.brain.awareness).toBe('alert');
      expect(b.brain.awareness).toBe(expected);
      expect(c.brain.awareness).toBe('patrol');
      if (expected === 'alert') expect(b.brain.lastKnown).toMatchObject({ x: nagi.x, z: nagi.z });
    }
  });

  it('no máximo dois atacando ao mesmo tempo; os outros rodeiam esperando a vez', () => {
    fresh();
    const soldiers = enemies.enemies.filter((e) => e.kind.id === 'kurozumi-soldier').slice(0, 4);
    expect(soldiers).toHaveLength(4);
    const nagi = { x: open.x, z: open.z };
    soldiers.forEach((s, i) => placeAt(s, clearAround(nagi, 6, i * 1.6), Math.atan2(-Math.sin(i * 1.6), -Math.cos(i * 1.6))));
    let worst = 0;
    let everAttacked = 0;
    // Quem está sem a vez sai de perto dela logo (no máximo ~1 s depois do próprio golpe)
    const inside = new Map<Enemy, number>();
    let crowding = 0;
    run(soldiers, 12, () => sees(nagi, 1), nagi, {
      each: () => {
        worst = Math.max(worst, enemies.squad.attackers);
        everAttacked = Math.max(everAttacked, soldiers.filter((s) => s.attacks.busy).length);
        for (const s of soldiers) {
          const close = Math.hypot(s.position.x - nagi.x, s.position.z - nagi.z) < s.tactics.waitRange[0] - 0.5;
          const t = close && !s.brain.attacking && !s.attacks.busy ? (inside.get(s) ?? 0) + dt : 0;
          inside.set(s, t);
          crowding = Math.max(crowding, t);
        }
      },
    });
    for (const s of soldiers) expect(s.brain.awareness).toBe('alert');
    expect(worst).toBe(2);
    expect(everAttacked).toBeLessThanOrEqual(2);
    expect(crowding).toBeLessThan(1.5);
    // O turno em si
    const squad = new EnemySquad(2);
    const [a, b, c] = soldiers.map((s) => s.brain);
    expect([squad.request(a), squad.request(b), squad.request(c)]).toEqual([true, true, false]);
    squad.release(a);
    expect(squad.request(c)).toBe(true);
  });

  it('o ataque furtivo (por trás, fora do alerta) derruba de uma vez; de frente, não', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open, 0);
    // De frente: a lâmina vem de +z e empurra para -z
    s.takeHit(hit({ dirX: 0, dirZ: -1, x: s.position.x, z: s.position.z + 0.6 }));
    expect(s.lastSneak).toBe(false);
    expect(s.combat.state).toBe('hurt');
    expect(s.combat.hp).toBe(s.combat.maxHp - 1);

    const t = of('kurozumi-soldier', 1);
    placeAt(t, { x: open.x + 4, z: open.z }, 0);
    // Por trás: vem de -z e empurra para +z (para onde ele olha)
    t.takeHit(hit({ dirX: 0, dirZ: 1, x: t.position.x, z: t.position.z - 0.6 }));
    expect(t.lastSneak).toBe(true);
    expect(t.combat.state).toBe('down');
    expect(enemies.takeSneaks()).toEqual([t]);
    expect(enemies.takeSneaks()).toEqual([]);

    // Em alerta, por trás não derruba
    const u = of('kurozumi-soldier', 2);
    placeAt(u, { x: open.x - 4, z: open.z }, 0);
    run([u], 1.5, () => sees({ x: open.x - 4, z: open.z + 5 }, 1), null);
    expect(u.brain.awareness).toBe('alert');
    u.takeHit(hit({ dirX: 0, dirZ: 1, x: u.position.x, z: u.position.z - 0.6 }));
    expect(u.lastSneak).toBe(false);
    expect(u.combat.state).toBe('hurt');
  });

  it('o funayūrei em alerta não sai da água funda', () => {
    fresh();
    const f = of('funayurei');
    const home = f.post.route[0];
    // A Nagi na margem mais perto
    let shore: P | null = null;
    for (let r = 4; r < 40 && !shore; r += 1) {
      for (let a = 0; a < Math.PI * 2 && !shore; a += 0.2) {
        const p = { x: home.x + Math.sin(a) * r, z: home.z + Math.cos(a) * r };
        if (ground().depthAt(p.x, p.z) < 0.05) shore = p;
      }
    }
    expect(shore).not.toBeNull();
    let shallowest = Infinity;
    let moved = 0;
    const start = f.position.clone();
    run([f], 15, () => sees(shore!, 1), shore, {
      each: () => {
        shallowest = Math.min(shallowest, ground().depthAt(f.position.x, f.position.z));
        moved = Math.max(moved, Math.hypot(f.position.x - start.x, f.position.z - start.z));
      },
    });
    expect(f.brain.awareness).toBe('alert');
    expect(shallowest).toBeGreaterThan(enemyAiConfig.deepWater);
    expect(Math.hypot(f.position.x - home.x, f.position.z - home.z)).toBeLessThan(enemyAiConfig.deepLeash);
    expect(moved).toBeGreaterThan(0.5);
  });

  it('a nure-onna em alerta não sai do lugar nem muda o rumo do corpo', () => {
    fresh();
    const n = of('nure-onna');
    const at = n.position.clone();
    const facing = n.facing;
    // Longe do alcance dos ataques (no preparo, o ataque a vira para ela: isso é dele)
    const nagi = { x: at.x + Math.sin(facing) * 8, z: at.z + Math.cos(facing) * 8 };
    run([n], 6, () => sees(nagi, 1), nagi);
    expect(n.brain.awareness).toBe('alert');
    expect(Math.hypot(n.position.x - at.x, n.position.z - at.z)).toBeLessThan(0.01);
    expect(n.facing).toBeCloseTo(facing, 6);
  });

  it('com a percepção de verdade: a Nagi parada à vista, de dia, põe o soldado em alerta e ele vem', () => {
    fresh();
    const s = of('kurozumi-soldier');
    placeAt(s, open, 0);
    const nagi = { x: open.x, z: open.z + 6 };
    const feet = { x: nagi.x, y: ground().heightAt(nagi.x, nagi.z), z: nagi.z };
    for (let i = 0; i < 4 / dt; i++) {
      time += dt;
      enemies.fixedUpdate(dt, quietContext(nagiAt(feet)));
      enemies.update(dt, time, undefined, null);
    }
    expect(s.brain.awareness).toBe('alert');
    expect(Math.hypot(s.position.x - nagi.x, s.position.z - nagi.z)).toBeLessThan(5);
  });

  it('sem a Nagi, a ronda segue igual (a cabeça fica na ronda)', () => {
    fresh();
    const k = of('kawauso');
    const twin = new Enemies({}, world).enemies.find((e) => e.kind.id === 'kawauso')!;
    for (let i = 0; i < 600; i++) {
      time += dt;
      k.brain.fixedUpdate(dt, emptySense(), quietContext(null));
      k.update(dt, time);
      twin.update(dt, time);
    }
    expect(k.brain.awareness).toBe('patrol');
    expect(k.position.distanceTo(twin.position)).toBeLessThan(1e-9);
  });
});
