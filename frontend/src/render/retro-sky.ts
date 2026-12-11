import * as THREE from 'three';
import { glslPerlin } from './glsl-perlin';

export interface RetroSkyOptions {
  zenith: THREE.ColorRepresentation;
  /** Igual à névoa: o fim do mapa some no horizonte. */
  horizon: THREE.ColorRepresentation;
  cloud: THREE.ColorRepresentation;
  sun: THREE.ColorRepresentation;
  /** Direção para onde o sol está (do chão para o céu). */
  sunDir: THREE.Vector3;
  /** 0 = céu limpo, 1 = encoberto. */
  cloudiness?: number;
}

/**
 * Céu retrô: degradê do horizonte ao zênite, sol com halo e nuvens de Perlin noise (fBm) que
 * andam com o vento. É uma esfera que acompanha a câmera e é desenhada antes de tudo.
 */
export class RetroSky {
  readonly mesh: THREE.Mesh;
  readonly uniforms;

  constructor(opts: RetroSkyOptions) {
    this.uniforms = {
      uZenith: { value: new THREE.Color(opts.zenith) },
      uHorizon: { value: new THREE.Color(opts.horizon) },
      uCloud: { value: new THREE.Color(opts.cloud) },
      uSun: { value: new THREE.Color(opts.sun) },
      uSunDir: { value: opts.sunDir.clone().normalize() },
      uCloudiness: { value: opts.cloudiness ?? 0.5 },
      uTime: { value: 0 },
    };
    this.mesh = new THREE.Mesh(
      new THREE.SphereGeometry(50, 24, 12),
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        side: THREE.BackSide,
        depthWrite: false,
        depthTest: false,
        fog: false,
        vertexShader: /* glsl */ `
          varying vec3 vDir;
          void main() {
            vDir = position;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }`,
        fragmentShader: /* glsl */ `
          uniform vec3 uZenith, uHorizon, uCloud, uSun, uSunDir;
          uniform float uCloudiness, uTime;
          varying vec3 vDir;
          ${glslPerlin}
          void main() {
            vec3 dir = normalize(vDir);
            float up = max(dir.y, 0.0);
            vec3 col = mix(uHorizon, uZenith, pow(up, 0.55));

            // Sol: disco pequeno e halo largo
            float toSun = max(dot(dir, uSunDir), 0.0);
            col += uSun * (pow(toSun, 900.0) * 1.5 + pow(toSun, 24.0) * 0.22);

            // Nuvens: o céu é tratado como um teto plano bem alto
            vec2 uv = dir.xz / (up + 0.18) * 1.3 + vec2(uTime * 0.006, uTime * 0.002);
            float n = perlinFbm(vec3(uv, uTime * 0.01), 91u, 4);
            float lo = 0.75 - 0.5 * uCloudiness;
            float cover = smoothstep(lo, lo + 0.2, n * 0.5 + 0.5);
            cover *= smoothstep(0.0, 0.16, dir.y); // somem na névoa do horizonte
            vec3 cloudCol = mix(uCloud, uCloud * 0.72, smoothstep(lo + 0.1, lo + 0.4, n * 0.5 + 0.5)); // miolo mais escuro
            cloudCol += uSun * pow(toSun, 6.0) * 0.18;
            col = mix(col, cloudCol, cover * 0.85);

            gl_FragColor = vec4(col, 1.0);
            #include <colorspace_fragment>
          }`,
      }),
    );
    this.mesh.name = 'sky';
    this.mesh.renderOrder = -10;
    this.mesh.frustumCulled = false;
  }

  update(time: number, camera: THREE.Camera): void {
    this.uniforms.uTime.value = time;
    camera.getWorldPosition(this.mesh.position);
  }
}
