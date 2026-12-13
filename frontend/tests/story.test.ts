import { describe, expect, it } from 'vitest';
import { OBJECTIVES, OBJECTIVES_DONE, ObjectiveTracker, objectivePoint } from '../src/story/objectives';
import { objectiveTarget } from '../src/ui/waypoint';
import { gateSiteOf } from '../src/world/gates';
import { MAPS } from '../src/world/maps';
import { GameState } from '../src/core/game-state';
import { INTRO, type StoryPanel } from '../src/story/intro-script';
import { StoryDirector } from '../src/story/story-director';
import { text } from '../src/ui/strings';

describe('roteiro da abertura', () => {
  it('tem seis painéis, cada um com a sua pintura, a descrição dela e pelo menos uma linha', () => {
    expect(INTRO).toHaveLength(6);
    expect(new Set(INTRO.map((p) => p.id)).size).toBe(INTRO.length);
    for (const panel of INTRO) {
      expect(panel.alt.length, panel.id).toBeGreaterThan(20);
      expect(panel.lines.length, panel.id).toBeGreaterThan(0);
      // Linhas curtas: cabem em duas linhas de tela no pergaminho
      for (const line of panel.lines) expect(line.length, line).toBeLessThanOrEqual(110);
    }
    expect(text.story.numerals.length).toBeGreaterThanOrEqual(INTRO.length);
  });

  it('nomeia as três províncias e não dá palavras ao Mogu', () => {
    const all = INTRO.flatMap((p) => p.lines).join(' ');
    for (const name of ['Minasoko', 'Iwane', 'Homura']) expect(all).toContain(name);
    expect(all).not.toContain('Mogu');
  });
});

describe('diretor da abertura', () => {
  const panels: StoryPanel[] = [
    { id: 'river', alt: '', lines: ['a', 'b', 'c'] },
    { id: 'seal', alt: '', lines: ['d'] },
    { id: 'campfire', alt: '', lines: ['e', 'f'] },
  ];

  it('começa com a primeira linha do primeiro painel na tela', () => {
    const story = new StoryDirector(panels);
    expect(story.index).toBe(0);
    expect(story.shown).toEqual(['a']);
    expect(story.panelDone).toBe(false);
    expect(story.done).toBe(false);
  });

  it('avança linha por linha, depois vira o painel, e termina depois do último', () => {
    const story = new StoryDirector(panels);
    expect(story.advance()).toBe('line');
    expect(story.shown).toEqual(['a', 'b']);
    expect(story.advance()).toBe('line');
    expect(story.shown).toEqual(['a', 'b', 'c']);
    expect(story.panelDone).toBe(true);

    expect(story.advance()).toBe('panel');
    expect(story.index).toBe(1);
    expect(story.shown).toEqual(['d']);
    expect(story.panelDone).toBe(true);

    expect(story.advance()).toBe('panel');
    expect(story.shown).toEqual(['e']);
    expect(story.advance()).toBe('line');
    expect(story.done).toBe(false);
    expect(story.advance()).toBe('end');
    expect(story.done).toBe(true);
    expect(story.shown).toEqual([]);
    // Avançar depois do fim não faz mais nada
    expect(story.advance()).toBe('end');
  });

  it('pular vai direto ao fim, de qualquer ponto, e dá para recomeçar', () => {
    const story = new StoryDirector(panels);
    story.advance();
    story.skip();
    expect(story.done).toBe(true);
    expect(story.advance()).toBe('end');
    story.reset();
    expect(story.done).toBe(false);
    expect(story.index).toBe(0);
    expect(story.shown).toEqual(['a']);
  });

  it('percorre o roteiro de verdade: um avanço por linha', () => {
    const story = new StoryDirector(INTRO);
    const lines = INTRO.reduce((n, p) => n + p.lines.length, 0);
    let steps = 0;
    while (story.advance() !== 'end') steps++;
    // A primeira linha já está na tela; o último avanço é o que encerra
    expect(steps).toBe(lines - 1);
  });

  it('sem painéis, já nasce terminada', () => {
    expect(new StoryDirector([]).done).toBe(true);
  });
});

describe('a abertura na máquina de estados', () => {
  it('fica entre o título e o jogo, e não pausa', () => {
    const game = new GameState();
    expect(game.set('story')).toBe(true);
    expect(game.playing).toBe(false);
    expect(game.set('paused')).toBe(false);
    expect(game.set('title')).toBe(false);
    expect(game.set('playing')).toBe(true);
    expect(game.set('story')).toBe(false); // só do título
  });

  it('o título ainda leva direto ao jogo (mapas sem acampamento)', () => {
    const game = new GameState();
    expect(game.set('playing')).toBe(true);
  });
});

describe('rumo da história', () => {
  const mapOf = (id: string) => MAPS[id];

  it('todo objetivo aponta para um mapa e um lugar que existem, dentro do mapa', () => {
    expect(new Set(OBJECTIVES.map((o) => o.id)).size).toBe(OBJECTIVES.length);
    for (const goal of OBJECTIVES) {
      const def = MAPS[goal.map];
      expect(def, goal.id).toBeDefined();
      const at = objectivePoint(goal, def);
      expect(at, goal.id).not.toBeNull();
      expect(Math.abs(at!.x - (def.center?.x ?? 0)), goal.id).toBeLessThan(def.size / 2);
      expect(Math.abs(at!.z - (def.center?.z ?? 0)), goal.id).toBeLessThan(def.size / 2);
      expect(goal.id).not.toBe(OBJECTIVES_DONE);
    }
  });

  it('avança um por vez, só chegando perto e no mapa certo', () => {
    const tracker = new ObjectiveTracker(mapOf);
    const [first, second] = OBJECTIVES;
    const at = objectivePoint(first, MAPS[first.map])!;
    expect(tracker.update('iwane', at.x, at.z)).toBeNull(); // mapa errado
    expect(tracker.update(first.map, at.x + first.radius + 1, at.z)).toBeNull(); // longe
    expect(tracker.update(first.map, at.x, at.z)).toBe(first);
    expect(tracker.current).toBe(second);
    // Parada no mesmo lugar, o seguinte não se cumpre junto
    expect(tracker.update(first.map, at.x, at.z)).toBeNull();
  });

  it('o último leva a "fim"; o save volta ao mesmo, e um id desconhecido recomeça do primeiro', () => {
    const tracker = new ObjectiveTracker(mapOf);
    // Tudo já aconteceu: os de acontecimento se cumprem um por chamada, como os de chegada
    const all = { has: () => true, taken: () => true };
    for (const goal of OBJECTIVES) {
      const at = objectivePoint(goal, MAPS[goal.map])!;
      expect(tracker.update(goal.map, at.x, at.z, all)).toBe(goal);
    }
    expect(tracker.current).toBeNull();
    expect(tracker.saveId).toBe(OBJECTIVES_DONE);
    tracker.restore(OBJECTIVES[1].id);
    expect(tracker.current).toBe(OBJECTIVES[1]);
    tracker.restore('sumiu');
    expect(tracker.current).toBe(OBJECTIVES[0]);
    tracker.restore(OBJECTIVES_DONE);
    expect(tracker.current).toBeNull();
    tracker.restore(undefined);
    expect(tracker.current).toBe(OBJECTIVES[0]);
  });

  it('o templo vem entre o santuário e Iwane, nesta ordem', () => {
    const ids = OBJECTIVES.map((o) => o.id);
    const from = ids.indexOf('santuario');
    expect(ids.slice(from, from + 6)).toEqual(['santuario', 'chave', 'templo', 'sapatos', 'abade', 'iwane']);
  });

  it('os do templo se cumprem por acontecimento, em qualquer lugar, e não pela chegada', () => {
    const items = new Set<string>();
    const keys = new Set<string>();
    const ctx = { has: (id: string) => items.has(id), taken: (key: string) => keys.has(key) };
    const tracker = new ObjectiveTracker(mapOf);
    tracker.restore('chave');
    const goal = tracker.current!;
    const at = objectivePoint(goal, MAPS[goal.map])!;
    // Chegar ao porão não basta: precisa da chave
    expect(tracker.update('minasoko', at.x, at.z, ctx)).toBeNull();
    // Sem contexto, espera
    items.add('temple-key');
    expect(tracker.update('minasoko', at.x, at.z)).toBeNull();
    // Com a chave, cumpre longe dali e até em outro mapa
    expect(tracker.update('iwane', 0, 0, ctx)?.id).toBe('chave');
    expect(tracker.current?.id).toBe('templo');
    expect(tracker.update('minasoko', 0, 0, ctx)).toBeNull();
    keys.add('minasoko/templo/porta');
    expect(tracker.update('minasoko', 0, 0, ctx)?.id).toBe('templo');
    // Um por vez: os sapatos e o Abade, mesmo já acontecidos, saem em chamadas seguidas
    items.add('mizugumo');
    keys.add('templo/abade');
    expect(tracker.update('templo', 0, 0, ctx)?.id).toBe('sapatos');
    expect(tracker.update('templo', 0, 0, ctx)?.id).toBe('abade');
    expect(tracker.current?.id).toBe('iwane');
  });

  it('o rumo para Iwane, visto de Minasoko, é o portão do norte', () => {
    const toIwane = OBJECTIVES.find((o) => o.map === 'iwane')!;
    const gate = gateSiteOf(MAPS.minasoko, MAPS.minasoko.gates.find((g) => g.to.map === 'iwane')!);
    expect(objectiveTarget(MAPS.minasoko, toIwane, mapOf)).toEqual({ x: gate.x, z: gate.z, via: 'Iwane' });
    expect(objectiveTarget(MAPS.minasoko, null, mapOf)).toBeNull();
  });
});
