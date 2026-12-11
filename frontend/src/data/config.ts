/** Valores de jogo ajustáveis (o lil-gui edita estes objetos em tempo real). */
export const PHYSICS_STEP = 1 / 60;

export const playerConfig = {
  walkSpeed: 4.5,
  runSpeed: 8,
  acceleration: 40, // m/s² no chão
  airControl: 0.35, // fração da aceleração no ar
  gravity: 28,
  jumpHeight: 1.4,
  coyoteTime: 0.1, // pode pular um pouco depois de sair da borda
  maxFallSpeed: 40,
  turnSpeed: 14, // rad/s que o modelo gira para a direção do movimento
  radius: 0.35,
  height: 1.8,
  stepHeight: 0.4,
  maxSlopeDeg: 45,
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
  // Água: até aqui a Nagi anda dentro d'água; mais fundo, volta para a margem (até saber nadar)
  wadeDepth: 1.1,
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
  followLerp: 18,
};
