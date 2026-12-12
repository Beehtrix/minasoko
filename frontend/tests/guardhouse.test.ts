import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Guarda do Portão (tools/blender/build-guardhouse.py): o quartel da guarda (`guardhouse`) e o
 * tambor de alarme (`alarm-drum`) no mesmo .glb.
 */
const PATH = modelPath('guardhouse');
const KEN = 1.82;
const HALF_X = (6 * KEN) / 2; // paredes: 6 x 3 vãos
const HALF_Z = (3 * KEN) / 2;
const EAVE = 1.5; // beiral além das paredes
const FLOOR = 0.36; // piso da varanda
const DECK_Z = HALF_Z + 1.3; // borda da varanda
/** Limite de triângulos (malha + detalhe) de cada peça: casa até 8.000, miúdo de cena até 3.000. */
const BUDGET: Record<string, number> = { guardhouse: 8000, 'alarm-drum': 3000 };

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
 * Do chão, a 5 m do beiral, corre contra ele pelo lado dado (eixo e sinal), pula a 1,2 m da borda,
 * pendura e sobe. Devolve a altura dos pés em cima da aba. `edge` = meia largura do beiral.
 */
function climbEave(sim: PlayerSim, axis: 'x' | 'z', sign: number, off: number, edge: number): number {
  const dist = (): number => (axis === 'x' ? sim.feet.x : sim.feet.z) * sign;
  if (axis === 'x') sim.placeAt(sign * (edge + 5), off);
  else sim.placeAt(off, sign * (edge + 5));
  if (axis === 'x') sim.move(-sign, 0);
  else sim.move(0, sign);
  for (let i = 0; i < 600 && dist() > edge + 1.2; i++) sim.step(1 / 60);
  sim.press('jump');
  for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  expect(sim.player.state, 'pendurada no beiral').toBe('hang');
  sim.move(0, 0);
  sim.press('jump');
  sim.step(0.9);
  expect(sim.player.state, 'em cima do beiral').toBe('move');
  return sim.feet.y;
}

describe('arquivo da Guarda do Portão', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem as duas peças, cada uma com malha, colisão e detalhe na origem', () => {
    const pieces = names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'));
    expect(pieces.sort()).toEqual(['alarm-drum', 'guardhouse']);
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
    // A origem fica dentro da planta da peça
    expect(box.min[0]).toBeLessThan(0);
    expect(box.max[0]).toBeGreaterThan(0);
    expect(box.min[2]).toBeLessThan(0);
    expect(box.max[2]).toBeGreaterThan(0);
  });

  it('só usa os materiais compartilhados, sem textura dentro do arquivo, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it('o quartel é baixo e comprido (11 x 5,5 m de paredes) e o tambor tem 1,6 x 1 x 2,2 m', () => {
    const house = bounds(glb, 'guardhouse_col');
    expect(house.max[0]).toBeCloseTo(HALF_X + EAVE, 1); // o beiral é o que mais avança
    expect(house.min[0]).toBeCloseTo(-HALF_X - EAVE, 1);
    expect(house.min[2]).toBeCloseTo(-HALF_Z - EAVE, 1);
    expect(house.max[1]).toBeLessThan(5.6);
    const drum = bounds(glb, 'alarm-drum');
    expect(drum.max[0] - drum.min[0]).toBeGreaterThan(1.45);
    expect(drum.max[0] - drum.min[0]).toBeLessThan(1.75);
    expect(drum.max[2] - drum.min[2]).toBeGreaterThan(0.9);
    expect(drum.max[2] - drum.min[2]).toBeLessThan(1.15);
    expect(drum.max[1]).toBeGreaterThan(2.0);
    expect(drum.max[1]).toBeLessThan(2.35);
  });
});

describe('quartel da guarda no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard('guardhouse');
    sim.placeAt(0, 20);
    lip = topAt(sim, 3.5, HALF_Z + EAVE - 0.3);
  });

  it.each([
    ['fundos', 0, -10, 0, -1],
    ['frente, pela porta', 0, 10, 0, 1],
    ['frente, pela janela', 3.4, 10, 0, 1],
    ['lado direito', 12, -1.5, -1, 0],
    ['lado esquerdo', -12, -1.5, 1, 0],
  ])('a parede segura a Nagi (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(6);
    const f = sim.feet;
    const inside = Math.abs(f.x) < HALF_X - 0.1 && Math.abs(f.z) < HALF_Z - 0.1;
    expect(inside).toBe(false);
    // chegou até a casa (encostou na parede ou na borda da varanda)
    expect(Math.abs(f.x)).toBeLessThan(HALF_X + 0.8);
    expect(Math.abs(f.z)).toBeLessThan(DECK_Z + 0.8);
  });

  it('sobe na varanda pelo degrau de pedra e para na porta', () => {
    sim.placeAt(0, 9);
    sim.move(0, 1);
    sim.step(4);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    expect(sim.feet.z).toBeLessThan(HALF_Z + 0.6);
    expect(sim.feet.z).toBeGreaterThan(HALF_Z + 0.2);
  });

  it('anda na varanda de ponta a ponta sem bater a cabeça no beiral, passando pelo suporte de armas', () => {
    const z = HALF_Z + 0.85; // pelo meio da varanda
    sim.placeAt(HALF_X - 0.3, z, FLOOR);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    sim.move(-1, 0);
    for (let i = 0; i < 900 && sim.feet.x > -HALF_X + 0.3; i++) {
      sim.step(1 / 60);
      expect(sim.player.grounded, `no piso em x = ${sim.feet.x.toFixed(2)}`).toBe(true);
      expect(Math.abs(sim.feet.y - FLOOR), `altura em x = ${sim.feet.x.toFixed(2)}`).toBeLessThan(0.06);
    }
    expect(sim.feet.x).toBeLessThan(-HALF_X + 0.35); // chegou à outra ponta
    expect(Math.abs(sim.feet.z - z)).toBeLessThan(0.15); // em linha reta: nada no caminho
    // e volta, agora correndo
    sim.move(1, 0);
    sim.input.sprint = true;
    for (let i = 0; i < 900 && sim.feet.x < HALF_X - 0.3; i++) sim.step(1 / 60);
    sim.input.sprint = false;
    expect(sim.feet.x).toBeGreaterThan(HALF_X - 0.35);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
  });

  it('o suporte de armas é sólido mas deixa mais de 1 m de varanda livre', () => {
    // colada na parede, vindo da porta para a esquerda, o suporte a desvia para o meio da varanda
    sim.placeAt(-2.4, HALF_Z + 0.37, FLOOR);
    expect(sim.feet.z).toBeLessThan(HALF_Z + 0.45);
    sim.move(-1, 0);
    for (let i = 0; i < 300 && sim.feet.x > -4.3; i++) sim.step(1 / 60);
    expect(sim.feet.x).toBeLessThan(-4.25); // passou
    expect(sim.feet.z).toBeGreaterThan(HALF_Z + 0.25 + 0.3); // por fora da caixa do suporte
    expect(sim.feet.z).toBeLessThan(DECK_Z); // sem sair da varanda
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    // na frente dele o piso continua (suporte a 0,25 m da parede, varanda de 1,3 m)
    // (raio lançado de debaixo do beiral, a 2,3 m do chão, com a Nagi longe dali)
    sim.placeAt(0, 20);
    expect(topAt(sim, -4.3, HALF_Z + 0.12, 2.3)).toBeGreaterThan(2.0);
    expect(topAt(sim, -4.3, HALF_Z + 0.3, 2.3)).toBeCloseTo(FLOOR, 1);
    expect(topAt(sim, -4.3, DECK_Z - 0.05, 2.3)).toBeCloseTo(FLOOR, 1);
  });

  it('a aba do beiral fica ao alcance do pulo e acima da cabeça de quem anda na varanda', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    expect(lip - 0.45).toBeGreaterThan(FLOOR + 1.8); // a face de baixo da aba passa da cabeça
  });

  it.each([
    ['frente, fora do degrau', 'z', 1, 2.45, HALF_Z + EAVE],
    ['fundos', 'z', -1, 0.6, HALF_Z + EAVE],
    ['direita', 'x', 1, 0, HALF_X + EAVE],
    ['esquerda', 'x', -1, 0, HALF_X + EAVE],
  ] as const)('do chão, pendura no beiral, sobe e anda até a cumeeira pelo lado: %s', (_side, axis, sign, off, edge) => {
    const top0 = climbEave(sim, axis, sign, off, edge);
    expect(top0).toBeCloseTo(lip, 1);
    if (axis === 'x') sim.move(-sign, 0);
    else sim.move(0, sign);
    let top = top0;
    const center = (): number => (axis === 'x' ? sim.feet.x : sim.feet.z) * sign;
    for (let i = 0; i < 700 && center() > 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(center()).toBeLessThan(0.15); // chegou ao alto
    expect(top).toBeGreaterThan(lip + 1.8); // a cumeeira fica ~2 m acima da aba
  });
});

describe('tambor de alarme no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('alarm-drum');
    sim.step(1 / 60);
  });

  it.each([
    ['frente', 0, 5, 0, 1],
    ['fundos', 0, -5, 0, -1],
    ['direita', 5, 0, -1, 0],
    ['esquerda', -5, 0, 1, 0],
    ['frente, num pé do cavalete', 0.6, 5, 0, 1],
  ])('é sólido: a Nagi não atravessa (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    const f = sim.feet;
    expect(Math.hypot(f.x, f.z)).toBeLessThan(1.6); // chegou até ele
    expect(Math.abs(f.x) > 0.75 || Math.abs(f.z) > 0.6).toBe(true); // e ficou do lado de fora
    expect(f.y).toBeLessThan(0.1);
  });
});
