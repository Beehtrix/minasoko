import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import { trainingConfig as cfg } from '../data/config';
import { retroMaterial } from '../render/retro-material';
import type { BuildingModel } from '../world/buildings';
import type { CombatTarget, Hit } from './targets';

/** Onde fica um boneco: a base no chão e para onde ele olha (yaw). */
export interface TrainingSpot {
  kind: 'dummy' | 'spinner';
  x: number;
  y: number;
  z: number;
  yaw: number;
}

/**
 * O que aconteceu com um boneco, para o som e a palha voando. `strike`: o braço do giratório pegou
 * a Nagi; `deflect`: ela aparou o braço e ele voltou (o tinido do aparo é do receiveStrike do main).
 */
export interface TrainingEvent {
  kind: 'hit' | 'break' | 'mend' | 'warn' | 'swing' | 'strike' | 'deflect';
  x: number;
  y: number;
  z: number;
  /** Para onde (a palha voa, o braço empurra), no plano. */
  dirX: number;
  dirZ: number;
  /** Força, de 0 a 1. */
  strength: number;
}

/** As medidas do boneco de palha (m): o modelo do Blender segue as mesmas. */
export const DUMMY_SIZE = {
  postRadius: 0.07,
  postHeight: 1.72,
  /** O corpo de palha: de onde a onde, e o raio. */
  bodyFrom: 0.72,
  bodyTo: 1.48,
  bodyRadius: 0.24,
  /** Os braços em cruz e a cabeça. */
  armsAt: 1.3,
  armsSpan: 1.0,
  headAt: 1.62,
  headRadius: 0.15,
};

const STRAW = '#c4a96b';
const ROPE = '#5b4632';
const WOOD = '#6a5240';

/** Cópias das peças `names` de um modelo do kit (sem a colisão); null se faltar alguma. */
export function trainingPieces(model: BuildingModel | null, ...names: string[]): THREE.Object3D[] | null {
  if (!model) return null;
  const out: THREE.Object3D[] = [];
  for (const name of names) {
    const piece = model.pieces.get(name);
    if (!piece) return null;
    const visual = piece.visual.clone(true);
    visual.position.set(0, 0, 0);
    out.push(visual);
  }
  return out;
}

/** Um material por boneco (para o clarão do acerto acender só o dele). */
function ownMaterials(root: THREE.Object3D): THREE.MeshLambertMaterial[] {
  const out: THREE.MeshLambertMaterial[] = [];
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    const swap = (m: THREE.Material): THREE.Material => {
      const own = m.clone() as THREE.MeshLambertMaterial;
      out.push(own);
      return own;
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(swap) : swap(mesh.material);
  });
  return out;
}

/** O boneco provisório (sem o .glb): poste, corpo de palha com três amarras, braços em cruz e cabeça. */
function placeholderDummy(): { post: THREE.Object3D; body: THREE.Object3D } {
  const s = DUMMY_SIZE;
  const wood = retroMaterial({ color: WOOD });
  const straw = retroMaterial({ color: STRAW });
  const rope = retroMaterial({ color: ROPE });
  const post = new THREE.Mesh(new THREE.CylinderGeometry(s.postRadius, s.postRadius * 1.15, s.postHeight, 8), wood);
  post.position.y = s.postHeight / 2;
  post.name = 'post';
  // O corpo gira em volta do próprio meio (é assim que ele cai do poste)
  const body = new THREE.Group();
  body.name = 'body';
  const mid = (s.bodyFrom + s.bodyTo) / 2;
  body.position.y = mid;
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(s.bodyRadius * 0.92, s.bodyRadius, s.bodyTo - s.bodyFrom, 10), straw);
  body.add(torso);
  for (const f of [0.18, 0.5, 0.82]) {
    const band = new THREE.Mesh(new THREE.CylinderGeometry(s.bodyRadius * 1.04, s.bodyRadius * 1.04, 0.05, 10), rope);
    band.position.y = s.bodyFrom + f * (s.bodyTo - s.bodyFrom) - mid;
    body.add(band);
  }
  const arms = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.075, s.armsSpan, 6), straw);
  arms.rotation.z = Math.PI / 2;
  arms.position.y = s.armsAt - mid;
  const head = new THREE.Mesh(new THREE.SphereGeometry(s.headRadius, 8, 6), straw);
  head.scale.y = 1.2;
  head.position.y = s.headAt - mid;
  body.add(arms, head);
  return { post, body };
}

/**
 * Boneco de palha (wara-ningyō) num poste fincado. Leva os golpes da Nagi: balança para o lado do
 * golpe numa mola, pisca e solta palha. Depois de `dummyToughness` pontos o corpo se solta do poste
 * e cai; volta amarrado em `dummyRespawn` s. O poste tem colisão: ninguém o atravessa.
 */
export class TrainingDummy implements CombatTarget {
  readonly object = new THREE.Group();
  readonly position: THREE.Vector3;
  readonly radius = DUMMY_SIZE.bodyRadius + 0.06;
  readonly height = DUMMY_SIZE.headAt + DUMMY_SIZE.headRadius;
  readonly lockable = true;
  /** Pontos que faltam para desmontar. */
  hp = cfg.dummyToughness;
  /** Golpes que contaram (para testes e o painel). */
  hits = 0;
  /** Quantas vezes desmontou. */
  breaks = 0;
  private readonly tilt = new THREE.Group();
  private readonly body: THREE.Object3D;
  private readonly bodyHome = new THREE.Vector3();
  private readonly materials: THREE.MeshLambertMaterial[];
  private readonly collider: RAPIER.Collider;
  /** A inclinação (rad) para cada lado do mundo e a velocidade dela: a mola do balanço. */
  private leanX = 0;
  private leanZ = 0;
  private leanVX = 0;
  private leanVZ = 0;
  private flash = 0;
  /** Desmontado: segundos desde que caiu (< 0 montado), e para onde caiu. */
  private down = -1;
  private fallX = 0;
  private fallZ = 1;
  /** Segundos desde que voltou amarrado (o repique de quando o corpo reaparece). */
  private sinceMend = Infinity;
  private readonly events: TrainingEvent[] = [];

  constructor(
    spot: TrainingSpot,
    private readonly physics: Physics,
    model: BuildingModel | null = null,
  ) {
    this.position = new THREE.Vector3(spot.x, spot.y, spot.z);
    this.object.name = 'training-dummy';
    this.object.position.copy(this.position);
    const turned = new THREE.Group();
    turned.rotation.y = spot.yaw;
    let post: THREE.Object3D;
    let body: THREE.Object3D;
    const pieces = trainingPieces(model, 'post', 'body');
    if (pieces) {
      // O corpo do .glb tem a origem no chão: um pivô no meio do tronco, que é onde ele gira ao cair
      const [p, shape] = pieces;
      const mid = (DUMMY_SIZE.bodyFrom + DUMMY_SIZE.bodyTo) / 2;
      post = p;
      body = new THREE.Group();
      body.name = 'body';
      body.position.y = mid;
      shape.position.y = -mid;
      body.add(shape);
    } else ({ post, body } = placeholderDummy());
    turned.add(post, body);
    this.body = body;
    this.bodyHome.copy(body.position);
    this.tilt.add(turned);
    this.object.add(this.tilt);
    this.materials = ownMaterials(this.object);
    // O poste com o corpo: um cilindro que vai do chão até a cabeça
    const half = this.height / 2;
    this.collider = physics.world.createCollider(RAPIER.ColliderDesc.cylinder(half, DUMMY_SIZE.bodyRadius).setTranslation(spot.x, spot.y + half, spot.z));
  }

  get alive(): boolean {
    return this.down < 0;
  }

  /** Quanto está inclinado agora (rad). */
  get lean(): number {
    return Math.hypot(this.leanX, this.leanZ);
  }

  takeHit(hit: Hit): boolean {
    if (!this.alive) return false;
    this.hits++;
    this.hp -= hit.damage;
    // O empurrão vira velocidade na mola: inclina para onde o golpe empurra (o lift, um pouco mais)
    const push = hit.knockback * (1 + hit.lift * 0.4) * cfg.dummyTiltPerKnock * (hit.finisher ? 1.35 : 1);
    this.leanVX += hit.dirX * push * cfg.dummyStiffness ** 0.5;
    this.leanVZ += hit.dirZ * push * cfg.dummyStiffness ** 0.5;
    this.flash = 1;
    const strength = Math.min(1, hit.damage / 2 + (hit.finisher ? 0.3 : 0));
    this.events.push({ kind: 'hit', x: hit.x, y: Math.max(this.position.y + DUMMY_SIZE.bodyFrom, Math.min(hit.y, this.position.y + DUMMY_SIZE.bodyTo)), z: hit.z, dirX: hit.dirX, dirZ: hit.dirZ, strength });
    if (this.hp <= 0) {
      this.down = 0;
      this.breaks++;
      this.fallX = hit.dirX;
      this.fallZ = hit.dirZ;
      const p = this.position;
      this.events.push({ kind: 'break', x: p.x, y: p.y + this.bodyHome.y, z: p.z, dirX: hit.dirX, dirZ: hit.dirZ, strength: 1 });
    }
    return true;
  }

  /** Passo fixo: a mola, a queda e a volta. */
  fixedUpdate(dt: number): void {
    const k = cfg.dummyStiffness;
    const c = cfg.dummyDamping;
    this.leanVX += (-k * this.leanX - c * this.leanVX) * dt;
    this.leanVZ += (-k * this.leanZ - c * this.leanVZ) * dt;
    this.leanX += this.leanVX * dt;
    this.leanZ += this.leanVZ * dt;
    const lean = Math.hypot(this.leanX, this.leanZ);
    if (lean > cfg.dummyMaxTilt) {
      // No limite o poste para de inclinar (e a velocidade para fora some)
      const s = cfg.dummyMaxTilt / lean;
      this.leanX *= s;
      this.leanZ *= s;
      const out = (this.leanVX * this.leanX + this.leanVZ * this.leanZ) / cfg.dummyMaxTilt;
      if (out > 0) {
        this.leanVX -= (out * this.leanX) / cfg.dummyMaxTilt;
        this.leanVZ -= (out * this.leanZ) / cfg.dummyMaxTilt;
      }
    }
    if (this.down >= 0) {
      this.down += dt;
      if (this.down >= cfg.dummyRespawn) {
        this.down = -1;
        this.hp = cfg.dummyToughness;
        this.sinceMend = 0;
        const p = this.position;
        this.events.push({ kind: 'mend', x: p.x, y: p.y + this.bodyHome.y, z: p.z, dirX: 0, dirZ: 0, strength: 0.5 });
      }
    }
  }

  /** A cada quadro: a pose, a queda do corpo e o clarão. */
  render(frameDt: number): void {
    // Topo indo para +x: giro negativo em z; para +z: giro positivo em x
    this.tilt.rotation.set(this.leanZ, 0, -this.leanX);
    this.flash = Math.max(0, this.flash - frameDt / 0.14);
    const glow = this.flash * this.flash * 0.55;
    for (const m of this.materials) m.emissive.setRGB(glow, glow * 0.92, glow * 0.8);
    this.sinceMend += frameDt;
    this.poseBody();
  }

  /** O corpo de palha: no poste; caindo para o lado do golpe e deitado no chão; voltando amarrado. */
  private poseBody(): void {
    const b = this.body;
    const home = this.bodyHome;
    if (this.down < 0) {
      // Recém-amarrado: cresce de volta com um repique
      b.position.copy(home);
      b.rotation.set(0, 0, 0);
      const t = Math.min(1, this.sinceMend / 0.4);
      // Mola que passa um pouco do ponto e assenta
      const pop = t >= 1 ? 1 : 1 - Math.cos(t * Math.PI * 2.5) * (1 - t) ** 2;
      b.scale.setScalar(Math.max(0.05, pop));
      return;
    }
    const t = this.down;
    const fall = Math.min(1, t / 0.45);
    const eased = fall * fall;
    // A direção da queda no espaço do modelo (que gira com o yaw do boneco)
    const yaw = this.tilt.children[0].rotation.y;
    const lx = this.fallX * Math.cos(yaw) - this.fallZ * Math.sin(yaw);
    const lz = this.fallX * Math.sin(yaw) + this.fallZ * Math.cos(yaw);
    const out = 0.55 * fall;
    const rest = DUMMY_SIZE.bodyRadius;
    b.position.set(home.x + lx * out, THREE.MathUtils.lerp(home.y, rest, eased), home.z + lz * out);
    b.rotation.set(lz * (Math.PI / 2) * eased, 0, -lx * (Math.PI / 2) * eased);
    // No fim, afunda no chão antes de voltar ao poste
    const left = cfg.dummyRespawn - t;
    if (left < 0.5) b.position.y -= (0.5 - left) * 0.8;
  }

  /** O que aconteceu desde a última vez (esvazia a lista). */
  takeEvents(): TrainingEvent[] {
    return this.events.splice(0);
  }

  dispose(): void {
    this.physics.world.removeCollider(this.collider, false);
    this.object.removeFromParent();
    for (const m of this.materials) m.dispose();
  }
}
