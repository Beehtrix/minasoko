import { describe, expect, it } from 'vitest';
import { AbbotFeature } from '../src/enemies/abbot-feature';
import type { AbbotStrike } from '../src/enemies/abbot';
import type { FeatureContext } from '../src/world/map-features';
import { SUNKEN_BELL } from '../src/world/temple-mechanisms';

/**
 * O som do golpe que não valeu: o acerto do Abade só soa quando o dano pegou (a invencibilidade
 * recusa), e o sino lateral recusado na deixa do gesto não soa nem fica balançando.
 */

const strike = (damage: number): AbbotStrike => ({ damage, dirX: 1, dirZ: 0, knock: 5, lift: 1, attack: 'sweep', outcome: 'hit', x: 0, y: 1, z: 0 });

/** Um salão montado de mentira: só o que o fixedUpdate e o ring do feature tocam. */
function setup(opts: { strikes?: AbbotStrike[]; accept?: boolean; ringOk?: boolean; canRing?: boolean }) {
  const sounds: { kind: string; volume?: number }[] = [];
  const shots: string[] = [];
  const knocks: number[] = [];
  let effect: (() => void) | null = null;
  const rig = { index: 0, strikers: [], bells: [], t: -1 };
  const director = {
    stage: 'fight',
    phase: 1,
    watchNagi: () => {},
    fixedUpdate: () => opts.strikes ?? [],
    inside: () => true,
    // O corpo ainda avisa 'hit' (o golpe chegou): o feature não deve tocar o som por ele
    takeAbbotEvents: () => (opts.strikes ?? []).map((s) => ({ kind: 'hit', x: s.x, y: s.y, z: s.z, strength: s.damage / 3 })),
    takeNews: () => [],
    canRing: () => opts.canRing ?? true,
    ringBell: () => opts.ringOk ?? true,
  };
  const abbot = { engaged: true, syncCollider: () => {} };
  const m = {
    arena: { floor: 0, bells: [{ x: 3, y: 0, z: 4 }] },
    director,
    abbot,
    fx: { splash: () => {} },
    bells: [rig],
  };
  const feature = new AbbotFeature();
  (feature as unknown as { m: unknown }).m = m;
  const ctx = {
    playing: true,
    health: { dead: false, damage: () => opts.accept ?? true },
    player: { feet: { x: 0, y: 0, z: 0 }, collider: { halfHeight: () => 0.5 }, dodging: false, state: 'move', knock: (x: number) => void knocks.push(x) },
    // Como o do main: aplica o golpe e devolve se o dano valeu (o empurrão só então)
    receiveStrike: (s: AbbotStrike) => {
      const ok = opts.accept ?? true;
      if (ok) knocks.push(s.dirX);
      return ok;
    },
    targets: { add: () => {}, remove: () => {} },
    sounds: { abbot: (kind: string, volume?: number) => void sounds.push({ kind, volume }) },
    waters: { levelOf: () => 0 },
    ambience: { shot: (kind: string) => void shots.push(kind) },
    hearing: { x: 0, z: 0, right: { x: 1, z: 0 } },
    nagiAct: (_g: string, _t: unknown, fx: () => void) => {
      effect = fx;
    },
  } as unknown as FeatureContext;
  const ring = () => (feature as unknown as { ring: (c: FeatureContext, mm: unknown, r: unknown) => void }).ring(ctx, m, rig);
  return { feature, ctx, sounds, shots, knocks, rig, ring, cue: () => effect?.() };
}

describe('Abade: o som do acerto na Nagi', () => {
  it('soa uma vez quando o dano valeu', () => {
    const t = setup({ strikes: [strike(3)], accept: true });
    t.feature.fixedUpdate(t.ctx, 1 / 60);
    expect(t.sounds.filter((s) => s.kind === 'hit')).toEqual([{ kind: 'hit', volume: 1 }]);
    expect(t.knocks).toHaveLength(1);
  });

  it('fica calado (e sem empurrão) quando a invencibilidade recusa o dano', () => {
    const t = setup({ strikes: [strike(3)], accept: false });
    t.feature.fixedUpdate(t.ctx, 1 / 60);
    expect(t.sounds.filter((s) => s.kind === 'hit')).toHaveLength(0);
    expect(t.knocks).toHaveLength(0);
  });
});

describe('Abade: o sino lateral', () => {
  it('valendo: balança e soa na deixa do gesto', () => {
    const t = setup({ ringOk: true });
    t.ring();
    expect(t.rig.t).toBe(0);
    t.cue();
    expect(t.shots).toHaveLength(1);
    expect(t.rig.t).toBe(0);
  });

  it('recusado na deixa (a fase mudou no puxão): sem som, e o balanço acaba', () => {
    const t = setup({ ringOk: false });
    t.ring();
    t.cue();
    expect(t.shots).toHaveLength(0);
    // Passou do fim do balanço: o próximo quadro do update põe as peças em repouso e libera o sino
    expect(t.rig.t).toBeGreaterThan(SUNKEN_BELL.swing);
  });

  it('sem poder tocar: nem gesto nem balanço', () => {
    const t = setup({ canRing: false });
    t.ring();
    t.cue();
    expect(t.rig.t).toBe(-1);
    expect(t.shots).toHaveLength(0);
  });
});
