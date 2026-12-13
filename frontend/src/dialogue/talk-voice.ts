import type { TalkVoiceSpec } from './speakers';

/** Um toque a cada tantas letras (as letras saem mais rápido que um som por letra aguenta). */
const EVERY = 3;
/** Intervalo mínimo (s) entre dois toques, para o texto acelerado não virar zumbido. */
const MIN_GAP = 0.055;

/**
 * A voz das letras: enquanto a fala aparece, um toque curto a cada poucas letras, no timbre de
 * quem fala, com a altura variando um pouco (nunca soa igual duas vezes). Sintetizado, como os
 * outros sons do jogo; sem palavra nenhuma.
 */
export class TalkVoice {
  private noise: AudioBuffer | null = null;
  private letters = 0;
  private last = -Infinity;

  /** `output`: o canal de efeitos, que já obedece aos volumes do jogador. */
  constructor(
    private readonly ctx: BaseAudioContext,
    private readonly output: AudioNode,
  ) {}

  /** Fala nova: a contagem recomeça (a primeira letra já toca). */
  reset(): void {
    this.letters = EVERY - 1;
  }

  /** Saíram `count` letras de `text` (as últimas): toca, se for a vez. */
  typed(voice: TalkVoiceSpec, said: string, count: number): void {
    if (voice.kind !== 'blip' || count <= 0) return;
    // Espaço e pontuação não contam: o toque cai nas palavras
    for (const ch of said.slice(-count)) if (/[\p{L}\p{N}]/u.test(ch)) this.letters++;
    if (this.letters < EVERY) return;
    this.letters = 0;
    this.blip(voice);
  }

  private blip(voice: Extract<TalkVoiceSpec, { kind: 'blip' }>): void {
    if (typeof AudioContext !== 'undefined' && this.ctx instanceof AudioContext && this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime + 0.005;
    if (t - this.last < MIN_GAP) return;
    this.last = t;
    const f = voice.pitch * (0.92 + Math.random() * 0.16);
    const osc = this.ctx.createOscillator();
    osc.type = voice.wave;
    osc.frequency.setValueAtTime(f * 1.12, t);
    osc.frequency.exponentialRampToValueAtTime(f, t + 0.02);
    const gain = this.envelope(t, 0.07, 0.002, 0.05);
    osc.connect(gain);
    osc.start(t);
    osc.stop(t + 0.08);
    if (!voice.wood) return;
    // O estalo da madeira por cima: ruído curto num filtro estreito
    const click = this.ctx.createBufferSource();
    click.buffer = this.noiseBuffer();
    const band = this.ctx.createBiquadFilter();
    band.type = 'bandpass';
    band.frequency.value = f * 3;
    band.Q.value = 2;
    click.connect(band).connect(this.envelope(t, 0.05, 0.001, 0.012));
    click.start(t, Math.random() * 0.2, 0.03);
  }

  private envelope(t: number, volume: number, attack: number, decay: number): GainNode {
    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(volume, t + attack);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + attack + decay);
    gain.connect(this.output);
    return gain;
  }

  private noiseBuffer(): AudioBuffer {
    if (!this.noise) {
      const length = Math.floor(this.ctx.sampleRate / 4);
      this.noise = this.ctx.createBuffer(1, length, this.ctx.sampleRate);
      const data = this.noise.getChannelData(0);
      for (let i = 0; i < length; i++) data[i] = Math.random() * 2 - 1;
    }
    return this.noise;
  }
}
