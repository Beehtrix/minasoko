# Mecânicas

> Status: aprovado (2026-12-10).
> Decidido: Mogu controlado por IA + comandos; furtividade e combate equilibrados; maré mista
> (automática no mundo, controlada nas dungeons); na água funda, o Mogu resgata a Nagi.

## Pilares

1. **A dupla se completa.** Nagi domina terra e telhados; Mogu domina a água. Quase todo obstáculo
   pede os dois.
2. **A água é a regra do mundo.** O nível da água decide por onde dá para passar.
3. **Luz é perigo, sombra é segurança.** As lanternas da direção de arte também são jogo.
4. **Furtividade dá vantagem, combate é viável.** Ser vista não é fim de jogo, mas custa.

## Nagi

**Movimento** (base pronta na fase 1)
- Andar, correr, pular com tolerância de borda (coyote time) e pulo guardado.
- **Novo:** agachar (mais lenta, menos visível e silenciosa), pendurar e subir em bordas,
  deslizar em telhados inclinados.

**Água**
- **Rasa** (até a cintura): anda devagar e faz barulho.
- **Funda:** a Nagi não nada. Ao cair, o Mogu resgata (ver abaixo). Vale para lagos, rios, mar e
  para a zona alagada.
- **Montada no Mogu:** na água funda, a Nagi sobe nas costas dele e o jogador guia os dois.

### Gestos e reações da Nagi

O que ela faz passa pelo corpo dela. Cada gesto tem uma **deixa**, o instante em que o efeito
acontece: a chama acende quando a mão risca, a vida volta quando ela leva o onigiri à boca. Antes do
gesto ela se vira para o alvo. Regras:
- **Nunca perder a ação:** sair andando no meio desfaz o gesto (com fade) e o efeito acontece na hora.
- **Em movimento, montada ou no ar não há gesto de corpo inteiro:** o efeito é imediato. Pegar do
  chão é a exceção: andando, só o braço desce (uma camada somada à passada).
- Um gesto de ação por vez: até a deixa dele, Interagir e Usar esperam (largar não).

| Gatilho | Gesto | Deixa (efeito) |
|---|---|---|
| Interagir numa lanterna apagada | tira a pederneira da bolsa, ergue as mãos à janelinha, risca duas vezes e protege a chama (2,2 s) | 1,05 s: acende (e vira ponto de retorno) |
| Passar por um item no chão, parada ou quase | cócoras, a mão ao chão, guarda na bolsa (1 s) | o item voa até a mão |
| Passar por um item no chão, andando ou correndo | o tronco curva e o braço desce, sem parar | idem |
| Usar onigiri | tira da bolsa, vira o rosto, afasta a máscara, mastiga (2,6 s) | 1,1 s: cura |
| Usar pepino com o Mogu perto | desce à altura dele e estende o pepino (2,1 s) | 1 s: o prato enche e ele pula |
| Um aldeão dá um presente | recebe com as duas mãos, numa leve reverência, e guarda (1,8 s) | 0,62 s: entra no inventário |
| Largar (G) | joga o item de leve, rente ao chão, à frente (1,15 s) | 0,5 s: o item cai no chão |
| Cumprimentar um aldeão, reverência ao Mogu | vira para ele e se curva | — |

**Reações** (o corpo responde ao mundo):

| Gatilho | Reação |
|---|---|
| Ela leva um golpe (qualquer dano) | o tronco recua e os braços se fecham (uma camada por cima do que ela estiver fazendo), a pose para por 0,06 s, a roupa acende num clarão vermelho e a câmera dá um tranco curto |
| A vida acaba | cambaleia e cai de joelhos; a tela escurece depois. Volta ajoelhada diante da lanterna e se levanta quando a tela clareia (andar encurta o levantar) |
| Volta sozinha da água funda, ou desce do Mogu depois de um resgate | tosse, sacode os braços e torce a ponta do lenço (2,7 s; andando, não) |
| Parada ou devagar, com água funda logo à frente (de 0,55 a 1,1 m) | cautela: o peso vai para trás, a cabeça olha a água em vez do Mogu, os braços se recolhem |
| Parada com uma queda de mais de 2 m logo à frente | equilíbrio: os braços abrem e giram, o tronco vai e volta |

**Vida parada** (`player/nagi-idle.ts`, `player/look-target.ts`):
- **À toa:** parada em terra (de pé, fora d'água, sem gesto em curso) por 7 a 14 s, ela faz um gesto
  sozinha, nunca o mesmo duas vezes seguidas: ajeita o lenço, olha o céu com a mão fazendo sombra,
  alonga os braços, confere a katana nas costas ou bate a sandália. Não se mete numa cena com o
  Mogu, e cada gesto dela recomeça a espera à toa dele; quando ela ajeita o lenço com ele perto, ele
  espia, curioso.
- **Fôlego:** correr gasta (14 s de corrida esgotam), pular gasta um pouco, parar devolve (12 s).
  Com mais de um terço gasto e fora da corrida, ela fica ofegante (o peito sobe e desce depressa, por
  cima do que estiver fazendo). Esgotada, ao parar põe as mãos nos joelhos, uma vez até recuperar.
- **Para onde ela olha,** em ordem: o alvo do botão de interagir (o aldeão, a lanterna, o Mogu), um
  inimigo a menos de 14 m, um item no chão a menos de 4 m e, por fim, o Mogu (a menos de 6 m, ou de
  14 m logo depois de algo entre os dois). Só o que estiver no campo de visão dela.

**Locomoção** (só pose e efeito: nada disto muda o controle):

| Situação | O que se vê |
|---|---|
| Virando (o comando aponta para outro lado) | a cabeça vira antes do corpo, metade da curva (até 50°) |
| Girando parada (comando ou o giro de um gesto) | um passinho a cada 45°, o pé de dentro da curva primeiro, alternando |
| Solta o comando trotando | freada de passo: um pé à frente de calcanhar, tronco para trás |
| Solta o comando correndo (acima de 5 m/s) | derrapagem: mais baixa, de lado, braços abertos |
| Inverte o comando correndo | o corpo vira na hora (como sempre) e, enquanto ainda escorrega para trás, empurra o chão para a nova direção |
| Subindo ou descendo rampa e escada | o corpo inclina para a frente subindo e para trás descendo (até 10°); descendo, a cabeça olha o chão |
| Com água acima de 0,25 m | as mãos sobem para fora da água, cotovelos abertos, mais quanto mais funda |
| Empurrando o comando contra uma parede, quase parada | a mão do lado da parede encosta nela (de frente, a direita) |
| Batendo numa parede acima de 4 m/s | um tranco leve no tronco, sem dano |

**Toques de impacto** (`render/foot-fx.ts`; saem dos mesmos eventos dos sons dos passos):

| Gatilho | Efeito |
|---|---|
| Pouso no seco | anel de poeira em volta dos pés, maior com a força do pouso |
| Correndo forte | um pouco de poeira a cada passo |
| Rolando, derrapando, empurrando o chão ao inverter | rastro de poeira atrás dos pés (na água, de gotas) |
| Passo na água, entrar na água | respingo no pé do passo e, no raso, um anel |
| Pouso na água | respingo grande e anel |
| Parada ou andando no raso | ondinhas saindo das pernas, mais seguidas andando |

A poeira tem uma cor só (terra clara), em qualquer chão. Na qualidade gráfica baixa sai metade das
partículas.

**Câmera em movimento** (`player/camera-rig.ts`): correndo, o campo de visão abre até 6° além do das
configurações (de volta ao parar); nas curvas a câmera inclina até 1,5° para dentro; no pouso forte a
mira desce até 12 cm e volta como mola. Com "reduzir movimento", nada disso (nem o tranco do golpe).

Com "reduzir movimento" ligado no sistema, a câmera não treme e a queda é mais curta. A sonda da
beira (`player/edge-sense.ts`) desce um raio no chão à frente dos pés: ponte e deque contam como
chão.

Os gestos são poses-chave em código (`player/nagi-clips.ts`, com as deixas em `STAND_CUES`); os pés
ficam plantados, e os quadris descem e recuam sozinhos conforme as pernas dobram. No painel de
debug (tecla `` ` ``), a pasta "Nagi" toca cada um.

## Mogu

**Controle: IA + comandos**
- Segue a Nagi sozinho, a uma distância curta, contornando obstáculos e evitando a luz.
- **Um botão de comando contextual:** o jogador mira um ponto (alavanca, item, lanterna, água) e
  o Mogu vai e faz a ação certa. Sem menus.
- Na água funda, a Nagi monta e o jogador passa a guiar os dois.
- Ele se comunica só por gestos e sons (aponta, puxa a manga, se encolhe): são as dicas do jogo.

**Prato d'água (0 a 100%)**
| Situação | Efeito no prato |
|---|---|
| Dentro d'água | enche rápido (+20%/s) |
| Terra seca | esvazia devagar (cerca de 50 s de cheio a vazio) |
| Resgatar a Nagi | gasta 25% |
| Jato d'água (apagar lanterna, empurrar) | gasta 30% |
| Reverência de cortesia (à Nagi) | derrama 25% |
| Reverência funda (aos Kawauso) | derrama tudo (vai a 0%) |

Com o prato vazio, o Mogu fica lento e sem habilidades até voltar para a água.

**Resgate:** se a Nagi cai em água funda e o Mogu está perto e tem pelo menos 25% de prato, ele
mergulha e a traz à tona. Se não, ela volta à última borda segura e perde vida.

**Como está no jogo** (`companion/ride.ts`):
- Resgate com o Mogu a até 16 m, em cena, e prato ≥ 25%: ele mergulha, aparece debaixo dela e a
  sobe para as costas em 1 s, gastando 25% do prato (na água ele enche de novo depressa). A Nagi
  agradece ("Obrigada, Mogu.") e ele responde com a voz. Sem resgate, ela volta à última borda
  seca; a perda de vida entra com a vida, na fase 5.
- Montada: a Nagi vai sentada no casco; os comandos de movimento guiam os dois a 3 m/s (4,4 m/s
  correndo). Montado ele boia mais alto, com o casco fora d'água, e só vai onde a água tem pelo
  menos 0,9 m: nos riachos rasos e na beira ele para.
- Descer: empurrando contra a margem por 0,3 s, ou pulando perto do seco; ela desce até 3,2 m à
  frente, no seco ou no raso (até 0,45 m de água). Se ele encalhar sem seco à frente, ela desce
  ao lado dele.
- Subir por vontade: Interagir com ele nadando a até 2,2 m, ela na margem ou no raso (sem gastar
  o prato). Tem prioridade sobre a reverência e o chamado.
- **Qual interação vale:** quando há mais de uma ao alcance (subir no Mogu, acender, dar,
  cumprimentar), vale a mais perto dela; o que está atrás conta 1,5 m mais longe. A reverência só
  entra quando não há outra. O aviso ("E · Cumprimentar") mostra a escolhida.
- Montada, o jogo salva o seco ao lado do Mogu (se houver), e não o lugar onde ela subiu.
- Microinterações na montaria: quando ela sobe, ele afunda um pouco com o peso (e, subindo por
  vontade, solta o "entendi"); quando ela desce, vira para ela e acena com a cabeça. Nadando com ela,
  a cada 6 a 10 s ele olha por cima do ombro por um instante; nas curvas ela se segura no casco (o
  tronco inclina para dentro, a mão de fora agarra); correndo, a frente dele levanta uma ondinha.

**Comando, jato e luz, como estão no jogo** (`companion/mogu-command.ts`, `world/lanterns.ts`):
- Tecla própria, **Comando do Mogu** (F; RT no controle). O alvo é o que está à frente da câmera, a
  até 14 m da Nagi, num cone de 40° para cada lado; um losango cor de caqui flutua em cima dele.
  Lanterna acesa vem primeiro; senão, a primeira água com 0,5 m ou mais na linha da câmera.
- Lanterna acesa: ele vai até 3,2 m dela, enche o peito e solta o **jato d'água** pela boca (gasta
  30% do prato); a lanterna apaga com um chiado. Montado, ele atira de onde está, se já estiver
  perto. Com menos de 30% no prato ele cobre a cabeça e não atira. Água: ele vai encher o prato.
  Sem alvo: inclina a cabeça, sem entender.
- As lanternas de pedra (tōrō) começam acesas: papel das janelinhas claro, halo quente e a chama
  dentro. Perto de uma apagada (1,9 m), Interagir faz a Nagi acendê-la de novo.
- O Mogu **evita a luz**: seguindo a Nagi, ele contorna os círculos de 2,5 m das lanternas acesas
  (com folga de 1,5 m) e sai de dentro deles; com ela parada na luz, ele espera na borda.
- Na **água rasa** a Nagi anda mais devagar: a partir de 0,25 m, até a metade da velocidade com a
  água no peito (1,1 m).
- Depois entraram o jato empurrando inimigos para a água (fase 5), as lanternas de papel
  penduradas (fase 6) e a reverência despejando água na balança do templo (fase 7, abaixo).

**Reverência**
- **Fraqueza:** os Kawauso se curvam para o Mogu, ele se curva de volta e derrama a água. A Nagi
  pode interromper atacando o Kawauso durante a reverência (janela curta).
- **Puzzle:** a reverência perto da balança do templo (até 2,5 m do recipiente) despeja o que sai
  do prato no recipiente (`Mogu.onSpill` → `MapFeature.moguSpill`): a reverência comum despeja
  25% de um prato, a funda o prato inteiro. Cada despejo baixa um pouco o travessão; cheio, a
  comporta sobe ([Dungeon](#dungeon-templo-dos-sinos-afundados)). O jato e o resgate não contam.

### Microinterações com a Nagi

Pequenas cenas entre os dois durante a exploração. A Nagi fala (legenda de pincel na base da tela,
que pode ser desligada em Configurações → Acessibilidade e texto); o Mogu responde com gestos e sons. Uma por vez,
com pelo menos 6 s de silêncio entre elas, e só com ele a menos de 12 m.

| Gatilho | Mogu | Nagi |
|---|---|---|
| Parados, perto um do outro | olha para ela | vira a cabeça para ele, de vez em quando |
| À toa por 8 a 15 s | inclina a cabeça, ajeita o prato ou espia o lenço | às vezes comenta |
| Prato abaixo de 20% | cobre a cabeça | "Seu prato… vamos achar água." |
| Prato cheio de novo | pulinhos | "Melhor assim?" |
| Ela com água pela cintura | pulinhos, achando graça | "Não ria. Eu chego lá." |
| A água funda a devolve à margem | puxa a manga, aflito | "…Obrigada por não comentar." |
| Inimigo a menos de 14 m | **aponta** para ele | "Eu vi." |
| Golpe dela a menos de 3 m | encolhe (reflexo, sem fala) | — |
| Ele ficou para trás e reapareceu | aceno de desculpa | "Aí está você." |
| Chegada a uma província | olha em volta | comenta o lugar (água, terra, fogo) |
| **Interagir, parada, a até 2,5 m** | curva-se de volta e derrama 25% do prato | reverência |
| **Interagir, mais longe** | responde e vem correndo | "Mogu!" e um assobio |
| Ela leva um golpe | voz aflita, vem correndo e puxa a manga | "Tô bem." |
| A vida dela acaba | tapa os olhos, aflito (antes de a tela escurecer) | — |
| Ela se levanta diante da lanterna | pulinhos, contente | "De volta." |
| Ela olha o céu, alonga, sacode a água, bate a sandália, ajeita o lenço | **imita** meio segundo depois (olha o céu, alonga, se sacode, bate o pé, espia o lenço) | — |
| Ela sem fôlego, mãos nos joelhos | vem e abana ela com as duas mãos | "Obrigada… já passa." |
| Ela come o onigiri perto | inclina a cabeça, curioso | às vezes: "Depois tem pepino pra você." |
| O giro ou o mergulho dela a menos de 4 m | encolhe e pula para trás | — |
| Ela hesita diante da água funda por 1,5 s (ele com prato ≥ 25%) | entra na água logo à frente dela, para ao alcance e acena: o aviso "Subir no Mogu" aparece | "…Tá bom. Eu subo." |
| Ela na beira de uma queda | puxa a manga para trás, aflito | "Eu sei, eu sei." |
| **Dica:** um item no chão a até 9 m que ela não viu (atrás dela, ou a mais de 5 m) | aponta para ele, com a voz de "achei" (uma vez por item; entre duas dicas, 25 s) | às vezes: "O que é isso aí?" |
| **Dica:** uma lanterna apagada a até 10 m (o ponto de retorno dela) | aponta, curioso (uma vez por lanterna; entre duas, 60 s) | às vezes: "Dá pra acender aquela." |
| Prato secando, com água conhecida por perto | cobre a cabeça e, antes de ir encher, aponta para a água | — |

Cada fala tem duas ou três variações e nunca se repete em seguida. Prioridade quando duas coisas
acontecem juntas: resgate, perigo, prato, reencontro, o resto. O apontar é a semente do sistema de
dicas: tudo o que o Mogu souber antes da Nagi chega ao jogador por esse gesto.

## Conversas

A legenda de pincel é para o que acontece andando: uma fala solta, sem parar o jogo. Para uma
**conversa** de verdade (alguém com nome, uma escolha, uma cena entre a Nagi e o Mogu) há a caixa de
diálogo (`frontend/src/dialogue/` e `frontend/src/ui/dialogue-box.ts`):

- **Na tela:** um retrato em busto de cada lado, saindo da borda de baixo. Quem fala fica aceso e
  quem escuta, apagado e um pouco recuado. A caixa é de papel washi, com o nome de quem fala numa
  faixa de tinta e o selo vermelho com o kanji dele, do lado dele. As letras entram aos poucos, com
  um toque de voz sintetizado a cada poucas letras (madeira seca para a Nagi). A pontuação segura um
  pouco: a vírgula respira e o ponto para.
- **Ações entre colchetes:** "[cruza os braços]" num papelzinho ao lado do retrato. O Mogu nunca
  fala: as falas dele são só a ação, na caixa ("[inclina a cabeça]"), junto com o gesto de verdade
  no mundo e o som dele.
- **Escolhas:** tiras de papel acima da caixa, à direita; a destacada vira pincelada de tinta. Uma
  escolha pode deixar uma marca ("tsubame:desconfia") que vai no save e muda conversas depois.
- **O que o mundo diz:** as conversas também perguntam pelo jogo, na hora em que começam
  (`WORLD_FACTS` em `dialogue/flags.ts`): a chave fora do porão (`@chave`), o portão do templo aberto
  (`@templo`), os sapatos (`@mizugumo`), o Abade vencido (`@abade`) e a maré parada na baixa ou na
  alta (`@mare-baixa`, `@mare-alta`). Isso não vai no save: é lido de novo a cada conversa.
- **Controle:** Enter, Espaço, a tecla de interagir, o clique, o A ou o Y continuam. Com a fala
  ainda saindo, o primeiro toque mostra ela inteira. Segurar acelera as letras. Na escolha valem
  ↑ ↓ (ou W S, a roda e o direcional) e os números escolhem direto. Esc, a tecla de pausa e o Start
  pausam, e a conversa volta de onde estava.
- **Histórico:** L (ou o X do controle) abre um rolo de papel com as últimas 80 falas da sessão,
  de todas as conversas, com as escolhas dela marcadas. A conversa espera enquanto ele está aberto;
  ↑ ↓ e a roda rolam, e L, Enter, Backspace ou B fecham.
- **Quem conversa:** quem tem nome e fala tem uma conversa no posto (`talk` em
  `villager-plan.ts`). Perto dele, o botão de interagir vira "Conversar", no lugar de cumprimentar
  ou dar item. Durante a conversa ele para o que faz e fica de frente para ela.
- **No mundo:** a Nagi para e vira para quem fala com ela. A câmera chega perto, por cima do ombro
  dela, e enquadra os dois acima da caixa. Os aldeões seguem a vida em volta; a maré, as missões, o
  vínculo com o Mogu e o salvamento automático esperam o fim da conversa.
- **Configurações → Acessibilidade e texto:** velocidade do texto (lenta, normal, rápida, instantânea) e avançar as
  falas sozinho. As escolhas sempre esperam.

Os retratos são renderizados no Blender a partir dos modelos, com uma expressão por fala (neutra,
feliz, séria, surpresa, triste). Enquanto um retrato não existe, aparece uma silhueta de nanquim com
o kanji do nome (`tools/blender/build-portrait.py`; ver o [readme](../../readme.md)).

A primeira conversa de verdade é a da **Tsubame**, a mensageira, que anda pela praça do poço da vila
de Minasoko: no primeiro encontro ela se apresenta, conta que os Kawauso perguntam pela dupla e,
se a Nagi quiser ouvir, o boato do templo dos sinos e dos sapatos *mizugumo*. A Nagi pode
desconfiar dela ("E o que você contou a eles?"), e isso muda o tom dos encontros seguintes. Depois
do Abade, ela deixa escapar o que não devia saber (e o nome da Nagi, que ninguém lhe disse).

A gente da Vila das Palafitas espera por ela em Minasoko, cada um com modelo, retratos e conversa:
- **Ume, a barqueira velha**, na Beira do Alagado, ao pé do sino da maré: diz como a maré está agora
  (o banco seco na baixa, o porão afundado na alta), onde ficam o porão e o portão do templo, e o
  que espera lá dentro; depois do Abade, que os sinos calaram e que, com cais de novo, leva a Nagi
  aonde ela quiser.
- **Shio, a mergulhadora *ama***, na praia dos pescadores: o mundo debaixo d'água, o que a maré
  devolve, o fôlego (com os *mizugumo*, ela repara nos sapatos) e o pátio dos afogados do templo.
- **Masu, o carpinteiro de palafitas**, na oficina fora do portão da vila: rabugento e caprichoso;
  quer madeira do templo afundado (marca `masu:madeira`, para uma missão que ainda virá).

Há também uma conversa de teste com o Mogu no painel de desenvolvimento (pasta "Conversa"), que
abre qualquer conversa.

## Maré

- **Mundo aberto:** ciclo automático de 6 minutos (`tideConfig` em `data/config.ts`): 75 s parada
  na baixa (−1,05 m), 105 s subindo, 75 s parada na alta (+0,8 m), 105 s descendo. Perlin 1D mexe
  ±0,08 m no nível e ±10% no ritmo, para não parecer relógio. Só o mar tem maré (`tidal` na água do
  mapa): lago, nascente e riacho ficam no nível de sempre. A maré corre até na tela de início e vai
  no save. Na virada (chegou à baixa ou à alta), o sino do templo toca.
- **Sino da maré** (`world/tide-bells.ts`, no alto da Beira do Alagado): "Tocar o sino" (Interagir)
  faz a Nagi puxar a corda do badalo; ele bate no sino e a maré corre para a próxima virada
  (subindo ou na baixa → alta; descendo ou na alta → baixa) em 20 s, segura 45 s e o ciclo segue
  dali. Correndo, o sino não muda nada. É o primeiro passo do controle da maré da dungeon.
- **O caminho da maré baixa** (`world/tide-flats.ts`): do pé do sino sai um banco de areia (topo em
  −0,85 m: dá pé só com a maré até ~+0,2 m) até a ilhota do porão afundado, entre dois canais e
  cercada por um fosso (−2,5 m). Na primeira vez que o banco aparece seco, a Nagi comenta ("A água
  baixou… tem um caminho de areia até a ilhota.", marca `nagi:banco`). São 14 destroços; dois
  boiam nos fossos do segundo banco e do templo, marcando o caminho até a porta. O som do mar sai de
  três pontos ao longo da beira, que acompanham a linha d'água da maré. Na
  baixa o banco fica seco e os canais com água dos lados; no mar médio, raso; na alta, com 1,2 m,
  fundo demais para ela (a água a devolve à beira). O fosso não dá pé nem na baixa.
- **Porão afundado** (`sunken-cellar`, `world/tide-chest.ts`): na ilhota, de porta para o banco,
  um patamar de pedra leva à porta e a escada desce a um piso em −0,8 m (o chão em volta da planta é
  cavado: `cellarPit`). Na alta, a sala fica funda. No fundo, sobre um altar, o baú: "Abrir o baú"
  (Interagir) só funciona com a água a menos de 20 cm acima da base dele (mar abaixo de −0,4 m, da
  metade da vazante até a metade da enchente); mais cheio, ela tenta e "a tampa não cede debaixo
  d'água". Dentro, a **chave do templo** (item-chave da fase 7). Aberto, fica aberto (no save, junto
  dos itens pegos).
- **Marcas:** as estacas de maré (`tide-post`, com a base no mar médio: os riscos valem para a maré
  de verdade) ficam na ponta do píer do Alagado, na casa de barcos e ao lado do patamar do porão; nas construções, tudo
  abaixo da máxima fica escuro de molhado, com lodo e uma linha mais escura na máxima
  (`render/tide-marks.ts`). O chão entre as marés é areia escura e lodo; no mapa do menu, é margem.
- **O que boia** (`world/floaters.ts`, peças do `flotsam`): barris, caixotes, tábuas, bóias e uma
  jangadinha sobem e descem com a maré e a onda (a mesma `heightAt` do shader), derivam devagar numa
  corrente de Perlin presa a cada um e assentam no lodo, meio tortos, quando a água baixa. Dá para
  subir na jangada.
- **Quem mora na água acompanha:** a profundidade (`waterDepth`) é a da maré de agora para a Nagi,
  o Mogu, a montaria, os inimigos e os sons. Rotas de quem anda e poleiros das garças nascem com a
  alta (a água nunca chega neles); os funayūrei e as nure-onna que a baixa deixa no seco ficam
  expostos (sem se refazer). O Mogu indo encher o prato reconfere se a água ainda está lá.
- **Dungeons:** o jogador controla o nível com sinos e comportas (abaixo, em
  [Dungeon](#dungeon-templo-dos-sinos-afundados)).
- **Técnico:** `world/tide.ts` (o relógio) passa o nível ao `WorldLevel.setTide`, que move a malha
  do mar (`uTide` no shader, a mesma conta no `heightAt`) e a profundidade. A máscara do mar é medida
  na alta a partir do sul, então buracos de dentro do mapa não enchem. Debug: pasta "Maré" (fase,
  ponto do ciclo, velocidade, ir para a baixa ou a alta, tocar o sino) e `?tide=low|high|0..1` na URL.

## Dungeon: Templo dos Sinos Afundados

Feito na fase 7 (o mapa em `world/maps/temple.ts`; os mecanismos em `world/temple-doors.ts` e
`world/temple-mechanisms.ts`; o chefe em `enemies/abbot.ts`, `enemies/boss-director.ts` e
`enemies/abbot-feature.ts`; os sapatos em `player/mizugumo.ts`).

**O caminho, do começo ao fim**
1. **A chave:** no baú do porão afundado, que só abre na maré baixa ([Maré](#maré)).
2. **O portão:** a leste da ilhota do porão, um segundo banco de areia (seco só perto da baixa)
   leva à ilhota do templo, com o portão afundado (`temple-door`). Sem a chave, "Está trancada.";
   com ela, a Nagi gira a chave, as folhas abrem para dentro, a fechadura cai e a porta fica aberta
   para sempre (registro `minasoko/templo/porta`, no save). A chave fica com ela. Atravessar a
   porta leva ao mapa do templo, como os torii levam às outras províncias.
3. **O templo** é um mapa próprio, fechado numa bacia de rocha (paredões de 15 m), na penumbra
   azul-esverdeada. As salas, do sul para o norte:
   - **Átrio:** a lanterna de pedra (ponto de retorno) e o **sino do átrio**, que alterna a água do
     pátio entre a baixa e a alta.
   - **Pátio alagado:** na baixa, a passarela submersa (um palmo d'água) leva à ala oeste; o resto é
     fundo. Na alta, os destroços boiam na altura do cais e fazem a ponte até a sacada da câmara.
   - **Sala do recipiente** (ala oeste): o Mogu se curva na balança e despeja o prato no recipiente;
     cheio, o travessão desce, a **comporta** sobe e o claustro de baixo escoa, abrindo o caminho do
     átrio até o cais.
   - **Câmara dos sapatos** (ala leste, pela sacada): o baú com os *mizugumo*, guardado por Afogados
     postos à mão. Ao abrir, a Nagi fala dos sapatos do clã.
   - **Lago do claustro:** água funda e parada, atravessada correndo de coluna em coluna com os
     sapatos. A água do templo não é do Mogu: ali ele não a leva nas costas (`WaterBody.noRide`).
   - **Salão dos Sinos:** a arena do Abade. Antes dele, outra lanterna.
4. **O Abade** (abaixo). Vencido, deixa um selo de tinta, e os escombros da passagem leste do
   salão caem: o atalho de volta.

**Os objetivos** (`story/objectives.ts`): entre o santuário e Iwane, "Achar a chave do templo no
porão afundado", "Abrir o portão do templo afundado", "Recuperar os sapatos *mizugumo*" e "Enfrentar
o Abade no Salão dos Sinos". Cumprem-se pelo que acontece (ter o item, a porta aberta, o chefe
vencido: `Objective.done`), não pela chegada; o ponto deles só orienta a faixa de rumo e o mapa.

### Águas controladas

Uma água com `control` (`WaterBody.control: { id, min, max, start }`) sobe e desce por pedido, fora
da maré: o `WaterLevels` do mapa (`world/water-levels.ts`) corre até o nível pedido com a mesma curva
suave da maré, e o `WorldLevel.setWaterLevel` move a malha dela e a profundidade de todos (Nagi,
Mogu, inimigos, sons). O alcance é medido no `max`. Os pedidos vão no save (`waters`, por
`mapa/id`), também os dos mapas de onde ela saiu. No templo: `patio` (o sino do átrio), `claustro-baixo`
(a comporta) e `salao` (o chefe e os sinos laterais); o `lago` é fixo.

### Mecanismos

Declarados no mapa (`MapDefinition.mechanisms`, tipos em `world/mechanism-defs.ts`), cada um preso à
sua peça pelo `tag`. O estado que dura vai no registro de itens pegos (`${mapa}/${tag}`).
- **Sino de comporta** (`sunken-bell`): "Tocar o sino"; a Nagi bate o tronco, o sino balança e a água
  vai ao próximo nível do ciclo. Não toca de novo com a água correndo nem com o sino balançando.
- **Balança** (`sluice-balance`): a reverência do Mogu perto do recipiente soma o que ele derramou
  (veja [Reverência](#mogu)); cada despejo baixa um pouco o travessão e a Nagi comenta; cheio, abre a
  comporta e manda a água para o nível dela.
- **Comporta** (`sluice-gate`): a tábua sobe 2,6 m em 2 s; o colisor dela sai no fim da subida.
- **Baú** (`temple-chest`): como o do porão, com um item, a fala da Nagi e, se for o caso, só com a
  água baixa.
- **Portas** (`Gate.kind: 'door'`, `Gate.lock`): uma porta trancada barra a passagem (colisor no vão
  e `MapFeature.gateOpen`) até abrir com o item.

Técnico: as coisas próprias de um mapa são `MapFeature`s (`world/map-features.ts`, registradas em
`world/game-features.ts`), com ganchos que o main chama (montar, interagir, passo, quadro, reverência
e jato do Mogu, portões, jogo novo, debug). Debug: pasta "Templo" (níveis das águas, dar a chave e os
sapatos, abrir as portas, resetar os mecanismos) e `?map=templo` na URL.

### Sapatos *mizugumo*

- **Passivos:** com eles no inventário, a água sob os pés (a partir de 0,25 m) vira chão. Os pés
  afundam 12 cm (as boias cedem com o peso): os passos chapinham e fazem ondinha, sem a lentidão do
  raso. Funcionam em todos os mapas.
- **Fôlego:** 4,7 s (o maior trecho fundo do lago do claustro leva 3,7 s no trote), gastos só sobre água mais funda que 1,1 m (onde ela não dá pé) e também no ar de
  um pulo sobre ela; volta cheio em 2 s pisando em chão de verdade (terra, pedra, coluna, destroço,
  jangada). Um anel fino ao lado da tigelinha do prato (蜘) mostra quanto resta e pisca abaixo de
  25%.
- **Acabou:** ela afunda, e vale o de sempre (o Mogu a busca, ou a água a devolve à margem). A água só
  volta a segurá-la depois que ela pisa no seco.
- Enquanto anda na água, ela não hesita na beira nem recua dela, e o Mogu não oferece as costas. Na
  primeira vez sobre a água funda ela comenta ("…Eu tô andando na água.") e o Mogu dá pulinhos.
- Técnico: o `PlayerController` ganhou um chão de água (`waterFloor`, `onWater`), sem colisor (o
  projeto não tem grupos de colisão: um colisor de verdade pegaria a câmera e os inimigos); o
  `DeepWaterGuard` não age enquanto ela está na água. Números em `mizugumoConfig`; debug: pasta
  "Mizugumo".

### O Abade

Monge do templo que ficou quando a água subiu e foi transformado pelo rio: manto encharcado e rasgado,
algas, pele cinza-azulada, o sino de bronze rachado nas costas e o cajado *shakujō*. Acorda quando a
Nagi entra no salão (a menos de 10 m): levanta-se do estrado, a barra em pinceladas aparece na base da
tela ("Abade do Templo Afundado") e, 3,2 s depois, a luta vale. 180 de vida (cada fase pensada para 60–90 s); cada fase segura o
dano no limite dela até virar.
- **Fase 1 (água no tornozelo):** varrida do cajado (dano 2, rola-se por baixo), estocada com avanço
  (dano 2) e, a cada três golpes, o **sino no chão**: salta até 8 m onde ela estava, bate (dano 3 em
  2,2 m) e solta uma onda baixa em anel (dano 2), que se pula ou atravessa rolando. Depois fica
  2,4 s preso: a janela de castigo. **Guarda:** depois de 2 ou 3 golpes seguidos dela (menos de 1 s
  entre um e outro), ele atravessa o cajado e apara por 0,7 s; aparou, contra-ataca com uma varrida
  curta (0,5 s de aviso, dano 2), e a recuperação dela é a brecha. Não guarda na janela do salto.
  **A guarda dela:** a varrida, a estocada e o contra-ataque se aparam e se bloqueiam; aparado, ele
  cambaleia 1,2 s (o golpe dela vale o castigo). O sino no chão, a onda e o emergir são área: só a
  esquiva perfeita (ou sair do caminho).
- **Fase 2 (a partir de 60% da vida):** toca o sino das costas, o salão enche até a cintura, dois funayūrei
  aparecem e um véu d'água o protege de tudo. Cada um dos três **sinos laterais** que a Nagi toca
  baixa a água um degrau; com os três, a água escoa, o véu cai e ele fica 7 s de joelhos levando dano
  dobrado. Se a janela passar com vida sobrando, ele se levanta e enche o salão de novo.
- **Fase 3 (a partir de 30% da vida):** quebra o selo de bronze do piso e o salão fica fundo de vez. A Nagi
  luta sobre a água com os *mizugumo*, recarregando nos tocos de coluna. Ele afunda, segue a Nagi por
  baixo (bolhas e uma marca na água), emerge (0,9 s de aviso) com um golpe em área (dano 3) e fica 3,4 s exposto; o
  jato do Mogu nele exposto o faz cambalear 2,4 s, com dano dobrado.
- **Imune** ao ataque furtivo, ao dardo de sono e aos empurrões.
- **Derrota:** ajoelha, o sino racha de vez e ele se desfaz em luz do rio. Fica no registro
  (`templo/abade`, salvo na hora), a água volta ao tornozelo, os escombros da passagem leste caem e um
  selo de tinta flutua no meio do salão (+1 pincelada). "Descanse, abade. O rio já pode levá-lo."
  2,5 s depois, um pergaminho marca o fim do capítulo (tempo jogado e o que foi achado) e o jogo
  segue ("Continuar explorando").
- **Se a Nagi cair**, ela volta à lanterna de antes do salão e a luta recomeça inteira (vida cheia,
  água baixa, sinos e selo de volta). Sair do mapa também. Vencido, ele não volta.
- Técnico: o corpo e os golpes em `enemies/abbot.ts` (cápsulas com aviso, como os inimigos), as fases
  em `enemies/boss-director.ts`, a ligação com o mapa, a barra (`ui/boss-bar.ts`), os sinos, o selo e
  o escombro em `enemies/abbot-feature.ts`. Os funayūrei da fase 2 entram pelo `Enemies.spawn`.
  Números em `abbotConfig`; debug: pasta "Abade" (fase, vida, invencível, reiniciar, vencer).

## Furtividade

Feito (`world/stealth.ts`, `enemies/enemy-senses.ts`, `enemies/enemy-brain.ts`; números em
`stealthConfig` e `enemyAiConfig`).

- **Visibilidade da Nagi** (0 a 1) = luz × postura × movimento × água.
  - **Luz:** os círculos das lanternas acesas, a lanterna de papel na mão e a luz do dia ou da noite
    do mapa.
  - **Postura e movimento:** agachada ×0,4; parada ×0,7; andando ×1; correndo (acima de 4,5 m/s)
    ×1,5. Dentro d'água, ×0,8.
  - **Escondida** (ninguém vê): agachada no capim alto, ou com algo sólido logo acima da cabeça
    (debaixo de um deque, de um beiral baixo).
- **Ruído:** cada som da Nagi tem um raio. Passo agachado 0,8 m, andando 3 m, correndo 6,5 m; pouso
  de 4 a 9 m; golpe 6 m; acerto 10 m; kunai batendo 10 m. Água rasa faz mais barulho; capim alto,
  menos (×0,6).
- **Percepção dos inimigos:** cone de visão com raio do Rapier (paredes tapam; os corpos dos
  inimigos e o da Nagi, não), mais o ouvido.

  | Tipo | Vê | Ouve | Em alerta |
  |---|---|---|---|
  | Soldado Kurozumi | ±45°, 14 m | pouco (×0,7, o capacete) | avança firme e mantém ~2 m (o alcance da lança); vira devagar; chama os soldados a até 18 m |
  | Kawauso | ±60°, 16 m | bem (×1,3) | corre, rodeia pelo lado, ataca e salta para trás; dois cercam por lados opostos |
  | Funayūrei | ±50°, 12 m, só com a Nagi perto da água ou nela | ×1 | não sai da água funda: segue pela beira de dentro e joga água de longe |
  | Nure-onna | sente quem chega a 8 m, até por trás | ×1 | não sai do lugar |

- **O ciclo** (o mesmo para todos):

  | Estado | O que faz | Como sai |
  |---|---|---|
  | Ronda | a ronda de sempre, a cabeça varrendo | a suspeita passa de 0,5 → suspeita |
  | Suspeita (marca laranja) | para, vira e vai olhar o ponto devagar | a suspeita chega a 1 → alerta; ~4 s de calma → volta |
  | Alerta (marca vermelha) | persegue pelo caminho livre, guarda a distância de luta, rodeia e pede vez para atacar; avisa os vizinhos com linha de visão | perde a Nagi de vista por ~3 s → busca |
  | Busca | vai ao último ponto onde a viu e confere 2 ou 3 pontos perto | ~10 s sem achar → volta; a vê de novo → alerta |
  | Volta | retoma a ronda; por 60 s a suspeita sobe mais depressa (×1,5) | chega à ronda → ronda |

  - A suspeita sobe com a visibilidade, mais depressa de perto, e desce devagar.
  - **Reações:** apanhar põe em alerta na hora, virado para quem bateu (uma kunai vinda do escuro
    manda procurar de onde ela veio). Um companheiro desmaiado à vista, uma lanterna que se apaga
    perto, o empurrão do jato do Mogu e os ruídos dão suspeita no ponto. Ruído sozinho não leva ao
    alerta.
  - **Desistir:** com a Nagi a mais de 40 m do posto, ele volta.
  - **Turno de ataque:** no máximo dois atacando ao mesmo tempo no mapa; os outros esperam na
    distância.
- **Ataque furtivo:** golpe de espada por trás (mais de 110° da frente dele), com ele fora do
  alerta, derruba de uma vez. Por trás na recuperação de um ataque dele, o golpe tira o dobro.
- **Lanternas:** apagar com o jato do Mogu, ou cortar a corda (golpe ou kunai): a lanterna de papel
  cai e apaga. Uma lanterna cortada não reacende, e nenhum aldeão tenta.
  - **Onde ficam as penduradas:** 17 lanternas de papel em postes, nos portões, nas torres e nas
    rondas dos kawauso. Minasoko tem 9, Iwane 5 e Homura 3 (`village-layout.ts`, `paperLantern` e
    `gateLanterns`).
  - **O corte:** o barril é um nó à parte do modelo (`paper-lantern_barrel`). Cortada a corda, ele
    some do poste e uma cópia dele cai, rola e apaga; no poste ficam o braço, o gancho e o cordão.
- **Marcas acima da cabeça** (`ui/enemy-marks.ts`): a vida em traços de pincel vermelhos, um traço
  a cada 2 pontos, quando ele apanha (somem 3 s depois) ou está na trava de mira; o "!" de pincel
  da suspeita, laranja enchendo, vermelho no alerta; um brilho vermelho no rosto no aviso do ataque.
  Nada aparece além de 25 m. O tamanho acompanha a distância (sem encolher como a perspectiva) e a
  altura da tela; os números em `enemyMarksConfig`.
- **Kawauso e o Mogu (reverência):** um kawauso que vê o Mogu a até 6 m, fora do alerta, se curva;
  o Mogu se curva de volta e derrama o prato inteiro. Bater no kawauso interrompe. Uma vez a cada
  90 s.
- **Ferramentas** (na barra, usadas com R; o arco comum é `combat/lob.ts`):
  - **Pedrinha** (`combat/pebble.ts`): voa em arco até 15 m, no alvo travado ou 12 m à frente. Onde
    bate faz um ruído forte (14 m): quem ouve desconfia e vai olhar ali. Não machuca; batendo num
    corpo, quica e o ruído é aos pés dele. Na água, faz um respingo e um "ploc" no lugar do estalo.
  - **Bomba de fumaça** (`combat/smoke-bomb.ts`, `world/smoke.ts`, `render/smoke-fx.ts`):
    - **Onde estoura:** onde cai, ou aos pés dela se o alvo travado está a menos de 2 m.
    - **A nuvem:** chega a 4 m de raio em ~0,7 s e dura 8 s. Nos últimos 2,5 s afina e encolhe.
    - **O efeito:** nenhuma linha de visão atravessa a nuvem, nem de dentro para fora; só passa por
      cima, de uma torre, por exemplo. Dentro dela a Nagi fica escondida, em pé ou agachada, e quem
      estava em alerta e a perde de vista passa à busca. Ela começa a valer 0,2 s depois do estouro.
      Dentro dela, quem chega perto não a sente pelo toque (que fora dela vale a 1 m): só esbarrando,
      a menos de 0,5 m.
    - **Limite:** no máximo 4 nuvens.
  - **Makibishi** (`combat/caltrops.ts`): espalhados num círculo de 1,5 m a ~2 m à frente (gesto
    por baixo). Com a trava de mira ela se vira para o alvo, mas eles caem à frente dela, no caminho
    dele, nunca em cima dele. Quem anda a pé por cima toma 1 de dano uma vez por mancha, fica a 35% da velocidade
    por 4 s e solta um ruído de dor (8 m). Somem em 60 s.
  - **Dardo de sono** (`combat/sleep-dart.ts`): voo reto a 40 m/s, sem barulho, no alvo travado ou
    com a ajuda de mira da kunai (gesto da zarabatana à boca).
    - **Fora do alerta:** o alvo dorme 45 s, caído, sem alarme; acorda com a vida que tinha (o sono
      não cura, ao contrário do desmaio).
    - **Em alerta:** só fica tonto, a 50% da velocidade por 3 s.
    - **Imune:** a nure-onna.
- **Disfarces:**
  - **Máscara kawauso** (`player/kawauso-mask.ts`, `enemies/mask-sense.ts`; item-chave):
    - **Pôr e tirar:** pela aba de itens-chave do inventário (Pôr/Tirar). Ela vai no rosto da Nagi.
    - **O efeito:** com ela, os kawauso não a veem a mais de 6 m; mais perto, veem a 1/4. Os
      soldados, o funayūrei e a nure-onna não são enganados.
    - **Quando cai:** ao correr, rolar, atacar, apanhar, ou depois de um kawauso encará-la a até
      3 m por 3 s. Ela volta para a mochila, com a legenda "A máscara caiu.", e só dá para pôr de
      novo 10 s depois (a espera corre também com o inventário aberto).
    - **De onde vem:** cai do primeiro kawauso derrubado ou adormecido, se ela ainda não tem uma.
  - **Salvo-conduto (*tegata*)** (`enemies/pass-sense.ts`; item-chave, passivo):
    - **O efeito:** os soldados Kurozumi não desconfiam dela andando ou parada à vista.
    - **Vale a regra normal:** correndo, agachada, rolando, no ar (pulando, caindo, pendurada),
      nadando (água a partir de 0,8 m), ou com o soldado já em alerta ou buscando.
    - **Quando perde o valor:** se ela bate em qualquer inimigo, o passe não vale mais naquele mapa
      até ela carregar o jogo.
    - **Onde está:** na porta do quartel da guarda de Minasoko, perto dos dois guardas do portão do
      norte.
- **Testemunhas** (`villagers/witnesses.ts`, `village-director.ts`):
  - **O que o aldeão vê:** a Nagi golpeando ou sendo golpeada, um inimigo caído ou dormindo, ou uma
    fumaça estourando. Precisa estar a até 16 m, de frente e com linha de visão.
  - **O que faz:** leva um susto e grita uma vez. O grito é um ruído de 26 m no lugar dele, e quem
    ouve vai olhar ali. Depois foge ~15 m para longe dela pelo caminho livre, fica agachado de mãos
    na cabeça por ~30 s e volta ao que fazia.
  - **Sem repetir:** quem já está fugindo ou escondido não grita de novo, e cada caído vale um grito
    por aldeão. Ninguém dedura.
  - **Exceções:** o velho do banco se esconde sentado. Quem está no meio de uma tarefa (reacender,
    devolver) grita mas termina a tarefa.

## Combate

- Base do plano original: hitbox da espada curta, combo leve, rolamento, trava de mira,
  knockback e invencibilidade temporária.
- **Golpes da Nagi** (tabela em `player/attacks.ts`). Um botão só; o contexto escolhe o golpe.
  Empurram o que é empurrável (caixas) e tiram vida de quem é alvo (`combat/targets.ts`: os bonecos
  de treino e os inimigos): 1 ponto nos golpes comuns, 2 no finalizador, no corte em
  avanço e no mergulho; o giro tira 1 em cada uma das duas passadas; o contra-golpe tira 3.

  | Golpe | Como sai | O que faz | Emenda |
  |---|---|---|---|
  | 1 | atacar parada ou andando | corte horizontal da direita para a esquerda, passo curto | 2 |
  | 2 | atacar de novo no 1 | revés da esquerda para a direita | 3 |
  | 3 (finalizador) | atacar de novo no 2 | kesa-giri com uma mão: de cima do ombro direito até o quadril esquerdo, passo longo, empurra mais | — |
  | Corte em avanço | atacar correndo (acima de 5,5 m/s) | corte horizontal aproveitando o embalo, que freia até parar | 2 |
  | Giro | 1, 2, deixar o 2 terminar e atacar em até 0,6 s | uma volta inteira com a lâmina na horizontal, acerta em volta duas vezes, empurra para fora | — |
  | Corte subindo | atacar rolando (sai no fim do rolamento) | levanta cortando de baixo para cima, joga para o alto | 2 |
  | Rasteira | atacar agachada | corte rente ao chão, sem levantar | outra rasteira, de revés (e assim por diante) |
  | No ar 1 e 2 | atacar no ar | dois cortes por pulo (ida e revés); durante cada um a queda quase para; pousar termina o golpe | 2 (no ar) |
  | Mergulho | agachar no ar (também depois dos cortes) | um instante suspensa erguendo a lâmina, desce rápido com ela para baixo e, no chão, acerta tudo em volta (empurra para fora) com um pouso pesado | — |
  | Contra-golpe | atacar com a janela do contra-golpe aberta (depois de aparar ou da esquiva perfeita): parada, de guarda ou no fim do rolamento | passo largo até o alvo e estocada de baixo para cima (~0,45 s), puxa até ele | — |

  Rolar cancela qualquer golpe; depois do acerto, pular solta o golpe; no fim da recuperação, o
  direcional leva embora. O aperto fica guardado e emenda na hora certa. Cada acerto para a pose um
  instante e dá um tranco na câmera (maiores no finalizador).
- **Trava de mira** (`player/lock-on.ts`; Q, LB ou o botão direito do mouse, trocável nas teclas):
  trava o alvo mais perto do centro da tela, até 12 m (fora da frente da câmera, só quem estiver a
  até 3 m). Apertar de novo solta; passou de 18 m, ou o alvo desmontou, solta sozinha. Um tranco do
  mouse ou do analógico direito para o lado troca para o alvo vizinho daquele lado.
  - Um losango vermelho fica em cima do alvo, e os olhos dela também.
  - A câmera vai sozinha para trás dela, do lado oposto ao alvo; o mouse só mexe na inclinação.
  - **De guarda** (travada, sem Shift): ela anda mais devagar (2,2 m/s) encarando o alvo, com passos
    de lado (os pés abrem e fecham, sem cruzar) e para trás. Com Shift, corre solta.
  - Os golpes e a mira do começo do golpe vão no alvo, não no direcional.
- **Levar golpe:** tira vida (com a invencibilidade de sempre) e dá um empurrão que tira o golpe ou
  o rolamento em curso e deixa a Nagi sem controle por 0,32 s.
- **Esquiva:** o meio do rolamento (de 12% a 62% dele) não leva golpe nenhum.
- **Defesa** (`combat/defense.ts`, `player/guard.ts`; números em `defenseConfig` e na pasta "Defesa"
  do painel de debug). Um botão só, **Guarda**: L, o botão do meio do mouse ou RB (correr no controle
  ficou só no L3). Quem decide o que houve com um golpe é o teste de acerto de quem bateu; o golpe
  chega à Nagi marcado (acertou, bloqueado, aparado, esquiva perfeita) e um só lugar aplica vida,
  postura, empurrão, som e efeito (o `receiveStrike` do `main.ts`).
  - **De frente:** aparar e bloquear só valem para o golpe que vem dentro do cone da frente dela
    (120° no total). De costas ou de lado, pega.
  - **Aparar:** os primeiros 0,18 s depois do aperto. O golpe corpo a corpo de frente é anulado (sem
    vida nem empurrão), com tinido e faísca. Quem bateu **cambaleia** 1,1 s: não ataca nem se vira, e o
    golpe dela nele vale o dobro. Abre a janela do contra-golpe (0,7 s) e tira 2 da postura. Apertar de
    novo antes de 0,45 s do aperto anterior não reabre a janela: nada de metralhar o botão.
  - **Bloquear:** segurando depois da janela. Anda a 1,8 m/s, sem correr. O golpe de frente não tira
    vida; empurra só 35% do normal, sem o pulinho. Cada golpe bloqueado enche a **postura** (dano ×
    1,5; máximo 10, um traço fino abaixo das pinceladas de vida, vermelho perto de quebrar). Cheia, a
    **guarda quebra**: 1,1 s atordoada, sem agir nem andar, e a postura volta a zero. Ela esvazia
    sozinha (2,5 por segundo) depois de 0,8 s sem bloquear nada.
  - **Esquiva perfeita:** o golpe que *teria tocado* a Nagi nos iframes do rolamento, com o rolamento
    até 35% (o começo dos iframes, de 12% a 35%: rolar no último instante). O tempo desacelera (×0,35
    por 0,45 s, volta em 0,2 s) e abre a janela do contra-golpe. Nos iframes depois disso, o golpe só
    não pega, como sempre. Vale para todos os golpes, inclusive os que não se aparam.
  - **Contra-golpe:** atacar com a janela aberta sai o golpe novo (tabela acima). Atacar de guarda sem
    a janela baixa a guarda e sai o golpe comum.
  - Pular ou rolar baixa a guarda; apertar Guarda no fim de um golpe (onde o rolamento já cancelaria)
    corta o golpe e levanta a guarda. Com a mira travada, ela já guarda encarando o alvo.
  - **O que cada golpe aceita:**

    | Golpe | Aparar | Bloquear |
    |---|---|---|
    | Estocada do soldado, investida do kawauso, bote da nure-onna | sim | sim |
    | Varrida, estocada e contra-ataque do Abade | sim | sim |
    | Braço alto do giratório de treino | sim | sim |
    | Água da concha do funayūrei | não | sim |
    | Varredura do soldado, cauda da nure-onna, braço baixo do giratório | não (se pulam) | não |
    | Golpes de área do Abade (sino no chão, onda, emergir) | não | não |
- **Pátio de treino** (`combat/`): no salão de treino de Minasoko e na fase de teste.
  - **Boneco de palha** (wara-ningyō): balança para o lado do golpe numa mola, pisca e solta palha.
    Aguenta 12 pontos; aí o corpo de palha cai do poste e volta amarrado 4 s depois. O poste tem
    colisão.
  - **Boneco giratório:** dois braços de bambu num eixo, um alto (1,3 m: passa agachada ou rolando)
    e um baixo (0,35 m: passa pulando). Gira devagar, para, chacoalha (o aviso, com som) e dá uma
    volta e meia rápida; só a rápida machuca (1 ponto e o empurrão). Bater nele durante o aviso adia
    a volta rápida, uma vez por aviso. Serve de treino para a defesa: o braço alto se apara (ele
    ricocheteia para trás, freia e a volta rápida acaba) e se bloqueia; o baixo só se pula. A esquiva
    perfeita vale para os dois.
  - Os números ficam em `data/config.ts` (`trainingConfig`, `lockOnConfig`) e na pasta "Combate" do
    painel de debug.
- **Inimigos apanhando** (`enemies/enemy-combat.ts`; números em `enemyConfig`).
  - **Vida:** kawauso 6, soldado 8, funayūrei 5, nure-onna 10. Um combo do chão tira 4.
  - **Tranco e recuo:** cada golpe pisca o corpo, joga o tronco para trás e o empurra para trás. O
    recuo para em parede, tronco e pedra, e quem anda não entra na água. A nure-onna não sai do lugar.
  - **Guarda:** depois do tranco ele se vira para a Nagi e fica em guarda (o soldado abaixa a lança, o
    kawauso ergue as mãos, o funayūrei a concha). Desiste depois de 5 s sem apanhar, ou com ela a
    mais de 10 m, e volta à ronda pelo caminho livre.
  - **Desmaio:** com a vida em zero, cai para o lado do golpe e fica no chão, sem corpo na física e
    fora da trava de mira e do aviso do Mogu. Levanta depois de 30 s, só com a Nagi a mais de 15 m, e
    volta inteiro ao posto. Recarregar o mapa também os levanta.
  - **Funayūrei:** sobre a água funda (mais de 1 m), recupera 1 ponto por segundo depois de 1,5 s sem
    apanhar; se a vida zera lá, afunda e volta inteiro ao posto 4 s depois. Só desmaia em terra ou no
    raso.
  - **Corpo:** cada um tem uma cápsula na física; a Nagi não atravessa, e quem está de ronda espera
    quando ela está no caminho.
- **Inimigos atacando** (`enemies/enemy-attacks.ts`; números em `enemyAttackConfig`). Só em
  alerta. Todo ataque tem preparo (a pose, um brilho vermelho e um som), golpe e recuperação (a
  janela para bater). Depois do preparo ele trava a direção: passo de lado escapa. Rolando, a Nagi
  não leva nada. O que se apara e bloqueia está na tabela da **Defesa**, acima; aparado, ele
  cambaleia.

  | Tipo | Ataque | Dano | Escapa |
  |---|---|---|---|
  | Soldado | estocada: recua a lança 0,6 s e avança 1,5 m, alcance 2,4 m | 2 | de lado, rolando |
  | Soldado | varredura baixa, de um lado ao outro | 1 | pulando |
  | Kawauso | investida com corte (preparo 0,35 s), às vezes um segundo corte, e salto para trás | 1 | rolando |
  | Funayūrei | água da concha em arco, até 10 m, mirando onde ela vai estar (preparo 0,8 s) | 1 | mudando de rumo |
  | Nure-onna | chicote da cauda, baixo, até 3,5 m | 2 | pulando |
  | Nure-onna | bote: o tronco avança 2 m; depois demora 1 s para se recompor | 2 | rolando |
- **Kunai** (`combat/kunai.ts`; `kunaiConfig`): R joga (gesto por cima do ombro). Vai no alvo
  travado; sem trava, no mais perto num cone de 15° à frente, até 20 m; sem ninguém, reto. Voa a
  30 m/s e tira 1 de vida. Na parede fica cravada e cai depois de 20 s; no chão fica para recolher.
  Onde bate, faz barulho (10 m): um guarda perto vai olhar. Corta a corda da lanterna de papel.
- **O Mogu no combate:** o comando (F) também mira inimigos ("Empurrar"). O jato empurra forte, sem
  tirar vida: em terra, um escorregão de ~4 m; com água funda a até 9 m à frente (±25°), leva o
  inimigo até ela.
- **Se debatendo na água:** kawauso ou soldado em água funda (mais de 0,9 m) se debate por 4 s
  (soldado 2,5 s), não ataca, leva o dobro de dano e depois nada até a margem mais perto.
- **Afogados:** dentro d'água se regeneram (já feito: o funayūrei, acima); só dá para derrotá-los em
  terra ou quando a maré baixa os expõe. A maré vira estratégia de combate.
- **Kawauso:** fortes em terra; empurrados para a água funda, ficam vulneráveis.

## Vida, checkpoints e itens

- **Vida da Nagi em pinceladas que se apagam** (`player/health.ts`, `ui/health-strokes.ts`): 10
  pontos, mostrados como 5 pinceladas vermelhas acima da barra de atalhos, à esquerda. Cada
  pincelada vale 2 pontos e se apaga pela metade.
  - Um golpe deixa 0,8 s de invencibilidade.
  - Discretas com a vida cheia; acesas quando mudam ou com a Nagi ferida; pulsam com 1 pincelada
    ou menos.
  - A vida vai no save.
- **Morte:** a tela escurece e a Nagi volta à última lanterna (em outro mapa, se for o caso) com a
  vida cheia e 2 s de invencibilidade, **sem perder itens**. Sem lanterna nenhuma, volta à partida
  do mapa.
- **Checkpoints** (`player/checkpoint.ts`): lanternas de pedra (*tōrō*).
  - Acender uma lanterna, ou passar a até 3 m de uma de pedra acesa, faz dela o ponto de retorno.
  - O lugar guardado é onde a Nagi pisava (seco), não a lanterna.
  - As pinceladas brilham em dourado, e o ponto vai no save.
- **O que custa vida hoje:** voltar sozinha da água funda, sem o Mogu (2 pontos), e cair no vazio
  (2 pontos, voltando ao último lugar seco).
- **Inventário estilo Minecraft:**
  - uma barra de 9 atalhos no centro de baixo (`ui/hotbar.ts`): teclas 1–9 (trocáveis em
    Configurações), roda do mouse ou d-pad ←/→ escolhem; **R** ou LT usa o item escolhido. Cada
    espaço mostra a tecla, o ícone do item e quantos há; o escolhido tem a moldura
    vermelha, e o nome do item aparece acima ao trocar. Item sem uso, ou que não serve agora (cura
    com a vida cheia), faz o espaço dar um tranco e não se gasta;
  - uma mochila 3×9, com pilhas (`ui/screens/inventory-screen.ts`). Abre com **I** (ou d-pad ↓, ou
    pausa → Inventário) e pausa o jogo, como o mapa. A barra aparece embaixo da mochila.
    - Mouse: clique pega e solta (junta ou troca); botão direito pega metade ou solta um;
      Shift+clique manda entre mochila e barra; um número com o mouse em cima troca com aquele
      espaço da barra.
    - Teclado e controle: setas movem, Enter (A) pega e solta, Shift+Enter (Y) manda entre mochila
      e barra, G (X) larga, LT faz o do botão direito (metade ou soltar um), Q/E (LB/RB) trocam
      de aba; nos itens-chave, ↑ ↓ rolam a lista. O rodapé mostra as teclas escolhidas pelo
      jogador, com o nome do teclado dele (Ç no ABNT2, onde o navegador informa o desenho).
    - Ao lado, o nome, o tipo e a descrição do item em foco. Fechando, o que estava na mão volta
      para o espaço de onde saiu (ou, ocupado, para onde couber);
  - os itens-chave ficam numa aba à parte e não ocupam espaço.
  - Técnico: o catálogo fica em `data/items.ts`, o inventário em `inventory/inventory.ts` (36
    espaços: de 0 a 8 a barra, de 9 a 35 a mochila) e o que cada item faz ao ser usado em
    `inventory/item-use.ts`. O inventário vai no save; item que sai do catálogo some do save.
  - Em desenvolvimento há itens de teste (pedra, amuleto, chave) e a pasta "Itens" do painel de
    debug, que dá esses e os do jogo.
- **Itens de progressão:**
  - Sapatos *mizugumo* (primeira dungeon): andar sobre a água por alguns segundos
    ([regras](#sapatos-mizugumo)).
  - Gancho *kaginawa* (depois): alcançar telhados e atravessar vãos.

### Lista de itens

Todos os itens da lista estão no catálogo (`data/items.ts`), com o uso em `inventory/item-use.ts`.
✅ = funciona hoje. "Sem uso" = já existe (inventário, debug), mas o efeito chega com a fase
indicada; o inventário mostra "Ainda não dá para usar." (`pending` no catálogo). Os itens vêm do
chão e dos aldeões (abaixo) e, em desenvolvimento, do painel de debug (pasta "Itens" → "Itens do
jogo", uma pilha de cada).

**Arte dos itens:** cada item tem um modelo 3D feito por script do Blender
(`tools/blender/build-item-<id>.py`, com o kit comum `tools/blender/lib/item.py`), em tamanho real e
com textura pintada por código. O mesmo script exporta o `.glb` (`public/assets/models/items/`), o
ícone renderizado dele (128 px, fundo transparente, `public/assets/icons/items/`), a prévia em
`docs/previews/item-<id>.png` e um JSON com tamanho, centro e pega (`data/item-art/<id>.json`). No
jogo (`inventory/item-art.ts`):
- a barra, a mochila e a aba de itens-chave mostram o ícone (o kanji fica de reserva para item sem
  arte, como os de teste);
- no chão, o modelo gira devagar com o brilho quente; os pequenos crescem até ~28 cm para se verem;
- na mão da Nagi, durante o gesto, o modelo preso pela pega (os compridos saem do punho); a
  lanterna de papel pendurada na faixa é o modelo dela, que brilha quando acesa.

**Itens no chão** (`world/pickups.ts`; os de cada mapa em `pickups` da definição, ex.
`maps/minasoko-pickups.ts`):
- Cada item aparece como o modelo dele, girando devagar com um brilho quente.
- Passar por cima pega (a até 1 m), como no Minecraft, com "+1 Pepino" acima da barra e um som.
- Mochila cheia: o item fica no chão e aparece "Mochila cheia" (sem repetir a cada passo). Se couber
  só parte, o resto fica.
- Pego, cada ponto volta depois de um tempo (relógio de verdade: o pepino cresce mesmo com o jogo
  fechado) ou nunca mais. O que foi pego vai no save.
- Em Minasoko (`maps/minasoko-pickups.ts`):
  - a merenda ao lado de onde a Nagi dormiu: 1 onigiri, o primeiro item do jogo, que não volta;
  - 2 pepinos na horta da casa da estrada, que voltam em 5 min;
  - 1 onigiri no banco da casa de chá e outro na frente do armazém, que voltam em 10 min;
  - 1 chá de ervas do outro lado do banco da casa de chá, que volta em 10 min;
  - 2 cordas na frente da cabana dos pescadores (10 min) e pérolas do rio na areia dos pescadores e
    na beira do lago, perto do quiosque (15 min);
  - moedas perdidas, que não voltam: 3 na frente da loja do comerciante, 2 no portão da vila, 1 no
    armazém;
  - o segredo: um selo de tinta atrás do pagode, que não volta.
- Em Iwane (`maps/iwane-pickups.ts`): minério de ferro na frente da casa dos canteiros (2) e da
  oficina (1), que volta em 10 min.
- Em Homura (`maps/homura-pickups.ts`): um copo de água da fonte termal em dois pontos da beira da
  fonte, que volta em 10 min.
- **As ferramentas, nos três mapas:**
  - **Pedrinhas:** montes de 3 a 5 nas margens e nos caminhos, que voltam em 5 min.
  - **Bombas de fumaça:** perto dos portões; voltam em 20 min.
  - **Makibishi:** nas oficinas e forjas; voltam em 20 min.
  - **Kunai:** perto do salão de treino, da torre do cânion e da forja; voltam em 15 min.
  - **Dardos de sono:** um lote só, de 3, sob a torre da enseada de Minasoko; volta em 1 h.
  - **Salvo-conduto:** na porta do quartel da guarda, e não volta. A máscara kawauso não fica no
    chão.
- O selo de tinta e as moedas valem na hora em que são pegos (`instant` no catálogo): não entram na
  mochila.
- No painel de debug: largar um onigiri perto e trazer de volta todos os itens do chão.

**Presentes dos aldeões:** cumprimentar (Interagir) quem tem o que dar faz o aldeão se curvar
oferecendo, e o item vai para o inventário, com "+2 Pepino" acima da barra e o agradecimento da Nagi.
- O lavrador da horta dá 2 pepinos.
- Quem seca o arroz e o velho sentado dão 1 onigiri.
- O pescador da rede dá 1 peixe assado.
- A aldeã do poço dá uma cabaça d'água, só se a Nagi não tiver nenhuma (cheia ou vazia).
- Quem varre dá 3 pedrinhas e quem carrega caixas dá 1 bomba de fumaça, só se ela não tiver nenhuma.
- Cada um dá de novo depois de 4 minutos. Com a Nagi ferida, o que cura (onigiri, peixe) vem depois
  de 1 minuto e meio.
- Mochila cheia: ela agradece e não leva.

**Ferramentas ninja** (ficam na barra, a maioria em pilha)

| Item | Pilha | O que faz | Fase |
|---|---|---|---|
| Kunai | 16 | Arremesso com dano leve; corta a corda de uma lanterna de longe; distrai guardas | pronta |
| ✅ Bomba de fumaça | 8 | Nuvem de 4 m que dura 8 s: corta a visão e esconde a Nagi (ver Furtividade). 1 ou 2 lotes por mapa, perto dos portões; presente de quem carrega caixas | ✅ |
| ✅ Pedrinha | 16 | Jogada em arco, faz barulho onde bate e atrai o guarda para lá. Montes nas margens e nos caminhos, que voltam em 5 min; presente de quem varre | ✅ |
| ✅ *Makibishi* (estrepes) | 8 | Espalhados à frente: 1 de dano e lentidão em quem pisa. Nas oficinas e forjas | ✅ |
| ✅ Dardo de sono (zarabatana) | 16 | Faz dormir 45 s sem barulho; em alerta, só tonteia. Raro: um lote de 3 sob a torre da enseada de Minasoko | ✅ |
| ✅ Lanterna de papel (*chōchin*) | 1 | Presa à faixa da Nagi. Usar acende e apaga (gesto de acender): ilumina em volta e o Mogu foge da luz dela. Na água funda ou montada não acende, e apaga sozinha. Acesa, deixa a Nagi mais visível aos guardas. Por enquanto só no debug | ✅ |

**Mogu e água**

| Item | Pilha | O que faz | Fase |
|---|---|---|---|
| ✅ Cabaça d'água | 1 | Com o Mogu perto e o prato abaixo de 95%, enche o prato (gesto de dar) e vira "Cabaça vazia", no mesmo espaço; a vazia enche sozinha quando a Nagi entra na água (aviso "Cabaça cheia"). Presente da aldeã do poço | ✅ |
| ✅ Pepino | 8 | O petisco do Mogu: com ele a até 4 m, enche 35% do prato e ele pula de alegria (mesmo de prato cheio); longe dele, não se gasta | ✅ |

**Cura** (consumíveis)

| Item | Pilha | O que faz | Fase |
|---|---|---|---|
| ✅ Onigiri | 16 | Cura 1 pincelada; com a vida cheia, não se gasta | ✅ |
| ✅ Peixe assado | 8 | Cura 2 pinceladas; presente do pescador da rede | ✅ |
| ✅ Chá de ervas | 8 | Cura 2 pinceladas aos poucos (1 ponto a cada 3 s), e ela segue andando; um chá por vez | ✅ |
| ✅ Água da fonte termal | 4 | Vida cheia; só na beira da fonte de Homura | ✅ |
| ✅ Selo de tinta | — | Usado ao pegar: +1 pincelada (cheia) no máximo de vida, até 10 pinceladas; o máximo vai no save. Raro: um por dungeon ou segredo (o primeiro, atrás do pagode) | ✅ |

**Materiais** (só se carregam: trocas e mecanismos)

| Item | Pilha | Para quê | Fase |
|---|---|---|---|
| ✅ Corda | 16 | Consertar pontes de corda na Cidade-Castelo (7+); hoje só se carrega | ✅ |
| ✅ Pérola do rio | 16 | Moeda de troca com os contrabandistas e o povo kappa (8); hoje só se carrega | ✅ |
| ✅ Minério de ferro | 16 | De Iwane; os ferreiros de Homura melhoram a espada com ele (8+); hoje só se carrega | ✅ |

**Itens-chave** (aba à parte, um de cada)

| Item | Tipo | O que faz | Fase |
|---|---|---|---|
| ✅ Sapatos *mizugumo* | Passivo | Andar sobre a água por 4 s (o fôlego volta em terra). No baú da Câmara dos sapatos do templo | ✅ |
| ✅ Chave do templo | — | Abre o portão afundado do templo, no Alagado (fica com a Nagi). No baú do porão afundado, que só a maré baixa abre | ✅ |
| Gancho *kaginawa* | Ativo, com atalho na barra | Alcançar telhados e atravessar vãos (Cidade-Castelo) | sem uso, depois |
| ✅ Salvo-conduto (*tegata*) | Passivo | Os soldados Kurozumi não desconfiam dela andando à vista; perde o valor no mapa se ela bate em alguém. Na porta do quartel da guarda de Minasoko | ✅ |
| ✅ Máscara Kawauso | Ativo (Pôr/Tirar no inventário) | Disfarce: de longe, os kawauso não a veem; cai ao correr, rolar, atacar, apanhar ou ser encarada. Do primeiro kawauso derrubado | ✅ |

**Fora dos espaços:** ✅ moedas (*mon*, 文), num contador à parte, mostrado na ponta da fileira de abas
do inventário e salvo com ele. Ainda não há em que gastar.

**Largar itens:** **G** (ou d-pad ↑) larga um do espaço escolhido na barra; **Ctrl+G**, a pilha
toda (Shift é de correr: correndo, o G larga um só). Na mochila, G (X no controle, ou o botão
"Largar") larga do que está na mão ou do espaço em foco; com Ctrl ou Shift, a pilha toda.
- O item cai 1,4 m à frente da Nagi (aos pés dela, se à frente for água funda).
- Só pode ser pego de volta depois de 2 s, e some em 5 min, como no Minecraft.
- Largado em cima de outro igual, viram um só.
- Largados não vão no save: somem também ao sair do mapa.

Ideias a decidir: atalho na barra para um item-chave ativo (o gancho), dano de queda acima de cerca de 6 m e a
lanterna como descanso (acender cura 1 pincelada).

## Mapa, marcador e rumo

- **Mapa** (tecla M, ou pausa → Mapa): três níveis de zoom (região, bairro, perto), abrindo
  centrado na Nagi. Mostra relevo, água, bosque, trilhas, a planta das construções, os nomes dos
  bairros (e das construções, com zoom) e os portões para as outras regiões.
- **Marcador:** um só, em qualquer mapa. Enter na mira (com zoom) ou um clique põe; de novo em
  cima dele, tira. Vai no save.
- **Rumo da história:** uma fila de lugares aonde ir (`story/objectives.ts`). Chegar perto de um
  cumpre e entra o seguinte, com a faixa acesa e um som. O atual aparece no mapa (selo dourado e
  "Rumo: …") e na faixa de rumo. Vai no save.
- **Faixa de rumo:** no alto da tela, os selos do objetivo (dourado) e do marcador (vermelho)
  deslizam conforme a câmera gira, com a distância e os pontos cardeais. Alvo em outro mapa: a
  faixa aponta para o portão que leva lá, se houver um direto.
- Rumos de hoje (rascunho aprovado em 2026-12-11): atravessar a ponte até a vila (poço); subir ao
  santuário do morro; seguir pelo portão do norte, rumo a Iwane (cumpre-se ao chegar lá).

## Técnicas procedurais (Perlin noise)

Tudo o que precisa parecer orgânico usa **Perlin noise** e **fBm** (soma de várias camadas de
Perlin), não senos:

| Onde | Como |
|---|---|
| Superfície da água | fBm 2D animado no tempo. A **mesma função em TypeScript e em GLSL**, para que boiar, resgate e montaria batam com o que se vê. |
| Maré | Perlin 1D somado ao ciclo base: subidas e descidas irregulares. |
| Vento | Campo de Perlin 2D + tempo: lenço da Nagi, juncos, névoa, chamas. |
| Lanternas | Tremulação da luz com Perlin 1D. |
| Câmera | Tremor com Perlin em impactos e na onda gigante do final. |
| IA | Pequenas variações de patrulha, pausas e olhares; o Mogu olhando em volta. |
| Cenário | Fundo lamacento, bancos de areia, distribuição de juncos e manchas de maré. |

**Técnico:** um módulo `core/noise.ts` (Perlin 2D/3D e fBm, com semente) e o equivalente GLSL em
`render/glsl-perlin.ts`.

## Acabamento: save, som e menus

- **Save** (`core/save-game.ts`): um slot no navegador, gravado a cada 15 s jogando e nos momentos
  que importam (pausa, viagem, lanterna, objetivo, baú, porta). Tem versão (`SAVE_VERSION`) e
  migração em cadeia; um save sem versão vale como v1. Vai tudo do mundo que a Nagi muda: itens e
  baús, portas, águas, o Abade, presentes dos aldeões, balanças pela metade, a máscara, conversas,
  missões, maré e o tempo jogado. Não vão, de propósito: inimigos derrotados, lanternas do mapa e a
  luta do Abade pela metade. Configurações → Dados: exportar (`.json`), importar e apagar (só na tela
  de início, para o save automático não gravar por cima).
- **Som:** tudo sintetizado (WebAudio). Quatro canais com volume próprio: música, efeitos, ambiente
  (água, vento, bichos, trabalho dos aldeões) e vozes (Mogu, letras das conversas, aldeões). Música
  gerada: menu, abertura, cada mapa, uma camada de luta com algum inimigo em alerta, o Abade por fase
  e uma coda na derrota.
- **Menus:** Configurações com Gráficos, Câmera e controle, Áudio, Acessibilidade e texto (legendas,
  dicas, velocidade do texto, avançar sozinho, tamanho do texto, tremida de câmera, reduzir movimento),
  Teclas e Dados. Créditos no título. A pausa mostra o tempo jogado e o rumo. Vencido o Abade, um
  pergaminho fecha o capítulo e o jogo segue.

## Roadmap

Cada fase termina com algo jogável. Situação atual e próximos passos: [next-steps.md](../next-steps.md).

1. **Movimento** ✅ pronta, com agachar, pendurar e subir bordas.
   *Pronta quando andar pela vila parecer bom.*
2. **Personagem:** Nagi animada, com o lenço.
   *Pronta quando nenhuma troca de animação "estalar".*
3. **Água e Mogu:** módulo de Perlin noise, água com ondas, raso e fundo, Mogu seguindo, montaria,
   resgate e prato d'água.
   *Pronta quando atravessar a vila com o Mogu for natural.*
4. **Maré** ✅ pronta: ciclo automático, sino que controla o nível, objetos que boiam, marcas.
   *Pronta quando um caminho só existir na maré baixa e o jogador perceber sozinho.*
5. **Combate:** espada, vida, knockback, invencibilidade, trava de mira, kunai.
   *Pronta quando bater num boneco de treino for satisfatório.*
6. **Furtividade e inimigos** ✅ pronta: Kawauso (visão, luz, suspeita, reverência), Afogados,
   apagar e cortar lanternas, ataque furtivo, ferramentas ninja, disfarces e testemunhas.
   *Pronta quando dar para passar por uma patrulha sem lutar, e lutar também for possível.*
7. **Dungeon** ✅ pronta: Templo dos Sinos Afundados (chave, porta, puzzle de maré, sapatos
   *mizugumo*, chefe Abade).
   *Pronta quando der para jogar do começo ao fim.*
8. **Acabamento** ✅ pronta: save, som, menus, otimização e deploy.
