import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Banho ao ar livre de Homura (tools/blender/build-spring-bath.py): tanque raso de pedra de lava,
 * casinha de trocar roupa, telheiro sobre metade do tanque e cerca alta de bambu na frente e na
 * direita, com a passagem entre a ponta da cerca e a casinha.
 */
const PATH = modelPath('spring-bath');
const BUDGET = 8000;
// Vão do tanque e a borda (as caixas de colisão da borda contornam este retângulo)
const TANK = { x0: 0, x1: 4, z0: -2.5, z1: 0.5 };
const RIM_W = 0.75;
const RIM_Y = 0.34;
// Cerca: a da frente (z de 2,92 a 3,08) começa em x = -0,4; a da direita fica em x de 4 a 4,2
const FENCE_FRONT_Z = 3.08;
const FENCE_RIGHT_X = 4.2;
const GAP = { x0: -1.5, x1: -0.4 }; // passagem, entre a colisão da casinha e a ponta da cerca
// Casinha: paredes de x -4 a -1,6 e z 0,1 a 2,98; beiral de 0,55 m dos lados (cumeeira ao longo de z)
const HUT = { x0: -4.0, x1: -1.6, z0: 0.1, z1: 2.98 };
const HUT_CX = (HUT.x0 + HUT.x1) / 2;
const HUT_CZ = (HUT.z0 + HUT.z1) / 2;
const HUT_EAVE_X = HUT.x0 - 0.55;

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? from - hit.timeOfImpact : NaN;
}

/** Anda (move.x, move.y) até `done` ou o tempo acabar; confere a cada passo com `check`. */
function walk(sim: PlayerSim, mx: number, my: number, done: () => boolean, seconds = 8, check?: () => void): void {
  sim.move(mx, my);
  for (let i = 0; i < seconds * 60 && !done(); i++) {
    sim.step(1 / 60);
    check?.();
  }
  sim.move(0, 0);
}

describe('arquivo do banho ao ar livre', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem a peça com malha, colisão e detalhe, tudo na origem', () => {
    expect(names.sort()).toEqual(['spring-bath', 'spring-bath_col', 'spring-bath_detail']);
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it('fica dentro do orçamento, com colisão convexa e simples', () => {
    const total = triangleCount(glb, 'spring-bath') + triangleCount(glb, 'spring-bath_detail');
    expect(total).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, 'spring-bath_col')).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, 'spring-bath');
    expect(solids.hulls).toBeGreaterThan(10);
    expect(solids.looseTriangles).toBe(0);
  });

  it('só usa os materiais compartilhados, sem textura dentro do arquivo, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    const used = glb.json.materials.map((m: any) => m.name);
    for (const m of ['arch-basalt', 'arch-granite', 'arch-bamboo', 'arch-shingle', 'arch-wood-dark']) expect(used).toContain(m);
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it('cabe no terreno (meias medidas 8 x 7, com 1 m de folga), origem no meio e no chão', () => {
    for (const node of ['spring-bath', 'spring-bath_detail', 'spring-bath_col']) {
      const box = bounds(glb, node);
      expect(box.min[0]).toBeGreaterThan(-7);
      expect(box.max[0]).toBeLessThan(7);
      expect(box.min[2]).toBeGreaterThan(-6);
      expect(box.max[2]).toBeLessThan(6);
      expect(box.min[1]).toBeGreaterThan(-0.12); // só o pé das pedras entra um pouco no chão
      expect(box.max[1]).toBeLessThan(4.5);
    }
    const col = bounds(glb, 'spring-bath_col');
    expect(col.min[1]).toBeCloseTo(0, 3);
    expect(col.min[0]).toBeLessThan(0);
    expect(col.max[0]).toBeGreaterThan(0);
    expect(col.min[2]).toBeLessThan(0);
    expect(col.max[2]).toBeGreaterThan(0);
  });
});

describe('banho ao ar livre no jogo', () => {
  let sim: PlayerSim;

  beforeAll(async () => {
    sim = await PlayerSim.create({
      level: (physics) => {
        physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
        addCollision(physics, readGlb(PATH), 'spring-bath');
        return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
      },
    });
    sim.placeAt(0, 20);
  });

  it('o tanque é um vão no chão, contornado pela borda de 0,34 m (degrau que ela sobe andando)', () => {
    sim.placeAt(0, 20);
    expect(topAt(sim, 2.0, -1.0, 2.0)).toBeLessThan(0.05); // fundo do tanque = chão
    expect(topAt(sim, 0.8, -1.8, 2.0)).toBeLessThan(0.05); // debaixo do telheiro também
    for (const [x, z] of [
      [1.0, TANK.z1 + RIM_W / 2], // frente
      [-RIM_W / 2, -1.0], // esquerda
      [1.0, TANK.z0 - RIM_W / 2], // fundos
    ]) {
      expect(topAt(sim, x, z, 2.0), `borda em (${x}, ${z})`).toBeCloseTo(RIM_Y, 2);
    }
    expect(RIM_Y).toBeLessThanOrEqual(0.38);
  });

  it('entra pela passagem da cerca, entre a ponta dela e a casinha', () => {
    const x = (GAP.x0 + GAP.x1) / 2;
    sim.placeAt(x, 8);
    walk(sim, 0, 1, () => sim.feet.z < 1.9, 6);
    expect(sim.feet.z).toBeLessThan(2.0); // passou da linha da cerca (z = 3) e está dentro
    expect(Math.abs(sim.feet.x - x)).toBeLessThan(0.2); // em linha reta: a passagem é larga
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it.each([
    ['frente', 1.5, 8, 0, 1, 'z'],
    ['frente, perto da passagem', 0.0, 8, 0, 1, 'z'],
    ['direita', 9, -1.0, -1, 0, 'x'],
    ['direita, na frente do tanque', 9, 2.0, -1, 0, 'x'],
  ] as const)('a cerca segura a Nagi (%s)', (_side, x, z, mx, my, axis) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(5);
    sim.move(0, 0);
    if (axis === 'z') {
      expect(sim.feet.z).toBeGreaterThan(FENCE_FRONT_Z + 0.2);
      expect(sim.feet.z).toBeLessThan(FENCE_FRONT_Z + 0.6); // chegou até a cerca
    } else {
      expect(sim.feet.x).toBeGreaterThan(FENCE_RIGHT_X + 0.2);
      expect(sim.feet.x).toBeLessThan(FENCE_RIGHT_X + 0.6);
    }
  });

  it('sobe na borda e anda nela pela frente, passando debaixo do telheiro, até a cerca', () => {
    const z = TANK.z1 + RIM_W / 2;
    sim.placeAt(0.3, 2.2); // dentro da cerca, no chão
    walk(sim, 0, 1, () => sim.feet.z < z + 0.05, 3);
    expect(sim.feet.y).toBeCloseTo(RIM_Y, 1); // subiu o degrau andando
    sim.placeAt(0.2, z, RIM_Y);
    walk(sim, 1, 0, () => sim.feet.x > TANK.x1 - 0.5, 6, () => {
      expect(sim.player.grounded, `na borda em x = ${sim.feet.x.toFixed(2)}`).toBe(true);
      expect(Math.abs(sim.feet.y - RIM_Y), `altura em x = ${sim.feet.x.toFixed(2)}`).toBeLessThan(0.06);
    });
    expect(sim.feet.x).toBeGreaterThan(TANK.x1 - 0.55); // chegou à cerca sem bater a cabeça no telheiro
    expect(Math.abs(sim.feet.z - z)).toBeLessThan(0.15);
  });

  it('anda pela borda da esquerda e pela dos fundos', () => {
    const x = -RIM_W / 2;
    sim.placeAt(x, TANK.z1 + 0.3, RIM_Y);
    walk(sim, 0, 1, () => sim.feet.z < TANK.z0 - 0.3, 6, () => {
      expect(sim.player.grounded).toBe(true);
      expect(Math.abs(sim.feet.y - RIM_Y)).toBeLessThan(0.06);
    });
    expect(sim.feet.z).toBeLessThan(TANK.z0 - 0.25);
    const z = TANK.z0 - RIM_W / 2;
    sim.placeAt(0.3, z, RIM_Y);
    walk(sim, 1, 0, () => sim.feet.x > TANK.x1 - 0.5, 6, () => {
      expect(sim.player.grounded).toBe(true);
      expect(Math.abs(sim.feet.y - RIM_Y)).toBeLessThan(0.06);
    });
    expect(sim.feet.x).toBeGreaterThan(TANK.x1 - 0.55);
  });

  it('desce no tanque, anda nele (debaixo do telheiro também) e sai pela borda da frente', () => {
    const z = TANK.z1 + RIM_W / 2;
    sim.placeAt(1.0, z, RIM_Y);
    expect(sim.feet.y).toBeCloseTo(RIM_Y, 1);
    walk(sim, 0, 1, () => sim.feet.z < -1.0, 4);
    expect(sim.feet.z).toBeLessThan(-0.9);
    expect(sim.feet.y).toBeLessThan(0.05); // no fundo
    expect(sim.player.grounded).toBe(true);
    // atravessa o tanque até debaixo do telheiro, entre os dois pilares
    walk(sim, 1, 0, () => sim.feet.x > 3.0, 4);
    expect(sim.feet.x).toBeGreaterThan(2.9);
    expect(sim.feet.y).toBeLessThan(0.05);
    // e sai: sobe a borda da frente andando e desce no chão do outro lado
    let top = 0;
    walk(sim, 0, -1, () => sim.feet.z > TANK.z1 + RIM_W + 0.5, 5, () => {
      top = Math.max(top, sim.feet.y);
    });
    expect(top).toBeGreaterThan(RIM_Y - 0.05);
    expect(sim.feet.z).toBeGreaterThan(TANK.z1 + RIM_W + 0.4);
    expect(sim.feet.y).toBeLessThan(0.05);
  });

  it('do chão, pendura no beiral da casinha, sobe e anda até a cumeeira', () => {
    sim.placeAt(HUT_EAVE_X - 5, HUT_CZ);
    sim.move(1, 0);
    for (let i = 0; i < 600 && sim.feet.x < HUT_EAVE_X - 1.2; i++) sim.step(1 / 60);
    sim.press('jump');
    for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
    expect(sim.player.state, 'pendurada no beiral').toBe('hang');
    sim.move(0, 0);
    sim.press('jump');
    sim.step(0.9);
    expect(sim.player.state, 'em cima do beiral').toBe('move');
    const lip = sim.feet.y;
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThan(3.0);
    let top = lip;
    walk(sim, 1, 0, () => sim.feet.x > HUT_CX - 0.1, 6, () => {
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    });
    expect(sim.feet.x).toBeGreaterThan(HUT_CX - 0.15);
    expect(top).toBeGreaterThan(lip + 0.6); // subiu as águas até a cumeeira
  });

  it('a casinha é fechada: a parede segura', () => {
    sim.placeAt(-7, HUT_CZ);
    walk(sim, 1, 0, () => false, 4);
    expect(sim.feet.x).toBeLessThan(HUT.x0 - 0.2);
    expect(sim.feet.x).toBeGreaterThan(HUT.x0 - 0.8);
  });
});
