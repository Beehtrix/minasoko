import { healthConfig } from '../data/config';
import { sanitizeInventory, type Catalog, type InventoryData } from '../inventory/inventory';
import { sanitizeCheckpoint, type Checkpoint } from '../player/checkpoint';
import type { MaskState } from '../player/kawauso-mask';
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
  /**
   * Os presentes dos aldeões (v2): até quando (ms, relógio de verdade) cada um, por `mapa/índice`,
   * espera para dar de novo, como os itens pegos. Sem isto (save v1), todos já podem dar.
   */
  gifts?: Record<string, number>;
  /** O despejado nas balanças ainda não cheias (v2), por `mapa/tag`, em fração de um prato cheio. */
  fills?: Record<string, number>;
  /** A máscara kawauso (v2): no rosto, e se o primeiro kawauso já deixou a dele. */
  mask?: MaskState;
}

/** A versão atual do formato do save. A chave do localStorage continua a mesma desde a v1. */
export const SAVE_VERSION = 2;
const STORAGE_KEY = 'minasoko.save.v1';
/** O que "Apagar dados" leva junto com o save: as conquistas e as dicas já vistas (as configurações ficam). */
const OTHER_DATA_KEYS = ['minasoko.achievements.v1', 'minasoko.tips.v1'] as const;
/** Coordenadas fora disto são lixo (nenhum mapa chega perto). */
const MAX_COORD = 10_000;
/** Vida acima disto é lixo (o máximo do jogo fica bem abaixo, mesmo com pinceladas extras). */
const MAX_HEALTH = 100;

/**
 * Cada passo leva um save da versão `n` à `n + 1`, mexendo só no que mudou de forma. Campos novos e
 * opcionais não precisam de passo: o `sanitizeSave` os deixa de fora quando faltam.
 */
const MIGRATIONS: Record<number, (r: Record<string, unknown>) => Record<string, unknown>> = {
  // v1 → v2: só campos novos (presentes, balanças, máscara, tempo jogado), todos opcionais. Um
  // save v1 continua com os presentes liberados, as balanças vazias e a máscara fora do rosto,
  // como era ao continuar na v1; o tempo jogado começa a contar de agora
  1: (r) => r,
};

/**
 * Leva um save de qualquer versão à atual, em cadeia (v1 → v2 → …). Save sem versão (ou com uma
 * estragada) vale como v1. Um de versão mais nova que a do jogo passa como está: o `sanitizeSave`
 * aproveita o que entende. Devolve null se nem for um objeto.
 */
export function migrateSave(raw: unknown): Record<string, unknown> | null {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) return null;
  let r: Record<string, unknown> = { ...(raw as Record<string, unknown>) };
  const v = r.version;
  let version = typeof v === 'number' && Number.isInteger(v) && v >= 1 ? v : 1;
  while (version < SAVE_VERSION) {
    const step = MIGRATIONS[version];
    if (step) r = step(r);
    version++;
    r = { ...r, version };
  }
  return r;
}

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
  const gifts = sanitizeStamps(r.gifts, GIFT_KEY, (v) => v > 0);
  const fills = sanitizeStamps(r.fills, FILL_KEY, (v) => v > 0 && v <= MAX_FILL);
  const mask = sanitizeMask(r.mask);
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
    ...(gifts ? { gifts } : {}),
    ...(fills ? { fills } : {}),
    ...(mask ? { mask } : {}),
  };
}

/** Chave de um presente: `mapa/índice do aldeão`. */
const GIFT_KEY = /^[^/]+\/\d{1,4}$/;
/** Chave de uma balança: `mapa/tag` (a tag pode ter espaço e acento: "balança"). */
const FILL_KEY = /^[^/]+\/.+$/;
/** Despejo acima disto (pratos cheios) é lixo: nenhuma balança pede mais que alguns pratos. */
const MAX_FILL = 100;
/** Entradas demais num desses registros são lixo (o jogo inteiro tem bem menos). */
const MAX_STAMPS = 256;

/** Um registro `chave → número` do save (presentes, balanças): entrada estragada some; vazio, null. */
function sanitizeStamps(raw: unknown, key: RegExp, ok: (v: number) => boolean): Record<string, number> | null {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) return null;
  const out: Record<string, number> = {};
  let n = 0;
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (n >= MAX_STAMPS) break;
    if (k.length > 96 || !key.test(k) || typeof v !== 'number' || !Number.isFinite(v) || !ok(v)) continue;
    out[k] = v;
    n++;
  }
  return n > 0 ? out : null;
}

/** A máscara: só os dois sinais; fora do rosto e sem ter caído de ninguém é o mesmo que não ter. */
function sanitizeMask(raw: unknown): MaskState | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const m = raw as Record<string, unknown>;
  const on = m.on === true;
  const dropped = m.dropped === true;
  return on || dropped ? { on, dropped } : null;
}

/** Os presentes da vila de cada mapa, na memória do jogo: há quantos segundos cada aldeão (pelo índice) deu algo, e quando ela saiu dali (`performance.now`, ms). */
export type GiftMemory = Map<string, { ago: ReadonlyMap<number, number>; leftAt: number }>;

/**
 * Os presentes para o save: até quando (ms, relógio de verdade) cada aldeão espera, por
 * `mapa/índice`. `current`: a vila do mapa em que ela está (vale mais que a memória dele).
 * `wait`: a espera cheia (s, `villageConfig.giftWait`); quem já cumpriu fica de fora. O tempo longe
 * de um mapa conta como no jogo (`perfNow - leftAt`).
 */
export function giftsToSave(
  memory: GiftMemory,
  current: { map: string; ago: ReadonlyMap<number, number> } | null,
  wait: number,
  now: number,
  perfNow: number,
): Record<string, number> {
  const out: Record<string, number> = {};
  const put = (map: string, ago: ReadonlyMap<number, number>, away: number): void => {
    for (const [index, seconds] of ago) {
      const left = wait - (seconds + away);
      if (left > 0) out[`${map}/${index}`] = Math.round(now + left * 1000);
    }
  };
  for (const [map, m] of memory) if (map !== current?.map) put(map, m.ago, Math.max(0, (perfNow - m.leftAt) / 1000));
  if (current) put(current.map, current.ago, 0);
  return out;
}

/**
 * O contrário: a memória dos presentes a partir do save, como se ela tivesse acabado de sair de
 * cada mapa. O tempo com o jogo fechado conta (como o pepino que cresce enquanto ninguém olha).
 */
export function giftsFromSave(saved: Record<string, number> | null | undefined, wait: number, now: number, perfNow: number): GiftMemory {
  const memory = new Map<string, { ago: Map<number, number>; leftAt: number }>();
  for (const [key, until] of Object.entries(saved ?? {})) {
    if (until <= now) continue;
    const cut = key.lastIndexOf('/');
    const index = Number(key.slice(cut + 1));
    if (cut <= 0 || !Number.isInteger(index)) continue;
    const map = key.slice(0, cut);
    let m = memory.get(map);
    if (!m) memory.set(map, (m = { ago: new Map(), leftAt: perfNow }));
    // Relógio adiantado (save de outro computador): no máximo a espera cheia
    m.ago.set(index, Math.max(0, wait - (until - now) / 1000));
  }
  return memory;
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
      return text ? sanitizeSave(migrateSave(JSON.parse(text)), this.knownMap) : null;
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
      // Sempre com a versão de agora: é ela que diz ao próximo `load` por onde começar a migrar
      this.storage.setItem(STORAGE_KEY, JSON.stringify({ ...save, version: SAVE_VERSION }));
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

/**
 * O jogo salvo como texto, para guardar num arquivo `.json` (Configurações → Dados). Sai já
 * migrado e limpo, com a versão; vazio se não há save. Quem chama deve salvar antes (`saveNow`),
 * para o arquivo levar o momento de agora.
 */
export function exportSave(store: SaveStore): string {
  const save = store.load();
  return save ? JSON.stringify(save, null, 2) : '';
}

/**
 * Lê um save de um arquivo: migra (v1 → atual) e passa pelo mesmo `sanitizeSave` do navegador.
 * Null se não for JSON ou não for um save que o jogo saiba usar. Não grava: quem chama decide
 * (`store.write`).
 */
export function importSave(text: string, knownMap: (id: string) => boolean, catalog?: Catalog): SaveGame | null {
  // Um arquivo de save de verdade tem poucos KB; um enorme não é save
  if (typeof text !== 'string' || text.length > 1_000_000) return null;
  try {
    return sanitizeSave(migrateSave(JSON.parse(text.replace(/^\uFEFF/, ''))), knownMap, catalog);
  } catch {
    return null;
  }
}

/** "Apagar dados": o save, as conquistas e as dicas já vistas. As configurações ficam. */
export function clearAllData(storage: Partial<Pick<Storage, 'removeItem'>> | null): void {
  for (const key of [STORAGE_KEY, ...OTHER_DATA_KEYS]) {
    try {
      storage?.removeItem?.(key);
    } catch {
      // Bloqueado: segue com o resto
    }
  }
}
