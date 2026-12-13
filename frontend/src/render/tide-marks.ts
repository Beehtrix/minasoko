import type * as THREE from 'three';
import { glslPerlin } from './glsl-perlin';

/**
 * A marca da maré nas construções: abaixo da altura que a alta alcança, a madeira e a pedra ficam
 * escuras de molhadas, com lodo esverdeado e uma linha mais escura bem na máxima, de borda
 * irregular (Perlin). Píeres, palafitas, a casa de barcos e o porão afundado ganham a faixa sem
 * nada no modelo; o jogador aprende a ler até onde a água chega.
 *
 * `uTideHigh` é a altura (m, no mundo) da maré mais alta do mapa; sem maré, fica bem abaixo de tudo.
 */
export const tideMarks = {
  uTideHigh: { value: -1000 },
};

export function applyTideMarks<T extends THREE.Material>(material: T): T {
  const previous = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    previous.call(material, shader, renderer);
    Object.assign(shader.uniforms, tideMarks);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', /* glsl */ `#include <common>\nvarying vec3 vTideWorld;`)
      .replace(
        '#include <begin_vertex>',
        /* glsl */ `#include <begin_vertex>
        #ifdef USE_INSTANCING
          vTideWorld = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
        #else
          vTideWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
        #endif`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `#include <common>
        uniform float uTideHigh;
        varying vec3 vTideWorld;
        ${glslPerlin}`,
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `#include <map_fragment>
        {
          float below = uTideHigh - vTideWorld.y;
          if (below > -0.15) {
            // A borda sobe e desce uns centímetros (a água não para reta numa parede velha)
            float edge = 0.05 * perlin3(vec3(vTideWorld.xz * 1.7, 2.3), 31u) + 0.02 * perlin3(vec3(vTideWorld.xz * 6.0, 7.1), 32u);
            float b = below + edge;
            float wet = smoothstep(-0.02, 0.05, b);
            // Mais lodo perto do fundo, e manchas
            float slime = wet * clamp(0.35 + b * 0.5 + 0.3 * perlin3(vTideWorld * 2.1, 33u), 0.0, 1.0);
            diffuseColor.rgb *= mix(1.0, 0.6, wet);
            diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.78, 0.9, 0.62), slime * 0.6);
            // A linha da máxima: uma faixa fina mais escura e salobra
            float line = 1.0 - smoothstep(0.0, 0.035, abs(b - 0.015));
            diffuseColor.rgb *= 1.0 - 0.35 * line;
          }
        }`,
      );
  };
  const key = material.customProgramCacheKey.bind(material);
  material.customProgramCacheKey = () => `${key()}|tide-marks`;
  material.needsUpdate = true;
  return material;
}
