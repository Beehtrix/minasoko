import { Perlin } from './noise';

/**
 * Os sons do lugar, sintetizados com Web Audio (nenhum arquivo): a água (o riacho correndo e as
 * cascatinhas nas soleiras, as ondas do mar, as marolas do lago, o Mogu nadando), o trabalho dos
 * aldeões, os sinais do lugar (o sino do templo, o crepitar das lanternas acesas) e os bichos e a
 * mata (os pássaros, as cigarras, o bambuzal no vento, os sapos e o lodo do Alagado).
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
  /** Outros pontos da beira do mar, ao longo dela (soundscape.ts `shoreSpots`, sem o `sea`): a onda quebra em vários lugares. */
  seaAlong?: readonly Spot[];
  lake: Spot | null;
  lantern: Spot | null;
  // --- bichos e mata (fase 8) ---
  /** Quanto de cigarra (0 a 1): de dia, mais com mata; nada nas dungeons nem no crepúsculo. */
  cicadas?: number;
  /** O bambuzal mais perto (`bambooSpot`). */
  bamboo?: Spot | null;
  /** O vento agora, de 0 a 1 (GameSounds.windGust): balança o bambuzal. */
  wind?: number;
  /** Quanto de terra alagada em volta (`wetlandAmount`, 0 a 1): os sapos e o lodo. */
  marsh?: number;
}

/** Os sons de um instante só, tocados num ponto do mundo. */
export type AmbientShot =
  | 'broom'
  | 'hoe'
  | 'pulley'
  | 'bucket'
  | 'bale'
  | 'rustle'
  | 'net'
  | 'step'
  | 'paddle'
  | 'bell'
  | 'tideBell'
  | 'sunkenBell'
  | 'pop'
  // bichos e mata (fase 8)
  | 'crow'
  | 'sparrow'
  | 'kite'
  | 'heron'
  | 'flutter'
  | 'knock'
  | 'frog'
  | 'bubble';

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
  // --- bichos e mata (fase 8) ---
  // O corvo se ouve de longe; o pardal só de perto, baixinho; o milhafre vem do céu, de muito longe
  crow: { ref: 5, max: 70, volume: 0.1 },
  sparrow: { ref: 2, max: 22, volume: 0.03 },
  kite: { ref: 30, max: 240, volume: 0.026 },
  heron: { ref: 4, max: 50, volume: 0.06 },
  // O bando levantando voo: as asas batendo
  flutter: { ref: 2, max: 24, volume: 0.12 },
  // Colmos de bambu batendo um no outro com o vento
  knock: { ref: 3, max: 26, volume: 0.05 },
  frog: { ref: 3, max: 30, volume: 0.09 },
  bubble: { ref: 1.5, max: 12, volume: 0.04 },
};

/** As camadas contínuas: até onde se ouvem e o volume cheio. */
const LOOPS = {
  stream: { ref: 2, max: 24, volume: 0.1 },
  cascade: { ref: 1, max: 12, volume: 0.07 },
  sea: { ref: 6, max: 70, volume: 0.16 },
  lake: { ref: 2, max: 18, volume: 0.05 },
  lantern: { ref: 0.6, max: 6, volume: 0.025 },
  // --- bichos e mata (fase 8): as cigarras e o lodo não têm lugar (estão em volta, d = 0) ---
  cicadas: { ref: 0, max: 1, volume: 0.04 },
  // As folhas do bambu são um chiado largo: baixo, para ficar abaixo do riacho mesmo na rajada
  bamboo: { ref: 4, max: 24, volume: 0.024 },
  // O lodo é grave (o ouvido pega pouco ali): mais volume para soar como uma cama baixinha
  marsh: { ref: 0, max: 1, volume: 0.06 },
};
type LoopId = keyof typeof LOOPS;

/**
 * O mar ao longo da beira (Parte F, fase 8): antes, o som vinha só do ponto da beira mais perto, e
 * numa praia comprida parecia uma torneira num lugar só. Agora, além dele, até `voices` pontos da
 * beira afastados (soundscape.ts `shoreSpots`, ~16 m entre eles), cada um com `share` do volume e a
 * onda atrasada `lag` de ciclo em relação à anterior: a quebra corre pela praia.
 */
export const SEA_ALONG = { voices: 2, share: 0.7, lag: 0.18 };

/**
 * A onda do mar de 0 a 1 (quebrando em 1): ~7 s, com a variação lenta `drift` (Perlin, de −1 a 1).
 * `voice`: 0 é o ponto mais perto; os outros vêm atrasados `SEA_ALONG.lag` de ciclo cada um.
 */
export function seaSwell(time: number, voice: number, drift: number): number {
  return Math.pow(Math.max(0, Math.sin((time / 7) * Math.PI * 2 + 2 * drift - voice * SEA_ALONG.lag * Math.PI * 2)), 2.2);
}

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
  /** As vozes do mar ao longo da beira (Parte F). */
  private readonly seaVoices: Loop[] = [];
  private time = 0;
  private on = false;
  private popWait = 0;
  /** Bichos e mata: a espera até o próximo estalo de bambu, sapo e bolha de lodo (s). */
  private knockWait = 2;
  private frogWait = 3;
  private bubbleWait = 2;

  /** `output`: o canal de ambiente, que já obedece aos volumes do jogador. */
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
    const drift = n(5, 0.08);
    const swell = seaSwell(this.time, 0, drift);
    this.set('sea', s.sea, h, 0.25 + 0.75 * swell, 280 + 1100 * swell, 'lowpass', 0.5);
    this.seaAlong(s.seaAlong ?? [], h, drift);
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
    this.nature(dt, h, s, n);
  }

  // --- bichos e mata (fase 8) ---
  /**
   * As camadas da mata: as cigarras (um coro que cresce e some em ondas lentas), o bambuzal (as
   * folhas chiando com as rajadas e os colmos batendo) e a terra alagada (o lodo borbulhando baixo,
   * os sapos em volta e uma bolha de vez em quando).
   */
  private nature(dt: number, h: Hearing, s: AmbientSense, n: (k: number, speed: number) => number): void {
    const around = (amount: number): Spot | null => (amount > 0.001 ? { x: h.x, z: h.z, d: 0 } : null);
    const cicadas = Math.max(0, Math.min(1, s.cicadas ?? 0));
    this.set('cicadas', around(cicadas), h, cicadas * (0.45 + 0.55 * Math.max(0, n(8, 0.045) + 0.4)), 3900 + 300 * n(9, 0.2), 'bandpass', 3.5);
    const wind = Math.max(0, Math.min(1, s.wind ?? 0.5));
    const bamboo = s.bamboo ?? null;
    this.set('bamboo', bamboo, h, 0.15 + 0.85 * wind, 2400 + 800 * wind, 'bandpass', 0.7);
    if (bamboo && bamboo.d < LOOPS.bamboo.max) {
      // Mais rajada, mais colmos batendo: em grupinhos de dois ou três
      this.knockWait -= dt * (0.3 + wind);
      if (this.knockWait <= 0) {
        this.knockWait = Math.random() < 0.4 ? 0.12 + Math.random() * 0.2 : 1.2 + Math.random() * 3;
        const a = Math.random() * Math.PI * 2;
        const r = 2 + Math.random() * 6;
        const x = bamboo.x + Math.cos(a) * r;
        const z = bamboo.z + Math.sin(a) * r;
        this.shot('knock', x, z, h, Math.hypot(x - h.x, z - h.z), 0.8 + Math.random() * 0.5);
      }
    }
    const marsh = Math.max(0, Math.min(1, s.marsh ?? 0));
    this.set('marsh', around(marsh), h, marsh * (0.7 + 0.3 * n(10, 0.3)), 200 + 60 * n(11, 0.5), 'lowpass', 0.7);
    if (marsh > 0.05) {
      this.frogWait -= dt * marsh;
      if (this.frogWait <= 0) {
        this.frogWait = 1.5 + Math.random() * 5;
        const a = Math.random() * Math.PI * 2;
        const r = 6 + Math.random() * 18;
        this.shot('frog', h.x + Math.cos(a) * r, h.z + Math.sin(a) * r, h, r, 0.85 + Math.random() * 0.35);
      }
      this.bubbleWait -= dt * marsh;
      if (this.bubbleWait <= 0) {
        this.bubbleWait = 0.6 + Math.random() * 2.8;
        const a = Math.random() * Math.PI * 2;
        const r = 1.5 + Math.random() * 7;
        this.shot('bubble', h.x + Math.cos(a) * r, h.z + Math.sin(a) * r, h, r, 0.8 + Math.random() * 0.5);
      }
    }
  }
  // --- fim de bichos e mata ---

  // ---------- o mar ao longo da beira (Parte F, fase 8) ----------

  /**
   * As outras vozes do mar, uma por ponto da beira em `spots` (até SEA_ALONG.voices): cada uma
   * com a onda atrasada um pouco em relação à do ponto mais perto, então a quebra corre pela praia.
   * Mais baixas que a principal (estão mais longe, e são ruídos somados).
   */
  private seaAlong(spots: readonly Spot[], h: Hearing, drift: number): void {
    for (let i = 0; i < SEA_ALONG.voices; i++) {
      const spot = spots[i] ?? null;
      const spec = LOOPS.sea;
      const swell = seaSwell(this.time, i + 1, drift);
      const v = spot ? spec.volume * SEA_ALONG.share * falloff(spot.d, spec.ref, spec.max) * (0.25 + 0.75 * swell) : 0;
      let voice = this.seaVoices[i];
      if (!voice && v < 0.001) continue;
      if (!voice) voice = this.seaVoices[i] = this.seaVoice();
      const t = this.ctx.currentTime;
      voice.gain.gain.setTargetAtTime(Math.max(0.0001, v), t, 0.12);
      voice.filter.frequency.setTargetAtTime(280 + 1100 * swell, t, 0.08);
      voice.pan.pan.setTargetAtTime(spot ? panOf(h, spot.x, spot.z) : 0, t, 0.2);
    }
  }

  private seaVoice(): Loop {
    const source = this.ctx.createBufferSource();
    source.buffer = this.noiseBuffer();
    source.loop = true;
    const filter = this.ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.Q.value = 0.5;
    const gain = this.ctx.createGain();
    gain.gain.value = 0.0001;
    const pan = this.ctx.createStereoPanner();
    source.connect(filter).connect(gain).connect(pan).connect(this.master);
    // Cada voz começa num ponto diferente do ruído, para não somarem iguais
    source.start(this.ctx.currentTime, Math.random() * 1.9);
    return { filter, gain, pan };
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
      // --- bichos e mata (fase 8) ---
      case 'crow':
        return this.caw(pan, t, v, r);
      case 'sparrow': {
        // Pios miúdos: dois a quatro tons curtos que sobem, abafados no topo (nada de apito)
        const count = 2 + Math.floor(Math.random() * 3);
        for (let i = 0; i < count; i++) {
          const f = (3000 + Math.random() * 700) * r;
          this.chirp(pan, t + i * (0.07 + Math.random() * 0.05), f, f * 1.25, 0.045, v * (0.7 + Math.random() * 0.3));
        }
        return;
      }
      case 'kite':
        return this.kiteCall(pan, t, v, r);
      case 'heron':
        // "Graak": um grasnado rouco e grave
        this.voice(pan, t, 0.36, 270 * r, 195 * r, [[700, 2, 1], [1500, 3, 0.4]], v, 34);
        return this.burst(pan, t, 0.3, 'bandpass', 1200 * r, 800, v * 0.3, 1.2, 0.02);
      case 'flutter':
        // As asas: batidas de ar abafadas, cada vez mais fracas e espaçadas
        for (let i = 0; i < 7; i++) this.burst(pan, t + i * (0.055 + i * 0.006), 0.045, 'lowpass', 1300 * r, 500, v * (1 - i / 9), 0.7, 0.006);
        return;
      case 'knock':
        // Colmo oco: um toque de madeira com tom (o tubo ressoa) e um estalo curtinho
        this.thump(pan, t, 520 * r, 380 * r, 0.09, v);
        return this.burst(pan, t, 0.03, 'bandpass', 1600 * r, 1200, v * 0.5, 2.5, 0.002);
      case 'frog': {
        // "Kero kero": dois ou três coaxos, cada um uma rajada de pulsos graves
        const calls = 2 + Math.floor(Math.random() * 2);
        for (let i = 0; i < calls; i++) this.croak(pan, t + i * 0.32, v, r);
        return;
      }
      case 'bubble':
        // "Blup": um tom que sobe depressa, afogado
        return this.thump(pan, t, 140 * r, 420 * r, 0.07, v);
      // --- fim de bichos e mata ---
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

  // --- bichos e mata (fase 8): a síntese ---
  /** O corvo: dois ou três "kaa" roucos (dente de serra que cai, num filtro de vogal, tremendo). */
  private caw(out: AudioNode, t: number, v: number, r: number): void {
    const count = Math.random() < 0.35 ? 3 : 2;
    for (let i = 0; i < count; i++) {
      const at = t + i * (0.42 + Math.random() * 0.1);
      const p = r * (1 - i * 0.03);
      this.voice(out, at, 0.26, 560 * p, 430 * p, [[1050, 3, 1], [1650, 4, 0.5]], v * (1 - i * 0.12), 38);
    }
  }

  /** O milhafre: o "piii" longo que sobe e o "hyorororo" que treme descendo, lá do alto. */
  private kiteCall(out: AudioNode, t: number, v: number, r: number): void {
    const osc = this.ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(1750 * r, t);
    osc.frequency.exponentialRampToValueAtTime(2150 * r, t + 0.55);
    osc.frequency.setValueAtTime(2150 * r, t + 0.62);
    osc.frequency.exponentialRampToValueAtTime(1450 * r, t + 1.6);
    const trill = this.ctx.createOscillator();
    trill.frequency.value = 9;
    const depth = this.ctx.createGain();
    depth.gain.setValueAtTime(0, t + 0.6);
    depth.gain.linearRampToValueAtTime(110 * r, t + 0.75);
    trill.connect(depth).connect(osc.frequency);
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(v, t + 0.12);
    g.gain.setValueAtTime(v, t + 0.5);
    g.gain.linearRampToValueAtTime(v * 0.25, t + 0.62);
    g.gain.linearRampToValueAtTime(v * 0.8, t + 0.72);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 1.65);
    osc.connect(g).connect(out);
    for (const node of [osc, trill]) {
      node.start(t);
      node.stop(t + 1.7);
    }
  }

  /** Um sapo: uma rajada de pulsos graves (o papo vibrando) num filtro, como um "kero" rouco. */
  private croak(out: AudioNode, t: number, v: number, r: number): void {
    this.voice(out, t, 0.16, 210 * r, 170 * r, [[480, 3, 1], [1100, 4, 0.35]], v, 28);
  }

  /** Pio: um tom curto que desliza, com ataque rápido. */
  private chirp(out: AudioNode, t: number, from: number, to: number, duration: number, v: number): void {
    const osc = this.ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(from, t);
    osc.frequency.exponentialRampToValueAtTime(to, t + duration);
    osc.connect(this.envelope(t, duration, v, 0.004)).connect(out);
    osc.start(t);
    osc.stop(t + duration + 0.02);
  }

  /**
   * Voz de bicho: dente de serra (a garganta) que cai de `from` a `to`, por filtros nos formantes,
   * com o volume tremendo `rasp` vezes por segundo (o rouco do corvo, os pulsos do sapo).
   */
  private voice(out: AudioNode, t: number, duration: number, from: number, to: number, formants: readonly (readonly [number, number, number])[], v: number, rasp: number): void {
    const osc = this.ctx.createOscillator();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(from, t);
    osc.frequency.exponentialRampToValueAtTime(to, t + duration);
    const env = this.envelope(t, duration, v, 0.02);
    const tremble = this.ctx.createGain();
    tremble.gain.value = 0.6;
    const lfo = this.ctx.createOscillator();
    lfo.frequency.value = rasp;
    const depth = this.ctx.createGain();
    depth.gain.value = 0.4;
    lfo.connect(depth).connect(tremble.gain);
    tremble.connect(env).connect(out);
    for (const [f, q, weight] of formants) {
      const band = this.ctx.createBiquadFilter();
      band.type = 'bandpass';
      band.frequency.value = f;
      band.Q.value = q;
      const g = this.ctx.createGain();
      g.gain.value = weight * 2;
      osc.connect(band).connect(g).connect(tremble);
    }
    for (const node of [osc, lfo]) {
      node.start(t);
      node.stop(t + duration + 0.03);
    }
  }

  /**
   * O zumbido das cigarras: o volume pulsando depressa (~19 Hz, o tímpano delas), por cima do ruído
   * filtrado da camada. Devolve o nó por onde o som passa.
   */
  private buzz(): GainNode {
    const am = this.ctx.createGain();
    am.gain.value = 0.55;
    const lfo = this.ctx.createOscillator();
    lfo.type = 'triangle';
    lfo.frequency.value = 19;
    const depth = this.ctx.createGain();
    depth.gain.value = 0.45;
    lfo.connect(depth).connect(am.gain);
    lfo.start(this.ctx.currentTime);
    return am;
  }
  // --- fim de bichos e mata ---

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
    // As cigarras pulsam (fase 8): o zumbido entra entre o filtro e o volume
    if (id === 'cicadas') source.connect(filter).connect(this.buzz()).connect(gain).connect(pan).connect(this.master);
    else source.connect(filter).connect(gain).connect(pan).connect(this.master);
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

// --- bichos e mata (fase 8): onde ficam ---
/**
 * O bambuzal mais perto de (x, z), pela função do mapa (`bamboo`, 0 fora, 1 no miolo): procura em
 * volta, em dois anéis (8 e 16 m). Dentro dele, o som está em volta (d = 0); fora, no ponto achado.
 */
export function bambooSpot(bamboo: (x: number, z: number) => number, x: number, z: number): Spot | null {
  if (bamboo(x, z) > 0.2) return { x, z, d: 0 };
  let best: Spot | null = null;
  let most = 0.1;
  for (const r of [8, 16]) {
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const px = x + Math.cos(a) * r;
      const pz = z + Math.sin(a) * r;
      const v = bamboo(px, pz);
      if (v > most) {
        most = v;
        best = { x: px, z: pz, d: r };
      }
    }
    if (best) return best;
  }
  return best;
}

/**
 * Quanto de terra alagada há em volta de (x, z), de 0 a 1: num anel de 8 pontos (a `radius` m) e no
 * meio, a parte que é água rasa ou chão quase no nível do mar (o lodo). Uma beira estreita (a
 * praia, a margem do lago) não chega; o Alagado, largo, enche.
 */
export function wetlandAmount(
  x: number,
  z: number,
  groundAt: (x: number, z: number) => number,
  depthAt: (x: number, y: number, z: number) => number,
  seaLevel: number,
  radius = 18,
): number {
  let wet = 0;
  const check = (px: number, pz: number): void => {
    const y = groundAt(px, pz);
    const depth = depthAt(px, y, pz);
    if ((depth > 0.02 && depth < 1.2) || (depth <= 0.02 && Math.abs(y - seaLevel) < 0.6)) wet++;
  };
  check(x, z);
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    check(x + Math.cos(a) * radius, z + Math.sin(a) * radius);
  }
  const share = wet / 9;
  const t = Math.max(0, Math.min(1, (share - 0.4) / 0.45));
  return t * t * (3 - 2 * t);
}
