# Direção de arte

> Status: aprovado (2026-12-11). Em 2026-12-10 a direção mudou de toon para **retrô realista (era PS2 /
> Dreamcast)**. As decisões abaixo foram tomadas pelo usuário, e todos os modelos feitos até aqui
> estão aprovados (ver "Modelos aprovados").

## Resumo em uma frase

**Um Japão feudal realista, como num jogo de ninja dos anos 2000.** Proporções reais, poucos
polígonos, texturas pequenas com detalhe pintado, luz simples e névoa.

## O que define o estilo

1. **Proporções reais.** Personagens com cerca de 7 cabeças de altura; animais e árvores em escala
   real.
2. **Poucos polígonos, superfície suave.** A forma vem da silhueta; o detalhe vem da textura.
3. **Texturas pequenas e pintadas.** Dobras de tecido, costuras, casca de árvore e pelo são
   pintados na textura, não modelados. A exceção é a dupla principal, que fica perto da câmera o
   jogo todo: na Nagi a roupa é modelada em camadas e no Mogu a anatomia (olhos, bico, escudos do
   casco, dedos), com o relevo grande na malha e o pequeno num normal map. Os aldeões seguem a
   mesma receita num nível médio: faixa, mangas, lenço, nós e sandálias modelados, e as dobras
   pequenas no normal map. Os inimigos (Kawauso, soldado Kurozumi, Funayūrei e Nure-onna) ficam
   no mesmo nível dos aldeões: capuz, máscara, couraça de placas, quimono, cabelo e o corpo de
   serpente modelados, escamas e tramas no normal map, e o pano rasgado e o cabelo recortados
   pelo alfa. As construções do kit 2 também modelam a forma da carpintaria (pilares
   redondos, telhas, caibros, consolos, cordas e ornamentos), com relevo fino num normal map que
   se repete e a oclusão assada na cor de vértice. A luz continua só difusa, sem brilho.
4. **Luz simples.** Uma luz principal (sol ou lua), luz ambiente e lanternas pontuais. Sem
   contorno e sem faixas de cor.
5. **Névoa.** Esconde o limite do mapa e dá profundidade, como na época.
6. **Imagem levemente retrô.** Resolução interna reduzida, ajustável; sem exagero. Na qualidade
   automática ela baixa sozinha quando o aparelho não dá conta, antes de qualquer outro corte.

## Orçamentos

| Tipo | Triângulos | Textura |
|---|---|---|
| Protagonista | 10.000 a 12.000 | 2048 px de cor (com oclusão assada) + 2048 px de normal map; arquivo abaixo de 3 MB |
| Companheiro (Mogu) | 7.000 a 8.000 | 1024 px de cor (com oclusão assada) + 1024 px de normal map; arquivo abaixo de 1,5 MB |
| Aldeões | 3.500 a 4.500 | 512 px de cor (com oclusão assada) + 512 px de normal map; arquivo abaixo de 500 KB |
| Inimigos | 3.500 a 4.500 | 512 px de cor (com oclusão assada) + 512 px de normal map; arquivo abaixo de 500 KB |
| Chefes (o Abade) | 6.000 a 7.500 | 512 px de cor (com oclusão assada) + 512 px de normal map; arquivo abaixo de 700 KB |
| Outros NPCs | 1.500 a 2.500 | 256 px |
| Animais (kit 2: pele lisa, tufos, normal map) | 2.000 a 3.500 | 512 px de cor (com oclusão assada) + 512 px de normal map; arquivo abaixo de 400 KB |
| Pássaros (kit 2: asa com coberteiras, plumas, normal map) | 800 a 2.500 | 512 px de cor (com oclusão assada) + 512 px de normal map (pássaros pequenos: 256 px); arquivo abaixo de 300 KB |
| Peixes | 100 a 250 | 1 atlas de 128 px para todas as pelagens |
| Árvores | 1.000 a 1.200 (touceira de bambu: até 900) | atlas de 512 px de cor + normal map, arquivo abaixo de 300 KB |
| Pedras | rochedo até 800, pedra de campo e da margem até 450, pedrinhas até 250 (lascas e quinas na malha) | 256 px de cor + 256 px de normal map (pedrinhas: 128 px) |
| Grama | até 20 por tufo, até 30 no capim alto (placas dobradas em gomos) | 1 atlas de 256 px para tudo |
| Construções (kit 2, malha + detalhe) | pequenas (torii, poço, lanterna, cerca, oratório) até 3.000; casas e oficinas 5.000 a 8.000; marcos (pagode, santuário, portão do templo, castelo, estalagem, casa do chefe) 10.000 a 15.000. Arquivo até 300 KB comprimido (gzip) | 15 texturas de 256 px que se repetem + 15 normal maps de 256 px + atlas de painéis de 512 px (e o normal dele), divididos por todas; oclusão na cor de vértice |
| Terreno | células de 2 m (mapa principal, 576 m de lado: 166 mil, desenhados em pedaços de 64 m; os outros mapas, 256 m: 32 mil) | 4 texturas de 512 px que se repetem, cada uma com normal map de 256 px |

## Paleta e clima

A paleta deixa de ser regra de faixas e vira **guia de cores**:

- Natureza em tons naturais e pouco saturados: verdes de musgo e cedro, terra, pedra, madeira.
- Água em azul-esverdeado nos lagos, índigo no mar e na zona alagada.
- **Laranja continua marcando o que importa:** lanternas, objetos interativos e o lenço da Nagi.
- Vermelhão para torii e perigo; ciano frio só para os Afogados.

Luz e hora do dia:

- **Crepúsculo e noite continuam dominando** na zona alagada e nas áreas de furtividade: lua fria,
  lanternas quentes.
- **Terras altas e litoral** podem ter dia nublado ou fim de tarde, para mostrar a paisagem.
- Sombra continua sendo segurança e luz de lanterna, perigo.

## Produção

- Modelos feitos no **Blender por scripts** (`tools/blender/`), um por vez.
- Cada modelo gera: arquivo `.blend` em `assets-src/`, imagem de prévia em `docs/previews/` (gerada
  localmente, fora do git) e `.glb` em `frontend/public/assets/models/`.
- Texturas procedurais com ruído de Perlin, assadas em PNG pequeno.
- Relevo, vento, distribuição de árvores e trajetórias de animais também usam Perlin noise.

## Modelos aprovados

| Modelo | Situação | Prévia (`docs/previews/`) |
|---|---|---|
| Nagi (versão detalhada, 2026-12-11) | forma aprovada em 2026-12-11; cor em aprovação | `nagi.png`, `nagi-closeup.png`, `nagi-in-game.png`, `nagi-clay.png` |
| Terreno e água | aprovados em 2026-12-10 | `world-views.png`, [mapa](../previews/world-map.png), `terrain-textures.png` |
| Pinheiro-negro (3 variações) | aprovado em 2026-12-11; versão detalhada (normal map) em 2026-12-11 | `tree-pine.png`, `tree-pine-before-after.png`, `details-in-game.png`, `world-pines.png` |
| Cedro japonês (*sugi*, 3 variações) | aprovado em 2026-12-11; versão detalhada (normal map) em 2026-12-11 | `tree-cedar.png`, `tree-cedar-before-after.png`, `details-in-game.png`, `world-trees.png` |
| Bordo (*momiji*, vermelho de outono, 3 variações) | aprovado em 2026-12-11; versão detalhada (normal map) em 2026-12-11 | `tree-maple.png`, `tree-maple-before-after.png`, `details-in-game.png`, `world-trees.png` |
| Touceira de bambu (3 variações) | aprovada em 2026-12-11; versão detalhada (normal map) em 2026-12-11 | `tree-bamboo.png`, `tree-bamboo-before-after.png`, `details-in-game.png`, `world-trees.png` |
| Texturas de arquitetura (primeiras 8 + atlas de painéis) | aprovados em 2026-12-10 | `architecture-textures.png`, `arch-kit-test.png` |
| Casa de fazenda (*minka*) | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `house-minka.png`, `house-minka-back.png`, `house-minka-engawa.png`, `house-minka-entrance.png`, `house-minka-far.png`, `house-minka-ridge.png`, `house-minka-side.png` |
| Armazém (*kura*) | aprovado em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `storehouse-kura.png`, `storehouse-kura-entrance.png`, `storehouse-kura-far.png`, `storehouse-kura-gable.png`, `storehouse-kura-namako.png`, `storehouse-kura-window.png` |
| Torre de vigia | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `watchtower.png`, `watchtower-base.png`, `watchtower-brace.png`, `watchtower-far.png`, `watchtower-flag.png`, `watchtower-top.png` |
| Portão, muro e pilar de canto | aprovados em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `gate-wall.png`, `gate-wall-corner.png`, `gate-wall-eave.png`, `gate-wall-far.png`, `gate-wall-gable.png`, `gate-wall-gate.png`, `gate-wall-leaf.png`, `gate-wall-wall.png` |
| Salão do santuário | aprovado em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `shrine-hall.png`, `shrine-hall-entrance.png`, `shrine-hall-rope.png`, `shrine-hall-gable.png`, `shrine-hall-eave.png`, `shrine-hall-far.png` |
| Pagode de 3 andares | aprovado em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `pagoda.png`, `pagoda-eave.png`, `pagoda-brackets.png`, `pagoda-spire.png`, `pagoda-far.png` |
| Relevo de colinas, vila e pano de fundo | aprovados em 2026-12-10 | `world-village.png`, `world-village-details.png` |
| Texturas de bronze, bambu e pedra lavrada | aprovadas em 2026-12-10 | `architecture-textures.png` (fileira de baixo) |
| Casa do chefe da vila | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `house-chief.png`, `house-chief-back.png`, `house-chief-entrance.png`, `house-chief-far.png`, `house-chief-gable.png`, `house-chief-side-door.png`, `house-chief-veranda.png` |
| Oficina (ferraria) | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `workshop.png`, `workshop-anvil.png`, `workshop-bench.png`, `workshop-chimney.png`, `workshop-far.png`, `workshop-forge.png`, `workshop-front.png`, `workshop-gable.png`, `workshop-tools.png` |
| Torre do sino | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `bell-tower.png`, `bell-tower-bell.png`, `bell-tower-striker.png`, `bell-tower-under.png`, `bell-tower-eave.png`, `bell-tower-far.png` |
| Torii | aprovado em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `torii.png`, `torii-top.png`, `torii-base.png` |
| Lanterna de pedra | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `stone-lantern.png`, `stone-lantern-base.png`, `stone-lantern-far.png`, `stone-lantern-top.png` |
| Cerca de bambu (módulo, mourão, porteira) | aprovada em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `fence.png`, `fence-far.png`, `fence-gate.png`, `fence-module.png`, `fence-seam.png` |
| Poço | aprovado em 2026-12-10; versão detalhada (kit 2) aprovada em 2026-12-11 | `well.png`, `well-far.png`, `well-gable.png`, `well-mouth.png`, `well-pulley.png`, `well-roof.png` |
| Segundo lote no mundo | aprovado em 2026-12-10 | `world-second-batch.png`, `world-second-batch-shrine.png` |
| Casa de chá | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `teahouse.png`, `teahouse-back.png`, `teahouse-benches.png`, `teahouse-eave.png`, `teahouse-far.png`, `teahouse-porch.png`, `teahouse-sign.png`, `teahouse-umbrella.png`, `teahouse-window.png` |
| Hospedaria | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `inn.png`, `inn-back.png`, `inn-balcony.png`, `inn-eave.png`, `inn-entrance.png`, `inn-far.png`, `inn-gable.png`, `inn-side.png` |
| Salão de treino (dojo), postes e cabide de armas | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `dojo.png`, `dojo-drum.png`, `dojo-entrance.png`, `dojo-far.png`, `dojo-gable.png`, `dojo-gaku.png`, `dojo-post.png`, `dojo-rack.png`, `dojo-shoji.png`, `dojo-side.png` |
| Celeiro de arroz | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `granary.png`, `granary-bales.png`, `granary-corner.png`, `granary-door.png`, `granary-far.png`, `granary-ridge.png`, `granary-side.png`, `granary-stakes.png` |
| Casa de banho | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `bathhouse.png`, `bathhouse-back.png`, `bathhouse-entrance.png`, `bathhouse-far.png`, `bathhouse-side.png` |
| Estábulo | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `stable.png`, `stable-charm.png`, `stable-corner.png`, `stable-eave.png`, `stable-far.png`, `stable-pegs.png`, `stable-roof.png`, `stable-stalls.png`, `stable-store.png`, `stable-yard.png` |
| Moinho d'água | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `watermill.png`, `watermill-far.png`, `watermill-flume.png`, `watermill-front.png`, `watermill-ridge.png`, `watermill-wheel.png` |
| Cabana de pescador, píer, barco e varal de rede | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `fishing-hut.png`, `fishing-hut-back.png`, `fishing-hut-bench.png`, `fishing-hut-boat.png`, `fishing-hut-bow.png`, `fishing-hut-entrance.png`, `fishing-hut-far.png`, `fishing-hut-left.png`, `fishing-hut-net-rack-back.png`, `fishing-hut-net-rack.png`, `fishing-hut-pier-deck.png`, `fishing-hut-pier-end.png`, `fishing-hut-roof.png`, `fishing-hut-side.png` |
| Portão de templo (*nijūmon*) | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `temple-gate.png`, `temple-gate-brackets.png`, `temple-gate-upper.png`, `temple-gate-passage.png`, `temple-gate-eave.png`, `temple-gate-far.png` |
| Oratório, jizō, fileira de jizō e komainu | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `roadside-shrine.png`, `roadside-shrine-far.png`, `roadside-shrine-hokora-door.png`, `roadside-shrine-hokora-roof.png`, `roadside-shrine-hokora.png`, `roadside-shrine-jizo-face.png`, `roadside-shrine-jizo-row.png`, `roadside-shrine-jizo.png`, `roadside-shrine-komainu-back.png`, `roadside-shrine-komainu-head.png`, `roadside-shrine-komainu.png` |
| Quiosque do lago | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `pavilion.png`, `pavilion-eave.png`, `pavilion-far.png`, `pavilion-inside.png`, `pavilion-lantern.png`, `pavilion-top.png` |
| Pontes (arqueada e pinguela, no riacho do oeste) | aprovadas em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `bridge.png`, `bridge-arch.png`, `bridge-far.png`, `bridge-flat.png`, `bridge-rail.png`, `bridge-under.png` |
| Torre de canto do castelo | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `castle-turret.png`, `castle-turret-shachi.png`, `castle-turret-roof.png`, `castle-turret-wall.png`, `castle-turret-base.png`, `castle-turret-door.png`, `castle-turret-far.png` |
| Muralha, canto e portão do castelo | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `castle-wall.png`, `castle-wall-cap.png`, `castle-wall-corner-top.png`, `castle-wall-corner.png`, `castle-wall-far.png`, `castle-wall-gable.png`, `castle-wall-gate-inside.png`, `castle-wall-gate.png`, `castle-wall-wall.png` |
| Torre principal do castelo | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `castle-keep.png`, `castle-keep-top.png`, `castle-keep-fish.png`, `castle-keep-gable.png`, `castle-keep-windows.png`, `castle-keep-door.png`, `castle-keep-balcony.png`, `castle-keep-base.png`, `castle-keep-eave.png`, `castle-keep-far.png` |
| Casa geminada (*nagaya*) | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `row-house.png`, `row-house-back.png`, `row-house-doors.png`, `row-house-entrance.png`, `row-house-far.png`, `row-house-left.png`, `row-house-porch.png`, `row-house-right.png`, `row-house-roof.png` |
| Loja de comerciante (*machiya*) | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `merchant-house.png`, `merchant-house-back.png`, `merchant-house-entrance.png`, `merchant-house-far.png`, `merchant-house-front.png`, `merchant-house-shop.png`, `merchant-house-udatsu.png` |
| Tralha da vila (carroça, barris, fardos, varal de arroz, monte de feno, quadro de avisos) | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `village-props.png`, `village-props-bales.png`, `village-props-barrels.png`, `village-props-cart.png`, `village-props-far.png`, `village-props-haystack.png`, `village-props-notice.png`, `village-props-rack.png`, `village-props-wheel.png` |
| Forno de cerâmica (*noborigama*) | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `kiln.png`, `kiln-far.png`, `kiln-front.png`, `kiln-side.png`, `kiln-woodpile.png`, `kiln-workshop.png` |
| Forno de carvão de terra (*sumigama*), com pilha de lenha e fardos de carvão | aprovado em 2026-12-12 | `charcoal-kiln.png` e closes `charcoal-kiln-*.png` |
| Casa de barcos (*funaya*), com secador de peixe | aprovada em 2026-12-12 | `boathouse.png` e closes `boathouse-*.png` |
| Quartel da guarda (*bansho*), com tambor de alarme | aprovado em 2026-12-12 | `guardhouse.png` e closes `guardhouse-*.png` |
| Torre de incêndio (*hinomi-yagura*), com espantalho | aprovada em 2026-12-12 | `fire-tower.png` e closes `fire-tower-*.png` |
| Santuário da água (*suijin*), com caixa de oferendas | aprovado em 2026-12-12 | `water-shrine.png` e closes `water-shrine-*.png` |
| Mapa principal (Minasoko por bairros, caminhos de terra batida, vale plano) | aprovado em 2026-12-11 | [planta](../previews/world-map.png), [vista aérea](../previews/world-main-map.png), `world-main-map-districts.png` |
| Rochedos (3 variações) | aprovados em 2026-12-11; versão detalhada (lascas, normal map) em 2026-12-11 | `rock-boulder.png`, `rock-boulder-before-after.png`, `world-rocks-grass.png` |
| Pedras de campo (3 variações) | aprovadas em 2026-12-11; versão detalhada (lascas, normal map) em 2026-12-11 | `rock-field.png`, `rock-field-before-after.png`, `world-rocks-grass.png` |
| Pedras da margem (3 variações) | aprovadas em 2026-12-11; versão detalhada (lascas, normal map) em 2026-12-11 | `rock-shore.png`, `rock-shore-before-after.png`, `world-rocks-grass.png` |
| Pedrinhas (3 grupos) | aprovadas em 2026-12-11; versão detalhada (lascas, normal map) em 2026-12-11 | `rock-pebbles.png`, `rock-pebbles-before-after.png`, `world-rocks-grass.png` |
| Grama (3 tufos) e capim alto (2) | aprovada em 2026-12-11; versão detalhada em 2026-12-11 | `grass.png`, `grass-before-after.png`, `world-rocks-grass.png` |
| Corvo | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-13 | `bird-crow.png`, `bird-crow-clay.png`, `bird-crow-head.png`, `world-birds.png` |
| Garça-branca | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `bird-heron.png`, `bird-heron-clay.png`, `bird-heron-head.png`, `wildlife-kit2-in-game.png`, `world-birds.png` |
| Pardal | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-13 | `bird-sparrow.png`, `bird-sparrow-clay.png`, `bird-sparrow-head.png`, `world-birds.png` |
| Milhafre (*tobi*) | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-13 | `bird-kite.png`, `bird-kite-clay.png`, `bird-kite-head.png`, `world-birds.png` |
| Cervo (*shika*) | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-13 | `animal-deer.png`, `animal-deer-clay.png`, `animal-deer-head.png`, `animals-poses.png`, `world-animals.png` |
| Raposa (*kitsune*) | aprovada em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-11 | `animal-fox.png`, `animal-fox-clay.png`, `animal-fox-head.png`, `animals-poses.png`, `world-animals.png` |
| Tanuki | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-13 | `animal-tanuki.png`, `animal-tanuki-clay.png`, `animal-tanuki-head.png`, `animals-poses.png`, `world-animals.png` |
| Javali (*inoshishi*) | aprovado em 2026-12-11; versão detalhada (kit 2) aprovada em 2026-12-13 | `animal-boar.png`, `animal-boar-clay.png`, `animal-boar-head.png`, `animals-poses.png`, `world-animals.png` |
| Mogu (kappa) | versão detalhada em 2026-12-11 | `mogu.png`, `mogu-face.png`, `mogu-webs.png`, `mogu-before-after.png`, `mogu-in-game.png` |
| Ninja Kawauso | aprovado em 2026-12-11; versão detalhada (camadas, normal map) aprovada em 2026-12-11 | `kawauso.png`, `kawauso-face.png`, `enemies-in-game.png` |
| Soldado Kurozumi (*ashigaru*) | aprovado em 2026-12-11; versão detalhada (camadas, normal map) aprovada em 2026-12-11 | `kurozumi-soldier.png`, `kurozumi-soldier-torso.png`, `enemies-in-game.png` |
| Funayūrei (Afogado) | aprovado em 2026-12-11; versão detalhada (camadas, normal map) aprovada em 2026-12-11 | `funayurei.png`, `funayurei-face.png`, `enemies-in-game.png` |
| Nure-onna (Afogada) | aprovada em 2026-12-11; versão detalhada (camadas, normal map) aprovada em 2026-12-11 | `nure-onna.png`, `nure-onna-body.png`, `enemies-in-game.png` |
| Aldeão (lavrador) | versão detalhada (roupa em camadas, normal map) aprovada em 2026-12-11 | `villager-man.png`, `villager-man-face.png`, `villagers-in-game.png` |
| Aldeã | versão detalhada (roupa em camadas, normal map) aprovada em 2026-12-11 | `villager-woman.png`, `villager-woman-face.png`, `villagers-in-game.png` |
| Lanterna de papel vermelha (*aka-chōchin*) num poste de rua | gerada já detalhada (kit 2) em 2026-12-11, falta aprovar | `paper-lantern.png`, `paper-lantern-close.png`, `paper-lantern-far.png` |
| Carpas do lago (selvagem *magoi*, *kohaku* e *yamabuki*) | aprovadas em 2026-12-11 | `carp.png` |
| Portão afundado do templo (folhas, fechadura) | gerado (kit 2) em 2026-12-13, falta aprovar | `temple-door.png` e closes `temple-door-*.png` |
| Salão dos Sinos (hondō arruinado, telhado desabado no meio, selo de bronze, escombros da passagem leste) | gerado (kit 2) em 2026-12-13, falta aprovar | `temple-hall.png` e closes `temple-hall-*.png` |
| Claustro do templo (*kairō* reto, canto, desabado, sacada; muro) | gerado (kit 2) em 2026-12-13, falta aprovar | `temple-cloister.png` e closes `temple-cloister-*.png` |
| Sino afundado (*bonshō* num *shōrō* quebrado) | gerado (kit 2) em 2026-12-13, falta aprovar | `sunken-bell.png` e closes `sunken-bell-*.png` |
| Balança com recipiente e comporta | gerados (kit 2) em 2026-12-13, falta aprovar | `sluice-balance.png` e closes `sluice-balance-*.png` |
| Ruínas do templo (tocos e colunas caídas, viga, degraus, altar, baú laqueado) | geradas (kit 2) em 2026-12-13, falta aprovar | `temple-ruins.png` e closes `temple-ruins-*.png` |
| Abade do templo afundado (chefe) | gerado (camadas, normal map) em 2026-12-13, falta aprovar | `abade.png`, `abade-face.png` |

As carpas já nadam no lago de Minasoko (14, em cardumes no raso, onde a água ainda deixa ver; a cauda ondula em código e elas disparam quando a Nagi chega perto). Os inimigos por enquanto só fazem ronda e guarda; visão, suspeita e combate entram com as mecânicas de furtividade.

### Terreno e água (como é feito)

- **Relevo:** uma função de altura feita de camadas de Perlin noise (`world/terrain-shape.ts`). A
  malha, a colisão e a água leem a mesma grade, com os mesmos triângulos. Não há montanha alta
  dentro do mapa: o vale é fechado por colinas verdes de 15 a 20 m, com um barranco de pedra baixo
  só na borda, e tem um morro baixo para o santuário.
- **Terrenos das construções:** `world/village-layout.ts` lista onde fica cada construção; o relevo
  nivela o chão ali (corta de um lado, aterra do outro), o chão vira terra batida e a floresta não
  planta em cima.
- **Riacho do oeste:** sai do lago por um açude na margem sudoeste e desce pelo vale baixo a oeste
  da casa do chefe até a praia (`world/stream.ts`, `world/village-stream.ts`). Desce em degraus,
  como os canais de irrigação das vilas: poços de água parada separados por soleiras, cada um com o
  nível abaixo da margem mais baixa do trecho, para nunca transbordar. No alto da praia os poços
  acabam e ele segue numa vala rasa até o mar. A ponte arqueada fica onde ele cruza a volta do
  lago, logo abaixo do açude; a pinguela, na trilha da praia do oeste.
- **Pano de fundo:** duas fileiras de colinas distantes e um monte nevado em low-poly, já esmaecidos
  pela distância (`render/distant-backdrop.ts`). Não se chega lá: é só o horizonte.
- **Chão:** quatro texturas pintadas (grama, terra, rocha, areia) misturadas por altura e
  inclinação; rocha no que é íngreme, areia na praia, lama na margem do lago, trilhas de terra.
  Cada textura nasce de um mapa de altura, que vira também um normal map: o sol desenha o relevo
  pequeno do chão (pedrinhas e placas rachadas da terra, degraus e rachaduras da rocha, ondas da
  areia, fios da grama). O shader do terreno mistura as normais como mistura as cores.
- **Água:** superfície quase plana, transparente no raso e opaca no fundo, com espuma na margem e
  reflexo do céu ao longe. Mar índigo com ondas; lago azul-esverdeado e calmo.
- **Céu:** degradê com sol e nuvens de Perlin noise; a névoa tem a cor do horizonte.

### Árvores (como são feitas)

- **Modelo:** tronco de 8 a 12 lados com o pé alargado em raízes, galhos com forquilhas; folhagem
  em placas recortadas pelo alfa da textura (cúpulas rasas em camadas vistas de cima e placas vistas
  de lado). As normais da folhagem são puxadas para cima e para fora, e a luz bate igual na frente e
  no verso, para a copa parecer um volume e não ficar preta vista por baixo.
- **Textura:** um atlas de 512 px (casca que repete na vertical e folhas pintadas tufo a tufo) e um
  normal map do mesmo atlas (`HeightAtlas` em `lib/tree.py`): placas e sulcos da casca, relevo dos
  tufos e nervuras. O jogo refaz as tangentes que o exportador grava nulas
  (`repairTangents` em `render/retro-material.ts`); sem isso a placa sai preta.
- **Variações:** cada espécie sai do script em três formas, com a mesma textura.
- **No mundo:** a posição depende só do lugar (sorteio por célula + Perlin noise para os bosques),
  então o bosque é sempre o mesmo. O pinheiro-negro é de litoral: denso atrás da praia, solto no vale.
  Cada espécie tem o seu lugar (tabela `HABITATS` em `world/forest.ts`): o cedro cobre as colinas e
  cerca o santuário; o bambu só nasce nos bambuzais (`BAMBOO_GROVES`), fechado, e a Nagi passa entre
  as touceiras; o bordo aparece solto perto das casas e na margem do lago. As espécies são plantadas
  em ordem (bordo, bambu, cedro, pinheiro) e uma respeita o espaço da outra.
- **Espécie nova:** um `build-tree-<espécie>.py` em cima de `tools/blender/lib/tree.py` (placas,
  medidas, validação e prévia) e uma linha em `TREE_SPECIES` (orçamento, alturas, colisor do tronco,
  quanto verga ao vento).
- **Vento:** no vertex shader. O tronco verga e a folhagem treme; as rajadas são uma onda de Perlin
  noise que atravessa o mapa.

### Construções (como são feitas)

Japão feudal: casa de fazenda, armazém, torre de vigia, portão e muro, santuário, pagode. São tipos
históricos genéricos, desenhados do zero.

- **Kit:** `tools/blender/lib/architecture.py` tem as peças (base de pedra, estrutura de pilares e
  vigas, panos de parede, piso e varanda, escada, guarda-corpo e um telhado só, que faz duas águas,
  quatro águas, irimoya e pirâmide, reto ou curvo, de telha, palha ou tábua). As medidas ficam em
  `lib/arch_style.py`: vão de 1,82 m (*ken*), piso a 0,36 m, parede de 2,4 m.
- **Kit 2 (detalhe, em `lib/arch_detail.py`):** sólidos de revolução (`lathe`: pilares redondos,
  bases de pedra, pináculos, lanternas), cordas e rolos (`rope`), perfis recortados com espessura
  (`extrude`: braços de consolo, telha de demônio, chama do pináculo), blocos de apoio (`block`),
  vigas chanfradas, conjuntos de consolos (`bracket_set`), lanterna de papel, sino de vento, shide e
  base de pedra. `roof(..., detail=True)` modela as fiadas de telha redonda (alinhadas com as que a
  textura `arch-tile` pinta), os discos do beiral, a cumeeira em camadas com as telhas de demônio,
  os espigões arredondados e os caibros; `frame(..., post_shape='round')` faz pilares redondos.
  Peças miúdas vão dentro de `with b.details():` para o nó filho `<peça>_detail`, que o jogo
  esconde além de 55 m (`DETAIL_FAR`); a silhueta fica na malha principal. Nada do kit 2 cria
  colisão: a colisão de uma construção detalhada é a mesma da versão anterior.
- **Oclusão:** `finish()` assa a oclusão ambiente (Cycles, com um chão provisório) na cor de vértice
  de cada peça; o jogo usa a variante do material que multiplica por ela.
- **Texturas:** quinze texturas de 256 px que se repetem (tábuas, madeira escura, reboco, barro,
  palha, telha pintada, telha lisa, laca vermelha, muro de pedra, bronze, bambu, pedra lavrada, pano,
  lasca, papel) e um atlas de painéis (shoji, porta, treliça, porta de santuário), pintadas com
  Perlin noise por `build-architecture-textures.py`, cada uma com um normal map tirado da própria
  pintura (`arch-*-normal.png`). Todas as construções dividem as mesmas; o `.glb` leva só o nome do
  material, e a textura é mapeada em metros (2 m por repetição).
- **Colisão:** cada peça do kit emite a sua, simples (até ~160 triângulos por construção), no objeto
  `<peça>_col` do mesmo `.glb`. Essa malha é uma coleção de **sólidos convexos** (caixas, prismas,
  rampas, troncos de telhado): o kit grava o número do sólido no UV e o jogo cria um colisor convexo
  por sólido (`world/building-collision.ts`). Com um colisor de triângulos só, a Nagi travava no ar
  ao pular em bordas de 1,7 a 2,3 m; com sólidos convexos ela se pendura de 1,7 a 3,0 m.
- **Por onde a Nagi anda:** ela não entra nas construções; anda nas varandas, pendura nos beirais e
  sobe nos telhados. Para isso todo telhado de telha tem, na colisão, uma aba plana de 0,9 m no
  beiral, a até 3,0 m de onde ela pula. Telhado de palha é íngreme e não tem aba: escorrega.
- **Como se sobe em cada uma** (conferido em `frontend/tests/buildings.test.ts`, com o controle real):
  casa de fazenda, só varanda (a palha escorrega); armazém, pelo telheiro da lateral até a
  cumeeira; torre de vigia, de patamar em patamar por dentro até a plataforma; muro, pendurando no
  topo, e dali o telhado do portão; salão do santuário, pelo beiral, de qualquer lado; pagode, de
  beiral em beiral até o terceiro telhado. No segundo lote: casa do chefe, pelo beiral da frente ou
  dos fundos (ou pela ala da cozinha) até a cumeeira; oficina, ela entra andando pela frente aberta
  e sobe pelo beiral de tábuas; torre do sino, pelo patamar da escada; poço, pelo telhadinho; a
  cerca ela pula correndo; torii e lanterna só seguram (nada para agarrar).
- **Prévia:** seis quadros (3/4 de frente e de trás, frente, lado, topo e a colisão em laranja), com
  um boneco de 1,60 m para escala; no kit 2, também os closes pedidos (`closeups`) e
  `<nome>-far.png`, como o jogo mostra a peça de longe (sem o detalhe).
- **Produção em paralelo:** com o kit e a casa de exemplo prontos, as outras construções do lote
  foram escritas ao mesmo tempo, um script cada, e revisadas depois.

## Regra de originalidade

As referências são inspiração. Nada de copiar personagens, logotipos, interfaces ou modelos de
terceiros.

## Histórico

A direção toon (contorno de pincel, 3 faixas de cor, brilho de borda) foi aprovada e depois
substituída em 2026-12-10. O código dela (material toon, contorno, céu e água antigos, bonecos
provisórios do Mogu e dos inimigos e a cena `?scene=art`) saiu em 2026-12-11.
