import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Casa de lavrador de Iwane (tools/blender/build-stone-house.py): a casa de pedra seca com telhado
 * de tábuas e pedras (`stone-house`) e o quintal com o muro baixo em L e o varal (`stone-house-yard`).
 */
const PATH = modelPath('stone-house');
const KEN = 1.82;
const HALF_X = (4 * KEN) / 2; // linha das paredes: 4 x 3 vãos
const HALF_Z = (3 * KEN) / 2;
const IN = 0.22; // face de dentro da pedra (para dentro da linha da parede)
const EAVE_Z = HALF_Z + 0.8; // borda do beiral das águas
const DOOR = 0.83; // meia largura do vão livre da porta
const FLOOR = 0.32; // assoalho (itanoma)
const CANOPY_Z = HALF_Z + 1.78; // ponta do alpendre
const CANOPY_TOP = 2.33;
/** Terreno da casa (meias medidas) e o retângulo onde ela tem de caber, com ~1 m de folga. */
const LOT = { x: 8, z: 7 };
/** Limite de triângulos (malha + detalhe) de cada peça. */
const BUDGET: Record<string, number> = { 'stone-house': 7000, 'stone-house-yard': 3000 };

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? from - hit.timeOfImpact : NaN;
}

/** Chão plano + a colisão de uma peça na origem. */
function yard(piece: string) {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), piece);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

/**
 * Do chão, a 5 m da borda, corre contra ela pelo eixo z (sinal dado), pula a 1,2 m da borda,
 * pendura e sobe. Devolve a altura dos pés em cima.
 */
function climbZ(sim: PlayerSim, sign: number, x: number, edge: number): number {
  sim.placeAt(x, sign * (edge + 5));
  sim.move(0, sign);
  for (let i = 0; i < 600 && sim.feet.z * sign > edge + 1.2; i++) sim.step(1 / 60);
  sim.press('jump');
  for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  expect(sim.player.state, 'pendurada na borda').toBe('hang');
  sim.move(0, 0);
  sim.press('jump');
  sim.step(0.9);
  expect(sim.player.state, 'em cima da borda').toBe('move');
  return sim.feet.y;
}

describe('arquivo da casa de lavrador de Iwane', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem as duas peças, cada uma com malha, colisão e detalhe na origem', () => {
    const pieces = names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'));
    expect(pieces.sort()).toEqual(['stone-house', 'stone-house-yard']);
    for (const piece of pieces) {
      expect(names).toContain(`${piece}_col`);
      expect(names).toContain(`${piece}_detail`);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it.each(Object.keys(BUDGET))('%s: dentro do orçamento, com colisão convexa e simples e origem no chão', (piece) => {
    const total = triangleCount(glb, piece) + triangleCount(glb, `${piece}_detail`);
    expect(total).toBeLessThanOrEqual(BUDGET[piece]);
    expect(triangleCount(glb, piece)).toBeGreaterThan(8);
    expect(triangleCount(glb, `${piece}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, piece);
    expect(solids.hulls).toBeGreaterThan(0);
    expect(solids.looseTriangles).toBe(0);
    const box = bounds(glb, piece);
    expect(box.min[1]).toBeGreaterThan(-0.02);
    expect(box.min[1]).toBeLessThan(0.05);
    expect(box.min[0]).toBeLessThan(0);
    expect(box.max[0]).toBeGreaterThan(0);
    expect(box.min[2]).toBeLessThan(0);
    expect(box.max[2]).toBeGreaterThan(0);
  });

  it('só usa os materiais compartilhados (com a pedra seca de Iwane), sem textura dentro do arquivo, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    expect(glb.json.materials.map((m: any) => m.name)).toContain('arch-drystone');
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it('a casa é térrea, baixa, e cabe no terreno com folga; o quintal tem 4 x 3 m', () => {
    for (const node of ['stone-house', 'stone-house_detail', 'stone-house_col']) {
      const b = bounds(glb, node);
      expect(Math.max(-b.min[0], b.max[0]), node).toBeLessThan(LOT.x - 1);
      expect(Math.max(-b.min[2], b.max[2]), node).toBeLessThan(LOT.z - 1);
      expect(b.max[1], node).toBeLessThan(4.3);
    }
    const col = bounds(glb, 'stone-house_col');
    expect(col.max[2]).toBeCloseTo(CANOPY_Z, 1); // o alpendre é o que mais avança na frente
    expect(col.min[2]).toBeCloseTo(-EAVE_Z, 1);
    const y = bounds(glb, 'stone-house-yard');
    expect(y.max[0] - y.min[0]).toBeGreaterThan(3.9);
    expect(y.max[0] - y.min[0]).toBeLessThan(4.7);
    expect(y.max[2] - y.min[2]).toBeGreaterThan(2.9);
    expect(y.max[2] - y.min[2]).toBeLessThan(3.3);
  });
});

describe('casa de lavrador no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard('stone-house');
    sim.placeAt(0, 20);
    lip = topAt(sim, -2.4, EAVE_Z - 0.3);
  });

  it.each([
    ['fundos', 0.5, -10, 0, -1],
    ['frente, entre a porta e o pilão', 1.6, 10, 0, 1],
    ['frente, nos feixes de capim', -2.4, 10, 0, 1],
    ['lado direito', 12, 0.5, -1, 0],
    ['lado esquerdo, fora da lenha', -12, 2.2, 1, 0],
    ['lado esquerdo, na lenha', -12, 0, 1, 0],
  ])('a parede segura a Nagi (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(6);
    const f = sim.feet;
    const inside = Math.abs(f.x) < HALF_X - IN && Math.abs(f.z) < HALF_Z - IN;
    expect(inside).toBe(false);
    expect(Math.abs(f.x)).toBeLessThan(HALF_X + 1.3); // chegou até a casa
    expect(Math.abs(f.z)).toBeLessThan(HALF_Z + 1.3);
    expect(f.y).toBeLessThan(0.1);
  });

  it('o vão da porta tem mais de 1,6 m de largura e passa de 2,2 m de altura', () => {
    sim.placeAt(0, 20);
    const across = sim.physics.world.castRay(new RAPIER.Ray({ x: -DOOR + 0.01, y: 1.0, z: HALF_Z }, { x: 1, y: 0, z: 0 }), 20, true);
    expect(across!.timeOfImpact).toBeGreaterThan(1.6);
    for (const z of [HALF_Z - IN, HALF_Z, HALF_Z + 0.5, CANOPY_Z - 0.2]) {
      const up = sim.physics.world.castRay(new RAPIER.Ray({ x: 0, y: 0.05, z }, { x: 0, y: 1, z: 0 }), 20, true);
      expect(0.05 + up!.timeOfImpact, `z = ${z}`).toBeGreaterThan(2.2);
    }
  });

  it('entra pela porta, anda no chão de terra até a parede do fundo e sai de novo', () => {
    sim.placeAt(0, 10);
    sim.move(0, 1);
    sim.step(6);
    expect(sim.feet.z).toBeLessThan(-HALF_Z + IN + 0.6); // chegou à parede do fundo, por dentro
    expect(sim.feet.z).toBeGreaterThan(-HALF_Z + IN); // e ela segura
    expect(sim.feet.x).toBeCloseTo(0, 1); // sem desviar: nada no caminho
    expect(sim.feet.y).toBeLessThan(0.1);
    sim.move(0, -1);
    sim.step(6);
    expect(sim.feet.z).toBeGreaterThan(CANOPY_Z + 1);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('dentro, sobe do chão de terra para o assoalho pela pedra de degrau e anda nele até a parede da esquerda', () => {
    sim.placeAt(1.0, 0);
    sim.move(-1, 0);
    sim.step(4);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    expect(sim.feet.x).toBeLessThan(-HALF_X + IN + 0.6);
    expect(sim.feet.x).toBeGreaterThan(-HALF_X + IN);
  });

  it('a aba do beiral fica ao alcance do pulo e passa da cabeça de quem entra pela porta', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    expect(lip - 0.45).toBeGreaterThan(2.2);
  });

  it.each([
    ['frente', 1, -2.4],
    ['fundos', -1, 0.6],
  ] as const)('do chão, pendura no beiral, sobe e anda até a cumeeira (%s)', (_side, sign, x) => {
    const top0 = climbZ(sim, sign, x, EAVE_Z);
    expect(top0).toBeCloseTo(lip, 1);
    sim.move(0, sign);
    let top = top0;
    for (let i = 0; i < 700 && sim.feet.z * sign > 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(sim.feet.z * sign).toBeLessThan(0.15); // chegou ao alto
    expect(top).toBeGreaterThan(lip + 0.9); // a cumeeira fica ~1,1 m acima da aba
  });

  it('pendura na beira do alpendre, sobe nele e dali pula para o telhado', () => {
    const top0 = climbZ(sim, 1, 0, CANOPY_Z);
    expect(top0).toBeCloseTo(CANOPY_TOP, 1);
    sim.move(0, 1);
    sim.step(0.4);
    sim.press('jump');
    sim.step(1.5);
    expect(sim.feet.y).toBeGreaterThan(lip - 0.05);
    expect(sim.feet.z).toBeLessThan(EAVE_Z);
  });
});

describe('quintal: muro baixo de pedra seca e varal', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('stone-house-yard');
    sim.step(1 / 60);
  });

  it('o muro tem entre 0,8 e 1,0 m de altura', () => {
    sim.placeAt(0, 10);
    const h = topAt(sim, 0, -1.22);
    expect(h).toBeGreaterThan(0.8);
    expect(h).toBeLessThanOrEqual(1.0);
    expect(topAt(sim, -1.72, 0.8)).toBeCloseTo(h, 2);
  });

  it.each([
    ['fundos', 0, -5, 0, -1],
    ['esquerda', -5, 1.1, 1, 0],
  ])('andando, ela não passa o muro (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(4);
    const f = sim.feet;
    expect(f.y).toBeLessThan(0.1);
    if (mx === 0) {
      expect(f.z).toBeLessThan(-1.5);
      expect(f.z).toBeGreaterThan(-2.0);
    } else {
      expect(f.x).toBeLessThan(-2.0);
      expect(f.x).toBeGreaterThan(-2.5);
    }
  });

  it('pulando, ela passa por cima do muro', () => {
    sim.placeAt(-5, 1.1);
    sim.move(1, 0);
    for (let i = 0; i < 400 && sim.feet.x < -2.0 - 0.9; i++) sim.step(1 / 60);
    sim.press('jump');
    sim.step(2.5);
    expect(sim.feet.x).toBeGreaterThan(-0.5); // do outro lado
    expect(sim.player.state).toBe('move');
  });

  it('o varal é sólido e baixo demais para ela se pendurar', () => {
    sim.placeAt(0.5, 3);
    sim.move(0, 1);
    sim.press('jump');
    sim.step(3);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(sim.feet.z).toBeGreaterThan(0.64);
    expect(sim.feet.z).toBeLessThan(1.4);
  });
});
