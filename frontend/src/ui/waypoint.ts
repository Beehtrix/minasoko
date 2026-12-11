import type { MapPin } from '../core/save-game';
import { gateSiteOf } from '../world/gates';
import type { MapDefinition } from '../world/maps/map-definition';
import { text } from './strings';
import './waypoint.css';

/** Quanto a faixa abrange: do centro até cada ponta (rad). Além disso, o selo fica preso na ponta. */
const HALF_SPAN = Math.PI / 2;
/** Mais perto que isto (m), chegou: a faixa some. */
export const WAYPOINT_ARRIVED = 5;

/** O ângulo dentro de -π..π. */
const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));

/**
 * Para que lado da câmera fica o alvo (rad, -π..π): 0 = bem à frente, positivo = à direita.
 * `camYaw` como em `CameraRig.yaw` (a câmera fica do lado (sin, cos) do alvo e olha para o outro).
 */
export function bearing(camYaw: number, fromX: number, fromZ: number, toX: number, toZ: number): number {
  const forward = camYaw + Math.PI;
  return wrap(forward - Math.atan2(toX - fromX, toZ - fromZ));
}

/** Para onde a faixa aponta: o marcador neste mapa, ou o portão que leva ao mapa dele. */
export interface WaypointTarget {
  x: number;
  z: number;
  /** Nome do mapa do marcador, quando a faixa aponta para o portão que leva lá. */
  via: string | null;
}

export function pinTarget(def: MapDefinition, pin: MapPin | null, mapName: (id: string) => string | undefined): WaypointTarget | null {
  if (!pin) return null;
  if (pin.map === def.id) return { x: pin.x, z: pin.z, via: null };
  // Em outro mapa: só se um portão daqui leva direto até lá
  const gate = def.gates.find((g) => g.to.map === pin.map);
  if (!gate) return null;
  const site = gateSiteOf(def, gate);
  return { x: site.x, z: site.z, via: mapName(pin.map) ?? null };
}

/**
 * A faixa de rumo, no alto da tela: o selo do marcador desliza conforme a câmera gira, com a
 * distância embaixo. Os pontos cardeais passam por ela. Só aparece com um alvo neste mapa.
 */
export class Waypoint {
  private readonly root = document.createElement('div');
  private readonly mark = document.createElement('div');
  private readonly label = document.createElement('div');
  private readonly cardinals: { el: HTMLSpanElement; heading: number }[];
  private visible = false;
  private shown = '';

  constructor(ui: HTMLElement) {
    this.root.className = 'waypoint';
    this.root.setAttribute('aria-hidden', 'true');
    const line = document.createElement('div');
    line.className = 'waypoint-line';
    this.mark.className = 'waypoint-mark';
    this.label.className = 'waypoint-label';
    // Direção de cada ponto cardeal, na mesma conta de `Math.atan2(x, z)`: norte é -z
    this.cardinals = [
      [text.map.north, Math.PI],
      [text.waypoint.east, Math.PI / 2],
      [text.waypoint.south, 0],
      [text.waypoint.west, -Math.PI / 2],
    ].map(([t, heading]) => {
      const el = document.createElement('span');
      el.className = 'waypoint-cardinal';
      el.textContent = t as string;
      return { el, heading: heading as number };
    });
    line.append(...this.cardinals.map((c) => c.el), this.mark);
    this.root.append(line, this.label);
    ui.append(this.root);
  }

  /** Fora do jogo (menu, abertura, viagem) a faixa some. */
  setVisible(visible: boolean): void {
    this.visible = visible;
    if (!visible) this.root.classList.remove('on');
  }

  update(target: WaypointTarget | null, fromX: number, fromZ: number, camYaw: number): void {
    const distance = target ? Math.hypot(target.x - fromX, target.z - fromZ) : 0;
    const on = this.visible && !!target && distance >= WAYPOINT_ARRIVED;
    this.root.classList.toggle('on', on);
    if (!on || !target) return;
    const angle = bearing(camYaw, fromX, fromZ, target.x, target.z);
    const t = Math.max(-1, Math.min(1, angle / HALF_SPAN));
    this.mark.style.left = `${50 + t * 50}%`;
    this.mark.classList.toggle('edge', Math.abs(angle) > HALF_SPAN);
    this.mark.classList.toggle('right', angle > 0);
    for (const c of this.cardinals) {
      // Onde o ponto cardeal fica em relação à frente da câmera
      const a = wrap(camYaw + Math.PI - c.heading);
      c.el.hidden = Math.abs(a) > HALF_SPAN;
      c.el.style.left = `${50 + (a / HALF_SPAN) * 50}%`;
    }
    const meters = `${Math.round(distance)} m`;
    const label = target.via ? `${text.waypoint.via} ${target.via} · ${meters}` : meters;
    if (label !== this.shown) this.label.textContent = this.shown = label;
  }
}
