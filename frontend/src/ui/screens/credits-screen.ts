import type { NavCommand } from '../menu-nav';
import { text } from '../strings';
import { el, type MenuScreen } from './screen';

const t = text.credits;

/**
 * O rolar dos créditos, sem DOM: anda sozinho de baixo para cima e para no fim; ↑ ↓ (ou a roda)
 * empurram na mão e seguram o rolar automático um pouco, para dar tempo de ler.
 */
export class CreditsRoll {
  offset = 0;
  private hold = 0;

  constructor(
    /** px/s do rolar automático: devagar o bastante para ler cada linha sem pressa. */
    private readonly speed = 28,
    /** Quanto tempo (s) o rolar espera depois de um empurrão na mão. */
    private readonly holdTime = 2.5,
  ) {}

  reset(start = 0): void {
    this.offset = start;
    this.hold = 0;
  }

  /** Um quadro: `auto` false (reduzir movimento) só deixa o empurrão na mão. */
  step(dt: number, max: number, auto = true): number {
    if (this.hold > 0) this.hold = Math.max(0, this.hold - dt);
    else if (auto) this.offset = Math.min(Math.max(0, max), this.offset + this.speed * dt);
    return this.offset;
  }

  nudge(delta: number, max: number): number {
    this.offset = Math.min(Math.max(0, max), Math.max(0, this.offset + delta));
    this.hold = this.holdTime;
    return this.offset;
  }

  done(max: number): boolean {
    return this.offset >= max - 0.5;
  }
}

/** Empurrão de uma seta: algumas linhas de uma vez. */
const NUDGE = 90;

/**
 * Créditos, da tela de início: o texto rola dentro do rolo de papel, como os créditos no fim de um
 * filme, e para com a última linha no meio. Começa com o papel em branco embaixo, para as linhas
 * entrarem de baixo; com reduzir movimento, abre já no começo do texto e só rola na mão.
 */
export class CreditsScreen implements MenuScreen {
  readonly title = t.title;
  readonly kanji = t.kanji;
  readonly hint = text.hints.credits;
  readonly el = el('div', 'credits');
  private readonly roll = el('div', 'credits-roll');
  private readonly motion = new CreditsRoll();
  /** Altura da janela no quadro anterior: a folga de cima e de baixo acompanha o tamanho dela. */
  private viewHeight = 0;

  constructor(private readonly reducedMotion: () => boolean = () => false) {
    t.sections.forEach((section, i) => {
      const block = el('section', i === 0 ? 'credits-section credits-head' : 'credits-section');
      if (section.heading) block.append(el('h3', 'credits-heading', section.heading));
      section.lines.forEach((line) => block.append(el('p', 'credits-line', line)));
      this.roll.append(block);
    });
    this.roll.append(el('span', 'seal seal-big credits-seal', text.gameKanji));
    this.el.append(this.roll);
    this.el.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        this.paint(this.motion.nudge(e.deltaY, this.max()));
      },
      { passive: false },
    );
  }

  open(): void {
    this.measure();
    // Sem movimento: abre com a primeira linha já no alto, em vez do papel em branco
    this.motion.reset(this.reducedMotion() ? this.viewHeight * 0.85 : 0);
    this.paint(this.motion.offset);
  }

  update(dt: number): void {
    if (this.el.clientHeight !== this.viewHeight) this.measure();
    this.paint(this.motion.step(dt, this.max(), !this.reducedMotion()));
  }

  command(cmd: NavCommand): boolean {
    if (cmd === 'up' || cmd === 'down') {
      this.paint(this.motion.nudge(cmd === 'up' ? -NUDGE : NUDGE, this.max()));
      return true;
    }
    return false;
  }

  /** A folga de cima é a janela inteira (as linhas entram de baixo); a de baixo, 40% dela (o fim para perto do meio). */
  private measure(): void {
    this.viewHeight = this.el.clientHeight;
    this.roll.style.paddingTop = `${this.viewHeight}px`;
    this.roll.style.paddingBottom = `${Math.round(this.viewHeight * 0.4)}px`;
  }

  private max(): number {
    return Math.max(0, this.roll.offsetHeight - this.viewHeight);
  }

  private paint(offset: number): void {
    this.roll.style.transform = `translateY(${-offset}px)`;
  }
}
