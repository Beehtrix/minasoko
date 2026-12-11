/**
 * O catálogo de itens: o que cada um é, quanto cabe numa pilha e como aparece. Os itens do jogo
 * entram em GAME_ITEMS um por vez (a lista planejada está em docs/design/mechanics.md, na seção
 * "Vida, checkpoints e itens"). O que cada item faz ao ser usado fica em inventory/item-use.ts.
 */

/** ferramenta (usa e fica), consumível (usa e gasta), material (só se carrega), chave (aba à parte). */
export type ItemKind = 'tool' | 'consumable' | 'material' | 'key';

export interface ItemDef {
  readonly id: string;
  /** Nome na tela, em pt-BR. */
  readonly name: string;
  readonly kind: ItemKind;
  /** Quantos cabem num espaço (itens-chave: sempre 1). */
  readonly maxStack: number;
  /** O que se desenha no espaço: um caractere (kanji) a pincel, até o item ganhar arte própria. */
  readonly icon: string;
  /** Uma frase sobre o item, na tela do inventário. */
  readonly description: string;
}

const ITEMS = new Map<string, ItemDef>();

/** Põe itens no catálogo (os do jogo e, em desenvolvimento, os de teste). */
export function registerItems(defs: readonly ItemDef[]): void {
  for (const def of defs) ITEMS.set(def.id, def.kind === 'key' ? { ...def, maxStack: 1 } : def);
}

/** O item com esse id, se existir. */
export function itemDef(id: string): ItemDef | undefined {
  return ITEMS.get(id);
}

/** Todos os itens do catálogo. */
export function allItems(): ItemDef[] {
  return [...ITEMS.values()];
}

/** Os itens do jogo. */
export const GAME_ITEMS: readonly ItemDef[] = [
  {
    id: 'onigiri',
    name: 'Onigiri',
    kind: 'consumable',
    maxStack: 16,
    icon: '飯',
    description: 'Bolinho de arroz embrulhado em folha. Cura 1 pincelada.',
  },
  {
    id: 'cucumber',
    name: 'Pepino',
    kind: 'consumable',
    maxStack: 8,
    icon: '瓜',
    description: 'O petisco preferido do Mogu. Perto dele, enche um pouco o prato e ele pula de alegria.',
  },
];

/**
 * Itens de teste, só para desenvolvimento (o painel de debug dá e o build não os registra): servem
 * para ver as pilhas, uma ferramenta que não se gasta e a aba de itens-chave.
 */
export const DEV_ITEMS: readonly ItemDef[] = [
  { id: 'dev-stone', name: 'Pedra de teste', kind: 'material', maxStack: 16, icon: '石', description: 'Só para testar pilhas. Não faz nada.' },
  { id: 'dev-charm', name: 'Amuleto de teste', kind: 'tool', maxStack: 1, icon: '守', description: 'Uma ferramenta que não se gasta. Não faz nada.' },
  { id: 'dev-key', name: 'Chave de teste', kind: 'key', maxStack: 1, icon: '鍵', description: 'Um item-chave: fica na aba à parte.' },
];
