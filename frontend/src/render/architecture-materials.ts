import * as THREE from 'three';
import { retroMaterial } from './retro-material';
import { applyTideMarks } from './tide-marks';

/**
 * Materiais das construções. Os .glb gerados pelo kit (tools/blender/lib/architecture.py) não
 * carregam textura: cada face só diz o nome do material, e todas as construções dividem as mesmas
 * texturas de frontend/public/assets/textures/arch-*.png (cor) e arch-*-normal.png (relevo que
 * repete junto). Mesma lista de lib/arch_style.py.
 *
 * As construções do kit 2 trazem a oclusão assada na cor de vértice (`COLOR_0`); para elas o
 * material é a variante com `vertexColors`, que divide as mesmas texturas.
 */
export const ARCHITECTURE_MATERIALS = [
  'arch-wood',
  'arch-wood-dark',
  'arch-plaster',
  'arch-earth',
  'arch-thatch',
  'arch-kawara',
  'arch-lacquer',
  'arch-stone',
  'arch-bronze',
  'arch-bamboo',
  'arch-granite',
  'arch-cloth',
  'arch-shingle',
  'arch-tile',
  'arch-paper',
  'arch-panels',
  'arch-drystone',
  'arch-basalt',
] as const;

const cache = new Map<string, THREE.MeshLambertMaterial>();
const textures = new Map<string, { map: THREE.Texture; normal: THREE.Texture }>();
const loading: Promise<void>[] = [];

function load(url: string, data: boolean): THREE.Texture {
  let done: () => void = () => {};
  loading.push(new Promise((resolve) => (done = resolve)));
  // Se a textura falhar, a construção aparece sem ela (e o erro vai para o console), mas o jogo segue
  const tex = new THREE.TextureLoader().load(url, done, undefined, (err) => {
    console.error(`Textura "${url}" não carregou`, err);
    done();
  });
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.flipY = false; // convenção do glTF
  if (data) tex.colorSpace = THREE.NoColorSpace;
  return tex;
}

function texturesOf(name: string): { map: THREE.Texture; normal: THREE.Texture } {
  let t = textures.get(name);
  if (!t) {
    t = { map: load(`/assets/textures/${name}.png`, false), normal: load(`/assets/textures/${name}-normal.png`, true) };
    textures.set(name, t);
  }
  return t;
}

/**
 * O material compartilhado com esse nome, ou null se não for um material de construção.
 * `vertexColors`: a variante que multiplica pela cor de vértice (oclusão assada do kit 2).
 */
export function architectureMaterial(name: string, vertexColors = false): THREE.MeshLambertMaterial | null {
  if (!(ARCHITECTURE_MATERIALS as readonly string[]).includes(name)) return null;
  const key = vertexColors ? `${name}|ao` : name;
  let material = cache.get(key);
  if (!material) {
    const { map, normal } = texturesOf(name);
    // Sem tangentes no .glb, o three calcula o espaço tangente pelas derivadas; com o UV do glTF
    // (v para baixo) o verde do normal map precisa ser invertido, como o GLTFLoader faz
    material = retroMaterial({ map, normalMap: normal, normalScale: new THREE.Vector2(1, -1) });
    map.anisotropy = 4; // telhado e parede vistos de raspão não viram borrão
    material.vertexColors = vertexColors;
    material.name = name;
    // A marca da maré (só nos mapas com mar: a altura dela vem do WorldLevel)
    applyTideMarks(material);
    cache.set(key, material);
  }
  return material;
}

/** Resolve quando todas as texturas pedidas até agora terminaram de carregar. */
export function architectureMaterialsReady(): Promise<void> {
  return Promise.all(loading).then(() => undefined);
}
