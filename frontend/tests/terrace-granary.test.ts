import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import * as THREE from "three";
import { beforeAll, describe, expect, it } from "vitest";
import { ARCHITECTURE_MATERIALS } from "../src/render/architecture-materials";
import { RAPIER } from "../src/core/physics";
import {
  addCollision,
  bounds,
  collisionSolids,
  modelPath,
  nodeNames,
  readGlb,
  triangleCount,
} from "./support/glb";
import { PlayerSim } from "./support/player-sim";

/**
 * Celeiro dos terraços de Iwane (tools/blender/build-terrace-granary.py): depósito de tábuas sobre
 * seis pilares de pedra seca, piso a 1,4 m, patamar de pedra com a escada descendo para +x e
 * telhado de palha de quatro águas.
 */
const PIECE = "terrace-granary";
const PATH = modelPath(PIECE);
const BX = 1.82; // meia largura das paredes
const BZ = 1.3; // meia profundidade das paredes
const FLOOR = 1.4; // topo do piso e do patamar
const UNDER = 1.2; // face de baixo da colisão do piso
const FX = BX + 0.15; // meia largura do piso
const LZ1 = 3.8; // frente do patamar
const STAIR_Z = 3.2; // eixo da escada (desce para +x)
const EAVE_Z = BZ + 0.9; // borda do beiral da frente
const PILLAR = { x: 1.55, z: 1.05, half: 0.31 }; // pilar da frente, à direita
const BUDGET = 6000;
const TERRAIN_HALF = 6; // meias medidas do terreno (x e z)

/** Altura da primeira coisa sólida abaixo de (x, from, z). */
function topAt(sim: PlayerSim, x: number, z: number, from = 30): number {
  const hit = sim.physics.world.castRay(
    new RAPIER.Ray({ x, y: from, z }, { x: 0, y: -1, z: 0 }),
    60,
    true,
  );
  return hit ? from - hit.timeOfImpact : NaN;
}

function yard() {
  return PlayerSim.create({
    level: (physics) => {
      physics.addFixedBox(
        new THREE.Vector3(200, 1, 200),
        new THREE.Vector3(0, -0.5, 0),
      );
      addCollision(physics, readGlb(PATH), PIECE);
      return { spawn: new THREE.Vector3(0, 0, 30), sync: () => {} };
    },
  });
}

describe("arquivo do celeiro dos terraços", () => {
  const glb = readGlb(PATH);
  const names = nodeNames(glb);

  it("tem a peça com malha, colisão e detalhe, tudo na origem", () => {
    expect(names.sort()).toEqual(
      [PIECE, `${PIECE}_col`, `${PIECE}_detail`].sort(),
    );
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([
        0, 0, 0,
      ]);
    }
  });

  it("fica no orçamento, com colisão convexa e simples e a origem no chão", () => {
    const total =
      triangleCount(glb, PIECE) + triangleCount(glb, `${PIECE}_detail`);
    expect(total).toBeLessThanOrEqual(BUDGET);
    expect(triangleCount(glb, PIECE)).toBeGreaterThan(8);
    expect(triangleCount(glb, `${PIECE}_col`)).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, PIECE);
    expect(solids.hulls).toBeGreaterThan(0);
    expect(solids.looseTriangles).toBe(0);
    const box = bounds(glb, PIECE);
    expect(box.min[1]).toBeGreaterThan(-0.02);
    expect(box.min[1]).toBeLessThan(0.05);
  });

  it("só usa os materiais compartilhados (a pedra seca de Iwane e a palha), sem textura dentro, e é leve", () => {
    expect(glb.json.images ?? []).toHaveLength(0);
    const allowed = [...ARCHITECTURE_MATERIALS, "col"] as string[];
    const used = glb.json.materials.map((m: any) => m.name as string);
    for (const m of used) expect(allowed, m).toContain(m);
    expect(used).toContain("arch-drystone");
    expect(used).toContain("arch-thatch");
    expect(glb.bytes).toBeLessThan(1.5 * 1024 * 1024);
    expect(gzipSync(readFileSync(PATH)).length).toBeLessThan(300 * 1024);
  });

  it("cabe no terreno de 6 x 6 (meias medidas) com 1 m de folga", () => {
    for (const node of [PIECE, `${PIECE}_detail`, `${PIECE}_col`]) {
      const box = bounds(glb, node);
      for (const k of [0, 2]) {
        expect(box.min[k], `${node} min ${k}`).toBeGreaterThan(
          -(TERRAIN_HALF - 1),
        );
        expect(box.max[k], `${node} max ${k}`).toBeLessThan(TERRAIN_HALF - 1);
      }
    }
    // alto: o telhado de palha passa de 5,5 m
    expect(bounds(glb, PIECE).max[1]).toBeGreaterThan(5.5);
    expect(bounds(glb, PIECE).max[1]).toBeLessThan(6.5);
  });
});

describe("celeiro dos terraços no jogo", () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard();
    sim.placeAt(0, 20);
    lip = topAt(sim, 0, EAVE_Z - 0.3);
  });

  it("o piso fica a 1,4 m sobre os pilares, com 1,2 m livres embaixo", () => {
    expect(topAt(sim, 1.5, BZ + 0.3, 3.0)).toBeCloseTo(FLOOR, 2); // soleira, fora do corpo
    expect(topAt(sim, -FX + 0.05, 0, 3.0)).toBeCloseTo(FLOOR, 2);
    expect(topAt(sim, 0, 0, UNDER - 0.01)).toBeCloseTo(0, 2); // debaixo do piso: chão livre no corredor do meio
    expect(topAt(sim, PILLAR.x, PILLAR.z, UNDER - 0.01)).toBeCloseTo(
      UNDER - 0.01,
      1,
    ); // o pilar começa no topo
  });

  it("sobe a escada de pedra, atravessa o patamar e para na soleira, diante da porta fechada", () => {
    sim.placeAt(5, STAIR_Z);
    sim.move(-1, 0);
    for (let i = 0; i < 600 && sim.feet.x > 0.4; i++) sim.step(1 / 60);
    expect(sim.feet.x).toBeLessThanOrEqual(0.45); // chegou ao meio do patamar
    sim.move(0, 0);
    sim.step(0.4);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    expect(Math.abs(sim.feet.x)).toBeLessThan(0.3);
    sim.move(0, 1); // para a porta (-z)
    sim.step(3);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    expect(sim.feet.z).toBeGreaterThan(BZ + 0.1); // a porta segura
    expect(sim.feet.z).toBeLessThan(BZ + 0.7); // e ela está na soleira, encostada nela
    expect(Math.abs(sim.feet.x)).toBeLessThan(0.3);
    // correndo contra a porta ela continua fora
    sim.input.sprint = true;
    sim.step(2);
    sim.input.sprint = false;
    expect(sim.feet.z).toBeGreaterThan(BZ + 0.1);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
  });

  it("em pé debaixo do beiral, no patamar e na soleira, nada bate na cabeça", () => {
    sim.placeAt(0, 20); // a Nagi sai dali (o raio acertaria a cabeça dela)
    for (const z of [BZ + 0.45, EAVE_Z - 0.15, EAVE_Z + 0.05]) {
      expect(topAt(sim, 0, z, FLOOR + 1.85), `z = ${z}`).toBeCloseTo(FLOOR, 1);
    }
  });

  it("em pé ela não passa por baixo: o piso segura", () => {
    sim.placeAt(-7, 0);
    sim.move(1, 0);
    sim.step(4);
    expect(sim.feet.x).toBeLessThan(-FX);
    expect(sim.feet.x).toBeGreaterThan(-FX - 0.6); // chegou até o celeiro
    expect(sim.feet.y).toBeLessThan(0.1);
  });

  it("agachada passa por baixo de um lado ao outro e não fica presa (levantar embaixo não deixa)", () => {
    sim.placeAt(-7, 0);
    sim.press("crouch");
    sim.step(0.2);
    expect(sim.player.crouching).toBe(true);
    sim.move(1, 0);
    for (let i = 0; i < 600 && sim.feet.x < 0; i++) sim.step(1 / 60);
    expect(sim.feet.x).toBeGreaterThanOrEqual(0); // no meio, debaixo do piso
    expect(sim.feet.y).toBeLessThan(0.1);
    // tenta levantar embaixo do piso: continua agachada
    sim.press("crouch");
    sim.step(0.2);
    expect(sim.player.crouching).toBe(true);
    for (let i = 0; i < 600 && sim.feet.x < FX + 0.6; i++) sim.step(1 / 60);
    expect(sim.feet.x).toBeGreaterThan(FX + 0.5); // saiu do outro lado
    expect(Math.abs(sim.feet.z)).toBeLessThan(0.3); // em linha reta: o corredor do meio é livre
    expect(sim.feet.y).toBeLessThan(0.1);
    // fora do celeiro ela levanta
    sim.move(0, 0);
    sim.press("crouch");
    sim.step(0.3);
    expect(sim.player.crouching).toBe(false);
  });

  it("agachada, os pilares de pedra seguram", () => {
    sim.placeAt(6, PILLAR.z);
    sim.press("crouch");
    sim.step(0.2);
    sim.move(-1, 0);
    sim.step(4);
    expect(sim.feet.x).toBeGreaterThan(PILLAR.x + PILLAR.half);
    expect(sim.feet.x).toBeLessThan(PILLAR.x + PILLAR.half + 0.6); // chegou até o pilar
    expect(sim.feet.y).toBeLessThan(0.1);
    sim.press("crouch");
  });

  it("a aba do beiral fica alta demais para o chão e ao alcance de quem está no patamar", () => {
    expect(lip).toBeGreaterThan(3.0);
    expect(lip - FLOOR).toBeGreaterThan(1.7);
    expect(lip - FLOOR).toBeLessThanOrEqual(3.0);
  });

  it("do patamar pula, se pendura no beiral, sobe e anda pela palha até a cumeeira", () => {
    sim.placeAt(0, LZ1 - 0.2, FLOOR);
    expect(sim.feet.y).toBeCloseTo(FLOOR, 1);
    sim.move(0, 1);
    for (let i = 0; i < 300 && sim.feet.z > EAVE_Z + 1.1; i++) sim.step(1 / 60);
    sim.press("jump");
    for (let i = 0; i < 90 && sim.player.state !== "hang"; i++)
      sim.step(1 / 60);
    expect(sim.player.state, "pendurada no beiral").toBe("hang");
    sim.move(0, 0);
    sim.press("jump");
    sim.step(0.9);
    expect(sim.player.state, "em cima do beiral").toBe("move");
    expect(sim.feet.y).toBeCloseTo(lip, 1);
    sim.move(0, 1);
    let top = sim.feet.y;
    for (let i = 0; i < 700 && sim.feet.z > 0.1; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded, "anda na palha, sem escorregar").toBe(true);
    }
    expect(sim.feet.z).toBeLessThan(0.15); // chegou ao alto
    expect(top).toBeGreaterThan(lip + 1.3);
  });
});
