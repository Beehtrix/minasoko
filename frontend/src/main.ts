import * as THREE from 'three';
import { Loop, TimeWarp } from './core/loop';
import { Input } from './core/input';
import { Physics } from './core/physics';
import { Assets } from './core/assets';
import { Audio } from './core/audio';
import { Debug } from './core/debug';
import { devToolsAllowed, gameParams } from './core/dev-tools';
import { GameState } from './core/game-state';
import { GameSounds, pantGap, strideWarnDue } from './core/game-sounds';
import { NoticeWatch } from './core/notice-watch';
import { BirdCalls } from './wildlife/bird-calls';
import { GAME_SCORE, GenerativeMusic, MENU_SCORE, STORY_SCORE } from './core/generative-music';
import { SettingsStore, TEXT_CPS, browserStorage, createDefaults, motionReduced, type Settings } from './core/settings';
import { SaveStore, clearAllData, exportSave, giftsFromSave, giftsToSave, importSave, type GiftMemory, type MapPin, type SaveGame } from './core/save-game';
import { QualityGovernor, deviceResolution, guessLevel, readDeviceHints, resolveGraphics } from './core/quality';
import { PlayerController } from './player/player-controller';
import { CameraRig } from './player/camera-rig';
import { WorldLevel } from './world/world-level';
import { loadMapOrReturn } from './world/map-swap';
import { Tide } from './world/tide';
import { TIDE_CHEST, nearestTideChest } from './world/tide-chest';
import { nearestTideBell } from './world/tide-bells';
import type { Level } from './world/level';
import { NAGI_HD_MODEL_URL, NagiModel } from './player/nagi-model';
import { NagiAnimator } from './player/nagi-animator';
import { STAND_GESTURES, type StandGesture } from './player/nagi-clips';
import { GAME_FEATURES } from './world/game-features';
import { TEMPLE_MECHANISMS } from './world/temple-mechanisms';
import type { FeatureContext, FeatureInteraction } from './world/map-features';
import type { StrikeReceiver } from './combat/defense';
import { WaterLevels, type WaterLevelsState } from './world/water-levels';
import { EdgeSense, edgeConfig, edgeReaction } from './player/edge-sense';
import { HintScout } from './companion/mogu-hints';
import { FootFx } from './render/foot-fx';
import { ClashFx, clashFxConfig } from './render/clash-fx';
import { chooseLook } from './player/look-target';
import { IdleDirector } from './player/nagi-idle';
import { DeepWaterGuard } from './player/deep-water-guard';
import { WaterStride, mizugumoConfig } from './player/mizugumo';
import { StrideRing } from './ui/stride-ring';
import { PlayerSoundTracker } from './player/player-sound-events';
import { Hud } from './ui/hud';
import { MOGU_SPOT, TitleScene } from './title/title-scene';
import { MOGU_MODEL_URL, MOGU_SKELETON, Mogu, moguConfig, type MoguWorld } from './companion/mogu';
import { type NagiEvent, BondDirector, type BondCue, type MoguAct } from './companion/bond-director';
import { Ride } from './companion/ride';
import { COMMAND_LABELS, CommandMarker, pickTarget, type CommandEnemy, type CommandTarget } from './companion/mogu-command';
import { WaterJets } from './render/water-jet';
import { lanternConfig, lanternTargets, lightCircles, nearestLantern, type Lantern } from './world/lanterns';
import { FULL_LINES, GIFT_LINES, RETURN_LINES, VillageDirector, villageConfig, type VillageCue, type VillageEvent } from './villagers/village-director';
import { TIPS, TIP_DONE_LINGER, TipBox, Tips, type TipId } from './ui/tips';
import { INTERACTION_LABELS, InteractPrompt, chooseInteraction, interactionReach, type InteractionKind } from './ui/interaction';
import { DishMeter } from './ui/dish-meter';
import { Waypoint, objectiveTarget, pinTarget } from './ui/waypoint';
import { Compass } from './ui/compass';
import { OBJECTIVES, ObjectiveTracker, objectivePoint } from './story/objectives';
import { QuestLog } from './story/quest-log';
import { AchievementTracker, type FeatCounter } from './progress/achievements';
import { FeatToast } from './ui/feat-toast';
import { NagiStage } from './ui/nagi-stage';
import { Ambience, bambooSpot, wetlandAmount, type Hearing } from './core/ambience';
import { ShoutVoice, VillageSounds } from './villagers/village-sounds';
import { nearestSpot, shoreSpots, streamSpot } from './world/soundscape';
import { bondConfig } from './companion/bond-director';
import { labelFor, loadKeyboardLayout, type BindAction } from './data/bindings';
import { padLabels } from './ui/strings';
import { MoguVoice } from './companion/mogu-voice';
import { Subtitle } from './ui/subtitle';
import { DialogueBox } from './ui/dialogue-box';
import { CONVERSATIONS, type ConversationId } from './dialogue/conversations';
import { DialogueFlags, type WorldFact } from './dialogue/flags';
import { TalkVoice } from './dialogue/talk-voice';
import type { LineStep } from './dialogue/types';
import { BootScreen } from './ui/boot-screen';
import { GameMenu } from './ui/game-menu';
import { ChapterScreen, chapterFound } from './ui/screens/chapter-screen';
import { ABBOT_FEATURE } from './enemies/abbot-feature';
import { ABBOT_CHAPTER_KEY } from './enemies/boss-director';
import { MenuSounds } from './ui/menu-sounds';
import { applyTheme } from './ui/theme';
import { text } from './ui/strings';
import { buildMapData, type MapData } from './world/map-data';
import { buildMapMarks, type MapMarks } from './world/map-marks';
import { GateWatch, gateArrival, gateSiteOf } from './world/gates';
import { HOME_MAP, MAPS, getMap, type Gate } from './world/maps';
import { Veil, wait } from './ui/veil';
import { INTRO } from './story/intro-script';
import { ScrollCutscene } from './story/scroll-cutscene';
import { groveAt, trailAt } from './world/ground-cover';
import { PHYSICS_STEP, cameraConfig, defenseConfig, enemyConfig, healthConfig, stealthConfig, lockOnConfig, playerConfig, tideConfig, trainingConfig } from './data/config';
import { KunaiThrower } from './combat/kunai';
import { CaltropField, MakibishiThrower } from './combat/caltrops';
import { Lobber, type ToolUser } from './combat/lob';
import { PebbleThrower } from './combat/pebble';
import { SleepDartShooter } from './combat/sleep-dart';
import { SmokeBombThrower } from './combat/smoke-bomb';
import { TegataPass } from './enemies/pass-sense';
import { KawausoMask } from './player/kawauso-mask';
import { SmokeFx } from './render/smoke-fx';
import { SmokeField } from './world/smoke';
import { CombatTargets } from './combat/targets';
import type { NoiseEvent } from './enemies/enemy-ai';
import { jetPush } from './enemies/jet-push';
import { StealthField, noiseOf, sightIgnored } from './world/stealth';
import { EnemyMarks } from './ui/enemy-marks';
import { TrainingYard, loadTrainingModels } from './combat/training-yard';
import { LockMarker, LockOn } from './player/lock-on';
import { Health } from './player/health';
import { CheckpointTracker, continueSpot } from './player/checkpoint';
import { HOTBAR_SLOTS, Inventory } from './inventory/inventory';
import { Perlin } from './core/noise';
import { ItemModels, itemArt } from './inventory/item-art';
import { hasUse, itemUseConfig, registerGameUses, takeInstant, useKey, useSelected, type CarriedLantern, type MoguFeeding, type PendingUse } from './inventory/item-use';
import { Hotbar } from './ui/hotbar';
import { PickupField, PickupLedger, PickupView, pickupConfig, placePickups, type Pickup } from './world/pickups';
import { DEV_ITEMS, GAME_ITEMS, itemDef, registerItems } from './data/items';
import { HealthStrokes } from './ui/health-strokes';
import { PostureBar } from './ui/posture-bar';

/** Segundos entre um salvamento automático e outro, durante o jogo. */
const AUTOSAVE_EVERY = 15;
/** O impacto do golpe: a pose parada por este tempo (s), e o clarão some neste. */
const HIT_STOP = 0.06;
/** O impacto do golpe dela num alvo: a pose parada por este tempo (s). */
const STRIKE_STOP = 0.05;
const FLASH_TIME = 0.28;
/** O aparo: a pose dela parada um instante (s), mais que no acerto, para o choque se ver. */
const PARRY_STOP = 0.09;

const STATE_LABEL: Record<string, string | undefined> = { hang: 'pendurada', climb: 'subindo', roll: 'rolando', attack: 'atacando', ride: 'no Mogu' };

async function main(): Promise<void> {
  const canvas = document.querySelector<HTMLCanvasElement>('#game')!;
  const uiRoot = document.querySelector<HTMLElement>('#ui')!;

  // Renderização
  const settings = new SettingsStore(browserStorage(), createDefaults(Math.min(devicePixelRatio, 2)));
  // Qualidade: no automático o nível parte do que ficou salvo ou, na primeira vez, de um palpite
  // pelo aparelho; daí em diante o governador ajusta pelo tempo de quadro
  const startQuality = settings.value.graphics;
  const firstLevel = startQuality.autoLevel ?? guessLevel(readDeviceHints());
  const fixedLevel = startQuality.quality === 'auto' ? firstLevel : startQuality.quality === 'custom' ? 'high' : startQuality.quality;
  // A suavização de bordas só se escolhe ao criar o render: no nível baixo ela fica de fora
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: fixedLevel !== 'low', powerPreference: 'high-performance' });
  // Com o nome da placa de vídeo o palpite da primeira vez melhora
  const governor = new QualityGovernor(startQuality.autoLevel ?? guessLevel(readDeviceHints(renderer.getContext())));
  if (startQuality.autoLevel === null) settings.update('graphics', { autoLevel: governor.level });
  renderer.setPixelRatio(resolveGraphics(settings.value.graphics).resolution);
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  // O Mogu da tela de início é cortado na linha d'água
  renderer.localClippingEnabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  // Na versão publicada, ?scene=, ?notitle, ?map= (e ?model=, ?tide=) só valem com ?debug (core/dev-tools.ts)
  const params = gameParams(location.search);
  // Sem ?scene= vale o mundo aberto: é ele que aparece atrás da tela de início
  const sceneName = params.get('scene') ?? 'world';
  // Fora da fase de movimento, sem tone mapping: as cores das texturas saem exatas
  renderer.toneMapping = sceneName === 'test' ? THREE.ACESFilmicToneMapping : THREE.NoToneMapping;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x9ec9e8);
  scene.fog = new THREE.Fog(0x9ec9e8, 40, 90);
  const camera = new THREE.PerspectiveCamera(settings.value.camera.fov, innerWidth / innerHeight, 0.1, 2800);
  scene.add(camera);

  // Abertura: cobre a tela enquanto tudo carrega. ?notitle vai direto ao jogo, sem ela.
  applyTheme();
  boot = params.has('notitle') ? null : new BootScreen(uiRoot);

  // O desenho do teclado do jogador, para os nomes das teclas (Ç no ABNT2, não ";")
  await loadKeyboardLayout();

  // Sistemas
  boot?.setProgress(0.05, text.boot.physics);
  const physics = await Physics.create();
  boot?.setProgress(0.3, text.boot.world);
  const input = new Input(canvas, settings);
  const assets = new Assets(renderer);
  const audio = new Audio(camera);
  // lil-gui e stats-gl só são baixados com as ferramentas liberadas (core/debug.ts)
  const debug = await Debug.create(renderer);
  /** O painel de debug (tecla `) só no desenvolvimento ou com ?debug. */
  const devTools = devToolsAllowed();
  // Os painéis de debug não aparecem por cima da abertura
  if (boot) debug.setSuppressed(true);
  scene.add(physics.debugLines);

  // Mundo e jogador
  // O mundo aberto é um mapa de world/maps; ?map= escolhe qual (sem ele, o inicial)
  let level: Level =
    sceneName === 'world'
      ? await WorldLevel.load(getMap(params.get('map')), physics, scene, assets)
      : // As cenas de desenvolvimento vêm à parte (import()), fora do bundle do jogo
        sceneName === 'viewer'
        ? new (await import('./world/model-viewer-level')).ModelViewerLevel(physics, assets, scene, params.get('model') ?? 'nagi')
        : new (await import('./world/test-level')).TestLevel(physics);
  scene.add(level.root);
  boot?.setProgress(0.8, text.boot.nagi);
  // Os modelos dos itens (no chão e na mão) carregam junto com a Nagi
  const itemModels = new ItemModels();
  const itemModelsReady = itemModels.load(assets);
  const nagi = await NagiModel.load(assets);
  await itemModelsReady;
  nagi.useItemModels(itemModels);
  const animator = new NagiAnimator(nagi);
  scene.add(nagi.scarf.mesh);
  const player = new PlayerController(physics, level.spawn, nagi.object);
  scene.add(player.object);
  const cam = new CameraRig(camera, physics, player.body);
  // O pátio de treino (bonecos que levam golpe e o giratório que revida) e a trava de mira
  const trainingModels = await loadTrainingModels(assets);
  // Os alvos dos golpes e da trava de mira, do mapa de agora: bonecos de treino e inimigos
  const targets = new CombatTargets();
  player.combatTargets = targets;
  const makeYard = (): TrainingYard | null => {
    const spots = level.training ?? [];
    if (spots.length === 0) return null;
    const made = new TrainingYard(spots, physics, trainingModels, targets);
    scene.add(made.object);
    return made;
  };
  let yard = makeYard();
  /** Os inimigos e as lanternas do mapa entram na lista de alvos (as lanternas, sem trava de mira). */
  const addMapTargets = (world: WorldLevel): void => {
    world.enemies.addTo(targets);
    for (const t of lanternTargets(world.lanterns, (l) => cutLantern(l))) targets.add(t);
  };
  /** As lanternas que se apagaram neste passo (os inimigos perto vão ver). */
  const doused: { x: number; y: number; z: number }[] = [];
  /** Os ruídos deste passo (passos, pouso, golpe, kunai): os inimigos que ouvem vêm ver. */
  const noises: NoiseEvent[] = [];
  /** Os gritos das testemunhas: saem num passo e os guardas ouvem no seguinte. */
  const shouts: NoiseEvent[] = [];
  // A furtividade: quão visível a Nagi está e o que os inimigos enxergam dela (o corpo dela não tapa a visão)
  sightIgnored.add(player.collider.handle);
  const stealth = new StealthField(physics, {
    lights: () => moguLights(mapOf()?.lanterns ?? []),
    ambient: () => mapOf()?.ambientLight() ?? 1,
    tallGrassAt: (x, z) => mapOf()?.tallGrassAt(x, z, stealthConfig.tallGrassReach) ?? false,
    smoke: () => smoke,
  });
  // A kunai: R joga no alvo travado (ou reto); crava, vira item no chão, corta corda de lanterna
  const kunai = new KunaiThrower({
    physics,
    scene,
    targets,
    origin: () => ({ from: player.feet.clone().add(new THREE.Vector3(Math.sin(player.facing) * 0.35, 1.35, Math.cos(player.facing) * 0.35)), facing: player.facing }),
    lockTarget: () => lock.target,
    ignore: () => player.collider,
    drop: (at) => void pickups?.drop('kunai', 1, at),
    models: itemModels,
    // O acerto num inimigo já soa pelo combate dele; na lanterna, é a corda partindo
    onEvent: (e) => {
      if (!game.playing) return;
      const d = Math.hypot(e.x - player.feet.x, e.z - player.feet.z);
      if (d > 30) return;
      const near = Math.max(0.3, 1 - d / 30);
      if (e.kind === 'throw') sounds.kunai('throw');
      else if (e.kind === 'wall') sounds.kunai('wall', near);
      else if (e.kind === 'ground') sounds.kunai('ground', near);
      else if (e.kind === 'target' && e.target && !e.target.lockable) sounds.kunai('rope', near);
    },
  });
  // As ferramentas da barra: a pedrinha, a bomba de fumaça e os estrepes voam em arco (combat/lob.ts);
  // o dardo de sono voa reto, como a kunai
  const handOrigin = (): { from: THREE.Vector3; facing: number } => ({
    from: player.feet.clone().add(new THREE.Vector3(Math.sin(player.facing) * 0.35, 1.35, Math.cos(player.facing) * 0.35)),
    facing: player.facing,
  });
  const lob = new Lobber({ physics, scene, targets, origin: handOrigin, lockTarget: () => lock.target, ignore: () => player.collider, models: itemModels });
  const smoke = new SmokeField();
  const smokeFx = new SmokeFx(scene);
  const caltrops = new CaltropField(scene, itemModels);
  const toolUsers: Record<string, ToolUser> = {
    pebble: new PebbleThrower({
      lob,
      origin: handOrigin,
      // A pedrinha: o zunido ao sair da mão e o estalo de pedra onde bate (mais abafado num corpo);
      // caindo na água, um respingo na superfície e o "ploc" no lugar do estalo
      onEvent: (e) => {
        if (!game.playing) return;
        if (e.kind === 'throw') return sounds.pebble('throw');
        const depth = e.struck ? 0 : (mapOf()?.waterDepthAt(e.x, e.y, e.z) ?? 0);
        if (depth > 0.05) footFx.splashAt(e.x, e.y + depth, e.z, 0.35, true);
        const d = Math.hypot(e.x - player.feet.x, e.z - player.feet.z);
        if (d > 30) return;
        const near = Math.max(0.3, 1 - d / 30);
        sounds.pebble(depth > 0.05 ? 'water' : 'land', e.struck ? near * 0.6 : near);
      },
    }),
    'smoke-bomb': new SmokeBombThrower({
      lob,
      smoke,
      feet: () => player.feet,
      lockTarget: () => lock.target,
      onEvent: (e) => {
        if (!game.playing) return;
        if (e.kind === 'throw') return sounds.smoke('throw');
        const d = Math.hypot(e.x - player.feet.x, e.z - player.feet.z);
        if (d < 40) sounds.smoke('burst', Math.max(0.3, 1 - d / 40));
      },
    }),
    makibishi: new MakibishiThrower({ lob, field: caltrops }),
    'sleep-dart': new SleepDartShooter({
      physics,
      scene,
      targets,
      origin: handOrigin,
      lockTarget: () => lock.target,
      ignore: () => player.collider,
      models: itemModels,
      // O sopro e a picada, baixinhos (o dardo não faz ruído para os guardas)
      onEvent: (e) => {
        if (!game.playing) return;
        if (e.kind === 'blow') return sounds.dart('blow');
        const d = Math.hypot(e.x - player.feet.x, e.z - player.feet.z);
        if (e.kind === 'target' && d < 25) sounds.dart('hit', Math.max(0.3, 1 - d / 25));
      },
    }),
  };
  const tools = { can: (id: string) => toolUsers[id]?.can() ?? false, use: (id: string) => toolUsers[id]?.use() ?? false };
  // Os disfarces: a máscara kawauso no rosto e o salvo-conduto (vale até ela bater em alguém no mapa)
  const mask = new KawausoMask();
  const tegata = new TegataPass();
  // A vida e a suspeita acima dos inimigos
  const enemyMarks = new EnemyMarks(uiRoot);
  if (level instanceof WorldLevel) addMapTargets(level);
  const lock = new LockOn();
  const lockMarker = new LockMarker();
  scene.add(lockMarker.object);
  const lockFocus = new THREE.Vector3();
  const waterGuard = new DeepWaterGuard(level, player);
  /** A vida da Nagi (pinceladas na tela; vai no save). */
  const health = new Health();
  /** Aonde ela volta se a vida acabar: a última lanterna de pedra acesa (vai no save). */
  const checkpoints = new CheckpointTracker();
  // Se a água subir sobre o último lugar seco, ela volta à lanterna do ponto de retorno (neste mapa)
  // ou à partida do mapa
  waterGuard.setFallbacks(() => {
    const back = checkpoints.current;
    const here = mapOf()?.def.id;
    return [back && back.map === here ? new THREE.Vector3(back.x, back.y, back.z) : null, level.spawn];
  });
  // Os itens do jogo e, em desenvolvimento, os de teste
  registerItems(GAME_ITEMS);
  registerGameUses();
  if (import.meta.env.DEV) registerItems(DEV_ITEMS);
  /** O que a Nagi carrega: barra de atalhos, mochila e itens-chave (vai no save). */
  const inventory = new Inventory();
  /**
   * A lanterna de papel presa à faixa (item `paper-lantern`): Usar acende e apaga. Na água funda ou
   * montada não acende (e apaga sozinha); o Mogu foge da luz dela como foge das lanternas de pedra.
   */
  const carried: CarriedLantern = {
    lit: false,
    get canLight() {
      return !ride?.mounted && player.waterDepth < playerConfig.wadeDepth;
    },
  };
  /** Os círculos de luz que o Mogu evita: as lanternas acesas do mapa e a da Nagi, se acesa. */
  const moguLights = (lanterns: Parameters<typeof lightCircles>[0]): ReturnType<typeof lightCircles> => {
    const circles = lightCircles(lanterns);
    if (!carried.lit) return circles;
    const f = player.feet;
    return [...circles, { x: f.x, z: f.z, radius: itemUseConfig.lanternRadius }];
  };
  // Na água rasa ela anda mais devagar
  player.waterDepthAt = (x, y, z) => level.waterDepthAt?.(x, y, z) ?? 0;
  /** A água parada das dungeons (`WaterBody.noRide`): ali o Mogu não a leva nas costas. */
  const moguNoRide = (x: number, z: number): boolean => mapOf()?.def.waters.some((w) => w.noRide && w.covers?.(x, z)) ?? false;
  /**
   * O que o Mogu e a montaria sabem do mapa, lido ao vivo do mapa atual. Um só lugar para a abertura
   * e para toda troca de mapa: `setWorld` troca o objeto inteiro, e um campo esquecido some (o `noRide`
   * sumia e ele resgatava na água do templo).
   */
  const moguWorld = (): MoguWorld => ({
    waterDepth: (x, y, z) => level.waterDepthAt?.(x, y, z) ?? 0,
    lights: () => moguLights(mapOf()?.lanterns ?? []),
    noRide: moguNoRide,
  });
  // Os sapatos mizugumo (passivos): com eles na bolsa, a água funda aguenta o peso dela por um fôlego
  const stride = new WaterStride(physics, player, (x, y, z) => level.waterDepthAt?.(x, y, z) ?? 0, () => inventory.has('mizugumo'));
  // O Mogu acompanha a Nagi pelo mundo aberto; sem o modelo, o jogo segue sem ele
  const mogu =
    level instanceof WorldLevel
      ? await assets
          .loadGLTF(MOGU_MODEL_URL)
          .then((gltf) => new Mogu(physics, moguWorld(), level.spawn, gltf, player.collider))
          .catch((err) => (console.warn('O Mogu não carregou', err), null))
      : null;
  if (mogu) scene.add(mogu.object);
  // Na água funda o Mogu a busca e a leva nas costas; no acampamento da tela de início ele não está
  const ride = mogu ? new Ride(player, mogu, moguWorld(), () => mogu.object.visible) : null;
  waterGuard.setRescuer(ride);
  /** Sentada nas costas dele ou de pé: a pose acompanha a montaria. */
  let seated = false;
  const followSeat = (): void => {
    if (!ride || ride.mounted === seated) return;
    seated = ride.mounted;
    // Subindo por vontade, ele solta o "entendi" (no resgate quem responde é a cena do vínculo);
    // descendo, também
    if (seated) {
      animator.sitDown();
      if (!rescuedRide) moguVoice.play('ack', 0.8);
    } else {
      animator.leaveSeat();
      moguVoice.play('ack', 0.6);
      if (rescuedRide) shakeIn = 0.35;
      rescuedRide = false;
    }
  };
  const scratch = new THREE.Vector3();
  /** Põe o Mogu ao lado da Nagi (na chegada a um mapa, por exemplo). */
  const moguBeside = (): void => {
    if (!mogu) return;
    const feet = player.feet;
    const x = feet.x + Math.cos(player.facing) * 1.4;
    const z = feet.z - Math.sin(player.facing) * 1.4;
    const y = level instanceof WorldLevel ? level.terrain.heightAt(x, z) + 0.05 : feet.y;
    mogu.place(scratch.set(x, y, z), player.facing);
    // Pelo terreno ele pode ter caído dentro de uma casa ou no fundo do lago: depois do próximo
    // passo da física (quando os raios enxergam o mapa), procura um lugar livre ao lado dela
    moguSettle = true;
  };
  let moguSettle = false;
  moguBeside();
  /**
   * Gestos de ação esperando a deixa (o instante do efeito). O efeito de cada um roda quando o
   * animador avisa; um gesto interrompido avisa na hora, então nenhum efeito se perde.
   */
  const acting: { gesture: StandGesture; effect: () => void }[] = [];
  /** Vira a Nagi para `target` (parada, aos poucos). */
  const faceTarget = (target: { x: number; z: number }): void => {
    const f = player.feet;
    if (Math.hypot(target.x - f.x, target.z - f.z) > 0.2) player.turnToward(Math.atan2(target.x - f.x, target.z - f.z));
  };
  /**
   * A Nagi faz `gesture` (virada para `target`, com `held` na mão) e `effect` acontece na deixa do
   * gesto. Andando, montada ou no ar não há gesto: o efeito é na hora.
   */
  const nagiAct = (gesture: StandGesture, target: { x: number; z: number } | null, effect: () => void, held: string | null = null): void => {
    if (target) faceTarget(target);
    nagi.setHeld(held);
    if (player.state === 'move' && player.grounded && animator.playGesture(gesture) > 0) acting.push({ gesture, effect });
    else effect();
  };
  /** Roda os efeitos cujas deixas chegaram; com `all`, todos os que esperam (o jogo saiu da partida). */
  const settleActs = (all = false): void => {
    for (const cue of animator.takeCues()) {
      const i = acting.findIndex((a) => a.gesture === cue);
      if (i >= 0) acting.splice(i, 1)[0].effect();
    }
    if (all) for (const a of acting.splice(0)) a.effect();
  };
  // Reações: o golpe (recuo, um instante parado, clarão e tranco na câmera), sacudir a água ao sair
  // dela, e a beira da água funda ou de uma queda à frente dos pés
  /** Segundos em que a animação fica parada (o impacto) e quanto do clarão ainda resta. */
  let hitStop = 0;
  let flash = 0;
  /** A lanterna de papel na faixa: quanto está acesa (acende e apaga aos poucos) e a chama tremendo. */
  let lanternGlow = 0;
  const lanternFlicker = new Perlin(4471);
  /** Os acertos dos golpes dela até o passo anterior, e quantos golpes ela já começou. */
  let lastHits = 0;
  let lastAttacks = 0;
  /** O que ela fez desde o último quadro, para a vila reagir (esvazia a cada quadro). */
  const villageEvents: VillageEvent[] = [];
  health.onChange((_hp, delta, source) => {
    if (delta >= 0 || source === null) return;
    animator.pulse('hurt');
    // O baque e o gemido dela (fase 8, som)
    sounds.nagiHurt(Math.min(1, 0.4 + 0.2 * -delta));
    nagiEvents.push('hurt');
    villageEvents.push({ kind: 'hurt' });
    hitStop = HIT_STOP;
    flash = 1;
    cam.shake(Math.min(1, 0.4 + 0.15 * -delta));
  });
  /** Daqui a quanto (s) ela sacode a água; < 0, nada marcado. */
  let shakeIn = -1;
  /** Ela está nas costas do Mogu porque ele a tirou da água funda (ao descer, sacode a água). */
  let rescuedRide = false;
  const edgeSense = new EdgeSense(physics, player.body);
  /** Parada à toa, de vez em quando ela faz um gesto sozinha; cansada, mãos nos joelhos. */
  const idle = new IdleDirector();
  /** O que ela fez neste passo, para o Mogu reagir (o vínculo lê e a lista esvazia). */
  const nagiEvents: NagiEvent[] = [];
  let lastSweeps = 0;
  let bowWave = 0;
  /** Ela hesita diante da água funda / se equilibra na beira, neste passo. */
  let edgeNow = { wary: false, teeter: false };
  // O vento e a fogueira vão para o canal de ambiente; os gritos, para o de vozes (fase 8)
  const sounds = new GameSounds(audio.context, audio.channelInput('sfx'), audio.channelInput('ambience'));
  // Os sons do lugar: água, trabalho na vila, o sino e as lanternas (core/ambience.ts)
  const ambience = new Ambience(audio.context, audio.channelInput('ambience'));
  const villageSounds = new VillageSounds();
  // O grito das testemunhas (o ruído para os guardas sai à parte, por takeShouts)
  const shoutVoice = new ShoutVoice(audio.context, audio.channelInput('voice'));
  const hearing: Hearing = { x: 0, z: 0, rightX: 1, rightZ: 0 };
  sounds.hearing = hearing;
  // Os pássaros cantando e o vigia da atenção dos inimigos (o "?" e o "!", a música de luta)
  const birdCalls = new BirdCalls();
  const noticeWatch = new NoticeWatch();
  /** A terra alagada em volta (sapos, lodo): medida de tempos em tempos, não a cada quadro. */
  let marshNow = 0;
  let marshWait = 0;
  /** O fôlego curto dela cansada: a espera até o próximo e se é o de soltar o ar. */
  let pantWait = 0.3;
  let pantOut = true;
  const lookDir = new THREE.Vector3();
  let lastStroke = 0;
  let bellWait = 40 + Math.random() * 40;
  // --- maré ---
  // A maré do mar (world/tide.ts): corre sempre, até no título; só os mapas com mar a mostram.
  // `?tide=low|high` começa numa virada (fotos e testes)
  const tide = new Tide();
  const tideParam = params.get('tide');
  if (tideParam === 'low' || tideParam === 'high') tide.jump(tideParam);
  else if (tideParam !== null && tideParam !== '' && Number.isFinite(Number(tideParam))) tide.progress = Number(tideParam);
  // --- fim da maré ---
  // As águas controladas do mapa montado (world/water-levels.ts: sinos de comporta, o salão do chefe);
  // `savedWaters` guarda as dos outros mapas, para o save não esquecê-las ao trocar de mapa
  let waterLevels = new WaterLevels('', []);
  let savedWaters: WaterLevelsState = {};
  /** A cada quadro: quem ouve é a Nagi (o lado é o da câmera), e cada fonte toca conforme a distância. */
  /**
   * Bichos e mata (fase 8, som): as cigarras de dia (mais com mata, nada nas dungeons e no
   * crepúsculo do título), o bambuzal mais perto com o vento, e a terra alagada (medida a cada meio
   * segundo: nove pontos de água por medida).
   */
  const natureSense = (world: WorldLevel, x: number, z: number, frameDt: number) => {
    const day = world.def.dungeon ? 0 : world.ambientLight() * (1 - world.dusk);
    if ((marshWait -= frameDt) <= 0) {
      marshWait = 0.5;
      marshNow = world.def.dungeon ? 0 : wetlandAmount(x, z, (px, pz) => world.terrain.heightAt(px, pz), (px, py, pz) => world.waterDepthAt(px, py, pz), world.def.seaLevel);
    }
    const grove = world.def.trees?.local?.bamboo;
    return {
      cicadas: day * (0.25 + 0.75 * Math.min(1, world.def.trees?.density ?? 1)) * (1 - marshNow * 0.6),
      bamboo: grove ? bambooSpot(grove, x, z) : null,
      wind: sounds.windGust,
      marsh: marshNow,
    };
  };
  const listen = (frameDt: number): void => {
    const world = mapOf();
    if (!world) return;
    camera.getWorldDirection(lookDir);
    const len = Math.hypot(lookDir.x, lookDir.z) || 1;
    const f = player.object.position;
    Object.assign(hearing, { x: f.x, z: f.z, rightX: -lookDir.z / len, rightZ: lookDir.x / len });
    const s = world.sounds;
    const lit = nearestLantern(world.lanterns, f.x, f.z, 8, (l) => l.lit);
    // Parte F (fase 8): o mar em até 3 pontos ao longo da beira de agora (o mais perto e os dos lados)
    const sea = shoreSpots(s.seaShore, f.x, f.z);
    ambience.update(frameDt, hearing, {
      stream: streamSpot(s.streams, f.x, f.z),
      cascade: nearestSpot(s.cascades, f.x, f.z),
      sea: sea[0] ?? null,
      seaAlong: sea.slice(1),
      lake: nearestSpot(s.lakeShore, f.x, f.z),
      lantern: lit ? { x: lit.x, z: lit.z, d: Math.hypot(lit.x - f.x, lit.z - f.z) } : null,
      ...natureSense(world, f.x, f.z, frameDt),
    });
    const at = (kind: Parameters<Ambience['shot']>[0], x: number, z: number, vary = 1): void =>
      ambience.shot(kind, x, z, hearing, Math.hypot(x - f.x, z - f.z), vary);
    for (const w of villageSounds.update(world.villagers.villagers)) at(w.kind, w.x, w.z, w.vary);
    // Os pássaros (fase 8): cada ave canta na sua vez, o bando bate as asas ao levantar
    for (const c of birdCalls.update(frameDt, world.birds.birds, f)) at(c.kind, c.x, c.z, c.vary);
    // O Mogu nadando: uma braçada, um chape
    if (mogu?.object.visible && mogu.swimming && Math.hypot(mogu.velocity.x, mogu.velocity.z) > 0.3) {
      if (Math.floor(mogu.stroke / Math.PI) !== Math.floor(lastStroke / Math.PI)) at('paddle', mogu.feet.x, mogu.feet.z);
    }
    lastStroke = mogu?.stroke ?? 0;
    // O sino do templo, de tempos em tempos (e quando a maré vira)
    bellWait -= frameDt;
    if (bellWait <= 0) {
      bellWait = 70 + Math.random() * 70;
      const bell = nearestSpot(s.bells, f.x, f.z);
      if (bell) {
        at('bell', bell.x, bell.z);
        // Quem está livre na vila para e se curva para o sino
        if (game.playing) village?.bell(new THREE.Vector3(bell.x, world.terrain.heightAt(bell.x, bell.z) + 1.5, bell.z));
      }
    }
  };
  // Acessibilidade (configurações → Acessibilidade e texto): reduzir movimento (a escolha do jogador,
  // ou o aparelho no `system`), a força da tremida e o tamanho do texto da UI (variável CSS)
  const systemMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let reducedMotion = motionReduced(settings.value, systemMotion.matches);
  const applyAccess = (): void => {
    reducedMotion = motionReduced(settings.value, systemMotion.matches);
    cam.reducedMotion = reducedMotion;
    cam.shakeScale = settings.value.access.shake;
    document.documentElement.toggleAttribute('data-reduce-motion', reducedMotion);
    document.documentElement.style.setProperty('--text-scale', String(settings.value.access.textScale));
  };
  applyAccess();
  settings.subscribe(applyAccess);
  systemMotion.addEventListener('change', applyAccess);
  // Tela de início: a cena do acampamento só existe no mapa inicial do mundo aberto
  const createTitle = async (): Promise<TitleScene | null> =>
    level instanceof WorldLevel && level.def.id === HOME_MAP
      ? TitleScene.create(
          {
            scene,
            camera,
            level,
            player,
            animator,
            rig: cam,
            ui: uiRoot,
            gameFov: () => settings.value.camera.fov,
            sounds,
            reducedMotion,
          },
          physics,
          assets,
        )
      : null;
  let title = await createTitle();
  const soundTracker = new PlayerSoundTracker();
  // Cada mapa tem a sua música, o seu vento e os seus portões
  const mapOf = (): WorldLevel | null => (level instanceof WorldLevel ? level : null);
  let score = mapOf()?.def.score ?? GAME_SCORE;
  let music = new GenerativeMusic(audio.context, audio.channelInput('music'), score);
  let gates = mapOf() ? new GateWatch(mapOf()!.def) : null;

  const hud = new Hud(uiRoot);

  // Comando contextual: o losango marca o que o Mogu faria; o jato d'água sai da boca dele
  const marker = new CommandMarker();
  const jets = new WaterJets();
  // Poeira, respingos e ondinhas nos pés dela (render/foot-fx.ts)
  const footFx = new FootFx();
  // As faíscas do aço na defesa: o aparo (com clarão) e o bloqueio (render/clash-fx.ts)
  const clashFx = new ClashFx();
  scene.add(marker.object, jets.object, footFx.root, clashFx.root);
  const aim = new THREE.Vector3();
  const spoutFrom = new THREE.Vector3();
  const spoutTo = new THREE.Vector3();
  /** Os inimigos que o Mogu vê: os do mapa e os das features (o chefe, enquanto a luta vale). */
  const moguFoes = (): CommandEnemy[] => {
    const foes: CommandEnemy[] = [...(mapOf()?.enemies.enemies ?? [])];
    eachFeature((f) => {
      const more = f.moguFoes?.(featureCtx);
      if (more) foes.push(...more);
    });
    return foes;
  };
  /** O alvo do comando agora: à frente da câmera, a partir da Nagi (só no mundo aberto, com ele em cena). */
  const commandTarget = (): CommandTarget | null => {
    const world = mapOf();
    if (!world || !mogu?.object.visible) return null;
    const target = pickTarget(player.feet, { x: -Math.sin(cam.yaw), z: -Math.cos(cam.yaw) }, {
      lanterns: world.lanterns,
      enemies: moguFoes(),
      groundAt: (x, z) => world.terrain.heightAt(x, z),
      waterDepth: (x, y, z) => world.waterDepthAt(x, y, z),
    });
    // Montada ele não vai encher o prato (está embaixo dela): a água não é alvo, só o jato
    return mogu.ridden && target?.kind === 'water' ? null : target;
  };
  /** O jogador deu o comando: o Mogu responde com a ação certa, ou com um gesto se não dá. */
  const command = (): void => {
    if (!mogu) return;
    const target = commandTarget();
    const reply = (act: 'tilt' | 'coverHead' | 'nod', sound: 'curious' | 'dry' | 'ack'): void => {
      if (act !== 'nod' || !mogu.ridden) mogu.play(act);
      moguVoice.play(sound, 0.9);
    };
    if (!target) return reply('tilt', 'curious');
    if (target.kind === 'water') {
      mogu.orderRefill(target.point);
      return reply('nod', 'ack');
    }
    const answer = mogu.orderJet(target.point);
    if (answer === 'dry') reply('coverHead', 'dry');
    else if (answer === 'far') reply('tilt', 'curious');
    else moguVoice.play('ack', 0.9);
  };
  /** O jato chegou: apaga a lanterna acesa que estiver ali (e quem estiver perto vê), e empurra quem estiver no caminho. */
  const douse = (at: THREE.Vector3, from?: THREE.Vector3): void => {
    const world = mapOf();
    if (world && from) jetPush(world.enemies.enemies, at, from);
    // O chefe (uma feature do mapa) também sente o jato
    if (from) eachFeature((f) => f.moguJet?.(featureCtx, at, from));
    const lantern = nearestLantern(world?.lanterns ?? [], at.x, at.z, 0.8, (l) => l.lit);
    if (!lantern) return;
    lantern.lit = false;
    doused.push({ x: lantern.x, y: lantern.y, z: lantern.z });
    sounds.hiss();
    village?.lanternDoused(lantern);
  };
  /** A corda de uma lanterna foi cortada (golpe ou kunai): ela cai e apaga. */
  const cutLantern = (lantern: Lantern): void => {
    if (!lantern.lit) return;
    lantern.lit = false;
    doused.push({ x: lantern.x, y: lantern.y, z: lantern.z });
    sounds.hiss();
    village?.lanternDoused(lantern);
  };

  // A vila: os aldeões reagem à Nagi, ao Mogu, às lanternas e uns aos outros (um diretor por mapa)
  let village: VillageDirector | null = mapOf() ? new VillageDirector(mapOf()!.villagers) : null;
  /** Os presentes da vila de cada mapa por onde ela passou: há quanto tempo cada um deu algo, e quando saiu. */
  const giftMemory: GiftMemory = new Map();
  /**
   * A vila do mapa atual do zero (jogo novo ou continuado): sem buscas pela metade. Os presentes
   * vêm do save (`gifts`, até quando cada aldeão espera); jogo novo, nenhum.
   */
  const freshVillage = (gifts?: Record<string, number>): void => {
    giftMemory.clear();
    for (const [map, m] of giftsFromSave(gifts, villageConfig.giftWait, Date.now(), performance.now())) giftMemory.set(map, m);
    village = mapOf() ? new VillageDirector(mapOf()!.villagers, giftMemory.get(mapOf()!.def.id)?.ago) : null;
  };
  // Itens no chão: quais já foram pegos (de todos os mapas, vai no save) e os do mapa atual
  const pickupLedger = new PickupLedger();
  /** A câmera lenta da esquiva perfeita: o Loop escala o tempo do mundo por ela (core/loop.ts). */
  const timeWarp = new TimeWarp();
  /**
   * Um golpe que chegou à Nagi (combat/defense.ts), de qualquer lado: inimigos comuns, abade, giratório.
   * Só o `hit` tira vida (e a invencibilidade de quem acabou de apanhar segura também o empurrão).
   * Bloqueado enche a postura e empurra pouco; aparado tranca o golpe no aço (faísca, clarão, a pose
   * parada um instante); a esquiva perfeita desacelera o mundo. Os dois últimos abrem o contra-golpe.
   * Devolve se tirou vida.
   */
  const receiveStrike: StrikeReceiver = (s) => {
    switch (s.outcome) {
      case 'hit':
        if (!health.damage(s.damage, 'enemy')) return false;
        if (player.state !== 'ride') player.knock(s.dirX, s.dirZ, s.knock, s.lift);
        return true;
      case 'blocked': {
        const held = player.guard.absorb(s.damage) === 'held';
        // Sem o pulinho: os pés seguram no chão e ela só escorrega para trás
        player.shove(s.dirX, s.dirZ, s.knock * defenseConfig.blockKnock);
        clashFx.clash(s.x, s.y, s.z, s.dirX, s.dirZ, false);
        if (held) {
          sounds.block(Math.min(1, s.damage / 2));
          cam.shake(0.12);
        } else {
          // A postura encheu: a guarda abre e ela fica atordoada (o animador cambaleia pelo contador)
          sounds.block(1);
          sounds.guardBreak();
          hitStop = Math.max(hitStop, HIT_STOP);
          cam.shake(0.45);
        }
        return false;
      }
      case 'parried':
        player.guard.parried();
        sounds.parry();
        clashFx.clash(s.x, s.y, s.z, s.dirX, s.dirZ, true);
        hitStop = Math.max(hitStop, PARRY_STOP);
        cam.shake(0.28);
        feats.bump('parried');
        return false;
      case 'perfect-dodge':
        player.guard.perfectDodge();
        timeWarp.slow(defenseConfig.slowScale, defenseConfig.slowTime, defenseConfig.slowEase);
        sounds.perfectDodge();
        feats.bump('perfectDodge');
        return false;
    }
  };
  // --- features dos mapas (world/map-features.ts) ---
  // Portas, sinos de comporta, balanças, o chefe: cada uma recebe este contexto nos ganchos
  const featureCtx: FeatureContext = {
    get world() {
      return mapOf()!;
    },
    physics,
    scene,
    camera,
    uiRoot,
    player,
    mogu,
    ride,
    health,
    inventory,
    ledger: pickupLedger,
    // Parte F (fase 8): a fala do banco de areia grava a marca nas conversas (talkFlags vem mais abaixo)
    get talk() {
      return talkFlags;
    },
    get waters() {
      return waterLevels;
    },
    receiveStrike,
    targets,
    get sounds() {
      return sounds;
    },
    get ambience() {
      return ambience;
    },
    // A música troca com o mapa: o Abade pede a dele pelo contexto (fase 8, som)
    get music() {
      return music;
    },
    hearing,
    get playing() {
      return game.playing;
    },
    nagiAct: (gesture, target, effect, held = null) => nagiAct(gesture, target, effect, held),
    notify: (msg) => hotbar.notify(msg),
    say: (line) => subtitle.show(line),
    confirm: () => menuSounds.play('confirm'),
    save: () => saveNow(),
  };
  /** Chama um gancho em cada feature, com o mapa montado (um erro numa não derruba as outras). */
  const eachFeature = (run: (f: (typeof GAME_FEATURES)[number]) => void): void => {
    if (!mapOf()) return;
    for (const f of GAME_FEATURES) {
      try {
        run(f);
      } catch (err) {
        console.error(`A feature ${f.id} falhou`, err);
      }
    }
  };
  /** O mapa montado agora: as águas controladas dele, do save, e as features montam. */
  const featuresIn = (): void => {
    const world = mapOf();
    if (!world) return;
    waterLevels = new WaterLevels(world.def.id, world.def.waters);
    waterLevels.restore(savedWaters);
    for (const id of waterLevels.ids) world.setWaterLevel(id, waterLevels.levelOf(id));
    eachFeature((f) => f.load?.(featureCtx));
    eachFeature((f) => f.addDebug?.(debug.gui, featureCtx));
  };
  /** O mapa vai sair: as features desmontam e as águas dele ficam guardadas para o save. */
  const featuresOut = (): void => {
    if (!mapOf()) return;
    eachFeature((f) => f.unload?.(featureCtx));
    savedWaters = waterLevels.snapshot(savedWaters);
  };
  /** O que as features oferecem ao botão de interagir agora: a mais perto. */
  const featureInteraction = (): FeatureInteraction | null => {
    let best: FeatureInteraction | null = null;
    let bestReach = Infinity;
    eachFeature((f) => {
      const offer = f.interaction?.(featureCtx);
      if (!offer) return;
      const d = interactionReach(player.feet, player.facing, offer.stand);
      if (d < bestReach) [best, bestReach] = [offer, d];
    });
    return best;
  };
  // --- fim das features ---
  const pickupView = new PickupView(
    (id) => itemDef(id)?.icon ?? '?',
    (id) => {
      const object = itemModels.instance(id);
      const art = itemArt(id);
      return object && art ? { object, size: Math.max(...art.size) } : null;
    },
  );
  scene.add(pickupView.root);
  const makePickups = (): PickupField | null => {
    const world = mapOf();
    if (!world) return null;
    const placed = placePickups(world.def.id, world.def.pickups ?? [], world.def.sites, (x, z) => world.terrain.heightAt(x, z));
    return new PickupField(world.def.id, placed, pickupLedger);
  };
  let pickups = makePickups();
  /** Dá para largar algo aqui (há um campo de itens neste mapa). */
  const canDrop = (): boolean => !!pickups && !!mapOf();
  /** Põe um item no chão, à frente da Nagi (fora do alcance de pegar de volta na hora). */
  const dropAhead = (item: string, count: number): boolean => {
    const world = mapOf();
    if (!pickups || !world) return false;
    const f = player.feet;
    let x = f.x + Math.sin(player.facing) * pickupConfig.dropAhead;
    let z = f.z + Math.cos(player.facing) * pickupConfig.dropAhead;
    // Em cima de algo (deck, ponte), cai na altura dos pés; no chão, no chão
    let y = Math.max(world.terrain.heightAt(x, z), f.y - 0.3);
    // À frente é água funda: cai aos pés dela, para não sumir no fundo
    if (world.waterDepthAt(x, y, z) > 0.25) [x, y, z] = [f.x, f.y, f.z];
    const dropped = pickups.drop(item, count, { x, y, z });
    // Alguém da vila perto vê, pega e vem devolver
    const field = pickups;
    if (game.playing) village?.itemDropped(item, count, new THREE.Vector3(x, y, z), () => (field.remove(dropped) ? dropped.count : 0));
    return true;
  };
  /** As dicas: o que está à volta da Nagi agora, e a que entrou (se alguma) vai para a tela. */
  const updateTips = (dt: number): void => {
    const feet = player.feet;
    if (player.grounded && player.state === 'move') tipPlay.walked += Math.hypot(player.velocity.x, player.velocity.z) * dt;
    tipPlay.played += dt;
    if (tipPlay.walked > 3) tipDone('move');
    if (input.sprint && Math.hypot(player.velocity.x, player.velocity.z) > 5) tipDone('run');
    if (player.jumpCount > 0) tipDone('jump');
    const moguAway = mogu?.object.visible ? Math.hypot(mogu.feet.x - feet.x, mogu.feet.z - feet.z) : 0;
    const id = tips.update(dt, {
      walked: tipPlay.walked,
      played: tipPlay.played,
      moguFar: moguAway > 12,
      lanternAhead: commandTarget()?.kind === 'lantern',
    });
    if (id) tipBox.show(tipKeys(id), TIPS[id].text);
  };
  /**
   * O que o botão de interagir faz agora (ui/interaction.ts), com o alvo e o ponto acima dele, onde
   * o aviso aparece. Null: o botão chama o Mogu (ou, montada, nada).
   */
  const interactionNow = (): { kind: InteractionKind; at: THREE.Vector3; look: THREE.Vector3; label?: string; run: () => void } | null => {
    const world = mapOf();
    if (!world || !game.playing || player.state !== 'move') return null;
    const feet = player.feet;
    const moguHere = !!mogu?.object.visible && !mogu.ridden;
    const dark = player.grounded ? nearestLantern(world.lanterns, feet.x, feet.z, lanternConfig.kindleReach, (l) => !l.lit && !l.cut) : null;
    // O sino da maré: no lugar de puxar a corda, com o sino parado
    const tideBell = player.grounded ? nearestTideBell(world.tideBells, feet.x, feet.z) : null;
    const bellFree = !!tideBell && !world.tideBellSwinging(tideBell);
    // O baú do porão afundado: na frente dele, ainda fechado
    const chest = player.grounded ? nearestTideChest(world.tideChests, feet.x, feet.z) : null;
    const chestShut = !!chest && !pickupLedger.isTaken(chest.key, Date.now());
    // Com um aldeão ao alcance, o botão é dele (mesmo com o Mogu colado nela, como quase sempre está)
    const neighbor = player.grounded ? village?.greetable(feet, null) ?? null : null;
    // A reverência só é oferecida quando sai de fato: ela parada, sem outra cena e fora da espera
    const still = player.grounded && Math.hypot(player.velocity.x, player.velocity.z) < 0.3;
    const moguNear = moguHere && still && bond.bowReady && !mogu!.swimming && Math.hypot(mogu!.feet.x - feet.x, mogu!.feet.z - feet.z) <= bondConfig.bowRange;
    // Com um item na barra que esse aldeão aceita, o botão é para dar
    const offered = inventory.selectedItem;
    const giving = !!neighbor && !!offered && village!.wants(neighbor, offered.id);
    // A mais perto vale (o que está atrás dela conta como mais longe)
    const reach = (to: { x: number; z: number }): number => interactionReach(feet, player.facing, to);
    const villagerReach = neighbor ? reach(neighbor.position) : null;
    const feature = player.grounded ? featureInteraction() : null;
    // Quem tem nome e conversa (a Tsubame): o botão abre a conversa, no lugar do cumprimento
    const talker = neighbor?.post.def.talk ?? null;
    const kind = chooseInteraction({
      mount: ride?.canMount() ? reach(mogu!.feet) : null,
      kindle: dark ? reach(dark) : null,
      ring: bellFree ? reach(tideBell!.stand) : null,
      open: chestShut ? reach(chest!.stand) : null,
      use: feature ? reach(feature.stand) : null,
      talk: talker ? villagerReach : null,
      give: giving ? villagerReach : null,
      greet: villagerReach,
      bow: moguNear ? reach(mogu!.feet) : null,
    });
    switch (kind) {
      case 'mount':
        return { kind, at: new THREE.Vector3(mogu!.feet.x, mogu!.feet.y + 1.2, mogu!.feet.z), look: moguLook(), run: () => void ride!.mount() };
      case 'kindle':
        return {
          kind,
          at: new THREE.Vector3(dark!.x, dark!.ground + 2.4, dark!.z),
          look: new THREE.Vector3(dark!.x, dark!.y, dark!.z),
          run: () =>
            nagiAct('kindle', dark!, () => {
              if (dark!.lit) return;
              dark!.lit = true;
              sounds.kindle();
              if (checkpoints.kindled(world.def.id, dark!, waterGuard.safe, player.facing)) healthStrokes.rest();
              village?.kindledByNagi(dark!, player.feet);
              feats.bump('kindled');
            }),
        };
      case 'ring': {
        const bell = tideBell!;
        return {
          kind,
          at: new THREE.Vector3(bell.x, bell.y + 2.2, bell.z),
          look: new THREE.Vector3(bell.x, bell.y + 1.4, bell.z),
          run: () => {
            world.ringTideBell(bell);
            nagiAct('ring', bell, () => {
              // O badalo bate: o sino soa e a maré corre para a próxima virada
              ambience.shot('tideBell', bell.x, bell.z, hearing, Math.hypot(bell.x - player.feet.x, bell.z - player.feet.z));
              tide.call();
            });
          },
        };
      }
      case 'open': {
        const box = chest!;
        return {
          kind,
          at: new THREE.Vector3(box.x, box.y + 1.3, box.z),
          look: new THREE.Vector3(box.x, box.y + 0.4, box.z),
          run: () => {
            // Só abre com o porão quase seco: na alta, ela tenta e a água pesa na tampa
            const opens = world.waterDepthAt(box.x, box.y, box.z) < TIDE_CHEST.dryDepth;
            // A chave do templo não pode se perder: o baú aberto e ela na mochila vão juntos, já, e já
            // para o save (pausar no meio do gesto salvaria o baú aberto sem a chave). O gesto é só a cena
            const got = opens && inventory.add(TIDE_CHEST.item, 1) === 0;
            if (opens) {
              pickupLedger.claim(box.key);
              world.openTideChest(box);
              saveNow();
            }
            nagiAct(
              'pickup',
              box,
              () => {
                if (!opens) return void hotbar.notify(text.inventory.chestFlooded);
                if (got) hotbar.notify(`+1 ${itemDef(TIDE_CHEST.item)?.name ?? TIDE_CHEST.item}`);
                sounds.pickup(); // fase 8: som próprio de pegar item
              },
              opens ? TIDE_CHEST.item : null,
            );
          },
        };
      }
      case 'use': {
        const f = feature!;
        return { kind, label: f.label, at: f.at, look: f.look, run: f.run };
      }
      case 'talk': {
        const v = neighbor!;
        const head = new THREE.Vector3();
        return {
          kind,
          at: new THREE.Vector3(v.position.x, v.position.y + 2.1, v.position.z),
          look: new THREE.Vector3(v.position.x, v.position.y + 1.45, v.position.z),
          run: () => {
            // Ela para e fica de frente; a câmera enquadra o rosto dela, que pode estar se virando
            v.talking = true;
            const started = startTalk(talker!, () => head.set(v.position.x, v.position.y + 1.45, v.position.z), () => (v.talking = false));
            if (!started) v.talking = false;
          },
        };
      }
      case 'give': {
        const item = offered!.id;
        return {
          kind,
          label: `Dar ${offered!.name}`,
          at: new THREE.Vector3(neighbor!.position.x, neighbor!.position.y + 2.1, neighbor!.position.z),
          look: new THREE.Vector3(neighbor!.position.x, neighbor!.position.y + 1.5, neighbor!.position.z),
          run: () =>
            nagiAct(
              'give',
              neighbor!.position,
              () => {
                if (inventory.remove(item, 1) === 0) return;
                for (const cue of village!.receive(neighbor!, item)) playVillage(cue);
                menuSounds.play('confirm');
                questLog.delivered(neighbor!.job, item);
                feats.bump('given');
                feats.report('met', questLog.metCount);
                feats.report('requests', questLog.doneCount);
              },
              item,
            ),
        };
      }
      case 'greet':
        return {
          kind,
          at: new THREE.Vector3(neighbor!.position.x, neighbor!.position.y + 2.1, neighbor!.position.z),
          look: new THREE.Vector3(neighbor!.position.x, neighbor!.position.y + 1.5, neighbor!.position.z),
          run: () => {
            faceTarget(neighbor!.position);
            for (const cue of village!.greet(neighbor!, health.current < health.max, (id) => inventory.has(id))) playVillage(cue);
            questLog.met(neighbor!.job);
            feats.report('met', questLog.metCount);
          },
        };
      case 'bow':
        // A reverência é do vínculo (bond-director): o botão segue para ele
        return { kind, at: new THREE.Vector3(mogu!.feet.x, mogu!.feet.y + 1.3, mogu!.feet.z), look: moguLook(), run: () => {} };
      default:
        return null;
    }
  };
  /** Os olhos do Mogu (para onde ela olha quando olha para ele). */
  const moguLook = (): THREE.Vector3 => new THREE.Vector3(mogu!.object.position.x, mogu!.object.position.y + MOGU_SKELETON.measures.eyes, mogu!.object.position.z);
  const pickLine = (pool: readonly string[]): string => pool[Math.floor(Math.random() * pool.length)];
  const playVillage = (cue: VillageCue): void => {
    switch (cue.kind) {
      case 'shout':
        shoutVoice.play(cue.at.x, cue.at.z, hearing, Math.hypot(cue.at.x - hearing.x, cue.at.z - hearing.z), cue.voice);
        return;
      case 'line':
        if (game.mode === 'dialogue') return;
        subtitle.show(cue.text);
        attention = 3.5;
        return;
      case 'nagiBow':
        animator.playGesture('bow');
        return;
      case 'moguBow':
        if (!mogu || mogu.ridden) return;
        mogu.play('bow', cue.at);
        moguVoice.play('ack', 0.8);
        return;
      case 'moguWater':
        if (!mogu) return;
        mogu.dish = 1;
        mogu.play('hop', cue.at);
        moguVoice.play('happy', 0.9);
        return;
      case 'returned':
        // Alguém devolveu o que ela deixou cair: ela recebe com as duas mãos
        nagiAct(
          'receive',
          cue.at,
          () => {
            const def = itemDef(cue.item);
            const got = cue.count - inventory.add(cue.item, cue.count);
            if (got < cue.count && pickups) pickups.drop(cue.item, cue.count - got, cue.at);
            if (got > 0 && def) hotbar.notify(`+${got} ${def.name}`);
            subtitle.show(pickLine(RETURN_LINES));
            feats.bump('returned');
            attention = 3.5;
          },
          cue.item,
        );
        return;
      case 'redrop':
        pickups?.drop(cue.item, cue.count, cue.at, 0);
        return;
      case 'gift': {
        // O aldeão deu um item: ela recebe com as duas mãos e ele vai para o inventário (o que não
        // couber fica com ele)
        nagiAct(
          'receive',
          cue.at,
          () => {
            const def = itemDef(cue.item);
            const got = cue.count - inventory.add(cue.item, cue.count);
            if (got === 0 || !def) {
              subtitle.show(pickLine(FULL_LINES));
              return;
            }
            hotbar.notify(`+${got} ${def.name}`);
            sounds.pickup(); // fase 8: som próprio de pegar item
            subtitle.show(pickLine(GIFT_LINES[cue.item] ?? ['Obrigada.']));
            attention = 3.5;
          },
          cue.item,
        );
        return;
      }
      case 'shoo':
        // Os corvos levantam voo
        mapOf()?.birds.scare(cue.at);
        return;
      case 'kindled': {
        // O fósforo só se ouve de perto
        const d = Math.hypot(cue.lantern.x - player.feet.x, cue.lantern.z - player.feet.z);
        if (d < 15) sounds.kindle();
        return;
      }
    }
  };

  // O vínculo entre os dois: o diretor decide as deixas; aqui elas viram legenda, gesto e som
  const bond = new BondDirector();
  // As dicas do Mogu: itens que ela não viu, lanternas apagadas (companion/mogu-hints.ts)
  const scout = new HintScout();
  const moguVoice = new MoguVoice(audio.context, audio.channelInput('voice'));
  const subtitle = new Subtitle(uiRoot);
  /** O diário de missões (pedidos da vila; o rumo da história é o `objectives`). Vai no save. */
  const questLog = new QuestLog((id) => itemDef(id)?.name ?? id);
  /** As conquistas: valem para quem joga, guardadas à parte do jogo salvo. */
  const feats = new AchievementTracker(browserStorage());
  const featToast = new FeatToast(uiRoot);
  /** O que a mochila tem agora, para as conquistas (mon, espaços ocupados). */
  const reportBag = (): void => {
    feats.report('mon', inventory.mon);
    feats.report('filled', inventory.slots.filter(Boolean).length);
  };
  inventory.onChange(reportBag);
  // Dicas dos primeiros minutos: cada uma uma vez só, quando faz sentido
  const tips = new Tips(browserStorage());
  const tipBox = new TipBox(uiRoot);
  /** O jogador fez o que a dica ensina: se ela está na tela, sai logo. */
  const tipDone = (id: TipId): void => {
    if (tips.done(id)) tipBox.shorten(TIP_DONE_LINGER);
  };
  const tipPlay = { walked: 0, played: 0 };
  /** As dicas só aparecem no tutorial: a partida que começa em "Jogar" ou "Novo jogo". */
  let tutorial = false;
  // O prato do Mogu no canto da tela, e o aviso do botão de interagir em cima de quem recebe
  const dishMeter = new DishMeter(uiRoot);
  const strideRing = new StrideRing(uiRoot);
  const healthStrokes = new HealthStrokes(uiRoot);
  const postureBar = new PostureBar(uiRoot);
  const hotbar = new Hotbar(uiRoot, inventory);
  const HOTBAR_KEYS = ['hotbar1', 'hotbar2', 'hotbar3', 'hotbar4', 'hotbar5', 'hotbar6', 'hotbar7', 'hotbar8', 'hotbar9'] as const;
  const waypoint = new Waypoint(uiRoot);
  const compass = new Compass(uiRoot);
  const prompt = new InteractPrompt(uiRoot);
  // De perto, o losango do comando vira este aviso, com a tecla do comando
  const commandPrompt = new InteractPrompt(uiRoot, 'command');
  /** As teclas de uma dica: as do jogador no teclado, ou os botões do controle. */
  /** A tecla do jogador para uma ação (ou o botão do controle, jogando no controle). */
  const keyFor = (action: BindAction): string => (input.usingGamepad ? padLabels[action] : labelFor(settings.value.bindings[action]));
  const tipKeys = (id: TipId): string[] => [...new Set(TIPS[id].keys.map(keyFor))];
  const moguEyes = new THREE.Vector3();
  const lookAt = new THREE.Vector3();
  const threatEyes = new THREE.Vector3();
  const itemAt = new THREE.Vector3();
  /** O inimigo mais perto, na altura dos olhos dele, para ela olhar. */
  const lookThreat = (): THREE.Vector3 | null => {
    const t = nearestThreat();
    return t ? threatEyes.set(t.x, t.y + 1.4, t.z) : null;
  };
  /** O item no chão mais perto dela (a plaquinha), se houver. */
  const nearestPickup = (): THREE.Vector3 | null => {
    let best: Pickup | null = null;
    let bestDist = Infinity;
    const f = player.feet;
    for (const p of pickups?.visible(Date.now()) ?? []) {
      const d = (p.x - f.x) ** 2 + (p.z - f.z) ** 2;
      if (d < bestDist) [best, bestDist] = [p, d];
    }
    return best ? itemAt.set(best.x, best.y + pickupConfig.hover, best.z) : null;
  };
  const handAt = new THREE.Vector3();
  /** Segundos em que a Nagi não tira os olhos do Mogu (algo acabou de acontecer entre os dois). */
  let attention = 0;
  const playCue = (cue: BondCue): void => {
    if (!mogu) return;
    attention = 3.5;
    if (cue.kind === 'line') return subtitle.show(cue.text);
    if (cue.kind === 'nagi') {
      if (cue.act === 'bow') faceTarget(mogu.feet);
      animator.playGesture(cue.act);
      if (cue.act === 'call') {
        moguVoice.nagiWhistle();
        tipDone('call');
      }
      return;
    }
    if (cue.act) mogu.play(cue.act, cue.target);
    if (cue.come) mogu.come();
    if (cue.offer) mogu.offerRide(player.feet, player.facing);
    if (cue.dodge) mogu.dodge(player.feet);
    // Prato secando: se ele já sabe onde há água, mostra para onde vai
    if (cue.pointWater && mogu.waterSpot) {
      mogu.play('point', mogu.waterSpot);
      moguVoice.play('found', 0.8);
    }
    // De longe a voz dele chega mais fraca
    const far = mogu.feet.distanceTo(player.feet);
    if (cue.sound) moguVoice.play(cue.sound, 1 / (1 + (far / 9) ** 2));
  };
  /** O Mogu, se estiver perto da Nagi, para ganhar comida (o pepino); senão, null. */
  const moguToFeed = (): MoguFeeding | null => {
    if (!mogu?.object.visible || mogu.feet.distanceTo(player.feet) > itemUseConfig.moguReach) return null;
    const m = mogu;
    return {
      get dish() {
        return m.dish;
      },
      set dish(v: number) {
        m.dish = v;
      },
      cheer: () => {
        attention = 3.5;
        if (!m.ridden) m.play('hop', null);
        moguVoice.play('happy', 0.9);
      },
    };
  };
  /** O inimigo mais perto da Nagi, para o Mogu apontar. */
  const nearestThreat = (): THREE.Vector3 | null => {
    let best: THREE.Vector3 | null = null;
    let bestDist = Infinity;
    for (const enemy of moguFoes()) {
      if (!enemy.alive) continue;
      const d = enemy.position.distanceToSquared(player.feet);
      if (d < bestDist) [best, bestDist] = [enemy.position, d];
    }
    return best;
  };
  // Configurações do jogador: valem agora e a cada mudança no menu
  type ShadowLight = THREE.Light & { shadow: THREE.LightShadow };
  let fogBase: { near: number; far: number } | null = null;
  let fogDensity = 0;
  let shadowLights: { light: ShadowLight; size: number }[] = [];
  // A névoa e as luzes são do mapa: lidas de novo a cada mapa que entra
  const readWorld = (): void => {
    fogBase = scene.fog instanceof THREE.Fog ? { near: scene.fog.near, far: scene.fog.far } : null;
    fogDensity = scene.fog instanceof THREE.FogExp2 ? scene.fog.density : 0;
    shadowLights = [];
    scene.traverse((o) => {
      const light = o as ShadowLight;
      if (light.isLight && light.castShadow && light.shadow) shadowLights.push({ light, size: light.shadow.mapSize.x });
    });
  };
  readWorld();
  let lastQuality = settings.value.graphics.quality;
  const applySettings = (s: Readonly<Settings>): void => {
    // "Restaurar padrão" apaga o nível do automático: ele segue de onde o governador está
    if (s.graphics.autoLevel === null) return settings.update('graphics', { autoLevel: governor.level });
    if (s.graphics.quality !== lastQuality) {
      lastQuality = s.graphics.quality;
      if (lastQuality === 'auto') governor.reset(s.graphics.autoLevel);
    }
    const g = resolveGraphics(s.graphics, governor.scale);
    if (renderer.getPixelRatio() !== g.resolution) renderer.setPixelRatio(g.resolution);
    for (const { light, size } of shadowLights) {
      const shadow = light.shadow;
      light.castShadow = g.shadows !== 'off';
      const wanted = g.shadows === 'low' ? size / 2 : size;
      if (shadow.mapSize.x !== wanted) {
        shadow.mapSize.set(wanted, wanted);
        shadow.map?.dispose();
        shadow.map = null;
      }
    }
    if (fogBase && scene.fog instanceof THREE.Fog) {
      scene.fog.near = fogBase.near * g.viewDistance;
      scene.fog.far = fogBase.far * g.viewDistance;
    } else if (scene.fog instanceof THREE.FogExp2) {
      scene.fog.density = fogDensity / g.viewDistance;
    }
    // Na tela de início o campo de visão é o do plano da câmera
    if (camera.fov !== s.camera.fov && !title?.showing) {
      camera.fov = s.camera.fov;
      camera.updateProjectionMatrix();
    }
    if (level instanceof WorldLevel) {
      level.setGrass(g.grass);
      level.setTreeShadows(g.treeShadows);
      level.setWildlifeRange(g.wildlifeRange);
    }
    footFx.amount = g.effects;
    clashFx.amount = g.effects;
    if (!s.graphics.showFps) hud.setFps(null);
    cam.invertY = s.camera.invertY;
    // Os cinco volumes: geral, música, efeitos, ambiente e vozes (fase 8)
    audio.setVolumes({ master: s.audio.master, music: s.audio.music, sfx: s.audio.sfx, ambience: s.audio.ambience, voice: s.audio.voice });
    subtitle.setEnabled(s.audio.subtitles);
  };
  applySettings(settings.value);
  settings.subscribe(applySettings);

  // Estado do jogo: título → jogando ⇄ pausado. Só "jogando" lê o input do jogo.
  const game = new GameState(params.has('notitle') ? 'playing' : 'title');
  // Jogo salvo: só o do mundo aberto, e não nos atalhos de desenvolvimento (?notitle, ?map=)
  const saves = new SaveStore(browserStorage(), (id) => Object.hasOwn(MAPS, id));
  const canSave = (): boolean => !!mapOf() && !params.has('notitle') && !params.has('map');
  /** O marcador que o jogador pôs no mapa (vai junto no save). */
  let pin: MapPin | null = null;
  /** O rumo da história: aonde ir agora (vai junto no save). */
  const objectives = new ObjectiveTracker((id) => MAPS[id]);
  /** O que os objetivos por acontecimento perguntam (ter um item, uma porta aberta, o chefe vencido). */
  const objectiveCtx = { has: (id: string) => inventory.has(id), taken: (key: string) => pickupLedger.isTaken(key, Date.now()) };
  /** Os objetivos da história já cumpridos contam para as conquistas. */
  const reportStory = (): void => {
    for (const o of OBJECTIVES.slice(0, objectives.index)) feats.report(`goal:${o.id}` as FeatCounter, 1);
  };
  /** O próximo "jogando" mostra o rumo (jogo novo ou continuado). */
  let announceGoal = false;
  /** Salva onde a Nagi está: o último lugar seco em que pisou, no mapa atual. */
  const saveNow = (): void => {
    const world = mapOf();
    if (!world || !canSave() || swapping) return;
    // No título a partida já saiu (salva na volta): um gesto que ficou pendente e termina aqui
    // (settleActs) gravaria por cima o mapa inicial e o ponto de partida
    if (game.mode === 'title') return;
    // Montada, o último seco é onde ela subiu (pode ser do outro lado do lago): vale o seco ao lado dele
    const safe = ride?.landNear() ?? waterGuard.safe;
    const ok = saves.write({ map: world.def.id, x: safe.x, y: safe.y, z: safe.z, facing: player.facing, dish: mogu?.dish ?? 1, health: health.dead ? health.max : health.promised, ...(health.max > healthConfig.max ? { maxHealth: health.max } : {}), savedAt: Date.now(), objective: objectives.saveId, quests: questLog.serialize(), ...(pin ? { pin } : {}), ...(checkpoints.current ? { checkpoint: checkpoints.current } : {}), inventory: inventory.serialize(), pickups: pickupLedger.serialize(), tide: tide.snapshot(), waters: waterLevels.snapshot(savedWaters), ...(talkFlags.serialize().length ? { talk: talkFlags.serialize() } : {}), ...savedExtras() });
    if (!ok && saveWarning === 'none') saveWarning = 'pending';
    warnSaveFailed();
  };
  /** O que o save v2 trouxe (core/save-game.ts): tempo jogado, presentes dos aldeões, balanças pela metade e a máscara. */
  const savedExtras = (): Pick<SaveGame, 'playTime' | 'gifts' | 'fills' | 'mask'> => {
    const current = mapOf() && village ? { map: mapOf()!.def.id, ago: village.giftMemory() } : null;
    const gifts = giftsToSave(giftMemory, current, villageConfig.giftWait, Date.now(), performance.now());
    const fills = TEMPLE_MECHANISMS.fillsSnapshot();
    const m = mask.snapshot();
    return {
      playTime: Math.round(playSeconds),
      ...(Object.keys(gifts).length ? { gifts } : {}),
      ...(Object.keys(fills).length ? { fills } : {}),
      ...(m.on || m.dropped ? { mask: m } : {}),
    };
  };
  /** Tempo jogado (s): só corre jogando ou conversando (fora de pausa, menus, título e viagem); vai no save. */
  let playSeconds = 0;
  /** O tempo jogado, para o menu (cabeçalho da pausa, tela do fim). */
  const playTime = (): number => playSeconds;
  /** O save falhou: o jogador fica sabendo uma vez, na próxima vez que estiver jogando. */
  let saveWarning: 'none' | 'pending' | 'shown' = 'none';
  const warnSaveFailed = (): void => {
    if (saveWarning !== 'pending' || !game.playing) return;
    saveWarning = 'shown';
    tipBox.show([], text.saveFailed);
  };
  let saveClock = 0;
  // O mapa é amostrado do terreno na primeira vez que o jogador abre; só o mundo aberto tem
  let mapData: MapData | null = null;
  let mapMarks: MapMarks | null = null;
  const menuSounds = new MenuSounds(audio.context, audio.channelInput('sfx'));
  // As conversas (dialogue/): a caixa com os retratos, a voz das letras e as marcas (vão no save)
  const talkFlags = new DialogueFlags();
  /** Com quem ela conversa agora (a câmera enquadra os dois e ela olha para lá); null fora da conversa. */
  let talkPartner: (() => THREE.Vector3) | null = null;
  const talkFocus = new THREE.Vector3();
  /** Uma fala entrou: o gesto de quem fala acontece no mundo, e o Mogu faz o som dele. */
  const talkLine = (line: LineStep): void => {
    if (line.who === 'mogu' && mogu?.object.visible) {
      // Os gestos de cada um são conferidos nos testes (tests/dialogue.test.ts)
      if (line.gesture) mogu.play(line.gesture as MoguAct, player.feet);
      moguVoice.play(line.call ?? 'ack');
    } else if (line.who === 'nagi' && line.gesture && STAND_GESTURES.includes(line.gesture as StandGesture)) {
      animator.playGesture(line.gesture as StandGesture);
    }
  };
  const talk = new DialogueBox(uiRoot, {
    text: text.talk,
    sounds: menuSounds,
    voice: new TalkVoice(audio.context, audio.channelInput('voice')),
    pace: () => ({ cps: TEXT_CPS[settings.value.audio.textSpeed], auto: settings.value.audio.autoAdvance }),
    interactCode: () => settings.value.bindings.interact,
    pauseCode: () => settings.value.bindings.pause,
    nextKey: () => keyFor('interact'),
    logKey: () => (input.usingGamepad ? 'X' : 'L'),
    reducedMotion,
    onLine: talkLine,
    onPause: () => pause(),
  });
  /** Conversa de teste (painel e console): com o Mogu, ele; sem ele, um ponto 2 m à frente dela. */
  const devTalk = (id: ConversationId): boolean => {
    if ((CONVERSATIONS[id].cast as readonly string[]).includes('mogu') && mogu?.object.visible) return startTalk(id, moguLook);
    const f = player.feet;
    const ahead = new THREE.Vector3(f.x + Math.sin(player.facing) * 2, f.y + 1.5, f.z + Math.cos(player.facing) * 2);
    return startTalk(id, () => ahead);
  };
  /**
   * Começa a conversa `id` com quem está em `partner` (a posição, lida todo quadro: quem fala pode
   * se mexer). Ela para, vira para lá, e o jogo volta quando a conversa acaba.
   */
  /** O que o mundo diz às conversas agora (dialogue/flags.ts, WORLD_FACTS). */
  const worldFacts = (): WorldFact[] => {
    const facts: WorldFact[] = [];
    const gate = objectiveCtx.taken('minasoko/templo/porta');
    if (gate || objectiveCtx.has('temple-key')) facts.push('@chave');
    if (gate) facts.push('@templo');
    if (objectiveCtx.has('mizugumo')) facts.push('@mizugumo');
    if (objectiveCtx.taken('templo/abade')) facts.push('@abade');
    if (tide.phase === 'low') facts.push('@mare-baixa');
    if (tide.phase === 'high') facts.push('@mare-alta');
    return facts;
  };
  const startTalk = (id: ConversationId, partner: (() => THREE.Vector3) | null, onEnd?: () => void): boolean => {
    if (!game.playing || player.state !== 'move' || !game.set('dialogue')) return false;
    talkFlags.setFacts(worldFacts());
    talkPartner = partner;
    if (partner) faceTarget(partner());
    void talk.play(CONVERSATIONS[id], talkFlags).then(() => {
      talkPartner = null;
      onEnd?.();
      if (game.mode === 'dialogue') game.set('playing');
    });
    return true;
  };
  // A Nagi do inventário: a versão HD (~90 mil triângulos e atlas de 8192 px, só para esta tela), com os
  // mesmos itens na mão; sem ela, uma cópia da do jogo. O palco desenha na resolução da tela, não
  // na da opção de gráficos: ali o detalhe é o que se quer ver
  let stageNagi: NagiModel | null = null;
  const nagiStage = new NagiStage({
    load: async () => {
      const copy = await NagiModel.load(assets, NAGI_HD_MODEL_URL).catch((err) => {
        console.warn('Sem a Nagi HD, o inventário usa a do jogo', err);
        return NagiModel.load(assets);
      });
      copy.useItemModels(itemModels);
      copy.setMask(mask.on);
      stageNagi = copy;
      return copy;
    },
    resolution: () => Math.min(window.devicePixelRatio || 1, 2),
    lantern: () => inventory.has('paper-lantern'),
  });
  feats.onUnlock((def) => {
    featToast.show(def);
    sounds.achievement(); // fase 8: o som da conquista
  });
  const menu = new GameMenu(
    uiRoot,
    {
      // Do acampamento: primeiro a abertura em pergaminho; depois a Nagi se levanta, a câmera
      // chega e só então o jogo começa
      play: () => {
        saves.clear();
        pin = null;
        health.restoreMax(healthConfig.max);
        health.fill();
        checkpoints.reset();
        inventory.clear();
        mask.reset();
        carried.lit = false;
        playSeconds = 0;
        pickupLedger.clear();
        pickups?.clearDropped();
        savedWaters = {};
        waterLevels.reset();
        for (const f of GAME_FEATURES) f.reset?.();
        freshVillage();
        if (mogu) mogu.dish = 1;
        objectives.reset();
        questLog.clear();
        talkFlags.clear();
        announceGoal = true;
        // Jogo novo: o tutorial começa do zero (as dicas só existem nele; continuar não mostra nenhuma)
        tips.reset();
        tutorial = true;
        tipPlay.walked = tipPlay.played = 0;
        if (!title?.showing) return void game.set('playing');
        if (!game.set('story')) return;
        void intro.play().then(() => {
          if (title?.showing) title.begin(() => game.set('playing'));
          else game.set('playing');
        });
      },
      hasSave: () => canSave() && saves.exists,
      continueGame: () => void continueGame(),
      resume: () => game.set(talk.active ? 'dialogue' : 'playing'),
      toTitle: () => void toTitle(),
      // Parte C (fase 8): cabeçalho da pausa, aba Dados e reduzir movimento para os créditos
      status: () => ({ playTime: playTime(), objective: objectives.current?.text ?? null }),
      data: {
        exportSave: () => {
          if (game.mode === 'paused') saveNow();
          return exportSave(saves);
        },
        importSave: (json) => {
          const save = importSave(json, (id) => Object.hasOwn(MAPS, id), itemDef);
          return !!save && saves.write(save);
        },
        clearAll: () => {
          // Primeiro a memória (senão a próxima conquista ou dica regravaria o que foi apagado)
          feats.clear();
          tips.reset();
          clearAllData(browserStorage() as Storage | null);
        },
      },
      reducedMotion: () => reducedMotion,
    },
    settings,
    {
      data: () => {
        if (!mapData && level instanceof WorldLevel) {
          const world = level;
          const { terrain } = world;
          mapData = buildMapData(
            {
              size: terrain.size,
              center: terrain.center,
              heightAt: (x, z) => terrain.heightAt(x, z),
              // O mapa mostra o mar médio; o que só a alta cobre é lodo (margem)
              waterAt: (x, z) => world.waterDepthAtTide(x, terrain.heightAt(x, z), z, 0) > 0.05,
              flatsAt: (x, z) => world.waterDepthAtTide(x, terrain.heightAt(x, z), z, tideConfig.high) > 0.05,
              trailAt: world.def.trailAt ?? trailAt,
              // Mapa sem árvores (o templo) não tem bosque
              groveAt: world.def.trees?.density === 0 ? undefined : groveAt,
              paths: world.def.paths,
            },
            // ~1 amostra por metro: de perto, a margem não sai em degraus
            Math.round(terrain.size),
          );
        }
        return mapData;
      },
      marks: () => {
        if (!mapMarks && level instanceof WorldLevel) mapMarks = buildMapMarks(level.def, level.footprints, (id) => MAPS[id]);
        return mapMarks;
      },
      player: () => ({ x: player.object.position.x, z: player.object.position.z, facing: player.visualFacing }),
      pin: () => {
        const here = mapOf()?.def.id;
        if (!pin) return { here: null, elsewhere: null };
        return pin.map === here ? { here: { x: pin.x, z: pin.z }, elsewhere: null } : { here: null, elsewhere: MAPS[pin.map]?.name ?? null };
      },
      goal: () => {
        const goal = objectives.current;
        const here = mapOf()?.def.id;
        if (!goal) return null;
        const home = MAPS[goal.map];
        return goal.map === here
          ? { text: goal.text, here: home ? objectivePoint(goal, home) : null, elsewhere: null }
          : { text: goal.text, here: null, elsewhere: home?.name ?? null };
      },
      setPin: (at) => {
        const world = mapOf();
        if (world) pin = at ? { map: world.def.id, x: at.x, z: at.z } : null;
      },
    },
    menuSounds,
    new GenerativeMusic(audio.context, audio.channelInput('music'), MENU_SCORE),
    inventory,
    (stack) => dropAhead(stack.id, stack.count),
    {
      stage: nagiStage,
      // Os itens-chave com uso (a máscara kawauso: pôr e tirar), pela aba deles
      keyUse: {
        usable: (id) => hasUse(id),
        label: (id) => (id === 'kawauso-mask' ? (mask.on ? 'Tirar' : mask.canToggle() ? 'Pôr' : `Pôr (${Math.ceil(mask.cooldown)} s)`) : null),
        ready: (id) => id !== 'kawauso-mask' || mask.canToggle(),
        use: (id) => {
          useKey({ health, inventory, mask }, id);
          nagi.setMask(mask.on);
          stageNagi?.setMask(mask.on);
        },
      },
      quests: {
        story: () => questLog.storyEntries(OBJECTIVES, objectives.index, (id) => MAPS[id]?.name),
        village: () => questLog.villageEntries(),
      },
      feats,
    },
  );
  // Abertura: o pergaminho que conta a história, com a música dela
  const intro = new ScrollCutscene(uiRoot, { panels: INTRO, text: text.story, reducedMotion, sounds: menuSounds });
  // Fim do templo (Parte C, fase 8): o pergaminho com o tempo jogado e o que foi achado. Se a coda
  // acabar com ela fora do jogo (pausa, conversa), espera voltar a jogar; voltar ao título desiste.
  const chapter = new ChapterScreen(uiRoot, { sounds: menuSounds, reducedMotion: () => reducedMotion });
  let chapterPending = false;
  const showChapter = (): void => {
    // Já mostrado (a coda de novo e o "espera voltar a jogar" no mesmo instante): uma vez só
    if (pickupLedger.isTaken(ABBOT_CHAPTER_KEY, Date.now())) return;
    chapterPending = !game.set('chapter');
    if (chapterPending) return;
    // Mostrado de fato: vai no save (sem a marca, o salão vencido dispara o fim de novo)
    pickupLedger.claim(ABBOT_CHAPTER_KEY);
    saveNow();
    const seals = Math.max(0, Math.round((health.max - healthConfig.max) / healthConfig.inkSeal));
    const keys = inventory.keyItems.filter((id) => !id.startsWith('dev-')).map((id) => itemDef(id)?.name ?? id);
    void chapter.show({ title: text.chapter.temple, playTime: playTime(), found: chapterFound(seals, keys) }).then(() => game.set('playing'));
  };
  game.onChange((mode) => {
    if (mode === 'title') chapterPending = false;
    else if (mode === 'playing' && chapterPending) queueMicrotask(showChapter);
  });
  // O Abade vencido, depois da coda (enemies/abbot-feature.ts), abre o pergaminho
  ABBOT_FEATURE.onDefeated = showChapter;
  const storyMusic = new GenerativeMusic(audio.context, audio.channelInput('music'), STORY_SCORE);
  let openMap = false; // a tecla do mapa pausa já abrindo o mapa
  let openInventory = false; // e a do inventário, já no inventário
  const enterMode = (): void => {
    // O que as features põem na tela (a barra do chefe) segue o HUD: só jogando
    eachFeature((f) => f.setHudVisible?.(game.playing));
    // Na viagem ninguém joga nem vê menu: o véu cobre tudo, e o mouse continua preso
    if (game.mode === 'travel') {
      input.setEnabled(false);
      hud.setVisible(false);
      subtitle.setVisible(false);
      debug.setSuppressed(true);
      return;
    }
    // Fim de capítulo: o pergaminho na frente e o mouse solto para o botão; o salão segue lá atrás
    if (game.mode === 'chapter') {
      input.setEnabled(false);
      for (const part of [hud, subtitle, tipBox, dishMeter, strideRing, healthStrokes, postureBar, hotbar, waypoint, compass, prompt, commandPrompt]) part.setVisible(false);
      debug.setSuppressed(true);
      if (document.pointerLockElement) document.exitPointerLock();
      return;
    }
    // Na abertura o acampamento continua lá atrás (fogueira e vento), mas o menu sai e a música muda
    if (game.mode === 'story') {
      menu.hide();
      storyMusic.start();
      return;
    }
    storyMusic.stop();
    // Na conversa a música e o vento seguem; a caixa entra e o HUD do jogo sai da frente
    const talking = game.mode === 'dialogue';
    talk.setVisible(talking);
    if (talking) {
      menu.hide();
      input.setEnabled(false);
      for (const part of [subtitle, tipBox, dishMeter, healthStrokes, postureBar, hotbar, waypoint, compass, prompt, commandPrompt]) part.setVisible(false);
      debug.setSuppressed(true);
      input.lockPointer();
      return;
    }
    const playing = game.playing;
    // No acampamento quem aparece é o Mogu da tela de início, espiando do lago
    if (mogu) mogu.object.visible = !(game.mode === 'title' && title);
    input.setEnabled(playing);
    hud.setVisible(playing);
    subtitle.setVisible(playing);
    tipBox.setVisible(playing);
    dishMeter.setVisible(playing);
    strideRing.setVisible(playing);
    healthStrokes.setVisible(playing);
    postureBar.setVisible(playing);
    hotbar.setVisible(playing);
    waypoint.setVisible(playing);
    compass.setVisible(playing);
    prompt.setVisible(playing);
    commandPrompt.setVisible(playing);
    const onTitle = game.mode === 'title';
    // O vento de fundo sopra durante o jogo e, mais fraco, no acampamento da tela de início
    sounds.setWind(playing || (onTitle && !!title), onTitle ? 0.15 : (mapOf()?.def.wind ?? 0.5));
    sounds.setFire(onTitle && !!title);
    ambience.setOn(playing || (onTitle && !!title));
    if (onTitle) title?.enter();
    // Música do jogo: entra ao jogar e dá lugar à do menu na pausa e no título
    if (playing) music.start();
    else music.stop();
    // O painel de debug ficaria por cima do rolo do menu
    debug.setSuppressed(!playing);
    if (playing) {
      menu.hide();
      input.lockPointer();
    } else {
      if (document.pointerLockElement) document.exitPointerLock();
      // Abrindo direto no mapa ou na bolsa, o som é o deles, não o do rolo (fase 8)
      if (game.mode !== 'title' && (openMap || openInventory)) menuSounds.openWith(openMap ? () => sounds.mapOpen() : () => sounds.bagOpen());
      menu.show(game.mode === 'title' ? 'title' : 'paused', openMap ? 'map' : openInventory ? 'inventory' : undefined);
      openMap = false;
      openInventory = false;
    }
  };
  game.onChange((mode, previous) => {
    if (mode === 'playing' && announceGoal) {
      announceGoal = false;
      if (objectives.current) waypoint.announce();
    }
    // Pausar salva (inclusive quando a aba sai da frente ou a janela perde o foco); voltar ao jogo
    // também, pelo que ela mexeu na pausa (o marcador no mapa, a mochila)
    // Sair de uma conversa também: o que se escolheu nela fica marcado
    if ((mode === 'paused' && (previous === 'playing' || previous === 'dialogue')) || (mode === 'playing' && (previous === 'paused' || previous === 'dialogue'))) saveNow();
    // Voltar ao título recomeça a fase: a Nagi volta ao ponto de partida
    if (mode === 'title' && previous === 'paused') {
      // No mundo aberto quem a leva de volta (ao acampamento) é a tela de início
      ride?.reset();
      if (!title) player.teleport(level.spawn);
      soundTracker.reset();
      stride.reset();
      bond.reset();
      scout.reset();
      subtitle.clear();
      talk.stop();
    }
    // Saindo do acampamento, o Mogu está no lago, onde espiava: vem nadando até ela
    if (mode === 'playing' && (previous === 'title' || previous === 'story') && title && mogu && level instanceof WorldLevel) {
      const floor = level.terrain.heightAt(MOGU_SPOT.x, MOGU_SPOT.z);
      const depth = level.waterDepthAt(MOGU_SPOT.x, floor, MOGU_SPOT.z);
      const feet = player.feet;
      mogu.place(
        scratch.set(MOGU_SPOT.x, floor + Math.max(0.03, depth - moguConfig.floatLine), MOGU_SPOT.z),
        Math.atan2(feet.x - MOGU_SPOT.x, feet.z - MOGU_SPOT.z),
      );
    }
    enterMode();
    if (mode === 'playing') warnSaveFailed();
  });
  // Com a abertura na frente, o menu só entra quando ela termina (no fim do boot)
  if (boot) {
    input.setEnabled(false);
    hud.setVisible(false);
    debug.setSuppressed(true);
  } else {
    enterMode();
  }
  const pause = (): void => void game.set('paused');
  // Esc com o mouse preso: o navegador solta o mouse e não entrega a tecla; a pausa vem daqui
  document.addEventListener('pointerlockchange', () => {
    if (!input.pointerLocked) pause();
  });
  // Esc sem o mouse preso (ex.: jogando no controle) chega como tecla comum
  window.addEventListener('keydown', (e) => {
    // defaultPrevented: o menu já usou este mesmo Esc para fechar; não é para pausar de novo
    if (e.code === 'Escape' && !e.repeat && !e.defaultPrevented && (game.playing || game.mode === 'dialogue')) pause();
  });
  window.addEventListener('blur', pause);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pause();
  });

  // Debug GUI
  const gp = debug.gui.addFolder('Jogador');
  gp.add(playerConfig, 'walkSpeed', 0.5, 4);
  gp.add(playerConfig, 'jogSpeed', 2, 8);
  gp.add(playerConfig, 'runSpeed', 4, 20);
  gp.add(playerConfig, 'acceleration', 5, 120);
  gp.add(playerConfig, 'deceleration', 5, 120);
  gp.add(playerConfig, 'turnDeceleration', 5, 120);
  gp.add(playerConfig, 'airControl', 0, 1);
  gp.add(playerConfig, 'gravity', 5, 60);
  gp.add(playerConfig, 'fallGravityScale', 1, 3);
  gp.add(playerConfig, 'jumpHeight', 0.2, 4);
  gp.add(playerConfig, 'jumpCutScale', 0.1, 1);
  gp.add(playerConfig, 'coyoteTime', 0, 0.3);
  gp.add(playerConfig, 'landSlow', 0, 1);
  gp.add(playerConfig, 'turnTime', 0.02, 0.3);
  gp.add(playerConfig, 'maxTurnSpeed', 4, 40);
  gp.add(playerConfig, 'rollTime', 0.3, 1.2);
  gp.add(playerConfig, 'rollSpeed', 3, 14);
  gp.add(playerConfig, 'rollEndSpeed', 0, 8);
  gp.add(playerConfig, 'rollSteer', 0, 6);
  const gc = debug.gui.addFolder('Câmera');
  gc.add(cameraConfig, 'distance', 2, 12);
  gc.add(cameraConfig, 'height', 0.5, 3);
  gc.add(cameraConfig, 'sensitivity', 0.2, 3);
  gc.add(cameraConfig, 'fovKick', 0, 15, 0.5).name('Fov a mais correndo (°)');
  gc.add(cameraConfig, 'rollMax', 0, 5, 0.1).name('Inclinação nas curvas (°)');
  gc.add(cameraConfig, 'landDip', 0, 0.4, 0.01).name('Mola do pouso (m)');
  // O campo de visão é configuração do jogador: o debug escreve na mesma
  const shared = {
    get fov(): number {
      return settings.value.camera.fov;
    },
    set fov(v: number) {
      settings.update('camera', { fov: v });
    },
  };
  gc.add(shared, 'fov', 40, 100, 1).listen();
  // Gasta tempo à toa em cada quadro, para ver a qualidade automática descer e voltar a subir.
  // Como numa placa fraca, o gasto cai com o número de pixels: `ms` é o de resolução cheia.
  const strain = { ms: 0 };
  debug.gui.add(strain, 'ms', 0, 80, 1).name('Carga artificial (ms)');
  debug.gui.add(physics, 'debugEnabled').name('Colisores (Rapier)');
  debug.gui.add({ respawn: () => (ride?.reset(), player.teleport(level.spawn)) }, 'respawn').name('Respawn');
  const gt = debug.gui.addFolder('Combate');
  gt.add(trainingConfig, 'dummyToughness', 1, 40, 1).name('Boneco: aguenta (pontos)');
  gt.add(trainingConfig, 'dummyRespawn', 0.5, 15, 0.5).name('Boneco: volta em (s)');
  gt.add(trainingConfig, 'dummyStiffness', 10, 200, 1).name('Boneco: dureza da mola');
  gt.add(trainingConfig, 'dummyDamping', 0, 20, 0.5).name('Boneco: amortecimento');
  gt.add(trainingConfig, 'dummyTiltPerKnock', 0, 0.2, 0.005).name('Boneco: inclina por empurrão');
  gt.add(trainingConfig, 'spinnerSwingSpeed', 2, 16, 0.5).name('Giratório: volta rápida (rad/s)');
  gt.add(trainingConfig, 'spinnerWarnTime', 0.2, 2, 0.05).name('Giratório: aviso (s)');
  gt.add(trainingConfig, 'spinnerSwingTurns', 0.5, 4, 0.25).name('Giratório: voltas');
  gt.add(trainingConfig, 'spinnerKnock', 0, 14, 0.5).name('Giratório: empurrão (m/s)');
  gt.add(playerConfig, 'guardSpeed', 1, 6, 0.1).name('De guarda (m/s)');
  gt.add(lockOnConfig, 'range', 4, 25, 0.5).name('Trava: alcance (m)');
  gt.add(lockOnConfig, 'cameraTurn', 1, 15, 0.5).name('Trava: giro da câmera');
  gt.add(enemyConfig.hp, 'kurozumi-soldier', 1, 30, 1).name('Soldado: vida');
  gt.add(enemyConfig.hp, 'kawauso', 1, 30, 1).name('Kawauso: vida');
  gt.add(enemyConfig.hp, 'funayurei', 1, 30, 1).name('Funayūrei: vida');
  gt.add(enemyConfig.hp, 'nure-onna', 1, 30, 1).name('Nure-onna: vida');
  gt.add(enemyConfig, 'knockScale', 0, 1.5, 0.05).name('Inimigo: recuo');
  gt.add(enemyConfig, 'guardTime', 1, 15, 0.5).name('Inimigo: guarda (s)');
  gt.add(enemyConfig, 'wakeAfter', 2, 120, 1).name('Inimigo: desmaio (s)');
  gt.add(enemyConfig, 'wakeDistance', 0, 40, 1).name('Inimigo: levanta longe (m)');
  const gh = debug.gui.addFolder('Vida');
  gh.add({ hit: () => health.damage(1, 'debug') }, 'hit').name('Dano 1');
  gh.add({ hit2: () => health.damage(2, 'debug') }, 'hit2').name('Dano 2');
  gh.add({ heal: () => health.heal(1) }, 'heal').name('Curar 1');
  gh.add({ fill: () => health.fill() }, 'fill').name('Encher');
  gh.add({ kill: () => health.kill('debug') }, 'kill').name('Morrer');
  gh.add(healthConfig, 'iframes', 0, 3, 0.1).name('Invencibilidade (s)');
  // A defesa (combat/defense.ts, player/guard.ts): as janelas, a postura e a câmera lenta
  const gdf = debug.gui.addFolder('Defesa');
  gdf.add(defenseConfig, 'parryWindow', 0.05, 0.5, 0.01).name('Aparo: janela (s)');
  gdf.add(defenseConfig, 'parryCooldown', 0, 1.5, 0.05).name('Aparo: espera (s)');
  gdf.add(defenseConfig, 'guardCone', 30, 360, 5).name('Guarda: cone (°)');
  gdf.add(defenseConfig, 'guardSpeed', 0.5, 5, 0.1).name('Guarda: velocidade (m/s)');
  gdf.add(defenseConfig, 'blockKnock', 0, 1, 0.05).name('Bloqueio: empurrão (×)');
  gdf.add(defenseConfig, 'postureMax', 2, 30, 1).name('Postura: máximo');
  gdf.add(defenseConfig, 'postureCost', 0, 6, 0.25).name('Postura: por dano');
  gdf.add(defenseConfig, 'parryRelief', 0, 10, 0.5).name('Postura: alívio do aparo');
  gdf.add(defenseConfig, 'postureRegen', 0, 10, 0.25).name('Postura: esvazia (/s)');
  gdf.add(defenseConfig, 'postureRegenStill', 1, 4, 0.1).name('Postura: parada (×)');
  gdf.add(defenseConfig, 'postureDelay', 0, 3, 0.1).name('Postura: espera (s)');
  gdf.add(defenseConfig, 'guardBreakTime', 0.2, 3, 0.1).name('Guarda quebrada (s)');
  gdf.add(defenseConfig, 'perfectWindow', 0, 1, 0.05).name('Esquiva perfeita: janela (rolamento)');
  gdf.add(defenseConfig, 'slowScale', 0.05, 1, 0.05).name('Câmera lenta: escala');
  gdf.add(defenseConfig, 'slowTime', 0, 2, 0.05).name('Câmera lenta: dura (s)');
  gdf.add(defenseConfig, 'slowEase', 0, 1, 0.05).name('Câmera lenta: volta (s)');
  gdf.add(defenseConfig, 'counterWindow', 0.1, 2, 0.05).name('Contra-golpe: janela (s)');
  gdf.add(defenseConfig, 'staggerTime', 0.2, 3, 0.1).name('Cambaleio (s)');
  gdf.add(clashFxConfig, 'parrySparks', 0, 60, 1).name('Faíscas do aparo');
  gdf.add({ slow: () => timeWarp.slow(defenseConfig.slowScale, defenseConfig.slowTime, defenseConfig.slowEase) }, 'slow').name('Testar câmera lenta');
  gdf.add({ posture: () => player.guard.absorb(2) }, 'posture').name('Encher postura (dano 2)');
  // Os gestos e camadas da Nagi, para revisar sem montar a situação
  const gn = debug.gui.addFolder('Nagi');
  const heldFor: Partial<Record<StandGesture, string>> = { pickup: 'onigiri', eat: 'onigiri', offer: 'cucumber', receive: 'onigiri', drop: 'cucumber' };
  for (const name of STAND_GESTURES) gn.add({ [name]: () => nagiAct(name, null, () => {}, heldFor[name] ?? null) }, name).name(`Gesto: ${name}`);
  gn.add({ reach: () => animator.pulse('reach') }, 'reach').name('Camada: reach');
  gn.add({ hurt: () => animator.pulse('hurt') }, 'hurt').name('Camada: hurt');
  gn.add(animator, 'breath', 0, 1, 0.01).name('Fôlego gasto').listen();
  gn.add(
    {
      down: () => {
        animator.collapse();
        setTimeout(() => animator.rise(), 2500);
      },
    },
    'down',
  ).name('Cair de joelhos e levantar');
  if (import.meta.env.DEV) {
    const gi = debug.gui.addFolder('Itens');
    // Os itens do jogo, uma pilha de cada (pela metade); os que valem na hora aplicam o efeito
    const games = gi.addFolder('Itens do jogo');
    games.close();
    for (const def of GAME_ITEMS) {
      const n = def.id === 'mon' ? 10 : Math.max(1, Math.ceil(def.maxStack / 2));
      const give = (): void => void (takeInstant({ health, inventory }, def.id, n) ?? inventory.add(def.id, n));
      games.add({ give }, 'give').name(n > 1 ? `${def.name} ×${n}` : def.name);
    }
    gi.add({ stone: () => inventory.add('dev-stone', 16) }, 'stone').name('Pedra de teste ×16');
    gi.add({ charm: () => inventory.add('dev-charm', 1) }, 'charm').name('Amuleto de teste');
    gi.add({ key: () => inventory.add('dev-key', 1) }, 'key').name('Chave de teste');
    gi.add({ clear: () => inventory.clear() }, 'clear').name('Esvaziar');
    gi.add(
      {
        drop: () => dropAhead('onigiri', 1),
      },
      'drop',
    ).name('Largar onigiri aqui perto');
    gi.add({ reset: () => pickupLedger.clear() }, 'reset').name('Itens do chão de volta');
  }
  stride.addDebug(debug.gui);
  // Troca de cena: recarrega a página com ?scene=...
  const SCENES: Record<string, string> = {
    'Fase de movimento': 'test',
    'Mundo (terreno e água)': 'world',
    'Visualizador de modelos': 'viewer',
  };
  debug.gui
    .add({ scene: Object.values(SCENES).includes(sceneName) ? sceneName : 'test' }, 'scene', SCENES)
    .name('Cena')
    .onChange((v: string) => (location.search = v === 'world' ? '' : `?scene=${v}`));
  level.addDebug?.(debug.gui);
  {
    const gm = debug.gui.addFolder('Maré');
    const view = {
      get fase(): string {
        return `${tide.phase} · ${tide.level.toFixed(2)} m`;
      },
    };
    gm.add(view, 'fase').name('Agora').listen().disable();
    gm.add(tide, 'progress', 0, 0.999, 0.001).name('Ponto do ciclo').listen();
    gm.add(tideConfig, 'speed', 0, 20, 0.5).name('Velocidade (0 congela)');
    gm.add({ low: () => tide.jump('low') }, 'low').name('Ir para a baixa');
    gm.add({ high: () => tide.jump('high') }, 'high').name('Ir para a alta');
    gm.add({ call: () => tide.call() }, 'call').name('Tocar o sino da maré');
    gm.close();
  }
  {
    // As conversas de teste: com o Mogu, ele é quem responde; as outras, com alguém à frente dela
    const gd = debug.gui.addFolder('Conversa');
    for (const id of Object.keys(CONVERSATIONS) as ConversationId[]) gd.add({ go: () => devTalk(id) }, 'go').name(id);
    gd.add({ clear: () => talkFlags.clear() }, 'clear').name('Apagar as marcas');
    gd.close();
  }

  // Troca de mapa com o jogo rodando: o mapa atual sai inteiro do mundo e o outro entra no lugar.
  // `gateId`: o portão por onde a Nagi chega; sem ele, ela nasce no ponto de partida do mapa.
  let swapping = false;
  const loadMap = async (id: string, gateId?: string): Promise<void> => {
    if (swapping || !(level instanceof WorldLevel)) return;
    swapping = true;
    // Sem mapa nenhum no mundo (o pedido e o de antes falharam): os loops seguem parados
    let lost = false;
    try {
      const leaving = mapOf();
      // Onde ela estava: se o mapa novo não carregar, o de antes volta e ela fica no mesmo lugar
      const back = leaving && { id: leaving.def.id, at: player.feet.clone(), facing: player.facing, yaw: cam.yaw, pitch: cam.pitch };
      if (leaving && village) giftMemory.set(leaving.def.id, { ago: village.giftMemory(), leftAt: performance.now() });
      ride?.reset();
      // Continuando um jogo salvo em outro mapa, a tela de início some aqui, antes de o "continuar"
      // poder tirá-la: sai dela agora, ou a Nagi chega ao mapa novo ainda na pose sentada
      title?.exit();
      title?.dispose();
      title = null;
      featuresOut();
      level.dispose();
      lock.release();
      yard?.dispose();
      yard = null;
      targets.clear();
      // O mapa velho já saiu da física: falhar aqui não pode deixar `level` apontando para ele
      const swap = await loadMapOrReturn((m) => WorldLevel.load(getMap(m), physics, scene, assets), id, back?.id ?? null).catch((err) => {
        lost = true;
        veil.hold(text.travel.lost);
        throw err;
      });
      const def = getMap(swap.id);
      const next = swap.level;
      level = next;
      scene.add(next.root);
      yard = makeYard();
      addMapTargets(next);
      kunai.clear();
      lob.clear();
      for (const t of Object.values(toolUsers)) t.clear();
      smoke.clear();
      caltrops.clear();
      tegata.reset();
      enemyMarks.clear();
      noticeWatch.clear();
      birdCalls.clear();

      const gate = swap.failure ? undefined : def.gates.find((g) => g.id === gateId);
      if (swap.failure && back) {
        // O de antes voltou: ela fica onde estava, de frente para o portão
        player.teleport(back.at);
        player.face(back.facing);
        cam.yaw = back.yaw;
        cam.pitch = back.pitch;
      } else if (gate) {
        const arrival = gateArrival(gateSiteOf(def, gate));
        player.teleport(new THREE.Vector3(arrival.x, next.terrain.heightAt(arrival.x, arrival.z) + 0.05, arrival.z));
        player.face(arrival.facing);
        // A câmera chega atrás dela, olhando para dentro do mapa
        cam.yaw = arrival.facing + Math.PI;
        cam.pitch = 0.22;
      } else {
        player.teleport(next.spawn);
      }
      waterGuard.setLevel({ spawn: player.feet.clone(), waterDepthAt: (x, y, z) => next.waterDepthAt(x, y, z) });
      // O mesmo mundo da abertura (com o `noRide` da água parada do templo)
      mogu?.setWorld(moguWorld());
      ride?.setWorld(moguWorld());
      moguBeside();
      gates = new GateWatch(def);
      const memory = giftMemory.get(def.id);
      const away = memory ? (performance.now() - memory.leftAt) / 1000 : 0;
      village = new VillageDirector(next.villagers, memory && new Map([...memory.ago].map(([i, ago]) => [i, ago + away])));
      pickupView.clear();
      footFx.clear();
      // A defesa volta ao zero no mapa novo: sem postura, sem câmera lenta, sem faísca no ar
      clashFx.clear();
      timeWarp.reset();
      player.guard.reset();
      pickups = makePickups();
      soundTracker.reset();
      stride.reset();
      bond.reset();
      scout.reset();
      subtitle.clear();
      mapData = null;
      mapMarks = null;

      const wanted = def.score ?? GAME_SCORE;
      if (wanted !== score) {
        music.stop();
        score = wanted;
        music = new GenerativeMusic(audio.context, audio.channelInput('music'), score);
      }
      title = await createTitle();
      readWorld();
      applySettings(settings.value);
      // O mapa novo ainda compila shaders e monta a sombra: esses quadros não contam
      governor.hold();
      next.addDebug(debug.gui);
      featuresIn();
      // O mapa de antes está de volta e inteiro; quem pediu a troca fica sabendo que ela não houve
      // (a viagem não salva nem conta a chegada)
      if (swap.failure) throw swap.failure;
    } finally {
      swapping = lost;
    }
  };

  // Viagem por um portão: a tela escurece com o nome da província de chegada, o mapa troca e o
  // jogo volta com a Nagi do outro lado
  const veil = new Veil(uiRoot, reducedMotion);
  const travel = async (to: Gate['to']): Promise<void> => {
    const target = MAPS[to.map];
    if (!target || !game.set('travel')) return;
    const hadPointer = input.pointerLocked;
    try {
      sounds.gate(); // fase 8: o portão rangendo ao atravessar
      await veil.cover({ kanji: target.kanji, name: target.name, note: text.travel[target.element] });
      // O nome fica na tela tempo de ser lido, mesmo que o mapa carregue num instante
      await Promise.all([loadMap(to.map, to.gate), wait(reducedMotion ? 600 : 1500)]);
      bond.arrive(target.element);
      saveNow();
    } catch (err) {
      console.error(`A viagem para ${target.name} falhou`, err);
    } finally {
      game.set('playing');
      void veil.reveal();
      // Esc no meio da viagem soltou o mouse sem pausar: a pausa entra agora
      if (hadPointer && !input.pointerLocked) pause();
    }
  };
  // A vida acabou: a tela escurece e a Nagi volta à última lanterna (ou, sem nenhuma, à partida do
  // mapa), em outro mapa se for o caso, com a vida cheia e um instante de invencibilidade. Os itens
  // ficam como estavam.
  const respawn = async (): Promise<void> => {
    if (!game.set('travel')) {
      health.fill();
      return;
    }
    const hadPointer = input.pointerLocked;
    try {
      // Ela cai de joelhos antes de a tela escurecer
      const fall = player.state === 'move' && player.grounded && !ride?.mounted ? animator.collapse() : 0;
      sounds.nagiFall(); // fase 8: os joelhos no chão e o fôlego saindo
      // Quem está perto leva a mão à boca
      village?.nagiDown(player.feet);
      // O Mogu perto vê: tapa os olhos, aflito
      if (mogu?.object.visible && !mogu.ridden && mogu.feet.distanceTo(player.feet) < 14) {
        mogu.play('coverEyes');
        moguVoice.play('worry', 0.8);
      }
      if (fall > 0) await wait(reducedMotion ? 300 : fall * 750);
      await veil.cover();
      ride?.reset();
      const back = checkpoints.current;
      // Se o mapa da lanterna não carregar, o de agora volta: ela renasce no ponto de partida dele
      if (back && back.map !== mapOf()?.def.id && MAPS[back.map]) await loadMap(back.map).catch((err) => console.error('A volta à lanterna falhou', err));
      const world = mapOf();
      if (back && world && back.map === world.def.id) {
        const at = new THREE.Vector3(back.x, Math.max(back.y, world.terrain.heightAt(back.x, back.z) + 0.05), back.z);
        player.teleport(at);
        player.face(back.facing);
        cam.yaw = back.facing + Math.PI;
        cam.pitch = 0.22;
        waterGuard.setLevel({ spawn: at, waterDepthAt: (x, y, z) => world.waterDepthAt(x, y, z) });
      } else {
        player.teleport(level.spawn);
        if (world) waterGuard.setLevel({ spawn: level.spawn, waterDepthAt: (x, y, z) => world.waterDepthAt(x, y, z) });
      }
      moguBeside();
      // Volta ajoelhada diante da lanterna e se levanta quando a tela clareia
      animator.kneel();
      await wait(reducedMotion ? 200 : 600);
    } finally {
      animator.rise();
      nagiEvents.push('rise');
      // Renasce com a guarda inteira e o tempo normal
      player.guard.reset();
      timeWarp.reset();
      health.fill();
      health.protect(healthConfig.respawnGrace);
      game.set('playing');
      saveNow();
      void veil.reveal();
      sounds.nagiRevive(); // fase 8: a chama da lanterna e o fôlego de volta
      if (hadPointer && !input.pointerLocked) pause();
    }
  };
  health.onDeath(() => void respawn());
  // Voltar ao menu principal: a tela de início fica no mapa inicial, então de outro mapa viaja-se até lá
  /** Continuar ou voltar ao título em andamento (o véu escurecendo): o menu não aceita mais nada. */
  let menuBusy = false;
  const toTitle = async (): Promise<void> => {
    if (menuBusy) return;
    timeWarp.reset();
    // O que ela mexeu na pausa (marcador, mochila) vai junto
    saveNow();
    if (mapOf() && mapOf()!.def.id !== HOME_MAP) {
      menuBusy = true;
      menu.setBusy(true);
      try {
        await veil.cover();
        await loadMap(HOME_MAP);
        game.set('title');
      } catch (err) {
        console.error('A volta ao título falhou', err);
      } finally {
        menuBusy = false;
        menu.setBusy(false);
        void veil.reveal();
      }
    } else {
      game.set('title');
    }
  };
  // Continuar o jogo salvo: a tela escurece, o mapa do save entra (se for outro) e a Nagi aparece
  // onde estava, com o Mogu ao lado e o prato como estava. Sem a abertura nem o acampamento.
  const continueGame = async (): Promise<void> => {
    const save = saves.load();
    if (!save || game.mode !== 'title' || swapping || menuBusy) return;
    menuBusy = true;
    menu.setBusy(true);
    tutorial = false;
    tipBox.hide();
    try {
      await veil.cover();
      if (mapOf()?.def.id !== save.map) await loadMap(save.map);
      else pickups?.clearDropped();
      // Os presentes voltam do save (save v1: todos liberados, como antes)
      freshVillage(save.gifts);
      title?.exit();
      ride?.reset();
      const world = mapOf()!;
      if (save.tide) tide.restore(save.tide);
      world.setTide(tide.level);
      savedWaters = save.waters ?? {};
      waterLevels.restore(savedWaters);
      for (const id of waterLevels.ids) world.setWaterLevel(id, waterLevels.levelOf(id));
      // Com as águas já no nível do save: se o lugar salvo ficou fundo (o sino tocado antes do
      // autosave), ela aparece na lanterna do ponto de retorno ou na partida do mapa
      const spot = continueSpot(world.def.id, save, save.checkpoint ?? null, level.spawn, { floorAt: (x, z) => world.terrain.heightAt(x, z), depthAt: (x, y, z) => world.waterDepthAt(x, y, z) }, playerConfig.wadeDepth);
      const at = new THREE.Vector3(spot.x, spot.y, spot.z);
      player.teleport(at);
      player.face(spot.facing);
      cam.yaw = spot.facing + Math.PI;
      cam.pitch = 0.22;
      waterGuard.setLevel({ spawn: at, waterDepthAt: (x, y, z) => world.waterDepthAt(x, y, z) });
      // O rumo antes de jogar: entrar em "jogando" é o que mostra ele na tela
      objectives.restore(save.objective);
      announceGoal = true;
      game.set('playing');
      // Depois da troca de estado: saindo do título o Mogu iria para o lago
      moguBeside();
      if (mogu) mogu.dish = save.dish;
      health.restoreMax(save.maxHealth ?? healthConfig.max);
      health.restore(save.health ?? health.max);
      checkpoints.restore(save.checkpoint ?? null);
      inventory.load(save.inventory ?? null);
      // Depois do inventário: sem a máscara na mochila, nada fica no rosto (player/kawauso-mask.ts)
      mask.restore(save.mask, inventory.has('kawauso-mask'));
      carried.lit = false;
      pickupLedger.restore(save.pickups ?? null);
      TEMPLE_MECHANISMS.restoreFills(save.fills);
      playSeconds = save.playTime ?? 0;
      pin = save.pin ?? null;
      questLog.load(save.quests);
      talkFlags.load(save.talk);
      // Um jogo salvo de antes das conquistas: o que ele já tem conta
      reportStory();
      reportBag();
      feats.report('met', questLog.metCount);
      feats.report('requests', questLog.doneCount);
      saveClock = 0;
    } catch (err) {
      console.error('O jogo salvo não carregou', err);
    } finally {
      menuBusy = false;
      menu.setBusy(false);
      void veil.reveal();
    }
  };
  // O mapa do começo já está montado: as features entram agora; e a reverência do Mogu chega a elas
  featuresIn();
  if (mogu) mogu.onSpill = (at, amount) => eachFeature((f) => f.moguSpill?.(featureCtx, at, amount));
  if (mapOf()) {
    const names = Object.fromEntries(Object.values(MAPS).map((m) => [m.name, m.id]));
    debug.gui
      .add({ map: mapOf()!.def.id }, 'map', names)
      .name('Mapa')
      .onChange((id: string) => void loadMap(id));
  }

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });

  // Aba voltando do segundo plano: os primeiros quadros não dizem nada do desempenho
  document.addEventListener('visibilitychange', () => governor.hold());

  // Qualidade automática e contador de FPS: uma vez por quadro, com o tempo que ele levou
  let fpsTime = 0;
  let fpsFrames = 0;
  const watchFrame = (frameDt: number): void => {
    const g = settings.value.graphics;
    const auto = g.quality === 'auto';
    // No menu de pausa o mundo está parado: o quadro sai mais leve do que no jogo
    if (auto && game.mode !== 'paused' && !swapping && governor.sample(frameDt)) {
      // Trocar de nível mexe em sombras, grama e névoa; a resolução dinâmica, só no tamanho do quadro
      if (governor.level !== g.autoLevel) settings.update('graphics', { autoLevel: governor.level });
      else {
        const resolution = resolveGraphics(g, governor.scale).resolution;
        if (renderer.getPixelRatio() !== resolution) renderer.setPixelRatio(resolution);
      }
    }
    if (!g.showFps) return;
    fpsTime += frameDt;
    fpsFrames++;
    if (fpsTime < 0.5) return;
    const fps = Math.round(fpsFrames / fpsTime);
    fpsTime = fpsFrames = 0;
    const mode = auto ? `${text.settings.qualityOptions.auto.toLowerCase()}: ${text.settings.qualityOptions[governor.level].toLowerCase()}` : text.settings.qualityOptions[g.quality].toLowerCase();
    hud.setFps(`${fps} fps · ${mode} · ${renderer.getPixelRatio().toFixed(2).replace('.', ',')}×`);
  };

  // Loop: lógica e física em passo fixo, render interpolado.
  // Pausado, o mundo congela (nem a física nem o relógio dos shaders andam) mas a cena segue
  // sendo desenhada atrás do menu. No título o mundo fica vivo, só que sem ninguém no controle.
  // Na câmera lenta (esquiva perfeita) o `frameDt` do render vem escalado, como a física: o mundo,
  // a animação e as partículas desaceleram; áudio, menus e HUD andam no `realDt`.
  let time = 0;
  const loop = new Loop(
    PHYSICS_STEP,
    (dt) => {
      // Na troca de mapa não há chão: a física espera
      if (game.mode === 'paused' || swapping) return;
      if (input.consume('debug') && devTools) {
        physics.debugEnabled = debug.toggle();
        hud.setDebug(debug.enabled);
      }
      // No acampamento o Mogu do jogo espera fora de cena
      const moguOn = mogu?.object.visible;
      // O botão de interagir: subir no Mogu, acender, cumprimentar (ui/interaction.ts); a reverência
      // e, sem nada disso por perto, o chamado ficam para o vínculo com o Mogu, mais abaixo
      let bondInteract = false;
      // Os efeitos dos gestos cuja deixa chegou; fora da partida, os que esperam acontecem já
      settleActs(!game.playing);
      // A Nagi HD do inventário (~6 MB) só é baixada na primeira abertura da mochila (ui/nagi-stage.ts):
      // quem nunca abre não paga o download, e ele não disputa banda com o mapa no começo da partida
      if (game.playing && player.state !== 'ride' && input.consume('interact') && !acting.length) {
        const choice = interactionNow();
        // Rolando, golpeando ou no ar o botão não faz nada (nem chama o Mogu, que viria à toa)
        if (!choice) bondInteract = player.state === 'move';
        else if (choice.kind === 'bow') bondInteract = true;
        else choice.run();
      }
      // Montada, o input vai para o Mogu
      if (moguOn) ride?.preStep(dt, input, cam.yaw);
      if (game.playing && moguOn && input.consume('command')) {
        command();
        tipDone('command');
      }
      if (game.playing) {
        health.update(dt);
        // A cabaça vazia enche quando ela entra na água
        if (player.waterDepth >= itemUseConfig.gourdRefillDepth && inventory.replace('gourd-empty', 'gourd')) {
          hotbar.notify(text.inventory.gourdFilled);
          sounds.pickup(); // fase 8: som próprio de pegar item
        }
        // Sem a lanterna, na água funda ou montada, ela apaga
        if (carried.lit && (!inventory.has('paper-lantern') || !carried.canLight)) carried.lit = false;
        // Itens no chão: passar por cima pega (o que não couber fica lá)
        // O selo de tinta e as moedas valem na hora, sem ocupar espaço
        const take = (item: string, count: number): number => takeInstant({ health, inventory }, item, count) ?? inventory.add(item, count);
        for (const e of pickups?.update(dt, player.feet, Date.now(), take) ?? []) {
          if (e.kind === 'taken') {
            hotbar.notify(`+${e.got} ${itemDef(e.pickup.item)?.name ?? e.pickup.item}`);
            sounds.pickup(); // fase 8: som próprio de pegar item
            // O item voa até a mão: parada, ela se abaixa e pega; andando, só o braço desce
            pickupView.collect(e.pickup.key);
            const slow = player.state === 'move' && player.grounded && Math.hypot(player.velocity.x, player.velocity.z) < 0.6;
            if (acting.length === 0 && slow) nagiAct('pickup', null, () => {}, e.pickup.item);
            else animator.pulse('reach');
          } else hotbar.notify(text.inventory.full);
        }
        // A barra de atalhos: teclas 1–9, roda do mouse e d-pad escolhem; Usar usa o escolhido
        const slot = input.consumeHotbar();
        if (slot !== null) inventory.select(slot);
        const steps = input.consumeCycle();
        for (let i = 0; i < Math.min(Math.abs(steps), HOTBAR_SLOTS); i++) inventory.cycle(Math.sign(steps));
        // Largar: um do espaço escolhido (com Ctrl, a pilha toda), à frente dela
        // Sai da mochila na hora; cai no chão quando a mão solta (o gesto de largar)
        const drop = input.consumeDrop();
        if (drop && inventory.dropFromSlot(inventory.selected, drop === 'all', (s) => canDrop() && (nagiAct('drop', null, () => dropAhead(s.id, s.count), s.id), true))) menuSounds.play('adjust');
        // Usar: a recusa é na hora; o efeito (e o som) vêm com o gesto. Um uso por vez
        if (input.consume('useItem') && !acting.some((a) => a.gesture === 'eat' || a.gesture === 'offer' || a.gesture === 'kindle' || a.gesture === 'throw' || a.gesture === 'blow' || a.gesture === 'scatter')) {
          const feeding = moguToFeed();
          const perform = (use: PendingUse): void => {
            const toMogu = use.gesture === 'offer' && mogu ? mogu.feet : null;
            // A kunai vai no alvo travado: ela vira para ele antes de jogar
            const aimed = use.gesture === 'throw' || use.gesture === 'blow' || use.gesture === 'scatter';
            const face = toMogu ?? (aimed && lock.target ? lock.target.position : null);
            const run = () => {
              if (!use.run()) return;
              if (!aimed) menuSounds.play('confirm');
              if (toMogu) feats.bump('fedMogu');
            };
            // Sem gesto, o efeito é na hora; com gesto, só na deixa dele (uma vez)
            if (!use.gesture) {
              run();
              return;
            }
            // A lanterna vai na faixa: o gesto de acender é com a mão vazia
            nagiAct(use.gesture, face, run, use.gesture === 'kindle' ? null : use.item);
            if (use.gesture === 'eat') {
              nagiEvents.push('eat');
              villageEvents.push({ kind: 'eat', item: use.item });
            }
          };
          const result = useSelected({ health, inventory, mogu: feeding, lantern: inventory.has('paper-lantern') ? carried : null, kunai, tools, mask }, perform);
          if (result !== 'used' && result !== 'empty') hotbar.refuse();
        }
      }
      // A trava de mira: o botão trava o alvo mais ao centro da tela, ou solta; montada, nada trava
      if (input.consume('lockOn') && game.playing && !ride?.mounted) lock.toggle(player.feet, cam.yaw, player.combatTargets);
      if (ride?.mounted || !game.playing) lock.release();
      lock.update(dt, player.feet, player.combatTargets);
      player.lockTarget = lock.target ? lock.target.position : null;
      player.fixedUpdate(dt, input, cam.yaw);
      // O golpe acertou: a pose para um instante e a câmera dá um tranco (maior no finalizador)
      // Cada golpe que começa: a vila vê (e aplaude o final, ou se assusta com o giro e o mergulho)
      if (player.attackCount !== lastAttacks) {
        lastAttacks = player.attackCount;
        if (player.state === 'attack') villageEvents.push({ kind: 'strike', finisher: !!player.attack.finisher, around: !!player.attack.around });
      }
      if (player.attackHits !== lastHits) {
        const heavy = !!player.attack.finisher;
        hitStop = Math.max(hitStop, heavy ? STRIKE_STOP * 1.6 : STRIKE_STOP);
        cam.shake(heavy ? 0.32 : 0.16);
        lastHits = player.attackHits;
      }
      if (moguOn) {
        mogu!.fixedUpdate(dt, player.feet, player.facing);
        // Os jatos que saíram da boca dele neste passo
        for (const shot of mogu!.takeShots()) {
          const from = mogu!.mouth(aim).clone();
          jets.fire(from, shot, () => douse(shot, from));
          sounds.jet();
        }
        // Os barulhos dele: respingos, o estalo do bico, o esguicho de quem boia
        const m = mogu!;
        const near = 1 / (1 + (m.feet.distanceTo(player.feet) / 9) ** 2);
        for (const noise of m.takeNoises()) {
          const f = m.feet;
          const surface = f.y + Math.max(0, level.waterDepthAt?.(f.x, f.y, f.z) ?? 0);
          if (noise === 'splash') footFx.splashAt(f.x, surface, f.z, 0.7, true);
          else if (noise === 'shake') footFx.splashAt(f.x, f.y + 0.55, f.z, 0.45);
          else if (noise === 'drip') footFx.splashAt(f.x, f.y + 0.95, f.z, 0.02);
          else if (noise === 'clack') moguVoice.play('clack', near);
          else if (noise === 'spout') {
            const from = m.mouth(spoutFrom);
            jets.fire(from, spoutTo.set(from.x + Math.sin(m.facing) * 0.6, from.y + 0.05, from.z + Math.cos(m.facing) * 0.6), () => {});
          }
        }
      }
      ride?.seat(dt);
      // Montada: ela se segura nas curvas dele; ele correndo levanta uma onda na frente
      if (mogu && ride?.mounted) {
        const lean = THREE.MathUtils.clamp(mogu.turnRate / 1.4, -1, 1);
        animator.hold('rideLeanL', Math.max(0, lean));
        animator.hold('rideLeanR', Math.max(0, -lean));
        const fast = Math.hypot(mogu.velocity.x, mogu.velocity.z) > 3.6 && mogu.swimming;
        if (fast && (bowWave += dt) > 0.16) {
          bowWave = 0;
          const f = mogu.feet;
          const surface = f.y + Math.max(0, level.waterDepthAt?.(f.x, f.y, f.z) ?? 0);
          footFx.splashAt(f.x + Math.sin(mogu.facing) * 0.6, surface, f.z + Math.cos(mogu.facing) * 0.6, 0.22);
        }
      } else {
        animator.hold('rideLeanL', 0);
        animator.hold('rideLeanR', 0);
      }
      level.fixedUpdate?.(dt, time);
      physics.step(dt);
      if (moguSettle) {
        moguSettle = false;
        if (mogu?.object.visible && !mogu.ridden) mogu.settleBeside(player.feet, player.facing);
      }
      player.postPhysics();
      if (moguOn) mogu!.postPhysics();
      // Os bonecos de treino: a mola, a volta de quem desmontou, e o giratório contra a Nagi
      if (yard) {
        const f = player.feet;
        const victim =
          game.playing && player.state !== 'ride'
            ? { x: f.x, y: f.y, z: f.z, radius: playerConfig.radius, height: 2 * (player.collider.halfHeight() + playerConfig.radius), dodging: player.dodging, defense: player.defense }
            : null;
        // O braço que passou por ela: o mesmo caminho dos golpes dos inimigos (vida, guarda, esquiva)
        for (const push of yard.fixedUpdate(dt, victim)) {
          receiveStrike({
            damage: trainingConfig.spinnerDamage,
            dirX: push.dirX,
            dirZ: push.dirZ,
            knock: trainingConfig.spinnerKnock,
            lift: trainingConfig.spinnerLift,
            attack: 'spinner',
            outcome: push.outcome,
            x: push.x,
            y: push.y,
            z: push.z,
          });
        }
        for (const e of yard.takeEvents()) {
          const d = Math.hypot(e.x - f.x, e.z - f.z);
          if (d > 24) continue;
          if (e.kind === 'hit') footFx.strawAt(e.x, e.y, e.z, e.dirX, e.dirZ, e.strength);
          else if (e.kind === 'break') footFx.strawAt(e.x, e.y, e.z, e.dirX, e.dirZ, 1, true);
          // O braço aparado ricocheteia: solta uns fiapos de volta para o poste (o tinido é do receiveStrike)
          else if (e.kind === 'deflect') footFx.strawAt(e.x, e.y, e.z, e.dirX, e.dirZ, 0.35);
          if (!game.playing) continue;
          if (e.kind === 'hit') sounds.training('straw', e.strength);
          else if (e.kind === 'break') sounds.training('break');
          else if (e.kind === 'mend') sounds.training('mend');
          else if (e.kind === 'warn' && d < 14) sounds.training('rattle');
          else if (e.kind === 'swing' && d < 14) sounds.training('whoosh');
          else if (e.kind === 'strike') sounds.training('thwack');
        }
      }
      // A kunai em voo: o que ela acerta, e o barulho de onde bate
      noises.push(...kunai.fixedUpdate(dt));
      // As ferramentas: o arco comum, cada uma (os ruídos de onde bateram), a fumaça; os gritos de
      // quem viu algo no passo anterior
      lob.fixedUpdate(dt);
      for (const t of Object.values(toolUsers)) noises.push(...t.fixedUpdate(dt));
      smoke.fixedUpdate(dt);
      const bursts = smoke.takeBursts();
      noises.push(...shouts.splice(0));
      let seenByKawauso = Infinity;
      let struck = false;
      // Os inimigos: percebem, pensam, apanham, atacam; os golpes deles pegam a Nagi
      const foes = mapOf()?.enemies;
      noises.push(...caltrops.fixedUpdate(dt, foes?.enemies ?? []));
      // Os estrepes: espalhando no chão, e quem pisou
      for (const e of caltrops.takeEvents()) {
        if (!game.playing) continue;
        const d = Math.hypot(e.x - player.feet.x, e.z - player.feet.z);
        if (d > 30) continue;
        sounds.caltrops(e.kind, Math.max(0.3, 1 - d / 30));
      }
      if (foes) {
        const f = player.feet;
        const seen =
          game.playing && !health.dead && player.state !== 'ride'
            ? stealth.describe(
                { feet: f, velocity: player.velocity, crouching: player.crouching, dodging: player.dodging, grounded: player.grounded, radius: playerConfig.radius, height: 2 * (player.collider.halfHeight() + playerConfig.radius) },
                level.waterDepthAt?.(f.x, f.y, f.z) ?? 0,
              )
            : null;
        // Os disfarces: a máscara no rosto, o salvo-conduto ainda válido neste mapa
        // A guarda dela (aparo, bloqueio, rolamento): o golpe deles decide o que aconteceu (combat/defense.ts)
        const nagiNow = seen && { ...seen, masked: mask.on && inventory.has('kawauso-mask'), pass: inventory.has('tegata') && tegata.valid, defense: player.defense };
        const mf = mogu?.feet;
        const step = foes.fixedUpdate(dt, {
          nagi: nagiNow,
          noises,
          mogu: mf && moguOn && !mogu!.ridden ? { x: mf.x, y: mf.y, z: mf.z, present: true } : null,
          doused,
          world: stealth,
        });
        for (const s of step.strikes) if (receiveStrike(s)) struck = true;
        // Quem vê a Nagi de máscara: o kawauso de pé mais perto que a enxerga
        for (const e of foes.enemies) {
          if (e.kind.id !== 'kawauso' || !e.combat.canAct || !e.sense.sees) continue;
          seenByKawauso = Math.min(seenByKawauso, Math.hypot(e.position.x - f.x, e.position.z - f.z));
        }
        if (moguOn) for (const at of step.bows) mogu!.answerBow(at);
        // O ataque furtivo: um golpe seco a mais, por cima do baque de quem cai
        for (const e of foes.takeSneaks()) if (game.playing && Math.hypot(e.position.x - f.x, e.position.z - f.z) < 20) sounds.training('thwack');
        // Os ataques: a água da concha do funayūrei voa pelos jatos; o aviso, o golpe e o acerto soam
        for (const enemy of foes.enemies) {
          for (const shot of enemy.attacks.takeShots()) jets.fire(shot.from, shot.to, () => {});
          for (const ev of enemy.attacks.takeEvents()) {
            const d = Math.hypot(ev.x - f.x, ev.z - f.z);
            if (d > 30) continue;
            if (ev.kind === 'splash' || (ev.kind === 'hit' && ev.attack === 'ladle')) footFx.splashAt(ev.x, ev.y, ev.z, 0.6, true);
            if (!game.playing || (ev.kind !== 'hit' && d > 20)) continue;
            sounds.enemyAttack(ev.enemy, ev.kind);
          }
        }
        const events = foes.takeEvents();
        const hits: { x: number; y: number; z: number }[] = step.strikes.map((s) => ({ x: s.x, y: s.y, z: s.z }));
        for (const e of events) {
          // Ela acertou alguém: o salvo-conduto perde o valor neste mapa
          if (e.kind === 'hit') {
            tegata.onStrike();
            hits.push({ x: e.x, y: e.y, z: e.z });
          }
          // O primeiro kawauso derrubado deixa a máscara
          if (e.kind === 'down' && e.enemy && mask.dropsFrom(e.enemy, inventory.has('kawauso-mask'))) void pickups?.drop('kawauso-mask', 1, new THREE.Vector3(e.x, e.y, e.z));
        }
        // As testemunhas: quem viu a luta, um caído ou a fumaça grita (ouvido no próximo passo) e foge
        if (village) {
          village.witness({
            nagi: f,
            strikes: hits,
            fallen: foes.enemies.filter((e) => !e.alive).map((e) => e.position),
            smoke: bursts,
            lineOfSight: (ax, ay, az, bx, by, bz) => stealth.lineOfSight(ax, ay, az, bx, by, bz),
          });
          shouts.push(...village.takeShouts());
        }
        for (const e of events) {
          const d = Math.hypot(e.x - f.x, e.z - f.z);
          if (d > 30) continue;
          if (e.kind === 'hit') footFx.dustAt(e.x, e.y, e.z, 0.4 + 0.4 * e.strength);
          else if (e.water) footFx.splashAt(e.x, e.y, e.z, e.kind === 'rise' ? 0.4 : 1, true);
          else if (e.kind === 'down') footFx.dustAt(e.x, e.y, e.z, 1);
          if (!game.playing) continue;
          if (e.kind === 'hit') sounds.enemy('hit', e.strength);
          else if (e.kind === 'down') sounds.enemy(e.water ? 'splash' : 'fall');
          else if (e.kind === 'sink' || e.kind === 'surface') sounds.enemy('splash', e.kind === 'sink' ? 1 : 0.5);
          else if (e.kind === 'rise' && d < 20) sounds.enemy('rise');
          else if (e.kind === 'splash') sounds.enemy('splash', 1);
          else if (e.kind === 'ashore' && d < 20) sounds.enemy('splash', 0.35);
        }
      }
      // A máscara: cai ao correr, rolar, atacar, apanhar ou ser encarada de perto
      const maskEvent = mask.fixedUpdate(dt, {
        running: Math.hypot(player.velocity.x, player.velocity.z) > stealthConfig.runSpeed,
        rolling: player.state === 'roll',
        attacking: player.state === 'attack',
        hurt: struck,
        seenBy: seenByKawauso,
      });
      if (maskEvent && game.playing) sounds.mask(maskEvent);
      if (maskEvent === 'fell' && game.playing) subtitle.show('A máscara caiu.');
      // Os mizugumo: o fôlego sobre a água funda; acabou, ela afunda (e a guarda abaixo a resgata)
      const strideBefore = stride.breath;
      const strideEvent = stride.fixedUpdate(dt);
      // O fôlego dos sapatos a ~1 s do fim: o aviso (fase 8, som)
      if (game.playing && stride.deep && strideWarnDue(strideBefore, stride.breath, mizugumoConfig.seconds)) sounds.strideWarn();
      if (strideEvent === 'deep') nagiEvents.push('stride');
      if (strideEvent === 'sink' && game.playing) {
        const f = player.feet;
        sounds.play({ name: 'splash', strength: 1, variant: 0 });
        footFx.splashAt(f.x, f.y + mizugumoConfig.sinkIn, f.z, 0.9, true);
      }
      const water = waterGuard.fixedUpdate();
      if (water === 'returned') shakeIn = 0.3;
      if (water === 'rescued') rescuedRide = true;
      // Sem o Mogu para buscá-la, voltar sozinha da água funda custa vida
      if (game.playing && water === 'returned') health.damage(healthConfig.drownCost, 'drown');
      followSeat();
      // Parada à toa: um gesto sozinha (sem atrapalhar uma cena com o Mogu)
      if (game.playing) {
        const f = player.feet;
        const fidget = idle.update(dt, {
          still:
            player.state === 'move' &&
            player.grounded &&
            !player.crouching &&
            Math.hypot(player.velocity.x, player.velocity.z) < 0.2 &&
            (level.waterDepthAt?.(f.x, f.y, f.z) ?? 0) < 0.1 &&
            !animator.standGesture &&
            !animator.fallen &&
            !animator.seated &&
            acting.length === 0,
          bondBusy: bond.busy,
          breath: animator.breath,
        });
        // O gesto dela vai para o vínculo: o Mogu imita (ou, sem fôlego ela, abana)
        if (fidget && animator.playGesture(fidget) > 0) {
          bond.restIdle();
          nagiEvents.push({ gesture: fidget });
        }
      }
      // O fôlego curto dela, cansada (fase 8, som): o "hah" e a puxada, mais juntos quanto mais cansada
      {
        const gap = game.playing && player.state !== 'ride' && Math.hypot(player.velocity.x, player.velocity.z) < 3 ? pantGap(animator.breath) : null;
        if (gap === null) {
          pantWait = 0.3;
          pantOut = true;
        } else if ((pantWait -= dt) <= 0) {
          sounds.nagiPant(pantOut);
          pantWait = gap * (pantOut ? 0.45 : 0.55);
          pantOut = !pantOut;
        }
      }
      // Saiu da água funda: tosse e sacode a água (se estiver parada; andando, segue em frente)
      if (shakeIn >= 0 && (shakeIn -= dt) < 0 && game.playing && animator.playGesture('shakeOff') > 0) nagiEvents.push({ gesture: 'shakeOff' });
      // O giro e o mergulho dela assustam o Mogu de mais longe
      if (player.sweepingStrikes !== lastSweeps) {
        lastSweeps = player.sweepingStrikes;
        nagiEvents.push('bigStrike');
      }
      // A beira da água funda (ela não nada) ou de uma queda, logo à frente dos pés
      {
        const f = player.feet;
        const depthAt = (x: number, y: number, z: number): number => level.waterDepthAt?.(x, y, z) ?? 0;
        const edge = game.playing
          ? edgeReaction({
              state: player.state,
              grounded: player.grounded,
              speed: Math.hypot(player.velocity.x, player.velocity.z),
              depth: depthAt(f.x, f.y, f.z),
              near: edgeSense.probe(f, player.facing, edgeConfig.near, depthAt),
              far: edgeSense.probe(f, player.facing, edgeConfig.far, depthAt),
              striding: stride.ready,
            })
          : { wary: false, teeter: false };
        animator.hold('wary', edge.wary ? 1 : 0);
        animator.hold('teeter', edge.teeter ? 1 : 0);
        edgeNow = edge;
      }
      if (tutorial && game.playing && settings.value.audio.hints) updateTips(dt);
      const world = mapOf();
      // Perto de uma lanterna de pedra acesa: ela vira o ponto de retorno (só pisando chão seco e
      // firme: montada, sobre a água ou numa jangada, o lugar seguro é velho)
      if (game.playing && world && player.grounded && waterGuard.onDryGround && checkpoints.update(world.def.id, world.lanterns, player.feet, waterGuard.safe, player.facing)) {
        healthStrokes.rest();
        saveNow();
      }
      // Um selo de tinta aumentou a vida: conta para as conquistas
      if (health.max > healthConfig.max) feats.report('inkSeal', 1);
      // Chegou aonde a história mandava: entra o rumo seguinte
      const reached = game.playing && world ? objectives.update(world.def.id, player.feet.x, player.feet.z, objectiveCtx) : null;
      if (reached) {
        reportStory();
        if (objectives.current) waypoint.announce();
        sounds.objective(); // fase 8: o som do objetivo cumprido
        saveNow();
      }
      // Salva sozinho de tempos em tempos, enquanto se joga
      if (game.playing && (saveClock += dt) >= AUTOSAVE_EVERY) {
        saveClock = 0;
        saveNow();
      }
      level.sync();
      // Caiu no vazio: volta ao último lugar seco, e isso custa vida
      if (player.feet.y < -30) {
        ride?.reset();
        player.teleport(waterGuard.safe);
        if (game.playing) health.damage(healthConfig.voidCost, 'fall');
      }
      // Atravessou um portão: viaja para o mapa do outro lado
      if (game.playing) {
        const gate = gates?.update(player.feet.x, player.feet.z);
        let open = true;
        if (gate) eachFeature((f) => (open &&= f.gateOpen?.(featureCtx, gate) ?? true));
        if (gate && open) void travel(gate.to);
      }
      eachFeature((f) => f.fixedUpdate?.(featureCtx, dt));
      // Sons da Nagi: o rastreador acompanha sempre, mas só se ouve durante o jogo
      const feet = player.feet;
      const wetness = level.waterDepthAt?.(feet.x, feet.y, feet.z) ?? 0;
      const heard = soundTracker.update(dt, player, wetness);
      // Os mesmos sons, como ruído para os inimigos (ouvem no passo seguinte)
      noises.length = 0;
      doused.length = 0;
      if (game.playing) {
        for (const event of heard) {
          const noise = noiseOf(event.name, event.strength, feet, { grass: mapOf()?.tallGrassAt(feet.x, feet.z, stealthConfig.tallGrassReach) ?? false });
          if (noise) noises.push(noise);
        }
      }
      // Os mesmos passos levantam poeira e água; derrapando ou rolando, um rastro
      const footing = { feet, facing: player.facing, vx: player.velocity.x, vz: player.velocity.z, water: Math.max(0, wetness) };
      if (game.playing) {
        for (const event of heard) {
          // Sobre a água com os mizugumo, o passo é o das boias (fase 8, som)
          if (event.name === 'stepWater' && stride.onWater) sounds.waterStride(event.strength, event.variant);
          else sounds.play(event);
          footFx.play(event, footing);
          // Pouso forte: a mira desce e volta
          if (event.name === 'land' && event.strength > 0.6) cam.land((event.strength - 0.6) / 0.4);
        }
        footFx.step(dt, footing, player.grounded ? Math.max(animator.stopping.skid, animator.stopping.pushOff, player.state === 'roll' ? 1 : 0) : 0);
      }
      // A Nagi e o Mogu um com o outro: só durante o jogo, com ele em cena
      if (game.playing && moguOn && !mogu!.ridden && !mogu!.swimming) {
        const hint = scout.update(dt, {
          nagi: { x: feet.x, y: feet.y, z: feet.z, facing: player.facing },
          items: pickups?.visible(Date.now()) ?? [],
          lanterns: mapOf()?.lanterns ?? [],
        });
        if (hint) bond.hint(hint.kind, { x: hint.at.x, y: hint.at.y + (hint.kind === 'item' ? pickupConfig.hover : 0), z: hint.at.z });
      }
      if (game.playing && moguOn) {
        const cues = bond.update(dt, {
          nagi: { feet, speed: Math.hypot(player.velocity.x, player.velocity.z), state: player.state, grounded: player.grounded, waterDepth: level.waterDepthAt?.(feet.x, feet.y, feet.z) ?? 0 },
          mogu: mogu!,
          threat: nearestThreat(),
          rescued: water === 'returned',
          carried: water === 'rescued',
          interact: bondInteract,
          events: nagiEvents,
          wary: edgeNow.wary,
          teeter: edgeNow.teeter,
        });
        for (const cue of cues) playCue(cue);
      }
      nagiEvents.length = 0;
    },
    (alpha, frameDt, realDt) => {
      // Na troca de mapa o mapa que saiu já foi descartado (os colisores dos inimigos dele não
      // existem mais na física): só se desenha a cena, sem atualizar o mundo, até o novo entrar
      if (game.mode !== 'paused' && !swapping) {
        time += frameDt;
        player.render(alpha);
        // O impacto: a pose para um instante; o clarão apaga
        animator.update(hitStop > 0 ? 0 : frameDt, player);
        hitStop = Math.max(0, hitStop - frameDt);
        flash = Math.max(0, flash - frameDt / FLASH_TIME);
        nagi.setFlash(flash * flash);
        lanternGlow = THREE.MathUtils.damp(lanternGlow, carried.lit ? 1 : 0, 6, frameDt);
        nagi.setMask(mask.on);
        stageNagi?.setMask(mask.on);
        nagi.setLantern(inventory.has('paper-lantern'), lanternGlow * (0.85 + 0.15 * lanternFlicker.noise1(time * 3.1)));
        nagi.scarf.update(frameDt, time);
        if (mogu?.object.visible) {
          mogu.render(alpha, frameDt, time, player.object.position);
          // Algo acabou de acontecer entre os dois: por um tempo ela não tira os olhos dele
          attention = Math.max(0, attention - frameDt);
        }
        subtitle.update(realDt);
        // A conversa: as letras, a voz e o controle dela; a câmera enquadra os dois
        const talkingTo = game.mode === 'dialogue' && talkPartner ? talkPartner() : null;
        if (game.mode === 'dialogue') talk.update(realDt);
        cam.talkFocus = talkingTo ? talkFocus.copy(talkingTo) : null;
        // A câmera em movimento: abre o campo de visão correndo, inclina nas curvas (fora da partida, nada)
        yard?.render(frameDt);
        kunai.render(frameDt);
        lob.render(frameDt);
        for (const t of Object.values(toolUsers)) t.render(frameDt);
        // À noite, a fumaça escurece junto com a luz do mapa
        smokeFx.light = Math.max(0.35, mapOf()?.ambientLight() ?? 1);
        smokeFx.update(frameDt, smoke);
        enemyMarks.update(realDt, mapOf()?.enemies.enemies ?? [], camera, lock.target);
        // O "?" e o "!" dos inimigos, no timbre de cada um, e a camada de luta da música (fase 8, som)
        for (const n of noticeWatch.update(frameDt, game.playing ? (mapOf()?.enemies.enemies ?? []) : [], player.feet)) sounds.enemyNotice(n.enemy.kind.id, n.level, n.enemy.position);
        music.setCombat(game.playing && noticeWatch.combat);
        lockMarker.update(lock.target, time);
        cam.lockFocus = lock.target ? lockFocus.set(lock.target.position.x, lock.target.position.y, lock.target.position.z) : null;
        cam.follow(game.playing ? Math.hypot(player.velocity.x, player.velocity.z) : 0, player.visualFacing, frameDt);
        cam.update(player.object.position, frameDt, -0.55 * player.crouchBlend);
        if (game.playing && !title?.showing) {
          const fov = settings.value.camera.fov + cam.fovKick;
          if (Math.abs(camera.fov - fov) > 0.01) {
            camera.fov = fov;
            camera.updateProjectionMatrix();
          }
        }
        if (title) {
          title.fire.update(time);
          // Por cima da câmera do jogo: o plano do título, ou o caminho dele até ela
          // Com o menu numa tela de dentro, ou na abertura, a câmera não sai a passear
          title.update(frameDt, time, (menu.visible && !menu.atRoot) || game.mode === 'story');
          menu.setTouring(title.touring);
        }
        // Os aldeões seguem a vida durante a conversa (só as falas deles esperam)
        if ((game.playing || game.mode === 'dialogue') && village) {
          const f = player.feet;
          const world = mapOf();
          const floor = world ? world.terrain.heightAt(f.x, f.z) : f.y;
          const surface = floor + Math.max(0, world?.waterDepthAt(f.x, floor, f.z) ?? 0);
          const cues = village.update(frameDt, {
            nagi: {
              feet: f,
              speed: Math.hypot(player.velocity.x, player.velocity.z),
              state: player.state,
              aloft: player.grounded && player.state === 'move' ? f.y - surface : 0,
              wary: edgeNow.wary,
              events: villageEvents,
            },
            crows: world?.birds.perched('crow'),
            deer: world?.animals.calm('deer'),
            mogu: mogu ? { feet: mogu.feet, dish: mogu.dish, swimming: mogu.swimming, visible: mogu.object.visible, act: mogu.act } : null,
            lanterns: mapOf()?.lanterns ?? [],
          });
          for (const cue of cues) playVillage(cue);
        }
        villageEvents.length = 0;
        // A maré: o mar sobe e desce; na virada, o sino do templo toca (se o mapa tem mar)
        // Na conversa a maré espera, como o resto do relógio do jogo
        if (game.mode !== 'dialogue' && tide.update(frameDt) && mapOf()?.tidal) bellWait = Math.min(bellWait, 1.5);
        mapOf()?.setTide(tide.level);
        // As águas controladas (dungeons) correm para o pedido
        waterLevels.update(frameDt);
        for (const id of waterLevels.ids) mapOf()?.setWaterLevel(id, waterLevels.levelOf(id));
        // A tampa dos baús da maré segue o registro do save (aberto fica aberto, também ao carregar)
        for (const c of mapOf()?.tideChests ?? []) mapOf()!.holdTideChest(c, pickupLedger.isTaken(c.key, Date.now()));
        level.update(frameDt, time, camera, player.feet);
        eachFeature((f) => f.update?.(featureCtx, frameDt, time));
        // No acampamento da tela de início e na abertura, os itens do chão ficam escondidos
        pickupView.update(frameDt, time, game.mode === 'title' || game.mode === 'story' ? [] : (pickups?.visible(Date.now()) ?? []), nagi.bones.hand_R.getWorldPosition(handAt));
        jets.update(frameDt);
        footFx.update(frameDt, camera, renderer.domElement.height);
        clashFx.update(frameDt, camera, renderer.domElement.height);
        listen(realDt);
        tipBox.update(realDt);
        const choice = game.playing && acting.length === 0 ? interactionNow() : null;
        prompt.update(choice?.at ?? null, keyFor('interact'), choice ? (choice.label ?? INTERACTION_LABELS[choice.kind]) : '', camera);
        // Para onde a cabeça dela vai: o alvo do botão, um inimigo, um item no chão, o Mogu
        const look = chooseLook(player.object.position, {
          interact: choice?.look ?? talkingTo,
          threat: game.playing ? lookThreat() : null,
          item: game.playing ? nearestPickup() : null,
          mogu: mogu?.object.visible ? moguEyes.set(mogu.object.position.x, mogu.object.position.y + MOGU_SKELETON.measures.eyes, mogu.object.position.z) : null,
          moguAttention: attention > 0,
        });
        // Com a mira travada, os olhos ficam no alvo
        const locked = lock.target;
        if (locked) animator.lookAt(lookAt.set(locked.position.x, locked.position.y + locked.height * 0.8, locked.position.z), true);
        else animator.lookAt(look ? lookAt.set(look.at.x, look.at.y, look.at.z) : null, look?.attentive ?? false);
        dishMeter.update(realDt, game.playing && mogu?.object.visible ? mogu.dish : null);
        strideRing.update(game.playing && stride.showing ? stride.breath : null);
        healthStrokes.update(realDt, game.playing ? health.current : null, health.max);
        postureBar.update(game.playing ? player.guard.postureLevel : null, player.guard.broken);
        hotbar.update(realDt, game.playing, input.usingGamepad ? [] : HOTBAR_KEYS.map((a) => labelFor(settings.value.bindings[a])));
        const world = mapOf();
        const goal = objectives.current;
        const goalAt = world ? objectiveTarget(world.def, goal, (id) => MAPS[id]) : null;
        waypoint.update(
          realDt,
          {
            goal: goal && goalAt ? { ...goalAt, text: goal.text } : null,
            pin: world ? pinTarget(world.def, pin, (id) => MAPS[id]?.name) : null,
          },
          player.feet.x,
          player.feet.z,
          cam.yaw,
        );
        compass.update(cam.yaw);
        const commandNow = game.playing ? commandTarget() : null;
        commandPrompt.update(marker.update(commandNow, player.feet, time), keyFor('command'), commandNow ? COMMAND_LABELS[commandNow.kind] : '', camera);
        sounds.update(realDt);
        music.update();
        storyMusic.update();
      }
      physics.updateDebug();
      // Antes do render: mudar a resolução apaga o canvas, e depois dele o quadro iria preto para a tela
      watchFrame(realDt);
      renderer.render(scene, camera);
      if (strain.ms > 0) {
        const until = performance.now() + strain.ms * (renderer.getPixelRatio() / deviceResolution()) ** 2;
        while (performance.now() < until);
      }
      debug.update();
      // Pausado (inventário aberto), a espera da máscara continua correndo, para o botão "Pôr (N s)"
      if (game.mode === 'paused') mask.tickWait(realDt);
      // Tempo jogado: quadro a quadro, sem contar um quadro enorme (aba voltando do segundo plano)
      if ((game.playing || game.mode === 'dialogue') && !swapping) playSeconds += Math.min(realDt, 0.25);
      menu.update(realDt);
      featToast.update(realDt);
      if (debug.enabled) hud.setStatus(
        `${STATE_LABEL[player.state] ?? (player.grounded ? 'no chão' : 'no ar')}${player.crouching ? ' · agachada' : ''} · ${Math.hypot(player.velocity.x, player.velocity.z).toFixed(1)} m/s`,
      );
    },
    // Input e câmera antes da física: o que o jogador fez vale já neste frame
    (frameDt) => {
      input.poll(frameDt);
      if (game.playing) {
        if (input.consume('map')) {
          openMap = true;
          tipDone('map');
        }
        if (input.consume('inventory')) openInventory = true;
        if (openMap || openInventory || input.consume('pause')) pause();
        const look = input.consumeLook();
        // Com a mira travada, o giro de lado é da câmera de travamento: um tranco troca de alvo
        if (lock.locked) {
          lock.steer(look.x * cameraConfig.sensitivity, player.feet, player.combatTargets);
          cam.addLook(0, look.y);
        } else cam.addLook(look.x, look.y);
      } else if (game.mode === 'title' && !title) {
        // Fora do mundo aberto não há acampamento: a câmera dá uma volta lenta em torno da Nagi
        cam.addLook(frameDt * 0.06, 0);
      }
    },
    // Pausado (ou trocando de mapa), a câmera lenta espera junto com o mundo
    { warp: timeWarp, frozen: () => game.mode === 'paused' || swapping },
  );
  loop.start();

  // Expostos para o console durante o desenvolvimento
  if (import.meta.env.DEV) Object.assign(window, { game: { scene, physics, input, player, health, yard: () => yard, enemies: () => mapOf()?.enemies ?? null, targets, kunai, stealth, douse, lob, smoke, caltrops, toolUsers, mask, tegata, lock, inventory, carried, hotbar, checkpoints, pickups: () => pickups, pickupLedger, cam, assets, audio, ambience, nagi, animator, mogu, ride, jets, command, commandTarget, village: () => village, bond, moguVoice, subtitle, playCue, state: game, settings, governor, strain, renderer, menu, sounds, music, title, loadMap, travel, toTitle, questLog, feats, nagiStage, waters: () => waterLevels, objectives, talk: devTalk, talkFlags, interactionNow, world: () => mapOf(), featureCtx, features: GAME_FEATURES, playTime, saveNow } });

  // Tudo pronto e a cena já rodando: a abertura esmaece e o menu entra
  if (boot) {
    boot.finish();
    boot = null;
    enterMode();
  }
}

let boot: BootScreen | null = null;

main().catch((err) => {
  console.error(err);
  boot?.remove();
  document.body.insertAdjacentHTML('beforeend', `<pre style="color:#f88;padding:16px">${String(err)}</pre>`);
});
