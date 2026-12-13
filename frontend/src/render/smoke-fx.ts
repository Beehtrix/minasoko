import * as THREE from 'three';
import { Perlin } from '../core/noise';
import { smokeConfig as cfg } from '../data/config';
import type { SmokeCloud, SmokeField } from '../world/smoke';

/** Um fumo: onde mora dentro da nuvem (no disco unitário e de 0 a 1 na altura) e o seu jeito. */
interface Puff {
  ox: number;
  oz: number;
  oy: number;
  /** 0 a 1: do menor ao maior tamanho. */
  size: number;
  /** De onde lê o ruído do vaguear. */
  seed: number;
  spin: number;
  spinRate: number;
  /** Qual dos quatro desenhos do atlas. */
  frame: number;
  /** 0 (escuro, embaixo) a 1 (claro, no alto). */
  shade: number;
  alpha: number;
}

const VERTEX = /* glsl */ `
  attribute vec3 iCenter;
  attribute float iSize;
  attribute float iAlpha;
  attribute float iShade;
  attribute float iSpin;
  attribute float iFrame;
  uniform vec2 uNearFade;
  varying vec2 vUv;
  varying float vAlpha;
  varying float vShade;
  #include <fog_pars_vertex>
  void main() {
    // Placa virada para a câmera, girada no próprio plano
    vec4 mvPosition = modelViewMatrix * vec4(iCenter, 1.0);
    float c = cos(iSpin);
    float s = sin(iSpin);
    vec2 corner = position.xy;
    mvPosition.xy += vec2(c * corner.x - s * corner.y, s * corner.x + c * corner.y) * iSize;
    gl_Position = projectionMatrix * mvPosition;
    vec2 cell = vec2(mod(iFrame, 2.0), floor(iFrame * 0.5));
    vUv = (uv + cell) * 0.5;
    // Encostado na câmera some (de dentro da nuvem ainda se vê um pouco em volta)
    vAlpha = iAlpha * smoothstep(uNearFade.x, uNearFade.y, -mvPosition.z);
    vShade = iShade;
    #include <fog_vertex>
  }
`;
const FRAGMENT = /* glsl */ `
  uniform sampler2D uMap;
  uniform vec3 uLit;
  uniform vec3 uDark;
  uniform float uLight;
  varying vec2 vUv;
  varying float vAlpha;
  varying float vShade;
  #include <fog_pars_fragment>
  void main() {
    float a = texture2D(uMap, vUv).r * vAlpha;
    if (a < 0.01) discard;
    gl_FragColor = vec4(mix(uDark, uLit, vShade) * uLight, a);
    #include <fog_fragment>
    #include <colorspace_fragment>
  }
`;

/** Lado de um desenho do atlas (px); o atlas tem 2 × 2. */
const CELL = 64;

/**
 * O desenho das nuvens de fumaça (world/smoke.ts): fumos grandes e lentos, placas viradas para a
 * câmera (instanciadas: uma só chamada de desenho), num pool próprio de `maxClouds` × `puffs` (o
 * da poeira dos passos é pequeno demais). Cada nuvem nova ganha seus fumos espalhados pelo volume;
 * eles crescem com o raio, vagueiam pelo Perlin noise, sobem devagar e afinam com a densidade da
 * nuvem, até sumir com ela. Cinza claro no alto e mais escuro embaixo, a textura macia de bordas
 * irregulares feita na hora (Perlin, quatro variações), sem escrever profundidade, com a névoa.
 */
export class SmokeFx {
  /** A luz do lugar (1 de dia; o main.ts pode baixar à noite, como a luz de fundo do mapa). */
  light = 1;
  private readonly mesh: THREE.Mesh;
  private readonly geometry: THREE.InstancedBufferGeometry;
  private readonly material: THREE.ShaderMaterial;
  private readonly texture: THREE.DataTexture;
  private readonly center: THREE.InstancedBufferAttribute;
  private readonly size: THREE.InstancedBufferAttribute;
  private readonly alpha: THREE.InstancedBufferAttribute;
  private readonly shade: THREE.InstancedBufferAttribute;
  private readonly spin: THREE.InstancedBufferAttribute;
  private readonly frame: THREE.InstancedBufferAttribute;
  private readonly free: Puff[] = [];
  private readonly live = new Map<SmokeCloud, Puff[]>();
  private readonly noise = new Perlin(4242);
  private time = 0;
  private seed = 7;

  constructor(protected readonly scene: THREE.Scene) {
    const n = cfg.maxClouds * cfg.puffs;
    const quad = new THREE.PlaneGeometry(1, 1);
    this.geometry = new THREE.InstancedBufferGeometry();
    this.geometry.setIndex(quad.getIndex());
    this.geometry.setAttribute('position', quad.getAttribute('position'));
    this.geometry.setAttribute('uv', quad.getAttribute('uv'));
    const attr = (size: number): THREE.InstancedBufferAttribute => {
      const a = new THREE.InstancedBufferAttribute(new Float32Array(n * size), size);
      a.setUsage(THREE.DynamicDrawUsage);
      return a;
    };
    this.center = attr(3);
    this.size = attr(1);
    this.alpha = attr(1);
    this.shade = attr(1);
    this.spin = attr(1);
    this.frame = attr(1);
    this.geometry.setAttribute('iCenter', this.center);
    this.geometry.setAttribute('iSize', this.size);
    this.geometry.setAttribute('iAlpha', this.alpha);
    this.geometry.setAttribute('iShade', this.shade);
    this.geometry.setAttribute('iSpin', this.spin);
    this.geometry.setAttribute('iFrame', this.frame);
    this.geometry.instanceCount = 0;

    this.texture = makePuffAtlas();
    this.material = new THREE.ShaderMaterial({
      // A névoa primeiro (o merge clona); a textura entra depois, sem cópia
      uniforms: {
        ...THREE.UniformsUtils.merge([THREE.UniformsLib.fog]),
        uMap: { value: this.texture },
        uLit: { value: new THREE.Color(cfg.lit) },
        uDark: { value: new THREE.Color(cfg.dark) },
        uLight: { value: 1 },
        uNearFade: { value: new THREE.Vector2(cfg.nearFade[0], cfg.nearFade[1]) },
      },
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      transparent: true,
      depthWrite: false,
      fog: true,
    });
    this.mesh = new THREE.Mesh(this.geometry, this.material);
    this.mesh.name = 'smoke-fx';
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 5;
    this.mesh.visible = false;
    scene.add(this.mesh);
    for (let i = 0; i < n; i++) this.free.push({ ox: 0, oz: 0, oy: 0, size: 0, seed: 0, spin: 0, spinRate: 0, frame: 0, shade: 0, alpha: 0 });
  }

  /** Quantos fumos estão no ar agora. */
  get active(): number {
    return this.geometry.instanceCount;
  }

  /** Todo quadro: segue as nuvens de `field`. */
  update(frameDt: number, field: SmokeField): void {
    this.time += frameDt;
    const clouds = field.clouds;
    // As nuvens que acabaram devolvem os fumos; as novas pegam os seus
    for (const [cloud, puffs] of this.live) {
      if (clouds.includes(cloud)) continue;
      this.free.push(...puffs);
      this.live.delete(cloud);
    }
    for (const cloud of clouds) if (!this.live.has(cloud)) this.live.set(cloud, this.take());

    let n = 0;
    for (const [cloud, puffs] of this.live) for (const p of puffs) this.write(n++, cloud, p);
    this.geometry.instanceCount = n;
    this.mesh.visible = n > 0;
    this.material.uniforms.uLight.value = this.light;
    if (n === 0) return;
    for (const a of [this.center, this.size, this.alpha, this.shade, this.spin, this.frame]) {
      a.clearUpdateRanges();
      a.addUpdateRange(0, n * a.itemSize);
      a.needsUpdate = true;
    }
  }

  dispose(): void {
    this.mesh.removeFromParent();
    this.geometry.dispose();
    this.material.dispose();
    this.texture.dispose();
    this.live.clear();
  }

  /** Os fumos de uma nuvem nova, do pool: espalhados pelo volume (mais no meio), cada um de um jeito. */
  private take(): Puff[] {
    const out: Puff[] = [];
    const count = Math.min(cfg.puffs, this.free.length);
    for (let i = 0; i < count; i++) {
      const p = this.free.pop()!;
      const a = this.rand() * Math.PI * 2;
      // Raiz: o disco cheio por igual; o expoente puxa um pouco para o meio
      const r = Math.pow(this.rand(), 0.6);
      p.ox = Math.sin(a) * r;
      p.oz = Math.cos(a) * r;
      // Mais fumos embaixo que no alto, e o alto mais estreito (uma cúpula achatada)
      p.oy = this.rand() ** 1.4 * (1 - 0.45 * r * r);
      p.size = this.rand();
      p.seed = this.rand() * 100;
      p.spin = this.rand() * Math.PI * 2;
      p.spinRate = (this.rand() - 0.5) * 0.3;
      p.frame = Math.floor(this.rand() * 4);
      p.shade = Math.min(1, p.oy * 0.8 + this.rand() * 0.35);
      p.alpha = 0.75 + this.rand() * 0.25;
      out.push(p);
    }
    return out;
  }

  private write(i: number, c: SmokeCloud, p: Puff): void {
    const full = Math.min(1, c.radius / cfg.radius);
    const t = this.time * cfg.wanderRate;
    const w = cfg.wander * (0.5 + 0.5 * full);
    const nx = this.noise.noise3(p.seed, t, 0.5) * w * 2;
    const nz = this.noise.noise3(p.seed, t, 7.5) * w * 2;
    const ny = this.noise.noise3(p.seed, t, 13.5) * w;
    const spread = c.radius * 0.8;
    const tall = Math.max(0, c.height - 0.6) * (0.35 + 0.65 * full);
    const rise = Math.min(0.6, cfg.rise * c.age);
    this.center.setXYZ(i, c.x + p.ox * spread + nx, c.y + 0.35 + p.oy * tall + ny + rise, c.z + p.oz * spread + nz);
    this.size.setX(i, (cfg.puffSize[0] + (cfg.puffSize[1] - cfg.puffSize[0]) * p.size) * (0.45 + 0.55 * full));
    this.alpha.setX(i, cfg.opacity * p.alpha * c.density);
    this.shade.setX(i, p.shade);
    this.spin.setX(i, p.spin + p.spinRate * this.time);
    this.frame.setX(i, p.frame);
  }

  /** Aleatório de 0 a 1, repetível (xorshift). */
  private rand(): number {
    let s = this.seed;
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    this.seed = s >>> 0;
    return this.seed / 4294967296;
  }
}

/**
 * O atlas dos fumos: 2 × 2 desenhos macios, cheios no meio e com a borda comida pelo fBm (cada um
 * lê um pedaço diferente do ruído), mais um granulado leve por dentro. Só o canal vermelho conta.
 */
function makePuffAtlas(): THREE.DataTexture {
  const side = CELL * 2;
  const data = new Uint8Array(side * side * 4);
  const noise = new Perlin(911);
  for (let cell = 0; cell < 4; cell++) {
    const cx = (cell % 2) * CELL;
    const cy = Math.floor(cell / 2) * CELL;
    for (let y = 0; y < CELL; y++) {
      for (let x = 0; x < CELL; x++) {
        const u = ((x + 0.5) / CELL) * 2 - 1;
        const v = ((y + 0.5) / CELL) * 2 - 1;
        const d = Math.hypot(u, v);
        const edge = noise.fbm3(u * 1.8 + cell * 5.3, v * 1.8, cell * 2.1, 3);
        const body = 1 - smoothstep(0.15, 0.9, d + edge * 0.3);
        const grain = 0.8 + 0.2 * noise.fbm3(u * 5 + cell * 3.7, v * 5, 9.1 + cell, 2);
        const value = Math.max(0, Math.min(1, body * grain * (1 - smoothstep(0.88, 1, d))));
        const k = ((cy + y) * side + cx + x) * 4;
        data[k] = data[k + 1] = data[k + 2] = Math.round(value * 255);
        data[k + 3] = 255;
      }
    }
  }
  const texture = new THREE.DataTexture(data, side, side, THREE.RGBAFormat);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearFilter;
  texture.generateMipmaps = false;
  texture.needsUpdate = true;
  return texture;
}

function smoothstep(a: number, b: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}
