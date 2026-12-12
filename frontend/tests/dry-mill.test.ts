import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Moinho seco de Iwane (tools/blender/build-dry-mill.py): casa de pedra seca e tábua com a roda
 * d'água parada no lado +x, numa calha seca.
 */
const PATH = modelPath('dry-mill');
const PIECE = 'dry-mill';
const BUDGET = 8000;
const X1 = 2.75; // linha das paredes de tábua
const Z1 = 2.3;
const XI = X1 - 0.32; // face de dentro da pedra
const ZI = Z1 - 0.32;
const ZO = Z1 + 0.15; // face de fora da pedra
const EAVE_Z = Z1 + 0.75; // borda do beiral (frente e fundos)
const DOOR = [-0.6 + 0.14, 0.9 - 0.14]; // vão livre da porta (entre as ombreiras)
const MILL_X0 = 0.12; // começo do bloco das mós (x)
const WZ = -0.3; // eixo da roda (z)
const WR = 2.0;
const WHEEL_X = [3.35, 3.95];
const TROUGH_X = 3.7; // meio do corredor da calha

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? from - hit.timeOfImpact : NaN;
}

function yard() {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), PIECE);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

/** Anda na direção (mx, my) até `done()` ou até `seconds` passarem. */
function walkUntil(sim: PlayerSim, mx: number, my: number, done: () => boolean, seconds = 8): void {
  sim.move(mx, my);
  for (let i = 0; i < seconds * 60 && !done(); i++) sim.step(1 / 60);
  sim.move(0, 0);
}

/** Do chão, corre contra o beiral (frente ou fundos), pula a 1,2 m da borda, pendura e sobe. */
function climbEave(sim: PlayerSim, sign: number, x: number): number {
  sim.placeAt(x, sign * (EAVE_Z + 5));
  sim.move(0, sign);
  for (let i = 0; i < 600 && sim.feet.z * sign > EAVE_Z + 1.2; i++) sim.step(1 / 60);
  sim.press('jump');
  for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  expect(sim.player.state, 'pendurada no beiral').toBe('hang');
  sim.move(0, 0);
  sim.press('jump');
  sim.step(0.9);
  expect(sim.player.state, 'em cima do beiral').toBe('move');
  return sim.feet.y;
}

describe('arquivo do moinho seco', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem a peça, a colisão e o detalhe, todos na origem', () => {
    expect(names.sort()).toEqual([PIECE, `${PIECE}_col`, `${PIECE}_detail`]);
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it('dentro do orçamento, com colisão convexa e simples; só a roda desce abaixo do chão', () => {
    const total = triangleCount(glb, PIECE) + triangleCount(glb, `${PIECE}_detail`);
    expect(total).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, `${PIECE}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, PIECE);
    expect(solids.hulls).toBeGreaterThan(5);
    expect(solids.looseTriangles).toBe(0);
    const box = bounds(glb, PIECE);
    // a roda desce ~0,5 m abaixo da poeira da calha
    expect(box.min[1]).toBeGreaterThan(-0.65);
    expect(box.min[1]).toBeLessThan(-0.4);
    const col = bounds(glb, `${PIECE}_col`);
    expect(col.min[1]).toBeGreaterThan(-0.02);
    expect(col.min[1]).toBeLessThan(0.05);
    // origem no meio da casa; casa + roda cabem em ±6,5 x ±5 m (terreno de meias medidas 7 x 6)
    for (const b of [box, col]) {
      expect(b.min[0]).toBeGreaterThan(-6.5);
      expect(b.max[0]).toBeLessThan(6.5);
      expect(b.min[2]).toBeGreaterThan(-5);
      expect(b.max[2]).toBeLessThan(5);
    }
    expect(box.min[0]).toBeLessThan(-X1);
    expect(box.max[0]).toBeGreaterThan(WHEEL_X[1]); // a roda fica no lado +x
    expect(box.max[1]).toBeGreaterThan(4.0);
    expect(box.max[1]).toBeLessThan(5.0);
  });

  it('só usa os materiais compartilhados (com a pedra seca de Iwane), sem textura dentro, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    const used = glb.json.materials.map((m: any) => m.name as string);
    for (const m of used) expect(allowed, m).toContain(m);
    expect(used).toContain('arch-drystone');
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });
});

describe('moinho seco no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard();
    sim.placeAt(0, 20);
    lip = topAt(sim, -1.5, EAVE_Z - 0.3);
  });

  it('entra pela porta aberta e anda pela sala até o fundo', () => {
    const mid = (DOOR[0] + DOOR[1]) / 2;
    sim.placeAt(mid, 7);
    walkUntil(sim, 0, 1, () => sim.feet.z < 0.85);
    expect(sim.feet.z, 'passou da porta').toBeLessThan(ZI - 0.4);
    expect(Math.abs(sim.feet.x - mid)).toBeLessThan(0.15); // em linha reta: o vão é livre
    // desvia das mós para a esquerda e vai até a parede do fundo
    walkUntil(sim, -1, 0, () => sim.feet.x < -1.2);
    walkUntil(sim, 0, 1, () => false, 3);
    const f = sim.feet;
    expect(f.z).toBeLessThan(-ZI + 0.45);
    expect(f.z).toBeGreaterThan(-ZI);
    expect(Math.abs(f.x)).toBeLessThan(XI);
    expect(f.y).toBeLessThan(0.1);
    // e sai de novo pela porta (volta pela esquerda das mós)
    walkUntil(sim, 0, -1, () => sim.feet.z > 1.0);
    walkUntil(sim, 1, 0, () => sim.feet.x > mid);
    walkUntil(sim, 0, -1, () => sim.feet.z > ZO + 1);
    expect(sim.feet.z).toBeGreaterThan(ZO + 1);
  });

  it('dentro da sala anda em pé, sem bater a cabeça (o teto de colisão fica acima de 2,3 m)', () => {
    sim.placeAt(0, 20);
    for (const [x, z] of [
      [-1.5, 0],
      [-1.5, -1.5],
      [0.2, 1.4],
      [-2.0, 1.5],
    ]) {
      expect(topAt(sim, x, z, 2.35), `chão livre em (${x}, ${z})`).toBeLessThan(0.05);
      expect(topAt(sim, x, z, 3.5), `teto em (${x}, ${z})`).toBeGreaterThan(2.3);
    }
  });

  it.each([
    ['esquerda', -1, 0, -XI],
    ['fundos', 0, 1, -ZI],
    ['frente', 0, -1, ZI],
  ] as const)('a parede segura por dentro (%s)', (_side, mx, my, wall) => {
    sim.placeAt(-1.6, 0.6);
    sim.move(mx, my);
    sim.step(3);
    const f = sim.feet;
    const pos = mx !== 0 ? f.x : f.z;
    expect(Math.abs(pos)).toBeLessThan(Math.abs(wall)); // não atravessou
    expect(Math.abs(pos)).toBeGreaterThan(Math.abs(wall) - 0.5); // chegou até ela
  });

  it('as mós e a engrenagem são sólidas', () => {
    sim.placeAt(-1.2, WZ);
    sim.move(1, 0);
    sim.step(3);
    expect(sim.feet.x).toBeLessThan(MILL_X0);
    expect(sim.feet.x).toBeGreaterThan(MILL_X0 - 0.5);
  });

  it.each([
    ['fundos', 0, -10, 0, -1],
    ['frente, pela mó encostada', -2.0, 10, 0, 1],
    ['frente, pela porta de correr aberta', 1.8, 10, 0, 1],
    ['lado esquerdo', -12, 0.5, 1, 0],
    ['lado da roda, na calha', 12, -1.8, -1, 0],
    ['lado da roda, no pilar do mancal', 12, WZ, -1, 0],
  ])('a parede segura a Nagi por fora (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(6);
    const f = sim.feet;
    expect(Math.abs(f.x) < XI && Math.abs(f.z) < ZI).toBe(false);
    expect(f.x).toBeLessThan(5.2);
    expect(f.x).toBeGreaterThan(-X1 - 0.8);
    expect(Math.abs(f.z)).toBeLessThan(ZO + 1.0);
    expect(f.x < WHEEL_X[0] - 0.3 || f.x > WHEEL_X[1] + 0.3 || Math.abs(f.z - WZ) > WR).toBe(true);
  });

  it.each([
    ['pela ponta da frente', 5, 0, 1, 1],
    ['pela ponta de trás', -6, 0, -1, -1],
  ] as const)('a roda é sólida: quem anda pela calha para nela (%s)', (_side, z0, mx, my, sign) => {
    sim.placeAt(TROUGH_X, z0);
    sim.move(mx, my);
    sim.step(5);
    const f = sim.feet;
    expect(Math.abs(f.x - TROUGH_X)).toBeLessThan(0.2); // dentro do corredor da calha
    expect((f.z - WZ) * sign).toBeGreaterThan(WR); // parou antes da roda
    expect((f.z - WZ) * sign).toBeLessThan(WR + 0.8); // mas chegou até ela
    expect(f.y).toBeLessThan(0.1);
  });

  it('a roda é sólida até o alto: um raio de cima bate nela', () => {
    sim.placeAt(0, 20);
    expect(topAt(sim, 3.65, WZ)).toBeGreaterThan(3.3);
    expect(topAt(sim, 3.65, WZ + 1.6)).toBeGreaterThan(2.0);
  });

  it('a aba do beiral fica ao alcance do pulo de quem está no chão', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
  });

  it.each([
    ['frente', 1, -1.8],
    ['frente, sobre a porta', 1, 0.15],
    ['fundos', -1, 0.0],
  ] as const)('do chão, pendura no beiral, sobe e anda até a cumeeira (%s)', (_side, sign, x) => {
    const top0 = climbEave(sim, sign, x);
    expect(top0).toBeCloseTo(lip, 1);
    sim.move(0, sign);
    let top = top0;
    for (let i = 0; i < 700 && sim.feet.z * sign > 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(sim.feet.z * sign).toBeLessThan(0.15);
    expect(top).toBeGreaterThan(lip + 1.0);
  });
});
