import { describe, expect, it } from 'vitest';
import { BondDirector, bondConfig, type BondCue, type BondId, type BondSnapshot, type NagiEvent } from '../src/companion/bond-director';
import { ARRIVAL_LINES, BOND_LINES, lineSeconds } from '../src/companion/bond-lines';
import { GESTURE_TIME, restGesture, sampleGesture } from '../src/companion/mogu-gestures';
import { MAPS } from '../src/world/maps';

const STEP = 1 / 60;

/** Um jogo de mentira: a Nagi e o Mogu parados lado a lado, e o teste mexe no que quiser. */
function scene() {
  const s = {
    nagi: { feet: { x: 0, y: 0, z: 0 }, speed: 0, state: 'move', grounded: true, waterDepth: 0 },
    mogu: { feet: { x: 1.5, y: 0, z: 0 }, dish: 1, swimming: false as boolean, goal: 'follow', catchUps: 0 },
    threat: null as { x: number; y: number; z: number } | null,
    rescued: false as boolean,
    carried: false as boolean,
    interact: false as boolean,
    events: [] as NagiEvent[],
    wary: false as boolean,
    teeter: false as boolean,
  } satisfies BondSnapshot;
  const director = new BondDirector();
  const cues: BondCue[] = [];
  /** Roda `seconds` e devolve as deixas desse trecho. */
  const run = (seconds: number): BondCue[] => {
    const from = cues.length;
    for (let i = 0; i < Math.round(seconds / STEP); i++) {
      cues.push(...director.update(STEP, s));
      s.rescued = false;
      s.interact = false;
    }
    return cues.slice(from);
  };
  /** Andando, nada de "à toa": deixa o silêncio inicial passar sem interação nenhuma. */
  const settle = (): void => {
    s.nagi.speed = 3;
    run(3);
  };
  return { s, director, cues, run, settle };
}

const ids = (cues: BondCue[]): BondId[] => [...new Set(cues.map((c) => c.id))];
const moguOf = (cues: BondCue[]) => cues.find((c): c is Extract<BondCue, { kind: 'mogu' }> => c.kind === 'mogu');
const lineOf = (cues: BondCue[]) => cues.find((c): c is Extract<BondCue, { kind: 'line' }> => c.kind === 'line');

describe('vínculo entre a Nagi e o Mogu', () => {
  it('carregar o mapa não é um acontecimento', () => {
    const { s, run } = scene();
    s.mogu.dish = 0.1;
    s.nagi.speed = 3;
    expect(run(5)).toEqual([]);
  });

  it('parados lado a lado, ele faz um gesto de curiosidade; nunca o mesmo duas vezes seguidas', () => {
    const { run } = scene();
    const acts = run(120).filter((c) => c.kind === 'mogu').map((c) => (c.kind === 'mogu' ? c.act : null));
    expect(acts.length).toBeGreaterThan(4);
    for (const act of acts) expect(['tilt', 'fixDish', 'peek', 'taste', 'snap', 'yawn', 'sit']).toContain(act);
    for (let i = 1; i < acts.length; i++) expect(acts[i]).not.toBe(acts[i - 1]);
    // Esperando muito tempo juntos, ele senta
    expect(acts).toContain('sit');
    expect(new Set(acts).size).toBeGreaterThan(4);
  });

  it('prato secando: ele cobre a cabeça e ela fala em achar água; depois de cheio, ele pula', () => {
    const { s, run, settle } = scene();
    settle();
    s.mogu.dish = 0.15;
    const dry = run(3);
    expect(ids(dry)).toEqual(['dishDry']);
    expect(moguOf(dry)).toMatchObject({ act: 'coverHead', sound: 'dry' });
    expect(BOND_LINES.dishDry).toContain(lineOf(dry)!.text);
    // Ele responde antes dela falar
    expect(dry[0].kind).toBe('mogu');

    s.mogu.dish = 1;
    const full = run(10);
    expect(ids(full)).toEqual(['dishFull']);
    expect(moguOf(full)).toMatchObject({ act: 'hop', sound: 'happy' });
  });

  it('inimigo por perto: ele aponta para lá; só avisa de novo depois de o perigo passar', () => {
    const { s, run, settle } = scene();
    settle();
    s.threat = { x: 10, y: 0, z: 0 };
    const seen = run(3);
    expect(ids(seen)).toEqual(['danger']);
    expect(moguOf(seen)).toMatchObject({ act: 'point', sound: 'danger', target: { x: 10, z: 0 } });
    expect(BOND_LINES.danger).toContain(lineOf(seen)!.text);
    expect(run(60)).toEqual([]);
    s.threat = { x: 40, y: 0, z: 0 };
    run(1);
    s.threat = { x: 9, y: 0, z: 0 };
    expect(ids(run(3))).toEqual(['danger']);
  });

  it('o perigo passa na frente do prato quando os dois acontecem juntos', () => {
    const { s, run, settle } = scene();
    settle();
    s.mogu.dish = 0.1;
    s.threat = { x: 8, y: 0, z: 0 };
    const order = ids(run(20));
    expect(order).toEqual(['danger', 'dishDry']);
  });

  it('uma interação por vez, com silêncio entre elas', () => {
    const { s, run, settle } = scene();
    settle();
    s.mogu.dish = 0.1;
    s.threat = { x: 8, y: 0, z: 0 };
    s.mogu.catchUps = 1;
    const cues: [number, BondCue][] = [];
    for (let i = 0; i < 20 / STEP; i++) for (const cue of run(STEP)) cues.push([i * STEP, cue]);
    const starts = new Map<BondId, number>();
    const ends = new Map<BondId, number>();
    for (const [t, cue] of cues) {
      if (!starts.has(cue.id)) starts.set(cue.id, t);
      ends.set(cue.id, t);
    }
    const order = [...starts.keys()];
    expect(order.length).toBeGreaterThan(1);
    for (let i = 1; i < order.length; i++) expect(starts.get(order[i])! - ends.get(order[i - 1])!).toBeGreaterThanOrEqual(bondConfig.quiet - 0.05);
  });

  it('a água funda a devolve à margem: ele puxa a manga, aflito', () => {
    const { s, run, settle } = scene();
    settle();
    s.rescued = true;
    const cues = run(4);
    expect(moguOf(cues)).toMatchObject({ act: 'tug', sound: 'worry' });
    expect(BOND_LINES.rescued).toContain(lineOf(cues)!.text);
  });

  it('ela com água pela cintura: ele acha graça, uma vez só', () => {
    const { s, run, settle } = scene();
    settle();
    s.nagi.waterDepth = 0.7;
    s.mogu.swimming = true;
    const cues = run(20);
    expect(ids(cues)).toEqual(['wade']);
    expect(cues.filter((c) => c.kind === 'line')).toHaveLength(1);
  });

  it('ele ficou para trás e reapareceu: pede desculpa com a cabeça, sem derramar o prato', () => {
    const { s, run, settle } = scene();
    settle();
    s.mogu.catchUps = 1;
    const cues = run(3);
    expect(moguOf(cues)).toMatchObject({ act: 'nod', sound: 'ack' });
    expect(BOND_LINES.reunion).toContain(lineOf(cues)!.text);
  });

  it('golpe perto dele: encolhe na hora, sem fala e sem gastar o silêncio', () => {
    const { s, run, settle } = scene();
    settle();
    s.nagi.state = 'attack';
    const cues = run(0.1);
    expect(cues).toHaveLength(1);
    expect(cues[0]).toMatchObject({ id: 'flinch', kind: 'mogu', act: 'flinch' });
    // Longe dele o golpe não assusta
    const far = scene();
    far.settle();
    far.s.mogu.feet.x = 8;
    far.s.nagi.state = 'attack';
    expect(far.run(1)).toEqual([]);
  });

  it('chegando a uma província, ele olha em volta e ela comenta o lugar', () => {
    for (const map of Object.values(MAPS)) {
      const { director, run, settle } = scene();
      settle();
      director.arrive(map.element);
      const cues = run(6);
      expect(moguOf(cues), map.id).toMatchObject({ act: 'lookAround' });
      expect(ARRIVAL_LINES[map.element], map.id).toContain(lineOf(cues)!.text);
    }
  });

  it('interagir perto e parada: ela se curva primeiro, ele se curva de volta', () => {
    const { s, run, settle } = scene();
    settle();
    s.nagi.speed = 0;
    s.interact = true;
    const cues = run(2);
    expect(cues[0]).toMatchObject({ id: 'bow', kind: 'nagi', act: 'bow' });
    expect(moguOf(cues)).toMatchObject({ act: 'bow' });
    // Andando não há reverência, e de perto não há por que chamar
    const walking = scene();
    walking.settle();
    walking.s.interact = true;
    expect(walking.run(2)).toEqual([]);
  });

  it('interagir longe: ela chama, ele responde e vem', () => {
    const { s, run, settle } = scene();
    settle();
    s.mogu.feet.x = 20;
    s.interact = true;
    const cues = run(2);
    expect(cues[0]).toMatchObject({ id: 'call', kind: 'nagi', act: 'call' });
    expect(BOND_LINES.call).toContain(lineOf(cues)!.text);
    expect(moguOf(cues)).toMatchObject({ sound: 'ack', come: true });
  });

  it('com ele longe, nada acontece além do chamado', () => {
    const { s, run, settle } = scene();
    settle();
    s.mogu.feet.x = 30;
    s.mogu.dish = 0.1;
    s.threat = { x: 5, y: 0, z: 0 };
    s.rescued = true;
    expect(run(15)).toEqual([]);
  });

  it('só a Nagi fala: nenhuma fala é do Mogu, e todas cabem numa linha', () => {
    const all = [...Object.values(BOND_LINES).flat(), ...Object.values(ARRIVAL_LINES).flat()];
    expect(all.length).toBeGreaterThan(25);
    for (const text of all) {
      expect(text.length, text).toBeLessThanOrEqual(48);
      expect(text).not.toMatch(/^Mogu:|—|\bNagi\b/);
      expect(lineSeconds(text)).toBeGreaterThanOrEqual(2.2);
      expect(lineSeconds(text)).toBeLessThanOrEqual(6);
    }
    // Cada situação tem variações, e todo mapa tem fala de chegada
    for (const pool of Object.values(BOND_LINES)) expect(pool.length).toBeGreaterThanOrEqual(3);
    for (const map of Object.values(MAPS)) expect(ARRIVAL_LINES[map.element]?.length).toBeGreaterThanOrEqual(2);
  });

  it('as falas de uma mesma situação não se repetem em seguida', () => {
    const { s, run, settle } = scene();
    settle();
    const said: string[] = [];
    for (let i = 0; i < 8; i++) {
      s.mogu.feet.x = 20;
      s.interact = true;
      said.push(lineOf(run(4))!.text);
    }
    for (let i = 1; i < said.length; i++) expect(said[i]).not.toBe(said[i - 1]);
  });
});

describe('o Mogu reage ao que a Nagi faz', () => {
  /** Um acontecimento dela num passo só (o main junta os do passo e esvazia depois). */
  const happen = (sc: ReturnType<typeof scene>, ...events: NagiEvent[]): BondCue[] => {
    sc.s.events = events;
    const first = sc.run(STEP);
    sc.s.events = [];
    return first;
  };

  it('ela leva um golpe: ele vem aflito e puxa a manga; ela diz que está bem', () => {
    const sc = scene();
    sc.settle();
    sc.s.nagi.speed = 0;
    const cues = [...happen(sc, 'hurt'), ...sc.run(4)];
    const first = moguOf(cues)!;
    expect(first.id).toBe('hurt');
    expect(first.sound).toBe('worry');
    expect(first.come).toBe(true);
    expect(cues.some((c) => c.kind === 'mogu' && c.act === 'tug')).toBe(true);
    expect(BOND_LINES.hurt).toContain(lineOf(cues)!.text);
  });

  it('ela se levanta depois de cair: ele pula contente', () => {
    const sc = scene();
    sc.settle();
    const cues = [...happen(sc, 'rise'), ...sc.run(3)];
    expect(cues.some((c) => c.kind === 'mogu' && c.act === 'hop' && c.sound === 'happy')).toBe(true);
  });

  it('ele imita os gestos à toa dela, meio segundo depois; sem fôlego ela, ele abana', () => {
    for (const [gesture, act] of [
      ['lookSky', 'lookUp'],
      ['stretch', 'stretch'],
      ['shakeOff', 'shake'],
      ['tapSandal', 'tapFoot'],
      ['fixScarf', 'peek'],
      ['handsOnKnees', 'fan'],
    ] as const) {
      const sc = scene();
      sc.settle();
      sc.s.nagi.speed = 0;
      const now = happen(sc, { gesture });
      expect(now.filter((c) => c.kind === 'mogu' && c.act), gesture).toHaveLength(0);
      const later = sc.run(2);
      expect(later.some((c) => c.kind === 'mogu' && c.act === act), gesture).toBe(true);
    }
    // Longe dela, não imita
    const sc = scene();
    sc.settle();
    sc.s.mogu.feet = { x: 9, y: 0, z: 0 };
    happen(sc, { gesture: 'stretch' });
    expect(sc.run(2).some((c) => c.kind === 'mogu' && c.act === 'stretch')).toBe(false);
  });

  it('a imitação não se perde no silêncio depois de outra cena', () => {
    const sc = scene();
    sc.settle();
    sc.s.nagi.speed = 0;
    // Uma cena acabou de acontecer (o chamado): agora vem o silêncio
    sc.s.mogu.feet = { x: 8, y: 0, z: 0 };
    sc.s.interact = true;
    sc.run(2);
    sc.s.mogu.feet = { x: 1.5, y: 0, z: 0 };
    happen(sc, { gesture: 'lookSky' });
    expect(sc.run(2).some((c) => c.kind === 'mogu' && c.act === 'lookUp')).toBe(true);
  });

  it('o giro ou o mergulho dela perto: ele encolhe e pula para trás, de mais longe que um golpe comum', () => {
    const sc = scene();
    sc.settle();
    sc.s.mogu.feet = { x: 3.5, y: 0, z: 0 };
    const cues = happen(sc, 'bigStrike');
    const flinch = moguOf(cues)!;
    expect(flinch.act).toBe('flinch');
    expect(flinch.dodge).toBe(true);
  });

  it('ela hesita na água funda: ele oferece as costas, se tem água no prato', () => {
    const sc = scene();
    sc.settle();
    sc.s.nagi.speed = 0;
    sc.s.wary = true;
    const cues = sc.run(bondConfig.offerAfter + 1.5);
    const offer = cues.find((c) => c.kind === 'mogu' && c.offer);
    expect(offer?.id).toBe('offer');
    expect(BOND_LINES.offer).toContain(lineOf(sc.run(2).concat(cues))!.text);
    // De prato seco, não
    const dry = scene();
    dry.settle();
    dry.s.mogu.dish = 0.1;
    dry.s.wary = true;
    expect(dry.run(4).some((c) => c.kind === 'mogu' && c.offer)).toBe(false);
  });

  it('na beira de uma queda: ele puxa a manga, uma vez até ela sair da beira', () => {
    const sc = scene();
    sc.settle();
    sc.s.teeter = true;
    const cues = sc.run(3);
    expect(cues.filter((c) => c.kind === 'mogu' && c.act === 'tug')).toHaveLength(1);
    expect(sc.run(10).filter((c) => c.id === 'teeter')).toHaveLength(0);
  });

  it('dica: ele aponta o item com a voz de achei; a lanterna, com a curiosa', () => {
    const sc = scene();
    sc.settle();
    sc.director.hint('item', { x: 0, y: 0.7, z: -5 });
    const cues = sc.run(2);
    expect(moguOf(cues)).toMatchObject({ id: 'hint', act: 'point', sound: 'found', target: { x: 0, z: -5 } });
    sc.run(8);
    sc.director.hint('lantern', { x: 4, y: 1.3, z: 0 });
    expect(moguOf(sc.run(2))).toMatchObject({ act: 'point', sound: 'curious' });
  });

  it('prato secando: depois de cobrir a cabeça, ele mostra a água (se souber de uma)', () => {
    const sc = scene();
    sc.settle();
    sc.s.mogu.dish = 0.15;
    const cues = sc.run(4);
    expect(cues.some((c) => c.kind === 'mogu' && c.pointWater)).toBe(true);
  });

  it('comendo perto dele: ele olha, curioso', () => {
    const sc = scene();
    sc.settle();
    const cues = [...happen(sc, 'eat'), ...sc.run(2)];
    expect(cues.some((c) => c.kind === 'mogu' && c.act === 'tilt' && c.sound === 'curious')).toBe(true);
  });
});

describe('gestos do Mogu', () => {
  it('todo gesto começa e termina na pose de descanso, e faz alguma coisa no meio', () => {
    const rest = restGesture();
    const frame = restGesture();
    for (const [act, total] of Object.entries(GESTURE_TIME) as [keyof typeof GESTURE_TIME, number][]) {
      // (pelo texto: -0 e 0 são a mesma pose)
      expect(JSON.stringify(sampleGesture(act, 0, frame)), act).toBe(JSON.stringify(rest));
      expect(JSON.stringify(sampleGesture(act, total, frame)), act).toBe(JSON.stringify(rest));
      let busy = false;
      for (let t = 0; t < total; t += 1 / 60) if (JSON.stringify(sampleGesture(act, t, frame)) !== JSON.stringify(rest)) busy = true;
      expect(busy, act).toBe(true);
    }
  });
});
