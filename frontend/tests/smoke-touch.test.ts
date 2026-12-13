import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { stealthConfig } from '../src/data/config';
import { nagiAt, quietContext } from '../src/enemies/enemy-ai';
import { perceive, type SenseBody } from '../src/enemies/enemy-senses';
import { TACTICS } from '../src/enemies/enemy-tactics';

/** Um soldado na origem olhando para +z; a Nagi logo atrás dele (fora do cone), escondida. */
const soldier: SenseBody = { position: new THREE.Vector3(0, 0, 0), facing: 0, headYaw: 0, height: 1.75, kind: { id: 'kurozumi-soldier' } };
const feel = (d: number, smoked: boolean) => perceive(soldier, TACTICS['kurozumi-soldier'], quietContext(nagiAt({ x: 0, y: 0, z: -d }, { hidden: true, smoked })), []).sees;

describe('a fumaça e o toque', () => {
  it('escondida fora da fumaça, quem chega a menos de 1 m a sente', () => {
    expect(feel(stealthConfig.touch - 0.1, false)).toBe(true);
  });

  it('dentro da fumaça, só esbarrando nela', () => {
    expect(feel(stealthConfig.touch - 0.1, true)).toBe(false);
    expect(feel(stealthConfig.smokeTouch + 0.1, true)).toBe(false);
    expect(feel(stealthConfig.smokeTouch - 0.1, true)).toBe(true);
  });
});
