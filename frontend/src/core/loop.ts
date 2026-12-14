/**
 * A escala do tempo do mundo: a câmera lenta da esquiva perfeita (combat/defense.ts). Fica em
 * `scale` por `hold` s reais e volta a 1 numa rampa suave de `ease` s reais. Conta em tempo real
 * (o relógio dela não pode andar na própria câmera lenta, senão demorava o triplo).
 */
export class TimeWarp {
  private low = 1;
  private hold = 0;
  private ease = 0;
  /** Segundos reais desde o começo da câmera lenta; Infinity sem nenhuma. */
  private t = Infinity;

  /** A escala agora (1 = tempo normal). */
  get scale(): number {
    if (this.t < this.hold) return this.low;
    const back = this.t - this.hold;
    if (back >= this.ease) return 1;
    // Volta em smoothstep: sem tranco nem na saída do lento nem na chegada ao normal
    const k = back / this.ease;
    return this.low + (1 - this.low) * k * k * (3 - 2 * k);
  }

  /** Em câmera lenta (ou voltando dela). */
  get active(): boolean {
    return this.scale < 1;
  }

  /**
   * Começa uma câmera lenta. Uma nova por cima de outra em curso fica com a mais lenta das duas
   * escalas e recomeça a contar (duas esquivas seguidas não aceleram no meio da segunda).
   */
  slow(scale: number, hold: number, ease: number): void {
    this.low = Math.max(0.01, Math.min(scale, this.scale));
    this.hold = Math.max(0, hold);
    this.ease = Math.max(0, ease);
    this.t = 0;
  }

  /** Um quadro de `realDt` s reais. Devolve a escala para este quadro. */
  update(realDt: number): number {
    const s = this.scale;
    this.t += realDt;
    return s;
  }

  /** Volta ao tempo normal na hora (troca de mapa, renascer, título). */
  reset(): void {
    this.t = Infinity;
    this.low = 1;
  }
}

export interface LoopOptions {
  /** A câmera lenta (escala o tempo do mundo). Sem ela, uma própria. */
  warp?: TimeWarp;
  /** O mundo está parado (pausa): a câmera lenta espera, sem gastar o tempo dela. */
  frozen?: () => boolean;
}

/**
 * Loop com passo fixo: a lógica/física roda sempre em `step` segundos,
 * a renderização roda a cada frame e recebe `alpha` para interpolar.
 *
 * Com a câmera lenta (`warp`), a física acumula o quadro × escala (menos passos por quadro) e o
 * render recebe `frameDt` já escalado (animação, partículas, mundo); `realDt` é o tempo de verdade,
 * para o que não desacelera (áudio, menus, HUD). O `beforeUpdate` (input, câmera) é sempre real.
 */
export class Loop {
  readonly warp: TimeWarp;
  private acc = 0;
  private last = 0;
  private running = false;
  private readonly frozen: () => boolean;

  constructor(
    private readonly step: number,
    private readonly update: (dt: number) => void,
    private readonly render: (alpha: number, frameDt: number, realDt: number) => void,
    /** Roda uma vez por frame, antes dos passos fixos (ex.: ler o input, para ele valer já neste frame). */
    private readonly beforeUpdate: (frameDt: number) => void = () => {},
    options: LoopOptions = {},
  ) {
    this.warp = options.warp ?? new TimeWarp();
    this.frozen = options.frozen ?? (() => false);
  }

  start(): void {
    this.running = true;
    this.last = performance.now();
    requestAnimationFrame(this.tick);
  }

  stop(): void {
    this.running = false;
  }

  /** Um quadro de `realDt` s (o `tick` chama; os testes também, sem requestAnimationFrame). */
  frame(realDt: number): void {
    // Pausado, a câmera lenta não anda: volta-se ao jogo no mesmo ponto dela
    const scale = this.frozen() ? this.warp.scale : this.warp.update(realDt);
    const frameDt = realDt * scale;
    this.acc += frameDt;
    this.beforeUpdate(realDt);
    while (this.acc >= this.step) {
      this.update(this.step);
      this.acc -= this.step;
    }
    this.render(this.acc / this.step, frameDt, realDt);
  }

  private tick = (now: number): void => {
    if (!this.running) return;
    // Limita o delta para não entrar em "espiral da morte" após a aba ficar em segundo plano
    const realDt = Math.min((now - this.last) / 1000, 0.25);
    this.last = now;
    this.frame(realDt);
    requestAnimationFrame(this.tick);
  };
}
