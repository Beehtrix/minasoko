/**
 * O mesmo Perlin noise de `core/noise.ts`, escrito em GLSL (WebGL2: inteiros sem sinal).
 * Mesmo hash, mesmos gradientes e mesma curva: `perlin3(p, seed)` no shader devolve o mesmo valor
 * que `new Perlin(seed).noise3(x, y, z)` no jogo. É o que deixa a onda desenhada e a onda da
 * física (boiar, nadar) iguais.
 */
export const glslPerlin = /* glsl */ `
uint perlinHash(ivec3 p, uint seed) {
  uint h = (uint(p.x) * 0x27d4eb2du) ^ (uint(p.y) * 0x165667b1u) ^ (uint(p.z) * 0x1b873593u) ^ seed;
  h = (h ^ (h >> 15u)) * 0x2c1b3c6du;
  h = (h ^ (h >> 12u)) * 0x297a2d39u;
  h ^= h >> 15u;
  return h;
}
float perlinGrad(uint hash, vec3 d) {
  uint h = hash & 15u;
  float u = h < 8u ? d.x : d.y;
  float v = h < 4u ? d.y : ((h == 12u || h == 14u) ? d.x : d.z);
  return ((h & 1u) == 0u ? u : -u) + ((h & 2u) == 0u ? v : -v);
}
float perlin3(vec3 p, uint seed) {
  vec3 pf = floor(p);
  ivec3 i = ivec3(pf);
  vec3 f = p - pf;
  vec3 w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float n000 = perlinGrad(perlinHash(i, seed), f);
  float n100 = perlinGrad(perlinHash(i + ivec3(1, 0, 0), seed), f - vec3(1, 0, 0));
  float n010 = perlinGrad(perlinHash(i + ivec3(0, 1, 0), seed), f - vec3(0, 1, 0));
  float n110 = perlinGrad(perlinHash(i + ivec3(1, 1, 0), seed), f - vec3(1, 1, 0));
  float n001 = perlinGrad(perlinHash(i + ivec3(0, 0, 1), seed), f - vec3(0, 0, 1));
  float n101 = perlinGrad(perlinHash(i + ivec3(1, 0, 1), seed), f - vec3(1, 0, 1));
  float n011 = perlinGrad(perlinHash(i + ivec3(0, 1, 1), seed), f - vec3(0, 1, 1));
  float n111 = perlinGrad(perlinHash(i + ivec3(1, 1, 1), seed), f - vec3(1, 1, 1));
  return mix(
    mix(mix(n000, n100, w.x), mix(n010, n110, w.x), w.y),
    mix(mix(n001, n101, w.x), mix(n011, n111, w.x), w.y),
    w.z);
}
/** fBm: soma camadas, cada uma com o dobro da frequência e metade da força. */
float perlinFbm(vec3 p, uint seed, int octaves) {
  float sum = 0.0, amp = 1.0, norm = 0.0;
  for (int o = 0; o < octaves; o++) {
    sum += amp * perlin3(p, seed);
    norm += amp;
    amp *= 0.5;
    p *= 2.0;
  }
  return sum / norm;
}
`;
