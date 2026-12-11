import type { HeightFn } from './terrain';

/**
 * Riacho em degraus: um canal cavado no relevo ao longo de uma linha de pontos, que desce em poços
 * de água parada separados por soleiras de pedra (como os canais de irrigação das vilas japonesas).
 * Cada poço é uma água de nível fixo, como o lago; a última parte, rente à praia, é o próprio mar
 * entrando pela foz.
 *
 * O nível de cada poço sai do relevo: fica sempre abaixo da margem mais baixa do trecho, então a
 * água nunca transborda do canal.
 */
export interface StreamDef {
  /** Linha do meio do canal, de montante (de onde a água vem) para jusante. Pontos (x, z). */
  points: readonly (readonly [number, number])[];
  /** Meia largura do canal na borda de cima (m). As pontes vencem até 2 × isto. */
  halfWidth: number;
  /** Meia largura do fundo chato (m). Entre ela e `halfWidth`, o barranco. */
  floorHalfWidth: number;
  /** Fundura da água nos poços (m). */
  depth: number;
  /** Quanto a margem fica acima da água, no mínimo (m). */
  freeboard: number;
  /** Comprimento de cada poço (m), mínimo e máximo, e da soleira no fim dele (no máximo). */
  minPoolLength: number;
  poolLength: number;
  sill: number;
  /** Quanto cada poço fica abaixo do anterior, no mínimo (m). */
  minDrop: number;
  /**
   * Açude na saída de um lago: até `until` metros do começo, o fundo fica em `level` (acima da água
   * do lago, para ela não escoar). Sem isto, o riacho começa no primeiro poço.
   */
  weir?: { until: number; level: number };
  /**
   * Abaixo deste nível os poços acabam: dali para baixo o riacho é uma vala rasa na areia, que
   * acompanha o chão até o mar (e o mar entra por ela onde o fundo fica abaixo de `seaLevel`).
   */
  mouthBelow: number;
  seaLevel: number;
}

/** Um poço do riacho: de `from` a `to` metros ao longo do canal, com a água em `level`. */
export interface StreamPool {
  from: number;
  to: number;
  level: number;
  /** Um ponto no meio do poço, de onde a água se espalha (ver Terrain.flood). */
  source: { x: number; z: number };
}

export interface Stream {
  /** O relevo com o canal cavado. */
  heightAt: HeightFn;
  pools: StreamPool[];
  /** Comprimento do canal (m). */
  length: number;
  /** Onde começa a foz (m ao longo do canal); dali em diante a água é a do mar. */
  mouthFrom: number;
  /** Ponto do canal mais perto de (x, z): `s` ao longo dele e `d` de lado. */
  nearest(x: number, z: number): { s: number; d: number };
  /** O poço em que (x, z) fica, ou -1 fora do canal (ou na foz). */
  poolAt(x: number, z: number): number;
  /** Ponto da linha do meio a `s` metros do começo. */
  pointAt(s: number): { x: number; z: number };
}

/** Cava o riacho em `ground` (o relevo sem ele). */
export function buildStream(def: StreamDef, ground: HeightFn): Stream {
  const pts = def.points;
  const starts: number[] = [0];
  for (let i = 0; i + 1 < pts.length; i++) starts.push(starts[i] + Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]));
  const length = starts[starts.length - 1];

  const nearest = (x: number, z: number): { s: number; d: number } => {
    let best = { s: 0, d: Infinity };
    for (let i = 0; i + 1 < pts.length; i++) {
      const [ax, az] = pts[i];
      const dx = pts[i + 1][0] - ax;
      const dz = pts[i + 1][1] - az;
      const len2 = dx * dx + dz * dz;
      const t = len2 === 0 ? 0 : Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / len2));
      const d = Math.hypot(x - ax - dx * t, z - az - dz * t);
      if (d < best.d) best = { s: starts[i] + t * Math.sqrt(len2), d };
    }
    return best;
  };

  const pointAt = (s: number): { x: number; z: number } => {
    const at = Math.min(Math.max(s, 0), length);
    let i = 0;
    while (i + 2 < starts.length && starts[i + 1] < at) i++;
    const seg = starts[i + 1] - starts[i];
    const t = seg === 0 ? 0 : (at - starts[i]) / seg;
    return { x: pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, z: pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t };
  };

  /** A margem mais baixa, de um lado ou do outro, a `s` metros do começo. */
  const bankAt = (s: number): number => {
    const ahead = pointAt(s + 0.5);
    const behind = pointAt(s - 0.5);
    const len = Math.hypot(ahead.x - behind.x, ahead.z - behind.z) || 1;
    const nx = -(ahead.z - behind.z) / len;
    const nz = (ahead.x - behind.x) / len;
    const p = pointAt(s);
    let low = Infinity;
    for (const side of [-1, 1]) {
      for (const k of [1, 1.4]) {
        const r = side * (def.halfWidth * k + 0.5);
        low = Math.min(low, ground(p.x + nx * r, p.z + nz * r));
      }
    }
    return low;
  };

  // Os poços, de cima para baixo: cada um abaixo da margem mais baixa do seu trecho e do anterior
  const pools: StreamPool[] = [];
  let previous = def.weir ? def.weir.level : Infinity;
  let s = def.weir?.until ?? 0;
  let mouthFrom = length;
  while (s < length - 1) {
    // O nível sai da margem mais baixa logo à frente; o poço vai até onde a margem ainda o segura
    // (até `poolLength`). Onde o chão desce depressa, os poços ficam curtos e os degraus, seguidos
    let end = Math.min(length, s + def.minPoolLength);
    let bank = Infinity;
    for (let t = s; t <= end; t += 0.5) bank = Math.min(bank, bankAt(t));
    const level = Math.min(bank - def.freeboard, previous - def.minDrop);
    if (level < def.mouthBelow) {
      mouthFrom = s;
      break;
    }
    const longest = Math.min(length, s + def.poolLength);
    while (end + 0.5 <= longest && bankAt(end + 0.5) - def.freeboard >= level) end += 0.5;
    pools.push({ from: s, to: end, level, source: pointAt((s + end - sillOf(s, end)) / 2) });
    previous = level;
    s = end;
  }

  /** Num poço curto a soleira encolhe, para sobrar água. */
  function sillOf(from: number, to: number): number {
    return Math.min(def.sill, (to - from) * 0.35);
  }

  /** Altura do fundo do canal a `s` metros do começo. */
  const bedAt = (at: number): number => {
    if (def.weir && at < def.weir.until) return def.weir.level;
    if (at >= mouthFrom) {
      // Vala da foz: um pouco abaixo do chão, sem subir acima da última soleira
      const p = pointAt(at);
      const last = pools.length ? pools[pools.length - 1].level + 0.08 : Infinity;
      return Math.max(def.seaLevel - def.depth, Math.min(ground(p.x, p.z) - def.depth - 0.15, last));
    }
    const pool = pools.find((p) => at < p.to) ?? pools[pools.length - 1];
    // A soleira no fim do poço segura a água; o poço seguinte começa logo abaixo dela
    return at >= pool.to - sillOf(pool.from, pool.to) ? pool.level + 0.08 : pool.level - def.depth;
  };

  const heightAt: HeightFn = (x, z) => {
    const h = ground(x, z);
    const { s: at, d } = nearest(x, z);
    if (d >= def.halfWidth) return h;
    const bed = bedAt(at);
    if (h <= bed) return h;
    // Pontas do canal: ele se abre no lago e no mar, sem parede no fim
    const t = smoothstep(def.floorHalfWidth, def.halfWidth, d);
    return bed + (h - bed) * t;
  };

  const poolAt = (x: number, z: number): number => {
    const { s: at, d } = nearest(x, z);
    if (d > def.halfWidth + 1 || at >= mouthFrom) return -1;
    return pools.findIndex((p) => at >= p.from && at < p.to);
  };

  return { heightAt, pools, length, mouthFrom, nearest, poolAt, pointAt };
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}
