import { beforeAll, describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { CombatTargets, type Hit } from '../src/combat/targets';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, enemyConfig } from '../src/data/config';
import { Enemies, type Enemy, type EnemyKindId, type EnemyWorld } from '../src/enemies';
import { nagiAt, quietContext } from '../src/enemies/enemy-ai';
import { gateSiteOf } from '../src/world/gates';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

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

/** Passos fixos do combate (e da física), com a Nagi parada em `nagi`. */
function run(enemies: Enemies, physics: Physics, seconds: number, nagi: THREE.Vector3 | null, animate = false): void {
  const n = Math.round(seconds / PHYSICS_STEP);
  for (let i = 0; i < n; i++) {
    enemies.fixedUpdate(PHYSICS_STEP, quietContext(nagi ? nagiAt(nagi) : null));
    if (animate) enemies.update(PHYSICS_STEP, i * PHYSICS_STEP, undefined, nagi);
    physics.step(PHYSICS_STEP);
  }
}

/** Um ponto `d` metros na direção `yaw` (0 = +z). */
const ahead = (p: THREE.Vector3, yaw: number, d: number): THREE.Vector3 => new THREE.Vector3(p.x + Math.sin(yaw) * d, p.y, p.z + Math.cos(yaw) * d);

describe('inimigos levando golpe (Minasoko, com física)', () => {
  let physics: Physics;
  let enemies: Enemies;
  const of = (id: EnemyKindId): Enemy => enemies.enemies.find((e) => e.kind.id === id)!;
  const far = (e: Enemy): THREE.Vector3 => ahead(e.position, 0, enemyConfig.wakeDistance + 10);

  beforeAll(async () => {
    physics = await Physics.create();
    enemies = new Enemies({}, worldOf(buildWorldGround(physics, MINASOKO)), physics);
    physics.step(PHYSICS_STEP);
  });

  it('cada golpe tira vida, dá o tranco e o recuo; em zero ele desmaia e não leva mais golpe', () => {
    const e = of('kurozumi-soldier');
    const max = enemyConfig.hp['kurozumi-soldier'];
    expect(e.combat.hp).toBe(max);
    expect(e.alive).toBe(true);
    expect(e.takeHit(hit({ damage: 2, dirX: 1, dirZ: 0 }))).toBe(true);
    expect(e.combat.hp).toBe(max - 2);
    expect(e.combat.state).toBe('hurt');
    for (let i = 2; i < max; i++) e.takeHit(hit({ dirX: 1, dirZ: 0 }));
    expect(e.combat.state).toBe('down');
    expect(e.alive).toBe(false);
    expect(e.takeHit(hit())).toBe(false);
    run(enemies, physics, 0.1, far(e));
    // No chão: sem corpo na física, fora da trava de mira e dos golpes
    expect(e.combat.collisionEnabled).toBe(false);
    const targets = new CombatTargets();
    enemies.addTo(targets);
    expect(targets.lockable()).not.toContain(e);
    expect(targets.overlapSphere(e.position.x, e.position.y + 1, e.position.z, 1)).not.toContain(e);
    expect(e.combat.takeEvents().map((ev) => ev.kind)).toEqual([...Array(max - 1).fill('hit'), 'down']);
  });

  it('desmaiado, só levanta depois do tempo e com a Nagi longe; daí volta inteiro para o posto', () => {
    const e = of('kurozumi-soldier');
    expect(e.combat.state).toBe('down');
    const post = e.post.route[0];
    // Com a Nagi perto, fica no chão mesmo passado o tempo
    run(enemies, physics, enemyConfig.wakeAfter + 1, ahead(e.position, 1, 4));
    expect(e.combat.state).toBe('down');
    // Ela se afasta: ele levanta
    run(enemies, physics, enemyConfig.riseTime + 0.2, far(e));
    expect(e.combat.state).toBe('ok');
    expect(e.combat.hp).toBe(enemyConfig.hp['kurozumi-soldier']);
    expect(e.combat.collisionEnabled).toBe(true);
    // E anda de volta ao posto
    run(enemies, physics, 20, far(e), true);
    expect(Math.hypot(e.position.x - post.x, e.position.z - post.z)).toBeLessThan(0.5);
  });

  it('depois do tranco fica em guarda, virado para a Nagi; desiste quando ela se afasta', () => {
    const e = of('kawauso');
    const nagi = ahead(e.position, e.facing + Math.PI * 0.75, 3);
    e.takeHit(hit({ dirX: -Math.sin(e.facing), dirZ: -Math.cos(e.facing) }));
    run(enemies, physics, 1.5, nagi);
    expect(e.combat.state).toBe('guard');
    const want = Math.atan2(nagi.x - e.position.x, nagi.z - e.position.z);
    expect(Math.abs(Math.atan2(Math.sin(want - e.facing), Math.cos(want - e.facing)))).toBeLessThan(0.1);
    run(enemies, physics, 0.2, ahead(e.position, 0, enemyConfig.guardDrop + 2));
    expect(e.combat.state).toBe('ok');
  });

  it('o recuo para numa parede e não entra na água', () => {
    const e = of('kawauso');
    // Uma parede 1 m à frente do golpe
    const dir = { x: 1, z: 0 };
    const wallX = e.position.x + e.radius + 1;
    physics.addFixedBox(new THREE.Vector3(0.4, 4, 6), new THREE.Vector3(wallX + 0.2, e.position.y + 2, e.position.z));
    physics.step(PHYSICS_STEP);
    for (let i = 0; i < 3; i++) e.takeHit(hit({ damage: 0, dirX: dir.x, dirZ: dir.z, knockback: 12, finisher: true }));
    run(enemies, physics, 1.5, far(e));
    expect(e.position.x + e.radius).toBeLessThan(wallX + 0.05);
    expect(e.position.x).toBeGreaterThan(wallX - e.radius - 1.2);
    // A beira d'água: ele chega nela, mas não entra
    const shore = enemies.ground;
    let edge: { x: number; z: number; dx: number; dz: number } | null = null;
    for (let x = -300; x <= 300 && !edge; x += 3) {
      for (let z = -300; z <= 300 && !edge; z += 3) {
        if (!shore.clear(x, z)) continue;
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          if (shore.depthAt(x + dx * 2, z + dz * 2) > 0.6) {
            edge = { x, z, dx, dz };
            break;
          }
        }
      }
    }
    expect(edge).not.toBeNull();
    e.position.set(edge!.x, shore.heightAt(edge!.x, edge!.z), edge!.z);
    run(enemies, physics, 0.1, far(e));
    for (let i = 0; i < 3; i++) e.takeHit(hit({ damage: 0, dirX: edge!.dx, dirZ: edge!.dz, knockback: 12, finisher: true }));
    run(enemies, physics, 2, far(e));
    expect(shore.depthAt(e.position.x, e.position.z)).toBeLessThan(0.3);
  });

  it('o funayūrei se refaz na água funda e, se a vida zera lá, afunda e volta inteiro ao posto', () => {
    const f = of('funayurei');
    expect(f.combat.inDeepWater).toBe(true);
    f.takeHit(hit({ damage: 2 }));
    expect(f.combat.hp).toBe(enemyConfig.hp.funayurei - 2);
    run(enemies, physics, enemyConfig.regenDelay + 2 / enemyConfig.regen + 0.2, far(f));
    expect(f.combat.hp).toBe(enemyConfig.hp.funayurei);
    for (let i = 0; i < enemyConfig.hp.funayurei; i++) f.takeHit(hit());
    expect(f.combat.state).toBe('sunk');
    expect(f.alive).toBe(false);
    run(enemies, physics, enemyConfig.sunkTime + 0.1, far(f), true);
    expect(f.combat.state).toBe('ok');
    expect(f.combat.hp).toBe(enemyConfig.hp.funayurei);
    const home = f.post.route[0];
    expect(Math.hypot(f.position.x - home.x, f.position.z - home.z)).toBeLessThan(1);
    expect(f.combat.takeEvents().map((ev) => ev.kind)).toContain('surface');
  });

  it('a nure-onna não sai do lugar com o golpe, e desmaia como os outros', () => {
    const n = of('nure-onna');
    const at = n.position.clone();
    for (let i = 0; i < enemyConfig.hp['nure-onna']; i++) n.takeHit(hit({ knockback: 10 }));
    run(enemies, physics, 1, far(n), true);
    expect(n.combat.state).toBe('down');
    expect(Math.hypot(n.position.x - at.x, n.position.z - at.z)).toBeLessThan(0.01);
  });
});

describe('inimigos contra a Nagi (física real)', () => {
  it('ela não atravessa um soldado, e um combo derruba um kawauso', async () => {
    let ground: WorldGround | null = null;
    const sim = await PlayerSim.create({
      level: (physics) => {
        ground = buildWorldGround(physics, MINASOKO);
        return { spawn: ground.spawn, sync: () => {} };
      },
    });
    const enemies = new Enemies({}, worldOf(ground!), sim.physics);
    const targets = new CombatTargets();
    enemies.addTo(targets);
    sim.player.combatTargets = targets;
    sim.onStep = () => void enemies.fixedUpdate(PHYSICS_STEP, quietContext(nagiAt(sim.feet)));
    const g = ground!;
    const s = g.spawn;
    sim.placeAt(s.x, s.z, g.terrain.heightAt(s.x, s.z));
    sim.player.face(0);

    // Um soldado 2 m à frente; ela anda para ele por 2 s
    const soldier = enemies.enemies.find((e) => e.kind.id === 'kurozumi-soldier')!;
    const front = ahead(sim.feet, 0, 2);
    soldier.position.set(front.x, g.terrain.heightAt(front.x, front.z), front.z);
    soldier.combat.syncCollider();
    sim.step(0.1);
    sim.move(0, -1); // anda para +z (câmera em yaw 0: move.y = 1 vai para -z)
    sim.step(2);
    sim.move(0, 0);
    expect(soldier.position.z - sim.feet.z).toBeGreaterThan(soldier.radius + 0.2);
    // Tira o soldado do caminho
    soldier.position.x += 30;
    soldier.combat.syncCollider();

    // Um kawauso logo à frente: o combo até ele cair
    const kawauso = enemies.enemies.find((e) => e.kind.id === 'kawauso')!;
    const near = ahead(sim.feet, 0, 1.2);
    kawauso.position.set(near.x, g.terrain.heightAt(near.x, near.z), near.z);
    kawauso.combat.syncCollider();
    sim.step(0.1);
    sim.player.face(0);
    const before = sim.player.attackHits;
    for (let i = 0; i < 60 && kawauso.alive; i++) {
      sim.press('attack');
      sim.step(0.15);
    }
    expect(kawauso.combat.state).toBe('down');
    expect(sim.player.attackHits - before).toBe(kawauso.combat.hits);
  });
});
