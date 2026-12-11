import * as THREE from 'three';

/** Áudio via Web Audio do Three: sons 2D (UI/música) e posicionais (mundo). */
export class Audio {
  readonly listener = new THREE.AudioListener();
  private readonly loader = new THREE.AudioLoader();
  private readonly buffers = new Map<string, Promise<AudioBuffer>>();

  constructor(camera: THREE.Camera) {
    camera.add(this.listener);
    // Navegadores só liberam áudio após um gesto do usuário
    const unlock = () => {
      void this.listener.context.resume();
      window.removeEventListener('pointerdown', unlock);
      window.removeEventListener('keydown', unlock);
    };
    window.addEventListener('pointerdown', unlock);
    window.addEventListener('keydown', unlock);
  }

  load(url: string): Promise<AudioBuffer> {
    let p = this.buffers.get(url);
    if (!p) {
      p = this.loader.loadAsync(url);
      this.buffers.set(url, p);
    }
    return p;
  }

  async play2D(url: string, volume = 1): Promise<THREE.Audio> {
    const sound = new THREE.Audio(this.listener);
    sound.setBuffer(await this.load(url)).setVolume(volume).play();
    return sound;
  }

  async playAt(url: string, parent: THREE.Object3D, volume = 1, refDistance = 4): Promise<THREE.PositionalAudio> {
    const sound = new THREE.PositionalAudio(this.listener);
    sound.setBuffer(await this.load(url)).setRefDistance(refDistance).setVolume(volume);
    parent.add(sound);
    const onEnded = sound.onEnded.bind(sound);
    sound.onEnded = () => {
      onEnded();
      parent.remove(sound);
    };
    sound.play();
    return sound;
  }
}
