import * as THREE from 'three';
import { palette } from '../data/palette';
import { toonMaterial } from '../render/toon-material';
import { toonMesh } from '../render/toon-mesh';

/** Kawauso provisório: ninja do daimyo, silhueta baixa e curvada, máscara de lontra. */
export function createKawauso(): THREE.Group {
  const g = new THREE.Group();
  const fur = toonMaterial(palette.kawausoFur, { rim: 1 });
  const mask = toonMaterial(palette.kawausoMask, { rim: 1 });
  const red = toonMaterial(palette.danger, { rim: 0.5 });
  const w = 0.022;

  const body = toonMesh(new THREE.CapsuleGeometry(0.2, 0.45, 4, 12), fur, { outline: w });
  body.position.set(0, 0.75, 0.08);
  body.rotation.x = 0.45; // curvado para frente
  g.add(body);
  for (const sx of [-1, 1]) {
    const leg = toonMesh(new THREE.CapsuleGeometry(0.08, 0.38, 4, 8), fur, { outline: w });
    leg.position.set(sx * 0.12, 0.27, -0.02);
    leg.rotation.x = -0.25;
    g.add(leg);
    const arm = toonMesh(new THREE.CapsuleGeometry(0.06, 0.4, 4, 8), fur, { outline: w });
    arm.position.set(sx * 0.27, 0.72, 0.22);
    arm.rotation.x = -0.6;
    g.add(arm);
  }
  const head = new THREE.Group();
  head.position.set(0, 1.18, 0.32);
  g.add(head);
  head.add(toonMesh(new THREE.SphereGeometry(0.16, 14, 10), fur, { outline: w }));
  const m = toonMesh(new THREE.SphereGeometry(0.15, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), mask, { outline: w });
  m.rotation.x = Math.PI / 2;
  m.position.z = 0.04;
  m.scale.set(1, 1.2, 1);
  head.add(m);
  const snout = toonMesh(new THREE.SphereGeometry(0.07, 10, 8), mask, { outline: 0.015 });
  snout.position.set(0, -0.04, 0.17);
  head.add(snout);
  for (const sx of [-1, 1]) {
    const ear = toonMesh(new THREE.SphereGeometry(0.045, 8, 6), fur, { outline: 0.012 });
    ear.position.set(sx * 0.12, 0.12, -0.02);
    head.add(ear);
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.1, 0.02), red);
    stripe.position.set(sx * 0.07, 0.02, 0.165);
    stripe.rotation.z = sx * 0.4;
    head.add(stripe);
  }
  return g;
}

/** Afogado provisório (yokai): pálido, sempre pingando, o único com luz fria. */
export class DrownedPlaceholder {
  readonly object = new THREE.Group();
  private readonly drops: { mesh: THREE.Mesh; speed: number; x: number; z: number; top: number }[] = [];
  private readonly light: THREE.PointLight;

  constructor() {
    const pale = toonMaterial(palette.drowned, {
      rim: 1,
      emissive: palette.drownedGlow,
      emissiveIntensity: 0.25,
    });
    const hair = toonMaterial(palette.ink, { rim: 0.6 });
    const glow = new THREE.MeshBasicMaterial({ color: palette.drownedGlow });
    const w = 0.022;

    const body = toonMesh(new THREE.CapsuleGeometry(0.17, 1.2, 4, 12), pale, { outline: w });
    body.position.y = 0.6;
    this.object.add(body);
    const head = toonMesh(new THREE.SphereGeometry(0.15, 14, 10), pale, { outline: w });
    head.position.y = 1.5;
    this.object.add(head);
    const hairMesh = toonMesh(new THREE.ConeGeometry(0.2, 0.9, 10, 1, true), hair, { outline: w });
    hairMesh.position.set(0, 1.2, -0.03);
    this.object.add(hairMesh);
    for (const sx of [-1, 1]) {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 6), glow);
      eye.position.set(sx * 0.05, 1.52, 0.135);
      this.object.add(eye);
      const arm = toonMesh(new THREE.CapsuleGeometry(0.05, 0.7, 4, 8), pale, { outline: w });
      arm.position.set(sx * 0.22, 0.95, 0.05);
      arm.rotation.z = sx * 0.08;
      this.object.add(arm);
    }

    this.light = new THREE.PointLight(palette.drownedGlow, 4, 6, 1.6);
    this.light.position.set(0, 1.3, 0.3);
    this.object.add(this.light);

    const dropMat = new THREE.MeshBasicMaterial({ color: palette.drownedGlow });
    for (let i = 0; i < 8; i++) {
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(0.018, 6, 4), dropMat);
      const top = 0.7 + Math.random() * 0.8;
      const x = (Math.random() - 0.5) * 0.5;
      const z = (Math.random() - 0.5) * 0.3;
      mesh.position.set(x, top - Math.random() * top, z);
      this.object.add(mesh);
      this.drops.push({ mesh, speed: 0.8 + Math.random() * 0.8, x, z, top });
    }
  }

  update(frameDt: number, time: number): void {
    this.object.rotation.z = Math.sin(time * 0.6) * 0.03;
    this.light.intensity = 3.5 + Math.sin(time * 3.1) * 0.6;
    for (const d of this.drops) {
      d.mesh.position.y -= d.speed * frameDt;
      if (d.mesh.position.y < 0) d.mesh.position.set(d.x, d.top, d.z);
    }
  }
}
