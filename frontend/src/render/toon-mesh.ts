import * as THREE from 'three';
import { addInkOutline } from './ink-outline';

export interface ToonMeshOptions {
  /** Espessura do contorno; 0 = sem contorno. */
  outline?: number;
  castShadow?: boolean;
  receiveShadow?: boolean;
}

/** Cria uma malha com material toon, sombras e contorno de pincel. */
export function toonMesh(
  geometry: THREE.BufferGeometry,
  material: THREE.Material,
  opts: ToonMeshOptions = {},
): THREE.Mesh {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.castShadow = opts.castShadow ?? true;
  mesh.receiveShadow = opts.receiveShadow ?? true;
  const outline = opts.outline ?? 0.025;
  if (outline > 0) addInkOutline(mesh, outline);
  return mesh;
}
