import { ABBOT_FEATURE } from '../enemies/abbot-feature';
import type { MapFeature } from './map-features';
import { TEMPLE_DOORS } from './temple-doors';
import { TEMPLE_MECHANISMS } from './temple-mechanisms';

/**
 * As features dos mapas (world/map-features.ts), na ordem em que o main as chama. Cada parte nova
 * acrescenta a sua aqui, numa linha.
 */
export const GAME_FEATURES: readonly MapFeature[] = [
  TEMPLE_DOORS,
  TEMPLE_MECHANISMS,
  ABBOT_FEATURE,
];
