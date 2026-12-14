import * as THREE from 'three';
import type GUI from 'lil-gui';
import type { AmbientShot } from '../core/ambience';
import type { RAPIER } from '../core/physics';
import { itemDef } from '../data/items';
import { text } from '../ui/strings';
import type { FeatureContext, FeatureInteraction, MapFeature } from './map-features';
import type { MapDefinition } from './maps/map-definition';
import type { BalanceDef, ChestDef, MechanismDef, SluiceBellDef, SluiceGateDef } from './mechanism-defs';
import type { PickupLedger } from './pickups';
import { doorOpen, templeDoors } from './temple-doors';
import { lidAngle } from './tide-chest';
import { bellAngle, pivotNodes, strikerAngle } from './tide-bells';
import { fromSite, type Site, type SitePiece } from './village-layout';

/**
 * Os mecanismos das dungeons (world/mechanism-defs.ts) com vida: sinos de comporta, a balança do
 * recipiente, comportas e baús. O mapa declara cada um em `MapDefinition.mechanisms`, apontando a
 * peça pelo `tag`; o estado que dura (comporta aberta, baú aberto) vai no registro de itens pegos
 * pela chave `${mapa}/${tag}`, e o nível das águas no WaterLevels. Sem o .glb, a lógica e os
 * colisores funcionam igual: só não há nó para girar.
 *
 * As medidas dos nós abaixo são do script de cada modelo (tools/blender/build-sunken-bell.py,
 * build-sluice-balance.py, build-temple-ruins.py): trocar aqui se o modelo mudar.
 */
export const SUNKEN_BELL = {
  /** A Nagi fica a isto (m) à frente do meio da peça, olhando para o sino. */
  stand: 1.8,
  /** Até onde (m) do lugar dela o botão oferece "Tocar o sino". */
  reach: 1.6,
  /**
   * Pivôs (espaço da peça) do tronco suspenso e do sino, os dois em x (build-sunken-bell.py:
   * STRIKER_PIVOT_Y/Z e BELL_PIVOT_Y). Negativo puxa o tronco para ela, positivo leva ao sino (encosta
   * em ≈ +2°); o sino positivo leva a boca para trás. Os mesmos sinais de TIDE_BELL.
   */
  striker: { node: 'sunken-bell_striker', y: 2.52, z: 0.93 },
  bell: { node: 'sunken-bell_bell', y: 2.0, z: 0 },
  /** Quanto dura o balanço (s) depois da batida: não toca de novo antes. */
  swing: 6,
  /** Segundos para a água chegar, se o mapa não disser. */
  rush: 6,
  label: 'Tocar o sino',
};

export const SLUICE_BALANCE = {
  /** O travessão gira em x no pivô do poste; positivo baixa a ponta da frente (o recipiente). */
  beam: { node: 'sluice-balance_beam', y: 1.6, z: 0 },
  /** Onde fica o recipiente (espaço da peça, travessão nivelado): a distância do Mogu conta daqui. */
  basin: { x: 0, z: 1.3 },
  /** O alcance padrão (m) do Mogu ao recipiente. */
  reach: 2.5,
  /** O travessão todo abaixado (graus) e quanto dele os despejos mostram antes de encher. */
  tilt: 16,
  partial: 0.35,
  /** Quão rápido o travessão vai para o ângulo novo (1/s). */
  ease: 2.2,
  /** Segundos para a água correr, se o mapa não disser. */
  rush: 6,
  partialLine: 'Desceu um pouco… precisa de mais água.',
  fullLine: 'Pesou. A comporta está subindo!',
};

export const SLUICE_GATE = {
  panel: 'sluice-gate_panel',
  /** O vão da comporta (m) e a espessura do colisor da tábua. */
  size: { width: 2.4, height: 2.6, thick: 0.3 },
  /** Quanto a tábua sobe (m) e em quanto tempo (s). */
  rise: 2.6,
  riseTime: 2,
};

export const TEMPLE_CHEST = {
  /** A tampa gira em x na dobradiça de trás, no topo (espaço do baú); negativo abre. */
  lid: { node: 'temple-chest_lid', y: 0.62, z: -0.32 },
  open: -105,
  openTime: 1.2,
  /** A Nagi fica a isto (m) à frente do meio do baú. */
  stand: 0.95,
  reach: 1.2,
  label: 'Abrir o baú',
};

/** O som do sino de comporta (core/ambience.ts). */
const BELL_SHOT: AmbientShot = 'sunkenBell';

/** Um mecanismo achado no mapa: a definição, a peça pelo tag, onde fica e a chave no registro. */
export interface PlacedMechanism<D extends MechanismDef = MechanismDef> {
  def: D;
  site: Site;
  piece: SitePiece;
  x: number;
  y: number;
  z: number;
  yaw: number;
  /** `${mapa}/${tag}` no registro de itens pegos. */
  key: string;
}

/** Os mecanismos do mapa com a peça de cada um (os que apontam para um tag que não existe ficam de fora, com aviso). */
export function placeMechanisms(def: MapDefinition): PlacedMechanism[] {
  const out: PlacedMechanism[] = [];
  for (const m of def.mechanisms ?? []) {
    let found: { site: Site; piece: SitePiece } | null = null;
    for (const site of def.sites) {
      const piece = site.pieces.find((p) => p.tag === m.tag);
      if (piece) found = { site, piece };
      if (found) break;
    }
    if (!found) {
      console.warn(`O mecanismo "${m.tag}" de ${def.name} não tem peça com esse tag`);
      continue;
    }
    const { site, piece } = found;
    const at = fromSite(site, piece.dx ?? 0, piece.dz ?? 0);
    out.push({ def: m, site, piece, x: at.x, y: piece.y ?? def.siteHeight(site), z: at.z, yaw: site.yaw + (piece.dyaw ?? 0), key: `${def.id}/${m.tag}` });
  }
  return out;
}

/** Um ponto (lx, lz) do espaço da peça levado para o mundo. */
function local(m: PlacedMechanism, lx: number, lz: number): { x: number; z: number } {
  const c = Math.cos(m.yaw);
  const s = Math.sin(m.yaw);
  return { x: m.x + lx * c + lz * s, z: m.z - lx * s + lz * c };
}

/**
 * O próximo nível do ciclo de um sino de comporta: o que vem depois do mais perto de `current`
 * (o pedido de agora), dando a volta no fim.
 */
export function nextBellLevel(levels: readonly number[], current: number): number {
  if (levels.length === 0) return current;
  let at = 0;
  for (let i = 1; i < levels.length; i++) if (Math.abs(levels[i] - current) < Math.abs(levels[at] - current)) at = i;
  return levels[(at + 1) % levels.length];
}

/** Tira uma chave do registro (o debug fechando a porta, resetando os mecanismos). */
export function forgetKey(ledger: PickupLedger, key: string): void {
  const data = ledger.serialize();
  if (!(key in data)) return;
  delete data[key];
  ledger.restore(data);
}

const smooth = (t: number): number => {
  const k = Math.min(1, Math.max(0, t));
  return k * k * (3 - 2 * k);
};

interface BellRig {
  m: PlacedMechanism<SluiceBellDef>;
  stand: { x: number; z: number };
  strikers: THREE.Object3D[];
  bells: THREE.Object3D[];
  /** Segundos desde o puxão; −1 = parado. */
  t: number;
}

interface BalanceRig {
  m: PlacedMechanism<BalanceDef>;
  beams: THREE.Object3D[];
  /** O ângulo agora (graus); NaN = ainda não posto (o primeiro quadro põe sem animar). */
  angle: number;
}

interface GateRig {
  m: PlacedMechanism<SluiceGateDef>;
  panels: { node: THREE.Object3D; y: number }[];
  collider: RAPIER.Collider | null;
  /** Segundos desde que começou a subir; −1 = fechada. */
  t: number;
}

interface ChestRig {
  m: PlacedMechanism<ChestDef>;
  stand: { x: number; z: number };
  lids: THREE.Object3D[];
  t: number;
}

/**
 * A feature dos mecanismos (world/map-features.ts). O quanto já foi despejado em cada balança vai
 * no save (`fillsSnapshot`/`restoreFills`; some com "Jogo novo"); cheia, a balança fica cheia pelo registro.
 */
export class TempleMechanisms implements MapFeature {
  readonly id = 'templo-mecanismos';
  private bells: BellRig[] = [];
  private balances: BalanceRig[] = [];
  private gates: GateRig[] = [];
  private chests: ChestRig[] = [];
  /** O despejado em cada balança ainda não cheia, por `${mapa}/${tag}` (fração de um prato cheio). */
  private readonly fills = new Map<string, number>();
  private debugFolder: GUI | null = null;

  load(ctx: FeatureContext): void {
    this.clear(ctx);
    const holderOf = (m: PlacedMechanism): THREE.Object3D | undefined => ctx.world.pieceObject(m.piece);
    for (const m of placeMechanisms(ctx.world.def)) {
      const holder = holderOf(m);
      switch (m.def.kind) {
        case 'sluice-bell': {
          const bell = m as PlacedMechanism<SluiceBellDef>;
          this.bells.push({
            m: bell,
            stand: local(m, 0, SUNKEN_BELL.stand),
            strikers: holder ? pivotNodes(holder, SUNKEN_BELL.striker) : [],
            bells: holder ? pivotNodes(holder, SUNKEN_BELL.bell) : [],
            t: -1,
          });
          break;
        }
        case 'balance':
          this.balances.push({ m: m as PlacedMechanism<BalanceDef>, beams: holder ? pivotNodes(holder, SLUICE_BALANCE.beam) : [], angle: Number.NaN });
          break;
        case 'sluice-gate': {
          const rig: GateRig = {
            m: m as PlacedMechanism<SluiceGateDef>,
            panels: holder ? holder.getObjectsByProperty('name', SLUICE_GATE.panel).map((node) => ({ node, y: node.position.y })) : [],
            collider: null,
            t: -1,
          };
          // Começa fechada (o registro do save ainda pode chegar): `update` abre a que já abriu
          rig.collider = addPanelCollider(ctx, rig.m);
          this.gates.push(rig);
          break;
        }
        case 'chest':
          this.chests.push({
            m: m as PlacedMechanism<ChestDef>,
            stand: local(m, 0, TEMPLE_CHEST.stand),
            lids: holder ? pivotNodes(holder, TEMPLE_CHEST.lid) : [],
            t: -1,
          });
          break;
      }
    }
  }

  unload(ctx: FeatureContext): void {
    this.clear(ctx);
    this.debugFolder?.destroy();
    this.debugFolder = null;
  }

  reset(): void {
    this.fills.clear();
  }

  /** Para o save: o despejado em cada balança ainda não cheia (as cheias já estão no registro). */
  fillsSnapshot(): Record<string, number> {
    return Object.fromEntries(this.fills);
  }

  /** Continuar o jogo salvo: as balanças pela metade voltam como estavam (o que havia na memória some). */
  restoreFills(data: Record<string, number> | null | undefined): void {
    this.fills.clear();
    for (const [key, fill] of Object.entries(data ?? {})) if (fill > 0) this.fills.set(key, fill);
    // O travessão vai ao ângulo novo sem animar
    for (const rig of this.balances) rig.angle = Number.NaN;
  }

  update(ctx: FeatureContext, dt: number): void {
    const now = Date.now();
    const taken = (key: string): boolean => ctx.ledger.isTaken(key, now);
    for (const rig of this.bells) {
      if (rig.t < 0) continue;
      rig.t += dt;
      const done = rig.t > SUNKEN_BELL.swing;
      const striker = done ? 0 : THREE.MathUtils.degToRad(strikerAngle(rig.t));
      const bell = done ? 0 : THREE.MathUtils.degToRad(bellAngle(rig.t));
      for (const p of rig.strikers) p.rotation.x = striker;
      for (const p of rig.bells) p.rotation.x = bell;
      if (done) rig.t = -1;
    }
    for (const rig of this.balances) {
      const target = this.balanceAngle(rig, taken(rig.m.key));
      rig.angle = Number.isNaN(rig.angle) ? target : rig.angle + (target - rig.angle) * (1 - Math.exp(-SLUICE_BALANCE.ease * dt));
      for (const beam of rig.beams) beam.rotation.x = THREE.MathUtils.degToRad(rig.angle);
    }
    for (const rig of this.gates) {
      if (taken(rig.m.key)) {
        // Aberta pelo save (ou pelo debug): já fica em cima, sem animar
        if (rig.t < 0) rig.t = SLUICE_GATE.riseTime;
        else rig.t = Math.min(SLUICE_GATE.riseTime, rig.t + dt);
        // A tábua já passou da cabeça da Nagi: o vão está livre
        if (rig.t >= SLUICE_GATE.riseTime * 0.75) removeCollider(ctx, rig);
      } else {
        rig.t = -1;
        if (!rig.collider) rig.collider = addPanelCollider(ctx, rig.m);
      }
      const rise = rig.t < 0 ? 0 : SLUICE_GATE.rise * smooth(rig.t / SLUICE_GATE.riseTime);
      for (const p of rig.panels) p.node.position.y = p.y + rise;
    }
    for (const rig of this.chests) {
      if (taken(rig.m.key)) {
        if (rig.t < 0) rig.t = TEMPLE_CHEST.openTime;
        else rig.t = Math.min(TEMPLE_CHEST.openTime, rig.t + dt);
      } else rig.t = -1;
      const angle = rig.t < 0 ? 0 : THREE.MathUtils.degToRad(lidAngle(rig.t, TEMPLE_CHEST.open, TEMPLE_CHEST.openTime));
      for (const lid of rig.lids) lid.rotation.x = angle;
    }
  }

  interaction(ctx: FeatureContext): FeatureInteraction | null {
    const feet = ctx.player.feet;
    const now = Date.now();
    let best: FeatureInteraction | null = null;
    let bestD = Infinity;
    const offer = (stand: { x: number; z: number }, reach: number, make: () => FeatureInteraction): void => {
      const d = Math.hypot(stand.x - feet.x, stand.z - feet.z);
      if (d <= reach && d < bestD) [best, bestD] = [make(), d];
    };
    for (const rig of this.bells) {
      if (rig.t >= 0 || ctx.waters.moving(rig.m.def.water)) continue;
      const { m } = rig;
      offer(rig.stand, SUNKEN_BELL.reach, () => ({
        stand: rig.stand,
        at: new THREE.Vector3(m.x, m.y + 2.9, m.z),
        look: new THREE.Vector3(m.x, m.y + 1.3, m.z),
        label: SUNKEN_BELL.label,
        run: () => this.ring(ctx, rig),
      }));
    }
    for (const rig of this.chests) {
      if (rig.t >= 0 || ctx.ledger.isTaken(rig.m.key, now)) continue;
      const { m } = rig;
      offer(rig.stand, TEMPLE_CHEST.reach, () => ({
        stand: rig.stand,
        at: new THREE.Vector3(m.x, m.y + 1.4, m.z),
        look: new THREE.Vector3(m.x, m.y + 0.5, m.z),
        label: TEMPLE_CHEST.label,
        run: () => this.openChest(ctx, rig),
      }));
    }
    return best;
  }

  moguSpill(ctx: FeatureContext, at: THREE.Vector3, amount: number): void {
    const now = Date.now();
    for (const rig of this.balances) {
      const { m } = rig;
      if (ctx.ledger.isTaken(m.key, now)) continue;
      const basin = local(m, SLUICE_BALANCE.basin.x, SLUICE_BALANCE.basin.z);
      if (Math.hypot(at.x - basin.x, at.z - basin.z) > (m.def.reach ?? SLUICE_BALANCE.reach)) continue;
      const fill = (this.fills.get(m.key) ?? 0) + amount;
      this.fills.set(m.key, fill);
      if (fill >= m.def.needs - 1e-6) this.fillBalance(ctx, rig);
      else ctx.say(SLUICE_BALANCE.partialLine);
      return;
    }
  }

  /** O quanto já foi despejado nesta balança (fração de um prato); cheia, `needs`. */
  fillOf(ctx: FeatureContext, tag: string): number {
    const rig = this.balances.find((r) => r.m.def.tag === tag);
    if (!rig) return 0;
    return ctx.ledger.isTaken(rig.m.key, Date.now()) ? rig.m.def.needs : (this.fills.get(rig.m.key) ?? 0);
  }

  /** Volta os mecanismos deste mapa ao começo: comportas fechadas, baús fechados, balanças vazias, águas no início. */
  resetMap(ctx: FeatureContext): void {
    for (const m of placeMechanisms(ctx.world.def)) {
      forgetKey(ctx.ledger, m.key);
      this.fills.delete(m.key);
    }
    for (const rig of this.balances) rig.angle = Number.NaN;
    ctx.waters.reset();
  }

  addDebug(gui: GUI, ctx: FeatureContext): void {
    this.debugFolder?.destroy();
    const f = gui.addFolder('Templo');
    this.debugFolder = f;
    f.close();
    for (const id of ctx.waters.ids) {
      const range = ctx.waters.range(id)!;
      const water = {
        get level(): number {
          return ctx.waters.levelOf(id);
        },
        set level(v: number) {
          ctx.waters.set(id, v);
        },
      };
      f.add(water, 'level', range.min, range.max, 0.01).name(`Água: ${id} (m)`).listen();
    }
    f.add({ key: () => ctx.inventory.add('temple-key', 1) }, 'key').name('Dar a chave do templo');
    f.add({ shoes: () => ctx.inventory.add('mizugumo', 1) }, 'shoes').name('Dar os mizugumo');
    f.add(
      {
        open: () => {
          for (const d of templeDoors(ctx.world.def)) if (d.gate.lock) ctx.ledger.claim(d.gate.lock.key);
        },
      },
      'open',
    ).name('Abrir as portas do mapa');
    f.add(
      {
        close: () => {
          for (const d of templeDoors(ctx.world.def)) if (d.gate.lock && doorOpen(d.gate, ctx.ledger)) forgetKey(ctx.ledger, d.gate.lock.key);
        },
      },
      'close',
    ).name('Trancar as portas do mapa');
    f.add({ reset: () => this.resetMap(ctx) }, 'reset').name('Resetar os mecanismos do mapa');
  }

  /** O alvo do travessão (graus): cheia, todo abaixado; senão, um pouco a cada despejo. */
  private balanceAngle(rig: BalanceRig, full: boolean): number {
    if (full) return SLUICE_BALANCE.tilt;
    const k = Math.min(1, (this.fills.get(rig.m.key) ?? 0) / Math.max(1e-6, rig.m.def.needs));
    return SLUICE_BALANCE.tilt * SLUICE_BALANCE.partial * k;
  }

  /** "Tocar o sino": a Nagi puxa o tronco, ele bate, e a água vai ao próximo nível do ciclo. */
  private ring(ctx: FeatureContext, rig: BellRig): void {
    const { m } = rig;
    if (rig.t >= 0 || ctx.waters.moving(m.def.water)) return;
    rig.t = 0;
    ctx.nagiAct('ring', m, () => {
      const feet = ctx.player.feet;
      ctx.ambience.shot(BELL_SHOT, m.x, m.z, ctx.hearing, Math.hypot(m.x - feet.x, m.z - feet.z));
      ctx.waters.target(m.def.water, nextBellLevel(m.def.levels, ctx.waters.targetOf(m.def.water)), m.def.rush ?? SUNKEN_BELL.rush);
    });
  }

  /** A balança encheu: o travessão desce, a comporta sobe, a água corre, e fica assim (registro). */
  private fillBalance(ctx: FeatureContext, rig: BalanceRig): void {
    const { m } = rig;
    const map = ctx.world.def.id;
    ctx.ledger.claim(m.key);
    this.fills.delete(m.key);
    if (m.def.opens) {
      const key = `${map}/${m.def.opens}`;
      ctx.ledger.claim(key);
      // Esta, sim, anima: começa a subir agora (as abertas pelo save já aparecem em cima)
      const gate = this.gates.find((g) => g.m.key === key);
      if (gate && gate.t < 0) gate.t = 0;
      const at = gate?.m ?? m;
      const feet = ctx.player.feet;
      ctx.ambience.shot('pulley', at.x, at.z, ctx.hearing, Math.hypot(at.x - feet.x, at.z - feet.z));
    }
    if (m.def.water && m.def.to !== undefined) ctx.waters.target(m.def.water, m.def.to, m.def.rush ?? SLUICE_BALANCE.rush);
    ctx.say(SLUICE_BALANCE.fullLine);
    ctx.save();
  }

  /** "Abrir o baú": dá o item e fica aberto. Com `dry`, só abre com a água baixa o bastante. */
  private openChest(ctx: FeatureContext, rig: ChestRig): void {
    const { m } = rig;
    if (rig.t >= 0 || ctx.ledger.isTaken(m.key, Date.now())) return;
    const opens = m.def.dry === undefined || ctx.world.waterDepthAt(m.x, m.y, m.z) < m.def.dry;
    // O baú aberto e o item na mochila vão juntos, já, e já para o save: pausar (ou a aba sair da
    // frente) no meio do gesto salvaria o baú aberto sem o item, e ele não abre de novo. O gesto é só
    // a cena; `add` devolve o que não coube: 0 = guardou
    const got = opens && ctx.inventory.add(m.def.item, 1) === 0;
    if (opens) {
      ctx.ledger.claim(m.key);
      rig.t = 0;
      ctx.save();
    }
    ctx.nagiAct(
      'pickup',
      m,
      () => {
        if (!opens) return void ctx.notify(text.inventory.chestFlooded);
        if (got) ctx.notify(`+1 ${itemDef(m.def.item)?.name ?? m.def.item}`);
        ctx.confirm();
        if (m.def.line) ctx.say(m.def.line);
      },
      opens ? m.def.item : null,
    );
  }

  /** Tira os colisores e esquece as peças do mapa que saiu. */
  private clear(ctx: FeatureContext): void {
    for (const rig of this.gates) removeCollider(ctx, rig);
    this.bells = [];
    this.balances = [];
    this.gates = [];
    this.chests = [];
  }
}

/** O colisor da tábua da comporta fechada, no vão (girado com a peça). */
function addPanelCollider(ctx: FeatureContext, m: PlacedMechanism): RAPIER.Collider {
  const { width, height, thick } = SLUICE_GATE.size;
  const quat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), m.yaw);
  return ctx.physics.addFixedBox(new THREE.Vector3(width, height, thick), new THREE.Vector3(m.x, m.y + height / 2, m.z), quat);
}

function removeCollider(ctx: FeatureContext, rig: { collider: RAPIER.Collider | null }): void {
  if (!rig.collider) return;
  if (ctx.physics.world.getCollider(rig.collider.handle)) ctx.physics.remove([rig.collider]);
  rig.collider = null;
}

/** A feature registrada em world/game-features.ts. */
export const TEMPLE_MECHANISMS = new TempleMechanisms();
