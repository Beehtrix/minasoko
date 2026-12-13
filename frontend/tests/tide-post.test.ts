import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, readMesh, triangleCount, type Glb } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Estaca de maré (tools/blender/build-tide-post.py). A origem da peça é o nível médio do mar
 * (y = 0), não o chão: o jogo a põe em y = 0 absoluto e as marcas ficam nas alturas da maré.
 * Medidas como no script.
 */
const PATH = modelPath('tide-post');
const PIECE = 'tide-post';
const BUDGET = 600;
const BOTTOM = -2.6; // ponta enterrada
const TOP = 1.88; // topo chanfrado
const SECTION = 0.18; // de face a face
const HIGH = 0.8; // máxima: centro da tira vermelha
const MARKS = [-1.0, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 1.0]; // o de 0,75 fica sob a tira vermelha

/** Cor de vértice (COLOR_0) de cada posição da malha do nó, na ordem de readMesh. */
function vertexColors(glb: Glb, node: string): number[][] {
  const n = glb.json.nodes.find((x: any) => x.name === node);
  const out: number[][] = [];
  for (const p of glb.json.meshes[n.mesh].primitives) {
    const acc = glb.json.accessors[p.attributes.COLOR_0];
    const view = glb.json.bufferViews[acc.bufferView];
    const size = acc.type === 'VEC4' ? 4 : 3;
    const bytes = acc.componentType === 5126 ? 4 : acc.componentType === 5123 ? 2 : 1;
    const stride = view.byteStride ?? bytes * size;
    const start = (view.byteOffset ?? 0) + (acc.byteOffset ?? 0);
    for (let i = 0; i < acc.count; i++) {
      const c: number[] = [];
      for (let k = 0; k < 3; k++) {
        const o = start + i * stride + k * bytes;
        c.push(bytes === 4 ? glb.bin.readFloatLE(o) : bytes === 2 ? glb.bin.readUInt16LE(o) / 65535 : glb.bin.readUInt8(o) / 255);
      }
      out.push(c);
    }
  }
  return out;
}

/** Vértices [x, y, z, material] da malha do nó (o material do primeiro triângulo que usa o vértice). */
function vertices(glb: Glb, node: string): { p: number[]; mat: string }[] {
  const mesh = readMesh(glb, node);
  const mat: string[] = [];
  mesh.indices.forEach((v, i) => (mat[v] ??= mesh.materials[Math.floor(i / 3)]));
  const out: { p: number[]; mat: string }[] = [];
  for (let i = 0; i < mesh.positions.length / 3; i++) out.push({ p: mesh.positions.slice(i * 3, i * 3 + 3), mat: mat[i] });
  return out;
}

describe('arquivo da estaca de maré (gerado por tools/blender/build-tide-post.py)', () => {
  const glb = readGlb(PATH);

  it('é uma peça só, com malha, detalhe e colisão, na origem', () => {
    const names = nodeNames(glb);
    expect(names.sort()).toEqual([PIECE, `${PIECE}_col`, `${PIECE}_detail`].sort());
    for (const node of glb.json.nodes) expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
  });

  it('cabe no orçamento (é repetida pelo mapa) e usa só os materiais compartilhados', () => {
    expect(triangleCount(glb, PIECE) + triangleCount(glb, `${PIECE}_detail`)).toBeLessThanOrEqual(BUDGET);
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(100 * 1024);
  });

  it('vai da ponta enterrada em -2,6 m (abaixo do mar médio) até o topo em ~1,9 m', () => {
    for (const node of [PIECE, `${PIECE}_col`]) {
      const box = bounds(glb, node);
      expect(box.min[1], node).toBeCloseTo(BOTTOM, 2);
      expect(box.max[1], node).toBeCloseTo(TOP, 2);
    }
    const detail = bounds(glb, `${PIECE}_detail`);
    expect(detail.min[1]).toBeGreaterThan(-1.2); // cracas e pontas do pano: na faixa da maré
    expect(detail.max[1]).toBeLessThan(HIGH);
  });

  it('tem seção de ~0,18 m e a colisão é uma caixa fina convexa do tamanho dela', () => {
    const wood = vertices(glb, PIECE).filter((v) => v.mat === 'arch-wood' && v.p[1] > -1 && v.p[1] < 0.6);
    const xs = wood.map((v) => v.p[0]);
    const zs = wood.map((v) => v.p[2]);
    expect(Math.max(...xs) - Math.min(...xs)).toBeGreaterThan(0.17);
    expect(Math.max(...xs) - Math.min(...xs)).toBeLessThan(0.21);
    expect(Math.max(...zs) - Math.min(...zs)).toBeLessThan(0.21);
    const col = bounds(glb, `${PIECE}_col`);
    expect(col.max[0] - col.min[0]).toBeCloseTo(SECTION, 2);
    expect(col.max[2] - col.min[2]).toBeCloseTo(SECTION, 2);
    expect(triangleCount(glb, `${PIECE}_col`)).toBe(12);
    expect(collisionSolids(glb, PIECE)).toEqual({ hulls: 1, looseTriangles: 0 });
  });

  it('a tira vermelha marca a máxima: centrada em +0,8 m', () => {
    const band = vertices(glb, PIECE).filter((v) => v.mat === 'arch-lacquer');
    const ys = band.map((v) => v.p[1]);
    expect(band.length).toBeGreaterThan(0);
    expect(Math.min(...ys)).toBeGreaterThan(HIGH - 0.05);
    expect(Math.max(...ys)).toBeLessThan(HIGH + 0.05);
    expect((Math.min(...ys) + Math.max(...ys)) / 2).toBeCloseTo(HIGH, 2);
  });

  it('tem os riscos caiados a cada 0,25 m de -1,0 a +1,0', () => {
    const marks = vertices(glb, PIECE).filter((v) => v.mat === 'arch-plaster');
    for (const y of MARKS) {
      const near = marks.filter((v) => Math.abs(v.p[1] - y) < 0.025);
      expect(near.length, `risco em ${y}`).toBeGreaterThan(0);
    }
    for (const v of marks) expect(MARKS.some((y) => Math.abs(v.p[1] - y) < 0.025), `risco fora do lugar em ${v.p[1]}`).toBe(true);
  });

  it('abaixo da máxima a madeira é bem mais escura (molhada) que acima (seca)', () => {
    const verts = vertices(glb, PIECE);
    const colors = vertexColors(glb, PIECE);
    const lum = (c: number[]): number => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    const mean = (sel: number[]): number => sel.reduce((s, i) => s + lum(colors[i]), 0) / sel.length;
    const post = verts.map((v, i) => ({ ...v, i })).filter((v) => Math.hypot(v.p[0], v.p[2]) < 0.14);
    const wet = post.filter((v) => v.mat === 'arch-wood' && v.p[1] > -0.9 && v.p[1] < HIGH).map((v) => v.i);
    const dry = post.filter((v) => v.mat === 'arch-granite' && v.p[1] > HIGH && v.p[1] < 1.78).map((v) => v.i);
    expect(wet.length).toBeGreaterThan(20);
    expect(dry.length).toBeGreaterThan(10);
    expect(mean(wet)).toBeLessThan(mean(dry) * 0.5);
  });
});

describe('estaca de maré no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    // lodo na maré baixa (y = -1) e a estaca em y = 0 absoluto, como o jogo põe
    sim = await PlayerSim.create({
      level: (physics) => {
        physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -1.5, 0));
        addCollision(physics, readGlb(PATH), PIECE);
        return { spawn: new THREE.Vector3(0, -1, 30), sync: () => {} };
      },
    });
    sim.step(1 / 60);
  });

  it('é sólida do lodo até o topo, e só da largura do tronco', () => {
    const down = sim.physics.world.castRay(new RAPIER.Ray({ x: 0, y: 30, z: 0 }, { x: 0, y: -1, z: 0 }), 60, true);
    expect(30 - down!.timeOfImpact).toBeCloseTo(TOP, 2);
    for (const y of [-0.8, 0, HIGH, 1.5]) {
      const hit = sim.physics.world.castRay(new RAPIER.Ray({ x: 0, y, z: 5 }, { x: 0, y: 0, z: -1 }), 20, true);
      expect(5 - hit!.timeOfImpact, `y = ${y}`).toBeCloseTo(SECTION / 2, 2);
    }
    const beside = sim.physics.world.castRay(new RAPIER.Ray({ x: 0.2, y: 0, z: 5 }, { x: 0, y: 0, z: -1 }), 20, true);
    expect(beside).toBeNull();
  });

  it('a Nagi esbarra nela andando no lodo', () => {
    sim.placeAt(0, 4, -1);
    sim.move(0, 1);
    sim.step(3);
    expect(sim.feet.z).toBeGreaterThan(SECTION / 2);
    expect(sim.feet.z).toBeLessThan(1.0);
  });
});
