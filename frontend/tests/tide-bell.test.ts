import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, modelPath, nodeNames, readGlb, readMesh, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Sino da maré (tools/blender/build-tide-bell.py): sino de bronze num pórtico de dois postes, na
 * beira do Alagado. A Nagi bate com o badalo e a maré corre para a próxima virada. O badalo e o sino
 * são nós soltos que o jogo gira; as medidas abaixo são as do script.
 */
const PATH = modelPath('tide-bell');
const PIECE = 'tide-bell';
const BUDGET = 2500;
const STRIKER = `${PIECE}_striker`;
const BELL = `${PIECE}_bell`;
/** Pivô do badalo: linha dos olhais na travessa da frente, eixo x. */
const STRIKER_PIVOT = { y: 2.0, z: 0.66 };
/** Pivô do sino: o pino de ferro que passa no arco da alça, eixo x. */
const BELL_PIVOT = { y: 1.735, z: 0 };
/** Onde a Nagi para para bater, olhando para -z. */
const NAGI = { x: 0, z: 1.7 };
const NAGI_RADIUS = 0.35;
/** Quanto ela puxa o badalo para trás (rotation.x negativo). */
const PULL = -25;
const POST_X = 0.8;
const DECK = { x: 1.1, z: 0.5, y: 0.2 };

/** Vértices de um nó girados de `deg` graus em torno do eixo x que passa por (y, z) do pivô. */
function turned(node: string, deg: number, pivot: { y: number; z: number }, only?: (mat: string) => boolean): THREE.Vector3[] {
  const glb = readGlb(PATH);
  const { positions, indices, materials } = readMesh(glb, node);
  const keep = new Set<number>();
  for (let t = 0; t < materials.length; t++) {
    if (only && !only(materials[t])) continue;
    for (let k = 0; k < 3; k++) keep.add(indices[t * 3 + k]);
  }
  const rot = new THREE.Matrix4().makeRotationX(THREE.MathUtils.degToRad(deg));
  const out: THREE.Vector3[] = [];
  for (const i of keep) {
    const p = new THREE.Vector3(positions[i * 3], positions[i * 3 + 1] - pivot.y, positions[i * 3 + 2] - pivot.z);
    p.applyMatrix4(rot);
    out.push(p.add(new THREE.Vector3(0, pivot.y, pivot.z)));
  }
  return out;
}

const isLog = (mat: string): boolean => mat === 'arch-wood' || mat === 'arch-wood-dark';

/** Altura da primeira coisa sólida abaixo de (x, 30, z). */
function topAt(sim: PlayerSim, x: number, z: number): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: 30, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? 30 - hit.timeOfImpact : NaN;
}

/** Algo sólido no segmento vertical de (x, y0, z) a (x, y1, z)? */
function solidAbove(sim: PlayerSim, x: number, z: number, y0: number, y1: number): boolean {
  return sim.physics.world.castRay(new RAPIER.Ray({ x, y: y0, z }, { x: 0, y: 1, z: 0 }), y1 - y0, true) !== null;
}

/** Anda (trote) até (x, z), no nível em que está. Devolve se chegou. */
function runTo(sim: PlayerSim, x: number, z: number, seconds = 6): boolean {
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

describe('arquivo do sino da maré (gerado por tools/blender/build-tide-bell.py)', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem a peça, o detalhe, a colisão e os dois nós soltos (badalo e sino), filhos da peça e na origem', () => {
    for (const n of [PIECE, `${PIECE}_col`, `${PIECE}_detail`, STRIKER, BELL]) expect(names).toContain(n);
    const root = glb.json.nodes.find((n: any) => n.name === PIECE);
    for (const child of [STRIKER, BELL, `${PIECE}_detail`]) {
      expect(root.children, child).toContain(names.indexOf(child));
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
      expect(node.rotation, `${node.name} sem giro`).toBeUndefined();
    }
  });

  it('dentro do orçamento, colisão simples e convexa, só os materiais compartilhados', () => {
    const total = [PIECE, `${PIECE}_detail`, STRIKER, BELL].reduce((sum, n) => sum + triangleCount(glb, n), 0);
    expect(total).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, BELL)).toBeGreaterThan(400);
    expect(triangleCount(glb, STRIKER)).toBeGreaterThan(100);
    expect(triangleCount(glb, `${PIECE}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, PIECE);
    expect(solids.hulls).toBe(3); // tablado e os dois postes
    expect(solids.looseTriangles).toBe(0);
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
  });

  it('medidas: pórtico de ~2,6 m no chão, sino de ~0,6 m com boca de 0,45 m', () => {
    const all = bounds(glb, PIECE);
    expect(all.min[1]).toBeGreaterThan(-0.02);
    expect(all.min[1]).toBeLessThan(0.05);
    expect(all.max[1]).toBeGreaterThan(2.4);
    expect(all.max[1]).toBeLessThan(2.8);
    const bell = bounds(glb, BELL);
    expect(bell.max[1] - bell.min[1]).toBeGreaterThan(0.55);
    expect(bell.max[1] - bell.min[1]).toBeLessThan(0.7);
    expect(bell.max[0] - bell.min[0]).toBeGreaterThan(0.44);
    expect(bell.max[0] - bell.min[0]).toBeLessThan(0.48);
    // O pino (pivô do sino) passa dentro do arco da alça, no alto do sino
    expect(BELL_PIVOT.y).toBeGreaterThan(bell.max[1] - 0.07);
    expect(BELL_PIVOT.y).toBeLessThan(bell.max[1]);
    // As cordas do badalo sobem até os olhais, na linha do pivô
    const striker = bounds(glb, STRIKER);
    expect(striker.max[1]).toBeCloseTo(STRIKER_PIVOT.y, 1);
    expect(striker.max[1]).toBeLessThanOrEqual(STRIKER_PIVOT.y);
  });

  it('o badalo encosta no sino com poucos graus de giro (+x), e puxado não alcança a Nagi', () => {
    const bellFront = Math.max(...turned(BELL, 0, BELL_PIVOT).map((p) => p.z));
    const gap = (deg: number): number => Math.min(...turned(STRIKER, deg, STRIKER_PIVOT, isLog).map((p) => p.z)) - bellFront;
    expect(gap(0)).toBeGreaterThan(0.02); // parado, não encosta
    expect(gap(0)).toBeLessThan(0.06);
    expect(gap(5)).toBeLessThan(0); // girando para +x ele vai ao sino
    // Puxado para trás (-25°), a ponta do tronco fica na frente do peito dela
    const back = Math.max(...turned(STRIKER, PULL, STRIKER_PIVOT, isLog).map((p) => p.z));
    expect(back).toBeLessThan(NAGI.z - NAGI_RADIUS);
    // e, parado, nem a corda de puxar chega nela
    expect(bounds(glb, STRIKER).max[2]).toBeLessThan(NAGI.z - NAGI_RADIUS);
  });
});

describe('sino da maré no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await PlayerSim.create({
      level: (physics) => {
        physics.addFixedBox(new THREE.Vector3(200, 1, 200), new THREE.Vector3(0, -0.5, 0));
        addCollision(physics, readGlb(PATH), PIECE);
        return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
      },
    });
    sim.step(1 / 60);
  });

  it('o sino, o badalo e o telhado não têm colisão; o tablado tem 0,2 m', () => {
    const across = (y: number, z: number, x0: number, x1: number): boolean =>
      sim.physics.world.castRay(new RAPIER.Ray({ x: x0, y, z }, { x: 1, y: 0, z: 0 }), x1 - x0, true) !== null;
    expect(across(1.4, 0, -0.6, 0.6)).toBe(false); // pelo sino, entre os postes
    expect(across(1.4, STRIKER_PIVOT.z, -3, 3)).toBe(false); // pelo badalo, de lado a lado
    expect(across(1.4, 0, -3, 0)).toBe(true); // o poste da esquerda segura
    expect(topAt(sim, 0.4, 0.3)).toBeCloseTo(DECK.y, 2);
    expect(solidAbove(sim, 0, 1.0, 0.05, 5)).toBe(false); // debaixo do telhado e do badalo, nada
    expect(solidAbove(sim, 0, 0, DECK.y + 0.01, 5)).toBe(false); // debaixo do sino, nada
    expect(topAt(sim, NAGI.x, NAGI.z)).toBeCloseTo(0, 2); // o lugar de bater fica no chão, fora do beiral
  });

  it.each([
    ['de frente', 0, 6],
    ['pela direita', 4, 2.2],
    ['pela esquerda', -4, 1.2],
  ] as const)('chega andando ao lugar de bater (%s) e fica ali parada, no chão', (_way, x, z) => {
    sim.placeAt(x, z);
    sim.input.walk = true; // anda (sem o embalo do trote) para parar no lugar
    expect(runTo(sim, NAGI.x, NAGI.z, 10), `parou em ${sim.feet.x.toFixed(2)}, ${sim.feet.z.toFixed(2)}`).toBe(true);
    sim.input.walk = false;
    sim.step(0.5);
    expect(sim.feet.y).toBeLessThan(0.05);
    expect(Math.hypot(sim.feet.x - NAGI.x, sim.feet.z - NAGI.z)).toBeLessThan(0.25);
    // A cápsula dela não chega no badalo parado
    expect(sim.feet.z - NAGI_RADIUS).toBeGreaterThan(bounds(readGlb(PATH), STRIKER).max[2]);
  });

  it('pular no lugar de bater não pendura no beiral nem bate em nada', () => {
    sim.placeAt(NAGI.x, NAGI.z);
    sim.press('jump');
    let peak = 0;
    for (let i = 0; i < 90; i++) {
      sim.step(1 / 60);
      peak = Math.max(peak, sim.feet.y);
      expect(sim.player.state).not.toBe('hang');
    }
    expect(peak).toBeGreaterThan(1.2); // pulo livre
    expect(sim.feet.y).toBeLessThan(0.05);
  });

  it('os postes seguram de lado', () => {
    for (const side of [1, -1]) {
      sim.placeAt(side * 4, 0);
      sim.move(-side, 0);
      sim.step(3);
      // para no poste (ou na beira do tablado, que fica 0,22 m além dele: sem espaço para o degrau)
      expect(Math.abs(sim.feet.x), `lado ${side}`).toBeGreaterThan(POST_X + 0.08 + NAGI_RADIUS - 0.05);
      expect(Math.abs(sim.feet.x), `lado ${side}`).toBeLessThan(DECK.x + NAGI_RADIUS + 0.05);
    }
  });

  it('sobe no tablado andando e atravessa o pórtico de frente para trás (entre o sino e o poste)', () => {
    sim.placeAt(0.3, 4);
    let onDeck = 0;
    sim.onStep = () => {
      if (Math.abs(sim.feet.z) < DECK.z - 0.3) onDeck = Math.max(onDeck, sim.feet.y);
    };
    try {
      sim.move(0, 1);
      sim.step(4);
    } finally {
      sim.onStep = null;
    }
    expect(onDeck).toBeCloseTo(DECK.y, 1);
    expect(sim.feet.z).toBeLessThan(-2);
    expect(sim.feet.x).toBeCloseTo(0.3, 1);
  });
});
