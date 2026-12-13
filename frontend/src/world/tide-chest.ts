import type * as THREE from 'three';
import { pivotNodes } from './tide-bells';
import { fromSite, type Site, type SitePiece } from './village-layout';

/**
 * O baú do porão afundado (sunken-cellar-chest, tools/blender/build-sunken-cellar.py): fica sobre o
 * altar no fundo do porão e só abre com o porão seco o bastante, na maré baixa. Na alta, a água
 * pesa na tampa e ela não sobe. Dentro, um item que fica com a Nagi (aberto, não fecha mais).
 */
export const TIDE_CHEST = {
  piece: 'sunken-cellar-chest',
  /** A tampa gira em x na dobradiça de trás, (0, y, z) no espaço do baú; negativo abre. */
  lid: { node: 'sunken-cellar-chest_lid', y: 0.34, z: -0.25 },
  /** Tampa aberta (graus) e quanto ela leva para abrir (s). */
  open: -100,
  openTime: 1.2,
  /** A Nagi fica a isto (m) à frente do meio do baú (a frente dele está em +0,25). */
  stand: 0.85,
  /** Até onde (m) do lugar dela o botão oferece "Abrir o baú". */
  reach: 1.1,
  /**
   * Só abre com a água a menos disto (m) acima da base do baú (no altar, 20 cm acima do piso): mar
   * abaixo de −0,4, da metade da vazante até a metade da enchente. Mais cheio, ela tenta e a tampa
   * não cede.
   */
  dryDepth: 0.2,
  /** O que tem dentro. */
  item: 'temple-key',
};

/** Um baú da maré no mapa. */
export interface TideChest {
  /** Chave no registro de itens pegos (`mapa/porão afundado/baú`), que vai no save. */
  key: string;
  x: number;
  z: number;
  /** Altura da base do baú (m). */
  y: number;
  yaw: number;
  stand: { x: number; z: number };
  readonly piece: SitePiece;
}

/** Os baús da maré dos terrenos. */
export function siteTideChests(map: string, sites: readonly Site[], siteHeight: (site: Site) => number): TideChest[] {
  return sites.flatMap((site) =>
    site.pieces
      .filter((p) => p.piece === TIDE_CHEST.piece)
      .map((p) => {
        const at = fromSite(site, p.dx ?? 0, p.dz ?? 0);
        const yaw = site.yaw + (p.dyaw ?? 0);
        return {
          key: `${map}/${site.name}/baú`,
          x: at.x,
          z: at.z,
          y: p.y ?? siteHeight(site),
          yaw,
          stand: { x: at.x + Math.sin(yaw) * TIDE_CHEST.stand, z: at.z + Math.cos(yaw) * TIDE_CHEST.stand },
          piece: p,
        };
      }),
  );
}

/** O baú mais perto de onde a Nagi está, se ela estiver na frente dele. */
export function nearestTideChest(chests: readonly TideChest[], x: number, z: number): TideChest | null {
  let best: TideChest | null = null;
  let bestD = TIDE_CHEST.reach;
  for (const c of chests) {
    const d = Math.hypot(c.stand.x - x, c.stand.z - z);
    if (d <= bestD) [best, bestD] = [c, d];
  }
  return best;
}

/**
 * A tampa (graus) `t` segundos depois de começar a abrir: o primeiro quinto não sai do lugar (presa
 * no lodo, só um tranquinho), depois sobe e assenta aberta, apoiada para trás. `open` e `time`:
 * o ângulo aberto e quanto leva (padrão: os do baú do porão); a porta e o baú do templo usam a
 * mesma curva (temple-doors.ts, temple-mechanisms.ts).
 */
export function lidAngle(t: number, open: number = TIDE_CHEST.open, time: number = TIDE_CHEST.openTime): number {
  const k = Math.min(1, Math.max(0, t / time));
  if (k < 0.2) return open * 0.03 * Math.sin((k / 0.2) * Math.PI);
  const u = (k - 0.2) / 0.8;
  return open * (1 - Math.pow(1 - u, 3));
}

/** Anima a tampa de cada baú colocado. */
export class TideChestRig {
  private readonly rigs: { chest: TideChest; lids: THREE.Object3D[]; t: number }[] = [];

  constructor(chests: readonly TideChest[], holderOf: (chest: TideChest) => THREE.Object3D | undefined) {
    for (const chest of chests) {
      const holder = holderOf(chest);
      if (holder) this.rigs.push({ chest, lids: pivotNodes(holder, TIDE_CHEST.lid), t: -1 });
    }
  }

  /** Abre a tampa deste baú, animando. */
  open(chest: TideChest): void {
    const rig = this.rigs.find((r) => r.chest === chest);
    if (!rig || rig.t >= 0) return;
    rig.t = 0;
    this.pose(rig);
  }

  /** Põe a tampa no estado do save, sem animar: aberta (se já não estiver abrindo) ou fechada. */
  hold(chest: TideChest, open: boolean): void {
    const rig = this.rigs.find((r) => r.chest === chest);
    if (!rig || open === rig.t >= 0) return;
    rig.t = open ? TIDE_CHEST.openTime : -1;
    this.pose(rig);
  }

  update(dt: number): void {
    for (const rig of this.rigs) {
      if (rig.t < 0 || rig.t >= TIDE_CHEST.openTime) continue;
      rig.t = Math.min(TIDE_CHEST.openTime, rig.t + dt);
      this.pose(rig);
    }
  }

  private pose(rig: { lids: THREE.Object3D[]; t: number }): void {
    const angle = (lidAngle(rig.t) * Math.PI) / 180;
    for (const lid of rig.lids) lid.rotation.x = angle;
  }
}
