import { describe, expect, it } from 'vitest';
import { GESTURE_TIME } from '../src/companion/mogu-gestures';
import { GameState } from '../src/core/game-state';
import { sanitizeSave } from '../src/core/save-game';
import { createDefaults, sanitize } from '../src/core/settings';
import { CONVERSATIONS, type ConversationId } from '../src/dialogue/conversations';
import { DialogueDirector, autoWait, lineText } from '../src/dialogue/dialogue-director';
import { DialogueFlags, WORLD_FACTS, flagOf, sanitizeFlags, type WorldFact } from '../src/dialogue/flags';
import { SPEAKERS } from '../src/dialogue/speakers';
import type { Conversation, LineStep, Step } from '../src/dialogue/types';
import { STAND_GESTURES } from '../src/player/nagi-clips';
import { MAPS } from '../src/world/maps';

const talk = (steps: Step[]): Conversation => ({ id: 'teste', cast: ['nagi', 'mogu'], steps });

/** Escreve a fala inteira (passos de 1/60 s) e devolve quantos passos levou. */
function typeAll(d: DialogueDirector, cps = 40): number {
  let frames = 0;
  while (!d.complete && frames < 10_000) {
    d.type(1 / 60, cps);
    frames++;
  }
  return frames;
}

describe('conversas do jogo', () => {
  const all = Object.values(CONVERSATIONS) as readonly Conversation[];

  it('cada uma tem dois falantes conhecidos, e só eles falam', () => {
    for (const c of all) {
      const [left, right] = c.cast;
      expect(left, c.id).not.toBe(right);
      for (const who of c.cast) expect(SPEAKERS[who], c.id).toBeDefined();
      for (const step of c.steps) if ('who' in step) expect(c.cast, `${c.id}: ${step.who}`).toContain(step.who);
    }
  });

  it('o Mogu nunca fala: as falas dele são só ação', () => {
    for (const c of all)
      for (const step of c.steps)
        if ('who' in step && step.who === 'mogu') {
          expect(step.text, c.id).toBeUndefined();
          expect(step.act?.length, c.id).toBeGreaterThan(0);
        }
  });

  it('falas curtas (cabem em três linhas da caixa) e nenhuma vazia', () => {
    for (const c of all)
      for (const step of c.steps) {
        if (!('who' in step)) continue;
        const text = lineText(step);
        expect(text.length, text).toBeGreaterThan(0);
        expect(text.length, text).toBeLessThanOrEqual(120);
      }
  });

  it('os gestos existem para quem os faz', () => {
    const nagi = new Set<string>(STAND_GESTURES);
    const mogu = new Set<string>(Object.keys(GESTURE_TIME));
    for (const c of all)
      for (const step of c.steps) {
        if (!('who' in step) || !step.gesture) continue;
        expect(step.who === 'mogu' ? mogu.has(step.gesture) : nagi.has(step.gesture), `${c.id}: ${step.gesture}`).toBe(true);
      }
  });

  it('todo salto vai a um rótulo que existe, sem rótulo repetido', () => {
    for (const c of all) {
      const labels = c.steps.flatMap((s) => ('label' in s ? [s.label] : []));
      expect(new Set(labels).size, c.id).toBe(labels.length);
      const targets = c.steps.flatMap((s) => ('goto' in s ? [s.goto] : 'choose' in s ? s.choose.flatMap((o) => (o.goto ? [o.goto] : [])) : []));
      for (const t of targets) expect(labels, `${c.id}: ${t}`).toContain(t);
    }
  });

  it('as perguntas ao mundo (`@`) são as que o jogo responde, e o mundo não se marca por conversa', () => {
    const known = new Set<string>(WORLD_FACTS);
    for (const c of all) {
      const conditions = c.steps.flatMap((s) => ('if' in s ? [s.if] : 'choose' in s ? s.choose.flatMap((o) => (o.if ? [o.if] : [])) : []));
      for (const cond of conditions) if (flagOf(cond).startsWith('@')) expect(known.has(flagOf(cond)), `${c.id}: ${cond}`).toBe(true);
      const sets = c.steps.flatMap((s) => ('set' in s ? [s.set] : 'choose' in s ? s.choose.flatMap((o) => (o.set ? [o.set] : [])) : []));
      for (const set of sets) expect(set.startsWith('@'), `${c.id}: ${set}`).toBe(false);
    }
  });

  it('toda escolha, em qualquer ordem e com o mundo em qualquer ponto, chega ao fim (também nas voltas)', () => {
    const worlds: WorldFact[][] = [[], ['@mare-baixa'], ['@chave', '@templo', '@mare-alta'], ['@chave', '@templo', '@mizugumo', '@abade']];
    for (const c of all)
      for (const facts of worlds)
        for (let pick = 0; pick < 4; pick++) {
          const flags = new DialogueFlags();
          flags.setFacts(facts);
          for (let round = 0; round < 3; round++) {
            const d = new DialogueDirector(c, flags);
            // Cada escolha seguinte pega a opção do lado: quem volta à pergunta não fica num laço
            let made = 0;
            let steps = 0;
            while (!d.done && steps++ < 200) {
              if (d.choices) d.choose((pick + made++) % d.choices.length);
              else d.advance();
            }
            expect(d.done, `${c.id} (opção ${pick}, volta ${round}, ${facts.join(' ')})`).toBe(true);
          }
        }
  });
});

/** Percorre a conversa escolhendo sempre a opção `pick` (ou a última, se não houver tantas). */
function walk(id: ConversationId, flags: DialogueFlags, pick: number): string[] {
  const d = new DialogueDirector(CONVERSATIONS[id], flags);
  const said: string[] = [];
  for (let i = 0; i < 100 && !d.done; i++) {
    if (d.choices) d.choose(Math.min(pick, d.choices.length - 1));
    else {
      said.push(d.text);
      d.advance();
      d.advance();
    }
  }
  return said;
}

/** Marcas novas, com o mundo como em `facts`. */
function flagsWith(...facts: WorldFact[]): DialogueFlags {
  const flags = new DialogueFlags();
  flags.setFacts(facts);
  return flags;
}

describe('a Tsubame', () => {
  it('no primeiro encontro se apresenta; depois, só lembra', () => {
    const flags = new DialogueFlags();
    const first = walk('tsubame', flags, 2);
    expect(first.join(' ')).toContain('Tsubame. Mensageira.');
    expect(flags.has('tsubame:conheceu')).toBe(true);
    const again = walk('tsubame', flags, 1);
    expect(again.join(' ')).not.toContain('Tsubame. Mensageira.');
    expect(again.length).toBeLessThan(first.length);
  });

  it('ouvir o boato marca o templo; desconfiar dela muda o tom dali em diante', () => {
    const curious = new DialogueFlags();
    walk('tsubame', curious, 0);
    expect(curious.has('tsubame:templo')).toBe(true);
    expect(walk('tsubame', curious, 0).join(' ')).toContain('sinos');
    const wary = new DialogueFlags();
    walk('tsubame', wary, 1);
    expect(wary.has('tsubame:desconfia')).toBe(true);
    expect(walk('tsubame', wary, 0).join(' ')).toContain('E lê.');
  });

  it('depois do Abade, deixa escapar o que sabe uma vez; perguntar quem paga vira desconfiança', () => {
    const flags = flagsWith('@abade');
    walk('tsubame', flags, 2);
    expect(walk('tsubame', flags, 0).join(' ')).toContain('Os Kawauso vão…');
    expect(flags.has('tsubame:deslize')).toBe(true);
    expect(flags.has('tsubame:desconfia')).toBe(true);
    const after = walk('tsubame', flags, 0).join(' ');
    expect(after).not.toContain('Os Kawauso vão…');
    expect(after).toContain('E lê.');
  });
});

describe('a gente da vila', () => {
  it('Ume diz a maré de agora, e onde está a chave só enquanto ela não saiu do porão', () => {
    const low = walk('ume', flagsWith('@mare-baixa'), 0).join(' ');
    expect(low).toContain('Me chamam de Ume');
    expect(low).toContain('banco de areia está seco');
    expect(walk('ume', flagsWith('@mare-alta'), 0).join(' ')).toContain('Cheia.');
    expect(walk('ume', flagsWith(), 0).join(' ')).toContain('Mexendo.');
    // A pergunta do porão é a segunda opção; com a chave ela some, e a segunda vira a do templo
    expect(walk('ume', flagsWith(), 1).join(' ')).toContain('armazém dos monges');
    const keyed = walk('ume', flagsWith('@chave', '@templo'), 1).join(' ');
    expect(keyed).not.toContain('armazém dos monges');
    expect(keyed).toContain('você abriu o portão');
  });

  it('depois do Abade, cada um comenta uma vez, e depois volta ao de sempre', () => {
    const lines = { ume: 'Os sinos calaram.', shio: 'Os sinos pararam.', masu: 'viga de cedro' };
    for (const id of ['ume', 'shio', 'masu'] as const) {
      const flags = flagsWith();
      walk(id, flags, 3);
      expect(flags.has(`${id}:conheceu`), id).toBe(true);
      expect(walk(id, flags, 3).join(' '), id).not.toContain(lines[id]);
      flags.setFacts(['@abade']);
      expect(walk(id, flags, 3).join(' '), id).toContain(lines[id]);
      expect(walk(id, flags, 3).join(' '), id).not.toContain(lines[id]);
    }
  });

  it('Shio repara nos sapatos; Masu pede madeira uma vez só', () => {
    expect(walk('shio', flagsWith(), 1).join(' ')).not.toContain('Uns quatro segundos.');
    expect(walk('shio', flagsWith('@mizugumo'), 1).join(' ')).toContain('Uns quatro segundos.');
    const flags = flagsWith();
    expect(walk('masu', flags, 2).join(' ')).toContain('tábua boa boiando');
    expect(flags.has('masu:madeira')).toBe(true);
    // Com a marca, a opção de ajudar some: a terceira vira "Até logo"
    expect(walk('masu', flags, 2).join(' ')).not.toContain('tábua boa boiando');
  });
});

describe('diretor da conversa', () => {
  it('começa na primeira fala, ainda sem letra nenhuma', () => {
    const d = new DialogueDirector(talk([{ who: 'nagi', text: 'Oi.' }]), new DialogueFlags());
    expect(d.line?.who).toBe('nagi');
    expect(d.text).toBe('Oi.');
    expect(d.shown).toBe(0);
    expect(d.complete).toBe(false);
    expect(d.done).toBe(false);
  });

  it('as letras saem na velocidade pedida, e a pontuação segura um pouco', () => {
    const plain = new DialogueDirector(talk([{ who: 'nagi', text: 'abcdefghij abcdefghij' }]), new DialogueFlags());
    const commas = new DialogueDirector(talk([{ who: 'nagi', text: 'abcdefghi, abcdefghij' }]), new DialogueFlags());
    const a = typeAll(plain);
    const b = typeAll(commas);
    // 21 letras a 40 por segundo: pouco mais de meio segundo
    expect(a).toBeGreaterThan(25);
    expect(a).toBeLessThan(35);
    expect(b).toBeGreaterThan(a + 4);
  });

  it('devolve quantas letras novas saíram (a voz conta por elas); instantânea sai inteira', () => {
    const d = new DialogueDirector(talk([{ who: 'nagi', text: 'Mogu, vem.' }]), new DialogueFlags());
    expect(d.type(1 / 60, Infinity)).toBe(10);
    expect(d.complete).toBe(true);
    expect(d.said).toBe('Mogu, vem.');
    expect(d.type(0.5, 40)).toBe(0);
    expect(d.rest).toBeCloseTo(0.5);
  });

  it('continuar com a fala saindo mostra ela inteira; de novo, vem a próxima', () => {
    const d = new DialogueDirector(talk([{ who: 'nagi', text: 'Primeira.' }, { who: 'mogu', act: 'acena' }]), new DialogueFlags());
    d.type(1 / 60, 40);
    expect(d.advance()).toBe('reveal');
    expect(d.said).toBe('Primeira.');
    expect(d.advance()).toBe('line');
    expect(d.line?.who).toBe('mogu');
    // Fala só de ação: a caixa mostra a ação entre colchetes
    expect(d.text).toBe('[acena]');
    d.type(1, Infinity);
    expect(d.advance()).toBe('end');
    expect(d.done).toBe(true);
    expect(d.line).toBeNull();
    expect(d.advance()).toBe('end');
  });

  it('escolha: a pergunta fica inteira, as opções esperam, e a escolhida marca e salta', () => {
    const flags = new DialogueFlags();
    const d = new DialogueDirector(
      talk([
        { who: 'nagi', text: 'E agora?' },
        { choose: [{ text: 'Ir', goto: 'ir', set: 'foi' }, { text: 'Ficar' }] },
        { who: 'nagi', text: 'Fico.' },
        { end: true },
        { label: 'ir' },
        { who: 'nagi', text: 'Vou.' },
      ]),
      flags,
    );
    d.type(1, Infinity);
    expect(d.advance()).toBe('choice');
    expect(d.choices?.map((c) => c.text)).toEqual(['Ir', 'Ficar']);
    expect(d.line?.text).toBe('E agora?');
    expect(d.complete).toBe(true);
    // Continuar não escolhe sozinho
    expect(d.advance()).toBe('none');
    d.move(1);
    expect(d.selected).toBe(1);
    d.move(1);
    expect(d.selected).toBe(0); // dá a volta
    d.move(-1);
    expect(d.selected).toBe(1);
    d.move(1);
    expect(d.choose()).toBe('line');
    expect(d.text).toBe('Vou.');
    expect(flags.has('foi')).toBe(true);
    expect(d.choices).toBeNull();
  });

  it('sem `goto`, a opção segue depois da escolha', () => {
    const d = new DialogueDirector(talk([{ choose: [{ text: 'A' }, { text: 'B' }] }, { who: 'nagi', text: 'Depois.' }]), new DialogueFlags());
    expect(d.choices).toHaveLength(2);
    expect(d.choose(1)).toBe('line');
    expect(d.text).toBe('Depois.');
    expect(d.choose(0)).toBe('none');
  });

  it('as marcas decidem o caminho e as opções que aparecem', () => {
    const steps: Step[] = [
      { if: 'visto', goto: 'de-novo' },
      { set: 'visto' },
      { who: 'nagi', text: 'Primeira vez.' },
      { choose: [{ text: 'Sempre' }, { text: 'Só sem marca', if: '!visto' }, { text: 'Só com marca', if: 'visto' }] },
      { end: true },
      { label: 'de-novo' },
      { who: 'nagi', text: 'De novo.' },
    ];
    const flags = new DialogueFlags();
    const first = new DialogueDirector(talk(steps), flags);
    expect(first.text).toBe('Primeira vez.');
    first.advance();
    first.advance();
    expect(first.choices?.map((c) => c.text)).toEqual(['Sempre', 'Só com marca']);
    const second = new DialogueDirector(talk(steps), flags);
    expect(second.text).toBe('De novo.');
  });

  it('escolha sem opção que valha é pulada', () => {
    const d = new DialogueDirector(talk([{ choose: [{ text: 'Nunca', if: 'x' }] }, { who: 'nagi', text: 'Seguiu.' }]), new DialogueFlags());
    expect(d.choices).toBeNull();
    expect(d.text).toBe('Seguiu.');
  });

  it('roteiro vazio já nasce terminado; rótulo errado e laço sem fala avisam', () => {
    expect(new DialogueDirector(talk([]), new DialogueFlags()).done).toBe(true);
    expect(() => new DialogueDirector(talk([{ goto: 'nada' }]), new DialogueFlags())).toThrow(/rótulo/);
    expect(() => new DialogueDirector(talk([{ label: 'a' }, { goto: 'a' }]), new DialogueFlags())).toThrow(/laço/);
  });

  it('o avanço automático espera mais nas falas longas', () => {
    const short: LineStep = { who: 'nagi', text: 'Oi.' };
    const long: LineStep = { who: 'nagi', text: 'Uma fala bem mais comprida, que pede mais tempo para ser lida.' };
    expect(autoWait(long)).toBeGreaterThan(autoWait(short) + 1);
  });
});

describe('marcas das conversas', () => {
  it('guardam, testam com e sem `!`, e voltam do save', () => {
    const flags = new DialogueFlags();
    flags.add('a');
    expect(flags.test('a')).toBe(true);
    expect(flags.test('!a')).toBe(false);
    expect(flags.test('!b')).toBe(true);
    const copy = new DialogueFlags();
    copy.load(flags.serialize());
    expect(copy.has('a')).toBe(true);
    copy.clear();
    expect(copy.serialize()).toEqual([]);
  });

  it('o mundo (`@`) responde às condições, mas não se marca nem vai no save', () => {
    const flags = new DialogueFlags();
    flags.add('@abade');
    expect(flags.test('@abade')).toBe(false);
    flags.setFacts(['@abade']);
    flags.add('a');
    expect(flags.test('@abade')).toBe(true);
    expect(flags.test('!@abade')).toBe(false);
    expect(flags.serialize()).toEqual(['a']);
    flags.setFacts([]);
    expect(flags.test('!@abade')).toBe(true);
    expect(sanitizeFlags(['@abade', 'a'])).toEqual(['a']);
  });

  it('o save só aceita uma lista de textos curtos', () => {
    expect(sanitizeFlags(['a', 'a', 'b', 3, '', 'x'.repeat(65)])).toEqual(['a', 'b']);
    expect(sanitizeFlags('a')).toBeNull();
    expect(sanitizeFlags([])).toBeNull();
    const base = { map: 'minasoko', x: 0, y: 0, z: 0, facing: 0, dish: 1, savedAt: 0 };
    expect(sanitizeSave({ ...base, talk: ['tsubame:desconfia'] }, (id) => id in MAPS)?.talk).toEqual(['tsubame:desconfia']);
    expect(sanitizeSave({ ...base, talk: 7 }, (id) => id in MAPS)?.talk).toBeUndefined();
  });
});

describe('a conversa na máquina de estados e nas configurações', () => {
  it('entra só do jogo, pausa e volta para ela, e termina no jogo', () => {
    const game = new GameState('playing');
    expect(game.set('dialogue')).toBe(true);
    expect(game.playing).toBe(false);
    expect(game.set('travel')).toBe(false);
    expect(game.set('paused')).toBe(true);
    expect(game.set('dialogue')).toBe(true);
    expect(game.set('playing')).toBe(true);
    expect(new GameState('title').set('dialogue')).toBe(false);
  });

  it('velocidade do texto e avanço automático: padrão, válidos e lixo', () => {
    const d = createDefaults();
    expect(d.audio.textSpeed).toBe('normal');
    expect(d.audio.autoAdvance).toBe(false);
    expect(sanitize({ audio: { textSpeed: 'fast', autoAdvance: true } }, d).audio).toMatchObject({ textSpeed: 'fast', autoAdvance: true });
    expect(sanitize({ audio: { textSpeed: 'turbo', autoAdvance: 'sim' } }, d).audio).toMatchObject({ textSpeed: 'normal', autoAdvance: false });
  });
});
