import type { StrikeReceiver } from '../combat/defense';
import type * as THREE from 'three';
import type GUI from 'lil-gui';
import type { CombatTargets } from '../combat/targets';
import type { Ambience, Hearing } from '../core/ambience';
import type { GameSounds } from '../core/game-sounds';
import type { GenerativeMusic } from '../core/generative-music';
import type { Physics } from '../core/physics';
import type { Mogu } from '../companion/mogu';
import type { CommandEnemy } from '../companion/mogu-command';
import type { DialogueFlags } from '../dialogue/flags';
import type { Ride } from '../companion/ride';
import type { Inventory } from '../inventory/inventory';
import type { Health } from '../player/health';
import type { StandGesture } from '../player/nagi-clips';
import type { PlayerController } from '../player/player-controller';
import type { Gate } from './maps/map-definition';
import type { PickupLedger } from './pickups';
import type { WaterLevels } from './water-levels';
import type { WorldLevel } from './world-level';

/**
 * As coisas próprias de um mapa que o main não precisa conhecer uma a uma: portas trancadas,
 * sinos de comporta, balanças, o chefe. Cada uma é um `MapFeature` registrado em
 * `world/game-features.ts`; o main chama os ganchos nos pontos certos (montar o mapa, interagir,
 * passo fixo, quadro, reverência do Mogu, portões, jogo novo) com o mesmo `FeatureContext`.
 *
 * Uma feature olha `ctx.world.def` para saber se o mapa é dela e não faz nada nos outros.
 */

/** O que o botão de interagir oferece: aparece como "E · <label>" em cima de `at`. */
export interface FeatureInteraction {
  /** Onde a Nagi fica para usar (a distância conta daqui). */
  stand: { x: number; z: number };
  /** Onde o aviso flutua. */
  at: THREE.Vector3;
  /** Para onde ela olha ao usar. */
  look: THREE.Vector3;
  label: string;
  run: () => void;
}

/** O que o jogo empresta às features. Vale enquanto o mapa estiver montado. */
export interface FeatureContext {
  readonly world: WorldLevel;
  readonly physics: Physics;
  readonly scene: THREE.Scene;
  readonly camera: THREE.Camera;
  readonly uiRoot: HTMLElement;
  readonly player: PlayerController;
  readonly mogu: Mogu | null;
  readonly ride: Ride | null;
  readonly health: Health;
  readonly inventory: Inventory;
  /** Registro de itens pegos, que vai no save: baús abertos, portas abertas, chefes vencidos. */
  readonly ledger: PickupLedger;
  /** As marcas das conversas (dialogue/flags.ts, vão no save): também o que a Nagi já comentou sozinha. */
  readonly talk: DialogueFlags;
  /** As águas controladas do mapa montado. */
  readonly waters: WaterLevels;
  /** Aplica um golpe na Nagi (combat/defense.ts): vida, guarda, empurrão, som e efeito, conforme o `outcome`. */
  receiveStrike: StrikeReceiver;
  /** Os alvos de golpe (o chefe se registra aqui). */
  readonly targets: CombatTargets;
  readonly sounds: GameSounds;
  readonly ambience: Ambience;
  /** Quem ouve (a Nagi, com o lado da câmera): para `ambience.shot`. */
  readonly hearing: Hearing;
  /** A música do mapa (fase 8): a luta com o Abade troca a partitura por fase e fecha com a coda. */
  readonly music?: Pick<GenerativeMusic, 'followBoss'>;
  /** Está jogando (não no título, na pausa ou viajando)? */
  readonly playing: boolean;
  /** A Nagi faz um gesto parada, virada para `target`; `effect` roda no instante certo do gesto. */
  nagiAct(gesture: StandGesture, target: { x: number; z: number } | null, effect: () => void, held?: string | null): void;
  /** Aviso curto acima da barra ("+1 Chave do templo", "Está trancada."). */
  notify(text: string): void;
  /** Uma fala na legenda de pincel. */
  say(line: string): void;
  /** O som de confirmação dos menus (pegou um item, abriu algo). */
  confirm(): void;
  /** Salva agora (depois de algo que não pode se perder: chefe vencido, porta aberta). */
  save(): void;
}

export interface MapFeature {
  id: string;
  /** O mapa acabou de montar (também ao continuar um jogo salvo, depois do restore). */
  load?(ctx: FeatureContext): void;
  /** O mapa vai sair: tirar da cena e da física o que a feature pôs. */
  unload?(ctx: FeatureContext): void;
  /** O que o botão de interagir oferece agora (a mais perto entre as features vale). */
  interaction?(ctx: FeatureContext): FeatureInteraction | null;
  /** Passo fixo da física (60 Hz). */
  fixedUpdate?(ctx: FeatureContext, dt: number): void;
  /** A cada quadro, depois do mundo. */
  update?(ctx: FeatureContext, dt: number, time: number): void;
  /** O Mogu derramou `amount` do prato em `at` (a reverência). */
  moguSpill?(ctx: FeatureContext, at: THREE.Vector3, amount: number): void;
  /** O jato do Mogu chegou em `at`, vindo de `from` (a boca dele): o empurrão (o Abade cambaleia). */
  moguJet?(ctx: FeatureContext, at: THREE.Vector3, from: THREE.Vector3): void;
  /**
   * Os inimigos da feature fora da lista do mapa (o chefe), enquanto valem: o comando do Mogu mira
   * neles (o jato) e ele aponta para eles como ameaça, como faz com os inimigos do mapa.
   */
  moguFoes?(ctx: FeatureContext): readonly CommandEnemy[];
  /** Este portão deixa passar agora? (uma porta fechada não deixa). Sem isto, deixa. */
  gateOpen?(ctx: FeatureContext, gate: Gate): boolean;
  /** Jogo novo: esquecer o que estava em andamento (o save já foi apagado). */
  reset?(): void;
  /** O HUD entra (jogando) ou sai (pausa, mapa, conversa, viagem…): o que a feature pôs na tela some junto. */
  setHudVisible?(visible: boolean): void;
  /** O painel de debug (pasta própria), chamado uma vez por mapa montado. */
  addDebug?(gui: GUI, ctx: FeatureContext): void;
}
