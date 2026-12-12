import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import type { TrainingSpot } from '../combat/training-yard';
import type { Level } from './level';

/**
 * Fase de teste da fase 1 (movimento): chão, escadas, rampas de várias
 * inclinações, plataformas, um túnel (testa a câmera) e caixas empurráveis.
 * Quando houver um .glb de fase, troque por LevelLoader.
 */
export class TestLevel implements Level {
  readonly root = new THREE.Group();
  readonly spawn = new THREE.Vector3(0, 0, 6);
  /** O pátio de treino, além do túnel: dois bonecos de palha e um giratório. */
  readonly training: TrainingSpot[] = [
    { kind: 'dummy', x: -6, y: 0, z: 26, yaw: 0 },
    { kind: 'dummy', x: -2.5, y: 0, z: 27, yaw: 0.3 },
    { kind: 'spinner', x: 4, y: 0, z: 26.5, yaw: 0 },
  ];
  private readonly dynamic: { mesh: THREE.Mesh; body: RAPIER.RigidBody }[] = [];

  constructor(private readonly physics: Physics) {
    const grid = new THREE.GridHelper(80, 80, 0x335533, 0x2a3a2a);
    grid.position.y = 0.01;
    this.root.add(grid);

    this.box([80, 1, 80], [0, -0.5, 0], 0x4a6b48); // chão

    // Escada: degraus de 0.25 m (sobe sozinho) …
    for (let i = 0; i < 8; i++) this.box([3, 0.25 * (i + 1), 0.6], [-8, 0.125 * (i + 1), -2 - i * 0.6], 0x9a8f7a);
    this.box([3, 2, 3], [-8, 1, -8.3], 0x9a8f7a);
    // … e um degrau de 0.6 m (alto demais: precisa pular)
    this.box([3, 0.6, 3], [-12, 0.3, -2], 0xb07a5a);

    // Rampas: 20° e 40° sobem; 55° é íngreme demais e escorrega
    this.ramp(20, [0, 0, -6], 0x8aa0b8);
    this.ramp(40, [4, 0, -6], 0x6f88a6);
    this.ramp(55, [8, 0, -6], 0xa65f5f);

    // Plataformas para pular
    this.box([2, 0.4, 2], [12, 1.0, 2], 0xc9b458);
    this.box([2, 0.4, 2], [15, 2.0, 4], 0xc9b458);
    this.box([2, 0.4, 2], [18, 3.0, 2], 0xc9b458);

    // Túnel baixo e paredes (teste de câmera atravessando parede)
    this.box([0.5, 3, 10], [-3, 1.5, 14], 0x7a7a8a);
    this.box([0.5, 3, 10], [1, 1.5, 14], 0x7a7a8a);
    this.box([4.5, 0.5, 10], [-1, 2.25, 14], 0x6a6a7a);
    this.box([12, 4, 0.5], [10, 2, 14], 0x7a7a8a);

    // Parque de escalada: muros de 1.6 m (pula em cima), 2.4 m e 3.0 m (pendura e sobe),
    // 3.6 m (alto demais por enquanto: precisa do gancho)
    [1.6, 2.4, 3.0, 3.6].forEach((h, i) => this.box([2, h, 3], [-18, h / 2, -9 + i * 4.5], 0x8a7a9a));
    // Muro comprido para andar de lado pendurada
    this.box([2, 2.6, 12], [-25, 1.3, -3], 0x7a6a8a);
    // Túnel baixo (1.25 m): só passa agachada
    this.box([0.5, 1.25, 6], [-19.75, 0.625, 13], 0x7a7a8a);
    this.box([0.5, 1.25, 6], [-16.25, 0.625, 13], 0x7a7a8a);
    this.box([4, 0.3, 6], [-18, 1.4, 13], 0x6a6a7a);

    // Caixas dinâmicas (o personagem empurra)
    for (let i = 0; i < 3; i++) this.crate([6 + i * 1.2, 0.5, 8]);

    this.addLights();
  }

  update(): void {}

  /** Sincroniza visuais de corpos dinâmicos (chamar após physics.step). */
  sync(): void {
    for (const { mesh, body } of this.dynamic) {
      const t = body.translation();
      const r = body.rotation();
      mesh.position.set(t.x, t.y, t.z);
      mesh.quaternion.set(r.x, r.y, r.z, r.w);
    }
  }

  private box(size: number[], pos: number[], color: number, quat = new THREE.Quaternion()): THREE.Mesh {
    const s = new THREE.Vector3().fromArray(size);
    const p = new THREE.Vector3().fromArray(pos);
    const mesh = new THREE.Mesh(
      new THREE.BoxGeometry(s.x, s.y, s.z),
      new THREE.MeshStandardMaterial({ color, roughness: 0.85 }),
    );
    mesh.position.copy(p);
    mesh.quaternion.copy(quat);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    this.root.add(mesh);
    this.physics.addFixedBox(s, p, quat);
    return mesh;
  }

  /** Rampa de `deg` graus subindo para -Z, com a base em `base`. */
  private ramp(deg: number, base: number[], color: number): void {
    const a = THREE.MathUtils.degToRad(deg);
    const len = 6;
    const thick = 0.3;
    const quat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), a);
    const rise = Math.sin(a) * len;
    const run = Math.cos(a) * len;
    const center = [base[0], base[1] + rise / 2 - Math.cos(a) * thick / 2, base[2] - run / 2];
    this.box([3, thick, len], center, color, quat);
    // Patamar no topo
    this.box([3, rise, 2], [base[0], rise / 2, base[2] - run - 1], color);
  }

  private crate(pos: number[]): void {
    const mesh = new THREE.Mesh(
      new THREE.BoxGeometry(1, 1, 1),
      new THREE.MeshStandardMaterial({ color: 0xa0703a, roughness: 0.9 }),
    );
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    this.root.add(mesh);
    const body = this.physics.world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic().setTranslation(pos[0], pos[1], pos[2]),
    );
    this.physics.world.createCollider(RAPIER.ColliderDesc.cuboid(0.5, 0.5, 0.5).setDensity(0.5), body);
    this.dynamic.push({ mesh, body });
  }

  private addLights(): void {
    this.root.add(new THREE.HemisphereLight(0xcfe6ff, 0x3a4a2a, 1.2));
    const sun = new THREE.DirectionalLight(0xfff1d6, 2.2);
    sun.position.set(15, 25, 10);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    const c = sun.shadow.camera;
    c.left = c.bottom = -30;
    c.right = c.top = 30;
    c.near = 1;
    c.far = 80;
    sun.shadow.bias = -0.0005;
    this.root.add(sun);
  }
}
