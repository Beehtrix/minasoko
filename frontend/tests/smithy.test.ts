import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Forja de Homura (tools/blender/build-smithy.py): a forja do ferreiro (`smithy`) e a cuba de
 * temperar com o banco de amolar (`quench-trough`) no mesmo .glb.
 */
const PATH = modelPath('smithy');
const KEN = 1.82;
const HALF_X = (4 * KEN) / 2; // paredes: 4 x 3 vãos
const HALF_Z = (3 * KEN) / 2;
const EAVE = 0.9; // beiral além das paredes
const OPEN_X = KEN - 0.09; // o vão largo da frente vai de -OPEN_X a OPEN_X
/** Limite de triângulos (malha + detalhe) de cada peça: oficina até 8.000, miúdo de cena até 3.000. */
const BUDGET: Record<string, number> = { smithy: 8000, 'quench-trough': 3000 };
/** Terreno da forja (meias medidas 7 x 6): a peça fica a ~1 m das bordas. */
const SITE = { x: 6, z: 5 };

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? from - hit.timeOfImpact : NaN;
}

/** Altura da primeira coisa sólida acima de (x, from, z). */
function ceilingAt(sim: PlayerSim, x: number, z: number, from = 0.1): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: from, z }, { x: 0, y: 1, z: 0 }), 20, true);
  return hit ? from + hit.timeOfImpact : Infinity;
}

/** Chão plano + a colisão de uma peça na origem. */
function yard(piece: string) {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
      addCollision(physics, readGlb(PATH), piece);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

/**
 * Do chão, a 5 m do beiral, corre contra ele pelo lado dado (eixo e sinal), pula a 1,2 m da borda,
 * pendura e sobe. Devolve a altura dos pés em cima da aba. `edge` = meia largura do beiral.
 */
function climbEave(sim: PlayerSim, axis: 'x' | 'z', sign: number, off: number, edge: number): number {
  const dist = (): number => (axis === 'x' ? sim.feet.x : sim.feet.z) * sign;
  if (axis === 'x') sim.placeAt(sign * (edge + 5), off);
  else sim.placeAt(off, sign * (edge + 5));
  if (axis === 'x') sim.move(-sign, 0);
  else sim.move(0, sign);
  for (let i = 0; i < 600 && dist() > edge + 1.2; i++) sim.step(1 / 60);
  sim.press('jump');
  for (let i = 0; i < 90 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  expect(sim.player.state, 'pendurada no beiral').toBe('hang');
  sim.move(0, 0);
  sim.press('jump');
  sim.step(0.9);
  expect(sim.player.state, 'em cima do beiral').toBe('move');
  return sim.feet.y;
}

describe('arquivo da forja', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem as duas peças, cada uma com malha, colisão e detalhe na origem', () => {
    const pieces = names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'));
    expect(pieces.sort()).toEqual(['quench-trough', 'smithy']);
    for (const piece of pieces) {
      expect(names).toContain(`${piece}_col`);
      expect(names).toContain(`${piece}_detail`);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
    }
  });

  it.each(Object.keys(BUDGET))('%s: dentro do orçamento, com colisão convexa e simples e origem no chão', (piece) => {
    const total = triangleCount(glb, piece) + triangleCount(glb, `${piece}_detail`);
    expect(total).toBeLessThanOrEqual(BUDGET[piece]);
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

  it('só usa os materiais compartilhados, sem textura dentro do arquivo, e é leve', () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    const used = glb.json.materials.map((m: { name: string }) => m.name);
    expect(used).toContain('arch-basalt'); // pedra de lava de Homura
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it('a forja tem 4 x 3 vãos, cabe no terreno com folga e a cuba tem ~3 x 1 m', () => {
    const house = bounds(glb, 'smithy_col');
    expect(house.max[0]).toBeCloseTo(HALF_X + EAVE, 1); // o beiral é o que mais avança em +x
    expect(house.min[2]).toBeCloseTo(-HALF_Z - EAVE, 1);
    expect(house.max[2]).toBeCloseTo(HALF_Z + EAVE, 1);
    for (const node of ['smithy', 'smithy_detail', 'smithy_col']) {
      const b = bounds(glb, node);
      expect(Math.max(-b.min[0], b.max[0]), `${node} em x`).toBeLessThan(SITE.x - 1);
      expect(Math.max(-b.min[2], b.max[2]), `${node} em z`).toBeLessThan(SITE.z - 1);
      expect(b.max[1]).toBeLessThan(5.5);
    }
    const trough = bounds(glb, 'quench-trough');
    expect(trough.max[0] - trough.min[0]).toBeGreaterThan(2.6);
    expect(trough.max[0] - trough.min[0]).toBeLessThan(3.3);
    expect(trough.max[2] - trough.min[2]).toBeLessThan(1.3);
    expect(trough.max[1]).toBeLessThan(0.9);
  });
});

describe('forja no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard('smithy');
    sim.placeAt(0, 20);
    lip = topAt(sim, 1.5, HALF_Z + EAVE - 0.3);
  });

  it.each([
    ['fundos', 1.5, -10, 0, -1],
    ['lado direito', 12, 0, -1, 0],
    ['lado esquerdo', -12, -1.2, 1, 0],
    ['frente, na porta aberta da esquerda', -2.8, 10, 0, 1],
    ['frente, na porta aberta da direita', 2.8, 10, 0, 1],
  ])('a parede segura a Nagi (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(6);
    const f = sim.feet;
    const inside = Math.abs(f.x) < HALF_X - 0.1 && Math.abs(f.z) < HALF_Z - 0.1;
    expect(inside).toBe(false);
    expect(Math.abs(f.x)).toBeLessThan(HALF_X + 0.7); // chegou até a parede
    expect(Math.abs(f.z)).toBeLessThan(HALF_Z + 0.7);
    expect(f.y).toBeLessThan(0.1);
  });

  it('o vão da frente tem 3,4 m de largura e mais de 2,2 m livres por cima', () => {
    sim.placeAt(0, 20);
    for (const x of [-OPEN_X + 0.4, 0, OPEN_X - 0.4]) {
      expect(topAt(sim, x, HALF_Z, 2.2), `chão livre em x = ${x}`).toBeLessThan(0.1);
      expect(ceilingAt(sim, x, HALF_Z), `teto em x = ${x}`).toBeGreaterThan(2.2);
      expect(ceilingAt(sim, x, 0), `teto lá dentro em x = ${x}`).toBeGreaterThan(2.2);
    }
  });

  it('entra andando pelo vão largo sem bater a cabeça e anda pelo chão de terra até as tinas', () => {
    sim.placeAt(1.0, 8);
    sim.move(0, 1);
    for (let i = 0; i < 360; i++) {
      sim.step(1 / 60);
      expect(sim.player.grounded, `no chão em z = ${sim.feet.z.toFixed(2)}`).toBe(true);
      expect(sim.feet.y, `altura em z = ${sim.feet.z.toFixed(2)}`).toBeLessThan(0.1);
    }
    expect(sim.feet.z).toBeLessThan(-0.5); // passou do vão e atravessou a sala
    expect(sim.feet.z).toBeGreaterThan(-1.3); // parou no bloco do fole e das tinas
    expect(Math.abs(sim.feet.x - 1.0)).toBeLessThan(0.15); // em linha reta
    // e sai correndo
    sim.move(0, -1);
    sim.input.sprint = true;
    sim.step(2.5);
    expect(sim.feet.z).toBeGreaterThan(HALF_Z + 1);
  });

  it('a bigorna é sólida', () => {
    sim.placeAt(-0.35, 1.5);
    sim.move(0, 1);
    sim.step(3);
    expect(sim.feet.z).toBeGreaterThan(-0.3); // parou na frente do toco
    expect(sim.feet.z).toBeLessThan(0.3);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('a fornalha é sólida', () => {
    sim.placeAt(-1.15, 1.5);
    sim.move(0, 1);
    sim.step(4);
    expect(sim.feet.z).toBeGreaterThan(-1.4); // parou na boca da fornalha
    expect(sim.feet.z).toBeLessThan(-0.85);
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it('a aba do beiral fica ao alcance do pulo e acima da cabeça de quem passa por baixo', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    expect(lip - 0.45).toBeGreaterThan(2.2);
  });

  it.each([
    ['frente', 'z', 1, 1.5, HALF_Z + EAVE],
    ['fundos', 'z', -1, 1.5, HALF_Z + EAVE],
  ] as const)('do chão, pendura no beiral, sobe e anda até a cumeeira pelo lado: %s', (_side, axis, sign, off, edge) => {
    const top0 = climbEave(sim, axis, sign, off, edge);
    expect(top0).toBeCloseTo(lip, 1);
    sim.move(0, sign);
    let top = top0;
    for (let i = 0; i < 700 && sim.feet.z * sign > 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(sim.feet.z * sign).toBeLessThan(0.15); // chegou ao alto
    expect(top).toBeGreaterThan(lip + 1.6); // a cumeeira fica ~1,8 m acima da aba
  });

  it.each([
    ['direita', 1, 1.0],
    ['esquerda', -1, -1.2],
  ] as const)('pela ponta (%s), pendura no beiral, sobe e anda pela água da ponta até a empena', (_side, sign, off) => {
    const top0 = climbEave(sim, 'x', sign, off, HALF_X + EAVE);
    expect(top0).toBeCloseTo(lip, 1);
    sim.move(-sign, 0);
    let top = top0;
    // sobe a água da ponta até encostar na empena do irimoya (~1 m de degrau até a cumeeira)
    for (let i = 0; i < 40; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, 'anda no telhado, sem escorregar').toBe(true);
    }
    expect(sim.feet.x * sign).toBeLessThan(3.3); // chegou na empena
    sim.step(1.5); // empurrando a empena ela escorrega de lado para a água da frente ou de trás
    top = Math.max(top, sim.feet.y);
    sim.move(0, 0);
    sim.step(0.5);
    expect(top).toBeGreaterThan(lip + 0.5);
    expect(sim.feet.y, 'continua no telhado').toBeGreaterThan(lip - 0.1);
  });

  it('sobe andando no monte de carvão encostado na parede da esquerda', () => {
    sim.placeAt(-8, 1.5);
    sim.move(1, 0);
    let top = 0;
    for (let i = 0; i < 300; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
    }
    expect(top).toBeGreaterThan(0.4);
    expect(sim.feet.x).toBeLessThan(-HALF_X); // a parede segura em cima do monte
  });

  it('o feixe de barras de ferro é sólido e ela não sobe nele', () => {
    sim.placeAt(8, -1.7);
    sim.move(-1, 0);
    sim.step(4);
    expect(sim.feet.x).toBeGreaterThan(HALF_X + 0.3);
    expect(sim.feet.x).toBeLessThan(HALF_X + 1.2);
    expect(sim.feet.y).toBeLessThan(0.4);
  });
});

describe('cuba de temperar no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await yard('quench-trough');
    sim.step(1 / 60);
  });

  it.each([
    ['frente', -0.45, 5, 0, 1],
    ['fundos', -0.45, -5, 0, -1],
    ['ponta da cuba', -6, 0, 1, 0],
    ['banco de amolar', 6, 0, -1, 0],
  ])('é sólida: a Nagi não atravessa (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    const f = sim.feet;
    expect(Math.abs(f.x - x) + Math.abs(f.z - z)).toBeGreaterThan(3); // andou até ela
    expect(Math.abs(f.z) > 0.36 || f.x < -1.45 || f.x > 1.4).toBe(true); // e ficou do lado de fora
    expect(f.y).toBeLessThan(0.1);
  });
});
