import { describe, expect, it } from 'vitest';
import { CombatTargets, type CombatTarget } from '../src/combat/targets';
import { Abbot } from '../src/enemies/abbot';
import { LockOn } from '../src/player/lock-on';

/** Um alvo de mentira: muda `alive`/`holdsLock` à mão (como o Abade mergulhando). */
function target(z: number, holdsLock?: boolean): CombatTarget & { alive: boolean; holdsLock?: boolean } {
  return { position: { x: 0, y: 0, z }, radius: 0.5, height: 2, lockable: true, alive: true, holdsLock, takeHit: () => true };
}

// A câmera com yaw π olha para +z (frente = (-sin, -cos))
const from = { x: 0, z: 0 };
const yaw = Math.PI;

describe('trava de mira com alvo que some e volta', () => {
  it('segura o alvo que deixou de levar golpe mas ainda segura a trava (o Abade debaixo d\'água)', () => {
    const targets = new CombatTargets();
    const boss = target(5, true);
    targets.add(boss);
    const lock = new LockOn();
    expect(lock.toggle(from, yaw, targets)).toBe(true);
    // Mergulhou: não leva golpe, nem entra na lista de escolha, mas a trava fica
    boss.alive = false;
    lock.update(1 / 60, from, targets);
    expect(lock.target).toBe(boss);
    expect(targets.lockable()).not.toContain(boss);
    expect(targets.overlapSphere(0, 1, 5, 1)).not.toContain(boss);
    // Emergiu: segue travado
    boss.alive = true;
    lock.update(1 / 60, from, targets);
    expect(lock.target).toBe(boss);
    // Derrota: solta
    boss.alive = false;
    boss.holdsLock = false;
    lock.update(1 / 60, from, targets);
    expect(lock.target).toBeNull();
  });

  it('o alvo comum (sem holdsLock) solta quando deixa de levar golpe, como antes', () => {
    const targets = new CombatTargets();
    const dummy = target(5);
    targets.add(dummy);
    const lock = new LockOn();
    lock.toggle(from, yaw, targets);
    expect(lock.target).toBe(dummy);
    dummy.alive = false;
    lock.update(1 / 60, from, targets);
    expect(lock.target).toBeNull();
  });

  it('o Abade: a trava atravessa o mergulho (sink, under, emerge) e solta na derrota', () => {
    const targets = new CombatTargets();
    const abbot = new Abbot(null, null);
    abbot.engaged = true;
    abbot.position.set(0, 0, 5);
    abbot.start('stand');
    targets.add(abbot);
    const lock = new LockOn();
    expect(lock.toggle(from, yaw, targets)).toBe(true);
    for (const act of ['sink', 'under', 'emerge', 'stand'] as const) {
      abbot.start(act);
      lock.update(1 / 60, from, targets);
      expect(lock.target, act).toBe(abbot);
    }
    // Debaixo d'água, golpe não pega
    abbot.start('under');
    expect(abbot.alive).toBe(false);
    expect(abbot.takeHit({ damage: 10, dirX: 0, dirZ: 1, knockback: 0, lift: 0, finisher: false, x: 0, y: 1, z: 5, attack: null })).toBe(false);
    abbot.start('defeat');
    lock.update(1 / 60, from, targets);
    expect(lock.target).toBeNull();
  });

  it('o alvo que segura a trava ainda solta longe demais ou fora da lista', () => {
    const targets = new CombatTargets();
    const boss = target(5, true);
    targets.add(boss);
    const lock = new LockOn();
    lock.toggle(from, yaw, targets);
    boss.alive = false;
    lock.update(1 / 60, { x: 0, z: -20 }, targets);
    expect(lock.target).toBeNull();
    lock.toggle(from, yaw, targets);
    expect(lock.target).toBeNull(); // debaixo d'água não dá para travar de novo
    boss.alive = true;
    lock.toggle(from, yaw, targets);
    boss.alive = false;
    targets.remove(boss);
    lock.update(1 / 60, from, targets);
    expect(lock.target).toBeNull();
  });
});
