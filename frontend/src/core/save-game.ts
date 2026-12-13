import { healthConfig } from '../data/config';
import { sanitizeInventory, type Catalog, type InventoryData } from '../inventory/inventory';
import { sanitizeCheckpoint, type Checkpoint } from '../player/checkpoint';
import { sanitizeFlags } from '../dialogue/flags';
import { sanitizeQuests, type QuestData } from '../story/quest-log';
import { sanitizePickups } from '../world/pickups';
import { sanitizeTide, type TideState } from '../world/tide';
import { sanitizeWaterLevels, type WaterLevelsState } from '../world/water-levels';
import type { SettingsStorage } from './settings';

/** O marcador que o jogador pôs no mapa: um só, em qualquer mapa. */
export interface MapPin {
  map: string;
  x: number;
  z: number;
}

/**
 * O progresso salvo: em que mapa a Nagi está, onde e para onde olha, quanta vida ela tem e quanto
 * d'água o Mogu leva no prato, a lanterna aonde ela volta se a vida acabar e o que ela carrega.
 */
export interface SaveGame {
  /** Versão do formato (`SAVE_VERSION`); um save sem isto é da versão 1. */
  version?: number;
  /** Tempo jogado, em segundos (só conta jogando: fora de pausa, menus e título). */
  playTime?: number;
  /** Id do mapa (world/maps). */
  map: string;
  /** Pés da Nagi, num lugar seco em que ela pisou (o último lugar seguro). */
  x: number;
  y: number;
  z: number;
  facing: number;
  /** Prato do Mogu, de 0 a 1. */
  dish: number;
  /** Vida da Nagi, em pontos (player/health.ts); sem isto, cheia. */
  health?: number;
  /** O máximo de vida, em pontos (cresce com os selos de tinta); sem isto, o do começo. */
  maxHealth?: number;
  /** Onde ela volta se a vida acabar (a última lanterna); sem isto, a partida do mapa. */
  checkpoint?: Checkpoint;
  /** O inventário (barra, mochila e itens-chave); sem isto, vazio. */
  inventory?: InventoryData;
  /** Itens do chão já pegos: até quando (ms) cada um fica fora, ou -1 (para sempre). */
  pickups?: Record<string, number>;
  /** Quando foi salvo (ms desde 1970). */
  savedAt: number;
  /** O marcador do mapa, se houver. */
  pin?: MapPin;
  /** O objetivo da história em que se está (id, ou "fim"); sem isto, o primeiro. */
  objective?: string;
  /** O diário de missões: os ofícios cumprimentados e os pedidos cumpridos; sem isto, vazio. */
  quests?: QuestData;
  /** Onde a maré estava (world/tide.ts); sem isto, no começo do ciclo. */
  tide?: TideState;
  /** Os níveis das águas controladas das dungeons (world/water-levels.ts), por `mapa/id`. */
  waters?: WaterLevelsState;
  /** As marcas das conversas (dialogue/flags.ts): o que já foi dito e escolhido; sem isto, nada. */
  talk?: string[];
}

/** A versão atual do formato do save. A chave do localStorage continua a mesma desde a v1. */
export const SAVE_VERSION = 2;
const STORAGE_KEY = 'minasoko.save.v1';
/** Coordenadas fora disto são lixo (nenhum mapa chega perto). */
const MAX_COORD = 10_000;
/** Vida acima disto é lixo (o máximo do jogo fica bem abaixo, mesmo com pinceladas extras). */
const MAX_HEALTH = 100;

/** Lê dados de fora: devolve null se não for um save que o jogo saiba usar. */
export function sanitizeSave(raw: unknown, knownMap: (id: string) => boolean, catalog?: Catalog): SaveGame | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.map !== 'string' || !knownMap(r.map)) return null;
  const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
  if (![r.x, r.y, r.z].every((v) => num(v) && Math.abs(v) < MAX_COORD)) return null;
  const pin = sanitizePin(r.pin, knownMap);
  const checkpoint = sanitizeCheckpoint(r.checkpoint, knownMap);
  const inventory = sanitizeInventory(r.inventory, catalog);
  const pickups = sanitizePickups(r.pickups);
  const quests = sanitizeQuests(r.quests);
  const tide = sanitizeTide(r.tide);
  const waters = sanitizeWaterLevels(r.waters);
  const talk = sanitizeFlags(r.talk);
  return {
    version: SAVE_VERSION,
    ...(num(r.playTime) && r.playTime >= 0 ? { playTime: r.playTime } : {}),
    map: r.map,
    x: r.x as number,
    y: r.y as number,
    z: r.z as number,
    facing: num(r.facing) ? r.facing : 0,
    dish: num(r.dish) ? Math.min(1, Math.max(0, r.dish)) : 1,
    // Vida zerada ou estragada não vale: o jogo continua com a vida cheia
    ...(num(r.health) && r.health >= 1 ? { health: Math.min(MAX_HEALTH, Math.round(r.health)) } : {}),
    ...(num(r.maxHealth) && r.maxHealth > healthConfig.max
      ? { maxHealth: Math.min(healthConfig.maxCap, Math.round(r.maxHealth)) }
      : {}),
    savedAt: num(r.savedAt) ? r.savedAt : 0,
    ...(pin ? { pin } : {}),
    ...(checkpoint ? { checkpoint } : {}),
    ...(inventory ? { inventory } : {}),
    ...(pickups ? { pickups } : {}),
    ...(typeof r.objective === 'string' && r.objective.length <= 64 ? { objective: r.objective } : {}),
    ...(quests ? { quests } : {}),
    ...(tide ? { tide } : {}),
    ...(waters ? { waters } : {}),
    ...(talk ? { talk } : {}),
  };
}

/** O marcador, se servir; um marcador estragado só some (o resto do save continua valendo). */
function sanitizePin(raw: unknown, knownMap: (id: string) => boolean): MapPin | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const p = raw as Record<string, unknown>;
  const coord = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < MAX_COORD;
  if (typeof p.map !== 'string' || !knownMap(p.map) || !coord(p.x) || !coord(p.z)) return null;
  return { map: p.map, x: p.x, z: p.z };
}

/**
 * O jogo salvo, no navegador (localStorage), num espaço só. Sem armazenamento (navegação privada,
 * bloqueado) o jogo segue sem salvar.
 */
export class SaveStore {
  constructor(
    private readonly storage: (SettingsStorage & Partial<Pick<Storage, 'removeItem'>>) | null,
    private readonly knownMap: (id: string) => boolean,
  ) {}

  /** O jogo salvo, ou null se não há (ou o que há não serve). */
  load(): SaveGame | null {
    try {
      const text = this.storage?.getItem(STORAGE_KEY);
      return text ? sanitizeSave(JSON.parse(text), this.knownMap) : null;
    } catch {
      return null;
    }
  }

  get exists(): boolean {
    return this.load() !== null;
  }

  /** Grava o jogo. False se o navegador não deixou (sem espaço, navegação privada, bloqueado). */
  write(save: SaveGame): boolean {
    if (!this.storage) return false;
    try {
      this.storage.setItem(STORAGE_KEY, JSON.stringify(save));
      return true;
    } catch {
      // O progresso vale só nesta sessão (quem chamou avisa o jogador)
      return false;
    }
  }

  /** Apaga o jogo salvo (novo jogo). */
  clear(): void {
    try {
      this.storage?.removeItem?.(STORAGE_KEY);
    } catch {
      // Nada a fazer
    }
  }
}
