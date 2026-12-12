import { text } from './strings';
import './compass.css';

const SVG = 'http://www.w3.org/2000/svg';
const TAU = Math.PI * 2;

/**
 * Para onde a câmera olha, em rumo de bússola (rad, 0..2π): 0 = norte, π/2 = leste, sentido horário.
 * `camYaw` como em `CameraRig.yaw`: com yaw 0 a câmera fica ao sul da Nagi e olha para o norte (-z).
 */
export function compassHeading(camYaw: number): number {
  return (((-camYaw) % TAU) + TAU) % TAU;
}

/** O rumo em um dos 8 pontos da rosa: 北, 北東, 東, ... */
export function headingName(heading: number): string {
  const names = text.compass.points;
  return names[Math.round(heading / (TAU / names.length)) % names.length];
}

/**
 * A bússola no canto de cima, à direita: uma rosa de tinta que gira com a câmera. O traço fixo no
 * alto marca a frente; embaixo, o nome do rumo.
 */
export class Compass {
  private readonly root = document.createElement('div');
  private readonly rose = document.createElementNS(SVG, 'g');
  private readonly letters: SVGTextElement[] = [];
  private readonly name = document.createElement('span');
  private shownName = '';
  private shownAngle = NaN;

  constructor(ui: HTMLElement) {
    this.root.className = 'compass';
    this.root.setAttribute('role', 'img');
    const svg = document.createElementNS(SVG, 'svg');
    svg.setAttribute('viewBox', '-50 -50 100 100');
    const el = <K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>, cls: string): SVGElementTagNameMap[K] => {
      const e = document.createElementNS(SVG, tag);
      for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
      e.setAttribute('class', cls);
      return e;
    };
    svg.append(el('circle', { r: 44 }, 'compass-disc'));
    // Os riscos: compridos nos 4 cardeais, curtos nos intermediários e miúdos a cada 22,5°
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * TAU;
      const inner = i % 4 === 0 ? 33 : i % 2 === 0 ? 36 : 39;
      const [s, c] = [Math.sin(a), -Math.cos(a)];
      this.rose.append(el('line', { x1: s * inner, y1: c * inner, x2: s * 42, y2: c * 42 }, i % 2 === 0 ? 'compass-tick' : 'compass-tick minor'));
    }
    text.compass.cardinals.forEach((t, i) => {
      const a = (i / 4) * TAU;
      const letter = el('text', { x: Math.sin(a) * 22, y: -Math.cos(a) * 22 }, i === 0 ? 'compass-letter north' : 'compass-letter');
      letter.textContent = t;
      this.letters.push(letter);
      this.rose.append(letter);
    });
    svg.append(this.rose);
    // A frente: um traço de selo fixo no alto, por cima da rosa
    svg.append(el('path', { d: 'M0 -47 L5 -38 L0 -40.5 L-5 -38 Z' }, 'compass-front'));
    svg.append(el('circle', { r: 2.2 }, 'compass-pivot'));
    this.name.className = 'compass-name';
    this.root.append(svg, this.name);
    ui.append(this.root);
  }

  /** Fora do jogo (menu, abertura, viagem) a bússola some. */
  setVisible(on: boolean): void {
    this.root.classList.toggle('visible', on);
  }

  update(camYaw: number): void {
    const heading = compassHeading(camYaw);
    // A rosa gira ao contrário do rumo, para o norte dela apontar o norte do mundo
    const deg = Math.round((-heading * 180) / Math.PI * 10) / 10;
    if (deg !== this.shownAngle) {
      this.shownAngle = deg;
      this.rose.setAttribute('transform', `rotate(${deg})`);
      // As letras ficam de pé
      for (const letter of this.letters) letter.setAttribute('transform', `rotate(${-deg} ${letter.getAttribute('x')} ${letter.getAttribute('y')})`);
    }
    const name = headingName(heading);
    if (name !== this.shownName) {
      this.name.textContent = this.shownName = name;
      this.root.setAttribute('aria-label', `${text.compass.label}: ${name}`);
    }
  }
}
