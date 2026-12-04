# ADR 0040: tokens 0.2 cobrem direção, temas, layout, ícones, fontes e stack

- **Status:** aceito
- **Data:** 2026-12-03

## Contexto

Os tokens 0.1 definiam só o básico: cor, fonte e espaço. Tudo o que dá personalidade (layout, densidade, ícones, voz, temas) ficava a critério do agente em cada fatia. O `design_check` também não via Tailwind, `hsl()`, a escala, nem se a fonte carregava. No HireMe, a fonte aprovada nunca carregou (a CSP bloqueava e não havia `@font-face`), e nada acusou.

## Decisão

1. O schema aceita `schema_version` 0.1.0 e 0.2.0.
   - Na 0.2 são obrigatórios `direction`, `themes` (papéis semânticos por tema), `layout`, `icons`, `fonts` e `stack`.
   - `components` passa a aceitar variantes, anatomia e estados.
   - O arquivo continua se chamando `design-tokens.schema.v0.1.json`, para não espalhar a troca de nome.
2. Tokens 0.1 continuam válidos. Com UI aberta, o check avisa `DESIGN-TOKENS-V1`. A migração não inventa a direção: ela exige a entrevista com o usuário.
3. O pacote de contexto passa a levar os **valores** (escala, espaços, raios, temas, layout), e não só os nomes.
4. Com tokens 0.2, o `design_check` passa a ver:
   - `hsl()`, `oklch()`, cores nomeadas e a paleta padrão do Tailwind;
   - tamanho de fonte, espaço, raio e sombra fora da escala;
   - `var()` nunca definida;
   - fonte de reserva não declarada.
5. Comandos novos e regras do check:
   - `contrast` confere os papéis de cada tema pela WCAG; o check acusa `DESIGN-CONTRAST` (erro);
   - `fonts` confere o arquivo e o `@font-face`; o check acusa `DESIGN-FONT-NOT-LOADED` (aviso);
   - a sonda mede o contraste do texto renderizado (`UI-CONTRAST`).

## Consequências

- Projetos 0.1 não ganham uma enxurrada de violações: as regras novas só valem com tokens 0.2.
- A escala tem tolerância zero e pode acusar um valor que foi intencional. Nesse caso, `ignore_paths` com o motivo registrado resolve.
