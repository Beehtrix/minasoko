# As três províncias

> Status: aprovado (2026-12-11), com os nomes Iwane e Homura.
> Minasoko continua como está em [world-setting.md](world-setting.md); este documento só acrescenta
> as duas vizinhas e o que liga as três.

## A ideia

Um único rio liga três províncias. Ele nasce na montanha de fogo, atravessa os planaltos de pedra e
deságua no mar, em Minasoko. Cada província vivia de um jeito do mesmo rio, e cada uma é marcada
por um elemento:

| Província | Elemento | Onde fica | O que o rio era para ela |
|---|---|---|---|
| **Homura** 焔 ("chama") | fogo | nascente, extremo norte | esfriava a montanha; as fontes termais e as forjas dependiam dele |
| **Iwane** 岩根 ("raiz da rocha") | terra | meio do caminho, planaltos | regava os terraços de plantio e movia os moinhos das pedreiras |
| **Minasoko** 水底 ("fundo d'água") | água | foz, sul | enchia a planície na estação das chuvas e secava depois |

## O que o selo fez

Quando Kurozumi Sadamune selou o santuário do deus do rio, ele não mexeu só em Minasoko. O rio
**parou de respirar** de ponta a ponta, e cada província adoeceu do seu jeito:

- **Minasoko afogou.** A água ficou presa na foz, no ponto mais alto da cheia, e não baixou mais.
  É a história que já está em [world-setting.md](world-setting.md).
- **Iwane secou.** A água que deveria descer pelos planaltos não chega. Os terraços racharam, o
  leito do rio virou uma estrada de pedra e poeira, os poços baixaram. Sem raiz molhada para segurar
  a encosta, a terra desliza.
- **Homura acordou.** Sem o rio para esfriá-la, a montanha voltou a queimar. As fontes termais
  ferveram, abriu-se lava nas encostas e cai cinza sobre as vilas dos ferreiros.

O objetivo final não muda: quebrar o selo e devolver a respiração ao rio. O que muda é o tamanho do
que está em jogo: são três terras, não uma.

## Cara de cada província

### Minasoko (água)
O vale do litoral que já existe: colinas verdes, lago, vila de casas de palha, santuário com pagode,
praia e mar. Luz de fim de tarde, névoa azulada.

### Iwane (terra)
- **Relevo:** planalto em degraus (terraços de plantio abandonados), um cânion cortado pelo leito
  seco do rio, paredões de pedra.
- **Cores e luz:** ocre, palha e pedra clara; poeira no ar, sol alto e duro.
- **Vegetação:** pouca. Pinheiros isolados, capim seco.
- **Gente e construções:** vila de lavradores e canteiros (cortadores de pedra) agarrada aos
  terraços; armazéns, um poço que quase secou, torre de vigia sobre o cânion.
- **Perigo natural:** deslizamentos e quedas, no lugar da água funda.

### Homura (fogo)
- **Relevo:** a encosta de um vulcão. Rocha escura, campos de cinza, veios de lava, uma fonte termal
  de água leitosa.
- **Cores e luz:** preto, cinza e vermelho-brasa; céu encoberto de cinza, luz alaranjada vinda de
  baixo.
- **Vegetação:** quase nenhuma; troncos queimados.
- **Gente e construções:** vila de ferreiros (oficinas, forjas), um santuário da montanha com torre
  do sino, lanternas de pedra marcando o caminho seguro.
- **Perigo natural:** lava e chão quente, no lugar da água funda.

## Como se passa de uma para outra

As três ficam em linha, seguindo o rio: **Minasoko ⇄ Iwane ⇄ Homura**.

- Cada província é um mapa separado.
- A passagem é um **portão na borda do mapa**: um torii com um par de lanternas de pedra, no fim de
  um caminho. Atravessou, a tela escurece, aparece o nome da província de chegada e a Nagi surge
  no portão correspondente do outro lado.
- Minasoko tem um portão (norte, para Iwane). Iwane tem dois (sul, para Minasoko; norte, para
  Homura). Homura tem um (sul, para Iwane).

## No jogo

Iwane e Homura têm 640 m de lado (Minasoko tem 576 m) e construções próprias, feitas pelo kit 2
dos scripts do Blender, com dois materiais novos: a pedra seca clara de Iwane (`arch-drystone`) e a
pedra de lava de Homura (`arch-basalt`). Poço, torii, lanternas de pedra e torre do sino continuam
os mesmos de Minasoko.

As vilas das duas províncias têm aldeões ([iwane-villagers.ts](../../frontend/src/world/maps/iwane-villagers.ts),
[homura-villagers.ts](../../frontend/src/world/maps/homura-villagers.ts)), com os mesmos modelos e
trabalhos de Minasoko: em Iwane varrem, tiram água, capinam, cuidam do varal de arroz e levam
fardos do celeiro; em Homura, de ferreiros, varrem a cinza da porta, tiram água e levam carvão
até as forjas. Em toda vila alguém anda pela rua.

### Iwane
O leito seco é a estrada de um portão ao outro. Seis núcleos, ligados ao leito por trilhas:

| Núcleo | Onde | Construções |
|---|---|---|
| Vila | patamar baixo da margem leste | casas de pedra (`stone-house`), celeiro do terraço (`terrace-granary`), poço, moinho parado na beira do leito (`dry-mill`) |
| Pedreira | pé do paredão do oeste | pátio dos canteiros (`quarry-yard`), casa dos canteiros |
| Terraços | alto do planalto, a noroeste | casas, celeiro, eira e poço dos lavradores |
| Aldeia do Vau | margem oeste, perto do portão do sul | duas fileiras de casas de pedra com uma viela, poço, celeiro, eira e oratório |
| Pouso do Norte | margem leste, antes do portão de Homura | casas de pedra, praça com poço e quadro de avisos, celeiro e fileira de jizōs |
| Lavras do Leste | alto do planalto do leste | casas de lavrador, celeiro, eira e oratório |

No planalto do leste, a torre do cânion (`canyon-tower`), um marco que a Nagi escala.

### Homura
Da vila, no patamar do sul, o caminho seguro sobe a encosta marcado por lanternas de pedra. As
vilas menores ficam ao lado, cada uma com a sua trilha:

| Lugar | Construções |
|---|---|
| Vila dos ferreiros | forjas (`smithy`), casas dos ferreiros (`smith-house`), poço |
| Meia encosta | a grande fornalha tatara (`tatara-furnace`), marco da vila |
| Fonte termal (oeste) | o banho ao ar livre (`spring-bath`) |
| Campo de lava (leste) | a torre de vigia |
| Alto | o santuário do fogo (`fire-shrine`) e a torre do sino |
| Aldeia da Cinza (sudoeste) | carvoeiros e ferreiros dos dois lados da trilha: casas, forja, poço e jizōs |
| Vila da Fonte (oeste) | duas fileiras de casas ao lado da fonte termal, com poço e oratório |
| Forjas do Leste | rua com três forjas e três casas, poço e pátio |
| Pouso do Alto | as últimas casas e uma forja antes do santuário, com jizōs e um oratório de frente para a lava |

## Em aberto (não precisa decidir agora)

- Quem governa Iwane e Homura: o próprio Kurozumi, ou outros senhores que o culpam pelo selo?
- Onde ficam as regiões de [world-setting.md](world-setting.md) (Vila das Palafitas, Templo dos
  Sinos, Castelo Kurozumi) em relação aos três mapas, e em que ponto da história a Nagi sai de
  Minasoko pela primeira vez.
- O Mogu fora da água: em Iwane e Homura o prato seca depressa. Pode virar a dificuldade própria
  dessas províncias.
- Povos e yokai próprios da terra e do fogo.
