/**
 * Perlin noise (gradiente) 1D/2D/3D com semente, e fBm (várias camadas somadas).
 *
 * Usa um hash inteiro (sem tabela de permutação) e os 12 gradientes do "improved noise" do
 * Ken Perlin, para que a mesma função possa ser escrita em GLSL (WebGL2 tem inteiros sem sinal)
 * e a física (ex.: altura da água) bata com o que o shader desenha.
 *
 * Saída aproximada em [-1, 1].
 */
export class Perlin {
  constructor(readonly seed = 1337) {}

  noise3(x: number, y: number, z: number): number {
    const xi = Math.floor(x);
    const yi = Math.floor(y);
    const zi = Math.floor(z);
    const xf = x - xi;
    const yf = y - yi;
    const zf = z - zi;
    const u = fade(xf);
    const v = fade(yf);
    const w = fade(zf);
    const s = this.seed;

    const n000 = grad(hash3(xi, yi, zi, s), xf, yf, zf);
    const n100 = grad(hash3(xi + 1, yi, zi, s), xf - 1, yf, zf);
    const n010 = grad(hash3(xi, yi + 1, zi, s), xf, yf - 1, zf);
    const n110 = grad(hash3(xi + 1, yi + 1, zi, s), xf - 1, yf - 1, zf);
    const n001 = grad(hash3(xi, yi, zi + 1, s), xf, yf, zf - 1);
    const n101 = grad(hash3(xi + 1, yi, zi + 1, s), xf - 1, yf, zf - 1);
    const n011 = grad(hash3(xi, yi + 1, zi + 1, s), xf, yf - 1, zf - 1);
    const n111 = grad(hash3(xi + 1, yi + 1, zi + 1, s), xf - 1, yf - 1, zf - 1);

    const x00 = lerp(n000, n100, u);
    const x10 = lerp(n010, n110, u);
    const x01 = lerp(n001, n101, u);
    const x11 = lerp(n011, n111, u);
    return lerp(lerp(x00, x10, v), lerp(x01, x11, v), w);
  }

  noise2(x: number, y: number): number {
    return this.noise3(x, y, 0.5);
  }

  /** Útil para variar um valor no tempo (tremulação, respiração, rajadas). */
  noise1(x: number): number {
    return this.noise3(x, 0.37, 0.71);
  }

  /** fBm: soma `octaves` camadas, cada uma com frequência ×lacunarity e amplitude ×gain. */
  fbm3(x: number, y: number, z: number, octaves = 4, lacunarity = 2, gain = 0.5): number {
    let sum = 0;
    let amp = 1;
    let freq = 1;
    let norm = 0;
    for (let i = 0; i < octaves; i++) {
      sum += amp * this.noise3(x * freq, y * freq, z * freq);
      norm += amp;
      amp *= gain;
      freq *= lacunarity;
    }
    return sum / norm;
  }

  fbm2(x: number, y: number, octaves = 4, lacunarity = 2, gain = 0.5): number {
    return this.fbm3(x, y, 0.5, octaves, lacunarity, gain);
  }
}

/** Instância padrão do jogo. */
export const noise = new Perlin(1337);

function fade(t: number): number {
  return t * t * t * (t * (t * 6 - 15) + 10);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

/** Hash inteiro de 32 bits (portável para GLSL com uint). */
function hash3(x: number, y: number, z: number, seed: number): number {
  let h = Math.imul(x | 0, 0x27d4eb2d) ^ Math.imul(y | 0, 0x165667b1) ^ Math.imul(z | 0, 0x1b873593) ^ seed;
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  h ^= h >>> 15;
  return h >>> 0;
}

/** Os 12 gradientes nas arestas de um cubo (improved noise, Ken Perlin 2002). */
function grad(hash: number, x: number, y: number, z: number): number {
  const h = hash & 15;
  const u = h < 8 ? x : y;
  const v = h < 4 ? y : h === 12 || h === 14 ? x : z;
  return ((h & 1) === 0 ? u : -u) + ((h & 2) === 0 ? v : -v);
}
