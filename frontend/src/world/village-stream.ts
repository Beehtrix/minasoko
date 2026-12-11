import type { StreamDef } from './stream';
import { BRIDGES } from './village-layout';

/** A perpendicular ao caminho na ponte arqueada (o x da ponte): o riacho passa debaixo dela por ali. */
const ACROSS = { x: Math.cos(BRIDGES.arched.along), z: -Math.sin(BRIDGES.arched.along) };
const across = (k: number): [number, number] => [BRIDGES.arched.x + ACROSS.x * k, BRIDGES.arched.z + ACROSS.z * k];

/**
 * O riacho do oeste de Minasoko: sai do lago por um açude de pedra na margem sudoeste, passa debaixo
 * da ponte arqueada da volta do lago, desce em poços pelo vale baixo a oeste da casa do chefe,
 * passa debaixo da pinguela da trilha da praia do oeste e deságua no mar. Pontos de montante para
 * jusante; nas duas pontes o canal corre reto, na perpendicular do caminho.
 */
export const WEST_STREAM_POINTS: [number, number][] = [
  across(-14), // dentro do lago
  across(0), // ponte arqueada
  across(6),
  [-76, 7.5],
  [-82.5, 12.5],
  [-86, 21],
  [-86.5, 32],
  [BRIDGES.flat.x, BRIDGES.flat.z], // pinguela
  [-86.5, 50],
  [-85.5, 58],
  [-84, 66],
  [-83, 74], // já no mar
];

/** As medidas do riacho; o açude (`weir`) é medido no relevo, em terrain-shape.ts. */
export const WEST_STREAM: Omit<StreamDef, 'weir'> = {
  points: WEST_STREAM_POINTS,
  // A ponte arqueada vence 8 m e a pinguela, 6 m: o canal tem 4,8 m de borda a borda, para a
  // grade do chão (2 m) não rebaixar as cabeceiras da pinguela
  halfWidth: 2.4,
  floorHalfWidth: 1.2,
  depth: 0.75,
  freeboard: 0.45,
  minPoolLength: 5,
  poolLength: 12,
  sill: 1.2,
  minDrop: 0.15,
  // A praia desce depressa: os poços param no alto dela e o riacho segue numa vala até o mar
  mouthBelow: 3,
  seaLevel: 0,
};
