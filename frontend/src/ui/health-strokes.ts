import { strokes, type StrokeState } from '../player/health';
import './health-strokes.css';

/**
 * A vida da Nagi na tela: pinceladas de tinta vermelha acima da barra de atalhos, da largura dela, como
 * os corações do Minecraft. Cada uma vale 2 pontos e se apaga pela metade. Discretas com a vida
 * cheia e parada; acendem quando a vida muda e pulsam com a vida no fim.
 */
export const healthStrokesConfig = {
  /** Com esta vida (pontos) ou menos, as pinceladas pulsam. */
  low: 2,
  /** Depois de uma mudança, quanto tempo (s) ficam acesas antes de voltar a discretas. */
  linger: 3,
  /** Transparência discreta e acesa. */
  calm: 0.55,
  lit: 1,
};
const cfg = healthStrokesConfig;

/** Como as pinceladas devem aparecer: transparência e se estão no fim (pulsando). */
export function healthLook(hp: number, max: number, sinceChange: number): { opacity: number; low: boolean } {
  const low = hp <= cfg.low;
  return { opacity: low || hp < max || sinceChange < cfg.linger ? cfg.lit : cfg.calm, low };
}

// Cada pincelada um pouco torta, para parecer feita à mão
const TILT = [-4, 2, -1, 3, -3, 1, -2, 4, 0, -4];

export class HealthStrokes {
  private readonly root = document.createElement('div');
  private cells: HTMLElement[] = [];
  private shown: StrokeState[] = [];
  private hp = -1;
  private max = -1;
  private since = 99;

  constructor(ui: HTMLElement) {
    this.root.className = 'hp';
    this.root.setAttribute('role', 'img');
    ui.append(this.root);
  }

  /** Todo quadro. `hp` em pontos; null esconde (fora do jogo). */
  update(dt: number, hp: number | null, max: number): void {
    if (hp === null) {
      this.root.classList.remove('visible');
      return;
    }
    this.root.classList.add('visible');
    if (max !== this.max) this.build(max);
    if (hp !== this.hp) {
      // Perdeu vida: a tela marca o golpe
      if (this.hp >= 0 && hp < this.hp) this.flash();
      this.since = this.hp < 0 ? 99 : 0;
      this.hp = hp;
      this.paint(strokes(hp, max));
      this.root.setAttribute('aria-label', `Vida: ${hp / 2} de ${max / 2} pinceladas`);
    } else this.since += dt;
    const look = healthLook(hp, max, this.since);
    this.root.style.opacity = String(look.opacity);
    this.root.classList.toggle('low', look.low);
  }

  /** Um ponto de retorno novo (lanterna): as pinceladas brilham e acendem um instante. */
  rest(): void {
    this.since = 0;
    this.root.classList.remove('rest');
    void this.root.offsetWidth;
    this.root.classList.add('rest');
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }

  private build(max: number): void {
    this.max = max;
    this.root.replaceChildren();
    this.cells = strokes(max, max).map((_, i) => {
      const cell = document.createElement('span');
      cell.className = 'hp-stroke';
      cell.style.setProperty('--tilt', `${TILT[i % TILT.length]}deg`);
      const ghost = document.createElement('span');
      ghost.className = 'hp-ghost';
      const ink = document.createElement('span');
      ink.className = 'hp-ink';
      cell.append(ghost, ink);
      this.root.append(cell);
      return cell;
    });
    this.shown = [];
    this.hp = -1;
  }

  private paint(states: StrokeState[]): void {
    states.forEach((state, i) => {
      if (this.shown[i] === state) return;
      const cell = this.cells[i];
      // A que acabou de perder tinta se apaga devagar (animação no CSS)
      const fading = this.shown[i] !== undefined && rank(state) < rank(this.shown[i]);
      cell.dataset.state = state;
      cell.classList.remove('fading');
      if (fading) {
        void cell.offsetWidth; // reinicia a animação
        cell.classList.add('fading');
      }
    });
    this.shown = states;
  }

  private flash(): void {
    this.root.classList.remove('hit');
    void this.root.offsetWidth;
    this.root.classList.add('hit');
  }
}

function rank(s: StrokeState): number {
  return s === 'full' ? 2 : s === 'half' ? 1 : 0;
}
