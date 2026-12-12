import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { poseBiped, restBipedPose } from '../src/characters/biped-pose';
import { referenceFigure, type Figure } from '../src/characters/figure';
import { PHYSICS_STEP, enemyAttackConfig as cfg, playerConfig } from '../src/data/config';
import { nagiAt, type EnemyStrike, type NagiStealth } from '../src/enemies/enemy-ai';
import { EnemyAttacks, segmentDistanceSq, type AttackBody, type AttackId } from '../src/enemies/enemy-attacks';
import { ENEMY_KINDS, type EnemyKindId } from '../src/enemies/enemy-kinds';
import { TACTICS } from '../src/enemies/enemy-tactics';
import { Health } from '../src/player/health';
import { JET_FLIGHT } from '../src/render/water-jet';
import { PlayerSim } from './support/player-sim';

const DT = PHYSICS_STEP;
const KIND_OF: Record<AttackId, EnemyKindId> = {
  thrust: 'kurozumi-soldier',
  sweep: 'kurozumi-soldier',
  lunge: 'kawauso',
  ladle: 'funayurei',
  tail: 'nure-onna',
  strike: 'nure-onna',
};
const ALL: AttackId[] = ['thrust', 'sweep', 'lunge', 'ladle', 'tail', 'strike'];

/** Quem ataca, na origem, virado para +z. */
function bodyOf(id: EnemyKindId, over: Partial<AttackBody> = {}): AttackBody {
  return { kind: ENEMY_KINDS[id], position: new THREE.Vector3(), facing: 0, radius: 0.36, ...over };
}

/** A Nagi parada (ou mexida por `at`, a cada instante) em pé no chão. */
type NagiAt = (t: number) => NagiStealth | null;
const still = (x: number, z: number, over: Partial<NagiStealth> = {}): NagiAt => () => nagiAt({ x, y: 0, z }, over);

/** Roda o ataque `id` do começo ao fim (e a água no ar até cair). Devolve os golpes e o caminho do corpo. */
function play(id: AttackId, nagi: NagiAt, opts: { random?: () => number; body?: AttackBody; figure?: Figure } = {}) {
  const kind = KIND_OF[id];
  const body = opts.body ?? bodyOf(kind);
  const attacks = new EnemyAttacks(ENEMY_KINDS[kind], opts.random ?? (() => 0.99));
  expect(attacks.start(id, body)).toBe(true);
  const strikes: EnemyStrike[] = [];
  const path: THREE.Vector3[] = [body.position.clone()];
  const telegraph: number[] = [];
  const phases: (string | null)[] = [];
  let t = 0;
  while ((attacks.busy || attacks.airborne > 0) && t < 10) {
    strikes.push(...attacks.fixedUpdate(DT, body, nagi(t)));
    t += DT;
    path.push(body.position.clone());
    telegraph.push(attacks.telegraph);
    phases.push(attacks.phase);
    if (opts.figure) {
      poseBase(opts.figure, kind, t);
      attacks.pose(opts.figure);
    }
  }
  return { strikes, path, telegraph, phases, attacks, body, time: t, events: attacks.takeEvents(), shots: attacks.takeShots() };
}

/** A pose de base de cada quadro (como o Enemy.update): refaz os ossos que o jogo gira. */
function poseBase(figure: Figure, id: EnemyKindId, time: number): void {
  const p = restBipedPose();
  p.time = time;
  poseBiped(figure, ENEMY_KINDS[id].style, p);
  for (let i = 3; i <= 8; i++) figure.bones[`tail_${i}`]?.quaternion.identity();
}

/** Uma Nagi pulando: os pés `height` acima do chão durante todo o ataque. */
const jumping = (x: number, z: number, height = 0.7): NagiAt => () => nagiAt({ x, y: height, z }, { grounded: false });

describe('ataques dos inimigos: acerto', () => {
  it('cada tipo só começa os próprios ataques, e um de cada vez', () => {
    const soldier = new EnemyAttacks(ENEMY_KINDS['kurozumi-soldier']);
    const body = bodyOf('kurozumi-soldier');
    expect(soldier.start('lunge', body)).toBe(false);
    expect(soldier.start('nada', body)).toBe(false);
    expect(soldier.start('thrust', body)).toBe(true);
    expect(soldier.busy).toBe(true);
    expect(soldier.phase).toBe('windup');
    expect(soldier.start('sweep', body)).toBe(false);
    soldier.cancel();
    expect(soldier.busy).toBe(false);
    expect(soldier.telegraph).toBe(0);
    // Os ataques das táticas são os que existem para o tipo
    for (const [kind, tactics] of Object.entries(TACTICS)) {
      for (const id of tactics.attacks) expect(KIND_OF[id as AttackId], `${kind} ${id}`).toBe(kind);
    }
  });

  it('o aviso sobe de 0 a 1 no preparo e some no golpe', () => {
    const run = play('thrust', still(0, 2.5));
    const windup = run.phases.findIndex((p) => p !== 'windup');
    expect(run.telegraph[0]).toBeLessThan(0.1);
    expect(run.telegraph[windup - 1]).toBeGreaterThan(0.95);
    for (let i = 1; i < windup; i++) expect(run.telegraph[i]).toBeGreaterThanOrEqual(run.telegraph[i - 1]);
    expect(run.telegraph[run.telegraph.length - 1]).toBe(0);
    expect(run.events.map((e) => e.kind)).toEqual(['windup', 'swing', 'hit']);
  });

  it('estocada: pega quem está no alcance, de frente, e empurra para longe dele', () => {
    const run = play('thrust', still(0, 2.5));
    expect(run.strikes).toHaveLength(1);
    const s = run.strikes[0];
    expect(s.damage).toBe(2);
    expect(s.attack).toBe('thrust');
    expect(s.dirZ).toBeGreaterThan(0.95);
    expect(Math.hypot(s.dirX, s.dirZ)).toBeCloseTo(1, 5);
    expect(s.knock).toBeGreaterThan(0);
    // Longe demais, de costas ou de lado: não pega
    expect(play('thrust', still(0, cfg.thrust.lunge + cfg.thrust.reach + 0.7)).strikes).toHaveLength(0);
    expect(play('thrust', still(0, -2)).strikes).toHaveLength(0);
  });

  it('estocada: o avanço não passa do lunge, anda pouco por passo e para antes de encostar nela', () => {
    const run = play('thrust', still(0, 6));
    const moved = run.path[run.path.length - 1].distanceTo(run.path[0]);
    expect(moved).toBeLessThanOrEqual(cfg.thrust.lunge + 1e-6);
    expect(moved).toBeGreaterThan(cfg.thrust.lunge * 0.8);
    for (let i = 1; i < run.path.length; i++) expect(run.path[i].distanceTo(run.path[i - 1])).toBeLessThanOrEqual(cfg.maxStep + 1e-6);
    // Ela logo à frente: ele para antes de passar por cima
    const close = play('thrust', still(0, 1.3));
    const gap = 0.36 + 0.3;
    for (const p of close.path) expect(Math.hypot(p.x, p.z - 1.3)).toBeGreaterThanOrEqual(Math.min(1.3, gap));
    expect(close.strikes).toHaveLength(1);
    // Uma parede no caminho: não anda
    const walled = play('thrust', still(0, 6), { body: bodyOf('kurozumi-soldier', { clear: () => false }) });
    expect(walled.path[walled.path.length - 1].length()).toBe(0);
  });

  it('no preparo ele vira para ela (devagar, o soldado); depois o golpe vai reto e sair de lado escapa', () => {
    // Ela a 45° para a esquerda dele: o preparo do soldado gira no máximo turn × preparo
    const side = play('thrust', still(Math.sin(Math.PI / 4) * 2.5, Math.cos(Math.PI / 4) * 2.5));
    expect(side.body.facing).toBeGreaterThan(0.5);
    expect(side.body.facing).toBeLessThanOrEqual(cfg.turn['kurozumi-soldier'] * cfg.thrust.windup + 1e-6);
    // De frente no preparo; no golpe, já 1,5 m para o lado
    const dodge = play('thrust', (t) => nagiAt({ x: t < cfg.thrust.windup ? 0 : 1.6, y: 0, z: 2.4 }));
    expect(dodge.strikes).toHaveLength(0);
  });

  it('varredura baixa: pega quem está em pé perto e erra quem pula ou está atrás', () => {
    const run = play('sweep', still(0.5, 1.5));
    expect(run.strikes).toHaveLength(1);
    expect(run.strikes[0].damage).toBe(1);
    expect(run.strikes[0].lift).toBeGreaterThan(0);
    // Dos dois lados do arco (direita e esquerda dele)
    expect(play('sweep', still(-1.4, 0.8)).strikes).toHaveLength(1);
    expect(play('sweep', still(1.4, 0.8)).strikes).toHaveLength(1);
    expect(play('sweep', jumping(0.5, 1.5)).strikes).toHaveLength(0);
    expect(play('sweep', still(0, -1.5)).strikes).toHaveLength(0);
    expect(play('sweep', still(0, 3.2)).strikes).toHaveLength(0);
  });

  it('investida do kawauso: avança e corta, salta para trás; às vezes corta duas vezes, mas pega uma só', () => {
    const run = play('lunge', still(0, 3));
    expect(run.strikes).toHaveLength(1);
    expect(run.strikes[0].damage).toBe(1);
    // Avançou e depois voltou um tanto
    const farthest = Math.max(...run.path.map((p) => p.z));
    expect(farthest).toBeGreaterThan(1);
    expect(run.path[run.path.length - 1].z).toBeLessThan(farthest - cfg.lunge.hop * 0.7);
    // Com a segunda facada: dois golpes soltos, um acerto
    const twice = play('lunge', still(0, 3), { random: () => 0 });
    expect(twice.events.filter((e) => e.kind === 'swing')).toHaveLength(2);
    expect(twice.strikes).toHaveLength(1);
    expect(play('lunge', still(0, 6)).strikes).toHaveLength(0);
    expect(play('lunge', still(0, -2)).strikes).toHaveLength(0);
  });

  it('concha do funayūrei: a água cai onde ela vai estar e pega quem segue no mesmo rumo', () => {
    expect(cfg.ladle.flight).toBe(JET_FLIGHT);
    // Parada a 7 m: cai nela
    const run = play('ladle', still(0, 7));
    expect(run.shots).toHaveLength(1);
    expect(run.shots[0].flight).toBe(JET_FLIGHT);
    expect(Math.hypot(run.shots[0].to.x, run.shots[0].to.z - 7)).toBeLessThan(0.1);
    expect(run.shots[0].from.y).toBeGreaterThan(1);
    expect(run.strikes).toHaveLength(1);
    expect(run.strikes[0].damage).toBe(1);
    expect(run.strikes[0].dirZ).toBeGreaterThan(0.9);
    // Correndo de lado a 3 m/s: a água cai à frente dela, e ela, seguindo, leva
    const vx = 3;
    const runner = (t: number) => nagiAt({ x: vx * t - 3, y: 0, z: 6 }, { vx, speed: vx });
    const lead = play('ladle', runner);
    const thrownAt = cfg.ladle.windup;
    const expected = vx * (thrownAt + cfg.ladle.flight) - 3;
    expect(Math.abs(lead.shots[0].to.x - expected)).toBeLessThan(0.15);
    expect(lead.strikes).toHaveLength(1);
    // Mudou de rumo depois do arremesso: a água cai no vazio
    const turned = play('ladle', (t) => (t < thrownAt + DT ? runner(t) : nagiAt({ x: vx * thrownAt - 3 - 2 * (t - thrownAt), y: 0, z: 6 }, { vx: -2 })));
    expect(turned.strikes).toHaveLength(0);
    expect(turned.events.some((e) => e.kind === 'splash')).toBe(true);
    // Longe demais: a água não passa do alcance
    const far = play('ladle', still(0, 14));
    expect(far.shots[0].to.z).toBeLessThanOrEqual(cfg.ladle.reachMax + 1e-6);
    expect(far.strikes).toHaveLength(0);
  });

  it('chicote da cauda: baixo e largo, pega em pé até o alcance e erra quem pula', () => {
    const run = play('tail', still(0.5, 3));
    expect(run.strikes).toHaveLength(1);
    expect(run.strikes[0].damage).toBe(2);
    expect(play('tail', still(-2, 1)).strikes).toHaveLength(1);
    expect(play('tail', jumping(0.5, 3)).strikes).toHaveLength(0);
    expect(play('tail', still(0, cfg.tail.reach + 0.6)).strikes).toHaveLength(0);
    // Ela sente quem vem por trás e vira no preparo; mas quem passa para trás dela no golpe escapa
    expect(play('tail', (t) => nagiAt({ x: 0, y: 0, z: t < cfg.tail.windup ? 2 : -2 })).strikes).toHaveLength(0);
  });

  it('bote: o tronco avança 2 m; depois, uma recuperação longa para bater nela', () => {
    const run = play('strike', still(0, 1.9));
    expect(run.strikes).toHaveLength(1);
    expect(run.strikes[0].damage).toBe(2);
    expect(play('strike', still(0, 3.2)).strikes).toHaveLength(0);
    expect(play('strike', still(0, -1.5)).strikes).toHaveLength(0);
    const recover = run.phases.filter((p) => p === 'recover').length * DT;
    expect(recover).toBeGreaterThanOrEqual(1);
    // A nure-onna não sai do lugar
    expect(run.path[run.path.length - 1].length()).toBe(0);
  });

  it('rolando, nenhum ataque pega', () => {
    const spot: Record<AttackId, [number, number]> = { thrust: [0, 2.5], sweep: [0.5, 1.5], lunge: [0, 3], ladle: [0, 7], tail: [0.5, 3], strike: [0, 1.9] };
    for (const id of ALL) expect(play(id, still(spot[id][0], spot[id][1], { dodging: true })).strikes, id).toHaveLength(0);
  });

  it('um golpe só por ataque, mesmo com ela parada no caminho o tempo todo', () => {
    const spot: Record<AttackId, [number, number]> = { thrust: [0, 1.2], sweep: [0, 1], lunge: [0, 1.5], ladle: [0, 4], tail: [0, 1], strike: [0, 1] };
    for (const id of ALL) expect(play(id, still(spot[id][0], spot[id][1]), { random: () => 0 }).strikes, id).toHaveLength(1);
  });

  it('a escolha do ataque segue a distância', () => {
    const soldier = new EnemyAttacks(ENEMY_KINDS['kurozumi-soldier'], () => 0.99);
    const body = bodyOf('kurozumi-soldier');
    expect(soldier.choose(body, nagiAt({ x: 0, y: 0, z: 3 }))).toBe('thrust');
    expect(soldier.choose(body, nagiAt({ x: 0, y: 0, z: 6 }))).toBeNull();
    expect(['thrust', 'sweep']).toContain(soldier.choose(body, nagiAt({ x: 0, y: 0, z: 1.5 })));
    const nure = new EnemyAttacks(ENEMY_KINDS['nure-onna'], () => 0.5);
    expect(nure.choose(bodyOf('nure-onna'), nagiAt({ x: 0, y: 0, z: 3 }))).toBe('tail');
    expect(nure.choose(bodyOf('nure-onna'), nagiAt({ x: 0, y: 0, z: 0.3 }))).toBeNull();
    const funa = new EnemyAttacks(ENEMY_KINDS.funayurei);
    expect(funa.choose(bodyOf('funayurei'), nagiAt({ x: 0, y: 0, z: 8 }))).toBe('ladle');
    // Cada ataque que o cérebro pede alcança a distância de luta do tipo
    for (const [kind, t] of Object.entries(TACTICS)) {
      const reach = Math.max(...t.attacks.map((id) => EnemyAttacks.range(id as AttackId)[1]));
      expect(reach, kind).toBeGreaterThanOrEqual(t.fightRange[1]);
    }
  });

  it('distância entre segmentos', () => {
    expect(segmentDistanceSq(0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0)).toBeCloseTo(1, 6);
    expect(segmentDistanceSq(0, 0, 0, 1, 0, 0, 2, 0, 0, 3, 0, 0)).toBeCloseTo(1, 6);
    expect(segmentDistanceSq(-1, 0, 0, 1, 0, 0, 0, -1, 1, 0, 1, 1)).toBeCloseTo(1, 6);
    expect(segmentDistanceSq(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)).toBe(0);
  });
});

describe('ataques dos inimigos: poses', () => {
  const finite = (figure: Figure): void => {
    for (const [name, bone] of Object.entries(figure.bones)) {
      const qq = bone.quaternion;
      expect([qq.x, qq.y, qq.z, qq.w].every(Number.isFinite), name).toBe(true);
      expect(qq.length(), name).toBeCloseTo(1, 4);
      expect([bone.position.x, bone.position.y, bone.position.z].every(Number.isFinite), name).toBe(true);
    }
  };

  it.each(ALL)('%s: sem NaN em nenhum quadro, e os ossos só do ataque voltam ao descanso no fim', (id) => {
    const kind = KIND_OF[id];
    const figure = referenceFigure(ENEMY_KINDS[kind].skeleton);
    const attacks = new EnemyAttacks(ENEMY_KINDS[kind], () => 0);
    const body = bodyOf(kind);
    attacks.start(id, body);
    for (let t = 0; attacks.busy && t < 5; t += DT) {
      attacks.fixedUpdate(DT, body, nagiAt({ x: 0, y: 0, z: 30 }));
      poseBase(figure, kind, t);
      attacks.pose(figure);
      finite(figure);
    }
    poseBase(figure, kind, 0);
    attacks.pose(figure);
    if (figure.bones.weapon) expect(figure.bones.weapon.quaternion.angleTo(new THREE.Quaternion())).toBeCloseTo(0, 5);
    if (figure.bones.tail_2) expect(figure.bones.tail_2.quaternion.angleTo(new THREE.Quaternion())).toBeCloseTo(0, 5);
    if (figure.bones.tail_1) expect(figure.bones.tail_1.position.distanceTo(figure.rest.tail_1)).toBeCloseTo(0, 5);
  });

  /** A pose no instante `at` (s) do ataque. */
  function poseAt(id: AttackId, at: number): Figure {
    const kind = KIND_OF[id];
    const figure = referenceFigure(ENEMY_KINDS[kind].skeleton);
    const attacks = new EnemyAttacks(ENEMY_KINDS[kind], () => 0.99);
    const body = bodyOf(kind);
    attacks.start(id, body);
    for (let t = 0; t < at - 1e-9; t += DT) attacks.fixedUpdate(DT, body, nagiAt({ x: 0, y: 0, z: 30 }));
    poseBase(figure, kind, at);
    attacks.pose(figure);
    figure.object.updateMatrixWorld(true);
    return figure;
  }

  const spearDir = (figure: Figure): THREE.Vector3 => new THREE.Vector3(0, 1, 0).applyQuaternion(figure.bones.weapon.getWorldQuaternion(new THREE.Quaternion()));

  it('estocada: a lança aponta para a frente, e a ponta vai longe do corpo', () => {
    const figure = poseAt('thrust', cfg.thrust.windup + cfg.thrust.strike);
    const d = spearDir(figure);
    expect(d.z).toBeGreaterThan(0.9);
    expect(Math.abs(d.y)).toBeLessThan(0.35);
    const grip = figure.bones.weapon.getWorldPosition(new THREE.Vector3());
    expect(grip.z).toBeGreaterThan(0.2);
  });

  it('varredura: a lança desce rente ao chão, da direita para a esquerda dele', () => {
    const start = spearDir(poseAt('sweep', cfg.sweep.windup));
    const end = spearDir(poseAt('sweep', cfg.sweep.windup + cfg.sweep.strike));
    expect(start.y).toBeLessThan(-0.3);
    expect(start.x).toBeLessThan(-0.5); // a direita dele é −x
    expect(end.x).toBeGreaterThan(0.5);
  });

  it('chicote: no meio do golpe a ponta da cauda passa na frente dela', () => {
    const figure = poseAt('tail', cfg.tail.windup + cfg.tail.strike * 0.5);
    const tip = figure.bones.tail_8.getWorldPosition(new THREE.Vector3());
    expect(tip.z).toBeGreaterThan(1.5);
  });

  it('bote: a cabeça vai para a frente', () => {
    const figure = poseAt('strike', cfg.strike.windup + cfg.strike.strike);
    const head = figure.bones.head.getWorldPosition(new THREE.Vector3());
    expect(head.z).toBeGreaterThan(1.2);
  });
});

describe('ataques dos inimigos com física (PlayerSim)', () => {
  it('a estocada de um soldado tira vida da Nagi parada e a empurra para longe', async () => {
    const sim = await PlayerSim.create();
    sim.placeAt(0, 6);
    const start = sim.feet.clone();
    const health = new Health();
    const before = health.current;
    const body = bodyOf('kurozumi-soldier', { position: new THREE.Vector3(start.x, start.y, start.z - 2.3) });
    const attacks = new EnemyAttacks(ENEMY_KINDS['kurozumi-soldier']);
    attacks.start('thrust', body);
    let got = 0;
    sim.onStep = () => {
      health.update(DT);
      const f = sim.feet;
      const p = sim.player;
      const nagi = nagiAt(f, {
        radius: playerConfig.radius,
        height: 2 * (p.collider.halfHeight() + playerConfig.radius),
        dodging: p.dodging,
        grounded: p.grounded,
        vx: p.velocity.x,
        vz: p.velocity.z,
      });
      for (const s of attacks.fixedUpdate(DT, body, nagi)) {
        got++;
        if (health.damage(s.damage, 'enemy')) p.knock(s.dirX, s.dirZ, s.knock, s.lift);
      }
    };
    sim.step(2);
    expect(got).toBe(1);
    expect(health.current).toBe(before - cfg.thrust.damage);
    // Empurrada para longe dele (+z)
    expect(sim.feet.z - start.z).toBeGreaterThan(0.5);
  });
});
