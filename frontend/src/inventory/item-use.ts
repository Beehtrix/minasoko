import type { Health } from '../player/health';
import type { Inventory } from './inventory';

/** O que um item pode mexer ao ser usado. Cresce conforme os itens pedirem (Mogu, inimigos...). */
export interface ItemUseContext {
  health: Health;
  inventory: Inventory;
}

/** Usa o item; devolve se foi usado de fato (um consumível só se gasta se for). */
export type ItemUse = (ctx: ItemUseContext) => boolean;

/** O resultado de apertar "Usar": nada na mão, item sem uso, não deu agora, ou usou. */
export type UseResult = 'empty' | 'inert' | 'refused' | 'used';

const USES = new Map<string, ItemUse>();

/** O que um item faz ao ser usado. Cada item novo traz o seu (um arquivo pequeno, sem mexer no main). */
export function registerUse(id: string, use: ItemUse): void {
  USES.set(id, use);
}

/** Usa o item escolhido na barra. Consumível usado gasta um. */
export function useSelected(ctx: ItemUseContext): UseResult {
  const def = ctx.inventory.selectedItem;
  if (!def) return 'empty';
  const use = USES.get(def.id);
  if (!use) return 'inert';
  if (!use(ctx)) return 'refused';
  if (def.kind === 'consumable') ctx.inventory.consumeSelected(1);
  return 'used';
}

/** Os usos dos itens de teste (data/items.ts, DEV_ITEMS). */
export function registerDevUses(): void {
  registerUse('dev-riceball', ({ health }) => {
    if (health.dead || health.current >= health.max) return false;
    health.heal(2);
    return true;
  });
}
