import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { playerConfig, tideConfig } from '../src/data/config';
import { DeepWaterGuard } from '../src/player/deep-water-guard';
import { mizugumoConfig } from '../src/player/mizugumo';
import { gateArrival, gateSiteOf } from '../src/world/gates';
import { MAPS } from '../src/world/maps';
import { MINASOKO } from '../src/world/maps/minasoko';
import { HALL_FLOOR, HALL_WATER, LAKE_STUMPS, TEMPLE, TEMPLE_FLOATERS, TEMPLE_LEVELS as L, WALKWAY } from '../src/world/maps/temple';
import { TEMPLE_BAR, TEMPLE_ISLET, isletDistance, sandbarDistance } from '../src/world/tide-flats';
import { fromSite } from '../src/world/village-layout';
import { buildWorldGround, waterDepth, worldWaterDepth, type WorldGround } from '../src/world/world-level';
import { PlayerSim } from './support/player-sim';

/**
 * O Templo dos Sinos Afundados (world/maps/temple.ts) e a entrada dele em Minasoko. O mais
 * importante: o quebra-cabeça só se resolve na ordem (átrio → pátio na baixa → sala do recipiente →
 * claustro de baixo escoado → pátio na alta → sacada → câmara → lago com os mizugumo → salão), e os
 * atalhos não funcionam.
 */
const def = TEMPLE;
const site = (name: string) => def.sites.find((s) => s.name === name)!;
const waterIndex = (id: string): number => def.waters.findIndex((w) => w.control?.id === id || w.name === id);
/** Uma pedra de jangada (flotsam-raft): o topo fica tanto acima d'água. */
const RAFT_TOP = 0.08;
/** O alcance de quem pula (pulo e pulo no ar, agarrando a borda): acima disso, nenhuma borda serve. */
const REACH = playerConfig.jumpHeight + playerConfig.airJumpHeight + playerConfig.ledgeMax;

let sim: PlayerSim;
let ground: WorldGround;

beforeAll(async () => {
  sim = await PlayerSim.create({
    level: (physics) => {
      ground = buildWorldGround(physics, def);
      return { spawn: ground.spawn, sync: () => {} };
    },
  });
  sim.step(0.3);
});

/** Os níveis das águas (na ordem de `def.waters`), com as controladas como pedido. */
function levels(set: Partial<Record<'patio' | 'claustro-baixo' | 'salao', number>> = {}): number[] {
  return def.waters.map((w) => (w.control ? (set[w.control.id as keyof typeof set] ?? w.control.start ?? w.level) : w.level));
}
const depthWith =
  (lv: number[]) =>
  (x: number, y: number, z: number): number =>
    waterDepth(def.waters, ground.waterMasks, ground.terrain, x, y, z, 0, lv);
const floor = (x: number, z: number): number => ground.terrain.heightAt(x, z);

/**
 * Anda pelos pontos com as águas em `lv` (sem o Mogu: a água do templo é `noRide`). Devolve se
 * chegou ao último e quantas vezes a água funda a devolveu ao seco.
 */
function walk(route: readonly { x: number; z: number }[], lv: number[], run = false): { arrived: boolean; returns: number } {
  const depthAt = depthWith(lv);
  sim.player.waterDepthAt = depthAt;
  sim.placeAt(route[0].x, route[0].z, floor(route[0].x, route[0].z));
  sim.input.sprint = run;
  const guard = new DeepWaterGuard({ spawn: sim.feet, waterDepthAt: depthAt }, sim.player);
  let returns = 0;
  for (const to of route.slice(1)) {
    for (let i = 0; i < 12 * 60 && returns === 0; i++) {
      const dx = to.x - sim.feet.x;
      const dz = to.z - sim.feet.z;
      const d = Math.hypot(dx, dz);
      if (d < 0.5) break;
      sim.move(dx / d, -dz / d);
      sim.step(1 / 60);
      if (guard.fixedUpdate() === 'returned') returns++;
    }
    if (returns) break;
  }
  sim.move(0, 0);
  sim.input.sprint = false;
  const end = route[route.length - 1];
  return { arrived: returns === 0 && Math.hypot(sim.feet.x - end.x, sim.feet.z - end.z) < 1, returns };
}

const p = (x: number, z: number) => ({ x, z });
/** Do átrio (perto da porta) até a sala do recipiente, pela descida e pela passarela. */
const TO_WEST_WING = [p(0, 92), p(-6, 74), p(-10, 68.5), ...WALKWAY.map(([x, z]) => p(x, z)), p(-27.5, 38.5), p(-33, 38.5)];
/** Do átrio, pelo claustro de baixo e pela comporta, até o cais. */
const TO_QUAY = [p(4, 84), p(12, 77), p(19, 77), p(25.8, 76.5), p(25.8, 50), p(21, 49.8), p(16, 49)];

describe('a entrada em Minasoko', () => {
  it('o portão do templo fica na ilhota nova, a leste da do porão, trancado pela chave', () => {
    const gate = MINASOKO.gates.find((g) => g.id === 'templo')!;
    expect(gate).toBeDefined();
    expect(gate.kind).toBe('door');
    expect(gate.lock).toEqual({ item: 'temple-key', key: 'minasoko/templo/porta' });
    expect(gate.to).toEqual({ map: 'templo', gate: 'entrada' });
    const s = gateSiteOf(MINASOKO, gate);
    expect(s.pieces.some((p) => p.model === 'temple-door')).toBe(true);
    expect(isletDistance(s.x, s.z, TEMPLE_ISLET)).toBeLessThan(0.3);
    expect(MINASOKO.places?.some((p) => p.name === 'Templo afundado')).toBe(true);
  });

  it('o 2º banco de areia: seco na baixa, fundo demais na alta; o fosso em volta da ilhota', async () => {
    const { Physics } = await import('../src/core/physics');
    const physics = await Physics.create();
    const g = buildWorldGround(physics, MINASOKO);
    const depth = (x: number, z: number, tide: number): number => worldWaterDepth(g.terrain, x, g.terrain.heightAt(x, z), z, tide);
    const pts = TEMPLE_BAR.points;
    let checked = 0;
    for (let i = 0; i + 1 < pts.length; i++) {
      for (let t = 0; t < 1; t += 0.25) {
        const x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t;
        const z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t;
        const { s, length } = sandbarDistance(x, z, TEMPLE_BAR);
        if (s < 3 || s > length - 3) continue;
        checked++;
        expect(depth(x, z, tideConfig.low), `baixa (${x}, ${z})`).toBeLessThanOrEqual(0);
        expect(depth(x, z, tideConfig.high), `alta (${x}, ${z})`).toBeGreaterThan(playerConfig.wadeDepth);
      }
    }
    expect(checked).toBeGreaterThan(4);
    // O fosso: ao norte e ao sul da ilhota, fundo até na baixa
    for (const dz of [-1.35, 1.35]) {
      const z = TEMPLE_ISLET.z + dz * TEMPLE_ISLET.rz;
      expect(depth(TEMPLE_ISLET.x, z, tideConfig.low)).toBeGreaterThan(playerConfig.wadeDepth);
    }
    // O topo da ilhota fica seco até na alta: quem volta do templo espera no seco
    const s = MINASOKO.sites.find((x) => x.name === 'portão do templo afundado')!;
    const arrival = gateArrival(s);
    expect(depth(arrival.x, arrival.z, tideConfig.high)).toBeLessThanOrEqual(0);
  });
});

describe('o templo: o mapa', () => {
  it('está registrado, com as salas do desenho, e a porta casa com a de Minasoko', () => {
    expect(MAPS.templo).toBe(TEMPLE);
    for (const name of ['átrio', 'pátio', 'sala do recipiente', 'câmara dos sapatos', 'lago do claustro', 'salão dos sinos']) {
      expect(def.sites.some((s) => s.name === name), name).toBe(true);
    }
    const gate = def.gates.find((g) => g.id === 'entrada')!;
    expect(gate.kind).toBe('door');
    expect(gate.lock).toBeUndefined();
    expect(gate.to).toEqual({ map: 'minasoko', gate: 'templo' });
    expect(MINASOKO.gates.find((g) => g.id === 'templo')!.to).toEqual({ map: 'templo', gate: 'entrada' });
    // Fechado, sem nada vivo além dos Afogados
    expect(def.backdrop?.closed).toBe(true);
    expect(def.trees?.density).toBe(0);
    expect(Object.values(def.birds?.flocks ?? {}).every((n) => n === 0)).toBe(true);
    expect(Object.values(def.animals?.herds ?? {}).every((n) => n === 0)).toBe(true);
    expect(def.villagers ?? []).toHaveLength(0);
    // As lanternas de descanso: no átrio e antes do salão
    const lanterns = def.sites.flatMap((s) => s.pieces.filter((p) => p.model === 'stone-lantern').map(() => s.name));
    expect(lanterns).toEqual(expect.arrayContaining(['átrio', 'patamar do salão']));
  });

  it('os tags dos mecanismos e do chefe existem e são únicos', () => {
    const tags = def.sites.flatMap((s) => s.pieces.map((p) => p.tag).filter((t): t is string => !!t));
    expect(new Set(tags).size).toBe(tags.length);
    for (const m of def.mechanisms ?? []) expect(tags, m.tag).toContain(m.tag);
    expect(def.mechanisms?.map((m) => m.tag).sort()).toEqual(['balança', 'baú dos sapatos', 'comporta', 'sino do átrio']);
    const hall = site('salão dos sinos');
    for (const t of ['sino lateral 1', 'sino lateral 2', 'sino lateral 3']) {
      expect(hall.pieces.find((p) => p.tag === t)?.model, t).toBe('sunken-bell');
    }
    const columns = hall.pieces.filter((p) => p.tag?.startsWith('coluna do salão '));
    expect(columns.length).toBeGreaterThanOrEqual(4);
    expect(columns.length).toBeLessThanOrEqual(6);
    expect(hall.pieces.some((p) => p.model === 'temple-hall')).toBe(true);
    // O baú dá os mizugumo; a balança abre a comporta e escoa o claustro de baixo
    const chest = def.mechanisms!.find((m) => m.kind === 'chest');
    expect(chest).toMatchObject({ item: 'mizugumo' });
    expect(def.mechanisms!.find((m) => m.kind === 'balance')).toMatchObject({ opens: 'comporta', water: 'claustro-baixo', to: L.cloisterDrained });
  });

  it('as águas: o pátio, o claustro de baixo e o salão controladas; o lago fixo e fundo', () => {
    const ids = def.waters.filter((w) => w.control).map((w) => w.control!.id).sort();
    expect(ids).toEqual(['claustro-baixo', 'patio', 'salao']);
    const lake = def.waters.find((w) => w.name === 'lago')!;
    expect(lake.control).toBeUndefined();
    const salao = def.waters[waterIndex('salao')].control!;
    expect(salao.min).toBeCloseTo(HALL_FLOOR + 0.15, 6);
    expect(salao.start).toBeCloseTo(HALL_FLOOR + 0.15, 6);
    expect(salao.max).toBeCloseTo(HALL_FLOOR + 1.9, 6);
    // A água parada (pátio, claustro, lago) não é do Mogu; a do salão é (o jato montado, na luta)
    for (const w of def.waters) expect(!!w.noRide, w.name).toBe(w.control?.id !== 'salao');
    def.waters.forEach((w, i) => expect(ground.waterMasks[i].some((v) => v === 1), w.name).toBe(true));
  });

  it('as controladas inundam: a profundidade muda com o nível', () => {
    const hall = site('salão dos sinos');
    const center = { x: hall.x, z: hall.z + 3 };
    const at = (lv: number[]) => depthWith(lv)(center.x, floor(center.x, center.z), center.z);
    expect(floor(center.x, center.z)).toBeCloseTo(HALL_FLOOR, 2);
    expect(at(levels({ salao: HALL_WATER.ankle }))).toBeCloseTo(0.15, 2);
    expect(at(levels({ salao: HALL_WATER.waist }))).toBeCloseTo(0.9, 2);
    expect(at(levels({ salao: HALL_WATER.deep }))).toBeCloseTo(1.9, 2);
    // A passarela: um palmo na baixa, funda na alta
    const [wx, wz] = WALKWAY[1];
    expect(depthWith(levels({ patio: L.patioLow }))(wx, floor(wx, wz), wz)).toBeLessThan(playerConfig.wadeFrom);
    expect(depthWith(levels({ patio: L.patioHigh }))(wx, floor(wx, wz), wz)).toBeGreaterThan(playerConfig.wadeDepth);
    // O claustro: cheio, fundo; escoado, seco
    const cx = 25.8;
    const cz = 64;
    expect(depthWith(levels({ 'claustro-baixo': L.cloisterFull }))(cx, floor(cx, cz), cz)).toBeGreaterThan(playerConfig.wadeDepth);
    expect(depthWith(levels({ 'claustro-baixo': L.cloisterDrained }))(cx, floor(cx, cz), cz)).toBeLessThanOrEqual(0);
  });

  it('os Afogados postos à mão: dois funayūrei e a nure-onna na câmara, mais no pátio; nada sorteado', () => {
    const counts = def.enemies!.counts!;
    expect(Object.values(counts).every((n) => n === 0)).toBe(true);
    const posts = def.enemies!.posts!;
    const chamber = { minX: 21, maxX: 39, minZ: 10, maxZ: 34 };
    const inChamber = posts.filter((p) => p.route[0].x >= chamber.minX && p.route[0].x <= chamber.maxX && p.route[0].z >= chamber.minZ && p.route[0].z <= chamber.maxZ);
    expect(inChamber.filter((p) => p.kind === 'funayurei')).toHaveLength(2);
    expect(inChamber.filter((p) => p.kind === 'nure-onna')).toHaveLength(1);
    const patio = posts.filter((p) => p.kind === 'funayurei' && p.route[0].z > 30 && p.route[0].x < 21);
    expect(patio.length).toBeGreaterThanOrEqual(1);
    // Os que pairam ficam sobre água funda na baixa
    const low = depthWith(levels());
    for (const p of posts.filter((x) => x.kind === 'funayurei')) {
      const { x, z } = p.route[0];
      expect(low(x, floor(x, z), z), `${x}, ${z}`).toBeGreaterThan(1.2);
    }
    // Nada de selo de tinta no chão: é do chefe
    expect(def.pickups?.some((p) => p.item === 'ink-seal')).toBe(false);
  });
});

describe('o templo: o percurso e os atalhos', () => {
  it('na baixa, do átrio pela passarela até a sala do recipiente (e de volta)', () => {
    const r = walk(TO_WEST_WING, levels({ patio: L.patioLow }));
    expect(r.returns).toBe(0);
    expect(r.arrived).toBe(true);
    expect(sim.feet.y).toBeCloseTo(L.westWing, 1);
    const back = walk([...TO_WEST_WING].reverse(), levels({ patio: L.patioLow }));
    expect(back.arrived).toBe(true);
  });

  it('na alta, a passarela fica funda: ela volta ao seco', () => {
    const r = walk(TO_WEST_WING, levels({ patio: L.patioHigh }));
    expect(r.returns).toBeGreaterThan(0);
    expect(r.arrived).toBe(false);
  });

  it('a balança fica no seco da sala do recipiente, com lugar para o Mogu se curvar', () => {
    const s = site('sala do recipiente');
    const balance = s.pieces.find((p) => p.tag === 'balança')!;
    const at = fromSite(s, balance.dx ?? 0, balance.dz ?? 0);
    // O recipiente fica 1,25 m à frente do poste (SLUICE_BALANCE.basin), para o lado da escada
    const yaw = s.yaw + (balance.dyaw ?? 0);
    const basin = { x: at.x + Math.sin(yaw) * 1.25, z: at.z + Math.cos(yaw) * 1.25 };
    for (const lv of [levels({ patio: L.patioLow }), levels({ patio: L.patioHigh })]) {
      expect(depthWith(lv)(basin.x, floor(basin.x, basin.z), basin.z)).toBeLessThanOrEqual(0);
    }
    expect(ground.terrain.slopeAt(basin.x + Math.sin(yaw) * 1.5, basin.z + Math.cos(yaw) * 1.5)).toBeLessThan(5);
  });

  it('com o claustro de baixo cheio não se chega ao cais; escoado, do átrio ao cais andando', () => {
    const full = walk(TO_QUAY, levels({ 'claustro-baixo': L.cloisterFull }));
    expect(full.returns).toBeGreaterThan(0);
    for (const patio of [L.patioLow, L.patioHigh]) {
      const r = walk(TO_QUAY, levels({ 'claustro-baixo': L.cloisterDrained, patio }));
      expect(r.returns).toBe(0);
      expect(r.arrived).toBe(true);
      expect(sim.feet.y).toBeCloseTo(L.quay, 1);
    }
  });

  it('os destroços fazem a ponte do cais à sacada, e ficam longe do átrio, da passarela e do resto do pátio', () => {
    const quay = site('cais');
    // Da beira do cais à primeira jangada, e de uma jangada à outra: um pulo
    const first = TEMPLE_FLOATERS[0];
    expect(first.z).toBeLessThan(quay.z - quay.halfZ);
    expect(quay.z - quay.halfZ - first.z).toBeLessThan(3);
    for (let i = 0; i + 1 < TEMPLE_FLOATERS.length; i++) {
      const a = TEMPLE_FLOATERS[i];
      const b = TEMPLE_FLOATERS[i + 1];
      expect(Math.hypot(a.x - b.x, a.z - b.z) + (a.leash ?? 6) + (b.leash ?? 6)).toBeLessThan(5.5);
    }
    // Longe do átrio (de cima, com pulo duplo, se alcança uns 10 m), da descida e da passarela
    const atriumEdge = (x: number, z: number) => Math.hypot(Math.max(0, Math.abs(x) - 13), Math.max(0, 67 - z));
    const walkway = (x: number, z: number) => Math.min(...[...WALKWAY, [-10, 68.5] as const].map(([wx, wz]) => Math.hypot(x - wx, z - wz)));
    for (const f of TEMPLE_FLOATERS) {
      expect(atriumEdge(f.x, f.z) - (f.leash ?? 6)).toBeGreaterThan(12);
      expect(walkway(f.x, f.z) - (f.leash ?? 6)).toBeGreaterThan(12);
    }
    // O cais também fica longe do átrio e da borda da câmara (senão se pula direto)
    expect(atriumEdge(quay.x + quay.halfX, quay.z - quay.halfZ)).toBeGreaterThan(12);
    expect(quay.z - quay.halfZ - 34).toBeGreaterThan(8);
    // A sacada fica de frente para a última jangada: o vão do guarda-corpo (x da peça ±1,15) cobre o
    // z dela, e a jangada (2 × 1,1 m) não entra debaixo do piso da sacada (frente em z da peça 1,45)
    const last = TEMPLE_FLOATERS[TEMPLE_FLOATERS.length - 1];
    const chamber = site('câmara dos sapatos');
    const balcony = chamber.pieces.find((x) => x.piece === 'temple-cloister-balcony')!;
    const at = fromSite(chamber, balcony.dx ?? 0, balcony.dz ?? 0);
    const front = at.x - 1.45;
    expect(Math.abs(last.z - at.z) + (last.leash ?? 6)).toBeLessThan(1.15);
    expect(last.x + (last.leash ?? 6) + 1).toBeLessThan(front + 0.05);
    expect(front - last.x).toBeLessThan(2.5);
  });

  it('na baixa, a borda da câmara fica fora de alcance de qualquer jangada; na alta, a um pulo', () => {
    const lowTop = L.patioLow + RAFT_TOP;
    const highTop = L.patioHigh + RAFT_TOP;
    expect(L.chamber - lowTop).toBeGreaterThan(REACH + 0.25);
    expect(L.chamber - highTop).toBeLessThan(playerConfig.jumpHeight + playerConfig.ledgeMax);
    // Na alta, o topo da jangada fica rente ao cais: a ponte continua o piso dele
    expect(Math.abs(highTop - L.quay)).toBeLessThan(0.03);
    // O cais (fixo) também fica fora de alcance da borda, mesmo que estivesse colado
    expect(L.chamber - L.quay).toBeGreaterThan(2.2);
  });

  /**
   * Na jangada de frente para a sacada (uma caixa no lugar dela), corre para o paredão e pula (um
   * pulo só, ou o duplo com várias esperas) e sobe se agarrar: a maior altura a que chegou.
   */
  function climbFromRaft(patio: number): number {
    const last = TEMPLE_FLOATERS[TEMPLE_FLOATERS.length - 1];
    const top = patio + RAFT_TOP;
    const raft = sim.physics.addFixedBox(new THREE.Vector3(1.1, 0.12, 2), new THREE.Vector3(last.x, top - 0.06, last.z));
    sim.player.waterDepthAt = depthWith(levels({ patio }));
    let best = -Infinity;
    for (const from of [-0.4, 0.6]) {
      for (const second of [null, 0.15, 0.25, 0.35, 0.45, 0.6]) {
        sim.placeAt(last.x + from, last.z, top);
        sim.move(1, 0);
        sim.step(0.1);
        sim.press('jump');
        if (second !== null) {
          sim.step(second);
          sim.press('jump');
        }
        sim.step(1.4);
        if (sim.player.state === 'hang') {
          sim.press('jump');
          sim.step(1.2);
        }
        sim.move(0, 0);
        sim.step(0.4);
        best = Math.max(best, sim.feet.y);
      }
    }
    sim.physics.remove([raft]);
    return best;
  }

  it('na alta, da última jangada ela agarra a borda e sobe na câmara; na baixa, nem com o pulo duplo', () => {
    expect(climbFromRaft(L.patioHigh)).toBeCloseTo(L.chamber, 0);
    expect(climbFromRaft(L.patioLow)).toBeLessThan(L.chamber - 1.5);
  });

  it('o lago só se atravessa com os mizugumo: fundo entre as colunas, longe da margem, e o Mogu não leva', () => {
    const lake = def.waters.find((w) => w.name === 'lago')!;
    expect(lake.noRide).toBe(true);
    const depth = depthWith(levels());
    // Da beira seca da câmara até a primeira coluna, de coluna em coluna, e até o patamar do salão
    const supports = [{ x: 31, z: 20.5 }, ...LAKE_STUMPS, { x: 31, z: -33 }];
    const breath = mizugumoConfig.seconds * playerConfig.jogSpeed;
    for (let i = 0; i + 1 < supports.length; i++) {
      const a = supports[i];
      const b = supports[i + 1];
      const gap = Math.hypot(a.x - b.x, a.z - b.z);
      // Longe demais para pular (pulo duplo correndo, com folga) e perto o bastante para um fôlego no trote
      expect(gap).toBeGreaterThan(10);
      expect(gap).toBeLessThan(breath - 2);
      // No meio do caminho, fundo
      for (let t = 0.2; t <= 0.8; t += 0.1) {
        const x = a.x + (b.x - a.x) * t;
        const z = a.z + (b.z - a.z) * t;
        expect(depth(x, floor(x, z), z), `${x}, ${z}`).toBeGreaterThan(playerConfig.wadeDepth);
      }
    }
    // As colunas: o topo um palmo acima d'água, cada uma no seu montinho
    const lakeSite = site('lago do claustro');
    const stumps = lakeSite.pieces.filter((p) => p.piece === 'temple-pillar-stump');
    expect(stumps).toHaveLength(LAKE_STUMPS.length);
    for (const s of stumps) {
      const top = s.y! + 1.2;
      expect(top - L.lake).toBeGreaterThan(0.15);
      // Com os mizugumo os pés ficam `sinkIn` abaixo da superfície: o degrau até o topo cabe no autostep, com folga
      expect(top - (L.lake - mizugumoConfig.sinkIn)).toBeLessThan(playerConfig.stepHeight - 0.05);
      const at = fromSite(lakeSite, s.dx ?? 0, s.dz ?? 0);
      expect(floor(at.x, at.z)).toBeGreaterThan(s.y! - 0.2);
    }
    // Sem os sapatos: entrar no lago do lado da câmara a devolve ao seco
    const r = walk([p(30, 31.5), p(31, 24), p(31, 12)], levels());
    expect(r.returns).toBeGreaterThan(0);
  });

  it('o salão: piso em HALL_FLOOR, colunas acima da água funda, a entrada acima dela', () => {
    const hall = site('salão dos sinos');
    expect(hall.height).toBe(HALL_FLOOR);
    for (const piece of hall.pieces.filter((x) => x.tag?.startsWith('coluna do salão '))) {
      // Acima da água funda, e subível dela com os mizugumo (os pés `sinkIn` abaixo da superfície), com folga
      expect(piece.y! + 1.2 - HALL_WATER.deep, piece.tag).toBeGreaterThan(0.15);
      expect(piece.y! + 1.2 - (HALL_WATER.deep - mizugumoConfig.sinkIn), piece.tag).toBeLessThan(playerConfig.stepHeight - 0.05);
      // Apoiada noutro toco, enterrado no piso (no máximo o plinto e a moldura do pé)
      const below = hall.pieces.find((x) => x !== piece && x.piece === piece.piece && x.dx === piece.dx && x.dz === piece.dz)!;
      expect(below.y! + 1.2, piece.tag).toBeCloseTo(piece.y!, 5);
      expect(below.y!, piece.tag).toBeLessThanOrEqual(HALL_FLOOR);
      expect(below.y!, piece.tag).toBeGreaterThan(HALL_FLOOR - 0.35);
    }
    // O patamar e o embasamento em volta seguram a água funda dentro do salão
    expect(L.landing).toBeGreaterThan(HALL_WATER.deep + 0.1);
    expect(depthWith(levels({ salao: HALL_WATER.deep }))(28, floor(28, -36), -36)).toBeLessThanOrEqual(0);
    // Do patamar (depois do lago) se desce andando ao salão
    const r = walk([p(30, -36), p(35, -36), p(35, -44), p(35, -47)], levels());
    expect(r.arrived).toBe(true);
    expect(sim.feet.y).toBeCloseTo(HALL_FLOOR, 1);
  });

  it('o atalho do salão desce ao átrio por uma laje alta: de lá se desce, do átrio não se sobe', () => {
    expect(8.2 - L.atrium).toBeGreaterThan(REACH + 0.3);
    const down = walk([p(16, 92), p(10, 92)], levels());
    expect(down.arrived).toBe(true);
    expect(sim.feet.y).toBeCloseTo(L.atrium, 1);
    // Do átrio, correndo contra a laje e pulando duas vezes: não sobe
    sim.player.waterDepthAt = depthWith(levels());
    sim.placeAt(11.5, 92, L.atrium);
    sim.move(1, 0);
    sim.step(0.2);
    sim.press('jump');
    sim.step(0.32);
    sim.press('jump');
    sim.step(1.2);
    if (sim.player.state === 'hang') {
      sim.press('jump');
      sim.step(1.2);
    }
    sim.move(0, 0);
    sim.step(0.3);
    expect(sim.feet.y).toBeLessThan(L.atrium + 1);
  });
});
