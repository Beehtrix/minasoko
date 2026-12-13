import * as THREE from 'three';
import { beforeAll, beforeEach, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import { witnessConfig } from '../src/data/config';
import type { NoiseEvent } from '../src/enemies/enemy-ai';
import { VillageDirector, type VillageCue, type VillageSense } from '../src/villagers/village-director';
import { VILLAGER_GESTURE_TIME } from '../src/villagers/villager-gestures';
import { Villagers, type Villager, type VillagerAct } from '../src/villagers';
import { Witnesses, type WitnessInput, type WitnessPoint, type WitnessViewer } from '../src/villagers/witnesses';
import { MINASOKO } from '../src/world/maps/minasoko';
import { buildWorldGround, groundObstacles, waterDepth } from '../src/world/world-level';
import type { VillagerWorld } from '../src/villagers/villager-plan';

/**
 * Os aldeões como testemunhas (villagers/witnesses.ts, VillageDirector.witness): quem vê a luta, um
 * caído ou a fumaça grita uma vez (um ruído para os guardas) e foge para longe da Nagi; fica escondido
 * e volta ao trabalho. Sem física de personagem: a Nagi e os golpes são pontos que o teste põe.
 */
let world: VillagerWorld;
let villagers: Villagers;
let director: VillageDirector;
const STEP = 1 / 30;
const far = new THREE.Vector3(500, 0, 500);
const sense: VillageSense = { nagi: { feet: far.clone(), speed: 0, state: 'move' }, mogu: null, lanterns: [] };
let shouts: NoiseEvent[] = [];
let cues: VillageCue[] = [];
let time = 0;

/** O que os aldeões veem a cada passo (os golpes só no passo em que acontecem). */
interface Scene {
  strikes?: WitnessPoint[];
  fallen?: WitnessPoint[];
  smoke?: WitnessPoint[];
  sight?: boolean;
}

function input(scene: Scene): WitnessInput {
  return {
    nagi: sense.nagi.feet,
    strikes: scene.strikes ?? [],
    fallen: scene.fallen ?? [],
    smoke: scene.smoke ?? [],
    lineOfSight: () => scene.sight ?? true,
  };
}

/** `seconds` de jogo: a cada passo, as testemunhas olham, a vila reage e os aldeões andam. */
function run(seconds: number, scene: Scene = {}, each?: () => void): void {
  for (let t = 0; t < seconds; t += STEP) {
    each?.();
    director.witness(input(scene));
    shouts.push(...director.takeShouts());
    cues.push(...director.update(STEP, sense));
    villagers.update(STEP, (time += STEP), sense.nagi.feet);
  }
}

/** Um golpe num passo só, depois `seconds` sem nada. */
function strike(at: WitnessPoint, seconds: number, sight = true): void {
  run(STEP, { strikes: [at], sight });
  run(seconds);
}

const of = (act: VillagerAct): Villager => villagers.villagers.find((v) => v.job === act)!;
/** Um ponto a `d` m do aldeão, `turn` rad para o lado da frente dele (π = nas costas). */
const around = (v: Villager, d: number, turn = 0, y = 1): THREE.Vector3 =>
  new THREE.Vector3(v.position.x + Math.sin(v.facing + turn) * d, v.position.y + y, v.position.z + Math.cos(v.facing + turn) * d);
const flat = (a: { x: number; z: number }, b: { x: number; z: number }): number => Math.hypot(a.x - b.x, a.z - b.z);

beforeAll(async () => {
  const physics = await Physics.create();
  const ground = buildWorldGround(physics, MINASOKO);
  world = {
    terrain: ground.terrain,
    waterDepth: (x, y, z) => waterDepth(MINASOKO.waters, ground.waterMasks, ground.terrain, x, y, z),
    sites: MINASOKO.sites,
    ...groundObstacles(ground),
    posts: MINASOKO.villagers ?? [],
  };
});

beforeEach(() => {
  // Aldeões novos a cada teste: uma fuga não passa de um teste para o outro
  villagers = new Villagers({}, world);
  director = new VillageDirector(villagers);
  sense.nagi = { feet: far.clone(), speed: 0, state: 'move' };
  time = 0;
  run(VILLAGER_GESTURE_TIME.chat + 1);
  shouts = [];
  cues = [];
});

describe('testemunha de um golpe', () => {
  it('de frente e no alcance: grita uma vez (um ruído forte no lugar dele) e foge para longe dela', () => {
    const v = of('hoe');
    const home = v.position.clone();
    const hit = around(v, 8);
    sense.nagi.feet.copy(hit).setY(v.position.y);
    const before = flat(v.position, sense.nagi.feet);
    strike(hit, 0.1);
    expect(shouts).toHaveLength(1);
    const s = shouts[0];
    expect(s.source).toBe('shout');
    expect(s.radius).toBe(witnessConfig.shoutRadius);
    expect(s.strength).toBe(witnessConfig.shoutStrength);
    expect(flat(s, home)).toBeLessThan(0.5);
    expect(cues.filter((c) => c.kind === 'shout')).toHaveLength(1);
    expect(v.doing).toBe('startle');
    // A luta continua na frente dele: ele já está fugindo e não grita de novo
    for (let i = 0; i < 20; i++) strike(hit, 0.3);
    expect(shouts).toHaveLength(1);
    expect(v.hiding).toBe(true);
    expect(flat(v.position, sense.nagi.feet)).toBeGreaterThan(before + 4);
  });

  it('nas costas dele, atrás de uma parede ou longe demais: nada', () => {
    const v = of('hoe');
    sense.nagi.feet.copy(around(v, 8, Math.PI));
    strike(around(v, 8, Math.PI), 1);
    expect(shouts).toHaveLength(0);
    sense.nagi.feet.copy(around(v, 8));
    strike(around(v, 8), 1, false);
    expect(shouts).toHaveLength(0);
    sense.nagi.feet.copy(around(v, witnessConfig.range + 3));
    strike(around(v, witnessConfig.range + 3), 1);
    expect(shouts).toHaveLength(0);
    expect(v.hiding).toBe(false);
    expect(v.state).not.toBe('errand');
  });

  it('depois de ficar escondido, volta ao posto e ao trabalho', () => {
    const v = of('hoe');
    const home = v.position.clone();
    const hit = around(v, 7);
    sense.nagi.feet.copy(hit).setY(v.position.y);
    strike(hit, 3);
    expect(v.hiding).toBe(true);
    // Ela vai embora; ele corre, chega, se agacha o tempo todo e volta
    sense.nagi.feet.copy(far);
    let farthest = 0;
    let hidden = 0;
    run(witnessConfig.hide + 60, {}, () => {
      farthest = Math.max(farthest, flat(v.position, home));
      if (v.hiding && v.speed < 0.05) hidden += STEP;
    });
    expect(farthest).toBeGreaterThan(witnessConfig.fleeDistance * 0.6);
    expect(hidden).toBeGreaterThan(witnessConfig.hide);
    expect(v.hiding).toBe(false);
    expect(v.occupied).toBe(false);
    expect(flat(v.position, home)).toBeLessThan(0.6);
    run(20);
    // De volta ao trabalho: trabalhando, descansando ou num gesto da pausa (enxugar a testa)
    expect(['work', 'rest', 'gesture']).toContain(v.state);
    expect(v.hiding).toBe(false);
  });
});

describe('testemunha de um caído', () => {
  it('um inimigo caído na frente dele dá um grito só, não um por passo; nem quando ele volta', () => {
    const v = of('hoe');
    const body = around(v, 6, 0.3, 0);
    sense.nagi.feet.copy(around(v, 9, -0.4, 0));
    run(3, { fallen: [body] });
    expect(shouts).toHaveLength(1);
    // Ele foge, se esconde e volta com o caído ainda lá: já viu, não grita de novo
    sense.nagi.feet.copy(far);
    run(witnessConfig.hide + 60, { fallen: [body] });
    expect(v.occupied).toBe(false);
    expect(shouts).toHaveLength(1);
  });
});

describe('o ver (Witnesses)', () => {
  const viewer = (index: number, x: number, z: number, facing = 0): WitnessViewer => ({ index, position: { x, y: 0, z }, facing });
  const at = (x: number, z: number): WitnessPoint => ({ x, y: 0, z });
  const look = (w: Witnesses, viewers: WitnessViewer[], scene: Scene, canReact: (v: WitnessViewer) => boolean = () => true) =>
    w.see({ nagi: at(0, 0), strikes: scene.strikes ?? [], fallen: scene.fallen ?? [], smoke: scene.smoke ?? [], lineOfSight: () => scene.sight ?? true }, viewers, canReact);

  it('a fumaça estourando na frente conta; a linha de visão vai até a borda da nuvem, não até o meio', () => {
    const w = new Witnesses();
    const seen: number[][] = [];
    const input: WitnessInput = {
      nagi: at(0, 0),
      strikes: [],
      fallen: [],
      smoke: [at(0, 12)],
      lineOfSight: (_ax, _ay, _az, bx, by, bz) => (seen.push([bx, by, bz]), true),
    };
    const out = w.see(input, [viewer(0, 0, 0)], () => true);
    expect(out).toHaveLength(1);
    expect(out[0].kind).toBe('smoke');
    expect(seen[0][2]).toBeCloseTo(12 - witnessConfig.smokeEdge);
  });

  it('cada caído conta uma vez por aldeão; o que levanta e cai de novo conta outra vez', () => {
    const w = new Witnesses();
    const a = viewer(0, 0, 0);
    const b = viewer(1, 3, 0);
    expect(look(w, [a, b], { fallen: [at(1, 6)] })).toHaveLength(2);
    expect(look(w, [a, b], { fallen: [at(1, 6)] })).toHaveLength(0);
    // Arrastado um pouco (na água): o mesmo
    expect(look(w, [a, b], { fallen: [at(1.6, 6.3)] })).toHaveLength(0);
    // Outro caído: conta
    expect(look(w, [a], { fallen: [at(1.6, 6.3), at(-5, 9)] })).toHaveLength(1);
    // Levantou e caiu de novo
    look(w, [a], {});
    expect(look(w, [a], { fallen: [at(1.6, 6.3)] })).toHaveLength(1);
  });

  it('quem não pode reagir (fugindo) não grita, mas guarda o caído que viu', () => {
    const w = new Witnesses();
    const a = viewer(0, 0, 0);
    expect(look(w, [a], { fallen: [at(0, 5)] }, () => false)).toHaveLength(0);
    expect(look(w, [a], { fallen: [at(0, 5)] })).toHaveLength(0);
    expect(look(w, [a], { strikes: [at(0, 5)] })).toHaveLength(1);
  });

  it('fora do alcance, nas costas ou sem linha de visão: nada', () => {
    const w = new Witnesses();
    const a = viewer(0, 0, 0);
    expect(look(w, [a], { strikes: [at(0, witnessConfig.range + 1)] })).toHaveLength(0);
    expect(look(w, [a], { strikes: [at(0, -5)] })).toHaveLength(0);
    expect(look(w, [a], { strikes: [at(0, 5)], sight: false })).toHaveLength(0);
    expect(look(w, [a], { strikes: [at(4, 5)] })).toHaveLength(1);
  });
});
