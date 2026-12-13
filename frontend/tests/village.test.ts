import * as THREE from 'three';
import { beforeAll, beforeEach, describe, expect, it } from 'vitest';
import { Physics } from '../src/core/physics';
import { GIFT_LINES, GIVE_LINES, GREET_LINES, VILLAGER_GIFTS, VillageDirector, villageConfig, type VillageCue, type VillageEvent, type VillageSense } from '../src/villagers/village-director';
import { VILLAGER_GESTURE_TIME } from '../src/villagers/villager-gestures';
import { Villagers, type Villager, type VillagerAct } from '../src/villagers';
import { siteLanterns, type Lantern } from '../src/world/lanterns';
import { MINASOKO } from '../src/world/maps/minasoko';
import { siteHeight } from '../src/world/terrain-shape';
import { buildWorldGround, groundObstacles, waterDepth } from '../src/world/world-level';

/**
 * A vila viva (villagers/village-director.ts): os aldeões de Minasoko reagindo à Nagi, ao Mogu, às
 * lanternas e uns aos outros. Sem física de personagem: a Nagi e o Mogu são pontos que o teste move.
 */
let villagers: Villagers;
let director: VillageDirector;
let lanterns: Lantern[];
const STEP = 1 / 30;
const far = new THREE.Vector3(500, 0, 500);
const sense: VillageSense = { nagi: { feet: far.clone(), speed: 0, state: 'move' }, mogu: null, lanterns: [] };
let cues: VillageCue[] = [];

function run(seconds: number, each?: () => void): void {
  for (let t = 0; t < seconds; t += STEP) {
    each?.();
    cues.push(...director.update(STEP, sense));
    villagers.update(STEP, t, sense.nagi.feet);
  }
}

const of = (act: VillagerAct): Villager => villagers.villagers.find((v) => v.job === act)!;
/** Um ponto a `d` m do aldeão, na frente dele. */
const before = (v: Villager, d: number): THREE.Vector3 => new THREE.Vector3(v.position.x + Math.sin(v.facing) * d, v.position.y, v.position.z + Math.cos(v.facing) * d);

beforeAll(async () => {
  const physics = await Physics.create();
  const ground = buildWorldGround(physics, MINASOKO);
  villagers = new Villagers(
    {},
    {
      terrain: ground.terrain,
      waterDepth: (x, y, z) => waterDepth(MINASOKO.waters, ground.waterMasks, ground.terrain, x, y, z),
      sites: MINASOKO.sites,
      ...groundObstacles(ground),
      posts: MINASOKO.villagers ?? [],
    },
  );
  lanterns = siteLanterns(MINASOKO.sites, siteHeight);
});

beforeEach(() => {
  director = new VillageDirector(villagers);
  sense.nagi = { feet: far.clone(), speed: 0, state: 'move' };
  sense.mogu = null;
  sense.lanterns = lanterns;
  cues = [];
  run(VILLAGER_GESTURE_TIME.chat + 1); // termina o que estivesse em andamento
  cues = [];
});

describe('cumprimento', () => {
  it('perto de um aldeão, interagir: a Nagi se curva e fala do trabalho dele; ele responde com um gesto', () => {
    const v = of('mend-net');
    const at = before(v, 1.5);
    sense.nagi.feet.copy(at);
    expect(director.greetable(at, null)).toBe(v);
    const now = director.greet(v);
    expect(now.some((c) => c.kind === 'nagiBow')).toBe(true);
    const line = now.find((c) => c.kind === 'line');
    expect(GREET_LINES['mend-net']).toContain(line?.kind === 'line' && line.text);
    run(villageConfig.replyDelay + 0.2);
    expect(['bowDeep', 'wave', 'nod']).toContain(v.doing);
  });

  it('com o Mogu mais perto dela que o aldeão, o cumprimento fica para o Mogu', () => {
    const v = of('sit');
    const at = before(v, 2);
    const mogu = at.clone().add(new THREE.Vector3(0.5, 0, 0));
    expect(director.greetable(at, mogu)).toBeNull();
    expect(director.greetable(at, null)).toBe(v);
  });
});

describe('o que a Nagi faz', () => {
  it('correndo por perto, ele se assusta e recua um passo; golpe por perto, ele se encolhe', () => {
    const v = of('hoe');
    sense.nagi = { feet: before(v, 2), speed: 7, state: 'move' };
    run(0.1);
    expect(v.doing).toBe('startle');
    run(0.25);
    // O recuo é só do desenho: o posto não muda
    expect(v.object.position.distanceTo(v.position)).toBeGreaterThan(0.2);
    // Ela vai embora e volta mais tarde, golpeando o ar
    sense.nagi = { feet: far.clone(), speed: 0, state: 'move' };
    run(VILLAGER_GESTURE_TIME.startle + villageConfig.scareWait);
    sense.nagi = { feet: before(v, 2), speed: 0, state: 'attack' };
    run(0.1);
    expect(v.doing).toBe('cower');
  });
});

describe('o que a Nagi faz de novo', () => {
  /** Um acontecimento dela num quadro só. */
  const happen = (e: VillageEvent): void => {
    sense.nagi.events = [e];
    run(STEP);
    sense.nagi.events = [];
  };

  it('treinando perto: quem vê fica olhando, e alguns aplaudem o golpe final', () => {
    const v = of('hoe');
    sense.nagi = { feet: before(v, 6), speed: 0, state: 'attack', events: [] };
    let claps = 0;
    for (let i = 0; i < 6; i++) {
      happen({ kind: 'strike', finisher: true, around: false });
      run(1.5, () => v.doing === 'clap' && claps++);
      run(villageConfig.clapWait);
    }
    expect(claps).toBeGreaterThan(0);
  });

  it('o giro dela assusta de mais longe que um golpe comum', () => {
    const v = of('mend-net');
    sense.nagi = { feet: before(v, villageConfig.bigScare - 0.5), speed: 0, state: 'move', events: [] };
    happen({ kind: 'strike', finisher: true, around: true });
    run(0.1);
    expect(v.doing).toBe('startle');
  });

  it('ela leva um golpe perto: mão na boca; caindo, todos em volta, na hora', () => {
    const v = of('sweep');
    sense.nagi = { feet: before(v, 5), speed: 0, state: 'move', events: [] };
    happen({ kind: 'hurt' });
    run(0.6);
    expect(v.doing).toBe('gasp');
    run(VILLAGER_GESTURE_TIME.gasp + 1);
    director.nagiDown(sense.nagi.feet);
    run(0.05);
    expect(v.doing).toBe('gasp');
  });

  it('num telhado: olham para cima e abanam "desce daí"; na beira da água funda, "não, não"', () => {
    const v = of('tend-rack');
    sense.nagi = { feet: before(v, 6), speed: 0, state: 'move', aloft: 3, events: [] };
    run(0.2);
    expect(v.doing).toBe('callDown');
    run(VILLAGER_GESTURE_TIME.callDown + 1);
    sense.nagi = { feet: before(v, 6), speed: 0, state: 'move', aloft: 0, wary: true, events: [] };
    run(0.2);
    expect(v.doing).toBe('warn');
  });

  it('comendo o onigiri que ele deu: ele acena contente', () => {
    const v = of('sit');
    sense.nagi = { feet: before(v, 1.5), speed: 0, state: 'move', events: [] };
    cues = [];
    director.greet(v, true);
    run(3);
    expect(cues.some((c) => c.kind === 'gift' && c.item === 'onigiri')).toBe(true);
    sense.nagi.feet = before(v, 4);
    run(VILLAGER_GESTURE_TIME.bowDeep);
    happen({ kind: 'eat', item: 'onigiri' });
    run(1);
    expect(v.doing).toBe('wave');
  });
});

describe('o Mogu', () => {
  it('quem respeita o kappa se curva para ele, e o Mogu se curva de volta', () => {
    const v = villagers.villagers.find((x) => x.temperament === 'reverent' && x.job !== 'draw-water' && !['stroll', 'carry'].includes(x.job))!;
    expect(v).toBeDefined();
    sense.mogu = { feet: before(v, 2.5), dish: 1, swimming: false, visible: true };
    run(0.1);
    expect(v.doing).toBe('bowDeep');
    run(1);
    expect(cues.some((c) => c.kind === 'moguBow')).toBe(true);
  });

  it('quem desconfia recua e fica de olho', () => {
    const v = villagers.villagers.find((x) => x.temperament === 'wary' && x.job !== 'draw-water' && !['stroll', 'carry'].includes(x.job))!;
    expect(v).toBeDefined();
    sense.mogu = { feet: before(v, 2.5), dish: 1, swimming: false, visible: true };
    run(0.1);
    expect(v.doing).toBe('startle');
  });

  it('quem desconfia vai se acostumando: recua menos a cada encontro, depois acena, depois se curva', () => {
    const v = villagers.villagers.find((x) => x.temperament === 'wary' && x.job !== 'draw-water' && !['stroll', 'carry'].includes(x.job))!;
    const saved = { wait: villageConfig.moguWait, gap: villageConfig.moguGap };
    Object.assign(villageConfig, { moguWait: 1, moguGap: 0 });
    const replies: string[] = [];
    const backs: number[] = [];
    for (let i = 0; i < villageConfig.trustBow; i++) {
      sense.mogu = { feet: before(v, 2.5), dish: 1, swimming: false, visible: true };
      let back = 0;
      run(0.1);
      replies.push(v.doing ?? '');
      run(0.6, () => (back = Math.max(back, v.object.position.distanceTo(v.position))));
      backs.push(back);
      sense.mogu = null;
      run(VILLAGER_GESTURE_TIME.bowDeep + 1.5);
    }
    Object.assign(villageConfig, { moguWait: saved.wait, moguGap: saved.gap });
    expect(replies.slice(0, villageConfig.trustNod - 1)).toEqual(Array(villageConfig.trustNod - 1).fill('startle'));
    expect(backs[1]).toBeLessThan(backs[0]);
    expect(replies[villageConfig.trustNod - 1]).toBe('nod');
    expect(replies[villageConfig.trustBow - 1]).toBe('bowDeep');
  });

  it('o Mogu fazendo graça (boiando de costas, esguichando, sentado): quem vê ri de mão na boca', () => {
    const v = of('mend-net');
    sense.mogu = { feet: before(v, 6), dish: 1, swimming: true, visible: true, act: 'floatBack' };
    run(1.2);
    expect(v.doing).toBe('chuckle');
  });

  it('a aldeã do poço acena quando ele passa de prato cheio', () => {
    const v = of('draw-water');
    sense.mogu = { feet: before(v, 4), dish: 1, swimming: false, visible: true };
    run(0.1);
    expect(v.doing).toBe('wave');
  });

  it('com o prato baixo perto do poço, a aldeã verte o balde para ele', () => {
    const v = of('draw-water');
    sense.mogu = { feet: before(v, 2), dish: 0.3, swimming: false, visible: true };
    run(0.1);
    expect(v.doing).toBe('pour');
    run(2);
    expect(cues.some((c) => c.kind === 'moguWater')).toBe(true);
  });
});

describe('lanternas', () => {
  it('quem viu a lanterna apagar aponta para ela, e depois alguém vai lá e acende de novo', () => {
    // A lanterna com mais gente por perto
    const near = (l: Lantern): number => villagers.villagers.filter((v) => Math.hypot(v.position.x - l.x, v.position.z - l.z) < villageConfig.witness).length;
    const l = [...lanterns].sort((a, b) => near(b) - near(a))[0];
    expect(near(l)).toBeGreaterThan(0);
    l.lit = false;
    director.lanternDoused(l);
    let pointed = false;
    let errand = false;
    run(villageConfig.relight[1] + 40, () => {
      if (villagers.villagers.some((v) => v.doing === 'point')) pointed = true;
      if (villagers.villagers.some((v) => v.state === 'errand')) errand = true;
    });
    expect(pointed, 'apontou').toBe(true);
    expect(errand, 'saiu para acender').toBe(true);
    expect(l.lit).toBe(true);
    expect(cues.some((c) => c.kind === 'kindled')).toBe(true);
    // E todo mundo volta para o seu posto
    run(20);
    expect(villagers.villagers.some((v) => v.state === 'errand')).toBe(false);
  });
});

describe('vida própria', () => {
  it('em alguns minutos, os aldeões se cumprimentam, conversam e enxugam a testa', () => {
    const seen = new Set<string>();
    run(240, () => {
      for (const v of villagers.villagers) if (v.doing) seen.add(v.doing);
    });
    expect(seen.has('nod')).toBe(true);
    expect(seen.has('wipe')).toBe(true);
  });
});

describe('vida própria no trabalho', () => {
  it('as pausas variam: alongar as costas, olhar o céu, beber, bocejar; quem carrega ajeita o fardo', () => {
    const seen = new Set<string>();
    run(240, () => {
      for (const v of villagers.villagers) if (v.doing) seen.add(v.doing);
    });
    const breaks = ['stretchBack', 'lookSky', 'drink', 'yawn'].filter((g) => seen.has(g));
    expect(breaks.length).toBeGreaterThanOrEqual(3);
    expect(seen.has('hitch')).toBe(true);
  });

  it('o sino toca: quem está livre se curva para ele', () => {
    const shrine = new THREE.Vector3(0, 0, 0);
    director.bell(shrine);
    let bowed = 0;
    const done = new Set<Villager>();
    run(2.5, () => {
      for (const v of villagers.villagers) if (v.doing === 'bowDeep' && !done.has(v)) done.add(v);
    });
    bowed = done.size;
    expect(bowed).toBeGreaterThan(villagers.villagers.length / 2);
  });

  it('corvos pousados perto do varal: quem cuida dele espanta, e eles levantam voo', () => {
    const v = of('tend-rack');
    const crow = before(v, 3);
    sense.crows = [crow];
    run(0.1);
    expect(v.doing).toBe('shoo');
    run(1);
    sense.crows = [];
    expect(cues.some((c) => c.kind === 'shoo' && c.at.distanceTo(crow) < 1e-6)).toBe(true);
  });

  it('um cervo perto: quem vê olha, e um aponta', () => {
    const v = of('hoe');
    sense.deer = [before(v, 8)];
    let pointed = false;
    run(1, () => villagers.villagers.some((x) => x.doing === 'point') && (pointed = true));
    sense.deer = [];
    expect(pointed).toBe(true);
  });
});

describe('presentes dos aldeões', () => {
  const greetFor = (act: VillagerAct, hurt = false, has: (item: string) => boolean = () => false): VillageCue[] => {
    const v = of(act);
    sense.nagi.feet.copy(before(v, 1.5));
    const now = director.greet(v, hurt, has);
    run(villageConfig.replyDelay + villageConfig.giftAt + 0.2);
    return [...now, ...cues.splice(0)];
  };
  const gifts = (list: VillageCue[]) => list.filter((c) => c.kind === 'gift').map((c) => c.kind === 'gift' && `${c.item}:${c.count}`);

  it('o lavrador dá pepino; quem seca o arroz e o velho sentado, onigiri; o pescador, peixe; os outros, nada', () => {
    expect(gifts(greetFor('hoe'))).toEqual(['cucumber:2']);
    expect(gifts(greetFor('tend-rack'))).toEqual(['onigiri:1']);
    expect(gifts(greetFor('sit'))).toEqual(['onigiri:1']);
    expect(gifts(greetFor('mend-net'))).toEqual(['grilled-fish:1']);
    expect(gifts(greetFor('stroll'))).toEqual([]);
  });

  it('quem varre dá pedrinhas e o carregador, fumaça: só a quem não tem nenhuma', () => {
    expect(gifts(greetFor('sweep', false, (id) => id === 'pebble'))).toEqual([]);
    expect(gifts(greetFor('carry', false, (id) => id === 'smoke-bomb'))).toEqual([]);
    run(villageConfig.greetWait + 1);
    expect(gifts(greetFor('sweep'))).toEqual(['pebble:3']);
    expect(gifts(greetFor('carry'))).toEqual(['smoke-bomb:1']);
  });

  it('a aldeã do poço dá a cabaça só a quem não tem uma (cheia ou vazia)', () => {
    expect(gifts(greetFor('draw-water', false, (id) => id === 'gourd-empty'))).toEqual([]);
    run(villageConfig.greetWait + 1);
    expect(gifts(greetFor('draw-water', false, (id) => id === 'gourd'))).toEqual([]);
    run(villageConfig.greetWait + 1);
    expect(gifts(greetFor('draw-water'))).toEqual(['gourd:1']);
  });

  it('ferida, o peixe assado também vem mais cedo', () => {
    expect(gifts(greetFor('mend-net'))).toHaveLength(1);
    run(villageConfig.giftWaitHurt + 1);
    expect(gifts(greetFor('mend-net'))).toEqual([]);
    run(villageConfig.greetWait + 1);
    expect(gifts(greetFor('mend-net', true))).toHaveLength(1);
  });

  it('quem dá se curva oferecendo', () => {
    const v = of('hoe');
    sense.nagi.feet.copy(before(v, 1.5));
    director.greet(v);
    run(villageConfig.replyDelay + 0.2);
    expect(v.doing).toBe('bowDeep');
  });

  it('não dá de novo logo em seguida; ferida, o onigiri vem mais cedo', () => {
    expect(gifts(greetFor('hoe'))).toHaveLength(1);
    run(villageConfig.greetWait + 1);
    expect(gifts(greetFor('hoe'))).toEqual([]);
    expect(gifts(greetFor('sit'))).toHaveLength(1);
    run(villageConfig.giftWaitHurt + 1);
    expect(gifts(greetFor('sit'))).toEqual([]); // inteira, ainda não
    run(villageConfig.greetWait + 1);
    expect(gifts(greetFor('sit', true))).toHaveLength(1); // ferida, já pode
  });

  it('cada agradecimento existe para o que se dá', () => {
    for (const gift of Object.values(VILLAGER_GIFTS)) expect(GIFT_LINES[gift!.item]?.length).toBeGreaterThan(0);
  });
});

describe('trocas com a Nagi', () => {
  it('cada um aceita o que lhe serve; quem recebe se curva com as duas mãos e o presente dele vem mais cedo', () => {
    const old = of('sit');
    const farmer = of('hoe');
    expect(director.wants(old, 'cucumber')).toBe(true);
    expect(director.wants(farmer, 'cucumber')).toBe(false);
    expect(director.wants(farmer, 'onigiri')).toBe(true);
    sense.nagi = { feet: before(old, 1.5), speed: 0, state: 'move' };
    // Ele dá o onigiri; logo depois, não dá de novo
    director.greet(old);
    run(4);
    expect(cues.filter((c) => c.kind === 'gift')).toHaveLength(1);
    // Ela dá um pepino: ele recebe; ela diz uma das falas
    const said = director.receive(old, 'cucumber');
    expect(GIVE_LINES.cucumber).toContain((said[0] as { text: string }).text);
    run(0.1);
    expect(old.doing).toBe('accept');
    // Agradecido, dá de novo depois de um quarto da espera
    run(villageConfig.giftWait * villageConfig.thankfulWait + 2);
    cues = [];
    director.greet(old);
    run(4);
    expect(cues.filter((c) => c.kind === 'gift')).toHaveLength(1);
  });

  it('item largado perto de alguém: ele pega e vem devolver; com ela longe, deixa no chão', () => {
    const v = of('hoe');
    const at = before(v, 2.5);
    sense.nagi = { feet: before(v, 4.5), speed: 0, state: 'move' };
    run(0.2); // com ela perto, ele é desenhado e anda
    let taken = 0;
    expect(director.itemDropped('onigiri', 1, at, () => (taken++, 1))).toBe(true);
    run(25);
    expect(taken).toBe(1);
    expect(cues.find((c) => c.kind === 'returned')).toMatchObject({ item: 'onigiri', count: 1 });
    // De novo, e ela vai embora
    run(5);
    cues = [];
    director.itemDropped('cucumber', 2, before(v, 2.5), () => 2);
    run(3);
    sense.nagi = { feet: far.clone(), speed: 0, state: 'move' };
    run(25);
    expect(cues.find((c) => c.kind === 'redrop')).toMatchObject({ item: 'cucumber', count: 2 });
    expect(cues.some((c) => c.kind === 'returned')).toBe(false);
  });

  it('quem está perto mas ocupado (recebendo, aplaudindo) vai buscar o item quando termina', () => {
    const v = of('hoe');
    sense.nagi = { feet: before(v, 4.5), speed: 0, state: 'move' };
    run(0.2);
    v.play('clap', before(v, 3));
    let taken = 0;
    expect(director.itemDropped('onigiri', 1, before(v, 2.5), () => (taken++, 1))).toBe(false);
    run(30);
    expect(taken).toBe(1);
    expect(cues.some((c) => c.kind === 'returned')).toBe(true);
  });

  it('ninguém por perto: o item fica no chão', () => {
    expect(director.itemDropped('onigiri', 1, far.clone(), () => 1)).toBe(false);
  });

  it('a pilha cresceu com outro largado em cima: ele devolve a pilha inteira, não só o último', () => {
    const v = of('hoe');
    sense.nagi = { feet: before(v, 4.5), speed: 0, state: 'move' };
    run(0.2);
    // Largou 1, depois mais 1 no mesmo lugar: no chão há 2, e quem pega leva os 2
    expect(director.itemDropped('onigiri', 1, before(v, 2.5), () => 2)).toBe(true);
    run(25);
    expect(cues.find((c) => c.kind === 'returned')).toMatchObject({ item: 'onigiri', count: 2 });
  });

  it('ela pegou de volta antes: ele não traz nada', () => {
    const v = of('hoe');
    sense.nagi = { feet: before(v, 4.5), speed: 0, state: 'move' };
    run(0.2);
    expect(director.itemDropped('onigiri', 1, before(v, 2.5), () => 0)).toBe(true);
    run(25);
    expect(cues.some((c) => c.kind === 'returned' || c.kind === 'redrop')).toBe(false);
  });

  it('lanterna apagada perto dela e de alguém: ele aponta; ela acende, quem está perto acena', () => {
    // Um aldeão perto de uma lanterna (os que andam podem estar longe agora: o alcance cresce só no teste),
    // com ela à frente dele e perto da lanterna
    const saved = { hint: villageConfig.lanternHint, near: villageConfig.lanternNear };
    Object.assign(villageConfig, { lanternHint: 30, lanternNear: 32 });
    let pair: { v: Villager; l: Lantern; feet: THREE.Vector3 } | null = null;
    // Quem anda pode estar longe agora: espera alguém passar perto de uma lanterna
    for (let k = 0; k < 120 && !pair; k++) {
      if (k > 0) run(1);
      for (const l of lanterns) {
        for (const v of villagers.villagers) {
          // Quem está andando pode sair do alcance antes de ela acender: só quem está parado
          if (v.job === 'sit' || v.state === 'walk' || Math.hypot(v.position.x - l.x, v.position.z - l.z) > villageConfig.lanternHint) continue;
          const feet = before(v, 2);
          if (Math.hypot(feet.x - l.x, feet.z - l.z) <= villageConfig.lanternNear && Math.hypot(v.position.x - l.x, v.position.z - l.z) <= villageConfig.approveReach) pair = { v, l, feet };
        }
      }
    }
    expect(pair).not.toBeNull();
    const { l, feet } = pair!;
    sense.nagi = { feet, speed: 0, state: 'move' };
    run(0.1);
    l.lit = false;
    let pointed = false;
    run(1, () => villagers.villagers.some((x) => x.doing === 'point') && (pointed = true));
    expect(pointed).toBe(true);
    run(VILLAGER_GESTURE_TIME.point - 0.8);
    l.lit = true;
    director.kindledByNagi(l, feet);
    let nodded = false;
    run(2, () => villagers.villagers.some((x) => x.doing === 'nod') && (nodded = true));
    expect(nodded).toBe(true);
    Object.assign(villageConfig, { lanternHint: saved.hint, lanternNear: saved.near });
  });
});
