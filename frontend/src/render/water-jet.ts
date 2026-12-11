import * as THREE from 'three';

/** Quanto tempo (s) a água leva da boca do Mogu até o alvo, e a altura (m) do arco no meio. */
export const JET_FLIGHT = 0.5;
const ARC = 0.6;
/** Gotas na linha do jato, e o atraso (s) entre uma e a seguinte saírem da boca. */
const DROPS = 22;
const SPACING = 0.022;
/** Respingo no alvo: gotas que se abrem, e por quanto tempo (s). */
const SPRAY = 14;
const SPRAY_TIME = 0.45;

interface Jet {
  from: THREE.Vector3;
  to: THREE.Vector3;
  t: number;
  hit: boolean;
  onHit: () => void;
  spray: THREE.Vector3[];
}

/**
 * Os jatos d'água do Mogu: uma fila de gotas num arco, da boca dele até o alvo, e um respingo
 * quando chegam. Um ponto por gota, num só objeto para todos os jatos.
 */
export class WaterJets {
  readonly object: THREE.Points;
  private readonly positions: THREE.BufferAttribute;
  private readonly jets: Jet[] = [];
  private readonly max = 4;

  constructor() {
    const geometry = new THREE.BufferGeometry();
    this.positions = new THREE.BufferAttribute(new Float32Array(this.max * (DROPS + SPRAY) * 3), 3);
    geometry.setAttribute('position', this.positions);
    this.object = new THREE.Points(
      geometry,
      new THREE.PointsMaterial({ color: '#d8eef2', size: 0.09, sizeAttenuation: true, transparent: true, opacity: 0.85, depthWrite: false }),
    );
    this.object.name = 'water-jets';
    this.object.frustumCulled = false;
    this.object.renderOrder = 6;
    this.hideAll();
  }

  /** Solta um jato de `from` até `to`; `onHit` é chamado quando a água chega. */
  fire(from: THREE.Vector3, to: THREE.Vector3, onHit: () => void): void {
    if (this.jets.length >= this.max) this.jets.shift();
    const spray = Array.from({ length: SPRAY }, (_, i) => {
      const a = (i / SPRAY) * Math.PI * 2;
      return new THREE.Vector3(Math.cos(a) * (0.6 + (i % 3) * 0.25), 1 + (i % 4) * 0.4, Math.sin(a) * (0.6 + (i % 3) * 0.25));
    });
    this.jets.push({ from: from.clone(), to: to.clone(), t: 0, hit: false, onHit, spray });
  }

  /** Quantos jatos estão no ar ou respingando. */
  get active(): number {
    return this.jets.length;
  }

  update(frameDt: number): void {
    this.hideAll();
    const p = new THREE.Vector3();
    for (let j = this.jets.length - 1; j >= 0; j--) {
      const jet = this.jets[j];
      jet.t += frameDt;
      if (!jet.hit && jet.t >= JET_FLIGHT) {
        jet.hit = true;
        jet.onHit();
      }
      const base = j * (DROPS + SPRAY);
      for (let i = 0; i < DROPS; i++) {
        const s = (jet.t - i * SPACING) / JET_FLIGHT;
        if (s < 0 || s > 1) continue;
        p.lerpVectors(jet.from, jet.to, s);
        p.y += ARC * 4 * s * (1 - s);
        this.positions.setXYZ(base + i, p.x, p.y, p.z);
      }
      // O respingo começa quando a primeira gota chega e se abre caindo
      const since = jet.t - JET_FLIGHT;
      if (since > 0 && since < SPRAY_TIME) {
        for (let i = 0; i < SPRAY; i++) {
          const v = jet.spray[i];
          this.positions.setXYZ(base + DROPS + i, jet.to.x + v.x * since, jet.to.y + v.y * since - 4.9 * since * since, jet.to.z + v.z * since);
        }
      }
      if (jet.t > JET_FLIGHT + DROPS * SPACING + SPRAY_TIME) this.jets.splice(j, 1);
    }
    this.positions.needsUpdate = true;
  }

  dispose(): void {
    this.object.removeFromParent();
    this.object.geometry.dispose();
    (this.object.material as THREE.Material).dispose();
  }

  /** Gotas fora de uso ficam longe, debaixo do mundo. */
  private hideAll(): void {
    for (let i = 0; i < this.positions.count; i++) this.positions.setXYZ(i, 0, -999, 0);
  }
}
