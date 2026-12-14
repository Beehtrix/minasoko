import * as THREE from 'three';
import type GUI from 'lil-gui';
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { AmbientShot } from '../core/ambience';
import { gameAssets } from '../core/assets';
import { Perlin } from '../core/noise';
import { RAPIER } from '../core/physics';
import type { CommandEnemy } from '../companion/mogu-command';
import { abbotConfig as cfg, playerConfig } from '../data/config';
import { itemDef } from '../data/items';
import { itemModelUrl } from '../inventory/item-art';
import { takeInstant } from '../inventory/item-use';
import { applyRetroMaterials } from '../render/retro-material';
import { BossBar } from '../ui/boss-bar';
import type { FeatureContext, FeatureInteraction, MapFeature } from '../world/map-features';
import { SUNKEN_BELL } from '../world/temple-mechanisms';
import { bellAngle, pivotNodes, strikerAngle } from '../world/tide-bells';
import { Abbot, type AbbotEvent } from './abbot';
import { ABBOT_CHAPTER_KEY, ABBOT_KEY, ABBOT_SEAL_KEY, BossDirector, HALL, findArena, pieceToWorld, type BossArena, type BossFoe, type BossNews, type ShadeSpawner } from './boss-director';
import type { Enemy } from './enemies';
import { bossModelUrl } from './enemy-kinds';

/**
 * O Abade como feature do mapa `templo` (world/map-features.ts): monta o chefe no Salão dos Sinos,
 * passa a Nagi ao diretor (boss-director.ts) a cada passo, aplica os golpes dele nela, toca os sons,
 * desenha os efeitos (a onda, as bolhas do mergulho, o véu, a luz da derrota), mostra a barra,
 * oferece "Tocar o sino" nos três sinos laterais, abre o atalho e deixa o selo de tinta.
 *
 * O estado que dura é só o registro (`ABBOT_KEY`, `ABBOT_SEAL_KEY`): a luta pela metade não vai no
 * save; se a Nagi morrer ou sair do mapa, recomeça. `load` roda antes de o save restaurar o
 * registro ao continuar: o diretor confere o registro a cada passo.
 */

/**
 * O nome na barra e as falas da Nagi na luta: curtas, secas, e cada uma diz o que fazer agora (a
 * guarda, o véu, a janela, as colunas, o jato). As dicas saem uma vez por luta.
 */
export const ABBOT_TEXT = {
  name: 'Abade do Templo Afundado',
  intro: 'O abade… o rio não o deixou partir.',
  guard: 'Ele apara se eu insisto… dois golpes e saio.',
  parried: 'Aparei no tempo: ele cede. Agora!',
  veil: 'A água o protege… os sinos do salão!',
  kneel: 'Agora! Ele caiu de joelhos.',
  seal: 'O selo quebrou… agora é fundo de vez. As colunas!',
  jet: 'Mogu, quando ele subir: o jato!',
  defeat: 'Descanse, abade. O rio já pode levá-lo.',
  bell: SUNKEN_BELL.label,
};

/** O som dos sinos laterais: o do sino afundado (core/ambience.ts). */
const BELL_SHOT: AmbientShot = 'sunkenBell';
const DEG = Math.PI / 180;
const noise = new Perlin(4471);
/** O selo de tinta: pego a até isto (m, no plano) dos pés dela. */
const SEAL_REACH = 1;

let abbotModel: Promise<GLTF | null> | null = null;
let sealModel: Promise<GLTF | null> | null = null;
/** Pelo carregador do jogo (core/assets.ts: o mesmo cache, Meshopt e KTX2); sem ele (testes), nada. */
const loadGLTF = (url: string): Promise<GLTF> => gameAssets()?.loadGLTF(url) ?? Promise.reject(new Error('sem carregador'));

/** O .glb do Abade (uma vez por jogo); sem ele, a luta acontece com o corpo invisível. */
function loadAbbotModel(): Promise<GLTF | null> {
  abbotModel ??= loadGLTF(bossModelUrl('abade')).catch((err) => {
    console.warn('O modelo do Abade não carregou', err);
    return null;
  });
  return abbotModel;
}

function loadSealModel(): Promise<GLTF | null> {
  // O selo é o mesmo .glb dos itens (ItemModels), dividido no cache: os materiais trocam numa cópia
  sealModel ??= loadGLTF(itemModelUrl('ink-seal'))
    .then((gltf) => {
      const scene = gltf.scene.clone(true);
      applyRetroMaterials(scene);
      return { ...gltf, scene };
    })
    .catch(() => null);
  return sealModel;
}

/** Um sino lateral colocado: os nós que giram e o relógio da batida (-1: parado). */
interface BellRig {
  index: number;
  strikers: THREE.Object3D[];
  bells: THREE.Object3D[];
  t: number;
}

/** O que existe enquanto o salão está montado. */
interface Mounted {
  arena: BossArena;
  director: BossDirector;
  abbot: Abbot;
  fx: BossFx;
  bar: BossBar;
  bells: BellRig[];
  seals: THREE.Object3D[];
  rubbles: THREE.Object3D[];
  rubbleCollider: RAPIER.Collider | null;
  /** Já falou a dica do véu, da guarda, do aparo dela e do jato nesta luta? */
  toldVeil: boolean;
  toldGuard: boolean;
  toldParry: boolean;
  toldJet: boolean;
  debug: GUI | null;
}

/** Os funayūrei do Abade: postos no mapa pela API de tempo de jogo dos inimigos (enemies.ts). */
function shadeSpawner(ctx: FeatureContext): ShadeSpawner {
  return {
    spawn: (at, facing) => {
      const enemy = ctx.world.enemies.spawn({ kind: 'funayurei', route: [{ x: at.x, z: at.z }], facing, drift: 4 });
      ctx.targets.add(enemy);
      return enemy;
    },
    remove: (shade) => {
      const enemy = shade as Enemy;
      ctx.targets.remove(enemy);
      ctx.world.enemies.despawn(enemy);
    },
    alive: (shade) => (shade as Enemy).alive,
  };
}

export class AbbotFeature implements MapFeature {
  readonly id = 'abade';
  /**
   * O fim do templo: chamado quando o Abade é vencido na luta, depois de ele se desfazer, ela pegar o
   * selo de tinta e a luz subir (`abbotConfig.defeat`). O main liga aqui o painel do capítulo e marca
   * `ABBOT_CHAPTER_KEY` ao mostrar; o salão vencido sem a marca (a coda se perdeu) chama de novo.
   */
  onDefeated?: () => void;
  private m: Mounted | null = null;
  /** Cada montagem do mapa tem a sua vez: o modelo que chega depois de sair não monta nada. */
  private mount = 0;
  /** O HUD está na tela? (o main avisa em `setHudVisible`; a barra montada depois obedece também) */
  private hudVisible = true;

  /** O diretor da luta (null fora do templo): para o debug e os testes. */
  get director(): BossDirector | null {
    return this.m?.director ?? null;
  }

  load(ctx: FeatureContext): void {
    const arena = findArena(ctx.world.def);
    if (!arena) return;
    const token = ++this.mount;
    void Promise.all([loadAbbotModel(), loadSealModel()]).then(([gltf, seal]) => {
      if (token !== this.mount) return;
      this.build(ctx, arena, gltf, seal);
    });
  }

  /** Monta o salão: o Abade, o diretor, os efeitos, a barra, os sinos, o selo e o escombro. */
  build(ctx: FeatureContext, arena: BossArena, gltf: GLTF | null, seal: GLTF | null): void {
    const abbot = new Abbot(gltf, ctx.physics);
    const director = new BossDirector(arena, abbot, {
      waters: ctx.waters,
      ledger: ctx.ledger,
      groundAt: (x, z) => ctx.world.terrain.heightAt(x, z),
      shades: shadeSpawner(ctx),
    });
    const fx = new BossFx(seal);
    ctx.scene.add(abbot.object, fx.root);
    const hall = arena.hall ? ctx.world.pieceObject(arena.hall.piece) : undefined;
    const bells = arena.bells.map((b, index) => {
      const holder = ctx.world.pieceObject(b.piece);
      return { index, strikers: holder ? pivotNodes(holder, SUNKEN_BELL.striker) : [], bells: holder ? pivotNodes(holder, SUNKEN_BELL.bell) : [], t: -1 };
    });
    this.m = {
      arena,
      director,
      abbot,
      fx,
      bar: new BossBar(ctx.uiRoot, cfg.phases),
      bells,
      seals: hall?.getObjectsByProperty('name', HALL.sealNode) ?? [],
      rubbles: hall?.getObjectsByProperty('name', HALL.rubbleNode) ?? [],
      rubbleCollider: null,
      toldVeil: false,
      toldGuard: false,
      toldParry: false,
      toldJet: false,
      debug: null,
    };
    this.m.bar.setVisible(this.hudVisible);
    this.syncHall(ctx);
    if (this.pendingDebug) this.addDebug(this.pendingDebug, ctx);
  }

  unload(ctx: FeatureContext): void {
    this.mount++;
    const m = this.m;
    this.m = null;
    this.pendingDebug = null;
    if (!m) return;
    // A luta pela metade não fica: os funayūrei saem, a água volta (o save guarda o nível pedido)
    m.director.reset();
    m.director.takeNews();
    m.abbot.object.removeFromParent();
    m.abbot.dispose();
    m.fx.dispose();
    m.bar.dispose();
    ctx.targets.remove(m.abbot);
    if (m.rubbleCollider) ctx.physics.world.removeCollider(m.rubbleCollider, false);
    m.debug?.destroy();
  }

  reset(): void {
    // Jogo novo: o registro já foi apagado; o diretor percebe no próximo passo do mapa montado
    if (this.m) this.m.director.reset();
  }

  setHudVisible(visible: boolean): void {
    this.hudVisible = visible;
    this.m?.bar.setVisible(visible);
  }

  fixedUpdate(ctx: FeatureContext, dt: number): void {
    const m = this.m;
    if (!m) return;
    const { director, abbot } = m;
    director.watchNagi(ctx.health.dead);
    const strikes = director.fixedUpdate(dt, this.foe(ctx));
    for (const s of strikes) {
      // O som e o efeito do golpe (pegou, bloqueado, aparado, esquiva perfeita) são do main; o baque
      // do cajado só quando o dano valeu (a invencibilidade de quem acabou de apanhar recusa)
      if (ctx.receiveStrike(s)) ctx.sounds.abbot('hit', Math.max(0.5, s.damage / 3));
      if (s.outcome === 'parried' && !m.toldParry) {
        m.toldParry = true;
        ctx.say(ABBOT_TEXT.parried);
      }
    }
    // Na lista de alvos só enquanto a luta vale (a trava de mira e os golpes dela)
    if (abbot.engaged) ctx.targets.add(abbot);
    else ctx.targets.remove(abbot);
    for (const e of director.takeAbbotEvents()) this.event(ctx, m, e);
    for (const n of director.takeNews()) this.news(ctx, m, n);
    ctx.music?.followBoss(director.stage, director.phase); // a partitura da fase e a coda (fase 8, som)
    abbot.syncCollider();
  }

  update(ctx: FeatureContext, dt: number, time: number): void {
    const m = this.m;
    if (!m) return;
    const { director, abbot } = m;
    abbot.update(dt, time);
    for (const rig of m.bells) {
      if (rig.t < 0) continue;
      rig.t += dt;
      const done = rig.t > SUNKEN_BELL.swing;
      for (const p of rig.strikers) p.rotation.x = done ? 0 : strikerAngle(rig.t) * DEG;
      for (const p of rig.bells) p.rotation.x = done ? 0 : bellAngle(rig.t) * DEG;
      if (done) rig.t = -1;
    }
    this.syncHall(ctx);
    const surface = Math.max(m.arena.floor, ctx.waters.levelOf(HALL.water));
    const sealHere = director.stage === 'done' && !ctx.ledger.isTaken(ABBOT_SEAL_KEY, Date.now());
    m.fx.update(dt, time, abbot, surface, sealHere ? { x: m.arena.center.x, y: ctx.world.terrain.heightAt(m.arena.center.x, m.arena.center.z), z: m.arena.center.z } : null);
    m.bar.update(ABBOT_TEXT.name, director.barVisible && ctx.playing ? abbot.hp : null, abbot.maxHp, abbot.veil);
    if (sealHere && ctx.playing && !ctx.health.dead) this.pickSeal(ctx, m);
  }

  interaction(ctx: FeatureContext): FeatureInteraction | null {
    const m = this.m;
    if (!m) return null;
    const feet = ctx.player.feet;
    let best: FeatureInteraction | null = null;
    let bestD = SUNKEN_BELL.reach;
    for (const rig of m.bells) {
      if (rig.t >= 0 || !m.director.canRing(rig.index)) continue;
      const b = m.arena.bells[rig.index];
      const d = Math.hypot(b.stand.x - feet.x, b.stand.z - feet.z);
      if (d > bestD) continue;
      bestD = d;
      best = {
        stand: b.stand,
        at: new THREE.Vector3(b.x, b.y + 3.2, b.z),
        look: new THREE.Vector3(b.x, b.y + 1.8, b.z),
        label: ABBOT_TEXT.bell,
        run: () => this.ring(ctx, m, rig),
      };
    }
    return best;
  }

  moguJet(_ctx: FeatureContext, at: THREE.Vector3): void {
    this.m?.director.jet(at);
  }

  /** O Abade, enquanto a luta vale: o comando do Mogu mira nele (sem isto, na fase 3 o salão fundo viraria "encher o prato"). */
  moguFoes(): readonly CommandEnemy[] {
    const abbot = this.m?.abbot;
    return abbot?.engaged ? [abbot] : [];
  }

  /** O painel de debug: a pasta "Abade" (só no templo). */
  addDebug(gui: GUI, ctx: FeatureContext): void {
    const m = this.m;
    // O modelo ainda carregando: a pasta entra quando o salão montar
    if (!m) {
      if (findArena(ctx.world.def)) this.pendingDebug = gui;
      return;
    }
    this.pendingDebug = null;
    m.debug?.destroy();
    const f = gui.addFolder('Abade');
    m.debug = f;
    const state = {
      fase: () => m.director.describe(),
      f1: () => m.director.jumpTo(1),
      f2: () => m.director.jumpTo(2),
      f3: () => m.director.jumpTo(3),
      reiniciar: () => {
        // Tira o Abade e o selo do registro (o PickupLedger não tem "esquecer": reescreve sem eles)
        const kept = ctx.ledger.serialize();
        delete kept[ABBOT_KEY];
        delete kept[ABBOT_SEAL_KEY];
        delete kept[ABBOT_CHAPTER_KEY];
        ctx.ledger.restore(kept);
        m.director.stage = 'idle';
        m.director.reset();
      },
      vencer: () => {
        if (m.director.stage === 'fight') {
          m.director.jumpTo(3);
          m.abbot.hp = 0;
        }
      },
      info: '',
    };
    f.add(state, 'f1').name('Pular para a fase 1');
    f.add(state, 'f2').name('Pular para a fase 2');
    f.add(state, 'f3').name('Pular para a fase 3');
    f.add(m.abbot, 'hp', 0, m.abbot.maxHp, 1).name('Vida').listen();
    f.add(m.abbot, 'invincible').name('Invencível');
    f.add(state, 'reiniciar').name('Reiniciar a luta');
    f.add(state, 'vencer').name('Vencer agora');
    const info = f.add(state, 'info').name('Estado').disable();
    const tick = (): void => {
      if (this.m !== m) return;
      state.info = m.director.describe();
      info.updateDisplay();
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    f.close();
  }

  private pendingDebug: GUI | null = null;

  // ---------------------------------------------------------------- partes

  /** A Nagi para o diretor (null fora do jogo ou morta). */
  private foe(ctx: FeatureContext): BossFoe | null {
    if (!ctx.playing || ctx.health.dead) return null;
    const f = ctx.player.feet;
    return {
      x: f.x,
      y: f.y,
      z: f.z,
      radius: playerConfig.radius,
      height: 2 * (ctx.player.collider.halfHeight() + playerConfig.radius),
      dodging: ctx.player.dodging,
      defense: ctx.player.defense,
      inside: this.m!.director.inside(f.x, f.z),
    };
  }

  /** O selo do piso, o escombro e o colisor dele conforme a luta. */
  private syncHall(ctx: FeatureContext): void {
    const m = this.m!;
    const { director, arena } = m;
    for (const s of m.seals) s.visible = !director.sealBroken;
    for (const r of m.rubbles) r.visible = !director.shortcut;
    if (!director.shortcut && !m.rubbleCollider && arena.hall) {
      const r = HALL.rubble;
      const at = pieceToWorld(arena.hall, r.x, r.z);
      const rot = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), arena.hall.yaw);
      m.rubbleCollider = ctx.physics.world.createCollider(
        RAPIER.ColliderDesc.cuboid(r.halfX, r.height / 2, r.halfZ)
          .setTranslation(at.x, arena.hall.y + r.height / 2, at.z)
          .setRotation({ x: rot.x, y: rot.y, z: rot.z, w: rot.w }),
      );
    } else if (director.shortcut && m.rubbleCollider) {
      ctx.physics.world.removeCollider(m.rubbleCollider, false);
      m.rubbleCollider = null;
    }
  }

  /** "Tocar o sino": a Nagi puxa o tronco, ele bate, e a água do salão baixa um degrau. */
  private ring(ctx: FeatureContext, m: Mounted, rig: BellRig): void {
    if (rig.t >= 0 || !m.director.canRing(rig.index)) return;
    // O balanço começa com o gesto (o badalo vem junto com o puxão)
    rig.t = 0;
    const b = m.arena.bells[rig.index];
    ctx.nagiAct('ring', b, () => {
      // Recusado na deixa (a fase mudou no meio do puxão): sem o som, e o sino volta ao repouso
      if (!m.director.ringBell(rig.index)) {
        rig.t = SUNKEN_BELL.swing + 1;
        return;
      }
      const feet = ctx.player.feet;
      ctx.ambience.shot(BELL_SHOT, b.x, b.z, ctx.hearing, Math.hypot(b.x - feet.x, b.z - feet.z));
    });
  }

  /** Passou por cima do selo de tinta: vale na hora (uma pincelada a mais), com o gesto de pegar. */
  private pickSeal(ctx: FeatureContext, m: Mounted): void {
    const { x, z } = m.arena.center;
    const f = ctx.player.feet;
    if (Math.hypot(f.x - x, f.z - z) > SEAL_REACH || Math.abs(f.y - ctx.world.terrain.heightAt(x, z)) > 1.6) return;
    ctx.ledger.claim(ABBOT_SEAL_KEY);
    takeInstant({ health: ctx.health, inventory: ctx.inventory }, 'ink-seal', 1);
    ctx.notify(`+1 ${itemDef('ink-seal')?.name ?? 'Selo de tinta'}`);
    ctx.confirm();
    ctx.nagiAct('pickup', null, () => {}, 'ink-seal');
    ctx.save();
  }

  /** Os sons e os efeitos do corpo dele. */
  private event(ctx: FeatureContext, m: Mounted, e: AbbotEvent): void {
    const s = ctx.sounds;
    const fx = m.fx;
    const surface = Math.max(m.arena.floor, ctx.waters.levelOf(HALL.water));
    const wet = surface - m.arena.floor > 0.3;
    switch (e.kind) {
      case 'windup':
        return s.abbot('windup');
      case 'swing':
        return s.abbot('swing');
      case 'leap':
        return s.abbot('swing', 0.7);
      case 'land':
        s.abbot('land');
        return fx.splash(e.x, surface, e.z, 1.6);
      case 'hit':
        // O som do acerto sai em fixedUpdate, só quando o dano valeu (a invencibilidade recusa)
        return;
      case 'hurt':
        s.abbot('hurt', 0.6 + 0.4 * e.strength);
        if (wet) fx.splash(e.x, surface, e.z, 0.5);
        return;
      case 'guard':
        // O cajado atravessado: as argolas chacoalham (o aviso que se ouve)
        return s.abbot('windup', 0.7);
      case 'parry':
        // A lâmina no cajado de ferro: o baque da madeira e o tinido do aço
        s.training('thwack');
        s.kunai('ground', 0.9);
        fx.splash(e.x, surface, e.z, 0.35);
        if (!m.toldGuard) {
          m.toldGuard = true;
          ctx.say(ABBOT_TEXT.guard);
        }
        return;
      case 'veil':
        s.abbot('veil');
        fx.veilFlash();
        if (!m.toldVeil) {
          m.toldVeil = true;
          ctx.say(ABBOT_TEXT.veil);
        }
        return;
      case 'shrug':
        s.abbot('veil', 0.4);
        return fx.splash(e.x, surface, e.z, 0.4);
      case 'bell':
        return s.abbot('bell');
      case 'seal':
        s.abbot('land');
        s.abbot('bell', 0.6);
        return fx.splash(e.x, surface, e.z, 2);
      case 'sink':
        s.abbot('dive');
        return fx.splash(e.x, surface, e.z, 1.2);
      case 'emerge':
        s.abbot('emerge');
        if (!m.toldJet && ctx.mogu) {
          m.toldJet = true;
          ctx.say(ABBOT_TEXT.jet);
        }
        return fx.splash(e.x, surface, e.z, 2.2);
      case 'crack':
        s.abbot('defeat');
        ctx.say(ABBOT_TEXT.defeat);
        return fx.dissolve(m.abbot);
      case 'gone':
        return;
    }
  }

  /** O que muda no salão e na tela com a luta. */
  private news(ctx: FeatureContext, m: Mounted, n: BossNews): void {
    switch (n) {
      case 'intro':
        m.toldVeil = m.toldGuard = m.toldParry = m.toldJet = false;
        ctx.say(ABBOT_TEXT.intro);
        return;
      case 'veilOff':
        ctx.say(ABBOT_TEXT.kneel);
        return;
      case 'sealBroken':
        ctx.say(ABBOT_TEXT.seal);
        return;
      case 'defeated':
        // O registro já guardou: salva agora (morrer ou fechar o jogo não o traz de volta)
        ctx.save();
        return;
      case 'gone':
        ctx.save();
        return;
      case 'coda':
        // O fim do templo: a luz subiu e a música fechou (o diretor conta o tempo, só jogando)
        this.onDefeated?.();
        return;
      case 'reset':
        for (const rig of m.bells) rig.t = -1;
        m.fx.clear();
        return;
    }
  }
}

/**
 * Os efeitos da luta, simples e baratos: a onda em anel do salto, a marca de onde ele vai cair ou
 * emergir, as bolhas debaixo d'água, o véu d'água em volta dele, os respingos, a luz ciano do rio que
 * o leva na derrota e o selo de tinta que fica no chão.
 */
class BossFx {
  readonly root = new THREE.Group();
  private readonly wave: THREE.Mesh;
  private readonly mark: THREE.Mesh;
  private readonly veil: THREE.Mesh;
  private veilAmount = 0;
  private veilKick = 0;
  private readonly splashes: { mesh: THREE.Mesh; t: number; size: number }[] = [];
  private readonly motes: THREE.Points;
  private readonly moteVel: Float32Array;
  private moteTime = -1;
  private readonly light = new THREE.PointLight(0x7fe0d8, 0, 14, 1.6);
  private readonly seal = new THREE.Group();
  private readonly geometries: THREE.BufferGeometry[] = [];
  private readonly materials: THREE.Material[] = [];

  constructor(sealModel: GLTF | null) {
    this.root.name = 'abade-fx';
    const flat = (inner: number, color: number, opacity: number): THREE.Mesh => {
      const geo = new THREE.RingGeometry(inner, 1, 56).rotateX(-Math.PI / 2);
      const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide });
      this.geometries.push(geo);
      this.materials.push(mat);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.visible = false;
      mesh.renderOrder = 2;
      this.root.add(mesh);
      return mesh;
    };
    this.wave = flat(0.82, 0xdde8e4, 0.7);
    this.mark = flat(0.9, 0xb9cfca, 0.5);
    const veilGeo = new THREE.SphereGeometry(1, 20, 14);
    const veilMat = new THREE.MeshBasicMaterial({ color: 0x9cbcbc, transparent: true, opacity: 0, depthWrite: false });
    this.geometries.push(veilGeo);
    this.materials.push(veilMat);
    this.veil = new THREE.Mesh(veilGeo, veilMat);
    this.veil.visible = false;
    this.root.add(this.veil);
    // A luz que o leva: pontinhos ciano que sobem do corpo
    const N = 160;
    const motesGeo = new THREE.BufferGeometry();
    motesGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    const motesMat = new THREE.PointsMaterial({ color: 0x8ff0e6, size: 0.09, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    this.geometries.push(motesGeo);
    this.materials.push(motesMat);
    this.motes = new THREE.Points(motesGeo, motesMat);
    this.motes.visible = false;
    this.moteVel = new Float32Array(N * 3);
    this.root.add(this.motes, this.light);
    // O selo de tinta no chão
    if (sealModel) {
      const model = sealModel.scene.clone(true);
      const box = new THREE.Box3().setFromObject(model);
      const size = Math.max(...box.getSize(new THREE.Vector3()).toArray()) || 1;
      model.scale.setScalar(0.42 / size);
      model.position.sub(box.getCenter(new THREE.Vector3()).multiplyScalar(0.42 / size));
      this.seal.add(model);
    } else {
      const geo = new THREE.CylinderGeometry(0.16, 0.16, 0.06, 18);
      const mat = new THREE.MeshLambertMaterial({ color: 0x6a1f1a });
      this.geometries.push(geo);
      this.materials.push(mat);
      this.seal.add(new THREE.Mesh(geo, mat));
    }
    const glow = new THREE.PointLight(0xffc88a, 0.8, 3.5, 2);
    glow.position.y = 0.3;
    this.seal.add(glow);
    this.seal.visible = false;
    this.root.add(this.seal);
  }

  /** Um respingo na água (ou poeira no chão): um anel que abre e some. */
  splash(x: number, y: number, z: number, size: number): void {
    let s = this.splashes.find((p) => p.t >= 1);
    if (!s) {
      const geo = new THREE.RingGeometry(0.7, 1, 40).rotateX(-Math.PI / 2);
      const mat = new THREE.MeshBasicMaterial({ color: 0xe6eeea, transparent: true, opacity: 0.6, depthWrite: false, side: THREE.DoubleSide });
      this.geometries.push(geo);
      this.materials.push(mat);
      s = { mesh: new THREE.Mesh(geo, mat), t: 1, size };
      s.mesh.renderOrder = 2;
      this.root.add(s.mesh);
      this.splashes.push(s);
    }
    s.t = 0;
    s.size = size;
    s.mesh.position.set(x, y + 0.04, z);
    s.mesh.visible = true;
  }

  /** O golpe bateu no véu: a água em volta dele brilha um instante. */
  veilFlash(): void {
    this.veilKick = 1;
  }

  /** A derrota: a luz ciano sobe do corpo dele. */
  dissolve(abbot: Abbot): void {
    const pos = this.motes.geometry.getAttribute('position') as THREE.BufferAttribute;
    const p = abbot.position;
    for (let i = 0; i < pos.count; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = Math.random() * 0.5;
      pos.setXYZ(i, p.x + Math.cos(a) * r, p.y + 0.2 + Math.random() * 1.6, p.z + Math.sin(a) * r);
      this.moteVel[i * 3] = Math.cos(a) * 0.15;
      this.moteVel[i * 3 + 1] = 0.5 + Math.random() * 1.1;
      this.moteVel[i * 3 + 2] = Math.sin(a) * 0.15;
    }
    pos.needsUpdate = true;
    this.moteTime = 0;
    this.motes.visible = true;
    this.light.position.set(p.x, p.y + 1.2, p.z);
  }

  /** Esquece o que estava no ar (a luta recomeçou). */
  clear(): void {
    this.wave.visible = false;
    this.mark.visible = false;
    for (const s of this.splashes) {
      s.t = 1;
      s.mesh.visible = false;
    }
    this.moteTime = -1;
    this.motes.visible = false;
    this.light.intensity = 0;
  }

  update(dt: number, time: number, abbot: Abbot, surface: number, seal: { x: number; y: number; z: number } | null): void {
    // A onda do salto
    const w = abbot.wave;
    this.wave.visible = !!w;
    if (w) {
      this.wave.position.set(w.x, Math.max(w.y, surface) + 0.05, w.z);
      this.wave.scale.setScalar(w.radius + cfg.slam.waveWidth / 2);
      (this.wave.material as THREE.MeshBasicMaterial).opacity = 0.75 * (1 - w.radius / cfg.slam.waveReach);
    }
    // A marca: onde o salto vai cair (no preparo e no ar) e as bolhas de onde ele vai emergir
    const p = abbot.position;
    const slamming = abbot.act === 'slam' && abbot.t < cfg.slam.windup + cfg.slam.air;
    const under = abbot.act === 'under' || abbot.act === 'sink';
    this.mark.visible = slamming || under;
    if (slamming) {
      this.mark.position.set(abbot.aim.x, surface + 0.05, abbot.aim.z);
      this.mark.scale.setScalar(cfg.slam.impact);
      (this.mark.material as THREE.MeshBasicMaterial).opacity = 0.25 + 0.3 * abbot.telegraph + 0.15 * Math.sin(time * 14);
    } else if (under) {
      const left = cfg.dive.under - (abbot.act === 'under' ? abbot.t : 0);
      const grow = abbot.act === 'under' ? Math.min(1, abbot.t / cfg.dive.under) : 0;
      this.mark.position.set(p.x, surface + 0.05, p.z);
      this.mark.scale.setScalar(cfg.dive.radius * (0.4 + 0.6 * grow) + 0.1 * noise.noise2(time * 3, 1.7));
      (this.mark.material as THREE.MeshBasicMaterial).opacity = left < cfg.dive.warn ? 0.55 + 0.25 * Math.sin(time * 22) : 0.3;
      if (Math.random() < dt * 14) this.splash(p.x + (Math.random() - 0.5) * 1.6, surface, p.z + (Math.random() - 0.5) * 1.6, 0.25);
    }
    // O véu: uma casca d'água em volta dele, que ondula (Perlin) e brilha quando apanha
    this.veilAmount += ((abbot.veil && abbot.object.visible ? 1 : 0) - this.veilAmount) * (1 - Math.exp(-dt * 3));
    this.veilKick = Math.max(0, this.veilKick - dt * 2.5);
    this.veil.visible = this.veilAmount > 0.01;
    if (this.veil.visible) {
      const wob = noise.noise2(time * 0.8, 5.5) * 0.08;
      const h = abbot.height;
      this.veil.position.set(p.x, p.y + h * 0.5, p.z);
      this.veil.scale.set(cfg.radius * 2 + wob, h * 0.62 - wob, cfg.radius * 2 - wob);
      (this.veil.material as THREE.MeshBasicMaterial).opacity = this.veilAmount * (0.12 + 0.25 * this.veilKick);
    }
    // Os respingos
    for (const s of this.splashes) {
      if (s.t >= 1) continue;
      s.t = Math.min(1, s.t + dt / 0.7);
      s.mesh.scale.setScalar(s.size * (0.3 + 0.9 * Math.sqrt(s.t)));
      (s.mesh.material as THREE.MeshBasicMaterial).opacity = 0.6 * (1 - s.t);
      if (s.t >= 1) s.mesh.visible = false;
    }
    // A luz do rio subindo
    if (this.moteTime >= 0) {
      this.moteTime += dt;
      const pos = this.motes.geometry.getAttribute('position') as THREE.BufferAttribute;
      for (let i = 0; i < pos.count; i++) {
        const sway = noise.noise2(i * 0.37, time * 0.6) * 0.4;
        pos.setXYZ(i, pos.getX(i) + (this.moteVel[i * 3] + sway) * dt, pos.getY(i) + this.moteVel[i * 3 + 1] * dt, pos.getZ(i) + (this.moteVel[i * 3 + 2] - sway) * dt);
      }
      pos.needsUpdate = true;
      const life = cfg.defeat.fade - cfg.defeat.crack + 2;
      const k = this.moteTime / life;
      (this.motes.material as THREE.PointsMaterial).opacity = Math.min(1, this.moteTime * 2) * (1 - k);
      this.light.intensity = 3 * Math.sin(Math.PI * Math.min(1, k));
      if (k >= 1) {
        this.moteTime = -1;
        this.motes.visible = false;
        this.light.intensity = 0;
      }
    }
    // O selo de tinta que ele deixou: girando devagar, subindo e descendo
    this.seal.visible = !!seal;
    if (seal) {
      this.seal.position.set(seal.x, Math.max(seal.y, surface) + 0.55 + 0.06 * Math.sin(time * 2), seal.z);
      this.seal.rotation.y = time * 1.1;
    }
  }

  dispose(): void {
    this.root.removeFromParent();
    for (const g of this.geometries) g.dispose();
    for (const m of this.materials) m.dispose();
  }
}

/** A feature registrada em world/game-features.ts. */
export const ABBOT_FEATURE = new AbbotFeature();
