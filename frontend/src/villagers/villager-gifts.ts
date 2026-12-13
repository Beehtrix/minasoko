import type { VillagerAct } from './villager-acts';

/** Um presente: o item, quantos, e os itens que, se a Nagi já tiver, fazem o aldeão não dar. */
export interface VillagerGift {
  item: string;
  count: number;
  unlessHas?: readonly string[];
}
/**
 * O que cada aldeão dá à Nagi quando ela o cumprimenta: o lavrador, pepino da horta (para o Mogu);
 * quem seca o arroz e o velho sentado, um onigiri; o pescador, peixe assado; a aldeã do poço, uma
 * cabaça d'água para o Mogu (só se ela não tiver uma). Para a furtividade: quem varre o terreiro
 * junta as pedrinhas da varrição, e o carregador, que leva as caixas dos mercadores, tem sempre
 * uma bomba de fumaça sobrando. Os dois só dão a quem não tem nenhuma: é o socorro de quem gastou
 * tudo, não um estoque sem fim.
 */
export const VILLAGER_GIFTS: Partial<Record<VillagerAct, VillagerGift>> = {
  hoe: { item: 'cucumber', count: 2 },
  'tend-rack': { item: 'onigiri', count: 1 },
  sit: { item: 'onigiri', count: 1 },
  'mend-net': { item: 'grilled-fish', count: 1 },
  'draw-water': { item: 'gourd', count: 1, unlessHas: ['gourd', 'gourd-empty'] },
  sweep: { item: 'pebble', count: 3, unlessHas: ['pebble'] },
  carry: { item: 'smoke-bomb', count: 1, unlessHas: ['smoke-bomb'] },
};
/** Presentes que curam: com a Nagi ferida, vêm mais cedo. */
export const HEALING_GIFTS: readonly string[] = ['onigiri', 'grilled-fish'];
/** O agradecimento da Nagi, por item. */
export const GIFT_LINES: Record<string, readonly string[]> = {
  onigiri: ['Para mim? Obrigada.', 'Ainda está quentinho. Obrigada!', 'Vou guardar para a estrada.'],
  cucumber: ['Pepino! O Mogu vai adorar.', 'Obrigada. Ele merece.', 'Da horta? Ele agradece.'],
  'grilled-fish': ['Peixe assado! Que cheiro bom.', 'Do mar de hoje? Obrigada.', 'Ainda está estalando. Obrigada!'],
  gourd: ['Uma cabaça? Assim o Mogu não seca na estrada.', 'Água para o caminho. Obrigada!'],
  pebble: ['Pedrinhas da varrição? Servem para distrair um guarda. Obrigada!', 'Uma jogada longe e ninguém olha para cá. Obrigada.', 'Vou dar um bom uso a elas.'],
  'smoke-bomb': ['Uma bomba de fumaça? Melhor nem perguntar de onde veio. Obrigada.', 'Para sumir quando precisar. Obrigada!', 'Vou guardar longe do fogo.'],
};
