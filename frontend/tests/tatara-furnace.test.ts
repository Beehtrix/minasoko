import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * A grande fornalha tatara de Homura (tools/blender/build-tatara-furnace.py): o galpão alto com o
 * forno de barro, os foles de pedal, os quatro pilares do meio e o lanternim na cumeeira. O forno,
 * os foles e os pilares ficam num cercado sagrado (guarda-corpo e corda): ela anda em volta, não dentro.
 */
const PATH = modelPath('tatara-furnace');
const PIECE = 'tatara-furnace';
const BUDGET = 15000; // marco
const TERRAIN = { halfX: 11, halfZ: 9 }; // o terreno do mapa de Homura

// Medidas do script (metros)
const KEN = 1.82;
const HALF_X = (6 * KEN) / 2; // paredes: 6 x 5 vãos
const HALF_Z = (5 * KEN) / 2;
const EAVE_Z = HALF_Z + 1.2; // borda do beiral da frente e do fundo
const DOOR = KEN - 0.12; // meia largura livre da entrada
// Cercado sagrado do forno (forno, foles e os quatro pilares): meia largura do sólido de colisão
const PEN = { x: 2.7, z: 3.0 };
const LANTERN_Z = 0.75 + 0.55; // borda do beiral do lanternim
const KERA = { x0: 6.85, x1: 8.55, z0: -1.5, z1: 1.3 };
const BALES = { x0: -(HALF_X + 0.18 + 6 * 0.22 + 0.1), z: -1.0 }; // fardos de carvão, no muro da esquerda
// Volta em torno do forno, por dentro do galpão
const LOOP = { x: 3.9, z: 3.6 };

/** Altura da primeira coisa sólida abaixo de (x, y0, z). */
function topAt(sim: PlayerSim, x: number, z: number, y0 = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: y0, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? y0 - hit.timeOfImpact : NaN;
}

/** Espaço livre acima de (x, y0, z), até a primeira coisa sólida (Infinity se não houver). */
function freeAbove(sim: PlayerSim, x: number, z: number, y0 = 0.05): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: y0, z }, { x: 0, y: 1, z: 0 }), 60, true);
  return hit ? hit.timeOfImpact : Infinity;
}

/** Chão plano + a colisão da fornalha na origem. */
function yard() {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), PIECE);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

/**
 * Do chão, a 5 m do beiral (frente ou fundo, `sign` de z), corre contra ele, pula a 1,2 m da borda,
 * pendura e sobe. Devolve a altura dos pés em cima da aba. Câmera em yaw 0: move.y = 1 anda para -z.
 */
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

describe.skipIf(!glbExists(PATH))('arquivo da fornalha tatara', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem a peça, com colisão e detalhe, na origem', () => {
    expect(names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'))).toEqual([PIECE]);
    expect(names).toContain(`${PIECE}_col`);
    expect(names).toContain(`${PIECE}_detail`);
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
      expect(node.rotation, `${node.name} sem giro`).toBeUndefined();
      expect(node.scale, `${node.name} sem escala`).toBeUndefined();
    }
  });

  it('cabe no orçamento de marco, com a colisão em sólidos convexos e simples', () => {
    const mesh = triangleCount(glb, PIECE);
    const detail = triangleCount(glb, `${PIECE}_detail`);
    expect(mesh + detail).toBeLessThanOrEqual(BUDGET);
    expect(mesh).toBeGreaterThan(8);
    expect(detail).toBeGreaterThan(0);
    expect(triangleCount(glb, `${PIECE}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, PIECE);
    expect(solids.hulls).toBeGreaterThan(10);
    expect(solids.looseTriangles).toBe(0);
  });

  it('fica de pé no chão e dentro do terreno (com ~1 m de folga)', () => {
    for (const node of [PIECE, `${PIECE}_detail`, `${PIECE}_col`]) {
      const box = bounds(glb, node);
      expect(box.min[1], `${node}: base no chão`).toBeGreaterThan(-0.02);
      expect(box.min[1], `${node}: base no chão`).toBeLessThan(0.05);
      expect(box.min[0], node).toBeGreaterThanOrEqual(-(TERRAIN.halfX - 1));
      expect(box.max[0], node).toBeLessThanOrEqual(TERRAIN.halfX - 1);
      expect(box.min[2], node).toBeGreaterThanOrEqual(-(TERRAIN.halfZ - 1));
      expect(box.max[2], node).toBeLessThanOrEqual(TERRAIN.halfZ - 1);
    }
  });

  it('é um galpão alto de ~11 x 9 m de paredes, com o lanternim passando dos 7,5 m', () => {
    const box = bounds(glb, PIECE);
    expect(box.max[1]).toBeGreaterThan(7.5);
    expect(box.max[1]).toBeLessThan(9.0);
    const col = bounds(glb, `${PIECE}_col`);
    expect(col.max[2]).toBeCloseTo(EAVE_Z, 1); // o beiral é o que mais avança na frente
    expect(col.min[2]).toBeCloseTo(-EAVE_Z, 1);
  });

  it('só usa os materiais compartilhados (com a pedra de lava de Homura), sem textura dentro, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    const used = glb.json.materials.map((m: any) => m.name as string);
    for (const m of used) expect(allowed, m).toContain(m);
    expect(used).toContain('arch-basalt');
    expect(used).toContain('arch-earth');
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });
});

describe.skipIf(!glbExists(PATH))('fornalha tatara no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard();
    sim.step(1 / 60);
    lip = topAt(sim, -3.0, -(EAVE_Z - 0.3));
  });

  it('a aba do beiral fica ao alcance do pulo e deixa passar por baixo', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    expect(topAt(sim, 2.0, EAVE_Z - 0.3)).toBeCloseTo(lip, 2); // a da frente, igual
    // debaixo da aba (na entrada) sobra altura de passagem
    expect(freeAbove(sim, 0, EAVE_Z - 0.2)).toBeGreaterThan(2.2);
  });

  it('entra pela frente, de pé, sem bater a cabeça, e para no cercado do forno', () => {
    sim.placeAt(0, 9);
    sim.move(0, 1);
    let maxY = 0;
    for (let i = 0; i < 360 && sim.feet.z > PEN.z + 0.3; i++) {
      sim.step(1 / 60);
      maxY = Math.max(maxY, sim.feet.y);
      expect(sim.player.grounded, `no chão em z = ${sim.feet.z.toFixed(2)}`).toBe(true);
    }
    sim.step(1.5);
    expect(maxY).toBeLessThan(0.1);
    expect(Math.abs(sim.feet.x)).toBeLessThan(0.2); // passou pelo meio da entrada, sem desviar
    expect(sim.feet.z).toBeLessThan(HALF_Z - 0.3); // está dentro
    expect(sim.feet.z).toBeGreaterThan(PEN.z + 0.25); // e o cercado a segurou
    expect(sim.feet.z).toBeLessThan(PEN.z + 0.5);
  });

  it('a entrada tem mais de 3 m de largura: os batentes seguram de lado', () => {
    for (const sign of [1, -1]) {
      sim.placeAt(sign * (DOOR - 0.4), HALF_Z + 1.5);
      sim.move(0, 1);
      sim.step(1.2);
      expect(sim.feet.z, 'passou rente ao batente').toBeLessThan(HALF_Z - 0.4);
      sim.placeAt(sign * (DOOR + 0.8), HALF_Z + 1.5);
      sim.move(0, 1);
      sim.step(1.2);
      expect(sim.feet.z, 'a parede ao lado da entrada segura').toBeGreaterThan(HALF_Z + 0.2);
    }
  });

  it('dá a volta no forno por dentro do galpão, sem bater a cabeça nem sair', () => {
    sim.placeAt(-LOOP.x, LOOP.z);
    expect(sim.feet.y).toBeLessThan(0.1);
    const legs: [number, number, () => boolean][] = [
      [1, 0, () => sim.feet.x >= LOOP.x],
      [0, 1, () => sim.feet.z <= -LOOP.z],
      [-1, 0, () => sim.feet.x <= -LOOP.x],
      [0, -1, () => sim.feet.z >= LOOP.z],
    ];
    for (const [mx, my, done] of legs) {
      sim.move(mx, my);
      let i = 0;
      for (; i < 900 && !done(); i++) {
        sim.step(1 / 60);
        expect(sim.feet.y).toBeLessThan(0.1);
        expect(sim.player.grounded).toBe(true);
        expect(Math.abs(sim.feet.x)).toBeLessThan(HALF_X - 0.2); // sempre dentro das paredes
        expect(Math.abs(sim.feet.z)).toBeLessThan(HALF_Z - 0.2);
      }
      expect(i, 'chegou ao fim do trecho').toBeLessThan(900);
    }
    // Por toda a volta, o telhado oco deixa mais de 3,2 m livres (a cabeça no alto do pulo)
    for (const [x, z] of [
      [LOOP.x, 0],
      [-LOOP.x, 0],
      [0, LOOP.z],
      [0, -LOOP.z],
      [LOOP.x, LOOP.z],
      [-LOOP.x, -LOOP.z],
    ]) {
      expect(freeAbove(sim, x, z), `livre em (${x}, ${z})`).toBeGreaterThan(3.2);
    }
  });

  it('pula dentro do galpão sem bater a cabeça', () => {
    sim.placeAt(LOOP.x, 0);
    let top = 0;
    sim.press('jump');
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
    }
    expect(top).toBeGreaterThan(1.3);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it.each([
    ['frente', 0, LOOP.z, 0, 1],
    ['fundo', 0.6, -LOOP.z, 0, -1],
    ['direita', LOOP.x, -0.8, -1, 0],
    ['esquerda', -LOOP.x, 0.5, 1, 0],
  ])('o cercado do forno segura quem anda contra ele (%s)', (_name, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(2.5);
    expect(sim.feet.y).toBeLessThan(0.1);
    const f = sim.feet;
    expect(Math.abs(f.x) > PEN.x + 0.25 || Math.abs(f.z) > PEN.z + 0.25, `parou fora: (${f.x.toFixed(2)}, ${f.z.toFixed(2)})`).toBe(true);
    expect(Math.abs(f.x) < PEN.x + 0.6 && Math.abs(f.z) < PEN.z + 0.6, 'encostou no cercado').toBe(true);
  });

  it('nem com o pulo no ar ela passa o cercado, sobe nele ou se pendura (não pisa no fogo)', () => {
    for (const [x, z, mx, my] of [
      [0, LOOP.z, 0, 1],
      [-0.5, -LOOP.z, 0, -1],
      [LOOP.x, 0, -1, 0],
    ]) {
      sim.placeAt(x, z);
      sim.move(mx, my);
      sim.step(0.6);
      sim.press('jump');
      sim.step(0.3);
      sim.press('jump'); // pulo no ar, no alto do primeiro
      let top = 0;
      for (let i = 0; i < 150; i++) {
        sim.step(1 / 60);
        top = Math.max(top, sim.feet.y);
        expect(sim.player.state, 'não se pendura no cercado').not.toBe('hang');
      }
      expect(top, 'pulou de verdade').toBeGreaterThan(1.5);
      expect(sim.feet.y, 'voltou ao chão').toBeLessThan(0.1);
      expect(Math.abs(sim.feet.x) > PEN.x + 0.2 || Math.abs(sim.feet.z) > PEN.z + 0.2, 'ficou do lado de fora').toBe(true);
    }
  });

  it('de dentro, pulando contra as paredes, não fica presa no ar nem sobe pelo vão do telhado', () => {
    for (const [x, z, mx, my] of [
      [0, -LOOP.z, 0, 1], // fundo (câmera em yaw 0: move.y = 1 anda para -z)
      [4.5, -1.0, 1, 0], // direita
      [-4.5, 1.0, -1, 0], // esquerda
      [-3.6, LOOP.z, 0, -1], // frente, ao lado da entrada
    ]) {
      sim.placeAt(x, z);
      sim.move(mx, my);
      sim.step(0.6);
      sim.press('jump');
      sim.step(0.3);
      sim.press('jump');
      for (let i = 0; i < 150; i++) {
        sim.step(1 / 60);
        expect(sim.player.state, `não se pendura em (${x}, ${z})`).not.toBe('hang');
      }
      expect(sim.feet.y, `voltou ao chão em (${x}, ${z})`).toBeLessThan(0.1);
      expect(sim.player.grounded).toBe(true);
      expect(Math.abs(sim.feet.x)).toBeLessThan(HALF_X); // continua dentro
      expect(Math.abs(sim.feet.z)).toBeLessThan(HALF_Z);
    }
  });

  it.each([
    ['fundos', 0, -10, 0, -1],
    ['direita', 10, -2.5, -1, 0],
    ['esquerda', -10, -2.5, 1, 0],
    ['frente, ao lado da entrada', -3.6, 10, 0, 1],
  ])('as paredes seguram por fora (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(5);
    const f = sim.feet;
    expect(Math.abs(f.x) < HALF_X - 0.1 && Math.abs(f.z) < HALF_Z - 0.1, 'ficou do lado de fora').toBe(false);
    expect(Math.abs(f.x)).toBeLessThan(HALF_X + 0.8); // chegou até a parede
    expect(Math.abs(f.z)).toBeLessThan(HALF_Z + 0.8);
  });

  it('a pilha de fardos de carvão, encostada no muro da esquerda, é sólida', () => {
    sim.placeAt(BALES.x0 - 3, BALES.z);
    sim.move(1, 0);
    sim.step(3);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(sim.feet.x).toBeLessThan(BALES.x0);
    expect(sim.feet.x).toBeGreaterThan(BALES.x0 - 0.6);
  });

  it('a pilha de ferro bruto (kera) lá fora é sólida', () => {
    sim.placeAt(KERA.x1 + 3, 0);
    sim.move(-1, 0);
    sim.step(3);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(sim.feet.x).toBeGreaterThan(KERA.x1);
    expect(sim.feet.x).toBeLessThan(KERA.x1 + 0.6);
  });

  it.each([
    ['pelo fundo', -1, 0.0],
    ['pela frente, sobre a entrada', 1, 0.6],
    ['pelo fundo, de lado', -1, -1.8],
  ] as const)('do chão, pendura no beiral (%s), sobe e anda pela água até o lanternim', (_side, sign, x) => {
    const top0 = climbEave(sim, sign, x);
    expect(top0).toBeCloseTo(lip, 1);
    sim.move(0, sign); // telhado acima, para o meio
    let top = top0;
    let i = 0;
    for (; i < 600 && sim.feet.z * sign > LANTERN_Z + 0.45; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(i, 'chegou perto do lanternim').toBeLessThan(600);
    sim.step(1.0); // e empurra contra o lanternim
    sim.move(0, 0);
    sim.step(0.3);
    const f = sim.feet;
    expect(f.z * sign).toBeGreaterThan(LANTERN_Z + 0.25); // o lanternim a segura
    expect(f.z * sign).toBeLessThan(LANTERN_Z + 0.6); // chegou até ele
    expect(f.y).toBeGreaterThan(lip + 1.8); // subiu a água, a uns 2 m acima da aba
    expect(sim.player.grounded).toBe(true);
    sim.move(0, sign);
    // pulando ali ela não sobe no lanternim (o alto dele não é borda de pendurar)
    sim.press('jump');
    sim.step(1.5);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeLessThan(f.y + 0.3);
  });

  it('em cima do telhado, anda ao longo da água ao lado do lanternim, até a empena', () => {
    climbEave(sim, -1, -4.0);
    sim.move(0, -1);
    for (let i = 0; i < 240 && sim.feet.z < -2.2; i++) sim.step(1 / 60);
    const y0 = sim.feet.y;
    sim.move(1, 0);
    for (let i = 0; i < 600 && sim.feet.x < 4.5; i++) {
      sim.step(1 / 60);
      expect(sim.player.grounded).toBe(true);
    }
    expect(sim.feet.x).toBeGreaterThan(4.4); // passou atrás do lanternim
    expect(Math.abs(sim.feet.y - y0)).toBeLessThan(0.5); // na mesma altura da água
  });
});
