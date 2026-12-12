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
export const stealthConfig = {};

/** A cabeça dos inimigos: suspeita, alerta, busca, perseguição, turno de ataque (enemies/enemy-brain.ts). */
export const enemyAiConfig = {};

/** Os ataques dos inimigos: preparo, alcance, dano, empurrão (enemies/enemy-attacks.ts). */
export const enemyAttackConfig = {};

/** A kunai: velocidade, alcance, dano, ajuda de mira, ruído (combat/kunai.ts). */
export const kunaiConfig = {};

/** O jato do Mogu empurrando e o kawauso na água funda (enemies/jet-push.ts, enemy-combat.ts). */
export const jetPushConfig = {};

/** A reverência do kawauso ao Mogu (enemies/kawauso-bow.ts). */
export const bowConfig = {};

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
