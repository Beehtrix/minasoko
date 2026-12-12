/**
 * Inimigos: modelos, rondas, sentinelas e os Afogados na água, e o combate (levar golpe, guarda,
 * desmaio e levantar). Visão, suspeita, perseguição e ataque entram na fase de furtividade (uma
 * máquina de estados própria; navmesh com recast-navigation quando precisarem contornar obstáculos).
 */
export { Enemies, Enemy, loadEnemyModels, type EnemyModels, type EnemyState } from './enemies';
export { EnemyCombat, type EnemyCombatState, type EnemyEvent } from './enemy-combat';
export { ENEMY_KINDS, ENEMY_KIND_IDS, type EnemyKind, type EnemyKindId } from './enemy-kinds';
export { EnemyGround, planEnemies, type EnemyPost, type EnemyWorld } from './enemy-plan';
