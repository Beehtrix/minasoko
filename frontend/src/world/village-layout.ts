import type { TrainingPiece } from '../combat/training-yard';
import type { BuildingName } from './buildings';
import { NORTH_GATE, northRoadX } from './road-north';
import { CELLAR, TEMPLE_ISLET } from './tide-flats';

/**
 * Onde ficam as construções do recorte de mundo. Só dados e contas de planta: o relevo
 * (terrain-shape.ts) nivela o chão de cada terreno (por isso nenhum pode encostar na margem do lago), a floresta deixa de plantar neles e o
 * world-level.ts põe as peças.
 *
 * Eixos: x = leste, z = sul. `yaw` em radianos: 0 = fachada olhando para o sul (+z, o mar);
 * positivo gira a fachada para o leste.
 */
export interface SitePiece {
  model: BuildingName;
  /** Nome da peça dentro do .glb. */
  piece: string;
  /** Posição dentro do terreno (antes de girar) e giro próprio. */
  dx?: number;
  dz?: number;
  dyaw?: number;
  /**
   * Peça fora do chão nivelado (barco na areia, píer sobre o mar): em vez da altura do terreno, a
   * base assenta no relevo natural, medido neste ponto da peça (x, z no espaço dela).
   */
  ground?: [number, number];
  /**
   * Altura absoluta da base (m), no lugar da do terreno: peças medidas a partir do mar médio (a
   * estaca de maré, o porão afundado), cujas marcas valem para a maré de verdade.
   */
  y?: number;
  /**
   * Nome próprio da peça, para um mecanismo achá-la (`MapDefinition.mechanisms`, a peça do chefe):
   * "sino do átrio", "comporta". Único no mapa.
   */
  tag?: string;
}

export interface Site {
  name: string;
  x: number;
  z: number;
  yaw: number;
  /** Meio tamanho do chão nivelado (m), no espaço do terreno: x = largura, z = profundidade. */
  halfX: number;
  halfZ: number;
  /** Largura da faixa em que o chão nivelado volta ao relevo natural (m). */
  blend: number;
  /** Altura do chão nivelado (m). Sem isto, a média do relevo natural no terreno. */
  height?: number;
  /**
   * Terreno na beira do lago (moinho, quiosque): um aterro baixo que entra na margem. Precisa de
   * `height` acima do nível da água, para a bacia não vazar.
   */
  shore?: boolean;
  /**
   * Ponte: só as cabeceiras ficam no chão nivelado; um canal passa por baixo, no meio (o riacho
   * cava depois do nivelamento). O comprimento da ponte é o z do terreno.
   */
  spans?: boolean;
  /**
   * Terreno entre marés (o porão afundado e o portão do templo, nas ilhotas): só se chega pelos
   * bancos de areia da baixa, sem caminho de terra (o chão do porão fica debaixo d'água na alta, de
   * propósito).
   */
  tidal?: boolean;
  /**
   * Chão que a água cobre de propósito (as salas alagadas do templo: o pátio, o salão, o claustro
   * de baixo): o nível das águas controladas sobe e desce por cima dele.
   */
  flooded?: boolean;
  /** Nome no mapa do menu: sem isto, o próprio `name`; `false` = sem nome (já há um lugar com ele). */
  mapLabel?: string | false;
  pieces: SitePiece[];
  /** Bonecos de treino que levam golpe (combat/training-yard.ts): não são peças do .glb. */
  training?: TrainingPiece[];
}

const KEN = 1.82;
/** Centro do forte. A colina dele (terrain-shape.ts) fica no mesmo lugar. */
export const FORT = { x: 78, z: -72 };
const minka = (name: string, x: number, z: number, yaw: number, extras: SitePiece[] = []): Site => ({
  name,
  x,
  z,
  yaw,
  halfX: 8,
  halfZ: 7,
  blend: 11,
  pieces: [{ model: 'house-minka', piece: 'house-minka' }, ...extras],
});

/** Linha de muro: portão no meio, `walls` módulos de muro de cada lado e um pilar em cada ponta. */
const wallLine = (walls: number, dz = 0): SitePiece[] => [
  { model: 'gate-wall', piece: 'gate', dz },
  ...[-1, 1].flatMap((side): SitePiece[] => [
    ...Array.from({ length: walls }, (_, i): SitePiece => ({ model: 'gate-wall', piece: 'wall', dx: side * (2.5 + 2 * i) * KEN, dz })),
    // o pilar de canto engole 0,4 m da ponta do muro (meio pilar = 0,43 m)
    { model: 'gate-wall', piece: 'wall-corner', dx: side * ((1.5 + 2 * walls) * KEN + 0.03), dz },
  ]),
];

/** Cerca de bambu na frente de uma casa: módulos de 2 vãos, com a porteira na posição `gate`. */
const fenceLine = (modules: number, gate: number, dz: number): SitePiece[] => {
  const x0 = -(modules - 1) * KEN; // centro do primeiro módulo
  return [
    ...Array.from({ length: modules }, (_, i): SitePiece => ({ model: 'fence', piece: i === gate ? 'fence-gate' : 'fence', dx: x0 + i * 2 * KEN, dz })),
    { model: 'fence', piece: 'fence-post', dx: -modules * KEN, dz },
    { model: 'fence', piece: 'fence-post', dx: modules * KEN, dz },
  ];
};

/** Um par de lanternas de pedra, uma de cada lado do caminho. */
const lanternPair = (dx: number, dz: number): SitePiece[] => [-1, 1].map((side) => ({ model: 'stone-lantern', piece: 'stone-lantern', dx: side * dx, dz }));

/**
 * Lanterna de papel (chōchin) pendurada no braço de um poste (tools/blender/build-paper-lantern.py):
 * o braço aponta para o +x da peça, girado por `dyaw`. Acesa, ilumina a ronda (os guardas veem quem
 * passa na luz); a kunai ou o golpe corta o cordão e ela cai e apaga (world/lanterns.ts).
 */
export const paperLantern = (dx: number, dz: number, dyaw = 0): SitePiece => ({ model: 'paper-lantern', piece: 'paper-lantern', dx, dz, dyaw });
/** Um par de lanternas de papel, uma de cada lado do caminho, com o braço virado para ele. */
export const paperLanternPair = (dx: number, dz: number): SitePiece[] => [paperLantern(-dx, dz), paperLantern(dx, dz, Math.PI)];
/**
 * As lanternas de papel de um portão de torii (o do norte daqui e os de gates.ts): uma de cada lado
 * do caminho, por dentro, junto das sentinelas, mas longe o bastante para não tomar o posto delas
 * (enemy-plan.ts põe uma a 2,9 m do meio e 5,6 m à frente).
 */
export const gateLanterns = (): SitePiece[] => paperLanternPair(5, 4.2);
/** O mesmo terreno, com peças a mais (as lanternas de um portão feito em gates.ts, por exemplo). */
export const withPieces = (site: Site, extra: SitePiece[]): Site => ({ ...site, pieces: [...site.pieces, ...extra] });

/** Passo da muralha do forte: um módulo (2 ken). */
const WALL = 2 * KEN;

/**
 * Muralha do forte: um quadrado de `k` passos de meio lado, com o portão no meio da frente e uma
 * peça de canto em cada quina. O lado de fora de cada módulo é o +z dele, girado para fora.
 */
const fortWalls = (k: number): SitePiece[] => {
  const r = k * WALL;
  const side = (dyaw: number, at: (t: number) => [number, number], gate: boolean): SitePiece[] =>
    Array.from({ length: 2 * k - 1 }, (_, i): SitePiece => {
      const [dx, dz] = at((i - (k - 1)) * WALL);
      return { model: 'castle-wall', piece: gate && i === k - 1 ? 'castle-gate' : 'castle-wall', dx, dz, dyaw };
    });
  return [
    ...side(0, (t) => [t, r], true),
    ...side(Math.PI / 2, (t) => [r, t], false),
    ...side(Math.PI, (t) => [t, -r], false),
    ...side(-Math.PI / 2, (t) => [-r, t], false),
    { model: 'castle-wall', piece: 'castle-wall-corner', dx: r, dz: r },
    { model: 'castle-wall', piece: 'castle-wall-corner', dx: r, dz: -r, dyaw: Math.PI / 2 },
    { model: 'castle-wall', piece: 'castle-wall-corner', dx: -r, dz: -r, dyaw: Math.PI },
    { model: 'castle-wall', piece: 'castle-wall-corner', dx: -r, dz: r, dyaw: -Math.PI / 2 },
  ];
};

/** Tralha solta (carroça, barris, fardos...): assenta no chão onde estiver, dentro ou fora do nivelado. */
const prop = (piece: string, dx: number, dz: number, dyaw = 0): SitePiece => ({ model: 'village-props', piece, dx, dz, dyaw, ground: [0, 0] });
/** Oratório, jizō ou komainu, do mesmo jeito. */
const sacred = (piece: string, dx: number, dz: number, dyaw = 0): SitePiece => ({ model: 'roadside-shrine', piece, dx, dz, dyaw, ground: [0, 0] });

/** Onde a Nagi nasce com `?notitle`: na praça da vila, ao lado do poço. */
export const VILLAGE_CENTER = { x: 11, z: 22 };

/**
 * Acampamento da Nagi na margem oeste do lago, com o pagode do outro lado da água. É onde a tela
 * de início acontece e onde o jogo começa. Não é um terreno: o chão fica como o relevo o deixou
 * (nada pode nivelar a margem do lago); só a floresta abre uma clareira aqui.
 *   fire: a fogueira · seat: onde a Nagi senta · seatYaw: para onde ela olha sentada (rad)
 */
export const CAMP = {
  fire: { x: -68.6, z: -19.6 },
  seat: { x: -69.25, z: -18.45 },
  seatYaw: -2.9,
  /** Raio sem árvores, para o lago e o morro do santuário aparecerem. */
  clearing: 11,
};

/**
 * As duas pontes do riacho do oeste (village-stream.ts): a arqueada onde ele cruza a volta do lago,
 * logo abaixo do açude, e a pinguela na trilha da praia do oeste. `along`: a direção do caminho
 * (o comprimento da ponte); o riacho passa de lado, na perpendicular.
 */
export const BRIDGES = {
  arched: { x: -65, z: -0.5, along: Math.atan2(-10, -9) },
  flat: { x: -86.5, z: 42, along: -Math.PI / 2 },
};

/**
 * A cabana de pescador com tudo: varal de rede, barco em terra e píer. `reach` é a distância da
 * cabana ao meio do píer, que precisa passar da faixa de areia e chegar na água.
 */
const fishingHut = (name: string, x: number, z: number, yaw: number, reach: number, extras: SitePiece[] = []): Site => ({
  name,
  x,
  z,
  yaw,
  halfX: 5.5,
  halfZ: 3.5,
  blend: 4,
  pieces: [
    { model: 'fishing-hut', piece: 'fishing-hut', dx: -1.5 },
    { model: 'fishing-hut', piece: 'net-rack', dx: 3.8, dz: 1, dyaw: 0.3 },
    { model: 'fishing-hut', piece: 'boat', dx: 6.5, dz: 7, dyaw: 0.5, ground: [0, 0] },
    { model: 'fishing-hut', piece: 'pier', dx: -2, dz: reach, ground: [0, -5] },
    ...extras,
  ],
});

/** Oratório de beira de caminho: o hokora e uma lanterna de pedra ao lado. */
const wayside = (name: string, x: number, z: number, yaw: number): Site => ({
  name,
  mapLabel: false,
  x,
  z,
  yaw,
  halfX: 2.2,
  halfZ: 1.6,
  blend: 3,
  pieces: [sacred('hokora', -0.6, 0), { model: 'stone-lantern', piece: 'stone-lantern', dx: 1.5 }],
});

/** Giro de um terreno atravessado pela estrada do norte em `z`: a passagem acompanha a estrada. */
const alongNorthRoad = (z: number): number => Math.atan2(northRoadX(z + 8) - northRoadX(z - 8), 16);

/**
 * Os povoados de fora do vale (o meio de cada um): os caminhos (village-paths.ts) e os nomes do
 * mapa (maps/minasoko.ts) partem daqui.
 */
export const OUTSKIRTS = {
  /** Aldeia da Nascente, na margem leste da lagoa das terras altas. */
  spring: { x: -62, z: -296 },
  /** Pouso da Subida, na estrada do norte, a meio caminho do portão. */
  rest: { x: 4, z: -258 },
  /** Guarda do Portão, antes do portão de Iwane. */
  guard: { x: northRoadX(-396), z: -396 },
  /** Santuário da Mata, num espigão a leste da estrada. */
  grove: { x: 88, z: -300 },
  /** Carvoaria, na mata a oeste da estrada. */
  charcoal: { x: -56, z: -240 },
  /** Sítio do Poente, nas colinas do oeste. */
  farm: { x: -236, z: -44 },
  /** Mirante, no alto da lombada que olha o mar. */
  lookout: { x: -138, z: 44 },
  /** Enseada do Poente, na costa sudoeste. */
  cove: { x: -234, z: 74 },
  /** Beira do Alagado, na margem seca do sudeste. */
  marsh: { x: 186, z: 24 },
};

/** Giro dos terrenos do morro sagrado: todos olham para o lago, no mesmo eixo. */
const SACRED = -1.05;
/** Altura do pátio no alto do morro: santuário, sino e pagode ficam quase no mesmo plano. */
const TERRACE = 12.2;
/**
 * Uma estaca de maré: a base é o mar médio (y = 0), para os riscos dela valerem para a maré de
 * verdade. Fica cravada no lodo, como peça de um terreno vizinho (dx, dz no espaço dele).
 */
const tidePost = (dx: number, dz: number, dyaw = 0): SitePiece => ({ model: 'tide-post', piece: 'tide-post', dx, dz, dyaw, y: 0 });

const EAST = Math.PI / 2;
const WEST = -Math.PI / 2;
const NORTH = Math.PI;

/**
 * Minasoko por bairros, ligados pelos caminhos de village-paths.ts:
 *   vila (praça do poço) · pescadores (praia oeste) · ponta oeste (casa do chefe) · oficinas (fora
 *   do portão) · morro sagrado (leste) · margem do lago · pouso do norte · forte (colina nordeste)
 */
export const SITES: Site[] = [
  // ---- Vila: casas em volta da praça do poço, a sudeste do lago ----
  {
    name: 'poço',
    x: 16,
    z: 24,
    yaw: 0,
    halfX: 2.5,
    halfZ: 2.5,
    blend: 4,
    pieces: [{ model: 'well', piece: 'well' }, prop('notice-board', -7.5, -3.5, 0.5), prop('cart', 6.5, 3.5, -0.9), prop('barrels', 7.5, -4.5, 0.4)],
  },
  minka('casa do norte', 25, 6, 0, [...fenceLine(3, 1, 6.2), prop('rice-rack', -11.5, 3, 1.3)]),
  minka('casa do oeste', -3, 31, EAST, [...fenceLine(3, 1, 6.2), prop('haystack', -3, -10.5)]),
  { ...minka('casa do sul', 17, 34.5, NORTH, [prop('rice-bales', 10, 1.5, 0.3)]), blend: 7 },
  { name: 'armazém', x: 36, z: 32.5, yaw: NORTH, halfX: 6.5, halfZ: 6, blend: 9, pieces: [{ model: 'storehouse-kura', piece: 'storehouse-kura' }, prop('rice-bales', -8, 3.5, 0.2)] },
  // Entrada da vila, na estrada que sai para as oficinas e o santuário: a passagem corre leste–oeste
  // As lanternas de papel penduradas iluminam a passagem por fora
  { name: 'portão', mapLabel: 'portão da vila', x: 54, z: 28, yaw: EAST, halfX: 8.5, halfZ: 3.5, blend: 9, pieces: [...wallLine(1), ...paperLanternPair(3.3, 1.7)] },
  { name: 'torre de vigia', x: -16, z: 36.5, yaw: 0, halfX: 4.5, halfZ: 4.5, blend: 7, pieces: [{ model: 'watchtower', piece: 'watchtower' }] },
  // No caminho do oeste, entre a vila e os pescadores
  minka('casa da estrada', -30, 31, NORTH, [...fenceLine(3, 2, 6.2), prop('rice-rack', 12, 2, 1.45), prop('haystack', -11, 3)]),
  // Moinho da vila: num aterro na margem sul do lago, com a roda na água
  {
    name: 'moinho',
    x: -20.85,
    z: 6.8,
    yaw: 2.09,
    halfX: 2.2,
    halfZ: 4.5,
    blend: 3,
    height: 6.95,
    shore: true,
    pieces: [{ model: 'watermill', piece: 'watermill', ground: [0, 0] }],
  },
  { name: 'celeiro', x: -44, z: 16, yaw: 0, halfX: 4, halfZ: 4, blend: 5, pieces: [{ model: 'granary', piece: 'granary' }] },

  // ---- Pescadores: na praia oeste. O barco fica na areia e o píer avança sobre o mar ----
  {
    name: 'pescadores',
    mapLabel: false, // o bairro já leva o nome
    // Um pouco a sudeste da casa do chefe: entre os dois passa a trilha da praia do oeste
    x: -46.5,
    z: 41.5,
    yaw: 0,
    halfX: 5.5,
    halfZ: 3.5,
    blend: 4,
    pieces: [
      { model: 'fishing-hut', piece: 'fishing-hut', dx: -1.5 },
      { model: 'fishing-hut', piece: 'net-rack', dx: 3.8, dz: 1, dyaw: 0.3 },
      { model: 'fishing-hut', piece: 'boat', dx: 6.5, dz: 7, dyaw: 0.5, ground: [0, 0] },
      // a ponta de terra do píer encosta na beira do chão nivelado
      { model: 'fishing-hut', piece: 'pier', dx: -2, dz: 8.2, ground: [0, -5] },
      prop('barrels', -6.5, -1, 1.2),
    ],
  },

  // ---- Riacho do oeste: as pontes ficam no nível das margens; o canal passa por baixo ----
  {
    name: 'ponte arqueada',
    x: BRIDGES.arched.x,
    z: BRIDGES.arched.z,
    yaw: BRIDGES.arched.along,
    halfX: 1.6,
    halfZ: 4.6,
    blend: 5,
    spans: true,
    // Um par de lanternas na cabeceira do lado do acampamento: as primeiras que se vê ao sair dele
    pieces: [{ model: 'bridge', piece: 'bridge-arched' }, ...lanternPair(1.75, 4.9)],
  },
  {
    name: 'pinguela',
    x: BRIDGES.flat.x,
    z: BRIDGES.flat.z,
    yaw: BRIDGES.flat.along,
    halfX: 1,
    halfZ: 3.6,
    blend: 4,
    spans: true,
    pieces: [{ model: 'bridge', piece: 'bridge-flat' }],
  },

  // ---- Ponta oeste: a casa do chefe, com muro e portão próprios, de frente para a vila ----
  {
    name: 'casa do chefe',
    x: -66,
    z: 24,
    yaw: EAST,
    halfX: 11,
    halfZ: 11.5,
    blend: 10,
    pieces: [{ model: 'house-chief', piece: 'house-chief', dz: -3.5 }, ...wallLine(2, 8.5)],
  },

  // ---- Oficinas: fora do portão da vila ----
  { name: 'oficina', x: 68, z: 19, yaw: -0.5, halfX: 6.5, halfZ: 5.5, blend: 8, pieces: [{ model: 'workshop', piece: 'workshop' }, prop('cart', 8.5, 5.5, 2.2)] },
  { name: 'forno', x: 84, z: 27, yaw: WEST, halfX: 4.3, halfZ: 5.8, blend: 7, pieces: [{ model: 'kiln', piece: 'kiln' }] },

  // ---- Morro sagrado, a leste: tudo no mesmo eixo, olhando para o lago ----
  // Da vila sobe-se pelo torii; do lago, pelo portão do templo
  {
    name: 'torii do caminho',
    // No pé do morro, colado na rua da vila: daqui a rampa sobe direto até o pátio do santuário
    x: 44.5,
    z: 19.5,
    yaw: -0.2,
    halfX: 4.5,
    halfZ: 3,
    blend: 6,
    pieces: [{ model: 'torii', piece: 'torii' }, ...lanternPair(3.5, 0.6)],
  },
  { name: 'portão do templo', x: 30.4, z: -11.7, yaw: SACRED, halfX: 5, halfZ: 4, blend: 11, height: 10.7, pieces: [{ model: 'temple-gate', piece: 'temple-gate' }, sacred('jizo-row', 6.5, 9, 0.5)] },
  {
    name: 'santuário',
    x: 58,
    z: -12,
    yaw: SACRED,
    halfX: 11,
    halfZ: 11,
    blend: 15,
    height: TERRACE,
    pieces: [
      { model: 'shrine-hall', piece: 'shrine-hall' },
      { model: 'torii', piece: 'torii', dz: 9.7 },
      ...lanternPair(2.7, 7.3),
      sacred('komainu', -5.2, 8.6, 0.25),
      sacred('komainu', 5.2, 8.6, -0.25),
    ],
  },
  // A ronda dos Kawauso do morro passa em volta do sino: uma lanterna de papel na quina da frente
  {
    name: 'torre do sino',
    x: 69,
    z: -29,
    yaw: SACRED,
    halfX: 4.5,
    halfZ: 4.5,
    blend: 12,
    height: TERRACE + 0.2,
    pieces: [{ model: 'bell-tower', piece: 'bell-tower' }, paperLantern(3.9, 3.4, Math.PI / 2)],
  },
  { name: 'pagode', x: 46, z: -32, yaw: SACRED, halfX: 7.5, halfZ: 7.5, blend: 14, height: TERRACE + 0.8, pieces: [{ model: 'pagoda', piece: 'pagoda' }] },

  // ---- Margem leste do lago, na estrada para o norte ----
  { name: 'casa de chá', x: 8.5, z: -41, yaw: EAST, halfX: 5.5, halfZ: 5.5, blend: 7, pieces: [{ model: 'teahouse', piece: 'teahouse' }, sacred('hokora', -7.5, 8.5, -0.4)] },
  // Quiosque num aterro da margem, aberto para a água
  { name: 'quiosque', x: -19.4, z: -30.6, yaw: (3 * Math.PI) / 4, halfX: 4, halfZ: 4, blend: 3, height: 7.05, shore: true, pieces: [{ model: 'pavilion', piece: 'pavilion' }] },

  // ---- O portão do norte: a passagem para Iwane, no fim da estrada, ao pé do paredão da borda.
  // A frente olha para o sul, de onde a estrada chega. ----
  {
    name: 'portão do norte',
    x: NORTH_GATE.x,
    z: NORTH_GATE.z,
    yaw: 0,
    halfX: 5.5,
    halfZ: 6.5,
    blend: 9,
    pieces: [{ model: 'torii', piece: 'torii' }, ...lanternPair(3.6, 2.6), ...gateLanterns()],
  },
  // Lado norte da rua (fachadas para o sul)
  {
    name: 'salão de treino',
    x: -12,
    z: -77.5,
    yaw: 0,
    halfX: 9.5,
    halfZ: 9,
    blend: 9,
    pieces: [
      { model: 'dojo', piece: 'dojo', dz: -3 },
      { model: 'dojo', piece: 'weapon-rack', dx: 5.5, dz: 5.5, dyaw: 0.3 },
    ],
    // O pátio: dois bonecos de palha e o giratório, onde antes ficavam os postes de treino
    training: [
      { kind: 'dummy', dx: -6, dz: 5.6, dyaw: 0.15 },
      { kind: 'dummy', dx: -3.4, dz: 6.3, dyaw: -0.1 },
      { kind: 'spinner', dx: 1.2, dz: 5.8 },
    ],
  },
  { name: 'hospedaria', x: 24, z: -74.5, yaw: 0, halfX: 7.5, halfZ: 6, blend: 8, pieces: [{ model: 'inn', piece: 'inn' }, prop('cart', -9.5, 5, 0.6), prop('notice-board', -10.5, 9.5, 0.2)] },
  { name: 'loja do comerciante', x: 38.5, z: -74, yaw: 0, halfX: 5.5, halfZ: 6, blend: 7, pieces: [{ model: 'merchant-house', piece: 'merchant-house' }, prop('barrels', 6.8, 4.5, -0.3)] },
  // Lado sul (fachadas para o norte)
  { name: 'casa geminada', x: -13, z: -52.5, yaw: NORTH, halfX: 8.5, halfZ: 4.5, blend: 7, pieces: [{ model: 'row-house', piece: 'row-house' }] },
  { name: 'estábulo', x: 23, z: -52, yaw: NORTH, halfX: 6.5, halfZ: 6, blend: 8, pieces: [{ model: 'stable', piece: 'stable' }, prop('haystack', 9, 2.5), prop('rice-bales', -8, -4, 0.4)] },
  { name: 'casa de banho', x: 38.5, z: -52, yaw: NORTH, halfX: 6.5, halfZ: 6.5, blend: 8, pieces: [{ model: 'bathhouse', piece: 'bathhouse' }] },

  // ---- Forte, na colina do nordeste: muralha quadrada, portão ao sul, duas torres guardando a
  // entrada por dentro e a torre principal ao fundo ----
  {
    name: 'forte',
    mapLabel: false, // o lugar já leva o nome
    x: FORT.x,
    z: FORT.z,
    yaw: 0,
    halfX: 17,
    halfZ: 17,
    blend: 16,
    height: 14.5,
    pieces: [
      ...fortWalls(4),
      { model: 'castle-keep', piece: 'castle-keep', dz: -5 },
      // As torres ficam por dentro, uma de cada lado da entrada; a escada de cada uma desce para o pátio
      { model: 'castle-turret', piece: 'castle-turret', dx: 8.7, dz: 8.7 },
      { model: 'castle-turret', piece: 'castle-turret', dx: -8.7, dz: 8.7, dyaw: WEST },
      ...lanternPair(3, 8.5),
      { model: 'dojo', piece: 'weapon-rack', dx: -10.5, dz: -2, dyaw: EAST },
      ...[-9, -7.5].map((dz): SitePiece => ({ model: 'dojo', piece: 'training-post', dx: -8.5, dz })),
      { model: 'village-props', piece: 'barrels', dx: 10.5, dz: -1.5, dyaw: 0.6 },
      { model: 'village-props', piece: 'rice-bales', dx: 10.8, dz: -5, dyaw: 0.2 },
    ],
  },

  // ======== Fora do vale: os povoados da terra em volta (as mesmas construções do vale) ========

  // ---- Aldeia da Nascente: na margem leste da lagoa, ao longo da trilha da nascente ----
  minka('casa da lagoa', -56, -307, 0, [...fenceLine(3, 1, 6.2), prop('haystack', 10.5, -2)]),
  minka('casa do cedro', -58, -283.5, NORTH, [prop('rice-rack', -11.5, 3, 1.3)]),
  minka('casa do alto', -80, -322, 0, [prop('barrels', 9.5, 3, 0.7)]),
  { name: 'poço da nascente', mapLabel: false, x: -67.5, z: -300.5, yaw: 0, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'well', piece: 'well' }, sacred('hokora', 5.5, -5.5, -0.5)] },
  { name: 'celeiro da nascente', mapLabel: false, x: -42, z: -288, yaw: NORTH, halfX: 4, halfZ: 4, blend: 5, pieces: [{ model: 'granary', piece: 'granary' }] },
  // No patamar da margem, aberto para a água
  // Santuário da água: de frente para a aldeia, com a lagoa logo atrás da capela
  {
    name: 'santuário da água',
    x: -78,
    z: -302,
    yaw: EAST,
    halfX: 2.6,
    halfZ: 3.6,
    blend: 3,
    pieces: [{ model: 'water-shrine', piece: 'water-shrine' }, { model: 'water-shrine', piece: 'offering-box', dz: -0.75 }],
  },
  { name: 'quiosque da nascente', x: -73, z: -283, yaw: WEST, halfX: 4, halfZ: 4, blend: 4, pieces: [{ model: 'pavilion', piece: 'pavilion' }] },

  // ---- Pouso da Subida: parada na estrada do norte, a meio caminho do portão ----
  { name: 'casa de chá da subida', x: 9.5, z: -248, yaw: WEST, halfX: 5.5, halfZ: 5.5, blend: 7, pieces: [{ model: 'teahouse', piece: 'teahouse' }, sacred('jizo-row', 8.5, 7.5, 0.3), prop('notice-board', -8, 7.5, -0.4)] },
  { name: 'casa da subida', x: -7.5, z: -258, yaw: EAST, halfX: 8.5, halfZ: 4.5, blend: 7, pieces: [{ model: 'row-house', piece: 'row-house' }] },
  { name: 'estábulo da subida', x: 19, z: -270, yaw: WEST, halfX: 6.5, halfZ: 6, blend: 8, pieces: [{ model: 'stable', piece: 'stable' }, prop('haystack', -9, 2.5), prop('cart', 9.5, 5, 0.6)] },

  // ---- Estrada do norte: um torii a meio da subida ----
  { name: 'torii da subida', mapLabel: false, x: northRoadX(-330), z: -330, yaw: alongNorthRoad(-330), halfX: 4.5, halfZ: 3, blend: 6, pieces: [{ model: 'torii', piece: 'torii' }, ...lanternPair(3.5, 0.6)] },

  // ---- Guarda do Portão: o muro atravessa a estrada antes do portão de Iwane ----
  // Lanternas de papel dos dois lados da passagem, na frente que olha para quem sobe a estrada
  { name: 'portão da guarda', x: OUTSKIRTS.guard.x, z: OUTSKIRTS.guard.z, yaw: alongNorthRoad(-396), halfX: 8.5, halfZ: 3.5, blend: 9, pieces: [...wallLine(1), ...paperLanternPair(3.3, 1.7)] },
  // A ronda dos Kawauso contorna a torre: a lanterna ao pé da escada ilumina quem chega perto
  { name: 'torre da guarda', x: 41.5, z: -383, yaw: 0, halfX: 4.5, halfZ: 4.5, blend: 7, pieces: [{ model: 'watchtower', piece: 'watchtower' }, paperLantern(-3, 2.4)] },
  {
    name: 'armazém da guarda',
    x: 22,
    z: -375,
    yaw: EAST,
    halfX: 10.5,
    halfZ: 6,
    blend: 9,
    pieces: [
      { model: 'storehouse-kura', piece: 'storehouse-kura', dx: -4 },
      { model: 'dojo', piece: 'weapon-rack', dx: 7.5, dz: 3, dyaw: 0.3 },
      ...[6.5, 8.3].map((dx): SitePiece => ({ model: 'dojo', piece: 'training-post', dx, dz: -3 })),
    ],
  },

  // O quartel fica depois do muro, de frente para a estrada, com o tambor de alarme no pátio
  {
    name: 'quartel da guarda',
    x: 13,
    z: -410,
    yaw: EAST,
    halfX: 7.2,
    halfZ: 6,
    blend: 8,
    pieces: [{ model: 'guardhouse', piece: 'guardhouse', dz: -1 }, { model: 'guardhouse', piece: 'alarm-drum', dx: 5.6, dz: 5.1, dyaw: -0.5 }, paperLantern(-6.2, 5)],
  },

  // ---- Santuário da Mata: num espigão a leste da estrada, olhando para ela ----
  { name: 'torii da mata', mapLabel: false, x: 56, z: -298, yaw: WEST, halfX: 4.5, halfZ: 3, blend: 6, pieces: [{ model: 'torii', piece: 'torii' }, ...lanternPair(3.5, 0.6)] },
  {
    name: 'santuário da mata',
    x: OUTSKIRTS.grove.x,
    z: OUTSKIRTS.grove.z,
    yaw: WEST,
    halfX: 11,
    halfZ: 11,
    blend: 15,
    // Um pouco abaixo do relevo: a subida da trilha fica suave e o fundo encosta no morro
    height: 21.2,
    pieces: [{ model: 'shrine-hall', piece: 'shrine-hall' }, ...lanternPair(2.7, 7.3), sacred('komainu', -5.2, 8.6, 0.25), sacred('komainu', 5.2, 8.6, -0.25)],
  },
  { name: 'sino da mata', x: 100, z: -278, yaw: WEST, halfX: 4.5, halfZ: 4.5, blend: 10, pieces: [{ model: 'bell-tower', piece: 'bell-tower' }] },

  // ---- Carvoaria: forno e oficina na mata a oeste da estrada ----
  { name: 'forno da mata', x: -62, z: -232, yaw: EAST, halfX: 4.3, halfZ: 5.8, blend: 7, pieces: [{ model: 'kiln', piece: 'kiln' }, { model: 'charcoal-kiln', piece: 'woodpile', dx: -6.3, dz: 0.5, dyaw: Math.PI / 2, ground: [0, 0] }] },
  // O forno de carvão de terra, que dá nome ao lugar, com a lenha de um lado e os fardos prontos do outro
  {
    name: 'forno de carvão',
    x: -34,
    z: -228,
    yaw: 0,
    halfX: 6.4,
    halfZ: 4.2,
    blend: 7,
    pieces: [
      { model: 'charcoal-kiln', piece: 'charcoal-kiln' },
      { model: 'charcoal-kiln', piece: 'woodpile', dx: 5.3, dz: 1.6, dyaw: Math.PI / 2 },
      { model: 'charcoal-kiln', piece: 'charcoal-bales', dx: -5.2, dz: 2.6, dyaw: 0.4 },
    ],
  },
  { name: 'oficina da mata', x: -50, z: -248, yaw: 0.15, halfX: 6.5, halfZ: 5.5, blend: 8, pieces: [{ model: 'workshop', piece: 'workshop' }, prop('cart', 8.5, 5.5, 2.2), prop('barrels', -8, 4, 0.5), { model: 'charcoal-kiln', piece: 'charcoal-bales', dx: 8.3, dz: -2, dyaw: 1.3, ground: [0, 0] }] },

  // ---- Sítio do Poente: casas de lavoura dos dois lados da rua, nas colinas do oeste ----
  minka('casa do campo', -214, -55, 0, [...fenceLine(3, 1, 6.2), prop('rice-rack', -11.5, 3, 1.3)]),
  minka('casa da colina', -236, -55, 0, [prop('rice-bales', 10, 1.5, 0.3), { model: 'fire-tower', piece: 'scarecrow', dx: -1, dz: -10.5, dyaw: 0.3, ground: [0, 0] }]),
  minka('casa do bambuzal', -212, -31, NORTH, [...fenceLine(3, 2, 6.2), prop('rice-rack', 12, 2, 1.45), prop('haystack', -11, 3)]),
  minka('casa do poente', -256, -33, NORTH, [prop('haystack', 10.5, -3), { model: 'fire-tower', piece: 'scarecrow', dx: 2, dz: -11, dyaw: -0.4, ground: [0, 0] }]),
  { name: 'poço do sítio', mapLabel: false, x: -234, z: -37.5, yaw: 0, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'well', piece: 'well' }, prop('cart', 6, 2.5, -0.9)] },
  // A torre de incêndio, no meio do sítio: vê-se de toda a colina
  { name: 'torre de incêndio', x: -242, z: -36, yaw: NORTH, halfX: 2.5, halfZ: 2.5, blend: 4, pieces: [{ model: 'fire-tower', piece: 'fire-tower' }] },
  { name: 'celeiro do sítio', mapLabel: false, x: -254, z: -54.5, yaw: 0, halfX: 4, halfZ: 4, blend: 5, pieces: [{ model: 'granary', piece: 'granary' }] },
  { name: 'armazém do sítio', x: -267, z: -48.5, yaw: EAST, halfX: 6.5, halfZ: 6, blend: 8, pieces: [{ model: 'storehouse-kura', piece: 'storehouse-kura' }, prop('rice-bales', -8, 3.5, 0.2)] },
  { name: 'estábulo do sítio', x: -190, z: -51, yaw: 0, halfX: 6.5, halfZ: 6, blend: 8, pieces: [{ model: 'stable', piece: 'stable' }, prop('haystack', 9, 2.5)] },
  // No alto da lombada do sul, de frente para o mar
  { name: 'mirante', x: OUTSKIRTS.lookout.x, z: OUTSKIRTS.lookout.z, yaw: 0, halfX: 4, halfZ: 4, blend: 6, pieces: [{ model: 'pavilion', piece: 'pavilion' }] },

  // ---- Enseada do Poente: pescadores no pé do barranco da costa sudoeste ----
  fishingHut('cabana da enseada', -222, 76, 0, 12.5, [prop('barrels', -6.5, -1, 1.2)]),
  fishingHut('cabana da ponta', -244, 77, 0, 12.5, [{ model: 'boathouse', piece: 'fish-rack', dx: -8.6, dz: 0.5, dyaw: 1.2, ground: [0, 0] }]),
  // A casa de barcos, com a boca da garagem virada para o mar
  {
    name: 'casa de barcos',
    x: -206,
    z: 75.5,
    yaw: 0,
    halfX: 6.3,
    halfZ: 5.2,
    blend: 5,
    height: 2.6,
    pieces: [{ model: 'boathouse', piece: 'boathouse', dx: 1 }, { model: 'boathouse', piece: 'fish-rack', dx: -4.9, dz: 1, dyaw: Math.PI / 2 }, tidePost(6.5, 8)],
  },
  { name: 'torre da enseada', x: -262, z: 60, yaw: 0, halfX: 4.5, halfZ: 4.5, blend: 7, pieces: [{ model: 'watchtower', piece: 'watchtower' }] },

  // ---- Beira do Alagado: a margem seca, de frente para a água (a Vila das Palafitas vem depois) ----
  // A estaca na ponta do píer, do lado de fora (a da maré mais lida do Alagado)
  fishingHut('cabana do alagado', 188, 29, EAST, 13.5, [tidePost(-2.5, 15.5, Math.PI)]),
  fishingHut('cabana do junco', 190, 16, EAST, 12.5, [prop('barrels', -6.5, -1, 0.4)]),
  { name: 'torre do alagado', x: 168, z: 27, yaw: 0, halfX: 4.5, halfZ: 4.5, blend: 7, pieces: [{ model: 'watchtower', piece: 'watchtower' }, sacred('hokora', 6.5, 6, -0.6)] },
  // ---- A maré (fase 4): o sino que chama a virada, no alto da beira, de frente para o banco de
  // areia que leva à ilhota do porão; a Nagi puxa a corda olhando o Alagado ----
  { name: 'sino da maré', x: 195.5, z: -20.5, yaw: WEST, halfX: 2, halfZ: 2.4, blend: 4, pieces: [{ model: 'tide-bell', piece: 'tide-bell' }] },
  // A ilhota do fim do banco: o porão de pedra meio afundado, de porta para o banco, com o baú da
  // chave do templo. O chão em volta da planta é cavado depois (tide-flats.ts, cellarPit); as peças
  // são medidas do mar médio (y: 0), como a estaca ao lado do patamar
  {
    name: 'porão afundado',
    x: CELLAR.x,
    z: CELLAR.z,
    yaw: WEST,
    halfX: 3,
    halfZ: 5.5,
    blend: 3,
    height: 0.45,
    tidal: true,
    pieces: [
      { model: 'sunken-cellar', piece: 'sunken-cellar', y: 0 },
      { model: 'sunken-cellar', piece: 'sunken-cellar-chest', dz: -2.06, y: -0.6 },
      tidePost(-2, 6),
    ],
  },
  // A ilhota do templo, a leste da do porão, no fim do 2º banco de areia (tide-flats.ts): o portão
  // afundado (gate `templo`, maps/minasoko.ts), de frente para o banco e de costas para o barranco.
  // Trancado; com a chave do porão, abre e leva ao Templo dos Sinos Afundados. Feito à mão como o
  // portão do norte (gateSite daria um ciclo de imports), e com faixa curta: não aterra o fosso
  {
    name: 'portão do templo afundado',
    x: TEMPLE_ISLET.x,
    z: TEMPLE_ISLET.z,
    yaw: WEST,
    halfX: 4.5,
    halfZ: 5,
    blend: 2.5,
    height: TEMPLE_ISLET.top,
    tidal: true,
    pieces: [{ model: 'temple-door', piece: 'temple-door' }],
  },

  // ---- Oratórios de beira de caminho, um em cada passagem das colinas ----
  wayside('oratório do norte', northRoadX(-140) + 4.6, -140, WEST),
  wayside('oratório do leste', 120, 29.4, 0),
  wayside('oratório do poente', -120, -26.4, NORTH),
];

/** Ponto do mundo (x, z) no espaço do terreno: x para a direita de quem olha a fachada, z para a frente. */
export function toSite(site: Site, x: number, z: number): { x: number; z: number } {
  const c = Math.cos(site.yaw);
  const s = Math.sin(site.yaw);
  const dx = x - site.x;
  const dz = z - site.z;
  return { x: dx * c - dz * s, z: dx * s + dz * c };
}

/** Ponto do terreno levado para o mundo. */
export function fromSite(site: Site, lx: number, lz: number): { x: number; z: number } {
  const c = Math.cos(site.yaw);
  const s = Math.sin(site.yaw);
  return { x: site.x + lx * c + lz * s, z: site.z - lx * s + lz * c };
}

/** Distância (m) de um ponto do mundo até o chão nivelado do terreno; 0 = dentro. */
export function distanceToSite(site: Site, x: number, z: number): number {
  const p = toSite(site, x, z);
  return Math.hypot(Math.max(Math.abs(p.x) - site.halfX, 0), Math.max(Math.abs(p.z) - site.halfZ, 0));
}

/** Quanto o chão é de terra batida por causa de um terreno: 1 dentro, caindo a 0 em volta. */
export function yardAt(x: number, z: number): number {
  let yard = 0;
  for (const site of SITES) {
    const d = distanceToSite(site, x, z);
    if (d >= 4) continue;
    const t = 1 - d / 4;
    yard = Math.max(yard, t * t * (3 - 2 * t));
  }
  return yard;
}
