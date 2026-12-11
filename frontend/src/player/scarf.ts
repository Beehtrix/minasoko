import * as THREE from 'three';
import { noise } from '../core/noise';
import { retroMaterial } from '../render/retro-material';

const POINTS = 9;
const SEGMENT = 0.13;
const GRAVITY = new THREE.Vector3(0, -3.5, 0);
/** Mesmo laranja da gola pintada na textura do modelo. */
const SCARF_COLOR = '#e8842f';

/**
 * Lenço da Nagi: corrente com inércia (Verlet) desenhada como fita.
 * O vento é um campo de Perlin noise no espaço e no tempo, então rajadas variam de verdade.
 * Fica em espaço de mundo: adicione `mesh` à cena, não ao personagem.
 */
export class Scarf {
  readonly mesh: THREE.Mesh;
  private readonly points: THREE.Vector3[] = [];
  private readonly prev: THREE.Vector3[] = [];
  private initialized = false;
  private readonly root = new THREE.Vector3();
  private readonly side = new THREE.Vector3();
  private readonly wind = new THREE.Vector3();
  private readonly tmp = new THREE.Vector3();

  constructor(private readonly anchor: THREE.Object3D) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(POINTS * 2 * 3), 3));
    const index: number[] = [];
    for (let i = 0; i < POINTS - 1; i++) {
      const a = i * 2;
      index.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
    }
    geo.setIndex(index);
    this.mesh = new THREE.Mesh(geo, retroMaterial({ color: SCARF_COLOR, side: THREE.DoubleSide }));
    this.mesh.castShadow = true;
    this.mesh.frustumCulled = false;
    for (let i = 0; i < POINTS; i++) {
      this.points.push(new THREE.Vector3());
      this.prev.push(new THREE.Vector3());
    }
  }

  /** Chamar depois que o personagem foi posicionado e animado no frame. */
  update(frameDt: number, time: number): void {
    const dt = Math.min(frameDt, 1 / 30);
    this.anchor.updateWorldMatrix(true, false);
    this.anchor.getWorldPosition(this.root);

    if (!this.initialized) {
      const back = this.tmp.set(0, 0, -1).transformDirection(this.anchor.matrixWorld);
      this.points.forEach((p, i) => p.copy(this.root).addScaledVector(back, i * SEGMENT));
      this.prev.forEach((p, i) => p.copy(this.points[i]));
      this.initialized = true;
    }

    // Vento: direção e força variam com Perlin (rajadas)
    const gust = 0.5 + 0.5 * noise.noise1(time * 0.35);
    const angle = noise.noise1(time * 0.08 + 40) * Math.PI;
    this.wind.set(Math.cos(angle), 0.25, Math.sin(angle)).multiplyScalar(0.8 + 2.4 * gust);

    this.points[0].copy(this.root);
    for (let i = 1; i < POINTS; i++) {
      const p = this.points[i];
      // Turbulência local: cada ponto do lenço sente o vento um pouco diferente
      const flutter = noise.noise3(p.x * 2, p.y * 2 + i * 0.3, time * 2.2) * 1.5;
      this.tmp.subVectors(p, this.prev[i]).multiplyScalar(0.9);
      this.prev[i].copy(p);
      p.add(this.tmp)
        .addScaledVector(this.wind, dt * dt)
        .addScaledVector(GRAVITY, dt * dt)
        .add(this.side.set(0, flutter * dt * dt, 0));
    }
    // Restrição de comprimento
    for (let k = 0; k < 3; k++) {
      for (let i = 1; i < POINTS; i++) {
        const a = this.points[i - 1];
        const b = this.points[i];
        this.tmp.subVectors(b, a);
        const len = this.tmp.length() || 1e-4;
        b.copy(a).addScaledVector(this.tmp, SEGMENT / len);
      }
    }

    // Fita afinando na ponta
    const pos = this.mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < POINTS; i++) {
      const p = this.points[i];
      const next = this.points[Math.min(i + 1, POINTS - 1)];
      const before = this.points[Math.max(i - 1, 0)];
      this.side.subVectors(next, before).cross(THREE.Object3D.DEFAULT_UP).normalize();
      if (this.side.lengthSq() < 1e-6) this.side.set(1, 0, 0);
      const half = 0.06 * (1 - (i / POINTS) * 0.5);
      pos.setXYZ(i * 2, p.x + this.side.x * half, p.y + this.side.y * half, p.z + this.side.z * half);
      pos.setXYZ(i * 2 + 1, p.x - this.side.x * half, p.y - this.side.y * half, p.z - this.side.z * half);
    }
    pos.needsUpdate = true;
    this.mesh.geometry.computeVertexNormals();
  }
}
