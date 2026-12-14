import { describe, expect, it } from 'vitest';
import { Ambience, SHOTS, bambooSpot, wetlandAmount, type AmbientShot, type Hearing } from '../src/core/ambience';
import { GameSounds, NOTICE_RANGE, pantGap, strideWarnDue } from '../src/core/game-sounds';
import { NoticeWatch, noticeFor, noticeWatchConfig, type WatchedEnemy } from '../src/core/notice-watch';
import type { Awareness } from '../src/enemies/enemy-ai';
import { MenuSounds } from '../src/ui/menu-sounds';
import { BirdCalls, type CallingBird } from '../src/wildlife/bird-calls';
import { BIRD_SPECIES } from '../src/wildlife/bird-species';
import type { BirdState } from '../src/wildlife/birds';
import { fakeAudio } from './support/fake-audio';

const KINDS = ['kawauso', 'kurozumi-soldier', 'funayurei', 'nure-onna'] as const;

describe('os sons novos tocam sem erro (o navegador recusaria rampa até zero ou valor inválido)', () => {
  it('a Nagi, os mizugumo, os portões, a interface e a defesa', () => {
    const { ctx, audio, out } = fakeAudio();
    const s = new GameSounds(audio, out);
    for (const play of [
      () => s.nagiHurt(0.2),
      () => s.nagiHurt(1),
      () => s.nagiFall(),
      () => s.nagiRevive(),
      () => s.nagiPant(true),
      () => s.nagiPant(false),
      () => s.waterStride(0.5, 0),
      () => s.waterStride(1, 1),
      () => s.strideWarn(),
      () => s.gate(),
      () => s.templeDoor('locked'),
      () => s.templeDoor('open'),
      () => s.pickup(),
      () => s.bagOpen(),
      () => s.mapOpen(),
      () => s.objective(),
      () => s.achievement(),
      // A defesa: aparo, bloqueio (fraco e forte), guarda quebrada, esquiva perfeita
      () => s.parry(),
      () => s.block(0.3),
      () => s.block(1),
      () => s.guardBreak(),
      () => s.perfectDodge(),
    ]) {
      const before = ctx.total;
      play();
      expect(ctx.total).toBeGreaterThan(before);
    }
  });

  it('a suspeita e o alerta de cada inimigo; longe, nada', () => {
    const { ctx, audio, out } = fakeAudio();
    const s = new GameSounds(audio, out);
    const h: Hearing = { x: 0, z: 0, rightX: 1, rightZ: 0 };
    s.hearing = h;
    for (const kind of KINDS) {
      for (const level of ['suspect', 'alert'] as const) {
        const before = ctx.total;
        s.enemyNotice(kind, level, { x: 6, z: 3 });
        expect(ctx.total).toBeGreaterThan(before);
      }
    }
    const before = ctx.total;
    s.enemyNotice('kawauso', 'alert', { x: NOTICE_RANGE.max + 5, z: 0 });
    expect(ctx.total).toBe(before);
  });

  it('o vento e a fogueira saem pelo canal de ambiente', () => {
    const { ctx, audio } = fakeAudio();
    const sfx = ctx.createGain();
    const amb = ctx.createGain();
    const s = new GameSounds(audio, sfx as unknown as AudioNode, amb as unknown as AudioNode);
    s.setWind(true, 0.5);
    s.setFire(true);
    // Os dois laços (vento e fogueira) terminam no ganho do ambiente; nada no de efeitos
    expect(amb.inputs.length).toBe(2);
    expect(sfx.inputs.length).toBe(0);
    expect(s.windGust).toBeGreaterThanOrEqual(0);
    s.update(0.5);
    expect(s.windGust).toBeLessThanOrEqual(1);
  });

  it('o menu abre com o som da bolsa ou do mapa, uma vez só', () => {
    const { audio, out } = fakeAudio();
    const menu = new MenuSounds(audio, out);
    let bag = 0;
    menu.openWith(() => bag++);
    menu.play('open');
    menu.play('open');
    expect(bag).toBe(1);
  });
});

describe('o aviso dos mizugumo e o fôlego cansado', () => {
  it('o aviso toca uma vez, ao cruzar ~1 s de fôlego', () => {
    const seconds = 4;
    let breath = 1;
    let warned = 0;
    for (let i = 0; i < 300; i++) {
      const before = breath;
      breath = Math.max(0, breath - 1 / 60 / seconds);
      if (strideWarnDue(before, breath, seconds)) {
        warned++;
        expect(breath * seconds).toBeLessThanOrEqual(1);
        expect(breath * seconds).toBeGreaterThan(0.9);
      }
    }
    expect(warned).toBe(1);
    // Enchendo de volta não avisa
    expect(strideWarnDue(0.2, 0.3, seconds)).toBe(false);
  });

  it('ofegante só cansada, e mais depressa quanto mais cansada', () => {
    expect(pantGap(0.3)).toBeNull();
    const some = pantGap(0.6)!;
    const lots = pantGap(1)!;
    expect(lots).toBeLessThan(some);
    expect(lots).toBeGreaterThan(0.3);
  });
});

/** Um inimigo de mentira com a atenção que o teste manda. */
function enemy(kind: (typeof KINDS)[number], x = 5): WatchedEnemy & { brain: { awareness: Awareness }; alive: boolean } {
  return { kind: { id: kind }, alive: true, position: { x, z: 0 }, brain: { awareness: 'patrol' } };
}

describe('o vigia da atenção dos inimigos', () => {
  it('"?" ao desconfiar da ronda, "!" ao entrar no alerta, nada no resto', () => {
    expect(noticeFor('patrol', 'suspicious')).toBe('suspect');
    expect(noticeFor('return', 'suspicious')).toBe('suspect');
    expect(noticeFor('suspicious', 'alert')).toBe('alert');
    expect(noticeFor('search', 'alert')).toBe('alert');
    expect(noticeFor('alert', 'search')).toBeNull();
    expect(noticeFor('search', 'suspicious')).toBeNull();
    expect(noticeFor('alert', 'alert')).toBeNull();
  });

  it('o primeiro quadro só registra; depois avisa cada mudança, sem repetir a suspeita', () => {
    const watch = new NoticeWatch();
    const e = enemy('kurozumi-soldier');
    e.brain.awareness = 'suspicious';
    expect(watch.update(0.016, [e], { x: 0, z: 0 })).toEqual([]);
    e.brain.awareness = 'patrol';
    watch.update(0.016, [e], { x: 0, z: 0 });
    e.brain.awareness = 'suspicious';
    expect(watch.update(0.016, [e], { x: 0, z: 0 }).map((n) => n.level)).toEqual(['suspect']);
    // Vai e volta logo: a segunda suspeita não soa; o alerta, sim
    e.brain.awareness = 'patrol';
    watch.update(0.016, [e], { x: 0, z: 0 });
    e.brain.awareness = 'suspicious';
    expect(watch.update(0.016, [e], { x: 0, z: 0 })).toEqual([]);
    e.brain.awareness = 'alert';
    expect(watch.update(0.016, [e], { x: 0, z: 0 }).map((n) => n.level)).toEqual(['alert']);
  });

  it('a luta dura enquanto alguém perto está em alerta, e mais um pouco', () => {
    const watch = new NoticeWatch();
    const near = enemy('nure-onna', 10);
    const far = enemy('funayurei', noticeWatchConfig.combatRange + 20);
    far.brain.awareness = 'alert';
    watch.update(0.1, [near, far], { x: 0, z: 0 });
    expect(watch.combat).toBe(false);
    near.brain.awareness = 'alert';
    watch.update(0.1, [near, far], { x: 0, z: 0 });
    expect(watch.combat).toBe(true);
    near.brain.awareness = 'search';
    watch.update(noticeWatchConfig.hold - 0.5, [near, far], { x: 0, z: 0 });
    expect(watch.combat).toBe(true);
    watch.update(1, [near, far], { x: 0, z: 0 });
    expect(watch.combat).toBe(false);
  });

  it('desmaiado não conta', () => {
    const watch = new NoticeWatch();
    const e = enemy('kawauso');
    watch.update(0.1, [e], { x: 0, z: 0 });
    e.alive = false;
    e.brain.awareness = 'alert';
    expect(watch.update(0.1, [e], { x: 0, z: 0 })).toEqual([]);
    expect(watch.combat).toBe(false);
  });
});

/** Uma ave de mentira. */
function bird(id: keyof typeof BIRD_SPECIES, x: number, state: BirdState = 'perch'): CallingBird & { state: BirdState } {
  return { species: BIRD_SPECIES[id], state, position: { x, z: 0 } };
}

describe('os cantos dos pássaros', () => {
  it('um bando que levanta voo bate as asas uma vez só', () => {
    let r = 0;
    const calls = new BirdCalls(() => (r = (r + 0.37) % 1));
    const flock = [bird('sparrow', 5), bird('sparrow', 5.3), bird('sparrow', 5.6)];
    calls.update(0.1, flock, { x: 0, z: 0 });
    for (const b of flock) b.state = 'fly';
    const out = calls.update(0.1, flock, { x: 0, z: 0 });
    expect(out.filter((c) => c.kind === 'flutter').length).toBe(1);
  });

  it('cada espécie canta do seu jeito: o pardal pousado, o milhafre só voando; longe, nada', () => {
    const calls = new BirdCalls(() => 0.5);
    const sparrow = bird('sparrow', 4);
    const kite = bird('kite', 60, 'perch');
    const farCrow = bird('crow', 500);
    const heard = new Set<AmbientShot>();
    for (let i = 0; i < 600; i++) for (const c of calls.update(0.1, [sparrow, kite, farCrow], { x: 0, z: 0 })) heard.add(c.kind);
    expect(heard.has('sparrow')).toBe(true);
    expect(heard.has('kite')).toBe(false);
    expect(heard.has('crow')).toBe(false);
    kite.state = 'fly';
    for (let i = 0; i < 600; i++) for (const c of calls.update(0.1, [kite], { x: 0, z: 0 })) heard.add(c.kind);
    expect(heard.has('kite')).toBe(true);
  });
});

describe('bichos e mata', () => {
  it('o bambuzal: em volta dentro dele, no ponto achado perto, nada longe', () => {
    const grove = (x: number, z: number): number => Math.max(0, 1 - Math.hypot(x - 30, z) / 12);
    expect(bambooSpot(grove, 30, 0)).toEqual({ x: 30, z: 0, d: 0 });
    const near = bambooSpot(grove, 18, 0)!;
    expect(near.d).toBe(8);
    expect(near.x).toBeGreaterThan(18);
    expect(bambooSpot(grove, -60, 0)).toBeNull();
  });

  it('a terra alagada: o alagado largo enche, uma beira estreita não', () => {
    const flat = (): number => 0.1;
    const shallow = (): number => 0.4;
    expect(wetlandAmount(0, 0, flat, shallow, 0)).toBe(1);
    // Morro seco com um filete d'água no meio
    const hill = (x: number, z: number): number => (Math.hypot(x, z) < 1 ? 0 : 6);
    const dry = (x: number, _y: number, z: number): number => (Math.hypot(x, z) < 1 ? 0.3 : 0);
    expect(wetlandAmount(0, 0, hill, dry, 0)).toBe(0);
  });

  it('as camadas e os sons da mata tocam sem erro; os sons novos têm alcance', () => {
    const { ctx, audio, out } = fakeAudio();
    const amb = new Ambience(audio, out);
    amb.setOn(true);
    const h: Hearing = { x: 0, z: 0, rightX: 1, rightZ: 0 };
    for (let i = 0; i < 200; i++) {
      ctx.currentTime += 0.05;
      amb.update(0.05, h, { stream: null, cascade: null, sea: null, lake: null, lantern: null, cicadas: 1, bamboo: { x: 3, z: 0, d: 3 }, wind: 0.8, marsh: 1 });
    }
    for (const kind of ['crow', 'sparrow', 'kite', 'heron', 'flutter', 'knock', 'frog', 'bubble'] as const) {
      expect(SHOTS[kind].max).toBeGreaterThan(SHOTS[kind].ref);
      const before = ctx.total;
      amb.shot(kind, 2, 1, h, 2);
      expect(ctx.total).toBeGreaterThan(before);
    }
    // O pardal é baixinho; o milhafre se ouve de longe
    expect(SHOTS.sparrow.volume).toBeLessThan(SHOTS.crow.volume);
    expect(SHOTS.kite.max).toBeGreaterThan(150);
  });
});
