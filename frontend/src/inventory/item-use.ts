import { healthConfig } from '../data/config';
import type { Health } from '../player/health';
import type { Inventory } from './inventory';

/** O Mogu, para quem dá comida a ele: o prato (0 a 1) e a alegria de ganhar. */
export interface MoguFeeding {
  dish: number;
  cheer(): void;
}

/** A lanterna de papel que a Nagi leva presa à faixa: acesa ou não, e se dá para acender agora. */
export interface CarriedLantern {
  lit: boolean;
  /** Na água funda ou montada no Mogu, não acende. */
  readonly canLight: boolean;
}

/** O que um item pode mexer ao ser usado. Cresce conforme os itens pedirem (inimigos...). */
export interface ItemUseContext {
  health: Health;
  inventory: Inventory;
  /** O Mogu, se estiver perto da Nagi (a até `itemUseConfig.moguReach`); senão, null. */
  mogu?: MoguFeeding | null;
  /** A lanterna de papel (quem a tem no inventário a leva presa à faixa). */
  lantern?: CarriedLantern | null;
  /** Quem joga a kunai (combat/kunai.ts). */
  kunai?: { canThrow(): boolean; throw(): boolean } | null;
  /** As ferramentas da barra, por item (a pedrinha, a bomba de fumaça, os estrepes, o dardo de sono). */
  tools?: { can(id: string): boolean; use(id: string): boolean } | null;
  /** A máscara kawauso (player/kawauso-mask.ts): pôr e tirar. */
  mask?: { canToggle(): boolean; toggle(): boolean } | null;
}

/** O que um item que vale na hora (o selo de tinta, as moedas) mexe ao ser pego. */
export interface PickupEffectContext {
  health: Health;
  inventory: Inventory;
}

export const itemUseConfig = {
  /** Pontos de vida que o onigiri cura (1 pincelada). */
  onigiriHeal: 2,
  /** Quanto do prato do Mogu o pepino enche. */
  cucumberDish: 0.35,
  /** O Mogu precisa estar a até isto (m) para ganhar o pepino. */
  moguReach: 4,
  /** Pontos que o peixe assado cura (2 pinceladas). */
  fishHeal: 4,
  /** O chá de ervas: pontos curados aos poucos, em tantos segundos. */
  teaHeal: 4,
  teaSeconds: 12,
  /** A cabaça só se gasta com o prato abaixo disto (cheio, ela guarda a água). */
  gourdBelow: 0.95,
  /** A cabaça vazia enche com a Nagi em água a partir desta profundidade (m) nos pés. */
  gourdRefillDepth: 0.25,
  /** O círculo (m) da luz da lanterna de papel acesa, que o Mogu evita. */
  lanternRadius: 3,
};

/**
 * O gesto da Nagi ao usar um item (player/nagi-clips.ts): comer, dar ao Mogu, acender, jogar, soprar
 * a zarabatana, jogar por baixo.
 */
export type ItemGesture = 'eat' | 'offer' | 'kindle' | 'throw' | 'blow' | 'scatter';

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
const PICKUP_EFFECTS = new Map<string, (ctx: PickupEffectContext, count: number) => void>();

/** O que um item faz ao ser usado. Cada item novo traz o seu (um arquivo pequeno, sem mexer no main). */
export function registerUse(id: string, use: ItemUse): void {
  USES.set(id, use);
}

/** O item tem uso (algo acontece ao apertar Usar)? */
export function hasUse(id: string): boolean {
  return USES.has(id);
}

/** O que um item que vale na hora faz ao ser pego (data/items.ts, `instant`). */
export function registerPickupEffect(id: string, effect: (ctx: PickupEffectContext, count: number) => void): void {
  PICKUP_EFFECTS.set(id, effect);
}

/**
 * Pega `count` de um item que vale na hora: aplica o efeito e devolve quanto sobrou no chão (0); um
 * item comum não é com ele (devolve null, e vai para o inventário).
 */
export function takeInstant(ctx: PickupEffectContext, id: string, count: number): number | null {
  const effect = PICKUP_EFFECTS.get(id);
  if (!effect) return null;
  effect(ctx, count);
  return 0;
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

/**
 * Usa um item-chave (pela aba de itens-chave do inventário: eles não ficam na barra). Como
 * `useSelected`, mas pelo id; item-chave não se gasta.
 */
export function useKey(ctx: ItemUseContext, id: string, perform: (use: PendingUse) => void = (u) => void u.run()): UseResult {
  if (!ctx.inventory.has(id)) return 'empty';
  const use = USES.get(id);
  if (!use) return 'inert';
  if (!use.can(ctx)) return 'refused';
  perform({
    item: id,
    gesture: use.gesture ?? null,
    run: () => {
      if (!ctx.inventory.has(id) || !use.can(ctx)) return false;
      use.apply(ctx);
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
  const hurt = ({ health }: ItemUseContext): boolean => !health.dead && health.current < health.max;
  // Peixe assado: cura 2 pinceladas
  registerUse('grilled-fish', { gesture: 'eat', can: hurt, apply: ({ health }) => health.heal(itemUseConfig.fishHeal) });
  // Chá de ervas: cura aos poucos, e ela segue andando; um chá por vez
  registerUse('herb-tea', {
    gesture: 'eat',
    can: (ctx) => hurt(ctx) && !ctx.health.soothing,
    apply: ({ health }) => health.soothe(itemUseConfig.teaHeal, itemUseConfig.teaSeconds),
  });
  // Água da fonte termal: vida cheia
  registerUse('hot-spring-water', { gesture: 'eat', can: hurt, apply: ({ health }) => health.heal(health.max) });
  // Cabaça d'água: enche o prato do Mogu, longe da água, e fica vazia (enche de novo na água)
  registerUse('gourd', {
    gesture: 'offer',
    can: ({ mogu }) => !!mogu && mogu.dish < itemUseConfig.gourdBelow,
    apply: ({ mogu, inventory }) => {
      mogu!.dish = 1;
      mogu!.cheer();
      inventory.replace('gourd', 'gourd-empty');
    },
  });
  // Lanterna de papel: acende (e apaga) a que ela leva presa à faixa
  registerUse('paper-lantern', {
    gesture: 'kindle',
    can: ({ lantern }) => !!lantern && (lantern.lit || lantern.canLight),
    apply: ({ lantern }) => {
      lantern!.lit = !lantern!.lit;
    },
  });
  // Kunai: sai da mão na deixa do gesto de jogar (combat/kunai.ts mira e voa); gasta uma
  registerUse('kunai', {
    gesture: 'throw',
    can: ({ kunai }) => !!kunai?.canThrow(),
    apply: ({ kunai }) => void kunai!.throw(),
  });
  // As ferramentas da barra: o efeito sai na deixa do gesto (cada uma no seu arquivo em combat/)
  const tool = (id: string, gesture: ItemGesture): void =>
    registerUse(id, {
      gesture,
      can: ({ tools }) => !!tools?.can(id),
      apply: ({ tools }) => void tools!.use(id),
    });
  tool('pebble', 'throw');
  tool('smoke-bomb', 'throw');
  tool('makibishi', 'scatter');
  tool('sleep-dart', 'blow');
  // Máscara kawauso: item-chave; pôr e tirar pelo inventário, sem gesto
  registerUse('kawauso-mask', {
    can: ({ mask }) => !!mask?.canToggle(),
    apply: ({ mask }) => void mask!.toggle(),
  });
  // Selo de tinta, ao pegar: uma pincelada a mais no máximo
  registerPickupEffect('ink-seal', ({ health }, count) => health.raiseMax(healthConfig.inkSeal * count));
  // Moedas: para a bolsa, fora da mochila
  registerPickupEffect('mon', ({ inventory }, count) => inventory.addMon(count));
}
