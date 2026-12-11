import GUI from 'lil-gui';
import Stats from 'stats-gl';
import type * as THREE from 'three';

/** Ferramentas de debug: lil-gui (tunar valores) + stats-gl (FPS/CPU/GPU). Tecla ` alterna. */
export class Debug {
  readonly gui = new GUI({ title: 'Debug' });
  readonly stats = new Stats({ trackGPU: true, horizontal: false });
  private visible = import.meta.env.DEV;

  constructor(renderer: THREE.WebGLRenderer) {
    document.body.appendChild(this.stats.dom);
    void this.stats.init(renderer);
    this.apply();
  }

  toggle(): boolean {
    this.visible = !this.visible;
    this.apply();
    return this.visible;
  }

  get enabled(): boolean {
    return this.visible;
  }

  update(): void {
    this.stats.update();
  }

  private apply(): void {
    this.gui.show(this.visible);
    this.stats.dom.style.display = this.visible ? '' : 'none';
  }
}
