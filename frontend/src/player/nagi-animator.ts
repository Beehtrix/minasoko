import * as THREE from 'three';
import { noise } from '../core/noise';
import { playerConfig as cfg } from '../data/config';
import { createNagiClips, type NagiClipName } from './nagi-clips';
import type { NagiModel } from './nagi-model';
import type { PlayerState } from './player-controller';

/** O que o animador precisa saber do personagem (o PlayerController satisfaz isto). */
export interface AnimationInput {
  readonly state: PlayerState;
  readonly grounded: boolean;
  readonly crouching: boolean;
  readonly velocity: THREE.Vector3;
  readonly facing: number;
  readonly airborneTime: number;
  readonly shimmyVelocity: number;
  readonly climbProgress: number;
}

export type AnimGroup = 'ground' | 'crouch' | 'air' | 'land' | 'hang' | 'climb';
const GROUPS: AnimGroup[] = ['ground', 'crouch', 'air', 'land', 'hang', 'climb'];

/** Tempo (s) do fade para entrar em cada grupo. */
const FADE_IN: Record<AnimGroup, number> = {
  ground: 0.18,
  crouch: 0.16,
  air: 0.12,
  land: 0.09,
  hang: 0.1,
  climb: 0.06,
};

/** Metros percorridos por ciclo (dois passos): controla a velocidade da animação, sem pé deslizando. */
const STRIDE = { walk: 2.2, run: 3.4, crouch: 1.2, shimmy: 1.2 };

/**
 * Máquina de estados da animação. Em vez de trocar clipes de uma vez, cada grupo (chão, agachada,
 * ar, aterrissagem, pendurada, subindo) tem um peso que sobe e desce com fade; dentro do grupo,
 * clipes se misturam pela velocidade (parada → andar → correr). A soma dos pesos é sempre 1,
 * então nenhuma troca "estala".
 * Por cima, camadas procedurais com Perlin noise: inclinar nas curvas e olhar em volta.
 */
export class NagiAnimator {
  readonly mixer: THREE.AnimationMixer;
  group: AnimGroup = 'ground';
  readonly groupWeight: Record<AnimGroup, number> = { ground: 1, crouch: 0, air: 0, land: 0, hang: 0, climb: 0 };

  private readonly actions: Record<NagiClipName, THREE.AnimationAction>;
  /** Velocidades suavizadas: a física muda em 1 ou 2 quadros, a pose não pode. */
  private animSpeed = 0;
  private animShimmy = 0;
  private landTimer = 0;
  private fallSpeed = 0;
  private bank = 0;
  private prevFacing: number | null = null;
  private time = 0;

  constructor(private readonly model: NagiModel) {
    this.mixer = new THREE.AnimationMixer(model.rig);
    const clips = createNagiClips();
    this.actions = {} as Record<NagiClipName, THREE.AnimationAction>;
    for (const name of Object.keys(clips) as NagiClipName[]) {
      const a = this.mixer.clipAction(clips[name]);
      a.setEffectiveWeight(0);
      a.play();
      this.actions[name] = a;
    }
    this.actions.land.setLoop(THREE.LoopOnce, 1);
    this.actions.land.clampWhenFinished = true;
    this.actions.climb.timeScale = 0; // tempo controlado pelo progresso da subida
    this.actions.idle.setEffectiveWeight(1);
    this.mixer.update(0);
  }

  update(dt: number, p: AnimationInput): void {
    this.time += dt;
    const rawSpeed = Math.hypot(p.velocity.x, p.velocity.z);
    const k = 1 - Math.exp(-9 * dt);
    this.animSpeed += (rawSpeed - this.animSpeed) * k;
    this.animShimmy += (p.shimmyVelocity - this.animShimmy) * k;
    const speed = this.animSpeed;

    // ---- escolha do grupo ----
    const airborne = !p.grounded && (p.airborneTime > 0.12 || p.velocity.y > 1);
    if (p.state === 'move' && airborne) this.fallSpeed = Math.min(this.fallSpeed, p.velocity.y);
    let target: AnimGroup;
    if (p.state === 'climb') target = 'climb';
    else if (p.state === 'hang') target = 'hang';
    else if (airborne) target = 'air';
    else {
      if (this.group === 'air' && this.fallSpeed < -5 && rawSpeed < 4) {
        this.landTimer = 0.3;
        this.actions.land.reset();
      }
      this.landTimer = Math.max(0, this.landTimer - dt);
      target = this.landTimer > 0 ? 'land' : p.crouching ? 'crouch' : 'ground';
    }
    if (target !== 'air') this.fallSpeed = 0;
    this.group = target;

    // ---- pesos dos grupos (fade linear, soma normalizada em 1) ----
    const rate = dt / FADE_IN[target];
    let sum = 0;
    for (const g of GROUPS) {
      const goal = g === target ? 1 : 0;
      const w = this.groupWeight[g];
      this.groupWeight[g] = w < goal ? Math.min(goal, w + rate) : Math.max(goal, w - rate);
      sum += this.groupWeight[g];
    }
    for (const g of GROUPS) this.groupWeight[g] = sum > 1e-6 ? this.groupWeight[g] / sum : g === target ? 1 : 0;
    const G = this.groupWeight;

    // ---- chão: parada → andar → correr ----
    const idleW = 1 - smoothstep(0.15, 1.2, speed);
    const runT = THREE.MathUtils.clamp((speed - cfg.walkSpeed) / (cfg.runSpeed - cfg.walkSpeed), 0, 1);
    const cycleRate = speed / THREE.MathUtils.lerp(STRIDE.walk, STRIDE.run, runT);
    this.setWeight('idle', G.ground * idleW);
    this.setWeight('walk', G.ground * (1 - idleW) * (1 - runT));
    this.setWeight('run', G.ground * (1 - idleW) * runT);
    this.actions.walk.timeScale = cycleRate;
    this.actions.run.timeScale = cycleRate;

    // ---- agachada ----
    const crouchMove = smoothstep(0.1, 0.8, speed);
    this.setWeight('crouchIdle', G.crouch * (1 - crouchMove));
    this.setWeight('crouchWalk', G.crouch * crouchMove);
    this.actions.crouchWalk.timeScale = speed / STRIDE.crouch;

    // ---- ar: subindo → caindo ----
    const up = smoothstep(-2, 2, p.velocity.y);
    this.setWeight('jump', G.air * up);
    this.setWeight('fall', G.air * (1 - up));

    // ---- aterrissagem ----
    this.setWeight('land', G.land);

    // ---- pendurada: parada ↔ andando de lado ----
    const shimmyW = smoothstep(0.05, 0.6, Math.abs(this.animShimmy));
    this.setWeight('hang', G.hang * (1 - shimmyW));
    this.setWeight('shimmy', G.hang * shimmyW);
    this.actions.shimmy.timeScale = this.animShimmy / STRIDE.shimmy;

    // ---- subindo: tempo = progresso da física ----
    // Fora da subida o clipe fica onde parou (no fim), para sumir sem pular de pose
    if (p.state === 'climb') this.actions.climb.time = Math.min(p.climbProgress, 0.999);
    this.setWeight('climb', G.climb);

    this.mixer.update(dt);
    this.proceduralLayers(dt, p, speed, idleW);
  }

  /**
   * Camadas por cima do mixer. Usam pivôs próprios (lean, headLook), nunca os ossos animados:
   * o mixer só reescreve um osso quando o valor muda, então mexer neles acumularia.
   */
  private proceduralLayers(dt: number, p: AnimationInput, speed: number, idleW: number): void {
    // Inclinar para dentro da curva (como quem corre de verdade)
    const yawRate = this.prevFacing === null ? 0 : angleDiff(this.prevFacing, p.facing) / Math.max(dt, 1e-4);
    this.prevFacing = p.facing;
    const onFoot = this.groupWeight.ground + this.groupWeight.crouch;
    const bankTarget = THREE.MathUtils.clamp(-yawRate * speed * 0.012, -0.3, 0.3) * onFoot;
    this.bank += (bankTarget - this.bank) * (1 - Math.exp(-10 * dt));
    this.model.lean.rotation.z = this.bank;

    // Olhar em volta quando parada (Perlin: nunca repete igual)
    const idleLook = this.groupWeight.ground * idleW + this.groupWeight.crouch * 0.5 + this.groupWeight.hang * 0.6;
    const t = this.time;
    this.model.headLook.rotation.set(
      noise.noise1(t * 0.25 + 11) * 0.12 * idleLook,
      noise.noise1(t * 0.18) * 0.45 * idleLook,
      noise.noise1(t * 0.2 + 5) * 0.05 * idleLook,
    );
  }

  private setWeight(name: NagiClipName, w: number): void {
    this.actions[name].setEffectiveWeight(w);
  }
}

function smoothstep(e0: number, e1: number, x: number): number {
  const t = THREE.MathUtils.clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

function angleDiff(a: number, b: number): number {
  return Math.atan2(Math.sin(b - a), Math.cos(b - a));
}
