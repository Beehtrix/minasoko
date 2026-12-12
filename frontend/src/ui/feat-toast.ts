import './feat-toast.css';
import type { FeatDef } from '../progress/achievements';
import { text } from './strings';

/** Quanto tempo (s) cada aviso fica na tela. */
const SHOW_SECONDS = 4.5;

/**
 * O aviso de conquista: um selo vermelho com o kanji dela e o nome, no canto de cima à direita.
 * Entra, fica um tempo e sai; se saírem várias juntas, uma depois da outra. O relógio é o do quadro
 * (`update`), e na pausa o aviso continua (o menu fica por cima).
 */
export class FeatToast {
  private readonly root = document.createElement('div');
  private readonly seal = document.createElement('span');
  private readonly name = document.createElement('strong');
  private readonly queue: FeatDef[] = [];
  private left = 0;

  constructor(ui: HTMLElement) {
    this.root.className = 'feat-toast';
    this.root.setAttribute('aria-live', 'polite');
    this.seal.className = 'feat-toast-seal';
    const words = document.createElement('div');
    words.className = 'feat-toast-words';
    const label = document.createElement('span');
    label.className = 'feat-toast-label';
    label.textContent = text.feat.label;
    this.name.className = 'feat-toast-name';
    words.append(label, this.name);
    this.root.append(this.seal, words);
    ui.append(this.root);
  }

  show(def: FeatDef): void {
    this.queue.push(def);
    if (this.left <= 0) this.next();
  }

  update(dt: number): void {
    if (this.left <= 0) return;
    this.left -= dt;
    if (this.left > 0) return;
    this.root.classList.remove('visible');
    // Um respiro antes do próximo, para o de saída terminar de sumir
    if (this.queue.length > 0) setTimeout(() => this.next(), 450);
  }

  private next(): void {
    const def = this.queue.shift();
    if (!def) return;
    this.seal.textContent = def.kanji;
    this.name.textContent = def.name;
    this.left = SHOW_SECONDS;
    this.root.classList.add('visible');
  }
}
