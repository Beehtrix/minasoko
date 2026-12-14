/** Valores de jogo ajustáveis (o lil-gui edita estes objetos em tempo real). */
export const PHYSICS_STEP = 1 / 60;

export const playerConfig = {
  walkSpeed: 2, // andar (segurando Alt, ou pouco analógico)
  jogSpeed: 4.5, // trote: a velocidade padrão
  runSpeed: 8, // corrida (Shift)
  acceleration: 26, // m/s² ao arrancar, no chão
  deceleration: 20, // m/s² ao soltar o direcional (leve deslize)
  turnDeceleration: 55, // m/s² ao inverter a direção (freada firme)
  airControl: 0.35, // fração da aceleração no ar
  gravity: 28,
  fallGravityScale: 1.4, // a queda é mais pesada que a subida
  jumpHeight: 1.4, // altura do pulo cheio (segurando o botão)
  jumpCutScale: 0.45, // soltar o botão na subida multiplica a velocidade vertical por isto
  coyoteTime: 0.1, // pode pular um pouco depois de sair da borda
  maxFallSpeed: 40,
  landImpactMin: 13, // m/s de queda a partir do qual o pouso "pesa"
  landSlow: 0.5, // fração da velocidade horizontal mantida num pouso pesado
  landSlowTime: 0.15, // s de arranque reduzido depois de um pouso pesado
  turnTime: 0.09, // s: constante de tempo do giro (rápido no começo, assenta suave)
  maxTurnSpeed: 18, // rad/s: teto do giro
  radius: 0.35,
  height: 1.8,
  stepHeight: 0.4,
  maxSlopeDeg: 45,
  // Rolamento: sai rápido, perde velocidade no fim e passa por baixo do que só passa agachada
  rollTime: 0.6, // s
  rollSpeed: 7.5, // m/s na saída
  rollEndSpeed: 4, // m/s ao levantar
  rollSteer: 1.5, // rad/s que dá para curvar durante o rolamento
  rollCooldown: 0.25, // s até poder rolar de novo
  rollIframes: [0.12, 0.62] as [number, number], // trecho do rolamento (fração) em que nenhum golpe a acerta
  // Levar um golpe: o empurrão some em `knockTime` s, e nesse tempo o controle não responde
  knockTime: 0.32,
  // Pulo no ar: um segundo pulo, com mortal para a frente
  airJumps: 1,
  airJumpHeight: 1.1,
  flipTime: 0.5, // s que o mortal leva
  // Ataque: os golpes ficam na tabela de player/attacks.ts
  // Agachar
  crouchSpeed: 2.2,
  crouchHeight: 1.1,
  // Bordas: a Nagi agarra se o topo estiver entre ledgeMin e ledgeMax acima dos pés
  ledgeMin: 1.3,
  ledgeMax: 2.1,
  hangDrop: 1.7, // distância do topo da borda até os pés quando pendurada
  climbTime: 0.45,
  shimmySpeed: 1.6,
  grabCooldown: 0.35,
  // Água: até aqui a Nagi anda dentro d'água; mais fundo, o Mogu a busca (ou ela volta à margem)
  wadeDepth: 1.1,
  // O "último lugar seco" (player/deep-water-guard.ts) só vale com menos água que isto (m) acima
  // dele: ao ser guardado e de novo antes de ela voltar para lá (a água pode ter subido)
  safeSpotDepth: 0.25,
  // No raso ela perde velocidade a partir desta fundura (m), até `wadeSlow` com a água no peito
  wadeFrom: 0.25,
  wadeSlow: 0.5,
  // Animação de locomoção (só pose: nada disto muda o movimento)
  headLead: 0.5, // fração da curva que a cabeça vira antes do corpo
  brakeFrom: 1.5, // m/s: freando a partir disto, a pose de freada entra
  skidFrom: 5, // m/s: freando a partir disto, vira derrapagem
  turnStepAngle: 45, // graus girados parada para cada passinho
  // Mira travada: a velocidade de quem anda de guarda (sem Shift) e o giro (s) para encarar o alvo
  guardSpeed: 2.2,
  guardTurnTime: 0.07,
};

export const cameraConfig = {
  distance: 5,
  minDistance: 0.6,
  height: 1.5, // altura do ponto de mira acima dos pés
  fov: 60,
  sensitivity: 1,
  minPitch: -1.2,
  maxPitch: 1.1,
  collisionRadius: 0.2,
  // Algo baixo (pedra, mureta) entre a câmera e o corpo dela, com o peito à vista: a câmera sobe
  // por cima, até este tanto de inclinação a mais (rad), olhando a linha até esta altura dos pés (m)
  occlusionLiftMax: 0.6,
  occlusionHipHeight: 0.7,
  followLerp: 18,
  // Em movimento (desligado com "reduzir movimento")
  fovKick: 6, // graus a mais no campo de visão correndo
  rollMax: 1.5, // graus de inclinação nas curvas
  rollGain: 0.0045, // inclinação (rad) por (rad/s de giro × m/s)
  landDip: 0.12, // m que a mira desce no pouso mais pesado
  // Conversa: a câmera chega mais perto, de lado (rad a partir das costas dela), quase na altura
  // dos olhos, mirando entre os dois (fração do caminho até quem fala com ela) e mais baixo (m),
  // para os dois subirem na tela e ficarem acima da caixa de fala
  talkDistance: 3.3,
  talkDrop: 0.8,
  talkSide: 0.95,
  talkPitch: 0.14,
  talkBetween: 0.42,
  talkTurn: 3,
};

/** Vida da Nagi, em pontos: cada pincelada na tela vale 2 (dá para perder meia). */
export const healthConfig = {
  max: 10,
  // O máximo com os selos de tinta (cada um soma 2 pontos, uma pincelada)
  maxCap: 20,
  inkSeal: 2,
  // Depois de um golpe, quanto tempo (s) nada mais tira vida
  iframes: 0.8,
  // Ao voltar depois de cair, quanto tempo (s) nada a fere
  respawnGrace: 2,
  // Quanto custa voltar sozinha da água funda (sem o Mogu) e cair no vazio
  drownCost: 2,
  voidCost: 2,
};

/**
 * A defesa da Nagi (combat/defense.ts, player/guard.ts): o aparo, o bloqueio com a postura e a
 * esquiva perfeita. Um botão só, Guarda: aperto = janela do aparo; segurando depois dela, bloqueio.
 */
export const defenseConfig = {
  /** A janela do aparo depois do aperto (s). */
  parryWindow: 0.18,
  /** Um novo aperto antes disto (s, contado do aperto anterior) não reabre a janela: nada de metralhar. */
  parryCooldown: 0.45,
  /** O cone da frente (graus, no total) em que um golpe se apara ou bloqueia. */
  guardCone: 120,
  /** Bloqueando, anda a esta velocidade (m/s), sem correr. */
  guardSpeed: 1.8,
  /** O empurrão de um golpe bloqueado vale ×isto (o pulinho some). */
  blockKnock: 0.35,
  /** A postura: enche com o que se bloqueia (dano do golpe × `postureCost`); cheia, a guarda quebra. */
  postureMax: 10,
  postureCost: 1.5,
  /** Um aparo bem feito tira isto da postura. */
  parryRelief: 2,
  /** Esvazia a tanto por segundo, depois de `postureDelay` s sem bloquear nada; ×`postureRegenStill` parada sem guarda. */
  postureRegen: 2.5,
  postureRegenStill: 1.8,
  postureDelay: 0.8,
  /** Guarda quebrada: atordoada (s), sem agir nem guardar; a postura volta a zero no fim. */
  guardBreakTime: 1.1,
  /** Esquiva perfeita: o golpe teria pegado com o rolamento até esta fração (o rolamento dura `playerConfig.rollTime`). */
  perfectWindow: 0.35,
  /** Câmera lenta da esquiva perfeita: escala do tempo, quanto dura (s reais) e a volta (s reais). */
  slowScale: 0.35,
  slowTime: 0.45,
  slowEase: 0.2,
  /** Depois de um aparo ou esquiva perfeita, atacar até isto (s) sai o contra-golpe. */
  counterWindow: 0.7,
  /** Quem foi aparado cambaleia (s): não ataca nem se vira; o golpe dela vale ×`enemyAiConfig.punishScale`. */
  staggerTime: 1.1,
};

/** Os bonecos de treino do pátio do dojo (combat/training-dummy.ts e training-spinner.ts). */
export const trainingConfig = {
  // Boneco de palha: aguenta `toughness` pontos e desmonta; volta amarrado em `respawn` s
  dummyToughness: 12,
  dummyRespawn: 4,
  // A mola do balanço: dureza (1/s²), amortecimento (1/s), quanto inclina (rad) por m/s de
  // empurrão do golpe e a inclinação máxima (rad)
  dummyStiffness: 70,
  dummyDamping: 6,
  dummyTiltPerKnock: 0.075,
  dummyMaxTilt: 0.55,
  // O giratório: os braços (altura do chão e comprimento, m), o giro à toa e o da volta rápida
  // (rad/s), quanto dura cada parte do ritmo (s) e quantas voltas a rápida dá
  spinnerHighArm: 1.3,
  spinnerLowArm: 0.35,
  spinnerArmLength: 1.15,
  spinnerIdleSpeed: 0.7,
  spinnerSwingSpeed: 8.5,
  spinnerIdleTime: [2.2, 3.4] as [number, number],
  spinnerWarnTime: 0.75,
  spinnerSwingTurns: 1.5,
  /** Bater nele no aviso adia a volta rápida por isto (s), uma vez por aviso. */
  spinnerDelay: 0.6,
  // O braço acerta a Nagi: dano (pontos), o empurrão (m/s) e o pulinho (m/s)
  spinnerDamage: 1,
  spinnerKnock: 6,
  spinnerLift: 2.5,
};

/** Os inimigos apanhando (enemies/enemy-combat.ts). */
export const enemyConfig = {
  /** Pontos de vida de cada um. Um combo do chão (1 + 1 + 2) tira 4. */
  hp: { kawauso: 6, 'kurozumi-soldier': 8, funayurei: 5, 'nure-onna': 10 },
  /** O corpo que leva golpe e que a Nagi não atravessa: raio e altura (m). */
  radius: { kawauso: 0.32, 'kurozumi-soldier': 0.36, funayurei: 0.34, 'nure-onna': 0.42 },
  height: { kawauso: 1.65, 'kurozumi-soldier': 1.75, funayurei: 1.7, 'nure-onna': 1.9 },
  /** Do empurrão do golpe (m/s), quanto vira recuo; e o freio do recuo (1/s). */
  knockScale: 0.55,
  knockDrag: 7,
  /** O tranco: quanto dura (s) e a mola da inclinação (como a do boneco de treino). */
  hurtTime: 0.35,
  tiltPerKnock: 0.05,
  maxTilt: 0.4,
  stiffness: 60,
  damping: 7,
  /** Em guarda: quanto tempo sem apanhar até desistir (s), e a distância da Nagi (m) em que desiste antes. */
  guardTime: 5,
  guardDrop: 10,
  /** Giro para encarar a Nagi (1/s). */
  guardTurn: 8,
  /** Desmaiado: quanto tempo no mínimo (s) e quão longe a Nagi precisa estar (m) para ele levantar. */
  wakeAfter: 30,
  wakeDistance: 15,
  /** Cair (s) e levantar (s). */
  fallTime: 0.5,
  riseTime: 1.2,
  /** Funayūrei: a partir de que fundura (m) a água o refaz, quantos pontos por segundo, depois de quanto tempo sem apanhar (s), e quanto fica afundado (s). */
  deepWater: 1,
  regen: 1,
  regenDelay: 1.5,
  sunkTime: 4,
};

/** A furtividade: luz, postura, movimento, esconderijos e ruídos (world/stealth.ts, enemies/enemy-senses.ts). */
export const stealthConfig = {
  // Luz: cheia até esta fração do raio da lanterna, apagando até a borda
  lightCore: 0.6,
  // Postura e movimento (visibilidade = luz × postura × movimento, até 1)
  // crouchFactor 0,5 → 0,4 (fase 8): agachada a 4–5 m de uma ronda de kawauso de dia, ela era vista
  // (alerta até 5 m); com 0,4, o piso abaixo e a `sightRate` nova, a suspeita para em ~0,4 a 4 m e
  // ~0,25 a 5 m. (O jogo ainda não tem noite: a luz de fundo é sempre 1, e o escuro só vai contar
  // quando houver noite ou lugares escuros.)
  crouchFactor: 0.4,
  stillSpeed: 0.3, // abaixo disto (m/s), parada
  stillFactor: 0.7,
  walkSpeed: 2, // daqui até runSpeed, andando (×1)
  runSpeed: 4.5, // acima disto (m/s), correndo
  runFactor: 1.5,
  // Na água até a cintura fica mais difícil de ver
  waistDepth: 0.5,
  waterFactor: 0.8,
  // Escondida: agachada no capim alto, ou com algo sólido até esta altura (m) acima da cabeça
  coverAbove: 1.3,
  // Capim alto: algum tufo alto a até isto (m) dos pés
  tallGrassReach: 0.75,
  // Linha de visão: uma batida a menos disto (m) do alvo não tapa (é o próprio alvo)
  sightMargin: 0.3,
  // Vista: o alcance encolhe com a visibilidade (alcance × (base + (1 − base) × visibilidade))
  rangeBase: 0.35,
  // Quanto vale ver alguém de visibilidade quase 0 dentro do alcance (sight × (piso + (1 − piso) ×
  // visibilidade)). 0,4 → 0,2 (fase 8): com 0,4 a postura quase não pesava perto (agachada a 4,5 m
  // contava como em pé a 8 m); com 0,2 agachar e o escuro valem de verdade
  sightFloor: 0.2,
  touch: 1, // a menos disto (m), sente até escondida
  smokeTouch: 0.5, // dentro da fumaça, só esbarrando (m): a fumaça arde nos olhos
  eyeHeight: 0.92, // os olhos, em fração da altura de quem olha
  chestHeight: 0.7, // o alvo, em fração da altura dela
  moguRange: 8,
  // Ruídos (raio em m). Conferidos na fase 8 e mantidos: com o ouvido do kawauso (×1,3), passos atrás
  // dele por 2 s o deixam desconfiado a até 3 m andando, 5 m no trote e 7–8 m correndo, e agachada
  // nunca; um pouso de pulo comum a até 4 m (de uma queda alta, 6 m). O soldado (×0,7): 1, 2 e 4 m.
  quietStep: 0.36, // passo com força abaixo disto: agachada
  quietRadius: 0.8,
  walkStep: 0.44, // força do passo andando (3 m) …
  walkRadius: 3,
  runStep: 0.87, // … e correndo (6,5 m)
  runRadius: 6.5,
  runNoise: 0.7, // força a partir da qual o passo conta como corrida
  wadeFactor: 1.6, // água rasa: passo mais alto
  grassFactor: 0.6, // capim: mais baixo
  landRadius: [4, 9] as [number, number], // pouso leve a pesado
  attackRadius: 6,
  hitRadius: 10,
  splashRadius: 10,
  rollRadius: 4,
  handRadius: 2, // agarrar, escalar
  // Ouvido: cheio até esta fração do raio, sumindo até a borda
  hearCore: 0.3,
  // Lanterna que apaga: quem está perto vai ver
  dousedRange: 14,
  dousedHeard: 0.6,
};

/** A cabeça dos inimigos: suspeita, alerta, busca, perseguição, turno de ataque (enemies/enemy-brain.ts). */
export const enemyAiConfig = {
  /** A suspeita (0 a 1): a partir daqui ele desconfia; em 1, alerta. */
  suspicious: 0.5,
  /**
   * Quanto sobe por segundo vendo a Nagi com `sight` 1; bem perto, ×(1 + nearBoost).
   * 0,75 → 0,42 (fase 8, medido em simulação com a percepção e a cabeça de verdade, kawauso de
   * frente, de dia): andando a 8 m, a suspeita chegava em 0,6 s e o alerta 0,6 s depois, sem tempo
   * de reagir. Agora: 1,1 s até a marca laranja e mais 1,1 s até o alerta (a 6 m, 0,85 s + 0,85 s;
   * a 10 m, 1,4 s + 1,4 s). De perto continua rápido (a 3 m, alerta em 0,9 s) e, correndo, o ruído
   * já o deixa desconfiado antes. Com `crouchFactor` e `sightFloor`: agachada, de dia, a ronda do
   * kawauso passa a 4 m sem desconfiar (no escuro, a 2 m) e a do soldado, a 2–3 m.
   */
  sightRate: 0.42,
  nearBoost: 1.5,
  /** Um ruído ouvido com força 1 (já atenuado) soma isto de uma vez; ruído sozinho não passa de `noiseCap`. Abaixo de `hearFloor`, ninguém liga. */
  noiseGain: 0.9,
  noiseCap: 0.9,
  hearFloor: 0.05,
  /** Um companheiro desmaiado à vista: a suspeita vai pelo menos a isto. Cada corpo conta uma vez por `fallenMemory` s. */
  fallenSuspicion: 0.65,
  fallenMemory: 60,
  /** Empurrado pelo jato do Mogu (sem dano): a suspeita vai pelo menos a isto, e ele vai ver de onde veio. */
  pushSuspicion: 0.7,
  /** Sem nada por `holdTime` s, a suspeita desce `decay` por segundo. */
  holdTime: 1.5,
  // decay fica em 0,1 (fase 8: com 0,15 quem desconfiava de algo a ~5 m desistia no meio do caminho,
  // antes de chegar para olhar; o soldado, lento para virar, leva ~6 s até lá)
  decay: 0.1,
  /** Desconfiado: para e vira por isto (s) antes de ir olhar; para a `lookStop` m do ponto (chegou a `lookReach`); sem nada por `calmTime` s depois de chegar, volta; desiste de chegar em `lookTime` s. */
  pauseTime: 0.8,
  lookStop: 1,
  lookReach: 1.8,
  calmTime: 4,
  lookTime: 12,
  /** Fração do passo de ronda indo olhar (desconfiado) e procurando (busca). */
  lookPace: 0.6,
  searchPace: 1.15,
  /** Alerta: sem vê-la por isto (s), vira busca. */
  loseTime: 3,
  /** Busca: quanto dura (s), quantos pontos confere em volta do último, a que distância (m), e quanto olha em volta em cada um (s). */
  searchTime: 10,
  searchPoints: 3,
  searchSpread: 5,
  searchLook: 1.8,
  /** Volta: a suspeita fica em no máximo isto; mais atento por `vigilanceTime` s (a suspeita sobe ×vigilance); chega à ronda em até `returnTime` s. */
  returnSuspicion: 0.3,
  vigilanceTime: 60,
  vigilance: 1.5,
  returnTime: 40,
  /** Ninguém persegue a Nagi a mais disto do posto dele (m). */
  giveUp: 40,
  /** Enquanto a vê, grita para os vizinhos (a até `Tactics.callRadius`) a cada isto (s). */
  alarmEvery: 1,
  /** Turno de ataque: quantos atacam ao mesmo tempo (no mapa todo); os outros rodeiam na `Tactics.waitRange`. */
  maxAttackers: 2,
  /** Pede a vez a até `Tactics.attackReach` + isto (m); larga a vez se segurar por `tokenHold` s sem atacar. */
  tokenReach: 1.5,
  tokenHold: 4,
  /** Só ataca com ela a até isto da frente (rad); se o ataque recusar, tenta de novo em `retryRest` s. */
  attackCone: 0.6,
  retryRest: 0.4,
  /** O recuo depois do golpe (`Tactics.retreatAfterAttack` m) dura no máximo isto (s). */
  retreatTime: 0.8,
  /** Golpe por trás na recuperação de um ataque (a janela para bater nele): o dano vale ×isto. */
  punishScale: 2,
  /** Caminho: refeito a cada `repath` s, ou quando o alvo andou mais de `repathMove` m; folga do A* (m); além de `pathMax` m nem tenta. */
  repath: 0.5,
  repathMove: 1.5,
  pathSlack: 8,
  pathMax: 45,
  /** Rodeando: o passo para o lado (m). Perto demais, sai de costas a esta fração da `Tactics.chaseSpeed`. */
  strafeStep: 1.5,
  backPace: 0.7,
  /** O funayūrei só vai onde a água é mais funda que isto (m), até `deepLeash` m do posto. Quem anda não entra em água mais funda que `shallowMax` (m). */
  deepWater: 1,
  deepLeash: 18,
  shallowMax: 0.25,
  /** Golpe sem ninguém à vista (kunai do escuro): procura a esta distância na direção de onde veio (m). */
  hitGuess: 8,
  /** Ataque furtivo: por trás é mais disto da frente dele (graus); a lâmina tem de passar a até `sneakReach` m do corpo. */
  sneakAngle: 110,
  sneakReach: 1.6,
  /** Se debatendo na água funda: a braçada (rad/s). */
  flounderStroke: 9,
};

/** Os ataques dos inimigos: preparo, alcance, dano, empurrão (enemies/enemy-attacks.ts). */
export const enemyAttackConfig = {
  /** Giro no preparo, virando para ela (rad/s); depois do preparo o golpe vai reto (dá para sair de lado). */
  turn: { kawauso: 7, 'kurozumi-soldier': 1.8, funayurei: 2.5, 'nure-onna': 3 },
  /** O máximo que um ataque move o corpo num passo (m): o avanço não atravessa nada. */
  maxStep: 0.12,
  /** Folga (m) entre o corpo dele e o dela quando o avanço para (não passa por cima dela). */
  bodyGap: 0.05,
  // Cada ataque: preparo, golpe e recuperação (s); dano (pontos), empurrão e pulinho (m/s); e de
  // que distância (m) começar faz sentido (`range`, o cérebro escolhe por ela)
  /** Soldado, estocada: recua a lança, avança o corpo `lunge` e a ponta chega a `reach` dele. */
  thrust: { windup: 0.6, strike: 0.3, recover: 0.65, lunge: 1.5, reach: 2.4, grip: 0.3, height: [1.2, 0.85] as [number, number], radius: 0.07, damage: 2, knock: 6.5, lift: 2.5, range: [1.2, 3.4] as [number, number] },
  /** Soldado, varredura baixa: a lança passa rente ao chão num arco à frente (graus; + = esquerda dele). Pula-se. */
  sweep: { windup: 0.5, strike: 0.3, recover: 0.55, arc: [-85, 85] as [number, number], inner: 0.4, reach: 2.3, height: 0.3, clear: 0.35, radius: 0.08, damage: 1, knock: 4, lift: 3, range: [0.6, 2.4] as [number, number] },
  /** Kawauso, investida: avança `dash` e corta; às vezes (`double`) corta de novo; salta para trás `hop`. */
  lunge: { windup: 0.35, strike: 0.24, second: 0.2, double: 0.4, recover: 0.5, dash: 2, hop: 1.5, hopTime: 0.3, reach: 1.15, height: 1.05, radius: 0.32, damage: 1, knock: 4.5, lift: 2, range: [1.4, 3.3] as [number, number] },
  /**
   * Funayūrei, concha: joga água em arco onde ela vai estar (`lead` × a velocidade dela × o voo).
   * `flight` acompanha o JET_FLIGHT dos WaterJets (render/water-jet.ts), que desenham a água.
   * Pega se cair a até `splash` (m) da cápsula dela.
   */
  ladle: { windup: 0.8, strike: 0.2, recover: 0.7, reachMax: 10, flight: 0.5, lead: 1, hand: 1.35, splash: 0.6, damage: 1, knock: 2.5, lift: 1.5, range: [3, 10] as [number, number] },
  /** Nure-onna, chicote da cauda: baixo, num arco à frente (graus) até `reach`. Pula-se. */
  tail: { windup: 0.6, strike: 0.35, recover: 0.6, arc: [-110, 100] as [number, number], inner: 0.5, reach: 3.5, height: 0.25, clear: 0.4, radius: 0.16, damage: 2, knock: 6.5, lift: 3.5, range: [0.8, 3.5] as [number, number] },
  /** Nure-onna, bote: o tronco avança `reach`; a recuperação longa é a janela para bater nela. */
  strike: { windup: 0.55, strike: 0.22, recover: 1.05, reach: 2, height: [1.3, 0.95] as [number, number], radius: 0.4, damage: 2, knock: 7, lift: 2.5, range: [0.6, 2.6] as [number, number] },
};

/** A kunai: velocidade, alcance, dano, ajuda de mira, ruído (combat/kunai.ts). */
export const kunaiConfig = {
  // O voo: reta e rápida, com uma gravidade leve (a mira já compensa a queda)
  speed: 30, // m/s
  gravity: 2, // m/s² enquanto voa
  fallGravity: 9.81, // m/s² depois do alcance, caindo
  maxRange: 35, // m: daí ela perde a força e cai
  maxLife: 6, // s no ar, no máximo (caiu num buraco sem fundo: some)
  // O acerto: 1 de dano, um empurrãozinho; a esfera da lâmina contra a cápsula do alvo
  damage: 1,
  knockback: 2, // m/s
  hitRadius: 0.08, // m
  sampleStep: 0.1, // m entre as amostras do segmento contra os alvos
  // A mira: travado, no peito; sem trava, o mais perto num cone à frente; sem ninguém, reto e
  // um pouco para baixo, até o chão a ~12 m
  chest: 0.6, // fração da altura do alvo
  assistCone: 15, // graus, para cada lado da frente
  assistRange: 20, // m
  groundAhead: 12, // m
  // Jogar de novo só depois disto (s)
  cooldown: 0.35,
  // Cravada na parede, fica tantos segundos e cai no chão como item; a ponta entra tanto (m)
  stickSeconds: 20,
  embed: 0.04,
  // Chão: a normal com y acima disto (o resto é parede)
  groundNormal: 0.7,
  // O barulho onde ela bate (os guardas vêm ver)
  noiseRadius: 10, // m
  noiseStrength: 1,
};

/** O jato do Mogu empurrando e o kawauso na água funda (enemies/jet-push.ts, enemy-combat.ts). */
export const jetPushConfig = {
  /** Até onde (m, no chão) do ponto final do jato alguém é empurrado, e a folga vertical (m) acima da cabeça e abaixo dos pés. */
  reach: 1.2,
  vertical: 0.8,
  /**
   * O empurrão em terra (m/s) e o freio dele (1/s): escorrega `speed / drag` = 4 m, como antes, mas
   * em ~0,8 s (antes 28 m/s com o freio do golpe, 7/s: os mesmos 4 m num tranco de 0,3 s, que mal
   * se via). Fase 8: o freio é só do jato; o recuo dos golpes segue com `enemyConfig.knockDrag`.
   */
  speed: 12,
  drag: 3,
  /**
   * A água funda à frente: procurada até `waterReach` m, num leque de ±`waterCone` graus em volta do
   * rumo; achada, o empurrão leva até ela e `waterInto` m para dentro (jet-push.ts). Medido na fase 8
   * (com física, kawauso em cada beira seca a até 1,5 m da água, jato mirado para a água): da beira
   * à água funda são 2,5–4 m na maré baixa e média e 3–7,5 m na alta (mediana 5) em Minasoko, ~3 m
   * em Iwane e 4,5–5,5 m em Homura. Caem na água funda: Minasoko 93–97% em qualquer maré (antes 85%
   * na baixa e média e 40% na alta), mesmo errando a mira em 40° (88–92%); Homura 10 de 16 (antes 3;
   * nas outras não há água funda a menos de 20 m). Nenhuma ronda de kawauso passa a menos de 54 m da
   * água funda (elas contornam as casas, longe da beira): o jato na água é para quem atrai o kawauso
   * até a margem.
   */
  waterReach: 9,
  waterCone: 25,
  waterInto: 0.8,
  /** Quem anda: a partir de que fundura (m) se debate (no peito do kawauso), e abaixo de que fundura (m) já saiu da água. */
  flounderDepth: 0.9,
  shoreDepth: 0.25,
  /** Quanto tempo (s) se debate antes de nadar para a margem: o kawauso, leve, mais; o soldado, de armadura, menos (ele afunda os pés e sai andando). */
  flounderTime: { kawauso: 4, 'kurozumi-soldier': 2.5 } as Record<string, number>,
  /** Se debatendo, quanto anda para a margem (m/s); depois, nadando. */
  thrashSpeed: 0.35,
  swimSpeed: 1,
  /** Na água funda, o dano de cada golpe vale isto vezes mais. */
  damageScale: 2,
  /** Os pés ficam isto (m) abaixo da superfície (a cabeça e os ombros de fora). */
  floatDepth: 0.95,
  /** Até onde (m) procurar a margem mais perto, e de quanto em quanto tempo (s) reconferir. */
  shoreSearch: 16,
  shoreRecheck: 1,
};

/** A reverência do kawauso ao Mogu (enemies/kawauso-bow.ts). */
export const bowConfig = {
  /** Até onde (m) do Mogu o kawauso se curva. */
  reach: 6,
  /** Curvar (s), ficar curvado (s), voltar (s). */
  down: 0.6,
  hold: 1.6,
  up: 0.5,
  /** Interrompido (golpe): o quanto leva para endireitar (s). */
  snap: 0.15,
  /** Cada kawauso se curva no máximo uma vez neste tempo (s). */
  cooldown: 90,
  /** Giro para encarar o Mogu (1/s). */
  turn: 6,
};

/**
 * O arremesso em arco (combat/lob.ts), comum à pedrinha, à bomba de fumaça e aos estrepes: a
 * gravidade do voo, o tempo de voo (pela distância, entre `minFlight` e `maxFlight`), o raio do
 * objeto contra os alvos e a ajuda de mira (o mesmo cone da kunai).
 */
export const lobConfig = {
  gravity: 14,
  /** Voa a esta velocidade média (m/s): o tempo de voo é a distância dividida por ela. */
  pace: 14,
  minFlight: 0.3,
  maxFlight: 1.1,
  hitRadius: 0.08,
  sampleStep: 0.1,
  /** A ajuda de mira: o alvo travável mais perto neste meio-cone (graus), até este alcance (m). */
  assistCone: 15,
  assistRange: 20,
  /** Some se não pousar em tanto tempo (s), ou caindo abaixo do mundo. */
  maxLife: 4,
  /** Espera entre um arremesso e outro (s). */
  cooldown: 0.35,
};

/** A pedrinha (combat/pebble.ts). */
export const pebbleConfig = {
  /** Até onde vai (m), no alvo ou não; sem alvo, cai a `ahead` m à frente dela. */
  range: 15,
  ahead: 12,
  /** Gira no ar (graus por segundo). */
  spin: 540,
  /** O barulho onde bate: forte e longe (os guardas vêm ver; sozinho, não põe ninguém em alerta). */
  // Mais que 1: perto do ponto o ruído satura, e a ~6 m de um soldado (audição 0,7) ainda passa
  // da desconfiança (no jogo, com 12 m e 1, ele só virava a cabeça)
  noiseRadius: 14, // m
  noiseStrength: 1.5,
  /** Batendo num corpo, ela quica de volta e cai a tanto (m) dele, do lado de quem jogou: o barulho é ali. */
  bounceBack: 0.8,
};

/** A bomba de fumaça e a nuvem (combat/smoke-bomb.ts, world/smoke.ts, render/smoke-fx.ts). */
export const smokeConfig = {
  // O arremesso
  /** Alcance (m), no alvo ou não; sem alvo, cai a tanto à frente dela. */
  range: 12,
  ahead: 7,
  /** O alvo travado a menos disto (m) dos pés dela: estoura ali mesmo, aos pés, sem voo. */
  feetRange: 2,
  /** Gira no ar (graus por segundo; 0 voa de pé). */
  spin: 0,
  /** Espera entre uma bomba e outra (s), além da do arco. */
  cooldown: 0.6,
  /** O estouro se ouve um pouco: um "puf" abafado (raio em m, força 0 a 1). */
  noiseRadius: 3.5,
  noiseStrength: 0.5,
  // A nuvem
  /** O raio cheio (m), e de quanto começa no estouro (fração). */
  radius: 4,
  startRadius: 0.35,
  /** Cresce até o raio cheio em tanto tempo (s), e dura tanto ao todo (s). */
  grow: 0.7,
  life: 8,
  /** Nos últimos tantos segundos vai se desfazendo: afina e encolhe até esta fração do raio. */
  fade: 2.5,
  fadeRadius: 0.55,
  /** Leva tanto tempo (s) para engrossar a ponto de tapar a visão (quem olha vê o estouro). */
  thicken: 0.2,
  /** Do chão (um pouco abaixo dele) até esta altura (m): a nuvem é baixa e larga. */
  height: 2.5,
  below: 0.4,
  /** Nuvens ao mesmo tempo, no máximo (estourando mais uma, some a mais velha). */
  maxClouds: 4,
  // O desenho (render/smoke-fx.ts)
  /** Fumos por nuvem (o pool tem `maxClouds` × isso). */
  puffs: 48,
  /** Lado de um fumo (m), do menor ao maior, com a nuvem cheia. */
  puffSize: [2.0, 3.4] as [number, number],
  /** Cinza claro no alto, mais escuro embaixo. */
  lit: '#a8a49c',
  dark: '#6e6b66',
  opacity: 0.92,
  /** Quanto cada fumo vagueia (m) e quão depressa (ruído por segundo); sobe devagar (m/s). */
  wander: 0.45,
  wanderRate: 0.18,
  rise: 0.06,
  /** Fumos a menos disto da câmera (m) somem: dentro da nuvem dá para ver um pouco em volta. */
  nearFade: [0.6, 2.4] as [number, number],
};

/** Os estrepes makibishi (combat/caltrops.ts). */
export const caltropConfig = {
  /** O arremesso (combat/lob.ts): até onde vai no alvo travado, e onde cai sem alvo (m à frente). */
  range: 4,
  ahead: 2.2,
  /** O raio da mancha (m): quem encosta o corpo nesse círculo pisou. */
  radius: 1.5,
  /** Quantos estrepes cada mancha mostra (sorteado entre os dois). */
  piecesMin: 9,
  piecesMax: 12,
  /** O modelo é do tamanho de verdade (~6 cm): um pouco maior para se ler de longe, na câmera do jogo. */
  scale: 1.6,
  /** Na mancha, os estrepes se espalham mais no rumo do arremesso (o círculo vira uma elipse). */
  stretch: 1.25,
  /** Inclinação ao acaso de cada estrepe (graus), assentando no chão. */
  tilt: 14,
  /** Quanto dura uma mancha (s); nos últimos `sink` segundos os estrepes afundam na terra. */
  life: 60,
  sink: 3,
  /** Diferença de altura (m) acima da qual quem passa está em outro andar (não pisa). */
  reachY: 0.7,
  /** Quem pisa: o dano (uma vez por mancha), a lentidão (fração da velocidade, por quanto tempo). */
  damage: 1,
  slowFactor: 0.35,
  slowSeconds: 4,
  /** O ruído de dor de quem pisou: até onde se ouve (m) e a força (0 a 1). */
  painRadius: 8,
  painStrength: 0.8,
};

/** O dardo de sono (combat/sleep-dart.ts) e o sono dos inimigos. */
export const sleepConfig = {
  // O voo: reto, rápido e quase sem queda (a mira já compensa o pouco que cai); sem barulho nenhum
  speed: 40, // m/s
  gravity: 0.8, // m/s² enquanto voa
  fallGravity: 9.81, // m/s² depois do alcance, caindo
  maxRange: 30, // m: daí ele perde a força e cai
  maxLife: 3, // s no ar, no máximo
  /** O dardo sai da boca, não da mão: tanto (m) acima da origem que o jogo dá. */
  rise: 0.12,
  // O acerto: a agulha (uma esfera fininha) contra a cápsula do alvo
  hitRadius: 0.05, // m
  sampleStep: 0.1, // m entre as amostras do segmento contra os alvos
  // A mira (a mesma ajuda da kunai): travado, no pescoço; sem trava, o mais perto num cone à
  // frente; sem ninguém, reto à frente, na altura da boca
  chest: 0.7, // fração da altura do alvo
  assistCone: 15, // graus, para cada lado da frente
  assistRange: 22, // m
  ahead: 25, // m: sem alvo, mira um ponto tão à frente
  // Soprar de novo só depois disto (s)
  cooldown: 0.5,
  // O sono: fora do alerta, dorme tanto (s), sem alarme; em alerta, só fica tonto (lento)
  seconds: 45,
  dazeFactor: 0.5, // fração da velocidade
  dazeSeconds: 3,
};

/** A máscara kawauso (player/kawauso-mask.ts, enemies/mask-sense.ts). */
export const maskConfig = {
  /** Além disto (m), o kawauso não desconfia dela de máscara: nem a vê. */
  farRange: 6,
  /** Mais perto, quanto ele a vê (a suspeita sobe a esta fração da velocidade). */
  nearSight: 0.25,
  /** Encarada por um kawauso a até tanto (m), por tanto tempo somado (s), a máscara cai. */
  stareRange: 3,
  stareTime: 3,
  /** Quanto do tempo encarada ela esquece por segundo longe dos olhos (s/s): passar perto de novo soma. */
  stareForget: 0.25,
  /** Depois de cair, tanto tempo (s) até dar para pôr de novo. Tirar não tem espera. */
  cooldown: 10,
};

/** O salvo-conduto tegata (enemies/pass-sense.ts). */
export const passConfig = {
  /** Os tipos que respeitam o selo (ids de enemies/enemy-kinds.ts). */
  kinds: ['kurozumi-soldier'] as readonly string[],
  /**
   * Folga (m/s) acima do `stealthConfig.runSpeed` que ainda conta como andar com calma: o trote padrão
   * fica bem em cima dele e não pode piscar entre "andando" e "correndo".
   */
  runSlack: 0.3,
  /**
   * Água acima dos pés (m) a partir da qual ela já está nadando, não passando: quem chega a nado, ou
   * pulando muro, não tem o ar de quem leva o passe (vale a regra normal).
   */
  swimDepth: 0.8,
};

/** Os aldeões como testemunhas (villagers/witnesses.ts). */
export const witnessConfig = {
  /** Até onde (m) um aldeão vê a luta, um caído ou a fumaça, e o meio-ângulo (rad) da frente dele (o do `sees` da vila). */
  range: 16,
  sightHalfAngle: 1.9,
  /** Os olhos dele, acima dos pés (m). */
  eyeHeight: 1.5,
  /** Para onde ele olha num caído (m acima dos pés do caído; como os guardas) e na fumaça (m acima do estouro). */
  fallenHeight: 0.3,
  smokeHeight: 1,
  /** A borda da nuvem (m do centro): a nuvem tapa o meio, então ele vê a fumaça estourar se enxerga a borda do lado dele. */
  smokeEdge: 4.5,
  /** Dois caídos a menos disto (m) contam como o mesmo: um grito por caído, não um por passo. */
  sameBody: 2,
  /** O grito: um ruído no lugar dele, ouvido até `shoutRadius` m (os guardas que ouvem vão olhar). */
  // Longe: os postos ficam a 20 m ou mais das casas, e a audição do soldado é 0,7 (com 14 m, o grito
  // de quem viu um guarda cair do lado do posto não chegava ao outro guarda)
  shoutRadius: 26,
  shoutStrength: 1.2,
  /** O susto antes de sair correndo (s). */
  startle: 0.45,
  /** Corre para um ponto livre a esta distância (m), para longe da Nagi; na ida, a passada da tarefa vezes `pace`. */
  fleeDistance: 15,
  pace: 2.2,
  /** Agachado e escondido lá (s), antes de voltar ao que fazia. Sem caminho para fugir, encolhe-se onde está. */
  hide: 30,
};

/** A trava de mira (player/lock-on.ts). */
export const lockOnConfig = {
  /** Até onde (m) dá para travar, e a partir de quanto ela solta sozinha. */
  range: 12,
  release: 18,
  /** Só trava o que estiver até este ângulo (graus) da frente da câmera (ou bem perto dela). */
  cone: 75,
  near: 3,
  /** Mouse ou analógico direito: quanto giro (rad) de uma vez troca de alvo, e a espera (s) entre trocas. */
  flick: 0.16,
  flickCooldown: 0.35,
  /** A câmera indo para trás dela: rapidez do giro (1/s) e a inclinação que ela procura (rad). */
  cameraTurn: 6,
  cameraPitch: 0.3,
};

/** A maré do mar (world/tide.ts): o nível sobe e desce em volta do mar médio (0). */
export const tideConfig = {
  /**
   * O nível mais baixo e o mais alto (m), já com a variação do Perlin dentro.
   * low: −0,9 → −1,05 (fase 8). Os bancos de areia baixaram para o topo em −0,85 (world/tide-flats.ts),
   * para só darem pé perto da baixa (até ~+0,2 m; antes, até +0,7). Com a baixa em −0,9 o Perlin
   * deixava a parada entre −0,9 e −0,74, e o banco ficaria debaixo de um palmo em metade das baixas;
   * em −1,05 ela fica entre −1,05 e −0,89, e o banco aparece seco em toda baixa.
   */
  low: -1.05,
  high: 0.8,
  /**
   * O ciclo (s): parada na baixa, subindo, parada na alta, descendo. Continua com 6 min (fase 8): do
   * sino ao baú são ~6 s correndo (~10 s no trote) e do sino à porta do templo ~10 s, então quem
   * perde a baixa espera no máximo ~4 min ou toca o sino; o banco seco dura ~1 min e 40 s por ciclo, o baú
   * abre por ~2 min e 40 s e o banco dá pé por ~3 min e meio.
   */
  lowHold: 75,
  rising: 105,
  highHold: 75,
  falling: 105,
  /** Perlin 1D: quanto (m) o nível treme em volta da curva e quanto (fração) o ritmo acelera ou atrasa. */
  wobble: 0.08,
  pace: 0.1,
  /**
   * O sino da maré: a água corre até a próxima virada em tantos segundos e segura lá tantos.
   * rush fica em 20: dá para ver do alto do sino o banco sair da água (seco a ~19 s do toque).
   * hold: 60 → 45 (fase 8). O sino adianta a baixa, não a estica: com 45 s, depois de tocar o banco
   * fica seco ~1 min e o baú abre por ~1 min e meio (a parada natural dá ~1 min e 40 s e ~2 min e
   * 40 s), e o caminho todo leva ~10 s. Tocado por engano na baixa, a alta presa também dura menos.
   */
  rush: 20,
  hold: 45,
  /** Debug: multiplica a passagem do tempo da maré (0 congela). */
  speed: 1,
};

/**
 * O Abade do Templo Afundado, o chefe da fase 7 (enemies/abbot.ts, enemies/boss-director.ts). Tempos
 * em segundos, distâncias em metros, dano em pontos da vida da Nagi (2 = uma pincelada).
 */
export const abbotConfig = {
  /**
   * Vida: um combo do chão (1 + 1 + 2) tira 4; a vida para no limite da fase até a troca. Fase 8: a
   * meta é ~60–90 s por fase, medida com uma Nagi-robô que martela combos e rola em 0,3 s
   * (tests/abbot-pacing.test.ts). Com 48 (2/3 e 1/3) as fases duravam 6, 23 e 35 s. Agora:
   * - fase 1 (180 → 108, 72 pontos): com a guarda, cada brecha rende 2–3 golpes; o robô leva 52–59 s;
   * - fase 2 (108 → 54): uma janela de joelhos rende ~40 ao robô, então são dois giros dos sinos
   *   (~50 s; quem bate menos na janela faz três);
   * - fase 3 (54 → 0): a dança do fôlego entre as colunas; o robô leva 55–64 s sem usar o jato do Mogu
   *   (com ele, cambaleando e dano dobrado, cai mais rápido).
   * O robô não erra: quem joga de verdade fica no meio da faixa ou acima.
   */
  hp: 180,
  phases: [0.6, 0.3] as [number, number],
  /** O corpo que leva golpe e que a Nagi não atravessa (curvado, ~2,2 m; de joelhos, menos). */
  radius: 0.55,
  height: 2.2,
  kneelHeight: 1.5,
  /** Passo pesado (m/s), giro (rad/s) e a distância que ele gosta de manter dela. */
  walk: 1.2,
  turn: 2.4,
  keep: 2.4,
  /** Fôlego entre um ataque e outro (s, sorteado no intervalo), em cada fase. */
  rest: [
    [0.8, 1.6],
    [1.3, 2.3],
    [0.6, 1.2],
  ] as [number, number][],
  /**
   * Varrida: o cajado passa à meia altura num arco à frente (graus; + = esquerda dele). Rola-se por baixo ou recua-se.
   * `skim`: na fase 3 (exposto, com a água funda) ele ergue o cajado e varre rente à superfície, a
   * tantos m acima dela: à meia altura dele (0,95 do piso) o golpe passava ~1,2 m abaixo de quem
   * está sobre a água ou num toco e nunca pegava.
   */
  sweep: { windup: 0.8, strike: 0.35, recover: 0.85, arc: [-105, 105] as [number, number], inner: 0.5, reach: 3.3, height: 0.95, radius: 0.2, damage: 2, knock: 7, lift: 2.5, range: [0, 3] as [number, number], skim: 0.15 },
  /** Estocada: avança `lunge` e a ponta do cajado chega a `reach` dele. */
  thrust: { windup: 0.65, strike: 0.28, recover: 0.95, lunge: 1.4, reach: 3.7, height: 1.25, radius: 0.18, damage: 2, knock: 8, lift: 2, range: [2.2, 5.2] as [number, number] },
  /**
   * "Sino no chão": agacha, salta (até `leap` m) onde ela estava e bate o cajado e o sino no chão:
   * pega quem estiver a até `impact` m; daí sai uma onda em anel (`wave*`), baixa: rola-se através
   * dela (ou pula-se). Depois fica preso (`recover`): a janela de castigo (dano × `punish`).
   */
  slam: {
    windup: 0.75, air: 0.85, recover: 2.4, leap: 8, impact: 2.2, damage: 3, knock: 9, lift: 4,
    waveSpeed: 6.5, waveWidth: 0.7, waveHeight: 0.55, waveReach: 11, waveDamage: 2, waveKnock: 6, waveLift: 3,
    range: [4, 12] as [number, number],
  },
  /** De quantos em quantos ataques, no máximo, vem um salto (na fase 1). */
  slamEvery: 3,
  /**
   * A guarda da fase 1 (fase 8: no playtest a fase 1 caía com golpes seguidos): depois de `after`
   * golpes seguidos (sorteado entre os dois a cada guarda; "seguidos" = a menos de `chain` s um do
   * outro) ele para, atravessa o cajado e apara o que vier por `time` s; aparou, `riposte` s depois
   * solta o contra-ataque, uma varrida mais curta que a de sempre.
   * - `chain` 1 s: o combo emenda golpes a cada ~0,2 s e recomeça em ~0,45 s; quem bate uma vez por
   *   brecha (a cada 1,5 s ou mais) nunca vê a guarda.
   * - `time` 0,7 s: cobre o resto de um combo martelado (o 3º golpe vem ~0,4 s depois do 2º).
   * - o contra-ataque: preparo de 0,5 s (a varrida de sempre tem 0,8): dá para rolar mesmo no meio do
   *   golpe (rolar cancela o golpe dela a qualquer hora), com o aviso aceso desde a guarda; recuperação
   *   de 0,9 s: a brecha de quem rolou.
   * - `front` 75°: o cajado atravessado só apara o que vem pela frente (até tantos graus para cada
   *   lado de onde ele olha); pelas costas, o golpe pega. A kunai de longe, pela frente, é aparada,
   *   mas o contra-ataque só sai com ela no alcance dele (`counter.reach`); senão ele sai da guarda.
   */
  guard: {
    front: 75,
    after: [2, 3] as [number, number],
    chain: 1,
    time: 0.7,
    riposte: 0.15,
    counter: { windup: 0.5, strike: 0.3, recover: 0.9, arc: [-120, 100] as [number, number], inner: 0.5, reach: 3.1, height: 1, radius: 0.2, damage: 2, knock: 7, lift: 2 },
  },
  /** Dano a mais nas janelas: depois do salto, de joelhos e cambaleando (jato do Mogu). */
  punish: 2,
  /** Tocar o sino das costas: quanto dura, e em que instante o cajado bate. */
  ring: { time: 2.6, strikeAt: 1.45 },
  /**
   * Os níveis da água do salão, acima do piso: tornozelo, cintura e funda (os do mapa), e os degraus de
   * cada sino lateral. Os tempos (s) de cada subida e descida. `calm`: na derrota, da funda ao
   * tornozelo; não passa de `defeat.crack` (era 6: na rachadura a água ainda estava a 1,6 m, acima dele
   * de joelhos, e a luz saía de dentro d'água). Mesmo no pico (~1,8 m/s) a Nagi sobre a água com os
   * mizugumo acompanha a descida (desce menos de 3 cm por passo).
   */
  water: { ankle: 0.15, waist: 0.9, deep: 1.9, steps: [0.65, 0.4] as [number, number], rise: 4, step: 2.5, drain: 3, flood: 5, calm: 1.5 },
  /** Fase 2: de joelhos depois dos três sinos (a janela grande), e quantos funayūrei ele chama (e a que distância do meio). */
  kneel: 7,
  shades: 2,
  shadeRing: 6,
  /**
   * O funayūrei derrubado (desmaio, dardo de sono) ou afundado sai da conta na hora, mas só sai do
   * mapa depois disto (s): a queda (`enemyConfig.fallTime`, 0,5 s) e um pouco deitado, ou o afundar
   * (0,8 s). Menor que `sunkTime - 1,2` (2,8 s), quando o afundado volta ao posto, e bem menor que o
   * sono e o desmaio: ele some de vez antes de levantar.
   */
  shadeLinger: 2,
  /**
   * Fase 3: afunda, anda debaixo d'água até onde ela estava, emerge (pega a até `radius`) e fica
   * exposto. `warn`: nos últimos tantos segundos debaixo d'água ele para de segui-la e as bolhas
   * piscam (fase 8: era 0,7 fixo). Com 0,7, quem reage ao pisca (~0,3 s) e corre (8 m/s) chegava a
   * 3,2 m quando ele saía, dentro dos 3,35 do golpe: levava sempre. Com 0,9 a corrida chega a 4,8 m e
   * o rolamento termina a 3,45 m: dá para escapar reagindo ao aviso.
   */
  dive: { sink: 0.9, under: 2.3, emerge: 0.55, exposed: 3.4, radius: 3, damage: 3, knock: 9, lift: 6, speed: 4.5, depth: 2.6, warn: 0.9 },
  /** O jato do Mogu o faz cambalear (só de pé, na fase 3). */
  stagger: 2.4,
  /** Aparado pela Nagi (golpes corpo a corpo): cambaleia menos que com o jato (s). */
  parryStagger: 1.2,
  /** Levantar do chão para começar a luta e quebrar o selo. */
  intro: 3.2,
  rise: 1.2,
  seal: { time: 1.8, strikeAt: 1.0 },
  /**
   * Derrota: ajoelha, o sino racha, desfaz-se em luz; quanto dura tudo. `coda`: depois de ele sumir,
   * quanto (s) até avisar o fim do templo (`AbbotFeature.onDefeated`): a luz que o leva acaba de
   * subir (6 s desde a rachadura, 2 depois de sumir) e a música fecha. `sealWait`: o teto (s, jogando)
   * da espera pelo selo de tinta que ele deixa: a coda só conta depois que ela pega (o pergaminho
   * conta os selos), ou depois disto se ela não for pegar.
   */
  defeat: { kneel: 1.2, crack: 1.5, fade: 5.5, coda: 2.5, sealWait: 30 },
  /** A luta começa com ela a até isto do meio do salão (e dentro dele). */
  wake: 10,
};
