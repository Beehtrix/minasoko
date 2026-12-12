import { describe, expect, it } from 'vitest';
import { sanitizeSave } from '../src/core/save-game';
import { OBJECTIVES } from '../src/story/objectives';
import { HIDDEN_TITLE, QuestLog, VILLAGE_REQUESTS, sanitizeQuests } from '../src/story/quest-log';
import { VILLAGER_WANTS } from '../src/villagers/village-director';
import { MAPS } from '../src/world/maps';

const names: Record<string, string> = { onigiri: 'Onigiri', cucumber: 'Pepino' };
const mapName = (id: string): string | undefined => MAPS[id]?.name;

describe('diário de missões', () => {
  it('tem um pedido por ofício que aceita algo', () => {
    expect(VILLAGE_REQUESTS.map((r) => r.job).sort()).toEqual(Object.keys(VILLAGER_WANTS).sort());
  });

  it('o rumo da história mostra as cumpridas, a da vez e só a próxima escondida', () => {
    const log = new QuestLog();
    const start = log.storyEntries(OBJECTIVES, 0, mapName);
    expect(start.map((e) => e.state)).toEqual(['current', 'unknown']);
    expect(start[0].title).toBe(OBJECTIVES[0].text);
    expect(start[1].title).toBe(HIDDEN_TITLE);
    const middle = log.storyEntries(OBJECTIVES, 1, mapName);
    expect(middle.map((e) => e.state)).toEqual(['done', 'current', 'unknown']);
    const end = log.storyEntries(OBJECTIVES, OBJECTIVES.length, mapName);
    expect(end.every((e) => e.state === 'done')).toBe(true);
  });

  it('um pedido aparece ao cumprimentar e se cumpre com o item certo', () => {
    const log = new QuestLog((id) => names[id] ?? id);
    expect(log.villageEntries().every((e) => e.state === 'unknown')).toBe(true);
    expect(log.met('hoe')).toBe(true);
    expect(log.met('hoe')).toBe(false);
    const hoe = () => log.villageEntries().find((e) => e.id === 'pedido:hoe')!;
    expect(hoe().state).toBe('open');
    expect(hoe().title).toBe('Levar onigiri ao lavrador');
    // O que ele não quer não cumpre
    expect(log.delivered('hoe', 'cucumber')).toBe(false);
    expect(log.delivered('hoe', 'onigiri')).toBe(true);
    expect(log.delivered('hoe', 'onigiri')).toBe(false);
    expect(hoe().state).toBe('done');
    expect(log.doneCount).toBe(1);
  });

  it('dar sem ter cumprimentado também conta como conhecer', () => {
    const log = new QuestLog((id) => names[id] ?? id);
    expect(log.delivered('sit', 'cucumber')).toBe(true);
    expect(log.metCount).toBe(1);
    expect(log.villageEntries().find((e) => e.id === 'pedido:sit')!.title).toBe('Levar pepino ou onigiri ao velho da casa de chá');
  });

  it('quem não tem pedido conta como conhecido, mas não abre missão', () => {
    const log = new QuestLog();
    log.met('carry');
    expect(log.metCount).toBe(1);
    expect(log.delivered('carry', 'onigiri')).toBe(false);
    expect(log.villageEntries().some((e) => e.state !== 'unknown')).toBe(false);
  });

  it('vai e volta do save, e o save estragado só perde o diário', () => {
    const log = new QuestLog();
    log.met('sweep');
    log.delivered('hoe', 'onigiri');
    const copy = new QuestLog();
    copy.load(log.serialize());
    expect(copy.serialize()).toEqual(log.serialize());
    expect(sanitizeQuests({ met: ['sweep', 'dragão', 3], done: 'x' })).toEqual({ met: ['sweep'], done: [] });
    expect(sanitizeQuests({ met: [], done: [] })).toBeNull();
    expect(sanitizeQuests('lixo')).toBeNull();
    const base = { map: 'minasoko', x: 1, y: 2, z: 3, facing: 0, dish: 1, savedAt: 0 };
    expect(sanitizeSave({ ...base, quests: { met: ['hoe'], done: ['hoe'] } }, (id) => id in MAPS)?.quests).toEqual({ met: ['hoe'], done: ['hoe'] });
    expect(sanitizeSave({ ...base, quests: 42 }, (id) => id in MAPS)?.quests).toBeUndefined();
  });
});
