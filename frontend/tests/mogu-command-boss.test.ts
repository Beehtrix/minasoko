import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { commandConfig, pickTarget, type CommandWorld } from '../src/companion/mogu-command';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot } from '../src/enemies/abbot';
import { AbbotFeature } from '../src/enemies/abbot-feature';
import { BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import type { Hit } from '../src/combat/targets';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O comando do Mogu e o Abade: na fase 3 o salão está fundo (mais que `commandConfig.waterDepth`),
 * e sem o chefe na lista de inimigos o comando virava "encher o prato", e a janela do jato
 * (`BossDirector.jet`) nunca chegava. A feature dá o Abade engajado (`moguFoes`), o comando mira no
 * peito dele, e esse ponto cai dentro da faixa que o diretor aceita.
 */
const FLOOR = 1;
const DT = 1 / 60;

const site = {
  name: HALL.site,
  x: 0,
  z: 0,
  yaw: 0,
  halfX: 12,
  halfZ: 9.5,
  blend: 1,
  height: FLOOR,
  pieces: [
    { model: 'temple-hall', piece: 'temple-hall' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: -11, dz: -1.5, dyaw: Math.PI / 2, tag: 'sino lateral 1' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 11, dz: -1.5, dyaw: -Math.PI / 2, tag: 'sino lateral 2' },
    { model: 'sunken-bell', piece: 'sunken-bell', dx: 9, dz: -8, tag: 'sino lateral 3' },
  ],
} as unknown as Site;

const salao: WaterBody = {
  name: 'salão',
  level: FLOOR + cfg.water.ankle,
  source: { x: 0, z: 0 },
  look: {} as WaterBody['look'],
  control: { id: HALL.water, min: FLOOR + cfg.water.ankle, max: FLOOR + cfg.water.deep },
};

const def = { id: 'templo', sites: [site], waters: [salao], siteHeight: () => FLOOR } as unknown as MapDefinition;

const nagi = (): BossFoe => ({ x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true });

const hit = (damage: number): Hit => ({ damage, dirX: 0, dirZ: -1, knockback: 9, lift: 0.5, finisher: true, x: 0, y: FLOOR + 1, z: 0, attack: 'slash1' });

/** O salão com água funda por toda parte (a fase 3), e os inimigos que o main juntaria. */
function hallWorld(waters: WaterLevels, enemies: CommandWorld['enemies']): CommandWorld {
  return {
    lanterns: [],
    enemies,
    groundAt: () => FLOOR,
    waterDepth: (_x, y) => Math.max(0, waters.levelOf(HALL.water) - y),
  };
}

describe('o comando do Mogu mira no Abade', () => {
  it('um alvo tipo chefe (alto) no cone vence a água funda e a mira é o peito dele', () => {
    const boss = { position: new THREE.Vector3(0, FLOOR, -4), alive: true, height: 2.2 };
    const deep = (): number => 1.2;
    const world: CommandWorld = { lanterns: [], enemies: [boss], groundAt: () => FLOOR, waterDepth: deep };
    const from = new THREE.Vector3(0, FLOOR, 4);
    const target = pickTarget(from, { x: 0, z: -1 }, world);
    expect(target?.kind).toBe('enemy');
    expect(target?.point.y).toBeCloseTo(FLOOR + 0.62 * 2.2);
    // Sem ele na lista (o bug): a mesma mira vira "encher o prato"
    expect(pickTarget(from, { x: 0, z: -1 }, { ...world, enemies: [] })?.kind).toBe('water');
    // Caído (fora da luta, debaixo d'água) não é alvo: volta a ser a água
    expect(pickTarget(from, { x: 0, z: -1 }, { ...world, enemies: [{ ...boss, alive: false }] })?.kind).toBe('water');
  });

  it('a feature só dá o Abade enquanto a luta vale', () => {
    const feature = new AbbotFeature();
    expect(feature.moguFoes()).toEqual([]);
    const abbot = new Abbot(null, null);
    (feature as unknown as { m: unknown }).m = { abbot };
    expect(feature.moguFoes()).toEqual([]);
    abbot.engaged = true;
    expect(feature.moguFoes()).toEqual([abbot]);
  });

  it('na fase 3, com o salão fundo, o comando mira nele e o jato no ponto escolhido o faz cambalear', () => {
    const arena = findArena(def)!;
    const waters = new WaterLevels('templo', def.waters);
    const abbot = new Abbot(null, null);
    const director = new BossDirector(arena, abbot, { waters, ledger: new PickupLedger(), groundAt: () => FLOOR, shades: null, random: () => 0.5 });
    const feature = new AbbotFeature();
    (feature as unknown as { m: unknown }).m = { abbot };
    const step = (): void => {
      director.fixedUpdate(DT, nagi());
      waters.update(DT);
    };
    const until = (done: () => boolean, limit: number): void => {
      for (let t = 0; t < limit && !done(); t += DT) step();
      expect(done()).toBe(true);
    };
    // A luta até a fase 3: a guarda cai, os três sinos, e o golpe que tira o resto até o piso
    until(() => director.stage === 'fight', cfg.intro + 1);
    abbot.takeHit(hit(abbot.maxHp));
    until(() => director.phase === 2 && waters.targetOf(HALL.water) === FLOOR + cfg.water.waist, 30);
    until(() => director.canRing(0), 30);
    for (const i of [0, 1, 2]) expect(director.ringBell(i)).toBe(true);
    abbot.takeHit(hit(999));
    until(() => abbot.act === 'exposed', 40);
    expect(director.phase).toBe(3);
    // O salão fundo o bastante para a água ser alvo do comando
    expect(waters.levelOf(HALL.water) - FLOOR).toBeGreaterThanOrEqual(commandConfig.waterDepth);

    // A Nagi a 5 m dele, olhando para ele
    const p = abbot.position;
    const from = new THREE.Vector3(p.x, FLOOR, p.z + 5);
    const target = pickTarget(from, { x: 0, z: -1 }, hallWorld(waters, feature.moguFoes()));
    expect(target?.kind).toBe('enemy');
    // O ponto do jato (o peito) dentro da faixa que o diretor aceita: ele cambaleia
    expect(director.jet(target!.point)).toBe(true);
    expect(abbot.act).toBe('stagger');
  });
});
