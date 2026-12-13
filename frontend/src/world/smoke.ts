import { smokeConfig as cfg } from '../data/config';

/**
 * Uma nuvem de fumaça: o centro no chão (y é a base), o raio de agora (m), quanto já durou e quanto
 * dura (s). `density` (0 a 1) é quanto ela já engrossou e ainda não se desfez (o desenho segue);
 * `height` é até onde ela sobe acima da base.
 */
export interface SmokeCloud {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly radius: number;
  readonly age: number;
  readonly life: number;
  readonly density: number;
  readonly height: number;
}

/** Quem corta a visão (a furtividade pergunta; world/stealth.ts). */
export interface SightBlocker {
  /** O segmento de (ax, ay, az) até (bx, by, bz) passa por dentro de alguma nuvem? */
  blocks(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean;
  /** O ponto está dentro de alguma nuvem (quem está lá dentro fica escondido)? */
  inside(x: number, y: number, z: number): boolean;
}

/** Uma nuvem por dentro: o raio e a densidade saem da idade a cada passo. */
class Cloud implements SmokeCloud {
  radius = 0;
  age = 0;
  density = 0;
  readonly life = cfg.life;
  readonly height = cfg.height;

  constructor(
    readonly x: number,
    readonly y: number,
    readonly z: number,
  ) {
    this.shape();
  }

  /** Já engrossou o bastante para tapar a visão, e ainda não acabou. */
  get solid(): boolean {
    return this.age >= cfg.thicken && this.age < this.life && this.radius > 0;
  }

  advance(dt: number): void {
    this.age += dt;
    this.shape();
  }

  /**
   * Cresce depressa até o raio cheio (sai rápido e freia) e, nos últimos `fade` s, encolhe até
   * `fadeRadius` do raio enquanto afina até sumir.
   */
  private shape(): void {
    const g = 1 - (1 - Math.min(1, this.age / cfg.grow)) ** 3;
    const k = clamp01((this.age - (this.life - cfg.fade)) / cfg.fade);
    this.radius = cfg.radius * (cfg.startRadius + (1 - cfg.startRadius) * g) * (1 - (1 - cfg.fadeRadius) * k);
    const thick = clamp01(this.age / Math.max(1e-3, cfg.thicken));
    this.density = this.age >= this.life ? 0 : thick * (1 - k * k * (3 - 2 * k));
  }
}

/**
 * As nuvens da bomba de fumaça (docs/design/mechanics.md, Itens): estoura, cresce, dura e se
 * desfaz; nenhuma visão a atravessa e quem está dentro fica escondido.
 *
 * Cada nuvem é um volume baixo e largo: um cilindro em pé do chão (um pouco abaixo dele, `below`)
 * até `height` m, com o raio de agora. A linha de visão é cortada se o segmento passa por dentro de
 * qualquer parte dele, de fora para dentro, de dentro para fora ou de um lado ao outro: quem está
 * lá dentro também não enxerga o lado de fora. Nos primeiros `thicken` s a nuvem ainda não tapa
 * nada (quem olha vê o estouro: as testemunhas).
 */
export class SmokeField implements SightBlocker {
  private readonly list: Cloud[] = [];
  private bursts: { x: number; y: number; z: number }[] = [];

  get clouds(): readonly SmokeCloud[] {
    return this.list;
  }

  /** Estoura uma nuvem em `at` (no chão: a nuvem sobe dali). Com nuvens demais, some a mais velha. */
  burst(at: { readonly x: number; readonly y: number; readonly z: number }): void {
    if (this.list.length >= cfg.maxClouds) this.list.shift();
    this.list.push(new Cloud(at.x, at.y, at.z));
    this.bursts.push({ x: at.x, y: at.y, z: at.z });
  }

  /** As nuvens que estouraram desde a última leitura (para as testemunhas e o som). */
  takeBursts(): { x: number; y: number; z: number }[] {
    const out = this.bursts;
    this.bursts = [];
    return out;
  }

  fixedUpdate(dt: number): void {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const c = this.list[i];
      c.advance(dt);
      if (c.age >= c.life) this.list.splice(i, 1);
    }
  }

  blocks(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean {
    for (const c of this.list) if (c.solid && segmentHitsCylinder(ax, ay, az, bx, by, bz, c.x, c.z, c.radius, c.y - cfg.below, c.y + c.height)) return true;
    return false;
  }

  inside(x: number, y: number, z: number): boolean {
    for (const c of this.list) {
      if (!c.solid || y < c.y - cfg.below || y > c.y + c.height) continue;
      const dx = x - c.x;
      const dz = z - c.z;
      if (dx * dx + dz * dz <= c.radius * c.radius) return true;
    }
    return false;
  }

  /** Some com tudo (troca de mapa). */
  clear(): void {
    this.list.length = 0;
    this.bursts = [];
  }
}

/**
 * O segmento A→B encosta no cilindro em pé de centro (cx, cz), raio `r`, de `y0` a `y1`? Recorta o
 * segmento na faixa de altura e, no trecho que sobra, resolve a distância ao eixo no plano.
 */
export function segmentHitsCylinder(
  ax: number,
  ay: number,
  az: number,
  bx: number,
  by: number,
  bz: number,
  cx: number,
  cz: number,
  r: number,
  y0: number,
  y1: number,
): boolean {
  let t0 = 0;
  let t1 = 1;
  // A faixa de altura
  const dy = by - ay;
  if (Math.abs(dy) < 1e-9) {
    if (ay < y0 || ay > y1) return false;
  } else {
    let ta = (y0 - ay) / dy;
    let tb = (y1 - ay) / dy;
    if (ta > tb) [ta, tb] = [tb, ta];
    t0 = Math.max(t0, ta);
    t1 = Math.min(t1, tb);
    if (t0 > t1) return false;
  }
  // O círculo no plano: |P(t) − C|² ≤ r², com P(t) = A + t·(B − A)
  const dx = bx - ax;
  const dz = bz - az;
  const fx = ax - cx;
  const fz = az - cz;
  const a = dx * dx + dz * dz;
  const c = fx * fx + fz * fz - r * r;
  if (a < 1e-12) return c <= 0;
  const b = 2 * (fx * dx + fz * dz);
  const disc = b * b - 4 * a * c;
  if (disc < 0) return false;
  const root = Math.sqrt(disc);
  const e0 = (-b - root) / (2 * a);
  const e1 = (-b + root) / (2 * a);
  return Math.max(t0, e0) <= Math.min(t1, e1);
}

function clamp01(v: number): number {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}
