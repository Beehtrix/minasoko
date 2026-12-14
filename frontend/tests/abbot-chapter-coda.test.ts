import { describe, expect, it } from 'vitest';
import { abbotConfig as cfg } from '../src/data/config';
import { Abbot } from '../src/enemies/abbot';
import { ABBOT_CHAPTER_KEY, ABBOT_KEY, ABBOT_SEAL_KEY, BossDirector, HALL, findArena, type BossFoe } from '../src/enemies/boss-director';
import type { MapDefinition, WaterBody } from '../src/world/maps/map-definition';
import { PickupLedger } from '../src/world/pickups';
import type { Site } from '../src/world/village-layout';
import { WaterLevels } from '../src/world/water-levels';

/**
 * O pergaminho do fim do templo (a coda do diretor): não se perde se a coda for cortada (voltar ao
 * título, fechar a aba, sair do mapa, a Nagi reviver no meio da derrota), vem de novo enquanto o
 * registro não tiver a marca de mostrado (`ABBOT_CHAPTER_KEY`), e espera o selo de tinta ser pego
 * (com um teto) para o pergaminho contar o selo deixado.
 */
const FLOOR = 1;
const DT = 1 / 60;

const site = {
  name: HALL.site,
  x: 0,
  z: 0,
  yaw: 0,
  halfX: 12,
  halfZ: 9.5,
  blend: 1,
  height: FLOOR,
  pieces: [{ model: 'temple-hall', piece: 'temple-hall' }],
} as unknown as Site;

const salao: WaterBody = {
  name: 'salão',
  level: FLOOR + cfg.water.ankle,
  source: { x: 0, z: 0 },
  look: {} as WaterBody['look'],
  control: { id: HALL.water, min: FLOOR + cfg.water.ankle, max: FLOOR + cfg.water.deep },
};

const def = { id: 'templo', sites: [site], waters: [salao], siteHeight: () => FLOOR } as unknown as MapDefinition;

/** O salão montado (com o registro dado: o mesmo registro é o "save" entre montagens). */
function setup(ledger = new PickupLedger()) {
  const waters = new WaterLevels('templo', def.waters);
  const abbot = new Abbot(null, null);
  const director = new BossDirector(findArena(def)!, abbot, { waters, ledger, groundAt: () => FLOOR, shades: null, random: () => 0.5 });
  return { ledger, waters, abbot, director };
}

type Hall = ReturnType<typeof setup>;

const nagi: BossFoe = { x: 0, y: FLOOR, z: 7, radius: 0.3, height: 1.6, dodging: true, inside: true };

/** Roda `seconds` de jogo; `foe` null é fora do jogo (pausa, título) ou ela caída. */
function run(h: Hall, seconds: number, foe: BossFoe | null = nagi): void {
  for (let t = 0; t < seconds; t += DT) {
    h.director.fixedUpdate(DT, foe);
    h.waters.update(DT);
  }
}

/** A luta valendo e o golpe final (o "vencer agora" do debug): a derrota começa. */
function defeat(h: Hall): void {
  run(h, cfg.intro + 0.1);
  expect(h.director.stage).toBe('fight');
  h.director.jumpTo(3);
  h.abbot.hp = 0;
  run(h, DT);
  expect(h.director.stage).toBe('defeat');
}

/** Até ele sumir ('gone'). */
function toGone(h: Hall): void {
  for (let t = 0; t < cfg.defeat.fade + 2 && h.director.stage !== 'done'; t += DT) h.director.fixedUpdate(DT, nagi);
  expect(h.director.stage).toBe('done');
  expect(h.director.takeNews()).toContain('gone');
}

const codas = (h: Hall): number => h.director.takeNews().filter((n) => n === 'coda').length;

describe('o pergaminho do fim do templo', () => {
  it('a coda espera ela pegar o selo de tinta (o pergaminho conta o selo) e só conta jogando', () => {
    const h = setup();
    defeat(h);
    toGone(h);
    // O selo no chão, ela longe: a coda não vem no tempo de antes
    run(h, cfg.defeat.coda + 1);
    expect(codas(h)).toBe(0);
    // Pegou: a coda conta dali; pausado (sem ela no jogo) não conta
    h.ledger.claim(ABBOT_SEAL_KEY);
    run(h, cfg.defeat.coda + 1, null);
    expect(codas(h)).toBe(0);
    run(h, cfg.defeat.coda + 0.1);
    expect(codas(h)).toBe(1);
  });

  it('sem pegar o selo, a coda vem depois do teto', () => {
    const h = setup();
    defeat(h);
    toGone(h);
    run(h, cfg.defeat.sealWait - 0.5);
    expect(codas(h)).toBe(0);
    run(h, 0.5 + cfg.defeat.coda + 0.1);
    expect(codas(h)).toBe(1);
  });

  it('o mapa desmontado no meio da derrota: ao montar de novo (o save), a coda vem', () => {
    const save = new PickupLedger();
    const first = setup(save);
    defeat(first);
    run(first, 1);
    // Saiu do mapa (unload): o diretor acerta o salão e a coda daquela montagem some
    first.director.reset();
    expect(first.director.stage).toBe('done');
    expect(save.isTaken(ABBOT_KEY, Date.now())).toBe(true);
    // Volta ao templo (ou continuar depois de fechar a aba): vencido sem a marca, o fim vem de novo
    const again = setup(save);
    expect(again.director.stage).toBe('done');
    save.claim(ABBOT_SEAL_KEY);
    run(again, cfg.defeat.coda + 0.1);
    expect(codas(again)).toBe(1);
  });

  it('o registro chega depois do load (continuar): sem a marca, a coda vem; com a marca, não', () => {
    const h = setup();
    h.ledger.claim(ABBOT_KEY);
    h.ledger.claim(ABBOT_SEAL_KEY);
    run(h, cfg.defeat.coda + 0.1);
    expect(codas(h)).toBe(1);

    const seen = setup();
    seen.ledger.claim(ABBOT_KEY);
    seen.ledger.claim(ABBOT_SEAL_KEY);
    seen.ledger.claim(ABBOT_CHAPTER_KEY);
    run(seen, cfg.defeat.coda + cfg.defeat.sealWait + 1);
    expect(seen.director.stage).toBe('done');
    expect(codas(seen)).toBe(0);
  });

  it('a Nagi caída quando o golpe que já ia o vence: ao reviver, a derrota segue até a coda', () => {
    const h = setup();
    run(h, cfg.intro + 0.1);
    h.director.jumpTo(3);
    h.director.watchNagi(true);
    // A kunai no ar acerta: a vida acaba com ela morta
    h.abbot.hp = 0;
    run(h, DT, null);
    expect(h.director.stage).toBe('defeat');
    // Ela volta (à lanterna): a derrota não é cortada
    h.director.watchNagi(false);
    expect(h.director.stage).toBe('defeat');
    toGone(h);
    h.ledger.claim(ABBOT_SEAL_KEY);
    run(h, cfg.defeat.coda + 0.1);
    expect(codas(h)).toBe(1);
  });
});
