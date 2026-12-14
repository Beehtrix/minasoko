import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import { PHYSICS_STEP, lockOnConfig, playerConfig, trainingConfig } from '../src/data/config';
import { CombatTargets, sphereTouchesTarget, type CombatTarget, type Hit } from '../src/combat/targets';
import { TrainingDummy } from '../src/combat/training-dummy';
import { NO_DEFENSE, type NagiDefense } from '../src/combat/defense';
import { TrainingSpinner, type SpinnerStrike, type SpinnerVictim } from '../src/combat/training-spinner';
import { TrainingYard, siteTraining } from '../src/combat/training-yard';
import { ATTACKS, type AttackId } from '../src/player/attacks';
import { Health } from '../src/player/health';
import { LockOn, nextLockTarget, pickLockTarget } from '../src/player/lock-on';
import { SITES } from '../src/world/village-layout';
import { MINASOKO } from '../src/world/maps/minasoko';
import { PlayerSim } from './support/player-sim';

let physics: Physics;
beforeAll(async () => {
  physics = await Physics.create();
});

const hit = (over: Partial<Hit> = {}): Hit => ({ damage: 1, dirX: 0, dirZ: 1, knockback: 4.5, lift: 0.35, finisher: false, x: 0, y: 1, z: 0, attack: 'slash1', ...over });
const post = (x: number, z: number, over: Partial<CombatTarget> = {}): CombatTarget => ({
  position: { x, y: 0, z },
  radius: 0.3,
  height: 1.8,
  lockable: true,
  alive: true,
  takeHit: () => true,
  ...over,
});

describe('alvos de combate', () => {
  it('a esfera do golpe encosta na cápsula em pé, de lado, por cima e por baixo', () => {
    const t = post(0, 0);
    expect(sphereTouchesTarget(1, 1, 0, 0.8, t)).toBe(true);
    expect(sphereTouchesTarget(1.2, 1, 0, 0.8, t)).toBe(false);
    // Acima da cabeça e abaixo dos pés, a semiesfera conta
    expect(sphereTouchesTarget(0, 2.5, 0, 0.8, t)).toBe(true);
    expect(sphereTouchesTarget(0, 2.95, 0, 0.8, t)).toBe(false);
    expect(sphereTouchesTarget(0, -0.7, 0, 0.8, t)).toBe(true);
  });

  it('o registro só devolve os vivos, e a trava só os traváveis', () => {
    const targets = new CombatTargets();
    const a = post(0, 0);
    const b = post(0.2, 0, { alive: false });
    const c = post(-0.2, 0, { lockable: false });
    [a, b, c].forEach((t) => targets.add(t));
    expect(targets.overlapSphere(0, 1, 0, 0.5)).toEqual([a, c]);
    expect(targets.lockable()).toEqual([a]);
    targets.remove(a);
    expect(targets.all).toEqual([b, c]);
  });

  it('cada golpe da tabela alcança um boneco à frente e não um atrás (o giro e o mergulho, em volta)', () => {
    // A mesma conta do PlayerController.strike: centro do corpo + frente × alcance + altura
    const ids = Object.keys(ATTACKS) as AttackId[];
    for (const id of ids) {
      const def = ATTACKS[id];
      const center = (def.crouched ? playerConfig.crouchHeight : playerConfig.height) / 2;
      const ahead = new TrainingDummy({ kind: 'dummy', x: 0, y: 0, z: 1.1, yaw: 0 }, physics);
      const behind = new TrainingDummy({ kind: 'dummy', x: 0, y: 0, z: -1.1, yaw: 0 }, physics);
      const touches = (d: TrainingDummy): boolean => sphereTouchesTarget(0, center + def.height, def.reach, def.radius, d);
      expect(touches(ahead), `${id} alcança o da frente`).toBe(true);
      expect(touches(behind), `${id} ${def.around ? 'acerta' : 'não acerta'} o de trás`).toBe(!!def.around);
      expect(def.damage, `${id} tira vida`).toBeGreaterThan(0);
      ahead.dispose();
      behind.dispose();
    }
  });
});

describe('boneco de palha', () => {
  it('balança para o lado do golpe e volta ao prumo', () => {
    const d = new TrainingDummy({ kind: 'dummy', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    expect(d.takeHit(hit({ dirX: 1, dirZ: 0 }))).toBe(true);
    let peak = 0;
    for (let i = 0; i < 20; i++) {
      d.fixedUpdate(PHYSICS_STEP);
      peak = Math.max(peak, d.lean);
    }
    expect(peak).toBeGreaterThan(0.15);
    expect(peak).toBeLessThanOrEqual(trainingConfig.dummyMaxTilt + 1e-6);
    for (let i = 0; i < 240; i++) d.fixedUpdate(PHYSICS_STEP);
    expect(d.lean).toBeLessThan(0.01);
    expect(d.takeEvents().map((e) => e.kind)).toEqual(['hit']);
    d.dispose();
  });

  it('desmonta depois de aguentar os pontos dele, não leva golpe no chão e volta amarrado', () => {
    const d = new TrainingDummy({ kind: 'dummy', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    for (let i = 0; i < trainingConfig.dummyToughness / 2; i++) d.takeHit(hit({ damage: 2 }));
    expect(d.alive).toBe(false);
    expect(d.breaks).toBe(1);
    expect(d.takeHit(hit())).toBe(false);
    const steps = Math.ceil(trainingConfig.dummyRespawn / PHYSICS_STEP) + 1;
    for (let i = 0; i < steps; i++) d.fixedUpdate(PHYSICS_STEP);
    expect(d.alive).toBe(true);
    expect(d.hp).toBe(trainingConfig.dummyToughness);
    expect(d.takeEvents().map((e) => e.kind)).toEqual([...Array(trainingConfig.dummyToughness / 2).fill('hit'), 'break', 'mend']);
    d.dispose();
  });

  it('o combo de verdade (física real) acerta o boneco à frente até ele desmontar', async () => {
    const sim = await PlayerSim.create();
    sim.placeAt(0, 24);
    sim.player.face(0); // de frente para +z
    const yard = new TrainingYard([{ kind: 'dummy', x: 0, y: 0, z: 25.2, yaw: 0 }], sim.physics);
    sim.player.combatTargets = yard.targets;
    sim.onStep = () => yard.fixedUpdate(PHYSICS_STEP, null);
    const dummy = yard.dummies[0];
    const hitsBefore = sim.player.attackHits;
    for (let i = 0; i < 40 && dummy.alive; i++) {
      sim.press('attack');
      sim.step(0.15);
    }
    expect(dummy.breaks).toBe(1);
    expect(sim.player.attackHits - hitsBefore).toBe(dummy.hits);
    // O poste tem colisão: ela não atravessa o boneco com os passos dos golpes
    expect(sim.feet.z).toBeLessThan(25.2 - 0.4);
  });

  it('o pátio do dojo de Minasoko tem dois bonecos e o giratório, no chão do terreno', () => {
    const dojo = SITES.find((s) => s.name === 'salão de treino')!;
    const spots = siteTraining([dojo], MINASOKO.siteHeight);
    expect(spots.map((s) => s.kind).sort()).toEqual(['dummy', 'dummy', 'spinner']);
    for (const s of spots) expect(s.y).toBeCloseTo(MINASOKO.siteHeight(dojo));
    // E os postes fixos de antes saíram dali
    expect(dojo.pieces.some((p) => p.piece === 'training-post')).toBe(false);
  });
});

describe('boneco giratório', () => {
  const standing = (x: number, z: number, over: Partial<SpinnerVictim> = {}): SpinnerVictim => ({ x, y: 0, z, radius: playerConfig.radius, height: playerConfig.height, dodging: false, ...over });

  it('o braço alto acerta em pé e passa por cima de quem está agachada; o baixo passa por baixo de quem pula', () => {
    const s = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    // O braço alto aponta para +z; o baixo, para -z
    expect(s.armHits(standing(0, 0.9))).not.toBeNull();
    expect(s.armHits(standing(0, 0.9, { height: playerConfig.crouchHeight }))).toBeNull();
    expect(s.armHits(standing(0, -0.9))).not.toBeNull();
    expect(s.armHits(standing(0, -0.9, { y: 0.5 }))).toBeNull();
    // Longe da ponta, nada
    expect(s.armHits(standing(0, 1.8))).toBeNull();
    s.dispose();
  });

  it('gira devagar, avisa chacoalhando e dá a volta rápida; só a rápida machuca', () => {
    const s = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    const seen = new Set<string>();
    let hurtInIdle = false;
    for (let t = 0; t < 8; t += PHYSICS_STEP) {
      s.fixedUpdate(PHYSICS_STEP, null);
      seen.add(s.phase);
      if (s.phase === 'idle' && s.dangerous) hurtInIdle = true;
    }
    expect([...seen].sort()).toEqual(['idle', 'settle', 'swing', 'warn']);
    expect(hurtInIdle).toBe(false);
    expect(s.takeEvents().map((e) => e.kind)).toEqual(expect.arrayContaining(['warn', 'swing']));
    s.dispose();
  });

  it('no meio do rolamento o braço passa sem acertar', () => {
    const s = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    s.swingNow();
    let strikes = 0;
    for (let t = 0; t < 1.5; t += PHYSICS_STEP) if (s.fixedUpdate(PHYSICS_STEP, standing(0.6, 0.6, { dodging: true }))) strikes++;
    expect(strikes).toBe(0);
    for (let t = 0; t < 1.5 && strikes === 0; t += PHYSICS_STEP) if (s.fixedUpdate(PHYSICS_STEP, standing(0.6, 0.6))) strikes++;
    s.swingNow();
    for (let t = 0; t < 1.5 && strikes === 0; t += PHYSICS_STEP) if (s.fixedUpdate(PHYSICS_STEP, standing(0.6, 0.6))) strikes++;
    expect(strikes).toBe(1);
    s.dispose();
  });

  describe('contra a guarda dela', () => {
    /** A guarda dela olhando para o poste (na origem) a partir de (x, z). */
    const guard = (x: number, z: number, over: Partial<NagiDefense> = {}): NagiDefense => {
      const len = Math.hypot(x, z);
      return { ...NO_DEFENSE, facingX: -x / len, facingZ: -z / len, ...over };
    };
    /** Solta a volta rápida e devolve o primeiro golpe que tocou nela (ou null). */
    const firstStrike = (s: TrainingSpinner, v: SpinnerVictim): SpinnerStrike | null => {
      s.swingNow();
      for (let t = 0; t < 1.5; t += PHYSICS_STEP) {
        const strike = s.fixedUpdate(PHYSICS_STEP, v);
        if (strike) return strike;
      }
      return null;
    };

    it('o braço alto aparado ricocheteia: volta para trás, freia e não conta como acerto', () => {
      const s = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      const strike = firstStrike(s, standing(0.6, 0.6, { defense: guard(0.6, 0.6, { parrying: true }) }));
      expect(strike?.outcome).toBe('parried');
      expect(s.omega).toBeLessThan(0);
      expect(s.phase).toBe('settle');
      expect(s.strikes).toBe(0);
      expect(s.parries).toBe(1);
      const kinds = s.takeEvents().map((e) => e.kind);
      expect(kinds).toContain('deflect');
      expect(kinds).not.toContain('strike');
      // Logo depois o braço já não machuca
      for (let t = 0; t < 0.7; t += PHYSICS_STEP) s.fixedUpdate(PHYSICS_STEP, null);
      expect(s.dangerous).toBe(false);
      s.dispose();
    });

    it('bloqueado de frente sai marcado, sem o evento de acerto; de costas, pega', () => {
      const s = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      const blocked = firstStrike(s, standing(0.6, 0.6, { defense: guard(0.6, 0.6, { blocking: true }) }));
      expect(blocked).toMatchObject({ outcome: 'blocked' });
      expect(blocked!.y).toBeGreaterThan(0);
      expect(s.takeEvents().map((e) => e.kind)).not.toContain('strike');
      const back = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      const behind = guard(-0.6, -0.6, { parrying: true });
      expect(firstStrike(back, standing(0.6, 0.6, { defense: behind }))?.outcome).toBe('hit');
      expect(back.strikes).toBe(1);
      s.dispose();
      back.dispose();
    });

    it('o braço baixo não se apara nem se bloqueia', () => {
      // Em (-0.6, -0.6) o braço baixo (que aponta para -z) chega antes do alto
      const s = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      const strike = firstStrike(s, standing(-0.6, -0.6, { defense: guard(-0.6, -0.6, { parrying: true, blocking: true }) }));
      expect(strike?.outcome).toBe('hit');
      s.dispose();
    });

    it('rolando: logo no começo do rolamento é esquiva perfeita; depois, o braço só passa', () => {
      const early = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      const perfect = firstStrike(early, standing(0.6, 0.6, { dodging: true, defense: { ...NO_DEFENSE, rollT: 0.1 } }));
      expect(perfect?.outcome).toBe('perfect-dodge');
      expect(early.strikes).toBe(0);
      expect(early.takeEvents().map((e) => e.kind)).not.toContain('strike');
      // Vale para o braço baixo também
      const low = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      expect(firstStrike(low, standing(-0.6, -0.6, { dodging: true, defense: { ...NO_DEFENSE, rollT: 0.2 } }))?.outcome).toBe('perfect-dodge');
      const late = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
      expect(firstStrike(late, standing(0.6, 0.6, { dodging: true, defense: { ...NO_DEFENSE, rollT: 0.6 } }))).toBeNull();
      early.dispose();
      low.dispose();
      late.dispose();
    });
  });

  it('bater nele no aviso adia a volta rápida uma vez', () => {
    const a = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    const b = new TrainingSpinner({ kind: 'spinner', x: 0, y: 0, z: 0, yaw: 0 }, physics);
    const untilWarn = (s: TrainingSpinner): void => {
      while (s.phase !== 'warn') s.fixedUpdate(PHYSICS_STEP, null);
    };
    untilWarn(a);
    untilWarn(b);
    b.takeHit(hit());
    b.takeHit(hit());
    const warnFor = (s: TrainingSpinner): number => {
      let t = 0;
      for (; s.phase === 'warn'; t += PHYSICS_STEP) s.fixedUpdate(PHYSICS_STEP, null);
      return t;
    };
    const lag = warnFor(b) - warnFor(a);
    expect(lag).toBeCloseTo(trainingConfig.spinnerDelay, 1);
    a.dispose();
    b.dispose();
  });

  it('com física real: parada no caminho do braço, ela perde vida, é empurrada e fica sem controle um instante', async () => {
    const sim = await PlayerSim.create();
    sim.placeAt(0, 24.9);
    const yard = new TrainingYard([{ kind: 'spinner', x: 0, y: 0, z: 24, yaw: 0 }], sim.physics);
    const health = new Health(10);
    const spinner = yard.spinners[0];
    spinner.swingNow();
    let knockedAt: THREE.Vector3 | null = null;
    sim.onStep = () => {
      health.update(PHYSICS_STEP);
      const f = sim.feet;
      for (const push of yard.fixedUpdate(PHYSICS_STEP, { x: f.x, y: f.y, z: f.z, radius: playerConfig.radius, height: playerConfig.height, dodging: sim.player.dodging })) {
        if (health.damage(trainingConfig.spinnerDamage, 'enemy')) {
          sim.player.knock(push.dirX, push.dirZ, trainingConfig.spinnerKnock, trainingConfig.spinnerLift);
          knockedAt ??= f.clone();
        }
      }
    };
    for (let i = 0; i < 90 && !knockedAt; i++) sim.step(PHYSICS_STEP);
    expect(knockedAt).not.toBeNull();
    expect(health.current).toBe(10 - trainingConfig.spinnerDamage);
    expect(sim.player.staggered).toBe(true);
    // Empurrada, o golpe não sai
    sim.press('attack');
    sim.step(0.1);
    expect(sim.player.state).toBe('move');
    sim.step(0.4);
    expect(sim.feet.distanceTo(knockedAt!)).toBeGreaterThan(0.6);
    expect(sim.player.staggered).toBe(false);
  });
});

describe('trava de mira', () => {
  const from = { x: 0, z: 0 };
  // Câmera com yaw 0 olha para -z
  const yaw = 0;

  it('trava o alvo mais ao centro da tela, dentro do alcance', () => {
    const center = post(0.5, -6);
    const side = post(-4, -3);
    const far = post(0, -(lockOnConfig.range + 1));
    const behind = post(0, 5);
    expect(pickLockTarget(from, yaw, [side, center, far, behind])).toBe(center);
    expect(pickLockTarget(from, yaw, [far, behind])).toBeNull();
    // Atrás, mas colado nela, vale
    expect(pickLockTarget(from, yaw, [post(0, 1.5)])).not.toBeNull();
  });

  it('um tranco para o lado troca para o vizinho daquele lado da tela', () => {
    const mid = post(0, -6);
    const right = post(3, -6);
    const left = post(-3, -6);
    expect(nextLockTarget(from, mid, 1, [mid, right, left])).toBe(right);
    expect(nextLockTarget(from, mid, -1, [mid, right, left])).toBe(left);
    expect(nextLockTarget(from, right, 1, [mid, right, left])).toBeNull();
  });

  it('solta sozinha longe demais ou com o alvo desmontado; o botão alterna', () => {
    const targets = new CombatTargets();
    const t = { ...post(0, -5), alive: true };
    targets.add(t);
    const lock = new LockOn();
    expect(lock.toggle(from, yaw, targets)).toBe(true);
    lock.update(PHYSICS_STEP, { x: 0, z: lockOnConfig.release - 6 }, targets);
    expect(lock.locked).toBe(true);
    lock.update(PHYSICS_STEP, { x: 0, z: lockOnConfig.release }, targets);
    expect(lock.locked).toBe(false);
    lock.toggle(from, yaw, targets);
    t.alive = false;
    lock.update(PHYSICS_STEP, from, targets);
    expect(lock.locked).toBe(false);
    t.alive = true;
    lock.toggle(from, yaw, targets);
    expect(lock.toggle(from, yaw, targets)).toBe(false);
  });

  it('de guarda, andando de lado toca a passada de lado; para trás, a passada ao contrário', async () => {
    const sim = await PlayerSim.create({ animated: true });
    const actions = (sim.animator as unknown as { actions: Record<string, THREE.AnimationAction> }).actions;
    sim.placeAt(0, 24);
    sim.player.face(0);
    sim.player.lockTarget = { x: 0, z: 40 };
    sim.move(-1, 0); // anda para -x: de frente para +z, é a direita dela
    sim.step(0.8);
    expect(actions.strafeR.getEffectiveWeight()).toBeGreaterThan(0.6);
    expect(actions.walk.getEffectiveWeight()).toBeLessThan(0.2);
    sim.move(0, -1); // anda para +z, na direção do alvo
    sim.step(0.8);
    expect(actions.walk.timeScale).toBeGreaterThan(0);
    sim.move(0, 1); // anda para -z, para longe do alvo: de costas
    sim.step(0.8);
    expect(Math.cos(sim.player.facing)).toBeGreaterThan(0.95);
    expect(actions.walk.timeScale).toBeLessThan(0);
    expect(actions.strafeL.getEffectiveWeight() + actions.strafeR.getEffectiveWeight()).toBeLessThan(0.2);
  });

  it('de guarda ela anda de lado encarando o alvo, e o golpe sai na direção dele', async () => {
    const sim = await PlayerSim.create();
    sim.placeAt(0, 24);
    sim.player.face(Math.PI); // de costas para o alvo
    sim.player.lockTarget = { x: 0, z: 28 };
    // Andando para o lado (-x)
    sim.move(-1, 0);
    sim.step(0.6);
    const f = sim.feet;
    const toTarget = Math.atan2(0 - f.x, 28 - f.z);
    expect(f.x).toBeLessThan(-1); // andou mesmo para o lado
    expect(Math.abs(Math.atan2(Math.sin(toTarget - sim.player.facing), Math.cos(toTarget - sim.player.facing)))).toBeLessThan(0.08);
    expect(Math.hypot(sim.player.velocity.x, sim.player.velocity.z)).toBeCloseTo(playerConfig.guardSpeed, 0);
    // O golpe vira para o alvo mesmo com o direcional para o lado
    sim.player.lockTarget = { x: -6, z: 24 };
    sim.press('attack');
    sim.step(0.12);
    expect(sim.player.state).toBe('attack');
    expect(Math.sin(sim.player.facing)).toBeLessThan(-0.95);
    sim.move(0, 0);
  });
});
