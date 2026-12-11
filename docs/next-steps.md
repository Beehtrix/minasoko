# Pendências e próximos passos

> Atualizado em 2026-12-11, com todas as aprovações de arte e de documentos em dia. As fases são as do
> [readme](../readme.md#fases) e de [mecânicas](design/mechanics.md).

## Onde estamos

| Fase | Situação |
|---|---|
| 1. Movimento | ✅ pronta (andar, correr, pular, agachar, pendurar e subir bordas) |
| 2. Personagem | ✅ aprovada em 2026-12-11 (Nagi com 11 animações em código e lenço com vento) |
| Troca de assets (retrô realista) | tudo aprovado até 2026-12-11; falta o último item, as carpas do lago |
| 3. Água e Mogu | quase pronta: água com ondas, raso e fundo, Mogu seguindo, nadando e com prato d'água, microinterações, resgate na água funda e montaria. Faltam o comando contextual e o jato d'água |
| 4 a 8 | não começadas |

Além de Minasoko, Iwane e Homura existem como mapas-rascunho, ligados pelos portões (torii).

## 1. Aprovações

Tudo o que estava aguardando aprovação foi aprovado em 2026-12-11: a fase 2 (animações da Nagi e o
lenço), as árvores, o terceiro lote de construções (com as pontes), o mapa principal, pedras e
grama, pássaros, animais, Mogu, inimigos e aldeões, os documentos de
[províncias](design/provinces.md) e do [roteiro da abertura](design/intro-script.md) e a
[direção de arte](design/art-direction.md). Modelos novos (as carpas, por exemplo) seguem o mesmo
caminho: prévia gerada com `npm run assets:build -- <modelo>` (em `docs/previews/`, fora do git) ou
vista no visualizador (`?scene=viewer&model=<modelo>`), e aprovação antes de entrar no jogo.

## 2. Pendências técnicas e de limpeza

- **Backend sem autenticação** (`backend/src/routes/saves.ts`): fica como está por decisão de
  2026-12-11. O jogo salva no navegador e não usa o backend; ele serve só para desenvolvimento e
  não deve ser publicado. Contas e ranking ficam para a fase 8.
- **Resgate falho sem custo:** quando o Mogu não pode resgatar, a Nagi volta à margem sem perder
  vida (ainda não há vida). Entra com a fase 5.
- **Carpas em espera:** o script está na branch `feat/carpas`; falta gerar o modelo e a prévia
  no Mac (`npm run assets:build -- carp`) e aprovar.
- **Histórico do git reescrito em 2026-12-11** (prévias removidas): clones antigos precisam ser
  clonados de novo.

## 3. Próximos passos

Em ordem, cada um termina com algo jogável.

1. **Fechar a troca de assets:** fazer as **carpas do lago** (o último item).
2. **Terminar a fase 3 (Água e Mogu):** resgate e montaria feitos. Faltam o comando contextual do
   Mogu (mirar e ele faz a ação certa) e o jato d'água, que pedem alvos no mundo (lanternas,
   alavancas, recipientes). *Pronta quando atravessar a vila com o Mogu for natural.*
3. **Fase 4, Maré:** ciclo automático de ~6 min com variação por Perlin, sino que controla o nível,
   objetos que boiam, marcas de nível nas paredes.
4. **Fase 5, Combate:** espada curta, combo leve, rolamento, vida em pinceladas, knockback,
   invencibilidade, trava de mira, kunai, boneco de treino.
5. **Fase 6, Furtividade e inimigos:** visão, luz e suspeita dos inimigos (hoje só fazem ronda e
   guarda), reverência do Kawauso, Afogados que se regeneram na água, apagar lanternas, ataque
   furtivo, esconderijos. Aldeões como testemunhas.
6. **Fase 7, Dungeon:** Templo dos Sinos Afundados (chave, porta, puzzle de maré, sapatos
   *mizugumo*, chefe Abade).
7. **Fase 8, Acabamento:** save de itens e chaves (o de posição já existe), som, menus, otimização dos `.glb` (meshopt/KTX2) e
   deploy estático.

## Em aberto (decisões de design)

- Aldeões: conversa, tecla de interagir; Iwane e Homura ainda não têm aldeões.
- Quem governa Iwane e Homura, e em que ponto da história a Nagi sai de Minasoko
  ([províncias](design/provinces.md#em-aberto-não-precisa-decidir-agora)).
- O Mogu fora da água em Iwane e Homura (o prato seca depressa).
- Povos, yokai, modelos e texturas próprios da terra e do fogo.
- NPCs da Vila das Palafitas ([personagens](design/characters.md)).
