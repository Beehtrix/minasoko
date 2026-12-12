import type { NavCommand } from '../menu-nav';

/** Uma tela dentro do rolo do menu. */
export interface MenuScreen {
  readonly title: string;
  readonly kanji: string;
  /** Linha de ajuda no rodapé. */
  readonly hint: string;
  readonly el: HTMLElement;
  /** Como o menu a mostra: no rolo de pergaminho (o normal) ou de borda a borda da janela. */
  readonly layout?: 'scroll' | 'full';
  /** A tela acabou de aparecer (ou voltou a ser a de cima). */
  open?(): void;
  close?(): void;
  /** Devolve true se usou o comando. Um `back` não usado fecha a tela. */
  command(cmd: NavCommand): boolean;
  /** Tecla crua, antes de virar comando (a troca de teclas usa). True = a tela ficou com ela. */
  rawKey?(e: KeyboardEvent): boolean;
  /** Todo frame, enquanto é a tela de cima (animações próprias). */
  update?(dt: number): void;
  /** O menu entrega a forma de pedir para redesenhar a moldura (título, rodapé) quando eles mudam. */
  attach?(refresh: () => void): void;
}

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, className = '', textContent = ''): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (textContent) node.textContent = textContent;
  return node;
}
