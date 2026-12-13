import { Perlin } from './noise';

/**
 * Os sons do lugar, sintetizados com Web Audio (nenhum arquivo): a água (o riacho correndo e as
 * cascatinhas nas soleiras, as ondas do mar, as marolas do lago, o Mogu nadando), o trabalho dos
 * aldeões e os sinais do lugar (o sino do templo, o crepitar das lanternas acesas).
 *
 * Tudo é posicional do jeito simples: mais alto perto da fonte (`falloff`) e puxado para o lado em
 * que ela está em relação à câmera (`panOf`). Baixo, como fundo: a música e os sons da Nagi mandam.
 */

/** Quem ouve: a câmera, e o lado direito dela no chão. */
export interface Hearing {
  x: number;
  z: number;
  rightX: number;
  rightZ: number;
}

/** Um ponto de som no chão e a distância até quem ouve (m). */
export interface Spot {
  x: number;
  z: number;
  d: number;
}

/** O que está perto agora: o ponto mais próximo de cada fonte contínua (null = não há no mapa). */
export interface AmbientSense {
  stream: Spot | null;
  cascade: Spot | null;
  sea: Spot | null;
  lake: Spot | null;
  lantern: Spot | null;
}

/** Os sons de um instante só, tocados num ponto do mundo. */
export type AmbientShot = 'broom' | 'hoe' | 'pulley' | 'bucket' | 'bale' | 'rustle' | 'net' | 'step' | 'paddle' | 'bell' | 'tideBell' | 'sunkenBell' | 'pop';

/** De 1 (até `ref` m) a 0 (em `max` m), caindo suave. */
export function falloff(d: number, ref: number, max: number): number {
  if (d <= ref) return 1;
  const t = Math.max(0, 1 - (d - ref) / (max - ref));
  return t * t;
}

/** De -1 (à esquerda de quem ouve) a 1 (à direita); 0 em frente, atrás ou em cima. */
export function panOf(h: Hearing, x: number, z: number): number {
  const dx = x - h.x;
  const dz = z - h.z;
  const len = Math.hypot(dx, dz);
  if (len < 0.5) return 0;
  return Math.max(-1, Math.min(1, ((dx * h.rightX + dz * h.rightZ) / len) * 0.8));
}

/** Até onde cada som de um instante se ouve (m: cheio até, some em) e o volume cheio. */
export const SHOTS: Record<AmbientShot, { ref: number; max: number; volume: number }> = {
  broom: { ref: 2, max: 16, volume: 0.09 },
  hoe: { ref: 2, max: 20, volume: 0.16 },
  pulley: { ref: 2, max: 18, volume: 0.07 },
  bucket: { ref: 2, max: 18, volume: 0.14 },
  bale: { ref: 2, max: 18, volume: 0.18 },
  rustle: { ref: 2, max: 14, volume: 0.07 },
  net: { ref: 1.5, max: 10, volume: 0.05 },
  step: { ref: 1.5, max: 12, volume: 0.06 },
  paddle: { ref: 2, max: 18, volume: 0.1 },
  bell: { ref: 20, max: 260, volume: 0.32 },
  // O sino da maré: pequeno, mais agudo e mais curto que o do templo
  tideBell: { ref: 8, max: 140, volume: 0.3 },
  // O sino de comporta do templo, meio afundado: mais grave, abafado pela água e tremendo devagar
  sunkenBell: { ref: 10, max: 120, volume: 0.34 },
  pop: { ref: 0.8, max: 7, volume: 0.06 },
};

/** As camadas contínuas: até onde se ouvem e o volume cheio. */
const LOOPS = {
  stream: { ref: 2, max: 24, volume: 0.1 },
  cascade: { ref: 1, max: 12, volume: 0.07 },
  sea: { ref: 6, max: 70, volume: 0.16 },
  lake: { ref: 2, max: 18, volume: 0.05 },
  lantern: { ref: 0.6, max: 6, volume: 0.025 },
};
type LoopId = keyof typeof LOOPS;

interface Loop {
  filter: BiquadFilterNode;
  gain: GainNode;
  pan: StereoPannerNode;
}

export class Ambience {
  private readonly noise = new Perlin(808);
  private buffer: AudioBuffer | null = null;
  private readonly master: GainNode;
  private readonly loops = new Map<LoopId, Loop>();
  private time = 0;
  private on = false;
  private popWait = 0;

  /** `output`: o canal de efeitos, que já obedece aos volumes do jogador. */
  constructor(
    private readonly ctx: BaseAudioContext,
    output: AudioNode,
  ) {
    this.master = ctx.createGain();
    this.master.gain.value = 0.0001;
    this.master.connect(output);
  }

  /** Liga aos poucos enquanto se joga (e no acampamento); desliga na pausa. */
  setOn(on: boolean): void {
    if (on === this.on) return;
    this.on = on;
    const t = this.ctx.currentTime;
    this.master.gain.cancelScheduledValues(t);
    this.master.gain.setTargetAtTime(on ? 1 : 0.0001, t, on ? 0.8 : 0.25);
  }

  /** A cada quadro: o volume, o lado e o timbre de cada camada contínua. */
  update(dt: number, h: Hearing, s: AmbientSense): void {
    if (!this.running()) return;
    this.time += dt;
    const n = (k: number, speed: number): number => this.noise.noise1(this.time * speed + k * 17.3);

    // Riacho: um murmúrio que borbulha (o filtro passeia rápido) e uma cascatinha mais aguda
    this.set('stream', s.stream, h, 0.75 + 0.25 * n(1, 1.7), 700 + 380 * n(2, 3.1), 'bandpass', 0.9);
    this.set('cascade', s.cascade, h, 0.8 + 0.2 * n(3, 4.3), 2100 + 500 * n(4, 5.7), 'bandpass', 0.6);
    // Mar: ondas de ~7 s (com variação), o filtro abre quando a onda quebra
    const swell = Math.pow(Math.max(0, Math.sin((this.time / 7) * Math.PI * 2 + 2 * n(5, 0.08))), 2.2);
    this.set('sea', s.sea, h, 0.25 + 0.75 * swell, 280 + 1100 * swell, 'lowpass', 0.5);
    // Lago: marolas curtas e mansas na margem
    const lap = Math.max(0, Math.sin(this.time * 2.1 + 3 * n(6, 0.3)));
    this.set('lake', s.lake, h, 0.2 + 0.8 * lap * lap, 380 + 220 * lap, 'lowpass', 0.6);
    // Lanterna acesa: um sopro baixo de chama, e estalos de vez em quando
    this.set('lantern', s.lantern, h, 0.8 + 0.2 * n(7, 6), 900, 'bandpass', 0.4);
    if (s.lantern && s.lantern.d < LOOPS.lantern.max) {
      this.popWait -= dt;
      if (this.popWait <= 0) {
        this.popWait = 0.25 + Math.random() * 1.1;
        this.shot('pop', s.lantern.x, s.lantern.z, h, s.lantern.d);
      }
    }
  }

  /** Um som de um instante, em (x, z), a `d` m de quem ouve. `vary`: altura (1 = a de sempre). */
  shot(kind: AmbientShot, x: number, z: number, h: Hearing, d: number, vary = 1): void {
    if (!this.running()) return;
    const spec = SHOTS[kind];
    const v = spec.volume * falloff(d, spec.ref, spec.max);
    if (v < 0.002) return;
    const t = this.ctx.currentTime + 0.005;
    const pan = this.ctx.createStereoPanner();
    pan.pan.value = panOf(h, x, z);
    pan.connect(this.master);
    const r = (0.92 + Math.random() * 0.16) * vary;
    switch (kind) {
      case 'broom':
        return this.burst(pan, t, 0.32, 'bandpass', 2600 * r, 1500 * r, v, 1.2, 0.08);
      case 'hoe':
        this.thump(pan, t, 140 * r, 60, 0.12, v);
        return this.burst(pan, t, 0.16, 'lowpass', 1400 * r, 400, v * 0.8, 0.7, 0.005);
      case 'pulley': {
        // Rangido de madeira: um tom que oscila depressa, abafado
        const osc = this.ctx.createOscillator();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(420 * r, t);
        osc.frequency.linearRampToValueAtTime(520 * r, t + 0.22);
        const f = this.ctx.createBiquadFilter();
        f.type = 'bandpass';
        f.frequency.value = 900 * r;
        f.Q.value = 3;
        const g = this.envelope(t, 0.26, v * 0.6, 0.03);
        osc.connect(f).connect(g).connect(pan);
        osc.start(t);
        osc.stop(t + 0.3);
        return;
      }
      case 'bucket':
        this.burst(pan, t, 0.5, 'bandpass', 1300 * r, 380, v, 0.8, 0.02);
        return this.thump(pan, t, 180 * r, 90, 0.14, v * 0.5);
      case 'bale':
        this.thump(pan, t, 110 * r, 45, 0.18, v);
        return this.burst(pan, t, 0.22, 'lowpass', 900 * r, 250, v * 0.7, 0.7, 0.005);
      case 'rustle':
        return this.burst(pan, t, 0.45, 'highpass', 3200 * r, 2400, v, 0.7, 0.12);
      case 'net':
        return this.burst(pan, t, 0.2, 'bandpass', 1800 * r, 1200, v, 2, 0.05);
      case 'step':
        return this.burst(pan, t, 0.08, 'lowpass', 800 * r, 300, v, 0.7, 0.005);
      case 'paddle':
        this.burst(pan, t, 0.28, 'bandpass', 1100 * r, 500, v, 0.8, 0.02);
        return this.thump(pan, t, 120, 70, 0.1, v * 0.4);
      case 'pop':
        return this.burst(pan, t, 0.04, 'bandpass', 2600 * r, 1800, v, 1.5, 0.002);
      case 'bell':
        return this.bell(pan, t, v);
      case 'tideBell':
        return this.bell(pan, t, v, 228, 0.45);
      case 'sunkenBell':
        return this.sunkenBell(pan, t, v, r);
    }
  }

  // ---------- síntese ----------

  /**
   * Um sino de bronze: o golpe de madeira e as parciais desafinadas que somem devagar. `base`: o tom
   * (Hz; o do templo é grave); `ring`: quanto dura (1 = o do templo).
   */
  private bell(out: AudioNode, t: number, v: number, base = 96, ring = 1): void {
    this.thump(out, t, 160 * (base / 96) ** 0.5, 70, 0.25, v * 0.6);
    for (const [ratio, decay, share] of [[1, 9, 1], [2.32, 6, 0.5], [3.86, 4, 0.3], [5.3, 2.5, 0.18], [0.5, 10, 0.4]] as const) {
      const osc = this.ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.value = base * ratio;
      // Um leve batimento: dois tons quase iguais
      const beat = this.ctx.createOscillator();
      beat.type = 'sine';
      beat.frequency.value = base * ratio + 0.7;
      const g = this.envelope(t, decay * ring, v * share * 0.5, 0.01);
      osc.connect(g);
      beat.connect(g);
      g.connect(out);
      osc.start(t);
      beat.start(t);
      osc.stop(t + decay * ring + 0.1);
      beat.stop(t + decay * ring + 0.1);
    }
  }

  /**
   * O sino debaixo d'água: o mesmo bronze, mais grave e mais longo, passado por um passa-baixas
   * (~500 Hz: a água come o brilho) e com um tremor lento no volume, como a onda que ele levanta.
   */
  private sunkenBell(out: AudioNode, t: number, v: number, pitch: number): void {
    const muffle = this.ctx.createBiquadFilter();
    muffle.type = 'lowpass';
    muffle.frequency.value = 500;
    muffle.Q.value = 0.9;
    const tremor = this.ctx.createGain();
    tremor.gain.value = 0.8;
    const lfo = this.ctx.createOscillator();
    lfo.type = 'sine';
    lfo.frequency.value = 1.3;
    const depth = this.ctx.createGain();
    depth.gain.value = 0.2;
    lfo.connect(depth).connect(tremor.gain);
    muffle.connect(tremor).connect(out);
    this.bell(muffle, t, v, 68 * pitch, 1.25);
    lfo.start(t);
    lfo.stop(t + 14);
  }

  /** Liga, ajusta e (longe) silencia uma camada contínua. */
  private set(id: LoopId, spot: Spot | null, h: Hearing, level: number, freq: number, type: BiquadFilterType, q: number): void {
    const spec = LOOPS[id];
    const v = spot ? spec.volume * falloff(spot.d, spec.ref, spec.max) * level : 0;
    let loop = this.loops.get(id);
    if (!loop && v < 0.001) return;
    if (!loop) loop = this.makeLoop(id, type, q);
    const t = this.ctx.currentTime;
    loop.gain.gain.setTargetAtTime(Math.max(0.0001, v), t, 0.12);
    loop.filter.frequency.setTargetAtTime(freq, t, 0.08);
    loop.pan.pan.setTargetAtTime(spot ? panOf(h, spot.x, spot.z) : 0, t, 0.2);
  }

  private makeLoop(id: LoopId, type: BiquadFilterType, q: number): Loop {
    const source = this.ctx.createBufferSource();
    source.buffer = this.noiseBuffer();
    source.loop = true;
    const filter = this.ctx.createBiquadFilter();
    filter.type = type;
    filter.Q.value = q;
    const gain = this.ctx.createGain();
    gain.gain.value = 0.0001;
    const pan = this.ctx.createStereoPanner();
    source.connect(filter).connect(gain).connect(pan).connect(this.master);
    source.start(this.ctx.currentTime, Math.random() * 1.5);
    const loop = { filter, gain, pan };
    this.loops.set(id, loop);
    return loop;
  }

  private envelope(t: number, duration: number, volume: number, attack: number): GainNode {
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, volume), t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + duration);
    return g;
  }

  private burst(out: AudioNode, t: number, duration: number, type: BiquadFilterType, from: number, to: number, volume: number, q: number, attack: number): void {
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer();
    const f = this.ctx.createBiquadFilter();
    f.type = type;
    f.Q.value = q;
    f.frequency.setValueAtTime(from, t);
    f.frequency.exponentialRampToValueAtTime(to, t + duration);
    src.connect(f).connect(this.envelope(t, duration, volume, attack)).connect(out);
    src.start(t, Math.random() * 1.5, duration + 0.02);
  }

  private thump(out: AudioNode, t: number, from: number, to: number, duration: number, volume: number): void {
    const osc = this.ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(from, t);
    osc.frequency.exponentialRampToValueAtTime(to, t + duration);
    osc.connect(this.envelope(t, duration, volume, 0.004)).connect(out);
    osc.start(t);
    osc.stop(t + duration + 0.02);
  }

  /** Com o áudio travado pelo navegador (antes do primeiro clique), nada é agendado. */
  private running(): boolean {
    return !(typeof AudioContext !== 'undefined' && this.ctx instanceof AudioContext && this.ctx.state !== 'running');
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
