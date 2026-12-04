# Plano 0.20: referências visuais, gosto do usuário e crítica estética

Aprovado pelo usuário em 2026-12-03. Branch `feat/v0.20` (a partir da `feat/v0.19`, não publicada).

## 1. Estado

Legenda: `[x]` feito, `[~]` em andamento, `[ ]` a fazer, `[u]` depende do usuário.

| Ordem | ID | Tarefa | Estado |
|---|---|---|---|
| 1 | R-01 | Catálogo de fontes visuais na aisef-tooling | `[x]` |
| 2 | R-02 | Verificação prática das fontes grátis | `[x]` |
| 3 | R-03 | Captura de referência pela sonda | `[x]` |
| 4 | R-07 | Tokens v0.2: direção, temas, layout, ícones, fontes, stack | `[x]` |
| 5 | R-08 | design_check enxerga Tailwind, escala, fontes e contraste | `[x]` |
| 6 | R-04 | Entrevista visual na aisef-design | `[x]` |
| 7 | R-05 | Referências por projeto e por tela; ramo interface no Grill | `[x]` |
| 8 | R-06 | Prancha de referências e esboço aprovado antes do código | `[x]` |
| 9 | R-09 | Direção de arte também em telas de app | `[x]` |
| 10 | R-10 | design-critic com veredito | `[x]` |
| 11 | R-11 | Prévia com perguntas de gosto e referência ao lado | `[x]` |
| 12 | R-12 | Feedback de gosto volta para os tokens | `[x]` |
| 13 | R-13 | UI fora do caminho rápido e sem declaração | `[x]` |
| 14 | R-14 | Consistência entre telas | `[x]` |
| 15 | R-15 | Slop visual pela tela renderizada | `[x]` |
| 16 | R-16 | Docs, ADRs e fechamento | `[x]` |
| 17 | H-01 | HireMe: decidir a T-MAINT-007 | `[x]` |
| 18 | H-02 | HireMe: tokens v0.2 com entrevista visual | `[x]` |
| 19 | H-03 | HireMe: ADR e segurança do JS local | `[x]` |
| 20 | H-04 | HireMe: redesenho do painel | `[x]` |
| 21 | H-05 | HireMe: medir | `[x]` |

**Regras:** nada de push, PR ou merge sem pedido; o HireMe só com pedido explícito e sem tocar o trabalho sem commit da `feat/012`.

## 2. Plano


## Contexto

O piloto da 0.19 mostrou que o AISEF prova que a tela **funciona** (sonda, check, prévia), mas ninguém garante que ela fique **bonita**. O painel do HireMe passou em tudo e o usuário achou a interface "muito feia".

Três investigações (auditoria do AISEF, estado do HireMe e pesquisa de fontes na internet) acharam a causa:

- **O gosto do usuário nunca é perguntado.** A identidade saiu de opções que a IA propôs (APR-003, "A. Plex neutro"), sem referências, adjetivos nem antirreferências.
- **Os tokens só cobrem o básico.** Definem cor, fonte e espaço. Não definem layout, densidade, composição, ícones, voz, temas nem a stack de UI.
- **Ninguém julga a estética.** O ui-verifier, os revisores e o validador são só funcionais. A Taste fica restrita a site, e o esboço existe só no `recreate`.
- **As portas para ter UI sem prova ficam abertas.** Isso acontece quando falta `ui_behavior` e no caminho rápido.
- **No HireMe, a fonte aprovada nunca carrega.** A CSP bloqueia, não há `@font-face` e a página cai no Segoe UI. Também faltam ícones, cabeçalho, marca, feedback de ação, o segundo clique e os acentos.

**Decisões do usuário (2026-12-03):**
- **Fontes grátis primeiro:** Playwright MCP, Lazyweb (a testar) e MCP do shadcn com registries. Mobbin e Refero ficam opcionais, só se o usuário assinar.
- **Escopo:** AISEF primeiro, depois o redesenho do painel do HireMe como piloto.
- **Painel:** liberar JavaScript local (`script-src 'self'`), com revisão de segurança e ADR no HireMe.

Arquivo do plano no repositório: `docs/plan/plano-0.20.md`, com a mesma estrutura de estado do plano 0.19. Branch `feat/v0.20`, criada a partir da `feat/v0.19` (a 0.19 ainda não foi publicada). Nada de push, PR ou merge sem pedido do usuário.

---

## Parte A: fontes de referência (ferramental)

### R-01: catálogo de fontes visuais na aisef-tooling

- Arquivo novo `core/design-sources.v0.1.json`. Cada entrada tem: `id`, `kind`, `install`, `cost`, `auth`, `data_flow`, `risk`, `pinned` e `verified_at`. Os valores de `kind` são:
  - `reference_gallery`;
  - `component_registry`;
  - `capture`;
  - `design_to_code`;
  - `art_direction`.
- Entradas iniciais:

  | Fonte | Tipo | Situação |
  |---|---|---|
  | Playwright MCP (`@playwright/mcp`, Apache-2.0) | captura | padrão |
  | MCP do shadcn (`npx shadcn@latest mcp`) com `@aceternity`, `@magicui`, `@react-bits`, `@kokonut` | registry | padrão quando a stack for React e Tailwind |
  | Lazyweb MCP | galeria | "a testar"; vira padrão só depois do R-02 |
  | Refero MCP (`api.refero.design/mcp`) | galeria | opcional pago |
  | Mobbin MCP (`api.mobbin.com/mcp`) | galeria | opcional pago |
  | Figma MCP remoto | design para código | opcional, para quem tem arquivo no Figma |
  | `frontend-design` (Anthropic) | direção de arte | padrão |
  | `design-taste-frontend` | direção de arte | padrão, inclusive em app (ver R-09) |
  | `impeccable` | direção de arte | revisar o aviso de "pular permissão" antes de recomendar |
  | 21st MCP | registry | opcional: injeta código de terceiros e pede chave |

- **Vetados, com o motivo registrado:**
  - scrapers de Dribbble, Awwwards e Godly: violam os termos de uso;
  - MCPs comunitários do Mobbin e do Refero: endpoints internos ou homônimos.
- `skills/aisef-tooling/SKILL.md` ganha a seção "Referências visuais". Ela segue o mesmo rito das skills fixadas da 0.18 (V-01): origem conferida, commit ou versão fixada, risco e fluxo de dados. A instalação é sempre decisão do usuário.
- **Testes** (`test_design_sources.py`):
  - o schema do catálogo é válido;
  - toda fonte paga está marcada `optional`;
  - todo vetado tem motivo;
  - não há duas entradas com o mesmo endpoint.

### R-02: verificação prática das fontes grátis (`[u]`, com o usuário)

- Instalar e testar Playwright MCP, Lazyweb e o MCP do shadcn numa sessão. A instalação é decisão do usuário.
- Para cada uma, registrar em `design-sources`: se funciona, o que devolve, o limite de uso e o tempo de resposta.
- **Lazyweb:** confirmar que é grátis, os limites, a licença das imagens e o que ele envia para fora.
- **Saída:** `verified_at` preenchido e a lista final das fontes padrão.

### R-03: captura de referência pela própria sonda (sem MCP obrigatório)

- `ui_preview.py reference --project . --task <T> --url <url> [--name]` captura uma URL externa em 375, 768 e 1440 px.
  - Reusa a classe `Probe` (`viewport`, `load`, `shot`) de `core/ui_probe.py`, só que sem cliques e sem preencher campos.
  - Grava em `.aisef/reports/ui/<T>/reference/` um manifesto com URL, data e hash.
  - Exige `--allow-remote` de forma explícita, com o mesmo aviso de termos de uso da ADR 0034.
- `--project-level` grava em `.aisef/design/references/`, para as referências do projeto inteiro (R-05).
- Arquivo de imagem (png, jpg) também é aceito: o usuário cola um print.
- É o caminho sem custo e sem MCP. O Playwright MCP serve para explorar; esta captura serve para a prova.
- **Testes:** captura de fixture local e de arquivo de imagem; endereço remoto sem `--allow-remote` é recusado; hash gravado.

---

## Parte B: o gosto do usuário entra no processo

### R-04: entrevista visual na aisef-design (antes de propor tokens)

- `skills/aisef-design/SKILL.md` ganha a seção "0. Entreviste antes de propor". As perguntas usam AskUserQuestion, com no máximo 4 por rodada:
  1. de 1 a 3 sites ou apps cuja aparência o usuário admira (URL ou print), e o que ele gosta em cada um;
  2. o que ele **não** quer (antirreferências: "cara de admin genérico", "roxo com gradiente");
  3. três adjetivos para o produto (ex.: "preciso, calmo, premium");
  4. densidade (compacta, equilibrada ou arejada);
  5. claro, escuro ou os dois, e se há marca (logo, cor) a respeitar;
  6. público e contexto de uso (celular, desktop, por quanto tempo).
- Sem referência do usuário, o agente busca de 6 a 9 candidatas nas fontes do R-01 e mostra uma **prancha** (R-06) para ele escolher. Nunca segue sem nenhuma referência aprovada.
- O resultado vai para `tokens.json` → `direction` (ver R-07) e para `DESIGN.md` → "Referências e porquês".
- **As propostas de tokens** (as 2 opções que já existem hoje) passam a ser justificadas contra as respostas. Cada opção cita qual referência e qual adjetivo ela atende.

### R-05: referências por projeto e por tela

- **Projeto:** `.aisef/design/references/` guarda as capturas e o manifesto do R-03, que os tokens citam.
- **Tela:** `ui_design.reference` deixa de ser exigida só em `recreate` e `3d`. Em `page`, passa a ser **recomendada**. Sem ela, a fatia usa as referências do projeto e o check avisa `DESIGN-PAGE-REF-MISSING`.
- `aisef-feature`, Grill, ganha o **ramo "interface"** para toda feature com UI:
  - qual é a ação principal da tela;
  - o que aparece primeiro;
  - a referência (URL, print ou "a do projeto");
  - os estados com conteúdo real (vazio, erro, carregando);
  - a voz dos textos.
- **Caminho `lean` com UI:** o ramo "interface" é obrigatório.

### R-06: prancha de referências e esboço aprovados antes do código

- Arquivo novo `core/ui_moodboard.py`. Ele monta um HTML offline com:
  - as referências capturadas, com o porquê de cada uma;
  - a paleta e a tipografia dos tokens aplicadas a um "espécime": botão, tabela, cartão, formulário, estado vazio;
  - de 2 a 3 **variantes de esboço** da tela (HTML estático feito pelo frontend na fase `sketch`).
- Reusa o CSS, o hash e o manifesto de `ui_preview.py` e `ui_board.py`.
- **Fase `sketch` na receita** (`design-skills.v0.3.json`):
  - obrigatória em `page` quando a tela é nova ou é redesenho;
  - obrigatória em `recreate`;
  - opcional em `component`.
  - **Portão:** o usuário escolhe uma variante.
- **Approval Center:** tipo novo `ui_sketch`. A escolha da variante e os comentários vão para `.aisef/reports/ui/<T>/sketch/decision.json`, e o pacote leva isso em `mandatory.ui.sketch`.
- **Check:** `UI-SKETCH-MISSING` (erro) quando a fatia `page` nova é entregue sem esboço aprovado.
- **Testes:**
  - a prancha mostra as seções;
  - a escolha chega ao pacote;
  - falta de esboço dispara o erro;
  - `component` não é cobrado.

---

## Parte C: a autoridade de design cobre o que dá personalidade

### R-07: tokens v0.2 (schema) com direção, layout e sistema

- `core/design-tokens.schema.v0.2.json`, com migração da v0.1 por `aisef_migrate.py` (sem perder nada). Campos novos:
  - `direction`: `adjectives[]`, `density`, `references[]` (caminho, url, porquê), `anti_references[]`, `voice` (tom e exemplos de microcopy);
  - `themes`: `light` e `dark` com **papéis semânticos** (`bg`, `surface`, `fg`, `muted`, `accent`, `on-accent`, `success`, `warning`, `danger`, `border`), no lugar da lista plana de cores;
  - `layout`: `max_width`, `grid` (colunas e gutter por faixa), `shell` (sidebar, topbar ou nenhum), `content_patterns` (lista, tabela, cartões, detalhe);
  - `icons`: `set` (ex.: `lucide`), `stroke`, `size`, `delivery` (svg inline, sprite ou pacote);
  - `fonts`: `delivery` (self-host, sistema ou Google), `files`, `font_display`, `fallback_metrics`;
  - `stack`: `framework`, `css` (tailwind, css-modules, css puro), `component_lib` (shadcn, radix, nenhuma), `registries[]`;
  - `components`: deixa de ser só uma lista de nomes. Cada um tem `name`, `variants[]`, `anatomy` (curta) e `states[]`;
  - `empty_states`: tom e se usa ilustração.
- `_design_for` (`core/aisef_context.py`) passa a entregar **valores** (escala, papéis por tema, espaço, raio, sombra, breakpoints, layout, ícones), e não só os nomes. O pacote continua pequeno: sem o `DESIGN.md` inteiro.

### R-08: design_check enxerga o que escapava

- `core/design_check.py scan` passa a:
  - reconhecer `hsl()`, `oklch()`, cores nomeadas e classes Tailwind (`bg-*`, `text-*`, `border-*`, valores arbitrários `[#...]`, mapeados pelos tokens);
  - checar `font-size`, `padding`, `margin`, `gap`, `border-radius` e `box-shadow` contra a escala (com tolerância e `ignore`);
  - checar se cada `var(--x)` existe nos tokens ou na folha de tokens;
  - deixar de liberar Arial e Helvetica sempre: só quando estiverem no `fallback` dos tokens.
- `design_check fonts`: confere se a família dos tokens **carrega de fato**.
  - O arquivo tem de estar presente e haver um `@font-face`.
  - Na sonda, `document.fonts.check()` é avaliado em `ui_probe.js`.
  - O check acusa `DESIGN-FONT-NOT-LOADED`.
- `design_check contrast`: valida os pares de papéis de cada tema (4,5:1 para texto e 3:1 para elemento de interface), a partir dos tokens v0.2.
- A sonda mede o contraste computado do texto renderizado: regra nova `UI-CONTRAST`, em `ui_probe.js`.

---

## Parte D: alguém julga a estética

### R-09: direção de arte também em telas de app

- A Taste (`design-taste-frontend`) passa a valer também em `product_app` e `dashboard`, no modo de telas de app que ela documenta, **subordinada aos tokens**. Hoje ela é vetada nesses tipos.
  - Revisa a ADR 0035.
  - Muda `design-skills.v0.3.json` e `core/agents/prompts/frontend.md`.
- `frontend-design` (Anthropic) entra como apoio padrão na fase `build`.

### R-10: crítica estética como etapa com veredito

- Novo papel avaliador **`design-critic`**:
  - fonte em `core/agents/`, gerado por `tools/gen_agents.py`, só leitura;
  - carrega o Impeccable `critique` e o `emil-design-eng`;
  - recebe a prévia (capturas), as referências, a direção e o esboço aprovado.
- **O que ele avalia**, com nota de 1 a 5 e evidência (captura e seletor) em cada eixo:
  - fidelidade à referência e ao esboço;
  - hierarquia;
  - ritmo e espaçamento;
  - tipografia;
  - cor e contraste;
  - consistência com as outras telas;
  - "cara de template" (padrões do slop visual).
- **Veredito:** `APPROVE`, `WARNING` ou `BLOCK`. Abaixo de 3 em qualquer eixo dá `BLOCK`, e a fatia volta ao executor **antes** de incomodar o usuário.
- Entra pela `aisef_review.py`, que já soma react-reviewer e a11y para UI. Roda depois da sonda e antes da prévia.
- **Check:** `UI-CRITIQUE-MISSING` quando a fatia de UI é entregue sem o parecer.
- **Prancha:** o parecer aparece na prévia (R-11).

### R-11: prévia com perguntas de gosto e referência ao lado

- `core/ui_preview.py render` ganha:
  - uma coluna **"referência"** ao lado do antes e do depois;
  - o **esboço aprovado**;
  - o **parecer do design-critic**.
- A seção "Sua decisão" passa a ter perguntas fixas:
  1. está funcionalmente certa;
  2. está bonita, com nota de 1 a 5;
  3. parece com a referência;
  4. o que mudaria.
- `decide` aceita `--rating` e `--aspects` (ex.: "cor apagada", "muito denso"). Isso é gravado em `feedback.json`.
- O `risk.level` deixa de ser `low` fixo: passa a `medium` quando há proposta fora dos tokens ou quando o crítico deu `WARNING`.

### R-12: o feedback de gosto volta para os tokens

- `aisef_next` ganha o gatilho `design_review_due`. Ele dispara quando:
  - houve 3 ou mais propostas fora dos tokens no projeto;
  - ou o mesmo aspecto aparece repetido em 2 ou mais feedbacks ("apagado", "denso");
  - ou a nota média de beleza está abaixo de 3.
- A ação leva à `aisef-design` com uma proposta de **versão nova dos tokens**, feita a partir dos `proposals.json` e do `feedback.json` agregados. Vai ao usuário como `architecture_decision`.
- **Testes:** cada gatilho dispara; a agregação lê as fatias; abaixo do limiar não dispara.

---

## Parte E: fechar as portas por onde a UI escapa

### R-13: UI não passa pelo caminho rápido nem sem declaração

- `core/aisef_triage.py` e `aisef_new.py quick`: arquivo que bate com as extensões de UI do `design_check` (`UI_EXT`) e muda aparência leva a triagem a `lean` com UI. Exceção: mudança só de texto, sem CSS, comprovada pelo diff.
- `check_rules_5.py`: a tarefa de UI **executada** sem `ui_behavior` passa de aviso a erro `UI-BEHAVIOR-MISSING` (só para tarefas criadas a partir da 0.20, por `contract_version` e data). As antigas continuam com aviso.
- `DESIGN-MISSING` vira erro quando existe fatia de UI `in_progress` e não há tokens aprovados.

### R-14: consistência entre telas

- `ui_preview.py board --feature <F>`: uma prancha com **todas as rotas** da feature lado a lado, por largura, para o design-critic e o aceite.
- Regressão visual simples: a última captura aprovada de cada rota fica como base em `.aisef/design/baseline/`. A fatia que muda uma rota de outra feature mostra o antes e o depois dela também na prévia.
- **Reuso do inventário:** aviso `DESIGN-COMPONENT-DUPLICATE` quando o diff cria um componente com o nome ou a anatomia de um que já está em `components`. Heurística por nome de arquivo e de export.

### R-15: slop visual pela tela renderizada

- `slop_report.py` ganha a frente "interface renderizada", que olha as capturas da sonda e o DOM, e não o texto do código. Padrões:
  - tudo em card;
  - ícone dentro de círculo colorido;
  - grade de 3 features idênticas;
  - gradiente roxo no hero;
  - sombras em excesso;
  - botões iguais sem hierarquia.
- `slop_check: on_acceptance` vira o padrão quando o projeto tem tokens (o usuário pode desligar).

---

## Parte F: documentação, ADRs e fechamento do AISEF

### R-16: docs e regras

- **ADRs:**
  - 0039: entrevista visual e referências;
  - 0040: tokens v0.2;
  - 0041: crítica estética com veredito;
  - 0042: UI fora do caminho rápido.
  - A ADR 0035 é revista pela R-09.
- `CHANGELOG`, linhas em `docs/reference/maturity.md`, `docs/roadmap.md`, contagem de regras nos 3 READMEs e `python tools/gen_docs.py`.
- `python tools/gen_agents.py`, que gera o `design-critic` e atualiza `frontend` e `implementer`.
- Nenhum módulo do núcleo passa de 500 linhas. `ui_preview.py` já tem 428: a prancha e a referência vão para `ui_moodboard.py`, e o `board` vai para um módulo novo, se necessário.

---

## Parte G: piloto, o redesenho do painel do HireMe (`[u]`)

Só depois das Partes A a E. Tudo no HireMe com pedido explícito, respeitando o trabalho sem commit de outra sessão (17 arquivos da `feat/012`).

### H-01: aprovar ou encerrar a T-MAINT-007

- Levar o pedido `UIP-T-MAINT-007-1-r3` ao usuário. O conserto do estouro de largura entra antes do redesenho.
- Apagar `packages/mcp-server/.aisef-demo-panel.ts`, ou transformá-lo em fixture oficial: `packages/mcp-server/test/fixtures/panel-demo.ts`, que o redesenho também usa.

### H-02: migração dos tokens do HireMe para a v0.2 com a entrevista visual

- Rodar `aisef_migrate.py` e a entrevista do R-04 com o usuário. Referências pelas fontes do R-01 e captura pelo R-03.
- Nova direção dos tokens como `architecture_decision`, versão 2 (substitui a APR-003).
- Definir no `stack`:
  - JS local;
  - CSS puro com variáveis por tema;
  - ícones Lucide como sprite SVG local;
  - IBM Plex servida pelo próprio servidor (`font-src 'self'`).

### H-03: ADR e segurança do JS local no painel (HireMe)

- ADR no HireMe: CSP passa a `script-src 'self'; font-src 'self'; img-src 'self' data:`, com um script estático servido do pacote. Sem inline, sem `eval`, sem dependência de CDN.
- **O que o JS faz:**
  - confirmação em dois passos;
  - aviso depois de cada ação (toast);
  - troca de tema com persistência;
  - destaque do que mudou no diff.
- **Tudo funciona sem JS:** a confirmação cai numa página intermediária e o aviso vem por query string.
- **Revisão:** agentes `security` e `code-reviewer`. Testes das barreiras existentes (`profile-panel-barriers`, `profile-panel-safety`) seguem verdes, e entram novos testes da CSP e dos arquivos estáticos (tipo de conteúdo, sem listagem de diretório, sem path traversal).

### H-04: redesenho como feature `page`, com a receita completa

- Feature nova no HireMe (Grill com o ramo "interface" do R-05), com fatias:
  1. **casca do painel:** cabeçalho com a marca HireMe, navegação com a página atual marcada, troca de tema, fontes e ícones locais;
  2. **fila:** contadores, DiffView com destaque do que mudou, hash recolhido ("ver SHA-256"), Aprovar com confirmação, Recusar como `danger`, toast;
  3. **histórico:** lista com rótulos no celular, filtros por estado, EmptyState com o próximo passo;
  4. **erro e sessão:** página de aviso com caminho de volta e tom por tipo (aviso ou erro);
  5. **textos:** acentos e voz conforme `direction.voice`.
- Cada fatia segue a receita: entender (antes e referência) → esboçar (variantes, escolha do usuário) → construir → estressar → refinar → design-critic → provar → prévia.
- **Fora deste piloto:** o PDF (Arial em vez de Arimo). Fica registrado como fatia separada.

### H-05: medir

- Comparar antes e depois: nota de beleza do usuário, notas do design-critic, achados da sonda e do slop visual, e número de rodadas de mudança na prévia.
- Registrar no plano o que a receita não pegou e virar ajuste do AISEF.

---

## Ordem e dependências

1. **R-01 → R-02 → R-03:** fontes e captura. O R-02 depende do usuário.
2. **R-07 → R-08:** schema primeiro, porque todo o resto lê os tokens v0.2.
3. **R-04, R-05, R-06:** gosto e esboço.
4. **R-09, R-10, R-11, R-12:** crítica e prévia.
5. **R-13, R-14, R-15:** portas e consistência.
6. **R-16:** fechamento, com a suíte inteira.
7. **H-01 a H-05:** piloto no HireMe, com o usuário.

## Riscos

| Risco | Mitigação |
|---|---|
| Mais etapas por fatia de UI | O esboço só é obrigatório em `page` nova ou redesenho; o crítico roda sem modelo caro (nível do revisor) |
| Fonte grátis (Lazyweb) não cumpre o que promete | O R-03 garante a captura própria sem MCP; Refero e Mobbin ficam opcionais |
| Termos de uso ao capturar sites | Só URL indicada pelo usuário ou vinda de fonte com licença; scrapers vetados; nunca copiar logo, marca, texto ou imagem (regra do `recreate`) |
| Crítico subjetivo bloqueando à toa | Nota por eixo com evidência; o usuário pode sobrepor na prévia; o desacordo entre crítico e usuário vira dado do R-12 |
| Projetos antigos quebrando com as regras novas | As regras novas valem para tarefas criadas a partir da 0.20; a migração dos tokens é automática e sem perda |
| JS no painel abrir superfície de ataque | Só `script-src 'self'`, sem inline, revisão do agente `security`, testes de CSP e das barreiras, tudo funcionando sem JS |

## Verificação

- **AISEF:**
  - `python run_tests.py --jobs 6`, com as suítes novas registradas: `test_design_sources`, `test_ui_reference`, `test_ui_moodboard`, `test_design_tokens_v2`, `test_design_check_v2`, `test_design_critic`, `test_design_review_due`, `test_ui_gates_020`;
  - `python tools/gen_docs.py --check`;
  - `python tools/gen_agents.py --check`.
- **Ponta a ponta sem navegador:** um projeto de exemplo (`make_demo_project.py`) com uma fatia `page`. Entrevista registrada → referência capturada → esboço escolhido → sonda → crítico → prévia com as perguntas → `request_changes` com nota → gatilho `design_review_due`.
- **Com navegador:** captura de referência local, `UI-CONTRAST` e `DESIGN-FONT-NOT-LOADED` em fixtures novas de `fixtures/ui/`.
- **HireMe:**
  - `node_modules/.bin/vitest run packages/mcp-server/test` verde;
  - sonda completa limpa nas rotas do painel;
  - `aisef-check` sem erro;
  - prévia aprovada pelo usuário, com nota de beleza registrada.

## 3. Retomada

- 2026-12-03: R-01, R-03 a R-16 feitos na `feat/v0.20`, sem commit; `python run_tests.py --jobs 6` verde (3331 verificações).
- Desvios do plano, decididos na implementação:
  - o schema de tokens continua no arquivo `design-tokens.schema.v0.1.json`, que aceita 0.1.0 e 0.2.0;
  - o catálogo de receitas continua em `design-skills.v0.2.json`, com `version` 0.3.0;
  - a captura de referência ficou em `ui_reference.py` e o HTML da prévia em `ui_preview_html.py`, pelo limite de 500 linhas;
  - o `design-critic` roda pelo portão da prévia no `next` (ação `ui_critique`), e não pela lista de revisores, para julgar antes de o usuário ver;
  - a Taste em tela de app ficou só na fase de esboço, para não desfazer a decisão do commit d998c1b (0.18).
- Dívida: `aisef_next.py` (548) e `build_panel.py` (588) já passavam de 500 linhas antes da 0.19; cresceram poucas linhas.
- Próximo: R-02 (testar Playwright MCP, Lazyweb e MCP do shadcn com o usuário) e o piloto H-01 a H-05, que começa pela decisão do pedido `UIP-T-MAINT-007-1-r3` no HireMe.

- 2026-12-03 (continuação):
  - Dívida das 500 linhas paga em 5 módulos, com o teste `test_module_size.py`.
  - R-02 verificado: Playwright e shadcn fixados; Lazyweb ficou opcional com conta.
  - H-01: o usuário aprovou a T-MAINT-007 (nota 2, "visual ainda feio").
  - Redesenho do painel na worktree `../ultra-job-search-redesign`, branch `feat/panel-redesign`, criada do commit 44cef97 da feat/012 para não tocar o trabalho sem commit de outra sessão. Fatia T-MAINT-008, com o esboço dispensado com motivo.
  - Crítico de design: WARNING na rodada 1 (média 3,29) e APPROVE na rodada 2 (3,71). As duas sugestões da rodada 2 foram aplicadas depois, sem uma terceira rodada.
  - Sonda completa limpa; `design_check` limpo; tsc e eslint limpos; vitest verde, exceto 3 testes de skill que falham por CRLF do checkout da worktree (não tocados).
  - Pedido `UIP-T-MAINT-008-1` pendente: o usuário aprova antes de qualquer merge.
- Pendências do usuário:
  - H-02: entrevista visual e escolha entre as candidatas, para os tokens 0.2;
  - H-03: aprovar a emenda da ADR-0001 do HireMe (script e fontes locais);
  - decidir a prévia UIP-T-MAINT-008-1;
  - merge da `feat/panel-redesign` depois que a feat/012 for commitada.
- 2026-12-03 (rodada de layout):
  - O usuário gostou dos componentes, mas não do layout da página, e apontou que as referências não eram do tipo de projeto.
  - Buscadas referências do padrão certo (fila de revisão de sugestões): Linear Triage, sugestão com diff do GitHub, sugestões do Grammarly, aprovações pendentes da Arc e padrões de caixa de entrada.
  - O usuário pediu glassmorphism, que fere a regra dos tokens "sem gradiente nem sombra em card". Vira proposta de mudança dos tokens 0.2, decisão do usuário.
  - Três esboços (A triagem, B um por vez, C perfil como documento), todos com vidro, em `.aisef/reports/ui/T-MAINT-008/sketch/`; pedido `UIS-T-MAINT-008-1` pendente.
  - A prévia `UIP-T-MAINT-008-1` fica superada depois da escolha.
  - Defeito achado e corrigido: timeout na captura de referência deixava captura órfã.
- 2026-12-04:
  - O usuário escolheu a variante A (triagem) e o vidro forte.
  - Implementado no painel: todos os itens no HTML com âncora, teclado A/R/J/K pelo script local, vidro com fallback sólido, contraste de pior caso 4,82:1 calculado (a sonda não mede sobre vidro).
  - Crítico: APPROVE na rodada 3 (3,71); as 11 correções aplicadas depois.
  - Sonda limpa; `design_check` limpo; vitest com só as 3 falhas de CRLF.
  - Pedidos pendentes do usuário na worktree:
    - `UIS-T-MAINT-008-1` (registrar a escolha A);
    - `APR-GLASS-1` (vidro nos tokens);
    - `UIP-T-MAINT-008-1-r2` (prévia).
  - Lições levadas ao AISEF: referências pelo tipo de tela; o esboço não se dispensa em redesenho.

- 2026-12-04 (rodada 4 do painel, pedido "caprichar mais, me surpreenda"):
  - **Entrou no painel:**
    - marca "H";
    - um ícone por seção;
    - progresso da fila no rail;
    - números da troca: palavras que entram e saem, e caracteres contra o limite da seção no LinkedIn (igual ao `SECTION_LIMITS` do core, com teste);
    - "Antes → Depois";
    - "Como fica no seu perfil";
    - tela de fila zerada;
    - histórico em linha do tempo por dia;
    - movimento sutil (entrada do item, barra do segundo clique, transição entre páginas com a linha aprovada deslizando no rail), desligado em reduced-motion.
  - **CSS:** separado em `panel-css.ts`.
  - **Crítica:** o crítico da rodada 4 deu APPROVE com 3,57 (a cópia da R3 ficou em `critique-r3.json`). As correções 1 a 9 foram aplicadas. A 10, o item antes da lista no celular, fica registrada como desvio da variante A.
  - **Provas:**
    - sonda com 0 achados;
    - `design_check` com 0 violações;
    - vitest do pacote com 742 aprovados, e só as 3 falhas de CRLF pré-existentes.
  - **Prévia e pendências:** a prévia foi refeita e o pedido `UIP-T-MAINT-008-1-r3` está pendente. Também continuam pendentes `UIS-T-MAINT-008-1` e `APR-GLASS-1`.
  - **Lição para o AISEF:**
    - o crítico pegou bordas sumindo no tema claro, que a sonda não mede;
    - uma checagem de contraste de borda e controle (3:1) no `ui_probe` cobriria isso.
- 2026-12-04 (decisões do usuário, registradas pelo Claude com autorização explícita na sessão):
  - **Decisões:**
    - `UIS-T-MAINT-008-1`: a-triagem.
    - `APR-GLASS-1`: OPT-A.
    - `UIP-T-MAINT-008-1-r3`: aprovada com nota 4.
  - **Bug do AISEF corrigido:** o `decide` ignorava o `.aisef` próprio de um worktree de feature (L-02a). O conserto está em `aisef_project.py`, com teste em `test_worktree.py`.
  - **No worktree do HireMe:**
    - tokens na versão 2: a regra do vidro substitui a regra 5 da APR-003, e o `DESIGN.md` ganhou a seção "Vidro";
    - a T-MAINT-008 entrou no plano e na RTM da FEAT-MAINT, e o critério de aceite herdado da 007 foi corrigido.
  - **Check:** `aisef-check` com 0 erros. O aviso `DESIGN-TOKENS-V1` continua, porque a migração para os tokens v0.2 depende da entrevista do H-02.
  - **Medição do H-05, nota de beleza do usuário:** 2 na T-MAINT-007 e 4 na T-MAINT-008.

- 2026-12-04 (fechamento do piloto):
  - **H-02:** entrevista visual feita com o usuário: preciso, calmo e premium; densidade equilibrada; evitar admin genérico, roxo com gradiente, tudo em card e corporativo frio; voz direta e cordial. Os tokens do HireMe passaram para o schema 0.2, com direção, temas, layout, ícones, fontes e stack, e o `DESIGN.md` ganhou a seção "Direção". O aviso `DESIGN-TOKENS-V1` sumiu.
  - **H-03:** a emenda da ADR-0001 do HireMe (script e fontes locais) foi aceita junto com a prévia aprovada.
  - **H-04:** a T-MAINT-008 teve relatório de execução com a receita completa e verificação independente pelo ui-verifier. A T-MAINT-007 foi cancelada, porque o redesenho substituiu o código dela.
  - **H-05, medição:**

    | Medida | Antes (T-MAINT-007) | Depois (T-MAINT-008) |
    |---|---|---|
    | Nota de beleza do usuário | 2 ("visual ainda feio") | 4 |
    | Achados da sonda | 0 | 0 |
    | Média do design-critic | — | 3,71 (R3) e 3,57 (R4) |
    | Rodadas de mudança | — | 4 (crítico) e 1 de layout pedida pelo usuário |
    | Violações do `design_check` | — | 0 |

  - **O que a receita não pegou e virou ajuste:**
    - Referências buscadas por marca e não pelo tipo de tela, o que levou o usuário a recusar o layout. A skill passou a buscar pelo tipo de tela.
    - Bordas de controles que sumiam no tema claro. Ficou registrado como lição; a sonda ainda não mede contraste de borda.
    - `decide` num worktree com `.aisef` próprio. Corrigido.
    - `design_check fonts` cobrando `@font-face` de uma família usada só no PDF. Corrigido: agora só cobra as famílias que alguma página usa em `font-family`.

