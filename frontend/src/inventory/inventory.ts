import { itemDef, type ItemDef } from '../data/items';

/** Espaços da barra de atalhos (teclas 1–9). */
export const HOTBAR_SLOTS = 9;
/** Espaços da mochila (3 fileiras de 9). */
export const BACKPACK_SLOTS = 27;
/** Todos os espaços: de 0 a 8 a barra, de 9 a 35 a mochila. */
export const TOTAL_SLOTS = HOTBAR_SLOTS + BACKPACK_SLOTS;

export interface ItemStack {
  id: string;
  count: number;
}

/** Como achar um item pelo id (o catálogo do jogo, ou outro nos testes). */
export type Catalog = (id: string) => ItemDef | undefined;

/** O inventário como vai no save. */
export interface InventoryData {
  slots: (ItemStack | null)[];
  selected: number;
  keys: string[];
  /** Moedas (mon), num contador à parte. */
  mon?: number;
}

/** O máximo de moedas que um save aceita (só para não guardar lixo). */
const MAX_MON = 999_999;

export const isHotbar = (slot: number): boolean => slot >= 0 && slot < HOTBAR_SLOTS;

/**
 * O que a Nagi carrega, no jeito do Minecraft: 36 espaços com pilhas (os 9 primeiros são a barra de
 * atalhos, os outros a mochila) e um espaço escolhido na barra. Os itens-chave ficam numa lista à
 * parte, sem ocupar espaço. Na tela do inventário existe ainda a "pilha na mão" (`cursor`): o que
 * foi pego com o mouse e ainda não foi solto.
 */
export class Inventory {
  readonly slots: (ItemStack | null)[] = new Array(TOTAL_SLOTS).fill(null);
  readonly keyItems: string[] = [];
  /** Moedas (mon): fora dos espaços, num contador à parte. */
  private coins = 0;
  /** A pilha na mão, na tela do inventário. */
  cursor: ItemStack | null = null;
  /** De que espaço saiu o que está na mão (para voltar para lá ao fechar a tela). */
  private cursorFrom: number | null = null;
  private chosen = 0;
  private readonly listeners: (() => void)[] = [];

  constructor(private readonly catalog: Catalog = itemDef) {}

  // --- Barra de atalhos ---

  get selected(): number {
    return this.chosen;
  }

  select(slot: number): void {
    if (!isHotbar(slot) || slot === this.chosen) return;
    this.chosen = slot;
    this.changed();
  }

  /** Anda na barra (roda do mouse, d-pad), dando a volta nas pontas. */
  cycle(step: number): void {
    if (step === 0) return;
    this.select((((this.chosen + Math.sign(step)) % HOTBAR_SLOTS) + HOTBAR_SLOTS) % HOTBAR_SLOTS);
  }

  get selectedStack(): ItemStack | null {
    return this.slots[this.chosen];
  }

  /** O item escolhido na barra, se houver. */
  get selectedItem(): ItemDef | null {
    const stack = this.selectedStack;
    return stack ? (this.catalog(stack.id) ?? null) : null;
  }

  // --- Pegar e gastar ---

  /**
   * Guarda `n` do item e devolve quanto sobrou (sem espaço). Como no Minecraft: primeiro completa as
   * pilhas que já existem (barra, depois mochila), depois ocupa os espaços vazios na mesma ordem.
   * Item-chave vai para a lista à parte (um de cada).
   */
  add(id: string, n = 1): number {
    const def = this.catalog(id);
    // Item que vale na hora (selo, moedas) não se guarda: o efeito é de quem o pega
    if (!def || def.instant || n <= 0) return Math.max(0, n);
    if (def.kind === 'key') {
      if (this.keyItems.includes(id)) return n;
      this.keyItems.push(id);
      this.changed();
      return n - 1;
    }
    let left = Math.floor(n);
    for (const stack of this.slots) {
      if (left === 0) break;
      if (stack?.id !== id || stack.count >= def.maxStack) continue;
      const put = Math.min(left, def.maxStack - stack.count);
      stack.count += put;
      left -= put;
    }
    for (let i = 0; i < TOTAL_SLOTS && left > 0; i++) {
      if (this.slots[i]) continue;
      const put = Math.min(left, def.maxStack);
      this.slots[i] = { id, count: put };
      left -= put;
    }
    if (left !== n) this.changed();
    return left;
  }

  /** Tira até `n` do item (da mochila para a barra, para a barra durar mais); devolve quanto tirou. */
  remove(id: string, n = 1): number {
    const def = this.catalog(id);
    if (def?.kind === 'key') {
      const i = this.keyItems.indexOf(id);
      if (i < 0 || n <= 0) return 0;
      this.keyItems.splice(i, 1);
      this.changed();
      return 1;
    }
    let left = Math.floor(n);
    for (let i = TOTAL_SLOTS - 1; i >= 0 && left > 0; i--) {
      const stack = this.slots[i];
      if (stack?.id !== id) continue;
      const take = Math.min(left, stack.count);
      stack.count -= take;
      left -= take;
      if (stack.count === 0) this.slots[i] = null;
    }
    const taken = Math.floor(n) - left;
    if (taken > 0) this.changed();
    return taken;
  }

  /**
   * Troca o item `from` por `to` no mesmo espaço (a cabaça cheia vira vazia, e de volta), mantendo a
   * pilha onde está. Procura primeiro o espaço escolhido na barra. Devolve se trocou.
   */
  replace(from: string, to: string): boolean {
    if (!this.catalog(to)) return false;
    const order = [this.chosen, ...this.slots.keys()];
    const i = order.find((k) => this.slots[k]?.id === from);
    if (i === undefined) return false;
    const stack = this.slots[i]!;
    this.slots[i] = { id: to, count: Math.min(stack.count, this.maxOf(to)) };
    this.changed();
    return true;
  }

  // --- Moedas ---

  get mon(): number {
    return this.coins;
  }

  /** Soma (ou, negativo, gasta) moedas; nunca abaixo de zero. */
  addMon(n: number): void {
    const next = Math.max(0, Math.floor(this.coins + n));
    if (next === this.coins) return;
    this.coins = next;
    this.changed();
  }

  /** Gasta `n` do espaço escolhido na barra. */
  consumeSelected(n = 1): boolean {
    const stack = this.selectedStack;
    if (!stack || stack.count < n) return false;
    stack.count -= n;
    if (stack.count === 0) this.slots[this.chosen] = null;
    this.changed();
    return true;
  }

  count(id: string): number {
    if (this.keyItems.includes(id)) return 1;
    return this.slots.reduce((sum, s) => sum + (s?.id === id ? s.count : 0), 0);
  }

  has(id: string): boolean {
    return this.count(id) > 0;
  }

  /** Nada nos espaços nem na lista de itens-chave. */
  get empty(): boolean {
    return this.keyItems.length === 0 && this.slots.every((s) => !s);
  }

  /**
   * Larga um (ou a pilha toda, com `all`) do espaço `slot` no chão. `sink` põe no mundo e diz se deu;
   * se não der (sem chão, fora do mundo aberto), nada sai do inventário. Devolve o que saiu.
   */
  dropFromSlot(slot: number, all: boolean, sink: (stack: ItemStack) => boolean): ItemStack | null {
    if (!this.valid(slot)) return null;
    const stack = this.slots[slot];
    if (!stack) return null;
    const out = { id: stack.id, count: all ? stack.count : 1 };
    if (!sink(out)) return null;
    stack.count -= out.count;
    if (stack.count === 0) this.slots[slot] = null;
    this.changed();
    return out;
  }

  /** Larga o que está na mão (tela do inventário): um, ou tudo com `all`. */
  dropCursor(all: boolean, sink: (stack: ItemStack) => boolean): ItemStack | null {
    const hand = this.cursor;
    if (!hand) return null;
    const out = { id: hand.id, count: all ? hand.count : 1 };
    if (!sink(out)) return null;
    hand.count -= out.count;
    if (hand.count === 0) this.cursor = null;
    this.changed();
    return out;
  }

  // --- Tela do inventário ---

  /**
   * Clique (botão esquerdo, ou Enter) num espaço: com a mão vazia pega a pilha; com algo na mão,
   * solta no vazio, junta no mesmo item (o que não couber continua na mão) ou troca com o outro.
   */
  click(slot: number): void {
    if (!this.valid(slot)) return;
    const here = this.slots[slot];
    const hand = this.cursor;
    if (!hand && !here) return;
    if (!hand) {
      this.cursor = here;
      this.cursorFrom = slot;
      this.slots[slot] = null;
    } else if (!here) {
      this.slots[slot] = hand;
      this.cursor = null;
    } else if (here.id === hand.id) {
      const room = this.maxOf(here.id) - here.count;
      const put = Math.min(room, hand.count);
      here.count += put;
      hand.count -= put;
      if (hand.count === 0) this.cursor = null;
    } else {
      this.slots[slot] = hand;
      this.cursor = here;
      this.cursorFrom = slot;
    }
    this.changed();
  }

  /**
   * Clique direito: com a mão vazia pega metade da pilha (arredondada para cima); com algo na mão,
   * põe um só no vazio ou no mesmo item; em outro item, troca.
   */
  rightClick(slot: number): void {
    if (!this.valid(slot)) return;
    const here = this.slots[slot];
    const hand = this.cursor;
    if (!hand) {
      if (!here) return;
      const take = Math.ceil(here.count / 2);
      this.cursor = { id: here.id, count: take };
      this.cursorFrom = slot;
      here.count -= take;
      if (here.count === 0) this.slots[slot] = null;
    } else if (!here) {
      this.slots[slot] = { id: hand.id, count: 1 };
      this.dropOneFromHand();
    } else if (here.id === hand.id) {
      if (here.count >= this.maxOf(here.id)) return;
      here.count += 1;
      this.dropOneFromHand();
    } else {
      this.slots[slot] = hand;
      this.cursor = here;
      this.cursorFrom = slot;
    }
    this.changed();
  }

  /**
   * Shift+clique: manda a pilha da barra para a mochila, ou da mochila para a barra (juntando nas
   * pilhas do mesmo item primeiro). O que não couber fica onde estava.
   */
  quickMove(slot: number): void {
    if (!this.valid(slot)) return;
    const stack = this.slots[slot];
    if (!stack) return;
    const [from, to] = isHotbar(slot) ? [HOTBAR_SLOTS, TOTAL_SLOTS] : [0, HOTBAR_SLOTS];
    const max = this.maxOf(stack.id);
    const before = stack.count;
    for (let i = from; i < to && stack.count > 0; i++) {
      const other = this.slots[i];
      if (other?.id !== stack.id || other.count >= max) continue;
      const put = Math.min(stack.count, max - other.count);
      other.count += put;
      stack.count -= put;
    }
    for (let i = from; i < to && stack.count > 0; i++) {
      if (this.slots[i]) continue;
      this.slots[i] = { id: stack.id, count: stack.count };
      stack.count = 0;
    }
    if (stack.count === 0) this.slots[slot] = null;
    if (stack.count !== before) this.changed();
  }

  /** Tecla de número com o mouse sobre um espaço: troca esse espaço com o espaço `hotbar` da barra. */
  swapWithHotbar(slot: number, hotbar: number): void {
    if (!this.valid(slot) || !isHotbar(hotbar) || slot === hotbar) return;
    [this.slots[slot], this.slots[hotbar]] = [this.slots[hotbar], this.slots[slot]];
    this.changed();
  }

  /**
   * Fechando a tela, o que está na mão volta para o inventário: para o espaço de onde saiu, se ele
   * estiver vazio ou com o mesmo item; senão, para onde couber. Sempre cabe: nada entra com a tela
   * aberta, então os espaços de onde a pilha saiu ainda estão lá.
   */
  returnCursor(): void {
    const hand = this.cursor;
    if (!hand) return;
    this.cursor = null;
    const from = this.cursorFrom;
    this.cursorFrom = null;
    if (from !== null && this.valid(from)) {
      const there = this.slots[from];
      if (!there) {
        this.slots[from] = { id: hand.id, count: hand.count };
        hand.count = 0;
      } else if (there.id === hand.id) {
        const put = Math.min(this.maxOf(hand.id) - there.count, hand.count);
        there.count += put;
        hand.count -= put;
      }
    }
    const left = hand.count > 0 ? this.add(hand.id, hand.count) : 0;
    // Item que saiu do catálogo (não deveria acontecer): some
    if (left > 0 && this.catalog(hand.id)) console.warn(`Sem espaço para ${left} ${hand.id}`);
    this.changed();
  }

  // --- Save ---

  serialize(): InventoryData {
    return {
      slots: this.slots.map((s) => (s ? { ...s } : null)),
      selected: this.chosen,
      keys: [...this.keyItems],
      mon: this.coins,
    };
  }

  load(data: InventoryData | null): void {
    this.slots.fill(null);
    this.keyItems.length = 0;
    this.cursor = null;
    this.chosen = 0;
    this.coins = 0;
    if (data) {
      data.slots.forEach((s, i) => (this.slots[i] = s ? { ...s } : null));
      this.keyItems.push(...data.keys);
      this.chosen = data.selected;
      this.coins = data.mon ?? 0;
    }
    this.changed();
  }

  /** Jogo novo: nada na mão nem na mochila, e a bolsa vazia. */
  clear(): void {
    this.load(null);
  }

  onChange(fn: () => void): void {
    this.listeners.push(fn);
  }

  private valid(slot: number): boolean {
    return Number.isInteger(slot) && slot >= 0 && slot < TOTAL_SLOTS;
  }

  private maxOf(id: string): number {
    return this.catalog(id)?.maxStack ?? 1;
  }

  private dropOneFromHand(): void {
    if (!this.cursor) return;
    this.cursor.count -= 1;
    if (this.cursor.count === 0) this.cursor = null;
  }

  private changed(): void {
    for (const fn of this.listeners) fn();
  }
}

/**
 * Lê um inventário vindo de fora (save). Item que não existe mais some, pilha passa do máximo fica no
 * máximo, espaço estragado fica vazio; só um inventário sem forma nenhuma vira null.
 */
export function sanitizeInventory(raw: unknown, catalog: Catalog = itemDef): InventoryData | null {
  if (typeof raw !== 'object' || raw === null) return null;
  const r = raw as Record<string, unknown>;
  if (!Array.isArray(r.slots)) return null;
  const slots: (ItemStack | null)[] = new Array(TOTAL_SLOTS).fill(null);
  r.slots.slice(0, TOTAL_SLOTS).forEach((s, i) => {
    if (typeof s !== 'object' || s === null) return;
    const { id, count } = s as Record<string, unknown>;
    const def = typeof id === 'string' ? catalog(id) : undefined;
    if (!def || def.kind === 'key' || def.instant || typeof count !== 'number' || !Number.isFinite(count) || count < 1) return;
    slots[i] = { id: def.id, count: Math.min(def.maxStack, Math.floor(count)) };
  });
  const keys: string[] = [];
  if (Array.isArray(r.keys)) {
    for (const k of r.keys) if (typeof k === 'string' && catalog(k)?.kind === 'key' && !keys.includes(k)) keys.push(k);
  }
  const selected = typeof r.selected === 'number' && isHotbar(r.selected) && Number.isInteger(r.selected) ? r.selected : 0;
  const mon = typeof r.mon === 'number' && Number.isFinite(r.mon) ? Math.min(MAX_MON, Math.max(0, Math.floor(r.mon))) : 0;
  return { slots, selected, keys, mon };
}
