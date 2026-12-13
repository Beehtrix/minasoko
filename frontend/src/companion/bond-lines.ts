/**
 * As falas da Nagi para o Mogu. Só ela fala: ele responde com gestos e sons (docs/design/characters.md).
 * Cada situação tem algumas variações; quem sorteia é o BondDirector, sem repetir a anterior.
 */
export const BOND_LINES = {
  /** Os dois parados, à toa. */
  idle: ['O que foi?', 'Você nunca viu um lenço?', 'Descansa. Eu vigio.', 'Está me estudando de novo.'],
  /** O prato dele está quase seco. */
  dishDry: ['Seu prato… vamos achar água.', 'Aguenta firme. Tem água por perto.', 'Você está secando. Vem.'],
  /** Ele acabou de encher o prato. */
  dishFull: ['Melhor assim?', 'Pronto. Inteiro de novo.', 'Cheio até a borda.'],
  /** Ela com água pela cintura. */
  wade: ['Não ria. Eu chego lá.', 'Fria. Como você aguenta?', 'Daqui eu não passo.'],
  /** A água funda a devolveu à margem. */
  rescued: ['…Obrigada por não comentar.', 'Nem uma palavra.', 'Um dia você me ensina.'],
  /** Ele a tirou da água funda e a leva nas costas. */
  carried: ['Obrigada, Mogu.', 'Eu ia conseguir sozinha. …Talvez.', 'De novo eu te devo uma.'],
  /** Ele apontou um perigo. */
  danger: ['Eu vi.', 'Fica atrás de mim.', 'Quieto. Sem barulho.'],
  /** Ele ficou para trás e reapareceu. */
  reunion: ['Aí está você.', 'Achei que tinha desistido de mim.', 'Não some assim.'],
  /** Depois de ele se curvar de volta e derramar o prato. */
  bow: ['Não precisava se curvar tanto.', 'Lá se foi a sua água.', 'Educado demais para o próprio bem.'],
  /** Ela chama por ele. */
  call: ['Mogu!', 'Mogu, aqui!', 'Vem, Mogu.'],
  /** Ela levou um golpe e ele veio aflito. */
  hurt: ['Tô bem.', 'Só um arranhão.', 'Não foi nada. Respira.'],
  /** Ela se levantou diante da lanterna, depois de cair. */
  rise: ['De volta.', 'Ainda não acabou.', 'Desculpa o susto.'],
  /** Sem fôlego, e ele a abana. */
  fan: ['Obrigada… já passa.', 'Você é um bom leque.', 'Tá. Tá. Já respirei.'],
  /** Comendo o onigiri, com ele olhando. */
  eat: ['Depois tem pepino pra você.', 'Não é de pepino. Juro.', 'Quer um pedaço? Não, né.'],
  /** Ela hesita diante da água funda e ele oferece as costas. */
  offer: ['…Tá bom. Eu subo.', 'Você me leva?', 'Sem olhar pra baixo.'],
  /** Ele apontou um item no chão que ela não tinha visto. */
  found: ['O que é isso aí?', 'Bom olho.', 'Deixa eu ver.'],
  /** Ele apontou uma lanterna apagada. */
  lantern: ['Uma lanterna apagada…', 'Dá pra acender aquela.', 'Um lugar pra voltar. Boa.'],
  /** Na beira de uma queda, ele puxa a manga dela. */
  teeter: ['Eu sei, eu sei.', 'Calma. Eu não vou cair.', 'Tá, eu me afasto.'],
  /** Ela andando sobre a água funda com os mizugumo. */
  stride: ['…Eu tô andando na água.', 'Olha, Mogu. Sem afundar.', 'Não ri. Ainda tô de pé.'],
} as const;

/** Chegando a uma província, pela natureza dela (o elemento do mapa). */
export const ARRIVAL_LINES: Record<string, readonly string[]> = {
  water: ['Em casa, Mogu?', 'Cheiro de rio. Você gosta, eu sei.'],
  earth: ['Terra seca. Fica perto de mim.', 'Aqui a água é pouca. Guarda o prato.'],
  fire: ['Quente demais para um kappa.', 'Cinza no ar. Cobre o prato.'],
};

export type BondLineId = keyof typeof BOND_LINES;

/** Quanto tempo (s) uma fala fica na tela: o bastante para ler, sem demorar. */
export function lineSeconds(text: string): number {
  return Math.min(6, Math.max(2.2, 1.6 + 0.065 * text.length));
}
