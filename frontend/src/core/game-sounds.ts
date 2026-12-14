import type { PlayerSoundEvent } from '../player/player-sound-events';
import { falloff, panOf, type Hearing } from './ambience';
import { Perlin } from './noise';

/**
 * Sons do jogo, sintetizados com Web Audio: nenhum arquivo de áudio. Passos, pulo, pouso,
 * rolamento, golpes e água vêm de ruído filtrado e tons curtos; o vento de fundo é um ruído
 * contínuo cujo filtro e volume passeiam com Perlin noise.
 */
export class GameSounds {
  private readonly noise = new Perlin(2024);
  private buffer: AudioBuffer | null = null;
  private wind: { source: AudioBufferSourceNode; filter: BiquadFilterNode; gain: GainNode; level: GainNode } | null = null;
  private windTime = 0;
  /** A rajada de agora (-1 a 1), para o bambuzal balançar junto (core/ambience.ts). */
  private gust = 0;
  private fire: { source: AudioBufferSourceNode; level: GainNode } | null = null;
  private fireOn = false;
  private nextCrackle = 0.5;

  /**
   * Quem ouve (a Nagi, com o lado da câmera): os sons com lugar no mundo (a suspeita dos inimigos)
   * saem mais baixos longe e puxados para o lado deles. Sem isto, tocam no meio, cheios.
   */
  hearing: Hearing | null = null;

  /**
   * `output`: o canal de efeitos, que já obedece aos volumes do jogador. `ambienceOut`: o canal de
   * ambiente, para os sons contínuos do lugar (o vento, a fogueira); sem ele, vão para `output`.
   */
  constructor(
    private readonly ctx: BaseAudioContext,
    private readonly output: AudioNode,
    private readonly ambienceOut: AudioNode = output,
  ) {}

  play(e: PlayerSoundEvent): void {
    // Com o áudio ainda travado pelo navegador, um som agendado tocaria depois, fora de hora
    if (typeof AudioContext !== 'undefined' && this.ctx instanceof AudioContext && this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const s = e.strength;
    // Um pouco de acaso na altura: dois passos nunca soam idênticos
    const vary = 0.9 + Math.random() * 0.2;
    switch (e.name) {
      case 'step': {
        const foot = e.variant ? 1.08 : 0.94;
        this.burst(t, 0.07, { type: 'lowpass', from: 950 * vary * foot, to: 380, volume: 0.3 * s });
        return this.thump(t, 95 * vary * foot, 55, 0.06, 0.16 * s);
      }
      case 'stepWater':
        this.burst(t, 0.2, { type: 'bandpass', from: 1100 * vary, to: 420, q: 0.9, volume: 0.32 * s, attack: 0.015 });
        return this.thump(t, 120, 60, 0.07, 0.07 * s);
      case 'jump':
        this.burst(t, 0.17, { type: 'bandpass', from: 300, to: 800 * vary, q: 1.1, volume: 0.2 * s, attack: 0.03 });
        return this.thump(t, 130, 70, 0.06, 0.1 * s);
      case 'flip':
        this.burst(t, 0.16, { type: 'bandpass', from: 400, to: 1100 * vary, q: 1.4, volume: 0.3 * s, attack: 0.04 });
        return this.burst(t + 0.14, 0.2, { type: 'bandpass', from: 1100, to: 450, q: 1.4, volume: 0.24 * s, attack: 0.03 });
      case 'land':
        this.thump(t, 125 * vary, 48, 0.13, 0.08 + 0.2 * s);
        return this.burst(t, 0.1, { type: 'lowpass', from: 800, to: 300, volume: 0.08 + 0.16 * s });
      case 'roll':
        this.burst(t, 0.2, { type: 'bandpass', from: 320, to: 950 * vary, q: 0.8, volume: 0.26 * s, attack: 0.04 });
        this.thump(t + 0.12, 100, 55, 0.09, 0.14 * s);
        return this.burst(t + 0.2, 0.22, { type: 'bandpass', from: 900, to: 300, q: 0.8, volume: 0.2 * s, attack: 0.03 });
      case 'attack': {
        // Lâmina cortando o ar: assobio agudo e estreito; o terceiro golpe é mais longo e mais alto
        const last = e.variant >= 2;
        const top = [2200, 2600, 3200][Math.min(2, e.variant)] * vary;
        return this.burst(t + 0.03, last ? 0.24 : 0.15, { type: 'bandpass', from: 900, to: top, q: 3.2, volume: 0.4 * s, attack: 0.05 });
      }
      case 'hit':
        this.thump(t, 210 * vary, 75, 0.09, 0.32 * s);
        return this.burst(t, 0.06, { type: 'bandpass', from: 1800, to: 900, q: 1, volume: 0.14 * s });
      case 'grab':
        this.thump(t, 150 * vary, 70, 0.08, 0.2 * s);
        return this.burst(t, 0.05, { type: 'lowpass', from: 1400, to: 500, volume: 0.12 * s });
      case 'climb':
        return this.burst(t, 0.34, { type: 'bandpass', from: 300, to: 700 * vary, q: 0.7, volume: 0.25 * s, attack: 0.1 });
      case 'splash':
        this.burst(t, 0.42, { type: 'bandpass', from: 1300 * vary, to: 320, q: 0.7, volume: 0.34 * s, attack: 0.02 });
        return this.thump(t, 110, 50, 0.12, 0.12 * s);
    }
  }

  /**
   * Vento de fundo: liga aos poucos enquanto se joga e desliga na pausa e no título.
   * `strength` (0 a 1) deixa o vento mais forte em lugares abertos ou altos.
   */
  setWind(on: boolean, strength = 0.5): void {
    const t = this.ctx.currentTime;
    if (on && !this.wind) {
      const source = this.ctx.createBufferSource();
      source.buffer = this.noiseBuffer();
      source.loop = true;
      const filter = this.ctx.createBiquadFilter();
      // Dois passa-baixas em série: sobra só o sopro grave, sem o chiado dos agudos
      filter.type = 'lowpass';
      filter.frequency.value = 260;
      filter.Q.value = 0.5;
      const dark = this.ctx.createBiquadFilter();
      dark.type = 'lowpass';
      dark.frequency.value = 480;
      const gain = this.ctx.createGain(); // rajadas
      gain.gain.value = 0.5;
      const level = this.ctx.createGain(); // liga e desliga
      level.gain.setValueAtTime(0.0001, t);
      source.connect(filter).connect(dark).connect(gain).connect(level).connect(this.ambienceOut);
      source.start(t);
      this.wind = { source, filter, gain, level };
    }
    if (!this.wind) return;
    const target = on ? 0.1 + 0.1 * strength : 0.0001;
    this.wind.level.gain.cancelScheduledValues(t);
    this.wind.level.gain.setTargetAtTime(target, t, on ? 0.8 : 0.25);
  }

  /** Pedra de amolar correndo pelo fio da lâmina: um raspado comprido, áspero e agudo. */
  scrape(): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    this.burst(t, 0.42, { type: 'bandpass', from: 2600 * vary, to: 4800 * vary, q: 2.4, volume: 0.1, attack: 0.08 });
    this.burst(t, 0.4, { type: 'bandpass', from: 900, to: 1500 * vary, q: 1.2, volume: 0.05, attack: 0.08 });
  }

  /** O jato d'água do Mogu: um esguicho que sobe de tom e se espalha. */
  jet(): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.5, { type: 'bandpass', from: 700, to: 2400, q: 1.1, volume: 0.32, attack: 0.04 });
    this.burst(t + 0.1, 0.45, { type: 'highpass', from: 2500, to: 1800, volume: 0.12, attack: 0.06 });
  }

  /** Água na chama: um chiado de vapor que cai devagar. */
  hiss(): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.9, { type: 'highpass', from: 4200, to: 1500, volume: 0.22, attack: 0.01 });
    this.thump(t, 160, 70, 0.08, 0.06);
  }

  /** A Nagi acende a lanterna: o fósforo riscado e o fogo que pega. */
  kindle(): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.12, { type: 'bandpass', from: 2600, to: 1400, q: 2, volume: 0.14, attack: 0.01 });
    this.burst(t + 0.1, 0.5, { type: 'lowpass', from: 500, to: 1300, volume: 0.18, attack: 0.15 });
  }

  /**
   * Os bonecos de treino: a lâmina na palha (um farfalhar seco com baque abafado), a palha que se
   * solta do poste, o giratório chacoalhando no eixo (o aviso), o zunido da volta rápida e o
   * bambu batendo nela.
   */
  training(kind: 'straw' | 'break' | 'mend' | 'rattle' | 'whoosh' | 'thwack', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    switch (kind) {
      case 'straw':
        this.burst(t, 0.16, { type: 'bandpass', from: 2400 * vary, to: 900, q: 0.9, volume: 0.22 + 0.12 * strength, attack: 0.003 });
        return this.thump(t, 150 * vary, 70, 0.1, 0.16 + 0.14 * strength);
      case 'break':
        this.burst(t, 0.5, { type: 'bandpass', from: 1800, to: 500, q: 0.7, volume: 0.32, attack: 0.01 });
        this.thump(t + 0.38, 110, 55, 0.14, 0.22);
        return this.burst(t + 0.38, 0.3, { type: 'lowpass', from: 900, to: 300, volume: 0.18, attack: 0.01 });
      case 'mend':
        return this.burst(t, 0.35, { type: 'bandpass', from: 700, to: 1600 * vary, q: 1.1, volume: 0.12, attack: 0.08 });
      case 'rattle':
        // Madeira batendo no eixo, cada vez mais depressa
        for (let i = 0; i < 9; i++) {
          const at = t + 0.62 * (1 - (1 - i / 9) ** 1.4);
          this.burst(at, 0.035, { type: 'bandpass', from: 900 * vary, to: 600, q: 3, volume: 0.13, attack: 0.002 });
          this.thump(at, 220 * vary, 140, 0.03, 0.05);
        }
        return;
      case 'whoosh':
        this.burst(t, 0.5, { type: 'bandpass', from: 300, to: 1100 * vary, q: 1.6, volume: 0.26, attack: 0.12 });
        return this.burst(t + 0.38, 0.45, { type: 'bandpass', from: 1100, to: 400, q: 1.6, volume: 0.2, attack: 0.05 });
      case 'thwack':
        this.thump(t, 260 * vary, 90, 0.08, 0.34);
        return this.burst(t, 0.07, { type: 'bandpass', from: 1500 * vary, to: 700, q: 1.8, volume: 0.24, attack: 0.002 });
    }
  }

  /**
   * Os inimigos apanhando: o golpe num corpo (baque surdo de pano), o corpo caindo no chão, um
   * respingo (caindo ou afundando na água) e o arrastar de quem levanta.
   */
  enemy(kind: 'hit' | 'fall' | 'splash' | 'rise', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    switch (kind) {
      case 'hit':
        this.thump(t, 180 * vary, 65, 0.12, 0.3 + 0.18 * strength);
        return this.burst(t, 0.09, { type: 'lowpass', from: 1400 * vary, to: 500, volume: 0.2 + 0.1 * strength, attack: 0.002 });
      case 'fall':
        this.burst(t, 0.12, { type: 'bandpass', from: 900, to: 400, q: 0.8, volume: 0.12, attack: 0.01 });
        this.thump(t + 0.32, 95 * vary, 45, 0.2, 0.42);
        return this.burst(t + 0.32, 0.35, { type: 'lowpass', from: 700, to: 200, volume: 0.22, attack: 0.005 });
      case 'splash':
        this.thump(t, 120 * vary, 60, 0.12, 0.2 * strength);
        return this.burst(t, 0.6, { type: 'bandpass', from: 2600 * vary, to: 700, q: 0.6, volume: 0.3 * strength, attack: 0.01 });
      case 'rise':
        return this.burst(t, 0.6, { type: 'bandpass', from: 500, to: 1100 * vary, q: 0.9, volume: 0.1, attack: 0.15 });
    }
  }

  /**
   * Os ataques dos inimigos (enemies/enemy-attacks.ts). O aviso do preparo, um de cada: o brilho
   * do aço da lança (soldado), um chiado (kawauso), um gorgolejo d'água (funayūrei) e um chocalho
   * (nure-onna). O golpe solto é um zunido; o acerto, o baque nela; `splash`, a água da concha
   * caindo no chão.
   */
  enemyAttack(enemy: 'kawauso' | 'kurozumi-soldier' | 'funayurei' | 'nure-onna', phase: 'windup' | 'swing' | 'hit' | 'splash', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    const s = strength;
    if (phase === 'windup') {
      switch (enemy) {
        case 'kurozumi-soldier':
          // Tinido curto e claro do aço, com um raspar da lança na mão
          for (const [freq, volume, decay] of [[3700, 0.06, 0.45], [5550, 0.035, 0.3], [7400, 0.015, 0.18]] as const) {
            const osc = this.ctx.createOscillator();
            osc.type = 'sine';
            osc.frequency.value = freq * vary;
            const gain = this.ctx.createGain();
            gain.gain.setValueAtTime(0.0001, t);
            gain.gain.exponentialRampToValueAtTime(volume * s, t + 0.006);
            gain.gain.exponentialRampToValueAtTime(0.0001, t + decay);
            osc.connect(gain).connect(this.output);
            osc.start(t);
            osc.stop(t + decay + 0.02);
          }
          return this.burst(t, 0.16, { type: 'bandpass', from: 2400 * vary, to: 3600, q: 2, volume: 0.05 * s, attack: 0.03 });
        case 'kawauso':
          // Chiado entre os dentes, que sobe e corta
          this.burst(t, 0.36, { type: 'highpass', from: 3000 * vary, to: 5200, volume: 0.15 * s, attack: 0.08 });
          return this.burst(t, 0.3, { type: 'bandpass', from: 3600 * vary, to: 4200, q: 3, volume: 0.06 * s, attack: 0.06 });
        case 'funayurei': {
          // Bolhas subindo na água: tons curtos que sobem, ao acaso, e um fundo grave
          this.burst(t, 0.6, { type: 'lowpass', from: 500, to: 250, volume: 0.07 * s, attack: 0.1 });
          for (let i = 0; i < 7; i++) {
            const at = t + i * 0.075 + Math.random() * 0.03;
            const f = (320 + Math.random() * 480) * vary;
            this.burst(at, 0.06, { type: 'bandpass', from: f, to: f * 1.7, q: 7, volume: 0.13 * s, attack: 0.008 });
          }
          return;
        }
        case 'nure-onna':
          // O chocalho: estalos secos cada vez mais juntos
          for (let i = 0; i < 14; i++) {
            const at = t + 0.55 * (1 - (1 - i / 14) ** 1.5);
            this.burst(at, 0.025, { type: 'bandpass', from: 4400 * vary, to: 3000, q: 2.5, volume: 0.09 * s, attack: 0.002 });
          }
          return;
      }
    }
    if (phase === 'swing') {
      switch (enemy) {
        case 'kurozumi-soldier':
          return this.burst(t, 0.24, { type: 'bandpass', from: 380, to: 1500 * vary, q: 1.8, volume: 0.26 * s, attack: 0.06 });
        case 'kawauso':
          return this.burst(t, 0.14, { type: 'bandpass', from: 800, to: 2700 * vary, q: 2.6, volume: 0.24 * s, attack: 0.04 });
        case 'funayurei':
          // A água saindo da concha: um chacoalhar molhado
          this.burst(t, 0.34, { type: 'bandpass', from: 1100 * vary, to: 420, q: 0.8, volume: 0.24 * s, attack: 0.03 });
          return this.burst(t + 0.05, 0.3, { type: 'highpass', from: 2600, to: 1600, volume: 0.08 * s, attack: 0.05 });
        case 'nure-onna':
          // A cauda pesada cortando o ar, e o estalo do chicote no fim
          this.burst(t, 0.32, { type: 'bandpass', from: 240, to: 900 * vary, q: 1.2, volume: 0.3 * s, attack: 0.1 });
          return this.burst(t + 0.26, 0.05, { type: 'highpass', from: 3600 * vary, to: 2000, volume: 0.22 * s, attack: 0.002 });
      }
    }
    if (phase === 'splash' || enemy === 'funayurei') {
      this.thump(t, 115 * vary, 55, 0.1, 0.14 * s);
      return this.burst(t, 0.45, { type: 'bandpass', from: 2300 * vary, to: 600, q: 0.6, volume: (phase === 'hit' ? 0.32 : 0.22) * s, attack: 0.01 });
    }
    // O golpe nela: a lança é seca e aguda; a cauda, grave e pesada
    const heavy = enemy === 'nure-onna';
    this.thump(t, (heavy ? 120 : enemy === 'kawauso' ? 200 : 165) * vary, heavy ? 45 : 70, heavy ? 0.16 : 0.1, (heavy ? 0.42 : 0.32) * s);
    return this.burst(t, 0.07, { type: 'bandpass', from: (enemy === 'kurozumi-soldier' ? 2400 : 1500) * vary, to: 800, q: 1.4, volume: 0.2 * s, attack: 0.002 });
  }

  // --- o Abade (enemies/abbot.ts) ---
  /**
   * Os sons do Abade, o chefe do templo:
   *   windup   o cajado erguido: as seis argolas do shakujō chacoalham (tinidos de metal ao acaso)
   *   swing    o golpe do cajado: um zunido grave e pesado, com as argolas batendo no fim
   *   hit      o cajado nela: um baque surdo de madeira encharcada
   *   hurt     ele levou golpe: um baque molhado e um gemido grave de bronze
   *   veil     o golpe bateu no véu d'água: um esguicho que escorre
   *   bell     o sino rachado das costas: grave, desafinado (parciais que batem entre si) e com o
   *            zumbido da rachadura; `strength` < 1 é o mesmo sino mais longe (os sinos laterais usam o deles)
   *   land     o salto caindo: o baque do corpo e do sino no chão, e a onda que corre
   *   dive     afundando: um gole grande d'água e bolhas
   *   emerge   emergindo: a água estourando para cima
   *   defeat   desfazendo-se: o sino racha de vez e um coro baixo de água que sobe e some
   */
  abbot(kind: 'windup' | 'swing' | 'hit' | 'hurt' | 'veil' | 'bell' | 'land' | 'dive' | 'emerge' | 'defeat', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.92 + Math.random() * 0.16;
    const s = strength;
    const rings = (at: number, count: number, volume: number): void => {
      for (let i = 0; i < count; i++) {
        const when = at + i * 0.035 + Math.random() * 0.05;
        const f = (2600 + Math.random() * 1900) * vary;
        this.tone(when, f, volume * (0.6 + Math.random() * 0.4), 0.18 + Math.random() * 0.2, 'sine');
        this.tone(when, f * 2.76, volume * 0.25, 0.08, 'sine');
      }
    };
    switch (kind) {
      case 'windup':
        rings(t, 9, 0.05 * s);
        return this.burst(t, 0.3, { type: 'bandpass', from: 2200, to: 3400 * vary, q: 2, volume: 0.04 * s, attack: 0.05 });
      case 'swing':
        this.burst(t, 0.42, { type: 'bandpass', from: 180, to: 700 * vary, q: 1.4, volume: 0.32 * s, attack: 0.12 });
        return rings(t + 0.3, 6, 0.045 * s);
      case 'hit':
        this.thump(t, 140 * vary, 48, 0.18, 0.44 * s);
        return this.burst(t, 0.12, { type: 'lowpass', from: 1400, to: 300, volume: 0.25 * s, attack: 0.003 });
      case 'hurt':
        this.thump(t, 105 * vary, 55, 0.14, 0.3 * s);
        this.burst(t, 0.25, { type: 'bandpass', from: 1000 * vary, to: 380, q: 0.8, volume: 0.2 * s, attack: 0.01 });
        return this.tone(t + 0.02, 73 * vary, 0.05 * s, 0.9, 'triangle');
      case 'veil':
        this.burst(t, 0.5, { type: 'bandpass', from: 2400 * vary, to: 700, q: 0.7, volume: 0.24 * s, attack: 0.01 });
        return this.burst(t + 0.08, 0.6, { type: 'highpass', from: 3200, to: 1800, volume: 0.07 * s, attack: 0.05 });
      case 'bell': {
        // Um bonshō rachado: a fundamental grave, parciais desafinados que batem dois a dois, e o
        // zumbido da rachadura (ruído estreito que treme) por cima
        const base = 88 * vary;
        for (const [ratio, volume, decay] of [[1, 0.2, 5.5], [1.028, 0.14, 4.8], [2.31, 0.09, 3.6], [2.37, 0.07, 3.2], [4.08, 0.05, 2.2], [5.6, 0.025, 1.4]] as const) {
          this.tone(t, base * ratio, volume * s, decay, 'sine');
        }
        this.thump(t, 160, 70, 0.12, 0.3 * s);
        for (let i = 0; i < 10; i++) this.burst(t + 0.05 + i * 0.09, 0.08, { type: 'bandpass', from: 620 * vary, to: 540, q: 9, volume: 0.05 * s * (1 - i / 10), attack: 0.01 });
        return;
      }
      case 'land':
        this.thump(t, 90 * vary, 36, 0.35, 0.55 * s);
        this.burst(t, 0.5, { type: 'lowpass', from: 900, to: 160, volume: 0.32 * s, attack: 0.004 });
        this.burst(t + 0.05, 0.9, { type: 'bandpass', from: 1500 * vary, to: 400, q: 0.6, volume: 0.22 * s, attack: 0.06 });
        return this.tone(t, 88 * 1.028 * vary, 0.08 * s, 2.5, 'sine');
      case 'dive':
        this.thump(t, 120 * vary, 40, 0.3, 0.3 * s);
        this.burst(t, 0.7, { type: 'lowpass', from: 1200, to: 200, volume: 0.28 * s, attack: 0.03 });
        for (let i = 0; i < 8; i++) {
          const at = t + 0.2 + i * 0.08 + Math.random() * 0.04;
          const f = (220 + Math.random() * 380) * vary;
          this.burst(at, 0.07, { type: 'bandpass', from: f, to: f * 1.8, q: 7, volume: 0.1 * s, attack: 0.008 });
        }
        return;
      case 'emerge':
        this.burst(t, 0.9, { type: 'bandpass', from: 400, to: 2600 * vary, q: 0.6, volume: 0.38 * s, attack: 0.04 });
        this.burst(t + 0.25, 1.1, { type: 'bandpass', from: 2200 * vary, to: 500, q: 0.6, volume: 0.24 * s, attack: 0.1 });
        return this.thump(t, 70, 40, 0.4, 0.3 * s);
      case 'defeat': {
        this.abbot('bell', 0.9 * s);
        // A rachadura abrindo: estalos secos que correm
        for (let i = 0; i < 12; i++) this.burst(t + 0.1 + i * 0.03 + Math.random() * 0.02, 0.03, { type: 'highpass', from: 3600 * vary, to: 2200, volume: 0.12 * s, attack: 0.002 });
        // A luz subindo: um coro de água que sobe de altura e some devagar
        for (const [f, volume] of [[196, 0.035], [294, 0.03], [392, 0.022], [587, 0.012]] as const) {
          const osc = this.ctx.createOscillator();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(f * 0.5 * vary, t + 1);
          osc.frequency.exponentialRampToValueAtTime(f * vary, t + 5);
          const gain = this.ctx.createGain();
          gain.gain.setValueAtTime(0.0001, t + 1);
          gain.gain.exponentialRampToValueAtTime(volume * s, t + 2.5);
          gain.gain.exponentialRampToValueAtTime(0.0001, t + 6.5);
          osc.connect(gain).connect(this.output);
          osc.start(t + 1);
          osc.stop(t + 6.6);
        }
        return this.burst(t + 1, 5, { type: 'bandpass', from: 600, to: 2400, q: 0.5, volume: 0.05 * s, attack: 1.5 });
      }
    }
  }

  /** Um tom puro que some devagar (sinos, argolas). */
  private tone(t: number, freq: number, volume: number, decay: number, type: OscillatorType, out: AudioNode = this.output): void {
    if (volume <= 0) return;
    const osc = this.ctx.createOscillator();
    osc.type = type;
    osc.frequency.value = freq;
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.004);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + decay);
    osc.connect(gain).connect(out);
    osc.start(t);
    osc.stop(t + decay + 0.02);
  }
  // --- fim do Abade ---

  /** Tinido leve do aço ao erguer a lâmina: dois tons agudos que somem devagar. */
  ring(): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    for (const [freq, volume] of [[2950, 0.035], [4420, 0.02]] as const) {
      const osc = this.ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.value = freq;
      const gain = this.ctx.createGain();
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.exponentialRampToValueAtTime(volume, t + 0.01);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.9);
      osc.connect(gain).connect(this.output);
      osc.start(t);
      osc.stop(t + 1);
    }
  }

  /**
   * Fogueira por perto (tela de início): um sopro grave contínuo e estalos de lenha ao acaso.
   * Liga e desliga aos poucos, como o vento.
   */
  setFire(on: boolean): void {
    const t = this.ctx.currentTime;
    if (on && !this.fire) {
      const source = this.ctx.createBufferSource();
      source.buffer = this.noiseBuffer();
      source.loop = true;
      const filter = this.ctx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.value = 340;
      const level = this.ctx.createGain();
      level.gain.setValueAtTime(0.0001, t);
      source.connect(filter).connect(level).connect(this.ambienceOut);
      source.start(t);
      this.fire = { source, level };
    }
    if (!this.fire) return;
    this.fireOn = on;
    this.fire.level.gain.cancelScheduledValues(t);
    this.fire.level.gain.setTargetAtTime(on ? 0.09 : 0.0001, t, on ? 0.6 : 0.25);
  }

  // --- pedrinha (agente "Pedrinha") ---
  /**
   * A pedrinha: saindo da mão, um zunido miúdo (mais baixo e mais curto que o da kunai: é uma pedra
   * pequena, sem lâmina cortando o ar); batendo onde cai, o estalo seco de pedra (um clique agudo com
   * um corpo curto e grave por baixo) e um quique menor logo depois, como pedra que pula uma vez.
   */
  pebble(kind: 'throw' | 'land' | 'water', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    const s = strength;
    if (kind === 'throw') {
      return this.burst(t, 0.12, { type: 'bandpass', from: 600, to: 2000 * vary, q: 1.8, volume: 0.11 * s, attack: 0.025 });
    }
    if (kind === 'water') {
      // Na água: o "ploc" (um grave que sobe rápido, a bolha) e o respingo chiado por cima
      this.thump(t, 260 * vary, 620 * vary, 0.08, 0.22 * s);
      this.burst(t + 0.01, 0.16, { type: 'bandpass', from: 2600 * vary, to: 1200, q: 1.2, volume: 0.12 * s, attack: 0.004 });
      return;
    }
    // O estalo: o clique da pedra (agudo, curtíssimo) e o corpo dela (grave, seco, sem ressoar)
    this.burst(t, 0.035, { type: 'bandpass', from: 3400 * vary, to: 1800, q: 2.4, volume: 0.24 * s, attack: 0.001 });
    this.thump(t, 520 * vary, 210, 0.045, 0.2 * s);
    // O quique: mais fraco, mais agudo e mais curto, um tiquinho depois (varia um pouco a cada vez)
    const hop = t + 0.07 + Math.random() * 0.05;
    this.burst(hop, 0.022, { type: 'bandpass', from: 3900 * vary, to: 2400, q: 2.8, volume: 0.09 * s, attack: 0.001 });
  }
  // --- fim da pedrinha ---

  // --- bomba de fumaça (agente "Bomba de fumaça") ---
  /**
   * A bomba de fumaça: o sopro curto de quando sai da mão; no estouro, um "puf" grave e abafado
   * (o baque, um estalo de casca e um bafo de ar) e depois o chiado comprido da fumaça saindo,
   * que vai escurecendo e some devagar.
   */
  smoke(kind: 'throw' | 'burst', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    const s = strength;
    if (kind === 'throw') {
      this.burst(t, 0.2, { type: 'bandpass', from: 600, to: 1800 * vary, q: 1.6, volume: 0.13 * s, attack: 0.04 });
      return;
    }
    this.thump(t, 150 * vary, 48, 0.14, 0.36 * s);
    this.burst(t, 0.06, { type: 'bandpass', from: 1900 * vary, to: 700, q: 1.2, volume: 0.24 * s, attack: 0.002 });
    this.burst(t, 0.5, { type: 'lowpass', from: 650 * vary, to: 160, q: 0.6, volume: 0.22 * s, attack: 0.01 });
    this.smokeHiss(t + 0.04, 2.8, 0.085 * s, vary);
  }

  /** O chiado da fumaça: ruído em laço (o `burst` não dura tanto), do agudo ao grave, sumindo. */
  private smokeHiss(t: number, duration: number, volume: number, vary: number): void {
    if (volume <= 0) return;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer();
    src.loop = true;
    const filter = this.ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.Q.value = 0.5;
    filter.frequency.setValueAtTime(4200 * vary, t);
    filter.frequency.exponentialRampToValueAtTime(1100, t + duration);
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.12);
    gain.gain.setTargetAtTime(0.0001, t + 0.5, duration / 4);
    src.connect(filter).connect(gain).connect(this.output);
    src.start(t, Math.random() * 1.5);
    src.stop(t + duration + 0.05);
  }
  // --- fim da bomba de fumaça ---

  // --- makibishi (agente "Makibishi") ---
  /**
   * Os estrepes: espalhando no chão (um punhado de ferrinhos chacoalhando na terra, os tiques cada
   * vez mais espaçados, sobre um baque leve), e alguém pisando (uma picada metálica aguda e um
   * gemido abafado, de boca fechada).
   */
  caltrops(kind: 'scatter' | 'step', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    const s = strength;
    if (kind === 'scatter') {
      this.burst(t, 0.12, { type: 'lowpass', from: 900, to: 300, volume: 0.1 * s, attack: 0.004 });
      for (let i = 0; i < 11; i++) {
        // Os primeiros caem juntos; os últimos ainda rolam um pouco
        const at = t + 0.38 * (i / 11) ** 1.6 + Math.random() * 0.02;
        const f = (2600 + Math.random() * 3200) * vary;
        const loud = (0.05 + Math.random() * 0.07) * (1 - (i / 11) * 0.5) * s;
        this.burst(at, 0.025, { type: 'bandpass', from: f, to: f * 0.7, q: 3.5, volume: loud, attack: 0.001 });
        if (i % 3 === 0) this.caltropPing(at, f * 1.3, loud * 0.5, 0.06);
      }
      return;
    }
    // A picada: dois parciais altos que não casam (aço) e um estalo
    this.caltropPing(t, 3900 * vary, 0.05 * s, 0.12);
    this.caltropPing(t, 6150 * vary, 0.03 * s, 0.08);
    this.burst(t, 0.03, { type: 'highpass', from: 4200, to: 2600, volume: 0.1 * s, attack: 0.001 });
    // O gemido: um tom grave de garganta, filtrado (abafado), que sobe e despenca, com um sopro pelo nariz
    const g = t + 0.06;
    const osc = this.ctx.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(118 * vary, g);
    osc.frequency.linearRampToValueAtTime(150 * vary, g + 0.07);
    osc.frequency.exponentialRampToValueAtTime(92 * vary, g + 0.32);
    const filter = this.ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 520;
    filter.Q.value = 1.2;
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, g);
    gain.gain.exponentialRampToValueAtTime(0.16 * s, g + 0.04);
    gain.gain.exponentialRampToValueAtTime(0.0001, g + 0.34);
    osc.connect(filter).connect(gain).connect(this.output);
    osc.start(g);
    osc.stop(g + 0.36);
    this.burst(g, 0.26, { type: 'bandpass', from: 700, to: 420, q: 1.4, volume: 0.06 * s, attack: 0.03 });
  }

  /** Um tinido curtinho de aço (um parcial senoidal que some depressa). */
  private caltropPing(t: number, freq: number, volume: number, decay: number): void {
    if (volume <= 0) return;
    const osc = this.ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = freq;
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.003);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + decay);
    osc.connect(gain).connect(this.output);
    osc.start(t);
    osc.stop(t + decay + 0.02);
  }
  // --- fim da makibishi ---

  // --- dardo de sono (agente "Dardo de sono") ---
  /**
   * O dardo de sono, tudo baixinho (é a arma quieta): o sopro, um "ffft" curto de ar pelo bambu (o
   * fôlego, um chiado largo e médio que sobe um pouco, com um toque oco e grave do tubo por baixo); e
   * a picada no acerto, um tique agudo e miudinho, quase nada.
   */
  dart(kind: 'blow' | 'hit', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.92 + Math.random() * 0.16;
    const s = strength;
    if (kind === 'blow') {
      this.burst(t, 0.11, { type: 'bandpass', from: 1300 * vary, to: 2600 * vary, q: 0.9, volume: 0.07 * s, attack: 0.012 });
      return this.thump(t, 190 * vary, 150, 0.06, 0.025 * s);
    }
    this.burst(t, 0.018, { type: 'bandpass', from: 5200 * vary, to: 3800, q: 3, volume: 0.04 * s, attack: 0.001 });
  }
  // --- fim do dardo de sono ---

  // --- máscara kawauso (agente "Máscara kawauso") ---
  /**
   * A máscara: pôr é o farfalhar do cordão de pano e o toque seco da laca no rosto (um clique de
   * madeira com corpo curto); tirar, o pano escorregando, baixinho, e o cordão solto; caindo do rosto,
   * a madeira laqueada batendo no chão e quicando duas vezes, cada vez mais fraca e mais depressa.
   */
  mask(kind: 'on' | 'off' | 'fell'): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    switch (kind) {
      case 'on':
        this.burst(t, 0.18, { type: 'bandpass', from: 700, to: 1700 * vary, q: 1.2, volume: 0.1, attack: 0.05 });
        this.burst(t + 0.16, 0.03, { type: 'bandpass', from: 2600 * vary, to: 1500, q: 3, volume: 0.16, attack: 0.001 });
        return this.thump(t + 0.16, 330 * vary, 190, 0.05, 0.12);
      case 'off':
        this.burst(t, 0.26, { type: 'bandpass', from: 1500 * vary, to: 600, q: 0.9, volume: 0.08, attack: 0.06 });
        return this.burst(t + 0.2, 0.12, { type: 'bandpass', from: 900, to: 1400 * vary, q: 1.4, volume: 0.05, attack: 0.03 });
      case 'fell':
        // A madeira oca: o baque com um tom de caixa (mais agudo que um corpo) e o clique da laca
        for (const [at, strength] of [[0, 1], [0.13, 0.45], [0.22, 0.2]] as const) {
          const when = t + at * vary;
          this.thump(when, 420 * vary, 230, 0.06, 0.2 * strength);
          this.burst(when, 0.04, { type: 'bandpass', from: 2200 * vary, to: 1200, q: 2.6, volume: 0.2 * strength, attack: 0.001 });
        }
        return;
    }
  }
  // --- fim da máscara ---

  /**
   * A kunai: o zunido curto de quando sai da mão, o baque seco cravando na madeira, o tilintar
   * do aço no chão e o estalo da corda da lanterna partindo.
   */
  kunai(kind: 'throw' | 'wall' | 'ground' | 'rope', strength = 1): void {
    if (this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.9 + Math.random() * 0.2;
    const s = strength;
    switch (kind) {
      case 'throw':
        return this.burst(t, 0.16, { type: 'bandpass', from: 900, to: 3200 * vary, q: 2.2, volume: 0.2 * s, attack: 0.03 });
      case 'wall':
        this.thump(t, 320 * vary, 120, 0.07, 0.28 * s);
        return this.burst(t, 0.06, { type: 'bandpass', from: 2200 * vary, to: 900, q: 1.6, volume: 0.2 * s, attack: 0.002 });
      case 'ground':
        // O aço batendo: dois parciais altos e curtos, sem casar (soa a metal, não a sino)
        for (const [freq, volume, decay] of [[2900, 0.05, 0.22], [4630, 0.03, 0.14]] as const) {
          const osc = this.ctx.createOscillator();
          osc.type = 'sine';
          osc.frequency.value = freq * vary;
          const gain = this.ctx.createGain();
          gain.gain.setValueAtTime(0.0001, t);
          gain.gain.exponentialRampToValueAtTime(volume * s, t + 0.004);
          gain.gain.exponentialRampToValueAtTime(0.0001, t + decay);
          osc.connect(gain).connect(this.output);
          osc.start(t);
          osc.stop(t + decay + 0.02);
        }
        return this.burst(t, 0.05, { type: 'highpass', from: 3000, to: 1800, volume: 0.08 * s, attack: 0.002 });
      case 'rope':
        this.burst(t, 0.05, { type: 'bandpass', from: 1800 * vary, to: 900, q: 2.5, volume: 0.22 * s, attack: 0.002 });
        return this.burst(t + 0.04, 0.4, { type: 'bandpass', from: 700, to: 1500 * vary, q: 0.8, volume: 0.08 * s, attack: 0.05 });
    }
  }

  // --- fase 8: a Nagi, os inimigos notando, os mizugumo, portões e interface ---
  /** O vento agora, de 0 (calmo) a 1 (rajada): o bambuzal balança junto. 0 com o vento desligado. */
  get windGust(): number {
    return this.wind ? Math.min(1, Math.max(0, 0.5 + this.gust * 0.6)) : 0;
  }

  /**
   * A Nagi apanhando: o baque no corpo (pano e carne, abafado) e um gemido curto de garganta,
   * fechado ("nh!"), mais agudo que o dos homens. `strength` 0 a 1: o tamanho do golpe.
   */
  nagiHurt(strength = 1): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.94 + Math.random() * 0.12;
    const s = 0.6 + 0.4 * Math.min(1, strength);
    this.thump(t, 170 * vary, 60, 0.12, 0.26 * s);
    this.burst(t, 0.08, { type: 'lowpass', from: 1300, to: 400, volume: 0.14 * s, attack: 0.002 });
    this.voiced(t + 0.02, [300 * vary, 340 * vary, 240 * vary], 0.17, 0.085 * s, NH, 0.12);
  }

  /**
   * Ela cai de joelhos (a vida acabou): os dois joelhos batendo no chão, o pano assentando e um
   * fôlego que sai comprido e cansado, com um fio de voz.
   */
  nagiFall(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.thump(t, 120, 50, 0.14, 0.24);
    this.burst(t, 0.12, { type: 'lowpass', from: 900, to: 300, volume: 0.12, attack: 0.004 });
    this.thump(t + 0.16, 110, 46, 0.14, 0.2);
    this.burst(t + 0.16, 0.3, { type: 'bandpass', from: 900, to: 500, q: 0.8, volume: 0.07, attack: 0.03 });
    // O fôlego: ar saindo, do médio para o grave, e a voz quase sem som por baixo
    this.burst(t + 0.3, 0.9, { type: 'bandpass', from: 1300, to: 600, q: 1, volume: 0.06, attack: 0.08 });
    this.voiced(t + 0.34, [250, 230, 190], 0.7, 0.03, HAH, 0.3);
  }

  /**
   * Ela volta diante da lanterna: a chama que reacende (um sopro que sobe), um fôlego fundo para
   * dentro e duas notas claras, baixinhas, subindo, como um sino pequeno de oratório.
   */
  nagiRevive(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.7, { type: 'lowpass', from: 400, to: 1400, volume: 0.12, attack: 0.25 });
    this.burst(t + 0.15, 0.6, { type: 'bandpass', from: 600, to: 1500, q: 1, volume: 0.05, attack: 0.3 });
    for (const [at, f] of [[0.25, 880], [0.55, 1318.5]] as const) {
      this.tone(t + at, f, 0.035, 2.2, 'sine');
      this.tone(t + at, f * 2.76, 0.008, 0.8, 'sine');
    }
  }

  /**
   * O fôlego curto de quando ela cansa: um "hah" de ar (`out`, para fora) ou a puxada mais fraca e
   * mais aguda (para dentro). Bem baixo: é ela, não um evento.
   */
  nagiPant(out: boolean): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.93 + Math.random() * 0.14;
    if (out) this.burst(t, 0.22, { type: 'bandpass', from: 1250 * vary, to: 800 * vary, q: 1.3, volume: 0.1, attack: 0.03 });
    else this.burst(t, 0.17, { type: 'bandpass', from: 1500 * vary, to: 1900 * vary, q: 1.6, volume: 0.05, attack: 0.05 });
  }

  /**
   * Um inimigo notou alguma coisa, no timbre de cada tipo: a suspeita (`suspect`, o "?") e o alerta
   * (`alert`, o "!"). Soldado: "hm?" fechado e o grito "ha!" com a armadura batendo. Kawauso:
   * fungadas e um chilreio. Funayūrei: um gemido oco e o lamento com água. Nure-onna: um silvo e o
   * silvo comprido com o chocalho e um rosnado. O alerta leva também um baque grave de tambor.
   * `pos`: onde ele está (com `hearing`, mais baixo longe e puxado para o lado dele).
   */
  enemyNotice(kind: NoticeKind, level: 'suspect' | 'alert', pos: { x: number; z: number }): void {
    if (!this.running()) return;
    const h = this.hearing;
    const d = h ? Math.hypot(pos.x - h.x, pos.z - h.z) : 0;
    const near = falloff(d, NOTICE_RANGE.ref, NOTICE_RANGE.max);
    if (near < 0.03) return;
    const t = this.ctx.currentTime + 0.01;
    const vary = 0.94 + Math.random() * 0.12;
    const pan = this.ctx.createStereoPanner();
    pan.pan.value = h ? panOf(h, pos.x, pos.z) : 0;
    // Longe, a voz chega abafada
    const air = this.ctx.createBiquadFilter();
    air.type = 'lowpass';
    air.frequency.value = 9000 - 6000 * Math.min(1, d / NOTICE_RANGE.max);
    air.connect(pan).connect(this.output);
    const v = near;
    const out = air;
    if (level === 'alert') this.thump(t, 140, 52, 0.4, 0.16 * v, out);
    switch (kind) {
      case 'kurozumi-soldier':
        if (level === 'suspect') return this.voiced(t, [118 * vary, 112 * vary, 150 * vary], 0.34, 0.11 * v, HM, 0.05, out);
        this.voiced(t, [165 * vary, 215 * vary, 160 * vary], 0.3, 0.17 * v, AH, 0.1, out);
        for (const [f, at] of [[1900, 0.04], [2870, 0.1]] as const) this.tone(t + at, f * vary, 0.03 * v, 0.22, 'sine', out);
        return this.burst(t + 0.04, 0.12, { type: 'bandpass', from: 2400, to: 1600, q: 2.5, volume: 0.06 * v, attack: 0.002, out });
      case 'kawauso':
        if (level === 'suspect') {
          // Três fungadas curtas, puxando o ar
          for (let i = 0; i < 3; i++) this.burst(t + i * 0.1, 0.07, { type: 'bandpass', from: 2200 * vary, to: 2900 * vary, q: 1.6, volume: 0.15 * v, attack: 0.015, out });
          return;
        }
        // O chilreio: guinchos curtos de garganta, abafados (nada de apito agudo)
        for (let i = 0; i < 5; i++) this.voiced(t + i * 0.07, [760 * vary, 900 * vary, 640 * vary], 0.06, 0.05 * v, AH, 0.05, out);
        return this.burst(t + 0.36, 0.26, { type: 'highpass', from: 2600, to: 3400, volume: 0.05 * v, attack: 0.05, out });
      case 'funayurei':
        if (level === 'suspect') {
          this.voiced(t, [196 * vary, 230 * vary, 210 * vary], 0.8, 0.1 * v, OO, 0.25, out);
          return this.burst(t + 0.2, 0.4, { type: 'lowpass', from: 500, to: 250, volume: 0.08 * v, attack: 0.08, out });
        }
        this.voiced(t, [262 * vary, 349 * vary, 247 * vary], 1.1, 0.06 * v, OO, 0.3, out);
        this.voiced(t + 0.03, [262 * vary * 1.012, 349 * vary * 1.012, 247 * vary * 1.012], 1.05, 0.04 * v, OO, 0.3, out);
        for (let i = 0; i < 5; i++) {
          const f = (300 + Math.random() * 400) * vary;
          this.burst(t + 0.5 + i * 0.09, 0.06, { type: 'bandpass', from: f, to: f * 1.7, q: 7, volume: 0.08 * v, attack: 0.008, out });
        }
        return;
      case 'nure-onna':
        if (level === 'suspect') return this.burst(t, 0.5, { type: 'highpass', from: 3000 * vary, to: 2400, volume: 0.06 * v, attack: 0.12, out });
        this.burst(t, 0.8, { type: 'highpass', from: 3200 * vary, to: 2300, volume: 0.08 * v, attack: 0.06, out });
        for (let i = 0; i < 8; i++) this.burst(t + 0.1 + 0.4 * (1 - (1 - i / 8) ** 1.5), 0.025, { type: 'bandpass', from: 4000 * vary, to: 2800, q: 2.5, volume: 0.06 * v, attack: 0.002, out });
        return this.voiced(t + 0.05, [95 * vary, 105 * vary, 80 * vary], 0.55, 0.08 * v, HM, 0.15, out);
    }
  }

  /**
   * O passo sobre a água com os mizugumo: as boias batendo na superfície (um "plic" curto que sobe,
   * a tensão da água) e um respingo miúdo, mais leve que o chapinhar do raso.
   */
  waterStride(strength = 0.6, foot = 0): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    const vary = (0.92 + Math.random() * 0.16) * (foot ? 1.06 : 0.95);
    const s = Math.min(1, strength);
    this.thump(t, 330 * vary, 720 * vary, 0.05, 0.1 * s);
    this.burst(t + 0.01, 0.14, { type: 'bandpass', from: 1900 * vary, to: 900, q: 1, volume: 0.13 * s, attack: 0.006 });
    this.thump(t + 0.02, 150 * vary, 110, 0.12, 0.05 * s);
  }

  /**
   * O fôlego dos mizugumo quase no fim (~1 s): duas gotas que descem e um gorgolejo, como as boias
   * tomando água. Bem distinto do passo, para se ouvir no meio da corrida.
   */
  strideWarn(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    for (const at of [0, 0.14]) {
      const osc = this.ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(980, t + at);
      osc.frequency.exponentialRampToValueAtTime(480, t + at + 0.09);
      const gain = this.ctx.createGain();
      gain.gain.setValueAtTime(0.0001, t + at);
      gain.gain.exponentialRampToValueAtTime(0.09, t + at + 0.005);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + at + 0.11);
      osc.connect(gain).connect(this.output);
      osc.start(t + at);
      osc.stop(t + at + 0.13);
    }
    for (let i = 0; i < 4; i++) {
      const f = 260 + Math.random() * 220;
      this.burst(t + 0.3 + i * 0.07, 0.07, { type: 'bandpass', from: f, to: f * 1.8, q: 6, volume: 0.07, attack: 0.008 });
    }
  }

  /**
   * O portão entre mapas: a madeira rangendo nas dobradiças (um tom áspero que oscila e sobe), o
   * trinco e o baque das folhas abertas.
   */
  gate(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.05, { type: 'bandpass', from: 1500, to: 900, q: 2.5, volume: 0.14, attack: 0.002 });
    this.thump(t, 300, 160, 0.06, 0.1);
    this.creak(t + 0.08, 175, 235, 0.75, 0.06);
    this.thump(t + 0.85, 95, 45, 0.25, 0.22);
    this.burst(t + 0.85, 0.25, { type: 'lowpass', from: 700, to: 200, volume: 0.12, attack: 0.004 });
  }

  /**
   * A porta do templo. `locked`: a tranca de bronze chacoalhando e a folha pesada que não cede.
   * `open`: a chave girando (dois estalos de metal), as folhas grandes raspando na pedra, devagar, e
   * o baque fundo no fim, com o salão ressoando.
   */
  templeDoor(kind: 'locked' | 'open'): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.95 + Math.random() * 0.1;
    if (kind === 'locked') {
      for (let i = 0; i < 4; i++) {
        const at = t + i * 0.08 + Math.random() * 0.02;
        this.burst(at, 0.04, { type: 'bandpass', from: 1500 * vary, to: 1000, q: 3, volume: 0.12, attack: 0.002 });
        this.tone(at, 620 * vary, 0.02, 0.18, 'sine');
      }
      this.thump(t + 0.04, 85, 50, 0.2, 0.2);
      return this.tone(t + 0.3, 1240 * vary, 0.02, 0.35, 'sine');
    }
    for (const at of [0, 0.16]) {
      this.burst(t + at, 0.035, { type: 'bandpass', from: 2400 * vary, to: 1500, q: 3, volume: 0.13, attack: 0.001 });
      this.tone(t + at, 1900 * vary, 0.02, 0.15, 'sine');
    }
    // As folhas raspando: ruído grave que treme devagar, e um rangido por cima
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer();
    src.loop = true;
    const filter = this.ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(320, t + 0.35);
    filter.frequency.linearRampToValueAtTime(180, t + 2.4);
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t + 0.35);
    gain.gain.exponentialRampToValueAtTime(0.1, t + 0.7);
    gain.gain.setValueAtTime(0.1, t + 2);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 2.5);
    src.connect(filter).connect(gain).connect(this.output);
    src.start(t + 0.35, Math.random() * 1.5);
    src.stop(t + 2.6);
    this.creak(t + 0.5, 120, 150, 1.6, 0.03);
    this.thump(t + 2.4, 80, 38, 0.5, 0.26);
    this.burst(t + 2.4, 0.4, { type: 'lowpass', from: 600, to: 150, volume: 0.12, attack: 0.004 });
    this.tone(t + 2.42, 62, 0.06, 1.8, 'sine');
  }

  /** Pegou um item: a bolsinha de pano e duas notas de koto subindo, curtas. */
  pickup(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.1, { type: 'bandpass', from: 1100, to: 1700, q: 1, volume: 0.05, attack: 0.02 });
    this.pluck(t + 0.02, A4, 0.13, 0.4);
    this.pluck(t + 0.09, E5, 0.12, 0.55);
  }

  /** Abriu a bolsa: o cordão afrouxando, o pano abrindo e uma nota grave de koto. */
  bagOpen(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.12, { type: 'bandpass', from: 1800, to: 1200, q: 2, volume: 0.05, attack: 0.01 });
    this.burst(t + 0.08, 0.3, { type: 'bandpass', from: 700, to: 1500, q: 0.9, volume: 0.07, attack: 0.08 });
    this.pluck(t + 0.26, D4, 0.14, 0.6);
  }

  /** Abriu o mapa: o papel desdobrando (estalos secos e o arrasto da folha) e um ré de koto. */
  mapOpen(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    for (let i = 0; i < 4; i++) {
      const at = t + i * 0.055 + Math.random() * 0.02;
      this.burst(at, 0.035, { type: 'bandpass', from: 2600 + Math.random() * 1200, to: 1800, q: 1.4, volume: 0.05, attack: 0.002 });
    }
    this.burst(t + 0.2, 0.35, { type: 'bandpass', from: 600, to: 1700, q: 0.8, volume: 0.06, attack: 0.12 });
    this.pluck(t + 0.42, D5, 0.13, 0.7);
  }

  /** Cumpriu um objetivo: três notas de koto na escala do campo, subindo, e um sino pequeno. */
  objective(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.pluck(t, D5, 0.14, 0.6);
    this.pluck(t + 0.11, E5, 0.13, 0.7);
    this.pluck(t + 0.22, A5, 0.14, 1);
    this.tone(t + 0.22, 1760, 0.02, 1.4, 'sine');
  }

  /**
   * Uma conquista: um rin (a tigela de bronze do oratório, tom puro com o parcial alto) e o koto
   * subindo quatro notas, mais devagar que o objetivo.
   */
  achievement(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.tone(t, 1318.5, 0.05, 2.8, 'sine');
    this.tone(t, 1318.5 * 2.76, 0.012, 1.2, 'sine');
    this.tone(t, 1321, 0.03, 2.6, 'sine');
    [D5, E5, A5, D5 * 2].forEach((f, i) => this.pluck(t + 0.12 + i * 0.13, f, 0.12, 0.9));
  }

  // --- a defesa da Nagi (combat/defense.ts) ---
  /**
   * O aparo: aço contra aço, forte e limpo. O estalo do choque, três parciais sem casar (soa a
   * lâmina, não a sino) que somem devagar, e um baque curto por baixo, do tranco nos braços.
   */
  parry(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.96 + Math.random() * 0.08;
    this.burst(t, 0.05, { type: 'highpass', from: 5200, to: 2600, volume: 0.3, attack: 0.001 });
    this.burst(t, 0.12, { type: 'bandpass', from: 3400 * vary, to: 1800, q: 2.4, volume: 0.16, attack: 0.002 });
    for (const [ratio, volume, decay] of [[1, 0.09, 0.9], [2.76, 0.05, 0.55], [5.4, 0.025, 0.3]] as const) {
      this.tone(t, 1870 * vary * ratio, volume, decay, 'sine');
    }
    // Um parcial quase igual ao primeiro: o batimento lento do aço vibrando
    this.tone(t, 1870 * vary * 1.004, 0.05, 0.8, 'sine');
    this.thump(t, 210, 90, 0.07, 0.22);
  }

  /**
   * O bloqueio: o golpe para na lâmina atravessada. Baque abafado (madeira e pano) com um tique
   * curto e grave do aço, sem o canto do aparo. `strength` 0 a 1: o tamanho do golpe.
   */
  block(strength = 1): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    const vary = 0.92 + Math.random() * 0.16;
    const s = 0.55 + 0.45 * Math.min(1, strength);
    this.thump(t, 150 * vary, 60, 0.11, 0.34 * s);
    this.burst(t, 0.09, { type: 'lowpass', from: 1500 * vary, to: 450, volume: 0.22 * s, attack: 0.002 });
    this.burst(t, 0.04, { type: 'bandpass', from: 2300 * vary, to: 1400, q: 3, volume: 0.09 * s, attack: 0.001 });
    this.tone(t, 980 * vary, 0.02 * s, 0.14, 'triangle');
  }

  /**
   * A guarda quebrou: o golpe que passa por cima da lâmina, o aço raspando para o lado (o filtro
   * descendo), um baque mais pesado e o gemido curto dela, sem fôlego.
   */
  guardBreak(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.thump(t, 130, 45, 0.22, 0.42);
    this.burst(t, 0.12, { type: 'lowpass', from: 1800, to: 350, volume: 0.26, attack: 0.002 });
    this.burst(t + 0.01, 0.38, { type: 'bandpass', from: 3600, to: 900, q: 4, volume: 0.1, attack: 0.004 });
    this.tone(t, 1400, 0.035, 0.35, 'sine');
    this.tone(t, 1400 * 2.76, 0.015, 0.2, 'sine');
    this.voiced(t + 0.06, [330, 300, 210], 0.24, 0.08, NH, 0.2);
  }

  /**
   * A esquiva perfeita: um sopro grave e comprido que desce (o golpe passando rente), com um baque
   * fundo e lento por baixo, do mundo desacelerando.
   */
  perfectDodge(): void {
    if (!this.running()) return;
    const t = this.ctx.currentTime + 0.005;
    this.burst(t, 0.7, { type: 'bandpass', from: 900, to: 160, q: 1.3, volume: 0.3, attack: 0.05 });
    this.burst(t, 0.5, { type: 'lowpass', from: 600, to: 120, volume: 0.18, attack: 0.12 });
    this.thump(t, 80, 34, 0.6, 0.3);
    this.tone(t + 0.02, 1318.5 / 2, 0.012, 0.9, 'sine');
  }
  // --- fim da defesa ---

  private running(): boolean {
    return !(typeof AudioContext !== 'undefined' && this.ctx instanceof AudioContext && this.ctx.state !== 'running');
  }

  /**
   * Voz sem palavra: dente de serra (as cordas vocais) que segue `pitch` (começo, meio, fim), por
   * filtros nos formantes da vogal, com um sopro de ar (`breath`, 0 a 1) por cima.
   */
  private voiced(t: number, pitch: readonly [number, number, number], duration: number, volume: number, vowel: Vowel, breath: number, out: AudioNode = this.output): void {
    if (volume <= 0) return;
    const { ctx } = this;
    const end = t + duration;
    const osc = ctx.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(pitch[0], t);
    osc.frequency.exponentialRampToValueAtTime(pitch[1], t + duration * 0.35);
    osc.frequency.exponentialRampToValueAtTime(pitch[2], end);
    const env = ctx.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.exponentialRampToValueAtTime(volume, t + Math.min(0.03, duration * 0.3));
    env.gain.setValueAtTime(volume, t + duration * 0.55);
    env.gain.exponentialRampToValueAtTime(0.0001, end);
    env.connect(out);
    for (const [f, q, weight] of vowel) {
      const band = ctx.createBiquadFilter();
      band.type = 'bandpass';
      band.frequency.value = f;
      band.Q.value = q;
      const g = ctx.createGain();
      // Os filtros estreitos comem o volume: o ganho devolve
      g.gain.value = weight * 2.4;
      osc.connect(band).connect(g).connect(env);
    }
    osc.start(t);
    osc.stop(end + 0.03);
    if (breath > 0) this.burst(t, duration, { type: 'bandpass', from: vowel[0][0] * 2, to: vowel[0][0] * 1.6, q: 0.8, volume: volume * breath, attack: 0.02, out });
  }

  /** Rangido de madeira: um tom áspero que oscila depressa, abafado num filtro estreito. */
  private creak(t: number, from: number, to: number, duration: number, volume: number): void {
    const { ctx } = this;
    const osc = ctx.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(from, t);
    osc.frequency.linearRampToValueAtTime(to, t + duration);
    const wobble = ctx.createOscillator();
    wobble.frequency.value = 23;
    const depth = ctx.createGain();
    depth.gain.value = from * 0.12;
    wobble.connect(depth).connect(osc.frequency);
    const band = ctx.createBiquadFilter();
    band.type = 'bandpass';
    band.frequency.value = from * 4;
    band.Q.value = 3.5;
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + duration * 0.2);
    gain.gain.setValueAtTime(volume, t + duration * 0.7);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + duration);
    osc.connect(band).connect(gain).connect(this.output);
    for (const node of [osc, wobble]) {
      node.start(t);
      node.stop(t + duration + 0.03);
    }
  }

  /** Corda dedilhada (koto), como as do menu: ataque seco e cauda que escurece. */
  private pluck(t: number, freq: number, volume: number, decay: number): void {
    const { ctx } = this;
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.003);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + decay);
    gain.connect(this.output);
    const tone = ctx.createBiquadFilter();
    tone.type = 'lowpass';
    tone.frequency.setValueAtTime(freq * 9, t);
    tone.frequency.exponentialRampToValueAtTime(freq * 2, t + decay);
    tone.connect(gain);
    for (const [ratio, level] of [[1, 1], [2.005, 0.32], [3.01, 0.14]] as const) {
      const osc = ctx.createOscillator();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq * ratio * 1.02, t);
      osc.frequency.exponentialRampToValueAtTime(freq * ratio, t + 0.04);
      const partial = ctx.createGain();
      partial.gain.value = level;
      osc.connect(partial).connect(tone);
      osc.start(t);
      osc.stop(t + decay + 0.05);
    }
  }
  // --- fim da fase 8 ---

  /** Todo frame, enquanto o mundo anda: as rajadas do vento e os estalos da fogueira. */
  update(frameDt: number): void {
    if (this.fireOn && this.ctx.state === 'running') {
      this.nextCrackle -= frameDt;
      if (this.nextCrackle <= 0) {
        // Estalos vêm em rajadas: às vezes dois ou três seguidos, às vezes um silêncio comprido
        this.nextCrackle = Math.random() < 0.35 ? 0.04 + Math.random() * 0.1 : 0.2 + Math.random() * 0.9;
        const t = this.ctx.currentTime + 0.005;
        const sharp = 1400 + Math.random() * 2600;
        this.burst(t, 0.012 + Math.random() * 0.03, { type: 'bandpass', from: sharp, to: sharp * 0.6, q: 1.6, volume: 0.05 + Math.random() * 0.13, attack: 0.002, out: this.ambienceOut });
      }
    }
    if (!this.wind) return;
    this.windTime += frameDt;
    const gust = this.noise.fbm2(this.windTime * 0.13, 3.7, 3); // -1 a 1, lento
    this.gust = gust;
    const t = this.ctx.currentTime;
    this.wind.filter.frequency.setTargetAtTime(260 + gust * 110, t, 0.3);
    this.wind.gain.gain.setTargetAtTime(0.5 + gust * 0.45, t, 0.3);
  }

  /** Ruído filtrado com o filtro deslizando: tecido, ar, água, terra. */
  private burst(
    t: number,
    duration: number,
    o: { type: BiquadFilterType; from: number; to: number; volume: number; q?: number; attack?: number; out?: AudioNode },
  ): void {
    if (o.volume <= 0) return;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer();
    const filter = this.ctx.createBiquadFilter();
    filter.type = o.type;
    filter.Q.value = o.q ?? 0.7;
    filter.frequency.setValueAtTime(o.from, t);
    filter.frequency.exponentialRampToValueAtTime(o.to, t + duration);
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(o.volume, t + (o.attack ?? 0.004));
    gain.gain.exponentialRampToValueAtTime(0.0001, t + duration);
    src.connect(filter).connect(gain).connect(o.out ?? this.output);
    src.start(t, Math.random() * 1.5, duration + 0.02);
  }

  /** Baque grave: um tom que despenca de `from` até `to` Hz. */
  private thump(t: number, from: number, to: number, duration: number, volume: number, out: AudioNode = this.output): void {
    if (volume <= 0) return;
    const osc = this.ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(from, t);
    osc.frequency.exponentialRampToValueAtTime(to, t + duration);
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + 0.004);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + duration);
    osc.connect(gain).connect(out);
    osc.start(t);
    osc.stop(t + duration + 0.02);
  }

  private noiseBuffer(): AudioBuffer {
    if (!this.buffer) {
      const length = Math.floor(this.ctx.sampleRate * 2);
      this.buffer = this.ctx.createBuffer(1, length, this.ctx.sampleRate);
      const data = this.buffer.getChannelData(0);
      for (let i = 0; i < length; i++) data[i] = Math.random() * 2 - 1;
    }
    return this.buffer;
  }
}

// --- fase 8: o que os sons novos usam ---
/** Quem nota a Nagi (os tipos de enemies/enemy-kinds.ts): cada um com o seu timbre. */
export type NoticeKind = 'kawauso' | 'kurozumi-soldier' | 'funayurei' | 'nure-onna';

/** A suspeita e o alerta: cheios até `ref` m, somem em `max` m (a furtividade se joga de perto). */
export const NOTICE_RANGE = { ref: 5, max: 40 };

/** Os formantes de uma vogal: frequência (Hz), largura (Q) e peso. */
type Vowel = readonly (readonly [number, number, number])[];
/** "nh" (gemido de boca fechada), "hah" (ar), "hm" (resmungo grave), "a" aberto (grito), "u" oco (lamento). */
const NH: Vowel = [[420, 6, 1], [1250, 8, 0.3], [2600, 10, 0.1]];
const HAH: Vowel = [[750, 4, 1], [1250, 5, 0.4]];
const HM: Vowel = [[280, 5, 1], [900, 6, 0.25]];
const AH: Vowel = [[780, 7, 1], [1180, 9, 0.55], [2550, 12, 0.22]];
const OO: Vowel = [[330, 6, 1], [760, 8, 0.4], [2400, 12, 0.08]];

// As notas do koto da interface (escala do campo, em ré), como as de ui/menu-sounds.ts
const D4 = 293.66;
const A4 = 440;
const D5 = 587.33;
const E5 = 659.25;
const A5 = 880;

/** Segundos de fôlego dos mizugumo em que o aviso toca. */
export const STRIDE_WARN_AT = 1;

/**
 * O aviso dos mizugumo cabe neste passo? Só quando o fôlego (0 a 1, de `seconds` s) cruzou para
 * baixo de `warnAt` s agora: uma vez por travessia, não a cada passo.
 */
export function strideWarnDue(before: number, after: number, seconds: number, warnAt = STRIDE_WARN_AT): boolean {
  if (seconds <= warnAt) return false;
  const mark = warnAt / seconds;
  return before > mark && after <= mark && after > 0;
}

/**
 * Quanto tempo (s) entre um fôlego e o outro com ela cansada (`breath` do animador, 0 a 1), ou null
 * se ela não está ofegante. Mais cansada, mais curto.
 */
export function pantGap(breath: number): number | null {
  if (breath < 0.55) return null;
  const tired = Math.min(1, (breath - 0.55) / 0.45);
  return 1.05 - 0.5 * tired;
}
