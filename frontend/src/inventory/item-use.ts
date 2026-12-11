import type { Health } from '../player/health';
import type { Inventory } from './inventory';

/** O Mogu, para quem dá comida a ele: o prato (0 a 1) e a alegria de ganhar. */
export interface MoguFeeding {
  dish: number;
  cheer(): void;
}

/** O que um item pode mexer ao ser usado. Cresce conforme os itens pedirem (inimigos...). */
export interface ItemUseContext {
  health: Health;
  inventory: Inventory;
  /** O Mogu, se estiver perto da Nagi (a até `itemUseConfig.moguReach`); senão, null. */
  mogu?: MoguFeeding | null;
}

export const itemUseConfig = {
  /** Pontos de vida que o onigiri cura (1 pincelada). */
  onigiriHeal: 2,
  /** Quanto do prato do Mogu o pepino enche. */
  cucumberDish: 0.35,
  /** O Mogu precisa estar a até isto (m) para ganhar o pepino. */
  moguReach: 4,
};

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

/** O que os itens do jogo (data/items.ts, GAME_ITEMS) fazem. */
export function registerGameUses(): void {
  // Onigiri: cura; com a vida cheia não se gasta
  registerUse('onigiri', ({ health }) => {
    if (health.dead || health.current >= health.max) return false;
    health.heal(itemUseConfig.onigiriHeal);
    return true;
  });
  // Pepino: para o Mogu, se ele estiver perto (mesmo de prato cheio, ele fica feliz)
  registerUse('cucumber', ({ mogu }) => {
    if (!mogu) return false;
    mogu.dish = Math.min(1, mogu.dish + itemUseConfig.cucumberDish);
    mogu.cheer();
    return true;
  });
}
