import { describe, expect, it } from 'vitest';
import { GameState } from '../src/core/game-state';
import { SETTINGS_RANGE, createDefaults } from '../src/core/settings';
import { formatPlayTime, saveFileName } from '../src/ui/menu-format';
import { ScreenStack } from '../src/ui/menu-nav';
import { chapterFound } from '../src/ui/screens/chapter-screen';
import { CreditsRoll } from '../src/ui/screens/credits-screen';
import { SETTINGS_TABS, TEXT_OPTIONS, VOLUMES, pick } from '../src/ui/screens/settings-screen';
import { text } from '../src/ui/strings';

describe('tempo jogado', () => {
  it('lê como gente: sem segundos, horas com os minutos em dois dígitos', () => {
    expect(formatPlayTime(0)).toBe('menos de um minuto');
    expect(formatPlayTime(59.9)).toBe('menos de um minuto');
    expect(formatPlayTime(60)).toBe('1 min');
    expect(formatPlayTime(12 * 60 + 40)).toBe('12 min');
    expect(formatPlayTime(3600)).toBe('1 h 00 min');
    expect(formatPlayTime(2 * 3600 + 5 * 60 + 59)).toBe('2 h 05 min');
  });

  it('valor estragado vira zero, não "NaN min"', () => {
    expect(formatPlayTime(Number.NaN)).toBe('menos de um minuto');
    expect(formatPlayTime(-30)).toBe('menos de um minuto');
  });
});

describe('aba Dados', () => {
  it('o arquivo exportado leva a data do dia', () => {
    expect(saveFileName(new Date(2026, 11, 3))).toBe('minasoko-save-2026-12-03.json');
  });

  it('a aba existe na ordem combinada', () => {
    expect(SETTINGS_TABS).toEqual(['graphics', 'camera', 'audio', 'access', 'bindings', 'data']);
    for (const tab of SETTINGS_TABS) expect(text.settings.tabs[tab]).toBeTruthy();
  });
});

describe('configurações reorganizadas', () => {
  it('cada opção de `audio` aparece numa aba só: volumes no Áudio, texto na Acessibilidade', () => {
    const keys = Object.keys(createDefaults().audio).sort();
    expect([...VOLUMES, ...TEXT_OPTIONS].sort()).toEqual(keys);
    // Os volumes são exatamente os que têm barra
    expect([...VOLUMES].sort()).toEqual(Object.keys(SETTINGS_RANGE.audio).sort());
  });

  it('"Restaurar padrão" de uma aba só devolve os campos dela', () => {
    const d = createDefaults().audio;
    expect(pick(d, VOLUMES)).toEqual({ master: d.master, music: d.music, sfx: d.sfx, ambience: d.ambience, voice: d.voice });
    expect(pick(d, TEXT_OPTIONS)).toEqual({ subtitles: d.subtitles, hints: d.hints, textSpeed: d.textSpeed, autoAdvance: d.autoAdvance });
  });
});

describe('fim de capítulo', () => {
  it('lista os selos (quando há) e depois os itens-chave', () => {
    expect(chapterFound(2, ['Sapatos mizugumo', 'Chave do templo'])).toEqual(['Selos de tinta: 2', 'Sapatos mizugumo', 'Chave do templo']);
    expect(chapterFound(0, ['Chave do templo'])).toEqual(['Chave do templo']);
    expect(chapterFound(0, [])).toEqual([]);
  });

  it('o estado do jogo entra no capítulo só jogando, e sai só de volta ao jogo', () => {
    const game = new GameState('playing');
    expect(game.set('chapter')).toBe(true);
    // Nem pausa (o pergaminho já está na frente) nem viagem
    expect(game.set('paused')).toBe(false);
    expect(game.set('travel')).toBe(false);
    expect(game.set('playing')).toBe(true);
    game.set('paused');
    expect(game.set('chapter')).toBe(false);
  });
});

describe('créditos', () => {
  it('rolam sozinhos até o fim e param lá', () => {
    const roll = new CreditsRoll(20, 2);
    roll.step(1, 100);
    expect(roll.offset).toBeCloseTo(20);
    for (let i = 0; i < 10; i++) roll.step(1, 100);
    expect(roll.offset).toBe(100);
    expect(roll.done(100)).toBe(true);
  });

  it('o empurrão na mão segura o rolar automático um tempo', () => {
    const roll = new CreditsRoll(20, 2);
    roll.nudge(50, 100);
    expect(roll.offset).toBe(50);
    roll.step(1.5, 100);
    expect(roll.offset).toBe(50);
    roll.step(0.5, 100);
    roll.step(1, 100);
    expect(roll.offset).toBeCloseTo(70);
    // Não passa das pontas
    expect(roll.nudge(-500, 100)).toBe(0);
    expect(roll.nudge(500, 100)).toBe(100);
  });

  it('com reduzir movimento só anda na mão', () => {
    const roll = new CreditsRoll(20, 0);
    roll.step(5, 100, false);
    expect(roll.offset).toBe(0);
    roll.nudge(30, 100);
    roll.step(5, 100, false);
    expect(roll.offset).toBe(30);
  });

  it('não inventa ninguém: o único nome é o do autor', () => {
    const all = text.credits.sections.flatMap((s) => [s.heading, ...s.lines]).join('\n');
    expect(all).toContain('Ícaro Wuandson');
    expect(all).toContain('three.js');
    expect(all).toContain('Rapier');
    expect(all).toContain('Blender');
  });
});

describe('pilha de telas', () => {
  it('troca a raiz sem fechar as telas de cima', () => {
    const stack = new ScreenStack('título');
    stack.push('configurações');
    stack.replaceRoot('título novo');
    expect(stack.top).toBe('configurações');
    expect(stack.depth).toBe(2);
    stack.pop();
    expect(stack.top).toBe('título novo');
  });
});
