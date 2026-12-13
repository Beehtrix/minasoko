import { describe, expect, it } from 'vitest';
import { AUDIO_CHANNELS, channelLevels, clampVolume } from '../src/core/audio';
import {
  BOSS_SCORES,
  CODA_LENGTH,
  COMBAT_DRUMS,
  GAME_SCORE,
  GenerativeMusic,
  bossMusicFor,
  combatLevel,
  drumHit,
  drumsOf,
  scoreFor,
} from '../src/core/generative-music';
import { Perlin } from '../src/core/noise';
import { createDefaults, sanitize } from '../src/core/settings';
import { fakeAudio } from './support/fake-audio';

describe('os canais de som', () => {
  it('são quatro: música, efeitos, ambiente e vozes', () => {
    expect([...AUDIO_CHANNELS].sort()).toEqual(['ambience', 'music', 'sfx', 'voice']);
  });

  it('o volume fica entre 0 e 1; lixo vira o cheio', () => {
    expect(clampVolume(0.4)).toBe(0.4);
    expect(clampVolume(-1)).toBe(0);
    expect(clampVolume(3)).toBe(1);
    expect(clampVolume(Number.NaN)).toBe(1);
  });

  it('cada canal leva o seu volume, sem misturar', () => {
    const v = channelLevels({ master: 0.8, music: 0.1, sfx: 0.2, ambience: 0.3, voice: 0.4 });
    expect(v).toEqual({ master: 0.8, music: 0.1, sfx: 0.2, ambience: 0.3, voice: 0.4 });
  });

  it('as configurações guardam os cinco volumes (e um save antigo herda o de efeitos)', () => {
    const d = createDefaults();
    for (const k of ['master', 'music', 'sfx', 'ambience', 'voice'] as const) expect(d.audio[k]).toBeGreaterThan(0);
    const old = sanitize({ audio: { master: 1, music: 0.5, sfx: 0.35 } }, d);
    expect(old.audio.ambience).toBe(0.35);
    expect(old.audio.voice).toBe(0.35);
  });
});

describe('a escolha da partitura', () => {
  it('a luta com o Abade: a fase enquanto ele está de pé, a coda na derrota, a do mapa fora', () => {
    expect(bossMusicFor('idle', 1)).toBeNull();
    expect(bossMusicFor('intro', 1)).toBe(1);
    expect(bossMusicFor('fight', 1)).toBe(1);
    expect(bossMusicFor('fight', 2)).toBe(2);
    expect(bossMusicFor('fight', 3)).toBe(3);
    expect(bossMusicFor('defeat', 3)).toBe('coda');
    expect(bossMusicFor('done', 3)).toBeNull();
  });

  it('cada fase tem a sua partitura; sem fase, a do mapa', () => {
    expect(scoreFor(GAME_SCORE, null)).toBe(GAME_SCORE);
    expect(new Set([1, 2, 3].map((p) => scoreFor(GAME_SCORE, p as 1 | 2 | 3))).size).toBe(3);
    for (const p of [1, 2, 3] as const) expect(scoreFor(GAME_SCORE, p)).toBe(BOSS_SCORES[p - 1]);
  });

  it('o Abade acelera a cada fase, e os tambores dele tocam sempre', () => {
    const bpm = BOSS_SCORES.map((s) => drumsOf(s).bpm);
    expect(bpm[0]).toBeLessThan(bpm[1]);
    expect(bpm[1]).toBeLessThan(bpm[2]);
    for (const s of BOSS_SCORES) expect(combatLevel(s, false)).toBe(1);
  });

  it('a camada de luta das músicas dos mapas só entra com alguém em alerta', () => {
    expect(drumsOf(GAME_SCORE)).toBe(COMBAT_DRUMS);
    expect(combatLevel(GAME_SCORE, false)).toBe(0);
    expect(combatLevel(GAME_SCORE, true)).toBe(1);
  });

  it('a luta fica por baixo: tambor e bordão mais baixos que a melodia somada', () => {
    for (const s of [GAME_SCORE, ...BOSS_SCORES]) {
      const d = drumsOf(s);
      expect(d.volume).toBeLessThanOrEqual(0.2);
      expect(d.tension).toBeLessThan(0.05);
    }
  });
});

describe('o desenho do tambor', () => {
  const noise = new Perlin(4111);
  const count = (density: number): number => {
    let hits = 0;
    for (let s = 0; s < 8 * 64; s++) if (drumHit(noise, s, density)) hits++;
    return hits;
  };

  it('o primeiro tempo de todo compasso é o golpe forte', () => {
    for (let bar = 0; bar < 32; bar++) expect(drumHit(noise, bar * 8, 0.3)).toBe('don');
  });

  it('mais densidade, mais golpes; nunca todas as colcheias', () => {
    const sparse = count(0.1);
    const dense = count(0.5);
    expect(dense).toBeGreaterThan(sparse);
    expect(dense).toBeLessThan(8 * 64);
  });
});

describe('a música seguindo a luta (com um contexto de áudio de mentira)', () => {
  it('troca a partitura por fase, toca a coda na derrota e devolve a do mapa depois', () => {
    const { ctx, audio, out } = fakeAudio();
    const music = new GenerativeMusic(audio, out, GAME_SCORE);
    music.start();
    music.update();
    expect(music.playing).toBe(true);
    // A luta: o diretor conta a fase a cada passo; repetir não refaz nada
    music.followBoss('intro', 1);
    music.followBoss('fight', 1);
    const made = ctx.total;
    music.followBoss('fight', 1);
    expect(ctx.total).toBe(made);
    music.followBoss('fight', 2);
    music.followBoss('fight', 3);
    ctx.currentTime += 2;
    music.update();
    expect(music.playing).toBe(true);
    // A derrota: a coda, e a música para até ela acabar (mesmo com o 'done' chegando)
    music.followBoss('defeat', 3);
    music.followBoss('done', 3);
    expect(music.playing).toBe(false);
    ctx.currentTime += CODA_LENGTH - 1;
    music.update();
    expect(music.playing).toBe(false);
    ctx.currentTime += 1.5;
    music.update();
    expect(music.playing).toBe(true);
  });

  it('parada (pausa) durante a coda, não volta sozinha', () => {
    const { ctx, audio, out } = fakeAudio();
    const music = new GenerativeMusic(audio, out, GAME_SCORE);
    music.start();
    music.coda();
    music.stop();
    ctx.currentTime += CODA_LENGTH + 1;
    music.update();
    expect(music.playing).toBe(false);
  });

  it('a camada de luta entra e sai sem quebrar o agendamento', () => {
    const { ctx, audio, out } = fakeAudio();
    const music = new GenerativeMusic(audio, out, GAME_SCORE);
    music.setCombat(true); // antes de tocar: vale no start
    music.start();
    for (let i = 0; i < 40; i++) {
      ctx.currentTime += 0.25;
      if (i === 20) music.setCombat(false);
      music.update();
    }
    expect(music.playing).toBe(true);
  });
});
