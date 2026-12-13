import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { addCollisionAt, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Destroços que boiam na Maré (tools/blender/build-flotsam.py). A origem de cada peça fica na linha
 * d'água: o que está abaixo de y = 0 é o calado; o fundo (ponto mais baixo) é onde ela assenta no lodo.
 * A colisão é uma caixa só, do fundo ao topo (`colTop`); `half` = meias medidas da caixa em x, y e z.
 */
const PATH = modelPath('flotsam');
const PIECES: Record<string, { budget: number; draft: number; colTop: number; half: [number, number, number] }> = {
  'flotsam-barrel': { budget: 500, draft: 0.262, colTop: 0.302, half: [0.4, 0.282, 0.268] },
  'flotsam-raft': { budget: 900, draft: 0.058, colTop: 0.08, half: [1.0, 0.069, 0.55] },
  'flotsam-crate': { budget: 500, draft: 0.275, colTop: 0.35, half: [0.3, 0.312, 0.3] },
  'flotsam-float': { budget: 500, draft: 0.065, colTop: 0.301, half: [0.175, 0.183, 0.175] },
  'flotsam-plank': { budget: 500, draft: 0.044, colTop: 0.03, half: [0.8, 0.037, 0.15] },
};
/**
 * O que passa da caixa de colisão em planta: a ponta de corda da jangada, a corda com a rede da bóia e a
 * lasca solta na ponta quebrada da tábua.
 */
const SOFT: Record<string, number> = { 'flotsam-raft': 0.25, 'flotsam-float': 0.3, 'flotsam-plank': 0.07 };
const RAFT = PIECES['flotsam-raft'];
const LOW = -0.7; // lodo bem abaixo da jangada: a borda fica 0,78 m acima dos pés (mais que um degrau)

describe('arquivo dos destroços (gerado por tools/blender/build-flotsam.py)', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem as cinco peças, cada uma com a malha e a colisão, na origem e sem mais nada', () => {
    const expected = Object.keys(PIECES).flatMap((p) => [p, `${p}_col`]);
    expect([...names].sort()).toEqual(expected.sort());
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
      expect(node.rotation, node.name).toBeUndefined();
      expect(node.children, `${node.name} sem filhos`).toBeUndefined();
    }
  });

  it.each(Object.keys(PIECES))('%s: no orçamento, colisão de uma caixa convexa, do fundo (calado) ao topo', (piece) => {
    const spec = PIECES[piece];
    expect(triangleCount(glb, piece)).toBeLessThanOrEqual(spec.budget);
    expect(triangleCount(glb, piece)).toBeGreaterThan(60);
    expect(triangleCount(glb, `${piece}_col`)).toBe(12);
    expect(collisionSolids(glb, piece)).toEqual({ hulls: 1, looseTriangles: 0 });

    const col = bounds(glb, `${piece}_col`);
    expect(col.min[1], 'fundo da caixa = -calado').toBeCloseTo(-spec.draft, 2);
    expect(col.max[1], 'topo da caixa').toBeCloseTo(spec.colTop, 2);
    for (const k of [0, 1, 2]) expect((col.max[k] - col.min[k]) / 2, `meia medida ${'xyz'[k]}`).toBeCloseTo(spec.half[k], 2);
    expect((col.min[0] + col.max[0]) / 2, 'centrada em x').toBeCloseTo(0, 2);
    expect((col.min[2] + col.max[2]) / 2, 'centrada em z').toBeCloseTo(0, 2);

    // A malha: cruza a linha d'água, o fundo dela é o da caixa (é onde assenta no lodo) e o topo passa
    // da caixa só por cordas, nós e pregos (até 5 cm)
    const vis = bounds(glb, piece);
    expect(vis.min[1]).toBeLessThan(-0.03);
    expect(vis.max[1]).toBeGreaterThan(0.02);
    expect(vis.min[1], 'fundo da malha').toBeCloseTo(col.min[1], 2);
    expect(vis.max[1]).toBeGreaterThan(col.max[1] - 0.015);
    expect(vis.max[1]).toBeLessThan(col.max[1] + 0.05);
    const soft = SOFT[piece] ?? 0.035;
    for (const k of [0, 2]) {
      expect(vis.min[k], `malha dentro da caixa em ${'xyz'[k]}`).toBeGreaterThan(col.min[k] - soft);
      expect(vis.max[k], `malha dentro da caixa em ${'xyz'[k]}`).toBeLessThan(col.max[k] + soft);
    }
  });

  it('as medidas são as pedidas: barril de ~0,55 x 0,8 m, jangada de 2,0 x 1,1 m com topo a +0,08, caixote de 0,6 m, bóia de 0,35 m, tábua de 1,6 x 0,3 m', () => {
    const size = (node: string) => {
      const b = bounds(glb, node);
      return b.max.map((v, k) => v - b.min[k]);
    };
    const barrel = size('flotsam-barrel_col');
    expect(barrel[0]).toBeCloseTo(0.8, 1);
    expect(barrel[1]).toBeGreaterThan(0.53);
    expect(barrel[1]).toBeLessThan(0.6);
    const raft = size('flotsam-raft_col');
    expect(raft[0]).toBeCloseTo(2.0, 2);
    expect(raft[2]).toBeCloseTo(1.1, 2);
    expect(raft[1]).toBeLessThan(0.15); // tábuas e travessas: ~0,12 m, mais as amarrações por baixo
    const crate = size('flotsam-crate_col');
    expect(crate[0]).toBeCloseTo(0.6, 2);
    expect(crate[2]).toBeCloseTo(0.6, 2);
    expect(size('flotsam-float_col')[0]).toBeCloseTo(0.35, 2);
    const plank = size('flotsam-plank_col');
    expect(plank[0]).toBeCloseTo(1.6, 2);
    expect(plank[2]).toBeCloseTo(0.3, 2);
    // meio afundado: o eixo do barril fica perto da linha d'água
    const b = bounds(glb, 'flotsam-barrel_col');
    expect(Math.abs((b.min[1] + b.max[1]) / 2)).toBeLessThan(0.05);
  });

  it('só usa os materiais compartilhados, com a cor de vértice (oclusão e faixa da água), sem textura dentro', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    for (const piece of Object.keys(PIECES)) {
      const node = glb.json.nodes.find((n: any) => n.name === piece);
      for (const p of glb.json.meshes[node.mesh].primitives) expect(p.attributes.COLOR_0, piece).toBeDefined();
    }
    expect(glb.bytes).toBeLessThan(400 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(150 * 1024);
  });
});

describe('jangada no jogo (fixa sobre um lodo baixo)', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await PlayerSim.create({
      level: (physics) => {
        physics.addFixedBox(new THREE.Vector3(80, 1, 80), new THREE.Vector3(0, LOW - 0.5, 0));
        addCollisionAt(physics, readGlb(PATH), 'flotsam-raft', 0, 0, 0, 0);
        return { spawn: new THREE.Vector3(0, LOW, 8), sync: () => {} };
      },
    });
    sim.step(1 / 60);
  });

  const where = (): string => `em ${sim.feet.x.toFixed(2)}, ${sim.feet.y.toFixed(2)}, ${sim.feet.z.toFixed(2)}`;

  /** Anda até (x, z) no nível em que está. Devolve se chegou. */
  function runTo(x: number, z: number, seconds = 4): boolean {
    for (let i = 0; i < seconds * 60; i++) {
      const dx = x - sim.feet.x;
      const dz = z - sim.feet.z;
      const d = Math.hypot(dx, dz);
      if (d < 0.12) {
        sim.move(0, 0);
        return true;
      }
      sim.move(dx / d, -dz / d);
      sim.step(1 / 60);
    }
    sim.move(0, 0);
    return false;
  }

  it('andando, ela esbarra na borda e não sobe (0,78 m é mais que um degrau)', () => {
    sim.placeAt(0.3, 3, LOW);
    sim.move(0, 1);
    sim.step(2.5);
    expect(sim.feet.y, where()).toBeLessThan(LOW + 0.1);
    expect(sim.feet.z, where()).toBeGreaterThan(RAFT.half[2]);
    expect(sim.feet.z, where()).toBeLessThan(RAFT.half[2] + 0.6); // chegou até a jangada
  });

  it.each([
    ['pelo lado comprido', 0.3, 3.5, 0, 1],
    ['pela ponta', 3.5, -0.2, -1, 0],
  ] as const)('pula para cima da jangada (%s), fica em pé no topo e anda até os cantos', (_way, x, z, mx, my) => {
    sim.placeAt(x, z, LOW);
    sim.move(mx, my);
    // corre até ~0,9 m da borda e pula
    const gap = (): number => (my ? sim.feet.z - RAFT.half[2] : sim.feet.x - RAFT.half[0]);
    for (let i = 0; i < 300 && gap() > 0.9; i++) sim.step(1 / 60);
    sim.press('jump');
    // no ar, passando da borda, puxa o controle para o meio da jangada (senão ela atravessa os 1,1 m
    // dela no pulo), como quem mira o pouso
    const over = (): boolean => Math.abs(sim.feet.x) < RAFT.half[0] - 0.2 && Math.abs(sim.feet.z) < RAFT.half[2] - 0.1;
    let peak = -Infinity;
    for (let i = 0; i < 120 && !(sim.player.grounded && i > 10); i++) {
      if (over()) {
        const d = Math.hypot(sim.feet.x, sim.feet.z);
        if (d > 0.05) sim.move(-sim.feet.x / d, sim.feet.z / d);
        else sim.move(0, 0);
      }
      sim.step(1 / 60);
      peak = Math.max(peak, sim.feet.y);
    }
    sim.move(0, 0);
    sim.step(0.3);
    expect(peak).toBeGreaterThan(RAFT.colTop + 0.1);
    sim.step(0.6);
    expect(sim.player.state, where()).toBe('move');
    expect(sim.player.grounded, where()).toBe(true);
    expect(sim.feet.y, where()).toBeCloseTo(RAFT.colTop, 1);
    expect(Math.abs(sim.feet.x)).toBeLessThan(RAFT.half[0]);
    expect(Math.abs(sim.feet.z)).toBeLessThan(RAFT.half[2]);
    // anda pelo topo até perto dos quatro cantos, sempre na altura das tábuas
    sim.onStep = () => expect(sim.feet.y, where()).toBeCloseTo(RAFT.colTop, 1);
    try {
      for (const [cx, cz] of [[0.7, 0.3], [-0.7, 0.3], [-0.7, -0.3], [0.7, -0.3], [0, 0]]) {
        sim.input.walk = true;
        expect(runTo(cx, cz), `até (${cx}, ${cz}), ${where()}`).toBe(true);
      }
    } finally {
      sim.onStep = null;
      sim.input.walk = false;
    }
  });
});
