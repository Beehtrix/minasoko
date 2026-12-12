import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHITECTURE_MATERIALS } from '../src/render/architecture-materials';
import { RAPIER } from '../src/core/physics';
import { addCollision, bounds, collisionSolids, glbExists, modelPath, nodeNames, readGlb, triangleCount } from './support/glb';
import { PlayerSim } from './support/player-sim';

/**
 * Forno de carvão da Carvoaria (tools/blender/build-charcoal-kiln.py): o monte de barro sob o
 * telheiro aberto, a pilha de lenha e os fardos de carvão.
 */
const PATH = modelPath('charcoal-kiln');
const BUDGET: Record<string, number> = { 'charcoal-kiln': 8000, woodpile: 3000, 'charcoal-bales': 3000 };

// Medidas do script (metros)
const XP = 3.0; // eixo dos pilares
const EAVE_X = 3.7; // borda do beiral
const STEPS = [0.7, 1.3, 1.78]; // degraus de colisão do monte
const STEP1_X = 1.6; // meia largura do primeiro degrau
const MOUTH_Z = 2.68; // frente da boca

/** Altura da primeira coisa sólida abaixo de (x, y0, z). */
function topAt(sim: PlayerSim, x: number, z: number, y0 = 30): number {
  const hit = sim.physics.world.castRay(new RAPIER.Ray({ x, y: y0, z }, { x: 0, y: -1, z: 0 }), 60, true);
  return hit ? y0 - hit.timeOfImpact : NaN;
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

/** Pula (parada ou andando) e espera pousar. Devolve a altura dos pés. */
function hop(sim: PlayerSim, seconds = 1.2): number {
  sim.press('jump');
  sim.step(seconds);
  return sim.feet.y;
}

/**
 * Pula andando na direção atual e solta o direcional quando os pés passam sobre o alvo (`over`),
 * para pousar nele em vez de pular por cima. Devolve a altura dos pés depois de pousar.
 */
function jumpOnto(sim: PlayerSim, over: () => boolean): number {
  sim.press('jump');
  for (let i = 0; i < 90 && !over(); i++) sim.step(1 / 60);
  sim.move(0, 0);
  sim.step(1.0);
  return sim.feet.y;
}

/**
 * Sobe no monte pulando, sempre apontando o direcional para o meio dele (câmera em yaw 0:
 * move.x = +X, move.y = -Z). Devolve a altura de cada pouso até o alto.
 */
function climbMound(sim: PlayerSim): number[] {
  const landings: number[] = [];
  for (let i = 0; i < 4 && (landings.at(-1) ?? 0) < STEPS[2] - 0.05; i++) {
    sim.press('jump');
    for (let k = 0; k < 90; k++) {
      const f = sim.feet;
      const d = Math.hypot(f.x, f.z);
      // no alto e perto do meio, para de andar (senão atravessa o monte e desce do outro lado)
      if (d < 0.25 || (f.y > STEPS[2] - 0.02 && Math.abs(f.x) < 0.3 && Math.abs(f.z) < 0.7)) sim.move(0, 0);
      else sim.move(-f.x / d, f.z / d);
      sim.step(1 / 60);
    }
    landings.push(sim.feet.y);
  }
  return landings;
}

describe.skipIf(!glbExists(PATH))('forno de carvão: arquivo', () => {
  it('tem as três peças, cada uma com colisão e detalhe, na origem', () => {
    const glb = readGlb(PATH);
    const names = nodeNames(glb);
    const pieces = names.filter((n) => !n.endsWith('_col') && !n.endsWith('_detail'));
    expect(pieces.sort()).toEqual(['charcoal-bales', 'charcoal-kiln', 'woodpile']);
    for (const piece of pieces) {
      expect(names, `${piece}_col`).toContain(`${piece}_col`);
      expect(names, `${piece}_detail`).toContain(`${piece}_detail`);
    }
    for (const node of glb.json.nodes) {
      expect(node.translation ?? [0, 0, 0], `${node.name} na origem`).toEqual([0, 0, 0]);
      expect(node.rotation, `${node.name} sem giro`).toBeUndefined();
      expect(node.scale, `${node.name} sem escala`).toBeUndefined();
    }
  });

  it.each(Object.keys(BUDGET))('%s: dentro do orçamento, colisão de sólidos convexos, origem no chão e dentro da planta', (piece) => {
    const glb = readGlb(PATH);
    const mesh = triangleCount(glb, piece);
    const detail = triangleCount(glb, `${piece}_detail`);
    expect(mesh + detail, piece).toBeLessThanOrEqual(BUDGET[piece]);
    expect(mesh, piece).toBeGreaterThan(8);
    expect(detail, `${piece}_detail`).toBeGreaterThan(0);
    expect(triangleCount(glb, `${piece}_col`), `${piece}_col`).toBeLessThanOrEqual(160);
    const solids = collisionSolids(glb, piece);
    expect(solids.hulls, `${piece}_col`).toBeGreaterThan(0);
    expect(solids.looseTriangles, `${piece}_col`).toBe(0);
    for (const node of [piece, `${piece}_detail`, `${piece}_col`]) {
      const box = bounds(glb, node);
      expect(box.min[1], `${node}: base no chão`).toBeGreaterThan(-0.02);
      expect(box.min[1], `${node}: base no chão`).toBeLessThan(0.05);
      expect(box.min[0]).toBeLessThan(0);
      expect(box.max[0]).toBeGreaterThan(0);
      expect(box.min[2]).toBeLessThan(0);
      expect(box.max[2]).toBeGreaterThan(0);
    }
  });

  it('as peças têm o tamanho pedido', () => {
    const glb = readGlb(PATH);
    const size = (node: string) => {
      const box = bounds(glb, node);
      return [box.max[0] - box.min[0], box.max[1], box.max[2] - box.min[2]];
    };
    const kiln = size('charcoal-kiln'); // o telheiro: beirais de 0,7 m além dos pilares
    expect(kiln[0]).toBeGreaterThan(7);
    expect(kiln[0]).toBeLessThan(7.8);
    expect(kiln[2]).toBeGreaterThan(7);
    expect(kiln[2]).toBeLessThan(7.8);
    const pile = size('woodpile_col');
    expect(pile[0]).toBeCloseTo(2.4, 1);
    expect(pile[2]).toBeCloseTo(0.84, 1);
    expect(pile[1]).toBeCloseTo(1.27, 1);
    const bales = size('charcoal-bales_col');
    expect(bales[0]).toBeCloseTo(1.4, 1);
    expect(bales[2]).toBeCloseTo(0.9, 1);
    expect(bales[1]).toBeCloseTo(0.84, 1);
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

describe.skipIf(!glbExists(PATH))('forno de carvão no jogo', () => {
  let sim: PlayerSim;
  let lip = 0;

  beforeAll(async () => {
    sim = await yard('charcoal-kiln');
    sim.step(1 / 60);
    lip = topAt(sim, EAVE_X - 0.3, 1.6);
  });

  it('o monte tem três degraus de colisão e o telhado é oco por cima dele', () => {
    // De baixo do telhado (raio a partir de 2,2 m): os degraus do monte, do pé ao alto
    expect(topAt(sim, 1.4, 0, 2.2)).toBeCloseTo(STEPS[0], 2);
    expect(topAt(sim, 0.9, 0, 2.2)).toBeCloseTo(STEPS[1], 2);
    expect(topAt(sim, 0, 0, 2.2)).toBeCloseTo(STEPS[2], 2);
    expect(topAt(sim, 2.2, 0, 2.2)).toBeCloseTo(0, 2); // corredor livre
    // A laje do telhado passa bem acima da cabeça de quem está em pé no alto do monte
    const hit = sim.physics.world.castRay(new RAPIER.Ray({ x: 0.5, y: STEPS[2] + 0.1, z: 0 }, { x: 0, y: 1, z: 0 }), 10, true);
    expect(hit).not.toBeNull();
    expect(hit!.timeOfImpact).toBeGreaterThan(1.9);
  });

  it('a aba do beiral fica ao alcance do pulo e deixa passar por baixo', () => {
    expect(lip).toBeGreaterThan(2.3);
    expect(lip).toBeLessThanOrEqual(3.0);
    const under = sim.physics.world.castRay(new RAPIER.Ray({ x: EAVE_X - 0.3, y: 0.1, z: 1.6 }, { x: 0, y: 1, z: 0 }), 10, true);
    expect(under!.timeOfImpact + 0.1).toBeGreaterThan(2.2);
  });

  it.each([
    ['direita', 2.25],
    ['esquerda', -2.25],
  ])('anda por baixo do telheiro, pelo corredor da %s, da frente até os fundos', (_side, x) => {
    sim.placeAt(x, 7);
    sim.move(0, 1);
    for (let i = 0; i < 600 && sim.feet.z > -6; i++) {
      sim.step(1 / 60);
      expect(sim.feet.y).toBeLessThan(0.1);
      expect(sim.player.grounded).toBe(true);
    }
    expect(sim.feet.z).toBeLessThan(-6);
    expect(Math.abs(sim.feet.x - x)).toBeLessThan(0.4); // sem ser empurrada para fora
  });

  it('dá a volta no monte por baixo do telheiro', () => {
    // frente (entre a boca e os pilares), lado direito, fundos (atrás da chaminé) e lado esquerdo
    sim.placeAt(-2.25, 3.2);
    sim.input.walk = true; // no passo, para virar as esquinas sem derrapar para fora do telhado
    const legs: [number, number, () => boolean][] = [
      [1, 0, () => sim.feet.x >= 2.25],
      [0, 1, () => sim.feet.z <= -3.5],
      [-1, 0, () => sim.feet.x <= -2.25],
      [0, -1, () => sim.feet.z >= 3.2],
    ];
    for (const [mx, my, done] of legs) {
      sim.move(mx, my);
      let i = 0;
      for (; i < 1200 && !done(); i++) {
        sim.step(1 / 60);
        expect(sim.feet.y).toBeLessThan(0.1);
        expect(Math.abs(sim.feet.x)).toBeLessThan(EAVE_X); // sempre debaixo do telhado
        expect(Math.abs(sim.feet.z)).toBeLessThan(EAVE_X);
      }
      expect(i, 'chegou ao fim do trecho').toBeLessThan(1200);
    }
  });

  it('a boca é fechada: o arco de pedra segura', () => {
    sim.placeAt(0, 7);
    sim.move(0, 1);
    sim.step(4);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(sim.feet.z).toBeGreaterThan(MOUTH_Z + 0.3);
    expect(sim.feet.z).toBeLessThan(MOUTH_Z + 0.6);
  });

  it.each([
    ['direita', 6, 0.9, -1, 0],
    ['esquerda', -6, -0.9, 1, 0],
    ['fundos', 1.1, -6, 0, -1],
  ])('o monte segura quem anda contra ele (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(4);
    expect(sim.feet.y).toBeLessThan(0.1);
    const inside = Math.abs(sim.feet.x) < STEP1_X + 0.2 && sim.feet.z > -2.25 - 0.2 && sim.feet.z < MOUTH_Z + 0.2;
    expect(inside).toBe(false);
    expect(Math.hypot(sim.feet.x, sim.feet.z)).toBeLessThan(3.2); // chegou até o monte, por baixo do telheiro
  });

  it.each([
    ['pilar do meio', 6, 0, -1, 0, XP, 0],
    ['pilar do canto da frente', 6, 3.3, -1, 0, XP, 3.3],
    ['pilar do meio, por dentro', 2.2, 0, 1, 0, XP, 0],
  ])('o %s segura', (_name, x, z, mx, my, px, pz) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    let near = Infinity;
    for (let i = 0; i < 180; i++) {
      sim.step(1 / 60);
      near = Math.min(near, Math.hypot(sim.feet.x - px, sim.feet.z - pz));
    }
    expect(near).toBeGreaterThan(0.38); // a cápsula (0,35 m de raio) não entra no pilar
    expect(near).toBeLessThan(0.7); // e chegou a encostar nele
  });

  it.each([
    ['pela direita', 2.3, 0, -1, 0],
    ['pela esquerda', -2.3, 0.3, 1, 0],
    ['pelos fundos, ao lado da chaminé', 0.95, -3.1, 0, -1],
    ['pela frente, ao lado da boca', -1.2, 3.4, 0, 1],
  ])('sobe no monte pulando de degrau em degrau (%s) e fica em pé no alto', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(0.5); // encosta no pé do monte
    expect(sim.feet.y).toBeLessThan(0.1);
    const landings = climbMound(sim);
    // cada pouso é num degrau (o pulo cheio passa o primeiro e pousa no segundo), e chega ao alto em até três pulos
    expect(landings.length).toBeGreaterThanOrEqual(2); // o alto não se alcança do chão num pulo só
    for (const y of landings) expect(STEPS.some((top) => Math.abs(top - y) < 0.05), `pouso a ${y.toFixed(2)} m`).toBe(true);
    expect(landings.length).toBeLessThanOrEqual(3);
    expect(landings.at(-1)).toBeCloseTo(STEPS[2], 1);
    // No alto: em pé no último degrau
    sim.move(0, 0);
    sim.step(0.3);
    expect(sim.feet.y).toBeCloseTo(STEPS[2], 1);
    expect(sim.player.grounded).toBe(true);
    expect(Math.abs(sim.feet.x)).toBeLessThan(0.6);
    expect(Math.abs(sim.feet.z)).toBeLessThan(1.0);
    // Pula no alto do monte: a laje do telhado não a prende nem a empurra para fora
    expect(hop(sim)).toBeCloseTo(STEPS[2], 1);
    // e anda ao comprido pelo alto sem cair
    sim.placeAt(0, -0.6, STEPS[2]);
    sim.move(0, -1);
    sim.step(0.25);
    expect(sim.feet.y).toBeCloseTo(STEPS[2], 1);
    expect(sim.feet.z).toBeGreaterThan(-0.3);
  });

  it('do alto do monte, desce andando pelos degraus até o chão', () => {
    sim.placeAt(0, 0, STEPS[2]);
    expect(sim.feet.y).toBeCloseTo(STEPS[2], 1);
    sim.move(1, 0);
    sim.step(2.5);
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(sim.feet.x).toBeGreaterThan(STEP1_X + 0.3);
  });

  /** Corre de fora até o beiral do lado dado (sinal de x) e pula contra ele. */
  function jumpAtEave(sign: number, z: number, distance = 1.5): void {
    sim.placeAt(sign * (EAVE_X + distance + 2.5), z);
    sim.move(-sign, 0);
    for (let i = 0; i < 300 && sim.feet.x * sign > EAVE_X + distance; i++) sim.step(1 / 60);
    sim.press('jump');
    for (let i = 0; i < 72 && sim.player.state !== 'hang'; i++) sim.step(1 / 60);
  }

  it.each([
    ['direita', 1, 1.6],
    ['esquerda', -1, -1.4],
    ['direita, em frente a um pilar', 1, 0],
  ])('de fora, pendura no beiral (%s), sobe e anda pela água até a cumeeira e desce do outro lado', (_side, sign, z) => {
    jumpAtEave(sign, z);
    expect(sim.player.state).toBe('hang');
    expect(sim.feet.y).toBeCloseTo(lip - 1.7, 1);
    sim.move(0, 0);
    sim.press('jump');
    sim.step(0.9);
    expect(sim.player.state).toBe('move');
    expect(sim.feet.y).toBeCloseTo(lip, 1);

    sim.move(-sign, 0);
    let top = 0;
    for (let i = 0; i < 240 && sim.feet.x * sign > -2.0; i++) {
      sim.step(1 / 60);
      top = Math.max(top, sim.feet.y);
      expect(sim.player.grounded).toBe(true); // anda no telhado, sem escorregar nem cair
    }
    expect(top).toBeGreaterThan(lip + 1.3); // subiu a água até a cumeeira
    expect(sim.feet.x * sign).toBeLessThan(-1.9); // e passou para a outra água
  });

  it('anda de lado pendurada no beiral e solta', () => {
    jumpAtEave(1, 1.6);
    expect(sim.player.state).toBe('hang');
    const z0 = sim.feet.z;
    sim.move(0, 1);
    sim.step(1);
    expect(sim.player.state).toBe('hang');
    expect(Math.abs(sim.feet.z - z0)).toBeGreaterThan(0.6);
    sim.move(0, 0);
    sim.press('crouch');
    sim.step(1);
    expect(sim.feet.y).toBeLessThan(0.1);
  });
});

describe.skipIf(!glbExists(PATH))('pilha de lenha no jogo', () => {
  let sim: PlayerSim;
  let top = 0;
  beforeAll(async () => {
    sim = await yard('woodpile');
    sim.step(1 / 60);
    top = topAt(sim, 0, 0);
  });

  it.each([
    ['frente', 0.5, 5, 0, 1],
    ['fundos', -0.5, -5, 0, -1],
    ['ponta direita', 6, 0, -1, 0],
    ['ponta esquerda', -6, 0, 1, 0],
  ])('é sólida (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    expect(sim.feet.y).toBeLessThan(0.1);
    const inside = Math.abs(sim.feet.x) < 1.2 + 0.2 && Math.abs(sim.feet.z) < 0.42 + 0.2;
    expect(inside).toBe(false);
    expect(Math.hypot(sim.feet.x, sim.feet.z)).toBeLessThan(1.9);
  });

  it.each([
    ['pela frente', 0.4, 3, 0, 1],
    ['pelos fundos', -0.6, -3, 0, -1],
  ])('a Nagi sobe nela pulando (%s) e anda por cima', (_side, x, z, mx, my) => {
    expect(top).toBeGreaterThan(1.2);
    expect(top).toBeLessThan(1.35);
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(1.5); // encosta na pilha
    expect(sim.feet.y).toBeLessThan(0.1);
    expect(jumpOnto(sim, () => Math.abs(sim.feet.z) < 0.15 && sim.feet.y > top)).toBeCloseTo(top, 1);
    expect(sim.player.grounded).toBe(true);
    // anda ao comprido por cima da pilha
    sim.move(1, 0);
    sim.step(0.2);
    expect(sim.feet.y).toBeCloseTo(top, 1);
    expect(Math.abs(sim.feet.z)).toBeLessThan(0.42);
  });
});

describe.skipIf(!glbExists(PATH))('fardos de carvão no jogo', () => {
  let sim: PlayerSim;
  let low = 0;
  let high = 0;
  beforeAll(async () => {
    sim = await yard('charcoal-bales');
    sim.step(1 / 60);
    low = topAt(sim, 0.45, 0);
    high = topAt(sim, -0.23, 0);
  });

  it('são dois degraus: a fiada de baixo e o fardo de cima', () => {
    expect(low).toBeCloseTo(0.45, 1);
    expect(high).toBeCloseTo(0.84, 1);
  });

  it.each([
    ['frente', 0.3, 4, 0, 1],
    ['fundos', -0.2, -4, 0, -1],
    ['direita', 5, 0, -1, 0],
    ['esquerda', -5, 0, 1, 0],
  ])('são sólidos (%s)', (_side, x, z, mx, my) => {
    sim.placeAt(x, z);
    sim.move(mx, my);
    sim.step(3);
    expect(sim.feet.y).toBeLessThan(0.1);
    const inside = Math.abs(sim.feet.x) < 0.69 + 0.2 && Math.abs(sim.feet.z) < 0.45 + 0.2;
    expect(inside).toBe(false);
    expect(Math.hypot(sim.feet.x, sim.feet.z)).toBeLessThan(1.5);
  });

  it('a Nagi sobe pulando na fiada de baixo (pela frente)', () => {
    sim.placeAt(0.52, 2.5); // ao lado do fardo de cima (sobra 0,65 m de fiada à direita dele)
    sim.move(0, 1);
    sim.step(1.0); // encosta nos fardos
    expect(sim.feet.y).toBeLessThan(0.1);
    sim.input.walk = true; // no passo: os fardos são pequenos, correndo ela passa por cima
    expect(jumpOnto(sim, () => sim.feet.z < 0.3 && sim.feet.y > low)).toBeCloseTo(low, 1);
    expect(sim.player.grounded).toBe(true);
    expect(Math.abs(sim.feet.z)).toBeLessThan(0.45);
    // e dali, um passo para o lado e um pulo, no fardo de cima
    sim.move(-1, 0);
    expect(jumpOnto(sim, () => sim.feet.x < -0.05 && sim.feet.y > high)).toBeCloseTo(high, 1);
    expect(sim.player.grounded).toBe(true);
  });

  it('e sobe direto no fardo de cima (pela esquerda)', () => {
    sim.placeAt(-2.5, 0);
    sim.move(1, 0);
    sim.step(1.0);
    expect(sim.feet.y).toBeLessThan(0.1);
    sim.input.walk = true;
    expect(jumpOnto(sim, () => sim.feet.x > -0.45 && sim.feet.y > high)).toBeCloseTo(high, 1);
    expect(sim.player.grounded).toBe(true);
    expect(sim.feet.x).toBeGreaterThan(-0.5);
    expect(sim.feet.x).toBeLessThan(0.04);
  });
});
