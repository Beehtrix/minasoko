import * as THREE from 'three';
import { palette } from '../data/palette';

/** Céu em degradê (com brilho de crepúsculo no horizonte), lua e estrelas. */
export class Sky {
  readonly object = new THREE.Group();
  readonly uniforms = {
    uTop: { value: new THREE.Color('#0E1130') },
    uMid: { value: new THREE.Color(palette.nightSky) },
    uHorizon: { value: new THREE.Color('#2E3358') }, // igual à névoa: esconde o fim do mapa
    uGlow: { value: new THREE.Color(palette.duskHorizon) },
    uGlowStrength: { value: 0.25 },
    uGlowDir: { value: new THREE.Vector2(0.6, -0.8).normalize() },
  };
  readonly moon: THREE.Mesh;

  constructor(moonDir: THREE.Vector3) {
    const sky = new THREE.Mesh(
      new THREE.SphereGeometry(180, 32, 16),
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        vertexShader: /* glsl */ `
          varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }`,
        fragmentShader: /* glsl */ `
          uniform vec3 uTop, uMid, uHorizon, uGlow;
          uniform float uGlowStrength;
          uniform vec2 uGlowDir;
          varying vec3 vDir;
          void main() {
            float h = vDir.y;
            vec3 col = mix(uHorizon, uMid, smoothstep(0.0, 0.22, h));
            col = mix(col, uTop, smoothstep(0.22, 0.85, h));
            float side = 0.35 + 0.65 * max(dot(normalize(vDir.xz), uGlowDir), 0.0);
            float glow = exp(-abs(h - 0.02) * 9.0) * side * uGlowStrength;
            col = mix(col, uGlow, glow);
            gl_FragColor = vec4(col, 1.0);
            #include <colorspace_fragment>
          }`,
      }),
    );
    sky.renderOrder = -10;
    sky.frustumCulled = false;

    // Estrelas
    const count = 600;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const v = new THREE.Vector3().randomDirection();
      v.y = Math.abs(v.y) * 0.9 + 0.08;
      v.normalize().multiplyScalar(170);
      v.toArray(pos, i * 3);
    }
    const starGeo = new THREE.BufferGeometry();
    starGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const stars = new THREE.Points(
      starGeo,
      new THREE.PointsMaterial({ color: palette.foam, size: 1.6, sizeAttenuation: false, fog: false }),
    );

    // Lua
    this.moon = new THREE.Mesh(
      new THREE.CircleGeometry(7, 32),
      new THREE.MeshBasicMaterial({ color: '#E8EEF8', fog: false }),
    );
    this.moon.position.copy(moonDir).normalize().multiplyScalar(160);
    this.moon.lookAt(0, 0, 0);

    this.object.add(sky, stars, this.moon);
  }

  /** O céu acompanha a câmera (fica sempre "no infinito"). */
  follow(camera: THREE.Camera): void {
    this.object.position.copy(camera.position);
  }
}
