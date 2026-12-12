import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Pátio dos canteiros de Iwane (tools/blender/build-quarry-yard.py): o pátio (`quarry-yard`, com o
 * telheiro, a bancada, a pilha de blocos, o guindaste de tripé e o matacão) e o trenó de pedra
 * (`stone-sled`) no mesmo .glb.
 */
const PATH = modelPath('quarry-yard');
const BUDGET: Record<string, number> = { 'quarry-yard': 8000, 'stone-sled': 3000 };

// Medidas do script (metros)
const TERRAIN = { x: 6, z: 5.5 }; // o pátio cabe aqui (terreno de 7 x 6,5 com ~1 m de folga)
const PX = [-5.0, -0.8]; // pilares do telheiro em x
const PZ_FRONT = -1.1; // pilares da frente
const EAVE_Z = -0.3; // borda do beiral da frente
const RIDGE_Z = -2.7; // cumeeira (ao longo de x)
const BENCH = { x0: -4.3, x1: -1.5, front: -3.62, top: 0.75 };
const PILE = { x0: -2.1, x1: -0.5, back: -0.2, steps: [0.36, 0.72, 1.08], fronts: [3.0, 2.2, 1.4] };
const CRANE = { x: 3.2, z: -1.7, r: 1.6 };
const LOAD = { x: 3.33, z: -1.77, hz: 0.27, bottom: 0.73 }; // bloco pendurado (caixa de colisão)
const BOULDER = { x: 3.3, z: 2.7, hx: 0.66, hz: 0.46, top: 0.78 };
const SLED = { deck: 0.32, top: 0.94, blockX: 0.5, blockZ: [-0.92, 0.64] };

/** Altura da primeira coisa sólida abaixo de (x, y0, z). */
function topAt(sim: PlayerSim, x: number, z: number, y0 = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: y0, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? y0 - hit.timeOfImpact : NaN;
}

/** Altura da primeira coisa sólida acima de (x, y0, z) (Infinity se não há nada). */
function ceilingAt(sim: PlayerSim, x: number, z: number, y0 = 0.1): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: y0, z }, { x: 0, y: 1, z: 0 }), 20, true);
  return hit ? y0 + hit.timeOfImpact : Infinity;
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

/** Pula andando e solta o direcional quando os pés passam sobre o alvo. Devolve a altura dos pés ao pousar. */
function jumpOnto(sim: PlayerSim, over: () => boolean): number {
  sim.press('jump');
  for (let i = 0; i < 90 && !over(); i++) sim.step(1 / 60);
  sim.move(0, 0);
  sim.step(1.0);
  return sim.feet.y;
}

/** Anda na direção dada por `seconds` e devolve onde os pés pararam. */
function walk(sim: PlayerSim, x: number, z: number, mx: number, my: number, seconds = 4): THREE.Vector3 {
  sim.placeAt(x, z);
  sim.move(mx, my);
  sim.step(seconds);
  return sim.feet;
}

describe.skipIf(!glbExists(PATH))('pátio dos canteiros: arquivo', () => {
  it('tem as duas peças, cada uma com malha, colisão e detalhe na origem', () => {
    const glb = readGlb(PATH);
    const names = nodeNames(glb);
    const pieces = names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'));
    expect(pieces.sort()).toEqual(['quarry-yard', 'stone-sled']);
    for (const piece of pieces) {
      expect(names, `${piece}_col`).toContain(`${piece}_col`);
      expect(names, `${piece}_detail`).toContain(`${piece}_detail`);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
      expect(node.rotation, `${node.name} sem giro`).toBeUndefined();
      expect(node.scale, `${node.name} sem escala`).toBeUndefined();
    }
  });

  it.each(Object.keys(BUDGET))('%s: dentro do orçamento, colisão de sólidos convexos, origem no chão e dentro da planta', (piece) => {
    const glb = readGlb(PATH);
    const mesh = triangleCount(glb, piece);
    const detail = triangleCount(glb, `${piece}_detail`);
    expect(mesh + detail, piece).toBeLessThanOrEqual(BUDGET[piece]);
    expect(mesh, piece).toBeGreaterThan(8);
    expect(detail, `${piece}_detail`).toBeGreaterThan(0);
    expect(triangleCount(glb, `${piece}_col`), `${piece}_col`).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, piece);
    expect(solids.hulls, `${piece}_col`).toBeGreaterThan(0);
    expect(solids.looseTriangles, `${piece}_col`).toBe(0);
    for (const node of [piece, `${piece}_detail`, `${piece}_col`]) {
      const box = bounds(glb, node);
      expect(box.min[1], `${node}: base no chão`).toBeGreaterThan(-0.02);
      expect(box.min[1], `${node}: base no chão`).toBeLessThan(0.05);
      expect(box.min[0]).toBeLessThan(0);
      expect(box.max[0]).toBeGreaterThan(0);
      expect(box.min[2]).toBeLessThan(0);
      expect(box.max[2]).toBeGreaterThan(0);
    }
  });

  it('o pátio cabe no terreno (meias medidas 7 x 6,5, com folga) e o trenó tem o tamanho de um trenó', () => {
    const glb = readGlb(PATH);
    for (const node of ['quarry-yard', 'quarry-yard_detail', 'quarry-yard_col']) {
      const box = bounds(glb, node);
      expect(box.min[0], node).toBeGreaterThan(-TERRAIN.x);
      expect(box.max[0], node).toBeLessThan(TERRAIN.x);
      expect(box.min[2], node).toBeGreaterThan(-TERRAIN.z);
      expect(box.max[2], node).toBeLessThan(TERRAIN.z);
      expect(box.max[1], node).toBeLessThan(5.0); // o alto do tripé
    }
    const sled = bounds(glb, 'stone-sled_col');
    expect(sled.max[0] - sled.min[0]).toBeCloseTo(1.08, 1);
    expect(sled.max[2] - sled.min[2]).toBeGreaterThan(2.3);
    expect(sled.max[2] - sled.min[2]).toBeLessThan(2.6);
    expect(sled.max[1]).toBeCloseTo(SLED.top, 1);
  });

  it('só usa os materiais compartilhados, sem textura dentro do arquivo, e é leve', () => {
    const glb = readGlb(PATH);
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    expect(glb.json.materials.map((m: any) => m.name)).toContain('arch-drystone'); // a pedra seca de Iwane
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });
});

describe.skipIf(!glbExists(PATH))('pátio dos canteiros no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard('quarry-yard');
    sim.step(1 / 60);
    lip = topAt(sim, -3.0, EAVE_Z - 0.3);
  });

  it('a aba do beiral fica ao alcance do pulo e debaixo do telheiro sobra altura para passar', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    for (const [x, z] of [
      [-3.0, EAVE_Z - 0.3],
      [-4.6, -2.3],
      [-1.2, -2.3],
      [-3.0, RIDGE_Z],
      [-2.0, BENCH.front + 0.4],
    ]) {
      expect(ceilingAt(sim, x, z), `teto em (${x}, ${z})`).toBeGreaterThan(2.4);
    }
  });

  it('anda por baixo do telheiro de um lado ao outro, em linha reta e sem bater a cabeça', () => {
    const z = -2.3;
    sim.placeAt(-7, z);
    sim.move(1, 0);
    for (let i = 0; i < 900 && sim.feet.x < 0.5; i++) {
      sim.step(1 / 60);
      expect(sim.feet.y, `altura em x = ${sim.feet.x.toFixed(2)}`).toBeLessThan(0.1);
      expect(sim.player.grounded, `no chão em x = ${sim.feet.x.toFixed(2)}`).toBe(true);
    }
    expect(sim.feet.x).toBeGreaterThan(0.5); // atravessou
    expect(Math.abs(sim.feet.z - z)).toBeLessThan(0.15); // nada no caminho
    // e volta correndo
    sim.move(-1, 0);
    sim.input.sprint = true;
    for (let i = 0; i < 900 && sim.feet.x > -6.5; i++) sim.step(1 / 60);
    sim.input.sprint = false;
    expect(sim.feet.x).toBeLessThan(-6.5);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('pula debaixo do telheiro e volta ao chão', () => {
    sim.placeAt(-3.0, -2.3);
    sim.press('jump');
    sim.step(1.5);
    expect(sim.feet.y).toBeLessThan(0.05);
    expect(sim.player.state).toBe('move');
    expect(sim.player.grounded).toBe(true);
  });

  it('entra pela frente, entre os pilares, e a bancada segura', () => {
    const f = walk(sim, -3.0, 6, 0, 1, 5);
    expect(f.y).toBeLessThan(0.1);
    expect(f.z).toBeLessThan(BENCH.front + 0.45); // chegou até a bancada
    expect(f.z).toBeGreaterThan(BENCH.front + 0.25); // e parou nela
    expect(Math.abs(f.x + 3.0)).toBeLessThan(0.15);
  });

  it.each([
    ['muro dos fundos, pelo canto da esquerda', -4.6, -2.3, 0, -1, (f: THREE.Vector3) => f.z > -4.15 - 0.4],
    ['muro dos fundos, pelo canto da direita', -1.15, -2.3, 0, -1, (f: THREE.Vector3) => f.z > -4.15 - 0.4],
    ['pilar da frente, à esquerda', -7, PZ_FRONT, 1, 0, (f: THREE.Vector3) => f.x < PX[0] - 0.4],
    ['pilar da frente, à direita', 1.5, PZ_FRONT, -1, 0, (f: THREE.Vector3) => f.x > PX[1] + 0.4],
  ] as const)('segura: %s', (_name, x, z, mx, my, outside) => {
    const f = walk(sim, x, z, mx, my);
    expect(f.y).toBeLessThan(0.1);
    expect(outside(f)).toBe(true);
    expect(Math.hypot(f.x - x, f.z - z)).toBeGreaterThan(0.5); // andou até encostar
  });

  it.each([
    ['pela esquerda', -5.0, 0.6, 1, 0],
    ['pela direita', 1.5, 0.6, -1, 0],
    ['por trás, debaixo do beiral', -1.5, -2.2, 0, -1],
  ])('a pilha de blocos segura (%s)', (_side, x, z, mx, my) => {
    const f = walk(sim, x, z, mx, my);
    expect(f.y).toBeLessThan(0.1);
    const inside = f.x > PILE.x0 - 0.3 && f.x < PILE.x1 + 0.3 && f.z > PILE.back - 0.3 && f.z < PILE.fronts[2];
    expect(inside).toBe(false);
    expect(Math.hypot(f.x - x, f.z - z)).toBeGreaterThan(0.8); // chegou até ela
  });

  it('sobe a pilha andando, degrau por degrau, se pendura no beiral, sobe e anda até a cumeeira', () => {
    const x = -1.3;
    sim.placeAt(x, 6);
    sim.move(0, 1);
    const seen: number[] = [];
    for (let i = 0; i < 600 && sim.feet.z > EAVE_Z + 1.2; i++) {
      sim.step(1 / 60);
      for (const [k, front] of PILE.fronts.entries()) {
        // a meio caminho de cada degrau, os pés estão no topo dele
        const mid = k < 2 ? (front + PILE.fronts[k + 1]) / 2 : front - 0.3;
        if (seen.length === k && sim.feet.z < mid) seen.push(sim.feet.y);
      }
    }
    expect(seen).toHaveLength(3);
    seen.forEach((y, k) => expect(y, `degrau ${k + 1}`).toBeCloseTo(PILE.steps[k], 1));
    expect(sim.player.grounded).toBe(true);
    expect(sim.feet.y).toBeCloseTo(PILE.steps[2], 1); // no alto da pilha
    // do alto da pilha, a aba fica a ~1,9 m dos pés: pula e se pendura
    expect(lip - sim.feet.y).toBeGreaterThan(1.7);
    sim.press('jump');
    for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
    expect(sim.player.state, 'pendurada no beiral').toBe('hang');
    sim.move(0, 0);
    sim.press('jump');
    sim.step(0.9);
    expect(sim.player.state, 'em cima do beiral').toBe('move');
    expect(sim.feet.y).toBeCloseTo(lip, 1);
    // anda pela água até a cumeeira
    sim.move(0, 1);
    let top = sim.feet.y;
    for (let i = 0; i < 400 && sim.feet.z > RIDGE_Z + 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado sem escorregar').toBe(true);
    }
    expect(sim.feet.z).toBeLessThan(RIDGE_Z + 0.15);
    expect(top).toBeGreaterThan(lip + 0.7); // a cumeeira fica ~0,8 m acima da aba
  });

  it.each([
    ['perna da frente-direita', 8, -0.9, -1, 0, 4.59, -0.9],
    ['perna da frente-esquerda', CRANE.x, 1.6, -0.5, 1, 1.81, -0.9],
    ['perna dos fundos', CRANE.x, -7, 0, -1, CRANE.x, CRANE.z - CRANE.r],
  ] as const)('o guindaste segura: %s', (_name, x, z, mx, my, fx, fz) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    let near = Infinity;
    for (let i = 0; i < 300; i++) {
      sim.step(1 / 60);
      near = Math.min(near, Math.hypot(sim.feet.x - fx, sim.feet.z - fz));
    }
    expect(near).toBeGreaterThan(0.3); // não atravessa o pé do tronco
    expect(near).toBeLessThan(0.8); // e chegou a encostar nele
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('o bloco pendurado no guindaste segura (não dá para passar por baixo)', () => {
    expect(topAt(sim, LOAD.x, LOAD.z, LOAD.bottom - 0.05)).toBeCloseTo(0, 2); // debaixo dele, o chão
    const f = walk(sim, LOAD.x, 1.6, 0, 1, 3);
    expect(f.y).toBeLessThan(0.1);
    expect(f.z).toBeGreaterThan(LOAD.z + LOAD.hz + 0.25);
    expect(f.z).toBeLessThan(LOAD.z + LOAD.hz + 0.6);
  });

  it('o matacão segura', () => {
    const f = walk(sim, BOULDER.x, 7, 0, 1, 3);
    expect(f.y).toBeLessThan(0.1);
    expect(f.z).toBeGreaterThan(BOULDER.z + BOULDER.hz + 0.25);
    expect(f.z).toBeLessThan(BOULDER.z + BOULDER.hz + 0.6);
    expect(topAt(sim, BOULDER.x, BOULDER.z)).toBeCloseTo(BOULDER.top, 1);
  });
});

describe.skipIf(!glbExists(PATH))('trenó de pedra no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('stone-sled');
    sim.step(1 / 60);
  });

  it.each([
    ['frente', 0, 5, 0, 1],
    ['fundos', 0, -5, 0, -1],
    ['direita', 5, 0, -1, 0],
    ['esquerda', -5, 0, 1, 0],
  ])('o bloco é sólido (%s)', (_side, x, z, mx, my) => {
    const f = walk(sim, x, z, mx, my, 3);
    expect(Math.hypot(f.x, f.z)).toBeLessThan(2.0); // chegou até o trenó
    const inside = Math.abs(f.x) < SLED.blockX + 0.2 && f.z > SLED.blockZ[0] - 0.2 && f.z < SLED.blockZ[1] + 0.2;
    expect(inside).toBe(false);
    expect(f.y).toBeLessThan(SLED.deck + 0.05); // no chão ou no estrado, nunca dentro do bloco
  });

  it('sobe no estrado pela frente e do estrado pula para cima do bloco', () => {
    const f = walk(sim, 0, 2.5, 0, 1, 1.5);
    expect(f.y).toBeCloseTo(SLED.deck, 1);
    expect(jumpOnto(sim, () => sim.feet.z < 0 && sim.feet.y > SLED.top)).toBeCloseTo(SLED.top, 1);
    expect(sim.player.grounded).toBe(true);
  });
});
