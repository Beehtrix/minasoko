import type { BipedStyle } from '../characters/biped-pose';
import { modelUrl, type FigureSkeleton } from '../characters/figure';
import masu from '../data/masu-skeleton.json';
import shio from '../data/shio-skeleton.json';
import ume from '../data/ume-skeleton.json';
import man from '../data/villager-man-skeleton.json';
import tsubame from '../data/tsubame-skeleton.json';
import woman from '../data/villager-woman-skeleton.json';

/** Os aldeões de sempre e os personagens com nome que andam pela vila como eles (docs/design/characters.md). */
export const VILLAGER_KIND_IDS = ['villager-man', 'villager-woman', 'tsubame', 'ume', 'shio', 'masu'] as const;
export type VillagerKindId = (typeof VILLAGER_KIND_IDS)[number];

export interface VillagerKind {
  id: VillagerKindId;
  skeleton: FigureSkeleton;
  style: BipedStyle;
  /** Passo de quem não tem pressa (m/s). */
  speed: number;
  /** Orçamento de triângulos do modelo (mínimo, máximo). */
  budget: [number, number];
  /** Personagem com nome: sai sempre com a roupa dele, sem o tom que varia os aldeões. */
  named?: true;
}

export const VILLAGER_KINDS: Record<VillagerKindId, VillagerKind> = {
  // Lavrador: passo largo e solto, braços balançando
  'villager-man': { id: 'villager-man', skeleton: man as FigureSkeleton, style: { stride: 1.22, knee: 40, arms: 22, waddle: 1.8, elbow: 10 }, speed: 1.05, budget: [3500, 4500] },
  // Aldeã: passo curto (o kosode prende os joelhos), braços quase parados
  'villager-woman': { id: 'villager-woman', skeleton: woman as FigureSkeleton, style: { stride: 0.95, knee: 30, arms: 12, waddle: 1.4, elbow: 14 }, speed: 0.9, budget: [3500, 4500] },
  // Tsubame, a mensageira: o passo da aldeã, mais ligeiro e com os braços mais soltos (vive na estrada)
  tsubame: { id: 'tsubame', skeleton: tsubame as FigureSkeleton, style: { stride: 1.05, knee: 34, arms: 18, waddle: 1.2, elbow: 14 }, speed: 1.1, budget: [3500, 4500], named: true },
  // Ume, a barqueira velha: passo miúdo e devagar, braços quase parados
  ume: { id: 'ume', skeleton: ume as FigureSkeleton, style: { stride: 0.8, knee: 26, arms: 8, waddle: 1.8, elbow: 18 }, speed: 0.7, budget: [3500, 4500], named: true },
  // Shio, a ama: passo firme e solto, de quem anda na areia
  shio: { id: 'shio', skeleton: shio as FigureSkeleton, style: { stride: 1.05, knee: 36, arms: 18, waddle: 1.6, elbow: 12 }, speed: 0.95, budget: [3500, 4500], named: true },
  // Masu, o carpinteiro: passo largo e decidido, de quem vai medir alguma coisa
  masu: { id: 'masu', skeleton: masu as FigureSkeleton, style: { stride: 1.18, knee: 38, arms: 16, waddle: 1.4, elbow: 14 }, speed: 1.0, budget: [3500, 4500], named: true },
};

/**
 * Tons de roupa: a mesma textura multiplicada por uma cor quase branca (pano mais novo, desbotado
 * de sol, puxado para o azul), para dois aldeões do mesmo modelo não saírem iguais.
 */
export const VILLAGER_TINTS = ['#ffffff', '#efe3cf', '#d6dde6', '#e4e3d2'] as const;

export function villagerModelUrl(id: VillagerKindId): string {
  return modelUrl(id);
}
