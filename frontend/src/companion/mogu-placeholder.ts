import * as THREE from 'three';
import { palette } from '../data/palette';
import { toonMaterial } from '../render/toon-material';
import { toonMesh } from '../render/toon-mesh';

/**
 * Mogu provisório (~1 m, cabeça grande). A água no prato é visível e mostra a energia:
 * cheio = disco alto e brilhante; seco = prato opaco, sem água.
 */
export class MoguPlaceholder {
  readonly object = new THREE.Group();
  private readonly body = new THREE.Group();
  private readonly head = new THREE.Group();
  private readonly water: THREE.Mesh;
  private readonly dishMat: THREE.MeshToonMaterial;
  private dishLevel = 1;

  constructor() {
    const skin = toonMaterial(palette.moguSkin, { rim: 1 });
    const belly = toonMaterial(palette.moguBelly, { rim: 1 });
    const shell = toonMaterial(palette.moguShell, { rim: 1 });
    const beak = toonMaterial(palette.moguBeak, { rim: 1 });
    const white = toonMaterial(palette.foam, { rim: 0 });
    const dark = toonMaterial(palette.ink, { rim: 0 });
    this.dishMat = toonMaterial(palette.kawausoMask, { rim: 1 });
    const w = 0.02;

    this.object.add(this.body);
    const put = (parent: THREE.Object3D, m: THREE.Mesh, x: number, y: number, z: number) => {
      m.position.set(x, y, z);
      parent.add(m);
      return m;
    };

    // Corpo, barriga, casco
    put(this.body, toonMesh(new THREE.CapsuleGeometry(0.19, 0.2, 4, 12), skin, { outline: w }), 0, 0.36, 0);
    put(this.body, toonMesh(new THREE.SphereGeometry(0.15, 12, 10), belly, { outline: 0 }), 0, 0.34, 0.08).scale.set(1, 1.2, 0.6);
    put(this.body, toonMesh(new THREE.SphereGeometry(0.22, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), shell, { outline: w }), 0, 0.38, -0.08)
      .rotation.set(-Math.PI / 2, 0, 0);
    // Pernas e braços curtos
    for (const sx of [-1, 1]) {
      put(this.body, toonMesh(new THREE.CapsuleGeometry(0.06, 0.12, 4, 8), skin, { outline: w }), sx * 0.1, 0.1, 0.02);
      const arm = put(this.body, toonMesh(new THREE.CapsuleGeometry(0.045, 0.18, 4, 8), skin, { outline: w }), sx * 0.21, 0.4, 0.04);
      arm.rotation.z = sx * 0.5;
    }

    // Cabeça (1/3 da altura)
    this.head.position.set(0, 0.74, 0);
    this.body.add(this.head);
    put(this.head, toonMesh(new THREE.SphereGeometry(0.22, 16, 12), skin, { outline: w }), 0, 0, 0);
    const bk = put(this.head, toonMesh(new THREE.ConeGeometry(0.07, 0.14, 8), beak, { outline: w }), 0, -0.04, 0.24);
    bk.rotation.x = Math.PI / 2;
    bk.scale.set(1.3, 1, 0.6);
    for (const sx of [-1, 1]) {
      put(this.head, toonMesh(new THREE.SphereGeometry(0.06, 10, 8), white, { outline: 0.012 }), sx * 0.09, 0.05, 0.17);
      put(this.head, new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), dark), sx * 0.09, 0.05, 0.225);
    }
    // Prato e água
    const dish = put(this.head, toonMesh(new THREE.TorusGeometry(0.12, 0.03, 8, 20), this.dishMat, { outline: w }), 0, 0.19, -0.01);
    dish.rotation.x = Math.PI / 2;
    this.water = put(
      this.head,
      new THREE.Mesh(
        new THREE.CircleGeometry(0.115, 20).rotateX(-Math.PI / 2),
        toonMaterial(palette.dishWater, { rim: 0, emissive: palette.dishWater, emissiveIntensity: 0.35 }),
      ),
      0,
      0.2,
      -0.01,
    );
  }

  /** 0 = prato seco, 1 = cheio. */
  setDishLevel(v: number): void {
    this.dishLevel = THREE.MathUtils.clamp(v, 0, 1);
    this.water.visible = this.dishLevel > 0.02;
    this.water.scale.setScalar(0.55 + 0.45 * this.dishLevel);
    this.water.position.y = 0.17 + 0.035 * this.dishLevel;
    this.dishMat.color.set(this.dishLevel > 0.02 ? palette.kawausoMask : '#8A8070');
  }

  get level(): number {
    return this.dishLevel;
  }

  update(time: number): void {
    // Respiração, balanço e olhar curioso
    this.body.position.y = Math.abs(Math.sin(time * 2.2)) * 0.025;
    this.head.rotation.y = Math.sin(time * 0.7) * 0.35;
    this.head.rotation.z = Math.sin(time * 1.1) * 0.08;
  }
}
