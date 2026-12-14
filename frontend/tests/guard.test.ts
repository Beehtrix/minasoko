import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { PHYSICS_STEP, defenseConfig as cfg, playerConfig } from '../src/data/config';
import { CombatTargets, type CombatTarget, type Hit } from '../src/combat/targets';
import { ATTACKS, attackConfig } from '../src/player/attacks';
import { Guard } from '../src/player/guard';
import { PlayerSim } from './support/player-sim';

const DT = PHYSICS_STEP;

/** Avança a guarda `seconds` com o botão `held` e o resto parado. */
function run(g: Guard, seconds: number, held: boolean, canGuard = true): void {
  for (let t = 0; t < seconds - 1e-9; t += DT) g.fixedUpdate(DT, held, false, canGuard);
}

describe('Guard (estado e tempo)', () => {
  it('o aperto abre a janela do aparo; segurando depois dela, bloqueia; solta, abaixa', () => {
    const g = new Guard();
    g.fixedUpdate(DT, true, true, true);
    expect(g.parrying).toBe(true);
    expect(g.blocking).toBe(false);
    expect(g.raised).toBe(true);
    run(g, cfg.parryWindow, true);
    expect(g.parrying).toBe(false);
    expect(g.blocking).toBe(true);
    g.fixedUpdate(DT, false, false, true);
    expect(g.raised).toBe(false);
  });

  it('um toque só (sem segurar) é só a janela do aparo', () => {
    const g = new Guard();
    g.fixedUpdate(DT, false, true, true);
    expect(g.parrying).toBe(true);
    run(g, cfg.parryWindow, false);
    expect(g.raised).toBe(false);
  });

  it('apertar de novo antes do parryCooldown não reabre a janela', () => {
    const g = new Guard();
    g.fixedUpdate(DT, false, true, true);
    run(g, cfg.parryWindow + 0.02, false);
    g.fixedUpdate(DT, false, true, true);
    expect(g.parrying).toBe(false);
    run(g, cfg.parryCooldown, false);
    g.fixedUpdate(DT, false, true, true);
    expect(g.parrying).toBe(true);
  });

  it('sem poder guardar, nada levanta e a janela fecha', () => {
    const g = new Guard();
    g.fixedUpdate(DT, true, true, false);
    expect(g.raised).toBe(false);
    g.fixedUpdate(DT, true, true, true);
    expect(g.parrying).toBe(true);
    g.fixedUpdate(DT, true, false, false);
    expect(g.raised).toBe(false);
  });

  it('o bloqueio enche a postura; cheia, a guarda quebra por guardBreakTime e a postura zera no fim', () => {
    const g = new Guard();
    const dmg = 1;
    const hits = Math.ceil(cfg.postureMax / (dmg * cfg.postureCost));
    for (let i = 0; i < hits - 1; i++) expect(g.absorb(dmg)).toBe('held');
    expect(g.postureLevel).toBeCloseTo(((hits - 1) * dmg * cfg.postureCost) / cfg.postureMax, 5);
    expect(g.absorb(dmg)).toBe('broken');
    expect(g.broken).toBe(true);
    expect(g.breaks).toBe(1);
    expect(g.postureLevel).toBe(1);
    // Quebrada não guarda, nem apertando
    g.fixedUpdate(DT, true, true, true);
    expect(g.raised).toBe(false);
    run(g, cfg.guardBreakTime, true);
    expect(g.broken).toBe(false);
    expect(g.posture).toBe(0);
  });

  it('a postura esvazia sozinha depois de postureDelay', () => {
    const g = new Guard();
    g.absorb(1);
    const full = g.posture;
    run(g, cfg.postureDelay * 0.8, false);
    expect(g.posture).toBe(full);
    run(g, cfg.postureDelay * 0.2 + 0.3, false);
    expect(g.posture).toBeLessThan(full);
    run(g, 10, false);
    expect(g.posture).toBe(0);
  });

  it('o aparo alivia a postura e abre o contra-golpe, que fecha sozinho ou ao ser gasto', () => {
    const g = new Guard();
    g.absorb(2);
    const before = g.posture;
    g.parried();
    expect(g.parries).toBe(1);
    expect(g.posture).toBeCloseTo(Math.max(0, before - cfg.parryRelief), 5);
    expect(g.counterReady).toBe(true);
    run(g, cfg.counterWindow + DT, false);
    expect(g.counterReady).toBe(false);
    g.perfectDodge();
    expect(g.perfects).toBe(1);
    expect(g.consumeCounter()).toBe(true);
    expect(g.counterReady).toBe(false);
    expect(g.consumeCounter()).toBe(false);
  });

  it('reset volta ao zero e mantém os contadores', () => {
    const g = new Guard();
    g.fixedUpdate(DT, true, true, true);
    g.parried();
    g.absorb(1);
    g.reset();
    expect(g.raised).toBe(false);
    expect(g.posture).toBe(0);
    expect(g.counterReady).toBe(false);
    expect(g.parries).toBe(1);
    expect(g.blocks).toBe(1);
  });

  it('defense() conta o estado para os golpes', () => {
    const g = new Guard();
    g.fixedUpdate(DT, true, true, true);
    expect(g.defense(1, 0, null)).toEqual({ parrying: true, blocking: false, facingX: 1, facingZ: 0, rollT: null });
    run(g, cfg.parryWindow, true);
    expect(g.defense(0, 1, 0.3)).toEqual({ parrying: false, blocking: true, facingX: 0, facingZ: 1, rollT: 0.3 });
  });
});

/** Um alvo sem corpo (não barra o passo) que conta os golpes que leva. */
class FakeTarget implements CombatTarget {
  readonly position: THREE.Vector3;
  readonly radius = 0.35;
  readonly height = 1.6;
  readonly lockable = true;
  readonly alive = true;
  readonly hits: Hit[] = [];
  constructor(x: number, y: number, z: number) {
    this.position = new THREE.Vector3(x, y, z);
  }
  takeHit(hit: Hit): boolean {
    this.hits.push(hit);
    return true;
  }
}

describe('a Guarda no PlayerController (física real)', () => {
  let sim: PlayerSim;
  const hold = (held: boolean): void => void Object.assign(sim.input, { guardHeld: held });
  const hspeed = (): number => Math.hypot(sim.player.velocity.x, sim.player.velocity.z);

  beforeAll(async () => {
    sim = await PlayerSim.create();
  });

  /** Parada em (-5, 4), virada para +Z, guarda baixa e zerada. */
  function start(): void {
    hold(false);
    sim.player.lockTarget = null;
    sim.player.combatTargets = null;
    sim.placeAt(-5, 4);
    sim.player.face(0);
    sim.step(0.1);
  }

  it('apertar e segurar: apara, depois bloqueia; soltar abaixa', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.step(DT);
    expect(sim.player.guard.parrying).toBe(true);
    expect(sim.player.guardRaised).toBe(true);
    sim.step(cfg.parryWindow + 0.05);
    expect(sim.player.guard.blocking).toBe(true);
    hold(false);
    sim.step(DT);
    expect(sim.player.guardRaised).toBe(false);
  });

  it('defense: a frente é (sen, cos) do facing, e o rollT só rolando', () => {
    start();
    sim.player.face(Math.PI / 2);
    let d = sim.player.defense;
    expect(d.facingX).toBeCloseTo(1, 5);
    expect(d.facingZ).toBeCloseTo(0, 5);
    expect(d.rollT).toBeNull();
    sim.press('roll');
    sim.step(0.1);
    d = sim.player.defense;
    expect(sim.player.state).toBe('roll');
    expect(d.rollT).toBeGreaterThan(0);
    expect(d.rollT).toBeCloseTo(sim.player.rollProgress, 5);
    sim.step(1);
  });

  it('de guarda anda devagar e não corre', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.move(1, 0);
    sim.input.sprint = true;
    sim.step(1);
    expect(sim.player.guard.blocking).toBe(true);
    expect(hspeed()).toBeLessThanOrEqual(cfg.guardSpeed + 0.05);
    expect(hspeed()).toBeGreaterThan(cfg.guardSpeed * 0.8);
    hold(false);
    sim.step(1);
    expect(hspeed()).toBeGreaterThan(playerConfig.jogSpeed);
    sim.input.sprint = false;
    sim.move(0, 0);
    sim.step(0.5);
  });

  it('de guarda (sem trava) vira devagar para o comando', () => {
    start();
    const turnIn = (guard: boolean): number => {
      start();
      if (guard) sim.press('guard');
      hold(guard);
      sim.step(0.3);
      sim.move(-1, 0); // para -X: um quarto de volta
      sim.step(0.1);
      const turned = Math.abs(sim.player.facing);
      sim.move(0, 0);
      hold(false);
      sim.step(0.3);
      return turned;
    };
    const free = turnIn(false);
    const guarded = turnIn(true);
    expect(guarded).toBeLessThan(free * 0.7);
  });

  it('pular ou rolar baixa a guarda já no passo', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.step(0.3);
    expect(sim.player.guardRaised).toBe(true);
    sim.press('jump');
    sim.step(DT);
    expect(sim.player.guardRaised).toBe(false);
    sim.step(1);
    expect(sim.player.guard.blocking).toBe(true); // ainda segurando: volta ao pousar
    sim.press('roll');
    sim.step(DT);
    expect(sim.player.state).toBe('roll');
    expect(sim.player.guardRaised).toBe(false);
    hold(false);
    sim.step(1);
  });

  it('atacar de guarda abaixa a guarda e sai o golpe normal', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.step(0.3);
    sim.press('attack');
    sim.step(DT);
    expect(sim.player.state).toBe('attack');
    expect(sim.player.attackId).toBe('slash1');
    expect(sim.player.guardRaised).toBe(false);
    hold(false);
    sim.step(1);
  });

  it('apertar Guarda no fim do golpe solta o golpe e apara; no começo, o golpe segue', () => {
    start();
    sim.press('attack');
    sim.step(DT);
    sim.step(ATTACKS.slash1.time * 0.3);
    sim.press('guard');
    sim.step(DT);
    expect(sim.player.state).toBe('attack');
    sim.pressed.clear(); // no jogo o aperto guardado vence sozinho (o Input só guarda por um instante)
    sim.step(1);

    start();
    sim.press('attack');
    sim.step(DT);
    sim.step(ATTACKS.slash1.time * (attackConfig.moveCancelAt + 0.02));
    expect(sim.player.state).toBe('attack');
    sim.press('guard');
    sim.step(DT);
    expect(sim.player.state).toBe('move');
    expect(sim.player.guard.parrying).toBe(true);
    sim.step(1);
  });

  it('agachada, o aperto a levanta e apara', () => {
    start();
    sim.press('crouch');
    sim.step(0.3);
    expect(sim.player.crouching).toBe(true);
    sim.press('guard');
    sim.step(DT);
    expect(sim.player.crouching).toBe(false);
    expect(sim.player.guard.parrying).toBe(true);
    sim.step(0.5);
  });

  it('guarda quebrada: freia, não anda, não ataca nem rola', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.step(0.3);
    while (sim.player.guard.absorb(5) === 'held');
    expect(sim.player.guardBroken).toBe(true);
    sim.move(1, 0);
    sim.press('attack');
    sim.step(cfg.guardBreakTime * 0.5);
    expect(sim.player.state).toBe('move');
    expect(hspeed()).toBeLessThan(0.1);
    sim.press('roll');
    sim.step(DT);
    expect(sim.player.state).toBe('move');
    sim.step(cfg.guardBreakTime);
    expect(sim.player.guardBroken).toBe(false);
    expect(hspeed()).toBeGreaterThan(0.5);
    sim.move(0, 0);
    hold(false);
    sim.step(0.5);
  });

  it('o empurrão do bloqueio vai sumindo e não baixa a guarda', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.step(0.3);
    const z0 = sim.feet.z;
    sim.player.shove(0, -1, 2);
    sim.step(DT);
    expect(sim.player.guard.blocking).toBe(true);
    sim.step(playerConfig.knockTime);
    expect(sim.feet.z).toBeLessThan(z0 - 0.1);
    expect(sim.player.guard.blocking).toBe(true);
    expect(sim.player.knocks).toBe(0);
    expect(hspeed()).toBeLessThan(0.1);
    hold(false);
    sim.step(0.3);
  });

  it('o contra-golpe: depois do aparo, atacar puxa até o alvo à frente e acerta forte', () => {
    start();
    const targets = new CombatTargets();
    const f = sim.feet;
    const target = new FakeTarget(f.x, f.y, f.z + 3);
    targets.add(target);
    sim.player.combatTargets = targets;
    sim.player.guard.parried();
    expect(sim.player.guard.counterReady).toBe(true);
    sim.press('attack');
    sim.step(DT);
    expect(sim.player.state).toBe('attack');
    expect(sim.player.attackId).toBe('riposte');
    expect(sim.player.guard.counterReady).toBe(false);
    sim.step(ATTACKS.riposte.time);
    const dist = Math.hypot(target.position.x - sim.feet.x, target.position.z - sim.feet.z);
    expect(dist).toBeLessThan(1.4);
    expect(dist).toBeGreaterThan(0.4);
    expect(target.hits.length).toBe(1);
    expect(target.hits[0].damage).toBe(3);
    expect(target.hits[0].finisher).toBe(true);
    expect(target.hits[0].attack).toBe('riposte');
    sim.step(0.5);
    // Sem a janela, o golpe é o de sempre
    sim.press('attack');
    sim.step(DT);
    expect(sim.player.attackId).toBe('slash1');
    sim.step(1);
  });

  it('o contra-golpe sai do fim do rolamento no lugar do corte subindo', () => {
    start();
    sim.press('roll');
    sim.step(0.1);
    sim.player.guard.perfectDodge();
    sim.press('attack');
    sim.step(playerConfig.rollTime * attackConfig.rollAttackAt);
    sim.step(0.05);
    expect(sim.player.state).toBe('attack');
    expect(sim.player.attackId).toBe('riposte');
    sim.step(1);
  });

  it('teleportar zera a guarda (renascer, trocar de mapa)', () => {
    start();
    sim.press('guard');
    hold(true);
    sim.step(0.3);
    sim.player.guard.absorb(1);
    sim.player.guard.parried();
    hold(false);
    sim.player.teleport(new THREE.Vector3(-5, 0.05, 4));
    expect(sim.player.guardRaised).toBe(false);
    expect(sim.player.guard.posture).toBe(0);
    expect(sim.player.guard.counterReady).toBe(false);
    sim.step(0.3);
  });
});
