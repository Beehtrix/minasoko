import './interaction.css';
import * as THREE from 'three';

/**
 * O que o botão de interagir faz agora, e o aviso na tela em cima de quem (ou do quê) vai receber.
 * Uma coisa só por vez, nesta ordem: subir no Mogu nadando ao lado, acender a lanterna apagada, dar
 * ao aldeão o item escolhido na barra (se ele aceita), cumprimentar o aldeão, fazer a reverência ao
 * Mogu. Sem nada disso, o botão chama o Mogu.
 */
export type InteractionKind = 'mount' | 'kindle' | 'give' | 'greet' | 'bow';

export const INTERACTION_LABELS: Record<InteractionKind, string> = {
  mount: 'Subir no Mogu',
  kindle: 'Acender',
  give: 'Dar item',
  greet: 'Cumprimentar',
  bow: 'Reverência',
};

/** O que está ao alcance dela agora. */
export interface InteractionOptions {
  mount: boolean;
  kindle: boolean;
  give: boolean;
  greet: boolean;
  bow: boolean;
}

const ORDER: InteractionKind[] = ['mount', 'kindle', 'give', 'greet', 'bow'];

/** A interação que vale agora (a primeira da ordem que está ao alcance), ou null. */
export function chooseInteraction(o: InteractionOptions): InteractionKind | null {
  return ORDER.find((k) => o[k]) ?? null;
}

const projected = new THREE.Vector3();

/**
 * O aviso: a tecla numa caixinha e o que ela faz, flutuando acima do alvo (projetado da cena para
 * a tela). Some quando o alvo sai da frente da câmera.
 */
export class InteractPrompt {
  private readonly root = document.createElement('div');
  private readonly key = document.createElement('kbd');
  private readonly label = document.createElement('span');
  private shown = false;

  /** `variant`: classe a mais no aviso (o do comando do Mogu usa `command`, com a tecla em caqui). */
  constructor(ui: HTMLElement, variant?: string) {
    this.root.className = variant ? `interact ${variant}` : 'interact';
    this.label.className = 'interact-label';
    this.root.append(this.key, this.label);
    ui.append(this.root);
  }

  /** Todo quadro. `target`: o ponto (no mundo) acima de quem recebe; null esconde. */
  update(target: THREE.Vector3 | null, key: string, text: string, camera: THREE.Camera): void {
    if (!target) return this.hide();
    projected.copy(target).project(camera);
    if (projected.z > 1 || Math.abs(projected.x) > 1.1 || Math.abs(projected.y) > 1.1) return this.hide();
    if (this.key.textContent !== key) this.key.textContent = key;
    if (this.label.textContent !== text) this.label.textContent = text;
    this.root.style.left = `${((projected.x + 1) / 2) * 100}%`;
    this.root.style.top = `${((1 - projected.y) / 2) * 100}%`;
    if (!this.shown) {
      this.shown = true;
      this.root.classList.add('visible');
    }
  }

  hide(): void {
    if (!this.shown) return;
    this.shown = false;
    this.root.classList.remove('visible');
  }

  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }
}
