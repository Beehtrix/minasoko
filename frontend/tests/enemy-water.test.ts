import { beforeAll, describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { Mogu } from '../src/companion/mogu';
import { COMMAND_LABELS, pickTarget, type CommandEnemy } from '../src/companion/mogu-command';
import { GESTURE_TIME } from '../src/companion/mogu-gestures';
import type { Hit } from '../src/combat/targets';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, bowConfig, jetPushConfig } from '../src/data/config';
import { Enemies, type Enemy, type EnemyKindId, type EnemyWorld } from '../src/enemies';
import { emptySense, type SenseReport } from '../src/enemies/enemy-ai';
import { createKnockMover, findShore, type KnockMover } from '../src/enemies/enemy-combat';
import { jetPush, waterAhead, type JetGround } from '../src/enemies/jet-push';
import { KawausoBow } from '../src/enemies/kawauso-bow';
import { gateSiteOf } from '../src/world/gates';
import type { Lantern } from '../src/world/lanterns';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, worldWaterDepth, type WorldGround } from '../src/world/world-level';

/**
 * O Mogu contra os inimigos: o jato empurrando (até a água), o kawauso se debatendo na água funda
 * e a reverência (dele ao Mogu, e do Mogu de volta, derramando o prato). Minasoko, física real.
 */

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

describe('o jato do Mogu e a água funda (Minasoko, com física)', () => {
  let physics: Physics;
  let enemies: Enemies;
  let mover: KnockMover;
  const of = (id: EnemyKindId): Enemy => enemies.enemies.find((e) => e.kind.id === id)!;
  /** A Nagi bem longe (o combate só a usa para a guarda e o levantar). */
  const away = { x: 9999, y: 0, z: 9999 };

  /** Passos do combate de um inimigo só (sem a IA nem a ronda: isso é de outros). */
  function run(e: Enemy, seconds: number, each?: () => boolean | void): void {
    for (let i = 0; i < Math.round(seconds / PHYSICS_STEP); i++) {
      e.combat.fixedUpdate(PHYSICS_STEP, away, mover);
      physics.step(PHYSICS_STEP);
      if (each?.()) return;
    }
  }

  /** Põe o inimigo de pé em (x, z), parado e inteiro. */
  function place(e: Enemy, x: number, z: number): void {
    e.position.set(x, enemies.ground.heightAt(x, z), z);
    e.combat.syncCollider();
    physics.step(PHYSICS_STEP);
    run(e, 0.6);
    e.combat.takeEvents();
  }

  /**
   * Uma beira com chão livre e, na direção (dx, dz), água funda logo adiante (a ~3 m), sem nada no
   * caminho: onde o jato joga alguém na água.
   */
  function findEdge(): { x: number; z: number; dx: number; dz: number } {
    const g = enemies.ground;
    for (let x = -300; x <= 300; x += 2) {
      for (let z = -300; z <= 300; z += 2) {
        if (!g.clear(x, z)) continue;
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          if (g.depthAt(x + dx * 3.2, z + dz * 3.2) < jetPushConfig.flounderDepth + 0.05) continue;
          return { x, z, dx, dz };
        }
      }
    }
    throw new Error('sem beira funda em Minasoko');
  }

  beforeAll(async () => {
    physics = await Physics.create();
    enemies = new Enemies({}, worldOf(buildWorldGround(physics, MINASOKO)), physics);
    mover = createKnockMover(physics);
    physics.step(PHYSICS_STEP);
  });

  it('o jato empurra quem está no ponto para longe da boca, sem dano; quem está longe, não', () => {
    const e = of('kurozumi-soldier');
    const s = enemies.ground.nearestClear(enemies.ground.world.spawn.x + 12, enemies.ground.world.spawn.z, 20)!;
    place(e, s.x, s.z);
    const start = e.position.clone();
    const mouth = new THREE.Vector3(start.x - 3, start.y + 0.7, start.z);
    // O ponto final do jato no peito dele; quem está longe não entra na conta
    const at = new THREE.Vector3(start.x + 0.3, start.y + 1, start.z + 0.2);
    expect(jetPush(enemies.enemies, at, mouth)).toBe(1);
    run(e, 1.5);
    expect(e.position.x - start.x).toBeGreaterThan(1.5);
    expect(Math.abs(e.position.z - start.z)).toBeLessThan(0.6);
    expect(e.combat.hp).toBe(e.combat.maxHp);
    expect(e.combat.takeEvents().map((ev) => ev.kind)).toContain('push');
    // Um jato que cai a 2 m dele, ou bem acima da cabeça, não empurra
    expect(jetPush(enemies.enemies, new THREE.Vector3(e.position.x + 2, e.position.y + 1, e.position.z), mouth)).toBe(0);
    expect(jetPush(enemies.enemies, new THREE.Vector3(e.position.x, e.position.y + e.combat.height + 1.5, e.position.z), mouth)).toBe(0);
    run(e, 6);
  });

  it('o golpe para na beira, mas o jato leva o kawauso para a água funda: lá ele se debate, leva o dobro e sai pela margem', () => {
    const e = of('kawauso');
    const edge = findEdge();
    const g = enemies.ground;
    place(e, edge.x, edge.z);
    // A espada: chega na beira e para
    for (let i = 0; i < 3; i++) e.takeHit(hit({ damage: 0, dirX: edge.dx, dirZ: edge.dz, knockback: 12, finisher: true }));
    run(e, 2);
    expect(g.depthAt(e.position.x, e.position.z)).toBeLessThan(jetPushConfig.shoreDepth + 0.05);
    expect(e.combat.state).not.toBe('flounder');
    run(e, 6);
    e.combat.takeEvents();

    // O jato, vindo de trás dele
    const p = e.position;
    const mouth = new THREE.Vector3(p.x - edge.dx * 3, p.y + 0.7, p.z - edge.dz * 3);
    expect(jetPush([e], new THREE.Vector3(p.x, p.y + 1, p.z), mouth)).toBe(1);
    run(e, 2, () => e.combat.state === 'flounder');
    expect(e.combat.state).toBe('flounder');
    expect(g.depthAt(e.position.x, e.position.z)).toBeGreaterThan(jetPushConfig.flounderDepth);
    expect(e.combat.takeEvents().map((ev) => ev.kind)).toContain('splash');
    // Vivo (leva golpe e trava a mira), mas não ataca; boia com a cabeça de fora
    expect(e.alive).toBe(true);
    expect(e.combat.lying).toBe(false);
    expect(e.combat.canAct).toBe(false);
    expect(e.combat.afloat).toBe(true);
    expect(e.combat.collisionEnabled).toBe(true);
    const surface = g.heightAt(e.position.x, e.position.z) + g.depthAt(e.position.x, e.position.z);
    expect(e.position.y).toBeCloseTo(surface - jetPushConfig.floatDepth, 1);
    // O dobro de dano, e continua se debatendo
    const hp = e.combat.hp;
    expect(e.takeHit(hit({ damage: 1 }))).toBe(true);
    expect(e.combat.hp).toBe(hp - jetPushConfig.damageScale);
    expect(e.combat.state).toBe('flounder');
    // Se debate um tempo e nada para a margem mais perto; sai em guarda (e volta à ronda)
    let out = 0;
    run(e, 40, () => {
      out += PHYSICS_STEP;
      return e.combat.state !== 'flounder';
    });
    expect(out).toBeGreaterThan(jetPushConfig.flounderTime.kawauso * 0.5);
    expect(e.combat.canAct).toBe(true);
    expect(g.depthAt(e.position.x, e.position.z)).toBeLessThan(jetPushConfig.shoreDepth);
    expect(e.position.y).toBeCloseTo(g.heightAt(e.position.x, e.position.z), 1);
    expect(e.combat.takeEvents().map((ev) => ev.kind)).toContain('ashore');
  });

  it('a margem mais perto é chão livre, fora d\'água', () => {
    const edge = findEdge();
    const g = enemies.ground;
    const deep = { x: edge.x + edge.dx * 3.2, z: edge.z + edge.dz * 3.2 };
    const shore = findShore(g, deep.x, deep.z)!;
    expect(shore).not.toBeNull();
    expect(g.depthAt(shore.x, shore.z)).toBeLessThan(jetPushConfig.shoreDepth);
    expect(Math.hypot(shore.x - deep.x, shore.z - deep.z)).toBeLessThan(5);
  });

  it('em terra, sem água à frente, o jato leva uns 4 m (speed / drag), escorregando por quase 1 s', () => {
    const e = of('kawauso');
    const g = enemies.ground;
    // Chão livre com 7 m livres em +x e nada de água a até waterReach + 1 m em volta
    let spot: { x: number; z: number } | null = null;
    for (let r = 10; r < 300 && !spot; r += 4) {
      for (let a = 0; a < Math.PI * 2 && !spot; a += 0.4) {
        const x = Math.round(g.world.spawn.x + Math.sin(a) * r);
        const z = Math.round(g.world.spawn.z + Math.cos(a) * r);
        let ok = true;
        for (let s = 0; s <= 7 && ok; s += 0.5) for (const l of [-0.6, 0, 0.6]) ok &&= g.clear(x + s, z + l);
        for (let k = 0; k < 16 && ok; k++) ok = g.depthAt(x + Math.sin(k * 0.39) * (jetPushConfig.waterReach + 1), z + Math.cos(k * 0.39) * (jetPushConfig.waterReach + 1)) <= 0.05;
        if (ok) spot = { x, z };
      }
    }
    expect(spot).not.toBeNull();
    place(e, spot!.x, spot!.z);
    const start = e.position.clone();
    const mouth = new THREE.Vector3(start.x - 3, start.y + 0.7, start.z);
    expect(jetPush([e], new THREE.Vector3(start.x, start.y + 1, start.z), mouth)).toBe(1);
    run(e, 0.3);
    // Ainda escorregando depois de 0,3 s (o golpe, com o freio dele, já teria parado)
    const early = e.position.x - start.x;
    expect(early).toBeLessThan((jetPushConfig.speed / jetPushConfig.drag) * 0.75);
    run(e, 2);
    const slid = e.position.x - start.x;
    expect(slid).toBeGreaterThan(jetPushConfig.speed / jetPushConfig.drag - 0.4);
    expect(slid).toBeLessThan(jetPushConfig.speed / jetPushConfig.drag + 0.3);
    expect(e.combat.state).not.toBe('flounder');
    run(e, 6);
  });

  it('com a água funda a 6–9 m à frente (mais longe que o escorregão de terra), o jato leva o kawauso até ela', () => {
    const e = of('kawauso');
    const g = enemies.ground;
    // Uma beira de verdade em que a água funda fica longe: nada fundo a menos de 5 m em volta
    let scene: { x: number; z: number; yaw: number; d: number } | null = null;
    for (let x = -300; x <= 300 && !scene; x += 2) {
      for (let z = -300; z <= 300 && !scene; z += 2) {
        if (!g.clear(x, z)) continue;
        for (let k = 0; k < 16 && !scene; k++) {
          const yaw = (k / 16) * Math.PI * 2;
          const w = waterAhead(g, x, z, yaw);
          if (!w || w.distance < 6 || w.distance > jetPushConfig.waterReach) continue;
          let near = false;
          for (let j = 0; j < 16 && !near; j++) near = g.depthAt(x + Math.sin(j * 0.39) * 5, z + Math.cos(j * 0.39) * 5) > jetPushConfig.flounderDepth;
          if (!near) scene = { x, z, yaw, d: w.distance };
        }
      }
    }
    expect(scene, 'uma beira com a água funda a 6–9 m').not.toBeNull();
    place(e, scene!.x, scene!.z);
    const p = e.position;
    const mouth = new THREE.Vector3(p.x - Math.sin(scene!.yaw) * 3, p.y + 0.7, p.z - Math.cos(scene!.yaw) * 3);
    expect(jetPush([e], new THREE.Vector3(p.x, p.y + 1, p.z), mouth)).toBe(1);
    run(e, 3, () => e.combat.state === 'flounder');
    expect(e.combat.state).toBe('flounder');
    expect(g.depthAt(e.position.x, e.position.z)).toBeGreaterThan(jetPushConfig.flounderDepth);
    // Sai pela margem como sempre
    run(e, 40, () => e.combat.state !== 'flounder');
    expect(e.combat.state).not.toBe('flounder');
    run(e, 6);
  });

  it('a água à frente: a mais perto no leque do rumo; parede no caminho ou longe demais, nada', () => {
    // Um chão de mentira: água funda a partir de z = 7; um muro em x = 3 (de z = 2 a 4)
    const deepAt = 7;
    const ground = (wall: boolean): JetGround => ({
      depthAt: (_x, z) => (z >= deepAt ? 2 : 0),
      clear: (x, z) => !(wall && Math.abs(x) < 3 && z > 2 && z < 4),
    });
    const straight = waterAhead(ground(false), 0, 0, 0)!;
    expect(straight.distance).toBeCloseTo(deepAt, 0);
    expect(straight.yaw).toBeCloseTo(0);
    // Mirando 20° de lado, ainda acha (e o rumo puxa para a água)
    const side = waterAhead(ground(false), 0, 0, (20 * Math.PI) / 180)!;
    expect(side).not.toBeNull();
    expect(side.distance).toBeLessThanOrEqual(jetPushConfig.waterReach);
    // Um muro no caminho tapa as direções que passam por ele
    expect(waterAhead(ground(true), 0, 0, 0)).toBeNull();
    // De costas para a água, ou longe demais, nada
    expect(waterAhead(ground(false), 0, 0, Math.PI)).toBeNull();
    expect(waterAhead(ground(false), 0, -(jetPushConfig.waterReach + 1), 0)).toBeNull();
  });

  it('o jato não empurra quem está no chão, nem a nure-onna', () => {
    const n = of('nure-onna');
    expect(jetPush([n], new THREE.Vector3(n.position.x, n.position.y + 1, n.position.z), new THREE.Vector3(n.position.x - 2, n.position.y + 1, n.position.z))).toBe(0);
    const s = of('kurozumi-soldier');
    for (let i = 0; i < s.combat.maxHp; i++) s.takeHit(hit());
    expect(s.combat.state).toBe('down');
    expect(jetPush([s], new THREE.Vector3(s.position.x, s.position.y + 0.3, s.position.z), new THREE.Vector3(s.position.x - 2, s.position.y + 1, s.position.z))).toBe(0);
  });
});

describe('a reverência do kawauso ao Mogu', () => {
  let physics: Physics;
  let enemies: Enemies;
  let kawauso: Enemy;
  const sees: SenseReport = { ...emptySense(), seesMogu: true };
  const blind: SenseReport = emptySense();

  beforeAll(async () => {
    physics = await Physics.create();
    enemies = new Enemies({}, worldOf(buildWorldGround(physics, MINASOKO)), physics);
    kawauso = enemies.enemies.find((e) => e.kind.id === 'kawauso')!;
  });

  /** O Mogu a `d` m dele, de lado (90° à direita do rosto). */
  const moguAt = (d: number) => {
    const p = kawauso.position;
    const a = kawauso.facing + Math.PI / 2;
    return { x: p.x + Math.sin(a) * d, y: p.y, z: p.z + Math.cos(a) * d, present: true };
  };

  it('vendo o Mogu de perto, ele se vira, se curva e endireita; avisa uma vez só, e não repete logo', () => {
    const bow = new KawausoBow();
    const mogu = moguAt(3);
    // Sem ver, ou longe demais, ou o Mogu fora de cena: nada
    expect(bow.fixedUpdate(PHYSICS_STEP, kawauso, blind, mogu)).toBe(false);
    expect(bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, moguAt(bowConfig.reach + 1))).toBe(false);
    expect(bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, null)).toBe(false);
    expect(bow.amount).toBe(0);

    const facing = kawauso.facing;
    let starts = 0;
    let peak = 0;
    let peakAt = 0;
    const total = bowConfig.down + bowConfig.hold + bowConfig.up;
    const n = Math.round((total + 0.5) / PHYSICS_STEP);
    for (let i = 0; i < n; i++) {
      if (bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, mogu)) starts++;
      if (bow.amount > peak) [peak, peakAt] = [bow.amount, i * PHYSICS_STEP];
    }
    expect(starts).toBe(1);
    expect(peak).toBe(1);
    expect(peakAt).toBeGreaterThan(bowConfig.down * 0.8);
    expect(peakAt).toBeLessThan(bowConfig.down * 1.3);
    expect(bow.amount).toBe(0);
    expect(bow.bowing).toBe(false);
    // Virou para o Mogu
    const want = Math.atan2(mogu.x - kawauso.position.x, mogu.z - kawauso.position.z);
    expect(Math.abs(Math.atan2(Math.sin(want - kawauso.facing), Math.cos(want - kawauso.facing)))).toBeLessThan(0.15);
    kawauso.facing = facing;
    // Ainda na espera: não se curva de novo
    for (let i = 0; i < Math.round(5 / PHYSICS_STEP); i++) expect(bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, mogu)).toBe(false);
  });

  it('em alerta contra a Nagi, ou se debatendo na água, não se curva', () => {
    const bow = new KawausoBow();
    kawauso.brain.awareness = 'alert';
    expect(bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, moguAt(3))).toBe(false);
    kawauso.brain.awareness = 'patrol';
    const other = new KawausoBow();
    const soldier = enemies.enemies.find((e) => e.kind.id === 'kurozumi-soldier')!;
    expect(other.fixedUpdate(PHYSICS_STEP, soldier, sees, { x: soldier.position.x + 2, y: soldier.position.y, z: soldier.position.z })).toBe(false);
  });

  it('um golpe no meio da reverência a interrompe', () => {
    const mogu = moguAt(4);
    expect(kawauso.bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, mogu)).toBe(true);
    for (let i = 0; i < Math.round(0.8 / PHYSICS_STEP); i++) kawauso.bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, mogu);
    expect(kawauso.bow.amount).toBe(1);
    expect(kawauso.takeHit(hit({ damage: 0 }))).toBe(true);
    expect(kawauso.bow.active).toBe(false);
    for (let i = 0; i < Math.round(0.3 / PHYSICS_STEP); i++) expect(kawauso.bow.fixedUpdate(PHYSICS_STEP, kawauso, sees, mogu)).toBe(false);
    expect(kawauso.bow.amount).toBe(0);
  });
});

describe('o Mogu responde à reverência', () => {
  let physics: Physics;
  let ground: WorldGround;
  let mogu: Mogu;
  const nagi = new THREE.Vector3();

  const run = (seconds: number): void => {
    for (let i = 0; i < Math.round(seconds / PHYSICS_STEP); i++) {
      mogu.fixedUpdate(PHYSICS_STEP, nagi, 0);
      physics.step(PHYSICS_STEP);
      mogu.postPhysics();
    }
  };

  beforeAll(async () => {
    physics = await Physics.create();
    ground = buildWorldGround(physics);
    nagi.copy(ground.spawn);
    mogu = new Mogu(physics, { waterDepth: (x, y, z) => worldWaterDepth(ground.terrain, x, y, z) }, ground.spawn.clone().add(new THREE.Vector3(1.4, 0, 0)));
    physics.step(PHYSICS_STEP);
  });

  it('livre, vira para o kawauso, se curva e derrama o prato inteiro', () => {
    run(2);
    mogu.dish = 1;
    const f = mogu.feet;
    const from = { x: f.x - 3, y: f.y, z: f.z + 1 };
    expect(mogu.answerBow(from)).toBe(true);
    expect(mogu.act).toBe('bow');
    // Já curvado, não responde a outro
    expect(mogu.answerBow(from)).toBe(false);
    run(GESTURE_TIME.bow + 0.2);
    expect(mogu.act).toBeNull();
    expect(mogu.dish).toBeLessThan(0.02);
    const to = Math.atan2(from.x - mogu.feet.x, from.z - mogu.feet.z);
    expect(Math.abs(Math.atan2(Math.sin(to - mogu.facing), Math.cos(to - mogu.facing)))).toBeLessThan(0.3);
  });

  it('montado, não responde', () => {
    mogu.dish = 1;
    mogu.mount();
    expect(mogu.answerBow({ x: mogu.feet.x + 2, y: mogu.feet.y, z: mogu.feet.z })).toBe(false);
    mogu.unmount();
    expect(mogu.dish).toBe(1);
  });
});

describe('o comando aponta para inimigos', () => {
  const flat = { groundAt: () => 0, waterDepth: () => 0 };
  const from = new THREE.Vector3(0, 0, 0);
  const lantern = (x: number, z: number): Lantern => ({ kind: 'stone', yaw: 0, x, y: 1.4, z, ground: 0, lit: true });
  const foe = (x: number, z: number, alive = true): CommandEnemy => ({ position: new THREE.Vector3(x, 0, z), alive, height: 1.65 });

  it('escolhe o inimigo de pé à frente e mira no peito', () => {
    const e = foe(0.3, 6);
    const target = pickTarget(from, { x: 0, z: 1 }, { ...flat, lanterns: [], enemies: [e] });
    expect(target?.kind).toBe('enemy');
    expect(target?.kind === 'enemy' && target.enemy).toBe(e);
    expect(target!.point.y).toBeGreaterThan(0.8);
    expect(target!.point.y).toBeLessThan(1.3);
    expect(COMMAND_LABELS.enemy).toBe('Empurrar');
    // Atrás, longe demais, ou caído: não
    expect(pickTarget(from, { x: 0, z: -1 }, { ...flat, lanterns: [], enemies: [e] })).toBeNull();
    expect(pickTarget(from, { x: 0, z: 1 }, { ...flat, lanterns: [], enemies: [foe(0, 30)] })).toBeNull();
    expect(pickTarget(from, { x: 0, z: 1 }, { ...flat, lanterns: [], enemies: [foe(0, 6, false)] })).toBeNull();
  });

  it('entre lanterna e inimigo, o mais centrado; sem inimigo, a lanterna e a água como antes', () => {
    const l = lantern(3, 6);
    const e = foe(0.2, 7);
    expect(pickTarget(from, { x: 0, z: 1 }, { ...flat, lanterns: [l], enemies: [e] })?.kind).toBe('enemy');
    expect(pickTarget(from, { x: 0.5, z: 1 }, { ...flat, lanterns: [l], enemies: [foe(-3, 6)] })?.kind).toBe('lantern');
    expect(pickTarget(from, { x: 0, z: 1 }, { ...flat, lanterns: [l], enemies: [] })?.kind).toBe('lantern');
    expect(pickTarget(from, { x: 0, z: 1 }, { ...flat, lanterns: [l] })?.kind).toBe('lantern');
    const wet = { lanterns: [], groundAt: () => 0, waterDepth: (_x: number, _y: number, z: number) => (z > 4 ? 1 : 0) };
    expect(pickTarget(from, { x: 0, z: 1 }, wet)?.kind).toBe('water');
  });
});
