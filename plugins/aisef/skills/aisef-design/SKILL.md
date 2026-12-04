---
name: aisef-design
description: 'Define e mantem a autoridade de design de um projeto AISEF com interface - tipografia (familias e escala), paleta, espacamento, raio, movimento, componentes e regras de direcao de arte em .aisef/design/ - usando UI/UX Pro Max, Taste e Impeccable como fontes, aprovada como decisao arquitetural e conferida no codigo pelo design_check. Use quando o projeto tiver UI e ainda nao houver design aprovado, quando o usuario pedir "design system", "tipografia", "paleta", "deixar a interface melhor/consistente/menos generica", ou quando o aisef-check acusar DESIGN-MISSING.'
---

# aisef-design

CORE = `<skill-dir>/../../core`. Uma autoridade de design por projeto. Ela é decidida uma vez, aprovada por você e só muda por nova decisão. Dentro dela trabalham o agente `frontend` e as skills de design. **Sem isso, três skills de design juntas dão três tipografias e duas paletas, e cada fatia sai diferente.**

## 0. Entreviste antes de propor (0.20, ADR 0039)
Tokens que saem só da média do setor dão tela genérica, mesmo com tudo verde. **O gosto do usuário é o ponto de partida, não a escolha entre duas opções prontas.** Antes de qualquer proposta, pergunte com AskUserQuestion (até 4 perguntas por rodada, cada uma com exemplos):
1. **Referências:** de 1 a 3 sites ou apps cuja aparência ele admira (URL ou print colado) e o que gosta em cada um. Capture cada uma com `python -I CORE/ui_reference.py add --project . --project-level --url <url> --why "<o que ele gosta>" --allow-remote` (site de terceiro: só com o OK dele) ou `--image <print>`.
2. **Antirreferências:** o que ele não quer ver (ex.: "cara de admin genérico", "tudo em card", "gradiente roxo"). Pode ser vazio, mas tem de ser perguntado.
3. **Três adjetivos** para o produto (ex.: preciso, calmo, premium).
4. **Densidade:** compacta, equilibrada ou arejada.
5. **Temas e marca:** claro, escuro ou os dois; logo ou cor que tem de ficar.
6. **Público e contexto:** quem usa, em que tela (celular, desktop), por quanto tempo.
7. **Voz:** como os textos da interface falam (com dois exemplos reais: um estado vazio e uma confirmação).

**Busque pelo tipo de tela, não por marca bonita** (lição do piloto no HireMe, 2026-12-03): primeiro nomeie o padrão da tela (fila de aprovação, triagem, revisão de sugestões com diff, editor, checkout, painel de métricas, configurações...) e procure telas reais desse padrão (documentação de produto com capturas, galerias de telas, Mobbin ou Refero se houver). Site de marca bonita sem o mesmo tipo de tela não serve como referência de layout; no máximo, de acabamento.

**Sem referência do usuário:** busque de 6 a 9 candidatas nas fontes da **aisef-tooling** (seção "Referências visuais": captura própria, Playwright MCP, Lazyweb; Refero ou Mobbin se ele assinar), capture-as e mostre a prancha (`python -I CORE/ui_moodboard.py build --project . --project-level`) para ele escolher. **Nunca siga sem pelo menos uma referência aprovada.**

O resultado vai para `direction` nos tokens 0.2 (adjetivos, densidade, referências com o porquê, antirreferências, voz, público) e para a seção "Referências e porquês" do `DESIGN.md`.

## 1. Antes de propor, investigue
- Se o projeto já tem design (CSS variables, tema do Tailwind, tokens do Figma, componentes), **extraia, não invente**: `sources` inclui `existing-codebase`.
- Identifique o `kind`: `product_app`, `dashboard`, `marketing_site` ou `mixed`. Qual skill entra em cada fatia sai do modo dela (`ui_design.modes`, abaixo). Desde a 0.20 a Taste também vale em telas de app (modo de telas de app dela), sempre dentro dos tokens.
- Decida a **stack de UI** com o usuário (fica em `stack` nos tokens 0.2): framework, estratégia de CSS (Tailwind, CSS modules, CSS puro), biblioteca de componentes (shadcn, Radix, nenhuma) e registries; e o **conjunto de ícones** (`icons`: ex. Lucide, entrega em SVG). Com React e Tailwind, o MCP do shadcn com registries (Aceternity, Magic UI, React Bits, Kokonut) dá componentes prontos para adaptar aos tokens.
- Decida a **entrega das fontes** (`fonts`): servidas pelo projeto (`self_host`, com `@font-face` e `font-display`), do sistema, ou de um CDN que a política de segurança da página permita. Fonte que não carrega cai na de reserva: o `design_check.py fonts` e o check (`DESIGN-FONT-NOT-LOADED`) acusam.
- Veja quais skills de design estão instaladas (`.claude/skills/`, `claude plugin list --json`). Para instalar uma, use a **aisef-tooling** (com aprovação).

## 2. Fontes (cada uma no seu papel)

| Skill | Papel aqui | Quando |
|---|---|---|
| **UI/UX Pro Max** (`nextlevelbuilder/ui-ux-pro-max-skill`) | **Dados:** pares de fontes, paletas por setor, diretrizes de UX por stack. O script de busca só usa a stdlib, sem rede | Sempre que houver UI |
| **Taste** (`design-taste-frontend`) | **Direção de arte** anti-genérico: composição, tipografia expressiva, fotos reais | Só `marketing_site` ou `mixed`, na proposta dos tokens e nas fatias de página. Mesmo mantendo paleta e fonte, ela troca a composição; em tela de app, o resultado destoa do resto. É pesada e tem Stop hook de até 600 s |
| **Impeccable** (`pbakaus/impeccable`) | **Execução e conferência:** `typeset`, `layout`, `audit`, `polish`, `critique` e o detector determinístico (`npx impeccable detect`) | Sempre que houver UI. **Nunca** o modo `live` (pode abrir o Claude sem permissões; o gateway pede aprovação e você deve recusar) |
| `frontend-design` (Anthropic) | Base geral | Quando nenhuma das outras estiver instalada |

### Modos de design por fatia (0.18)
Cada fatia de UI declara em `ui_design.modes` o que é o trabalho, e o pacote de contexto entrega ao `frontend` só a skill do modo (catálogo `CORE/design-skills.v0.2.json`):

| Modo | Skill | Apoio | Exige |
|---|---|---|---|
| `component` | Impeccable (`typeset`, `layout`, `polish`, `audit`) | UI/UX Pro Max | |
| `page` | UI/UX Pro Max (`ui-ux-pro-max`) | Impeccable; Taste só em `marketing_site` ou `mixed` | |
| `recreate` | Emil Kowalski (`emil-design-eng`) | Impeccable | `ui_design.reference` (URL ou imagem). Copia estrutura e ritmo, nunca logo, marca, texto ou imagem |
| `motion` | GSAP (`gsap-core`) | `animate`, `animation-performance` | |
| `3d` | `img2threejs` | GSAP | `ui_design.reference` (a imagem) |

**Receita por fase (0.19, ADR 0037).** Cada modo tem fases em ordem, e o pacote entrega a receita pronta em `mandatory.ui.recipe`:

| Fase | `component` | `page` | `recreate` | `motion` | `3d` |
|---|---|---|---|---|---|
| Entender | inventário dos tokens; antes (`ui_probe.py snapshot`) | UI/UX Pro Max; antes | referência e antes; `emil-design-eng` | `animate`: deve animar? | `img2threejs`: especificação |
| Esboçar | — | — | opcional, recomendado | — | — |
| Construir | tokens; sonda rápida | tokens; sonda rápida | sem marca de terceiros; sonda rápida | GSAP ou CSS, transform e opacity | por etapas; alternativa estática |
| Estressar | `break-ui` | `break-ui` | `break-ui` | `animation-performance` | sem WebGL |
| Refinar | Impeccable `typeset`, `polish` | Impeccable `layout`, `polish` | `emil-design-eng` contra a referência | `review-animations` | — |
| Provar | sonda completa + `audit` | sonda completa + `audit` | sonda + referência lado a lado | sonda (UI-MOTION) | sonda + captura da cena |

Depois de provar vem a **prévia para o usuário aprovar** (ADR 0038). Precedência quando skills discordam: tokens; piso de qualidade e sonda; skill do modo; apoio. O que perde vira proposta na prévia.

Skill ausente dá o aviso `DESIGN-SKILL-ABSENT` (instale pela aisef-tooling); modo sem a referência que exige, `DESIGN-MODE-REF-MISSING`. Em todos os modos, os tokens decidem: a skill propõe.

Conflitos já conhecidos:
- **Movimento:** a Taste proíbe scroll-linked e o `overdrive` do Impeccable faz isso. Quem decide é o campo `motion` dos tokens.
- **Paleta:** a Taste veta violeta como cor de marca. Vale o que estiver nos tokens.

## 3. Proponha os tokens
Escreva `.aisef/design/tokens.json` com `schema_version: "0.2.0"` (schema `CORE/design-tokens.schema.v0.1.json`, que aceita 0.1 e 0.2; modelo completo em `CORE/fixtures/design/tokens-v0.2.example.json`). Além do básico abaixo, a 0.2 exige `direction` (da entrevista), `themes` (claro e escuro por papel: bg, surface, fg, muted, border, accent, on-accent, danger...), `layout` (largura máxima, casca: topbar ou sidebar, padrões de conteúdo), `icons`, `fonts` e `stack`. Tokens 0.1 continuam válidos, mas o check avisa `DESIGN-TOKENS-V1` enquanto houver UI aberta.
- `typography`: `families` (papel → família) e `scale` (com pelo menos 3 passos);
- `colors` (hex);
- `spacing`;
- `radius`, `shadows`, `breakpoints`;
- `motion` (`level`, `scroll_linked`);
- `components` (o inventário);
- `rules` (frases curtas de direção de arte);
- `sources`.

O `status` começa como `proposed`. Escreva também `.aisef/design/DESIGN.md` para humanos: o porquê de cada escolha, exemplos de hierarquia, do e don't. Valide:
```
python -I CORE/design_check.py validate --project .
```
Confira o contraste dos papéis de cada tema: `python -I CORE/design_check.py contrast --project .` (o check acusa `DESIGN-CONTRAST`).

Mostre ao usuário, de forma visual: a prancha (`ui_moodboard.py build --project-level`) com as referências dele ao lado das propostas, os pares de fonte num título e num parágrafo, a paleta com contraste e um espécime (botão, tabela, cartão, formulário, estado vazio) com os tokens aplicados.

## 4. Aprovação (decisão do usuário)
Crie um pedido `architecture_decision` com pelo menos 2 opções e a sua recomendação, e leve à **aisef-approve**. **Cada opção diz qual referência e quais adjetivos da entrevista ela atende**, e o que ela troca em relação à outra; opção que não se justifica pelas respostas do usuário não entra. Aprovado:
- `status: "approved"`;
- `approval.request_id` com o id do pedido.

O `aisef-check` acusa `DESIGN-UNAPPROVED` se o status disser aprovado sem o pedido aprovado. Mudanças depois disso seguem o mesmo caminho: nova versão (`version` + 1) e nova decisão.

## 5. Como isso vale no dia a dia
- O pacote de contexto (`aisef_context.py pack`) de toda fatia que toca UI traz os tokens, as regras e o comando de conferência.
- O `aisef_new.py feature` acrescenta a cada fatia de UI o critério "UI sem cores nem fontes fora dos tokens", verificado por `design_check.py scan --task T-x`.
- O `frontend` (implementador ou revisor de UI) usa as skills de design dentro dos tokens e entrega a evidência visual:
  - capturas em 375, 768 e 1440 px:
    ```
    python -I CORE/design_check.py shots --url <url> --out .aisef/reports/shots/<T-ID>
    ```
  - `impeccable detect` sem erro;
  - acessibilidade conferida.
- Ao fim da feature, rode `critique` e `polish` do Impeccable, e o resultado entra no relatório final.
