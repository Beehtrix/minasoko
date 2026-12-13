import * as THREE from 'three';

/**
 * Os canais de som, cada um com o seu volume no menu: a música, os efeitos (a Nagi, os golpes, a
 * interface), o ambiente (água, vento, bichos, o trabalho dos aldeões) e as vozes (o Mogu, as letras
 * das conversas, os gritos dos aldeões).
 */
export const AUDIO_CHANNELS = ['music', 'sfx', 'ambience', 'voice'] as const;
export type AudioChannel = (typeof AUDIO_CHANNELS)[number];

/** Os volumes do menu de configurações, de 0 a 1: o geral e um por canal. */
export type AudioVolumes = { master: number } & Record<AudioChannel, number>;

/** Um volume lido do menu ou do disco, já entre 0 e 1 (lixo vira 1, o volume cheio). */
export function clampVolume(v: number): number {
  return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 1;
}

/** O ganho de cada canal e o geral, já limpos: o que vai para os nós de ganho. */
export function channelLevels(v: AudioVolumes): AudioVolumes {
  return {
    master: clampVolume(v.master),
    music: clampVolume(v.music),
    sfx: clampVolume(v.sfx),
    ambience: clampVolume(v.ambience),
    voice: clampVolume(v.voice),
  };
}

/**
 * O áudio do jogo, todo sintetizado com Web Audio (nenhum arquivo): um ganho por canal, ligado ao
 * ouvinte do Three (o volume geral). Quem toca liga os próprios nós em `channelInput(canal)`.
 */
export class Audio {
  readonly listener = new THREE.AudioListener();

  /** Um ganho por canal, para os sons sintetizados obedecerem aos volumes do jogador. */
  private readonly channelGain: Record<AudioChannel, GainNode>;

  constructor(camera: THREE.Camera) {
    camera.add(this.listener);
    const make = (): GainNode => {
      const gain = this.listener.context.createGain();
      gain.connect(this.listener.getInput());
      return gain;
    };
    this.channelGain = { music: make(), sfx: make(), ambience: make(), voice: make() };
    // Navegadores só liberam áudio após um gesto do usuário. Fica escutando sempre: o sistema pode
    // suspender o áudio de novo depois (iOS, fone desligado), e o próximo gesto o traz de volta
    const ctx = this.listener.context;
    const unlock = (): void => {
      if (ctx.state !== 'running' && !document.hidden) void ctx.resume();
    };
    window.addEventListener('pointerdown', unlock);
    window.addEventListener('keydown', unlock);
    // Com a aba escondida o jogo pausa, e o som também: a música do menu e o ambiente não tocam
    // para ninguém. Volta sozinho se estava tocando.
    let wasRunning = false;
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        wasRunning = ctx.state === 'running';
        if (wasRunning) void ctx.suspend();
      } else if (wasRunning) {
        void ctx.resume();
      }
    });
  }

  /** Volumes do menu de configurações, de 0 a 1. Valem na hora, também para o que já está tocando. */
  setVolumes(volumes: AudioVolumes): void {
    const v = channelLevels(volumes);
    this.listener.setMasterVolume(v.master);
    for (const channel of AUDIO_CHANNELS) this.channelGain[channel].gain.value = v[channel];
  }

  get context(): AudioContext {
    return this.listener.context;
  }

  /** Onde ligar um som feito à mão com Web Audio para ele sair pelo canal, já com os volumes. */
  channelInput(channel: AudioChannel): AudioNode {
    return this.channelGain[channel];
  }
}
