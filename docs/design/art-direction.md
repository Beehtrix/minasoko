# Direção de arte

> Status: em revisão. Em 2026-12-10 a direção mudou de toon para **retrô realista (era PS2 /
> Dreamcast)**. As decisões abaixo foram tomadas pelo usuário; os detalhes fecham conforme cada
> modelo for aprovado (ver "Modelos aprovados").

## Resumo em uma frase

**Um Japão feudal realista, como num jogo de ninja dos anos 2000.** Proporções reais, poucos
polígonos, texturas pequenas com detalhe pintado, luz simples e névoa.

## O que define o estilo

1. **Proporções reais.** Personagens com cerca de 7 cabeças de altura; animais e árvores em escala
   real.
2. **Poucos polígonos, superfície suave.** A forma vem da silhueta; o detalhe vem da textura.
3. **Texturas pequenas e pintadas.** Dobras de tecido, costuras, casca de árvore e pelo são
   pintados na textura, não modelados.
4. **Luz simples.** Uma luz principal (sol ou lua), luz ambiente e lanternas pontuais. Sem
   contorno e sem faixas de cor.
5. **Névoa.** Esconde o limite do mapa e dá profundidade, como na época.
6. **Imagem levemente retrô.** Resolução interna reduzida, ajustável; sem exagero.

## Orçamentos

| Tipo | Triângulos | Textura |
|---|---|---|
| Protagonista | 2.000 a 3.500 | 512 px (fica perto da câmera o jogo todo) |
| Inimigos e NPCs | 1.500 a 2.500 | 256 px |
| Animais | 300 a 1.200 | 128 px |
| Pássaros | 100 a 300 | 64 a 128 px |
| Árvores | 200 a 600 | 128 a 256 px |
| Construções | 300 a 1.500 | 256 px |
| Terreno | células de 2 m (recorte de 256 m: 32 mil) | 4 texturas de 256 px que se repetem |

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
- Cada modelo gera: arquivo `.blend` em `assets-src/`, imagem de prévia em `docs/previews/` e
  `.glb` em `frontend/public/assets/models/`.
- Texturas procedurais com ruído de Perlin, assadas em PNG pequeno.
- Relevo, vento, distribuição de árvores e trajetórias de animais também usam Perlin noise.

## Modelos aprovados

| Modelo | Situação | Prévia |
|---|---|---|
| Nagi | aprovada em 2026-12-10 | [nagi.png](../previews/nagi.png), [no jogo](../previews/nagi-in-game-move.png) |
| Terreno e água | aprovados em 2026-12-10 | [vistas](../previews/world-views.png), [mapa](../previews/world-map.png), [texturas](../previews/terrain-textures.png) |
| Pinheiro-negro (3 variações) | aguardando aprovação | [modelo](../previews/tree-pine.png), [no mundo](../previews/world-pines.png) |

Próximos, nesta ordem: outras árvores (cedro, bordo, bambu) → pássaros → animais → refazer Mogu,
inimigos e construções.

### Terreno e água (como é feito)

- **Relevo:** uma função de altura feita de camadas de Perlin noise (`world/terrain-shape.ts`). A
  malha, a colisão e a água leem a mesma grade, com os mesmos triângulos.
- **Chão:** quatro texturas pintadas (grama, terra, rocha, areia) misturadas por altura e
  inclinação; rocha no que é íngreme, areia na praia, lama na margem do lago, trilhas de terra.
- **Água:** superfície quase plana, transparente no raso e opaca no fundo, com espuma na margem e
  reflexo do céu ao longe. Mar índigo com ondas; lago azul-esverdeado e calmo.
- **Céu:** degradê com sol e nuvens de Perlin noise; a névoa tem a cor do horizonte.

### Árvores (como são feitas)

- **Modelo:** tronco e galhos com poucos lados; folhagem em placas recortadas pelo alfa da textura
  (uma cúpula rasa vista de cima e duas placas em cruz vistas de lado). As normais da folhagem são
  puxadas para cima e para fora, e a luz bate igual na frente e no verso, para a copa parecer um
  volume e não ficar preta vista por baixo.
- **Textura:** um atlas de 256 px: casca que repete na vertical e agulhas pintadas tufo a tufo.
- **Variações:** cada espécie sai do script em três formas, com a mesma textura.
- **No mundo:** a posição depende só do lugar (sorteio por célula + Perlin noise para os bosques),
  então o bosque é sempre o mesmo. O pinheiro-negro é de litoral: denso atrás da praia, solto no vale.
- **Vento:** no vertex shader. O tronco verga e a folhagem treme; as rajadas são uma onda de Perlin
  noise que atravessa o mapa.

## Regra de originalidade

As referências são inspiração. Nada de copiar personagens, logotipos, interfaces ou modelos de
terceiros.

## Histórico

A direção toon (contorno de pincel, 3 faixas de cor, brilho de borda) foi aprovada e depois
substituída em 2026-12-10. O código dela continua em `frontend/src/render/` até cada substituto
ser aprovado.
