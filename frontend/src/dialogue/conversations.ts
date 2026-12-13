import type { Conversation } from './types';

/**
 * As conversas do jogo. Falas curtas (cabem em duas linhas da caixa) e no tom de cada um: a Nagi
 * seca e afetuosa, o Mogu só com ações entre colchetes (docs/design/characters.md).
 *
 * Por enquanto só há conversas de teste, abertas pelo painel de desenvolvimento: elas passam por
 * tudo o que a caixa sabe fazer (as duas falas lado a lado, ação, escolha, marca, salto).
 */
export const CONVERSATIONS = {
  /** Teste: a Nagi e o Mogu à toa. Ele responde só com gestos; ela decide o que fazer a seguir. */
  'teste-mogu': {
    id: 'teste-mogu',
    cast: ['nagi', 'mogu'],
    steps: [
      { if: 'teste-mogu:pepino', goto: 'de-novo' },
      { who: 'nagi', text: 'Mogu. Você está me olhando faz um tempo.', mood: 'serious' },
      { who: 'mogu', act: 'inclina a cabeça', call: 'curious', gesture: 'tilt' },
      { who: 'nagi', text: 'Não adianta fazer essa cara. O pepino acabou.' },
      { who: 'mogu', act: 'cobre os olhos', call: 'worry', gesture: 'coverEyes' },
      { who: 'nagi', text: '…Tá bom. Talvez tenha sobrado um.', mood: 'happy' },
      { label: 'escolha' },
      {
        choose: [
          { text: 'Dar o último pepino.', goto: 'dar', set: 'teste-mogu:pepino' },
          { text: 'Guardar para a viagem.', goto: 'guardar' },
          { text: 'Mudar de assunto.', goto: 'assunto' },
        ],
      },
      { label: 'dar' },
      { who: 'nagi', text: 'Toma. Mas é o último, ouviu?', gesture: 'give' },
      { who: 'mogu', act: 'estala o bico, contente', call: 'happy', gesture: 'hop' },
      { goto: 'fim' },
      { label: 'guardar' },
      { who: 'nagi', text: 'Na estrada você vai me agradecer.', mood: 'serious' },
      { who: 'mogu', act: 'suspira e ajeita o prato', call: 'dry', gesture: 'fixDish' },
      { goto: 'fim' },
      { label: 'assunto' },
      { who: 'nagi', text: 'Olha só como a maré está bonita hoje.' },
      { who: 'mogu', act: 'não tira os olhos da bolsa dela', call: 'curious', gesture: 'peek' },
      { goto: 'escolha' },
      { label: 'de-novo' },
      { who: 'nagi', text: 'Não. Eu já te dei o último.', mood: 'serious' },
      { who: 'mogu', act: 'se curva, educado demais', call: 'ack', gesture: 'bow' },
      { who: 'nagi', text: '…Isso não vai funcionar duas vezes.', mood: 'surprised' },
      { label: 'fim' },
      { end: true },
    ],
  },
  /**
   * Teste: uma fala longa de alguém com nome, para ver a caixa de quem fala de verdade (a Tsubame
   * ainda não está no mundo; o texto é provisório).
   */
  'teste-tsubame': {
    id: 'teste-tsubame',
    cast: ['nagi', 'tsubame'],
    steps: [
      { who: 'tsubame', text: 'Ei, você aí embaixo! É você a ninja que anda com um kappa?', mood: 'surprised' },
      { who: 'nagi', text: 'Depende de quem pergunta.', mood: 'serious', act: 'cruza os braços' },
      { who: 'tsubame', text: 'Uma mensageira, ora. Tenho uma carta. Sem remetente, sem selo… e sem pressa nenhuma de ser lida.', mood: 'happy' },
      {
        choose: [
          { text: 'Me dá a carta.', goto: 'carta' },
          { text: 'Você leu, não leu?', goto: 'leu', set: 'tsubame:desconfia' },
        ],
      },
      { label: 'leu' },
      { who: 'tsubame', text: 'Eu? Ler carta dos outros? Que ofensa.', mood: 'sad', act: 'desvia o olhar' },
      { label: 'carta' },
      { who: 'tsubame', text: 'Aqui. E se alguém perguntar, não fui eu que entreguei.' },
      { if: 'tsubame:desconfia', goto: 'desconfia' },
      { who: 'nagi', text: 'Obrigada.' },
      { end: true },
      { label: 'desconfia' },
      { who: 'nagi', text: 'Hum. Vou lembrar disso.', mood: 'serious' },
    ],
  },
} as const satisfies Record<string, Conversation>;

export type ConversationId = keyof typeof CONVERSATIONS;
