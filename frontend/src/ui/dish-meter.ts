import './dish-meter.css';

/**
 * O prato d'água do Mogu, no canto da tela: uma tigela vista de lado, com a água no nível do prato e
 * um risco onde o jato deixa de dar. Discreto quando está cheio e parado; acende quando muda ou fica
 * baixo, e pulsa abaixo do risco.
 */
export const dishMeterConfig = {
  /** Abaixo disto o jato não sai (o risco na tigela) e o aviso pulsa. */
  low: 0.3,
  /** Depois de uma mudança, quanto tempo (s) o medidor fica aceso antes de voltar a discreto. */
  linger: 3,
  /** Mudança é encher, gastar ou derramar (por segundo); o secar lento em terra não acende. */
  rate: 0.05,
  /** Transparência discreta e acesa. */
  calm: 0.45,
  lit: 1,
};
const cfg = dishMeterConfig;

/** Como o medidor deve aparecer: transparência e se está baixo (pulsando). */
export function dishLook(dish: number, sinceChange: number): { opacity: number; low: boolean } {
  const low = dish < cfg.low;
  return { opacity: low || sinceChange < cfg.linger ? cfg.lit : cfg.calm, low };
}

const NS = 'http://www.w3.org/2000/svg';
// A tigela: boca de 56 de largura, fundo em curva; a água é um retângulo recortado por ela
const BOWL = 'M4 8 Q4 34 32 34 Q60 34 60 8 Z';
const TOP = 8;
const BOTTOM = 34;

export class DishMeter {
  private readonly root = document.createElement('div');
  private readonly water: SVGRectElement;
  private shown = -1;
  private since = 99;
  private last = -1;

  constructor(ui: HTMLElement) {
    this.root.className = 'dish';
    this.root.setAttribute('role', 'img');
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 64 40');
    const clip = document.createElementNS(NS, 'clipPath');
    clip.id = 'dish-bowl';
    const shape = document.createElementNS(NS, 'path');
    shape.setAttribute('d', BOWL);
    clip.append(shape);
    this.water = document.createElementNS(NS, 'rect');
    this.water.setAttribute('class', 'dish-water');
    this.water.setAttribute('x', '0');
    this.water.setAttribute('width', '64');
    this.water.setAttribute('clip-path', 'url(#dish-bowl)');
    const rim = document.createElementNS(NS, 'path');
    rim.setAttribute('d', BOWL);
    rim.setAttribute('class', 'dish-rim');
    // O risco do jato: a altura da água em `low`
    const y = BOTTOM - (BOTTOM - TOP) * cfg.low;
    const mark = document.createElementNS(NS, 'line');
    mark.setAttribute('class', 'dish-mark');
    for (const [k, v] of [['x1', 2], ['x2', 12], ['y1', y], ['y2', y]] as const) mark.setAttribute(k, String(v));
    const defs = document.createElementNS(NS, 'defs');
    defs.append(clip);
    svg.append(defs, this.water, rim, mark);
    const label = document.createElement('span');
    label.className = 'dish-label';
    label.textContent = 'prato';
    this.root.append(svg, label);
    ui.append(this.root);
  }

  /** Todo quadro. `dish`: de 0 a 1, ou null (sem o Mogu em cena: o medidor some). */
  update(dt: number, dish: number | null): void {
    if (dish === null) {
      this.root.classList.remove('visible');
      return;
    }
    this.root.classList.add('visible');
    // Mudou de verdade (não o secar lento em terra): fica aceso um tempo
    const changing = this.last >= 0 && dt > 0 && Math.abs(dish - this.last) / dt > cfg.rate;
    this.since = changing ? 0 : this.since + dt;
    this.last = dish;
    const look = dishLook(dish, this.since);
    this.root.style.opacity = String(look.opacity);
    this.root.classList.toggle('low', look.low);
    const level = Math.round(dish * 100);
    if (level !== this.shown) {
      this.shown = level;
      const h = (BOTTOM - TOP) * dish;
      this.water.setAttribute('y', String(BOTTOM - h));
      this.water.setAttribute('height', String(h));
      this.root.setAttribute('aria-label', `Prato do Mogu: ${level}%`);
    }
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }
}
