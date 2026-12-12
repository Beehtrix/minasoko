import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Santuário do espírito da água (tools/blender/build-water-shrine.py): o conjunto `water-shrine`
 * (torii, lajes, pontezinha, capela, lanternas, estaca) e a caixa de oferendas `offering-box`.
 * As medidas abaixo são as do script.
 */
const PATH = modelPath('water-shrine');
const BUDGET: Record<string, number> = { 'water-shrine': 8000, 'offering-box': 3000 };
const TORII_Z = 3.25;
const POST_X = 0.9; // eixo dos pilares do torii
const BRIDGE = { z: 1.0, half: 1.0, halfW: 0.6, top: 0.24 };
const CHAPEL = { halfX: 1.0, front: -1.08, back: -3.45 }; // bloco de colisão da capela (base + pedra de oferendas)
const LANTERN = { x: 1.55, z: -0.55 };
const BOULDER = { x: -2.05, z: 2.08 };
const RADIUS = 0.35; // raio da cápsula da Nagi

/** Chão plano + a colisão da peça, para a simulação. */
function yard(piece: string) {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), piece);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

describe.skipIf(!glbExists(PATH))('arquivo do santuário da água', () => {
  it('tem as duas peças, cada uma com malha, detalhe e colisão, na origem', () => {
    const glb = readGlb(PATH);
    const names = nodeNames(glb);
    const pieces = names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'));
    expect(pieces.sort()).toEqual(['offering-box', 'water-shrine']);
    for (const piece of pieces) {
      expect(names).toContain(`${piece}_col`);
      expect(names).toContain(`${piece}_detail`);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it.each(['water-shrine', 'offering-box'])('%s: dentro do orçamento, colisão simples e convexa, base no chão', (piece) => {
    const glb = readGlb(PATH);
    const mesh = triangleCount(glb, piece);
    const detail = triangleCount(glb, `${piece}_detail`);
    expect(mesh + detail).toBeLessThanOrEqual(BUDGET[piece]);
    expect(mesh).toBeGreaterThan(8);
    expect(triangleCount(glb, `${piece}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, piece);
    expect(solids.hulls).toBeGreaterThan(0);
    expect(solids.looseTriangles).toBe(0);
    // O chão do jogo é plano em y = 0: nada pede chão abaixo de zero
    for (const node of [piece, `${piece}_detail`, `${piece}_col`]) {
      expect(bounds(glb, node).min[1], `${node}: nada abaixo do chão`).toBeGreaterThan(-0.02);
    }
    const box = bounds(glb, piece);
    expect(box.min[1]).toBeLessThan(0.05);
    // A origem fica dentro da planta da peça
    expect(box.min[0]).toBeLessThan(0);
    expect(box.max[0]).toBeGreaterThan(0);
    expect(box.min[2]).toBeLessThan(0);
    expect(box.max[2]).toBeGreaterThan(0);
  });

  it('o conjunto cabe na planta de 5 x 7 m e a caixa tem 1,0 x 0,5 x 0,6 m', () => {
    const glb = readGlb(PATH);
    const shrine = bounds(glb, 'water-shrine');
    expect(shrine.max[0] - shrine.min[0]).toBeLessThan(5.3);
    expect(shrine.max[2] - shrine.min[2]).toBeLessThan(7.3);
    const col = bounds(glb, 'water-shrine_col');
    expect(Math.max(-col.min[0], col.max[0])).toBeLessThanOrEqual(2.5);
    expect(Math.max(-col.min[2], col.max[2])).toBeLessThanOrEqual(3.5);
    const box = bounds(glb, 'offering-box_col');
    expect(box.max[0] - box.min[0]).toBeCloseTo(1.0, 2);
    expect(box.max[2] - box.min[2]).toBeCloseTo(0.5, 2);
    expect(box.max[1]).toBeCloseTo(0.6, 2);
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

describe.skipIf(!glbExists(PATH))('santuário da água no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('water-shrine');
    sim.step(1 / 60);
  });

  it.each([0, 0.3, -0.3])('passa por baixo do torii, anda nas lajes, atravessa a pontezinha sem pular e chega em frente à capela (x = %s)', (x) => {
    sim.placeAt(x, 6);
    sim.move(0, 1);
    let top = 0;
    let topZ = 0;
    let airborne = 0;
    for (let i = 0; i < 60 * 6; i++) {
      sim.step(1 / 60);
      expect(sim.player.state).toBe('move'); // andando o tempo todo: não pulou nem se pendurou
      if (!sim.player.grounded) airborne++;
      if (sim.feet.y > top) [top, topZ] = [sim.feet.y, sim.feet.z];
    }
    // Subiu a ponte até o meio do arco e desceu do outro lado, colada no piso
    expect(top).toBeGreaterThan(BRIDGE.top - 0.06);
    expect(top).toBeLessThan(BRIDGE.top + 0.06);
    expect(Math.abs(topZ - BRIDGE.z)).toBeLessThan(0.6);
    expect(airborne).toBeLessThan(12);
    // Parou no pátio, encostada na pedra de oferendas, sem desviar do caminho
    expect(sim.feet.y).toBeLessThan(0.05);
    expect(sim.feet.z).toBeGreaterThan(CHAPEL.front + RADIUS - 0.05);
    expect(sim.feet.z).toBeLessThan(CHAPEL.front + RADIUS + 0.15);
    expect(sim.feet.x).toBeCloseTo(x, 1);
  });

  it('volta da capela ao caminho pela ponte e pelo torii', () => {
    sim.placeAt(0, -0.5);
    sim.move(0, -1);
    sim.step(4);
    expect(sim.feet.z).toBeGreaterThan(5);
    expect(sim.feet.x).toBeCloseTo(0, 1);
    expect(sim.feet.y).toBeLessThan(0.05);
  });

  it.each([POST_X, -POST_X])('o pilar do torii segura (x = %s)', (x) => {
    sim.placeAt(x, 6);
    sim.move(0, 1);
    sim.step(2);
    expect(sim.feet.z).toBeGreaterThan(TORII_Z + 0.11 + RADIUS - 0.05);
    expect(sim.feet.z).toBeLessThan(TORII_Z + 0.8);
  });

  it.each([
    [0, 0.6],
    [0, 0.1],
    [0.4, 0.3],
    [-0.5, -0.2],
    [0, -0.5],
  ])('pulando debaixo do torii ela não se pendura nas travessas (x = %s, a %s m do eixo)', (x, dz) => {
    sim.placeAt(x, TORII_Z + dz + 1.2);
    sim.move(0, 1);
    for (let i = 0; i < 200 && sim.feet.z > TORII_Z + dz; i++) sim.step(1 / 60);
    sim.press('jump');
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      expect(sim.player.state).not.toBe('hang');
    }
    expect(sim.feet.y).toBeLessThan(0.3);
    expect(sim.feet.z).toBeLessThan(TORII_Z); // passou para o lado de dentro
  });

  it.each([1, -1])('pulando contra a ponta das travessas, de lado, ela não se pendura (lado %s)', (s) => {
    for (const distance of [0.5, 0.9, 1.3, 1.8]) {
      for (const z of [TORII_Z, TORII_Z + 0.01, TORII_Z - 0.05]) {
        sim.placeAt(s * (1.5 + distance + 2.5), z);
        sim.move(-s, 0);
        for (let i = 0; i < 300 && Math.abs(sim.feet.x) > 1.5 + distance; i++) sim.step(1 / 60);
        sim.press('jump');
        for (let i = 0; i < 90; i++) {
          sim.step(1 / 60);
          expect(sim.player.state, `a ${distance} m, z = ${z}`).not.toBe('hang');
        }
        expect(sim.feet.y).toBeLessThan(0.05);
      }
    }
  });

  it('pulando parada debaixo da nuki, bate a cabeça e cai no mesmo lugar', () => {
    sim.placeAt(0, TORII_Z);
    sim.press('jump');
    let top = 0;
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.state).not.toBe('hang');
    }
    expect(top).toBeLessThan(2.3 - 1.5); // a cabeça não atravessa a travessa (face de baixo a 2,30 m)
    expect(sim.feet.y).toBeLessThan(0.05);
  });

  it('atravessa a pontezinha de lado, pelo reguinho, sem travar', () => {
    sim.placeAt(4, BRIDGE.z);
    sim.move(-1, 0);
    let top = 0;
    for (let i = 0; i < 60 * 4; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
    }
    expect(top).toBeGreaterThan(BRIDGE.top - 0.06); // subiu no tabuleiro pelo lado (degrau de 0,24 m)
    expect(sim.feet.x).toBeLessThan(-3);
    expect(sim.feet.y).toBeLessThan(0.05);
  });

  it.each([
    ['frente', 0.6, 4, 0, 1],
    ['esquerda', -6, -2.2, 1, 0],
    ['direita', 6, -2.6, -1, 0],
    ['fundos', 0.3, -8, 0, -1],
    ['canto da frente', -0.95, -0.2, 0, 1],
  ] as const)('a capela e a base de pedra seguram (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(5);
    const f = sim.feet;
    const inside = Math.abs(f.x) < CHAPEL.halfX + RADIUS - 0.06 && f.z < CHAPEL.front + RADIUS - 0.06 && f.z > CHAPEL.back - RADIUS + 0.06;
    expect(inside, `parou em ${f.x.toFixed(2)}, ${f.z.toFixed(2)}`).toBe(false);
    expect(f.y).toBeLessThan(0.05); // não subiu em nada nem afundou em degrau baixo
    expect(f.y).toBeGreaterThan(-0.02);
    // chegou até a capela
    expect(Math.abs(f.x)).toBeLessThan(CHAPEL.halfX + RADIUS + 0.2);
    expect(f.z).toBeLessThan(CHAPEL.front + RADIUS + 0.2);
    expect(f.z).toBeGreaterThan(CHAPEL.back - RADIUS - 0.2);
  });

  // Corre contra a capela e pula a `distance` metros dela, de cada lado: nunca pendura, nunca sobe
  const SIDES = [
    ['frente', 0, 1, 0, 1, CHAPEL.front],
    ['frente, perto do canto', 0.8, 1, 0, 1, CHAPEL.front],
    ['esquerda', -1, -2.4, 1, 0, CHAPEL.halfX],
    ['direita', 1, -2.0, -1, 0, CHAPEL.halfX],
    ['direita, na ponta da aresta das cunhas', 1, -2.27, -1, 0, CHAPEL.halfX],
    ['esquerda, na ponta da aresta das cunhas', -1, -2.28, 1, 0, CHAPEL.halfX],
    ['fundos', 0.2, -1, 0, -1, -CHAPEL.back],
  ] as const;
  it.each(SIDES)('a Nagi não se pendura nem sobe na capela: %s', (_side, a, c, mx, my, edge) => {
    for (const distance of [0.4, 0.8, 1.2, 1.7, 2.3]) {
      for (const held of [true, false]) {
        const alongZ = mx === 0;
        // distância do centro dela até a face da colisão, no eixo em que corre
        const gap = (): number => (alongZ ? (my > 0 ? sim.feet.z - edge : -edge - sim.feet.z) : Math.abs(sim.feet.x) - edge);
        if (alongZ) sim.placeAt(a, my > 0 ? edge + distance + 2.5 : -edge - distance - 2.5);
        else sim.placeAt(a * (edge + distance + 2.5), c);
        sim.move(mx, my);
        for (let i = 0; i < 300 && gap() > distance; i++) sim.step(1 / 60);
        sim.input.jumpHeld = held;
        sim.press('jump');
        for (let i = 0; i < 120; i++) {
          sim.step(1 / 60);
          expect(sim.player.state, `a ${distance} m, pulo ${held ? 'cheio' : 'curto'}`).not.toBe('hang');
        }
        expect(sim.feet.y, `a ${distance} m, pulo ${held ? 'cheio' : 'curto'}`).toBeLessThan(0.05);
      }
    }
  });

  it.each([1, -1])('a lanterninha de pedra segura e ela não se pendura nela (lado %s)', (s) => {
    sim.placeAt(s * LANTERN.x, 1.5);
    // do lado de fora da ponte, sobre o reguinho (as pedras baixas das margens não seguram)
    sim.move(0, 1);
    sim.step(3);
    expect(sim.feet.z).toBeGreaterThan(LANTERN.z + 0.2 + RADIUS - 0.05);
    expect(sim.feet.z).toBeLessThan(LANTERN.z + 0.2 + RADIUS + 0.15);
    expect(sim.feet.y).toBeLessThan(0.05);
    sim.press('jump');
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      expect(sim.player.state).not.toBe('hang');
    }
  });

  it('a pedra grande da estaca segura; as pedras baixas da borda não', () => {
    sim.placeAt(BOULDER.x, 6);
    sim.move(0, 1);
    sim.step(3);
    expect(sim.feet.z).toBeGreaterThan(2.4);
    expect(sim.feet.z).toBeLessThan(3.0);
    // pela borda de pedras do lado direito, de fora para dentro do aterro
    sim.placeAt(5, 2.7);
    sim.move(-1, 0);
    sim.step(2);
    expect(sim.feet.x).toBeLessThan(1.5);
    expect(sim.feet.y).toBeLessThan(0.05);
  });
});

describe.skipIf(!glbExists(PATH))('caixa de oferendas no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('offering-box');
    sim.step(1 / 60);
  });

  it.each([
    ['frente', 0, 4, 0, 1],
    ['fundos', 0.2, -4, 0, -1],
    ['esquerda', -4, 0, 1, 0],
    ['direita', 4, 0.1, -1, 0],
  ] as const)('é sólida (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    const f = sim.feet;
    const inside = Math.abs(f.x) < 0.5 + RADIUS - 0.06 && Math.abs(f.z) < 0.25 + RADIUS - 0.06;
    expect(inside, `parou em ${f.x.toFixed(2)}, ${f.z.toFixed(2)}`).toBe(false);
    expect(Math.hypot(f.x, f.z)).toBeLessThan(1.1); // chegou até a caixa
    expect(f.y).toBeLessThan(0.05);
  });

  it('pulando contra a caixa ela não se pendura; no máximo sobe em cima (0,6 m)', () => {
    sim.placeAt(0, 3);
    sim.move(0, 1);
    for (let i = 0; i < 200 && sim.feet.z > 1.2; i++) sim.step(1 / 60);
    sim.press('jump');
    let top = 0;
    for (let i = 0; i < 40; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.state).not.toBe('hang');
    }
    sim.move(0, 0);
    sim.step(1);
    expect(top).toBeGreaterThan(0.6);
    expect([0, 0.6].some((y) => Math.abs(sim.feet.y - y) < 0.03)).toBe(true); // no chão ou em cima da tampa
  });
});
