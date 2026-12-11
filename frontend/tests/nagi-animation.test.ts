import * as THREE from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { STAND_CUES, STAND_GESTURES } from '../src/player/nagi-clips';
import { ANKLE_HEIGHT, NAGI_BONES, type NagiBone } from '../src/player/nagi-model';
import type { AnimGroup } from '../src/player/nagi-animator';
import { PlayerSim } from './support/player-sim';

/**
 * Critério da fase 2: nenhuma troca de animação "estala".
 * Um estalo é um osso girando muito de um quadro para o outro (a 60 quadros/s).
 * O movimento mais rápido de propósito (subir a borda, braços na corrida) fica abaixo de ~20°.
 */
const MAX_DEG_PER_FRAME = 30;
const MAX_HIPS_M_PER_FRAME = 0.06;

let sim: PlayerSim;
const worst = { deg: 0, bone: '', group: '' as AnimGroup | '', hips: 0, hipsGroup: '' as AnimGroup | '' };
const visited = new Set<AnimGroup>();
const prev = new Map<NagiBone, THREE.Quaternion>();
const prevExtra = new Map<string, THREE.Quaternion>();
let prevHips: THREE.Vector3 | null = null;

function trackPops(): void {
  const nagi = sim.nagi!;
  const animator = sim.animator!;
  visited.add(animator.group);
  for (const name of NAGI_BONES) {
    const q = nagi.bones[name].quaternion;
    const last = prev.get(name);
    if (last) {
      const deg = THREE.MathUtils.radToDeg(last.angleTo(q));
      if (deg > worst.deg) Object.assign(worst, { deg, bone: name, group: animator.group });
      last.copy(q);
    } else prev.set(name, q.clone());
  }
  for (const [name, obj] of [['headLook', nagi.headLook], ['lean', nagi.lean]] as const) {
    const last = prevExtra.get(name);
    if (last) {
      const deg = THREE.MathUtils.radToDeg(last.angleTo(obj.quaternion));
      if (deg > worst.deg) Object.assign(worst, { deg, bone: name, group: animator.group });
      last.copy(obj.quaternion);
    } else prevExtra.set(name, obj.quaternion.clone());
  }
  const hips = nagi.bones.hips.position;
  if (prevHips && prevHips.distanceTo(hips) > worst.hips) Object.assign(worst, { hips: prevHips.distanceTo(hips), hipsGroup: animator.group });
  prevHips = hips.clone();
}

function resetTracking(): void {
  prev.clear();
  prevExtra.clear();
  prevHips = null;
}

function worldPos(bone: NagiBone): THREE.Vector3 {
  return sim.nagi!.bones[bone].getWorldPosition(new THREE.Vector3());
}

beforeAll(async () => {
  sim = await PlayerSim.create({ animated: true });
});

describe('animação da Nagi', () => {
  it('percorre todos os estados sem estalar', () => {
    sim.onStep = trackPops;
    sim.placeAt(-5, 4);
    resetTracking();

    // Parada → andar → correr → parar → virar de repente
    sim.step(1.5);
    sim.move(1, 0);
    sim.step(1);
    sim.input.sprint = true;
    sim.step(1.5);
    sim.move(0, 0);
    sim.input.sprint = false;
    sim.step(1);
    sim.move(-1, 0);
    sim.step(0.6);
    sim.move(0, 1);
    sim.step(0.6);
    sim.move(0, 0);
    sim.step(0.8);

    // Pulo parado (aterrissagem forte) e pulo correndo
    sim.press('jump');
    sim.step(1.5);
    sim.move(1, 0);
    sim.press('jump');
    sim.step(1.2);
    sim.move(0, 0);
    sim.step(0.5);

    // Rolar parada, rolar correndo e rolar ao pousar de um pulo
    sim.press('roll');
    sim.step(1);
    sim.move(-1, 0);
    sim.input.sprint = true;
    sim.step(0.6);
    sim.press('roll');
    sim.step(1);
    sim.input.sprint = false;
    sim.press('jump');
    sim.step(0.45);
    sim.press('roll');
    sim.step(1.2);
    sim.move(0, 0);
    sim.step(0.5);

    // Combo de três golpes, um golpe só, golpe cancelado por rolamento
    sim.press('attack');
    sim.step(0.2);
    sim.press('attack');
    sim.step(0.3);
    sim.press('attack');
    sim.step(1.4);
    sim.press('attack');
    sim.step(0.8);
    sim.press('attack');
    sim.step(0.15);
    sim.press('roll');
    sim.step(1.2);

    // Pulo com mortal no ar
    sim.press('jump');
    sim.step(0.25);
    sim.press('jump');
    sim.step(1.5);

    // Agachar, andar agachada, levantar
    sim.press('crouch');
    sim.step(0.8);
    sim.move(0, 1);
    sim.step(1);
    sim.move(0, 0);
    sim.step(0.4);
    sim.press('crouch');
    sim.step(0.8);

    // Pendurar no muro comprido, andar de lado, subir, cair do alto
    sim.onStep = null;
    sim.placeAt(-22, 0);
    resetTracking();
    sim.onStep = trackPops;
    sim.move(-1, 0);
    sim.step(0.2);
    sim.press('jump');
    sim.step(1);
    sim.move(0, 1);
    sim.step(1);
    sim.move(0, -1);
    sim.step(0.5);
    sim.move(0, 0);
    sim.step(0.4);
    sim.press('jump');
    sim.step(1);
    sim.move(-1, 0);
    sim.step(1.2); // anda até a beira e cai 2,6 m
    sim.move(0, 0);
    sim.step(1);
    sim.onStep = null;

    expect([...visited].sort()).toEqual(['air', 'attack', 'climb', 'crouch', 'ground', 'hang', 'land', 'roll'].sort());
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
    expect(worst.hips, `pior salto do quadril em "${worst.hipsGroup}"`).toBeLessThan(MAX_HIPS_M_PER_FRAME);
    console.log(`pior giro por quadro: ${worst.deg.toFixed(1)}° (${worst.bone}, ${worst.group}); quadril: ${(worst.hips * 100).toFixed(1)} cm`);
  });

  it('reverência e chamado: só parada, sem estalar, e andar interrompe', () => {
    const animator = sim.animator!;
    sim.placeAt(-5, 4);
    sim.step(1);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    // O Mogu ao lado: a cabeça vira para ele
    animator.lookAt(sim.player.feet.clone().add(new THREE.Vector3(1.2, 0.8, 1)), true);
    sim.step(1.5);
    expect(Math.abs(sim.nagi!.headLook.rotation.y)).toBeGreaterThan(0.3);

    const duration = animator.playGesture('bow');
    expect(duration).toBeGreaterThan(1);
    sim.step(0.9);
    // Curvada: o peito desce e vai para a frente
    const chest = sim.nagi!.bones.chest.getWorldQuaternion(new THREE.Quaternion());
    expect(THREE.MathUtils.radToDeg(2 * Math.acos(Math.abs(chest.w)))).toBeGreaterThan(25);
    sim.step(duration);
    expect(animator.standGesture).toBeNull();

    // Chamado, interrompido por sair andando
    expect(animator.playGesture('call')).toBeGreaterThan(1);
    sim.step(0.5);
    sim.move(1, 0);
    sim.step(0.8);
    expect(animator.standGesture).toBeNull();
    // Andando não dá para começar um gesto
    sim.input.sprint = true;
    sim.step(0.5);
    expect(animator.playGesture('bow')).toBe(0);
    sim.input.sprint = false;
    sim.move(0, 0);
    animator.lookAt(null);
    sim.step(1);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
    expect(worst.hips).toBeLessThan(MAX_HIPS_M_PER_FRAME);
  });

  it('gestos de ação: sem estalar, pés plantados e a deixa no tempo certo', () => {
    const animator = sim.animator!;
    const nagi = sim.nagi!;
    for (const name of STAND_GESTURES) {
      sim.placeAt(-5, 4);
      sim.step(1);
      resetTracking();
      Object.assign(worst, { deg: 0, hips: 0 });
      animator.takeCues();
      // Os pés, no espaço dela (o corpo não anda durante o gesto)
      const local = (bone: NagiBone) => nagi.object.worldToLocal(worldPos(bone));
      const feet0 = [local('foot_L'), local('foot_R')];
      let slide = 0;
      let cueAt = -1;
      let elapsed = 0;
      sim.onStep = () => {
        trackPops();
        elapsed += 1 / 60;
        // Bater a sandália levanta o pé direito: só o esquerdo fica plantado
        [local('foot_L'), local('foot_R')].forEach((f, i) => (slide = name === 'tapSandal' && i === 1 ? slide : Math.max(slide, f.distanceTo(feet0[i]))));
        if (animator.takeCues().includes(name)) cueAt = elapsed;
      };
      const duration = animator.playGesture(name);
      expect(duration, name).toBeGreaterThan(0.8);
      sim.step(duration + 0.3);
      sim.onStep = null;
      expect(animator.standGesture, name).toBeNull();
      expect(worst.deg, `${name}: pior giro em ${worst.bone}`).toBeLessThan(MAX_DEG_PER_FRAME);
      expect(worst.hips, name).toBeLessThan(MAX_HIPS_M_PER_FRAME);
      expect(slide, `${name}: o pé saiu do lugar`).toBeLessThan(0.05);
      const at = STAND_CUES[name].at;
      if (at === undefined) expect(cueAt, name).toBe(-1);
      else expect(Math.abs(cueAt - at), `${name}: deixa em ${cueAt.toFixed(2)} s`).toBeLessThan(0.05);
    }
  });

  it('gesto interrompido solta a deixa na hora, uma vez só', () => {
    const animator = sim.animator!;
    sim.placeAt(-5, 4);
    sim.step(1);
    animator.takeCues();
    expect(animator.playGesture('eat')).toBeGreaterThan(1);
    sim.step(0.3);
    expect(animator.takeCues()).toEqual([]);
    sim.move(1, 0);
    sim.step(0.5);
    expect(animator.takeCues()).toEqual(['eat']);
    sim.step(1);
    expect(animator.takeCues()).toEqual([]);
    sim.move(0, 0);
    sim.step(1);
    // Um gesto por cima de outro também solta a deixa do primeiro
    animator.playGesture('kindle');
    sim.step(0.2);
    animator.playGesture('drop');
    expect(animator.takeCues()).toEqual(['kindle']);
    sim.step(1.5);
    expect(animator.takeCues()).toEqual(['drop']);
  });

  it('pegar andando: o braço desce e volta, sem estalar', () => {
    const animator = sim.animator!;
    sim.placeAt(-5, 4);
    sim.move(1, 0);
    sim.step(1);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    const handY = () => worldPos('hand_R').y - sim.player.feet.y;
    let before = 0;
    for (let i = 0; i < 60; i++) {
      sim.step(1 / 60);
      before = Math.min(before === 0 ? Infinity : before, handY());
    }
    animator.pulse('reach');
    let low = Infinity;
    for (let i = 0; i < 30; i++) {
      sim.step(1 / 60);
      low = Math.min(low, handY());
    }
    expect(low).toBeLessThan(before - 0.12);
    sim.step(1);
    sim.move(0, 0);
    sim.step(0.5);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone}`).toBeLessThan(MAX_DEG_PER_FRAME);
  });

  it('cair de joelhos, levantar, recuo do golpe e as camadas mantidas: sem estalar', () => {
    const animator = sim.animator!;
    sim.placeAt(-5, 4);
    sim.step(1);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    // O golpe: o tronco recua e volta
    animator.pulse('hurt');
    sim.step(0.8);
    // Caída: de joelhos, os quadris descem até perto do chão
    const fall = animator.collapse();
    sim.step(fall + 0.3);
    expect(animator.fallen).toBe(true);
    expect(sim.nagi!.bones.hips.getWorldPosition(new THREE.Vector3()).y - sim.player.feet.y).toBeLessThan(0.6);
    // De joelhos de uma vez (o reaparecer) e levantar
    animator.kneel();
    resetTracking(); // ajoelhar de uma vez é um corte, de propósito (a tela está escura)
    sim.step(0.3);
    const rise = animator.rise();
    expect(rise).toBeGreaterThan(1);
    sim.step(rise + 0.5);
    expect(animator.fallen).toBe(false);
    for (const foot of ['foot_L', 'foot_R'] as const) expect(Math.abs(worldPos(foot).y - ANKLE_HEIGHT)).toBeLessThan(0.04);
    // Cautela e equilíbrio entram e saem aos poucos, parada e andando
    animator.hold('wary', 1);
    sim.step(1);
    expect(animator.holding('wary')).toBe(1);
    sim.move(0.3, 0);
    sim.step(0.6);
    animator.hold('wary', 0);
    animator.hold('teeter', 1);
    sim.move(0, 0);
    sim.step(2);
    animator.hold('teeter', 0);
    sim.step(1);
    expect(animator.holding('teeter')).toBe(0);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
    expect(worst.hips).toBeLessThan(MAX_HIPS_M_PER_FRAME);
  });

  it('fôlego: correr gasta, parar devolve, e ofegante o peito sobe e desce sem estalar', () => {
    const animator = sim.animator!;
    sim.placeAt(-20, -25); // pista livre até o fim do chão
    sim.step(1);
    animator.breath = 0.4;
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    sim.move(1, 0);
    sim.input.sprint = true;
    sim.step(3);
    expect(animator.breath).toBeGreaterThan(0.35);
    expect(animator.holding('pant')).toBe(0); // correndo, a passada respira por ela
    sim.input.sprint = false;
    sim.move(0, 0);
    sim.step(1.5);
    expect(animator.holding('pant')).toBeGreaterThan(0);
    const before = animator.breath;
    sim.step(3);
    expect(animator.breath).toBeLessThan(before);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
  });

  it('freadas: trote para com o pé à frente, corrida derrapa, inverter empurra; sem estalar', () => {
    const animator = sim.animator!;
    const peak = { brake: 0, skid: 0, pushOff: 0 };
    const watch = () => {
      trackPops();
      for (const k of ['brake', 'skid', 'pushOff'] as const) peak[k] = Math.max(peak[k], animator.stopping[k]);
    };
    const reset = () => Object.assign(peak, { brake: 0, skid: 0, pushOff: 0 });
    sim.placeAt(-20, -25);
    sim.step(1);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = watch;
    // Trotando e soltando: freada de passo
    sim.move(1, 0);
    sim.step(1.2);
    reset();
    sim.move(0, 0);
    sim.step(1);
    expect(peak.brake).toBeGreaterThan(0.3);
    expect(peak.skid).toBe(0);
    // Correndo e soltando: derrapagem
    sim.move(1, 0);
    sim.input.sprint = true;
    sim.step(1.2);
    reset();
    sim.move(0, 0);
    sim.step(1);
    expect(peak.skid).toBeGreaterThan(0.5);
    // Correndo e invertendo: o corpo vira e ela empurra o chão para a nova direção
    sim.move(-1, 0);
    sim.step(1.2);
    reset();
    sim.move(1, 0);
    sim.step(1);
    expect(peak.pushOff + peak.skid).toBeGreaterThan(0.3);
    sim.input.sprint = false;
    sim.move(0, 0);
    sim.step(1);
    for (const k of ['brake', 'skid', 'pushOff'] as const) expect(animator.stopping[k]).toBe(0);
    for (const foot of ['foot_L', 'foot_R'] as const) expect(Math.abs(worldPos(foot).y - ANKLE_HEIGHT)).toBeLessThan(0.04);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
    expect(worst.hips).toBeLessThan(MAX_HIPS_M_PER_FRAME);
  });

  it('girar parada dá passinhos, e a cabeça vira antes do corpo', () => {
    const animator = sim.animator!;
    sim.placeAt(-5, 4);
    sim.step(1);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    // Vira 180° parada (o giro dos gestos): pelo menos três passinhos
    const before = animator.turnSteps;
    sim.player.turnToward(sim.player.facing + Math.PI * 0.999);
    sim.step(1.2);
    expect(animator.turnSteps - before).toBeGreaterThanOrEqual(3);
    // Comando para o lado: a cabeça já está virada para lá enquanto o corpo ainda gira
    const facing = sim.player.facing;
    sim.move(1, 0);
    sim.step(1 / 60);
    sim.step(1 / 60);
    const lead = sim.nagi!.headLook.rotation.y;
    expect(Math.abs(lead)).toBeGreaterThan(0.05);
    expect(sim.player.heading).not.toBeNull();
    sim.move(0, 0);
    sim.step(0.6);
    expect(sim.player.heading).toBeNull();
    expect(facing).not.toBe(sim.player.facing);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
  });

  it('terreno: inclina na rampa, mãos acima da água, mão na parede; sem estalar', () => {
    const animator = sim.animator!;
    sim.placeAt(0, -5.5); // o pé da rampa de 20° fica em z = -6
    sim.step(0.5);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    // Subindo a rampa de 20°: o corpo vai para a frente
    sim.move(0, 1);
    sim.step(0.9);
    expect(sim.nagi!.lean.rotation.x).toBeGreaterThan(0.04);
    sim.move(0, 0);
    sim.step(0.6);
    // Água pela cintura (falsa): as mãos sobem
    sim.onStep = null;
    sim.placeAt(-5, 4);
    resetTracking();
    sim.onStep = trackPops;
    sim.player.waterDepthAt = () => 0.8;
    sim.move(0.4, 0);
    sim.step(1.5);
    expect(animator.holding('wade')).toBeGreaterThan(0.5);
    sim.player.waterDepthAt = null;
    sim.move(0, 0);
    sim.step(1);
    expect(animator.holding('wade')).toBe(0);
    // Contra o muro: uma das mãos encosta
    sim.onStep = null;
    sim.placeAt(-14, -9);
    resetTracking();
    sim.onStep = trackPops;
    sim.move(-1, 0);
    sim.step(1.5);
    expect(Math.max(animator.holding('wallTouchL'), animator.holding('wallTouchR'))).toBeGreaterThan(0.5);
    sim.move(0, 0);
    sim.step(1);
    expect(animator.holding('wallTouchL') + animator.holding('wallTouchR')).toBe(0);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
  });

  it('todos os golpes e as emendas, sem estalar', () => {
    const seen = new Set<string>();
    sim.placeAt(-20, -25);
    sim.step(0.5);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = () => {
      trackPops();
      if (sim.player.state === 'attack') seen.add(sim.player.attackId);
    };
    // Correndo: avanço, emenda no 2 e no 3
    sim.move(1, 0);
    sim.input.sprint = true;
    sim.step(0.8);
    sim.move(0, 0);
    sim.input.sprint = false;
    for (let i = 0; i < 3; i++) {
      sim.press('attack');
      sim.step(0.25);
    }
    sim.step(0.8);
    // 1, 2, pausa, giro
    sim.press('attack');
    sim.step(0.2);
    sim.press('attack');
    sim.step(0.5);
    sim.press('attack');
    sim.step(1);
    // Rolando: corte subindo, emenda no 2
    sim.press('roll');
    sim.step(0.1);
    sim.press('attack');
    sim.step(0.5);
    sim.press('attack');
    sim.step(1);
    // Agachada: duas rasteiras
    sim.press('crouch');
    sim.step(0.4);
    sim.press('attack');
    sim.step(0.35);
    sim.press('attack');
    sim.step(0.8);
    sim.press('crouch');
    sim.step(0.5);
    // No ar: dois cortes e o pouso; depois o mergulho
    sim.press('jump');
    sim.step(0.3);
    sim.press('attack');
    sim.step(0.25);
    sim.press('attack');
    sim.step(1.5);
    sim.press('jump');
    sim.step(0.35);
    sim.press('attack');
    sim.step(0.15);
    sim.press('crouch');
    sim.step(1.5);
    sim.onStep = null;
    expect([...seen].sort()).toEqual(['air1', 'air2', 'dash', 'plunge', 'rising', 'slash1', 'slash2', 'slash3', 'spin', 'sweep', 'sweep2'].sort());
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
    expect(worst.hips, `pior salto do quadril em "${worst.hipsGroup}"`).toBeLessThan(MAX_HIPS_M_PER_FRAME);
  });

  it('montada, segura-se nas curvas para um lado e para o outro, sem estalar', () => {
    const animator = sim.animator!;
    sim.placeAt(-5, 4);
    sim.step(0.5);
    animator.sitDown();
    sim.step(0.6);
    resetTracking();
    Object.assign(worst, { deg: 0, hips: 0 });
    sim.onStep = trackPops;
    animator.hold('rideLeanL', 1);
    sim.step(1);
    expect(animator.holding('rideLeanL')).toBe(1);
    animator.hold('rideLeanL', 0);
    animator.hold('rideLeanR', 1);
    sim.step(1);
    animator.hold('rideLeanR', 0);
    sim.step(1);
    expect(animator.holding('rideLeanR')).toBe(0);
    animator.leaveSeat();
    sim.step(0.8);
    sim.onStep = null;
    expect(worst.deg, `pior giro: ${worst.bone} em "${worst.group}"`).toBeLessThan(MAX_DEG_PER_FRAME);
  });

  it('pendurada: as mãos ficam na quina do muro', () => {
    sim.placeAt(-15.5, -4.5); // muro de 2,4 m, face em x = -17
    sim.move(-1, 0);
    sim.step(0.25);
    sim.press('jump');
    sim.step(1.2);
    expect(sim.player.state).toBe('hang');
    sim.move(0, 0);
    sim.step(0.5);
    for (const hand of ['hand_L', 'hand_R'] as const) {
      const p = worldPos(hand);
      expect(p.y).toBeGreaterThan(2.4 - 0.15);
      expect(p.y).toBeLessThan(2.4 + 0.15);
      expect(Math.abs(p.x - -17)).toBeLessThan(0.15);
    }
  });

  it('parada e agachada: os pés ficam no chão', () => {
    sim.placeAt(-5, 4);
    sim.step(1);
    for (const foot of ['foot_L', 'foot_R'] as const) expect(Math.abs(worldPos(foot).y - ANKLE_HEIGHT)).toBeLessThan(0.04);
    sim.press('crouch');
    sim.step(1);
    expect(sim.player.crouching).toBe(true);
    for (const foot of ['foot_L', 'foot_R'] as const) expect(Math.abs(worldPos(foot).y - ANKLE_HEIGHT)).toBeLessThan(0.04);
    sim.press('crouch');
    sim.step(0.5);
  });
});
