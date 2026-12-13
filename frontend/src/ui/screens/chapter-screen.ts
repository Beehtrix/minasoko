import './chapter-screen.css';
import { formatPlayTime } from '../menu-format';
import { PadNavigator, type PadSnapshot } from '../menu-nav';
import type { MenuSound } from '../menu-sounds';
import { text } from '../strings';
import { el } from './screen';

const t = text.chapter;

export interface ChapterSummary {
  /** O nome do capítulo ("O Templo dos Sinos Afundados"). */
  title: string;
  /** Tempo jogado até aqui, em segundos. */
  playTime: number;
  /** O que ela achou, uma linha cada (selos, itens-chave). */
  found: string[];
}

export interface ChapterScreenOptions {
  /** Os sons do menu (abrir o papel, confirmar). */
  sounds?: { play(sound: MenuSound): void } | null;
  /** Entrada e saída curtas, sem o papel subindo. */
  reducedMotion?: () => boolean;
}

/** O que vai na lista "O que foi achado": os selos (quando há) e os itens-chave, na ordem. */
export function chapterFound(seals: number, keyItems: readonly string[]): string[] {
  return [...(seals > 0 ? [`${t.seals}: ${seals}`] : []), ...keyItems];
}

/** Tempo (ms) em que a tela ignora teclas e botões ao abrir: o golpe que venceu o chefe não a fecha. */
const ARM_DELAY = 700;

/**
 * Fim de capítulo: um pergaminho sobre o jogo, com o nome do capítulo, o tempo jogado e o que foi
 * achado. O jogo não acaba: "Continuar explorando" fecha o papel e ela segue de onde está.
 * Enter, Espaço, Esc, clique no botão ou A/B/Start no controle continuam.
 */
export class ChapterScreen {
  private readonly root = el('div', 'chapter');
  private readonly heading = el('h2', 'chapter-title');
  private readonly time = el('span', 'chapter-value');
  private readonly list = el('ul', 'chapter-found');
  private readonly button = el('button', 'chapter-continue');
  private readonly pad = new PadNavigator();
  private resolve: (() => void) | null = null;
  private shownAt = 0;
  private frame = 0;
  private last = 0;

  constructor(
    ui: HTMLElement,
    private readonly opts: ChapterScreenOptions = {},
  ) {
    this.root.hidden = true;
    this.root.tabIndex = -1;
    this.root.setAttribute('role', 'dialog');
    this.root.setAttribute('aria-modal', 'true');
    this.root.setAttribute('aria-label', t.label);

    const paper = el('div', 'chapter-scroll');
    const top = el('div', 'chapter-top');
    top.append(el('span', 'seal', text.sealKanji), el('span', 'chapter-done', t.done));
    const timeRow = el('p', 'chapter-row');
    timeRow.append(el('span', 'chapter-label', t.playTime), this.time);
    const foundHead = el('h3', 'chapter-label chapter-found-head', t.found);
    this.button.type = 'button';
    this.button.append(el('span', 'seal', text.sealKanji), el('span', '', t.keepExploring));
    this.button.addEventListener('click', (e) => {
      e.stopPropagation();
      this.finish();
    });
    paper.append(top, this.heading, timeRow, foundHead, this.list, this.button);
    const hint = el('p', 'chapter-hint', t.hint);
    this.root.append(paper, hint);
    ui.append(this.root);
    window.addEventListener('keydown', this.onKey);
  }

  get showing(): boolean {
    return this.resolve !== null;
  }

  /** Mostra o pergaminho. A promessa resolve em "Continuar explorando", com o papel já fora da tela. */
  show(summary: ChapterSummary): Promise<void> {
    if (this.resolve) return Promise.resolve();
    this.heading.textContent = summary.title;
    this.time.textContent = formatPlayTime(summary.playTime);
    const found = summary.found.length ? summary.found : [t.nothing];
    this.list.replaceChildren(...found.map((line) => el('li', '', line)));
    this.root.classList.toggle('still', !!this.opts.reducedMotion?.());
    this.root.hidden = false;
    this.shownAt = performance.now();
    this.pad.reset(currentPad());
    // Um quadro com a tela montada antes de aparecer, para a entrada ser suave
    requestAnimationFrame(() => this.root.classList.add('showing'));
    this.opts.sounds?.play('open');
    this.root.focus({ preventScroll: true });
    this.last = performance.now();
    this.frame = requestAnimationFrame(this.pollPad);
    return new Promise((resolve) => (this.resolve = resolve));
  }

  private finish(): void {
    if (!this.resolve || performance.now() - this.shownAt < ARM_DELAY) return;
    const resolve = this.resolve;
    this.resolve = null;
    cancelAnimationFrame(this.frame);
    this.opts.sounds?.play('confirm');
    this.root.classList.remove('showing');
    setTimeout(
      () => {
        this.root.hidden = true;
        resolve();
      },
      this.opts.reducedMotion?.() ? 150 : 600,
    );
  }

  private readonly onKey = (e: KeyboardEvent): void => {
    if (!this.resolve || e.repeat) return;
    if (e.code === 'Enter' || e.code === 'NumpadEnter' || e.code === 'Space' || e.code === 'Escape') {
      // A pausa não abre por este Esc: o jogo está no modo 'chapter', que não pausa
      e.preventDefault();
      this.finish();
    }
  };

  /** Controle: confirmar, voltar ou Start continuam (o PadNavigator só conta o aperto novo). */
  private readonly pollPad = (now: number): void => {
    this.frame = requestAnimationFrame(this.pollPad);
    const dt = Math.min(0.1, Math.max(0, (now - this.last) / 1000));
    this.last = now;
    for (const cmd of this.pad.poll(currentPad(), dt)) {
      if (cmd === 'confirm' || cmd === 'back' || cmd === 'close') this.finish();
    }
  };
}

function currentPad(): PadSnapshot | null {
  return navigator.getGamepads?.().find((p) => p && p.connected) ?? null;
}
