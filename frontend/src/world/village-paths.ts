import { pathAt, type Path } from './paths';
import { NORTH_GATE, northRoadX } from './road-north';

/** Largura da estrada principal e das trilhas (m). */
const ROAD = 2.6;
const TRAIL = 1.5;

/**
 * Os caminhos de Minasoko. A estrada vai da vila ao portão do norte pela margem leste do lago; as
 * trilhas saem dela para cada bairro. Pontos em (x, z) do mundo: x = leste, z = sul.
 */
/** A estrada depois do pouso: passa as colinas e sobe pelo vale das terras altas até o portão de Iwane. */
const NORTH_ROAD: [number, number][] = [];
for (let z = -84; z > NORTH_GATE.z + 6; z -= 16) NORTH_ROAD.push([northRoadX(z), z]);
NORTH_ROAD.push([NORTH_GATE.x, NORTH_GATE.z + 7]);

export const PATHS: Path[] = [
  {
    name: 'estrada do norte',
    width: ROAD,
    points: [[13, 21], [11, 8], [9, -6], [12, -22], [17, -38], [13, -52], [9, -60], [8, -63], [8, -71], ...NORTH_ROAD],
  },
  // Vila
  { name: 'rua da vila', width: ROAD, points: [[13, 21], [26, 22.5], [40, 24.5], [50.5, 28], [58, 28]] },
  { name: 'caminho do oeste', width: ROAD, points: [[13, 21], [4, 19.5], [-8, 19], [-20, 20.5], [-34, 21.5], [-48, 22], [-53, 24]] },
  { name: 'trilha da casa do norte', width: TRAIL, points: [[11.6, 12], [18, 13.6], [25, 13.2]] },
  { name: 'trilha das casas', width: TRAIL, points: [[8, 20.2], [6.5, 26], [5.5, 31]] },
  { name: 'trilha do moinho', width: TRAIL, points: [[-14, 19.5], [-15.5, 13], [-17.5, 9.5]] },
  { name: 'trilha do celeiro', width: TRAIL, points: [[-43, 21.8], [-44, 19.5]] },
  { name: 'trilha dos pescadores', width: TRAIL, points: [[-47, 22], [-45, 29], [-49, 35]] },
  // Dos pescadores para o oeste, entre a casa do chefe e a praia, atravessando o riacho na pinguela
  {
    name: 'trilha da praia do oeste',
    width: TRAIL,
    points: [[-49, 35], [-53, 36.4], [-57, 37.8], [-62, 40], [-70, 41.5], [-76, 41.8], [-82, 42], [-91, 42], [-93, 41.8]],
  },
  { name: 'trilha da torre de vigia', width: TRAIL, points: [[-16, 20.3], [-15.5, 26], [-16, 31.5]] },
  // Oficinas
  { name: 'trilha das oficinas', width: TRAIL, points: [[58, 28], [64, 27.5], [72, 27], [78, 27]] },
  // Morro sagrado
  { name: 'subida do torii', width: TRAIL, points: [[43, 25.5], [43.9, 22.4], [44.5, 19.5], [45.3, 15.5], [47.5, 6], [48.6, -1], [48.4, -6.5]] },
  { name: 'subida do templo', width: TRAIL, points: [[10.5, -12], [18, -9.5], [26, -9.2], [30.4, -11.7], [35, -14.3], [40.5, -17.4], [44.5, -19.7]] },
  { name: 'pátio do morro', width: TRAIL, points: [[38, -27], [40.5, -17.4], [44, -11], [48.4, -6.5]] },
  { name: 'trilha do sino', width: TRAIL, points: [[40.5, -17.4], [51.3, -23.7], [61.5, -29.5], [63.3, -25.8]] },
  // Margem do lago
  { name: 'trilha do quiosque', width: TRAIL, points: [[13, -26], [2, -27], [-9, -26.5], [-15.5, -27.5]] },
  // A volta do lago pelo oeste: da casa do chefe ao acampamento e ao pouso do norte. Entre
  // (-60, 4) e (-70, -5) ela atravessa o riacho do oeste na ponte arqueada
  {
    name: 'volta do lago',
    width: TRAIL,
    points: [[-50, 22], [-52, 10], [-60, 4], [-70, -5], [-74, -15], [-77, -30], [-71, -44], [-58, -53], [-40, -58.5], [-26, -62], [-15, -63]],
  },
  { name: 'trilha do acampamento', width: TRAIL, points: [[-74, -17], [-70.5, -19]] },
  // Pouso do norte
  { name: 'rua do pouso', width: ROAD, points: [[-15, -63], [0, -63.5], [8, -63], [22, -63], [38, -63]] },
  // Para fora do vale, pelas passagens das colinas
  // Sai da trilha das oficinas e contorna o forno pelo sul
  { name: 'caminho do alagado', width: TRAIL, points: [[72, 27], [75, 34], [84, 37.5], [96, 36.5], [110, 35], [130, 34], [150, 34.5], [164, 35.5], [174, 35], [180.5, 31]] },
  { name: 'trilha do junco', width: TRAIL, points: [[174, 35], [176, 27], [179.5, 21.5], [184, 19]] },
  // Do junco, pela beira alta, até o sino da maré (e o banco de areia logo abaixo dele)
  { name: 'trilha do sino da maré', width: TRAIL, points: [[179.5, 21.5], [182, 12], [186, 4], [189, -5], [191.5, -13], [192.5, -17]] },
  { name: 'caminho do poente', width: TRAIL, points: [[-77, -30], [-92, -31], [-110, -30], [-130, -31.5], [-150, -34], [-175, -37], [-200, -41]] },
  // Sítio do Poente: a rua das casas, o mirante da lombada e a descida para a enseada
  { name: 'rua do sítio', width: ROAD, points: [[-200, -41], [-215, -43], [-235, -44], [-252, -45], [-258, -45]] },
  { name: 'trilha do mirante', width: TRAIL, points: [[-150, -34], [-152, -18], [-150, -4], [-146, 12], [-142, 30], [-139.5, 37.5]] },
  { name: 'trilha da enseada', width: TRAIL, points: [[-246, -44.6], [-246, -22], [-248, 0], [-246, 24], [-242, 44], [-236, 58], [-228, 65], [-222, 69]] },
  { name: 'trilha da casa de barcos', width: TRAIL, points: [[-222, 69], [-215, 69.5], [-209, 69.5]] },
  { name: 'trilha da ponta', width: TRAIL, points: [[-228, 65], [-238, 68], [-243, 69.5]] },
  { name: 'trilha da torre da enseada', width: TRAIL, points: [[-242, 44], [-250, 52], [-255.5, 57.5]] },
  { name: 'trilha da nascente', width: TRAIL, points: [[northRoadX(-290), -290], [-12, -294], [-40, -297], [-64, -295], [-74, -293], [-74, -289]] },
  { name: 'trilha da casa do alto', width: TRAIL, points: [[-74, -293], [-73, -300], [-74, -308], [-78, -313]] },
  // Terras altas: a carvoaria a oeste da estrada e o santuário da mata a leste
  { name: 'trilha do forno de carvão', width: TRAIL, points: [[-34, -238], [-34, -233.2]] },
  { name: 'entrada do quartel', width: TRAIL, points: [[northRoadX(-410), -410], [20, -410]] },
  { name: 'trilha da carvoaria', width: TRAIL, points: [[northRoadX(-236), -236], [-25, -238], [-42, -238], [-52, -238.5]] },
  { name: 'subida da mata', width: TRAIL, points: [[northRoadX(-300), -300], [36, -299], [50, -298], [58, -298], [66, -299], [75, -300]] },
  { name: 'trilha do sino da mata', width: TRAIL, points: [[66, -299], [69, -290], [80, -283], [93, -280]] },
  // Forte
  { name: 'subida do forte', width: ROAD, points: [[38, -63], [50, -63], [57, -57], [66, -50.5], [74, -49], [78, -52], [78, -57.5]] },
];

/** Quanto um ponto de Minasoko é caminho (0 a 1). */
export function villageTrailAt(x: number, z: number): number {
  return pathAt(PATHS, x, z);
}
