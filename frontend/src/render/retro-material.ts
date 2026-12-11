import * as THREE from 'three';

/**
 * Material retrô realista (era PS2): só luz difusa e a textura pintada, sem brilho e sem contorno.
 * Os .glb do Blender chegam com material PBR; `applyRetroMaterials` troca por este.
 */
export interface RetroOptions {
  map?: THREE.Texture | null;
  color?: THREE.ColorRepresentation;
  side?: THREE.Side;
  /** Recorte por alfa (folhagem em placas). */
  alphaTest?: number;
  /** Relevo fino assado (personagens detalhados); a luz continua só difusa. */
  normalMap?: THREE.Texture | null;
  normalScale?: THREE.Vector2;
}

export function retroMaterial(opts: RetroOptions = {}): THREE.MeshLambertMaterial {
  const map = opts.map ?? null;
  if (map) {
    map.colorSpace = THREE.SRGBColorSpace;
    map.magFilter = THREE.LinearFilter;
    map.minFilter = THREE.LinearMipmapLinearFilter;
    map.anisotropy = 1;
  }
  const material = new THREE.MeshLambertMaterial({
    map,
    color: opts.color ?? 0xffffff,
    side: opts.side ?? THREE.FrontSide,
    alphaTest: opts.alphaTest ?? 0,
  });
  if (opts.normalMap) {
    material.normalMap = opts.normalMap;
    // O GLTFLoader já ajusta o sinal de normalScale conforme o modelo traz ou não tangentes
    if (opts.normalScale) material.normalScale.copy(opts.normalScale);
  }
  return material;
}

/** Troca os materiais de um modelo carregado pelos materiais retrô, mantendo as texturas. */
export function applyRetroMaterials(root: THREE.Object3D): void {
  const cache = new Map<THREE.Material, THREE.Material>();
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    const convert = (m: THREE.Material): THREE.Material => {
      let out = cache.get(m);
      if (!out) {
        const std = m as THREE.MeshStandardMaterial;
        out = retroMaterial({
          map: std.map,
          color: std.map ? 0xffffff : std.color,
          side: m.side,
          alphaTest: m.alphaTest,
          normalMap: std.normalMap,
          normalScale: std.normalScale,
        });
        out.name = m.name;
        cache.set(m, out);
      }
      return out;
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(convert) : convert(mesh.material);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
  });
}

/**
 * Folhagem em placas: a luz bate igual na frente e no verso. Sem isto, quem olha a copa por baixo
 * vê o verso das placas com a normal invertida, quase preto.
 */
export function lightBothSides<T extends THREE.Material>(material: T): T {
  const previous = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    previous.call(material, shader, renderer);
    // O three inverte a normal no verso (normal *= faceDirection); multiplicar de novo desfaz
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <normal_fragment_begin>',
      /* glsl */ `#include <normal_fragment_begin>
      #ifdef DOUBLE_SIDED
        normal *= faceDirection;
      #endif`,
    );
  };
  const key = material.customProgramCacheKey.bind(material);
  material.customProgramCacheKey = () => `${key()}|both-sides`;
  material.needsUpdate = true;
  return material;
}
