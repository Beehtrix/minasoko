import type { Conversation } from './types';

/**
 * As conversas do jogo. Falas curtas (cabem em duas linhas da caixa) e no tom de cada um: a Nagi
 * seca e afetuosa, o Mogu só com ações entre colchetes (docs/design/characters.md).
 *
 * A de teste (com o Mogu) abre pelo painel de desenvolvimento e passa por tudo o que a caixa sabe
 * fazer; as outras abrem pelo botão de interagir, com quem tem `talk` no posto (villager-plan.ts).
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
   * A Tsubame, a mensageira, na vila de Minasoko (docs/design/characters.md). No primeiro encontro
   * ela se apresenta, conta que os Kawauso perguntam pela dupla e, se a Nagi quiser ouvir, o boato
   * do templo dos sinos (o rumo da primeira dungeon). A Nagi pode desconfiar dela: é a semente da
   * escolha de confiar nela de novo ou não. Nos encontros seguintes, uma fala curta, que lembra.
   */
  tsubame: {
    id: 'tsubame',
    cast: ['nagi', 'tsubame'],
    steps: [
      { if: 'tsubame:conheceu', goto: 'de-novo' },
      { set: 'tsubame:conheceu' },
      { who: 'tsubame', text: 'Ei! Você aí, de lenço laranja. É você que anda com um kappa?', mood: 'surprised' },
      { who: 'nagi', text: 'Depende de quem pergunta.', mood: 'serious', act: 'cruza os braços' },
      { who: 'tsubame', text: 'Tsubame. Mensageira. Carta, boato ou atalho nestas vilas, tudo passa por mim.', mood: 'happy' },
      { who: 'tsubame', text: 'E o boato da semana é você. Os Kawauso andam perguntando por uma ninja e um kappa.', mood: 'serious' },
      { who: 'nagi', text: '…Perguntando a quem?', mood: 'surprised' },
      { who: 'tsubame', text: 'A quem sabe das coisas, ora.', mood: 'happy', act: 'sorri de lado' },
      {
        choose: [
          { text: 'O que mais você ouviu?', goto: 'boato', if: '!tsubame:templo' },
          { text: 'E o que você contou a eles?', goto: 'contou', set: 'tsubame:desconfia', if: '!tsubame:desconfia' },
          { text: 'Não tenho tempo para isso.', goto: 'pressa' },
        ],
      },
      { label: 'boato' },
      { set: 'tsubame:templo' },
      { who: 'tsubame', text: 'Que lá no fundo do alagado tem um templo com sinos que tocam debaixo d’água.', mood: 'serious' },
      { who: 'tsubame', text: 'Na maré baixa dá para ouvir. E dizem que os monges guardavam sapatos que andavam sobre o rio.' },
      { who: 'nagi', text: 'Sapatos mizugumo.', mood: 'serious' },
      { who: 'tsubame', text: 'Então você sabe do que eu estou falando. Interessante…', mood: 'surprised', act: 'inclina a cabeça' },
      { goto: 'fim' },
      { label: 'contou' },
      { who: 'tsubame', text: 'Eu? Que ofensa. Eu entrego cartas, não pessoas.', mood: 'sad', act: 'desvia o olhar' },
      { who: 'tsubame', text: 'Mas, se eu fosse você, não ficava muito tempo no mesmo lugar.', mood: 'serious' },
      { goto: 'fim' },
      { label: 'pressa' },
      { who: 'tsubame', text: 'Ninguém tem. Por isso existe mensageira.', mood: 'happy' },
      { label: 'fim' },
      { who: 'tsubame', text: 'Se precisar de mim, estou sempre por aqui. Ou nos telhados.', mood: 'happy' },
      { end: true },

      // Os encontros seguintes
      { label: 'de-novo' },
      { if: 'tsubame:desconfia', goto: 'fria' },
      { who: 'tsubame', text: 'De volta? Nada de carta para você hoje.', mood: 'happy' },
      { if: 'tsubame:templo', goto: 'sinos' },
      {
        choose: [
          { text: 'Ouviu algum boato?', goto: 'boato' },
          { text: 'Só passando.', goto: 'passando' },
        ],
      },
      { label: 'passando' },
      { who: 'tsubame', text: 'Então passe com cuidado. Tem olho de lontra em todo canto.', mood: 'serious' },
      { end: true },
      { label: 'sinos' },
      { who: 'tsubame', text: 'Ouvi os sinos de novo ontem, na maré baixa. O templo continua lá, esperando alguém.', mood: 'serious' },
      { who: 'nagi', text: 'Eu vou.' },
      { end: true },
      { label: 'fria' },
      { who: 'tsubame', text: 'Ainda desconfiada? Eu só entrego as cartas.', mood: 'sad' },
      { who: 'nagi', text: 'E lê.', mood: 'serious' },
      { who: 'tsubame', text: '…Às vezes.', mood: 'surprised', act: 'ri baixinho' },
    ],
  },
} as const satisfies Record<string, Conversation>;

export type ConversationId = keyof typeof CONVERSATIONS;
