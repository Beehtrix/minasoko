import type { SettingsStorage } from './settings';

/** O marcador que o jogador pôs no mapa: um só, em qualquer mapa. */
export interface MapPin {
  map: string;
  x: number;
  z: number;
}

/**
 * O progresso salvo: em que mapa a Nagi está, onde e para onde olha, e quanto d'água o Mogu
 * leva no prato. Por enquanto é tudo o que o jogo tem de progresso; itens, chaves e lanternas
 * acesas entram aqui quando existirem.
 */
export interface SaveGame {
  /** Id do mapa (world/maps). */
  map: string;
  /** Pés da Nagi, num lugar seco em que ela pisou (o último lugar seguro). */
  x: number;
  y: number;
  z: number;
  facing: number;
  /** Prato do Mogu, de 0 a 1. */
  dish: number;
  /** Quando foi salvo (ms desde 1970). */
  savedAt: number;
  /** O marcador do mapa, se houver. */
  pin?: MapPin;
  /** O objetivo da história em que se está (id, ou "fim"); sem isto, o primeiro. */
  objective?: string;
}

const STORAGE_KEY = 'minasoko.save.v1';
/** Coordenadas fora disto são lixo (nenhum mapa chega perto). */
const MAX_COORD = 10_000;

/** Lê dados de fora: devolve null se não for um save que o jogo saiba usar. */
export function sanitizeSave(raw: unknown, knownMap: (id: string) => boolean): SaveGame | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.map !== 'string' || !knownMap(r.map)) return null;
  const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
  if (![r.x, r.y, r.z].every((v) => num(v) && Math.abs(v) < MAX_COORD)) return null;
  const pin = sanitizePin(r.pin, knownMap);
  return {
    map: r.map,
    x: r.x as number,
    y: r.y as number,
    z: r.z as number,
    facing: num(r.facing) ? r.facing : 0,
    dish: num(r.dish) ? Math.min(1, Math.max(0, r.dish)) : 1,
    savedAt: num(r.savedAt) ? r.savedAt : 0,
    ...(pin ? { pin } : {}),
    ...(typeof r.objective === 'string' && r.objective.length <= 64 ? { objective: r.objective } : {}),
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

  write(save: SaveGame): void {
    try {
      this.storage?.setItem(STORAGE_KEY, JSON.stringify(save));
    } catch {
      // Sem espaço ou navegação privada: o progresso vale só nesta sessão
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
