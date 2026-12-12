import type * as THREE from 'three';
import type { Enemy } from './enemies';

/**
 * O jato do Mogu chegou em `at` (vindo de `from`): empurra quem estiver ali, sem dano; o empurrão
 * pode levar até a água. Devolve quantos empurrou. (Provisório: ninguém.)
 */
export function jetPush(_enemies: readonly Enemy[], _at: THREE.Vector3, _from: THREE.Vector3): number {
  return 0;
}
