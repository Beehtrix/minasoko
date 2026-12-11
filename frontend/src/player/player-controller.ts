import * as THREE from 'three';
import { RAPIER, type Physics } from '../core/physics';
import type { Input } from '../core/input';
import { playerConfig as cfg } from '../data/config';

/** move: chão/ar normal · hang: pendurada numa borda · climb: subindo a borda */
export type PlayerState = 'move' | 'hang' | 'climb';

const QUERY_FLAGS = RAPIER.QueryFilterFlags.EXCLUDE_SENSORS | RAPIER.QueryFilterFlags.EXCLUDE_DYNAMIC;
const IDENTITY = { x: 0, y: 0, z: 0, w: 1 };

/**
 * Controlador de personagem cinemático (Rapier KinematicCharacterController):
 * subida de degraus, aderência ao chão, limite de rampa, pulo com coyote time,
 * agachar e pendurar/subir em bordas.
 */
export class PlayerController {
  readonly body: RAPIER.RigidBody;
  readonly collider: RAPIER.Collider;
  readonly object = new THREE.Group(); // visual (interpolado)
  readonly velocity = new THREE.Vector3();
  state: PlayerState = 'move';
  grounded = false;
  crouching = false;
  /** 0 = em pé, 1 = agachada (suavizado; para visual e câmera). */
  crouchBlend = 0;
  /** Para onde o personagem está virado (yaw, radianos). */
  facing = 0;
  /** Velocidade lateral ao andar pendurada (m/s, com sinal). */
  shimmyVelocity = 0;

  private readonly cc: RAPIER.KinematicCharacterController;
  private readonly prevPos = new THREE.Vector3();
  private readonly currPos = new THREE.Vector3();
  private prevFacing = 0;
  private airTime = 0;
  private grabCooldown = 0;
  private readonly standHalf = cfg.height / 2 - cfg.radius;
  private readonly crouchHalf = cfg.crouchHeight / 2 - cfg.radius;
  private halfHeight = this.standHalf;
  private readonly wish = new THREE.Vector3();

  // Borda atual
  private readonly ledgePoint = new THREE.Vector3(); // ponto na quina (topo da parede)
  private readonly ledgeNormal = new THREE.Vector3(); // normal horizontal da parede (aponta para fora)
  private readonly climbFrom = new THREE.Vector3();
  private readonly climbTo = new THREE.Vector3();
  private climbT = 0;

  constructor(
    private readonly physics: Physics,
    spawn: THREE.Vector3,
    visual: THREE.Object3D = makePlaceholderMesh(),
  ) {
    const world = physics.world;
    this.body = world.createRigidBody(
      RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(
        spawn.x,
        spawn.y + this.standHalf + cfg.radius,
        spawn.z,
      ),
    );
    this.collider = world.createCollider(RAPIER.ColliderDesc.capsule(this.standHalf, cfg.radius), this.body);

    this.cc = world.createCharacterController(0.02);
    this.cc.setUp({ x: 0, y: 1, z: 0 });
    this.cc.enableAutostep(cfg.stepHeight, 0.2, true);
    this.cc.enableSnapToGround(0.3);
    this.cc.setMaxSlopeClimbAngle(THREE.MathUtils.degToRad(cfg.maxSlopeDeg));
    this.cc.setMinSlopeSlideAngle(THREE.MathUtils.degToRad(cfg.maxSlopeDeg + 5));
    this.cc.setApplyImpulsesToDynamicBodies(true);
    this.cc.setCharacterMass(70);

    this.object.add(visual);
    this.readFeet(this.currPos);
    this.prevPos.copy(this.currPos);
  }

  /** Tempo no ar (s); 0 no chão. */
  get airborneTime(): number {
    return this.airTime;
  }

  /** Progresso da subida da borda (0 a 1). */
  get climbProgress(): number {
    return this.state === 'climb' ? this.climbT : 0;
  }

  /** Passo fixo. `cameraYaw` define o que é "frente" para o input. */
  fixedUpdate(dt: number, input: Input, cameraYaw: number): void {
    // Direção desejada relativa à câmera
    const sin = Math.sin(cameraYaw);
    const cos = Math.cos(cameraYaw);
    // frente da câmera = (-sin, 0, -cos); direita = (cos, 0, -sin)
    this.wish.set(
      input.move.x * cos - input.move.y * sin,
      0,
      -input.move.x * sin - input.move.y * cos,
    );
    this.prevFacing = this.facing;
    this.shimmyVelocity = 0;
    this.grabCooldown = Math.max(0, this.grabCooldown - dt);

    if (this.state === 'hang') this.updateHang(dt, input);
    else if (this.state === 'climb') this.updateClimb(dt);
    else this.updateMove(dt, input);

    const target = this.crouching ? 1 : 0;
    this.crouchBlend += (target - this.crouchBlend) * Math.min(1, dt * 14);
  }

  // ---------- estado: mover ----------

  private updateMove(dt: number, input: Input): void {
    // Agachar (só no chão); correr ou pular levanta, se houver espaço
    if (input.consume('crouch') && this.grounded) this.setCrouch(!this.crouching);
    if (this.crouching && input.sprint) this.setCrouch(false);

    const speed = this.crouching ? cfg.crouchSpeed : input.sprint ? cfg.runSpeed : cfg.walkSpeed;
    const accel = cfg.acceleration * (this.grounded ? 1 : cfg.airControl) * dt;
    this.velocity.x = approach(this.velocity.x, this.wish.x * speed, accel);
    this.velocity.z = approach(this.velocity.z, this.wish.z * speed, accel);

    // Gravidade e pulo
    this.airTime = this.grounded ? 0 : this.airTime + dt;
    const canJump = this.grounded || this.airTime < cfg.coyoteTime;
    if (canJump && input.consume('jump') && (!this.crouching || this.setCrouch(false))) {
      this.velocity.y = Math.sqrt(2 * cfg.gravity * cfg.jumpHeight);
      this.airTime = cfg.coyoteTime; // impede pulo duplo via coyote
    }
    this.velocity.y = Math.max(this.velocity.y - cfg.gravity * dt, -cfg.maxFallSpeed);

    // Movimento com colisão
    const desired = { x: this.velocity.x * dt, y: this.velocity.y * dt, z: this.velocity.z * dt };
    this.cc.computeColliderMovement(this.collider, desired, QUERY_FLAGS);
    const moved = this.cc.computedMovement();
    const t = this.body.translation();
    const next = new THREE.Vector3(t.x + moved.x, t.y + moved.y, t.z + moved.z);
    this.body.setNextKinematicTranslation(next);

    this.grounded = this.cc.computedGrounded();
    if (this.grounded && this.velocity.y < 0) this.velocity.y = 0;
    if (this.velocity.y > 0 && moved.y < desired.y * 0.5) this.velocity.y = 0; // bateu a cabeça
    if (dt > 0) {
      this.velocity.x = moved.x / dt;
      this.velocity.z = moved.z / dt;
    }

    // Rotação suave para a direção do movimento
    if (this.wish.lengthSq() > 0.01) {
      this.facing = rotateTowards(this.facing, Math.atan2(this.wish.x, this.wish.z), cfg.turnSpeed * dt);
    }

    // Tentar agarrar uma borda: no ar, sem subir rápido, empurrando contra a parede
    // (airTime evita agarrar num quadro isolado "no ar" enquanto anda no chão)
    if (!this.grounded && this.airTime > 0.08 && this.grabCooldown <= 0 && this.velocity.y < 3 && this.wish.lengthSq() > 0.1) {
      this.tryGrab(next, this.wish.clone().normalize());
    }
  }

  /** Muda a altura da cápsula mantendo os pés no lugar. Retorna false se não há espaço para levantar. */
  private setCrouch(crouch: boolean): boolean {
    if (crouch === this.crouching) return true;
    const t = this.body.translation();
    const feetY = t.y - this.halfHeight - cfg.radius;
    const newHalf = crouch ? this.crouchHalf : this.standHalf;
    const center = { x: t.x, y: feetY + cfg.radius + newHalf, z: t.z };
    if (!crouch && !this.isFree(center, newHalf)) return false;
    this.collider.setHalfHeight(newHalf);
    this.halfHeight = newHalf;
    this.body.setTranslation(center, true);
    this.body.setNextKinematicTranslation(center);
    // O colisor só acompanha o corpo no próximo passo; sincroniza já para o cálculo deste quadro
    this.physics.world.propagateModifiedBodyPositionsToColliders();
    this.crouching = crouch;
    return true;
  }

  /** Verifica se uma cápsula (raio um pouco menor, para não tocar o chão) cabe ali. */
  private isFree(center: { x: number; y: number; z: number }, half: number): boolean {
    const probe = new RAPIER.Capsule(half, cfg.radius * 0.9);
    const lifted = { x: center.x, y: center.y + 0.05, z: center.z };
    return (
      this.physics.world.intersectionWithShape(lifted, IDENTITY, probe, QUERY_FLAGS, undefined, this.collider) === null
    );
  }

  // ---------- bordas ----------

  /**
   * Procura uma borda à frente: raio horizontal acha a parede, raio de cima para baixo acha o topo.
   * Se o topo estiver na altura das mãos e houver espaço em cima, a Nagi se pendura.
   */
  private tryGrab(center: THREE.Vector3, dir: THREE.Vector3): void {
    const feetY = center.y - this.halfHeight - cfg.radius;
    const ledge = this.findLedge(center.x, center.z, feetY, dir);
    if (!ledge) return;

    if (this.crouching) this.setCrouch(false);
    this.state = 'hang';
    this.grounded = false;
    this.velocity.set(0, 0, 0);
    this.ledgePoint.copy(ledge.point);
    this.ledgeNormal.copy(ledge.normal);
    this.facing = Math.atan2(-ledge.normal.x, -ledge.normal.z);
    this.body.setNextKinematicTranslation(this.hangCenter());
  }

  private findLedge(
    x: number,
    z: number,
    feetY: number,
    dir: THREE.Vector3,
  ): { point: THREE.Vector3; normal: THREE.Vector3 } | null {
    const world = this.physics.world;
    const chestY = feetY + cfg.ledgeMin + 0.05;
    const reach = cfg.radius + 0.45;
    const wallHit = world.castRayAndGetNormal(
      new RAPIER.Ray({ x, y: chestY, z }, { x: dir.x, y: 0, z: dir.z }),
      reach,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    if (!wallHit || Math.abs(wallHit.normal.y) > 0.3) return null;
    const normal = new THREE.Vector3(wallHit.normal.x, 0, wallHit.normal.z).normalize();
    // Só agarra se estiver empurrando contra a parede
    if (dir.dot(normal) > -0.5) return null;

    const wall = new THREE.Vector3(x + dir.x * wallHit.timeOfImpact, 0, z + dir.z * wallHit.timeOfImpact);
    // Raio de cima para baixo, um pouco para dentro do topo
    const topY = feetY + cfg.ledgeMax + 0.3;
    const inX = wall.x - normal.x * 0.25;
    const inZ = wall.z - normal.z * 0.25;
    const range = cfg.ledgeMax - cfg.ledgeMin + 0.3;
    const topHit = world.castRayAndGetNormal(
      new RAPIER.Ray({ x: inX, y: topY, z: inZ }, { x: 0, y: -1, z: 0 }),
      range,
      true,
      QUERY_FLAGS,
      undefined,
      this.collider,
    );
    if (!topHit || topHit.normal.y < 0.8 || topHit.timeOfImpact <= 0.001) return null;
    const ledgeY = topY - topHit.timeOfImpact;
    const rel = ledgeY - feetY;
    if (rel < cfg.ledgeMin || rel > cfg.ledgeMax) return null;

    // Precisa haver espaço para ficar em pé em cima
    const standX = wall.x - normal.x * (cfg.radius + 0.15);
    const standZ = wall.z - normal.z * (cfg.radius + 0.15);
    if (!this.isFree({ x: standX, y: ledgeY + cfg.radius + this.standHalf + 0.02, z: standZ }, this.standHalf)) {
      return null;
    }
    return { point: new THREE.Vector3(wall.x, ledgeY, wall.z), normal };
  }

  private hangCenter(point = this.ledgePoint): THREE.Vector3 {
    return new THREE.Vector3(
      point.x + this.ledgeNormal.x * (cfg.radius + 0.02),
      point.y - cfg.hangDrop + cfg.radius + this.halfHeight,
      point.z + this.ledgeNormal.z * (cfg.radius + 0.02),
    );
  }

  // ---------- estado: pendurada ----------

  private updateHang(dt: number, input: Input): void {
    this.grounded = false;
    this.airTime = 0;
    this.velocity.set(0, 0, 0);
    const n = this.ledgeNormal;

    // Soltar: C, ou empurrar para longe da parede
    if (input.consume('crouch') || this.wish.dot(n) > 0.7) {
      this.state = 'move';
      this.grabCooldown = cfg.grabCooldown;
      return;
    }

    // Subir
    if (input.consume('jump')) {
      this.state = 'climb';
      this.climbT = 0;
      const t = this.body.translation();
      this.climbFrom.set(t.x, t.y, t.z);
      this.climbTo.set(
        this.ledgePoint.x - n.x * (cfg.radius + 0.15),
        this.ledgePoint.y + cfg.radius + this.halfHeight + 0.02,
        this.ledgePoint.z - n.z * (cfg.radius + 0.15),
      );
      return;
    }

    // Andar de lado ao longo da borda (shimmy)
    const tangent = new THREE.Vector3(-n.z, 0, n.x);
    const lateral = this.wish.dot(tangent);
    if (Math.abs(lateral) > 0.2) {
      const step = tangent.multiplyScalar(lateral * cfg.shimmySpeed * dt);
      this.cc.computeColliderMovement(this.collider, { x: step.x, y: 0, z: step.z }, QUERY_FLAGS);
      const moved = this.cc.computedMovement();
      const t = this.body.translation();
      const cx = t.x + moved.x;
      const cz = t.z + moved.z;
      const feetY = this.ledgePoint.y - cfg.hangDrop;
      const ledge = this.findLedge(cx, cz, feetY, n.clone().negate());
      if (ledge && Math.abs(ledge.point.y - this.ledgePoint.y) < 0.2) {
        this.shimmyVelocity = (Math.hypot(moved.x, moved.z) / dt) * Math.sign(lateral);
        this.ledgePoint.copy(ledge.point);
        this.ledgeNormal.copy(ledge.normal);
        this.facing = Math.atan2(-ledge.normal.x, -ledge.normal.z);
        this.body.setNextKinematicTranslation(this.hangCenter());
      }
    }
  }

  // ---------- estado: subindo ----------

  private updateClimb(dt: number): void {
    this.climbT = Math.min(1, this.climbT + dt / cfg.climbTime);
    const t = this.climbT;
    const up = smoothstep(0, 0.6, t); // primeiro sobe…
    const fwd = smoothstep(0.45, 1, t); // …depois vai para cima do topo
    const p = new THREE.Vector3(
      THREE.MathUtils.lerp(this.climbFrom.x, this.climbTo.x, fwd),
      THREE.MathUtils.lerp(this.climbFrom.y, this.climbTo.y, up),
      THREE.MathUtils.lerp(this.climbFrom.z, this.climbTo.z, fwd),
    );
    this.body.setNextKinematicTranslation(p);
    if (t >= 1) {
      this.state = 'move';
      this.grounded = true;
      this.velocity.set(0, 0, 0);
      this.grabCooldown = cfg.grabCooldown;
    }
  }

  // ---------- render ----------

  /** Depois do physics.step(): guarda a posição para interpolar. */
  postPhysics(): void {
    this.prevPos.copy(this.currPos);
    this.readFeet(this.currPos);
  }

  /** Atualiza o visual interpolando entre os dois últimos passos de física. */
  render(alpha: number): void {
    this.object.position.lerpVectors(this.prevPos, this.currPos, alpha);
    this.object.rotation.y = this.prevFacing + angleDiff(this.prevFacing, this.facing) * alpha;
  }

  /** Posição dos pés no último passo de física. */
  get feet(): THREE.Vector3 {
    return this.currPos;
  }

  teleport(p: THREE.Vector3): void {
    if (this.crouching) this.setCrouch(false);
    this.state = 'move';
    this.body.setTranslation({ x: p.x, y: p.y + this.halfHeight + cfg.radius, z: p.z }, true);
    this.velocity.set(0, 0, 0);
    this.readFeet(this.currPos);
    this.prevPos.copy(this.currPos);
  }

  private readFeet(out: THREE.Vector3): void {
    const t = this.body.translation();
    out.set(t.x, t.y - this.halfHeight - cfg.radius, t.z);
  }

  dispose(): void {
    this.physics.world.removeCharacterController(this.cc);
  }
}

function approach(v: number, target: number, delta: number): number {
  return v < target ? Math.min(v + delta, target) : Math.max(v - delta, target);
}

function angleDiff(a: number, b: number): number {
  return Math.atan2(Math.sin(b - a), Math.cos(b - a));
}

function rotateTowards(a: number, b: number, maxDelta: number): number {
  const d = angleDiff(a, b);
  return Math.abs(d) <= maxDelta ? b : a + Math.sign(d) * maxDelta;
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = THREE.MathUtils.clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

/** Cápsula provisória com um "nariz" para ver a direção (fase 2 troca por modelo animado). */
function makePlaceholderMesh(): THREE.Object3D {
  const g = new THREE.Group();
  const body = new THREE.Mesh(
    new THREE.CapsuleGeometry(cfg.radius, cfg.height - cfg.radius * 2, 6, 16),
    new THREE.MeshStandardMaterial({ color: 0x3fa34d, roughness: 0.6 }),
  );
  body.position.y = cfg.height / 2;
  body.castShadow = true;
  const nose = new THREE.Mesh(
    new THREE.BoxGeometry(0.15, 0.15, 0.3),
    new THREE.MeshStandardMaterial({ color: 0xf2d16b }),
  );
  nose.position.set(0, cfg.height * 0.78, cfg.radius);
  nose.castShadow = true;
  g.add(body, nose);
  return g;
}
