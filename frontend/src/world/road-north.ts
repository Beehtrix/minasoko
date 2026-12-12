/**
 * A estrada do norte depois do pouso: por onde ela vai e onde acaba. Fica num arquivo à parte
 * porque o relevo (terrain-shape.ts), os caminhos (village-paths.ts) e os terrenos
 * (village-layout.ts) precisam todos saber disto, e o relevo depende dos outros dois.
 */

/** O x da estrada em cada z: serpenteia de leve pelo vale das terras altas. */
export function northRoadX(z: number): number {
  const t = Math.min(1, Math.max(0, (z + 82) / (-120 + 82)));
  return 8 + 26 * Math.sin((z + 82) / 60) * t * t * (3 - 2 * t);
}

const GATE_Z = -426;
/** O portão de Iwane, no fim da estrada, ao pé do paredão da borda norte. */
export const NORTH_GATE = { x: northRoadX(GATE_Z), z: GATE_Z };
