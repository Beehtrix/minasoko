import type { Conversation } from './types';

/**
 * As conversas do jogo. Falas curtas (cabem em duas linhas da caixa) e no tom de cada um: a Nagi
 * seca e afetuosa, o Mogu só com ações entre colchetes (docs/design/characters.md). As condições
 * (`if`) perguntam pelas marcas das conversas e pelo mundo (`@abade`, `@mare-baixa`: flags.ts).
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
   * Depois do Abade, ela deixa escapar o que não devia (o primeiro sinal do segredo dela).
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
      { if: '@abade', goto: 'depois-templo' },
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

      // Depois do templo: ela sabe demais (uma vez; depois, fica quieta)
      { label: 'depois-templo' },
      { if: 'tsubame:deslize', goto: 'depois' },
      { set: 'tsubame:deslize' },
      { who: 'tsubame', text: 'Você voltou do templo! Inteira! Os Kawauso vão…', mood: 'surprised' },
      { who: 'tsubame', text: '…vão ficar furiosos, quero dizer. Ouvi dizer. Por aí.', mood: 'sad', act: 'morde o lábio' },
      { who: 'nagi', text: 'Ninguém sabia que eu tinha ido ao templo.', mood: 'serious' },
      { who: 'tsubame', text: 'A velha do barco sabia. A ama sabia. Metade da vila sabia. Notícia corre, Nagi.', mood: 'happy' },
      { who: 'nagi', text: '…Eu nunca te disse o meu nome.', mood: 'surprised' },
      { who: 'tsubame', text: 'Disse, sim. Ou foi o kappa.', mood: 'happy', act: 'ri sem graça' },
      {
        choose: [
          { text: 'Quem te paga, Tsubame?', goto: 'paga', set: 'tsubame:desconfia' },
          { text: 'Deixa para lá.', goto: 'deixa' },
        ],
      },
      { label: 'paga' },
      { who: 'tsubame', text: 'Quem precisa de carta entregue. Hoje, ninguém.', mood: 'serious', act: 'desvia o olhar' },
      { who: 'tsubame', text: 'Tenho uma entrega lá em cima. Até, Nagi.' },
      { end: true },
      { label: 'deixa' },
      { who: 'tsubame', text: 'Eu sabia que você era das boas.', mood: 'happy' },
      { end: true },
      { label: 'depois' },
      { if: 'tsubame:desconfia', goto: 'fria' },
      { who: 'tsubame', text: 'Dia parado. Desde o templo ninguém fala de outra coisa, e ninguém paga por isso.', mood: 'sad' },
      { end: true },

      { label: 'fria' },
      { who: 'tsubame', text: 'Ainda desconfiada? Eu só entrego as cartas.', mood: 'sad' },
      { who: 'nagi', text: 'E lê.', mood: 'serious' },
      { who: 'tsubame', text: '…Às vezes.', mood: 'surprised', act: 'ri baixinho' },
    ],
  },
  /**
   * Ume, a barqueira velha, na Beira do Alagado, ao pé do sino da maré (docs/design/characters.md).
   * Lê a água há sessenta anos: diz como está a maré agora (`@mare-baixa`, `@mare-alta`), onde está
   * a chave e o que espera no templo, até a Nagi voltar dele. Depois do Abade, os sinos calam.
   */
  ume: {
    id: 'ume',
    cast: ['nagi', 'ume'],
    steps: [
      { if: 'ume:conheceu', goto: 'de-novo' },
      { set: 'ume:conheceu' },
      { who: 'ume', text: 'Barco não tenho, menina. O último os Kawauso levaram, com remador e tudo.', mood: 'sad' },
      { who: 'nagi', text: 'Não vim atrás de barco.', mood: 'serious' },
      { who: 'ume', text: 'Ninguém vem. Mas todo mundo acaba precisando. Me chamam de Ume.', mood: 'happy', act: 'acende o cachimbo' },
      { who: 'ume', text: 'Faz sessenta anos que eu leio esta água. Pergunte, que velha gosta de ser útil.' },
      { label: 'pergunta' },
      {
        choose: [
          { text: 'Como está a maré?', goto: 'mare' },
          { text: 'Onde fica o porão afundado?', goto: 'porao', if: '!@chave' },
          { text: 'O que sabe do templo?', goto: 'templo', if: '!@abade' },
          { text: 'Até mais, Ume.', goto: 'tchau' },
        ],
      },
      { label: 'mare' },
      { if: '@mare-baixa', goto: 'baixa' },
      { if: '@mare-alta', goto: 'alta' },
      { who: 'ume', text: 'Mexendo. Nem cheia nem vazia: a pior hora para confiar no chão.', mood: 'serious' },
      { who: 'ume', text: 'O sino aqui de cima chama a próxima virada. Mas o mar cobra a pressa.' },
      { goto: 'pergunta' },
      { label: 'baixa' },
      { who: 'ume', text: 'Baixa. O banco de areia está seco: dá para ir a pé até a ilhota do porão.', mood: 'happy' },
      { who: 'ume', text: 'Mas ela volta. Quando a água começar a cobrir a areia, não discuta com ela.', mood: 'serious' },
      { goto: 'pergunta' },
      { label: 'alta' },
      { who: 'ume', text: 'Cheia. O banco sumiu e o porão está debaixo d’água. Espere a vazante, ou toque o sino.' },
      { goto: 'pergunta' },
      { label: 'porao' },
      { who: 'ume', text: 'Na ilhota, no fim do banco de areia. Era o armazém dos monges, antes da água.', mood: 'serious' },
      { who: 'ume', text: 'Dizem que a chave do templo desceu com ele. Mas o baú só abre com a maré no fundo.' },
      { goto: 'pergunta' },
      { label: 'templo' },
      { who: 'ume', text: 'Quando eu era moça, levava os monges até lá. Depois veio a água e ficou só o telhado.', mood: 'sad' },
      { if: '@templo', goto: 'aberto' },
      { who: 'ume', text: 'O portão está trancado desde então. Fica depois da ilhota, num banco que quase nunca seca.' },
      { goto: 'pergunta' },
      { label: 'aberto' },
      { who: 'ume', text: 'E você abriu o portão. Ouvi o rangido daqui. O Abade nunca saiu de lá, menina.', mood: 'serious' },
      { who: 'ume', text: 'Se o encontrar, diga que a Ume ainda rema. Ele vai lembrar.', mood: 'sad' },
      { goto: 'pergunta' },
      { label: 'tchau' },
      { who: 'ume', text: 'Vá com a maré.', mood: 'happy', act: 'sopra a fumaça' },
      { end: true },

      // Os encontros seguintes: depois do Abade, uma vez, os sinos calados
      { label: 'de-novo' },
      { if: '!@abade', goto: 'volta' },
      { if: 'ume:sinos', goto: 'volta' },
      { set: 'ume:sinos' },
      { who: 'ume', text: 'Os sinos calaram. Sessenta anos tocando debaixo d’água, e esta noite: nada.', mood: 'surprised' },
      { who: 'nagi', text: 'Ele descansou. O rio o levou.', mood: 'sad' },
      { who: 'ume', text: 'Então os monges podem dormir. E eu também.', mood: 'sad', act: 'tira o chapéu das costas' },
      { who: 'ume', text: 'Quando a vila das palafitas tiver cais de novo, eu te levo aonde quiser. De graça.', mood: 'happy' },
      { goto: 'pergunta' },
      { label: 'volta' },
      { who: 'ume', text: 'De volta à beira? Pergunte, que eu ainda não morri.', mood: 'happy' },
      { goto: 'pergunta' },
    ],
  },
  /**
   * Shio, a mergulhadora (ama), na praia dos pescadores (docs/design/characters.md). Conta do mundo
   * debaixo d'água, do que a maré devolve e do fôlego; com os sapatos *mizugumo* nos pés da Nagi,
   * repara neles. Depois do Abade, uma vez, os peixes mais calmos.
   */
  shio: {
    id: 'shio',
    cast: ['nagi', 'shio'],
    steps: [
      { if: 'shio:conheceu', goto: 'de-novo' },
      { set: 'shio:conheceu' },
      { who: 'shio', text: 'Cuidado onde pisa! Tem ouriço nessas pedras.', mood: 'surprised', act: 'torce o cabelo molhado' },
      { who: 'nagi', text: 'Você mergulha aqui sem nada?', mood: 'surprised' },
      { who: 'shio', text: 'Com fôlego e juízo. Sou Shio, ama. Desço onde vocês nem enxergam o fundo.', mood: 'happy' },
      { who: 'shio', text: 'Dizem que você anda com um kappa. Deve nadar melhor que eu. Quase.', mood: 'happy', act: 'ri' },
      { label: 'pergunta' },
      {
        choose: [
          { text: 'O que tem lá no fundo?', goto: 'fundo' },
          { text: 'Como você aguenta tanto tempo?', goto: 'folego' },
          { text: 'Já desceu até o templo?', goto: 'templo', if: '!@abade' },
          { text: 'Boa pesca, Shio.', goto: 'tchau' },
        ],
      },
      { label: 'fundo' },
      { who: 'shio', text: 'Pedra, lodo e uma vila inteira que a água engoliu. Telhado, panela, sino.', mood: 'serious' },
      { who: 'shio', text: 'Na maré baixa o mar devolve um pouco: barril, tábua, até jangada. Já subi numa para descansar.', mood: 'happy' },
      { goto: 'pergunta' },
      { label: 'folego' },
      { who: 'shio', text: 'Respira devagar antes e solta devagar no fundo. Quem tem pressa sobe roxo.' },
      { if: '!@mizugumo', goto: 'pergunta' },
      { who: 'shio', text: 'Esses sapatos aí… andam na água? Então corra, que ninguém segura o fôlego para sempre.', mood: 'surprised', act: 'olha os pés dela' },
      { who: 'nagi', text: 'Uns quatro segundos.', mood: 'serious' },
      { who: 'shio', text: 'Quatro segundos sobre a água é mais do que qualquer ama já teve.', mood: 'happy' },
      { goto: 'pergunta' },
      { label: 'templo' },
      { who: 'shio', text: 'Até o portão. Fechado, com os sinos batendo lá dentro sozinhos.', mood: 'serious' },
      { who: 'shio', text: 'E tem afogado no pátio que ainda não sabe que morreu. Eu não volto lá.', mood: 'sad' },
      { goto: 'pergunta' },
      { label: 'tchau' },
      { who: 'shio', text: 'Se achar pérola de rio, me mostre. Eu digo se presta.', mood: 'happy' },
      { end: true },

      { label: 'de-novo' },
      { if: '!@abade', goto: 'volta' },
      { if: 'shio:sinos', goto: 'volta' },
      { set: 'shio:sinos' },
      { who: 'shio', text: 'Os sinos pararam. Até os peixes estão diferentes, mais calmos.', mood: 'surprised' },
      { who: 'nagi', text: 'O templo é só um templo agora.' },
      { who: 'shio', text: 'Então um dia eu desço lá de novo. Com você vigiando a porta, quem sabe.', mood: 'happy' },
      { goto: 'pergunta' },
      { label: 'volta' },
      { who: 'shio', text: 'Voltou! O mar está bom hoje.', mood: 'happy' },
      { goto: 'pergunta' },
    ],
  },
  /**
   * Masu, o carpinteiro de palafitas, na oficina fora do portão da vila (docs/design/characters.md).
   * Rabugento e caprichoso. A Nagi pode oferecer ajuda (`masu:madeira`: ele quer madeira do templo,
   * gancho para uma missão futura); depois do Abade, ele quer ir buscar o cedro de lá.
   */
  masu: {
    id: 'masu',
    cast: ['nagi', 'masu'],
    steps: [
      { if: 'masu:conheceu', goto: 'de-novo' },
      { set: 'masu:conheceu' },
      { who: 'masu', text: 'Não encoste nessa viga. A cola está secando.', mood: 'serious', act: 'nem levanta os olhos' },
      { who: 'nagi', text: 'Eu não encostei.', mood: 'surprised' },
      { who: 'masu', text: 'Ia encostar. Todo mundo encosta.', mood: 'serious' },
      { who: 'masu', text: 'Masu, carpinteiro. Palafita, passarela, ponte: se fica de pé na água, fui eu.', mood: 'happy' },
      { label: 'pergunta' },
      {
        choose: [
          { text: 'O que está construindo?', goto: 'obra' },
          { text: 'Conhece algum atalho?', goto: 'atalho' },
          { text: 'Precisa de ajuda?', goto: 'ajuda', set: 'masu:madeira', if: '!masu:madeira' },
          { text: 'Até logo.', goto: 'tchau' },
        ],
      },
      { label: 'obra' },
      { who: 'masu', text: 'Uma passarela até o Alagado. Quando eu terminar, ninguém mais molha o pé indo ao sino.', mood: 'happy' },
      { who: 'masu', text: 'Quando eu terminar. Falta madeira boa, falta prego, falta gente que não encoste.', mood: 'serious' },
      { goto: 'pergunta' },
      { label: 'atalho' },
      { who: 'masu', text: 'Atalho é ponte que alguém teve preguiça de fazer direito.', mood: 'serious' },
      { who: 'masu', text: 'Mas do telhado da oficina se vê a vila toda. A mensageira vive lá em cima.', act: 'aponta com o esquadro' },
      { goto: 'pergunta' },
      { label: 'ajuda' },
      { who: 'masu', text: 'Ajuda? …Madeira de templo afundado é a melhor que existe. Dura cem anos na água.', mood: 'surprised' },
      { who: 'masu', text: 'Se achar tábua boa boiando por aí, lembre de mim.' },
      { who: 'nagi', text: 'Vou lembrar.', mood: 'happy' },
      { goto: 'pergunta' },
      { label: 'tchau' },
      { who: 'masu', text: 'Hm.', act: 'volta a medir a viga' },
      { end: true },

      { label: 'de-novo' },
      { if: '!@abade', goto: 'volta' },
      { if: 'masu:cedro', goto: 'volta' },
      { set: 'masu:cedro' },
      { who: 'masu', text: 'Ouvi que a água do templo baixou. Tem viga de cedro lá dentro esperando por mim.', mood: 'happy' },
      { who: 'masu', text: 'Quando der, eu vou junto. Você na frente.', mood: 'serious' },
      { goto: 'pergunta' },
      { label: 'volta' },
      { who: 'masu', text: 'Voltou. Não encoste em nada.', mood: 'serious' },
      { goto: 'pergunta' },
    ],
  },
} as const satisfies Record<string, Conversation>;

export type ConversationId = keyof typeof CONVERSATIONS;
