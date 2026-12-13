import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/** O primeiro carregador criado (o do jogo), para quem não o recebe por parâmetro. */
let shared: Assets | null = null;

/**
 * Carregador de .glb já preparado para o pipeline
 * Blender → .glb → gltf-transform (Meshopt + KTX2). No `npm run build`, o tools/optimize-assets.mjs
 * reescreve os .glb do `dist` com Meshopt; os do git ficam como o Blender exporta.
 */
export class Assets {
  private readonly gltf: GLTFLoader;
  private readonly cache = new Map<string, Promise<GLTF>>();

  constructor(renderer: THREE.WebGLRenderer) {
    // Sem setTranscoderPath: o three aponta o transcoder Basis por `new URL(..., import.meta.url)`, e o
    // Vite o publica com hash em dist/assets (cache longo). Uma cópia em public/basis seria a segunda.
    // O transcoder só é baixado se algum .glb trouxer textura KTX2
    const ktx2 = new KTX2Loader().detectSupport(renderer);
    this.gltf = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
    shared ??= this;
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

/**
 * O carregador do jogo, para módulos que não recebem o `Assets` (o Abade, montado como feature do
 * mapa). Null antes de o jogo criar o dele (nos testes, sempre).
 */
export function gameAssets(): Assets | null {
  return shared;
}

/**
 * As extensões a tentar, em ordem, para as texturas compartilhadas (public/assets/textures). No
 * desenvolvimento, os PNG do git. No build, o tools/optimize-assets.mjs troca cada PNG por um WebP sem
 * perda (os mesmos pixels, ~35% menor); se o build rodou sem ele, o PNG ainda está lá e serve.
 */
const SHARED_TEXTURE_EXTS: readonly string[] = import.meta.env.PROD ? ['webp', 'png'] : ['png'];

/**
 * Uma textura compartilhada pelo nome (`arch-wood`, `terrain-grass-normal`), devolvida já, como o
 * `TextureLoader.load`: a imagem entra quando chega. `done` é chamado uma vez, com ou sem imagem
 * (sem nenhuma das extensões, o erro vai para o console e o jogo segue sem a textura).
 */
export function sharedTexture(name: string, done?: (ok: boolean) => void): THREE.Texture {
  const texture = new THREE.Texture();
  const loader = new THREE.ImageLoader();
  const attempt = (i: number): void => {
    const url = `/assets/textures/${name}.${SHARED_TEXTURE_EXTS[i]}`;
    loader.load(
      url,
      (image) => {
        texture.image = image;
        texture.needsUpdate = true;
        done?.(true);
      },
      undefined,
      (err) => {
        if (i + 1 < SHARED_TEXTURE_EXTS.length) return attempt(i + 1);
        console.error(`Textura "${url}" não carregou`, err);
        done?.(false);
      },
    );
  };
  attempt(0);
  return texture;
}

/** {@link sharedTexture} esperando a imagem; rejeita se nenhuma extensão carregar. */
export function loadSharedTexture(name: string): Promise<THREE.Texture> {
  return new Promise((resolve, reject) => {
    const texture = sharedTexture(name, (ok) => (ok ? resolve(texture) : reject(new Error(`textura ${name}`))));
  });
}
