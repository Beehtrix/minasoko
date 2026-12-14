import './boss-bar.css';

/**
 * A barra do chefe (o Abade, enemies/boss-director.ts): na base da tela, acima da legenda, o nome
 * em pincel e uma pincelada comprida de tinta vermelha, no estilo das pinceladas da vida da Nagi
 * (ui/health-strokes.ts). A tinta que sai deixa um rastro claro que acompanha devagar; dois traços
 * marcam as fases (nos limites de `abbotConfig.phases`). Com o véu d'água, a tinta fica coberta por uma lâmina d'água.
 * Só aparece durante a luta.
 */
export class BossBar {
  private readonly root = document.createElement('div');
  private readonly name = document.createElement('p');
  private readonly track = document.createElement('div');
  private hp = -1;
  private max = -1;

  constructor(ui: HTMLElement, marks: readonly number[] = [2 / 3, 1 / 3]) {
    this.root.className = 'boss';
    this.root.setAttribute('role', 'img');
    this.name.className = 'boss-name';
    this.track.className = 'boss-track';
    const part = (cls: string): HTMLElement => {
      const el = document.createElement('span');
      el.className = cls;
      return el;
    };
    this.track.append(part('boss-ghost'), part('boss-lag'), part('boss-ink'));
    for (const at of marks) {
      const mark = part('boss-mark');
      mark.style.left = `${(at * 100).toFixed(2)}%`;
      this.track.append(mark);
    }
    this.root.append(this.name, this.track);
    ui.append(this.root);
  }

  /** Todo quadro. `hp` null esconde (fora da luta). */
  update(name: string, hp: number | null, max: number, veiled = false): void {
    if (hp === null) {
      this.root.classList.remove('visible');
      this.hp = -1;
      return;
    }
    if (this.name.textContent !== name) this.name.textContent = name;
    this.root.classList.add('visible');
    this.root.classList.toggle('veiled', veiled);
    if (hp === this.hp && max === this.max) return;
    if (this.hp >= 0 && hp < this.hp) {
      this.root.classList.remove('hit');
      void this.root.offsetWidth; // reinicia a animação
      this.root.classList.add('hit');
    }
    this.hp = hp;
    this.max = max;
    const gone = `${(100 * (1 - Math.max(0, hp) / Math.max(1, max))).toFixed(2)}%`;
    this.root.style.setProperty('--gone', gone);
    this.root.style.setProperty('--lag', gone);
    this.root.setAttribute('aria-label', `${name}: ${Math.round((100 * hp) / Math.max(1, max))}% da vida`);
  }

  /**
   * Some junto com o resto do HUD (pausa, mapa, bolsa, conversa, capítulo, viagem): o `update`
   * não roda com o jogo parado, então quem esconde é o mesmo `enterMode` do main.
   */
  setVisible(on: boolean): void {
    this.root.hidden = !on;
  }

  dispose(): void {
    this.root.remove();
  }
}
