import * as THREE from 'three';
import { palette } from '../data/palette';
import { glslPerlin } from './glsl-perlin';

/**
 * A chama pintada por Perlin noise (fogueira, lanternas): para uma placa vertical com a base em
 * v = 0. Brilha por soma (não faz sombra nem escreve profundidade). `time`: o relógio, que quem usa
 * avança. Várias placas cruzadas com o mesmo material fazem a chama de qualquer lado.
 */
export function flameMaterial(time: { value: number }): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: time,
      uCore: { value: new THREE.Color('#ffe9a6') },
      uBody: { value: new THREE.Color(palette.accent) },
      uEdge: { value: new THREE.Color(palette.danger) },
    },
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    fog: false,
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying float vSeed;
      void main() {
        vUv = uv;
        // Cada placa lê um pedaço diferente do ruído
        vSeed = modelMatrix[0].x * 7.0 + modelMatrix[0].z * 13.0;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform vec3 uCore, uBody, uEdge;
      varying vec2 vUv;
      varying float vSeed;
      ${glslPerlin}
      void main() {
        float x = (vUv.x - 0.5) * 2.0;
        float y = vUv.y;
        // A chama sobe: o ruído corre para baixo no tempo. Mais alto, mais ela dança de lado.
        float sway = perlinFbm(vec3(x * 1.4 + vSeed, y * 2.0 - uTime * 1.7, uTime * 0.45), 5u, 3);
        float lick = perlin3(vec3(x * 3.2 + vSeed, y * 4.5 - uTime * 3.1, uTime * 0.9), 9u) * 0.5 + 0.5;
        float width = mix(0.7, 0.05, pow(y, 0.7));
        float d = abs(x + sway * 0.42 * y);
        float body = 1.0 - smoothstep(width * 0.25, width, d);
        // O alto da chama se rasga em línguas
        float top = 1.0 - smoothstep(0.55, 1.0, y + (1.0 - lick) * 0.38);
        float a = body * top * smoothstep(0.0, 0.07, y);
        // Poucos degraus de cor, como numa textura pintada
        a = floor(a * 5.0 + 0.5) / 5.0;
        vec3 col = mix(uEdge, uBody, smoothstep(0.15, 0.5, a));
        col = mix(col, uCore, smoothstep(0.6, 1.0, a));
        gl_FragColor = vec4(col * a * 0.62, a);
        #include <colorspace_fragment>
      }`,
  });
}
