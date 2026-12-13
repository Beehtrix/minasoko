import { Perlin } from './noise';

/**
 * Música composta na hora com Web Audio: nenhum arquivo de áudio.
 * Um bordão grave, frases esparsas de corda dedilhada (koto) e notas longas de flauta
 * (shakuhachi), numa escala pentatônica japonesa. A melodia segue um Perlin noise, então
 * caminha com naturalidade e nunca repete igual. Cada música é uma "partitura" (`Score`)
 * com a escala, o andamento e os volumes; o motor é o mesmo.
 *
 * Por cima, a camada de luta (`setCombat`): tambores taiko e um bordão tenso que entram quando um
 * inimigo está em alerta e saem sozinhos devagar. A luta com o Abade troca a partitura inteira, uma
 * por fase (`setBoss`), e a derrota dele fecha com uma coda curta (`coda`).
 */
export interface Score {
  /** Semente do Perlin: muda a melodia. */
  seed: number;
  /** Semitons da escala dentro da oitava, a partir do ré. */
  semitones: readonly number[];
  /** Volume geral desta música, antes do canal de música. */
  level: number;
  fadeIn: number;
  fadeOut: number;
  /** Notas graves contínuas: frequência (Hz) e volume. */
  drones: readonly (readonly [number, number])[];
  koto: {
    /** Nota em torno da qual a melodia passeia (índice na escala de três oitavas) e até onde vai. */
    center: number;
    range: number;
    volume: number;
    /** Quanto a nota demora a morrer (s). */
    decay: number;
    /** Espaço entre notas dentro de uma frase: mínimo e variação (s). */
    noteGap: readonly [number, number];
    /** Silêncio entre frases: mínimo e variação (s). */
    phraseGap: readonly [number, number];
    /** -1 a 1: quanto maior, mais longas as frases e mais raros os silêncios. */
    phraseLength: number;
  };
  flute: {
    /** Notas que a flauta sustenta (índices na escala). */
    notes: readonly number[];
    volume: number;
    /** Quando entra a primeira nota (s). */
    first: number;
    /** Espera entre notas e duração de cada uma: mínimo e variação (s). */
    gap: readonly [number, number];
    duration: readonly [number, number];
  };
  echo: { time: number; feedback: number; wet: number };
  /**
   * Os tambores da camada de luta desta música. Sem isto valem os `COMBAT_DRUMS`. `always`: tocam
   * sempre (as partituras do Abade), não só com um inimigo em alerta.
   */
  drums?: DrumSpec;
}

/** Os tambores (taiko) e o bordão tenso da camada de luta. */
export interface DrumSpec {
  /** Batidas por minuto; o desenho anda em colcheias (oito por compasso). */
  bpm: number;
  /** Volume do golpe forte (o primeiro do compasso). */
  volume: number;
  /** 0 a 1: quantas colcheias, além das fixas, ganham golpe (o desenho segue um Perlin). */
  density: number;
  /** Volume do bordão tenso (ré grave pulsando no andamento); 0 = sem. */
  tension: number;
  /** O bordão ganha a segunda menor (mi bemol) por cima: mais aflito. */
  cluster?: boolean;
  always?: boolean;
}

const D3 = 146.83;
const D2 = D3 / 2;
const LOOKAHEAD = 1.2; // quanto à frente as notas são agendadas (s)
/** A camada de luta entra em ~2 s e sai em ~6 s (constantes de tempo do `setTargetAtTime`). */
const COMBAT_IN = 0.7;
const COMBAT_OUT = 2;
/** Quanto dura a coda (s) até a música do mapa voltar. */
export const CODA_LENGTH = 10;

/** Menu: escala "in" (ré, mi bemol, sol, lá, si bemol), escura e contemplativa. */
export const MENU_SCORE: Score = {
  seed: 808,
  semitones: [0, 1, 5, 7, 8],
  level: 0.9,
  fadeIn: 2.5,
  fadeOut: 0.9,
  drones: [
    [73.42, 0.07],
    [110, 0.04],
    [D3 * 1.003, 0.022],
  ],
  koto: { center: 7, range: 15, volume: 0.11, decay: 2.2, noteGap: [0.5, 0.55], phraseGap: [2.8, 4], phraseLength: 0.12 },
  flute: { notes: [5, 7, 8, 10], volume: 0.085, first: 7, gap: [15, 8], duration: [3.4, 1.5] },
  echo: { time: 0.43, feedback: 0.34, wet: 0.38 },
};

/**
 * Jogo: escala "yō" (ré, mi, sol, lá, si), a das canções do campo: clara e serena.
 * Mais baixa e mais espaçada que a do menu, com a flauta à frente e o bordão quase sumido,
 * para ficar ao fundo sem brigar com os passos e o vento.
 */
export const GAME_SCORE: Score = {
  seed: 1603,
  semitones: [0, 2, 5, 7, 9],
  level: 0.62,
  fadeIn: 5,
  fadeOut: 1.3,
  drones: [
    [73.42, 0.03],
    [110, 0.018],
  ],
  koto: { center: 6, range: 11, volume: 0.075, decay: 3, noteGap: [0.75, 0.8], phraseGap: [4.5, 6], phraseLength: -0.02 },
  flute: { notes: [5, 7, 8, 10, 12], volume: 0.075, first: 3.5, gap: [10, 7], duration: [4.6, 2.2] },
  echo: { time: 0.52, feedback: 0.4, wet: 0.46 },
};

/**
 * Abertura: a escala "in" do menu, mais devagar ainda e quase só flauta, para a voz do narrador
 * (o texto) ficar à frente.
 */
export const STORY_SCORE: Score = {
  seed: 2707,
  semitones: [0, 1, 5, 7, 8],
  level: 0.8,
  fadeIn: 3,
  fadeOut: 1.6,
  drones: [
    [73.42, 0.06],
    [110, 0.025],
  ],
  koto: { center: 5, range: 9, volume: 0.07, decay: 3.4, noteGap: [1.1, 0.9], phraseGap: [6, 6], phraseLength: -0.1 },
  flute: { notes: [3, 5, 7, 8, 10], volume: 0.095, first: 1.5, gap: [7, 5], duration: [5, 2.5] },
  echo: { time: 0.56, feedback: 0.42, wet: 0.5 },
};

/**
 * A camada de luta de qualquer partitura sem tambores próprios: andamento de marcha, poucos golpes
 * e um bordão tenso baixinho. Fica por baixo da melodia, sem tomar a frente dos golpes e passos.
 */
export const COMBAT_DRUMS: DrumSpec = { bpm: 92, volume: 0.15, density: 0.32, tension: 0.022 };

/**
 * O Abade, uma partitura por fase (enemies/boss-director.ts). Escala "in", a mais escura, com o
 * bordão grave do sino rachado e os tambores sempre tocando:
 *   1  ele se levanta: devagar e pesado, koto esparso, o tambor como passos
 *   2  a água sobe (o véu, os funayūrei): mais eco, flauta tremendo, tambor mais cheio
 *   3  ele quebra o selo: mais rápido, o koto quase sem parar e o bordão com a segunda menor
 * Medidas (OfflineAudioContext): de ~-27,5 dB RMS na fase 1 a ~-25 na 3, contra ~-31 da música do
 * campo e ~-29 dela com a camada de luta; o menu fica em ~-24,5.
 */
export const BOSS_SCORES: readonly [Score, Score, Score] = [
  {
    seed: 4111,
    semitones: [0, 1, 5, 7, 8],
    level: 0.6,
    fadeIn: 1.6,
    fadeOut: 1.4,
    drones: [
      [D2, 0.06],
      [D2 * 1.5 * 1.004, 0.026],
    ],
    koto: { center: 5, range: 8, volume: 0.085, decay: 2.4, noteGap: [0.55, 0.5], phraseGap: [2.6, 2.4], phraseLength: 0.05 },
    flute: { notes: [5, 7, 8], volume: 0.06, first: 6, gap: [12, 6], duration: [3.2, 1.4] },
    echo: { time: 0.48, feedback: 0.36, wet: 0.4 },
    drums: { bpm: 72, volume: 0.17, density: 0.18, tension: 0.026, always: true },
  },
  {
    seed: 4127,
    semitones: [0, 1, 5, 7, 8],
    level: 0.62,
    fadeIn: 1.2,
    fadeOut: 1.2,
    drones: [
      [D2, 0.065],
      [D2 * 1.5 * 1.004, 0.03],
      [D3 * 1.006, 0.016],
    ],
    koto: { center: 7, range: 9, volume: 0.09, decay: 2.6, noteGap: [0.4, 0.4], phraseGap: [1.8, 2], phraseLength: 0.2 },
    flute: { notes: [7, 8, 10], volume: 0.065, first: 3, gap: [8, 5], duration: [3.6, 1.6] },
    echo: { time: 0.6, feedback: 0.46, wet: 0.52 },
    drums: { bpm: 86, volume: 0.18, density: 0.34, tension: 0.03, always: true },
  },
  {
    seed: 4139,
    semitones: [0, 1, 5, 7, 8],
    level: 0.64,
    fadeIn: 0.9,
    fadeOut: 1.2,
    drones: [
      [D2, 0.07],
      [D2 * 1.5 * 1.004, 0.032],
    ],
    koto: { center: 8, range: 10, volume: 0.095, decay: 2, noteGap: [0.27, 0.3], phraseGap: [1.1, 1.3], phraseLength: 0.38 },
    flute: { notes: [8, 10, 11, 12], volume: 0.06, first: 2, gap: [7, 4], duration: [2.8, 1.2] },
    echo: { time: 0.42, feedback: 0.38, wet: 0.42 },
    drums: { bpm: 104, volume: 0.19, density: 0.5, tension: 0.034, cluster: true, always: true },
  },
];

/** A fase da luta com o Abade, como o diretor conta (enemies/boss-director.ts). */
export type BossStageName = 'idle' | 'intro' | 'fight' | 'defeat' | 'done';

/**
 * Qual música a luta pede: a partitura da fase (1 a 3) enquanto ele está de pé (a entrada já é a
 * primeira), a coda na derrota, e nada (a música do mapa) antes e depois.
 */
export function bossMusicFor(stage: BossStageName, phase: 1 | 2 | 3): 1 | 2 | 3 | 'coda' | null {
  if (stage === 'intro') return 1;
  if (stage === 'fight') return phase;
  if (stage === 'defeat') return 'coda';
  return null;
}

/** A partitura que toca: a do Abade na fase pedida, ou a do mapa. */
export function scoreFor(base: Score, boss: 1 | 2 | 3 | null): Score {
  return boss ? BOSS_SCORES[boss - 1] : base;
}

/** Os tambores que a partitura usa na camada de luta. */
export function drumsOf(score: Score): DrumSpec {
  return score.drums ?? COMBAT_DRUMS;
}

/** Quanto a camada de luta deve soar (0 ou 1): com alguém em alerta, ou sempre nas do Abade. */
export function combatLevel(score: Score, combat: boolean): number {
  return combat || drumsOf(score).always ? 1 : 0;
}

/**
 * O desenho do tambor numa colcheia (`step` conta desde o começo): 'don' (golpe grave cheio), 'tsu'
 * (golpe grave leve), 'ka' (a borda, seco) ou nada. O primeiro tempo do compasso é sempre o forte,
 * o terceiro quase sempre; o resto sai do Perlin conforme a `density`. A cada quatro compassos, um
 * repique fecha a frase.
 */
export function drumHit(noise: Perlin, step: number, density: number): 'don' | 'tsu' | 'ka' | null {
  const pos = step % 8;
  const bar = Math.floor(step / 8);
  if (pos === 0) return 'don';
  if (pos === 4) return density > 0.15 ? 'don' : 'tsu';
  if (bar % 4 === 3 && pos >= 6) return 'tsu';
  const r = noise.noise1(bar * 0.37 + pos * 1.91 + 101) * 0.5 + 0.5;
  if (r > 1 - density) return 'tsu';
  if (pos % 2 === 1 && r < density * 0.35) return 'ka';
  return null;
}

export class GenerativeMusic {
  private noise: Perlin;
  private scale: number[];
  private score: Score;
  private readonly base: Score;
  private bus: GainNode | null = null;
  private mix: GainNode | null = null;
  /** A camada de luta: tambores e bordão tenso, com volume próprio. */
  private layer: GainNode | null = null;
  private drones: OscillatorNode[] = [];
  private breath: AudioBuffer | null = null;
  private step = 0;
  private nextNote = 0;
  private nextFlute = 0;
  private drumStep = 0;
  private nextDrum = 0;
  /** Alguém em alerta agora (o pedido do jogo) e até quando os tambores ainda soam saindo. */
  private combat = false;
  private drumsUntil = 0;
  /** O jogo quer a música tocando (start sem stop depois): a coda devolve a música só assim. */
  private wanted = false;
  /** Quando a música do mapa volta depois da coda (tempo do contexto; 0 = nada marcado). */
  private resumeAt = 0;
  private boss: 1 | 2 | 3 | null = null;
  /** O último estado da luta visto em `followBoss`, para só agir na mudança. */
  private bossKey = '';

  /** `output`: o canal de música, que já obedece aos volumes do jogador. */
  constructor(
    private readonly ctx: BaseAudioContext,
    private readonly output: AudioNode,
    score: Score,
  ) {
    this.base = score;
    this.score = score;
    this.noise = new Perlin(score.seed);
    this.scale = scaleOf(score);
  }

  get playing(): boolean {
    return this.bus !== null;
  }

  /** Começa a tocar, entrando aos poucos. Chamar de novo enquanto toca não faz nada. */
  start(): void {
    this.wanted = true;
    if (this.bus) return;
    // A coda ainda soando: a música volta quando ela acabar
    if (this.resumeAt > 0) return;
    const { ctx, score } = this;
    const t = ctx.currentTime;
    const { bus, mix } = this.makeBus(t, score.level, score.fadeIn, score.echo);

    // Bordão, com uma respiração lenta em cada nota
    this.drones = [];
    score.drones.forEach(([freq, volume], i) => {
      const osc = ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.value = freq;
      const gain = ctx.createGain();
      gain.gain.value = volume;
      const swell = ctx.createOscillator();
      swell.frequency.value = 0.05 + i * 0.023;
      const depth = ctx.createGain();
      depth.gain.value = volume * 0.45;
      swell.connect(depth).connect(gain.gain);
      osc.connect(gain).connect(bus);
      osc.start(t);
      swell.start(t);
      this.drones.push(osc, swell);
    });

    // A camada de luta: começa calada (ou já cheia, se alguém está em alerta ou é o Abade)
    const layer = ctx.createGain();
    const level = combatLevel(score, this.combat);
    layer.gain.setValueAtTime(level > 0 ? 1 : 0.0001, t);
    layer.connect(bus);
    this.tensionDrone(t, layer);
    this.layer = layer;
    this.drumsUntil = level > 0 ? Infinity : 0;

    this.bus = bus;
    this.mix = mix;
    this.nextNote = t + 1.2;
    this.nextFlute = t + score.flute.first;
    this.nextDrum = t + 0.4;
  }

  /** Sai aos poucos e para. A melodia continua de onde parou na próxima vez. */
  stop(): void {
    this.wanted = false;
    this.fade();
  }

  /**
   * Alguém em alerta (`on`): a camada de luta entra em ~2 s; ninguém, ela sai sozinha em ~6 s.
   * Fora de jogo (parada) só guarda o pedido, que vale no próximo `start`.
   */
  setCombat(on: boolean): void {
    if (on === this.combat) return;
    this.combat = on;
    this.applyLayer();
  }

  /**
   * A partitura do Abade na fase `phase` (1 a 3), ou de volta à do mapa (`null`). Tocando, a troca
   * é um cruzamento: a de agora sai, a nova entra.
   */
  setBoss(phase: 1 | 2 | 3 | null): void {
    if (phase === this.boss) return;
    this.boss = phase;
    this.switchTo(scoreFor(this.base, phase));
  }

  /** Segue a luta com o Abade (o diretor conta a fase a cada passo): só age quando ela muda. */
  followBoss(stage: BossStageName, phase: 1 | 2 | 3): void {
    const key = `${stage}:${phase}`;
    if (key === this.bossKey) return;
    this.bossKey = key;
    const want = bossMusicFor(stage, phase);
    if (want === 'coda') this.coda();
    // Depois da derrota a coda segue até o fim e devolve a música do mapa sozinha
    else if (want !== null || this.resumeAt === 0) this.setBoss(want);
  }

  /**
   * A coda da derrota do Abade: a música de agora sai, uma frase curta de koto desce até o ré, a
   * flauta segura a nota e um sino grave fecha; ~10 s depois a música do mapa volta (se ainda
   * estiver tocando).
   */
  coda(): void {
    const { ctx } = this;
    const t = ctx.currentTime;
    this.fade();
    this.boss = null;
    this.combat = false;
    this.useScore(this.base);
    this.resumeAt = t + CODA_LENGTH;
    // Uma voz só, com eco comprido: a sala vazia
    const { mix } = this.makeBus(t, 0.85, 0.05, { time: 0.62, feedback: 0.45, wet: 0.55 }, CODA_LENGTH);
    // A escala "in" do Abade, descendo até o ré e assentando
    const scale = scaleOf(BOSS_SCORES[0]);
    const line: readonly (readonly [number, number])[] = [
      [12, 0.8],
      [11, 1.25],
      [10, 1.65],
      [8, 2.15],
      [7, 2.9],
      [5, 3.6],
    ];
    for (const [index, at] of line) this.pluck(t + at, scale[index], 0.09, 3.2, mix);
    // A última, grave, dobrada na oitava como duas cordas juntas
    this.pluck(t + 4.6, scale[5], 0.1, 5, mix);
    this.pluck(t + 4.62, scale[0], 0.07, 5.5, mix);
    this.flute(t + 4.2, scale[10], 5.2, 0.07, mix);
    // O sino rachado, longe, fechando
    for (const [ratio, volume, decay] of [[1, 0.05, 6], [2.31, 0.022, 4], [0.5, 0.03, 7]] as const) {
      this.ring(t + 4.6, D2 * ratio, volume, decay, mix);
    }
  }

  /** Todo frame, enquanto toca: agenda as próximas notas. */
  update(): void {
    const now = this.ctx.currentTime;
    // A coda acabou: a música do mapa volta, se o jogo ainda a quer
    if (this.resumeAt > 0 && now >= this.resumeAt) {
      this.resumeAt = 0;
      if (this.wanted) this.start();
    }
    // Ficou sem agendar (aba escondida, quadro travado): as notas perdidas não saem todas de uma vez
    if (this.nextNote < now) this.nextNote = now + 0.1;
    if (this.nextFlute < now) this.nextFlute = now + this.score.flute.first;
    if (this.nextDrum < now) this.nextDrum = now + 0.1;
    this.schedule(now + LOOKAHEAD);
  }

  /** Agenda tudo o que começa antes de `until` (tempo do contexto de áudio). */
  schedule(until: number): void {
    if (!this.mix) return;
    const { koto, flute } = this.score;
    const top = this.scale.length - 1;
    const octave = this.score.semitones.length;
    while (this.nextNote < until) {
      const s = this.step++;
      const contour = this.noise.noise1(s * 0.31); // sobe e desce da melodia
      const index = Math.min(top, Math.max(0, Math.round(koto.center + contour * koto.range)));
      const volume = koto.volume * (1 + 0.6 * this.noise.noise1(s * 1.3 + 9));
      this.pluck(this.nextNote, this.scale[index], volume);
      // De vez em quando, a mesma nota uma oitava abaixo, como duas cordas juntas
      if (s % 5 === 2 && index >= octave) this.pluck(this.nextNote + 0.02, this.scale[index - octave], volume * 0.6);
      // Ritmo: notas próximas dentro da frase, silêncio comprido entre frases
      const pace = this.noise.noise1(s * 0.83 + 50);
      this.nextNote +=
        pace > koto.phraseLength ? koto.phraseGap[0] + pace * koto.phraseGap[1] : koto.noteGap[0] + (pace + 0.6) * koto.noteGap[1];
    }
    while (this.nextFlute < until) {
      const pick = this.noise.noise1(this.nextFlute * 0.11 + 3);
      const n = flute.notes.length;
      const index = flute.notes[Math.min(n - 1, Math.max(0, Math.floor((pick * 0.9 + 0.5) * n)))];
      this.flute(this.nextFlute, this.scale[index], flute.duration[0] + pick * flute.duration[1]);
      this.nextFlute += flute.gap[0] + pick * flute.gap[1];
    }
    // Os tambores só são agendados enquanto a camada soa (ou ainda está saindo)
    const drums = drumsOf(this.score);
    const eighth = 30 / drums.bpm;
    while (this.nextDrum < until) {
      if (this.nextDrum < this.drumsUntil) {
        const hit = drumHit(this.noise, this.drumStep, drums.density);
        if (hit) this.drum(this.nextDrum, hit, drums.volume);
        this.drumStep++;
      } else this.drumStep = 0;
      this.nextDrum += eighth;
    }
  }

  // ---------- por dentro ----------

  /** Liga o volume da camada de luta ao pedido de agora. */
  private applyLayer(): void {
    const { layer } = this;
    if (!layer) return;
    const t = this.ctx.currentTime;
    const on = combatLevel(this.score, this.combat) > 0;
    layer.gain.cancelScheduledValues(t);
    layer.gain.setValueAtTime(Math.max(0.0001, layer.gain.value), t);
    layer.gain.setTargetAtTime(on ? 1 : 0.0001, t, on ? COMBAT_IN : COMBAT_OUT);
    // Saindo, os tambores seguem até a camada sumir (~4 constantes de tempo); entrando, o desenho
    // recomeça no primeiro tempo
    if (on) {
      if (this.drumsUntil <= t) this.drumStep = 0;
      this.drumsUntil = Infinity;
    } else this.drumsUntil = t + COMBAT_OUT * 4;
  }

  /** Troca a partitura (com cruzamento, se está tocando). */
  private switchTo(score: Score): void {
    if (score === this.score) return;
    const was = this.bus !== null;
    if (was) this.fade();
    this.useScore(score);
    if (was && this.resumeAt === 0) this.start();
  }

  private useScore(score: Score): void {
    if (score === this.score) return;
    this.score = score;
    this.noise = new Perlin(score.seed);
    this.scale = scaleOf(score);
    this.step = 0;
  }

  /** Sai aos poucos (o fade da partitura) e desliga, sem mexer no pedido do jogo. */
  private fade(): void {
    const { bus } = this;
    if (!bus) return;
    const t = this.ctx.currentTime;
    const { fadeOut } = this.score;
    bus.gain.cancelScheduledValues(t);
    bus.gain.setValueAtTime(Math.max(0.0001, bus.gain.value), t);
    bus.gain.exponentialRampToValueAtTime(0.0001, t + fadeOut);
    for (const osc of this.drones) osc.stop(t + fadeOut + 0.1);
    this.drones = [];
    this.bus = null;
    this.mix = null;
    this.layer = null;
    this.drumsUntil = 0;
    // As notas já agendadas terminam dentro do bus, que é desligado depois do fade
    setTimeout(() => bus.disconnect(), (fadeOut + 0.3) * 1000);
  }

  /**
   * Um bus com eco (dá a sensação de espaço aberto), entrando em `fadeIn` s até `level`. `life`:
   * desliga sozinho depois disto (s; a coda), senão fica até o `fade`.
   */
  private makeBus(t: number, level: number, fadeIn: number, echo: Score['echo'], life = 0): { bus: GainNode; mix: GainNode } {
    const { ctx } = this;
    const bus = ctx.createGain();
    bus.gain.setValueAtTime(0.0001, t);
    bus.gain.exponentialRampToValueAtTime(level, t + Math.max(0.02, fadeIn));
    bus.connect(this.output);
    const mix = ctx.createGain();
    const delay = ctx.createDelay(1);
    delay.delayTime.value = echo.time;
    const feedback = ctx.createGain();
    feedback.gain.value = echo.feedback;
    const damp = ctx.createBiquadFilter();
    damp.type = 'lowpass';
    damp.frequency.value = 1700;
    const wet = ctx.createGain();
    wet.gain.value = echo.wet;
    mix.connect(bus);
    mix.connect(delay);
    delay.connect(damp).connect(feedback).connect(delay);
    delay.connect(wet).connect(bus);
    if (life > 0) {
      bus.gain.setValueAtTime(level, t + life - 1.5);
      bus.gain.exponentialRampToValueAtTime(0.0001, t + life);
      setTimeout(() => bus.disconnect(), (life + 0.3) * 1000);
    }
    return { bus, mix };
  }

  /**
   * O bordão tenso da camada de luta: um ré grave áspero (dente de serra bem abafado) pulsando no
   * andamento dos tambores; com `cluster`, a segunda menor por cima.
   */
  private tensionDrone(t: number, out: AudioNode): void {
    const drums = drumsOf(this.score);
    if (drums.tension <= 0) return;
    const { ctx } = this;
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 260;
    filter.Q.value = 0.7;
    const gain = ctx.createGain();
    gain.gain.value = drums.tension;
    // O pulso: o volume respira uma vez por tempo
    const pulse = ctx.createOscillator();
    pulse.frequency.value = drums.bpm / 60;
    const depth = ctx.createGain();
    depth.gain.value = drums.tension * 0.5;
    pulse.connect(depth).connect(gain.gain);
    filter.connect(gain).connect(out);
    const notes = drums.cluster ? [D2, D2 * 1.003, D2 * 2 ** (1 / 12)] : [D2, D2 * 1.003];
    for (const f of notes) {
      const osc = ctx.createOscillator();
      osc.type = 'sawtooth';
      osc.frequency.value = f;
      osc.connect(filter);
      osc.start(t);
      this.drones.push(osc);
    }
    pulse.start(t);
    this.drones.push(pulse);
  }

  /** Um golpe de taiko: o couro (tom grave que despenca) e o tapa (ruído abafado); 'ka', a borda. */
  private drum(t: number, hit: 'don' | 'tsu' | 'ka', volume: number): void {
    const { ctx, layer } = this;
    if (!layer) return;
    if (hit === 'ka') {
      // A borda de madeira: um estalo seco e médio, bem mais baixo que o couro
      const v = volume * 0.28;
      const src = ctx.createBufferSource();
      src.buffer = this.breathBuffer();
      const band = ctx.createBiquadFilter();
      band.type = 'bandpass';
      band.frequency.value = 1500;
      band.Q.value = 3;
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(v, t + 0.002);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
      src.connect(band).connect(g).connect(layer);
      src.start(t, Math.random() * 1.5, 0.07);
      return;
    }
    const v = hit === 'don' ? volume : volume * 0.5;
    const vary = 0.97 + Math.random() * 0.06;
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime((hit === 'don' ? 118 : 132) * vary, t);
    osc.frequency.exponentialRampToValueAtTime(52 * vary, t + 0.3);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(v, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + (hit === 'don' ? 0.7 : 0.4));
    osc.connect(g).connect(layer);
    osc.start(t);
    osc.stop(t + 0.75);
    // O tapa no couro: ruído grave e curto
    const src = ctx.createBufferSource();
    src.buffer = this.breathBuffer();
    const low = ctx.createBiquadFilter();
    low.type = 'lowpass';
    low.frequency.value = 520;
    const s = ctx.createGain();
    s.gain.setValueAtTime(0.0001, t);
    s.gain.exponentialRampToValueAtTime(v * 0.5, t + 0.003);
    s.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
    src.connect(low).connect(s).connect(layer);
    src.start(t, Math.random() * 1.5, 0.12);
    // Um pouco do golpe forte vai para o eco: o salão responde
    if (hit === 'don' && this.mix) {
      const send = ctx.createGain();
      send.gain.value = 0.12;
      g.connect(send).connect(this.mix);
    }
  }

  /** Corda dedilhada, com cauda longa. `decay`/`out`: os da partitura, se não vierem. */
  private pluck(t: number, freq: number, volume: number, decay = this.score.koto.decay, out: AudioNode | null = this.mix): void {
    if (!out) return;
    const { ctx } = this;
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(Math.max(0.001, volume), t + 0.004);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + decay);
    const tone = ctx.createBiquadFilter();
    tone.type = 'lowpass';
    tone.frequency.setValueAtTime(freq * 8, t);
    tone.frequency.exponentialRampToValueAtTime(freq * 1.6, t + decay * 0.7);
    tone.connect(gain).connect(out);
    [
      [1, 1],
      [2.004, 0.3],
      [3.01, 0.12],
    ].forEach(([ratio, level]) => {
      const osc = ctx.createOscillator();
      osc.type = 'triangle';
      // O dedo estica a corda: a nota entra um pouco alta e assenta
      osc.frequency.setValueAtTime(freq * ratio * 1.015, t);
      osc.frequency.exponentialRampToValueAtTime(freq * ratio, t + 0.05);
      const partial = ctx.createGain();
      partial.gain.value = level;
      osc.connect(partial).connect(tone);
      osc.start(t);
      osc.stop(t + decay + 0.05);
    });
  }

  /** Flauta: nota longa que entra por baixo, com vibrato que cresce e um sopro de ruído. */
  private flute(t: number, freq: number, duration: number, volume = this.score.flute.volume, out: AudioNode | null = this.mix): void {
    if (!out) return;
    const { ctx } = this;
    const end = t + duration;
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.linearRampToValueAtTime(volume, t + 0.9);
    gain.gain.setValueAtTime(volume, end - 1.3);
    gain.gain.linearRampToValueAtTime(0.0001, end);
    gain.connect(out);

    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq * 0.965, t);
    osc.frequency.exponentialRampToValueAtTime(freq, t + 0.35);
    const vibrato = ctx.createOscillator();
    vibrato.frequency.value = 4.6;
    const depth = ctx.createGain();
    depth.gain.setValueAtTime(0, t);
    depth.gain.linearRampToValueAtTime(freq * 0.007, t + duration * 0.7);
    vibrato.connect(depth).connect(osc.frequency);
    osc.connect(gain);

    const air = ctx.createBufferSource();
    air.buffer = this.breathBuffer();
    air.loop = true;
    const band = ctx.createBiquadFilter();
    band.type = 'bandpass';
    band.frequency.value = freq * 2;
    band.Q.value = 9;
    // Só um fio de sopro: mais que isso vira chiado por cima da nota
    const airGain = ctx.createGain();
    airGain.gain.value = 0.05;
    air.connect(band).connect(airGain).connect(gain);

    for (const node of [osc, vibrato, air]) {
      node.start(t);
      node.stop(end + 0.05);
    }
  }

  /** Um tom puro que some devagar (o sino da coda). */
  private ring(t: number, freq: number, volume: number, decay: number, out: AudioNode): void {
    const { ctx } = this;
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = freq;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(volume, t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t + decay);
    osc.connect(g).connect(out);
    osc.start(t);
    osc.stop(t + decay + 0.05);
  }

  private breathBuffer(): AudioBuffer {
    if (!this.breath) {
      const length = Math.floor(this.ctx.sampleRate * 2);
      this.breath = this.ctx.createBuffer(1, length, this.ctx.sampleRate);
      const data = this.breath.getChannelData(0);
      for (let i = 0; i < length; i++) data[i] = Math.random() * 2 - 1;
    }
    return this.breath;
  }
}

/** Três oitavas da escala a partir do ré 3, mais o ré 6. */
function scaleOf(score: Score): number[] {
  return [0, 1, 2].flatMap((octave) => score.semitones.map((s) => D3 * 2 ** (octave + s / 12))).concat(D3 * 8);
}
