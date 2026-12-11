import * as THREE from 'three';
import { palette } from '../data/palette';

/**
 * Material toon da direção de arte: 3 faixas (luz, meio-tom, sombra) + brilho de borda.
 * A sombra puxa para o índigo porque a luz ambiente (hemisfério) é índigo.
 */
export const toonUniforms = {
  uRimStrength: { value: 0.4 },
};

let gradient: THREE.DataTexture | null = null;

function gradientMap(): THREE.DataTexture {
  if (!gradient) {
    // sombra, meio-tom, luz
    gradient = new THREE.DataTexture(new Uint8Array([70, 160, 255]), 3, 1, THREE.RedFormat);
    gradient.minFilter = THREE.NearestFilter;
    gradient.magFilter = THREE.NearestFilter;
    gradient.generateMipmaps = false;
    gradient.needsUpdate = true;
  }
  return gradient;
}

export interface ToonOptions {
  emissive?: THREE.ColorRepresentation;
  emissiveIntensity?: number;
  /** Multiplicador do brilho de borda: 1 para personagens, ~0.35 para cenário. */
  rim?: number;
  side?: THREE.Side;
  transparent?: boolean;
  opacity?: number;
}

export function toonMaterial(color: THREE.ColorRepresentation, opts: ToonOptions = {}): THREE.MeshToonMaterial {
  const m = new THREE.MeshToonMaterial({
    color,
    gradientMap: gradientMap(),
    emissive: opts.emissive ?? 0x000000,
    emissiveIntensity: opts.emissiveIntensity ?? 1,
    side: opts.side ?? THREE.FrontSide,
    transparent: opts.transparent ?? false,
    opacity: opts.opacity ?? 1,
  });
  const rimScale = opts.rim ?? 0.35;
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uRimStrength = toonUniforms.uRimStrength;
    shader.uniforms.uRimScale = { value: rimScale };
    shader.uniforms.uRimColor = { value: new THREE.Color(palette.moonlight) };
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        '#include <common>\nuniform float uRimStrength;\nuniform float uRimScale;\nuniform vec3 uRimColor;',
      )
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `
        float rimF = 1.0 - saturate(dot(normal, geometryViewDir));
        rimF = smoothstep(0.74, 0.78, rimF); // borda dura, estilo cel
        outgoingLight += uRimColor * rimF * uRimStrength * uRimScale;
        #include <opaque_fragment>`,
      );
  };
  m.customProgramCacheKey = () => 'toon-rim-v1';
  return m;
}
