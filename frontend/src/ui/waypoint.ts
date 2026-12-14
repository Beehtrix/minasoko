import type { MapPin } from '../core/save-game';
import { objectivePoint, type Objective } from '../story/objectives';
import { gateSiteOf } from '../world/gates';
import { MAPS } from '../world/maps';
import type { Gate, MapDefinition } from '../world/maps/map-definition';
import { text } from './strings';
import './waypoint.css';

/** Quanto a faixa abrange: do centro até cada ponta (rad). Além disso, o selo fica preso na ponta. */
const HALF_SPAN = Math.PI / 2;
/** Mais perto que isto (m), chegou: o selo some. */
export const WAYPOINT_ARRIVED = 5;
/** Quanto tempo (s) a faixa fica acesa quando entra um rumo novo. */
const FRESH_SECONDS = 4.5;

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

/** Para onde a faixa aponta: o alvo neste mapa, ou o portão que leva ao mapa dele. */
export interface WaypointTarget {
  x: number;
  z: number;
  /** Nome do mapa do alvo, quando a faixa aponta para o portão que leva lá. */
  via: string | null;
}

/**
 * O portão de `def` por onde começa o caminho mais curto (em travessias) até o mapa `map`: busca em
 * largura pelos portões de todos os mapas (`MAPS`). Havendo portão direto, é ele (o primeiro da lista).
 */
function firstGateTo(def: MapDefinition, map: string): Gate | null {
  const seen = new Set([def.id]);
  let frontier = def.gates.map((g) => ({ first: g, at: g.to.map }));
  while (frontier.length > 0) {
    const hit = frontier.find((f) => f.at === map);
    if (hit) return hit.first;
    const next: typeof frontier = [];
    for (const f of frontier) {
      if (seen.has(f.at)) continue;
      seen.add(f.at);
      for (const g of MAPS[f.at]?.gates ?? []) if (!seen.has(g.to.map)) next.push({ first: f.first, at: g.to.map });
    }
    frontier = next;
  }
  return null;
}

/**
 * Um ponto (x, z) do mapa `map`, visto de `def`: ele mesmo, se for este mapa; senão o portão daqui
 * que começa o caminho mais curto até lá (ou null, se não houver caminho). `via`: o mapa do outro
 * lado desse portão (o do alvo, quando o portão leva direto).
 */
export function routeTo(def: MapDefinition, map: string, point: { x: number; z: number } | null, mapName: (id: string) => string | undefined): WaypointTarget | null {
  if (map === def.id) return point ? { x: point.x, z: point.z, via: null } : null;
  const gate = firstGateTo(def, map);
  if (!gate) return null;
  const site = gateSiteOf(def, gate);
  return { x: site.x, z: site.z, via: mapName(gate.to.map) ?? null };
}

export function pinTarget(def: MapDefinition, pin: MapPin | null, mapName: (id: string) => string | undefined): WaypointTarget | null {
  return pin ? routeTo(def, pin.map, pin, mapName) : null;
}

/** O objetivo da história, visto de `def`. `mapOf`: a definição do mapa do objetivo. */
export function objectiveTarget(
  def: MapDefinition,
  goal: Objective | null,
  mapOf: (id: string) => MapDefinition | undefined,
): WaypointTarget | null {
  if (!goal) return null;
  const home = mapOf(goal.map);
  return routeTo(def, goal.map, home ? objectivePoint(goal, home) : null, (id) => mapOf(id)?.name);
}

type Kind = 'goal' | 'pin';

interface Track {
  mark: HTMLDivElement;
  label: HTMLSpanElement;
  shown: string;
}

/**
 * A faixa de rumo, no alto da tela: o selo dourado do objetivo e o vermelho do marcador deslizam
 * conforme a câmera gira, com a distância embaixo. Os pontos cardeais passam por ela. Só aparece
 * com algum alvo neste mapa.
 */
export class Waypoint {
  private readonly root = document.createElement('div');
  private readonly labels = document.createElement('div');
  private readonly tracks: Record<Kind, Track>;
  private readonly cardinals: { el: HTMLSpanElement; heading: number }[];
  private visible = false;
  private fresh = 0;

  constructor(ui: HTMLElement) {
    this.root.className = 'waypoint';
    this.root.setAttribute('aria-hidden', 'true');
    const line = document.createElement('div');
    line.className = 'waypoint-line';
    this.labels.className = 'waypoint-labels';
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
    const track = (kind: Kind): Track => {
      const mark = document.createElement('div');
      mark.className = `waypoint-mark waypoint-${kind}`;
      const label = document.createElement('span');
      label.className = `waypoint-label waypoint-label-${kind}`;
      return { mark, label, shown: '' };
    };
    this.tracks = { goal: track('goal'), pin: track('pin') };
    line.append(...this.cardinals.map((c) => c.el), this.tracks.goal.mark, this.tracks.pin.mark);
    this.labels.append(this.tracks.goal.label, this.tracks.pin.label);
    this.root.append(line, this.labels);
    ui.append(this.root);
  }

  /** Fora do jogo (menu, abertura, viagem) a faixa some. */
  setVisible(visible: boolean): void {
    this.visible = visible;
    if (!visible) this.root.classList.remove('on');
  }

  /** Entrou um rumo novo: a faixa acende por uns segundos. */
  announce(): void {
    this.fresh = FRESH_SECONDS;
  }

  update(
    dt: number,
    targets: { goal: (WaypointTarget & { text: string }) | null; pin: WaypointTarget | null },
    fromX: number,
    fromZ: number,
    camYaw: number,
  ): void {
    this.fresh = Math.max(0, this.fresh - dt);
    this.root.classList.toggle('fresh', this.fresh > 0);
    let any = false;
    for (const kind of ['goal', 'pin'] as const) {
      const target = targets[kind];
      const track = this.tracks[kind];
      const distance = target ? Math.hypot(target.x - fromX, target.z - fromZ) : 0;
      const on = !!target && distance >= WAYPOINT_ARRIVED;
      track.mark.hidden = track.label.hidden = !on;
      if (!on || !target) continue;
      any = true;
      const angle = bearing(camYaw, fromX, fromZ, target.x, target.z);
      track.mark.style.left = `${50 + Math.max(-1, Math.min(1, angle / HALF_SPAN)) * 50}%`;
      track.mark.classList.toggle('edge', Math.abs(angle) > HALF_SPAN);
      track.mark.classList.toggle('right', angle > 0);
      const meters = `${Math.round(distance)} m`;
      // O texto do objetivo já diz aonde ir; o marcador, em outro mapa, diz por qual portão
      const label = 'text' in target ? `${target.text} · ${meters}` : target.via ? `${text.waypoint.via} ${target.via} · ${meters}` : meters;
      if (label !== track.shown) track.label.textContent = track.shown = label;
    }
    this.root.classList.toggle('on', this.visible && any);
    if (!any) return;
    for (const c of this.cardinals) {
      // Onde o ponto cardeal fica em relação à frente da câmera
      const a = wrap(camYaw + Math.PI - c.heading);
      c.el.hidden = Math.abs(a) > HALF_SPAN;
      c.el.style.left = `${50 + (a / HALF_SPAN) * 50}%`;
    }
  }
}
