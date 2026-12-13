/**
 * Um AudioContext de mentira para os testes de som (o Node não tem Web Audio): cria os nós que os
 * sons sintetizados usam, guarda quantos foram criados e reclama do que o navegador recusaria (uma
 * rampa exponencial até zero ou um valor que não é número). Não toca nada.
 */
class FakeParam {
  value = 0;
  private check(v: number, what: string): void {
    if (!Number.isFinite(v)) throw new Error(`${what}: valor inválido ${v}`);
  }
  setValueAtTime(v: number, t: number): this {
    this.check(v, 'setValueAtTime');
    this.check(t, 'setValueAtTime (tempo)');
    this.value = v;
    return this;
  }
  linearRampToValueAtTime(v: number, t: number): this {
    this.check(v, 'linearRamp');
    this.check(t, 'linearRamp (tempo)');
    this.value = v;
    return this;
  }
  exponentialRampToValueAtTime(v: number, t: number): this {
    this.check(v, 'exponentialRamp');
    this.check(t, 'exponentialRamp (tempo)');
    // O navegador recusa rampa exponencial até zero ou valor negativo (RangeError)
    if (v <= 0) throw new Error(`exponentialRamp até ${v}`);
    this.value = v;
    return this;
  }
  setTargetAtTime(v: number, t: number, c: number): this {
    this.check(v, 'setTarget');
    this.check(t, 'setTarget (tempo)');
    this.check(c, 'setTarget (constante)');
    this.value = v;
    return this;
  }
  cancelScheduledValues(): this {
    return this;
  }
}

class FakeNode {
  readonly outputs: FakeNode[] = [];
  /** Quem liga neste nó (para conferir por qual canal um som sai). */
  readonly inputs: FakeNode[] = [];
  connect<T>(node: T): T {
    if (!node) throw new Error('connect sem destino');
    this.outputs.push(node as unknown as FakeNode);
    if (node instanceof FakeNode) node.inputs.push(this);
    return node;
  }
  disconnect(): void {
    this.outputs.length = 0;
  }
}

class FakeScheduled extends FakeNode {
  started = false;
  start(t = 0): void {
    if (!Number.isFinite(t)) throw new Error(`start em ${t}`);
    if (this.started) throw new Error('start duas vezes');
    this.started = true;
  }
  stop(t = 0): void {
    if (!Number.isFinite(t)) throw new Error(`stop em ${t}`);
  }
}

export class FakeAudioContext {
  currentTime = 0;
  readonly sampleRate = 8000;
  state: 'running' | 'suspended' = 'running';
  /** Quantos nós de cada tipo já foram criados (para conferir que algo tocou ou não). */
  readonly made = { gain: 0, osc: 0, filter: 0, source: 0, panner: 0, delay: 0 };
  readonly destination = new FakeNode();

  createGain() {
    this.made.gain++;
    return Object.assign(new FakeNode(), { gain: new FakeParam() });
  }
  createOscillator() {
    this.made.osc++;
    return Object.assign(new FakeScheduled(), { type: 'sine', frequency: new FakeParam(), detune: new FakeParam() });
  }
  createBiquadFilter() {
    this.made.filter++;
    return Object.assign(new FakeNode(), { type: 'lowpass', frequency: new FakeParam(), Q: new FakeParam(), gain: new FakeParam() });
  }
  createBufferSource() {
    this.made.source++;
    return Object.assign(new FakeScheduled(), { buffer: null as unknown, loop: false, playbackRate: new FakeParam() });
  }
  createStereoPanner() {
    this.made.panner++;
    return Object.assign(new FakeNode(), { pan: new FakeParam() });
  }
  createDelay() {
    this.made.delay++;
    return Object.assign(new FakeNode(), { delayTime: new FakeParam() });
  }
  createBuffer(_channels: number, length: number) {
    const data = new Float32Array(length);
    return { length, getChannelData: () => data };
  }

  /** Quantos nós já foram criados, somando tudo. */
  get total(): number {
    return Object.values(this.made).reduce((a, b) => a + b, 0);
  }
}

/** O contexto de mentira com o tipo que os sons esperam. */
export function fakeAudio(): { ctx: FakeAudioContext; audio: BaseAudioContext; out: AudioNode } {
  const ctx = new FakeAudioContext();
  return { ctx, audio: ctx as unknown as BaseAudioContext, out: ctx.destination as unknown as AudioNode };
}
