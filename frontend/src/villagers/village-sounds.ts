import { falloff, panOf, type AmbientShot, type Hearing } from '../core/ambience';
import { hoeLift } from './villager-acts';
import type { Villager } from './villagers';

/** Um som do trabalho de alguém: o quê, onde e a altura (1 = a de sempre). */
export interface WorkSound {
  kind: AmbientShot;
  x: number;
  z: number;
  vary: number;
}

interface Last {
  time: number;
  phase: number;
  carrying: boolean;
  pulls: number;
}

/**
 * Os sons do trabalho dos aldeões, tirados do próprio gesto (o mesmo relógio que move os braços):
 * a vassoura a cada varrida, a enxada quando bate na terra, a roldana a cada puxada (e o balde de
 * vez em quando), a palha do varal, a rede, o fardo largado, os passos de quem anda.
 * Só a conta; quem toca é core/ambience.ts.
 */
export class VillageSounds {
  private readonly last = new Map<Villager, Last>();

  update(villagers: readonly Villager[]): WorkSound[] {
    const out: WorkSound[] = [];
    for (const v of villagers) {
      const before = this.last.get(v);
      const now = { time: v.workTime, phase: v.stridePhase, carrying: v.carrying, pulls: before?.pulls ?? 0 };
      this.last.set(v, now);
      if (!before || !v.object.visible) continue;
      const at = (kind: AmbientShot, vary = 1): void => void out.push({ kind, x: v.position.x, z: v.position.z, vary });
      // Cruzou um ponto do ciclo entre o quadro passado e este (`period` s, no instante `at` do ciclo)
      const crossed = (period: number, mark = 0): boolean => {
        const a = (before.time - mark) / period;
        const b = (now.time - mark) / period;
        return Math.floor(b) > Math.floor(a);
      };
      const working = v.working > 0.5;
      switch (v.job) {
        case 'sweep':
          if (working && crossed((Math.PI * 2) / 2.5)) at('broom');
          break;
        case 'hoe':
          // A enxada desce entre 50% e 66% do golpe: o som é quando ela toca a terra
          if (working && crossed(2.6, 2.6 * 0.64) && hoeLift(now.time) < 0.2) at('hoe');
          break;
        case 'draw-water':
          if (working && crossed(Math.PI / 3.1)) {
            now.pulls++;
            at('pulley', now.pulls % 2 ? 1 : 0.86);
            if (now.pulls % 6 === 0) at('bucket');
          }
          break;
        case 'tend-rack':
          if (working && crossed((Math.PI * 2) / 1.5)) at('rustle');
          break;
        case 'mend-net':
          if (working && crossed((Math.PI * 2) / 4.7) && Math.random() < 0.5) at('net');
          break;
        case 'carry':
          if (before.carrying && !now.carrying) at('bale');
          break;
      }
      // Passos de quem anda: a cada meia passada
      if (v.speed > 0.3 && Math.floor(now.phase / Math.PI) !== Math.floor(before.phase / Math.PI)) at('step');
    }
    return out;
  }
}

/** A voz de quem grita: o homem mais grave, a mulher mais aguda. */
export type ShoutVoiceKind = 'man' | 'woman';

/** O grito: cheio até `ref` m, some em `max` m; o volume cheio. Alto: é para se ouvir de longe. */
export const SHOUT_SOUND = { ref: 3, max: 50, volume: 0.24 };

/** Por voz: a altura da fala (Hz) e quanto os formantes sobem (a mulher tem o trato vocal menor). */
const VOICES: Record<ShoutVoiceKind, { pitch: number; formants: number }> = {
  man: { pitch: 210, formants: 1 },
  woman: { pitch: 330, formants: 1.17 },
};

/** Os formantes da vogal "a" aberta (Hz), a largura (Q) e o peso de cada um. */
const VOWEL_A: readonly (readonly [number, number, number])[] = [
  [780, 7, 1],
  [1180, 9, 0.55],
  [2550, 12, 0.22],
];

/**
 * O grito de uma testemunha (villagers/witnesses.ts), sintetizado como os outros sons do lugar
 * (nenhum arquivo): uma fonte de dente de serra, como as cordas vocais, que sobe de susto, treme um
 * pouco e cai; passa por três filtros nos formantes da vogal "a" (um "Aaah!" de alarme), com um sopro
 * de ar por cima. Às vezes vem um segundo grito, mais curto. Posicional como core/ambience.ts.
 */
export class ShoutVoice {
  private buffer: AudioBuffer | null = null;

  /** `output`: o canal de efeitos, que já obedece aos volumes do jogador. */
  constructor(
    private readonly ctx: BaseAudioContext,
    private readonly output: AudioNode,
  ) {}

  /** Um grito em (x, z), a `d` m de quem ouve. */
  play(x: number, z: number, h: Hearing, d: number, voice: ShoutVoiceKind = 'man'): void {
    if (typeof AudioContext !== 'undefined' && this.ctx instanceof AudioContext && this.ctx.state !== 'running') return;
    const v = SHOUT_SOUND.volume * falloff(d, SHOUT_SOUND.ref, SHOUT_SOUND.max);
    if (v < 0.002) return;
    const pan = this.ctx.createStereoPanner();
    pan.pan.value = panOf(h, x, z);
    pan.connect(this.output);
    // Longe, a voz chega abafada
    const air = this.ctx.createBiquadFilter();
    air.type = 'lowpass';
    air.frequency.value = 9000 - 6500 * Math.min(1, d / SHOUT_SOUND.max);
    air.connect(pan);
    const t = this.ctx.currentTime + 0.01;
    const r = 0.94 + Math.random() * 0.12;
    this.cry(air, t, 0.72, VOICES[voice].pitch * r, VOICES[voice].formants, v);
    if (Math.random() < 0.5) this.cry(air, t + 0.86, 0.42, VOICES[voice].pitch * r * 1.06, VOICES[voice].formants, v * 0.8);
  }

  /** Um grito só, de `duration` s, a partir de `t`. */
  private cry(out: AudioNode, t: number, duration: number, pitch: number, formants: number, volume: number): void {
    const { ctx } = this;
    const end = t + duration;
    // A voz: sobe de susto, segura tremendo e cai no fim
    const osc = ctx.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(pitch * 0.9, t);
    osc.frequency.exponentialRampToValueAtTime(pitch * 1.4, t + 0.11);
    osc.frequency.setValueAtTime(pitch * 1.4, t + duration * 0.55);
    osc.frequency.exponentialRampToValueAtTime(pitch * 0.85, end);
    const vibrato = ctx.createOscillator();
    vibrato.frequency.value = 6.5;
    const depth = ctx.createGain();
    depth.gain.value = pitch * 0.025;
    vibrato.connect(depth).connect(osc.frequency);
    // O sopro: ar passando, junto da voz
    const breath = ctx.createBufferSource();
    breath.buffer = this.noise();
    const breathFilter = ctx.createBiquadFilter();
    breathFilter.type = 'bandpass';
    breathFilter.frequency.value = 1600 * formants;
    breathFilter.Q.value = 0.8;
    const breathGain = ctx.createGain();
    breathGain.gain.value = 0.18;
    // O envelope: ataque rápido, cheio e um fim que some
    const env = ctx.createGain();
    env.gain.setValueAtTime(0.0001, t);
    env.gain.exponentialRampToValueAtTime(volume, t + 0.04);
    env.gain.setValueAtTime(volume, t + duration * 0.6);
    env.gain.exponentialRampToValueAtTime(0.0001, end);
    env.connect(out);
    for (const [f, q, weight] of VOWEL_A) {
      const band = ctx.createBiquadFilter();
      band.type = 'bandpass';
      band.frequency.value = f * formants;
      band.Q.value = q;
      const g = ctx.createGain();
      // Os filtros estreitos comem o volume: o ganho devolve
      g.gain.value = weight * 2.4;
      osc.connect(band).connect(g).connect(env);
    }
    breath.connect(breathFilter).connect(breathGain).connect(env);
    osc.start(t);
    vibrato.start(t);
    breath.start(t, Math.random() * 1.2, duration + 0.05);
    osc.stop(end + 0.05);
    vibrato.stop(end + 0.05);
  }

  private noise(): AudioBuffer {
    if (!this.buffer) {
      const length = Math.floor(this.ctx.sampleRate * 2);
      this.buffer = this.ctx.createBuffer(1, length, this.ctx.sampleRate);
      const data = this.buffer.getChannelData(0);
      for (let i = 0; i < length; i++) data[i] = Math.random() * 2 - 1;
    }
    return this.buffer;
  }
}
