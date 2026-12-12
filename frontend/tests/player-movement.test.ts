import { beforeAll, describe, expect, it } from 'vitest';
import { playerConfig as cfg } from '../src/data/config';
import { ATTACKS } from '../src/player/attacks';
import { PlayerSim } from './support/player-sim';

/**
 * Movimento da Nagi com a física real, na fase de teste (world/test-level.ts):
 * muros de escalada em x = -18, muro comprido em x = -25, túnel baixo em z = 10..16.
 */
let sim: PlayerSim;

beforeAll(async () => {
  sim = await PlayerSim.create();
});

/** Anda até o muro (vindo de +X) e pula contra ele. */
function jumpAtWall(x: number, z: number): void {
  sim.placeAt(x, z);
  sim.move(-1, 0);
  sim.step(0.25);
  sim.press('jump');
  sim.step(1.2);
}

describe('pulo', () => {
  it('alcança cerca de 1,4 m', () => {
    sim.placeAt(-5, 4);
    sim.press('jump');
    let maxY = 0;
    for (let i = 0; i < 60; i++) {
      sim.step(1 / 60);
      maxY = Math.max(maxY, sim.feet.y);
    }
    expect(maxY).toBeCloseTo(1.4, 0);
    expect(maxY).toBeGreaterThan(1.25);
  });
});

/** Pula parada e devolve a altura máxima dos pés. `holdFor`: por quanto tempo segura o botão. */
function jumpHeight(holdFor: number): number {
  sim.placeAt(-5, 4);
  const ground = sim.feet.y;
  sim.press('jump');
  let maxY = 0;
  for (let i = 0; i < 60; i++) {
    sim.input.jumpHeld = i / 60 < holdFor;
    sim.step(1 / 60);
    maxY = Math.max(maxY, sim.feet.y - ground);
  }
  sim.input.jumpHeld = true;
  return maxY;
}

const horizontalSpeed = (): number => Math.hypot(sim.player.velocity.x, sim.player.velocity.z);

/** Segundos até a velocidade horizontal satisfazer `done`. */
function timeUntil(done: (speed: number) => boolean, limit = 2): number {
  for (let t = 0; t < limit; t += 1 / 60) {
    if (done(horizontalSpeed())) return t;
    sim.step(1 / 60);
  }
  return limit;
}

describe('resposta ao controle', () => {
  it('soltar o botão cedo dá um pulo mais baixo', () => {
    const full = jumpHeight(1);
    const tap = jumpHeight(0.05);
    expect(tap).toBeGreaterThan(0.3);
    expect(tap).toBeLessThan(full * 0.65);
  });

  it('a queda é mais rápida que a subida', () => {
    sim.placeAt(-5, 4);
    sim.press('jump');
    let rising = 0;
    let falling = 0;
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      if (sim.player.grounded) continue;
      if (sim.player.velocity.y > 0) rising++;
      else falling++;
    }
    expect(falling).toBeLessThan(rising);
  });

  it('arranca e para com peso, sem demorar', () => {
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    const start = timeUntil((v) => v >= cfg.jogSpeed * 0.98);
    expect(start).toBeGreaterThan(0.1);
    expect(start).toBeLessThan(0.3);
    sim.step(0.3);
    sim.move(0, 0);
    const stop = timeUntil((v) => v < 0.05);
    expect(stop).toBeGreaterThan(0.12);
    expect(stop).toBeLessThan(0.35);
  });

  it('as três marchas: andar, trote e corrida', () => {
    for (const [walk, sprint, speed] of [
      [true, false, cfg.walkSpeed],
      [false, false, cfg.jogSpeed],
      [false, true, cfg.runSpeed],
    ] as const) {
      sim.placeAt(-5, 4);
      sim.input.walk = walk;
      sim.input.sprint = sprint;
      sim.move(1, 0);
      sim.step(0.8);
      expect(horizontalSpeed()).toBeCloseTo(speed, 1);
    }
  });

  it('na diagonal acelera igual à reta e não passa da velocidade máxima', () => {
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    const straight = timeUntil((v) => v >= cfg.jogSpeed * 0.98);
    sim.placeAt(-5, 4);
    sim.move(Math.SQRT1_2, Math.SQRT1_2);
    const diagonal = timeUntil((v) => v >= cfg.jogSpeed * 0.98);
    expect(diagonal).toBeCloseTo(straight, 1);
    sim.step(0.5);
    expect(horizontalSpeed()).toBeLessThan(cfg.jogSpeed + 0.01);
  });

  it('inverter a direção correndo freia firme e nunca passa da velocidade máxima', () => {
    sim.placeAt(-5, 4);
    sim.input.sprint = true;
    sim.move(1, 0);
    sim.step(0.8);
    sim.move(-1, 0);
    let top = 0;
    let stoppedAt = -1;
    for (let i = 0; i < 60; i++) {
      sim.step(1 / 60);
      top = Math.max(top, horizontalSpeed());
      if (stoppedAt < 0 && sim.player.velocity.x <= 0) stoppedAt = i / 60;
    }
    expect(top).toBeLessThan(cfg.runSpeed + 0.01);
    expect(stoppedAt).toBeGreaterThan(0.08);
    expect(stoppedAt).toBeLessThan(0.25);
    expect(sim.player.velocity.x).toBeLessThan(-cfg.runSpeed * 0.9);
  });

  it('vira para a direção do input de forma suave, sem passar do ponto', () => {
    sim.placeAt(-5, 4);
    sim.move(0, -1); // vira para +Z (facing 0)
    sim.step(0.6);
    sim.move(1, 0); // +X: facing = 90°
    const turn = (from: number, to: number): number => Math.atan2(Math.sin(to - from), Math.cos(to - from));
    let prev = sim.player.facing;
    let maxStep = 0;
    for (let i = 0; i < 30; i++) {
      sim.step(1 / 60);
      const step = turn(prev, sim.player.facing);
      expect(step).toBeGreaterThanOrEqual(-1e-6); // nunca volta
      maxStep = Math.max(maxStep, step);
      prev = sim.player.facing;
    }
    expect(maxStep).toBeLessThanOrEqual(cfg.maxTurnSpeed / 60 + 1e-6);
    expect(Math.abs(turn(sim.player.facing, Math.PI / 2))).toBeLessThan(0.05);
  });

  it('no chão plano anda sem trancos', () => {
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    sim.step(0.5);
    let slowest = Infinity;
    sim.onStep = () => (slowest = Math.min(slowest, horizontalSpeed()));
    sim.step(2);
    sim.onStep = null;
    expect(slowest).toBeGreaterThan(cfg.jogSpeed * 0.95);
  });

  it('sobe a escada e a rampa de 20° sem travar', () => {
    sim.placeAt(-8, 0);
    sim.move(0, 1);
    sim.step(2.5);
    expect(sim.feet.y).toBeGreaterThan(1.9); // topo da escada: 2 m

    sim.placeAt(0, 0);
    sim.move(0, 1);
    sim.step(2.5);
    expect(sim.feet.y).toBeGreaterThan(1);
  });

  // As escadas das construções colidem como rampa (a do castelo tem 35°). A perda do Rapier ao
  // deslizar pela rampa não pode virar freio: antes ela caía para ~0,85 m/s e o animador andava.
  it.each([
    ['trotando', false, cfg.jogSpeed],
    ['correndo', true, cfg.runSpeed],
  ])('sobe a rampa de 40° %s sem perder o passo', (_, sprint, speed) => {
    sim.placeAt(4, 2);
    sim.input.sprint = sprint;
    sim.move(0, 1);
    let slowest = Infinity;
    let top = 0;
    sim.onStep = () => {
      const z = sim.feet.z;
      if (z < -6.6 && z > -10.2) slowest = Math.min(slowest, horizontalSpeed());
      top = Math.max(top, sim.feet.y);
    };
    sim.step(3.5);
    sim.onStep = null;
    expect(slowest).toBeGreaterThan(speed * 0.7);
    expect(top).toBeGreaterThan(3.5); // chegou ao patamar
  });

  it('desce a rampa de 40° correndo sem descolar do chão', () => {
    sim.placeAt(4, -11.6, 3.86);
    sim.input.sprint = true;
    sim.move(0, -1);
    let airborne = 0;
    sim.onStep = () => {
      const z = sim.feet.z;
      if (z > -10 && z < -6.6 && !sim.player.grounded) airborne++;
    };
    sim.step(1.5);
    sim.onStep = null;
    expect(sim.feet.z).toBeGreaterThan(-5);
    expect(airborne).toBe(0);
  });
});

describe('rolamento', () => {
  it('rola para a frente uns 4 m e levanta', () => {
    sim.placeAt(-5, 4);
    sim.move(0, -1);
    sim.step(0.3); // vira para +Z
    sim.move(0, 0);
    sim.step(0.4);
    const z0 = sim.feet.z;
    sim.press('roll');
    sim.step(0.1);
    expect(sim.player.state).toBe('roll');
    expect(sim.player.collider.halfHeight()).toBeLessThan(0.3); // cápsula baixa
    sim.step(cfg.rollTime);
    expect(sim.player.state).toBe('move');
    expect(sim.player.crouching).toBe(false);
    expect(sim.feet.z - z0).toBeGreaterThan(3.2);
    expect(sim.feet.z - z0).toBeLessThan(4.8);
  });

  it('rola na direção do direcional e não dá para emendar um rolamento no outro', () => {
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    sim.press('roll');
    sim.step(0.3);
    expect(sim.player.state).toBe('roll');
    expect(sim.player.velocity.x).toBeGreaterThan(cfg.rollSpeed * 0.9);
    sim.step(cfg.rollTime - 0.3 + 0.02);
    expect(sim.player.state).toBe('move');
    sim.press('roll');
    sim.step(0.05);
    expect(sim.player.state).toBe('move'); // ainda no intervalo
  });

  it('no ar não rola; apertado pouco antes de pousar, rola ao tocar o chão', () => {
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    sim.press('jump');
    sim.step(0.2);
    sim.press('roll');
    sim.step(0.1);
    expect(sim.player.state).toBe('move');
    sim.pressed.delete('roll');
    for (let i = 0; i < 60 && !sim.player.grounded; i++) {
      if (sim.player.velocity.y < -8) sim.press('roll');
      sim.step(1 / 60);
    }
    sim.step(0.05);
    expect(sim.player.state).toBe('roll');
    sim.step(1);
  });

  it('rola para dentro do túnel baixo e fica agachada lá dentro', () => {
    sim.placeAt(-18, 8.6);
    sim.move(0, -1);
    sim.press('roll');
    sim.step(cfg.rollTime + 0.1);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.z).toBeGreaterThan(10.5);
    expect(sim.player.crouching).toBe(true);
  });
});

describe('mortal no ar', () => {
  it('o segundo aperto no ar dá outro pulo com mortal; o terceiro não faz nada', () => {
    sim.placeAt(-5, 4);
    const ground = sim.feet.y;
    sim.press('jump');
    sim.step(0.3);
    expect(sim.player.flipProgress).toBe(0);
    sim.press('jump');
    sim.step(0.1);
    expect(sim.player.flipProgress).toBeGreaterThan(0);
    let maxY = 0;
    let presses = 0;
    for (let i = 0; i < 90 && !sim.player.grounded; i++) {
      if (i === 12) {
        sim.press('jump'); // terceiro aperto, ainda bem alto
        presses++;
      }
      sim.step(1 / 60);
      maxY = Math.max(maxY, sim.feet.y - ground);
    }
    expect(presses).toBe(1);
    expect(maxY).toBeGreaterThan(1.9);
    expect(maxY).toBeLessThan(2.7);
    sim.pressed.clear();
    sim.step(0.3);
    expect(sim.player.grounded).toBe(true);
    expect(sim.player.flipProgress).toBe(0);
  });

  it('o mortal volta a estar disponível depois de pousar', () => {
    for (let n = 0; n < 2; n++) {
      sim.placeAt(-5, 4);
      sim.press('jump');
      sim.step(0.3);
      sim.press('jump');
      sim.step(0.1);
      expect(sim.player.flipProgress).toBeGreaterThan(0);
      sim.step(1.2);
    }
  });

  it('apertado já quase no chão, vira o pulo normal ao pousar', () => {
    sim.placeAt(-5, 4);
    sim.press('jump');
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      if (sim.player.velocity.y < 0 && sim.feet.y < 0.3) break;
    }
    sim.press('jump');
    sim.step(0.1);
    expect(sim.player.flipProgress).toBe(0);
    expect(sim.player.velocity.y).toBeGreaterThan(5); // pulou do chão
    sim.step(1.2);
  });
});

describe('ataque', () => {
  it('um aperto dá um golpe e volta ao movimento', () => {
    sim.placeAt(-5, 4);
    sim.press('attack');
    sim.step(0.1);
    expect(sim.player.state).toBe('attack');
    expect(sim.player.attackIndex).toBe(0);
    sim.step(ATTACKS.slash1.time);
    expect(sim.player.state).toBe('move');
  });

  it('apertos seguidos emendam três golpes, e o combo acaba no terceiro', () => {
    sim.placeAt(-5, 4);
    const seen = new Set<number>();
    sim.onStep = () => {
      if (sim.player.state === 'attack') seen.add(sim.player.attackIndex);
    };
    for (let i = 0; i < 8; i++) {
      sim.press('attack');
      sim.step(0.2);
    }
    sim.onStep = null;
    sim.pressed.clear();
    expect([...seen].sort()).toEqual([0, 1, 2]);
    sim.step(0.6);
    expect(sim.player.state).toBe('move');
  });

  it('cada golpe dá um passo à frente', () => {
    sim.placeAt(-5, 4);
    sim.move(0, -1);
    sim.step(0.3); // vira para +Z
    sim.move(0, 0);
    sim.step(0.4);
    const z0 = sim.feet.z;
    sim.press('attack');
    sim.step(ATTACKS.slash1.time + 0.05);
    expect(sim.feet.z - z0).toBeGreaterThan(0.15);
    expect(sim.feet.z - z0).toBeLessThan(0.6);
  });

  it('o golpe empurra a caixa à frente, uma vez só', () => {
    sim.placeAt(6, 6.2); // caixas em z = 8
    sim.move(0, -1);
    sim.step(0.15);
    sim.move(0, 0);
    sim.step(0.4);
    const before = sim.player.attackHits;
    sim.press('attack');
    sim.step(ATTACKS.slash1.time + 0.05);
    expect(sim.player.attackHits).toBeGreaterThan(before);
    expect(sim.player.attackHits - before).toBeLessThanOrEqual(3); // no máximo as três caixas
  });

  it('o terceiro golpe é o finalizador: passo mais longo, e o combo acerta as caixas', async () => {
    const sim = await PlayerSim.create(); // caixas no lugar de partida
    sim.placeAt(6, 6.2); // caixas em z = 8
    sim.move(0, -1);
    sim.step(0.15);
    sim.move(0, 0);
    sim.step(0.4);
    const before = sim.player.attackHits;
    let finisher = false;
    sim.onStep = () => {
      if (sim.player.state === 'attack' && sim.player.attackId === 'slash3') finisher = true;
    };
    for (let i = 0; i < 3; i++) {
      sim.press('attack');
      sim.step(0.2);
    }
    sim.step(0.6);
    sim.onStep = null;
    expect(finisher).toBe(true);
    expect(sim.player.attackId).toBe('slash3');
    expect(ATTACKS.slash3.finisher).toBe(true);
    expect(ATTACKS.slash3.lunge).toBeGreaterThan(ATTACKS.slash1.lunge);
    expect(sim.player.attackHits).toBeGreaterThan(before);
  });

  it('depois do acerto, pular solta o golpe; no fim, o direcional também', () => {
    sim.placeAt(-5, 4);
    sim.press('attack');
    sim.step(ATTACKS.slash1.time * (ATTACKS.slash1.hits[0] + 0.15));
    sim.press('jump');
    sim.step(1 / 60);
    expect(sim.player.state).toBe('move');
    expect(sim.player.velocity.y).toBeGreaterThan(3);
    sim.step(1.2);
    // Antes do acerto, pular não solta
    sim.press('attack');
    sim.step(0.05);
    sim.press('jump');
    sim.step(1 / 60);
    expect(sim.player.state).toBe('attack');
    sim.pressed.clear();
    sim.step(0.6);
    // No fim da recuperação, o direcional leva embora (antes do golpe acabar)
    sim.press('attack');
    sim.step(ATTACKS.slash1.time * 0.82);
    sim.move(1, 0);
    sim.step(2 / 60);
    expect(sim.player.state).toBe('move');
    sim.move(0, 0);
    sim.step(0.5);
  });

  it('correndo, o golpe é o corte em avanço, que vai mais longe que o primeiro do combo', () => {
    const run = (sprint: boolean): [string, number] => {
      sim.placeAt(-20, -25);
      sim.move(1, 0);
      sim.input.sprint = sprint;
      sim.step(1);
      const x0 = sim.feet.x;
      sim.press('attack');
      sim.step(1 / 60);
      const id = sim.player.attackId;
      sim.move(0, 0);
      sim.input.sprint = false;
      sim.step(0.6);
      return [id, sim.feet.x - x0];
    };
    const [dashId, dashGo] = run(true);
    const [walkId, walkGo] = run(false);
    expect(dashId).toBe('dash');
    expect(walkId).toBe('slash1');
    expect(dashGo).toBeGreaterThan(walkGo + 0.8);
  });

  it('1, 2, pausa e atacar: o giro, que empurra as caixas para os dois lados', async () => {
    const sim = await PlayerSim.create();
    sim.placeAt(7.2, 9.1); // caixas em x = 6, 7,2 e 8,4, z = 8; ela de costas para elas
    sim.player.face(0);
    sim.step(0.2);
    const crates = () => {
      const out: { x: number; z: number }[] = [];
      sim.physics.world.forEachRigidBody((b) => {
        if (b.isDynamic()) out.push({ ...b.translation() });
      });
      return out.sort((a, b) => a.x - b.x);
    };
    const before = crates();
    sim.press('attack');
    sim.step(0.2);
    sim.press('attack');
    sim.step(0.5);
    expect(sim.player.state).toBe('move');
    expect(sim.player.attackId).toBe('slash2');
    sim.press('attack');
    sim.step(1 / 60);
    expect(sim.player.attackId).toBe('spin');
    sim.step(1);
    const after = crates();
    expect(after[0].x).toBeLessThan(before[0].x - 0.2);
    expect(after[2].x).toBeGreaterThan(before[2].x + 0.2);
    // Sem pausa (esperou demais), recomeça do 1
    sim.step(1);
    sim.press('attack');
    sim.step(1 / 60);
    expect(sim.player.attackId).toBe('slash1');
  });

  it('atacar rolando dá o corte subindo no fim do rolamento, e ele emenda no 2', () => {
    sim.placeAt(-5, 4);
    sim.press('roll');
    sim.step(0.1);
    sim.press('attack');
    sim.step(cfg.rollTime * 0.5);
    expect(sim.player.state).toBe('roll');
    sim.step(cfg.rollTime * 0.3);
    expect(sim.player.state).toBe('attack');
    expect(sim.player.attackId).toBe('rising');
    sim.press('attack');
    sim.step(0.4);
    expect(sim.player.attackId).toBe('slash2');
    sim.step(1);
  });

  it('agachada, o golpe é a rasteira, e ela continua agachada', () => {
    sim.placeAt(-5, 4);
    sim.press('crouch');
    sim.step(0.4);
    expect(sim.player.crouching).toBe(true);
    sim.press('attack');
    sim.step(1 / 60);
    expect(sim.player.attackId).toBe('sweep');
    expect(sim.player.crouching).toBe(true);
    sim.step(0.6);
    expect(sim.player.state).toBe('move');
    expect(sim.player.crouching).toBe(true);
    sim.press('crouch');
    sim.step(0.4);
  });

  it('no ar: dois cortes por pulo, a queda segurada durante eles, e pousar termina o golpe', () => {
    sim.placeAt(-5, 4);
    sim.press('jump');
    sim.step(0.35);
    expect(sim.player.grounded).toBe(false);
    sim.press('attack');
    sim.step(1 / 60);
    expect(sim.player.attackId).toBe('air1');
    // Durante o corte ela quase não cai
    const y0 = sim.feet.y;
    sim.step(0.15);
    expect(y0 - sim.feet.y).toBeLessThan(0.15);
    sim.press('attack');
    sim.step(0.3);
    expect(sim.player.attackId).toBe('air2');
    // Um terceiro no mesmo pulo não sai
    const count = sim.player.attackCount;
    sim.step(0.15);
    expect(sim.player.grounded).toBe(false);
    sim.press('attack');
    sim.step(0.05);
    expect(sim.player.attackCount).toBe(count);
    sim.pressed.clear();
    sim.step(1.5);
    expect(sim.player.grounded).toBe(true);
    expect(sim.player.state).toBe('move');
    // No chão de novo, o pulo seguinte rearma
    sim.press('jump');
    sim.step(0.35);
    sim.press('attack');
    sim.step(1 / 60);
    expect(sim.player.attackId).toBe('air1');
    sim.step(1.5);
  });

  it('agachar no ar: o mergulho desce rápido e, no chão, empurra as caixas em volta', async () => {
    const sim = await PlayerSim.create();
    sim.placeAt(7.2, 9.4); // caixas em x = 6, 7,2 e 8,4, z = 8
    sim.player.face(0);
    sim.step(0.2);
    const crates = () => {
      const out: { x: number; z: number }[] = [];
      sim.physics.world.forEachRigidBody((b) => {
        if (b.isDynamic()) out.push({ ...b.translation() });
      });
      return out.sort((a, b) => a.x - b.x);
    };
    const before = crates();
    sim.press('jump');
    sim.step(0.4);
    sim.press('crouch');
    let fastest = 0;
    sim.onStep = () => (fastest = Math.min(fastest, sim.player.velocity.y));
    sim.step(1 / 60);
    expect(sim.player.attackId).toBe('plunge');
    sim.step(0.6);
    sim.onStep = null;
    expect(fastest).toBeLessThan(-10);
    expect(sim.player.grounded).toBe(true);
    expect(sim.player.crouching).toBe(false);
    sim.step(0.6);
    expect(sim.player.state).toBe('move');
    const after = crates();
    // A do meio vai para trás dela (para longe), as dos lados para os lados
    expect(after[1].z).toBeLessThan(before[1].z - 0.2);
    expect(after[0].x).toBeLessThan(before[0].x - 0.1);
    expect(after[2].x).toBeGreaterThan(before[2].x + 0.1);
  });

  it('golpe no vazio não acerta nada; rolar cancela o golpe', () => {
    sim.placeAt(-5, 4);
    const before = sim.player.attackHits;
    sim.press('attack');
    sim.step(0.1);
    sim.press('roll');
    sim.step(0.05);
    expect(sim.player.state).toBe('roll');
    sim.step(1);
    expect(sim.player.attackHits).toBe(before);
  });
});

describe('bordas', () => {
  it.each([
    [2.4, -4.5],
    [3.0, 0],
  ])('pendura e sobe no muro de %s m', (height, z) => {
    jumpAtWall(-15.5, z);
    expect(sim.player.state).toBe('hang');

    sim.press('jump');
    sim.step(0.8);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeCloseTo(height, 1);
  });

  it('não alcança o muro de 3,6 m', () => {
    jumpAtWall(-15.5, 4.5);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('anda de lado pendurada e solta com C', () => {
    jumpAtWall(-22, 0);
    expect(sim.player.state).toBe('hang');
    const z0 = sim.feet.z;

    sim.move(0, 1);
    sim.step(1);
    expect(sim.player.state).toBe('hang');
    expect(sim.feet.z).toBeLessThan(z0 - 0.8);

    sim.move(0, 0);
    sim.press('crouch');
    sim.step(1);
    expect(sim.player.state).toBe('move');
    expect(sim.player.grounded).toBe(true);
    expect(sim.feet.y).toBeLessThan(0.1);
  });
});

describe('agachar', () => {
  it('em pé é barrada pelo túnel baixo; agachada atravessa', () => {
    sim.placeAt(-18, 7);
    sim.move(0, -1);
    sim.step(2);
    expect(sim.feet.z).toBeLessThan(9.8);

    sim.press('crouch');
    sim.step(3.5);
    expect(sim.player.crouching).toBe(true);
    expect(sim.player.state).toBe('move'); // não se pendura no teto do túnel
    expect(sim.feet.z).toBeGreaterThan(16.2);
  });

  it('não levanta sem espaço acima e levanta fora do túnel', () => {
    sim.placeAt(-18, 13);
    sim.press('crouch');
    sim.step(0.2);
    expect(sim.player.crouching).toBe(true);

    sim.press('crouch');
    sim.step(0.2);
    expect(sim.player.crouching).toBe(true);

    sim.move(0, -1);
    sim.step(3);
    sim.move(0, 0);
    sim.press('crouch');
    sim.step(0.2);
    expect(sim.player.crouching).toBe(false);
  });
});

describe('leituras para a animação (não mudam o movimento)', () => {
  it('o rumo do comando: null sem comando', () => {
    sim.placeAt(-5, 4);
    sim.step(0.2);
    expect(sim.player.heading).toBeNull();
    sim.move(1, 0);
    sim.step(0.1);
    expect(sim.player.heading).not.toBeNull();
    sim.move(0, 0);
    sim.step(0.1);
  });

  it('a rampa sob os pés: positiva subindo a de 20°, zero no plano', () => {
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    sim.step(0.6);
    expect(Math.abs(sim.player.groundSlope)).toBeLessThan(0.05);
    sim.placeAt(0, -5.5); // o pé da rampa fica em z = -6
    sim.move(0, 1);
    sim.step(0.9);
    expect(sim.player.groundSlope).toBeGreaterThan(0.25);
    expect(sim.player.groundSlope).toBeLessThan(0.5);
    sim.move(0, 0);
    sim.step(0.5);
  });

  it('a parede: empurrando contra o muro, a normal aponta para ela; chegar trotando conta um tranco', () => {
    sim.placeAt(-14, -9); // muro de 1,6 m, face em x = -17
    const bumps = sim.player.wallBumps;
    sim.move(-1, 0);
    sim.step(1.5);
    expect(sim.player.wallPush).not.toBeNull();
    expect(sim.player.wallPush!.x).toBeGreaterThan(0.9);
    expect(sim.player.wallBumps).toBe(bumps + 1);
    sim.move(0, 0);
    sim.step(0.2);
    expect(sim.player.wallPush).toBeNull();
  });

  it('a água acima dos pés', () => {
    sim.placeAt(-5, 4);
    sim.player.waterDepthAt = () => 0.6;
    sim.step(0.1);
    expect(sim.player.waterDepth).toBeCloseTo(0.6);
    sim.player.waterDepthAt = null;
    sim.step(0.1);
    expect(sim.player.waterDepth).toBe(0);
  });
});
