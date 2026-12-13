# Minasoko

Jogo de ação e aventura 3D em terceira pessoa para navegador, com ninjas num Japão feudal
fictício: uma província de montanhas, florestas, lagos e litoral, com as terras baixas afundadas
por uma enchente. Visual retrô realista, como num jogo de ninja da era PS2.

![A tela de início: a Nagi sentada junto da fogueira, à beira do lago, ao entardecer](docs/previews/title-screen.png)

Design: [mundo](docs/design/world-setting.md) · [personagens](docs/design/characters.md) · [direção de arte](docs/design/art-direction.md) · [mecânicas](docs/design/mechanics.md) · [pendências e próximos passos](docs/next-steps.md)

**Convenção:** nomes de arquivos e pastas sempre em inglês e kebab-case (`player-controller.ts`);
conteúdo (comentários, docs, textos do jogo) em pt-BR. Classes e identificadores continuam em inglês.

```
minasoko/
  docs/       documentos de design (mundo, personagens, arte, mecânicas), pendências e 5 prévias
  tools/      scripts do Blender que geram os modelos
  assets-src/ arquivos .blend e texturas gerados (para abrir e conferir no Blender)
  frontend/   o jogo (TypeScript + Vite + Three.js + Rapier): roda sozinho, build estático
  backend/    API opcional (Fastify): save na nuvem agora; ranking e contas depois
```

O jogo **não depende** do backend: o save começa em localStorage e o deploy do
frontend é estático (itch.io, Cloudflare Pages, Netlify). O backend existe para o que
precisa de servidor.

## Rodando

```bash
npm install          # instala os dois workspaces
npm run dev          # frontend (http://localhost:5173) + backend (http://localhost:3001)
npm run dev:front    # só o jogo
npm run build        # build dos dois
npm run typecheck
npm test             # testes do jogo (Vitest, física real sem tela)
npm run assets:build -- nagi   # gera um modelo pelo Blender (sem argumento, lista os modelos)
```

Os testes ficam em `frontend/tests/`. `tests/support/player-sim.ts` simula a Nagi com a física de
verdade e um input falso; use-o para novos testes de movimento (e, depois, do Mogu e da maré).

Em dev, o Vite repassa `/api/*` para o backend.

Cenas (também no seletor "Cena" do painel de debug, tecla `` ` ``). Na versão publicada, esses
atalhos (`?scene=`, `?notitle`, `?map=`, `?model=`, `?tide=`) só valem junto com `?debug`:


| Endereço | Cena |
|---|---|
| http://localhost:5173 | o jogo: abertura, tela de início no acampamento à beira do lago e o mapa principal (o vale entre colinas com lago, riacho do oeste com duas pontes, vila, santuário no morro, praia, mar e mata de pinheiros, cedros, bordos e bambuzais; em volta dele, as terras altas do norte, as colinas do poente e o alagado do sudeste). `?notitle` pula a abertura e a tela de início |
| http://localhost:5173/?notitle&map=iwane | abre direto num mapa: `minasoko` (água), `iwane` (terra), `homura` (fogo) ou `templo` (o Templo dos Sinos Afundados, a primeira dungeon). No jogo, passa-se de um para outro pelos portões (torii) na borda; ao templo, pela porta trancada no Alagado |
| http://localhost:5173/?scene=test | fase de movimento, com o pátio de treino além do túnel (dois bonecos de palha e o giratório) |
| http://localhost:5173/?scene=viewer&model=nagi | visualizador de modelos: o modelo gira num pedestal, com a luz do jogo (`model=tree-pine`, `tree-cedar`, `tree-maple` e `tree-bamboo` mostram as árvores; `rock-boulder`, `rock-field`, `rock-shore`, `rock-pebbles` e `grass`, as pedras e a grama; `bird-crow`, `bird-heron`, `bird-sparrow` e `bird-kite`, os pássaros, de asas abertas; `animal-deer`, `animal-fox`, `animal-tanuki` e `animal-boar`, os animais; `mogu`, o Mogu; `kawauso`, `kurozumi-soldier`, `funayurei` e `nure-onna`, os inimigos; `villager-man` e `villager-woman`, os aldeões; `abade`, o chefe do templo; `carp`, as três carpas lado a lado). Construções (`model=house-minka`, `storehouse-kura`, `watchtower`, `gate-wall`, `shrine-hall`, `pagoda`) ficam paradas, com a colisão ligada: dá para subir nelas |

### Jogo salvo

O jogo salva sozinho no navegador (localStorage, `minasoko.save.v1`): a cada 15 s de jogo, ao
pausar (inclusive quando a aba sai da frente) e ao chegar em outro mapa por um portão. Guarda o
mapa, o último lugar seco em que a Nagi pisou, para onde ela olha e o prato do Mogu
(`frontend/src/core/save-game.ts`). Com um jogo salvo, a tela de início troca "Jogar" por
**Continuar** (pula a abertura e o acampamento) e **Novo jogo** (pede confirmação e apaga o
salvo). Os atalhos `?notitle` e `?map=` não leem nem gravam o save.

### Qualidade gráfica

Em **Configurações → Gráficos**, a opção **Qualidade** abre em **Automática**: o jogo parte de um
palpite pelo aparelho e depois mede o tempo de cada quadro. Se o quadro fica lento, baixa primeiro a
resolução interna e, se não bastar, desce um nível; com folga, sobe de volta aos poucos. O nível em
que assentou fica salvo para a próxima visita.

| | Baixa | Média | Alta |
|---|---|---|---|
| Resolução interna (× a do aparelho) | 0,5 | 0,75 | 1 |
| Sombras | desligadas | baixas | altas |
| Sombra das árvores | não | não | sim |
| Grama | rala | rala | cheia |
| Distância de visão | 70% | 85% | 100% |
| Alcance de animais e aves | 60% | 80% | 100% |

Também dá para fixar um nível ou mexer em cada opção (vira **Personalizada**). **Mostrar FPS** põe
um contador no canto da tela. A tabela dos níveis e o ajuste automático estão em
`frontend/src/core/quality.ts`. No painel de debug, "Carga artificial (ms)" simula um aparelho
fraco, para ver o ajuste descer e voltar a subir.

## Deploy

O jogo vai para o **Cloudflare Pages** pelo GitHub Actions (`.github/workflows/deploy.yml`): cada
push na `main` publica em produção (https://minasoko.pages.dev) e cada PR ganha uma prévia com
endereço próprio, comentado no PR. Só o frontend é publicado; **o backend não vai para o ar** (o
save fica no navegador). O `ci.yml` roda typecheck, testes e build em todo PR.

Uma vez só:

1. **Projeto:** no painel do Cloudflare, *Workers & Pages → Create → Pages → Use direct upload*,
   nome `minasoko`, branch de produção `main` (pode subir qualquer pasta na primeira vez; o
   workflow sobrescreve). Ou pelo terminal: `npx wrangler pages project create minasoko --production-branch=main`.
2. **Token:** *My Profile → API Tokens → Create Token → Custom token*, permissão
   **Account → Cloudflare Pages → Edit**, restrito à sua conta.
3. **Secrets:** no GitHub, *Settings → Secrets and variables → Actions → New repository secret*:
   `CLOUDFLARE_API_TOKEN` (o token) e `CLOUDFLARE_ACCOUNT_ID` (o *Account ID*, na página inicial da
   conta no painel, ou em *Workers & Pages*). Sem eles o workflow faz o build e pula o deploy, sem falhar.

**Prévia de um PR:** o deploy comenta no PR dois endereços: o do commit e o da branch
(`<branch>.minasoko.pages.dev`, sempre a última). Também aparecem no resumo da execução em *Actions*.

**Conferir local antes:** `npm run build -w frontend` e depois `npx vite preview` dentro de
`frontend/` (http://localhost:4173). O `vite preview` não lê o `frontend/public/_headers` (cache e
tipos do Pages); ele só vale no Cloudflare.

## Stack

| Camada | Escolha |
|---|---|
| Linguagem e build | TypeScript + Vite 8 |
| Renderização | Three.js r187 (WebGLRenderer) |
| Física e colisão | Rapier (`@dimforge/rapier3d-compat` 0.21), KinematicCharacterController |
| Animação | AnimationMixer + máquina de estados própria |
| IA dos inimigos | Máquina de estados própria, com A* sob demanda (a maré não precisou de navmesh: as rotas nascem com a alta) |
| Arquitetura | Vanilla, entidades e sistemas simples, sem ECS e sem R3F; loop com passo fixo |
| Arte | Blender por scripts (`tools/blender/`) → .glb; textura pintada por código com Perlin noise |
| Level design | Blender com convenção de nomes (abaixo) |
| HUD e menus | HTML/CSS por cima do canvas |
| Controles | Teclado + mouse (pointer lock) + Gamepad API |
| Áudio | Web Audio via `THREE.AudioListener` |
| Save | localStorage → IndexedDB → (opcional) backend |
| Debug | lil-gui, stats-gl, debug render do Rapier e a linha de estado da Nagi; tudo escondido ao abrir, a tecla `` ` `` liga (só no `npm run dev` ou com `?debug` no endereço) |

## Frontend: `frontend/src/`

```
core/      loop.ts (passo fixo 60 Hz + interpolação), input.ts, physics.ts, assets.ts, audio.ts, debug.ts,
           noise.ts (Perlin noise e fBm com semente; render/glsl-perlin.ts é o mesmo ruído no shader),
           random.ts (sorteio repetível por posição), settings.ts (configurações), save-game.ts (jogo salvo) e
           ambience.ts (os sons do lugar: água, trabalho na vila, sino, lanternas; sintetizados e posicionais)
player/    player-controller.ts (Rapier), camera-rig.ts (colisão por shape cast),
           nagi-model.ts (carrega nagi.glb), nagi-clips.ts (poses-chave), nagi-animator.ts (máquina de estados),
           scarf.ts (lenço com vento), deep-water-guard.ts (água funda devolve à margem), attacks.ts (os golpes)
           e lock-on.ts (a trava de mira)
combat/    targets.ts (quem leva golpe: a esfera do golpe contra a cápsula do alvo), training-dummy.ts (o
           boneco de palha), training-spinner.ts (o giratório que revida) e training-yard.ts (o pátio de
           treino de cada mapa)
characters/ o que os personagens além da Nagi têm em comum: carregar o modelo e a pose de quem anda em duas pernas, calculada em código
companion/ Mogu, o kappa: segue a Nagi, nada, e o prato d'água seca em terra e enche na água; os gestos e a voz dele, o diretor das microinterações com a Nagi (bond-director), a montaria (ride.ts: resgate na água funda e a Nagi nas costas dele) e o comando contextual (mogu-command.ts: o alvo à frente da câmera e o losango)
enemies/   inimigos no mundo: enemy-kinds.ts (tabela), enemy-plan.ts (quem fica onde em cada mapa, rondas traçadas com A*), enemies.ts (ronda, sentinela, deriva sobre a água, serpente na margem), enemy-combat.ts (vida, tranco e recuo, guarda, desmaio e levantar; o funayūrei se refaz na água funda; o kawauso se debate na água funda), enemy-senses.ts (visão e ouvido), enemy-brain.ts (ronda, suspeita, alerta, busca e volta; turno de ataque), enemy-tactics.ts (o jeito de cada tipo), enemy-attacks.ts (ataques com aviso), jet-push.ts (o jato do Mogu empurrando) e kawauso-bow.ts (a reverência)
villagers/ aldeões: villager-kinds.ts (os dois modelos), villager-acts.ts (o gesto de cada trabalho), villager-plan.ts (postos e rotas de cada mapa), villager-props.ts (vassoura, enxada, fardo, balde), villagers.ts (trabalho e descanso, rotas, cumprimento à Nagi, gestos e tarefas fora do posto), villager-gestures.ts (os gestos com que eles respondem) e village-director.ts (a vila viva: reações à Nagi, ao Mogu, às lanternas e uns aos outros)
render/    retro-material.ts (estilo PS2: luz difusa + textura), retro-water.ts, retro-sky.ts, glsl-perlin.ts,
           wind.ts (vento no vertex shader), architecture-materials.ts (texturas divididas pelas construções),
           distant-backdrop.ts (colinas e monte nevado no horizonte), flame-material.ts (a chama da fogueira e das
           lanternas), water-jet.ts (o jato d'água do Mogu)
world/     world-level.ts (recorte de mundo), terrain-shape.ts (relevo por Perlin noise), terrain.ts (grade +
           colisão), terrain-mesh.ts (malha e texturas), forest.ts (onde nascem as árvores, instâncias e
           colisores), ground-cover.ts (trilhas e bosques), buildings.ts (carrega as construções) e building-collision.ts (um colisor
           convexo por sólido da colisão delas), village-layout.ts (onde fica cada construção, por bairro), paths.ts (caminhos desenhados: pintam o chão, abrem a mata e
           viram rampa) e village-paths.ts (a estrada e as trilhas de Minasoko), lanterns.ts (lanternas acesas e
           apagadas, o fogo delas e os círculos de luz), stream.ts (riacho em degraus:
           canal, poços e foz) e village-stream.ts (o riacho do oeste), test-level.ts (fase de teste),
           model-viewer-level.ts (visualizador), level-loader.ts (lê nomes do .glb)
dialogue/  as conversas: o roteiro (conversations.ts, com falas, escolhas, rótulos e marcas), quem fala
           (speakers.ts), o diretor (dialogue-director.ts: letras, avanço e escolha), as marcas que vão no
           save (flags.ts), a voz das letras (talk-voice.ts) e os retratos (portraits.ts)
ui/        HUD, menus, legenda das falas, dialogue-box.ts (a caixa das conversas, com os retratos), tips.ts (as dicas dos primeiros minutos, uma vez cada), interaction.ts (o que o
           botão de interagir faz agora e o aviso em cima do alvo) e dish-meter.ts (o prato do Mogu no canto)
data/      config ajustável, nagi-skeleton.json (gerado pelo Blender), itens, inimigos e fases
```

Assets ficam em `frontend/public/assets/{models,textures,audio,levels}`.

### Modelos: Blender por scripts

Cada modelo é um script em `tools/blender/build-<modelo>.py`, que roda sem abrir a janela
(`npm run assets:build -- <modelo>`; precisa do Blender: `brew install --cask blender`) e gera:

| Arquivo | Para quê |
|---|---|
| `assets-src/<modelo>.blend` | abrir no Blender e conferir (não salve por cima: o script recria) |
| `docs/previews/<modelo>.png` | imagem de prévia para aprovação (local, fora do git; ver abaixo) |
| `frontend/public/assets/textures/` | texturas que se repetem (ex.: `terrain-textures` gera as do chão) |
| `frontend/public/assets/models/<modelo>.glb` | o que o jogo carrega |

`tools/blender/lib/` tem o que os scripts compartilham: `mesh.py` (malha por anéis), `textures.py`
(pintura com Perlin noise), `rig.py` (esqueleto), `preview.py` (render), `export.py` e, para as
construções, `architecture.py` (kit de peças que já emitem a colisão) e `arch_style.py` (medidas).
Uma construção nova começa copiando `build-house-minka.py`; `build-arch-kit-test.py` mostra todos os
tipos de telhado e de parede e gera a peça que os testes usam (`frontend/tests/fixtures/`).
Os ossos saem alinhados com o mundo, então as animações escritas em código valem direto no `.glb`.
Os retratos das conversas saem do `.blend` do personagem, sem refazer o modelo:
`npm run assets:build -- portrait` (ou `blender -b -P tools/blender/build-portrait.py -- nagi`, `mogu`, `tsubame`, `ume`, `shio`,
`masu`) gera um busto por expressão em `frontend/public/assets/portraits/` e a prévia
`docs/previews/portraits-<id>.png`; o que muda a cara de cada expressão fica em `lib/portrait.py`.
Orçamentos de triângulos e textura: [direção de arte](docs/design/art-direction.md).

### Prévias no repositório

As prévias de aprovação são geradas de novo pelos scripts e ficam fora do git (`.gitignore`), para o
repositório não pesar. Só cinco ficam versionadas, como referência do mundo e dos personagens:

| Arquivo | O que mostra |
|---|---|
| [`title-screen.png`](docs/previews/title-screen.png) | a tela de início: a Nagi junto da fogueira, à beira do lago, com o menu (a imagem do topo) |
| [`world-main-map.png`](docs/previews/world-main-map.png) | Minasoko vista do alto: vale entre colinas, lago, vila por bairros, santuário, castelo e praia |
| [`world-map.png`](docs/previews/world-map.png) | planta do mapa principal: relevo, caminhos de terra batida e o terreno de cada construção (frente em vermelho) |
| [`title-tour.png`](docs/previews/title-tour.png) | os quadros do passeio de câmera da tela de início (lago, vila, santuário e vista aérea) |
| [`bond-gestures.png`](docs/previews/bond-gestures.png) | gestos do Mogu e da Nagi nas microinterações (usada em [personagens](docs/design/characters.md)) |

Para versionar outra prévia, acrescente uma exceção `!docs/previews/<arquivo>.png` no `.gitignore`.

### Convenção de nomes no Blender (fases)

| Nome do objeto | Vira |
|---|---|
| `*_col` | colisor fixo (trimesh), malha invisível |
| `spawn_*` | ponto de spawn (`spawn_player`, `spawn_goblin_1`) |
| `chest_*` | baú |
| `door_*` | porta |
| `trigger_*` | gatilho (sensor) |

### Otimizando um modelo

Os `.glb` do git ficam como o Blender exporta. O `npm run build -w frontend` roda depois do Vite o
`tools/optimize-assets.mjs`, que reescreve os modelos do `dist` com Meshopt (sem quantizar posição e
UV, que o jogo lê crus) e confere cada um contra o original; as texturas viram WebP sem perda. O KTX2
fica desligado (`MINASOKO_KTX2=1`, exige o `toktx`).

## Backend: `backend/src/`

```
server.ts           Fastify + CORS
config.ts           PORT, HOST, DATA_DIR, CORS_ORIGIN via env
routes/health.ts    GET  /api/health
routes/saves.ts     GET/PUT/DELETE /api/saves/:slot
storage/            file-save-store.ts (JSON em disco). Trocar por banco quando houver contas
```

Ainda não tem autenticação: não exponha publicamente antes disso.

## Fases

Cada fase termina com algo jogável. Detalhes em [mecânicas](docs/design/mechanics.md).

1. **Movimento** ✅: andar, correr, pular, degraus, rampas, câmera sem atravessar parede, agachar, pendurar e subir bordas. *Pronta quando andar pela vila parecer bom.*
2. **Personagem** ✅: Nagi com esqueleto e 11 animações feitas em código, lenço com vento por Perlin noise. *Pronta quando nenhuma troca de animação "estalar".*
   - **Troca de assets** (retrô realista; tudo aprovado até 2026-12-11): Nagi ✅ → terreno e água ✅ → pinheiro-negro ✅ → construções do Japão feudal e relevo de colinas ✅ → segundo lote de construções (casa do chefe, oficina, torre do sino, torii, lanterna, cerca, poço) ✅ → outras árvores (cedro, bordo, bambu) ✅ → terceiro lote de construções (19 modelos: pouso do norte, pescadores, portão de templo e castelo) ✅ → mapa principal repaginado (bairros, caminhos de terra batida, vale plano) ✅ → pedras e grama (rochedos, pedras de campo e da margem, pedrinhas, tufos e capim alto com vento; opção "Grama" nos gráficos) ✅ → pássaros (corvos nos telhados, garças na água rasa, bandos de pardais e milhafres planando; os pousados fogem da Nagi) ✅ → animais (cervos em grupo, raposas, tanukis e javalis; pastam, levantam a cabeça quando a Nagi aparece e fogem desviando de árvores, pedras e água) ✅ → Mogu (kappa de um metro que segue a Nagi, nada onde a água cobre e leva o prato d'água na cabeça) ✅ → inimigos (ninjas Kawauso em ronda, soldados Kurozumi de sentinela nos portões, funayūrei à deriva sobre a água e nure-onna na margem; ainda não veem nem atacam) ✅ → aldeões (dez pessoas em Minasoko varrendo, tirando água do poço, capinando, remendando rede, carregando fardos e andando pelas ruas; notam a Nagi e cumprimentam) ✅ → carpas do lago (selvagens e ornamentais, em cardumes no raso; fogem da Nagi) ✅.
3. **Água e Mogu** ✅: módulo de Perlin noise, água com ondas, raso e fundo, Mogu seguindo (e evitando a luz), montaria, resgate, prato d'água, comando contextual e jato d'água nas lanternas. *Pronta quando atravessar a vila com o Mogu for natural.*
4. **Maré** ✅: ciclo automático, sino que controla o nível, objetos que boiam. *Pronta quando um caminho só existir na maré baixa e o jogador perceber sozinho.* Feitos: o ciclo de 6 min com Perlin no nível e no ritmo (no save), a água e a profundidade que sobem e descem juntas, o sino da maré na Beira do Alagado (a Nagi puxa a corda e a maré corre para a virada), o banco de areia até a ilhota do porão afundado (seco só perto da baixa, cercado por um fosso), o baú do porão que só abre com a água baixa, estacas de maré e a marca da máxima nas construções, o chão molhado entre as marés, os destroços que boiam e assentam no lodo, e o sino do templo tocando nas viradas.
5. **Combate** ✅: espada, vida, knockback, invencibilidade, trava de mira, kunai. *Pronta quando bater num boneco de treino for satisfatório.* Feitos: dano nos alvos, bonecos de treino (palha e giratório) no dojo e na fase de teste, esquiva no rolamento, empurrão, trava de mira com passos de guarda, inimigos que levam golpe, ficam em guarda, desmaiam, levantam e atacam com aviso, a kunai e o jato do Mogu empurrando (o kawauso se debate na água funda).
6. **Furtividade e inimigos** ✅: Kawauso (visão, luz, suspeita, reverência), Afogados, apagar lanternas, ataque furtivo. *Pronta quando dar para passar por uma patrulha sem lutar, e lutar também for possível.* Feitos: visibilidade (luz, postura, movimento), esconderijos no capim alto e debaixo dos deques, ruído, visão e ouvido de cada tipo, o ciclo ronda → suspeita → alerta → busca → volta, a vida e a suspeita acima da cabeça, ataque furtivo, a reverência do kawauso, as ferramentas (pedrinha, bomba de fumaça, makibishi e dardo de sono), os disfarces (máscara kawauso e salvo-conduto), os aldeões como testemunhas (gritam e fogem) e as lanternas de papel penduradas nos portões e rondas, com o barril que cai quando a corda é cortada.
7. **Dungeon** ✅: Templo dos Sinos Afundados (chave, porta, puzzle de maré, sapatos *mizugumo*, chefe Abade). *Pronta quando der para jogar do começo ao fim.* Feitos: a porta trancada do templo no Alagado (um segundo banco de areia da maré baixa leva a ela; a chave do porão abre), o mapa do templo numa bacia de rocha (átrio, pátio alagado, sala do recipiente, câmara dos sapatos, lago do claustro e Salão dos Sinos), as águas controladas (sino de comporta, a balança que o Mogu enche com a reverência e a comporta), os sapatos *mizugumo* (andar sobre a água por 4 s, em todos os mapas, com o anel do fôlego), o Abade em três fases ligadas à água (os sinos laterais, o véu, o salão fundo), os objetivos do templo, o selo de tinta e o atalho de volta.
8. **Acabamento** ✅: save, som, menus, otimização e deploy. Feitos: save com versão e migração, exportar e importar; volumes de música, efeitos, ambiente e vozes, sons novos e música de luta e do Abade; acessibilidade, créditos e o fim do templo; modelos e texturas otimizados no build; deploy no Cloudflare Pages.
