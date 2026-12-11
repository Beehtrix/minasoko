import * as THREE from 'three';
import type { Assets } from '../core/assets';
import type { Physics } from '../core/physics';

/**
 * Monta uma fase a partir de um .glb exportado do Blender, lendo a convenção de nomes:
 *
 *   *_col     → colisor fixo (trimesh) e a malha fica invisível
 *   spawn_*   → ponto de spawn (ex.: spawn_player, spawn_goblin_1)
 *   chest_*   → baú
 *   door_*    → porta
 *   trigger_* → gatilho (sensor), para fase 5
 *
 * Obs.: o GLTFLoader troca espaços por "_" e remove ". : / [ ]" dos nomes.
 */
export interface LevelData {
  root: THREE.Object3D;
  spawns: Map<string, THREE.Object3D>;
  chests: THREE.Object3D[];
  doors: THREE.Object3D[];
  triggers: THREE.Object3D[];
}

export async function loadLevel(url: string, assets: Assets, physics: Physics): Promise<LevelData> {
  const gltf = await assets.loadGLTF(url);
  const root = gltf.scene;
  root.updateMatrixWorld(true);

  const data: LevelData = { root, spawns: new Map(), chests: [], doors: [], triggers: [] };

  root.traverse((obj) => {
    const name = obj.name.toLowerCase();
    if (name.endsWith('_col') && (obj as THREE.Mesh).isMesh) {
      physics.addFixedTrimesh(obj as THREE.Mesh);
      obj.visible = false;
      return;
    }
    if (name.startsWith('spawn_')) data.spawns.set(name.slice('spawn_'.length), obj);
    else if (name.startsWith('chest_')) data.chests.push(obj);
    else if (name.startsWith('door_')) data.doors.push(obj);
    else if (name.startsWith('trigger_')) data.triggers.push(obj);

    if ((obj as THREE.Mesh).isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });

  return data;
}
