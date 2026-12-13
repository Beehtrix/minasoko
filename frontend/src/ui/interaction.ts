import './interaction.css';
import * as THREE from 'three';

/**
 * O que o botão de interagir faz agora, e o aviso na tela em cima de quem (ou do quê) vai receber.
 * Uma coisa só por vez: a mais perto dela (e à frente) entre subir no Mogu nadando ao lado, acender
 * a lanterna apagada e o aldeão (dar o item escolhido na barra, se ele aceita, ou cumprimentar; com
 * quem tem nome e conversa, como a Tsubame, conversar).
 * Sem nada disso, a reverência ao Mogu; sem ele por perto, o botão chama o Mogu.
 */
export type InteractionKind = 'mount' | 'kindle' | 'ring' | 'open' | 'use' | 'talk' | 'give' | 'greet' | 'bow';

export const INTERACTION_LABELS: Record<InteractionKind, string> = {
  mount: 'Subir no Mogu',
  kindle: 'Acender',
  ring: 'Tocar o sino',
  open: 'Abrir o baú',
  // O das coisas dos mapas (world/map-features.ts): portas, sinos de comporta, baús do templo. O
  // texto vem de cada uma (`label`)
  use: 'Usar',
  talk: 'Conversar',
  give: 'Dar item',
  greet: 'Cumprimentar',
  bow: 'Reverência',
};

/** O que está ao alcance dela agora: a que distância (`interactionReach`), ou null se não está. */
export type InteractionOptions = Record<InteractionKind, number | null>;

/** No empate, esta ordem decide. A reverência fica de fora: é o que sobra (ver `chooseInteraction`). */
const ORDER: InteractionKind[] = ['mount', 'kindle', 'ring', 'open', 'use', 'talk', 'give', 'greet'];
/** O que está atrás dela conta como se estivesse isto (m) mais longe. */
const BEHIND = 1.5;

/** A distância que vale para escolher: a do chão, e um tanto a mais se estiver atrás dela. */
export function interactionReach(from: { x: number; z: number }, facing: number, to: { x: number; z: number }): number {
  const dx = to.x - from.x;
  const dz = to.z - from.z;
  const d = Math.hypot(dx, dz);
  const ahead = d > 1e-6 ? (dx * Math.sin(facing) + dz * Math.cos(facing)) / d : 1;
  return d + (ahead < -0.2 ? BEHIND : 0);
}

/**
 * A interação que vale agora, ou null: a mais perto. Conversar, dar e cumprimentar são o mesmo
 * aldeão (quem tem conversa conversa; com o item que ele aceita na barra, é dar). A reverência só quando não há outra: o Mogu está quase
 * sempre colado nela, e não pode esconder o aldeão ou a lanterna.
 */
export function chooseInteraction(o: InteractionOptions): InteractionKind | null {
  let best: InteractionKind | null = null;
  let bestReach = Infinity;
  for (const kind of ORDER) {
    const reach = o[kind];
    if (reach === null || (kind === 'greet' && (o.give !== null || o.talk !== null)) || (kind === 'give' && o.talk !== null)) continue;
    if (reach < bestReach - 1e-6) [best, bestReach] = [kind, reach];
  }
  return best ?? (o.bow !== null ? 'bow' : null);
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
