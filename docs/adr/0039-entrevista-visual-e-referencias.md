# ADR 0039: o gosto do usuário é perguntado antes dos tokens, com referências capturadas

- **Status:** aceito
- **Data:** 2026-12-03

## Contexto

O piloto da 0.19 no HireMe passou em todos os portões (sonda, check, prévia) e o usuário achou a interface "muito feia". A causa: a identidade visual saiu de duas opções que a IA propôs (APR-003), sem nenhuma pergunta sobre o que o usuário gosta. Os tokens vieram da média do setor e a tela ficou genérica.

## Decisão

1. **Entrevista visual na aisef-design, antes de propor:**
   - referências (de 1 a 3, com o que ele gosta em cada uma);
   - antirreferências;
   - três adjetivos;
   - densidade;
   - temas e marca;
   - público;
   - voz.

   Nunca segue sem pelo menos uma referência aprovada.
2. **Sem referência do usuário,** o agente busca de 6 a 9 candidatas nas fontes do catálogo (`core/design-sources.v0.1.json`) e mostra a prancha para ele escolher.
3. **Captura própria e sem custo** (`core/ui_reference.py`): uma URL ou um print colado, capturados em 375, 768 e 1440 px, com hash. A URL pode ser local; remota, só com `--allow-remote`. A referência serve para estrutura, ritmo e proporção; nunca se copia logo, marca, texto ou imagem.
4. **Fontes pagas são opcionais** (Refero, Mobbin). As vetadas ficam registradas com o motivo: scrapers de galerias e MCPs comunitários de serviços pagos.
5. **Esboço antes do código** em `page` e `recreate`: de 2 a 3 variantes estáticas na prancha (`core/ui_moodboard.py`), escolhidas pelo usuário no pedido `ui_sketch`. Sem escolha, o check acusa `UI-SKETCH-MISSING`; a dispensa exige motivo.
6. **Ramo "interface" no Grill** de toda feature com UI, inclusive no caminho lean.

## Consequências

- Mais perguntas no começo do projeto e de cada tela nova; em troca, menos rodadas de "pedir mudança" na prévia.
- A fonte que se declara grátis (Lazyweb) fica "a verificar" até ser testada com o usuário (R-02).
