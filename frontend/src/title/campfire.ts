import * as THREE from 'three';
import { Perlin } from '../core/noise';
import { palette } from '../data/palette';
import { flameMaterial } from '../render/flame-material';

/** Altura (m) em que a chama nasce, acima da cama de cinza. */
const FLAME_BASE = 0.1;
const FLAME_HEIGHT = 1.5;
const FLAME_WIDTH = 1.1;
const EMBERS = 26;
/** Até onde uma brasa sobe (m) antes de apagar. */
const EMBER_RISE = 2.1;

/**
 * O fogo da fogueira: chama, brasas subindo e a luz que treme. As toras e as pedras vêm do
 * modelo (tools/blender/build-campfire.py); isto vai por cima, na origem do modelo.
 * A chama é um shader de Perlin noise (o mesmo ruído do resto do jogo) em três placas cruzadas.
 */
export class Campfire {
  readonly object = new THREE.Group();
  readonly light: THREE.PointLight;
  private readonly uniforms = { uTime: { value: 0 } };
  private readonly embers: THREE.BufferAttribute;
  private readonly emberSeeds: { phase: number; speed: number; angle: number; reach: number }[] = [];
  private readonly noise = new Perlin(808);

  constructor() {
    const plane = new THREE.PlaneGeometry(FLAME_WIDTH, FLAME_HEIGHT);
    plane.translate(0, FLAME_HEIGHT / 2 + FLAME_BASE, 0);
    const material = flameMaterial(this.uniforms.uTime);
    for (let i = 0; i < 3; i++) {
      const flame = new THREE.Mesh(plane, material);
      flame.rotation.y = (i * Math.PI) / 3 + 0.2;
      flame.renderOrder = 5;
      this.object.add(flame);
    }

    // Brasas: pontos que sobem em espiral frouxa e apagam
    const rand = mulberry(77);
    for (let i = 0; i < EMBERS; i++) {
      this.emberSeeds.push({ phase: rand(), speed: 0.16 + rand() * 0.2, angle: rand() * Math.PI * 2, reach: 0.12 + rand() * 0.3 });
    }
    const geometry = new THREE.BufferGeometry();
    this.embers = new THREE.BufferAttribute(new Float32Array(EMBERS * 3), 3);
    geometry.setAttribute('position', this.embers);
    const points = new THREE.Points(
      geometry,
      new THREE.PointsMaterial({
        color: palette.lanternLight,
        size: 0.045,
        sizeAttenuation: true,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        fog: false,
      }),
    );
    points.frustumCulled = false;
    points.renderOrder = 6;
    this.object.add(points);

    // Sem sombra: é uma luz pequena e a sombra tremendo custaria caro por pouco
    this.light = new THREE.PointLight(palette.lanternLight, 9, 11, 1.8);
    this.light.position.set(0, 0.7, 0);
    this.object.add(this.light);
    this.object.name = 'campfire-flame';
    this.update(0);
  }

  update(time: number): void {
    this.uniforms.uTime.value = time;
    for (let i = 0; i < EMBERS; i++) {
      const s = this.emberSeeds[i];
      const life = (time * s.speed + s.phase) % 1;
      const drift = this.noise.noise2(i * 3.1, time * 0.5) * 0.25 * life;
      const angle = s.angle + life * 2.4;
      const r = s.reach * (0.3 + life) + drift;
      // Sobe rápido no começo e vai parando; some além da altura máxima (o material não tem alfa por ponto)
      const y = FLAME_BASE + 0.25 + EMBER_RISE * (1 - (1 - life) * (1 - life));
      this.embers.setXYZ(i, Math.cos(angle) * r, life > 0.9 ? -5 : y, Math.sin(angle) * r);
    }
    this.embers.needsUpdate = true;

    // A luz treme com duas camadas de ruído: um balanço lento e um tremor rápido
    const flicker = 0.82 + 0.14 * this.noise.noise1(time * 2.3) + 0.1 * this.noise.noise1(time * 9.1 + 40);
    this.light.intensity = 9 * flicker;
    this.light.position.set(this.noise.noise1(time * 3.7 + 9) * 0.06, 0.7 + this.noise.noise1(time * 4.3) * 0.05, this.noise.noise1(time * 3.1 + 20) * 0.06);
  }
}

/** Gerador pequeno com semente, para as brasas nascerem sempre iguais. */
function mulberry(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
