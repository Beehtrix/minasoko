import * as THREE from 'three';
import { palette } from '../data/palette';
import { glslNoise } from './glsl-noise';

/**
 * Água toon: faixas de cor (rasa/funda), linhas de reflexo da lua, leve transparência
 * para o fundo raso aparecer. Mais: reflexos de lanterna e anéis de espuma.
 */
export class Water {
  readonly object = new THREE.Group();
  private readonly uniforms = {
    ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog),
    uTime: { value: 0 },
    uDeep: { value: new THREE.Color(palette.waterDeep) },
    uShallow: { value: new THREE.Color(palette.waterShallow) },
    uLine: { value: new THREE.Color(palette.moonlight) },
  };
  private readonly reflections: { mesh: THREE.Mesh; mat: THREE.ShaderMaterial }[] = [];
  private readonly foams: { mesh: THREE.Mesh; phase: number }[] = [];

  constructor(size = 160, readonly level = 0) {
    const surface = new THREE.Mesh(
      new THREE.PlaneGeometry(size, size).rotateX(-Math.PI / 2),
      new THREE.ShaderMaterial({
        uniforms: this.uniforms,
        transparent: true,
        depthWrite: false,
        fog: true,
        vertexShader: /* glsl */ `
          #include <common>
          #include <fog_pars_vertex>
          varying vec3 vWorld;
          void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorld = wp.xyz;
            vec4 mvPosition = viewMatrix * wp;
            gl_Position = projectionMatrix * mvPosition;
            #include <fog_vertex>
          }`,
        fragmentShader: /* glsl */ `
          #include <common>
          #include <fog_pars_fragment>
          uniform float uTime;
          uniform vec3 uDeep, uShallow, uLine;
          varying vec3 vWorld;
          ${glslNoise}
          void main() {
            vec2 p = vWorld.xz;
            float n = valueNoise(vec3(p * 0.28, uTime * 0.12)) * 0.7
                    + valueNoise(vec3(p * 1.1 + 7.0, uTime * 0.3)) * 0.3;
            vec3 col = mix(uDeep, uShallow, step(0.58, n));
            // linhas finas de reflexo (cel), mais visíveis longe
            float line = step(0.95, fract(n * 7.0 + uTime * 0.05));
            col = mix(col, uLine, line * 0.16);
            gl_FragColor = vec4(col, 0.86);
            #include <colorspace_fragment>
            #include <fog_fragment>
          }`,
      }),
    );
    surface.position.y = level;
    surface.renderOrder = 1;
    this.object.add(surface);
  }

  /** Reflexo alongado de uma luz (lanterna) na superfície, virado para a câmera. */
  addReflection(x: number, z: number, color: THREE.ColorRepresentation, length = 3): void {
    const mat = new THREE.ShaderMaterial({
      uniforms: { uColor: { value: new THREE.Color(color) }, uTime: { value: 0 }, uSeed: { value: Math.random() * 10 } },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `
        uniform vec3 uColor; uniform float uTime; uniform float uSeed;
        varying vec2 vUv;
        ${glslNoise}
        void main() {
          float across = 1.0 - abs(vUv.x * 2.0 - 1.0);
          float along = pow(1.0 - vUv.y, 1.4);
          float broken = step(0.42, valueNoise(vec3(vUv.y * 14.0 - uTime * 1.2, uSeed, vUv.x * 2.0)));
          float a = across * across * along * broken * 0.9;
          gl_FragColor = vec4(uColor * a, a);
          #include <colorspace_fragment>
        }`,
    });
    const geo = new THREE.PlaneGeometry(0.5, length).translate(0, length / 2, 0).rotateX(-Math.PI / 2);
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(x, this.level + 0.02, z);
    mesh.renderOrder = 2;
    this.object.add(mesh);
    this.reflections.push({ mesh, mat });
  }

  /** Anel de espuma onde algo atravessa a água (estacas, pilares). */
  addFoam(x: number, z: number, radius: number): void {
    const mesh = new THREE.Mesh(
      new THREE.RingGeometry(radius, radius + 0.07, 20).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: palette.foam, transparent: true, opacity: 0.55, depthWrite: false }),
    );
    mesh.position.set(x, this.level + 0.015, z);
    mesh.renderOrder = 2;
    this.object.add(mesh);
    this.foams.push({ mesh, phase: Math.random() * Math.PI * 2 });
  }

  update(time: number, camera: THREE.Camera): void {
    this.uniforms.uTime.value = time;
    for (const { mesh, mat } of this.reflections) {
      mat.uniforms.uTime.value = time;
      const dx = camera.position.x - mesh.position.x;
      const dz = camera.position.z - mesh.position.z;
      mesh.rotation.y = Math.atan2(-dx, -dz);
    }
    for (const { mesh, phase } of this.foams) {
      const s = 1 + 0.08 * Math.sin(time * 1.6 + phase);
      mesh.scale.set(s, 1, s);
      (mesh.material as THREE.MeshBasicMaterial).opacity = 0.4 + 0.2 * Math.sin(time * 2.1 + phase);
    }
  }
}
