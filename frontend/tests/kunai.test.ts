import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { KunaiThrower } from '../src/combat/kunai';
import { CombatTargets, type CombatTarget, type Hit } from '../src/combat/targets';
import { Physics, RAPIER } from '../src/core/physics';
import { kunaiConfig } from '../src/data/config';
import { GAME_ITEMS } from '../src/data/items';
import type { NoiseEvent } from '../src/enemies/enemy-ai';
import { Inventory } from '../src/inventory/inventory';
import { registerGameUses, useSelected, type PendingUse } from '../src/inventory/item-use';
import { Health } from '../src/player/health';
import { LanternFlames, lanternTargets, lightCircles, type Lantern } from '../src/world/lanterns';

const STEP = 1 / 60;

interface FakeTarget extends CombatTarget {
  readonly hits: Hit[];
}

/** Um alvo de mentira: cápsula de 1,7 m em pé em (x, 0, z). */
function fakeTarget(x: number, z: number, lockable = true): FakeTarget {
  const hits: Hit[] = [];
  return {
    position: { x, y: 0, z },
    radius: 0.35,
    height: 1.7,
    lockable,
    alive: true,
    hits,
    takeHit(hit) {
      hits.push(hit);
      return true;
    },
  };
}

/**
 * Um chão plano (topo em y = 0), o corpo da Nagi (uma cápsula em volta da mão, de onde a kunai sai)
 * e quem joga, olhando para +z.
 */
async function setup(opts: { handY?: number; walls?: { size: THREE.Vector3; at: THREE.Vector3 }[] } = {}) {
  const physics = await Physics.create();
  physics.addFixedBox(new THREE.Vector3(100, 1, 100), new THREE.Vector3(0, -0.5, 0));
  for (const w of opts.walls ?? []) physics.addFixedBox(w.size, w.at);
  const nagi = physics.world.createCollider(RAPIER.ColliderDesc.capsule(0.5, 0.3).setTranslation(0, 0.8, 0));
  physics.step(STEP);
  const targets = new CombatTargets();
  const drops: THREE.Vector3[] = [];
  const state = { lock: null as CombatTarget | null };
  const kunai = new KunaiThrower({
    physics,
    scene: new THREE.Scene(),
    targets,
    origin: () => ({ from: new THREE.Vector3(0, opts.handY ?? 1.35, 0), facing: 0 }),
    lockTarget: () => state.lock,
    ignore: () => nagi,
    drop: (at) => drops.push(at.clone()),
  });
  const fly = (seconds: number): NoiseEvent[] => {
    const noises: NoiseEvent[] = [];
    for (let t = 0; t < seconds; t += STEP) noises.push(...kunai.fixedUpdate(STEP));
    return noises;
  };
  return { physics, targets, drops, state, kunai, fly };
}

describe('kunai: mira, voo e acerto', () => {
  it('acerta o alvo travado (mesmo fora da frente), tira 1 e cai aos pés dele', async () => {
    const { targets, drops, state, kunai, fly } = await setup();
    const t = fakeTarget(6, 10);
    targets.add(t);
    state.lock = t;
    expect(kunai.throw()).toBe(true);
    const noises = fly(2);
    expect(t.hits).toHaveLength(1);
    expect(t.hits[0].damage).toBe(1);
    expect(t.hits[0].attack).toBeNull();
    expect(t.hits[0].finisher).toBe(false);
    expect(Math.hypot(t.hits[0].dirX, t.hits[0].dirZ)).toBeCloseTo(1, 5);
    expect(kunai.flying).toBe(0);
    expect(drops).toHaveLength(1);
    expect(Math.hypot(drops[0].x - 6, drops[0].z - 10)).toBeLessThan(1);
    expect(drops[0].y).toBeCloseTo(0, 1);
    expect(noises.some((n) => n.source === 'kunai')).toBe(true);
  });

  it('sem trava, a ajuda de mira pega o alvo do cone e ignora o de fora', async () => {
    const { targets, kunai, fly } = await setup();
    // A 9,5° da frente, a 12 m; e um mais perto, mas a 37°
    const inCone = fakeTarget(2, 12);
    const outside = fakeTarget(6, 8);
    targets.add(inCone);
    targets.add(outside);
    kunai.throw();
    fly(2);
    expect(inCone.hits).toHaveLength(1);
    expect(outside.hits).toHaveLength(0);
  });

  it('a ajuda de mira não escolhe quem não trava (lanterna) nem quem está longe demais', async () => {
    const { targets, drops, kunai, fly } = await setup();
    const far = fakeTarget(0, kunaiConfig.assistRange + 5);
    const unlockable = fakeTarget(1, 30, false);
    targets.add(far);
    targets.add(unlockable);
    kunai.throw();
    fly(3);
    expect(far.hits).toHaveLength(0);
    expect(unlockable.hits).toHaveLength(0);
    // Reto e um pouco para baixo: chega ao chão a ~12 m
    expect(drops).toHaveLength(1);
  });

  it('crava na parede, faz barulho lá e, depois de um tempo, cai no chão como item', async () => {
    const { drops, kunai, fly } = await setup({ walls: [{ size: new THREE.Vector3(6, 4, 0.5), at: new THREE.Vector3(0, 2, 8) }] });
    kunai.throw();
    const noises = fly(1);
    expect(kunai.stuck).toBe(1);
    expect(kunai.flying).toBe(0);
    expect(drops).toHaveLength(0);
    expect(noises).toHaveLength(1);
    const n = noises[0];
    expect(n.source).toBe('kunai');
    expect(n.radius).toBe(kunaiConfig.noiseRadius);
    expect(n.z).toBeCloseTo(7.75, 1);
    expect(n.y).toBeGreaterThan(0.2);
    fly(kunaiConfig.stickSeconds);
    expect(kunai.stuck).toBe(0);
    expect(drops).toHaveLength(1);
    expect(drops[0].y).toBeCloseTo(0, 1);
    expect(drops[0].z).toBeLessThan(7.75);
  });

  it('jogada reta, bate no chão à frente e vira item na hora', async () => {
    const { drops, kunai, fly } = await setup();
    kunai.throw();
    const noises = fly(2);
    expect(drops).toHaveLength(1);
    expect(drops[0].y).toBeCloseTo(0, 1);
    expect(drops[0].z).toBeGreaterThan(kunaiConfig.groundAhead - 2);
    expect(drops[0].z).toBeLessThan(kunaiConfig.groundAhead + 2);
    expect(Math.abs(drops[0].x)).toBeLessThan(0.05);
    expect(noises).toHaveLength(1);
    expect(noises[0].z).toBeCloseTo(drops[0].z, 3);
    expect(kunai.stuck).toBe(0);
  });

  it('não acerta quem jogou: sai de dentro do corpo dela sem cravar nele', async () => {
    const { drops, kunai, fly } = await setup();
    kunai.throw();
    fly(STEP);
    expect(kunai.flying).toBe(1);
    expect(kunai.stuck).toBe(0);
    expect(drops).toHaveLength(0);
  });

  it('espera o tempo entre um arremesso e outro', async () => {
    const { kunai, fly } = await setup();
    expect(kunai.canThrow()).toBe(true);
    expect(kunai.throw()).toBe(true);
    expect(kunai.canThrow()).toBe(false);
    expect(kunai.throw()).toBe(false);
    expect(kunai.flying).toBe(1);
    fly(kunaiConfig.cooldown + STEP);
    expect(kunai.canThrow()).toBe(true);
  });

  it('clear some com as kunai no ar e cravadas', async () => {
    const { kunai, fly } = await setup({ walls: [{ size: new THREE.Vector3(6, 4, 0.5), at: new THREE.Vector3(0, 2, 4) }] });
    kunai.throw();
    fly(0.5);
    expect(kunai.stuck).toBe(1);
    kunai.throw();
    kunai.clear();
    expect(kunai.stuck + kunai.flying).toBe(0);
  });
});

describe('lanternas: a corda corta', () => {
  const paper = (): Lantern => ({ kind: 'paper', yaw: 0, x: 0, y: 1.62, z: 3, ground: 0, lit: true });
  const stone = (): Lantern => ({ kind: 'stone', yaw: 0, x: 4, y: 1.3, z: 0, ground: 0, lit: true });

  it('só a de papel (pendurada) é alvo; corta uma vez, apaga e chama onCut', () => {
    const l = paper();
    const cut = vi.fn((lantern: Lantern) => {
      expect(lantern.lit).toBe(true);
      lantern.lit = false;
    });
    const list = lanternTargets([l, stone()], cut);
    expect(list).toHaveLength(1);
    const t = list[0];
    expect(t.lockable).toBe(false);
    expect(t.alive).toBe(true);
    const hit: Hit = { damage: 1, dirX: 0, dirZ: 1, knockback: 2, lift: 0, finisher: false, x: 0, y: 1.6, z: 3, attack: null };
    expect(t.takeHit(hit)).toBe(true);
    expect(cut).toHaveBeenCalledTimes(1);
    expect(l.lit).toBe(false);
    expect(l.cut).toBe(true);
    expect(t.alive).toBe(false);
    expect(t.takeHit(hit)).toBe(false);
    expect(cut).toHaveBeenCalledTimes(1);
    // Cortada, não ilumina mais, nem se alguém a der por acesa
    l.lit = true;
    expect(lightCircles([l])).toHaveLength(0);
  });

  it('a apagada não é alvo (a kunai passa)', () => {
    const l = paper();
    l.lit = false;
    expect(lanternTargets([l], () => {})[0].alive).toBe(false);
  });

  it('a kunai corta a corda, e a lanterna cai até o chão', async () => {
    const { targets, drops, kunai, fly } = await setup({ handY: 2 });
    const l = paper();
    const onCut = vi.fn((lantern: Lantern) => void (lantern.lit = false));
    for (const t of lanternTargets([l], onCut)) targets.add(t);
    kunai.throw();
    fly(1);
    expect(onCut).toHaveBeenCalledTimes(1);
    expect(l.cut).toBe(true);
    // A kunai cai debaixo da lanterna
    expect(drops).toHaveLength(1);
    expect(drops[0].y).toBeCloseTo(0, 1);
    expect(Math.hypot(drops[0].x - l.x, drops[0].z - l.z)).toBeLessThan(0.6);
    const flames = new LanternFlames([l]);
    for (let i = 0; i < 120; i++) flames.update(STEP, i * STEP);
    const falling = flames.object.getObjectByName('lantern-falling')!;
    expect(falling).toBeTruthy();
    expect(falling.position.y).toBeCloseTo(0.21, 2);
    flames.dispose();
  });
});

describe('kunai no inventário', () => {
  const catalog = (id: string) => GAME_ITEMS.find((d) => d.id === id);

  it('a kunai é usável: Usar joga no gesto e gasta uma', () => {
    registerGameUses();
    expect(catalog('kunai')?.pending).toBeUndefined();
    const inventory = new Inventory(catalog);
    inventory.add('kunai', 3);
    inventory.select(0);
    const health = new Health(10, 10);
    const thrower = { canThrow: vi.fn(() => true), throw: vi.fn(() => true) };
    const waiting: PendingUse[] = [];
    expect(useSelected({ health, inventory, kunai: thrower }, (u) => waiting.push(u))).toBe('used');
    expect(waiting.map((u) => [u.item, u.gesture])).toEqual([['kunai', 'throw']]);
    expect(thrower.throw).not.toHaveBeenCalled();
    expect(inventory.count('kunai')).toBe(3);
    expect(waiting[0].run()).toBe(true);
    expect(thrower.throw).toHaveBeenCalledTimes(1);
    expect(inventory.count('kunai')).toBe(2);
    // Sem quem jogue, ou no meio do intervalo, recusa no botão
    expect(useSelected({ health, inventory })).toBe('refused');
    thrower.canThrow.mockReturnValue(false);
    expect(useSelected({ health, inventory, kunai: thrower })).toBe('refused');
    expect(inventory.count('kunai')).toBe(2);
  });
});
