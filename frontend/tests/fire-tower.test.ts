import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Torre de incêndio (hinomi-yagura) e espantalho do Sítio do Poente: tools/blender/build-fire-tower.py.
 * As medidas abaixo são as do script.
 */
const PATH = modelPath('fire-tower');
const PIECES = ['fire-tower', 'scarecrow'];
const BUDGET = 8000;
const L1 = 2.5;
const L2 = 5.0;
const DECK = 7.5;
const DECK_HALF = 1.22;
/** z da borda da frente de cada piso: a face de fora do lance da escada que chega nele. */
const EDGE: Record<number, number> = { 0: 1.42, [L1]: 1.2, [L2]: 1.09 };
/** z da borda onde o lance que sai do nível y chega (e da face de fora desse lance). */
const edgeZ = (y: number) => EDGE[y];

/** Chão plano + a colisão da peça. */
function yard(piece: string) {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), piece);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

describe.skipIf(!glbExists(PATH))('arquivo da torre de incêndio', () => {
  it('tem as duas peças, cada uma com malha, colisão e detalhe na origem', () => {
    const glb = readGlb(PATH);
    const names = nodeNames(glb);
    expect(names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail')).sort()).toEqual([...PIECES].sort());
    for (const piece of PIECES) {
      expect(names).toContain(`${piece}_col`);
      expect(names).toContain(`${piece}_detail`);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it.each(PIECES)('%s: dentro do orçamento, colisão simples e convexa, origem no chão e dentro da planta', (piece) => {
    const glb = readGlb(PATH);
    expect(triangleCount(glb, piece) + triangleCount(glb, `${piece}_detail`)).toBeLessThanOrEqual(BUDGET);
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

  it('a torre é esguia e alta (de 10 a 11 m) e o espantalho tem uns 1,9 m', () => {
    const glb = readGlb(PATH);
    const tower = bounds(glb, 'fire-tower');
    expect(tower.max[1]).toBeGreaterThanOrEqual(10);
    expect(tower.max[1]).toBeLessThanOrEqual(11);
    const col = bounds(glb, 'fire-tower_col');
    expect(col.max[0] - col.min[0]).toBeLessThan(3.2); // planta de ~2,6 m + os balanços
    const crow = bounds(glb, 'scarecrow');
    expect(crow.max[1]).toBeGreaterThan(1.8);
    expect(crow.max[1]).toBeLessThan(2.0);
    // Colisão do espantalho: só um poste fino
    const post = bounds(glb, 'scarecrow_col');
    expect(post.max[0] - post.min[0]).toBeLessThan(0.2);
    expect(post.max[2] - post.min[2]).toBeLessThan(0.2);
    expect(collisionSolids(glb, 'scarecrow').hulls).toBe(1);
  });

  it('só usa os materiais compartilhados, sem textura dentro do arquivo, e é leve', () => {
    const glb = readGlb(PATH);
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });
});

describe.skipIf(!glbExists(PATH))('torre de incêndio no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('fire-tower');
    sim.step(1 / 60);
  });

  /** Empurra contra a escada (para -z), pula, pendura na borda e sobe. Devolve a altura dos pés no fim. */
  function hop(): number {
    sim.move(0, 1);
    sim.press('jump');
    for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
    expect(sim.player.state).toBe('hang');
    sim.move(0, 0);
    sim.press('jump');
    sim.step(1.0);
    return sim.feet.y;
  }

  /** Anda devagar até (x, z), no nível em que está. */
  function walkTo(x: number, z: number): void {
    sim.input.walk = true;
    for (let i = 0; i < 300; i++) {
      const dx = x - sim.feet.x;
      const dz = z - sim.feet.z;
      const d = Math.hypot(dx, dz);
      if (d < 0.08) break;
      sim.move(dx / d, -dz / d);
      sim.step(1 / 60);
    }
    sim.input.walk = false;
    sim.move(0, 0);
    sim.step(0.3);
    expect(Math.hypot(x - sim.feet.x, z - sim.feet.z), `chegou a (${x}, ${z})`).toBeLessThan(0.2);
  }

  /** Do chão, diante do lance 1 (deslocada `dx` do meio da escada), até a plataforma. */
  function climbToDeck(dx = 0): void {
    sim.placeAt(0.69 + dx, edgeZ(0) + 0.75);
    expect(sim.feet.y).toBeCloseTo(0, 1);
    expect(hop()).toBeCloseTo(L1, 1); // lance 1: chão -> piso 1
    expect(sim.feet.z).toBeLessThan(edgeZ(0)); // está em cima do piso, atrás da borda
    walkTo(0.02, edgeZ(0) - 0.5); // pelo meio da face da frente, entre os dois lances...
    walkTo(0.02, edgeZ(L1) + 0.45); // ...sai para a sacada 1
    walkTo(-0.68 + dx, edgeZ(L1) + 0.45);
    expect(sim.feet.y).toBeCloseTo(L1, 1);
    expect(hop()).toBeCloseTo(L2, 1); // lance 2: sacada 1 -> piso 2
    walkTo(-0.05, edgeZ(L1) - 0.5);
    walkTo(-0.05, edgeZ(L2) + 0.45); // sacada 2
    walkTo(0.62 + dx, edgeZ(L2) + 0.45);
    expect(sim.feet.y).toBeCloseTo(L2, 1);
    expect(hop()).toBeCloseTo(DECK, 1); // lance 3: sacada 2 -> plataforma
  }

  it.each([-0.1, 0, 0.1])('sobe do chão até a plataforma pelos três lances da escada (desvio de %s m)', (dx) => {
    climbToDeck(dx);
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
    expect(Math.abs(sim.feet.x)).toBeLessThan(DECK_HALF);
    expect(sim.feet.z).toBeLessThan(edgeZ(L2));
    expect(sim.feet.z).toBeGreaterThan(-DECK_HALF);
  });

  it('na plataforma fica de pé sem bater a cabeça: 2 m livres até o telhadinho, que tem colisão', () => {
    // Raio para cima a partir do piso, no meio e perto dos quatro cantos (a Nagi está longe, no chão)
    sim.placeAt(0, 30);
    for (const [x, z] of [[0, 0], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]]) {
      const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: DECK + 0.05, z }, { x: 0, y: 1, z: 0 }), 20, true);
      expect(hit, `telhado sobre (${x}, ${z})`).not.toBeNull();
      expect(hit!.timeOfImpact).toBeGreaterThan(2.0);
      expect(hit!.timeOfImpact).toBeLessThan(3.4);
    }
    climbToDeck();
    walkTo(0, 0);
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
    expect(sim.player.collider.halfHeight()).toBeGreaterThan(0.5); // em pé, não agachada
    // Pula no lugar: o telhado segura e ela volta para a plataforma
    sim.press('jump');
    let top = sim.feet.y;
    for (let i = 0; i < 120; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
    }
    expect(top).toBeGreaterThan(DECK + 0.3);
    expect(top + 1.8).toBeLessThan(10.7); // não atravessa o telhado (cumeeira a 10,64 m)
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
  });

  it.each([
    ['esquerda', -1, 0, 0, -0.3],
    ['direita', 1, 0, 0, -0.3],
    ['trás', 0, 1, 0, 0],
    ['frente, à esquerda da escada', 0, -1, -0.65, 0],
  ] as const)('o guarda-corpo da plataforma segura (%s)', (_name, mx, my, x, z) => {
    climbToDeck();
    walkTo(x, z);
    sim.move(mx, my);
    sim.step(2);
    sim.move(0, 0);
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
    expect(Math.abs(sim.feet.x)).toBeLessThan(DECK_HALF);
    expect(sim.feet.z).toBeGreaterThan(-DECK_HALF);
    expect(sim.feet.z).toBeLessThan(edgeZ(L2));
  });

  it('o vão do guarda-corpo é só a chegada da escada: por ali ela desce para a sacada 2', () => {
    climbToDeck();
    sim.move(0, -1);
    sim.step(1.2);
    sim.move(0, 0);
    sim.step(1.5);
    expect(sim.feet.z).toBeGreaterThan(edgeZ(L2));
    expect(sim.feet.y).toBeLessThan(DECK - 1);
  });

  it.each([
    ['direita', 6, 0, -1, 0],
    ['esquerda', -6, 0, 1, 0],
    ['frente', -0.2, 6, 0, 1],
    ['trás', 0, -6, 0, -1],
  ] as const)('a base é fechada pelas cruzetas: não se passa por baixo (vindo da %s)', (_name, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3.5);
    sim.move(0, 0);
    expect(Math.max(Math.abs(sim.feet.x), Math.abs(sim.feet.z))).toBeGreaterThan(1.3);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it.each([
    ['lance 1, no chão', 0.7, 0, edgeZ(0)],
    ['lance 2, na sacada 1', -0.68, L1, edgeZ(L1)],
    ['lance 3, na sacada 2', 0.64, L2, edgeZ(L2)],
  ] as const)('a escada é sólida: andando contra ela, a Nagi para (%s)', (_name, x, y, edge) => {
    sim.placeAt(x, edge + 0.6, y);
    expect(sim.feet.y).toBeCloseTo(y, 1);
    sim.input.walk = true;
    sim.move(0, 1);
    sim.step(1.5);
    sim.input.walk = false;
    sim.move(0, 0);
    expect(sim.feet.y).toBeCloseTo(y, 1);
    expect(sim.feet.z).toBeGreaterThan(edge + 0.3); // encostada na face de fora da escada
    expect(sim.feet.z).toBeLessThan(edge + 0.45);
  });

  it('as sacadas ficam onde se vê: fora delas, na mesma face, ela cai', () => {
    // Sacada 1 só existe à esquerda do lance 1; sacada 2 só à direita do lance 2
    sim.placeAt(-0.6, edgeZ(L1) + 0.45, L1);
    expect(sim.feet.y).toBeCloseTo(L1, 1);
    sim.placeAt(0.95, edgeZ(0) + 0.5, L1);
    sim.step(1);
    expect(sim.feet.y).toBeLessThan(0.1);
    sim.placeAt(0.6, edgeZ(L2) + 0.45, L2);
    expect(sim.feet.y).toBeCloseTo(L2, 1);
    sim.placeAt(-0.8, edgeZ(L1) + 0.6, L2);
    sim.step(1);
    expect(sim.feet.y).toBeCloseTo(L1, 1); // cai na sacada 1, logo abaixo
  });
});

describe.skipIf(!glbExists(PATH))('espantalho no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('scarecrow');
    sim.step(1 / 60);
  });

  it('o poste segura quem vem de frente', () => {
    sim.placeAt(0, 3);
    sim.input.walk = true;
    sim.move(0, 1);
    sim.step(4);
    sim.input.walk = false;
    sim.move(0, 0);
    expect(sim.feet.z).toBeGreaterThan(0.3);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('é só um poste fino: passa-se rente a ele, por baixo dos braços', () => {
    sim.placeAt(0.5, 3);
    sim.move(0, 1);
    sim.step(2);
    sim.move(0, 0);
    expect(sim.feet.z).toBeLessThan(-2);
    expect(Math.abs(sim.feet.x - 0.5)).toBeLessThan(0.15);
  });
});
