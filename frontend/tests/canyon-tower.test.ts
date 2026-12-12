import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Torre de vigia do cânion (Iwane): tools/blender/build-canyon-tower.py. As medidas abaixo são as
 * do script: base de pedra seca em talude, degrau de pedra na frente, estrutura de madeira com um
 * patamar e a plataforma coberta, subida só pendurando-se nas bordas.
 */
const PATH = modelPath('canyon-tower');
const PIECE = 'canyon-tower';
const BUDGET = 13000; // marco
const SITE_HALF = 4.5; // terreno de meias medidas 5,5 x 5,5, com 1 m de folga
const FOOT = 2.62; // meia largura da base no chão
const BATTER = 0.1; // talude: a parede entra 10 cm por metro
const STEP = 2.1; // degrau de pedra (frente, à direita)
const STEP_X = 0.5; // meio do degrau
const STEP_FRONT = 3.6; // frente do degrau, no chão
const TOP = 4.2; // topo da base
const LANDING = 6.8; // patamar de madeira (metade oeste)
const DECK = 9.4; // plataforma
const HALF = 1.75; // meia largura da plataforma
const NOTCH_Z = -0.1; // alçapão: canto da frente à esquerda (x < 0, z > NOTCH_Z)
const JUMP = 1.4; // o pulo da Nagi
/** Degrau de um patamar ao seguinte que ela vence pendurando-se (S.LEDGE_STEP). */
const LEDGE_STEP = [1.7, 3.0];

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? from - hit.timeOfImpact : NaN;
}

/** Chão plano + a colisão da torre na origem. */
function yard() {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), PIECE);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

describe.skipIf(!glbExists(PATH))('arquivo da torre do cânion', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem uma peça, com malha, colisão e detalhe na origem', () => {
    expect(names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'))).toEqual([PIECE]);
    expect(names).toContain(`${PIECE}_col`);
    expect(names).toContain(`${PIECE}_detail`);
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it('dentro do orçamento de marco, com colisão convexa e simples e origem no chão', () => {
    expect(triangleCount(glb, PIECE) + triangleCount(glb, `${PIECE}_detail`)).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, PIECE)).toBeGreaterThan(8);
    expect(triangleCount(glb, `${PIECE}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, PIECE);
    expect(solids.hulls).toBeGreaterThan(0);
    expect(solids.looseTriangles).toBe(0);
    const box = bounds(glb, PIECE);
    expect(box.min[1]).toBeGreaterThan(-0.02);
    expect(box.min[1]).toBeLessThan(0.05);
    expect(box.min[0]).toBeLessThan(0);
    expect(box.max[0]).toBeGreaterThan(0);
    expect(box.min[2]).toBeLessThan(0);
    expect(box.max[2]).toBeGreaterThan(0);
  });

  it('só usa os materiais compartilhados (a base é de pedra seca), sem textura dentro do arquivo, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    const used = glb.json.materials.map((m: any) => m.name as string);
    for (const m of used) expect(allowed, m).toContain(m);
    expect(used).toContain('arch-drystone');
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it('cabe no terreno (±4,5 m) e é alta: plataforma a 9,4 m, a ponta do mastro passa de 13 m', () => {
    for (const node of [PIECE, `${PIECE}_detail`, `${PIECE}_col`]) {
      const box = bounds(glb, node);
      for (const k of [0, 2]) {
        expect(box.min[k], `${node}`).toBeGreaterThan(-SITE_HALF);
        expect(box.max[k], `${node}`).toBeLessThan(SITE_HALF);
      }
    }
    const tower = bounds(glb, PIECE);
    expect(tower.max[1]).toBeGreaterThan(13);
    expect(tower.max[1]).toBeLessThan(15);
  });
});

describe.skipIf(!glbExists(PATH))('torre do cânion no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard();
    sim.step(1 / 60);
  });

  /** Pula empurrando (mx, my), pendura e sobe. Devolve a altura dos pés no fim. */
  function hop(mx: number, my: number): number {
    sim.move(mx, my);
    sim.press('jump');
    for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
    expect(sim.player.state, 'pendurada na borda').toBe('hang');
    sim.move(0, 0);
    sim.press('jump');
    sim.step(1.0);
    expect(sim.player.state).toBe('move');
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

  /** Do chão, diante do degrau de pedra (deslocada `dx`), até a plataforma, conferindo cada patamar. */
  function climbToDeck(dx = 0): void {
    sim.placeAt(STEP_X + dx, STEP_FRONT + 0.8);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(hop(0, 1)).toBeCloseTo(STEP, 1); // chão -> degrau de pedra
    expect(hop(0, 1)).toBeCloseTo(TOP, 1); // degrau -> topo da base, pela parede em talude
    walkTo(0.8, 0.5);
    expect(sim.feet.y).toBeCloseTo(TOP, 1);
    expect(hop(-1, 0)).toBeCloseTo(LANDING, 1); // topo da base -> patamar (metade oeste)
    walkTo(-0.6, 0.8);
    expect(sim.feet.y).toBeCloseTo(LANDING, 1);
    expect(hop(1, 0)).toBeCloseTo(DECK, 1); // patamar -> plataforma, pelo alçapão
  }

  it('os patamares ficam onde se vê, cada um alto demais para o pulo e ao alcance de quem se pendura', () => {
    sim.placeAt(0, 30);
    const levels = [
      0,
      topAt(sim, STEP_X, STEP_FRONT - 0.5, 3), // degrau de pedra
      topAt(sim, 0.8, 0.5, 5.5), // topo da base, metade leste
      topAt(sim, -0.6, 0.8, 8), // patamar
      topAt(sim, 0.8, 0.8, 11), // plataforma
    ];
    expect(levels[1]).toBeCloseTo(STEP, 2);
    expect(levels[2]).toBeCloseTo(TOP, 2);
    expect(levels[3]).toBeCloseTo(LANDING, 2);
    expect(levels[4]).toBeCloseTo(DECK, 2);
    for (let i = 1; i < levels.length; i++) {
      const rise = levels[i] - levels[i - 1];
      expect(rise, `degrau ${i}`).toBeGreaterThan(JUMP + 0.25);
      expect(rise, `degrau ${i}`).toBeGreaterThanOrEqual(LEDGE_STEP[0]);
      expect(rise, `degrau ${i}`).toBeLessThanOrEqual(LEDGE_STEP[1]);
    }
    // O alçapão: pelo canto da frente à esquerda se vê o patamar lá embaixo
    expect(topAt(sim, -0.8, 0.8, 11)).toBeCloseTo(LANDING, 2);
  });

  it('a base é maciça e em talude: a colisão sobe em dois lances a prumo, o de cima mais recuado', () => {
    sim.placeAt(0, 30);
    // A colisão de cada lance fica na meia altura do talude da malha (parede inclinada vira chão
    // para o controle e prende a Nagi no ar); entre os dois, a cinta de lajes na altura do degrau
    const lower = FOOT - (BATTER * STEP) / 2;
    const upper = FOOT - (BATTER * (STEP + TOP)) / 2;
    for (const [x, z] of [[1, -1.2], [-1, 0.4], [-0.6, -1]]) {
      const [sx, sz] = [Math.sign(x), Math.sign(z)];
      expect(topAt(sim, sx * (upper - 0.05), z, 6)).toBeCloseTo(TOP, 2);
      expect(topAt(sim, sx * (upper + 0.05), z, 6)).toBeCloseTo(STEP, 2);
      expect(topAt(sim, sx * (lower + 0.05), z, 6)).toBeCloseTo(0, 2);
      expect(topAt(sim, x, sz * (upper + 0.05), 6)).toBeCloseTo(STEP, 2);
    }
    // e a malha tem mesmo o talude: mais larga no pé do que no topo
    const glb = readGlb(PATH);
    const mesh = bounds(glb, PIECE);
    expect(mesh.max[0]).toBeGreaterThan(FOOT - 0.01);
    expect(upper).toBeLessThan(lower - 0.2);
  });

  it.each([
    ['fundos', 0, -8, 0, -1],
    ['direita', 8, -1, -1, 0],
    ['esquerda', -8, 0.6, 1, 0],
    ['frente, ao lado do degrau', -1.4, 8, 0, 1],
  ])('a parede de pedra segura: andando e pulando contra ela, a Nagi fica no chão (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(4);
    let hung = false;
    for (let k = 0; k < 3; k++) {
      sim.press('jump');
      for (let i = 0; i < 90; i++) {
        sim.step(1 / 60);
        hung ||= sim.player.state === 'hang';
      }
    }
    sim.move(0, 0);
    sim.step(1);
    expect(hung, 'não alcança borda nenhuma').toBe(false);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(Math.max(Math.abs(sim.feet.x), Math.abs(sim.feet.z))).toBeGreaterThan(FOOT);
  });

  it.each([-0.35, 0, 0.35])('do chão chega à plataforma só se pendurando e subindo, patamar a patamar (desvio de %s m)', (dx) => {
    climbToDeck(dx);
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
    expect(sim.feet.x).toBeGreaterThan(0);
    expect(sim.feet.x).toBeLessThan(HALF);
    expect(Math.abs(sim.feet.z)).toBeLessThan(HALF);
  });

  it('anda pela plataforma em L de ponta a ponta, sempre no piso', () => {
    climbToDeck();
    // pelas bordas da plataforma, por dentro do guarda-corpo e dos pilares, contornando o alçapão
    for (const [x, z] of [[0.6, 1.25], [1.25, 0.2], [0.6, -1.25], [-0.6, -1.25], [-1.15, -0.7], [0.6, 0]]) {
      walkTo(x, z);
      expect(sim.player.grounded).toBe(true);
      expect(sim.feet.y).toBeCloseTo(DECK, 1);
    }
  });

  it('de pé na plataforma não bate a cabeça: 2 m livres até o telhado, que tem colisão', () => {
    sim.placeAt(0, 30);
    for (const [x, z] of [[0.8, 0.8], [0.8, -0.8], [-0.8, -0.8], [0.2, 0], [1.4, 1.4], [-1.4, -1.4]]) {
      const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: DECK + 0.05, z }, { x: 0, y: 1, z: 0 }), 20, true);
      expect(hit, `telhado sobre (${x}, ${z})`).not.toBeNull();
      expect(hit!.timeOfImpact).toBeGreaterThan(1.9);
      expect(hit!.timeOfImpact).toBeLessThan(3.4);
    }
    climbToDeck();
    walkTo(0.8, -0.6);
    expect(sim.player.collider.halfHeight()).toBeGreaterThan(0.5); // em pé, não agachada
    sim.press('jump');
    let top = sim.feet.y;
    for (let i = 0; i < 120; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
    }
    expect(top).toBeGreaterThan(DECK + 0.1);
    expect(top + 1.8).toBeLessThan(12.5); // não atravessa o telhado
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
  });

  it.each([
    ['direita', 0.8, 0, 1, 0],
    ['frente', 0.8, 0.6, 0, -1],
    ['fundos', 0.8, -0.8, 0, 1],
    ['esquerda', -0.8, -0.9, -1, 0],
    ['borda de trás do alçapão', -0.8, -0.9, 0, -1],
    ['quina da frente à direita, correndo', 0.6, 0.6, 0.7, -0.7],
  ] as const)('o guarda-corpo não a deixa cair andando (%s)', (_name, x, z, mx, my) => {
    climbToDeck();
    if (x < 0) walkTo(0.5, z); // contorna o alçapão pelo lado leste
    walkTo(x, z);
    sim.move(mx, my);
    sim.input.sprint = true;
    sim.step(2);
    sim.input.sprint = false;
    sim.move(0, 0);
    sim.step(0.5);
    expect(sim.feet.y).toBeCloseTo(DECK, 1);
    expect(Math.abs(sim.feet.x)).toBeLessThan(HALF);
    expect(Math.abs(sim.feet.z)).toBeLessThan(HALF);
    if (x < 0) expect(sim.feet.z, 'não cai pelo alçapão').toBeLessThan(NOTCH_Z);
  });

  it('o alçapão é o caminho de volta: andando por ele, ela desce para o patamar', () => {
    climbToDeck();
    walkTo(0.5, 0.8);
    sim.input.walk = true;
    sim.move(-1, 0);
    for (let i = 0; i < 120 && sim.feet.y > DECK - 0.5; i++) sim.step(1 / 60);
    sim.input.walk = false;
    sim.move(0, 0);
    sim.step(1.5);
    expect(sim.feet.y).toBeCloseTo(LANDING, 1);
    expect(sim.feet.x).toBeLessThan(0);
  });
});
