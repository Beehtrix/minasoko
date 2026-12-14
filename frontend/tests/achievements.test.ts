import { describe, expect, it } from 'vitest';
import { ACHIEVEMENTS, AchievementTracker, type FeatDef } from '../src/progress/achievements';

function storage(): { getItem: (k: string) => string | null; setItem: (k: string, v: string) => void; data: Map<string, string> } {
  const data = new Map<string, string>();
  return { data, getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
}

describe('conquistas', () => {
  it('cada uma tem id único e um kanji só', () => {
    expect(new Set(ACHIEVEMENTS.map((a) => a.id)).size).toBe(ACHIEVEMENTS.length);
    for (const a of ACHIEVEMENTS) expect([...a.kanji]).toHaveLength(1);
  });

  it('um evento soma até a meta e avisa uma vez', () => {
    const feats = new AchievementTracker(storage());
    const seen: FeatDef[] = [];
    feats.onUnlock((d) => seen.push(d));
    for (let i = 0; i < 4; i++) feats.bump('kindled');
    expect(feats.has('chamas')).toBe(false);
    expect(feats.views().find((v) => v.def.id === 'chamas')).toMatchObject({ progress: 4, goal: 5, unlocked: false });
    feats.bump('kindled');
    feats.bump('kindled');
    expect(feats.has('chamas')).toBe(true);
    expect(seen.map((d) => d.id)).toEqual(['chamas']);
    expect(feats.views().find((v) => v.def.id === 'chamas')!.progress).toBe(5);
  });

  it('um estado informado nunca desce', () => {
    const feats = new AchievementTracker(storage());
    feats.report('mon', 60);
    feats.report('mon', 20);
    expect(feats.views().find((v) => v.def.id === 'bolsa')!.progress).toBe(60);
    feats.report('mon', 100);
    expect(feats.has('bolsa')).toBe(true);
    expect(feats.unlockedCount).toBe(1);
  });

  it('ficam guardadas de uma sessão para outra, e dado estragado não quebra', () => {
    const store = storage();
    const first = new AchievementTracker(store);
    first.bump('given');
    first.bump('kindled', 2);
    const again = new AchievementTracker(store);
    expect(again.has('mao-aberta')).toBe(true);
    expect(again.views().find((v) => v.def.id === 'chamas')!.progress).toBe(2);
    store.data.set('minasoko.achievements.v1', '{lixo');
    expect(new AchievementTracker(store).unlockedCount).toBe(0);
    store.data.set('minasoko.achievements.v1', JSON.stringify({ unlocked: ['inventada', 'ponte'], counters: { kindled: 'x', mon: -5, given: 3 } }));
    const odd = new AchievementTracker(store);
    expect(odd.unlockedCount).toBe(1);
    expect(odd.views().find((v) => v.def.id === 'mao-aberta')!.progress).toBe(1);
  });

  it('a defesa: dez aparos e cinco esquivas perfeitas', () => {
    const feats = new AchievementTracker(storage());
    for (let i = 0; i < 9; i++) feats.bump('parried');
    expect(feats.has('aparo')).toBe(false);
    expect(feats.views().find((v) => v.def.id === 'aparo')).toMatchObject({ progress: 9, goal: 10 });
    feats.bump('parried');
    expect(feats.has('aparo')).toBe(true);
    for (let i = 0; i < 4; i++) feats.bump('perfectDodge');
    expect(feats.has('esquiva')).toBe(false);
    feats.bump('perfectDodge');
    expect(feats.has('esquiva')).toBe(true);
  });

  it('sem armazenamento, valem na sessão', () => {
    const feats = new AchievementTracker(null);
    feats.bump('returned');
    expect(feats.has('distraida')).toBe(true);
  });
});
