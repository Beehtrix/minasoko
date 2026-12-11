# Pendências e próximos passos

> Atualizado em 2026-12-11, depois do PR #21 (aldeões no PR #20). As fases são as do
> [readme](../readme.md#fases) e de [mecânicas](design/mechanics.md).

## Onde estamos

| Fase | Situação |
|---|---|
| 1. Movimento | ✅ pronta (andar, correr, pular, agachar, pendurar e subir bordas) |
| 2. Personagem | feita, **aguardando aprovação** (Nagi com 11 animações em código e lenço com vento) |
| Troca de assets (retrô realista) | Nagi, terreno, água e os dois primeiros lotes de construções aprovados; **44 itens aguardando aprovação** (abaixo); falta o último item, as carpas do lago |
| 3. Água e Mogu | parcial: água com ondas, raso e fundo, Mogu seguindo, nadando e com prato d'água, microinterações. Faltam montaria, resgate e comando contextual |
| 4 a 8 | não começadas |

Além de Minasoko, Iwane e Homura existem como mapas-rascunho, ligados pelos portões (torii).

## 1. Aprovações pendentes

Nada aqui exige código novo; é olhar e aprovar, ou pedir ajuste. As prévias são geradas com
`npm run assets:build -- <modelo>` (ficam em `docs/previews/`, fora do git) ou vistas no jogo pelo
visualizador (`?scene=viewer&model=<modelo>`).

- **Fase 2:** animações da Nagi e o lenço.
- **Árvores:** pinheiro-negro, cedro (*sugi*), bordo (*momiji*), bambu.
- **Terceiro lote de construções (19):** casa de chá, hospedaria, dojo, celeiro de arroz, casa de
  banho, estábulo, moinho d'água, cabana de pescador, portão de templo, oratório e jizō, quiosque
  do lago, pontes, torre de canto, muralha e torre principal do castelo, casa geminada, loja de
  comerciante, tralha da vila, forno de cerâmica.
- **Mapa principal** repaginado (bairros, caminhos de terra batida, vale plano).
- **Pedras e grama:** rochedos, pedras de campo e da margem, pedrinhas, tufos e capim alto.
- **Pássaros:** corvo, garça-branca, pardal, milhafre.
- **Animais:** cervo, raposa, tanuki, javali.
- **Personagens:** Mogu, ninja Kawauso, soldado Kurozumi, funayūrei, nure-onna, aldeão e aldeã.
- **Documentos em proposta:** [províncias](design/provinces.md) (nomes Iwane e Homura são
  provisórios) e [roteiro da abertura](design/intro-script.md).
- **Direção de arte** segue "em revisão" até os itens acima serem aprovados.

## 2. Pendências técnicas e de limpeza

- **Pontes** estão prontas mas ainda sem lugar no mapa.
- **Testes no Windows:** os que leem `.glb` montam o caminho com `new URL(...).pathname`, que no
  Windows vira `C:\C:\...` e falha (`tests/support/glb.ts`, `nagi-model.test.ts`,
  `forest.test.ts`; usar `fileURLToPath`). Os testes longos de animais e caminhos estouram o limite
  de 5 s quando rodam todos juntos.
- **Backend sem autenticação** (`backend/src/routes/saves.ts`): não expor publicamente antes disso.
- **Save do jogo:** hoje só as configurações vão para o localStorage; o progresso ainda não é salvo.
- **Assets temporários** (Kenney, Quaternius, Mixamo) da tabela de stack: conferir quais ainda
  estão em uso e trocar pelos próprios.
- **Histórico do git reescrito em 2026-12-11** (prévias removidas): clones antigos precisam ser
  clonados de novo.

## 3. Próximos passos

Em ordem, cada um termina com algo jogável.

1. **Fechar a troca de assets:** aprovar o lote pendente e fazer as **carpas do lago**.
2. **Terminar a fase 3 (Água e Mogu):** montaria na água funda, resgate da Nagi (gasta 25% do
   prato; hoje a água funda só a devolve à margem), comando contextual do Mogu (mirar e ele faz a
   ação certa), jato d'água. *Pronta quando atravessar a vila com o Mogu for natural.*
3. **Fase 4, Maré:** ciclo automático de ~6 min com variação por Perlin, sino que controla o nível,
   objetos que boiam, marcas de nível nas paredes.
4. **Fase 5, Combate:** espada curta, combo leve, rolamento, vida em pinceladas, knockback,
   invencibilidade, trava de mira, kunai, boneco de treino.
5. **Fase 6, Furtividade e inimigos:** visão, luz e suspeita dos inimigos (hoje só fazem ronda e
   guarda), reverência do Kawauso, Afogados que se regeneram na água, apagar lanternas, ataque
   furtivo, esconderijos. Aldeões como testemunhas.
6. **Fase 7, Dungeon:** Templo dos Sinos Afundados (chave, porta, puzzle de maré, sapatos
   *mizugumo*, chefe Abade).
7. **Fase 8, Acabamento:** save de progresso, som, menus, otimização dos `.glb` (meshopt/KTX2) e
   deploy estático.

## Em aberto (decisões de design)

- Aldeões: conversa, tecla de interagir; Iwane e Homura ainda não têm aldeões.
- Quem governa Iwane e Homura, e em que ponto da história a Nagi sai de Minasoko
  ([províncias](design/provinces.md#em-aberto-não-precisa-decidir-agora)).
- O Mogu fora da água em Iwane e Homura (o prato seca depressa).
- Povos, yokai, modelos e texturas próprios da terra e do fogo.
- NPCs da Vila das Palafitas ([personagens](design/characters.md)).
