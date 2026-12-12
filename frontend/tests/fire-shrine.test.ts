import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Santuário da montanha de Homura (tools/blender/build-fire-shrine.py): salão sobre o embasamento
 * de pedra de lava, telhado nagare por cima da escadaria e o braseiro na frente. Substitui o
 * shrine-hall no terreno do santuário (torii em z = +9,7, lanternas em z = +7,3): nada passa de
 * z = +5,2. As medidas abaixo são as do script.
 */
const PATH = modelPath('fire-shrine');
const PIECE = 'fire-shrine';
const BUDGET = 13000;
const FLOOR = 1.4; // topo do embasamento = piso da varanda
const BODY = { halfX: 3.6, front: -0.8, back: -4.8 };
const PODIUM = { halfX: 5.0, front: 1.1, back: -8.2 };
const RIDGE = { z: -2.8, y: 5.62 };
const BACK_EAVE_Z = -6.0; // borda do beiral de trás (aba de colisão de 0,6 m)
const RAILING_Z = 0.95; // guarda-corpo da frente, dos dois lados da escada
const BOX = { halfX: 0.6, front: -0.2 }; // caixa de oferendas
const BRAZIER = { halfX: 1.13, back: 3.79, front: 4.85, top: 0.66 };
const RADIUS = 0.35; // raio da cápsula da Nagi

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? from - hit.timeOfImpact : NaN;
}

/** Chão plano + a colisão da peça na origem. */
function yard() {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), PIECE);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

describe.skipIf(!glbExists(PATH))('arquivo do santuário da montanha', () => {
  const glb = readGlb(PATH);

  it('tem a peça com malha, detalhe e colisão, tudo na origem', () => {
    const names = nodeNames(glb);
    expect(names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'))).toEqual([PIECE]);
    expect(names).toContain(`${PIECE}_col`);
    expect(names).toContain(`${PIECE}_detail`);
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it('dentro do orçamento, com colisão convexa e simples e a base no chão', () => {
    expect(triangleCount(glb, PIECE) + triangleCount(glb, `${PIECE}_detail`)).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, PIECE)).toBeGreaterThan(8);
    expect(triangleCount(glb, `${PIECE}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, PIECE);
    expect(solids.hulls).toBeGreaterThan(0);
    expect(solids.looseTriangles).toBe(0);
    for (const node of [PIECE, `${PIECE}_detail`, `${PIECE}_col`]) {
      expect(bounds(glb, node).min[1], `${node}: nada abaixo do chão`).toBeGreaterThan(-0.02);
    }
    const box = bounds(glb, PIECE);
    expect(box.min[1]).toBeLessThan(0.05);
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
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(400 * 1024);
  });

  it('cabe no terreno do santuário: nenhum vértice passa de z = +5,2 (lanternas em +7,3, torii em +9,7)', () => {
    for (const node of [PIECE, `${PIECE}_detail`, `${PIECE}_col`]) {
      const box = bounds(glb, node);
      expect(box.max[2], `${node}: frente`).toBeLessThanOrEqual(5.2);
      expect(box.min[2], `${node}: fundos`).toBeGreaterThanOrEqual(-10);
      expect(Math.max(-box.min[0], box.max[0]), `${node}: lados`).toBeLessThanOrEqual(9);
    }
    // e é um marco: mais de 6 m de altura, com o embasamento de 1,4 m
    expect(bounds(glb, PIECE).max[1]).toBeGreaterThan(6);
    expect(bounds(glb, `${PIECE}_col`).max[1]).toBeCloseTo(RIDGE.y, 1);
  });
});

describe.skipIf(!glbExists(PATH))('santuário da montanha no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard();
    sim.step(1 / 60);
  });

  it('o embasamento é plano em cima, na altura da varanda, e a escadaria desce até o chão', () => {
    sim.placeAt(0, 20);
    expect(topAt(sim, 0, -7.5, 3.3)).toBeCloseTo(FLOOR, 2); // terraço de trás (debaixo do beiral)
    expect(topAt(sim, 4.3, -3, 3.3)).toBeCloseTo(FLOOR, 2); // varanda do lado
    expect(topAt(sim, 0, PODIUM.front + 0.85, 3.3)).toBeCloseTo(FLOOR / 2, 1); // meio da escada
    expect(topAt(sim, 0, PODIUM.front + 1.75, 3)).toBeLessThan(0.05); // pé da escada
  });

  it('sobe a escadaria andando até a varanda e para na caixa de oferendas', () => {
    sim.placeAt(0, 3.2);
    sim.move(0, 1);
    for (let i = 0; i < 60 * 4; i++) {
      sim.step(1 / 60);
      expect(sim.player.state, 'andando, sem pular nem se pendurar').toBe('move');
    }
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    expect(sim.feet.z).toBeGreaterThan(BOX.front + RADIUS - 0.05);
    expect(sim.feet.z).toBeLessThan(BOX.front + RADIUS + 0.2);
    expect(sim.feet.x).toBeCloseTo(0, 1);
  });

  it.each([1.0, -1.0, 2.55, -2.55])('as portas seguram (x = %s)', (x) => {
    sim.placeAt(x, 0.3, FLOOR);
    sim.move(0, 1);
    sim.step(2.5);
    expect(sim.feet.z).toBeGreaterThan(BODY.front + RADIUS - 0.05);
    expect(sim.feet.z).toBeLessThan(BODY.front + RADIUS + 0.2);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
  });

  it('anda na varanda de ponta a ponta, debaixo do alpendre, sem nada no caminho', () => {
    const z = 0.3;
    sim.placeAt(4.3, z, FLOOR);
    sim.move(-1, 0);
    for (let i = 0; i < 900 && sim.feet.x > -4.3; i++) {
      sim.step(1 / 60);
      expect(sim.player.grounded, `no piso em x = ${sim.feet.x.toFixed(2)}`).toBe(true);
      expect(Math.abs(sim.feet.y - FLOOR), `altura em x = ${sim.feet.x.toFixed(2)}`).toBeLessThan(0.06);
    }
    expect(sim.feet.x).toBeLessThan(-4.25);
    expect(Math.abs(sim.feet.z - z)).toBeLessThan(0.15);
    sim.move(1, 0);
    sim.input.sprint = true;
    for (let i = 0; i < 900 && sim.feet.x < 4.3; i++) sim.step(1 / 60);
    sim.input.sprint = false;
    expect(sim.feet.x).toBeGreaterThan(4.25);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
  });

  it('nada de colisão acima da varanda e da escadaria abaixo de 1,95 m (a cabeça passa)', () => {
    sim.placeAt(0, 20);
    for (const x of [-4.4, -3, -1.5, 0, 1.5, 3, 4.4]) {
      for (const z of [-0.1, 0.3, 0.6]) expect(topAt(sim, x, z, FLOOR + 1.95), `x = ${x}, z = ${z}`).toBeCloseTo(FLOOR, 2);
    }
    for (const [z, y] of [
      [PODIUM.front + 0.1, FLOOR],
      [PODIUM.front + 0.6, 0.95],
      [PODIUM.front + 1.2, 0.45],
    ]) {
      expect(topAt(sim, 0.5, z, y + 1.95), `escada em z = ${z}`).toBeLessThan(y + 0.2);
    }
  });

  it('o guarda-corpo da frente segura (ela não cai da varanda ao lado da escada)', () => {
    for (const x of [2.5, -2.5, 4.3]) {
      sim.placeAt(x, 0.3, FLOOR);
      sim.move(0, -1);
      sim.step(2);
      expect(sim.feet.z).toBeLessThan(RAILING_Z - 0.06 - RADIUS + 0.05);
      expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    }
  });

  it('dá a volta pela varanda do lado até o terraço de trás', () => {
    sim.placeAt(4.15, 0.3, FLOOR);
    sim.move(0, 1);
    for (let i = 0; i < 900 && sim.feet.z > -7.4; i++) {
      sim.step(1 / 60);
      expect(Math.abs(sim.feet.y - FLOOR), `altura em z = ${sim.feet.z.toFixed(2)}`).toBeLessThan(0.06);
    }
    expect(sim.feet.z).toBeLessThan(-7.35);
    expect(sim.feet.x).toBeCloseTo(4.15, 1);
  });

  it('a aba do beiral de trás fica ao alcance do pulo do terraço e acima da cabeça de quem anda nele', () => {
    sim.placeAt(0, 20);
    const lip = topAt(sim, 1, BACK_EAVE_Z + 0.3);
    expect(lip - FLOOR).toBeGreaterThan(2.3);
    expect(lip - FLOOR).toBeLessThanOrEqual(3.0);
    expect(lip - 0.45).toBeGreaterThan(FLOOR + 1.8);
  });

  it('do terraço, se pendura no beiral de trás, sobe, anda até a cumeeira e desce pela água da frente', () => {
    sim.placeAt(0.5, PODIUM.back + 0.25, FLOOR);
    sim.move(0, -1);
    for (let i = 0; i < 300 && sim.feet.z < BACK_EAVE_Z - 1.1; i++) sim.step(1 / 60);
    sim.press('jump');
    for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
    expect(sim.player.state, 'pendurada no beiral').toBe('hang');
    sim.move(0, 0);
    sim.press('jump');
    sim.step(0.9);
    expect(sim.player.state, 'em cima do beiral').toBe('move');
    const lip = sim.feet.y;
    expect(lip - FLOOR).toBeGreaterThan(2.3);
    // sobe a água de trás até a cumeeira
    sim.move(0, -1);
    let top = lip;
    for (let i = 0; i < 700 && sim.feet.z < RIDGE.z; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(sim.feet.z).toBeGreaterThan(RIDGE.z - 0.05);
    expect(top).toBeGreaterThan(RIDGE.y - 0.15);
    // e desce a água comprida da frente até sobre a varanda, sem cair por ela
    for (let i = 0; i < 700 && sim.feet.z < 0.5; i++) {
      sim.step(1 / 60);
      expect(sim.player.grounded, `no telhado em z = ${sim.feet.z.toFixed(2)}`).toBe(true);
    }
    expect(sim.feet.z).toBeGreaterThan(0.45);
    expect(sim.feet.y).toBeGreaterThan(FLOOR + 2.2);
  });

  it.each([
    ['frente', 0, 8, 0, 1],
    ['lado direito', 4, 4.3, -1, 0],
    ['lado esquerdo', -4, 4.3, 1, 0],
    ['de trás, vindo da escada', 0.4, 3.0, 0, -1],
  ] as const)('o braseiro tem colisão (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    const f = sim.feet;
    const inside = Math.abs(f.x) < BRAZIER.halfX + RADIUS - 0.06 && f.z > BRAZIER.back - RADIUS + 0.06 && f.z < BRAZIER.front + RADIUS - 0.06;
    expect(inside, `parou em ${f.x.toFixed(2)}, ${f.z.toFixed(2)}`).toBe(false);
    expect(f.y).toBeLessThan(0.05);
    // chegou até ele
    expect(Math.abs(f.x)).toBeLessThan(BRAZIER.halfX + RADIUS + 0.2);
    expect(f.z).toBeGreaterThan(BRAZIER.back - RADIUS - 0.2);
    expect(f.z).toBeLessThan(BRAZIER.front + RADIUS + 0.2);
  });

  it('pulando, ela passa por cima do braseiro ou para em cima dele, nunca através', () => {
    for (const [jumpAt, stopAfter] of [
      [1.0, 0.25],
      [0.6, 0.3],
      [1.0, 2],
    ]) {
      sim.placeAt(0, 7);
      sim.move(0, 1);
      for (let i = 0; i < 300 && sim.feet.z > BRAZIER.front + jumpAt; i++) sim.step(1 / 60);
      sim.press('jump');
      for (let i = 0; i < 60 * 2.5; i++) {
        if (i === Math.round(stopAfter * 60)) sim.move(0, 0);
        sim.step(1 / 60);
        const f = sim.feet;
        const over = Math.abs(f.x) < BRAZIER.halfX && f.z > BRAZIER.back && f.z < BRAZIER.front;
        if (over) expect(f.y, `pés sobre o braseiro em z = ${f.z.toFixed(2)}`).toBeGreaterThan(BRAZIER.top - 0.05);
      }
      // parou no chão, em cima da borda (0,66 m) ou, correndo sem parar, seguiu escada acima até a varanda
      const y = sim.feet.y;
      expect(y < 0.15 || Math.abs(y - BRAZIER.top) < 0.05 || Math.abs(y - FLOOR) < 0.05, `pés em ${y.toFixed(2)}, z = ${sim.feet.z.toFixed(2)}`).toBe(true);
    }
  });

  it.each([
    ['direita', 8, -3, -1, 0],
    ['esquerda', -8, -5, 1, 0],
    ['fundos', 1, -12, 0, -1],
  ] as const)('a parede do embasamento segura quem anda no chão (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    expect(sim.feet.y).toBeLessThan(0.05);
    expect(Math.abs(sim.feet.x) > PODIUM.halfX + RADIUS - 0.06 || sim.feet.z < PODIUM.back - RADIUS + 0.06).toBe(true);
  });
});
