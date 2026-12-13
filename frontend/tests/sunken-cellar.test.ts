import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { playerConfig } from '../src/data/config';
import { addCollision, addCollisionAt, bounds, collisionSolids, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Porão de pedra meio afundado do Alagado e o baú do item (tools/blender/build-sunken-cellar.py).
 * A origem do porão é o nível 0 do mar; medidas como no script.
 */
const PATH = modelPath('sunken-cellar');
const BUDGET = { cellar: 7000, chest: 900 };
const OUT = { x: 2.5, z: 3.0 }; // meia planta por fora
const IN = { x: 1.8, back: -2.4, front: 2.4 }; // sala por dentro
const SILL = 0.45; // soleira = topo da ilhota
const FLOOR = -0.8; // piso de dentro
const DOOR_HALF = 0.5;
const CEIL = 2.38; // face de baixo das lajes e do lintel
const SAG_LOW = 2.14; // face de baixo da laje que cedeu (canto de trás, à direita)
const STAIR = { top: 2.75, foot: 1.1 }; // z do alto da escada (fim da soleira) e do pé
const CHEST = { x: 0, y: -0.6, z: -2.06 }; // base do baú sobre o altar
const HINGE = { y: 0.34, z: -0.25 }; // dobradiça da tampa (eixo x)
const TIDE_HIGH = 0.8;
const DIG = -1.0; // terreno rebaixado em volta da planta (grade de 2 m do jogo)
const PAD = { half: 1.1, end: 5.3 }; // patamar de pedra na frente da porta: x ±1,1, de z = 3,0 a 5,3

/** Altura da primeira coisa sólida abaixo de (x, y, z). */
function downAt(sim: PlayerSim, x: number, y: number, z: number): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y, z }, { x: 0, y: -1, z: 0 }), 30, true);
  return hit ? y - hit.timeOfImpact : NaN;
}

/** Altura da primeira coisa sólida acima de (x, y, z). */
function upAt(sim: PlayerSim, x: number, y: number, z: number): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y, z }, { x: 0, y: 1, z: 0 }), 30, true);
  return hit ? y + hit.timeOfImpact : NaN;
}

/**
 * A ilhota como o jogo vai deixar (grade de 2 m): chão em +0,45 dos lados, atrás e a partir de z = 5
 * na frente; rebaixado a -1,0 debaixo da planta e, na frente da porta, uma vala que sobe em rampa de
 * -1,0 (z = 3) a +0,45 (z = 5). O patamar de pedra do porão atravessa a vala. O porão na origem e o
 * baú no altar.
 */
function islet() {
  return PlayerSim.create({
    level: (physics) => {
      const top = SILL;
      const slab = (x0: number, z0: number, x1: number, z1: number, y: number) =>
        physics.addFixedBox(new THREE.Vector3(x1 - x0, 1, z1 - z0), new THREE.Vector3((x0 + x1) / 2, y - 0.5, (z0 + z1) / 2));
      slab(-40, 5, 40, 40, top); // frente, depois da vala
      slab(-40, -40, 40, -OUT.z, top); // fundo
      slab(-40, -OUT.z, -OUT.x, 5, top); // esquerda
      slab(OUT.x, -OUT.z, 40, 5, top); // direita
      slab(-OUT.x, -OUT.z, OUT.x, 5, DIG); // rebaixado debaixo da sala e da vala
      // a rampa da vala: de (z = 3, y = -1,0) a (z = 5, y = +0,45), em toda a largura da planta
      const rise = Math.atan2(top - DIG, 2);
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -rise);
      const n = new THREE.Vector3(0, Math.cos(rise), -Math.sin(rise));
      const mid = new THREE.Vector3(0, (top + DIG) / 2, 4).addScaledVector(n, -0.2);
      physics.addFixedBox(new THREE.Vector3(2 * OUT.x, 0.4, Math.hypot(2, top - DIG)), mid, q);
      const glb = readGlb(PATH);
      addCollision(physics, glb, 'sunken-cellar');
      addCollisionAt(physics, glb, 'sunken-cellar-chest', CHEST.x, CHEST.y, CHEST.z, 0);
      return { spawn: new THREE.Vector3(0, top + 0.1, 8), sync: () => {} };
    },
  });
}

/** Anda (trote, ou passo com `walk`) até (x, z). Devolve se chegou. */
function runTo(sim: PlayerSim, x: number, z: number, seconds = 6): boolean {
  for (let i = 0; i < seconds * 60; i++) {
    const dx = x - sim.feet.x;
    const dz = z - sim.feet.z;
    const d = Math.hypot(dx, dz);
    if (d < 0.15) {
      sim.move(0, 0);
      return true;
    }
    sim.move(dx / d, -dz / d);
    sim.step(1 / 60);
  }
  sim.move(0, 0);
  return false;
}

const where = (sim: PlayerSim): string => `em ${sim.feet.x.toFixed(2)}, ${sim.feet.y.toFixed(2)}, ${sim.feet.z.toFixed(2)}`;

describe('arquivo do porão afundado (gerado por tools/blender/build-sunken-cellar.py)', () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it('tem o porão (malha, detalhe e colisão) e o baú com a tampa em nó à parte, tudo na origem', () => {
    for (const n of ['sunken-cellar', 'sunken-cellar_detail', 'sunken-cellar_col', 'sunken-cellar-chest', 'sunken-cellar-chest_lid', 'sunken-cellar-chest_col']) {
      expect(names).toContain(n);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
      expect(node.rotation ?? [0, 0, 0, 1], `${node.name} sem giro`).toEqual([0, 0, 0, 1]);
    }
    // a tampa é filha do baú (o jogo a acha pelo nome e gira em volta da dobradiça)
    const chest = glb.json.nodes.find((n: any) => n.name === 'sunken-cellar-chest');
    const lid = glb.json.nodes.findIndex((n: any) => n.name === 'sunken-cellar-chest_lid');
    expect(chest.children).toContain(lid);
  });

  it('dentro do orçamento, colisão leve e em sólidos convexos, só materiais do kit', () => {
    const cellar = triangleCount(glb, 'sunken-cellar') + triangleCount(glb, 'sunken-cellar_detail');
    expect(cellar).toBeLessThanOrEqual(BUDGET.cellar);
    expect(cellar).toBeGreaterThan(2000);
    const chest = triangleCount(glb, 'sunken-cellar-chest') + triangleCount(glb, 'sunken-cellar-chest_lid');
    expect(chest).toBeLessThanOrEqual(BUDGET.chest);
    expect(triangleCount(glb, 'sunken-cellar-chest_lid')).toBeGreaterThan(20);
    for (const piece of ['sunken-cellar', 'sunken-cellar-chest']) {
      expect(triangleCount(glb, `${piece}_col`)).toBeLessThanOrEqual(160);
      const solids = collisionSolids(glb, piece);
      expect(solids.hulls).toBeGreaterThan(0);
      expect(solids.looseTriangles).toBe(0);
    }
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, 'col'] as string[];
    for (const m of glb.json.materials) expect(allowed, m.name).toContain(m.name);
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
  });

  it('a planta é a combinada: 5 x 6 m por fora, do fundo (-1,1) ao topo da frente (2,86), baú de 0,8 x 0,5 x 0,5', () => {
    const col = bounds(glb, 'sunken-cellar_col');
    expect(col.min[0]).toBeCloseTo(-OUT.x - 0.1, 1); // as lajes passam um pouco das paredes
    expect(col.max[0]).toBeCloseTo(OUT.x + 0.1, 1);
    expect(col.min[2]).toBeCloseTo(-OUT.z - 0.1, 1);
    expect(col.max[2]).toBeCloseTo(PAD.end, 2); // a soleira e o patamar, até z = 5,3
    expect(col.min[1]).toBeCloseTo(-1.1, 2);
    expect(col.max[1]).toBeCloseTo(2.86, 2); // capa da parede da frente
    const chest = bounds(glb, 'sunken-cellar-chest_col');
    expect(chest.max[0] - chest.min[0]).toBeCloseTo(0.8, 1);
    expect(chest.max[2] - chest.min[2]).toBeCloseTo(0.5, 1);
    expect(chest.min[1]).toBeCloseTo(0, 2);
    expect(chest.max[1]).toBeCloseTo(0.5, 2);
    // a tampa fica toda acima da dobradiça e chega na beirada de trás
    const lid = bounds(glb, 'sunken-cellar-chest_lid');
    expect(lid.min[1]).toBeGreaterThan(HINGE.y - 0.07);
    expect(lid.max[1]).toBeCloseTo(0.5, 2);
    expect(lid.min[2]).toBeLessThan(HINGE.z);
  });

  it('na maré alta (+0,8) a sala fica com 1,6 m de água: fundo demais para a Nagi', () => {
    expect(TIDE_HIGH - FLOOR).toBeCloseTo(1.6, 5);
    expect(TIDE_HIGH - FLOOR).toBeGreaterThan(playerConfig.wadeDepth);
  });
});

describe('porão afundado no jogo', () => {
  let sim: PlayerSim;
  beforeAll(async () => {
    sim = await islet();
    sim.step(1 / 60);
  });

  it('soleira em +0,45, piso em -0,80 e o vão da porta de 1,0 x 1,93 m', () => {
    expect(downAt(sim, 0, 3, OUT.z + 0.1)).toBeCloseTo(SILL, 2);
    // raios de baixo do teto (as lajes cobrem tudo)
    expect(downAt(sim, 0.5, 2, 0)).toBeCloseTo(FLOOR, 2);
    expect(downAt(sim, -1.4, 2, 1.8)).toBeCloseTo(FLOOR, 2); // ao lado da escada também
    // de dentro do vão, o lintel em 2,38 e as ombreiras a 0,5 do meio
    expect(upAt(sim, 0, SILL + 0.05, OUT.z - 0.1)).toBeCloseTo(CEIL, 2);
    const left = sim.physics.world.castRay(new RAPIER.Ray({ x: 0, y: 1.2, z: OUT.z - 0.1 }, { x: -1, y: 0, z: 0 }), 5, true);
    const right = sim.physics.world.castRay(new RAPIER.Ray({ x: 0, y: 1.2, z: OUT.z - 0.1 }, { x: 1, y: 0, z: 0 }), 5, true);
    expect(left!.timeOfImpact).toBeCloseTo(DOOR_HALF, 2);
    expect(right!.timeOfImpact).toBeCloseTo(DOOR_HALF, 2);
    // pé-direito: 3,18 m na sala e 2,94 debaixo da laje que cedeu
    expect(upAt(sim, -0.8, FLOOR + 0.05, 0)).toBeCloseTo(CEIL, 2);
    expect(upAt(sim, 1.0, FLOOR + 0.05, -1.5)).toBeCloseTo(SAG_LOW, 2);
  });

  it('a escada desce em rampa da soleira até o piso (degraus de 0,25 x 0,33, ~37 graus)', () => {
    const run = STAIR.top - STAIR.foot;
    expect(downAt(sim, 0, 2, STAIR.top - 0.01)).toBeCloseTo(SILL, 1);
    expect(downAt(sim, 0, 2, STAIR.foot - 0.05)).toBeCloseTo(FLOOR, 2);
    const mid = downAt(sim, 0, 2, (STAIR.top + STAIR.foot) / 2);
    expect(mid).toBeCloseTo((SILL + FLOOR) / 2, 1);
    expect((Math.atan2(SILL - FLOOR, run) * 180) / Math.PI).toBeLessThan(40);
    // por cima da escada, a cabeça (1,8 m) passa sob o lintel e o teto
    for (const z of [STAIR.top, (STAIR.top + STAIR.foot) / 2, STAIR.foot]) {
      const feet = downAt(sim, 0, 2, z);
      expect(upAt(sim, 0, feet + 0.05, z) - feet, `z = ${z}`).toBeGreaterThan(playerConfig.height + 0.1);
    }
  });

  it.each([
    ['trotando', false],
    ['andando', true],
  ] as const)('de fora (%s), entra pela porta, desce a escada até o baú e volta para fora', (_way, walk) => {
    sim.placeAt(0, 8, SILL);
    expect(sim.feet.y).toBeCloseTo(SILL, 1);
    const go = (x: number, z: number, s = 6) => {
      sim.input.walk = walk;
      expect(runTo(sim, x, z, s), `até (${x}, ${z}): parou ${where(sim)}`).toBe(true);
    };
    // sem pular: enquanto está sobre o patamar (por cima da vala), fica sempre na altura dele
    let lowOnPad = Infinity;
    sim.onStep = () => {
      expect(sim.player.state, where(sim)).toBe('move');
      if (sim.feet.z > OUT.z + 0.1 && sim.feet.z < PAD.end) lowOnPad = Math.min(lowOnPad, sim.feet.y);
    };
    go(0, OUT.z + 0.6);
    expect(lowOnPad, 'pisou na vala').toBeGreaterThan(SILL - 0.05);
    expect(lowOnPad, 'passou pelo patamar').toBeLessThan(SILL + 0.1);
    go(0, STAIR.top);
    expect(sim.feet.y, where(sim)).toBeCloseTo(SILL, 1);
    go(0, STAIR.foot - 0.4);
    go(0, -1.35); // em frente ao altar
    sim.step(0.3);
    expect(sim.feet.y, where(sim)).toBeCloseTo(FLOOR, 1);
    expect(sim.player.grounded).toBe(true);
    // ao lado do baú: a menos de 0,9 m da frente dele (z = -1,81), sem atravessar o altar
    expect(Math.hypot(sim.feet.x - CHEST.x, sim.feet.z - (CHEST.z + 0.25))).toBeLessThan(0.9);
    expect(sim.feet.z).toBeGreaterThan(-1.75);
    // e volta: sobe a escada e sai pela porta
    go(0, 0.5);
    go(0, STAIR.top);
    expect(sim.feet.y, where(sim)).toBeCloseTo(SILL, 1);
    lowOnPad = Infinity;
    go(0, 8);
    expect(sim.feet.y, where(sim)).toBeCloseTo(SILL, 1);
    expect(lowOnPad, 'pisou na vala').toBeGreaterThan(SILL - 0.05);
    expect(lowOnPad, 'passou pelo patamar').toBeLessThan(SILL + 0.1);
    sim.onStep = null;
  });

  it('o patamar é plano em +0,45 de ponta a ponta e a vala fica dos dois lados dele', () => {
    for (const x of [-1.0, 0, 1.0]) {
      for (const z of [3.1, 4.0, 5.2]) expect(downAt(sim, x, 2, z), `(${x}, ${z})`).toBeCloseTo(SILL, 2);
    }
    for (const x of [-1.8, 1.8]) expect(downAt(sim, x, 2, 3.6)).toBeLessThan(DIG + 0.5); // vala
    // a face de lado do patamar desce até o fundo: raio de lado, rente ao fundo da vala, bate nela
    const side = sim.physics.world.castRay(new RAPIER.Ray({ x: 2.2, y: DIG + 0.1, z: 3.1 }, { x: -1, y: 0, z: 0 }), 5, true);
    expect(side!.timeOfImpact).toBeCloseTo(2.2 - PAD.half, 2);
  });

  it('o baú e o altar seguram: ela não atravessa o baú andando contra ele', () => {
    sim.placeAt(0, -0.8, FLOOR);
    sim.move(0, 1);
    sim.step(2.5);
    expect(sim.feet.z, where(sim)).toBeGreaterThan(CHEST.z + 0.25); // parou na frente do baú (ou subiu no altar)
  });

  it('dentro, as paredes seguram para os lados e para o fundo', () => {
    for (const [x, z, mx, my] of [
      [0.9, 0, -1, 0],
      [-0.9, 0, 1, 0],
      [-1.2, -1.0, 0, 1],
    ] as const) {
      sim.placeAt(x, z, FLOOR);
      sim.move(mx, my);
      sim.step(2.5);
      expect(Math.abs(sim.feet.x), where(sim)).toBeLessThan(IN.x - 0.3);
      expect(sim.feet.z, where(sim)).toBeGreaterThan(IN.back + 0.3);
      expect(sim.feet.y).toBeLessThan(FLOOR + 0.3);
    }
  });

  it('por fora, as paredes seguram dos três lados (não se entra a não ser pela porta)', () => {
    for (const [x, z, mx, my] of [
      [0, -7, 0, -1],
      [-7, 0, 1, 0],
      [7, -1, -1, 0],
      [-1.6, 7, 0, 1],
      [1.6, 7, 0, 1],
    ] as const) {
      sim.placeAt(x, z, SILL);
      sim.move(mx, my);
      sim.step(3);
      const inside = Math.abs(sim.feet.x) < OUT.x && Math.abs(sim.feet.z) < OUT.z;
      expect(inside, `vindo de (${x}, ${z}): ${where(sim)}`).toBe(false);
      expect(sim.feet.y).toBeGreaterThan(DIG - 0.1);
    }
  });

  it('pular dentro da sala, contra qualquer parede, não pendura em nada (nem no topo das lajes, por dentro da parede)', () => {
    for (const [x, z, mx, my] of [
      [0, 0, 0, 0],
      [-0.8, -0.3, -1, 0], // parede da esquerda
      [-1.0, 1.6, -1, 0], // esquerda, ao lado da escada
      [0.8, 0.2, 1, 0], // parede da direita
      [1.0, -1.5, 1, 0], // direita, debaixo da laje que cedeu
      [-1.2, -1.4, 0, 1], // fundo, ao lado do altar
      [1.2, -1.6, 0, 1], // fundo, no entulho
      [-1.2, 1.6, 0, -1], // frente, ao lado da escada
      [-0.8, -1.3, 1, 0], // contra o lado do altar
    ] as const) {
      sim.placeAt(x, z, FLOOR);
      sim.move(mx, my);
      sim.press('jump');
      sim.step(1.5);
      expect(sim.player.state, `(${x}, ${z}): ${where(sim)}`).toBe('move');
      expect(sim.feet.y, `(${x}, ${z})`).toBeLessThan(FLOOR + 0.3);
    }
  });
});
