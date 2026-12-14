import type * as THREE from 'three';
import type { DefenseOutcome, NagiDefense } from '../combat/defense';

/**
 * Os contratos da IA dos inimigos: o que entra a cada passo (a Nagi, os ruídos, o Mogu, as
 * lanternas que apagaram, o mundo para olhar) e o que sai (os golpes nela, as reverências).
 *
 * Quem faz o quê (docs/design/mechanics.md, Furtividade e Combate):
 *   world/stealth.ts        quão visível a Nagi está; luz, esconderijo e linha de visão (StealthWorld)
 *   enemy-senses.ts         o que um inimigo percebe dela e do Mogu (SenseReport)
 *   enemy-tactics.ts        o jeito de cada tipo: cone, ouvido, distância de luta, ataques
 *   enemy-brain.ts          o ciclo: ronda → suspeita → alerta → busca → volta
 *   enemy-attacks.ts        os ataques, com aviso e acerto (EnemyStrike)
 *   enemy-combat.ts         levar golpe, guarda, desmaio, água
 *   kawauso-bow.ts          a reverência do kawauso ao Mogu
 */

/** ronda · suspeita (marca laranja) · alerta (marca vermelha) · busca · volta à ronda */
export type Awareness = 'patrol' | 'suspicious' | 'alert' | 'search' | 'return';

/** A Nagi vista pelos inimigos, a cada passo. */
export interface NagiStealth {
  /** Os pés. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly vx: number;
  readonly vz: number;
  /** Velocidade no chão (m/s). */
  readonly speed: number;
  readonly radius: number;
  readonly height: number;
  readonly crouching: boolean;
  /** No meio do rolamento: não leva golpe. */
  readonly dodging: boolean;
  /** A guarda dela e o rolamento (combat/defense.ts); sem isto, nenhuma defesa além do `dodging`. */
  readonly defense?: NagiDefense;
  readonly grounded: boolean;
  /** Água acima dos pés (m; 0 no seco). */
  readonly water: number;
  /** De 0 (invisível) a 1 (em plena luz, em pé, correndo): luz × postura × movimento. */
  readonly visibility: number;
  /** Escondida (agachada no capim alto, debaixo de um deque): ninguém a vê, nem de perto. */
  readonly hidden: boolean;
  /**
   * Dentro de uma nuvem de fumaça (world/smoke.ts): além de escondida, quem chega perto não a sente
   * pelo toque (`stealthConfig.touch`), só esbarrando (`smokeTouch`): a fumaça arde nos olhos.
   */
  readonly smoked?: boolean;
  /** De máscara kawauso no rosto (player/kawauso-mask.ts): de longe, os kawauso não desconfiam. */
  readonly masked: boolean;
  /** Leva o salvo-conduto ainda válido neste mapa (enemies/pass-sense.ts): os soldados a deixam passar. */
  readonly pass: boolean;
}

/** De onde veio um ruído. */
export type NoiseSource = 'step' | 'run' | 'land' | 'attack' | 'hit' | 'splash' | 'kunai' | 'lantern' | 'pebble' | 'shout' | 'caltrops' | 'other';

/** Um ruído no mundo: atrai quem ouve, dentro do raio, proporcional à força. */
export interface NoiseEvent {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Até onde se ouve (m). */
  readonly radius: number;
  /** 0 a 1. */
  readonly strength: number;
  readonly source: NoiseSource;
}

/** O Mogu, para a reverência do kawauso. */
export interface MoguPresence {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Em cena, solto (nem montado nem guardado). */
  readonly present: boolean;
}

/** O mundo para quem olha: linha de visão, luz e esconderijo (world/stealth.ts). */
export interface StealthWorld {
  /** Nada sólido entre os dois pontos (ignora os corpos dos inimigos e o da Nagi)? */
  lineOfSight(ax: number, ay: number, az: number, bx: number, by: number, bz: number): boolean;
  /** Luz no ponto, de 0 (breu) a 1 (sol ou lanterna em cima). */
  lightAt(x: number, y: number, z: number): number;
}

/** O que um inimigo percebe neste passo (enemy-senses.ts). */
export interface SenseReport {
  /** Viu a Nagi, e quanto (0 a 1: já com distância, luz, postura e o meio do cone). */
  sees: boolean;
  sight: number;
  /** Onde ela estava quando viu (ou ouviu). */
  seenAt: { x: number; y: number; z: number } | null;
  /** O ruído mais forte que ouviu (já atenuado pela distância), e onde. */
  heard: number;
  heardAt: { x: number; y: number; z: number } | null;
  /** Viu o Mogu (para a reverência do kawauso). */
  seesMogu: boolean;
  /** Viu um companheiro desmaiado (e onde). */
  fallenAt: { x: number; y: number; z: number } | null;
}

export function emptySense(): SenseReport {
  return { sees: false, sight: 0, seenAt: null, heard: 0, heardAt: null, seesMogu: false, fallenAt: null };
}

/** Tudo o que os inimigos recebem a cada passo. */
export interface EnemyAiContext {
  /** null fora do jogo (tela de início, menu, Nagi caída). */
  readonly nagi: NagiStealth | null;
  readonly noises: readonly NoiseEvent[];
  readonly mogu: MoguPresence | null;
  /** As lanternas que se apagaram neste passo (jato, corda cortada). */
  readonly doused: readonly { x: number; y: number; z: number }[];
  readonly world: StealthWorld;
}

/** Um golpe de inimigo que pegou a Nagi: o main.ts aplica (vida e empurrão). */
export interface EnemyStrike {
  readonly damage: number;
  /** Para onde empurra (unitário, no plano). */
  readonly dirX: number;
  readonly dirZ: number;
  /** Empurrão (m/s) e o pulinho (m/s). */
  readonly knock: number;
  readonly lift: number;
  /** Qual ataque, para o som. */
  readonly attack: string;
  /**
   * O que a defesa dela fez (combat/defense.ts): `hit` como sempre; `blocked` sem vida, empurrão menor;
   * `parried` e `perfect-dodge` sem vida nem empurrão (quem bateu já cambaleou, no aparo).
   */
  readonly outcome: DefenseOutcome;
  /** Onde pegou. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** O que sai de um passo dos inimigos. */
export interface EnemyStepResult {
  strikes: EnemyStrike[];
  /** Kawauso que começaram a reverência ao Mogu neste passo (onde estão): o Mogu responde. */
  bows: THREE.Vector3[];
}

/** Um mundo de olhar que vê tudo e é sempre dia (testes e mapas sem física). */
export const OPEN_WORLD: StealthWorld = {
  lineOfSight: () => true,
  lightAt: () => 1,
};

/** A Nagi parada em `at` (testes, e o ponto de partida do main.ts): à vista, em pé, sem pressa. */
export function nagiAt(at: { x: number; y: number; z: number }, over: Partial<NagiStealth> = {}): NagiStealth {
  return { x: at.x, y: at.y, z: at.z, vx: 0, vz: 0, speed: 0, radius: 0.3, height: 1.6, crouching: false, dodging: false, grounded: true, water: 0, visibility: 1, hidden: false, masked: false, pass: false, ...over };
}

/** Um passo sem ruído, sem Mogu e sem lanterna apagando; a Nagi em `nagi` (ou fora do jogo). */
export function quietContext(nagi: NagiStealth | null, world: StealthWorld = OPEN_WORLD): EnemyAiContext {
  return { nagi, noises: [], mogu: null, doused: [], world };
}
