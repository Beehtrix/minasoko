import type { SettingsStorage } from '../core/settings';
import { TOTAL_SLOTS } from '../inventory/inventory';
import { VILLAGE_REQUESTS } from '../story/quest-log';
import { VILLAGER_ACTS } from '../villagers/villager-acts';

/**
 * As conquistas: marcos do jogo contados por contadores. Cada uma olha um contador e se desbloqueia
 * quando ele chega à meta. Valem para quem joga, não para um jogo salvo: ficam guardadas à parte
 * e não somem com "Jogo novo". Só a conta: quem desenha é a aba Conquistas e o aviso na tela.
 */

/** Os contadores: o que o jogo conta (ou informa) às conquistas. */
export type FeatCounter =
  | 'goal:vila'
  | 'goal:santuario'
  | 'goal:chave'
  | 'goal:templo'
  | 'goal:sapatos'
  | 'goal:abade'
  | 'goal:iwane'
  | 'met'
  | 'given'
  | 'requests'
  | 'kindled'
  | 'mon'
  | 'filled'
  | 'fedMogu'
  | 'inkSeal'
  | 'returned'
  /** A defesa (combat/defense.ts): aparos bem feitos e esquivas perfeitas. */
  | 'parried'
  | 'perfectDodge';

export interface FeatDef {
  id: string;
  name: string;
  /** Um kanji para o selo. */
  kanji: string;
  description: string;
  counter: FeatCounter;
  /** Quanto o contador precisa marcar (1 se faltar). */
  goal?: number;
  /** Escondida até sair: nome e descrição aparecem como "???". */
  hidden?: boolean;
}

/** A lista inicial: só eventos que o jogo já tem. */
export const ACHIEVEMENTS: readonly FeatDef[] = [
  { id: 'ponte', name: 'Do outro lado da ponte', kanji: '橋', description: 'Chegar à vila de Minasoko.', counter: 'goal:vila' },
  { id: 'morro', name: 'Degraus do morro', kanji: '社', description: 'Subir ao santuário do morro.', counter: 'goal:santuario' },
  { id: 'chave', name: 'Chave verde de limo', kanji: '鍵', description: 'Achar a chave do templo no porão afundado.', counter: 'goal:chave' },
  { id: 'templo', name: 'O portão afundado', kanji: '門', description: 'Abrir o portão do Templo dos Sinos Afundados.', counter: 'goal:templo' },
  { id: 'sapatos', name: 'Passos sobre a água', kanji: '蜘', description: 'Recuperar os sapatos mizugumo do clã.', counter: 'goal:sapatos' },
  { id: 'abade', name: 'O sino rachado', kanji: '鐘', description: 'Vencer o Abade no Salão dos Sinos.', counter: 'goal:abade' },
  { id: 'iwane', name: 'Rumo a Iwane', kanji: '岩', description: 'Chegar a Iwane pelo portão do norte.', counter: 'goal:iwane' },
  { id: 'vizinhanca', name: 'Boa vizinhança', kanji: '隣', description: 'Cumprimentar gente de todos os ofícios da vila.', counter: 'met', goal: VILLAGER_ACTS.length },
  { id: 'mao-aberta', name: 'Mão aberta', kanji: '贈', description: 'Dar um presente a um aldeão.', counter: 'given' },
  { id: 'generosa', name: 'Generosa', kanji: '恩', description: 'Atender a todos os pedidos da vila.', counter: 'requests', goal: VILLAGE_REQUESTS.length },
  { id: 'chamas', name: 'Guardiã das chamas', kanji: '灯', description: 'Acender 5 lanternas.', counter: 'kindled', goal: 5 },
  { id: 'bolsa', name: 'Bolsa pesada', kanji: '文', description: 'Juntar 100 mon.', counter: 'mon', goal: 100 },
  { id: 'mochila', name: 'Mochila cheia', kanji: '荷', description: 'Ocupar todos os espaços da mochila e da barra.', counter: 'filled', goal: TOTAL_SLOTS },
  { id: 'mogu', name: 'Amiga do Mogu', kanji: '河', description: 'Oferecer algo ao Mogu: um pepino, água para o prato.', counter: 'fedMogu' },
  { id: 'selo', name: 'Selo de tinta', kanji: '墨', description: 'Aumentar a vida com um selo de tinta.', counter: 'inkSeal' },
  { id: 'aparo', name: 'Aço que cede', kanji: '弾', description: 'Aparar 10 golpes no tempo certo.', counter: 'parried', goal: 10 },
  { id: 'esquiva', name: 'Por um fio', kanji: '躱', description: 'Rolar no último instante 5 vezes: esquivas perfeitas.', counter: 'perfectDodge', goal: 5 },
  { id: 'distraida', name: 'Distraída', kanji: '忘', description: 'Um aldeão devolveu algo que a Nagi deixou cair.', counter: 'returned', hidden: true },
];

/** Uma conquista como a tela mostra. */
export interface FeatView {
  def: FeatDef;
  unlocked: boolean;
  /** Quanto o contador marca, até a meta. */
  progress: number;
  goal: number;
}

interface FeatData {
  unlocked: string[];
  counters: Partial<Record<FeatCounter, number>>;
}

const STORAGE_KEY = 'minasoko.achievements.v1';
const COUNTERS = new Set<string>(ACHIEVEMENTS.map((a) => a.counter));

export class AchievementTracker {
  private readonly unlocked = new Set<string>();
  private readonly counters = new Map<FeatCounter, number>();
  private readonly listeners: ((def: FeatDef) => void)[] = [];

  constructor(
    private readonly storage: SettingsStorage | null,
    private readonly list: readonly FeatDef[] = ACHIEVEMENTS,
  ) {
    try {
      const raw = storage?.getItem(STORAGE_KEY);
      const data = raw ? (JSON.parse(raw) as Partial<FeatData>) : null;
      if (data && Array.isArray(data.unlocked)) for (const id of data.unlocked) if (list.some((a) => a.id === id)) this.unlocked.add(id);
      if (data && typeof data.counters === 'object' && data.counters) {
        for (const [k, v] of Object.entries(data.counters)) {
          if (COUNTERS.has(k) && typeof v === 'number' && Number.isFinite(v) && v > 0) this.counters.set(k as FeatCounter, Math.floor(v));
        }
      }
    } catch {
      // Dado estragado: começa do zero
    }
  }

  /** Avisa quando uma conquista sai (uma chamada por conquista). */
  onUnlock(fn: (def: FeatDef) => void): void {
    this.listeners.push(fn);
  }

  /** Soma `n` ao contador (um evento: acendeu uma lanterna, deu um presente). */
  bump(counter: FeatCounter, n = 1): void {
    this.set(counter, (this.counters.get(counter) ?? 0) + n);
  }

  /** Informa quanto o contador marca agora (um estado: mon na bolsa, espaços ocupados). Nunca desce. */
  report(counter: FeatCounter, value: number): void {
    if (value > (this.counters.get(counter) ?? 0)) this.set(counter, value);
  }

  has(id: string): boolean {
    return this.unlocked.has(id);
  }

  get unlockedCount(): number {
    return this.list.filter((a) => this.unlocked.has(a.id)).length;
  }

  get total(): number {
    return this.list.length;
  }

  /** Todas, na ordem da lista, com o andamento. */
  views(): FeatView[] {
    return this.list.map((def) => {
      const goal = def.goal ?? 1;
      return { def, unlocked: this.unlocked.has(def.id), progress: Math.min(goal, this.counters.get(def.counter) ?? 0), goal };
    });
  }

  /** Esquece tudo, só na memória ("Apagar todos os dados" tira a chave do armazenamento depois). */
  clear(): void {
    this.unlocked.clear();
    this.counters.clear();
  }

  private set(counter: FeatCounter, value: number): void {
    this.counters.set(counter, value);
    const fresh = this.list.filter((a) => a.counter === counter && !this.unlocked.has(a.id) && value >= (a.goal ?? 1));
    for (const a of fresh) this.unlocked.add(a.id);
    this.persist();
    for (const a of fresh) for (const fn of this.listeners) fn(a);
  }

  private persist(): void {
    const data: FeatData = { unlocked: [...this.unlocked], counters: Object.fromEntries(this.counters) };
    try {
      this.storage?.setItem(STORAGE_KEY, JSON.stringify(data));
    } catch {
      // Sem armazenamento: as conquistas valem só nesta sessão
    }
  }
}
