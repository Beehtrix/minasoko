import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import { tideConfig } from '../src/data/config';
import { DialogueFlags } from '../src/dialogue/flags';
import { MINASOKO } from '../src/world/maps/minasoko';
import type { FeatureContext } from '../src/world/map-features';
import { PickupLedger } from '../src/world/pickups';
import { SANDBAR } from '../src/world/tide-flats';
import { SANDBAR_LINE, SANDBAR_LINE_FEATURE, sandbarDry, seesSandbar } from '../src/world/tide-flats-line';
import { siteTideBells } from '../src/world/tide-bells';
import { siteTideChests } from '../src/world/tide-chest';
import { buildWorldGround, worldWaterDepth, type WorldGround } from '../src/world/world-level';

/**
 * A fala da Nagi na primeira vez que ela vê o banco de areia fora d'água (world/tide-flats-line.ts):
 * só com o banco seco e ela por perto, uma vez só (a marca fica nas conversas, que vão no save).
 */
let ground: WorldGround;
beforeAll(async () => {
  ground = buildWorldGround(await Physics.create());
});

/** Um FeatureContext só com o que a fala usa, com a maré em `tide.level`. */
function context(): { ctx: FeatureContext; lines: string[]; feet: THREE.Vector3; tide: { level: number }; talk: DialogueFlags; ledger: PickupLedger } {
  const lines: string[] = [];
  const feet = new THREE.Vector3();
  const tide = { level: tideConfig.high };
  const talk = new DialogueFlags();
  const ledger = new PickupLedger();
  const world = {
    def: MINASOKO,
    terrain: ground.terrain,
    waterDepthAt: (x: number, y: number, z: number) => worldWaterDepth(ground.terrain, x, y, z, tide.level),
    tideChests: siteTideChests('minasoko', MINASOKO.sites, MINASOKO.siteHeight),
  };
  const ctx = { world, player: { feet }, playing: true, talk, ledger, say: (line: string) => void lines.push(line) } as unknown as FeatureContext;
  return { ctx, lines, feet, tide, talk, ledger };
}

/** `seconds` de jogo em quadros de 1/30 s. */
const run = (ctx: FeatureContext, seconds: number): void => {
  for (let t = 0; t < seconds; t += 1 / 30) SANDBAR_LINE_FEATURE.update!(ctx, 1 / 30, t);
};

describe('a fala do banco de areia', () => {
  it('o banco conta como fora d\'água só perto da baixa', () => {
    const { ctx, tide } = context();
    for (const level of [tideConfig.low, tideConfig.low + 2 * tideConfig.wobble]) {
      tide.level = level;
      expect(sandbarDry(ctx.world), `maré ${level}`).toBe(true);
    }
    for (const level of [-0.7, 0, tideConfig.high]) {
      tide.level = level;
      expect(sandbarDry(ctx.world), `maré ${level}`).toBe(false);
    }
  });

  it('do alto do sino ela vê o banco; da vila, não', () => {
    const bell = siteTideBells(MINASOKO.sites, MINASOKO.siteHeight)[0];
    expect(seesSandbar(bell.stand.x, bell.stand.z)).toBe(true);
    expect(seesSandbar(0, 0)).toBe(false);
  });

  it('com a maré baixando, fala uma vez quando o banco aparece, e grava a marca', () => {
    const { ctx, lines, feet, tide, talk } = context();
    SANDBAR_LINE_FEATURE.load!(ctx);
    const bell = siteTideBells(MINASOKO.sites, MINASOKO.siteHeight)[0];
    feet.set(bell.stand.x, 0, bell.stand.z);
    // Ainda coberto: nada
    tide.level = -0.5;
    run(ctx, 5);
    expect(lines).toEqual([]);
    // Apareceu: espera um instante e fala
    tide.level = tideConfig.low;
    run(ctx, SANDBAR_LINE.wait * 0.5);
    expect(lines).toEqual([]);
    run(ctx, SANDBAR_LINE.wait);
    expect(lines).toEqual([SANDBAR_LINE.line]);
    expect(talk.has(SANDBAR_LINE.flag)).toBe(true);
    // A maré sobe e baixa de novo: não repete
    tide.level = 0.5;
    run(ctx, 2);
    tide.level = tideConfig.low;
    run(ctx, 5);
    expect(lines).toHaveLength(1);
    // A marca vai e volta do save das conversas
    const saved = new DialogueFlags();
    saved.load(talk.serialize());
    expect(saved.has(SANDBAR_LINE.flag)).toBe(true);
  });

  it('longe do banco, ou fora do jogo, não fala', () => {
    const { ctx, lines, feet, tide } = context();
    SANDBAR_LINE_FEATURE.load!(ctx);
    tide.level = tideConfig.low;
    feet.set(0, 0, 0);
    run(ctx, 5);
    expect(lines).toEqual([]);
    const [x, z] = SANDBAR.points[0];
    feet.set(x - 3, 0, z);
    (ctx as { playing: boolean }).playing = false;
    run(ctx, 5);
    expect(lines).toEqual([]);
  });

  it('quem já abriu o baú do porão (save de antes) já conhece o caminho: a marca entra calada', () => {
    const { ctx, lines, feet, tide, talk, ledger } = context();
    SANDBAR_LINE_FEATURE.load!(ctx);
    ledger.claim(siteTideChests('minasoko', MINASOKO.sites, MINASOKO.siteHeight)[0].key);
    const [x, z] = SANDBAR.points[0];
    feet.set(x - 3, 0, z);
    tide.level = tideConfig.low;
    run(ctx, 5);
    expect(lines).toEqual([]);
    expect(talk.has(SANDBAR_LINE.flag)).toBe(true);
  });

  it('noutro mapa, nada', () => {
    const { ctx, lines, feet, tide } = context();
    (ctx.world as { def: unknown }).def = { ...MINASOKO, id: 'iwane' };
    const [x, z] = SANDBAR.points[0];
    feet.set(x - 3, 0, z);
    tide.level = tideConfig.low;
    run(ctx, 5);
    expect(lines).toEqual([]);
  });
});
