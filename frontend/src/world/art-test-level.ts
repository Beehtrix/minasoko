import * as THREE from 'three';
import type GUI from 'lil-gui';
import type { Physics } from '../core/physics';
import { palette } from '../data/palette';
import { toonMaterial } from '../render/toon-material';
import { toonMesh } from '../render/toon-mesh';
import { outlineUniforms, setOutlinesVisible } from '../render/ink-outline';
import { toonUniforms } from '../render/toon-material';
import { Sky } from '../render/sky';
import { Water } from '../render/water';
import { MoguPlaceholder } from '../companion/mogu-placeholder';
import { DrownedPlaceholder, createKawauso } from '../enemies/enemy-placeholders';
import type { Level } from './level';

const WATER = 0;
const SEABED = -1.6;
const DECK = 1.6; // topo dos decks
const TIDE_MARK = 0.75; // até onde a maré alta chega

type Mood = 'noite' | 'crepúsculo';

interface Lantern {
  light: THREE.PointLight;
  paper: THREE.MeshToonMaterial;
  phase: number;
}

/**
 * Cena de teste da direção de arte: um pedaço da Vila das Palafitas à noite.
 * Abrir com ?scene=art
 */
export class ArtTestLevel implements Level {
  readonly root = new THREE.Group();
  readonly spawn = new THREE.Vector3(-1, DECK, 2);
  readonly mogu = new MoguPlaceholder();

  private readonly sky: Sky;
  private readonly water = new Water(160, WATER);
  private readonly drowned = new DrownedPlaceholder();
  private readonly lanterns: Lantern[] = [];
  private readonly hemi: THREE.HemisphereLight;
  private readonly moon: THREE.DirectionalLight;
  private readonly fog: THREE.FogExp2;
  private readonly settings = { mood: 'noite' as Mood, lanternIntensity: 3.5, outlines: true, dish: 1 };

  private readonly mat = {
    deck: toonMaterial(palette.deck),
    woodDry: toonMaterial(palette.woodDry),
    woodWet: toonMaterial(palette.woodWet),
    tide: toonMaterial(palette.mist),
    shoji: toonMaterial(palette.shoji, { emissive: palette.lanternLight, emissiveIntensity: 0.55 }),
    thatch: toonMaterial(palette.reed),
    torii: toonMaterial(palette.danger, { rim: 0.6 }),
    toriiTop: toonMaterial(palette.ink, { rim: 0.6 }),
    stone: toonMaterial(palette.stone),
    seabed: toonMaterial(palette.seabed, { rim: 0 }),
    moss: toonMaterial(palette.moss),
  };

  constructor(
    private readonly physics: Physics,
    scene: THREE.Scene,
  ) {
    // Ambiente
    const moonDir = new THREE.Vector3(-0.5, 0.45, -0.75).normalize();
    this.sky = new Sky(moonDir);
    scene.add(this.sky.object);
    this.fog = new THREE.FogExp2('#2E3358', 0.028);
    scene.fog = this.fog;
    scene.background = null;

    // Lua (luz principal, fria) e ambiente índigo (tinge as sombras)
    this.hemi = new THREE.HemisphereLight(palette.nightSky, palette.waterDeep, 2.2);
    this.root.add(this.hemi);
    this.moon = new THREE.DirectionalLight(palette.moonlight, 1.6);
    this.moon.position.copy(moonDir).multiplyScalar(40);
    this.moon.castShadow = true;
    this.moon.shadow.mapSize.set(2048, 2048);
    const c = this.moon.shadow.camera;
    c.left = c.bottom = -25;
    c.right = c.top = 25;
    c.near = 1;
    c.far = 100;
    this.moon.shadow.bias = -0.0006;
    this.moon.shadow.normalBias = 0.02;
    this.root.add(this.moon);

    this.root.add(this.water.object);
    this.box([160, 1, 160], [0, SEABED - 0.5, 0], this.mat.seabed, 0, true);
    // Bancos de lama mais rasos (aparecem através da água)
    this.box([6, 1, 5], [-7, SEABED + 0.4, 9], this.mat.moss, 0, true);
    this.box([5, 1, 4], [9, SEABED + 0.5, 6], this.mat.moss, 0, true);

    // Casas sobre palafitas e passarelas
    this.house(0, 0, 7, 6, 4.4, 3, true);
    this.house(11, -4, 6, 6, 3.6, 3, false);
    this.house(-10, -5, 6, 6, 3.6, 3, false);
    this.walkway([3.5, -2], [8, -2], 1.3);
    this.walkway([-7, -2.5], [-3.5, -2.5], 1.3);
    this.walkway([1.5, 3], [1.5, 8], 1.5); // cais
    // Degraus do cais descendo para a água
    for (let i = 0; i < 4; i++) this.box([1.5, 0.3, 0.6], [1.5, DECK - 0.45 - i * 0.4, 8.3 + i * 0.6], this.mat.deck, 0.02, true);

    // Lanternas: beirais, passarela, ponta do cais
    this.lantern(-2.0, DECK + 1.75, 0.75, true);
    this.lantern(2.0, DECK + 1.75, 0.75, true);
    this.lantern(11, DECK + 1.75, -3.45, true);
    this.lantern(-10, DECK + 1.75, -4.45, true);
    this.lanternPost(5.75, -1.3);
    this.lanternPost(2.4, 7.7);

    // Torii meio afundado e lanternas de pedra (tōrō) com só o topo de fora
    this.torii(1.5, 13);
    this.toro(-4.5, 7.5, false);
    this.toro(6.5, 10, true);
    this.toro(-8, 13, false);

    // Juncos
    this.reeds(-6, 5, 40);
    this.reeds(7.5, 4, 30);
    this.reeds(-2, 15, 35);
    this.reeds(11, 9, 30);

    // Personagens
    this.mogu.object.position.set(1.4, DECK, 2.2);
    this.mogu.object.rotation.y = -0.4;
    this.root.add(this.mogu.object);

    const kawauso = createKawauso();
    kawauso.position.set(9.2, DECK, -1.6);
    kawauso.rotation.y = -2.2;
    this.root.add(kawauso);

    this.drowned.object.position.set(-3.5, WATER - 0.75, 10);
    this.drowned.object.rotation.y = Math.PI * 0.9;
    this.root.add(this.drowned.object);
    this.water.addFoam(-3.5, 10, 0.3);

    this.applyMood('noite');
  }

  sync(): void {}

  update(frameDt: number, time: number, camera: THREE.Camera): void {
    this.sky.follow(camera);
    this.water.update(time, camera);
    this.mogu.update(time);
    this.drowned.update(frameDt, time);
    for (const l of this.lanterns) {
      const flicker = 1 + Math.sin(time * 9 + l.phase) * 0.05 + Math.sin(time * 23 + l.phase * 2) * 0.04;
      l.light.intensity = this.settings.lanternIntensity * flicker;
      l.paper.emissiveIntensity = 1.1 * flicker;
    }
  }

  addDebug(gui: GUI): void {
    const f = gui.addFolder('Arte');
    f.add(this.settings, 'mood', ['noite', 'crepúsculo']).name('Hora').onChange((m: Mood) => this.applyMood(m));
    f.add(this.settings, 'outlines').name('Contorno').onChange((v: boolean) => setOutlinesVisible(v));
    f.add(outlineUniforms.uScale, 'value', 0, 3).name('Espessura contorno');
    f.add(toonUniforms.uRimStrength, 'value', 0, 1.5).name('Brilho de borda');
    f.add(this.settings, 'lanternIntensity', 0, 20).name('Lanternas');
    f.add(this.moon, 'intensity', 0, 4).name('Lua');
    f.add(this.hemi, 'intensity', 0, 5).name('Ambiente índigo');
    f.add(this.fog, 'density', 0, 0.08).name('Névoa');
    f.add(this.settings, 'dish', 0, 1).name('Prato do Mogu').onChange((v: number) => this.mogu.setDishLevel(v));
  }

  private applyMood(mood: Mood): void {
    const u = this.sky.uniforms;
    if (mood === 'noite') {
      u.uTop.value.set('#0E1130');
      u.uMid.value.set(palette.nightSky);
      u.uHorizon.value.set('#2E3358');
      u.uGlowStrength.value = 0.22;
      this.fog.color.set('#2E3358');
      this.moon.color.set(palette.moonlight);
      this.moon.intensity = 1.6;
      this.hemi.intensity = 2.2;
      this.sky.moon.visible = true;
    } else {
      u.uTop.value.set('#2A2A5A');
      u.uMid.value.set('#6A5A86');
      u.uHorizon.value.set('#B0707A');
      u.uGlowStrength.value = 0.9;
      this.fog.color.set('#8A6A80');
      this.moon.color.set('#F2B58A');
      this.moon.intensity = 2.2;
      this.hemi.intensity = 2.8;
      this.sky.moon.visible = false;
    }
  }

  // ---------- construção ----------

  private box(
    size: number[],
    pos: number[],
    material: THREE.Material,
    outline = 0.03,
    collide = false,
  ): THREE.Mesh {
    const mesh = toonMesh(new THREE.BoxGeometry(size[0], size[1], size[2]), material, { outline });
    mesh.position.set(pos[0], pos[1], pos[2]);
    this.root.add(mesh);
    if (collide) {
      this.physics.addFixedBox(new THREE.Vector3(size[0], size[1], size[2]), new THREE.Vector3(pos[0], pos[1], pos[2]));
    }
    return mesh;
  }

  /** Estaca com parte molhada, marca da maré e parte seca. */
  private pole(x: number, z: number, top: number, r = 0.12): void {
    const wetH = TIDE_MARK - SEABED;
    const wet = toonMesh(new THREE.CylinderGeometry(r, r * 1.1, wetH, 8), this.mat.woodWet, { outline: 0.02 });
    wet.position.set(x, SEABED + wetH / 2, z);
    const mark = toonMesh(new THREE.CylinderGeometry(r * 1.06, r * 1.06, 0.06, 8), this.mat.tide, { outline: 0 });
    mark.position.set(x, TIDE_MARK, z);
    const dryH = top - TIDE_MARK;
    const dry = toonMesh(new THREE.CylinderGeometry(r, r, dryH, 8), this.mat.woodDry, { outline: 0.02 });
    dry.position.set(x, TIDE_MARK + dryH / 2, z);
    this.root.add(wet, mark, dry);
    this.physics.addFixedBox(new THREE.Vector3(r * 2, top - SEABED, r * 2), new THREE.Vector3(x, (top + SEABED) / 2, z));
    this.water.addFoam(x, z, r + 0.05);
  }

  private house(cx: number, cz: number, deckW: number, deckD: number, w: number, d: number, frontLit: boolean): void {
    // Deck e estacas
    this.box([deckW, 0.2, deckD], [cx, DECK - 0.1, cz], this.mat.deck, 0.03, true);
    for (const fx of [-0.45, 0, 0.45]) {
      for (const fz of [-0.45, 0.45]) this.pole(cx + fx * deckW, cz + fz * deckD, DECK - 0.2);
    }
    // Corpo da casa (fundo do deck)
    const bz = cz - deckD / 2 + d / 2 + 0.3;
    const h = 2.1;
    this.box([w, h, d], [cx, DECK + h / 2, bz], this.mat.woodDry, 0.03, true);
    // Painéis shoji iluminados por dentro, na frente
    const panels = Math.round(w / 1.1);
    const pw = (w - 0.3) / panels;
    for (let i = 0; i < panels; i++) {
      const px = cx - w / 2 + 0.15 + pw * (i + 0.5);
      this.box([pw - 0.12, 1.4, 0.06], [px, DECK + 0.95, bz + d / 2 + 0.02], frontLit || i % 2 ? this.mat.shoji : this.mat.woodDry, 0);
    }
    // Telhado de palha (pirâmide de 4 lados)
    const roof = toonMesh(new THREE.ConeGeometry(1, 1.5, 4).rotateY(Math.PI / 4), this.mat.thatch, { outline: 0.035 });
    roof.scale.set((w + 1.2) / Math.SQRT2, 1, (d + 1.2) / Math.SQRT2);
    roof.position.set(cx, DECK + h + 0.75, bz);
    this.root.add(roof);
  }

  private walkway(a: number[], b: number[], width: number): void {
    const dx = b[0] - a[0];
    const dz = b[1] - a[1];
    const len = Math.hypot(dx, dz);
    const alongX = Math.abs(dx) > Math.abs(dz);
    const size = alongX ? [len, 0.15, width] : [width, 0.15, len];
    const cx = (a[0] + b[0]) / 2;
    const cz = (a[1] + b[1]) / 2;
    this.box(size, [cx, DECK - 0.08, cz], this.mat.deck, 0.025, true);
    // Estacas a cada ~2 m
    const n = Math.max(1, Math.floor(len / 2));
    for (let i = 1; i <= n; i++) {
      const t = i / (n + 1);
      const px = a[0] + dx * t;
      const pz = a[1] + dz * t;
      const off = width / 2 - 0.1;
      if (alongX) {
        this.pole(px, pz - off, DECK - 0.15, 0.09);
        this.pole(px, pz + off, DECK - 0.15, 0.09);
      } else {
        this.pole(px - off, pz, DECK - 0.15, 0.09);
        this.pole(px + off, pz, DECK - 0.15, 0.09);
      }
    }
  }

  private lantern(x: number, y: number, z: number, hanging: boolean): void {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    const paper = toonMaterial(palette.accent, { emissive: palette.lanternLight, emissiveIntensity: 1.1, rim: 0 });
    const body = toonMesh(new THREE.SphereGeometry(0.22, 12, 10), paper, { outline: 0.02, castShadow: false });
    body.scale.set(1, 1.3, 1);
    const capTop = toonMesh(new THREE.CylinderGeometry(0.12, 0.12, 0.06, 10), this.mat.woodDry, { outline: 0.015 });
    capTop.position.y = 0.29;
    const capBottom = capTop.clone();
    capBottom.position.y = -0.29;
    g.add(body, capTop, capBottom);
    if (hanging) {
      const cord = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.4, 4), this.mat.toriiTop);
      cord.position.y = 0.5;
      g.add(cord);
    }
    const light = new THREE.PointLight(palette.lanternLight, this.settings.lanternIntensity, 8, 1.8);
    g.add(light);
    this.root.add(g);
    this.lanterns.push({ light, paper, phase: Math.random() * 10 });
  }

  private lanternPost(x: number, z: number): void {
    const post = toonMesh(new THREE.CylinderGeometry(0.06, 0.06, 1.9, 6), this.mat.woodDry, { outline: 0.015 });
    post.position.set(x, DECK + 0.95, z);
    const arm = toonMesh(new THREE.BoxGeometry(0.5, 0.05, 0.05), this.mat.woodDry, { outline: 0.012 });
    arm.position.set(x + 0.22, DECK + 1.88, z);
    this.root.add(post, arm);
    this.lantern(x + 0.42, DECK + 1.5, z, true);
    this.water.addReflection(x + 0.42, z, palette.lanternLight, 4);
  }

  private torii(x: number, z: number): void {
    const top = 2.4;
    for (const sx of [-1.5, 1.5]) {
      const h = top - SEABED;
      const p = toonMesh(new THREE.CylinderGeometry(0.16, 0.2, h, 10), this.mat.torii, { outline: 0.03 });
      p.position.set(x + sx, SEABED + h / 2, z);
      this.root.add(p);
      this.physics.addFixedBox(new THREE.Vector3(0.4, h, 0.4), new THREE.Vector3(x + sx, SEABED + h / 2, z));
      this.water.addFoam(x + sx, z, 0.25);
    }
    // Nuki (viga de baixo, vermelha) e kasagi (viga de cima, escura, curvada nas pontas)
    this.box([3.6, 0.18, 0.2], [x, top - 0.55, z], this.mat.torii, 0.025);
    this.box([4.4, 0.22, 0.34], [x, top + 0.05, z], this.mat.toriiTop, 0.03);
    for (const sx of [-1, 1]) {
      const tip = this.box([0.5, 0.18, 0.34], [x + sx * 2.3, top + 0.14, z], this.mat.toriiTop, 0.03);
      tip.rotation.z = sx * 0.25;
    }
    this.box([0.2, 0.5, 0.15], [x, top - 0.25, z], this.mat.torii, 0.02);
  }

  /** Lanterna de pedra com só o topo acima da água. */
  private toro(x: number, z: number, lit: boolean): void {
    const shaft = toonMesh(new THREE.CylinderGeometry(0.18, 0.22, 1.9, 8), this.mat.stone, { outline: 0.025 });
    shaft.position.set(x, SEABED + 0.95 + 0.4, z);
    const box = toonMesh(
      new THREE.BoxGeometry(0.55, 0.45, 0.55),
      lit ? toonMaterial(palette.stone, { emissive: palette.lanternLight, emissiveIntensity: 0.35 }) : this.mat.stone,
      { outline: 0.025 },
    );
    box.position.set(x, 0.55, z);
    const roof = toonMesh(new THREE.ConeGeometry(0.6, 0.4, 6), this.mat.stone, { outline: 0.03 });
    roof.position.set(x, 0.98, z);
    this.root.add(shaft, box, roof);
    this.water.addFoam(x, z, 0.25);
    if (lit) {
      const light = new THREE.PointLight(palette.lanternLight, this.settings.lanternIntensity * 0.6, 7, 1.6);
      light.position.set(x, 0.6, z);
      this.root.add(light);
      this.lanterns.push({ light, paper: box.material as THREE.MeshToonMaterial, phase: Math.random() * 10 });
      this.water.addReflection(x, z, palette.lanternLight, 3);
    }
  }

  private reeds(cx: number, cz: number, count: number): void {
    const geo = new THREE.ConeGeometry(0.035, 1, 4).translate(0, 0.5, 0);
    const mesh = new THREE.InstancedMesh(geo, this.mat.thatch, count);
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const e = new THREE.Euler();
    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = Math.sqrt(Math.random()) * 1.8;
      const h = 1.1 + Math.random() * 1.2;
      e.set((Math.random() - 0.5) * 0.25, 0, (Math.random() - 0.5) * 0.25);
      q.setFromEuler(e);
      m.compose(new THREE.Vector3(cx + Math.cos(a) * r, WATER - 0.3, cz + Math.sin(a) * r), q, new THREE.Vector3(1, h, 1));
      mesh.setMatrixAt(i, m);
    }
    mesh.castShadow = true;
    this.root.add(mesh);
  }
}
