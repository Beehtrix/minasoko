import type { BindAction } from '../data/bindings';

/** Textos do menu, num lugar só. Os kanji são enfeite: o texto em pt-BR é o que vale. */
export const text = {
  gameTitle: 'Minasoko',
  gameKanji: '水底',
  sealKanji: '凪',

  title: {
    play: { label: 'Jogar', kanji: '始' },
    /** Com um jogo salvo, "Jogar" vira estas duas. */
    continue: { label: 'Continuar', kanji: '続' },
    newGame: { label: 'Novo jogo', kanji: '新' },
    settings: { label: 'Configurações', kanji: '設定' },
    help: { label: 'Ajuda', kanji: '手引' },
  },

  boot: {
    loading: 'Carregando…',
    physics: 'Assentando o chão…',
    world: 'Erguendo o vale…',
    nagi: 'Acordando a Nagi…',
  },

  /** Abertura: o pergaminho que conta a história ao clicar em Jogar. */
  story: {
    label: 'Abertura',
    next: 'Continuar',
    skip: 'Pular',
    hint: 'Enter ou clique: continuar · Esc: pular',
    numerals: ['一', '二', '三', '四', '五', '六', '七', '八', '九'],
  },

  /** Véu de viagem: o que aparece debaixo do nome da província de chegada. */
  travel: {
    water: 'Província da água',
    earth: 'Província da terra',
    fire: 'Província do fogo',
  },

  pause: {
    title: 'Pausa',
    kanji: '小休止',
    resume: { label: 'Retornar ao jogo', kanji: '再開' },
    map: { label: 'Mapa', kanji: '地図' },
    settings: { label: 'Configurações', kanji: '設定' },
    help: { label: 'Ajuda', kanji: '手引' },
    toTitle: { label: 'Retornar ao menu principal', kanji: '表題' },
  },

  confirmTitle: {
    title: 'Retornar ao menu principal?',
    kanji: '表題',
    message: 'O jogo fica salvo onde você está.',
    no: { label: 'Não, continuar aqui', kanji: '否' },
    yes: { label: 'Sim, retornar', kanji: '諾' },
  },

  confirmNewGame: {
    title: 'Começar um novo jogo?',
    kanji: '新',
    message: 'O jogo salvo será apagado.',
    no: { label: 'Não, voltar', kanji: '否' },
    yes: { label: 'Sim, começar de novo', kanji: '諾' },
  },

  settings: {
    title: 'Configurações',
    kanji: '設定',
    tabs: { graphics: 'Gráficos', camera: 'Câmera e controle', audio: 'Áudio', bindings: 'Teclas' },
    quality: 'Qualidade',
    qualityOptions: { auto: 'Automática', low: 'Baixa', medium: 'Média', high: 'Alta', custom: 'Personalizada' },
    showFps: 'Mostrar FPS',
    graphicsNote: 'Na qualidade automática o jogo se ajusta sozinho para manter o quadro fluido. Mexer nas opções abaixo passa para a personalizada.',
    resolution: 'Resolução interna',
    shadows: 'Sombras',
    shadowOptions: { off: 'Desligadas', low: 'Baixas', high: 'Altas' },
    grass: 'Grama',
    grassOptions: { off: 'Desligada', low: 'Rala', high: 'Cheia' },
    viewDistance: 'Distância de visão',
    mouseSensitivity: 'Sensibilidade do mouse',
    stickSensitivity: 'Sensibilidade do analógico',
    invertY: 'Inverter eixo vertical',
    fov: 'Campo de visão',
    master: 'Volume geral',
    music: 'Música',
    sfx: 'Efeitos',
    subtitles: 'Legendas das falas',
    hints: 'Dicas na tela',
    bindingsNote: 'Só o teclado pode ser trocado. As setas também movem a Nagi.',
    restore: 'Restaurar padrão',
    yes: 'Sim',
    no: 'Não',
    pressKey: 'Aperte uma tecla…',
    reservedKey: 'Essa tecla é reservada. Escolha outra.',
  },

  help: {
    title: 'Ajuda',
    kanji: '手引',
    commands: 'Comandos',
    keyboard: 'Teclado',
    gamepad: 'Controle',
    camera: 'Câmera',
    cameraKeyboard: 'Mouse',
    cameraPad: 'Analógico direito',
    tips: 'Movimentos',
    tipList: [
      'Segure o pulo para ir mais alto; solte cedo para um pulo curto.',
      'No ar, pule de novo para dar um mortal.',
      'Ataque até três vezes seguidas para o combo.',
      'Role para atravessar o perigo; dá para rolar no meio de um ataque.',
      'Pule contra uma borda para se pendurar. Pular sobe, agachar solta.',
      'Agachada, a Nagi passa por baixo de vãos. Correr levanta.',
      'A Nagi não nada. Na água funda o Mogu vem buscá-la, se estiver perto e com água no prato; senão, ela volta à margem.',
      'Nas costas do Mogu, os comandos de movimento guiam os dois. Empurre contra a margem ou pule perto do seco para descer.',
      'Com o Mogu nadando ao lado, interagir faz a Nagi subir nas costas dele.',
      'Perto de alguém ou de algo com que dá para interagir, um aviso aparece em cima, com a tecla: cumprimentar, acender, subir no Mogu, reverência.',
      'A tigelinha no canto de baixo é o prato do Mogu; o risco marca o mínimo para o jato.',
      'No mapa, Enter ou um clique põe o marcador; de novo em cima dele, tira. A faixa no alto da tela aponta para ele.',
      'Comando do Mogu: mire com a câmera. Numa lanterna acesa (o losango aparece em cima), ele vai até perto e apaga com um jato d\'água; na água, ele vai encher o prato.',
      'O jato gasta 30% do prato: sem água, o Mogu cobre a cabeça e não atira.',
      'Perto de uma lanterna apagada, interagir faz a Nagi acendê-la de novo.',
      'O Mogu evita a luz das lanternas: segue a Nagi pela beira da claridade.',
      'Na água rasa a Nagi anda mais devagar; quanto mais funda, mais lenta.',
      'Parada perto do Mogu, interagir faz uma reverência: ele se curva de volta e derrama o prato.',
      'Longe do Mogu, interagir chama por ele.',
      'O Mogu não fala: aprenda os gestos e os sons dele. Quando ele aponta, há perigo.',
    ],
  },

  map: {
    title: 'Mapa',
    kanji: '地図',
    none: 'Não há mapa desta região.',
    north: '北',
    pinElsewhere: 'Marcador em',
    goal: 'Rumo',
    legend: { you: 'Nagi', goal: 'Objetivo', pin: 'Marcador', building: 'Construção', gate: 'Portão para outra região', water: 'Água', grove: 'Bosque', trail: 'Trilha', slope: 'Encosta' },
  },

  waypoint: { east: '東', south: '南', west: '西', via: 'Portão para' },

  hints: {
    list: '↑ ↓ escolher · Enter confirmar · Esc voltar',
    root: '↑ ↓ escolher · Enter confirmar',
    settings: '↑ ↓ escolher · ← → ajustar · Q E trocar de aba · Esc voltar',
    scroll: '↑ ↓ rolar · Esc voltar',
    map: '↑ ↓ ← → mover · Q E zoom · Enter marcar · Esc voltar',
    back: 'Esc voltar',
  },
} as const;

export const actionLabels: Record<BindAction, string> = {
  moveForward: 'Andar para frente',
  moveBack: 'Andar para trás',
  moveLeft: 'Andar para a esquerda',
  moveRight: 'Andar para a direita',
  sprint: 'Correr',
  walk: 'Andar devagar',
  jump: 'Pular',
  attack: 'Atacar',
  roll: 'Rolar',
  crouch: 'Agachar',
  lockOn: 'Travar a mira',
  interact: 'Interagir',
  command: 'Comando do Mogu',
  map: 'Abrir o mapa',
  pause: 'Pausar',
  debug: 'Ferramentas de debug',
};

/** Botão do controle (layout Xbox) de cada ação; fixo nesta versão. */
export const padLabels: Record<BindAction, string> = {
  moveForward: 'Analógico esq.',
  moveBack: 'Analógico esq.',
  moveLeft: 'Analógico esq.',
  moveRight: 'Analógico esq.',
  sprint: 'RB ou L3',
  walk: 'Inclinar pouco',
  jump: 'A',
  attack: 'X',
  roll: 'B',
  crouch: 'R3',
  lockOn: 'LB',
  interact: 'Y',
  command: 'RT',
  map: 'Back',
  pause: 'Start',
  debug: '—',
};
