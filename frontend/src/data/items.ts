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
  /**
   * Vale na hora em que é pego e não ocupa espaço (o selo de tinta, as moedas): o efeito fica em
   * inventory/item-use.ts (`registerPickupEffect`), e o inventário recusa guardá-lo.
   */
  readonly instant?: true;
  /**
   * Planejado, mas o efeito depende de uma fase que ainda não existe (combate, furtividade,
   * dungeon): o inventário mostra que ainda não dá para usar.
   */
  readonly pending?: true;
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
  // --- Cura ---
  {
    id: 'grilled-fish',
    name: 'Peixe assado',
    kind: 'consumable',
    maxStack: 8,
    icon: '魚',
    description: 'Peixe do rio assado no espeto, com sal grosso. Cura 2 pinceladas.',
  },
  {
    id: 'herb-tea',
    name: 'Chá de ervas',
    kind: 'consumable',
    maxStack: 8,
    icon: '茶',
    description: 'Chá amargo de ervas da montanha. Cura 2 pinceladas aos poucos, sem precisar parar.',
  },
  {
    id: 'hot-spring-water',
    name: 'Água da fonte termal',
    kind: 'consumable',
    maxStack: 4,
    icon: '湯',
    description: 'Água quente e mineral das fontes de Homura. Enche a vida toda.',
  },
  {
    id: 'ink-seal',
    name: 'Selo de tinta',
    kind: 'consumable',
    maxStack: 1,
    icon: '印',
    instant: true,
    description: 'Um selo antigo, ainda úmido de tinta. Pego, acrescenta 1 pincelada à vida.',
  },
  // --- Mogu e água ---
  {
    id: 'gourd',
    name: "Cabaça d'água",
    kind: 'tool',
    maxStack: 1,
    icon: '瓢',
    description: 'Cheia. Perto do Mogu, enche o prato dele longe da água.',
  },
  {
    id: 'gourd-empty',
    name: 'Cabaça vazia',
    kind: 'tool',
    maxStack: 1,
    icon: '瓢',
    description: 'Vazia. Enche sozinha quando a Nagi entra na água.',
  },
  // --- Ferramentas ninja ---
  {
    id: 'kunai',
    name: 'Kunai',
    kind: 'consumable',
    maxStack: 16,
    icon: '刃',
    description: 'Lâmina de arremesso: dano leve, corta a corda das lanternas penduradas e o barulho onde bate distrai os guardas. Depois, recolha-a do chão.',
  },
  {
    id: 'smoke-bomb',
    name: 'Bomba de fumaça',
    kind: 'consumable',
    maxStack: 8,
    icon: '煙',
    pending: true, // fase 6
    description: 'Fumaça que tapa a visão dos inimigos: para fugir e voltar às sombras.',
  },
  {
    id: 'pebble',
    name: 'Pedrinha',
    kind: 'consumable',
    maxStack: 16,
    icon: '礫',
    pending: true, // fase 6
    description: 'Jogada longe, faz barulho e atrai o guarda para lá.',
  },
  {
    id: 'makibishi',
    name: 'Makibishi',
    kind: 'consumable',
    maxStack: 8,
    icon: '菱',
    pending: true, // fase 6
    description: 'Estrepes de ferro. Espalhados no chão, deixam lento quem pisa.',
  },
  {
    id: 'sleep-dart',
    name: 'Dardo de sono',
    kind: 'consumable',
    maxStack: 16,
    icon: '針',
    pending: true, // fase 6
    description: 'Soprado pela zarabatana, derruba um inimigo sem barulho.',
  },
  {
    id: 'paper-lantern',
    name: 'Lanterna de papel',
    kind: 'tool',
    maxStack: 1,
    icon: '灯',
    description: 'Chōchin de mão, presa à faixa. Ilumina o caminho, mas o Mogu foge da luz.',
  },
  // --- Materiais ---
  {
    id: 'rope',
    name: 'Corda',
    kind: 'material',
    maxStack: 16,
    icon: '縄',
    description: 'Corda de palha de arroz trançada. Serve para consertar pontes de corda.',
  },
  {
    id: 'river-pearl',
    name: 'Pérola do rio',
    kind: 'material',
    maxStack: 16,
    icon: '珠',
    description: 'Pérola torta de mexilhão de rio. Contrabandistas e o povo kappa aceitam em troca.',
  },
  {
    id: 'iron-ore',
    name: 'Minério de ferro',
    kind: 'material',
    maxStack: 16,
    icon: '鉄',
    description: 'Pedra pesada e avermelhada de Iwane. Os ferreiros de Homura sabem o que fazer com ela.',
  },
  {
    id: 'mon',
    name: 'Mon',
    kind: 'material',
    maxStack: 1,
    icon: '文',
    instant: true,
    description: 'Moeda de cobre furada no meio. Fica na bolsa, fora da mochila.',
  },
  // --- Itens-chave ---
  {
    id: 'mizugumo',
    name: 'Sapatos mizugumo',
    kind: 'key',
    maxStack: 1,
    icon: '蜘',
    pending: true, // fase 7
    description: 'Boias de madeira para os pés: andar sobre a água por alguns segundos.',
  },
  {
    id: 'temple-key',
    name: 'Chave do templo',
    kind: 'key',
    maxStack: 1,
    icon: '鍵',
    pending: true, // fase 7
    description: 'Chave de ferro, verde de limo. Abre a porta do Templo dos Sinos Afundados.',
  },
  {
    id: 'kaginawa',
    name: 'Gancho kaginawa',
    kind: 'key',
    maxStack: 1,
    icon: '鉤',
    pending: true, // depois da fase 7
    description: 'Gancho de ferro numa corda comprida: alcançar telhados e atravessar vãos.',
  },
  {
    id: 'tegata',
    name: 'Salvo-conduto',
    kind: 'key',
    maxStack: 1,
    icon: '札',
    pending: true, // fase 6
    description: 'Tegata de madeira com o selo do clã Kurozumi: os postos de pedágio deixam passar.',
  },
  {
    id: 'kawauso-mask',
    name: 'Máscara Kawauso',
    kind: 'key',
    maxStack: 1,
    icon: '面',
    pending: true, // fase 6
    description: 'De longe, os guardas Kawauso pensam que é um deles. Cai ao correr ou atacar.',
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
