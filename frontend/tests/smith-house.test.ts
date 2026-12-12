import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Casa de ferreiro de Homura (tools/blender/build-smith-house.py): sobrado baixo de 4 x 3 vãos, oco
 * no térreo (a Nagi entra pela porta), com a aba baixa de telha na frente e o telhado de duas águas.
 */
const PATH = modelPath('smith-house');
const KEN = 1.82;
const HALF_X = (4 * KEN) / 2; // paredes: 4 x 3 vãos
const HALF_Z = (3 * KEN) / 2;
const DOOR = [-1.51, -0.31]; // vão da porta (x)
const DOOR_X = (DOOR[0] + DOOR[1]) / 2;
const HISASHI_Z = HALF_Z + 1.8; // borda da aba baixa da frente
const HISASHI_LIP = 2.8; // topo da aba de colisão dela
const EAVE = 0.9; // beiral do telhado principal além das paredes
const BUDGET = 8000;
/** O terreno da casa no mapa: meias medidas 8 x 7, e ela cabe em ±7 x ±6. */
const SITE = [7, 6];

/** Distância até a primeira coisa sólida a partir de `from`, na direção `dir` (NaN se nada). */
function hitDist(sim: PlayerSim, from: THREE.Vector3, dir: THREE.Vector3, max = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray(from, dir), max, true);
  return hit ? hit.timeOfImpact : NaN;
}

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  return from - hitDist(sim, new THREE.Vector3(x, from, z), new THREE.Vector3(0, -1, 0), 60);
}

/** Chão plano + a colisão da casa na origem. */
function yard() {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), 'smith-house');
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

/** Pula (com o movimento que já estiver no input) e espera ficar pendurada; depois sobe. */
function hangAndClimb(sim: PlayerSim, what: string): void {
  sim.press('jump');
  for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  expect(sim.player.state, `pendurada em ${what}`).toBe('hang');
  sim.move(0, 0);
  sim.press('jump');
  sim.step(0.9);
  expect(sim.player.state, `em cima de ${what}`).toBe('move');
}

describe('arquivo da casa de ferreiro', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem a peça com malha, colisão e detalhe, tudo na origem', () => {
    expect(names.sort()).toEqual(['smith-house', 'smith-house_col', 'smith-house_detail']);
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it('fica dentro do orçamento, com colisão convexa e simples e a origem no chão', () => {
    const total = triangleCount(glb, 'smith-house') + triangleCount(glb, 'smith-house_detail');
    expect(total).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, 'smith-house_col')).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, 'smith-house');
    expect(solids.hulls).toBeGreaterThan(5);
    expect(solids.looseTriangles).toBe(0);
    const box = bounds(glb, 'smith-house');
    expect(box.min[1]).toBeGreaterThan(-0.02);
    expect(box.min[1]).toBeLessThan(0.05);
  });

  it('só usa os materiais compartilhados (com o basalto de Homura), sem textura dentro do arquivo, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    const used = glb.json.materials.map((m: any) => m.name as string);
    for (const m of used) expect(allowed, m).toContain(m);
    // base de basalto, telha (o telhado detalhado usa a lisa, com as fiadas modeladas), reboco e o pano da cortina
    for (const m of ['arch-basalt', 'arch-tile', 'arch-plaster', 'arch-cloth']) expect(used, m).toContain(m);
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it('cabe no terreno (±7 x ±6 m) e tem o tamanho de um sobrado baixo', () => {
    for (const node of ['smith-house', 'smith-house_detail', 'smith-house_col']) {
      const box = bounds(glb, node);
      expect(box.min[0], node).toBeGreaterThan(-SITE[0]);
      expect(box.max[0], node).toBeLessThan(SITE[0]);
      expect(box.min[2], node).toBeGreaterThan(-SITE[1]);
      expect(box.max[2], node).toBeLessThan(SITE[1]);
    }
    const col = bounds(glb, 'smith-house_col');
    expect(col.min[2]).toBeCloseTo(-HALF_Z - EAVE, 1); // o beiral de trás
    expect(col.max[2]).toBeCloseTo(HISASHI_Z, 1); // a aba baixa é o que mais avança na frente
    const house = bounds(glb, 'smith-house');
    expect(house.max[1]).toBeGreaterThan(6.0);
    expect(house.max[1]).toBeLessThan(7.2);
  });
});

describe('casa de ferreiro no jogo', () => {
  let sim: PlayerSim;

  beforeAll(async () => {
    sim = await yard();
    sim.placeAt(0, 20);
  });

  it('o vão da porta tem pelo menos 1,0 x 2,2 m livres na colisão', () => {
    sim.placeAt(0, 20);
    for (const z of [HALF_Z - 0.1, HALF_Z + 0.1]) {
      const up = hitDist(sim, new THREE.Vector3(DOOR_X, 0.05, z), new THREE.Vector3(0, 1, 0));
      expect(up + 0.05, `altura livre em z = ${z}`).toBeGreaterThanOrEqual(2.2);
      for (const y of [0.3, 1.2, 2.15]) {
        const left = hitDist(sim, new THREE.Vector3(DOOR_X, y, z), new THREE.Vector3(-1, 0, 0));
        const right = hitDist(sim, new THREE.Vector3(DOOR_X, y, z), new THREE.Vector3(1, 0, 0));
        expect(left + right, `largura livre a ${y} m`).toBeGreaterThanOrEqual(1.0);
      }
    }
  });

  it('entra pela porta, anda até a parede do fundo e sai de novo', () => {
    sim.placeAt(DOOR_X, 9);
    sim.move(0, 1);
    sim.step(6);
    let f = sim.feet;
    expect(f.z, 'dentro da casa').toBeLessThan(-HALF_Z + 0.8); // chegou ao fundo
    expect(f.z, 'a parede do fundo segura').toBeGreaterThan(-HALF_Z);
    expect(Math.abs(f.x - DOOR_X), 'em linha reta: nada no caminho').toBeLessThan(0.15);
    expect(f.y).toBeLessThan(0.1);
    sim.move(0, -1);
    sim.step(5);
    f = sim.feet;
    expect(f.z, 'saiu pela porta').toBeGreaterThan(HISASHI_Z);
    expect(Math.abs(f.x - DOOR_X)).toBeLessThan(0.15);
  });

  it('dentro, as paredes seguram dos lados e o fogão é sólido', () => {
    sim.placeAt(DOOR_X, 0.5);
    sim.move(1, 0);
    sim.step(4);
    expect(sim.feet.x).toBeLessThan(HALF_X);
    expect(sim.feet.x).toBeGreaterThan(HALF_X - 0.7);
    sim.move(-1, 0);
    sim.step(5);
    expect(sim.feet.x).toBeGreaterThan(-HALF_X);
    expect(sim.feet.x).toBeLessThan(-HALF_X + 0.7);
    // do meio da casa para o canto do fogão: para antes dele
    sim.placeAt(-2.6, 0.2);
    sim.move(0, 1);
    sim.step(3);
    expect(sim.feet.z).toBeGreaterThan(-HALF_Z + 0.9);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it.each([
    ['fundos', 0, -10, 0, -1],
    ['frente, pela janela de grade', 2.7, 10, 0, 1],
    ['frente, pelo tonel', -2.9, 10, 0, 1],
    ['lado direito', 12, -1, -1, 0],
    ['lado esquerdo', -12, -1, 1, 0],
  ])('a parede segura a Nagi por fora (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(6);
    const f = sim.feet;
    const inside = Math.abs(f.x) < HALF_X - 0.1 && Math.abs(f.z) < HALF_Z - 0.1;
    expect(inside).toBe(false);
    expect(Math.abs(f.x)).toBeLessThan(HALF_X + 0.8); // chegou até a casa
    expect(Math.abs(f.z)).toBeLessThan(HISASHI_Z + 0.2);
    expect(f.y).toBeLessThan(0.1);
  });

  it('a aba baixa fica ao alcance do pulo e passa por cima da cabeça de quem anda na fachada', () => {
    sim.placeAt(0, 20);
    const lip = topAt(sim, 1.0, HISASHI_Z - 0.3);
    expect(lip).toBeCloseTo(HISASHI_LIP, 1);
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    for (const x of [DOOR_X, 1.0, 3.0]) {
      const up = hitDist(sim, new THREE.Vector3(x, 0.05, HALF_Z + 0.9), new THREE.Vector3(0, 1, 0));
      expect(up + 0.05, `livre debaixo da aba em x = ${x}`).toBeGreaterThan(2.2);
    }
    // anda debaixo da aba, da porta até a ponta da direita, sem bater em nada
    sim.placeAt(DOOR_X + 0.3, HALF_Z + 0.75);
    sim.move(1, 0);
    for (let i = 0; i < 400 && sim.feet.x < HALF_X; i++) {
      sim.step(1 / 60);
      expect(sim.player.grounded).toBe(true);
    }
    expect(sim.feet.x).toBeGreaterThan(HALF_X - 0.05);
    expect(Math.abs(sim.feet.z - (HALF_Z + 0.75))).toBeLessThan(0.15);
  });

  it('do chão, pendura na aba baixa, sobe, pendura no beiral do telhado principal, sobe e anda até a cumeeira', () => {
    // 1. corre para a fachada, pula a 1,2 m da borda da aba e se pendura
    sim.placeAt(1.0, HISASHI_Z + 5);
    sim.move(0, 1);
    for (let i = 0; i < 600 && sim.feet.z > HISASHI_Z + 1.2; i++) sim.step(1 / 60);
    hangAndClimb(sim, 'na aba baixa');
    expect(sim.feet.y).toBeCloseTo(HISASHI_LIP, 1);
    expect(sim.feet.z).toBeLessThan(HISASHI_Z);

    // 2. anda na aba até o peito encostar no beiral de cima e se pendura nele
    sim.move(0, 1);
    sim.step(1.5);
    expect(sim.player.grounded, 'em pé na aba baixa').toBe(true);
    expect(sim.feet.y).toBeCloseTo(HISASHI_LIP, 1);
    expect(sim.feet.z, 'o beiral de cima segura').toBeGreaterThan(HALF_Z + EAVE);
    const low = sim.feet.y;
    hangAndClimb(sim, 'no beiral do telhado principal');
    const lip = sim.feet.y;
    expect(lip - low, 'de uma aba para a outra').toBeGreaterThan(1.7);
    expect(lip - low).toBeLessThan(3.0);
    expect(sim.feet.z).toBeLessThan(HALF_Z + EAVE);

    // 3. anda pela água da frente até a cumeeira
    sim.move(0, 1);
    let top = lip;
    for (let i = 0; i < 700 && sim.feet.z > 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(sim.feet.z).toBeLessThan(0.15);
    expect(top).toBeGreaterThan(lip + 1.4); // a cumeeira fica ~1,6 m acima da aba
  });
});
