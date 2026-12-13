import type GUI from 'lil-gui';
import type Stats from 'stats-gl';
import type * as THREE from 'three';
import { devToolsAllowed } from './dev-tools';

/**
 * Ferramentas de debug: lil-gui (tunar valores) + stats-gl (FPS/CPU/GPU) e a linha de estado da Nagi
 * no canto. Começam escondidas (também em desenvolvimento); a tecla ` alterna.
 *
 * As duas bibliotecas só são baixadas quando as ferramentas estão liberadas (`devToolsAllowed`: dev ou
 * `?debug`), por `import()`: o jogador comum não as recebe no bundle. Sem elas, `gui` é um painel mudo
 * que aceita as mesmas chamadas (`addFolder`, `add(...).name(...).onChange(...)`) e não faz nada, para
 * o resto do jogo montar o painel sem perguntar se ele existe.
 */
export class Debug {
  private visible = false;
  private suppressed = false;

  private constructor(
    readonly gui: GUI,
    private readonly stats: Stats | null,
  ) {
    this.apply();
  }

  /** Com as ferramentas liberadas, carrega lil-gui e stats-gl; sem elas, o painel mudo. */
  static async create(renderer: THREE.WebGLRenderer, allowed = devToolsAllowed()): Promise<Debug> {
    if (!allowed) return new Debug(silentGui(), null);
    const [{ default: GUIClass }, { default: StatsClass }] = await Promise.all([import('lil-gui'), import('stats-gl')]);
    const stats = new StatsClass({ trackGPU: true, horizontal: false });
    document.body.appendChild(stats.dom);
    void stats.init(renderer);
    return new Debug(new GUIClass({ title: 'Debug' }), stats);
  }

  toggle(): boolean {
    this.visible = !this.visible;
    this.apply();
    return this.visible;
  }

  /** Esconde o painel sem desligá-lo (ex.: com o menu aberto); ao liberar, volta como estava. */
  setSuppressed(suppressed: boolean): void {
    this.suppressed = suppressed;
    this.apply();
  }

  get enabled(): boolean {
    return this.visible;
  }

  update(): void {
    this.stats?.update();
  }

  private apply(): void {
    const shown = this.visible && !this.suppressed;
    this.gui.show(shown);
    if (this.stats) this.stats.dom.style.display = shown ? '' : 'none';
  }
}

/**
 * Um GUI que engole tudo: qualquer propriedade é ele mesmo (uma função), qualquer chamada devolve ele
 * mesmo. `then` fica de fora para um `await` nele não esperar para sempre; listas (`children`,
 * `controllers`) iteram vazias.
 */
function silentGui(): GUI {
  const empty = function* (): Generator<never> {};
  const silent: object = new Proxy(function () {}, {
    get: (_target, key) => {
      if (key === 'then') return undefined;
      if (key === Symbol.iterator) return empty;
      if (key === Symbol.toPrimitive) return () => '';
      if (key === 'length') return 0;
      return silent;
    },
    apply: () => silent,
  });
  return silent as GUI;
}
