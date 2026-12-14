import type { WaterBody } from './maps/map-definition';

/** O que vai no save: o nível pedido (m) de cada água controlada, por `mapa/id`. */
export type WaterLevelsState = Record<string, number>;

/** Uma água controlada: onde está, para onde vai e quanto leva. */
interface Controlled {
  id: string;
  min: number;
  max: number;
  start: number;
  level: number;
  target: number;
  from: number;
  /** Segundos para ir de `from` a `target`; 0 = já chegou. */
  rush: number;
  t: number;
  /** Fora do save (`control.transient`): sempre volta do `start`. */
  transient: boolean;
}

const smooth = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

/**
 * Os níveis das águas que o jogador (ou o chefe) controla num mapa: sinos de comporta, comportas,
 * o salão que enche. Cada água com `control` (map-definition.ts) tem um nível agora e um pedido;
 * `target` faz a água correr até o pedido em `seconds` segundos, com a mesma curva suave da maré.
 * Só conta: o main passa o nível ao `WorldLevel.setWaterLevel` a cada quadro.
 *
 * Um por mapa: ao trocar de mapa, o main monta outro com `forMap` e restaura o que estava salvo.
 */
export class WaterLevels {
  private readonly waters = new Map<string, Controlled>();

  constructor(
    readonly map: string,
    waters: readonly WaterBody[],
  ) {
    for (const w of waters) {
      if (!w.control) continue;
      const { id, min, max } = w.control;
      const start = clamp(w.control.start ?? w.level, min, max);
      this.waters.set(id, { id, min, max, start, level: start, target: start, from: start, rush: 0, t: 0, transient: !!w.control.transient });
    }
  }

  /** As ids das águas controladas do mapa. */
  get ids(): string[] {
    return [...this.waters.keys()];
  }

  /** O nível agora (m); NaN se a água não existe. */
  levelOf(id: string): number {
    return this.waters.get(id)?.level ?? Number.NaN;
  }

  /** O nível pedido (m), aonde a água vai parar; NaN se a água não existe. */
  targetOf(id: string): number {
    return this.waters.get(id)?.target ?? Number.NaN;
  }

  /** Ainda correndo para o pedido? */
  moving(id: string): boolean {
    const w = this.waters.get(id);
    return !!w && w.rush > 0 && w.t < w.rush;
  }

  /** Os limites da água (m). */
  range(id: string): { min: number; max: number } | null {
    const w = this.waters.get(id);
    return w ? { min: w.min, max: w.max } : null;
  }

  /** Pede um nível (preso entre os limites): a água corre até ele em `seconds` (0 = na hora). */
  target(id: string, level: number, seconds = 6): void {
    const w = this.waters.get(id);
    if (!w) return;
    w.from = w.level;
    w.target = clamp(level, w.min, w.max);
    w.rush = Math.max(0, seconds);
    w.t = 0;
    if (w.rush === 0) w.level = w.target;
  }

  /** Põe a água no nível de uma vez, sem correr. */
  set(id: string, level: number): void {
    this.target(id, level, 0);
  }

  /** Volta tudo ao nível do começo (jogo novo). */
  reset(): void {
    for (const w of this.waters.values()) this.set(w.id, w.start);
  }

  /** Avança o tempo. Devolve as ids que chegaram ao pedido neste passo. */
  update(dt: number): string[] {
    const arrived: string[] = [];
    for (const w of this.waters.values()) {
      if (w.rush <= 0 || w.t >= w.rush) continue;
      w.t = Math.min(w.rush, w.t + dt);
      w.level = w.from + (w.target - w.from) * smooth(w.t / w.rush);
      if (w.t >= w.rush) {
        w.level = w.target;
        arrived.push(w.id);
      }
    }
    return arrived;
  }

  /**
   * Para o save: os pedidos deste mapa, somados aos de outros mapas que já estavam no save
   * (`others`), por `mapa/id`. Uma água correndo vai como se já tivesse chegado. As `transient` (o
   * salão do chefe) não vão.
   */
  snapshot(others: WaterLevelsState = {}): WaterLevelsState {
    const out: WaterLevelsState = {};
    for (const [key, v] of Object.entries(others)) if (!key.startsWith(`${this.map}/`)) out[key] = v;
    for (const w of this.waters.values()) if (!w.transient) out[`${this.map}/${w.id}`] = w.target;
    return out;
  }

  /**
   * Do save: põe cada água deste mapa no nível salvo (sem correr). O que não está no save fica, e as
   * `transient` ignoram o save (um save antigo ainda pode trazer o salão cheio).
   */
  restore(state: WaterLevelsState | null | undefined): void {
    if (!state) return;
    for (const w of this.waters.values()) {
      if (w.transient) continue;
      const v = state[`${this.map}/${w.id}`];
      if (typeof v === 'number' && Number.isFinite(v)) this.set(w.id, v);
    }
  }
}

/** Lê o pedaço do save: só pares `mapa/id` → número finito (até 64 deles). */
export function sanitizeWaterLevels(raw: unknown): WaterLevelsState | null {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) return null;
  const out: WaterLevelsState = {};
  let n = 0;
  for (const [key, v] of Object.entries(raw as Record<string, unknown>)) {
    if (n >= 64) break;
    if (typeof v !== 'number' || !Number.isFinite(v) || Math.abs(v) > 1000 || key.length > 64 || !key.includes('/')) continue;
    out[key] = v;
    n++;
  }
  return n > 0 ? out : null;
}

function clamp(v: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, v));
}
