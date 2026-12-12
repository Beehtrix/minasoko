import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Casa de barcos (funaya) da Enseada do Poente e o secador de peixe
 * (tools/blender/build-boathouse.py). Medidas da planta, como no script.
 */
const PATH = modelPath('boathouse');
const BUDGET: Record<string, number> = { boathouse: 8000, 'fish-rack': 3000 };
const HALF_X = 3.0; // meia largura das paredes
const HALF_Z = 4.0; // meia profundidade; a boca da garagem fica em +z
const WALL = 0.3; // espessura da colisão das paredes do térreo
const BOAT = { x: -0.55, z: -0.2, half: 0.66, stern: -2.4, bow: 2.72, deck: 0.515, rim: 0.695 };
const CLEAR = 2.9; // vão livre da garagem
const SHED_TOP = 2.61; // topo do telheiro de lenha (lateral direita)
const EAVE = 5.03; // aba de colisão do beiral
const RIDGE = 6.61;

/** Altura da primeira coisa sólida abaixo de (x, 30, z). */
function topAt(sim: PlayerSim, x: number, z: number): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: 30, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? 30 - hit.timeOfImpact : NaN;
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

/** Anda (trote) até (x, z), no nível em que está. Devolve se chegou. */
function runTo(sim: PlayerSim, x: number, z: number, seconds = 6): boolean {
  for (let i = 0; i < seconds * 60; i++) {
    const dx = x - sim.feet.x;
    const dz = z - sim.feet.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.15) {
      sim.move(0, 0);
      return true;
    }
    sim.move(dx / d, -dz / d);
    sim.step(1 / 60);
  }
  sim.move(0, 0);
  return false;
}

/** Pula empurrando (mx, my), pendura e sobe. Devolve a altura dos pés em cima da borda. */
function hangAndClimb(sim: PlayerSim, mx: number, my: number, label: string): number {
  sim.move(mx, my);
  sim.press('jump');
  for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  expect(sim.player.state, label).toBe('hang');
  sim.move(0, 0);
  sim.press('jump');
  sim.step(0.9);
  expect(sim.player.state, `em cima: ${label}`).toBe('move');
  return sim.feet.y;
}

describe('arquivo da casa de barcos (gerado por tools/blender/build-boathouse.py)', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem as duas peças, cada uma com malha, detalhe e colisão, na origem', () => {
    for (const piece of Object.keys(BUDGET)) {
      expect(names).toContain(piece);
      expect(names).toContain(`${piece}_col`);
      expect(names).toContain(`${piece}_detail`);
    }
    expect(names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail')).sort()).toEqual(Object.keys(BUDGET).sort());
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it.each(Object.keys(BUDGET))('%s: dentro do orçamento, colisão simples e convexa, origem no chão e dentro da planta', (piece) => {
    const total = triangleCount(glb, piece) + triangleCount(glb, `${piece}_detail`);
    expect(total).toBeLessThanOrEqual(BUDGET[piece]);
    expect(triangleCount(glb, piece)).toBeGreaterThan(8);
    expect(triangleCount(glb, `${piece}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, piece);
    expect(solids.hulls).toBeGreaterThan(0);
    expect(solids.looseTriangles).toBe(0);
    for (const node of [piece, `${piece}_detail`, `${piece}_col`]) {
      const box = bounds(glb, node);
      expect(box.min[1], `${node}: base no chão`).toBeGreaterThan(-0.02);
      if (node !== `${piece}_detail`) expect(box.min[1], `${node}: base no chão`).toBeLessThan(0.05);
    }
    const box = bounds(glb, piece);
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

  it('a planta é a combinada: casa de ~6 x 8 m (mais beirais e telheiro) e secador de ~3 x 0,8 m', () => {
    const house = bounds(glb, 'boathouse_col');
    expect(house.min[0]).toBeCloseTo(-(HALF_X + 0.7), 1); // beiral esquerdo
    expect(house.max[0]).toBeCloseTo(HALF_X + 1.7, 1); // telheiro de lenha
    expect(house.max[2]).toBeCloseTo(HALF_Z + 0.95, 1); // beiral da empena, sobre a varanda
    expect(house.min[2]).toBeCloseTo(-(HALF_Z + 0.95), 1);
    const rack = bounds(glb, 'fish-rack_col');
    expect(rack.max[0] - rack.min[0]).toBeCloseTo(3.0, 1);
    expect(rack.max[2] - rack.min[2]).toBeCloseTo(0.8, 1);
    expect(rack.max[1]).toBeCloseTo(2.03, 1);
  });
});

describe('casa de barcos no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('boathouse');
    sim.step(1 / 60);
  });

  it('a boca da garagem tem vão livre de 2,9 m de altura por mais de 3 m de largura', () => {
    // Raio de baixo para cima, logo depois da verga: o forro fica a 2,9 m
    for (const x of [-2.5, 0, 2.5]) {
      const up = sim.physics.world.castRay(new RAPIER.Ray({ x, y: 0.05, z: HALF_Z - 0.5 }, { x: 0, y: 1, z: 0 }), 20, true);
      expect(up).not.toBeNull();
      expect(0.05 + up!.timeOfImpact, `x = ${x}`).toBeCloseTo(CLEAR, 1);
    }
    // Raio atravessando a boca de lado a lado, na altura do peito: de parede a parede
    const across = sim.physics.world.castRay(new RAPIER.Ray({ x: -HALF_X + WALL + 0.01, y: 1.2, z: HALF_Z - 0.5 }, { x: 1, y: 0, z: 0 }), 20, true);
    expect(across!.timeOfImpact).toBeGreaterThan(5.3);
  });

  it.each([-2.25, 1.0, 2.3])('entra andando pela boca (x = %s), vai até o fundo e sai de novo', (x) => {
    sim.placeAt(x, 9);
    sim.move(0, 1);
    sim.step(4);
    expect(sim.feet.z).toBeLessThan(-HALF_Z + WALL + 0.6); // chegou à parede do fundo
    expect(sim.feet.z).toBeGreaterThan(-HALF_Z + WALL); // e ela segura
    expect(sim.feet.x).toBeCloseTo(x, 1); // sem desviar: nada no caminho
    expect(sim.feet.y).toBeLessThan(0.1);
    sim.move(0, -1);
    sim.step(4);
    expect(sim.feet.z).toBeGreaterThan(HALF_Z + 2);
  });

  it('pular dentro da garagem (e debaixo da varanda) não pendura em nada', () => {
    for (const [x, z] of [[1.5, 0], [-2.2, 2], [0.5, HALF_Z + 0.4], [2, HALF_Z + 1.6]]) {
      sim.placeAt(x, z);
      sim.move(0, 1);
      sim.press('jump');
      sim.step(1.5);
      expect(sim.player.state, `(${x}, ${z})`).toBe('move');
      expect(sim.feet.y, `(${x}, ${z})`).toBeLessThan(0.1);
    }
  });

  it('dá a volta no barco por dentro da garagem', () => {
    sim.placeAt(-2.0, 7);
    const gap = BOAT.x - BOAT.half - 0.6; // corredor entre o barco e a parede esquerda
    for (const [x, z] of [[gap, 2], [gap, BOAT.z + BOAT.stern - 0.55], [1.2, BOAT.z + BOAT.stern - 0.55], [1.2, 3], [1.2, 7]]) {
      expect(runTo(sim, x, z), `até (${x.toFixed(2)}, ${z.toFixed(2)}): parou em ${sim.feet.x.toFixed(2)}, ${sim.feet.z.toFixed(2)}`).toBe(true);
      expect(sim.feet.y).toBeLessThan(0.1);
    }
  });

  it('o barco segura quem anda contra ele, pelos dois lados e pela proa', () => {
    for (const [x, z, mx, my] of [[2.2, BOAT.z, -1, 0], [-2.4, BOAT.z - 1, 1, 0], [BOAT.x, 7, 0, 1]] as const) {
      sim.placeAt(x, z);
      sim.move(mx, my);
      sim.step(2.5);
      expect(sim.feet.y).toBeLessThan(0.1);
      const inHull = Math.abs(sim.feet.x - BOAT.x) < BOAT.half - 0.2 && sim.feet.z < BOAT.z + BOAT.bow - 0.5 && sim.feet.z > BOAT.z + BOAT.stern;
      expect(inHull, `vindo de (${x}, ${z}): parou em ${sim.feet.x.toFixed(2)}, ${sim.feet.z.toFixed(2)}`).toBe(false);
      expect(Math.hypot(sim.feet.x - x, sim.feet.z - z)).toBeGreaterThan(0.8); // chegou até ele
    }
  });

  it.each([
    ['pela direita', 1],
    ['pela esquerda', -1],
  ] as const)('pula para cima do barco (%s), anda no estrado da popa à proa e desce pela borda', (_side, side) => {
    sim.placeAt(BOAT.x + side * 2.0, BOAT.z - 0.6);
    sim.move(-side, 0);
    for (let i = 0; i < 120 && Math.abs(sim.feet.x - BOAT.x) > BOAT.half + 0.75; i++) sim.step(1 / 60);
    sim.press('jump');
    let peak = 0;
    for (let i = 0; i < 90 && Math.abs(sim.feet.x - BOAT.x) > 0.3; i++) {
      sim.step(1 / 60);
      peak = Math.max(peak, sim.feet.y);
    }
    expect(peak).toBeGreaterThan(BOAT.rim + 0.2); // o forro da garagem deixa o pulo passar da borda com folga
    // já em cima do barco, para e acerta o passo até o meio do estrado
    sim.move(0, 0);
    sim.step(0.5);
    expect(sim.feet.y).toBeGreaterThan(BOAT.deck - 0.05);
    const where = (): string => `em ${sim.feet.x.toFixed(2)}, ${sim.feet.y.toFixed(2)}, ${sim.feet.z.toFixed(2)}`;
    sim.input.walk = true;
    expect(runTo(sim, BOAT.x, BOAT.z - 0.6, 3), where()).toBe(true);
    sim.step(0.4);
    expect(sim.feet.y, where()).toBeCloseTo(BOAT.deck, 1);
    // anda no estrado, da popa até a rede da proa, sempre na altura das tábuas
    sim.onStep = () => expect(sim.feet.y, where()).toBeCloseTo(BOAT.deck, 1);
    try {
      sim.input.walk = true;
      expect(runTo(sim, BOAT.x, BOAT.z - 1.8, 4), where()).toBe(true);
      sim.input.walk = true;
      expect(runTo(sim, BOAT.x, BOAT.z + 1.1, 6), where()).toBe(true); // daí à proa o casco afina e fica a rede
      sim.input.walk = true;
      expect(runTo(sim, BOAT.x, BOAT.z - 0.6, 6), where()).toBe(true);
    } finally {
      sim.onStep = null;
    }
    // a borda fica 0,18 m acima do estrado: ela passa por cima andando e desce do barco
    sim.input.walk = false;
    sim.move(side, 0);
    sim.step(1.2);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(Math.abs(sim.feet.x - BOAT.x)).toBeGreaterThan(BOAT.half);
  });

  it('as paredes dos outros três lados (e o telheiro de lenha) seguram por fora', () => {
    for (const [x, z, mx, my] of [
      [0, -10, 0, -1],
      [2.2, -10, 0, -1],
      [-10, 1, 1, 0],
      [-10, -3, 1, 0],
      [11, 2.5, -1, 0],
      [11, -1.2, -1, 0],
      [11, -3.6, -1, 0],
    ] as const) {
      sim.placeAt(x, z);
      sim.move(mx, my);
      sim.step(4);
      const inside = Math.abs(sim.feet.x) < HALF_X - 0.05 && Math.abs(sim.feet.z) < HALF_Z - 0.05;
      expect(inside, `entrou vindo de (${x}, ${z}): parou em ${sim.feet.x.toFixed(2)}, ${sim.feet.z.toFixed(2)}`).toBe(false);
      expect(Math.hypot(sim.feet.x, sim.feet.z)).toBeLessThan(6); // chegou até a casa
      expect(sim.feet.y).toBeLessThan(0.1);
    }
  });

  it('a varanda é um bloco só com o andar de cima: do chão não dá para pendurar nela', () => {
    for (const x of [-2, 0, 2]) {
      sim.placeAt(x, HALF_Z + 4);
      sim.move(0, 1);
      for (let i = 0; i < 300 && sim.feet.z > HALF_Z + 0.75 + 1.2; i++) sim.step(1 / 60);
      sim.press('jump');
      for (let i = 0; i < 60; i++) {
        sim.step(1 / 60);
        expect(sim.player.state, `x = ${x}`).not.toBe('hang');
      }
    }
  });

  it('o beiral esquerdo fica alto demais para pendurar do chão (a subida é pelo telheiro)', () => {
    sim.placeAt(-(HALF_X + 0.7 + 4), 0.5);
    sim.move(1, 0);
    for (let i = 0; i < 300 && sim.feet.x < -(HALF_X + 0.7 + 1.2); i++) sim.step(1 / 60);
    sim.press('jump');
    for (let i = 0; i < 60; i++) {
      sim.step(1 / 60);
      expect(sim.player.state).not.toBe('hang');
    }
  });

  it.each([
    ['de lado, no meio do telheiro', 11, -1.3, -1, 0],
    ['de lado, perto da ponta', 11, 0.0, -1, 0],
    ['pela ponta da frente do telheiro', 3.9, 6, 0, 1],
  ] as const)('do chão, pendura no telheiro de lenha, sobe, pendura no beiral e anda até a cumeeira (%s)', (_way, x, z, mx, my) => {
    expect(topAt(sim, HALF_X + 1.2, -1.3)).toBeCloseTo(SHED_TOP, 2);
    sim.placeAt(x, z);
    sim.move(mx, my);
    // corre até 1,2 m da borda do telheiro e pula
    const far = (): number => (mx ? sim.feet.x - (HALF_X + 1.7) : sim.feet.z - 0.5);
    for (let i = 0; i < 600 && far() > 1.2; i++) sim.step(1 / 60);
    const shed = hangAndClimb(sim, mx, my, 'beira do telheiro');
    expect(shed).toBeCloseTo(SHED_TOP, 1);
    // em cima do telheiro, vai para a faixa de fora (o beiral cobre a de dentro) e pula contra o beiral
    runTo(sim, HALF_X + 1.3, Math.min(sim.feet.z, -0.3), 3);
    sim.step(0.2);
    expect(sim.feet.y).toBeCloseTo(SHED_TOP, 1);
    const eave = hangAndClimb(sim, -1, 0, 'beiral da água direita');
    expect(eave).toBeCloseTo(EAVE, 1);
    expect(eave - shed).toBeGreaterThan(1.7);
    expect(eave - shed).toBeLessThan(3.05);
    // anda água acima até a cumeeira, sem escorregar
    sim.move(-1, 0);
    let top = eave;
    for (let i = 0; i < 240 && sim.feet.x > 0.05; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded).toBe(true);
    }
    expect(sim.feet.x).toBeLessThan(0.3);
    expect(top).toBeGreaterThan(RIDGE - 0.15);
    // e corre pela cumeeira, de empena a empena
    sim.move(0, -1);
    sim.step(1.2);
    expect(sim.feet.z).toBeGreaterThan(2.5);
    expect(sim.feet.y).toBeGreaterThan(RIDGE - 0.4);
  });
});

describe('secador de peixe no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('fish-rack');
    sim.step(1 / 60);
  });

  it('é um bloco só: segura quem anda contra ele, pela frente e por trás, de ponta a ponta', () => {
    for (let x = -1.4; x <= 1.4; x += 0.35) {
      for (const side of [-1, 1]) {
        sim.placeAt(x, side * 4);
        sim.move(0, side);
        sim.step(2.5);
        expect(sim.feet.z * side, `x = ${x.toFixed(2)}, lado ${side}`).toBeGreaterThan(0.4);
        expect(sim.feet.z * side, `x = ${x.toFixed(2)}, lado ${side}`).toBeLessThan(1.0); // chegou até ele
        expect(sim.feet.y).toBeLessThan(0.1);
      }
    }
  });

  it.each([2.1, -2.1])('passa ao lado dele sem esbarrar em nada invisível (x = %s)', (x) => {
    sim.placeAt(x, 4);
    sim.move(0, 1);
    sim.step(2.5);
    expect(sim.feet.z).toBeLessThan(-3);
    expect(sim.feet.x).toBeCloseTo(x, 1);
  });

  it('do chão, pendura na vara de cima (2 m) e sobe no secador', () => {
    sim.placeAt(0.4, 4);
    sim.move(0, 1);
    for (let i = 0; i < 300 && sim.feet.z > 0.4 + 1.2; i++) sim.step(1 / 60);
    const top = hangAndClimb(sim, 0, 1, 'vara de cima');
    expect(top).toBeCloseTo(2.03, 1);
    expect(Math.abs(sim.feet.z)).toBeLessThan(0.4);
  });
});
