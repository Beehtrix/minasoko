import type { VillagerPostDef } from '../../villagers/villager-plan';

const HALF = Math.PI / 2;

/**
 * A gente de Minasoko e o que cada um faz. Os pontos são dados dentro do terreno de cada casa
 * (village-layout.ts: x para a direita da fachada, z para a frente), para o aldeão acompanhar a
 * casa se ela mudar de lugar; quem anda pela rua usa pontos do mundo.
 */
export const MINASOKO_VILLAGERS: VillagerPostDef[] = [
  // ---- Vila ----
  // Varre o quintal da casa do norte, entre a fachada e a cerca
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa do norte', x: -3.2, z: 5.1 }, yaw: HALF },
  // Ajeita os feixes no varal de arroz ao lado da mesma casa
  { act: 'tend-rack', model: 'villager-woman', at: { site: 'casa do norte', x: -10.49, z: 3.28 }, yaw: 1.3 + Math.PI },
  // Tira água do poço da praça, com o balde ao lado
  { act: 'draw-water', model: 'villager-woman', at: { site: 'poço', x: 0, z: 1.6 }, yaw: Math.PI, extra: 'bucket' },
  // Leva fardos de arroz do armazém até a carroça da praça
  { act: 'carry', model: 'villager-man', at: { site: 'armazém', x: -6.5, z: 8 }, route: [{ site: 'poço', x: 6.3, z: 0.8 }] },
  // Vai e volta da rua da vila à trilha da casa do norte, com o balde na mão
  { act: 'stroll', model: 'villager-woman', at: { x: 20, z: 21.5 }, route: [{ x: 33, z: 23.3 }, { x: 24.5, z: 15 }, { x: 13, z: 12.5 }], extra: 'bucket' },
  // Capina ao lado do monte de feno da casa da estrada, do lado de fora da cerca
  { act: 'hoe', model: 'villager-man', at: { site: 'casa da estrada', x: -9, z: 6.2 }, yaw: 0.4 },
  // A Tsubame, a mensageira: anda entre o quadro de avisos e o poço, de olho em quem chega à praça.
  // Tem nome e fala: o botão de interagir abre a conversa dela (dialogue/conversations.ts)
  { act: 'stroll', model: 'tsubame', at: { x: 11, z: 18 }, route: [{ x: 21, z: 17 }, { x: 22.5, z: 23 }], talk: 'tsubame' },
  // ---- A gente da Vila das Palafitas (com nome e conversa), enquanto a vila não existe ----
  // Ume, a barqueira velha: na beira, ao sul da cabana do Alagado, perto do sino da maré
  { act: 'stroll', model: 'ume', at: { x: 176, z: 43 }, route: [{ x: 185, z: 38 }], talk: 'ume' },
  // Shio, a ama: na praia dos pescadores, entre as pedras e a areia (seca até na maré alta)
  { act: 'stroll', model: 'shio', at: { x: -68.5, z: 51 }, route: [{ x: -58.5, z: 47.5 }], talk: 'shio' },
  // Masu, o carpinteiro: anda em volta da oficina fora do portão, olhando a obra
  { act: 'stroll', model: 'masu', at: { site: 'oficina', x: 0, z: 6 }, route: [{ site: 'oficina', x: 7, z: 9 }, { site: 'oficina', x: -6, z: 7 }], talk: 'masu' },
  // ---- Volta do lago ----
  // Vai do caminho do oeste até a ponte arqueada e volta, com o balde: é quem se encontra primeiro
  // descendo do acampamento
  { act: 'stroll', model: 'villager-woman', at: { x: -50.5, z: 18.5 }, route: [{ x: -57.5, z: 5.8 }], extra: 'bucket' },
  // ---- Pescadores ----
  // Remenda a rede estendida no varal
  { act: 'mend-net', model: 'villager-man', at: { site: 'pescadores', x: 4.32, z: 2.67 }, yaw: 0.3 + Math.PI },
  // ---- Margem do lago ----
  // Descansa no banco da frente da casa de chá, vendo quem passa na estrada
  { act: 'sit', model: 'villager-man', at: { site: 'casa de chá', x: -1.95, z: 4.25 }, seat: 0.4 },
  // ---- Pouso do norte ----
  // Varre a frente da hospedaria
  { act: 'sweep', model: 'villager-woman', at: { site: 'hospedaria', x: 2.5, z: 5.3 }, yaw: HALF },
  // Anda pela rua do pouso, de uma ponta à outra
  { act: 'stroll', model: 'villager-man', at: { x: -6, z: -63 }, route: [{ x: 15, z: -64 }, { x: 34, z: -63 }] },

  // ======== Fora do vale ========
  // ---- Aldeia da Nascente ----
  // Varre o quintal da casa da lagoa, entre a fachada e a cerca
  { act: 'sweep', model: 'villager-woman', at: { site: 'casa da lagoa', x: -3.2, z: 5.1 }, yaw: HALF },
  // Tira água do poço, com o balde ao lado
  { act: 'draw-water', model: 'villager-man', at: { site: 'poço da nascente', x: 0, z: 1.6 }, yaw: Math.PI, extra: 'bucket' },
  // ---- Pouso da Subida ----
  // Descansa no banco da casa de chá, vendo quem sobe a estrada
  { act: 'sit', model: 'villager-woman', at: { site: 'casa de chá da subida', x: -1.95, z: 4.25 }, seat: 0.4 },
  // ---- Carvoaria ----
  // Vai e volta pela trilha, entre a estrada e o forno
  { act: 'stroll', model: 'villager-man', at: { x: -30, z: -238.2 }, route: [{ x: -14, z: -237 }] },
  // ---- Sítio do Poente ----
  // Ajeita os feixes no varal de arroz da casa do campo
  { act: 'tend-rack', model: 'villager-woman', at: { site: 'casa do campo', x: -10.49, z: 3.28 }, yaw: 1.3 + Math.PI },
  // Capina ao lado do monte de feno da casa do bambuzal, do lado de fora da cerca
  { act: 'hoe', model: 'villager-man', at: { site: 'casa do bambuzal', x: -9, z: 6.2 }, yaw: 0.4 },
  // Anda pela rua do sítio, de uma ponta à outra, com o balde
  { act: 'stroll', model: 'villager-woman', at: { x: -206, z: -42 }, route: [{ x: -228, z: -43.7 }, { x: -250, z: -44.9 }], extra: 'bucket' },
  // ---- Enseada do Poente e Beira do Alagado ----
  // Remendam a rede estendida no varal de cada cabana
  { act: 'mend-net', model: 'villager-man', at: { site: 'cabana da enseada', x: 4.32, z: 2.67 }, yaw: 0.3 + Math.PI },
  { act: 'mend-net', model: 'villager-woman', at: { site: 'cabana do alagado', x: 4.32, z: 2.67 }, yaw: 0.3 + Math.PI },
];
