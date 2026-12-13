import './stride-ring.css';

/**
 * O fôlego dos sapatos mizugumo (player/mizugumo.ts): um anel fino ao lado da tigelinha do prato.
 * Só aparece sobre a água funda ou enquanto enche de volta; pisca quando está acabando.
 */
export const strideRingConfig = {
  /** Abaixo disto o anel pisca. */
  low: 0.25,
};
const cfg = strideRingConfig;

const NS = 'http://www.w3.org/2000/svg';
const R = 15;
const LENGTH = 2 * Math.PI * R;

export class StrideRing {
  private readonly root = document.createElement('div');
  private readonly arc: SVGCircleElement;
  private shown = -1;

  constructor(ui: HTMLElement) {
    this.root.className = 'stride';
    this.root.setAttribute('role', 'img');
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 40 40');
    const track = document.createElementNS(NS, 'circle');
    track.setAttribute('class', 'stride-track');
    this.arc = document.createElementNS(NS, 'circle');
    this.arc.setAttribute('class', 'stride-arc');
    for (const c of [track, this.arc]) {
      c.setAttribute('cx', '20');
      c.setAttribute('cy', '20');
      c.setAttribute('r', String(R));
    }
    // Começa no alto e esvazia no sentido do relógio
    this.arc.setAttribute('transform', 'rotate(-90 20 20)');
    this.arc.setAttribute('stroke-dasharray', String(LENGTH));
    // O kanji do item (蜘, a aranha-d'água) no meio
    const mark = document.createElementNS(NS, 'text');
    mark.setAttribute('class', 'stride-mark');
    mark.setAttribute('x', '20');
    mark.setAttribute('y', '20');
    mark.textContent = '蜘';
    svg.append(track, this.arc, mark);
    this.root.append(svg);
    ui.append(this.root);
  }

  /** Todo quadro. `breath` de 0 a 1, ou null (fora da água funda e cheio, ou sem os sapatos: some). */
  update(breath: number | null): void {
    this.root.classList.toggle('visible', breath !== null);
    if (breath === null) return;
    this.root.classList.toggle('low', breath < cfg.low);
    const level = Math.round(breath * 100);
    if (level === this.shown) return;
    this.shown = level;
    this.arc.setAttribute('stroke-dashoffset', String(LENGTH * (1 - breath)));
    this.root.setAttribute('aria-label', `Fôlego dos mizugumo: ${level}%`);
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }
}
