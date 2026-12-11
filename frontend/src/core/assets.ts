import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/**
 * Carregador de .glb já preparado para o pipeline
 * Blender → .glb → gltf-transform (Meshopt + KTX2).
 */
export class Assets {
  private readonly gltf: GLTFLoader;
  private readonly cache = new Map<string, Promise<GLTF>>();

  constructor(renderer: THREE.WebGLRenderer) {
    const ktx2 = new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer);
    this.gltf = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
  }

  /** Carrega (com cache) um .glb. Use `clone()` do SkeletonUtils para instâncias animadas. */
  loadGLTF(url: string): Promise<GLTF> {
    let p = this.cache.get(url);
    if (!p) {
      p = this.gltf.loadAsync(url);
      this.cache.set(url, p);
    }
    return p;
  }
}
