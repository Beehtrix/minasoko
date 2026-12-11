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

/** O gesto da Nagi ao usar um item (player/nagi-clips.ts): comer, ou dar ao Mogu. */
export type ItemGesture = 'eat' | 'offer';

/**
 * O que um item faz ao ser usado. `can` decide na hora do botão (a recusa é imediata); `apply` é o
 * efeito, que acontece no instante certo do gesto (`gesture`), um pouco depois.
 */
export interface ItemUse {
  can(ctx: ItemUseContext): boolean;
  apply(ctx: ItemUseContext): void;
  gesture?: ItemGesture;
}

/**
 * Um uso já aceito, esperando o gesto. `run` aplica o efeito e gasta o item (se ainda fizer
 * sentido: a vida pode ter enchido, o item pode ter sido largado no meio); devolve se aplicou.
 */
export interface PendingUse {
  readonly item: string;
  readonly gesture: ItemGesture | null;
  run(): boolean;
}

/** O resultado de apertar "Usar": nada na mão, item sem uso, não deu agora, ou usou. */
export type UseResult = 'empty' | 'inert' | 'refused' | 'used';

const USES = new Map<string, ItemUse>();

/** O que um item faz ao ser usado. Cada item novo traz o seu (um arquivo pequeno, sem mexer no main). */
export function registerUse(id: string, use: ItemUse): void {
  USES.set(id, use);
}

/**
 * Usa o item escolhido na barra. Aceito, o uso vai para `perform`, que toca o gesto e chama `run` na
 * deixa; sem `perform`, o efeito é na hora. Consumível usado gasta um.
 */
export function useSelected(ctx: ItemUseContext, perform: (use: PendingUse) => void = (u) => void u.run()): UseResult {
  const def = ctx.inventory.selectedItem;
  if (!def) return 'empty';
  const use = USES.get(def.id);
  if (!use) return 'inert';
  if (!use.can(ctx)) return 'refused';
  perform({
    item: def.id,
    gesture: use.gesture ?? null,
    run: () => {
      if (!ctx.inventory.has(def.id) || !use.can(ctx)) return false;
      use.apply(ctx);
      if (def.kind === 'consumable') ctx.inventory.remove(def.id, 1);
      return true;
    },
  });
  return 'used';
}

/** O que os itens do jogo (data/items.ts, GAME_ITEMS) fazem. */
export function registerGameUses(): void {
  // Onigiri: cura; com a vida cheia não se gasta
  registerUse('onigiri', {
    gesture: 'eat',
    can: ({ health }) => !health.dead && health.current < health.max,
    apply: ({ health }) => health.heal(itemUseConfig.onigiriHeal),
  });
  // Pepino: para o Mogu, se ele estiver perto (mesmo de prato cheio, ele fica feliz)
  registerUse('cucumber', {
    gesture: 'offer',
    can: ({ mogu }) => !!mogu,
    apply: ({ mogu }) => {
      mogu!.dish = Math.min(1, mogu!.dish + itemUseConfig.cucumberDish);
      mogu!.cheer();
    },
  });
}
